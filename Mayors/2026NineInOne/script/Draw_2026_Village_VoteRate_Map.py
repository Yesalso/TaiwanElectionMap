# -*- coding: utf-8 -*-
"""
2026 九合一選舉（縣市長）—— 各縣市「村（里）領先候選人得票比例」地圖
================================================================
繪圖方式：沿用 Precident/2024Precident/scripts 的村里地圖程式碼
    （Draw_North4_President_2024.py + President2024_Common.py），
    繪圖邏輯本身不動，只把「得票資料來源」換成 2026 計票結果：
      ① 村里界 1px（Bresenham 直繪 → thin 中心線）
      ② 區界 3px + 縣市界/海岸線 5px（matplotlib + 閾值二值化）
      ③ 填色＝油漆桶／洪水填充（線稿為堤壩，每塊 4-連通區域整塊單色）

得票資料來源：Mayors/2026NineInOne/data/計票/<縣市>/縣表3-1-*.xls
    經 Aggregate_2026_Village_Votes.py 彙總為各村（里）得票表：
    data/村里彙總/2026縣市長選舉_村里得票彙總.xlsx（工作表「村里彙總」）
    ※ 無黨籍候選人**不合併**：多位無黨籍時只取得票最高的一位參與對比，
      領先者＝單一候選人得票數最大者；得票率＝領先者票數÷全村有效票
    ※ 中選會 xls 以私用區（PUA）字碼表示罕見字（磘廍曹壳塭那檨），
      讀取時還原為正字，與 SHP 的「[磘]」括號佔位寫法對齊後精確匹配
    ※ 平票（第 1、2 名得票數完全相等）：填底色＝領先者（票數相同→號次小者），
      45° 對角斜線紋＝第 2 名政黨色；若第 2 名與領先者同黨、或兩色對比不足
      （RGB 距離 < TIE_MIN_CONTRAST，例如兩色都極淡），斜紋會隱形，
      改畫與底色明暗相反的**灰階斜紋**。第 2 名政黨由各「<姓名>（<政黨>）_得票數」
      欄即時回推（彙總表「平票」欄只給是/否，不含次高者政黨）
    ※ 候選人政黨覆寫：彙總表把候選人政黨一律記為「無黨籍」，但實際政黨另有
      歸屬者（花蓮縣 魏嘉賢＝無黨團結聯盟）可在 CAND_PARTY_OVERRIDE 指定，
      改走該黨色階（無黨團結聯盟＝紫色系），避免與同縣其他無黨籍村里同色

村里界圖資：115 年版 NLSC 村里界（1150817，coastOSM WGS84 版，與 2026 選舉同年度）
    SHP&JSON/coast115_osm/out/115/VILLAGE_NLSC_1150817_coastOSM_wgs84.shp
政黨配色：沿用 Draw_2026_County_VoteRate_Map.py 的 RAMPS
    （35% 起每 5% 一階；領先者政黨→色系、領先得票率→深淺；無資料→純白）

無村里名圖斑（港區水域／機場／軍港／海埔新生地）＝沿用 2022 版
Draw_CountyMayor_2022.py 的做法：
    * DROP_NAN_COUNTIES 列出的縣市，其「無村里名」圖斑**整筆不畫**——不進線稿、
      不進填色、也不算進縣市外框，該處直接與畫布留白連成一片（舊做法是把它當
      白色陸地畫出來，於是高雄港、台中港出現一圈被黑線圍住的白色破洞）。
    * 兩塊「未編定村里」軍事用地是本專案的特殊設計（見 MILITARY_VILLAGE_REATTACH）：
      清泉崗 66000120S02、岡山 64000190S01 按 VILLCODE 併回清水區／岡山區、
      當一般村里處理，不隨其他無村里名圖斑一起剔除；中選會不對軍事用地開票
      → 圖上仍留白，但界線回歸正常的村里畫法。
    * 台中港區兩筆（見 HARBOR_INHERIT_VILL）2026-12-05 改為「畫出來」：補上
      「空間最近村里」當代理村里名 → 走正常匹配拿該村里的政黨與得票率 →
      港區圖斑畫出界線並填成與所屬村里完全相同的顏色；仍 dissolve 回梧棲區／
      龍井區，不增加鄉鎮數。 Derived：梧棲港→草湳里、龍井港→麗水里。
    * 未列入 DROP_NAN_COUNTIES 的縣市（河川地、島礁等）照舊當白區畫。

輸出（每縣市一張純地圖，不畫標題圖例）：
    Mayors/2026NineInOne/map/village/2026縣市長選舉_村里得票率_臺北市.png …（22 縣市）
    Mayors/2026NineInOne/map/village/無資料與未匹配村里_彙總.md（稽核報告）

執行：
    py Draw_2026_Village_VoteRate_Map.py
"""
import os
import re
import sys
import math
import time
import warnings

import numpy as np
import pandas as pd
import geopandas as gpd
from shapely import affinity
from shapely.ops import unary_union
from PIL import Image
from skimage.morphology import thin
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import cv2

Image.MAX_IMAGE_PIXELS = None
warnings.filterwarnings("ignore")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)                       # ...\2026NineInOne

