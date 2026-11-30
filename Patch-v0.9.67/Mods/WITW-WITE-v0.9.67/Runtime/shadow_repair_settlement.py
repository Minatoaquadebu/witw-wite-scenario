"""Return unassigned legacy service-fleet repairs using external depot claims.

This is only the common legacy fleet. Owned workshops already credit their own
central pools in the native patched routine; this function must not credit them.
"""
import ctypes as C,json,struct
from contextlib import nullcontext
from native_trials import loadstate,bank,hash_file,new_file,pack,word,name
from campaign_trucks import field,put,dump
from shadow_city_accounts import load_ledger,save_ledger,SIZE
from depot_workshop import apportion
from damage_by_nation import read

def prepare(source,end):
    a,j=loadstate(source);raw,f=loadstate(end);data=bytearray(raw)
    before=load_ledger(source.with_suffix('.city-trucks.json'),source) if source.with_suffix('.city-trucks.json').exists() else bytes(SIZE)
    ledger=load_ledger(end.with_suffix('.city-trucks.json'),end)
    stocks=bank((data,f),15);opening=bank((a,j),15)
    fixed=int(stocks[13,3902]);pending=int(stocks[19,1479]);old_pending=int(opening[19,1479])
    assert int(opening[13,3902])==0
    claims={};prior=source.with_suffix('.repair-claims.json')
    if prior.exists():
        r=json.loads(prior.read_bytes());assert r['output_sha']==hash_file(source)
        claims={x['city']:x['pending'] for x in r['depots']}
    assert sum(claims.values())==old_pending
    lost={c:field(ledger,c*384+360)-field(before,c*384+360) for c in range(8192)}
    assert all(x>=0 for x in lost.values())
    admitted=fixed+pending-old_pending
    assert admitted==sum(lost.values())*95//100,(admitted,sum(lost.values()))
    lost={c:x for c,x in lost.items() if x or claims.get(c)}
    incoming=apportion(lost,admitted)
    queues={c:incoming[c]+claims.get(c,0) for c in lost}
    returns=apportion(queues,fixed);changes=[];rows=[]
    for c,amount in returns.items():
        p=f[9]+4+c*384
        assert word(raw,p+40)==2
        if amount:
            put(data,p+304,field(raw,p+304)+amount)
            changes.append((0x456a19c+c*384+304,raw[p+304:p+308],bytes(data[p+304:p+308])))
        rows.append(dict(city=c,name=name(raw,p),opening=claims.get(c,0),damaged=lost[c],admitted=incoming[c],repaired=amount,pending=queues[c]-amount))
    stocks[13,3902]=0
    if fixed:changes.append((0x20b1170+4*(13*4096+3902),struct.pack('<I',fixed),bytes(4)))
    assert sum(x['pending'] for x in rows)==pending and sum(returns.values())==fixed
    # Full-byte check: no other city fields or national stocks may change.
    rebuilt=bytearray(raw)
    for c,amount in returns.items():
        if amount:put(rebuilt,f[9]+4+c*384+304,field(raw,f[9]+4+c*384+304)+amount)
    bank((rebuilt,f),15)[13,3902]=0
    assert rebuilt==data
    return bytes(data),ledger,changes,dict(source_sha=hash_file(end),previous_sha=hash_file(source),repaired=fixed,pending=pending,depots=rows,scope='Only unassigned/common legacy depot vehicles; no Soviet/Western owned workshop credits')

def settle(g,source,end,turn,prepare_function=None,output=None,scope=None):
    data,ledger,changes,record=(prepare_function or prepare)(source,end)
    if output is None:output=end.parent/f'Settled AP {turn:03d}.sav'
    # Validate every live word before any write; input autosave is immutable.
    assert all(read(g.api,g.handle,g.base+r,len(old))==old for r,old,new in changes)
    new_file(output,pack(data));assert loadstate(output)[0]==data
    record['output_sha']=hash_file(output)
    save_ledger(output.with_suffix('.city-trucks.json'),output,ledger,hash_file(source))
    reserve=end.with_suffix('.reserve-trucks.json')
    if reserve.exists():
        r=json.loads(reserve.read_bytes());assert r['save_sha256']==hash_file(end)
        r['save_sha256']=hash_file(output);dump(output.with_suffix('.reserve-trucks.json'),r)
    service=end.with_suffix('.service-trucks.json')
    if service.exists():
        r=json.loads(service.read_bytes());assert r['save_sha256']==hash_file(end) and r['errors']==0
        r['save_sha256']=hash_file(output);dump(output.with_suffix('.service-trucks.json'),r)
    dump(output.with_suffix('.repair-claims.json'),record)
    with scope.frozen() if scope else nullcontext():
        assert all(read(g.api,g.handle,g.base+r,len(old))==old for r,old,new in changes)
        for r,old,new in changes:
            n=C.c_size_t();buf=C.create_string_buffer(new)
            assert g.api.WriteProcessMemory(g.handle,g.base+r,buf,len(new),C.byref(n)) and n.value==len(new)
        assert all(read(g.api,g.handle,g.base+r,len(new))==new for r,old,new in changes)
    dump(output.with_suffix('.live.json'),dict(output_sha=record['output_sha'],fields=len(changes),verified=True))
    print('External repair claims settled; returned:',record['repaired'],
          'national:',record.get('national_repaired',{}),'pending:',record['pending'],flush=True)
    return output
