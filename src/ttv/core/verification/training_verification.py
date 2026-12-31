"""Native packaged import, selection and inference of an actually trained adapter."""
import json,os,sys,time,traceback
from pathlib import Path

def verify(destination,source):
    destination=Path(destination);destination.mkdir(parents=True,exist_ok=True)
    os.environ.update(APPDATA=str(destination/'settings'),LOCALAPPDATA=str(destination/'local'),QT_QPA_PLATFORM='offscreen')
    from PySide6.QtWidgets import QApplication,QWidget
    from ttv.core.studio_service import StudioService
    from ttv.ui.native_studios import ChatPane
    from ttv.training.training_panel import TrainingPane
    from ttv.training.model_training import import_adapter,card,worker
    from ttv.voice.ttv_core import save_settings
    app=QApplication.instance() or QApplication([]);owner=QWidget();owner.local_studio=StudioService(destination/'studio-state')
    report=dict(ok=False,frozen=bool(getattr(sys,'frozen',False)),method='Native training adapter import and exact trained-model selection in ChatPane; actual local generation')
    pane=None;training=None;started=time.monotonic()
    try:
        assert worker().is_file();save_settings({'output_root':str(destination/'outputs')})
        info=import_adapter(owner.local_studio.root,source)
        pane=ChatPane(owner);training=TrainingPane(owner)
        model='trained:'+info['id'];index=pane.models.findData(model);assert index>=0
        assert training.adapters.findData(model)>=0
        pane.models.setCurrentIndex(index);pane.reply.setValue(32);pane.context.setValue(2048);pane.temperature.setValue(.1)
        pane.message.setPlainText('What is TTV?');pane.send()
        while pane.active and time.monotonic()-started<900:app.processEvents();time.sleep(.05)
        if pane.active:pane.cancel();raise TimeoutError('Trained adapter generation timed out')
        current=owner.local_studio.library.get(pane.card['id']);answers=[m for m in current['messages'] if m['role']=='assistant']
        assert answers and answers[-1]['content'].strip() and answers[-1]['model']==model
        assert card(owner.local_studio.root,info['id'])['inference_verified']
        report.update(ok=True,base_id=info['base_id'],rank=info['rank'],trained_parameters=info['trainable_parameters'],
            adapter_sha256=info['adapter_sha256'],actual_text_nonempty=True,selected_adapter_exact=True,seconds=round(time.monotonic()-started,2),quality_acceptance_claimed=False)
    except Exception:report['error']=traceback.format_exc()
    finally:
        if pane:
            if pane.active:pane.cancel()
            pane.timer.stop();pane.draft_timer.stop();pane.close()
        if training:training.timer.stop();training.close()
        owner.local_studio.close();owner.close();(destination/'training-native-verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return 0 if report['ok'] else 1
