# -*- coding: utf-8 -*-
"""重建 evidence/ 实拍证据：五视图桌面截图、选中态、手机整页、导出 SVG/CSV、独立渲染图与指纹。

用法（包根）：python tests/capture_evidence.py
依赖：Playwright + Chromium（headless；offline=True；file:// 打开 reference/index.html）。
不会改写 evidence/tests.txt（由 pytest 实跑产生）与 MANIFEST（由 tests/manifest.py 生成）。
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EVID = ROOT / "evidence"
EVID.mkdir(parents=True, exist_ok=True)
APP = (ROOT / "reference" / "index.html").as_uri()
TMP = ROOT / "tmp" / "capture"
TMP.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT))
import identify  # noqa: E402

DESKTOP = {"viewport": {"width": 1440, "height": 960}, "offline": True, "accept_downloads": True}
MOBILE = {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True, "device_scale_factor": 2, "offline": True, "accept_downloads": True}


def wait_ready(page, hash_=""):
    page.goto(APP + hash_)
    page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=12000)
    page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=9000)
    page.wait_for_timeout(160)


def set_state(page, view=None, town=None, item=None, clear_item=False):
    if view:
        page.locator(f'[data-testid="view-tab"][data-view="{view}"]').click()
        page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=6000)
    if town:
        page.locator(f'[data-testid="town-btn"][data-town="{town}"]').click()
        page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=6000)
    if clear_item:
        btn = page.locator('[data-testid="clear-item"]')
        if btn.is_visible():
            btn.click()
            page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=6000)
    if item:
        page.locator(f'[data-testid="legend-item"][data-item="{item}"]').click()
        page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=6000)
    page.wait_for_timeout(140)


def save_dl(page, click_testid, dest: Path):
    with page.expect_download() as dl:
        page.locator(f'[data-testid="{click_testid}"]').click()
    d = dl.value
    d.save_as(str(dest))
    return d.suggested_filename


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True)
        # ---------- 桌面五视图（默认态：舆图 · 松渡镇） ----------
        ctx = b.new_context(**DESKTOP)
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append(str(e)))
        wait_ready(page)
        for view in ["map", "radar", "fall", "chord", "sheet"]:
            if view != "map":
                set_state(page, view=view)
            page.screenshot(path=str(EVID / f"desktop-{view}.png"))
        # 选中态：舆图 · 茶岭镇 + 已选指标 文体设施密度
        set_state(page, view="map", town="s6", item="i9")
        page.screenshot(path=str(EVID / "desktop-selected.png"))
        # 并列第 5 · 桃溪镇（最大落差 100.0）
        set_state(page, town="s9", clear_item=True)
        page.screenshot(path=str(EVID / "desktop-s9.png"))
        # ---------- 导出：五视图（杏坂镇 s7）+ CSV ----------
        set_state(page, town="s7", clear_item=True)
        for view in ["map", "radar", "fall", "chord", "sheet"]:
            set_state(page, view=view)
            fn = save_dl(page, "export-svg", EVID / f"export-{view}-s7.svg")
            assert fn == f"qingwu-checkup-2026-{view}-s7.svg", fn
        # 选中态导出（弦图 · 杏坂镇 + 已选 公交站点覆盖）
        set_state(page, view="chord", item="i5")
        fn = save_dl(page, "export-svg", EVID / "export-chord-s7-i5.svg")
        assert fn == "qingwu-checkup-2026-chord-s7.svg", fn
        # CSV 样例（与状态无关）
        fn = save_dl(page, "export-csv", EVID / "export-sample.csv")
        assert fn == "qingwu-checkup-2026-readings.csv", fn
        # 导出 SVG 独立渲染（1200×840）
        rctx = b.new_context(viewport={"width": 1200, "height": 840}, offline=True)
        rp = rctx.new_page()
        rerrs = []
        rp.on("console", lambda m: rerrs.append(m.text) if m.type == "error" else None)
        rp.on("pageerror", lambda e: rerrs.append(str(e)))
        rp.goto((EVID / "export-map-s7.svg").resolve().as_uri())
        rp.wait_for_timeout(300)
        rp.screenshot(path=str(EVID / "export-svg-render.png"))
        assert not rerrs, rerrs
        print("[ok] export-svg-render.png（独立打开 export-map-s7.svg 的 1200×840 渲染）")
        rctx.close()
        ctx.close()
        assert not errs, errs

        # ---------- 手机整页（390×844，DPR2） ----------
        mctx = b.new_context(**MOBILE)
        mp = mctx.new_page()
        merrs = []
        mp.on("console", lambda m: merrs.append(m.text) if m.type == "error" else None)
        mp.on("pageerror", lambda e: merrs.append(str(e)))
        wait_ready(mp)
        mp.screenshot(path=str(EVID / "mobile-map-full.png"), full_page=True)
        set_state(mp, view="sheet")
        mp.screenshot(path=str(EVID / "mobile-sheet-full.png"), full_page=True)
        set_state(mp, view="chord")
        mp.screenshot(path=str(EVID / "mobile-chord-full.png"), full_page=True)
        assert not merrs, merrs
        mctx.close()
        b.close()

    # ---------- 指纹 ----------
    ident = identify.identify(ROOT)
    text = (
        "九镇体检 · 题目指纹（identify.py；三列 SHA-256）\n"
        "brief = SHA-256(brief.md)\n"
        "data  = SHA-256(input/data/meta.json + towns.json + indicators.json + readings.csv 按序拼接)\n"
        "key   = SHA-256(brief + data)\n\n"
        + json.dumps(ident, indent=2, ensure_ascii=False)
        + "\n\n复跑：python identify.py ｜ 跨包逐文件比对：python tests/cross_check.py --out evidence/cross-check.txt ../clawhunt-*\n"
    )
    (EVID / "identify.txt").write_bytes(text.encode("utf-8"))
    print(f"[ok] identify.txt（brief {ident['brief'][:12]}… / data {ident['data'][:12]}… / key {ident['key'][:12]}…）")
    print("[ok] 证据截图与导出样例已写入 evidence/")


if __name__ == "__main__":
    main()
