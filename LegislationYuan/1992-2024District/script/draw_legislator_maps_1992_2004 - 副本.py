#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""1992-2004 五屆立法委員選舉 — 各鄉鎮市區得票領先政黨得票率地圖（無圖例版）
================================================================
做法沿用 draw_legislator_maps_1992_2004.py：以全台「唯一色」底圖直接重著色，無需 SHP。

與原版（draw_legislator_maps_1992_2004.py）的差異：
    1. 不繪製圖例（連同外框內的標題），輸出純地圖；
    2. 左上角大陸地區 (0,0)-(1065,1065) 矩形區域填為背景色 #323232；
    3. 輸出檔名改用英文：legislative_election_{year}_party_lead_map.png；
    4. 輸出目錄改為 map/1992-2004/。

其餘（底圖 Colorful3.png、對照表、政黨色階與各屆自適應位移、特例填色）與原版完全一致。

得票資料：{根目錄}/data/{year}立法委員_政黨鄉鎮得票.xlsx（鄉鎮市區級別）
政黨欄位從表頭動態偵測（欄名以「得票率」結尾）。

執行：
    python "draw_legislator_maps_1992_2004 - 副本.py"            # 全部五屆
    python "draw_legislator_maps_1992_2004 - 副本.py" 1992       # 只畫某屆
