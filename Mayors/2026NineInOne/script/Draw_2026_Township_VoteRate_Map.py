#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
2026 九合一選舉 —— 各鄉鎮市區「得票領先候選人所屬政黨」得票率地圖
====================================================================
繪圖方式取自 LegislationYuan/1992-2024District/script/draw_county_maps_1992_2024.py
（並套用同目錄 draw_legislator_maps_1992_2004.py 的鄉鎮級對照表做法）：
    * 底圖：County/Colorful2.png（全台唯一色鄉鎮圖，鄉鎮界灰線與海岸線保留）
    * 對照表：County/Name_Color_Correspondence.xlsx「Sheet1」
              欄位：填充顏色 (HEX)、縣市、地名（共 368 鄉鎮市區）
    * 以「底圖唯一色 → 填色」對照整張底圖重新著色，不做地理運算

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
      邊界加粗：參考 Empty_Map/BlankMaps/generate_blank_maps.py 的 dilate
      積分圖膨脹，縣市界白線 6px、鄉鎮市區界白線 2px（township22 設定）；
      小島上的線會被挖掉，海岸線最後覆蓋。

輸出：
    Mayors/2026NineInOne/map/2026九合一_乡镇市区得票率地图.png

執行：
    py Draw_2026_Township_VoteRate_Map.py
