# 九镇体检 · 2026 青梧地区宜居指数报告 —— 验收 rubric

> 用途：验收方对本题包（四部分 + 参考成品 + 证据）逐条判定「是 / 否」。**36 条**：视觉动效 V1–V8、功能交互 F1–F12、定量结果 Q1–Q10、来源合规 S1–S6；每条给「是」的达标条件、反例（不通过示例）与自动用例（`tests/test_story.py`）。
> 判定：**P0 共 32 条**（标 ●）必须全部「是」；36 条中「是」≥ 33 条 → 通过。非 P0（V1、V2、V8、F6）允许人工复核视觉观感，但若给出「否」须写明理由。
> 证据：`evidence/tests.txt`（46 passed）、`evidence/oracle.txt`、`evidence/summary.md`、`evidence/*.png|svg|csv`、`evidence/MANIFEST.sha256`。

## 一、视觉与动效（V1–V8）

| # | 判定（是 / 否） | 反例（不通过示例） | 自动用例 |
| --- | --- | --- | --- |
| V1 ○ | 是：默认态（1440×960）呈现「年度体检报告」气质——冷调纸白底、纯白卡、深林墨正文、珊瑚朱唯一强强调、六 KPI 一行、图表卡与右栏并排、体检章与页脚完整；无营销感叹句、无模板化堆砌。 | 否：高饱和渐变/暗色霓虹/彩色块堆叠/圆角卡片无层级/标题与数字风格割裂。 | `test_kpis_and_default_story`、`test_desktop_layout_single_screen` |
| V2 ○ | 是：五视图视觉语言互不相同且可一眼区分——舆图（十二点环 + 示意底图）、雷达（12 轴九折线）、瀑布（维度色块阶梯）、弦图（弧带 + 弦）、体检单（9×12 点阵）；同一视图内元素不拥挤、不遮挡。 | 否：五视图只是同一柱状图换配色/换排序；点环与雷达折线视觉同构；标签压住图形。 | `test_static_layers_content`、`test_radar_geometry_and_loops`、`test_fall_geometry_zero_blocks_and_totals`、`test_chord_geometry_and_chords`、`test_sheet_geometry_counts` |
| V3 ● | 是：颜色纪律一致——达标 `#2F7D5B` / 未达标 `#D9583E`（舆图、体检单一致）；四维色 `#2C5F8A/#C9812F/#7A5EA8/#4E8A3E` 只用于维度（瀑布块、弦图弧、体检单组名）；镇色九枚只用于镇（雷达折线与弦、弦图点）；token 与引擎调色板逐值一致。 | 否：达标色随视图变化；用镇色编码达标；四维色乱入镇折线；token 与页面实际色不一致。 | `test_map_geometry_oracle`、`test_sheet_geometry_counts`、`test_csp_no_inline_and_engine_contract` |
| V4 ● | 是：当前镇在五视图均被突出——舆图焦点虚线圈 + 镇名/分数变珊瑚朱；雷达折线加粗（2.6 / 紧凑 2.0）并填充 0.15；瀑布/体检单行色带 + 行名变珊瑚朱；弦图当前弦 0.92 不透明度、端点放大；切换后高亮随状态迁移。 | 否：当前镇与其它镇同样淡显；只有按钮高亮、图上无指示；多个镇同时「选中」。 | `test_kpis_and_default_story`、`test_town_switch_and_tie_rank`、`test_chord_geometry_and_chords`、`test_radar_geometry_and_loops` |
| V5 ● | 是：视图/换镇切换时 108 枚标记连续变形为同一批 `<path>` 的几何插值（不重建 DOM）；连线（雷达折线/弦）由当前标记中心逐帧重建并随变形移动；中帧严格位于起终点之间且比例 = 缓动输出。 | 否：整层 opacity 硬切/淡入淡出冒充过渡；切换瞬间 DOM 重建（标记数量短暂变化）；连线停在旧位置。 | `test_transition_timing_easing_and_midframe`、`test_interrupt_and_rapid_switch_no_residual`、`test_all_view_pairs_end_states` |
| V6 ● | 是：静态层交叉淡化（目标视图 0→1、旧视图 1→0）；色带/焦点环/注记连续移动；填充/描边颜色在过渡开始即切目标语义色；收束后无残留 rAF（空闲 1s 几何与层不透明度不变）。 | 否：切换后旧视图静态层仍可见；色带瞬移；空闲时仍有 rAF 在重绘或几何漂移。 | `test_transition_timing_easing_and_midframe`、`test_interrupt_and_rapid_switch_no_residual` |
| V7 ● | 是：1440×960 首屏布局成立——6 KPI 一行 6 列、图表卡 ≥ 800px 宽与 312px 右栏并排对齐、912×420 画布、12 枚图例一行、九镇按钮一行、首屏内图表/九镇/图例完整可见、无整页横滚。 | 否：KPI 折行；右栏掉到图表下方；图例溢出或折成两行；首屏看不到图表/图例。 | `test_desktop_layout_single_screen`、`test_resize_preserves_state_and_geometry` |
| V8 ○ | 是：390×844 手机视觉成立——单栏、KPI 2 列 × 3 行、tab 5 等分一行、九镇 3×3、图例换行不越界、紧凑图表 344×400 不拥挤；整页 `scrollWidth == 390`。 | 否：整页横向滚动；tab 挤成两行；九镇按钮 9 行单列；紧凑图标签越界或被裁切。 | `test_mobile_layout_and_compact_geometry`、`test_resize_preserves_state_and_geometry` |

