# -*- coding: utf-8 -*-
"""
高雄市「韓國瑜 2018 得票數」vs「2020 罷免同意票數」村里／鄉鎮得票率地圖
=====================================================================
資料來源：
  * 藍色候選人「韓國瑜」：
        KaohsiungMayorlElections/2018高雄市長_村里得票.xlsx
        工作表「村里層級明細」，欄位「韓國瑜（01）_得票數」
  * 綠色候選人「同意罷免」：
        KaohsiungMayorlElections/高雄市长罢免案.xls（工作表「高雄市」）
        A 欄「同意罷免票數」

模型（使用者指定）：
  把兩個不同選舉的票數當成同一場「兩候選人選舉」——
      總票數 = 韓國瑜 2018 得票數 + 2020 同意罷免票數
      得票率 = 各自票數 ÷ 總票數 × 100
  每村里／鄉鎮由得票率高者勝出，填色＝勝出者政黨色階、深淺＝其得票率。
  韓國瑜 → 中國國民黨（藍）、同意罷免 → 民主進步黨（綠）。
  換言之：藍色＝該區「韓國瑜票數 > 同意罷免票數」，綠色＝反之。

繪圖管線（依 Mayors/2026NineInOne/script/Draw_2026_Village_VoteRate_Map.py）：
  直接 import 該檔並呼叫其 render_county（村里圖），
  重用它的資料對位／洪水填充／線稿／平票斜線紋流程：
      * 村里界 1px／鄉鎮市區界 3px／縣市界·海岸線 5px
      * 黑線為堤壩，油漆桶式洪水填充，每塊 4-連通區域整塊單色
      * 無村里名圖斑（港區水域／機場／軍港）整筆留白
      * 只輸出純地圖，不畫標題、不畫圖例
  鄉鎮圖沿用同一組 President2024_Common／Draw_North4 線稿與填色函式，
  僅把填色單元由村里改為鄉鎮市區。

底圖：內政部 111 年村里界（與 2018/2020 選舉年代較接近，村里對位最佳）
      D:\\Windows\\Documents\\村里界歷史圖資_111\\村里界歷史圖資_111\\VILLAGE_MOI_1111118.shp

輸出（maps/罢免/ 下）：
  * maps/罢免/高雄市_韓國瑜2018_vs_罷免同意_村里級.png
  * maps/罢免/高雄市_韓國瑜2018_vs_罷免同意_鄉鎮級.png

執行：
    py Draw_Kaohsiung_HanVsRecall.py
"""
import math
import os
import sys
import time

import pandas as pd
import geopandas as gpd
from PIL import Image

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)              # ...\KaohsiungMayorlElections

# ---- 重用 2026 村里地圖繪製管線（不修改原檔）----
_REF_DIRS = [
    r"D:\Windows\TaiwanElection\Mayors\2026NineInOne\script",
    r"D:\Windows\TaiwanElection\Precident\2024Precident\scripts",
]
for _p in _REF_DIRS:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import Draw_2026_Village_VoteRate_Map as dvm      # 村里圖繪製（render_county）
nat = dvm.nat                                      # President2024_Common
n4 = dvm.n4                                        # Draw_North4_President_2024
cm = dvm.cm                                        # Draw_2026_County_VoteRate_Map

# ===================== 路徑 / 設定 =====================
SHP_PATH = (r"D:\Windows\Documents\村里界歷史圖資_111"
            r"\村里界歷史圖資_111\VILLAGE_MOI_1111118.shp")
HAN_XLSX = os.path.join(PROJECT_DIR, "2018高雄市長_村里得票.xlsx")
RECALL_XLS = os.path.join(PROJECT_DIR, "高雄市长罢免案.xls")

CITY = "高雄市"
HAN_SHEET = "村里層級明細"
HAN_COL_PREFIX = "韓國瑜"
RECALL_SHEET = 0

BLUE_NAME = "韓國瑜"
GREEN_NAME = "同意罷免"
KMT = "中國國民黨"
DPP = "民主進步黨"

OUT_DIR = os.path.join(PROJECT_DIR, "maps", "罢免")
OUT_VILLAGE = os.path.join(OUT_DIR,
                           "高雄市_韓國瑜2018_vs_罷免同意_村里級.png")
OUT_TOWN = os.path.join(OUT_DIR,
                        "高雄市_韓國瑜2018_vs_罷免同意_鄉鎮級.png")

# 資料用字 → 111 村里界用字（僅影響村里名比對）
VILL_FIX = {"內豐": "內豊"}   # 內門區 內豐里 ↔ 圖資 內豊里

TARGET_CRS = "EPSG:3826"


