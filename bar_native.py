# -*- coding: utf-8 -*-
"""Complete reader/writer for the Asphalt Injection (Vita) .bar text table.

There are 16 strings pools.  Pool 0 has a u16 start-offset table; pools 1..15
each have u32 count + (count-1) u16 start offsets.  The fixed 68-byte header
stores the string-data byte length of pool 0 and each of pools 1..15.
"""
import struct


def _read_pool(data, starts, base, end):
    items = []
    for off in starts:
        s = base + off
        if not (base <= s < end):
            raise ValueError("offset out of range")
        e = data.index(b"\x00", s, end)
        items.append((data[s:e].decode("utf-8"), s, e - s + 1))
    return items


def read_bar(data):
    version = struct.unpack_from("<H", data, 0)[0]
    if version != 16:
        raise ValueError("unsupported BAR version %d" % version)
    primary_bytes = struct.unpack_from("<H", data, 2)[0]
    sizes = list(struct.unpack_from("<15I", data, 6)[0:15])
    c0 = struct.unpack_from("<H", data, 66)[0]
    offs = struct.unpack_from("<%dH" % c0, data, 68)
    base = 68 + 2 * c0
    end = base + primary_bytes
    pools = [_read_pool(data, offs, base, end)]
    if any(o >= primary_bytes for o in offs):
        raise ValueError("primary offsets out of bounds")
    pos = end
    for pi, nbytes in enumerate(sizes, start=1):
        count = struct.unpack_from("<I", data, pos)[0]
        base = pos + 4 + 2 * (count - 1)
        end = base + nbytes
        if end > len(data):
            raise ValueError("pool %d out of range" % pi)
        starts = [0] + list(struct.unpack_from("<%dH" % (count - 1), data, pos + 4))
        items = _read_pool(data, starts, base, end)
        # Verify exact contiguity to the declared end of the pool.
        q = base
        for text, _start, cap in items:
            q += cap
        if q != end:
            raise ValueError("pool %d does not terminate at declared size" % pi)
        pools.append(items)
        pos = end
    if pos != len(data):
        raise ValueError("trailing data after pool 15")
    return pools


def build_bar(pools, template=None):
    """Build a BAR from 16 lists of strings.  Counts stay equal to template."""
    if len(pools) != 16:
        raise ValueError("expected 16 pools")
    for pi, pool in enumerate(pools):
        if pi == 0 and len(pool) > 65535:
            raise ValueError("pool 0 count overflow")
        for s in pool:
            if "\x00" in s:
                raise ValueError("NUL in string")
    # Pool 0: fixed header first holds its byte length; append its offset table.
    p0 = [s.encode("utf-8") + b"\x00" for s in pools[0]]
    p0_starts = []
    cur = 0
    for raw in p0:
        p0_starts.append(cur)
        cur += len(raw)
    if cur > 0xFFFF or any(x > 0xFFFF for x in p0_starts):
        raise ValueError("pool 0 exceeds u16 offset range")
    sizes = []
    bodies = []
    for pi in range(1, 16):
        raws = [s.encode("utf-8") + b"\x00" for s in pools[pi]]
        starts = []
        cur = 0
        for raw in raws:
            starts.append(cur)
            cur += len(raw)
        if cur > 0xFFFFFFFF or any(x > 0xFFFF for x in starts[1:]):
            raise ValueError("pool %d exceeds offset range" % pi)
        sizes.append(cur)
        body = struct.pack("<I", len(raws))
        if len(raws) > 1:
            body += struct.pack("<%dH" % (len(raws) - 1), *starts[1:])
        body += b"".join(raws)
        bodies.append(body)
    header = bytearray()
    header += struct.pack("<HHH", 16, sum(len(x) for x in p0), 0)
    header += struct.pack("<15I", *sizes)
    header += struct.pack("<H", len(p0))
    if len(header) != 68:
        raise AssertionError("header size")
    return bytes(header) + struct.pack("<%dH" % len(p0), *p0_starts) + b"".join(p0) + b"".join(bodies)
