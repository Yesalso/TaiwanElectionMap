# -*- coding: utf-8 -*-
"""预计算地图标签（地名）版式：区域内的标签锚点 + 按地图形状可选的断行方案。

背景（2026-12-21 用户反馈）：
  1) 旧实现把标签锚点定在「最大环的几何重心」：对凹形/弯月形/多部件区域
     （如臺中市、新北市、各立委选区）重心会落在区域外或贴边，文字大半跑到外头。
  2) 旧实现用同一套「单行/固定两行」摆字：细长或扁平的区块放不下，文字越界。

本脚本离线计算（与 app.js 完全相同的 Mercator 投影，单位 = 地图像素坐标）：
  · 每个区域取「最大内切圆圆心」(pole of inaccessibility) 为锚点，文字以锚点居中；
  · 为名字生成若干断行候选（单行 / 按「第」或「選舉區」语义断行 / 均衡两行 / 逐字竖排）；
  · 对每个候选，在保整块文字矩形完全落在区域内的前提下求最大字号 em（地图坐标）；
  · 输出 data/label_layouts.js：window.LABEL_LAYOUTS = {county,town,district}。
前端 app.js 只需按当前缩放从候选里挑「屏幕字号×行数偏好」最大的那一个，
并因整块文字矩形已离线验证落在区域内，不会再出现「文字在外面」。

执行（需系统 Python，含 shapely 2.x）：
    "C:/Users/Windows/AppData/Local/Programs/Python/Python313/python.exe" precompute_labels.py
依赖：data/mapdata.js（县市/乡镇）、data/districts.js（立委选区）已存在。
重新导出 districts.js / mapdata.js 后应重跑本脚本。
"""
from __future__ import annotations

import json
import math
import os
import re
import time
from collections import defaultdict

import shapely
from shapely.geometry import Point, Polygon, box as sbox
from shapely.prepared import prep
from shapely.validation import make_valid

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_JS = os.path.join(HERE, "data", "label_layouts.js")          # 2019：county + town + district
# 2016 / 2008：district only（前端切換年份用；key 各自不同）
EXTRA_DISTRICT_ERAS = (
    ("2016", os.path.join(HERE, "data", "districts_2016.js"), "DISTRICT_DATA_2016",
     os.path.join(HERE, "data", "label_layouts_2016.js"), "LABEL_LAYOUTS_2016"),
    ("2008", os.path.join(HERE, "data", "districts_2008.js"), "DISTRICT_DATA_2008",
     os.path.join(HERE, "data", "label_layouts_2008.js"), "LABEL_LAYOUTS_2008"),
)
OUT_LOG = os.path.join(HERE, "logs_precompute_labels.txt")

LH = 1.15          # 行距（em），与前端 LABEL_LH 一致
PAD = 0.92         # 字号留边系数（给白色描边/字腔留余量）
BASE_UP = 0.35     # 字形基线相对行中心的偏移（em 比例，与前端 draw 公式一致）

# 断行偏好（与前端 LABEL_ROW_PREF 一致）：行数越多越不优先
ROW_PREF = [1.0, 1.0, 0.96, 0.90, 0.85, 0.80, 0.76, 0.72, 0.68]


def ch_w(ch):
    """字形推进宽（em）：ASCII 数字/字母按 0.56，其余（CJK 全角）按 1.0。"""
    return 0.56 if ord(ch) < 128 else 1.0


def line_w(s):
    return sum(ch_w(c) for c in s)


def name_layouts(name, scope):
    """候选断行方案（字符串行列表的列表），首项最自然。

    立委选区：只允许「整行」或「县市 / 第N選舉區」两行（不再出现把
      「第4」「選舉區」拆开的 3 行版式，也不把「第N」和「選舉區」拆开）。
    县市/乡镇：整行、整行竖排（逐字），4 字名另允许「前3字 / 末字(鄉區鎮市)」。
    """
    chars = list(name)
    n = len(chars)
    cands, seen = [], set()

    def add(lines):
        lines = [ln for ln in lines if ln]
        if not lines or "".join(lines) != name:
            return
        key = tuple(lines)
        if key in seen:
            return
        seen.add(key)
        cands.append(lines)

    add([name])
    if scope == "district":
        m = re.match(r"^(.+?)(第[0-9]+選舉區)$", name)
        if m:
            add([m.group(1), m.group(2)])
        else:
            m2 = re.match(r"^(.+?)(選舉區)$", name)
            if m2:
                add([m2.group(1), m2.group(2)])
        return cands

    if n == 2:
        add(chars)                                    # 東 / 區（竖排）
    elif n == 3:
        add(chars)                                    # 臺 / 中 / 市（竖排）
    elif n == 4:
        add(["".join(chars[:3]), chars[3]])           # 三地門 / 鄉
        add(chars)                                    # 逐字竖排
    elif n >= 5:
        add(["".join(chars[:2]), "".join(chars[2:])])
        add(["".join(chars[:3]), "".join(chars[3:])])
        add(chars)
    return cands


