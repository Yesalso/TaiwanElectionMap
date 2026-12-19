# -*- coding: utf-8 -*-
"""
大新竹系列黑白線稿底圖（統一底圖：SHP&JSON/coast115_osm/out/111/VILLAGE_MOI_111_coastOSM_wgs84.shp）
一次執行輸出 9 張圖（純黑白線稿，無填充、無地名）：

【不加年份＝預設】新竹市＝現行 3 區；大新竹＝新竹市＋新竹縣視為一體，內部不畫縣市界：
  ① DaHsinchu_VillageTown.png       大新竹村里圖（市＋縣 16 鄉鎮市區，一體）
                                       村里 1px＋鄉鎮 3px（無縣市界）
  ② DaHsinchu_Town.png              大新竹鄉鎮圖（同範圍；只有鄉鎮 3px，無村里線）
  ③ DaHsinchuCity_VillageTown.png   新竹市村里圖（現行 3 區：北區、東區、香山區）
                                       不含寶山鄉／竹東鎮；layer_dahsinchucity_town_3px.png 同範圍

【1950 版】省轄新竹市 7 區（東區、西區、南區、北區、香山區、竹東區、寶山區）：
  ④ DaHsinchu_VillageTown_1950.png  大新竹村里圖（1950 新竹市 7 區＋新竹縣其餘 11 鄉鎮；
                                       內部不畫新竹市/縣界線，全部同層 3px）
  ⑤ DaHsinchu_Town_1950.png         大新竹鄉鎮圖（同上，無村里線；7 區＋11 鄉鎮界 3px，
                                       內部不區分新竹市/縣）
  ⑥ HsinchuCity1950_VillageTown.png 1950 新竹市單獨村里圖（7 區，村里 1px＋區界 3px）
  ⑦ HsinchuCity1950_Town.png        1950 新竹市單獨鄉鎮圖（7 區，無村里線）
  ⑧ HsinchuCounty1950_VillageTown.png 1950 新竹縣村里圖（去掉新竹市 7 區，只留 11 鄉鎮）
  ⑨ HsinchuCounty1950_Town.png        1950 新竹縣鄉鎮圖（同上，無村里線）

1950 七區對應（以現行村里為最小單位）：
  南區＝東區 17 里；東區＝東區其餘 36 里；
  西區＝北區 15 里；北區＝北區其餘 30 里＋北區未編定 10018020S01＋香山區未編定 10018030S01；
  香山區＝香山區其餘 24 里；竹東區＝竹東鎮；寶山區＝寶山鄉。
  ★ 香山區 10018030S01 在 1950 版全程「視同北區」：併入北區一起 dissolve、畫在北區邊界內，
    不是只掛名不畫。

線寬（嚴格像素，3 與 5 不是 pt 換算）：
  村里 1px（PIL 直繪→thin 中心線）／鄉鎮市區界與 1950 七區界 3px／縣市交界 5px。
  ②③ 層做法：線幾何依像素比例外擴「線寬/2」成帶狀面（shapely buffer）→ matplotlib(Agg)
  填黑（antialiased=True）→ 灰階 < 128 二值化，各方向粗細一致。鄉鎮級圖不畫村里線。

自檢：行政單位界 1px 原始線 100% 被 ② 層覆蓋、村里層無 2x2 粗塊、③ 層全落在 ② 層上、
      ② 層連通分量、全圖僅純黑/純白兩色。
"""
import os
import math
import warnings
import geopandas as gpd
import pandas as pd
import numpy as np
from shapely.ops import unary_union
from shapely.geometry import Polygon, MultiPolygon
from PIL import Image, ImageDraw
from skimage.morphology import thin          # ① 村里層：海南做法（thin 取中心線）
from scipy import ndimage                    # 自檢用
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import cv2
from io import BytesIO

Image.MAX_IMAGE_PIXELS = None

# ===================== 配置 =====================
shp_path = r"D:\Windows\TaiwanElection\SHP&JSON\coast115_osm\out\111\VILLAGE_MOI_111_coastOSM_wgs84.shp"
output_dir = r"D:\Windows\TaiwanElection\Empty_Map\DaHsinchu"
encoding = "UTF-8"
TARGET_CRS = "EPSG:3826"
TARGET_COUNTIES = ["新竹市", "新竹縣"]

