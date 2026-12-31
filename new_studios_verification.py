"""Actual frozen native temporal video and model-driven managed-browser workflow."""
import json,os,sys,threading,time,traceback,uuid
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path

def verify(destination,reuse_video=None):
    destination=Path(destination);destination.mkdir(parents=True,exist_ok=True)
    os.environ.update(APPDATA=str(destination/'settings'),LOCALAPPDATA=str(destination/'local'),QT_QPA_PLATFORM='offscreen')
    from PySide6.QtWidgets import QApplication
    Studio=getattr(sys.modules.get('__main__'),'Studio',None)
    if Studio is None:
        from main import Studio
    from ttv_core import save_settings
    from native_studios import TAB_NAMES
    from local_agents import WorkspaceBroker
    from harness_browser_registry import BROWSER_TOOLS
    from browser_backend import ready as browser_ready
    from video_backend import installed as temporal_installed
    from imageio_ffmpeg import count_frames_and_secs,read_frames
    from PIL import Image
    app=QApplication.instance() or QApplication([]);window=None;server=None;cancel_broker=None
    report=dict(ok=False,frozen=bool(getattr(sys,'frozen',False)),checks=[],quality_acceptance_claimed=False,prior_evidence_reused=['coding-delivery-eda6cb5','training-lifecycle-908eb22'])
    def wait(pane,timeout=3600):
        started=time.monotonic()
        while pane.active and time.monotonic()-started<timeout:app.processEvents();time.sleep(.05)
        if pane.active:pane.cancel();raise TimeoutError('Native operation exceeded verification allowance')
    def checkpoint():
        (destination/'new-studios-progress.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    try:
        # Verification output is isolated and managed by the same output resolver.
        save_settings({'output_root':str(destination/'OUTPUTS')});window=Studio(playback_device=False)
        assert [window.studio_tabs.tabText(i) for i in range(window.studio_tabs.count())]==TAB_NAMES
        assert not window.phone.is_on and not window.agent_studio.browser.isChecked()
        report['tabs']=TAB_NAMES;report['checks'].append('All 18 native tabs loaded; phone off and browser grants off');checkpoint()
        video=window.video_studio;index=video.models.findData('dreamshaper-8');assert index>=0
        assert temporal_installed();video.models.setCurrentIndex(index);video.width.setValue(256);video.height.setValue(256);video.frames.setValue(8);video.fps.setValue(4);video.seed.setValue(42)
        prompt='A small red sailboat rocking gently on a calm lake, soft sunset light, steady camera, natural subtle motion'
        if reuse_video:
            previous=json.loads(Path(reuse_video).read_text(encoding='utf-8'))
            assert previous.get('frozen') and previous.get('video',{}).get('distinct_decoded_frames',0)>1
            video.last=Path(previous['video']['output']);report['reused_frozen_video_evidence']=dict(source_commit='32e61af',report=str(reuse_video),reason='Temporal code and runtime unchanged; browser installer/verification changed only')
        else:video.prompt.setPlainText(prompt);video.generate();wait(video,7200)
        if not video.last:raise RuntimeError('Native temporal generation failed: '+video.status.text())
        frames,seconds=count_frames_and_secs(str(video.last));assert frames==8 and seconds>0
        decoder=read_frames(str(video.last),pix_fmt='rgb24');metadata=next(decoder);assert tuple(metadata['size'])==(256,256)
        pixels=[frame for frame in decoder];assert len(pixels)==8
        unique=len({__import__('hashlib').sha256(frame).hexdigest() for frame in pixels});assert unique>1
        contact=Image.new('RGB',(256*4,256*2))
        for index,pixel in enumerate(pixels):contact.paste(Image.frombytes('RGB',(256,256),pixel),((index%4)*256,(index//4)*256))
        contact.save(destination/'temporal-frames.png')
        assert (reuse_video or video.last.resolve().is_relative_to((destination/'OUTPUTS').resolve())) and not video.last.with_suffix('.json').exists()
        report['video']=dict(output=str(video.last),frames=frames,seconds=seconds,fps=metadata.get('fps'),width=256,height=256,distinct_decoded_frames=unique,prompt=prompt,offline=True,managed_output=True)
        report['checks'].append(('Reused prior actual frozen temporal inference; ' if reuse_video else 'Actual native offline CPU temporal diffusion; ')+'distinct generated frames and independently decoded managed MP4; metadata sidecar off');checkpoint()
        agent=window.agent_studio
        if not browser_ready():agent.install_browser();wait(agent,1800)
        if not browser_ready():raise RuntimeError('Browser installer failed: '+agent.log.toPlainText()[-5000:])
        workspace=destination/'agent-workspace';workspace.mkdir(exist_ok=True);marker='TTV_BROWSER_'+uuid.uuid4().hex[:12]
        page=('<html><body><h1>Controlled browser task</h1><input id="query"><button id="apply" onclick="document.getElementById(\'result\').textContent=document.getElementById(\'query\').value">Apply</button><p id="result"></p></body></html>').encode()
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):self.send_response(200);self.send_header('Content-Type','text/html');self.end_headers();self.wfile.write(page)
            def log_message(self,*args):pass
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
        denied=WorkspaceBroker(workspace)
        try:denied.call('mcp__harnessman_browser__read',{},mode='yolo');raise AssertionError('Disabled browser was accepted')
        except PermissionError:pass
        agent.workspace.setText(str(workspace));agent.models.setCurrentIndex(agent.models.findData('coder-3b'));agent.mode.setCurrentIndex(agent.mode.findData('task'));agent.browser.setChecked(True);agent.rounds.setValue(10);agent.reply_tokens.setValue(512);agent.notify.setChecked(False)
        agent.task_text.setPlainText(f'Use the granted managed-browser tools. Navigate to http://127.0.0.1:{server.server_port}, fill CSS selector #query with {marker}, click CSS selector #apply, then read the page. Only after those actual tool results return, answer with the value you read. Do not use file or command tools. Return one JSON tool request per round.')
        agent.run_agent();wait(agent,1800)
        tasks=[json.loads(p.read_text(encoding='utf-8')) for p in (agent.library.root/'tasks').glob('*.json')];task=max(tasks,key=lambda v:len(v.get('events',[]))) if tasks else None
        if not task:raise RuntimeError('Agent produced no durable task: '+agent.status.text())
        tools=[e for e in task['events'] if e.get('kind')=='tool'];names={e['name'] for e in tools}
        assert BROWSER_TOOLS<=names,(names,task.get('answer'))
        assert any(e['name'].endswith('__read') and marker in e['result'] for e in tools)
        assert agent.broker.revoked and agent.broker.browser is None and not agent.browser.isChecked()
        report['browser']=dict(model='coder-3b',actual_model_selected_tools=sorted(names),page_result_independently_checked=True,task_status=task['status'],grants_revoked=True,personal_profile_used=False)
        report['checks'].append('Actual frozen Coder selected browser navigation/fill/click/read; DOM result checked independently; Task grant revoked and owned browser closed');checkpoint()
        # Real cancellation while Chromium is waiting for a nonexistent selector.
        broker=WorkspaceBroker(workspace,['browser'],browser_root=destination/'cancel-browser');cancel_broker=broker
        broker.call('mcp__harnessman_browser__navigate',{'url':f'http://127.0.0.1:{server.server_port}'},mode='task');process=broker.browser.process
        stopped=[]
        def click():
            try:broker.call('mcp__harnessman_browser__click',{'selector':'#does-not-exist'},mode='task')
            except (InterruptedError,RuntimeError,PermissionError,OSError,ValueError):stopped.append(True)
        thread=threading.Thread(target=click);thread.start();time.sleep(.2);broker.revoke();thread.join(timeout=15)
        assert not thread.is_alive() and process.returncode is not None and stopped
        report['checks'].append('Revocation during an active actual browser action stopped its owned Windows job/process tree')
        report['ok']=True
    except Exception:report['error']=traceback.format_exc()
    finally:
        if cancel_broker:cancel_broker.revoke()
        if server:server.shutdown();server.server_close()
        if window:
            if window.agent_studio.broker:window.agent_studio.broker.revoke()
            window.close();app.processEvents()
        (destination/'new-studios-verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return 0 if report['ok'] else 1
