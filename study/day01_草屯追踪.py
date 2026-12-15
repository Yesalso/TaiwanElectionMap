# -*- coding: utf-8 -*-
"""Day 1 讲义配套追踪脚本：只读，不修改任何输入、不写成品图。

对照讲义第 1 章：
  块 4 load_correspondence    → 368 条乡镇记录
  块 5 norm_town_core         → 草屯鎮 → 草屯
  块 6 parse_2024_votes       → 368 个 key / 16 个政党 / skipped
  块 7b 定色                   → 草屯鎮 37.319% → #B8E2FF
  块 7d np.unique + 调色板     → 419 色 / 草屯色桶号 173 / 9,832 像素
"""
import importlib.util
import os

import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(BASE, "County", "2024LegislatorParty.py")
spec = importlib.util.spec_from_file_location("lesson_m", SCRIPT)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

# ① 读对照表 + 归一化（块 4、5）
towns, c2n = m.load_correspondence()
for t in towns:
    t["core"] = m.norm_town_core(t["name"])
print(f"[1] 對照表: {len(towns)} 個鄉鎮、{len(c2n)} 個縣市碼")
print(f"    北投區原始紀錄: { {k: v for k, v in towns[0].items() if k in ('code','county','name','color_hex')} }")

# ② 读得票率（块 6）
data, cand_names, unmatched, skipped = m.parse_2024_votes()
print(f"[2] 得票資料: data={len(data)} 黨={len(cand_names)} skipped={skipped} unmatched={unmatched}")
print(f"    cand_names[:5] = {cand_names[:5]}")

# ③ 显示草屯鎮的归一化与定色（块 7b）
t = next(x for x in towns if x["name"] == "草屯鎮")
rec = data[("南投縣", t["core"])]
cand_list = [n for n, _ in m.CANDIDATES if n in cand_names]
cand_idx = {n: i for i, n in enumerate(cand_list)}
vals = {n: rec.get(n, float("nan")) for n in cand_list}
win = max(vals, key=lambda n: vals[n] if not np.isnan(vals[n]) else -1.0)
t["fill_hex"] = m.get_color_by_value(
    vals[win], m.RATE_COLOR_STOPS[m.CANDIDATES[cand_idx[win]][1]]
)
print(f"[3] 草屯鎮: core={t['core']} color_hex={t['color_hex']} win={win}"
      f" rate={vals[win]:.6f} fill_hex={t['fill_hex']}")
print(f"    三黨得票率: " + "、".join(f"{n}={vals[n]:.2f}%" for n in cand_list))

# ④ 其余代表案例（实验 2/检查问题用）
for county, name, note in [("新竹縣", "竹北市", "民眾黨唯一領先"),
                           ("台東縣", "金峰鄉", "全國最高領先率"),
                           ("新竹市", "北區", "全國最低領先率")]:
    x = next(y for y in towns if y["county"] == county and y["name"] == name)
    r = data[(x["county"], x["core"])]
    v = {n: r.get(n, float("nan")) for n in cand_list}
    w = max(v, key=lambda n: v[n] if not np.isnan(v[n]) else -1.0)
    f = m.get_color_by_value(v[w], m.RATE_COLOR_STOPS[m.CANDIDATES[cand_idx[w]][1]])
    print(f"    {county}{name}（{note}）: {w} {v[w]:.2f}% → {f}")

# ⑤ 复刻 7d 的调色板，检查草屯鎮色桶与像素数（块 7d）
arr = np.array(Image.open(m.COLORFUL_PNG).convert("RGB"))
rgb = arr.reshape(-1, 3)
uniq, inv = np.unique(rgb, axis=0, return_inverse=True)
old_rgb = np.array(m.hex2rgb(t["color_hex"]))
old_rgb_disp = tuple(int(x) for x in old_rgb)
idx = int(np.where((uniq == old_rgb).all(axis=1))[0][0])
print(f"[4] 底圖: 像素={rgb.shape[0]} 唯一色={len(uniq)}")
print(f"    草屯鎮 color_hex={t['color_hex']} (RGB {old_rgb_disp}) → 桶號 {idx}"
      f"，像素數 {int((inv == idx).sum())}")
print(f"    草屯鎮 fill_hex={t['fill_hex']} → RGB {m.hex2rgb(t['fill_hex'])}")

# ⑥ 若成品图已存在：核对草屯像素簇在输出里确实是 fill_hex（块 7d/7e）
OUT = m.OUT_PNG
if os.path.exists(OUT):
    out = np.array(Image.open(OUT).convert("RGB"))
    mask = (inv == idx).reshape(arr.shape[:2])
    colors = np.unique(out[:arr.shape[0], :arr.shape[1]][mask], axis=0)
    print(f"[5] 成品圖 {out.shape[1]}×{out.shape[0]}：草屯鎮 {int(mask.sum())} 個像素 RGB ="
          f" {colors.tolist()}（是否等於 {list(m.hex2rgb(t['fill_hex']))}："
          f"{np.array_equal(colors, np.array([m.hex2rgb(t['fill_hex'])], dtype=np.uint8))}）")
