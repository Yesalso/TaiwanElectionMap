# -*- coding: utf-8 -*-
"""擦除填色區塊內部的細線，保留不同顏色區塊之間的交界線。

作法（先標記交界線，再用油漆桶填掉區塊內部線條）:
  1. 掃描全圖顏色，以 3x3 侵蝕自動判斷「大面積色塊」(填色區與背景)。
  2. 計算每個像素最近的色塊顏色 (Voronoi)，作為油漆桶的歸屬依據。
  3. 標記交界線：若某個線條像素的 8 鄰域內出現兩種以上不同色塊顏色，
     代表它位於兩種顏色的交界，將它標記為保護區 (不參與填色)。
  4. 油漆桶：從每個填色區塊的像素出發，沿著未被標記的線條像素填充，
     且只填入「最近色塊顏色 = 自己」的線條像素，避免越界滲透。
  5. 最後把被標記的交界線塗成指定顏色（預設 #000000 黑色），但下列線條
     一律保留原本顏色：
       - 海岸線（填色區塊與白色/海洋的交界）
       - 原色為 #0000FF（海岸線）、#E2121D（省界線）的線條
       - 不與填色區塊相鄰的線條（例如其他國家海岸線、國界）
     可用 --keep-colors 追加要保留的線條顏色，或 --no-keep-coastline 關閉
     海岸線保留。
  6. 接點修補：縣界線（淺褐）與省界線／海岸線相接的接點像素，原色是淺褐，
     直接塗黑會在紅／藍線中間留下孤立黑點。程式會把緊鄰保留線（距離
     <= --line-repair，預設 1.5 px）的待塗黑像素改成最近的保留線顏色，
     讓省界線與海岸線保持連續。
  7. 所有填色區塊（選區）最後統一改成 fill_color（預設 #FFFFFF 白色），
     可用 --fill-color 指定其他顏色，或 --fill-color keep 保留原本配色。

這樣：
  - 色塊內部的縣界線、河流線、以及邊界附近的殘留雜點都會被填掉；
  - 不同顏色區塊之間的交界線會保留，非海岸線／非省界者塗成黑色；
  - 海岸線、#0000FF、#E2121D 省界線維持原本顏色，接點不會出現黑點；
  - 所有選區都變成白色（或指定色），只留下邊界線；
  - 兩塊同色相鄰區塊中間的線會被填掉並合併。

用法:
    python erase_region_lines.py 輸入.png 輸出.png
    python erase_region_lines.py 輸入.png 輸出.png --fill-color FFFFFF
    python erase_region_lines.py 輸入.png 輸出.png --fill-color keep
    python erase_region_lines.py 輸入.png 輸出.png --boundary-color FF0000
    python erase_region_lines.py 輸入.png 輸出.png --boundary-color keep
    python erase_region_lines.py 輸入.png 輸出.png --keep-colors 0000FF,E2121D,FF00FF
    python erase_region_lines.py 輸入.png 輸出.png --line-repair 2
    python erase_region_lines.py 輸入.png 輸出.png --no-keep-coastline

依賴: numpy、Pillow、scipy
"""
import argparse

import numpy as np
from PIL import Image
from scipy import ndimage

DEFAULT_BACKGROUND = ("FFFFFF", "99CCFF")
DEFAULT_KEEP_COLORS = ("0000FF", "E2121D")
NEIGHBORHOOD = np.ones((3, 3), dtype=bool)


def parse_hex(text):
    text = text.strip().lstrip("#")
    if len(text) != 6:
        raise argparse.ArgumentTypeError("顏色需為 RRGGBB 格式: %s" % text)
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


def find_region_colors(rgb, min_area=100):
    """回傳 (colors, inverse, region_indices)。

    以 3x3 侵蝕後最大連通面積判斷是否為大面積色塊；
    侵蝕後消失的顏色 (細線) 不會列入 region_indices。
    """
    h, w, _ = rgb.shape
    flat = rgb.reshape(-1, 3)
    colors, inverse = np.unique(flat, axis=0, return_inverse=True)
    inverse = inverse.reshape(h, w)

    region = []
    for i in range(len(colors)):
        mask = inverse == i
        if mask.sum() < min_area:
            continue
        eroded = ndimage.binary_erosion(mask, structure=NEIGHBORHOOD)
        if not eroded.any():
            continue
        labels, _ = ndimage.label(eroded, structure=NEIGHBORHOOD)
        sizes = np.bincount(labels.ravel())[1:]
        if sizes.max() >= min_area:
            region.append(i)
    return colors, inverse, region


