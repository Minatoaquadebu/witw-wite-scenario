"""Bounded read-only trace of native file-load completion, D copy only."""
import ctypes as C,json,struct,sys
from pathlib import Path
from ctypes import wintypes as W
from base_national_hq import Asm
from axis_guards import SideGuards,jump
from damage_by_nation import kernel_api,module,read
from campaign_trucks import dump
from save_completion_probe import write,snapshot,SIZE
SITE=0x37fe19;OLD=bytes.fromhex('8b4de88ad8')

def emit(cave,state,target):
    a=Asm(cave);a.emit('9c60 8b1d'+struct.pack('<I',state).hex())
    a.emit('83fb10');a.branch('0f83','done')
    a.emit('69fb10020000 81c7'+struct.pack('<I',state+4).hex())
    a.emit('0fb6c0 8907 8bb53cf9ffff 31c9')
    a.label('scan');a.emit('81f9ff000000');a.branch('0f83','copied')
    a.emit('0fb7044e 6689444f10 6685c0');a.branch('0f84','copied')
    a.emit('41');a.branch('e9','scan')
    a.label('copied');a.emit('894f04 894f08 6631c0 6689444f10 ff05'+struct.pack('<I',state).hex())
    a.label('done');a.emit('619d');a.emit(OLD);a.to('e9',target);return a.done()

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
            dump(p,dict(module=m,state=state,cave=cave,site=site,old=OLD.hex(),new=chosen.hex(),body=body.hex()))
            write(k,h,site,chosen,True);print('load completion trace ACTIVE',p)
        else:
            r=json.loads(p.read_bytes());assert r['module']==m
            assert read(k,h,site,len(OLD))==bytes.fromhex(r['new']);result=snapshot(k,h,r)
            if op=='restore':
                write(k,h,site,OLD,True);dump(p.with_suffix('.result.json'),result)
                assert k.VirtualFreeEx(h,r['cave'],0,0x8000);assert k.VirtualFreeEx(h,r['state'],0,0x8000)
            else:assert op=='snapshot'
            print(json.dumps(result,ensure_ascii=False))
    finally:k.CloseHandle(h)

if __name__=='__main__':main(int(sys.argv[1]),sys.argv[2],sys.argv[3])
