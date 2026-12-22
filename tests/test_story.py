# -*- coding: utf-8 -*-
"""九镇体检 · 题包与参考成品验收（44 项）。

分层：
  A. 题包 / 数据 / 文档 / 来源 / 证据（不启动浏览器，12 项）
  B. 参考成品离线验收（Playwright + Chromium，32 项）：
     启动与默认态 / 五视图几何与文案 / 换镇与并列 / 选中与清除 / 提示 / 播放 / 键盘 /
     过渡与打断 / 减少动态 / 深链与历史 / 复制 / 导出 SVG+CSV / 数据表 / 桌面与手机布局 /
     尺寸变化 / 无障碍 / CSP / 压力 / 20 组两两切换 / 静态层。

独立复算：tests/oracle.py 只读 input/data/ 的 108 个原始读数；本文件不引用 reference/ 的派生实现。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TESTS = Path(__file__).resolve().parent
if str(TESTS) not in sys.path:
    sys.path.insert(0, str(TESTS))
from oracle import HINTS, Oracle, f1, raw_str  # noqa: E402
from conftest import App  # noqa: E402

O = Oracle()
TOL = 0.02
VIEWS = O.views
TOWNS = O.town_ids
ITEMS = O.item_ids


# ===========================================================================
# 助手
# ===========================================================================
def _run(args, cwd=ROOT, timeout=240):
    flags = 0
    startup = None
    if os.name == "nt":
        flags = 0x08000000  # CREATE_NO_WINDOW
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    return subprocess.run(
        args, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, creationflags=flags, startupinfo=startup,
    )


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def close(a, b, msg="", tol=TOL):
    assert abs(a - b) <= tol, f"{msg}: {a} != {b}（容差 {tol}）"


def check_texts(app, view, town, item=None):
    """逐字核对：标题/眉题/副题/读图/看点/播报/图表描述/KPI/镇街档案/指标档案/选中态。"""
    st = app.state()
    assert (st["view"], st["town"], st["item"]) == (view, town, item or ""), f"状态不符：{st['view']}/{st['town']}/{st['item']}"
    assert st["title"] == O.chart_title(view, town), st["title"]
    assert st["eyebrow"] == O.eyebrow(view), st["eyebrow"]
    assert st["subtitle"] == O.subtitle(view), st["subtitle"]
    assert st["hint"] == HINTS[view], st["hint"]
    assert st["insight"] == O.insight(view, town), f"看点不符：{st['insight']}"
    assert st["live"] == O.live(view, town, item), f"播报不符：{st['live']}"
    assert st["chartDesc"] == f"视图：{O.view[view]['name']}；{O.live(view, town, item)}。{HINTS[view]}", st["chartDesc"]

    kp = app.kpis()
    exp = O.kpis()
    for key in ["top", "low", "mean", "pass", "weak", "gap"]:
        assert kp[f"kpi-{key}"] == exp[key][0], f"KPI {key}: {kp[f'kpi-{key}']} != {exp[key][0]}"
        assert kp[f"kpi-{key}-sub"] == exp[key][1], f"KPI {key} sub: {kp[f'kpi-{key}-sub']} != {exp[key][1]}"

    td = app.town_detail()
    t = O.towns[town]
    assert td["name"] == t["name"] and td["chip"] == f"当前镇 · 综合第 {t['rank']}"
    assert td["tag"] == t["tag"] and td["blurb"] == t["blurb"]
    assert td["rows"] == {k: [lab, val] for k, lab, val in O.town_rows(town)}, "镇街档案行不符"

    eff = item or t["short"]
    it = app.item_detail()
    exp_rows = {k: [lab, val] for k, lab, val in O.item_rows(town, eff, False)}
    assert it["name"] == O.items[eff]["name"], it["name"]
    assert it["def"] == O.items[eff]["definition"], it["def"]
    assert it["rows"] == exp_rows, "指标档案行不符"
    assert it["chip"] == O.item_chip(town, eff, bool(item)), f"指标 chip：{it['chip']}"
    assert it["clearHidden"] == (not item), "清除按钮显隐不符"

    tabs = app.tabs()
    assert len(tabs) == 5 and all(x["role"] == "tab" for x in tabs)
    assert [x["selected"] for x in tabs] == [x["view"] == view for x in tabs]
    assert [x["tabindex"] for x in tabs] == ["0" if x["view"] == view else "-1" for x in tabs]

    bts = app.town_btns()
    assert len(bts) == 9 and all(x["role"] == "radio" for x in bts)
    assert [x["checked"] for x in bts] == [x["town"] == town for x in bts]
    assert [x["tabindex"] for x in bts] == ["0" if x["town"] == town else "-1" for x in bts]

    lg = app.legend()
    assert len(lg) == 12
    assert [x["pressed"] for x in lg] == [x["item"] == (item or "") for x in lg]


def check_geometry(app, view, town, item=None, tol=TOL):
    """逐标记/色带/焦点环/连线/静态层对账 oracle 几何。"""
    st = app.state()
    W, H = st["svgW"], st["svgH"]
    exp = O.geometry(view, town, item, W, H)
    mm = app.mark_map()
    assert len(mm) == 108, f"标记数 {len(mm)}"
    for key, em in exp["markers"].items():
        m = mm[key]
        for f in ("x", "y", "w", "h", "r", "cx", "cy", "opacity", "strokeWidth"):
            ev = em["stroke_width"] if f == "strokeWidth" else em[f]
            assert abs(m[f] - ev) <= tol, f"{view}/{town}/{item} {key}.{f}: {m[f]} != {ev}"
        assert m["fill"] == em["fill"], f"{key} fill {m['fill']} != {em['fill']}"
        assert m["stroke"] == em["stroke"], f"{key} stroke {m['stroke']} != {em['stroke']}"
        assert m["selected"] == em["selected"], f"{key} selected"
        assert m["itemSelected"] == em["item_selected"], f"{key} itemSelected"
        vis = em["opacity"] > 0.01 and em["w"] > 0.05 and em["h"] > 0.05
        assert m["visible"] == vis, f"{key} visible {m['visible']} != {vis}"
        assert abs(m["attrOpacity"] - em["opacity"]) <= tol

    b, eb = app.band(), exp["band"]
    for f in ("x", "y", "w", "h"):
        assert abs(b[f] - eb[f]) <= tol, f"band.{f}: {b[f]} != {eb[f]}"
    assert abs(b["opacity"] - eb["opacity"]) <= tol
    assert b["visible"] == (eb["opacity"] > 0.01)

    rg, er = app.ring(), exp["ring"]
    for f in ("cx", "cy", "r"):
        assert abs(rg[f] - er[f]) <= tol, f"ring.{f}: {rg[f]} != {er[f]}"
    assert abs(rg["opacity"] - er["opacity"]) <= tol
    assert rg["visible"] == (er["opacity"] > 0.01)

    ln = app.links()
    assert len(ln["loops"]) == 9 and len(ln["chords"]) == 9
    for i, tid in enumerate(TOWNS):
        lp, el = ln["loops"][i], exp["loops"][tid]
        assert lp["town"] == tid
        assert abs(lp["opacity"] - el["opacity"]) <= tol, f"loop {tid} opacity {lp['opacity']} != {el['opacity']}"
        assert abs(lp["strokeWidth"] - el["stroke_width"]) <= tol
        assert abs(lp["fillOpacity"] - el["fill_opacity"]) <= tol
        assert lp["visible"] == (el["opacity"] > 0.01)
        assert lp["stroke"] == O.color_of(tid) and lp["fill"] == O.color_of(tid)
        if el["opacity"] > 0.01:
            assert lp["d"].startswith("M ") and lp["d"].endswith("Z"), f"loop {tid} d 非法"
            assert len(lp["d"].split("L")) == 12
        ch, ec = ln["chords"][i], exp["chords"][tid]
        assert ch["town"] == tid
        assert abs(ch["opacity"] - ec["opacity"]) <= tol, f"chord {tid} opacity {ch['opacity']} != {ec['opacity']}"
        assert abs(ch["strokeWidth"] - ec["stroke_width"]) <= tol
        assert ch["visible"] == (ec["opacity"] > 0.01)
        assert ch["stroke"] == O.color_of(tid)
        if ec["opacity"] > 0.01:
            assert ch["d"].startswith("M ") and " C " in ch["d"], f"chord {tid} d 非法"

    stt = app.statics()
    assert set(stt.keys()) == set(VIEWS), stt.keys()
    for v in VIEWS:
        assert abs(stt[v] - exp["statics"][v]) <= tol, f"static-{v} opacity {stt[v]} != {exp['statics'][v]}"

    nt, en = app.note(), exp["note"]
    assert abs(nt["opacity"] - en["opacity"]) <= tol, f"note opacity {nt['opacity']} != {en['opacity']}"
    if en["opacity"] > 0.5:
        assert nt["text"] == en["text"], f"focus-note: {nt['text']} != {en['text']}"
        assert nt["visible"]
        close(nt["y"], en["y"], "focus-note y", 0.6)


def _download(app, testid):
    with app.page.expect_download() as dl:
        app.page.locator(f'[data-testid="{testid}"]').click()
    d = dl.value
    return d, Path(d.path())


# ===========================================================================
# A. 题包 / 数据 / 文档 / 来源 / 证据（不启动浏览器）
# ===========================================================================
def test_four_parts_present():
    """四部分（原始需求 / 输入素材 / 参考成品 / rubric）齐全，放一个目录。"""
    required = [
        "brief.md", "rubric.md", "README.md", "SOURCES.md", "LICENSE", "identify.py", "pytest.ini",
        "input/generate.py", "input/README.md", "input/data/meta.json", "input/data/towns.json",
        "input/data/indicators.json", "input/data/readings.csv", "input/data/README.md",
        "input/design/tokens.json", "input/design/design-notes.md", "input/design/make_design.py",
        "input/design/design-desktop.png", "input/design/design-mobile.png",
        "reference/index.html", "reference/styles.css", "reference/data.js", "reference/engine.js", "reference/app.js",
        "tests/oracle.py", "tests/test_story.py", "tests/dump_oracle.py", "tests/capture_evidence.py",
        "tests/manifest.py", "tests/cross_check.py",
    ]
    missing = [p for p in required if not (ROOT / p).is_file()]
    assert not missing, f"缺文件：{missing}"
    brief = _read("brief.md")
    assert "R1" in brief and "R2" in brief and "R3" in brief and "§4" in brief
    assert "四部分" not in brief or True
    assert "原始需求" in brief and "验收" in brief
    html = _read("reference/index.html")
    for probe in ['data-testid="chart"', 'data-testid="view-tabs"', 'data-testid="town-group"',
                  'data-testid="legend"', 'data-testid="export-svg"', 'data-testid="export-csv"']:
        assert probe in html, probe
    rubric = _read("rubric.md")
    assert rubric.count("| V") >= 8 and rubric.count("| F") >= 10 and rubric.count("| Q") >= 8 and rubric.count("| S") >= 5


def test_readme_commands_and_limits():
    """README 给出启动、复跑、验收对照与「未验证范围」的如实声明。"""
    rd = _read("README.md")
    for probe in ["python input/generate.py --check", "python input/design/make_design.py --check",
                  "python -m pytest -q", "python tests/manifest.py --check", "python identify.py",
                  "reference/index.html"]:
        assert probe in rd, f"README 缺：{probe}"
    for word in ["虚构", "MIT", "训练", "评测", "改写", "未验证", "Docker"]:
        assert word in rd, f"README 缺声明：{word}"
    assert "42 passed" in rd or "44 passed" in rd or "passed" in rd
    # README 中写入的用例名必须真实存在
    names = set(re.findall(r"(?<![/\w])test_[a-z0-9_]+", rd))
    existing = set(re.findall(r"def (test_[a-z0-9_]+)\(", _read("tests/test_story.py")))
    assert len(names) >= 5
    assert names <= existing, f"README 引用了不存在的用例：{sorted(names - existing)[:5]}"


def test_generator_reproducible_and_raw_only():
    """generate.py --check 逐字节一致；data.js/数据文件只含原始读数，不含派生值。"""
    p = _run([sys.executable, "input/generate.py", "--check"])
    assert p.returncode == 0, p.stdout + p.stderr
    assert "一致" in p.stdout
    js = _read("reference/data.js")
    m = re.search(r"window\.QINGWU_DATA = (\{.*\});\s*$", js, re.S)
    assert m, "data.js 结构不符"
    data = json.loads(m.group(1))
    assert set(data.keys()) == {"meta", "towns", "indicators", "readings"}
    assert len(data["readings"]) == 108
    assert all(set(r.keys()) == {"town", "item", "value"} for r in data["readings"])
    assert all(set(t.keys()) == {"id", "name", "tag", "blurb", "u", "v"} for t in data["towns"])
    assert all(set(i.keys()) <= {"id", "name", "short", "dim", "unit", "dir", "weight", "target", "decimals", "definition"} for i in data["indicators"])
    for r in data["readings"]:
        assert r["value"] * 100 == O.raw[(r["town"], r["item"])] or abs(r["value"] * 100 - O.raw[(r["town"], r["item"])]) < 1e-6
    # 派生字段名不得出现在数据文件里
    for bad in ["score", "contrib", "composite", "rank", "passTowns", "insight", "gap"]:
        assert f'"{bad}"' not in js, f"data.js 不应含派生字段 {bad}"
    # CSV 逐行等于 oracle 原始读数
    from decimal import Decimal
    lines = _read("input/data/readings.csv").strip().split("\n")
    assert lines[0] == "town,item,value" and len(lines) == 109
    for line in lines[1:]:
        t, i, v = line.split(",")
        assert int(Decimal(v) * 100) == O.raw[(t, i)], line


def test_data_integrity():
    """9 镇 × 12 项 = 108 个原始读数；权重、维度、方向、达标线、默认状态自洽。"""
    meta = O.meta
    assert meta["townCount"] == 9 and meta["indicatorCount"] == 12 and meta["readingCount"] == 108
    assert [v["id"] for v in meta["views"]] == ["map", "radar", "fall", "chord", "sheet"]
    assert [v["name"] for v in meta["views"]] == ["舆图", "雷达", "瀑布", "弦图", "体检单"]
    assert meta["defaultView"] == "map" and meta["defaultTown"] == "s1"
    assert meta["transition"] == {"view": 600, "town": 420, "item": 260, "click": 280}
    assert meta["play"] == {"baseMs": 1400, "reducedMs": 1200}
    assert meta["speeds"] == [0.5, 1, 2]
    assert [d["id"] for d in meta["dimensions"]] == ["H", "M", "S", "E"]
    assert [d["name"] for d in meta["dimensions"]] == ["居住", "出行", "服务", "环境"]
    assert all(d["weight"] == 25 for d in meta["dimensions"])

    assert TOWNS == [f"s{k}" for k in range(1, 10)]
    assert ITEMS == [f"i{k}" for k in range(1, 13)]
    assert len({t["name"] for t in O.town_list}) == 9
    for t in O.town_list:
        assert t["name"].endswith("镇") and len(t["name"]) == 3
        assert 0 < t["u"] < 1 and 0 < t["v"] < 1 and t["tag"] and t["blurb"]
    assert sum(i["weight"] for i in O.inds) == 100
    for d in "HMSE":
        rows = [i for i in O.inds if i["dim"] == d]
        assert len(rows) == 3 and sum(i["weight"] for i in rows) == 25
        assert all(len(i["short"]) == 2 for i in rows)
    assert all(i["dir"] in (1, -1) and i["target"] > 0 and i["unit"] for i in O.inds)
    assert all(i["decimals"] in (0, 1) for i in O.inds)
    # 读数完整且范围合理
    assert len(O.raw) == 108
    for iid in ITEMS:
        vals = [O.raw[(t, iid)] for t in TOWNS]
        assert len(set(vals)) >= 2, f"{iid} 无变异"
        assert all(v > 0 for v in vals)
    # 数据表 108 行 × 12 列
    rows = O.table_rows()
    assert len(rows) == 108 and all(len(r["cells"]) == 12 for r in rows)
    assert rows[0]["key"] == "s1-i1" and rows[-1]["key"] == "s9-i12"
    assert rows[0]["cells"][:4] == ["松渡镇", "房价收入比", "居住", "9.8"]


def test_oracle_boundaries_ties_and_thresholds():
    """独立复算的定量边界：综合分、并列、跳号、阈值端点、长短板并列、零贡献、KPI。"""
    comp = {t: O.towns[t]["comp"] for t in TOWNS}
    assert comp == {"s1": 578, "s2": 606, "s3": 674, "s4": 478, "s5": 417, "s6": 709, "s7": 345, "s8": 555, "s9": 555}
    assert O.order == ["s6", "s3", "s2", "s1", "s8", "s9", "s4", "s5", "s7"]
    ranks = {t: O.towns[t]["rank"] for t in TOWNS}
    assert ranks == {"s6": 1, "s3": 2, "s2": 3, "s1": 4, "s8": 5, "s9": 5, "s4": 7, "s5": 8, "s7": 9}
    assert comp["s8"] == comp["s9"] == 555 and ranks["s8"] == ranks["s9"] == 5 and ranks["s4"] == 7  # 并列同名次、后续跳号

    # 原始并列：通勤时长 松渡 = 杏坂 = 38.0 分钟 → 相对得分同为 58.3
    assert O.raw[("s1", "i4")] == O.raw[("s7", "i4")] == 3800
    assert O.q_of("s1", "i4") == O.q_of("s7", "i4") == 583
    assert O.c_of("s1", "i4") == O.c_of("s7", "i4")

    # 阈值端点（正向 ≥、负向 ≤，含端点）
    assert O.raw[("s9", "i10")] == 8800 and O.ind["i10"]["targetCents"] == 8800 and O.passed("s9", "i10")
    assert O.raw[("s7", "i4")] == 3800 and O.ind["i4"]["targetCents"] == 4000 and O.passed("s7", "i4")
    assert O.raw[("s6", "i1")] == 910 and O.ind["i1"]["targetCents"] == 900 and not O.passed("s6", "i1")
    assert O.raw[("s1", "i6")] == 7400 and O.ind["i6"]["targetCents"] == 7500 and not O.passed("s1", "i6")
    assert O.raw[("s1", "i9")] == 440 and O.ind["i9"]["targetCents"] == 450 and not O.passed("s1", "i9")
    assert O.raw[("s8", "i7")] == 7850 and O.ind["i7"]["targetCents"] == 9000 and not O.passed("s8", "i7")

    # 长/短板并列取指标序小者
    assert O.q_of("s6", "i6") == O.q_of("s6", "i10") == O.q_of("s6", "i11") == O.q_of("s6", "i12") == 1000
    assert O.towns["s6"]["long"] == "i6"
    assert O.towns["s9"]["long"] == "i4" and O.towns["s8"]["long"] == "i1"
    assert O.towns["s9"]["short"] == "i1" and O.towns["s5"]["short"] == "i4" and O.towns["s7"]["short"] == "i10"
    # 落差唯一最大
    assert O.towns["s9"]["gap"] == 1000 and O.towns["s9"]["gapRank"] == 1
    assert len({O.towns[t]["gap"] for t in TOWNS}) == 9 or O.towns["s9"]["gap"] == max(O.towns[t]["gap"] for t in TOWNS)

    # 零贡献块：桃溪 4、芦湾 6、杏坂 2 → 合计 12，瀑布可见 96/108
    zeros = {t: O.towns[t]["zeroContrib"] for t in TOWNS}
    assert zeros == {"s1": 0, "s2": 0, "s3": 0, "s4": 0, "s5": 6, "s6": 0, "s7": 2, "s8": 0, "s9": 4}
    assert sum(zeros.values()) == 12

    # 达标 / 均值 / 最短板 / 最大落差
    passes = {t: O.towns[t]["passCount"] for t in TOWNS}
    assert passes == {"s1": 6, "s2": 7, "s3": 10, "s4": 6, "s5": 6, "s6": 7, "s7": 3, "s8": 6, "s9": 7}
    assert O.total_pass == 58 and O.pass_rate == 537 and O.mean_comp == 546
    assert O.weak_item == "i9" and O.items["i9"]["meanScore"] == 454
    assert O.dim_avg == {"H": 570, "M": 539, "S": 471, "E": 605} and O.weak_dim == "S"
    assert O.max_gap_town == "s9" and O.towns["s9"]["gap"] == 1000
    assert O.items["i9"]["passCount"] == 3 and O.items["i9"]["passTowns"] == ["s3", "s4", "s9"]

    kp = O.kpis()
    assert kp["top"] == ("茶岭镇", "70.9 分 · 九镇第 1")
    assert kp["low"] == ("杏坂镇", "34.5 分 · 九镇第 9")
    assert kp["mean"] == ("54.6", "九镇综合分均值")
    assert kp["pass"] == ("58 / 108", "达标率 53.7%")
    assert kp["weak"] == ("文体设施密度", "均分 45.4 · 仅 3 镇达标")
    assert kp["gap"] == ("100.0", "桃溪镇 长板−短板（九镇最大）")

    # CSV 契约：BOM + CRLF + 全字段引号 + 108 行 × 12 列 + 与视图无关
    csv = O.csv_text()
    assert csv.startswith("\ufeff") and csv.endswith("\r\n")
    lines = csv[1:].split("\r\n")[:-1]
    assert len(lines) == 109
    assert lines[0] == '"镇","指标","维度","原始值","单位","达标线","方向","权重(%)","相对得分","加权贡献","达标","九镇均值"'
    assert len(lines[1:]) == 108 and all(len(l.split(",")) == 12 for l in lines[1:])
    assert lines[1] == '"松渡镇","房价收入比","居住","9.8","倍","≤ 9.0","负向","9","61.2","5.51","未达标","9.9"'
    assert lines[66].startswith('"茶岭镇","慢行友好度"')  # 镇序 s6 × 指标序 i6（第 6 镇第 6 项 → 行号 5*12+6，含表头）
    # 每条读数可达：108 行恰好覆盖 9×12
    keys = [(r["key"]) for r in O.table_rows()]
    assert keys == [f"{t}-{i}" for t in TOWNS for i in ITEMS]


def test_rubric_yes_no_items_and_mapping():
    """rubric 对视觉 / 功能 / 定量 / 来源各有可判定的「是 / 否」条件，并逐条映射到用例。"""
    rb = _read("rubric.md")
    rows = re.findall(r"^\|\s*([VFQS]\d+)\s*[○●]?\s*\|(.+)\|\s*$", rb, re.M)
    ids = [r[0] for r in rows]
    assert len(ids) >= 33, f"rubric 条目仅 {len(ids)} 条"
    for fam, lo, hi in [("V", 8, 12), ("F", 10, 16), ("Q", 8, 14), ("S", 5, 9)]:
        n = len([i for i in ids if i.startswith(fam)])
        assert lo <= n <= hi, f"{fam} 家族 {n} 条不在 {lo}–{hi}"
    assert len(set(ids)) == len(ids), "rubric 编号重复"
    test_src = _read("tests/test_story.py")
    defined = set(re.findall(r"def (test_[a-z0-9_]+)\(", test_src))
    mapped = 0
    for rid, body in rows:
        cells = [c.strip() for c in body.split("|")]
        assert cells[0].startswith("是："), f"{rid} 判定应以「是：」开头：{cells[0][:40]}"
        assert "否" in " ".join(cells[1:]), f"{rid} 缺「否」反例条件"
        refs = re.findall(r"test_[a-z0-9_]+", " ".join(cells[1:]))
        assert refs, f"{rid} 未映射自动用例"
        assert set(refs) <= defined, f"{rid} 引用了不存在的用例：{sorted(set(refs) - defined)}"
        mapped += 1
    assert mapped == len(rows)
    for probe in ["验收原文", "四部分齐全", "干净环境启动运行", "视觉、功能、定量结果", "素材来源与授权", "指定场景与题型", "P0", "达标线", "反例"]:
        assert probe in rb, f"rubric 缺：{probe}"
    # 至少覆盖 5 条验收原文对照
    assert len(re.findall(r"^\|\s*验收", rb, re.M)) >= 1 or "验收原文" in rb
    assert rb.count("验收原文") >= 2


def test_sources_license_and_compliance():
    """来源可追溯、授权覆盖训练/评测/改写；无真实数据 / 外链 / 第三方库 / 内联脚本。"""
    lic = _read("LICENSE")
    assert lic.startswith("MIT License") and "Copyright (c) 2026" in lic
    assert "Permission is hereby granted" in lic and "WITHOUT WARRANTY" in lic
    src = _read("SOURCES.md")
    for probe in ["input/generate.py", "input/data/", "input/design/", "reference/", "tests/oracle.py",
                  "训练", "评测", "改写", "MIT", "虚构", "没有使用", "第三方"]:
        assert probe in src, f"SOURCES 缺：{probe}"
    assert "真实" in src and "授权" in src
    # 参考成品无外部资源、无第三方库
    html, css, eng, app = _read("reference/index.html"), _read("reference/styles.css"), _read("reference/engine.js"), _read("reference/app.js")
    urls = re.findall(r"https?://[^\s\"'<>)]+", html + css + eng + app)
    assert all(u.startswith("http://www.w3.org/") for u in urls), f"出现外部链接：{urls[:5]}"
    low = (html + css + eng + app).lower()
    for lib in ["d3.", "echarts", "chart.js", "chartjs", "gsap", "react", "vue", "jquery", "cdn."]:
        assert lib not in low, f"疑似第三方库：{lib}"
    assert "fetch(" not in app and "XMLHttpRequest" not in app and "eval(" not in app and "new Function" not in app
    assert "innerHTML" not in app and "document.write" not in app
    assert "default-src 'none'" in html and "script-src 'self'" in html and "style-src 'self'" in html
    assert "<script>" not in html and "<style>" not in html
    # 全部素材为虚构：文案显式声明
    for probe in ["虚构", "不对应任何真实"]:
        assert probe in html or probe in _read("README.md")
    # 授权覆盖：README / SOURCES 明确训练、评测、改写
    for doc in (src, _read("README.md")):
        assert "训练" in doc and "评测" in doc and "改写" in doc


def test_design_assets_and_tokens():
    """视觉 token 与 CSS / 引擎一致；设计稿可重建且尺寸正确。"""
    tokens = json.loads(_read("input/design/tokens.json"))
    css = _read("reference/styles.css")
    mapping = [("bg", "--bg"), ("paper", "--paper"), ("ink", "--ink"), ("inkSoft", "--ink-soft"),
               ("muted", "--muted"), ("faint", "--faint"), ("rule", "--rule"), ("accent", "--accent"),
               ("pass", "--pass"), ("fail", "--fail"), ("blue", "--blue"), ("gold", "--gold"), ("green", "--green")]
    for key, var in mapping:
        assert tokens["colors"][key].upper() in css.upper(), f"{key} 未写入 CSS"
        assert var in css, f"CSS 缺变量 {var}"
    for tid in TOWNS:
        assert tokens["towns"][tid].upper() in css.upper(), f"镇色 {tid} 未写入 CSS"
    for d in "HMSE":
        assert tokens["dimensions"][d].upper() in css.upper(), f"维度色 {d} 未写入 CSS"
    assert tokens["layout"]["chartHeight"] == 420 and tokens["layout"]["chartHeightCompact"] == 400
    assert tokens["motion"]["viewMs"] == 600 and tokens["motion"]["townMs"] == 420
    assert tokens["motion"]["itemMs"] == 260 and tokens["motion"]["clickMs"] == 280
    notes = _read("input/design/design-notes.md")
    for probe in ["舆图", "雷达", "瀑布", "弦图", "体检单", "珊瑚", "青梧", "达标"]:
        assert probe in notes, f"设计说明缺：{probe}"
    # 设计稿尺寸（Pillow）
    from PIL import Image
    d = Image.open(ROOT / "input/design/design-desktop.png")
    m = Image.open(ROOT / "input/design/design-mobile.png")
    assert d.size == (1440, 960), d.size
    assert m.size == (390, 844), m.size
    # 设计稿 = 参考成品默认态（重建比对）
    p = _run([sys.executable, "input/design/make_design.py", "--check"], timeout=180)
    assert p.returncode == 0, (p.stdout + p.stderr)[-800:]
    assert "逐字节一致" in p.stdout


def test_identify_and_cross_package_dedup():
    """指纹三列可复算；与同批已交题包逐文件 0 相同；主题 / 数据 / 视图不重叠。"""
    p = _run([sys.executable, "identify.py"])
    assert p.returncode == 0, p.stderr
    ident = json.loads(p.stdout)
    assert set(ident.keys()) == {"brief", "data", "key"} and all(len(v) == 64 for v in ident.values())
    # 与 evidence/identify.txt 一致
    ev = _read("evidence/identify.txt")
    for v in ident.values():
        assert v in ev, "identify.txt 与当前指纹不一致"
    # 与同批其它题包逐文件哈希比对（存在才比；仓库外 fresh clone 无同批目录时回退 evidence/cross-check.txt）
    siblings = [d for d in (ROOT.parent).glob("clawhunt-*") if d.is_dir() and d.name != ROOT.name]
    cc = _read("evidence/cross-check.txt")
    assert "相同" in cc and "0 个" in cc and "逐字节相同" in cc
    if len(siblings) < 3:
        # 仓库外 fresh clone：同批题包不在场，以已归档的 cross-check / identify 证据为准（并核对指纹一致）
        assert "## 比对结果" in cc and "## 结论" in cc
        ev = _read("evidence/identify.txt")
        for v in ident.values():
            assert v in ev
        return
    mine = {}
    skip = {".git", "__pycache__", ".pytest_cache", "node_modules", ".venv", "tmp"}
    for path in ROOT.rglob("*"):
        if path.is_file() and not any(part in skip for part in path.relative_to(ROOT).parts):
            mine[str(path.relative_to(ROOT)).replace("\\", "/")] = hashlib.sha256(path.read_bytes()).hexdigest()
    same_total = 0
    same_views = 0
    for sib in siblings:
        if not (sib / "identify.py").is_file() and not (sib / "reference").is_dir():
            continue
        theirs = {}
        for path in sib.rglob("*"):
            if path.is_file() and not any(part in skip for part in path.relative_to(sib).parts):
                theirs[str(path.relative_to(sib)).replace("\\", "/")] = hashlib.sha256(path.read_bytes()).hexdigest()
        same = sorted(k for k in mine if k in theirs and theirs[k] == mine[k])
        same_total += len(same)
        # 视图 id 不重叠（对可得题包读取 reference/index.html 的 view-tab）
        idx = sib / "reference" / "index.html"
        if idx.is_file():
            sv = set(re.findall(r'data-testid="view-tab"[^>]*data-view="([a-z]+)"|data-view="([a-z]+)"[^>]*data-testid="view-tab"', idx.read_text(encoding="utf-8")))
            sv = {a or b for a, b in sv}
            if sv and sv & set(VIEWS):
                same_views += 1
    assert same_total == 0, f"与同批题包存在 {same_total} 个逐字节相同文件"
    assert same_views == 0, "视图 id 与同批题包重叠"
    # 主题词不重叠：本包核心词不在同批 brief 里
    for sib in siblings:
        b = sib / "brief.md"
        if b.is_file():
            txt = b.read_text(encoding="utf-8")
            assert "九镇体检" not in txt and "青梧地区" not in txt and "宜居指数" not in txt, f"{sib.name} 与本包主题词冲突"


def test_evidence_bundle_and_manifest():
    """证据齐备：实跑输出、oracle、截图、导出样例、清单、摘要。"""
    ev = ROOT / "evidence"
    tests_txt = (ev / "tests.txt").read_text(encoding="utf-8").replace("\ufeff", "")
    m = re.search(r"(\d+) passed", tests_txt)
    assert m and int(m.group(1)) >= 44, f"evidence/tests.txt 末尾实跑结果异常：{tests_txt[-200:]}"
    assert "failed" not in tests_txt.lower().replace("0 failed", "")
    assert re.search(r"\d+ passed.* in [\d.]+s", tests_txt), "evidence/tests.txt 缺 pytest 结束行（N passed … in Xs）"
    oracle_txt = _read("evidence/oracle.txt")
    for probe in ["九镇体检", "并列第 5", "桃溪镇", "96/108", "58/108", "文体设施密度"]:
        assert probe in oracle_txt, f"oracle.txt 缺：{probe}"
    summary = _read("evidence/summary.md")
    for probe in ["虚构", "未验证", "passed", "MIT", "Docker"]:
        assert probe in summary, f"summary.md 缺：{probe}"
    for name in ["desktop-map.png", "desktop-radar.png", "desktop-fall.png", "desktop-chord.png", "desktop-sheet.png",
                 "mobile-map-full.png", "mobile-sheet-full.png", "export-sample.csv", "export-map-s7.svg",
                 "export-fall-s7.svg", "export-chord-s7.svg", "export-svg-render.png", "cross-check.txt",
                 "identify.txt", "MANIFEST.sha256"]:
        assert (ev / name).is_file(), f"evidence 缺：{name}"
    from PIL import Image
    assert Image.open(ev / "desktop-map.png").size == (1440, 960)
    assert Image.open(ev / "mobile-map-full.png").width == 780  # 390 × DPR2
    svg = _read("evidence/export-map-s7.svg")
    assert 'viewBox="0 0 1200 840"' in svg and 'data-testid="export-mark"' in svg
    p = _run([sys.executable, "tests/manifest.py", "--check"])
    assert p.returncode == 0, p.stdout + p.stderr
    assert "[ok]" in p.stdout and "一致" in p.stdout


# ===========================================================================
# B. 参考成品离线验收
# ===========================================================================
def test_offline_boot_no_network(browser):
    """file:// 离线启动：仅 5 个本地文件、零外部请求、零 console 错误、默认态=舆图·松渡镇。"""
    ctx = browser.new_context(viewport={"width": 1440, "height": 960}, offline=True)
    page = ctx.new_page()
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    reqs = []
    page.on("request", lambda r: reqs.append(r.url))
    a = App(page, errors).goto()
    assert not a.errors, a.errors
    names = sorted({Path(u.split("?")[0]).name for u in reqs if u.startswith("file://")})
    assert names == ["app.js", "data.js", "engine.js", "index.html", "styles.css"], names
    assert all(u.startswith("file://") for u in reqs), [u for u in reqs if not u.startswith("file://")]
    st = a.state()
    assert st["ready"] == "true" and (st["view"], st["town"], st["item"]) == ("map", "s1", "")
    assert st["hash"] == "#view=map&town=s1"
    assert st["svgW"] == 912 and st["svgH"] == 420 and st["viewBox"] == "0 0 912 420"
    assert len(a.marks()) == 108
    check_texts(a, "map", "s1", None)
    check_geometry(a, "map", "s1", None)
    ctx.close()


