# -*- coding: utf-8 -*-
"""build_national2_assets.py —— 「全國2」看板（村里圖為主圖）素材管線。

與 build_national_assets.py 的差別（2026-11-29 需求）：
  · 主圖改用「全臺灣2026年九合一選舉_縣市長村里得票率地圖.png」（白底，
    村里級，面積更大的一張）；
  · 輔助圖沿用 2026九合一_县市得票率地图.png 的既有成品
    dist/assets/national/county.png（不再重製）；
  · 主圖在生成素材時做「白線統一加粗 2px」：來源圖三種白線
    村里界 ≈1px、鄉鎮界 ≈3px、縣市界／海岸 ≈5px（實測與設計口徑一致），
    統一往外擴 1px（兩側合計 +2px）→ 3px／5px／7px。

主圖處理步驟：
  1. 白色遮罩 W（min(R,G,B) > 235）。
  2. 大塊白（開運算 15×15 橢圓核後仍留得住的）＝ 背景／離島放大框內的白底
     ／無資料村里的大塊白 → 全部摳成透明（與縣市圖「底色轉透明」同一待遇）。
  3. 細結構（W 減去大塊白）＝三種白界線 → 原樣保留並 dilate 3×3（+2px 寬），
     重塗純白。
  4. 裁到墨跡外框（含離島框），再降採樣到看板顯示尺寸的 2 倍（4K 版面
     顯示約 931×1281 px，素材出 ~1862×2562 px），瀏覽器貼圖更輕更快。

執行：
    python src/tools/build_national2_assets.py
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import national_map as NM

Image.MAX_IMAGE_PIXELS = None

# ---------------------------------------------------------------- 路徑
VILLAGE_SRC = os.path.join(NM.BASE, "map",
                           "全臺灣2026年九合一選舉_縣市長村里得票率地圖.png")
OUT_ASSETS = os.path.join(NM.ROOT, "dist", "assets", "national2")
OUT_VILLAGE = os.path.join(OUT_ASSETS, "village.png")
OUT_META = os.path.join(OUT_ASSETS, "maps2.json")

# 白線加粗：dilate 半徑 1（3×3 核）→ 每側 +1px、總寬 +2px
LINE_DILATE = 1
# 開運算核半徑：≥15px 寬的白塊算「背景／大塊白」，細線全部剝離
BG_OPEN_RADIUS = 7          # 15×15 核
WHITE_MIN = 235             # min(R,G,B) 高於此算白

# 降採樣目標：4K 版面主圖框 ≈ 621×854（板面座標）× 1.5（出圖倍率）＝
# 931×1281 px，素材出 2 倍線距 → 高度 2562。
TARGET_H = 2562


def imread_u(path):
    """cv2.imread 不吃中文路徑 → imdecode 代勞。"""
    return cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)


def build_village():
    os.makedirs(OUT_ASSETS, exist_ok=True)
    bgr = imread_u(VILLAGE_SRC)
    h, w = bgr.shape[:2]
    print("  · 來源 %s  %d×%d" % (os.path.basename(VILLAGE_SRC), w, h))

    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    white = (rgb.min(axis=2) > WHITE_MIN).astype(np.uint8)
    print("  · 白色遮罩 %.3f" % white.mean())

    # ---- 1. 大塊白（背景／離島框內白底／無資料大塊白） ----
    r = BG_OPEN_RADIUS
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    big_white = cv2.morphologyEx(white, cv2.MORPH_OPEN, kernel)
    print("  · 大塊白（摳透明）%.3f" % big_white.mean())

    # ---- 2. 細結構＝三種白界線 → 加粗 +2px ----
    lines = (white & ~big_white).astype(np.uint8)
    print("  · 白線遮罩 %.4f" % lines.mean())
    k = cv2.getStructuringElement(
        cv2.MORPH_ELLIPSE, (2 * LINE_DILATE + 1, 2 * LINE_DILATE + 1))
    lines_thick = cv2.dilate(lines, k)

    # ---- 3. 組 RGBA ----
    out = rgb.copy()
    alpha = np.where(big_white > 0, 0, 255).astype(np.uint8)
    out[lines_thick > 0] = 255                      # 白線重描成純白
    rgba = np.dstack([out, alpha])
    print("  · 白線 +2px 完成（dilate 半徑 %d）" % LINE_DILATE)

    # ---- 4. 裁墨跡外框（含離島放大框，往內縮會切到台灣端點 → 只往外 pad） ----
    ys, xs = np.where(alpha > 16)
    pad = NM.CROP_PAD
    x0, x1 = max(0, xs.min() - pad), min(w - 1, xs.max() + pad)
    y0, y1 = max(0, ys.min() - pad), min(h - 1, ys.max() + pad)
    rgba = rgba[y0:y1 + 1, x0:x1 + 1]
    print("  · 墨跡框 x %d..%d  y %d..%d  → %d×%d"
          % (x0, x1, y0, y1, rgba.shape[1], rgba.shape[0]))

    # ---- 5. 降採樣（Lanczos，透明邊緣乾淨） ----
    im = Image.fromarray(rgba, "RGBA")
    scale = TARGET_H / float(im.height)
    tw = int(round(im.width * scale))
    im = im.resize((tw, TARGET_H), Image.LANCZOS)
    im.save(OUT_VILLAGE, "PNG", optimize=True)
    print("  ✓ village %s  %d×%d（縮放 ×%.3f，%d KB）"
          % (os.path.basename(OUT_VILLAGE), im.width, im.height, scale,
             os.path.getsize(OUT_VILLAGE) // 1024))

    info = {
        "source": VILLAGE_SRC,
        "source_size": [w, h],
        "crop": [int(x0), int(y0), int(x1), int(y1)],
        "line_dilate": LINE_DILATE,
        "maps": {
            "village": {
                "file": os.path.basename(OUT_VILLAGE),
                "w": im.width, "h": im.height,
                "aspect": round(im.width / float(im.height), 6),
                "bytes": os.path.getsize(OUT_VILLAGE),
            },
        },
    }
    with open(OUT_META, "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=2)
    print("  ✓ 尺寸表 %s" % os.path.relpath(OUT_META, NM.ROOT))
    return info


def main():
    build_village()


if __name__ == "__main__":
    main()
