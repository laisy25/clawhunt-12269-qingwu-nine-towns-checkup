# 九镇体检 · 2026 青梧地区宜居指数报告 —— Visual Coding 出题委托（R1–R3）

> 委托方：青梧规划院 QINGWU PLANNING INSTITUTE（虚构机构）年度体检编辑部
> 执行方：你（前端 / 数据可视化工程师）
> 交付物：一个可离线运行的单页数据故事（HTML + CSS + 原生 JS，无构建、无外链、无第三方库）+ 源码 + 运行说明
> 输入素材：`input/data/`（108 个原始读数与数据字典）、`input/design/`（视觉 token、设计说明、目标参考图）
> 说明：本 brief 与 `input/` 发给做题者；`reference/`（参考成品）、`rubric.md`（验收 rubric）、`tests/` 与 `evidence/` 由验收方持有。

## 原始需求（客户委托 · 三轮演进）

### 委托背景

2026 年 12 月，青梧地区完成新一轮九镇宜居体检：9 个镇、12 项指标、108 个读数（`input/data/readings.csv`）。规划院要在年度发布页上线一期互动数据故事《九镇体检》，编辑部的要求只有一句话——**"同一批读数，五种看法；切换看法时图形要连得上，像剪辑，不像翻页。每一分都要能拆开对账。"**

数据在 `input/data/`：`readings.csv` 只有 3 个原始字段（`town, item, value`）；镇元数据在 `towns.json`；指标口径/权重/达标线在 `indicators.json`；视图定义、四维、默认状态、过渡与播放时长在 `meta.json`；全部派生口径见 `input/data/README.md` 与本文 §4.1。数据为**原创虚构合成**，不得替换为真实地区、真实指标或真实统计。

### R1 · 第一轮：把 108 个读数讲成五张图（静态数据故事）

1. **一个单页作品**：桌面 1440×960 首屏即可看到品牌/标题、六项关键读数（KPI）、图表、九镇切换、播放与图例；断网 `file://` 直接打开可运行。
2. **五种视图**（同一批 108 个「镇 × 指标」数据标记，切换只改编码，不换数据、不重建标记）：
   - **舆图（map）**：九镇在虚构「青梧地区」示意底图上的 9 个位置，每镇一个十二点环；第 k 点对应第 k 项指标（居住 3 项 → 出行 3 项 → 服务 3 项 → 环境 3 项，顺时针自正上方起）；圆点大小 ∝ 相对得分（0–100），颜色 = 达标（深绿）/ 未达标（珊瑚朱）。
   - **雷达（radar）**：十二条轴 = 十二项指标；每镇一条闭合折线，顶点半径 ∝ 该镇在该项上的相对得分（外圈 = 100）；当前镇折线加粗并浅填充，其余淡显。
   - **瀑布（fall）**：每行一镇（按综合分降序，并列按镇序）；十二块按指标序从左向右累加，块宽 ∝ 加权贡献（相对得分 × 权重 ÷ 100），终点即综合分（0–100）；块色 = 四维色；零贡献块宽为 0。
   - **弦图（chord）**：外圈 12 段弧 = 12 项指标（按四维着色），每段上 9 个镇点；每镇一条弦，连起它的长板点与短板点；弦粗 ∝ 落差；当前镇弦与端点高亮。
   - **体检单（sheet）**：9 行（综合分降序，并列按镇序）× 12 列指标的点阵；点大小 ∝ 相对得分，点色 = 达标 / 未达标；右侧显示该镇达标项数 `x/12`。
3. **换镇与选指标**：9 个镇按钮（`s1..s9`）切换当前镇（标题、看点、两个档案、焦点环/色带/折线/弦、hash 全部更新）；12 枚指标图例可点选/取消指标（同一指标在九镇横向比对）；点标记 = 切到该镇并选中该指标。
4. **读数与叙事**：
   - 六张 KPI 卡：综合分最高、综合分最低、综合分均值、达标读数（`58 / 108` 与达标率）、最短板指标、最大落差（见 §4.2）；
   - 「本镇看点」随视图与当前镇更新，必须写出该视图读法下的关键数字（§4.2）；
   - 「镇街档案」显示当前镇：综合分、综合排名、达标项、长板、短板、落差、四维得分；
   - 「指标档案」显示选中指标（未选时显示当前镇的短板指标）：当前镇读数、相对得分、加权贡献、达标判定、达标线、九镇均值、最优/最弱镇、达标镇数、权重、口径定义；
   - 可展开的「数据表」108 行 × 12 列（默认折叠）；
   - 图例 12 枚（指标短名 + 九镇均分，按四维分组），可点选/取消。
5. **口径必须可复算**：相对得分（九镇极差归一，负向指标反向）、加权贡献、综合分、排名（并列同名次、后续跳号）、达标（绝对达标线、含端点）、长板/短板（并列取指标序小者）、落差、四维得分、九镇均值（始终 1 位小数）——全部按 §4.1 定点整数半入，一律实时计算，**不得把派生值写进数据文件**。
6. **视觉**：按 `input/design/tokens.json` 与 `design-notes.md`；`design-desktop.png`（1440×960）与 `design-mobile.png`（390×844）是默认态（舆图 · 松渡镇）的视觉目标。气质：年度体检报告——冷调纸白底、纯白卡、深林墨、珊瑚朱强调、四维色、九镇色；不堆彩色块，不写营销感叹句。