UNASSIGNED_AS_VILLAGE = True     # 未編定村里（VILLNAME 空白）視為一般村里併入
EXCLUDE_UNASSIGNED_CODES = []

METERS_PER_PIXEL = 20.0
MAX_PX = 12000
SCALE_UP = 1.10
PAD_FRAC = 0.01
SIMPLIFY_TOL_M = 0.0             # 0 = 不簡化（保留原始測量採點）

LINE_VILLAGE_PX = 1              # ① 村里界（px）
LINE_UNIT_PX = 3                 # ② 鄉鎮市區界／1950 七區界（px，嚴格 3px）
LINE_COUNTY_PX = 5               # ③ 縣市交界（px，嚴格 5px）
THRESHOLD_GRAY = 128             # ②③ 帶狀面填黑後的灰階二值化閾值
SAVE_LAYER = True
HOLE_MIN_AREA_M2 = 10000.0

# 本島範圍硬性關卡（大新竹 EPSG:3826 約 x 237,709~291,763 / y 2,702,382~2,759,840）
EXPLICIT_MAINLAND_BBOX = (225000.0, 2695000.0, 300000.0, 2765000.0)

# ★ 1950 新竹市七區（以現行村里為最小單位重建）
ZONE_SOUTH_VILLS = ["下竹里", "光鎮里", "南大里", "南市里", "南門里", "寺前里", "振興里",
                    "新光里", "新興里", "明湖里", "柴橋里", "湖濱里", "福德里", "竹蓮里",
                    "關帝里", "頂竹里", "高峰里"]
ZONE_WEST_VILLS = ["中央里", "中雅里", "仁德里", "南勢里", "台溪里", "大鵬里", "客雅里",
                   "崇禮里", "曲溪里", "潛園里", "石坊里", "育英里", "興南里", "西門里", "西雅里"]
ZONE_NORTH_EXTRA_CODES = ["10018030S01"]   # 香山區未編定海埔地：1950 版全程視同北區（併入北區 dissolve）
ZONE_ORDER = ["東區", "西區", "南區", "北區", "香山區", "竹東區", "寶山區"]


def _zone_1950(county, town, vill, code):
    """1950 新竹市七區歸屬；非 1950 新竹市（新竹縣其餘鄉鎮）回傳 ''。"""
    if code in ZONE_NORTH_EXTRA_CODES:
        return "北區"
    if county == "新竹縣":
        if town == "竹東鎮":
            return "竹東區"
        if town == "寶山鄉":
            return "寶山區"
        return ""
    if county == "新竹市":
        if town == "東區":
            return "南區" if vill in ZONE_SOUTH_VILLS else "東區"
        if town == "北區":
            return "西區" if vill in ZONE_WEST_VILLS else "北區"
        if town == "香山區":
            return "香山區"
    return ""


