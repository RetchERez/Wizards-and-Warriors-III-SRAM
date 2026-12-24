from pathlib import Path
from hashlib import sha256
from zlib import crc32
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_axrom_save_n import build,PRG_SHA
from bps_delta import create,apply
HEADERS={'NES2':bytes.fromhex('4e45531a100070082000000700000001'),'iNES':bytes.fromhex('4e45531a100070000000000000000000')}
original=Path(sys.argv[1]).read_bytes();out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
assert len(original)==262160 and original[:16] in HEADERS.values() and sha256(original[16:]).hexdigest()==PRG_SHA
canonical=HEADERS['NES2']+original[16:];target,_=build(canonical)
assert crc32(target)==0x0B128424 and sha256(target).hexdigest()=='801fa32b662e0e6a818df3e767598a9a770800ac0a51ad8d82d26f36963fb1b1'
for flavor,h in HEADERS.items():
    source=h+original[16:];patch=create(source,target,('WW3 SRAM v1.0 '+flavor).encode());assert apply(source,patch)==target
    path=out/f'Wizards_and_Warriors_III_SRAM_v1.0_{flavor}.bps';path.write_bytes(patch)
    print(path.name,f'base CRC32 {crc32(source):08X}, target {crc32(target):08X}, patch bytes {len(patch)}')