### R2 · 第二轮：切换要像剪辑，不像翻页（动效与交互）

1. **连续变形**：视图切换（600ms）或换镇（420ms）时，108 个数据标记从当前几何**连续**过渡到目标几何（easeOutCubic），不是整层淡入淡出/硬切；圆点、瀑布块、雷达顶点、弦图镇点、体检单点都是同一批标记的不同形态；雷达折线与弦图弦的 `d` 每帧由当前标记中心重建；坐标轴/网格/标签/底图等静态层交叉淡化；焦点环、选中行色带、焦点注记连续移动/淡入淡出。填充色直接切目标语义色（§4.4）。
2. **可打断**：过渡中再次切换（视图/镇/指标/标记）必须从**当前插值帧**继续到新目标，不跳回起点、不重播；快速连点只保留最后一次目标；收束后不得残留 rAF / 定时器 / 重复标记。
3. **播放**：`▶ 巡镇` / `⏸ 暂停` 按钮 + `0.5× / 1× / 2×` 速度选择；1× 每 1400ms、2× 每 700ms、0.5× 每 2800ms 推进一镇；`s9 → s1` 回绕；暂停即停；播放中手动换镇、切视图或点标记重置节拍（从操作时刻重新计时）。
4. **键盘**：
   - 视图 tablist：`←/→/Home/End` 回绕切换，roving tabindex（选中项 `tabindex=0`），焦点随选中移动；
   - 九镇 radiogroup：`←/→/Home/End` 回绕，roving tabindex，焦点随选中移动；
   - 图表区可聚焦（`tabindex=0`）：`1–5` 切视图、`←/→` 换镇、`Home/End` 首/末镇、`Space` 或 `P` 播放暂停、`Esc` 取消指标并隐藏提示；焦点在按钮/下拉等原生控件上时数字键不抢事件；
   - 焦点可见：`:focus-visible` 2px 珊瑚朱描边（跳过链接同样）。
5. **悬停与选中**：悬停任一标记显示 tooltip（镇名 · 指标名 / 读数 · 相对得分 · 加权贡献 / 达标判定 · 达标线 · 九镇均值 · 权重）；移出标记或 `Esc` 隐藏。点击标记 = 切到该镇并选中该指标（280ms）；再点同一标记 = 取消指标、保留该镇；点其它镇的同一指标 = 换镇保留指标。点图例 = 选中/取消该指标（260ms）。`Esc` 或「清除指标」按钮 = 取消指标、保留当前镇。
6. **减少动态**：`prefers-reduced-motion: reduce` 时全部切换/选中瞬时完成（0ms、无补间、`data-animating` 始终 `false`）；播放仍可运行，但固定每 1200ms 推进一镇、速度选择不改变节拍、不产生过渡。
7. **URL 深链**：`#view=<map|radar|fall|chord|sheet>&town=<s1..s9>[&item=<i1..i12>]`（顺序固定：view、town、item）；加载时恢复；操作后用 `history.replaceState` 写规范 hash（不堆历史）；`hashchange` 生效；非法值逐项回退到默认（view→map、town→s1、item→无）并写回规范 hash。

### R3 · 第三轮：发布前收口（分享、导出、手机与无障碍）

1. **复制链接**：写入当前完整 URL（含 hash），成功提示「链接已复制」并显示 toast；剪贴板不可用或被拒时降级，明确提示「复制失败：请手动复制地址栏链接」。
2. **导出当前视图 SVG**：固定 1200×840 自包含海报（页眉品牌、标题、视图/当前镇/已选指标、读图提示、当前视图全部静态层 + 动态层 + 可见标记、图例、虚构声明与 MIT 来源行）；文件名 `qingwu-checkup-2026-<view>-<town>.svg`；可独立在浏览器打开渲染（不依赖原页面 CSS/JS）。
3. **导出数据 CSV**：108 行 × 12 列（与视图/当前镇/选中指标无关）；UTF-8 BOM、CRLF、全字段引号；列序与口径见 §4.7；文件名 `qingwu-checkup-2026-readings.csv`。
4. **手机 390×844**：单栏、KPI 两列、视图 tab 5 等分一行、九镇 3×3、播放与导出按钮整行/易点（高度 ≥ 36px）、图表紧凑布局（容器宽 < 700 时 `viewBox` 宽 = 容器宽、高 400）；任何视口不得整页横向溢出；数据表只在卡片内局部横滚。
5. **无障碍**：跳过链接 → `#main`；图表 `role="img"` + `aria-labelledby="chart-heading chart-desc"` + 同步的 `#chart-desc`；tablist / radiogroup / 图例 / 播放 / 数据表的 ARIA 语义；`role="status" aria-live="polite"` 的播报区与复制状态；数据表带 `caption` 与 `scope="col"`；全部控件为原生 `<button>` / `<select>`，可 Tab 到达。
6. **工程质量**：严格 CSP（`default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self' data:`）；无内联脚本/内联样式/事件属性；无 `eval` / `fetch` / `XMLHttpRequest` / `innerHTML` / 动态 import；无第三方库与外部字体/图片；控制台零报错；尺寸变化时瞬时重排且保持视图/镇/指标/hash/历史长度。