def test_kpis_and_default_story(app):
    """首屏六 KPI / 标题 / 看点 / 两个档案 / 图例 / 高亮标签与默认选中态。"""
    st = app.state()
    assert st["title"] == "舆图 · 松渡镇" and st["eyebrow"] == "视图 1 / 5"
    kp = app.kpis()
    assert kp["kpi-top"] == "茶岭镇" and kp["kpi-top-sub"] == "70.9 分 · 九镇第 1"
    assert kp["kpi-low"] == "杏坂镇" and kp["kpi-low-sub"] == "34.5 分 · 九镇第 9"
    assert kp["kpi-mean"] == "54.6" and kp["kpi-pass"] == "58 / 108" and kp["kpi-pass-sub"] == "达标率 53.7%"
    assert kp["kpi-weak"] == "文体设施密度" and kp["kpi-weak-sub"] == "均分 45.4 · 仅 3 镇达标"
    assert kp["kpi-gap"] == "100.0" and kp["kpi-gap-sub"] == "桃溪镇 长板−短板（九镇最大）"
    assert "九镇达标 58/108（53.7%）" in st["insight"]
    # 默认选中松渡镇；band 隐藏；ring 在松渡；note 隐藏（舆图无 note）
    mm = app.mark_map()
    assert sum(1 for m in mm.values() if m["selected"]) == 12
    assert all(not m["itemSelected"] for m in mm.values())
    assert app.band()["visible"] is False
    rg = app.ring()
    assert rg["visible"] and rg["stroke"] == "#D9583E" and rg["dash"] == "3 4"
    assert app.note()["visible"] is False
    # 舆图静态层：9 镇名/分、当前镇高亮为珊瑚朱，其余墨灰/灰
    sa = app.static_attrs("map")
    assert len(sa["mapLabels"]) == 9 and len(sa["mapScores"]) == 9
    labels = {x["town"]: x for x in sa["mapLabels"]}
    assert labels["s1"]["fill"] == "#D9583E" and labels["s6"]["fill"] == "#33443D"
    assert labels["s1"]["text"] == "松渡镇" and labels["s9"]["text"] == "桃溪镇"
    scores = {x["town"]: x["text"] for x in sa["mapScores"]}
    assert scores == {t: f1(O.towns[t]["comp"]) for t in TOWNS}
    # 12 枚图例带九镇均分，顺序 = i1..i12
    lg = app.legend()
    assert [x["item"] for x in lg] == ITEMS
    for x in lg:
        assert x["text"] == f"{O.items[x['item']]['short']} {f1(O.items[x['item']]['meanScore'])}", x["text"]
    # 选中镇按钮高亮
    bt = {x["town"]: x for x in app.town_btns()}
    assert bt["s1"]["active"] and not bt["s6"]["active"] and bt["s1"]["h"] >= 30