# ---- 共用村里地圖程式碼（2024 總統村里圖；不修改）----
_PREC_SCRIPTS = r"D:\Windows\TaiwanElection\Precident\2024Precident\scripts"
for _p in (_PREC_SCRIPTS, SCRIPT_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import President2024_Common as nat          # 匹配／洪水填充／自檢共用模組
import Draw_North4_President_2024 as n4     # 線稿工具／圖資清理
import Draw_2026_County_VoteRate_Map as cm  # 2026 政黨色階

# ===================== 路徑 =====================
SHP_PATH = r"D:\Windows\TaiwanElection\SHP&JSON\coast115_osm\out\115\VILLAGE_NLSC_1150817_coastOSM_wgs84.shp"
VOTE_XLSX = os.path.join(PROJECT_DIR, "data", "村里彙總",
                         "2026縣市長選舉_村里得票彙總.xlsx")
OUT_DIR = os.path.join(PROJECT_DIR, "map", "village")
MISSING_MD = os.path.join(OUT_DIR, "無資料與未匹配村里_彙總.md")

TARGET_CRS = "EPSG:3826"
ENCODING = "utf-8"

# ---- 版面（沿用 2024 分區村里圖參數）----
METERS_PER_PIXEL = 20.0
MAX_PX = 12000
PAD_FRAC = 0.008
LINE_VILLAGE_PX = 1
LINE_TOWNSHIP_PX = 3
LINE_OUTER_PX = 5
THRESHOLD_VAL = 40
HOLE_MIN_AREA_M2 = 10000.0

# ---- 離島／碎塊清理（縣市版門檻）----
REMOTE_MAX_DIST_M = 2000.0      # 無村里名者：距縣市主島 >2km 剔除（港區水域留、外海雜斑刪）
NAMED_MAX_DIST_M = 120000.0     # 有村里名者：距主島 >120km 剔除
#   保留：蘭嶼（90km）、烏坵（約105km）、龜山島（9km）、澎湖諸島、東引（23km）；
#   剔除：115 年版圖資誤差碎塊（宜蘭大溪里外海 166~276km 等）

# ---- 「無村里名」圖斑（港區水域、機場、軍港、海埔新生地）----
# 沿用 2022 版 Draw_CountyMayor_2022.py：清單內縣市的「無村里名」圖斑整筆不畫。
# 這些圖斑沒有村里名 → 中選會當然沒有票，但把它當「白色陸地」畫出來，會在高雄港、
# 台中港、基隆港留下一圈被 3px／5px 黑線圍住的白色破洞（且破洞和白畫布同色，
# 看起來像地圖缺塊）。整筆剔除後，港區水域直接與畫布留白連成一片，
# 海岸線沿「真正的陸地」走，與 2022 版圖面一致。
DROP_NAN_COUNTIES = ["基隆市", "臺中市", "雲林縣", "高雄市"]
# 例外：兩塊「未編定村里」軍事用地按 VILLCODE 併回（本專案特殊設計，同
# Draw_CountyMayor_2026.py／Draw_Taiwan_NineInOne_2026_Village.py）：
# 村里圖視為所屬鄉鎮的一般村里 → 不被 DROP_NAN_COUNTIES 剔除、
# 界線照正常村里畫法；中選會不對軍事用地開票 → 該塊仍留白。
MILITARY_VILLAGE_REATTACH = {
    "66000120S02": ("臺中市", "清水區", "清泉崗軍事基地"),
    "64000190S01": ("高雄市", "岡山區", "軍事用地"),
}

# 台中港區「畫出來＋顏色繼承所屬村里」（2026-12-05 使用者要求）：
#   這兩筆「未編定村里」圖斑不在中選會開票 → 本身無得票資料可匹配；
#   做法是補一個「空間最近村里」當代理村里名，讓既有 fuzzy_lookup 命中該村里
#   的得票列 → 填色與該村里完全相同；界線照村里畫法畫出（不再整筆剔除）。
#   鍵＝SHP VILLCODE；值＝(縣市, 鄉鎮, 代理村里名)。
#   代理村里取「同鄉鎮內幾何距離最近、有村里名」的圖斑（見 prepare_county_base）：
#     66000140S01 梧棲港區 → 草湳里（最近約 454m）
#     66000250S01 龍井港區 → 麗水里（最近約 0.1m）
#   兩者 dissolve 後仍屬原鄉鎮，不增加村里／鄉鎮數。
HARBOR_INHERIT_VILL = {
    "66000140S01": ("臺中市", "梧棲區", "草湳里"),
    "66000250S01": ("臺中市", "龍井區", "麗水里"),
}

# ---- 罕見字對齊（nat 共用模組會把「欍」併到「春」，此處先改寫為「瓊」以免
#      與真正的春埔村撞鍵：SHP [欍]埔村 ↔ 得票資料 瓊埔村）----
EXTRA_CHAR_MAP = str.maketrans({"欍": "瓊"})

DPI = nat.DPI

# ---- 離島附圖框（沿用 Draw_Taiwan_AtLarge_2008_County.py 版面處理）----
# INSET_TOWNS：整鄉入框（烏坵鄉——距金門本島 113km）；
# INSET_FAR_SPLIT：鄉內僅「距本鄉最大圖斑 > 門檻」的遠端碎塊入框，
#   本島及周邊真實島嶼（烈嶼、大膽、猛虎嶼、復興嶼…）仍按真實地理位置排布。
# 框由上往下嵌於主圖右側空帶：倍率上限 1.6×（同 2008 縣市版）、
# 外框 2px 黑線、框內淨空 250m。
INSET_TOWNS = {"金門縣": ["烏坵", "烈嶼"]}
INSET_FAR_SPLIT = {"金門縣": {"烈嶼": 15000.0}}
INSET_ZOOM_MAX = 1.6
INSET_BOX_LINE_PX = 2
INSET_BOX_PAD_M = 250.0

# ---- 資料政黨 → 圖例政黨名 ----
PARTY_ALIAS = {
    "無": "無黨籍及未經政黨推薦",
    "無黨籍": "無黨籍及未經政黨推薦",
    "臺灣民眾黨": "台灣民眾黨",
    "台聯黨": "台灣團結聯盟",
}

# ---- 中選會 PUA 字碼 → 正字（對齊 SHP「[X]」括號佔位寫法）----
PUA_MAP = {
    "\ue000": "那",     # 臺南新化 那拔里
    "\ue001": "曹",     # 坪林/龍崎 石曹里
    "\ue006": "塭",     # 臺南安南 塭南里/公塭里
    "\ue007": "壳",     # 臺中大安 龜壳里
    "\ue008": "磘",     # 灰磘/瓦磘/磚磘
    "\ue02d": "廍",     # 廍子/廍下/蔗廍/南廍
    "\ue012": "檨",     # 臺南西港 檨林里
}

# ---- 平票（第 1、2 名得票數完全相等）----
# 與 Aggregate_2026_Village_Votes.py 同口徑：票數相同 → 號次小者為領先者
TIE_EPS = 1e-9
TIE_STRIPE_PX = 5                       # 45° 斜線紋寬度（px）；1px=20m → 5px=100m
# 斜紋顏色對比下限（RGB 歐氏距離）：低於此值（同黨、同配色、或兩色都極淡）
# 斜紋會看不見 → 改用與底色明暗相反的灰階
TIE_MIN_CONTRAST = 60
TIE_GRAY_ON_LIGHT = "#5A5A5A"           # 底色偏亮 → 深灰斜紋
TIE_GRAY_ON_DARK = "#C8C8C8"            # 底色偏暗 → 淺灰斜紋

# ---- 候選人政黨覆寫（彙總表只記「無黨籍」，實際政黨另有歸屬）----
#   花蓮縣 魏嘉賢 → 無黨團結聯盟：另給紫色系色階。
#   花蓮 178 村里中魏嘉賢領先 16 個、張峻領先 72 個，兩人原本同屬「無黨籍」
#   同一灰階，圖上無法區分；覆寫後魏嘉賢＝紫、張峻＝灰，可一眼分辨。
#   鍵＝(縣市（正規化後）, 候選人姓名)；只影響該候選人所屬政黨的配色。
CAND_PARTY_OVERRIDE = {
    ("花蓮縣", "魏嘉賢"): "無黨團結聯盟",
}

# 無黨團結聯盟 色階（結構同 cm.RAMPS：35% 起每 5% 一階，共 12 階；紫色系）
NPSU_RAMP = [
    "#F0E6FF", "#DDC7FF", "#C9A8FF", "#B588FA", "#A06BEA", "#8A52D2",
    "#7440B4", "#5C2F91", "#47226F", "#331750", "#230E36", "#150820",
]

# 註冊到共用色階表（僅擴充本行程記憶體中的 cm 模組，不改原檔）
cm.RAMPS.setdefault("無黨團結聯盟", NPSU_RAMP)
cm.PARTY_SCHEME.setdefault("無黨團結聯盟", "無黨團結聯盟")


def _party_of(county_core, name, party):
    """套用候選人政黨覆寫；無覆寫則原樣回傳。"""
    return CAND_PARTY_OVERRIDE.get((county_core, str(name).strip()), party)


def _hex2rgb(hx):
    h = hx.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _rgb_dist(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(_hex2rgb(a), _hex2rgb(b))))