## 二、功能与交互（F1–F12）

| # | 判定（是 / 否） | 反例（不通过示例） | 自动用例 |
| --- | --- | --- | --- |
| F1 ● | 是：视图 tab 五枚可点击切换（舆图/雷达/瀑布/弦图/体检单）；`chart-title`、`view-eyebrow`、`view-subtitle`、`view-hint`、`#chart-desc` 与当前视图同步；`data-view` 立即更新；`statics` 仅当前视图为 1。 | 否：点击无反应；标题不换；旧视图静态层仍显示；tab 的 `aria-selected` 不更新。 | `test_keyboard_tabs_and_towns`、`test_insight_all_views_and_towns`、`test_static_layers_content` |
| F2 ● | 是：九镇按钮切换当前镇；标题、看点、镇街档案、指标档案（未选指标时随镇短板变化）、焦点环/色带/折线/弦、高亮标签、hash 全部更新；已选指标保留。 | 否：档案仍显示旧镇；高亮不移动；切换镇后选中的指标被清空；hash 不更新。 | `test_town_switch_and_tie_rank`、`test_marker_click_sets_town_and_item_toggle` |
| F3 ● | 是：点图例选中指标：该指标 9 枚标记 `stroke=#D9583E`、`opacity=1`、`item-selected=true`，其余 96 枚 `opacity=0.30`、白描边；雷达非当前镇折线 0.16、弦图非当前弦 0.08；指标档案切到该指标、chip 为「已选指标 · 维度」；再点取消并恢复。 | 否：只改图例样式不改图；被选指标标记未满透明；取消后残留描边；指标档案仍显示短板。 | `test_item_selection_and_clear`、`test_click_timings_260_and_280` |
| F4 ● | 是：点标记 = 切到该镇 + 选中该指标；再点同一标记 = 取消指标、保留该镇；点其它镇的同一指标 = 换镇保留指标；一律 280ms 过渡。 | 否：点击标记只改指标不换镇；再点同一标记把镇也重置；点其它镇同指标把指标清掉。 | `test_marker_click_sets_town_and_item_toggle`、`test_click_timings_260_and_280` |
| F5 ● | 是：选中指标时 `clear-item` 可见，点击或按 `Esc` 取消指标、保留当前镇，按钮重新隐藏；提示框同时隐藏；`Esc` 不改变视图/镇。 | 否：清除按钮常显；`Esc` 把镇重置为松渡镇；`Esc` 后 tooltip 仍显示。 | `test_item_selection_and_clear`、`test_keyboard_chart_shortcuts`、`test_tooltip_exact_hover_and_esc` |
| F6 ○ | 是：悬停任一标记出现 tooltip，三行内容与 oracle 逐字一致（镇/指标、读数/得分/贡献、达标判定/达标线/均值/权重），完整落在视口内；移出、切状态或 `Esc` 时隐藏。 | 否：tooltip 缺行/数字错；贴边被裁切；移出后仍停留；悬停不出现。 | `test_tooltip_exact_hover_and_esc` |
| F7 ● | 是：播放按钮 `▶ 巡镇`/`⏸ 暂停` 切换，`aria-pressed` 与 `data-playing` 同步；1× 1400ms、2× 700ms、0.5× 2800ms/镇；`s9→s1` 回绕；暂停即停；播放中手动换镇/切视图重置节拍；减少动态固定 1200ms/镇且无过渡。 | 否：速度选择无效；到 s9 停住不回绕；暂停后仍推进；手动换镇后旧计时器立刻把镇切走。 | `test_playback_speed_loop_reset_pause`、`test_reduced_motion_instant_and_play` |
| F8 ● | 是：视图 tab 与九镇 radiogroup 支持 `←/→/Home/End` 回绕、焦点随选中、roving tabindex；图表区聚焦后 `1–5` 切视图、`←/→` 换镇、`Home/End` 首末镇、`Space`/`P` 播放、`Esc` 清指标；焦点在按钮/下拉上时数字键不抢事件。 | 否：方向键不移动焦点；选中项 tabindex 不变；按 `1–5` 触发两次；焦点在按钮上按 `2` 误切视图。 | `test_keyboard_tabs_and_towns`、`test_keyboard_chart_shortcuts` |
| F9 ● | 是：`#view&town[&item]` 顺序固定；加载恢复；非规范顺序写回规范；非法项逐项回退并写回；`hashchange` 生效；应用内全部 `replaceState`（history 长度不变）。 | 否：非法 view 导致空白/报错；`item` 在前不生效；每次操作 `pushState` 使 history 增长；hashchange 不更新页面。 | `test_deeplink_initial_partial_and_invalid`、`test_hashchange_applies_and_writes_back`、`test_history_replace_not_push` |
| F10 ● | 是：复制链接写入含 hash 的完整 `location.href`；成功时 `link-status` 含「链接已复制」与 URL、toast 显示并在约 2.2s 后隐藏；clipboard 拒绝或缺失时降级为「复制失败：请手动复制地址栏链接…」+ toast 提示，不静默失败。 | 否：复制的是无 hash 的地址；失败无提示；toast 永不消失。 | `test_copy_link_success_and_failure` |
| F11 ● | 是：数据表默认折叠；`table-toggle` 展开后 108 行 × 12 列逐格 = oracle，`aria-expanded`/文本/`hidden` 同步；`caption` 含「读数」、`th scope="col"` × 12；再点折叠；状态切换不影响表格顺序。 | 否：表行数不足/串行；单元格格式错（相对得分 2 位/贡献 1 位）；展开后 `aria-expanded` 仍 false。 | `test_table_toggle_and_rows` |
| F12 ● | 是：导出 SVG 五视图均为 1200×840 自包含海报，文件名 `qingwu-checkup-2026-<view>-<town>.svg`，只含可见标记（fall 96、其余 108），含静态层/图例/来源/虚构声明，无禁用元素，可独立打开渲染；导出 CSV 为 108 行 × 12 列、BOM+CRLF+全引号、逐字节 = oracle、与状态无关。 | 否：导出含 `<script>`/外链/`style=`；fall 导出包含零宽块；SVG 缺当前镇/已选指标；CSV 随视图变化或 BOM 缺失。 | `test_export_svg_all_views_self_contained`、`test_export_csv_exact_and_state_independent`、`test_default_export_svg_and_csv_evidence_shape` |

