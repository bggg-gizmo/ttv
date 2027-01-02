"""Opt-in P0 ordinary native Send/Cancel acceptance with synthetic history only.

This is NOT run at startup. Heavy model validation requires owner approval.
"""
from pathlib import Path
import ctypes
import hashlib
import json
import os
import socket
import struct
import sys
import threading
import time


def listeners(pids):
    """Read IPv4/IPv6 listeners belonging only to this validation's processes."""
    if os.name!='nt':raise RuntimeError('Live reference-PC acceptance requires Windows')
    query=ctypes.WinDLL('iphlpapi').GetExtendedTcpTable
    query.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong),ctypes.c_int,ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong]
    result=[]
    for family,row_size,pid_offset,port_offset in [(2,24,20,8),(23,56,52,20)]:
        size=ctypes.c_ulong();query(None,ctypes.byref(size),False,family,3,0)
        data=ctypes.create_string_buffer(size.value)
        status=query(data,ctypes.byref(size),False,family,3,0)
        if status!=0:raise OSError(status,f'Cannot verify TCP listener ownership (family {family})')
        count=struct.unpack_from('<I',data.raw)[0]
        for i in range(count):
            offset=4+i*row_size;pid=struct.unpack_from('<I',data.raw,offset+pid_offset)[0]
            if pid not in pids:continue
            address=socket.inet_ntop(socket.AF_INET,data.raw[offset+4:offset+8]) if family==2 else socket.inet_ntop(socket.AF_INET6,data.raw[offset:offset+16])
            port=socket.ntohs(struct.unpack_from('<I',data.raw,offset+port_offset)[0]&65535)
            result.append(dict(pid=pid,address=address,port=port))
    return result


def synthetic_history():
    sizes=[9000,8000,7000,6000,5000,4500,4000,3500,2500,2500,1500,1400,1300,1200,1100,1000,900]
    sizes.append(63505-sum(sizes))
    history=[dict(role='user' if i%2==0 else 'assistant',content=f'Synthetic earlier fact {i}.') for i in range(64)]
    for i,size in enumerate(sizes):
        prefix=f'Synthetic item {i}. '
        history.append(dict(role='user' if i%2==0 else 'assistant',content=prefix+'x'*(size-len(prefix))))
    for i in range(76,82):history[i].update(turn_id=f'synthetic-prior-{i}',status='pending')
    assert len(history)==82 and sum(len(m['content'].encode()) for m in history[64:])==63505
    return history


def verify_chat_export(folder, card_id, answer_content):
    """Check the actual native ChatPane export names and contents."""
    artifact=Path(folder)/f'TTV-chat-{card_id[:8]}.json'
    companion=artifact.with_suffix('.txt')
    exported=json.loads(artifact.read_text(encoding='utf-8'))
    assert exported['messages'][-1]['content']==answer_content,'Exported answer differs'
    assert answer_content in companion.read_text(encoding='utf-8'),'TXT companion missing answer'
    return artifact,companion


