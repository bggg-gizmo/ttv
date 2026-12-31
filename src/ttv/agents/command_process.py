"""Own the lifetime of a Windows command tree; this is not a file/network sandbox."""
import ctypes
from ctypes import wintypes as W
import os
import time


class CommandJob:
    def __init__(self):
        self.handle=None
        if os.name!='nt':return
        self.api=ctypes.WinDLL('kernel32',use_last_error=True)
        for name,args,result in [
            ('CreateJobObjectW',[ctypes.c_void_p,W.LPCWSTR],W.HANDLE),
            ('SetInformationJobObject',[W.HANDLE,ctypes.c_int,ctypes.c_void_p,W.DWORD],W.BOOL),
            ('AssignProcessToJobObject',[W.HANDLE,W.HANDLE],W.BOOL),
            ('TerminateJobObject',[W.HANDLE,W.UINT],W.BOOL),
            ('QueryInformationJobObject',[W.HANDLE,ctypes.c_int,ctypes.c_void_p,W.DWORD,ctypes.c_void_p],W.BOOL),
            ('CloseHandle',[W.HANDLE],W.BOOL),
            ('CreateToolhelp32Snapshot',[W.DWORD,W.DWORD],W.HANDLE),
            ('OpenThread',[W.DWORD,W.BOOL,W.DWORD],W.HANDLE),
            ('ResumeThread',[W.HANDLE],W.DWORD)]:
            fn=getattr(self.api,name);fn.argtypes=args;fn.restype=result
        class Basic(ctypes.Structure):
            _fields_=[('user',ctypes.c_longlong),('kernel',ctypes.c_longlong),('flags',W.DWORD),
                ('minimum',ctypes.c_size_t),('maximum',ctypes.c_size_t),('active_limit',W.DWORD),
                ('affinity',ctypes.c_size_t),('priority',W.DWORD),('scheduling',W.DWORD)]
        class Limits(ctypes.Structure):
            _fields_=[('basic',Basic),('io',ctypes.c_ulonglong*6),('process_memory',ctypes.c_size_t),
                ('job_memory',ctypes.c_size_t),('peak_process',ctypes.c_size_t),('peak_job',ctypes.c_size_t)]
        self.handle=self.api.CreateJobObjectW(None,None)
        if not self.handle:raise ctypes.WinError(ctypes.get_last_error())
        limits=Limits();limits.basic.flags=0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not self.api.SetInformationJobObject(self.handle,9,ctypes.byref(limits),ctypes.sizeof(limits)):
            error=ctypes.WinError(ctypes.get_last_error());self.api.CloseHandle(self.handle);self.handle=None;raise error

    def attach_and_resume(self,process):
        if not self.handle:return
        if not self.api.AssignProcessToJobObject(self.handle,W.HANDLE(int(process._handle))):
            raise ctypes.WinError(ctypes.get_last_error())
        class Thread(ctypes.Structure):
            _fields_=[('size',W.DWORD),('usage',W.DWORD),('identifier',W.DWORD),('owner',W.DWORD),
                ('base',W.LONG),('delta',W.LONG),('flags',W.DWORD)]
        self.api.Thread32First.argtypes=[W.HANDLE,ctypes.POINTER(Thread)];self.api.Thread32First.restype=W.BOOL
        self.api.Thread32Next.argtypes=[W.HANDLE,ctypes.POINTER(Thread)];self.api.Thread32Next.restype=W.BOOL
        snapshot=self.api.CreateToolhelp32Snapshot(4,0)
        if snapshot==ctypes.c_void_p(-1).value:raise ctypes.WinError(ctypes.get_last_error())
        resumed=False
        try:
            entry=Thread();entry.size=ctypes.sizeof(entry);found=self.api.Thread32First(snapshot,ctypes.byref(entry))
            while found:
                if entry.owner==process.pid:
                    thread=self.api.OpenThread(2,False,entry.identifier)
                    if not thread:raise ctypes.WinError(ctypes.get_last_error())
                    try:
                        if self.api.ResumeThread(thread)==0xffffffff:raise ctypes.WinError(ctypes.get_last_error())
                        resumed=True
                    finally:self.api.CloseHandle(thread)
                found=self.api.Thread32Next(snapshot,ctypes.byref(entry))
        finally:self.api.CloseHandle(snapshot)
        if not resumed:raise RuntimeError('The owned command could not be resumed')

    def close(self):
        if not self.handle:return
        class Accounting(ctypes.Structure):
            _fields_=[('times',ctypes.c_longlong*4),('faults',W.DWORD),('total',W.DWORD),('active',W.DWORD),('terminated',W.DWORD)]
        try:
            if not self.api.TerminateJobObject(self.handle,1):raise ctypes.WinError(ctypes.get_last_error())
            deadline=time.monotonic()+5
            while True:
                info=Accounting()
                if not self.api.QueryInformationJobObject(self.handle,1,ctypes.byref(info),ctypes.sizeof(info),None):raise ctypes.WinError(ctypes.get_last_error())
                if info.active==0:break
                if time.monotonic()>deadline:raise RuntimeError('Command tree did not finish stopping')
                time.sleep(.01)
        finally:self.api.CloseHandle(self.handle);self.handle=None
