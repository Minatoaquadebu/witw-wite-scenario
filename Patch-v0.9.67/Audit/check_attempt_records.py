"""Retry records and source readiness: no player save or legacy evidence changed."""
import json,sys,tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R=Path(__file__).resolve().parents[1]/'Mods/WITW-WITE-v0.9.67/Runtime'
sys.path.insert(0,str(R))
from attempt_records import Attempt,latest_directory,opening_ready
from save_ready import fingerprint

def tests():
    passed=[]
    with tempfile.TemporaryDirectory(prefix='wite-retry-') as directory:
        root=Path(directory);source=root/'a.sav';source.write_bytes(b'untouched opening')
        legacy=root/'43F-002-save-events';legacy.mkdir();(legacy/'00.bin').write_bytes(b'old capture')
        (root/'43F-002-pid1-installed-rules.json').write_bytes(b'old manifest')
        (root/'43F-002.stop').write_bytes(b'old stop')
        old={p:p.read_bytes() for p in root.rglob('*') if p.is_file()}
        assert latest_directory(root,'43F','',2)==root.resolve()
        attempts=[]
        for state in ('failed','stopped','completed'):
            attempt=Attempt(root,'43F','',2,1,source,'a'*64)
            attempt.update('active',installed_entries=44);attempt.update(state)
            attempts.append(attempt)
        assert len({a.directory for a in attempts})==3
        assert all(p.read_bytes()==data for p,data in old.items())
        assert [json.loads((a.directory/'attempt.json').read_bytes())['status'] for a in attempts]==['failed','stopped','completed']
        assert latest_directory(root,'43F','',2)==attempts[-1].directory
        passed.append('Same PID/turn retries isolate captures, manifests, stops and statuses; preserve all old bytes')
        def create(_):return Attempt(root,'43F','',3,1,source,'b'*64).directory
        with ThreadPoolExecutor(max_workers=8) as pool:dirs=list(pool.map(create,range(24)))
        assert len(set(dirs))==24 and all(p.is_dir() for p in dirs)
        assert latest_directory(root,'43F','',3) in dirs
        passed.append('24 simultaneous record allocations remain unique and latest pointer is complete JSON')
        other=Attempt(root,'43F',' AS',2,1,source,'c'*64)
        assert latest_directory(root,'43F','',2)==attempts[-1].directory
        assert latest_directory(root,'43F',' AS',2)==other.directory
        other.pointer.write_text(json.dumps(dict(directory=str(root.parent))))
        try:latest_directory(root,'43F',' AS',2)
        except ValueError:pass
        else:raise AssertionError('Pointer escaped evidence root')
        passed.append('Turn and symbol pointers are separate; traversal refused; legacy lookup retained')
        baseline=fingerprint(source)
        assert not opening_ready(source,baseline,root/'scenario.scn')
        assert opening_ready(source,baseline,source)
        source.write_bytes(b'new opening saved by game')
        assert opening_ready(source,baseline,root/'scenario.scn')
        assert opening_ready(source,None,root/'scenario.scn')
        assert not opening_ready(root/'missing.sav',None,source)
        passed.append('Old a.sav waits on new SCN; explicit load or new save accepted; missing save waits')
    return dict(accepted=True,cases=len(passed),checks=passed,scope='Record allocation and source readiness; not concurrent native controllers')

if __name__=='__main__':print(json.dumps(tests(),indent=2))
