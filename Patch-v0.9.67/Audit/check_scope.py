"""Execute scope predicates, quota/nationality paths and load invalidation."""
from pathlib import Path
import sys,struct,json
R=Path(__file__).resolve().parents[1]/'Mods/WITW-WITE-v0.9.67/Runtime';sys.path.insert(0,str(R));sys.path.insert(1,str(R/'deps'))
import unicorn as U,capstone
from unicorn.x86_const import *
from scenario_scope import gated,loader,TITLE_RVA,MAGIC,QUOTAS,SITES,BEGIN,END
from campaign_config import TITLES

B=0x850000;C=0x20000000;S=0x21000000;STACK=0x70000000;P=STACK+0x8000
DEC=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
REGS=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP)
def machine():
    u=U.Uc(U.UC_ARCH_X86,U.UC_MODE_32)
    for at,n in ((C,0x20000),(S,0x20000),(STACK,0x10000),(B+0x5fd4000,0x1000),(B+0x5da000,0x2000),(B+0x310000,0x2000)):
        u.mem_map(at,n)
    for reg,value in zip(REGS,(0x1234,0x2345,0x3456,0x4567,0x5678,0x6789,P,P-0x1000)):u.reg_write(reg,value)
    return u
def init(u,title,enabled=1,valid=1,epoch=7):
    u.mem_write(S,struct.pack('<8I',MAGIC,epoch,valid,0,enabled,0,0,0))
    u.mem_write(B+TITLE_RVA,title.encode('ascii').ljust(40,b'\0'))
def regs(u):return tuple(u.reg_read(r) for r in REGS)+(u.reg_read(UC_X86_REG_EFLAGS),)

count=0
sites=json.loads((Path(__file__).parent/'scope-reference.json').read_bytes())['rules']
for original in sites:
    old=bytes.fromhex(original['old']);new=bytes.fromhex(original['new'])
    if len(old)<5:old+=b'\x90'*3;new+=b'\x90'*3
    body=gated(B,C,S,original['address'],old,new,7)
    ins=list(DEC.disasm(body,C));entries=[ins[n+1].address+ins[n+1].size for n,i in enumerate(ins[:-1]) if i.mnemonic=='popal' and ins[n+1].mnemonic=='popfd']
    assert len(entries)==2
    cases=[(TITLES[0],1,1,7,True),(TITLES[1],1,1,7,True),('1943 Campaign',1,1,7,False),
           (TITLES[0],0,1,7,False),(TITLES[0],1,0,7,False),(TITLES[0],1,1,8,False),
           (TITLES[0][:-1]+'X',1,1,7,False)]
    for title,en,valid,epoch,active in cases:
      for flags in (0x202,0x246,0x693):
        u=machine();init(u,title,en,valid,epoch);u.mem_write(C,body);u.reg_write(UC_X86_REG_EFLAGS,flags);before=regs(u)
        u.emu_start(C,entries[0] if active else entries[1],count=1000)
        assert u.reg_read(UC_X86_REG_EIP)==entries[0 if active else 1] and regs(u)==before,(hex(original['address']),title,active)
        count+=1

# Every quota reference uses the same native array layout, including the prefix.
prefix=struct.pack('<5I',91,92,93,94,95);native=prefix+struct.pack('<10I',*QUOTAS)
private=bytearray(native);struct.pack_into('<3I',private,48,4,5,5)
forms=('ff3495','8b0c95','393485','3b3485','8b048d')
for form in forms:
    old=bytes.fromhex(form)+struct.pack('<I',B+0x5dad18);new=bytes.fromhex(form)+struct.pack('<I',S+0x1000)
    at=C+0x18000;body=gated(B,C,S,at,old,new)
    for title in (*TITLES,'1943 Campaign'):
      for index in range(15):
       for flags in (0x202,0x246,0x693):
        values=[]
        for wrapped in (False,True):
            u=machine();init(u,title);u.mem_write(B+0x5dad18,native);u.mem_write(S+0x1000,bytes(private));u.mem_write(C,body)
            for reg in (UC_X86_REG_EAX,UC_X86_REG_ECX,UC_X86_REG_EDX):u.reg_write(reg,index)
            u.reg_write(UC_X86_REG_EFLAGS,flags)
            selected=bytes(private) if title in TITLES else native
            if wrapped:u.emu_start(C,at+7,count=1000)
            else:
                u.mem_write(B+0x5dad18,selected);u.mem_write(at,old);u.emu_start(at,at+7,count=20)
            values.append((regs(u),bytes(u.mem_read(u.reg_read(UC_X86_REG_ESP),4))))
        assert values[0]==values[1],(form,title,index,values)
        count+=1

