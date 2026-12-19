# -*- coding: utf-8 -*-
"""SHP 底图读取、CRS 统一、县市过滤与行政层级 dissolve。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from scipy.spatial import cKDTree
from shapely.geometry import GeometryCollection, MultiPolygon, Polygon
from shapely.ops import unary_union

from .names import county_key, norm_text, strip_town_suffix, strip_village_suffix
from .spec import BaseMapSpec


@dataclass
class BaseLayers:
    level: str
    village_gdf: gpd.GeoDataFrame
    town_gdf: gpd.GeoDataFrame
    county_gdf: gpd.GeoDataFrame
    units_gdf: gpd.GeoDataFrame
    inset_boxes: List[Tuple[str, Tuple[float, float, float, float], int]] = field(default_factory=list)
    whole_taiwan: bool = False
    merged_county_geom: Optional[object] = None


TAIWAN_ALL_COUNTIES = {
    "臺北市", "新北市", "桃園市", "臺中市", "臺南市", "高雄市",
    "基隆市", "新竹市", "嘉義市", "新竹縣", "苗栗縣", "彰化縣",
    "南投縣", "雲林縣", "嘉義縣", "屏東縣", "宜蘭縣", "花蓮縣",
    "臺東縣", "澎湖縣", "金門縣", "連江縣",
}


def is_whole_taiwan(spec: BaseMapSpec) -> bool:
    if spec.county is None:
        return True
    vals = spec.county if isinstance(spec.county, (list, tuple)) else [spec.county]
    keys = {county_key(x) for x in vals}
    return TAIWAN_ALL_COUNTIES.issubset(keys)


def _polygon_parts(geom) -> List[Polygon]:
    """递归提取几何中的全部 Polygon 部件，过滤 LineString 等退化残留。

    2012 JSON 个别要素投影到 EPSG:3826 后自相交，make_valid() 会返回
    GeometryCollection（MultiPolygon + LineString）或嵌套 MultiPolygon；
    下游 dissolve/清理若直接把 .geoms 当作 Polygon 会报错。
    """
    if geom is None or geom.is_empty:
        return []
    t = geom.geom_type
    if t == "Polygon":
        return [geom]
    if t == "MultiPolygon":
        return list(geom.geoms)
    ps: List[Polygon] = []
    for sub in getattr(geom, "geoms", []):
        if sub.geom_type == "Polygon":
            ps.append(sub)
        elif sub.geom_type == "MultiPolygon":
            ps.extend(list(sub.geoms))
        elif hasattr(sub, "geoms"):
            ps.extend(_polygon_parts(sub))
    return [p for p in ps if p is not None and not p.is_empty]


def _polygonal(geom):
    """只保留几何中的多边形部件；已是 Polygon/MultiPolygon 时原样返回。"""
    if geom is None or geom.is_empty:
        return Polygon()
    if geom.geom_type in ("Polygon", "MultiPolygon"):
        return geom
    ps = _polygon_parts(geom)
    if not ps:
        return Polygon()
    return ps[0] if len(ps) == 1 else MultiPolygon(ps)


def fast_union(geoms):
    """面几何快速并集：优先 shapely.coverage_union_all，失败再退回 unary_union。

    全台村里图有 ~8000 个相邻多边形，general unary_union 需要几十秒到一两分钟，
    而行政村里/乡镇/县市图斑天然是互不重叠的 coverage，GEOS 专用路径不到 1 秒。
    """
    vals = [g for g in geoms if g is not None and not g.is_empty]
    if not vals:
        return GeometryCollection()
    if len(vals) == 1:
        return _polygonal(vals[0])
    parts: List[Polygon] = []
    for g in vals:
        parts.extend(_polygon_parts(g))
    if not parts:
        return GeometryCollection()
    try:
        return _polygonal(shapely.coverage_union_all(parts))
    except Exception:
        pass
    return _polygonal(unary_union(parts))


def _dissolve_fast(gdf: gpd.GeoDataFrame, by: List[str]) -> gpd.GeoDataFrame:
    """按列分组 dissolve，几何并集走 fast_union，其余列取 first。"""
    geom_col = gdf.geometry.name
    rows = []
    for key, sub in gdf.groupby(by, sort=True, as_index=False):
        row = {}
        if not isinstance(key, tuple):
            key = (key,)
        for col, val in zip(by, key):
            row[col] = val
        first = sub.iloc[0]
        for col in gdf.columns:
            if col in by or col == geom_col:
                continue
            row[col] = first[col]
        row[geom_col] = _polygonal(fast_union(list(sub.geometry)))
        rows.append(row)
    if not rows:
        return gdf.iloc[0:0].copy()
    return gpd.GeoDataFrame(rows, geometry=geom_col, crs=gdf.crs)


def strip_far_parts_by_part(gdf: gpd.GeoDataFrame, max_km: float = 100.0,
                            exclude_counties=("金門縣", "連江縣")) -> gpd.GeoDataFrame:
    """全台主图逐部件剔除距本岛 >100km 的远岛（东沙/南沙/钓鱼台等）。

    逐部件而非整列：只剔远离本岛的部件，近岸部件保留（防止宜兰大溪里
    沿岸陆地陪葬）。金门/连江作为附图县市不参与此步。
    """
    ex_keys = {county_key(c) for c in exclude_counties}
    cover = ~gdf["_county_key"].isin(ex_keys)
    sub = gdf[cover]
    if not len(sub):
        return gdf
    parts = []
    for geom in sub.geometry:
        parts.extend(_polygon_parts(geom))
    if len(parts) <= 1:
        return gdf
    merged = fast_union(parts)
    comps = _polygon_parts(merged)
    main = max(comps, key=lambda z: z.area)
    keep_idx, new_geoms = [], []
    n_far = 0
    for i, geom in sub.geometry.items():
        ps = _polygon_parts(geom)
        near = [p for p in ps if main.distance(p) <= max_km * 1000.0]
        n_far += len(ps) - len(near)
        if not near:
            continue
        keep_idx.append(i)
        new_geoms.append(near[0] if len(near) == 1 else MultiPolygon(near))
    if n_far:
        print(f"  全台主图远岛碎块清理（逐部件）：剔除 {n_far} 块（距本岛 > {max_km:.0f} km）")
    kept = sub.loc[keep_idx].copy()
    kept["geometry"] = new_geoms
    rest = gdf[~cover]
    out = gpd.GeoDataFrame(
        pd.concat([kept, rest], ignore_index=True),
        geometry="geometry", crs=gdf.crs)
    return out


def strip_far_parts_for_counties(
        gdf: gpd.GeoDataFrame,
        county_max_km: Optional[dict] = None) -> gpd.GeoDataFrame:
    """指定县市剔除距该县市主岛过远的离岛部件。

    默认：基隆市 / 宜蘭縣 / 高雄市 剔除距各自最大主岛部件 >30km 的离岛
    （如基隆彭佳嶼/棉花嶼/花瓶嶼、宜蘭釣魚台列嶼、高雄東沙/南沙），
    近岸岛屿（基隆嶼約3km、旗津等）保留。该规则对单县市出图与全台出图都生效。
    """
    if county_max_km is None:
        county_max_km = {"基隆市": 30.0, "宜蘭縣": 30.0, "高雄市": 30.0}
    if gdf is None or len(gdf) == 0:
        return gdf
    out = gdf.reset_index(drop=True).copy()
    new_geoms = list(out.geometry)
    changed = False
    for ck, max_km in county_max_km.items():
        idxs = out.index[out["_county_key"] == ck].tolist()
        if not idxs:
            continue
        parts = []
        for i in idxs:
            parts.extend(_polygon_parts(out.geometry.iloc[i]))
        if len(parts) <= 1:
            continue
        merged = fast_union(parts)
        comps = _polygon_parts(merged)
        main = max(comps, key=lambda p: p.area)
        n_removed = 0
        for i in idxs:
            ps = _polygon_parts(out.geometry.iloc[i])
            keep = [p for p in ps if main.distance(p) <= max_km * 1000.0]
            if len(keep) != len(ps):
                n_removed += len(ps) - len(keep)
                if not keep:
                    new_geoms[i] = None
                elif len(keep) == 1:
                    new_geoms[i] = keep[0]
                else:
                    new_geoms[i] = MultiPolygon(keep)
                changed = True
        if n_removed:
            print(f"  {ck} 远岛部件清理：剔除 {n_removed} 块（距县市主岛 > {max_km:.0f} km）")
    if changed:
        out["geometry"] = new_geoms
        out = out[out.geometry.notna() & ~out.geometry.is_empty].reset_index(drop=True)
    return out


def drop_degenerate_holes(geom, min_area: float = 1.0):
    """仅剔除面积 < min_area 的退化内环，保留全部多边形（含小岛/礁石）。

    对应 2008 atlarge 铁律：union.boundary 当外轮廓前必须清理亚米级细缝内环；
    但清理微孔时不能顺手丢掉 <1ha 小图斑，否则离岸礁石会变白斑。
    """
    if geom is None or geom.is_empty:
        return geom
    polys = _polygon_parts(geom)
    if not polys:
        return geom
    kept = []
    for poly in polys:
        holes = [r for r in poly.interiors if Polygon(r).area >= min_area]
        kept.append(Polygon(poly.exterior, holes))
    if not kept:
        return geom
    return kept[0] if len(kept) == 1 else MultiPolygon(kept)


def _clean_holes(geom, min_area: float):
    return drop_degenerate_holes(geom, min_area)


def _despike_ring(coords, tol=5.0, area_thr=5000.0, min_path=100.0):
    """折叠单一线环中的「回针／零宽裂缝」退化子路径（去而复返、面积近乎 0）。"""
    P = np.asarray(coords, dtype=float)
    n = len(P)
    if n < 5:
        return P
    # 用 KD-tree 找距离 <= tol 的近邻，替代原 O(n^2) 全点距离矩阵；
    # 全台乡镇/县市 dissolve 后的长环有数万顶点，O(n^2) 会卡住整张图。
    pairs = cKDTree(P).query_pairs(r=tol, output_type="ndarray")
    if not len(pairs):
        return P
    lo = np.minimum(pairs[:, 0], pairs[:, 1]).astype(np.int64)
    hi = np.maximum(pairs[:, 0], pairs[:, 1]).astype(np.int64)
    keep = (hi > lo + 1) & ~((lo == 0) & (hi == n - 1))
    lo, hi = lo[keep], hi[keep]
    if not len(lo):
        return P
    d = np.hypot(P[hi, 0] - P[lo, 0], P[hi, 1] - P[lo, 1])
    order = np.lexsort((d, lo))
    lo, hi = lo[order], hi[order]
    first = np.ones(len(lo), dtype=bool)
    first[1:] = lo[1:] != lo[:-1]
    dead = np.zeros(n, dtype=bool)
    for i, j in zip(lo[first].tolist(), hi[first].tolist()):
        if dead[i]:
            continue
        seg = P[i:j + 1]
        path_len = float(np.hypot(np.diff(seg[:, 0]), np.diff(seg[:, 1])).sum())
        if path_len > min_path:
            _x, _y = seg[:, 0], seg[:, 1]
            # 闭环鞋带公式：子路径需补首尾闭合项，否则 3826 坐标远离原点时面积
            # 被算成百万级，area_thr 永远不成立，回针/零宽裂缝清不掉。
            area = 0.5 * abs(float(
                np.dot(_x[:-1], _y[1:]) - np.dot(_x[1:], _y[:-1])
                + _x[-1] * _y[0] - _x[0] * _y[-1]))
            if area < area_thr:
                dead[i + 1:j] = True
    return P[~dead]


def remove_ring_slits(gdf: gpd.GeoDataFrame, tol=5.0, area_thr=5000.0,
                      min_path=100.0) -> gpd.GeoDataFrame:
    """移除 dissolve 后区/县市层多边形外环与内环的退化回针（避免凭空死线）。"""
    n_fixed = 0

    def _fix(geom):
        nonlocal n_fixed
        if geom is None or geom.is_empty:
            return geom
        out = []
        for poly in _polygon_parts(geom):
            ext = _despike_ring(poly.exterior.coords, tol, area_thr, min_path)
            if len(ext) != len(poly.exterior.coords):
                n_fixed += 1
            holes = []
            for r in poly.interiors:
                h = _despike_ring(r.coords, tol, area_thr, min_path)
                if len(h) != len(r.coords):
                    n_fixed += 1
                if len(h) >= 4:
                    holes.append(h)
            if len(ext) < 4:
                continue
            fixed = Polygon(ext, holes).buffer(0)
            # buffer(0) 可能把带微孔的环修复成 MultiPolygon，需递归摊平
            out.extend(_polygon_parts(fixed))
        if not out:
            return Polygon()
        return out[0] if len(out) == 1 else MultiPolygon(out)

    o = gdf.copy()
    o["geometry"] = o.geometry.apply(_fix)
    o = o[~o.geometry.isna() & ~o.geometry.is_empty].reset_index(drop=True)
    if n_fixed:
        print(f"  回针清理：修正 {n_fixed} 个线环")
    return o


def _repair_overlapping_parts(geom, min_area: float):
    """修复 dissolve 后非法 MultiPolygon 的重叠部件（如麥寮/東區/林口/萬里/梧棲）。

    coverage_union_all 在个别底图上会返回带重叠部件的非法 MultiPolygon，
    描边时会把重叠部件轮廓也画出来形成「多余界线」；这里做一次并集合并，
    再按原规则剔除 <min_area 的退化微孔。
    """
    if geom is None or geom.is_empty:
        return geom
    if not geom.is_valid:
        parts = _polygon_parts(geom)
        if parts:
            fixed = None
            try:
                fixed = unary_union(parts)
            except Exception:
                try:
                    fixed = unary_union([shapely.make_valid(p) for p in parts])
                except Exception:
                    fixed = None
            if fixed is not None and not fixed.is_empty:
                geom = _polygonal(fixed)
    return drop_degenerate_holes(geom, min_area)


def _clean_gdf(gdf: gpd.GeoDataFrame, min_area: float) -> gpd.GeoDataFrame:
    out = remove_ring_slits(gdf)
    out["geometry"] = out.geometry.apply(lambda g: _repair_overlapping_parts(g, min_area))
    return out[~out.geometry.isna() & ~out.geometry.is_empty].reset_index(drop=True)


# 2026NineInOne 规则：军事用地按 VILLCODE 改当一般村里（仍无票 → 留白）
MILITARY_VILLAGE_REATTACH = {
    "66000120S02": ("臺中市", "清水區", "清泉崗軍事基地"),
    "64000190S01": ("高雄市", "岡山區", "軍事用地"),
}
# 台中港区两笔未编定村里：补空间最近村里当代理村里名（不剔除、继承该村里颜色）
HARBOR_INHERIT_VILL = {
    "66000140S01": ("臺中市", "梧棲區", "草湳里"),
    "66000250S01": ("臺中市", "龍井區", "麗水里"),
}


def _prepare_special_villages(gdf: gpd.GeoDataFrame, spec: BaseMapSpec) -> gpd.GeoDataFrame:
    """参考 2026NineInOne：军事用地/港区代理 + 无村里名空白区规则。"""
    out = gdf.copy()
    cc, tc, vc = spec.col_county, spec.col_town, spec.col_village
    has_code = "VILLCODE" in out.columns
    if has_code:
        codes = out["VILLCODE"].fillna("").astype(str).str.strip()
    else:
        codes = pd.Series([""] * len(out), index=out.index)

    special_codes = set()
    if spec.reattach_military_harbor and has_code:
        # ① 军事用地：改当所属乡镇的一般村里
        for code_val, (ct, tw, vn) in MILITARY_VILLAGE_REATTACH.items():
            m = codes == code_val
            if not m.any():
                continue
            out.loc[m, cc] = ct
            out.loc[m, tc] = tw
            out.loc[m, vc] = vn
            special_codes.add(code_val)
            print(f"  军事用地併回：{ct}{tw}{vn}（{int(m.sum())} 块）")
        # ② 台中港区：补同乡镇最近有村里名图斑当代理村里名
        named_mask = ~out[vc].fillna("").astype(str).str.strip().str.lower().isin(
            ["", "nan", "none", "null"])
        for code_val, (ct, tw, fallback_vn) in HARBOR_INHERIT_VILL.items():
            m = codes == code_val
            if not m.any():
                continue
            geom = out.loc[m, "geometry"].iloc[0]
            cand = out[named_mask
                       & (out[cc].map(county_key) == county_key(ct))
                       & (out[tc].map(strip_town_suffix) == strip_town_suffix(tw))
                       & (~codes.isin(set(MILITARY_VILLAGE_REATTACH) | set(HARBOR_INHERIT_VILL)))]
            if len(cand):
                dist = cand.geometry.distance(geom)
                j = dist.idxmin()
                proxy_vn = str(cand.loc[j, vc]).strip()
                dist_m = float(dist.loc[j])
            else:
                proxy_vn, dist_m = fallback_vn, float("nan")
            out.loc[m, cc] = ct
            out.loc[m, tc] = tw
            out.loc[m, vc] = proxy_vn
            special_codes.add(code_val)
            print(f"  港区图斑代理：{ct}{tw}{proxy_vn}（{int(m.sum())} 块，最近 {dist_m:.0f}m）")

    # ③ 无村里名图斑：列入名单的县市整笔剔除（港区水域/机场/军港/海埔地），
    #    让空白直接与白色画布连成一片；名单外县市保留并填白。
    drop_counties = {county_key(x) for x in spec.drop_nameless_counties}
    if drop_counties:
        vv = out[vc].fillna("").astype(str).str.strip().str.lower()
        nameless = vv.isin(["", "nan", "none", "null"])
        in_drop_county = out[cc].map(county_key).isin(drop_counties)
        keep_special = codes.isin(special_codes) if has_code else False
        m_drop = nameless & in_drop_county & (~keep_special)
        if m_drop.any():
            area_km2 = float(out.loc[m_drop, "geometry"].area.sum()) / 1e6
            print(f"  无村里名图斑剔除：{int(m_drop.sum())} 块、{area_km2:.2f} km²（空白连成一片）")
            out = out[~m_drop].copy()
    return out.reset_index(drop=True)


def _read_geojson_fallback(path: str) -> gpd.GeoDataFrame:
    """中文路径下 pyogrio/GDAL 会读取失败（如 Base_JSON/有效/），
    退回 Python json + shapely 直接解析 FeatureCollection。"""
    import json as _json
    from shapely.geometry import shape as _shape
    with open(path, "r", encoding="utf-8") as f:
        data = _json.load(f)
    rows = []
    geoms = []
    for feat in data.get("features", []):
        props = dict(feat.get("properties") or {})
        rows.append(props)
        geoms.append(_shape(feat["geometry"]))
    return gpd.GeoDataFrame(rows, geometry=geoms, crs="EPSG:4326")


def read_basemap_file(spec: BaseMapSpec) -> gpd.GeoDataFrame:
    """读取底图：SHP/GeoJSON 通用；GeoJSON 且 GDAL 失败时回退纯 Python 解析。

    字段名映射统一由 load_base_layers 的 _ensure_base_columns 处理
    （twvillage2012.json 同时有 county 与 countyname=NULL，映射顺序敏感）。
    """
    path = str(spec.shp_path)
    if path.lower().endswith(".json") or path.lower().endswith(".geojson"):
        try:
            gdf = gpd.read_file(path)
        except Exception:
            gdf = _read_geojson_fallback(path)
        return gdf
    return gpd.read_file(path, encoding=spec.encoding)


def _ensure_base_columns(gdf: gpd.GeoDataFrame, spec: BaseMapSpec) -> gpd.GeoDataFrame:
    """底图字段自动识别： CountyName/TOWNNAME/VILLNAME 缺失时，尝试
    小写/别名（twvillage2012.json 用 county/town/village），并 rename 到
    spec.col_*，调用方无需手动配置 col_county/col_town/col_village。"""
    lower = {str(c).lower(): str(c) for c in gdf.columns}
    aliases = {
        "col_county": ("COUNTYNAME", "county", "countyname", "縣市"),
        "col_town": ("TOWNNAME", "town", "townname", "鄉鎮", "鄉鎮市區"),
        "col_village": ("VILLNAME", "village", "villname", "村里"),
    }
    rename = {}
    for role, cands in aliases.items():
        target = getattr(spec, role)
        if target in gdf.columns:
            continue
        found = None
        # ① 先在所有候选里做精确匹配（避免 countyname=NULL 抢在 county 之前）
        for cand in cands:
            if cand in gdf.columns:
                found = cand
                break
        # ② 再做大小写不敏感匹配
        if found is None:
            for cand in cands:
                if cand.lower() in lower:
                    found = lower[cand.lower()]
                    break
        if found and found not in rename.values():
            rename[found] = target
    if rename:
        gdf = gdf.rename(columns=rename)
        print(f"  底图字段自动识别：{rename}")
    return gdf


def _apply_village_alias(gdf: gpd.GeoDataFrame, spec: BaseMapSpec) -> gpd.GeoDataFrame:
    """底图侧村里改名/改挂：键「县市|乡镇|村里」→ [新乡镇, 新村里]。

    2012 JSON 底图的历史规则：梧棲區(海)|台中港 → 梧棲區|草湳里（视同草湳里）。
    """
    if not spec.village_alias:
        return gdf
    cc, tc, vc = spec.col_county, spec.col_town, spec.col_village
    n_total = 0
    for key, target in spec.village_alias.items():
        parts = [norm_text(p) for p in str(key).split("|")]
        if len(parts) != 3:
            continue
        k_county, k_town, k_vill = parts
        new_town = norm_text(target[0]) if target[0] else None
        new_vill = norm_text(target[1]) if len(target) > 1 and target[1] else None
        m = (gdf[cc].map(norm_text) == k_county) \
            & (gdf[tc].map(norm_text) == k_town) \
            & (gdf[vc].map(norm_text) == k_vill)
        if not m.any():
            continue
        if new_town is not None:
            gdf.loc[m, tc] = new_town
        if new_vill is not None:
            gdf.loc[m, vc] = new_vill
        n_total += int(m.sum())
        print(f"  村里改挂：{key} → {new_town or k_town}|{new_vill or k_vill}（{int(m.sum())} 块）")
    return gdf if n_total else gdf


def load_base_layers(spec: BaseMapSpec, level: str) -> BaseLayers:
    gdf = read_basemap_file(spec)
    if gdf.crs is None:
        gdf = gdf.set_crs(spec.source_crs)
    gdf = gdf.to_crs(spec.target_crs)

    gdf = _ensure_base_columns(gdf, spec)

    for col in (spec.col_county, spec.col_town, spec.col_village):
        if col not in gdf.columns:
            raise ValueError(f"底图缺少必要字段：{col}")

    if spec.make_valid:
        gdf["geometry"] = gdf.geometry.apply(shapely.make_valid)
    # 投影后个别旧底图要素自相交/退化，make_valid 可能返回
    # GeometryCollection（Polygon + LineString）；统一只保留多边形部件，
    # 避免后续 dissolve / 清理阶段把 MultiPolygon 当 Polygon 处理而报错。
    gdf["geometry"] = gdf.geometry.apply(_polygonal)
    gdf = gdf[~gdf.geometry.isna() & ~gdf.geometry.is_empty].copy()

    gdf = _apply_village_alias(gdf, spec)

    if spec.county:
        wanted = spec.county if isinstance(spec.county, (list, tuple)) else [spec.county]
        wanted_keys = {county_key(x) for x in wanted}
        gdf = gdf[gdf[spec.col_county].map(county_key).isin(wanted_keys)].copy()

    # 打印区域过滤：只保留勾选的乡镇（「县市|乡镇」，两侧都做县市归一/乡镇去后缀）
    if spec.town_filter:
        wanted_towns = set()
        for entry in spec.town_filter:
            bits = [norm_text(p) for p in str(entry).split("|")]
            if len(bits) == 2:
                wanted_towns.add((county_key(bits[0]), strip_town_suffix(bits[1])))
            elif len(bits) == 1 and bits[0]:
                wanted_towns.add(("*", strip_town_suffix(bits[0])))
        if wanted_towns:
            def _in_town_filter(row) -> bool:
                ck = county_key(row.get(spec.col_county))
                tk = strip_town_suffix(row.get(spec.col_town))
                return ("*", tk) in wanted_towns or (ck, tk) in wanted_towns
            gdf = gdf[gdf.apply(_in_town_filter, axis=1)].copy()
            if not gdf.empty:
                kept_towns = sorted({(ck, tk) for ck, tk in
                                     zip(gdf[spec.col_county].map(county_key),
                                         gdf[spec.col_town].map(strip_town_suffix))})
                print(f"  打印区域过滤：保留 {len(kept_towns)} 个乡镇、{len(gdf)} 个村里图斑")
    if gdf.empty:
        raise ValueError(f"底图过滤后没有要素（county={spec.county!r}, "
                         f"town_filter={spec.town_filter!r}）")
    gdf = gdf.reset_index(drop=True)

    gdf = _prepare_special_villages(gdf, spec)
    if gdf.empty:
        raise ValueError("底图空白图斑清理后没有要素")

    gdf["_county_key"] = gdf[spec.col_county].map(county_key)
    gdf["_town_key"] = gdf[spec.col_town].map(strip_town_suffix)
    gdf["_vill_key"] = gdf[spec.col_village].map(strip_village_suffix)
    # 基隆市 / 宜蘭縣 / 高雄市：剔除距各自主岛 >30km 的远岛部件（单县市/全台口径一致）
    gdf = strip_far_parts_for_counties(gdf)
    if gdf.empty:
        raise ValueError("底图远岛清理后没有要素")
    # 注意：官方 SHP 有 3 笔真实行政飞地（桃源建山、金峰正兴/宾茂），改挂会弄错；
    # 军事用地/港区已按 2026 规则用 VILLCODE 精确处理，这里不再做通用自动飞地改挂。
    whole = is_whole_taiwan(spec)
    inset_boxes = []
    if whole and spec.whole_taiwan_layout:
        gdf = strip_far_parts_by_part(gdf, max_km=100.0,
                                      exclude_counties=("金門縣", "連江縣"))
        from .insets import layout_insets
        gdf, inset_boxes = layout_insets(gdf)
        gdf = gdf.reset_index(drop=True)
        gdf["_county_key"] = gdf[spec.col_county].map(county_key)
        gdf["_town_key"] = gdf[spec.col_town].map(strip_town_suffix)
        gdf["_vill_key"] = gdf[spec.col_village].map(strip_village_suffix)

    min_area = max(0.0, float(spec.drop_hole_area_m2))
    town_gdf = _dissolve_fast(gdf, ["_county_key", "_town_key"])
    town_gdf = _clean_gdf(town_gdf, min_area)
    county_gdf = _dissolve_fast(gdf, ["_county_key"])
    county_gdf = _clean_gdf(county_gdf, min_area)

    # 合并所选县市外轮廓：把多个县市并成一个几何，外轮廓线只画合并后的边界，
    # 所选县市彼此之间的县市界不再绘制（填充仍按原县市单元，不影响得票匹配）。
    merged_county_geom = None
    if spec.merge_counties and len(county_gdf) >= 2:
        county_geoms = [g for g in county_gdf.geometry if g is not None and not g.is_empty]
        if len(county_geoms) >= 2:
            try:
                merged = fast_union(county_geoms)
                merged = _repair_overlapping_parts(merged, min_area)
                if merged is not None and not merged.is_empty:
                    merged_county_geom = merged
            except Exception:
                merged_county_geom = None

    if level == "village":
        units = gdf.copy()
    elif level == "township":
        units = town_gdf.copy()
    elif level == "county":
        units = county_gdf.copy()
    else:
        raise ValueError(f"未知 level：{level}")

    return BaseLayers(
        level=level,
        village_gdf=gdf,
        town_gdf=town_gdf,
        county_gdf=county_gdf,
        units_gdf=units.reset_index(drop=True),
        inset_boxes=inset_boxes,
        whole_taiwan=whole,
        merged_county_geom=merged_county_geom,
    )


def unit_key(row, level: str) -> Tuple:
    """从底图层的一行取匹配键，与 data.load_votes 的键格式一致。"""
    if level == "village":
        return (str(row["_county_key"]), str(row["_town_key"]), str(row["_vill_key"]))
    if level == "township":
        return (str(row["_county_key"]), str(row["_town_key"]))
    return (str(row["_county_key"]),)
