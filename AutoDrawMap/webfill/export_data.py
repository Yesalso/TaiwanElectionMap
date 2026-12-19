# -*- coding: utf-8 -*-
"""导出纯前端填色地图所需的静态数据（115 底图，一套即可）。

输出两部分：
1. 交互地图用的高精度 GeoJSON（towns/counties），保留 autodrawmap 管线
   2m 精度与 6 位小数坐标，前端用 SVG path 显示与点选；
2. 导出 PNG 时用的纯像素区域索引底图（pixel），沿用 autodrawmap/raster.py
   的纯像素做法，并按瓦片输出以支持 8000px 级高分辨率：
   - 把乡镇/县市多边形投影到固定像素网格；
   - 用 PIL 逐段绘制像素边界线（不抗锯齿），作为区域之间的隔离线；
   - 对隔离线外的连通块做 4-连通取众数，给每个封闭区域分配唯一区域 ID，
     保证一个区域永远是一整块单色像素，颜色不会跨线；
   - 金门/连江附图黑框直接烘焙成黑边像素标记。
   每块索引 PNG（R/G 两个通道存区域 ID，B 通道标记黑框）内嵌在
   data/mapdata.js 中，前端导出 PNG 时逐块换色再拼成完整大图。

用法::

    "C:/Users/Windows/AppData/Local/Programs/Python/Python313/python.exe" export_data.py

输出::

    data/mapdata.js   (window.MAPDATA = {...})
"""
from __future__ import annotations

import base64
import io
import json
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw
from rasterio.features import rasterize
from affine import Affine
from shapely.geometry import shape as shp_shape
from shapely.ops import transform as shp_transform

HERE = os.path.dirname(os.path.abspath(__file__))
AUTO_ROOT = os.path.dirname(HERE)          # ...\AutoDrawMap
sys.path.insert(0, AUTO_ROOT)

VERSION = "115"
OUT_JS = os.path.join(HERE, "data", "mapdata.js")

# 交互地图 GeoJSON：不做二次简化（保留 autodrawmap 管线 2m 精度与 6 位小数），
# 放大到任意倍率都能看到真实岸线/边界细节。
SIMPLIFY_TOL = 0.0
ROUND_ND = 6

# 纯像素导出底图：视图逻辑坐标保持 1000 宽，栅格宽 8000px（长边约 11482px）。
VIEW_W = 1000.0
RASTER_W = 8000
TILE_SIZE = 2000
TOWN_LINE_W = 8
COUNTY_LINE_W = 12
INSET_LINE_W = 16