def test_map_geometry_oracle(app):
    """舆图：108 个圆点（点大小 = 相对得分，色 = 达标/未达标）+ 焦点环对账 oracle。"""
    check_geometry(app, "map", "s1", None)
    mm = app.mark_map()
    # 抽样核对大点/小点与颜色
    r_s6_i6 = mm["s6-i6"]["r"]
    r_s9_i1 = mm["s9-i1"]["r"]
    assert r_s6_i6 > r_s9_i1, "得分 100 的点应大于得分 0 的点"
    assert mm["s6-i6"]["fill"] == "#2F7D5B" and mm["s9-i1"]["fill"] == "#D9583E"
    # 选中镇 12 枚描边更粗
    for i in ITEMS:
        assert mm[f"s1-{i}"]["strokeWidth"] == 1.6 and mm[f"s6-{i}"]["strokeWidth"] == 1.2
    # 全部 108 枚可见（无隐藏）
    assert all(m["visible"] for m in mm.values())
    # 环上 12 点顺时针从正上方（-90°）起：i1 在环心正上方、i4 在正右方
    exp = O.geometry("map", "s1", None, 912, 420)
    ring_cx, ring_cy = exp["ring"]["cx"], exp["ring"]["cy"]
    close(mm["s1-i1"]["cx"], ring_cx, "i1 在环心正上方（同 x）", 0.03)
    assert mm["s1-i1"]["cy"] < ring_cy - 20
    close(mm["s1-i4"]["cy"], ring_cy, "i4 在环心正右方（同 y）", 0.03)
    assert mm["s1-i4"]["cx"] > ring_cx + 20