def _contrast_gray(base_hex):
    """與底色明暗相反的灰階（亮底→深灰、暗底→淺灰）。"""
    r, g, b = _hex2rgb(base_hex)
    return TIE_GRAY_ON_LIGHT if (0.299 * r + 0.587 * g + 0.114 * b) >= 128 \
        else TIE_GRAY_ON_DARK


# ===================== 讀取村里彙總（資料對應層） =====================
def load_village_results():
    """讀村里彙總 Excel → (vote_dict, vote_by_town, n_rows)。

    vote_dict : (county_core, town_core, vill_core) -> dict(
                    party, rate, tie, p2, n2, v1, v2)
                party＝領先者政黨；rate＝領先得票率(%)；
                tie＝第 1、2 名得票數是否完全相等；p2/n2＝次高者政黨／姓名；
                v1/v2＝第 1、2 名得票數（稽核報告用）
    村里名中的 PUA 字碼先還原為正字，再交 nat.normalize_text 正規化，
    與 SHP 側「[磘]」→ 去括號後同鍵精確匹配。
    """
    df = pd.read_excel(VOTE_XLSX, sheet_name="村里彙總", dtype=str)
    df.columns = [str(c) for c in df.columns]
    need = ["縣市", "鄉鎮市區", "村里", "領先者政黨", "領先得票率(%)"]
    miss = [c for c in need if c not in df.columns]
    if miss:
        raise ValueError(f"{os.path.basename(VOTE_XLSX)} 缺少欄位：{miss}")

    # 各候選人得票數欄「<姓名>（<政黨>）_得票數」→ 供平票時取名次 2 的政黨
    cand_cols = []                      # [(欄名, 姓名, 政黨)]
    for c in df.columns:
        m = re.match(r"^(.+?)（(.+?)）_得票數$", c)
        if m:
            p = PARTY_ALIAS.get(m.group(2).strip(), m.group(2).strip())
            cand_cols.append((c, m.group(1).strip(), p))

    by_key, by_town = {}, {}
    n_rows = 0
    for _, r in df.iterrows():
        county = nat.normalize_text(r.get("縣市"))
        town = nat.strip_town_suffix(r.get("鄉鎮市區"))
        vill_raw = nat.normalize_text(
            str(r.get("村里")).translate(str.maketrans(PUA_MAP)).translate(EXTRA_CHAR_MAP))
        if not county or not town or not vill_raw:
            continue
        party = str(r.get("領先者政黨")).strip()
        party = PARTY_ALIAS.get(party, party)
        lead_name = str(r.get("領先者")).strip()
        party = _party_of(county, lead_name, party)      # 候選人政黨覆寫（魏嘉賢等）
        try:
            rate = float(str(r.get("領先得票率(%)")).replace("%", ""))
        except (TypeError, ValueError):
            continue

        # ---- 平票判定：取本列（本縣市）各候選人得票數 ----
        votes = []
        for col, nm, p in cand_cols:
            v = pd.to_numeric(str(r.get(col)).replace(",", ""), errors="coerce")
            if pd.notna(v):
                votes.append((float(v), nm, _party_of(county, nm, p)))
        votes.sort(key=lambda z: -z[0])         # 穩定排序：同票時維持欄序＝號次
        tie, p2, n2, v1, v2 = False, "", "", 0.0, 0.0
        if votes:
            first = next((x for x in votes if x[1] == lead_name), votes[0])
            v1 = first[0]
            others = [x for x in votes if x is not first]
            if others:
                v2, n2, p2 = others[0]
                tie = abs(v1 - v2) < TIE_EPS

        vals = {"party": party, "rate": rate, "tie": tie,
                "p2": p2, "n2": n2, "v1": v1, "v2": v2}
        for part in re.split(r"[、，,]", vill_raw):
            core = nat.strip_village_suffix(part.strip())
            if not core:
                continue
            key = (county, town, core)
            if key in by_key:
                continue
            by_key[key] = vals
            by_town.setdefault((county, town), []).append((core, vals))
            n_rows += 1
    return by_key, by_town, n_rows


