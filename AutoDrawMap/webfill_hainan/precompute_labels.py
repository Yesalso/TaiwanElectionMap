# -*- coding: utf-8 -*-
"""预计算海南岛市县/乡镇地名标签版式。

读取 data/mapdata.js（只含市县与乡镇两级），为每个区域计算：
  · 区域内锚点（最大内切圆圆心附近、尽量靠重心）；
  · 若干断行候选（整行 / 均衡两行 / 按「自治縣」断开 / 竖排；展示名已去掉民族名，不再触发）；
  · 整块文字矩形完全落在自身区域内时的最大字号 em。
输出 data/label_layouts.js：window.LABEL_LAYOUTS = {version, county, town}。

用法：
    py -3.13 precompute_labels.py
"""
from __future__ import annotations

import json
import math
import os
import time
from collections import defaultdict

import shapely
from shapely.geometry import Point, Polygon, box as sbox
from shapely.prepared import prep
from shapely.validation import make_valid

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_JS = os.path.join(HERE, "data", "label_layouts.js")
OUT_LOG = os.path.join(HERE, "logs_precompute_labels.txt")

LH = 1.15          # 行距（em），与前端 LABEL_LH 一致
PAD = 0.92         # 字号留边系数
BASE_UP = 0.35     # 字形基线相对行中心的偏移（与前端一致）

# 断行偏好（与前端 LABEL_ROW_PREF 一致）
ROW_PREF = [1.0, 1.0, 0.96, 0.90, 0.85, 0.80, 0.76, 0.72, 0.68]

CEN_KEEP = 0.72
CEN_GRID = 15
OPEN_FRAC = 0.5
CEN_BETA = 0.22


def ch_w(ch):
    return 0.56 if ord(ch) < 128 else 1.0


def line_w(s):
    return sum(ch_w(c) for c in s)


def name_layouts(name, scope):
    """候选断行方案；所有候选拼接后必须等于原名。"""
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
    if n == 2:
        add(chars)
    elif n == 3:
        add(chars)
        add([name[:2], name[2:]])
    elif n == 4:
        add([name[:3], name[3:]])
        add(chars)
        add([name[:2], name[2:]])
    elif n >= 5:
        if name.endswith("自治縣") and len(name) > 3:
            add([name[:-3], name[-3:]])
        mid = (n + 1) // 2
        add([name[:mid], name[mid:]])
        for cut in (2, 3):
            if 1 < cut < n - 1:
                add([name[:cut], name[cut:]])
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
    min_lon = min_lat = 1e9
    max_lon = max_lat = -1e9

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
                if x < min_lon: min_lon = x
                if x > max_lon: max_lon = x
                if y < min_lat: min_lat = y
                if y > max_lat: max_lat = y
    PI = math.pi

    def mx(lng): return lng * PI / 180.0

    def my(lat): return math.log(math.tan(PI / 4.0 + lat * PI / 360.0))
    VIEW_PAD_FRAC = 0.02  # 与 app.js / export_data.py 一致
    x0, x1 = mx(min_lon), mx(max_lon)
    y0, y1 = my(min_lat), my(max_lat)
    pad_x = (x1 - x0) * VIEW_PAD_FRAC
    pad_y = (y1 - y0) * VIEW_PAD_FRAC
    x0 -= pad_x; x1 += pad_x
    y0 -= pad_y; y1 += pad_y
    SCALE = 1000.0 / (x1 - x0)

    def to_px(lng, lat):
        return ((mx(lng) - x0) * SCALE, (y1 - my(lat)) * SCALE)

    return to_px, SCALE * (x1 - x0), SCALE * (y1 - y0)


def geom_parts(geom, to_px):
    """GeoJSON 几何 → 地图像素坐标下的 shapely Polygon 列表。"""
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
            pts = [to_px(c[0], c[1]) for c in ring]
            if len(pts) >= 2 and abs(pts[0][0] - pts[-1][0]) < 1e-9 \
                    and abs(pts[0][1] - pts[-1][1]) < 1e-9:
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


def make_entry(name, scope, geom, to_px, stats):
    cands = name_layouts(name, scope)
    parts = geom_parts(geom, to_px)
    if not parts:
        return None
    part_info = []
    for p in parts:
        if p.area < 0.2:
            continue
        c0, r = max_inscribed_circle_center(p)
        if r < 0.35:
            continue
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
        best = None
        for (r, c0, ref, D, p, grid, top) in part_info:
            pg = prep(p)
            bd = p.bounds
            em_max = 0.0
            for (ox, oy) in top:
                em_max = max(em_max, fit_em(pg, bd, ox, oy, W, H))
            if em_max <= 0:
                continue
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
                em_raw = fit_em(pg, bd, cx, cy, W, H)
                if em_raw > em_t * 1.02:
                    cx, cy = nudge_toward(pg, W, H, (cx, cy), ref, em_raw)
                    em_raw = fit_em(pg, bd, cx, cy, W, H)
            else:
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
    to_px, viewW, viewH = build_projection(md)
    log(f"[投影] 与 app.js 一致：viewW={viewW:.1f} viewH={viewH:.1f}")

    out = {"version": md.get("version", ""), "county": {}, "town": {}, "district": {}}
    stats = defaultdict(int)

    for f in md["cities"]:
        p = f["properties"]
        name = p["county"]
        opts = make_entry(name, "county", f["geometry"], to_px, stats)
        if opts:
            out["county"][name] = opts
            stats["county"] += 1
        else:
            log(f"[警告] 市县无可用版式: {name}", flush=True)

    for f in md["towns"]:
        p = f["properties"]
        key = p["county"] + "|" + p["town"]
        opts = make_entry(p["town"], "town", f["geometry"], to_px, stats)
        if opts:
            out["town"][key] = opts
            stats["town"] += 1
        else:
            log(f"[警告] 乡镇无可用版式: {key}")

    for f in md.get("constituencies", []):
        p = f["properties"]
        key = p["key"]
        name = p.get("label") or (p["county"] + p["name"])
        opts = make_entry(name, "district", f["geometry"], to_px, stats)
        if opts:
            out["district"][key] = opts
            stats["district"] += 1
        else:
            log(f"[警告] 选区无可用版式: {key}")

    for scope in ("county", "town", "district"):
        for k, opts in out[scope].items():
            if len(opts) > 4:
                opts.sort(key=lambda o: -(o["em"] * o["pref"]))
                del opts[4:]
    log(f"[统计] county {stats['county']}/{len(md['cities'])}  town {stats['town']}/{len(md['towns'])}  "
        f"district {stats['district']}/{len(md.get('constituencies', []))}  "
        f"(layout try {stats['layout_try']} ok {stats['layout_ok']})")

    os.makedirs(os.path.dirname(OUT_JS), exist_ok=True)
    with open(OUT_JS, "w", encoding="utf-8") as fh:
        fh.write("/* 自动生成，请勿手改；由 precompute_labels.py 产出：区域内标签锚点+断行候选 */\n")
        fh.write("window.LABEL_LAYOUTS = ")
        fh.write(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
        fh.write(";\n")
    kb = os.path.getsize(OUT_JS) / 1024.0
    log(f"[写出] {OUT_JS} ({kb:.1f} KB)  用时 {time.time() - t0:.1f}s")
    with open(OUT_LOG, "w", encoding="utf-8") as fh:
        fh.write("\n".join(log_lines) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())