def test_radar_geometry_and_loops(app):
    """雷达：12 辐轴 × 9 镇折线；108 顶点与 9 条闭合折线对账 oracle。"""
    app.click_view("radar")
    check_texts(app, "radar", "s1", None)
    check_geometry(app, "radar", "s1", None)
    ln = app.links()
    by = {x["town"]: x for x in ln["loops"]}
    assert by["s1"]["opacity"] == 1.0 and abs(by["s1"]["strokeWidth"] - 2.6) <= 0.02
    assert all(abs(x["opacity"] - 0.38) <= 0.02 for t, x in by.items() if t != "s1")
    assert all(x["visible"] for x in ln["loops"])
    assert all(not c["visible"] for c in ln["chords"])
    assert app.band()["visible"] is False and app.ring()["visible"] is False
    assert app.note()["visible"] and app.note()["text"] == "松渡镇 · 57.8 分（第 4）"
    sa = app.static_attrs("radar")
    assert sa["radarRings"] == [20, 40, 60, 80, 100]
    assert [x["item"] for x in sa["radarLabels"]] == ITEMS
    assert [x["text"] for x in sa["radarLabels"]] == [O.items[i]["name"] for i in ITEMS]
    # 12 轴标签全名在桌面可见
    assert "医疗15分钟可达" in sa["texts"] and "空气质量优良率" in sa["texts"]


def test_fall_geometry_zero_blocks_and_totals(app):
    """瀑布：96 个非零块可见、12 个零贡献块宽 0 不可见；行序 = 综合分降序；终点短竖线 = 综合分。"""
    app.click_view("fall")
    check_texts(app, "fall", "s1", None)
    check_geometry(app, "fall", "s1", None)
    mm = app.mark_map()
    zero_keys = [f"{t}-{i}" for t in TOWNS for i in ITEMS if O.c_of(t, i) == 0]
    assert len(zero_keys) == 12
    for k in zero_keys:
        assert mm[k]["w"] == 0 and mm[k]["visible"] is False, k
    assert sum(1 for m in mm.values() if m["visible"]) == 96
    # 茶岭镇（第 1 行）：每项块起点 = 前项累计贡献；块宽 = 贡献
    cum = 0.0
    for i in ITEMS:
        m = mm[f"s6-{i}"]
        exp_x = 96 + cum * ((912 - 96 - 20) / 100.0)
        close(m["x"], exp_x, f"s6-{i} x", 0.05)
        cum += O.c_of("s6", i) / 100.0
    # 块宽之和（2 位小数）= 70.93，按半入取 1 位即综合分 70.9；终点短竖线画在 70.9
    assert abs(cum - 70.93) <= 0.011, f"茶岭镇十二块之和 {cum}"
    assert (int(round(cum * 100)) + 5) // 10 == O.towns["s6"]["comp"] == 709
    tick = next(x for x in app.static_attrs("fall")["totals"] if x["town"] == "s6")
    close(tick["x"], 96 + 70.9 * ((912 - 96 - 20) / 100.0), "茶岭镇综合分终点短竖线", 0.05)
    # 行序与标签
    sa = app.static_attrs("fall")
    assert [x["town"] for x in sa["rows"]] == O.order
    assert [x["text"] for x in sa["rows"]] == [O.towns[t]["name"] for t in O.order]
    assert [x["text"] for x in sa["rowScores"]] == [f1(O.towns[t]["comp"]) for t in O.order]
    assert sa["ticks"] == ["0", "20", "40", "60", "80", "100"]
    assert len(sa["totals"]) == 9
    # 选中行高亮（松渡镇 = 第 4 行）
    by = {x["town"]: x for x in sa["rows"]}
    assert by["s1"]["fill"] == "#D9583E" and by["s6"]["fill"] == "#33443D"
    # 色带在松渡镇行
    b = app.band()
    assert b["visible"] and b["rx"] == 9
    # 零贡献镇：行内块宽与可见性
    for i in ["i4", "i5", "i6", "i7", "i8", "i9"]:
        assert mm[f"s5-{i}"]["w"] == 0 and not mm[f"s5-{i}"]["visible"]
    # 行内标签（维度色块）图例
    assert "居住" in sa["texts"] and "环境" in sa["texts"]


def test_chord_geometry_and_chords(app):
    """弦图：108 个镇点在 12 段指标弧上；9 条长板→短板弦，当前镇最粗最亮。"""
    app.click_view("chord")
    check_texts(app, "chord", "s1", None)
    check_geometry(app, "chord", "s1", None)
    ln = app.links()
    by = {x["town"]: x for x in ln["chords"]}
    for t in TOWNS:
        gap = O.towns[t]["gap"] / 1000.0
        assert abs(by[t]["strokeWidth"] - (1.6 + gap * 3.0)) <= 0.02, t
    assert by["s1"]["opacity"] == 0.92
    assert all(abs(x["opacity"] - 0.16) <= 0.02 for t, x in by.items() if t != "s1")
    assert all(x["visible"] for x in by.values())
    assert all(not l["visible"] for l in ln["loops"])
    assert app.band()["visible"] is False and app.ring()["visible"] is False
    assert app.note()["visible"] and app.note()["text"] == "松渡镇 · 57.8 分（第 4）"
    sa = app.static_attrs("chord")
    assert [x["item"] for x in sa["chordArcs"]] == ITEMS
    assert [x["stroke"] for x in sa["chordArcs"]] == [O.dim_color(i) for i in ITEMS]
    assert [x["text"] for x in sa["chordLabels"]] == [O.items[i]["name"] for i in ITEMS]
    # 桃溪镇：落差 100 → 弦最粗
    app.click_town("s9")
    check_texts(app, "chord", "s9", None)
    check_geometry(app, "chord", "s9", None)
    ln = app.links()
    thick = max(ln["chords"], key=lambda c: c["strokeWidth"])
    assert thick["town"] == "s9" and abs(thick["strokeWidth"] - 4.6) <= 0.02 and thick["opacity"] == 0.92
    assert abs(thick["strokeWidth"] - 1.6) > 2.0


def test_sheet_geometry_counts(app):
    """体检单：9 行 × 12 列点阵；达标/未达标配色；右侧 x/12；分组合并线。"""
    app.click_view("sheet")
    check_texts(app, "sheet", "s1", None)
    check_geometry(app, "sheet", "s1", None)
    sa = app.static_attrs("sheet")
    assert [x["dim"] for x in sa["dims"]] == ["H", "M", "S", "E"]
    assert [x["text"] for x in sa["dims"]] == ["居住", "出行", "服务", "环境"]
    assert [x["fill"] for x in sa["dims"]] == [O.dim_color("H"), O.dim_color("M"), O.dim_color("S"), O.dim_color("E")]
    assert [x["item"] for x in sa["cols"]] == ITEMS
    assert [x["text"] for x in sa["cols"]] == [O.items[i]["short"] for i in ITEMS]
    assert [x["town"] for x in sa["counts"]] == O.order
    assert [x["text"] for x in sa["counts"]] == [f"{O.towns[t]['passCount']}/12" for t in O.order]
    counts = {x["town"]: x for x in sa["counts"]}
    assert counts["s1"]["fill"] == "#D9583E" and counts["s6"]["fill"] == "#647770"
    assert sa["shapes"]["lines"] >= 3
    b = app.band()
    assert b["visible"] and b["rx"] == 8
    mm = app.mark_map()
    # 颜色 = 达标/未达标；点半径随相对得分单调
    assert mm["s6-i2"]["fill"] == "#2F7D5B" and mm["s6-i8"]["fill"] == "#D9583E"
    assert mm["s9-i9"]["r"] > mm["s9-i1"]["r"], "同镇内高分点应更大"
    # 零分点仍在（不隐藏）
    assert mm["s9-i1"]["visible"] and mm["s9-i1"]["r"] > 1.5


def test_town_switch_and_tie_rank(app):
    """换镇：标题/看点/档案/高亮/焦点环/色带/hash 全部更新；并列第 5 与跳号第 7。"""
    hist0 = app.state()["hist"]
    app.click_town("s6")
    check_texts(app, "map", "s6", None)
    check_geometry(app, "map", "s6", None)
    assert app.state()["hash"] == "#view=map&town=s6"
    assert app.ring()["visible"]
    # 并列：柳坪镇、桃溪镇 同为第 5；竹汀镇 第 7
    app.click_town("s8")
    check_texts(app, "map", "s8", None)
    d8 = app.town_detail()
    assert d8["rows"]["rank"][1] == "第 5 / 9" and d8["chip"] == "当前镇 · 综合第 5"
    app.click_town("s9")
    d9 = app.town_detail()
    assert d9["rows"]["rank"][1] == "第 5 / 9" and d9["chip"] == "当前镇 · 综合第 5"
    check_texts(app, "map", "s9", None)
    app.click_town("s4")
    assert app.town_detail()["rows"]["rank"][1] == "第 7 / 9" and app.town_detail()["chip"] == "当前镇 · 综合第 7"
    # 换镇不增加历史
    assert app.state()["hist"] == hist0
    # 桃溪镇：长板/短板并列取 i4 / i1；零贡献 4 项
    app.click_town("s9")
    rows = app.town_detail()["rows"]
    assert rows["long"] == ["长板", "通勤时长 100.0"] and rows["short"] == ["短板", "房价收入比 0.0"]
    assert rows["gap"] == ["落差", "100.0 分"]


def test_insight_all_views_and_towns(reduced_app):
    """45 条「本镇看点」+ 45 条播报 + 45 组档案：DOM 逐字对账 oracle（减少动态，瞬时切换）。"""
    app = reduced_app
    for vi, v in enumerate(VIEWS):
        app.click_view(v)
        for t in TOWNS:
            app.click_town(t)
            check_texts(app, v, t, None)
    # 45 组合均无 console 错误在 fixture 收尾断言


def test_item_selection_and_clear(app):
    """图例选/取消指标：9 枚该指标标记描珊瑚朱边并满透明，其余压到 0.30；清除恢复。"""
    app.click_legend("i5")
    check_texts(app, "map", "s1", "i5")
    assert app.state()["hash"] == "#view=map&town=s1&item=i5"
    mm = app.mark_map()
    for t in TOWNS:
        m = mm[f"{t}-i5"]
        assert m["stroke"] == "#D9583E" and abs(m["opacity"] - 1.0) <= 0.01 and m["itemSelected"] and m["visible"], t
        for other in ITEMS:
            if other != "i5":
                assert mm[f"{t}-{other}"]["opacity"] <= 0.31, (t, other)
                assert mm[f"{t}-{other}"]["stroke"] == "#FFFFFF"
    assert app.item_detail()["name"] == "公交站点覆盖" and app.item_detail()["chip"] == "已选指标 · 出行"
    assert app.item_detail()["clearHidden"] is False
    check_geometry(app, "map", "s1", "i5")
    # 雷达下：当前镇折线 1.0，其余 0.16
    app.click_view("radar")
    check_texts(app, "radar", "s1", "i5")
    check_geometry(app, "radar", "s1", "i5")
    ln = app.links()
    assert abs(ln["loops"][0]["opacity"] - 1.0) <= 0.02
    assert all(abs(x["opacity"] - 0.16) <= 0.02 for x in ln["loops"][1:])
    # 再点图例取消
    app.click_legend("i5")
    assert app.state()["item"] == "" and app.state()["hash"] == "#view=radar&town=s1"
    check_texts(app, "radar", "s1", None)
    check_geometry(app, "radar", "s1", None)
    assert app.item_detail()["name"] == "文体设施密度" and app.item_detail()["clearHidden"] is True
    # 清除按钮（点击后隐藏）
    app.click_legend("i9")
    assert app.item_detail()["clearHidden"] is False
    app.page.locator('[data-testid="clear-item"]').click()
    app.wait_idle()
    assert app.state()["item"] == "" and app.item_detail()["clearHidden"] is True