## 三、定量结果（Q1–Q10）

| # | 判定（是 / 否） | 反例（不通过示例） | 自动用例 |
| --- | --- | --- | --- |
| Q1 ● | 是：相对得分 = 九镇极差归一（负向反向，1 位小数）；加权贡献 = 相对得分 × 权重 ÷ 100（2 位小数）；综合分 = 十二项贡献之和（1 位小数）；全部整数定点半入，页面 = oracle（9 镇综合分 70.9/67.4/60.6/57.8/55.5/55.5/47.8/41.7/34.5）。 | 否：用绝对达标线当相对分；综合分直接对未舍入贡献求和后与页面不一致（如茶岭镇 70.93 显示 70.9 之外的值）；浮点误差导致 ±0.1。 | `test_oracle_boundaries_ties_and_thresholds`、`test_fall_geometry_zero_blocks_and_totals` |
| Q2 ● | 是：瀑布中块宽 = 加权贡献、块起点 = 前项累计；茶岭镇 12 块宽之和 70.93，半入即综合分 70.9，终点短竖线画在 70.9；每行累加终点 = 该镇综合分。 | 否：块宽按相对得分（未乘权重）或按原始值；起点不连续；终点竖线与综合分标签不符。 | `test_fall_geometry_zero_blocks_and_totals`、`test_oracle_boundaries_ties_and_thresholds` |
| Q3 ● | 是：排名并列同名次、后续跳号；展示序并列按镇序（柳坪 s8 在桃溪 s9 前）；柳坪/桃溪同为 55.5、并列第 5，竹汀第 7、芦湾第 8、杏坂第 9；镇街档案 `rank` 与 chip 同步。 | 否：柳坪第 5、桃溪第 6（未并列）；竹汀也第 6（未跳号）；展示序把桃溪排在柳坪前。 | `test_town_switch_and_tie_rank`、`test_oracle_boundaries_ties_and_thresholds` |
| Q4 ● | 是：达标按各指标绝对达标线与方向判定（正向 ≥、负向 ≤，含端点）：桃溪 `i10` 88.0 达标、杏坂 `i4` 38.0 达标；茶岭 `i1` 9.1、松渡 `i6` 74、松渡 `i9` 4.4、柳坪 `i7` 78.5、桃溪 `i12` 82 均未达标；页面点色/档案/看点与 oracle 一致。 | 否：用相对得分 ≥60 代替达标线；端点 88.0 判未达标；负向指标方向写反。 | `test_oracle_boundaries_ties_and_thresholds`、`test_sheet_geometry_counts` |
| Q5 ● | 是：长板/短板 = 相对得分最高/最低指标，并列取指标序小者：茶岭长板 i6、桃溪长板 i4、柳坪长板 i1；桃溪短板 i1、芦湾短板 i4、杏坂短板 i10；页面 `town-detail` 与看点逐字一致。 | 否：并列时随机/按权重取；长板取原始值最大；短板取权重最高。 | `test_town_switch_and_tie_rank`、`test_oracle_boundaries_ties_and_thresholds` |
| Q6 ● | 是：落差 = 长板相对得分 − 短板相对得分；九镇最大落差桃溪镇 100.0（唯一最大），弦图桃溪弦最粗（4.6）、其余按 1.6+落差×3.0；松渡落差 18.4；弦宽序与落差序一致。 | 否：用原始值差当落差；弦宽不随落差变化；最大落差镇不是桃溪。 | `test_chord_geometry_and_chords`、`test_oracle_boundaries_ties_and_thresholds` |
| Q7 ● | 是：零贡献块 = 加权贡献为 0 的块：桃溪 4、芦湾 6、杏坂 2，合计 12；瀑布视图 `w=0`、`data-visible=false`，可见 96/108；其余四视图 108 枚全部可见（含 0 分点）；导出 SVG 在 fall 只含 96 枚。 | 否：零贡献块仍给最小宽度导致可见 108；隐藏 0 分点（其余视图 <108 可见）；导出未过滤零宽块。 | `test_fall_geometry_zero_blocks_and_totals`、`test_export_svg_all_views_self_contained` |
| Q8 ● | 是：六 KPI、45 条本镇看点、9 组镇街档案、108 组指标档案与 oracle 逐字一致（含 58/108、53.7%、54.6、70.9、45.4、100.0 等全部数字与中文标点）。 | 否：看点漏写当前镇关键数字；KPI 与档案不一致；`八镇/11 项/55/108` 之类计数错；标点/空格与 oracle 不一致。 | `test_insight_all_views_and_towns`、`test_kpis_and_default_story` |
| Q9 ● | 是：五视图全部 108 枚标记 `x/y/w/h/r/cx/cy/opacity`、9 条连线（宽/透明/填充透明）、色带、焦点环与静态层透明度与 oracle 在桌面 912×420 与手机 344×400 两种画布上误差 ≤ 0.02px；`fill`/`stroke` 逐枚一致。 | 否：点环/雷达顶点/块宽/点阵位置偏差 >0.1px；紧凑布局仍用桌面尺寸；连线宽/透明度不符。 | `test_map_geometry_oracle`、`test_radar_geometry_and_loops`、`test_fall_geometry_zero_blocks_and_totals`、`test_chord_geometry_and_chords`、`test_sheet_geometry_counts`、`test_mobile_layout_and_compact_geometry` |
| Q10 ● | 是：CSV 108 行 × 12 列与数据表逐格等于 oracle——列序、镇序、指标序、`原始值` 小数位（0/1）、`达标线`（≥/≤）、`方向`、`权重`、`相对得分`（1 位）、`加权贡献`（2 位）、`达标`、`九镇均值`（始终 1 位）；CSV 逐字节 = `oracle.csv_text()`。 | 否：均值按指标小数位截断（75.3→75）；负向达标线写成 ≥；CSV 行序按综合分排序；缺 BOM/CRLF。 | `test_export_csv_exact_and_state_independent`、`test_table_toggle_and_rows` |

