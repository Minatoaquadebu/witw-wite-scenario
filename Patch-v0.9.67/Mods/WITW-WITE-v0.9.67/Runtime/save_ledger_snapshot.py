"""Capture external ledgers at native save completion, without blocking game.

Four immutable slots: never overwrite evidence or change game/ledger contents.
Diagnostic stage only; sidecar export and load adoption are separate work.
"""
import ctypes as C,json,struct,sys
from pathlib import Path
from ctypes import wintypes as W
from base_national_hq import Asm
from axis_guards import SideGuards,jump
from damage_by_nation import kernel_api,module,read
from campaign_trucks import dump
from peek_shadow_runtime import peek
from save_completion_probe import write,SITE,OLD
from shadow_city_accounts import SIZE as CITY_SIZE
from service_fleet import ROW_SIZE as SERVICE_SIZE
LENGTHS=(CITY_SIZE,1140,SERVICE_SIZE)
CAP=4;META=528;STRIDE=META+sum(LENGTHS);SIZE=8+CAP*STRIDE
SAVE_WRITER=0x1baa60
ALTERNATE_CALLERS=(0x386c1a,0x1bb97e,0x38021e)

def capture_start(a,state,stride,capacity,rolling):
    a.emit('9c60 8b1d'+struct.pack('<I',state).hex())
    if rolling:
        assert capacity and not capacity&(capacity-1)
        a.emit('83e3'+f'{capacity-1:02x}')
    else:
        a.emit(f'83fb{capacity:02x}');a.branch('0f83','full')
    a.emit('69fb'+struct.pack('<I',stride).hex()+' 81c7'+struct.pack('<I',state+8).hex())
    if rolling:
        a.emit('c7470c00000000')

def capture_end(a,state,rolling):
    if rolling:
        a.emit('a1'+struct.pack('<I',state).hex()+' 40 89420c a3'+struct.pack('<I',state).hex())
    else:
        a.emit('ff05'+struct.pack('<I',state).hex());a.branch('e9','done')
        a.label('full');a.emit('ff05'+struct.pack('<I',state+4).hex())
        a.label('done')
    a.emit('619d')