## §4 验收契约（可自动核对）

### 4.1 数据与口径（整数定点、半入；所有派生值实时计算）

原始值换成**百分之一**整数 `v`（9.8 → 980，45.5 → 4550）；`mn/mx` 为该指标九镇最小/最大；`w` 为权重（整数 %）；`q` 为相对得分（十分之一）；`c` 为加权贡献（百分之一分）。

- **相对得分**（0–100，1 位小数）：`num = v − mn`（正向 `dir=1`）或 `mx − v`（负向 `dir=-1`）；`den = mx − mn`；`q = floor((2000·num + den) / (2·den))`；显示 `q/10`。`q=0` 与 `q=1000` 允许存在且必须绘制。
- **加权贡献**（2 位小数，单位=分）：`c = floor((2·q·w + 10) / 20)`；显示 `c/100`。满分贡献 = `w` 分（如权重 9 → 9.00 分）。
- **综合分**（1 位小数，0–100）：`comp_tenths = floor((Σc + 5) / 10)`；显示 `comp_tenths/10`。即十二项**已舍入到 2 位**的加权贡献之和，再半入到 1 位（例：茶岭镇 70.93 → 70.9）。
- **排名**：`rank = 1 + #{u : comp(u) > comp(t)}`（并列同名次、后续跳号）；**展示序** = 综合分降序，并列按镇序 `s1→s9`（柳坪 s8 在桃溪 s9 前）。
- **达标**：`dir=1` → `v ≥ target`；`dir=-1` → `v ≤ target`（含端点）。
- **长板/短板**：`q` 最大 / 最小的指标；并列取指标序小者；**落差** `gap = max(q) − min(q)`（1 位小数）；**落差名次** `gapRank = 1 + #{u : gap(u) > gap(t)}`（并列同名次）。
- **四维得分**（1 位小数）：`dim_tenths = floor((4·Σ_{i∈dim} c_i + 5) / 10)`（等价于维内加权平均，满分 100）；最强/最弱维并列按 `H→M→S→E` 取先。
- **指标统计**：`meanRaw`（百分之一，**始终显示 1 位小数**）= `floor((Σv + 45)/90)·10`；`meanScore`（十分之一）= `floor((2·Σq + 9)/18)`；最优镇/最弱镇按方向取原始值极值（并列取镇序小者）；`passCount` = 达标镇数。
- **贡献极值**：`hiContrib/loContrib` = `c` 最大/最小指标（并列取指标序小者）；`zeroContrib` = `c == 0` 的指标数。
- **KPI**：综合分最高/最低（展示序首/末）；综合分均值 `floor((2·Σcomp_tenths + 9)/18)`；达标读数 `Σ passCount` 与达标率 `floor((2·(totalPass×1000) + 108) / 216)`（1 位小数）；最短板指标 = `meanScore` 最小（并列取指标序小者）；最大落差 = `gap` 最大（并列取镇序小者）。
- **数据表 / CSV**：108 行 = 镇序 `s1→s9` × 指标序 `i1→i12`；列见 §4.7；全部由原始读数实时计算，行序与内容不随状态变化。

**已知边界（必须全部成立）**：

| 边界 | 期望 |
| --- | --- |
| 综合分并列 | 柳坪镇 `s8` = 桃溪镇 `s9` = **55.5**，排名同为 **5**；下一名竹汀镇 `s4` 为 **7**（跳号） |
| 原始并列 | `i4` 松渡镇 = 杏坂镇 = **38.0 分钟** → 相对得分同为 **58.3**、加权贡献同为 **5.25** |
| 阈值端点 | 桃溪镇 `i10` 88.0 = 达标线 88.0 → **达标**；杏坂镇 `i4` 38.0 ≤ 40.0 → 达标；茶岭镇 `i1` 9.1 > 9.0 → 未达标；松渡镇 `i6` 74 < 75、`i9` 4.4 < 4.5 → 均未达标；柳坪镇 `i7` 78.5 < 90 → 未达标；桃溪镇 `i12` 82 < 90 → 未达标 |
| 长板并列 | 茶岭镇 i6/i10/i11/i12 并列 100.0 → **i6 慢行友好度**；桃溪镇 i4/i5/i7/i8/i9 并列 → **i4 通勤时长**；柳坪镇 i1/i3 并列 → **i1 房价收入比** |
| 短板并列 | 桃溪镇 i1/i2/i3/i11 并列 0.0 → **i1 房价收入比**；芦湾镇 i4–i9 并列 0.0 → **i4 通勤时长**；杏坂镇 i10/i12 并列 0.0 → **i10 空气质量优良率** |
| 零贡献块 | 桃溪 4 项、芦湾 6 项、杏坂 2 项，合计 12；瀑布可见块 **96/108**；其余视图 108 枚标记全部可见 |
| 最大落差 | 桃溪镇 **100.0** 分（唯一最大，第 1 大）；最小落差松渡镇 18.4 分（第 9 大） |
| 全局读数 | 达标 **58 / 108（53.7%）**；综合分均值 **54.6**；最短板指标 **文体设施密度**（均分 45.4，仅 3 镇达标）；最弱维度 **服务**（均分 47.1）；综合分最高茶岭镇 70.9、最低杏坂镇 34.5 |

