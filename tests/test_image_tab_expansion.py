import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
from ttv.image.image_capabilities import describe
from ttv.image.image_engine import generate_image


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
            with patch('ttv.image.image_engine.image_ready',return_value=True),patch('ttv.image.image_engine._worker',side_effect=worker):
                generate_image(source,output,'edit','',.5,4,7,42,256,lambda *_:None,lambda:False,
                               model_dir=model,mask=mask,cpu_threads=1)
            self.assertTrue(output.exists());self.assertEqual(Image.open(source).getpixel((0,0)),(255,0,0))

    def test_mask_does_not_silently_use_flux(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'flux-model.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'Masked editing'):
                generate_image(None,root/'output.png','edit','',.5,4,7,42,256,lambda *_:None,lambda:False,model_dir=root,mask=root/'mask.png')

    def test_dedicated_inpaint_requires_mask_and_keeps_its_exact_model(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);model=root/'inpaint';model.mkdir()
            (model/'model_index.json').write_text(json.dumps({'_class_name':'StableDiffusionInpaintPipeline'}))
            cap=describe(None,model)
            self.assertTrue(cap['mask']);self.assertFalse(cap['text']);self.assertFalse(cap['edit'])
            source=root/'source.png';mask=root/'mask.png';output=root/'output.png'
            Image.new('RGB',(64,64),'red').save(source);Image.new('L',(64,64),255).save(mask)
            with patch('ttv.image.image_engine.image_ready',return_value=True),patch('ttv.image.image_engine._worker') as worker:
                with self.assertRaisesRegex(ValueError,'requires masked'):
                    generate_image(source,output,'edit','',.5,4,7,42,256,lambda *_:None,lambda:False,model_dir=model)
                worker.assert_not_called()
            def render(mode,request,*_):
                self.assertEqual(request['model_dir'],str(model));self.assertEqual(request['mask'],str(mask))
                Image.new('RGB',(64,64),'blue').save(output)
            with patch('ttv.image.image_engine.image_ready',return_value=True),patch('ttv.image.image_engine._worker',side_effect=render):
                generate_image(source,output,'edit','',.5,4,7,42,256,lambda *_:None,lambda:False,model_dir=model,mask=mask)

    def test_dedicated_pipeline_import_preserves_notice_and_checks_architecture(self):
        import os
        from ttv.models.model_library import import_model
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=root/'selected-inpaint';source.mkdir()
            (source/'model_index.json').write_text(json.dumps({'_class_name':'StableDiffusionInpaintPipeline'}))
            for name in ('unet','vae','text_encoder'):
                component=source/name;component.mkdir();(component/'weights.safetensors').write_bytes(b'copy-only fixture')
                (component/'config.json').write_text(json.dumps(dict(cross_attention_dim=768,in_channels=9)))
            for name,filename in [('scheduler','scheduler_config.json'),('tokenizer','tokenizer_config.json')]:
                component=source/name;component.mkdir();(component/filename).write_text('{}')
            (source/'LICENSE').write_text('Publisher terms fixture');(source/'repository.py').write_text('raise RuntimeError()')
            with patch.dict(os.environ,{'TTV_ENGINE_ROOT':str(root/'engines')}):
                import_model(source)
                target=root/'engines/image-studio/models/selected-inpaint'
                self.assertEqual((target/'LICENSE').read_text(),'Publisher terms fixture')
                self.assertFalse((target/'repository.py').exists())
                self.assertEqual((source/'unet/weights.safetensors').read_bytes(),b'copy-only fixture')
                (source/'unet/config.json').write_text(json.dumps(dict(cross_attention_dim=1024,in_channels=9)))
                with self.assertRaisesRegex(ValueError,'SD 1.5 UNet'):import_model(source)
