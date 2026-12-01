# -*- coding: utf-8 -*-
"""map_measure.py —— 从「手工排版的看板 PNG」反解两张地图的框参数。

背景
----
有几场（`NOMAP_COUNTIES`：雲林、臺南、新北、臺中、桃園）的版位是**人手工摆的**：
先把不放地图的空白版（`dist_png_nomap`）出出来，在修图软件里把 `map.png` /
`map2.png` 拖到想要的位置、缩放到想要的大小，合成一张设计稿。设计稿是像素，
引擎要的是 `{x, y, w, h}` —— 这支工具就是把像素量回参数。

原理
----
1. **差分**：设计稿 − 空白版同位置的干净渲染 → 两张地图贴上去的像素（union）。
2. **模板匹配**：素材 `map.png`（村里级）/ `map2.png`（乡镇级）就是贴上去的那两张图，
   原图自带透明边，所以「素材整张图贴上去的矩形」＝引擎的 `frame`，不用换算墨迹框。
   在 1/4 分辨率上用「带 alpha 掩膜的 SSD」逐档扫缩放，取误差最小的落点。
3. **联合精修**：两张图会重叠、且叠放次序影响谁在上面。把两个矩形按两种次序
   合成回干净底图，跟设计稿比像素差，按坐标下降轮流精修 6 个参数（各 x/y/w）。
4. **验收**：残差（合成结果 vs 设计稿的平均通道差）低于 3 视为「量准了」。

输出
----
`src/tools/map_manual.json`：`{县市全称: {"map": {...}, "map2": {...},
"residual": 1.23, "order": "map2-under"}}`，坐标已换算回 2560×1440 版面空间。
`_gen_boards.py` 读这张表：表里有的县市**直接采用**，不再跑 `map_packer`。

用法
----
    python src/tools/map_measure.py                # 量 5 场，写 map_manual.json
    python src/tools/map_measure.py 臺中市          # 只量一场（只打印，不写表）
    python src/tools/map_measure.py --design <png> --clean <png> --county 臺中市
"""
from __future__ import annotations

import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import county_map as CM

BOARD = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                     "..", ".."))
DESIGN_DIR = os.path.join(BOARD, "dist", "dist_png_nomap", "2026")
CLEAN_DIR = os.path.join(BOARD, "_tmp_clean", "png", "2026")
OUT_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "map_manual.json")

RENDER_SCALE = 1.5          # 设计稿是 1.5× 出图（3840×2160），版面是 2560×1440
COARSE = 4                  # 粗搜的降采样倍数
SCALE_LO, SCALE_HI = 0.10, 0.80
SCALE_STEP = 0.01

# 手工排版过的县市（有 -nomap 空白版的那几场）
MANUAL_COUNTIES = ["臺中市", "桃園市", "臺南市", "新北市", "雲林縣"]


# ---------------------------------------------------------------- 干净底图
def render_clean(counties, verbose=True):
    """把「不放地图」的空白版重新渲染到 _tmp_clean/，当作量测用的干净底图。

    ★ 只写 _tmp_clean/，**绝不写 dist/dist_png_nomap** —— 那个目录里的 PNG
      就是我们手工贴好的设计稿，是整个流程的源头，被覆盖就没了。
    """
    import shutil
    import subprocess

    node = os.environ.get("NODE") or shutil.which("node")
    if not node:                       # 本机的 node 不在 PATH 时用 bundled 那份
        guess = os.path.expanduser(
            "~/.workbuddy/binaries/node/versions/22.22.2-6/node.exe")
        if os.path.isfile(guess):
            node = guess
    if not node:
        raise SystemExit("找不到 node：设环境变量 NODE 指向 node 可执行文件")
    tool = os.path.join(BOARD, "src", "tools", "render_boards.mjs")
    boards = ["%s-%s-nomap" % (CM.YEAR, CM.COUNTY_SLUG[c]) for c in counties]
    cmd = [node, tool, "--boards"] + boards + [
        "--out", os.path.join(BOARD, "_tmp_clean", "png"),
        "--layout-root", os.path.join(BOARD, "_tmp_clean", "layout"),
        "--manifest", os.path.join(BOARD, "_tmp_clean", "manifest.json"),
    ]
    if verbose:
        print("[重渲] 干净底图：%s" % "、".join(counties))
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    if r.returncode != 0:
        tail = (r.stdout or "")[-800:] + (r.stderr or "")[-400:]
        raise SystemExit("干净底图渲染失败（%s）：\n%s" % (node, tail))


