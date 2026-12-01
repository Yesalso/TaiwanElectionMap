# -*- coding: utf-8 -*-
"""map_packer.py —— 按 22 县市的**真实版图轮廓**给两张地图找落位。

为什么换成这一版
----------------
旧版把主图 / 附图当成两个外接矩形去拼，搜索是「枚举主图尺寸 × 枚举附图尺寸 ×
枚举落点」的三重循环 —— 慢（单县 70+ 秒），而且目标函数被「铺展 / 居中」系数
拉偏，常常停在「小主图 + 小附图」上。这就是「还是空的太多」的根因。

现在改成一次**形状感知**的最大化搜索：

  可用区 = 左右主卡之间（x 560–2004）、页眉之下（y ≥ 240）、画布底边之上
           （y ≤ 1436），再扣掉第 3 名高卡 / 第 4 名起小卡占的矩形。
  形状   = 主图用「逐行墨迹跨度」（profile，洞里也算占用）；
           附图用「墨迹外接框」（content box）。
           这两条与 verify_layout.py 的 L9 / L10 是同一口径，
           所以排出来的结果**天生**能过验证。
  搜索   = 主图宽度由大到小试 26 档 → 每个可行落点上，把「主图墨迹（膨胀
           8px）」从空白里挖掉，再在剩下的空白里**二分**出能放下的最大附图
           （定宽高比矩形的最大内接，积分图判定）。
           目标 = 两图实际墨迹面积之和 × 轻微「紧凑 / 居中」系数。

  为什么目标就是墨迹面积：两张图同源同轮廓（map.png / map2.png 是同一个县市
  外形，一张画村里、一张画乡镇），alpha 覆盖率相同，于是
  「图框面积 × 覆盖率」= 真实墨迹面积。

  紧凑 / 居中系数只有 5% 量级，用来在「面积几乎相同」的若干排法里挑一个
  两图靠拢、整体居中的（连江、澎湖这类岛群县市：两张狭长地图铺满高度后面积
  已到顶，差别只在「贴着两边散开」还是「并排居中」）。

★ 尺寸一律用「墨迹内容框」的格子数当变量（不是图框），图框再由内容框反算：
  素材四周有 1% 透明边，用图框当变量会在栅格取整时多算 1–2 格，
  长条县市（花莲 0.57、连江 0.34）会因此整档落空、白白少 15% 高度。
"""
from __future__ import annotations

import math
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import county_map as CM

# ---- 画布 / 栅格 ----
CELL = 8
CW, CH = 2560, 1440
GW, GH = CW // CELL, CH // CELL                  # 320 × 180
# 可用区（左右主卡之间、页眉之下、底边之上）
X0, Y0, X1, Y1 = 560, 240, 2004, 1436
GX0, GY0 = X0 // CELL, Y0 // CELL                # 70, 30
GX1, GY1 = X1 // CELL, Y1 // CELL                # 250, 179
RW, RH = GX1 - GX0, GY1 - GY0                    # 180 × 149

GAP = 2                 # 主图墨迹向外膨胀 2 格（16px），附图不得进入
AUX_PAD = 2             # 附图落位再留 2 格（16px）：两图净空 ≥32px，且抵消栅格取整
MARGIN = 3              # 可用区四周的留白（3 格 = 24px）：地图不贴着主卡 / 画布边


MIN_AUX_SHORT = 300.0   # 附图内容框短边下限（px）——再小就看不清楚
AUX_MIN_REL = 0.62      # 附图内容宽 ≥ 主图内容宽的这个比例（不许缩成「印章」）
MAIN_STEPS = 34         # 主图内容宽档数
MAIN_FLOOR = 0.55       # 最小试到「上限的 55%」
POS_LIMIT = 240         # 每个尺寸最多试多少主图落点（8px 级，够细）
COMPACT_W = 0.22        # 「紧凑 / 居中 / 对齐」在目标函数里的权重

# 逐县市把「两图之间的净空」再加大（格子）。连江两图都是散落的岛群、
# 而且辅助图要加白虚线框，两图贴太近时虚框会切在另一张图的岛之间。
GAP_EXTRA_BY_COUNTY = {"連江縣": 10}   # 两图净空再放大 80px：虚线框要画在框外
# 这几场要求两图「外框」彻底分开（不许互相嵌进对方的凹口）——岛群县市尤其
# 需要：辅助图要加白虚线框，虚框压到另一张图的岛之间会看不出边界。
HARD_SEPARATION = {"連江縣"}

