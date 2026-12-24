"""Reader and in-place editor for Asphalt Injection's .bar string tables.

The patch path deliberately preserves every byte outside each string slot.  A
translation may therefore be shorter (or equal in UTF-8 byte length), but not
longer.  Extra bytes in the original NUL-terminated slot are filled with NULs;
the game's offset tables still point to the same string starts.
"""
import struct


def read_bar(data):
    version, lookup_len = struct.unpack_from("<HH", data, 0)
    lookup_start = 66
    # The first pool starts immediately after the fixed header and the lookup
    # table.  The table's position and size are validated against the pools.
    data_start = 68 + 2 * lookup_len
    end = data.index(b"TRIAL VERSION\x00", data_start) + len(b"TRIAL VERSION\x00")
    starts = []
    pos = data_start
    while pos < end:
        e = data.index(b"\x00", pos)
        starts.append(pos)
        pos = e + 1
    groups = [(starts, data_start, end)]
    pos = end
    while pos < len(data):
        count = struct.unpack_from("<I", data, pos)[0]
        base = pos + 4 + 2 * (count - 1)
        offsets = struct.unpack_from("<%dH" % (count - 1), data, pos + 4)
        q = base
        starts = []
        for _ in range(count):
            starts.append(q)
            q = data.index(b"\x00", q) + 1
        expected = [starts[i] - base for i in range(1, len(starts))]
        if list(offsets) != expected:
            raise ValueError("unexpected subgroup layout at offset 0x%x" % pos)
        groups.append((starts, base, q))
        pos = q
    result = []
    for starts, _base, _end in groups:
        items = []
        for start in starts:
            e = data.index(b"\x00", start)
            raw = data[start:e]
            items.append((raw.decode("utf-8"), start, len(raw) + 1))
        result.append(items)
    return result


def apply_patch(data, replacements):
    """Apply {(group_index, string_index): replacement_text} in place."""
    groups = read_bar(data)
    out = bytearray(data)
    for (gi, si), text in replacements.items():
        old, start, capacity = groups[gi][si]
        if text == old:
            continue
        encoded = text.encode("utf-8")
        if len(encoded) + 1 > capacity:
            raise ValueError(
                "translation too long: g%d[%d] %r -> %r needs %d bytes incl NUL, capacity %d"
                % (gi, si, old, text, len(encoded) + 1, capacity)
            )
        if b"\x00" in encoded:
            raise ValueError("NULL inside replacement")
        out[start:start + capacity] = encoded + b"\x00" * (capacity - len(encoded))
    return bytes(out), groups


def verify_patch(original, patched, replacements):
    groups = read_bar(original)
    if len(original) != len(patched):
        raise ValueError("size changed")
    covered = [False] * len(original)
    for gi, group in enumerate(groups):
        for si, (old, start, capacity) in enumerate(group):
            expected = replacements.get((gi, si), old)
            actual = patched[start:patched.index(b"\x00", start)].decode("utf-8")
            if actual != expected:
                raise ValueError("mismatch g%d[%d]: %r != %r" % (gi, si, actual, expected))
            for p in range(start, start + capacity):
                covered[p] = True
            if expected == old:
                if patched[start:start + capacity] != original[start:start + capacity]:
                    raise ValueError("untouched string bytes changed")
    for p, same in enumerate(covered):
        if not same and patched[p] != original[p]:
            raise ValueError("non-string byte changed at 0x%x" % p)
    return True