# ---------------------------------------------------------------- 素材 / 图
def _asset(county, level):
    """(BGR, alpha, (w, h))——素材整张图，alpha 为 0/255。"""
    name = "map.png" if level == "village" else "map2.png"
    p = os.path.join(CM.ROOT, "dist", "assets", "map", county, name)
    a = np.asarray(Image.open(p).convert("RGBA"))
    return a[..., [2, 1, 0]].copy(), a[..., 3].copy(), (a.shape[1], a.shape[0])


def _read_bgr(p):
    return cv2.cvtColor(np.asarray(Image.open(p).convert("RGB")), cv2.COLOR_RGB2BGR)


def _mask_of(alpha):
    """参与比对的像素：alpha 内部（去掉抗锯齿边，边缘会在缩放后产生 1px 误差）。"""
    m = (alpha > 200).astype(np.uint8)
    return m


# ---------------------------------------------------------------- 贴图区（差分）
def _diff_mask(img, clean, thr=8):
    """设计稿 − 干净空白版 → 两张地图贴上去的像素（union），并补掉细小的洞。"""
    d = np.abs(img.astype(np.int16) - clean.astype(np.int16)).max(2)
    m = (d > thr).astype(np.uint8)
    # 地图内部有些区域颜色恰好与背景接近（例如深色底 + 深色地图），
    # 差分会在墨迹中间留下细缝；闭运算把它们补上，免得「必须整块落在贴图区」
    # 这条约束被自己的空洞否掉。
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return m


def _fit_in_mask(mask, alpha, scales):
    """「轮廓整块落在贴图区里」的所有可行落点，按面积从大到小。

    为什么不用颜色做模板匹配：五场里有四场，两张地图的配色几乎一样
    （同一份得票数据画两遍），颜色相关性会在错误的位置上出现同样高的峰，
    第一版就是这么把 桃園／臺南／新北／雲林 全配错的。
    差分出来的贴图区是「**已经确定有地图**」的像素集合 ——
    不管哪张图，它的轮廓必须完全落在里面，这条约束既硬又快。
    """
    h, w = mask.shape[:2]
    mf = mask.astype(np.float32)
    out = []
    for s in scales:
        tw, th = int(round(alpha.shape[1] * s)), int(round(alpha.shape[0] * s))
        if tw < 24 or th < 24 or tw > w or th > h:
            continue
        a = cv2.resize(alpha, (tw, th), interpolation=cv2.INTER_AREA)
        sil = (a > 200).astype(np.float32)
        area = float(sil.sum())
        if area < 2000:
            continue
        r = cv2.matchTemplate(mf, sil, cv2.TM_CCORR)
        r = np.nan_to_num(r, nan=-1, posinf=-1)
        # 允许 2% 的边角误差（差分阈值 + 抗锯齿会让轮廓边缘掉几个像素）
        ys, xs = np.where(r >= area * 0.98)
        if xs.size == 0:
            continue
        if xs.size > 300:
            sel = np.linspace(0, xs.size - 1, 300).astype(int)
            ys, xs = ys[sel], xs[sel]
        for x, y in zip(xs, ys):
            out.append((area, float(s), int(x), int(y), tw, th))
    out.sort(key=lambda t: -t[0])
    return out


def _sil_at(alpha, tw, th):
    a = cv2.resize(alpha, (tw, th), interpolation=cv2.INTER_AREA)
    return (a > 200)


# ---------------------------------------------------------------- 合成 / 打分
_BASIS = {}
_T_CACHE = {}


def _basis(level, bgr, alpha):
    """素材的「比对用底座」：长边缩到 2400 以下再反复缩放到目标尺寸。

    原图 5000×2500，每次坐标下降都要重缩一遍，光是 resize 就要几十毫秒；
    先固定一个底座，后续小尺寸的 resize 只从底座来，快一个数量级。
    """
    if level not in _BASIS:
        h, w = bgr.shape[:2]
        k = min(1.0, 2400.0 / float(w))
        if k < 1.0:
            bgr = cv2.resize(bgr, (int(round(w * k)), int(round(h * k))),
                             interpolation=cv2.INTER_AREA)
            alpha = cv2.resize(alpha, (bgr.shape[1], bgr.shape[0]),
                               interpolation=cv2.INTER_AREA)
        _BASIS[level] = (bgr, alpha)
    return _BASIS[level]


