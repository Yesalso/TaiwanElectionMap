/* ============================================================
 * colors.js —— 得票率配色方案
 * 数据来源：LegislationYuan/color.txt（RATE_COLOR_STOPS）
 * 每组为「得票率(%) → 颜色」色阶；填色时按得票率在相邻色标间线性插值。
 * 所有计算纯前端完成，不依赖后端。
 * ============================================================ */
(function (global) {
  "use strict";

  // 每个色系：id / 名称 / 简称 / 色阶 [[rate, hex], ...]
  var SCHEMES = [
    {
      id: "kuomintang", name: "中國國民黨", short: "國民黨",
      stops: [[35, "#A6E9FF"], [40, "#73D9FF"], [45, "#40C8FF"], [50, "#00C0F4"],
        [55, "#00A2E8"], [60, "#0080B8"], [65, "#006591"], [70, "#004B6B"],
        [75, "#003247"], [80, "#00283A"], [85, "#001F2E"], [100, "#010D29"]]
    },
    {
      id: "dpp", name: "民主進步黨", short: "民進黨",
      stops: [[35, "#E8FFE0"], [40, "#CEFFC2"], [45, "#C0FFB1"], [50, "#A4FF90"],
        [55, "#78FF4F"], [60, "#68DE45"], [65, "#54B337"], [70, "#3C8027"],
        [75, "#2B5C1C"], [80, "#1D3D13"], [85, "#0F210A"], [100, "#071A09"]]
    },
    {
      id: "tpp", name: "台灣民眾黨", short: "民眾黨",
      stops: [[35, "#00D9CA"], [40, "#00BFB2"], [45, "#00A89C"], [50, "#008080"],
        [55, "#006666"], [60, "#004C4C"], [65, "#003838"], [70, "#003030"],
        [75, "#002626"], [80, "#021F1F"], [85, "#001919"], [100, "#000808"]]
    },
    {
      id: "newparty", name: "新黨（深黃）", short: "新黨",
      stops: [[0, "#FFF3C4"], [35, "#FFE89A"], [40, "#FFDD66"], [45, "#FFD133"],
        [50, "#FFC700"], [55, "#F2B800"], [60, "#E0A800"], [65, "#C79200"],
        [70, "#AD7A00"], [75, "#946400"], [80, "#4D4900"], [85, "#2E2A00"],
        [100, "#161400"]]
    },
    {
      id: "soong", name: "親民黨", short: "親民黨",
      stops: [[35, "#FFC2AA"], [40, "#FFA380"], [45, "#FF8456"], [50, "#FF662B"],
        [55, "#FF4701"], [60, "#D93A00"], [65, "#B33000"], [70, "#8D2500"],
        [75, "#6B1D00"], [80, "#4D1400"], [85, "#3A1000"], [100, "#170500"]]
    },
    {
      id: "puan", name: "無黨團結聯盟", short: "無黨聯盟",
      stops: [[35, "#FAC6D8"], [40, "#F8A8C5"], [45, "#F68AB2"], [50, "#F46C9F"],
        [55, "#F24E8C"], [60, "#F03772"], [65, "#D01058"], [70, "#B30D4B"],
        [75, "#950B3F"], [80, "#770932"], [85, "#590726"]]
    },
    {
      id: "tsu", name: "台灣團結聯盟", short: "台聯",
      stops: [[25, "#F5E9DB"], [30, "#EDDAC0"], [35, "#E8CFAF"], [40, "#E0C199"],
        [45, "#D8AE7B"], [50, "#CB9450"], [55, "#A37135"], [100, "#59401E"]]
    },
    {
      id: "ntsu", name: "時代力量", short: "時力",
      stops: [[40, "#FFE300"], [45, "#E8B70D"], [50, "#CFA30C"],
        [55, "#997909"], [60, "#695207"]]
    },
    {
      id: "independent", name: "無黨籍（深灰）", short: "無黨籍",
      stops: [[35, "#D9D9D9"], [40, "#C9C9C9"], [45, "#B6B6B6"], [50, "#A0A0A0"],
        [55, "#898989"], [60, "#727272"], [65, "#5B5B5B"], [70, "#464646"],
        [75, "#333333"], [80, "#232323"], [85, "#151515"]]
    }
  ];

  function hexToRgb(hex) {
    var h = hex.replace("#", "");
    if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    var n = parseInt(h, 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }
  function rgbToHex(rgb) {
    return "#" + rgb.map(function (v) {
      var s = Math.max(0, Math.min(255, Math.round(v))).toString(16);
      return s.length === 1 ? "0" + s : s;
    }).join("").toUpperCase();
  }

  /** 按得票率在色阶中线性插值取色。 */
  function colorAt(schemeId, rate) {
    var sc = SCHEMES.filter(function (s) { return s.id === schemeId; })[0] || SCHEMES[0];
    var stops = sc.stops;
    var r = Number(rate);
    if (!isFinite(r)) r = stops[0][0];
    if (r <= stops[0][0]) return stops[0][1].toUpperCase();
    if (r >= stops[stops.length - 1][0]) return stops[stops.length - 1][1].toUpperCase();
    for (var i = 0; i < stops.length - 1; i++) {
      var a = stops[i], b = stops[i + 1];
      if (r >= a[0] && r <= b[0]) {
        var t = (b[0] - a[0]) === 0 ? 0 : (r - a[0]) / (b[0] - a[0]);
        var ca = hexToRgb(a[1]), cb = hexToRgb(b[1]);
        return rgbToHex([
          ca[0] + (cb[0] - ca[0]) * t,
          ca[1] + (cb[1] - ca[1]) * t,
          ca[2] + (cb[2] - ca[2]) * t
        ]);
      }
    }
    return stops[stops.length - 1][1].toUpperCase();
  }

  /** 生成 CSS linear-gradient 字符串，用于图例色阶条。 */
  function gradient(schemeId) {
    var sc = SCHEMES.filter(function (s) { return s.id === schemeId; })[0] || SCHEMES[0];
    var stops = sc.stops;
    var lo = stops[0][0], hi = stops[stops.length - 1][0];
    var parts = stops.map(function (s) {
      var pct = hi === lo ? 0 : ((s[0] - lo) / (hi - lo) * 100);
      return s[1] + " " + pct.toFixed(1) + "%";
    });
    return "linear-gradient(90deg," + parts.join(",") + ")";
  }

  function getScheme(id) {
    return SCHEMES.filter(function (s) { return s.id === id; })[0] || null;
  }

  /** 找离给定得票率最近的固定色阶档位，返回 {index, rate, color}。 */
  function nearestStop(schemeId, rate) {
    var sc = getScheme(schemeId) || SCHEMES[0];
    var r = Number(rate) || 0, best = 0, bd = Infinity;
    sc.stops.forEach(function (st, i) {
      var d = Math.abs(st[0] - r);
      if (d < bd) { bd = d; best = i; }
    });
    return { index: best, rate: sc.stops[best][0], color: sc.stops[best][1].toUpperCase() };
  }

  global.RateColors = {
    SCHEMES: SCHEMES,
    colorAt: colorAt,
    gradient: gradient,
    getScheme: getScheme,
    nearestStop: nearestStop,
    hexToRgb: hexToRgb
  };
})(window);
