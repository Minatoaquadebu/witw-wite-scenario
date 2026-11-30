"""Experimental priority replacement guard; not enabled in the default build."""
import struct,json,hashlib,ctypes as C
from pathlib import Path
from ctypes import wintypes as W
from service_core_bytes import extract
from base_national_hq import Asm
from damage_by_nation import read
from axis_guards import jump
MANUAL_OFFSET=36+8192*16
STATE_SIZE=MANUAL_OFFSET+20

def core():
    d=Path(__file__).parent;m=json.loads((d/'service_priority_core.build.json').read_bytes())
    for p,sha in m['hashes'].items():assert hashlib.sha256((d/p).read_bytes()).hexdigest()==sha
    return extract((d/'service_priority_core.obj').read_bytes(),b'_priority_op')

def emit(base,cave,entry,service,state,site,original):
    a=Asm(cave);a.emit('9c60 89e0 50')
    for v in (site,state,service,base):a.emit('68'+struct.pack('<I',v).hex())
    a.to('e8',entry);a.emit('83c414 619d');a.emit(original);a.to('e9',base+site+len(original));return a.done()

def build(g,service):
    k,h,b=g.api,g.handle,g.base
    def alloc(n):
        p=k.VirtualAllocEx(h,None,n,0x3000,4);assert p and p<0x80000000;g.blocks.append(p);return p
    def write(p,data):
        n=C.c_size_t();buf=C.create_string_buffer(data);assert k.WriteProcessMemory(h,p,buf,len(data),C.byref(n)) and n.value==len(data)
        assert read(k,h,p,len(data))==data
        prot=W.DWORD();assert k.VirtualProtectEx(h,p,4096,0x20,C.byref(prot));assert k.FlushInstructionCache(h,p,len(data))
    state=alloc(STATE_SIZE);entry=alloc(4096);write(entry,core());rules=[]
    for site,old in ((0x197cc2,bytes.fromhex('8b91')+struct.pack('<I',b+0x486fdb0+428)),(0x197d1b,bytes.fromhex('8345f43743')),
            (0x1902a3,bytes.fromhex('8bb9')+struct.pack('<I',b+0x456a19c+304)),
            (0x19033d,bytes.fromhex('01b3')+struct.pack('<I',b+0x486fdb0+464))):
        assert read(k,h,b+site,len(old))==old
        cave=alloc(4096);write(cave,emit(b,cave,entry,service,state,site,old))
        rule=(b+site,old,jump(b+site,cave).ljust(len(old),b'\x90'));rules.append(rule);g.hooks.append(rule)
    return rules,state

if __name__=='__main__':
    d=Path(__file__).parent;files=('service_priority_core.c','service_priority_core.obj')
    body=extract((d/files[1]).read_bytes(),b'_priority_op')
    m=dict(hashes={p:hashlib.sha256((d/p).read_bytes()).hexdigest() for p in files},bytes=len(body),relocations=0)
    (d/'service_priority_core.build.json').write_text(json.dumps(m,indent=2)+'\n');print(m)
