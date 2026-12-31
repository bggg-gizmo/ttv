import hashlib
from pathlib import Path
import tempfile
import unittest
from PIL import Image,PngImagePlugin
from PySide6.QtWidgets import QApplication
from ttv.image.image_inspector import ImageInspector,export_image


class ImageInspectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])

    def test_exports_real_formats_without_prompts_or_overwriting_source(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=root/'source.png';info=PngImagePlugin.PngInfo();info.add_text('prompt','private example')
            Image.new('RGBA',(64,64),(255,0,0,128)).save(source,pnginfo=info);before=source.read_bytes()
            for suffix,format in [('.png','PNG'),('.jpg','JPEG'),('.webp','WEBP')]:
                target=root/('export'+suffix);export_image(source,target)
                with Image.open(target) as image:
                    self.assertEqual(image.format,format);self.assertEqual(image.size,(64,64));self.assertNotIn('prompt',image.info)
                    if format=='JPEG':self.assertEqual(image.mode,'RGB');self.assertGreater(image.getpixel((0,0))[1],90)
                self.assertFalse(target.with_suffix('.json').exists())
                with self.assertRaisesRegex(ValueError,'new export'):export_image(source,target)
            with self.assertRaises(ValueError):export_image(source,source)
            self.assertEqual(source.read_bytes(),before)

    def test_comparison_slider_reveals_source_and_result_without_rewriting_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=root/'source.png';result=root/'result.png'
            Image.new('RGB',(64,64),'red').save(source);Image.new('RGB',(64,64),'blue').save(result)
            before=hashlib.sha256(result.read_bytes()).hexdigest()
            inspector=ImageInspector(result,source);self.addCleanup(inspector.close)
            inspector.compare.setChecked(True);inspector.wipe.setValue(50)
            pix=inspector.item.pixmap().toImage()
            self.assertEqual(pix.pixelColor(5,5).name(),'#ff0000');self.assertEqual(pix.pixelColor(60,5).name(),'#0000ff')
            inspector.actual_size();inspector.zoom(2);self.assertEqual(inspector.view.transform().m11(),2)
            self.assertEqual(hashlib.sha256(result.read_bytes()).hexdigest(),before)
