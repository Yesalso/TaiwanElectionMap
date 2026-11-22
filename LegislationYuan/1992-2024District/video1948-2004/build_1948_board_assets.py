# -*- coding: utf-8 -*-
"""
build_1948_board_assets.py — 1948 第一屆看板的兩張新地圖素材
（使用者指定 2026-11-22）

輸出（video1948-2004/assets/）：
  tw1948_mongol.png  ← LegislationYuan/1948/蒙古_當選.png（1557×1244）
      白底 → 透明；黑線 → 白線；#A6A6A6 灰色「當選」標注文字保留原色。
      黑→白的銜接：與黑線相鄰的灰階過渡像素按「白墨 alpha=255-L」平滑過渡；
      標注文字四周有 2px 白暈（build_mongol_1948.py 的 HALO）、不與黑線相鄰，
      不會被誤判成線的過渡，整字保留。
  tw1948_ward.png    ← LegislationYuan/1948/ward.png（2689×2206）
      #3F48CC 藍色填色 → 透明；白底 → 透明（陸地與海域都露出看板深色底）；
      #000000 黑線 → 描成 5px 白線（省界）；#0000FF 藍色海岸線 → 5px 白線；
      #A1A1A1 灰線 → 加粗成 4px、保留原灰色（縣市級細線，
      與 5px 白線形成「省界亮、縣界灰」的層次，照使用者只要求「加粗」的字面）。
      小區域保護（使用者指定「不要加粗以後就把原本區域給覆蓋了」）：
      加粗後若某行政區白面被線完全蓋住（面積 < 4000px 且覆蓋 ≥97%），
      把該面侵蝕 1px 的內部挖回不畫線，小區域仍是可見的空洞而不是線團。

素材保持原解析度，縮放交給渲染器的 contain()。
"""

import os
import sys

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.abspath(os.path.join(HERE, "..", "..", "1948"))
OUT = os.path.join(HERE, "assets")

MONGOL_SRC = os.path.join(SRC_DIR, "蒙古_當選.png")
WARD_SRC = os.path.join(SRC_DIR, "ward.png")

BLUE = np.array([63, 72, 204])       # #3F48CC 陸地填色 → 透明
GRAY = np.array([161, 161, 161])     # #A1A1A1 縣市級細線
BLACK_W = 5                          # 黑線描成 5px 白線
GRAY_W = 4                           # 灰線加粗成 4px（保留灰色）


def save(arr, path):
    img = Image.fromarray(arr, "RGBA")
    tmp = path + ".tmp.png"
    img.save(tmp)
    os.replace(tmp, path)
    print(f"  -> {os.path.basename(path)}  {img.width}×{img.height}")


