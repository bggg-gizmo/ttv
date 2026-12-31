"""Private real-photo acceptance through native widgets and the actual ImageJob."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback

# This module is also a direct source entry point for development acceptance.


def verify(request_path):
    request=json.loads(Path(request_path).read_text(encoding='utf-8'))
    destination=Path(request['verification']);destination.mkdir(parents=True,exist_ok=True)
    os.environ.update(APPDATA=str(destination/'settings'),LOCALAPPDATA=str(destination/'local'),QT_QPA_PLATFORM='offscreen')
    from PIL import Image
    from PySide6.QtWidgets import QApplication,QWidget,QFileDialog,QMessageBox
    from unittest.mock import patch
    from ttv.image.image_panel import ImageStudio
    from ttv.image.instruction_edit_backend import model_dir,installed
    app=QApplication.instance() or QApplication([]);owner=QWidget()
    pane=ImageStudio(owner,workflow_id='qa-instruction-edit',default_mode='edit')
    source=Path(request['source']);output=Path(request['output']);identifier=request['model']
    report=dict(ok=False,model=identifier,frozen=bool(getattr(sys,'frozen',False)),
                method='Actual native model selection, generate handler, ImageJob and CPU reference editing',
                phone_server_started=False,output=str(output),resources=[])
    started=time.monotonic();notices=[]
    def notice(_parent,title,text,*_):notices.append(title+': '+text)
    try:
        if not installed(identifier):raise RuntimeError('Selected editor assets are incomplete')
        before=hashlib.sha256(source.read_bytes()).hexdigest()
        index=pane.pipeline_pick.findData(identifier)
        if index<0:raise RuntimeError('Installed editor is missing from native discovery')
        pane.pipeline_pick.setCurrentIndex(index)
        if Path(pane.model_dir.text()).resolve()!=model_dir(identifier).resolve():raise RuntimeError('Wrong selected model path')
        pane.source=source;pane.filename.setText(str(source));pane.prompt.setPlainText(request['prompt'])
        pane.negative.clear();pane.custom_dimensions.setChecked(True)
        pane.width_px.setValue(int(request.get('width',512)));pane.height_px.setValue(int(request.get('height',768)))
        pane.cpu_threads.setValue(int(request.get('threads',4)));pane.seed.setValue(int(request.get('seed',42)))
        pane.save_metadata.setChecked(False);pane.save_intermediates.setChecked(False)
        pane.preserve_subject.setChecked(bool(request.get('preserve_subject',True)))
        if request.get('mask'):
            pane.mode.setCurrentIndex(pane.mode.findData('masked'));pane.mask_path.setText(request['mask'])
            pane.mask_blur.setValue(float(request.get('mask_blur',0)));pane.focus_mask.setChecked(bool(request.get('focus_mask',False)))
        pane.lora.clear();pane.preview_interval.setValue(0)
        if 'steps' in request:pane.steps.setValue(int(request['steps']))
        if 'guidance' in request:pane.guidance.setValue(float(request['guidance']))
        output.parent.mkdir(parents=True,exist_ok=True)
        with patch.object(QFileDialog,'getSaveFileName',return_value=(str(output),'PNG')), \
             patch.object(QMessageBox,'warning',side_effect=notice), \
             patch.object(QMessageBox,'information',side_effect=notice):
            pane.generate()
            if pane.job is None:raise RuntimeError('Native editor did not start: '+'; '.join(notices))
            actual=pane.job.settings
            report['submitted_prompt']=('Preserve the reference subject identity and composition except for changes explicitly requested. ' if actual.get('preserve_subject',True) else '')+actual['prompt']
            report['edit_settings']={key:actual.get(key) for key in ('seed','steps','guidance','width','height','mask_blur','focus_mask','preserve_subject')}
            if Path(actual['model_dir']).resolve()!=model_dir(identifier).resolve():raise RuntimeError('Native request changed the selected model')
            def capture(_,message):
                with (destination/'progress.log').open('a',encoding='utf-8') as log:log.write(message+'\n')
                if message.startswith('TTV_RESOURCE '):report['resources'].append(json.loads(message.removeprefix('TTV_RESOURCE ')))
            pane.job.update.connect(capture)
            while pane.job is not None and time.monotonic()-started<14400:
                app.processEvents();time.sleep(.05)
            if pane.job is not None:raise TimeoutError('Native editing timed out')
        if notices:raise RuntimeError('; '.join(notices))
        if not output.is_file():raise RuntimeError('No saved output')
        with Image.open(output) as image:
            image.load();dimensions=image.size
            if dimensions!=(pane.width_px.value(),pane.height_px.value()):raise RuntimeError('Wrong output dimensions')
            if 'parameters' in image.info or 'prompt' in image.info:raise RuntimeError('PNG contains prompt metadata by default')
        if output.with_suffix('.json').exists():raise RuntimeError('Unrequested prompt sidecar')
        if hashlib.sha256(source.read_bytes()).hexdigest()!=before:raise RuntimeError('Source was modified')
        report.update(ok=True,source_unchanged=True,dimensions=dimensions,seed=pane.last_seed,
            native_history_count=pane.history.count(),metadata_written=False,output_bytes=output.stat().st_size,
            output_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),steps=actual['steps'],guidance=actual['guidance'])
    except Exception:report['error']=traceback.format_exc()
    finally:
        if pane.job:
            pane.job.requestInterruption()
            if not pane.job.wait(30000):raise RuntimeError('Editing worker has not stopped; keep the process for recovery')
        pane.draft_timer.stop();pane.close();owner.close()
        report['seconds']=round(time.monotonic()-started,2)
        (destination/'instruction-edit-verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return 0 if report['ok'] else 1


if __name__=="__main__":
    raise SystemExit(verify(sys.argv[1]))
