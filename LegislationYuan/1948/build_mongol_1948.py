# -*- coding: utf-8 -*-
"""1948 蒙古地方立法委員選舉：把「當選名額」写回空白行政区图。

输入
  蒙古2.png       空白行政区（纯黑白线稿，任意分辨率）
  蒙古_地名.png    地名稿（地名文字为纯黑，界线为藏青/洋红/朱红）

输出
  蒙古_當選.png    标注图

流程
  1 配准  两图同源，只是比例与画布高度不同。宽比 k = 空白图宽 / 地名图宽；把空白图
          墨线按 k 缩到地名图宽度（只按宽度等比缩，不能硬缩到地名图尺寸，那是纵向
          拉长 4%），拿地名图的线色（藏青/洋红/朱红）当靶子做平移搜索，求 (dx, dy)。
  2 区域  空白图墨线膨胀 1 px 后按 4 邻域连通标记白面。贴着画布外沿、面积最大
          的那块是图外，其余为行政区。1 px 的阶梯界线在 8 邻域下会被斜穿，必须 4 邻域。
  3 地名  地名图里「三通道都不亮、且三通道接近」的像素即文字（界线是藏青，蓝通道
          比红通道高 80 级，光靠亮度阈值会混进来）。连通标记出字形。
  4 对应  不做 OCR。AREAS 表里每行给一个锚点（地名图坐标），锚点半径内的字形并成
          该选区的文字框；文字框再去区域图上投票，决定它落在哪个行政区。
          吸不到字形、或两个选区抢同一个字形，直接报错退出。
  5 排版  字号从大到小、先整行后两行，能整块塞进区域就塞；塞不下就挪到区域外，
          拉一条引线回来。候选位置按「离区域近 + 不压线 + 不抢邻居版面 + 不压已排字」
          打分，用积分图 O(1) 数矩形里的墨点。
  6 图外  青海五个盟旗不在图上，列进画布中部的框里。
  7 成图  出图前把底图黑线描粗一圈（排版按描粗后的墨线算，避免字压新粗线），
          「當選」标注文字用 #616161 灰，与底图黑线区分。

用法
  python build_mongol_1948.py            出正式图
  python build_mongol_1948.py debug      另出一张分区编号图，用来核对对应关系
"""

import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

DIR = r"D:\Windows\TaiwanElection\LegislationYuan\1948"
BLANK = os.path.join(DIR, "蒙古2.png")
PLACED = os.path.join(DIR, "蒙古_地名.png")
OUT = os.path.join(DIR, "蒙古_當選.png")
DEBUG = os.path.join(DIR, "蒙古_當選_分區.png")

# 源石黑體 TW Heavy（项目里标题用的那支字）。本机的 mingliub.ttc 是坏的——
# 两个 face 都只有豆腐块，所以 font 列表里不放它，另留两个保底。
FONT_CANDIDATES = [r"C:\Users\Windows\AppData\Local\Microsoft\Windows\Fonts\gensekigothictw-heavy.ttf",
                   r"C:\Users\Windows\AppData\Local\Microsoft\Windows\Fonts\gensekigothictw-bold.ttf",
                   r"C:\Windows\Fonts\STSONG.TTF"]

