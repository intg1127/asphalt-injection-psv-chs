# 《沥青都市：喷射》PS Vita 汉化工程（PCSG00012）

> 日版 PS Vita《アスファルト：インジェクション》（Gameloft，PCSG00012）的 **繁体中文 v1.2** 与 **简体中文 v1.0** 汉化工程：解析并重建 `.bar` 字符串池、制作简中专用字库，输出可直接用于 rePatch 的补丁文件。

非官方汉化，与 Gameloft / 原版权方无关。仓库只含**我们自己的脚本、译文表、字库与小型补丁成品**，不含任何游戏本体/版权资源。

## 成果

| 版本 | 文件 | 大小 | SHA-256 |
|---|---|---|---|
| 繁体 v1.2 | `build/JP.bar` | 53,365 B | `4402b26d6edcd8588fb58bea5e0697187017e6606f00a4f1624a2c692b9b8190` |
| 简体 v1.0 | `build_hans/JP.bar` | 53,335 B | `a57a9095dd7be01b5cde17f19e919afb77998a0f5358a582809fa85b5e63d235` |
| 简体 v1.0 字体 | `build_hans/AsphaltInjection.ttf` | 255,548 B | `fafd549ddfc611865aca21b15b292dd8ccaeb81be0cbc52bb42b47ebf1c783` |

- `JP.bar`：16 个字符串池、**1,632 条**字符串。繁体最终实际改动 **1,385 条**；未改的主要是车厂/车款名、人名、商标/法律声明、计量单位、`OK/N/A`、序数后缀等。
- **繁体 v1.2**：只替换 `data/strings/JP.bar`，使用日版原字库（不改 `eboot.bin`/SWF/原字体）。
- **简体 v1.0**：替换 `data/strings/JP.bar` **并新增** `data/fonts/AsphaltInjection.ttf`（由 Noto Sans SC 静态化→子集→缩放 50% + 上移 205 单位 + 重算度量，匹配原日文字体）。回退繁体时需删除该字体覆盖。
- 存档 `archive/zh_Hant_v1.2/` 含繁体 JP.bar、安装说明与 zip。
- 截图见 `screenshots/`（Vita3K 各版画面）。

## 安装（rePatch）

- 繁体：把 `build/JP.bar` 放到 `ux0:rePatch/PCSG00012/data/strings/JP.bar`。
- 简体：把 `build_hans/JP.bar` 放到 `ux0:rePatch/PCSG00012/data/strings/JP.bar`，把 `build_hans/AsphaltInjection.ttf` 放到 `ux0:rePatch/PCSG00012/data/fonts/AsphaltInjection.ttf`。
- 改文件前退出游戏；重进后生效。回退：删除 `rePatch/PCSG00012`（繁体回退需删掉字体覆盖）。先备份存档。

## 仓库结构

```text
bar_native.py               ★ 最终正确：16 池 .bar 读取/重建器（read_bar / build_bar，逐字节往返验证）
build_hans_v1.py            ★ 简体 v1.0 最终构建：繁体→OpenCC t2s + 大陆词表 + Noto 字体子集/度量/打包
build_hant_v11.py           ★ 繁体 v1.2 最终构建（含旧索引→真实池换算、字库/占位符/换行校验）
translations_zh_Hant*.py    繁体译文表（按池/补充短标签/全赛道名分段）
bar_format.py / analyze_*.py / build_hant_patch.py   早期发现阶段脚本（历史参考，不能生成最终版）
bar_strings.json            早期局部解析结果（仅 1,468 条旧拓扑，非最终真值，仅作历史参考）
extract_psarc.py            解 PSARC v1.4（用于确认 UI 动态文本与外部 TTF 的关键）
build/JP.bar                繁体 v1.2 成品
build_hans/JP.bar           简体 v1.0 成品
build_hans/AsphaltInjection.ttf   简体字库（Noto Sans SC 派生，OFL）
archive/zh_Hant_v1.2/       繁体最终版存档（JP.bar、说明.txt、zip）
screenshots/                v0.2 / v1.0 / v1.2 繁体与简体有效截图
font-licenses/OFL-NotoSansSC.txt   Noto Sans SC 的 OFL 1.1 许可
```

### 不包含

- `dec/`（日版卡带解密基线，约 713 MB，278 个文件）、`extracted/SWF`（原游戏 SWF 提取物）、`_pydeps/`、`_cache/`、`_tmp/`、`decrypt.log`。
- 原日版字体（Fontworks 定制版，版权）、原游戏完整镜像、任何 license/密钥。
- 需要自备：合法持有的日版 PCSG00012 基线（若要重跑构建脚本）与内存/字体处理依赖（fontTools、opencc 等）。

## `.bar` 格式速览（踩坑精华）