# ===================== 工具 =====================
def _num(v):
    """'1,234' / 1234 / nan → float（無效→0）。"""
    if pd.isna(v):
        return 0.0
    s = str(v).strip().replace(",", "").replace("\u00a0", "")
    if s.lower() in ("", "nan", "none"):
        return 0.0
    try:
        return float(s)
    except ValueError:
        return 0.0


def _key(town_raw, vill_raw):
    """(鄉鎮, 村里) 原始字串 → (county, town, vill)，使用 nat 正規化與圖資對齊。"""
    town = nat.normalize_text(town_raw)
    if town.startswith(CITY):
        town = town[len(CITY):]
    vill = nat.normalize_text(vill_raw)
    if not town or not vill:
        return None
    if "總計" in town or "總計" in vill:
        return None
    town_core = nat.strip_town_suffix(town)
    vill_core = nat.strip_village_suffix(vill)
    for a, b in VILL_FIX.items():
        vill_core = vill_core.replace(a, b)
    if not town_core or not vill_core:
        return None
    return (nat.normalize_text(CITY), town_core, vill_core)


def election_result(b, g):
    """兩候選人模型：回傳 render_county 需要的 vals dict。"""
    total = b + g
    if total <= 0:
        return None
    if b > g:
        party, rate = KMT, b / total * 100.0
    elif g > b:
        party, rate = DPP, g / total * 100.0
    else:                                   # 同票：號次小者（藍）為領先者
        party, rate = KMT, 50.0
    return {
        "party": party,
        "rate": rate,
        "tie": b == g,
        "p2": DPP if party == KMT else KMT,
        "n2": GREEN_NAME if party == KMT else BLUE_NAME,
        "v1": b if party == KMT else g,
        "v2": g if party == KMT else b,
    }


# ===================== 讀 2018 韓國瑜村里得票 =====================
def load_han_votes():
    df = pd.read_excel(HAN_XLSX, sheet_name=HAN_SHEET)
    df.columns = [str(c) for c in df.columns]
    han_col = next((c for c in df.columns
                    if c.startswith(HAN_COL_PREFIX) and c.endswith("_得票數")), None)
    if han_col is None:
        raise ValueError(f"{HAN_XLSX} 找不到「{HAN_COL_PREFIX}…_得票數」欄位")
    if "鄉鎮市區" not in df.columns or "村里" not in df.columns:
        raise ValueError(f"{HAN_XLSX} 缺少「鄉鎮市區」或「村里」欄位")

    out = {}
    for _, r in df.iterrows():
        k = _key(r["鄉鎮市區"], r["村里"])
        if k is None:
            continue
        out[k] = _num(r[han_col])
    print(f"  2018 韓國瑜村里得票：{len(out)} 筆（欄位 {han_col}）")
    return out


# ===================== 讀 2020 罷免案同意票 =====================
def load_recall_votes():
    """原始 xls 為鄉鎮合併儲存格：行政區別只在該鄉鎮第一列出現 → 向下填補。"""
    df = pd.read_excel(RECALL_XLS, sheet_name=RECALL_SHEET, header=0)
    if df.shape[1] < 3:
        raise ValueError(f"{RECALL_XLS} 欄位不足")
    df = df.iloc[:, :3].copy()
    df.columns = ["行政區別", "里別", "同意罷免票數"]
    df["行政區別"] = df["行政區別"].ffill()

    out = {}
    for _, r in df.iterrows():
        town_raw, vill_raw = r["行政區別"], r["里別"]
        town_s = "" if pd.isna(town_raw) else str(town_raw).strip()
        vill_s = "" if pd.isna(vill_raw) else str(vill_raw).strip()
        if town_s in ("", "行政區別") or vill_s in ("", "里別", "nan", "None"):
            continue
        if "總" in town_s or "總" in vill_s:
            continue
        k = _key(town_raw, vill_raw)
        if k is None:
            continue
        out[k] = _num(r["同意罷免票數"])
    print(f"  2020 罷免同意村里票：{len(out)} 筆")
    return out


