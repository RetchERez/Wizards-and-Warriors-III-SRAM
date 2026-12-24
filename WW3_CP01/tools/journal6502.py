"""6502 native journal commit primitive, CP01 experimental.
Compatible with CP00 record header for payloads 1..223 bytes or tombstones.
Caller must choose inactive slot and supply monotonic sequence. No game hook yet.
No original game bytes. Uses cartridge scratch staging and CRC variables.
"""
from build_mapper1 import asm
STAGE=0x7900
CRC0=0x7FC0; CRC1=CRC0+1; CRC2=CRC0+2; CRC3=CRC0+3
END=0x7FC4; SLOT=0x7FC5
ORIGIN=0xFC00

def make_commit(origin=ORIGIN):
    return asm(origin,f'''
        CPX #$02
        BCC @slotok
        JMP @bad
    slotok:
        STX ${SLOT:04X}
        LDA ${STAGE+1:04X}
        CMP #$57
        BNE @invalid
        LDA ${STAGE+2:04X}
        CMP #$57
        BNE @invalid
        LDA ${STAGE+3:04X}
        CMP #$33
        BNE @invalid
        LDA ${STAGE+4:04X}
        CMP #$53
        BNE @invalid
        LDA ${STAGE+5:04X}
        CMP #$01
        BNE @invalid
        LDA ${STAGE+7:04X}
        ORA ${STAGE+13:04X}
        BNE @invalid
        LDA ${STAGE+12:04X}
        CMP #$E0
        BCS @invalid
        CLC
        ADC #$20
        STA ${END:04X}
        LDA ${STAGE+6:04X}
        CMP #$01
        BEQ @save
        CMP #$02
        BNE @invalid
        LDA ${STAGE+12:04X}
        BEQ @reserved
        BNE @invalid
    save:
        LDA ${STAGE+12:04X}
        BNE @reserved
    invalid:
        JMP @bad
    reserved:
        LDY #$12
    reservedloop:
        LDA ${STAGE:04X},Y
        BNE @invalid
        INY
        CPY #$20
        BNE @reservedloop
        LDA #$FF
        STA ${CRC0:04X}
        STA ${CRC1:04X}
        STA ${CRC2:04X}
        STA ${CRC3:04X}
        LDY #$01
    head:
        LDA ${STAGE:04X},Y
        JSR @crcbyte
        INY
        CPY #$0E
        BNE @head
        LDY #$12
    body:
        LDA ${STAGE:04X},Y
        JSR @crcbyte
        INY
        CPY ${END:04X}
        BNE @body
        LDX #$03
    crcstore:
        LDA ${CRC0:04X},X
        EOR #$FF
        STA ${STAGE+14:04X},X
        DEX
        BPL @crcstore
        LDA ${SLOT:04X}
        BNE @slotb
        LDA #$00
        STA $6000
        LDY #$01
    copya:
        LDA ${STAGE:04X},Y
        STA $6000,Y
        INY
        CPY ${END:04X}
        BNE @copya
        LDY #$01
    checka:
        LDA ${STAGE:04X},Y
        CMP $6000,Y
        BNE @bad
        INY
        CPY ${END:04X}
        BNE @checka
        LDA #$A5
        STA $6000
        CMP $6000
        BNE @bad
        JMP @success
    slotb:
        LDA #$00
        STA $6C00
        LDY #$01
    copyb:
        LDA ${STAGE:04X},Y
        STA $6C00,Y
        INY
        CPY ${END:04X}
        BNE @copyb
        LDY #$01
    checkb:
        LDA ${STAGE:04X},Y
        CMP $6C00,Y
        BNE @bad
        INY
        CPY ${END:04X}
        BNE @checkb
        LDA #$A5
        STA $6C00
        CMP $6C00
        BNE @bad
    success:
        LDA #$00
        RTS
    bad:
        LDA #$01
        RTS
    crcbyte:
        EOR ${CRC0:04X}
        STA ${CRC0:04X}
        LDX #$08
    bit:
        LSR ${CRC3:04X}
        ROR ${CRC2:04X}
        ROR ${CRC1:04X}
        ROR ${CRC0:04X}
        BCC @nextbit
        LDA ${CRC0:04X}
        EOR #$20
        STA ${CRC0:04X}
        LDA ${CRC1:04X}
        EOR #$83
        STA ${CRC1:04X}
        LDA ${CRC2:04X}
        EOR #$B8
        STA ${CRC2:04X}
        LDA ${CRC3:04X}
        EOR #$ED
        STA ${CRC3:04X}
    nextbit:
        DEX
        BNE @bit
        RTS
    ''')

