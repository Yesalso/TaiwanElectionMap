/* =====================================================================
 * AutoDrawMap · 界面优化提案演示脚本
 * 仅用于设计提案页交互演示：不调用 /api/generate，不写入任何文件。
 * ===================================================================== */
(function () {
  "use strict";

  var COUNTY_ORDER = [
    "基隆市", "臺北市", "新北市", "桃園市", "新竹市", "新竹縣", "苗栗縣",
    "臺中市", "彰化縣", "南投縣", "雲林縣", "嘉義市", "嘉義縣", "臺南市",
    "高雄市", "屏東縣", "宜蘭縣", "花蓮縣", "臺東縣", "澎湖縣", "金門縣", "連江縣"
  ];

  var SHORT = {};
  TW_COUNTIES.forEach(function (c) { SHORT[c.n] = c.short || c.n; });

  var LEVEL_TEXT = { village: "村里级", township: "乡镇级", county: "县市级" };
  var BASE_TEXT = {
    "115": "115 年（2026 现行）", "111": "111 年（2024）", "108": "108 年（2020）",
    "106": "106 年（2016）", "2012json": "2012 村里界 JSON"
  };
  var BASE_SHORT = { "115": "115 年 · 2026", "111": "111 年 · 2024", "108": "108 年 · 2020", "106": "106 年 · 2016", "2012json": "2012 村里界 JSON" };
  var ERA_TO_BASE = { "2008": "2012json", "2012": "2012json", "2016": "106", "2020": "108", "2024": "111" };
  var ERA_DATA = {
    "2008": "D:/Windows/TaiwanElection/LegislationYuan/2008Legislator-at-Large/Data/2008不分区/2008不分区/*.xls",
    "2012": "D:/Windows/TaiwanElection/LegislationYuan/2012Legislator-at-Large/Data/2012*_得票率.xlsx",
    "2016": "D:/Windows/TaiwanElection/LegislationYuan/2012-2024/data/不分区2016/*.xls",
    "2020": "D:/Windows/TaiwanElection/LegislationYuan/2012-2024/data/不分区2020/*.xls",
    "2024": "D:/Windows/TaiwanElection/LegislationYuan/2012-2024/data/不分区24/**/*.xlsx"
  };
  var SAMPLE_DATA = ERA_DATA["2024"];

  var LABEL_OFFSET = {
    "基隆市": [26, -5], "臺北市": [-30, -13], "新北市": [40, 8], "桃園市": [-14, 5],
    "新竹市": [-27, -5], "新竹縣": [24, 17], "嘉義市": [-27, -4], "嘉義縣": [25, 13]
  };

  var STEP_META = {
    1: {
      eyebrow: "STEP 1 OF 3", title: "选择要绘制的区域", pill: "选区",
      lead: "在左侧地图上点选县市，或使用下方清单。清空后将以空白底图输出，不附带任何得票数据。",
      mapTitle: "选区预览 · 点击选择县市", mapSub: "滚轮缩放 · 拖拽平移"
    },
    2: {
      eyebrow: "STEP 2 OF 3", title: "数据来源与地图样式", pill: "样式",
      lead: "选择地图级别、填入得票数据路径，再决定比例尺与界线粗细。地图左侧始终保留选区预览。",
      mapTitle: "选区预览 · 修改时仍可点选", mapSub: "当前选择实时同步"
    },
    3: {
      eyebrow: "STEP 3 OF 3", title: "确认配置并生成", pill: "生成",
      lead: "检查清单无误后开始绘制。生成完成后结果会直接出现在本卡片，不需要滚动页面。",
      mapTitle: "生成前预览 · 当前选区", mapSub: "示意演示 · 不写入 output/"
    }
  };

  function makeInitial() {
    return {
      scope: "county",
      selected: new Set(["新北市"]),
      towns: new Set(),
      era: "custom",
      basemap: "115",
      labels: true,
      name: "新北市地圖",
      nameTouched: false,
      data: "",
      level: "village",
      scale: 20,
      lines: { village: true, villageW: 1, town: true, townW: 3, outer: true, outerW: 5 },
      merge: false,
      zoom: 1, tx: 0, ty: 0,
      generating: false, result: false, resultTimer: null,
      drawer: "config", drawerClosed: false,
      step: 1, stepGenerated: false, stepResult: false, stepTimer: null, stepGenerating: false,
      modalOpen: false, modalLoading: false, modalDone: false,
      activity: []
    };
  }

  var STATES = { A: makeInitial(), B: makeInitial(), C: makeInitial() };
  var ROOTS = {
    A: document.getElementById("demoA"),
    B: document.getElementById("demoB"),
    C: document.getElementById("demoC")
  };

  /* ----------------------------- 基础工具 ----------------------------- */
  function esc(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }
  function selectedCounties(st) {
    return COUNTY_ORDER.filter(function (c) { return st.selected.has(c); });
  }
  function autoName(st) {
    var names = selectedCounties(st);
    if (!names.length) return "空白底圖";
    if (names.length === 22) return "全台地圖";
    if (names.length === 1) return names[0] + "地圖";
    return names[0] + "等" + names.length + "縣市地圖";
  }
  function regionLabel(st, compact) {
    var names = selectedCounties(st);
    if (!names.length) return "未选择（空白底图）";
    if (names.length === 22) return "全台 22 县市";
    if (compact) return names.map(function (n) { return SHORT[n] || n; }).join("、");
    return names.join("、");
  }
  function levelLabel(st) { return LEVEL_TEXT[st.level] || st.level; }
  function lineValues(st) {
    var l = st.lines, parts = [];
    if (l.village) parts.push(l.villageW);
    if (l.town) parts.push(l.townW);
    if (l.outer) parts.push(l.outerW);
    return parts.length ? parts.join(" / ") + " px" : "不绘制界线";
  }
  function lineSummary(st) {
    var l = st.lines, parts = [];
    if (l.village) parts.push("村里界 " + l.villageW + "px");
    if (l.town) parts.push("乡镇界 " + l.townW + "px");
    if (l.outer) parts.push("外轮廓 " + l.outerW + "px");
    var text = parts.length ? parts.join(" · ") : "全部关闭（不画界线）";
    if (st.merge) text += " · 合并所选县市";
    return text;
  }
  function dataPaths(st) {
    return st.data.split(/\r?\n/).map(function (s) { return s.trim(); }).filter(Boolean);
  }
  function dataStateText(st) {
    return dataPaths(st).length ? "已配置数据" : "留空 · 空白底图";
  }
  function outputPng(st) { return (st.name.trim() || "未命名地圖") + ".png"; }

  function buildSpec(st) {
    var spec = {
      name: st.name.trim() || "未命名地圖",
      data: {
        paths: dataPaths(st),
        level: st.level
      },
      basemap: {
        version: st.basemap,
        county: selectedCounties(st)
      },
      render: {
        output_path: "AutoDrawMap/output/" + outputPng(st),
        meters_per_pixel: Number(st.scale) || 20,
        lines: {
          village_width: st.lines.village ? st.lines.villageW : 0,
          township_width: st.lines.town ? st.lines.townW : 0,
          outer_width: st.lines.outer ? st.lines.outerW : 0
        }
      }
    };
    if (st.towns.size) spec.basemap.town_filter = Array.from(st.towns);
    if (st.merge) spec.basemap.merge_counties = true;
    return spec;
  }
  function jsonText(st) { return JSON.stringify(buildSpec(st), null, 2); }

  function toast(key, msg) {
    var root = ROOTS[key];
    if (!root) return;
    var el = root.querySelector("[data-toast]");
    if (!el) return;
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(el._t);
    el._t = setTimeout(function () { el.classList.remove("show"); }, 2200);
  }

  function pushActivity(st, text) {
    var d = new Date();
    var t = ("0" + d.getHours()).slice(-2) + ":" + ("0" + d.getMinutes()).slice(-2);
    st.activity.unshift({ time: t, text: text });
    if (st.activity.length > 3) st.activity.length = 3;
  }

  /* ----------------------------- 地图渲染 ----------------------------- */
  function mountMap(key) {
    var root = ROOTS[key];
    var svg = root.querySelector("svg.map-canvas");
    svg.setAttribute("viewBox", "0 0 " + MAP_W + " " + MAP_H);
    svg.setAttribute("preserveAspectRatio", "xMidYMid meet");
    svg.setAttribute("viewBox", "0 0 " + MAP_W + " " + MAP_H);
    svg.setAttribute("preserveAspectRatio", "xMidYMid meet");
    var html = '<g class="map-viewport">';
    html += '<g class="map-towns">';
    html += TW_TOWNS.map(function (t) {
      return '<path class="map-town" data-c="' + esc(t.c) + '" data-t="' + esc(t.t) + '" d="' + t.d + '"/>';
    }).join("");
    html += "</g>";
    html += '<g class="map-county-lines">';
    html += TW_COUNTIES.map(function (c) { return '<path class="map-county-line" d="' + c.d + '"/>'; }).join("");
    html += "</g>";
    html += '<g class="map-hits">';
    html += TW_COUNTIES.map(function (c) {
      return '<path class="map-county-hit" data-c="' + esc(c.n) + '" d="' + c.d + '"/>';
    }).join("");
    html += "</g>";
    html += '<g class="map-labels">';
    html += TW_COUNTIES.map(function (c) {
      var off = LABEL_OFFSET[c.n] || [0, 0];
      return '<text class="map-label" data-label-c="' + esc(c.n) + '" x="' + (c.cx + off[0]) + '" y="' + (c.cy + off[1]) + '">' + esc(c.short || c.n) + "</text>";
    }).join("");
    html += "</g>";
    html += "</g>";
    svg.innerHTML = html;
    attachMapEvents(key);
  }

  function updateMap(key) {
    var root = ROOTS[key], st = STATES[key];
    var svg = root.querySelector("svg.map-canvas");
    if (!svg) return;
    svg.classList.toggle("scope-town", st.scope === "town");
    svg.classList.toggle("no-labels", !st.labels);
    Array.prototype.forEach.call(svg.querySelectorAll(".map-town"), function (p) {
      var c = p.getAttribute("data-c"), t = p.getAttribute("data-t");
      var townKey = c + "|" + t;
      var isTown = st.towns.has(townKey);
      var isCounty = st.selected.has(c);
      p.classList.toggle("t-sel", isTown);
      p.classList.toggle("t-on", !isTown && isCounty);
    });
    Array.prototype.forEach.call(svg.querySelectorAll(".map-label"), function (lb) {
      var c = lb.getAttribute("data-label-c");
      lb.classList.toggle("on", st.selected.has(c));
    });
    var vp = svg.querySelector(".map-viewport");
    if (vp) vp.setAttribute("transform", "translate(" + st.tx.toFixed(2) + " " + st.ty.toFixed(2) + ") scale(" + st.zoom.toFixed(3) + ")");
    var legend = root.querySelector("[data-legend]");
    if (legend) legend.innerHTML = legendHtml(st.scope);
  }

  function legendItem(color, label) {
    return '<span class="legend-item"><i style="background:' + color + '"></i>' + label + "</span>";
  }
  function legendHtml(scope) {
    if (scope === "town") {
      return legendItem("#c4d8f8", "已选县市") + legendItem("#1d4ed8", "已选打印乡镇") + legendItem("#e8ecf3", "未选区域");
    }
    return legendItem("#c4d8f8", "已选县市") + legendItem("#e8ecf3", "未选县市");
  }

  /* 地图交互：提示、点选、缩放、平移 */
  function svgPoint(svg, clientX, clientY) {
    var pt = svg.createSVGPoint();
    pt.x = clientX; pt.y = clientY;
    var ctm = svg.getScreenCTM();
    if (!ctm) return { x: 0, y: 0 };
    var p = pt.matrixTransform(ctm.inverse());
    return { x: p.x, y: p.y };
  }

  function clampView(st) {
    if (st.zoom <= 1.001) { st.zoom = 1; st.tx = 0; st.ty = 0; return; }
    var minX = MAP_W * (1 - st.zoom), minY = MAP_H * (1 - st.zoom);
    st.tx = Math.min(0, Math.max(minX, st.tx));
    st.ty = Math.min(0, Math.max(minY, st.ty));
  }

  function zoomAround(key, clientX, clientY, factor) {
    var st = STATES[key], root = ROOTS[key];
    var svg = root.querySelector("svg.map-canvas");
    var p = svgPoint(svg, clientX, clientY);
    var oldK = st.zoom;
    var newK = Math.min(7, Math.max(1, oldK * factor));
    if (Math.abs(newK - oldK) < 0.0001) return;
    st.tx = p.x - (p.x - st.tx) * (newK / oldK);
    st.ty = p.y - (p.y - st.ty) * (newK / oldK);
    st.zoom = newK;
    clampView(st);
    updateMap(key);
  }

  function zoomCenter(key, factor) {
    var root = ROOTS[key];
    var svg = root.querySelector("svg.map-canvas");
    var r = svg.getBoundingClientRect();
    zoomAround(key, r.left + r.width / 2, r.top + r.height / 2, factor);
  }

  function resetZoom(key) {
    var st = STATES[key];
    st.zoom = 1; st.tx = 0; st.ty = 0;
    updateMap(key);
  }

  function attachMapEvents(key) {
    var root = ROOTS[key], st = STATES[key];
    var svg = root.querySelector("svg.map-canvas");
    var tip = root.querySelector("[data-tip]");
    var drag = { active: false, moved: false, sx: 0, sy: 0, tx: 0, ty: 0 };

    function tipPos(ev, text, sub) {
      if (!tip) return;
      var host = tip.offsetParent || root;
      var r = host.getBoundingClientRect();
      tip.innerHTML = esc(text) + (sub ? "<small>" + esc(sub) + "</small>" : "");
      tip.style.left = (ev.clientX - r.left) + "px";
      tip.style.top = (ev.clientY - r.top) + "px";
      tip.classList.add("show");
    }
    function hideTip() { if (tip) tip.classList.remove("show"); }

    svg.addEventListener("pointerdown", function (ev) {
      if (ev.button !== 0) return;
      drag.active = true;
      drag.moved = false;
      drag.sx = ev.clientX; drag.sy = ev.clientY;
      drag.tx = st.tx; drag.ty = st.ty;
    });
    window.addEventListener("pointermove", function (ev) {
      if (!drag.active) return;
      var dx = ev.clientX - drag.sx, dy = ev.clientY - drag.sy;
      if (!drag.moved && Math.abs(dx) + Math.abs(dy) > 4) drag.moved = true;
      if (!drag.moved) return;
      hideTip();
      var p0 = svgPoint(svg, drag.sx, drag.sy);
      var p1 = svgPoint(svg, ev.clientX, ev.clientY);
      st.tx = drag.tx + (p1.x - p0.x);
      st.ty = drag.ty + (p1.y - p0.y);
      clampView(st);
      updateMap(key);
    });
    window.addEventListener("pointerup", function () {
      if (!drag.active) return;
      drag.active = false;
      if (drag.moved) {
        svg._justDragged = true;
        setTimeout(function () { svg._justDragged = false; }, 60);
      }
    });

    svg.addEventListener("pointermove", function (ev) {
      if (drag.moved) return;
      var t = ev.target;
      if (st.scope === "town") {
        var tp = t.closest ? t.closest(".map-town") : null;
        if (tp) {
          var c = tp.getAttribute("data-c"), tn = tp.getAttribute("data-t");
          var on = st.towns.has(c + "|" + tn);
          tipPos(ev, c + " · " + tn, on ? "点击取消" : "点击加入打印区域");
          return;
        }
      } else {
        var hp = t.closest ? t.closest(".map-county-hit") : null;
        if (hp) {
          var cn = hp.getAttribute("data-c");
          tipPos(ev, cn, st.selected.has(cn) ? "点击取消" : "点击选中县市");
          return;
        }
      }
      hideTip();
    });
    svg.addEventListener("pointerleave", hideTip);

    svg.addEventListener("click", function (ev) {
      if (svg._justDragged) return;
      var t = ev.target;
      if (st.scope === "town") {
        var tp = t.closest ? t.closest(".map-town") : null;
        if (!tp) return;
        var c = tp.getAttribute("data-c"), tn = tp.getAttribute("data-t");
        var k = c + "|" + tn;
        if (st.towns.has(k)) {
          st.towns.delete(k);
          pushActivity(st, "取消打印乡镇：" + c + " " + tn);
        } else {
          st.towns.add(k);
          pushActivity(st, "加入打印乡镇：" + c + " " + tn);
        }
        invalidateC(st);
        render(key);
      } else {
        var hp = t.closest ? t.closest(".map-county-hit") : null;
        if (!hp) return;
        var cn = hp.getAttribute("data-c");
        toggleCounty(st, cn, key);
      }
    });

    svg.addEventListener("wheel", function (ev) {
      ev.preventDefault();
      zoomAround(key, ev.clientX, ev.clientY, ev.deltaY < 0 ? 1.16 : 1 / 1.16);
    }, { passive: false });

    Array.prototype.forEach.call(root.querySelectorAll("[data-zoom]"), function (btn) {
      btn.addEventListener("click", function () {
        var act = btn.getAttribute("data-zoom");
        if (act === "in") zoomCenter(key, 1.3);
        else if (act === "out") zoomCenter(key, 1 / 1.3);
        else resetZoom(key);
      });
    });
  }

  function invalidateC(st) {
    st.stepResult = false;
    st.stepGenerated = false;
  }

  function toggleCounty(st, name, key) {
    if (st.selected.has(name)) {
      st.selected.delete(name);
      Array.from(st.towns).forEach(function (tk) { if (tk.indexOf(name + "|") === 0) st.towns.delete(tk); });
      pushActivity(st, "取消县市：" + name);
    } else {
      st.selected.add(name);
      pushActivity(st, "选中县市：" + name);
    }
    if (!st.nameTouched) st.name = autoName(st);
    invalidateC(st);
    render(key);
  }

  function setPreset(key, preset) {
    var st = STATES[key];
    st.towns.clear();
    if (preset === "all") { st.selected = new Set(COUNTY_ORDER); pushActivity(st, "选择全台 22 县市"); }
    else if (preset === "north") { st.selected = new Set(["新北市", "臺北市", "桃園市"]); pushActivity(st, "套用预设选区：北北桃"); }
    else { st.selected = new Set(); pushActivity(st, "清空选区"); }
    if (!st.nameTouched) st.name = autoName(st);
    invalidateC(st);
    render(key);
    var label = preset === "all" ? "已选择全台 22 县市" : preset === "north" ? "已选择北北桃 3 县市" : "已清空选区";
    toast(key, label);
  }

  function removeChip(key, kind, value) {
    var st = STATES[key];
    if (kind === "county") {
      if (!st.selected.has(value)) return;
      st.selected.delete(value);
      Array.from(st.towns).forEach(function (tk) { if (tk.indexOf(value + "|") === 0) st.towns.delete(tk); });
      pushActivity(st, "取消县市：" + value);
    } else if (kind === "town") {
      if (!st.towns.has(value)) return;
      st.towns.delete(value);
      pushActivity(st, "取消打印乡镇：" + value.replace("|", " "));
    }
    if (!st.nameTouched) st.name = autoName(st);
    invalidateC(st);
    render(key);
  }

  function setScope(key, scope) {
    var st = STATES[key];
    if (st.scope === scope) return;
    st.scope = scope;
    pushActivity(st, scope === "town" ? "切换为乡镇打印区域" : "切换为县市选择");
    invalidateC(st);
    render(key);
  }

  function setLevel(key, level) {
    var st = STATES[key];
    if (!LEVEL_TEXT[level]) return;
    st.level = level;
    st.lines.village = (level === "village");
    st.lines.town = (level !== "county");
    st.lines.outer = true;
    pushActivity(st, "地图级别：" + LEVEL_TEXT[level]);
    invalidateC(st);
    render(key);
    toast(key, "地图级别已切为「" + LEVEL_TEXT[level] + "」，界线勾选已按默认惯例调整");
  }

  /* ----------------------------- 共用同步渲染 ----------------------------- */
  function syncTextInput(el, value) {
    if (document.activeElement !== el) el.value = value;
  }

  function renderShared(key) {
    var root = ROOTS[key], st = STATES[key];
    var svg = root.querySelector("svg.map-canvas");
    if (svg) {
      var sel = root.querySelector('select[data-act="era"]'); if (sel) sel.value = st.era;
      var selb = root.querySelector('select[data-act="basemap"]'); if (selb) selb.value = st.basemap;
      var chkL = root.querySelector('input[data-act="labels"]'); if (chkL) chkL.checked = st.labels;
    }
    Array.prototype.forEach.call(root.querySelectorAll('[data-act="scope"]'), function (btn) {
      var active = btn.getAttribute("data-v") === st.scope;
      btn.classList.toggle("active", active);
      if (btn.classList.contains("seg-btn") || btn.parentElement && btn.parentElement.classList.contains("seg")) btn.classList.toggle("active", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    });
    Array.prototype.forEach.call(root.querySelectorAll('[data-act="name"]'), function (el) { syncTextInput(el, st.name); });
    Array.prototype.forEach.call(root.querySelectorAll("[data-outname]"), function (el) { el.textContent = outputPng(st); });
    Array.prototype.forEach.call(root.querySelectorAll('[data-act="data"]'), function (el) { syncTextInput(el, st.data); });
    Array.prototype.forEach.call(root.querySelectorAll("[data-data-state]"), function (el) { el.textContent = dataStateText(st); });
    Array.prototype.forEach.call(root.querySelectorAll('[data-act="level"]'), function (el) { el.value = st.level; });
    Array.prototype.forEach.call(root.querySelectorAll('[data-act="scale"]'), function (el) {
      if (document.activeElement !== el) el.value = st.scale;
    });
    Array.prototype.forEach.call(root.querySelectorAll("[data-line-box]"), function (box) {
      var k = box.getAttribute("data-line-box");
      var cb = box.querySelector('[data-act="line"]');
      var sel = box.querySelector('[data-act="linew"]');
      if (cb) cb.checked = !!st.lines[k];
      if (sel) { sel.disabled = !st.lines[k]; sel.value = String(st.lines[k + "W"]); }
      box.classList.toggle("off", !st.lines[k]);
    });
    Array.prototype.forEach.call(root.querySelectorAll('[data-act="merge"]'), function (cb) { cb.checked = !!st.merge; });
    Array.prototype.forEach.call(root.querySelectorAll("[data-line-chip]"), function (el) { el.textContent = "线宽 " + lineValues(st); });
    Array.prototype.forEach.call(root.querySelectorAll("[data-json]"), function (el) { el.textContent = jsonText(st); });
    Array.prototype.forEach.call(root.querySelectorAll("[data-sum-count]"), function (el) { el.textContent = String(st.selected.size); });
    Array.prototype.forEach.call(root.querySelectorAll("[data-sum-level]"), function (el) { el.textContent = levelLabel(st); });
    Array.prototype.forEach.call(root.querySelectorAll("[data-sum-scale]"), function (el) { el.textContent = (Number(st.scale) || 0) + " m/px"; });
    Array.prototype.forEach.call(root.querySelectorAll("[data-sum-region]"), function (el) { el.textContent = regionLabel(st, false); });
    updateMap(key);
  }

  function chipHtmlCounty(c, compact) {
    var label = compact ? (SHORT[c] || c) : c;
    return '<span class="sel-chip" title="' + esc(c) + '">' + esc(label) +
      '<button type="button" data-act="remove-chip" data-kind="county" data-v="' + esc(c) + '" title="移除">×</button></span>';
  }
  function chipHtmlTown(tk, compact) {
    var parts = tk.split("|"), c = parts[0], t = parts[1] || "";
    var label = compact ? ((SHORT[c] || c) + "·" + t) : (c + "·" + t);
    return '<span class="sel-chip" title="' + esc(c + " " + t) + '">' + esc(label) +
      '<button type="button" data-act="remove-chip" data-kind="town" data-v="' + esc(tk) + '" title="移除">×</button></span>';
  }
  function emptyChips(msg) { return '<div class="empty-chips">' + esc(msg) + "</div>"; }

  /* ----------------------------- 方案 A ----------------------------- */
  function renderA() {
    var root = ROOTS.A, st = STATES.A;

    // 左侧选区卡：同时展示已选县市与已选乡镇，各自可移除
    var chips = root.querySelector("[data-chips]");
    var counties = selectedCounties(st);
    var towns = Array.from(st.towns);
    var html = "";
    counties.forEach(function (c) { html += chipHtmlCounty(c, true); });
    towns.forEach(function (tk) { html += chipHtmlTown(tk, true); });
    chips.innerHTML = html || emptyChips("尚未选择区域，点击地图县市开始");
    var countEl = root.querySelector("[data-count]");
    if (countEl) countEl.textContent = String(counties.length + towns.length);
    var note = root.querySelector("[data-left-note]");
    if (note) {
      note.textContent = st.scope === "town"
        ? "乡镇模式：点击地图上的乡镇加入打印区域；未选乡镇时默认打印整个所选县市。"
        : "县市模式：点击地图县市选中，再点一次取消；清空后保持空白底图状态。";
    }

    // 抽屉页签与结果区
    var drawer = root.querySelector("[data-drawer-panel]");
    drawer.classList.toggle("collapsed", !!st.drawerClosed);
    var toggle = drawer.querySelector('[data-act="drawer-toggle"]');
    if (toggle) { toggle.textContent = st.drawerClosed ? "+" : "−"; toggle.title = st.drawerClosed ? "展开设置" : "折叠设置"; }
    Array.prototype.forEach.call(root.querySelectorAll('[data-act="drawer-tab"]'), function (btn) {
      btn.classList.toggle("active", btn.getAttribute("data-v") === st.drawer);
    });
    var cfgBody = drawer.querySelector('[data-drawer="config"]');
    var resBody = drawer.querySelector('[data-drawer="result"]');
    if (cfgBody) cfgBody.hidden = st.drawer !== "config";
    if (resBody) resBody.hidden = st.drawer !== "result";
    var dot = drawer.querySelector("[data-result-dot]");
    if (dot) dot.hidden = !st.result;

    var emptyEl = drawer.querySelector("[data-result-empty]");
    var loadEl = drawer.querySelector("[data-result-loading]");
    var showEl = drawer.querySelector("[data-result-show]");
    if (emptyEl) emptyEl.hidden = st.generating || st.result;
    if (loadEl) loadEl.hidden = !st.generating;
    if (showEl) showEl.hidden = !(st.result && !st.generating);

    var btn = root.querySelector('[data-act="generate"]');
    if (btn) {
      btn.disabled = !!st.generating;
      btn.textContent = st.generating ? "绘制中…" : (st.result ? "重新生成地图" : "生成地图");
    }
  }

  function generateA() {
    var st = STATES.A;
    if (st.generating) return;
    clearTimeout(st.resultTimer);
    st.generating = true;
    st.drawer = "result";
    st.drawerClosed = false;
    render("A");
    toast("A", "开始绘制：正在模拟栅格化与自检…");
    st.resultTimer = setTimeout(function () {
      st.generating = false;
      st.result = true;
      pushActivity(st, "生成地图（示意 4.2 s）");
      render("A");
      toast("A", "生成完成：结果已显示在右侧「结果」页签");
    }, 950);
  }

  /* ----------------------------- 方案 B ----------------------------- */
  function renderB() {
    var root = ROOTS.B, st = STATES.B;
    var counties = selectedCounties(st);
    var towns = Array.from(st.towns);

    // 左栏：计数、地图卡片标题、县市复选清单
    var countPill = root.querySelector("[data-count]");
    if (countPill) countPill.textContent = "已选 " + counties.length;
    var grid = root.querySelector("[data-county-grid]");
    if (grid) {
      Array.prototype.forEach.call(grid.querySelectorAll(".county-check"), function (lb) {
        var c = lb.getAttribute("data-county-data");
        var cb = lb.querySelector("input");
        var on = st.selected.has(c);
        if (cb) cb.checked = on;
        lb.classList.toggle("on", on);
      });
    }
    var townCount = root.querySelector("[data-town-count]");
    if (townCount) townCount.textContent = towns.length ? "已选 " + towns.length + " 个乡镇" : "默认整县";
    var townChips = root.querySelector("[data-town-chips]");
    if (townChips) {
      townChips.innerHTML = towns.length
        ? towns.map(function (tk) { return chipHtmlTown(tk, false); }).join("")
        : '<span class="muted" style="font-size:11px">未指定乡镇 = 打印所选县市全部区域</span>';
    }
    var tip = root.querySelector("[data-left-tip]");
    if (tip) {
      tip.innerHTML = st.scope === "town"
        ? "当前是「乡镇打印区域」：在中间地图点击乡镇加入或取消，左侧标签可移除；不选乡镇则默认打印整个县市。"
        : "点击地图上的县市即可选中或取消；切到「乡镇打印区域」后，再点具体乡镇可生成 <b>town_filter</b>。";
    }

    // 地图标题与徽章
    var mapTitle = root.querySelector("[data-map-title]");
    if (mapTitle) mapTitle.textContent = st.scope === "town" ? "乡镇打印区域 · 点击乡镇选中 / 取消" : "县市选择 · 点击选中 / 取消";
    Array.prototype.forEach.call(root.querySelectorAll("[data-basemap-chip]"), function (el) { el.textContent = "底图 " + BASE_SHORT[st.basemap]; });

    // 最近操作
    var act = root.querySelector("[data-activity]");
    if (act) {
      if (!st.activity.length) {
        act.innerHTML = '<li><i></i><b>开始</b> 默认选中 新北市（2024 示例配置）</li>';
      } else {
        act.innerHTML = st.activity.map(function (a) {
          return '<li><i></i><b>' + esc(a.time) + '</b> ' + esc(a.text) + "</li>";
        }).join("");
      }
    }

    // 结果弹层
    var modal = root.querySelector("[data-result-modal]");
    if (modal) {
      if (st.modalOpen) {
        modal.hidden = false;
        var loading = modal.querySelector("[data-modal-loading]");
        var content = modal.querySelector("[data-modal-content]");
        if (loading) loading.hidden = !st.modalLoading;
        if (content) content.hidden = !!(st.modalLoading || !st.modalDone);
        var sub = modal.querySelector("[data-modal-sub]");
        if (sub) sub.textContent = "AutoDrawMap/output/" + outputPng(st);
        var modalTitle = modal.querySelector("[data-modal-title]");
        if (modalTitle) modalTitle.textContent = st.modalLoading ? "正在绘制地图…" : "地图已生成";
        var modalName = modal.querySelector("[data-modal-name]");
        if (modalName) modalName.textContent = outputPng(st);
        var modalRegion = modal.querySelector("[data-modal-region]");
        if (modalRegion) modalRegion.textContent = regionLabel(st, false);
        var modalLevel = modal.querySelector("[data-modal-level]");
        if (modalLevel) modalLevel.textContent = levelLabel(st);
      } else {
        modal.hidden = true;
      }
    }
    var genBtn = root.querySelector('.action-card [data-act="generate"]');
    if (genBtn) {
      genBtn.disabled = !!(st.modalOpen && st.modalLoading);
      genBtn.textContent = (st.modalOpen && st.modalLoading) ? "绘制中…" : "确认并生成地图";
    }
  }

  function openModal() {
    var st = STATES.B;
    st.modalOpen = true;
    st.modalLoading = true;
    st.modalDone = false;
    render("B");
  }
  function generateB() {
    var st = STATES.B;
    if (st.modalOpen && st.modalLoading) return;
    clearTimeout(st.resultTimer);
    st.modalOpen = true;
    st.modalLoading = true;
    st.modalDone = false;
    render("B");
    st.resultTimer = setTimeout(function () {
      st.modalLoading = false;
      st.modalDone = true;
      pushActivity(st, "生成地图（示意 4.2 s）");
      render("B");
    }, 950);
  }
  function closeModal() {
    var st = STATES.B;
    clearTimeout(st.resultTimer);
    st.modalOpen = false;
    st.modalLoading = false;
    st.modalDone = false;
    render("B");
  }

  /* ----------------------------- 方案 C ----------------------------- */
  function renderC() {
    var root = ROOTS.C, st = STATES.C;
    var meta = STEP_META[st.step];
    var counties = selectedCounties(st);
    var towns = Array.from(st.towns);

    root.setAttribute("data-step", String(st.step));
    Array.prototype.forEach.call(root.querySelectorAll('.c-step[data-act="step"]'), function (btn) {
      var n = Number(btn.getAttribute("data-v"));
      btn.classList.toggle("active", n === st.step);
      btn.classList.toggle("done", n < st.step);
    });
    Array.prototype.forEach.call(root.querySelectorAll("[data-c-pane]"), function (pane) {
      pane.classList.toggle("active", Number(pane.getAttribute("data-c-pane")) === st.step);
    });
    var setTxt = function (sel, val) {
      var el = root.querySelector(sel);
      if (el) el.textContent = val;
    };
    setTxt("[data-c-eyebrow]", meta.eyebrow);
    setTxt("[data-c-title]", meta.title);
    setTxt("[data-c-step-pill]", meta.pill);
    setTxt("[data-c-lead]", meta.lead);
    setTxt("[data-c-map-title]", meta.mapTitle);
    setTxt("[data-c-map-sub]", meta.mapSub);

    // 地图舞台徽章
    var badge = root.querySelector("[data-c-stage-badge]");
    if (badge) {
      var parts = [];
      parts.push(counties.length ? "县市 " + counties.length + " 个" : "未选县市");
      if (towns.length) parts.push("乡镇 " + towns.length + " 个");
      if (st.scope === "town") parts.push("乡镇点选模式");
      badge.innerHTML = "当前已选 <b>" + esc(parts.join(" · ")) + "</b>";
    }

    // Step 1：选项胶囊、清单、已选标签
    Array.prototype.forEach.call(root.querySelectorAll("[data-c-county-grid] .c-county-pill"), function (btn) {
      var c = btn.getAttribute("data-c");
      btn.classList.toggle("on", st.selected.has(c));
    });
    var chipsBox = root.querySelector("[data-chips]");
    if (chipsBox) {
      if (st.scope === "town") {
        chipsBox.innerHTML = towns.length ? towns.map(function (tk) { return chipHtmlTown(tk, false); }).join("") : emptyChips("尚未选择乡镇，将默认打印整个县市");
      } else {
        chipsBox.innerHTML = counties.length ? counties.map(function (c) { return chipHtmlCounty(c, false); }).join("") : emptyChips("尚未选择县市（空白底图）");
      }
    }
    setTxt("[data-c-sel-title]", st.scope === "town" ? "已选打印乡镇" : "已选县市");
    setTxt("[data-c-sel-count]", st.scope === "town" ? towns.length + " 个" : counties.length + " 个");
    setTxt("[data-c-scope-note]", st.scope === "town"
      ? "当前为「乡镇打印区域」：点击地图上的乡镇加入打印区域；未选乡镇时默认打印整个所选县市。"
      : "当前为「县市选择」：点击地图任一县市即可选中或取消；清空后不默认全台。");

    // Step 2：级别卡状态
    Array.prototype.forEach.call(root.querySelectorAll("[data-act='level-card']"), function (btn) {
      btn.classList.toggle("active", btn.getAttribute("data-v") === st.level);
    });

    // Step 3：确认清单 / 加载 / 结果
    var loading = root.querySelector("[data-c-loading]");
    var review = root.querySelector("[data-c-review]");
    var result = root.querySelector("[data-c-result]");
    if (loading) loading.hidden = !st.stepGenerating;
    if (review) review.hidden = !!(st.stepGenerating || st.stepResult);
    if (result) result.hidden = !(st.stepResult && !st.stepGenerating);

    var revRegion = root.querySelector('[data-c-rev="region"]');
    if (revRegion) {
      var rtxt = counties.length ? countyReviewText(counties) : "未选择县市（空白底图，仍可画界线）";
      if (towns.length) rtxt += "<br>打印区域：" + towns.map(function (tk) { return esc(tk.replace("|", " · ")); }).join("、");
      revRegion.innerHTML = rtxt;
    }
    var revLevel = root.querySelector('[data-c-rev="level"]');
    if (revLevel) revLevel.innerHTML = "<b>" + esc(levelLabel(st)) + "</b>（" + (st.level === "village" ? "填色与匹配到村里" : st.level === "township" ? "填色与匹配到乡镇" : "只画县市外轮廓") + "）";
    var revData = root.querySelector('[data-c-rev="data"]');
    if (revData) {
      var paths = dataPaths(st);
      if (!paths.length) revData.innerHTML = "留空 · 空白底图（不读取得票表）";
      else revData.innerHTML = "<b>" + paths.length + " 个路径</b><br>" + paths.map(function (p) { return esc(p); }).join("<br>");
    }
    var revScale = root.querySelector('[data-c-rev="scale"]');
    if (revScale) revScale.innerHTML = esc((Number(st.scale) || 20) + " 米/像素") + " · 输出名称 <b>" + esc(outputPng(st)) + "</b>";
    var revLines = root.querySelector('[data-c-rev="lines"]');
    if (revLines) revLines.textContent = lineSummary(st);
    var revOut = root.querySelector('[data-c-rev="output"]');
    if (revOut) revOut.innerHTML = "AutoDrawMap/output/<b>" + esc(outputPng(st)) + "</b>";

    var resFile = root.querySelector("[data-c-res-file]");
    if (resFile) resFile.textContent = outputPng(st);
    var outPath2 = root.querySelector("[data-c-res-path]");
    // 底部摘要条
    var foot = root.querySelector("[data-c-foot-sum]");
    if (foot) {
      var segs = [];
      segs.push("<span>选区 <b>" + esc(regionLabel(st, true)) + "</b></span>");
      if (towns.length) segs.push("<span>乡镇 <b>" + towns.length + " 个</b></span>");
      segs.push("<span>级别 <b>" + esc(levelLabel(st)) + "</b></span>");
      segs.push("<span>线宽 <b>" + esc(lineValues(st)) + "</b></span>");
      segs.push("<span>输出 <b>" + esc(outputPng(st)) + "</b></span>");
      foot.innerHTML = segs.join('<i class="sep"></i>');
    }
    var backBtn = root.querySelector("[data-c-back]");
    var nextBtn = root.querySelector("[data-c-next]");
    if (backBtn) {
      backBtn.disabled = st.step === 1;
      backBtn.style.opacity = st.step === 1 ? ".45" : "1";
      backBtn.style.cursor = st.step === 1 ? "not-allowed" : "pointer";
    }
    if (nextBtn) {
      nextBtn.disabled = !!st.stepGenerating;
      if (st.step < 3) nextBtn.textContent = "下一步";
      else if (st.stepGenerating) nextBtn.textContent = "绘制中…";
      else if (st.stepResult) nextBtn.textContent = "查看结果";
      else nextBtn.textContent = "生成地图";
    }
    var genBtns = root.querySelectorAll('[data-act="generate"]');
    Array.prototype.forEach.call(genBtns, function (b) { b.disabled = !!st.stepGenerating; });
  }

  function countyReviewText(names) {
    if (names.length === 22) return "<b>全台 22 县市</b>";
    return "<b>" + names.length + " 个县市</b>：" + names.map(esc).join("、");
  }

  function goStep(n) {
    var st = STATES.C;
    if (n < 1 || n > 3) return;
    st.step = n;
    render("C");
  }

  function generateC() {
    var st = STATES.C;
    if (st.stepGenerating) return;
    clearTimeout(st.stepTimer);
    st.stepGenerating = true;
    st.stepResult = false;
    st.stepGenerated = false;
    st.step = 3;
    render("C");
    st.stepTimer = setTimeout(function () {
      st.stepGenerating = false;
      st.stepResult = true;
      st.stepGenerated = true;
      pushActivity(st, "生成地图（示意 4.2 s）");
      render("C");
      toast("C", "生成完成：结果已显示在右侧步骤卡内");
    }, 950);
  }

  function nextC() {
    var st = STATES.C;
    if (st.stepGenerating) return;
    if (st.step < 3) { st.step += 1; render("C"); return; }
    if (!st.stepResult && !st.stepGenerated) { generateC(); return; }
    if (st.stepResult) toast("C", "示意：实际环境将打开 output/" + outputPng(st));
  }
  function backC() {
    var st = STATES.C;
    if (st.step > 1) { st.step -= 1; render("C"); }
  }

  /* ----------------------------- 统一渲染入口 ----------------------------- */
  function render(key) {
    renderShared(key);
    if (key === "A") renderA();
    else if (key === "B") renderB();
    else if (key === "C") renderC();
  }
  function renderAll() { ["A", "B", "C"].forEach(render); }

  /* ----------------------------- 事件绑定 ----------------------------- */
  function applyEra(key, era) {
    var st = STATES[key];
    st.era = era;
    if (ERA_TO_BASE[era]) {
      st.basemap = ERA_TO_BASE[era];
      if (ERA_DATA[era]) st.data = ERA_DATA[era];
      invalidateC(st);
      render(key);
      toast(key, "已套用 " + era + " 立委预设：底图 " + st.basemap + "，并自动填入数据路径");
    } else {
      render(key);
    }
  }

  function handleClick(key, ev) {
    var root = ROOTS[key], st = STATES[key];
    var el = ev.target.closest ? ev.target.closest("[data-act]") : null;
    if (!el || !root.contains(el)) return;
    var act = el.getAttribute("data-act");
    var v = el.getAttribute("data-v");

    if (act === "scope") { setScope(key, v); }
    else if (act === "preset") { setPreset(key, v); }
    else if (act === "remove-chip") { removeChip(key, el.getAttribute("data-kind"), el.getAttribute("data-v")); }
    else if (act === "drawer-tab") { st.drawer = v; if (st.drawerClosed) st.drawerClosed = false; render(key); }
    else if (act === "drawer-toggle") { st.drawerClosed = !st.drawerClosed; render(key); }
    else if (act === "generate") {
      if (key === "A") generateA();
      else if (key === "B") generateB();
      else generateC();
    }
    else if (act === "fill-data") {
      st.data = SAMPLE_DATA; invalidateC(st); pushActivity(st, "填入 2024 新北示例数据路径"); render(key);
      toast(key, "已填入 2024 立委不分区示例数据路径（示意）");
    }
    else if (act === "clear-data") {
      st.data = ""; invalidateC(st); pushActivity(st, "清空数据路径（空白底图）"); render(key);
      toast(key, "已清空数据来源：将输出空白底图");
    }
    else if (act === "reset") {
      resetDemo(key);
    }
    else if (act === "download-json") {
      toast(key, "示意：将由服务端下载 " + outputPng(st).replace(".png", ".json"));
    }
    else if (act === "copy-json") {
      var text = jsonText(st);
      var ok = false;
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(function () {}, function () {});
          ok = true;
        }
      } catch (e) { ok = false; }
      toast(key, ok ? "配置 JSON 已复制到剪贴板" : "配置 JSON 已生成（示意环境未授权剪贴板）");
    }
    else if (act === "open-png") {
      toast(key, "示意：将打开 output/" + outputPng(st));
    }
    else if (act === "edit-config") {
      st.drawer = "config"; render("A");
    }
    else if (act === "close-modal") {
      if (key === "B") closeModal();
    }
    else if (act === "county-pill") {
      toggleCounty(st, el.getAttribute("data-c"), key);
    }
    else if (act === "level-card") {
      setLevel(key, v);
    }
    else if (act === "step") {
      goStep(Number(v));
    }
    else if (act === "c-back") { backC(); }
    else if (act === "c-next") { nextC(); }
    else if (act === "new-map") {
      st.stepResult = false; st.stepGenerated = false; st.step = 1; render("C");
      toast("C", "已回到第 1 步，可调整选区后再次生成");
    }
  }

  function handleChange(key, ev) {
    var root = ROOTS[key], st = STATES[key], el = ev.target;
    var act = el.getAttribute("data-act");
    if (!act) return;
    if (act === "era") { applyEra(key, el.value); }
    else if (act === "basemap") {
      st.basemap = el.value;
      st.era = "custom";
      invalidateC(st);
      pushActivity(st, "底图切换：" + BASE_TEXT[st.basemap]);
      render(key);
      toast(key, "底图版本已切换为 " + BASE_TEXT[st.basemap]);
    }
    else if (act === "labels") {
      st.labels = el.checked; updateMap(key);
    }
    else if (act === "level") { setLevel(key, el.value); }
    else if (act === "line") {
      var lk = el.getAttribute("data-line");
      st.lines[lk] = el.checked;
      invalidateC(st);
      pushActivity(st, (el.checked ? "开启" : "关闭") + (lk === "village" ? "村里界" : lk === "town" ? "乡镇界" : "县市外轮廓"));
      render(key);
    }
    else if (act === "linew") {
      var lw = el.getAttribute("data-line");
      st.lines[lw + "W"] = Number(el.value) || 1;
      invalidateC(st);
      render(key);
    }
    else if (act === "merge") {
      st.merge = el.checked; invalidateC(st);
      pushActivity(st, st.merge ? "开启合并所选县市" : "关闭合并所选县市");
      render(key);
    }
    else if (act === "county-check") {
      toggleCounty(st, el.value, key);
    }
    else if (act === "scope") { setScope(key, el.value); }
  }

  function handleInput(key, ev) {
    var root = ROOTS[key], st = STATES[key], el = ev.target;
    var act = el.getAttribute("data-act");
    if (!act) return;
    if (act === "name") {
      st.name = el.value;
      st.nameTouched = el.value.trim() !== autoName(st);
      invalidateC(st);
      // 只更新文本型派生展示，不回写当前输入框
      Array.prototype.forEach.call(root.querySelectorAll("[data-outname]"), function (n) { n.textContent = outputPng(st); });
      Array.prototype.forEach.call(root.querySelectorAll("[data-json]"), function (n) { n.textContent = jsonText(st); });
      if (key === "B") renderB();
      if (key === "C") renderC();
    }
    else if (act === "data") {
      st.data = el.value;
      invalidateC(st);
      Array.prototype.forEach.call(root.querySelectorAll("[data-data-state]"), function (n) { n.textContent = dataStateText(st); });
      Array.prototype.forEach.call(root.querySelectorAll("[data-json]"), function (n) { n.textContent = jsonText(st); });
      if (key === "C") renderC();
    }
    else if (act === "scale") {
      var n = parseFloat(el.value);
      if (isFinite(n) && n > 0) {
        st.scale = n;
        invalidateC(st);
        Array.prototype.forEach.call(root.querySelectorAll("[data-sum-scale]"), function (x) { x.textContent = st.scale + " m/px"; });
        Array.prototype.forEach.call(root.querySelectorAll("[data-json]"), function (x) { x.textContent = jsonText(st); });
        if (key === "C") renderC();
      }
    }
  }

  function resetDemo(key) {
    var root = ROOTS[key], old = STATES[key];
    clearTimeout(old.resultTimer);
    clearTimeout(old.stepTimer);
    var fresh = makeInitial();
    Object.keys(fresh).forEach(function (k) { old[k] = fresh[k]; });
    pushActivity(old, "重置为默认配置");
    render(key);
    toast(key, "已重置为默认配置：新北市 · 2024 示例样式");
  }

  /* ----------------------------- 初始化 ----------------------------- */
  function initCountyGridB() {
    var grid = ROOTS.B.querySelector("[data-county-grid]");
    if (!grid) return;
    grid.innerHTML = COUNTY_ORDER.map(function (c) {
      return '<label class="county-check" data-county-data="' + esc(c) + '">' +
        '<input type="checkbox" data-act="county-check" value="' + esc(c) + '">' +
        "<span>" + esc(c) + "</span></label>";
    }).join("");
  }

  function initCountyGridC() {
    var grid = ROOTS.C.querySelector("[data-c-county-grid]");
    if (!grid) return;
    grid.innerHTML = COUNTY_ORDER.map(function (c) {
      return '<button type="button" class="c-county-pill" data-act="county-pill" data-c="' + esc(c) + '" title="' + esc(c) + '">' + esc(SHORT[c] || c) + "</button>";
    }).join("");
  }

  function init() {
    if (typeof TW_COUNTIES === "undefined" || typeof TW_TOWNS === "undefined") return;
    ["A", "B", "C"].forEach(function (key) {
      var root = ROOTS[key];
      if (!root) return;
      mountMap(key);
      root.addEventListener("click", function (ev) { handleClick(key, ev); });
      root.addEventListener("change", function (ev) { handleChange(key, ev); });
      root.addEventListener("input", function (ev) { handleInput(key, ev); });
      // 防止演示中的输入框回车触发意外提交
      root.addEventListener("keydown", function (ev) {
        if (ev.key === "Enter" && ev.target && ev.target.tagName === "INPUT") ev.preventDefault();
      });
    });
    initCountyGridB();
    initCountyGridC();
    renderAll();
    initSchemeTabs();
  }

  function initSchemeTabs() {
    var tabs = document.querySelectorAll("[data-scheme-tab]");
    var panels = document.querySelectorAll(".scheme-panel");
    Array.prototype.forEach.call(tabs, function (tab) {
      tab.addEventListener("click", function () {
        var key = tab.getAttribute("data-scheme-tab");
        Array.prototype.forEach.call(tabs, function (t) { t.classList.toggle("active", t === tab); });
        Array.prototype.forEach.call(panels, function (p) { p.classList.toggle("active", p.getAttribute("data-scheme") === key); });
      });
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