# 选区表：(输出名称, 图上原标注（仅备注）, 当选人数, 锚点 x, 锚点 y)
# 锚点是地名稿里那行字的中心，只用来把「名字」和「检测到的文字框」对上，不参与排版。
# 图上没有的选区把锚点写成 None，一律进画布中部图外清单。
AREAS = [
    ("呼倫貝爾部",              "呼倫貝爾盟",   2, 1241, 513),
    ("依克明安特別旗",          "伊克明安",     1, 1475, 558),
    ("哲里木盟",                "哲里木盟",     2, 1362, 713),
    ("昭烏達盟",                "昭烏達盟",     2, 1237, 848),
    ("卓索圖盟",                "卓索圖盟",     2, 1262, 957),
    ("錫林郭勒盟",              "錫林郭勒盟",   1, 1022, 839),
    ("察哈爾部",                "察哈爾盟",     1, 1061, 920),
    ("烏蘭察布盟",              "烏蘭察布盟",   1, 771, 957),
    ("伊克昭盟",                "伊克昭盟",     1, 773, 1099),
    ("土默特旗",                "歸化城土默特", 1, 893, 1047),
    ("綏東四旗",                "綏東四旗",     1, 993, 1016),
    ("阿拉善特別旗",            "阿拉善特別旗", 1, 580, 1048),
    ("額濟納旗",                "額濟納特別旗", 1, 382, 949),
    ("青海左翼盟",              None,           1, None, None),
    ("青海右翼盟",              None,           1, None, None),
    ("巴圖塞特奇勒圖中路盟",    None,           1, None, None),
    ("烏拉恩素珠克圖四路盟",    None,           1, None, None),
    ("青塞特奇勒圖盟",          None,           1, None, None),
]

# 字号、线宽都按「地名稿宽 1557 px」给，实际尺寸乘 k
BASE_W = 1557
FS = 26          # 标注字号
FS_BOX = 21      # 图外清单字号
LEADER_W = 1     # 引线宽
HALO = 2         # 文字白边（px），压到线也看得清
MIN_REGION = 300  # 小于这个像素数的白面当噪声丢掉
INK_T = 128       # 墨线判定阈值：空白图若是抗锯齿的灰线，60 会把线判断，区域就连成一片
ERODE_CAP = 40    # 向内腐蚀的最大次数，够放下两行字即可
STEP = 6          # 外部候选位置的网格步长
EXPAND = 300      # 外部候选的搜索半径（相对区域包围盒）
SNAP = 26         # 锚点吸字形的半径（地名图坐标）
INK_W = 600       # 压线的代价系数：横穿整条线约等于绕行 240 px
PEN_W = 300       # 整块文字框都落在已标注区域里的代价
PEN_LABELED = 1.0
PEN_UNLABELED = 0.2
LEADER_W_COST = 12  # 引线每穿一个墨点算多少分
EDGE_PAD = 12     # 文字离画布边缘的最小距离
TAPER = 140       # 离区域超过这么远开始额外加罚，免得引线拉到天边
TAPER_W = 2.0

INK = (0x00, 0x00, 0x00)
WHITE = (0xFF, 0xFF, 0xFF)
MARK = (0xA6, 0xA6, 0xA6)  # 「當選」标注文字用灰，跟底图黑线区分开
THICKEN = 1.5              # 黑线描粗半径（按地名稿宽 1557 px 给，实际乘 k）
# 地名稿的线色：藏青（内部界线与国界）、洋红、朱红（海岸与省界）
LINE_COLORS = [(29, 35, 109), (255, 0, 255), (226, 18, 29)]


def pick_font():
    """挑第一个真能出字的字体：渲染「當」和「人」，两张位图一样就是豆腐块字体。"""
    for path in FONT_CANDIDATES:
        try:
            f = ImageFont.truetype(path, 40)
        except OSError:
            continue
        shots = []
        for ch in ("當", "人"):
            im = Image.new("L", (56, 56), 255)
            ImageDraw.Draw(im).text((4, 4), ch, font=f, fill=0)
            a = np.array(im)
            if (a < 128).sum() < 20:
                break
            shots.append(a)
        if len(shots) == 2 and not np.array_equal(shots[0], shots[1]):
            print(f"字体  {os.path.basename(path)}（{f.getname()[0]}）")
            return path
    sys.exit("候选字体都渲染不出汉字，改 FONT_CANDIDATES")


# ---------------------------------------------------------------- 基础工具

def save(arr_or_img, path):
    """写临时文件再覆盖，避免预览面板锁住目标文件。"""
    img = arr_or_img if isinstance(arr_or_img, Image.Image) else Image.fromarray(arr_or_img)
    tmp = path + ".tmp.png"
    img.save(tmp)
    os.replace(tmp, path)
    print(f"  -> {os.path.basename(path)}")