# ★ 各輸出範圍（底圖同一份 SHP）
#   mode: "current" 不加年份＝預設（市 3 區＋縣 13 鄉鎮）／"1950" 省轄新竹市 7 區
#   village: True 村里級（含 1px 村里線）／False 鄉鎮級（不畫村里線）
#   county_border: 全部 False —— 內部不區分新竹市/新竹縣，不畫 5px 縣市界；
#                  （如日後需要，可對特定 scope 設 True 啟用 5px 交界層）
SCOPES = [
    dict(key="full", mode="current", village=True,
         scope_name="大新竹村里圖（新竹市＋新竹縣 16 鄉鎮市區，一體；不加年份＝預設 3 區）",
         towns={"新竹市": None, "新竹縣": None},
         out_name="DaHsinchu_VillageTown.png",
         layer_name="layer_dahsinchu_town_3px.png",
         diag_town="竹北市", diag_name="diag_dahsinchu_town.png",
         county_border=False),
    dict(key="full_town", mode="current", village=False,
         scope_name="大新竹鄉鎮圖（新竹市＋新竹縣 16 鄉鎮市區，一體；不加年份＝預設 3 區）",
         towns={"新竹市": None, "新竹縣": None},
         out_name="DaHsinchu_Town.png",
         county_border=False),
    dict(key="city", mode="current", village=True,
         scope_name="新竹市村里圖（現行 3 區：北區、東區、香山區）",
         towns={"新竹市": None},
         out_name="DaHsinchuCity_VillageTown.png",
         layer_name="layer_dahsinchucity_town_3px.png",
         diag_town="香山區", diag_name="diag_dahsinchucity_town.png",
         county_border=False),
    dict(key="full_1950", mode="1950", village=True,
         scope_name="大新竹村里圖（1950 新竹市 7 區＋新竹縣其餘 11 鄉鎮；內部不區分市/縣）",
         towns={"新竹市": None, "新竹縣": None},
         out_name="DaHsinchu_VillageTown_1950.png",
         county_border=False),
    dict(key="full_1950_town", mode="1950", village=False,
         scope_name="大新竹鄉鎮圖（1950 新竹市 7 區＋新竹縣其餘 11 鄉鎮；內部不區分市/縣）",
         towns={"新竹市": None, "新竹縣": None},
         out_name="DaHsinchu_Town_1950.png",
         county_border=False),
    dict(key="city_1950", mode="1950", village=True,
         scope_name="1950 新竹市村里圖（7 區）",
         towns={"新竹市": None, "新竹縣": ["寶山鄉", "竹東鎮"]},
         out_name="HsinchuCity1950_VillageTown.png",
         county_border=False),
    dict(key="city_1950_town", mode="1950", village=False,
         scope_name="1950 新竹市鄉鎮圖（7 區）",
         towns={"新竹市": None, "新竹縣": ["寶山鄉", "竹東鎮"]},
         out_name="HsinchuCity1950_Town.png",
         county_border=False),
    # ★ 1950 新竹縣：去掉 1950 新竹市 7 區（含竹東區＝竹東鎮、寶山區＝寶山鄉），只留 11 鄉鎮
    dict(key="county_1950", mode="1950", village=True,
         scope_name="1950 新竹縣村里圖（去掉新竹市 7 區，11 鄉鎮）",
         towns={"新竹縣": ["竹北市", "新埔鎮", "關西鎮", "新豐鄉", "湖口鄉",
                           "芎林鄉", "橫山鄉", "北埔鄉", "峨眉鄉", "尖石鄉", "五峰鄉"]},
         out_name="HsinchuCounty1950_VillageTown.png",
         county_border=False),
    dict(key="county_1950_town", mode="1950", village=False,
         scope_name="1950 新竹縣鄉鎮圖（去掉新竹市 7 區，11 鄉鎮）",
         towns={"新竹縣": ["竹北市", "新埔鎮", "關西鎮", "新豐鄉", "湖口鄉",
                           "芎林鄉", "橫山鄉", "北埔鄉", "峨眉鄉", "尖石鄉", "五峰鄉"]},
         out_name="HsinchuCounty1950_Town.png",
         county_border=False),
]
# ================================================================

warnings.filterwarnings("ignore")
os.makedirs(output_dir, exist_ok=True)

# ----------------------讀取 SHP（一次）----------------------
gdf_all = gpd.read_file(shp_path, encoding=encoding)
if gdf_all.crs is None:
    gdf_all.crs = "EPSG:4326"
gdf_all = gdf_all.to_crs(TARGET_CRS)
print(f"原始要素數：{len(gdf_all)}")

gdf_base = gdf_all[gdf_all["COUNTYNAME"].notna()].copy()
gdf_base = gdf_base[~gdf_base.geometry.isna() & ~gdf_base.geometry.is_empty].copy()
_keep_cols = [c for c in ["COUNTYNAME", "TOWNNAME", "VILLNAME", "VILLCODE", "NOTE", "geometry"]
              if c in gdf_base.columns]
gdf_base = gdf_base[_keep_cols].copy()
gdf_base["geometry"] = gdf_base.geometry.buffer(0)
gdf_base["COUNTYNAME"] = gdf_base["COUNTYNAME"].astype(str).str.strip()
gdf_base["TOWNNAME"] = gdf_base["TOWNNAME"].astype(str).str.strip()
if "VILLCODE" not in gdf_base.columns:
    gdf_base["VILLCODE"] = ""
gdf_base["VILLCODE"] = gdf_base["VILLCODE"].fillna("").astype(str).str.strip()
gdf_base["VILLNAME"] = gdf_base["VILLNAME"].fillna("").astype(str).str.strip()


