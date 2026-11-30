"""Shared process API and legacy CLI forwarding to scenario-conditional guards.

No unconditional nationality writes remain in this entry point. Apply installs
the full native campaign gate; restore disables that gate's effects.
"""
import argparse
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
from pathlib import Path
import struct

class MODULEENTRY32W(C.Structure):
    _fields_=[("dwSize",W.DWORD),("th32ModuleID",W.DWORD),("th32ProcessID",W.DWORD),
              ("GlblcntUsage",W.DWORD),("ProccntUsage",W.DWORD),("modBaseAddr",C.c_void_p),
              ("modBaseSize",W.DWORD),("hModule",W.HMODULE),("szModule",W.WCHAR*256),("szExePath",W.WCHAR*260)]

ROOT=Path(__file__).resolve().parent
FUNCTION_RVA=0x310b10
PATCH_RVA=0x310b4f
PATCH_OFFSET=PATCH_RVA-FUNCTION_RVA


def kernel_api():
    k=C.WinDLL("kernel32",use_last_error=True)
    specs={"CreateToolhelp32Snapshot":([W.DWORD,W.DWORD],W.HANDLE),
           "Module32FirstW":([W.HANDLE,C.POINTER(MODULEENTRY32W)],W.BOOL),
           "Module32NextW":([W.HANDLE,C.POINTER(MODULEENTRY32W)],W.BOOL),
           "CloseHandle":([W.HANDLE],W.BOOL),
           "OpenProcess":([W.DWORD,W.BOOL,W.DWORD],W.HANDLE),
           "ReadProcessMemory":([W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)],W.BOOL),
           "WriteProcessMemory":([W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)],W.BOOL),
           "VirtualProtectEx":([W.HANDLE,C.c_void_p,C.c_size_t,W.DWORD,C.POINTER(W.DWORD)],W.BOOL),
           "FlushInstructionCache":([W.HANDLE,C.c_void_p,C.c_size_t],W.BOOL)}
    for name,(args,result) in specs.items():
        getattr(k,name).argtypes=args;getattr(k,name).restype=result
    return k


def module(k,pid):
    snap=k.CreateToolhelp32Snapshot(0x08|0x10,pid)
    if snap in (None,C.c_void_p(-1).value):raise C.WinError(C.get_last_error())
    record=MODULEENTRY32W();record.dwSize=C.sizeof(record)
    try:
        ok=k.Module32FirstW(snap,C.byref(record))
        while ok:
            if record.szModule.casefold()=="warintheeast2.exe":
                return {"base":record.modBaseAddr,"path":record.szExePath}
            ok=k.Module32NextW(snap,C.byref(record))
    finally:k.CloseHandle(snap)
    raise RuntimeError("game module not found in requested PID")


def read(k,process,address,size):
    buf=C.create_string_buffer(size);count=C.c_size_t()
    if not k.ReadProcessMemory(process,address,buf,size,C.byref(count)) or count.value!=size:
        raise RuntimeError(("read failed",C.get_last_error(),count.value,size))
    return buf.raw


def write_one(k,process,address,value):
    assert len(value)==1
    buf=C.create_string_buffer(value);count=C.c_size_t()
    if not k.WriteProcessMemory(process,address,buf,1,C.byref(count)) or count.value!=1:
        raise RuntimeError(("one-byte write failed",C.get_last_error(),count.value))
    if not k.FlushInstructionCache(process,address,1):raise C.WinError(C.get_last_error())


def main(pid,action):
    from scenario_scope import command
    print(json.dumps(command(pid,action)))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--pid',required=True,type=int)
    parser.add_argument('--apply',action='store_true')
    parser.add_argument('--restore',action='store_true')
    args=parser.parse_args()
    main(args.pid,'apply' if args.apply else 'restore' if args.restore else 'preview')
