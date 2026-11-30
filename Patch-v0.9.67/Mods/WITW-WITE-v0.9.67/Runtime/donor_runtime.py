"""D-only guarded vehicle rules usable from a normally started donor scenario."""
import ctypes as C
from ctypes import wintypes as W
from contextlib import ExitStack
import struct
import sys
import time

from damage_by_nation import kernel_api, module, read
from axis_guards import SideGuards
from native_workshop_trial import repair_rule, START
from depot_intake import rules as depot_rules
from freight_accounts import game_rules
from native_trials import SAVES, loadstate, hash_file
from campaign_trucks import dump, OUT, week

def rules(base):
    original,chosen=repair_rule(base,True)
    result=[(base+START,original,chosen)]
    unit=base+0x486fdb0
    result.append((base+0x2a4510,b'\x0f\xbf\x86'+struct.pack('<I',unit+606),
                   b'\x0f\xbf\x86'+struct.pack('<I',unit+738)))
    native=bytes.fromhex('0f1f4000 0fbf4602 8bcf 0fbf16 50 e821f81300 83c404 83eb01 75e9')
    donor=bytes.fromhex('90 0fbf86')+struct.pack('<i',738-604)+native[8:-1]+bytes([0xe6])
    result.append((base+0x1976bc,native,donor))
    result.extend(depot_rules(base))
    result.extend(game_rules(base))
    result.append((base+0x185a53,bytes.fromhex('8b4614 0306 83f801 7c10'),bytes.fromhex('8b4614 0b06 0b4628 7410')))
    result.extend([
        (base+0x189828,bytes.fromhex('8b878c000000 2bc1 c7878c00000000000000 018788000000 03d9'),
         bytes.fromhex('31c0 87878c000000 2bc1 018788000000 018fc0000000 03d9 9090')),
        (base+0x18975b,bytes.fromhex('b90f000000'),bytes.fromhex('b913000000'))])
    return result