# ----------------------通用工具----------------------
def extract_lines(gs):
    if gs is None or gs.is_empty:
        return []
    if hasattr(gs, "geoms"):
        parts = list(gs.geoms)
    else:
        parts = [gs]
    out = []
    for g in parts:
        if g is None or g.is_empty:
            continue
        if g.geom_type == "LineString":
            out.append(list(g.coords))
        elif g.geom_type == "MultiLineString":
            out.extend(list(ls.coords) for ls in g.geoms)
        elif g.geom_type == "Polygon":
            out.append(list(g.exterior.coords))
            out.extend(list(r.coords) for r in g.interiors)
        elif g.geom_type == "GeometryCollection":
            out.extend(extract_lines(g))
    return out


def clean_tiny_holes(gdf, min_area=HOLE_MIN_AREA_M2):
    """移除面積 < min_area 的內環(洞)，並丟棄面積過小的獨立多邊形部件。"""
    def _fix(geom):
        if geom is None or geom.is_empty:
            return geom
        parts = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
        kept = []
        for poly in parts:
            if poly.geom_type != "Polygon":
                continue
            if poly.area < min_area:
                continue
            holes = [r for r in poly.interiors if Polygon(r).area >= min_area]
            kept.append(Polygon(poly.exterior, holes))
        if not kept:
            return geom
        return kept[0] if len(kept) == 1 else MultiPolygon(kept)

    out = gdf.copy()
    out["geometry"] = out.geometry.apply(_fix)
    return out


def _count_holes(gdf):
    return sum(len(p.interiors)
               for g0 in gdf.geometry
               for p in ([g0] if g0.geom_type == "Polygon" else list(g0.geoms)))


def _long_straight_count(gdf, min_len):
    n = 0
    for geom in gdf.geometry:
        parts = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
        for p in parts:
            if p.geom_type != "Polygon":
                continue
            coords = list(p.exterior.coords)
            for i in range(len(coords) - 1):
                x0, y0 = coords[i]
                x1, y1 = coords[i + 1]
                if math.hypot(x1 - x0, y1 - y0) >= min_len:
                    n += 1
    return n


def save_png(img, path):
    """目標檔被看圖程式鎖住時（Windows Errno 22/32），自動改存 _new.png 再試一次"""
    try:
        img.save(path, format="png")
        return path
    except OSError as e:
        alt = path[:-4] + "_new.png"
        print(f"⚠️ {os.path.basename(path)} 寫入失敗（{e}），改存 {os.path.basename(alt)}")
        img.save(alt, format="png")
        return alt


