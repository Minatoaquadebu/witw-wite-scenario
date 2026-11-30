"""Keep native truck production statistics; place new vehicles in owned ready pools."""
import ctypes as C
import struct
from ctypes import wintypes as W
from axis_guards import jump
from damage_by_nation import read
from native_trials import WEST

RVA=0x2a07bb

def build(guards):
    k,h,base=guards.api,guards.handle,guards.base
    old=bytes.fromhex('8b0495')+struct.pack('<I',base+0x20b1170)
    assert read(k,h,base+RVA,len(old))==old
    selector=(base+0x2a06c6,bytes.fromhex('7507'),bytes.fromhex('eb07'))
    assert read(k,h,selector[0],2)==selector[1]
    cave=k.VirtualAllocEx(h,None,4096,0x3000,0x04);assert cave and cave<0x80000000
    guards.blocks.append(cave)
    b=bytearray.fromhex('9c50 3dcb050000')
    fix=[];labels={}
    def jump_to(op,label):b.extend(bytes.fromhex(op));fix.append((len(b),label));b.extend(bytes(4))
    jump_to('0f85','restore')
    b.extend(bytes.fromhex('83fe0c'));jump_to('0f84','soviet')
    for n in sorted(WEST):
        b.extend(bytes.fromhex('83fe')+bytes([n]));jump_to('0f84','west')
    jump_to('e9','restore')
    labels['soviet']=len(b);b.extend(b'\xba'+struct.pack('<I',12*4096+3902));jump_to('e9','restore')
    labels['west']=len(b);b.extend(b'\xba'+struct.pack('<I',15*4096+3902))
    labels['restore']=len(b);b.extend(bytes.fromhex('589d'));b.extend(old)
    b.extend(jump(cave+len(b),base+RVA+len(old)))
    for p,label in fix:struct.pack_into('<i',b,p,labels[label]-(p+4))
    n=C.c_size_t();buf=C.create_string_buffer(bytes(b))
    assert k.WriteProcessMemory(h,cave,buf,len(b),C.byref(n)) and n.value==len(b)
    assert read(k,h,cave,len(b))==b
    p=W.DWORD();assert k.VirtualProtectEx(h,cave,4096,0x20,C.byref(p))
    assert k.FlushInstructionCache(h,cave,len(b))
    rule=(base+RVA,old,jump(base+RVA,cave).ljust(len(old),b'\x90'))
    guards.hooks.append(rule)
    return [selector,rule],bytes(b),cave