def runs_of_row(row):
    if not row.any():
        return []
    d = np.diff(np.concatenate(([0], row.astype(np.int8), [0])))
    return list(zip(np.nonzero(d == 1)[0].tolist(), np.nonzero(d == -1)[0].tolist()))


def label_4conn(mask):
    """4 邻域连通标记（游程 + 并查集）。白面必须用 4 邻域：
    1 px 的阶梯状界线在 8 邻域下会被斜着穿过去，整张图会连成一块。"""
    h = mask.shape[0]
    rows, runs = [], []
    for y in range(h):
        idx = []
        for a, b in runs_of_row(mask[y]):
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
            if pa < cb and ca < pb:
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
    lab = np.zeros(mask.shape, np.int32)
    roots = {}
    for k, (y, a, b) in enumerate(runs):
        lab[y, a:b] = roots.setdefault(find(k), len(roots) + 1)
    return lab, len(roots)


def dilate(mask, r=1):
    if r <= 0:
        return mask
    img = Image.fromarray((mask * 255).astype(np.uint8))
    return np.array(img.filter(ImageFilter.MaxFilter(2 * r + 1))) > 0


def integral(mask):
    """积分图，用来 O(1) 数矩形里的像素。"""
    a = mask.astype(np.int32)
    out = np.zeros((a.shape[0] + 1, a.shape[1] + 1), np.int32)
    out[1:, 1:] = a.cumsum(0).cumsum(1)
    return out


def rect_sum(ii, x0, y0, x1, y1):
    return int(ii[y1, x1] - ii[y0, x1] - ii[y1, x0] + ii[y0, x0])


# ---------------------------------------------------------------- 1 配准

def register(blank_ink, label_rgb):
    """返回 (k, dx, dy)：地名图坐标 -> 空白图坐标 为 ((x+dx)*k, (y+dy)*k)。"""
    hb, wb = blank_ink.shape
    hl, wl = label_rgb.shape[:2]
    k = wb / wl
    # 只按宽度等比缩，不能直接缩到地名图的尺寸——地名图多出来的行是下缘留白，
    # 硬缩会把图纵向拉长 4%，界线整体对不上
    hsmall = max(1, int(round(hb / k)))
    resized = np.array(Image.fromarray((blank_ink * 255).astype(np.uint8))
                       .resize((wl, hsmall), Image.BOX)) > 25
    small = np.zeros((hl, wl), bool)
    small[:min(hl, hsmall)] = resized[:min(hl, hsmall)]
    small = dilate(small, 1)

    lc = label_rgb.astype(np.int32)
    target = np.zeros((hl, wl), bool)
    for c in LINE_COLORS:
        target |= np.abs(lc - np.array(c)).sum(2) < 90

    def score(dy, dx):
        ya, yb = max(0, -dy), min(hl, hl - dy)
        xa, xb = max(0, -dx), min(wl, wl - dx)
        s = target[ya + dy:yb + dy, xa + dx:xb + dx]
        return int((s & small[ya:yb, xa:xb]).sum())

    coarse = [(score(dy, dx), dy, dx)
              for dy in range(-80, 81, 4) for dx in (-4, 0, 4)]
    _, bdy, bdx = max(coarse)
    fine = [(score(dy, dx), dy, dx)
            for dy in range(bdy - 4, bdy + 5) for dx in range(bdx - 4, bdx + 5)]
    hit, dy, dx = max(fine)
    cover = hit / max(1, int(target.sum()))
    print(f"配准  空白图 {wb}x{hb}  地名图 {wl}x{hl}  比例 k={k:.4f}"
          f"  位移 ({dx},{dy})  线色命中 {hit}/{int(target.sum())} = {cover:.0%}")
    if cover < 0.4:
        sys.exit("配准失败：两图不是同一幅底图，或线色被改过")
    return k, dx, dy


# ---------------------------------------------------------------- 2 区域

