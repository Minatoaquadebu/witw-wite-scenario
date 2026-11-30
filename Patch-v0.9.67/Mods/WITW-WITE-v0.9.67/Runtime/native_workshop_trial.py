import struct
START=0x2b6c0f
END=0x2b6c89
FIRST,LAST=8,29

def repair_rule(image_base, dispatch=False):
    # Fixed game-rule fragment, with the original two table references relocated.
    template = bytes.fromhex(
        '7578 8d04957051ec02 c745fc01000000 8945f8 8d1cb500000000 0f1f8000000000 '
        '8b8b7051ec02 b81f85eb51 0faf4df4 ff75fc f7e9 b901000000 c1fa05 8bf2 c1ee1f '
        '03f2 8bd6 f7da e8b4f80600 8b4df8 8d9b00400000 8b45fc 83c404 01b3508edf02 '
        '40 03fe 8945fc 0131 81c100400000 894df8 83f806 7ea9 eb3b')
    original = bytearray(template)
    displacement = image_base - 0xe10000
    for rva in (0x2b6c14,0x2b6c32,0x2b6c6d):
        offset = rva-START
        value = struct.unpack_from('<I',template,offset)[0]
        assert value in (0x2ec5170,0x2df8e50)
        struct.pack_into('<I',original,offset,value+displacement)
    chosen = bytearray(original)
    # Allied turns use the intact native per-country loop. Only the branch,
    # first/last country constants and their matching table offsets change.
    chosen[0] = 0x74
    first,last=(18,21) if dispatch else (FIRST,LAST)
    chosen[0x2b6c1b-START] = first
    chosen[0x2b6c84-START] = last
    for rva in (0x2b6c14,0x2b6c32,0x2b6c6d):
        offset = rva-START
        value = struct.unpack_from('<I',original,offset)[0]
        adjustment=(first-1)*0x4000
        if dispatch and rva==0x2b6c14:
            # Return repairs from London bays 18 and 21 straight to their source
            # accounts (Soviet 12 and British 15 in the same reserved model slot).
            from london_dispatch import OWNER_SLOT
            adjustment+=(OWNER_SLOT-1483)*4-6*0x4000
        struct.pack_into('<I',chosen,offset,value+adjustment)
    assert len(original)==END-START
    return bytes(original),bytes(chosen)