def _round_obj(obj, nd: int):
    if isinstance(obj, dict):
        return {k: _round_obj(v, nd) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        if obj and isinstance(obj[0], (int, float)):
            return [round(float(x), nd) for x in obj]
        return [_round_obj(x, nd) for x in obj]
    return obj


def _simplify_feature(f):
    from shapely.geometry import shape, mapping
    g = shape(f["geometry"])
    if SIMPLIFY_TOL and SIMPLIFY_TOL > 0:
        g2 = g.simplify(SIMPLIFY_TOL, preserve_topology=True)
        if not g2.is_empty:
            g = g2
    geom = _round_obj(mapping(g), ROUND_ND)
    return {"type": "Feature", "properties": f["properties"], "geometry": geom}


def _iter_polys(geom):
    if geom is None or geom.is_empty:
        return
    t = geom.geom_type
    if t == "Polygon":
        yield geom
    elif t == "MultiPolygon":
        for p in geom.geoms:
            yield p


def _geom_rings_px(geom):
    """把几何所有环转成像素整数坐标 + 包围盒，供分瓦片画线。"""
    out = []
    for poly in _iter_polys(geom):
        rings = [poly.exterior] + list(poly.interiors)
        for ring in rings:
            pts = [(int(math.floor(x)), int(math.floor(y))) for x, y in ring.coords]
            if len(pts) < 2:
                continue
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            out.append((min(xs), min(ys), max(xs), max(ys), pts))
    return out


def _draw_tile_lines(rings, width, tx, ty, tw, th):
    """PIL/Bresenham 在瓦片内逐段绘制 width 像素宽纯黑白线（无抗锯齿）。"""
    im = Image.new("L", (tw, th), 255)
    d = ImageDraw.Draw(im)
    for rx0, ry0, rx1, ry1, pts in rings:
        if rx1 < tx - 2 or rx0 > tx + tw + 2 or ry1 < ty - 2 or ry0 > ty + th + 2:
            continue
        local = [(x - tx, y - ty) for x, y in pts]
        d.line(local, fill=0, width=width)
    arr = np.asarray(im) < 128
    del im
    return arr


def _assign_region_ids(geoms, line_mask, shape, transform, nregions):
    """按 autodrawmap 洪水填充思路：线稿为堤坝，每个连通块取众数区域 ID。"""
    h, w = shape
    raw_ids = rasterize(
        ((g, i + 1) for i, g in enumerate(geoms)),
        out_shape=shape,
        transform=transform,
        fill=0,
        dtype="int32",
        all_touched=False,
    )
    free = (~line_mask).astype(np.uint8)
    ncomp, comp = cv2.connectedComponents(free, connectivity=4)
    del free
    comp_flat = comp.ravel()
    ids_flat = raw_ids.ravel()

    seed = np.zeros(ncomp, dtype=np.int32)
    seed[comp_flat] = ids_flat
    cnt_all = np.bincount(comp_flat, minlength=ncomp)
    cnt_ok = np.zeros(ncomp, dtype=np.int64)
    step = 2_000_000
    for start in range(0, comp_flat.size, step):
        end = min(start + step, comp_flat.size)
        cf = comp_flat[start:end]
        agree = ids_flat[start:end] == seed[cf]
        if agree.any():
            cnt_ok += np.bincount(cf[agree], minlength=ncomp)
        del cf, agree
    bad = np.nonzero(cnt_ok < 0.5 * cnt_all)[0]
    for b in bad:
        if b == 0:
            continue
        m = comp == b
        vals = raw_ids[m].ravel()
        seed[b] = int(np.bincount(vals, minlength=nregions + 1).argmax())
    del comp_flat, ids_flat, raw_ids

    out = np.zeros(shape, dtype=np.int32)
    rows_per_chunk = max(1, 4_000_000 // max(w, 1))
    for y0 in range(0, h, rows_per_chunk):
        y1 = min(y0 + rows_per_chunk, h)
        out[y0:y1] = seed[comp[y0:y1]]
    out[line_mask] = 0
    return out


def _encode_index_png(ids, black_mask):
    h, w = ids.shape
    rgb = np.zeros((h, w, 3), dtype=np.uint8)
    rgb[..., 0] = (ids & 0xFF).astype(np.uint8)
    rgb[..., 1] = ((ids >> 8) & 0xFF).astype(np.uint8)
    rgb[..., 2] = black_mask.astype(np.uint8) * 255
    buf = io.BytesIO()
    Image.fromarray(rgb, mode="RGB").save(buf, format="PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return "data:image/png;base64," + b64, len(buf.getvalue())


def _ring_area(ring):
    a = 0.0
    n = len(ring)
    for i in range(n):
        p1, p2 = ring[i], ring[(i + 1) % n]
        a += p1[0] * p2[1] - p2[0] * p1[1]
    return abs(a / 2.0)


def _ring_centroid(ring):
    cx = cy = A = 0.0
    n = len(ring)
    for i in range(n):
        p1, p2 = ring[i], ring[(i + 1) % n]
        f = p1[0] * p2[1] - p2[0] * p1[1]
        A += f
        cx += (p1[0] + p2[0]) * f
        cy += (p1[1] + p2[1]) * f
    A *= 0.5
    if abs(A) < 1e-9:
        sx = sum(p[0] for p in ring) / n
        sy = sum(p[1] for p in ring) / n
        return [sx, sy]
    return [cx / (6 * A), cy / (6 * A)]


def _geom_meta(geom, to_view):
    """计算旧版 SVG 渲染用的 label 位置与 bbox（视图逻辑坐标 0..1000）。"""
    rings = []
    for poly in _iter_polys(geom):
        rings.append([to_view(x, y) for x, y in poly.exterior.coords])
        for interior in poly.interiors:
            rings.append([to_view(x, y) for x, y in interior.coords])
    x0 = y0 = 1e18
    x1 = y1 = -1e18
    best_ring = None
    best_area = -1.0
    for ring in rings:
        if len(ring) > 1 and abs(ring[0][0] - ring[-1][0]) < 1e-12 \
                and abs(ring[0][1] - ring[-1][1]) < 1e-12:
            ring = ring[:-1]
        if len(ring) < 3:
            continue
        for x, y in ring:
            if x < x0: x0 = x
            if x > x1: x1 = x
            if y < y0: y0 = y
            if y > y1: y1 = y
        area = _ring_area(ring)
        if area > best_area:
            best_area = area
            best_ring = ring
    lp = _ring_centroid(best_ring) if best_ring else [(x0 + x1) / 2, (y0 + y1) / 2]
    return {
        "lp": [round(lp[0], 3), round(lp[1], 3)],
        "bbox": [round(x0, 3), round(y0, 3), round(x1, 3), round(y1, 3)],
    }


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    from autodrawmap.server import _mapgeo_for_version

    print(f"[export] 读取底图版本 {VERSION}（复用 web mapgeo 管线）…")
    d = _mapgeo_for_version(VERSION)
    town_feats = d["towns"]
    county_feats = d["counties"]

    # 1) 与旧版一致的前端 Mercator 视口边界
    min_lon = min_lat = 1e9
    max_lon = max_lat = -1e9
    for f in town_feats:
        g = f["geometry"]
        coords = g["coordinates"]
        polys = [coords] if g["type"] == "Polygon" else coords
        for poly in polys:
            for ring in poly:
                for x, y in ring:
                    if x < min_lon: min_lon = x
                    if x > max_lon: max_lon = x
                    if y < min_lat: min_lat = y
                    if y > max_lat: max_lat = y

    pi = math.pi
    def mx(lng):
        return lng * pi / 180.0
    def my(lat):
        return math.log(math.tan(pi / 4.0 + lat * pi / 360.0))

    x0f, x1f = mx(min_lon), mx(max_lon)
    y0f, y1f = my(min_lat), my(max_lat)
    view_scale = VIEW_W / (x1f - x0f)
    view_h = round((y1f - y0f) * view_scale, 2)
    raster_w = RASTER_W
    raster_h = int(round(view_h * raster_w / VIEW_W))
    sx = raster_w / (x1f - x0f)
    sy = raster_h / (y1f - y0f)

    def to_view(lng, lat):
        return ((mx(lng) - x0f) * view_scale, (y1f - my(lat)) * view_scale)

    def proj_geom(geom):
        # WGS84 几何 -> 墨卡托像素坐标（与前端旧 toPx 完全一致）
        def fn(x, y, z=None):
            x = np.asarray(x, dtype=float)
            y = np.asarray(y, dtype=float)
            px = (np.deg2rad(x) - x0f) * sx
            py = (y1f - np.log(np.tan(pi / 4.0 + np.deg2rad(y) / 2.0))) * sy
            return px, py
        return shp_transform(fn, geom)

    # 2) 组织区域元数据（顺序即区域 ID-1）
    counties = []
    county_geoms = []
    county_rings = []
    county_bbox_px = {}
    for f in county_feats:
        p = f["properties"] or {}
        if not p.get("county"):
            continue
        geom = shp_shape(f["geometry"])
        if geom is None or geom.is_empty:
            continue
        meta = _geom_meta(geom, to_view)
        counties.append({
            "key": p["county"], "name": p["county"],
            "lp": meta["lp"], "bbox": meta["bbox"],
        })
        pg = proj_geom(geom)
        county_geoms.append(pg)
        county_rings.extend(_geom_rings_px(pg))
        county_bbox_px[p["county"]] = pg.bounds

    towns = []
    town_geoms = []
    town_rings = []
    for f in town_feats:
        p = f["properties"] or {}
        if not p.get("county") or not p.get("town"):
            continue
        geom = shp_shape(f["geometry"])
        if geom is None or geom.is_empty:
            continue
        meta = _geom_meta(geom, to_view)
        towns.append({
            "key": p["county"] + "|" + p["town"],
            "county": p["county"], "town": p["town"],
            "lp": meta["lp"], "bbox": meta["bbox"],
        })
        pg = proj_geom(geom)
        town_geoms.append(pg)
        town_rings.extend(_geom_rings_px(pg))

    print(f"[export] 县市 {len(counties)} / 乡镇 {len(towns)}，栅格 {raster_w}×{raster_h}")

    # 3) 附图黑框位置（像素坐标，与旧版 2% 内边距并共用右/底边完全一致）
    def make_inset_box(bounds):
        bx0, by0, bx1, by1 = bounds
        w = bx1 - bx0
        h = by1 - by0
        px, py = w * 0.02, h * 0.02
        return [bx0 - px, by0 - py, bx1 + px, by1 + py]

    inset_rects = []
    matsu_box = None
    if "連江縣" in county_bbox_px:
        matsu_box = make_inset_box(county_bbox_px["連江縣"])
        inset_rects.append(matsu_box)
    if "金門縣" in county_bbox_px:
        km = make_inset_box(county_bbox_px["金門縣"])
        if matsu_box:
            km[2] = matsu_box[2]           # 右邊共邊
            km[3] = matsu_box[3]           # 底邊共邊
        inset_rects.append(km)

    # 4) 分瓦片纯像素栅格化
    def build_tiles_for(geoms, rings, total_w, total_h, line_w, rects,
                        label, verbose=True):
        tiles = []
        total_bytes = 0
        n = 0
        tiles_x = (total_w + TILE_SIZE - 1) // TILE_SIZE
        tiles_y = (total_h + TILE_SIZE - 1) // TILE_SIZE
        for ty_i in range(tiles_y):
            ty = ty_i * TILE_SIZE
            th = min(TILE_SIZE, total_h - ty)
            for tx_i in range(tiles_x):
                tx = tx_i * TILE_SIZE
                tw = min(TILE_SIZE, total_w - tx)
                line_mask = _draw_tile_lines(rings, line_w, tx, ty, tw, th)
                im_black = Image.new("L", (tw, th), 0)
                db = ImageDraw.Draw(im_black)
                for rect in rects:
                    rx0, ry0, rx1, ry1 = rect
                    if rx1 < tx or rx0 > tx + tw or ry1 < ty or ry0 > ty + th:
                        continue
                    db.rectangle(
                        [round(rx0) - tx, round(ry0) - ty,
                         round(rx1) - tx, round(ry1) - ty],
                        outline=255, width=INSET_LINE_W)
                black_mask = np.asarray(im_black) > 127
                del im_black
                ids = _assign_region_ids(
                    geoms, line_mask, (th, tw),
                    Affine.translation(tx, ty), len(geoms))
                del line_mask
                png, nbytes = _encode_index_png(ids, black_mask)
                del ids, black_mask
                tiles.append({"x": tx, "y": ty, "w": tw, "h": th, "png": png})
                total_bytes += nbytes
                n += 1
                if verbose:
                    print(f"[export] {label} 瓦片 {n}/{tiles_x * tiles_y} "
                          f"({tx},{ty},{tw}×{th}) {nbytes / 1024:.0f} KB")
        return tiles, total_bytes

    # 4a) 全台整图（8000px 级）
    print("[export] 栅格化全台乡镇图…")
    town_tiles, town_bytes = build_tiles_for(
        town_geoms, town_rings, raster_w, raster_h, TOWN_LINE_W,
        inset_rects, "全台乡镇", verbose=False)
    print(f"[export] 全台乡镇瓦片合计 {town_bytes / 1024:.0f} KB")

    print("[export] 栅格化全台县市图…")
    county_tiles, county_bytes = build_tiles_for(
        county_geoms, county_rings, raster_w, raster_h, COUNTY_LINE_W,
        inset_rects, "全台县市", verbose=False)
    print(f"[export] 全台县市瓦片合计 {county_bytes / 1024:.0f} KB")

    # 4b) 各县市单独导出的高精度底图（长边 5500px，前端按需懒加载 JS）
    PIXEL_DIR = os.path.join(HERE, "data", "pixels")
    os.makedirs(PIXEL_DIR, exist_ok=True)
    county_files = {}
    view_per_global_x = VIEW_W / raster_w
    view_per_global_y = view_h / raster_h
    COUNTY_LONG = 5500

    def to_local_geom(g, crop_x, crop_y, crop_w, crop_h, out_w, out_h):
        def fn(x, y, z=None):
            x = np.asarray(x, dtype=float)
            y = np.asarray(y, dtype=float)
            vx = x * view_per_global_x
            vy = y * view_per_global_y
            return ((vx - crop_x) * out_w / crop_w,
                    (vy - crop_y) * out_h / crop_h)
        return shp_transform(fn, g)

    print(f"[export] 生成 {len(counties)} 个县市单独高精度底图（长边 {COUNTY_LONG}px）…")
    for ci, cmeta in enumerate(counties):
        ckey = cmeta["key"]
        idxs = [i for i, tm in enumerate(towns) if tm["county"] == ckey]
        if not idxs:
            continue
        # 用投影后的全局像素坐标求县市包围盒（转回视图坐标）
        bx0 = by0 = 1e18
        bx1 = by1 = -1e18
        for i in idxs:
            gb = town_geoms[i].bounds
            vx0, vy0 = gb[0] * view_per_global_x, gb[1] * view_per_global_y
            vx1, vy1 = gb[2] * view_per_global_x, gb[3] * view_per_global_y
            bx0 = min(bx0, vx0); by0 = min(by0, vy0)
            bx1 = max(bx1, vx1); by1 = max(by1, vy1)
        cw = bx1 - bx0
        ch = by1 - by0
        pad = max(cw, ch) * 0.02
        crop_x0 = bx0 - pad
        crop_y0 = by0 - pad
        crop_w = cw + pad * 2
        crop_h = ch + pad * 2
        if crop_w >= crop_h:
            out_w = COUNTY_LONG
            out_h = max(1, int(round(COUNTY_LONG * crop_h / crop_w)))
        else:
            out_h = COUNTY_LONG
            out_w = max(1, int(round(COUNTY_LONG * crop_w / crop_h)))
        local_geoms = [to_local_geom(town_geoms[i], crop_x0, crop_y0,
                                     crop_w, crop_h, out_w, out_h)
                       for i in idxs]
        local_rings = []
        for g in local_geoms:
            local_rings.extend(_geom_rings_px(g))
        line_w = max(2, int(round(COUNTY_LONG * 0.0009)))
        c_tiles, c_bytes = build_tiles_for(
            local_geoms, local_rings, out_w, out_h, line_w, [],
            ckey, verbose=False)
        keys = [towns[i]["key"] for i in idxs]
        ds = {"w": out_w, "h": out_h, "keys": keys, "tiles": c_tiles}
        fname = f"county_{ci}.js"
        rel = "./data/pixels/" + fname
        with open(os.path.join(PIXEL_DIR, fname), "w", encoding="utf-8") as fh:
            fh.write("window.PIXEL_COUNTIES=window.PIXEL_COUNTIES||{};")
            fh.write("window.PIXEL_COUNTIES[")
            fh.write(json.dumps(ckey, ensure_ascii=False))
            fh.write("]=")
            fh.write(json.dumps(ds, ensure_ascii=False, separators=(",", ":")))
            fh.write(";\n")
        county_files[ckey] = rel
        print(f"[export] 县市 {ci + 1}/{len(counties)} {ckey}: "
              f"{out_w}×{out_h}，{len(c_tiles)} 块瓦片，{c_bytes / 1024:.0f} KB")

    del town_geoms, town_rings, county_geoms, county_rings

    print("[export] 简化交互地图 GeoJSON…")
    geo_towns = [_simplify_feature(f) for f in town_feats]
    geo_counties = [_simplify_feature(f) for f in county_feats]

    payload = {
        "version": VERSION,
        "source": "SHP&JSON/coast115_osm/out/115/VILLAGE_NLSC_1150817_coastOSM_wgs84.shp",
        "simplify_tol_deg": SIMPLIFY_TOL,
        "round_nd": ROUND_ND,
        "towns": geo_towns,
        "counties": geo_counties,
        "pixel": {
            "w": raster_w,
            "h": raster_h,
            "viewW": VIEW_W,
            "viewH": view_h,
            "countyKeys": [c["key"] for c in counties],
            "townKeys": [t["key"] for t in towns],
            "countyTiles": county_tiles,
            "townTiles": town_tiles,
            "countyFiles": county_files,
            "countyLongSide": COUNTY_LONG,
        },
    }

    compact = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    os.makedirs(os.path.dirname(OUT_JS), exist_ok=True)
    with open(OUT_JS, "w", encoding="utf-8") as fh:
        fh.write("/* 自动生成，请勿手改；由 export_data.py 产出 */\n")
        fh.write("window.MAPDATA = ")
        fh.write(compact)
        fh.write(";\n")

    mb = len(compact.encode("utf-8")) / 1048576
    print(f"[export] 写出 {OUT_JS}（{mb:.2f} MB）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