def find_regions(ink):
    """墨线膨胀 1 px 后切白面，返回 (lab, regions)。regions 是 dict: id -> {area,bbox}"""
    lab, n = label_4conn(~dilate(ink, 1))
    areas = np.bincount(lab.ravel())
    regions = {}
    for i in range(1, n + 1):
        a = int(areas[i])
        if a < MIN_REGION:
            continue
        ys, xs = np.nonzero(lab == i)
        regions[i] = {"area": a, "bbox": (int(xs.min()), int(ys.min()),
                                          int(xs.max()) + 1, int(ys.max()) + 1)}
    # 图外：贴着画布外沿里面积最大的一块
    h, w = ink.shape
    border = np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])
    outer = max(set(border.tolist()) - {0}, key=lambda i: int(areas[i]))
    regions.pop(outer, None)
    print(f"区域  白面 {n} 块，保留 {len(regions)} 个行政区"
          f"（图外块 #{outer}  {int(areas[outer])} px 已排除）")
    return lab, regions, outer


def deepest_point(lab, rid, bbox):
    """区域内最深的一点（内切圆圆心附近），返回 (x, y, 深度)。"""
    x0, y0, x1, y1 = bbox
    m = (lab[y0:y1, x0:x1] == rid)
    ys, xs = np.nonzero(m)
    cy, cx = ys.mean(), xs.mean()
    depth = 0
    cur = m
    while depth < ERODE_CAP:
        nxt = np.array(Image.fromarray((cur * 255).astype(np.uint8))
                       .filter(ImageFilter.MinFilter(3))) > 0
        if not nxt.any():
            break
        cur, depth = nxt, depth + 1
    ys, xs = np.nonzero(cur)
    d = (ys - cy) ** 2 + (xs - cx) ** 2
    j = int(np.argmin(d))
    return x0 + int(xs[j]), y0 + int(ys[j]), depth


# ---------------------------------------------------------------- 3 地名框

def text_glyphs(label_rgb):
    """地名稿里的字形框。文字是中性黑，界线是彩色，用「三通道接近」把它挑出来。
    只到字形、不聚成行：聚行要靠字距阈值，而「歸化城 / 綏東四旗」两行挨得很近，
    阈值一松就把两行并成一个框。改成按锚点半径吸字形，不依赖字距。"""
    mx = label_rgb.max(2).astype(np.int32)
    mn = label_rgb.min(2).astype(np.int32)
    t = (mx < 140) & (mx - mn < 26)
    # 不膨胀：一膨胀相邻的字就粘成一整块，宽度过滤会把整行当成噪声丢掉
    lab, n = label_4conn(t)
    boxes = []
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        h, w = ys.max() - ys.min() + 1, xs.max() - xs.min() + 1
        if not (8 <= h <= 60 and 3 <= w <= 60):
            continue
        boxes.append([int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1])
    print(f"地名  文字像素 {int(t.sum())} px，字形 {len(boxes)} 个")
    return boxes, t

# ---------------------------------------------------------------- 4 对应

def match_areas(glyphs):
    """锚点吸字形：以锚点为圆心、SNAP 为半径吸附近字形，并成一个文字框。
    吸不到、或两个选区吸到同一个字形，都直接报错。"""
    used, pairs = {}, []
    for name, note, num, ax, ay in AREAS:
        if ax is None:
            continue
        mine = [b for b in glyphs
                if ((b[0] + b[2]) / 2 - ax) ** 2 + ((b[1] + b[3]) / 2 - ay) ** 2 < SNAP ** 2]
        if not mine:
            sys.exit(f"{name} 的锚点 ({ax},{ay}) 附近没有字形，锚点写错了")
        for b in mine:
            j = glyphs.index(b)
            if j in used and used[j] != name:
                sys.exit(f"锚点冲突：{name} 与 {used[j]} 吸到同一个字形 {b}，把锚点分开一点")
            used[j] = name
        box = [min(b[0] for b in mine), min(b[1] for b in mine),
               max(b[2] for b in mine), max(b[3] for b in mine)]
        pairs.append((name, num, box))
    dropped = [b for i, b in enumerate(glyphs) if i not in used]
    return pairs, dropped


