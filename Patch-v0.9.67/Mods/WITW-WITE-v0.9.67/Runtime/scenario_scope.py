"""Native, fail-closed campaign gates; no polling window on scenario changes.

Every effect checks the complete native campaign identity. The loader increments
an epoch before reading a file, invalidating all previously attached truck books.
Quota changes use private lookup data; the game's global quota table stays native.
"""
import ctypes as C,json,struct
from contextlib import contextmanager
from pathlib import Path
from ctypes import wintypes as W
from western_player_patch import kernel_api,module,read
from axis_guards import SideGuards,jump,relocate
from base_national_hq import Asm
from save_completion_probe import write
from campaign_config import TITLES
from game_target import validate

TITLE_RVA=0x5fd4754
MAGIC=0x53463743
SIZE=32+520
LOAD_BEGIN=0x37fdc0;BEGIN=bytes.fromhex('558bec6aff')
LOAD_END=0x37fe19;END=bytes.fromhex('8b4de88ad8')
QUOTAS=(4,3,3,2,2,2,2,3,4,4)
SITES=(0x105739,0x1fbc70,0x22f7d6,0x22fa85,0x3d8910)
ROOT=Path(__file__).resolve().parent

class ScopeChanged(RuntimeError):pass

def predicate(a,base,state,no,epoch=None):
    for off in (8,16):
        a.emit('833d'+struct.pack('<I',state+off).hex()+'01');a.branch('0f85',no)
    if epoch is not None:
        a.emit('813d'+struct.pack('<II',state+4,epoch).hex());a.branch('0f85',no)
    for n,title in enumerate(TITLES):
        raw=title.encode('ascii').ljust(40,b'\0')
        for pos in range(0,40,4):
            a.emit('813d'+struct.pack('<I',base+TITLE_RVA+pos).hex()+raw[pos:pos+4].hex())
            a.branch('0f85',f'title_{n}_failed')
        a.branch('e9','scope_yes')
        a.label(f'title_{n}_failed')
    a.branch('e9',no);a.label('scope_yes')

def gated(base,cave,state,address,old,new,epoch=None):
    a=Asm(cave);a.emit('9c60');predicate(a,base,state,'native',epoch)
    a.emit('619d');a.emit(relocate(new,address,cave+len(a.b)))
    a.to('e9',address+len(old));a.label('native');a.emit('619d')
    a.emit(relocate(old,address,cave+len(a.b)));a.to('e9',address+len(old));return a.done()

def loader(base,cave,state,entry):
    a=Asm(cave);a.emit('9c60')
    if entry:
        a.emit('ff05'+struct.pack('<I',state+4).hex())
        a.emit('c705'+struct.pack('<II',state+8,0).hex())
        a.emit('c705'+struct.pack('<II',state+12,1).hex())
        a.emit('8b742418 31c9') # Original ECX is the UTF-16 file path.
        a.label('copy');a.emit('81f903010000');a.branch('0f83','copied')
        a.emit('0fb7044e 6689044d'+struct.pack('<I',state+32).hex()+'6685c0')
        a.branch('0f84','copied');a.emit('41');a.branch('e9','copy')
        a.label('copied');a.emit('6631c0 6689044d'+struct.pack('<I',state+32).hex())
        original=BEGIN;target=LOAD_BEGIN
    else:
        a.emit('84c0 0f95c0 0fb6c0 a3'+struct.pack('<I',state+8).hex())
        a.emit('a3'+struct.pack('<I',state+28).hex())
        a.emit('c705'+struct.pack('<II',state+12,0).hex())
        a.emit('ff05'+struct.pack('<I',state+24).hex());original=END;target=LOAD_END
    a.emit('619d');a.emit(original);a.to('e9',base+target+5);return a.done()

def path_for(pid):return ROOT/f'scenario-scope-{pid}.json'

def open_scope(pid):
    k=kernel_api();m=module(k,pid);validate(m['path']);h=k.OpenProcess(0x438,False,pid)
    assert h
    return k,h,m

def status(k,h,record):
    raw=read(k,h,record['state'],SIZE);values=struct.unpack_from('<8I',raw)
    assert values[0]==MAGIC
    title=read(k,h,record['module']['base']+TITLE_RVA,40).split(b'\0')[0].decode('ascii',errors='replace')
    # Decode aligned UTF-16, not a byte-pattern split.
    units=struct.unpack_from('<260H',raw,32);length=next((i for i,x in enumerate(units) if not x),260)
    return dict(epoch=values[1],loaded=bool(values[2]),loading=bool(values[3]),enabled=bool(values[4]),bound=values[5],loads=values[6],success=values[7],
        title=title,path=raw[32:32+length*2].decode('utf-16-le'),effective=values[2]==values[4]==1 and title in TITLES)