### 4.2 文案与档案（逐字一致；`—` 处禁止留空）

- **KPI**（值 / 副行）：
  - `kpi-top` `茶岭镇` / `70.9 分 · 九镇第 1`；`kpi-low` `杏坂镇` / `34.5 分 · 九镇第 9`；
  - `kpi-mean` `54.6` / `九镇综合分均值`；`kpi-pass` `58 / 108` / `达标率 53.7%`；
  - `kpi-weak` `文体设施密度` / `均分 45.4 · 仅 3 镇达标`；`kpi-gap` `100.0` / `桃溪镇 长板−短板（九镇最大）`。
- **标题/状态**：`chart-title` = `<视图名> · <镇名>`（如 `舆图 · 松渡镇`）；`view-eyebrow` = `视图 N / 5`；`view-subtitle` 取 `meta.json` 各视图 `subtitle`；`view-hint` 为读图提示（参考成品文案：`map`「每镇一环：十二枚圆点按居住 / 出行 / 服务 / 环境各 3 项顺时针排布；点越大相对得分越高，绿 = 达标、珊瑚 = 未达标；当前镇外有虚线圈。」；`radar`「十二条轴 = 十二项指标；每镇一条闭合折线，顶点离圆心越远相对得分越高（外圈 = 100）；当前镇折线加粗并填充。」；`fall`「每行一镇：十二项加权贡献（相对得分 × 权重 ÷ 100）从左向右累加，终点短竖线 = 综合分（0–100）；零贡献块宽为 0。」；`chord`「外圈十二段 = 十二项指标，每段 9 个镇点；每镇一条弦连起长板与短板，弦越粗落差越大；当前镇弦与端点高亮。」；`sheet`「九行 = 九镇（综合分降序，并列按镇序），十二列 = 十二项指标；点越大相对得分越高，绿 = 达标、珊瑚 = 未达标；右侧为达标项数。」）；`live-status`（`role="status" aria-live="polite"`）= `当前：<视图名> · <镇名>（综合 <comp> 分，第 <rank>）`，选中指标时追加 ` · 已选指标：<指标名>`；`#chart-desc` = `视图：<视图名>；<live-status 文本>。<view-hint>`。
- **镇街档案**（`[data-testid="town-detail"]`）：`town-name` 镇名；`town-chip` `当前镇 · 综合第 N`；`town-tag` 定位；`town-blurb` 一句话；行 `[data-key]`（标签/值）：
  `comp` 综合分 `57.8 分`；`rank` 综合排名 `第 4 / 9`；`pass` 达标项 `6 / 12`；`long` 长板 `<指标名> <得分>`；`short` 短板 `<指标名> <得分>`；`gap` 落差 `18.4 分`；四维 `dim-H/M/S/E`：居住/出行/服务/环境，值 `55.2` 等（四格条展示，`data-key="dim-H"` 等）。
- **指标档案**（`[data-testid="item-detail"]`）：未选指标时显示当前镇的短板指标；选中指标时显示该指标。`item-name` 指标名；`item-chip` = `已选指标 · <维度>`（选中）或 `<镇名>短板 · <维度>`（未选）；`item-def` 口径定义；行 `[data-key]`：
  `raw` 当前镇读数 `4.4 个/万人`；`score` 相对得分 `47.1`；`contrib` 加权贡献 `3.77 分`；`pass` 达标判定 `达标`/`未达标`；`target` 达标线 `≥ 4.5 个/万人`（负向 `≤ 9.0 倍`）；`mean` 九镇均值 `4.3 个/万人`（始终 1 位小数）；`best` 最优镇 `<镇名> <读数>`；`worst` 最弱镇 `<镇名> <读数>`；`passTowns` 达标镇数 `3 / 9`；`weight` 权重 `8%`。`clear-item` 按钮仅选中指标时可见（`hidden=false`）。
- **本镇看点**（`insight`，随视图与当前镇更新；45 条全部可核对）：
  - `map`：`<镇名>综合 <comp> 分（第 <rank>）：12 项达标 <pass> 项；长板：<长板名> <得分>；短板：<短板名> <得分>；落差 <gap> 分。九镇达标 58/108（53.7%），<最高镇>以 70.9 分居首。`
  - `radar`：`<镇名>综合 <comp> 分（第 <rank>）：<最强维>维度最强（<分>），<最弱维>维度最弱（<分>）；十二维最高：<长板名> <分>；最低：<短板名> <分>。`
  - `fall`：`<镇名>的十二项加权贡献累加为 <comp> 分：<贡献最高指标>贡献最高（<c> 分），<贡献最低指标>最低（<c> 分）[，零贡献 N 项]；逐项累计即得综合分。`
  - `chord`：`<镇名>长板：<长板名> <分> → 短板：<短板名> <分>；落差 <gap> 分（九镇第 <gapRank> 大）。九镇最大落差为<最大落差镇>的 100.0 分。`
  - `sheet`：`<镇名>达标 <pass>/12：未达标 <未达标指标短名用「、」连接>；长板：<长板名> <分>；短板：<短板名> <分>。`（全部达标时写「全部达标」）
  - 读数格式：综合分/相对得分/落差 1 位小数；加权贡献 2 位小数；指标档案的原始读数与最优/最弱镇读数按指标 `decimals`；九镇均值始终 1 位小数。
