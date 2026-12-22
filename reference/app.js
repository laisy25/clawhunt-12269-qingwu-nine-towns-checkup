/* 九镇体检 · 交互层：状态 / 过渡 / 播放 / 键盘 / 深链 / 提示 / 导出 / 响应式。
 * 所有派生值来自 window.QingwuEngine；本文件只做 DOM 与 rAF 插值，不重复口径。
 * 约定：body[data-view][data-town][data-item][data-animating][data-anim-t][data-playing][data-ready]。
 */
(function () {
  'use strict';

  var E = window.QingwuEngine;
  var META = E.META;
  var VIEW_IDS = E.VIEW_IDS;
  var TOWN_IDS = E.TOWNS.map(function (t) { return t.id; });
  var ITEM_IDS = E.INDS.map(function (i) { return i.id; });
  var SVG_NS = 'http://www.w3.org/2000/svg';
  var reduced = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);

  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };

  var body = document.body;
  var state = { view: META.defaultView, town: META.defaultTown, item: null };
  var W = 0, H = 0, compact = false;
  var svg, wrapEl, staticLayers, mapLayerEls = {};
  var markerEls = [], loopEls = {}, chordEls = {}, bandEl, ringEl, noteTextEl, noteDotEl;
  var cur = null;
  var anim = { active: false, raf: 0, start: 0, dur: 0, from: null, to: null, lay: null };
  var play = { on: false, timer: 0, speed: 1 };
  var dom = {};
  var townEls = {}, tabEls = {}, legendEls = {};
  var toastTimer = 0;

  // -------------------------------------------------------------------------
  // 工具
  // -------------------------------------------------------------------------
  function nowMs() { return (window.performance && window.performance.now) ? window.performance.now() : Date.now(); }
  function f2(n) { return (Math.round(n * 1000) / 1000).toString(); }
  function clone(o) { return JSON.parse(JSON.stringify(o)); }
  function mix(a, b, t) {
    if (typeof a === 'number' && typeof b === 'number') return a + (b - a) * t;
    if (Array.isArray(a) && Array.isArray(b)) { var out = []; for (var i = 0; i < a.length; i += 1) out.push(mix(a[i], b[i], t)); return out; }
    if (a && typeof a === 'object' && b && typeof b === 'object') {
      var o = {};
      for (var k in a) if (Object.prototype.hasOwnProperty.call(a, k)) o[k] = mix(a[k], b[k], t);
      return o;
    }
    return b;
  }
  function easeOutCubic(t) { return 1 - Math.pow(1 - t, 3); }
  function el(tag, attrs, text) {
    var n = document.createElement(tag);
    if (attrs) for (var k in attrs) if (Object.prototype.hasOwnProperty.call(attrs, k)) n.setAttribute(k, attrs[k]);
    if (text !== undefined && text !== null) n.textContent = text;
    return n;
  }
  function svgEl(tag, attrs) {
    var n = document.createElementNS(SVG_NS, tag);
    if (attrs) for (var k in attrs) if (Object.prototype.hasOwnProperty.call(attrs, k)) n.setAttribute(k, attrs[k]);
    return n;
  }

  // -------------------------------------------------------------------------
  // 深链
  // -------------------------------------------------------------------------
  function parseHash(h) {
    var out = { view: META.defaultView, town: META.defaultTown, item: null };
    var s = String(h || '').replace(/^#/, '');
    if (!s) return out;
    s.split('&').forEach(function (pair) {
      var i = pair.indexOf('=');
      if (i < 0) return;
      var k = pair.slice(0, i), v = pair.slice(i + 1);
      try { k = decodeURIComponent(k); v = decodeURIComponent(v); } catch (e) { /* 保持原样 */ }
      if (k === 'view' && VIEW_IDS.indexOf(v) >= 0) out.view = v;
      else if (k === 'town' && TOWN_IDS.indexOf(v) >= 0) out.town = v;
      else if (k === 'item' && ITEM_IDS.indexOf(v) >= 0) out.item = v;
    });
    return out;
  }
  function canonicalHash() {
    return '#view=' + state.view + '&town=' + state.town + (state.item ? '&item=' + state.item : '');
  }
  function writeHash() {
    var h = canonicalHash();
    if (location.hash === h) return;
    try { history.replaceState(null, '', h); }
    catch (e) { try { location.hash = h.slice(1); } catch (e2) { /* 忽略 */ } }
  }
  function sameState(a, b) { return a.view === b.view && a.town === b.town && (a.item || null) === (b.item || null); }
  function kindFor(prev, next) {
    if (prev.view !== next.view) return 'view';
    if (prev.town !== next.town) return 'town';
    return 'item';
  }
  function durFor(kind) {
    if (reduced) return 0;
    if (kind === 'view') return META.transition.view;
    if (kind === 'town' || kind === 'play') return META.transition.town;
    if (kind === 'click') return META.transition.click;
    return META.transition.item;
  }

  // -------------------------------------------------------------------------
  // 数值快照与渲染
  // -------------------------------------------------------------------------
  function numericOf(lay) {
    return {
      markers: lay.markers.map(function (m) { return { x: m.x, y: m.y, w: m.w, h: m.h, r: m.r, opacity: m.opacity, strokeWidth: m.strokeWidth }; }),
      band: { x: lay.band.x, y: lay.band.y, w: lay.band.w, h: lay.band.h, opacity: lay.band.opacity },
      ring: { cx: lay.ring.cx, cy: lay.ring.cy, r: lay.ring.r, opacity: lay.ring.opacity },
      loops: lay.loops.map(function (l) { return { strokeWidth: l.strokeWidth, opacity: l.opacity, fillOpacity: l.fillOpacity }; }),
      chords: lay.chords.map(function (c) { return { strokeWidth: c.strokeWidth, opacity: c.opacity }; }),
      statics: VIEW_IDS.map(function (v) { return lay.statics[v]; }),
      note: { opacity: lay.note.opacity }
    };
  }

  var TOWN_ROW_KEYS = ['comp', 'rank', 'pass', 'long', 'short', 'gap'];
  var ITEM_ROW_KEYS = ['raw', 'score', 'contrib', 'pass', 'target', 'mean', 'best', 'worst', 'passTowns', 'weight'];

  function applyTargetStyles(lay) {
    var i;
    for (i = 0; i < lay.markers.length; i += 1) {
      var m = lay.markers[i], elm = markerEls[i];
      elm.setAttribute('fill', m.fill);
      elm.setAttribute('stroke', m.stroke);
    }
    TOWN_IDS.forEach(function (tid, k) {
      var lp = lay.loops[k], ch = lay.chords[k];
      loopEls[tid].setAttribute('stroke', lp.stroke);
      loopEls[tid].setAttribute('fill', lp.fill);
      chordEls[tid].setAttribute('stroke', ch.stroke);
    });
    bandEl.setAttribute('fill', E.PALETTE.blue);
    bandEl.setAttribute('fill-opacity', '0.07');
    ringEl.setAttribute('fill', E.PALETTE.accent);
    ringEl.setAttribute('fill-opacity', '0.05');
    ringEl.setAttribute('stroke', E.PALETTE.accent);
    noteDotEl.setAttribute('fill', E.town(state.town).color);
  }

  function applyNumeric(vals, lay) {
    var i, m, elm, nm;
    var centers = {};
    for (i = 0; i < lay.markers.length; i += 1) {
      m = lay.markers[i]; nm = vals.markers[i]; elm = markerEls[i];
      var cx = nm.x + nm.w / 2, cy = nm.y + nm.h / 2;
      elm.setAttribute('d', E.roundedPath(nm.x, nm.y, nm.w, nm.h, nm.r));
      elm.setAttribute('data-x', f2(nm.x)); elm.setAttribute('data-y', f2(nm.y));
      elm.setAttribute('data-w', f2(nm.w)); elm.setAttribute('data-h', f2(nm.h));
      elm.setAttribute('data-r', f2(nm.r)); elm.setAttribute('data-cx', f2(cx)); elm.setAttribute('data-cy', f2(cy));
      elm.setAttribute('data-opacity', f2(nm.opacity));
      elm.setAttribute('data-visible', (nm.opacity > 0.01 && nm.w > 0.05 && nm.h > 0.05) ? 'true' : 'false');
      elm.setAttribute('data-selected', m.selected ? 'true' : 'false');
      elm.setAttribute('data-item-selected', m.focusItem ? 'true' : 'false');
      elm.setAttribute('stroke-width', f2(nm.strokeWidth));
      elm.setAttribute('opacity', f2(nm.opacity));
      centers[m.key] = { x: cx, y: cy };
    }
    TOWN_IDS.forEach(function (tid, k) {
      var lv = vals.loops[k], lc = lay.loops[k], le = loopEls[tid];
      le.setAttribute('d', E.loopD(tid, centers));
      le.setAttribute('stroke-width', f2(lv.strokeWidth));
      le.setAttribute('opacity', f2(lv.opacity));
      le.setAttribute('fill-opacity', f2(lv.fillOpacity));
      le.setAttribute('data-opacity', f2(lv.opacity));
      le.setAttribute('data-visible', lv.opacity > 0.01 ? 'true' : 'false');
      var cv = vals.chords[k], ce = chordEls[tid];
      ce.setAttribute('d', E.chordD(tid, centers, W, H));
      ce.setAttribute('stroke-width', f2(cv.strokeWidth));
      ce.setAttribute('opacity', f2(cv.opacity));
      ce.setAttribute('data-opacity', f2(cv.opacity));
      ce.setAttribute('data-visible', cv.opacity > 0.01 ? 'true' : 'false');
    });
    var b = vals.band;
    bandEl.setAttribute('x', f2(b.x)); bandEl.setAttribute('y', f2(b.y)); bandEl.setAttribute('width', f2(b.w)); bandEl.setAttribute('height', f2(b.h));
    bandEl.setAttribute('rx', lay.band.rx || 8);
    bandEl.setAttribute('opacity', f2(b.opacity));
    bandEl.setAttribute('data-opacity', f2(b.opacity));
    bandEl.setAttribute('data-visible', b.opacity > 0.01 ? 'true' : 'false');
    var rg = vals.ring;
    ringEl.setAttribute('cx', f2(rg.cx)); ringEl.setAttribute('cy', f2(rg.cy)); ringEl.setAttribute('r', f2(rg.r));
    ringEl.setAttribute('opacity', f2(rg.opacity));
    ringEl.setAttribute('data-opacity', f2(rg.opacity));
    ringEl.setAttribute('data-visible', rg.opacity > 0.01 ? 'true' : 'false');
    VIEW_IDS.forEach(function (v, k) {
      var g = mapLayerEls[v];
      if (g) g.setAttribute('opacity', f2(vals.statics[k]));
    });
    noteTextEl.textContent = lay.note.text;
    noteTextEl.setAttribute('x', f2(lay.note.x + 12));
    noteTextEl.setAttribute('y', f2(lay.note.y));
    noteTextEl.setAttribute('opacity', f2(vals.note.opacity));
    noteTextEl.setAttribute('data-opacity', f2(vals.note.opacity));
    noteDotEl.setAttribute('cx', f2(lay.note.x + 4));
    noteDotEl.setAttribute('cy', f2(lay.note.y - 4));
    noteDotEl.setAttribute('opacity', f2(vals.note.opacity));
  }

  // -------------------------------------------------------------------------
  // 过渡
  // -------------------------------------------------------------------------
  function finishAnim() {
    anim.active = false;
    if (anim.raf) { cancelAnimationFrame(anim.raf); anim.raf = 0; }
    if (anim.to && anim.lay) { cur = clone(anim.to); applyNumeric(cur, anim.lay); }
    body.dataset.animating = 'false';
    body.dataset.animT = '1';
  }
  function frame() {
    anim.raf = 0;
    if (!anim.active) return;
    var raw = anim.dur <= 0 ? 1 : Math.min(1, (nowMs() - anim.start) / anim.dur);
    var e = easeOutCubic(raw);
    cur = mix(anim.from, anim.to, e);
    applyNumeric(cur, anim.lay);
    if (raw >= 1) { body.dataset.animT = '1'; finishAnim(); return; }
    body.dataset.animT = e.toFixed(4);
    anim.raf = requestAnimationFrame(frame);
  }
  function startTransition(lay, dur) {
    var to = numericOf(lay);
    if (dur <= 0) {
      anim.active = false;
      if (anim.raf) { cancelAnimationFrame(anim.raf); anim.raf = 0; }
      cur = to;
      applyNumeric(cur, lay);
      body.dataset.animating = 'false';
      body.dataset.animT = '1';
      return;
    }
    anim.from = clone(cur || to);
    anim.to = to;
    anim.lay = lay;
    anim.start = nowMs();
    anim.dur = dur;
    anim.active = true;
    body.dataset.animating = 'true';
    body.dataset.animT = '0';
    if (!anim.raf) anim.raf = requestAnimationFrame(frame);
  }

  // -------------------------------------------------------------------------
  // 播放
  // -------------------------------------------------------------------------
  function stepMs() {
    if (reduced) return META.play.reducedMs;
    return META.play.baseMs / (play.speed || 1);
  }
  function clearPlayTimer() { if (play.timer) { clearTimeout(play.timer); play.timer = 0; } }
  function scheduleNext() {
    clearPlayTimer();
    if (!play.on) return;
    play.timer = setTimeout(function () {
      play.timer = 0;
      if (!play.on) return;
      var idx = TOWN_IDS.indexOf(state.town);
      var nextTown = TOWN_IDS[(idx + 1) % TOWN_IDS.length];
      setState({ view: state.view, town: nextTown, item: state.item }, { kind: 'play' });
      scheduleNext();
    }, stepMs());
  }
  function syncPlayUI() {
    body.dataset.playing = play.on ? 'true' : 'false';
    if (dom.play) {
      dom.play.setAttribute('aria-pressed', play.on ? 'true' : 'false');
      dom.play.textContent = play.on ? '⏸ 暂停' : '▶ 巡镇';
    }
  }
  function togglePlay() {
    play.on = !play.on;
    syncPlayUI();
    if (play.on) scheduleNext(); else clearPlayTimer();
  }

  // -------------------------------------------------------------------------
  // 状态切换与文案
  // -------------------------------------------------------------------------
  function updateRows(container, rows) {
    rows.forEach(function (r) {
      var row = container.querySelector('[data-key="' + r[0] + '"]');
      if (!row) return;
      var lab = row.querySelector('.row-label'), val = row.querySelector('.row-value');
      if (lab) lab.textContent = r[1];
      if (val) val.textContent = r[2];
    });
  }
  function highlightLabels() {
    var sel = state.town;
    $$('[data-testid="map-label"],[data-testid="map-score"],[data-testid="row-label"],[data-testid="row-score"],[data-testid="sheet-count"]').forEach(function (n) {
      var tid = n.getAttribute('data-town');
      var isName = n.getAttribute('data-testid') === 'map-label' || n.getAttribute('data-testid') === 'row-label';
      if (tid === sel) n.setAttribute('fill', E.PALETTE.accent);
      else n.setAttribute('fill', isName ? E.PALETTE.inkSoft : E.PALETTE.muted);
    });
  }
  function syncChartDesc() {
    if (!dom.chartDesc) return;
    var vd = E.VIEW_BY_ID[state.view];
    dom.chartDesc.textContent = '视图：' + vd.name + '；' + E.text.live(state.view, state.town, state.item) + '。' + E.text.hint(state.view);
  }
  function updateTexts() {
    var view = state.view, tid = state.town, iid = state.item;
    var vd = E.VIEW_BY_ID[view], t = E.town(tid);
    dom.chartTitle.textContent = E.text.chartTitle(view, tid);
    dom.eyebrow.textContent = E.text.eyebrow(view);
    dom.subtitle.textContent = E.text.subtitle(view);
    dom.hint.textContent = E.text.hint(view);
    dom.insight.textContent = E.text.insight(view, tid);
    dom.live.textContent = E.text.live(view, tid, iid);

    var kp = E.text.kpis();
    [['top', kp.topValue, kp.topSub], ['low', kp.lowValue, kp.lowSub], ['mean', kp.meanValue, kp.meanSub],
      ['pass', kp.passValue, kp.passSub], ['weak', kp.weakValue, kp.weakSub], ['gap', kp.gapValue, kp.gapSub]].forEach(function (k) {
      var v = $('[data-testid="kpi-' + k[0] + '"]'), s = $('[data-testid="kpi-' + k[0] + '-sub"]');
      if (v) v.textContent = k[1];
      if (s) s.textContent = k[2];
    });

    var td = E.text.town(tid);
    dom.townName.textContent = td.name;
    dom.townChip.textContent = td.chip;
    dom.townTag.textContent = td.tag;
    dom.townBlurb.textContent = td.blurb;
    updateRows(dom.townRows, td.rows);

    var eff = iid || t.short;
    var idt = E.text.item(tid, eff);
    dom.itemName.textContent = idt.name;
    dom.itemChip.textContent = idt.chip;
    dom.itemDef.textContent = idt.definition;
    updateRows(dom.itemRows, idt.rows);
    dom.clearItem.hidden = !iid;

    VIEW_IDS.forEach(function (v) {
      var b = tabEls[v];
      b.setAttribute('aria-selected', v === view ? 'true' : 'false');
      b.setAttribute('tabindex', v === view ? '0' : '-1');
      b.classList.toggle('is-active', v === view);
    });
    TOWN_IDS.forEach(function (id) {
      var b = townEls[id];
      b.setAttribute('aria-checked', id === tid ? 'true' : 'false');
      b.setAttribute('tabindex', id === tid ? '0' : '-1');
      b.classList.toggle('is-active', id === tid);
    });
    ITEM_IDS.forEach(function (id) {
      var b = legendEls[id];
      b.setAttribute('aria-pressed', id === iid ? 'true' : 'false');
      b.classList.toggle('is-active', id === iid);
    });
    highlightLabels();
    syncChartDesc();
  }

  function setState(next, opts) {
    opts = opts || {};
    var prev = { view: state.view, town: state.town, item: state.item };
    var safe = {
      view: VIEW_IDS.indexOf(next.view) >= 0 ? next.view : META.defaultView,
      town: TOWN_IDS.indexOf(next.town) >= 0 ? next.town : META.defaultTown,
      item: next.item && ITEM_IDS.indexOf(next.item) >= 0 ? next.item : null
    };
    var changed = !sameState(prev, safe);
    state = safe;
    E.setCurrentItem(state.item);
    body.dataset.view = state.view;
    body.dataset.town = state.town;
    body.dataset.item = state.item || '';
    writeHash();
    updateTexts();
    hideTooltip();
    if (!changed) return;
    var kind = opts.kind || kindFor(prev, state);
    if (kind === 'none') kind = kindFor(prev, state);
    var lay = E.layout(state.view, state, W, H);
    applyTargetStyles(lay);
    if (play.on && kind !== 'play') scheduleNext();
    startTransition(lay, durFor(kind));
  }

  // -------------------------------------------------------------------------
  // 提示气泡
  // -------------------------------------------------------------------------
  function hideTooltip() { if (dom.tooltip) dom.tooltip.hidden = true; }
  function showTooltip(townId, itemId, elm) {
    if (!dom.tooltip || !elm) return;
    var t = E.text.tooltip(townId, itemId);
    dom.ttTitle.textContent = t.title;
    dom.ttL1.textContent = t.l1;
    dom.ttL2.textContent = t.l2;
    dom.tooltip.hidden = false;
    var r = elm.getBoundingClientRect();
    var tr = dom.tooltip.getBoundingClientRect();
    var left = r.left + r.width / 2 + 12;
    var top = r.top - 16;
    if (left + tr.width > window.innerWidth - 8) left = r.left - tr.width - 12;
    if (left < 8) left = 8;
    if (top + tr.height > window.innerHeight - 8) top = r.top - tr.height - 10;
    if (top < 8) top = 8;
    dom.tooltip.style.left = Math.round(left) + 'px';
    dom.tooltip.style.top = Math.round(top) + 'px';
  }

  // -------------------------------------------------------------------------
  // 导出 / 复制
  // -------------------------------------------------------------------------
  function showToast(msg) {
    if (!dom.toast) return;
    dom.toast.textContent = msg;
    dom.toast.hidden = false;
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { dom.toast.hidden = true; toastTimer = 0; }, 2200);
  }
  function download(filename, text, mime) {
    var blob = new Blob([text], { type: mime });
    var url = URL.createObjectURL(blob);
    var a = el('a', { href: url, download: filename });
    a.style.display = 'none';
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { try { URL.revokeObjectURL(url); } catch (e) { /* 忽略 */ } if (a.parentNode) a.parentNode.removeChild(a); }, 900);
  }
  function exportSvg() {
    var text = E.poster(state);
    download('qingwu-checkup-2026-' + state.view + '-' + state.town + '.svg', text, 'image/svg+xml;charset=utf-8');
  }
  function csvField(s) { return '"' + String(s).replace(/"/g, '""') + '"'; }
  function buildCSV() {
    var m = E.model;
    var head = ['镇', '指标', '维度', '原始值', '单位', '达标线', '方向', '权重(%)', '相对得分', '加权贡献', '达标', '九镇均值'];
    var lines = [head.map(csvField).join(',')];
    TOWN_IDS.forEach(function (tid) {
      ITEM_IDS.forEach(function (iid) {
        var ind = E.item(iid);
        var row = [
          E.town(tid).name, ind.name, E.DIM_NAME[ind.dim],
          E.fmt.raw(E.rawOf(tid, iid), ind.decimals), ind.unit,
          (ind.dir > 0 ? '≥ ' : '≤ ') + E.fmt.raw(ind.targetCents, ind.decimals),
          ind.dir > 0 ? '正向' : '负向', String(ind.weight),
          E.fmt.score(E.qOf(tid, iid)), E.fmt.contrib(E.cOf(tid, iid)),
          E.passed(tid, iid) ? '达标' : '未达标',
          E.fmt.meanValue(ind)
        ];
        lines.push(row.map(csvField).join(','));
      });
    });
    return '\uFEFF' + lines.join('\r\n') + '\r\n';
  }
  function exportCsv() { download('qingwu-checkup-2026-readings.csv', buildCSV(), 'text/csv;charset=utf-8'); }
  function copyLink() {
    var url = location.href;
    function ok() {
      dom.linkStatus.textContent = '链接已复制：' + url;
      showToast('链接已复制');
    }
    function fail() {
      dom.linkStatus.textContent = '复制失败：请手动复制地址栏链接（' + url + '）';
      showToast('复制失败，请手动复制地址栏链接');
    }
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(url).then(ok, fail);
      } else { fail(); }
    } catch (e) { fail(); }
  }

  // -------------------------------------------------------------------------
  // 构建 DOM
  // -------------------------------------------------------------------------
  function buildControls() {
    // 视图 tab
    var tabs = $('[data-testid="view-tabs"]');
    VIEW_IDS.forEach(function (vid, k) {
      var vd = E.VIEW_BY_ID[vid];
      var b = el('button', { type: 'button', class: 'view-tab', role: 'tab', 'data-testid': 'view-tab', 'data-view': vid, 'aria-selected': 'false', 'aria-controls': 'chart', tabindex: '-1' });
      b.appendChild(el('span', { class: 'tab-no' }, '0' + (k + 1)));
      b.appendChild(el('span', { class: 'tab-name' }, vd.name));
      tabs.appendChild(b);
      tabEls[vid] = b;
    });
    // 九镇
    var tg = $('[data-testid="town-group"]');
    TOWN_IDS.forEach(function (tid) {
      var t = E.town(tid);
      var b = el('button', { type: 'button', class: 'town-btn', role: 'radio', 'data-testid': 'town-btn', 'data-town': tid, 'aria-checked': 'false', tabindex: '-1' });
      b.appendChild(el('span', { class: 'town-dot' }));
      b.appendChild(el('span', { class: 'town-name' }, t.name));
      b.setAttribute('title', t.name + ' · 综合 ' + E.fmt.score(t.comp) + ' 分（第 ' + t.rank + '）');
      tg.appendChild(b);
      townEls[tid] = b;
    });
    // 指标图例
    var lg = $('[data-testid="legend"]');
    ITEM_IDS.forEach(function (iid, k) {
      var ind = E.item(iid);
      var b = el('button', { type: 'button', class: 'legend-item' + (k > 0 && k % 3 === 0 ? ' dim-start' : ''), 'data-testid': 'legend-item', 'data-item': iid, 'aria-pressed': 'false' });
      b.setAttribute('title', ind.name + ' · 九镇均分 ' + E.fmt.score(ind.meanScore) + ' · ' + (ind.dir > 0 ? '正向' : '负向') + ' · 权重 ' + ind.weight + '%');
      b.appendChild(el('span', { class: 'lg-dot dim-' + ind.dim }));
      b.appendChild(el('span', { class: 'lg-name' }, ind.short));
      b.appendChild(el('span', { class: 'lg-mean' }, E.fmt.score(ind.meanScore)));
      lg.appendChild(b);
      legendEls[iid] = b;
    });
    // 档案行壳
    TOWN_ROW_KEYS.forEach(function (key) {
      var row = el('div', { class: 'detail-row', 'data-key': key });
      row.appendChild(el('span', { class: 'row-label' }));
      row.appendChild(el('span', { class: 'row-value' }));
      $('[data-testid="town-rows"]').appendChild(row);
    });
    var dimStrip = el('div', { class: 'dim-strip', 'data-testid': 'dim-strip' });
    ['H', 'M', 'S', 'E'].forEach(function (d) {
      var cell = el('div', { class: 'dim-cell', 'data-key': 'dim-' + d });
      cell.appendChild(el('span', { class: 'row-label' }));
      cell.appendChild(el('span', { class: 'row-value' }));
      dimStrip.appendChild(cell);
    });
    $('[data-testid="town-rows"]').appendChild(dimStrip);
    ITEM_ROW_KEYS.forEach(function (key) {
      var row = el('div', { class: 'detail-row', 'data-key': key });
      row.appendChild(el('span', { class: 'row-label' }));
      row.appendChild(el('span', { class: 'row-value' }));
      $('[data-testid="item-rows"]').appendChild(row);
    });
    // 数据表
    var table = $('[data-testid="data-table"]');
    var cap = el('caption', null, '九镇体检 · 108 个读数明细（镇序 s1→s9，指标序 i1→i12；相对得分与加权贡献由原始读数实时计算）');
    table.appendChild(cap);
    var thead = el('thead'), trh = el('tr');
    ['镇', '指标', '维度', '原始值', '单位', '达标线', '方向', '权重(%)', '相对得分', '加权贡献', '达标', '九镇均值'].forEach(function (c) {
      trh.appendChild(el('th', { scope: 'col' }, c));
    });
    thead.appendChild(trh); table.appendChild(thead);
    var tbody = el('tbody', { 'data-testid': 'table-body' });
    TOWN_IDS.forEach(function (tid) {
      ITEM_IDS.forEach(function (iid) {
        var ind = E.item(iid);
        var tr = el('tr', { 'data-key': tid + '-' + iid });
        [
          E.town(tid).name, ind.name, E.DIM_NAME[ind.dim], E.fmt.raw(E.rawOf(tid, iid), ind.decimals), ind.unit,
          (ind.dir > 0 ? '≥ ' : '≤ ') + E.fmt.raw(ind.targetCents, ind.decimals), ind.dir > 0 ? '正向' : '负向',
          String(ind.weight), E.fmt.score(E.qOf(tid, iid)), E.fmt.contrib(E.cOf(tid, iid)),
          E.passed(tid, iid) ? '达标' : '未达标', E.fmt.meanValue(ind)
        ].forEach(function (c) { tr.appendChild(el('td', null, c)); });
        tbody.appendChild(tr);
      });
    });
    table.appendChild(tbody);
  }

  function initSvg() {
    svg = $('#chart');
    staticLayers = $('#static-layers');
    var bandLayer = $('#band-layer'), linkLayer = $('#link-layer'), markLayer = $('#mark-layer'), labelLayer = $('#label-layer');
    bandEl = svgEl('rect', { 'data-testid': 'row-band', x: '0', y: '0', width: '0', height: '0', rx: '8', opacity: '0', 'data-visible': 'false' });
    bandLayer.appendChild(bandEl);
    TOWN_IDS.forEach(function (tid) {
      var lp = svgEl('path', { 'data-testid': 'loop', 'data-town': tid, d: '', fill: 'none', stroke: '#000', 'stroke-width': '0', 'stroke-linejoin': 'round', opacity: '0', 'fill-opacity': '0', 'data-opacity': '0', 'data-visible': 'false' });
      linkLayer.appendChild(lp);
      loopEls[tid] = lp;
    });
    TOWN_IDS.forEach(function (tid) {
      var ch = svgEl('path', { 'data-testid': 'chord', 'data-town': tid, d: '', fill: 'none', stroke: '#000', 'stroke-width': '0', 'stroke-linecap': 'round', opacity: '0', 'data-opacity': '0', 'data-visible': 'false' });
      linkLayer.appendChild(ch);
      chordEls[tid] = ch;
    });
    ringEl = svgEl('circle', { 'data-testid': 'focus-ring', cx: '0', cy: '0', r: '0', fill: 'none', stroke: '#D9583E', 'stroke-width': '1.6', 'stroke-dasharray': '3 4', opacity: '0', 'data-opacity': '0', 'data-visible': 'false' });
    $('#ring-layer').appendChild(ringEl);
    E.TOWNS.forEach(function (t) {
      ITEM_IDS.forEach(function (iid) {
        var p = svgEl('path', { 'data-testid': 'mark', class: 'mark', 'data-key': t.id + '-' + iid, 'data-town': t.id, 'data-item': iid, d: '', fill: '#000', stroke: '#fff', 'stroke-width': '1', opacity: '0', 'data-opacity': '0', 'data-visible': 'false', 'data-selected': 'false', 'data-item-selected': 'false' });
        markLayer.appendChild(p);
        markerEls.push(p);
      });
    });
    noteDotEl = svgEl('circle', { 'data-testid': 'focus-dot', cx: '0', cy: '0', r: '3.5', fill: '#275A9C', opacity: '0' });
    noteTextEl = svgEl('text', { 'data-testid': 'focus-note', x: '0', y: '0', 'font-size': '11', fill: '#15231E', opacity: '0', 'data-opacity': '0' });
    labelLayer.appendChild(noteDotEl);
    labelLayer.appendChild(noteTextEl);
  }

  function measure() {
    wrapEl = wrapEl || $('[data-testid="chart-wrap"]');
    var cw = wrapEl ? Math.round(wrapEl.clientWidth) : 0;
    if (!cw) cw = 900;
    W = Math.max(300, cw);
    compact = W < 700;
    H = compact ? 400 : 420;
  }
  function rebuild() {
    measure();
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    svg.setAttribute('width', W);
    svg.setAttribute('height', H);
    while (staticLayers.firstChild) staticLayers.removeChild(staticLayers.firstChild);
    mapLayerEls = {};
    VIEW_IDS.forEach(function (vid) {
      var g = svgEl('g', { 'data-testid': 'static-' + vid, opacity: '0' });
      E.staticDescriptors(vid, W, H).forEach(function (d) { g.appendChild(E.desc.toNode(d)); });
      staticLayers.appendChild(g);
      mapLayerEls[vid] = g;
    });
    if (anim.raf) { cancelAnimationFrame(anim.raf); anim.raf = 0; }
    anim.active = false;
    body.dataset.animating = 'false';
    body.dataset.animT = '1';
    var lay = E.layout(state.view, state, W, H);
    applyTargetStyles(lay);
    cur = numericOf(lay);
    applyNumeric(cur, lay);
    highlightLabels();
    syncChartDesc();
  }

  // -------------------------------------------------------------------------
  // 事件
  // -------------------------------------------------------------------------
  function setView(v) { setState({ view: v, town: state.town, item: state.item }, { kind: 'view' }); }
  function setTown(t) { setState({ view: state.view, town: t, item: state.item }, { kind: 'town' }); }
  function setItem(i) { setState({ view: state.view, town: state.town, item: i }, { kind: 'item' }); }
  function stepTown(delta) {
    var idx = TOWN_IDS.indexOf(state.town);
    var next = TOWN_IDS[(idx + delta + TOWN_IDS.length) % TOWN_IDS.length];
    setTown(next);
  }

  function bindTabKeys(btns, onPick, getId) {
    btns.forEach(function (b, i) {
      b.addEventListener('click', function () { onPick(getId(b)); });
      b.addEventListener('keydown', function (e) {
        var k = e.key;
        if (k !== 'ArrowRight' && k !== 'ArrowLeft' && k !== 'Home' && k !== 'End') return;
        e.preventDefault();
        e.stopPropagation();
        var ni = i;
        if (k === 'ArrowRight') ni = (i + 1) % btns.length;
        else if (k === 'ArrowLeft') ni = (i - 1 + btns.length) % btns.length;
        else if (k === 'Home') ni = 0;
        else ni = btns.length - 1;
        btns[ni].focus();
        onPick(getId(btns[ni]));
      });
    });
  }

  function bindEvents() {
    var tabs = VIEW_IDS.map(function (v) { return tabEls[v]; });
    bindTabKeys(tabs, setView, function (b) { return b.getAttribute('data-view'); });
    var towns = TOWN_IDS.map(function (t) { return townEls[t]; });
    bindTabKeys(towns, setTown, function (b) { return b.getAttribute('data-town'); });

    // 图例
    $('[data-testid="legend"]').addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('[data-testid="legend-item"]') : null;
      if (!b) return;
      var item = b.getAttribute('data-item');
      setItem(state.item === item ? null : item);
    });

    // 播放 / 速度
    dom.play.addEventListener('click', function () { togglePlay(); });
    dom.speed.addEventListener('change', function () {
      play.speed = Number(dom.speed.value) || 1;
      if (play.on) scheduleNext();
    });

    // 标记：悬停 / 点击
    var markLayer = $('#mark-layer');
    markLayer.addEventListener('mouseover', function (e) {
      var t = e.target;
      if (!t || t.getAttribute('data-testid') !== 'mark') return;
      showTooltip(t.getAttribute('data-town'), t.getAttribute('data-item'), t);
    });
    markLayer.addEventListener('mouseout', function (e) {
      var t = e.target;
      if (t && t.getAttribute('data-testid') === 'mark') hideTooltip();
    });
    wrapEl.addEventListener('mouseleave', hideTooltip);
    markLayer.addEventListener('click', function (e) {
      var t = e.target;
      if (!t || t.getAttribute('data-testid') !== 'mark') return;
      var tid = t.getAttribute('data-town'), iid = t.getAttribute('data-item');
      hideTooltip();
      if (tid === state.town && iid === state.item) setState({ view: state.view, town: tid, item: null }, { kind: 'click' });
      else setState({ view: state.view, town: tid, item: iid }, { kind: 'click' });
    });

    // 清除指标 / 数据表 / 导出 / 复制
    dom.clearItem.addEventListener('click', function () { setItem(null); });
    dom.tableToggle.addEventListener('click', function () {
      var open = dom.tableWrap.hidden;
      dom.tableWrap.hidden = !open;
      dom.tableToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      dom.tableToggle.textContent = open ? '收起数据表' : '展开数据表（108 行 × 12 列）';
    });
    $('[data-testid="export-svg"]').addEventListener('click', exportSvg);
    $('[data-testid="export-csv"]').addEventListener('click', exportCsv);
    $('[data-testid="copy-link"]').addEventListener('click', copyLink);

    // 键盘：全局（图表区 / 空白处）
    document.addEventListener('keydown', function (e) {
      var t = e.target;
      var tag = (t && t.tagName || '').toLowerCase();
      var role = t && t.getAttribute ? (t.getAttribute('role') || '') : '';
      if (e.key === 'Escape') { e.preventDefault(); hideTooltip(); if (state.item) setItem(null); return; }
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      var inWidget = tag === 'button' || tag === 'a' || tag === 'select' || tag === 'input' || tag === 'textarea' || role === 'tab' || role === 'radio';
      if (inWidget) return;
      if (e.key >= '1' && e.key <= '5') { e.preventDefault(); setView(VIEW_IDS[Number(e.key) - 1]); return; }
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { e.preventDefault(); stepTown(e.key === 'ArrowRight' ? 1 : -1); return; }
      if (e.key === 'Home' || e.key === 'End') { e.preventDefault(); setTown(TOWN_IDS[e.key === 'Home' ? 0 : TOWN_IDS.length - 1]); return; }
      if (e.key === ' ' || e.key === 'Spacebar' || e.key === 'p' || e.key === 'P') { e.preventDefault(); togglePlay(); return; }
    });

    // hashchange：外部改 hash 生效
    window.addEventListener('hashchange', function () {
      var next = parseHash(location.hash);
      if (sameState(next, state)) { writeHash(); return; }
      setState(next, { kind: kindFor(state, next) });
    });

    // 尺寸变化：瞬时重排，保持状态与 hash
    window.addEventListener('resize', function () {
      var cw = wrapEl ? Math.round(wrapEl.clientWidth) : 0;
      if (!cw) return;
      if (Math.max(300, cw) === W && compact === (Math.max(300, cw) < 700)) return;
      rebuild();
    });
  }

  // -------------------------------------------------------------------------
  // 启动
  // -------------------------------------------------------------------------
  function init() {
    dom = {
      chartTitle: $('[data-testid="chart-title"]'), eyebrow: $('[data-testid="view-eyebrow"]'),
      subtitle: $('[data-testid="view-subtitle"]'), hint: $('[data-testid="view-hint"]'),
      insight: $('[data-testid="insight"]'), live: $('[data-testid="live-status"]'),
      townName: $('[data-testid="town-name"]'), townChip: $('[data-testid="town-chip"]'),
      townTag: $('[data-testid="town-tag"]'), townBlurb: $('[data-testid="town-blurb"]'),
      townRows: $('[data-testid="town-rows"]'),
      itemName: $('[data-testid="item-name"]'), itemChip: $('[data-testid="item-chip"]'),
      itemDef: $('[data-testid="item-def"]'), itemRows: $('[data-testid="item-rows"]'),
      clearItem: $('[data-testid="clear-item"]'),
      play: $('[data-testid="play-toggle"]'), speed: $('[data-testid="speed-select"]'),
      tableToggle: $('[data-testid="table-toggle"]'), tableWrap: $('[data-testid="data-table-wrap"]'),
      toast: $('[data-testid="toast"]'), tooltip: $('[data-testid="tooltip"]'),
      ttTitle: $('[data-testid="tooltip"] .tt-title'), ttL1: $('[data-testid="tooltip"] .tt-l1'), ttL2: $('[data-testid="tooltip"] .tt-l2'),
      linkStatus: $('[data-testid="link-status"]'), chartDesc: $('#chart-desc')
    };
    wrapEl = $('[data-testid="chart-wrap"]');
    initSvg();
    buildControls();
    state = parseHash(location.hash);
    E.setCurrentItem(state.item);
    body.dataset.view = state.view;
    body.dataset.town = state.town;
    body.dataset.item = state.item || '';
    body.dataset.playing = 'false';
    writeHash();
    rebuild();
    updateTexts();
    bindEvents();
    syncPlayUI();
    body.dataset.animating = 'false';
    body.dataset.animT = '1';
    body.dataset.ready = 'true';
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
