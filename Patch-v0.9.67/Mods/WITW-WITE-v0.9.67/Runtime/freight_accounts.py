import hashlib, struct
from pathlib import Path
HERE=Path(__file__).resolve().parent

def game_rules(image_base):
    # Both local objects contain only the named 43F game calculations. Pin the original
    # and replacement arithmetic, then rebase only their known game-table operands.
    from inspect_vehicle_logic import base,code,start
    sections=(
        ('freight',0x186805,0x1868ac,'46a617e9c1b2f6fd2e5ef70a9c305c77d6f3d7c763b8e449dfb1ac850572a6b9',
         'f80df6729e8464e1cd84ff55071c771e2ec9294857316bfc6572587439776a5d'),
        ('direct',0x18f922,0x18f983,'7f3a2df7fbac362b9205110de847b67c19b0f91c1d612965e60f6cf93da33ebd',
         '2880906837a0d88abf01c762c1547c4e737efb1aafd1daeaa74f97cb96b3e734'))
    addresses=(0x537a2cc,0x537a2d0,0x537a300,0x537a2f0,0x567ff7c,0x567ff80,
        0x567ffd8,0x5680096,0x568000c,0x4ae8ce0,0x4ae8cf4,0x2ef4e68,0x2e2cb48)
    def rebase(body):
        result=bytearray(body)
        for addr in addresses:
            original=struct.pack('<I',addr)
            offset=body.find(original)
            while offset>=0:
                struct.pack_into('<I',result,offset,addr+image_base-base)
                offset=body.find(original,offset+4)
        return bytes(result)
    rules=[]
    for name,first,last,original_hash,new_hash in sections:
        original=code[first-start:last-start]
        obj=(HERE/f'{name}_43f.obj').read_bytes()
        assert obj[:2]==b'\x4c\x01' and obj[20:28]==b'.text$mn'
        size,pos=struct.unpack_from('<II',obj,36)
        arithmetic=obj[pos:pos+size]
        assert hashlib.sha256(original).hexdigest()==original_hash
        assert hashlib.sha256(arithmetic).hexdigest()==new_hash and size<=last-first
        rules.append((image_base+first,rebase(original),rebase(arithmetic).ljust(last-first,b'\x90')))
    return rules