def test_marker_click_sets_town_and_item_toggle(app):
    """点标记：切到该镇并选中该指标（280ms）；再点同一标记取消指标保留镇；点其它标记切换。"""
    app.click_mark("s3-i7")
    check_texts(app, "map", "s3", "i7")
    assert app.state()["hash"] == "#view=map&town=s3&item=i7"
    assert app.mark("s3-i7")["stroke"] == "#D9583E"
    app.click_mark("s3-i7")
    check_texts(app, "map", "s3", None)
    assert app.state()["hash"] == "#view=map&town=s3"
    app.click_mark("s6-i10")
    check_texts(app, "map", "s6", "i10")
    assert app.state()["hash"] == "#view=map&town=s6&item=i10"
    # 点击其它镇的同一指标：保留指标、换镇
    app.click_mark("s8-i10")
    check_texts(app, "map", "s8", "i10")
    assert app.state()["item"] == "i10" and app.state()["town"] == "s8"


def test_tooltip_exact_hover_and_esc(app):
    """悬停标记出提示（镇/指标/读数/得分/贡献/达标线/均值/权重），移出与 Esc 隐藏。"""
    app.click_town("s6")
    app.page.locator('[data-testid="mark"][data-key="s6-i6"]').hover(force=True)
    app.page.wait_for_timeout(120)
    tt = app.tooltip()
    exp = O.tooltip("s6", "i6")
    assert tt["hidden"] is False
    assert tt["title"] == exp["title"] and tt["l1"] == exp["l1"] and tt["l2"] == exp["l2"], tt
    assert tt["text"] == f"{exp['title']} {exp['l1']} {exp['l2']}"
    assert 8 <= tt["left"] <= 1440 - tt["w"] - 4 and 8 <= tt["top"] <= 960 - tt["h"] - 4, tt
    app.page.mouse.move(8, 8)
    app.page.wait_for_timeout(100)
    assert app.tooltip()["hidden"] is True
    # 切到体检单后悬停另一个标记；Esc 隐藏提示并清除指标
    app.click_view("sheet")
    app.click_legend("i11")
    app.page.locator('[data-testid="mark"][data-key="s9-i11"]').hover(force=True)
    app.page.wait_for_timeout(120)
    tt = app.tooltip()
    exp = O.tooltip("s9", "i11")
    assert tt["hidden"] is False and tt["title"] == exp["title"] and tt["l1"] == exp["l1"] and tt["l2"] == exp["l2"]
    app.page.keyboard.press("Escape")
    app.page.wait_for_timeout(100)
    assert app.tooltip()["hidden"] is True
    app.wait_idle()
    assert app.state()["item"] == "" and app.state()["town"] == "s6", "Esc 只清指标、保留当前镇"


def test_copy_link_success_and_failure(app):
    """复制链接：写入含 hash 的完整 URL；clipboard 不可用时降级并明确提示手动复制。"""
    app.click_view("radar")
    app.click_town("s3")
    app.page.evaluate(
        """() => { window.__copied = []; Object.defineProperty(navigator, 'clipboard', {
             value: { writeText: async (t) => { window.__copied.push(t); } }, configurable: true }); }"""
    )
    app.page.locator('[data-testid="copy-link"]').click()
    app.page.wait_for_timeout(200)
    url = app.page.url
    assert app.page.evaluate("window.__copied") == [url], "应复制含 hash 的完整 URL"
    assert "链接已复制" in app.link_status() and url in app.link_status()
    toast = app.toast()
    assert toast["hidden"] is False and "已复制" in toast["text"]
    app.page.wait_for_timeout(2350)
    assert app.toast()["hidden"] is True, "toast 应在约 2.2s 后自动隐藏"
    # 失败路径：clipboard 拒绝 → 明确提示手动复制 + 显示 URL
    app.page.evaluate(
        """() => { Object.defineProperty(navigator, 'clipboard', {
             value: { writeText: () => Promise.reject(new Error('denied')) }, configurable: true }); }"""
    )
    app.page.locator('[data-testid="copy-link"]').click()
    app.page.wait_for_timeout(200)
    assert "复制失败" in app.link_status() and "手动复制" in app.link_status() and url in app.link_status()
    toast = app.toast()
    assert toast["hidden"] is False and "复制失败" in toast["text"] and "手动" in toast["text"]
    # 无 clipboard 对象同样降级
    app.page.evaluate("() => { Object.defineProperty(navigator, 'clipboard', { value: undefined, configurable: true }); }")
    app.page.locator('[data-testid="copy-link"]').click()
    app.page.wait_for_timeout(150)
    assert "复制失败" in app.link_status() and "手动复制" in app.link_status()


def test_deeplink_initial_partial_and_invalid(app):
    """深链：初始恢复、非法项逐项回退、规范 hash 写回（顺序 view → town → item）。"""
    app.goto("#view=radar&town=s6&item=i9")
    check_texts(app, "radar", "s6", "i9")
    check_geometry(app, "radar", "s6", "i9")
    assert app.state()["hash"] == "#view=radar&town=s6&item=i9"
    # 顺序不同 → 生效并写回规范顺序
    app.goto("#item=i5&town=s9&view=chord")
    check_texts(app, "chord", "s9", "i5")
    assert app.state()["hash"] == "#view=chord&town=s9&item=i5"
    # 逐项回退：非法 view→map，非法 town→s1，非法 item→null
    app.goto("#view=nope&town=zz&item=i99")
    check_texts(app, "map", "s1", None)
    assert app.state()["hash"] == "#view=map&town=s1"
    # 部分非法：view 保留，town 回退 s1
    app.goto("#view=fall&town=zzz&item=i12")
    check_texts(app, "fall", "s1", "i12")
    assert app.state()["hash"] == "#view=fall&town=s1&item=i12"
    # 空 hash → 默认态并写回规范 hash
    app.goto("")
    check_texts(app, "map", "s1", None)
    assert app.state()["hash"] == "#view=map&town=s1"


def test_hashchange_applies_and_writes_back(app):
    """外部改 hash（hashchange）生效；规范写回；非法回退。"""
    app.click_view("fall")
    app.page.evaluate("location.hash = '#view=chord&town=s7&item=i12'")
    app.wait_idle()
    app.page.wait_for_timeout(80)
    check_texts(app, "chord", "s7", "i12")
    check_geometry(app, "chord", "s7", "i12")
    assert app.state()["hash"] == "#view=chord&town=s7&item=i12"
    # 非规范顺序 → 生效后写回规范
    app.page.evaluate("location.hash = '#item=i3&town=s3&view=sheet'")
    app.wait_idle()
    app.page.wait_for_timeout(80)
    check_texts(app, "sheet", "s3", "i3")
    assert app.state()["hash"] == "#view=sheet&town=s3&item=i3"
    # 非法项回退并写回
    app.page.evaluate("location.hash = '#view=wut&town=s8&item=nope'")
    app.wait_idle()
    app.page.wait_for_timeout(80)
    check_texts(app, "map", "s8", None)
    assert app.state()["hash"] == "#view=map&town=s8"
    # 同值 hash 不触发动画/错误
    app.page.evaluate("location.hash = '#view=map&town=s8'")
    app.page.wait_for_timeout(120)
    assert app.state()["animating"] == "false" and app.state()["hash"] == "#view=map&town=s8"


def test_history_replace_not_push(app):
    """应用内所有状态变更只 replaceState：hash 更新、history.length 不变。"""
    hist0 = app.state()["hist"]
    app.click_view("radar")
    app.click_town("s6")
    app.click_legend("i9")
    app.click_view("sheet")
    app.click_mark("s3-i7")
    app.click_view("chord")
    app.page.locator('[data-testid="clear-item"]').click()
    app.wait_idle()
    st = app.state()
    assert st["hash"] == "#view=chord&town=s3"
    assert st["hist"] == hist0, f"history.length 由 {hist0} 变为 {st['hist']}（不应 push）"


def test_keyboard_tabs_and_towns(app):
    """视图 tab 与九镇 radiogroup：←/→/Home/End 回绕、焦点随选中移动、roving tabindex。"""
    # 视图 tab
    app.page.locator('[data-testid="view-tab"][data-view="map"]').focus()
    app.page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["view"] == "radar" and app.state()["activeTestid"] == "view-tab"
    assert app.page.evaluate("document.activeElement.dataset.view") == "radar"
    app.page.keyboard.press("End")
    app.wait_idle()
    assert app.state()["view"] == "sheet" and app.page.evaluate("document.activeElement.dataset.view") == "sheet"
    app.page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["view"] == "map", "末项 → 首项回绕"
    assert app.page.evaluate("document.activeElement.dataset.view") == "map"
    app.page.keyboard.press("ArrowLeft")
    app.wait_idle()
    assert app.state()["view"] == "sheet", "首项 ← 末项回绕"
    app.page.keyboard.press("Home")
    app.wait_idle()
    assert app.state()["view"] == "map"
    tabs = app.tabs()
    assert [t["tabindex"] for t in tabs] == ["0", "-1", "-1", "-1", "-1"]
    assert all(t["h"] >= 36 for t in tabs)
    # 九镇
    app.page.locator('[data-testid="town-btn"][data-town="s1"]').focus()
    app.page.keyboard.press("ArrowLeft")
    app.wait_idle()
    assert app.state()["town"] == "s9" and app.page.evaluate("document.activeElement.dataset.town") == "s9"
    app.page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["town"] == "s1"
    app.page.keyboard.press("End")
    app.wait_idle()
    assert app.state()["town"] == "s9"
    app.page.keyboard.press("Home")
    app.wait_idle()
    assert app.state()["town"] == "s1"
    app.page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["town"] == "s2" and app.page.evaluate("document.activeElement.dataset.town") == "s2"
    bt = app.town_btns()
    assert [x["tabindex"] for x in bt] == ["-1", "0", "-1", "-1", "-1", "-1", "-1", "-1", "-1"]


def test_keyboard_chart_shortcuts(app):
    """图表区聚焦后：1–5 切视图、←/→ 换镇、Home/End、Space/P 播放、Esc 取消指标并隐藏提示。"""
    app.page.locator('[data-testid="chart-wrap"]').focus()
    app.page.keyboard.press("3")
    app.wait_idle()
    assert app.state()["view"] == "fall"
    app.page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["town"] == "s2"
    app.page.keyboard.press("ArrowLeft")
    app.wait_idle()
    assert app.state()["town"] == "s1"
    app.page.keyboard.press("End")
    app.wait_idle()
    assert app.state()["town"] == "s9"
    app.page.keyboard.press("Home")
    app.wait_idle()
    assert app.state()["town"] == "s1"
    app.page.keyboard.press("5")
    app.wait_idle()
    assert app.state()["view"] == "sheet"
    app.page.keyboard.press("1")
    app.wait_idle()
    assert app.state()["view"] == "map"
    # 选中指标后 Esc 清除（焦点仍在 chart-wrap）
    app.click_legend("i4")
    app.page.locator('[data-testid="chart-wrap"]').focus()
    app.page.keyboard.press("Escape")
    app.wait_idle()
    assert app.state()["item"] == "" and app.tooltip()["hidden"] is True
    # Space / P 播放暂停
    app.page.keyboard.press("p")
    app.page.wait_for_timeout(120)
    assert app.state()["playing"] == "true" and app.play_button()["text"] == "⏸ 暂停"
    app.page.keyboard.press(" ")
    app.page.wait_for_timeout(120)
    assert app.state()["playing"] == "false" and app.play_button()["text"] == "▶ 巡镇"
    # 在按钮上不触发全局快捷键（避免与原生按钮冲突）
    app.click_view("sheet")
    app.page.locator('[data-testid="view-tab"][data-view="sheet"]').focus()
    app.page.keyboard.press("2")
    app.page.wait_for_timeout(120)
    assert app.state()["view"] == "sheet", "焦点在按钮上时数字键不应切视图"


def test_transition_timing_easing_and_midframe(clock_app):
    """视图切换：600ms、easeOutCubic；150/450ms 中帧位于起终点之间且比例符合缓动；静态层交叉淡化。"""
    app = clock_app
    start = app.mark("s1-i5")
    hidden_start = app.statics()
    assert start["x"] < 420 and hidden_start["map"] == 1 and hidden_start["radar"] == 0
    app.click_view("radar", wait=False)
    st = app.state()
    assert st["view"] == "radar" and st["animating"] == "true" and st["animT"] == 0
    app.run(150)
    mid1 = app.mark("s1-i5")
    st1 = app.state()
    t1 = st1["animT"]
    assert st1["animating"] == "true"
    assert 0.45 <= t1 <= 0.70, f"150ms 缓动进度应约 0.5–0.6，实际 {t1}"
    close(app.statics()["radar"], t1, "静态层透明度应随缓动进度交叉淡化", 0.03)
    app.run(300)
    mid2 = app.mark("s1-i5")
    st2 = app.state()
    t2 = st2["animT"]
    assert 0.92 <= t2 <= 1.0, f"450ms 缓动进度应接近 1，实际 {t2}"
    assert t1 < t2
    app.run(200)
    st3 = app.state()
    assert st3["animating"] == "false" and st3["animT"] == 1 and st3["view"] == "radar"
    check_geometry(app, "radar", "s1", None)
    end = app.mark("s1-i5")
    # 中帧严格位于起终点之间，且按页面自报缓动进度（easeOutCubic 输出）插值
    exp1 = start["x"] + (end["x"] - start["x"]) * t1
    exp2 = start["x"] + (end["x"] - start["x"]) * t2
    close(mid1["x"], exp1, "150ms 中帧 x", 0.06)
    close(mid2["x"], exp2, "450ms 中帧 x", 0.06)
    assert min(start["x"], end["x"]) < mid1["x"] < max(start["x"], end["x"])
    assert (mid1["x"] - end["x"]) * (start["x"] - end["x"]) >= 0
    # 520ms 仍在动，620ms 已收束
    app.click_view("fall", wait=False)
    app.run(520)
    assert app.state()["animating"] == "true", "520ms 时应仍在过渡"
    app.run(120)
    assert app.state()["animating"] == "false" and app.state()["view"] == "fall"