def mark_boundaries(inverse, region):
    """標記不同色塊顏色之間的交界線像素。

    線條像素若在 8 鄰域內接觸到兩種以上不同色塊顏色，即視為交界線。
    回傳 (protect_mask, nearest_region_label)。
    """
    h, w = inverse.shape
    region_mask = np.isin(inverse, region)

    # 每個像素最近的色塊顏色（線條像素也能取得所屬顏色，供油漆桶使用）
    _, (iy, ix) = ndimage.distance_transform_edt(
        ~region_mask, return_indices=True)
    label = inverse[iy, ix]

    # 統計 8 鄰域內出現幾種不同色塊顏色
    near_count = np.zeros((h, w), dtype=np.uint8)
    for i in region:
        near_count += ndimage.binary_dilation(inverse == i, structure=NEIGHBORHOOD)

    protect = (~region_mask) & (near_count >= 2)
    return protect, label


def erase_internal_lines(rgb, background, min_area=100, boundary_color=(0, 0, 0),
                         keep_colors=((0, 0, 255), (0xE2, 0x12, 0x1D)),
                         keep_coastline=True, line_repair=1.5,
                         fill_color=(255, 255, 255)):
    h, w, _ = rgb.shape
    colors, inverse, region = find_region_colors(rgb, min_area=min_area)
    region = np.asarray(region, dtype=np.intp)

    bg_set = set(background)
    region_mask = np.isin(inverse, region)
    protect, label = mark_boundaries(inverse, region)

    fill_flags = np.array(
        [tuple(int(v) for v in colors[i]) not in bg_set for i in region],
        dtype=bool,
    )
    fillable = (~region_mask) & (~protect)

    # 與填色區塊相鄰、與背景（白色／海洋）相鄰的交界線
    near_fill = np.zeros((h, w), dtype=bool)
    near_bg = np.zeros((h, w), dtype=bool)
    for i in region[fill_flags]:
        near_fill |= ndimage.binary_dilation(inverse == i, structure=NEIGHBORHOOD)
    for i in region[~fill_flags]:
        near_bg |= ndimage.binary_dilation(inverse == i, structure=NEIGHBORHOOD)

    # 油漆桶：只填充未被標記、且最近色塊顏色為該填色的線條像素
    out = rgb.copy()
    painted = 0
    paint_color = (None if fill_color is None
                   else np.asarray(fill_color, dtype=np.uint8))
    for k, i in enumerate(region):
        if not fill_flags[k]:
            continue
        seed = inverse == i
        allowed = fillable & (label == i)
        component = ndimage.binary_propagation(
            seed, mask=(seed | allowed), structure=NEIGHBORHOOD)
        paint = component & fillable
        out[paint] = colors[i] if paint_color is None else paint_color
        painted += int(paint.sum())

    # 把所有填色區塊（選區）統一改成 fill_color（預設白色）
    if paint_color is not None:
        for i in region[fill_flags]:
            out[inverse == i] = paint_color

    # 指定要保留原色的交界線：
    #   - 海岸線（同時鄰接填色區塊與背景）
    #   - 原色為 keep_colors（預設 #0000FF 海岸線、#E2121D 省界線）的像素
    keep_any = np.zeros((h, w), dtype=bool)
    for color in keep_colors:
        keep_any |= np.all(rgb == np.asarray(color, dtype=np.uint8), axis=2)
    if keep_coastline:
        keep_any |= near_fill & near_bg
    keep = keep_any & protect
    # 修補接點時使用的基準：原始圖上的省界線／海岸線像素（不受 protect 限制，
    # 因為較粗的線外側像素可能被油漆桶蓋掉，但仍應作為接點的參考顏色）
    anchor = keep_any & (~region_mask)

    # 其餘與填色區塊相鄰的交界線才塗成指定顏色；
    # 不鄰接填色區塊的線（例如其他國家海岸線）一律保留原色。
    recolor = np.zeros((h, w), dtype=bool)
    repaired = 0
    if boundary_color is not None:
        recolor = protect & near_fill & (~keep)
        # 修補接點：縣界線與省界線／海岸線相接處，接點像素原色是淺褐色，
        # 若不處理就會在紅/藍線中間留下孤立的黑點。這裡把這些緊鄰保留線
        # 的像素改用最近的保留線顏色，讓省界線、海岸線保持連續。
        if line_repair > 0 and anchor.any():
            dist, (iy, ix) = ndimage.distance_transform_edt(
                ~anchor, return_indices=True)
            patch = recolor & (dist <= line_repair)
            out[patch] = rgb[iy[patch], ix[patch]]
            repaired = int(patch.sum())
            recolor &= ~patch
        out[recolor] = np.asarray(boundary_color, dtype=np.uint8)

    stats = {
        "colors": len(colors),
        "region_colors": len(region),
        "boundary_pixels": int(protect.sum()),
        "erased_pixels": painted,
        "recolored_pixels": int(recolor.sum()),
        "repaired_pixels": repaired,
        "kept_pixels": int((protect & ~recolor).sum()),
        "fill_color": ("keep" if paint_color is None
                       else "#%02X%02X%02X" % tuple(int(v) for v in paint_color)),
    }
    return out, stats