def load_var(fn, var):
    s = open(fn, encoding="utf-8").read()
    i = s.index("window." + var)
    j = s.index("=", i) + 1
    raw = s[j:].strip().rstrip(";")
    return json.loads(raw)


def build_projection(md):
    """与 app.js buildMapModel 完全一致的投影：lon/lat → 地图像素(1000 宽)。"""
    minLon = 1e9; maxLon = -1e9; minLat = 1e9; maxLat = -1e9

    def rings(g):
        if g["type"] == "Polygon":
            return g["coordinates"]
        out = []
        for poly in g["coordinates"]:
            out.extend(poly)
        return out

    for f in md["towns"]:
        for ring in rings(f["geometry"]):
            for p in ring:
                x, y = p[0], p[1]
                if x < minLon: minLon = x
                if x > maxLon: maxLon = x
                if y < minLat: minLat = y
                if y > maxLat: maxLat = y
    PI = math.pi

    def mx(lng): return lng * PI / 180.0

    def my(lat): return math.log(math.tan(PI / 4.0 + lat * PI / 360.0))
    x0, x1 = mx(minLon), mx(maxLon)
    y0, y1 = my(minLat), my(maxLat)
    SCALE = 1000.0 / (x1 - x0)

    def toPx(lng, lat):
        return ((mx(lng) - x0) * SCALE, (y1 - my(lat)) * SCALE)

    return toPx, SCALE * (x1 - x0), SCALE * (y1 - y0)


def geom_parts(geom, toPx):
    """GeoJSON 几何 → 地图像素坐标下的 shapely Polygon 列表（外环+内环，修正无效几何）。"""
    polys = []
    if geom["type"] == "Polygon":
        raws = [geom["coordinates"]]
    elif geom["type"] == "MultiPolygon":
        raws = geom["coordinates"]
    else:
        return polys
    for poly in raws:
        rings = []
        for ring in poly:
            pts = [toPx(c[0], c[1]) for c in ring]
            if len(pts) >= 2 and abs(pts[0][0] - pts[-1][0]) < 1e-9 and abs(pts[0][1] - pts[-1][1]) < 1e-9:
                pts.pop()
            if len(pts) >= 3:
                rings.append(pts)
        if not rings:
            continue
        try:
            p = Polygon(rings[0], rings[1:])
            if not p.is_valid:
                p = make_valid(p)
            if p.geom_type == "Polygon":
                polys.append(p)
            elif p.geom_type == "MultiPolygon":
                polys.extend(list(p.geoms))
            elif hasattr(p, "geoms"):
                for q in p.geoms:
                    if q.geom_type == "Polygon":
                        polys.append(q)
                    elif q.geom_type == "MultiPolygon":
                        polys.extend(list(q.geoms))
        except Exception:
            continue
    return [p for p in polys if p is not None and not p.is_empty and p.area > 0]


def max_inscribed_circle_center(poly):
    """最大内切圆 (圆心, 半径)；shapely.maximum_inscribed_circle 返回 [圆心, 边界点]。"""
    area = poly.area
    tol = max(0.02, min(0.5, math.sqrt(area) / 60.0))
    try:
        mic = shapely.maximum_inscribed_circle(poly, tol)
        c = mic.coords[0]
        d = math.hypot(mic.coords[-1][0] - c[0], mic.coords[-1][1] - c[1])
        if d > 0:
            return (c[0], c[1]), d
    except Exception:
        pass
    rp = poly.representative_point()
    return (rp.x, rp.y), 0.0