# ===================== 組成「兩候選人選舉」資料 =====================
def build_election_data(han, recall):
    """回傳 (vill_rates, vill_votes, vote_by_town, town_vals, candidates)。"""
    vill_rates, vill_votes = {}, {}
    town_b, town_g = {}, {}
    missing = []

    for key in sorted(set(han) | set(recall)):
        b, g = han.get(key), recall.get(key)
        if b is None or g is None:
            missing.append((key, b, g))
        b, g = b or 0.0, g or 0.0
        vals = election_result(b, g)
        if vals is None:
            continue
        vill_rates[key] = vals
        vill_votes[key] = {BLUE_NAME: b, GREEN_NAME: g}
        tk = (key[0], key[1])
        town_b[tk] = town_b.get(tk, 0.0) + b
        town_g[tk] = town_g.get(tk, 0.0) + g

    # render_county 需要的「同鄉鎮候選村里清單」
    vote_by_town = {}
    for (c, t, v), vals in vill_rates.items():
        vote_by_town.setdefault((c, t), []).append((v, vals))

    town_vals = {}
    for tk in sorted(set(town_b) | set(town_g)):
        vals = election_result(town_b.get(tk, 0.0), town_g.get(tk, 0.0))
        if vals is not None:
            town_vals[tk] = vals

    if missing:
        print(f"  ⚠️ 只有單邊資料的村里 {len(missing)} 筆（缺邊以 0 計）：")
        for (c, t, v), b, g in missing:
            print(f"    - {t}｜{v}｜韓國瑜={b}｜同意罷免={g}")

    return vill_rates, vill_votes, vote_by_town, town_vals, [BLUE_NAME, GREEN_NAME]


# ===================== 讀底圖（同 Draw_2026_Village_VoteRate_Map.main） =====================
def load_shp():
    g = gpd.read_file(SHP_PATH, encoding="UTF-8")
    if g.crs is None:
        g.crs = "EPSG:4326"
    g = g.to_crs(TARGET_CRS)
    g = g[g["COUNTYNAME"].notna()].copy()
    g = g[~g.geometry.isna() & ~g.geometry.is_empty].copy()
    g["geometry"] = g.geometry.buffer(0)
    g["COUNTYNAME"] = g["COUNTYNAME"].astype(str).str.strip()
    g["TOWNNAME"] = g["TOWNNAME"].astype(str).str.strip()
    g = g[~g["TOWNNAME"].isin(["", "nan", "None"])].copy()
    g = g[~g.geometry.isna() & ~g.geometry.is_empty].copy()
    return g.reset_index(drop=True)


# ===================== 鄉鎮級繪製 =====================
def render_town_map(county, gdf_all, town_vals, out_png):
    """鄉鎮市區級：同一套 nat／n4 線稿＋洪水填充，填色單元改為鄉鎮。"""
    t0 = time.time()
    print(f"\n---- {county} 鄉鎮級 ----")
    gdf = gdf_all.copy()
    gdf["county_core"] = gdf["COUNTYNAME"].apply(nat.normalize_text)
    gdf["town_core"] = gdf["TOWNNAME"].apply(nat.strip_town_suffix)
    county_core = nat.normalize_text(county)

    # 色系：本縣市會出現的領先政黨 ∪ 平票次高政黨
    parties = set()
    for (c, t), v in town_vals.items():
        if c != county_core:
            continue
        parties.add(v["party"])
        if v["tie"]:
            parties.add(v["p2"])
    scheme = cm.assign_schemes(parties)
    stops_all = {k: list(zip(cm.LEVELS, colors)) for k, colors in cm.RAMPS.items()}

    fills, ties = [], []
    for i in range(len(gdf)):
        key = (county_core, gdf["town_core"].iat[i])
        v = town_vals.get(key)
        if not v:
            fills.append(nat.NO_DATA_COLOR)
            ties.append(None)
            continue
        base = nat.get_color_by_value(float(v["rate"]),
                                      stops_all[scheme[v["party"]]])
        base = base or nat.NO_DATA_COLOR
        fills.append(base)
        th = None
        if v["tie"]:
            hx = nat.get_color_by_value(float(v["rate"]),
                                        stops_all[scheme[v["p2"]]])
            if hx is None or dvm._rgb_dist(hx, base) < dvm.TIE_MIN_CONTRAST:
                hx = dvm._contrast_gray(base)
            th = hx
        ties.append(th)
    gdf["fill_hex"] = fills
    gdf["tie_hex"] = ties

    records = gdf[["COUNTYNAME", "TOWNNAME", "geometry",
                   "fill_hex", "tie_hex"]].dissolve(
        by=["COUNTYNAME", "TOWNNAME"]).reset_index()
    records = n4.remove_ring_slits(records)
    records = n4.clean_tiny_holes(records)

    minx, miny, maxx, maxy = records.total_bounds
    pad_x = dvm.PAD_FRAC * (maxx - minx)
    pad_y = dvm.PAD_FRAC * (maxy - miny)
    minx, maxx = minx - pad_x, maxx + pad_x
    miny, maxy = miny - pad_y, maxy + pad_y
    geo_w, geo_h = maxx - minx, maxy - miny
    scale = max(geo_w / dvm.MAX_PX, geo_h / dvm.MAX_PX, dvm.METERS_PER_PIXEL)
    w_px = int(math.ceil(geo_w / scale))
    h_px = int(math.ceil(geo_h / scale))
    sx, sy = w_px / geo_w, h_px / geo_h
    print(f"  1px={geo_w / w_px:.1f}m，{w_px}×{h_px}px，鄉鎮 {len(records)}")

    town_layer = n4.render_line_layer(
        records, w_px, h_px, minx, maxx, miny, maxy,
        dvm.LINE_TOWNSHIP_PX, dvm.LINE_OUTER_PX, nat.DPI, dvm.THRESHOLD_VAL)

    arr, ncomp, comp = nat.flood_fill_layer(
        records, town_layer, w_px, h_px, minx, maxy, sx, sy)
    n_tie = int(records["tie_hex"].notna().sum())
    if n_tie:
        nat.apply_tie_stripes(arr, records, w_px, h_px, minx, maxy, sx, sy,
                              lines_mask=town_layer, stripe_px=dvm.TIE_STRIPE_PX)
    arr[town_layer] = 0

    _n, _bad = nat.check_region_single_color(arr, ncomp, comp)
    print(f"  非線區域 {ncomp - 1} 塊｜非單色 {_bad} 塊｜平票鄉鎮 {n_tie}")
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    Image.fromarray(arr, mode="RGB").save(out_png)
    del arr, comp
    print(f"  輸出: {out_png}（耗時 {time.time() - t0:.0f}s）")


