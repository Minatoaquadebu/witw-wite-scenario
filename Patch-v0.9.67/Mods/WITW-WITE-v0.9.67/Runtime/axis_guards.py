"""Side guards for the pinned WiTE2 1.05.02 D-drive truck experiment."""
import ctypes as C
import hashlib
import struct
from ctypes import wintypes as W
from pathlib import Path

from damage_by_nation import GAME_SHA, module, read
from inspect_vehicle_logic import capstone

from game_target import GAME,validate


def jump(source, target):
    return b'\xe9'+struct.pack('<i', target-source-5)


def relocate(body, source, destination):
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    decoder.detail = True
    instructions = list(decoder.disasm(body, source))
    assert sum(i.size for i in instructions) == len(body)
    sizes = []
    for i in instructions:
        op = i.bytes[0]
        sizes.append(6 if 0x70 <= op <= 0x7f else 5 if op == 0xeb else i.size)
    positions = {}
    current = destination
    for i, size in zip(instructions, sizes):
        positions[i.address] = current
        current += size
    positions[source+len(body)] = current
    result = bytearray()
    for i, size in zip(instructions, sizes):
        encoded = bytes(i.bytes)
        relative = i.group(capstone.CS_GRP_JUMP) or i.group(capstone.CS_GRP_CALL)
        if relative and i.operands[0].type == capstone.x86.X86_OP_IMM:
            target = i.operands[0].imm
            if source <= target <= source+len(body):
                assert target in positions, ('branch into instruction', hex(target))
                target = positions[target]
            op = encoded[0]
            if 0x70 <= op <= 0x7f:
                encoded = bytes((0x0f, op+0x10))+struct.pack('<i', target-positions[i.address]-6)
            elif op == 0xeb:
                encoded = jump(positions[i.address], target)
            elif op in (0xe8, 0xe9) or encoded[:1] == b'\x0f' and 0x80 <= encoded[1] <= 0x8f:
                encoded = encoded[:-4]+struct.pack('<i', target-positions[i.address]-size)
            else:
                raise ValueError(('unsupported game branch', hex(i.address), encoded.hex()))
        assert len(encoded) == size
        result.extend(encoded)
    return bytes(result)


class SideGuards:
    def __init__(self, api, handle, pid, base):
        self.api, self.handle, self.base = api, handle, base
        info = module(api, pid)
        validate(info['path'])
        assert info['base'] == base and hashlib.sha256(GAME.read_bytes()).hexdigest() == GAME_SHA
        api.VirtualAllocEx.argtypes = [W.HANDLE,C.c_void_p,C.c_size_t,W.DWORD,W.DWORD]
        api.VirtualAllocEx.restype = C.c_void_p
        api.VirtualFreeEx.argtypes = [W.HANDLE,C.c_void_p,C.c_size_t,W.DWORD]
        api.VirtualFreeEx.restype = W.BOOL
        self.blocks = []
        self.hooks = []

    def close(self):
        for address,original,chosen in self.hooks:
            if read(self.api,self.handle,address,len(original))!=original:
                raise RuntimeError('A game entry is still active; retain its code allocation')
        for address in reversed(self.blocks):
            if not self.api.VirtualFreeEx(self.handle,address,0,0x8000):
                raise C.WinError(C.get_last_error())
        self.blocks.clear()

    def build(self, rules):
        # Every group covers whole original instructions. Registers below are
        # the original routine's recipient, before any replacement executes.
        indexed = bytes.fromhex('69c0e8020000')
        groups = [
            (0x186699,0x1866c0,bytes.fromhex('8b45ec')+indexed),
            (0x1866f9,0x186726,bytes.fromhex('8b45ec')+indexed),
            (0x186805,0x1868ac,bytes.fromhex('8bc2')+indexed),
            (0x18f922,0x18f983,bytes.fromhex('8bc3')),
            (0x19505c,0x1950f4,bytes.fromhex('8bc7')+indexed),
            (0x2a4510,0x2a4517,bytes.fromhex('8bc6')),
            (0x1976bc,0x1976d7,bytes.fromhex('8bc6')),
            (0x2b6c0f,0x2b6c89,bytes.fromhex('8bc3')),
            (0x18975b,0x189760,bytes.fromhex('8bc6')),
            (0x189828,0x189842,bytes.fromhex('8b45f0')),
        ]
        remaining = list(rules)
        guarded = []
        for first,last,selector in groups:
            start,end = self.base+first,self.base+last
            members = [r for r in remaining if start <= r[0] < end]
            if not members:
                continue
            original = read(self.api,self.handle,start,end-start)
            changed = bytearray(original)
            for address,old,new in members:
                offset = address-start
                assert len(old)==len(new) and address+len(old)<=end
                assert original[offset:offset+len(old)] == old
                changed[offset:offset+len(old)] = new
                remaining.remove((address,old,new))
            allocated = self.api.VirtualAllocEx(self.handle,None,4096,0x3000,0x04)
            if not allocated:
                raise C.WinError(C.get_last_error())
            assert allocated < 0x80000000
            self.blocks.append(allocated)
            side_address = 0 if first==0x1976bc else self.base+0x486fdb0+604
            # Save flags and EAX so both the original and Allied bodies see
            # exactly the state the unguarded game would have supplied.
            comparison = b'\x66\x83\xb8'+struct.pack('<I',side_address)+b'\x02'
            if first in (0x2b6c0f,0x18975b,0x189828):
                comparison = bytes.fromhex('83f802')
            prefix = b'\x9c\x50'+selector+comparison
            allied_start = allocated+len(prefix)+6+2
            allied = relocate(bytes(changed),start,allied_start)
            native_restore = allied_start+len(allied)+5
            native_start = native_restore+2
            native = relocate(original,start,native_start)
            payload = prefix+b'\x0f\x85'+struct.pack('<i',native_restore-(allocated+len(prefix)+6))+b'\x58\x9d'
            payload += allied+jump(allied_start+len(allied),end)
            payload += b'\x58\x9d'+native+jump(native_start+len(native),end)
            assert len(payload) < 4096
            count=C.c_size_t()
            buffer=C.create_string_buffer(payload)
            if not self.api.WriteProcessMemory(self.handle,allocated,buffer,len(payload),C.byref(count)) or count.value!=len(payload):
                raise C.WinError(C.get_last_error())
            assert read(self.api,self.handle,allocated,len(payload)) == payload
            old_protection=W.DWORD()
            if not self.api.VirtualProtectEx(self.handle,allocated,4096,0x20,C.byref(old_protection)):
                raise C.WinError(C.get_last_error())
            if not self.api.FlushInstructionCache(self.handle,allocated,len(payload)):
                raise C.WinError(C.get_last_error())
            # Preserve the untouched interior for any native outside entry.
            decoder=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
            covered=0
            for instruction in decoder.disasm(original,start):
                covered+=instruction.size
                if covered>=5:break
            guarded.append((start,original[:covered],jump(start,allocated).ljust(covered,b'\x90')))
        self.hooks=guarded
        return remaining+guarded
