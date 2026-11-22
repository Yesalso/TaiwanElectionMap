"""1948-8：在 1948-7 的基础上给线加粗、并处理落在水域上的界线。

规则
  1. #A1A1A1 的立法委员界线：
       - 落在水域内的 → 描成白色（水域含陆地蓝紫 63,72,204、海面 85,204,255、
         浅海 153,204,255、湖泊 0,0,255），这样浮在水面上的零碎界线不会突兀；
       - 其余 → 仍是 #A1A1A1；
       两种都加粗到 2px（1px 线用 2x2 结构元素膨胀，正好变 2px）。
  2. 全部黑线 (0,0,0) 加粗到 3px（1px 线用 3x3 结构元素膨胀）。
  3. 小区域保护：加粗会往两侧各吃 1px，细碎图斑可能被吃穿。图斑的边界从
     1948-6.png 里取（那里每个图斑是整块纯色，不会被排线切碎），凡面积小于
     SMALL_LIMIT 的图斑，先试算加粗会吃掉它多少像素，若剩余不足 MIN_KEEP 比例，
     这个图斑整块放弃加粗，宁可那段线细一点，也不让图斑消失。
"""

import os
import sys

import numpy as np
from PIL import Image

DIR = r"D:\Windows\TaiwanElection\LegislationYuan\1948"
SRC = os.path.join(DIR, "1948-7.png")
FILLS = os.path.join(DIR, "1948-6.png")
OUT = os.path.join(DIR, "1948-8.png")

WATER = [(0x3F, 0x48, 0xCC),       # 陆地蓝紫
         (0x55, 0xCC, 0xFF),       # 海面
         (0x99, 0xCC, 0xFF),       # 浅海
         (0x00, 0x00, 0xFF)]       # 湖泊
LINE_GRAY = (0xA1, 0xA1, 0xA1)     # 立法委员界线
BLACK = (0x00, 0x00, 0x00)
WHITE = (0xFF, 0xFF, 0xFF)
FILL_COLORS = [(0xEF, 0xE4, 0xB0), (0xC3, 0xC3, 0xC3), (0x7F, 0x7F, 0x7F), (0xD4, 0x19, 0x20)]

SMALL_LIMIT = 400     # 图斑面积小于这个数纳入保护
MIN_KEEP = 0.7        # 保护图斑加粗后至少要留住这个比例
THIN_WIN = 5          # 细窄区判定窗口
THIN_MIN = 10         # 窗口内非线像素少于这个数就算细窄，不再往里描线
BLUE_WIN = 5          # 判定「是否在水域内」的取样窗口边长
BLUE_RATIO = 0.5      # 窗口内水域占比达到这个值就算水域内

if len(sys.argv) > 1:
    OUT = os.path.join(DIR, sys.argv[1])


def save(arr, path):
    tmp = path + ".tmp.png"
    Image.fromarray(arr).save(tmp)
    os.replace(tmp, path)
    print(f"  -> {os.path.basename(path)}")


def win_sum(m, k):
    """k x k 邻域求和（积分图），边缘按裁剪处理。"""
    h, w = m.shape
    ii = np.zeros((h + 1, w + 1), dtype=np.int32)
    ii[1:, 1:] = m.astype(np.int32).cumsum(0).cumsum(1)
    p = k // 2
    y0 = np.clip(np.arange(h) - p, 0, h)
    y1 = np.clip(np.arange(h) + p + 1, 0, h)
    x0 = np.clip(np.arange(w) - p, 0, w)
    x1 = np.clip(np.arange(w) + p + 1, 0, w)
    return (ii[np.ix_(y1, x1)] - ii[np.ix_(y0, x1)]
            - ii[np.ix_(y1, x0)] + ii[np.ix_(y0, x0)])