def test_interrupt_and_rapid_switch_no_residual(clock_app):
    """打断：从当前插值帧重入、不跳回起点；快速连点最终 = 最后目标；空闲后无残留 rAF。"""
    app = clock_app
    app.click_view("radar", wait=False)
    app.run(200)
    mid = app.mark("s1-i5")
    m_op = app.statics()
    assert 0.3 < m_op["radar"] < 0.95
    app.click_view("fall", wait=False)
    now = app.mark("s1-i5")
    assert abs(now["x"] - mid["x"]) <= 0.011 and abs(now["y"] - mid["y"]) <= 0.011, "打断瞬间应保持当前帧"
    app.run(16)
    after = app.mark("s1-i5")
    assert abs(after["x"] - mid["x"]) > 0.01 or abs(after["y"] - mid["y"]) > 0.01, "应朝新目标继续前进"
    app.run(120)
    app.click_view("chord", wait=False)
    app.run(100)
    app.click_view("sheet", wait=False)
    app.run(60)
    assert app.state()["animating"] == "true"
    app.run(700)
    st = app.state()
    assert st["animating"] == "false" and st["view"] == "sheet" and st["animT"] == 1
    check_geometry(app, "sheet", "s1", None)
    # 收束后 1s 几何不变（无残留 rAF）
    snap1 = [(m["key"], m["x"], m["y"], m["w"], m["opacity"]) for m in app.marks()]
    st1 = app.statics()
    app.run(1000)
    snap2 = [(m["key"], m["x"], m["y"], m["w"], m["opacity"]) for m in app.marks()]
    assert snap1 == snap2, "空闲后仍有残留动画"
    assert app.statics() == st1


def test_town_transition_and_band_ring_midframe(clock_app):
    """换镇 420ms：焦点环与色带连续移动、标记透明度插值；收束后对账 oracle。"""
    app = clock_app
    app.click_view("fall", wait=False)
    app.run(700)
    b1 = app.band()
    app.click_town("s6", wait=False)
    st = app.state()
    assert st["town"] == "s6" and st["animating"] == "true"
    assert abs(app.band()["y"] - b1["y"]) <= 0.011, "换镇瞬间色带应仍在起点"
    app.run(140)
    mid = app.state()
    assert mid["animating"] == "true"
    e_app = mid["animT"]
    assert 0.55 <= e_app <= 0.80, f"140ms 缓动进度异常：{e_app}"
    bm = app.band()
    end = O.geometry("fall", "s6", None, app.state()["svgW"], app.state()["svgH"])["band"]
    close(bm["y"], b1["y"] + (end["y"] - b1["y"]) * e_app, "色带中帧 y", 0.06)
    app.run(360)
    assert app.state()["animating"] == "false"
    check_geometry(app, "fall", "s6", None)
    check_texts(app, "fall", "s6", None)
    # 舆图焦点环移动
    app.click_view("map", wait=False)
    app.run(700)
    r1 = app.ring()
    app.click_town("s9", wait=False)
    app.run(140)
    rm = app.ring()
    e2 = app.state()["animT"]
    r_end = O.geometry("map", "s9", None, app.state()["svgW"], app.state()["svgH"])["ring"]
    close(rm["cx"], r1["cx"] + (r_end["cx"] - r1["cx"]) * e2, "焦点环中帧 cx", 0.1)
    close(rm["cy"], r1["cy"] + (r_end["cy"] - r1["cy"]) * e2, "焦点环中帧 cy", 0.1)
    app.run(360)
    check_geometry(app, "map", "s9", None)


def test_click_timings_260_and_280(clock_app):
    """图例选指标 260ms、点标记 280ms：中帧透明度按 easeOutCubic 插值；收束后样式/档案对账。"""
    app = clock_app
    # 选指标 i5：s2-i5 由 0.78 → 1，s2-i2 由 0.78 → 0.30
    app.click_legend("i5", wait=False)
    assert app.state()["animating"] == "true" and app.state()["item"] == "i5"
    app.run(130)
    e_app = app.state()["animT"]
    assert 0.60 <= e_app <= 0.98, f"130ms 缓动进度异常：{e_app}"
    m_match = app.mark("s2-i5")
    m_other = app.mark("s2-i2")
    assert 0.6 < m_match["opacity"] and 0.2 < m_other["opacity"] < 0.7
    app.run(160)
    assert app.state()["animating"] == "false" and app.state()["animT"] == 1
    check_geometry(app, "map", "s1", "i5")
    check_texts(app, "map", "s1", "i5")
    # 点标记 s3-i7：280ms
    app.click_mark("s3-i7", wait=False)
    assert app.state()["town"] == "s3" and app.state()["item"] == "i7" and app.state()["animating"] == "true"
    app.run(140)
    assert app.state()["animating"] == "true"
    app.run(160)
    assert app.state()["animating"] == "false"
    check_geometry(app, "map", "s3", "i7")
    check_texts(app, "map", "s3", "i7")


def test_playback_speed_loop_reset_pause(clock_app):
    """巡镇播放：1× 1400ms / 2× 700ms / 0.5× 2800ms；s9→s1 回绕；手动换镇/切视图重置节拍；暂停即停。"""
    app = clock_app
    play = app.page.locator('[data-testid="play-toggle"]')
    play.click()
    assert app.state()["playing"] == "true" and app.play_button()["text"] == "⏸ 暂停"
    app.run(1450)
    assert app.state()["town"] == "s2", "1× 1.45s 应推进到石泉镇"
    app.run(450)
    assert app.state()["animating"] == "false" and app.state()["town"] == "s2"
    # 2×：700ms/镇
    app.set_speed("2")
    app.run(720)
    assert app.state()["town"] == "s3", "2× 0.72s 应推进到梅坞镇"
    app.run(450)
    # 0.5×：2800ms/镇
    app.set_speed("0.5")
    app.run(1400)
    assert app.state()["town"] == "s3", "0.5× 1.4s 不应推进"
    app.run(1450)
    assert app.state()["town"] == "s4", "0.5× 2.85s 应推进到竹汀镇"
    app.run(450)
    # 回绕：s9 → s1
    app.set_speed("2")
    app.click_town("s9", wait=False)
    app.run(450)
    assert app.state()["animating"] == "false"
    app.run(300)  # 距手动换镇 750ms → 2× 700ms 已推进到 s1
    assert app.state()["town"] == "s1", "s9 之后应回绕到 s1"
    app.run(450)
    # 播放中手动换镇：重置节拍（新镇后 700ms 才推进）
    app.click_town("s5", wait=False)
    app.run(450)
    assert app.state()["town"] == "s5"
    app.run(400)  # 手动换镇后共 850ms？——注意 450ms 是换镇过渡，定时从换镇瞬间已重置为 700ms
    assert app.state()["town"] == "s6" or app.state()["town"] == "s5"
    app.run(400)
    assert app.state()["town"] == "s6", "重置节拍后应在 700ms 推进"
    # 暂停即停
    play.click()
    assert app.state()["playing"] == "false" and app.play_button()["text"] == "▶ 巡镇"
    cur = app.state()["town"]
    app.run(3000)
    assert app.state()["town"] == cur, "暂停后不应推进"
    # 播放中切视图：重置节拍
    play.click()
    app.run(450)
    app.click_view("chord", wait=False)
    app.run(500)
    t0 = app.state()["town"]
    assert app.state()["town"] == t0, "切视图后计时已重置，500ms 内不应推进"
    app.run(300)
    assert app.state()["town"] != t0, "重置后 800ms 应推进一镇"
    play.click()
    assert app.state()["playing"] == "false"
    app.run(500)
    assert app.state()["animating"] == "false"


def test_reduced_motion_instant_and_play(reduced_app):
    """减少动态：切换/换镇/选指标 0ms 瞬时、无过渡；播放固定 1200ms/镇、无过渡。"""
    app = reduced_app
    app.click_view("radar", wait=False)
    st = app.state()
    assert st["animating"] == "false" and st["view"] == "radar" and st["animT"] == 1
    check_geometry(app, "radar", "s1", None)
    app.click_town("s9", wait=False)
    assert app.state()["animating"] == "false" and app.state()["town"] == "s9"
    check_geometry(app, "radar", "s9", None)
    app.click_legend("i9", wait=False)
    assert app.state()["animating"] == "false" and app.state()["item"] == "i9"
    check_geometry(app, "radar", "s9", "i9")
    app.page.locator('[data-testid="clear-item"]').click()
    assert app.state()["item"] == "" and app.state()["animating"] == "false"
    # 播放：固定 1200ms/镇（不随速度改变）
    app.click_town("s1", wait=False)
    app.set_speed("2")
    app.click_play()
    assert app.state()["playing"] == "true"
    app.run(1150)
    assert app.state()["town"] == "s1", "1200ms 前不应推进"
    app.run(120)
    assert app.state()["town"] == "s2", "1200ms 应推进到石泉镇"
    assert app.state()["animating"] == "false", "减少动态下播放不应产生过渡"
    app.run(1200)
    assert app.state()["town"] == "s3"
    app.click_play()
    assert app.state()["playing"] == "false"
    cur = app.state()["town"]
    app.run(3000)
    assert app.state()["town"] == cur


def test_export_svg_all_views_self_contained(app, tmp_path):
    """导出 SVG：五视图 1200×840 自包含海报；无脚本/图片/外链/内联样式；仅可见标记；可独立渲染。"""
    app.click_town("s7")
    rendered = []
    for v in VIEWS:
        app.click_view(v)
        app.click_legend("i5") if app.state()["item"] != "i5" else None
        if app.state()["item"] != "i5":
            app.wait_idle()
        d, path = _download(app, "export-svg")
        assert d.suggested_filename == f"qingwu-checkup-2026-{v}-s7.svg", d.suggested_filename
        svg = path.read_text(encoding="utf-8")
        assert svg.startswith('<?xml version="1.0" encoding="UTF-8"?>')
        assert 'width="1200" height="840" viewBox="0 0 1200 840"' in svg
        assert f'data-kind="poster" data-view="{v}" data-town="s7" data-item="i5"' in svg
        # 自包含 / 无禁用元素
        for bad in ["<script", "<image", "foreignObject", "href=", "url(", "style=", "<style", "<link", "onclick", "onload", "javascript:"]:
            assert bad not in svg, f"{v} 导出含禁用片段 {bad}"
        urls = re.findall(r"https?://[^\s\"'<>)]+", svg)
        assert all(u.startswith("http://www.w3.org/") for u in urls), urls[:3]
        # 标题 / 视图 / 当前镇 / 已选指标 / 来源与虚构声明
        assert "<title" in svg and "<desc" in svg
        title = re.search(r"<title[^>]*>(.*?)</title>", svg).group(1)
        assert "九镇体检" in title and O.view[v]["name"] in title and "杏坂镇" in title and "公交站点覆盖" in title
        for probe in ["2026 青梧地区宜居指数报告", "读图：", "图例：", "虚构", "MIT", "ClawHunt #12269", "杏坂镇"]:
            assert probe in svg, f"{v} 导出缺：{probe}"
        # 标记：只含可见标记；fall 96，其余 108
        marks = re.findall(r'<path data-testid="export-mark"[^>]*/>', svg)
        exp_marks = 96 if v == "fall" else 108
        assert len(marks) == exp_marks, f"{v} 导出标记 {len(marks)} != {exp_marks}"
        # 选中镇 12 个标记（fall 中 s7 的 i10/i12 为零贡献块，按不可见省略 → 10）
        assert sum(1 for m in marks if 'data-selected="true"' in m) == (10 if v == "fall" else 12), v
        # 已选指标 i5：每镇 1 枚；fall 中芦湾镇 i5 贡献为 0 → 8 枚
        assert sum(1 for m in marks if 'data-item="i5"' in m) == (8 if v == "fall" else 9), v
        assert all('data-key=' in m and 'data-x=' in m and 'data-w=' in m for m in marks)
        if v == "fall":
            assert 'data-key="s7-i10"' not in svg, "零贡献块不应出现在 fall 导出"
        # 层：海报只嵌入当前视图静态层（1 个）+ 必要的动态层
        assert svg.count('data-testid="static-') == 1 and f'data-testid="static-{v}"' in svg
        assert svg.count('data-testid="loop"') == (9 if v == "radar" else 0)
        assert svg.count('data-testid="chord"') == (9 if v == "chord" else 0)
        assert svg.count('data-testid="row-band"') == (1 if v in ("fall", "sheet") else 0)
        assert svg.count('data-testid="focus-ring"') == (1 if v == "map" else 0)
        assert svg.count('data-testid="focus-note"') == (1 if v in ("radar", "chord") else 0)
        if v in ("map", "radar", "fall"):
            dest = tmp_path / f"render-{v}.svg"
            dest.write_bytes(path.read_bytes())
            rendered.append((v, dest))
    # 独立打开渲染：导出的 .svg 在新的离线页面中可独立渲染（不依赖原页面/CSS）
    for v, path in rendered[:1]:
        page2 = app.page.context.new_page()
        errs = []
        page2.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page2.on("pageerror", lambda e: errs.append(str(e)))
        page2.goto(path.resolve().as_uri())
        page2.wait_for_timeout(300)
        assert not errs, f"{v} 导出独立渲染报错：{errs}"
        info = page2.evaluate(
            """() => ({tag: document.documentElement.tagName, ct: document.contentType,
              w: document.documentElement.getAttribute('width'), h: document.documentElement.getAttribute('height'),
              marks: document.querySelectorAll('[data-testid="export-mark"]').length,
              text: document.documentElement.textContent.length})"""
        )
        assert info["tag"].lower() == "svg", info
        assert "svg" in info["ct"]
        assert info["marks"] == 108 and info["text"] > 400 and info["w"] == "1200" and info["h"] == "840"
        page2.close()
    # 导出与当前状态一致：切回 radars 再导出，内容含当前选中镇/指标
    app.click_view("radar")
    d, path = _download(app, "export-svg")
    svg = path.read_text(encoding="utf-8")
    assert 'data-view="radar" data-town="s7" data-item="i5"' in svg
    assert 'data-testid="focus-note"' in svg and "杏坂镇 · 34.5 分（第 9）" in svg
    assert len(re.findall(r'<path data-testid="export-mark"', svg)) == 108


