# -*- coding: utf-8 -*-
"""九镇体检 · 2026 青梧地区宜居指数报告 —— 数据生成器（唯一数据源）。

用法（包根）：
    python input/generate.py           # 生成 input/data/* 与 reference/data.js
    python input/generate.py --check   # 只校验，不写盘；与生成结果逐字节一致才返回 0

设计：
  - 固定常量表（TOWNS / INDICATORS / VALUES），无随机、无时间依赖、无外部库。
  - 只生成「原始读数」；相对得分、加权贡献、综合分、排名、达标、档案、看点等派生值
    一律由 reference/engine.js 与 tests/oracle.py 按 brief.md §4 的定点整数公式实时计算，
    不写入任何数据文件（`--check` 会拦截把派生值塞进数据文件的行为）。
  - 全部镇名、指标、读数与文案均为虚构合成；不含任何真实地区、机构或统计口径。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "input" / "data"
DATA_JS = ROOT / "reference" / "data.js"

# ---------------------------------------------------------------------------
# 固定常量表（唯一数据源）
# ---------------------------------------------------------------------------

META = {
    "id": "qingwu-nine-towns-checkup",
    "title": "九镇体检",
    "subtitle": "2026 青梧地区宜居指数报告",
    "brand": "青梧规划院",
    "brandEn": "QINGWU PLANNING INSTITUTE",
    "year": 2026,
    "region": "青梧地区",
    "edition": "2026 年度体检 · 虚构样本",
    "release": "2026-12-22",
    "townCount": 9,
    "indicatorCount": 12,
    "readingCount": 108,
    "defaultView": "map",
    "defaultTown": "s1",
    "views": [
        {"id": "map", "name": "舆图", "en": "ATLAS", "subtitle": "九镇体检舆图 · 一镇一环"},
        {"id": "radar", "name": "雷达", "en": "RADAR", "subtitle": "十二维相对得分 · 九镇轮廓"},
        {"id": "fall", "name": "瀑布", "en": "CASCADE", "subtitle": "十二项加权贡献如何累加成综合分"},
        {"id": "chord", "name": "弦图", "en": "CHORD", "subtitle": "长板与短板的距离"},
        {"id": "sheet", "name": "体检单", "en": "SCORECARD", "subtitle": "九镇 × 十二项达标对照"},
    ],
    "dimensions": [
        {"id": "H", "name": "居住", "weight": 25},
        {"id": "M", "name": "出行", "weight": 25},
        {"id": "S", "name": "服务", "weight": 25},
        {"id": "E", "name": "环境", "weight": 25},
    ],
    "speeds": [0.5, 1, 2],
    "transition": {"view": 600, "town": 420, "item": 260, "click": 280},
    "play": {"baseMs": 1400, "reducedMs": 1200},
    "note": "虚构合成数据，仅用于 Visual Coding 出题与评测；镇名、指标与读数均不对应真实统计。",
}

# id, 镇名, 定位标签, 一句话, u, v（地图归一化坐标，0–1）
TOWNS = [
    ("s1", "松渡镇", "河港老镇", "河港渡口，通勤尚可，慢行与文体各差一点", 0.235, 0.235),
    ("s2", "石泉镇", "山麓新城", "住房宽敞、空气好，公共服务是短板", 0.455, 0.155),
    ("s3", "梅坞镇", "文旅名镇", "学位与医疗强，房价与租金偏高", 0.690, 0.205),
    ("s4", "竹汀镇", "竹洲新区", "学位好，住房与租金偏紧", 0.865, 0.455),
    ("s5", "芦湾镇", "芦荡远郊", "住房宽裕，出行与公共服务偏弱", 0.775, 0.790),
    ("s6", "茶岭镇", "茶山慢城", "环境与慢行最好，医疗覆盖不足", 0.575, 0.805),
    ("s7", "杏坂镇", "杏坡工镇", "房价友好，空气与噪声拖后腿", 0.355, 0.805),
    ("s8", "柳坪镇", "柳岸水乡", "住房与租金友好，学位覆盖不足", 0.150, 0.665),
    ("s9", "桃溪镇", "中心城区", "出行与服务最强，住房最紧", 0.400, 0.490),
]

# id, 指标名, 短名, 维度, 单位, 方向(+1 正向 / -1 负向), 权重%, 达标线, 小数位, 口径定义
INDICATORS = [
    ("i1", "房价收入比", "房价", "H", "倍", -1, 9, 9.0, 1, "家庭年收入与住房总价之比，越低越好"),
    ("i2", "人均住房面积", "住房", "H", "㎡", 1, 8, 32.0, 1, "常住人口人均住房建筑面积"),
    ("i3", "租金收入比", "租金", "H", "%", -1, 8, 25.0, 1, "月租金中位数占家庭月收入之比，越低越好"),
    ("i4", "通勤时长", "通勤", "M", "分钟", -1, 9, 40.0, 1, "单程通勤时间中位数，越低越好"),
    ("i5", "公交站点覆盖", "公交", "M", "%", 1, 8, 80.0, 0, "500 米内设公交站点的居住用地占比"),
    ("i6", "慢行友好度", "慢行", "M", "分", 1, 8, 75.0, 0, "步行与骑行环境综合评分（百分制）"),
    ("i7", "学位覆盖率", "学位", "S", "%", 1, 9, 90.0, 1, "义务教育学位供给覆盖率"),
    ("i8", "医疗15分钟可达", "医疗", "S", "%", 1, 8, 85.0, 1, "15 分钟可达基层医疗机构的常住人口占比"),
    ("i9", "文体设施密度", "文体", "S", "个/万人", 1, 8, 4.5, 1, "每万人拥有文体设施数量"),
    ("i10", "空气质量优良率", "空气", "E", "%", 1, 9, 88.0, 1, "全年空气质量优良天数占比"),
    ("i11", "人均公园绿地", "绿地", "E", "㎡", 1, 8, 12.0, 1, "常住人口人均公园绿地面积"),
    ("i12", "夜间噪声达标率", "噪声", "E", "%", 1, 8, 90.0, 0, "夜间功能区噪声达标监测点占比"),
]

# 原始读数：行 = 指标（i1..i12），列 = 镇（s1..s9）
VALUES = {
    "i1": [9.8, 8.6, 12.4, 11.5, 8.4, 9.1, 8.2, 7.9, 12.8],
    "i2": [33.5, 40.2, 34.0, 30.4, 36.4, 37.8, 31.6, 39.2, 27.2],
    "i3": [24.6, 21.8, 28.4, 30.0, 20.2, 23.5, 22.9, 19.2, 31.2],
    "i4": [38.0, 32.0, 36.0, 45.5, 52.0, 34.0, 38.0, 43.0, 28.0],
    "i5": [82, 71, 88, 84, 63, 74, 76, 68, 92],
    "i6": [74, 69, 82, 79, 61, 87, 65, 76, 85],
    "i7": [89, 80, 95, 93, 76, 85, 82, 78.5, 97],
    "i8": [84, 72, 93, 88.5, 70, 79, 76, 82, 96],
    "i9": [4.4, 3.6, 5.8, 5.0, 2.8, 4.1, 3.9, 3.3, 6.2],
    "i10": [91, 95, 93, 88.5, 94, 97, 80, 92, 88],
    "i11": [13.6, 16.2, 14.8, 11.0, 15.5, 17.0, 9.2, 13.0, 8.4],
    "i12": [89, 93, 91, 86, 92, 95, 78, 89, 82],
}


def fmt_value(v: float, decimals: int) -> str:
    return f"{v:.{decimals}f}"


def build_meta() -> dict:
    return META


def build_towns() -> list[dict]:
    return [
        {"id": tid, "name": name, "tag": tag, "blurb": blurb, "u": u, "v": v}
        for tid, name, tag, blurb, u, v in TOWNS
    ]


def build_indicators() -> list[dict]:
    return [
        {
            "id": iid,
            "name": name,
            "short": short,
            "dim": dim,
            "unit": unit,
            "dir": direction,
            "weight": weight,
            "target": target,
            "decimals": decimals,
            "definition": definition,
        }
        for iid, name, short, dim, unit, direction, weight, target, decimals, definition in INDICATORS
    ]


def build_readings() -> list[dict]:
    out = []
    for tid, _, _, _, _, _ in TOWNS:
        ti = 0 if tid == "s1" else int(tid[1:]) - 1
        for iid, name, short, dim, unit, direction, weight, target, decimals, definition in INDICATORS:
            out.append({"town": tid, "item": iid, "value": VALUES[iid][ti]})
    return out


def render_readings_csv() -> str:
    lines = ["town,item,value"]
    dec = {row[0]: row[8] for row in INDICATORS}
    for tid, _, _, _, _, _ in TOWNS:
        ti = int(tid[1:]) - 1
        for iid in [row[0] for row in INDICATORS]:
            lines.append(f"{tid},{iid},{fmt_value(VALUES[iid][ti], dec[iid])}")
    return "\n".join(lines) + "\n"


def render_data_js() -> str:
    bundle = {
        "meta": build_meta(),
        "towns": build_towns(),
        "indicators": build_indicators(),
        "readings": build_readings(),
    }
    body = json.dumps(bundle, ensure_ascii=False, indent=1)
    return (
        "/* 九镇体检 · 原始数据（由 input/generate.py 生成，请勿手改；只含原始读数，不含派生值）。 */\n"
        "window.QINGWU_DATA = " + body + ";\n"
    )


def render_meta_json() -> str:
    return json.dumps(build_meta(), ensure_ascii=False, indent=1) + "\n"


def render_towns_json() -> str:
    return json.dumps(build_towns(), ensure_ascii=False, indent=1) + "\n"


def render_indicators_json() -> str:
    return json.dumps(build_indicators(), ensure_ascii=False, indent=1) + "\n"


TARGETS = {
    "input/data/meta.json": render_meta_json,
    "input/data/towns.json": render_towns_json,
    "input/data/indicators.json": render_indicators_json,
    "input/data/readings.csv": render_readings_csv,
    "reference/data.js": render_data_js,
}


def main() -> int:
    check = "--check" in sys.argv
    outputs = {rel: fn() for rel, fn in TARGETS.items()}
    if check:
        bad = []
        for rel, text in outputs.items():
            path = ROOT / rel
            if not path.is_file():
                bad.append(f"{rel}：文件不存在")
                continue
            disk = path.read_text(encoding="utf-8")
            if disk != text:
                bad.append(f"{rel}：与生成器不一致")
        if bad:
            print("[fail] 数据校验未通过：")
            for item in bad:
                print("  - " + item)
            return 1
        print(f"OK: input/data/* 与 reference/data.js 均与生成器一致（{len(outputs)} 个文件）")
        return 0
    for rel, text in outputs.items():
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        print(f"[ok] 写入 {rel}（{len(text.encode('utf-8'))} 字节）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
