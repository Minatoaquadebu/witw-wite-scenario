"""Validate local-depot selectors before an external ledger lookup."""
import ctypes as C,struct
from ctypes import wintypes as W
from base_national_hq import Asm
from axis_guards import jump

def emit(base,cave,diag,target):
    a=Asm(cave);unit=base+0x486fdb0
    a.emit('9c60 69c7e8020000 6683b8'+struct.pack('<I',unit+604).hex()+'02');a.branch('0f85','valid')
    a.emit('81fe00200000');a.branch('0f83','bad_city')
    a.emit('0fb680'+struct.pack('<I',unit+741).hex()+'83f801');a.branch('0f87','disabled')
    a.label('valid');a.emit('619d');a.to('e9',target)
    a.label('bad_city');a.emit('ff05'+struct.pack('<I',diag).hex()+'8935'+struct.pack('<I',diag+4).hex()+'893d'+struct.pack('<I',diag+8).hex());a.branch('e9','skip')
    a.label('disabled');a.emit('ff05'+struct.pack('<I',diag+12).hex())
    a.label('skip');a.emit('619d');a.to('e9',base+0x195333)
    return a.done()

def wrap(g,rules):
    k,h=g.api,g.handle
    def alloc():
        p=k.VirtualAllocEx(h,None,4096,0x3000,4);assert p and p<0x80000000;g.blocks.append(p);return p
    cave=alloc();diag=alloc();result=[]
    for address,old,new in rules:
        if address==g.base+0x19505c:
            assert new[0]==0xe9
            target=address+5+struct.unpack_from('<i',new,1)[0];body=emit(g.base,cave,diag,target)
            buf=C.create_string_buffer(body);n=C.c_size_t();assert k.WriteProcessMemory(h,cave,buf,len(body),C.byref(n)) and n.value==len(body)
            p=W.DWORD();assert k.VirtualProtectEx(h,cave,4096,0x20,C.byref(p));assert k.FlushInstructionCache(h,cave,len(body))
            new=jump(address,cave).ljust(len(old),b'\x90')
        result.append((address,old,new))
    return result,diag
