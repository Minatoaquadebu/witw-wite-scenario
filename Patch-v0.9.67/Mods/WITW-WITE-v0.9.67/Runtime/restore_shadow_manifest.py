"""Restore pinned D-game rule entries after an externally terminated controller.

Call only while the game is idle at a reviewed phase screen. Cave allocations
are retained because the killed owner cannot certify their lifetime safely.
"""
import ctypes as C,json,sys
from ctypes import wintypes as W
from pathlib import Path
from damage_by_nation import kernel_api,module,read
from axis_guards import GAME,GAME_SHA
from native_trials import hash_file

def restore(pid,path):
    k=kernel_api();m=module(k,pid);r=json.loads(Path(path).read_bytes())
    assert Path(m['path']).resolve()==GAME.resolve() and hash_file(GAME)==GAME_SHA and m['base']==r['module']['base']
    h=k.OpenProcess(0x438,False,pid);assert h
    try:
        for x in r['rules']:
            a=x['address'];old=bytes.fromhex(x['old']);new=bytes.fromhex(x['new'])
            assert read(k,h,a,len(old)) in (old,new),hex(a)
        for x in reversed(r['rules']):
            a=x['address'];old=bytes.fromhex(x['old']);new=bytes.fromhex(x['new'])
            if read(k,h,a,len(old))==old:continue
            prior=W.DWORD();assert k.VirtualProtectEx(h,a,len(old),0x40,C.byref(prior))
            try:
                n=C.c_size_t();buf=C.create_string_buffer(old);assert k.WriteProcessMemory(h,a,buf,len(old),C.byref(n)) and n.value==len(old)
                assert k.FlushInstructionCache(h,a,len(old))
            finally:
                out=W.DWORD();assert k.VirtualProtectEx(h,a,len(old),prior.value,C.byref(out))
        assert all(read(k,h,x['address'],len(bytes.fromhex(x['old'])))==bytes.fromhex(x['old']) for x in r['rules'])
    finally:k.CloseHandle(h)
    from scenario_scope import command,path_for,write
    command(pid,'restore')
    scope=json.loads(path_for(pid).read_bytes())
    h=k.OpenProcess(0x438,False,pid)
    try:write(k,h,scope['state']+20,bytes(4))
    finally:k.CloseHandle(h)
    print('Restored and reread',len(r['rules']),'entries; process allocations retained until game restart.')

if __name__=='__main__':restore(int(sys.argv[1]),sys.argv[2])
