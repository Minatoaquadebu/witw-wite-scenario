"""Allocate native depot workshop output by city and original fleet source."""
import json,struct
from native_trials import loadstate,bank,hash_file,word,name
from campaign_trucks import field,put
from shadow_city_accounts import load_ledger,SIZE
from service_fleet import decode,STATE_SIZE
from depot_workshop import apportion

def prepare(source,end):
    a,j=loadstate(source);raw,f=loadstate(end);data=bytearray(raw)
    before=load_ledger(source.with_suffix('.city-trucks.json'),source) if source.with_suffix('.city-trucks.json').exists() else bytes(SIZE)
    ledger=load_ledger(end.with_suffix('.city-trucks.json'),end)
    fleets=[]
    for p in (source,end):
        q=p.with_suffix('.service-trucks.json');fleets.append(decode(q,p) if q.exists() else bytes(STATE_SIZE))
    stocks=bank((data,f),15);opening=bank((a,j),15)
    fixed=int(stocks[13,3902]);pending=int(stocks[19,1479]);old_pending=int(opening[19,1479])
    assert int(opening[13,3902])==0
    claims={};prior=source.with_suffix('.repair-claims.json')
    if prior.exists():
        r=json.loads(prior.read_bytes());assert r['output_sha']==hash_file(source)
        for x in r['depots']:
            key=(x['city'],x.get('owner',0));assert key not in claims;claims[key]=x['pending']
    assert sum(claims.values())==old_pending
    lost={}
    for c in range(8192):
        total=field(ledger,c*384+360)-field(before,c*384+360)
        own=[field(fleets[1],32+c*24+16+4*i)-field(fleets[0],32+c*24+16+4*i) for i in range(2)]
        assert min(total,*own)>=0 and sum(own)<=total,(c,total,own)
        for owner,value in zip((0,12,15),(total-sum(own),*own)):
            key=(c,owner)
            if value or claims.get(key):lost[key]=value
    admitted=fixed+pending-old_pending
    assert admitted==sum(lost.values())*95//100,(admitted,sum(lost.values()))
    incoming=apportion(lost,admitted);queues={k:incoming[k]+claims.get(k,0) for k in lost}
    returns=apportion(queues,fixed);rows=[];changed={};national={12:0,15:0}
    for (c,owner),amount in returns.items():
        p=f[9]+4+c*384
        if not amount:
            destination=None
        elif owner:
            national[owner]+=amount
            destination=owner
        elif word(raw,p+40)==2:
            put(data,p+304,field(data,p+304)+amount);changed[0x456a19c+c*384+304]=(p+304,p+308)
            destination='depot'
        else:
            # A captured depot no longer receives earlier Allied workshop output.
            stocks[12,1483]+=amount
            index=12*4096+1483
            word_offset=f[15]+4*index
            changed[0x20b1170+4*index]=(word_offset,word_offset+4)
            destination='allied_unassigned'
        k=(c,owner);rows.append(dict(city=c,owner=owner,name=name(raw,p),opening=claims.get(k,0),damaged=lost[k],admitted=incoming[k],repaired=amount,pending=queues[k]-amount,destination=destination))
    for n,amount in national.items():
        stocks[n,3902]+=amount
        if amount:
            p=f[15]+4*(n*4096+3902);changed[0x20b1170+4*(n*4096+3902)]=(p,p+4)
    stocks[13,3902]=0
    if fixed:
        p=f[15]+4*(13*4096+3902);changed[0x20b1170+4*(13*4096+3902)]=(p,p+4)
    assert sum(x['pending'] for x in rows)==pending and sum(returns.values())==fixed
    changes=[];rebuilt=bytearray(raw)
    for rva,(p,q) in changed.items():
        if rva<0x3000000:
            # Bank frame has a four-byte record-count header; use the bank view
            # to locate the selected word instead of assuming its byte offset.
            index=(rva-0x20b1170)//4;n,item=divmod(index,4096)
            old=struct.pack('<i',int(bank((raw,f),15)[n,item]));new=struct.pack('<i',int(stocks[n,item]))
            bank((rebuilt,f),15)[n,item]=stocks[n,item]
        else:
            old=raw[p:q];new=bytes(data[p:q]);rebuilt[p:q]=new
        changes.append((rva,old,new))
    assert rebuilt==data
    return bytes(data),ledger,changes,dict(source_sha=hash_file(end),previous_sha=hash_file(source),repaired=fixed,pending=pending,national_repaired=national,depots=rows,scope='Native common workshop apportioned by original source: unassigned to original Allied depot or Allied common if lost; Soviet/Western to own central vehicle pool')
