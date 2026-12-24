import os
import struct
import sys
import zlib

ROOT = os.path.dirname(os.path.abspath(__file__))


def read_entry(data, entry, zlengths):
    zindex, length, offset = entry
    out = bytearray()
    pos = offset
    for z in zlengths[zindex:]:
        if len(out) >= length:
            break
        take = 65536 if z == 0 else z
        chunk = data[pos:pos + take]
        pos += take
        try:
            out.extend(zlib.decompress(chunk))
        except zlib.error:
            out.extend(chunk)
    if len(out) < length:
        raise ValueError("truncated entry")
    return bytes(out[:length])


def main(path, outdir):
    data = open(path, "rb").read()
    if data[:4] != b"PSAR" or data[4:8] != b"\x00\x01\x00\x04" or data[8:12] != b"zlib":
        raise ValueError("not a PSARC 1.4 zlib archive")
    header_size, entry_size, count, block_size, flags = struct.unpack_from(">5I", data, 12)
    if entry_size != 30 or block_size != 65536 or flags not in (0, 1, 4):
        raise ValueError("unexpected PSARC parameters")
    entries = []
    for i in range(count):
        r = data[32 + i * entry_size:32 + (i + 1) * entry_size]
        zindex = struct.unpack_from(">I", r, 16)[0]
        length = int.from_bytes(r[20:25], "big")
        offset = int.from_bytes(r[25:30], "big")
        entries.append((zindex, length, offset))
    ztable = data[32 + count * entry_size:header_size]
    zlengths = [int.from_bytes(ztable[i:i + 2], "big") for i in range(0, len(ztable), 2)]
    manifest = read_entry(data, entries[0], zlengths).decode("utf-8").splitlines()
    if len(manifest) != count - 1:
        raise ValueError("manifest count mismatch")
    os.makedirs(outdir, exist_ok=True)
    for name, entry in zip(manifest, entries[1:]):
        payload = read_entry(data, entry, zlengths)
        safe = name.replace("\\", "/")
        if ".." in safe.split("/") or safe.startswith("/"):
            raise ValueError("unsafe name")
        target = os.path.join(outdir, *safe.split("/"))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        open(target, "wb").write(payload)
        print("%-34s %8d" % (name, len(payload)))


if __name__ == "__main__":
    source = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "dec", "data", "SWF.psarc")
    dest = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "extracted", "SWF")
    main(source, dest)
