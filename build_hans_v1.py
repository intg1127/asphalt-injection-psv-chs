# -*- coding: utf-8 -*-
"""Build the first Simplified Chinese patch (Noto Sans SC + rebuilt BAR)."""
import hashlib
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "_pydeps"))
sys.path.insert(0, ROOT)

import opencc
from fontTools import subset
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

import bar_native

NOTO_VF = r"C:\Windows\Fonts\NotoSansSC-VF.ttf"

MAINLAND_REPLACEMENTS = [
    ("帐号", "账号"),
    ("多人连线", "多人联机"),
    ("连线", "连接"),
    ("线上", "在线"),
    ("登入", "登录"),
    ("登出", "退出登录"),
    ("使用者名称", "用户名"),
    ("使用者", "用户"),
    ("伺服器", "服务器"),
    ("选单", "菜单"),
    ("预设", "默认"),
    ("资讯", "信息"),
    ("网路", "网络"),
    ("载入", "加载"),
    ("萤幕", "屏幕"),
    ("相片", "照片"),
    ("相簿", "相册"),
    ("讯息", "消息"),
    ("记忆卡", "存储卡"),
    ("设定", "设置"),
    ("滑杆", "滑块"),
    ("应用程式", "应用程序"),
    ("装置", "设备"),
    ("变速", "换挡"),
    ("喷射", "氮气"),
    ("雷克雅维克", "雷克雅未克"),
    ("蒙地卡罗", "蒙特卡洛"),
    ("纽奥良", "新奥尔良"),
    ("拿索", "拿骚"),
]