- **Tooltip**（悬停标记；三行）：① `<镇名> · <指标名>`；② `<读数> · 相对得分 <分> · 加权贡献 <c> 分`；③ `<达标|未达标>（达标线 <≥/≤ 值>）· 九镇均值 <值> · 权重 <w>%`。提示框 `position: fixed`，出现在标记旁且完整落在视口内（四周 ≥ 8px）。
- **焦点注记**（`#chart [data-testid="focus-note"]`，仅雷达/弦图可见）：`<镇名> · <comp> 分（第 <rank>）`，位于图表左下（桌面 `x=14`、`y=H−10`；紧凑 `x=10`、`y=H−8`），左侧配镇色圆点。
- **锁定数字**：KPI 六组、58/108（53.7%）、54.6、70.9/67.4/60.6/57.8/55.5/55.5/47.8/41.7/34.5、长板/短板/落差（附录 `evidence/oracle.txt` 全量列出 9 镇与 12 指标读数）。

### 4.3 五视图几何（`W` = 图表容器 `clientWidth`，`H` = 420 桌面 / 400 紧凑；紧凑 = `W < 700`）

统一：全部 108 枚标记恒为 `#chart [data-testid="mark"]` 的 `<path>`（同一批 DOM，按镇序 s1→s9 × 指标序 i1→i12 排列），`data-key=<town>-<item>`；圆点 = 圆角矩形特例（`w=h=2r`，圆角半径 `=r`）；标记 `fill`/`stroke`/`stroke-width`/`opacity` 与 `data-*` 同步。

- **样式**：填充——舆图/体检单：达标 `#2F7D5B`、未达标 `#D9583E`；雷达/弦图：镇色（`tokens.towns`）；瀑布：四维色（`tokens.dimensions`）。描边白色；透明度：当前镇 1，其余 舆图 0.78 / 雷达 0.68 / 瀑布 0.62 / 弦图 0.62 / 体检单 0.64；描边宽：当前镇 舆图 1.6、瀑布 1.2、其它 1.5，其余 舆图 1.2 / 雷达 1.0 / 瀑布 0.8 / 弦图 1.0 / 体检单 1.0。选中指标时：该指标 9 枚标记 `opacity=1`、`stroke=#D9583E`、`stroke-width=2.2`，其余全部 `opacity=0.30`、白描边 `0.8`。
- **舆图（map）**：`padL=26/44`（紧凑/桌面；`W>1100` 时 100）、`padR=22/40`（100）、`padT=20/26`、`padB=20/24`；`plotW=W−padL−padR`，`plotH=H−padT−padB`，`labelH=30/38`，`span=plotH−labelH−8`，`ringR=22`（桌面 `max(34, round(0.086H))`）；镇位置 `x=padL+u·plotW`，`y=padT+8+v·span`；第 k 点角度 `−90°+k·30°`，圆心 = 镇位置 + `ringR`×单位向量；半径 `r = dotMin + (q/1000)(dotMax−dotMin)`，`dotMin/dotMax = 2.4/7.0`（紧凑 1.8/4.4）；焦点环 `r=ringR+8`（紧凑 +6），圆心 = 当前镇位置，珊瑚朱描边 1.6、虚线 `3 4`、填充 `rgba` 5%。
- **雷达（radar）**：`cx=W/2`，`cy=H/2+2`（紧凑 +0）；`R = min(0.33H, 160)`（紧凑 `min(0.27W, 96)`）；顶点半径 `rr=R·q/1000`，角度同上；标记半径 当前镇 4.8/紧凑 3.6，其余 3.2/2.5；轴标签半径 `R+20`（紧凑 +16），桌面显示指标全名、紧凑显示短名。9 条闭合折线（`[data-testid="loop"][data-town]`，按镇序 s1→s9）：`stroke/fill` = 镇色；当前镇 `stroke-width=2.6`（紧凑 2.0）、`opacity=1`、`fill-opacity=0.15`；其余 `stroke-width=1.15`（0.9）、`opacity=0.38`（选中指标时 0.16）、`fill-opacity=0.05`。`d` 由当前 12 个顶点中心按指标序闭合重建。
- **瀑布（fall）**：`padL=78/96`，`padR=14/20`，`padT=40/48`，`padB=26/34`，`rowH=plotH/9`；行序 = 展示序；行中心 `cy=padT+(i+0.5)rowH`；块高 11（紧凑）/15；对第 i 行逐项累加 `cum`（百分之一分）：`x = padL + (cum/100)·(plotW/100)`，`w = (c/100)·(plotW/100)`，`y=cy−块高/2`，圆角 2.5；零贡献块 `w=0`、不可见；`cum += c`。色带（`[data-testid="row-band"]`）：`x=padL−6, y=cy−rowH/2+1, w=plotW+12, h=rowH−2, rx=9`，蓝 `#1F5FA8` 7% 不透明度，仅瀑布/体检单可见。综合分终点短竖线（静态层 `[data-testid="fall-total"][data-town]`）：`x = padL + (comp_tenths/10)·(plotW/100)`，长 `blockH+10`。
- **弦图（chord）**：`R_arc = min(0.36H, 0.17W, 200)`（紧凑 `min(0.26W, 92)`）；`R_m = R_arc + 10`（紧凑 +8）；`cx=W/2`，`cy=H/2+2`（紧凑 +0）。弧段 k：起角 `−90°+30k`，从 `起角+1°` 到 `起角+29°` 画半径 `R_arc` 的圆弧（`[data-testid="chord-arc"][data-item]`），`stroke=四维色`、宽 12（紧凑 9）。第 k 段第 j 个镇点（j = 镇序 0..8）：角度 `−90°+30k+2.5°+3.125°·j`，半径 `R_m`；半径 当前镇 4.0/紧凑 3.2，其余 2.6/1.9。9 条弦（`[data-testid="chord"][data-town]`）：从该镇长板标记中心 `p1` 到短板标记中心 `p2`，`M p1 C c1 c2 p2`，`c = 图表中心 + 0.18·(p−图表中心)`；`stroke=镇色`、`fill=none`、`stroke-linecap=round`；宽 `1.6 + (gap/1000)·3.0`（紧凑 `1.2 + (gap/1000)·2.2`）；`opacity`：当前镇 0.92，其余 0.16（选中指标时 0.08）。`d` 每帧由当前标记中心重建。
- **体检单（sheet）**：`padL=58/94`，`padR=32/46`，`padT=50/56`，`padB=16/22`；`colW=plotW/12`，`rowH=plotH/9`；行序 = 展示序；列中心 `padL+(k+0.5)colW`；点半径 `r = dotMin + (q/1000)(dotMax−dotMin) + [当前镇 +0.7（紧凑 0.4）]`，`dotMin/dotMax = 2.2/8.2`（紧凑 1.7/5.8）。色带同瀑布但 `rx=8`。
- **静态层**（`#static-layers` 下 5 个 `<g data-testid="static-<view>">`，当前视图 `opacity=1`、其余 0；无事件）：
  - 舆图：示意底图（框、河、乡道、远山、指北针「N」）、9 个环底圆、`map-label`（镇名，9）+ `map-score`（综合分，9，1 位小数）、图例「达标 / 未达标 / 圆点越大…」、`青梧地区 · 九镇示意（非真实地理）`；当前镇镇名/分数变为珊瑚朱，其余 `#33443D` / `#647770`。
  - 雷达：5 圈十二边形（20/40/60/80/100，`[data-testid="radar-ring"][data-level]`）+ 12 辐轴 + 环值刻度 + 12 个 `radar-axis-label`（桌面全名 / 紧凑短名）+ 左上「相对得分 0–100（外圈 = 100）」。
  - 瀑布：0–100 竖网格与 `fall-tick` 刻度、轴题「加权贡献累加 → 综合分」、9 组 `row-label`/`row-score`、9 条 `fall-total`、四维色图例（桌面）。
  - 弦图：12 弧段 + 12 个 `chord-label`（桌面全名 / 紧凑短名）+ 左上「弦 = 长板 → 短板；弦越粗，落差越大」+ 中心小圆点。
  - 体检单：四维组名（`sheet-dim`，`data-dim`）、12 个短名（`sheet-col`）、顶线 + 3 条分组竖线（`sheet-sep`）、9 组 `row-label`/`row-score`、9 个 `sheet-count`（`x/12`）、「镇 / 综合分」与「达标」表头。
  - 当前镇行/标签高亮：`row-label`、`row-score`、`map-label`、`map-score`、`sheet-count` 中 `data-town` 等于当前镇者 `fill=#D9583E`，其余 `row-label/map-label=#33443D`、`row-score/map-score/sheet-count=#647770`。

