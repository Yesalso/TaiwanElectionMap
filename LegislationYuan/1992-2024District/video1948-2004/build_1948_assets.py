# -*- coding: utf-8 -*-
"""
build_1948_assets.py — 把 1948 年兩張地圖轉成看板可用的透明底 PNG

延續 build_map_assets.py 的「邊界加粗原則」，但針對 1948 兩張素材的底色不同分别處理：

  · 主圖 district ← LegislationYuan/1948/第一屆立法院立法委員選舉.png
      白底 + 藍/紅/灰彩色排線填色 + 黑線（省界／海岸線）。
      處理：①白色背景 → alpha 0（透明）；②黑線 → 6px 白線（與 video 版同口徑）；
            ③彩色填色原樣保留（暗底上仍可見，文革風格的斜線）。
      注意：黑線加粗畫白後，白色背景判別要在**原圖**上做，避免把新畫的白線摳掉。

  · 輔圖 county ← LegislationYuan/1948/1948_transparent.png
      透明底 + 彩色細線（紅/品紅/藍/綠/深藍），沒有黑白線。
      處理：①所有彩色不透明像素 → 統一改白；②再 5px 膨脹加粗（原白線口徑）。
            透明底保持不變。

產物：assets/tw1948_district.png、assets/tw1948_county.png
"""

import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets")

_D1948 = os.path.join(HERE, os.pardir, os.pardir, "1948")
# 磁碟實際檔名為簡體；保留繁體做相容切換
SRC_DISTRICT = os.path.join(_D1948, "第一届立法院立法委员选举.png")
if not os.path.exists(SRC_DISTRICT):
    SRC_DISTRICT = os.path.join(_D1948, "第一屆立法院立法委員選舉.png")
SRC_COUNTY = os.path.join(_D1948, "1948_transparent.png")

# ---------------------------------------------------------------- 邊界加粗（同 video 版）
BLACK_T = 20          # 通道最大值 <= 20 視為黑線
BLACK_W = 6           # 黑線 → 6px 白線（video 現行口徑）
WHITE_W = 5           # 原白線／彩線 → 5px 白線
WHITE_T = 240         # 通道最小值 >= 240 視為白（主圖背景）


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


def build_district(src, dst):
    """主圖：白底轉透明 + 黑線改 6px 白線，保留彩色排線填色。"""
    im = Image.open(src).convert("RGBA")
    a = np.asarray(im).copy()
    rgb = a[..., :3]
    h, w = rgb.shape[:2]

    grayish = (rgb.max(axis=2) - rgb.min(axis=2)) <= 6
    black = grayish & (rgb.max(axis=2) <= BLACK_T)
    white_bg = grayish & (rgb.min(axis=2) >= WHITE_T)   # 白色背景（原圖判定）

    lines = dilate(black, BLACK_W)                       # 黑線 → 6px 白線

    out = a.copy()
    out[..., :3] = rgb
    out[lines, 0:3] = 255                                # 加粗的白線
    # 白底透明：只在「原圖是白、且未被白線覆蓋」處摳掉
    alpha = np.full((h, w), 255, dtype=np.uint8)
    alpha[white_bg & ~lines] = 0
    out[..., 3] = alpha

    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(out, "RGBA").save(dst)
    keep = int((alpha > 0).sum())
    print(f"主圖：{os.path.basename(src)} → {os.path.basename(dst)}  {w}×{h}  "
          f"黑線 {int(black.sum())}px → {BLACK_W}px 白線；白底摳透明 "
          f"{int((white_bg & ~lines).sum())}px；保留 {keep}px")
    return dst


def build_county(src, dst):
    """輔圖：透明底 + 彩色細線 → 統一改白 + 5px 加粗。"""
    im = Image.open(src).convert("RGBA")
    a = np.asarray(im).copy()
    rgb = a[..., :3]
    alpha0 = a[..., 3]
    h, w = rgb.shape[:2]

    # 不透明像素（彩色線）→ 白，5px 膨脹加粗
    ink = alpha0 > 128
    lines = dilate(ink, WHITE_W)

    out = np.zeros((h, w, 4), dtype=np.uint8)
    out[..., :3] = 255                   # 全部改白
    out[..., 3] = (lines * 255).astype(np.uint8)

    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(out, "RGBA").save(dst)
    print(f"輔圖：{os.path.basename(src)} → {os.path.basename(dst)}  {w}×{h}  "
          f"彩線 {int(ink.sum())}px → {WHITE_W}px 白線；透明底保持")
    return dst


if __name__ == "__main__":
    build_district(SRC_DISTRICT, os.path.join(OUT, "tw1948_district.png"))
    build_county(SRC_COUNTY, os.path.join(OUT, "tw1948_county.png"))
