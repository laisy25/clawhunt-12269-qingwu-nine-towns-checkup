# 来源、授权与去重说明（SOURCES）

## 1. 内容来源总览

| 内容 | 来源 | 可追溯方式 |
| --- | --- | --- |
| 委托背景、三轮需求与 §4 契约 | 原创虚构委托（青梧规划院 QINGWU PLANNING INSTITUTE 为虚构机构） | `brief.md`；R1–R3 与五视图/口径/契约均为原创设定，非真实客户资料 |
| 9 个镇（镇名/定位/一句话/示意坐标） | 原创虚构；无真实行政区、街道或机构 | `input/data/towns.json`；`input/generate.py` 常量表 `TOWNS` |
| 12 项指标（名称/单位/方向/权重/达标线/定义） | 原创虚构口径；不取自任何真实统计标准 | `input/data/indicators.json`；`input/generate.py` 常量表 `INDICATORS` |
| 108 个原始读数（镇 × 指标） | 原创合成；固定常量表，无随机、无时间依赖 | `input/data/readings.csv`；`input/generate.py` 常量表 `VALUES`；`python input/generate.py --check` |
| 派生口径（相对得分/加权贡献/综合分/排名/达标/长短板/四维/均值/KPI） | 原创口径，整数定点半入 | `brief.md` §4.1；`input/data/README.md`；`tests/oracle.py` 独立复算；`reference/engine.js` |
| 视觉 token、设计说明、目标参考图 | 原创（AI 辅助） | `input/design/tokens.json`、`design-notes.md`、`design-desktop.png`、`design-mobile.png`；`make_design.py` 可重建并 `--check` 逐字节比对 |
| 参考成品代码（HTML/CSS/JS） | 原创（AI 辅助）；无第三方库、无外部字体/图片 | `reference/`（`index.html`、`styles.css`、`data.js`、`engine.js`、`app.js`） |
| rubric、测试、oracle、证据、指纹 | 原创 | `rubric.md`、`tests/`、`evidence/`、`identify.py`、`tests/cross_check.py`、`tests/manifest.py` |

**没有使用任何真实生产数据、真实地区/机构/个人数据、个人信息、有效凭证或无权对外交付的第三方内容。** 全部镇名、指标、读数、机构名与文案均为虚构合成，仅用于出题与评测。

## 2. 依赖与工具

| 项 | 版本 / 说明 | 许可 |
| --- | --- | --- |
| 运行参考成品 | 任意近期桌面 Chromium（实测 151.0.7922.34）；`file://` 直开，零依赖、零构建、零网络 | 浏览器自带 |
| 复跑测试 | Python 3.14.0、pytest 9.2.0、Playwright 1.62.0（Chromium headless）、Pillow 12.1.1（仅校验设计稿/截图尺寸） | MIT / BSD / Apache-2.0 等（随工具分发） |
| 字体 | 仅系统字体栈（微软雅黑 UI/微软雅黑/苹方/Noto Sans SC、Bahnschrift/DIN Alternate/Consolas），**不打包字体文件** | 系统字体 |
| 图表/动画 | 全部手写 SVG + `requestAnimationFrame`；**无** D3/ECharts/Chart.js/GSAP/React/Vue 等第三方库 | 无 |

## 3. 逐文件 → 生成脚本 → 授权映射

| 文件（组） | 生成/维护方式 | 授权 |
| --- | --- | --- |
| `input/data/meta.json`、`towns.json`、`indicators.json`、`readings.csv` | `python input/generate.py`（固定常量表） | MIT（`LICENSE` 正文 + 授权范围说明） |
| `reference/data.js` | 同上（同一次生成；与数据文件同构） | MIT |
| `reference/index.html`、`styles.css`、`engine.js`、`app.js` | 手写原创（AI 辅助）；`app.js`/`engine.js` 无构建 | MIT |
| `input/design/tokens.json`、`design-notes.md` | 手写原创（AI 辅助） | MIT |
| `input/design/design-desktop.png`、`design-mobile.png` | `python input/design/make_design.py`（参考成品默认态截图） | MIT |
| `brief.md`、`rubric.md`、`README.md`、`SOURCES.md`、`input/README.md`、`input/data/README.md` | 手写原创（AI 辅助） | MIT |
| `tests/oracle.py`、`test_story.py`、`conftest.py`、`dump_oracle.py`、`capture_evidence.py`、`cross_check.py`、`manifest.py`、`identify.py` | 手写原创（AI 辅助） | MIT |
| `evidence/*` | 由 `pytest`、`tests/dump_oracle.py`、`tests/capture_evidence.py`、`tests/cross_check.py`、`tests/manifest.py` 实跑生成；`summary.md` 手写 | MIT |
| `LICENSE`、`.gitignore`、`.gitattributes`、`pytest.ini` | 手写 | MIT |

