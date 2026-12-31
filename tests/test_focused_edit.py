import tempfile
import unittest
from pathlib import Path
from PIL import Image
from ttv.image.image_edit_operations import focused_reference,restore_focused_proposal,protected_composite
from unittest.mock import patch


class FocusedEditTests(unittest.TestCase):
    def test_backend_requests_crop_and_saves_protected_full_canvas(self):
        from ttv.image.instruction_edit_backend import generate,model_dir
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=root/'source.png';mask=root/'mask.png';output=root/'out.png'
            Image.new('RGB',(512,768),'blue').save(source)
            selected=Image.new('L',(512,768));selected.paste(255,(330,20,430,100));selected.save(mask)
            commands=[]
            def native(command,*args,**kwargs):
                commands.append(command);w=int(command[command.index('-W')+1]);h=int(command[command.index('-H')+1])
                self.assertLess(w*h,512*768);Image.new('RGB',(w,h),'red').save(command[command.index('-o')+1])
            with patch('ttv.image.instruction_edit_backend.installed',return_value=True),patch('ttv.core.optional_engines._run',side_effect=native),patch('ttv.image.image_engine.progress_tee',side_effect=lambda path,callback:callback),patch('ttv.image.instruction_edit_backend.record_runtime_validation'):
                generate(source,output,'Fix selected area','',4,1,42,512,768,1,lambda *_:None,lambda:False,model_dir_path=model_dir('mage-flow-edit-turbo-q6'),mask=mask,focus_mask=True)
            with Image.open(output) as result:
                self.assertEqual(result.size,(512,768));self.assertEqual(result.getpixel((350,50)),(255,0,0));self.assertEqual(result.getpixel((350,500)),(0,0,255))
            self.assertFalse(list(root.glob('.ttv-focus-*')))
    def test_small_region_receives_context_then_returns_with_outside_pixels_protected(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=root/'source.png';mask=root/'mask.png';proposal=root/'proposal.png'
            Image.new('RGB',(512,768),'blue').save(source)
            selection=Image.new('L',(512,768));selection.paste(255,(330,20,430,100));selection.save(mask)
            crop,box=focused_reference(source,mask)
            self.assertLess(crop.width*crop.height,512*768);self.assertEqual(crop.width%16,0);self.assertEqual(crop.height%16,0)
            Image.new('RGB',crop.size,'red').save(proposal)
            restore_focused_proposal(source,proposal,box,(512,768)).save(proposal)
            final,_=protected_composite(source,proposal,mask,0)
            self.assertEqual(final.getpixel((350,50)),(255,0,0));self.assertEqual(final.getpixel((300,50)),(0,0,255))
            self.assertEqual(final.getpixel((350,500)),(0,0,255))
    def test_empty_mask_stops_before_inference(self):
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/'source.png';mask=Path(folder)/'mask.png'
            Image.new('RGB',(512,768)).save(source);Image.new('L',(512,768)).save(mask)
            with self.assertRaises(ValueError):focused_reference(source,mask)
