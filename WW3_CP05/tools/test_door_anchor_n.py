from pathlib import Path
from py65.devices.mpu6502 import MPU
import json
root=Path(__file__).resolve().parents[1];repo=root.parent
clean=(repo/'WW3_CP01/private/original.nes').read_bytes()[16:];mod=(root/'private/progress-n.nes').read_bytes()[16:]
prev=(0x01,0x19)
def step(prg,door,region=0x19):
 c=MPU(pc=0xF6C2);c.memory[0x8000:]=prg[5*32768:6*32768];c.x=door;c.a=0x5a;c.y=0x11;c.sp=0xf1;c.p=0x65;c.memory[0xb6]=region;c.memory[0xb7]=region;c.memory[0x7f13:0x7f15]=list(prev)
 for _ in range(5000):
  if c.pc==0xf6c9: return c
  c.step()
 raise AssertionError((door,c.pc))
n=safe=unsafe=returns=0
for d in range(256):
 a,b=step(clean,d),step(mod,d);r=a.x
 assert (a.a,a.x,a.y,a.sp,a.p&0xef)==(b.a,b.x,b.y,b.sp,b.p&0xef),(d,r,a.p,b.p)
 assert a.memory[0xb6]==b.memory[0xb6]==r
 if 1<=r<0x5c:
  assert b.memory[0x7f13:0x7f15]==[d,r];safe+=1
 else:
  assert b.memory[0x7f13:0x7f15]==list(prev);unsafe+=1
  if 0x5c<=r<0x62:
   for start,end in [(0xa8f5,0xa8fd),(0xa9b5,0xa9bd)]:
    b.memory[0x8000:]=clean[:32768]; b.memory[0xb6]=r;b.memory[0xb7]=prev[1];b.pc=start
    while b.pc!=end:b.step()
    assert b.memory[0xb6]==prev[1] and b.memory[0x7f13:0x7f15]==list(prev);returns+=1
 n+=1
stats={'door_lookup_inputs':n,'safe_doors':safe,'unsupported_or_invalid_doors':unsafe,'native_trial_return_swap_cases':returns,'register_flags_stack_match':True,'status':'PASS'};print(stats);(root/'evidence/anchor_n_native.json').write_text(json.dumps(stats,indent=2))