def render_border_mask(lines_geom, width_px, w_px, h_px, minx, miny, maxx, maxy):
    """嚴格像素線寬：把線幾何外擴 width_px/2 像素（換算公尺）成帶狀面，
    matplotlib(Agg) 填黑並二值化 → 各方向粗細一致的純黑遮罩（3px/5px 不靠 pt 換算）。"""
    if lines_geom is None or lines_geom.is_empty:
        return np.zeros((h_px, w_px), dtype=bool)
    mpp = ((maxx - minx) / w_px + (maxy - miny) / h_px) / 2.0
    half_m = width_px / 2.0 * mpp
    band = lines_geom.buffer(half_m, cap_style=2, join_style=1, resolution=4)
    DPI = 100
    fig = plt.figure(figsize=(w_px / DPI, h_px / DPI), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(minx, maxx)
    ax.set_ylim(miny, maxy)
    ax.set_facecolor("white")
    gpd.GeoDataFrame(geometry=[band], crs=TARGET_CRS).plot(
        ax=ax, facecolor="black", edgecolor="none", antialiased=True)
    ax.axis("off")
    _buf = BytesIO()
    plt.savefig(_buf, format="png", dpi=DPI, pad_inches=0, bbox_inches=None, facecolor="white")
    plt.close(fig)
    _buf.seek(0)
    _gray = cv2.imdecode(np.frombuffer(_buf.getvalue(), np.uint8), cv2.IMREAD_GRAYSCALE)
    _buf.close()
    return _gray < THRESHOLD_GRAY


# ----------------------單一範圍繪圖----------------------
def run_scope(cfg):
    mode = cfg["mode"]
    draw_village = cfg.get("village", True)
    print(f"\n########## 範圍：{cfg['scope_name']} ##########")
    print(f"畫法：{'村里＋行政區界' if draw_village else '僅行政區界（鄉鎮級，無村里線）'}；"
          f"區劃：{'1950 新竹市七區' if mode == '1950' else '現行區劃'}")

    # 縣市 + 鄉鎮白名單
    gdf_sub = gdf_base[gdf_base["COUNTYNAME"].isin(TARGET_COUNTIES)].copy()
    gdf_sub = gdf_sub[gdf_sub["TOWNNAME"].notna()].copy()
    _before_town = len(gdf_sub)
    _towns_before = set(gdf_sub["TOWNNAME"])
    _keep_town = np.zeros(len(gdf_sub), dtype=bool)
    for _c, _towns in cfg["towns"].items():
        _m = gdf_sub["COUNTYNAME"] == _c
        if _towns is None:
            _keep_town |= _m.to_numpy()
        else:
            _keep_town |= (_m & gdf_sub["TOWNNAME"].isin(_towns)).to_numpy()
    gdf_sub = gdf_sub[_keep_town].copy()
    if _before_town > len(gdf_sub):
        _dropped = sorted(_towns_before - set(gdf_sub["TOWNNAME"]))
        print(f"★ 鄉鎮白名單過濾：{_before_town} → {len(gdf_sub)} 筆"
              f"（未入圖：{'、'.join(_dropped)}）")

    # 未編定村里處理
    _is_unassigned = gdf_sub["VILLNAME"].eq("")
    if _is_unassigned.any():
        _desc = "、".join(gdf_sub.loc[_is_unassigned, "TOWNNAME"]
                         + " " + gdf_sub.loc[_is_unassigned, "VILLCODE"])
        print(f"未編定村里圖斑：{int(_is_unassigned.sum())} 筆（{_desc}）")
    if EXCLUDE_UNASSIGNED_CODES:
        _mask_drop = _is_unassigned & gdf_sub["VILLCODE"].isin(
            [str(x) for x in EXCLUDE_UNASSIGNED_CODES])
        if _mask_drop.any():
            gdf_sub = gdf_sub[~_mask_drop].copy()
            _is_unassigned = gdf_sub["VILLNAME"].eq("")
    if not UNASSIGNED_AS_VILLAGE:
        gdf_sub = gdf_sub[~_is_unassigned].copy()
        print("★ 未編定村里維持留白（UNASSIGNED_AS_VILLAGE=False）")
    else:
        gdf_sub.loc[_is_unassigned, "VILLNAME"] = "（未編定）"
        print(f"★ 未編定村里視為一般村里併入村里層：{int(_is_unassigned.sum())} 筆")

    gdf_sub = gdf_sub[~gdf_sub.geometry.isna() & ~gdf_sub.geometry.is_empty].copy()
    gdf_sub = gdf_sub.reset_index(drop=True)
    gdf_sub_unsimplified = gdf_sub.copy()
    if SIMPLIFY_TOL_M > 0:
        gdf_sub["geometry"] = gdf_sub.geometry.simplify(SIMPLIFY_TOL_M, preserve_topology=True)
    print(f"村里幾何清理完成（簡化 {SIMPLIFY_TOL_M}m），有效 "
          f"{int(gdf_sub.geometry.is_valid.sum())}/{len(gdf_sub)}")
    villages = gdf_sub

    for _c in TARGET_COUNTIES:
        _sub = villages[villages["COUNTYNAME"] == _c]
        if len(_sub):
            _n_un = int(_sub["VILLNAME"].eq("（未編定）").sum())
            print(f"  {_c}：{_sub['TOWNNAME'].nunique()} 個鄉鎮市區、{len(_sub)} 個村里"
                  + (f"（含未編定 {_n_un}）" if _n_un else ""))
    print(f"  合計：{villages['TOWNNAME'].nunique()} 個鄉鎮市區、{len(villages)} 個村里")

    # 本島範圍關卡
    _rp = villages.geometry.representative_point()
    _isx0, _isy0, _isx1, _isy1 = EXPLICIT_MAINLAND_BBOX
    _in_box = ((_rp.x >= _isx0) & (_rp.x <= _isx1)
               & (_rp.y >= _isy0) & (_rp.y <= _isy1))
    if (~_in_box).any():
        print(f"★ 本島範圍排除：{int((~_in_box).sum())} 筆")
        villages = villages[_in_box].copy()

    # -------------------- 行政單位面（依區劃）--------------------
    if mode == "current":
        _townships = (villages.dissolve(by=["COUNTYNAME", "TOWNNAME"])
                      .reset_index()[["COUNTYNAME", "TOWNNAME", "geometry"]])
        units = gpd.GeoDataFrame(
            _townships[["TOWNNAME", "geometry"]].rename(columns={"TOWNNAME": "UNIT"}),
            geometry="geometry", crs=TARGET_CRS)
        print(f"鄉鎮市區面：{len(units)} 個")
        city_gdf = villages[villages["COUNTYNAME"] == "新竹市"]
        county_gdf = villages[villages["COUNTYNAME"] == "新竹縣"]
    else:
        villages = villages.copy()
        villages["ZONE"] = [_zone_1950(c, t, v, code) for c, t, v, code in
                            zip(villages["COUNTYNAME"], villages["TOWNNAME"],
                                villages["VILLNAME"], villages["VILLCODE"])]
        _city_v = villages[villages["ZONE"] != ""].copy()
        _rest_v = villages[villages["ZONE"] == ""].copy()
        if len(_city_v):
            for _z in ZONE_ORDER:
                _n = int((villages["ZONE"] == _z).sum())
                if _n:
                    print(f"  1950 區 {_z}：{_n} 村里")
                else:
                    print(f"  ⚠️ 1950 區 {_z}：0 村里（檢查村里名單/底圖）")
            print(f"  1950 新竹市（7 區）合計：{len(_city_v)} 村里")
        else:
            print("  ★ 本範圍無 1950 新竹市 7 區（已排除）")
        _zones = (_city_v.dissolve(by="ZONE").reset_index()[["ZONE", "geometry"]]
                  .rename(columns={"ZONE": "UNIT"}))
        _zones["_ord"] = _zones["UNIT"].map({z: i for i, z in enumerate(ZONE_ORDER)})
        _zones = _zones.sort_values("_ord").drop(columns="_ord").reset_index(drop=True)
        _parts = [_zones]
        if len(_rest_v):
            _rest_units = (_rest_v.dissolve(by=["COUNTYNAME", "TOWNNAME"]).reset_index()
                           [["TOWNNAME", "geometry"]].rename(columns={"TOWNNAME": "UNIT"}))
            print(f"  新竹縣其餘（原鄉鎮）：{len(_rest_units)} 個（{len(_rest_v)} 村里）")
            _parts.append(_rest_units)
        units = gpd.GeoDataFrame(pd.concat(_parts, ignore_index=True),
                                 geometry="geometry", crs=TARGET_CRS)
        print(f"行政單位面：{len(units)} 個"
              + ("（1950 新竹縣 11 鄉鎮）" if not len(_city_v) else "（1950 七區＋其餘鄉鎮）"))
        _north = units[units["UNIT"] == "北區"]
        if len(_north):
            _nparts = sum(len(list(g0.geoms)) if hasattr(g0, "geoms") else 1
                          for g0 in _north.geometry)
            print(f"  ★ 北區面：{_nparts} 個部件（含香山區 {ZONE_NORTH_EXTRA_CODES} 視同北區併入）")
        city_gdf = _city_v
        county_gdf = _rest_v

    county_union = {}
    _label = "1950 新竹市（7 區）" if mode == "1950" else "新竹市"
    if len(city_gdf):
        county_union["新竹市"] = unary_union(city_gdf.geometry.tolist())
        print(f"  {_label} 聯集面積：{county_union['新竹市'].area / 1e6:.2f} km²")
    _label2 = ("1950 新竹縣其餘" if len(city_gdf) else "1950 新竹縣（11 鄉鎮）") \
        if mode == "1950" else "新竹縣"
    if len(county_gdf):
        county_union["新竹縣"] = unary_union(county_gdf.geometry.tolist())
        print(f"  {_label2} 聯集面積：{county_union['新竹縣'].area / 1e6:.2f} km²")

    _hb = _count_holes(units)
    units = clean_tiny_holes(units)
    _ha = _count_holes(units)
    print(f"微孔洞清理：內環 {_hb} → {_ha}"
          f"（移除 {_hb - _ha} 個 < {HOLE_MIN_AREA_M2:.0f}m² 的洞）")

    # 畫布
    minx, miny, maxx, maxy = villages.total_bounds
    pad_x, pad_y = PAD_FRAC * (maxx - minx), PAD_FRAC * (maxy - miny)
    minx -= pad_x; maxx += pad_x; miny -= pad_y; maxy += pad_y
    geo_w_m, geo_h_m = maxx - minx, maxy - miny
    scale = max(geo_w_m / MAX_PX, geo_h_m / MAX_PX, METERS_PER_PIXEL) / SCALE_UP
    w_px = int(math.ceil(geo_w_m / scale))
    h_px = int(math.ceil(geo_h_m / scale))
    sx, sy = w_px / geo_w_m, h_px / geo_h_m
    print(f"統一比例尺：1像素 = {geo_w_m / w_px:.4f} 米；圖片尺寸：{w_px} × {h_px} px")

    # 像素網格約定：floor 對齊 matplotlib 渲染網格，多層疊加不錯位
    def to_px(coords):
        return [(int(math.floor((x - minx) * sx)), int(math.floor((maxy - y) * sy)))
                for x, y in coords]

    def draw_layer(lines, width=1):
        """Bresenham 逐段描繪（width 像素寬的純黑白線），返回 bool 陣列"""
        im = Image.new("L", (w_px, h_px), 255)
        d = ImageDraw.Draw(im)
        for coords in lines:
            pts = to_px(coords)
            if len(pts) >= 2:
                d.line(pts, fill=0, width=width)
        return np.asarray(im) < 128

    S3 = np.ones((3, 3), dtype=bool)

    # ① 村里界 1px（鄉鎮級圖不畫）
    if draw_village:
        print("① 村里界 1px（1px 直繪 → thin 中心線）...")
        village_lines = extract_lines(unary_union(villages.geometry.boundary.tolist()))
        village_arr = draw_layer(village_lines, 1)
        village_skel = thin(village_arr)
        print(f"村里層 {LINE_VILLAGE_PX}px 中心線：{int(village_skel.sum())} px"
              f"（1px 線 {int(village_arr.sum())} px）")
    else:
        village_skel = np.zeros((h_px, w_px), dtype=bool)
        print("① 村里界：本圖為鄉鎮級，不畫村里線")

    # ② 行政單位界（鄉鎮市區界／1950 七區界，嚴格 3px）+ 海岸線
    _u_lbl = "1950 七區/其餘鄉鎮界" if mode == "1950" else "鄉鎮市區界/海岸線"
    print(f"② {_u_lbl}（{LINE_UNIT_PX}px）...")
    _unit_lines = unary_union(units.geometry.boundary.tolist())
    town_layer = render_border_mask(_unit_lines, LINE_UNIT_PX,
                                    w_px, h_px, minx, miny, maxx, maxy)
    print(f"② 層像素：{int(town_layer.sum())} px（線寬 {LINE_UNIT_PX}px）")
    _town_1px = draw_layer(extract_lines(_unit_lines), 1)
    _miss = int((_town_1px & ~ndimage.binary_dilation(town_layer, structure=S3)).sum())
    print(f"行政單位界 1px 原始線 {int(_town_1px.sum())} px，未被覆蓋 {_miss} px（應 ≈0）")
    del _town_1px
    _cc_n, _, _cc_st, _ = cv2.connectedComponentsWithStats(
        town_layer.astype(np.uint8), connectivity=8)
    _cc_area = _cc_st[1:, cv2.CC_STAT_AREA]
    _cc_small = int((_cc_area <= 40).sum())
    print(f"② 層連通分量：{_cc_n - 1} 個（現行版應為 1）；<=40px 小分量 {_cc_small} 個（應為 0）")
    if _cc_small > 0:
        print("⚠️ 仍有散點分量，請調高 HOLE_MIN_AREA_M2 或檢查資料")

    # ③ 兩縣市交界（大新竹全圖用，區分新竹市／新竹縣）
    county_layer = np.zeros((h_px, w_px), dtype=bool)
    if cfg["county_border"] and ("新竹市" in county_union and "新竹縣" in county_union):
        print(f"③ 兩縣市交界 {LINE_COUNTY_PX}px（{_label} / {_label2} 共用邊）...")
        _city = county_union["新竹市"]
        _county = county_union["新竹縣"]
        # 取新竹市的邊界線，與新竹縣面（外擴 2m 容忍次米級不吻合）相交
        _shared = _city.boundary.intersection(_county.buffer(2.0))
        _shared_lines = extract_lines(_shared)
        if _shared_lines:
            _shared_len = sum(math.hypot(coords[i + 1][0] - coords[i][0],
                                         coords[i + 1][1] - coords[i][1])
                              for coords in _shared_lines for i in range(len(coords) - 1))
            county_layer = render_border_mask(_shared, LINE_COUNTY_PX,
                                              w_px, h_px, minx, miny, maxx, maxy)
            _miss3 = int((county_layer & ~ndimage.binary_dilation(town_layer, structure=S3)).sum())
            print(f"交界線段：{len(_shared_lines)} 段、總長約 {_shared_len / 1000:.1f} km、"
                  f"{LINE_COUNTY_PX}px 像素 {int(county_layer.sum())} px；"
                  f"落在行政單位界層外比例 {_miss3 / max(1, int(county_layer.sum())):.2%}（應 ≈0）")
        else:
            print("⚠️ 找不到新竹市/新竹縣共用邊，③ 層略過（檢查 COUNTYNAME 或資料）")
    else:
        print("③ 兩縣市交界：本範圍不啟用")

    # 疊加
    lines_mask = village_skel | town_layer | county_layer
    if draw_village:
        _v_only = village_skel & ~town_layer & ~county_layer
        _2x2 = ndimage.binary_erosion(_v_only, structure=np.ones((2, 2), dtype=bool))
        print(f"村里層 1px 像素：{int(_v_only.sum())}，2x2 粗塊（應≈0）：{int(_2x2.sum())}")
    _e4 = ndimage.binary_erosion(lines_mask, structure=np.ones((4, 4), dtype=bool))
    _e5 = ndimage.binary_erosion(lines_mask, structure=np.ones((5, 5), dtype=bool))
    print(f"4x4 全黑 {int(_e4.sum())} px、5x5 {int(_e5.sum())} px")
    _na = _long_straight_count(gdf_sub_unsimplified, 500.0)
    _nb = _long_straight_count(villages, 500.0)
    print(f"簡化自檢（{SIMPLIFY_TOL_M}m）：>=500m 直段 原始 {_na} → {_nb}（應持平）")

    arr = np.full((h_px, w_px, 3), 255, dtype=np.uint8)
    arr[lines_mask] = 0
    _uniq = np.unique(arr.reshape(-1, 3), axis=0)
    print(f"全圖顏色種類：{len(_uniq)}（應為 2：純黑線界 + 純白底）")

    if SAVE_LAYER and cfg.get("layer_name"):
        _la = np.full((h_px, w_px, 3), 255, dtype=np.uint8)
        _la[town_layer | county_layer] = 0
        print("② 層單獨輸出:", end=" ")
        save_png(Image.fromarray(_la, mode="RGB"),
                 os.path.join(output_dir, cfg["layer_name"]))

    out_file = save_png(Image.fromarray(arr, mode="RGB"),
                        os.path.join(output_dir, cfg["out_name"]))
    print(f"Saved: {out_file} | size {w_px} x {h_px} px")

    # 診斷裁片
    if cfg.get("diag_name"):
        try:
            _dense = villages[villages["TOWNNAME"] == cfg["diag_town"]].total_bounds
            _x0 = int(max(0, (_dense[0] - minx) * sx - 80))
            _y0 = int(max(0, (maxy - _dense[3]) * sy - 80))
            _x1 = int(min(w_px, (_dense[2] - minx) * sx + 80))
            _y1 = int(min(h_px, (maxy - _dense[1]) * sy + 80))
            Image.fromarray(arr[_y0:_y1, _x0:_x1], mode="RGB").save(
                os.path.join(output_dir, cfg["diag_name"]))
            print("診斷裁片:", cfg["diag_name"], (_x1 - _x0, _y1 - _y0))
        except OSError as _e:
            print("⚠️ 診斷裁片輸出失敗（可忽略）:", _e)


for _cfg in SCOPES:
    run_scope(_cfg)

print("\n==== All finished ====")
print(f"輸出目錄：{output_dir}")
for _cfg in SCOPES:
    print(f"  {_cfg['out_name']}")