def dilate(m, size):
    """方形结构元素膨胀，size=2 得到 2px 粗，size=3 得到 3px 粗。"""
    h, w = m.shape
    out = np.zeros_like(m)
    lo = -(size // 2) if size % 2 else 0
    hi = size // 2
    p = np.pad(m, max(abs(lo), hi) + 1)
    off = max(abs(lo), hi) + 1
    for dy in range(lo, hi + 1):
        for dx in range(lo, hi + 1):
            out |= p[off + dy:off + dy + h, off + dx:off + dx + w]
    return out


def label_runs(mask):
    """按行游程 + 并查集做 4 邻域连通标记，返回 int32 id 图（0 = 背景）。"""
    h, w = mask.shape
    rows, runs = [], []
    for y in range(h):
        row = mask[y]
        if not row.any():
            rows.append([])
            continue
        d = np.diff(np.concatenate(([0], row.astype(np.int8), [0])))
        st = np.nonzero(d == 1)[0]
        en = np.nonzero(d == -1)[0]
        idx = []
        for a, b in zip(st.tolist(), en.tolist()):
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
            if pa <= cb and ca <= pb:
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

    root_to_id = {}
    ids = np.zeros((h, w), dtype=np.int32)
    for k, (y, a, b) in enumerate(runs):
        r = find(k)
        if r not in root_to_id:
            root_to_id[r] = len(root_to_id) + 1
        ids[y, a:b] = root_to_id[r]
    return ids, len(root_to_id)


def main():
    img = np.array(Image.open(SRC).convert("RGB"))
    h, w = img.shape[:2]
    orig = img.copy()

    gray = np.all(img == LINE_GRAY, axis=2)
    black = np.all(img == BLACK, axis=2)
    water = np.zeros((h, w), dtype=bool)
    for c in WATER:
        water |= np.all(img == c, axis=2)
    print(f"输入  灰线 {int(gray.sum())} px  黑线 {int(black.sum())} px  水域 {int(water.sum())} px")

    # ---- 1. 灰线分类：蓝区内 / 其余 ---------------------------------------
    nonline = ~(gray | black)
    ratio = win_sum(water, BLUE_WIN) / np.maximum(win_sum(nonline, BLUE_WIN), 1)
    in_water = gray & (ratio >= BLUE_RATIO)
    print(f"      灰线中判为水域内 {int(in_water.sum())} px，其余 {int((gray & ~in_water).sum())} px")

    # ---- 2. 加粗 ----------------------------------------------------------
    new_white = dilate(in_water, 2)                     # 水域内：白线 2px
    new_gray = dilate(gray & ~in_water, 2)              # 其余：灰线 2px
    new_black = dilate(black, 3)                       # 黑线 3px
    thick = new_white | new_gray | new_black

    # ---- 3. 小区域保护 -----------------------------------------------------
    # 3a 细窄处不描线：5x5 窗口里非线像素过少，说明这一带本来就只有几像素宽，
    #    再往里吃 1px 就会把缝堵死（小岛、窄走廊、细碎色块都在这里被保住）
    thin = nonline & (win_sum(nonline, THIN_WIN) <= THIN_MIN)
    protected_thin = int((thick & thin).sum())
    thick &= ~thin
    print(f"      细窄区让出 {protected_thin} px（{THIN_WIN}x{THIN_WIN} 窗口非线像素 <= {THIN_MIN}）")

    # 3b 小图斑整块保护：图斑边界从 1948-6 取（那里每个图斑是整块纯色，不被排线切碎）
    fills = np.array(Image.open(FILLS).convert("RGB"))
    guarded, guarded_px, dropped = 0, 0, 0
    for c in FILL_COLORS:
        m = np.all(fills == c, axis=2)
        if not m.any():
            continue
        ids, n = label_runs(m)
        sizes = np.bincount(ids.ravel())
        for i in range(1, sizes.size):
            if not 0 < sizes[i] < SMALL_LIMIT:
                continue
            sel = ids == i
            hit = int((thick & sel).sum())
            if hit == 0:
                continue
            guarded += 1
            guarded_px += int(sizes[i])
            if (sizes[i] - hit) < MIN_KEEP * sizes[i]:
                thick &= ~sel          # 整块放弃加粗
                dropped += hit
    print(f"      小图斑 {guarded} 个（{guarded_px} px），其中放弃加粗保护了 {dropped} px")

    # ---- 4. 上色（先细线、后黑线） -----------------------------------------
    img[new_gray & thick] = LINE_GRAY
    img[new_white & thick] = WHITE
    img[new_black & thick] = BLACK

    save(img, OUT)

    gray_after = int(np.all(img == LINE_GRAY, axis=2).sum())
    white_new = int((np.all(img == WHITE, axis=2) & ~np.all(orig == WHITE, axis=2)).sum())
    black_after = int(np.all(img == BLACK, axis=2).sum())
    print(f"自检  灰线 {gray_after} px（原 12768）"
          f"  新增白线 {white_new} px  黑线 {black_after} px（原 32402）")
    print(f"      线共占用 {int((thick & nonline).sum())} px 原属非线像素（其中小图斑已让出 {dropped} px）")


if __name__ == "__main__":
    main()
