"""One memory-heavy CPU inference at a time, shared by Qt and web workers."""
from contextlib import contextmanager
from functools import wraps
import inspect
import os
from pathlib import Path
import threading
import time

_mutex=threading.RLock()
_local=threading.local()


@contextmanager
def inference_slot(cancelled=lambda:False,progress=None):
    waiting=False
    while not _mutex.acquire(timeout=.2):
        if cancelled():raise InterruptedError("Cancelled while waiting for another render")
        if progress and not waiting:progress(0.,"Waiting for the current CPU render");waiting=True
    handle=None
    try:
        if getattr(_local,"depth",0):
            _local.depth+=1
            try:yield
            finally:_local.depth-=1
            return
        from ttv.voice.ttv_core import settings_file
        path=Path(os.environ['TTV_INFERENCE_LOCK']) if os.environ.get('TTV_INFERENCE_LOCK') else settings_file().parent/"inference.lock"
        path.parent.mkdir(parents=True,exist_ok=True)
        handle=path.open("a+b")
        if handle.tell()==0:handle.write(b"0");handle.flush()
        while True:
            if cancelled():raise InterruptedError("Cancelled while waiting for another render")
            try:
                handle.seek(0)
                if os.name=="nt":
                    import msvcrt
                    msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
                else:
                    import fcntl
                    fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
                break
            except (OSError,BlockingIOError):
                if progress and not waiting:progress(0.,"Waiting for the current CPU render");waiting=True
                time.sleep(.2)
        _local.depth=1
        try:yield
        finally:
            _local.depth=0;handle.seek(0)
            if os.name=="nt":
                import msvcrt
                msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
            else:
                import fcntl
                fcntl.flock(handle,fcntl.LOCK_UN)
    finally:
        if handle:handle.close()
        _mutex.release()


def serialized(function):
    signature=inspect.signature(function)
    @wraps(function)
    def wrapped(*args,**kwargs):
        bound=signature.bind_partial(*args,**kwargs)
        with inference_slot(bound.arguments.get("cancelled") or (lambda:False),bound.arguments.get("progress")):
            return function(*args,**kwargs)
    return wrapped