## 四、来源、合规与交付（S1–S6）

| # | 判定（是 / 否） | 反例（不通过示例） | 自动用例 |
| --- | --- | --- | --- |
| S1 ● | 是：四部分齐全并放一个目录/仓库——`brief.md`（R1–R3 + §4）、`input/`（数据/设计/生成器/说明）、`reference/`（可运行成品）、`rubric.md`；另有 README/SOURCES/LICENSE/identify/tests/evidence。 | 否：缺任一整块；四部分散落多处不可一站式核验；参考成品缺源码。 | `test_four_parts_present`、`test_readme_commands_and_limits` |
| S2 ● | 是：素材来源可追溯、全部虚构合成——镇名/指标/读数/文案无真实地区/机构/个人数据；生成器固定常量表可重建；参考成品无第三方库/外链/外部字体/图片/真实数据。 | 否：混入真实城市/真实统计/真实人名；引用 CDN 字体或 ECharts；数据文件含来源不明内容。 | `test_sources_license_and_compliance`、`test_data_integrity` |
| S3 ● | 是：MIT License + 授权说明覆盖 AI 模型训练、评测与改写加工（含再分发/商用），须保留版权与许可；SOURCES 逐项列出来源与授权映射。 | 否：无 LICENSE；只允许「学习使用」不允许训练；SOURCES 未提授权范围。 | `test_sources_license_and_compliance`、`test_identify_and_cross_package_dedup` |
| S4 ● | 是：`generate.py --check` 逐字节一致；数据文件与 `data.js` 只含原始读数（无派生字段）；`oracle.py` 只读 `input/data/` 独立复算并与页面/CSV 一致；设计稿 `make_design.py --check` 与默认态逐字节一致。 | 否：派生值预存进 CSV/JSON；oracle 引用 reference 代码；设计稿与成品不符。 | `test_generator_reproducible_and_raw_only`、`test_oracle_boundaries_ties_and_thresholds`、`test_design_assets_and_tokens` |
| S5 ● | 是：与同批「图表切换过渡」题包不重复——逐文件 SHA-256 0 相同；视图 id 集合 `map/radar/fall/chord/sheet` 与同批无交集；主题词（九镇体检/青梧地区/宜居指数/松渡镇/茶岭镇/桃溪镇/文体设施密度/青梧规划院）0 命中；场景（市政体检）、数据（9 镇 × 12 指标）、视图家族（十二点环/12 轴雷达/加权贡献瀑布/长短板弦图/达标点阵）与视觉（冷调纸白 + 深林墨 + 珊瑚朱）均不同。 | 否：与同批某包逐字节相同文件 >0；沿用「8 实体 × 12 月」+ 折线/堆叠/气泡/名次等既有视图组合；同一视觉体系。 | `test_identify_and_cross_package_dedup` |
| S6 ● | 是：证据齐备——`evidence/tests.txt` 实跑 46 passed、`oracle.txt`、`summary.md`（含未验证范围）、五视图桌面截图 + 选中态 + 手机整页、导出 SVG/CSV 样例与独立渲染图、`cross-check.txt`、`identify.txt`、`MANIFEST.sha256`（`--check` 一致）；README 写明运行/复跑/限制。 | 否：只贴截图不贴实跑输出；证据缺导出样例；未声明未验证范围（如 Linux/Docker）；清单与磁盘不一致。 | `test_evidence_bundle_and_manifest`、`test_offline_boot_no_network` |

