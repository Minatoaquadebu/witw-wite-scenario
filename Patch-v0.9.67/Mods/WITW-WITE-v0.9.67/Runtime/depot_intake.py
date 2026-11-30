import struct
from london_dispatch import LIMIT
FIRST_BIN=324

def rules(base):
    unit=base+0x486fdb0
    city=base+0x456a19c
    detail=base+0x3cd8ce0
    throughput=base+0x21571b4
    h=bytes.fromhex
    u=lambda n: struct.pack('<I',n)
    shared=city+308;first=city+FIRST_BIN
    # Both excess-return branches keep their original per-unit depot receipt
    # and temporary throughput update. Attribute the incoming quantity to its donor.
    old=h('8d047fc1e0070190')+u(shared)+h('6bc1370345c8291485')+u(detail)+h('8d047fc1e0050190')+u(throughput)+h('eb72')
    new=h('0fb680')+u(unit+LIMIT)+h('53 8d1c7f c1e307 019483')+u(first)+h('5b 6bc137 0345c8 291485')+u(detail)+h('8bca eb66')
    assert len(old)==len(new)==39
    # The common throughput increment is at 186726, after both receipt branches.
    new=new[:-1]+bytes([0x186726-0x1866c0])
    old2=h('8d047fc1e0070188')+u(shared)+h('6b45ec370345c8290c85')+u(detail)
    new2=h('8bd1 8b4dec e9')+struct.pack('<i',0x186699-(0x18670c+10))
    oldpick=h('8d0476c1e0078945c48b80')+u(shared)+h('8945c03bc1724f')
    newpick=h('e9')+struct.pack('<i',0x1950c1-(0x19505c+5))
    prior=h('8b4df433d2e8e51619008b55d83bc20f8c4502000085f67546528bd733c9e82c62ffff83c4048bf08bd68bcfe83e09ffff8bd0')
    # Existing depot order size is clamped against this depot's receiving country's stock.
    data=h('0fb680')+u(unit+LIMIT+1)+h('69d680010000 8d0482 8945c4 8b80')+u(first)+h('8945c0 85c0 0f8e')
    data+=struct.pack('<i',0x195333-(0x1950c1+len(data)+4))
    data+=h('3bc1 0f42c8 894dd8 e9')
    data+=struct.pack('<i',0x195072-(0x1950c1+len(data)+4))
    assert len(data)<=len(prior)
    return [(base+s,o,n.ljust(len(o),b'\x90')) for s,o,n in [
        (0x186699,old,new),(0x1866f9,h('8bc8'),h('91 90')),(0x18670c,old2,new2),
        (0x19505c,oldpick,newpick),(0x1950c1,prior,data),
        (0x195090,h('8981')+u(shared),h('8981')+u(first))]]
