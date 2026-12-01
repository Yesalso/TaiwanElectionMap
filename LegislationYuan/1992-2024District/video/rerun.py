# -*- coding: utf-8 -*-
"""
rerun.py — 一鍵重跑某幾屆的「地圖素材 → 看板」

為什麼要有這支：改地圖源（map/ 或 2008-2024/map/）之後，要動的其實只有
兩步 —— 重建 assets/tw{y}_*.png、再渲染看板。這兩步常一起做，且很容易
忘了先重建素材就直接渲染（看板就會用舊圖）。這裡把它們綁成一個指令。

用法（在 LegislationYuan/1992-2024District 目錄下）：

    python video/rerun.py 2012 2016                # 素材全重建 + 中英看板
    python video/rerun.py 2012 --roles district    # 只重建選區級（主圖 1）
    python video/rerun.py 2016 --no-en             # 只出中文看板
    python video/rerun.py 2012 --dry               # 只印會做什麼，不動檔案
    python video/rerun.py 2012 --scale 1.5         # 3840×2160 出圖

對應的兩支底層腳本（想單獨跑也可以）：
    python video/build_map_assets.py --years 2012 2016 --roles district
    python video/render_board.py --year 2012        # 中文
    python video/render_board_en.py --year 2012     # 英文
"""

import argparse
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import build_map_assets as BMA  # noqa: E402

DIST = os.path.join(HERE, "dist")
DIST_EN = os.path.join(DIST, "dist_EN")


def run(cmd, dry):
    print("  $", " ".join(cmd[1:]), flush=True)
    if dry:
        return
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    t0 = time.time()
    subprocess.run(cmd, cwd=HERE, env=env, check=True)
    print(f"    → {time.time() - t0:.1f}s", flush=True)


def main():
    ap = argparse.ArgumentParser(description="重跑指定屆別的地圖素材與看板")
    ap.add_argument("years", nargs="+", type=int, help="例：2012 2016")
    ap.add_argument("--roles", nargs="+", choices=BMA.ROLE_KEYS, default=None,
                    help="只重建這幾張圖（預設四張全做）")
    ap.add_argument("--no-en", action="store_true", help="不出英文看板")
    ap.add_argument("--scale", type=float, default=1.0, help="1.0 → 2560×1440")
    ap.add_argument("--dry", action="store_true", help="只列印，不執行")
    a = ap.parse_args()

    bad = [y for y in a.years if y not in BMA.YEARS]
    if bad:
        raise SystemExit(f"不支援的屆別 {bad}，可用：{list(BMA.YEARS)}")

    jobs = BMA.select_jobs(a.years, a.roles)
    print(f"■ 素材 {len(jobs)} 張（{', '.join(map(str, a.years))}）", flush=True)
    for src, dst, role in jobs:
        if not os.path.exists(src):
            raise SystemExit(f"缺源圖：{src}")
        if a.dry:
            print(f"  [dry] {role}：{os.path.basename(src)} → {dst}")
        else:
            BMA.build(src, dst, role)

    for y in a.years:
        print(f"■ 看板 {y}", flush=True)
        run([sys.executable, "render_board.py", "--year", str(y),
             "--scale", str(a.scale)], a.dry)
        if not a.no_en:
            run([sys.executable, "render_board_en.py", "--year", str(y),
                 "--scale", str(a.scale)], a.dry)

    if a.dry:
        return
    print("■ 成品", flush=True)
    for y in a.years:
        paths = [os.path.join(DIST, f"{y}_立法院看板_2560x1440.png")]
        if not a.no_en:
            paths.append(os.path.join(DIST_EN, f"{y}_LegislativeYuan_2560x1440.png"))
        for p in paths:
            if os.path.exists(p):
                print(f"  {os.path.basename(p):42s} {os.path.getsize(p)/1024:8.0f} KB  "
                      f"{time.strftime('%H:%M:%S', time.localtime(os.path.getmtime(p)))}")


if __name__ == "__main__":
    main()
