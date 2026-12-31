"""Portable isolated Playwright runtime and task-owned Harnessman browser process."""

from ttv.core.paths import worker_path
import json,os,queue,shutil,subprocess,sys,threading,time
from pathlib import Path
VERSION='1.56.0'

def home():
    from ttv.models.studio_models import engines
    return engines()/'browser'
def ready():return (home()/'ready.json').is_file() and (home()/'site-packages/playwright/__init__.py').is_file()
def install(progress=lambda *_:None,cancelled=lambda:False):
    from ttv.image.image_engine import image_python,_environment
    from ttv.core.optional_engines import _uv,_run
    from ttv.core.edit_asset_lock import installation_slot
    root=home();root.mkdir(parents=True,exist_ok=True)
    with installation_slot(root):
        if ready():return root
        if shutil.disk_usage(root).free<3*1024**3:raise OSError('Keep space for the isolated browser plus a 2 GiB output reserve')
        env=_environment();env['PLAYWRIGHT_BROWSERS_PATH']=str(root/'chromium');env['UV_NO_CACHE']='1'
        # proper-lockfile assumes millisecond/one-second mtimes. FAT32 rounds
        # to two seconds, otherwise a legitimate heartbeat appears compromised.
        # Preserve the same directory lock and stale timeout; align only its
        # timestamp object and filesystem write, rather than disabling locking.
        preload=root/'fat32-lock-clock.cjs'
        preload.write_text("const fs = require('fs');\nconst original = fs.utimes;\nfs.utimes = function(path, atime, mtime, callback) {\n  if (String(path).endsWith('__dirlock') && mtime instanceof Date) {\n    mtime.setTime(Math.floor(mtime.getTime() / 2000) * 2000);\n  }\n  return original.call(fs, path, atime, mtime, callback);\n};\n",encoding='utf-8')
        env['NODE_OPTIONS']='--require "'+preload.as_posix()+'"'
        if not (root/'site-packages'/('playwright-'+VERSION+'.dist-info')).is_dir():
            _run([str(_uv(progress,cancelled)),'pip','install','--python',str(image_python()),'--target',str(root/'site-packages'),'--no-cache','playwright=='+VERSION],progress,cancelled,env,timeout=1800)
        bootstrap=root/'install-browser.py';bootstrap.write_text("import sys\nfrom pathlib import Path\nsys.path.insert(0,str(Path(__file__).resolve().parent/'site-packages'))\nfrom playwright.__main__ import main\nmain()\n",encoding='utf-8')
        _run([str(image_python()),str(bootstrap),'install','chromium'],progress,cancelled,env,timeout=1800)
        files=[p for p in root.rglob('*') if p.is_file()]
        if any(p.stat().st_size>2**32-1 for p in files):raise ValueError('Browser asset exceeds FAT32; installation not registered')
        (root/'ready.json').write_text(json.dumps(dict(playwright=VERSION,portable=True,offline_after_install=True,existing_image_environment_modified=False),indent=2),encoding='utf-8')
        progress(1.,'Isolated browser installed; browser permission remains off until granted')
    return root

class ManagedBrowser:
    def __init__(self,profile_root,cancelled=lambda:False):self.profile_root=Path(profile_root);self.cancelled=cancelled;self.process=None;self.job=None;self.responses=queue.Queue()
    def launch(self):
        if self.process and self.process.poll() is None:return
        if not ready():raise ValueError('Install the portable browser runtime in Agent Studio first')
        from ttv.image.image_engine import image_python,_environment
        from ttv.agents.command_process import CommandJob
        script=worker_path("browser")
        env=_environment();env['PLAYWRIGHT_BROWSERS_PATH']=str(home()/'chromium')
        self.job=CommandJob();flags=getattr(subprocess,'CREATE_NO_WINDOW',0)|(4 if os.name=='nt' else 0)
        try:
            self.process=subprocess.Popen([str(image_python()),'-u',str(script),str(home()),str(self.profile_root)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf-8',env=env,creationflags=flags)
            self.job.attach_and_resume(self.process)
        except BaseException:self.close();raise
        process=self.process
        def read():
            try:
                for line in process.stdout:
                    if line.startswith('TTV_BROWSER '):self.responses.put(json.loads(line.removeprefix('TTV_BROWSER ')))
            except (OSError,ValueError):pass
            finally:self.responses.put({'ok':False,'text':'Managed browser worker exited'})
        threading.Thread(target=read,daemon=True).start()
    def call(self,name,arguments):
        if self.cancelled():raise InterruptedError('Browser permission revoked or task cancelled')
        self.launch()
        if self.cancelled():self.close();raise InterruptedError('Browser permission revoked before dispatch')
        self.process.stdin.write(json.dumps(dict(name=name,arguments=arguments))+'\n');self.process.stdin.flush();deadline=time.monotonic()+90
        while time.monotonic()<deadline:
            if self.cancelled():self.close();raise InterruptedError('Browser operation cancelled; owned process tree stopped')
            try:result=self.responses.get(timeout=.1)
            except queue.Empty:continue
            if not result.get('ok'):raise RuntimeError(result.get('text','Browser tool failed'))
            return result['text']
        self.close();raise TimeoutError('Browser action exceeded its allowance')
    def close(self):
        process,self.process=self.process,None;job,self.job=self.job,None
        try:
            if job:job.close()
        finally:
            if process:
                if process.poll() is None:process.kill()
                process.wait(timeout=10)
                for stream in (process.stdin,process.stdout):
                    if stream:stream.close()
                if os.name=='nt':process._handle.Close()
