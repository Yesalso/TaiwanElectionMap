# -*- coding: utf-8 -*-
"""全台地图版面：金门／连江附圖 + 乌坵小框。

移植自 LegislationYuan/2012-2024/script/Draw_Taiwan_AtLarge_2012.py 与
2008Legislator-at-Large/scripts/atlarge/Draw_Taiwan_AtLarge_2008.py 的 layout_insets：
  - 金門縣／連江縣从主图抽出，放大 1.6× 起逐级递减至 0.8×，
    取能放进左上角空白海域且不压到本岛/澎湖（250m 净空）的最大倍率；
  - 連江框在上，金門框嵌在其右下角（右边、底边共边，L 形嵌合）；
  - 烏坵鄉距金門本島约 120km，不按真实位置摆放，另放金門框右下角 2px 小方框；
  - 金門附圖剔除距金門主島群 >26km 的遠島部件（東碇島等），避免撑爆附圖框。
"""
from __future__ import annotations

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely import affinity
from shapely.geometry import Polygon

from .basemap import fast_union
from .names import county_key, strip_town_suffix

EXCLUDE_INSET = ["金門縣", "連江縣"]
INSET_ORDER = ("連江縣", "金門縣")
ISLAND_SCALE = 1.6
INSET_MIN_SCALE = 0.8
INSET_BOX_PAD = 0.02
INSET_MARGIN_FRAC = 0.02
INSET_CLEARANCE_M = 250.0
INSET_BOX_LINE_PX = 6
EXTRA_ISLET_COUNTY = "金門縣"
EXTRA_ISLET_TOWN_KEY = strip_town_suffix("烏坵鄉")
EXTRA_ISLET_BOX_PX = 2
EXTRA_ISLET_MARGIN = 0.06
KM_ISLET_FAR_M = 26000.0
KM_BOX_GAP_FRAC = 0.05


def _scale_translate(geoms, scale, origin, dx, dy):
    out = []
    for g in geoms:
        if g is None or g.is_empty:
            out.append(g)
            continue
        if scale != 1.0:
            g = affinity.scale(g, xfact=scale, yfact=scale, origin=origin)
        g = affinity.translate(g, xoff=dx, yoff=dy)
        out.append(g)
    return out


def _place_insets(isl, islets, scale, left_x, top_y):
    items = {cn: isl[isl["_county_key"] == county_key(cn)] for cn in INSET_ORDER}
    matsu = items.get("連江縣")
    kinmen = items.get("金門縣")
    if matsu is None or not len(matsu):
        return [], [], []
    parts, boxes, rects = [], [], []

    # 連江框（在上）
    x0, y0, x1, y1 = matsu.total_bounds
    cw, ch = (x1 - x0) * scale, (y1 - y0) * scale
    xp, yp = INSET_BOX_PAD * cw, INSET_BOX_PAD * ch
    fx0, fy1 = left_x, top_y
    fx1, fy0 = left_x + cw + 2 * xp, top_y - ch - 2 * yp
    g = matsu.copy()
    g["geometry"] = _scale_translate(
        matsu.geometry, scale, (x0, y0), (fx0 + xp) - x0, (fy0 + yp) - y0)
    parts.append(g)
    boxes.append(("連江縣", (fx0, fy0, fx1, fy1), INSET_BOX_LINE_PX))
    rects.append(Polygon([(fx0, fy0), (fx1, fy0), (fx1, fy1), (fx0, fy1)]))

    # 金門框：嵌在連江框右下角（右缘底缘共边）
    if kinmen is not None and len(kinmen):
        x0, y0, x1, y1 = kinmen.total_bounds
        cw, ch = (x1 - x0) * scale, (y1 - y0) * scale
        g_gap = KM_BOX_GAP_FRAC * ch
        if islets is not None and len(islets):
            wx0, wy0, wx1, wy1 = islets.total_bounds
            uw_rect = (wx1 - wx0) * scale + 2 * g_gap
            uh_rect = (wy1 - wy0) * scale + 2 * g_gap
        else:
            uw_rect = uh_rect = 0.0
        jw = cw + uw_rect + 3 * g_gap
        jh = max(ch, uh_rect) + 2 * g_gap
        jx1, jy0 = fx1, fy0
        jx0, jy1 = jx1 - jw, jy0 + jh
        g = kinmen.copy()
        g["geometry"] = _scale_translate(
            kinmen.geometry, scale, (x0, y0), (jx0 + g_gap) - x0, (jy0 + g_gap) - y0)
        parts.append(g)
        boxes.append(("金門縣", (jx0, jy0, jx1, jy1), INSET_BOX_LINE_PX))
        rects.append(Polygon([(jx0, jy0), (jx1, jy0), (jx1, jy1), (jx0, jy1)]))
    return parts, boxes, rects