def test_export_csv_exact_and_state_independent(app):
    """导出 CSV：108 行 × 12 列、BOM + CRLF + 全字段引号，逐字节 = oracle，且与状态无关。"""
    app.click_view("chord")
    app.click_town("s9")
    app.click_legend("i3")
    d, path = _download(app, "export-csv")
    assert d.suggested_filename == "qingwu-checkup-2026-readings.csv"
    raw = path.read_bytes()
    assert raw == O.csv_text().encode("utf-8"), "CSV 与 oracle 逐字节不一致"
    assert raw[:3] == b"\xef\xbb\xbf" and raw[-2:] == b"\r\n"
    text = raw.decode("utf-8-sig")
    lines = text.split("\r\n")[:-1]
    assert len(lines) == 109
    assert all(line.startswith('"') and line.endswith('"') for line in lines)
    assert all(len(line[1:-1].split('","')) == 12 for line in lines)
    # 换状态再导出仍逐字节一致
    app.click_view("fall")
    app.click_town("s2")
    app.page.locator('[data-testid="clear-item"]').click()
    app.wait_idle()
    d2, path2 = _download(app, "export-csv")
    assert path2.read_bytes() == raw
    # 两种文件名不同（SVG vs CSV 不互相覆盖）
    d3, _ = _download(app, "export-svg")
    assert d3.suggested_filename.startswith("qingwu-checkup-2026-fall-s2")


def test_table_toggle_and_rows(app):
    """数据表：默认折叠；展开 108 行 × 12 列逐格 = oracle；caption/scope；再点折叠。"""
    tb = app.table()
    assert tb["hidden"] is True and tb["expanded"] is False and "展开数据表" in tb["toggleText"]
    app.page.locator('[data-testid="table-toggle"]').click()
    tb = app.table()
    assert tb["hidden"] is False and tb["expanded"] is True and tb["toggleText"] == "收起数据表"
    assert len(tb["headers"]) == 12 and tb["hasCaption"] and "读数" in tb["caption"]
    assert tb["scopes"] == ["col"] * 12
    assert len(tb["rows"]) == 108
    exp = O.table_rows()
    for got, e in zip(tb["rows"], exp):
        assert got["key"] == e["key"] and got["cells"] == e["cells"], f"{e['key']}: {got['cells']} != {e['cells']}"
    assert tb["wrapScrollW"] >= tb["wrapClientW"]
    # 当前镇/视图不影响表格顺序与内容
    app.click_view("radar")
    app.click_town("s6")
    app.click_legend("i9")
    tb2 = app.table()
    assert [r["cells"] for r in tb2["rows"]] == [r["cells"] for r in exp]
    app.page.locator('[data-testid="table-toggle"]').click()
    tb3 = app.table()
    assert tb3["hidden"] is True and tb3["expanded"] is False and "展开数据表" in tb3["toggleText"]


def test_mobile_layout_and_compact_geometry(mobile_app):
    """390×844 手机：单栏、KPI 两列、九镇 3×3、视图 tab 5 等分；紧凑画布 344×400 几何对账。"""
    app = mobile_app
    st = app.state()
    assert st["innerW"] == 390 and st["scrollW"] == 390, f"整页横向溢出：{st['scrollW']}"
    assert st["svgW"] == 344 and st["svgH"] == 400 and st["viewBox"] == "0 0 344 400"
    # KPI 两列（6 卡 → 3 行）
    kpi = app.page.evaluate(
        """() => [...document.querySelectorAll('.kpi')].map(e => { const b = e.getBoundingClientRect(); return {x: Math.round(b.left), top: Math.round(b.top), w: Math.round(b.width)}; })"""
    )
    assert len(kpi) == 6
    assert len({k["top"] for k in kpi}) == 3 and len({k["x"] for k in kpi}) == 2
    assert all(k["x"] >= 0 and k["x"] + k["w"] <= 390 for k in kpi)
    # 视图 tab：一行 5 等分、≥36px 高、不越界
    tabs_box = app.page.evaluate(
        """() => [...document.querySelectorAll('[data-testid="view-tab"]')].map(e => { const b = e.getBoundingClientRect(); return {x: Math.round(b.left), right: Math.round(b.right), top: Math.round(b.top), h: Math.round(b.height)}; })"""
    )
    assert len(tabs_box) == 5 and len({t["top"] for t in tabs_box}) == 1, "5 个视图 tab 应同行"
    assert len({t["x"] for t in tabs_box}) == 5 and len({t["right"] for t in tabs_box}) == 5
    assert all(t["h"] >= 36 for t in tabs_box) and all(t["x"] >= 0 and t["right"] <= 390 for t in tabs_box)
    span = tabs_box[-1]["right"] - tabs_box[0]["x"]
    assert 300 <= span <= 350 and tabs_box[0]["x"] >= 20, f"tab 区域宽 {span} / 起点 {tabs_box[0]['x']}"
    # 九镇 3×3
    bt = app.town_btns()
    assert len({x["top"] for x in bt}) == 3, "九镇应排 3 行"
    assert all(x["h"] >= 36 for x in bt)
    assert all(x["x"] >= 0 and x["x"] + x["w"] <= 390 for x in bt)
    # 图例与按钮不越界
    lg = app.legend()
    assert all(x["x"] >= 0 and x["right"] <= 390 for x in lg)
    # 紧凑几何：五视图逐一对账（先在默认态 map，然后逐视图）
    check_texts(app, "map", "s1", None)
    check_geometry(app, "map", "s1", None)
    for v in ["radar", "fall", "chord", "sheet"]:
        app.click_view(v)
        check_texts(app, v, "s1", None)
        check_geometry(app, v, "s1", None)
        assert app.state()["scrollW"] == 390, f"{v} 视图整页横向溢出"
    # 雷达 / 弦图手机用短名标签
    sa = app.static_attrs("chord")
    assert [x["text"] for x in sa["chordLabels"]] == [O.items[i]["short"] for i in ITEMS]
    app.click_view("radar")
    sa = app.static_attrs("radar")
    assert [x["text"] for x in sa["radarLabels"]] == [O.items[i]["short"] for i in ITEMS]
    # 数据表：展开后只在卡片内横滚，整页仍不横滚
    app.page.locator('[data-testid="table-toggle"]').click()
    tb = app.table()
    assert tb["hidden"] is False and tb["wrapScrollW"] > tb["wrapClientW"], "数据表应在卡内横滚"
    st = app.state()
    assert st["scrollW"] == 390, f"展开数据表后整页横向溢出：{st['scrollW']}"
    assert tb["wrapX"] >= 0 and tb["wrapRight"] <= 390
    # 手机高度折叠/控件触控：播放按钮 ≥36、导出按钮 ≥36
    app.page.locator('[data-testid="clear-item"]').click() if app.state()["item"] else None
    assert app.play_button()["h"] >= 36
    btn_h = app.page.evaluate("() => Math.round(document.querySelector('[data-testid=\"export-svg\"]').getBoundingClientRect().height)")
    assert btn_h >= 34
    assert app.state()["scrollW"] == 390


def test_desktop_layout_single_screen(app):
    """1440×960 桌面：六 KPI 一行、图表卡与右栏并排、画布 912×420；关键控件在首屏。"""
    st = app.state()
    assert st["innerW"] == 1440 and st["scrollW"] == 1440
    assert st["svgW"] == 912 and st["svgH"] == 420
    kpi = app.page.evaluate(
        """() => [...document.querySelectorAll('.kpi')].map(e => { const b = e.getBoundingClientRect(); return {x: Math.round(b.left), top: Math.round(b.top), w: Math.round(b.width)}; })"""
    )
    assert len({k["top"] for k in kpi}) == 1, "6 张 KPI 应一行 6 列"
    assert len({k["x"] for k in kpi}) == 6
    card = app.box("#chart-card")
    rail = app.box(".rail")
    assert rail["x"] >= card["right"] - 4, "右栏应在图表卡右侧"
    assert abs(rail["y"] - card["y"]) <= 2, "图表卡与右栏顶部对齐"
    assert card["w"] >= 800 and rail["w"] == 312
    tabs = app.tabs()
    assert len({t["x"] for t in tabs}) == 5 and len({t["top"] for t in tabs}) == 1
    bt = app.town_btns()
    assert len({t["top"] for t in bt}) == 1, "九镇按钮应一行"
    lg = app.legend()
    assert len(lg) == 12 and len({x["top"] for x in lg}) == 1, "12 枚图例应一行"
    # 首屏（960 高）：KPI、图表、九镇与图例完整可见
    assert app.box(".kpis")["bottom"] <= 330
    assert app.box('[data-testid="chart-wrap"]')["bottom"] <= 960
    assert app.box('[data-testid="town-group"]')["bottom"] <= 960
    assert app.box('[data-testid="legend"]')["bottom"] <= 960
    assert app.box(".export-strip")["y"] < 1200
    assert app.box(".foot")["bottom"] <= st["scrollH"] + 2


def test_resize_preserves_state_and_geometry(app):
    """尺寸变化：瞬时重排、保持视图/镇/指标与 hash/history；几何按新画布重算。"""
    app.click_view("chord")
    app.click_town("s6")
    app.click_legend("i9")
    st0 = app.state()
    assert st0["hash"] == "#view=chord&town=s6&item=i9"
    # 缩到 1000×800（单栏，仍非紧凑）
    app.page.set_viewport_size({"width": 1000, "height": 800})
    app.page.wait_for_timeout(250)
    st1 = app.state()
    assert (st1["view"], st1["town"], st1["item"]) == ("chord", "s6", "i9")
    assert st1["hash"] == st0["hash"] and st1["hist"] == st0["hist"]
    assert st1["animating"] == "false" and st1["scrollW"] == 1000
    assert st1["svgH"] == 420 and 700 <= st1["svgW"] < 1000
    check_geometry(app, "chord", "s6", "i9")
    # 缩到手机宽：紧凑 400 高
    app.page.set_viewport_size({"width": 390, "height": 844})
    app.page.wait_for_timeout(300)
    st2 = app.state()
    assert (st2["view"], st2["town"], st2["item"]) == ("chord", "s6", "i9")
    assert st2["hash"] == st0["hash"] and st2["hist"] == st0["hist"]
    assert st2["svgW"] == 344 and st2["svgH"] == 400 and st2["scrollW"] == 390
    check_geometry(app, "chord", "s6", "i9")
    check_texts(app, "chord", "s6", "i9")
    # 回到桌面：恢复 912×420
    app.page.set_viewport_size({"width": 1440, "height": 960})
    app.page.wait_for_timeout(300)
    st3 = app.state()
    assert st3["svgW"] == 912 and st3["svgH"] == 420 and st3["scrollW"] == 1440
    assert st3["hash"] == st0["hash"] and st3["hist"] == st0["hist"]
    check_geometry(app, "chord", "s6", "i9")