# 逐县市指定「附图相对主图」的方位（dx, dy）：-1 = 左／上，+1 = 右／下。
# 不写 = 交给搜索按面积选；写了就只在那个象限里找（用户指名的场次）。
QUADRANT = {
    "新北市": (-1, +1),      # 主图右上、辅图左下
    "臺南市": (-1, +1),
}

_SRC_CACHE = {}
_FREE_CACHE = {}


# ---------------------------------------------------------------- 素材
def _ink_path(county, level):
    name = "map.png" if level == "village" else "map2.png"
    return os.path.join(CM.ROOT, "dist", "assets", "map", county, name)


def _source(county, level):
    """回传 (几何, 墨迹内容框的降采样) 并缓存。

    几何：原图尺寸 / 墨迹外接框占原图的比例 / alpha 覆盖率 / 内容框宽高比；
    降采样：把墨迹**裁到外接框**再缩到 ≤ 640 宽，之后缩成任意格子数都很便宜。
    """
    key = (county, level)
    if key in _SRC_CACHE:
        return _SRC_CACHE[key]

    im = Image.open(_ink_path(county, level)).convert("RGBA")
    a = np.asarray(im.getchannel("A"))
    h, w = a.shape
    ys, xs = np.where(a > 16)
    if xs.size:
        bx0, by0 = int(xs.min()), int(ys.min())
        bx1, by1 = int(xs.max()) + 1, int(ys.max()) + 1
    else:                                        # 没有墨迹（理论上不会发生）
        bx0, by0, bx1, by1 = 0, 0, w, h

    # ★ 墨迹分段表：与 headless.js 的 alphaScan 完全同一套 ——
    #   把**原图高度分成 INK_BANDS=48 段**，每段取「段内所有墨迹像素」的
    #   外接框。verify_layout 的 L9 / L10 就是拿这些框跟小卡、附图比对的，
    #   所以排布时必须用同一套框，而不是逐行跨度（逐行会把「只在一段里
    #   露头的细小凸起」漏掉，附图就压上去了）。
    bands = []
    INK_BANDS = 48
    ink = (a > 16)
    cw0, ch0 = bx1 - bx0, by1 - by0
    for kk in range(INK_BANDS):
        r0 = int(math.floor(kk * h / float(INK_BANDS)))
        r1 = int(math.ceil((kk + 1) * h / float(INK_BANDS)))
        sub = ink[r0:max(r0 + 1, min(h, r1))]
        cols = np.flatnonzero(sub.any(axis=0))
        if cols.size == 0:
            continue
        bands.append((
            (kk / float(INK_BANDS) - by0 / float(h)) * h / ch0,
            ((kk + 1) / float(INK_BANDS) - by0 / float(h)) * h / ch0,
            (int(cols[0]) - bx0) / float(cw0),
            (int(cols[-1]) + 1 - bx0) / float(cw0),
        ))

    crop = (a[by0:by1, bx0:bx1] > 16).astype(np.float32)
    cw, chh = bx1 - bx0, by1 - by0
    geo = {
        "w": w, "h": h,
        "ar": w / float(h),                      # 图框宽高比
        "mx0": bx0 / float(w), "my0": by0 / float(h),
        "mcw": cw / float(w), "mch": chh / float(h),
        "car": chh / float(cw),                  # 内容框「高 / 宽」
        "fill": float((a > 16).mean()),
        "bands": bands,
    }
    sw = min(640, cw)
    sh = max(1, int(round(sw * chh / float(cw))))
    small = cv2.resize(crop, (sw, sh), interpolation=cv2.INTER_AREA)
    _SRC_CACHE[key] = (geo, small)
    return _SRC_CACHE[key]


def _mask(small, tw, th):
    """内容框墨迹缩放到 (tw, th) 个格子，回传 0/1 uint8。"""
    m = cv2.resize(small, (max(1, int(tw)), max(1, int(th))),
                   interpolation=cv2.INTER_AREA)
    return (m > 0.04).astype(np.uint8)


