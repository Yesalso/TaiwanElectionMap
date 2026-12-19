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
  var state = {
    scope: "county",            // "county" | "town"
    scheme: DEF_SCHEME,
    rate: DEF_RATE,
    stopIndex: 0,               // 当前选中的固定色阶档位
    stopRange: "",              // 当前选中档位对应的得票率区间文字
    countyFill: {},             // countyName -> {scheme, rate, color}
    townFill: {},               // "county|town" -> {scheme, rate, color}
    multi: false,               // 多重选取模式
    selection: new Set(),       // 当前选取的 key（按层）
    undoStack: [],
    redoStack: [],
    focusCounty: "",            // 乡镇层聚焦县市
    hoverKey: null
  };

  var CITY_SUFFIX = ["臺北市", "新北市", "桃園市", "臺中市", "臺南市", "高雄市",
    "基隆市", "新竹市", "嘉義市"];

  // 县市固定展示顺序（聚焦县市下拉框、已填色清单共用）
  var COUNTY_ORDER = [
    "臺北市", "新北市", "基隆市", "宜蘭縣", "桃園市", "新竹縣", "新竹市", "苗栗縣",
    "臺中市", "彰化縣", "南投縣", "雲林縣", "嘉義縣", "嘉義市", "臺南市", "高雄市",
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

  function buildMapModel(md) {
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
      return { d: dParts.join(""), bbox: bbox, lp: lp };
    }

    var towns = [], townByKey = {}, counties = [], countyByKey = {};
    var townsBuilt = false;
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
        var t = { key: key, county: p.county, town: p.town, d: cg.d, bbox: cg.bbox, lp: cg.lp, el: null, labelEl: null };
        towns.push(t); townByKey[key] = t;
      });
      towns.forEach(function (t) { if (countyByKey[t.county]) countyByKey[t.county].towns.push(t.key); });
    }
    countyFeats.forEach(function (f) {
      var p = f.properties || {};
      if (!p.county) return;
      var cg = convGeom(f.geometry);
      if (!cg.d) return;
      var c = { key: p.county, name: p.county, d: cg.d, bbox: cg.bbox, lp: cg.lp, el: null, labelEl: null, towns: [] };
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
    // 地名反向补偿缩放：仅缩放系数 k 变化时才重算字号；平移时不碰任何 label。
    if (view.k === lastLabelK) return;
    lastLabelK = view.k;
    for (var i = 0; i < labelEls.length; i++) {
      var base = parseFloat(labelEls[i].getAttribute("data-base-fs")) || 8;
      labelEls[i].setAttribute("font-size", (base / view.k).toFixed(3));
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
  function zoomToKeys(keys) {
    if (!keys.length) return;
    if (state.scope === "town" && MAP.ensureTowns) MAP.ensureTowns();
    var x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    keys.forEach(function (k) {
      var it = state.scope === "county" ? MAP.countyByKey[k] : MAP.townByKey[k];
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
  function fillMap() { return state.scope === "county" ? state.countyFill : state.townFill; }
  function currentItems() {
    if (state.scope === "county") return MAP.counties.map(function (c) { return { key: c.key, name: c.name, sub: "", ref: c }; });
    var list = MAP.towns.map(function (t) { return { key: t.key, name: t.town, sub: t.county, ref: t }; });
    if (state.focusCounty) list = list.filter(function (it) { return it.sub === state.focusCounty; });
    return list;
  }
  function displayName(key) {
    if (state.scope === "county") return key;
    var i = key.indexOf("|");
    return key.slice(i + 1) + "（" + key.slice(0, i) + "）";
  }

  function snapshotState() {
    return {
      scope: state.scope,
      countyFill: JSON.parse(JSON.stringify(state.countyFill)),
      townFill: JSON.parse(JSON.stringify(state.townFill))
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
  function applyScopeUI(scope) {
    state.scope = scope;
    state.selection.clear();
    $("scopeCounty").classList.toggle("active", scope === "county");
    $("scopeTown").classList.toggle("active", scope === "town");
    mapArea.dataset.scope = scope;
    $("focusCounty").disabled = scope !== "town";
    $("focusCounty").style.visibility = scope === "town" ? "visible" : "hidden";
  }
  function restoreSnapshot(s) {
    state.countyFill = s.countyFill; state.townFill = s.townFill;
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

  // ---------------- 渲染地图 ----------------
  function renderMap() {
    svg.innerHTML = "";
    var vp = svgEl("g", { id: "viewport" });
    svg.appendChild(vp);

    var items = currentItems();
    var fill = fillMap();
    // 先画底色层（未填色浅灰），再画填色；用同一组 path，动态设 fill
    items.forEach(function (it) {
      var rec = fill[it.key];
      var path = svgEl("path", {
        d: it.ref.d,
        "class": "region " + (state.scope === "county" ? "county-shape" : "town-shape"),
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

    // 标签层
    var labels = svgEl("g", { id: "labels", "pointer-events": "none" });
    labelEls = [];
    items.forEach(function (it) {
      var lp = it.ref.lp;
      var baseFs = state.scope === "county" ? 16 : 9.5;
      var nameTx = svgEl("text", {
        x: lp[0], y: lp[1], "class": "rlabel name-label", "data-base-fs": baseFs
      });
      nameTx.textContent = it.name;
      it.ref.nameEl = nameTx;
      labels.appendChild(nameTx);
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
      countyFill: state.countyFill,
      townFill: state.townFill,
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
    var style = document.createElementNS(NS, "style");
    style.textContent =
      ".region{stroke:#fff;stroke-width:0.8}" +
      "path.county-shape{stroke:#fff;stroke-width:2}" +
      "path.town-shape{stroke:#fff;stroke-width:1.5}" +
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
    if (!px) return Promise.reject(new Error("缺少纯像素底图数据"));
    var target = currentExportScale();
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
    var t = MAP.townByKey[key];
    return t ? { key: t.key, name: t.town, sub: t.county, ref: t } : null;
  }
  function bindEvents() {
    $("scopeCounty").addEventListener("click", function () { setScope("county"); });
    $("scopeTown").addEventListener("click", function () { setScope("town"); });
    $("chkLabels").addEventListener("change", refreshLabels);
    $("btnUndo").addEventListener("click", undo);
    $("btnRedo").addEventListener("click", redo);
    $("btnClear").addEventListener("click", function () {
      if (!Object.keys(state.countyFill).length && !Object.keys(state.townFill).length) { toast("地图尚无填色"); return; }
      pushUndo();
      state.countyFill = {}; state.townFill = {}; state.selection.clear();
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
    if (state.scope === "county") state.countyFill = {}; else state.townFill = {};
    state.selection.clear();
  }

  // ---------------- 刷新 ----------------
  function refreshAll() {
    renderMap(); renderList(); updateBadges(); updateSelCount();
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
      MAP = buildMapModel(window.MAPDATA);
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
    bindEvents();
    refreshAll();
    updateUndoButtons();
    $("mapLoading").classList.add("hidden");
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