def vote_region(lab, box, regions, k, dx, dy, text_mask):
    """文字框在地名图坐标，投到空白图坐标后数各区域票数。"""
    x0, y0, x1, y1 = box
    votes = {}
    for yy in range(y0, y1, 2):
        for xx in range(x0, x1, 2):
            if text_mask[yy, xx]:
                continue
            X, Y = int((xx + dx) * k), int((yy + dy) * k)
            if 0 <= Y < lab.shape[0] and 0 <= X < lab.shape[1]:
                v = int(lab[Y, X])
                votes[v] = votes.get(v, 0) + 1
    votes.pop(0, None)
    for r in list(votes):
        if r not in regions:
            votes.pop(r)
    if not votes:
        return None, 0
    rid = max(votes, key=votes.get)
    return rid, votes[rid] / sum(votes.values())


# ---------------------------------------------------------------- 5 排版

class Layout:
    def __init__(self, ink, k):
        self.ink = ink
        self.h, self.w = ink.shape
        self.k = k
        self.ii = integral(ink)
        self.occ = np.zeros_like(ink)
        self.iocc = integral(self.occ)
        self.fonts = {}
        self.fpath = pick_font()
        self.draw = ImageDraw.Draw(Image.new("RGB", (1, 1)))
        self.ipen = None
        self.lab = None

    def font(self, size):
        if size not in self.fonts:
            self.fonts[size] = ImageFont.truetype(self.fpath, size)
        return self.fonts[size]

    def measure(self, lines, size, lh=1.38):
        f = self.font(size)
        # 用 getlength：textbbox 只给墨迹范围，撇捺出头会让字宽少算两三像素
        ws = [int(np.ceil(f.getlength(s))) for s in lines]
        return max(ws), int(round(size * lh * len(lines)))

    def set_pen(self, lab, labeled_ids, free_ids):
        """摆字的「地盘成本」：图外空间 0，没标注的区域轻罚，已标注的区域重罚。
        小区域因此更愿意把字放到空白处拉引线，而不是盖住邻居已经写了字的版面。"""
        self.lab = lab
        base = np.zeros(self.ink.shape, np.float32)
        for i in np.unique(lab):
            if i == 0 or i in free_ids:
                continue
            base[lab == i] = PEN_LABELED if i in labeled_ids else PEN_UNLABELED
        self.base_pen = base
        self.ipen = integral(base)

    def set_own(self, rid):
        """轮到某区域摆字时，把它自己的地盘也当成免费的。"""
        pen = self.base_pen
        if rid is not None:
            pen = pen.copy()
            pen[self.lab == rid] = 0
        self.ipen = integral(pen)

    def inked(self, x0, y0, x1, y1):
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(self.w, x1), min(self.h, y1)
        if x1 <= x0 or y1 <= y0:
            return 10 ** 6
        return rect_sum(self.ii, x0, y0, x1, y1)

    def occupied(self, x0, y0, x1, y1):
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(self.w, x1), min(self.h, y1)
        if x1 <= x0 or y1 <= y0:
            return 10 ** 6
        return rect_sum(self.iocc, x0, y0, x1, y1)

    def pen_of(self, x0, y0, x1, y1, ow, oh):
        """矩形里的地盘成本 / 面积，0 表示整块都在自己的地盘或图外。"""
        return rect_sum(self.ipen, x0, y0, x1, y1) / float(ow * oh)

    def mark(self, x0, y0, x1, y1, pad=4):
        self.occ[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad] = True
        self.iocc = integral(self.occ)

    def inside(self, lab, rid, cx, cy, tw, th):
        """以 (cx,cy) 为中心摆 tw x th 的框，是否整个落在区域 rid 里。"""
        x0, y0 = int(cx - tw / 2), int(cy - th / 2)
        if x0 < 2 or y0 < 2 or x0 + tw >= self.w - 2 or y0 + th >= self.h - 2:
            return None
        sub = lab[y0:y0 + th, x0:x0 + tw]
        return (x0, y0) if np.all(sub == rid) else None

    def outside(self, pole, bbox, tw, th):
        """在区域外找一块空白放文字，返回 rect；找不到返回 None。
        先按「离区域近 + 不压线 + 不争地盘 + 不压已排字」粗筛，再给前若干名算引线穿线数。"""
        px, py = pole[0], pole[1]
        bx0, by0, bx1, by1 = bbox
        edge = int(EDGE_PAD * self.k)
        span = int(EXPAND * self.k)
        step = max(1, int(round(STEP * self.k)))
        sx0, sy0 = max(edge, bx0 - span), max(edge, by0 - span)
        sx1, sy1 = min(self.w - tw - edge, bx1 + span), min(self.h - th - edge, by1 + span)
        cands = []
        for y in range(sy0, sy1 + 1, step):
            for x in range(sx0, sx1 + 1, step):
                inkpx = self.inked(x, y, x + tw, y + th)
                occ = self.occupied(x, y, x + tw, y + th)
                if occ:
                    continue
                pen = self.pen_of(x, y, x + tw, y + th, tw, th)
                if pen >= 0.999:
                    continue
                cx, cy = x + tw / 2, y + th / 2
                dist = ((cx - px) ** 2 + (cy - py) ** 2) ** 0.5
                # 压线按「压了几条线」折算：横穿整条的代价约等于绕行 240 px。
                # 文字带 2 px 白边，线从字下面穿过去其实是能看的，所以不必要求零墨点
                ink_cost = INK_W * inkpx * 2.0 / tw
                cost = ink_cost + pen * PEN_W \
                    + dist + max(0.0, dist - TAPER) * TAPER_W
                cands.append((cost, x, y, inkpx))
        if not cands:
            return None
        cands.sort()
        best = None
        for cost, x, y, inkpx in cands[:30]:
            r = (x, y, x + tw, y + th)
            total = cost + self.leader_ink(r, pole) * LEADER_W_COST
            if best is None or total < best[0]:
                best = (total, r)
        if best is None:
            return None, 0
        return best[1], best[0]

    def corner_box(self, bw, bh, margin):
        """画布中部找一块空白放清单框：先要不压线，再求离画布中心最近。"""
        best = None
        step = max(1, int(round(4 * self.k)))
        cx, cy = self.w / 2, self.h / 2
        for y in range(margin, self.h - bh - margin + 1, step):
            for x in range(margin, self.w - bw - margin + 1, step):
                r = (x, y, x + bw, y + bh)
                cost = self.inked(*r) * 1000 + self.occupied(*r) * 50 \
                    + self.pen_of(*r, bw, bh) * 200 \
                    + abs(x - cx) + abs(y - cy)
                if best is None or cost < best[0]:
                    best = (cost, r)
        return best[1] if best else None

    def leader_ink(self, rect, pole):
        """引线经过多少墨点，用来避开压线。"""
        a = edge_point(rect, pole)
        px, py = pole[0], pole[1]
        n = max(2, int(((a[0] - px) ** 2 + (a[1] - py) ** 2) ** 0.5))
        hit = 0
        for i in range(n + 1):
            t = i / n
            X, Y = int(a[0] + (px - a[0]) * t), int(a[1] + (py - a[1]) * t)
            if 0 <= Y < self.h and 0 <= X < self.w and self.ink[Y, X]:
                hit += 1
        return hit


