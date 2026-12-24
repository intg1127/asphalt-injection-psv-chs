import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "_pydeps"))
from fontTools.ttLib import TTFont


def main():
    path = os.path.join(ROOT, "dec", "data", "fonts", "AsphaltInjection.ttf")
    font = TTFont(path, lazy=True)
    print("tables:", ", ".join(font.keys()))
    print("glyphs:", font["maxp"].numGlyphs, "unitsPerEm:", font["head"].unitsPerEm)
    for rec in font["name"].names:
        if rec.nameID in (0, 1, 2, 3, 4, 5, 6, 8, 9, 11, 13):
            try:
                text = rec.toUnicode()
            except Exception:
                continue
            if len(text) > 220:
                text = text[:220] + "..."
            print("name", rec.nameID, rec.platformID, hex(rec.langID), repr(text))
    cmap = font.getBestCmap()
    values = set(cmap.values())
    print("cmap entries:", len(cmap), "distinct glyphs:", len(values))
    print("has glyph duplication:", len(values) < len(cmap))

    gb = set()
    for hi in range(0xB0, 0xF8):
        for lo in range(0xA1, 0xFF):
            try:
                gb.add(bytes([hi, lo]).decode("gb2312"))
            except UnicodeDecodeError:
                pass
    covered = [c for c in gb if ord(c) in cmap]
    print("GB2312 hanzi coverage: %d/%d = %.1f%%" % (len(covered), len(gb), 100 * len(covered) / len(gb)))

    probe = (
        "车龙个这说汉语汉化字体菜单车辆选择确定简体中文玩家赛道越野赛竞速赛"
        "氮气加速器改装车库设置退出返回开始暂停继续重新比赛速度时间排名积分记录"
        "职业生涯漂移腾空撞毁对手第一名冠军赛道自由模式淘汰赛限时赛生涯模式"
    )
    unique_probe = "".join(dict.fromkeys(probe))
    missing = "".join(c for c in unique_probe if ord(c) not in cmap)
    print("probe chars:", len(unique_probe), "missing:", len(missing), repr(missing))
    print("kana present:", sum(ord(c) in cmap for c in "あいうえおアイウエオ"), "/ 10")
    print("ASCII present:", sum(ord(c) in cmap for c in "ABCabc0123"), "/ 13")
    print(
        "hiragana:", sum(0x3040 <= cp <= 0x309F for cp in cmap),
        "katakana:", sum(0x30A0 <= cp <= 0x30FF for cp in cmap),
        "CJK Unified:", sum(0x4E00 <= cp <= 0x9FFF for cp in cmap),
    )
    print("has GDEF/GSUB/GPOS:", [t for t in ("GDEF", "GSUB", "GPOS") if t in font])
    for t in ("GSUB", "GPOS"):
        if t in font:
            f = font[t].table
            print(t, "lookup count:", len(f.LookupList.Lookup) if f.LookupList else 0)
    print("OS/2 weight:", font["OS/2"].usWeightClass)
    print("post format:", font["post"].formatType)
    font.close()


if __name__ == "__main__":
    main()
