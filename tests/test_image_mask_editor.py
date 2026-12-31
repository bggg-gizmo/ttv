import tempfile
import unittest
from pathlib import Path
from PySide6.QtCore import QPointF,Qt
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from PIL import Image
from ttv.image.image_worker import outpaint_canvas
from ttv.image.mask_editor import MaskCanvas


class ImageMaskTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])

    def test_mouse_paint_erase_undo_and_saved_mask_preserve_source(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=root/'source.png';target=root/'mask.png'
            Image.new('RGB',(256,128),'red').save(source);before=source.read_bytes()
            canvas=MaskCanvas(source);self.addCleanup(canvas.close);canvas.resize(512,256);canvas.show();self.app.processEvents()
            point=canvas.image_rect().center().toPoint()
            QTest.mouseClick(canvas,Qt.MouseButton.LeftButton,pos=point)
            self.assertEqual(canvas.mask.pixelColor(128,64).red(),255)
            QTest.mouseClick(canvas,Qt.MouseButton.RightButton,pos=point)
            self.assertEqual(canvas.mask.pixelColor(128,64).red(),0)
            canvas.undo();self.assertEqual(canvas.mask.pixelColor(128,64).red(),255)
            canvas.save_mask(target)
            with Image.open(target) as image:
                self.assertEqual(image.mode,'L');self.assertEqual(image.size,(256,128));self.assertEqual(image.getpixel((128,64)),255)
            canvas.invert();self.assertEqual(canvas.mask.pixelColor(128,64).red(),0)
            self.assertEqual(source.read_bytes(),before);canvas.close()

    def test_outpaint_geometry_keeps_source_exact_and_selects_only_extension(self):
        image=Image.new('RGB',(64,64),'red')
        canvas,mask=outpaint_canvas(image,dict(left=16,top=8,right=24,bottom=32))
        self.assertEqual(canvas.size,(104,104));self.assertEqual(image.size,(64,64))
        self.assertEqual(canvas.crop((16,8,80,72)).tobytes(),image.tobytes())
        self.assertEqual(mask.crop((16,8,80,72)).getextrema(),(0,0))
        self.assertEqual(mask.getpixel((0,0)),255);self.assertEqual(mask.getpixel((103,103)),255)
        for margins in ({},dict(left=7),dict(left=-8),dict(left=1024)):
            with self.assertRaises(ValueError):outpaint_canvas(image,margins)
        with self.assertRaisesRegex(ValueError,'limit'):
            outpaint_canvas(Image.new('RGB',(1024,512)),dict(left=8))
