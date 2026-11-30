"""Reject a mismatched live checkpoint before attaching external truck books.

Read only. Compare financial banks and vehicle/country fields with the actual
loaded save. UI state and native recalculated display fields are excluded.
"""
import struct,sys
from pathlib import Path
from native_trials import loadstate,bank,hash_file
from damage_by_nation import read,kernel_api,module

def verify(k,h,base,path):
    raw,f=loadstate(path);fail=[];checked=0
    for frame,rva in ((15,0x20b1170),(17,0x1fe8e50)):
        expected=bank((raw,f),frame).tobytes()
        actual=read(k,h,base+rva,len(expected));checked+=len(expected)//4
        if actual!=expected:
            differences=[i//4 for i in range(0,len(expected),4) if actual[i:i+4]!=expected[i:i+4]]
            fail.append(dict(frame=frame,bank_indices=differences[:20],count=len(differences)))
    for frame,rva,count,stride,header,fields in (
        (9,0x456a19c,8192,384,4,((40,2),(304,8))),
        (10,0x486fdb0,16384,744,0,((464,4),(552,4),(604,4),(738,5)))):
        actual=read(k,h,base+rva,count*stride)
        for n in range(count):
            for off,size in fields:
                p=n*stride+off;q=f[frame]+header+p;checked+=1
                if actual[p:p+size]!=raw[q:q+size]:
                    fail.append(dict(frame=frame,record=n,offset=off,expected=raw[q:q+size].hex(),actual=actual[p:p+size].hex()))
    assert not fail,dict(reason='Live save differs; external books must not be attached',mismatches=fail[:30],count=len(fail))
    return dict(source_sha256=hash_file(path),matched_fields=checked)

if __name__=='__main__':
    k=kernel_api();pid=int(sys.argv[1]);m=module(k,pid);h=k.OpenProcess(0x410,False,pid);assert h
    try:print(verify(k,h,m['base'],Path(sys.argv[2])))
    finally:k.CloseHandle(h)
