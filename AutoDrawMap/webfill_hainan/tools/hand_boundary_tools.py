# -*- coding: utf-8 -*-
"""手绘界线处理可复用工具（从 webfill_hainan/export_data.py 抽取整理）。

适用场景：行政区划地图项目里，用户交来一个 boundaries-*.shp（边界编辑器导出的整岛界线，
既含原有界线也含新画的手绘线），需要把新增手绘线当作正常界线切分乡镇图斑、按方位命名，
而不是简单叠画一条线。

核心函数
--------
load_new_hand_lines(shp_pattern, town_geoms, town_counties, ...)
    从最新 boundaries-*.shp 中挑出「与现有乡镇边界重合比例 < 阈值」的线，并归属到县市。
split_polygon_by_lines(poly, lines)
    用若干手绘线迭代切分单个乡镇多边形，返回切出的 Polygon 列表（面积守恒）。
direction_names(pieces)
    给切出的各块命名：两块按质心纬度分 北/南；三块及以上按八方位并自动去重。

典型用法（伪代码）
------------------
    import geopandas as gpd
    from hand_boundary_tools import load_new_hand_lines, split_polygon_by_lines, direction_names

    g = gpd.read_file("Hainan_town_new.shp").set_crs("EPSG:4326", allow_override=True)
    lines = load_new_hand_lines(r"D:/.../boundaries-*.shp", list(g.geometry), list(g["COUNTY"]))
    # 每条线找重叠最长（线落在图斑内部）的乡镇 → split_polygon_by_lines → direction_names
    # 新块命名 = 原名 + 方位字，CODE 加后缀 -1/-2，并保留 BASE_TOWN=原名 供选区归并。
"""
from __future__ import annotations

import glob
import math
import os
import shutil
import tempfile

import geopandas as gpd
from shapely.geometry import LineString, Polygon
from shapely.ops import split, unary_union
from shapely.strtree import STRtree


def _iter_lines(geom):
    """把 LineString / MultiLineString / GeometryCollection 统一展开为线。"""
    if geom is None or geom.is_empty:
        return
    t = geom.geom_type
    if t in ("LineString", "LinearRing"):
        yield geom
    elif t in ("MultiLineString", "GeometryCollection"):
        for q in geom.geoms:
            yield from _iter_lines(q)


def load_new_hand_lines(shp_pattern, town_geoms, town_counties, coincide_ratio=0.5, verbose=True):
    """从最新 boundaries-*.shp 中提取新增手绘界线。

    参数
    ----
    shp_pattern : str
        SHP 路径，或含通配符的 glob（如 ``r"D:/proj/boundaries-*.shp"``）；有多个时取文件名
        字典序最新的一个（文件名通常带时间戳 boundaries-YYYYMMDD-HHMM.shp）。
        SHP 可以只有 .shp 没有 .shx/.dbf：会复制到临时目录并设 SHAPE_RESTORE_SHX=YES 读取，
        不会改动/污染原文件。
    town_geoms : list[Polygon]
        现行乡镇图斑几何（WGS84）。
    town_counties : list[str]
        与 town_geoms 一一对应的县市名（展示名或内部名均可，只要一致）。
    coincide_ratio : float
        线与现有乡镇边界重合长度占比低于该值 → 判为新增手绘线（实测原界线=1.0、手绘线=0.0）。

    返回
    ----
    list[(county, LineString)]：每条新线及其归属县市（线内部与哪个县市图斑重合最长）。
    """
    cands = sorted(glob.glob(shp_pattern))
    if not cands and os.path.exists(shp_pattern):
        cands = [shp_pattern]
    if not cands:
        return []
    src = cands[-1]

    tmpd = tempfile.mkdtemp(prefix="handbnd_")
    try:
        base = os.path.splitext(src)[0]
        stem = os.path.basename(base)
        for ext in (".shp", ".shx", ".dbf", ".prj", ".cpg"):
            if os.path.exists(base + ext):
                shutil.copyfile(base + ext, os.path.join(tmpd, stem + ext))
        dst = os.path.join(tmpd, stem + ".shp")
        os.environ["SHAPE_RESTORE_SHX"] = "YES"
        hb = gpd.read_file(dst)
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)

    if hb.crs is not None and hb.crs.to_epsg() != 4326:
        hb = hb.to_crs("EPSG:4326")

    bounds = [g_.boundary for g_ in town_geoms]
    tree = STRtree(bounds)
    out = []
    for geom in hb.geometry:
        if geom is None or geom.is_empty:
            continue
        for ln in _iter_lines(geom):
            if ln.is_empty or ln.length <= 0:
                continue
            inter = 0.0
            for j in tree.query(ln):
                inter += ln.intersection(bounds[j]).length
            if inter / ln.length >= coincide_ratio:
                continue  # 与既有乡镇界重合 → 原有界线，跳过
            by_county = {}
            for j in tree.query(ln):
                l = ln.intersection(town_geoms[j]).length
                if l > 0:
                    c = town_counties[j]
                    by_county[c] = by_county.get(c, 0.0) + l
            county = max(by_county, key=by_county.get) if by_county else town_counties[0]
            out.append((county, ln))
    if verbose:
        print(f"[手绘界线] {os.path.basename(src)} → 新增手绘界线 {len(out)} 条"
              + ("：" + "、".join(f"{c}({ln.length * 105:.1f}km)" for c, ln in out) if out else ""))
    return out


def split_polygon_by_lines(poly, lines):
    """用若干条线迭代切分一个多边形，返回切出的多边形列表（按面积从大到小）。

    要求线两端落在多边形边界上且整体位于多边形内部（手绘界线应满足）；若某条线切不动则原样保留。
    """
    pieces = [poly]
    for ln in lines:
        nxt = []
        for p_ in pieces:
            if p_.intersection(ln).length > 0.99 * ln.length:
                sp = None
                try:
                    sp = split(p_, ln)
                except Exception:
                    sp = None
                if sp is not None and hasattr(sp, "geoms") and len(sp.geoms) >= 2:
                    nxt.extend(list(sp.geoms))
                    continue
            nxt.append(p_)
        pieces = nxt
    pieces.sort(key=lambda p_: p_.area, reverse=True)
    return pieces


def direction_names(pieces, ns_pair=True):
    """给切出的图斑按方位命名（繁体单字）。

    - 两块：``ns_pair=True``（当前项目规则）按质心纬度分「北 / 南」；
      ``ns_pair=False`` 可改为按质心经度分「東 / 西」。
    - 三块及以上：按相对整体质心的八方位（東 / 東北 / 北 / 西北 / 西 / 西南 / 南 / 東南），
      重名时自动加 2、3… 后缀。
    """
    n = len(pieces)
    if n <= 1:
        return [""]
    if n == 2:
        ca, cb = pieces[0].centroid, pieces[1].centroid
        if ns_pair:
            return ["北", "南"] if ca.y > cb.y else ["南", "北"]
        return ["東", "西"] if ca.x > cb.x else ["西", "東"]
    c = unary_union(pieces).centroid
    names8 = ["東", "東北", "北", "西北", "西", "西南", "南", "東南"]
    out, seen = [], {}
    for p_ in pieces:
        pc = p_.centroid
        ang = math.degrees(math.atan2(pc.y - c.y, pc.x - c.x)) % 360
        d_ = names8[int(((ang + 22.5) % 360) // 45)]
        seen[d_] = seen.get(d_, 0) + 1
        out.append(d_ if seen[d_] == 1 else f"{d_}{seen[d_]}")
    return out