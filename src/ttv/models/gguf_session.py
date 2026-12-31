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