if __name__=='__main__':print('Native commit code bytes:',len(make_commit()))

# Validation is a read-only slot operation with a caller-owned staging buffer.
# Return 0 valid v1, 1 invalid, 2 CRC-valid unsupported version. No slot writes.
def make_validate(origin=0xFD40):
    return asm(origin,f'''
        CPX #$02
        BCC @slotok
        JMP @bad
    slotok:
        STX ${SLOT:04X}
        LDY #$00
        CPX #$00
        BNE @headb
    heada:
        LDA $6000,Y
        STA ${STAGE:04X},Y
        INY
        CPY #$20
        BNE @heada
        JMP @structure
    headb:
        LDA $6C00,Y
        STA ${STAGE:04X},Y
        INY
        CPY #$20
        BNE @headb
    structure:
        LDA ${STAGE:04X}
        CMP #$A5
        BNE @invalid
        LDA ${STAGE+1:04X}
        CMP #$57
        BNE @invalid
        LDA ${STAGE+2:04X}
        CMP #$57
        BNE @invalid
        LDA ${STAGE+3:04X}
        CMP #$33
        BNE @invalid
        LDA ${STAGE+4:04X}
        CMP #$53
        BNE @invalid
        LDA ${STAGE+13:04X}
        BNE @invalid
        LDA ${STAGE+12:04X}
        CMP #$E0
        BCS @invalid
        CLC
        ADC #$20
        STA ${END:04X}
        CPY ${END:04X}
        BEQ @crcinit
        LDX ${SLOT:04X}
        BNE @bodyb
    bodya:
        LDA $6000,Y
        STA ${STAGE:04X},Y
        INY
        CPY ${END:04X}
        BNE @bodya
        JMP @crcinit
    bodyb:
        LDA $6C00,Y
        STA ${STAGE:04X},Y
        INY
        CPY ${END:04X}
        BNE @bodyb
        JMP @crcinit
    invalid:
        JMP @bad
    crcinit:
        LDA #$FF
        STA ${CRC0:04X}
        STA ${CRC1:04X}
        STA ${CRC2:04X}
        STA ${CRC3:04X}
        LDY #$01
    head:
        LDA ${STAGE:04X},Y
        JSR @crcbyte
        INY
        CPY #$0E
        BNE @head
        LDY #$12
    body:
        LDA ${STAGE:04X},Y
        JSR @crcbyte
        INY
        CPY ${END:04X}
        BNE @body
        LDX #$03
    crccompare:
        LDA ${CRC0:04X},X
        EOR #$FF
        CMP ${STAGE+14:04X},X
        BNE @bad
        DEX
        BPL @crccompare
        LDA ${STAGE+5:04X}
        CMP #$01
        BNE @future
        LDA ${STAGE+7:04X}
        BNE @bad
        LDA ${STAGE+6:04X}
        CMP #$01
        BEQ @save
        CMP #$02
        BNE @bad
        LDA ${STAGE+12:04X}
        BEQ @reserved
        BNE @bad
    save:
        LDA ${STAGE+12:04X}
        BEQ @bad
    reserved:
        LDY #$12
    reservedloop:
        LDA ${STAGE:04X},Y
        BNE @bad
        INY
        CPY #$20
        BNE @reservedloop
        LDA #$00
        RTS
    future:
        LDA #$02
        RTS
    bad:
        LDA #$01
        RTS
    crcbyte:
        EOR ${CRC0:04X}
        STA ${CRC0:04X}
        LDX #$08
    bit:
        LSR ${CRC3:04X}
        ROR ${CRC2:04X}
        ROR ${CRC1:04X}
        ROR ${CRC0:04X}
        BCC @nextbit
        LDA ${CRC0:04X}
        EOR #$20
        STA ${CRC0:04X}
        LDA ${CRC1:04X}
        EOR #$83
        STA ${CRC1:04X}
        LDA ${CRC2:04X}
        EOR #$B8
        STA ${CRC2:04X}
        LDA ${CRC3:04X}
        EOR #$ED
        STA ${CRC3:04X}
    nextbit:
        DEX
        BNE @bit
        RTS
    ''')
