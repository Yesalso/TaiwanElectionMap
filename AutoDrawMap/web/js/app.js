/* ==========================================================
 * AutoDrawMap 交互式选图页面
 * 参考 WebMap 处理方式：
 *   1. 读取 GeoJSON（WGS84 经纬度）→ 前端 Mercator 投影为像素坐标
 *   2. 生成 SVG path（多块多环，fill-rule=evenodd）
 *   3. 支持拖拽平移、滚轮/按钮缩放、悬停提示、搜索定位
 *   4. 点击地图上的县市 / 乡镇直接勾选，和右侧清单、JSON 配置双向同步
 * ========================================================== */
(function () {
  "use strict";

  var API_BASE = location.protocol.indexOf("http") === 0 ? "" : "http://127.0.0.1:8766";
  var REPO = "D:/Windows/TaiwanElection";
  var OUT_DIR = REPO + "/AutoDrawMap/output";
  var PALETTE = REPO + "/LegislationYuan/color.txt";
  var NS = "http://www.w3.org/2000/svg";

  // 底图版本（与 autodrawmap/presets.py 保持一致）
  var BASEMAP_VERSIONS = {
    "115": { path: REPO + "/SHP&JSON/coast115_osm/out/115/VILLAGE_NLSC_1150817_coastOSM_wgs84.shp", encoding: "UTF-8" },
    "111": { path: REPO + "/SHP&JSON/coast115_osm/out/111/VILLAGE_MOI_111_coastOSM_wgs84.shp", encoding: "UTF-8" },
    "108": { path: REPO + "/SHP&JSON/coast115_osm/out/108/VILLAGE_MOI_108_coastOSM_wgs84.shp", encoding: "UTF-8" },
    "106": { path: REPO + "/SHP&JSON/coast115_osm/out/106/VILLAGE_MOI_106_coastOSM_wgs84.shp", encoding: "UTF-8" },
    "2012json": {
      path: REPO + "/Base_JSON/有效/twvillage2012.json", encoding: "UTF-8",
      village_alias: { "臺中市|梧棲區(海)|台中港": ["梧棲區", "草湳里"] }
    }
  };

  // 地图底图使用现行 22 县市（2008 旧县市名由引擎 county_key 自动归并到这些县市）
  var COUNTY_LIST_MODERN = [
    "臺北市", "新北市", "桃園市", "臺中市", "臺南市", "高雄市",
    "基隆市", "新竹市", "嘉義市", "新竹縣", "苗栗縣", "彰化縣",
    "南投縣", "雲林縣", "嘉義縣", "屏東縣", "宜蘭縣", "花蓮縣",
    "臺東縣", "澎湖縣", "金門縣", "連江縣"
  ];

  // 年代预设
  var ERAS = {
    "2008": {
      basemap: "2012json",
      dataGlobs: [REPO + "/LegislationYuan/2008Legislator-at-Large/Data/2008不分区/2008不分区/*.xls"],
      note: "2012 村里界 · 中选会原始表"
    },
    "2012": {
      basemap: "2012json",
      dataGlobs: [REPO + "/LegislationYuan/2012Legislator-at-Large/Data/2012*_得票率.xlsx"],
      note: "2012 村里界 · 22 县市得票率"
    },
    "2016": {
      basemap: "106",
      dataGlobs: [REPO + "/LegislationYuan/2012-2024/data/不分区2016/*.xls"],
      note: "106 村里界 · 2016 不分区表"
    },
    "2020": {
      basemap: "108",
      dataGlobs: [REPO + "/LegislationYuan/2012-2024/data/不分区2020/*.xls"],
      note: "108 村里界 · 2020 不分区表"
    },
    "2024": {
      basemap: "111",
      dataGlobs: [REPO + "/LegislationYuan/2012-2024/data/不分区24/**/*.xlsx"],
      note: "111 村里界 · 2024 不分区表"
    }
  };

  var SHEET_BY_LEVEL = {
    village: "各里彙總",
    township: "各鄉鎮(市、區)彙總",
    county: "縣市彙總"
  };
  var LEVEL_DEFAULT_LINES = {
    village: { village: true, town: true, outer: true },
    township: { village: false, town: true, outer: true },
    county: { village: false, town: false, outer: true }
  };

  function $(id) { return document.getElementById(id); }

  // ---------------- 状态 ----------------
  var scope = "county";                 // county | town
  var selectedCounties = new Set(["新北市"]);
  var allTaiwanMode = false;            // 显式「全台」模式；清空后为 false 且 selectedCounties 为空
  var townSelection = {};               // "县市|乡镇" -> true
  var searchIndex = [];
  var mapRequestSeq = 0;
  var currentSpec = null;
  var currentErrors = [];
  var mergedPreviewCache = {};
  var mergedPreviewToken = 0;

  var MAP = {
    towns: [], counties: [],
    townByKey: {}, countyByKey: {},
    bb: { x0: 0, y0: 0, x1: 1000, y1: 400 },
    viewW: 1000, viewH: 400
  };

  var mapArea = null, svg = null, tip = null;
  var gRoot = null, layers = null;
  var view = { k: 1, tx: 0, ty: 0, userMoved: false };
  var BASE_K = 1;
  var justDragged = false;

  function toast(msg) {
    var el = $("toast");
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(el._t);
    el._t = setTimeout(function () { el.classList.remove("show"); }, 1800);
  }

  // ---------------- 几何 / 投影（参考 WebMap geo.js + map.js） ----------------
  function eachCoord(geom, fn) {
    if (!geom || !geom.coordinates) return;
    if (geom.type === "Polygon") {
      geom.coordinates.forEach(function (ring) {
        ring.forEach(function (p) { fn(p[0], p[1]); });
      });
    } else if (geom.type === "MultiPolygon") {
      geom.coordinates.forEach(function (poly) {
        poly.forEach(function (ring) {
          ring.forEach(function (p) { fn(p[0], p[1]); });
        });
      });
    }
  }

  function geomRings(geom) {
    var out = [];
    if (!geom || !geom.coordinates) return out;
    if (geom.type === "Polygon") {
      geom.coordinates.forEach(function (ring) { out.push(ring); });
    } else if (geom.type === "MultiPolygon") {
      geom.coordinates.forEach(function (poly) {
        poly.forEach(function (ring) { out.push(ring); });
      });
    }
    return out;
  }

  function ringArea(ring) {
    var a = 0, n = ring.length;
    for (var i = 0; i < n; i++) {
      var p1 = ring[i], p2 = ring[(i + 1) % n];
      a += p1[0] * p2[1] - p2[0] * p1[1];
    }
    return Math.abs(a) / 2;
  }

  function ringCentroid(ring) {
    var cx = 0, cy = 0, A = 0, n = ring.length;
    for (var i = 0; i < n; i++) {
      var p1 = ring[i], p2 = ring[(i + 1) % n];
      var cross = p1[0] * p2[1] - p2[0] * p1[1];
      A += cross;
      cx += (p1[0] + p2[0]) * cross;
      cy += (p1[1] + p2[1]) * cross;
    }
    A *= 0.5;
    if (Math.abs(A) < 1e-9) {
      var sx = 0, sy = 0;
      ring.forEach(function (p) { sx += p[0]; sy += p[1]; });
      return n ? [sx / n, sy / n] : [0, 0];
    }
    return [cx / (6 * A), cy / (6 * A)];
  }

  function buildMapModel(townFC, countyFC) {
    var townFeats = (townFC && townFC.features) || [];
    var countyFeats = (countyFC && countyFC.features) || [];

    var minLon = 1e9, maxLon = -1e9, minLat = 1e9, maxLat = -1e9;
    townFeats.forEach(function (f) {
      eachCoord(f.geometry, function (x, y) {
        if (x < minLon) minLon = x;
        if (x > maxLon) maxLon = x;
        if (y < minLat) minLat = y;
        if (y > maxLat) maxLat = y;
      });
    });
    if (minLon > maxLon) throw new Error("地图要素为空");

    var PI = Math.PI;
    function mx(lng) { return lng * PI / 180; }
    function my(lat) { return Math.log(Math.tan(PI / 4 + lat * PI / 360)); }
    var x0 = mx(minLon), x1 = mx(maxLon), y0 = my(minLat), y1 = my(maxLat);
    var SCALE = 1000.0 / (x1 - x0);
    var viewW = 1000;
    var viewH = Math.round((y1 - y0) * SCALE * 100) / 100;

    function toPx(lng, lat) {
      return [
        Math.round((mx(lng) - x0) * SCALE * 1000) / 1000,
        Math.round((y1 - my(lat)) * SCALE * 1000) / 1000
      ];
    }

    function convGeom(geom) {
      var rings = geomRings(geom);
      var dParts = [];
      var bbox = { x0: 1e9, y0: 1e9, x1: -1e9, y1: -1e9 };
      var bestRing = null, bestArea = -1;
      rings.forEach(function (ring) {
        var pts = [];
        for (var i = 0; i < ring.length; i++) {
          var p = toPx(ring[i][0], ring[i][1]);
          pts.push(p);
          if (p[0] < bbox.x0) bbox.x0 = p[0];
          if (p[0] > bbox.x1) bbox.x1 = p[0];
          if (p[1] < bbox.y0) bbox.y0 = p[1];
          if (p[1] > bbox.y1) bbox.y1 = p[1];
        }
        if (pts.length > 1 &&
            Math.abs(pts[0][0] - pts[pts.length - 1][0]) < 1e-9 &&
            Math.abs(pts[0][1] - pts[pts.length - 1][1]) < 1e-9) {
          pts.pop();
        }
        if (pts.length < 3) return;
        var area = ringArea(pts);
        if (area > bestArea) { bestArea = area; bestRing = pts; }
        dParts.push("M" + pts.map(function (q) {
          return q[0].toFixed(3) + "," + q[1].toFixed(3);
        }).join("L") + "Z");
      });
      var lp = bestRing ? ringCentroid(bestRing)
        : [(bbox.x0 + bbox.x1) / 2, (bbox.y0 + bbox.y1) / 2];
      return { d: dParts.join(""), bbox: bbox, lp: lp };
    }

    var towns = [], townByKey = {};
    townFeats.forEach(function (f) {
      var p = f.properties || {};
      if (!p.county || !p.town) return;
      var cg = convGeom(f.geometry);
      if (!cg.d) return;
      var key = p.county + "|" + p.town;
      var t = {
        key: key, county: p.county, town: p.town,
        d: cg.d, bbox: cg.bbox, lp: cg.lp, el: null
      };
      towns.push(t);
      townByKey[key] = t;
    });

    var counties = [], countyByKey = {};
    countyFeats.forEach(function (f) {
      var p = f.properties || {};
      if (!p.county) return;
      var cg = convGeom(f.geometry);
      if (!cg.d) return;
      var c = {
        key: p.county, name: p.county, d: cg.d,
        bbox: cg.bbox, lp: cg.lp, towns: [], el: null
      };
      counties.push(c);
      countyByKey[c.key] = c;
    });
    // 如果后端没有返回县市轮廓，则用乡镇 path 兜底合并
    towns.forEach(function (t) {
      var c = countyByKey[t.county];
      if (!c) {
        c = {
          key: t.county, name: t.county, d: t.d, bbox: t.bbox, lp: t.lp,
          towns: [], el: null
        };
        counties.push(c);
        countyByKey[c.key] = c;
      } else if (!c.d) {
        c.d = t.d;
      }
      c.towns.push(t.key);
    });
    counties.forEach(function (c) {
      c.towns.sort();
    });

    MAP = {
      towns: towns, counties: counties,
      townByKey: townByKey, countyByKey: countyByKey,
      bb: { x0: 0, y0: 0, x1: viewW, y1: viewH },
      viewW: viewW, viewH: viewH
    };
    MAP.geomToPath = function (geom) { return convGeom(geom).d; };
  }

  // ---------------- SVG 渲染 ----------------
  function makeEl(tag, attrs) {
    var e = document.createElementNS(NS, tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    }
    return e;
  }

  function renderMapSkeleton() {
    svg.innerHTML = "";
    tip.style.display = "none";
    gRoot = makeEl("g", { id: "vp" });
    svg.appendChild(gRoot);

    layers = {
      gCountyFill: makeEl("g", { id: "countyFill" }),
      gTownFill: makeEl("g", { id: "townFill" }),
      gCountyLines: makeEl("g", { id: "countyLines" }),
      gLabels: makeEl("g", { id: "labels" })
    };
    gRoot.appendChild(layers.gCountyFill);
    gRoot.appendChild(layers.gTownFill);
    gRoot.appendChild(layers.gCountyLines);
    gRoot.appendChild(layers.gLabels);

    // 县市填色层（县市选择模式点击用）
    MAP.counties.forEach(function (c) {
      var p = makeEl("path", {
        d: c.d, "fill-rule": "evenodd", "class": "region county-shape"
      });
      p.dataset.key = c.key;
      p.dataset.w = "1.4";
      p.addEventListener("mouseenter", function (e) { showTip(c, "county", e); });
      p.addEventListener("mousemove", moveTip);
      p.addEventListener("mouseleave", hideTip);
      p.addEventListener("click", function () {
        if (!justDragged) selectCounty(c.key);
      });
      p.addEventListener("contextmenu", function (e) {
        e.preventDefault();
        if (!justDragged) deselectCounty(c.key);
      });
      layers.gCountyFill.appendChild(p);
      c.el = p;
    });

    // 乡镇填色层（乡镇打印区域模式点击用）
    MAP.towns.forEach(function (t) {
      var p = makeEl("path", {
        d: t.d, "fill-rule": "evenodd", "class": "region town-shape"
      });
      p.dataset.key = t.key;
      p.dataset.w = "1.0";
      p.addEventListener("mouseenter", function (e) { showTip(t, "town", e); });
      p.addEventListener("mousemove", moveTip);
      p.addEventListener("mouseleave", hideTip);
      p.addEventListener("click", function () {
        if (!justDragged) selectTown(t.key);
      });
      p.addEventListener("contextmenu", function (e) {
        e.preventDefault();
        if (!justDragged) deselectTown(t.key);
      });
      layers.gTownFill.appendChild(p);
      t.el = p;
    });

    // 县市界线（单独轮廓，pointer-events:none）
    MAP.counties.forEach(function (c) {
      var p = makeEl("path", {
        d: c.d, "fill-rule": "evenodd", "class": "county-line"
      });
      p.dataset.w = "1.5";
      layers.gCountyLines.appendChild(p);
      c.lineEl = p;
    });
    // 「合并所选县市」时的合并外轮廓线
    var mergedLine = makeEl("path", {
      d: "", "fill-rule": "evenodd", "class": "merged-county-line"
    });
    mergedLine.dataset.w = "1.5";
    mergedLine.style.display = "none";
    layers.gCountyLines.appendChild(mergedLine);
    layers.mergedLinePath = mergedLine;

    // 地名标注（密集县市微调偏移，避免重叠）
    var LABEL_OFFSETS = {
      "基隆市": [25, -7], "臺北市": [-29, -11], "新北市": [40, 12], "桃園市": [-14, 6],
      "新竹市": [-25, -7], "新竹縣": [22, 16], "嘉義市": [-25, -4], "嘉義縣": [25, 13]
    };
    MAP.counties.forEach(function (c) {
      var off = LABEL_OFFSETS[c.key] || [0, 0];
      var t = makeEl("text", {
        "class": "rlabel county-label",
        x: (c.lp[0] + off[0]).toFixed(2),
        y: (c.lp[1] + off[1]).toFixed(2)
      });
      t.dataset.fs = "11";
      t.dataset.kind = "county";
      t.textContent = c.name;
      layers.gLabels.appendChild(t);
    });
    MAP.towns.forEach(function (t) {
      var tx = makeEl("text", {
        "class": "rlabel town-label",
        x: t.lp[0].toFixed(2),
        y: t.lp[1].toFixed(2)
      });
      tx.dataset.fs = "8";
      tx.dataset.kind = "town";
      tx.textContent = t.town;
      layers.gLabels.appendChild(tx);
    });

    view.userMoved = false;
    resize();
    updateScopeView();
    updateMapSelection();
    apply();
  }

  // ---------------- 视图 / 平移缩放 ----------------
  function resize() {
    if (!mapArea) return;
    var W = mapArea.clientWidth, H = mapArea.clientHeight;
    if (W <= 0 || H <= 0) return;
    svg.setAttribute("width", W);
    svg.setAttribute("height", H);
    var bb = MAP.bb;
    BASE_K = Math.min(W / (bb.x1 - bb.x0), H / (bb.y1 - bb.y0)) * 0.94;
    if (!view.userMoved) resetView();
    apply();
  }

  function resetView() {
    var W = mapArea.clientWidth, H = mapArea.clientHeight, bb = MAP.bb;
    view.k = 1;
    view.userMoved = false;
    view.tx = W / 2 - (bb.x0 + bb.x1) / 2 * BASE_K;
    view.ty = H / 2 - (bb.y0 + bb.y1) / 2 * BASE_K;
  }

  function apply() {
    if (!gRoot) return;
    var k = BASE_K * view.k;
    gRoot.setAttribute("transform",
      "translate(" + view.tx + "," + view.ty + ") scale(" + k + ")");
    var inv = 1 / k;
    svg.querySelectorAll("path.region,path.county-line,path.merged-county-line").forEach(function (p) {
      p.setAttribute("stroke-width", (parseFloat(p.dataset.w) || 1) * inv);
    });
    svg.querySelectorAll("text.rlabel").forEach(function (t) {
      var fs = parseFloat(t.dataset.fs) || 12;
      t.setAttribute("font-size", fs * inv);
      t.setAttribute("stroke-width", 3 * inv);
      if (t.dataset.kind === "town") {
        t.style.display = (scope === "town" && view.k >= 1.8) ? "" : "none";
      }
    });
  }

  function zoomAt(px, py, f) {
    var nk = Math.max(1, Math.min(60, view.k * f));
    view.tx = px - (px - view.tx) * (nk / view.k);
    view.ty = py - (py - view.ty) * (nk / view.k);
    view.k = nk;
    view.userMoved = true;
    apply();
  }

  function zoomCenter(f) {
    var W = mapArea.clientWidth, H = mapArea.clientHeight;
    var nk = Math.max(1, Math.min(60, view.k * f));
    view.tx = W / 2 - (W / 2 - view.tx) * (nk / view.k);
    view.ty = H / 2 - (H / 2 - view.ty) * (nk / view.k);
    view.k = nk;
    view.userMoved = true;
    apply();
  }

  function zoomToBBox(b) {
    if (!b) return;
    var W = mapArea.clientWidth, H = mapArea.clientHeight;
    var bw = Math.max(b.x1 - b.x0, 1), bh = Math.max(b.y1 - b.y0, 1);
    var cx = (b.x0 + b.x1) / 2, cy = (b.y0 + b.y1) / 2;
    var k = Math.min(W / (bw * BASE_K), H / (bh * BASE_K)) * 0.72;
    k = Math.max(1, Math.min(k, 40));
    view.k = k;
    view.userMoved = true;
    view.tx = W / 2 - cx * BASE_K * k;
    view.ty = H / 2 - cy * BASE_K * k;
    apply();
  }

  var dragging = false, dx0 = 0, dy0 = 0, tx0 = 0, ty0 = 0;

  function setupMapEvents() {
    mapArea = $("mapArea");
    svg = $("svg");
    tip = $("tip");

    mapArea.addEventListener("contextmenu", function (e) {
      e.preventDefault();
    });
    mapArea.addEventListener("mousedown", function (e) {
      if (e.button !== 0) return;
      dragging = true;
      justDragged = false;
      dx0 = e.clientX; dy0 = e.clientY;
      tx0 = view.tx; ty0 = view.ty;
      mapArea.classList.add("dragging");
    });
    window.addEventListener("mousemove", function (e) {
      if (!dragging) return;
      var dx = e.clientX - dx0, dy = e.clientY - dy0;
      if (Math.abs(dx) + Math.abs(dy) > 3) { justDragged = true; view.userMoved = true; }
      view.tx = tx0 + dx;
      view.ty = ty0 + dy;
      apply();
    });
    window.addEventListener("mouseup", function () {
      dragging = false;
      mapArea.classList.remove("dragging");
      if (justDragged) {
        setTimeout(function () { justDragged = false; }, 0);
      }
    });
    window.addEventListener("resize", resize);

    mapArea.addEventListener("wheel", function (e) {
      e.preventDefault();
      if (!MAP.towns.length) return;
      var r = mapArea.getBoundingClientRect();
      var px = e.clientX - r.left, py = e.clientY - r.top;
      zoomAt(px, py, e.deltaY < 0 ? 1.25 : 0.8);
    }, { passive: false });

    $("zin").addEventListener("click", function () { zoomCenter(1.3); });
    $("zout").addEventListener("click", function () { zoomCenter(1 / 1.3); });
    $("zreset").addEventListener("click", function () {
      resize();
      resetView();
      apply();
    });

    var btnPanel = $("btnPanel");
    if (btnPanel) {
      btnPanel.addEventListener("click", function () {
        document.body.classList.toggle("panel-collapsed");
        this.textContent = document.body.classList.contains("panel-collapsed")
          ? "展开面板" : "收起面板";
        resize();
      });
    }
  }

  // ---------------- 悬停提示 ----------------
  function moveTip(e) {
    if (!tip) return;
    var r = mapArea.getBoundingClientRect();
    var x = e.clientX - r.left + 14;
    var y = e.clientY - r.top + 14;
    var maxX = mapArea.clientWidth - tip.offsetWidth - 8;
    tip.style.left = Math.max(4, Math.min(x, maxX)) + "px";
    tip.style.top = Math.max(4, y) + "px";
  }

  function showTip(item, kind, e) {
    if (kind === "county") {
      tip.textContent = item.key + " · " + item.towns.length + " 个乡镇 · " +
        (isCountySelected(item.key) ? "右键取消" : "左键选中");
    } else {
      tip.textContent = item.county + " · " + item.town + " · " +
        (townSelection[item.key] ? "右键取消" : "左键选中");
    }
    tip.style.display = "block";
    moveTip(e);
  }

  function hideTip() {
    if (tip) tip.style.display = "none";
  }

  // ---------------- 选择状态 ----------------
  function isWholeTaiwan() {
    return allTaiwanMode || selectedCounties.size === COUNTY_LIST_MODERN.length;
  }

  function isCountySelected(key) {
    return allTaiwanMode || selectedCounties.has(key);
  }

  function removeTownsInCounty(county) {
    Object.keys(townSelection).forEach(function (k) {
      if (k.indexOf(county + "|") === 0) delete townSelection[k];
    });
  }

  function pruneTownsToCounties() {
    if (allTaiwanMode) return;
    if (selectedCounties.size === 0) {
      townSelection = {};
      return;
    }
    Object.keys(townSelection).forEach(function (k) {
      var county = k.split("|")[0];
      if (!selectedCounties.has(county)) delete townSelection[k];
    });
  }

  function selectCounty(key) {
    if (!MAP.countyByKey[key]) return;
    if (allTaiwanMode) {
      // 全台模式左键某县市 = 只选该县市
      allTaiwanMode = false;
      selectedCounties = new Set([key]);
      pruneTownsToCounties();
    } else if (!selectedCounties.has(key)) {
      selectedCounties.add(key);
    }
    onSelectionChanged();
  }

  function deselectCounty(key) {
    if (!MAP.countyByKey[key]) return;
    if (allTaiwanMode) {
      allTaiwanMode = false;
      selectedCounties = new Set(COUNTY_LIST_MODERN.filter(function (c) {
        return c !== key;
      }));
    } else {
      selectedCounties.delete(key);
    }
    removeTownsInCounty(key);
    onSelectionChanged();
  }

  function townsOfCounty(county) {
    return MAP.towns.filter(function (t) {
      return t.county === county;
    }).map(function (t) { return t.key; });
  }

  function fillTownsForCounties(counties) {
    counties.forEach(function (c) {
      townsOfCounty(c).forEach(function (k) { townSelection[k] = true; });
    });
  }

  function resetTownsToWholeCounties() {
    townSelection = {};
    if (allTaiwanMode) return;
    fillTownsForCounties(Array.from(selectedCounties));
  }

  function selectTown(key) {
    var t = MAP.townByKey[key];
    if (!t) return;
    if (!townSelection[key]) {
      townSelection[key] = true;
      if (!allTaiwanMode && !selectedCounties.has(t.county)) {
        selectedCounties.add(t.county);
      }
    }
    onSelectionChanged();
  }

  function deselectTown(key) {
    var t = MAP.townByKey[key];
    if (!t) return;
    if (townSelection[key]) {
      delete townSelection[key];
      if (!allTaiwanMode && selectedCounties.has(t.county)) {
        var still = Object.keys(townSelection).some(function (k) {
          return k.indexOf(t.county + "|") === 0;
        });
        if (!still) selectedCounties.delete(t.county);
      }
      onSelectionChanged();
    }
  }

  function updateMapSelection() {
    if (!layers) return;
    MAP.counties.forEach(function (c) {
      if (c.el) c.el.classList.toggle("selected", isCountySelected(c.key));
    });
    MAP.towns.forEach(function (t) {
      if (!t.el) return;
      t.el.classList.toggle("selected-town", !!townSelection[t.key]);
      t.el.classList.toggle("muted-town", !isCountySelected(t.county));
    });
    updateMergedPreview();
  }

  function updateMergedPreview() {
    if (!layers || !layers.mergedLinePath) return;
    var enabled = $("chkMergeCounties").checked;
    var selectedKeys = COUNTY_LIST_MODERN.filter(function (c) {
      return isCountySelected(c);
    });
    var mergeActive = enabled && selectedKeys.length >= 2;
    MAP.counties.forEach(function (c) {
      if (c.lineEl) {
        c.lineEl.style.display = (mergeActive && isCountySelected(c.key)) ? "none" : "";
      }
    });
    var p = layers.mergedLinePath;
    if (!mergeActive) {
      p.style.display = "none";
      return;
    }
    var version = $("shpVersion").value;
    var cacheKey = version + "|" + selectedKeys.slice().sort().join(",");
    if (mergedPreviewCache[cacheKey]) {
      p.setAttribute("d", mergedPreviewCache[cacheKey]);
      p.style.display = "";
      apply();
      return;
    }
    var token = ++mergedPreviewToken;
    fetch(API_BASE + "/api/mergedcounty?version=" + encodeURIComponent(version) +
      "&counties=" + encodeURIComponent(selectedKeys.join(",")))
      .then(function (resp) { return resp.json(); })
      .then(function (data) {
        if (token !== mergedPreviewToken) return;
        if (!data.ok || !data.geometry || !MAP.geomToPath) return;
        var d = MAP.geomToPath(data.geometry);
        mergedPreviewCache[cacheKey] = d;
        p.setAttribute("d", d);
        p.style.display = d ? "" : "none";
        apply();
      })
      .catch(function () { /* 预览失败不影响生成配置 */ });
  }

  function updateScopeView() {
    mapArea.setAttribute("data-scope", scope);
    $("scopeCounty").classList.toggle("active", scope === "county");
    $("scopeTown").classList.toggle("active", scope === "town");
    var scopeHint = $("scopeHint");
    if (scopeHint) scopeHint.textContent = "左键选中 · 右键取消";
    $("hint").textContent = scope === "county"
      ? "左键选中县市 · 右键取消"
      : "左键选中乡镇 · 右键取消";
    apply();
  }

  function setScope(next) {
    if (scope === next) return;
    scope = next;
    hideTip();
    // 打开乡镇区域时：若已选县市且尚未指定具体乡镇，默认选中整个县市的全部乡镇
    if (scope === "town" && !allTaiwanMode && selectedCounties.size > 0 &&
        Object.keys(townSelection).length === 0) {
      fillTownsForCounties(Array.from(selectedCounties));
    }
    updateScopeView();
    onSelectionChanged();
    if (scope === "town" && view.k < 1.8) {
      // 略微放大，让乡镇更易点选
      zoomCenter(1.8);
    }
  }

  // ---------------- 右侧清单 / 面板 ----------------
  function buildCountyBox() {
    var box = $("countyBox");
    box.innerHTML = "";
    COUNTY_LIST_MODERN.forEach(function (name) {
      var label = document.createElement("label");
      label.className = "county-item";
      var cb = document.createElement("input");
      cb.type = "checkbox";
      cb.value = name;
      cb.className = "county-cb";
      cb.addEventListener("change", function () {
        var county = cb.value;
        if (allTaiwanMode) {
          // 全台模式下所有项显示为已勾选；取消一个 = 除该县市外全部
          if (!cb.checked) {
            allTaiwanMode = false;
            selectedCounties = new Set(COUNTY_LIST_MODERN.filter(function (c) {
              return c !== county;
            }));
            removeTownsInCounty(county);
          }
        } else if (cb.checked) {
          selectedCounties.add(county);
          if (scope === "town") fillTownsForCounties([county]);
        } else {
          selectedCounties.delete(county);
          removeTownsInCounty(county);
        }
        onSelectionChanged();
      });
      label.appendChild(cb);
      label.appendChild(document.createTextNode(name));
      box.appendChild(label);
    });
  }

  function syncCountyBox() {
    document.querySelectorAll(".county-cb").forEach(function (cb) {
      cb.checked = allTaiwanMode || selectedCounties.has(cb.value);
    });
  }

  function shortCounty(name) {
    return String(name || "").replace(/[縣市]$/, "");
  }

  function renderTownSelected() {
    var box = $("townSelectedBox");
    box.innerHTML = "";
    var keys = Object.keys(townSelection).sort();
    if (keys.length) {
      $("townSummary").textContent = "已选 " + keys.length + " 个乡镇";
    } else if (allTaiwanMode) {
      $("townSummary").textContent = "全台 · 全部乡镇";
    } else if (selectedCounties.size > 0) {
      $("townSummary").textContent = "默认整县";
    } else {
      $("townSummary").textContent = "未选择";
    }
    if (!keys.length) return;
    keys.forEach(function (key) {
      var parts = key.split("|");
      var chip = document.createElement("span");
      chip.className = "tag-chip";
      chip.title = parts[0] + "|" + (parts[1] || key) + "（点击定位，× 移除）";
      var label = document.createElement("b");
      label.textContent = shortCounty(parts[0]) + "·" + (parts[1] || key);
      chip.appendChild(label);
      var x = document.createElement("button");
      x.type = "button";
      x.className = "x";
      x.textContent = "×";
      x.title = "移除";
      x.addEventListener("click", function (ev) {
        ev.stopPropagation();
        delete townSelection[key];
        onSelectionChanged();
      });
      chip.appendChild(x);
      chip.addEventListener("click", function () {
        var t = MAP.townByKey[key];
        if (t) zoomToBBox(t.bbox);
      });
      box.appendChild(chip);
    });
  }

  function onSelectionChanged() {
    if (!allTaiwanMode) pruneTownsToCounties();
    syncCountyBox();
    renderTownSelected();
    updateMapSelection();
    updatePreview();
  }

  // ---------------- 搜索 ----------------
  function buildSearchIndex() {
    searchIndex = [];
    MAP.counties.forEach(function (c) {
      searchIndex.push({
        type: "county", tag: "县市", name: c.key,
        sub: c.towns.length + " 个乡镇", bbox: c.bbox
      });
    });
    MAP.towns.forEach(function (t) {
      searchIndex.push({
        type: "town", tag: "乡镇", name: t.town,
        sub: t.county, bbox: t.bbox
      });
    });
  }

  function normSearch(s) {
    return String(s || "").toLowerCase().replace(/台/g, "臺");
  }

  function renderSuggest() {
    var input = $("search");
    var box = $("suggest");
    var q = normSearch(input.value.trim());
    if (!q) { box.style.display = "none"; box.innerHTML = ""; return; }
    var hits = searchIndex.filter(function (it) {
      return normSearch(it.name + " " + it.sub).indexOf(q) >= 0;
    });
    // 县市优先，最多 14 条
    hits.sort(function (a, b) {
      if (a.type !== b.type) return a.type === "county" ? -1 : 1;
      return a.name.localeCompare(b.name);
    });
    hits = hits.slice(0, 14);
    box.innerHTML = "";
    if (!hits.length) {
      var none = document.createElement("div");
      none.className = "sgItem";
      none.textContent = "没有找到匹配的县市或乡镇";
      box.appendChild(none);
      box.style.display = "block";
      return;
    }
    hits.forEach(function (it) {
      var row = document.createElement("div");
      row.className = "sgItem";
      var left = document.createElement("span");
      var tag = document.createElement("span");
      tag.className = "tag";
      tag.textContent = it.tag;
      left.appendChild(tag);
      left.appendChild(document.createTextNode(it.name));
      var right = document.createElement("span");
      right.className = "sub";
      right.textContent = it.sub;
      row.appendChild(left);
      row.appendChild(right);
      row.addEventListener("mousedown", function (ev) {
        ev.preventDefault();
        box.style.display = "none";
        input.value = "";
        if (it.type === "county") {
          setScope("county");
          zoomToBBox(it.bbox);
        } else {
          setScope("town");
          zoomToBBox(it.bbox);
        }
      });
      box.appendChild(row);
    });
    box.style.display = "block";
  }

  // ---------------- 载入地图 ----------------
  function loadMapForVersion() {
    var version = $("shpVersion").value;
    var seq = ++mapRequestSeq;
    hideTip();
    $("mapError").classList.add("hidden");
    $("mapLoading").classList.remove("hidden");

    fetch(API_BASE + "/api/mapgeo?version=" + encodeURIComponent(version))
      .then(function (resp) {
        return resp.json().catch(function () {
          return { ok: false, error: "HTTP " + resp.status };
        });
      })
      .then(function (data) {
        if (seq !== mapRequestSeq) return;
        if (!data.ok) throw new Error(data.error || "地图载入失败");
        buildMapModel(data.towns, data.counties);

        // 保留当前县市选择（只保留新底图中存在的县市）
        var existing = {};
        MAP.counties.forEach(function (c) { existing[c.key] = true; });
        var next = new Set();
        selectedCounties.forEach(function (c) {
          if (existing[c]) next.add(c);
        });
        selectedCounties = next;

        // 清理新底图中不存在的乡镇勾选
        Object.keys(townSelection).forEach(function (k) {
          if (!MAP.townByKey[k]) delete townSelection[k];
        });

        mergedPreviewCache = {};
        mergedPreviewToken++;
        renderMapSkeleton();
        buildSearchIndex();
        if (scope === "town" && !allTaiwanMode && selectedCounties.size > 0 &&
            Object.keys(townSelection).length === 0) {
          fillTownsForCounties(Array.from(selectedCounties));
        }
        $("mapLoading").classList.add("hidden");
        onSelectionChanged();
      })
      .catch(function (err) {
        if (seq !== mapRequestSeq) return;
        $("mapLoading").classList.add("hidden");
        var box = $("mapError");
        box.classList.remove("hidden");
        box.textContent = "地图载入失败：" + (err && err.message ? err.message : err) +
          "（请确认已在 AutoDrawMap 目录运行 python -m autodrawmap serve）";
      });
  }

  // ---------------- 年代 / 输出配置 ----------------
  function applyEra(era) {
    if (era === "custom") {
      $("eraNote").textContent = "";
      updatePreview();
      return;
    }
    var preset = ERAS[era];
    if (!preset) return;
    var oldVersion = $("shpVersion").value;
    $("shpVersion").value = preset.basemap;
    $("dataPaths").value = preset.dataGlobs.join("\n");
    $("eraNote").textContent = preset.note;
    if ($("shpVersion").value !== oldVersion) {
      townSelection = {};
      loadMapForVersion();
    } else {
      onSelectionChanged();
    }
  }

  function syncLineChecksByLevel() {
    var level = $("level").value;
    var d = LEVEL_DEFAULT_LINES[level];
    $("chkVillage").checked = d.village;
    $("chkTown").checked = d.town;
    $("chkOuter").checked = d.outer;
  }

  function updateLineDisabled() {
    var level = $("level").value;
    var allowVillage = level === "village";
    var allowTown = level === "village" || level === "township";
    $("chkVillage").disabled = !allowVillage;
    $("chkTown").disabled = !allowTown;
    $("lblVillage").classList.toggle("disabled", !allowVillage);
    $("lblTown").classList.toggle("disabled", !allowTown);
    if (!allowVillage) $("chkVillage").checked = false;
    if (!allowTown) $("chkTown").checked = false;
    $("villageWidth").disabled = !allowVillage || !$("chkVillage").checked;
    $("townWidth").disabled = !allowTown || !$("chkTown").checked;
    $("outerWidth").disabled = !$("chkOuter").checked;
  }

  function lineWidthValue(id, defaultWidth) {
    var v = $(id).value;
    if (v === "" || v == null) return defaultWidth;
    var n = Number(v);
    return Number.isFinite(n) && n >= 0 ? Math.trunc(n) : defaultWidth;
  }

  function sanitizeFileName(name) {
    var s = String(name || "").trim().replace(/[\\/:*?"<>|]+/g, "_");
    s = s.replace(/\.png$/i, "").trim();
    return s || "map";
  }

  function splitLines(text) {
    return String(text || "").split(/\r?\n/).map(function (s) { return s.trim(); }).filter(Boolean);
  }

  function buildSpec() {
    var errors = [];
    var warnings = [];

    var rawName = $("mapName").value.trim();
    if (!rawName) errors.push("请填写地图名称");
    var fileName = sanitizeFileName(rawName || "map") + ".png";
    var outputPath = OUT_DIR + "/" + fileName;

    var paths = splitLines($("dataPaths").value);
    if (paths.length === 0) {
      warnings.push("数据来源为空：将输出空白底图。");
    }
    var level = $("level").value;
    var counties = COUNTY_LIST_MODERN.filter(function (c) {
      return selectedCounties.has(c);
    });
    var wholeTaiwanSpec = allTaiwanMode || counties.length === COUNTY_LIST_MODERN.length;
    if (!wholeTaiwanSpec && counties.length === 0) {
      errors.push("请选择至少一个县市");
    }

    var scale = Number($("scale").value);
    if (!isFinite(scale) || scale <= 0) errors.push("比例尺需大于 0");

    var lines = {};
    lines.village_width = ($("chkVillage").checked && level === "village")
      ? lineWidthValue("villageWidth", 1) : 0;
    lines.township_width = ($("chkTown").checked && (level === "village" || level === "township"))
      ? lineWidthValue("townWidth", 3) : 0;
    lines.outer_width = $("chkOuter").checked ? lineWidthValue("outerWidth", 5) : 0;
    lines.color = "#000000";
    lines.background = "#FFFFFF";

    if ($("chkMergeCounties").checked && lines.outer_width <= 0) {
      errors.push("合并县市需同时勾选「外轮廓」");
    }
    if (paths.length === 0 &&
        lines.village_width <= 0 && lines.township_width <= 0 && lines.outer_width <= 0) {
      errors.push("未选界线且无数据：结果为空白图");
    }

    var dataObj = {
      paths: paths,
      sheet: SHEET_BY_LEVEL[level],
      level: level
    };
    if (paths.length > 0) dataObj.palette_file = PALETTE;

    if (!wholeTaiwanSpec) {
      if (counties.length === 1) dataObj.county_filter = counties[0];
      else if (counties.length > 1) dataObj.county_filter = counties.slice();
    }

    var verInfo = BASEMAP_VERSIONS[$("shpVersion").value];
    var basemapObj = {
      shp_path: verInfo.path,
      encoding: "UTF-8"
    };
    if (verInfo.village_alias) basemapObj.village_alias = verInfo.village_alias;
    if ($("chkMergeCounties").checked) basemapObj.merge_counties = true;
    if (!wholeTaiwanSpec) {
      if (counties.length === 1) basemapObj.county = counties[0];
      else if (counties.length > 1) basemapObj.county = counties.slice();
    }
    var towns = Object.keys(townSelection).sort();
    if (towns.length) basemapObj.town_filter = towns;

    var spec = {
      name: rawName || "未命名地圖",
      data: dataObj,
      basemap: basemapObj,
      render: {
        output_path: outputPath,
        meters_per_pixel: scale,
        max_pixels: 12500,
        padding_frac: 0.008,
        lines: lines
      }
    };
    return { spec: spec, errors: errors, warnings: warnings, outputPath: outputPath };
  }

  // ---------------- 预览 ----------------
  function updatePreview() {
    var res = buildSpec();
    currentSpec = res.spec;
    currentErrors = res.errors;

    var outName = res.outputPath.split(/[\\/]/).pop();
    $("outputHint").textContent = "AutoDrawMap/output/" + outName;

    var countyCount = selectedCounties.size;
    var whole = allTaiwanMode || countyCount === COUNTY_LIST_MODERN.length;
    var selectedTownCount = Object.keys(townSelection).length;
    var countBadge = $("countyCountBadge");
    if (countBadge) countBadge.textContent = whole ? "全台" : (countyCount ? "已选 " + countyCount : "未选");

    if (whole) {
      $("taiwanHint").textContent = "全台 22 县市" +
        (selectedTownCount ? (" · 打印 " + selectedTownCount + " 个乡镇") : "");
    } else if (countyCount === 0) {
      $("taiwanHint").textContent = "未选择县市";
    } else {
      $("taiwanHint").textContent = "已选 " + countyCount + " 个县市" +
        (selectedTownCount ? (" · 打印 " + selectedTownCount + " 个乡镇") : "");
    }

    $("jsonPreview").textContent = JSON.stringify(res.spec, null, 2);

    var badges = $("statusBadges");
    badges.innerHTML = "";
    var b1 = document.createElement("span");
    b1.className = "badge " + (res.errors.length ? "err" : "ok");
    b1.textContent = res.errors.length ? (res.errors.length + " 个错误") : "配置有效";
    badges.appendChild(b1);
    if (res.warnings.length) {
      var b2 = document.createElement("span");
      b2.className = "badge warn";
      b2.textContent = res.warnings.length + " 条提醒";
      b2.title = res.warnings.join("\n");
      badges.appendChild(b2);
    }
    var mode = res.spec.data.paths.length ? "得票地图" : "空白底图";
    var b3 = document.createElement("span");
    b3.className = "badge muted";
    b3.textContent = selectedTownCount ? (mode + " · " + selectedTownCount + " 乡镇") : mode;
    badges.appendChild(b3);

    var msgBox = $("messages");
    msgBox.innerHTML = "";
    res.errors.forEach(function (m) {
      var d = document.createElement("div");
      d.className = "msg err";
      d.textContent = m;
      msgBox.appendChild(d);
    });

    var dataBadge = $("dataStateBadge");
    if (dataBadge) dataBadge.textContent = res.spec.data.paths.length ? "得票数据" : "空白底图";
    var lineChip = $("lineChip");
    if (lineChip) {
      var lw = res.spec.render.lines, parts = [];
      if (lw.village_width > 0) parts.push(lw.village_width);
      if (lw.township_width > 0) parts.push(lw.township_width);
      if (lw.outer_width > 0) parts.push(lw.outer_width);
      lineChip.textContent = parts.length ? parts.join(" / ") + " px" : "无界线";
    }

    var ok = res.errors.length === 0;
    $("btnGenerate").disabled = !ok;
    $("btnDownload").disabled = !ok;
    $("btnCopy").disabled = !ok;
  }

  function COUNTIES_SELECTED_TEXT() {
    var arr = COUNTY_LIST_MODERN.filter(function (c) { return selectedCounties.has(c); });
    if (arr.length <= 4) return arr.join("、");
    return arr.slice(0, 4).join("、") + " 等 " + arr.length + " 个";
  }

  // ---------------- 生成 / 下载 ----------------
  function showGenerateError(msg) {
    var modal = $("resultModal");
    if (modal) modal.classList.remove("hidden");
    var title = $("resultTitle");
    if (title) title.textContent = "生成失败";
    var ico = $("resultIco");
    if (ico) { ico.className = "ok-ico err"; ico.textContent = "!"; }
    var status = $("resultStatus");
    status.className = "result-status err";
    status.textContent = msg;
    var loading = $("resultLoading");
    if (loading) loading.classList.add("hidden");
    $("resultMeta").classList.add("hidden");
    $("resultImg").classList.add("hidden");
    $("resultActions").classList.add("hidden");
  }

  function closeResultModal() {
    var modal = $("resultModal");
    if (modal) modal.classList.add("hidden");
  }

  function generate() {
    if (currentErrors.length) return toast("请先修正错误");
    if (!currentSpec) return toast("配置尚未就绪");
    var btn = $("btnGenerate");
    btn.disabled = true;
    btn.textContent = "绘制中…";
    var modal = $("resultModal");
    if (modal) modal.classList.remove("hidden");
    var title = $("resultTitle");
    if (title) title.textContent = "正在绘制";
    var ico = $("resultIco");
    if (ico) { ico.className = "ok-ico"; ico.textContent = "…"; }
    var status = $("resultStatus");
    status.className = "result-status";
    status.textContent = "";
    var loading = $("resultLoading");
    if (loading) loading.classList.remove("hidden");
    $("resultMeta").classList.add("hidden");
    $("resultImg").classList.add("hidden");
    $("resultActions").classList.add("hidden");

    fetch(API_BASE + "/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(currentSpec)
    }).then(function (resp) {
      return resp.json().catch(function () {
        return { ok: false, error: "HTTP " + resp.status };
      }).then(function (data) {
        return { resp: resp, data: data };
      });
    }).then(function (r) {
      var data = r.data;
      if (!r.resp.ok || !data.ok) {
        throw new Error(data.error || ("HTTP " + r.resp.status));
      }
      var imgUrl = API_BASE + data.output_url + "?t=" + Date.now();
      var img = $("resultImg");
      img.src = imgUrl;
      img.classList.remove("hidden");
      var link = $("resultOpen");
      link.href = imgUrl;
      $("resultActions").classList.remove("hidden");

      $("resultTitle").textContent = "生成成功";
      var okIco = $("resultIco");
      okIco.className = "ok-ico";
      okIco.textContent = "✓";
      var okStatus = $("resultStatus");
      okStatus.className = "result-status";
      okStatus.textContent = data.filename + " · " + data.elapsed + " 秒";

      var relOut = data.output_path.split(/[\\/]/).slice(-2).join("/");
      var lines = [
        "尺寸：" + data.width + " × " + data.height + " px",
        "耗时：" + data.elapsed + " 秒",
        "输出：" + relOut
      ];
      var meta = $("resultMeta");
      meta.textContent = lines.join("\n");
      meta.title = JSON.stringify({ stats: data.stats || {}, checks: data.checks || {} });
      meta.classList.remove("hidden");
      if (loading) loading.classList.add("hidden");
      toast("地图已生成");
    }).catch(function (err) {
      var msg = err && err.message ? err.message : String(err);
      if (location.protocol === "file:") {
        msg += "（请先运行 python -m autodrawmap serve）";
      }
      showGenerateError(msg);
      toast("生成失败");
    }).finally(function () {
      btn.disabled = currentErrors.length > 0;
      btn.textContent = "确认并生成地图";
    });
  }

  function download(filename, text) {
    var blob = new Blob([text], { type: "application/json;charset=utf-8" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 500);
  }

  function fallbackCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand("copy"); toast("已复制 JSON"); }
    catch (e) { toast("复制失败，请手动复制"); }
    ta.remove();
  }

  // ---------------- 事件绑定 ----------------
  function bindEvents() {
    $("era").addEventListener("change", function () {
      applyEra(this.value);
    });
    $("shpVersion").addEventListener("change", function () {
      $("era").value = "custom";
      $("eraNote").textContent = "";
      townSelection = {};
      loadMapForVersion();
    });
    $("scopeCounty").addEventListener("click", function () { setScope("county"); });
    $("scopeTown").addEventListener("click", function () { setScope("town"); });
    var btnPickTowns = $("btnPickTowns");
    if (btnPickTowns) btnPickTowns.addEventListener("click", function () { setScope("town"); toast("点击地图上的乡镇勾选"); });
    $("chkLabels").addEventListener("change", function () {
      mapArea.classList.toggle("nolabels", !this.checked);
    });

    $("btnWholeTaiwan").addEventListener("click", function () {
      allTaiwanMode = true;
      selectedCounties = new Set();
      townSelection = {};
      onSelectionChanged();
    });
    var btnAllCounty = $("btnAllCounty");
    if (btnAllCounty) {
      btnAllCounty.addEventListener("click", function () {
        allTaiwanMode = false;
        selectedCounties = new Set(COUNTY_LIST_MODERN);
        if (scope === "town") resetTownsToWholeCounties();
        onSelectionChanged();
      });
    }
    $("btnClearCounty").addEventListener("click", function () {
      allTaiwanMode = false;
      selectedCounties = new Set();
      townSelection = {};
      onSelectionChanged();
    });
    $("btnNorthCounty").addEventListener("click", function () {
      allTaiwanMode = false;
      selectedCounties = new Set(["臺北市", "新北市", "桃園市"]);
      if (scope === "town") resetTownsToWholeCounties();
      else pruneTownsToCounties();
      onSelectionChanged();
    });
    $("btnClearTowns").addEventListener("click", function () {
      // 恢复为所选县市的全部乡镇（不是清空成不打印）
      resetTownsToWholeCounties();
      onSelectionChanged();
    });

    $("search").addEventListener("input", renderSuggest);
    $("search").addEventListener("focus", renderSuggest);
    $("search").addEventListener("blur", function () {
      setTimeout(function () { $("suggest").style.display = "none"; }, 120);
    });

    $("level").addEventListener("change", function () {
      syncLineChecksByLevel();
      updateLineDisabled();
      updatePreview();
    });
    ["chkVillage", "chkTown", "chkOuter"].forEach(function (id) {
      $(id).addEventListener("change", function () {
        updateLineDisabled();
        updatePreview();
      });
    });
    $("chkMergeCounties").addEventListener("change", function () {
      if (this.checked) {
        // 合并县市=保留合并后的外轮廓，自动确保「县市外轮廓」已勾选
        $("chkOuter").checked = true;
        updateLineDisabled();
      }
      updateMergedPreview();
      updatePreview();
    });
    ["villageWidth", "townWidth", "outerWidth"].forEach(function (id) {
      $(id).addEventListener("change", updatePreview);
    });
    ["mapName", "scale"].forEach(function (id) {
      $(id).addEventListener("input", updatePreview);
    });
    $("dataPaths").addEventListener("input", function () {
      if ($("era").value !== "custom") {
        $("era").value = "custom";
        $("eraNote").textContent = "";
      }
      updatePreview();
    });

    $("btnGenerate").addEventListener("click", generate);
    ["btnCloseResult", "btnResultAgain"].forEach(function (id) {
      var b = $(id);
      if (b) b.addEventListener("click", closeResultModal);
    });
    var resultModal = $("resultModal");
    if (resultModal) {
      resultModal.addEventListener("click", function (e) {
        if (e.target === resultModal) closeResultModal();
      });
    }
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") closeResultModal();
    });
    $("btnDownload").addEventListener("click", function () {
      if (currentErrors.length) return toast("请先修正错误");
      download("autodrawmap-spec.json", JSON.stringify(currentSpec, null, 2) + "\n");
      toast("已下载 autodrawmap-spec.json");
    });
    $("btnCopy").addEventListener("click", function () {
      if (currentErrors.length) return toast("请先修正错误");
      var text = JSON.stringify(currentSpec, null, 2);
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () {
          toast("已复制 JSON");
        }, function () { fallbackCopy(text); });
      } else {
        fallbackCopy(text);
      }
    });
    $("btnReset").addEventListener("click", function () {
      var vChanged = $("shpVersion").value !== "115";
      $("mapName").value = "新北市地圖";
      $("dataPaths").value = "";
      $("era").value = "custom";
      $("eraNote").textContent = "";
      $("scale").value = "20";
      $("level").value = "village";
      $("shpVersion").value = "115";
      $("chkLabels").checked = true;
      mapArea.classList.remove("nolabels");
      $("villageWidth").value = "";
      $("townWidth").value = "";
      $("outerWidth").value = "";
      $("chkMergeCounties").checked = false;
      scope = "county";
      allTaiwanMode = false;
      selectedCounties = new Set(["新北市"]);
      townSelection = {};
      syncLineChecksByLevel();
      updateLineDisabled();
      updateScopeView();
      if (vChanged) {
        loadMapForVersion();
      } else {
        resize();
        resetView();
        onSelectionChanged();
        apply();
      }
      $("resultStatus").textContent = "尚未生成";
      $("resultStatus").className = "result-status";
      var resetLoading = $("resultLoading");
      if (resetLoading) resetLoading.classList.add("hidden");
      $("resultMeta").classList.add("hidden");
      $("resultImg").classList.add("hidden");
      $("resultActions").classList.add("hidden");
      closeResultModal();
      toast("已重置");
    });
  }

  // ---------------- 启动 ----------------
  function init() {
    if (location.protocol === "file:") {
      $("serverHint").innerHTML =
        '<div class="msg warn">当前是本地文件打开。请先在 AutoDrawMap 目录运行 ' +
        '<code>python -m autodrawmap serve</code> 后访问 <code>http://127.0.0.1:8766/</code>。</div>';
    }
    setupMapEvents();
    buildCountyBox();
    $("mapName").value = "新北市地圖";
    $("dataPaths").value = "";
    $("scale").value = "20";
    $("level").value = "village";
    $("shpVersion").value = "115";
    $("era").value = "custom";
    $("eraNote").textContent = "";
    syncLineChecksByLevel();
    updateLineDisabled();
    bindEvents();
    updateScopeView();
    onSelectionChanged();
    loadMapForVersion();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
