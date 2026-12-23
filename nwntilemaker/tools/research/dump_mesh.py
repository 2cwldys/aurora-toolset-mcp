"""Print material values of each mesh in a binary stock .mdl."""
import struct,sys
b=open(sys.argv[1],'rb').read(); BASE=12
u32=lambda o:struct.unpack_from('<I',b,BASE+o)[0]
fl=lambda o,n:[round(x,3) for x in struct.unpack_from('<%df'%n,b,BASE+o)]
cs=lambda o,n:b[BASE+o:BASE+o+n].split(b'\0')[0].decode('latin1')
def walk(o):
    if u32(o+108)&0x20:
        t=o+112
        print(cs(o+32,32),'bbox',fl(t+20,6),'dif',fl(t+60,3),'amb',fl(t+72,3),'spec',fl(t+84,3),'shin',fl(t+96,1),'shadow',u32(t+100),'render',u32(t+108),'tex',cs(t+120,64),'fade?',[u32(t+376+i*4) for i in range(2)], 'tail', [b[BASE+t+x] for x in range(620,640)])
    c,n=u32(o+72),u32(o+76)
    for i in range(n): walk(u32(c+i*4))
print('anim count',u32(0x70+0x18+0x10) if 0 else '')
walk(u32(72))
