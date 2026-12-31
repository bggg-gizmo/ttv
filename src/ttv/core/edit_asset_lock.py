"""Prevent two installers from writing the same resumable editing assets."""
from contextlib import contextmanager
import os
from pathlib import Path


@contextmanager
def installation_slot(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    handle=(root/'.download.lock').open('a+b');locked=False
    try:
        if handle.tell()==0:handle.write(b'0');handle.flush()
        handle.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
            locked=True
        except OSError as error:
            raise RuntimeError('Another instruction-model installation is active. Wait for it before resuming or repairing these shared assets.') from error
        yield
    finally:
        if locked:
            handle.seek(0)
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
            else:
                import fcntl
                fcntl.flock(handle,fcntl.LOCK_UN)
        handle.close()
