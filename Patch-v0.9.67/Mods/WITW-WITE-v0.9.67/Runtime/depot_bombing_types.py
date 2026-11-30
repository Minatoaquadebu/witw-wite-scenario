"""D-only trial: resolve a factory's model ID before native depot-strike tests."""
import ctypes as C,struct,json,sys
from ctypes import wintypes as W
from pathlib import Path
from base_national_hq import Asm
from axis_guards import jump,SideGuards
from damage_by_nation import kernel_api,module,read
from campaign_trucks import dump
SITE=0x2972c9
def emit(base,cave):
 old=bytes.fromhex('0fb70445')+struct.pack('<I',base+0x456a19c+200)
 a=Asm(cave);a.emit(old);a.emit('9c51 85c0');a.branch('0f84','done')
 a.emit('3d00100000');a.branch('0f83','done')
 a.emit('69c8e4000000 0fb781'+struct.pack('<I',base+0x14f92ca).hex())
 a.label('done');a.emit('599d');a.to('e9',base+SITE+len(old));return old,a.done()
def build(g):
 k,h,b=g.api,g.handle,g.base;cave=k.VirtualAllocEx(h,None,4096,0x3000,4);assert cave;g.blocks.append(cave)
 old,payload=emit(b,cave);assert read(k,h,b+SITE,len(old))==old
 n=C.c_size_t();buf=C.create_string_buffer(payload);assert k.WriteProcessMemory(h,cave,buf,len(payload),C.byref(n)) and n.value==len(payload)
 p=W.DWORD();assert k.VirtualProtectEx(h,cave,4096,0x20,C.byref(p));assert k.FlushInstructionCache(h,cave,len(payload))
 rule=(b+SITE,old,jump(b+SITE,cave).ljust(len(old),b'\x90'));g.hooks.append(rule);return rule
def main(pid,action,path):
 path=Path(path);k=kernel_api();m=module(k,pid);h=k.OpenProcess(0x438,False,pid);g=SideGuards(k,h,pid,m['base'])
 from save_completion_probe import write
 try:
  if action=='install':
   assert not path.exists();rule=build(g);at,old,new=rule;write(k,h,at,new,True)
   dump(path,dict(module=m,site=at,old=old.hex(),new=new.hex(),blocks=g.blocks));g.blocks=[];g.hooks=[]
  else:
   r=json.loads(path.read_bytes());assert r['module']==m and read(k,h,r['site'],len(bytes.fromhex(r['new'])))==bytes.fromhex(r['new'])
   write(k,h,r['site'],bytes.fromhex(r['old']),True)
   for at in r['blocks']:assert k.VirtualFreeEx(h,at,0,0x8000)
   dump(path.with_suffix('.restored.json'),dict(restored=True,module=m))
 finally:g.close();k.CloseHandle(h)
if __name__=='__main__':main(int(sys.argv[1]),sys.argv[2],sys.argv[3])
