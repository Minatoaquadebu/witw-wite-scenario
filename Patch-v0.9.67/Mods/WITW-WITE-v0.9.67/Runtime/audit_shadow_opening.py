"""Audit native AP saves against independent, SHA-paired city accounts."""
from native_trials import *
from campaign_trucks import OUT,dump,week,field
from shadow_city_accounts import load_ledger
import json,sys

def audit(suffix,turn,case='43F',evidence=None):
    if evidence is None:
        from attempt_records import latest_directory
        evidence=latest_directory(OUT,case,suffix,turn)
    from campaign_config import campaign_title
    folder=SAVES/campaign_title(case,suffix)
    runtime=json.loads((evidence/f'{case}{suffix}-{turn:03d}-runtime.json').read_bytes())
    end=Path(runtime['save'])
    assert Path(runtime.get('visible_save',end))==folder/f'Save turn {week(turn)} So.sav'
    source=Path(runtime['source'])
    visible=Path(runtime.get('visible_source',source))
    from pair_captured_checkpoint import archive_path
    assert visible.parent==folder and (source==visible or source==archive_path(visible,runtime['source_sha']))
    a,j=loadstate(source);b,f=loadstate(end)
    prior=source.with_suffix('.city-trucks.json')
    old=bytes(8192*384) if turn==2 and not prior.exists() else load_ledger(prior,source)
    ledger=load_ledger(end.with_suffix('.city-trucks.json'),end)
    assert runtime['source_sha']==hash_file(source) and runtime['sha256']==hash_file(end)
    accounts={}
    for ix,(n,shop,off) in enumerate(((12,18,340),(15,21,344))):
        countries=[12] if n==12 else sorted(WEST)
        opening=int(bank((a,j),15)[n,3902]);closing=int(bank((b,f),15)[n,3902])
        produced=sum(int(bank((b,f),17)[c,1483])-int(bank((a,j),17)[c,1483]) for c in countries)
        returned=runtime['returned'][ix]
        repaired=int(bank((b,f),17)[shop,1479])-int(bank((a,j),17)[shop,1479])
        direct=int(bank((b,f),17)[n,3902])-int(bank((a,j),17)[n,3902])
        freight=sum(field(ledger,384*c+off)-field(old,384*c+off) for c in range(8192))
        reserve=runtime.get('reserve') or {};ri=reserve.get('issued',[0,0])[ix];rr=reserve.get('returned',[0,0])[ix]
        service=runtime.get('service') or {};si=service.get('issued',[0,0])[ix];sr=service.get('returned',[0,0])[ix]
        accounts[n]=dict(opening=opening,closing=closing,produced=produced,returned=returned,repaired=repaired,direct=direct,freight=freight,reserve_issue=ri,reserve_return=rr,service_issue=si,service_return=sr,residual=closing-opening-produced-returned-repaired+direct+freight+ri-rr+si-sr)
    bases=[];bad=[];markers=[];native_fields={};axis_ledger=[]
    for uid in range(16384):
        p=j[10]+744*uid;q=f[10]+744*uid
        if word(a,p+604)!=2 or word(a,p+606) not in WEST|{12}:continue
        if a[p+738:p+743]!=b[q+738:q+743]:markers.append(uid)
        if word(a,p+598)!=5 or word(a,p+606) not in WEST:continue
        hq=word(b,q+600);h=f[10]+744*hq
        row=dict(unit=uid,nation=word(b,q+606),nation_before=word(a,p+606),hq=hq,hq_nation=word(b,h+606),hq_side=word(b,h+604),held=field(b,q+464),marker=word(b,q+738))
        bases.append(row)
        if row['nation']!=row['nation_before'] or row['hq_nation'] not in WEST or row['hq_side']!=2:bad.append(row)
    for cid in range(8192):
        p=j[9]+4+384*cid;q=f[9]+4+384*cid
        if word(a,p+40)==word(b,q+40)==1 and ledger[384*cid+324:384*cid+364]!=old[384*cid+324:384*cid+364]:axis_ledger.append(cid)
    for off in (324,328,340,344,356,360):
        native_fields[off]=dict(nonzero=sum(field(b,f[9]+4+384*c+off)!=0 for c in range(8192)),changed=sum(field(b,f[9]+4+384*c+off)!=field(a,j[9]+4+384*c+off) for c in range(8192)))
    reserve=runtime.get('reserve') or {}
    service=runtime.get('service') or {};bad_service=[]
    for row in service.get('rows',[]):
        c=row['city'];v=row['values'];p=f[9]+4+c*384
        if (any(v[:4]) and word(b,p+40)!=2) or sum(v[:2])>field(b,p+304) or sum(v[2:4])>field(b,p+308):
            bad_service.append(dict(city=c,owned=v,native=[field(b,p+304),field(b,p+308)],side=word(b,p+40)))
    priority=runtime.get('priority') or {}
    runtime_ok=reserve.get('active',0)==0 and reserve.get('errors',0)==0 and service.get('errors',0)==0 and priority.get('active',0)==priority.get('errors',0)==0 and not bad_service and runtime['original_restored']
    report=dict(source_sha=hash_file(source),output_sha=hash_file(end),accounts=accounts,bases_checked=len(bases),bad_bases=bad,marker_changes=markers,axis_shadow_entries=axis_ledger,native_fields=native_fields,runtime_consistent=runtime_ok,reserve_errors=reserve.get('errors',0),service_errors=service.get('errors',0),bad_service_rows=bad_service,scope='Native field changes are observed, not asserted unchanged: game owns them; external ledger operand tests prove patch exclusion.')
    dump(evidence/f'{case}{suffix}-{turn:03d}-audit.json',report)
    print(json.dumps(report,indent=2))
    assert runtime_ok and all(r['residual']==0 for r in accounts.values()) and not bad and not markers and not axis_ledger
    return report

if __name__=='__main__':audit(' AS' if sys.argv[1]=='AS' else '',int(sys.argv[2]))