### 4.4 DOM 契约（验收自动化依赖）

- **根**：`body[data-view][data-town][data-item][data-animating][data-anim-t][data-playing][data-ready]`（`data-item` 未选时为空串；`data-anim-t` 为缓动进度 0→1，收束为 `1`；`data-ready="true"` 表示初始化完成）。
- **图表**：`svg#chart[data-testid="chart"]`，`viewBox="0 0 W H"`，`width=W`、`height=H`，`role="img"`、`aria-labelledby="chart-heading chart-desc"`；`<h2 id="chart-heading" data-testid="chart-title">`；`<p id="chart-desc" class="sr-only">`。层序：`#static-layers`（5 组）→ `#band-layer`（1 rect）→ `#link-layer`（9 `loop` + 9 `chord`）→ `#ring-layer`（1 circle）→ `#mark-layer`（108 path）→ `#label-layer`（focus-dot + focus-note）。层可加 `<g>` 包装，但 testid 必须命中。
- **标记**：`path[data-testid="mark"][data-key][data-town][data-item][data-x][data-y][data-w][data-h][data-r][data-cx][data-cy][data-opacity][data-visible][data-selected][data-item-selected]`；`data-selected` = 当前镇；`data-item-selected` = 选中指标；`data-visible` = `opacity>0.01 && w>0.05 && h>0.05`。
- **连线**：`path[data-testid="loop"][data-town][data-opacity][data-visible]`、`path[data-testid="chord"][data-town][data-opacity][data-visible]`（各 9 条，镇序 s1→s9；不可见时 `opacity=0`、`data-visible="false"`，`d` 可为空/任意合法路径）。
- **色带 / 焦点环**：`#chart [data-testid="row-band"]`（`x/y/width/height/rx/opacity`、`data-visible`）；`#chart [data-testid="focus-ring"]`（`cx/cy/r/opacity`、`data-visible`、`stroke=#D9583E`、`stroke-dasharray="3 4"`）；`#chart [data-testid="focus-note"]`（`textContent` = 焦点注记，`opacity`、`data-visible`）。
- **控制**：视图 tab `[data-testid="view-tabs"]`（`role="tablist"`）内 5 个 `[data-testid="view-tab"][data-view]`（`role="tab"`、`aria-selected`、`aria-controls="chart"`、roving `tabindex`、`data-view` 顺序 `map,radar,fall,chord,sheet`）；九镇 `[data-testid="town-group"]`（`role="radiogroup"`）内 9 个 `[data-testid="town-btn"][data-town]`（`role="radio"`、`aria-checked`、roving `tabindex`）；图例 `[data-testid="legend"]`（`role="group"`）内 12 个 `[data-testid="legend-item"][data-item]`（`aria-pressed`，顺序 i1..i12，文本 = 短名 + 空格 + 均分）；播放 `[data-testid="play-toggle"]`（`aria-pressed`，文本 `▶ 巡镇` / `⏸ 暂停`）；速度 `select[data-testid="speed-select"]`（值 `0.5/1/2`）；图表交互区 `[data-testid="chart-wrap"]`（`tabindex="0"`、`role="group"`、`aria-label`）。
- **读数**：`chart-title`、`view-eyebrow`、`view-subtitle`、`view-hint`、`insight`、`live-status`、`kpi-<top|low|mean|pass|weak|gap>` 与 `kpi-<key>-sub`、`town-detail`（`town-name`、`town-chip`、`town-tag`、`town-blurb`、`town-rows` 内 `[data-key]` 行）、`item-detail`（`item-name`、`item-chip`、`item-def`、`item-rows` 内 `[data-key]` 行、`clear-item`）、`tooltip`（`.tt-title`、`.tt-l1`、`.tt-l2`）。
- **导出/分享**：`export-svg`、`export-csv`、`copy-link`、`link-status`（`role="status"`）、`toast`（`role="status"`，`hidden` 切换，约 2.2s 自动隐藏）。
- **数据表**：`table-toggle`（`aria-expanded`、`aria-controls="data-table-wrap"`；文本 `展开数据表（108 行 × 12 列）` / `收起数据表`）、`data-table-wrap`（默认 `hidden`）、`table[data-testid="data-table"]`（`caption`、`thead th[scope="col"]` × 12、`tbody tr[data-key=<town>-<item>]` × 108、每行 12 个 `td`）。
- **数据属性同步**：任意稳定态下，`data-x/y/w/h/r/cx/cy/opacity`、`fill`/`stroke`/`stroke-width`/`opacity` 属性、`loop`/`chord` 的 `opacity`/`stroke-width`/`fill-opacity`、色带/焦点环/静态层 `opacity` 必须与当前状态渲染一致；过渡中每帧同步。

