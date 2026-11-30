"""D-only airbase nationality protection at the native automatic HQ reset."""
import ctypes as C
import struct
from ctypes import wintypes as W
from axis_guards import jump,relocate
from damage_by_nation import read
from native_trials import WEST
from inspect_vehicle_logic import code,start,base as captured_base

class Asm:
    def __init__(self,address):self.address=address;self.b=bytearray();self.labels={};self.fix=[]
    def emit(self,x):self.b.extend(bytes.fromhex(x) if isinstance(x,str) else x)
    def label(self,x):self.labels[x]=len(self.b)
    def branch(self,op,label):self.emit(op);self.fix.append((len(self.b),label));self.emit(bytes(4))
    def to(self,op,address):self.emit(op);self.emit(struct.pack('<i',address-(self.address+len(self.b)+4)))
    def done(self):
        for p,key in self.fix:struct.pack_into('<i',self.b,p,self.labels[key]-p-4)
        return bytes(self.b)

def west(a,reg,yes,no):
    for n in sorted(WEST):
        a.emit(bytes((0x83,0xf8+reg,n)));a.branch('0f84',yes)
    a.branch('e9',no)

def original(base,rva,length):
    raw=code[rva-start:rva-start+length]
    raw=raw.replace(struct.pack('<I',captured_base+0x486fdb0+606),struct.pack('<I',base+0x486fdb0+606))
    return raw

def emit_payload(base,cave,rva,old):
    a=Asm(cave);unit=base+0x486fdb0
    if rva==0x22d6f0:
        # Native air AI sets even foreign-side remote bases to the active side's
        # OKL/STAVKA. Preserve Western bases' existing national command chain.
        a.emit('9c50 66837efa05');a.branch('0f85','native')
        a.emit('66833e02');a.branch('0f85','native')
        a.emit('0fb74602');west(a,0,'keep','native')
        a.label('keep');a.emit('589d 9c60 8bcf')
        # Reuse our protected refresh to repair already-corrupted old-save HQs.
        a.to('e8',base+0x2a95b0);a.emit('619d');a.to('e9',base+0x22d724)
        a.label('native');a.emit('589d');a.emit(old);a.to('e9',base+rva+len(old))
    elif rva==0x329a2b:
        # The native cached Air-HQ fast path ignores the requested nationality.
        # Reject that shortcut for Western nations and use its native search.
        a.emit('9c51 8b4de8');west(a,1,'verify','restore')
        a.label('verify');a.emit('83f801');a.branch('0f8c','restore')
        a.emit('3d00400000');a.branch('0f83','reject')
        a.emit('52 69d0e8020000 66398a'+struct.pack('<I',unit+606).hex())
        a.emit('5a');a.branch('0f85','reject')
        a.branch('e9','restore')
        a.label('reject');a.emit('31c0')
        a.label('restore');a.emit('599d')
        a.emit(relocate(old,base+rva,cave+len(a.b)));a.to('e9',base+rva+len(old))
    elif rva==0x329cef:
        # Empty-base refresh must retain the Western nationality and its TOE.
        a.emit('9c52 6683be'+struct.pack('<I',unit+604).hex()+'02');a.branch('0f85','restore')
        a.emit('0fb796'+struct.pack('<I',unit+606).hex());west(a,2,'keep','restore')
        a.label('keep');a.emit('8bca 0fb786'+struct.pack('<I',unit+608).hex())
        a.label('restore');a.emit('5a9d');a.emit(old);a.to('e9',base+rva+len(old))
    elif rva==0x2a95b0:
        # Before a base can be rebuilt in the HQ's nationality, keep its original
        # national record and repair a mismatched HQ through the native finder.
        a.emit('9c60 69f1e8020000 81c6'+struct.pack('<I',unit).hex())
        a.emit('6683be5602000005');a.branch('0f85','native')
        a.emit('6683be5c02000002');a.branch('0f85','native')
        a.emit('0fb7965e020000');west(a,2,'western','native')
        a.label('western');a.emit('0fb78658020000 83f801');a.branch('0f8c','find')
        a.emit('3d00400000');a.branch('0f83','find')
        a.emit('69c0e8020000 663990'+struct.pack('<I',unit+606).hex());a.branch('0f85','find')
        a.emit('6683b8'+struct.pack('<I',unit+604).hex()+'02');a.branch('0f84','done')
        a.label('find');a.emit('8b4c2418');a.to('e8',base+0x3299d0)
        a.emit('83f801');a.branch('0f8c','done')
        a.emit('3d00400000');a.branch('0f83','done')
        a.emit('69d0e8020000 0fb78e5e020000 66398a'+struct.pack('<I',unit+606).hex());a.branch('0f85','done')
        a.emit('6683ba'+struct.pack('<I',unit+604).hex()+'02');a.branch('0f85','done')
        a.emit('66898658020000')
        a.label('done');a.emit('619d c3')
        a.label('native');a.emit('619d');a.emit(old);a.to('e9',base+rva+len(old))
    else:raise ValueError(rva)
    return a.done()

SITES={0x22d6f0:5,0x329a2b:6,0x2a95b0:6,0x329cef:7}

def build(g):
    rules=[]
    for rva,length in SITES.items():
        old=original(g.base,rva,length);assert read(g.api,g.handle,g.base+rva,length)==old
        cave=g.api.VirtualAllocEx(g.handle,None,4096,0x3000,4);assert cave and cave<0x80000000
        g.blocks.append(cave);body=emit_payload(g.base,cave,rva,old)
        n=C.c_size_t();buf=C.create_string_buffer(body)
        assert g.api.WriteProcessMemory(g.handle,cave,buf,len(body),C.byref(n)) and n.value==len(body)
        p=W.DWORD();assert g.api.VirtualProtectEx(g.handle,cave,4096,0x20,C.byref(p))
        assert g.api.FlushInstructionCache(g.handle,cave,len(body))
        rule=(g.base+rva,old,jump(g.base+rva,cave).ljust(length,b'\x90'));rules.append(rule);g.hooks.append(rule)
    return rules
