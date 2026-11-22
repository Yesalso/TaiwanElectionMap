"""
把 1948-5_recolored.png 里的红线改成黑线那种画法（1 像素对角链）。

红线现状：45° 画成「横 1 格 + 竖 1 格」的直角台阶（4-连通），
          每行 2 像素，H/V 均段长 ~1.9，纯对角点 0.9%
黑线现状：45° 画成对角 1 格（8-连通 Bresenham），
          每行 1 像素，H/V 均段长 ~1.4，纯对角点 ~15%

核心：按 8-连通意义的连通数找「可删的直角折角」逐点收缩。
      环上紧邻算相邻；隔一位只在两端都在十字方向时才算相邻
      （两个斜向邻居隔一位实际差 2 格，并不相接）。
      收缩只在简单点上进行，所以连通块数、端点位置、几何走向都不变。
"""

import os

import numpy as np
from PIL import Image

SRC = "1948-5_recolored.png"
DST = "1948-5_recolored_thin.png"
RED = (237, 28, 36)

# 0 上, 1 右上, 2 右, 3 右下, 4 下, 5 左下, 6 左, 7 左上
RING = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]


def red_mask(a):
    return ((np.abs(a[:, :, 0].astype(int) - 237) < 40)
            & (np.abs(a[:, :, 1].astype(int) - 28) < 60)
            & (np.abs(a[:, :, 2].astype(int) - 36) < 60))


def ring_components(vals):
    idx = [i for i, v in enumerate(vals) if v]
    if not idx:
        return 0
    parent = {i: i for i in idx}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for a in idx:
        for b in idx:
            if a >= b:
                continue
            d = min((a - b) % 8, (b - a) % 8)
            if d == 1 or (d == 2 and a % 2 == 0 and b % 2 == 0):
                ra, rb = find(a), find(b)
                if ra != rb:
                    parent[ra] = rb
    return len({find(i) for i in idx})


def thin_8conn(m):
    im = np.pad(m.astype(np.uint8), 1)
    removed = 0
    for _ in range(20):
        changed = False
        ys, xs = np.nonzero(im)
        for y, x in zip(ys.tolist(), xs.tolist()):
            if im[y, x] == 0:
                continue
            vals = [im[y + dy, x + dx] for dy, dx in RING]
            b = int(sum(vals))
            if b < 2:
                continue
            if ring_components(vals) == 1:
                im[y, x] = 0
                removed += 1
                changed = True
        if not changed:
            break
    print(f"  收缩删除 {removed} px")
    return im[1:-1, 1:-1].astype(bool)


def report(m, name):
    tot_h = tot_v = n_h = n_v = 0
    for y in range(m.shape[0]):
        d = np.diff(np.concatenate(([0], m[y].astype(int), [0])))
        tot_h += int(m[y].sum()); n_h += len(np.nonzero(d == 1)[0])
    for x in range(m.shape[1]):
        d = np.diff(np.concatenate(([0], m[:, x].astype(int), [0])))
        tot_v += int(m[:, x].sum()); n_v += len(np.nonzero(d == 1)[0])
    p = np.pad(m.astype(np.uint8), 1)
    n4 = p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]
    n8 = (sum(p[i:i + m.shape[0], j:j + m.shape[1]] for i in range(3) for j in range(3))
          - p[1:-1, 1:-1])
    iso = int((n4[m] == 0).sum())
    print(f"  {name}: px={int(m.sum())}  H段均长={tot_h / max(n_h,1):.2f}  "
          f"V段均长={tot_v / max(n_v,1):.2f}  纯对角点={iso} ({iso / max(m.sum(),1) * 100:.1f}%)  "
          f"孤立点={int((n8[m] == 0).sum())}")


def main():
    src = np.array(Image.open(SRC).convert("RGB"))
    mask = red_mask(src)
    print("改造前红线:"); report(mask, "before")

    ys, xs = np.nonzero(mask)
    y0, y1 = ys.min() - 6, ys.max() + 7
    x0, x1 = xs.min() - 6, xs.max() + 7
    sub = mask[y0:y1, x0:x1]

    sk = thin_8conn(sub)
    print("改造后红线:"); report(sk, "after")

    out = src.copy()
    out[mask] = (255, 255, 255)
    region = out[y0:y1, x0:x1]
    paint = sk & (np.all(region == 255, axis=2) | sub)
    region[paint] = RED
    out[y0:y1, x0:x1] = region

    # 直接覆盖会被预览面板锁住（Errno 22），先写临时文件再替换
    tmp = DST + ".tmp.png"
    Image.fromarray(out).save(tmp)
    os.replace(tmp, DST)
    print(f"saved {DST}  (被前景遮挡而跳过的点: {int((sk & ~paint).sum())})")


if __name__ == "__main__":
    main()