### 4.5 动效与播放

- **时长**：视图切换 600ms；换镇 420ms；选/取消指标 260ms；点标记 280ms；一律 `easeOutCubic`（`1−(1−t)³`；`data-anim-t` 暴露缓动输出）。减少动态时全部 0ms、`data-animating` 始终 `false`、`data-anim-t=1`。
- **过渡**：`data-animating="true"` 自状态变更同步置位，收束置 `false`；`data-view/town/item` 同步更新。中帧几何 = 起点 + (终点−起点)×缓动进度（标记 x/y/w/h/r/opacity/stroke-width、色带、焦点环、静态层透明度、连线宽/透明度插值；连线 `d` 由当前标记中心重建；填充/描边颜色在过渡开始时直接切到目标语义色）。`fill` 切换后 `loop`/`chord` 的 `stroke`/`fill` 同步目标镇色。
- **打断**：过渡中再次变更：下一帧从当前插值帧继续（不跳回起点）；快速连点只保留最后目标；收束后 `requestAnimationFrame` 不再排队（空闲 1s 几何不变）。
- **播放**：见 R2.3；手动换镇/切视图/点标记/选指标重置节拍；暂停清除定时器；`body[data-playing]` 与按钮文本/`aria-pressed` 同步；减少动态固定 1200ms/镇（忽略速度选择）且 `data-animating` 始终 `false`。

### 4.6 URL 深链

- 规范格式：`#view=<v>&town=<t>` 或 `#view=<v>&town=<t>&item=<i>`（顺序固定 view、town、item）。
- 初始加载：解析 hash，逐项校验；缺省/非法项回退默认（map / s1 / 无 item），随后写回规范 hash（`history.replaceState`）。例：`#item=i5&town=s9&view=chord` → 生效并写回 `#view=chord&town=s9&item=i5`。
- 应用内操作只 `replaceState`（不增加 `history.length`）；外部改 hash 触发 `hashchange` 后应用新状态并写回规范 hash；非法值逐项回退。
- 切换时长：视图变化 600ms、仅镇变化 420ms、仅指标变化 260ms。

### 4.7 导出契约