def _band_profile(bands, tcw, tch):
    """按 alphaScan 的分段表画出轮廓（每段一个实心矩形）。"""
    p = np.zeros((tch, tcw), np.uint8)
    for fy0, fy1, fx0, fx1 in bands:
        r0 = max(0, int(math.floor(fy0 * tch)))
        r1 = min(tch, int(math.ceil(fy1 * tch)))
        c0 = max(0, int(math.floor(fx0 * tcw)))
        c1 = min(tcw, int(math.ceil(fx1 * tcw)))
        if r1 > r0 and c1 > c0:
            p[r0:r1, c0:c1] = 1
    return p


def _profile(mask):
    """逐行 min..max 的墨迹跨度（verify L9 的口径：洞也算占用）。

    ★ 再往上并一档（把相邻一行的跨度也算进来）。verify_layout 的墨迹分段
      来自 headless.js 的 alphaScan：它把原图**高度 1/48 一段**当成一条带，
      带内取「所有行的并集跨度」。一条带约等于 2~3 个 8px 格子，比逐行跨度
      粗 —— 只按逐行算，会把「只在一个带里露头的细小凸起」漏掉，
      附图就压上去了（L10 报 -384px 的那次就是这样）。这里跟着粗一档。
    """
    out = np.zeros_like(mask)
    for r in range(mask.shape[0]):
        cols = np.flatnonzero(mask[r])
        if cols.size:
            out[r, int(cols[0]):int(cols[-1]) + 1] = 1
    return cv2.dilate(out, np.ones((3, 1), np.uint8))


def _dilate(mask, cells=GAP):
    if cells <= 0:
        return mask
    return cv2.dilate(mask, np.ones((2 * cells + 1, 2 * cells + 1), np.uint8))


# ---------------------------------------------------------------- 可用区
def _free_mask(minor_count):
    """可用区扣掉「第 3 名高卡 / 第 4 名起小卡」。"""
    if minor_count in _FREE_CACHE:
        return _FREE_CACHE[minor_count]

    g = np.zeros((GH, GW), np.uint8)
    g[GY0 + MARGIN:GY1 - MARGIN, GX0 + MARGIN:GX1 - MARGIN] = 1
    rects = []
    if minor_count >= 1:
        rects.append((1480, 1140, 2010, 1432))    # 第 3 名高卡
    if minor_count >= 2:
        rects.append((560, 1272, 1480, 1432))     # 第 4 名起小卡带
    for x0, y0, x1, y1 in rects:
        # 各边再外扩 1 格（8px）：让墨迹离卡片至少留出一点净空，
        # 避免「栅格 8px 取整 + 渲染时 1px 差异」把卡边压到地图上。
        a = max(0, int(math.floor((x0 - 8) / CELL)))
        b = max(0, int(math.floor((y0 - 8) / CELL)))
        c = min(GW, int(math.ceil((x1 + 8) / CELL)))
        d = min(GH, int(math.ceil((y1 + 8) / CELL)))
        g[b:d, a:c] = 0
    _FREE_CACHE[minor_count] = g
    return g


# ---------------------------------------------------------------- 位置搜索
def _fit_positions(free, tmpl):
    """模板（1 = 必须落在空白）所有可行左上角。"""
    res = cv2.matchTemplate(free.astype(np.float32), tmpl.astype(np.float32),
                            cv2.TM_CCORR)
    ys, xs = np.where(np.abs(res - float(tmpl.sum())) < 0.5)
    return xs, ys


def _pick_positions(xs, ys, limit=POS_LIMIT):
    """可行落点抽稀。

    ★ 早先用「4×4 分桶取桶心」，在连江这种「狭长地图铺满高度、只剩横向可调」
      的县市上会把落点钉死在两三个固定 x 上，两图因此总是偏左或偏右，
      永远落不到「并排居中」。现在改成按行序均匀抽样（间隔 ≤ 8px 级），
      再把四个角上最极端的点补上。
    """
    n = xs.size
    if n == 0:
        return []
    if n <= limit:
        idx = np.arange(n)
    else:
        idx = np.unique(np.linspace(0, n - 1, limit).astype(int))
        extra = [int(np.argmin(xs * 512 + ys)), int(np.argmax(xs * 512 - ys)),
                 int(np.argmin(-xs * 512 + ys)), int(np.argmax(xs * 512 + ys))]
        idx = np.unique(np.concatenate([idx, np.array(extra)]))
    return [(int(xs[i]), int(ys[i])) for i in idx]


