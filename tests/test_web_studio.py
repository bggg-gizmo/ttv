"""Real authenticated requests and media exports, without model downloads."""
import io
import json
from pathlib import Path
import tempfile
import time
import unittest
import urllib.request
import urllib.error
import http.cookiejar
from unittest.mock import patch
from PIL import Image
from ttv.phone.phone_server import PhoneDoor,hash_passphrase
from ttv.media.media_studio import render_gif,render_meme
from ttv.image.image_worker import prepare_source,render_batch


class WebStudioTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.door=PhoneDoor(self.root,hash_passphrase("test-access-phrase"),port=0,tls=False)
        self.url=self.door.start();self.addCleanup(self.door.stop)
        self.client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def call(self,path,body=None):
        request=urllib.request.Request(self.url+path,json.dumps(body).encode() if body is not None else None,
                  headers={"Content-Type":"application/json"})
        return self.client.open(request,timeout=15)
    def login(self):
        with self.call('/unlock',{'passphrase':'test-access-phrase'}) as response:self.assertEqual(response.status,200)
    def upload(self,color):
        data=io.BytesIO();Image.new('RGB',(160,120),color).save(data,'PNG')
        request=urllib.request.Request(self.url+'/api/upload',data.getvalue(),headers={'X-Filename':'input.png'})
        with self.client.open(request) as response:return json.load(response)
    def wait(self,job):
        for _ in range(80):
            with self.call('/api/jobs/'+job['id']) as response:current=json.load(response)
            if current['status'] not in ('queued','running'):return current
            time.sleep(.1)
        self.fail('Job did not finish')
    def test_cookie_unlock_opens_actual_studio_and_assets_require_auth(self):
        with self.assertRaises(urllib.error.HTTPError) as error:self.call('/api/catalogue')
        self.assertEqual(error.exception.code,401)
        self.login()
        with self.call('/') as response:
            self.assertIn(b'Meme Generator',response.read())
            self.assertIn("connect-src 'self'",response.headers['Content-Security-Policy'])
        with self.call('/studio.js') as response:self.assertGreater(len(response.read()),1000)
    def test_upload_to_meme_job_to_download_is_fully_wired(self):
        self.login();asset=self.upload('green')
        with self.call('/api/jobs',{'kind':'meme','source':asset['id'],'settings':{'texts':[{'text':'HELLO','y':.1}], 'width':320}}) as response:job=json.load(response)
        result=self.wait(job);self.assertEqual(result['status'],'complete',result)
        url=result['result']['assets'][0]['url']
        with self.call(url) as response:
            with Image.open(io.BytesIO(response.read())) as image:self.assertEqual(image.size,(320,240))
        with self.assertRaises(urllib.error.HTTPError):urllib.request.urlopen(self.url+url)
    def test_images_to_gif_job_writes_animated_output(self):
        self.login();assets=[self.upload(c) for c in ('red','green','blue')]
        with self.call('/api/jobs',{'kind':'gif','sources':[a['id'] for a in assets], 'settings':{'width':160,'delay':200,'pingpong':True}}) as response:job=json.load(response)
        result=self.wait(job);self.assertEqual(result['status'],'complete',result)
        with self.call(result['result']['assets'][0]['url']) as response:
            with Image.open(io.BytesIO(response.read())) as gif:
                self.assertEqual(gif.n_frames,4);self.assertEqual(gif.info['loop'],0)
    def test_cross_origin_cannot_submit_tasks(self):
        self.login();request=urllib.request.Request(self.url+'/api/jobs',b'{}',headers={'Origin':'https://another-site.invalid','Content-Type':'application/json'})
        with self.assertRaises(urllib.error.HTTPError) as error:self.client.open(request)
        self.assertEqual(error.exception.code,403)
    def test_uploaded_filename_cannot_escape_studio(self):
        self.login();asset=self.upload('red')
        self.assertTrue(self.door.service.resolve(asset['id']).is_relative_to(self.root.resolve()))
        with self.assertRaises(ValueError):self.door.service.resolve('../../phone/settings.json')
    def test_editable_persona_is_saved_without_network_calls(self):
        self.login()
        with self.call('/api/personas/save',{'name':'Test character','description':'A quiet traveller'}) as response:card=json.load(response)
        self.assertEqual(card['description'],'A quiet traveller')
        with patch('ttv.chat.persona_chat.complete',return_value='Hello traveller.'):
            with self.call('/api/jobs',{'kind':'chat','persona':card['id'],'text':'Hello','model':'qwen-15b'}) as response:job=json.load(response)
            result=self.wait(job)
        self.assertEqual(result['status'],'complete',result)
        self.assertEqual(result['result']['messages'][-1]['content'],'Hello traveller.')


class ImageBatchTests(unittest.TestCase):
    def test_editing_honours_explicit_dimensions(self):
        with tempfile.TemporaryDirectory() as root:
            source=Path(root)/'source.png';Image.new('RGB',(240,160)).save(source)
            self.assertEqual(prepare_source(source,512,128,256).size,(128,256))
    def test_batch_six_uses_one_pipeline_and_distinct_seeds(self):
        with tempfile.TemporaryDirectory() as root:
            seen=[]
            with patch('ttv.image.image_worker.load_pipeline',return_value=object()) as load,patch('ttv.image.image_worker.render',side_effect=lambda request,pipeline:seen.append(request)):
                render_batch({'model_dir':'local','output':str(Path(root)/'batch.png'),'count':6,'seed':40})
            load.assert_called_once()
            self.assertEqual([r['seed'] for r in seen],list(range(40,46)))
            self.assertEqual(len({r['output'] for r in seen}),6)
    def test_invalid_batch_fails_before_loading_model(self):
        with patch('ttv.image.image_worker.load_pipeline') as load:
            with self.assertRaises(ValueError):render_batch({'count':7})
            load.assert_not_called()


if __name__=='__main__':unittest.main()
