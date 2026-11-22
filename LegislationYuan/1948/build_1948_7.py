"""1948 系列地图合成：一个脚本跑完前两轮手工步骤。

输入
  1948-1_clean.png                    界线源图（黑线所在）
  39_189921_e53efec3c24a4.png         底图（海岸、湖泊、省界、图廓）
  1948-6.png                          填色源图

输出
  39_189921_e53efec3c24a4_gray.png    阶段 1 结果：黑线贴过去并改成 #A1A1A1
  1948-7.png                          阶段 2 结果：排线填色叠加

阶段 1  界线搬家
   1948-1_clean 的纯黑像素 (0,0,0) 按相同坐标写到 39_189921 上，颜色改 #A1A1A1。
   这批线是立法委员界线，与深灰填色 #7F7F7F 区分开，不会被排线吃掉。
   两图同为 3600x3600、几何同源，逐像素直贴即可，无需配准。

阶段 2  排线填色
   1948-6 的 #EFE4B0 / #C3C3C3 / #7F7F7F / #D41920 以 45° 排线叠上去，
   周期沿用 平票斜線紋_通用程式碼片段.txt 的 ((x+y)//stripe_px)%2==1；
   #ED1C24 是深红区描边（7494px 里 6948px 紧贴 #D41920），按实线保留不排线。
   底图上已有的黑线 (0,0,0) 与线色（#A1A1A1、#7F7F7F）一律不落笔，界线始终压在填色之上。

   两条细则：
     a) 排线区的底色一律当白处理——线缝里若露出底图的陆地底色（BACKGROUNDS），
        直接改白，避免排线区看起来带底色、与白纸区域不一致；
        海面、湖泊、线色等要素不在替换表里，保持原样。
     b) 连通块面积不超过 MIN_HATCH_PX 的图斑不排线，整块实心填色。
        阈值是「上限」语义：MIN_HATCH_PX = 16 表示 4x4 及以下的小块实心，
        再大就正常排线。连通性按 8 邻域逐色统计。
"""

import os
import sys

import numpy as np
from PIL import Image

DIR = r"D:\Windows\TaiwanElection\LegislationYuan\1948"
CLEAN = os.path.join(DIR, "1948-1_clean.png")
BASE = os.path.join(DIR, "39_189921_e53efec3c24a4.png")
FILLS = os.path.join(DIR, "1948-6.png")
GRAY_BASE = os.path.join(DIR, "39_189921_e53efec3c24a4_gray.png")
OUT = os.path.join(DIR, "1948-7.png")

GRAY_LINE = (0xA1, 0xA1, 0xA1)      # 立法委员界线（来自 1948-1_clean）的颜色
WHITE = (0xFF, 0xFF, 0xFF)
HATCH = [(0xEF, 0xE4, 0xB0), (0xC3, 0xC3, 0xC3), (0x7F, 0x7F, 0x7F), (0xD4, 0x19, 0x20)]
SOLID = [(0xED, 0x1C, 0x24)]
PROTECT = [(0x00, 0x00, 0x00), (0x7F, 0x7F, 0x7F), GRAY_LINE]   # 阶段 2 不许覆盖的线色
# 底图的陆地底色，排线区里遇到就当白处理（不动海面、湖泊、线色）
BACKGROUNDS = [(0x3F, 0x48, 0xCC), (0xEF, 0xE4, 0xB0), (0xFF, 0xFF, 0xFF)]
# 面积不超过这个像素数的图斑不排线，直接实心（16 = 4x4）；0 表示全部排线
MIN_HATCH_PX = 16

STRIPE_PX = int(sys.argv[1]) if len(sys.argv) > 1 else 8
if len(sys.argv) > 2:
    OUT = os.path.join(DIR, sys.argv[2])


def save(arr, path):
    tmp = path + ".tmp.png"
    Image.fromarray(arr).save(tmp)      # 直接覆盖会被预览面板锁住
    os.replace(tmp, path)
    print(f"  -> {os.path.basename(path)}")


def runs_of_row(row):
    """返回该行前景游程的 [start, end) 列表。"""
    if not row.any():
        return []
    d = np.diff(np.concatenate(([0], row.astype(np.int8), [0])))
    st = np.nonzero(d == 1)[0]
    en = np.nonzero(d == -1)[0]
    return list(zip(st.tolist(), en.tolist()))


