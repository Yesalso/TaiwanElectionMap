# -*- coding: utf-8 -*-
"""
build_map_assets.py — 把海報地圖轉成看板可用的透明底 PNG

★ 依使用者指示：**只去海色、只等比例縮放，不做任何剪裁**。
  金馬離島面板、右上角圖例小方框、大陸輪廓、標題圖例 —— 海報裡有什麼就保留什麼，
  空間上一律不挖不切（先前挖大陸、切方框、抽離島的邏輯全部移除）。
  縮放由渲染器的 contain()（等比例 contain 進框）完成，素材本身保持原尺寸。

★ 2026-11-20：地圖來源改為 `map/` 支線新產出的 party_lead 系列（四張，均 3203×4404）：
    主圖 1  ← legislative_district_2024_party_lead_map.png    （選區級）
    主圖 2  ← legislative_township_2024_party_lead_map.png    （鄉鎮市區級）
    輔圖 1  ← legislative_election_2024_party_lead_map.png    （選舉得票級）
    輔圖 2  ← legislative_county_2024_party_lead_map.png      （縣市級）
  舊的 `video/2024.png`（鄉鎮）/ `video/2024-2.png`（縣市）不再使用。
"""

import argparse
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets")

# 1992-2024/map（同層）與 2008-2024/map（上兩層）
MAP_1992 = os.path.join(HERE, os.pardir, "map")
MAP_2008 = os.path.join(HERE, os.pardir, os.pardir, "2008-2024", "map")

# 2026-11-21：擴為 2008–2024 五屆 × 四張（render_board.py --year/--all 按
# 屆切換 tw{y}_*.png）。來源檔名只有年份差別：
#   主圖 1  ← map/legislative_district_{y}_party_lead_map.png       （選區級）
#   主圖 2  ← 2008-2024/map/legislative_township_{y}_party_lead_map.png
#   輔圖 1  ← map/legislative_election_{y}_party_lead_map.png       （選舉得票級）
#   輔圖 2  ← 2008-2024/map/legislative_county_{y}_party_lead_map.png
YEARS = (2008, 2012, 2016, 2020, 2024)
ROLES = [
    ("district", os.path.join(MAP_1992, "legislative_district_%d_party_lead_map.png"),
     "tw%d_district.png", "主圖 1 · 選區級"),
    ("township", os.path.join(MAP_2008, "legislative_township_%d_party_lead_map.png"),
     "tw%d_township.png", "主圖 2 · 鄉鎮市區級"),
    ("election", os.path.join(MAP_1992, "legislative_election_%d_party_lead_map.png"),
     "tw%d_election.png", "輔圖 1 · 選舉得票級"),
    ("county", os.path.join(MAP_2008, "legislative_county_%d_party_lead_map.png"),
     "tw%d_county.png", "輔圖 2 · 縣市級"),
]
ROLE_KEYS = tuple(r[0] for r in ROLES)


def select_jobs(years=None, roles=None):
    """按 --years / --roles 過濾 JOBS（不給就全跑，維持舊行為）。"""
    ys = set(years) if years else set(YEARS)
    rs = set(roles) if roles else set(ROLE_KEYS)
    return [(src % y, dst % y, f"{y} {role}")
            for y in YEARS for key, src, dst, role in ROLES
            if y in ys and key in rs]

SEA = np.array([50, 50, 50])             # 海報底色 #323232

# 2026-11-22：線條加粗（使用者指定）——提取地圖時同時處理兩套邊界線：
#   黑線 (0,0,0)           → 描成 6px 白線（縣市界／海岸線，原本在暗底上幾乎看不到）
#   原白線 (>=240 灰階)    → 加粗成 5px 白線（村里／鄉鎮級細線）
# 順序：先畫白線（覆蓋黑線），再去海色。threshold 見下，量測自 20 張源圖皆一致。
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
    # 偶數 size：lo..hi 共 size 格；奇數 size 亦同（例 size=3 → -1,0,1）
    y0 = np.clip(np.arange(h) + lo, 0, h)
    y1 = np.clip(np.arange(h) + hi + 1, 0, h)
    x0 = np.clip(np.arange(w) + lo, 0, w)
    x1 = np.clip(np.arange(w) + hi + 1, 0, w)
    win = (ii[np.ix_(y1, x1)] - ii[np.ix_(y0, x1)]
           - ii[np.ix_(y1, x0)] + ii[np.ix_(y0, x0)])
    return win > 0


def build(src, dst, role="", tol=14):
    """整張海報 → 透明底 PNG：白線加粗 → 只有「海色 → alpha 0」，其餘原樣保留。"""
    im = Image.open(src).convert("RGB")
    a = np.asarray(im).astype(np.int16)
    h, w = a.shape[:2]

    # 線條加粗：黑線 → 4px 白線；原白線 → 2px 白線。
    # 只取「黑白灰階」像素（max-min 很小），避免把藍／綠填色誤判成白線。
    grayish = (a.max(axis=2) - a.min(axis=2)) <= 6
    black = grayish & (a.max(axis=2) <= BLACK_T)
    white = grayish & (a.min(axis=2) >= WHITE_T)
    lines = dilate(black, BLACK_W) | dilate(white, WHITE_W)
    a = a.copy()
    a[lines] = 255

    fg = np.abs(a - SEA).max(axis=2) > tol

    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[..., :3] = a.astype(np.uint8)
    rgba[..., 3] = (fg * 255).astype(np.uint8)

    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, dst)
    Image.fromarray(rgba, "RGBA").save(out)
    print(f"{role}：{os.path.basename(src)} → {dst}  {w}×{h}  整張保留（黑線→6px白線／白線→5px，無剪裁）")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(
        description="海報地圖 → 看板用透明底 PNG（預設 2008–2024 五屆 × 四張全跑）")
    ap.add_argument("--years", nargs="+", type=int, default=None,
                    help="只跑這幾屆，例：--years 2012 2016")
    ap.add_argument("--roles", nargs="+", choices=ROLE_KEYS, default=None,
                    help="只跑這幾張圖：district / township / election / county")
    ap.add_argument("--list", action="store_true", help="只列出會跑的檔案，不執行")
    a = ap.parse_args()

    jobs = select_jobs(a.years, a.roles)
    if not jobs:
        raise SystemExit("沒有符合條件的檔案，請檢查 --years / --roles")
    for s, d, r in jobs:
        if a.list:
            print(f"[dry] {r}：{s} → {d}")
        else:
            build(s, d, r)
    if not a.list:
        print(f"完成 {len(jobs)} 張")
