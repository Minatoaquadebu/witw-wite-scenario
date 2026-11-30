"""Optional D-only physical-depot ownership ledger, still experimental."""
import ctypes as C,struct
from ctypes import wintypes as W
from base_national_hq import Asm
from axis_guards import jump
from damage_by_nation import read
from service_core_bytes import core

ROW_SIZE=32+8192*24
TRANSFER_OFFSET=ROW_SIZE+64+4+64*64
STATE_SIZE=TRANSFER_OFFSET+68
def encode(path,save,data):
    from native_trials import hash_file
    from campaign_trucks import dump
    assert len(data) in (ROW_SIZE,STATE_SIZE)
    header=struct.unpack_from('<8I',data);rows=[]
    for c in range(8192):
        values=list(struct.unpack_from('<6i',data,32+c*24))
        assert all(x>=0 for x in values),(c,values)
        if any(values):rows.append(dict(city=c,values=values))
    record=dict(schema=1,save_sha256=hash_file(save),errors=header[0],last_call=header[1],last_city=header[2],issued=list(header[3:5]),returned=list(header[5:7]),moves=header[7],rows=rows)
    if len(data)==STATE_SIZE:
        record['diagnostic']=list(struct.unpack_from('<16I',data,ROW_SIZE))
        count=struct.unpack_from('<I',data,ROW_SIZE+64)[0]
        record['trace_count']=count
        record['portsmouth_trace']=[list(struct.unpack_from('<16I',data,ROW_SIZE+68+64*(i%64))) for i in range(max(0,count-64),count)]
        entries,sov,west=struct.unpack_from('<3I',data,TRANSFER_OFFSET)
        record['warehouse_transfers']=dict(entries=entries,vehicles=[sov,west])
        entries,sov,west=struct.unpack_from('<3I',data,TRANSFER_OFFSET+12)
        record['warehouse_combat_losses']=dict(entries=entries,vehicles=[sov,west])
        entries,sov,west=struct.unpack_from('<3I',data,TRANSFER_OFFSET+24)
        record['warehouse_evacuations']=dict(entries=entries,vehicles=[sov,west])
        record['evacuation_probe']=[list(struct.unpack_from('<4I',data,TRANSFER_OFFSET+36+16*i)) for i in (0,1)]
    dump(path,record);return record

def decode(path,save):
    import json
    from native_trials import hash_file
    r=json.loads(path.read_bytes());assert r['schema']==1 and r['save_sha256']==hash_file(save) and r['errors']==0
    data=bytearray(STATE_SIZE);seen=set()
    for row in r['rows']:
        c=row['city'];values=row['values'];assert 0<=c<8192 and c not in seen and len(values)==6;seen.add(c)
        assert all(type(x)==int and 0<=x<=0x7fffffff for x in values)
        struct.pack_into('<6i',data,32+c*24,*values)
    return bytes(data)

def emit(base,cave,core_address,state,site,target,original=b'',native_call=None):
    a=Asm(cave)
    a.emit('9c60 89e0 50 68'+struct.pack('<I',site).hex()+' 68'+struct.pack('<I',state).hex()+' 68'+struct.pack('<I',base).hex())
    a.to('e8',core_address);a.emit('83c410 619d');a.emit(original)
    if native_call is not None:a.to('e8',base+native_call)
    a.to('e9',target)
    return a.done()

def build(g,selected,opening=None):
    k,h,base=g.api,g.handle,g.base
    def alloc(size):
        p=k.VirtualAllocEx(h,None,size,0x3000,4);assert p and p<0x80000000;g.blocks.append(p);return p
    def write(p,b,execute=False):
        n=C.c_size_t();buf=C.create_string_buffer(b)
        assert k.WriteProcessMemory(h,p,buf,len(b),C.byref(n)) and n.value==len(b)
        assert read(k,h,p,len(b))==b
        if execute:
            old=W.DWORD();assert k.VirtualProtectEx(h,p,len(b),0x20,C.byref(old));assert k.FlushInstructionCache(h,p,len(b))
    body=core();state=alloc(STATE_SIZE);entry=alloc(len(body));write(entry,body,True)
    if opening is not None:
        assert len(opening)==STATE_SIZE and not any(opening[:32]);write(state,opening)
    result=[];sites=set()
    for address,old,new in selected:
        site=address-base
        if site in (0x186805,0x189828):
            assert new[0]==0xe9
            target=address+5+struct.unpack_from('<i',new,1)[0]
            cave=alloc(4096);body=emit(base,cave,entry,state,site,target);write(cave,body,True)
            new=jump(address,cave).ljust(len(old),b'\x90');sites.add(site)
        result.append((address,old,new))
    assert sites=={0x186805,0x189828}
    for site,prefix,offset,suffix in ((0x197789,'0191',304,''),(0x187fee,'8981',304,''),
            (0x195b38,'8993',304,''),(0x195b42,'c783',308,'00000000'),
            (0x195b50,'8983',308,''),(0x195b89,'898b',304,''),
            (0x191182,'89b3',304,'')):
        old=bytes.fromhex(prefix)+struct.pack('<I',base+0x456a19c+offset)+bytes.fromhex(suffix)
        assert read(k,h,base+site,len(old))==old
        cave=alloc(4096);write(cave,emit(base,cave,entry,state,site,base+site+len(old),old),True)
        rule=(base+site,old,jump(base+site,cave).ljust(len(old),b'\x90'));result.append(rule);g.hooks.append(rule)
    for site in (0x328de9,0x328df4):
        helper=0x3267b0;old=b'\xe8'+struct.pack('<i',helper-site-5)
        assert read(k,h,base+site,5)==old
        cave=alloc(4096);write(cave,emit(base,cave,entry,state,site,base+site+5,native_call=helper),True)
        rule=(base+site,old,jump(base+site,cave));result.append(rule);g.hooks.append(rule)
    return result,state,(entry,state)