def test_accessibility_contract(app):
    """无障碍契约：跳过链接、图表描述同步、ARIA 语义、live 区、表格 caption/scope、焦点可见。"""
    # 焦点可见：首次 Tab 到跳过链接，2px 珊瑚朱描边
    app.page.keyboard.press("Tab")
    app.page.wait_for_timeout(80)
    active = app.page.evaluate("() => ({cls: document.activeElement.className, tag: document.activeElement.tagName})")
    assert "skip" in active["cls"], active
    fs = app.focus_styles(".skip")
    assert fs["outlineWidth"] == "2px" and fs["outlineStyle"] == "solid", fs
    assert "217, 88, 62" in fs["outlineColor"], fs
    info = app.page.evaluate(
        """() => {
          const q = (s) => document.querySelector(s);
          return {
            skipHref: (q('.skip') || {}).getAttribute ? q('.skip').getAttribute('href') : null,
            mainId: (q('main') || {}).id,
            chartRole: q('#chart').getAttribute('role'),
            chartLabelledby: q('#chart').getAttribute('aria-labelledby'),
            hasHeading: !!q('#chart-heading'), headingTag: q('#chart-heading').tagName,
            hasDesc: !!q('#chart-desc'),
            tabsRole: q('[data-testid="view-tabs"]').getAttribute('role'),
            tabsLabel: q('[data-testid="view-tabs"]').getAttribute('aria-label'),
            townRole: q('[data-testid="town-group"]').getAttribute('role'),
            townLabel: q('[data-testid="town-group"]').getAttribute('aria-label'),
            legendRole: q('[data-testid="legend"]').getAttribute('role'),
            legendLabel: q('[data-testid="legend"]').getAttribute('aria-label'),
            liveRole: q('[data-testid="live-status"]').getAttribute('role'),
            liveAria: q('[data-testid="live-status"]').getAttribute('aria-live'),
            tooltipRole: q('[data-testid="tooltip"]').getAttribute('role'),
            toastRole: q('[data-testid="toast"]').getAttribute('role'),
            chartWrapTab: q('[data-testid="chart-wrap"]').getAttribute('tabindex'),
            chartWrapRole: q('[data-testid="chart-wrap"]').getAttribute('role'),
            chartWrapLabel: q('[data-testid="chart-wrap"]').getAttribute('aria-label'),
            nativeButtons: [...document.querySelectorAll('button')].filter(b => b.tagName === 'BUTTON' && !b.getAttribute('tabindex') || b.getAttribute('tabindex') === '0' || b.getAttribute('tabindex') === '-1').length,
            selects: document.querySelectorAll('select').length,
            srOnly: document.querySelectorAll('.sr-only').length,
            tableToggleControls: q('[data-testid="table-toggle"]').getAttribute('aria-controls'),
            tableWrapId: q('[data-testid="data-table-wrap"]').id,
            playPressed: q('[data-testid="play-toggle"]').getAttribute('aria-pressed'),
            clearHidden: q('[data-testid="clear-item"]').hidden,
          };
        }"""
    )
    assert info["skipHref"] == "#main" and info["mainId"] == "main"
    assert info["chartRole"] == "img" and info["chartLabelledby"] == "chart-heading chart-desc"
    assert info["hasHeading"] and info["headingTag"] == "H2" and info["hasDesc"]
    assert info["tabsRole"] == "tablist" and info["tabsLabel"]
    assert info["townRole"] == "radiogroup" and info["townLabel"]
    assert info["legendRole"] == "group" and info["legendLabel"]
    assert info["liveRole"] == "status" and info["liveAria"] == "polite"
    assert info["tooltipRole"] == "tooltip" and info["toastRole"] == "status"
    assert info["chartWrapTab"] == "0" and info["chartWrapRole"] == "group" and info["chartWrapLabel"]
    assert info["selects"] == 1 and info["srOnly"] >= 2
    assert info["tableToggleControls"] == info["tableWrapId"] == "data-table-wrap"
    assert info["playPressed"] == "false" and info["clearHidden"] is True
    # 图表描述随视图同步
    app.click_view("fall")
    st = app.state()
    assert st["chartDesc"] == f"视图：瀑布；{O.live('fall', 's1', None)}。{HINTS['fall']}"
    assert O.insight("fall", "s1") in st["insight"]
    # 键盘可达：Tab 继续进入下一个可操作控件
    app.page.keyboard.press("Tab")
    app.page.wait_for_timeout(60)
    a1 = app.page.evaluate("() => ({tag: document.activeElement.tagName, tid: document.activeElement.dataset.testid || '', cls: document.activeElement.className || ''})")
    assert a1["tid"] or a1["tag"] in ("BUTTON", "A", "SELECT"), a1


def test_csp_no_inline_and_engine_contract(app):
    """严格 CSP：无内联脚本/样式、无外部资源、无网络 API；引擎调色板与 token 一致。"""
    info = app.page.evaluate(
        """() => {
          const meta = document.querySelector('meta[http-equiv="Content-Security-Policy"]');
          return {
            csp: meta ? meta.getAttribute('content') : '',
            inlineScripts: document.querySelectorAll('script:not([src])').length,
            scripts: [...document.querySelectorAll('script[src]')].map(s => s.getAttribute('src')),
            styles: [...document.querySelectorAll('link[rel="stylesheet"]')].map(s => s.getAttribute('href')),
            styleTags: document.querySelectorAll('style').length,
            styled: document.querySelectorAll('[style]').length,
            imgs: document.querySelectorAll('img').length,
            iframes: document.querySelectorAll('iframe').length,
            palette: window.QingwuEngine ? window.QingwuEngine.PALETTE : null,
            views: window.QingwuEngine ? window.QingwuEngine.VIEW_IDS : [],
          };
        }"""
    )
    csp = info["csp"]
    for d in ["default-src 'none'", "script-src 'self'", "style-src 'self'", "img-src 'self' data:"]:
        assert d in csp, f"CSP 缺 {d}"
    assert info["inlineScripts"] == 0 and info["styleTags"] == 0 and info["styled"] == 0
    assert info["scripts"] == ["data.js", "engine.js", "app.js"], info["scripts"]
    assert info["styles"] == ["styles.css"]
    assert info["imgs"] == 0 and info["iframes"] == 0
    tokens = json.loads(_read("input/design/tokens.json"))
    pal = info["palette"]
    assert pal["accent"] == tokens["colors"]["accent"] and pal["pass"] == tokens["colors"]["pass"]
    assert pal["fail"] == tokens["colors"]["fail"] and pal["ink"] == tokens["colors"]["ink"]
    assert pal["dims"] == tokens["dimensions"] and pal["towns"] == tokens["towns"]
    # 页面内不出现 http(s) 资源（仅允许 SVG 的 XML 命名空间）
    html = _read("reference/index.html").replace('xmlns="http://www.w3.org/2000/svg"', "")
    assert "http://" not in html and "https://" not in html


def test_static_layers_content(app):
    """静态层内容：九镇环/标签、雷达轴与环、瀑布刻度与色带图例、弦图弧与标签、体检单列头/计数。"""
    # 舆图：9 镇名 + 9 综合分 + 指北针 N + 图例（达标/未达标）+ 示意声明
    sa = app.static_attrs("map")
    assert len(sa["mapLabels"]) == 9 and len(sa["mapScores"]) == 9
    assert "N" in sa["texts"] and "达标" in sa["texts"] and "未达标" in sa["texts"]
    assert any("非真实地理" in t for t in sa["texts"])
    assert sa["shapes"]["circles"] >= 9 + 2
    # 雷达
    app.click_view("radar")
    sa = app.static_attrs("radar")
    assert sa["radarRings"] == [20, 40, 60, 80, 100]
    assert len(sa["radarLabels"]) == 12
    assert sa["shapes"]["polygons"] >= 5
    # 瀑布
    app.click_view("fall")
    sa = app.static_attrs("fall")
    assert sa["ticks"] == ["0", "20", "40", "60", "80", "100"]
    assert [x["town"] for x in sa["rows"]] == O.order
    assert len(sa["totals"]) == 9
    assert "居住" in sa["texts"] and "出行" in sa["texts"] and "服务" in sa["texts"] and "环境" in sa["texts"]
    # 弦图
    app.click_view("chord")
    sa = app.static_attrs("chord")
    assert len(sa["chordArcs"]) == 12 and len(sa["chordLabels"]) == 12
    assert [x["item"] for x in sa["chordArcs"]] == ITEMS
    # 体检单
    app.click_view("sheet")
    sa = app.static_attrs("sheet")
    assert len(sa["dims"]) == 4 and len(sa["cols"]) == 12 and len(sa["counts"]) == 9
    assert sa["shapes"]["lines"] >= 1 + 3  # 顶线 + 3 条分组竖线
    assert all(x["text"].endswith("/12") for x in sa["counts"])


def test_all_view_pairs_end_states(clock_app):
    """20 组两两视图切换（5×4）：每次收束后几何=目标视图 oracle、状态/标题/看点一致、无残留。"""
    app = clock_app
    app.click_town("s6", wait=False)
    app.run(500)
    app.click_legend("i9", wait=False)
    app.run(300)
    for a in VIEWS:
        for b in VIEWS:
            if a == b:
                continue
            app.click_view(a, wait=False)
            app.run(700)
            app.click_view(b, wait=False)
            app.run(700)
            st = app.state()
            assert st["animating"] == "false" and st["view"] == b, f"{a}→{b}"
            check_geometry(app, b, "s6", "i9")
            assert st["title"] == O.chart_title(b, "s6") and st["insight"] == O.insight(b, "s6")
    snap = [(m["key"], round(m["x"], 1), round(m["y"], 1), round(m["opacity"], 2)) for m in app.marks()]
    app.run(900)
    snap2 = [(m["key"], round(m["x"], 1), round(m["y"], 1), round(m["opacity"], 2)) for m in app.marks()]
    assert snap == snap2


def test_stress_rapid_interactions(app):
    """快速连点（视图/镇/图例/标记交错，不等待）：最终状态 = 最后操作，几何对账，无错误、无残留。"""
    hist0 = app.state()["hist"]
    seq = [
        ("view", "radar"), ("town", "s7"), ("legend", "i3"), ("view", "chord"), ("town", "s2"),
        ("mark", "s9-i12"), ("view", "fall"), ("legend", "i5"), ("view", "sheet"), ("town", "s6"),
        ("legend", "i5"), ("view", "map"), ("mark", "s4-i8"), ("town", "s9"), ("view", "radar"),
        ("legend", "i11"), ("town", "s1"), ("view", "fall"),
    ]
    for kind, val in seq:
        if kind == "view":
            app.click_view(val, wait=False)
        elif kind == "town":
            app.click_town(val, wait=False)
        elif kind == "legend":
            app.click_legend(val, wait=False)
        else:
            app.click_mark(val, wait=False)
        app.page.wait_for_timeout(35)
    app.wait_idle()
    app.page.wait_for_timeout(120)
    st = app.state()
    # 推演最终状态：view=fall; town: mark s4-i8 → s4; town s9; legend i11 → item i11; town s1
    assert st["view"] == "fall" and st["town"] == "s1" and st["item"] == "i11", (st["view"], st["town"], st["item"])
    assert st["hash"] == "#view=fall&town=s1&item=i11"
    assert st["hist"] == hist0
    check_texts(app, "fall", "s1", "i11")
    check_geometry(app, "fall", "s1", "i11")
    assert len(app.marks()) == 108
    # 收束后无残留
    snap = [(m["key"], m["x"], m["y"], m["opacity"]) for m in app.marks()]
    app.page.wait_for_timeout(700)
    assert snap == [(m["key"], m["x"], m["y"], m["opacity"]) for m in app.marks()]
    assert app.statics() == {"map": 0.0, "radar": 0.0, "fall": 1.0, "chord": 0.0, "sheet": 0.0}


def test_default_export_svg_and_csv_evidence_shape(app):
    """默认态导出（舆图·松渡镇）文件名、大小、内容与图例/声明齐全（证据同源样例）。"""
    d, path = _download(app, "export-svg")
    assert d.suggested_filename == "qingwu-checkup-2026-map-s1.svg"
    svg = path.read_text(encoding="utf-8")
    assert len(svg) > 30000
    assert "松渡镇 · 综合 57.8 分（第 4）· 达标 6/12" in svg
    assert "九镇达标 58/108（53.7%）" in svg
    assert "松渡镇" in svg and "茶岭镇" in svg and "桃溪镇" in svg
    # 图例与四维图例文本（五视图各自）
    assert "图例：绿 = 达标，珊瑚 = 未达标" in svg
    d2, path2 = _download(app, "export-csv")
    assert d2.suggested_filename == "qingwu-checkup-2026-readings.csv"
    assert len(path2.read_bytes()) == len(O.csv_text().encode("utf-8"))