"""
import glob
import os
import re
import time
import warnings
from collections import OrderedDict

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

warnings.filterwarnings("ignore", message=r"Glyph .* missing from font")

# ===================== 路徑 =====================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)
ROOT_DIR = os.path.dirname(os.path.dirname(PROJECT_DIR))
COUNTY_DIR = os.path.join(ROOT_DIR, "County")
DATA_DIR = os.path.join(PROJECT_DIR, "Get_data", "2026九合一_县市得票")
OUT_DIR = os.path.join(PROJECT_DIR, "map")

BASE_PNG = os.path.join(COUNTY_DIR, "Colorful2.png")
CORR_XLSX = os.path.join(COUNTY_DIR, "Name_Color_Correspondence.xlsx")
OUT_PNG = os.path.join(OUT_DIR, "2026九合一_乡镇市区得票率地图.png")

CANVAS_COLOR = "#323232"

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


# ===================== 版面（與縣市圖一致） =====================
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

# ===================== 邊界加粗（參考 Empty_Map/BlankMaps/generate_blank_maps.py） =====================
BLACK_T = 20            # 來源底圖黑線（縣市界）；輸出改為白線
WHITE_T = 240           # 通道最小值 >= 240 視為白線（鄉鎮市區界）
GRAY_T = 6              # max-min <= 6 才視為灰階（排除彩色填色）
BLACK_W = 6             # 縣市界加粗至 6px
WHITE_W = 2             # 22 縣市版鄉鎮界加粗至 2px（generate_blank_maps.py 的 township22 設定）
SMALL_ISLAND_MAX = 3000 # land_core 連通元件 <= 3000px 視為小島，避免被粗線洗掉
COAST_RGB = (0, 102, 204)
LAND_GRAY_RGB = (127, 127, 127)
SEA_RGB = (50, 50, 50)
WHITE_RGB = (255, 255, 255)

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


def rgb_key(arr):
    a = arr.astype(np.int32)
    return ((a[..., 0] << 16) | (a[..., 1] << 8) | a[..., 2])


def dilate(mask, size):
    """方形結構元素膨脹（積分圖，O(h·w)）；1px 線加粗到 size px。"""
    h, w = mask.shape
    m = mask.astype(np.int32)
    ii = np.zeros((h + 1, w + 1), dtype=np.int32)
    ii[1:, 1:] = m.cumsum(0).cumsum(1)
    lo = -(size // 2) if size % 2 else -(size // 2) + 1
    hi = size // 2
    y0 = np.clip(np.arange(h) + lo, 0, h)
    y1 = np.clip(np.arange(h) + hi + 1, 0, h)
    x0 = np.clip(np.arange(w) + lo, 0, w)
    x1 = np.clip(np.arange(w) + hi + 1, 0, w)
    win = (ii[np.ix_(y1, x1)] - ii[np.ix_(y0, x1)]
           - ii[np.ix_(y1, x0)] + ii[np.ix_(y0, x0)])
    return win > 0


def find_small_islands(land_core):
    """在「彩色填色 + 原灰 + 白線」上標連通元件，面積過小者視為小島。
    黑線不納入，跨海縣市界才能保持連續；小島上的粗線會被挖掉。"""
    lab, _ = ndi.label(land_core, structure=ndi.generate_binary_structure(2, 1))
    sizes = np.bincount(lab.ravel())
    small_ids = np.flatnonzero((sizes > 0) & (sizes <= SMALL_ISLAND_MAX))
    if small_ids.size == 0:
        return np.zeros(land_core.shape, dtype=bool)
    return np.isin(lab, small_ids)


def thicken_boundaries(src, colored, white_w=WHITE_W):
    """以原底圖的線條 mask 加粗縣市界／鄉鎮界；海岸線最後覆蓋回原藍色。"""
    a = src.astype(np.int16)
    coast = (a == np.array(COAST_RGB, dtype=np.int16)).all(axis=2)
    gray_orig = (a == np.array(LAND_GRAY_RGB, dtype=np.int16)).all(axis=2)
    sea = (a == np.array(SEA_RGB, dtype=np.int16)).all(axis=2)
    grayish = (a.max(axis=2) - a.min(axis=2)) <= GRAY_T
    black = grayish & (a.max(axis=2) <= BLACK_T)
    white = grayish & (a.min(axis=2) >= WHITE_T)

    fill0 = ~(coast | gray_orig | sea | black | white)
    land_core = fill0 | gray_orig | white
    small = find_small_islands(land_core)
    black = black & ~small
    white = white & ~small
    black_d = dilate(black, BLACK_W) & ~small
    white_d = dilate(white, white_w) & ~small

    out = colored.copy()
    out[white_d] = WHITE_RGB
    out[black_d] = WHITE_RGB      # 縣市界與鄉鎮界同為白線，粗細區分層級
    out[coast] = COAST_RGB
    stats = {"black": (int(black.sum()), int(black_d.sum())),
             "white": (int(white.sum()), int(white_d.sum())),
             "small": int(small.any(axis=0).sum())}
    return out, stats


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


def load_correspondence():
    """讀舊對照表 → list of (color_hex, county_core, town_core, name)。"""
    df = pd.read_excel(CORR_XLSX, sheet_name="Sheet1")
    towns = []
    for _, row in df.iterrows():
        hx = row.get("填充顏色 (HEX)")
        if pd.isna(hx):
            continue
        county = norm_county(row.get("縣市"))
        name = str(row.get("地名")).strip()
        towns.append((str(hx).strip().upper(), county, norm_town_core(name), name))
    return towns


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


def main():
    print("=" * 62)
    print("  2026 九合一選舉 各鄉鎮市區得票率地圖")
    print("=" * 62)

    results, files, conflicts = load_results()
    towns = load_correspondence()
    print(f"  讀入 {len(files)} 個資料檔，{len(results)} 個鄉鎮市區；"
          f"底圖對照表 {len(towns)} 個鄉鎮市區")
    if conflicts:
        print(f"  ※ 同黨加總會改寫領先者的鄉鎮 {len(conflicts)} 個；"
              f"本圖仍以單一候選人為準：")
        for county, town, cand, party, rate, agg_party, agg_votes, agg_rate in conflicts:
            print(f"      {county}{town}: {cand}（{party}）{rate:.2f}%"
                  f" ｜ 若加總 {agg_party} 為 {agg_rate:.2f}%")

    scheme = assign_schemes([r["party"] for r in results.values()])
    stops_all = {k: list(zip(LEVELS, colors)) for k, colors in RAMPS.items()}

    # ------------- 對照表 → 底圖色 → 填色 -------------
    color2fill = {}
    matched = set()
    no_data = []
    for hx, county, core, disp in towns:
        key = (county, core)
        rec = results.get(key)
        if rec is None:
            fill = CANVAS_COLOR
            no_data.append(f"{county}{disp}")
        else:
            matched.add(key)
            fill = get_color_by_value(rec["rate"], stops_all[scheme[rec["party"]]])
        color2fill[hex2rgb(hx)] = hex2rgb(fill)

    orphan = sorted(set(results) - matched)
    print(f"  對照表成功配對 {len(matched)} 個；無資料 {len(no_data)} 個")
    if no_data:
        print(f"  ※ 無資料（填底色）: {'、'.join(no_data[:20])}"
              f"{' …' if len(no_data) > 20 else ''}")
    if orphan:
        print(f"  ※ 資料有但底圖對照表找不到（不著色）: {orphan[:20]}")

    # ------------- 底圖重著色 -------------
    arr = np.array(Image.open(BASE_PNG).convert("RGB"))
    key = rgb_key(arr)
    uniq, inv = np.unique(key.ravel(), return_inverse=True)
    new_uniq = uniq.copy()
    for i, u in enumerate(uniq):
        c = ((int(u) >> 16) & 255, (int(u) >> 8) & 255, int(u) & 255)
        f = color2fill.get(c)
        if f is not None:
            new_uniq[i] = (f[0] << 16) | (f[1] << 8) | f[2]
    out_key = new_uniq[inv].reshape(key.shape)
    out_arr = np.empty(arr.shape, dtype=np.uint8)
    out_arr[..., 0] = (out_key >> 16) & 255
    out_arr[..., 1] = (out_key >> 8) & 255
    out_arr[..., 2] = out_key & 255
    out_arr, line_stats = thicken_boundaries(arr, out_arr, WHITE_W)
    print(f"  邊界加粗           : 縣市界白線 {line_stats['black'][0]}→{line_stats['black'][1]}px"
          f"（{BLACK_W}px）；鄉鎮白線 {line_stats['white'][0]}→{line_stats['white'][1]}px"
          f"（{WHITE_W}px）")
    base = Image.fromarray(out_arr).convert("RGB")
    W, H = base.size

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

    final_img = Image.new("RGB", (W, H), hex2rgb(CANVAS_COLOR))
    final_img.paste(base, (0, 0))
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

    print(f"  輸出: {OUT_PNG}  ({W}×{H}px)")
    print(f"     圖例: 錨點 {LEG_BOX[0]},{LEG_BOX[1]}，"
          f"{legend_img.width}×{legend_img.height}px")
    print("=" * 62)


if __name__ == "__main__":
    main()
