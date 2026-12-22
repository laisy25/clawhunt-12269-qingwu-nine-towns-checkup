# 输入素材（`input/`）——给做题者

本目录是题目四部分中的 **② 输入素材**：一份 108 个读数的虚构「九镇宜居体检」原始数据、一份视觉 token 与设计说明、两张目标参考图，以及可复现的生成器。**参考成品**（`../reference/`）与**验收 rubric**（`../rubric.md`）由验收方持有；做题者只需读 `../brief.md` 与本目录。

## 目录

| 路径 | 内容 | 用途 |
| --- | --- | --- |
| `data/meta.json` | 标题、五视图定义（`map/radar/fall/chord/sheet`）、四维、默认状态、过渡与播放参数 | 视图名/副题/时长/默认态的唯一来源 |
| `data/towns.json` | 9 镇：`id, name, tag, blurb, u, v` | 舆图坐标（归一化 0–1，仅示意）与档案文案 |
| `data/indicators.json` | 12 项：`id, name, short, dim, unit, dir, weight, target, decimals, definition` | 口径、权重、达标线、显示小数位 |
| `data/readings.csv` | 108 行原始读数（镇 × 指标），表头 `town,item,value` | **唯一原始数据**；不许改数、不许把派生值写回 |
| `data/README.md` | 数据字典、派生口径、已知边界 | 口径对照 |
| `design/tokens.json` | 颜色 / 字体 / 布局 / 动效 / 标记常量 | 视觉与动效的 token 来源 |
| `design/design-notes.md` | 视觉说明：气质、配色纪律、版式、五视图、动效、响应式、文案纪律 | 做题者的视觉规范 |
| `design/design-desktop.png` | 1440×960 默认态（舆图 · 松渡镇）目标参考图 | 视觉目标 |
| `design/design-mobile.png` | 390×844 同状态手机目标参考图 | 视觉目标 |
| `design/make_design.py` | 从参考成品默认态重建两张设计稿；`--check` 逐字节比对 | 验证设计稿与成品一致 |
| `generate.py` | 唯一数据源：固定常量表 → `data/*` 与 `reference/data.js`；`--check` 逐字节校验 | 复现数据 |

## 快速使用

```sh
python input/generate.py --check        # OK: 数据与生成器一致（5 个文件）
python input/design/make_design.py --check   # [ok] 设计稿与参考成品默认视图逐字节一致（2 个文件）
```

## 做题者要交付什么

按 `../brief.md` 的 R1–R3 与 §4 契约，交付一个**离线可运行的单页数据故事**（HTML + CSS + 原生 JS，零构建、零网络、零第三方库）：

- 同一批 **108 个标记**（`镇 × 指标`）在 **舆图 / 雷达 / 瀑布 / 弦图 / 体检单** 五种视图间连续变形切换（600ms，可打断，可播放，可导出）；
- 同一页上可核对：六 KPI、本镇看点、镇街档案、指标档案、数据表、SVG/CSV 导出；
- 桌面 1440×960 与手机 390×844 均无整页横向溢出；键盘、深链、减少动态、严格 CSP 与无障碍契约见 `brief.md` §4。

## 来源与授权

- 全部镇名、指标、读数与文案为**原创虚构合成**（`generate.py` 固定常量表；无随机、无真实数据、无个人隐私、无有效凭证、无第三方素材）。
- 视觉 token、设计说明、参考图、参考成品均为原创，随包以 **MIT License** 授权（覆盖 AI 模型训练、评测与改写加工）；详见 `../LICENSE`、`../SOURCES.md`。