def main():
    original = open(os.path.join(ROOT, "dec", "data", "strings", "JP.bar"), "rb").read()
    hant = open(os.path.join(ROOT, "build", "JP.bar"), "rb").read()
    O = bar_native.read_bar(original)
    H = bar_native.read_bar(hant)
    cc = opencc.OpenCC("t2s")
    hans = [[x[0] for x in pool] for pool in O]
    changed = 0
    texts = []
    for pi, (opool, hpool) in enumerate(zip(O, H)):
        for si, (a, b) in enumerate(zip(opool, hpool)):
            old, h = a[0], b[0]
            if old == h:
                continue
            s = cc.convert(h)
            for src, dst in MAINLAND_REPLACEMENTS:
                s = s.replace(src, dst)
            # Only the two control labels mean gear changes.  A blanket
            # replacement of 升速 would corrupt 提升速度 in the tips.
            if h == "降速":
                s = "降挡"
            elif h == "升速":
                s = "升挡"
            hans[pi][si] = s
            changed += 1
            texts.append(s)
            if s.count("\n") != old.count("\n"):
                raise SystemExit("newline mismatch at pool %d[%d]" % (pi, si))
            if sorted(re.findall(r"%(?:[0-9]+|\d+|[sdif%])", s)) != sorted(re.findall(r"%(?:[0-9]+|\d+|[sdif%])", old)):
                raise SystemExit("placeholder mismatch at pool %d[%d]" % (pi, si))
    print("converted translated strings:", changed)
    print("unique resulting codepoints:", len(set("".join(texts))))

    allchars = set("".join("".join(pool) for pool in hans))
    allchars = {c for c in allchars if c not in "\r\n\t"}
    vf = TTFont(NOTO_VF)
    vcmap = vf.getBestCmap()
    missing = sorted(c for c in allchars if ord(c) not in vcmap)
    print("Noto VF glyph coverage: missing", len(missing), repr("".join(missing)[:80]))
    if missing:
        raise SystemExit(1)
    # Instantiate a static SemiBold face (weight 600).  The original game font
    # was Fontworks NewRodin ProN DB (OS/2 weight 600).  Static TrueType is
    # required because the 2012 renderer is not expected to handle variable
    # fonts.
    static = instantiateVariableFont(vf, {"wght": 600}, inplace=True)
    build_dir = os.path.join(ROOT, "build_hans")
    os.makedirs(build_dir, exist_ok=True)
    full_ttf = os.path.join(build_dir, "AsphaltInjection-full.ttf")
    static.save(full_ttf)
    print("full static TTF bytes:", os.path.getsize(full_ttf))

    # Subset to exactly the codepoints used by the final string table plus a
    # tiny safety set for missing-value UI and ordinary Latin input.
    unicodes = {ord(c) for c in allchars}
    unicodes.update(range(0x20, 0x7F))
    unicodes.update([0xA0, 0xAE, 0x2122, 0x3000])
    f = TTFont(full_ttf)
    options = subset.Options()
    options.hinting = True
    options.layout_features = []
    options.name_IDs = ["*"]
    options.name_languages = ["*"]
    options.notdef_outline = True
    options.recalc_timestamp = False
    options.drop_tables += ["BASE", "STAT", "HVAR", "MVAR", "gvar", "fvar", "avar"]
    sub = subset.Subsetter(options=options)
    sub.populate(unicodes=unicodes)
    sub.subset(f)

    # The Japanese game font is drawn at roughly half-em and sits well above
    # the baseline: CJK advance 501, bbox about y=155..627 for a 1000 upem.
    # Noto Sans SC is a normal full-em font (advance 1000, y=-87..855).  Scale
    # the outlines to 50% and raise them 205 units so the baseline, line
    # height and horizontal advances stay close to the original UI layout.
    old_glyphs = f.getGlyphSet()
    new_glyphs = {}
    for glyph_name in f.getGlyphOrder():
        pen = TTGlyphPen(None)
        old_glyphs[glyph_name].draw(TransformPen(pen, (0.5, 0, 0, 0.5, 0, 205)))
        new_glyphs[glyph_name] = pen.glyph()
    f["glyf"].glyphs = new_glyphs
    hmtx = f["hmtx"]
    for glyph_name in f.getGlyphOrder():
        old_adv, _old_lsb = hmtx.metrics[glyph_name]
        g = f["glyf"][glyph_name]
        new_lsb = getattr(g, "xMin", 0) if g.numberOfContours != 0 else 0
        hmtx.metrics[glyph_name] = (round(old_adv * 0.5), new_lsb)
    f["hhea"].ascent = 880
    f["hhea"].descent = -120
    f["hhea"].lineGap = 1000
    os2 = f["OS/2"]
    os2.sTypoAscender = 880
    os2.sTypoDescender = -120
    os2.sTypoLineGap = 1000
    os2.usWinAscent = 1238
    os2.usWinDescent = 310
    for tag in ("GPOS", "GSUB", "GDEF", "vhea", "vmtx", "VORG"):
        if tag in f:
            del f[tag]
    font_path = os.path.join(build_dir, "AsphaltInjection.ttf")
    f.save(font_path)
    f.close()
    print("subset font bytes:", os.path.getsize(font_path))
    checkfont = TTFont(font_path)
    cc_map = checkfont.getBestCmap()
    miss2 = sorted(c for c in allchars if ord(c) not in cc_map)
    print("subset glyphs:", checkfont["maxp"].numGlyphs, "cmap:", len(cc_map), "missing final strings:", len(miss2))
    print("tables:", ",".join(checkfont.keys()))
    if miss2:
        raise SystemExit("subset missing chars " + repr("".join(miss2)[:80]))
    checkfont.close()

    rebuilt = bar_native.build_bar(hans)
    check = bar_native.read_bar(rebuilt)
    if [[x[0] for x in p] for p in check] != hans:
        raise SystemExit("BAR roundtrip failed")
    bar_path = os.path.join(build_dir, "JP.bar")
    open(bar_path, "wb").write(rebuilt)
    print("BAR bytes:", len(rebuilt), "sha256:", hashlib.sha256(rebuilt).hexdigest())
    print("font sha256:", hashlib.sha256(open(font_path, "rb").read()).hexdigest())

    # Sampling for quick review.
    print("\n--- review samples ---")
    for pi, si in [(2, 4), (2, 5), (2, 174), (2, 244), (2, 245), (4, 1), (5, 13), (5, 22), (6, 116), (6, 118), (12, 84), (14, 59)]:
        print("%d[%d] %r" % (pi, si, hans[pi][si][:220]))

    out_root = r"G:\下载\沥青都市：喷射"
    patch_root = os.path.join(out_root, "rePatch", "PCSG00012")
    if os.path.isdir(patch_root):
        # Only replace our generated title subtree; leave anything else in the
        # user's organized game folder untouched.
        shutil.rmtree(patch_root)
    data_dir = os.path.join(out_root, "rePatch", "PCSG00012", "data")
    os.makedirs(os.path.join(data_dir, "strings"), exist_ok=True)
    os.makedirs(os.path.join(data_dir, "fonts"), exist_ok=True)
    shutil.copy2(bar_path, os.path.join(data_dir, "strings", "JP.bar"))
    shutil.copy2(font_path, os.path.join(data_dir, "fonts", "AsphaltInjection.ttf"))
    with open(os.path.join(out_root, "说明.txt"), "w", encoding="utf-8-sig") as out:
        out.write(
            "《沥青都市：喷射》简体中文版 v1.0（日版 PCSG00012）\n\n"
            "来源：日版正版卡带自导出。\n"
            "内容：\n"
            "  data/strings/JP.bar —— 简体中文文本（完整重建）\n"
            "  data/fonts/AsphaltInjection.ttf —— 基于 Noto Sans SC 制作的静态 TrueType 子集字体\n\n"
            "安装：将 rePatch 文件夹合并到记忆卡根目录：\n"
            "  ux0:rePatch/PCSG00012/data/strings/JP.bar\n"
            "  ux0:rePatch/PCSG00012/data/fonts/AsphaltInjection.ttf\n"
            "完全退出游戏后重新启动。\n\n"
            "回退到原日版：删除 ux0:rePatch/PCSG00012。\n"
            "回退到繁体版：用存档的繁体 JP.bar 覆盖，并删除本补丁新增的字体覆盖文件。\n"
            "繁体 v1.2 存档位于工作区 psv\01_汉化项目\\沥青都市喷射_PCSG00012\\archive\\zh_Hant_v1.2，\n"
            "存档 zip 也在该目录（沥青都市喷射_繁中完整版_v1.2.zip）。\n"
        )
    print("package:", out_root)


if __name__ == "__main__":
    main()
