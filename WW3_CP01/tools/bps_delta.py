"""Minimal BPS1 source-read/target-read patch encoder and strict verifier.
No game data embedded in this tool; output contains only patch delta.
"""
from pathlib import Path
from struct import pack,unpack
from zlib import crc32
import sys

def varint(n):
    assert n>=0;out=bytearray()
    while True:
        x=n&127;n>>=7
        if n==0:out.append(x|128);return bytes(out)
        out.append(x);n-=1

def readnum(p,i):
    n=0;shift=1
    while True:
        v=p[i];i+=1;n+=(v&127)*shift
        if v&128:return n,i
        shift<<=7;n+=shift

def create(src,dst,metadata=b'WW3 SRAM CP01 EXPERIMENTAL MAPPER ONLY; NOT A SAVE PATCH'):
    p=bytearray(b'BPS1'+varint(len(src))+varint(len(dst))+varint(len(metadata))+metadata);i=0
    while i<len(dst):
        matched=i<len(src) and src[i]==dst[i];j=i+1
        while j<len(dst) and (j<len(src) and src[j]==dst[j])==matched:j+=1
        p+=varint(((j-i-1)<<2)|(0 if matched else 1))
        if not matched:p+=dst[i:j]
        i=j
    p+=pack('<II',crc32(src),crc32(dst));p+=pack('<I',crc32(p));return bytes(p)

def apply(src,p):
    assert p[:4]==b'BPS1';cs,ct,cp=unpack('<III',p[-12:]);assert crc32(src)==cs and crc32(p[:-4])==cp
    ns,i=readnum(p,4);nt,i=readnum(p,i);nm,i=readnum(p,i);assert ns==len(src);i+=nm;out=bytearray()
    while len(out)<nt:
        inst,i=readnum(p,i);mode=inst&3;n=(inst>>2)+1
        if mode==0:out+=src[len(out):len(out)+n]
        elif mode==1:out+=p[i:i+n];i+=n
        else:raise ValueError('unsupported action in minimal patch verifier')
    assert len(out)==nt and i==len(p)-12 and crc32(out)==ct;return bytes(out)

if __name__=='__main__':
    s,t,o=map(Path,sys.argv[1:]);assert len({s.resolve(),t.resolve(),o.resolve()})==3;src=s.read_bytes();dst=t.read_bytes();p=create(src,dst);assert apply(src,p)==dst;o.write_bytes(p);print('BPS bytes:',len(p),'source CRC:',f'{crc32(src):08X}','target CRC:',f'{crc32(dst):08X}','patch CRC:',f'{crc32(p):08X}')