# ===================== 底圖前置：無村里名圖斑 / 軍事用地 =====================
def prepare_county_base(sub, county):
    """套用「無村里名圖斑」規則（沿用 2022 版 Draw_CountyMayor_2022.py）。

    ① 軍事用地先按 VILLCODE「改當一般村里」（本專案特殊設計）：補上村里名、
       掛回實際鄉鎮，使其不被剔除、界線照正常村里畫（中選會不開票 → 仍留白）。
    ② 台中港區兩筆按 HARBOR_INHERIT_VILL：補「空間最近村里」當代理村里名
       （同鄉鎮內幾何距離最近、有村里名者；距離取最近圖斑），使其不被剔除、
       界線照村里畫法畫出；匹配的得票資料即該村里 → 填色與所屬村里完全相同。
    ③ DROP_NAN_COUNTIES 內的縣市：其餘「無村里名」圖斑（港區水域、機場、軍港、
       海埔新生地）整筆剔除 → 不進線稿、不進填色、不算進縣市外框。

    回傳 (gdf, prep)；prep = {"dropped": [(鄉鎮, VILLCODE, km²)…],
                              "mil": [(VILLCODE, 縣市, 鄉鎮, 村里名, km²)…],
                              "harbor": [(VILLCODE, 縣市, 鄉鎮, 代理村里, 距離m, km²)…]}
    供 console 與稽核報告列示。
    """
    gdf = sub.copy()
    gdf["VILLCODE"] = gdf["VILLCODE"].fillna("").astype(str).str.strip()

    mil = []
    for code, (ct, tw, vn) in MILITARY_VILLAGE_REATTACH.items():
        m = gdf["VILLCODE"] == code
        if not m.any():
            continue
        gdf.loc[m, "COUNTYNAME"] = ct
        gdf.loc[m, "TOWNNAME"] = tw
        gdf.loc[m, "VILLNAME"] = vn
        mil.append((code, ct, tw, vn, float(gdf.loc[m].geometry.area.sum()) / 1e6))

    # ---- 台中港區：補代理村里名（空間最近），畫出來並繼承該村里顏色 ----
    harbor = []
    named_mask = ~gdf["VILLNAME"].fillna("").astype(str).str.strip().isin(
        ["", "nan", "None"])
    for code, (ct, tw, fallback_vn) in HARBOR_INHERIT_VILL.items():
        m = gdf["VILLCODE"] == code
        if not m.any():
            continue
        harbor_geom = gdf.loc[m, "geometry"].iloc[0]
        # 候選：同縣市、同鄉鎮、有村里名、非軍事用地、非其他港區圖斑
        cand = gdf[named_mask
                   & (gdf["COUNTYNAME"] == ct)
                   & (gdf["TOWNNAME"] == tw)
                   & (~gdf["VILLCODE"].isin(MILITARY_VILLAGE_REATTACH))
                   & (~gdf["VILLCODE"].isin(HARBOR_INHERIT_VILL))]
        if cand.empty:
            # 降級：同鄉鎮找不到有村里名圖斑 → 用設定檔的預設代理村里
            proxy_vn, dist_m = fallback_vn, float("nan")
        else:
            dist = cand.geometry.distance(harbor_geom)
            j = dist.idxmin()
            proxy_vn = str(cand.loc[j, "VILLNAME"]).strip()
            dist_m = float(dist.loc[j])
        gdf.loc[m, "COUNTYNAME"] = ct
        gdf.loc[m, "TOWNNAME"] = tw
        gdf.loc[m, "VILLNAME"] = proxy_vn
        harbor.append((code, ct, tw, proxy_vn, dist_m,
                       float(gdf.loc[m].geometry.area.sum()) / 1e6))

    dropped = []
    drop_names = {nat.normalize_text(c) for c in DROP_NAN_COUNTIES}
    if nat.normalize_text(county) in drop_names:
        vv = gdf["VILLNAME"].fillna("").astype(str).str.strip()
        nameless = vv.isin(["", "nan", "None"])
        keep_mil = gdf["VILLCODE"].isin(MILITARY_VILLAGE_REATTACH)
        keep_harbor = gdf["VILLCODE"].isin(HARBOR_INHERIT_VILL)
        m_drop = nameless & ~keep_mil & ~keep_harbor
        if m_drop.any():
            for _, r in gdf[m_drop].iterrows():
                dropped.append((str(r["TOWNNAME"]).strip(), str(r["VILLCODE"]),
                                float(r.geometry.area) / 1e6))
            gdf = gdf[~m_drop].copy()

    return gdf.reset_index(drop=True), {"dropped": dropped, "mil": mil,
                                        "harbor": harbor}