def _rt(level, bgr, alpha, bw, bh):
    key = (level, bw, bh)
    if key not in _T_CACHE:
        b, a = _basis(level, bgr, alpha)
        _T_CACHE[key] = (cv2.resize(b, (bw, bh), interpolation=cv2.INTER_AREA),
                         cv2.resize(a, (bw, bh), interpolation=cv2.INTER_AREA))
    return _T_CACHE[key]


def _paste(canvas, bgr, alpha, x, y, w, h, level=""):
    """把素材按 (x, y, w, h) 贴到 canvas 上（正常 alpha 混合）。"""
    bw, bh = int(round(w)), int(round(h))
    if bw < 4 or bh < 4:
        return
    t, a0 = _rt(level, bgr, alpha, bw, bh)
    a = a0.astype(np.float32) / 255.0
    ch, cw = canvas.shape[:2]
    x0, y0 = int(round(x)), int(round(y))
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    pw, ph = min(bw - sx0, cw - dx0), min(bh - sy0, ch - dy0)
    if pw <= 0 or ph <= 0:
        return
    sub_t = t[sy0:sy0 + ph, sx0:sx0 + pw].astype(np.float32)
    sub_a = a[sy0:sy0 + ph, sx0:sx0 + pw][..., None]
    dst = canvas[dy0:dy0 + ph, dx0:dx0 + pw].astype(np.float32)
    canvas[dy0:dy0 + ph, dx0:dx0 + pw] = (sub_t * sub_a + dst * (1.0 - sub_a)).astype(np.uint8)


def _composite(clean, boxes, assets, order):
    """按 order（先画的在下）合成两张图，回传 (合成图, 覆盖掩膜)。"""
    cv = clean.copy()
    cover = np.zeros(clean.shape[:2], np.uint8)
    for lvl in order:
        b = boxes[lvl]
        bgr, alpha, _ = assets[lvl]
        _paste(cv, bgr, alpha, b["x"], b["y"], b["w"], b["h"], lvl)
        tw, th = int(round(b["w"])), int(round(b["h"]))
        _, a = _rt(lvl, bgr, alpha, tw, th)
        x0, y0 = int(round(b["x"])), int(round(b["y"]))
        sx0, sy0 = max(0, -x0), max(0, -y0)
        dx0, dy0 = max(0, x0), max(0, y0)
        pw, ph = min(tw - sx0, cover.shape[1] - dx0), min(th - sy0, cover.shape[0] - dy0)
        if pw > 0 and ph > 0:
            cover[dy0:dy0 + ph, dx0:dx0 + pw] |= (a[sy0:sy0 + ph, sx0:sx0 + pw] > 200)
    return cv, cover


def _score_soft(img, clean, boxes, assets, order, mask):
    """残差（报表用）：先高斯模糊再比，容忍 1~2px 的线位差。

    未贴图处的背景照噪点/压缩差异也在内，但设计稿是从空白版改的，
    背景逐像素相同，所以这个数主要由「地图有没有摆对」决定。
    """
    cv, _cover = _composite(clean, boxes, assets, order)
    m = mask.astype(bool)
    if m.sum() == 0:
        return 1e9
    a = cv2.GaussianBlur(cv, (5, 5), 1.6).astype(np.int16)
    b = cv2.GaussianBlur(img, (5, 5), 1.6).astype(np.int16)
    d = np.abs(a - b).max(2)
    return float(d[m].mean())


def _score(img, clean, boxes, assets, order, mask):
    """合成结果与设计稿的差（0~255），**只在固定掩膜（贴图区）上算**。

    ★ 掩膜必须固定成「设计稿的贴图区」，不能随当前框走。用「当前两张图的
      覆盖区」当掩膜的话，把地图缩小就等于少比较最不像的那一圈，分数反而
      变好 —— 第一版精修就是这样一路把 雲林 1387px 缩到 904px 的。
    """
    cv, _cover = _composite(clean, boxes, assets, order)
    m = mask.astype(bool)
    if m.sum() == 0:
        return 1e9
    d = np.abs(cv.astype(np.int16) - img.astype(np.int16)).max(2)
    return float(d[m].mean())


