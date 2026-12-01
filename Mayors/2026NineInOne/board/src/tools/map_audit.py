# -*- coding: utf-8 -*-
"""map_audit.py —— 两张地图的「空间利用率」体检表。

把 dist/boards/<id>/layout.json 里两张图的实际图框换算成**墨迹面积**，
再除以可用区面积，看哪个县市的版面还空得厉害。调完 map_packer.py 的参数
（AUX_MIN_REL / MARGIN / GAP）之后跑一次，数字会立刻告诉你是变好还是变差。

  墨迹面积 = 图框面积 × 该县市地图素材的 alpha 覆盖率
             （map.png / map2.png 同轮廓，覆盖率相同）
  可用区   = 左右主卡之间、页眉之下、画布底边之上：x 560..2004, y 240..1436
             = 1,727,024 px²

用法（先跑 render_boards.mjs，layout.json 才有最新值）：
    python src/tools/map_audit.py
"""
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import county_map as CM

ROOT = CM.ROOT
X0, Y0, X1, Y1 = 560, 240, 2004, 1436
REGION = (X1 - X0) * (Y1 - Y0)
SLUG2COUNTY = {v: k for k, v in CM.COUNTY_SLUG.items()}


def fill_of(county):
    p = os.path.join(ROOT, "dist", "assets", "map", county, "map.png")
    a = np.asarray(Image.open(p).getchannel("A"))
    return float((a > 16).mean())


rows = []
for f in sorted(glob.glob(os.path.join(ROOT, "dist", "boards", "*", "layout.json"))):
    d = json.load(open(f, encoding="utf-8"))
    bid = os.path.basename(os.path.dirname(f))
    county = SLUG2COUNTY.get(bid.replace("2026-", ""), "?")
    mp = d.get("map") or {}
    m2 = d.get("map2") or {}
    fr1, fr2 = mp.get("frame") or {}, m2.get("frame") or {}
    if not (fr1 and fr2):
        continue
    fl = fill_of(county)
    ink1 = fr1["w"] * fr1["h"] * fl
    ink2 = fr2["w"] * fr2["h"] * fl
    n = len(json.load(open(os.path.join(ROOT, "src", "boards", bid, "meta.json"),
                           encoding="utf-8"))["candidates"])
    rows.append((county, n, ink1, ink2, ink1 + ink2, fl))

rows.sort(key=lambda r: r[4] / REGION)
print("%-8s %2s %10s %10s %10s %9s %6s" % ("縣市", "人", "主圖墨跡", "附圖墨跡",
                                          "合計", "占可用區", "覆蓋率"))
for county, n, a, b, s, fl in rows:
    print("%-8s %2d %10.0f %10.0f %10.0f %8.1f%% %5.1f%%"
          % (county, n, a, b, s, s / REGION * 100, fl * 100))
print("\n可用區 %.0f px²（1444×1196）" % REGION)
