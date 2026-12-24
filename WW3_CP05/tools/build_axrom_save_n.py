from pathlib import Path
import sys,re,json
from hashlib import sha256
from zlib import crc32
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'WW3_CP01'/'tools'))
from build_mapper1 import asm, assembler, PRG_SHA
from journal6502 import make_commit,make_validate,STAGE
from bps_delta import create,apply

BASE=0xFAB9
END=0xFF48
VALIDATOR=0xFD85
GATE=0xFF48
# Conservative progress snapshot, restart at initial town, not a save-state.
FIELDS=[(0x0651,3),(0x0657,4),(0x0662,3),(0x0671,6),(0x06B5,64),(0x06A6,1),(0x0087,2),(0x00EB,1),(0x05ED,41),(0x0619,44),(0x7F13,2),(0x0085,2),(0x064D,4)]
SIZE=1+sum(n for _,n in FIELDS)
SCHEMA=0xC7

def labels(origin,source):
    out={};pc=origin
    for s in source.splitlines():
        s=s.strip()
        if not s:continue
        if s.endswith(':'):out[s[:-1]]=pc;continue
        pc+=len(assembler.assemble(re.sub(r'@\w+',f'${pc:04X}',s),pc=pc))
    return out

def routines():
    commit=make_commit(BASE)
    va=GATE
    start=BASE+len(commit)
    # Transfer blocks using indexed absolute accesses, same loop for each direction.
    transfers=''
    for idx,(addr,n) in enumerate(FIELDS):
        transfers+=f'''\nLDY #${n-1:02X}\nblock{idx}:\nLDA $7FC7\nBNE @load{idx}\nLDA ${addr:04X},Y\nSTA ${STAGE+33+sum(v for _,v in FIELDS[:idx]):04X},Y\nJMP @next{idx}\nload{idx}:\nLDA ${STAGE+33+sum(v for _,v in FIELDS[:idx]):04X},Y\nSTA ${addr:04X},Y\nnext{idx}:\nDEY\nBPL @block{idx}\n'''
    # Use pointer-table shared copy, protecting game scratch zero page in calling hooks.
    transfers=f'''
    LDA $16
    PHA
    LDA $17
    PHA
    LDA $18
    PHA
    LDA $19
    PHA
    LDA #$21
    STA $18
    LDA #$79
    STA $19
    LDX #$00
    nextblock:
    LDA @fieldtable,X
    STA $16
    INX
    LDA @fieldtable,X
    STA $17
    INX
    LDA @fieldtable,X
    STA $7FC9
    LDY #$00
    copyloop:
    LDA $7FC7
    BNE @restorebyte
    LDA ($16),Y
    STA ($18),Y
    JMP @copynext
    restorebyte:
    LDA ($18),Y
    STA ($16),Y
    copynext:
    INY
    CPY $7FC9
    BNE @copyloop
    TYA
    CLC
    ADC $18
    STA $18
    INX
    CPX #${len(FIELDS)*3:02X}
    BNE @nextblock
    PLA
    STA $19
    PLA
    STA $18
    PLA
    STA $17
    PLA
    STA $16
    RTS
    '''
    src=f'''
    choose:
    LDX #$00
    JSR ${va:04X}
    CMP #$02
    BEQ @conflict
    STA $7FC8
    LDX #$01
    JSR ${va:04X}
    CMP #$02
    BEQ @conflict
    CMP #$00
    BEQ @validb
    LDA $7FC8
    BEQ @picka
    LDA #$00
    RTS
    validb:
    LDA $7FC8
    BNE @pickb
    SEC
    LDA $6008
    SBC $6C08
    STA $7FCA
    LDA $6009
    SBC $6C09
    STA $7FCB
    LDA $600A
    SBC $6C0A
    STA $7FCC
    LDA $600B
    SBC $6C0B
    BMI @negative
    ORA $7FCA
    ORA $7FCB
    ORA $7FCC
    BEQ @conflict
    picka:
    LDX #$00
    JSR ${va:04X}
    BNE @conflict
    LDA #$01
    RTS
    negative:
    CMP #$80
    BNE @pickb
    LDA $7FCA
    ORA $7FCB
    ORA $7FCC
    BEQ @conflict
    pickb:
    LDA #$02
    RTS
    conflict:
    LDA #$FF
    RTS
    save:
    JSR @choose
    BMI @savefail
    STA $7FC6
    BNE @increment
    LDA #$00
    STA $7908
    STA $7909
    STA $790A
    STA $790B
    JMP @header
    increment:
    INC $7908
    BNE @header
    INC $7909
    BNE @header
    INC $790A
    BNE @header
    INC $790B
    header:
    LDA #$00
    LDX #$1F
    clearhead:
    STA $7900,X
    DEX
    CPX #$0B
    BNE @clearhead
    LDA #$57
    STA $7901
    STA $7902
    LDA #$33
    STA $7903
    LDA #$53
    STA $7904
    LDA #$01
    STA $7905
    STA $7906
    LDA #$00
    STA $7907
    STA $7FC7
    LDA #${SIZE:02X}
    STA $790C
    LDA #${SCHEMA:02X}
    STA $7920
    JSR @transfer
    LDX #$00
    LDA $7FC6
    CMP #$01
    BNE @docommit
    INX
    docommit:
    JSR ${BASE:04X}
    BNE @savefail
    LDA #$01
    STA $7F10
    RTS
    savefail:
    LDA #$FF
    STA $7F10
    RTS
    load:
    JSR @choose
    BMI @loadfail
    BEQ @loadfail
    LDA $79CB
    BEQ @loadfail
    CMP #$5C
    BCS @loadfail
    LDX $79CA
    LDA #$05
    LDY #$18
    JSR $FFA5
    CPX $79CB
    BNE @loadfail
    anchor_valid:
    LDA #$01
    STA $7FC7
    JSR @transfer
    LDA $7F13
    STA $BC
    LDA $7F14
    STA $B6
    LDA #$02
    STA $7F10
    loadfail:
    RTS
    transfer:
    {transfers}
    inputhook:
    STA $05
    AND #$10
    BEQ @inputdone
    TXA
    AND #$20
    BEQ @inputdone
    LDA $02D1
    CMP #$AB
    BNE @inputdone
    LDA $02D0
    CMP #$16
    BNE @inputdone
    LDA #$10
    STA $7F12
    LDA $05
    AND #$DF
    STA $05
    inputdone:
    TXA
    RTS
    edgehook:
    LDA $7F12
    CMP #$10
    BNE @normaledge
    LDA #$10
    RTS
    normaledge:
    LDA $05
    AND #$10
    RTS
    titlex:
    STX $069C
    CPX #$34
    BNE @titlereturn
    PHA
    LDA $04
    AND #$20
    STA $7F11
    PLA
    titlereturn:
    RTS
    titlea:
    STA $069C
    PHA
    LDA $04
    AND #$20
    STA $7F11
    PLA
    RTS
    titlehook:
    LDA $04
    AND #$20
    STA $7F11
    LDX #$FF
    TXS
    JMP $A658
    boot:
    LDA #$00
    LDX #$05
    clearboot:
    STA $7F10,X
    DEX
    BPL @clearboot
    JMP $8064
    loadhook:
    PHP
    PHA
    TXA
    PHA
    TYA
    PHA
    LDA $B7
    BNE @specialreturn
    LDA $BC
    CMP #$01
    BNE @loadrestore
    LDA #$01
    STA $7F13
    LDA #$19
    STA $7F14
    LDA $7F11
    BNE @loadrestore
    JSR $8042
    JSR @load
    JMP @loadrestore
    specialreturn:
    LDA $BC
    CMP #$FF
    BNE @loadrestore
    LDA $B6
    CMP #$19
    BNE @loadrestore
    STA $7F14
    LDA #$01
    STA $7F13
    loadrestore:
    PLA
    TAY
    PLA
    TAX
    PLA
    PLP
    JMP $F2BE
    savehook:
    PHP
    PHA
    TXA
    PHA
    TYA
    PHA
    LDA $7F12
    CMP #$10
    BNE @guardfail
    LDA #$00
    STA $7F12
    LDA #$FF
    STA $7F10
    LDA $B6
    CMP $7F14
    BNE @guardfail
    TAX
    BEQ @guardfail
    CMP #$5C
    BCS @guardfail
    regionok:
    LDA $03D8
    CMP #$01
    BNE @guardfail
    LDA $A5
    BNE @guardfail
    LDA $88
    BEQ @guardfail
    LDA $EB
    BEQ @guardfail
    CMP #$81
    BCS @guardfail
    LDA $85
    CMP #$04
    BCS @guardfail
    LDA $86
    CMP #$03
    BCS @guardfail
    LDA $A2
    AND #$C0
    BNE @guardfail
    CPX #$3F
    BNE @gate_safe
    LDA $05B5
    AND $05B6
    AND $05B7
    AND $05B8
    AND #$08
    BEQ @gate_safe
    guardfail:
    JMP @saverestore
    gate_safe:
    JSR $8042
    LDX $7F13
    LDA #$05
    LDY #$18
    JSR $FFA5
    CPX $7F14
    BNE @restoreppu
    JSR $804F
    JSR @save
    BIT $7F15
    BVC @restoreppu
    LDA $7F10
    CMP #$01
    BNE @restoreppu
    JMP $FF75
    restoreppu:
    BIT $2002
    wait:
    BIT $2002
    BPL @wait
    LDA $00
    STA $2000
    LDA $01
    STA $2001
    saverestore:
    LDA #$00
    STA $7F15
    PLA
    TAY
    PLA
    TAX
    PLA
    PLP
    JMP $F39E
    flush_tail:
    PLA
    STA $B7
    RTS
    entrancehook:
    STX $BC
    STX $7F13
    LDA $B6
    RTS
    regionhook:
    STX $B6
    STX $7F14
    JMP $F2BE
    pauseinput:
    LDA $05
    AND #$C0
    BEQ @normalpause
    STA $7F15
    LDA #$10
    STA $7F12
    JSR @savehook
    staypaused:
    LDA #$00
    RTS
    normalpause:
    LDA $05
    AND #$10
    RTS
    drawhook:
    LDA $08
    PHA
    ORA #$10
    STA $08
    LDX #$02
    JSR $FF48
    PLA
    STA $08
    TAY
    STA $FFC4,Y
    JMP $AF94
    fieldtable:
    '''
    table=bytes(v for addr,n in FIELDS for v in (addr&255,addr>>8,n))
    la=labels(start,src);code=commit+asm(start,src)+table
    print('code bytes',len(code),'available',END-BASE,'spare',END-BASE-len(code),'entries', {k:hex(la[k]) for k in ['boot','titlehook','loadhook','savehook','save','load','choose']})
    assert len(code)<=END-BASE
    la['blank']=0x8042
    return code,la