def ensure(pid):
    k,h,m=open_scope(pid);p=path_for(pid)
    try:
        if p.exists():
            r=json.loads(p.read_bytes())
            if r['module']!=m:raise RuntimeError('Stale scope manifest; preserve it before using this PID again.')
            assert all(read(k,h,x['address'],len(bytes.fromhex(x['new'])))==bytes.fromhex(x['new']) for x in r['rules'])
            assert read(k,h,r['state'],4)==struct.pack('<I',MAGIC)
            write(k,h,r['state']+16,struct.pack('<I',1));return r
        g=SideGuards(k,h,pid,m['base']);b=m['base'];rules=[]
        def allocate(n):
            at=k.VirtualAllocEx(h,None,n,0x3000,4);assert at and at<0x80000000;g.blocks.append(at);return at
        state=allocate(4096);write(k,h,state,struct.pack('<8I',MAGIC,0,0,0,1,0,0,0))
        table=allocate(4096);native=read(k,h,b+0x5dad18,60)
        assert struct.unpack_from('<10I',native,20)==QUOTAS
        private=bytearray(native);struct.pack_into('<3I',private,20+28,4,5,5);write(k,h,table,bytes(private))
        def rule(site,old,new=None,payload=None):
            assert read(k,h,b+site,len(old))==old
            cave=allocate(4096)
            body=payload(cave) if payload else gated(b,cave,state,b+site,old,new)
            write(k,h,cave,body,True);prot=W.DWORD();assert k.VirtualProtectEx(h,cave,4096,0x20,C.byref(prot))
            rules.append((b+site,old,jump(b+site,cave).ljust(len(old),b'\x90')))
        rule(LOAD_BEGIN,BEGIN,payload=lambda cave:loader(b,cave,state,True))
        rule(LOAD_END,END,payload=lambda cave:loader(b,cave,state,False))
        old=bytes.fromhex('33c983f8020f44c1');rule(0x310b48,old,old[:-1]+b'\xc0')
        for site in SITES:
            old=read(k,h,b+site,7);assert struct.unpack_from('<I',old,3)[0]==b+0x5dad18
            rule(site,old,old[:3]+struct.pack('<I',table))
        r=dict(schema=1,module=m,state=state,blocks=g.blocks,titles=TITLES,rules=[dict(address=a,old=o.hex(),new=n.hex()) for a,o,n in rules])
        # Persist before installing the first entry, so failures are recoverable.
        p.write_text(json.dumps(r,indent=2),encoding='utf8')
        done=[]
        try:
            for a,o,n in rules:write(k,h,a,n,True);done.append((a,o))
        except BaseException:
            for a,o in reversed(done):write(k,h,a,o,True)
            raise
        return r
    finally:k.CloseHandle(h)

def command(pid,action):
    if action=='apply':r=ensure(pid)
    else:r=json.loads(path_for(pid).read_bytes())
    k,h,m=open_scope(pid)
    try:
        assert r['module']==m
        if action=='restore':write(k,h,r['state']+16,bytes(4))
        s=status(k,h,r)
        return dict(pid=pid,scope_installed=True,enabled=s['enabled'],effective=s['effective'],title=s['title'],epoch=s['epoch'],
            native_annual_table_unchanged=struct.unpack('<10I',read(k,h,m['base']+0x5dad2c,40))==QUOTAS)
    finally:k.CloseHandle(h)

class Binding:
    def __init__(self,pid,k,h,base):
        self.pid=pid;self.k,self.h,self.base=k,h,base;self.record=ensure(pid);s=status(k,h,self.record)
        assert s['effective'] and not s['loading'] and not s['bound'],'Expected the verified patch campaign, with no other controller.'
        self.epoch=s['epoch'];self.state=self.record['state'];self.changed=False
        write(k,h,self.state+20,struct.pack('<I',1))
    def check(self):
        s=status(self.k,self.h,self.record)
        if not s['effective'] or s['epoch']!=self.epoch:
            self.changed=True
            raise ScopeChanged('A load or scenario change invalidated the previous truck books; all native gates now bypass them.')
    def wrap(self,g,rules):
        output=[]
        for address,old,new in rules:
            if len(old)<5:
                from inspect_vehicle_logic import capstone
                body=read(g.api,g.handle,address,24);decoder=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32);length=0
                for ins in decoder.disasm(body,address):
                    length+=ins.size
                    if length>=5:break
                assert body.startswith(old);new+=body[len(old):length];old=body[:length]
            cave=g.api.VirtualAllocEx(g.handle,None,4096,0x3000,4);assert cave;g.blocks.append(cave)
            payload=gated(g.base,cave,self.state,address,old,new,self.epoch);write(g.api,g.handle,cave,payload,True)
            prot=W.DWORD();assert g.api.VirtualProtectEx(g.handle,cave,4096,0x20,C.byref(prot))
            output.append((address,old,jump(address,cave).ljust(len(old),b'\x90')))
        return output
    @contextmanager
    def frozen(self):
        """Commit live settlement while the native loader cannot change epochs."""
        class Thread(C.Structure):
            _fields_=[('size',W.DWORD),('usage',W.DWORD),('tid',W.DWORD),('pid',W.DWORD),('base',W.LONG),('delta',W.LONG),('flags',W.DWORD)]
        k=self.k
        k.CreateToolhelp32Snapshot.argtypes=[W.DWORD,W.DWORD];k.CreateToolhelp32Snapshot.restype=W.HANDLE
        k.Thread32First.argtypes=[W.HANDLE,C.POINTER(Thread)];k.Thread32Next.argtypes=k.Thread32First.argtypes
        k.OpenThread.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenThread.restype=W.HANDLE
        k.SuspendThread.argtypes=[W.HANDLE];k.SuspendThread.restype=W.DWORD
        k.ResumeThread.argtypes=[W.HANDLE];k.ResumeThread.restype=W.DWORD
        snapshot=k.CreateToolhelp32Snapshot(4,0);assert snapshot and snapshot!=C.c_void_p(-1).value
        handles=[]
        try:
            row=Thread();row.size=C.sizeof(row);ok=k.Thread32First(snapshot,C.byref(row))
            while ok:
                if row.pid==self.pid:
                    thread=k.OpenThread(2,False,row.tid);assert thread
                    try:assert k.SuspendThread(thread)!=0xffffffff
                    except BaseException:k.CloseHandle(thread);raise
                    handles.append(thread)
                ok=k.Thread32Next(snapshot,C.byref(row))
            assert handles
            self.check()
            yield
            self.check()
        finally:
            for thread in reversed(handles):k.ResumeThread(thread);k.CloseHandle(thread)
            k.CloseHandle(snapshot)
    def close(self):write(self.k,self.h,self.state+20,bytes(4))