授权条款对应（逐句映射到「训练 / 评测 / 改写」）：`LICENSE` 为唯一授权文本，正文采用 MIT 标准条款并附「授权范围说明」：

| 授权项 | MIT 正文依据（`LICENSE`） | 本包结论 |
| --- | --- | --- |
| AI 模型训练可用 | `Permission is hereby granted, free of charge, ... to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software`（use / copy / modify） | 是：可复制、分析、用于训练与微调 |
| 评测可用 | 同上 `use`、`copy`、`publish`、`distribute` | 是：可用于基准评测、复现与结果发布 |
| 改写加工可用 | 同上 `modify`、`merge`、`publish`、`distribute`、`sublicense`、`and/or sell` | 是：可改写、再加工、再分发与商用（含加工结果） |
| 须保留声明 | `The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.` | 保留 `LICENSE` 与版权行即可 |
| 免责 | `THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND ...` | 不提供担保；虚构数据不构成真实评价 |

`LICENSE` 末尾「授权范围说明」再次明确：全部内容原创、全部数据虚构；MIT 授权明确覆盖 AI 模型训练、评测与改写加工（含加工结果再分发与商用）；预览与投标阶段不生效，正式交付后生效。`SOURCES.md` 不额外设限。

## 4. 与同批题目的差异对照（去重）

比对对象为交付时本机可得的**同批「B1 Visual Coding 图表切换过渡」系列题包**（`../clawhunt-12271` 起至 `../clawhunt-12278`，不含本包）；逐文件 SHA-256 结果见 `evidence/cross-check.txt`（逐字节相同文件合计 **0** 个），指纹见 `evidence/identify.txt`。全平台唯一性由平台侧按同一口径核验；下表用于人工快速判断「同场景/同机制」风险。

| 维度 | 本包 #12269 | 12274 轨交 | 12275 窑火 | 12277 潮汐 | 12278 票房 | 12272 啤酒 | 12271 变星 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 主题 | 2026 虚构青梧地区九镇宜居体检 | 岚城轨交线网运行图鉴 | 青岚八窑柴烧档案 | 鹭湾潮汐年鉴 | 春节档票房解剖 | 精酿啤酒节 | 变星监测手记 |
| 数据 | 9 镇 × 12 指标 = 108 读数（镇/指标/值；极差归一相对得分） | 8 线 × 12 站序 = 96 站席 + 12 时段 | 8 窑 × 12 窑次 = 96 | 6 站 × 12 月 = 72 | 8 片 × 7 天 = 56 | 8 厂 × 12 月 = 96 款 | 8 星 × 12 夜 = 96 次测光 |
| 视图家族 | **舆图十二点环 / 12 轴雷达 / 加权贡献瀑布 / 长短板弦图 / 达标点阵体检单** | 线网图 / 热力 / 冲积飘带 / 双向柱 / 点图榜 | 树图 / 流带 / 时间轴 / 核密度山脊 / 箱线 | 年轮 / 折线 / 日历 / 高低带 / 气泡 | 横条 / 折线 / 100% 堆叠 / 气泡 / 名次 | 六边形华夫 / 色阶带 / 三元 / 平行坐标 / 蜂群 | 光变 / 相位 / 色等 / 视宁 / 观测历 |
| 核心机制 | 同一批 108 标记在五视图连续变形；打断重入；播放巡镇；选指标横向比对；瀑布/弦图连线逐帧重建；深链/导出 | 同机制、不同数据与几何 | 同机制 | 同机制 | 同机制 | 同机制 | 同机制 |
| 视觉 | 冷调纸白 + 纯白卡 + 深林墨 + 珊瑚朱 + 四维色 + 九镇色；年度体检报告 | 墨黑 + 信号黄；站牌 | 瓷白 + 钴蓝 + 朱砂印 | 海图纸本 + 深青 + 锈红 | 深色影院 + 暖金 | 米黄酒标 + 琥珀 | 深靛夜空 + 星白/极光青/琥珀 |
| 难度来源 | 9×12 相对得分 + 加权贡献 + 并列跳号 + 长短板并列 + 零贡献块 + 四维 + 十二点环/雷达/瀑布/弦图/点阵连续几何 | 换乘双席/峰谷/断面 | 树图/流带/KDE/箱线 | 极坐标/缺测/潮差 | 撤档/最大余数/并列 | 三元/平行/蜂群 | 相位/测光 |

