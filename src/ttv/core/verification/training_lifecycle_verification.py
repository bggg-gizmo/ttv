"""Actual native dataset -> weight adaptation -> checkpoint resume -> adapter reuse."""
import json,os,sys,time,traceback
from pathlib import Path

def verify(destination):
    destination=Path(destination);destination.mkdir(parents=True,exist_ok=True)
    os.environ.update(APPDATA=str(destination/'settings'),LOCALAPPDATA=str(destination/'local'),QT_QPA_PLATFORM='offscreen')
    from PySide6.QtWidgets import QApplication,QWidget,QTabWidget
    from ttv.core.studio_service import StudioService
    from ttv.training.training_panel import TrainingPane
    from ttv.ui.native_studios import ChatPane
    from ttv.training.model_training import export_adapter,import_adapter,card
    from ttv.voice.ttv_core import save_settings
    app=QApplication.instance() or QApplication([]);owner=QWidget();owner.local_studio=StudioService(destination/'studio')
    report=dict(ok=False,frozen=bool(getattr(sys,'frozen',False)),method='Actual native TrainingPane dataset, start, checkpoint resume, export/import and exact adapter ChatPane generation',quality_acceptance_claimed=False)
    training=None;chat=None
    def wait(pane):
        start=time.monotonic()
        while pane.active and time.monotonic()-start<1200:app.processEvents();time.sleep(.05)
        if pane.active:pane.cancel();raise TimeoutError('Native training lifecycle operation exceeded its allowance')
    try:
        save_settings({'output_root':str(destination/'outputs')});owner.studio_tabs=QTabWidget(owner)
        training=TrainingPane(owner);chat=ChatPane(owner);owner.chat_studio=chat
        owner.studio_tabs.addTab(training,'Model Training');owner.studio_tabs.addTab(chat,'GGUF Chat')
        records=[{'prompt':'What is TTV?','completion':'TTV is an offline-first CPU creative suite.'},{'prompt':'Does TTV require CUDA?','completion':'The reference CPU workflow does not require CUDA.'},{'prompt':'What does a checkpoint preserve?','completion':'A checkpoint preserves adapter, optimizer and random state for genuine training recovery.'}]
        dataset=training.store.create(records,'Native lifecycle project documentation')
        training.refresh();training.datasets.setCurrentIndex(training.datasets.findData(dataset['id']))
        training.steps.setValue(1);training.sequence.setValue(64);training.rank.setValue(4);training.threads.setValue(4)
        training.name.setText('Native lifecycle adapter');training.start();wait(training)
        first=training.latest
        assert first and first['status']=='completed' and first['parameter_delta_l1']>0
        checkpoint=Path(first['checkpoint']);assert all((checkpoint/name).is_file() for name in ('adapter_model.safetensors','optimizer.pt','rng.pt','training-state.json'))
        training.steps.setValue(2);training.start();wait(training);resumed=training.latest
        assert resumed and resumed['step']==2 and resumed['parameter_delta_l1']>0
        exported=export_adapter(owner.local_studio.root,resumed['model_id'].removeprefix('trained:'),destination/'exports')
        imported=import_adapter(owner.local_studio.root,exported);training.refresh()
        model='trained:'+imported['id'];training.adapters.setCurrentIndex(training.adapters.findData(model));training.use_adapter()
        assert chat.models.currentData()==model and owner.studio_tabs.currentWidget() is chat
        chat.reply.setValue(32);chat.context.setValue(2048);chat.temperature.setValue(.1);chat.message.setPlainText('What is TTV?');chat.send();wait(chat)
        current=owner.local_studio.library.get(chat.card['id']);answer=current['messages'][-1]
        assert answer['role']=='assistant' and answer['content'].strip() and answer['model']==model
        assert card(owner.local_studio.root,imported['id'])['inference_verified']
        report.update(ok=True,steps_initial=first['step'],steps_resumed=resumed['step'],initial_delta_l1=first['parameter_delta_l1'],resumed_delta_l1=resumed['parameter_delta_l1'],trainable_parameters=first['trainable_parameters'],rank=first['rank'],resources=first.get('resources',{}),evaluation_before=first.get('evaluation_before'),evaluation_after=resumed.get('evaluation_after'),checkpoint_state_verified=True,adapter_export_import_verified=True,exact_selected_adapter_generated=True,base_id=first['base_id'])
    except Exception:report['error']=traceback.format_exc()
    finally:
        for pane in (training,chat):
            if pane:
                if pane.active:pane.cancel()
                pane.timer.stop()
                if hasattr(pane,'draft_timer'):pane.draft_timer.stop()
        owner.local_studio.close();owner.close()
        (destination/'training-lifecycle-verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return 0 if report['ok'] else 1
