"""Regression tests for native controller edge latch and safe-area guard."""
from py65.devices.mpu6502 import MPU
from build_axrom_save_n import routines,BASE
code,labels=routines()
def run(name,a=0,x=0,values=None,terminal=0x5000):
 c=MPU(pc=labels[name]);c.memory[BASE:BASE+len(code)]=code;c.a=a;c.x=x;c.sp=0xff;c.stPushWord(0x4fff)
 for addr,val in (values or {}).items():c.memory[addr]=val
 for _ in range(1000):
  if c.pc==terminal:return c
  c.step()
 raise AssertionError(hex(c.pc))
n=0
for latch in [0,0x10,0x7f,0xff]:
 for press in [0,0x10,0x20,0x30]:
  c=run('edgehook',values={0x7f12:latch,5:press});expected=0x10 if latch==0x10 else press&0x10
  assert c.a==expected and bool(c.p&c.ZERO)==(expected==0);n+=1
for companion in [0,0x20]:
 for mode in [0xab16,0xaf55]:
  for press in [0x10,0x20,0x30,0]:
   c=run('inputhook',press,companion,{0x2d0:mode&255,0x2d1:mode>>8});yes=bool(press&0x10 and companion&0x20 and mode==0xab16)
   assert c.memory[0x7f12]==(0x10 if yes else 0) and c.memory[5]==(press&0xdf if yes else press) and c.a==companion;n+=1
valid={0x7f12:0x10,0xb6:0x19,0xa5:0,0x88:3,0xeb:0x80,0xa2:1,0x7f14:0x19,0x03d8:1}
for addr,bad in [(0x7f12,0x7f),(0xb6,0x5c),(0x7f14,0x20),(0xa5,1),(0x88,0),(0xeb,0),(0xa2,0x40),(0xa2,0x80)]:
 v=valid|{addr:bad};c=run('savehook',values=v,terminal=0xf39e);assert c.memory[0x6000]==c.memory[0x6c00]==0;n+=1
for region in (1,0x19,0x2e,0x31,0x5b):
 c=run('savehook',values=valid|{0xb6:region,0x7f14:region},terminal=labels['blank']);assert c.memory[0x7f12]==0;n+=1
# All subsets of installed crown jewels. Only complete set in region 3F is unsafe.
for region in (0x3F,0x5B):
 for mask in range(16):
  v=valid|{0xb6:region,0x7f14:region}|{0x5b5+i:(0x0a+i if mask&(1<<i) else 0) for i in range(4)}
  blocked=region==0x3f and mask==15
  c=run('savehook',values=v,terminal=0xf39e if blocked else labels['blank'])
  assert c.memory[0x7F12]==0
  if blocked:assert c.memory[0x7F10]==0xff and c.memory[0x6000]==c.memory[0x6c00]==0
  n+=1
print('PASS',n,'input/guard cases')


