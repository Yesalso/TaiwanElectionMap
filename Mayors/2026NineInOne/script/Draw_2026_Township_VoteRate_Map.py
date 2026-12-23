#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
2026 九合一選舉 —— 各鄉鎮市區「得票領先候選人所屬政黨」得票率地圖
====================================================================
底圖：內政部 115 年村里界 SHP（1150817，coastOSM WGS84 版）
    SHP&JSON/coast115_osm/out/115/VILLAGE_NLSC_1150817_coastOSM_wgs84.shp
    以村里圖斑 dissolve 到鄉鎮市區作為填色單位；無村里名圖斑與遠海碎塊
    依下方規則清理。版面沿用舊圖：主島置於右側、左側圖例下方堆疊
    澎湖／金門（含右下烏坵小框）／連江三個附圖框，主島右上另保留
    基隆外海三島小框。

資料來源：
    Mayors/2026NineInOne/Get_data/2026九合一_县市得票/*_2026县市长选举.xlsx
    工作表「乡镇市区得票」；欄位：县市名称、乡镇市区名称、候选人姓名、
    政党、得票数。

    先在各鄉鎮市區內按候選人加總得票數，取「得票數最高的候選人」為該區
    領先者；得票率 ＝ 該候選人得票數 ÷ 該區有效票（所有候選人得票數合計）。
    不合併同政黨不同候選人的票，以反映實際領先候選人。

名稱對應：
    * 臺/台 統一；鄉鎮市區名去掉「鄉鎮市區」尾字後比對
    * 底圖對照表使用舊式用字（埔裡、水裡、後裡、鬥六、樸子、滿洲…），
      以 TOWN_ALIAS 指定「資料核心名 → 底圖核心名」
    * 對照表找不到資料的鄉鎮填畫布底色 #323232，並在終端機列出

配色：與縣市圖完全相同——政黨決定色系、得票率決定深淺；
      固定 35% 起、每 5% 一階、85% 以上為末階，兩張圖可直接互相比較。

版面：所有文字（標題、政黨名、刻度）統一 #FCFCFC；政黨名不再用黨色。
      縣市界白線 6px、鄉鎮市區界白線 2px、海岸線藍色 3px；
      以洪水填充（油漆桶規則）填色，每塊區域整塊單色。

輸出：
    Mayors/2026NineInOne/map/2026九合一_乡镇市区得票率地图.png

執行：
    py Draw_2026_Township_VoteRate_Map.py
"""
import glob
import os
import re
import sys
import time
import warnings
from collections import OrderedDict
from io import BytesIO

import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore", message=r"Glyph .* missing from font")
Image.MAX_IMAGE_PIXELS = None

# ===================== 共用村里地圖模組（2024 總統村里圖） =====================
_PREC_SCRIPTS = r"D:\Windows\TaiwanElection\Precident\2024Precident\scripts"
if _PREC_SCRIPTS not in sys.path:
    sys.path.insert(0, _PREC_SCRIPTS)
import President2024_Common as nat          # 洪水填充／自檢
import Draw_North4_President_2024 as n4     # 線稿工具／圖資清理

# ===================== 路徑 =====================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)
ROOT_DIR = os.path.dirname(os.path.dirname(PROJECT_DIR))
DATA_DIR = os.path.join(PROJECT_DIR, "Get_data", "2026九合一_县市得票")
OUT_DIR = os.path.join(PROJECT_DIR, "map")

SHP_PATH = r"D:\Windows\TaiwanElection\SHP&JSON\coast115_osm\out\115\VILLAGE_NLSC_1150817_coastOSM_wgs84.shp"
OUT_PNG = os.path.join(OUT_DIR, "2026九合一_乡镇市区得票率地图.png")

CANVAS_COLOR = "#323232"

# ===================== SHP／幾何清理 =====================
TARGET_CRS = "EPSG:3826"
SHP_ENCODING = "utf-8"
FAR_PART_MAX_KM = 100.0          # 主島群：逐部件剔除距本島 >100km 的碎塊
HOLE_MIN_AREA_M2 = 10000.0       # 清除 dissolve 後 <1 公頃的微孔洞（小外島保留）

# 「無村里名」圖斑：下列縣市保留（河川地、島礁、港區水域等），其餘剔除；
# 軍事用地另外由 UNASSIGNED_REATTACH 按 VILLCODE 併回所屬鄉鎮。
NAN_KEEP_COUNTIES = {"新北市", "金門縣", "連江縣", "澎湖縣", "新竹市"}
UNASSIGNED_REATTACH = {
    "66000120S02": ("臺中市", "清水區"),
    "64000190S01": ("高雄市", "岡山區"),
    "66000140S01": ("臺中市", "梧棲區"),
    "66000250S01": ("臺中市", "龍井區"),
}
# 基隆市中正區北方三島（彭佳嶼／棉花嶼／花瓶嶼）：舊圖放在主島右上小框，
# 另保留基隆嶼（S04）於主圖。
NORTH_ISLET_CODES = {"10017010S01", "10017010S02", "10017010S03"}
EXTRA_NAN_KEEP_CODES = NORTH_ISLET_CODES | {"10017010S04"}

# ===================== 版面（沿用舊圖） =====================
W_PX, H_PX = 3203, 4404
DPI = 100
THRESHOLD_VAL = 40
TOWN_LINE_PX = 2
COUNTY_LINE_PX = 6
COAST_LINE_PX = 3

LINE_RGB = (255, 255, 255)
COAST_RGB = (0, 102, 204)
CANVAS_RGB = (50, 50, 50)

# 幾何縮放目標框（像素座標：x0,y0,x1,y1，原點左上、y 向下），由舊輸出量測。
MAIN_BOX = (1093, 478, 3091, 4188)             # 主島群（含蘭嶼、綠島、小琉球等）
NORTH_BOX_FRAME = (2905, 297, 3110, 569)       # 基隆北方三島小框外框
NORTH_BOX_CONTENT = (2915, 316, 3076, 549)     # 小框內三島範圍
PENGHU_FRAME = (232, 2011, 981, 2964)
PENGHU_CONTENT = (392, 2106, 785, 2772)
KINMEN_FRAME = (232, 2982, 888, 3541)
KINMEN_CONTENT = (427, 3105, 785, 3503)
WUQIU_OUTER_FRAME = (740, 3445, 888, 3541)
WUQIU_INNER_FRAME = (748, 3453, 880, 3534)
WUQIU_CONTENT = (801, 3483, 832, 3506)
LIANJIANG_FRAME = (232, 3560, 1024, 4127)
LIANJIANG_CONTENT = (370, 3613, 966, 4102)

GROUP_TARGETS = {
    "main": MAIN_BOX,
    "northbox": NORTH_BOX_CONTENT,
    "penghu": PENGHU_CONTENT,
    "kinmen": KINMEN_CONTENT,
    "wuqiu": WUQIU_CONTENT,
    "lianjiang": LIANJIANG_CONTENT,
}

# ===================== 固定色階（與縣市圖一致） =====================
LEVELS = [35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 100]

RAMPS = {
    "中國國民黨": [
        "#A6E9FF", "#73D9FF", "#40C8FF", "#00C0F4", "#00A2E8", "#0080B8",
        "#006591", "#004B6B", "#003247", "#00283A", "#001F2E", "#010D29",
    ],
    "民主進步黨": [
        "#E8FFE0", "#CEFFC2", "#C0FFB1", "#A4FF90", "#78FF4F", "#68DE45",
        "#54B337", "#3C8027", "#2B5C1C", "#1D3D13", "#0F210A", "#071A09",
    ],
    "台灣民眾黨": [
        "#CFFCF8", "#A2F7EF", "#7FF0E6", "#4DE6D9", "#00D9CA", "#00BFB2",
        "#00A89C", "#008080", "#006666", "#004C4C", "#003838", "#001919",
    ],
    "無黨籍及未經政黨推薦": [
        "#D9D9D9", "#C9C9C9", "#B6B6B6", "#A0A0A0", "#898989", "#727272",
        "#5B5B5B", "#464646", "#333333", "#232323", "#151515", "#0B0B0B",
    ],
    "親民黨": [
        "#FFC2AA", "#FFA380", "#FF8456", "#FF662B", "#FF4701", "#D93A00",
        "#B33000", "#8D2500", "#6B1D00", "#4D1400", "#3A1000", "#170500",
    ],
    "新黨": [
        "#FFE89A", "#FFDD66", "#FFD133", "#FFC700", "#F2B800", "#E0A800",
        "#C79200", "#AD7A00", "#946400", "#4D4900", "#2E2A00", "#161400",
    ],
    "台灣團結聯盟": [
        "#F5E9DB", "#EDDAC0", "#E8CFAF", "#E0C199", "#D8AE7B", "#CB9450",
        "#A37135", "#8A5C2A", "#744A20", "#5F3C19", "#4E3214", "#2E1D0B",
    ],
    "其他政黨": [
        "#EFFFD9", "#DDF5B4", "#C8E88D", "#B0D966", "#96C845", "#7BB22E",
        "#628F22", "#4C6E19", "#395112", "#28380C", "#1B2508", "#111805",
    ],
}

PARTY_SCHEME = {
    "中國國民黨": "中國國民黨",
    "民主進步黨": "民主進步黨",
    "台灣民眾黨": "台灣民眾黨",
    "臺灣民眾黨": "台灣民眾黨",
    "無黨籍及未經政黨推薦": "無黨籍及未經政黨推薦",
    "無黨籍": "無黨籍及未經政黨推薦",
    "親民黨": "親民黨",
    "新黨": "新黨",
    "台灣團結聯盟": "台灣團結聯盟",
    "台聯黨": "台灣團結聯盟",
}
SCHEME_FALLBACK = ["其他政黨", "親民黨", "新黨", "台灣團結聯盟"]

LEGEND_ORDER = [
    "中國國民黨", "民主進步黨", "台灣民眾黨", "無黨籍及未經政黨推薦",
    "親民黨", "新黨", "台灣團結聯盟",
]

# ===================== 名稱正規化 =====================
VARIANT_CHAR_MAP = str.maketrans({"臺": "台"})

# 資料核心名 → 底圖對照表核心名（舊式異體／用字）
TOWN_ALIAS = {
    ("南投縣", "埔里"): "埔裡",
    ("南投縣", "水里"): "水裡",
    ("南投縣", "鹿谷"): "鹿穀",
    ("嘉義縣", "朴子"): "樸子",
    ("屏東縣", "恆春"): "恒春",
    ("屏東縣", "滿州"): "滿洲",
    ("屏東縣", "里港"): "裡港",
    ("新北市", "八里"): "八裡",
    ("新北市", "萬里"): "萬裡",
    ("台中市", "后里"): "後裡",
    ("台中市", "大里"): "大裡",
    ("台南市", "佳里"): "佳裡",
    ("台東縣", "太麻里"): "太麻裡",
    ("花蓮縣", "富里"): "富裡",
    ("花蓮縣", "玉里"): "玉裡",
    ("苗栗縣", "南庄"): "南莊",
    ("雲林縣", "二崙"): "二侖",
    ("雲林縣", "斗六"): "鬥六",
    ("雲林縣", "斗南"): "鬥南",
}


def norm_county(s):
    return str(s).strip().translate(VARIANT_CHAR_MAP)


def norm_town_core(s):
    core = re.sub(r"[鄉鎮市區]$", "", str(s).strip())
    return core.translate(VARIANT_CHAR_MAP)


# ===================== 圖例版面（與縣市圖一致） =====================
LEG_BOX = (151, 825, 1220, 1950)
LEG_PAD = 10
LEG_BOTTOM_PAD = 44
TITLE_FONT_SIZE = 50
TITLE_FONT_MIN = 18
TITLE_FONT_MAX = 60
TEXT_COLOR = (252, 252, 252)          # #FCFCFC，所有文字統一由此出場

FONT_CANDIDATES = [
    r"C:\Users\Windows\AppData\Local\Microsoft\Windows\Fonts\gensekigothictw-heavy.ttf",
    r"C:\Windows\Fonts\msjhbd.ttc",
]
LEG_BORDER = (252, 252, 252, 255)
LEG_BG = (50, 50, 50, 255)
LEG_EDGE = (252, 252, 252, 255)
LEG_INK = (252, 252, 252)
TICK_LABEL_STEP = 10
CELL_RATIO = 110 / 88
CELL_H_MAX = 72
NAME_BLOCK_GAP = 12
NAME_FONT_MAX = 40
TITLE_GRID_GAP = 10
COL_GAP_FRAC = 0.30
LEG_NAME_LINES = {
    "中國國民黨": ("中國", "國民黨"),
    "民主進步黨": ("民主", "進步黨"),
    "台灣民眾黨": ("民眾", "黨"),
    "無黨籍及未經政黨推薦": ("無黨籍", "及未經", "政黨推薦"),
    "台灣團結聯盟": ("台灣", "團結", "聯盟"),
}
LEG_DISPLAY_NAME = {"無黨籍及未經政黨推薦": "無黨籍"}

_FONT_PATH = None


def _font(size):
    global _FONT_PATH
    if _FONT_PATH is None:
        for p in FONT_CANDIDATES:
            if os.path.isfile(p):
                _FONT_PATH = p
                break
        else:
            raise RuntimeError("找不到可用的中文字型：%s" % FONT_CANDIDATES)
    return ImageFont.truetype(_FONT_PATH, size)


def hex2rgb(hx):
    h = hx.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def get_color_by_value(val, stops):
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return None
    for upper, hx in stops:
        if val <= upper:
            return hx
    return stops[-1][1]


# ===================== 圖例（沿用立委縣市圖） =====================
def _split_party_name(nm):
    if nm in LEG_NAME_LINES:
        return LEG_NAME_LINES[nm]
    n = len(nm)
    if n <= 3:
        return (nm,)
    k = -(-n // 3)
    base, extra = divmod(n, k)
    lines, i = [], 0
    for j in range(k):
        ln = base + (1 if j < extra else 0)
        lines.append(nm[i:i + ln])
        i += ln
    return tuple(lines)


def _draw_name_justified(d, cx, y_top, lines, font, fill, lh):
    widths = [d.textlength(ln, font=font) for ln in lines]
    target = max(widths)
    for k, ln in enumerate(lines):
        y = y_top + k * lh + lh / 2
        w = widths[k]
        if len(ln) > 1 and w < target:
            extra = (target - w) / (len(ln) - 1)
            x = cx - target / 2 + d.textlength(ln[0], font=font) / 2
            for ch in ln:
                d.text((x, y), ch, font=font, fill=fill, anchor="mm")
                x += d.textlength(ch, font=font) + extra
        else:
            d.text((cx, y), ln, font=font, fill=fill, anchor="mm")


def build_legend_img(legend_parties, scheme_map, title_lines, stops):
    bx0, by0, bx1, by1 = LEG_BOX
    max_w, max_h = bx1 - bx0, by1 - by0
    n = len(legend_parties)
    pad = LEG_PAD
    avail_w = max_w - 2 * pad
    n_lv = len(stops[scheme_map[legend_parties[0]]])

    disp_names = {p: LEG_DISPLAY_NAME.get(p, p) for p in legend_parties}
    name_lines = {p: _split_party_name(disp_names[p]) for p in legend_parties}
    max_lines = max(len(v) for v in name_lines.values())

    probe = Image.new("RGBA", (8, 8))
    d = ImageDraw.Draw(probe)

    fs = min(TITLE_FONT_MAX, TITLE_FONT_SIZE)
    while fs > TITLE_FONT_MIN:
        f = _font(fs)
        if max(d.textlength(t, font=f) for t in title_lines) <= avail_w:
            break
        fs -= 1
    fs = max(TITLE_FONT_MIN, fs)
    f_title = _font(fs)
    title_w = max(d.textlength(t, font=f_title) for t in title_lines)
    lh_t = int(fs * 1.4)
    title_h = 2 * lh_t + 6

    v_pad = pad + LEG_BOTTOM_PAD
    cell_h = min(CELL_H_MAX,
                 max(8.0, (max_h - v_pad - title_h - TITLE_GRID_GAP - 4)
                     / max(1, n_lv) / max(1, max_lines)))
    max_chars = max(len(ln) for lns in name_lines.values() for ln in lns)
    for _ in range(3):
        cell_w = cell_h * CELL_RATIO
        col_gap0 = cell_w * COL_GAP_FRAC
        f_name_size = int(min(NAME_FONT_MAX,
                              (cell_w + col_gap0) / 3 * 0.92,
                              (cell_w + 2 * col_gap0) / max(3, max_chars)))
        lh_name = int(f_name_size * 1.35)
        name_h = max_lines * lh_name + 4
        cell_h_hi = (max_h - v_pad - title_h - TITLE_GRID_GAP
                     - name_h - NAME_BLOCK_GAP) / n_lv
        cell_h = min(CELL_H_MAX, max(8.0, cell_h_hi))
    cell_w = cell_h * CELL_RATIO

    def _axis_w(ch):
        f_t = _font(max(14, int(ch * 0.42)))
        tw = d.textlength("100%以上", font=f_t)
        return f_t, tw, max(10, int(ch * 0.22)), int(tw) + max(10, int(ch * 0.22)) + 20

    f_tick, tick_text_w, tick_len, axis_w = _axis_w(cell_h)
    col_gap = cell_w * COL_GAP_FRAC
    content_w = axis_w + n * cell_w + (n - 1) * col_gap
    if content_w > avail_w:
        cell_w = (avail_w - axis_w) / (n + COL_GAP_FRAC * (n - 1))
        cell_h = cell_w / CELL_RATIO
        f_tick, tick_text_w, tick_len, axis_w = _axis_w(cell_h)
        col_gap = cell_w * COL_GAP_FRAC
        content_w = axis_w + n * cell_w + (n - 1) * col_gap

    f_name_size = int(min(NAME_FONT_MAX,
                          (cell_w + col_gap) / 3 * 0.92,
                          (cell_w + 2 * col_gap) / max(3, max_chars)))
    f_name = _font(max(12, f_name_size))
    lh_name = int(f_name_size * 1.35)
    name_h = max_lines * lh_name + 4

    box_w = int(min(max_w, max(title_w, content_w))) + 2 * pad
    cols_top = pad + title_h + TITLE_GRID_GAP
    blocks_top = cols_top + name_h + NAME_BLOCK_GAP
    box_h = int(min(max_h, blocks_top + n_lv * cell_h + LEG_BOTTOM_PAD))

    img = Image.new("RGBA", (box_w, box_h), LEG_BG)
    d = ImageDraw.Draw(img)
    x0 = (box_w - content_w) / 2
    x_tick_r = x0 + int(tick_text_w) + 6
    grid_x0 = x0 + axis_w

    first_v, last_v = LEVELS[0], LEVELS[-2]
    for k in range(1, n_lv + 1):
        v = LEVELS[k - 1]
        is_first, is_last = (k == 1), (k == n_lv)
        if is_first:
            y = blocks_top + k * cell_h
            txt = "%d%%以下" % first_v
        elif is_last:
            y = blocks_top + (n_lv - 1) * cell_h
            txt = "%d%%以上" % last_v
        elif (v - first_v) % TICK_LABEL_STEP == 0 and v < last_v:
            y = blocks_top + k * cell_h
            txt = "%d%%" % v
        else:
            continue
        d.line([x_tick_r + 4, y, x_tick_r + 4 + tick_len, y],
               fill=LEG_INK + (255,), width=2)
        d.text((x_tick_r, y), txt, font=f_tick, fill=LEG_INK + (255,), anchor="rm")

    for i, p in enumerate(legend_parties):
        x = grid_x0 + i * (cell_w + col_gap)
        cx = x + cell_w / 2
        fill = LEG_INK + (255,)
        y_name_top = blocks_top - NAME_BLOCK_GAP \
            - len(name_lines[p]) * lh_name \
            - (lh_name / 2 if len(name_lines[p]) == 1 else 0)
        _draw_name_justified(d, cx, y_name_top, name_lines[p], f_name, fill, lh_name)
        y_top = blocks_top
        for k, (pct, hx) in enumerate(stops[scheme_map[p]]):
            d.rectangle([x, y_top + k * cell_h, x + cell_w, y_top + (k + 1) * cell_h],
                        fill=hex2rgb(hx) + (255,))
        d.rectangle([x, y_top, x + cell_w, y_top + n_lv * cell_h],
                    outline=LEG_BORDER, width=2)

    d.rectangle([0, 0, box_w - 1, box_h - 1], outline=LEG_EDGE, width=2)
    d.text((box_w / 2, pad + lh_t * 0.55), title_lines[0],
           font=f_title, fill=TEXT_COLOR, anchor="mm")
    d.text((box_w / 2, pad + lh_t * 1.55), title_lines[1],
           font=f_title, fill=TEXT_COLOR, anchor="mm")
    return img


# ===================== 讀取 2026 鄉鎮市區得票資料 =====================
def load_results():
    """回傳 (results, files, conflicts)。
    results: {(縣市核心, 鄉鎮核心): {candidate, party, rate, votes, total}}
    conflicts: 若改以「同政黨候選人加總」會換領先者的鄉鎮，僅供提示；
               本圖的填色一律以「單一得票最多候選人」為準，絕不用政黨加總。
    """
    files = sorted(glob.glob(os.path.join(DATA_DIR, "*2026县市长选举.xlsx")))
    if not files:
        raise FileNotFoundError("找不到 2026 縣市長得票資料：" + DATA_DIR)

    results = {}
    conflicts = []
    for path in files:
        df = pd.read_excel(path, sheet_name="乡镇市区得票")
        df.columns = [str(c) for c in df.columns]
        need = ["县市名称", "乡镇市区名称", "候选人姓名", "政党", "得票数"]
        miss = [c for c in need if c not in df.columns]
        if miss:
            raise ValueError(f"{os.path.basename(path)} 缺少欄位：{miss}")

        df = df.dropna(subset=need).copy()
        df["county"] = df["县市名称"].map(norm_county)
        df["town"] = df["乡镇市区名称"].map(norm_town_core)
        df["party"] = df["政党"].astype(str).str.strip()
        df["cand"] = df["候选人姓名"].astype(str).str.strip()
        df["votes"] = pd.to_numeric(df["得票数"], errors="coerce").fillna(0.0)
        df = df[(df["county"] != "") & (df["town"] != "")]

        for (county, town), g in df.groupby(["county", "town"]):
            # 關鍵：先按「候選人 + 政黨」分組，一位候選人一筆，不按政黨合併。
            by_cand = g.groupby(["cand", "party"])["votes"].sum()
            total = float(by_cand.sum())
            if total <= 0:
                continue
            (cand, party), votes = by_cand.idxmax(), float(by_cand.max())

            # 診斷用：若把同黨候選人加總，是否會得到不同的領先者。
            # 這類案例（例如花蓮多名無黨籍候選人）本圖仍以上面的單一候選人填色。
            by_party = g.groupby("party")["votes"].sum().sort_values(ascending=False)
            if not by_party.empty and by_party.index[0] != party:
                conflicts.append((county, town, cand, party, votes / total * 100.0,
                                  by_party.index[0], float(by_party.iloc[0]),
                                  float(by_party.iloc[0]) / total * 100.0))

            alias = TOWN_ALIAS.get((county, town), town)
            results[(county, alias)] = {
                "candidate": cand,
                "party": party,
                "rate": votes / total * 100.0,
                "votes": votes,
                "total": total,
            }
    return results, [os.path.basename(p) for p in files], conflicts


def assign_schemes(parties):
    used = set()
    scheme = {}
    for p in LEGEND_ORDER:
        if p in parties:
            scheme[p] = PARTY_SCHEME.get(p, "其他政黨")
            used.add(scheme[p])
    for p in parties:
        if p in scheme:
            continue
        s = PARTY_SCHEME.get(p) or next((x for x in SCHEME_FALLBACK if x not in used), "其他政黨")
        scheme[p] = s
        used.add(s)
    return scheme


# ===================== SHP 讀取／清理 =====================
def _clean_tiny_holes_keep_islets(gdf, min_area=HOLE_MIN_AREA_M2):
    """只移除面積 < min_area 的內環（洞）；小外島（外環）一律保留。"""
    def _fix(geom):
        if geom is None or geom.is_empty:
            return geom
        parts = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
        kept = []
        for poly in parts:
            if poly.geom_type != "Polygon":
                continue
            if poly.area <= 1e-6:
                continue
            holes = [r for r in poly.interiors if Polygon(r).area >= min_area]
            if len(holes) == len(poly.interiors):
                kept.append(poly)
            else:
                kept.append(Polygon(poly.exterior, holes))
        if not kept:
            return None
        return kept[0] if len(kept) == 1 else MultiPolygon(kept)

    out = gdf.copy()
    out["geometry"] = out.geometry.apply(_fix)
    return out[~out.geometry.isna() & ~out.geometry.is_empty].copy().reset_index(drop=True)


def _strip_far_parts(raw, max_km=FAR_PART_MAX_KM):
    """主島群逐部件剔除距本島 >max_km 的遠海碎塊；離島三縣市原樣保留。"""
    inset_names = {"金門縣", "連江縣", "澎湖縣"}
    main_mask = ~raw["COUNTYNAME"].isin(inset_names)
    sub = raw[main_mask]
    parts = []
    for geom in sub.geometry:
        parts.extend(list(geom.geoms) if hasattr(geom, "geoms") else [geom])
    if not parts:
        return raw
    merged = unary_union(parts)
    comps = list(merged.geoms) if hasattr(merged, "geoms") else [merged]
    main = max(comps, key=lambda z: z.area)
    max_m = max_km * 1000.0
    n_far = 0

    def _strip(geom):
        nonlocal n_far
        ps = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
        near = [p for p in ps if main.distance(p) <= max_m]
        n_far += len(ps) - len(near)
        if not near:
            return None
        return near[0] if len(near) == 1 else MultiPolygon(near)

    main_gdf = raw[main_mask].copy()
    main_gdf["geometry"] = main_gdf.geometry.apply(_strip)
    main_gdf = main_gdf[main_gdf.geometry.notna() & ~main_gdf.geometry.is_empty]
    out = gpd.GeoDataFrame(
        pd.concat([main_gdf, raw[~main_mask]], ignore_index=True),
        geometry="geometry", crs=raw.crs)
    print(f"  離島碎塊清理（逐部件）：剔除 {n_far} 塊（距本島 > {max_km:.0f} km）")
    return out


def _assign_group(r):
    c, t, code = r["COUNTYNAME"], r["TOWNNAME"], r["VILLCODE"]
    if c == "澎湖縣":
        return "penghu"
    if c == "金門縣":
        return "wuqiu" if t == "烏坵鄉" else "kinmen"
    if c == "連江縣":
        return "lianjiang"
    if code in NORTH_ISLET_CODES:
        return "northbox"
    return "main"


def load_shp_base():
    """讀新 SHP → 篩選無村里名圖斑／併回軍事用地／剔除遠海碎塊。"""
    raw = gpd.read_file(SHP_PATH, encoding=SHP_ENCODING)
    if raw.crs is None:
        raw = raw.set_crs("EPSG:4326")
    raw = raw.to_crs(TARGET_CRS)

    raw["COUNTYNAME"] = raw["COUNTYNAME"].astype(str).str.strip()
    raw["TOWNNAME"] = raw["TOWNNAME"].astype(str).str.strip()
    raw["VILLCODE"] = raw["VILLCODE"].fillna("").astype(str).str.strip()
    raw["VILLNAME"] = raw["VILLNAME"].fillna("").astype(str).str.strip()
    raw["geometry"] = raw.geometry.buffer(0)
    raw = raw[~raw.geometry.isna() & ~raw.geometry.is_empty].copy()
    n_raw = len(raw)

    # 軍事用地按 VILLCODE 併回所屬鄉鎮（新 SHP 只含部分代碼，找不到就略過）
    for code, (cname, tname) in UNASSIGNED_REATTACH.items():
        m = raw["VILLCODE"] == code
        if m.any():
            raw.loc[m, "COUNTYNAME"] = cname
            raw.loc[m, "TOWNNAME"] = tname
            raw.loc[m, "VILLNAME"] = ""

    # 無村里名圖斑：僅保留指定縣市與指定島嶼／軍事用地
    is_nan = raw["VILLNAME"] == ""
    keep = (~is_nan) | raw["COUNTYNAME"].isin(NAN_KEEP_COUNTIES) \
        | raw["VILLCODE"].isin(EXTRA_NAN_KEEP_CODES) \
        | raw["VILLCODE"].isin(UNASSIGNED_REATTACH)
    n_drop = int((is_nan & ~keep).sum())
    if n_drop:
        dropped = raw[is_nan & ~keep]
        summary = "、".join(f"{c}{int(n)}" for c, n in
                            dropped.groupby("COUNTYNAME").size().items())
        print(f"  無村里名圖斑剔除：{n_drop} 筆（{summary}）")
    raw = raw[keep].copy()

    raw = _strip_far_parts(raw)
    raw["_group"] = raw.apply(_assign_group, axis=1)
    print(f"  底圖：{os.path.basename(SHP_PATH)} 共 {n_raw} 筆村里圖斑"
          f" → 清理後 {len(raw)} 筆")
    return raw


def _clean_pixel_geom(geom, min_area=2.0):
    """像素座標階段：剔除面積過小（次像素）的外島與孔洞，避免殘留白點。"""
    if geom is None or geom.is_empty:
        return geom
    parts = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
    kept = []
    for poly in parts:
        if poly.geom_type != "Polygon" or poly.area < min_area:
            continue
        holes = [r for r in poly.interiors if Polygon(r).area >= min_area]
        kept.append(poly if len(holes) == len(poly.interiors)
                    else Polygon(poly.exterior, holes))
    if not kept:
        return None
    return kept[0] if len(kept) == 1 else MultiPolygon(kept)


def build_townships(raw):
    """各版面群組 dissolve 到鄉鎮市區、清理、縮放平移到像素座標。"""
    group_towns = []
    for gname, target in GROUP_TARGETS.items():
        sub = raw[raw["_group"] == gname]
        if not len(sub):
            print(f"  ⚠️ 版面群組 {gname} 無圖斑")
            continue
        towns = sub.dissolve(by=["COUNTYNAME", "TOWNNAME"], as_index=False)
        towns = n4.remove_ring_slits(towns, verbose=False)
        towns = _clean_tiny_holes_keep_islets(towns)

        minx, miny, maxx, maxy = towns.total_bounds
        x0, y0, x1, y1 = target
        gw, gh = maxx - minx, maxy - miny
        tw, th = x1 - x0, y1 - y0
        scale = min(tw / gw, th / gh)
        ox = x0 + (tw - gw * scale) / 2.0
        oy = y0 + (th - gh * scale) / 2.0
        # x' = scale*x + xoff ; y' = scale*y + yoff（y 向上，row = H - y）
        params = [scale, 0.0, 0.0, scale,
                  ox - minx * scale,
                  H_PX - oy - maxy * scale]
        towns["geometry"] = towns.geometry.apply(
            lambda g: _clean_pixel_geom(affinity.affine_transform(g, params)))
        towns = towns[towns.geometry.notna() & ~towns.geometry.is_empty].copy()
        towns = towns.drop(columns=["_group"], errors="ignore")
        towns = towns.set_crs(None, allow_override=True)
        group_towns.append(towns)
        print(f"  版面 {gname:<9s}: {len(towns):3d} 個鄉鎮市區，"
              f"比例 {scale * 1000:.3f} px/km")

    all_towns = gpd.GeoDataFrame(
        pd.concat(group_towns, ignore_index=True), geometry="geometry", crs=None)
    # 同一鄉鎮跨群組者（基隆市中正區：主圖＋北方三島小框）合併為一列
    all_towns = all_towns.dissolve(by=["COUNTYNAME", "TOWNNAME"], as_index=False)
    all_towns = all_towns.reset_index(drop=True)
    return all_towns


def assign_fills(towns, results, scheme, stops_all):
    fills, no_data = [], []
    matched = set()
    for _, r in towns.iterrows():
        county = norm_county(r["COUNTYNAME"])
        core = norm_town_core(r["TOWNNAME"])
        key = (county, TOWN_ALIAS.get((county, core), core))
        rec = results.get(key)
        if rec is None:
            fills.append(CANVAS_COLOR)
            no_data.append(f"{r['COUNTYNAME']}{r['TOWNNAME']}")
        else:
            matched.add(key)
            fills.append(get_color_by_value(
                rec["rate"], stops_all[scheme[rec["party"]]]))
    out = towns.copy()
    out["fill_hex"] = fills
    return out, matched, no_data


# ===================== 線稿／外框成像 =====================
def _extract_line_geoms(g):
    if g is None or g.is_empty:
        return []
    if g.geom_type == "LineString":
        return [g]
    if g.geom_type == "MultiLineString":
        return list(g.geoms)
    if g.geom_type == "GeometryCollection":
        out = []
        for part in g.geoms:
            out.extend(_extract_line_geoms(part))
        return out
    return []


def compute_internal_county_lines(counties):
    """只取相鄰縣市共用的邊界線段（不含海岸線）。"""
    names = list(counties["COUNTYNAME"])
    geoms = {n: g for n, g in zip(names, counties.geometry)}
    lines = []
    for i in range(len(names)):
        gi = geoms[names[i]]
        for j in range(i + 1, len(names)):
            gj = geoms[names[j]]
            if not gi.intersects(gj):
                continue
            inter = gi.boundary.intersection(gj.boundary)
            for ln in _extract_line_geoms(inter):
                if ln.length > 1e-6:
                    lines.append(ln)
    return lines


def render_lines_mask(line_geoms, lw_px, w_px=W_PX, h_px=H_PX,
                      dpi=DPI, threshold=THRESHOLD_VAL):
    """matplotlib 繪線 → 閾值二值化，回傳 bool 線遮罩。"""
    if not line_geoms:
        return np.zeros((h_px, w_px), dtype=bool)
    fig = plt.figure(figsize=(w_px / dpi, h_px / dpi), dpi=dpi)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w_px)
    ax.set_ylim(0, h_px)
    ax.set_facecolor("white")
    lw = lw_px * 72.0 / dpi
    gpd.GeoSeries(line_geoms).plot(ax=ax, color="black", linewidth=lw)
    ax.axis("off")
    buf = BytesIO()
    plt.savefig(buf, format="png", dpi=dpi, pad_inches=0,
                bbox_inches=None, facecolor="white")
    plt.close(fig)
    buf.seek(0)
    img = cv2.imdecode(np.frombuffer(buf.getvalue(), np.uint8), cv2.IMREAD_COLOR)
    buf.close()
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, tmask = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY_INV)
    return tmask > 0


def rect_border_mask(rect, thickness):
    x0, y0, x1, y1 = rect
    m = np.zeros((H_PX, W_PX), dtype=bool)
    m[y0:y0 + thickness, x0:x1 + 1] = True
    m[y1 - thickness + 1:y1 + 1, x0:x1 + 1] = True
    m[y0:y1 + 1, x0:x0 + thickness] = True
    m[y0:y1 + 1, x1 - thickness + 1:x1 + 1] = True
    return m


def main():
    t0 = time.time()
    print("=" * 62)
    print("  2026 九合一選舉 各鄉鎮市區得票率地圖")
    print("=" * 62)

    results, files, conflicts = load_results()
    print(f"  讀入 {len(files)} 個資料檔，{len(results)} 個鄉鎮市區")
    if conflicts:
        print(f"  ※ 同黨加總會改寫領先者的鄉鎮 {len(conflicts)} 個；"
              f"本圖仍以單一候選人為準：")
        for county, town, cand, party, rate, agg_party, agg_votes, agg_rate in conflicts:
            print(f"      {county}{town}: {cand}（{party}）{rate:.2f}%"
                  f" ｜ 若加總 {agg_party} 為 {agg_rate:.2f}%")

    scheme = assign_schemes([r["party"] for r in results.values()])
    stops_all = {k: list(zip(LEVELS, colors)) for k, colors in RAMPS.items()}

    # ------------- SHP 底圖 → 鄉鎮市區幾何 -------------
    raw = load_shp_base()
    towns = build_townships(raw)
    print(f"  底圖鄉鎮市區數：{len(towns)}")

    towns, matched, no_data = assign_fills(towns, results, scheme, stops_all)
    orphan = sorted(set(results) - matched)
    print(f"  成功配對 {len(matched)} 個；無資料 {len(no_data)} 個")
    if no_data:
        print(f"  ※ 無資料（填底色）: {'、'.join(no_data[:20])}"
              f"{' …' if len(no_data) > 20 else ''}")
    if orphan:
        print(f"  ※ 資料有但底圖找不到（不著色）: {orphan[:20]}")

    # ------------- 縣市界線（只取內部共用邊界） -------------
    counties = towns.dissolve(by="COUNTYNAME", as_index=False)
    county_lines = compute_internal_county_lines(counties)
    outer = unary_union(towns.geometry)
    coast_lines = _extract_line_geoms(outer.boundary)
    print(f"  縣市界幾何：{len(county_lines)} 段；海岸線：{len(coast_lines)} 段")

    # ------------- 線稿遮罩 -------------
    print(f"  鄉鎮市區界 {TOWN_LINE_PX}px、縣市界 {COUNTY_LINE_PX}px、"
          f"海岸線 {COAST_LINE_PX}px（matplotlib + 閾值二值化）…")
    town_mask = n4.render_line_layer(
        towns, W_PX, H_PX, 0, W_PX, 0, H_PX,
        TOWN_LINE_PX, TOWN_LINE_PX, DPI, THRESHOLD_VAL)
    county_mask = render_lines_mask(county_lines, COUNTY_LINE_PX)
    coast_mask = render_lines_mask(coast_lines, COAST_LINE_PX)

    # 鄉鎮線稿含外輪廓白邊，寬度略大於藍色海岸線而露出白點；先剔除海岸線
    # 附近的白線像素，讓海岸只留乾淨的藍線。
    coast_cover = ndi.binary_dilation(coast_mask, iterations=2)
    town_mask &= ~coast_cover

    frame_mask = (rect_border_mask(PENGHU_FRAME, 2)
                  | rect_border_mask(KINMEN_FRAME, 2)
                  | rect_border_mask(WUQIU_OUTER_FRAME, 2)
                  | rect_border_mask(WUQIU_INNER_FRAME, 1)
                  | rect_border_mask(LIANJIANG_FRAME, 2)
                  | rect_border_mask(NORTH_BOX_FRAME, 2))
    lines_mask = town_mask | county_mask | coast_mask | frame_mask
    print(f"  界線層：鄉鎮 {int(town_mask.sum())} px、縣市 {int(county_mask.sum())} px、"
          f"海岸 {int(coast_mask.sum())} px、外框 {int(frame_mask.sum())} px")

    # ------------- 洪水填充 -------------
    print("  填色（洪水填充／油漆桶規則，填色單位＝鄉鎮市區）…")
    records = towns[["COUNTYNAME", "TOWNNAME", "fill_hex"]].copy()
    records = gpd.GeoDataFrame(records, geometry=towns.geometry.values, crs=None)
    arr, ncomp, comp = nat.flood_fill_layer(
        records, lines_mask, W_PX, H_PX, 0, H_PX, 1.0, 1.0)

    # 區域外（lut 0）＝畫布底色；再依序畫白界線、藍海岸、白外框
    white_bg = (arr[..., 0] == 255) & (arr[..., 1] == 255) & (arr[..., 2] == 255)
    arr[white_bg] = CANVAS_RGB
    arr[town_mask] = LINE_RGB
    arr[county_mask] = LINE_RGB
    arr[coast_mask] = COAST_RGB
    arr[frame_mask] = LINE_RGB

    _nc, _nbad = nat.check_region_single_color(arr, ncomp, comp)
    print(f"  油漆桶不變式：非線區域 {_nc} 塊，非單色區域 {_nbad} 塊（應為 0）")
    del comp

    # ------------- 標題與圖例 -------------
    win_cnt = {}
    for r in results.values():
        win_cnt[r["party"]] = win_cnt.get(r["party"], 0) + 1
    legend_parties = [p for p in LEGEND_ORDER if win_cnt.get(p, 0) > 0]
    for p in sorted(win_cnt):
        if p not in legend_parties:
            legend_parties.append(p)
    if not legend_parties:
        raise SystemExit("沒有任何領先政黨，請檢查資料。")
    rates = [r["rate"] for r in results.values()]
    print(f"  領先得票率範圍: {min(rates):.2f}% ~ {max(rates):.2f}%")
    print("  各政黨領先鄉鎮數：")
    for p in legend_parties:
        print(f"      {p}: {win_cnt[p]}")

    title_lines = ["2026年九合一選舉",
                   "在各鄉鎮市區領先之候選人得票比例圖"]
    legend_img = build_legend_img(legend_parties, scheme, title_lines, stops_all)

    final_img = Image.fromarray(arr, mode="RGB")
    final_img.paste(legend_img, (LEG_BOX[0], LEG_BOX[1]))

    os.makedirs(OUT_DIR, exist_ok=True)
    tmp_png = os.path.join(OUT_DIR, "_tmp_township_2026.png")
    for attempt in range(5):
        try:
            final_img.save(tmp_png)
            os.replace(tmp_png, OUT_PNG)
            break
        except OSError:
            if attempt == 4:
                raise
            time.sleep(0.8)

    print(f"  輸出: {OUT_PNG}  ({W_PX}×{H_PX}px)")
    print(f"     圖例: 錨點 {LEG_BOX[0]},{LEG_BOX[1]}，"
          f"{legend_img.width}×{legend_img.height}px")
    print(f"  總耗時 {time.time() - t0:.1f}s")
    print("=" * 62)


if __name__ == "__main__":
    main()
