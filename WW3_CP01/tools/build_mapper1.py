"""Build a private, experimental MMC1 compatibility ROM from verified USA PRG.
Requires py65. No ROM data is embedded or output for distribution.
"""
from pathlib import Path
from hashlib import sha256
from zlib import crc32
import argparse, json, re
from py65.devices.mpu6502 import MPU
from py65.assembler import Assembler

PRG_SHA='2fa3ee5f9ef17dcd63f2f3936dc79b95a71f9e58521080250d4b4e7efbd471d2'
BRIDGE=0x7E00; FAST=0x7E60; NMI=0x7E80; SHADOW=0x7FF0; LOCK=0x7FF1; TARGET=0x7FF2; DROPS=0x7FF3; PENDING=0x7FF4; SAVEDA=0x7FF5; SAVEDP=0x7FF6; DEFER=0x7EA0
BOOT=0xFEEC; INSTALL=0xFAB9
assembler=Assembler(MPU())

def asm(origin, source):
    lines=[s.strip() for s in source.splitlines() if s.strip()]
    labels={}; pc=origin
    for line in lines:
        if line.endswith(':'): labels[line[:-1]]=pc; continue
        pc+=len(assembler.assemble(re.sub(r'@\w+',f'${pc:04X}',line),pc=pc))
    code=bytearray(); pc=origin
    for line in lines:
        if line.endswith(':'): continue
        branch=re.fullmatch(r'(BCC|BCS|BEQ|BMI|BNE|BPL|BVC|BVS) @(\w+)',line)
        if branch: assert -128<=labels[branch.group(2)]-(pc+2)<=127, (line,hex(pc))
        statement=re.sub(r'@(\w+)',lambda m:f'${labels[m[1]]:04X}',line)
        data=assembler.assemble(statement,pc=pc);code.extend(data);pc+=len(data)
    return bytes(code)

