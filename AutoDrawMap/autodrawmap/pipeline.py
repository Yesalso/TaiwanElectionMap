# -*- coding: utf-8 -*-
"""AutoDrawMap 主管线：spec → 数据 → 底图 → 匹配填色 → 栅格绘图 → 图例 → 自检/报告。"""
from __future__ import annotations

import math
import os
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

import geopandas as gpd
import numpy as np
import pandas as pd
from PIL import Image

from .basemap import BaseLayers, load_base_layers, unit_key
from .color import Stops, color_for_rate, hex_to_rgb255, load_color_stops, parse_stops
from .data import LoadedVotes, auto_group_for_name, load_votes
from .names import fuzzy_lookup
from .raster import LineLayer, PartitionOverlay, render_raster
from .spec import CandidateSpec, MapSpec


@dataclass
class MapResult:
    output_path: str
    width: int
    height: int
    map_width: int
    map_height: int
    stats: Dict[str, int] = field(default_factory=dict)
    checks: Dict[str, int] = field(default_factory=dict)  # 自检统计
    candidate_names: List[str] = field(default_factory=list)
    unmatched: List[Dict[str, str]] = field(default_factory=list)
    report_path: Optional[str] = None


TIE_MIN_CONTRAST = 60
TIE_GRAY_ON_LIGHT = "#5A5A5A"   # 2026NineInOne：亮底→深灰斜纹
TIE_GRAY_ON_DARK = "#C8C8C8"    # 暗底→浅灰斜纹


def _rgb_dist(hx_a: str, hx_b: str) -> float:
    a = hex_to_rgb255(hx_a)
    b = hex_to_rgb255(hx_b)
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def _contrast_gray(base_hex: str) -> str:
    r, g, b = hex_to_rgb255(base_hex)
    return TIE_GRAY_ON_LIGHT if (0.299 * r + 0.587 * g + 0.114 * b) >= 128 \
        else TIE_GRAY_ON_DARK


def _resolve_stops(spec: MapSpec, candidate_specs: Sequence[CandidateSpec]) -> List[Stops]:
    palette = load_color_stops(spec.data.palette_file) if spec.data.palette_file else None
    out: List[Stops] = []
    for cand in candidate_specs:
        if cand.stops:
            out.append(parse_stops(cand.stops))
            continue
        group = cand.group
        if group is None:
            group = auto_group_for_name(cand.name)
        if palette is None:
            raise ValueError(f"候选人 {cand.name} 需要色阶，但未配置 data.palette_file")
        if group < 0 or group >= len(palette):
            raise ValueError(
                f"候选人 {cand.name} 的 group={group} 越界（共 {len(palette)} 组）")
        out.append(palette[group])
    return out


