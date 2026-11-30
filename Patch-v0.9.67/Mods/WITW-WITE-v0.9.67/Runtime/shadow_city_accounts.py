"""D-only external city vehicle ledger. Never repurpose native city fields.

The old laboratory rules encoded owner bins and diagnostics in city records.
Redirect only those explicitly identified operands to separate allocated memory.
Native service fleets (+304/+308), freight and all original operands stay intact.
"""
import ctypes as C
import struct
from inspect_vehicle_logic import capstone
from damage_by_nation import read
from native_trials import new_file,hash_file

SIZE=8192*384
FIELDS=(324,328,340,344,356,360)

def redirect(rules,base,shadow):
    native=base+0x456a19c
    allowed={0x186699:1,0x1950c1:1,0x195090:1,0x186805:2,0x189828:1}
    md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32);md.detail=True
    result=[];changes=[]
    for address,old,new in rules:
        rva=address-base;body=bytearray(new);hits=0
        for i in md.disasm(new,address):
            for op in i.operands:
                if op.type!=capstone.x86.X86_OP_MEM:continue
                d=op.mem.disp & 0xffffffff;replacement=None
                if d in (native+324,native+340,native+356):
                    replacement=shadow+(d-native)
                elif rva==0x189828 and i.mnemonic=='add' and op.mem.base==capstone.x86.X86_REG_EDI and d==192:
                    replacement=(shadow-native+192)&0xffffffff
                if replacement is None:continue
                assert rva in allowed and i.disp_size==4,(hex(rva),i.mnemonic,i.op_str)
                p=i.address-address+i.disp_offset
                struct.pack_into('<I',body,p,replacement)
                changes.append(dict(rva=hex(i.address-base),old=d,new=replacement))
                hits+=1
        assert hits==allowed.get(rva,0),(hex(rva),hits,allowed.get(rva,0))
        result.append((address,old,bytes(body)))
    assert len(changes)==sum(allowed.values()),changes
    return result,changes

def allocate(g,initial=None):
    initial=bytes(SIZE) if initial is None else initial
    assert len(initial)==SIZE
    p=g.api.VirtualAllocEx(g.handle,None,SIZE,0x3000,4);assert p and p<0x80000000
    g.blocks.append(p)
    n=C.c_size_t();buf=C.create_string_buffer(initial)
    assert g.api.WriteProcessMemory(g.handle,p,buf,SIZE,C.byref(n)) and n.value==SIZE
    assert read(g.api,g.handle,p,SIZE)==initial
    return p

def sparse(data):
    assert len(data)==SIZE
    result=[]
    for cid in range(8192):
        values=[struct.unpack_from('<i',data,cid*384+f)[0] for f in FIELDS]
        assert all(x>=0 for x in values),(cid,values)
        if any(values):result.append(dict(city=cid,values=values))
    return result

def save_ledger(path,save_path,data,previous=None):
    import json
    record=dict(schema=1,save_sha256=hash_file(save_path),fields=FIELDS,
                previous=previous,rows=sparse(data))
    new_file(path,json.dumps(record,ensure_ascii=False,indent=2).encode('utf8'))
    return record

def load_ledger(path,save_path):
    import json
    r=json.loads(path.read_bytes())
    assert r['schema']==1 and r['save_sha256']==hash_file(save_path) and tuple(r['fields'])==FIELDS
    b=bytearray(SIZE);seen=set()
    for row in r['rows']:
        cid=row['city'];assert 0<=cid<8192 and cid not in seen;seen.add(cid)
        assert len(row['values'])==len(FIELDS)
        for f,x in zip(FIELDS,row['values']):
            assert 0<=x<=0x7fffffff
            struct.pack_into('<i',b,cid*384+f,x)
    return bytes(b)
