# -*- coding: utf-8 -*-
"""
处理：
D:\Windows\TaiwanElection\LegislationYuan\1948\1948-5.png

规则：
1. #1DCFC8 / #21EAE3 相近色 -> #000000
2. #292F85 / #424894 相近色 -> #ED1C24
3. #55CCFF / #0000FF / #99CCFF 保留
4. 其余颜色 -> 白色
"""

import numpy as np
from PIL import Image

SRC = r"D:\Windows\TaiwanElection\LegislationYuan\1948\1948-5.png"
DST = r"D:\Windows\TaiwanElection\LegislationYuan\1948\1948-5_recolored.png"

# RGB 欧氏距离容差。30 表示与目标色距离 <= 30 都算相近。
# 如果想只匹配完全相同的颜色，改成 0。
TOLERANCE = 30.0


def hex2rgb(text):
    text = text.strip().lstrip("#")
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


# 每条规则：(源颜色, 输出颜色)
rules = []

# 第一组：两个青绿色相近色 -> 黑色
for c in ("1DCFC8", "21EAE3","1AB7B1"):
    rules.append((hex2rgb(c), hex2rgb("000000")))

# 第二组：两个深蓝色相近色 -> 红色
for c in ("292F85", "424894","292F85","5A5FA1","595EA0"):
    rules.append((hex2rgb(c), hex2rgb("ED1C24")))

# 第三组：保留这三种蓝色，并把相近颜色吸附到标准色
for c in ("55CCFF", "0000FF", "99CCFF","000000"):
    rgb = hex2rgb(c)
    rules.append((rgb, rgb))


def main():
    rgb = np.array(Image.open(SRC).convert("RGB"))
    h, w, _ = rgb.shape

    rgb_i = rgb.astype(np.int16)

    best_dist = np.full((h, w), np.inf, dtype=np.float32)
    best_index = np.full((h, w), -1, dtype=np.int16)

    # 为每个像素找最接近的规则颜色
    for k, (src_rgb, _) in enumerate(rules):
        diff = np.abs(rgb_i - np.array(src_rgb, dtype=np.int16))
        dist = np.sqrt((diff.astype(np.float32) ** 2).sum(axis=2))

        closer = dist < best_dist
        best_dist[closer] = dist[closer]
        best_index[closer] = k

    # 默认全部白色
    out = np.full((h, w, 3), 255, dtype=np.uint8)

    # 应用规则
    for k, (_, out_rgb) in enumerate(rules):
        mask = (best_index == k) & (best_dist <= TOLERANCE)
        out[mask] = np.array(out_rgb, dtype=np.uint8)

    Image.fromarray(out).save(DST, optimize=True)
    print("完成：", DST)
    print("容差：", TOLERANCE)


if __name__ == "__main__":
    main()