def _integral(mask):
    return cv2.integral(mask.astype(np.uint8))       # (GH+1, GW+1)


def _fit_any(I, th, tw):
    """(th, tw) 的窗口能否完整落在空白里；能就回传 (窗口和, 可行遮罩)。"""
    if th > GH or tw > GW or th < 1 or tw < 1:
        return None
    s = I[th:, tw:] - I[:-th, tw:] - I[th:, :-tw] + I[:-th, :-tw]
    ok = s >= th * tw
    if not ok.any():
        return None
    return s, ok


# ---------------------------------------------------------------- 打分
def _spread_of(main_box, ax0, ay0, ax1, ay1, a1=1.0, a2=1.0):
    """排布「丑不丑」的代价，0 = 紧凑 / 居中 / 对齐，1 = 贴角散开。

    三项（都可广播）：
      ce   合并外接框的偏心（两图作为一个整体要落在可用区中央）
      gap  两图之间的空隙（并排时贴紧）
      mis  并排时上下不齐 / 叠放时左右不齐（同尺寸的两张图要「对齐」）
            只对「一个方向完全分开」的排法计入；像苗栗那种大图+小图嵌在
            凹口里的排法不受影响。
    """
    mx0, my0, mx1, my1 = main_box
    ux0 = np.minimum(ax0, mx0)
    uy0 = np.minimum(ay0, my0)
    ux1 = np.maximum(ax1, mx1)
    uy1 = np.maximum(ay1, my1)
    cex = ((ux0 + ux1) / 2.0 - (GX0 + GX1) / 2.0) / RW
    cey = ((uy0 + uy1) / 2.0 - (GY0 + GY1) / 2.0) / RH
    ce = np.sqrt(cex ** 2 + cey ** 2) / 1.5
    gpx = np.maximum(0, np.maximum(ax0, mx0) - np.minimum(ax1, mx1)) / float(RW)
    gpy = np.maximum(0, np.maximum(ay0, my0) - np.minimum(ay1, my1)) / float(RH)
    xsplit = (ax0 >= mx1) | (ax1 <= mx0)      # 左右完全分开
    ysplit = (ay0 >= my1) | (ay1 <= my0)      # 上下完全分开
    # ★ 对齐：两图必须「共边 / 共中线」之一 —— 上缘、下缘、水平中线、左缘、
    #   右缘、垂直中线，取最接近的那一项。两张图错开半个身位（斜着摆）是
    #   最容易显得「随手放的」，对齐之后同样的面积看起来就是有意排的。
    # 中线对齐比贴边对齐更好看（叠放时辅图居中于主图，而不是贴左/贴右），
    # 所以贴边那两项乘 1.15：同样差 8px 时，中线的分更低（更优）。
    al_y = np.minimum(np.minimum(np.abs(ay0 - my0), np.abs(ay1 - my1)) * 1.15,
                      np.abs((ay0 + ay1) - (my0 + my1)) / 2.0) / float(RH)
    al_x = np.minimum(np.minimum(np.abs(ax0 - mx0), np.abs(ax1 - mx1)) * 1.15,
                      np.abs((ax0 + ax1) - (mx0 + mx1)) / 2.0) / float(RW)
    al_all = np.minimum(al_y, al_x)
    # 已经「上下分开」的两图 → 只看水平中线是否对齐（叠放要居中于主图）；
    # 「左右分开」→ 只看垂直中线；嵌在凹口里的（两个方向都相交）→ 任一共边即可。
    al = np.where(ysplit & ~xsplit, al_x,
                  np.where(xsplit & ~ysplit, al_y, al_all))
    align_pen = np.clip(al / 0.05, 0, 1)          # 72px 以内算「对齐」
    # 紧凑度：两图合并外接框被自己占满的比例（斜摆 ≈ 0.85，并排 / 叠放 ≈ 1）
    uarea = (ux1 - ux0) * (uy1 - uy0)
    compact = np.clip((a1 + a2) / np.maximum(uarea, 1.0), 0, 1)
    return (0.25 * (1.0 - compact)
            + 0.35 * align_pen
            + 0.20 * np.clip(ce, 0, 1)
            + 0.20 * np.clip(gpx + gpy, 0, 1))


