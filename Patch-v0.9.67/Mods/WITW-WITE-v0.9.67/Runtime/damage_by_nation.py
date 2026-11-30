from pathlib import Path
import json,hashlib,argparse,sys
from ctypes import wintypes as W
import ctypes as C

from western_player_patch import kernel_api,module,read,write_one
ROOT=Path(__file__).resolve().parent
GAME_SHA='b1a81ff9e195c15518d867dcec48c8c07b319af294966640b174b9569e00ba61'
FUNCTION_RVA=0x2d6ef0
PATCH_RVA=0x2d6f01
PATCH_OFFSET=PATCH_RVA-FUNCTION_RVA
LOSS_SELECTOR=bytes.fromhex("558bec53568bf28bd9b90100000083fe0275058d560aeb0d8b550883fe0175053bd60f4cd1")
assert LOSS_SELECTOR[PATCH_OFFSET:PATCH_OFFSET+2]==bytes.fromhex("7505")
def main(pid,action):
    raise RuntimeError('Use the scenario-scoped campaign controller; unconditional damage patches are disabled.')

if __name__=='__main__':
    raise SystemExit('Use Start.cmd. Standalone unconditional damage patching has been removed.')