## 五、验收原文对照（ClawHunt #12269 五条）

| # | 验收原文 | 本包落点 | 对应用例 |
| --- | --- | --- | --- |
| 1 | 一道完整的「图表切换过渡·Visual Coding SVG 与动画·专家」题：原始需求、输入素材、参考成品、rubric 四部分齐全，放一个目录/仓库。 | `brief.md`（R1–R3 + §4）、`input/`、`reference/`、`rubric.md`；README 导览 | `test_four_parts_present`、`test_readme_commands_and_limits`、`test_evidence_bundle_and_manifest` |
| 2 | 参考成品能在干净环境启动运行，与原始需求逐条对应，达可交付水准。 | 离线单页 + 46 项测试 + 截图/导出/渲染证据 + `oracle.txt`；`file://` 直开零请求零报错 | `test_offline_boot_no_network`、`test_kpis_and_default_story`、`test_map_geometry_oracle`、`test_radar_geometry_and_loops`、`test_fall_geometry_zero_blocks_and_totals`、`test_chord_geometry_and_chords`、`test_sheet_geometry_counts`、`test_transition_timing_easing_and_midframe`、`test_all_view_pairs_end_states`、`test_mobile_layout_and_compact_geometry` |
| 3 | rubric 对视觉、功能、定量结果各有可判定（是/否）的达标条件。 | `rubric.md` 36 条（V8/F12/Q10/S6）+ 每条反例 + P0 32 条 + 验收原文对照 + 边界样例 | `test_rubric_yes_no_items_and_mapping`、`test_oracle_boundaries_ties_and_thresholds`、`test_export_csv_exact_and_state_independent` |
| 4 | 附素材来源与授权说明（覆盖训练并允许改写）。 | `SOURCES.md`、`LICENSE`（MIT，含训练/评测/改写条款）；全部虚构原创；无外链/第三方库 | `test_sources_license_and_compliance`、`test_design_assets_and_tokens`、`test_generator_reproducible_and_raw_only` |
| 5 | 属指定场景与题型，不与其他单重复。 | 场景：图表切换过渡（同一批 108 标记连续变形）；题型：Visual Coding SVG 与动画；`cross-check.txt` 0 相同、视图无交集、主题词 0 命中 | `test_identify_and_cross_package_dedup`、`test_interrupt_and_rapid_switch_no_residual`、`test_stress_rapid_interactions` |

