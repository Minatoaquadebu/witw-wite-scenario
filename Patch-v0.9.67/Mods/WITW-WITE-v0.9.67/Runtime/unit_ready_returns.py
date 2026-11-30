"""Route traced unit excess returns to their registered original donor pool.

The original helper still performs its own addition, clamping and return-value
logic. Only the stock index changes for validated Allied unit return call sites.
"""
import ctypes as C
import struct
from ctypes import wintypes as W
from axis_guards import jump
from damage_by_nation import read

RVA=0x3267f6
CALLS={0x193cb6:('edi_index',0),0x197794:('esi_pointer',604),0x2be731:('esi_pointer',632)}

def build(guards,reserve=None,service=None):
    k,h,base=guards.api,guards.handle,guards.base
    stock=base+0x20b1170
    old=bytes.fromhex('8d0c06 8b048d')+struct.pack('<I',stock)
    assert read(k,h,base+RVA,len(old))==old
    cave=k.VirtualAllocEx(h,None,4096,0x3000,0x04);assert cave and cave<0x80000000
    guards.blocks.append(cave)
    data=k.VirtualAllocEx(h,None,4096,0x3000,0x04);assert data and data<0x80000000
    guards.blocks.append(data)
    b=bytearray(old[:3]+bytes.fromhex('9c60'))
    labels={};fix=[]
    def label(n):labels[n]=len(b)
    def branch(op,n):
        b.extend(bytes.fromhex(op));fix.append((len(b),n));b.extend(bytes(4))
    if reserve is not None:
        core,state=reserve
        # A validated active reserve job supplies its own owner index. Keep
        # the original three unit-return branches as the fallback.
        b.extend(bytes.fromhex('8b442428 2d')+struct.pack('<I',base+5))
        b.extend(bytes.fromhex('ff742414 50 6a04 68')+struct.pack('<I',state)+b'\x68'+struct.pack('<I',base))
        at=cave+len(b);b.extend(b'\xe8'+struct.pack('<i',core-at-5))
        b.extend(bytes.fromhex('83c414 85c0'));branch('0f84','reserve_fallback')
        b.extend(bytes.fromhex('89442418'));branch('e9','restore')
        label('reserve_fallback')
    if service is not None:
        core,state=service
        # Pass the saved register frame, including native saved ESI.
        # Return attribution changes pool balances; preserve the native EDX
        # quantity because callers reuse it when converting cars to freight.
        b.extend(bytes.fromhex('8b442428 2d')+struct.pack('<I',base+5))
        b.extend(bytes.fromhex('89e2 52 50 68')+struct.pack('<I',state)+b'\x68'+struct.pack('<I',base))
        at=cave+len(b);b.extend(b'\xe8'+struct.pack('<i',core-at-5))
        b.extend(bytes.fromhex('83c410 85c0'));branch('0f84','service_fallback')
        b.extend(bytes.fromhex('89442418'));branch('e9','restore')
        label('service_fallback')
    # Native ESI is 0x1000 for Axis, 0xc000 for Allied; saved ESI +4.
    b.extend(bytes.fromhex('817c240400c00000'));branch('0f85','restore')
    # Original return address after the native push esi, pushfd and pushad.
    b.extend(bytes.fromhex('8b442428'))
    for call in CALLS:
        b.extend(b'\x3d'+struct.pack('<I',base+call+5));branch('0f84',str(call))
    branch('e9','restore')
    for call,(kind,offset) in CALLS.items():
        label(str(call))
        if kind=='edi_index':
            b.extend(bytes.fromhex('8b0424 3d00400000'));branch('0f83','restore')
            b.extend(bytes.fromhex('69c0e8020000 05')+struct.pack('<I',base+0x486fdb0))
        else:
            # Native ESI was overwritten by the helper; its original value is
            # the native saved word at esp+36, above flags/register frame.
            b.extend(bytes.fromhex('8b442424 2d')+struct.pack('<I',offset))
        branch('e9','unit')
    label('unit')
    b.extend(b'\x3d'+struct.pack('<I',base+0x486fdb0));branch('0f82','restore')
    b.extend(b'\x3d'+struct.pack('<I',base+0x486fdb0+744*16384));branch('0f83','restore')
    b.extend(bytes.fromhex('6683b85c02000002'));branch('0f85','restore')
    b.extend(bytes.fromhex('0fbf88e2020000 83f912'));branch('0f84','soviet')
    b.extend(bytes.fromhex('83f915'));branch('0f85','restore')
    # Record actual signed delta in independent diagnostics, never city fields.
    b.extend(bytes.fromhex('8b542414 0115')+struct.pack('<I',data+4));branch('e9','select')
    label('soviet');b.extend(bytes.fromhex('8b542414 0115')+struct.pack('<I',data))
    label('select');b.extend(bytes.fromhex('83e906 c1e10c 81c1')+struct.pack('<I',3902)+bytes.fromhex('894c2418'))
    label('restore');b.extend(bytes.fromhex('619d'))
    b.extend(old[3:]);b.extend(jump(cave+len(b),base+RVA+len(old)))
    for off,n in fix:struct.pack_into('<i',b,off,labels[n]-(off+4))
    n=C.c_size_t();buf=C.create_string_buffer(bytes(b))
    assert k.WriteProcessMemory(h,cave,buf,len(b),C.byref(n)) and n.value==len(b)
    assert read(k,h,cave,len(b))==b
    p=W.DWORD();assert k.VirtualProtectEx(h,cave,4096,0x20,C.byref(p))
    assert k.FlushInstructionCache(h,cave,len(b))
    rule=(base+RVA,old,jump(base+RVA,cave).ljust(len(old),b'\x90'))
    guards.hooks.append(rule)
    return rule,data,bytes(b),cave
