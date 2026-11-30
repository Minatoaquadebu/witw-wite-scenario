"""Credit native Soviet Lend-Lease trucks to the Soviet owned ready account."""
import ctypes as C
import struct
from ctypes import wintypes as W
from axis_guards import jump
from damage_by_nation import read
from base_national_hq import Asm

RVA=0x2b39ae

def payload(base,cave):
    old=bytes.fromhex('010c9d')+struct.pack('<I',base+0x20e1170)
    a=Asm(cave);a.emit('9c 81fbcb050000');a.branch('0f85','native')
    a.emit('9d 010d'+struct.pack('<I',base+0x20b1170+4*(12*4096+3902)).hex())
    a.to('e9',base+RVA+len(old))
    a.label('native');a.emit('9d');a.emit(old);a.to('e9',base+RVA+len(old))
    return old,a.done()

def build(g):
    cave=g.api.VirtualAllocEx(g.handle,None,4096,0x3000,4);assert cave and cave<0x80000000
    g.blocks.append(cave);old,body=payload(g.base,cave)
    assert read(g.api,g.handle,g.base+RVA,len(old))==old
    n=C.c_size_t();buf=C.create_string_buffer(body)
    assert g.api.WriteProcessMemory(g.handle,cave,buf,len(body),C.byref(n)) and n.value==len(body)
    p=W.DWORD();assert g.api.VirtualProtectEx(g.handle,cave,4096,0x20,C.byref(p))
    assert g.api.FlushInstructionCache(g.handle,cave,len(body))
    rule=(g.base+RVA,old,jump(g.base+RVA,cave).ljust(len(old),b'\x90'));g.hooks.append(rule)
    return rule