# ---------------------------------------------------------------- 联合精修
def _refine(img, clean, boxes, assets, order, mask, rounds=3, steps=(8.0, 3.0, 1.0)):
    """坐标下降：轮流对 6 个参数加减若干像素，目标＝合成残差。

    ★ 尺寸也用「像素」而不是百分比当步长：按百分比走，1500px 宽的图最小一档
      就是 15px，长宽比对了、线却对不上（细白界线会整体漂移），残差压不下去。
    """
    b = {k: dict(v) for k, v in boxes.items()}
    best = _score(img, clean, b, assets, order, mask)
    for _ in range(rounds):
        for step in steps:
            for _sweep in range(16):
                moved = False
                for lvl in ("village", "town"):
                    for key in ("x", "y", "w", "h"):
                        for dv in (-step, step):
                            t = {k: dict(v) for k, v in b.items()}
                            if key in ("x", "y"):
                                t[lvl][key] = b[lvl][key] + dv
                            elif key == "w":
                                t[lvl]["w"] = b[lvl]["w"] + dv
                                t[lvl]["h"] = b[lvl]["h"] * (t[lvl]["w"] / b[lvl]["w"])
                            else:
                                t[lvl]["h"] = b[lvl]["h"] + dv
                                t[lvl]["w"] = b[lvl]["w"] * (t[lvl]["h"] / b[lvl]["h"])
                            if t[lvl]["w"] < 40 or t[lvl]["h"] < 40:
                                continue
                            sc = _score(img, clean, t, assets, order, mask)
                            if sc < best - 1e-4:
                                best, b, moved = sc, t, True
                if not moved:
                    break
    return b, best