## 六、边界样例（供人工复核）

1. **综合分并列**：柳坪镇 55.5（第 5）与桃溪镇 55.5（第 5）→ 竹汀镇 47.8（第 7）跳号；镇街档案 `rank` 与 chip 同步。
2. **原始并列**：通勤时长 松渡 = 杏坂 = 38.0 分钟 → 相对得分 58.3、加权贡献 5.25 相同；杏坂 38.0 ≤ 40.0 达标、茶岭 34.0 达标，松渡 38.0 达标（三镇同项）。
3. **阈值端点**：桃溪 `i10` 88.0% = 88.0（≥）达标；茶岭 `i1` 9.1 > 9.0 未达标；松渡 `i6` 74（差 1）、`i9` 4.4（差 0.1）未达标；柳坪 `i7` 78.5 未达标；桃溪 `i12` 82 未达标。
4. **长/短板并列**：茶岭长板 4 项并列 → i6；桃溪长板 5 项并列 → i4、短板 4 项并列 → i1；芦湾短板 6 项并列 → i4；杏坂短板 2 项并列 → i10；柳坪长板 2 项并列 → i1。
5. **零贡献**：桃溪（i1/i2/i3/i11）、芦湾（i4–i9）、杏坂（i10/i12）→ 瀑布 96 可见 / 12 不可见；导出 fall 96 枚；其余视图与导出 108 枚。
6. **极值**：茶岭 70.9（最高，第 1）、杏坂 34.5（最低，第 9）；桃溪落差 100.0（最大）、松渡 18.4（最小）；茶岭长板 100.0、桃溪短板 0.0。
7. **档案**：未选指标时显示当前镇短板；选指标后 chip 变「已选指标 · 维度」、`clear-item` 出现；`Esc` 清指标保留镇。
8. **深链**：`#item=i5&town=s9&view=chord` → 生效并写回 `#view=chord&town=s9&item=i5`；`#view=nope&town=zz&item=i99` → `#view=map&town=s1`；空 hash → `#view=map&town=s1`。
9. **手机**：390×844 下 `svgW=344, svgH=400`、`scrollWidth=390`；数据表展开仅卡内横滚；tab 5 等分、九镇 3×3、KPI 2 列。
10. **导出**：`qingwu-checkup-2026-map-s7.svg` 等五视图均 1200×840；`qingwu-checkup-2026-readings.csv` 逐字节 = oracle（BOM+CRLF+全引号，109 行）。
11. **减少动态**：切视图/换镇/选指标 0ms 瞬时（`data-animating=false`）；播放固定 1200ms/镇且无过渡。
12. **打断**：雷达→瀑布中途切入弦图，下一帧从当前帧继续；连点后最终 = 最后目标，空闲 1s 几何不变。