proof=json.loads((R/'nation-player-function-evidence.json').read_bytes());raw=bytearray.fromhex(proof['function_bytes'])
capture=json.loads((R/'running-game-code-manifest.json').read_bytes());delta=B-capture['module']['base']
for pos in (11,18):struct.pack_into('<I',raw,pos,struct.unpack_from('<I',raw,pos)[0]+delta)
at=B+0x310b48;old=bytes.fromhex('33c983f8020f44c1');new=old[:-1]+b'\xc0';body=gated(B,C,S,at,old,new)
for title in (*TITLES,'1943 Campaign'):
 for nation in range(65):
  values=[]
  for wrapped in (False,True):
    u=machine();init(u,title);u.mem_write(B+0x310b10,bytes(raw));u.mem_write(B+0x310b54,struct.pack('<4I',*(B+x for x in (0x310b26,0x310b2d,0x310b34,0x310b3b))))
    # The switch table lies outside the captured 65-byte function.
    table=bytes.fromhex('00000000000000000100020102010202020202020202020202020202020202020202020202020202020202020202020202020202020202020202020202020202')
    # Use the actual, hash-verified nominal country table from the analysis file.
    # Staged reference omits this helper; read captured source for this test only.
    switch=bytes.fromhex(json.loads((Path(__file__).parent/'scope-reference.json').read_bytes())['nominal_country_table_hex'])
    u.mem_write(B+0x310b64,switch)
    if wrapped:u.mem_write(at,b'\xe9'+struct.pack('<i',C-at-5)+b'\x90'*3);u.mem_write(C,body)
    elif title in TITLES:u.mem_write(at,new)
    u.reg_write(UC_X86_REG_ECX,nation);esp=u.reg_read(UC_X86_REG_ESP);u.mem_write(esp,struct.pack('<I',C+0x18000))
    u.emu_start(B+0x310b10,C+0x18000,count=1000);values.append(regs(u))
  assert values[0]==values[1],(title,nation,values)
  count+=1

# Loader epoch invalidation preserves caller registers, flags and native prologue.
for size in (1,7,127,259,500):
 for flags in (0x202,0x246,0x693):
  name=('档'*size).encode('utf-16-le');results=[]
  for wrapped in (False,True):
    u=machine();init(u,TITLES[0]);u.reg_write(UC_X86_REG_ECX,S+0x2000);u.mem_write(S+0x2000,name+b'\0\0');u.reg_write(UC_X86_REG_EFLAGS,flags)
    code=loader(B,C,S,True) if wrapped else BEGIN+b'\xe9'+struct.pack('<i',B+0x37fdc5-C-10)
    u.mem_write(C,code);u.emu_start(C,B+0x37fdc5,count=4000);results.append(regs(u))
    if wrapped:
        state=struct.unpack('<8I',u.mem_read(S,32));assert state[1:4]==(8,0,1)
        assert bytes(u.mem_read(S+32,min(size,259)*2+2))==name[:518]+b'\0\0'
  assert results[0]==results[1];count+=1
for ok in (0,1,128,255):
 for flags in (0x202,0x246,0x693):
  results=[]
  for wrapped in (False,True):
    u=machine();init(u,TITLES[0]);u.reg_write(UC_X86_REG_EAX,0x12340000|ok);u.reg_write(UC_X86_REG_EFLAGS,flags)
    body=loader(B,C,S,False) if wrapped else END+b'\xe9'+struct.pack('<i',B+0x37fe1e-C-10)
    u.mem_write(C,body);u.emu_start(C,B+0x37fe1e,count=1000);results.append(regs(u))
    if wrapped:assert struct.unpack('<8I',u.mem_read(S,32))[2]==bool(ok)
  assert results[0]==results[1];count+=1
print('PASS',count,'native scoped routes, all quota references, 65 nationalities, loader epochs, Unicode and ABI cases')