# ===================== 單一縣市繪製（沿用 2024 村里圖流程） =====================
def render_county(county, gdf_all, vote_dict, vote_by_town,
                  out_png, report_lines, prep=None):
    t0 = time.time()
    print(f"\n---- {county} ----")
    prep = prep or {"dropped": [], "mil": [], "harbor": []}

    # ---------- 匹配 + 填色 ----------
    gdf = gdf_all.copy()
    gdf["county_core"] = gdf["COUNTYNAME"].apply(nat.normalize_text)
    gdf["town_core"] = gdf["TOWNNAME"].apply(nat.strip_town_suffix)
    gdf["vill_core"] = gdf["VILLNAME"].apply(
        lambda s: nat.strip_village_suffix(str(s).translate(EXTRA_CHAR_MAP)))

    def process_row(r):
        matched, vals, mt = nat.fuzzy_lookup(
            r["county_core"], r["town_core"], r["vill_core"],
            vote_dict, vote_by_town)
        if vals is None:
            return pd.Series([None, None, False, "", "", 0.0, 0.0, "none", ""])
        return pd.Series([vals["party"], vals["rate"], bool(vals["tie"]),
                          vals["p2"], vals["n2"], vals["v1"], vals["v2"],
                          mt, matched])

    VCOLS = ["lead_party", "lead_rate", "is_tie", "p2_party", "p2_name",
             "v1", "v2", "match_type", "matched_vill"]
    gdf[VCOLS] = gdf.apply(process_row, axis=1)
    has_data = gdf["lead_party"].notna()
    exact_cnt = int((gdf["match_type"] == "exact").sum())
    fuzzy_cnt = int(gdf["match_type"].astype(str)
                    .str.startswith("fuzzy", na=False).sum())

    # 色系：領先者政黨 ∪ 平票時次高者政黨（斜紋要用次高者的黨色）
    tie_mask = gdf["is_tie"].fillna(False).astype(bool)
    parties = sorted(set(gdf.loc[has_data, "lead_party"])
                     | set(gdf.loc[tie_mask, "p2_party"]))
    scheme = cm.assign_schemes(parties)
    stops_all = {k: list(zip(cm.LEVELS, colors)) for k, colors in cm.RAMPS.items()}

    def pick_fill(row):
        p = row["lead_party"]
        if p is None or (isinstance(p, float) and np.isnan(p)):
            return nat.NO_DATA_COLOR
        return nat.get_color_by_value(float(row["lead_rate"]), stops_all[scheme[p]])

    gdf["fill_hex"] = gdf.apply(pick_fill, axis=1).fillna(nat.NO_DATA_COLOR)

    def pick_tie(row):
        """平票圖斑的第 2 色（45° 斜線紋）→ (色碼, 是否灰階)。

        同黨、同配色、或兩色對比不足（都極淡／都極深）→ 灰階，
        否則斜紋疊上去等於隱形。
        """
        t = row["is_tie"]
        if not isinstance(t, (bool, np.bool_)) or not bool(t):
            return None, False
        base = row["fill_hex"]
        p2 = row["p2_party"]
        hx = None
        if p2 and p2 != row["lead_party"]:
            hx = nat.get_color_by_value(float(row["lead_rate"]), stops_all[scheme[p2]])
        if hx is None or _rgb_dist(hx, base) < TIE_MIN_CONTRAST:
            return _contrast_gray(base), True
        return hx, False

    _tie_pair = gdf.apply(pick_tie, axis=1)
    gdf["tie_hex"] = [p[0] for p in _tie_pair]
    gdf["tie_gray"] = [p[1] for p in _tie_pair]
    tie_df = gdf[gdf["tie_hex"].notna()]
    n_tie = int(len(tie_df))

    # 軍事用地併回後仍無票（中選會不對軍事用地開票）→ 與「未匹配村里」分開列示
    mil_names = {v[3] for v in prep["mil"]}
    is_mil = gdf["VILLNAME"].astype(str).isin(mil_names)
    mil_nodata = gdf[is_mil & (gdf["match_type"] == "none")]
    none_df = gdf[(gdf["match_type"] == "none") & ~is_mil]
    print(f"  圖斑 {len(gdf)}｜精確 {exact_cnt}｜模糊 {fuzzy_cnt}｜無資料 {len(none_df)}"
          + (f"｜軍事用地留白 {len(mil_nodata)}" if len(mil_nodata) else ""))
    if prep.get("harbor"):
        print(f"    港區圖斑畫出並繼承村里色 {len(prep['harbor'])} 筆：")
        for code, ct, tw, vn, dist_m, km2 in prep["harbor"]:
            _d = f"{dist_m:.0f}m" if np.isfinite(dist_m) else "預設"
            print(f"      {tw}｜{code}｜{km2:.3f} km² → 代理村里 {vn}（最近 {_d}）")
    if prep["dropped"]:
        print(f"    無村里名圖斑剔除 {len(prep['dropped'])} 筆"
              f"（{sum(d[2] for d in prep['dropped']):.2f} km²，港區／機場／軍港／海埔地）")
    for p in parties:
        print(f"    領先村里 {p}（{scheme[p]}）: {int((gdf.loc[has_data, 'lead_party'] == p).sum())}")
    if n_tie:
        print(f"    平票村里 {n_tie} 個（45° 斜線紋；灰階＝同黨或兩色對比不足）")

    # 稽核（併入彙總 md）
    report_lines.append(f"## {county}")
    report_lines.append(f"- 村里圖斑 {len(gdf)}、精確 {exact_cnt}、模糊 {fuzzy_cnt}、"
                        f"無資料 {len(none_df)}（圖上留白）")
    if len(none_df):
        _vv = none_df["VILLNAME"].fillna("").astype(str).str.strip().str.lower()
        n_nameless = int(_vv.isin(["", "nan", "none"]).sum())
        if n_nameless:
            report_lines.append(
                f"- 上述無資料中含「無村里名圖斑」{n_nameless} 筆"
                f"（本縣市未列入 DROP_NAN_COUNTIES → 照舊當白區畫、留白）：")
        for _, r in none_df.sort_values(["TOWNNAME", "VILLNAME"]).iterrows():
            vn = str(r["VILLNAME"]).strip()
            if vn.lower() in ("", "nan", "none"):
                vn = "（無村里名圖斑）"
            report_lines.append(f"  - {r['TOWNNAME']}｜{vn}")
    if prep.get("harbor"):
        report_lines.append(
            f"- 港區圖斑畫出並繼承村里色 {len(prep['harbor'])} 筆"
            f"（補空間最近村里當代理村里名 → 匹配該村里得票 → 填色與所屬村里相同；"
            f"界線照村里畫法，仍 dissolve 回原鄉鎮）：")
        for code, ct, tw, vn, dist_m, km2 in sorted(prep["harbor"], key=lambda z: -z[5]):
            _d = f"最近 {dist_m:.1f}m" if np.isfinite(dist_m) else "距離未知（用預設）"
            report_lines.append(
                f"  - {tw}｜{code}｜{km2:.3f} km² → 代理村里 {vn}（{_d}）")
    if prep["dropped"]:
        report_lines.append(
            f"- 無村里名圖斑剔除 {len(prep['dropped'])} 筆、"
            f"{sum(d[2] for d in prep['dropped']):.2f} km²"
            f"（港區水域／機場／軍港／海埔新生地；整筆不畫，與畫布留白連成一片）：")
        for t, code, km2 in sorted(prep["dropped"], key=lambda z: -z[2]):
            report_lines.append(f"  - {t}｜{code}｜{km2:.3f} km²")
    if prep["mil"]:
        report_lines.append(
            "- 軍事用地併回（本專案特殊設計：當所屬鄉鎮的一般村里，界線照村里畫法；"
            "中選會不開票 → 圖上留白）：")
        for code, ct, tw, vn, km2 in prep["mil"]:
            report_lines.append(f"  - {ct}{tw}｜{vn}｜{code}｜{km2:.3f} km²")
    if n_tie:
        report_lines.append(f"- 平票村里 {n_tie} 個（第 1、2 名得票數完全相等；"
                            f"圖上＝領先者底色＋45° 斜線紋，"
                            f"斜紋灰階＝次高者同黨或兩色對比不足）：")
        for _, r in tie_df.sort_values(["TOWNNAME", "VILLNAME"]).iterrows():
            mark = "灰階" if r["tie_gray"] else r["p2_party"]
            report_lines.append(
                f"  - {r['TOWNNAME']}｜{r['VILLNAME']}｜"
                f"{r['lead_party']} {int(r['v1'])} : {r['p2_party']} {int(r['v2'])}"
                f"（斜紋＝{mark}）")
    used = {(c, t, v) for c, t, v in
            zip(gdf["county_core"], gdf["town_core"], gdf["matched_vill"].fillna("")) if v}
    orphan = [k for k in vote_dict if k[0] == nat.normalize_text(county) and k not in used]
    if orphan:
        report_lines.append(f"- 反向缺漏（得票資料有、底圖無圖斑）{len(orphan)} 筆：")
        for c, t, v in orphan:
            report_lines.append(f"  - {t}｜{v}")
    report_lines.append("")            # 段末留一空行，md 各縣市段落才不會黏在一起

    # ---------- 畫布 ----------
    # 離島附圖框（沿用 Draw_Taiwan_AtLarge_2008_County.py 版面處理）：
    #   INSET_TOWNS 整鄉入框（烏坵）；INSET_FAR_SPLIT 鄉內僅遠端碎塊入框
    #   （烈嶼本島與周邊真實島嶼仍按真實地理位置排布）。
    #   框由上往下嵌於主圖右側空帶：倍率上限 1.6×、外框 2px 黑線、框內淨空 250m
    box_lines = []
    inset_towns = INSET_TOWNS.get(county, [])
    far_split = INSET_FAR_SPLIT.get(county, {})
    if inset_towns and (gdf["town_core"].isin(inset_towns)).any():
        from shapely.geometry import MultiPolygon

        remaining = gdf
        box_groups = []                     # (label, 附圖圖斑 GeoDataFrame)
        for t in inset_towns:
            sel = remaining["town_core"] == t
            sub = remaining[sel]
            thr = far_split.get(t)
            if thr is None or sub.empty:    # 整鄉入框
                box_groups.append((t, sub.copy()))
                remaining = remaining[~sel]
            else:                           # 僅遠端碎塊入框；近端留真實位置
                parts_all = []
                for idx, row in sub.iterrows():
                    ps = list(row.geometry.geoms) if hasattr(row.geometry, "geoms") \
                        else [row.geometry]
                    for pp in ps:
                        parts_all.append((pp, idx))
                ref = max((p for p, _ in parts_all), key=lambda z: z.area)
                far_map = {}
                for idx, row in sub.iterrows():
                    g = row.geometry
                    ps = list(g.geoms) if hasattr(g, "geoms") else [g]
                    far = [p for p in ps if ref.distance(p) > thr]
                    near = [p for p in ps if ref.distance(p) <= thr]
                    if near:                # 主圖側保留近端（烈嶼本島、大膽等）
                        remaining.at[idx, "geometry"] = \
                            MultiPolygon(near) if len(near) > 1 else near[0]
                    if far:                 # 遠端碎塊 → 附圖框
                        far_map[idx] = MultiPolygon(far) if len(far) > 1 else far[0]
                if far_map:
                    far_rows = sub.loc[list(far_map.keys())].copy()
                    far_rows["geometry"] = list(far_map.values())
                    box_groups.append((t, far_rows))
                    remaining = remaining.drop(index=list(far_map.keys()))

        # 主圖 bbox（不含附圖圖斑）
        minx, miny, maxx, maxy = remaining.total_bounds
        pad_x, pad_y = PAD_FRAC * (maxx - minx), PAD_FRAC * (maxy - miny)
        minx, maxx = minx - pad_x, maxx + pad_x
        miny, maxy = miny - pad_y, maxy + pad_y

        # 各附圖框尺寸＝該組 bbox × 1.6＋框內淨空
        boxes = []
        for t, gf in box_groups:
            wminx, wminy, wmaxx, wmaxy = gf.total_bounds
            bw = (wmaxx - wminx) * INSET_ZOOM_MAX + 2 * INSET_BOX_PAD_M
            bh = (wmaxy - wminy) * INSET_ZOOM_MAX + 2 * INSET_BOX_PAD_M
            boxes.append((t, gf, bw, bh))

        # 主圖右側擴一條空帶（寬＝最寬框＋間距），框由上往下右對齊排列
        strip_w = max(bw for _, _, bw, _ in boxes) + pad_x
        maxx += strip_w
        b_maxx = maxx - pad_x
        y_bottom = maxy - pad_y
        # 框總高超過主圖時，向下擴畫布（框位於右側空帶，不會壓到主圖圖斑）
        total_h = sum(bh for _, _, _, bh in boxes) + pad_y * (len(boxes) - 1)
        if y_bottom - total_h < miny + pad_y:
            miny = y_bottom - total_h - pad_y

        transformed = []
        for t, gf, bw, bh in boxes:
            b_miny = y_bottom - bh
            b_minx = b_maxx - bw
            bcx, bcy = (b_minx + b_maxx) / 2, (b_miny + y_bottom) / 2
            wminx, wminy, wmaxx, wmaxy = gf.total_bounds
            wcx, wcy = (wminx + wmaxx) / 2, (wminy + wmaxy) / 2

            # 附圖圖斑：以自身中心放大 1.6 倍，再平移至框中心
            def _to_box(g, wcx=wcx, wcy=wcy, bcx=bcx, bcy=bcy):
                g2 = affinity.scale(g, xfact=INSET_ZOOM_MAX, yfact=INSET_ZOOM_MAX,
                                    origin=(wcx, wcy))
                return affinity.translate(g2, xoff=bcx - wcx, yoff=bcy - wcy)
            gf = gf.copy()
            gf["geometry"] = gf.geometry.apply(_to_box)
            transformed.append(gf)

            # 2px 黑框（單一成像：draw_layer）
            box_lines += [
                [(b_minx, b_miny), (b_maxx, b_miny)],
                [(b_maxx, b_miny), (b_maxx, y_bottom)],
                [(b_maxx, y_bottom), (b_minx, y_bottom)],
                [(b_minx, y_bottom), (b_minx, b_miny)],
            ]
            print(f"  附圖框「{t}」：{bw / 1000:.1f}×{bh / 1000:.1f}km、{INSET_ZOOM_MAX}× 放大、"
                  f"{INSET_BOX_LINE_PX}px 黑框（中心 {bcx:.0f},{bcy:.0f}）")
            y_bottom = b_miny - pad_y

        gdf = pd.concat([remaining] + transformed, ignore_index=True)
        geo_w, geo_h = maxx - minx, maxy - miny
        scale = max(geo_w / MAX_PX, geo_h / MAX_PX, METERS_PER_PIXEL)
        w_px = int(math.ceil(geo_w / scale))
        h_px = int(math.ceil(geo_h / scale))
        sx, sy = w_px / geo_w, h_px / geo_h
    else:
        minx, miny, maxx, maxy = gdf.total_bounds
        pad_x, pad_y = PAD_FRAC * (maxx - minx), PAD_FRAC * (maxy - miny)
        minx, maxx = minx - pad_x, maxx + pad_x
        miny, maxy = miny - pad_y, maxy + pad_y
        geo_w, geo_h = maxx - minx, maxy - miny
        scale = max(geo_w / MAX_PX, geo_h / MAX_PX, METERS_PER_PIXEL)
        w_px = int(math.ceil(geo_w / scale))
        h_px = int(math.ceil(geo_h / scale))
        sx, sy = w_px / geo_w, h_px / geo_h
    print(f"  1px={(maxx - minx) / w_px:.1f}m，{w_px}×{h_px}px")

    # ---------- ② 區界 + 縣市界/海岸線 ----------
    townships = gdf.dissolve(by=["COUNTYNAME", "TOWNNAME"]).reset_index()
    townships = n4.remove_ring_slits(townships)
    townships = n4.clean_tiny_holes(townships)
    # 台中海岩線：5px → 3px（2026-12-05）。沿海五區（梧棲/龍井/清水/大安/大甲）
    # 的海岸線原本 5px，比區界 3px、村界 1px 明顯粗，被反映「有些區邊界線特別粗」。
    # 僅對臺中市調為 3px，與區界一致；其他縣市維持 5px 不變。
    _outer_px = 3 if nat.normalize_text(county) == "臺中市" else LINE_OUTER_PX
    town_layer = n4.render_line_layer(townships, w_px, h_px, minx, maxx, miny, maxy,
                                      LINE_TOWNSHIP_PX, _outer_px, DPI, THRESHOLD_VAL)

    # ---------- ① 村里界 1px ----------
    villages = gdf[gdf["VILLNAME"].notna()]
    lines = []
    for geom in villages.geometry:
        polys = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
        for poly in polys:
            if poly.geom_type != "Polygon":
                continue
            lines.append(list(poly.exterior.coords))
            for ring in poly.interiors:
                lines.append(list(ring.coords))
    village_arr = n4.draw_layer(lines, LINE_VILLAGE_PX, w_px, h_px,
                                minx, maxy, sx, sy)
    village_skel = thin(village_arr)
    lines_mask = village_skel | town_layer

    if box_lines:                       # 烏坵附圖框 2px 黑線
        box_mask = n4.draw_layer(box_lines, INSET_BOX_LINE_PX, w_px, h_px,
                                 minx, maxy, sx, sy)
        lines_mask = lines_mask | box_mask

    # ---------- 填色（洪水填充） ----------
    arr, ncomp, comp = nat.flood_fill_layer(
        gdf, lines_mask, w_px, h_px, minx, maxy, sx, sy)
    arr[lines_mask] = 0

    # ---------- 平票斜線紋（45°；村里界線不被侵占） ----------
    if n_tie:
        nat.apply_tie_stripes(arr, gdf[gdf["tie_hex"].notna()],
                              w_px, h_px, minx, maxy, sx, sy,
                              lines_mask=lines_mask, stripe_px=TIE_STRIPE_PX)
        arr[lines_mask] = 0

    _nc, _nbad = nat.check_region_single_color(arr, ncomp, comp)
    print(f"  非線區域 {ncomp - 1} 塊｜非單色 {_nbad} 塊（≥ {n_tie}＝平票村里數；"
          f"一個村里跨多個連通塊時會多算）")
    if _nbad < n_tie:
        print(f"  ⚠️ 非單色塊 {_nbad} < 平票村里 {n_tie}：有平票村里未成功疊紋，請檢查")

    Image.fromarray(arr, mode="RGB").save(out_png)
    del arr, comp
    print(f"  輸出: {out_png}（耗時 {time.time() - t0:.0f}s）")


