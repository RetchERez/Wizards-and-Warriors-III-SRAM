#!/usr/bin/env python3
"""Original host-side reference model of a proposed 8 KiB save journal.

This exercises only byte records, not NES emulation or game integration. Payload
is intentionally opaque pending verified RAM mapping. No copyrighted data.
"""
from dataclasses import dataclass
import struct
import zlib

RAM_SIZE = 8192
SLOT_SIZE = 3072
BASES = (0, SLOT_SIZE)
HEADER = 32
MAX_PAYLOAD = SLOT_SIZE - HEADER
MAGIC = b'WW3S'
VERSION = 1
COMMITTED = 0xA5
INVALID = 0
SAVE = 1
TOMBSTONE = 2
MASK = 0xFFFFFFFF


@dataclass(frozen=True)
class Record:
    slot: int
    version: int
    kind: int
    sequence: int
    payload: bytes


class AmbiguousJournal(ValueError):
    pass


class UnsupportedRecord(ValueError):
    pass


def encode(sequence, payload, kind=SAVE, version=VERSION):
    payload = bytes(payload)
    if kind not in (SAVE, TOMBSTONE):
        raise ValueError('Invalid kind')
    if (kind == TOMBSTONE and payload) or (kind == SAVE and not payload):
        raise ValueError('Invalid payload for record kind')
    if len(payload) > MAX_PAYLOAD:
        raise ValueError('Payload too large')
    head = bytearray(HEADER)
    head[0] = COMMITTED
    head[1:5] = MAGIC
    struct.pack_into('<BBBIH', head, 5, version, kind, 0, sequence & MASK, len(payload))
    # CRC covers every metadata byte except mutable commit and the CRC itself.
    crc = zlib.crc32(head[1:14] + head[18:32] + payload)
    struct.pack_into('<I', head, 14, crc)
    return bytes(head) + payload


def decode(data, slot, *, require_commit=True):
    if len(data) != RAM_SIZE:
        raise ValueError('Expected exactly 8192 bytes of SRAM')
    if slot not in (0, 1):
        raise ValueError('Invalid slot')
    base = BASES[slot]
    head = data[base:base+HEADER]
    if (require_commit and head[0] != COMMITTED) or head[1:5] != MAGIC:
        return None
    version, kind, flags, seq, length = struct.unpack_from('<BBBIH', head, 5)
    if length > MAX_PAYLOAD:
        return None
    payload = bytes(data[base+HEADER:base+HEADER+length])
    actual = zlib.crc32(head[1:14] + head[18:32] + payload)
    if actual != struct.unpack_from('<I', head, 14)[0]:
        return None
    # Preserve structurally trusted future records so old code can't silently
    # fall back to and overwrite an older compatible record.
    if version == VERSION and (flags or any(head[18:32]) or
       kind not in (SAVE, TOMBSTONE) or (kind == SAVE and not payload) or
       (kind == TOMBSTONE and payload)):
        return None
    return Record(slot, version, kind, seq, payload)


def newest(data):
    records = [r for r in (decode(data, 0), decode(data, 1)) if r is not None]
    if len(records) < 2:
        return records[0] if records else None
    a, b = records
    diff = (a.sequence - b.sequence) & MASK
    if diff == 0 or diff == 0x80000000:
        if diff == 0 and (a.version, a.kind, a.payload) == (b.version, b.kind, b.payload):
            return a
        raise AmbiguousJournal('Sequence order is ambiguous; refuse to write')
    return a if diff < 0x80000000 else b


def load(data):
    record = newest(data)
    if record and record.version != VERSION:
        raise UnsupportedRecord('Newest valid record uses an unsupported version')
    return record.payload if record and record.kind == SAVE else None


def operation(data, payload=b'', kind=SAVE):
    """Produce ordered byte writes; the last byte commits the new record."""
    current = newest(data)
    if current and current.version != VERSION:
        raise UnsupportedRecord('Refusing to overwrite a future save')
    slot = 1-current.slot if current else 0
    seq = (current.sequence+1) & MASK if current else 0
    raw = encode(seq, payload, kind)
    base = BASES[slot]
    writes = [(base, INVALID)]
    writes += [(base+i, raw[i]) for i in range(1, len(raw))]
    writes.append((base, COMMITTED))
    return writes


def apply(data, writes, count=None):
    """Model reset/power loss after any individual byte write."""
    result = bytearray(data)
    if len(result) != RAM_SIZE:
        raise ValueError('Expected exactly 8192 bytes of SRAM')
    for address, value in writes[:count]:
        result[address] = value
    return bytes(result)


def verified_commit(data, payload=b'', kind=SAVE):
    """Reference normal commit with read-back before final marker."""
    writes = operation(data, payload, kind)
    staging = apply(data, writes, len(writes)-1)
    slot = BASES.index(writes[0][0])
    candidate = decode(staging, slot, require_commit=False)
    if not candidate or candidate.payload != bytes(payload) or candidate.kind != kind:
        raise IOError('Read-back validation failed; commit remains invalid')
    result = apply(staging, writes[-1:])
    if newest(result) != candidate:
        raise IOError('Commit verification failed')
    return result


def verified_clear(data):
    """Commit a tombstone, then replace the stale backup with a second one.

    After the first commit the old save is logically cleared. After both commits,
    corruption of either single tombstone cannot resurrect the old save.
    """
    return verified_commit(verified_commit(data, b'', TOMBSTONE), b'', TOMBSTONE)
