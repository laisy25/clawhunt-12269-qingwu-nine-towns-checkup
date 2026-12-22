# -*- coding: utf-8 -*-
"""九镇体检 · Playwright 夹具与页面读取助手。

约定：
  - 页面通过 file:// 打开 reference/index.html，上下文 offline=True，禁止网络。
  - 每个测试结束断言未出现 console.error / pageerror。
  - 过渡中帧 / 打断 / 播放 / 减少动态用 Playwright Clock（install → pause_at → run_for）推进虚拟时钟；
    页面以 body[data-anim-t] 暴露缓动进度（easeOutCubic 输出，0→1），body[data-animating] 表示是否过渡中。
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
TESTS = Path(__file__).resolve().parent
if str(TESTS) not in sys.path:
    sys.path.insert(0, str(TESTS))
APP_URL = (ROOT / "reference" / "index.html").as_uri()


class App:
    def __init__(self, page, errors, clock=False):
        self.page = page
        self.errors = errors
        self.clock = clock

    # ---------- 导航 / 时钟 ----------
    def goto(self, hash_=""):
        self.page.goto(APP_URL + hash_)
        self.page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=15000)
        if self.clock:
            self.page.wait_for_timeout(80)
        else:
            self.wait_idle()
            self.page.wait_for_timeout(60)
        return self

    def run(self, ms):
        assert self.clock, "run() 只用于 clock 夹具"
        self.page.clock.run_for(ms)
        return self

    def wait_idle(self, timeout=9000):
        self.page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=timeout)
        return self

    def click_view(self, view, wait=True):
        self.page.locator(f'[data-testid="view-tab"][data-view="{view}"]').click()
        if wait and not self.clock:
            self.wait_idle()
        return self

    def click_town(self, town, wait=True):
        self.page.locator(f'[data-testid="town-btn"][data-town="{town}"]').click()
        if wait and not self.clock:
            self.wait_idle()
        return self

    def click_legend(self, item, wait=True):
        self.page.locator(f'[data-testid="legend-item"][data-item="{item}"]').click()
        if wait and not self.clock:
            self.wait_idle()
        return self

    def click_mark(self, key, wait=True, force=True):
        self.page.locator(f'[data-testid="mark"][data-key="{key}"]').click(force=force)
        if wait and not self.clock:
            self.wait_idle()
        return self

    def click_play(self):
        self.page.locator('[data-testid="play-toggle"]').click()
        return self

    def set_speed(self, value):
        self.page.locator('[data-testid="speed-select"]').select_option(str(value))
        return self

    # ---------- 状态读取 ----------
    def state(self):
        return self.page.evaluate(
            """() => {
              const b = document.body, q = (s) => document.querySelector(s);
              return {
                ready: b.dataset.ready, view: b.dataset.view, town: b.dataset.town, item: b.dataset.item || '',
                animating: b.dataset.animating, animT: Number(b.dataset.animT || '1'), playing: b.dataset.playing,
                hash: location.hash, hist: history.length,
                title: q('[data-testid="chart-title"]').textContent,
                eyebrow: q('[data-testid="view-eyebrow"]').textContent,
                subtitle: q('[data-testid="view-subtitle"]').textContent,
                hint: q('[data-testid="view-hint"]').textContent,
                insight: q('[data-testid="insight"]').textContent,
                live: q('[data-testid="live-status"]').textContent,
                chartDesc: q('#chart-desc').textContent,
                townChip: q('[data-testid="town-chip"]').textContent,
                itemChip: q('[data-testid="item-chip"]').textContent,
                scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth,
                scrollH: document.documentElement.scrollHeight,
                svgW: Number(q('#chart').getAttribute('width')), svgH: Number(q('#chart').getAttribute('height')),
                viewBox: q('#chart').getAttribute('viewBox'),
                wrapW: Math.round(q('[data-testid="chart-wrap"]').clientWidth),
                activeTestid: (document.activeElement && document.activeElement.dataset && document.activeElement.dataset.testid) || '',
                activeTag: (document.activeElement && document.activeElement.tagName) || '',
                kpiCount: document.querySelectorAll('.kpi').length,
              };
            }"""
        )

    def marks(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('#chart [data-testid="mark"]')].map(m => ({
              key: m.dataset.key, town: m.dataset.town, item: m.dataset.item,
              x: Number(m.dataset.x), y: Number(m.dataset.y), w: Number(m.dataset.w), h: Number(m.dataset.h),
              r: Number(m.dataset.r), cx: Number(m.dataset.cx), cy: Number(m.dataset.cy),
              opacity: Number(m.dataset.opacity), visible: m.dataset.visible === 'true',
              selected: m.dataset.selected === 'true', itemSelected: m.dataset.itemSelected === 'true',
              fill: (m.getAttribute('fill') || '').toUpperCase(), stroke: (m.getAttribute('stroke') || '').toUpperCase(),
              strokeWidth: Number(m.getAttribute('stroke-width')), d: m.getAttribute('d') || '',
              attrOpacity: Number(m.getAttribute('opacity')),
            }))"""
        )

    def mark_map(self):
        return {m["key"]: m for m in self.marks()}

    def mark(self, key):
        m = self.mark_map().get(key)
        assert m is not None, f"找不到标记 {key}"
        return m

    def links(self):
        return self.page.evaluate(
            """() => ({
              loops: [...document.querySelectorAll('#chart [data-testid="loop"]')].map(p => ({
                town: p.dataset.town, opacity: Number(p.dataset.opacity), visible: p.dataset.visible === 'true',
                stroke: (p.getAttribute('stroke') || '').toUpperCase(), fill: (p.getAttribute('fill') || '').toUpperCase(),
                strokeWidth: Number(p.getAttribute('stroke-width')), fillOpacity: Number(p.getAttribute('fill-opacity')),
                d: p.getAttribute('d') || '',
              })),
              chords: [...document.querySelectorAll('#chart [data-testid="chord"]')].map(p => ({
                town: p.dataset.town, opacity: Number(p.dataset.opacity), visible: p.dataset.visible === 'true',
                stroke: (p.getAttribute('stroke') || '').toUpperCase(), strokeWidth: Number(p.getAttribute('stroke-width')),
                d: p.getAttribute('d') || '',
              })),
            })"""
        )

    def band(self):
        return self.page.evaluate(
            """() => { const b = document.querySelector('#chart [data-testid="row-band"]'); return {
              x: Number(b.getAttribute('x')), y: Number(b.getAttribute('y')), w: Number(b.getAttribute('width')),
              h: Number(b.getAttribute('height')), rx: Number(b.getAttribute('rx')),
              opacity: Number(b.getAttribute('opacity')), visible: b.dataset.visible === 'true' }; }"""
        )

    def ring(self):
        return self.page.evaluate(
            """() => { const c = document.querySelector('#chart [data-testid="focus-ring"]'); return {
              cx: Number(c.getAttribute('cx')), cy: Number(c.getAttribute('cy')), r: Number(c.getAttribute('r')),
              opacity: Number(c.getAttribute('opacity')), visible: c.dataset.visible === 'true',
              stroke: (c.getAttribute('stroke') || '').toUpperCase(), dash: c.getAttribute('stroke-dasharray') }; }"""
        )

    def note(self):
        return self.page.evaluate(
            """() => { const t = document.querySelector('#chart [data-testid="focus-note"]'); return {
              text: t.textContent, x: Number(t.getAttribute('x')), y: Number(t.getAttribute('y')),
              opacity: Number(t.getAttribute('opacity')), visible: Number(t.getAttribute('opacity')) > 0.01 }; }"""
        )

    def statics(self):
        return self.page.evaluate(
            """() => Object.fromEntries([...document.querySelectorAll('#static-layers > g')].map(g => [g.dataset.testid.replace('static-', ''), Number(g.getAttribute('opacity'))]))"""
        )

    def static_attrs(self, view):
        return self.page.evaluate(
            """(v) => { const g = document.querySelector(`[data-testid="static-${v}"]`); if (!g) return {};
              return {
                texts: [...g.querySelectorAll('text')].map(t => t.textContent),
                mapLabels: [...g.querySelectorAll('[data-testid="map-label"]')].map(t => ({town: t.dataset.town, text: t.textContent, fill: (t.getAttribute('fill') || '').toUpperCase(), x: Number(t.getAttribute('x')), y: Number(t.getAttribute('y'))})),
                mapScores: [...g.querySelectorAll('[data-testid="map-score"]')].map(t => ({town: t.dataset.town, text: t.textContent})),
                rows: [...g.querySelectorAll('[data-testid="row-label"]')].map(t => ({town: t.dataset.town, text: t.textContent, fill: (t.getAttribute('fill') || '').toUpperCase()})),
                rowScores: [...g.querySelectorAll('[data-testid="row-score"]')].map(t => ({town: t.dataset.town, text: t.textContent})),
                totals: [...g.querySelectorAll('[data-testid="fall-total"]')].map(t => ({town: t.dataset.town, x: Number(t.getAttribute('x1'))})),
                ticks: [...g.querySelectorAll('[data-testid="fall-tick"]')].map(t => t.textContent),
                radarRings: [...g.querySelectorAll('[data-testid="radar-ring"]')].map(t => Number(t.dataset.level)),
                radarLabels: [...g.querySelectorAll('[data-testid="radar-axis-label"]')].map(t => ({item: t.dataset.item, text: t.textContent})),
                chordArcs: [...g.querySelectorAll('[data-testid="chord-arc"]')].map(t => ({item: t.dataset.item, stroke: (t.getAttribute('stroke') || '').toUpperCase()})),
                chordLabels: [...g.querySelectorAll('[data-testid="chord-label"]')].map(t => ({item: t.dataset.item, text: t.textContent})),
                dims: [...g.querySelectorAll('[data-testid="sheet-dim"]')].map(t => ({dim: t.dataset.dim, text: t.textContent, fill: (t.getAttribute('fill') || '').toUpperCase()})),
                cols: [...g.querySelectorAll('[data-testid="sheet-col"]')].map(t => ({item: t.dataset.item, text: t.textContent})),
                counts: [...g.querySelectorAll('[data-testid="sheet-count"]')].map(t => ({town: t.dataset.town, text: t.textContent, fill: (t.getAttribute('fill') || '').toUpperCase()})),
                shapes: {circles: g.querySelectorAll('circle').length, rects: g.querySelectorAll('rect').length, lines: g.querySelectorAll('line').length, paths: g.querySelectorAll('path').length, polygons: g.querySelectorAll('polygon').length},
              }; }""",
            view,
        )

    # ---------- 文案区 ----------
    def kpis(self):
        return self.page.evaluate(
            """() => Object.fromEntries([...document.querySelectorAll('[data-testid^="kpi-"]')].map(e => [e.dataset.testid, e.textContent]))"""
        )

    def town_detail(self):
        return self.page.evaluate(
            """() => { const d = document.querySelector('[data-testid="town-detail"]');
              return { name: d.querySelector('[data-testid="town-name"]').textContent,
                chip: d.querySelector('[data-testid="town-chip"]').textContent,
                tag: d.querySelector('[data-testid="town-tag"]').textContent,
                blurb: d.querySelector('[data-testid="town-blurb"]').textContent,
                rows: Object.fromEntries([...d.querySelectorAll('[data-key]')].map(r => [r.dataset.key, [r.querySelector('.row-label').textContent, r.querySelector('.row-value').textContent]])),
              }; }"""
        )

    def item_detail(self):
        return self.page.evaluate(
            """() => { const d = document.querySelector('[data-testid="item-detail"]');
              return { name: d.querySelector('[data-testid="item-name"]').textContent,
                chip: d.querySelector('[data-testid="item-chip"]').textContent,
                def: d.querySelector('[data-testid="item-def"]').textContent,
                clearHidden: d.querySelector('[data-testid="clear-item"]').hidden,
                rows: Object.fromEntries([...d.querySelectorAll('[data-key]')].map(r => [r.dataset.key, [r.querySelector('.row-label').textContent, r.querySelector('.row-value').textContent]])),
              }; }"""
        )

    def tabs(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="view-tab"]')].map(e => ({
              view: e.dataset.view, selected: e.getAttribute('aria-selected') === 'true',
              tabindex: e.getAttribute('tabindex'), role: e.getAttribute('role'),
              active: e.classList.contains('is-active'), text: e.innerText.replace(/\\s+/g, ' ').trim(),
              h: Math.round(e.getBoundingClientRect().height), w: Math.round(e.getBoundingClientRect().width),
              x: Math.round(e.getBoundingClientRect().left), right: Math.round(e.getBoundingClientRect().right),
              top: Math.round(e.getBoundingClientRect().top) }))"""
        )

    def town_btns(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="town-btn"]')].map(e => ({
              town: e.dataset.town, checked: e.getAttribute('aria-checked') === 'true',
              tabindex: e.getAttribute('tabindex'), role: e.getAttribute('role'),
              active: e.classList.contains('is-active'), text: e.textContent.trim(),
              h: Math.round(e.getBoundingClientRect().height), w: Math.round(e.getBoundingClientRect().width),
              x: Math.round(e.getBoundingClientRect().left), top: Math.round(e.getBoundingClientRect().top) }))"""
        )

    def legend(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="legend-item"]')].map(e => {
              const name = e.querySelector('.lg-name').textContent, mean = e.querySelector('.lg-mean').textContent;
              return {
                item: e.dataset.item, pressed: e.getAttribute('aria-pressed') === 'true',
                active: e.classList.contains('is-active'), name, mean, text: name + ' ' + mean,
                h: Math.round(e.getBoundingClientRect().height), w: Math.round(e.getBoundingClientRect().width),
                x: Math.round(e.getBoundingClientRect().left), right: Math.round(e.getBoundingClientRect().right),
                top: Math.round(e.getBoundingClientRect().top) };
            })"""
        )

    def play_button(self):
        return self.page.evaluate(
            """() => { const b = document.querySelector('[data-testid="play-toggle"]'); return { text: b.textContent.trim(), pressed: b.getAttribute('aria-pressed') === 'true', h: Math.round(b.getBoundingClientRect().height) }; }"""
        )

    def speed(self):
        return self.page.evaluate("() => document.querySelector('[data-testid=\"speed-select\"]').value")

    def tooltip(self):
        return self.page.evaluate(
            """() => { const t = document.querySelector('[data-testid="tooltip"]'); return {
              hidden: t.hidden, text: t.innerText.replace(/\\s+/g, ' ').trim(),
              title: t.querySelector('.tt-title').textContent, l1: t.querySelector('.tt-l1').textContent, l2: t.querySelector('.tt-l2').textContent,
              left: parseFloat(t.style.left || 'NaN'), top: parseFloat(t.style.top || 'NaN'),
              w: Math.round(t.getBoundingClientRect().width), h: Math.round(t.getBoundingClientRect().height) }; }"""
        )

    def toast(self):
        return self.page.evaluate("() => { const t = document.querySelector('[data-testid=\"toast\"]'); return { hidden: t.hidden, text: t.textContent }; }")

    def link_status(self):
        return self.page.locator('[data-testid="link-status"]').inner_text()

    def table(self):
        return self.page.evaluate(
            """() => { const t = document.querySelector('[data-testid="data-table"]'); const w = document.querySelector('[data-testid="data-table-wrap"]'); const b = document.querySelector('[data-testid="table-toggle"]');
              return { rows: [...t.querySelectorAll('tbody tr')].map(tr => ({ key: tr.dataset.key, cells: [...tr.querySelectorAll('td')].map(td => td.textContent) })),
                headers: [...t.querySelectorAll('thead th')].map(th => th.textContent), scopes: [...t.querySelectorAll('thead th')].map(th => th.getAttribute('scope')),
                hasCaption: !!t.querySelector('caption'), caption: (t.querySelector('caption') || {}).textContent || '',
                hidden: w.hidden, expanded: b.getAttribute('aria-expanded') === 'true', toggleText: b.textContent.trim(),
                wrapScrollW: w.scrollWidth, wrapClientW: w.clientWidth,
                wrapX: Math.round(w.getBoundingClientRect().left), wrapRight: Math.round(w.getBoundingClientRect().right) }; }"""
        )

    def box(self, sel):
        return self.page.evaluate(
            """(s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return {x: Math.round(b.left), y: Math.round(b.top), w: Math.round(b.width), h: Math.round(b.height), right: Math.round(b.right), bottom: Math.round(b.bottom)}; }""",
            sel,
        )

    def focus_styles(self, sel):
        return self.page.evaluate(
            """(s) => { const e = document.querySelector(s); const c = getComputedStyle(e); return {outlineWidth: c.outlineWidth, outlineStyle: c.outlineStyle, outlineColor: c.outlineColor}; }""",
            sel,
        )


def _make_context(browser, **kwargs):
    opts = {"viewport": {"width": 1440, "height": 960}, "offline": True, "accept_downloads": True}
    opts.update(kwargs)
    return browser.new_context(**opts)


def _attach(page):
    errors = []
    page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    return errors


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        yield b
        b.close()


@pytest.fixture
def app(browser):
    ctx = _make_context(browser)
    page = ctx.new_page()
    errors = _attach(page)
    a = App(page, errors).goto()
    yield a
    assert not a.errors, f"页面出现错误：{a.errors}"
    ctx.close()


@pytest.fixture
def clock_app(browser):
    """虚拟时钟：过渡中帧、打断、播放与精确时长断言。"""
    ctx = _make_context(browser)
    page = ctx.new_page()
    errors = _attach(page)
    page.clock.install()
    a = App(page, errors, clock=True).goto()
    page.clock.pause_at(page.evaluate("new Date(Date.now() + 1000).toISOString()"))
    yield a
    assert not a.errors, f"页面出现错误：{a.errors}"
    ctx.close()


@pytest.fixture
def mobile_app(browser):
    ctx = _make_context(browser, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
    page = ctx.new_page()
    errors = _attach(page)
    a = App(page, errors).goto()
    yield a
    assert not a.errors, f"页面出现错误：{a.errors}"
    ctx.close()


@pytest.fixture
def reduced_app(browser):
    """减少动态 + 虚拟时钟：瞬时切换、固定 1200ms/镇的播放。"""
    ctx = _make_context(browser, reduced_motion="reduce")
    page = ctx.new_page()
    errors = _attach(page)
    page.clock.install()
    a = App(page, errors, clock=True).goto()
    page.clock.pause_at(page.evaluate("new Date(Date.now() + 1000).toISOString()"))
    yield a
    assert not a.errors, f"页面出现错误：{a.errors}"
    ctx.close()