# ===================== 主程式 =====================
def update_report(path, county, lines):
    """只重跑部分縣市時，僅替換稽核 md 中該縣市的「## <縣市>」段落。"""
    if not os.path.exists(path):
        return "\n".join(lines)
    text = open(path, "r", encoding="utf-8").read()
    blocks = re.split(r"(?m)^## ", text)
    head = blocks[0].rstrip("\n")
    secs = []
    for b in blocks[1:]:
        nm = b.splitlines()[0].strip()
        secs.append((nm, "## " + b.rstrip("\n")))
    new_block = "\n".join(lines)
    replaced = False
    out = []
    for nm, blk in secs:
        if nm == county:
            out.append(new_block)
            replaced = True
        else:
            out.append(blk)
    if not replaced:
        out.append(new_block)
    return head + "\n\n" + "\n\n".join(out) + "\n"


def main():
    t0 = time.time()
    args = [a for a in sys.argv[1:] if a.strip()]
    print("=" * 62)
    print("  2026 九合一（縣市長）各縣市村里領先得票比例地圖")
    if args:
        print(f"  （指定縣市：{'、'.join(args)}）")
    print("=" * 62)

    # ---- 得票資料（來自 計票 → 村里彙總）----
    vote_dict, vote_by_town, n_rows = load_village_results()
    counties_data = sorted({k[0] for k in vote_dict})
    if args:
        # 模糊比對縣市名（「金門」→「金門縣」）
        def _match(c):
            return any(a == c or a in c or c.startswith(a) for a in args)
        counties_data = [c for c in counties_data if _match(c)]
        if not counties_data:
            raise SystemExit(f"指定的縣市不在資料中：{args}")
    print(f"  村里彙總記錄：{n_rows} 筆，本次繪製縣市 {len(counties_data)} 個")

    # ---- SHP 清理 ----
    gdf_all = gpd.read_file(SHP_PATH, encoding=ENCODING)
    if gdf_all.crs is None:
        gdf_all.crs = "EPSG:4326"
    gdf_all = gdf_all.to_crs(TARGET_CRS)
    gdf_all = gdf_all[gdf_all["COUNTYNAME"].notna()].copy()
    gdf_all = gdf_all[~gdf_all.geometry.isna() & ~gdf_all.geometry.is_empty].copy()
    gdf_all["geometry"] = gdf_all.geometry.buffer(0)
    gdf_all["COUNTYNAME"] = gdf_all["COUNTYNAME"].astype(str).str.strip()
    gdf_all["TOWNNAME"] = gdf_all["TOWNNAME"].astype(str).str.strip()
    gdf_all = gdf_all[~gdf_all["TOWNNAME"].isin(["", "nan", "None"])].copy()
    gdf_all = gdf_all[~gdf_all.geometry.isna() & ~gdf_all.geometry.is_empty].copy()
    gdf_all = gdf_all.reset_index(drop=True)

    os.makedirs(OUT_DIR, exist_ok=True)
    report_lines = ["# 2026 九合一（縣市長）各村（里）得票率地圖 — 無資料與未匹配村里", "",
                    f"- 底圖：{os.path.basename(SHP_PATH)}（115 年版村里界）",
                    f"- 得票資料：{os.path.basename(VOTE_XLSX)}"
                    "（工作表「村里彙總」；源自 data/計票 縣表3-1）", ""]

    done = 0
    county_reports = {}
    for county in counties_data:
        sub = gdf_all[gdf_all["COUNTYNAME"] == county].copy()
        if sub.empty:
            print(f"  ⚠️ {county}：SHP 無圖斑，跳過")
            continue
        # ---- 無村里名圖斑剔除（港區／機場／軍港／海埔地）＋ 軍事用地併回 ----
        # 位置刻意放在 strip_far_parts 之前：剔除後「主圖斑＝真正的陸地」，
        # 縣市外框（5px 海岸線）才會沿陸地走，不會把整片港區水域框進來。
        sub, prep = prepare_county_base(sub, county)
        if not len(sub):
            print(f"  ⚠️ {county}：剔完無村里名圖斑後無圖斑，跳過")
            continue
        sub = n4.strip_far_parts(sub,
                                 max_dist_nameless=REMOTE_MAX_DIST_M,
                                 max_dist_named=NAMED_MAX_DIST_M)
        sub = sub[sub.geometry.notna() & ~sub.geometry.is_empty].reset_index(drop=True)

        vd = {k: v for k, v in vote_dict.items() if k[0] == nat.normalize_text(county)}
        vt = {}
        for k, lst in vote_by_town.items():
            if k[0] == nat.normalize_text(county):
                vt[k] = lst

        out_png = os.path.join(OUT_DIR, f"2026縣市長選舉_村里得票率_{county}.png")
        sec_lines = []
        render_county(county, sub, vd, vt, out_png, sec_lines, prep=prep)
        county_reports[county] = sec_lines
        done += 1

    # 稽核 md：全部重跑時整檔重建；只跑部分縣市時僅更新該縣市段落
    if len(args) == 0:
        all_lines = list(report_lines)
        for county in counties_data:
            all_lines += county_reports.get(county, [])
        with open(MISSING_MD, "w", encoding="utf-8") as f:
            f.write("\n".join(all_lines) + "\n")
    else:
        md = report_lines[0]
        for county in counties_data:
            md = update_report(MISSING_MD, county, county_reports.get(county, []))
            with open(MISSING_MD, "w", encoding="utf-8") as f:
                f.write(md)

    print(f"\n  完成 {done} 縣市，稽核報告：{MISSING_MD}")
    print(f"  總耗時 {time.time() - t0:.0f}s")
    print("==== 全部完成 ====")


if __name__ == "__main__":
    main()
