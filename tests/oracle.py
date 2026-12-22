# -*- coding: utf-8 -*-
"""九镇体检 · 独立复算 oracle（只读 input/data/ 原始读数，不引用 reference/ 任何代码）。

用整数定点（百分之一 / 十分之一）复算全部派生值，供 tests/test_story.py 对照页面 DOM：
  - 相对得分：九镇极差归一（负向指标反向），1000 倍半入 → 1 位小数
  - 加权贡献：相对得分 × 权重 ÷ 100，100 倍半入 → 2 位小数
  - 综合分：十二项加权贡献之和，10 倍半入 → 1 位小数
  - 排名：综合分降序，并列同名次、后续跳号；展示序并列按镇序（s1→s9）
  - 达标：按各指标绝对达标线（正向 ≥、负向 ≤，含端点）
  - 档案：长板/短板（相对得分最高/最低；并列取指标序小者）、落差、四维得分、加权贡献最高/最低、零贡献数
  - 五视图几何：与 reference/engine.js 同一组公式（由 brief §4.5 定义），在 Python 侧独立实现

用法：
    python tests/oracle.py                 # 打印摘要
    python tests/dump_oracle.py            # 写 evidence/oracle.txt
"""
from __future__ import annotations

import json
import math
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "input" / "data"

PALETTE = {
    "accent": "#D9583E", "pass": "#2F7D5B", "fail": "#D9583E", "blue": "#1F5FA8", "white": "#FFFFFF",
    "dims": {"H": "#2C5F8A", "M": "#C9812F", "S": "#7A5EA8", "E": "#4E8A3E"},
    "towns": {"s1": "#275A9C", "s2": "#7C8F3A", "s3": "#C2607A", "s4": "#1F8A8C", "s5": "#D08A2E",
              "s6": "#2F7D5B", "s7": "#A6533A", "s8": "#6A6BB5", "s9": "#B05A8E"},
}

HINTS = {
    "map": "每镇一环：十二枚圆点按居住 / 出行 / 服务 / 环境各 3 项顺时针排布；点越大相对得分越高，绿 = 达标、珊瑚 = 未达标；当前镇外有虚线圈。",
    "radar": "十二条轴 = 十二项指标；每镇一条闭合折线，顶点离圆心越远相对得分越高（外圈 = 100）；当前镇折线加粗并填充。",
    "fall": "每行一镇：十二项加权贡献（相对得分 × 权重 ÷ 100）从左向右累加，终点短竖线 = 综合分（0–100）；零贡献块宽为 0。",
    "chord": "外圈十二段 = 十二项指标，每段 9 个镇点；每镇一条弦连起长板与短板，弦越粗落差越大；当前镇弦与端点高亮。",
    "sheet": "九行 = 九镇（综合分降序，并列按镇序），十二列 = 十二项指标；点越大相对得分越高，绿 = 达标、珊瑚 = 未达标；右侧为达标项数。",
}


def rhu(num: int, den: int) -> int:
    """半入整数除法：round_half_up(num / den)（num ≥ 0, den > 0）。"""
    return (2 * num + den) // (2 * den)


def cents(v) -> int:
    return int(Decimal(str(v)) * 100)


def f1(tenths: int) -> str:
    return f"{tenths / 10:.1f}"


def f2c(c: int) -> str:
    return f"{c / 100:.2f}"


def raw_str(c: int, dec: int) -> str:
    return f"{c / 100:.{dec}f}"


def raw_text(ind: dict, c: int) -> str:
    return raw_str(c, ind["decimals"]) + ("%" if ind["unit"] == "%" else " " + ind["unit"])


def mean_value(ind: dict) -> str:
    return f"{ind['meanRaw'] / 100:.1f}"


def mean_text(ind: dict) -> str:
    return mean_value(ind) + ("%" if ind["unit"] == "%" else " " + ind["unit"])


def target_text(ind: dict) -> str:
    return ("≥ " if ind["dir"] > 0 else "≤ ") + raw_text(ind, ind["targetCents"])