- `JP.bar` 是**未压缩、UTF-8、NUL 结尾的字符串池容器**：固定头 68 B + 池 0 u16 偏移表 + 15 个 u32 长度/池表。**16 个池**（不是早期解析得到的 14 个）；旧解析漏掉了池 0、1 和池 2 前半共 164 条。
- 最终采用“原生重建”：重算每池 `u16` 偏移和头，不再受原槽位字节数限制（简体重建后 71,884 → 约 53 KB）。
- 字数/占位符（`%s/%d/%i/%1/%%`）多重集、`\n` 个数、控制码（`\x02…\xFF`）必须逐条保持；版权/制作名单里的日文作品名保留。
- **字体**：原日文字库缺简体字（266 个不同简化字/1,023 条缺字），且 Noto 原尺寸过宽过高；必须按 `build_hans_v1.py` 的 50% 缩放 + y 上移 205 + hhea/OS2/hmtx 重算，不能只换文本。
- 重建/改文本后必须用 `bar_native.read_bar()` 回读逐条比对，并用最终字体的 cmap 逐字符查缺。

## 当前状态 / 已知限制（诚实版）

- 繁体 v1.2：Vita3K 主菜单、赛道选单正常；早期 v0.2 在真机确认主菜单/选项/赛事模式中文无崩溃。最终 v1.2 的**真机写入记录缺失**（当时 USB 未挂载），请以掌机实际文件为准。
- 简体 v1.0：Vita3K 以替换 `ux0/app` 同名文件验证（主菜单、赛道选单、选项四页）；**简体最终版未完成真机 USB 写入/长文本逐屏走查**；rePatch 覆盖新增字体在真机的兼容性待确认。
- 简中是“繁体底稿 → OpenCC t2s → 固定大陆词表”的自动化第一版，**非逐句母语审校**；可能有台湾/日式说法残留、标点全半角不统一。
- 繁体使用日文字形（日式汉字写法）且因原字库缺字使用“噴射/刹車”等权宜词；后续如需台湾标准字形/更准确术语需自建繁体字库。
- 1,632 条里长教学/多行结算/HUD 全部屏尚未走查；排版溢出只能靠实际画面确认。
- 全部截图/验证状态见 `screenshots/` 与文档；以作者当时记录为限。

## 文本 / 汉化来源

- **日文底本**：日版 PCSG00012 卡带自导出的 `data/strings/JP.bar` 原文（16 池，1,632 条）。
- **繁体译文**：本工程内的 `translations_zh_Hant*.py` 是在日文原文基础上由 AI（DeepSeek Harness）起草/补齐的译文草稿，再由作者通过构建与截图反馈迭代；**没有引用任何其他民间汉化组的译文**。
- **简体**：由繁体底稿经 [OpenCC](https://github.com/BYVoid/OpenCC) `t2s` 转换 + 本工程固定术语表校订（非另行翻译）。
- 字体：简体字库由 **Noto Sans SC**（SIL OFL 1.1，见 `font-licenses/`）派生并做度量适配；原日文字体为 Fontworks 为游戏定制，版权归原权利人，未入库。

## AI 使用声明

- **爱犬（intg1127）** 提出汉化目标、提供日版卡带/正版数据与实机环境，确认术语与范围并查看截图反馈。
- **DeepSeek Harness（AI 编程助手“小D”，基于 DeepSeek 模型）** 完成：`.bar` 格式逆向与原生重建、繁体译文草稿与补齐、OpenCC+术语表简体转换、Noto 字库度量适配、校验/截图/打包脚本与文档。**译文/适配代码均为 AI 起草并经用户迭代确认**。
- AI 可能出错；按 docs 的验证清单自行复核。

## 使用的其他项目 / 工具

- [OpenCC](https://github.com/BYVoid/OpenCC) — 繁→简转换（Apache-2.0）
- [fontTools](https://github.com/fonttools/fonttools) — 字体实例化/子集/轮廓与度量改写（MIT）
- [Noto Sans SC](https://fonts.google.com/noto/specimen/Noto+Sans+SC) — SIL OFL 1.1
- [Vita3K](https://vita3k.org/) — 模拟器验证
- 早期格式调研：社区 PSARC/PSV 工具与文档（见工作手册第 9 节）

## 许可

- 本仓库中**爱犬 / AI 原创的脚本、译文表与文档**以 MIT License 发布，见 [`LICENSE`](LICENSE)。
- `build_hans/AsphaltInjection.ttf` 使用 Noto Sans SC（OFL 1.1，见 `font-licenses/`）；游戏原作、原日文字体与原始数据版权归 Gameloft/权利方。本仓库不包含游戏本体或原版字体。
- 仅供学习、研究与个人备份使用；请支持正版。
