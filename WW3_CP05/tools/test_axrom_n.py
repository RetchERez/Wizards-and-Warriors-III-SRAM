"""Native save/load integration test independent of emulator and game ROM."""
from pathlib import Path
import sys,random,json
from py65.devices.mpu6502 import MPU
from build_axrom_save_n import routines,BASE,FIELDS,SCHEMA,SIZE,gate_code,validator_code,GATE,VALIDATOR
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'WW3_CP00'/'tools'))
import save_journal as host
class Memory:
    def __init__(self,prior,payload):
        self.b=bytearray(65536);self.b[0x6000:0x8000]=prior;self.writes=[];self.bank=0; self.bank2=bytearray(65536);self.b[8]=0x10;self.bank2[GATE:GATE+len(gate_code())]=gate_code();self.bank2[VALIDATOR:VALIDATOR+len(validator_code())]=validator_code();self.b[GATE:GATE+len(gate_code())]=gate_code()
        k=1
        for addr,n in FIELDS:self.b[addr:addr+n]=payload[k:k+n];k+=n
    def __getitem__(self,k):return self.bank2[k] if self.bank==2 and isinstance(k,int) and k>=0x8000 else self.b[k]
    def __setitem__(self,k,v):
        if 0x6000<=k<0x7800:self.writes.append((k-0x6000,v))
        if 0xFFC4<=k<0xFFDC:self.bank=v&7;return
        self.b[k]=v
    def payload(self):return bytes([SCHEMA])+b''.join(bytes(self.b[a:a+n]) for a,n in FIELDS)
code,la=routines()
def run(prior,payload,entry):
    m=Memory(prior,payload);m.b[BASE:BASE+len(code)]=code;m.b[0x16:0x1a]=b'\x12\x34\x56\x78';cpu=MPU(memory=m,pc=la[entry]);cpu.sp=0xff;cpu.stPushWord(0x5000-1)
    for i in range(250000):
        if cpu.pc==0x5000:break
        if cpu.pc==0xFFA5:
            # Host unit test double of the original door lookup. Real lookup tested in Mesen.
            assert cpu.a==5 and cpu.y==0x18
            cpu.x={1:0x19,0x73:0x2e,0x74:0x2e,0x77:0x31,0xde:0x5c}.get(cpu.x,0x71)
            cpu.pc=cpu.stPopWord()+1
        else:cpu.step()
    else:raise AssertionError(f'timeout {cpu.pc:04X}')
    assert m.b[0x16:0x1a]==b'\x12\x34\x56\x78' and cpu.sp==0xff and m.bank==0 and m.b[8]==0x10
    return bytes(m.b[0x6000:0x8000]),m.payload(),m.writes,m.b[0x7F10],cpu.processorCycles
rng=random.Random(0x5733)
def payload():
    p=bytearray(bytes([SCHEMA])+rng.randbytes(SIZE-1));p[0x7973-0x7920]=rng.randint(1,5);p[0x7974-0x7920]=rng.randint(1,128);p[0x79CA-0x7920:0x79CC-0x7920]=bytes(rng.choice([(1,0x19),(0x73,0x2e),(0x74,0x2e),(0x77,0x31)]));p[0x79CC-0x7920]=rng.randrange(4);p[0x79CD-0x7920]=rng.randrange(3);return bytes(p)
def make(a=None,b=None):
    t=bytearray(8192)
    for i,r in enumerate([a,b]):
        if r is not None:t[host.BASES[i]:host.BASES[i]+len(r)]=r
    return bytes(t)
def main():
    count=cuts=0;maxsave=maxload=0;prior=bytes(8192)
    for i in range(12):
        data=payload();current=host.newest(prior);out,_,writes,flag,cyc=run(prior,data,'save');assert flag==1,(i,flag);rec=host.newest(out);assert rec.payload==data and rec.sequence==i and rec.slot==i%2;assert writes[-1]==(host.BASES[rec.slot],0xA5);maxsave=max(maxsave,cyc)
        for j in range(len(writes)):
            assert host.newest(host.apply(prior,writes,j))==current;cuts+=1
        _,loaded,wr,flag,cyc=run(out,payload(),'load');assert loaded==data and not wr and flag==2;maxload=max(maxload,cyc);count+=2;prior=out
    # sequence wrap, older slot, corruption, future versions, schema conflict.
    a=payload();b=payload();z=payload()
    for sa,sb,winner in [(0,0xffffffff,a),(0xffffffff,0,b),(4,5,b),(5,4,a),(0x80000001,0,a if False else b)]:
        p=make(host.encode(sa,a),host.encode(sb,b));_,loaded,wr,flag,_=run(p,z,'load');assert loaded==winner and not wr and flag==2;(count:=count+1)
    for p in [make(host.encode(5,a),host.encode(5,b)),make(host.encode(0,a),host.encode(0x80000000,b)),make(host.encode(0,a),host.encode(1,b,version=2)),make(host.encode(0,a),host.encode(1,b'X'+b[1:])),make(host.encode(0,a),host.encode(1,b'',kind=2))]:
        out,loaded,wr,flag,_=run(p,z,'save');assert flag==0xff and not wr and loaded==z;_,loaded,wr,flag,_=run(p,z,'load');assert loaded==z and not wr and flag==0;count+=2
    p=bytearray(make(host.encode(3,a),host.encode(4,b)));p[0xC00+40]^=0x80
    _,loaded,wr,flag,_=run(p,z,'load');assert loaded==a and flag==2 and not wr;count+=1
    _,loaded,wr,flag,_=run(bytes(8192),z,'load');assert loaded==z and flag==0 and not wr;count+=1
    for door,region in [(1,0x31),(0xDE,0x5C),(0,0),(0xFF,0x71)]:
        bad=bytearray(a);bad[-8:-6]=bytes([door,region]);p=make(host.encode(7,bad));_,loaded,wr,flag,_=run(p,z,'load');assert loaded==z and not wr and flag==0;count+=1
    print(json.dumps({'status':'PASS','native_save_load_cases':count,'interrupted_commit_prefixes':cuts,'max_save_cycles':maxsave,'max_load_cycles':maxload,'payload_size':SIZE},indent=2))
if __name__=='__main__':main()




