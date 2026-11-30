"""Read-only snapshot of installed experimental truck ledgers.

No coherence guarantee while logistics is executing; use only for diagnostics.
"""
import json,struct,sys
from pathlib import Path
from damage_by_nation import kernel_api,module,read

def peek(pid,path):
    record=json.loads(Path(path).read_bytes());k=kernel_api();m=module(k,pid)
    assert m==record['module'];h=k.OpenProcess(0x410,False,pid);assert h
    try:
        def state(site,offset,prefix):
            rule=next(r for r in record['rules'] if r['address']==m['base']+site)
            jump=bytes.fromhex(rule['new']);assert read(k,h,rule['address'],len(jump))==jump
            cave=rule['address']+5+struct.unpack_from('<i',jump,1)[0]
            code=read(k,h,cave,40);assert code.startswith(bytes.fromhex(prefix))
            return struct.unpack_from('<I',code,offset)[0]
        reserve=record.get('reserve_state') or state(0x18b7a0,16,'9c608b44241831d25250')
        service=record.get('service_state') or state(0x186805,11,'9c6089e050')
        result=dict(reserve_address=reserve,service_address=service,
                    reserve_header=list(struct.unpack('<12I',read(k,h,reserve,48))),
                    service_header=list(struct.unpack('<8I',read(k,h,service,32))))
        if any(r['address']==m['base']+0x197cc2 for r in record['rules']):
            priority=record.get('priority_state') or state(0x197cc2,11,'9c6089e050')
            result.update(priority_address=priority,priority_header=list(struct.unpack('<9I',read(k,h,priority,36))))
        return result
    finally:k.CloseHandle(h)

if __name__=='__main__':print(json.dumps(peek(int(sys.argv[1]),sys.argv[2])))
