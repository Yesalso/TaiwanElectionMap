/* ==========================================================
 * seatboard.js —— 立法院席次看板（半圆点阵 + 分区点阵）
 * 版面复刻目标截图（959×826）比例：
 *   上半：6 圈同心半圆，外半径 R，圈半径 0.489R..1.0R 等差；
 *         各圈点数 12/15/17/20/23/26（共 113）；每圈端点落在底边、等角分布；
 *         所有点按 x 排序后自左至右连续填色（蓝左 → 小党 → 绿右）。
 *   下半：表格 3 栏——左「不分區 34」+ 左下「山地 3 / 平地 3」，右「區域 73」。
 *         所有点与半圆同半径；不分區/區域按「x 排序（同列再按 y）」自左向右填色，
 *         因此形成目标图那样的左蓝右绿竖列，小党落在右侧列底部。
 * 数据来源：
 *   區域立委 73 席 —— 由地图当前 era 的填色实时统计（未填色计为「未填」灰点）
 *   不分區 34 / 山地原住民 3 / 平地原住民 3 —— 地图无对应选区，提供可编辑配置
 * 纯前端、file:// 可用。
 * ========================================================== */
(function (global) {
  "use strict";

  var NS = "http://www.w3.org/2000/svg";
  // 与网页 --font 保持一致（css/map.css :root --font），避免看板字体与界面不统一
  var FONT = '"GenSekiGothic TW","GenSekiGothic TW TTF","源石黑體","Microsoft JhengHei","PingFang TC","Noto Sans TC","Microsoft YaHei",sans-serif';

  // 席位纯色（按目标截图实测取色：蓝 #3F48CC / 绿 #22B14C / 粉 #F24E8C / 橙 #F68423 / 黑 #1F1F1F）
  var SEAT_COLOR = {
    kuomintang: "#3F48CC", // 蓝（目标图左侧）
    tpp:        "#F24E8C", // 粉（目标图右侧小党）
    soong:      "#F68423", // 橙
    newparty:   "#FFD700", // 黄
    puan:       "#D6457A",
    tsu:        "#C98A4B",
    ntsu:       "#D4C22B",
    independent:"#1F1F1F", // 黑
    dpp:        "#22B14C", // 绿（目标图右侧）
    unfilled:   "#808080"  // 未填色（灰点）
  };
  // 从左到右的党派顺序：蓝 → 小党 → 绿（目标图蓝左绿右）；未填色排在绿之前
  var SEAT_ORDER = ["kuomintang", "puan", "tsu", "ntsu", "newparty", "independent", "soong", "tpp", "dpp"];
  var PARTIES = [
    { scheme: "kuomintang", name: "國民黨" },
    { scheme: "dpp",        name: "民進黨" },
    { scheme: "tpp",        name: "民眾黨" },
    { scheme: "soong",      name: "親民黨" },
    { scheme: "newparty",   name: "新黨" },
    { scheme: "puan",       name: "無黨聯盟" },
    { scheme: "tsu",        name: "台聯" },
    { scheme: "ntsu",       name: "時力" },
    { scheme: "independent",name: "無黨籍" }
  ];
  var SLOTS = { atlarge: 34, mountain: 3, plain: 3 };
  var DEFAULT_CFG = {
    kuomintang: { atlarge: 20, mountain: 2, plain: 2 },
    dpp:        { atlarge: 12, mountain: 0, plain: 0 },
    tpp:        { atlarge: 2,  mountain: 1, plain: 0 },
    soong:      { atlarge: 0,  mountain: 0, plain: 1 }
  };

  // 画布：宽度不变；半圆放大到与下方表格左右边线等宽，故画布相应加高
  var TOTAL_W = 400;
  // 表格（保持目标图比例；下方 y 让出放大后的半圆）
  var TX = 14, TY = 231, TW = TOTAL_W - TX * 2, TH = 165;
  var TOTAL_H = TY + TH + 15;
  var BG = "#FFFFFF";          // 看板背景（配合网页白卡片）
  var PANEL = "#FFFFFF";       // 半圆区白底
  var INK = "#111111";         // 深字（贴近目标图黑字）
  var RULE = "#141414";        // 表格线（目标图近纯黑）

  // ---- 版面（半圆点阵外缘 = 表格左右边线，视觉等宽）----
  var SC = TOTAL_W / 959;
  var HEMI_CX = TOTAL_W / 2;
  var HEMI_DOT_R = 7.4;                  // 半圆点半径（随半圆放大，保持目标图密排比例）
  var HEMI_R = TW / 2 - HEMI_DOT_R;      // 外圈点外缘正好落在表格左右边线
  var HEMI_CY = 23 + HEMI_R;             // 半圆底边中心 y（顶部留白同目标图比例）
  var HEMI_R0 = 0.489;                   // 内圈 / 外圈半径比（实测 0.489..1.0 等差）
  var DOT_R = 6.0;                       // 下方表格点半径（略小于半圆，配合表格间距）
  var HEADS = 6;
  var TARGET_RING_COUNTS = [12, 15, 17, 20, 23, 26]; // 113 席目标图实测各圈点数

  var XDIV = 192;                // 左右分栏线（左栏 178 / 右栏 194）
  var YSPLIT = TY + 119;         // 左栏「不分區 / 原住民」分界线
  var XSUB = 104;                // 原住民「山地 / 平地」分界线

  var state = { regionSeats: [], cfg: null, era: "" };

  function $(id) { return document.getElementById(id); }
  function el(tag, attrs, text) {
    var e = document.createElementNS(NS, tag);
    if (attrs) Object.keys(attrs).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (text != null) e.textContent = text;
    return e;
  }
  function colorOf(scheme) { return SEAT_COLOR[scheme] || SEAT_COLOR.unfilled; }
  function clampInt(v, lo, hi) {
    v = parseInt(v, 10); if (!isFinite(v)) v = 0;
    return Math.max(lo, Math.min(hi, v));
  }
  function sum(arr) { var s = 0; for (var i = 0; i < arr.length; i++) s += arr[i]; return s; }

  // ---------------- 配置持久化 ----------------
  function loadCfg() {
    var o = null;
    try {
      var raw = global.localStorage && global.localStorage.getItem("webfill_seatboard_cfg_v1");
      if (raw) o = JSON.parse(raw);
    } catch (e) {}
    if (!o || typeof o !== "object") o = DEFAULT_CFG;
    var out = {};
    PARTIES.forEach(function (p) {
      var r = o[p.scheme] || {};
      out[p.scheme] = {
        atlarge: clampInt(r.atlarge, 0, SLOTS.atlarge),
        mountain: clampInt(r.mountain, 0, SLOTS.mountain),
        plain: clampInt(r.plain, 0, SLOTS.plain)
      };
    });
    return out;
  }
  function saveCfg() {
    try { if (global.localStorage) global.localStorage.setItem("webfill_seatboard_cfg_v1", JSON.stringify(state.cfg)); }
    catch (e) {}
  }
  function groupTotal(group) {
    var n = 0;
    PARTIES.forEach(function (p) { n += state.cfg[p.scheme][group]; });
    return n;
  }

  // ---------------- 席次汇总 ----------------
  function buildSeats() {
    var seq = [];
    state.regionSeats.forEach(function (s) { seq.push(s.scheme || "unfilled"); });
    ["atlarge", "mountain", "plain"].forEach(function (g) {
      PARTIES.forEach(function (p) {
        var n = state.cfg[p.scheme][g] || 0;
        for (var i = 0; i < n; i++) seq.push(p.scheme);
      });
    });
    // 总席次 = 區域 73 + 不分區 + 山地 + 平地；不做固定 113 补位/截断，
    // 让看板顶部数字与圆点数始终等于当前配置的总席次。
    // 按党派排序：国民党最左、民进党最右、未填色（灰）排在民进党之前
    var rank = {};
    SEAT_ORDER.forEach(function (s, i) { rank[s] = i; });
    rank.unfilled = 7.5;
    seq.sort(function (a, b) { return (rank[a] == null ? 99 : rank[a]) - (rank[b] == null ? 99 : rank[b]); });
    return seq;
  }

  // ---------------- 半圆点阵（目标图：6 圈同心半圆，端点落在底边） ----------------
  function ringTotal(n) {
    if (n <= 16) return 1;
    if (n <= 40) return 2;
    var k = Math.round((1 + Math.sqrt(1 + 0.966 * n)) / 2);
    return Math.max(3, Math.min(12, k));      // 113 席 → 6 圈（目标图实测）
  }
  function ringRadii(k) {
    if (k === 1) return [0.80];
    if (k === 2) return [0.58, 0.95];
    var out = [];
    for (var i = 0; i < k; i++) out.push(HEMI_R0 + (1 - HEMI_R0) * i / (k - 1));
    return out;
  }
  function ringCounts(n, rr) {
    // 113 席：目标图实测各圈点数（自内向外 12/15/17/20/23/26）
    if (n === 113 && rr.length === HEADS) return TARGET_RING_COUNTS.slice();
    // 一般席次：按半径权重最大余数法分配，总数精确 = n
    var sumR = sum(rr), quota = rr.map(function (r) { return n * r / sumR; });
    var cnt = quota.map(function (q) { return Math.floor(q + 1e-9); });
    var left = n - sum(cnt);
    var order = quota.map(function (q, i) { return { i: i, frac: q - cnt[i] }; })
      .sort(function (a, b) { return b.frac - a.frac; });
    for (var j = 0; j < left && j < order.length; j++) cnt[order[j].i]++;
    while (left > 0) { cnt[cnt.length - 1]++; left--; }
    return cnt;
  }
  function hemicycleSlots(n, cx, cy, R) {
    var rr = ringRadii(ringTotal(n));
    var counts = ringCounts(n, rr);
    var pts = [], guard = 0;
    while (sum(counts) !== n && guard++ < 80) {   // 极端席次兜底：补/削最外圈
      counts[counts.length - 1] += (sum(counts) < n ? 1 : -1);
    }
    for (var i = 0; i < rr.length; i++) {
      var cnt = counts[i], rad = rr[i] * R;
      if (cnt <= 0) continue;
      for (var j = 0; j < cnt; j++) {
        // 端点落在底边（0° / 180°），各点等角分布
        var th = cnt === 1 ? Math.PI / 2 : Math.PI * (1 - j / (cnt - 1));
        pts.push({ x: cx + rad * Math.cos(th), y: cy - rad * Math.sin(th) });
      }
    }
    // 全部点按 x 排序：党派自左向右连续分块（蓝左 → 小党 → 绿右）
    pts.sort(function (a, b) { return (a.x - b.x) || (a.y - b.y); });
    return pts;
  }

  // ---------------- 下方分区点阵 ----------------
  // 通用按行容量比例分色（供原住民单行格使用）
  function groupsOf(seq) {
    var out = [], prev = null;
    for (var i = 0; i < seq.length; i++) {
      if (out.length && out[out.length - 1].scheme === seq[i]) out[out.length - 1].count++;
      else out.push({ scheme: seq[i], count: 1 });
    }
    return out;
  }
  function distributeToRows(c, caps, total) {
    var q = caps.map(function (cap) { return c * cap / total; });
    var base = q.map(function (v) { return Math.floor(v + 1e-9); });
    var left = c - sum(base);
    var order = q.map(function (v, i) { return { i: i, frac: v - base[i] }; })
      .sort(function (a, b) { return (b.frac - a.frac) || (b.i - a.i); });
    for (var k = 0; k < left && k < order.length; k++) base[order[k].i]++;
    return base;
  }
  function paintRows(rows, seq) {
    // rows: [{ y, xs:[...] }]；返回 {x,y,fill}
    var caps = rows.map(function (r) { return r.xs.length; });
    var total = sum(caps);
    var groups = groupsOf(seq);
    var rowSlots = rows.map(function () { return []; });
    groups.forEach(function (g) {
      var alloc = distributeToRows(g.count, caps, total);
      for (var r = 0; r < rows.length; r++) {
        for (var k = 0; k < alloc[r]; k++) rowSlots[r].push(g.scheme);
      }
    });
    var out = [];
    for (var r = 0; r < rows.length; r++) {
      for (var c = 0; c < rows[r].xs.length && c < rowSlots[r].length; c++) {
        out.push({ x: rows[r].xs[c], y: rows[r].y, scheme: rowSlots[r][c] });
      }
    }
    return out;
  }
  // 按 x 排序、同一列按 y（asc/desc）排序后依次填色；目标图分区点阵即此规则
  function paintByX(rows, seq, descY) {
    var slots = [];
    for (var r = 0; r < rows.length; r++) {
      for (var c = 0; c < rows[r].xs.length; c++) slots.push({ x: rows[r].xs[c], y: rows[r].y });
    }
    slots.sort(function (a, b) {
      return (a.x - b.x) || (descY ? (b.y - a.y) : (a.y - b.y));
    });
    for (var i = 0; i < slots.length; i++) slots[i].scheme = seq[i] || "unfilled";
    return slots;
  }
  function spreadX(x0, x1, cnt) {
    var xs = [];
    if (cnt <= 0) return xs;
    if (cnt === 1) return [(x0 + x1) / 2];
    for (var i = 0; i < cnt; i++) xs.push(x0 + (x1 - x0) * i / (cnt - 1));
    return xs;
  }
  // 不分區 34 席：目标图 4 行 [8,9,9,8]，固定 9 列对齐（首行右缩一格、末行左齐）
  function atlargeRows(n) {
    var x0 = TX + 19.8, dx = 17.74, y0 = TY + 33.0, dy = 20.67;
    var caps, offsets;
    if (n === 34) { caps = [8, 9, 9, 8]; offsets = [1, 0, 0, 0]; }
    else {
      var rows = Math.max(1, Math.ceil(n / 9));
      var base = Math.floor(n / rows), extra = n % rows;
      caps = []; offsets = [];
      for (var r = 0; r < rows; r++) { caps.push(base + (r < extra ? 1 : 0)); offsets.push(0); }
    }
    return caps.map(function (cnt, r) {
      var xs = [];
      for (var c = 0; c < cnt; c++) xs.push(x0 + (offsets[r] + c) * dx);
      return { y: y0 + r * dy, xs: xs };
    });
  }
  // 區域 73 席：目标图 8 行 [10,9,9,9,9,9,9,9]，每行在左右边界间等距铺满
  function regionRows(n) {
    var x0 = TX + 186.4, x1 = TX + 362.5, y0 = TY + 33.0, y1 = TY + 155.0;
    var rows = 8, caps;
    if (n === 73) caps = [10, 9, 9, 9, 9, 9, 9, 9];
    else {
      var base = Math.floor(n / rows), extra = n % rows;
      caps = [];
      for (var r = 0; r < rows; r++) caps.push(base + (r < extra ? 1 : 0));
    }
    return caps.map(function (cnt, r) {
      var y = rows === 1 ? y0 : y0 + (y1 - y0) * r / (rows - 1);
      return { y: y, xs: spreadX(x0, x1, cnt) };
    });
  }

  // ---------------- 绘制 ----------------
  function drawCircles(g, slots, r) {
    for (var i = 0; i < slots.length; i++) {
      g.appendChild(el("circle", {
        cx: slots[i].x.toFixed(2), cy: slots[i].y.toFixed(2), r: r.toFixed(2),
        fill: slots[i].fill || colorOf(slots[i].scheme || "unfilled")
      }));
    }
  }
  function label(g, x, y, text, size, opts) {
    opts = opts || {};
    g.appendChild(el("text", {
      x: x, y: y, "text-anchor": opts.anchor || "middle",
      "font-family": FONT, "font-size": size, "font-weight": opts.weight || 800,
      fill: opts.fill || INK, "letter-spacing": opts.ls || 0
    }, text));
  }
  function rect(g, x, y, w, h, opts) {
    opts = opts || {};
    g.appendChild(el("rect", {
      x: x, y: y, width: w, height: h,
      fill: opts.fill || "none",
      stroke: opts.stroke || "none",
      "stroke-width": opts.sw || 1
    }));
  }
  function line(g, x1, y1, x2, y2, color, w) {
    g.appendChild(el("line", { x1: x1, y1: y1, x2: x2, y2: y2, stroke: color || RULE, "stroke-width": w || 1.5 }));
  }

  function partyRank() {
    var rank = {};
    SEAT_ORDER.forEach(function (s, i) { rank[s] = i; });
    rank.unfilled = 7.5;
    return rank;
  }
  function sortByParty(arr) {
    var rank = partyRank();
    return arr.slice().sort(function (a, b) {
      return (rank[a] == null ? 99 : rank[a]) - (rank[b] == null ? 99 : rank[b]);
    });
  }

  function buildSVGInner() {
    var seq = buildSeats();
    var s = el("svg", {
      xmlns: NS, viewBox: "0 0 " + TOTAL_W + " " + TOTAL_H,
      width: TOTAL_W, height: TOTAL_H, "font-family": FONT
    });
    rect(s, 0, 0, TOTAL_W, TOTAL_H, { fill: BG });

    // ---- 上半：6 圈同心半圆点阵（113 席） ----
    var slots = hemicycleSlots(seq.length, HEMI_CX, HEMI_CY, HEMI_R);
    var drew = [];
    for (var i = 0; i < slots.length; i++) {
      drew.push({ x: slots[i].x, y: slots[i].y, scheme: seq[i] || "unfilled" });
    }
    drawCircles(s, drew, HEMI_DOT_R);
    // 席次数：底部中央，数字下缘略低于半圆圆心（贴近目标图）
    label(s, HEMI_CX, HEMI_CY + 6, String(seq.length), 57, { weight: 900, fill: "#111111" });

    // ---- 下半：分区表格 ----
    var t = el("g", { id: "seatTable" });
    var bw = 1.5;
    rect(t, TX, TY, TW, TH, { stroke: RULE, sw: bw });
    line(t, XDIV, TY, XDIV, TY + TH, RULE, bw);          // 左右分栏
    line(t, TX, YSPLIT, XDIV, YSPLIT, RULE, bw);         // 左栏上下分格
    line(t, XSUB, YSPLIT, XSUB, TY + TH, RULE, bw);      // 山地 / 平地

    // 标题
    label(t, (TX + XDIV) / 2, TY + 20.5, "不 分 區 立 委", 13.5, { weight: 800, ls: 0.5 });
    label(t, (XDIV + TX + TW) / 2, TY + 20.5, "區 域 立 委", 13.5, { weight: 800, ls: 0.5 });
    label(t, (TX + XSUB) / 2, YSPLIT + 18.5, "山地原住民", 12, { weight: 800, ls: 0 });
    label(t, (XSUB + XDIV) / 2, YSPLIT + 18.5, "平地原住民", 12, { weight: 800, ls: 0 });

    // 左：不分區 34 席（4 行，固定 9 列；按列自上而下填色，形成左蓝右绿）
    var at = sortByParty(groupSeats("atlarge"));
    drawCircles(t, paintByX(atlargeRows(at.length), at, false), DOT_R);

    // 左下：山地 / 平地原住民（各 3 席，一行等距铺开）
    var mt = sortByParty(groupSeats("mountain"));
    var pl = sortByParty(groupSeats("plain"));
    var indY = TY + 149.2;
    drawCircles(t, paintRows([{ y: indY, xs: spreadX(TX + 11.3, XSUB - 11.3, 3) }], mt), DOT_R);
    drawCircles(t, paintRows([{ y: indY, xs: spreadX(XSUB + 10.5, XDIV - 10.7, 3) }], pl), DOT_R);

    // 右：區域 73 席（8 行 [10,9,...]；按列自下而上填色，小党落在右侧列底部）
    var rg = sortByParty(state.regionSeats.map(function (r) { return r.scheme || "unfilled"; }));
    drawCircles(t, paintByX(regionRows(rg.length), rg, true), DOT_R);

    s.appendChild(t);
    return s;
  }
  function groupSeats(group) {
    var out = [];
    PARTIES.forEach(function (p) {
      var n = state.cfg[p.scheme][group] || 0;
      for (var i = 0; i < n; i++) out.push(p.scheme);
    });
    return out;
  }
  function legend(g, x, y, w) {
    var used = PARTIES.filter(function (p) {
      return groupTotal("atlarge") > 0 &&
        (state.cfg[p.scheme].atlarge + state.cfg[p.scheme].mountain + state.cfg[p.scheme].plain) > 0;
    });
    if (!used.length) used = PARTIES.slice(0, 4);
    used.forEach(function (p, i) {
      var col = i % 2, row = Math.floor(i / 2);
      var px = x + col * (w / 2), py = y + row * 15;
      g.appendChild(el("circle", { cx: px + 4, cy: py + 4, r: 4, fill: colorOf(p.scheme) }));
      g.appendChild(el("text", {
        x: px + 13, y: py + 7.5, "font-family": FONT, "font-size": 9.5,
        fill: INK, "font-weight": 600
      }, p.name));
    });
  }

  // ---------------- 配置控件（6 列：政黨 / 區域 / 不分區 / 山地 / 平地 / 匯總） ----------------
  function regionCountMap() {
    var out = {};
    state.regionSeats.forEach(function (s) {
      var sc = s.scheme || "unfilled";
      out[sc] = (out[sc] || 0) + 1;
    });
    return out;
  }
  function buildEditor() {
    var box = $("seatEditor");
    if (!box) return;
    box.innerHTML = "";
    var tbl = document.createElement("table");
    tbl.className = "seat-edit-table";
    var hr = document.createElement("tr");
    ["政黨", "區域", "不分區", "山地", "平地", "匯總"].forEach(function (h) {
      var th = document.createElement("th"); th.textContent = h; hr.appendChild(th);
    });
    tbl.appendChild(hr);
    PARTIES.forEach(function (p) {
      var tr = document.createElement("tr");
      var name = document.createElement("td");
      name.className = "seat-party";
      var dot = document.createElement("span");
      dot.className = "seat-dot"; dot.style.background = colorOf(p.scheme);
      name.appendChild(dot);
      name.appendChild(document.createTextNode(p.name));
      tr.appendChild(name);

      // 區域（唯讀，隨地圖填色即時更新）
      var tdRegion = document.createElement("td");
      var rg = document.createElement("span");
      rg.className = "seat-ro seat-region";
      rg.setAttribute("data-scheme", p.scheme);
      rg.textContent = "0";
      tdRegion.appendChild(rg); tr.appendChild(tdRegion);

      // 不分區 / 山地 / 平地（可編輯）
      ["atlarge", "mountain", "plain"].forEach(function (g) {
        var td = document.createElement("td");
        var inp = document.createElement("input");
        inp.type = "number"; inp.min = "0"; inp.max = String(SLOTS[g]); inp.step = "1";
        inp.value = state.cfg[p.scheme][g];
        inp.setAttribute("data-scheme", p.scheme);
        inp.setAttribute("data-group", g);
        inp.addEventListener("change", onCfgChange);
        td.appendChild(inp); tr.appendChild(td);
      });

      // 匯總（區域 + 不分區 + 山地 + 平地）
      var tdTotal = document.createElement("td");
      var tt = document.createElement("span");
      tt.className = "seat-ro seat-total";
      tt.setAttribute("data-scheme", p.scheme);
      tt.textContent = "0";
      tdTotal.appendChild(tt); tr.appendChild(tdTotal);
      tbl.appendChild(tr);
    });
    box.appendChild(tbl);
    updateCfgSum();
    updateEditorData();
  }
  function onCfgChange(e) {
    var inp = e.target, sc = inp.getAttribute("data-scheme"), g = inp.getAttribute("data-group");
    if (!sc || !g) return;
    state.cfg[sc][g] = clampInt(inp.value, 0, SLOTS[g]);
    inp.value = state.cfg[sc][g];
    saveCfg(); updateCfgSum(); render();
  }
  function updateEditorData() {
    var box = $("seatEditor");
    if (!box) return;
    var rc = regionCountMap();
    var regs = box.querySelectorAll(".seat-region");
    var totals = box.querySelectorAll(".seat-total");
    var i, sc;
    for (i = 0; i < regs.length; i++) {
      sc = regs[i].getAttribute("data-scheme");
      regs[i].textContent = String(rc[sc] || 0);
    }
    for (i = 0; i < totals.length; i++) {
      sc = totals[i].getAttribute("data-scheme");
      var cfg = state.cfg[sc] || {};
      totals[i].textContent = String((rc[sc] || 0) + (cfg.atlarge || 0) + (cfg.mountain || 0) + (cfg.plain || 0));
    }
  }
  function updateCfgSum() {
    var s = $("seatCfgSum");
    if (!s) return;
    var a = groupTotal("atlarge"), m = groupTotal("mountain"), p = groupTotal("plain");
    var ok = a === SLOTS.atlarge && m === SLOTS.mountain && p === SLOTS.plain;
    s.textContent = a + "/" + m + "/" + p + (ok ? " ✓" : "（凑满 34/3/3）");
    s.className = ok ? "ok" : "bad";
  }

  // ---------------- 渲染 / 导出 ----------------
  function render() {
    var host = $("seatSvg");
    if (!host) return;
    host.innerHTML = "";
    host.appendChild(buildSVGInner());
    updateCfgSum();
    updateEditorData();
  }
  function buildSVGString() {
    var s = buildSVGInner();
    s.setAttribute("xmlns", NS);
    return new XMLSerializer().serializeToString(s);
  }
  function exportSVG() {
    var blob = new Blob([buildSVGString()], { type: "image/svg+xml;charset=utf-8" });
    dl(blob, "立委席次看板_" + (state.era || "2019") + ".svg");
  }
  function exportPNG() {
    var svgText = buildSVGString();
    var url = URL.createObjectURL(new Blob([svgText], { type: "image/svg+xml;charset=utf-8" }));
    var img = new Image();
    img.onload = function () {
      var scale = 3, c = document.createElement("canvas");
      c.width = TOTAL_W * scale; c.height = TOTAL_H * scale;
      var ctx = c.getContext("2d");
      ctx.fillStyle = BG; ctx.fillRect(0, 0, c.width, c.height);
      ctx.drawImage(img, 0, 0, c.width, c.height);
      c.toBlob(function (b) { if (b) dl(b, "立委席次看板_" + (state.era || "2019") + ".png"); }, "image/png");
      URL.revokeObjectURL(url);
    };
    img.onerror = function () { URL.revokeObjectURL(url); };
    img.src = url;
  }
  function dl(blob, name) {
    var u = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = u; a.download = name; document.body.appendChild(a); a.click();
    document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(u); }, 1000);
  }

  // ---------------- 公共 API ----------------
  function init() {
    state.cfg = loadCfg();
    buildEditor();
    render();
    var b1 = $("seatPng"), b2 = $("seatSvgBtn");
    if (b1) b1.addEventListener("click", exportPNG);
    if (b2) b2.addEventListener("click", exportSVG);
  }
  global.SeatBoard = {
    init: init,
    render: render,
    buildSVGString: buildSVGString,
    setRegionSeats: function (arr, era) {
      state.regionSeats = Array.isArray(arr) ? arr : [];
      state.era = era || "";
      render();
    },
    getConfig: function () { return JSON.parse(JSON.stringify(state.cfg)); },
    SEAT_COLOR: SEAT_COLOR
  };
})(window);
