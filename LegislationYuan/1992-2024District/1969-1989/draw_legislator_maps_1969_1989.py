#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
1969-1989 七屆增額立法委員選舉 — 縣市圖＋選區圖（當選人圓圈標註）
================================================================
參考 script/draw_legislator_district_maps_2008_2024.py（選區版）與
script/draw_county_maps_1992_2024.py（縣市版）改寫。

底圖與對照表（County/Legislative/1969-1989/）：
    縣市圖底圖   : Colorful1969 / 1972 / 1980 / 1989.png
                   + Name_Color_Correspondence_25.xlsx（縣市彙總）
                   / Name_Color_Correspondence_27.xlsx（1989 選區彙總）
    選區圖底圖   : 直接用現成的 Colorful1969_district.png / Colorful1972_district.png
                   / Colorful1980_district.png（district_recolor.py 產物；
                   1989 年無現成選區底圖，由本腳本以 27 號對照表自行重著色）

得票資料：data/立委選舉總表_1969_1989.xlsx（工作表「候選人得票」；縣市級明細
    另用「行政區_1969」「行政區_1975」）。資料端為簡體，先轉正體再比對。

兩張圖：
    1) 縣市圖：各縣市以「得票領先政黨」色階上色（35% 起、5% 一階，無圖例）。
       - 1969：省選區內各縣市用「行政區_1969」最高票候選人的政黨＋得票率
         （台北市用選區級政黨合計）。
       - 1975：用「行政區_1975」逐候選人得票合計出各縣市政黨得票率。
       - 1972/1980/1983/1986：縣市級明細缺，同一省選區內各縣市共用該選區
         政黨合計結果（新竹市→新竹縣、嘉義市→嘉義縣）。
       - 1989：全部縣市皆有獨立選區；台北市/高雄市兩選區合計回縣市。
       - 金門、連江：1969 年未辦理（填畫布底色）；1972 起用福建省選區結果。
    2) 選區圖：底色與圖 1 完全相同——各選區以「本選區得票領先政黨＋得票率」
       取同一套色階上色（大陸灰塊等裝飾保持原樣）；然後在選區範圍內標註：
       標題（繁體中文，單一選區不加序號，如「台北市」「台灣省-1」）＋圓角框
       ＋當選人圓圈（只有當選者才畫；圓圈顏色＝政黨色，框內不加文字）。
       標題＋圓角框＋圓圈必須「完整落在本選區色塊內」，並與選區邊界線保持
       數 px 間距；不得壓到其他選區、也不得壓到邊界線。
       圓圈直徑依選區大小自動縮放（TARGET_RATIO×選區短邊，上限 D_MAX），
       選區不夠大時逐級縮小（含縮小字級），直到整塊放進選區為止；
       仍放不下才依序退化為「延伸到鄰近海面」→「最小越界面積」，並印出警告。
       福建省標註固定置於左下角 (229,4152)-(996,4374) 矩形內。
       多個標註之間互不重疊。

政黨認定：
    1986 年民進黨尚未完成法人登記，候選人以「無黨籍（民主進步黨推薦）」參選。
    資料端「政黨（標準化）」已標為「無黨籍（民主進步黨）」，或原文含「民主進步黨」
    卻只記為「無黨籍」者，本腳本一律視同民主進步黨（得票率、領先政黨、圓圈顏色
    全部按民進黨處理）。

輸出（本目錄）：
    {year}年立法委員選舉_縣市得票領先政黨地圖.png
    {year}年立法委員選舉_選區當選標註地圖.png
    {year}年立法委員選舉_台北市(高雄市)放大圖.png
        台北市、高雄市面積過小，主圖內的標註勢必侷促；另出一張放大圖：
        兩市以同一倍率適度放大，只有本市保留政黨色、其餘區域填畫布底色，
        市界以 3px 白色細框框起，市名與當選人圓圈（席次）一律置於白框內，
        不另加任何標題。1989 年兩市各分兩個選區：字體、顏色、底色同其他年份，
        但每區各成一組（「台北市-1／-2」），分放白框左右兩側、市界之外，
        不壓在選區上。

執行：
    py draw_legislator_maps_1969_1989.py            # 全部七屆
    py draw_legislator_maps_1969_1989.py 1969       # 只畫某屆