# ---------------------------------------------------------------- 主流程
def _pack_impl(county, minor_count, strict=True):
    """回传 (map_box, map2_box)：两张地图的**图框**（框=图，不留白边）。

    引擎把图 contain 进框，框的宽高比与素材一致 → 实际落点就是框。
    """
    free = _free_mask(minor_count)
    geo1, sm1 = _source(county, "village")
    geo2, sm2 = _source(county, "town")

    # 主图内容宽的格子上限：宽、高都不能超出可用区
    tcw_max = min(RW, int(math.floor(RH / max(geo1["car"], 1e-6))))
    if tcw_max < 8:
        return None

    best = None
    for i in range(MAIN_STEPS):
        k = 1.0 - (1.0 - MAIN_FLOOR) * i / (MAIN_STEPS - 1.0)
        tcw1 = max(8, int(round(tcw_max * k)))
        tch1 = max(1, int(round(tcw1 * geo1["car"])))
        if tch1 > RH:
            continue

        p1 = _band_profile(geo1["bands"], tcw1, tch1)
        if p1.sum() == 0:
            continue
        xs, ys = _fit_positions(free, p1)
        if xs.size == 0:
            continue

        # 图框 & 墨迹面积（图框 = 内容框 / 内容占比）
        fw1 = tcw1 * CELL / geo1["mcw"]
        fh1 = fw1 / geo1["ar"]
        ink1 = geo1["fill"] * fw1 * fh1

        # 附图理论上限（剪枝：连吃满可用区都追不上就整档跳过）
        fw2_cap = min(RW * CELL / geo2["mcw"], RH * CELL / geo2["mch"])
        ink2_max = geo2["fill"] * fw2_cap * fw2_cap / geo2["ar"]
        if best is not None and ink1 + ink2_max <= best[0] * 0.98:
            break

        # 附图内容宽的下限 / 上限
        if geo2["car"] >= 1.0:
            lo2 = int(math.ceil(MIN_AUX_SHORT / CELL))
        else:
            lo2 = int(math.ceil(MIN_AUX_SHORT / CELL / geo2["car"]))
        lo2 = max(2, lo2, int(math.ceil(AUX_MIN_REL * tcw1)))
        hi2 = min(tcw1, RW, int(math.floor(RH / max(geo2["car"], 1e-6))))
        if hi2 <= lo2:
            continue

        gpad = GAP + GAP_EXTRA_BY_COUNTY.get(county, 0)
        p1d = _dilate(p1, gpad)
        bh, bw = p1d.shape
        for gx, gy in _pick_positions(xs, ys):
            # 主图落点 → 挖掉主图墨迹后的剩余空白
            free2 = free.copy()
            x0, y0 = gx - gpad, gy - gpad
            sx0, sy0 = max(0, x0), max(0, y0)
            sx1, sy1 = min(GW, x0 + bw), min(GH, y0 + bh)
            if sx1 > sx0 and sy1 > sy0:
                free2[sy0:sy1, sx0:sx1] &= ~p1d[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0]
            I2 = _integral(free2)

            # 二分：能放下的最大附图内容宽（格子数；可行性对尺寸单调）
            # ★ 判定用的是「附图外框 + AUX_PAD」的尺寸，附图本身落在里面居中 ——
            #   这样图与图、图与卡片之间一定留出 8px，不会因为 8px 栅格取整
            #   或渲染时的 1px 差异被 verify 判成「压到」。
            pad2 = 2 * AUX_PAD
            lo, hi, fit = lo2, hi2, None
            while hi - lo > 1:
                mid = (lo + hi) // 2
                th2 = max(1, int(round(mid * geo2["car"])))
                if _fit_any(I2, th2 + pad2, mid + pad2) is None:
                    hi = mid
                else:
                    lo, fit = mid, mid
            t2 = fit if fit is not None else lo
            u2 = max(1, int(round(t2 * geo2["car"])))
            got = _fit_any(I2, u2 + pad2, t2 + pad2)
            if got is None:                     # 连下限都放不下 → 换下一个落点
                continue
            _s, ok2 = got

            main_box = (gx, gy, gx + tcw1, gy + tch1)
            cy, cx = np.nonzero(ok2)
            if cy.size > 4000:
                sel = np.linspace(0, cy.size - 1, 4000).astype(int)
                cy, cx = cy[sel], cx[sel]
            ox, oy = cx + AUX_PAD, cy + AUX_PAD      # 附图真实左上角
            spread = _spread_of(main_box, ox, oy, ox + t2, oy + u2,
                                tcw1 * tch1, t2 * u2)
            # 偏心太多 / 上下不齐太多的落点直接淘汰（除非全都超）
            keep = spread <= 0.55
            if strict and county in HARD_SEPARATION:
                # 两块内容框必须在一个方向上整段分开（且留出净空）
                sep = GAP + AUX_PAD + GAP_EXTRA_BY_COUNTY.get(county, 0)
                keep &= ((ox >= gx + tcw1 + sep) | (ox + t2 <= gx - sep)
                         | (oy >= gy + tch1 + sep) | (oy + u2 <= gy - sep))
            qua = QUADRANT.get(county) if strict else None
            if qua:
                qx = (ox + t2 / 2.0) - (gx + tcw1 / 2.0)
                qy = (oy + u2 / 2.0) - (gy + tch1 / 2.0)
                if qua[0] > 0:
                    keep &= qx > 0
                elif qua[0] < 0:
                    keep &= qx < 0
                if qua[1] > 0:
                    keep &= qy > 0
                elif qua[1] < 0:
                    keep &= qy < 0
            if not keep.any():
                if qua or (strict and county in HARD_SEPARATION):
                    continue            # 指名的方位 / 强制分开摆不下 → 落点作废
            else:
                spread = np.where(keep, spread, 2.0)
            j = int(np.argmin(spread))

            fw2 = t2 * CELL / geo2["mcw"]
            fh2 = fw2 / geo2["ar"]
            ink2 = geo2["fill"] * fw2 * fh2
            score = (ink1 + ink2) * (1.0 - COMPACT_W * float(spread[j]))
            if best is None or score > best[0]:
                best = (score, {"tcw1": tcw1, "tch1": tch1, "gx1": gx, "gy1": gy,
                                "t2": t2, "u2": u2,
                                "gx2": int(ox[j]), "gy2": int(oy[j])})

    if best is None:
        return None

    # ---- 收尾对齐：把附图往「与主图共边 / 共中线」的方向挪（尺寸不变）
    best = _snap_align(best, free, geo1, geo2, county)
    b = best[1]
    fw1 = b["tcw1"] * CELL / geo1["mcw"]
    fh1 = fw1 / geo1["ar"]
    map_box = {"x": b["gx1"] * CELL - fw1 * geo1["mx0"],
               "y": b["gy1"] * CELL - fh1 * geo1["my0"],
               "w": fw1, "h": fh1}

    fw2 = b["t2"] * CELL / geo2["mcw"]
    fh2 = fw2 / geo2["ar"]
    map2_box = {"x": b["gx2"] * CELL - fw2 * geo2["mx0"],
                "y": b["gy2"] * CELL - fh2 * geo2["my0"],
                "w": fw2, "h": fh2}

    for box in (map_box, map2_box):
        for kk in ("x", "y", "w", "h"):
            box[kk] = round(float(box[kk]), 1)
    return map_box, map2_box