# 锚点居中偏好（2026-12-21 用户第二轮反馈「有些地方的文字太偏了」）：
# 旧做法只挑「能装下最大字号」的位置 = 最大内切圆圆心，在凹形/多瓣区域会落到
# 某个犄角（如新北4在东北角、臺北4偏上、新北1偏右上）。新规则分两步：
#   1) 在最大内切圆附近求该版式的最大容量 em_max；
#   2) 允许让出最多 (1-CEN_KEEP)≈28% 字号，在整块区域内找「能装下 CEN_KEEP×em_max
#      且离区域面积重心最近」的位置（重心落在薄颈/外面时按重心就近取点）。
CEN_KEEP = 0.72       # 为居中最多牺牲的字号比例（0.72 = 最多让 28%）
CEN_GRID = 15         # 重心就近搜索网格（每轴）
OPEN_FRAC = 0.5       # 参考点前开运算半径 = OPEN_FRAC × 最大内切圆半径
CEN_BETA = 0.22       # 仍写入 c 因子供前端版式择优时轻微偏向居中


def fit_em(pg, bounds, cx, cy, W, H):
    """以 (cx,cy) 为中心，W×H（em 倍数）矩形完全落在区域内时的最大 em。"""
    minx, miny, maxx, maxy = bounds
    hi = min((maxx - minx) / W, (maxy - miny) / H)
    if hi <= 0:
        return 0.0

    def ok(e):
        if e <= 0:
            return True
        hw = W * e / 2.0
        hh = H * e / 2.0
        return pg.covers(sbox(cx - hw, cy - hh, cx + hw, cy + hh))

    if not ok(hi):
        lo = 0.0
        for _ in range(26):
            mid = (lo + hi) / 2.0
            if ok(mid):
                lo = mid
            else:
                hi = mid
        hi = lo
    return hi


def center_candidates(ref, c0, r, tall):
    """内切圆心 → 长轴微调（求最大容量用）。"""
    rx, ry = ref
    cx0, cy0 = c0
    pts = [c0]
    dx, dy = cx0 - rx, cy0 - ry
    if dx * dx + dy * dy > 1e-6:
        for t in (0.2, 0.4, 0.6, 0.8):
            pts.append((rx + dx * t, ry + dy * t))
    if tall:
        pts += [(cx0, cy0 - 0.5 * r), (cx0, cy0 + 0.5 * r)]
    else:
        pts += [(cx0 - 0.5 * r, cy0), (cx0 + 0.5 * r, cy0)]
    return pts


def centrality(cx, cy, ref, D):
    dn = math.hypot(cx - ref[0], cy - ref[1]) / D
    return max(0.5, 1.0 - CEN_BETA * min(1.5, dn))


def box_covers(pg, cx, cy, W, H, e):
    hw = W * e / 2.0
    hh = H * e / 2.0
    return pg.covers(sbox(cx - hw, cy - hh, cx + hw, cy + hh))


def nudge_toward(pg, W, H, p, target, e, steps=12):
    """在 p→target 线段上二分找仍能装下字号 e 的、最靠近 target 的点。"""
    lo, hi = 0.0, 1.0
    if box_covers(pg, target[0], target[1], W, H, e):
        return target
    for _ in range(steps):
        mid = (lo + hi) / 2.0
        x = p[0] + (target[0] - p[0]) * mid
        y = p[1] + (target[1] - p[1]) * mid
        if box_covers(pg, x, y, W, H, e):
            lo = mid
        else:
            hi = mid
    return (p[0] + (target[0] - p[0]) * lo, p[1] + (target[1] - p[1]) * lo)


