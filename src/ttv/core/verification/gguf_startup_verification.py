"""Actual frozen local GGUF startup and paired inference acceptance."""
import json
import os
from pathlib import Path
import re
import shutil
import sys
import threading
import time

TARGETS = {'coder-7b-unrestricted': (8192, 32),
           'qwen35-27b-uncensored-iq3xxs': (2048, 96)}


def verify(destination, model, selectors_only=False, no_think=False):
    """Run only an explicit QA request; never provision models or grant tools."""
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    os.environ.update(APPDATA=str(destination/'settings'), LOCALAPPDATA=str(destination/'local'),
                      QT_QPA_PLATFORM='offscreen', TTV_INFERENCE_LOCK=str(destination/'inference.lock'),
                      TTV_OUTPUT_ROOT=str(destination/'outputs'))
    report = dict(ok=False, frozen=bool(getattr(sys,'frozen',False)), model=model,
                  mode='selectors' if selectors_only else 'paired_inference', state='starting')
    path = destination/'gguf-startup-verification.json'
    started = time.monotonic()
    memory = {'minimum_available_bytes': None, 'next_check': 0, 'low_since': None, 'reason': None}
    guard_lock = threading.Lock()
    checkpoint_lock = threading.Lock()

    def checkpoint(final=False):
        # On Windows a live reader/antivirus can briefly hold the previous
        # receipt open without delete sharing. Telemetry must never abort
        # a healthy model load. Retry final evidence writes more persistently.
        delays = (0,.05,.1,.2,.4,1,2,3) if final else (0,.05,.1)
        with checkpoint_lock:
            temp = path.with_suffix('.partial')
            for delay in delays:
                if delay:time.sleep(delay)
                try:
                    temp.write_text(json.dumps(report,indent=2),encoding='utf-8')
                    temp.replace(path)
                    return True
                except PermissionError:
                    if final and delay==delays[-1]:raise
            return False

    try:
        if not report['frozen']:
            raise RuntimeError('Packaged verification requires the frozen application')
        if model not in TARGETS:
            raise ValueError('Select an explicitly supported verification model')
        from ttv.models.studio_models import installed,model_path
        from ttv.models.gguf_resources import load_plan,memory_status,cpu_launch_flags,reasoning_launch_flags
        from ttv.models.gguf_session import loading_budget_seconds,turn_session
        assert installed(model), 'Exact QA model is not registered/installed'
        if selectors_only:
            from PySide6.QtWidgets import QApplication
            from ttv.ui.desktop import Studio
            app = QApplication.instance() or QApplication([])
            window = Studio(playback_device=False)
            try:
                checks = []
                for name,pane,context,reply in (
                        ('GGUF Chat',window.chat_studio,window.chat_studio.context,window.chat_studio.reply),
                        ('Personas',window.persona_studio,window.persona_studio.context,window.persona_studio.reply),
                        ('Agent Studio',window.agent_studio,window.agent_studio.context_tokens,window.agent_studio.reply_tokens)):
                    idx = pane.models.findData(model)
                    assert idx >= 0, name
                    context.setValue(4096);reply.setValue(1024)
                    pane.models.setCurrentIndex(idx)
                    assert context.value()==4096 and reply.value()==1024, 'Saved values changed on restoration'
                    pane.models.activated.emit(idx)
                    expected=(2048,512) if model.startswith('qwen35-27b-uncensored-') else (4096,1024)
                    assert (context.value(),reply.value())==expected,name
                    context.setValue(3072);reply.setValue(768)
                    assert (context.value(),reply.value())==(3072,768)
                    checks.append(dict(studio=name,selected=pane.models.currentData(),defaults=list(expected)))
                assert not window.phone.is_on and not window.agent_studio.read.isChecked() and not window.agent_studio.write.isChecked()
                report.update(ok=True,state='complete',checks=checks,phone_off=True,agent_permissions_off=True)
            finally:
                window.close()
                app.quit()
            return 0

        from ttv.chat.persona_chat import complete
        from ttv.voice.ttv_core import settings_file
        context,tokens = TARGETS[model]
        resources=load_plan(model_path(model))
        report.update(state='loading',context_tokens=context,model_bytes=resources['model_bytes'],
                      shards=resources['shards'],cpu_launch_flags=cpu_launch_flags(model),
                      reasoning_launch_flags=reasoning_launch_flags(model,tokens,no_think),thinking_disabled_requested=no_think,
                      startup_budget_seconds=loading_budget_seconds(resources['model_bytes']),
                      starting_available_bytes=resources.get('available_bytes'))
        memory['minimum_available_bytes']=resources.get('available_bytes')
        checkpoint()

        def cancelled():
            with guard_lock:
                now=time.monotonic()
                if memory['reason']:return True
                if now-started>1200:
                    memory['reason']='bounded QA duration';return True
                if now<memory['next_check']:return False
                memory['next_check']=now+2
                available=memory_status().get('available_bytes')
                if available is not None:
                    minimum=memory['minimum_available_bytes']
                    memory['minimum_available_bytes']=min(available,minimum) if minimum is not None else available
                    if available<768*1024**2:
                        if memory['low_since'] is None:memory['low_since']=now
                        elif now-memory['low_since']>10:
                            memory['reason']='sustained low available physical memory';return True
                    else:memory['low_since']=None
                from ttv.models.gguf_session import check_inference_storage
                try:memory['drive_free_bytes']=check_inference_storage([destination,Path(sys.executable)])
                except OSError as error:
                    memory['reason']=str(error);return True
                return False

        last_report=[0.0]
        def progress(fraction,message):
            now=time.monotonic()
            if now-last_report[0]>=5 or fraction>=1:
                report.update(progress=message,elapsed_seconds=round(now-started,3),
                              minimum_available_bytes=memory['minimum_available_bytes'])
                checkpoint()
                last_report[0]=now

        def one(label):
            report['state']=label;checkpoint()
            prompt=('/no_think\n' if no_think else '')+'Reply with one word: OK.'
            counts=dict(reasoning_chars=0,answer_chars=0)
            report[label+'_stream']=counts
            def on_reasoning(chunk):
                counts['reasoning_chars']+=len(chunk)
                progress(.2,'Receiving model-provided reasoning; awaiting final answer')
            def on_answer(chunk):
                counts['answer_chars']+=len(chunk)
                progress(.2,'Receiving final answer')
            result=complete([dict(role='user',content=prompt)],model_id=model,progress=progress,
                            cancelled=cancelled,temperature=0,max_tokens=tokens,
                            context_tokens=context,return_metadata=True,on_reasoning=on_reasoning,on_chunk=on_answer)
            text=result.get('text','').strip()
            outcome=dict(nonempty=bool(text),expected_word=bool(re.search(r'\bok\b',text,re.I)),
                         performance=result['performance'],usage=result['usage'],
                         resources=result['resources'])
            report[label]=outcome;checkpoint()
            assert outcome['nonempty'] and outcome['expected_word'], 'No complete expected QA reply'
            if no_think:
                assert result['resources']['thinking_disabled'] and counts['reasoning_chars']==0, 'Thinking was not disabled by the actual model switch'
        with turn_session(cancelled,progress) as session:
            one('fresh_process')
            pid=session.entry['process'].pid
            one('hot_reused')
            report['same_owned_process']=session.entry['process'].pid==pid
            assert report['same_owned_process']
            # Exercise the normal persisted chat flow, using its saved default
            # rather than a test-only override. Keep the same owned model.
            from ttv.chat.persona_chat import PersonaLibrary
            library=PersonaLibrary(destination/'studio'/'personas')
            card=library.save(dict(name='Verification chat',mode='chat',messages=[],
                                   system_prompt='Give the short requested answer.',model=model,
                                   context_tokens=context,max_tokens=tokens,temperature=0,
                                   auto_memory=False,allow_handoffs=False,thinking_enabled=not no_think))
            report['state']='native_saved_reply';checkpoint()
            card=library.chat(card['id'],'Reply with one word: OK.',model,progress,cancelled)
            result=card['messages'][-1]
            answer=result.get('content','').strip();reasoning=result.get('model_reasoning','')
            assert result['role']=='assistant' and result['model']==model and re.search(r'\bok\b',answer,re.I)
            if no_think:assert not reasoning
            report['native_saved_reply']=dict(nonempty=bool(answer),expected_word=True,reasoning_chars=len(reasoning),
                                             answer_chars=len(answer),thinking_enabled=card.get('thinking_enabled',True),
                                             same_owned_process=session.entry['process'].pid==pid)
            assert report['native_saved_reply']['same_owned_process']
            checkpoint()
        report['owned_process_closed']=session.entry is None
        assert report['owned_process_closed']
        report['startup_log_present']=(settings_file().parent/'gguf-startup-last.log').is_file()
        assert report['startup_log_present']
        # Render the actual stored result in the native chat pane after the
        # backend has closed, so UI verification does not compete for model RAM.
        from PySide6.QtWidgets import QApplication,QWidget
        from ttv.core.studio_service import StudioService
        from ttv.ui.native_studios import ChatPane
        app=QApplication.instance() or QApplication([])
        owner=QWidget();owner.local_studio=StudioService(destination/'studio')
        pane=None
        try:
            pane=ChatPane(owner);pane.card=owner.local_studio.library.get(card['id'])
            pane.resize(900,680);pane.show();pane.show_card();app.processEvents()
            assert answer in pane.history.toPlainText()
            assert pane.reasoning_view.toPlainText()==reasoning
            assert pane.reasoning_panel.isHidden()==(not bool(reasoning))
            report['native_rendered_delivery']=dict(answer_visible=True,reasoning_separate=True,
                                                   reasoning_visible=bool(reasoning),selected_model=pane.models.currentData())
            assert pane.models.currentData()==model
        finally:
            if pane:
                pane.timer.stop();pane.draft_timer.stop();pane.close()
            owner.local_studio.close();owner.close();app.quit()
        report.update(ok=True,state='complete',quality_acceptance_claimed=False)
    except Exception as error:
        report.update(state='failed',error=f'{type(error).__name__}: {error}')
    finally:
        report.update(elapsed_seconds=round(time.monotonic()-started,3),
                      minimum_available_bytes=memory['minimum_available_bytes'],cancel_reason=memory['reason'])
        checkpoint(final=True)
    return 0 if report['ok'] else 1