def emit(cave,state,target,addresses,lengths=LENGTHS,capacity=CAP,rolling=False):
    stride=META+sum(lengths);a=Asm(cave)
    assert 1<=capacity<=127
    capture_start(a,state,stride,capacity,rolling)
    a.emit('89fa 0fb6c0 8907 8b4de4 894f04 81f9ff000000');a.branch('0f86','bounded')
    a.emit('b9ff000000');a.label('bounded');a.emit('894f08 8d75d4 837de807')
    a.branch('0f86','inline');a.emit('8b75d4');a.label('inline')
    a.emit('83c710 fc f366a5 6631c0 66ab')
    offset=META
    for address,length in zip(addresses,lengths):
        assert length%4==0
        a.emit('8dba'+struct.pack('<I',offset).hex()+' be'+struct.pack('<I',address).hex()+' b9'+struct.pack('<I',length//4).hex()+' f3a5')
        offset+=length
    capture_end(a,state,rolling)
    a.emit(OLD);a.to('e9',target);return a.done()

def emit_alternate(base,cave,state,site,addresses,capacity,lengths=LENGTHS,rolling=False):
    """Replay a complete native save call, then copy its path and ledgers."""
    stride=META+sum(lengths);a=Asm(cave)
    a.to('e8',base+SAVE_WRITER)
    capture_start(a,state,stride,capacity,rolling)
    a.emit('89fa 0fb6c0 8907')
    if site==0x386c1a:
        a.emit('8db588ecffff')  # path buffer at EBP-0x1378
    elif site==0x1bb97e:
        a.emit('8d75dc 837df007');a.branch('0f86','inline');a.emit('8b75dc');a.label('inline')
    else:
        assert site==0x38021e
        a.emit('8b74240c 8bb62c030000')  # original ESP+0x328; saved ESP includes PUSHFD
    a.emit('31c9')
    a.label('scan');a.emit('81f9ff000000');a.branch('0f83','copied')
    a.emit('0fb7044e 6689444f10 6685c0');a.branch('0f84','copied')
    a.emit('41');a.branch('e9','scan')
    a.label('copied');a.emit('894f04 894f08 6631c0 6689444f10')
    offset=META
    for address,length in zip(addresses,lengths):
        assert length%4==0
        a.emit('fc 8dba'+struct.pack('<I',offset).hex()+' be'+struct.pack('<I',address).hex()+' b9'+struct.pack('<I',length//4).hex()+' f3a5')
        offset+=length
    capture_end(a,state,rolling)
    a.to('e9',base+site+5);return a.done()

def build(g,addresses,capacity,rolling=False):
    """Let the owner of the ledger allocations also own their save hook."""
    k,h=g.api,g.handle;site=g.base+SITE
    assert read(k,h,site,len(OLD))==OLD
    state=k.VirtualAllocEx(h,None,8+STRIDE*capacity,0x3000,4)
    assert state and state<0x80000000;g.blocks.append(state)
    rules=[]
    for rva in (SITE,*ALTERNATE_CALLERS):
        site=g.base+rva
        original=OLD if rva==SITE else b'\xe8'+struct.pack('<i',SAVE_WRITER-rva-5)
        assert read(k,h,site,len(original))==original
        cave=k.VirtualAllocEx(h,None,4096,0x3000,4)
        assert cave and cave<0x80000000;g.blocks.append(cave)
        body=emit(cave,state,site+len(OLD),addresses,capacity=capacity,rolling=rolling) if rva==SITE else emit_alternate(g.base,cave,state,rva,addresses,capacity,rolling=rolling)
        write(k,h,cave,body)
        previous=W.DWORD();assert k.VirtualProtectEx(h,cave,4096,0x20,C.byref(previous))
        assert k.FlushInstructionCache(h,cave,len(body))
        rules.append((site,original,jump(site,cave)))
    return rules,state

def completed(k,h,state,capacity,start,rolling=False):
    count,dropped=struct.unpack('<2I',read(k,h,state,8))
    assert start<=count and not dropped and (count-start if rolling else count)<=capacity,(start,count,dropped,capacity)
    for index in range(start,count):
        address=state+8+(index%capacity)*STRIDE
        raw=read(k,h,address,STRIDE)
        ok,length,copied,generation=struct.unpack_from('<4I',raw)
        if rolling:
            assert generation==struct.unpack('<I',read(k,h,address+12,4))[0]==index+1,'Save snapshot was overwritten before it could be read'
        assert copied<=255
        path=Path(raw[16:16+copied*2].decode('utf-16-le')) if ok==1 and length==copied<255 else None
        yield index,path,raw

def main(pid,op,path,installed=None):
    p=Path(path);k=kernel_api();m=module(k,pid);h=k.OpenProcess(0x438,False,pid);assert h
    try:
        g=SideGuards(k,h,pid,m['base']);site=m['base']+SITE
        if op=='install':
            assert not p.exists() and read(k,h,site,len(OLD))==OLD
            manifest=json.loads(Path(installed).read_bytes());ptr=peek(pid,installed);assert manifest['module']==m
            addresses=(manifest['shadow'],ptr['reserve_address'],ptr['service_address'])
            state=k.VirtualAllocEx(h,None,SIZE,0x3000,4);cave=k.VirtualAllocEx(h,None,4096,0x3000,4)
            assert state and cave and max(state,cave)<0x80000000
            body=emit(cave,state,site+len(OLD),addresses);write(k,h,cave,body)
            prot=W.DWORD();assert k.VirtualProtectEx(h,cave,4096,0x20,C.byref(prot));assert k.FlushInstructionCache(h,cave,len(body))
            chosen=jump(site,cave)
            dump(p,dict(module=m,state=state,cave=cave,site=site,old=OLD.hex(),new=chosen.hex(),body=body.hex(),addresses=addresses,lengths=LENGTHS,installed=str(installed)))
            write(k,h,site,chosen,True);print('save ledger snapshot ACTIVE',p)
        else:
            r=json.loads(p.read_bytes());assert r['module']==m
            assert read(k,h,site,len(OLD))==bytes.fromhex(r['new'])
            count,dropped=struct.unpack('<2I',read(k,h,r['state'],8));assert count<=CAP
            rows=[]
            for n in range(count):
                b=read(k,h,r['state']+8+n*STRIDE,STRIDE)
                ok,length,copied,_=struct.unpack_from('<4I',b);assert copied<=255
                rows.append(dict(index=n,success=ok,length=length,name=b[16:16+copied*2].decode('utf-16-le')))
                if op=='restore':
                    out=p.parent/(p.stem+f'-{n}.bin');assert not out.exists();out.write_bytes(b)
            result=dict(count=count,dropped=dropped,rows=rows)
            if op=='restore':
                write(k,h,site,OLD,True);dump(p.with_suffix('.result.json'),result)
                assert k.VirtualFreeEx(h,r['cave'],0,0x8000);assert k.VirtualFreeEx(h,r['state'],0,0x8000)
            else:assert op=='snapshot'
            print(json.dumps(result,ensure_ascii=False))
    finally:k.CloseHandle(h)

if __name__=='__main__':main(int(sys.argv[1]),*sys.argv[2:])
