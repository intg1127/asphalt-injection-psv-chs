import json
import os
import re
import struct
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
STRINGS = os.path.join(ROOT, "dec", "data", "strings")
CJK = re.compile(r"[\u4e00-\u9fff]")
KANA = re.compile(r"[\u3040-\u30ff]")


def parse_bar(path):
    b = open(path, "rb").read()
    version, lookup_len = struct.unpack_from("<HH", b, 0)
    header_values = struct.unpack_from("<15I", b, 6)
    table_off = struct.unpack_from("<I", b, 66)[0]
    data_start = table_off + 2 * lookup_len
    start = data_start
    end = b.index(b"TRIAL VERSION\x00", start) + len(b"TRIAL VERSION\x00")
    first = b[start:end].split(b"\x00")[:-1]
    groups = [list(s.decode("utf-8") for s in first)]
    pos = end
    while pos < len(b):
        count = struct.unpack_from("<I", b, pos)[0]
        offsets = struct.unpack_from("<%dH" % (count - 1), b, pos + 4)
        base = pos + 4 + 2 * (count - 1)
        strings = []
        q = base
        for _ in range(count):
            e = b.index(b"\x00", q)
            strings.append(b[q:e].decode("utf-8"))
            q = e + 1
        # Every stored offset marks the start of one of strings 2..N.
        starts = []
        z = base
        for s in strings:
            starts.append(z)
            z += len(s.encode("utf-8")) + 1
        probe = [starts[i + 1] - base for i in range(len(starts) - 1)]
        if list(offsets) != probe:
            raise ValueError("offset mismatch at group starting at 0x%x" % pos)
        groups.append(strings)
        pos = q
    if pos != len(b):
        raise ValueError("not at EOF")
    return {
        "version": version,
        "lookup_len": lookup_len,
        "header_values": header_values,
        "groups": groups,
    }


def main():
    out = {}
    for fname in ("JP.bar", "EN-SCEA.bar", "EN-SCEE.bar"):
        path = os.path.join(STRINGS, fname)
        parsed = parse_bar(path)
        groups = parsed["groups"]
        strings = [s for g in groups for s in g]
        nonempty = [s for s in strings if s]
        cjk = sum(len(CJK.findall(s)) for s in strings)
        kana = sum(len(KANA.findall(s)) for s in strings)
        latin = sum(sum(("A" <= c <= "Z") or ("a" <= c <= "z") for c in s) for s in strings)
        placeholders = {}
        for pat in (r"%[sdif%]", r"\\n", r"<[^>]+>", r"\[[^\]]+\]", r"\{[^}]+\}"):
            placeholders[pat] = sum(1 for s in strings if re.search(pat, s))
        print("%-13s strings=%4d nonempty=%4d groups=%2d CJK=%5d kana=%5d latin=%5d bytes=%6d" % (
            fname, len(strings), len(nonempty), len(groups), cjk, kana, latin, os.path.getsize(path)))
        print("   group sizes:", [len(g) for g in groups])
        print("   pattern hits:", placeholders)
        out[fname] = {
            "version": parsed["version"],
            "lookup_len": parsed["lookup_len"],
            "header_values": parsed["header_values"],
            "groups": groups,
        }
    with open(os.path.join(ROOT, "bar_strings.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    jp = out["JP.bar"]["groups"]
    print("\nJP strings (selected):")
    seen = set()
    for gi, group in enumerate(jp):
        for s in group:
            if s and s not in seen and KANA.search(s) and not s.startswith("http"):
                seen.add(s)
                print("  [g%d] %s" % (gi, s[:160]))
                if len(seen) >= 45:
                    break
        if len(seen) >= 45:
            break


if __name__ == "__main__":
    main()