class Oracle:
    def __init__(self, root: Path = ROOT):
        self.root = root
        data = root / "input" / "data"
        self.meta = json.loads((data / "meta.json").read_text(encoding="utf-8"))
        self.town_list = json.loads((data / "towns.json").read_text(encoding="utf-8"))
        self.inds = json.loads((data / "indicators.json").read_text(encoding="utf-8"))
        self.town_ids = [t["id"] for t in self.town_list]
        self.item_ids = [i["id"] for i in self.inds]
        self.town = {t["id"]: t for t in self.town_list}   # 镇元数据（u/v/tag/blurb 等）
        self.ind = {i["id"]: dict(i) for i in self.inds}
        self.towns = {}   # 派生：镇读数/得分/综合分/排名/长短板
        self.items = {}   # 派生：指标统计
        for i in self.ind.values():
            i["targetCents"] = cents(i["target"])
        self.views = [v["id"] for v in self.meta["views"]]
        self.view = {v["id"]: v for v in self.meta["views"]}
        self.dim_name = {d["id"]: d["name"] for d in self.meta["dimensions"]}
        self.dim_order = [d["id"] for d in self.meta["dimensions"]]
        self._read()
        self._compute()

    # ------------------------------------------------------------ 原始读数
    def _read(self):
        lines = (DATA / "readings.csv").read_text(encoding="utf-8").strip().split("\n")
        assert lines[0] == "town,item,value"
        self.raw = {}
        for line in lines[1:]:
            t, i, v = line.split(",")
            self.raw[(t, i)] = cents(v)
        assert len(self.raw) == 108

    # ------------------------------------------------------------ 派生
    def _compute(self):
        raw, q, c = self.raw, {}, {}
        items = {}
        for iid in self.item_ids:
            ind = self.ind[iid]
            vals = [raw[(t, iid)] for t in self.town_ids]
            mn, mx = min(vals), max(vals)
            sum_raw = 0
            sum_q = 0
            pass_towns = []
            best, worst = self.town_ids[0], self.town_ids[0]
            for k, tid in enumerate(self.town_ids):
                v = vals[k]
                num = (v - mn) if ind["dir"] > 0 else (mx - v)
                qt = rhu(num * 1000, mx - mn)
                q[(tid, iid)] = qt
                c[(tid, iid)] = (2 * qt * ind["weight"] + 10) // 20
                sum_raw += v
                sum_q += qt
                ok = v >= ind["targetCents"] if ind["dir"] > 0 else v <= ind["targetCents"]
                if ok:
                    pass_towns.append(tid)
                if ind["dir"] > 0:
                    if v > raw[(best, iid)]:
                        best = tid
                    if v < raw[(worst, iid)]:
                        worst = tid
                else:
                    if v < raw[(best, iid)]:
                        best = tid
                    if v > raw[(worst, iid)]:
                        worst = tid
            items[iid] = dict(ind)
            items[iid].update({
                "min": mn, "max": mx, "meanRaw": ((sum_raw + 45) // 90) * 10,
                "meanScore": (2 * sum_q + 9) // 18,
                "passTowns": pass_towns, "passCount": len(pass_towns), "bestTown": best, "worstTown": worst,
            })
        self.q, self.c = q, c
        towns = {}
        for tid in self.town_ids:
            passes, fails = [], []
            sum_c = 0
            for iid in self.item_ids:
                sum_c += c[(tid, iid)]
                ok = raw[(tid, iid)] >= self.ind[iid]["targetCents"] if self.ind[iid]["dir"] > 0 else raw[(tid, iid)] <= self.ind[iid]["targetCents"]
                (passes if ok else fails).append(iid)
            comp = (sum_c + 5) // 10
            qs = [q[(tid, iid)] for iid in self.item_ids]
            mx_q, mn_q = max(qs), min(qs)
            long_id = next(i for i in self.item_ids if q[(tid, i)] == mx_q)
            short_id = next(i for i in self.item_ids if q[(tid, i)] == mn_q)
            cs = [c[(tid, iid)] for iid in self.item_ids]
            hi_id = next(i for i in self.item_ids if c[(tid, i)] == max(cs))
            lo_id = next(i for i in self.item_ids if c[(tid, i)] == min(cs))
            dims = {}
            for d in self.dim_order:
                s = sum(c[(tid, i)] for i in self.item_ids if self.ind[i]["dim"] == d)
                dims[d] = (4 * s + 5) // 10
            strong = max(self.dim_order, key=lambda d: (dims[d], -self.dim_order.index(d)))
            weak = min(self.dim_order, key=lambda d: (dims[d], self.dim_order.index(d)))
            t = self.town[tid]
            towns[tid] = {
                "id": tid, "name": t["name"], "tag": t["tag"], "blurb": t["blurb"], "u": t["u"], "v": t["v"],
                "color": PALETTE["towns"][tid], "comp": comp, "rank": 0, "passCount": len(passes),
                "passes": passes, "fails": fails, "long": long_id, "short": short_id, "gap": mx_q - mn_q,
                "dims": dims, "strongDim": strong, "weakDim": weak,
                "hiContrib": hi_id, "loContrib": lo_id, "zeroContrib": sum(1 for x in cs if x == 0),
                "gapRank": 0,
            }
        for tid in self.town_ids:
            towns[tid]["rank"] = 1 + sum(1 for o in self.town_ids if towns[o]["comp"] > towns[tid]["comp"])
            towns[tid]["gapRank"] = 1 + sum(1 for o in self.town_ids if towns[o]["gap"] > towns[tid]["gap"])
        order = sorted(self.town_ids, key=lambda t: (-towns[t]["comp"], self.town_ids.index(t)))
        self.order = order
        total_pass = sum(towns[t]["passCount"] for t in self.town_ids)
        sum_comp = sum(towns[t]["comp"] for t in self.town_ids)
        mean_comp = (2 * sum_comp + 9) // 18
        pass_rate = rhu(total_pass * 1000, 108)
        weak_item = min(self.item_ids, key=lambda i: (items[i]["meanScore"], self.item_ids.index(i)))
        dim_avg = {}
        for d in self.dim_order:
            s = sum(towns[t]["dims"][d] for t in self.town_ids)
            dim_avg[d] = (2 * s + 9) // 18
        weak_dim = min(self.dim_order, key=lambda d: (dim_avg[d], self.dim_order.index(d)))
        top_town, low_town = order[0], order[-1]
        max_gap_town = max(self.town_ids, key=lambda t: (towns[t]["gap"], -self.town_ids.index(t)))
        self.towns, self.items = towns, items
        self.total_pass, self.pass_rate, self.mean_comp = total_pass, pass_rate, mean_comp
        self.weak_item, self.weak_dim, self.dim_avg = weak_item, weak_dim, dim_avg
        self.top_town, self.low_town, self.max_gap_town = top_town, low_town, max_gap_town

    # ------------------------------------------------------------ 谓词与格式化
    def passed(self, tid, iid):
        ind = self.ind[iid]
        v = self.raw[(tid, iid)]
        return v >= ind["targetCents"] if ind["dir"] > 0 else v <= ind["targetCents"]

    def q_of(self, tid, iid):
        return self.q[(tid, iid)]

    def c_of(self, tid, iid):
        return self.c[(tid, iid)]

    def color_of(self, tid):
        return PALETTE["towns"][tid]

    def dim_color(self, key):
        """传指标 id（i1..i12）或维度 id（H/M/S/E）均可。"""
        if key in self.ind:
            return PALETTE["dims"][self.ind[key]["dim"]]
        return PALETTE["dims"][key]

    # ------------------------------------------------------------ 文案（与页面逐字一致）
    def kpis(self):
        top, low, weak = self.towns[self.top_town], self.towns[self.low_town], self.items[self.weak_item]
        gap_town = self.towns[self.max_gap_town]
        return {
            "top": (top["name"], f"{f1(top['comp'])} 分 · 九镇第 {top['rank']}"),
            "low": (low["name"], f"{f1(low['comp'])} 分 · 九镇第 {low['rank']}"),
            "mean": (f1(self.mean_comp), "九镇综合分均值"),
            "pass": (f"{self.total_pass} / 108", f"达标率 {f1(self.pass_rate)}%"),
            "weak": (weak["name"], f"均分 {f1(weak['meanScore'])} · 仅 {weak['passCount']} 镇达标"),
            "gap": (f1(self.towns[self.max_gap_town]["gap"]), f"{gap_town['name']} 长板−短板（九镇最大）"),
        }

    def insight(self, view, tid):
        t = self.towns[tid]
        L, S = self.items[t["long"]], self.items[t["short"]]
        top, gap_town = self.towns[self.top_town], self.towns[self.max_gap_town]
        lsc, ssc = f1(self.q_of(tid, t["long"])), f1(self.q_of(tid, t["short"]))
        if view == "map":
            return (f"{t['name']}综合 {f1(t['comp'])} 分（第 {t['rank']}）：12 项达标 {t['passCount']} 项；长板：{L['name']} {lsc}；"
                    f"短板：{S['name']} {ssc}；落差 {f1(t['gap'])} 分。九镇达标 {self.total_pass}/108（{f1(self.pass_rate)}%），"
                    f"{top['name']}以 {f1(top['comp'])} 分居首。")
        if view == "radar":
            return (f"{t['name']}综合 {f1(t['comp'])} 分（第 {t['rank']}）：{self.dim_name[t['strongDim']]}维度最强（{f1(t['dims'][t['strongDim']])}），"
                    f"{self.dim_name[t['weakDim']]}维度最弱（{f1(t['dims'][t['weakDim']])}）；十二维最高：{L['name']} {lsc}；最低：{S['name']} {ssc}。")
        if view == "fall":
            hi, lo = self.items[t["hiContrib"]], self.items[t["loContrib"]]
            zero = f"，零贡献 {t['zeroContrib']} 项" if t["zeroContrib"] else ""
            return (f"{t['name']}的十二项加权贡献累加为 {f1(t['comp'])} 分：{hi['name']}贡献最高（{f2c(self.c_of(tid, t['hiContrib']))} 分），"
                    f"{lo['name']}最低（{f2c(self.c_of(tid, t['loContrib']))} 分）{zero}；逐项累计即得综合分。")
        if view == "chord":
            return (f"{t['name']}长板：{L['name']} {lsc} → 短板：{S['name']} {ssc}；落差 {f1(t['gap'])} 分（九镇第 {t['gapRank']} 大）。"
                    f"九镇最大落差为{gap_town['name']}的 {f1(gap_town['gap'])} 分。")
        fails = "、".join(self.items[i]["short"] for i in t["fails"])
        return (f"{t['name']}达标 {t['passCount']}/12：" + ("全部达标" if not t["fails"] else "未达标 " + fails) +
                f"；长板：{L['name']} {lsc}；短板：{S['name']} {ssc}。")

    def town_rows(self, tid):
        t = self.towns[tid]
        rows = [
            ("comp", "综合分", f"{f1(t['comp'])} 分"),
            ("rank", "综合排名", f"第 {t['rank']} / 9"),
            ("pass", "达标项", f"{t['passCount']} / 12"),
            ("long", "长板", f"{self.items[t['long']]['name']} {f1(self.q_of(tid, t['long']))}"),
            ("short", "短板", f"{self.items[t['short']]['name']} {f1(self.q_of(tid, t['short']))}"),
            ("gap", "落差", f"{f1(t['gap'])} 分"),
        ]
        for d in self.dim_order:
            rows.append((f"dim-{d}", self.dim_name[d], f1(t["dims"][d])))
        return rows

    def item_rows(self, tid, iid, selected):
        ind = self.items[iid]
        rows = [
            ("raw", "当前镇读数", raw_text(ind, self.raw[(tid, iid)])),
            ("score", "相对得分", f1(self.q_of(tid, iid))),
            ("contrib", "加权贡献", f2c(self.c_of(tid, iid)) + " 分"),
            ("pass", "达标判定", "达标" if self.passed(tid, iid) else "未达标"),
            ("target", "达标线", target_text(ind)),
            ("mean", "九镇均值", mean_text(ind)),
            ("best", "最优镇", self.towns[ind["bestTown"]]["name"] + " " + raw_text(ind, self.raw[(ind["bestTown"], iid)])),
            ("worst", "最弱镇", self.towns[ind["worstTown"]]["name"] + " " + raw_text(ind, self.raw[(ind["worstTown"], iid)])),
            ("passTowns", "达标镇数", f"{ind['passCount']} / 9"),
            ("weight", "权重", f"{ind['weight']}%"),
        ]
        return rows

    def item_chip(self, tid, iid, selected):
        if selected:
            return f"已选指标 · {self.dim_name[self.ind[iid]['dim']]}"
        return f"{self.towns[tid]['name']}短板 · {self.dim_name[self.ind[self.towns[tid]['short']]['dim']]}"

    def tooltip(self, tid, iid):
        ind = self.items[iid]
        return {
            "title": f"{self.towns[tid]['name']} · {ind['name']}",
            "l1": f"{raw_text(ind, self.raw[(tid, iid)])} · 相对得分 {f1(self.q_of(tid, iid))} · 加权贡献 {f2c(self.c_of(tid, iid))} 分",
            "l2": ("达标" if self.passed(tid, iid) else "未达标") + f"（达标线 {target_text(ind)}）· 九镇均值 {mean_text(ind)} · 权重 {ind['weight']}%",
        }

    def chart_title(self, view, tid):
        return f"{self.view[view]['name']} · {self.towns[tid]['name']}"

    def eyebrow(self, view):
        return f"视图 {self.views.index(view) + 1} / 5"

    def subtitle(self, view):
        return self.view[view]["subtitle"]

    def focus_note(self, tid):
        t = self.towns[tid]
        return f"{t['name']} · {f1(t['comp'])} 分（第 {t['rank']}）"

    def live(self, view, tid, iid):
        t = self.towns[tid]
        return (f"当前：{self.view[view]['name']} · {t['name']}（综合 {f1(t['comp'])} 分，第 {t['rank']}）" +
                (f" · 已选指标：{self.items[iid]['name']}" if iid else ""))

    # ------------------------------------------------------------ 表格 / CSV
    TABLE_HEAD = ["镇", "指标", "维度", "原始值", "单位", "达标线", "方向", "权重(%)", "相对得分", "加权贡献", "达标", "九镇均值"]

    def table_rows(self):
        out = []
        for tid in self.town_ids:
            for iid in self.item_ids:
                ind = self.items[iid]
                out.append({
                    "key": f"{tid}-{iid}",
                    "cells": [
                        self.towns[tid]["name"], ind["name"], self.dim_name[ind["dim"]],
                        raw_str(self.raw[(tid, iid)], ind["decimals"]), ind["unit"],
                        ("≥ " if ind["dir"] > 0 else "≤ ") + raw_str(ind["targetCents"], ind["decimals"]),
                        "正向" if ind["dir"] > 0 else "负向", str(ind["weight"]),
                        f1(self.q_of(tid, iid)), f2c(self.c_of(tid, iid)),
                        "达标" if self.passed(tid, iid) else "未达标", mean_value(ind),
                    ],
                })
        return out

    @staticmethod
    def _csv_field(s):
        return '"' + str(s).replace('"', '""') + '"'

    def csv_text(self):
        lines = [",".join(self._csv_field(c) for c in self.TABLE_HEAD)]
        for r in self.table_rows():
            lines.append(",".join(self._csv_field(c) for c in r["cells"]))
        return "\ufeff" + "\r\n".join(lines) + "\r\n"

    # ------------------------------------------------------------ 五视图几何
    def _style(self, view, tid, iid, state_town, state_item):
        sel = tid == state_town
        match = state_item is not None and iid == state_item
        base = {
            "map": (1.0 if sel else 0.78, 1.2),
            "radar": (1.0 if sel else 0.68, 1.0),
            "fall": (1.0 if sel else 0.62, 0.8),
            "chord": (1.0 if sel else 0.62, 1.0),
            "sheet": (1.0 if sel else 0.64, 1.0),
        }[view]
        opacity, stroke, sw = base[0], "#FFFFFF", base[1]
        if state_item is not None:
            if match:
                opacity, stroke, sw = 1.0, PALETTE["accent"], 2.2
            else:
                opacity = min(opacity, 0.30)
                stroke, sw = "#FFFFFF", 0.8
        elif sel:
            sw = 1.6 if view == "map" else (1.2 if view == "fall" else 1.5)
        return {"opacity": opacity, "stroke": stroke, "stroke_width": sw}

    def _fill(self, view, tid, iid):
        if view in ("map", "sheet"):
            return PALETTE["pass"] if self.passed(tid, iid) else PALETTE["fail"]
        if view in ("radar", "chord"):
            return PALETTE["towns"][tid]
        return PALETTE["dims"][self.ind[iid]["dim"]]

    def geometry(self, view, state_town, state_item, W, H):
        """返回与该状态、该画布尺寸对应的全部标记/连线/色带/焦点环/静态层不透明度目标。"""
        compact = W < 700
        markers = {}

        def put(tid, iid, x, y, w, h, r):
            st = self._style(view, tid, iid, state_town, state_item)
            markers[f"{tid}-{iid}"] = {
                "x": x, "y": y, "w": w, "h": h, "r": r, "cx": x + w / 2, "cy": y + h / 2,
                "opacity": st["opacity"], "stroke": st["stroke"], "stroke_width": st["stroke_width"],
                "fill": self._fill(view, tid, iid), "selected": tid == state_town,
                "item_selected": state_item is not None and iid == state_item,
            }

        band = {"x": 0.0, "y": 0.0, "w": 0.0, "h": 0.0, "rx": 0.0, "opacity": 0.0}
        ring = {"cx": 0.0, "cy": 0.0, "r": 0.0, "opacity": 0.0}
        loops = {tid: {"stroke_width": 0.0, "opacity": 0.0, "fill_opacity": 0.0} for tid in self.town_ids}
        chords = {tid: {"stroke_width": 0.0, "opacity": 0.0} for tid in self.town_ids}
        statics = {v: (1.0 if v == view else 0.0) for v in self.views}
        note_opacity = 1.0 if view in ("radar", "chord") else 0.0
        note_x, note_y = (10 if compact else 14), H - (8 if compact else 10)

        if view == "map":
            big = H > 500
            padL = 26 if compact else (100 if W > 1100 else 44)
            padR = 22 if compact else (100 if W > 1100 else 40)
            padT = 20 if compact else 26
            padB = 20 if compact else 24
            ringR = 22 if compact else (48 if big else max(34, round(H * 0.086)))
            plotW, plotH = W - padL - padR, H - padT - padB
            labelH = 30 if compact else 38
            spanH = plotH - labelH - 8
            dmin, dmax = (1.8, 4.4) if compact else ((3.4, 10.5) if big else (2.4, 7.0))
            pos = {t["id"]: (padL + t["u"] * plotW, padT + 8 + t["v"] * spanH) for t in self.town_list}
            for tid in self.town_ids:
                tx, ty = pos[tid]
                for k, iid in enumerate(self.item_ids):
                    a = -math.pi / 2 + k * math.pi / 6
                    r = dmin + (self.q_of(tid, iid) / 1000.0) * (dmax - dmin)
                    cx, cy = tx + ringR * math.cos(a), ty + ringR * math.sin(a)
                    put(tid, iid, cx - r, cy - r, 2 * r, 2 * r, r)
            sx, sy = pos[state_town]
            ring = {"cx": sx, "cy": sy, "r": ringR + (6 if compact else (10 if big else 8)), "opacity": 1.0}
        elif view == "radar":
            cx, cy = W / 2, H / 2 + (0 if compact else 2)
            R = min(W * 0.27, 96) if compact else min(H * 0.33, 160)
            for tid in self.town_ids:
                for k, iid in enumerate(self.item_ids):
                    a = -math.pi / 2 + k * math.pi / 6
                    rr = R * self.q_of(tid, iid) / 1000.0
                    x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
                    r = (3.6 if tid == state_town else 2.5) if compact else (4.8 if tid == state_town else 3.2)
                    put(tid, iid, x - r, y - r, 2 * r, 2 * r, r)
            for tid in self.town_ids:
                sel = tid == state_town
                loops[tid] = {
                    "stroke_width": (2.0 if compact else 2.6) if sel else (0.9 if compact else 1.15),
                    "opacity": 1.0 if sel else (0.16 if state_item else 0.38),
                    "fill_opacity": 0.15 if sel else 0.05,
                }
        elif view == "fall":
            padL, padR = (78, 14) if compact else (96, 20)
            padT, padB = (40, 26) if compact else (48, 34)
            plotW, plotH = W - padL - padR, H - padT - padB
            rowH = plotH / 9
            blockH = 11 if compact else 15
            for ri, tid in enumerate(self.order):
                rowcy = padT + (ri + 0.5) * rowH
                cum = 0
                for iid in self.item_ids:
                    c = self.c_of(tid, iid)
                    w = (c / 100.0) * (plotW / 100.0)
                    x = padL + (cum / 100.0) * (plotW / 100.0)
                    put(tid, iid, x, rowcy - blockH / 2, w, blockH, 2.5)
                    cum += c
                if tid == state_town:
                    band = {"x": padL - 6, "y": rowcy - rowH / 2 + 1, "w": plotW + 12, "h": rowH - 2, "rx": 9.0, "opacity": 1.0}
        elif view == "chord":
            Rarc = min(W * 0.26, 92) if compact else min(H * 0.36, W * 0.17, 200)
            Rm = Rarc + (8 if compact else 10)
            cx, cy = W / 2, H / 2 + (0 if compact else 2)
            for tid in self.town_ids:
                j = self.town_ids.index(tid)
                for k, iid in enumerate(self.item_ids):
                    deg = -90 + k * 30 + 2.5 + j * 3.125
                    a = math.radians(deg)
                    x, y = cx + Rm * math.cos(a), cy + Rm * math.sin(a)
                    r = (3.2 if tid == state_town else 1.9) if compact else (4.0 if tid == state_town else 2.6)
                    put(tid, iid, x - r, y - r, 2 * r, 2 * r, r)
            for tid in self.town_ids:
                sel = tid == state_town
                gap = self.towns[tid]["gap"] / 1000.0
                chords[tid] = {
                    "stroke_width": (1.2 if compact else 1.6) + gap * (2.2 if compact else 3.0),
                    "opacity": 0.92 if sel else (0.08 if state_item else 0.16),
                }
        else:  # sheet
            padL, padR = (58, 32) if compact else (94, 46)
            padT, padB = (50, 16) if compact else (56, 22)
            plotW, plotH = W - padL - padR, H - padT - padB
            colW, rowH = plotW / 12, plotH / 9
            dmin, dmax = (1.7, 5.8) if compact else (2.2, 8.2)
            for ri, tid in enumerate(self.order):
                rowcy = padT + (ri + 0.5) * rowH
                for k, iid in enumerate(self.item_ids):
                    cx = padL + (k + 0.5) * colW
                    r = dmin + (self.q_of(tid, iid) / 1000.0) * (dmax - dmin) + ((0.4 if compact else 0.7) if tid == state_town else 0.0)
                    put(tid, iid, cx - r, rowcy - r, 2 * r, 2 * r, r)
                if tid == state_town:
                    band = {"x": padL - 6, "y": rowcy - rowH / 2 + 1, "w": plotW + 12, "h": rowH - 2, "rx": 8.0, "opacity": 1.0}
        return {
            "W": W, "H": H, "compact": compact, "markers": markers, "band": band, "ring": ring,
            "loops": loops, "chords": chords, "statics": statics,
            "note": {"opacity": note_opacity, "x": note_x, "y": note_y, "text": self.focus_note(state_town)},
        }

    # ------------------------------------------------------------ 摘要（供 dump_oracle / 控制台）
    def summary(self):
        out = []
        out.append("九镇体检 · 独立复算 oracle（只读 input/data/，整数定点）")
        out.append("")
        out.append("== 综合分与排名（降序；并列同名次、后续跳号） ==")
        for tid in self.order:
            t = self.towns[tid]
            out.append(f"{tid} {t['name']} 综合 {f1(t['comp'])} 分 第 {t['rank']} 名 | 达标 {t['passCount']}/12 | "
                       f"长板 {self.items[t['long']]['name']} {f1(self.q_of(tid, t['long']))} | 短板 {self.items[t['short']]['name']} {f1(self.q_of(tid, t['short']))} | "
                       f"落差 {f1(t['gap'])}（第 {t['gapRank']}） | 四维 居住 {f1(t['dims']['H'])} 出行 {f1(t['dims']['M'])} 服务 {f1(t['dims']['S'])} 环境 {f1(t['dims']['E'])}")
        out.append("")
        out.append("== 指标统计 ==")
        for iid in self.item_ids:
            it = self.items[iid]
            out.append(f"{iid} {it['name']}（{self.dim_name[it['dim']]}，{it['unit']}，{'正向' if it['dir'] > 0 else '负向'}，权重 {it['weight']}%）"
                       f" 均分 {f1(it['meanScore'])} | 九镇均值 {mean_text(it)} | 达标 {it['passCount']}/9 | 最优 {self.towns[it['bestTown']]['name']} {raw_text(it, self.raw[(it['bestTown'], iid)])} | 最弱 {self.towns[it['worstTown']]['name']} {raw_text(it, self.raw[(it['worstTown'], iid)])}")
        out.append("")
        kp = self.kpis()
        out.append("== 六项 KPI ==")
        for k in ["top", "low", "mean", "pass", "weak", "gap"]:
            out.append(f"kpi-{k}: {kp[k][0]} ｜ {kp[k][1]}")
        out.append("")
        out.append("== 边界样例 ==")
        t88, t55 = self.towns["s8"], self.towns["s9"]
        out.append(f"并列第 5：柳坪镇 {f1(t88['comp'])} = 桃溪镇 {f1(t55['comp'])}（下一名竹汀镇第 {self.towns['s4']['rank']}）")
        out.append(f"原始并列：i4 通勤时长 松渡镇 {raw_str(self.raw[('s1', 'i4')], 1)} 分钟 = 杏坂镇 {raw_str(self.raw[('s7', 'i4')], 1)} 分钟 → 相对得分同为 {f1(self.q_of('s1', 'i4'))}")
        for tid, iid in [("s9", "i10"), ("s7", "i4"), ("s6", "i1"), ("s1", "i6"), ("s1", "i9"), ("s8", "i7"), ("s9", "i12")]:
            out.append(f"阈值边界：{self.towns[tid]['name']} {self.items[iid]['name']} 读数 {raw_text(self.items[iid], self.raw[(tid, iid)])}，达标线 {target_text(self.items[iid])} → {'达标' if self.passed(tid, iid) else '未达标'}")
        out.append(f"长板并列：茶岭镇 {'/'.join(self.items[t]['name'] for t in ['i6', 'i10', 'i11', 'i12'])} 均 100.0 → 取指标序小者 {self.items[self.towns['s6']['long']]['name']}；"
                   f"桃溪镇短板 {self.items['i1']['name']}（i1/i2/i3/i11 并列 0.0）→ 取 i1")
        out.append(f"零贡献块：桃溪镇 {t55['zeroContrib']} 项、芦湾镇 {self.towns['s5']['zeroContrib']} 项、杏坂镇 {self.towns['s7']['zeroContrib']} 项 → 瀑布视图可见块 96/108")
        out.append(f"达标总数 {self.total_pass}/108（{f1(self.pass_rate)}%）；综合分均值 {f1(self.mean_comp)}；最短板指标 {self.items[self.weak_item]['name']}（均分 {f1(self.items[self.weak_item]['meanScore'])}）；"
                   f"最弱维度 {self.dim_name[self.weak_dim]}（均分 {f1(self.dim_avg[self.weak_dim])}）；最大落差 {self.towns[self.max_gap_town]['name']} {f1(self.towns[self.max_gap_town]['gap'])}")
        out.append("")
        out.append("== 45 条本镇看点 ==")
        for v in self.views:
            for tid in self.town_ids:
                out.append(f"[{v} · {tid}] {self.insight(v, tid)}")
        return "\n".join(out) + "\n"


if __name__ == "__main__":
    o = Oracle()
    print(o.summary())
