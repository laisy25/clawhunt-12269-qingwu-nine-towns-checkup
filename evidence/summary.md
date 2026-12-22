# 交付摘要 · 九镇体检（ClawHunt #12269）

> 一道「图表切换过渡 · Visual Coding SVG 与动画 · 专家」题：`brief.md` + `input/` + `reference/` + `rubric.md` 四部分齐全；本文件是证据索引与关键读数，不替代题面。

## 1. 一句话

2026 青梧地区九镇宜居体检：**9 镇 × 12 项 = 108 个虚构读数**，同一批 108 个标记在 **舆图（十二点环）/ 雷达（12 轴折线）/ 瀑布（加权贡献累加）/ 弦图（长板→短板弦）/ 体检单（9×12 点阵）** 五种视图间连续变形（600ms、可打断、可巡镇播放、可导出 SVG/CSV），同一页对账六 KPI、九镇档案、十二指标档案、45 条看点、数据表与手机端；36 条是/否 rubric、独立 oracle、46 项离线验收。

## 2. 环境与实跑结果

- 环境：Windows 11 x64（无容器）、Python 3.14.0、pytest 9.2.0、Playwright 1.62.0（Chromium 151.0.7922.34，headless）、Pillow 12.1.1（仅尺寸校验）；`offline=True` 断网上下文；`file://` 打开 `reference/index.html`。
- 实跑（`evidence/tests.txt`）：`python -m pytest -q` → **46 passed**（10 项题包/数据/文档 + 36 项离线 Playwright）。
- **交付验证基线**：`main` commit **`59527b7`**；fresh clone（GitHub → 仓库外全新目录）于该 commit：`generate --check` ✓、`make_design --check` ✓、`manifest --check`（56 文件）✓、`pytest -q` → **46 passed in 112.32s**、`manifest --check` ✓（原文见 `evidence/fresh-clone.txt`，并追加于 `evidence/tests.txt` 末段）。其后提交仅文档/证据追加，参考成品、数据、测试逐字节未变。`evidence/MANIFEST.sha256` 的 SHA-256 校验值见 `evidence/fresh-clone.txt` 末行。
- 其它命令：`python input/generate.py --check`（5 文件一致）、`python input/design/make_design.py --check`（2 文件逐字节一致）、`python tests/manifest.py --check`、`python identify.py`、`python tests/cross_check.py`（与同批 50 个 `clawhunt-*` 目录逐字节相同 0 个）。
- **授权改写示例（已验证）**：导数副本把强调色三处（tokens/css/engine）由 `#D9583E` 改为 `#1F5FA8` → `generate.py --check` 通过、`oracle.py` 通过、`data_integrity/oracle_boundaries/generator` 3 passed（数据与定量口径不锁死；与色值强绑定的断言按预期需同步，详见 `SOURCES.md` §5）。
- 页面：仅 5 个本地文件（`index.html / styles.css / data.js / engine.js / app.js`），零外部请求、零 console 错误；`file://` 直开。

## 3. 关键读数（与 `evidence/oracle.txt`、页面、CSV 三方一致）

| 项 | 值 |
| --- | --- |
| 综合分（展示序） | 茶岭 70.9（第 1）· 梅坞 67.4（2）· 石泉 60.6（3）· 松渡 57.8（4）· 柳坪 55.5（5）· 桃溪 55.5（5，并列）· 竹汀 47.8（7，跳号）· 芦湾 41.7（8）· 杏坂 34.5（9） |
| 达标读数 | 58 / 108（53.7%）；各镇达标 6/7/10/6/6/7/6/6/3（按 s1..s9） |
| 综合分均值 | 54.6 |
| 最短板指标 | 文体设施密度（均分 45.4，仅 3 镇达标）；最弱维度 服务（均分 47.1） |
| 最大落差 | 桃溪镇 100.0（长板 通勤时长 100.0 − 短板 房价收入比 0.0，唯一最大）；最小 松渡 18.4 |
| 四维均值 | 居住 57.0 · 出行 53.9 · 服务 47.1 · 环境 60.5 |
| 长/短板并列 | 茶岭长板 i6（i6/i10/i11/i12 并列 100.0）；桃溪长板 i4、短板 i1；柳坪长板 i1；芦湾短板 i4；杏坂短板 i10 |
| 零贡献块 | 12 个：桃溪 4（i1/i2/i3/i11）、芦湾 6（i4–i9）、杏坂 2（i10/i12）→ 瀑布可见 96/108，其余视图 108/108 |
| 原始并列 | i4 通勤时长 松渡 = 杏坂 = 38.0 → 相对得分 58.3、加权贡献 5.25 |
| 阈值端点 | 桃溪 i10 88.0 = 88.0 达标；杏坂 i4 38.0 ≤ 40.0 达标；茶岭 i1 9.1 未达标；松渡 i6 74 / i9 4.4 未达标；柳坪 i7 78.5 未达标；桃溪 i12 82 未达标 |
| 块宽之和 vs 综合分 | 茶岭 12 块之和 70.93 → 半入 70.9（终点短竖线画在 70.9） |

