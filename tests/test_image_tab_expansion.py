import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
from image_capabilities import describe
from image_engine import generate_image


class ImageTabExpansionTests(unittest.TestCase):
    def test_fixed_flux_and_sd_capabilities_are_distinct(self):
        flux=describe('flux-klein-4b-q4');sd=describe('dreamshaper-8')
        self.assertFalse(flux['mask']);self.assertFalse(flux['lora']);self.assertFalse(flux['guidance']);self.assertFalse(flux['steps'])
        self.assertTrue(sd['mask']);self.assertTrue(sd['lora'])

    def test_mask_request_reaches_worker_without_default_prompt_sidecar(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);model=root/'model';model.mkdir()
            (model/'model_index.json').write_text(json.dumps({'_class_name':'StableDiffusionPipeline'}))
            source=root/'source.png';mask=root/'mask.png';output=root/'output.png'
            Image.new('RGB',(64,64),'red').save(source);Image.new('L',(64,64),255).save(mask)
            def worker(mode,request,*_):
                self.assertEqual(request['mask'],str(mask));self.assertEqual(request['cpu_threads'],1)
                self.assertFalse(request['save_metadata']);Image.new('RGB',(64,64),'blue').save(output)
            with patch('image_engine.image_ready',return_value=True),patch('image_engine._worker',side_effect=worker):
                generate_image(source,output,'edit','',.5,4,7,42,256,lambda *_:None,lambda:False,
                               model_dir=model,mask=mask,cpu_threads=1)
            self.assertTrue(output.exists());self.assertEqual(Image.open(source).getpixel((0,0)),(255,0,0))

    def test_mask_does_not_silently_use_flux(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'flux-model.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'Masked editing'):
                generate_image(None,root/'output.png','edit','',.5,4,7,42,256,lambda *_:None,lambda:False,model_dir=root,mask=root/'mask.png')