"""
import os
import re
import sys
import time
from collections import OrderedDict

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJ_DIR = os.path.dirname(BASE_DIR)                 # .../1992-2024District
# 向上找到含 County/Colorful3.png 的專案根目錄（目前配置在上一層 TaiwanElection/）
_root = PROJ_DIR
for _ in range(4):
    if os.path.isfile(os.path.join(_root, "County", "Colorful3.png")):
        break
    _root = os.path.dirname(_root)
COUNTY_DIR = os.path.join(_root, "County")
DATA_DIR = os.path.join(PROJ_DIR, "data")
OUT_DIR = os.path.join(PROJ_DIR, "map", "1992-2004")

COLORFUL_PNG = os.path.join(COUNTY_DIR, "Colorful3.png")
CORR_XLSX = os.path.join(COUNTY_DIR, "Name_Color_Correspondence.xlsx")

# ===================== 五屆選舉定義 =====================
ELECTIONS = [
    # (年份, 屆別, 選舉日期)
    ("1992", "第二屆", "1992年12月19日"),
    ("1995", "第三屆", "1995年12月2日"),
    ("1998", "第四屆", "1998年12月5日"),
    ("2001", "第五屆", "2001年12月1日"),
    ("2004", "第六屆", "2004年12月11日"),
]

CANVAS_COLOR = "#323232"   # 畫布背景；同時作為無資料區域的填色（與 Colorful2 底色一致）

# 左上角大陸地區留白矩形（含端點）：以畫布背景色整片覆蓋，
# 使大陸陸塊（灰）與其藍色海岸線一併消失，海面保持連續。
# 範圍僅涵蓋大陸沿海（福建／浙江一帶），不含台灣本島、金門、馬祖等圖元。
BLANK_RECT = (0, 0, 1065, 1065)    # ------------- 左上角大陸地區留白 -------------

# ===================== 色階（檔位 35 起，5% 間距；末檔 100） =====================
# 顏色取自 LegislationYuan/color.txt（此處直接寫死、不讀檔）。
# 檔位基準為 35；每年依「領先得票率分布」自適應位移（見 pick_shift / scale_for_shift）：
#   領先率 <35% 的鄉鎮數 <15 → 不位移（如 1992）
#   否則 <30% 的鄉鎮數 <15 → 位移 -5
#   否則（<25% 一帶也足夠多）→ 位移 -10
# 檔末 100 的顏色固定保留、獨立成格，圖例末端標註「XX%以上」。

def _expand_stops(raw, grid):
    """把（位移後的）色階展開到統一邊界 grid：各邊界取「第一個 ≥ 該邊界」
    的顏色（與 get_color_by_value 的取色規則一致，取色結果不變），
    使各政黨格數一致、圖例刻度對齊。"""
    out = []
    for g in grid:
        c = raw[-1][1]
        for u, hx in raw:
            if u >= g:
                c = hx
                break
        out.append((g, c))
    if raw[0][0] == 0:                     # 保留 (0,…) 前導檔位（如新黨）
        out.insert(0, raw[0])
    return out

# 檔內原始色階（記錄值＝檔內值 -10：檔標 35 → 記 25；執行時再加回 (10 - 位移)）
_RAW_STOPS = {
    # 無黨籍（灰色系）
    "無黨籍及未經政黨推薦": [
        (25, "#D9D9D9"), (30, "#C9C9C9"), (35, "#B6B6B6"), (40, "#A0A0A0"),
        (45, "#898989"), (50, "#727272"), (55, "#5B5B5B"), (60, "#464646"),
        (65, "#333333"), (70, "#232323"), (75, "#151515"), (100, "#151515"),
    ],
    # 中國國民黨（藍色系）
    "中國國民黨": [
        (25, "#A6E9FF"), (30, "#73D9FF"), (35, "#40C8FF"), (40, "#00C0F4"),
        (45, "#00A2E8"), (50, "#0080B8"), (55, "#006591"), (60, "#004B6B"),
        (65, "#003247"), (70, "#00283A"), (75, "#001F2E"), (100, "#010D29"),
    ],
    # 民主進步黨（綠色系）
    "民主進步黨": [
        (25, "#E8FFE0"), (30, "#CEFFC2"), (35, "#C0FFB1"), (40, "#A4FF90"),
        (45, "#78FF4F"), (50, "#68DE45"), (55, "#54B337"), (60, "#3C8027"),
        (65, "#2B5C1C"), (70, "#1D3D13"), (75, "#0F210A"), (100, "#071A09"),
    ],
    # 新黨（金黃色系）
    "新黨": [
        (0, "#FFF3C4"), (25, "#FFE89A"), (30, "#FFDD66"), (35, "#FFD133"),
        (40, "#FFC700"), (45, "#F2B800"), (50, "#E0A800"), (55, "#C79200"),
        (60, "#AD7A00"), (65, "#946400"), (70, "#4D4900"), (75, "#2E2A00"),
        (100, "#161400"),
    ],
    # 親民黨（橘色系，檔內「宋楚瑜（無黨籍）」組）
    "親民黨": [
        (25, "#FFC2AA"), (30, "#FFA380"), (35, "#FF8456"), (40, "#FF662B"),
        (45, "#FF4701"), (50, "#D93A00"), (55, "#B33000"), (60, "#8D2500"),
        (65, "#6B1D00"), (70, "#4D1400"), (75, "#3A1000"), (100, "#170500"),
    ],
    # 無黨團結聯盟（粉色系）
    "無黨團結聯盟": [
        (25, "#FAC6D8"), (30, "#F8A8C5"), (35, "#F68AB2"), (40, "#F46C9F"),
        (45, "#F24E8C"), (50, "#F03772"), (55, "#D01058"), (60, "#B30D4B"),
        (65, "#950B3F"), (70, "#770932"), (75, "#590726"), (100, "#590726"),
    ],
    # 台灣團結聯盟（咖啡色系，檔內已為 25% 基準，不位移）
    "台灣團結聯盟": [
        (25, "#F5E9DB"), (30, "#EDDAC0"), (35, "#E8CFAF"), (40, "#E0C199"),
        (45, "#D8AE7B"), (50, "#CB9450"), (55, "#A37135"), (100, "#59401E"),
    ],
    # 以下政黨未見於 color.txt，沿用原色階並同樣 -10 對齊 25% 基準
    "建國黨": [
        (25, "#D9FFF6"), (30, "#A6FFEF"), (35, "#73F9E2"), (40, "#40E8D2"),
        (45, "#00D4C0"), (50, "#00B8A6"), (55, "#009385"), (60, "#007468"),
        (65, "#00564E"), (70, "#003832"), (75, "#002420"), (100, "#011511"),
    ],
    "中華社會民主黨": [
        (25, "#F0D9FF"), (30, "#DFBFFF"), (35, "#CFA0FF"), (40, "#BE80FF"),
        (45, "#AB5FF9"), (50, "#9A43E8"), (55, "#7C34B8"), (60, "#612A91"),
        (65, "#481F6B"), (70, "#301547"), (75, "#1E0D2E"), (100, "#100729"),
    ],
    "民主聯盟": [
        (25, "#FFE0EC"), (30, "#FFBDD2"), (35, "#FF98B8"), (40, "#FF6E9B"),
        (45, "#FF4079"), (50, "#F41E5E"), (55, "#C8164C"), (60, "#9E113C"),
        (65, "#750C2D"), (70, "#520720"), (75, "#380517"), (100, "#20030B"),
    ],
    "工黨": [
        (25, "#F5E8D9"), (30, "#E8D2B4"), (35, "#D9B98D"), (40, "#C99F66"),
        (45, "#B98545"), (50, "#A66F2B"), (55, "#87571F"), (60, "#6B4418"),
        (65, "#513411"), (70, "#38230B"), (75, "#261707"), (100, "#170E04"),
    ],
    "其他政黨": [
        (25, "#EFFFD9"), (30, "#DDF5B4"), (35, "#C8E88D"), (40, "#B0D966"),
        (45, "#96C845"), (50, "#7BB22E"), (55, "#628F22"), (60, "#4C6E19"),
        (65, "#395112"), (70, "#28380C"), (75, "#1B2508"), (100, "#111805"),
    ],
}

# 依 PARTY_SCHEME 對應的組別順序，展開成統一邊界的色階表
_SCHEME_ORDER = ["中國國民黨", "親民黨", "民主進步黨", "台灣團結聯盟", "新黨",
                 "無黨籍及未經政黨推薦", "建國黨", "中華社會民主黨", "民主聯盟",
                 "工黨", "無黨團結聯盟", "其他政黨"]
def scale_for_shift(shift):
    """依位移量（0/5/10）產生當年色階表（list，索引同 PARTY_SCHEME）。
    _RAW_STOPS 記錄的是「檔內值 -10」，實際檔位＝記錄值 +（10 - shift）；
    末檔 100 固定不位移。"""
    delta = 10 - shift
    grid = list(range(35 - shift, 86 - shift, 5)) + [100]
    table = []
    for p in _SCHEME_ORDER:
        raw = [(u if u in (0, 100) else u + delta, c)
               for u, c in _RAW_STOPS[p]]
        table.append(_expand_stops(raw, grid))
    return table


def pick_shift(win_rates):
    """自適應位移：依領先得票率分布選擇色階基準。
    領先率 <35% 的鄉鎮 <15 → 位移 0；否則 <30% <15 → 5；否則 → 10。"""
    def cnt_below(t):
        return sum(1 for r in win_rates if r < t)
    if cnt_below(35) < 15:
        return 0
    if cnt_below(30) < 15:
        return 5
    return 10

# ===================== 政黨 → 色階組別 =====================
PARTY_SCHEME = {
    "中國國民黨": 0,              # 藍
    "親民黨": 1,                  # 橘
    "民主進步黨": 2,              # 綠
    "台灣團結聯盟": 3,            # 紅
    "新黨": 4,                    # 黃
    "無黨籍及未經政黨推薦": 5,    # 灰
    "無黨籍": 5,                  # 灰
    "建國黨": 6,                  # 青
    "中華社會民主黨": 7,          # 紫
    "民主聯盟": 8,                # 粉
    "工黨": 9,                    # 棕
    "無黨團結聯盟": 10,           # 鋼藍
}
SCHEME_FALLBACK = [11, 6, 7, 8, 9, 10, 0, 1, 2, 3, 4, 5]   # 未知名政黨依序取用

# 圖例欄位排列順序（有領先鄉鎮的政黨才會畫出，其餘依 xlsx 出現順序接在後面）
LEGEND_ORDER = [
    "親民黨", "新黨", "民主進步黨", "中國國民黨",
    "無黨籍及未經政黨推薦", "無黨籍", "台灣團結聯盟",
    "建國黨", "中華社會民主黨", "民主聯盟", "工黨", "無黨團結聯盟",
]

# ===================== 縣市名映射（當時縣市 → 對照表現行縣市） =====================
OLD_COUNTY_MAP = {
    "臺北縣": "新北市", "桃園縣": "桃園市", "臺東縣": "台東縣",
    "臺中縣": "台中市", "臺中市": "台中市",
    "臺南縣": "台南市", "臺南市": "台南市",
    "高雄縣": "高雄市", "高雄市": "高雄市",
    "宜蘭縣": "宜蘭縣", "花蓮縣": "花蓮縣", "澎湖縣": "澎湖縣",
    "屏東縣": "屏東縣", "彰化縣": "彰化縣", "南投縣": "南投縣",
    "雲林縣": "雲林縣", "嘉義縣": "嘉義縣", "苗栗縣": "苗栗縣",
    "新竹縣": "新竹縣", "基隆市": "基隆市", "新竹市": "新竹市",
    "嘉義市": "嘉義市", "金門縣": "金門縣", "連江縣": "連江縣",
    "臺北市": "臺北市",
}

# 異體字／用字差異正規化（對照表 vs 各屆資料）
VARIANT_CHAR_MAP = str.maketrans({
    "臺": "台", "裡": "里", "侖": "崙", "穀": "谷", "樸": "朴", "恒": "恆",
    "莊": "庄", "鬥": "斗",   # 苗栗南莊/南庄、雲林鬥六鬥南/斗六斗南
})
VARIANT_WORD_MAP = {
    "後里": "后里",   # 臺中縣后里鄉 ↔ 對照表後裡區
    "滿洲": "滿州",   # 屏東縣滿州鄉 ↔ 對照表滿洲鄉
}

# 跨縣市同名、需按來源縣市區分的特殊對應（來源 → 對照表）
TOWN_MERGE = {   # 2003 年以前 臺南市 中區＋西區 → 對照表中西區
    ("臺南市", "中"): "中西",
    ("臺南市", "西"): "中西",
}
SPECIAL_TOWN = {   # 高雄縣三民鄉 → 現那瑪夏區（與高雄市三民區區別）
    ("高雄縣", "三民"): "那瑪夏",
}

# ===================== 手動指定填色（特例／無選舉資料區） =====================
# 整縣覆蓋：{年份: {縣市: (政黨, 得票率)}}
COUNTY_OVERRIDES = {
    "1992": {
        "金門縣": ("無黨籍及未經政黨推薦", 53.0),   # 金門全縣按無黨籍 53%
        "連江縣": ("中國國民黨", 58.0),             # 連江全縣按國民黨 58%
    },
}
# 指定鄉鎮市區：{年份: {(縣市, 鄉鎮核心名): (政黨, 得票率)}}
TOWN_OVERRIDES = {
    "1992": {
        ("屏東縣", "恆春"): ("中國國民黨", 78.0),   # 恆春鎮按國民黨 78%
        ("台東縣", "蘭嶼"): ("中國國民黨", 78.0),   # 蘭嶼鄉按國民黨 78%
    },
}

# ===================== 繪圖參數 =====================
# 本版不繪製圖例（連同標題），只輸出地圖本體。
# 以下顯示名僅用於「手動指定填色」的訊息列印，不影響資料欄位或著色。
LEG_DISPLAY_NAME = {
    "無黨籍及未經政黨推薦": "無黨籍",
}

# ===================== 通用工具 =====================
def hex2rgb(hx):
    h = hx.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def get_color_by_value(val, stops):
    if isinstance(val, (float, np.floating)) and np.isnan(val):
        return None
    if val < 0:
        return None
    for upper, hx in stops:
        if val <= upper:
            return hx
    return stops[-1][1]


# ===================== 讀取對照表 + 得票資料 =====================
def load_correspondence():
    """回傳 (towns, county_code2name)。
    towns: list of dict {code, county, name, core, color_hex, fill_hex}
    """
    df = pd.read_excel(CORR_XLSX, header=None)
    towns = []
    for i in range(1, len(df)):
        col5 = df.iloc[i, 5]                     # 縣市編碼（本表欄位）
        if pd.isna(df.iloc[i, 0]) or pd.isna(col5):
            continue
        towns.append({
            "code": int(col5),
            "county": "",
            "name": str(df.iloc[i, 8]).strip(),
            "core": "",
            "color_hex": str(df.iloc[i, 1]).strip().upper(),
            "fill_hex": None,
        })

    # 縣市碼表：右側欄（col12=縣市編碼, col13=縣市名）
    county_code2name = {}
    for i in range(1, min(len(df), 30)):
        c = df.iloc[i, 12]
        nm = df.iloc[i, 13]
        if pd.isna(c) or pd.isna(nm):
            continue
        try:
            code = int(float(c))
        except (TypeError, ValueError):
            continue
        county_code2name[code] = str(nm).strip()

    for t in towns:
        n = county_code2name.get(int(t["code"]), "")
        t["county"] = n.translate(VARIANT_CHAR_MAP)   # 統一 臺→台（臺北市→台北市）

    return towns, county_code2name


def norm_town_core(name):
    """鄉鎮市區名 → 正規化核心字（表側用）。"""
    core = re.sub(r"[鄉鎮市區]$", "", str(name).strip())
    core = core.translate(VARIANT_CHAR_MAP)
    core = VARIANT_WORD_MAP.get(core, core)
    return core


def parse_votes_year(xlsx_path):
    """各屆 xlsx（鄉鎮市區級別）：縣市、鄉鎮市區 分列，各政黨得票率並排。
    政黨欄位由表頭動態偵測（欄名以「得票率」結尾）。
    回傳 (data, cand_names, unmatched)
      data: {(target_county, town_core): {party: [rate...]}}（同 key 多列 → 平均）
    """
    df = pd.read_excel(xlsx_path, sheet_name="鄉鎮市區級別")
    df.columns = [str(c) for c in df.columns]
    rate_cols = OrderedDict()
    for col in df.columns:
        if col.endswith("得票率"):
            rate_cols[col[:-3]] = col          # 政黨名 → 得票率欄名
    if not rate_cols:
        raise ValueError(f"{xlsx_path} 未偵測到任何「得票率」欄位")
    cand_names = list(rate_cols.keys())
    data = {}
    unmatched = []

    for _, row in df.iterrows():
        src_county = str(row["縣市"]).strip()
        town = str(row["鄉鎮市區"]).strip()
        target = OLD_COUNTY_MAP.get(src_county)
        if target is None:
            unmatched.append((src_county, town))
            continue
        # 統一 臺→台（臺北市 → 台北市），與 load_correspondence 一致
        target = target.translate(VARIANT_CHAR_MAP)
        core = norm_town_core(town)
        merge = TOWN_MERGE.get((src_county, core))
        if merge:
            core = merge
        core = SPECIAL_TOWN.get((src_county, core), core)
        key = (target, core)
        rates = {}
        for name in cand_names:
            v = row[rate_cols[name]]
            try:
                v = float(str(v).strip().replace("%", ""))
            except (TypeError, ValueError):
                v = float("nan")
            rates[name] = v
        rec = data.setdefault(key, {})
        for name, v in rates.items():
            rec.setdefault(name, []).append(float(v))
        if all(pd.isna(row[rate_cols[n]]) for n in cand_names):
            unmatched.append((src_county, town))

    # 平均（中西區等合併後多列）
    avg_data = {}
    for key, rec in data.items():
        avg_data[key] = {n: float(np.mean(v)) for n, v in rec.items()}
    return avg_data, cand_names, unmatched


# ===================== 單屆繪圖 =====================
def draw_year(year, session_label, date_line, towns):
    """繪製單屆地圖。towns 為共享的對照表（fill_hex 會被覆寫）。"""
    print("=" * 62)
    print(f"  {year} {session_label}立法委員選舉")
    print("=" * 62)

    xlsx_path = os.path.join(DATA_DIR, f"{year}立法委員_政黨鄉鎮得票.xlsx")
    if not os.path.exists(xlsx_path):
        print(f"  ※ 找不到 {xlsx_path}，略過本屆（請先執行抓取程式）")
        return False

    data, cand_names, unmatched = parse_votes_year(xlsx_path)
    print(f"  選舉資料           : {len(data)} 個鄉鎮市區（政黨 {len(cand_names)} 個）")
    if unmatched:
        print(f"  ※ 縣市未對應列 {len(unmatched)} 筆：{unmatched[:10]}")

    # ------------- 政黨 → 色階指派 -------------
    used_schemes = set()
    party_scheme = {}
    for p in LEGEND_ORDER:                    # 已知政黨優先
        if p in cand_names:
            party_scheme[p] = PARTY_SCHEME[p]
            used_schemes.add(PARTY_SCHEME[p])
    for p in cand_names:                      # 未知名政黨依序取用備用色階
        if p not in party_scheme:
            idx = next((s for s in SCHEME_FALLBACK if s not in used_schemes), 5)
            party_scheme[p] = idx
            used_schemes.add(idx)

    # ------------- 建立對照表索引 -------------
    for t in towns:
        t["core"] = norm_town_core(t["name"])

    # ------------- 手動指定填色（特例／無選舉資料區） -------------
    ov = {}
    for county, (party, rate) in COUNTY_OVERRIDES.get(year, {}).items():
        for t in towns:
            if t["county"] == county:
                ov[(t["county"], t["core"])] = {party: rate}
    for key, (party, rate) in TOWN_OVERRIDES.get(year, {}).items():
        ov[key] = {party: rate}
    if ov:
        data.update(ov)
        print(f"  手動指定填色       : {len(ov)} 個鄉鎮市區")
        for (cty, core), rec in sorted(ov.items()):
            (party, rate), = rec.items()
            print(f"      {cty}{core} → {LEG_DISPLAY_NAME.get(party, party)} {rate:g}%")

    # 資料預先按「縣市 → 鄉鎮市區」分層，對照時先比縣市、再比鄉鎮
    data_by_county = {}
    for (county, core), rec in data.items():
        data_by_county.setdefault(county, {})[core] = rec

    # ------------- 統計：領先政黨（先算，用於自適應色階位移） -------------
    win_cnt = {n: 0 for n in cand_names}
    win_rates = []
    for t in towns:
        if (t["county"], t["core"]) not in data:
            continue
        rec = data[(t["county"], t["core"])]
        vals = {n: rec.get(n, float("nan")) for n in cand_names}
        win_name = max(vals, key=lambda n: (vals[n] if not np.isnan(vals[n]) else -1.0))
        win_cnt[win_name] += 1
        win_rates.append(vals[win_name])
    print("  各政黨領先鄉鎮數:")
    for n in cand_names:
        if win_cnt.get(n, 0):
            print(f"      {n}: {win_cnt[n]}")

    min_win = min(win_rates) if win_rates else 0
    legend_start_tier = int(min_win // 5) * 5
    # 自適應色階位移：<35% 鄉鎮數 <15 → 不動；<30% <15 → -5；否則 -10
    shift = pick_shift(win_rates)
    stops = scale_for_shift(shift)
    nb = {t: sum(1 for r in win_rates if r < t) for t in (35, 30, 25)}
    print(f"  領先得票率範圍     : {min_win:.1f}% ~ {max(win_rates):.1f}%"
          f"（圖例自 {legend_start_tier}% 起）")
    print(f"  色階位移           : -{shift}（<35%:{nb[35]} 個、<30%:{nb[30]} 個、"
          f"<25%:{nb[25]} 個鄉鎮 → 基準 {35 - shift}% 起；"
          f"末檔 100 顏色獨立成格並標「XX%以上」）")

    matched_data_keys = []
    no_data_names = []
    for t in towns:
        rec = data_by_county.get(t["county"], {}).get(t["core"])
        if not rec:
            t["fill_hex"] = CANVAS_COLOR   # 無資料區域填背景色（#323232）
            no_data_names.append(t["name"])
            continue
        key = (t["county"], t["core"])
        matched_data_keys.append(key)
        vals = {n: rec.get(n, float("nan")) for n in cand_names}
        win_name = max(vals, key=lambda n: (vals[n] if not np.isnan(vals[n]) else -1.0))
        scheme = stops[party_scheme[win_name]]
        t["fill_hex"] = get_color_by_value(vals[win_name], scheme)

    # 未配對到的資料 key（理論上應為空）
    orphan_keys = set(data.keys()) - set(matched_data_keys)

    print(f"  有資料(填色)       : {len(matched_data_keys)}")
    print(f"  無資料(不著色)     : {len(no_data_names)}")
    if orphan_keys:
        print("  ※ 資料表有但未配對到對照表的 key（該區將不著色）：")
        for k in sorted(orphan_keys):
            print(f"      {k}")

    # ------------- 重著色底圖 -------------
    img = Image.open(COLORFUL_PNG).convert("RGBA")
    arr = np.array(img)
    rgb = arr[..., :3]
    rgb_flat = rgb.reshape(-1, 3)
    uniq, inv = np.unique(rgb_flat, axis=0, return_inverse=True)

    color2fill = {}
    for t in towns:
        if t["fill_hex"]:
            color2fill[hex2rgb(t["color_hex"])] = hex2rgb(t["fill_hex"])

    new_uniq = uniq.copy()
    for i, u in enumerate(uniq):
        f = color2fill.get(tuple(int(x) for x in u))
        if f is not None:
            new_uniq[i] = f
    recolored_flat = new_uniq[inv].reshape(rgb.shape)

    # 合成（Colorful2 為全不透明：鄉鎮色重著色，界線灰與底色保留）
    # 無資料鄉鎮（如 1992 年金門縣＋連江縣，未納入選舉）依正常流程填 #323232
    out_arr = arr.copy()
    out_arr[..., :3] = recolored_flat

    base = Image.fromarray(out_arr).convert("RGB")

    # 資料健檢：至少要有一個鄉鎮市區有領先政黨，否則輸出會是整張底色
    if not any(win_cnt.values()):
        raise SystemExit(f"{year} 無任何領先政黨，請檢查資料。")

    # ------------- 左上角大陸地區留白 -------------
    # 把 BLANK_RECT 矩形區域（含端點）整片蓋成畫布背景色，
    # 使大陸陸塊（灰）與其藍色海岸線一併消失，海面保持連續。
    ImageDraw.Draw(base).rectangle(BLANK_RECT, fill=hex2rgb(CANVAS_COLOR))
    W, H = base.size
    # ------------- 輸出（無圖例版，英文檔名） -------------
    out_png = os.path.join(OUT_DIR, f"legislative_election_{year}_party_lead_map.png")
    os.makedirs(OUT_DIR, exist_ok=True)
    tmp_png = os.path.join(OUT_DIR, f"_tmp_{year}.png")
    for attempt in range(5):
        try:
            base.save(tmp_png)
            os.replace(tmp_png, out_png)
            break
        except OSError:
            if attempt == 4:
                raise
            time.sleep(0.8)
    print(f"  輸出: {out_png}  ({W}×{H}px，無圖例)")
    print(f"     大陸留白矩形: {BLANK_RECT}（填 {CANVAS_COLOR}）\n")
    return True


def main():
    only = [a for a in sys.argv[1:] if a.isdigit()] or [y for y, _, _ in ELECTIONS]
    print("=" * 62)
    print("  1992-2004 五屆立法委員選舉 政黨得票率地圖 批次繪製（無圖例版）")
    print(f"  底圖：{os.path.basename(COLORFUL_PNG)}；色階依各屆領先率自適應位移")
    print(f"  大陸留白矩形：{BLANK_RECT} → {CANVAS_COLOR}")
    print(f"  輸出目錄：{OUT_DIR}")
    print("=" * 62)

    towns, county_code2name = load_correspondence()
    print(f"  對照表鄉鎮市區    : {len(towns)} 個（全縣市 {len(county_code2name)} 個）\n")

    done = []
    for year, session_label, date_line in ELECTIONS:
        if year not in only:
            continue
        if draw_year(year, session_label, date_line, towns):
            done.append(year)

    print("#" * 62)
    print(f"完成 {len(done)}/{len(only)} 屆：{done}")


if __name__ == "__main__":
    main()