def make_entry(name, scope, geom, toPx, stats):
    """返回候选版式列表 [{lines,em,x,y,w,h,pref,c}, ...] 或 None。"""
    cands = name_layouts(name, scope)
    parts = geom_parts(geom, toPx)
    if not parts:
        return None
    # 逐部件求内切圆；按半径取前 8 个部件参与（小碎块忽略 r<0.35px）
    part_info = []
    for p in parts:
        if p.area < 0.2:
            continue
        c0, r = max_inscribed_circle_center(p)
        if r < 0.35:
            continue
        # 「视觉重心」参照点：先对地块做半径 OPEN_FRAC×r 的开运算，去掉细长尾巴/窄颈，
        # 再取面积重心的最大块重心——凹形/带细长附属块的区域不会被拖到犄角或细颈。
        # （臺中市去掉东侧和平山区细臂→落在西部盆地；新北4去掉两瓣间窄颈外溢→两瓣中间）
        try:
            op = p.buffer(-OPEN_FRAC * r).buffer(OPEN_FRAC * r)
            if op.is_empty:
                op = p
            elif hasattr(op, "geoms"):
                op = max(op.geoms, key=lambda q: q.area)
            oc = op.centroid
            ref = (oc.x, oc.y) if p.covers(oc) else c0
        except Exception:
            cen = p.centroid
            ref = (cen.x, cen.y) if p.covers(cen) else c0
        D = max(1e-6, math.sqrt(p.area / math.pi))
        bd = p.bounds
        # 区内网格点（每部件只算一次，供各版式就近搜居中点）
        grid = []
        for gi in range(CEN_GRID):
            for gj in range(CEN_GRID):
                gx = bd[0] + (bd[2] - bd[0]) * (gj + 0.5) / CEN_GRID
                gy = bd[1] + (bd[3] - bd[1]) * (gi + 0.5) / CEN_GRID
                if p.covers(Point(gx, gy)):
                    grid.append((gx, gy))
        top = []
        for (ox, oy) in center_candidates(ref, c0, r, bd[3] - bd[1] > bd[2] - bd[0]):
            if bd[0] < ox < bd[2] and bd[1] < oy < bd[3]:
                top.append((ox, oy))
        part_info.append((r, c0, ref, D, p, grid, top))
    if not part_info:
        return None
    part_info.sort(key=lambda t: -t[0])
    part_info = part_info[:8]

    opts = []
    for ci, lines in enumerate(cands):
        rows = len(lines)
        W = max(line_w(ln) for ln in lines)
        H = rows * LH
        pref = ROW_PREF[min(rows, len(ROW_PREF) - 1)]
        best = None  # (score, entry)
        for (r, c0, ref, D, p, grid, top) in part_info:
            pg = prep(p)
            bd = p.bounds
            # 1) 最大容量 em_max（内切圆附近 + 重心方向采样）
            em_max = 0.0
            for (ox, oy) in top:
                em_max = max(em_max, fit_em(pg, bd, ox, oy, W, H))
            if em_max <= 0:
                continue
            # 2) 就近居中：能装下 CEN_KEEP×em_max 且离 ref 最近的点
            em_t = em_max * CEN_KEEP
            cand = None
            best_d = 1e30
            for (gx, gy) in grid:
                d = (gx - ref[0]) ** 2 + (gy - ref[1]) ** 2
                if d >= best_d:
                    continue
                if box_covers(pg, gx, gy, W, H, em_t):
                    best_d, cand = d, (gx, gy)
            if cand is not None:
                cx, cy = nudge_toward(pg, W, H, cand, ref, em_t)
                # 实际还能放大多少：先求该点真实容量，再按新字号再靠拢重心一次
                em_raw = fit_em(pg, bd, cx, cy, W, H)
                if em_raw > em_t * 1.02:
                    cx, cy = nudge_toward(pg, W, H, (cx, cy), ref, em_raw)
                    em_raw = fit_em(pg, bd, cx, cy, W, H)
            else:
                # 没有点能装下 em_t：退回纯最大容量点
                cx, cy = c0
                em_raw = em_max
            em = em_raw * PAD
            cen_f = centrality(cx, cy, ref, D)
            score = em * pref * cen_f - ci * 1e-3
            if best is None or score > best[0]:
                best = (score, {
                    "lines": lines, "em": round(em, 3),
                    "x": round(cx, 2), "y": round(cy, 2),
                    "w": round(W, 2), "h": round(H, 2),
                    "pref": round(pref, 3), "c": round(cen_f, 3),
                })
        if best is not None:
            opts.append(best[1])
            stats["layout_ok"] += 1
        stats["layout_try"] += 1
    if not opts:
        return None
    return opts


