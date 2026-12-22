/* 九镇体检 · 纯函数引擎（口径 / 模型 / 五视图几何 / 静态层 / 文案 / 导出海报）。
 * 只依赖 window.QINGWU_DATA；不触碰 DOM 状态（createNode 仅用于把描述树挂进 SVG）。
 * 口径全部用整数定点运算（百分之一 / 十分之一），半入，与 tests/oracle.py 逐位一致：
 *   score  = round_half_up(方向内位次 × 1000 / 极差)        [相对得分，1 位小数]
 *   contrib= round_half_up(score × weight / 10)             [加权贡献，2 位小数，单位=分]
 *   comp   = round_half_up(Σ contrib / 10, 1)               [综合分，1 位小数]
 */
window.QingwuEngine = (function () {
  'use strict';

  var DATA = window.QINGWU_DATA;
  var META = DATA.meta;
  var TOWNS = DATA.towns;
  var INDS = DATA.indicators;
  var READINGS = DATA.readings;

  var FONT_BODY = "'Microsoft YaHei UI','Microsoft YaHei','PingFang SC','Noto Sans SC','Segoe UI',sans-serif";
  var FONT_NUM = "'Bahnschrift','DIN Alternate','Cascadia Mono','Consolas',ui-monospace,monospace";

  var PALETTE = {
    bg: '#EEF2ED', bgDeep: '#E4EAE3', paper: '#FFFFFF', paperSoft: '#F7F9F5', chartBg: '#FCFDFB',
    ink: '#15231E', inkSoft: '#33443D', muted: '#647770', faint: '#93A39C',
    rule: '#D6DFD9', ruleSoft: '#E7ECE8',
    accent: '#D9583E', accentDeep: '#B8412A', accentSoft: '#FBE9E3',
    blue: '#1F5FA8', blueSoft: '#E8F0FA', gold: '#C98A2E', goldSoft: '#FBF1DE',
    green: '#2F7D5B', greenSoft: '#E6F2EC',
    pass: '#2F7D5B', fail: '#D9583E', white: '#FFFFFF',
    dims: { H: '#2C5F8A', M: '#C9812F', S: '#7A5EA8', E: '#4E8A3E' },
    towns: { s1: '#275A9C', s2: '#7C8F3A', s3: '#C2607A', s4: '#1F8A8C', s5: '#D08A2E', s6: '#2F7D5B', s7: '#A6533A', s8: '#6A6BB5', s9: '#B05A8E' }
  };

  var VIEW_IDS = META.views.map(function (v) { return v.id; });
  var VIEW_BY_ID = {};
  META.views.forEach(function (v, i) { VIEW_BY_ID[v.id] = { id: v.id, name: v.name, en: v.en, subtitle: v.subtitle, index: i }; });
  var DIM_NAME = {};
  META.dimensions.forEach(function (d) { DIM_NAME[d.id] = d.name; });
  var DIM_ORDER = META.dimensions.map(function (d) { return d.id; });

  var HINTS = {
    map: '每镇一环：十二枚圆点按居住 / 出行 / 服务 / 环境各 3 项顺时针排布；点越大相对得分越高，绿 = 达标、珊瑚 = 未达标；当前镇外有虚线圈。',
    radar: '十二条轴 = 十二项指标；每镇一条闭合折线，顶点离圆心越远相对得分越高（外圈 = 100）；当前镇折线加粗并填充。',
    fall: '每行一镇：十二项加权贡献（相对得分 × 权重 ÷ 100）从左向右累加，终点短竖线 = 综合分（0–100）；零贡献块宽为 0。',
    chord: '外圈十二段 = 十二项指标，每段 9 个镇点；每镇一条弦连起长板与短板，弦越粗落差越大；当前镇弦与端点高亮。',
    sheet: '九行 = 九镇（综合分降序，并列按镇序），十二列 = 十二项指标；点越大相对得分越高，绿 = 达标、珊瑚 = 未达标；右侧为达标项数。'
  };

  // -------------------------------------------------------------------------
  // 小工具
  // -------------------------------------------------------------------------
  function roundHalfUp(num, den) { return Math.floor((2 * num + den) / (2 * den)); }
  function pad(s, n) { s = String(s); while (s.length < n) s = '0' + s; return s; }
  function fmtScore(t) { return (t / 10).toFixed(1); }
  function fmtContrib(c) { return (c / 100).toFixed(2); }
  function fmtRaw(cents, dec) { return (cents / 100).toFixed(dec); }
  function rawText(ind, cents) { return fmtRaw(cents, ind.decimals) + (ind.unit === '%' ? '%' : ' ' + ind.unit); }
  function meanValue(ind) { return (ind.meanRaw / 100).toFixed(1); }
  function meanText(ind) { return meanValue(ind) + (ind.unit === '%' ? '%' : ' ' + ind.unit); }
  function targetText(ind) { return (ind.dir > 0 ? '≥ ' : '≤ ') + rawText(ind, ind.targetCents); }
  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  function f2(n) { return (Math.round(n * 100) / 100).toFixed(2); }
  function radarAngle(k) { return -Math.PI / 2 + k * Math.PI / 6; }

  // -------------------------------------------------------------------------
  // 模型：全部派生值（只读原始读数，整数定点）
  // -------------------------------------------------------------------------
  var townById = {}, itemById = {};
  TOWNS.forEach(function (t, i) { townById[t.id] = t; townById[t.id].index = i; });
  INDS.forEach(function (it, i) {
    itemById[it.id] = it;
    itemById[it.id].index = i;
    itemById[it.id].targetCents = Math.round(it.target * 100);
  });
  var TOWN_IDS = TOWNS.map(function (t) { return t.id; });
  var ITEM_IDS = INDS.map(function (it) { return it.id; });
  var READING = {};
  READINGS.forEach(function (r) { READING[r.town + '|' + r.item] = Math.round(r.value * 100); });

  var model = (function build() {
    var raw = {}, q = {}, c = {};
    var itemStats = {};
    ITEM_IDS.forEach(function (iid, k) {
      var ind = itemById[iid];
      var vals = TOWN_IDS.map(function (tid) { return READING[tid + '|' + iid]; });
      var mn = Math.min.apply(null, vals), mx = Math.max.apply(null, vals);
      var sumRaw = 0, sumQ = 0, passTowns = [], best = TOWN_IDS[0], worst = TOWN_IDS[0];
      TOWN_IDS.forEach(function (tid, ti) {
        var given = vals[ti];
        raw[tid + '|' + iid] = given;
        var num = ind.dir > 0 ? (given - mn) : (mx - given);
        var qt = roundHalfUp(num * 1000, mx - mn);
        q[tid + '|' + iid] = qt;
        c[tid + '|' + iid] = Math.floor((2 * qt * ind.weight + 10) / 20);
        sumRaw += given; sumQ += qt;
        var passed = ind.dir > 0 ? given >= ind.targetCents : given <= ind.targetCents;
        if (passed) passTowns.push(tid);
        if (ind.dir > 0) {
          if (given > raw[best + '|' + iid]) best = tid;
          if (given < raw[worst + '|' + iid]) worst = tid;
        } else {
          if (given < raw[best + '|' + iid]) best = tid;
          if (given > raw[worst + '|' + iid]) worst = tid;
        }
      });
      itemStats[iid] = {
        id: iid, name: ind.name, short: ind.short, dim: ind.dim, unit: ind.unit, dir: ind.dir,
        weight: ind.weight, targetCents: ind.targetCents, decimals: ind.decimals, definition: ind.definition,
        min: mn, max: mx, meanRaw: Math.floor((sumRaw + 45) / 90) * 10,
        meanScore: Math.floor((2 * sumQ + 9) / 18),
        passTowns: passTowns, passCount: passTowns.length, bestTown: best, worstTown: worst,
        index: k
      };
    });

    var towns = {};
    TOWN_IDS.forEach(function (tid) {
      var sumC = 0, passes = [], fails = [];
      var qs = {};
      ITEM_IDS.forEach(function (iid) {
        sumC += c[tid + '|' + iid];
        qs[iid] = q[tid + '|' + iid];
        var ind = itemById[iid];
        var ok = ind.dir > 0 ? raw[tid + '|' + iid] >= ind.targetCents : raw[tid + '|' + iid] <= ind.targetCents;
        if (ok) passes.push(iid); else fails.push(iid);
      });
      var compT = Math.floor((sumC + 5) / 10);
      var mxQ = -1, mnQ = 1000000, longId = null, shortId = null;
      var hiC = -1, loC = 1000000, hiId = null, loId = null, zeroN = 0;
      ITEM_IDS.forEach(function (iid) {
        if (qs[iid] > mxQ) { mxQ = qs[iid]; longId = iid; }
        if (qs[iid] < mnQ) { mnQ = qs[iid]; shortId = iid; }
        var cc = c[tid + '|' + iid];
        if (cc > hiC) { hiC = cc; hiId = iid; }
        if (cc < loC) { loC = cc; loId = iid; }
        if (cc === 0) zeroN += 1;
      });
      var dims = {}, dimSum = {};
      DIM_ORDER.forEach(function (d) {
        dimSum[d] = 0;
        ITEM_IDS.forEach(function (iid) { if (itemById[iid].dim === d) dimSum[d] += c[tid + '|' + iid]; });
        dims[d] = Math.floor((4 * dimSum[d] + 5) / 10);
      });
      var strongDim = DIM_ORDER[0], weakDim = DIM_ORDER[0];
      DIM_ORDER.forEach(function (d) {
        if (dims[d] > dims[strongDim]) strongDim = d;
        if (dims[d] < dims[weakDim]) weakDim = d;
      });
      towns[tid] = {
        id: tid, name: townById[tid].name, tag: townById[tid].tag, blurb: townById[tid].blurb,
        u: townById[tid].u, v: townById[tid].v, color: PALETTE.towns[tid],
        comp: compT, rank: 0, passCount: passes.length, passes: passes, fails: fails,
        long: longId, short: shortId, gap: mxQ - mnQ,
        dims: dims, dimSum: dimSum, strongDim: strongDim, weakDim: weakDim,
        hiContrib: hiId, loContrib: loId, zeroContrib: zeroN,
        gapRank: 0, index: townById[tid].index
      };
    });

    // 排名：综合分降序；并列同名次、后续跳号
    TOWN_IDS.forEach(function (tid) {
      var better = 0;
      TOWN_IDS.forEach(function (other) { if (towns[other].comp > towns[tid].comp) better += 1; });
      towns[tid].rank = better + 1;
    });
    // 展示顺序：综合分降序，并列按镇序（s1..s9）
    var order = TOWN_IDS.slice().sort(function (a, b) {
      return (towns[b].comp - towns[a].comp) || (townById[a].index - townById[b].index);
    });
    // 落差名次：落差降序；并列同名次
    TOWN_IDS.forEach(function (tid) {
      var better = 0;
      TOWN_IDS.forEach(function (other) { if (towns[other].gap > towns[tid].gap) better += 1; });
      towns[tid].gapRank = better + 1;
    });

    var totalPass = 0, sumComp = 0;
    TOWN_IDS.forEach(function (tid) { totalPass += towns[tid].passCount; sumComp += towns[tid].comp; });
    var meanComp = Math.floor((2 * sumComp + 9) / 18);
    var passRate = roundHalfUp(totalPass * 1000, 108);
    var weakItem = ITEM_IDS[0];
    ITEM_IDS.forEach(function (iid) { if (itemStats[iid].meanScore < itemStats[weakItem].meanScore) weakItem = iid; });
    var dimAvg = {};
    DIM_ORDER.forEach(function (d) {
      var s = 0; TOWN_IDS.forEach(function (tid) { s += towns[tid].dims[d]; });
      dimAvg[d] = Math.floor((2 * s + 9) / 18);
    });
    var weakDim = DIM_ORDER[0];
    DIM_ORDER.forEach(function (d) { if (dimAvg[d] < dimAvg[weakDim]) weakDim = d; });
    var topTown = order[0], lowTown = order[order.length - 1];
    var maxGapTown = TOWN_IDS[0];
    TOWN_IDS.forEach(function (tid) { if (towns[tid].gap > towns[maxGapTown].gap) maxGapTown = tid; });

    return {
      towns: towns, items: itemStats, order: order, raw: raw, q: q, c: c,
      totalPass: totalPass, passRate: passRate, meanComp: meanComp,
      weakItem: weakItem, weakDim: weakDim, dimAvg: dimAvg,
      topTown: topTown, lowTown: lowTown, maxGapTown: maxGapTown,
      maxGap: towns[maxGapTown].gap
    };
  })();

  function town(tid) { return model.towns[tid]; }
  function item(iid) { return model.items[iid]; }
  function rowIndex(tid) { return model.order.indexOf(tid); }
  function qOf(tid, iid) { return model.q[tid + '|' + iid]; }
  function cOf(tid, iid) { return model.c[tid + '|' + iid]; }
  function rawOf(tid, iid) { return model.raw[tid + '|' + iid]; }
  function passed(tid, iid) {
    var ind = itemById[iid];
    var v = rawOf(tid, iid);
    return ind.dir > 0 ? v >= ind.targetCents : v <= ind.targetCents;
  }

  // -------------------------------------------------------------------------
  // 文案
  // -------------------------------------------------------------------------
  function textKpis() {
    var top = town(model.topTown), low = town(model.lowTown), weak = item(model.weakItem);
    var gapTown = town(model.maxGapTown);
    return {
      topLabel: '综合分最高', topValue: top.name, topSub: fmtScore(top.comp) + ' 分 · 九镇第 ' + top.rank,
      lowLabel: '综合分最低', lowValue: low.name, lowSub: fmtScore(low.comp) + ' 分 · 九镇第 ' + low.rank,
      meanLabel: '综合分均值', meanValue: fmtScore(model.meanComp), meanSub: '九镇综合分均值',
      passLabel: '达标读数', passValue: model.totalPass + ' / 108', passSub: '达标率 ' + fmtScore(model.passRate) + '%',
      weakLabel: '最短板指标', weakValue: weak.name, weakSub: '均分 ' + fmtScore(weak.meanScore) + ' · 仅 ' + weak.passCount + ' 镇达标',
      gapLabel: '最大落差', gapValue: fmtScore(model.maxGap), gapSub: gapTown.name + ' 长板−短板（九镇最大）'
    };
  }

  function textTown(tid) {
    var t = town(tid);
    var rows = [
      ['comp', '综合分', fmtScore(t.comp) + ' 分'],
      ['rank', '综合排名', '第 ' + t.rank + ' / 9'],
      ['pass', '达标项', t.passCount + ' / 12'],
      ['long', '长板', item(t.long).name + ' ' + fmtScore(qOf(tid, t.long))],
      ['short', '短板', item(t.short).name + ' ' + fmtScore(qOf(tid, t.short))],
      ['gap', '落差', fmtScore(t.gap) + ' 分']
    ];
    DIM_ORDER.forEach(function (d) { rows.push(['dim-' + d, DIM_NAME[d], fmtScore(t.dims[d])]); });
    return {
      name: t.name, tag: t.tag, blurb: t.blurb, chip: '当前镇 · 综合第 ' + t.rank,
      rows: rows
    };
  }

  function textItem(tid, iid) {
    var ind = item(iid);
    var selected = !!iid && iid === currentItem;
    var raw = rawOf(tid, iid);
    var ok = passed(tid, iid);
    var rows = [
      ['raw', '当前镇读数', rawText(ind, raw)],
      ['score', '相对得分', fmtScore(qOf(tid, iid))],
      ['contrib', '加权贡献', fmtContrib(cOf(tid, iid)) + ' 分'],
      ['pass', '达标判定', ok ? '达标' : '未达标'],
      ['target', '达标线', targetText(ind)],
      ['mean', '九镇均值', meanText(ind)],
      ['best', '最优镇', town(ind.bestTown).name + ' ' + rawText(ind, rawOf(ind.bestTown, iid))],
      ['worst', '最弱镇', town(ind.worstTown).name + ' ' + rawText(ind, rawOf(ind.worstTown, iid))],
      ['passTowns', '达标镇数', ind.passCount + ' / 9'],
      ['weight', '权重', ind.weight + '%']
    ];
    return {
      name: ind.name, chip: selected ? '已选指标 · ' + DIM_NAME[ind.dim] : town(tid).name + '短板 · ' + DIM_NAME[ind.dim],
      definition: ind.definition, rows: rows, mode: selected ? 'selected' : 'default'
    };
  }
  // 当前状态缓存：textItem 的 chip 需要知道是否被选中
  var currentItem = null;
  function setCurrentItem(iid) { currentItem = iid || null; }

  function textInsight(view, tid) {
    var t = town(tid);
    var L = item(t.long), S = item(t.short);
    var top = town(model.topTown), gapTown = town(model.maxGapTown);
    if (view === 'map') {
      return t.name + '综合 ' + fmtScore(t.comp) + ' 分（第 ' + t.rank + '）：12 项达标 ' + t.passCount +
        ' 项；长板：' + L.name + ' ' + fmtScore(qOf(tid, t.long)) +'；短板：' + S.name + ' ' + fmtScore(qOf(tid, t.short)) +
        '；落差 ' + fmtScore(t.gap) + ' 分。九镇达标 ' + model.totalPass + '/108（' + fmtScore(model.passRate) +
        '%），' + top.name + '以 ' + fmtScore(top.comp) + ' 分居首。';
    }
    if (view === 'radar') {
      return t.name + '综合 ' + fmtScore(t.comp) + ' 分（第 ' + t.rank + '）：' + DIM_NAME[t.strongDim] + '维度最强（' +
        fmtScore(t.dims[t.strongDim]) + '），' + DIM_NAME[t.weakDim] + '维度最弱（' + fmtScore(t.dims[t.weakDim]) +
        '）；十二维最高：' + L.name + ' ' + fmtScore(qOf(tid, t.long)) + '；最低：' + S.name + ' ' + fmtScore(qOf(tid, t.short)) + '。';
    }
    if (view === 'fall') {
      var hi = item(t.hiContrib), lo = item(t.loContrib);
      return t.name + '的十二项加权贡献累加为 ' + fmtScore(t.comp) + ' 分：' + hi.name + '贡献最高（' +
        fmtContrib(cOf(tid, t.hiContrib)) + ' 分），' + lo.name + '最低（' + fmtContrib(cOf(tid, t.loContrib)) +
        ' 分）' + (t.zeroContrib ? '，零贡献 ' + t.zeroContrib + ' 项' : '') + '；逐项累计即得综合分。';
    }
    if (view === 'chord') {
      return t.name + '长板：' + L.name + ' ' + fmtScore(qOf(tid, t.long)) + ' → 短板：' + S.name + ' ' +
        fmtScore(qOf(tid, t.short)) + '；落差 ' + fmtScore(t.gap) + ' 分（九镇第 ' + t.gapRank + ' 大）。九镇最大落差为' +
        gapTown.name + '的 ' + fmtScore(model.maxGap) + ' 分。';
    }
    var failNames = t.fails.map(function (iid) { return item(iid).short; });
    return t.name + '达标 ' + t.passCount + '/12：' + (t.fails.length === 0 ? '全部达标' : '未达标 ' + failNames.join('、')) +
      '；长板：' + L.name + ' ' + fmtScore(qOf(tid, t.long)) + '；短板：' + S.name + ' ' + fmtScore(qOf(tid, t.short)) + '。';
  }

  function textChartTitle(view, tid) { return VIEW_BY_ID[view].name + ' · ' + town(tid).name; }
  function textEyebrow(view) { return '视图 ' + (VIEW_BY_ID[view].index + 1) + ' / 5'; }
  function textSubtitle(view) { return VIEW_BY_ID[view].subtitle; }
  function textHint(view) { return HINTS[view]; }
  function textFocusNote(tid) {
    var t = town(tid);
    return t.name + ' · ' + fmtScore(t.comp) + ' 分（第 ' + t.rank + '）';
  }
  function textLive(view, tid, iid) {
    var t = town(tid);
    return '当前：' + VIEW_BY_ID[view].name + ' · ' + t.name + '（综合 ' + fmtScore(t.comp) + ' 分，第 ' + t.rank + '）' +
      (iid ? ' · 已选指标：' + item(iid).name : '');
  }
  function textTooltip(tid, iid) {
    var ind = item(iid);
    return {
      title: town(tid).name + ' · ' + ind.name,
      l1: rawText(ind, rawOf(tid, iid)) + ' · 相对得分 ' + fmtScore(qOf(tid, iid)) + ' · 加权贡献 ' + fmtContrib(cOf(tid, iid)) + ' 分',
      l2: (passed(tid, iid) ? '达标' : '未达标') + '（达标线 ' + targetText(ind) + '）· 九镇均值 ' + meanText(ind) + ' · 权重 ' + ind.weight + '%'
    };
  }
  function textPosterLegend(view) {
    if (view === 'map') return '图例：绿 = 达标，珊瑚 = 未达标；圆点越大，相对得分越高（0–100）；每镇一环，十二点依次为居住 3 项、出行 3 项、服务 3 项、环境 3 项。';
    if (view === 'radar') return '图例：每条闭合折线 = 一镇；顶点离圆心越远，相对得分越高（外圈 = 100）；当前镇加粗并填充，其余镇淡显。';
    if (view === 'fall') return '图例：块宽 = 加权贡献（相对得分 × 权重 ÷ 100）；四色 = 居住 / 出行 / 服务 / 环境；终点短竖线 = 综合分（0–100）。';
    if (view === 'chord') return '图例：外圈十二段 = 十二项指标，每段九点 = 九镇；每镇一条弦连接长板与短板，弦越粗落差越大；当前镇高亮。';
    return '图例：绿 = 达标，珊瑚 = 未达标；圆点越大，相对得分越高（0–100）；行按综合分降序，并列按镇序，右侧为达标项数。';
  }

  // -------------------------------------------------------------------------
  // 几何框架（layout 与 static 共用；导出海报传入 1200×600）
  // -------------------------------------------------------------------------
  function mapFrame(W, H) {
    var compact = W < 700;
    var big = H > 500;
    var padL = compact ? 26 : (W > 1100 ? 100 : 44);
    var padR = compact ? 22 : (W > 1100 ? 100 : 40);
    var padT = compact ? 20 : 26, padB = compact ? 20 : 24;
    var ringR = compact ? 22 : (big ? 48 : Math.max(34, Math.round(H * 0.086)));
    var plotW = W - padL - padR, plotH = H - padT - padB;
    var labelH = compact ? 30 : 38;
    var spanH = plotH - labelH - 8;
    return { compact: compact, big: big, padL: padL, padR: padR, padT: padT, padB: padB, ringR: ringR, plotW: plotW, plotH: plotH, labelH: labelH, spanH: spanH };
  }
  function mapPos(t, f) {
    return { x: f.padL + t.u * f.plotW, y: f.padT + 8 + t.v * f.spanH };
  }
  function radarFrame(W, H) {
    var compact = W < 700;
    var R = compact ? Math.min(W * 0.27, 96) : Math.min(H * 0.33, 160);
    return { compact: compact, cx: W / 2, cy: H / 2 + (compact ? 0 : 2), R: R, labelR: R + (compact ? 16 : 20) };
  }
  function chordFrame(W, H) {
    var compact = W < 700;
    var Rarc = compact ? Math.min(W * 0.26, 92) : Math.min(H * 0.36, W * 0.17, 200);
    return {
      compact: compact, cx: W / 2, cy: H / 2 + (compact ? 0 : 2),
      Rarc: Rarc, Rm: Rarc + (compact ? 8 : 10), labelR: Rarc + (compact ? 24 : 34)
    };
  }
  function chordArcAngles(k) { return { start: -90 + k * 30, a0: -90 + k * 30 + 1, a1: -90 + k * 30 + 29, mid: -90 + k * 30 + 15 }; }
  function chordMarkerAngle(k, j) { return (-90 + k * 30 + 2.5 + j * 3.125) * Math.PI / 180; }
  function chordMarkerPos(f, k, j) {
    var a = chordMarkerAngle(k, j);
    return { x: f.cx + f.Rm * Math.cos(a), y: f.cy + f.Rm * Math.sin(a) };
  }
  function fallFrame(W, H) {
    var compact = W < 700;
    var padL = compact ? 78 : 96, padR = compact ? 14 : 20;
    var padT = compact ? 40 : 48, padB = compact ? 26 : 34;
    var plotW = W - padL - padR, plotH = H - padT - padB;
    var rowH = plotH / 9;
    var rows = model.order.map(function (tid, i) {
      return { town: tid, cy: padT + (i + 0.5) * rowH };
    });
    return { compact: compact, padL: padL, padR: padR, padT: padT, padB: padB, plotW: plotW, plotH: plotH, rowH: rowH, x0: padL, scale: plotW / 100, blockH: compact ? 11 : 15, rows: rows };
  }
  function sheetFrame(W, H) {
    var compact = W < 700;
    var padL = compact ? 58 : 94, padR = compact ? 32 : 46;
    var padT = compact ? 50 : 56, padB = compact ? 16 : 22;
    var plotW = W - padL - padR, plotH = H - padT - padB;
    var colW = plotW / 12, rowH = plotH / 9;
    var rows = model.order.map(function (tid, i) { return { town: tid, cy: padT + (i + 0.5) * rowH }; });
    return { compact: compact, padL: padL, padR: padR, padT: padT, padB: padB, plotW: plotW, plotH: plotH, colW: colW, rowH: rowH, rows: rows };
  }

  // 标记样式（颜色/透明度/描边），与几何解耦；过渡时颜色直接取目标，数值做插值
  function markerStyle(view, tid, iid, state) {
    var selTown = tid === state.town;
    var matchItem = !!state.item && iid === state.item;
    var base = {
      map: { o: selTown ? 1 : 0.78, sw: 1.2 },
      radar: { o: selTown ? 1 : 0.68, sw: 1.0 },
      fall: { o: selTown ? 1 : 0.62, sw: 0.8 },
      chord: { o: selTown ? 1 : 0.62, sw: 1.0 },
      sheet: { o: selTown ? 1 : 0.64, sw: 1.0 }
    }[view];
    var opacity = base.o, stroke = '#FFFFFF', strokeWidth = base.sw;
    if (state.item) {
      if (matchItem) { opacity = 1; stroke = PALETTE.accent; strokeWidth = 2.2; }
      else { opacity = Math.min(opacity, 0.30); stroke = '#FFFFFF'; strokeWidth = 0.8; }
    } else if (selTown) {
      strokeWidth = view === 'map' ? 1.6 : (view === 'fall' ? 1.2 : 1.5);
    }
    return { opacity: opacity, stroke: stroke, strokeWidth: strokeWidth };
  }
  function markerFill(view, tid, iid) {
    if (view === 'map' || view === 'sheet') return passed(tid, iid) ? PALETTE.pass : PALETTE.fail;
    if (view === 'radar' || view === 'chord') return PALETTE.towns[tid];
    return PALETTE.dims[item(iid).dim];
  }

  // 目标布局：返回全部数值目标（标记几何+样式、色带、焦点环、连线、静态层、焦点注记）
  function layout(view, state, W, H) {
    var compact = W < 700;
    var markers = [], band, ring, loops = [], chords = [], note = { opacity: 0, text: textFocusNote(state.town), x: compact ? 10 : 14, y: H - (compact ? 8 : 10) };
    var statics = { map: 0, radar: 0, fall: 0, chord: 0, sheet: 0 };
    statics[view] = 1;
    var selTown = state.town;
    TOWN_IDS.forEach(function (tid) {
      ITEM_IDS.forEach(function (iid) {
        var st = markerStyle(view, tid, iid, state);
        markers.push({
          key: tid + '-' + iid, town: tid, item: iid,
          x: 0, y: 0, w: 0, h: 0, r: 0, opacity: st.opacity, strokeWidth: st.strokeWidth,
          fill: markerFill(view, tid, iid), stroke: st.stroke, selected: tid === selTown, focusItem: !!state.item && iid === state.item
        });
      });
    });
    function mk(tid, iid) {
      for (var i = 0; i < markers.length; i += 1) if (markers[i].town === tid && markers[i].item === iid) return markers[i];
      return null;
    }

    if (view === 'map') {
      var f = mapFrame(W, H);
      var dotMin = compact ? 1.8 : (f.big ? 3.4 : 2.4), dotMax = compact ? 4.4 : (f.big ? 10.5 : 7.0);
      var pos = {};
      TOWNS.forEach(function (t) { pos[t.id] = mapPos(t, f); });
      TOWN_IDS.forEach(function (tid) {
        ITEM_IDS.forEach(function (iid, k) {
          var m = mk(tid, iid);
          var ang = -Math.PI / 2 + k * Math.PI / 6;
          var cx = pos[tid].x + f.ringR * Math.cos(ang);
          var cy = pos[tid].y + f.ringR * Math.sin(ang);
          var r = dotMin + (qOf(tid, iid) / 1000) * (dotMax - dotMin);
          m.x = cx - r; m.y = cy - r; m.w = 2 * r; m.h = 2 * r; m.r = r; m.cx = cx; m.cy = cy;
        });
      });
      band = { x: 0, y: 0, w: 0, h: 0, rx: 0, opacity: 0 };
      ring = { cx: pos[selTown].x, cy: pos[selTown].y, r: f.ringR + (compact ? 6 : (f.big ? 10 : 8)), opacity: 1 };
      TOWN_IDS.forEach(function (tid) {
        loops.push({ town: tid, strokeWidth: 0, opacity: 0, fillOpacity: 0, stroke: PALETTE.towns[tid], fill: PALETTE.towns[tid] });
        chords.push({ town: tid, strokeWidth: 0, opacity: 0, stroke: PALETTE.towns[tid] });
      });
      note.opacity = 0;
    } else if (view === 'radar') {
      var fr = radarFrame(W, H);
      TOWN_IDS.forEach(function (tid) {
        ITEM_IDS.forEach(function (iid, k) {
          var m = mk(tid, iid);
          var ang = radarAngle(k);
          var rr = fr.R * qOf(tid, iid) / 1000;
          var cx = fr.cx + rr * Math.cos(ang), cy = fr.cy + rr * Math.sin(ang);
          var r = compact ? (tid === selTown ? 3.6 : 2.5) : (tid === selTown ? 4.8 : 3.2);
          m.x = cx - r; m.y = cy - r; m.w = 2 * r; m.h = 2 * r; m.r = r; m.cx = cx; m.cy = cy;
        });
      });
      band = { x: 0, y: 0, w: 0, h: 0, rx: 0, opacity: 0 };
      ring = { cx: 0, cy: 0, r: 0, opacity: 0 };
      TOWN_IDS.forEach(function (tid) {
        var sel = tid === selTown;
        loops.push({
          town: tid, stroke: PALETTE.towns[tid], fill: PALETTE.towns[tid],
          strokeWidth: sel ? (compact ? 2.0 : 2.6) : (compact ? 0.9 : 1.15),
          opacity: sel ? 1 : (state.item ? 0.16 : 0.38),
          fillOpacity: sel ? 0.15 : 0.05
        });
        chords.push({ town: tid, stroke: PALETTE.towns[tid], strokeWidth: 0, opacity: 0 });
      });
      note.opacity = 1;
    } else if (view === 'fall') {
      var ff = fallFrame(W, H);
      ff.rows.forEach(function (row) {
        var tid = row.town;
        var cum = 0;
        ITEM_IDS.forEach(function (iid) {
          var m = mk(tid, iid);
          var cc = cOf(tid, iid);
          var w = (cc / 100) * ff.scale;
          m.x = ff.x0 + (cum / 100) * ff.scale; m.y = row.cy - ff.blockH / 2; m.w = w; m.h = ff.blockH; m.r = 2.5;
          m.cx = m.x + w / 2; m.cy = row.cy;
          cum += cc;
        });
      });
      var selRow = ff.rows.filter(function (r) { return r.town === selTown; })[0];
      band = { x: ff.padL - 6, y: selRow.cy - ff.rowH / 2 + 1, w: ff.plotW + 12, h: ff.rowH - 2, rx: 9, opacity: 1 };
      ring = { cx: 0, cy: 0, r: 0, opacity: 0 };
      TOWN_IDS.forEach(function (tid) {
        loops.push({ town: tid, strokeWidth: 0, opacity: 0, fillOpacity: 0, stroke: PALETTE.towns[tid], fill: PALETTE.towns[tid] });
        chords.push({ town: tid, strokeWidth: 0, opacity: 0, stroke: PALETTE.towns[tid] });
      });
      note.opacity = 0;
    } else if (view === 'chord') {
      var fc = chordFrame(W, H);
      TOWN_IDS.forEach(function (tid) {
        ITEM_IDS.forEach(function (iid, k) {
          var m = mk(tid, iid);
          var p = chordMarkerPos(fc, k, townById[tid].index);
          var r = compact ? (tid === selTown ? 3.2 : 1.9) : (tid === selTown ? 4.0 : 2.6);
          m.x = p.x - r; m.y = p.y - r; m.w = 2 * r; m.h = 2 * r; m.r = r; m.cx = p.x; m.cy = p.y;
        });
      });
      band = { x: 0, y: 0, w: 0, h: 0, rx: 0, opacity: 0 };
      ring = { cx: 0, cy: 0, r: 0, opacity: 0 };
      TOWN_IDS.forEach(function (tid) {
        var sel = tid === selTown;
        var tt = town(tid);
        loops.push({ town: tid, stroke: PALETTE.towns[tid], fill: PALETTE.towns[tid], strokeWidth: 0, opacity: 0, fillOpacity: 0 });
        chords.push({
          town: tid, stroke: PALETTE.towns[tid],
          strokeWidth: (compact ? 1.2 : 1.6) + (tt.gap / 1000) * (compact ? 2.2 : 3.0),
          opacity: sel ? 0.92 : (state.item ? 0.08 : 0.16)
        });
      });
      note.opacity = 1;
    } else {
      var fs = sheetFrame(W, H);
      var shDotMin = compact ? 1.7 : 2.2, shDotMax = compact ? 5.8 : 8.2;
      fs.rows.forEach(function (row) {
        var tid = row.town;
        ITEM_IDS.forEach(function (iid, k) {
          var m = mk(tid, iid);
          var cx = fs.padL + (k + 0.5) * fs.colW;
          var cy = row.cy;
          var r = shDotMin + (qOf(tid, iid) / 1000) * (shDotMax - shDotMin) + (tid === selTown ? (compact ? 0.4 : 0.7) : 0);
          m.x = cx - r; m.y = cy - r; m.w = 2 * r; m.h = 2 * r; m.r = r; m.cx = cx; m.cy = cy;
        });
      });
      var sRow = fs.rows.filter(function (r) { return r.town === selTown; })[0];
      band = { x: fs.padL - 6, y: sRow.cy - fs.rowH / 2 + 1, w: fs.plotW + 12, h: fs.rowH - 2, rx: 8, opacity: 1 };
      ring = { cx: 0, cy: 0, r: 0, opacity: 0 };
      TOWN_IDS.forEach(function (tid) {
        loops.push({ town: tid, strokeWidth: 0, opacity: 0, fillOpacity: 0, stroke: PALETTE.towns[tid], fill: PALETTE.towns[tid] });
        chords.push({ town: tid, strokeWidth: 0, opacity: 0, stroke: PALETTE.towns[tid] });
      });
      note.opacity = 0;
    }
    return { view: view, state: state, W: W, H: H, compact: compact, markers: markers, band: band, ring: ring, loops: loops, chords: chords, note: note, statics: statics };
  }

  // -------------------------------------------------------------------------
  // 描述树 → DOM / SVG 字符串
  // -------------------------------------------------------------------------
  function el(tag, attrs, text) { return { tag: tag, attrs: attrs || {}, text: text }; }
  function g(attrs, children) { return { tag: 'g', attrs: attrs || {}, children: children || [] }; }
  function descToSVG(d) {
    var a = '';
    for (var k in d.attrs) {
      if (Object.prototype.hasOwnProperty.call(d.attrs, k) && d.attrs[k] !== null && d.attrs[k] !== undefined) {
        a += ' ' + k + '="' + esc(typeof d.attrs[k] === 'number' ? String(Math.round(d.attrs[k] * 1000) / 1000) : d.attrs[k]) + '"';
      }
    }
    if (d.children) return '<' + d.tag + a + '>' + d.children.map(descToSVG).join('') + '</' + d.tag + '>';
    if (d.text !== undefined && d.text !== null) return '<' + d.tag + a + '>' + esc(d.text) + '</' + d.tag + '>';
    return '<' + d.tag + a + '/>';
  }
  function createNode(d) {
    var node = document.createElementNS('http://www.w3.org/2000/svg', d.tag);
    for (var k in d.attrs) {
      if (Object.prototype.hasOwnProperty.call(d.attrs, k) && d.attrs[k] !== null && d.attrs[k] !== undefined) node.setAttribute(k, String(d.attrs[k]));
    }
    if (d.text !== undefined && d.text !== null) node.textContent = d.text;
    if (d.children) d.children.forEach(function (c) { node.appendChild(createNode(c)); });
    return node;
  }

  // 连线路径：由当前标记中心重建（过渡中每帧调用）
  function loopD(tid, centers) {
    var pts = ITEM_IDS.map(function (iid) { return centers[tid + '-' + iid]; });
    var d = '';
    pts.forEach(function (p, i) { d += (i === 0 ? 'M ' : 'L ') + f2(p.x) + ' ' + f2(p.y) + ' '; });
    return d + 'Z';
  }
  function chordD(tid, centers, W, H) {
    var tt = town(tid);
    var p1 = centers[tid + '-' + tt.long], p2 = centers[tid + '-' + tt.short];
    var cx = W / 2, cy = H / 2, f = 0.18;
    var c1x = cx + (p1.x - cx) * f, c1y = cy + (p1.y - cy) * f;
    var c2x = cx + (p2.x - cx) * f, c2y = cy + (p2.y - cy) * f;
    return 'M ' + f2(p1.x) + ' ' + f2(p1.y) + ' C ' + f2(c1x) + ' ' + f2(c1y) + ' ' + f2(c2x) + ' ' + f2(c2y) + ' ' + f2(p2.x) + ' ' + f2(p2.y);
  }

  // -------------------------------------------------------------------------
  // 静态层描述（数据 + 尺寸决定；不随状态变化；选中态由 app 改标签颜色）
  // -------------------------------------------------------------------------
  function textAt(x, y, str, attrs) {
    var a = { x: x, y: y };
    for (var k in attrs) a[k] = attrs[k];
    return el('text', a, str);
  }
  function numText(x, y, str, attrs) {
    var a = { x: x, y: y, 'font-family': FONT_NUM };
    for (var k in attrs) a[k] = attrs[k];
    return el('text', a, str);
  }

  function staticDescriptors(view, W, H) {
    var compact = W < 700;
    var out = [];

    if (view === 'map') {
      var f = mapFrame(W, H);
      var pos = {};
      TOWNS.forEach(function (t) { pos[t.id] = mapPos(t, f); });
      // 地区底
      out.push(el('rect', { x: f.padL - 14, y: f.padT - 6, width: f.plotW + 28, height: H - f.padT - 20, rx: 16, fill: '#FAFBF8', stroke: '#E7ECE8', 'stroke-width': 1 }));
      // 远山（两处软底）
      out.push(el('ellipse', { cx: W * 0.10, cy: H * 0.13, rx: W * 0.12, ry: H * 0.075, fill: '#F0F4EC' }));
      out.push(el('ellipse', { cx: W * 0.88, cy: H * 0.86, rx: W * 0.11, ry: H * 0.07, fill: '#F0F4EC' }));
      // 河流（两条叠描）
      var rx0 = f.padL + f.plotW * 0.02, ry0 = f.padT + f.plotH * 0.60;
      var r1 = 'M ' + f2(rx0) + ' ' + f2(ry0) + ' C ' + f2(f.padL + f.plotW * 0.16) + ' ' + f2(f.padT + f.plotH * 0.50) + ' ' + f2(f.padL + f.plotW * 0.28) + ' ' + f2(f.padT + f.plotH * 0.62) + ' ' + f2(f.padL + f.plotW * 0.44) + ' ' + f2(f.padT + f.plotH * 0.60) +
        ' S ' + f2(f.padL + f.plotW * 0.66) + ' ' + f2(f.padT + f.plotH * 0.68) + ' ' + f2(f.padL + f.plotW * 0.82) + ' ' + f2(f.padT + f.plotH * 0.62) +
        ' S ' + f2(f.padL + f.plotW * 0.95) + ' ' + f2(f.padT + f.plotH * 0.52) + ' ' + f2(f.padL + f.plotW * 0.99) + ' ' + f2(f.padT + f.plotH * 0.46);
      out.push(el('path', { d: r1, fill: 'none', stroke: '#D9E8EA', 'stroke-width': compact ? 9 : (f.big ? 18 : 13), 'stroke-linecap': 'round', opacity: 0.9 }));
      out.push(el('path', { d: r1, fill: 'none', stroke: '#EEF6F7', 'stroke-width': compact ? 4 : (f.big ? 8 : 6), 'stroke-linecap': 'round' }));
      // 乡道（虚线，穿过镇心，被环底遮住）
      function road(ids) {
        var d = '';
        ids.forEach(function (id, i) { var p = pos[id]; d += (i === 0 ? 'M ' : 'L ') + f2(p.x) + ' ' + f2(p.y) + ' '; });
        return d;
      }
      out.push(el('path', { d: road(['s8', 's1', 's2', 's3', 's4']), fill: 'none', stroke: '#DDE4DC', 'stroke-width': f.big ? 2 : 1.4, 'stroke-dasharray': f.big ? '3 6' : '2 5', 'stroke-linejoin': 'round' }));
      out.push(el('path', { d: road(['s7', 's9', 's6', 's5']), fill: 'none', stroke: '#DDE4DC', 'stroke-width': f.big ? 2 : 1.4, 'stroke-dasharray': f.big ? '3 6' : '2 5', 'stroke-linejoin': 'round' }));
      // 环底
      TOWN_IDS.forEach(function (tid) {
        var p = pos[tid];
        out.push(el('circle', { cx: f2(p.x), cy: f2(p.y), r: f.ringR, fill: '#FFFFFF', 'fill-opacity': 0.94, stroke: '#E3EAE4', 'stroke-width': 1 }));
      });
      // 镇名与综合分
      TOWN_IDS.forEach(function (tid) {
        var p = pos[tid], t = town(tid);
        out.push(el('text', {
          x: f2(p.x), y: f2(p.y + f.ringR + (compact ? 19 : (f.big ? 27 : 22))), 'text-anchor': 'middle',
          'font-size': compact ? 10 : (f.big ? 15 : 12.5), 'font-weight': 700, fill: PALETTE.inkSoft,
          'data-testid': 'map-label', 'data-town': tid, 'data-role': 'name'
        }, t.name));
        out.push(el('text', {
          x: f2(p.x), y: f2(p.y + f.ringR + (compact ? 30 : (f.big ? 42 : 35))), 'text-anchor': 'middle',
          'font-size': compact ? 8.5 : (f.big ? 12.5 : 10.5), fill: PALETTE.muted, 'font-family': FONT_NUM,
          'data-testid': 'map-score', 'data-town': tid
        }, fmtScore(t.comp)));
      });
      // 指北针
      var nx = W - (compact ? 26 : 34), ny = compact ? 24 : 30;
      out.push(el('circle', { cx: nx, cy: ny, r: 12, fill: '#FFFFFF', stroke: PALETTE.rule, 'stroke-width': 1 }));
      out.push(el('path', { d: 'M ' + f2(nx - 3.5) + ' ' + f2(ny - 16) + ' L ' + f2(nx) + ' ' + f2(ny - 22) + ' L ' + f2(nx + 3.5) + ' ' + f2(ny - 16), fill: 'none', stroke: PALETTE.inkSoft, 'stroke-width': 1.4, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }));
      out.push(numText(nx, ny + 3.6, 'N', { 'text-anchor': 'middle', 'font-size': 9.5, 'font-weight': 700, fill: PALETTE.inkSoft }));
      // 图例
      var ly = H - 9, lx = 14;
      var lfs = compact ? 9 : (f.big ? 11.5 : 10), lgap = f.big ? 12 : 0;
      out.push(el('circle', { cx: lx + 4, cy: ly - 3.5, r: f.big ? 4.2 : 3.4, fill: PALETTE.pass }));
      out.push(textAt(lx + 12, ly, '达标', { 'font-size': lfs, fill: PALETTE.inkSoft }));
      out.push(el('circle', { cx: lx + (compact ? 46 : 50) + lgap, cy: ly - 3.5, r: f.big ? 4.2 : 3.4, fill: PALETTE.fail }));
      out.push(textAt(lx + (compact ? 54 : 58) + lgap, ly, '未达标', { 'font-size': lfs, fill: PALETTE.inkSoft }));
      out.push(textAt(lx + (compact ? 94 : 104) + lgap * 2, ly, compact ? '圆点越大得分越高' : '圆点越大，相对得分越高（0–100）', { 'font-size': lfs, fill: PALETTE.muted }));
      out.push(textAt(W - 12, ly, compact ? '青梧地区 · 九镇示意' : '青梧地区 · 九镇示意（非真实地理）', { 'font-size': compact ? 8.5 : (f.big ? 10.5 : 9.5), fill: PALETTE.faint, 'text-anchor': 'end' }));
      return out;
    }

    if (view === 'radar') {
      var fr = radarFrame(W, H);
      if (!compact) out.push(textAt(14, 16, '相对得分 0–100（外圈 = 100）', { 'font-size': 10.5, fill: PALETTE.muted }));
      else out.push(textAt(10, 14, '相对得分 0–100', { 'font-size': 9, fill: PALETTE.muted }));
      [20, 40, 60, 80, 100].forEach(function (lv, idx) {
        var pts = [];
        for (var k = 0; k < 12; k += 1) {
          var a = radarAngle(k), rr = fr.R * lv / 100;
          pts.push(f2(fr.cx + rr * Math.cos(a)) + ',' + f2(fr.cy + rr * Math.sin(a)));
        }
        out.push(el('polygon', {
          points: pts.join(' '), fill: 'none',
          stroke: idx === 4 ? PALETTE.rule : PALETTE.ruleSoft, 'stroke-width': 1,
          'data-testid': 'radar-ring', 'data-level': lv
        }));
        out.push(numText(fr.cx - 5, fr.cy - fr.R * lv / 100 + 3, String(lv), { 'text-anchor': 'end', 'font-size': compact ? 8 : 9, fill: PALETTE.faint }));
      });
      for (var k = 0; k < 12; k += 1) {
        var a = radarAngle(k);
        out.push(el('line', {
          x1: f2(fr.cx), y1: f2(fr.cy), x2: f2(fr.cx + fr.R * Math.cos(a)), y2: f2(fr.cy + fr.R * Math.sin(a)),
          stroke: PALETTE.ruleSoft, 'stroke-width': 1
        }));
      }
      ITEM_IDS.forEach(function (iid, k) {
        var ind = item(iid), a = radarAngle(k);
        var cos = Math.cos(a);
        var anchor = cos > 0.15 ? 'start' : (cos < -0.15 ? 'end' : 'middle');
        out.push(el('text', {
          x: f2(fr.cx + fr.labelR * cos), y: f2(fr.cy + fr.labelR * Math.sin(a) + 4), 'text-anchor': anchor,
          'font-size': compact ? 9.5 : 11, fill: PALETTE.inkSoft, 'data-testid': 'radar-axis-label', 'data-item': iid
        }, compact ? ind.short : ind.name));
      });
      return out;
    }

    if (view === 'fall') {
      var ff = fallFrame(W, H);
      // 网格与刻度
      for (var tick = 0; tick <= 100; tick += 20) {
        var tx = ff.x0 + tick * ff.scale;
        out.push(el('line', { x1: f2(tx), y1: f2(ff.padT - 6), x2: f2(tx), y2: f2(ff.padT + ff.plotH), stroke: tick === 0 ? PALETTE.rule : '#EDF1ED', 'stroke-width': 1 }));
        out.push(el('text', { x: f2(tx), y: f2(ff.padT + ff.plotH + (compact ? 13 : 15)), 'text-anchor': 'middle', 'font-size': compact ? 8.5 : 10, fill: PALETTE.faint, 'font-family': FONT_NUM, 'data-testid': 'fall-tick' }, String(tick)));
      }
      out.push(textAt(ff.padL, ff.padT - (compact ? 12 : 12), compact ? '加权贡献累加 → 综合分' : '加权贡献累加 → 综合分（相对得分 0–100）', { 'font-size': compact ? 9.5 : 10.5, fill: PALETTE.muted }));
      if (!compact) {
        var lstart = W - ff.padR - 158;
        DIM_ORDER.forEach(function (d, di) {
          var x0 = lstart + di * 42;
          out.push(el('rect', { x: x0, y: ff.padT - 20, width: 8, height: 8, rx: 2, fill: PALETTE.dims[d] }));
          out.push(textAt(x0 + 12, ff.padT - 12, DIM_NAME[d], { 'font-size': 10, fill: PALETTE.inkSoft }));
        });
      }
      ff.rows.forEach(function (row) {
        var tid = row.town, t = town(tid);
        out.push(el('text', {
          x: ff.padL - 10, y: f2(row.cy - 2), 'text-anchor': 'end', 'font-size': compact ? 10 : 12.5, 'font-weight': 700,
          fill: PALETTE.inkSoft, 'data-testid': 'row-label', 'data-town': tid, 'data-role': 'name'
        }, t.name));
        out.push(el('text', {
          x: ff.padL - 10, y: f2(row.cy + (compact ? 10 : 12)), 'text-anchor': 'end', 'font-size': compact ? 8.5 : 10.5,
          fill: PALETTE.muted, 'font-family': FONT_NUM, 'data-testid': 'row-score', 'data-town': tid, 'data-role': 'comp'
        }, fmtScore(t.comp)));
        var endX = ff.x0 + (t.comp / 10) * ff.scale;
        out.push(el('line', {
          x1: f2(endX), y1: f2(row.cy - ff.blockH / 2 - 5), x2: f2(endX), y2: f2(row.cy + ff.blockH / 2 + 5),
          stroke: PALETTE.inkSoft, 'stroke-width': 1.2, 'data-testid': 'fall-total', 'data-town': tid
        }));
      });
      return out;
    }

    if (view === 'chord') {
      var fc = chordFrame(W, H);
      if (!compact) out.push(textAt(14, 16, '弦 = 长板 → 短板；弦越粗，落差越大', { 'font-size': 10.5, fill: PALETTE.muted }));
      else out.push(textAt(10, 14, '弦 = 长板 → 短板', { 'font-size': 9, fill: PALETTE.muted }));
      ITEM_IDS.forEach(function (iid, k) {
        var ind = item(iid), aa = chordArcAngles(k);
        function pt(deg) {
          var a = deg * Math.PI / 180;
          return { x: fc.cx + fc.Rarc * Math.cos(a), y: fc.cy + fc.Rarc * Math.sin(a) };
        }
        var p0 = pt(aa.a0), p1 = pt(aa.a1);
        out.push(el('path', {
          d: 'M ' + f2(p0.x) + ' ' + f2(p0.y) + ' A ' + f2(fc.Rarc) + ' ' + f2(fc.Rarc) + ' 0 0 1 ' + f2(p1.x) + ' ' + f2(p1.y),
          fill: 'none', stroke: PALETTE.dims[ind.dim], 'stroke-width': compact ? 9 : 12, 'stroke-linecap': 'butt',
          'data-testid': 'chord-arc', 'data-item': iid
        }));
        var a = aa.mid * Math.PI / 180, cos = Math.cos(a);
        var anchor = cos > 0.15 ? 'start' : (cos < -0.15 ? 'end' : 'middle');
        out.push(el('text', {
          x: f2(fc.cx + fc.labelR * cos), y: f2(fc.cy + fc.labelR * Math.sin(a) + 4), 'text-anchor': anchor,
          'font-size': compact ? 9.5 : 11, fill: PALETTE.inkSoft, 'data-testid': 'chord-label', 'data-item': iid
        }, compact ? ind.short : ind.name));
      });
      out.push(el('circle', { cx: f2(fc.cx), cy: f2(fc.cy), r: 2.5, fill: PALETTE.rule }));
      return out;
    }

    // sheet
    var fs = sheetFrame(W, H);
    DIM_ORDER.forEach(function (d, di) {
      out.push(el('text', {
        x: f2(fs.padL + (3 * di + 1.5) * fs.colW), y: compact ? 13 : 17, 'text-anchor': 'middle',
        'font-size': compact ? 9.5 : 11, 'font-weight': 700, fill: PALETTE.dims[d], 'letter-spacing': 1,
        'data-testid': 'sheet-dim', 'data-dim': d
      }, DIM_NAME[d]));
    });
    ITEM_IDS.forEach(function (iid, k) {
      out.push(el('text', {
        x: f2(fs.padL + (k + 0.5) * fs.colW), y: compact ? 33 : 39, 'text-anchor': 'middle',
        'font-size': compact ? 9 : 10.5, fill: PALETTE.inkSoft, 'data-testid': 'sheet-col', 'data-item': iid
      }, item(iid).short));
    });
    out.push(el('line', { x1: f2(fs.padL - 4), y1: f2(fs.padT - 8), x2: f2(W - fs.padR + 4), y2: f2(fs.padT - 8), stroke: PALETTE.rule, 'stroke-width': 1 }));
    [3, 6, 9].forEach(function (n) {
      var x = fs.padL + n * fs.colW;
      out.push(el('line', { x1: f2(x), y1: f2(fs.padT - 8), x2: f2(x), y2: f2(fs.padT + fs.plotH + 2), stroke: PALETTE.ruleSoft, 'stroke-width': 1, 'data-testid': 'sheet-sep' }));
    });
    out.push(textAt(fs.padL - 10, compact ? 33 : 39, compact ? '镇/分' : '镇 / 综合分', { 'text-anchor': 'end', 'font-size': compact ? 8.5 : 10, fill: PALETTE.muted }));
    out.push(textAt(W - 8, compact ? 33 : 39, '达标', { 'text-anchor': 'end', 'font-size': compact ? 8.5 : 10, fill: PALETTE.muted }));
    fs.rows.forEach(function (row) {
      var tid = row.town, t = town(tid);
      out.push(el('text', {
        x: fs.padL - 10, y: f2(row.cy - 2), 'text-anchor': 'end', 'font-size': compact ? 10 : 12.5, 'font-weight': 700,
        fill: PALETTE.inkSoft, 'data-testid': 'row-label', 'data-town': tid, 'data-role': 'name'
      }, t.name));
      out.push(el('text', {
        x: fs.padL - 10, y: f2(row.cy + (compact ? 10 : 12)), 'text-anchor': 'end', 'font-size': compact ? 8.5 : 10.5,
        fill: PALETTE.muted, 'font-family': FONT_NUM, 'data-testid': 'row-score', 'data-town': tid, 'data-role': 'comp'
      }, fmtScore(t.comp)));
      out.push(el('text', {
        x: W - 8, y: f2(row.cy + 4), 'text-anchor': 'end', 'font-size': compact ? 8.5 : 10.5, fill: PALETTE.muted,
        'font-family': FONT_NUM, 'data-testid': 'sheet-count', 'data-town': tid
      }, t.passCount + '/12'));
    });
    return out;
  }

  // -------------------------------------------------------------------------
  // 导出海报（1200×840 自包含 SVG；无脚本 / 图片 / 外链 / foreignObject / url(）
  // -------------------------------------------------------------------------
  var POSTER_W = 1200, POSTER_H = 840, POSTER_OY = 150;

  function roundedPath(x, y, w, h, r) {
    if (w <= 0.01 || h <= 0.01) return '';
    var rr = Math.min(r, w / 2, h / 2);
    if (rr <= 0.01) return 'M ' + f2(x) + ' ' + f2(y) + ' h ' + f2(w) + ' v ' + f2(h) + ' h ' + f2(-w) + ' Z';
    return 'M ' + f2(x + rr) + ' ' + f2(y) +
      ' H ' + f2(x + w - rr) + ' A ' + f2(rr) + ' ' + f2(rr) + ' 0 0 1 ' + f2(x + w) + ' ' + f2(y + rr) +
      ' V ' + f2(y + h - rr) + ' A ' + f2(rr) + ' ' + f2(rr) + ' 0 0 1 ' + f2(x + w - rr) + ' ' + f2(y + h) +
      ' H ' + f2(x + rr) + ' A ' + f2(rr) + ' ' + f2(rr) + ' 0 0 1 ' + f2(x) + ' ' + f2(y + h - rr) +
      ' V ' + f2(y + rr) + ' A ' + f2(rr) + ' ' + f2(rr) + ' 0 0 1 ' + f2(x + rr) + ' ' + f2(y) + ' Z';
  }

  function poster(state) {
    var view = state.view, tid = state.town, iid = state.item || null;
    var vd = VIEW_BY_ID[view], t = town(tid), it = iid ? item(iid) : null;
    var lay = layout(view, state, POSTER_W, 600);
    var centers = {}, cById = {};
    lay.markers.forEach(function (m) { centers[m.key] = { x: m.cx, y: m.cy }; });
    var stat = staticDescriptors(view, POSTER_W, 600);
    var parts = [];
    parts.push('<?xml version="1.0" encoding="UTF-8"?>');
    parts.push('<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="840" viewBox="0 0 1200 840" role="img" aria-labelledby="exp-title exp-desc" data-kind="poster" data-view="' + view + '" data-town="' + tid + '" data-item="' + (iid || '') + '">');
    parts.push('<title id="exp-title">' + esc('九镇体检 · ' + vd.name + ' · ' + t.name + (it ? ' · ' + it.name : '')) + '</title>');
    parts.push('<desc id="exp-desc">' + esc('九镇体检 · 2026 青梧地区宜居指数报告。' + textInsight(view, tid) + ' ' + textHint(view)) + '</desc>');
    parts.push('<rect width="1200" height="840" fill="' + PALETTE.bg + '"/>');
    parts.push('<rect x="24" y="24" width="1152" height="792" rx="22" fill="' + PALETTE.paper + '" stroke="' + PALETTE.rule + '"/>');
    parts.push('<g font-family="' + FONT_BODY + '" fill="' + PALETTE.ink + '">');
    // 页眉
    parts.push('<rect x="56" y="40" width="24" height="4" rx="2" fill="' + PALETTE.accent + '"/>');
    parts.push('<text x="90" y="47" font-size="11.5" letter-spacing="1.4" fill="' + PALETTE.muted + '">' + esc(META.brand + ' · ' + META.brandEn) + '</text>');
    parts.push('<text x="1144" y="47" text-anchor="end" font-size="11" letter-spacing="1" fill="' + PALETTE.muted + '">' + esc(META.edition) + '</text>');
    parts.push('<text x="56" y="94" font-size="38" font-weight="800" fill="' + PALETTE.ink + '">' + esc(META.title) + '</text>');
    parts.push('<text x="230" y="94" font-size="18" fill="' + PALETTE.inkSoft + '">' + esc(META.subtitle) + '</text>');
    parts.push('<text x="1144" y="82" text-anchor="end" font-size="13" font-weight="700" fill="' + PALETTE.ink + '">' + esc('视图 ' + (vd.index + 1) + ' / 5 · ' + vd.name + ' — ' + vd.subtitle) + '</text>');
    parts.push('<text x="1144" y="104" text-anchor="end" font-size="12" fill="' + PALETTE.inkSoft + '">' + esc(t.name + ' · 综合 ' + fmtScore(t.comp) + ' 分（第 ' + t.rank + '）· 达标 ' + t.passCount + '/12' + (it ? ' · 已选指标：' + it.name : '')) + '</text>');
    parts.push('<text x="56" y="130" font-size="11.5" fill="' + PALETTE.muted + '">' + esc('读图：' + HINTS[view]) + '</text>');
    // 图表
    parts.push('<g transform="translate(0,' + POSTER_OY + ')" font-family="' + FONT_BODY + '" fill="' + PALETTE.ink + '" data-testid="poster-chart">');
    parts.push('<g data-testid="static-' + view + '">' + stat.map(descToSVG).join('') + '</g>');
    if (lay.band.opacity > 0.005) {
      parts.push('<rect data-testid="row-band" x="' + f2(lay.band.x) + '" y="' + f2(lay.band.y) + '" width="' + f2(lay.band.w) + '" height="' + f2(lay.band.h) + '" rx="' + lay.band.rx + '" fill="' + PALETTE.blue + '" fill-opacity="0.07" opacity="' + f2(lay.band.opacity) + '"/>');
    }
    lay.loops.forEach(function (lp) {
      if (lp.opacity <= 0.005) return;
      parts.push('<path data-testid="loop" data-town="' + lp.town + '" d="' + loopD(lp.town, centers) + '" fill="' + lp.fill + '" fill-opacity="' + f2(lp.fillOpacity) + '" stroke="' + lp.stroke + '" stroke-width="' + f2(lp.strokeWidth) + '" opacity="' + f2(lp.opacity) + '"/>');
    });
    lay.chords.forEach(function (ch) {
      if (ch.opacity <= 0.005) return;
      parts.push('<path data-testid="chord" data-town="' + ch.town + '" d="' + chordD(ch.town, centers, POSTER_W, 600) + '" fill="none" stroke="' + ch.stroke + '" stroke-width="' + f2(ch.strokeWidth) + '" stroke-linecap="round" opacity="' + f2(ch.opacity) + '"/>');
    });
    if (lay.ring.opacity > 0.005) {
      parts.push('<circle data-testid="focus-ring" cx="' + f2(lay.ring.cx) + '" cy="' + f2(lay.ring.cy) + '" r="' + f2(lay.ring.r) + '" fill="' + PALETTE.accent + '" fill-opacity="0.05" stroke="' + PALETTE.accent + '" stroke-width="1.6" stroke-dasharray="3 4" opacity="' + f2(lay.ring.opacity) + '"/>');
    }
    lay.markers.forEach(function (m) {
      var visible = m.opacity > 0.01 && m.w > 0.05 && m.h > 0.05;
      if (!visible) return;
      parts.push('<path data-testid="export-mark" data-key="' + m.key + '" data-town="' + m.town + '" data-item="' + m.item + '" data-x="' + f2(m.x) + '" data-y="' + f2(m.y) + '" data-w="' + f2(m.w) + '" data-h="' + f2(m.h) + '" data-r="' + f2(m.r) + '" data-opacity="' + f2(m.opacity) + '" data-selected="' + (m.selected ? 'true' : 'false') + '" d="' + roundedPath(m.x, m.y, m.w, m.h, m.r) + '" fill="' + m.fill + '" stroke="' + m.stroke + '" stroke-width="' + f2(m.strokeWidth) + '" opacity="' + f2(m.opacity) + '"/>');
    });
    if (lay.note.opacity > 0.005) {
      parts.push('<circle cx="' + f2(lay.note.x + 4) + '" cy="' + f2(lay.note.y - 4) + '" r="3.5" fill="' + t.color + '"/>');
      parts.push('<text data-testid="focus-note" x="' + f2(lay.note.x + 12) + '" y="' + f2(lay.note.y) + '" font-size="11" fill="' + PALETTE.ink + '">' + esc(lay.note.text) + '</text>');
    }
    parts.push('</g>');
    // 页脚
    parts.push('<line x1="56" y1="762" x2="1144" y2="762" stroke="' + PALETTE.rule + '" stroke-width="1"/>');
    parts.push('<text x="56" y="786" font-size="11.5" fill="' + PALETTE.inkSoft + '">' + esc(textPosterLegend(view)) + '</text>');
    parts.push('<text x="56" y="808" font-size="10.5" fill="' + PALETTE.muted + '">' + esc('数据：' + META.region + ' 2026 宜居体检（虚构合成）· 9 镇 × 12 项 = 108 个读数 · 达标线为虚构口径，不构成真实评价') + '</text>');
    parts.push('<text x="1144" y="808" text-anchor="end" font-size="10.5" fill="' + PALETTE.muted + '">' + esc(META.brand + ' · ClawHunt #12269 出题素材 · MIT（训练 / 评测 / 改写）') + '</text>');
    parts.push('</g>');
    parts.push('</svg>');
    return parts.join('\n') + '\n';
  }

  return {
    PALETTE: PALETTE, FONT_BODY: FONT_BODY, FONT_NUM: FONT_NUM,
    VIEW_IDS: VIEW_IDS, VIEW_BY_ID: VIEW_BY_ID, HINTS: HINTS, DIM_ORDER: DIM_ORDER, DIM_NAME: DIM_NAME,
    META: META, TOWNS: TOWNS, INDS: INDS, model: model,
    town: town, item: item, rowIndex: rowIndex, qOf: qOf, cOf: cOf, rawOf: rawOf, passed: passed,
    fmt: { score: fmtScore, contrib: fmtContrib, raw: fmtRaw, rawText: rawText, meanValue: meanValue, meanText: meanText, targetText: targetText },
    text: {
      kpis: textKpis, town: textTown, item: textItem, insight: textInsight, chartTitle: textChartTitle,
      eyebrow: textEyebrow, subtitle: textSubtitle, hint: textHint, focusNote: textFocusNote,
      live: textLive, tooltip: textTooltip, posterLegend: textPosterLegend
    },
    setCurrentItem: setCurrentItem,
    layout: layout, staticDescriptors: staticDescriptors, loopD: loopD, chordD: chordD,
    roundedPath: roundedPath, poster: poster,
    desc: { el: el, g: g, toSVG: descToSVG, toNode: createNode },
    mapFrame: mapFrame, mapPos: mapPos, radarFrame: radarFrame, chordFrame: chordFrame, fallFrame: fallFrame, sheetFrame: sheetFrame
  };
})();
