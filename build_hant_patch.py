# -*- coding: utf-8 -*-
"""Validate the Traditional Chinese alpha and build override files."""
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "_pydeps"))
from fontTools.ttLib import TTFont

import bar_format
from translations_zh_Hant import ZH_HANT
from translations_zh_Hant_rest import ZH_REST
from translations_zh_Hant_g10 import ZH_G10

for _gi, _items in ZH_REST.items():
    ZH_HANT.setdefault(_gi, {}).update(_items)
ZH_HANT.setdefault(10, {}).update(ZH_G10)


def main():
    strings_dir = os.path.join(ROOT, "dec", "data", "strings")
    font_dir = os.path.join(ROOT, "dec", "data", "fonts")
    original_path = os.path.join(strings_dir, "JP.bar")
    original = open(original_path, "rb").read()
    font = TTFont(os.path.join(font_dir, "AsphaltInjection.ttf"), lazy=True)
    cmap = font.getBestCmap()

    repl = {}
    errors = []
    changed_chars = set()
    for gi, items in sorted(ZH_HANT.items()):
        for si, new in sorted(items.items()):
            repl[(gi, si)] = new
    groups = bar_format.read_bar(original)
    placeholder = re.compile(r"%(?:[0-9]+|\d+|[sdif%])")
    for (gi, si), new in sorted(repl.items()):
        old, start, cap = groups[gi][si]
        raw = new.encode("utf-8")
        if len(raw) + 1 > cap:
            errors.append("LONG   g%d[%d] %r -> %r (%d+1 > %d)" % (gi, si, old, new, len(raw), cap))
        missing = sorted(set(c for c in new if c not in "\n\r\t" and ord(c) not in cmap))
        if missing:
            errors.append("GLYPH  g%d[%d] missing %r in %r" % (gi, si, "".join(missing), new))
        if sorted(placeholder.findall(old)) != sorted(placeholder.findall(new)):
            errors.append("FORMAT g%d[%d] %r -> %r" % (gi, si, old, new))
        if old.count("\n") != new.count("\n"):
            errors.append("LINES  g%d[%d] %r -> %r" % (gi, si, old, new))
        changed_chars.update(set(new) - set(old))
    print("replacement entries:", len(repl))
    print("changed codepoints:", len(changed_chars))
    if errors:
        print("\n".join(errors))
        raise SystemExit(1)
    patched, _ = bar_format.apply_patch(original, repl)
    bar_format.verify_patch(original, patched, repl)
    print("VALID: all glyphs present, all slots fit, placeholders/newlines preserved")

    build = os.path.join(ROOT, "build")
    os.makedirs(build, exist_ok=True)
    patched_path = os.path.join(build, "JP.bar")
    open(patched_path, "wb").write(patched)
    print("patched bytes:", len(patched), "changed bytes:", sum(a != b for a, b in zip(original, patched)))

    # Handheld test package.  Only JP.bar is overridden in this first alpha;
    # the original Japanese TTF remains in place because every replacement
    # uses a glyph already present there.
    out_root = r"G:\下载\沥青都市：喷射\存档\繁中_v0.2_旧版"
    shutil.rmtree(out_root, ignore_errors=True)
    target_dir = os.path.join(out_root, "rePatch", "PCSG00012", "data", "strings")
    os.makedirs(target_dir, exist_ok=True)
    shutil.copy2(patched_path, os.path.join(target_dir, "JP.bar"))
    with open(os.path.join(out_root, "说明.txt"), "w", encoding="utf-8-sig") as f:
        f.write(
            "《沥青都市：喷射》繁體中文版 v1.0（日版原字庫版）\n\n"
            "來源：日版 PCSG00012 卡帶自導出。\n"
            "內容：僅替換 data/strings/JP.bar，使用日版原字庫。\n"
            "翻譯範圍：主選單、全部選項頁、賽事模式、HUD 與結算、多人連線、\n"
            "全部 Asphalt 學院教學、車輛／改裝資料、生涯提示、系統訊息、\n"
            "獎盃條件、聯賽及可容納的賽道名稱。\n"
            "保留原文：車廠／車款名、製作人員姓名與商標法律文字、單位，\n"
            "以及因原始槽位過短而無法放入中文的極短英文標籤。\n\n"
            "安裝（真機 rePatch）：\n"
            "把本目錄的 rePatch 資料夾合併到 ux0 根目錄，使檔案位於\n"
            "ux0:rePatch/PCSG00012/data/strings/JP.bar\n"
            "確認 NoNpDrm/rePatch 已運作，完全退出遊戲後重新啟動。\n"
            "移除 ux0:rePatch/PCSG00012 即回到日文原版。\n\n"
            "已知限制：\n"
            "這是使用日文字庫的繁體字版；部分字是日文字形寫法，非台灣標準字形。\n"
            "日文字庫缺「氮」等字，本版以噴射／加速等詞代替。\n"
            "已在 Vita3K v0.2.1 回歸驗證；真機請測試完整文本與各畫面。\n"
            "若個別標籤截字或仍為日文，請回報是哪個畫面。\n"
        )
    open(os.path.join(out_root, "原文备份.txt"), "w", encoding="utf-8").write(
        "原始日版檔案位於匯出目錄：\nG:\\下载\\日版卡带导出\\PCSG00012\\data\\strings\\JP.bar\n"
        "工作區解密副本：psv\01_汉化项目\\沥青都市喷射_PCSG00012\\dec\\data\\strings\\JP.bar\n"
    )
    print("package:", out_root)


if __name__ == "__main__":
    main()