def measure(county, design_png=None, clean_png=None, verbose=True):
    design_png = design_png or os.path.join(DESIGN_DIR, "%s.png" % county)
    clean_png = clean_png or os.path.join(CLEAN_DIR, "%s.png" % county)
    if not (os.path.exists(design_png) and os.path.exists(clean_png)) \
            and design_png is not None:
        raise SystemExit("缺文件：设计稿 %s / 干净底图 %s" % (design_png, clean_png))
    img = _read_bgr(design_png)
    clean = _read_bgr(clean_png)
    if img.shape != clean.shape:
        raise SystemExit("设计稿与空白版尺寸不一致：%s %s" % (img.shape, clean.shape))

    # ★ 素材缩放缓存是「按层级」缓存的（village/town），跨县市必须清掉 ——
    #   不清的话第二个县市会拿上一个县市的素材去比对，五场里四场全错。
    _BASIS.clear()
    _T_CACHE.clear()
    assets = {"village": _asset(county, "village"),
              "town": _asset(county, "town")}
    alpha_v = assets["village"][1]

    # ① 差分 → 贴图区
    M = _diff_mask(img, clean)
    if verbose:
        print("  · 贴图区 %.2f%%（%d px）" % (100.0 * M.mean(), int(M.sum())))

    # ② 轮廓整块落在贴图区里的所有落点（两张图轮廓相同，扫一次就够）
    scales = np.arange(0.10, 0.92, 0.01)
    cands = _fit_in_mask(M, alpha_v, scales)
    if not cands:
        raise SystemExit("%s：贴图区里放不下任何尺寸的地图轮廓" % county)

    # ③ 第一大块 → 主位；把它从贴图区挖掉，再找第二大块
    a1, s1, x1, y1, w1, h1 = cands[0]
    M2 = M.copy()
    M2[y1:y1 + h1, x1:x1 + w1][_sil_at(alpha_v, w1, h1)] = 0
    second = None
    for area, sc, x, y, tw, th in cands:
        if (x, y, tw, th) == (x1, y1, w1, h1):
            continue
        sil = _sil_at(alpha_v, tw, th)
        sub = M2[y:y + th, x:x + tw]
        if sub.shape != sil.shape:
            continue
        cov = float((sub & sil).sum()) / max(1.0, float(sil.sum()))
        if cov >= 0.92:
            second = (area, sc, x, y, tw, th, cov)
            break
    if second is None:
        raise SystemExit("%s：只找到一张地图的轮廓（第二张被完全盖住了？）" % county)
    a2, s2, x2, y2, w2, h2, cov2 = second
    if verbose:
        print("  · 轮廓位  ① %.0fx%.0f @ (%d,%d)  s=%.2f" % (w1, h1, x1, y1, s1))
        print("  · 轮廓位  ② %.0fx%.0f @ (%d,%d)  s=%.2f  贴合 %.0f%%"
              % (w2, h2, x2, y2, s2, cov2 * 100))

    pos = [{"x": float(x1), "y": float(y1), "w": float(w1), "h": float(h1)},
           {"x": float(x2), "y": float(y2), "w": float(w2), "h": float(h2)}]

    # ④ 哪一张是村里级、哪一张在下层：四种组合各打一次分，取残差最小的
    combos = []
    for assign in ((0, 1), (1, 0)):                 # assign[0] = village 的位
        boxes = {"village": pos[assign[0]], "town": pos[assign[1]]}
        for order in (("town", "village"), ("village", "town")):
            e = _score(img, clean, boxes, assets, order, M)
            combos.append((e, assign, order, boxes))
    combos.sort(key=lambda c: c[0])
    if verbose:
        for e, assign, order, _b in combos[:4]:
            print("  · 试配  village=#%d %s 在下  残差 %.1f" % (assign[0] + 1, order[0], e))
    e0, assign, order, boxes = combos[0]

    # ⑤ 降到 1/2 分辨率精修，再回全分辨率收 1px 级
    F = 2
    hh, ww = img.shape[:2]
    img_f = cv2.resize(img, (ww // F, hh // F), interpolation=cv2.INTER_AREA)
    clean_f = cv2.resize(clean, (ww // F, hh // F), interpolation=cv2.INTER_AREA)
    base = {k: {kk: v[kk] / F for kk in ("x", "y", "w", "h")} for k, v in boxes.items()}
    M_f = cv2.resize(M, (ww // F, hh // F), interpolation=cv2.INTER_AREA)
    M_f = (M_f > 0).astype(np.uint8)
    boxes_f, _ = _refine(img_f, clean_f, base, assets, order, M_f)
    boxes = {k: {kk: v[kk] * F for kk in ("x", "y", "w", "h")} for k, v in boxes_f.items()}
    boxes, _ = _refine(img, clean, boxes, assets, order, M, rounds=1, steps=(2.0, 1.0))
    res_full = _score_soft(img, clean, boxes, assets, order, M)

    def to_layout(b):
        return {k: round(float(b[k]) / RENDER_SCALE, 1) for k in ("x", "y", "w", "h")}

    out = {"map": to_layout(boxes["village"]), "map2": to_layout(boxes["town"]),
           "order": "%s-under" % order[0], "residual": round(res_full, 2)}

    if verbose:
        print("  · 叠放   %s 在下；残差 %.2f/255 %s"
              % (order[0], res_full, "（准）" if res_full < 2 else "<- 偏高，人工复核"))
        for k, tag in (("map", "主图 村里"), ("map2", "辅图 乡镇")):
            b = out[k]
            print("  · %s  x=%7.1f y=%7.1f w=%7.1f h=%7.1f" %
                  (tag, b["x"], b["y"], b["w"], b["h"]))
    return out


def main():
    args = [a for a in sys.argv[1:]]
    if "--design" in args:
        i = args.index("--design")
        design = args[i + 1]
        clean = args[args.index("--clean") + 1]
        county = args[args.index("--county") + 1]
        print(county)
        print(json.dumps(measure(county, design, clean), ensure_ascii=False, indent=2))
        return

    counties = [a for a in args if not a.startswith("-") and a in CM.COUNTIES] or MANUAL_COUNTIES
    missing = [c for c in counties
               if not os.path.exists(os.path.join(CLEAN_DIR, "%s.png" % c))]
    if missing:
        render_clean(missing)

    table = {}
    for c in counties:
        print(c)
        table[c] = measure(c)

    # 只更新「这次量到的」县市，其余保留 —— 单量一场不会把整张表清空
    old = {}
    if os.path.exists(OUT_JSON):
        try:
            old = json.load(open(OUT_JSON, encoding="utf-8"))
        except ValueError:
            old = {}
    old.update(table)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump({k: old[k] for k in sorted(old)}, f, ensure_ascii=False, indent=2)
    print("\n写入 %s（本次 %d 场，累计 %d 场）" % (OUT_JSON, len(table), len(old)))


if __name__ == "__main__":
    main()