## 七、P0 达标线

- **P0（32 条，标 ●）**：V3–V7、F1–F5、F7–F12、Q1–Q10、S1–S6 必须全部为「是」。
- **非 P0（4 条，标 ○）**：V1、V2、V8、F6——允许验收方人工复核；如判「否」须写明具体视觉/观感理由（例如首屏拥挤、颜色纪律破坏），且不影响其余 32 条自动判定。
- **总判定**：36 条中「是」≥ 33 条 **且** P0 全部「是」→ 通过；否则不通过。

## 八、rubric 自检反例（抽检 rubric 本身是否可判定）

验收方可用下列「注入式反例」抽检：若把对应错误注入参考成品，对应条目必须判「否」，否则该条不可判定、需退回 rubric：

| 注入的错误 | 应判「否」的条目 | 判定依据（自动用例） |
| --- | --- | --- |
| 五视图任一标记数 107/108（漏渲染 1 枚） | Q9、V5 | `test_map_geometry_oracle`、`test_transition_timing_easing_and_midframe`（标记数 108 断言） |
| 瀑布视图零贡献块仍给最小宽度（可见 108） | Q7、V2 | `test_fall_geometry_zero_blocks_and_totals`（96 可见 / 12 个 w=0） |
| 视图切换 601ms 才收束，或 520ms 已收束 | V5、V6 | `test_transition_timing_easing_and_midframe`（520ms 仍动 / 620ms 收束） |
| 综合分并列写成第 5/第 6（未并列或未跳号） | Q3 | `test_town_switch_and_tie_rank`、`test_oracle_boundaries_ties_and_thresholds` |
| 达标总数 59/108 或均值 54.7 | Q1、Q8 | `test_kpis_and_default_story`、`test_insight_all_views_and_towns` |
| 九镇均值按指标小数位截断（i6 75.3 → 75） | Q10 | `test_export_csv_exact_and_state_independent` |
| 手机 390 宽出现整页横滚（scrollWidth=391） | V8、F11 | `test_mobile_layout_and_compact_geometry` |
| 五视图只实现 4 种，或只换配色不换编码 | V2、F1 | `test_static_layers_content`、`test_insight_all_views_and_towns` |
| 授权只写「仅限学习使用」、不含训练/评测/改写 | S3 | `test_sources_license_and_compliance` |
| 与同批某包逐字节相同文件 ≥1 | S5 | `test_identify_and_cross_package_dedup`、`cross-check.txt` |

> 每类 V / F / Q / S 的逐条反例已写在第一至四节「反例（不通过示例）」列；本表用于抽检 rubric 本身的灵敏度（例如 V8/F12/Q10/S6 各取一条注入）。

## 九、复跑

```sh
python input/generate.py --check
python input/design/make_design.py --check
python -m pytest -q                       # 期望：46 passed
python tests/manifest.py --check
```
