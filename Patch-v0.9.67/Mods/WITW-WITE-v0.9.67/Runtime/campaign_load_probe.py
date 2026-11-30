"""Trace full campaign initialization after actual load, excluding previews."""
import struct,sys
import load_completion_probe as common
from base_national_hq import Asm
SITE=0x395576
OLD=bytes.fromhex('8d4dcc c745fcffffffff')
SIZE=common.SIZE

def emit(cave,state,target):
    a=Asm(cave);a.emit('9c60 8b1d'+struct.pack('<I',state).hex())
    a.emit('83fb10');a.branch('0f83','done')
    a.emit('69fb10020000 81c7'+struct.pack('<I',state+4).hex())
    a.emit('0fb6c0 8907 8db580f0ffff 31c9')
    a.label('scan');a.emit('81f9ff000000');a.branch('0f83','copied')
    a.emit('0fb7044e 6689444f10 6685c0');a.branch('0f84','copied')
    a.emit('41');a.branch('e9','scan')
    a.label('copied');a.emit('894f04 894f08 6631c0 6689444f10 ff05'+struct.pack('<I',state).hex())
    a.label('done');a.emit('619d');a.emit(OLD);a.to('e9',target);return a.done()

def main(pid,op,path):
    # Reuse the strict D-only installer while retaining its full-length check.
    common.SITE=SITE;common.OLD=OLD;common.emit=emit
    original=common.jump
    common.jump=lambda a,b:original(a,b)+b'\x90'*(len(OLD)-5)
    return common.main(pid,op,path)

if __name__=='__main__':main(int(sys.argv[1]),sys.argv[2],sys.argv[3])
