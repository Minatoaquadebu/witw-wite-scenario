"""D-only reserve-theater owner fleets. Requires the paired external ledger.

Original native calculations still move freight and determine required vehicles.
Each eligible ground/air job temporarily exposes only its owner's local fleet;
the central pool helper uses that owner. Other owners' local cars stay parked.
"""
import ctypes as C,struct,re
from ctypes import wintypes as W
from pathlib import Path
from base_national_hq import Asm
from axis_guards import jump,relocate
from damage_by_nation import read
from inspect_vehicle_logic import code,start
from native_trials import WEST
from reserve_core_bytes import core

STATE_SIZE=48+64*16+68
SITES={0x18b7a0:6,0x18f270:6,0x18f9c4:7,0x18ff4e:9,0x2bd451:7,0x2beede:5}

def emit(base,cave,core_address,state,rva,leave):
    old=code[rva-start:rva-start+SITES[rva]];a=Asm(cave)
    def invoke(op):
        # EAX=id, EDX=value. The caller has saved all general registers/flags.
        a.emit('52 50 68'+struct.pack('<I',op).hex()+' 68'+struct.pack('<I',state).hex()+' 68'+struct.pack('<I',base).hex())
        a.to('e8',core_address);a.emit('83c414')
    a.emit('9c60')
    if rva in (0x18b7a0,0x18f270):
        a.emit('8b442418 31d2');invoke(0)
        a.emit('85c0');a.branch('0f84','done')
        a.emit('8b442424 a3'+struct.pack('<I',state+20).hex())
        a.emit('c7442424'+struct.pack('<I',leave).hex())
    elif rva==0x18f9c4:
        a.emit('8b45ec 31d2');invoke(5)
    elif rva==0x18ff4e:
        a.emit('833d'+struct.pack('<I',state).hex()+'00');a.branch('0f84','done')
        a.emit('31c0 31d2');invoke(1)
    elif rva==0x2bd451:
        a.emit('8d043e 31d2');invoke(2)
    elif rva==0x2beede:
        a.emit('8d043e 8b542414');invoke(3)
        a.emit('89442414')
    a.label('done');a.emit('619d')
    a.emit(relocate(old,base+rva,cave+len(a.b)))
    a.to('e9',base+rva+len(old))
    return old,a.done()

def emit_leave(base,cave,core_address,state):
    a=Asm(cave);a.emit('9c60 6a00 6a00 6a01 68'+struct.pack('<I',state).hex()+' 68'+struct.pack('<I',base).hex())
    a.to('e8',core_address);a.emit('83c414 619d ff25'+struct.pack('<I',state+20).hex())
    return a.done()

def build(g,initial=None):
    source=Path(__file__).with_name('reserve_fleet_core.c').read_text()
    nations=set(map(int,re.findall(r'nation==(\d+)',source)))
    assert nations==WEST|{12}
    k,h,base=g.api,g.handle,g.base
    def alloc(size):
        p=k.VirtualAllocEx(h,None,size,0x3000,4);assert p and p<0x80000000;g.blocks.append(p);return p
    def write(p,b,executable=False):
        n=C.c_size_t();buf=C.create_string_buffer(b)
        assert k.WriteProcessMemory(h,p,buf,len(b),C.byref(n)) and n.value==len(b)
        if executable:
            old=W.DWORD();assert k.VirtualProtectEx(h,p,4096,0x20,C.byref(old));assert k.FlushInstructionCache(h,p,len(b))
    state=alloc(4096);core_address=alloc(4096);leave=alloc(4096)
    if initial is not None:
        assert len(initial)==STATE_SIZE and not any(initial[:48]);write(state,initial)
    write(core_address,core(),True);write(leave,emit_leave(base,leave,core_address,state),True)
    rules=[];bodies=[]
    for rva,n in SITES.items():
        cave=alloc(4096);old,body=emit(base,cave,core_address,state,rva,leave)
        assert read(k,h,base+rva,n)==old,(hex(rva),read(k,h,base+rva,n).hex(),old.hex())
        write(cave,body,True);rule=(base+rva,old,jump(base+rva,cave).ljust(n,b'\x90'))
        g.hooks.append(rule);rules.append(rule);bodies.append((cave,body))
    return rules,state,(core_address,state),dict(core=core_address,leave=leave,bodies=bodies)
