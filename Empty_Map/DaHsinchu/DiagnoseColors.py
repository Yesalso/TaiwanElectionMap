# -*- coding: utf-8 -*-
"""
DaHsinchuCity_VillageTown.png 填色诊断
—— 判定图上 #3F48CC（新竹南区）与 #00A2E8（新竹西区）各覆盖哪些里

原理：
  DrawDaHsinchu.py 生成 PNG 时的像素↔坐标变换是确定的（同一底稿 + 同一配置），
  这里按完全相同的流程重建变换（minx/miny/maxx/maxy、sx、sy），再用 PIL 逐村
  把村里多边形栅格化成像素掩膜，統計掩膜内两种填色各占多少像素，
  据此判定每个里属于 南区 / 西区 / 混合 / 未填色。

输出：
  ① 控制台汇总（按鄉鎮列出各色里的清單）
  ② diag_colors_里对应表.csv（逐村明細）
  ③ diag_colors_check.png（按判定結果重新填色的核對圖：
     深藍=#3F48CC 判南區、淺藍=#00A2E8 判西區、洋紅=混合、白=未填色）
"""
import os
import math
import csv
import warnings
import numpy as np
import geopandas as gpd
from shapely.geometry import Polygon
from PIL import Image, ImageDraw

warnings.filterwarnings("ignore")

# ===================== 配置（與 DrawDaHsinchu.py 完全一致） =====================
IMG_PATH = r"D:\Windows\TaiwanElection\Empty_Map\DaHsinchu\DaHsinchuCity_VillageTown.png"
SHP_PATH = r"D:\Windows\TaiwanElection\SHP&JSON\coast115_osm\out\111\VILLAGE_MOI_111_coastOSM_wgs84.shp"
CSV_PATH = r"D:\Windows\TaiwanElection\Empty_Map\DaHsinchu\diag_colors_里对应表.csv"
CHK_PATH = r"D:\Windows\TaiwanElection\Empty_Map\DaHsinchu\diag_colors_check.png"

TARGET_COUNTIES = ["新竹市", "新竹縣"]
TARGET_TOWNS = {"新竹市": None, "新竹縣": ["寶山鄉", "竹東鎮"]}
encoding = "UTF-8"
TARGET_CRS = "EPSG:3826"

PAD_FRAC = 0.01
METERS_PER_PIXEL = 20.0
MAX_PX = 12000
SCALE_UP = 1.10

COLOR_SOUTH = (63, 72, 204)    # #3F48CC 新竹南区
COLOR_WEST = (0, 162, 232)     # #00A2E8 新竹西区
MIN_COVER_PCT = 0.02           # 村里掩膜內某色占比 ≥2% 才視為「有該色」
# ================================================================

# ----------------------讀圖----------------------
img = Image.open(IMG_PATH).convert("RGB")
w_img, h_img = img.size
arr = np.asarray(img)
south_mask = np.all(arr == COLOR_SOUTH, axis=2)
west_mask = np.all(arr == COLOR_WEST, axis=2)
print(f"讀取 {os.path.basename(IMG_PATH)}：{w_img}×{h_img}px")
print(f"#3F48CC 像素 {int(south_mask.sum())}、#00A2E8 像素 {int(west_mask.sum())}")

# ----------------------重建底稿與變換（流程同 DrawDaHsinchu.py）----------------------
gdf = gpd.read_file(SHP_PATH, encoding=encoding)
if gdf.crs is None:
    gdf.crs = "EPSG:4326"
gdf = gdf.to_crs(TARGET_CRS)
gdf = gdf[gdf["COUNTYNAME"].notna()].copy()
gdf = gdf[~gdf.geometry.isna() & ~gdf.geometry.is_empty].copy()
gdf = gdf[gdf["COUNTYNAME"].astype(str).str.strip().isin(TARGET_COUNTIES)].copy()
gdf = gdf[gdf["TOWNNAME"].notna()].copy()
_keep_cols = [c for c in ["COUNTYNAME", "TOWNNAME", "VILLNAME", "VILLCODE", "NOTE", "geometry"]
              if c in gdf.columns]
gdf = gdf[_keep_cols].copy()
gdf["geometry"] = gdf.geometry.buffer(0)
gdf["COUNTYNAME"] = gdf["COUNTYNAME"].astype(str).str.strip()
gdf["TOWNNAME"] = gdf["TOWNNAME"].astype(str).str.strip()

_keep_town = np.zeros(len(gdf), dtype=bool)
for _c, _towns in TARGET_TOWNS.items():
    _m = gdf["COUNTYNAME"] == _c
    if _towns is None:
        _keep_town |= _m.to_numpy()
    else:
        _keep_town |= (_m & gdf["TOWNNAME"].isin(_towns)).to_numpy()
