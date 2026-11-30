"""D-only bounded save-completion trace; never changes native save semantics.

Install/restore only at an observed idle game screen. A full buffer stops logging.
This is diagnostic evidence, not automatic ledger persistence.
"""
import ctypes as C,json,struct,sys
from pathlib import Path
from ctypes import wintypes as W
from base_national_hq import Asm
from axis_guards import SideGuards,jump
from damage_by_nation import kernel_api,module,read
from campaign_trucks import dump
SITE=0x386e22;OLD=bytes.fromhex('8845ef84c0');CAP=16;STRIDE=528;SIZE=4+CAP*STRIDE

def emit(cave,state,target):
    a=Asm(cave);a.emit('9c60 8b1d'+struct.pack('<I',state).hex())
    a.emit('83fb10');a.branch('0f83','done')
    a.emit('69fb10020000 81c7'+struct.pack('<I',state+4).hex())
    a.emit('0fb6c0 8907 8b4de4 894f04 81f9ff000000');a.branch('0f86','bounded')
    a.emit('b9ff000000');a.label('bounded');a.emit('894f08 8d75d4 837de807')
    a.branch('0f86','inline');a.emit('8b75d4');a.label('inline')
    a.emit('83c710 fc f366a5 6631c0 66ab ff05'+struct.pack('<I',state).hex())
    a.label('done');a.emit('619d');a.emit(OLD);a.to('e9',target);return a.done()

def write(k,h,p,b,execute=False):
    old=W.DWORD();assert k.VirtualProtectEx(h,p,len(b),0x40 if execute else 4,C.byref(old))
    try:
        n=C.c_size_t();buf=C.create_string_buffer(b)
        assert k.WriteProcessMemory(h,p,buf,len(b),C.byref(n)) and n.value==len(b)
        assert read(k,h,p,len(b))==b
        if execute:assert k.FlushInstructionCache(h,p,len(b))
    finally:
        unused=W.DWORD();assert k.VirtualProtectEx(h,p,len(b),old.value,C.byref(unused))

def snapshot(k,h,r):
    raw=read(k,h,r['state'],SIZE);count=struct.unpack_from('<I',raw)[0];assert count<=CAP
    rows=[]
    for n in range(count):
        off=4+n*STRIDE;ok,length,copied,_=struct.unpack_from('<4I',raw,off)
        assert copied<=255
        rows.append(dict(success=ok,length=length,copied=copied,name=raw[off+16:off+16+copied*2].decode('utf-16-le')))
    return dict(count=count,capacity=CAP,records=rows)

def main(pid,op,path):
    p=Path(path);k=kernel_api();m=module(k,pid);h=k.OpenProcess(0x438,False,pid);assert h
    try:
        g=SideGuards(k,h,pid,m['base']);site=m['base']+SITE
        if op=='install':
            assert not p.exists() and read(k,h,site,len(OLD))==OLD
            state=k.VirtualAllocEx(h,None,SIZE,0x3000,4);cave=k.VirtualAllocEx(h,None,4096,0x3000,4)
            assert state and cave and max(state,cave)<0x80000000
            body=emit(cave,state,site+len(OLD));write(k,h,cave,body)
            prot=W.DWORD();assert k.VirtualProtectEx(h,cave,4096,0x20,C.byref(prot));assert k.FlushInstructionCache(h,cave,len(body))
            chosen=jump(site,cave)
            r=dict(module=m,state=state,cave=cave,site=site,old=OLD.hex(),new=chosen.hex(),body=body.hex())
            dump(p,r);write(k,h,site,chosen,True);print('save completion trace ACTIVE',p)
        else:
            r=json.loads(p.read_bytes());assert r['module']==m
            assert read(k,h,site,len(OLD))==bytes.fromhex(r['new'])
            result=snapshot(k,h,r)
            if op=='restore':
                write(k,h,site,OLD,True);dump(p.with_suffix('.result.json'),result)
                assert k.VirtualFreeEx(h,r['cave'],0,0x8000);assert k.VirtualFreeEx(h,r['state'],0,0x8000)
            else:assert op=='snapshot'
            print(json.dumps(result,ensure_ascii=False))
    finally:k.CloseHandle(h)

if __name__=='__main__':main(int(sys.argv[1]),sys.argv[2],sys.argv[3])
