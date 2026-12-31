"""Real native Image Studio workflows in isolated QA state, including recovery."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback


def verify(destination, source, scenario):
    destination=Path(destination);destination.mkdir(parents=True,exist_ok=True);source=Path(source)
    os.environ.update(APPDATA=str(destination/'settings'),LOCALAPPDATA=str(destination/'local'),QT_QPA_PLATFORM='offscreen')
    from PySide6.QtWidgets import QApplication,QWidget,QFileDialog,QMessageBox
    from unittest.mock import patch
    from PIL import Image,ImageDraw
    import numpy as np
    from ttv.image.image_panel import ImageStudio
    from ttv.image.image_engine import image_home
    app=QApplication.instance() or QApplication([]);owner=QWidget();pane=ImageStudio(owner,workflow_id='qa-'+scenario)
    report=dict(ok=False,frozen=bool(getattr(sys,'frozen',False)),scenario=scenario,
                method='Native widgets/handlers and real CPU inference; not desktop mouse acceptance')
    started=time.monotonic();notices=[];adapter_events=[];cancelled_at_step=[]
    try:
        if scenario not in ('multi','outpaint','cancel','failure','inpaint'):raise ValueError('Unknown QA scenario')
        identifier='sd15-inpainting' if scenario=='inpaint' else 'dreamshaper-8'
        index=pane.pipeline_pick.findData(identifier)
        if index<0:raise ValueError('The exact QA model is not installed: '+identifier)
        pane.pipeline_pick.setCurrentIndex(index)
        pane.mode.setCurrentIndex(pane.mode.findData('outpaint' if scenario=='outpaint' else ('masked' if scenario=='inpaint' else 'text')))
        pane.source=source;before=hashlib.sha256(source.read_bytes()).hexdigest()
        pane.prompt.setPlainText('A red ceramic teapot on a white table, studio photograph')
        pane.custom_dimensions.setChecked(True);pane.width_px.setValue(256);pane.height_px.setValue(256)
        pane.cpu_threads.setValue(4);pane.seed.setValue(42);pane.save_metadata.setChecked(False)
        pane.lora.clear();pane.steps.setValue(20 if scenario in ('cancel','inpaint') else 4)
        pane.sampler_pick.setCurrentIndex(pane.sampler_pick.findData('dpmpp2m'));pane.guidance.setValue(7.)
        pane.preview_interval.setValue(0);pane.save_intermediates.setChecked(False)
        if scenario in ('multi','outpaint','failure'):
            pane.lora.setText(str(image_home()/'lora/lcm-sd15.safetensors'))
            pane.sampler_pick.setCurrentIndex(pane.sampler_pick.findData('lcm'));pane.guidance.setValue(1.5)
        if scenario=='multi':
            pane.lora_scale.setValue(.8)
            pane.extra_adapters.add_row(dict(file=str(image_home()/'lora/Hyper-SD15-4steps-lora.safetensors'),scale=.3))
        if scenario=='outpaint':
            pane.strength.setValue(.95)
            for side,field in pane.outpaint_margins.items():field.setValue(32 if side in ('left','right') else 0)
        if scenario=='inpaint':
            pane.strength.setValue(.95);pane.mask_blur.setValue(4)
            mask=Image.new('L',(256,256));ImageDraw.Draw(mask).rectangle((24,64,224,232),fill=255);mask.save(destination/'mask.png')
            pane.mask_path.setText(str(destination/'mask.png'))
        original_progress=pane.update_job_progress
        def observe(fraction,message):
            original_progress(fraction,message)
            if message.startswith('TTV_ADAPTERS '):adapter_events.append(json.loads(message[len('TTV_ADAPTERS '):]))
            if scenario=='cancel' and 'denoising step' in message and not cancelled_at_step:
                cancelled_at_step.append(message);pane.cancel.click()
        pane.update_job_progress=observe
        def notice(*args):notices.append(str(args[-1]));return QMessageBox.StandardButton.Ok
        output=destination/'image.png'
        def generate():
            pane.generate()
            if pane.job is None:raise RuntimeError('Native generation did not start')
            request=dict(pane.job.settings)
            assert Path(request['model_dir']).name==('sd15-inpainting' if scenario=='inpaint' else 'model')
            assert not pane.pipeline_pick.isEnabled() and not pane.extra_adapters.isEnabled()
            while pane.job is not None and time.monotonic()-started<900:app.processEvents();time.sleep(.03)
            if pane.job is not None:raise TimeoutError('Native workflow did not stop')
            return request
        with patch.object(QFileDialog,'getSaveFileName',return_value=(str(output),'PNG')),patch.object(QMessageBox,'warning',side_effect=notice),patch.object(QMessageBox,'information',side_effect=notice):
            if scenario=='failure':
                pane.lora.setText(str(destination/'not-present.safetensors'));generate()
                assert notices and not output.exists() and pane.progress.value()<100 and pane.pipeline_pick.isEnabled()
                report['failure_recovered_controls']=True;notices.clear()
                pane.lora.setText(str(image_home()/'lora/lcm-sd15.safetensors'))
            request=generate()
        if notices:raise RuntimeError('; '.join(notices))
        if scenario=='cancel':
            assert cancelled_at_step and not output.exists() and pane.progress.value()<100
            assert pane.status.text().startswith('Cancelled') and pane.pipeline_pick.isEnabled() and pane.render.isEnabled()
            report.update(cancelled_during_real_denoising=True,output_written=False,progress_after_cancel=pane.progress.value(),controls_restored=True)
        else:
            assert output.is_file() and pane.history.count()==1 and pane.last_seed==42
            assert not output.with_suffix('.json').exists()
            with Image.open(output) as image:result=np.array(image.convert('RGB'));dimensions=image.size
            if scenario=='outpaint':
                with Image.open(source) as image:original=np.array(image.convert('RGB'))
                assert dimensions==(320,256) and np.array_equal(original,result[:,32:288])
                report['source_center_preserved_exact']=True
            if scenario=='multi':
                assert adapter_events and [entry['scale'] for entry in adapter_events[-1]]==[.8,.3]
                report['actual_worker_adapters']=adapter_events[-1]
            from ttv.image.image_inspector import ImageInspector,export_image
            inspector=ImageInspector(output,request.get('source'),pane)
            if request.get('source'):inspector.compare.setChecked(True);inspector.wipe.setValue(50)
            inspector.actual_size();inspector.zoom(2);assert inspector.view.transform().m11()==2;inspector.close()
            for extension,format in (('.jpg','JPEG'),('.webp','WEBP')):
                target=destination/('export'+extension);export_image(output,target)
                with Image.open(target) as image:assert image.format==format and image.size==dimensions
            report.update(output_bytes=output.stat().st_size,output_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
                          dimensions=dimensions,metadata_written=False,inspection_comparison=True,exports=['JPEG','WebP'])
        assert before==hashlib.sha256(source.read_bytes()).hexdigest()
        report.update(ok=True,model=identifier,source_unchanged=True,seconds=round(time.monotonic()-started,1))
    except Exception:report['error']=traceback.format_exc()
    finally:
        if pane.job:pane.job.requestInterruption();pane.job.wait(30000)
        pane.save_draft();pane.close();owner.close()
        (destination/'image-workflow-verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return 0 if report['ok'] else 1


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--destination',type=Path,required=True)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--engines',type=Path,required=True)
    parser.add_argument('--scenario',choices=['multi','outpaint','cancel','failure','inpaint'],required=True)
    args=parser.parse_args();os.environ['TTV_ENGINE_ROOT']=str(args.engines.resolve())
    raise SystemExit(verify(args.destination,args.source,args.scenario))