- **SVG**：`xmlns="http://www.w3.org/2000/svg"`、`width="1200" height="840" viewBox="0 0 1200 840"`、`role="img"`、`aria-labelledby`、`<title>`/`<desc>`；根带 `data-kind="poster" data-view="<v>" data-town="<t>" data-item="<i 或空>"`。内容：纸白卡 + 珊瑚朱顶条 + 品牌行 + `九镇体检` + `2026 青梧地区宜居指数报告` + 右上「视图 N / 5 · 视图名 — 副题」+「镇名 · 综合 X 分（第 N）· 达标 x/12 [· 已选指标：…]」+ 读图行 + 图表（`translate(0,150)`，以 `W=1200, H=600` 按 §4.3 计算；静态层只含当前视图）+ 图例行 + 数据/虚构声明 + 来源/MIT 行。**只含可见标记**（瀑布 96，其余 108；`data-testid="export-mark"`，含 `data-key/town/item/x/y/w/h/r/opacity/selected`）；所有层与样式用显式 SVG 属性；**无** `<script>`、`<image>`、`foreignObject`、`href`、`url(`、`style=`、`<style>`、事件属性、外链。文件名 `qingwu-checkup-2026-<view>-<town>.svg`。可独立在浏览器打开渲染（无原页面 CSS/JS）。
- **CSV**：`\uFEFF` 开头、CRLF、每字段双引号（内部 `"` 转 `""`）；表头与 108 行 × 12 列：`镇,指标,维度,原始值,单位,达标线,方向,权重(%),相对得分,加权贡献,达标,九镇均值`；行序 = s1→s9 × i1→i12；`原始值` 按 decimals；`达标线` 带 `≥ `/`≤ ` 前缀（不带单位）；`方向` 正向/负向；`相对得分` 1 位；`加权贡献` 2 位；`达标` 达标/未达标；`九镇均值` 1 位；与状态无关。文件名 `qingwu-checkup-2026-readings.csv`。
- **数据表**：同 CSV 的 12 列与行序；`caption` 含「读数」；`th scope="col"`；默认折叠。

### 4.8 响应式与无障碍

- **断点**：图表容器宽 `< 700` → 紧凑布局（`H=400`，`viewBox` 宽 = 容器宽）；视口 `≤ 1120` → 主区单栏、右栏两列；`≤ 1180` → KPI 三列；`≤ 720` → 单栏 + KPI 两列 + tab 5 等分一行 + 九镇 3×3 + 导出按钮整行；`≤ 400` 微调字号。任何视口 `document.documentElement.scrollWidth == window.innerWidth`；数据表仅 `data-table-wrap` 内横滚；尺寸变化时瞬时重排（无过渡）、保持视图/镇/指标/hash/history。
- **桌面 1440×960**：KPI 一行 6 列；图表卡（含 912×420 画布）与 312px 右栏并排、顶部对齐；12 枚图例一行；首屏可见 KPI、图表、九镇按钮与图例；图表卡内不出现裁切/重叠。
- **手机 390×844**：单栏；KPI 2 列 × 3 行；tab 5 等分同一行且高 ≥ 36px；九镇 3×3 且高 ≥ 36px；图例、按钮不越界；空出/触控目标高度 ≥ 34px；数据表展开后仅卡内横滚、页面 `scrollWidth == 390`。
- **无障碍**：跳过链接（`a.skip[href="#main"]`）→ `main#main`；`#chart` 的 `role="img"` 与 `aria-labelledby="chart-heading chart-desc"`；`#chart-desc` 内容随状态同步；tablist/radiogroup/图例 `role=group`/tooltip `role=tooltip`/toast 与播报区 `role=status`；`:focus-visible` 2px 珊瑚朱 `solid` 描边；原生 `button`/`select`。

### 4.9 范围与不做清单

- 不接后端/数据库/账号/登录/多用户；不做实时数据或爬虫；不接第三方图表库/动画库/字体/图片；不做暗色主题、多语言、原生 App；不做真实地理（舆图为虚构示意图）；不替换真实地区/指标/统计；不提供 Docker/云 CI（本机离线 Chromium 等价实跑即可）。
- 不改变 `input/data/*` 的原始读数与 `input/design/tokens.json` 的色值；派生值不得预存进数据文件。

## 交付与自测（给做题者）

- 交付一个仓库/目录：`index.html`、样式、脚本、`data`、`README.md`（运行方式 + 口径 + 自测命令）；建议附 `tests/`（独立复算 + 离线 Playwright）与 `evidence/`（实跑输出、截图、导出样例）。
- 运行环境：任意近期桌面 Chromium，`file://` 直接打开；零构建、零网络、零环境变量；不要求 Docker/CI。
- 自测建议：`python -m pytest -q`（或等价脚本）；对 §4 每条契约给出可核对断言；证据写明环境与未验证范围。

## 验收方式（客户 / 验收方）

1. 四部分齐全（本 brief、`input/`、参考成品、`rubric.md`）并在一个目录/仓库。
2. 参考成品在干净环境可启动运行、与原始需求逐条对应、达可交付水准。
3. `rubric.md` 对视觉、功能、定量结果各有可判定的「是 / 否」条件，并有反例与验收原文对照。
4. 附素材来源与授权说明（覆盖训练并允许改写）。
5. 属「图表切换过渡 · Visual Coding SVG 与动画 · 专家」场景与题型，不与其他单重复。
