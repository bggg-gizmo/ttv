"""Explicit per-user host output choices; never silently migrate a USB profile."""
import json
import os
from pathlib import Path


def saved_host_output():
    base=os.environ.get('TTV_HOST_APPDATA')
    if not base:return None
    try:
        settings=json.loads((Path(base)/'BGGremlinGroup/TTV/settings.json').read_text(encoding='utf-8-sig'))
        selected=settings.get('output_root')
        return Path(selected).expanduser() if isinstance(selected,str) and selected.strip() else None
    except (OSError,ValueError,TypeError):return None


def desktop_output():
    """Resolve Windows' real Desktop, including redirected/OneDrive desktops."""
    if os.name=='nt':
        import ctypes
        import uuid
        guid=(ctypes.c_ubyte*16).from_buffer_copy(uuid.UUID('B4BFCC3A-DB2C-424C-B029-7FE99A87C641').bytes_le)
        value=ctypes.c_wchar_p()
        query=ctypes.WinDLL('shell32').SHGetKnownFolderPath
        query.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_void_p,ctypes.POINTER(ctypes.c_wchar_p)]
        query.restype=ctypes.c_long
        if query(ctypes.byref(guid),0,None,ctypes.byref(value))!=0:raise OSError('Windows Desktop folder could not be resolved')
        try:return Path(value.value)/'TTV Outputs'
        finally:
            free=ctypes.WinDLL('ole32').CoTaskMemFree;free.argtypes=[ctypes.c_void_p];free(ctypes.cast(value,ctypes.c_void_p))
    return Path.home()/'Desktop'/'TTV Outputs'