# Each bridge call emulates the effective latch value of an audited STA/STY.
# At the two STY sites, surrounding instructions establish A=Y=$10.
# Keep A, X, Y and flags; no zero-page RAM is reserved. MMC1 writes are
# serialized; NMI excursions during a transaction are dropped by the guard.
# Hardware raster timing still requires validation, especially sprite-0 splits.
def routines(timed=False,diagnose=False,defer=False):
    assert not (timed and defer)
    pending_check=f"LDA ${PENDING:04X}\nBNE @dispatch" if defer else ""
    dispatch_jump=f"dispatch:\nJMP ${DEFER:04X}" if defer else ""
    bridge=asm(BRIDGE,f'''
        PHP
        PHA
        LDA #$01
        STA ${LOCK:04X}
        PLA
        PHA
        AND #$17
        STA ${TARGET:04X}
        EOR ${SHADOW:04X}
        AND #$10
        BEQ @prg
        LDA ${TARGET:04X}
        LSR A
        LSR A
        LSR A
        LSR A
        AND #$01
        STA $8000
        LSR A
        STA $8000
        STA $8000
        STA $8000
        STA $8000
    prg:
        LDA ${TARGET:04X}
        EOR ${SHADOW:04X}
        AND #$07
        BEQ @done
        LDA ${TARGET:04X}
        AND #$07
        ASL A
        STA $E000
        LSR A
        STA $E000
        LSR A
        STA $E000
        LSR A
        STA $E000
        LSR A
        STA $E000
    done:
        LDA ${TARGET:04X}
        STA ${SHADOW:04X}
        {pending_check}
        LDA #$00
        STA ${LOCK:04X}
        PLA
        PLP
        RTS
        {dispatch_jump}
    ''')
    assert len(bridge)<=NMI-BRIDGE
    drop_counter=f"INC ${DROPS:04X}" if diagnose else ""
    if defer: drop_counter+=f"\nINC ${PENDING:04X}"
    nmi=asm(NMI,f'''
        PHA
        LDA ${LOCK:04X}
        BNE @drop
        LDA #$00
        JSR ${BRIDGE:04X}
        JMP ($02D0)
    drop:
        {drop_counter}
        PLA
        RTI
    ''')
    if timed:
        # Raster slots establish A=Y=$10 and are followed by LDY immediate.
        # INC/DEC guard preserve carry/overflow; A is restored via TYA.
        fast=asm(FAST,f'''
            INC ${LOCK:04X}
            LDA #$01
            STA $8000
            LSR A
            STA $8000
            STA $8000
            STA $8000
            STA $8000
            TYA
            STA ${SHADOW:04X}
            DEC ${LOCK:04X}
            RTS
        ''')
        assert len(bridge)<=FAST-BRIDGE and len(fast)<=NMI-FAST
        payload=bridge+b'\xea'*(FAST-BRIDGE-len(bridge))+fast+b'\xea'*(NMI-FAST-len(fast))+nmi
    else:
        payload=bridge+b'\xea'*(NMI-BRIDGE-len(bridge))+nmi
    if defer:
        # Synthetic NMI frame, delayed until the serial transaction is complete.
        # Retains the original return status and resumes at a one-byte RTS.
        def dispatch(resume):
            return asm(DEFER,f'''
                PLA
                STA ${SAVEDA:04X}
                PLA
                AND #$EF
                STA ${SAVEDP:04X}
                LDA #${resume>>8:02X}
                PHA
                LDA #${resume&255:02X}
                PHA
                LDA ${SAVEDP:04X}
                PHA
                LDA #$00
                STA ${PENDING:04X}
                STA ${LOCK:04X}
                LDA ${SAVEDA:04X}
                SEI
                JMP ${NMI:04X}
                RTS
            ''')
        code=dispatch(DEFER+len(dispatch(DEFER))-1)
        assert len(payload)<=DEFER-BRIDGE and len(payload)+len(code)<256
        payload+=b'\xea'*(DEFER-BRIDGE-len(payload))+code
    # Reset entry always leaves upper half fixed to final original 32K bank.
    # Execute identical bootstrap in banks 7 and 0 across mode switch.
    boot=asm(BOOT,f'''
        SEI
        CLD
        LDA #$00
        STA $2000
        STA $2001
        LDX #$05
    chr:
        STA $A000
        DEX
        BNE @chr
        LDX #$05
    prg:
        STA $E000
        DEX
        BNE @prg
        LDX #$05
    control:
        STA $8000
        DEX
        BNE @control
        JMP ${INSTALL:04X}
    ''')
    reset=asm(0xFF75,f'SEI\nLDA #$80\nSTA $8000\nJMP ${BOOT:04X}')
    assert len(reset)==9
    init_counter=f"STA ${DROPS:04X}" if diagnose else ""
    if defer: init_counter+=f"\nSTA ${PENDING:04X}"
    def installer(src):
        return asm(INSTALL,f'''
            LDX #$00
        copy:
            LDA ${src:04X},X
            STA ${BRIDGE:04X},X
            INX
            CPX #${len(payload):02X}
            BNE @copy
            LDA #$00
            STA ${SHADOW:04X}
            STA ${LOCK:04X}
            STA ${TARGET:04X}
            {init_counter}
            JMP $8060
        ''')
    init=installer(INSTALL+len(installer(INSTALL)))+payload
    assert INSTALL+len(init)<BOOT
    assert BOOT+len(boot)<=0xFF75
    return bridge,nmi,boot,reset,init

# These locations are instruction-boundary candidates with matching context.
# Further dynamic coverage and raster validation are mandatory before release.
SITES={0:[0x8690,0x88BD,0x8CBA,0x8D8E,0x8E7F,0x9314,0x936F,0x950E,0x95FF,0xA976,0xAB42,0xDC1D,0xDC34,0xF271,0xF354,0xF3F5,0xF4C7,0xF4F9],3:[0xBCE7,0xBCF8,0xDE34,0xDE45],4:[0x95AE,0x95C9,0x9628,0x9F9E,0x9FD1,0x9FD9,0x9FE6],5:[0x9DAB,0x9DBC],6:[0xCEE2,0xCEEA,0xCF1B]}
COMMON=[0xFF8C,0xFF97,0xFFB3,0xFFBD,0xFFE7,0xFFF0]