gdf = gdf[_keep_town].copy()
gdf["VILLNAME"] = gdf["VILLNAME"].fillna("").astype(str).str.strip()
gdf.loc[gdf["VILLNAME"].eq(""), "VILLNAME"] = "（未編定）"
gdf = gdf[~gdf.geometry.isna() & ~gdf.geometry.is_empty].copy()
gdf = gdf.reset_index(drop=True)

minx, miny, maxx, maxy = gdf.total_bounds
pad_x = PAD_FRAC * (maxx - minx)
pad_y = PAD_FRAC * (maxy - miny)
minx -= pad_x; maxx += pad_x; miny -= pad_y; maxy += pad_y
geo_w_m = maxx - minx
geo_h_m = maxy - miny
scale = max(geo_w_m / MAX_PX, geo_h_m / MAX_PX, METERS_PER_PIXEL) / SCALE_UP
w_px = int(math.ceil(geo_w_m / scale))
h_px = int(math.ceil(geo_h_m / scale))
sx, sy = w_px / geo_w_m, h_px / geo_h_m
print(f"重建變換：{w_px}×{h_px}px（1px={geo_w_m / w_px:.4f}m）", end="  ")
assert (w_px, h_px) == (w_img, h_img), \
    f"❌ 畫布尺寸與圖片不一致（{(w_px, h_px)} vs {(w_img, h_img)}），變換不可信，請改回同一底稿重跑"
print("✓ 與圖片尺寸一致")

# ----------------------逐村柵格化並採樣----------------------
def to_px_pt(x, y):
    return (int(math.floor((x - minx) * sx)), int(math.floor((maxy - y) * sy)))

def village_mask(geom):
    m = Image.new("L", (w_px, h_px), 0)
    d = ImageDraw.Draw(m)
    parts = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
    for p in parts:
        if p.geom_type != "Polygon":
            continue
        d.polygon([to_px_pt(x, y) for x, y in p.exterior.coords], fill=255)
        for ring in p.interiors:
            d.polygon([to_px_pt(x, y) for x, y in ring.coords], fill=0)
    return np.asarray(m) > 0

rows = []
for _, r in gdf.iterrows():
    m = village_mask(r.geometry)
    n = int(m.sum())
    if n == 0:
        continue
    n_s = int((south_mask & m).sum())
    n_w = int((west_mask & m).sum())
    p_s, p_w = n_s / n, n_w / n
    has_s = p_s >= MIN_COVER_PCT
    has_w = p_w >= MIN_COVER_PCT
    if has_s and has_w:
        verdict = "混合"
    elif has_s:
        verdict = "南区"
    elif has_w:
        verdict = "西区"
    else:
        verdict = "未填色"
    rows.append({
        "縣市": r["COUNTYNAME"], "鄉鎮": r["TOWNNAME"], "村里": r["VILLNAME"],
        "VILLCODE": r.get("VILLCODE", ""),
        "判定": verdict,
        "南区px": n_s, "南区%": round(p_s * 100, 1),
        "西区px": n_w, "西区%": round(p_w * 100, 1),
        "村里px": n,
    })

# ----------------------輸出 CSV----------------------
with open(CSV_PATH, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
print(f"\n逐村明細已存：{CSV_PATH}")

# ----------------------控制台汇总----------------------
def _fmt(town_rows):
    return "、".join(f"{r['村里']}({r['南区%']:.0f}/{r['西区%']:.0f}%)"
                     for r in sorted(town_rows, key=lambda x: x["村里"]))

towns = ["新竹市 北區", "新竹市 東區", "新竹市 香山區", "新竹縣 寶山鄉", "新竹縣 竹東鎮"]
for verdict in ["南区", "西区", "混合", "未填色"]:
    print(f"\n===== 判定＝{verdict} =====")
    any_row = False
    for t in towns:
        _town, _name = t.split(" ")
        sub = [r for r in rows if r["鄉鎮"] == _name and r["判定"] == verdict]
        if sub:
            any_row = True
            print(f"  {t}（{len(sub)} 里）：{_fmt(sub)}")
    if not any_row:
        print("  （無）")

# ----------------------核對圖----------------------
base = np.asarray(img).copy()
chk = base.astype(np.float32)
_tint_map = {"南区": np.array(COLOR_SOUTH, dtype=np.float32),
             "西区": np.array(COLOR_WEST, dtype=np.float32),
             "混合": np.array((230, 0, 126), dtype=np.float32)}
_mask_cache = {}
for _, r0 in gdf.iterrows():
    _mask_cache[(r0["TOWNNAME"], r0["VILLNAME"])] = village_mask(r0.geometry)
for r in rows:
    c = _tint_map.get(r["判定"])
    if c is None:
        continue
    m = _mask_cache[(r["鄉鎮"], r["村里"])]
    chk[m] = chk[m] * 0.45 + c * 0.55
chk = chk.clip(0, 255).astype(np.uint8)
Image.fromarray(chk).save(CHK_PATH)
print(f"\n核對圖已存：{CHK_PATH}")
print("==== Done ====")
