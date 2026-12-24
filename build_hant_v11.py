# -*- coding: utf-8 -*-
"""Build the complete Traditional Chinese resource with native BAR rebuilding."""
import hashlib
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "_pydeps"))
from fontTools.ttLib import TTFont

import bar_native
from translations_zh_Hant import ZH_HANT as OLD_MAIN
from translations_zh_Hant_rest import ZH_REST as OLD_REST
from translations_zh_Hant_g10 import ZH_G10
from translations_zh_Hant_extra import ZH_EXTRA


def main():
    original_path = os.path.join(ROOT, "dec", "data", "strings", "JP.bar")
    original = open(original_path, "rb").read()
    parsed = bar_native.read_bar(original)
    pools = [[x[0] for x in pool] for pool in parsed]
    print("pool counts:", [len(x) for x in pools], "total:", sum(len(x) for x in pools))

    # Remap translations made against the early partial parser.  Pool 2's first
    # 85 entries were omitted by that parser, hence the +85 mapping.
    old_main = {g: dict(v) for g, v in OLD_MAIN.items()}
    for gi, items in OLD_REST.items():
        old_main.setdefault(gi, {}).update(items)
    old_main.setdefault(10, {}).update(ZH_G10)
    replacement = {}
    for gi, items in old_main.items():
        for si, new in items.items():
            if gi == 0:
                replacement[(2, 85 + si)] = new
            else:
                # Old groups 1..13 were native pools 3..15 (pools 0,1 and the
                # beginning of pool 2 were absent from the early parser).
                replacement[(gi + 2, si)] = new
    for pi, items in ZH_EXTRA.items():
        for si, new in items.items():
            replacement[(pi, si)] = new

    font = TTFont(os.path.join(ROOT, "dec", "data", "fonts", "AsphaltInjection.ttf"), lazy=True)
    cmap = font.getBestCmap()
    placeholder = re.compile(r"%(?:[0-9]+|\d+|[sdif%])")
    errors = []
    changed = 0
    newpools = [list(p) for p in pools]
    for (pi, si), new in sorted(replacement.items()):
        if not (0 <= pi < len(pools) and 0 <= si < len(pools[pi])):
            errors.append("BAD INDEX pool %d string %d" % (pi, si))
            continue
        old = pools[pi][si]
        if new == old:
            continue
        changed += 1
        newpools[pi][si] = new
        missing = sorted(set(c for c in new if c not in "\n\r\t" and ord(c) not in cmap))
        if missing:
            errors.append("GLYPH  pool %d[%d] missing %r in %r" % (pi, si, "".join(missing), new))
        if sorted(placeholder.findall(old)) != sorted(placeholder.findall(new)):
            errors.append("FORMAT pool %d[%d] %r -> %r" % (pi, si, old, new))
        if old.count("\n") != new.count("\n"):
            errors.append("LINES  pool %d[%d] %r -> %r" % (pi, si, old, new))
        if "\x00" in new:
            errors.append("NULL   pool %d[%d]" % (pi, si))
    print("planned entries:", len(replacement), "actually changed:", changed)
    if errors:
        print("\n".join(errors[:100]))
        print("errors:", len(errors))
        raise SystemExit(1)
    font.close()

    rebuilt = bar_native.build_bar(newpools)
    check = bar_native.read_bar(rebuilt)
    if [[x[0] for x in p] for p in check] != newpools:
        raise SystemExit("roundtrip verification failed")
    build = os.path.join(ROOT, "build")
    os.makedirs(build, exist_ok=True)
    patched_path = os.path.join(build, "JP.bar")
    open(patched_path, "wb").write(rebuilt)
    print("VALID: all glyphs present; placeholders/newlines preserved")
    print("original bytes:", len(original), "rebuilt bytes:", len(rebuilt))
    print("sha256:", hashlib.sha256(rebuilt).hexdigest())
    print("pool data sizes:", [sum(len(s.encode())+1 for s in p) for p in newpools])

    out_root = r"G:\下载\沥青都市：喷射\存档\繁中_v1.2"
    # Only replace our own generated output directory.
    if os.path.isdir(out_root):
        shutil.rmtree(out_root)
    target_dir = os.path.join(out_root, "rePatch", "PCSG00012", "data", "strings")
    os.makedirs(target_dir, exist_ok=True)
    shutil.copy2(patched_path, os.path.join(target_dir, "JP.bar"))
    with open(os.path.join(out_root, "说明.txt"), "w", encoding="utf-8-sig") as f:
        f.write(
            "《沥青都市：喷射》繁體中文版 v1.2（日版原字庫完整版）\n\n"
            "來源：日版 PCSG00012 卡帶自導出。\n"
            "內容：僅替換 data/strings/JP.bar，使用日版原字庫。\n"
            "v1.2 修正：完整重建 BAR，包含先前解析漏掉的獎盃條件／名稱、\n"
            "登入網路文字與主選單前段，並解除原始槽位長度限制；\n"
            "全部關卡名（含 REVERSE）與可按鈕／序數等短標籤已中文化。\n\n"
            "翻譯範圍：主選單、全部選項頁、賽事模式、HUD 與結算、多人連線、\n"
            "全部 Asphalt 學院教學、車輛／改裝資料、生涯提示、系統訊息、\n"
            "獎盃條件與名稱、聯賽及全部賽道名稱。\n"
            "保留原文：車廠／車款名、製作人員姓名與商標法律文字、單位，\n"
            "以及部分通用極短英文按鈕／序數標籤。\n\n"
            "安裝（真機 rePatch）：\n"
            "把本目錄的 rePatch 資料夾合併到 ux0 根目錄，使檔案位於\n"
            "ux0:rePatch/PCSG00012/data/strings/JP.bar\n"
            "確認 NoNpDrm/rePatch 已運作，完全退出遊戲後重新啟動。\n"
            "移除 ux0:rePatch/PCSG00012 即回到日文原版。\n\n"
            "已知限制：\n"
            "使用日文字庫，部分字是日文字形寫法，非台灣標準字形。\n"
            "日文字庫缺「氮」等字，本版以噴射／加速等詞代替。\n"
            "已在 Vita3K v0.2.1 驗證；真機請測試新增關卡名與長篇文本。\n"
        )
    open(os.path.join(out_root, "原文备份.txt"), "w", encoding="utf-8").write(
        "原始日版檔案位於匯出目錄：\nG:\\下载\\日版卡带导出\\PCSG00012\\data\\strings\\JP.bar\n"
        "工作區解密副本：psv\01_汉化项目\\沥青都市喷射_PCSG00012\\dec\\data\\strings\\JP.bar\n"
    )
    print("package:", out_root)


if __name__ == "__main__":
    main()