def main():
    parser = argparse.ArgumentParser(
        description="擦除填色區塊內部的細線，保留不同顏色區塊之間的交界線。")
    parser.add_argument("src", help="輸入 PNG 路徑")
    parser.add_argument("dst", nargs="?", help="輸出 PNG 路徑 (預設: 原檔名_clean.png)")
    parser.add_argument("--background", default=",".join(DEFAULT_BACKGROUND),
                        help="背景色，以逗號分隔 (預設 FFFFFF,99CCFF)")
    parser.add_argument("--boundary-color", default="000000",
                        help="交界線顏色 (RRGGBB，預設 000000 黑色；keep 保留原色)")
    parser.add_argument("--keep-colors", default=",".join(DEFAULT_KEEP_COLORS),
                        help="一律保留原色的線條顏色，逗號分隔 (預設 %s)"
                             % ",".join(DEFAULT_KEEP_COLORS))
    parser.add_argument("--keep-coastline", action=argparse.BooleanOptionalAction,
                        default=True,
                        help="海岸線（填色區塊與白色/海洋的交界）保留原色 (預設開啟)")
    parser.add_argument("--line-repair", type=float, default=1.5,
                        help="接點修補半徑：緊鄰保留線的黑點改用該線顏色，"
                             "0 表示關閉 (預設 1.5)")
    parser.add_argument("--fill-color", default="FFFFFF",
                        help="把所有填色區塊（選區）統一改成此顏色 "
                             "(RRGGBB，預設 FFFFFF 白色；keep 保留原色)")
    parser.add_argument("--min-area", type=int, default=100,
                        help="色塊最小面積門檻 (預設 100)")
    args = parser.parse_args()

    background = [parse_hex(t) for t in args.background.split(",") if t.strip()]
    keep_colors = [parse_hex(t) for t in args.keep_colors.split(",") if t.strip()]
    boundary_color = None
    if args.boundary_color.strip().lower() not in ("", "none", "keep"):
        boundary_color = parse_hex(args.boundary_color)
    fill_color = None
    if args.fill_color.strip().lower() not in ("", "none", "keep"):
        fill_color = parse_hex(args.fill_color)
    src = args.src
    dst = args.dst
    if not dst:
        root, dot, _ = src.rpartition(".")
        dst = (root or src) + "_clean" + (dot or "")

    rgb = np.array(Image.open(src).convert("RGB"))
    out, stats = erase_internal_lines(
        rgb, background, min_area=args.min_area,
        boundary_color=boundary_color, keep_colors=keep_colors,
        keep_coastline=args.keep_coastline, line_repair=args.line_repair,
        fill_color=fill_color)
    Image.fromarray(out).save(dst, optimize=True)
    print("完成: %s" % dst)
    print("顏色數 %(colors)d、色塊數 %(region_colors)d、"
          "交界線像素 %(boundary_pixels)d" % stats)
    print("擦除像素 %(erased_pixels)d、塗色 %(recolored_pixels)d、"
          "接點修補 %(repaired_pixels)d、保留原色 %(kept_pixels)d" % stats)
    print("填色統一為 %(fill_color)s" % stats)


if __name__ == "__main__":
    main()
