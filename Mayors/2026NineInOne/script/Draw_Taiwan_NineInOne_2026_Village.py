# -*- coding: utf-8 -*-
"""
全臺灣 2026 年九合一選舉（縣市長）—— 各村（里）領先候選人得票比例地圖
**全島一張圖**（本島＋澎湖，金門／連江／烏坵當附圖框）

由 `LegislationYuan/2012-2024/script/Draw_Taiwan_AtLarge_2016_2020_2024.py`
複製改造（該腳本以模組方式 import `Draw_Taiwan_AtLarge_2012` 當 base，
管線函式全部重用：底圖讀取／跨縣市重疊仲裁／線稿分層渲染／洪水填充／全套自檢）。
本腳本只做「換屆換資料」差異：

1. 底圖改為 **115 年版 NLSC 村里界（coastOSM WGS84 版）**
   `SHP&JSON/coast115_osm/out/115/VILLAGE_NLSC_1150817_coastOSM_wgs84.shp`
   （與 2026 選舉同年度，同 Draw_2026_Village_VoteRate_Map.py 的選擇；
     各縣市分圖版即用它與得票資料精確對位）。
   軍事用地（清泉崗 66000120S02／岡山 64000190S01）按 VILLCODE 併回
   「改當一般村里」；遠島剔除沿用**逐部件**版 strip_far_parts_by_part
   （頭城大溪里的釣魚台島礁不再把沿岸本體陪葬）。
2. 得票資料沿用本專案的**村里彙總**（資料與得票率做法同
   `Draw_2026_Village_VoteRate_Map.py`）：
   `data/村里彙總/2026縣市長選舉_村里得票彙總.xlsx`（工作表「村里彙總」），
   欄位＝縣市／鄉鎮市區／村里／領先者政黨／領先得票率(%)。
   中選會 xls 以 PUA 碼位存罕見字（磘廍曹壳塭那檨）→ 讀取時還原正字；
   SHP 側「[磘]」方括號佔位 → 剝除後精確對位；「欍」埔村先改寫「瓊」
   再正規化（避免 base 的異體表 欍→春 收斂撞上真春埔村）。
2b. **平票**（2026-11-30 補，口徑同 `Draw_2026_Village_VoteRate_Map.py`）：
   彙總表另有各「<姓名>（<政黨>）_得票數」欄 → 讀回來自行判定第 1、2 名
   得票數是否完全相等（`TIE_EPS`；票數相同 → 號次小者為領先者）。
   底色仍是領先者，另以 `tie_hex` 疊 45° 斜線紋＝次高者政黨在同得票率的階色；
   次高者同黨、或兩色 RGB 距離 < `TIE_MIN_CONTRAST` → 改畫與底色明暗相反的
   灰階斜紋（`TIE_GRAY_ON_LIGHT`／`TIE_GRAY_ON_DARK`），否則斜紋會隱形。
   平票清單另附於稽核 md 的「## 平票村里」段落。
2c. **候選人政黨覆寫**（2026-11-30 補，同 `Draw_2026_Village_VoteRate_Map.py`）：
   彙總表把候選人政黨一律記為「無黨籍及未經政黨推薦」，實際政黨另有歸屬者在
   `CAND_PARTY_OVERRIDE` 指定 —— 花蓮縣 魏嘉賢 → 無黨團結聯盟（紫色系
   `NPSU_RAMP` 12 階）、花蓮縣 張峻 → 民主進步黨（綠色系），同時套用於
   領先者（底色）與次高者（斜紋）。否則魏嘉賢（16 個村里）與張峻
   （72 個村里）同屬一種灰，圖上無法區分。無黨團結聯盟色階以
   `cm.RAMPS.setdefault`／`cm.PARTY_SCHEME.setdefault` 在**行程內**註冊，
   不改 Draw_2026_County_VoteRate_Map.py 原檔。
3. 政黨與色階＝2026 九合一專用配色（同 Draw_2026_County_VoteRate_Map.py
   的 RAMPS／LEVELS／assign_schemes）：領先者政黨 → 色系、領先得票率 →
   深淺（35% 起每 5% 一階）、無資料 → 純白。透過 monkey-patch
   `base.PARTIES／base.PARTY_STOPS` 餵給重用的比對／填色函式：
   每個村里只有領先者一個得票率（其餘政黨 NaN）→ argmax 恆為領先者，
   平票偵測自然不觸發（單一領先值，與縣市分圖版口徑一致）。
4. 比對管線：沿革合併（北北基宜／桃竹苗 2008→2012 沿革）**停用**
   （2026 資料與 115 年圖資同為現行村里，無跨屆改名問題；停用以免
   把真正無資料的村里誤併進有資料的母里），其餘照舊：
   本身精確 → 萬用字元 → 消去法 → 單字異體模糊（nat.fuzzy_lookup）。
5. 金馬澎空白島嶼**不再填鄉鎮色**（2016-2024 版的
   fill_blank_islets_town_colors 需要「逐黨得票數」才能重算鄉鎮合計；
   村里彙總只有領先者得票率 → 無資料維持留白，與各縣市分圖版一致）。

輸出（Mayors/2026NineInOne/map/）：
  全臺灣2026年九合一選舉_縣市長村里得票率地圖.png
  全臺灣2026年九合一選舉_無資料與未匹配村里.md（稽核報告）

執行：py script/Draw_Taiwan_NineInOne_2026_Village.py            # 全島一張圖
      py script/Draw_Taiwan_NineInOne_2026_Village.py --test     # 只畫澎湖金門連江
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
import shapely
from shapely.geometry import MultiPolygon
from shapely.ops import unary_union
from scipy import ndimage
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
warnings.filterwarnings("ignore")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)                    # …\2026NineInOne
_TW_BASE = r"D:\Windows\TaiwanElection\LegislationYuan\2012-2024\script"
for _p in (_TW_BASE, SCRIPT_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# 重用 LegislationYuan 的 2012 版管線（import 時僅載入模組設定，不會執行其 main）
import Draw_Taiwan_AtLarge_2012 as base
nat = base.nat
import Draw_2026_County_VoteRate_Map as cm                   # 2026 政黨色階

# ===================== 配置 =====================
TARGET_CRS = base.TARGET_CRS

# 底圖：115 年版 NLSC 村里界（同 Draw_2026_Village_VoteRate_Map.py）
SHP_PATH = r"D:\Windows\TaiwanElection\SHP&JSON\coast115_osm\out\115\VILLAGE_NLSC_1150817_coastOSM_wgs84.shp"

# 得票資料：村里彙總（同 Draw_2026_Village_VoteRate_Map.py）
VOTE_XLSX = os.path.join(PROJECT_DIR, "data", "村里彙總",
                         "2026縣市長選舉_村里得票彙總.xlsx")

OUT_DIR = os.path.join(PROJECT_DIR, "map")
OUT_PNG = os.path.join(OUT_DIR, "全臺灣2026年九合一選舉_縣市長村里得票率地圖.png")
OUT_TEST_PNG = os.path.join(OUT_DIR, "全臺灣2026_離島測試_澎湖金門馬祖.png")
MISSING_MD = os.path.join(OUT_DIR, "全臺灣2026年九合一選舉_無資料與未匹配村里.md")
MISSING_TEST_MD = os.path.join(OUT_DIR, "全臺灣2026_離島測試_無資料與未匹配村里.md")

TEST_COUNTIES = base.TEST_COUNTIES

# ---- 資料政黨 → 圖例政黨名（同 Draw_2026_Village_VoteRate_Map.py）----
PARTY_ALIAS = {
    "無": "無黨籍及未經政黨推薦",
    "無黨籍": "無黨籍及未經政黨推薦",
    "臺灣民眾黨": "台灣民眾黨",
    "台聯黨": "台灣團結聯盟",
}

# ---- 候選人政黨覆寫（同 Draw_2026_Village_VoteRate_Map.py）----
#   村里的彙總表把候選人政黨一律寫成「無黨籍及未經政黨推薦」，但實際政黨另有
#   歸屬者在此指定：
#   花蓮縣 魏嘉賢 → 無黨團結聯盟（紫色系）、花蓮縣 張峻 → 民主進步黨（綠色系）。
#   花蓮 178 個村里中魏嘉賢領先 16 個（全在花蓮市：主學/主工/主睦/國安/國強/
#   國裕/國防/民享/民勤/民孝/民心/民政/民族/民有/民權/民立）、張峻領先 72 個；
#   不改的話兩人同屬一種灰，圖上完全無法區分。
#   鍵＝(縣市（正規化後）, 候選人姓名)；只影響該候選人所屬政黨的配色。
CAND_PARTY_OVERRIDE = {
    ("花蓮縣", "魏嘉賢"): "無黨團結聯盟",
    ("花蓮縣", "張峻"): "民主進步黨",   # 張峻（無黨籍）→ 民進黨綠色系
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
    """套用候選人政黨覆寫；無覆寫則原樣回傳（同分圖版）。"""
    return CAND_PARTY_OVERRIDE.get((county_core, str(name).strip()), party)

# ---- 中選會 PUA 字碼 → 正字（同 Draw_2026_Village_VoteRate_Map.py）----
PUA_MAP = {
    "\ue000": "那",     # 臺南新化 那拔里
    "\ue001": "曹",     # 坪林/龍崎 石曹里
    "\ue006": "塭",     # 臺南安南 塭南里/公塭里
    "\ue007": "壳",     # 臺中大安 龜壳里
    "\ue008": "磘",     # 灰磘/瓦磘/磚磘
    "\ue02d": "廍",     # 廍子/廍下/蔗廍/南廍
    "\ue012": "檨",     # 臺南西港 檨林里
}
# 「欍」埔村先改寫「瓊」再正規化：base 異體表會把 欍 收斂成「春」，
# 撞上真正的春埔村；SHP 側同名圖斑同表改寫 → 兩側以 瓊埔 精確對位
EXTRA_CHAR_MAP = str.maketrans({"欍": "瓊"})

# SHP 村里名的 MOI 罕見字標記：字面 ASCII 方括號（灰[瑤]里）→ 剝除
_BRACKET_RE = re.compile(r"[\[\]［］]")

# 軍事用地「改當一般村里」（同 LegislationYuan 版；VILLCODE 跨年穩定）
MILITARY_VILLAGE_REATTACH = {
    "66000120S02": ("臺中市", "清水區", "清泉崗軍事基地"),
    "64000190S01": ("高雄市", "岡山區", "軍事用地"),
}

# 台中港港區圖斑「列為村里」：VILLNAME 為空會被 drop_nan_village_parts 剔除留白，
# 按 VILLCODE 併回並套用指定村里名 → 依該村里得票率填色（不留白）。
# 龍井港歸龍井區麗水里、梧棲港歸梧棲區草湳里（兩村里得票資料皆存在）。
HARBOR_VILLAGE_REATTACH = {
    "66000250S01": ("臺中市", "龍井區", "麗水里"),
    "66000140S01": ("臺中市", "梧棲區", "草湳里"),
}


# ---- 平票（第 1、2 名得票數完全相等）----
# 與 Draw_2026_Village_VoteRate_Map.py／Aggregate_2026_Village_Votes.py 同口徑：
# 票數相同 → 號次小者為領先者（排序穩定＝維持欄序）。
# 圖面：底色仍為領先者，45° 斜線紋＝次高者政黨色；
# 次高者與領先者同黨、或兩色對比不足（RGB 距離 < TIE_MIN_CONTRAST）時斜紋會隱形，
# 改畫與底色明暗相反的灰階斜紋。
TIE_EPS = 1e-9
TIE_STRIPE_PX = nat.TIE_STRIPE_PX       # 條寬取 nat 的常數：full_geom_check 的期望圖
#                                         用同一套條紋規則，自檢才不會誤報
TIE_MIN_CONTRAST = 60
TIE_GRAY_ON_LIGHT = "#5A5A5A"           # 底色偏亮 → 深灰斜紋
TIE_GRAY_ON_DARK = "#C8C8C8"            # 底色偏暗 → 淺灰斜紋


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


# ---------------------- ① 讀村里彙總（2026 得票資料） ----------------------
def load_village_votes_2026():
    """讀村里彙總 Excel → (by_key, by_town, display, cnt_by_key, n_rows, parties,
    tie_by_key)。

    資料欄位與正規化同 Draw_2026_Village_VoteRate_Map.load_village_results，
    但鍵改用 base 的正規化口徑（norm_county/norm_town/norm_vill，
    即 nat.normalize_text ＋ base 異體字收斂），與 match_votes 的查表鍵一致。
    每個村里只有**領先者**一個得票率（其餘政黨 NaN）→ pick_colors 的
    argmax 恆為領先者；平票改由 tie_by_key 另行判定（見下）。

    tie_by_key : (county, town, vill) -> dict(tie, p2, n2, v1, v2, lead)
        平移 Draw_2026_Village_VoteRate_Map 的口徑：把各「<姓名>（<政黨>）_得票數」
        欄讀回來，票數相同（|差| < TIE_EPS）即平票（票數相同 → 號次小者為領先者，
        排序穩定＝維持欄序）。彙總表的「平票」欄只有是／否、不含次高者政黨，
        故次高者政黨一律由候選人欄位即時回推。
    """
    df = pd.read_excel(VOTE_XLSX, sheet_name="村里彙總", dtype=str)
    df.columns = [str(c) for c in df.columns]
    need = ["縣市", "鄉鎮市區", "村里", "領先者政黨", "領先得票率(%)"]
    miss = [c for c in need if c not in df.columns]
    if miss:
        raise ValueError(f"{os.path.basename(VOTE_XLSX)} 缺少欄位：{miss}")

    # 各候選人得票數欄「<姓名>（<政黨>）_得票數」→ 供平票判定與次高者政黨
    cand_cols = []                      # [(欄名, 姓名, 政黨)]
    for c in df.columns:
        m = re.match(r"^(.+?)（(.+?)）_得票數$", c)
        if m:
            p = PARTY_ALIAS.get(m.group(2).strip(), m.group(2).strip())
            cand_cols.append((c, m.group(1).strip(), p))

    def _vill_key(raw):
        """村里原始字樣 → base 口徑的 vill_core（PUA 還原 → 欍→瓊 → 正規化）。"""
        s = str(raw).translate(str.maketrans(PUA_MAP)).translate(EXTRA_CHAR_MAP)
        return base.norm_vill(s)

    # ---- 第一遍：逐列算出領先者／次高者／平票，順便收集「可能上色的政黨」----
    #   平票時斜紋要用次高者的政黨色 → 該政黨即使從未領先也必須有色階，
    #   故 parties ＝ 領先者政黨 ∪ 平票列次高者政黨。
    rows, p2_parties = [], set()
    for _, r in df.iterrows():
        county = base.norm_county(r.get("縣市"))
        town = base.norm_town(r.get("鄉鎮市區"))
        party_raw = str(r.get("領先者政黨")).strip()
        party = PARTY_ALIAS.get(party_raw, party_raw)
        try:
            rate = float(str(r.get("領先得票率(%)")).replace("%", ""))
        except (TypeError, ValueError):
            continue
        vill_raw = str(r.get("村里")).strip()
        if not county or not town or not vill_raw:
            continue

        votes = []
        for col, nm, p in cand_cols:
            v = pd.to_numeric(str(r.get(col)).replace(",", ""), errors="coerce")
            if pd.notna(v):
                votes.append((float(v), nm, p))
        votes.sort(key=lambda z: -z[0])         # 穩定排序：同票時維持欄序＝號次

        tie, p2, n2, v1, v2 = False, "", "", 0.0, 0.0
        lead = ""                               # 領先者姓名（政黨覆寫用；無此欄則略過）
        if votes:
            first = next((x for x in votes if x[1] == str(r.get("領先者")).strip()),
                         votes[0])
            v1 = first[0]
            lead = first[1]
            others = [x for x in votes if x is not first]
            if others:
                v2, n2, p2 = others[0]
                p2 = _party_of(county, n2, p2)      # 次高者政黨覆寫（斜紋用）
                tie = abs(v1 - v2) < TIE_EPS
                if tie:
                    p2_parties.add(p2)
        # 領先者政黨覆寫（花蓮 魏嘉賢→無黨團結聯盟、張峻→民主進步黨）：底色改走該黨色階
        party = _party_of(county, lead, party)
        rows.append((county, town, vill_raw, party, rate, tie, p2, n2, v1, v2, lead))

    # parties ＝ 覆寫後實際會上色的政黨 ∪ 平票次高者政黨（斜紋要用其色階）
    parties = sorted({r[3] for r in rows} | p2_parties)
    pidx = {p: i for i, p in enumerate(parties)}

    # ---- 第二遍：組 by_key / by_town / display / tie_by_key ----
    by_key, by_town, display, tie_by_key = {}, {}, {}, {}
    n_rows = 0
    for (county, town, vill_raw, party, rate, tie, p2, n2, v1, v2, lead) in rows:
        rates = [np.nan] * len(parties)
        rates[pidx[party]] = rate
        rates = tuple(rates)
        tie_vals = {"tie": tie, "p2": p2, "n2": n2, "v1": v1, "v2": v2,
                    "lead": lead, "party": party}
        for part in [p for p in re.split(r"[、，,]", vill_raw) if p.strip()]:
            vk = _vill_key(part)
            if not vk:
                continue
            key = (county, town, vk)
            if key in by_key:
                print(f"  ⚠️ 資料側村里鍵撞名（後者略過）：{key} {party}")
                continue
            by_key[key] = rates
            by_town.setdefault((county, town), []).append((vk, rates))
            display[key] = (county, town, part.strip())
            tie_by_key[key] = tie_vals
            n_rows += 1
    return by_key, by_town, display, {}, n_rows, parties, tie_by_key


def make_party_stops(parties):
    """2026 政黨色階：領先者政黨 → cm.RAMPS 色系、領先得票率 → 深淺
    （35% 起每 5% 一階；同 Draw_2026_County_VoteRate_Map.py 的做法）。"""
    scheme = cm.assign_schemes(parties)
    stops = {p: list(zip(cm.LEVELS, cm.RAMPS[scheme[p]])) for p in parties}
    for p in parties:
        print(f"  色系：{p} → {scheme[p]}")
    return stops


# ---------------------- ② 底圖（115 年 NLSC 村里界） ----------------------
def _reattach_named_parts(gdf, mapping, tag):
    """把 VILLNAME 為空的特定 VILLCODE 圖斑按對照表補上「縣市／鄉鎮／村里」
    並併回底圖，使其不再被 drop_nan_village_parts 當無村里名剔除。

    mapping: {VILLCODE: (COUNTYNAME, TOWNNAME, VILLNAME)}
    tag:     印訊息用的類別標籤（如「軍事用地」「台中港港區」）
    找不到 codes 時安靜略過（不影響渲染邏輯）。
    """
    raw, err = None, None
    for enc in ("utf-8", "cp950"):
        try:
            raw = gpd.read_file(SHP_PATH, encoding=enc)
            break
        except UnicodeDecodeError as e:
            err = e
    if raw is None:
        raise err
    if "VILLCODE" not in raw.columns:
        print(f"  {tag}併回：SHP 無 VILLCODE 欄 → 略過")
        return gdf
    raw = raw[raw["VILLCODE"].astype(str).isin(mapping)].copy()
    if raw.crs is None:
        raw = raw.set_crs("EPSG:4326")
    raw = raw.to_crs(TARGET_CRS)
    raw["geometry"] = raw.geometry.buffer(0)
    raw = raw[~raw.geometry.isna() & ~raw.geometry.is_empty]
    if not len(raw):
        print(f"  {tag}併回：115 年 SHP 中找不到 "
              f"{sorted(mapping)}，無需併回")
        return gdf
    raw["COUNTYNAME"] = raw["VILLCODE"].astype(str).map(
        lambda v: mapping[v][0])
    raw["TOWNNAME"] = raw["VILLCODE"].astype(str).map(
        lambda v: mapping[v][1])
    raw["VILLNAME"] = raw["VILLCODE"].astype(str).map(
        lambda v: mapping[v][2])
    print(f"  {tag}併回：{len(raw)} 塊 → "
          + "、".join(f"{r['COUNTYNAME']}{r['TOWNNAME']}{r['VILLNAME']}"
                      f"（{r.geometry.area / 1e6:.2f} km²）"
                      for _, r in raw.iterrows()))
    cols = ["COUNTYNAME", "TOWNNAME", "VILLNAME", "geometry"]
    out = pd.concat([gdf[cols], raw[cols]], ignore_index=True)
    return gpd.GeoDataFrame(out, geometry="geometry", crs=gdf.crs)


def reattach_military_villages(gdf):
    """把兩塊「未編定村里」軍事用地圖斑按 VILLCODE 併回底圖（改當一般村里）。
    中選會不對軍事用地開票 → 仍留白，但界線回歸正常的村里畫法。"""
    return _reattach_named_parts(gdf, MILITARY_VILLAGE_REATTACH, "軍事用地")


def reattach_harbor_villages(gdf):
    """把台中港兩塊港區圖斑（VILLNAME 空）按 VILLCODE 列為指定村里併回底圖，
    使其依該村里得票率填色，不再因「無村里名」被剔除留白。"""
    return _reattach_named_parts(gdf, HARBOR_VILLAGE_REATTACH, "台中港港區")


def strip_far_parts_by_part(gdf, max_km=None):
    """同 `base.strip_far_parts`（剔除距本島 > max_km 的東沙／南沙／釣魚台碎塊），
    但改為**逐部件**剔除、不以「整列」為單位。

    為什麼必須逐部件（2026-11-12 宜蘭「缺一角」事故）：115 年 SHP 的宜蘭縣
    頭城鎮大溪里是多部件 MultiPolygon（沿岸陸地＋釣魚台列嶼島礁），
    「整列」剔除會把沿岸本體陪葬 → 東北角白色缺口。只剔遠島部件、
    近岸部件以原屬性保留；整列全為遠島者才整列剔除。
    """
    if max_km is None:
        max_km = base.FAR_PART_MAX_KM
    cover = ~gdf["COUNTYNAME"].isin(base.EXCLUDE_INSET)
    sub = gdf[cover]
    parts = [pp for geom in sub.geometry
             for pp in (list(geom.geoms) if hasattr(geom, "geoms") else [geom])]
    if len(parts) <= 1:
        return gdf
    merged = unary_union(parts)
    comps = list(merged.geoms) if hasattr(merged, "geoms") else [merged]
    main = max(comps, key=lambda z: z.area)
    keep_idx, new_geoms, n_far, lost_vill, shrunk_vill = [], [], 0, [], []
    for i, geom in sub.geometry.items():
        ps = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
        near = [p for p in ps if main.distance(p) <= max_km * 1000.0]
        n_far += len(ps) - len(near)
        if not near:
            lost_vill.append(f"{sub.at[i, 'COUNTYNAME']}{sub.at[i, 'TOWNNAME']}"
                             f"{sub.at[i, 'VILLNAME']}")
            continue
        if len(near) != len(ps):
            shrunk_vill.append(
                f"{sub.at[i, 'COUNTYNAME']}{sub.at[i, 'TOWNNAME']}"
                f"{sub.at[i, 'VILLNAME']}（保留 {len(near)} 塊／"
                f"剔 {len(ps) - len(near)} 塊）")
        keep_idx.append(i)
        new_geoms.append(near[0] if len(near) == 1 else MultiPolygon(near))
    out = gdf.loc[keep_idx].copy()
    out["geometry"] = new_geoms
    out = gpd.GeoDataFrame(pd.concat([gdf[~cover], out], ignore_index=True),
                           geometry="geometry", crs=gdf.crs)
    if n_far:
        print(f"  離島碎塊清理（逐部件）：剔除 {n_far} 塊（距本島 > {max_km:.0f} km），"
              f"近岸部件全數保留；保留後圖斑 {len(out)} 筆（清理前 {len(gdf)}）")
    else:
        print(f"  離島碎塊清理（逐部件）：無需剔除（門檻 {max_km:.0f} km）")
    for s in shrunk_vill:
        print(f"    ↳ 保留本體、僅剔遠島部件：{s}")
    for s in lost_vill:
        print(f"    ↳ 整列皆為遠島 → 整列剔除：{s}")
    return out


def load_base_115(test_only=False):
    """底圖：讀 115 年 NLSC SHP → 軍事用地併回 → 剝括號／欍→瓊 → add_old_county
    → 跨縣市重疊仲裁（以 111 年 SHP 為準）→ 逐部件遠島剔除（→ 測試模式
    只留澎湖金門連江）。"""
    gdf = base._read_shp_base(SHP_PATH)
    gdf = reattach_military_villages(gdf)
    gdf = reattach_harbor_villages(gdf)
    # MOI 罕見字標記：剝除村名中的字面方括號（灰[瑤]里 → 灰瑤里），與資料側對位
    _br = gdf["VILLNAME"].astype(str).str.contains(_BRACKET_RE, regex=True)
    if int(_br.sum()):
        gdf["VILLNAME"] = gdf["VILLNAME"].astype(str).str.replace(
            _BRACKET_RE, "", regex=True)
        print(f"  底圖村名剝除罕見字方括號：{int(_br.sum())} 筆")
    # 「欍」埔村 → 瓊埔村（與資料側同表改寫；見 EXTRA_CHAR_MAP 說明）
    _ju = gdf["VILLNAME"].astype(str).str.contains("欍", regex=False)
    if int(_ju.sum()):
        gdf["VILLNAME"] = gdf["VILLNAME"].astype(str).map(
            lambda s: s.translate(EXTRA_CHAR_MAP))
        print(f"  底圖村名 欍→瓊 改寫：{int(_ju.sum())} 筆")
    gdf = base.add_old_county(gdf)
    print(f"  底圖：{os.path.basename(SHP_PATH)} → {len(gdf)} 個村里圖斑、"
          f"{gdf['OLD_COUNTY'].nunique()} 個縣市、"
          f"{gdf.groupby(['OLD_COUNTY', 'TOWNNAME']).ngroups} 個鄉鎮市區")
    if test_only:
        print("  跨縣市重疊清理：測試模式略過（離島三縣市互不相鄰）")
    else:
        gdf = base.resolve_cross_county_overlaps(gdf)
    gdf = strip_far_parts_by_part(gdf)
    if test_only:
        _m = gdf["COUNTYNAME"].isin(TEST_COUNTIES)
        print(f"  測試模式：只保留 {'、'.join(TEST_COUNTIES)} → "
              f"{int(_m.sum())} 個村里圖斑（原 {len(gdf)}）")
        gdf = gdf[_m].copy().reset_index(drop=True)
    return gdf


# ---------------------- ③ 比對索引（沿革合併停用） ----------------------
def build_index_2026(by_key):
    """同 base.build_lineage_index，但 split／vote_merge 索引一律 enabled=False。

    2026 得票資料與 115 年圖資同為**現行村里**（同名精確對位即可），
    2008→2012 的沿革合併不但用不上，還會把真正無資料的新村里誤併進
    有資料的母里 → 全部停用，只留萬用字元／消去法／模糊四層。
    """
    norm = lambda s: str(s).translate(base.VARIANT_CHAR_MAP)  # noqa: E731
    return {
        "norm": norm,
        "exists_all": set(by_key.keys()),
        "exists_nc": {(t, v) for (c, t, v) in by_key if c == "新北市"},
        "split_index": base.lin.build_split_index(norm, enabled=False),
        "split_index_n4": base.lin.build_split_index_north4(norm, enabled=False),
        "split_index_tcm": base.lin4.build_split_index(norm, enabled=False),
        "vote_merge_index": base.lin.build_vote_merge_index(norm, enabled=False),
    }


# ---------------------- 主流程（鏡像 base 的 ①→⑤） ----------------------
def run(test_only=False):
    t0 = time.time()
    out_png = OUT_TEST_PNG if test_only else OUT_PNG
    miss_md = MISSING_TEST_MD if test_only else MISSING_MD

    print("=" * 66)
    print("  全臺灣 2026 九合一選舉（縣市長）村里得票率地圖"
          + ("　【測試模式：只畫澎湖／金門／連江】" if test_only else ""))
    print("=" * 66)

    # ---- ① 得票資料（村里彙總）----
    by_key, by_town, vote_display, cnt_by_key, n_total, parties, tie_by_key = \
        load_village_votes_2026()
    if not parties:
        raise ValueError("未解析到任何領先者政黨")
    # monkey-patch：把 2026 政黨表／色階餵給重用的比對／填色函式
    base.PARTIES = parties
    base.PARTY_STOPS = make_party_stops(parties)
    print(f"  得票資料：{n_total} 個村里、{len(parties)} 個政黨：{'、'.join(parties)}")

    # ---- ② 底圖（115 年 NLSC SHP）----
    gdf = load_base_115(test_only=test_only)

    # ---- ③ 比對（沿革合併停用 → 萬用字元 → 消去法 → 模糊） ----
    idx = build_index_2026(by_key)
    gdf, rate_cols = base.match_votes(gdf, by_key, by_town, cnt_by_key, idx)
    mt = gdf["match_type"].astype(str)
    stats = {
        "exact": int((mt == "exact").sum()),
        "merged": int(mt.str.startswith("merged").sum()),
        "mergevote": int(mt.str.startswith("mergevote").sum()),
        "wildcard": int(mt.str.startswith("wildcard").sum()),
        "elimination": int(mt.str.startswith("elimination").sum()),
        "fuzzy": int(mt.str.startswith("fuzzy").sum()),
        "none": int((mt == "none").sum()),
    }
    print(f"  精確 {stats['exact']}、萬用字元 {stats['wildcard']}、消去法 "
          f"{stats['elimination']}、模糊 {stats['fuzzy']}、無資料 {stats['none']}")

    # ---- ④ 填色（領先者政黨 → 色系、領先得票率 → 深淺）----
    gdf, has_data, min_win = base.pick_colors(gdf, rate_cols, cnt_by_key)
    print(f"  有資料填色 {int(has_data.sum())}／{len(gdf)}"
          f"；全臺最低領先得票率 {min_win:.2f}%")
    for p, n in gdf.loc[has_data, "win_party"].value_counts().items():
        print(f"    領先村里：{p} {int(n)}")
    # 金馬澎空白島嶼不再填鄉鎮色：村里彙總只有領先者得票率、無逐黨得票數，
    # 無法重算鄉鎮合計 → 維持留白（同各縣市分圖版的做法）。

    # ---- ④b 平票：底色不變，另備 tie_hex 供 45° 斜線紋（規格同各縣市分圖版）----
    #   pick_colors 的平票偵測靠「各黨得票率」，本資料每村里只有領先者一個得票率
    #   → 偵測不到；改用 tie_by_key 的得票數判定（票數完全相同才算平票）。
    #   斜紋色＝次高者政黨在同得票率的階色；同黨、同配色、或對比不足 → 灰階，
    #   否則斜紋疊上去等於隱形。
    gdf["tie_hex"] = pd.Series(np.nan, index=gdf.index, dtype=object)
    gdf["tie_gray"] = False
    gdf["tie_party"] = ""
    lead_rate = gdf[rate_cols].max(axis=1)      # 領先者得票率（各黨僅領先者有值）
    tie_rows = []
    for i, mt_, mv, wp, fh in zip(gdf.index, gdf["match_type"], gdf["matched_vill"],
                                  gdf["win_party"], gdf["fill_hex"]):
        if mt_ == "none" or not mv:
            continue
        tv = tie_by_key.get((base.norm_county(gdf.at[i, "COUNTYNAME"]),
                             base.norm_town(gdf.at[i, "TOWNNAME"]), str(mv)))
        if not tv or not tv["tie"]:
            continue
        p2 = tv["p2"]
        hx = None
        if p2 and p2 != wp and p2 in base.PARTY_STOPS:
            # 兩者票數相同 → 用同一個得票率取次高者的階色
            hx = nat.get_color_by_value(float(lead_rate.at[i]), base.PARTY_STOPS[p2])
        # 同黨、同配色、或對比不足（兩色都極淡／極深）→ 斜紋疊上去會隱形
        #   → 改畫與底色明暗相反的灰階（同分圖版 pick_tie 的規則）
        if hx is None or _rgb_dist(hx, fh) < TIE_MIN_CONTRAST:
            hx, gray = _contrast_gray(fh), True
        else:
            gray = False
        gdf.at[i, "tie_hex"] = hx
        gdf.at[i, "tie_gray"] = bool(gray)
        gdf.at[i, "tie_party"] = p2 if not gray else ""
        tie_rows.append((str(gdf.at[i, "COUNTYNAME"]), str(gdf.at[i, "TOWNNAME"]),
                         str(gdf.at[i, "VILLNAME"]), tv["lead"], tv["party"],
                         int(tv["v1"]), p2, int(tv["v2"]), hx, bool(gray)))
    n_tie = len(tie_rows)
    print(f"  平票村里 {n_tie} 個（第 1、2 名得票數完全相等 → 45° 斜線紋；"
          f"灰階＝同黨或兩色對比不足）")

    base.write_missing_report(gdf, vote_display, stats, md_path=miss_md)
    fix_missing_md_header(miss_md)
    append_tie_report(miss_md, tie_rows)

    # ---- ⑤ 版面 ----
    if test_only:
        gdf, boxes = base.layout_stack_all(gdf)
    else:
        gdf, boxes = base.layout_insets(gdf)
    records = gpd.GeoDataFrame(
        gdf[["COUNTYNAME", "TOWNNAME", "VILLNAME", "OLD_COUNTY", "unit_core",
             "merged_into", "fill_hex", "tie_hex", "tie_gray", "tie_party",
             "match_type"] + rate_cols].copy(),
        geometry=gdf.geometry, crs=gdf.crs)

    # ---- 畫布（長寬硬上限 10000 × 12500 px） ----
    minx, miny, maxx, maxy = records.total_bounds
    for _cn, (_bx0, _by0, _bx1, _by1), _lw in boxes:
        minx, miny = min(minx, _bx0), min(miny, _by0)
        maxx, maxy = max(maxx, _bx1), max(maxy, _by1)
    pad_x, pad_y = base.PAD_FRAC * (maxx - minx), base.PAD_FRAC * (maxy - miny)
    minx, maxx = minx - pad_x, maxx + pad_x
    miny, maxy = miny - pad_y, maxy + pad_y
    geo_w, geo_h = maxx - minx, maxy - miny

    scale = max(geo_w / base.MAX_W_PX, geo_h / base.MAX_H_PX, base.METERS_PER_PIXEL)
    w_px = int(math.ceil(geo_w / scale))
    h_px = int(math.ceil(geo_h / scale))
    sx, sy = w_px / geo_w, h_px / geo_h
    print(f"  統一比例尺：1 像素 = {geo_w / w_px:.3f} 米")
    print(f"  圖片尺寸：{w_px} × {h_px} px（{w_px * h_px / 1e6:.0f} 百萬像素）")

    # ---- 區／縣市層（dissolve 後清理退化迴針與微孔） ----
    gdf_plot = gpd.GeoDataFrame(records, geometry="geometry", crs=records.crs)
    townships = gdf_plot.dissolve(by=["OLD_COUNTY", "TOWNNAME"]).reset_index()
    counties = gdf_plot.dissolve(by=["OLD_COUNTY"]).reset_index()
    townships = base.remove_ring_slits(townships)
    townships = base.clean_tiny_holes(townships)
    counties = base.remove_ring_slits(counties)
    counties = base.clean_tiny_holes(counties)
    print(f"  縣市：{len(counties)}、鄉鎮市區：{len(townships)}、村里：{len(gdf_plot)}")

    # ---- ② 區界 + 縣市界 + 附圖外框（海岸線另以 1px 金馬畫法繪製） ----
    _thick_cty, coast_geom, county_segs = base.compute_county_boundary(counties)
    print(f"  縣市界幾何：{len(county_segs)} 段"
          f"（{sum(g.length for g in county_segs) / 1000:.0f} km）")
    base.audit_county_segments(counties, county_segs)
    town_layer = base.render_boundary_layer(townships, counties, county_segs, [],
                                            w_px, h_px, minx, maxx, miny, maxy)
    print(f"  區/縣市界層：{int(town_layer.sum())} px"
          f"（區界 {base.LINE_TOWNSHIP_PX}px、縣市界 {base.LINE_COUNTY_INNER_PX}px）")

    print("  附圖外框遮罩（金門／連江／烏坵框，最後改上黑線）…")
    box_mask = base.render_inset_box_mask(boxes, w_px, h_px, minx, maxx, miny, maxy)
    print(f"  附圖外框遮罩：{int(box_mask.sum())} px")

    # ---- ① 村里界 1px ----
    print("  ① 村里界 1px（1px 直繪 → thin 中心線）…")
    villages = gdf_plot if not base.SIMPLIFY_TOL_M else (
        gdf_plot.set_geometry(gdf_plot.geometry.simplify(base.SIMPLIFY_TOL_M, True)))
    _ukey = (villages["COUNTYNAME"].astype(str) + "|" + villages["TOWNNAME"].astype(str)
             + "|" + villages["unit_core"].astype(str))
    _blank = villages["unit_core"].astype(str).str.strip().eq("")
    _ukey = _ukey.where(~_blank, _ukey + "#" + villages.index.astype(str))
    unit_polys = villages.assign(_unit_key=_ukey).dissolve(by="_unit_key").reset_index()
    print(f"  行政單元：{len(unit_polys)}（村里圖斑 {len(villages)}）")
    village_skel = base.render_village_layer(unit_polys, w_px, h_px, minx, maxy, sx, sy)
    del unit_polys
    print(f"  村里層 1px 中心線：{int(village_skel.sum())} px")

    # ---- 海岸線 1px（本島，金馬同款畫法） ----
    coast_skel = base.render_main_coast_layer(coast_geom, w_px, h_px, minx, maxy, sx, sy)
    print(f"  海岸線層 1px 中心線：{int(coast_skel.sum())} px")

    lines_mask = village_skel | town_layer | coast_skel | box_mask
    del village_skel, coast_skel

    base.check_reef_drawn(gdf_plot, lines_mask, w_px, h_px, minx, maxy, sx, sy)

    # ---- 填色（洪水填充） ----
    print("  填色（洪水填充／油漆桶規則，4-連通區域整塊上色）…")
    arr, ncomp, comp = nat.flood_fill_layer(records, lines_mask, w_px, h_px,
                                            minx, maxy, sx, sy)
    arr[lines_mask] = np.array(base.LINE_RGB, dtype=np.uint8)
    arr[box_mask] = 0
    print(f"  非線連通區域：{ncomp - 1} 塊；線色 {base.LINE_COLOR}、附圖外框 黑 (0,0,0)")

    # ---- 平票斜線紋（45°；村里界線不被侵占）----
    if n_tie:
        nat.apply_tie_stripes(arr, records[records["tie_hex"].notna()],
                              w_px, h_px, minx, maxy, sx, sy,
                              lines_mask=lines_mask, stripe_px=TIE_STRIPE_PX)
        arr[lines_mask] = np.array(base.LINE_RGB, dtype=np.uint8)
        arr[box_mask] = 0

    # 自檢 A：油漆桶不變式（平票區疊了斜線紋 → 非單色區塊數 ≥ 平票村里數）
    _nc, _nbad = nat.check_region_single_color(arr, ncomp, comp)
    print(f"  油漆桶不變式：非線區域 {_nc} 塊，非單色區域 {_nbad} 塊"
          f"（≥ {n_tie}＝平票村里數；一個村里跨多連通塊時會多算）")
    if _nbad < n_tie:
        print(f"  ⚠️ 非單色區塊 {_nbad} < 平票村里 {n_tie}：有平票村里未成功疊紋，請檢查")
    del comp

    # 自檢 B：逐像素幾何參考（nat.full_geom_check 會把 tie_hex 一併疊進期望圖）
    _nw, _nout = nat.full_geom_check(arr, records, w_px, h_px, minx, maxy, sx, sy,
                                     lines_mask=lines_mask, ignore_mask=lines_mask)
    _tot = w_px * h_px
    print(f"  與逐像素幾何參考差異：{_nw} px（{_nw / _tot * 100:.4f}%）；"
          f"村外非白 {_nout} px（皆應 ≈0）")

    # 自檢 C：全圖只含允許色（含平票斜紋的政黨色與灰階）
    allowed = {(255, 255, 255), (0, 0, 0), tuple(int(v) for v in base.LINE_RGB)}
    for stops in base.PARTY_STOPS.values():
        for _, hx in stops:
            allowed.add(tuple(int(round(v * 255)) for v in nat.hex2rgb(hx)))
    for g in (TIE_GRAY_ON_LIGHT, TIE_GRAY_ON_DARK):
        allowed.add(tuple(int(round(v * 255)) for v in nat.hex2rgb(g)))
    _uniq, _cnt = np.unique(arr.reshape(-1, 3), axis=0, return_counts=True)
    _bad = [(tuple(int(x) for x in c), int(n)) for c, n in zip(_uniq, _cnt)
            if tuple(int(x) for x in c) not in allowed]
    print(f"  全圖顏色 {len(_uniq)} 種（允許 {len(allowed)}）；"
          f"非允許色像素 {sum(n for _, n in _bad)}（應為 0）")
    if _bad:
        print(f"  ⚠️ 非允許色：{_bad[:5]}")

    pil_img = Image.fromarray(arr, mode="RGB")
    del arr
    base.save_png(pil_img, out_png)
    W, H = pil_img.size
    del pil_img

    # ---- 存檔後自檢 ----
    _re = np.asarray(Image.open(out_png).convert("RGB"))
    _u2, _c2 = np.unique(_re.reshape(-1, 3), axis=0, return_counts=True)
    _bad2 = [(tuple(int(x) for x in c), int(n)) for c, n in zip(_u2, _c2)
             if tuple(int(x) for x in c) not in allowed]
    _nw2, _nout2 = nat.full_geom_check(_re, records, w_px, h_px, minx, maxy, sx, sy,
                                       lines_mask=lines_mask, ignore_mask=lines_mask)
    _tol2 = 0.0002 * w_px * h_px
    print(f"  存檔自檢：非允許色 {sum(n for _, n in _bad2)} px、幾何參考差異 {_nw2} px"
          f"（容差 {_tol2:.0f}）、村外非白 {_nout2} px（皆應 ≈0）")
    print(f"\n  Saved: {out_png}  ({W}×{H}px)")
    print(f"  稽核報告：{miss_md}")
    print(f"  總耗時 {time.time() - t0:.1f}s")
    print("==== finished ====")


# ---------------------- 稽核報告表頭改寫 ----------------------
def append_tie_report(md_path, tie_rows):
    """把平票村里清單附加到稽核 md（同各縣市分圖版的寫法）。

    tie_rows：(縣市, 鄉鎮, 村里, 領先者, 領先者政黨, v1, 次高者政黨, v2, 斜紋色, 灰階?)
    """
    if not tie_rows:
        with open(md_path, "a", encoding="utf-8") as f:
            f.write("\n## 平票村里\n\n- 無（第 1、2 名得票數完全相等者 0 個）\n")
        print("  稽核報告：平票村里 0 個")
        return
    L = ["", f"## 平票村里 {len(tie_rows)} 個", "",
         "第 1、2 名得票數完全相等 → 圖上＝領先者底色＋45° 斜線紋"
         "（次高者政黨同得票率的階色）；次高者同黨或兩色對比不足 → 灰階斜紋。", ""]
    for (cty, twn, vil, lead, party, v1, p2, v2, hx, gray) in sorted(tie_rows):
        mark = f"灰階 {hx}" if gray else f"{p2} {hx}"
        L.append(f"- {cty}｜{twn}｜{vil}｜{party} {v1} : {p2 or '—'} {v2}"
                 f"（斜紋＝{mark}）")
    with open(md_path, "a", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print(f"  稽核報告：平票村里 {len(tie_rows)} 個（已附加 {os.path.basename(md_path)}）")


def fix_missing_md_header(md_path):
    """把 base.write_missing_report 的 2012 版固定表頭改寫成本圖（2026 九合一）的口徑。

    base 的報告寫手沿用了 2012 立法委員不分區版的標題／底圖／資料說明字樣
    （統計數字是本圖的，只有文字是舊的）→ 保留「## 」以後的全部內容，
    表頭就地重寫。
    """
    with open(md_path, encoding="utf-8") as f:
        text = f.read()
    body = text[text.index("## "):] if "## " in text else text
    head = [
        "# 全臺灣 2026 年九合一選舉（縣市長）村（里）得票率地圖 — 匹配稽核",
        "",
        f"- 產生時間：{time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"- 底圖：`{os.path.basename(SHP_PATH)}`（115 年版 NLSC 村里界，"
        "與 2026 選舉同年度）",
        f"- 得票資料：`{os.path.relpath(VOTE_XLSX, PROJECT_DIR)}`"
        "（工作表「村里彙總」；源自 data/計票 縣表3-1，領先者政黨＋領先得票率）",
        "- 底色＝領先者政黨色系、深淺＝領先得票率（35% 起每 5% 一階；"
        "同 Draw_2026_County_VoteRate_Map.py）；無資料 → 留白",
        "- 平票（第 1、2 名得票數完全相等）→ 底色仍為領先者，另疊 45° 斜線紋"
        "＝次高者政黨色；同黨或對比不足 → 灰階斜紋（清單見文末）",
        "- 政黨覆寫：花蓮縣 魏嘉賢 → 無黨團結聯盟（紫色系）、張峻 → 民主進步黨（綠色系）；其餘候選人政黨照彙總表",
        "",
    ]
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(head) + "\n" + body)
    print(f"  稽核報告表頭已改寫為 2026 九合一版：{md_path}")


# ---------------------- 入口 ----------------------
def main():
    test_only = any(str(a).lower() in ("--test", "--only-islands", "-t")
                    for a in sys.argv[1:])
    run(test_only=test_only)


if __name__ == "__main__":
    main()
