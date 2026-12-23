/* ==========================================================
 * app.js —— 选举地图填色（纯前端）
 * 流程：内嵌 GeoJSON → Mercator 投影 → SVG path → 依「得票率 × 政党色阶」填色。
 * 导出 PNG 时改用纯像素区域索引底图逐像素绘图（同 autodrawmap 纯像素做法）。
 * 无任何后端请求，file:// 双击即可运行。
 * ========================================================== */
(function () {
  "use strict";

  var NS = "http://www.w3.org/2000/svg";
  var MAP = null;
  var DEF_RATE = 50;
  var DEF_SCHEME = "kuomintang";
  var UNFILLED = "#c2ccda";   // 未填色底色：比白色明显深，与地图背景可区分

  // 状态：每层各自独立保存填色。key -> {scheme, rate, color}
  var DISTRICT_ERAS = { "2019": "立法委员 2019", "2016": "立法委员 2016", "2008": "立法委员 2008" };
  var DEFAULT_DISTRICT_ERA = "2019";
  var state = {
    scope: "county",            // "county" | "town" | "district"
    scheme: DEF_SCHEME,
    rate: DEF_RATE,
    stopIndex: 0,               // 当前选中的固定色阶档位
    stopRange: "",              // 当前选中档位对应的得票率区间文字
    countyFill: {},             // countyName -> {scheme, rate, color}
    townFill: {},               // "county|town" -> {scheme, rate, color}
    districtEra: DEFAULT_DISTRICT_ERA,
    districtFills: { "2019": {}, "2016": {}, "2008": {} }, // 各年版立委选区填色，切换年份互不影响
    multi: false,               // 多重选取模式
    selection: new Set(),       // 当前选取的 key（按层）
    undoStack: [],
    redoStack: [],
    focusCounty: "",            // 乡镇层聚焦县市
    hoverKey: null
  };

  var CITY_SUFFIX = ["臺北市", "新北市", "桃園市", "臺中市", "臺南市", "高雄市",
    "基隆市", "新竹市", "嘉義市"];

  // 地名版式：由 precompute_labels.py 离线计算（data/label_layouts.js），每个区域给出若干
  // 「断行方案 × 区域内锚点 × 容量 em（地图坐标）」候选；整块文字矩形已离线验证完全落在
  // 自身地块内（最大内切圆圆心为锚点），所以文字不会再跑出区域外。
  // 前端按当前缩放挑「屏幕字号 × 行数偏好」最大者：屏幕字号 = min(max, em × k)；
  // 低于 min（塞不下可读字号）则该区留白，放大后再显现。行数/断行随地块形状变化，
  // 不再强制同一行（如 臺中市 可 臺中市 / 臺中·市 / 臺·中·市 三种版式按形状与缩放择优）。
  var LABEL_CFG = {
    county:   { min: 7,   max: 22 },
    town:     { min: 5.5, max: 15 },
    district: { min: 6,   max: 18 }
  };
  var LABEL_LH = 1.15;       // 行距（em），与 precompute_labels.py 的 LH 一致
  // 行数偏好（下标=行数）：同屏幕字号时优先少行/自然断行
  var LABEL_ROW_PREF = [1, 1.0, 0.96, 0.90, 0.85, 0.80, 0.76, 0.72, 0.68];

  // 兜底（无预计算数据时）：沿用「重心锚点 + 语义断行 + bbox 估容量」。
  function wrapLabelLines(name, scope) {
    if (scope !== "district") return [name];
    var m = /^(.+?)(第.+)$/.exec(name);
    if (m) return [m[1], m[2]];
    var m2 = /^(.+?)(選舉區)$/.exec(name);
    if (m2) return [m2[1], m2[2]];
    return [name];
  }
  function fallbackLabelOptions(name, scope, ref) {
    var lines = wrapLabelLines(name, scope);
    var maxLen = 0;
    lines.forEach(function (ln) { maxLen = Math.max(maxLen, Array.from(ln).length); });
    var bw = ref.bbox.x1 - ref.bbox.x0, bh = ref.bbox.y1 - ref.bbox.y0, rows = lines.length;
    var em = Math.min((bw * 0.86) / maxLen, (bh * 0.5) / (rows * LABEL_LH));
    if (!(em > 0)) em = 1;
    return [{
      lines: lines, em: em, x: ref.lp[0], y: ref.lp[1],
      w: maxLen, h: rows * LABEL_LH,
      pref: LABEL_ROW_PREF[Math.min(rows, LABEL_ROW_PREF.length - 1)]
    }];
  }
  function pickLabelOption(opts, k, cfg) {
    var best = opts[0], bestScore = -1;
    for (var i = 0; i < opts.length; i++) {
      var o = opts[i];
      var px = Math.min(cfg.max, o.em * k);
      var score = px * (o.pref || 1) * (o.c == null ? 1 : o.c) - i * 1e-4;
      if (score > bestScore) { bestScore = score; best = o; }
    }
    return best;
  }
  // 把选中版式画进 <text>：逐行 <tspan>，行距用 em 单位 dy（随字号自动缩放），
  // 块中心对齐锚点；+0.35em 是 CJK 字形基线相对行中心的偏移。
  // 每个地名是「白描边层 + 字面层」两个重叠的 <text>：描边层整体先画、字面层后画，
  // 这样某一行的白色描边绝不会盖到另一行的字（单 <text> 多 tspan 时后一行描边会压前一行字），
  // 也不会把两行糊成一整块白板。
  function writeLabelSpans(tx, opt) {
    tx.setAttribute("x", opt.x.toFixed(2));
    tx.setAttribute("y", opt.y.toFixed(2));
    while (tx.firstChild) tx.removeChild(tx.firstChild);
    var lines = opt.lines, rows = lines.length;
    var firstDy = -((rows - 1) / 2) * LABEL_LH + 0.35;
    for (var i = 0; i < rows; i++) {
      var sp = svgEl("tspan", {
        x: opt.x.toFixed(2),
        dy: (i === 0 ? firstDy : LABEL_LH).toFixed(3) + "em"
      });
      sp.textContent = lines[i];
      tx.appendChild(sp);
    }
  }
  function paintLabel(el, opt) {
    if (el.__opt === opt) return;
    el.__opt = opt;
    writeLabelSpans(el, opt);
    var halo = el.__halo;
    if (halo) { halo.__opt = opt; writeLabelSpans(halo, opt); }
  }
  function setLabelVisibility(el, vis) {
    var v = vis ? "visible" : "hidden";
    el.setAttribute("visibility", v);
    if (el.__halo) el.__halo.setAttribute("visibility", v);
    el.__hidden = !vis;
  }

  // 县市固定展示顺序（聚焦县市下拉框、已填色清单共用）
  var COUNTY_ORDER = [
    "臺北市", "新北市", "臺北縣", "基隆市", "宜蘭縣", "桃園市", "桃園縣",
    "新竹縣", "新竹市", "苗栗縣", "臺中市", "臺中縣", "彰化縣", "南投縣", "雲林縣",
    "嘉義縣", "嘉義市", "臺南市", "臺南縣", "高雄市", "高雄縣",
    "屏東縣", "花蓮縣", "臺東縣", "澎湖縣", "金門縣", "連江縣"
  ];
  function countyRank(name) {
    var i = COUNTY_ORDER.indexOf(name);
    return i < 0 ? COUNTY_ORDER.length : i;
  }
  function countyOfKey(key) {
    var i = key.indexOf("|");
    return i < 0 ? key : key.slice(0, i);
  }

  function $(id) { return document.getElementById(id); }
  function svgEl(tag, attrs) {
    var e = document.createElementNS(NS, tag);
    if (attrs) Object.keys(attrs).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    return e;
  }
  var svg, mapArea, tip;
  var dragMoved = false;

  function toast(msg) {
    var el = $("toast");
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(el._t);
    el._t = setTimeout(function () { el.classList.remove("show"); }, 1900);
  }

  // ---------------- 几何 / 投影 ----------------
  function eachCoord(geom, fn) {
    if (!geom) return;
    var t = geom.type, c = geom.coordinates;
    if (t === "Polygon") c.forEach(function (ring) { ring.forEach(function (p) { fn(p[0], p[1]); }); });
    else if (t === "MultiPolygon") c.forEach(function (poly) { poly.forEach(function (ring) { ring.forEach(function (p) { fn(p[0], p[1]); }); }); });
  }
  function geomRings(geom) {
    var out = [];
    if (!geom) return out;
    if (geom.type === "Polygon") geom.coordinates.forEach(function (r) { out.push(r); });
    else if (geom.type === "MultiPolygon") geom.coordinates.forEach(function (p) { p.forEach(function (r) { out.push(r); }); });
    return out;
  }
  function ringArea(ring) {
    var a = 0, n = ring.length;
    for (var i = 0; i < n; i++) {
      var p1 = ring[i], p2 = ring[(i + 1) % n];
      a += p1[0] * p2[1] - p2[0] * p1[1];
    }
    return Math.abs(a / 2);
  }
  function ringCentroid(ring) {
    var cx = 0, cy = 0, A = 0, n = ring.length;
    for (var i = 0; i < n; i++) {
      var p1 = ring[i], p2 = ring[(i + 1) % n];
      var f = p1[0] * p2[1] - p2[0] * p1[1];
      A += f; cx += (p1[0] + p2[0]) * f; cy += (p1[1] + p2[1]) * f;
    }
    A *= 0.5;
    if (Math.abs(A) < 1e-9) {
      var sx = 0, sy = 0;
      ring.forEach(function (p) { sx += p[0]; sy += p[1]; });
      return [sx / n, sy / n];
    }
    return [cx / (6 * A), cy / (6 * A)];
  }

  function buildMapModel(md, dd, dd2016, ll2016, dd2008, ll2008) {
    var LL = window.LABEL_LAYOUTS || {};
    var townFeats = md.towns || [], countyFeats = md.counties || [];
    var minLon = 1e9, maxLon = -1e9, minLat = 1e9, maxLat = -1e9;
    townFeats.forEach(function (f) {
      eachCoord(f.geometry, function (x, y) {
        if (x < minLon) minLon = x; if (x > maxLon) maxLon = x;
        if (y < minLat) minLat = y; if (y > maxLat) maxLat = y;
      });
    });
    var PI = Math.PI;
    function mx(lng) { return lng * PI / 180; }
    function my(lat) { return Math.log(Math.tan(PI / 4 + lat * PI / 360)); }
    var x0 = mx(minLon), x1 = mx(maxLon), y0 = my(minLat), y1 = my(maxLat);
    var SCALE = 1000.0 / (x1 - x0), viewW = 1000;
    var viewH = Math.round((y1 - y0) * SCALE * 100) / 100;
    function toPx(lng, lat) {
      return [Math.round((mx(lng) - x0) * SCALE * 1000) / 1000,
              Math.round((y1 - my(lat)) * SCALE * 1000) / 1000];
    }
    function convGeom(geom) {
      var rings = geomRings(geom), dParts = [];
      var bbox = { x0: 1e9, y0: 1e9, x1: -1e9, y1: -1e9 };
      var bestRing = null, bestArea = -1;
      rings.forEach(function (ring) {
        var pts = [];
        for (var i = 0; i < ring.length; i++) {
          var p = toPx(ring[i][0], ring[i][1]);
          pts.push(p);
          if (p[0] < bbox.x0) bbox.x0 = p[0]; if (p[0] > bbox.x1) bbox.x1 = p[0];
          if (p[1] < bbox.y0) bbox.y0 = p[1]; if (p[1] > bbox.y1) bbox.y1 = p[1];
        }
        if (pts.length > 1 && Math.abs(pts[0][0] - pts[pts.length - 1][0]) < 1e-9 &&
            Math.abs(pts[0][1] - pts[pts.length - 1][1]) < 1e-9) pts.pop();
        if (pts.length < 3) return;
        var area = ringArea(pts);
        if (area > bestArea) { bestArea = area; bestRing = pts; }
        dParts.push("M" + pts.map(function (q) { return q[0].toFixed(2) + "," + q[1].toFixed(2); }).join("L") + "Z");
      });
      var lp = bestRing ? ringCentroid(bestRing) : [(bbox.x0 + bbox.x1) / 2, (bbox.y0 + bbox.y1) / 2];
      return { d: dParts.join(""), bbox: bbox, lp: lp, area: bestArea };
    }

    var towns = [], townByKey = {}, counties = [], countyByKey = {};
    var townsBuilt = false;
    // 立委选区三版（2019 现行 / 2016 第 9 届五都改制后 / 2008 第 7 届原名）几何与乡镇同源，
    // 落在同一投影范围；各自独立构建路径与标签版式，前端切换年份只换 MAP.districts / districtByKey。
    function buildDistrictSet(feats, layoutMap) {
      var list = [], byKey = {};
      (feats || []).forEach(function (f) {
        var p = (f && f.properties) || {};
        if (!p.key) return;
        var cg = convGeom(f.geometry);
        if (!cg.d) return;
        var d = {
          key: p.key, name: p.name || p.key, county: p.county || "",
          no: p.no || 0, d: cg.d, bbox: cg.bbox, lp: cg.lp, area: cg.area || 0,
          el: null, labelEl: null, lay: (layoutMap || {})[p.key] || null
        };
        list.push(d); byKey[d.key] = d;
      });
      return { districts: list, districtByKey: byKey };
    }
    var districtEras = {
      "2019": buildDistrictSet(dd && dd.districts, LL.district || {}),
      "2016": buildDistrictSet(dd2016 && dd2016.districts, (ll2016 && ll2016.district) || {}),
      "2008": buildDistrictSet(dd2008 && dd2008.districts, (ll2008 && ll2008.district) || {})
    };
    // 乡镇几何懒加载：启动时只构建县市级，第一次切到「乡镇」再投影/拼 path。
    function ensureTowns() {
      if (townsBuilt) return;
      townsBuilt = true;
      townFeats.forEach(function (f) {
        var p = f.properties || {};
        if (!p.county || !p.town) return;
        var cg = convGeom(f.geometry);
        if (!cg.d) return;
        var key = p.county + "|" + p.town;
        var t = { key: key, county: p.county, town: p.town, d: cg.d, bbox: cg.bbox, lp: cg.lp, el: null, labelEl: null, lay: (LL.town || {})[key] || null };
        towns.push(t); townByKey[key] = t;
      });
      towns.forEach(function (t) { if (countyByKey[t.county]) countyByKey[t.county].towns.push(t.key); });
    }
    countyFeats.forEach(function (f) {
      var p = f.properties || {};
      if (!p.county) return;
      var cg = convGeom(f.geometry);
      if (!cg.d) return;
      var c = { key: p.county, name: p.county, d: cg.d, bbox: cg.bbox, lp: cg.lp, el: null, labelEl: null, lay: (LL.county || {})[p.county] || null, towns: [] };
      counties.push(c); countyByKey[c.key] = c;
    });

    // 金門／連江附圖方框（黑色框線，含 2% 內邊距）
    // 依原附圖版面：連江框在上，金門框嵌在連江框右下角並共用右邊、底邊，
    // 避免各算各的邊框造成金門出現內外兩層框線。
    var insetBoxes = [];
    function makeInsetBox(c) {
      var w = c.bbox.x1 - c.bbox.x0, h = c.bbox.y1 - c.bbox.y0;
      var px = w * 0.02, py = h * 0.02;
      return { x: c.bbox.x0 - px, y: c.bbox.y0 - py, w: w + px * 2, h: h + py * 2 };
    }
    var matsuBox = null;
    if (countyByKey["連江縣"]) {
      matsuBox = makeInsetBox(countyByKey["連江縣"]);
      insetBoxes.push({ name: "連江縣", x: matsuBox.x, y: matsuBox.y, w: matsuBox.w, h: matsuBox.h });
    }
    if (countyByKey["金門縣"]) {
      var km = makeInsetBox(countyByKey["金門縣"]);
      if (matsuBox) {
        km.x = matsuBox.x + matsuBox.w - km.w;   // 右邊共邊
        km.y = matsuBox.y + matsuBox.h - km.h;   // 底邊共邊
      }
      insetBoxes.push({ name: "金門縣", x: km.x, y: km.y, w: km.w, h: km.h });
    }

    return {
      version: md.version || "115",
      towns: towns, counties: counties, townByKey: townByKey, countyByKey: countyByKey,
      districts: districtEras["2019"].districts, districtByKey: districtEras["2019"].districtByKey,
      districtEras: districtEras,
      ensureTowns: ensureTowns,
      insetBoxes: insetBoxes,
      viewW: viewW, viewH: viewH, bb: { x0: 0, y0: 0, x1: viewW, y1: viewH },
      geomToPath: function (g) { return convGeom(g).d; }
    };
  }

  // ---------------- 视图（缩放/平移）----------------
  var view = { k: 1, tx: 0, ty: 0, userMoved: false };
  var labelEls = [];          // 缓存地名节点，避免 applyView 每次 querySelectorAll
  var lastLabelK = -1;        // 上次写入字号的缩放系数
  var viewRaf = 0;            // rAF 节流句柄

  function fitView() {
    var W = mapArea.clientWidth || 800, H = mapArea.clientHeight || 600;
    var pad = 24;
    var k = Math.min((W - pad * 2) / MAP.viewW, (H - pad * 2) / MAP.viewH);
    view.k = k;
    view.tx = (W - MAP.viewW * k) / 2;
    view.ty = (H - MAP.viewH * k) / 2;
    view.userMoved = false;
    applyView();
  }
  function applyView() {
    var g = svg.querySelector("#viewport");
    if (g) g.setAttribute("transform", "translate(" + view.tx + "," + view.ty + ") scale(" + view.k + ")");
    // 仅缩放系数 k 变化时才重算字号；平移时不碰任何 label。
    if (view.k === lastLabelK) return;
    lastLabelK = view.k;
    updateLabelSizes();
  }
  // 字号/描边自适应 + 重叠避让：按当前缩放 k 为每个标签选版式（断行+锚点）与字号。
  // 写入的 font-size 是地图坐标字号，屏幕字号 = 写入值 × k；字号/行数/断行随区域形状与缩放自适应，
  // 文字矩形已离线验证落在自身区域内（不会跑出区域外），再按屏幕包围盒做剩余重叠避让。
  function updateLabelSizes() {
    var k = view.k;
    var cfg = LABEL_CFG[state.scope] || LABEL_CFG.county;
    var boxes = [];
    var i, el;
    for (i = 0; i < labelEls.length; i++) {
      el = labelEls[i];
      var haloEl = el.__halo;
      var opts = el.__opts;
      if (!opts || !opts.length) { setLabelVisibility(el, false); continue; }
      var opt = pickLabelOption(opts, k, cfg);
      paintLabel(el, opt);
      var px = Math.min(cfg.max, opt.em * k);
      if (px < cfg.min) { setLabelVisibility(el, false); continue; }
      var fs = (px / k).toFixed(3);
      el.setAttribute("font-size", fs);
      if (haloEl) haloEl.setAttribute("font-size", fs);
      // 白色描边（halo）：只画在底层 haloEl 上（字面层无描边），按屏幕字号定粗细；
      // 内联 style 覆盖样式表（SVG 属性会被 CSS 规则盖掉）。
      var halo = Math.max(0.85, Math.min(1.9, px * 0.11));
      if (haloEl) {
        haloEl.setAttribute("stroke-width", halo.toFixed(2));
        haloEl.style.strokeWidth = halo.toFixed(2) + "px";
      }
      // 屏幕像素包围盒：文字块宽 w×em、高 h×em，居中于锚点；把描边外延算进去
      var cx = view.tx + opt.x * k, cy = view.ty + opt.y * k;
      var halfW = opt.w * px * 0.5 + halo * 0.5;
      var halfH = opt.h * px * 0.5 + halo * 0.5;
      boxes.push({ el: el, size: px, x0: cx - halfW, x1: cx + halfW, y0: cy - halfH, y1: cy + halfH });
    }
    // 重叠避让：大字号优先占据位置，压到已放置标签的隐藏（密集区不互相挤，白描边也不会压到别的地名）
    boxes.sort(function (a, b) { return b.size - a.size; });
    var placed = [];
    for (i = 0; i < boxes.length; i++) {
      var b = boxes[i];
      var hit = false;
      for (var j = 0; j < placed.length; j++) {
        var p = placed[j];
        if (b.x0 < p.x1 && b.x1 > p.x0 && b.y0 < p.y1 && b.y1 > p.y0) { hit = true; break; }
      }
      setLabelVisibility(b.el, !hit);
      if (!hit) placed.push(b);
    }
  }
  function scheduleApplyView() {
    if (viewRaf) return;
    viewRaf = requestAnimationFrame(function () { viewRaf = 0; applyView(); });
  }
  function zoomAt(px, py, f) {
    var k2 = Math.max(0.3, Math.min(14, view.k * f));
    var r = k2 / view.k;
    view.tx = px - (px - view.tx) * r;
    view.ty = py - (py - view.ty) * r;
    view.k = k2; view.userMoved = true; scheduleApplyView();
  }
  function zoomCenter(f) { zoomAt(mapArea.clientWidth / 2, mapArea.clientHeight / 2, f); }
  function refByKey(key) {
    if (state.scope === "county") return MAP.countyByKey[key];
    if (state.scope === "district") return MAP.districtByKey[key];
    return MAP.townByKey[key];
  }
  function zoomToKeys(keys) {
    if (!keys.length) return;
    if (state.scope === "town" && MAP.ensureTowns) MAP.ensureTowns();
    var x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    keys.forEach(function (k) {
      var it = refByKey(k);
      if (!it) return;
      x0 = Math.min(x0, it.bbox.x0); y0 = Math.min(y0, it.bbox.y0);
      x1 = Math.max(x1, it.bbox.x1); y1 = Math.max(y1, it.bbox.y1);
    });
    if (x0 > x1) return;
    var W = mapArea.clientWidth || 800, H = mapArea.clientHeight || 600, pad = 42;
    var k = Math.min((W - pad * 2) / (x1 - x0), (H - pad * 2) / (y1 - y0));
    k = Math.max(0.3, Math.min(14, k));
    view.k = k;
    view.tx = W / 2 - (x0 + x1) / 2 * k;
    view.ty = H / 2 - (y0 + y1) / 2 * k;
    view.userMoved = true; applyView();
  }

  // ---------------- 填色数据访问 ----------------
  // 目前选中的固定色阶档位（色阶离散，不做插值）
  function rateRangeLabel(rate) {
    var r = Number(rate);
    if (!isFinite(r)) return "";
    for (var i = 0; i < MATRIX_COLS.length; i++) {
      var c = MATRIX_COLS[i];
      if (r <= c.max) return c.label;
    }
    return MATRIX_COLS[MATRIX_COLS.length - 1].label;
  }
  function currentStop() {
    var sc = RateColors.getScheme(state.scheme) || RateColors.SCHEMES[0];
    var idx = Math.max(0, Math.min(state.stopIndex, sc.stops.length - 1));
    var r = sc.stops[idx][0];
    return { rate: r, range: state.stopRange || rateRangeLabel(r), color: sc.stops[idx][1].toUpperCase(), index: idx, scheme: state.scheme };
  }
  function districtFillMap() { return state.districtFills[state.districtEra]; }
  function fillMap() {
    if (state.scope === "county") return state.countyFill;
    if (state.scope === "district") return districtFillMap();
    return state.townFill;
  }
  function currentItems() {
    if (state.scope === "county") return MAP.counties.map(function (c) { return { key: c.key, name: c.name, sub: "", ref: c }; });
    if (state.scope === "district") return MAP.districts.map(function (d) { return { key: d.key, name: d.name, sub: d.county, ref: d }; });
    var list = MAP.towns.map(function (t) { return { key: t.key, name: t.town, sub: t.county, ref: t }; });
    if (state.focusCounty) list = list.filter(function (it) { return it.sub === state.focusCounty; });
    return list;
  }
  function displayName(key) {
    if (state.scope === "county") return key;
    var d = state.scope === "district" ? MAP.districtByKey[key] : null;
    if (d) return d.name;
    var i = key.indexOf("|");
    return key.slice(i + 1) + "（" + key.slice(0, i) + "）";
  }

  function snapshotState() {
    return {
      scope: state.scope,
      countyFill: JSON.parse(JSON.stringify(state.countyFill)),
      townFill: JSON.parse(JSON.stringify(state.townFill)),
      districtEra: state.districtEra,
      districtFills: JSON.parse(JSON.stringify(state.districtFills))
    };
  }
  function pushUndo() {
    state.undoStack.push(snapshotState());
    if (state.undoStack.length > 40) state.undoStack.shift();
    state.redoStack = [];
    updateUndoButtons();
  }
  function updateUndoButtons() {
    var u = $("btnUndo"), r = $("btnRedo");
    if (u) u.disabled = !state.undoStack.length;
    if (r) r.disabled = !state.redoStack.length;
  }
  function syncEraButtons() {
    var btns = document.querySelectorAll(".era-btn");
    for (var i = 0; i < btns.length; i++) {
      var on = btns[i].getAttribute("data-era") === state.districtEra;
      btns[i].classList.toggle("active", on);
      btns[i].setAttribute("aria-pressed", on ? "true" : "false");
    }
  }
  function applyDistrictEraToMap(era) {
    var set = MAP && MAP.districtEras ? MAP.districtEras[era] : null;
    if (!set || !set.districts || !set.districts.length) return false;
    MAP.districts = set.districts;
    MAP.districtByKey = set.districtByKey;
    return true;
  }
  function setDistrictEra(era) {
    if (!DISTRICT_ERAS[era] || !MAP || !MAP.districtEras || !MAP.districtEras[era]) {
      syncEraButtons(); return;
    }
    if (era === state.districtEra) { syncEraButtons(); return; }
    if (!applyDistrictEraToMap(era)) {
      toast("立法委员 " + era + " 选区数据未载入");
      syncEraButtons(); return;
    }
    state.districtEra = era;
    state.selection.clear();
    state.hoverKey = null;
    state.undoStack = [];
    state.redoStack = [];
    updateUndoButtons();
    hideTip();
    refreshAll();
    syncEraButtons();
    if (state.scope === "district") toast("已切换：" + DISTRICT_ERAS[era]);
  }
  function applyScopeUI(scope) {
    state.scope = scope;
    state.selection.clear();
    $("scopeCounty").classList.toggle("active", scope === "county");
    $("scopeTown").classList.toggle("active", scope === "town");
    $("scopeDistrict").classList.toggle("active", scope === "district");
    var eraWrap = $("districtEraWrap");
    if (eraWrap) eraWrap.classList.toggle("hidden", scope !== "district");
    // 右侧席次看板与席次配置：仅「立委选区」模式显示
    var showSeat = scope === "district";
    var app = $("app");
    if (app) app.classList.toggle("no-seat", !showSeat);
    ["seatCard", "seatEditorCard"].forEach(function (id) {
      var card = $(id);
      if (!card) return;
      card.classList.toggle("hidden", !showSeat);
      card.style.display = showSeat ? "" : "none";
    });
    var pieWrap = $("pieWrap");
    if (pieWrap) pieWrap.classList.toggle("hidden", scope !== "district");
    updatePieOverlay();
    mapArea.dataset.scope = scope;
    $("focusCounty").disabled = scope !== "town";
    $("focusCounty").style.visibility = scope === "town" ? "visible" : "hidden";
  }
  function restoreSnapshot(s) {
    state.countyFill = s.countyFill; state.townFill = s.townFill;
    if (s.districtFills) {
      state.districtFills = {
        "2019": s.districtFills["2019"] || {},
        "2016": s.districtFills["2016"] || {},
        "2008": s.districtFills["2008"] || {}
      };
    } else if (s.districtFill) {
      state.districtFills = { "2019": {}, "2016": {}, "2008": {} };
      state.districtFills[s.districtEra || DEFAULT_DISTRICT_ERA] = s.districtFill;
    }
    var targetEra = (s.districtEra && MAP.districtEras && MAP.districtEras[s.districtEra])
      ? s.districtEra : state.districtEra;
    if (targetEra !== state.districtEra) state.districtEra = targetEra;
    applyDistrictEraToMap(state.districtEra);
    syncEraButtons();
    state.selection.clear();
    if (s.scope === "town") MAP.ensureTowns();
    if (s.scope && s.scope !== state.scope) {
      applyScopeUI(s.scope);
      view.userMoved = false;
    }
    refreshAll();
    updateUndoButtons();
  }
  function undo() {
    if (!state.undoStack.length) { toast("没有可撤销的步骤"); return; }
    state.redoStack.push(snapshotState());
    if (state.redoStack.length > 40) state.redoStack.shift();
    restoreSnapshot(state.undoStack.pop());
    toast("已撤销一步填色");
  }
  function redo() {
    if (!state.redoStack.length) { toast("没有可重做的步骤"); return; }
    state.undoStack.push(snapshotState());
    if (state.undoStack.length > 40) state.undoStack.shift();
    restoreSnapshot(state.redoStack.pop());
    toast("已重做一步填色");
  }

  // ---------------- 立委模式：右上角藍綠半圓餅圖 ----------------
  // 參考 LegislationYuan/1992-2024District/video 看板配色（藍 #00B0F0 / 綠 #00B050）。
  // 不在各選區上畫圖；只固定在立委地圖右上角顯示一個半圓餅圖，依「目前已填色選區」統計：
  //   藍 = 色系為 國民黨 的選區數、綠 = 色系為 民進黨 的選區數；
  //   半圓左半依藍色占比、右半依綠色占比切分（僅以藍＋綠為分母，其他色系不列入），
  //   圖內顯示藍綠合計席次，下方顯示兩邊百分比與席次（選區數）。
  var PIE = {
    blue: "#00B0F0", green: "#00B050",
    blueInk: "#0072BC", greenInk: "#007140",
    track: "#E4E9F1", ink: "#14213d", sub: "#42506a", muted: "#8490a3",
    w: 200, h: 158,                      // 卡片版式（螢幕與匯出一致，等比縮放）
    cx: 90, baseY: 80, R: 60,            // 半圓餅圖（卡片內圖表座標）
    font: "GenSekiGothic TW, Microsoft JhengHei, PingFang TC, sans-serif"
  };
  function pieStats() {
    var fill = (MAP && MAP.districts) ? districtFillMap() : {};
    var b = 0, g = 0, other = 0, n = 0;
    var dists = (MAP && MAP.districts) || [];
    for (var i = 0; i < dists.length; i++) {
      var rec = fill[dists[i].key];
      if (!rec) continue;
      n++;
      if (rec.scheme === "kuomintang") b++;
      else if (rec.scheme === "dpp") g++;
      else other++;
    }
    var bg = b + g;
    return {
      blue: b, green: g, other: other, filled: n, total: bg,
      bluePct: bg ? b / bg * 100 : 0,
      greenPct: bg ? g / bg * 100 : 0
    };
  }
  function pctText(v) {
    var n = Math.round(v * 10) / 10;
    return (n % 1 === 0 ? n.toFixed(0) : n.toFixed(1)) + "%";
  }
  function piePoint(cx, cy, R, t) {
    var th = Math.PI * (1 - t);
    return [cx + R * Math.cos(th), cy - R * Math.sin(th)];
  }
  function pieWedgePath(cx, cy, R, t0, t1) {
    if (t1 - t0 <= 1e-6) return "";
    var p0 = piePoint(cx, cy, R, t0), p1 = piePoint(cx, cy, R, t1);
    var large = (t1 - t0) > 0.5 ? 1 : 0;
    return "M" + cx.toFixed(2) + "," + cy.toFixed(2) +
      "L" + p0[0].toFixed(2) + "," + p0[1].toFixed(2) +
      "A" + R.toFixed(2) + "," + R.toFixed(2) + " 0 " + large + " 1 " +
      p1[0].toFixed(2) + "," + p1[1].toFixed(2) + "Z";
  }
  function pieBadgeText(st) {
    if (st.total > 0) return "藍綠 " + st.total + " 區";
    if (st.filled > 0) return "已填 " + st.filled + " 區";
    return "未填色";
  }
  function pieAriaLabel(st) {
    var t = "立委選區藍綠比例半圓圖：國民黨 " + st.blue + " 區 " + pctText(st.bluePct) +
      "，民進黨 " + st.green + " 區 " + pctText(st.greenPct);
    if (st.other) t += "（其他色系 " + st.other + " 區不列入比例）";
    return t;
  }
  // 卡片內容（本地座標 200×158；不含外層 <svg>，方便直接嵌入匯出 SVG）
  function pieCardInner(st) {
    var cx = PIE.cx, cy = PIE.baseY, R = PIE.R, t = st.bluePct / 100;
    var o = '<rect x="0.5" y="0.5" width="199" height="157" rx="13" fill="#ffffff" fill-opacity="0.95" stroke="#d7dde7" stroke-width="1"/>';
    o += '<text x="14" y="22" font-size="11" font-weight="800" fill="#7c8798" letter-spacing="0.4">立委 · 藍綠比例</text>';
    o += '<text x="186" y="22" text-anchor="end" font-size="10.5" font-weight="700" fill="' + PIE.sub + '">' + pieBadgeText(st) + '</text>';
    o += '<g transform="translate(10,34)">';
    if (st.total <= 0) {
      o += '<path d="' + pieWedgePath(cx, cy, R, 0, 1) + '" fill="' + PIE.track + '"/>';
      o += '<text x="' + cx + '" y="' + (cy - 14) + '" text-anchor="middle" font-size="23" font-weight="900" fill="' + PIE.muted + '">0</text>';
      o += '<text x="' + cx + '" y="104" text-anchor="middle" font-size="10.5" font-weight="600" fill="' + PIE.muted + '">尚未填入藍／綠選區</text>';
    } else {
      if (t > 0.0005) {
        o += '<path d="' + pieWedgePath(cx, cy, R, 0, t) + '" fill="' + PIE.blue +
             '" stroke="#ffffff" stroke-width="1.5" stroke-linejoin="round"/>';
      }
      if (t < 0.9995) {
        o += '<path d="' + pieWedgePath(cx, cy, R, t, 1) + '" fill="' + PIE.green +
             '" stroke="#ffffff" stroke-width="1.5" stroke-linejoin="round"/>';
      }
      o += '<text x="' + cx + '" y="' + (cy - 12) + '" text-anchor="middle" font-size="24" font-weight="900" fill="' +
           PIE.ink + '" stroke="#ffffff" stroke-width="3" paint-order="stroke" stroke-linejoin="round">' +
           st.total + '<tspan font-size="10.5" font-weight="800" dx="2">席</tspan></text>';
      o += '<text x="4" y="100" text-anchor="start" font-size="11.5" font-weight="800" fill="' + PIE.blueInk + '">藍 ' +
           st.blue + ' 區 · ' + pctText(st.bluePct) + '</text>';
      o += '<text x="176" y="100" text-anchor="end" font-size="11.5" font-weight="800" fill="' + PIE.greenInk + '">綠 ' +
           st.green + ' 區 · ' + pctText(st.greenPct) + '</text>';
    }
    o += '</g>';
    return o;
  }
  function pieCardMarkup(st) {
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 158" role="img" aria-label="' +
      pieAriaLabel(st) + '" font-family="' + PIE.font + '">' + pieCardInner(st) + '</svg>';
  }
  function updatePieOverlay() {
    return; // 蓝绿比例饼图已移除
    var card = $("pieCard");
    if (!card) return;
    var chk = $("chkPies");
    var show = state.scope === "district" && (!chk || chk.checked) && !!MAP;
    card.classList.toggle("hidden", !show);
    if (!show) return;
    card.innerHTML = pieCardMarkup(pieStats());
  }
  // PNG 匯出：用 Canvas 重畫同一張卡片到輸出畫布右上角（尺寸隨輸出寬度等比）
  function drawPieOverlayOnCanvas(canvas, outW, outH) {
    return; // 蓝绿比例饼图已移除
    if (state.scope !== "district") return;
    var chk = $("chkPies");
    if (chk && !chk.checked) return;
    if (!MAP || !outW) return;
    var st = pieStats();
    var ctx = canvas.getContext("2d");
    var s = outW * 0.2 / PIE.w;
    var mg = 12 * s;
    var cx = PIE.cx, cy = PIE.baseY, R = PIE.R;
    ctx.save();
    ctx.translate(outW - PIE.w * s - mg, mg);
    ctx.scale(s, s);
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(0.5, 0.5, 199, 157, 13);
    else ctx.rect(0.5, 0.5, 199, 157);
    ctx.fillStyle = "rgba(255,255,255,0.95)";
    ctx.fill();
    ctx.lineWidth = 1;
    ctx.strokeStyle = "#d7dde7";
    ctx.stroke();
    ctx.textBaseline = "alphabetic";
    ctx.font = "800 11px " + PIE.font;
    ctx.fillStyle = "#7c8798";
    ctx.textAlign = "left";
    ctx.fillText("立委 · 藍綠比例", 14, 22);
    ctx.font = "700 10.5px " + PIE.font;
    ctx.fillStyle = PIE.sub;
    ctx.textAlign = "right";
    ctx.fillText(pieBadgeText(st), 186, 22);
    ctx.translate(10, 34);
    if (st.total <= 0) {
      ctx.beginPath(); ctx.moveTo(cx, cy); ctx.arc(cx, cy, R, Math.PI, 2 * Math.PI, false); ctx.closePath();
      ctx.fillStyle = PIE.track; ctx.fill();
      ctx.textAlign = "center";
      ctx.font = "900 23px " + PIE.font; ctx.fillStyle = PIE.muted;
      ctx.fillText("0", cx, cy - 14);
      ctx.font = "600 10.5px " + PIE.font;
      ctx.fillText("尚未填入藍／綠選區", cx, 104);
    } else {
      var t = st.bluePct / 100;
      function wedge(t0, t1, col) {
        if (t1 - t0 <= 1e-6) return;
        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.arc(cx, cy, R, Math.PI + Math.PI * t0, Math.PI + Math.PI * t1, false);
        ctx.closePath();
        ctx.fillStyle = col;
        ctx.fill();
        if (t1 - t0 < 0.999) {
          ctx.lineWidth = 1.5; ctx.strokeStyle = "#ffffff"; ctx.lineJoin = "round"; ctx.stroke();
        }
      }
      wedge(0, t, PIE.blue);
      wedge(t, 1, PIE.green);
      // 置中「N 席」：以量測寬度定位，與 SVG tspan 版式一致
      var num = String(st.total), unit = "席", ugap = 2;
      ctx.textAlign = "left";
      ctx.font = "900 24px " + PIE.font;
      var wn = ctx.measureText(num).width;
      ctx.font = "800 10.5px " + PIE.font;
      var wu = ctx.measureText(unit).width;
      var ntx = cx - (wn + ugap + wu) / 2;
      ctx.font = "900 24px " + PIE.font;
      ctx.lineWidth = 3; ctx.strokeStyle = "#ffffff"; ctx.lineJoin = "round";
      ctx.strokeText(num, ntx, cy - 12);
      ctx.fillStyle = PIE.ink;
      ctx.fillText(num, ntx, cy - 12);
      ctx.font = "800 10.5px " + PIE.font;
      ctx.fillText(unit, ntx + wn + ugap, cy - 12);
      ctx.textAlign = "left";
      ctx.font = "800 11.5px " + PIE.font;
      ctx.fillStyle = PIE.blueInk;
      ctx.fillText("藍 " + st.blue + " 區 · " + pctText(st.bluePct), 4, 100);
      ctx.textAlign = "right";
      ctx.fillStyle = PIE.greenInk;
      ctx.fillText("綠 " + st.green + " 區 · " + pctText(st.greenPct), 176, 100);
    }
    ctx.restore();
  }

  // ---------------- 席次看板：区域席次实时统计 ----------------
  // 区域立委 73 席：逐区读取当前 era 的填色，未填色计为「未填」灰点；
  // 非区域席次（不分区/原住民）由 seatboard.js 自带可编辑配置。
  function refreshSeatBoard() {
    if (!window.SeatBoard || !MAP) return;
    var fill = (MAP.districts && state.districtFills) ? districtFillMap() : {};
    var seats = MAP.districts.map(function (d) {
      var rec = fill[d.key];
      return { scheme: rec ? rec.scheme : "", label: d.name };
    });
    var eraName = DISTRICT_ERAS[state.districtEra] || "";
    window.SeatBoard.setRegionSeats(seats, eraName);
  }

  // ---------------- 渲染地图 ----------------
  function renderMap() {
    svg.innerHTML = "";
    var vp = svgEl("g", { id: "viewport" });
    svg.appendChild(vp);

    var items = currentItems();
    var fill = fillMap();
    // 先画底色层（未填色浅灰），再画填色；用同一组 path，动态设 fill
    function shapeClass() {
      return state.scope === "county" ? "county-shape"
        : state.scope === "district" ? "district-shape" : "town-shape";
    }
    items.forEach(function (it) {
      var rec = fill[it.key];
      var path = svgEl("path", {
        d: it.ref.d,
        "class": "region " + shapeClass(),
        "data-key": it.key
      });
      path.setAttribute("fill", rec ? rec.color : UNFILLED);
      it.ref.el = path;
      vp.appendChild(path);
    });

    // 金門／連江附圖方框（黑色）
    if (MAP.insetBoxes && MAP.insetBoxes.length) {
      var shownCounty = {};
      if (state.scope === "county") MAP.insetBoxes.forEach(function (b) { shownCounty[b.name] = true; });
      else items.forEach(function (it) { shownCounty[it.sub] = true; });
      var boxG = svgEl("g", { id: "insetBoxes", "pointer-events": "none" });
      MAP.insetBoxes.forEach(function (b) {
        if (!shownCounty[b.name]) return;
        boxG.appendChild(svgEl("rect", {
          x: b.x.toFixed(2), y: b.y.toFixed(2),
          width: b.w.toFixed(2), height: b.h.toFixed(2),
          "class": "inset-box", fill: "none", stroke: "#000000",
          "stroke-width": "2", "vector-effect": "non-scaling-stroke"
        }));
      });
      vp.appendChild(boxG);
    }

    // 标签层：每个区域 = <g> (白描边层 <text> + 字面层 <text>)，具体断行/字号在 updateLabelSizes 里按缩放定。
    var labels = svgEl("g", { id: "labels", "pointer-events": "none" });
    labelEls = [];
    var lcfg = LABEL_CFG[state.scope] || LABEL_CFG.county;
    items.forEach(function (it) {
      var ref = it.ref;
      var opts = ref.lay && ref.lay.length ? ref.lay : fallbackLabelOptions(it.name, state.scope, ref);
      var o0 = pickLabelOption(opts, view.k, lcfg);
      var g = svgEl("g", { "class": "rlabel-group" });
      var haloTx = svgEl("text", {
        x: o0.x.toFixed(2), y: o0.y.toFixed(2),
        "class": "rlabel rlabel-halo name-label", "aria-hidden": "true"
      });
      var nameTx = svgEl("text", {
        x: o0.x.toFixed(2), y: o0.y.toFixed(2),
        "class": "rlabel rlabel-fill name-label"
      });
      haloTx.__opts = opts; haloTx.__opt = null;
      nameTx.__opts = opts; nameTx.__opt = null; nameTx.__halo = haloTx;
      paintLabel(nameTx, o0);
      g.appendChild(haloTx);
      g.appendChild(nameTx);
      ref.nameEl = g;
      labels.appendChild(g);
      labelEls.push(nameTx);
    });
    vp.appendChild(labels);

    svg.setAttribute("viewBox", "0 0 " + (mapArea.clientWidth || 800) + " " + (mapArea.clientHeight || 600));
    lastLabelK = -1;
    if (!view.userMoved) fitView(); else applyView();
    refreshSelectionStyles();
    refreshLabels();
  }

  function refreshLabels() {
    var showName = $("chkLabels").checked;
    mapArea.classList.toggle("nolabels", !showName);
  }

  function refreshSelectionStyles() {
    currentItems().forEach(function (it) {
      if (!it.ref.el) return;
      var sel = state.selection.has(it.key);
      it.ref.el.classList.toggle("multisel", sel);
    });
  }

  function applyFillToKey(key) {
    var stop = currentStop();
    var rec = { scheme: stop.scheme, rate: stop.rate, range: stop.range, color: stop.color, stop: stop.index };
    fillMap()[key] = rec;
    return rec;
  }

  function onRegionClick(key, e) {
    if (dragMoved) return;
    if (state.multi) {
      if (state.selection.has(key)) state.selection.delete(key); else state.selection.add(key);
      refreshSelectionStyles();
      updateSelCount();
      return;
    }
    var stop = currentStop();
    var old = fillMap()[key];
    if (old && old.scheme === stop.scheme && old.stop === stop.index) return; // 顏色未變，不重複記錄
    pushUndo();
    applyFillToKey(key);
    refreshMapFillAndLabels();
    renderList();
    updateBadges();
    state.hoverKey = null;
    hideTip();
  }
  function onRegionClear(key) {
    if (!fillMap()[key]) return;
    pushUndo();
    delete fillMap()[key];
    state.selection.delete(key);
    refreshMapFillAndLabels();
    refreshSelectionStyles();
    renderList();
    updateSelCount();
    updateBadges();
  }

  function refreshMapFillAndLabels() {
    var fill = fillMap();
    currentItems().forEach(function (it) {
      var rec = fill[it.key];
      if (it.ref.el) it.ref.el.setAttribute("fill", rec ? rec.color : UNFILLED);
    });
    updatePieOverlay();
    refreshSeatBoard();
    refreshJsonPreview();
  }

  function isDark(hex) {
    var c = RateColors.hexToRgb(hex);
    var lum = (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) / 255;
    return lum < 0.55;
  }

  // ---------------- 提示 ----------------
  function showTip(it, e) {
    var fill = fillMap(), rec = fill[it.key];
    var html = "";
    if (state.scope === "county") html = "<b>" + it.name + "</b>";
    else html = "<b>" + it.name + "</b> · " + it.sub;
    if (rec) {
      var sc = RateColors.getScheme(rec.scheme);
      html += "<div style='margin-top:3px'><span class='sw' style='background:" + rec.color + "'></span>" +
        (sc ? sc.short : "") + " " + (rec.range || rec.rate.toFixed(1) + "%") + "</div>";
    } else html += "<div style='margin-top:3px;opacity:.7'>未填色</div>";
    tip.innerHTML = html;
    tip.style.display = "block";
    moveTip(e);
  }
  function moveTip(e) {
    var r = mapArea.getBoundingClientRect();
    var x = e.clientX - r.left + 12, y = e.clientY - r.top + 12;
    if (x + tip.offsetWidth > r.width - 6) x = e.clientX - r.left - tip.offsetWidth - 12;
    tip.style.left = x + "px"; tip.style.top = y + "px";
  }
  function hideTip() { tip.style.display = "none"; }

  // ---------------- 左侧控件：政党 × 得票率 色阶矩阵 ----------------
  // 色階欄位依原始色標每 5% 一檔：第一欄 35% 以下，其後每 5% 一區間，最後一欄 85% 以上。
  var MATRIX_COLS = [
    { label: "35%以下", max: 35, rate: 35 },
    { label: "35–40%", max: 40, rate: 40 },
    { label: "40–45%", max: 45, rate: 45 },
    { label: "45–50%", max: 50, rate: 50 },
    { label: "50–55%", max: 55, rate: 55 },
    { label: "55–60%", max: 60, rate: 60 },
    { label: "60–65%", max: 65, rate: 65 },
    { label: "65–70%", max: 70, rate: 70 },
    { label: "70–75%", max: 75, rate: 75 },
    { label: "75–80%", max: 80, rate: 80 },
    { label: "80–85%", max: 85, rate: 85 },
    { label: "85%以上", max: Infinity, rate: 100 }
  ];

  function renderMatrix() {
    var wrap = $("matrixWrap");
    var table = document.createElement("table");
    table.className = "matrix";
    // 表头
    var thead = document.createElement("thead");
    var hr = document.createElement("tr");
    var h0 = document.createElement("th");
    h0.className = "lbl"; hr.appendChild(h0);
    MATRIX_COLS.forEach(function (col) {
      var th = document.createElement("th");
      th.textContent = col.label;
      hr.appendChild(th);
    });
    thead.appendChild(hr); table.appendChild(thead);
    // 每党一行
    var tbody = document.createElement("tbody");
    RateColors.SCHEMES.forEach(function (sc) {
      var tr = document.createElement("tr");
      tr.dataset.scheme = sc.id;
      if (sc.id === state.scheme) tr.classList.add("active-row");
      var lbl = document.createElement("td");
      lbl.className = "lbl"; lbl.textContent = sc.short; lbl.title = sc.name;
      tr.appendChild(lbl);
      MATRIX_COLS.forEach(function (col) {
        var ns = RateColors.nearestStop(sc.id, col.rate);
        var cell = document.createElement("td");
        var box = document.createElement("div");
        box.className = "mx-cell";
        box.style.background = ns.color;
        box.title = sc.name + " " + col.label + " → " + ns.color;
        var isActive = (sc.id === state.scheme && ns.index === state.stopIndex);
        if (isActive) box.classList.add("active");
        (function (schemeId, stopIdx, rangeLabel) {
          box.addEventListener("click", function () {
            state.scheme = schemeId;
            state.stopIndex = stopIdx;
            state.stopRange = rangeLabel;
            renderMatrix();
            updateBrush();
          });
        })(sc.id, ns.index, col.label);
        cell.appendChild(box); tr.appendChild(cell);
      });
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    wrap.innerHTML = "";
    wrap.appendChild(table);
    $("partyBadge").textContent = (RateColors.getScheme(state.scheme) || {}).short || "";
  }

  function updateBrush() {
    var stop = currentStop();
    state.rate = stop.rate;
    $("rateSwatch").style.background = stop.color;
    $("rateHex").textContent = stop.color;
    $("rateBadge").textContent = stop.range || (stop.rate + "%");
  }

  // ---------------- 清单 ----------------
  function renderList() {
    var fill = fillMap();
    var q = ($("listSearch").value || "").trim();
    var keys = Object.keys(fill).filter(function (k) {
      return !q || displayName(k).indexOf(q) >= 0;
    });
    keys.sort(function (a, b) {
      var ra = countyRank(countyOfKey(a)), rb = countyRank(countyOfKey(b));
      if (ra !== rb) return ra - rb;
      return a.localeCompare(b, "zh");
    });
    var box = $("fillList");
    if (!keys.length) {
      box.innerHTML = "<div class='hint'>" + (q ? "找不到符合的区域。" : "尚无填色，点击地图开始。") + "</div>";
      $("listBadge").textContent = Object.keys(fill).length + " 笔";
      return;
    }
    box.innerHTML = "";
    keys.forEach(function (k) {
      var rec = fill[k];
      var row = document.createElement("div");
      row.className = "fill-item";
      var sw = document.createElement("span");
      sw.className = "sw"; sw.style.background = rec.color;
      var nm = document.createElement("span");
      nm.className = "nm";
      if (state.scope === "town") {
        nm.innerHTML = k.split("|")[1] + "<small> · " + k.split("|")[0] + "</small>";
      } else if (state.scope === "district") {
        nm.textContent = displayName(k);
      } else nm.textContent = k;
      var rate = document.createElement("span");
      rate.className = "rate"; rate.textContent = rec.range || (rec.rate.toFixed(1) + "%");
      var rm = document.createElement("button");
      rm.className = "rm"; rm.textContent = "×"; rm.title = "移除";
      rm.addEventListener("click", function () { onRegionClear(k); });
      row.appendChild(sw); row.appendChild(nm); row.appendChild(rate); row.appendChild(rm);
      box.appendChild(row);
    });
    $("listBadge").textContent = Object.keys(fill).length + " 笔";
  }

  function updateBadges() {
    $("fillBadge").textContent = "已填 " + Object.keys(fillMap()).length + " 区";
    updateSelCount();
  }
  function updateSelCount() {
    $("selCount").textContent = state.selection.size;
    var has = state.selection.size > 0;
    $("btnApplySel").disabled = !has;
    $("btnClearSel").disabled = !has;
  }

  // ---------------- 作用域切换 ----------------
  function setScope(scope) {
    if (scope === state.scope) return;
    if (scope === "town") MAP.ensureTowns();
    applyScopeUI(scope);
    view.userMoved = false;
    refreshAll();
  }

  function buildFocusOptions() {
    var sel = $("focusCounty");
    var current = sel.value;
    sel.innerHTML = '<option value="">全台</option>';
    MAP.counties.slice().sort(function (a, b) {
      var ra = countyRank(a.name), rb = countyRank(b.name);
      if (ra !== rb) return ra - rb;
      return a.name.localeCompare(b.name, "zh");
    }).forEach(function (c) {
      var o = document.createElement("option");
      o.value = c.name; o.textContent = c.name;
      sel.appendChild(o);
    });
    sel.value = current || "";
  }

  // ---------------- 批次操作 ----------------
  function applyAllSame() {
    pushUndo();
    var stop = currentStop();
    var keys = MAP.counties.map(function (c) { return c.key; });
    if (state.scope === "town") keys = MAP.towns.map(function (t) { return t.key; });
    if (state.scope === "district") keys = MAP.districts.map(function (d) { return d.key; });
    keys.forEach(function (k) {
      fillMap()[k] = { scheme: stop.scheme, rate: stop.rate, range: stop.range, color: stop.color, stop: stop.index };
    });
    refreshMapFillAndLabels(); renderList(); updateBadges();
    toast("已对 " + keys.length + " 个区域套用 " + (stop.range || stop.rate + "%") + " 固定色");
  }
  function applyToSelection() {
    if (!state.selection.size) return;
    pushUndo();
    var arr = Array.from(state.selection);
    arr.forEach(function (k) { applyFillToKey(k); });
    state.selection.clear();
    refreshSelectionStyles();
    refreshMapFillAndLabels(); renderList(); updateBadges(); updateSelCount();
    toast("已填色 " + arr.length + " 个区域");
  }
  function clearSelection() {
    state.selection.clear();
    refreshSelectionStyles(); updateSelCount();
  }

  // ---------------- 导出 ----------------
  function configJSON() {
    return {
      title: $("outName").value || "选举地图填色",
      basemap: { version: MAP.version, scope: state.scope, focusCounty: state.focusCounty || null },
      scheme: state.scheme,
      districtEra: state.districtEra,
      countyFill: state.countyFill,
      townFill: state.townFill,
      districtFill: districtFillMap(),
      note: "固定色阶填色：每格为色系色阶中的一个固定色；stop 为档位索引，rate 为该档位得票率，range 为对应得票率区间。"
    };
  }
  function download(href, name) {
    var a = document.createElement("a");
    a.href = href; a.download = name;
    document.body.appendChild(a); a.click(); document.body.removeChild(a);
  }
  function safeName() { return ($("outName").value || "选举地图填色").replace(/[\\/:*?"<>|]/g, "_"); }

  function exportJSON() {
    var txt = JSON.stringify(configJSON(), null, 2);
    var blob = new Blob([txt], { type: "application/json;charset=utf-8" });
    var url = URL.createObjectURL(blob);
    download(url, safeName() + ".json");
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
    toast("已导出 JSON");
  }
  function buildStandaloneSVG() {
    // 复制当前 svg，内联背景与字体，内联 viewBox 使用当前视口的自然尺寸
    var clone = svg.cloneNode(true);
    clone.setAttribute("xmlns", NS);
    clone.setAttribute("width", MAP.viewW);
    clone.setAttribute("height", MAP.viewH);
    clone.setAttribute("viewBox", "0 0 " + MAP.viewW + " " + MAP.viewH);
    // 移除缩放变换，导出整图；导出图片不包含地名标签
    var vp = clone.querySelector("#viewport");
    if (vp) vp.removeAttribute("transform");
    var lblGroup = clone.querySelector("#labels");
    if (lblGroup && lblGroup.parentNode) lblGroup.parentNode.removeChild(lblGroup);
    // 蓝绿比例饼图已移除（不再输出到 SVG）
    var style = document.createElementNS(NS, "style");
    style.textContent =
      ".region{stroke:#fff;stroke-width:0.8}" +
      "path.county-shape{stroke:#fff;stroke-width:2}" +
      "path.town-shape{stroke:#fff;stroke-width:1.5}" +
      "path.district-shape{stroke:#fff;stroke-width:1.5}" +
      ".inset-box{fill:none;stroke:#000;stroke-width:2}" +
      ".multisel{stroke:#14213d!important;stroke-width:2;stroke-dasharray:4 2}";
    clone.insertBefore(style, clone.firstChild);
    var bg = svgEl("rect", { x: 0, y: 0, width: MAP.viewW, height: MAP.viewH, fill: "#ffffff" });
    clone.insertBefore(bg, style.nextSibling);
    return new XMLSerializer().serializeToString(clone);
  }
  function exportSVG() {
    var s = buildStandaloneSVG();
    var blob = new Blob([s], { type: "image/svg+xml;charset=utf-8" });
    var url = URL.createObjectURL(blob);
    download(url, safeName() + ".svg");
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
    toast("已导出 SVG");
  }

  // 纯像素导出（同 autodrawmap/raster.py 的做法）：
  // 按瓦片读取区域 ID 索引图，按当前填色逐像素写 ImageData，
  // 再按「导出比例尺」把瓦片拼到目标分辨率画布（长边最高 5500px）。
  // 乡镇层聚焦某个县市时，按需懒加载该县市单独的高精度底图（长边 5500px），
  // 导出的就是该县市的独立地图。
  function currentExportScale() {
    var el = $("exportScale");
    var v = el ? parseFloat(el.value) : 5500;
    if (!isFinite(v)) v = 5500;
    return Math.max(600, Math.min(5500, v));
  }
  var countyPixelPromises = {};
  function loadCountyPixel(name) {
    if (window.PIXEL_COUNTIES && window.PIXEL_COUNTIES[name]) {
      return Promise.resolve(window.PIXEL_COUNTIES[name]);
    }
    if (countyPixelPromises[name]) return countyPixelPromises[name];
    var px = window.MAPDATA && window.MAPDATA.pixel;
    var rel = px && px.countyFiles ? px.countyFiles[name] : null;
    if (!rel) return Promise.reject(new Error("缺少该县市的像素底图"));
    countyPixelPromises[name] = new Promise(function (resolve, reject) {
      var s = document.createElement("script");
      s.src = rel;
      s.onload = function () {
        var ds = window.PIXEL_COUNTIES && window.PIXEL_COUNTIES[name];
        if (ds) resolve(ds); else reject(new Error("县市像素底图载入失败"));
      };
      s.onerror = function () { reject(new Error("县市像素底图载入失败")); };
      document.head.appendChild(s);
    });
    return countyPixelPromises[name];
  }
  function packAbgr(hex) {
    var c = RateColors.hexToRgb(hex);
    return (0xFF000000 | (c[2] << 16) | (c[1] << 8) | c[0]) >>> 0;
  }
  function loadTileData(tile) {
    return new Promise(function (resolve, reject) {
      var img = new Image();
      img.onload = function () {
        var w = tile.w, h = tile.h;
        var c = document.createElement("canvas");
        c.width = w; c.height = h;
        var cx = c.getContext("2d", { willReadFrequently: true });
        cx.drawImage(img, 0, 0);
        var data;
        try { data = cx.getImageData(0, 0, w, h).data; }
        catch (err) { reject(err); return; }
        var n = w * h;
        var ids = new Uint16Array(n), black = new Uint8Array(n);
        for (var i = 0, j = 0; i < n; i++, j += 4) {
          ids[i] = data[j] | (data[j + 1] << 8);
          if (data[j + 2] > 127) black[i] = 1;
        }
        resolve({ ids: ids, black: black });
      };
      img.onerror = function () { reject(new Error("纯像素底图瓦片解码失败")); };
      img.src = tile.png;
    });
  }
  function composePixelCanvas(ds, fill, targetLong) {
    var srcW = ds.w, srcH = ds.h;
    var nativeLong = Math.max(srcW, srcH);
    var f = Math.min(1, targetLong / nativeLong);
    var outW = Math.max(1, Math.round(srcW * f));
    var outH = Math.max(1, Math.round(srcH * f));
    var keys = ds.keys || [];
    var pal = new Uint32Array(keys.length + 1);
    pal[0] = 0xFFFFFFFF;  // 背景 / 白色边界线
    for (var i = 0; i < keys.length; i++) {
      var rec = fill[keys[i]];
      pal[i + 1] = packAbgr(rec ? rec.color : UNFILLED);
    }
    var out = document.createElement("canvas");
    out.width = outW; out.height = outH;
    var outCtx = out.getContext("2d");
    outCtx.imageSmoothingEnabled = false;
    var fx = outW / srcW, fy = outH / srcH;
    var chain = Promise.resolve();
    (ds.tiles || []).forEach(function (tile) {
      chain = chain.then(function () {
        return loadTileData(tile).then(function (td) {
          var tc = document.createElement("canvas");
          tc.width = tile.w; tc.height = tile.h;
          var tctx = tc.getContext("2d");
          var imgData = tctx.createImageData(tile.w, tile.h);
          var words = new Uint32Array(imgData.data.buffer);
          var ids = td.ids, black = td.black, n = tile.w * tile.h;
          for (var k = 0; k < n; k++) {
            words[k] = black[k] ? 0xFF000000 : pal[ids[k]];
          }
          tctx.putImageData(imgData, 0, 0);
          var dx0 = Math.round(tile.x * fx);
          var dy0 = Math.round(tile.y * fy);
          var dx1 = Math.round((tile.x + tile.w) * fx);
          var dy1 = Math.round((tile.y + tile.h) * fy);
          if (dx1 > dx0 && dy1 > dy0) {
            outCtx.drawImage(tc, dx0, dy0, dx1 - dx0, dy1 - dy0);
          }
          tc.width = 0; tc.height = 0;
        });
      });
    });
    return chain.then(function () { return { canvas: out, w: outW, h: outH }; });
  }
  function renderPixelMap(scope) {
    var px = window.MAPDATA && window.MAPDATA.pixel;
    var target = currentExportScale();
    if (scope === "district") {
      var era = state.districtEra;
      var dp = era === "2016" ? window.DISTRICT_PIXELS_2016
        : era === "2008" ? window.DISTRICT_PIXELS_2008
        : window.DISTRICT_PIXELS;
      if (!dp) return Promise.reject(new Error("缺少立委选区像素底图数据（" + era + "）"));
      return composePixelCanvas(dp, districtFillMap(), target).then(function (res) {
        try { drawPieOverlayOnCanvas(res.canvas, res.w, res.h); } catch (err) {}
        return res;
      });
    }
    if (!px) return Promise.reject(new Error("缺少纯像素底图数据"));
    if (scope === "town" && state.focusCounty) {
      return loadCountyPixel(state.focusCounty).then(function (ds) {
        return composePixelCanvas(ds, state.townFill, target);
      });
    }
    var ds = scope === "county"
      ? { w: px.w, h: px.h, keys: px.countyKeys, tiles: px.countyTiles }
      : { w: px.w, h: px.h, keys: px.townKeys, tiles: px.townTiles };
    var fill = scope === "county" ? state.countyFill : state.townFill;
    return composePixelCanvas(ds, fill, target);
  }
  function exportPNG() {
    toast("正在生成 PNG…");
    renderPixelMap(state.scope).then(function (res) {
      res.canvas.toBlob(function (b) {
        if (!b) { toast("PNG 导出失败"); return; }
        var u = URL.createObjectURL(b);
        download(u, safeName() + ".png");
        setTimeout(function () { URL.revokeObjectURL(u); }, 1000);
        toast("已导出 PNG（" + res.w + "×" + res.h + "）");
      }, "image/png");
    }).catch(function (err) {
      toast("PNG 导出失败：" + (err && err.message ? err.message : err));
    });
  }

  // ---------------- 事件绑定 ----------------
  function regionFromEvent(e) {
    var n = e.target;
    while (n && n !== svg) {
      if (n.classList && n.classList.contains("region")) return n;
      n = n.parentNode;
    }
    return null;
  }
  function itemByKey(key) {
    if (state.scope === "county") {
      var c = MAP.countyByKey[key];
      return c ? { key: c.key, name: c.name, sub: "", ref: c } : null;
    }
    if (state.scope === "district") {
      var d = MAP.districtByKey[key];
      return d ? { key: d.key, name: d.name, sub: d.county, ref: d } : null;
    }
    var t = MAP.townByKey[key];
    return t ? { key: t.key, name: t.town, sub: t.county, ref: t } : null;
  }
  function bindEvents() {
    $("scopeCounty").addEventListener("click", function () { setScope("county"); });
    $("scopeTown").addEventListener("click", function () { setScope("town"); });
    $("scopeDistrict").addEventListener("click", function () { setScope("district"); });
    var eraBtns = document.querySelectorAll(".era-btn");
    for (var ei = 0; ei < eraBtns.length; ei++) {
      (function (btn) {
        btn.addEventListener("click", function () { setDistrictEra(btn.getAttribute("data-era")); });
      })(eraBtns[ei]);
    }
    $("chkLabels").addEventListener("change", refreshLabels);
    if ($("chkPies")) $("chkPies").addEventListener("change", updatePieOverlay);
    $("btnUndo").addEventListener("click", undo);
    $("btnRedo").addEventListener("click", redo);
    $("btnClear").addEventListener("click", function () {
      if (!Object.keys(state.countyFill).length && !Object.keys(state.townFill).length &&
          !Object.keys(state.districtFills["2019"]).length &&
          !Object.keys(state.districtFills["2016"]).length &&
          !Object.keys(state.districtFills["2008"]).length) {
        toast("地图尚无填色"); return;
      }
      pushUndo();
      state.countyFill = {}; state.townFill = {};
      state.districtFills = { "2019": {}, "2016": {}, "2008": {} }; state.selection.clear();
      refreshAll(); toast("已清空所有填色");
    });
    $("chkSelectMode").addEventListener("change", function () {
      state.multi = this.checked;
      mapArea.classList.toggle("picking", state.multi);
      if (!state.multi) clearSelection();
    });
    $("btnAllSame").addEventListener("click", applyAllSame);
    $("btnApplySel").addEventListener("click", applyToSelection);
    $("btnClearSel").addEventListener("click", clearSelection);
    $("btnClearAll").addEventListener("click", function () {
      pushUndo(); fillMapClear(); refreshAll(); toast("已清空本层填色");
    });
    $("listSearch").addEventListener("input", renderList);
    $("focusCounty").addEventListener("change", function () {
      state.focusCounty = this.value;
      if (state.scope === "town") MAP.ensureTowns();
      renderMap(); renderList(); updateBadges();
      if (state.focusCounty) {
        var keys = MAP.towns.filter(function (t) { return t.county === state.focusCounty; }).map(function (t) { return t.key; });
        zoomToKeys(keys);
      } else {
        fitView();
      }
    });
    $("btnPng").addEventListener("click", exportPNG);
    $("btnSvg").addEventListener("click", exportSVG);
    $("btnJson").addEventListener("click", exportJSON);
    $("outName").addEventListener("input", refreshJsonPreview);
    $("exportScale").addEventListener("input", function () {
      $("exportScaleVal").textContent = this.value + " px";
    });
    var jd = document.querySelector(".json-details");
    if (jd) jd.addEventListener("toggle", refreshJsonPreview);

    // 地图交互用事件委托（svg 只建一次监听，renderMap 重建 path 不需要重新绑定）
    svg.addEventListener("click", function (e) {
      var p = regionFromEvent(e);
      if (!p) return;
      onRegionClick(p.getAttribute("data-key"), e);
    });
    svg.addEventListener("contextmenu", function (e) {
      var p = regionFromEvent(e);
      if (!p) return;
      e.preventDefault();
      onRegionClear(p.getAttribute("data-key"));
    });
    svg.addEventListener("mousemove", function (e) {
      var p = regionFromEvent(e);
      if (!p) { if (state.hoverKey) { state.hoverKey = null; hideTip(); } return; }
      var key = p.getAttribute("data-key");
      if (state.hoverKey !== key) {
        state.hoverKey = key;
        var it = itemByKey(key);
        if (it) showTip(it, e);
      } else moveTip(e);
    });
    svg.addEventListener("mouseleave", function () {
      state.hoverKey = null;
      hideTip();
    });

    // 缩放 / 平移
    $("zin").addEventListener("click", function () { zoomCenter(1.3); });
    $("zout").addEventListener("click", function () { zoomCenter(1 / 1.3); });
    $("zreset").addEventListener("click", function () {
      if (state.focusCounty && state.scope === "town") {
        var keys = MAP.towns.filter(function (t) { return t.county === state.focusCounty; }).map(function (t) { return t.key; });
        zoomToKeys(keys);
      } else fitView();
    });

    var dragging = false, lx = 0, ly = 0;
    mapArea.addEventListener("mousedown", function (e) {
      if (e.button !== 0) return;
      dragging = true; dragMoved = false; lx = e.clientX; ly = e.clientY;
      mapArea.classList.add("dragging");
    });
    window.addEventListener("mousemove", function (e) {
      if (!dragging) return;
      var dx = e.clientX - lx, dy = e.clientY - ly;
      if (Math.abs(dx) + Math.abs(dy) > 3) {
        if (!dragMoved) { dragMoved = true; view.userMoved = true; hideTip(); }
      }
      view.tx += dx; view.ty += dy; lx = e.clientX; ly = e.clientY;
      scheduleApplyView();
    });
    window.addEventListener("mouseup", function () {
      if (!dragging) return;
      dragging = false; mapArea.classList.remove("dragging");
      if (dragMoved) setTimeout(function () { dragMoved = false; }, 0);
    });
    mapArea.addEventListener("wheel", function (e) {
      e.preventDefault();
      var r = mapArea.getBoundingClientRect();
      zoomAt(e.clientX - r.left, e.clientY - r.top, e.deltaY < 0 ? 1.12 : 1 / 1.12);
    }, { passive: false });

    window.addEventListener("keydown", function (e) {
      var k = e.key.toLowerCase();
      if ((e.ctrlKey || e.metaKey) && k === "z" && !e.shiftKey) { e.preventDefault(); undo(); }
      else if ((e.ctrlKey || e.metaKey) && (k === "y" || (k === "z" && e.shiftKey))) { e.preventDefault(); redo(); }
      if (e.key === "Escape" && state.selection.size) { clearSelection(); }
    });
    window.addEventListener("resize", function () {
      svg.setAttribute("viewBox", "0 0 " + mapArea.clientWidth + " " + mapArea.clientHeight);
      if (!view.userMoved) fitView();
    });
  }
  function fillMapClear() {
    if (state.scope === "county") state.countyFill = {};
    else if (state.scope === "district") state.districtFills[state.districtEra] = {};
    else state.townFill = {};
    state.selection.clear();
  }

  // ---------------- 刷新 ----------------
  function refreshAll() {
    renderMap(); renderList(); updateBadges(); updateSelCount();
    updatePieOverlay();
    refreshSeatBoard();
    refreshJsonPreview();
  }
  function refreshJsonPreview() {
    // 预览折叠时不计算 JSON；展开或数据变化时才刷新
    var jd = document.querySelector(".json-details");
    if (jd && !jd.open) return;
    $("jsonPreview").textContent = JSON.stringify(configJSON(), null, 2);
  }

  // ---------------- 启动 ----------------
  function init() {
    svg = $("svg"); mapArea = $("mapArea"); tip = $("tip");
    if (!window.MAPDATA) {
      $("mapLoading").classList.add("hidden");
      $("mapError").classList.remove("hidden");
      $("mapError").textContent = "地图数据未载入，请确认 data/mapdata.js 存在。";
      return;
    }
    try {
      MAP = buildMapModel(window.MAPDATA, window.DISTRICT_DATA || null,
                          window.DISTRICT_DATA_2016 || null, window.LABEL_LAYOUTS_2016 || null,
                          window.DISTRICT_DATA_2008 || null, window.LABEL_LAYOUTS_2008 || null);
      applyDistrictEraToMap(state.districtEra);
      syncEraButtons();
    } catch (err) {
      $("mapLoading").classList.add("hidden");
      $("mapError").classList.remove("hidden");
      $("mapError").textContent = "地图解析失败：" + err.message;
      return;
    }
    buildFocusOptions();
    $("focusCounty").value = "";
    // 默认选中色系中间档位（约 50% 对应的固定色）
    state.stopIndex = RateColors.nearestStop(DEF_SCHEME, DEF_RATE).index;
    state.stopRange = rateRangeLabel(DEF_RATE);
    renderMatrix(); updateBrush();
    if (window.SeatBoard) window.SeatBoard.init();
    bindEvents();
    refreshAll();
    updateUndoButtons();
    $("mapLoading").classList.add("hidden");
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