def dilate(mask, size):
    """方形結構元素膨脹：把 1px 線加粗到 size px（積分圖，O(h·w)）。
    與 build_map_assets.py 同一支（支援偶數寬度）。"""
    h, w = mask.shape
    m = mask.astype(np.int32)
    ii = np.zeros((h + 1, w + 1), dtype=np.int32)
    ii[1:, 1:] = m.cumsum(0).cumsum(1)
    lo = -(size // 2) if size % 2 else -(size // 2) + 1
    hi = size // 2 if size % 2 else size // 2
    y0 = np.clip(np.arange(h) + lo, 0, h)
    y1 = np.clip(np.arange(h) + hi + 1, 0, h)
    x0 = np.clip(np.arange(w) + lo, 0, w)
    x1 = np.clip(np.arange(w) + hi + 1, 0, w)
    win = (ii[np.ix_(y1, x1)] - ii[np.ix_(y0, x1)]
           - ii[np.ix_(y1, x0)] + ii[np.ix_(y0, x0)])
    return win > 0


def label_4conn(mask):
    """4 鄰域連通標記（游程 + 並查集）——與 build_mongol_1948.py 同一支：
    1px 階梯狀界線在 8 鄰域下會被斜穿，白面必須用 4 鄰域。"""
    h = mask.shape[0]
    rows, runs = [], []
    for y in range(h):
        row = mask[y]
        if not row.any():
            rows.append([])
            continue
        d = np.diff(np.concatenate(([0], row.astype(np.int8), [0])))
        idx = []
        for a, b in zip(np.nonzero(d == 1)[0].tolist(),
                        np.nonzero(d == -1)[0].tolist()):
            idx.append(len(runs))
            runs.append((y, a, b))
        rows.append(idx)
    n = len(runs)
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for y in range(1, h):
        prev, cur = rows[y - 1], rows[y]
        i = j = 0
        while i < len(prev) and j < len(cur):
            _, pa, pb = runs[prev[i]]
            _, ca, cb = runs[cur[j]]
            if pa < cb and ca < pb:
                ra, rb = find(prev[i]), find(cur[j])
                if ra != rb:
                    parent[ra] = rb
                if pb < cb:
                    i += 1
                else:
                    j += 1
            elif pb <= ca:
                i += 1
            else:
                j += 1
    lab = np.zeros(mask.shape, np.int32)
    roots = {}
    for k, (y, a, b) in enumerate(runs):
        lab[y, a:b] = roots.setdefault(find(k), len(roots) + 1)
    return lab, len(roots)


def erode1(mask):
    img = Image.fromarray((mask * 255).astype(np.uint8))
    return np.array(img.filter(ImageFilter.MinFilter(3))) > 0


# ---------------------------------------------------------------- 蒙古圖

def build_mongol():
    """蒙古_當選.png → 白底透明、黑線白線、灰字保留。"""
    a = np.asarray(Image.open(MONGOL_SRC).convert("RGB")).astype(np.int16)
    L = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    chroma = a.max(2) - a.min(2)

    white_bg = L >= 245                       # 白底（含文字白暈）→ 透明
    black = L <= 60                           # 黑線本體
    # 灰色標注文字（#A6A6A6 及其往白暈的過渡）：不與黑線相鄰的中間灰
    near_line = dilate(black, 3)              # 黑線 1px 鄰域（線的灰階過渡）
    grayish = (chroma <= 8) & (L > 60) & (L < 245)
    text = grayish & ~near_line               # 文字＋文字 AA → 原色保留
    # 其餘（線的灰階過渡、萬一有的彩色過渡）→ 白墨 alpha=255-L

    h, w = L.shape
    rgba = np.zeros((h, w, 4), np.uint8)
    ink = (~white_bg) & (~text)               # 要變白墨的部分
    rgba[..., 0] = 255
    rgba[..., 1] = 255
    rgba[..., 2] = 255
    rgba[..., 3] = np.where(ink, np.clip(255 - L, 0, 255), 0).astype(np.uint8)
    rgba[black, 3] = 255
    rgba[text] = np.dstack([a, np.full_like(L, 255)])[text].astype(np.uint8)
    save(rgba, os.path.join(OUT, "tw1948_mongol.png"))
    print(f"蒙古圖  白底透明 {int(white_bg.sum())}px、黑線白線 {int(black.sum())}px、"
          f"灰字保留 {int(text.sum())}px")


# ---------------------------------------------------------------- ward 圖

def build_ward():
    """ward.png → 藍填色與白底透明、黑線 5px 白線、灰線 4px 保留灰、
    小區域白面保護。"""
    a = np.asarray(Image.open(WARD_SRC).convert("RGB")).astype(np.int16)
    h, w = a.shape[:2]
    L = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    chroma = a.max(2) - a.min(2)
    mn = a.min(2)

    white_bg = mn >= 245                                   # 海域白底 → 透明
    blue = np.abs(a - BLUE).max(2) <= 28                   # 陸地填色 → 透明
    # 藍色海岸線 #0000FF（純藍細線，使用者指定保留）：與 #3F48CC 填色用
    # 「R、G 低＋B 高」區分（填色 B=204 在門檻外），與白／灰／黑的過渡
    # 像素交給 5px 加粗覆蓋。其餘藍系（淺藍 (85,204,255) 海面／港澳小塊）
    # 仍是「面」，照舊摳成透明。
    blue_line = (a[..., 0] <= 40) & (a[..., 1] <= 40) & (a[..., 2] >= 200)
    # #3F48CC 之外的「藍系面」→ 透明（B 明顯高於 R、G 平均）
    bluish = (a[..., 2] - (a[..., 0] + a[..., 1]) / 2.0 >= 25) & ~blue_line
    gray_line = (np.abs(a - GRAY).max(2) <= 24) & (chroma <= 12)
    black = (a.max(2) <= 60) & ~gray_line

    # 線加粗
    white_lines = dilate(black, BLACK_W)                   # 黑線 → 5px 白線
    white_lines |= dilate(blue_line, BLACK_W)              # 藍色海岸線 → 5px 白線
    gray_thick = dilate(gray_line, GRAY_W)                 # 灰線 → 4px（灰）
    white_lines |= (L <= 200) & ~bluish & ~white_bg & ~blue \
        & ~gray_thick & ~gray_line                         # 黑線的深色過渡併入白線
    thick = white_lines | gray_thick

    # ---- 小區域保護：原始線（未加粗）圍出的白面，若被加粗線整個蓋住，
    #      挖回侵蝕 1px 的內部（該處回歸透明，行政區仍可辨認）
    line_orig = black | gray_line
    lab, n = label_4conn(~line_orig)
    areas = np.bincount(lab.ravel())
    carved = 0
    sizes = np.bincount(lab.ravel())
    small_ids = np.nonzero((sizes < 4000) & (sizes > 0))[0]
    for i in small_ids:
        face = lab == i
        cov = (thick & face).sum() / float(sizes[i])
        if cov >= 0.97:
            inner = erode1(face)
            if inner.any():
                thick[inner] = False
                carved += 1

    rgba = np.zeros((h, w, 4), np.uint8)
    # 白線
    rgba[white_lines] = (255, 255, 255, 255)
    # 灰線（保留 #A1A1A1）
    rgba[gray_thick] = (161, 161, 161, 255)
    print(f"ward 圖  黑線 5px 白線 {int(black.sum())}px、灰線 4px {int(gray_line.sum())}px、"
          f"透明 {int((white_bg | blue | bluish).sum())}px、"
          f"小區域挖回 {carved} 個")
    save(rgba, os.path.join(OUT, "tw1948_ward.png"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    print("== 蒙古_當選.png → tw1948_mongol.png ==")
    build_mongol()
    print("== ward.png → tw1948_ward.png ==")
    build_ward()
