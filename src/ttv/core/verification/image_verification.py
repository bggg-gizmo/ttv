"""Actual native Image Studio masked/preview workflow in an isolated QA profile."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback


def verify(destination,source):
    destination=Path(destination);destination.mkdir(parents=True,exist_ok=True);source=Path(source)
    os.environ.update(APPDATA=str(destination/'settings'),LOCALAPPDATA=str(destination/'local'),QT_QPA_PLATFORM='offscreen')
    from PySide6.QtWidgets import QApplication,QWidget,QFileDialog,QMessageBox
    from unittest.mock import patch
    from PIL import Image,ImageDraw
    import numpy as np
    from ttv.image.image_panel import ImageStudio
    app=QApplication.instance() or QApplication([]);owner=QWidget();pane=ImageStudio(owner,workflow_id='qa-image')
    report=dict(ok=False,frozen=bool(getattr(sys,'frozen',False)),method='Native ImageStudio handler and real CPU inference; not mouse-driven acceptance')
    started=time.monotonic();errors=[]
    try:
        index=pane.pipeline_pick.findData('dreamshaper-8')
        if index<0:raise ValueError('DreamShaper QA model is not installed')
        pane.pipeline_pick.setCurrentIndex(index);pane.mode.setCurrentIndex(pane.mode.findData('masked'))
        pane.source=source;before=hashlib.sha256(source.read_bytes()).hexdigest()
        pane.prompt.setPlainText('A blue ceramic teapot, studio photograph');pane.steps.setValue(4);pane.strength.setValue(.8)
        pane.custom_dimensions.setChecked(True);pane.width_px.setValue(256);pane.height_px.setValue(256)
        pane.cpu_threads.setValue(4);pane.seed.setValue(42);pane.lora.clear();pane.save_metadata.setChecked(False)
        pane.sampler_pick.setCurrentIndex(pane.sampler_pick.findData('dpmpp2m'));pane.guidance.setValue(7.)
        pane.preview_interval.setValue(1);pane.save_intermediates.setChecked(True)
        mask=Image.new('L',(256,256));ImageDraw.Draw(mask).rectangle((0,0,111,255),fill=255);mask.save(destination/'mask.png')
        pane.mask_path.setText(str(destination/'mask.png'));output=destination/'image.png'
        def notice(*args):errors.append(str(args[-1]));return QMessageBox.StandardButton.Ok
        with patch.object(QFileDialog,'getSaveFileName',return_value=(str(output),'PNG')),patch.object(QMessageBox,'warning',side_effect=notice),patch.object(QMessageBox,'information',side_effect=notice):
            pane.generate()
            while pane.job is not None and time.monotonic()-started<900:app.processEvents();time.sleep(.05)
        if errors:raise RuntimeError('; '.join(errors))
        if pane.job is not None:raise TimeoutError('Image Studio task did not finish')
        with Image.open(source) as image:original=np.array(image.convert('RGB'))
        with Image.open(output) as image:result=np.array(image.convert('RGB'))
        selection=np.array(mask)>0
        assert np.array_equal(original[~selection],result[~selection])
        assert np.abs(original[selection].astype(float)-result[selection]).mean()>.1
        assert before==hashlib.sha256(source.read_bytes()).hexdigest()
        assert not output.with_suffix('.json').exists()
        frames=list((destination/'image-intermediates').glob('*.png'));assert frames
        assert pane.history.count()==1 and pane.last_seed==42
        pane.seed.setValue(-1);pane.reuse_last_seed();assert pane.seed.value()==42
        report.update(ok=True,seconds=round(time.monotonic()-started,1),model='dreamshaper-8',source_unchanged=True,
                      preserved_region_exact=True,preview_frames=len(frames),seed_reused=42,output_bytes=output.stat().st_size,
                      output_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),json_metadata_written=False)
    except Exception:report['error']=traceback.format_exc()
    finally:
        if pane.job:
            pane.job.requestInterruption();pane.job.wait(30000)
        pane.save_draft();pane.close();owner.close()
        (destination/'image-verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return 0 if report['ok'] else 1