def build(src,timed=False,hud=False,diagnose=False,defer=False):
    assert len(src)==262160 and src[:4]==b'NES\x1a' and sha256(src[16:]).hexdigest()==PRG_SHA,'wrong USA PRG'
    assert src[:16].hex() in ('4e45531a100070082000000700000001','4e45531a100070000000000000000000'),'unreviewed header'
    banks=[bytearray(src[16+i*32768:16+(i+1)*32768]) for i in range(8)]
    bridge,nmi,boot,reset,init=routines(timed,diagnose,defer); changes=[]
    def put(b,a,data,reason,fill=False):
        i=a-0x8000
        if fill: assert all(x==255 for x in banks[b][i:i+len(data)]),(b,a)
        banks[b][i:i+len(data)]=data
        changes.append({'bank':b,'cpu':f'{a:04X}','bytes':len(data),'reason':reason})
    for b, a_list in SITES.items():
        for a in a_list:
            if hud and b==6 and a in (0xCEE2,0xCEEA):
                # Rendering is already off, and no PPU data access occurs between
                # the two original mirror writes. In the measured raster path
                # the mapper enters with bank 6 / nametable 0. This is still a
                # candidate assumption that must be checked throughout gameplay.
                put(b,a,asm(a,f'JMP ${a+3:04X}'),'skip redundant intermediate mirror toggles')
                continue
            if hud and b==6 and a==0xCF1B:
                continue
            if timed and b==0 and a in (0x8D8E,0x950E):
                # Disable rendering four cycles earlier; the 54-cycle JSR
                # replaces a 4-cycle STY. Ten fewer DEY/BNE cycles compensate.
                put(b,a,asm(a,f'STA $2001\nJSR ${FAST:04X}\nLDY #$09'),'raster split timing compensation')
                continue
            i=a-0x8000; op,lo,hi=banks[b][i:i+3];assert op in [0x8D,0x99,0x9D,0x8C] and hi==255 and 0xC4<=lo<=0xDB,(b,a)
            put(b,a,asm(a,f'JSR ${BRIDGE:04X}'),'direct bank/mirror write')
    if hud:
        # Replace the original delay loop and final mirror register write with
        # an approximately cycle-matched direct serial control write in ROM.
        # This routine runs with rendering off in the measured 185-200 raster.
        direct=asm(0xFEEA,f'''
            LDX #$00
            LDA #$01
            STA $8000
            LDA #$00
            STA $8000
            STA $8000
            STA $8000
            STA $8000
            LDA #$16
            STA ${SHADOW:04X}
            JMP $CF1E
        ''')
        put(6,0xFEEA,direct,'bank 6 isolated fast mirror set',True)
        put(6,0xCF14,asm(0xCF14,'JMP $FEEA')+b'\xea'*7,'cycle-matched HUD delay replacement')
    for b in range(8):
        for a in COMMON:
            i=a-0x8000; op,lo,hi=banks[b][i:i+3];assert op in [0x8D,0x99] and hi==255 and 0xC4<=lo<=0xDB,(b,a)
            put(b,a,asm(a,f'JSR ${BRIDGE:04X}'),'shared bank write')
        put(b,0xFF75,reset,'MMC1 reset entry')
        put(b,0xFFDC,asm(0xFFDC,f'JMP ${NMI:04X}\nNOP\nNOP\nNOP'),'NMI guard')
    put(0,INSTALL,init,'installer and RAM payload',True)
    for b in (0,7): put(b,BOOT,boot,'identical fixed-to-switchable bootstrap',True)
    header=bytes.fromhex('4e45531a100012080000700700000001')
    out=header+b''.join(banks)
    return out,{'status':'EXPERIMENTAL_NOT_RELEASE','timed_raster':timed,'hud_raster':hud,'diagnostic':diagnose,'defer_nmi':defer,'header':header.hex(),'input_crc32':f'{crc32(src):08X}','output_crc32':f'{crc32(out):08X}','output_sha256':sha256(out).hexdigest(),'bridge_bytes':len(bridge),'nmi_bytes':len(nmi),'boot_bytes':len(boot),'init_bytes':len(init),'patch_sites':len(changes),'changes':changes}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('source',type=Path);p.add_argument('target',type=Path);p.add_argument('--report',type=Path);p.add_argument('--timed-raster',action='store_true');p.add_argument('--hud-raster',action='store_true');p.add_argument('--diagnose',action='store_true');p.add_argument('--defer-nmi',action='store_true');a=p.parse_args()
    assert a.source.resolve()!=a.target.resolve()
    output,report=build(a.source.read_bytes(),a.timed_raster,a.hud_raster,a.diagnose,a.defer_nmi);a.target.write_bytes(output)
    if a.report: a.report.write_text(json.dumps(report,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k!='changes'},indent=2))



