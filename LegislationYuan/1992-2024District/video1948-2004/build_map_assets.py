# -*- coding: utf-8 -*-
"""
build_map_assets.py — 把 1992–2004 海報地圖轉成看板可用的透明底 PNG

2026-11-22：本目錄（video1948-2004）改為渲染 1992–2004 五屆：
  · 主圖 1（district）← map/1992-2004/legislative_election_{y}_party_lead_map.png
                       （政黨領先地圖，選區／鄉鎮級）
  · 輔圖 2（county）  ← map_county/{y}年立法委員選舉_縣市得票率地圖.png（縣市級）
  渲染器只用 MAP_FILES["district"] / ["county"] 兩張，故只產這兩套。

★ 只去海色、只等比例縮放、不剪裁（海報裡有什麼就保留什麼）。
  縮放由渲染器的 contain() 完成，素材本身保持原尺寸 3203×4404。

★ 2026-11-22：線條加粗（從 video/build_map_assets.py 移植，使用者指定）——
  提取地圖時同時處理兩套邊界線：
    黑線 (0,0,0)        → 描成 6px 白線（縣市界／海岸線，原本在暗底上幾乎看不到）
    原白線 (>=240 灰階) → 加粗成 5px 白線（村里／鄉鎮級細線）
  順序：先畫白線（覆蓋黑線），再去海色。threshold 量測自 20 張源圖皆一致。
"""

import os
import glob
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets")

MAP_DIR = os.path.join(HERE, os.pardir, "map", "1992-2004")
COUNTY_DIR = os.path.join(HERE, os.pardir, "map_county")

YEARS = (1992, 1995, 1998, 2001, 2004)

# 主圖：政黨領先地圖（檔名固定）；輔圖：縣市得票率地圖（檔名含繁體字，用 glob 匹配）
def _county_src(year):
    hits = glob.glob(os.path.join(COUNTY_DIR, f"{year}年*縣市*得票率地圖.png"))
    if len(hits) != 1:
        raise FileNotFoundError(f"map_county 下 {year} 年縣市圖應恰好 1 張，實際 {hits}")
    return hits[0]


JOBS = []
for y in YEARS:
    JOBS.append((os.path.join(MAP_DIR, f"legislative_election_{y}_party_lead_map.png"),
                 f"tw{y}_district.png", f"{y} 主圖 · 選區級"))
    JOBS.append((_county_src(y),
                 f"tw{y}_county.png", f"{y} 輔圖 · 縣市級"))

SEA = np.array([50, 50, 50])             # 海報底色 #323232

# ---------------------------------------------------------------- 線條加粗
BLACK_T = 20          # 通道最大值 <= 20 視為黑線（源圖黑線是純 (0,0,0)）
WHITE_T = 240         # 通道最小值 >= 240 視為白線（原白線 254/255）
BLACK_W = 6           # 黑線改成 6px 白線
WHITE_W = 5           # 原白線加粗到 5px


def dilate(mask, size):
    """方形結構元素膨脹：把 1px 線加粗到 size px（積分圖，O(h·w)）。"""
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


def build(src, dst, role="", tol=14, black_w=BLACK_W, white_w=WHITE_W):
    """整張海報 → 透明底 PNG：白線加粗 → 只有「海色 → alpha 0」，其餘原樣保留。

    white_w=0 時**不做白線加粗**（2026-11-22：1969–1989 的選區標註圖上，
    淺色選區的標籤是「深字＋白描邊」，白描邊被加粗 5px 會把字糊成白團，
    故該批素材只把黑線描白、不動原有白線）。
    """
    im = Image.open(src).convert("RGB")
    a = np.asarray(im).astype(np.int16)
    h, w = a.shape[:2]

    # 線條加粗：黑線 → 6px 白線；原白線 → 5px 白線。
    # 只取「黑白灰階」像素（max-min 很小），避免把藍／綠填色誤判成白線。
    grayish = (a.max(axis=2) - a.min(axis=2)) <= 6
    black = grayish & (a.max(axis=2) <= BLACK_T)
    white = grayish & (a.min(axis=2) >= WHITE_T)
    lines = dilate(black, black_w) if black_w else black
    if white_w:
        lines = lines | dilate(white, white_w)
    a = a.copy()
    a[lines] = 255

    fg = np.abs(a - SEA).max(axis=2) > tol

    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[..., :3] = a.astype(np.uint8)
    rgba[..., 3] = (fg * 255).astype(np.uint8)

    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, dst)
    Image.fromarray(rgba, "RGBA").save(out)
    print(f"{role}：{os.path.basename(src)} → {dst}  {w}×{h}  整張保留"
          f"（黑線→{black_w}px白線"
          + (f"／白線→{white_w}px" if white_w else "") + "，無剪裁）")
    return out


if __name__ == "__main__":
    for s, d, r in JOBS:
        build(s, d, r)