def verify(destination,model,history_kind='fresh',thinking=True,cancel_phase=None,resume_only=False):
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication,QPushButton
    from ttv.ui.desktop import Studio
    from ttv.core.output_paths import output_dir
    from ttv.core.host_output import desktop_output
    from ttv.voice.ttv_core import read_settings
    from unittest.mock import patch
    import subprocess
    destination=Path(destination);destination.mkdir(parents=True,exist_ok=True)
    os.environ.update(APPDATA=str(destination/'settings'),LOCALAPPDATA=str(destination/'local'),HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
    if not getattr(sys,'frozen',False):raise RuntimeError('This gate must run inside the candidate executable')
    report=dict(ok=False,frozen=True,model=model,history_kind=history_kind,thinking=thinking,cancel_phase=cancel_phase,
                resume_only=resume_only,owner_profile_used=False,checks=[],workers=[])
    window=None;app=QApplication.instance() or QApplication([]);tracked=[];original_popen=subprocess.Popen
    started=time.monotonic();state=dict(started=False,job=None,cancel_requested=None,followup=False,last_tick=None,max_gap=0.,terminal=False)
    def checkpoint():
        path=destination/('native-chat-resume.json' if resume_only else 'native-chat-live.json')
        temporary=path.with_suffix('.partial');temporary.write_text(json.dumps(report,indent=2),encoding='utf-8');temporary.replace(path)
    def observe(argv,*args,**kwargs):
        process=original_popen(argv,*args,**kwargs)
        if isinstance(argv,(list,tuple)) and Path(argv[0]).name.lower()=='llama-server.exe':
            def value(flag):return argv[argv.index(flag)+1] if flag in argv else None
            row=dict(pid=process.pid,model_file=Path(value('--model')).name,context=value('--ctx-size'),
                batch=value('--batch-size'),ubatch=value('--ubatch-size'),no_repack='--no-repack' in argv,
                host=value('--host'),authenticated='--api-key' in argv,reasoning=value('--reasoning'),reasoning_budget=value('--reasoning-budget'),
                started_seconds=round(time.monotonic()-started,3))
            report['workers'].append(row);tracked.append(process)
            owned=destination/'owned-workers.json'
            owned.write_text(json.dumps(dict(host_pid=os.getpid(),workers=report['workers'])),encoding='utf-8')
        return process
    def capture_result(label):
        # Capture only the isolated synthetic TTV window, never the owner's desktop.
        if not window or not window.isVisible():return
        try:
            folder=desktop_output()/'P0 Test Screenshots';folder.mkdir(parents=True,exist_ok=True)
            image=folder/f'{destination.name}-{label}.png'
            assert not image.exists(),'Existing screenshot preserved'
            pixmap=window.grab()
            assert not pixmap.isNull() and pixmap.save(str(image),'PNG'),'Qt window capture failed'
            report.setdefault('screenshots',[]).append(dict(name=image.name,sha256=hashlib.sha256(image.read_bytes()).hexdigest(),width=pixmap.width(),height=pixmap.height()))
        except Exception as error:
            report.setdefault('screenshot_errors',[]).append(f'{type(error).__name__}: {error}')
    def finish(error=None):
        state['terminal']=True;report.update(ok=error is None,error=error,elapsed_seconds=round(time.monotonic()-started,3),max_gui_tick_gap_seconds=round(state['max_gap'],3))
        capture_result('resume' if resume_only else ('error' if error else 'complete'))
        report['worker_exit_codes']=[p.poll() for p in tracked];checkpoint()
        if window:window.close()
        app.quit()
    def send():
        buttons=[b for b in pane.findChildren(QPushButton) if b.text()=='Send']
        assert len(buttons)==1
        pane.message.setPlainText('Reply briefly with OK and acknowledge the synthetic conversation.')
        buttons[0].click();assert pane.job_id
        state['job']=pane.job_id
    def tick():
        if state['terminal']:return
        try:
            now=time.monotonic()
            if state['last_tick'] is not None:state['max_gap']=max(state['max_gap'],now-state['last_tick'])
            state['last_tick']=now
            assert not window.phone.is_on,'Optional remote access became enabled'
            endpoints=listeners({os.getpid(),*[p.pid for p in tracked]})
            assert all(e['address'] in ('127.0.0.1','::1') for e in endpoints),'External listener found'
            report['observed_listeners']=endpoints
            job=pane.service.job(state['job']);report['job_status']=job['status'];report['last_phase']=job['message']
            if now-started>5000:raise TimeoutError('Live workflow exceeded bounded acceptance duration')
            if cancel_phase and not state['cancel_requested'] and not state['followup']:
                phase=job['message'];saved=pane.service.library.get(pane.card['id'])
                ready=(cancel_phase=='loading' and 'Loading GGUF on CPU' in phase or
                       cancel_phase=='memory' and bool(saved.get('memory_checkpoint')) and 'Memory batch' in phase or
                       cancel_phase=='generation' and bool(job.get('stream_text')))
                if ready:
                    report['checkpoint_at_cancel']=saved.get('memory_checkpoint');report['provenance_at_cancel']=len(saved.get('memory_provenance',[]))
                    state['cancel_requested']=now;pane.cancel_button.click()
            if job['status'] in ('queued','running'):
                if state['cancel_requested'] and not state['followup'] and now-state['cancel_requested']>10:raise AssertionError('Cancel did not reach terminal state within 10 seconds')
                return
            if pane.active:return # native poll must consume terminal state itself
            assert all(p.poll() is not None for p in tracked),'Owned model worker survived terminal task'
            card=pane.service.library.get(pane.card['id']);assert not any(m.get('status')=='pending' for m in card['messages'])
            if state['cancel_requested'] and not state['followup']:
                assert job['status']=='cancelled',job['message']
                assert pane.message.toPlainText(),'Cancelled draft was not restored'
                report['cancel_elapsed_seconds']=round(now-state['cancel_requested'],3)
                report['cancel_verified']=True;capture_result('cancelled');state['followup']=True;send();return
            assert job['status']=='complete',job['message']
            answer=card['messages'][-1];assert answer['role']=='assistant' and answer['content'].strip()
            assert 'OK' in answer['content'].upper(),'Expected short answer missing'
            assert answer['model']==model and pane.models.currentData()==model
            assert pane.context.value()==2048 and pane.reply.value()==512 and pane.thinking_toggle.isChecked()==thinking
            from ttv.models.studio_models import model_path
            for worker in report['workers']:
                assert worker['model_file']==model_path(model).name and worker['host']=='127.0.0.1' and worker['authenticated']
                assert worker['context']=='2048'
                if '27b' in model:assert worker['batch']=='32' and worker['ubatch']=='32' and worker['no_repack']
                else:assert worker['batch']=='128'
                if not thinking:assert worker['reasoning']=='off'
                elif '27b' in model:assert worker['reasoning_budget']=='256'
            assert bool(answer.get('model_reasoning'))==(thinking and model.startswith('qwen35')),'Thinking output mismatch'
            assert answer['content'] in pane.history.toPlainText(),'Final answer not present in transcript'
            from PySide6.QtGui import QTextCursor,QTextDocument
            document=pane.history.document();end=QTextCursor(document);end.movePosition(QTextCursor.MoveOperation.End)
            found=document.find(answer['content'],end,QTextDocument.FindFlag.FindBackward)
            assert not found.isNull() and pane.history.cursorRect(found).intersects(pane.history.viewport().rect()),'Final answer is outside the visible transcript viewport'
            assert not pane.message.toPlainText() and pane.stream_reply.isHidden(),'Composer contains reply or legacy stream widget is visible'
            assert pane.activity.text().strip()=='Idle','Terminal status is not Idle'
            report.update(final_answer_in_viewport=True,composer_empty=True,terminal_idle=True)
            assert pane.service.library.get_draft(card['id']).get('text','')=='','Completed draft was not cleared'
            assert Path(read_settings()['output_root'])==desktop_output()
            artifact,companion=verify_chat_export(output_dir('chat',read_settings()['output_root']),card['id'],answer['content'])
            report['host_txt_sha256']=hashlib.sha256(companion.read_bytes()).hexdigest()
            assert state['max_gap']<2,'GUI heartbeat gap exceeded 2 seconds'
            expected_workers=2 if state['followup'] else 1
            assert len(tracked)==expected_workers,'Unexpected owned backend restart; inspect reasoning/context compatibility'
            if history_kind=='long':assert card.get('memory_checkpoint') and card.get('memory_provenance'),'Automatic memory did not checkpoint'
            report.update(final_answer_chars=len(answer['content']),final_reasoning_chars=len(answer.get('model_reasoning','')),
                visible_final_answer=True,pending_turns=0,selected_model_verified=True,host_artifact_sha256=hashlib.sha256(artifact.read_bytes()).hexdigest(),
                context=2048,reply_tokens=512,auto_memory=card['auto_memory'],handoffs=card['allow_handoffs'],memory_fragments=len(card.get('memory_provenance',[])),
                performance=card.get('performance',{}),context_info=card.get('context_info',{}),card_id=card['id'])
            from ttv.core.render_guard import inference_slot
            acquired=threading.Event()
            def probe_lock():
                deadline=time.monotonic()+2
                try:
                    with inference_slot(lambda:time.monotonic()>deadline):acquired.set()
                except InterruptedError:pass
            probe=threading.Thread(target=probe_lock);probe.start();probe.join(3)
            assert acquired.is_set(),'Inference slot remained locked'
            report['lock_released']=True;finish()
        except Exception as error:finish(f'{type(error).__name__}: {error}')
    try:
        with patch('ttv.chat.persona_chat.subprocess.Popen',side_effect=observe):
            window=Studio(playback_device=False);window.setWindowTitle('TTV — P0 isolated synthetic validation')
            pane=window.chat_studio;window.studio_tabs.setCurrentWidget(pane);window.show()
            assert not tracked and not listeners({os.getpid()}) and not window.phone.is_on
            report['idle_no_worker_or_listener']=True;report['phone_disabled']=True
            if resume_only:
                original=json.loads((destination/'native-chat-live.json').read_text())
                assert pane.card['id']==original['card_id'] and pane.models.currentData()==model
                assert pane.thinking_toggle.isChecked()==thinking and pane.context.value()==2048 and pane.reply.value()==512
                assert Path(read_settings()['output_root'])==desktop_output();report['restart_preferences_verified']=True;finish()
            else:
                assert pane.models.findData(model)>=0,'Exact selected model not installed'
                pane.models.setCurrentIndex(pane.models.findData(model));pane.context.setValue(2048);pane.reply.setValue(512)
                pane.thinking_toggle.setChecked(thinking);pane.auto_memory.setChecked(True);pane.memory_batches.setValue(2);pane.routing.setChecked(True)
                pane.card=pane.service.library.save(dict(pane.card,messages=synthetic_history() if history_kind=='long' else [],summarized_count=64 if history_kind=='long' else 0,summary='Synthetic earlier facts.' if history_kind=='long' else ''))
                pane.show_card();pane.models.setCurrentIndex(pane.models.findData(model));pane.context.setValue(2048);pane.reply.setValue(512)
                pane.thinking_toggle.setChecked(thinking);pane.auto_memory.setChecked(True);pane.routing.setChecked(True);pane.memory_batches.setValue(2)
                window.outputs_studio.use_desktop();assert Path(read_settings()['output_root'])==desktop_output()
                timer=QTimer(window);timer.timeout.connect(tick);timer.start(100)
                send();app.exec()
    except Exception as error:finish(f'{type(error).__name__}: {error}')
    finally:
        # Only this validation's job may be cancelled. Never enumerate/kill an
        # owner's process. The external controller preserves timeout evidence.
        if window and 'pane' in locals() and pane.active:pane.cancel()
    return 0 if report['ok'] else 1