def _match_and_color(
    units: gpd.GeoDataFrame,
    loaded: LoadedVotes,
    spec: MapSpec,
    stops_list: Sequence[Stops],
) -> Tuple[gpd.GeoDataFrame, Dict[str, int], List[Dict[str, str]], List[float]]:
    gdf = units.copy()
    n = len(loaded.candidates)
    match_types: List[str] = []
    matched_names: List[Optional[str]] = []
    fill_hexes: List[str] = []
    win_cands: List[str] = []
    tie_hexes: List[Optional[str]] = []

    rendered = spec.render
    for _, row in gdf.iterrows():
        key = unit_key(row, loaded.level)
        matched, vals, mt = fuzzy_lookup(
            key, loaded.values, loaded.by_parent,
            min_similarity=spec.data.min_similarity,
            allow_fuzzy=spec.data.fuzzy_match,
        )
        match_types.append(mt)
        matched_names.append(matched)
        if vals is None:
            # 无资料：有名图斑白色；无名图斑（荒岛等）灰色
            vill_name = str(row.get(spec.basemap.col_village, "") or "").strip()
            if loaded.level == "village" and vill_name in ("", "nan", "None"):
                fill_hexes.append(rendered.unnamed_color)
            else:
                fill_hexes.append(rendered.no_data_color)
            win_cands.append("")
            tie_hexes.append(None)
            continue
        arr = np.array([v if np.isfinite(v) else -1.0 for v in vals], dtype=float)
        idx = int(np.argmax(arr))
        rate = float(vals[idx])
        hx = color_for_rate(rate, stops_list[idx]) or rendered.unknown_fill
        fill_hexes.append(hx)
        win_cands.append(loaded.candidates[idx])
        # 平票判定（2008 atlarge 规则）：前两名同至小数 3 位或差 ≤1e-9
        tie_hex = None
        if len(vals) >= 2:
            order = sorted(range(len(vals)),
                           key=lambda k: vals[k] if np.isfinite(vals[k]) else -1.0,
                           reverse=True)
            a, b = order[0], order[1]
            if np.isfinite(vals[a]) and np.isfinite(vals[b]):
                tied = (round(float(vals[a]), 3) == round(float(vals[b]), 3)
                        or abs(float(vals[a]) - float(vals[b])) <= 1e-9)
                if tied:
                    # 2026NineInOne：次高者颜色与底色对比不足/同色时改灰阶斜纹，
                    # 不再直接不叠（否则平票图斑看起来像普通单色）
                    hx2 = (color_for_rate(float(vals[b]), stops_list[b])
                           if b != a else None)
                    if hx2 and _rgb_dist(hx2, str(hx)) >= TIE_MIN_CONTRAST:
                        tie_hex = hx2
                    else:
                        tie_hex = _contrast_gray(str(hx))
        tie_hexes.append(tie_hex)

    gdf["_match_type"] = match_types
    gdf["_matched_name"] = matched_names
    gdf["_fill_hex"] = fill_hexes
    gdf["_win_candidate"] = win_cands
    gdf["_tie_hex"] = tie_hexes

    mt = pd.Series(match_types)
    stats = {
        "units": int(len(gdf)),
        "matched": int((mt != "none").sum()),
        "exact": int((mt == "exact").sum()),
        "wildcard": int(mt.str.startswith("wildcard").sum()),
        "elimination": int(mt.str.startswith("elimination").sum()),
        "fuzzy": int(mt.str.startswith("fuzzy").sum()),
        "none": int((mt == "none").sum()),
        "ties": int(sum(1 for x in tie_hexes if x)),
    }
    unmatched: List[Dict[str, str]] = []
    for _, r in gdf[gdf["_match_type"] == "none"].iterrows():
        if loaded.level == "village":
            unmatched.append({
                "county": str(r.get("_county_key", "")),
                "town": str(r.get("_town_key", "")),
                "village": str(r.get("_vill_key", "")),
                "raw_village": str(r.get(spec.basemap.col_village, "")),
            })
        elif loaded.level == "township":
            unmatched.append({
                "county": str(r.get("_county_key", "")),
                "town": str(r.get("_town_key", "")),
                "village": "",
                "raw_village": "",
            })
        else:
            unmatched.append({
                "county": str(r.get("_county_key", "")),
                "town": "",
                "village": "",
                "raw_village": "",
            })
    return gdf, stats, unmatched


def _build_line_layers(
    layers: BaseLayers,
    gdf_units: gpd.GeoDataFrame,
    spec: MapSpec,
):
    ls = spec.render.lines
    out: List[LineLayer] = []
    if spec.data.level == "village" and ls.village_width > 0:
        out.append(LineLayer("village", list(layers.village_gdf.geometry),
                             ls.village_width, ls.color, style="village"))
    if spec.data.level in ("village", "township") and ls.township_width > 0:
        out.append(LineLayer("township", list(layers.town_gdf.geometry),
                             ls.township_width, ls.color, style="agg"))
    outer_geoms = list(layers.county_gdf.geometry)
    if getattr(layers, "merged_county_geom", None) is not None:
        outer_geoms = [layers.merged_county_geom]
    if ls.outer_width > 0:
        out.append(LineLayer("outer", outer_geoms,
                             ls.outer_width, ls.color, style="agg"))
    # 全台附图框（连江/金门 6px、乌坵 2px），按线宽分组用 Agg 画
    if getattr(layers, "inset_boxes", None):
        from shapely.geometry import LineString
        grouped = {}
        for _name, (bx0, by0, bx1, by1), lw in layers.inset_boxes:
            if lw <= 0:
                continue
            ring = LineString([(bx0, by0), (bx1, by0), (bx1, by1),
                               (bx0, by1), (bx0, by0)])
            grouped.setdefault(lw, []).append(ring)
        for lw in sorted(grouped):
            out.append(LineLayer("inset_box", grouped[lw], int(lw),
                                 ls.color, style="agg"))
    # 选区白线：不走普通线层，由 render_raster 用几何 difference 法生成
    partition = None
    if (spec.partition_column and ls.partition_width > 0
            and "_partition" in gdf_units.columns):
        parts = gdf_units[gdf_units["_partition"].astype(str).str.len() > 0]
        if len(parts):
            dis = parts.dissolve(by="_partition", as_index=False, aggfunc="first")
            partition = PartitionOverlay(
                geometries=list(dis.geometry),
                outer_geometries=outer_geoms,
                width_px=ls.partition_width,
                color=ls.partition_color,
            )
    return out, partition