## 4. 五视图与视觉

- 舆图：虚构「青梧地区」示意底图（河、乡道、远山、指北针；明确标注「非真实地理」）+ 9 个十二点环；点大小 ∝ 相对得分、绿=达标/珊瑚=未达标；当前镇焦点虚线圈 + 镇名/分数变珊瑚朱。
- 雷达：12 轴 9 折线（镇色）；当前镇线宽 2.6 + 填充 0.15；环 20/40/60/80/100。
- 瀑布：展示序 9 行 × 12 块（四维色）；块宽 = 加权贡献；终点短竖线 = 综合分；零贡献块宽 0。
- 弦图：12 段弧（四维色，28°）+ 每段 9 镇点；9 条长板→短板弦，弦宽 1.6+落差×3.0；当前镇弦 0.92。
- 体检单：9×12 点阵（点大 ∝ 相对得分、绿/珊瑚）；右侧 x/12；四维组名 + 短名。
- 视觉：冷调纸白 `#EEF2ED` + 纯白卡 + 深林墨 `#15231E` + 珊瑚朱 `#D9583E` + 四维色 + 九镇色；圆形「体检章」；等宽数字；年度体检报告气质（`input/design/tokens.json`、`design-notes.md`）。

## 5. 动效 / 交互要点

- 视图 600ms、换镇 420ms、选指标 260ms、点标记 280ms，`easeOutCubic`；108 枚标记同一批 `<path>`；雷达折线/弦 `d` 每帧由当前标记中心重建；静态层交叉淡化；填充色直接切目标语义色；打断从当前插值帧重入；收束后无残留 rAF；`data-anim-t` 暴露缓动输出。
- 播放：1× 1400 / 2× 700 / 0.5× 2800 ms/镇；s9→s1 回绕；手动换镇/切视图/选指标/点标记重置节拍；减少动态固定 1200ms/镇且无过渡。
- 深链 `#view&town[&item]`；`replaceState` 不堆历史；`hashchange` 生效；非法逐项回退并写回。
- 键盘：tab/九镇 ←→Home/End 回绕 + roving tabindex；图表区 1–5 / ←→ / Home/End / Space·P / Esc；焦点 2px 珊瑚朱描边。
- 导出：SVG 1200×840 自包含（五视图 + 选中态）；CSV 108×12（BOM+CRLF+全引号，逐字节 = oracle，与状态无关）。

## 6. 去重

- `evidence/cross-check.txt`：与同批 50 个 `clawhunt-*` 目录逐字节相同文件 **0** 个；本包视图 id `map/radar/fall/chord/sheet` 与同批视图集合无交集；主题词（九镇体检/青梧地区/宜居指数/松渡镇/茶岭镇/桃溪镇/文体设施密度/青梧规划院）0 命中。
- 与同批「图表切换过渡」系列（12271 变星 / 12272 啤酒 / 12274 轨交 / 12275 窑火 / 12277 潮汐 / 12278 票房）对比：主题、数据（9 镇 × 12 指标）、视图家族（十二点环 / 雷达 / 瀑布 / 弦图 / 点阵）、视觉（冷调纸白 + 深林墨 + 珊瑚朱）均不同；见 `SOURCES.md` §4。

## 7. 限制与未验证范围（如实声明）

- **未验证**：Linux / macOS、Firefox / WebKit / Safari、真机、读屏器、Docker 镜像内运行、云 CI——本机无对应环境，不伪造记录。参考成品为纯静态 HTML/CSS/JS（无平台相关代码），预期其他桌面 Chromium 可运行；验收方可按 README §四 命令在 Linux/macOS 复跑（预期 46 passed），或按 README §二 最小启动验收 5 步手动核对。自动断言只驱动 Chromium。
- **不含**：Docker/云 CI、真实数据/后端/账号、真实地理（舆图为虚构示意）、暗色主题、多语言、原生 App、第三方图表库/字体/图片。
- **虚构声明**：全部镇名、指标、读数、机构名与文案为原创虚构合成，不对应任何真实地区、机构或统计口径；仅用于 Visual Coding 出题与评测。
- **授权**：MIT（`LICENSE`），明确覆盖 AI 模型训练、评测与改写加工（含再加工结果分发与商用），须保留版权与许可声明；全部素材原创可追溯（`SOURCES.md`）。

## 8. 复跑

```sh
python input/generate.py --check
python input/design/make_design.py --check
python -m pytest -q
python tests/manifest.py --check
python identify.py
python tests/cross_check.py --out evidence/cross-check.txt ../clawhunt-*
```
