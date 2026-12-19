# -*- coding: utf-8 -*-
"""批次人物照去背：复用 2026NineInOne/board/src/tools/prepare_candidate_photos.py 的规则。

来源：本目录所有 PNG（不处理 transparent 子目录）
输出：transparent/<原檔名>.png + transparent/manifest.json

核心规则（与 2026NineInOne 相同）：
  纯白 / 近底像素 → 8 邻域连通 → 面积 >= max(2000, 5%) 且碰上、左、右缘才算背景；
  只碰下缘的白色衬衫 / 衣领判为衣物保留；不做侵蚀，只对边界 1px 羽化；
  最后压掉轮廓白边（soften_edge）并把边缘换成内部颜色（decontaminate）。

例外：米白底照片（如 4.劉榭燻，底色 253-254、纯白仅 1%）没有严格 #ffffff，
  此时把「纯白」判定放宽到 min >= 253，其余面积 / 边缘规则不变。

用法（需 numpy / Pillow / opencv-python / scipy）：
    python remove_bg.py                       # 输出到 transparent/
    python remove_bg.py --out _test --force   # 试跑
    python remove_bg.py --tol 12              # 放宽过渡环
"""
import argparse
import importlib.util
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = HERE
OUT_DIR = os.path.join(HERE, "transparent")
ORIGINAL = os.path.abspath(os.path.join(
    HERE, "..", "..", "2026NineInOne", "board", "src", "tools",
    "prepare_candidate_photos.py"))


def load_original():
    spec = importlib.util.spec_from_file_location("prepare_candidate_photos", ORIGINAL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def cut_one(path, P, tol=8, decontam=2, reach=3, near_white_pw_tol=2):
    """回传 (透明图, 统计)。原图已透明则沿用原 alpha。"""
    name = os.path.basename(path)
    im = Image.open(path)
    im.load()
    alpha0 = np.array(im.convert("RGBA").getchannel("A"))
    if alpha0.min() < 250:
        cut = im.convert("RGBA")
        stat = dict(name=name, mode="already-cut",
                    bg_pct=round(float((alpha0 < 8).mean()) * 100, 2))
    else:
        arr = np.array(im.convert("RGB"))
        bg = P.bg_color(arr)
        # 米白底：纯白像素太少，严格 #ffffff 会把整片背景留下。
        pw_tol = P.PW_TOL
        if int(bg.min()) >= 250 and float((arr.min(axis=2) >= 255).mean()) < 0.05:
            pw_tol = near_white_pw_tol
        old = P.PW_TOL
        try:
            P.PW_TOL = pw_tol
            cut, stat = P.white_key(im, tol)
        finally:
            P.PW_TOL = old
        stat["mode"] = "white-key"
        if pw_tol:
            stat["pw_tol"] = pw_tol
        stat["name"] = name

    cut = P.soften_edge(cut, reach)
    if decontam:
        cut = P.decontaminate(cut, decontam)
    cut = P.trim_alpha(cut)
    stat.update(size=list(cut.size), decontam=decontam, reach=reach)
    return cut, stat


def main(argv=None):
    ap = argparse.ArgumentParser(description="人物照批次去背（白键控＋连通域＋衣领检查）")
    ap.add_argument("--src", default=SRC_DIR, help="来源目录（预设为本目录）")
    ap.add_argument("--out", default=OUT_DIR, help="输出目录（预设为 transparent/）")
    ap.add_argument("--tol", type=int, default=8, help="过渡环容差（预设 8）")
    ap.add_argument("--decontam", type=int, default=2, help="轮廓换色半径（预设 2）")
    ap.add_argument("--reach", type=int, default=3, help="轮廓压 alpha 带宽（预设 3）")
    ap.add_argument("--force", action="store_true", help="已存在的成品也重做")
    args = ap.parse_args(argv)

    files = sorted(p for p in (os.path.join(args.src, f)
                               for f in os.listdir(args.src))
                   if p.lower().endswith((".png", ".jpg", ".jpeg")))
    print("来源：%s（%d 张）" % (args.src, len(files)))
    os.makedirs(args.out, exist_ok=True)
    P = load_original()
    manifest_path = os.path.join(args.out, "manifest.json")
    manifest = {}
    if os.path.exists(manifest_path) and not args.force:
        with open(manifest_path, encoding="utf-8") as f:
            manifest = json.load(f)

    for src in files:
        name = os.path.splitext(os.path.basename(src))[0] + ".png"
        dst = os.path.join(args.out, name)
        if os.path.exists(dst) and not args.force:
            print("  [skip] %s" % name)
            continue
        cut, stat = cut_one(src, P, args.tol, args.decontam, args.reach)
        cut.save(dst, "PNG", optimize=True)
        manifest[name] = stat
        print("  [cut] %-20s %4dx%-4d  %-10s 背景%5.1f%%  输出 %s"
              % (name, cut.width, cut.height, stat["mode"], stat["bg_pct"], dst))

    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    print("→ %s（manifest %d 笔）" % (args.out, len(manifest)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