def small_components(mask, min_px):
    """8 邻域连通标记，返回「属于小图斑」的布尔掩膜（图斑面积不超过 min_px 像素）。"""
    if min_px <= 0:
        return np.zeros_like(mask)
    h = mask.shape[0]
    rows, runs = [], []
    for y in range(h):
        idx = []
        for a, b in runs_of_row(mask[y]):
            idx.append(len(runs))
            runs.append((y, a, b))
        rows.append(idx)
    n = len(runs)
    if n == 0:
        return np.zeros_like(mask)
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
            if pa <= cb and ca <= pb:          # 相邻两行游程有交叠或相接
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

    size = {}
    for k in range(n):
        r = find(k)
        size[r] = size.get(r, 0) + runs[k][2] - runs[k][1]

    out = np.zeros_like(mask)
    for k, (y, a, b) in enumerate(runs):
        if size[find(k)] <= min_px:
            out[y, a:b] = True
    return out


def main():
    clean = np.array(Image.open(CLEAN).convert("RGB"))
    out = np.array(Image.open(BASE).convert("RGBA"))
    fills = np.array(Image.open(FILLS).convert("RGB"))
    assert clean.shape[:2] == out.shape[:2] == fills.shape[:2], "三张图尺寸不一致"
    h, w = clean.shape[:2]

    # ---- 阶段 1 ----------------------------------------------------------
    base_black = np.all(out[:, :, :3] == 0, axis=2)
    # 与底图黑线重合的位置保持黑，避免在黑线上啃出灰点
    line_mask = np.all(clean == 0, axis=2) & ~base_black
    overlap = int((np.all(clean == 0, axis=2) & base_black).sum())
    gray_hex = "#%02X%02X%02X" % GRAY_LINE
    print(f"阶段 1  界线 {int(line_mask.sum())} px -> {gray_hex}"
          f"（另有 {overlap} px 与底图黑线重合，保留黑）")
    out[line_mask, :3] = GRAY_LINE
    out[line_mask, 3] = 255
    save(out, GRAY_BASE)

    # ---- 阶段 2 ----------------------------------------------------------
    keep = np.zeros((h, w), dtype=bool)
    for c in PROTECT:
        keep |= np.all(out[:, :, :3] == c, axis=2)
    bg = np.zeros((h, w), dtype=bool)
    for c in BACKGROUNDS:
        bg |= np.all(out[:, :, :3] == c, axis=2)
    print(f"阶段 2  受保护界线 {int(keep.sum())} px  可归白的底色 {int(bg.sum())} px")

    yy, xx = np.indices((h, w))
    stripe = ((xx + yy) // STRIPE_PX) % 2 == 1

    for c in HATCH:
        rgb = "#%02X%02X%02X" % c
        m = np.all(fills == c, axis=2) & ~keep
        small = small_components(m, MIN_HATCH_PX) & m
        painted = m & ~small & stripe            # 正常排线
        solid = m & small                        # 小图斑整块实心
        gap = m & ~small & ~stripe & bg          # 线缝里的陆地底色归白

        out[painted, :3] = c
        out[solid, :3] = c
        out[gap, :3] = WHITE
        for sel in (painted, solid, gap):
            out[sel, 3] = 255
        print(f"        {rgb}  排线 {int(painted.sum()):>7}  实心 {int(solid.sum()):>5}"
              f"  归白 {int(gap.sum()):>7}")

    for c in SOLID:
        m = np.all(fills == c, axis=2) & ~keep
        out[m, :3] = c
        out[m, 3] = 255
        print(f"        #{c[0]:02X}{c[1]:02X}{c[2]:02X}  实线 {int(m.sum()):>7}")

    save(out, OUT)

    # ---- 自检 ------------------------------------------------------------
    src_base = np.array(Image.open(BASE).convert("RGB"))
    black_base = int(np.all(src_base == 0, axis=2).sum())
    black_left = int(np.all(out[:, :, :3] == 0, axis=2).sum())
    gray_kept = int(np.all(out[line_mask, :3] == GRAY_LINE, axis=1).sum())
    print(f"自检    黑线 {black_left} px（底图 {black_base}，应相等）"
          f"  贴入界灰线 {gray_kept}/{int(line_mask.sum())} px 未被排线覆盖")
    print(f"        条宽 {STRIPE_PX}px  小图斑阈值 <= {MIN_HATCH_PX}px")


if __name__ == "__main__":
    main()