# ===================== 主程式 =====================
def main():
    t0 = time.time()
    print("=" * 64)
    print("  高雄市：韓國瑜 2018 得票 vs 2020 罷免同意票（村里／鄉鎮地圖）")
    print("  繪圖管線：Draw_2026_Village_VoteRate_Map.render_county")
    print("=" * 64)
    for p in (SHP_PATH, HAN_XLSX, RECALL_XLS):
        if not os.path.exists(p):
            raise FileNotFoundError("找不到檔案：" + p)

    han = load_han_votes()
    recall = load_recall_votes()
    vill_rates, vill_votes, vote_by_town, town_vals, candidates = \
        build_election_data(han, recall)
    print(f"  村里合併後：{len(vill_rates)} 筆；鄉鎮合併後：{len(town_vals)} 筆")
    print(f"  陣營：{BLUE_NAME}→{KMT}（藍）／{GREEN_NAME}→{DPP}（綠）")

    gdf_all = load_shp()
    print(f"  底圖：{os.path.basename(SHP_PATH)}")

    # ---- 高雄市村里底圖前置：無村里名留白＋軍事用地併回＋離島碎塊清理 ----
    county = CITY
    sub = gdf_all[gdf_all["COUNTYNAME"].apply(nat.normalize_text)
                  == nat.normalize_text(county)].copy()
    sub, prep = dvm.prepare_county_base(sub, county)
    sub = n4.strip_far_parts(sub,
                             max_dist_nameless=dvm.REMOTE_MAX_DIST_M,
                             max_dist_named=dvm.NAMED_MAX_DIST_M)
    sub = sub[sub.geometry.notna() & ~sub.geometry.is_empty].reset_index(drop=True)
    print(f"  村里圖斑：{len(sub)}")

    # ---- 對位稽核 ----
    shp_keys = set()
    for r in sub.itertuples():
        vv = nat.strip_village_suffix(r.VILLNAME)
        if vv:
            shp_keys.add((nat.normalize_text(county),
                          nat.strip_town_suffix(r.TOWNNAME), vv))
    data_keys = set(vill_rates)
    print(f"  對位：底圖村里 {len(shp_keys)}｜資料命中 "
          f"{len(data_keys & shp_keys)}｜底圖無資料 {len(shp_keys - data_keys)}（留白）")
    no_poly = sorted(data_keys - shp_keys)
    if no_poly:
        print(f"  ⚠️ 資料有票、但底圖無此村里圖斑 {len(no_poly)} 筆（無法上圖）：")
        for c, t, v in no_poly:
            print(f"    - {t}｜{v}")

    # ---- 村里圖：直接呼叫 Draw_2026_Village_VoteRate_Map.render_county ----
    report_lines = []
    dvm.render_county(county, sub, vill_rates, vote_by_town,
                      OUT_VILLAGE, report_lines, prep=prep)

    # ---- 鄉鎮圖：同一組線稿／填色函式，填色單元改為鄉鎮 ----
    render_town_map(county, sub, town_vals, OUT_TOWN)

    print(f"\n  總耗時 {time.time() - t0:.1f}s")
    print("==== 完成 ====")


if __name__ == "__main__":
    main()
