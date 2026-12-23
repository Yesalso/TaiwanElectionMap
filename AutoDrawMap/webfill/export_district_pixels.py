# -*- coding: utf-8 -*-
"""生成「区域立法委员选举区」纯像素区域索引底图，供 webfill 前端 PNG 导出。

与 export_data.py 完全同一投影/栅格口径：
  - 视图逻辑坐标 1000 宽，栅格 8000px（长边约 11482px），瓦片 2000px。
  - 投影边界从 mapdata.js 的 towns GeoJSON 经纬度算（与原脚本一致），
    保证选区像素底图与县市/乡镇像素底图像素级对齐。
  - 线稿为堤坝、4-连通取众数分配唯一区域 ID，边界烘焙成白线。

输入:  data/mapdata.js (投影参数 + townKeys 顺序) + 各年份选区几何：
         --era 2019（默认） data/districts.js        -> data/district_pixels.js
         --era 2016        data/districts_2016.js   -> data/district_pixels_2016.js
         --era 2008        data/districts_2008.js   -> data/district_pixels_2008.js
输出:  window.DISTRICT_PIXELS / _2016 / _2008 = {keys, tiles, w, h}
       keys 顺序必須与对应 districts_*.js 一致（像素索引 id = keys 下标 + 1）。
执行:
    "C:/Users/Windows/AppData/Local/Programs/Python/Python313/python.exe" export_district_pixels.py
    "C:/Users/Windows/AppData/Local/Programs/Python/Python313/python.exe" export_district_pixels.py --era 2016
    "C:/Users/Windows/AppData/Local/Programs/Python/Python313/python.exe" export_district_pixels.py --era 2008
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
import cv2
from PIL import Image, ImageDraw
from rasterio.features import rasterize
from affine import Affine
from shapely.geometry import shape
from shapely.ops import transform as shp_transform

HERE = os.path.dirname(os.path.abspath(__file__))
MAPDATA = os.path.join(HERE, "data", "mapdata.js")
DISTRICTS = os.path.join(HERE, "data", "districts.js")
OUT_JS = os.path.join(HERE, "data", "district_pixels.js")

VIEW_W = 1000.0
RASTER_W = 8000
TILE_SIZE = 2000
TOWN_LINE_W = 8
INSET_LINE_W = 16


def load_js_object(path, varname):
    txt = open(path, encoding="utf-8").read()
    i = txt.index("=") + 1
    s = txt[i:].strip()
    if s.endswith(";"):
        s = s[:-1]
    return json.loads(s)


def _iter_polys(geom):
    if geom is None or geom.is_empty:
        return
    if geom.geom_type == "Polygon":
        yield geom
    elif geom.geom_type == "MultiPolygon":
        for p in geom.geoms:
            yield p


def _geom_rings_px(geom):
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


def _assign_region_ids(geoms, line_mask, shape_, transform, nregions):
    h, w = shape_
    raw_ids = rasterize(
        ((g, i + 1) for i, g in enumerate(geoms)),
        out_shape=shape_, transform=transform, fill=0, dtype="int32", all_touched=False)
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
    out = np.zeros(shape_, dtype=np.int32)
    rows_per_chunk = max(1, 4_000_000 // max(w, 1))
    for y0 in range(0, h, rows_per_chunk):
        y1 = min(y0 + rows_per_chunk, h)
        out[y0:y1] = seed[comp[y0:y1]]
    out[line_mask] = 0
    return out


def _encode_index_png(ids, black_mask):
    import base64
    import io
    h, w = ids.shape
    rgb = np.zeros((h, w, 3), dtype=np.uint8)
    rgb[..., 0] = (ids & 0xFF).astype(np.uint8)
    rgb[..., 1] = ((ids >> 8) & 0xFF).astype(np.uint8)
    rgb[..., 2] = black_mask.astype(np.uint8) * 255
    buf = io.BytesIO()
    Image.fromarray(rgb, mode="RGB").save(buf, format="PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return "data:image/png;base64," + b64, len(buf.getvalue())


def main():
    import argparse
    ap = argparse.ArgumentParser(description="导出国会选区纯像素区域索引底图")
    ap.add_argument("--era", choices=("2019", "2016", "2008"), default="2019",
                    help="2019=districts.js；2016=districts_2016.js；2008=districts_2008.js（各自輸出對應 pixel js）")
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if args.era == "2016":
        districts_js = os.path.join(HERE, "data", "districts_2016.js")
        out_js = os.path.join(HERE, "data", "district_pixels_2016.js")
        var_name = "DISTRICT_PIXELS_2016"
        data_var = "DISTRICT_DATA_2016"
    elif args.era == "2008":
        districts_js = os.path.join(HERE, "data", "districts_2008.js")
        out_js = os.path.join(HERE, "data", "district_pixels_2008.js")
        var_name = "DISTRICT_PIXELS_2008"
        data_var = "DISTRICT_DATA_2008"
    else:
        districts_js = DISTRICTS
        out_js = OUT_JS
        var_name = "DISTRICT_PIXELS"
        data_var = "DISTRICT_DATA"
    print(f"[era] {args.era}: {os.path.basename(districts_js)} -> {os.path.basename(out_js)} (window.{var_name})")
    md = load_js_object(MAPDATA, "MAPDATA")
    dd = load_js_object(districts_js, data_var)
    px = md["pixel"]
    towns = md["towns"]

    # 复现 export_data.py 的投影边界（从 towns 经纬度）
    min_lon = min_lat = 1e9
    max_lon = max_lat = -1e9
    for f in towns:
        g = f["geometry"]
        c = g["coordinates"]
        polys = [c] if g["type"] == "Polygon" else c
        for poly in polys:
            for ring in poly:
                for x, y in ring:
                    if x < min_lon: min_lon = x
                    if x > max_lon: max_lon = x
                    if y < min_lat: min_lat = y
                    if y > max_lat: max_lat = y
    pi = math.pi
    def mx(l): return l * pi / 180.0
    def my(a): return math.log(math.tan(pi / 4.0 + a * pi / 360.0))
    x0f, x1f = mx(min_lon), mx(max_lon)
    y0f, y1f = my(min_lat), my(max_lat)
    view_scale = VIEW_W / (x1f - x0f)
    view_h = round((y1f - y0f) * view_scale, 2)
    raster_w = RASTER_W
    raster_h = int(round(view_h * raster_w / VIEW_W))
    sx = raster_w / (x1f - x0f)
    sy = raster_h / (y1f - y0f)
    print(f"[proj] raster {raster_w}x{raster_h}, viewH={view_h}, "
          f"scale sx={sx:.2f} sy={sy:.2f}")
    if (raster_w, raster_h) != (px["w"], px["h"]):
        print(f"[警告] 投影尺寸与 mapdata 不一致: {(raster_w, raster_h)} vs {(px['w'], px['h'])}")

    def proj_geom(geom):
        def fn(x, y, z=None):
            x = np.asarray(x, dtype=float)
            y = np.asarray(y, dtype=float)
            px_ = (np.deg2rad(x) - x0f) * sx
            py_ = (y1f - np.log(np.tan(pi / 4.0 + np.deg2rad(y) / 2.0))) * sy
            return px_, py_
        return shp_transform(fn, geom)

    feats = dd["districts"]
    keys = [f["properties"]["key"] for f in feats]
    geoms = []
    rings = []
    for f in feats:
        g = shape(f["geometry"])
        pg = proj_geom(g)
        geoms.append(pg)
        rings.extend(_geom_rings_px(pg))
    print(f"[geom] 选区 {len(geoms)} 个")

    # 金门/连江附图黑框（从 mapdata 的 countyTiles 口径无法直接取矩形，
    # 用县市 bbox 复现 make_inset_box + 共边规则）
    inset_rects = []
    county_feats = md["counties"]
    cb = {}
    for f in county_feats:
        c = f["properties"]["county"]
        if c in ("金門縣", "連江縣"):
            g = shape(f["geometry"])
            pg = proj_geom(g)
            bx = pg.bounds
            cb[c] = bx
    def make_inset_box(bounds):
        bx0, by0, bx1, by1 = bounds
        w, h = bx1 - bx0, by1 - by0
        pxx, pyy = w * 0.02, h * 0.02
        return [bx0 - pxx, by0 - pyy, bx1 + pxx, by1 + pyy]
    matsu = make_inset_box(cb["連江縣"]) if "連江縣" in cb else None
    if matsu:
        inset_rects.append(matsu)
    if "金門縣" in cb:
        km = make_inset_box(cb["金門縣"])
        if matsu:
            km[2] = matsu[2]
            km[3] = matsu[3]
        inset_rects.append(km)

    tiles = []
    total_bytes = 0
    n_tx = (raster_w + TILE_SIZE - 1) // TILE_SIZE
    n_ty = (raster_h + TILE_SIZE - 1) // TILE_SIZE
    for ty_i in range(n_ty):
        ty = ty_i * TILE_SIZE
        th = min(TILE_SIZE, raster_h - ty)
        for tx_i in range(n_tx):
            tx = tx_i * TILE_SIZE
            tw = min(TILE_SIZE, raster_w - tx)
            line_mask = _draw_tile_lines(rings, TOWN_LINE_W, tx, ty, tw, th)
            im_black = Image.new("L", (tw, th), 0)
            db = ImageDraw.Draw(im_black)
            for rect in inset_rects:
                rx0, ry0, rx1, ry1 = rect
                if rx1 < tx or rx0 > tx + tw or ry1 < ty or ry0 > ty + th:
                    continue
                db.rectangle([round(rx0) - tx, round(ry0) - ty,
                              round(rx1) - tx, round(ry1) - ty],
                             outline=255, width=INSET_LINE_W)
            black_mask = np.asarray(im_black) > 127
            del im_black
            ids = _assign_region_ids(geoms, line_mask, (th, tw),
                                     Affine.translation(tx, ty), len(geoms))
            del line_mask
            png, nb = _encode_index_png(ids, black_mask)
            del ids, black_mask
            tiles.append({"x": tx, "y": ty, "w": tw, "h": th, "png": png})
            total_bytes += nb
        print(f"[tile] 行 {ty_i + 1}/{n_ty} 完成")

    payload = {"w": raster_w, "h": raster_h, "keys": keys, "tiles": tiles}
    with open(out_js, "w", encoding="utf-8") as fh:
        fh.write("/* 自动生成，请勿手改；由 export_district_pixels.py" + ("" if args.era == "2019" else " --era " + args.era) + " 产出 */\n")
        fh.write("window." + var_name + " = ")
        fh.write(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
        fh.write(";\n")
    mb = os.path.getsize(out_js) / 1048576
    print(f"[写出] {out_js} ({mb:.2f} MB, {len(tiles)} 瓦片)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