def edge_point(rect, p):
    """从框心朝 p 走，与框边的交点——引线从这里起笔，不从框里穿出来。"""
    x0, y0, x1, y1 = rect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = p[0] - cx, p[1] - cy
    if dx == 0 and dy == 0:
        return cx, cy
    tx = (x1 - x0) / 2 / abs(dx) if dx else 1e9
    ty = (y1 - y0) / 2 / abs(dy) if dy else 1e9
    t = min(tx, ty)
    return cx + dx * t, cy + dy * t


def draw_text(img, layout, lines, size, rect):
    d = ImageDraw.Draw(img)
    f = layout.font(size)
    x0, y0, x1, y1 = rect
    tw, th = layout.measure(lines, size)
    lh = size * 1.38
    y = y0 + (y1 - y0 - th) / 2 + 1
    for s in lines:
        w = int(np.ceil(f.getlength(s)))
        x = x0 + (x1 - x0 - w) / 2
        d.text((x, y), s, font=f, fill=MARK,
               stroke_width=HALO, stroke_fill=WHITE)
        y += lh


# ---------------------------------------------------------------- 主流程

def main():
    debug = len(sys.argv) > 1 and sys.argv[1] == "debug"
    blank = np.array(Image.open(BLANK).convert("RGB"))
    label_rgb = np.array(Image.open(PLACED).convert("RGB"))
    ink = blank.max(2) < INK_T
    k, dx, dy = register(ink, label_rgb)

    # 黑线描粗：出图前把墨线按 THICKEN 半径膨胀一圈。排版、分区都按描粗后的
    # 墨线算，保证文字不会压到加粗后的线上。
    thick_r = max(1, int(round(THICKEN * k)))
    ink = dilate(ink, thick_r)
    print(f"描粗  墨线膨胀 {thick_r} px")

    lab, regions, outer = find_regions(ink)
    if not regions:
        sys.exit("没找到任何行政区，检查空白图的墨线是否闭合")

    # ---- 字形 -> 选区 -> 区域
    glyphs, tmask = text_glyphs(label_rgb)
    pairs, dropped = match_areas(glyphs)
    print(f"对应  图上 {len(pairs)} 个选区配到文字框，"
          f"另有 {len(dropped)} 个字形没有选区认领（图上注记的字，如「歸化城」）")

    plan = []
    for name, num, box in pairs:
        rid, conf = vote_region(lab, box, regions, k, dx, dy, tmask)
        if rid is None:
            sys.exit(f"{name} 的文字框 {box} 没落进任何行政区")
        pole = deepest_point(lab, rid, regions[rid]["bbox"])
        plan.append({"name": name, "num": num, "rid": rid, "box": box,
                     "conf": conf, "pole": pole,
                     "area": regions[rid]["area"], "bbox": regions[rid]["bbox"]})

    # 一个区域对应多个选区 / 一个选区占了多个区域，都要人看一眼
    seen = {}
    for p in plan:
        seen.setdefault(p["rid"], []).append(p["name"])
    for rid, names in seen.items():
        if len(names) > 1:
            print(f"  注意  区域 #{rid}（{regions[rid]['area']} px）落了 {len(names)} 个选区："
                  f"{'、'.join(names)}")
    orphan = [i for i in regions if i not in seen]

    print("  名称            人数  区域   面积   定位可信度  最深点深度  地名框")
    for p in sorted(plan, key=lambda p: -p["area"]):
        print(f"  {p['name']:<10} {p['num']:>3}  #{p['rid']:<4} {p['area']:>7} "
              f"{p['conf']:>8.0%} {p['pole'][2]:>9}   {p['box']}")

    # ---- 排版
    lay = Layout(ink, k)
    lay.set_pen(lab, set(seen), {outer} | set(orphan))
    fs = max(9, int(round(FS * k)))
    fs_box = max(8, int(round(FS_BOX * k)))

    offmap = [a for a in AREAS if a[3] is None]
    lines_box = [f"{a[0]}：當選{a[2]}人" for a in offmap]
    bw = lay.measure(lines_box, fs_box)[0] + int(30 * k)
    bh = int(len(lines_box) * fs_box * 1.38) + int(18 * k)
    margin = int(14 * k)
    lay.set_own(None)
    box_rect = lay.corner_box(bw, bh, margin) \
        or ((lay.w - bw) // 2, (lay.h - bh) // 2,
            (lay.w + bw) // 2, (lay.h + bh) // 2)
    lay.mark(*box_rect, pad=int(8 * k))

    for p in sorted(plan, key=lambda p: -p["area"]):
        nm, n = p["name"], p["num"]
        two = [nm, f"當選{n}人"]
        one = [f"{nm}：當選{n}人"]
        placed = None
        # 字号从大到小试，同样字号先试整行、再试两行；能塞进区域就不拉引线
        for size in (fs, max(9, int(round(fs * 0.86))), max(9, int(round(fs * 0.74)))):
            for lines in (one, two):
                tw, th = lay.measure(lines, size)
                r = lay.inside(lab, p["rid"], p["pole"][0], p["pole"][1], tw + 4, th + 2)
                if r:
                    placed = (lines, size, (r[0], r[1], r[0] + tw + 4, r[1] + th + 2), None)
                    break
            if placed:
                break
        if placed is None:
            lay.set_own(p["rid"])
            best = None
            # 区域外两种排法都试：两行窄，容易塞进夹缝；一行短，引线能拉得直
            for lines in (one, two):
                tw, th = lay.measure(lines, fs)
                r, cost = lay.outside(p["pole"], p["bbox"], tw + 4, th + 2)
                if r is None:
                    continue
                if best is None or cost < best[0]:
                    best = (cost, lines, (r[0], r[1], r[0] + tw + 4, r[1] + th + 2))
            if best is None:
                print(f"  警告  {nm} 找不到落点，跳过")
                continue
            placed = (best[1], fs, best[2], p["pole"])
        p["place"] = placed
        lay.mark(*placed[2], pad=int(6 * k))

    # ---- 绘制
    img = Image.fromarray(blank.copy())
    # 描粗后的黑线整片涂回去
    arr = np.array(img)
    arr[ink] = INK
    img = Image.fromarray(arr)
    d = ImageDraw.Draw(img)

    x0, y0, x1, y1 = box_rect
    d.rectangle([x0, y0, x1, y1], fill=WHITE, outline=INK, width=max(1, int(round(k))))
    ty = y0 + int(9 * k)
    for s in lines_box:
        f = lay.font(fs_box)
        d.text((x0 + int(12 * k), ty), s, font=f, fill=MARK)
        ty += int(fs_box * 1.38)

    for p in plan:
        if "place" not in p:
            continue
        lines, size, rect, pole = p["place"]
        if pole is not None:
            a = edge_point(rect, pole)
            d.line([a[0], a[1], pole[0], pole[1]], fill=INK,
                   width=max(1, int(round(LEADER_W * k))))
            r = max(2, int(round(2.4 * k)))
            d.ellipse([pole[0] - r, pole[1] - r, pole[0] + r, pole[1] + r], fill=INK)
        draw_text(img, lay, lines, size, rect)

    save(img, OUT)
    print(f"图外  {len(offmap)} 个选区入画布中部清单，框 {box_rect}")
    print(f"合计  当選 {sum(a[2] for a in AREAS)} 人（图上 {sum(p['num'] for p in plan)}，"
          f"图外 {sum(a[2] for a in offmap)}）")
    if orphan:
        areas_txt = "、".join(f"#{i}({regions[i]['area']}px)" for i in orphan)
        print(f"未标注区域 {len(orphan)} 个：{areas_txt}")

    if debug:
        dbg = np.array(Image.fromarray(blank.copy()).convert("RGB"))
        rng = np.random.default_rng(7)
        for i in regions:
            m = lab == i
            dbg[m] = (dbg[m] * 0.25 + rng.integers(90, 240, 3) * 0.75).astype(np.uint8)
        dimg = Image.fromarray(dbg)
        dd = ImageDraw.Draw(dimg)
        for i, r in regions.items():
            cx, cy = (r["bbox"][0] + r["bbox"][2]) // 2, (r["bbox"][1] + r["bbox"][3]) // 2
            dd.text((cx, cy), f"#{i}", font=lay.font(int(26 * k)), fill=(200, 0, 0),
                    stroke_width=2, stroke_fill=WHITE)
        for b in glyphs:
            bb = [int((b[0] + dx) * k), int((b[1] + dy) * k),
                  int((b[2] + dx) * k), int((b[3] + dy) * k)]
            dd.rectangle(bb, outline=(0, 90, 255), width=max(1, int(round(2 * k))))
        save(dimg, DEBUG)


if __name__ == "__main__":
    main()