def _write_report(path: str, spec: MapSpec, result: MapResult) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    L = [
        f"# {spec.name or 'AutoDrawMap'} 稽核报告",
        "",
        f"- 产生时间：{time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"- 底图：`{os.path.basename(spec.basemap.shp_path)}`",
        f"- 数据：`{', '.join(os.path.basename(p) for p in spec.data.paths)}`",
        f"- 输出：`{result.output_path}`（{result.width}×{result.height}px）",
        "",
        "## 匹配统计",
        "",
    ]
    for k, v in result.stats.items():
        L.append(f"- {k}: {v}")
    L += ["", "## 自检", ""]
    for k, v in result.checks.items():
        L.append(f"- {k}: {v}")
    L += ["", f"## 无资料/未匹配单元（{len(result.unmatched)}）", ""]
    if result.unmatched:
        L.append("| 县市 | 乡镇市区 | 村里 | 原始村里名 |")
        L.append("|---|---|---|---|")
        for u in result.unmatched:
            L.append(f"| {u['county']} | {u['town']} | {u['village']} | {u['raw_village']} |")
    else:
        L.append("（无）")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


def _save_png(img: Image.Image, path: str, retries: int = 3) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    last_err = None
    for i in range(max(1, retries)):
        try:
            img.save(path)
            return
        except OSError as e:      # 预览器占用时重试
            last_err = e
            time.sleep(0.5 * (i + 1))
    raise last_err


def draw_map(spec: MapSpec) -> MapResult:
    """按 spec 生成一张地图，返回统计、自检与输出信息。

    - 本项目统一输出纯地图：不拼图例、不拼标题。
    - data.paths 为空时不读取得票数据，仅用底图绘制白色空白地图。
    """
    print(f"[AutoDrawMap] {spec.name or 'map'}：{spec.basemap.shp_path}")
    is_blank = len(spec.data.paths) == 0
    layers = load_base_layers(spec.basemap, spec.data.level)
    units = layers.units_gdf

    if is_blank:
        loaded = LoadedVotes(candidates=[], rate_columns=[], level=spec.data.level)
        stops_list: List[Stops] = []
        gdf_units = units.copy()
        gdf_units["_match_type"] = "blank"
        gdf_units["_matched_name"] = None
        gdf_units["_fill_hex"] = spec.render.lines.background
        gdf_units["_win_candidate"] = ""
        gdf_units["_tie_hex"] = None
        stats = {"units": int(len(gdf_units)), "matched": 0, "exact": 0,
                 "wildcard": 0, "elimination": 0, "fuzzy": 0, "none": 0,
                 "ties": 0}
        unmatched: List[Dict[str, str]] = []
    else:
        loaded = load_votes(spec.data, partition_column=spec.partition_column)
        stops_list = _resolve_stops(spec, loaded.candidate_specs)
        if spec.partition_column:
            # 按单元 key 回填所属分区
            units["_partition"] = [
                loaded.partitions.get(unit_key(r, spec.data.level), "")
                for _, r in units.iterrows()
            ]
        gdf_units, stats, unmatched = _match_and_color(
            units, loaded, spec, stops_list)

    line_layers, partition_overlay = _build_line_layers(layers, gdf_units, spec)
    fill_colors = list(gdf_units["_fill_hex"])
    tie_hexes = None if is_blank else [
        hx if isinstance(hx, str) and hx else None
        for hx in gdf_units.get("_tie_hex", [])]
    rast = render_raster(
        gdf_units,
        fill_colors,
        line_layers,
        mpp=spec.render.meters_per_pixel,
        max_pixels=spec.render.max_pixels,
        padding_frac=spec.render.padding_frac,
        background_hex=spec.render.lines.background,
        run_checks=spec.render.self_check,
        partition=partition_overlay,
        tie_hexes=tie_hexes,
        min_hole_area=spec.basemap.drop_hole_area_m2,
        extra_rects=[rect for _n, rect, _lw in layers.inset_boxes]
        if getattr(layers, "inset_boxes", None) else None,
    )
    actual_mpp = rast.mpp
    print(f"  画布 {rast.width_px}×{rast.height_px}px，图斑 {len(gdf_units)}，"
          f"比例尺 {actual_mpp:.2f}m/px"
          + (f"（请求 {spec.render.meters_per_pixel}m/px，按 max_pixels 自动放大）"
             if actual_mpp > spec.render.meters_per_pixel * (1.0 + 1e-4) else ""))
    print(f"  模式：{'空白底图' if is_blank else '得票率地图'}；匹配：{stats}")

    # AutoDrawMap 规则：只输出纯地图，不拼图例/标题
    final_img = Image.fromarray(rast.array, mode="RGB")
    _save_png(final_img, spec.render.output_path, spec.render.save_png_retries)

    result = MapResult(
        output_path=spec.render.output_path,
        width=final_img.width,
        height=final_img.height,
        map_width=rast.width_px,
        map_height=rast.height_px,
        stats=stats,
        checks=rast.checks,
        candidate_names=list(loaded.candidates),
        unmatched=unmatched,
    )
    if spec.render.report_path:
        _write_report(spec.render.report_path, spec, result)
        result.report_path = spec.render.report_path
    print(f"  输出：{spec.render.output_path} ({final_img.width}×{final_img.height}px)")
    if rast.checks:
        print(f"  自检：{rast.checks}")
    return result
