# -*- coding: utf-8 -*-
"""临时审计：统计每张看板两张地图的实际墨迹面积与可用区占用率。"""
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import county_map as CM

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AVAIL = (560, 196, 2004, 1432)


def ink_ratio(path):
    im = Image.open(path).convert("RGBA")
    a = np.asarray(im.getchannel("A"))
    return float((a > 16).mean()), im.size


rows = []
for p in sorted(glob.glob(os.path.join(ROOT, "dist", "boards", "*", "layout.json"))):
    d = json.load(open(p, encoding="utf-8"))
    county = d["meta"]["county"] if "meta" in d else ""
    src = os.path.basename(os.path.dirname(p))
    # 从 meta.json 取 county
    mp = os.path.join(ROOT, "src", "boards", src, "meta.json")
    if os.path.isfile(mp):
        county = json.load(open(mp, encoding="utf-8"))["meta"]["county"]
    r1, sz1 = ink_ratio(os.path.join(ROOT, "dist", "assets", "map", county, "map.png"))
    r2, sz2 = ink_ratio(os.path.join(ROOT, "dist", "assets", "map", county, "map2.png"))
    f = d["map"]["frame"]
    dr = d["map2"]["drawn"]
    a1 = f["w"] * f["h"] * r1
    a2 = dr["w"] * dr["h"] * r2
    total_a = a1 + a2
    avail_a = (AVAIL[2] - AVAIL[0]) * (AVAIL[3] - AVAIL[1])
    # 两图合并外接框
    bbox_area = ((max(f["x"] + f["w"], dr["x"] + dr["w"]) - min(f["x"], dr["x"]))
                 * (max(f["y"] + f["h"], dr["y"] + dr["h"]) - min(f["y"], dr["y"])))
    n = len(d.get("candidates", []))
    rows.append((county, n, sz1, f["w"], f["h"], r1, a1, sz2, dr["w"], dr["h"], r2, a2,
                 total_a / avail_a * 100, bbox_area / avail_a * 100,
                 f["x"], dr["x"]))

print("%-6s %2s %-12s %6s %-12s %6s | %8s %8s | %6s %6s | %5s %5s" %
      ("县市", "n", "map框", "ink%", "map2框", "ink%", "墨迹1", "墨迹2", "总占%", "框占%", "x1", "x2"))
for r in sorted(rows, key=lambda t: t[12]):
    print("%-6s %2d %4.0fx%-5.0f %5.1f%% %4.0fx%-5.0f %5.1f%% | %8.0f %8.0f | %5.1f %5.1f | %5.0f %5.0f" %
          (r[0], r[1], r[3], r[4], r[5] * 100, r[8], r[9], r[10] * 100,
           r[6], r[11], r[12], r[13], r[14], r[15]))