def validator_code():
    v=make_validate(VALIDATOR)
    semantic=asm(VALIDATOR+len(v),f'''
    checkslot:
    JSR $FD85
    CMP #$00
    BNE @checkdone
    LDA $7906
    CMP #$01
    BNE @wrong
    LDA $790C
    CMP #${SIZE:02X}
    BNE @wrong
    LDA $7920
    CMP #${SCHEMA:02X}
    BNE @wrong
    LDA $7973
    BEQ @wrong
    LDA $7974
    BEQ @wrong
    CMP #$81
    BCS @wrong
    LDA $79CC
    CMP #$04
    BCS @wrong
    LDA $79CD
    CMP #$03
    BCS @wrong
    LDA #$00
    RTS
    wrong:
    LDA #$02
    checkdone:
    RTS
    ''')
    at=VALIDATOR+len(v)+len(semantic)
    draw=asm(at,'''
    CPX #$02
    BCC $FEB8
    draw:
    LDA #$20
    STA $2006
    LDA #$81
    STA $2006
    LDX #$00
    loop:
    LDA @hint,X
    STA $2007
    INX
    CPX #$0E
    BNE @loop
    LDA $7F10
    CMP #$01
    BEQ @ok
    CMP #$FF
    BEQ @bad
    LDX #$00
    BEQ @result
    ok:
    LDX #$02
    BNE @result
    bad:
    LDX #$04
    result:
    LDY #$02
    again:
    LDA @status,X
    STA $2007
    INX
    DEY
    BNE @again
    RTS
    hint:
    status:
    ''')
    # Adjust status label separately, since assembler takes no byte directives.
    hint=bytes(0 if c==' ' else ord(c)-65+0xDD for c in 'A SAVE B QUIT ')
    status=bytes(0 if c==' ' else ord(c)-65+0xDD for c in '  OKNO')
    # Both labels point to end of executable; status indexed after 13-byte hint.
    source=draw
    start=at+len(draw)
    source=source.replace(bytes([0xBD,start&255,start>>8]),bytes([0xBD,start&255,start>>8]),1)
    pos=source.rfind(bytes([0xBD,start&255,start>>8]));assert pos>=0
    source=source[:pos]+bytes([0xBD,(start+len(hint))&255,(start+len(hint))>>8])+source[pos+3:]
    print('validator wrapper',hex(at), 'end',hex(at+len(source)+len(hint)+len(status)))
    return v+semantic+source+hint+status

