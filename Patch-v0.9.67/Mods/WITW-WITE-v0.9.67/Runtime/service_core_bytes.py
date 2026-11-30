"""Extract a verified standalone x86 COFF function; reject relocations."""
import struct,json,hashlib
from pathlib import Path

def extract(data,symbol=b'_service_op'):
    assert struct.unpack_from('<H',data)[0]==0x14c
    count=struct.unpack_from('<H',data,2)[0]
    sympos,symcount=struct.unpack_from('<II',data,8)
    strings=sympos+symcount*18
    found=[];i=0
    while i<symcount:
        p=sympos+18*i
        name=data[p:p+8].rstrip(b'\0')
        if data[p:p+4]==bytes(4):
            start=strings+struct.unpack_from('<I',data,p+4)[0]
            name=data[start:data.index(b'\0',start)]
        if name==symbol:
            value,section=struct.unpack_from('<Ih',data,p+8)
            assert 1<=section<=count and value==0
            section=20+40*(section-1)
            assert data[section:section+8]==b'.text$mn'
            size,pos=struct.unpack_from('<II',data,section+16)
            assert struct.unpack_from('<H',data,section+32)[0]==0
            found.append(data[pos:pos+size])
        i+=1+data[p+17]
    assert len(found)==1
    return found[0]

def core():
    folder=Path(__file__).parent
    m=json.loads((folder/'service_fleet_core.build.json').read_bytes())
    for file,sha in m['hashes'].items():
        assert hashlib.sha256((folder/file).read_bytes()).hexdigest()==sha,file
    return extract((folder/'service_fleet_core.obj').read_bytes())

if __name__=='__main__':
    folder=Path(__file__).parent
    files=['service_fleet_core.c','service_fleet_core.obj']
    body=extract((folder/files[1]).read_bytes())
    m=dict(hashes={f:hashlib.sha256((folder/f).read_bytes()).hexdigest() for f in files},bytes=len(body),symbol='_service_op',relocations=0)
    (folder/'service_fleet_core.build.json').write_text(json.dumps(m,indent=2)+'\n')
    print(m)