def main():
    t0 = time.time()
    log_lines = []

    def log(msg):
        print(msg)
        log_lines.append(str(msg))

    md = load_var(os.path.join(HERE, "data", "mapdata.js"), "MAPDATA")
    dd = load_var(os.path.join(HERE, "data", "districts.js"), "DISTRICT_DATA")
    extra_eras = []
    for era, pth, dvar, out_js, out_var in EXTRA_DISTRICT_ERAS:
        if os.path.exists(pth):
            extra_eras.append((era, load_var(pth, dvar), out_js, out_var))
        else:
            log(f"[警告] 找不到 {os.path.relpath(pth, HERE)}，略過 {era} 選區標籤版式")
    toPx, viewW, viewH = build_projection(md)
    log(f"[投影] 与 app.js 一致：viewW={viewW:.1f} viewH={viewH:.1f}")

    out = {"version": md.get("version", ""), "county": {}, "town": {}, "district": {}}
    stats = defaultdict(int)

    # 县市
    for f in md["counties"]:
        p = f["properties"]
        name = p["county"]
        opts = make_entry(name, "county", f["geometry"], toPx, stats)
        if opts:
            out["county"][name] = opts
            stats["county"] += 1
        else:
            log(f"[警告] 县市无可用版式: {name}")

    # 乡镇（key = county|town）
    for f in md["towns"]:
        p = f["properties"]
        key = p["county"] + "|" + p["town"]
        opts = make_entry(p["town"], "town", f["geometry"], toPx, stats)
        if opts:
            out["town"][key] = opts
            stats["town"] += 1
        else:
            log(f"[警告] 乡镇无可用版式: {key}")

    # 立委选区
    for f in dd["districts"]:
        p = f["properties"]
        key = p["key"]
        name = p.get("name") or p["county"] + "第" + str(p.get("no", "")) + "選舉區"
        opts = make_entry(name, "district", f["geometry"], toPx, stats)
        if opts:
            out["district"][key] = opts
            stats["district"] += 1
        else:
            log(f"[警告] 选区无可用版式: {key} {name}")

    # 截断：每区域最多保留 6 个候选（已按 em×pref 排序）
    for scope in ("county", "town", "district"):
        for k, opts in out[scope].items():
            if len(opts) > 4:
                opts.sort(key=lambda o: -(o["em"] * o["pref"]))
                del opts[4:]
    log(f"[统计] county {stats['county']}/{len(md['counties'])}  town {stats['town']}/{len(md['towns'])}  "
        f"district {stats['district']}/{len(dd['districts'])}  "
        f"(layout try {stats['layout_try']} ok {stats['layout_ok']})")

    os.makedirs(os.path.dirname(OUT_JS), exist_ok=True)
    with open(OUT_JS, "w", encoding="utf-8") as fh:
        fh.write("/* 自动生成，请勿手改；由 precompute_labels.py 产出：区域内标签锚点+断行候选 */\n")
        fh.write("window.LABEL_LAYOUTS = ")
        fh.write(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
        fh.write(";\n")
    mb = os.path.getsize(OUT_JS) / 1024.0
    log(f"[写出] {OUT_JS} ({mb:.1f} KB)  用时 {time.time() - t0:.1f}s")
    # ---- 2016 / 2008 立委選區地名版式（只算 district，前端依年份切換）----
    for era, dd_era, out_js, out_var in extra_eras:
        stats_e = defaultdict(int)
        out_e = {"version": md.get("version", ""), "district": {}}
        for f in dd_era["districts"]:
            p = f["properties"]
            key = p["key"]
            name = p.get("name") or p["county"] + "第" + str(p.get("no", "")) + "選舉區"
            opts = make_entry(name, "district", f["geometry"], toPx, stats_e)
            if opts:
                out_e["district"][key] = opts
                stats_e["district"] += 1
            else:
                log(f"[警告] {era} 选区无可用版式: {key} {name}")
        for k, opts in out_e["district"].items():
            if len(opts) > 4:
                opts.sort(key=lambda o: -(o["em"] * o["pref"]))
                del opts[4:]
        with open(out_js, "w", encoding="utf-8") as fh:
            fh.write(f"/* 自动生成，请勿手改；由 precompute_labels.py 产出：{era} 立委選區標籤版式 */\n")
            fh.write("window." + out_var + " = ")
            fh.write(json.dumps(out_e, ensure_ascii=False, separators=(",", ":")))
            fh.write(";\n")
        kb = os.path.getsize(out_js) / 1024.0
        log(f"[{era}] district {stats_e['district']}/{len(dd_era['districts'])}  "
            f"(layout try {stats_e['layout_try']} ok {stats_e['layout_ok']})  "
            f"寫出 {out_js} ({kb:.1f} KB)")
    log(f"[總用時] {time.time() - t0:.1f}s")
    with open(OUT_LOG, "w", encoding="utf-8") as fh:
        fh.write("\n".join(log_lines) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