def gate_code():
    # Both PRG banks contain an identical trampoline. NMI/rendering already disabled.
    return asm(GATE, """
    LDA $08
    AND #$18
    ORA #$02
    TAY
    STA $FFC4,Y
    JSR $FEF6
    STA $7FCE
    LDY $08
    TYA
    STA $FFC4,Y
    LDA $7FCE
    RTS
    """)

def build(original):
    assert len(original)==262160 and sha256(original[16:]).hexdigest()==PRG_SHA
    out=bytearray(original);assert out[:16].hex()=='4e45531a100070082000000700000001'
    out[6]|=2;out[10]=0x70
    code,la=routines();assert out[16+BASE-0x8000:16+END-0x8000]==bytes([255])*(END-BASE)
    out[16+BASE-0x8000:16+BASE-0x8000+len(code)]=code
    for bank,addr,data in [(0,GATE,gate_code()),(2,GATE,gate_code()),(2,VALIDATOR,validator_code())]:
        assert addr+len(data)<=0xFF75
        p=16+bank*0x8000+addr-0x8000
        assert out[p:p+len(data)]==bytes([255])*len(data)
        out[p:p+len(data)]=data
    # Title prompt: load once while rendering is already off, and return through native bank call.
    title_wrapper=asm(0xFF62, """
    LDA #$FE
    STA $0B
    LDA #$04
    LDY #$C1
    JSR $FFA5
    LDA #$80
    STA $0B
    JMP $F2A5
    """)
    assert len(title_wrapper)<=19
    off=16+0xFF62-0x8000
    assert out[off:off+len(title_wrapper)]==bytes([255])*len(title_wrapper)
    out[off:off+len(title_wrapper)]=title_wrapper
    # Original bank four padding accommodates custom five-by-seven title lettering.
    letters={'+':[0,4,4,31,4,4,0],'A':[14,17,17,31,17,17,17],'D':[30,17,17,17,17,17,30],'E':[31,16,16,30,16,16,31],'L':[16,16,16,16,16,16,31],'N':[17,25,21,19,17,17,17],'O':[14,17,17,17,17,17,14],'R':[30,17,17,30,20,18,17],'S':[15,16,16,14,1,1,30],'T':[31,4,4,4,4,4,4],'W':[17,17,17,21,21,21,10]}
    font=bytes(v<<2 for rows in letters.values() for v in rows)
    hint=bytes(0 if c==' ' else 0xF0+list(letters).index(c) for c in 'START LOAD  SEL+START NEW')
    src=f'''
    BIT $2002
    LDA #$1F
    STA $2006
    LDA #$00
    STA $2006
    LDX #$00
    tile:
    LDY #$08
    LDA #$00
    zero:
    STA $2007
    DEY
    BNE @zero
    LDY #$07
    row:
    LDA @font,X
    STA $2007
    INX
    DEY
    BNE @row
    STY $2007
    CPX #${len(font):02X}
    BNE @tile
    LDA #$20
    STA $2006
    LDA #$44
    STA $2006
    LDX #$00
    text:
    LDA @hint,X
    STA $2007
    INX
    CPX #${len(hint):02X}
    BNE @text
    RTS
    font:
    hint:
    '''
    at=0xFEC1; code=asm(at,src);font_addr=at+len(code);ptr=bytes([0xBD,font_addr&255,font_addr>>8]);pos=code.rfind(ptr);assert pos>=0
    hint_addr=font_addr+len(font);code=code[:pos]+bytes([0xBD,hint_addr&255,hint_addr>>8])+code[pos+3:]+font+hint
    print('title code',len(code),'capacity',0xFF75-at)
    assert len(code)<=0xFF75-at
    off=16+4*0x8000+at-0x8000;assert out[off:off+len(code)]==bytes([255])*len(code)
    out[off:off+len(code)]=code
    off=16+0x8CCE-0x8000;assert out[off:off+3].hex()=='20a5f2';out[off:off+3]=bytes.fromhex('2062ff')
    # F992 stores its original input door in $18; use the validated output region.
    # Keep the last safe anchor across temporary trial/ending regions, where native return
    # paths may swap B6 and B7 without invoking the normal door hooks again.
    door_hooks=asm(0xFF5E,"""
    STX $B6
    PHP
    CPX #$5C
    BCS @keep
    LDA $18
    STA $7F13
    STX $7F14
    keep:
    PLP
    LDA #$1E
    RTS
    """)
    assert len(door_hooks)<=23
    p=16+5*0x8000+0xFF5E-0x8000
    assert out[p:p+23]==b'\xff'*23
    out[p:p+len(door_hooks)]=door_hooks
    target=0xF6C5;expected='86b6a91e';p=16+5*0x8000+target-0x8000
    assert out[p:p+len(bytes.fromhex(expected))].hex()==expected
    out[p:p+4]=bytes.fromhex('205effea')
    # Original bank4 object bitmap write-back, temporarily treating current region as departed.
    aux=asm(0x8042,f'''
    LDA $00
    AND #$7F
    STA $2000
    LDA #$00
    STA $2001
    RTS
    LDA $B7
    PHA
    LDA $B6
    STA $B7
    LDA #$04
    LDY #$09
    JSR $FFA5
    JMP ${la['flush_tail']:04X}
    ''')
    assert len(aux)<=0x1e and aux[13]==0xa5
    a=16+0x8042-0x8000;assert out[a:a+0x1e]==bytes([255])*0x1e
    out[a:a+len(aux)]=aux
    for target,expected,op,entry in [(0x8061,'4c6480',0x4C,'boot'),(0xA655,'a2ff9a',0x4C,'titlehook'),(0xA641,'8e9c06',0x20,'titlex'),(0x921F,'8d9c06',0x20,'titlea'),(0xA74A,'20bef2',0x20,'loadhook'),(0xA8A6,'209ef3',0x20,'savehook'),(0xB0A2,'85058a',0x20,'inputhook'),(0xA889,'a5052910',0x20,'edgehook'),(0xAAF7,'a5052910',0x20,'pauseinput'),(0xAF6E,'2094af',0x20,'drawhook'),(0xB37E,'86bca5b6',0x20,'entrancehook'),(0xB38B,'86b620bef2',0x20,'regionhook')]:
        p=16+target-0x8000;assert out[p:p+len(bytes.fromhex(expected))].hex()==expected,(hex(target),out[p:p+3].hex());a=la[entry];out[p:p+len(bytes.fromhex(expected))]=bytes([op,a&255,a>>8])+bytes([0xEA])*(len(bytes.fromhex(expected))-3)
    return bytes(out),la
if __name__=='__main__':
    s,t=map(Path,sys.argv[1:3]);assert s.resolve()!=t.resolve();out,la=build(s.read_bytes());t.write_bytes(out);print('CRC32',f'{crc32(out):08X}','SHA256',sha256(out).hexdigest());
    if len(sys.argv)>3:
        p=create(s.read_bytes(),out,b'WW3 SRAM CP05N safe jewel gate checkpoint');assert apply(s.read_bytes(),p)==out;Path(sys.argv[3]).write_bytes(p)










