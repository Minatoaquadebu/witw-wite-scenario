"""Verify every original-source repair claim across an actual complete week."""
import json,sys
from pathlib import Path
from native_trials import hash_file,loadstate,bank
from campaign_trucks import dump

def audit(runtime_path):
    runtime_path=Path(runtime_path);r=json.loads(runtime_path.read_bytes());source=Path(r['source']);native=Path(r['save'])
    turn=int(runtime_path.stem.rsplit('-',2)[1]);end=native.parent/f'Settled AP {turn:03d}.sav'
    branch=runtime_path.with_name(runtime_path.name.replace('-runtime.json','-settled.json'))
    if branch.exists():
        selected=json.loads(branch.read_bytes());end=Path(selected['save'])
        assert hash_file(end)==selected['sha256']
    assert r['original_restored'] and r['service']['errors']==r['reserve']['errors']==0
    priority=r.get('priority') or {};assert priority.get('errors',0)==priority.get('active',0)==0
    before=json.loads(source.with_suffix('.repair-claims.json').read_bytes());after=json.loads(end.with_suffix('.repair-claims.json').read_bytes())
    assert before['output_sha']==hash_file(source) and after['output_sha']==hash_file(end)
    key=lambda x:(x['city'],x.get('owner',0))
    old={key(x):x['pending'] for x in before['depots'] if x['pending']};new={key(x):x['opening'] for x in after['depots'] if x['opening']}
    assert old==new
    b,f=loadstate(native);e,g=loadstate(end)
    for n in (12,15):assert int(bank((e,g),15)[n,3902]-bank((b,f),15)[n,3902])==after['national_repaired'][str(n)]
    result=dict(accepted=True,source_sha=hash_file(source),native_sha=hash_file(native),settled_sha=hash_file(end),queues=len(old),carried_vehicles=sum(old.values()),repaired=after['repaired'],pending=after['pending'],national_repaired=after['national_repaired'],mixed_depot=[x for x in after['depots'] if x['city']==1759])
    output=runtime_path.with_name(runtime_path.name.replace('-runtime.json','-repair-continuity.json'));assert not output.exists();dump(output,result);print(json.dumps(result))

if __name__=='__main__':audit(sys.argv[1])
