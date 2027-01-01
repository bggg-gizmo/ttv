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


def wait_for_ready(process, port, token, budget, progress, cancelled, *,
                   clock=None, sleep=None, opener=None):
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
    while True:
        if cancelled():
            raise InterruptedError('Chat cancelled while loading GGUF model')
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
                    return dict(elapsed_seconds=round(clock() - started, 3), attempts=attempts, budget_seconds=budget)
                status = f'HTTP {response.status}'
        except urllib.error.HTTPError as exc:
            status = 'local model initializing' if exc.code == 503 else f'Local backend status {exc.code}'
            exc.close()
        except (OSError, urllib.error.URLError):
            status = 'waiting for local backend'
        now = clock()
        if now >= next_notice:
            progress(.03, f'Loading GGUF on CPU · {int(now-started)}s elapsed / {budget}s allowance · {status}')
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
