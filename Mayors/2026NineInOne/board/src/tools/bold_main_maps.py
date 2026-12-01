# -*- coding: utf-8 -*-
"""bold_main_maps.py —— 村里主圖依「上板比例」補償線寬（重產 dist/assets/map/<縣>/map.png）。

★ 為什麼要做（見 board/地图线宽缩放报告.md）
  原圖是固定比例尺（1px = 20m）＋固定設計線寬（村里界 1、鄉鎮界 3、外界 5），
  但每場上板比例差很大：花蓮 14%、臺東 12%，嘉義市放大到 157%。
  scale 小的場次，3px 鄉鎮界到 4K 只剩 0.6–0.8 個像素，整張圖糊成一團。
  只補償「被壓縮」的圖，放大圖不動（放大再加粗只會變糊）。

★ 規則（2026-11-29 使用者指定）
  主圖（村里級 map）上板比例 < 40% → **各級界線一律 +3px**（村里界 1→4、
  鄉鎮界 3→6、外界 5→8，單位＝原圖像素）。>= 40% 不動。
  比例口徑與報告相同：scale = layout.json 的 map.drawn.w ÷ map.png 寬。
  只改主圖；輔圖（map2 鄉鎮級）不在這次範圍。

★ 版面幾何不變
  只加粗線、不改畫布尺寸，所以 map.png 的寬高不變 → contain 貼圖的
  drawn 矩形不變、排位不動；但 alpha 的墨跡框會往外長 1.5px，
  重跑 render 後 layout.json 的 measurement 可能差 1px 以內，屬正常。

執行：
    python src/tools/bold_main_maps.py            # 依比例自動判斷（<40% 加 3px）
    python src/tools/bold_main_maps.py --dry-run   # 只印表，不動素材
    python src/tools/bold_main_maps.py 彰化縣       # 只做指定縣市（仍須 <40%）
    python src/tools/bold_main_maps.py --px 0      # 還原（重建無加粗版）

    # 之後照流程重出：
    node src/tools/render_boards.mjs --boards <ids...> --scales 1.5 --report
    python src/tools/compose_board_photos.py <ids...>
"""
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_assets as BA
import county_map as CM

BOARD = CM.ROOT
BOARDS_DIR = os.path.join(BOARD, "dist", "boards")
ASSETS_MAP = os.path.join(BOARD, "dist", "assets", "map")

SCALE_LIMIT = 0.40        # 上板比例低於此值才補償
BOLD_PX = 3.0             # 各級界線統一加粗量（原圖像素）


def load_board(board_id):
    with open(os.path.join(BOARDS_DIR, board_id, "board.js"), encoding="utf-8") as f:
        s = f.read()
    return json.loads(s[s.index("{"): s.rindex("}") + 1])


def draw_scale(board_id, county):
    """上板比例 = layout.json 的 map.drawn.w ÷ map.png 寬（口徑同報告）。"""
    lay_p = os.path.join(BOARDS_DIR, board_id, "layout.json")
    png_p = os.path.join(ASSETS_MAP, county, "map.png")
    if not (os.path.isfile(lay_p) and os.path.isfile(png_p)):
        return None
    with open(lay_p, encoding="utf-8") as f:
        lay = json.load(f)
    drawn = ((lay.get("map") or {}).get("drawn") or {})
    w = drawn.get("w")
    if not w:
        return None
    with Image.open(png_p) as im:
        return w / float(im.size[0])


def line_stats(county):
    """白線像素數／占比（粗估加粗前後的差異）。"""
    p = os.path.join(ASSETS_MAP, county, "map.png")
    if not os.path.isfile(p):
        return None
    a = np.array(Image.open(p).convert("RGBA"))
    white = (a[..., 0] >= 250) & (a[..., 1] >= 250) & (a[..., 2] >= 250) & (a[..., 3] > 200)
    ink = a[..., 3] > 8
    return int(white.sum()), float(white.sum()) / max(1, int(ink.sum()))


def main(argv):
    dry = "--dry-run" in argv
    px = BOLD_PX
    only = [a for a in argv[1:] if not a.startswith("-")]
    if "--px" in argv:
        px = float(argv[argv.index("--px") + 1])
        only = [a for a in only if a != str(px) and not a.replace('.', '').isdigit()]

    rows, todo = [], []
    for d in sorted(os.listdir(BOARDS_DIR)):
        if d.endswith("-nomap"):
            continue
        if not os.path.isfile(os.path.join(BOARDS_DIR, d, "board.js")):
            continue
        try:
            board = load_board(d)
        except Exception:                                        # noqa: BLE001
            continue
        meta = board.get("meta") or {}
        county = meta.get("county") or d
        if not os.path.isdir(os.path.join(ASSETS_MAP, county)):
            continue                                             # 全國這類沒有分縣素材
        sc = draw_scale(d, county)
        if sc is None:
            continue
        hit = sc < SCALE_LIMIT and (not only or county in only or d in only)
        rows.append((sc, county, d, hit))
        if hit:
            todo.append((county, d))

    rows.sort()
    print("上板比例（村里主圖）  縣市        場次              處理")
    print("-" * 78)
    for sc, county, d, hit in rows:
        mark = ("加粗 %gpx" % px) if (hit and px) else ("不動" if not hit else "還原")
        print("  %6.1f%%  %-8s  %-16s  %s" % (sc * 100, county, d, mark))

    if not todo:
        print("\n沒有任何場次需要處理。")
        return 0
    if dry:
        print("\n--dry-run：不動素材（以上共 %d 場會處理）" % len(todo))
        return 0

    print("\n開始重產主圖（%d 場，各級界線 %+gpx）：" % (len(todo), px))
    for county, d in todo:
        before = line_stats(county)
        BA.build_map(county, bold_px=px)
        after = line_stats(county)
        if before and after:
            print("     白線像素 %d → %d（+%.0f%%），占墨跡 %.1f%% → %.1f%%"
                  % (before[0], after[0], (after[0] / max(1, before[0]) - 1) * 100,
                     before[1] * 100, after[1] * 100))

    ids = " ".join(d for _, d in todo)
    print("\n下一步：\n  node src/tools/render_boards.mjs --boards %s --scales 1.5 --report"
          "\n  python src/tools/compose_board_photos.py %s" % (ids, ids))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