def _aux_ok(free, p1, p1pos, t2, u2, px, py):
    """附图放在 (px, py)（内容框左上角，格子）是否合法。"""
    gw, gh = free.shape[1], free.shape[0]
    if px < 0 or py < 0 or px + t2 > gw or py + u2 > gh:
        return False
    # 1) 附图外框（含 AUX_PAD）必须全在空白里
    x0, y0 = px - AUX_PAD, py - AUX_PAD
    x1, y1 = px + t2 + AUX_PAD, py + u2 + AUX_PAD
    if x0 < 0 or y0 < 0 or x1 > gw or y1 > gh:
        return False
    ys, xs = np.mgrid[y0:y1, x0:x1]
    if (free[y0:y1, x0:x1] == 0).any():
        return False
    # 2) 不得进入主图墨迹（含 GAP 膨胀）
    gx, gy = p1pos
    d = _dilate(p1, GAP)
    dx0, dy0 = gx - GAP, gy - GAP
    ox0, oy0 = max(dx0, x0), max(dy0, y0)
    ox1, oy1 = min(dx0 + d.shape[1], x1), min(dy0 + d.shape[0], y1)
    if ox1 > ox0 and oy1 > oy0:
        sub = d[oy0 - dy0:oy1 - dy0, ox0 - dx0:ox1 - dx0]
        if sub.any():
            return False
    return True


