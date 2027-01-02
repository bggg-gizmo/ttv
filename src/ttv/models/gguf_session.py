"""Reuse only a turn's owned GGUF process, under the existing inference lock."""
from contextlib import contextmanager
from functools import wraps
import inspect
import threading

_local=threading.local()


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:process.wait(timeout=5)
        except __import__('subprocess').TimeoutExpired:process.kill();process.wait(timeout=5)


# A bounded elapsed-time allowance, not a count of HTTP requests. The default
# assumes portable storage can be slow (16 MiB/s plus setup headroom).
def loading_budget_seconds(model_bytes, override=None):
    import math
    default = min(1800, max(300, 120 + math.ceil(model_bytes / (16 * 1024**2))))
    if override is None:
        override = __import__('os').environ.get('TTV_GGUF_LOAD_TIMEOUT_SECONDS')
    if override in (None, ''):
        return default
    try:
        seconds = int(override)
    except (TypeError, ValueError):
        raise ValueError('TTV_GGUF_LOAD_TIMEOUT_SECONDS must be an integer from 60 to 3600') from None
    if not 60 <= seconds <= 3600:
        raise ValueError('TTV_GGUF_LOAD_TIMEOUT_SECONDS must be an integer from 60 to 3600')
    return seconds


def process_activity(process):
    """Bounded read-only telemetry; never command arguments, tokens or prompts."""
    import os
    if os.name!='nt' or type(getattr(process,'pid',None)) is not int:return {}
    try:
        import ctypes
        from ctypes import wintypes
        from ttv.core.optional_engines import _process_memory
        from ttv.models.gguf_resources import memory_status
        class IO(ctypes.Structure):
            _fields_=[(n,ctypes.c_uint64) for n in ('reads','writes','other','read_bytes','write_bytes','other_bytes')]
        io=IO();api=ctypes.WinDLL('kernel32',use_last_error=True)
        query=api.GetProcessIoCounters;query.argtypes=[ctypes.c_void_p,ctypes.POINTER(IO)]
        result=dict(pid=process.pid,**_process_memory(process),**memory_status())
        if query(int(process._handle),ctypes.byref(io)):result.update(read_bytes=io.read_bytes,write_bytes=io.write_bytes)
        times=[wintypes.FILETIME() for _ in range(4)]
        query_times=api.GetProcessTimes;query_times.argtypes=[ctypes.c_void_p]+[ctypes.POINTER(wintypes.FILETIME)]*4
        if query_times(int(process._handle),*[ctypes.byref(t) for t in times]):
            result['cpu_seconds']=round(sum((t.dwHighDateTime<<32)+t.dwLowDateTime for t in times[2:])/10**7,3)
        return result
    except (OSError,ValueError,TypeError,AttributeError):return {}


# Installed GGUF inference reads existing model files; it does not reserve
# storage for a build, download or installation. Owner-approved hard floor.
INFERENCE_DISK_FLOOR_BYTES=100*1024**2


def check_inference_storage(paths):
    """Return per-drive availability; abort only at the actual inference floor."""
    from pathlib import Path
    import shutil
    drives=sorted({Path(p).anchor or Path(p).absolute().anchor for p in paths if p})
    free={drive:shutil.disk_usage(drive).free for drive in drives}
    for drive,available in free.items():
        if available<INFERENCE_DISK_FLOOR_BYTES:
            raise OSError(f'Model stopped: drive {drive} has {available} free bytes, below the {INFERENCE_DISK_FLOOR_BYTES}-byte (100 MiB) inference floor; files are preserved')
    return free


class ResourceGuard:
    """One continuous memory/disk guard for a turn, including memory and streaming."""
    def __init__(self,process,clock=None):
        import time
        from pathlib import Path
        import os
        import sys
        self.process=process;self.clock=clock or time.monotonic
        self.lock=threading.Lock();self.next_check=0.;self.low_since=None;self.reason=None
        self.drives={Path.home().anchor,Path(sys.executable).anchor}
        self.disk_free_bytes={}
        for name in ('APPDATA','LOCALAPPDATA','TTV_DATA_ROOT','TTV_OUTPUT_ROOT'):
            if os.environ.get(name):self.drives.add(Path(os.environ[name]).absolute().anchor)
        if isinstance(getattr(process,'args',None),(tuple,list)) and process.args:self.drives.add(Path(process.args[0]).anchor)
        self.drives.discard('')
    def check(self):
        if type(getattr(self.process,'pid',None)) is not int:return
        with self.lock:
            now=self.clock()
            if self.reason:raise RuntimeError(self.reason)
            if now<self.next_check:return
            self.next_check=now+2
            from ttv.models.gguf_resources import memory_status
            available=memory_status().get('available_bytes')
            if available is not None and available<768*1024**2:
                if self.low_since is None:self.low_since=now
                elif now-self.low_since>=10:
                    self.reason='Model stopped after sustained low available physical memory; files are preserved'
                    raise MemoryError(self.reason)
            else:self.low_since=None
            try:self.disk_free_bytes=check_inference_storage(self.drives)
            except OSError as error:
                self.reason=str(error)
                raise


