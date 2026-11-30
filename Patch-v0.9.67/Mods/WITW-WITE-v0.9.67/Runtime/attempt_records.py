"""Unique controller-attempt records; native saves and old evidence stay intact."""
from datetime import datetime,timezone
import json,os,tempfile,time
from pathlib import Path

class StartupConflict(RuntimeError):pass
class IdleStop(RuntimeError):pass

def write_json(path,record):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temporary=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',newline='\n',dir=path.parent,prefix='.attempt-',suffix='.tmp',delete=False) as file:
            temporary=Path(file.name);json.dump(record,file,indent=2);file.write('\n');file.flush();os.fsync(file.fileno())
        for retry in range(20):
            try:temporary.replace(path);temporary=None;break
            except PermissionError:
                if retry==19:raise
                time.sleep(.025)
    finally:
        if temporary is not None:temporary.unlink(missing_ok=True)

class Attempt:
    def __init__(self,root,case,suffix,turn,pid,source,source_sha):
        assert case=='43F' and suffix in ('',' AS') and 2<=turn<=105 and pid>0
        assert len(source_sha)==64 and all(x in '0123456789abcdef' for x in source_sha)
        root=Path(root).resolve();parent=root/'attempts';parent.mkdir(parents=True,exist_ok=True)
        self.directory=Path(tempfile.mkdtemp(prefix=f'{case}{suffix}-{turn:03d}-pid{pid}-',dir=parent))
        self.pointer=root/f'{case}{suffix}-{turn:03d}-latest-attempt.json'
        self.record=dict(schema=1,case=case,suffix=suffix,turn=turn,pid=pid,source=str(source),source_sha256=source_sha,
            directory=str(self.directory),created_utc=datetime.now(timezone.utc).isoformat(),status='prepared')
        self.update('prepared')
    def update(self,status,**details):
        assert status in ('prepared','active','completed','stopped','failed')
        self.record.update(status=status,**details)
        write_json(self.directory/'attempt.json',self.record)
        write_json(self.pointer,self.record)

def latest_directory(root,case,suffix,turn):
    root=Path(root).resolve();pointer=root/f'{case}{suffix}-{turn:03d}-latest-attempt.json'
    if not pointer.exists():return root # Legacy completed evidence remains readable.
    record=json.loads(pointer.read_bytes());directory=Path(record['directory']).resolve()
    if not directory.is_relative_to(root/'attempts') or not directory.is_dir():
        raise ValueError('Invalid latest-attempt record')
    return directory

def opening_ready(source,baseline,loaded_path):
    """An existing opening needs an actual load; a new SCN needs a new save."""
    from save_ready import fingerprint
    source=Path(source).resolve()
    try:current=fingerprint(source)
    except FileNotFoundError:return False
    return Path(loaded_path).resolve()==source or baseline is None or current!=baseline