def layout_insets(gdf: gpd.GeoDataFrame):
    """全台模式：抽出金门/连江做左上角附图，返回 (新 gdf, boxes)。

    boxes: [(名称, (x0,y0,x1,y1), 线宽px), ...]
    """
    keys = gdf["_county_key"]
    is_inset = keys.isin([county_key(c) for c in EXCLUDE_INSET])
    main = gdf[~is_inset].copy()
    isl = gdf[is_inset].copy()
    if not len(isl) or not len(main):
        return gdf, []

    # 分出烏坵鄉
    is_islet = ((isl["_county_key"] == county_key(EXTRA_ISLET_COUNTY))
                & (isl["_town_key"].map(strip_town_suffix) == EXTRA_ISLET_TOWN_KEY))
    islets = isl[is_islet].copy()
    isl = isl[~is_islet].copy()

    # 金門附圖剔除遠島部件（東碇島等，逐部件，不整列剔除）
    km_mask = isl["_county_key"] == county_key("金門縣")
    if int(km_mask.sum()):
        km = isl[km_mask].explode(index_parts=False).reset_index(drop=True)
        c = km.geometry.centroid
        med = (float(c.x.median()), float(c.y.median()))
        dist = np.hypot(c.x.to_numpy() - med[0], c.y.to_numpy() - med[1])
        far = dist > KM_ISLET_FAR_M
        if far.any():
            print(f"  金門附圖剔除遠島部件 {int(far.sum())} 塊"
                  f"（距主島群 > {KM_ISLET_FAR_M / 1000:.0f} km）")
            isl = pd.concat([isl[~km_mask], km[~far]], ignore_index=True)
            isl = gpd.GeoDataFrame(isl, geometry="geometry", crs=gdf.crs)

    m_minx, m_miny, m_maxx, m_maxy = main.total_bounds
    m_w, m_h = m_maxx - m_minx, m_maxy - m_miny
    tgt_left = m_minx + INSET_MARGIN_FRAC * m_w
    tgt_top = m_maxy - INSET_MARGIN_FRAC * m_h
    keep_out = fast_union(main.geometry.tolist()).buffer(INSET_CLEARANCE_M)

    scale = ISLAND_SCALE
    parts = boxes = rect_list = None
    s = ISLAND_SCALE
    while s >= INSET_MIN_SCALE - 1e-9:
        _parts, _boxes, _rects = _place_insets(isl, islets, s, tgt_left, tgt_top)
        hit = [b[0] for b, r in zip(_boxes, _rects) if r.intersects(keep_out)]
        if _parts and not hit:
            scale, parts, boxes, rect_list = s, _parts, _boxes, _rects
            break
        if _parts:
            print(f"    附图倍率 {s:.2f}× 会压到其他县市（{'、'.join(hit)}），往下试…")
        s = round(s - 0.05, 4)
    if parts is None:
        scale = max(INSET_MIN_SCALE, 0.1)
        parts, boxes, rect_list = _place_insets(isl, islets, scale, tgt_left, tgt_top)

    # 烏坵：嵌在金門框右下角的小方框（不按真实距离）
    jm_box = next((b[1] for b in boxes if b[0] == "金門縣"), None)
    if len(islets) and jm_box is not None:
        jx0, jy0, jx1, jy1 = jm_box
        kminx, kminy, kmaxx, kmaxy = isl[
            isl["_county_key"] == county_key("金門縣")].total_bounds
        g_gap = KM_BOX_GAP_FRAC * (kmaxy - kminy) * scale
        wx0, wy0, wx1, wy1 = islets.total_bounds
        iw, ih = (wx1 - wx0) * scale, (wy1 - wy0) * scale
        ux1, uy0 = jx1 - g_gap, jy0 + g_gap
        ux0, uy1 = ux1 - iw - 2 * g_gap, uy0 + ih + 2 * g_gap
        moved = _scale_translate(
            islets.geometry, scale, (wx0, wy0),
            (ux0 + ux1) / 2.0 - (wx0 + wx1) / 2.0,
            (uy0 + uy1) / 2.0 - (wy0 + wy1) / 2.0)
        part = islets.copy()
        part["geometry"] = moved
        parts.append(part)
        boxes.append(("烏坵鄉", (ux0, uy0, ux1, uy1), EXTRA_ISLET_BOX_PX))
    elif len(islets):
        x0, y0, x1, y1 = islets.total_bounds
        iw, ih = (x1 - x0) * scale, (y1 - y0) * scale
        xp, yp = INSET_BOX_PAD * iw, INSET_BOX_PAD * ih
        part = islets.copy()
        part["geometry"] = _scale_translate(
            islets.geometry, scale, (x0, y0),
            (tgt_left + xp) - x0, (tgt_top - yp - ih) - y0)
        parts.append(part)
        boxes.append(("烏坵鄉",
                      (tgt_left, tgt_top - ih - 2 * yp,
                       tgt_left + iw + 2 * xp, tgt_top),
                      EXTRA_ISLET_BOX_PX))

    out = gpd.GeoDataFrame(
        pd.concat([main] + parts, ignore_index=True),
        geometry="geometry", crs=gdf.crs)
    print(f"  全台附图：倍率 {scale:.2f}×、連江框在上、金門框嵌連江框右下角、"
          f"烏坵嵌金門框右下角（{len(boxes)} 个框）")
    return out, boxes
