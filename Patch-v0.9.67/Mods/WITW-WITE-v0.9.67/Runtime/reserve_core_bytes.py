"""Load the locally compiled, relocation-free x86 accounting function."""
import struct,json,hashlib
from pathlib import Path

def core():
    directory=Path(__file__).parent
    manifest=json.loads((directory/'reserve_fleet_core.build.json').read_bytes())
    for name,digest in manifest['hashes'].items():
        assert hashlib.sha256((directory/name).read_bytes()).hexdigest()==digest,name
    b=(directory/'reserve_fleet_core.obj').read_bytes();found=[]
    assert struct.unpack_from('<H',b)[0]==0x14c
    for i in range(struct.unpack_from('<H',b,2)[0]):
        p=20+40*i
        if b[p:p+8]==b'.text$mn':
            size,pos=struct.unpack_from('<II',b,p+16)
            assert struct.unpack_from('<H',b,p+32)[0]==0
            found.append(b[pos:pos+size])
    assert len(found)==1
    return found[0]
