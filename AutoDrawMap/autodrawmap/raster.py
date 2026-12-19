# -*- coding: utf-8 -*-
"""线稿栅格化 + 4-连通洪水填充 + 自检（移植自 2008/2012 LegislationYuan 绘图管线精髓）。

核心做法（不是普通 buffer 栅格化）：
  ① 村里界 1px：PIL/Bresenham 1px 逐段直绘 → skimage.morphology.thin 取中心线
  ② 乡镇界 / 县市界：matplotlib(Agg, DPI=100) 绘线 → 阈值 40 二值化切掉抗锯齿灰边
  ③ 选区分界白线（如立委选区界）：几何法 difference(outer_boundary.buffer(half_w))，
     禁止像素遮罩相减；白线叠加在最后，外围黑线重合段让位黑线
  ④ 洪水填充：线稿为封闭堤坝，4-连通区域整块取众数单色 → 颜色永不跨线
  ⑤ 平票斜线纹：底色由 argmax 决定，第 2 名颜色以 45° 斜线叠在底色上
  ⑥ 自检：油漆桶单色不变量、允许色、逐像素几何参考、白线带/被剔除碎片回查
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from io import BytesIO
from typing import Dict, List, Optional, Sequence, Tuple

import cv2
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from affine import Affine
from PIL import Image, ImageDraw
from rasterio.features import rasterize
from scipy import ndimage
from shapely.ops import unary_union
from skimage.morphology import thin

from .basemap import drop_degenerate_holes, fast_union
from .color import hex_to_rgb255

THRESHOLD_VAL = 40
DPI = 100
TIE_STRIPE_PX = 5          # 2026NineInOne：45° 斜线纹宽 5px（20m/px 时约 100m）
TIE_RATE_EPS = 1e-9


@dataclass
class LineLayer:
    name: str
    geometries: List
    width_px: int
    color: str
    style: str = "agg"          # "village" | "agg"


@dataclass
class PartitionOverlay:
    """选区白线：必须用几何法让位给县市界/海岸线。"""
    geometries: List
    outer_geometries: List
    width_px: int
    color: str = "#FFFFFF"


@dataclass
class RasterResult:
    array: np.ndarray                 # H x W x 3 uint8（含线稿与白线）
    lines_mask: np.ndarray            # 所有黑线像素
    width_px: int
    height_px: int
    bounds: Tuple[float, float, float, float]
    mpp: float
    checks: Dict[str, int] = field(default_factory=dict)


# ---------------------- 几何/线稿工具（源自 2008 脚本） ----------------------
def to_px(coords, minx, maxy, sx, sy):
    """像素网格约定：像素 i 中心 = minx+(i+0.5)/sx（floor，与 matplotlib 一致）。"""
    return [(int(math.floor((x - minx) * sx)), int(math.floor((maxy - y) * sy)))
            for x, y in coords]


def extract_lines(gs):
    """把（Multi）LineString／GeometryCollection 摊平成坐标序列清单。"""
    parts = list(gs.geoms) if hasattr(gs, "geoms") else [gs]
    out = []
    for g in parts:
        if g is None or g.is_empty:
            continue
        if g.geom_type == "LineString":
            out.append(list(g.coords))
        elif g.geom_type == "MultiLineString":
            out.extend(list(ls.coords) for ls in g.geoms)
        elif g.geom_type == "GeometryCollection":
            out.extend(extract_lines(g))
    return out


def draw_layer(lines, width, w_px, h_px, minx, maxy, sx, sy):
    """Bresenham 逐段描绘 width 像素宽纯黑白线，返回 bool 数组。"""
    im = Image.new("L", (w_px, h_px), 255)
    d = ImageDraw.Draw(im)
    for coords in lines:
        pts = to_px(coords, minx, maxy, sx, sy)
        if len(pts) >= 2:
            d.line(pts, fill=0, width=width)
    arr = np.asarray(im) < 128
    del im
    return arr


def _render_mask(draw_fn, w_px, h_px, minx, maxx, miny, maxy,
                 dpi=DPI, threshold=THRESHOLD_VAL):
    """把 draw_fn(ax) 的绘制结果以 matplotlib(Agg) 光栅化 → 二值化遮罩。"""
    fig = plt.figure(figsize=(w_px / dpi, h_px / dpi), dpi=dpi)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(minx, maxx)
    ax.set_ylim(miny, maxy)
    ax.set_facecolor("white")
    draw_fn(ax)
    ax.axis("off")
    buf = BytesIO()
    plt.savefig(buf, format="png", dpi=dpi, pad_inches=0,
                bbox_inches=None, facecolor="white")
    plt.close(fig)
    buf.seek(0)
    img = cv2.imdecode(np.frombuffer(buf.getvalue(), np.uint8), cv2.IMREAD_COLOR)
    buf.close()
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    del img
    _, tmask = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY_INV)
    del gray
    return tmask > 0


def render_agg_line_mask(geometries, width_px, w_px, h_px,
                         minx, maxx, miny, maxy, crs=None):
    """matplotlib Agg 绘线 → 阈值二值化（乡镇界/县市界/附图框标准画法）。

    注意：Polygon/MultiPolygon 画 boundary；LineString/MultiLineString 直接画，
    不能对线再取 `.boundary`（会得到空几何，附图框曾因此完全画不出来）。
    """
    if width_px <= 0 or not geometries:
        return np.zeros((h_px, w_px), dtype=bool)
    geoms = [g for g in geometries if g is not None and not g.is_empty]
    if not geoms:
        return np.zeros((h_px, w_px), dtype=bool)
    polys = [g for g in geoms if g.geom_type in ("Polygon", "MultiPolygon")]
    lines = [g for g in geoms if g.geom_type in (
        "LineString", "MultiLineString", "LinearRing")]
    px2pt = 72.0 / DPI
    lw = width_px * px2pt

    def _draw(ax):
        if polys:
            gpd.GeoSeries(polys, crs=crs).boundary.plot(
                ax=ax, edgecolor="black", facecolor="none",
                linewidth=lw, antialiased=False, zorder=2)
        if lines:
            gpd.GeoSeries(lines, crs=crs).plot(
                ax=ax, edgecolor="black", facecolor="none",
                linewidth=lw, antialiased=False, zorder=2)

    return _render_mask(_draw, w_px, h_px, minx, maxx, miny, maxy)


def render_poly_mask(geom, w_px, h_px, minx, maxx, miny, maxy, crs=None):
    """把（多）边形整块填黑 → 二值化遮罩（用于选区白线带）。"""
    if geom is None or geom.is_empty:
        return np.zeros((h_px, w_px), dtype=bool)

    def _draw(ax):
        gpd.GeoSeries([geom], crs=crs).plot(
            ax=ax, facecolor="black", edgecolor="black",
            linewidth=0, antialiased=False)

    return _render_mask(_draw, w_px, h_px, minx, maxx, miny, maxy)


def render_village_mask(geometries, width_px, w_px, h_px, minx, maxy, sx, sy):
    """① 村里界：PIL 1px 直绘 → thin 取中心线。"""
    if width_px <= 0 or not geometries:
        return np.zeros((h_px, w_px), dtype=bool)
    # 不必先 unary_union 全部村里边界：全台 7 千多个多边形的边界并集
    # 会耗掉 1~2 分钟和大量内存；逐面取出边界直接描绘，重叠边落在同一批像素上，
    # 与先并集再描绘的结果一致。
    lines = []
    for g in geometries:
        if g is None or g.is_empty:
            continue
        lines.extend(extract_lines(g.boundary))
    arr = draw_layer(lines, max(1, width_px), w_px, h_px, minx, maxy, sx, sy)
    if width_px == 1:
        return thin(arr)
    return arr


# ---------------------- 洪水填充 + 平票斜线 ----------------------
def flood_fill(
    gdf: gpd.GeoDataFrame,
    fill_colors: Sequence[str],
    lines_mask: np.ndarray,
    shape: Tuple[int, int],
    transform: Affine,
    background_hex: str = "#FFFFFF",
):
    """4-连通洪水填充。返回 (arr, comp, ncomp, ids)。"""
    h, w = shape
    bg = hex_to_rgb255(background_hex)
    lut = np.vstack([
        np.array([bg], dtype=np.uint8),
        np.array([hex_to_rgb255(hx) for hx in fill_colors], dtype=np.uint8),
    ])
    ids = rasterize(
        ((g, i + 1) for i, g in enumerate(gdf.geometry)),
        out_shape=shape,
        transform=transform,
        fill=0,
        dtype="int32",
        all_touched=False,
    )
    free = (~lines_mask).astype(np.uint8)
    ncomp, comp = cv2.connectedComponents(free, connectivity=4)
    del free
    comp_flat = comp.ravel()
    ids_flat = ids.ravel()

    seed = np.zeros(ncomp, dtype=np.int32)
    seed[comp_flat] = ids_flat
    # 大画布分块统计多数票，避免一次性生成整幅 float64 权重数组。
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
        m = (comp == b)
        vals = ids[m].ravel()
        seed[b] = int(np.bincount(vals, minlength=len(fill_colors) + 1).argmax())
    del comp_flat, ids_flat
    arr = np.empty((h, w, 3), dtype=np.uint8)
    rows_per_chunk = max(1, 4_000_000 // max(w, 1))
    for y0 in range(0, h, rows_per_chunk):
        y1 = min(y0 + rows_per_chunk, h)
        arr[y0:y1] = lut[seed[comp[y0:y1]]]
    return arr, comp, ncomp, ids


def check_single_color(arr: np.ndarray, ncomp: int, comp: np.ndarray) -> int:
    """每个非线 4-连通区域必须只含一种颜色。"""
    c = (arr[..., 0].astype(np.int32) << 16) | \
        (arr[..., 1].astype(np.int32) << 8) | arr[..., 2].astype(np.int32)
    idx = np.arange(1, ncomp)
    if len(idx) == 0:
        return 0
    mn = ndimage.minimum(c, comp, index=idx)
    mx = ndimage.maximum(c, comp, index=idx)
    return int((mn != mx).sum())


def apply_tie_stripes(
    arr: np.ndarray,
    tie_hexes: Sequence[Optional[str]],
    shape: Tuple[int, int],
    transform: Affine,
    lines_mask: np.ndarray,
    geometries: Sequence,
    stripe_px: int = TIE_STRIPE_PX,
) -> int:
    """平票图斑叠 45° 斜线纹：底色仍为第一名颜色，条纹为第二名颜色。"""
    items = [(i, hx) for i, hx in enumerate(tie_hexes)
             if isinstance(hx, str) and hx]
    if not items:
        return 0
    h, w = shape
    geoms = []
    colors = []
    for compact_i, (orig_i, hx) in enumerate(items):
        g = geometries[orig_i]
        if g is None or g.is_empty:
            continue
        geoms.append((g, compact_i + 1))
        colors.append(hex_to_rgb255(hx))
    if not geoms:
        return 0
    tids = rasterize(
        geoms, out_shape=shape, transform=transform,
        fill=0, dtype="int32", all_touched=False)
    color_arr = np.array(colors, dtype=np.uint8)
    # 斜纹周期只取决于 (x+y) mod (2*stripe_px)，按行号 mod 分组用 1D 行模板
    # 广播，避免在大画布上创建整幅 int32 的 yy+xx 临时数组。
    xx = np.arange(w, dtype=np.int32)
    period = 2 * stripe_px
    for r in range(period):
        if r >= h:
            break
        stripe_row = (((xx + r) // stripe_px) % 2) == 1
        sub_tids = tids[r::period]
        m = (sub_tids > 0) & stripe_row[None, :] & (~lines_mask[r::period])
        if m.any():
            arr[r::period][m] = color_arr[sub_tids[m] - 1]
        del stripe_row, sub_tids, m
    del tids, xx
    return len(geoms)


def geometry_reference_check(
    arr: np.ndarray,
    ids: np.ndarray,
    fill_colors: Sequence[str],
    lines_mask: np.ndarray,
    background_hex: str,
    tie_hexes: Optional[Sequence[Optional[str]]] = None,
    geometries: Optional[Sequence] = None,
    transform: Optional[Affine] = None,
) -> Tuple[int, int]:
    """独立几何参考：逐像素比较颜色与 rasterize 图斑期望（含平票斜线）。

    返回 (与几何参考不同色像素数, 图斑外非背景像素数)。
    """
    bg = np.array(hex_to_rgb255(background_hex), dtype=np.uint8)
    fill = np.array([hex_to_rgb255(hx) for hx in fill_colors], dtype=np.uint8)
    h, w = ids.shape
    tids = None
    tl = None
    if tie_hexes and geometries is not None:
        items = [(i, hx) for i, hx in enumerate(tie_hexes)
                 if isinstance(hx, str) and hx]
        if items:
            geoms = [(geometries[i], k + 1) for k, (i, _hx) in enumerate(items)
                     if geometries[i] is not None and not geometries[i].is_empty]
            if geoms:
                tids = rasterize(
                    geoms, out_shape=ids.shape, transform=transform,
                    fill=0, dtype="int32", all_touched=False)
                tl = np.array([hex_to_rgb255(hx) for _i, hx in items],
                              dtype=np.uint8)
    # 分块比较，避免在大画布上同时创建整幅 exp / inside / mismatch 临时数组。
    wrong = 0
    outside = 0
    period = 2 * TIE_STRIPE_PX
    xx = np.arange(w, dtype=np.int32)
    rows_per_chunk = max(1, 4_000_000 // max(w, 1))
    for y0 in range(0, h, rows_per_chunk):
        y1 = min(y0 + rows_per_chunk, h)
        arr_c = arr[y0:y1]
        ids_c = ids[y0:y1]
        lm_c = lines_mask[y0:y1]
        exp_c = np.empty_like(arr_c)
        exp_c[:] = bg
        inside_c = ids_c > 0
        if len(fill) and inside_c.any():
            exp_c[inside_c] = fill[ids_c[inside_c] - 1]
        if tids is not None:
            for r in range(period):
                off = (r - y0) % period
                if y0 + off >= y1:
                    continue
                stripe_row = (((xx + r) // TIE_STRIPE_PX) % 2) == 1
                sub_tids = tids[y0 + off:y1:period]
                m = (sub_tids > 0) & stripe_row[None, :] & (~lm_c[off::period])
                if m.any():
                    exp_c[off::period][m] = tl[sub_tids[m] - 1]
                del stripe_row, sub_tids, m
        mismatch = (arr_c != exp_c).any(axis=2) & ~lm_c
        wrong += int(mismatch.sum())
        outside += int((mismatch & ~inside_c).sum())
        del arr_c, ids_c, lm_c, exp_c, inside_c, mismatch
    del xx
    if tids is not None:
        del tids
    return wrong, outside


def _compute_partition_band(
    partition: PartitionOverlay,
    w_px: int, h_px: int,
    minx: float, maxx: float, miny: float, maxy: float,
    m_per_px: float, crs=None,
):
    """几何法选区白线：district_boundary.difference(outer_boundary.buffer(half_w))。

    返回 (band_mask, fragment_mask, kept_km)。
    """
    zero = np.zeros((h_px, w_px), dtype=bool)
    if partition.width_px <= 0 or not partition.geometries:
        return zero, zero, 0.0
    half_w_m = partition.width_px * m_per_px / 2.0
    outer_lines = []
    for g in partition.outer_geometries:
        if g is None or g.is_empty:
            continue
        outer_lines.append(drop_degenerate_holes(g).boundary)
    outer_boundary = unary_union(outer_lines) if outer_lines else None
    district_boundary = unary_union(
        [g.boundary for g in partition.geometries if g is not None and not g.is_empty])
    if district_boundary.is_empty:
        return zero, zero, 0.0
    if outer_boundary is not None and not outer_boundary.is_empty:
        white_line = district_boundary.difference(outer_boundary.buffer(half_w_m))
    else:
        white_line = district_boundary
    band_mask = zero
    if not white_line.is_empty:
        band_mask = render_poly_mask(
            white_line.buffer(half_w_m), w_px, h_px, minx, maxx, miny, maxy, crs=crs)
    # 被剔除的立委界段：区分正常海岸弧与 GEOS 浮点碎片，碎片要在最终图上回查
    fragment_mask = zero
    if outer_boundary is not None and not outer_boundary.is_empty:
        removed = district_boundary.difference(white_line)
        if not removed.is_empty:
            frag = removed.difference(outer_boundary.buffer(half_w_m + 2.0))
            if not frag.is_empty:
                lines = extract_lines(frag)
                if lines:
                    fragment_mask = draw_layer(
                        lines, 1, w_px, h_px, minx, maxy,
                        w_px / (maxx - minx), h_px / (maxy - miny))
    return band_mask, fragment_mask, float(white_line.length / 1000.0)


def render_raster(
    gdf: gpd.GeoDataFrame,
    fill_colors: Sequence[str],
    line_layers: Sequence[LineLayer],
    mpp: float,
    max_pixels: int,
    padding_frac: float,
    background_hex: str = "#FFFFFF",
    run_checks: bool = True,
    partition: Optional[PartitionOverlay] = None,
    tie_hexes: Optional[Sequence[Optional[str]]] = None,
    min_hole_area: float = 10000.0,
    extra_rects: Optional[Sequence[Tuple[float, float, float, float]]] = None,
) -> RasterResult:
    minx, miny, maxx, maxy = gdf.total_bounds
    if extra_rects:
        for bx0, by0, bx1, by1 in extra_rects:
            minx, miny = min(minx, bx0), min(miny, by0)
            maxx, maxy = max(maxx, bx1), max(maxy, by1)
    span_x = max(maxx - minx, 1e-6)
    span_y = max(maxy - miny, 1e-6)
    pad_x = span_x * padding_frac
    pad_y = span_y * padding_frac
    xmin, xmax = minx - pad_x, maxx + pad_x
    ymin, ymax = miny - pad_y, maxy + pad_y
    geo_w, geo_h = xmax - xmin, ymax - ymin
    # 与旧脚本一致：超过 max_pixels 时自动放大比例尺（不是报错）
    eff_mpp = max(float(mpp), geo_w / max_pixels, geo_h / max_pixels)
    w_px = int(math.ceil(geo_w / eff_mpp))
    h_px = int(math.ceil(geo_h / eff_mpp))
    w_px = min(w_px, max_pixels)
    h_px = min(h_px, max_pixels)
    mpp = eff_mpp
    # 与 matplotlib/洪水填充共用同一像素网格（避免横纵比例微小差异）
    sx = w_px / geo_w
    sy = h_px / geo_h
    m_per_px = geo_w / w_px
    shape = (h_px, w_px)
    transform = Affine(1.0 / sx, 0.0, xmin, 0.0, -1.0 / sy, ymax)

    # ①/② 线稿层（村里界 thin，乡镇/县市界 Agg+阈值）
    line_masks: List[Tuple[LineLayer, np.ndarray]] = []
    barrier = np.zeros(shape, dtype=bool)
    village_skel = None
    town_mask = None
    for layer in line_layers:
        if layer.width_px <= 0:
            continue
        if layer.style == "village":
            mask = render_village_mask(
                layer.geometries, layer.width_px, w_px, h_px,
                xmin, ymax, sx, sy)
            village_skel = mask
        else:
            mask = render_agg_line_mask(
                layer.geometries, layer.width_px, w_px, h_px,
                xmin, xmax, ymin, ymax, crs=gdf.crs)
            if layer.name == "township":
                town_mask = mask
        line_masks.append((layer, mask))
        barrier |= mask

    checks: Dict[str, int] = {}
    # 洪水填充
    fill_only, comp, ncomp, ids = flood_fill(
        gdf, fill_colors, barrier, shape, transform, background_hex)

    if run_checks:
        checks["non_single_color_regions"] = check_single_color(fill_only, ncomp, comp)
        # 退化内环检查（外轮廓清理后剩余应为 0）
        union = fast_union(gdf.geometry.tolist())
        union = drop_degenerate_holes(union, min_hole_area)
        parts = list(union.geoms) if hasattr(union, "geoms") else [union]
        checks["degenerate_holes_remaining"] = sum(
            len(p.interiors) for p in parts if p.geom_type == "Polygon")
        if village_skel is not None and town_mask is not None:
            v_only = village_skel & ~town_mask
            eroded = ndimage.binary_erosion(v_only, structure=np.ones((2, 2), dtype=bool))
            checks["village_2x2_blocks"] = int(eroded.sum())
            del v_only, eroded

    # ③ 平票斜线（单色不变量检查之后就地叠加，无需复制一份整幅 RGB）
    fill_colored = fill_only
    if tie_hexes:
        apply_tie_stripes(fill_colored, tie_hexes, shape, transform,
                          barrier, list(gdf.geometry))

    # ④ 几何参考自检（叠加黑线/白线前，含平票斜线期望）
    if run_checks:
        wrong, outside = geometry_reference_check(
            fill_colored, ids, fill_colors, barrier, background_hex,
            tie_hexes=tie_hexes, geometries=list(gdf.geometry), transform=transform)
        checks["geom_ref_mismatch_pixels"] = wrong
        checks["outside_nonwhite_pixels"] = outside
        checks["geom_ref_tolerance_pixels"] = int(0.0002 * w_px * h_px)

    # ⑤ 叠加黑线
    arr = fill_colored
    for layer, mask in line_masks:
        rgb = np.array(hex_to_rgb255(layer.color), dtype=np.uint8)
        arr[mask] = rgb

    # ⑥ 选区白线（几何法）叠加在最后
    if partition is not None and partition.width_px > 0:
        band_mask, fragment_mask, kept_km = _compute_partition_band(
            partition, w_px, h_px, xmin, xmax, ymin, ymax, m_per_px, crs=gdf.crs)
        if band_mask.any():
            arr[band_mask] = np.array(hex_to_rgb255(partition.color), dtype=np.uint8)
        if run_checks:
            black = (arr == 0).all(axis=2) if partition.color.upper() != "#000000" else np.zeros(shape, bool)
            checks["partition_band_black_pixels"] = int((black & band_mask).sum())
            checks["partition_fragment_black_pixels"] = int((black & fragment_mask).sum())
            checks["partition_kept_km_x100"] = int(round(kept_km * 100))
        del band_mask, fragment_mask

    if run_checks:
        allowed = {hex_to_rgb255(background_hex)}
        allowed.update(hex_to_rgb255(c) for c in fill_colors)
        allowed.update(hex_to_rgb255(l.color) for l in line_layers if l.width_px > 0)
        if partition is not None and partition.width_px > 0:
            allowed.add(hex_to_rgb255(partition.color))
        if tie_hexes:
            allowed.update(hex_to_rgb255(hx) for hx in tie_hexes
                           if isinstance(hx, str) and hx)
        # 24-bit RGB 颜色查表（16MB），分块扫描，避免大画布上生成 int64 全图数组。
        ok_lut = np.zeros(1 << 24, dtype=bool)
        for r, g, b in allowed:
            ok_lut[(r << 16) | (g << 8) | b] = True
        bad = 0
        rows_per_chunk = max(1, 4_000_000 // max(w_px, 1))
        for y0 in range(0, h_px, rows_per_chunk):
            block = arr[y0:y0 + rows_per_chunk].astype(np.int32)
            code = ((block[..., 0] << 16) | (block[..., 1] << 8)
                    | block[..., 2])
            bad += int(code.size - np.count_nonzero(ok_lut[code]))
            del block, code
        checks["disallowed_color_pixels"] = bad
        del ok_lut

    del ids, fill_colored, fill_only
    return RasterResult(
        array=arr,
        lines_mask=barrier,
        width_px=w_px,
        height_px=h_px,
        bounds=(xmin, ymin, xmax, ymax),
        mpp=m_per_px,
        checks=checks,
    )