"""
import math
import os
import re
import sys
import time
from collections import OrderedDict

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LEG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    BASE_DIR))), "County", "Legislative", "1969-1989")
DATA_XLSX = os.path.join(os.path.dirname(BASE_DIR), "data", "立委選舉總表_1969_1989.xlsx")
OUT_DIR = BASE_DIR

CANVAS_COLOR = (50, 50, 50)          # #323232 畫布底色／無資料填色

# 左上角留白框 (x0, y0, x1, y1)：框內只有大陸沿海（灰陸塊＋藍海岸線），
# 以底色整塊蓋掉，避免與台灣本島的政黨配色混淆；台灣本島與金馬附圖都不在框內。
# 設為 None 即保留原樣。
# 2026-11-22（使用者指定）：只套在**主圖（選區當選標註圖）**，且在標註之前蓋。
BLANK_RECT = (0, 0, 1065, 1065)

# 福建省標註固定矩形（左上角、右下角，全解析度座標）
FUJIAN_RECT = (229, 4152, 996, 4374)

# ===================== 各屆設定 =====================
# (年份, 屆別, 縣市圖底圖, 選區圖底圖(None=自行重著色), 對照表套別)
SESSIONS = [
    (1969, "第一屆增選",         "Colorful1969.png", "Colorful1969_district.png", "25"),
    (1972, "第一屆第一次增額",   "Colorful1972.png", "Colorful1972_district.png", "25"),
    (1975, "第一屆第二次增額",   "Colorful1972.png", "Colorful1972_district.png", "25"),
    (1980, "第一屆第三次增額",   "Colorful1980.png", "Colorful1980_district.png", "25"),
    (1983, "第一屆第四次增額",   "Colorful1980.png", "Colorful1980_district.png", "25"),
    (1986, "第一屆第五次增額",   "Colorful1980.png", "Colorful1980_district.png", "25"),
    (1989, "第一屆第六次增額",   "Colorful1989.png", None,                        "27"),
]

# 選區組成：(標註標題, [對照表區域名…], 代表色區域, 資料端選區 key)
DISTRICTS_25 = {
    1969: [
        ("台北市", ["台北市"], "台北市", ("台北市", 0)),
        ("台灣省-1", ["台北縣", "基隆市", "宜蘭縣", "桃園縣", "新竹縣", "新竹市",
                      "苗栗縣", "台中縣", "台中市", "南投縣"], "台北縣", ("台灣省", 1)),
        ("台灣省-2", ["彰化縣", "雲林縣", "嘉義縣", "嘉義市", "台南縣", "台南市",
                      "高雄縣", "高雄市", "屏東縣", "台東縣", "花蓮縣", "澎湖縣"],
         "彰化縣", ("台灣省", 2)),
        # 金門、連江 1969 年未辦理選舉：保留原色、不標註
    ],
    1972: [
        ("台北市", ["台北市"], "台北市", ("台北市", 0)),
        ("台灣省-1", ["台北縣", "基隆市", "宜蘭縣"], "台北縣", ("台灣省", 1)),
        ("台灣省-2", ["桃園縣", "新竹縣", "新竹市", "苗栗縣"], "桃園縣", ("台灣省", 2)),
        ("台灣省-3", ["台中縣", "台中市", "彰化縣", "南投縣"], "台中縣", ("台灣省", 3)),
        ("台灣省-4", ["雲林縣", "嘉義縣", "嘉義市", "台南縣", "台南市"], "雲林縣", ("台灣省", 4)),
        ("台灣省-5", ["高雄縣", "高雄市", "屏東縣", "澎湖縣"], "高雄縣", ("台灣省", 5)),
        ("台灣省-6", ["花蓮縣", "台東縣"], "花蓮縣", ("台灣省", 6)),
        ("福建省", ["金門縣", "連江縣"], "金門縣", ("福建省", 0)),
    ],
}
DISTRICTS_25[1975] = DISTRICTS_25[1972]
DISTRICTS_25[1980] = [
    ("台北市", ["台北市"], "台北市", ("台北市", 0)),
    ("高雄市", ["高雄市"], "高雄市", ("高雄市", 0)),
] + [d for d in DISTRICTS_25[1972] if d[0].startswith("台灣省") or d[0].startswith("福建省")]
DISTRICTS_25[1983] = DISTRICTS_25[1980]
DISTRICTS_25[1986] = DISTRICTS_25[1980]

# 1989：省部分每縣市一區（依 1989.txt 第 1-21 選區順序；對照表鍵名帶「選舉區」）
_PROV_1989 = [
    (1, "台北縣"), (2, "宜蘭縣"), (3, "桃園縣"), (4, "新竹縣"), (5, "苗栗縣"),
    (6, "台中縣"), (7, "彰化縣"), (8, "南投縣"), (9, "雲林縣"), (10, "嘉義縣"),
    (11, "台南縣"), (12, "高雄縣"), (13, "屏東縣"), (14, "台東縣"), (15, "花蓮縣"),
    (16, "澎湖縣"), (17, "基隆市"), (18, "新竹市"), (19, "台中市"), (20, "嘉義市"),
    (21, "台南市"),
]
DISTRICTS_27 = [
    ("台北市-1", ["台北市第1選舉區"], "台北市第1選舉區", ("台北市", 1)),
    ("台北市-2", ["台北市第2選舉區"], "台北市第2選舉區", ("台北市", 2)),
    ("高雄市-1", ["高雄市第1選舉區"], "高雄市第1選舉區", ("高雄市", 1)),
    ("高雄市-2", ["高雄市第2選舉區"], "高雄市第2選舉區", ("高雄市", 2)),
] + [
    (f"台灣省-{n}", [f"{county}選舉區"], f"{county}選舉區", ("台灣省", n))
    for n, county in _PROV_1989
] + [
    ("福建省", ["金門縣選舉區", "連江縣選舉區"], "金門縣選舉區", ("福建省", 0)),
]

# 底圖區域名（對照表）→ 縣市結果來源
COUNTY_OF_REGION_25 = {
    "新竹市": "新竹縣", "嘉義市": "嘉義縣",          # 1982 年前併入所屬縣
    "金門縣": "福建省", "連江縣": "福建省",          # 金連合計一區
}
COUNTY_OF_REGION_27 = {
    "台北市第1選舉區": "台北市", "台北市第2選舉區": "台北市",
    "高雄市第1選舉區": "高雄市", "高雄市第2選舉區": "高雄市",
    "金門縣選舉區": "福建省", "連江縣選舉區": "福建省",
}

# ===================== 簡體 → 正體 =====================
S2T = str.maketrans({
    "台": "台", "湾": "灣", "选": "選", "举": "舉", "区": "區", "县": "縣",
    "义": "義", "云": "雲", "兰": "蘭", "门": "門", "连": "連", "园": "園",
    "东": "東", "国": "國", "党": "黨", "无": "無", "进": "進", "动": "動",
    "劳": "勞", "团": "團", "结": "結", "联": "聯", "农": "農", "渔": "漁",
    "业": "業", "华": "華", "历": "歷", "广": "廣", "丰": "豐",
})

_CN_DIGIT = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
             "六": 6, "七": 7, "八": 8, "九": 9}


def cn2int(s):
    if s.isdigit():
        return int(s)
    if "十" in s:
        a, b = s.split("十", 1)
        return (_CN_DIGIT.get(a, 1) if a else 1) * 10 + (_CN_DIGIT.get(b, 0) if b else 0)
    return _CN_DIGIT.get(s, 0)


def region_key(name):
    """資料端選區名（簡體）→ (地區, 序號)。"""
    s = re.sub(r"\s+", "", str(name).strip().translate(S2T))
    m = re.match(r"^(.*?)第([0-9一二三四五六七八九十]+)選舉區$", s)
    if m:
        return m.group(1).strip(), cn2int(m.group(2))
    m = re.match(r"^(.*?)(?:選舉區|選區)$", s)
    if m:
        return m.group(1).strip(), 0
    return s, 0


def norm_party(std, orig):
    """政黨標準化：民進黨推薦的無黨籍候選人視同民主進步黨。

    1986 年民進黨尚未完成政黨登記，其推薦人選一律以「無黨籍」參選，資料端
    「政黨（標準化）」記為「無黨籍（民主進步黨）」；為穩健起見，只要原文政黨
    字串出現「民主進步黨」而標準化仍為「無黨籍」，也一併視為民主進步黨。
    """
    p = str(std).translate(S2T).strip()
    o = str(orig).translate(S2T)
    if p in ("無黨籍", "無黨籍（民主進步黨）") and "民主進步黨" in o:
        return "民主進步黨"
    return p


# ===================== 政黨色 =====================
# 圓圈用政黨色（沿用 video1948-2004/render_board.py 的 PAL 明色）
PARTY_CIRCLE = {
    "中國國民黨": (0, 176, 240),
    "民主進步黨": (0, 176, 80),
    "無黨籍": (166, 166, 166),
    # 1986 民進黨推薦、以無黨籍參選者：一律視為民進黨（綠色圓圈）
    "無黨籍（民主進步黨）": (0, 176, 80),
    "中國青年黨": (240, 150, 50),
    "中國民主社會黨": (150, 110, 200),
    "工黨": (166, 111, 43),
    "勞動黨": (150, 176, 122),
}
_CIRCLE_FALLBACK = [(214, 124, 140), (200, 168, 140), (176, 152, 205),
                    (235, 168, 92), (126, 190, 196), (120, 90, 65)]


def circle_color(party, extra_assign):
    party = str(party).translate(S2T)
    if party in PARTY_CIRCLE:
        return PARTY_CIRCLE[party]
    if party not in extra_assign:
        extra_assign[party] = _CIRCLE_FALLBACK[len(extra_assign) % len(_CIRCLE_FALLBACK)]
    return extra_assign[party]


# 縣市圖色階（35% 起、5% 一階、末階 85%+；沿用 draw_county_maps_1992_2024.py）
LEVELS = [35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 100]
RAMPS = {
    "中國國民黨": ["#A6E9FF", "#73D9FF", "#40C8FF", "#00C0F4", "#00A2E8", "#0080B8",
                "#006591", "#004B6B", "#003247", "#00283A", "#001F2E", "#010D29"],
    "民主進步黨": ["#E8FFE0", "#CEFFC2", "#C0FFB1", "#A4FF90", "#78FF4F", "#68DE45",
                "#54B337", "#3C8027", "#2B5C1C", "#1D3D13", "#0F210A", "#071A09"],
    "親民黨":   ["#FFC2AA", "#FFA380", "#FF8456", "#FF662B", "#FF4701", "#D93A00",
               "#B33000", "#8D2500", "#6B1D00", "#4D1400", "#3A1000", "#170500"],
    "新黨":     ["#FFE89A", "#FFDD66", "#FFD133", "#FFC700", "#F2B800", "#E0A800",
               "#C79200", "#AD7A00", "#946400", "#4D4900", "#2E2A00", "#161400"],
    "無黨籍":   ["#D9D9D9", "#C9C9C9", "#B6B6B6", "#A0A0A0", "#898989", "#727272",
               "#5B5B5B", "#464646", "#333333", "#232323", "#151515", "#0B0B0B"],
    "中華社會民主黨": ["#F0D9FF", "#DFBFFF", "#CFA0FF", "#BE80FF", "#AB5FF9", "#9A43E8",
                  "#7C34B8", "#612A91", "#481F6B", "#301547", "#1E0D2E", "#100729"],
    "工黨":     ["#F5E8D9", "#E8D2B4", "#D9B98D", "#C99F66", "#B98545", "#A66F2B",
               "#87571F", "#6B4418", "#513411", "#38230B", "#261707", "#170E04"],
    "民主聯盟": ["#FFE0EC", "#FFBDD2", "#FF98B8", "#FF6E9B", "#FF4079", "#F41E5E",
              "#C8164C", "#9E113C", "#750C2D", "#520720", "#380517", "#20030B"],
    "其他政黨": ["#EFFFD9", "#DDF5B4", "#C8E88D", "#B0D966", "#96C845", "#7BB22E",
              "#628F22", "#4C6E19", "#395112", "#28380C", "#1B2508", "#111805"],
}
RAMPS = {k: list(zip(LEVELS, v)) for k, v in RAMPS.items()}

# 資料端政黨（正體化後）→ 色階組
PARTY_RAMP = {
    "中國國民黨": "中國國民黨",
    "民主進步黨": "民主進步黨",
    "無黨籍": "無黨籍",
    # 1986 民進黨推薦、以無黨籍參選者：得票率併入民進黨計算
    "無黨籍（民主進步黨）": "民主進步黨",
    "中國青年黨": "親民黨",          # 橘色系
    "中國民主社會黨": "中華社會民主黨",
    "工黨": "工黨",
    "勞動黨": "工黨",
}
_RAMP_FALLBACK = ["民主聯盟", "新黨", "其他政黨"]
_extra_ramps = {}


def ramp_key(party):
    p = str(party).translate(S2T)
    if p in PARTY_RAMP:
        return PARTY_RAMP[p]
    if p not in _extra_ramps:
        used = set(PARTY_RAMP.values()) | set(_extra_ramps.values())
        _extra_ramps[p] = next((r for r in _RAMP_FALLBACK if r not in used), "其他政黨")
    return _extra_ramps[p]


def ramp_color(rate, key):
    for upper, hx in RAMPS[key]:
        if rate <= upper:
            return hx
    return RAMPS[key][-1][1]


def hex2rgb(hx):
    h = hx.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def lum(rgb):
    r, g, b = rgb
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0


# ===================== 字型 =====================
FONT_CANDIDATES = [
    r"C:\Users\Windows\AppData\Local\Microsoft\Windows\Fonts\gensekigothictw-heavy.ttf",
    r"C:\Windows\Fonts\msjhbd.ttc",
]
_FONT_PATH = None


def font(size):
    global _FONT_PATH
    if _FONT_PATH is None:
        for p in FONT_CANDIDATES:
            if os.path.isfile(p):
                _FONT_PATH = p
                break
        else:
            raise RuntimeError("找不到中文字型")
    return ImageFont.truetype(_FONT_PATH, int(size))


# ===================== 資料讀取 =====================
def load_correspondence(pack):
    path = os.path.join(LEG_DIR, f"Name_Color_Correspondence_{pack}.xlsx")
    sheet = "縣市彙總" if pack == "25" else "選區彙總"
    df = pd.read_excel(path, sheet_name=sheet)
    name_col = "縣市" if pack == "25" else "選舉區"
    out = OrderedDict()
    for _, r in df.iterrows():
        out[str(r[name_col]).strip()] = str(r["顏色 (HEX)"]).strip().upper()
    return out


def load_candidates():
    df = pd.read_excel(DATA_XLSX, sheet_name="候選人得票")
    df = df[df["選區"].notna()].copy()
    df["key"] = df["選區"].map(region_key)
    df["party"] = [norm_party(s, o) for s, o in
                   zip(df["政黨（標準化）"], df["政黨（原文）"])]
    # 非區域選區（山胞、職業團體）排除
    geo = {"台北市", "高雄市", "台灣省", "福建省"}
    df = df[df["key"].map(lambda k: k[0] in geo)]
    df["votes"] = pd.to_numeric(df["得票數"], errors="coerce").fillna(0)
    df["rank"] = pd.to_numeric(df["名次"], errors="coerce")
    # 同名選區在不同屆次劃分不同（如「台灣省第四選舉區」1972-1986 為雲嘉南南、
    # 1989 為新竹縣），必須以「年份＋選區」為鍵，不可跨屆合併
    df["ykey"] = [(int(y), r[0], r[1]) for y, r in zip(df["年份"], df["key"])]
    elected = df[df["是否當選"] == "是"]
    out = {}                       # {(年份, 地區, 序號): [(名次, 政黨), …]}
    for k, g in elected.groupby("ykey"):
        g = g.sort_values("rank")
        out[k] = [(int(r["rank"]) if pd.notna(r["rank"]) else i + 1, r["party"])
                  for i, (_, r) in enumerate(g.iterrows())]
    shares = {}                    # {(年份, 地區, 序號): {政黨: 得票率%}}
    for k, g in df.groupby("ykey"):
        tot = g["votes"].sum()
        if tot <= 0:
            continue
        ps = g.groupby("party")["votes"].sum()
        shares[k] = {p: float(v) / tot * 100.0 for p, v in ps.items()}
    leaders = {}                   # {(年份, 地區, 序號): (政黨, 得票率)}
    for k, ps in shares.items():
        p = max(ps, key=ps.get)
        leaders[k] = (p, float(ps[p]))
    return out, shares, leaders


def load_admin_sheets():
    """行政區_1969（最高票）與 行政區_1975（逐候選人）→ 縣市級結果。"""
    out = {}
    d1 = pd.read_excel(DATA_XLSX, sheet_name="行政區_1969")
    d1 = d1[d1["選區"].map(lambda s: region_key(s)[0] == "台灣省")]
    for _, r in d1.iterrows():
        county = str(r["行政區"]).strip().translate(S2T)
        party = str(r["政黨"]).strip().translate(S2T)
        rate = pd.to_numeric(r["得票率(%)"], errors="coerce")
        if pd.notna(rate):
            out.setdefault("1969", {})[county] = (party, float(rate))
    d2 = pd.read_excel(DATA_XLSX, sheet_name="行政區_1975")
    d2 = d2[d2["政黨"].notna() & d2["行政區"].notna()].copy()
    d2["party"] = d2["政黨"].map(lambda s: str(s).translate(S2T))
    d2["county"] = d2["行政區"].map(lambda s: str(s).strip().translate(S2T))
    d2["votes"] = pd.to_numeric(d2["得票數"], errors="coerce").fillna(0)
    res = {}
    for (county), g in d2.groupby("county"):
        tot = g["votes"].sum()
        if tot <= 0:
            continue
        ps = g.groupby("party")["votes"].sum().astype(float)
        p = max(ps.index, key=lambda k: ps[k])
        res[county] = (p, float(ps[p]) / tot * 100.0)
    out["1975"] = res
    return out


# ===================== 幾何 =====================
def rgb_key(arr):
    return ((arr[..., 0].astype(np.int32) << 16)
            | (arr[..., 1].astype(np.int32) << 8) | arr[..., 2].astype(np.int32))


def largest_component(mask):
    """最大連通區塊 → {bbox, center(內部點), radius}。"""
    if not mask.any():
        return None
    lab, nl = ndi.label(mask)
    sizes = ndi.sum(mask, lab, range(1, nl + 1))
    big = (lab == (int(np.argmax(sizes)) + 1))
    dist = ndi.distance_transform_edt(big)
    cy, cx = np.unravel_index(int(np.argmax(dist)), dist.shape)
    ys, xs = np.nonzero(big)
    return {"bbox": (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())),
            "center": (int(cx), int(cy)),
            "radius": float(dist.max()),
            "pixels": int(big.sum())}


def mainland_exclusion(key, color_keys, is_land=None):
    """同一顏色若在我國陸地上已有區塊，則陸地外的同色區塊（大陸灰塊、
    離島圖框內的中國海岸裝飾等）一律視為應排除的像素。
    例如 1989 底圖大陸灰 #7F7F7F＝台北市第2選舉區。

    2026-11-23 修正：原本用「所有選區色塊最大連通區的外接框」充當本島範圍，
    但選區色塊被邊界線切開，最大連通區其實只是單一縣（1989 年為台東縣一帶），
    導致本島其他縣被誤判為「本島外」而整塊排除——1989 台東縣明明國民黨
    63.74% 領先，縣市圖卻保留底圖原色（紫＝民社党色系）。改用 land_mask()
    算出的陸地遮罩逐區塊判定，只排除真正落在本島外的同色裝飾。
    """
    color_keys = list(color_keys)
    src = np.isin(key, color_keys)
    if not src.any():
        return np.zeros(key.shape, dtype=bool)
    lab, nl = ndi.label(src)
    if is_land is None:
        # 沒有陸地遮罩時保守處理：不排除任何像素（寧可留裝飾，不可誤傷選區）
        return np.zeros(key.shape, dtype=bool)
    inside = np.zeros(nl + 1, dtype=bool)
    for cid, s in enumerate(ndi.find_objects(lab), start=1):
        if s is None:
            continue
        inside[cid] = bool(np.any((lab[s] == cid) & is_land[s]))
    # 每個顏色：陸地上有區塊 → 排除其陸地外區塊
    exclude = np.zeros(key.shape, dtype=bool)
    ids = lab[src]
    cols = key[src]
    comp_ids = np.unique(ids)
    comp_color = {int(cid): int(np.bincount(cols[ids == cid]).argmax())
                  for cid in comp_ids}
    color_inside = {}
    for cid, col in comp_color.items():
        color_inside.setdefault(col, False)
        if inside[cid]:
            color_inside[col] = True
    drop_ids = [cid for cid, col in comp_color.items()
                if color_inside[col] and not inside[cid]]
    if drop_ids:
        exclude = np.isin(lab, drop_ids)
    return exclude


def recolor(arr, color_map, exclude=None):
    """color_map: {原色 hex: 新色 rgb}；exclude 為 True 的像素保持原色。"""
    key = rgb_key(arr)
    uniq, inv = np.unique(key.ravel(), return_inverse=True)
    new_uniq = uniq.copy()
    for i, u in enumerate(uniq):
        s = int(u)
        old = "#%02X%02X%02X" % ((s >> 16) & 255, (s >> 8) & 255, s & 255)
        f = color_map.get(old)
        if f is not None:
            new_uniq[i] = (f[0] << 16) | (f[1] << 8) | f[2]
    out = np.empty(arr.shape, dtype=np.uint8)
    k2 = new_uniq[inv].reshape(key.shape)
    out[..., 0] = (k2 >> 16) & 255
    out[..., 1] = (k2 >> 8) & 255
    out[..., 2] = k2 & 255
    if exclude is not None:
        out[exclude] = arr[exclude]
    return out


def save_png(img, path):
    tmp = path.replace(".png", "_tmp.png")
    for attempt in range(5):
        try:
            img.save(tmp)
            os.replace(tmp, path)
            return
        except OSError:
            if attempt == 4:
                raise
            time.sleep(0.8)


# ===================== 陸地／選區色塊遮罩 =====================
def chroma_mask(arr, thresh=40):
    """飽和色塊遮罩：選區填色都是飽和色，大陸灰塊、圖框裝飾是灰階。"""
    a = arr.astype(np.int16)
    return (a.max(axis=2) - a.min(axis=2)) >= thresh


def land_mask(arr, seed=None, radius=6):
    """台灣本島與主要離島的「陸地」遮罩。

    選區色塊彼此只隔著幾 px 的黑色邊界線，先把色塊向外擴 radius px
    連成一整塊陸地，取最大連通區後再縮回原尺寸。用途：判斷某個同色色塊
    是否落在我國陸地上，避免把大陸灰塊、左下角圖框複本誤認為選區。
    seed：選區色塊（灰色選區 chroma＝0，靠這個補進來）。
    """
    src = chroma_mask(arr)
    if seed is not None:
        src = src | seed
    grown = ndi.maximum_filter(src.astype(np.uint8), size=2 * radius + 1) > 0
    lab, nl = ndi.label(grown)
    if nl == 0:
        return np.zeros(arr.shape[:2], dtype=bool)
    sizes = np.bincount(lab.ravel())
    sizes[0] = 0
    best = (lab == int(np.argmax(sizes))).astype(np.uint8)
    return ndi.minimum_filter(best, size=2 * radius + 1) > 0


def decoration_mask(is_dist, is_land, min_area=50000):
    """裝飾色塊：與某選區同色、卻不在陸地上的大面積色塊（大陸灰塊等）。

    換色階底色時這些像素必須保持原樣，否則大陸會變成某選區的顏色。
    """
    off = is_dist & ~is_land
    if not off.any():
        return np.zeros(off.shape, dtype=bool)
    lab, nl = ndi.label(off)
    sizes = np.bincount(lab.ravel())
    ids = np.nonzero(sizes > min_area)[0]
    ids = ids[ids > 0]
    return np.isin(lab, ids)


# ===================== 選區標註（放置搜尋） =====================
class AnnotationPlacer:
    """把「標題＋圓角框＋當選人圓圈」縮到剛好放進本選區色塊內。

    規則：
      - 標題、圓角框、圓圈整塊都必須落在本選區色塊內，並與邊界線保持
        BORDER px 以上間距（不壓其他選區、不壓邊界線）；
      - 圓圈直徑由選區尺寸決定（TARGET_RATIO × 選區短邊，上限 D_MAX），
        整塊放不下就逐級縮小，直到塞得進去；
      - 各標註之間互不重疊；
      - 福建省等指定固定矩形者，整塊限制在矩形內。
    """

    D_MIN = 16.0          # 圓圈直徑下限（全解析度 px）
    D_TINY = 12.0         # 極小選區才啟用的直徑下限
    FS_MIN = 16.0         # 標題字級下限
    FS_TINY = 12.0        # 極小選區才啟用的字級下限
    D_MAX = 105.0         # 圓圈直徑上限
    TARGET_RATIO = 0.26   # 目標直徑＝選區短邊 × 此比例
    BORDER = 5            # 標註與選區邊界線的最小間距
    SHRINK = 0.90         # 放不下時的縮小倍率
    OCC_PAD = 3           # 已放置標註之間的間隙

    def __init__(self, arr2, anchor_keys, canvas_rgb=CANVAS_COLOR):
        self.key2 = rgb_key(arr2)
        self.H, self.W = self.key2.shape
        self.canvas_key = ((canvas_rgb[0] << 16) | (canvas_rgb[1] << 8)
                           | canvas_rgb[2])
        self.is_dist = np.isin(self.key2,
                               np.array(sorted(anchor_keys), np.int64))
        self.is_land = land_mask(arr2, seed=self.is_dist)
        self.placed = []        # 已放置標註矩形（含間隙）
        self.notes = []         # 放不進選區時的說明
        self._own = {}

    # ---- 選區色塊 ----
    def own_mask(self, own_key):
        """本選區在我國陸地上的色塊（排除大陸灰塊、圖框複本）。

        逐色標記連通區塊：不同顏色即使直接相鄰也不會被併成一塊。
        """
        if own_key in self._own:
            return self._own[own_key]
        mask = np.zeros((self.H, self.W), dtype=bool)
        color = self.key2 == own_key
        if color.any():
            ys, xs = np.nonzero(color)
            y0, y1 = int(ys.min()), int(ys.max())
            x0, x1 = int(xs.min()), int(xs.max())
            sub = color[y0:y1 + 1, x0:x1 + 1]
            lab, nl = ndi.label(sub)
            land_sub = self.is_land[y0:y1 + 1, x0:x1 + 1]
            hits = np.bincount(lab[sub],
                               weights=land_sub[sub].astype(np.float64),
                               minlength=nl + 1)
            keep = hits > 0
            if not keep[1:].any():       # 金門、連江等只出現在圖框內的離島
                keep[:] = True
            ids = np.nonzero(keep)[0]
            mask[y0:y1 + 1, x0:x1 + 1] = np.isin(lab, ids[ids > 0])
        self._own[own_key] = mask
        return mask

    @staticmethod
    def _shrunk(mask, r):
        """向內收 r px（方框侵蝕，快速且保守）。"""
        if r <= 0:
            return mask
        return ndi.minimum_filter(mask.astype(np.uint8), size=2 * r + 1) > 0

    # ---- 尺寸 ----
    @staticmethod
    def _dims(d, per_row, k, label, probe, fs_min=16.0):
        gap, pad = d * 0.16, d * 0.20
        title_fs = max(fs_min, d * 0.60)
        title_h = title_fs * 1.38
        tw = probe.textlength(label, font=font(title_fs))
        rows = math.ceil(k / per_row)
        box_w = per_row * d + (per_row - 1) * gap + 2 * pad
        box_h = rows * d + (rows - 1) * gap + 2 * pad
        return gap, pad, title_fs, title_h, tw, box_w, box_h, rows

    # ---- 位置搜尋 ----
    def _search(self, mask, block_w, block_h, target, bbox, overflow=False):
        """在 bbox 內找矩形左上角。

        overflow=False：只找「整塊完全落在 mask」的位置，回傳 (pos, 0)。
        overflow=True ：允許越界，回傳「壓到 mask 外像素最少」的位置與該像素數。
        兩種模式都以「離 target 最近」作為同分時的取捨。
        """
        bw, bh = int(round(block_w)), int(round(block_h))
        x0, y0, x1, y1 = bbox
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(self.W - 1, int(x1)), min(self.H - 1, int(y1))
        w, h = x1 - x0 + 1, y1 - y0 + 1
        if w < bw or h < bh or w <= 0 or h <= 0:
            return None, None
        A = mask[y0:y1 + 1, x0:x1 + 1].astype(np.int32)
        for px0, py0, px1, py1 in self.placed:      # 已放置標註處視為不可用
            sx0, sy0 = max(0, px0 - x0), max(0, py0 - y0)
            sx1, sy1 = min(w, px1 - x0), min(h, py1 - y0)
            if sx0 < sx1 and sy0 < sy1:
                A[sy0:sy1, sx0:sx1] = 0
        # 積分影像：O(1) 取得每個視窗的可用像素數
        ii = np.zeros((h + 1, w + 1), dtype=np.int32)
        ii[1:, 1:] = A.cumsum(0).cumsum(1)
        s = (ii[bh:, bw:] - ii[:-bh, bw:] - ii[bh:, :-bw] + ii[:-bh, :-bw])
        total = bw * bh
        if overflow:
            bad = total - s
            low = int(bad.min())
            cand = bad == low
            foreign = low
        else:
            cand = s == total
            if not cand.any():
                return None, None
            foreign = 0
        ys, xs = np.nonzero(cand)
        dx = xs + bw / 2.0 - (target[0] - x0)
        dy = ys + bh / 2.0 - (target[1] - y0)
        i = int(np.argmin(dx * dx + dy * dy))
        return (x0 + int(xs[i]), y0 + int(ys[i])), foreign

    # ---- 放置 ----
    def place(self, geo, label, elected, own_rgb, fill_rgb, extra_assign, img,
              fixed_rect=None):
        """搜尋位置並繪製；回傳是否「整塊完整落在本選區內」。"""
        k = len(elected)
        if k == 0:
            return True
        own_key = (own_rgb[0] << 16) | (own_rgb[1] << 8) | own_rgb[2]
        own = self.own_mask(own_key)
        probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        max_per_row = min(k, 5)

        # ---- 固定矩形（福建省）：標題＋框都限制在矩形內 ----
        if fixed_rect is not None:
            return self._place_in_rect(label, elected, fill_rgb, extra_assign,
                                       img, fixed_rect, own, probe, k,
                                       max_per_row)

        x0, y0, x1, y1 = geo["bbox"]
        bw, bh = x1 - x0 + 1, y1 - y0 + 1
        d0 = min(self.D_MAX, max(self.D_MIN,
                                 self.TARGET_RATIO * min(bw, bh)))
        target = geo["center"]

        # 1) 要求與邊界留足間距；塞不下才逐級放寬（仍完全不碰其他選區）
        for margin in (self.BORDER, max(2, self.BORDER // 2), 1):
            if self._try(self._shrunk(own, margin), geo["bbox"], target, d0,
                         self.D_MIN, self.FS_MIN, max_per_row, k, label,
                         elected, fill_rgb, extra_assign, img, probe):
                return True

        # 2) 仍不行就把圓圈與字級再縮一檔，優先「完整留在選區內」
        if self._try(own, geo["bbox"], target, self.D_MIN, self.D_TINY,
                     self.FS_TINY, max_per_row, k, label, elected,
                     fill_rgb, extra_assign, img, probe):
            self.notes.append(f"{label} 選區過小，已縮小圓圈與字級以放進選區")
            return True

        # 3) 選區太小：允許跨到海面（仍不壓其他選區色塊）
        sea = self.key2 == self.canvas_key
        wide = (x0 - 60, y0 - 60, x1 + 60, y1 + 60)
        for d_hi, d_lo, fs in ((d0, self.D_MIN, self.FS_MIN),
                               (self.D_MIN, self.D_TINY, self.FS_TINY)):
            if self._try(own | sea, wide, target, d_hi, d_lo, fs,
                         max_per_row, k, label, elected, fill_rgb,
                         extra_assign, img, probe):
                self.notes.append(f"{label} 選區過小，標註延伸到鄰近海面")
                return True

        # 4) 仍放不下：允許小幅越界，但取「壓到本選區外最少」的落點
        ok = self._try_best(own, wide, target, d0, max_per_row, k, label,
                            elected, fill_rgb, extra_assign, img, probe)
        self.notes.append(f"{label} 選區過小，標註已縮到最小仍略為越界")
        return ok

    def _place_in_rect(self, label, elected, fill_rgb, extra_assign, img,
                       rect, own, probe, k, max_per_row):
        fx0, fy0, fx1, fy1 = rect
        region = np.zeros((self.H, self.W), dtype=bool)
        region[fy0:fy1 + 1, fx0:fx1 + 1] = True
        mask = region & (own | (self.key2 == self.canvas_key))
        target = ((fx0 + fx1) / 2.0, (fy0 + fy1) / 2.0)
        d0 = min(self.D_MAX, max(self.D_MIN, self.TARGET_RATIO
                                 * min(fx1 - fx0, fy1 - fy0)))
        if self._try(mask, rect, target, d0, self.D_MIN, self.FS_MIN,
                     max_per_row, k, label, elected, fill_rgb,
                     extra_assign, img, probe):
            return True
        self.notes.append(f"{label} 固定矩形內放不下，已縮至最小")
        return self._try_best(mask, rect, target, d0, max_per_row, k, label,
                              elected, fill_rgb, extra_assign, img, probe)

    def _try(self, mask, bbox, target, d_hi, d_lo, fs_min, max_per_row, k,
             label, elected, fill_rgb, extra_assign, img, probe):
        """由大到小試圓圈直徑，找到「完整落在 mask 內」的位置就畫。"""
        d = d_hi
        while d >= d_lo - 1e-6:
            for per_row in range(max_per_row, 0, -1):
                gap, pad, tfs, th, tw, box_w, box_h, rows = self._dims(
                    d, per_row, k, label, probe, fs_min)
                block_w, block_h = max(box_w, tw), th + box_h
                pos, _ = self._search(mask, block_w, block_h, target, bbox)
                if pos is None:
                    continue
                self._draw(img, label, elected, fill_rgb, extra_assign,
                           pos[0], pos[1], d, gap, pad, tfs, th, box_w, box_h,
                           block_w, per_row)
                return True
            d *= self.SHRINK
        return False

    def _try_best(self, mask, bbox, target, d0, max_per_row, k, label,
                  elected, fill_rgb, extra_assign, img, probe):
        """允許越界時的兜底：在越界比例可接受的前提下優先較大的圓圈。"""
        best = None
        d = d0
        while d >= self.D_TINY - 1e-6:
            for per_row in range(max_per_row, 0, -1):
                gap, pad, tfs, th, tw, box_w, box_h, rows = self._dims(
                    d, per_row, k, label, probe, self.FS_TINY)
                block_w, block_h = max(box_w, tw), th + box_h
                pos, foreign = self._search(mask, block_w, block_h, target,
                                            bbox, overflow=True)
                if pos is None:
                    continue
                ratio = foreign / float(max(1, int(block_w) * int(block_h)))
                if ratio <= 0.02:            # 幾乎不越界就直接用
                    self._draw(img, label, elected, fill_rgb, extra_assign,
                               pos[0], pos[1], d, gap, pad, tfs, th, box_w,
                               box_h, block_w, per_row)
                    return True
                if best is None or ratio < best[0]:
                    best = (ratio, pos, d, gap, pad, tfs, th, box_w, box_h,
                            block_w, per_row)
            d *= self.SHRINK
        if best is None:
            return False
        _, pos, d, gap, pad, tfs, th, box_w, box_h, block_w, per_row = best
        self._draw(img, label, elected, fill_rgb, extra_assign,
                   pos[0], pos[1], d, gap, pad, tfs, th, box_w, box_h,
                   block_w, per_row)
        return False

    def _draw(self, img, label, elected, fill_rgb, extra_assign,
              bx0, by0, d, gap, pad, title_fs, title_h, box_w, box_h,
              block_w, per_row):
        dr = ImageDraw.Draw(img)
        block_h = title_h + box_h
        # 記錄已佔用矩形（避免標註互相重疊）
        self.placed.append((int(bx0) - self.OCC_PAD, int(by0) - self.OCC_PAD,
                            int(bx0 + block_w) + self.OCC_PAD,
                            int(by0 + block_h) + self.OCC_PAD))
        cx = bx0 + block_w / 2.0
        # 標題：依選區色塊亮度取深／淺字，並加反向描邊
        ink = (26, 26, 26) if lum(fill_rgb) > 0.55 else (250, 250, 250)
        stroke = (250, 250, 250) if lum(fill_rgb) > 0.55 else (26, 26, 26)
        f_title = font(title_fs)
        sw = max(2, int(round(title_fs * 0.07)))
        dr.text((cx, by0 + title_h / 2.0), label, font=f_title, fill=ink,
                anchor="mm", stroke_width=sw, stroke_fill=stroke)
        # 圓角框
        box_x0, box_y0 = cx - box_w / 2.0, by0 + title_h
        dr.rounded_rectangle([box_x0, box_y0, box_x0 + box_w, box_y0 + box_h],
                             radius=d * 0.42, outline=(10, 10, 10),
                             width=max(2, int(round(d * 0.045))))
        # 當選人圓圈（僅當選者；顏色＝政黨色；框內不加文字）
        lw = max(2, int(round(d * 0.055)))
        for i, (rank, party) in enumerate(elected):
            r, c = divmod(i, per_row)
            ex = box_x0 + pad + c * (d + gap) + d / 2.0
            ey = box_y0 + pad + r * (d + gap) + d / 2.0
            col = circle_color(party, extra_assign)
            dr.ellipse([ex - d / 2, ey - d / 2, ex + d / 2, ey + d / 2],
                       fill=col, outline=(10, 10, 10), width=lw)


# ===================== 直轄市放大圖 =====================
# 台北市（206×271 px）、高雄市（約 150×270 px）在 3203×4404 的主圖上僅佔
# 一小塊，標題＋圓圈塞進去必然侷促。另出一張放大圖：以固定倍率適度放大，
# 只有本市保留政黨色、其餘區域一律填畫布底色，市界以 3px 白色細框框起，
# 市名與當選人圓圈（席次）一律放在白框「裡面」，不加任何標題。
# 1989 年台北市／高雄市各分兩個選區：字體、顏色、底色與其他年份完全一致，
# 只是每區各成一組（「台北市-1」「台北市-2」），分別擺在白框左右兩側、
# 市界之外，不會壓在選區上；第 1 區在左、第 2 區在右，各自對齊所屬選區
# 的垂直中心。
ZOOM_CITY_PREFIXES = ("台北市", "高雄市")
ZOOM_TARGET = 900        # 放大後長邊目標（px）
ZOOM_MARGIN = 40         # 來源裁切四周留邊（px）
ZOOM_FRAME_PAD = 16      # 白色外框與市界的間距（放大後 px）
ZOOM_FRAME_W = 3         # 白色外框線寬（px）
ZOOM_INSET = 22          # 框內距白框的留白
ZOOM_OUTER = 26          # 白框外再留的畫布邊
ZOOM_D_MAX = 64.0        # 圓圈直徑
ZOOM_PER_ROW = 6         # 單選區每列圓圈上限
ZOOM_NAME_H = 76         # 市名文字高度
ZOOM_NAME_GAP = 10       # 市名與圓圈框之間的間距
# 多選區（1989）用：每個選區一組「選區名＋席次」，分放白框左右兩側，
# 不壓在市界上；字體、顏色、底色與單選區年份完全一致（白字、無底板）。
ZOOM_SUB_PER_ROW = 3     # 分區標註每列圓圈上限（6 席 → 3×2）
ZOOM_SIDE_GAP = 54       # 標註欄與市界之間的間距
ZOOM_SIDE_PAD = 24       # 標註欄距白框內緣的留白


def _balanced_rows(k, max_per_row):
    """把 k 個圓圈平均分配到最少列（8 → 4+4，而非 6+2）。"""
    rows = max(1, math.ceil(k / float(max_per_row)))
    return max(1, math.ceil(k / float(rows)))


def _zoom_group_size(k, d, per_row):
    gap, pad = d * 0.16, d * 0.30
    rows = max(1, math.ceil(k / float(per_row)))
    box_w = per_row * d + (per_row - 1) * gap + 2 * pad
    box_h = rows * d + (rows - 1) * gap + 2 * pad
    return gap, pad, box_w, box_h, rows


def _zoom_draw_group(dr, x, y, elected, extra_assign, d, per_row,
                     edge=(10, 10, 10)):
    gap, pad, box_w, box_h, rows = _zoom_group_size(len(elected), d, per_row)
    dr.rounded_rectangle([x, y, x + box_w, y + box_h], radius=d * 0.42,
                         outline=edge, width=max(2, int(round(d * 0.05))))
    lw = max(2, int(round(d * 0.06)))
    for i, (rank, party) in enumerate(elected):
        r, c = divmod(i, per_row)
        ex = x + pad + c * (d + gap) + d / 2.0
        ey = y + pad + r * (d + gap) + d / 2.0
        col = circle_color(party, extra_assign)
        dr.ellipse([ex - d / 2, ey - d / 2, ex + d / 2, ey + d / 2],
                   fill=col, outline=(10, 10, 10), width=lw)
    return box_w, box_h


def _upmask(mask, w, h):
    """把布林遮罩放大到成圖尺寸（最近鄰，保持邊界硬朗）。"""
    return np.array(Image.fromarray((mask * 255).astype(np.uint8))
                    .resize((w, h), Image.NEAREST)) > 127


def _place_band(p):
    """單一選區：市名＋席次放在白框下緣新闢的空白帶裡。"""
    rx0, ry0, rx1, ry1 = p["rect"]
    iw, ih = p["info_w"], p["info_h"]
    if rx1 - rx0 < iw + 2 * ZOOM_INSET:
        extra = (iw + 2 * ZOOM_INSET - (rx1 - rx0)) / 2.0
        rx0 -= extra
        rx1 += extra
    ry1 = ry1 + ZOOM_INSET + ih + ZOOM_INSET
    p["rect"] = [rx0, ry0, rx1, ry1]
    p["blocks"] = []
    p["band"] = {"x": rx0 + (rx1 - rx0 - iw) / 2.0,
                 "y": ry1 - ZOOM_INSET - ih, "w": iw,
                 "label": p["city"], "elected": p["elected"],
                 "bw": p["box_w"], "per_row": p["per_row"], "d": ZOOM_D_MAX}


def _place_side_blocks(p, probe, name_font):
    """多選區（1989）：每區一組「台北市-1／-2 ＋ 該區席次」，分放白框左右兩側。

    形制與單選區年份一致（白字、無底板、深色畫布底），只是位置改到市界之外，
    不會壓在選區上；第 1 選舉區在左、第 2 選舉區在右，並各對齊自己那一區的
    垂直中心（仍是上 1 下 2）。
    """
    rx0, ry0, rx1, ry1 = p["rect"]
    fh = ry1 - ry0
    blocks = []
    for g in p["groups"]:
        k = len(g["elected"])
        per_row = _balanced_rows(k, ZOOM_SUB_PER_ROW)
        _, _, bw, bh, _ = _zoom_group_size(k, ZOOM_D_MAX, per_row)
        blocks.append({
            "label": g["label"], "elected": g["elected"],
            "per_row": per_row, "bw": bw, "bh": bh,
            "w": max(bw, float(probe.textlength(g["label"], font=name_font))),
            "h": ZOOM_NAME_H + ZOOM_NAME_GAP + bh,
        })

    left, right = blocks[0], blocks[1:]
    lw = left["w"] + ZOOM_SIDE_GAP
    rw = (max(b["w"] for b in right) + ZOOM_SIDE_GAP) if right else 0.0
    if fh < max(b["h"] for b in blocks) + 2 * ZOOM_INSET:   # 標註比圖高 → 往下延伸
        fh = max(b["h"] for b in blocks) + 2 * ZOOM_INSET
        ry1 = ry0 + fh
    p["rect"] = [rx0 - lw, ry0, rx1 + rw, ry1]

    def _y(block, idx):
        """對齊該選區自身色塊的垂直中心，超界就夾回框內。"""
        m = p["msks"][idx]
        ys = np.nonzero(m.any(axis=1))[0] if m.any() else None
        cy = (ys.min() + ys.max()) / 2.0 if ys is not None else fh / 2.0
        y = cy - block["h"] / 2.0
        return max(ry0 + ZOOM_INSET, min(y, ry1 - ZOOM_INSET - block["h"]))

    left["x"] = rx0 - lw + ZOOM_SIDE_PAD
    left["y"] = _y(left, 0)
    for j, b in enumerate(right):
        b["x"] = rx1 + rw - ZOOM_SIDE_PAD - b["w"]
        b["y"] = _y(b, j + 1)
    p["blocks"] = blocks
    p["band"] = None


def draw_zoom_map(year, session_label, districts, corr, arr2, placer, data,
                  extra_assign, out_dir):
    """台北市／高雄市放大圖；回傳輸出路徑（無直轄市選區時回傳 None）。"""
    groups = OrderedDict()
    for label, counties, anchor, dkey in districts:
        for city in ZOOM_CITY_PREFIXES:
            if label.startswith(city):
                groups.setdefault(city, []).append((label, anchor, dkey))
    if not groups:
        return None

    H, W = arr2.shape[:2]
    base_col = np.array(CANVAS_COLOR, dtype=np.uint8)

    panels = []
    for city, items in groups.items():
        union = np.zeros((H, W), dtype=bool)
        glist = []
        for label, anchor, dkey in items:
            rgb = hex2rgb(corr[anchor])
            ckey = (rgb[0] << 16) | (rgb[1] << 8) | rgb[2]
            union |= placer.own_mask(ckey)
            e = data["elected"].get((year,) + dkey, []) if dkey else []
            if e:
                glist.append({"label": label, "key": ckey, "elected": e})
        if not union.any():
            print(f"    ※ 警告：放大圖找不到 {city} 色塊")
            continue
        if not glist:
            continue
        elected = [x for g in glist for x in g["elected"]]

        # 底圖上偶有零星同色雜點（抗鋸齒邊），會把裁切範圍整個撐大，
        # 只保留面積夠大的連通塊（本島色塊＋離島）。
        _lab, _n = ndi.label(union)
        if _n > 1:
            _sz = np.bincount(_lab.ravel())
            _sz[0] = 0
            union = np.isin(_lab, np.nonzero(_sz >= max(80, _sz.max() * 0.02))[0])

        ys, xs = np.nonzero(union)
        ux0, uy0 = int(xs.min()), int(ys.min())
        ux1, uy1 = int(xs.max()), int(ys.max())
        cx0, cy0 = max(0, ux0 - ZOOM_MARGIN), max(0, uy0 - ZOOM_MARGIN)
        cx1, cy1 = min(W - 1, ux1 + ZOOM_MARGIN), min(H - 1, uy1 + ZOOM_MARGIN)
        # 只有本市保留原色：市界黑線／選區界白線保留，鄰縣色塊一律刷成底色，
        # 免得市界邊上漏出一小條鄰縣顏色。
        crop = arr2[cy0:cy1 + 1, cx0:cx1 + 1]
        here = union[cy0:cy1 + 1, cx0:cx1 + 1]
        grown = ndi.binary_dilation(union, iterations=2)[cy0:cy1 + 1,
                                                         cx0:cx1 + 1]
        line = (crop.max(axis=2) <= 70) | (crop.min(axis=2) >= 225)
        keep = here | (grown & ~here & line)
        sub = np.where(keep[..., None], crop, base_col)
        panels.append({
            "city": city, "img": Image.fromarray(sub),
            "groups": glist, "elected": elected,
            "mcity": here,
            "mper": [placer.own_mask(g["key"])[cy0:cy1 + 1, cx0:cx1 + 1]
                     for g in glist],
            "bbox": (ux0 - cx0, uy0 - cy0, ux1 - cx0, uy1 - cy0),
        })

    if not panels:
        return None

    # 共同倍率：兩市維持同一比例尺
    scale = ZOOM_TARGET / float(max(max(p["img"].width, p["img"].height)
                                    for p in panels))
    name_font = font(60)
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8), CANVAS_COLOR))
    for p in panels:
        im = p["img"]
        w, h = int(round(im.width * scale)), int(round(im.height * scale))
        p["up"] = im.resize((w, h), Image.LANCZOS)
        s = w / float(im.width)
        bx0, by0, bx1, by1 = p["bbox"]
        p["rect"] = [bx0 * s - ZOOM_FRAME_PAD, by0 * s - ZOOM_FRAME_PAD,
                     (bx1 + 1) * s + ZOOM_FRAME_PAD,
                     (by1 + 1) * s + ZOOM_FRAME_PAD]
        p["msk"] = _upmask(p["mcity"], w, h)
        p["msks"] = [_upmask(m, w, h) for m in p["mper"]]
        if len(p["groups"]) == 1:
            # 單一選區：市名＋席次 → 白框下緣空白帶
            k = len(p["elected"])
            p["per_row"] = _balanced_rows(k, ZOOM_PER_ROW)
            _, _, p["box_w"], p["box_h"], _ = _zoom_group_size(
                k, ZOOM_D_MAX, p["per_row"])
            p["info_w"] = max(p["box_w"],
                              float(probe.textlength(p["city"], font=name_font)))
            p["info_h"] = ZOOM_NAME_H + ZOOM_NAME_GAP + p["box_h"]

    for p in panels:
        if len(p["groups"]) == 1:
            _place_band(p)
        else:
            _place_side_blocks(p, probe, name_font)

    M = ZOOM_OUTER
    for p in panels:
        rx0, ry0, rx1, ry1 = p["rect"]
        p["panel_w"] = int(math.ceil(rx1 - rx0)) + 2 * M
        p["panel_h"] = int(math.ceil(ry1 - ry0)) + 2 * M
        p["ox"], p["oy"] = M - rx0, M - ry0

    gap = 40
    total_w = max(p["panel_w"] for p in panels) + 2 * M
    total_h = sum(p["panel_h"] for p in panels) + gap * (len(panels) - 1) + 2 * M
    canvas = Image.new("RGB", (total_w, total_h), CANVAS_COLOR)
    dr = ImageDraw.Draw(canvas)

    y = M
    for p in panels:
        px = (total_w - p["panel_w"]) // 2
        canvas.paste(p["up"], (int(round(px + p["ox"])),
                               int(round(y + p["oy"]))))
        rx0, ry0, rx1, ry1 = p["rect"]
        dr.rectangle([px + M, y + M, px + M + (rx1 - rx0), y + M + (ry1 - ry0)],
                     outline=(255, 255, 255), width=ZOOM_FRAME_W)
        ox, oy = px + p["ox"], y + p["oy"]

        if p["blocks"]:                      # 多選區：左右兩側
            for b in p["blocks"]:
                ax, ay = ox + b["x"], oy + b["y"]
                dr.text((ax + b["w"] / 2.0, ay), b["label"], font=name_font,
                        fill=(255, 255, 255), anchor="ma")
                _zoom_draw_group(dr, ax + (b["w"] - b["bw"]) / 2.0,
                                 ay + ZOOM_NAME_H + ZOOM_NAME_GAP,
                                 b["elected"], extra_assign, ZOOM_D_MAX,
                                 b["per_row"])
        else:                                # 單一選區：框內空白帶
            b = p["band"]
            ax, ay = ox + b["x"], oy + b["y"]
            dr.text((ax + b["w"] / 2.0, ay), b["label"], font=name_font,
                    fill=(255, 255, 255), anchor="ma")
            _zoom_draw_group(dr, ax + (b["w"] - b["bw"]) / 2.0,
                             ay + ZOOM_NAME_H + ZOOM_NAME_GAP,
                             b["elected"], extra_assign, b["d"], b["per_row"])
        y += p["panel_h"] + gap

    names = "".join(p["city"] for p in panels)
    path = os.path.join(out_dir, f"{year}年立法委員選舉_{names}放大圖.png")
    save_png(canvas, path)
    return path


# ===================== 單屆繪圖 =====================
def draw_year(year, session_label, base_png, district_png, pack, data, admin,
              base_cache):
    print("=" * 64)
    print(f"  {year} {session_label}立法委員選舉")
    print("=" * 64)

    corr = load_correspondence(pack)
    if pack == "25":
        districts = DISTRICTS_25[year]
        county_of_region = dict(COUNTY_OF_REGION_25)
        for name in corr:
            county_of_region.setdefault(name, name)
    else:
        districts = DISTRICTS_27
        county_of_region = dict(COUNTY_OF_REGION_27)
        for name in corr:
            county_of_region.setdefault(name, name)

    # 標籤：同一地區僅一個選區時不加序號（如「台北市」「福建省」）
    prefix_cnt = {}
    for label, _, _, _ in districts:
        prefix = label.rsplit("-", 1)[0] if "-" in label else label
        prefix_cnt[prefix] = prefix_cnt.get(prefix, 0) + 1
    labels = {}
    for label, _, _, _ in districts:
        prefix = label.rsplit("-", 1)[0] if "-" in label else label
        labels[label] = prefix if prefix_cnt[prefix] == 1 else label

    key, arr = base_cache[base_png]["key"], base_cache[base_png]["arr"]

    # ---- 縣市級結果（政黨, 得票率）----
    # 優先序：行政區明細（1969/1975）→ 所屬選區的政黨合計結果
    county_dkey = {}
    for label, counties, anchor, dkey in districts:
        for c in counties:
            county_dkey.setdefault(c, dkey)
    county_res = {}
    for region in corr:
        county = county_of_region.get(region, region)
        if county == "福建省" and year == 1969:
            county_res[region] = None          # 1969 金門、連江未選舉
            continue
        res = admin.get(str(year), {}).get(county)
        if res is None:
            dkey = county_dkey.get(region)
            res = data["leaders"].get((year,) + dkey) if dkey else None
        county_res[region] = res

    # ---- 圖 1：縣市領先政黨色階圖 ----
    color_map = {}
    for region, hx in corr.items():
        res = county_res[region]
        fill = CANVAS_COLOR if res is None else \
            hex2rgb(ramp_color(res[1], ramp_key(res[0])))
        color_map[hx] = fill
    # 大陸灰色若與某縣市/選區同色（1989 #7F7F7F＝台北市第2），保持原色不重上
    src_keys = {(hex2rgb(hx)[0] << 16) | (hex2rgb(hx)[1] << 8) | hex2rgb(hx)[2]
                for hx in corr.values()}
    # 先用選區色塊當種子算「我國陸地」遮罩，排除大陸灰塊等裝飾；
    # 不可改用單一连通區外接框——各選區被邊界線切開，會誤傷本島縣市。
    src_mask = np.isin(key, np.array(sorted(src_keys), np.int64))
    is_land = land_mask(arr, seed=src_mask)
    excl1 = mainland_exclusion(key, src_keys, is_land=is_land)
    out1 = Image.fromarray(recolor(arr, color_map, exclude=excl1))
    p1 = os.path.join(OUT_DIR, f"{year}年立法委員選舉_縣市得票領先政黨地圖.png")
    save_png(out1, p1)

    win_cnt = {}
    for region, res in county_res.items():
        if res:
            win_cnt[res[0]] = win_cnt.get(res[0], 0) + 1
    print("  縣市領先政黨:", {p: c for p, c in sorted(win_cnt.items(), key=lambda kv: -kv[1])})
    print(f"  輸出: {os.path.basename(p1)}")

    # ---- 圖 2：選區底圖＋當選人圓圈標註 ----
    # 選區底色＝圖 1 同一套政黨色階（各選區依自己的領先政黨＋得票率取色）
    fill_of = {}
    for label, counties, anchor, dkey in districts:
        res = data["leaders"].get((year,) + dkey)
        fill_of[corr[anchor]] = (hex2rgb(CANVAS_COLOR) if res is None
                                 else hex2rgb(ramp_color(res[1],
                                                         ramp_key(res[0]))))
    if district_png:
        arr2_pal = np.array(Image.open(os.path.join(LEG_DIR, district_png)).convert("RGB"))
    else:
        # 1989：以 27 號對照表自行重著色（各選區一色；福建省併為金門色）
        color_map2 = {}
        for label, counties, anchor, dkey in districts:
            ahex = corr[anchor]
            for c in counties:
                color_map2[corr[c]] = hex2rgb(ahex)
        arr2_pal = recolor(arr, color_map2, exclude=excl1)

    anchor_keys = set()
    for _, _, anchor, _ in districts:
        rgb = hex2rgb(corr[anchor])
        anchor_keys.add((rgb[0] << 16) | (rgb[1] << 8) | rgb[2])

    # 先以「一區一色」的底圖辨識選區（色階重上後各區可能同色，無法辨識）
    placer = AnnotationPlacer(arr2_pal, anchor_keys)
    # 換成色階底色；大陸灰塊等裝飾色塊保持原樣
    # 先套縣市級色階（讓圖框內的離島複本與圖 1 一致），再以選區級色階覆蓋
    fill_map = dict(color_map)
    fill_map.update(fill_of)
    decor = decoration_mask(placer.is_dist, placer.is_land)
    arr2 = recolor(arr2_pal, fill_map, exclude=decor)

    extra_assign = {}
    n_ann = 0
    out2_img = Image.fromarray(arr2)
    if BLANK_RECT:                        # 蓋掉左上角的大陸沿海（在標註之前）
        ImageDraw.Draw(out2_img).rectangle(BLANK_RECT, fill=CANVAS_COLOR)
    # 先算各選區幾何，按「區塊大小升序」放置：小選區（被包夾者）優先挑位
    jobs = []
    for label, counties, anchor, dkey in districts:
        ahex = corr[anchor]
        rgb = hex2rgb(ahex)
        elected = data["elected"].get((year,) + dkey, []) if dkey else []
        if not elected:
            continue
        own_key = (rgb[0] << 16) | (rgb[1] << 8) | rgb[2]
        # 幾何一律取「陸地上的本選區色塊」，避免把大陸灰塊當成選區
        geo = largest_component(placer.own_mask(own_key))
        if geo is None:
            print(f"    ※ 警告：{labels[label]} 在底圖上找不到色塊")
            continue
        fixed = FUJIAN_RECT if label.startswith("福建省") else None
        jobs.append((geo["pixels"], geo, labels[label], elected, rgb,
                     fill_of[ahex], fixed))
    for _, geo, disp, elected, rgb, fill_rgb, fixed in \
            sorted(jobs, key=lambda t: t[0]):
        if placer.place(geo, disp, elected, rgb, fill_rgb, extra_assign,
                        out2_img, fixed_rect=fixed):
            n_ann += 1
    for note in placer.notes:
        print(f"    ※ {note}")

    out2 = out2_img
    p2 = os.path.join(OUT_DIR, f"{year}年立法委員選舉_選區當選標註地圖.png")
    save_png(out2, p2)
    print(f"  選區標註: {n_ann}/{len(jobs)} 區完整落在選區內")
    print(f"  輸出: {os.path.basename(p2)}")

    # ---- 圖 3：台北市／高雄市 放大圖 ----
    p3 = draw_zoom_map(year, session_label, districts, corr, arr2, placer,
                       data, extra_assign, OUT_DIR)
    if p3:
        print(f"  輸出: {os.path.basename(p3)}")
    print()
    return True


def main():
    only = [int(a) for a in sys.argv[1:] if a.isdigit()]
    print("=" * 64)
    print("  1969-1989 七屆增額立法委員選舉 — 縣市圖＋選區當選標註圖")
    print("=" * 64)

    elected, shares, leaders = load_candidates()
    admin = load_admin_sheets()
    data = {"elected": elected, "shares": shares, "leaders": leaders}

    base_cache = {}
    for _, _, base_png, _, _ in SESSIONS:
        if base_png in base_cache:
            continue
        arr = np.array(Image.open(os.path.join(LEG_DIR, base_png)).convert("RGB"))
        base_cache[base_png] = {"arr": arr, "key": rgb_key(arr)}
        print(f"  底圖 {base_png}: {arr.shape[1]}×{arr.shape[0]}")

    done = []
    for year, session_label, base_png, district_png, pack in SESSIONS:
        if only and year not in only:
            continue
        if draw_year(year, session_label, base_png, district_png, pack,
                     data, admin, base_cache):
            done.append(year)

    print("#" * 64)
    print(f"完成 {len(done)} 屆：{done}")
    print(f"輸出目錄：{OUT_DIR}")


if __name__ == "__main__":
    main()