def _snap_align(best, free, geo1, geo2, county=""):
    """把附图挪到「与主图共边 / 共中线」的位置（尺寸不变，只改坐标）。

    搜索阶段面积优先，落点常常停在「错开半个身位」的地方 —— 面积一样，
    但看起来是随手放的。这里在**不改尺寸**的前提下，把附图的 x 对齐到
    主图的左缘 / 右缘 / 水平中线、y 对齐到上缘 / 下缘 / 垂直中线，
    逐组试一遍，取最「正」的那个合法落点。
    """
    b = dict(best[1])
    score0 = best[0]
    p1 = _band_profile(geo1["bands"], b["tcw1"], b["tch1"])
    t2, u2 = b["t2"], b["u2"]

    mx0, my0 = b["gx1"], b["gy1"]
    mx1, my1 = mx0 + b["tcw1"], my0 + b["tch1"]
    gapc = GAP + AUX_PAD + GAP_EXTRA_BY_COUNTY.get(county, 0)

    xs = [b["gx2"], mx1 + gapc, mx0 - gapc - t2,
          (mx0 + mx1) // 2 - t2 // 2, mx1 - t2, mx0]
    ys = [b["gy2"], my0, my1 - u2, (my0 + my1) // 2 - u2 // 2, my1 + gapc,
          my0 - gapc - u2]

    a1 = b["tcw1"] * b["tch1"]
    a2 = t2 * u2
    bestpos = (b["gx2"], b["gy2"])
    bestspread = float(_spread_of((mx0, my0, mx1, my1), np.array([b["gx2"]]),
                                 np.array([b["gy2"]]),
                                 np.array([b["gx2"] + t2]),
                                 np.array([b["gy2"] + u2]), a1, a2)[0])
    for px in xs:
        for py in ys:
            if not _aux_ok(free, p1, (mx0, my0), t2, u2, int(px), int(py)):
                continue
            sp = float(_spread_of((mx0, my0, mx1, my1), np.array([px]),
                                  np.array([py]), np.array([px + t2]),
                                  np.array([py + u2]), a1, a2)[0])
            if sp < bestspread - 1e-9:
                bestspread, bestpos = sp, (int(px), int(py))
    b["gx2"], b["gy2"] = bestpos
    return (max(score0, 0.0), b)


def pack(county, minor_count, seed=None, time_limit=None):
    """对外入口：先按「指名方位 / 强制分开」找；找不到就退回无约束搜索。"""
    got = _pack_impl(county, minor_count, strict=True)
    if got is None:
        got = _pack_impl(county, minor_count, strict=False)
    return got


if __name__ == "__main__":
    import glob
    import json
    import time

    paths = sorted(glob.glob(os.path.join(CM.ROOT, "src", "boards", "*", "meta.json")))
    region = (X1 - X0) * (Y1 - Y0)
    print("%-8s %2s %-28s %-28s %9s %7s %6s"
          % ("縣市", "人", "主圖", "附圖", "墨跡合計", "占可用區", "耗時"))
    for p in paths:
        d = json.load(open(p, encoding="utf-8"))
        county = d["meta"]["county"]
        n = max(0, len(d["candidates"]) - 2)
        t0 = time.time()
        got = pack(county, n)
        dt = time.time() - t0
        if got is None:
            print(county, "无解")
            continue
        b1, b2 = got
        g1, _ = _source(county, "village")
        g2, _ = _source(county, "town")
        ink = g1["fill"] * b1["w"] * b1["h"] + g2["fill"] * b2["w"] * b2["h"]
        print("%-8s %2d %6.0fx%-5.0f@%4.0f,%4.0f  %6.0fx%-5.0f@%4.0f,%4.0f %9.0f %6.1f%% %5.1fs"
              % (county, n, b1["w"], b1["h"], b1["x"], b1["y"],
                 b2["w"], b2["h"], b2["x"], b2["y"], ink, ink / region * 100, dt))