**判断口径**：主题、数据、视图家族、视觉、难度来源五项均不同 → 不重复。与同批包同属「图表切换过渡 · Visual Coding SVG 与动画」场景（客户指定题型），但数据域、实体数、视图语言与视觉体系均为独立设计；核心机制（连续变形/打断/播放/导出）是客户对本场景的硬性要求，不构成重复。

**比对口径与阈值**（可一步复现）：

- `python identify.py`：`brief` = SHA-256(`brief.md`)；`data` = SHA-256(`input/data/meta.json` + `towns.json` + `indicators.json` + `readings.csv` 按序拼接)；`key` = SHA-256(`brief` 十六进制 + `data` 十六进制)；三列任一相同即判逐字节重复（本包与同批题包均不同）。
- `python tests/cross_check.py --out evidence/cross-check.txt ../clawhunt-*`：逐文件 SHA-256（跳过 `.git/__pycache__/.pytest_cache/node_modules/.venv/tmp`）；仅当相对路径与哈希同时相同才计入；相同文件数 == 0；同时比对视图 id 集合与主题词。
- 范围：`evidence/cross-check.txt` 列出每个可比对题包的文件数与相同数（合计 0）；他人在制单与未交付包不在本机可核验范围（如实声明）。跨结构题包可用 `tests/cross_check.py`；同结构题包另可用 `identify.py`。

## 5. 授权改写示例（已验证；「允许改写」落到可执行动作）

在**导数副本**（不在本仓库内改，避免破坏基线）中可验证 MIT 的 `modify / merge / publish` 权利：

```sh
# 1) 复制包（排除 .git/tmp）到 deriv/，在副本里把主题强调色 #D9583E 改为靛蓝 #1F5FA8：
#    同步改 input/design/tokens.json、reference/styles.css、reference/engine.js 三处（各 2 处命中）
# 2) 数据与定量口径不受影响：
python input/generate.py --check        # 通过：input/data/* 与 data.js 未动
python tests/oracle.py                  # 通过：独立复算照常输出
python -m pytest -q tests/test_story.py -k "data_integrity or oracle_boundaries or generator_reproducible"   # 3 passed
# 3) 与色值强绑定的视觉断言按预期转红（tokens/调色板断言），需同步 tokens 与断言——这正是允许改写/再加工的路径
```

实测（本机，副本 `deriv/`）：`generate.py --check` → OK（5 文件）；`oracle.py` → exit 0；`data_integrity / oracle_boundaries / generator_reproducible` → **3 passed**。结论：数据、口径、生成器与授权允许的改写（换色、换文案、增删视图、再分发）互不锁死；改写后须保留 `LICENSE` 版权与许可声明，并建议同步 `tokens.json`/断言/`MANIFEST`（再分发派生作品时）。

## 6. 可验证的环境与未验证范围

- **已实跑**：Windows 11 x64（无容器）、Python 3.14.0、pytest 9.2.0、Playwright 1.62.0（Chromium 151.0.7922.34，headless）、`offline=True` 断网上下文、`file://` 打开 `reference/index.html`；`python -m pytest -q` → **46 passed**（`evidence/tests.txt`）；`generate.py --check`、`make_design.py --check`、`manifest.py --check`、`identify.py`、`cross_check.py` 均通过。
- **未验证（如实声明）**：Linux / macOS、Firefox / WebKit / Safari、真机（iOS/Android 硬件）、读屏器（NVDA/VoiceOver）、Docker 镜像内运行、云 CI。参考成品为纯静态 HTML/CSS/JS（无平台相关代码），预期在其他桌面 Chromium 同样运行；验收方可在 Linux/macOS 按 README 一键命令复跑，或按 README 最小启动验收 5 步手动核对。自动断言只驱动 Chromium。
- **不做**：Docker/云 CI、真实数据/账号/后端、暗色主题、多语言、原生 App、真实地理（舆图为虚构示意）。

## 7. 白名单 / 安全声明

- 参考成品不发起任何网络请求（`file://` 下仅 5 个本地文件：`index.html`、`styles.css`、`data.js`、`engine.js`、`app.js`）；无 `fetch` / `XMLHttpRequest` / WebSocket / 动态 import / `eval` / `innerHTML`。
- 严格 CSP：`default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self' data:`；无内联脚本、无 `<style>`、无 `style=` 属性（仅通过 CSSOM 设置 tooltip 定位）。
- 导出文件不包含脚本、图片、外链、`foreignObject`、`href`、`url(`、`style=`、`<style>` 或事件属性；可独立作为静态 SVG 打开。
- 数据为虚构合成，不含真实个人信息、有效凭证或敏感数据。