def wait_for_ready(process, port, token, budget, progress, cancelled, *,
                   clock=None, sleep=None, opener=None, resource_check=None):
    """Wait for the owned backend using monotonic time; report real health state."""
    import time
    import urllib.error
    import urllib.request
    clock = clock or time.monotonic
    sleep = sleep or time.sleep
    opener = opener or urllib.request.urlopen
    started = clock()
    deadline = started + budget
    next_notice = started
    attempts = 0
    status = 'waiting for local backend'
    from collections import deque
    samples=deque(maxlen=12)
    process._ttv_startup_activity=samples
    resource_check=resource_check or ResourceGuard(process,clock).check
    while True:
        if cancelled():
            raise InterruptedError('Chat cancelled while loading GGUF model')
        resource_check()
        exit_code = process.poll()
        if exit_code is not None:
            raise RuntimeError(f'GGUF backend stopped during loading (exit {exit_code})')
        now = clock()
        remaining = deadline - now
        if remaining <= 0:
            raise RuntimeError(f'GGUF backend did not become ready after {budget}s ({attempts} health checks; {status}). The model files were preserved.')
        attempts += 1
        try:
            request = urllib.request.Request(f'http://127.0.0.1:{port}/health',
                                             headers={'Authorization': 'Bearer ' + token})
            with opener(request, timeout=min(1.0, remaining)) as response:
                if response.status == 200:
                    return dict(elapsed_seconds=round(clock() - started, 3), attempts=attempts, budget_seconds=budget,activity=list(samples))
                status = f'HTTP {response.status}'
        except urllib.error.HTTPError as exc:
            status = 'local model initializing' if exc.code == 503 else f'Local backend status {exc.code}'
            exc.close()
        except (OSError, urllib.error.URLError):
            status = 'waiting for local backend'
        now = clock()
        if now >= next_notice:
            sample=process_activity(process);sample.update(elapsed_seconds=round(now-started,3),health=status)
            guard=getattr(resource_check,'__self__',None)
            disk=getattr(guard,'disk_free_bytes',{})
            if disk:sample['drive_free_bytes']=dict(disk)
            samples.append(sample)
            details=''
            if disk:
                details+=' | disk free '+', '.join(f'{drive} {available/2**20:.0f} MiB' for drive,available in disk.items())
            if 'read_bytes' in sample:details+=f" · worker reads {sample['read_bytes']/2**20:.1f} MiB"
            if 'cpu_seconds' in sample:details+=f" · worker CPU {sample['cpu_seconds']:.1f}s"
            if 'available_bytes' in sample:details+=f" · RAM available {sample['available_bytes']/2**30:.2f} GiB"
            progress(.03, f'Loading GGUF on CPU · {int(now-started)}s elapsed / {budget}s allowance · {status}{details}')
            next_notice = now + 10
        sleep(min(.2, max(0, deadline - now)))


class StartupLog:
    """Drain the owned child's pipe; retain only a bounded, startup-only tail."""
    def __init__(self, process, token):
        from collections import deque
        self._token = token
        self._lines = deque(maxlen=32)
        self._lock = threading.Lock()
        self._finished = False
        self._thread = threading.Thread(target=self._drain, args=(process.stdout,), daemon=True)
        self._thread.start()

    def _drain(self, stream):
        try:
            while True:
                line = stream.readline(2048)
                if not line:
                    break
                text = line.decode('utf-8', errors='replace').replace(self._token, '[redacted]').rstrip()
                with self._lock:
                    if not self._finished:
                        self._lines.append(text)
        except (OSError, ValueError):
            pass
        finally:
            stream.close()

    def finish(self, summary, destination=None):
        """Persist the last startup only in private local settings; never prompt text."""
        with self._lock:
            if self._finished:
                return None
            self._finished = True
            lines = list(self._lines)
        try:
            if destination is None:
                from ttv.voice.ttv_core import settings_file
                destination = settings_file().parent / 'gguf-startup-last.log'
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(summary.replace(self._token, '[redacted]') + '\n' + '\n'.join(lines) + '\n', encoding='utf-8')
            return destination
        except OSError:
            return None


class TurnSession:
    def __init__(self):self.entry=None
    def acquire(self,key,factory):
        if self.entry and self.entry['key']==key and self.entry['process'].poll() is None:
            return self.entry,True
        self.close();entry=factory();entry['key']=key;self.entry=entry;return entry,False
    def close(self):
        entry,self.entry=self.entry,None
        if entry:stop(entry['process'])


def current():return getattr(_local,'session',None)


@contextmanager
def turn_session(cancelled=lambda:False,progress=None):
    from ttv.core.render_guard import inference_slot
    with inference_slot(cancelled,progress):
        if current() is not None:
            yield current();return
        session=TurnSession();_local.session=session
        try:yield session
        finally:
            try:session.close()
            finally:del _local.session


def reuse_within_turn(function):
    signature=inspect.signature(function)
    @wraps(function)
    def wrapped(*args,**kwargs):
        values=signature.bind_partial(*args,**kwargs).arguments
        with turn_session(values.get('cancelled',lambda:False),values.get('progress')):
            return function(*args,**kwargs)
    return wrapped
