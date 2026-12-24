# -*- coding: utf-8 -*-
"""build_assets_en.py —— 英文版看板的額外靜態素材（圖例、全國地圖英文圖例）

和 video1948-2004 的 render_board_en.py 同一個原則：
幾何、配色、字體、地圖完全不動，只把「印在圖上的文字」換成英文。

產出（不覆蓋任何中文素材）：
  dist/assets/national/legend_en.png   頁眉圖例（KMT / DPP / TPP / IND）
  dist/assets/national/county_en.png   縣市得票率地圖（英文標題＋圖例）
  dist/assets/national/town_en.png     鄉鎮市區得票率地圖（英文標題＋圖例）

執行：
    python src/tools/build_assets_en.py
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
BOARD = os.path.dirname(os.path.dirname(HERE))
MAP_SRC = os.path.join(os.path.dirname(BOARD), "map")

import national_map as NM           # noqa: E402

SCRIPT_DIR = os.path.join(os.path.dirname(BOARD), "script")
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
import Draw_2026_County_VoteRate_Map as CM   # noqa: E402

SEA = (50, 50, 50)


def _font(size):
    return ImageFont.truetype(NM.font_path(), size)


# 英文版政黨名稱與人名用 Times New Roman（黨名仍只有 KMT／DPP 走混字級規則）
TNR_CANDIDATES = [
    r"C:\Windows\Fonts\timesbd.ttf",
    r"C:\Windows\Fonts\times.ttf",
    "/usr/share/fonts/truetype/msttcorefonts/Times_New_Roman_Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
]


def _en_font(size):
    px = max(1, int(round(size)))
    for p in TNR_CANDIDATES:
        if os.path.exists(p):
            return ImageFont.truetype(p, px)
    return _font(px)


def _is_caps_party(text):
    return str(text).strip() in ("Kuomintang", "Democratic Progressive Party")


def _en_text_width(d, text, size, caps=None):
    if caps is None:
        caps = _is_caps_party(text)
    if not caps:
        return d.textlength(str(text), font=_en_font(size))
    total = 0.0
    for ch in str(text):
        if ch == " ":
            f = _en_font(size * 0.52)
            total += d.textlength(" ", font=f) * 0.9
        else:
            fs = size if (ch.isupper() or ch.isdigit()) else size * 0.52
            total += d.textlength(ch, font=_en_font(fs))
    return total


def _draw_en_line(d, x, y_base, text, size, fill, align="left", caps=None):
    text = str(text)
    if caps is None:
        caps = _is_caps_party(text)
    if not caps:
        f = _en_font(size)
        anchor = {"left": "ls", "center": "ms", "right": "rs"}[align]
        d.text((x, y_base), text, font=f, fill=fill, anchor=anchor)
        return d.textlength(text, font=f)
    w = _en_text_width(d, text, size, True)
    cursor = x - (w / 2 if align == "center" else (w if align == "right" else 0))
    for ch in text:
        if ch == " ":
            f = _en_font(size * 0.52)
            cw = d.textlength(" ", font=f) * 0.9
        else:
            fs = size if (ch.isupper() or ch.isdigit()) else size * 0.52
            f = _en_font(fs)
            d.text((cursor, y_base), ch, font=f, fill=fill, anchor="ls")
            cw = d.textlength(ch, font=f)
        cursor += cw
    return w


# ---------------------------------------------------------------- 頁眉圖例
def build_header_legend():
    """透明底圖例（960×236），和中文 legend.png 同一版型，只換黨名。
    四列：Kuomintang / Democratic Progressive Party / TPP / Independent。"""
    W = int(NM.LEGEND_BOX["w"] * NM.LEGEND_SCALE)
    H = int(NM.LEGEND_BOX["h"] * NM.LEGEND_SCALE)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    white = (255, 255, 255, 255)
    ramps = NM.load_ramps()

    rows = len(NM.LEGEND_PARTIES)
    names = {"中國國民黨": "Kuomintang", "民主進步黨": "Democratic Progressive Party",
             "台灣民眾黨": "TPP", "無黨籍": "Independent"}
    name_w = 340
    avail_label = name_w - 8
    name_size = 12
    for sz in range(26, 11, -1):
        if max(_en_text_width(d, names[p], sz) for p in NM.LEGEND_PARTIES) <= avail_label:
            name_size = sz
            break
    cell = (W - name_w) / float(len(max((ramps[p] for p in NM.LEGEND_PARTIES), key=len)))
    SCALE_H = 40
    widest = max((ramps[p] for p in NM.LEGEND_PARTIES), key=len)
    f_tick = _font(26)
    f_unit = _font(20)
    for j in range(0, len(widest), NM.LEGEND_TICK_STEP):
        pct = widest[j][0]
        x0 = name_w + j * cell
        d.line([x0, SCALE_H - 12, x0, SCALE_H - 3],
               fill=(255, 255, 255, 120), width=2)
        d.text((x0 + 4, SCALE_H - 40), "%d%%" % pct,
               font=f_tick, fill=(255, 255, 255, 205))
    t = "above"
    d.text((W - 4 - d.textlength(t, font=f_unit), SCALE_H - 34), t,
           font=f_unit, fill=(255, 255, 255, 140))

    pitch = (H - SCALE_H) / rows
    for i, party in enumerate(NM.LEGEND_PARTIES):
        top = SCALE_H + i * pitch
        base_y = top + pitch / 2 - 2 + name_size * 0.34
        _draw_en_line(d, 2, base_y, names[party], name_size, white, align="left")
        ry = round(top + 4)
        rh = round(pitch - 9)
        for j, (_, hexv) in enumerate(ramps[party]):
            col = tuple(int(hexv[k:k + 2], 16) for k in (1, 3, 5))
            x0 = round(name_w + j * cell)
            d.rectangle([x0, ry, x0 + round(cell) - 1, ry + rh], fill=col + (255,))

    out = os.path.join(BOARD, "dist", "assets", "national", "legend_en.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    img.save(out, "PNG", optimize=True)
    print("  ✓ legend_en.png  %dx%d  (%d KB)" % (W, H, os.path.getsize(out) // 1024))
    return out


# ---------------------------------------------------------------- 地圖內嵌圖例
PARTIES = [
    ("中國國民黨", "Kuomintang"),
    ("民主進步黨", "Democratic Progressive Party"),
    ("無黨籍及未經政黨推薦", "Independent"),
]
LABEL_LINES = [
    ["Kuomintang"],
    ["Democratic", "Progressive Party"],
    ["Independent"],
]
NAME_LINES_MAX = max(len(x) for x in LABEL_LINES)
LABEL_CAPS = [True, True, False]          # 只有國民黨、民進黨黨名走混字級放大規則


def build_map_legend(title_lines):
    """依 Draw_2026_County_VoteRate_Map.build_legend_img 的版型與配色重畫英文版；
    只把小字（標題／政黨名／刻度）改成英文，色階與色碼直接吃原模組。"""
    pad = CM.LEG_PAD
    n = len(PARTIES)
    n_lv = len(CM.LEVELS)
    stops_all = {k: list(zip(CM.LEVELS, colors))
                 for k, colors in CM.RAMPS.items()}
    scheme_keys = [p for p, _lab in PARTIES]
    scheme_of = {
        "中國國民黨": "中國國民黨",
        "民主進步黨": "民主進步黨",
        "無黨籍及未經政黨推薦": "無黨籍及未經政黨推薦",
    }
    stops_per_party = [stops_all[scheme_of[p]] for p in scheme_keys]

    probe = Image.new("RGBA", (8, 8))
    d = ImageDraw.Draw(probe)

    max_w = 770 if "county" in title_lines[1] else 870
    avail_w = max_w - 2 * pad

    fs = CM.TITLE_FONT_MAX
    while fs > CM.TITLE_FONT_MIN:
        f = CM._font(fs)
        if max(d.textlength(t, font=f) for t in title_lines) <= avail_w:
            break
        fs -= 1
    fs = max(CM.TITLE_FONT_MIN, fs)
    f_title = CM._font(fs)
    title_w = max(d.textlength(t, font=f_title) for t in title_lines)
    lh_t = int(fs * 1.4)
    title_h = 2 * lh_t + 6

    def label_font_size(avail_label):
        sz = CM.NAME_FONT_MAX
        while sz > 12:
            if max(_en_text_width(d, line, sz, LABEL_CAPS[i])
                   for i, lines in enumerate(LABEL_LINES) for line in lines) <= avail_label:
                return sz
            sz -= 1
        return 12

    cell_h = CM.CELL_H_MAX
    for _ in range(4):
        cell_w = cell_h * CM.CELL_RATIO
        col_gap = cell_w * CM.COL_GAP_FRAC
        f_tick_size = max(14, int(cell_h * 0.42))
        f_tick = CM._font(f_tick_size)
        tick_w = max(d.textlength("35% or below", font=f_tick),
                     d.textlength("85% or above", font=f_tick))
        tick_len = max(10, int(cell_h * 0.22))
        axis_w = int(tick_w) + tick_len + 20
        f_name_size = label_font_size(cell_w + col_gap * 0.85)
        lh_name = int(f_name_size * 1.28)
        name_h = NAME_LINES_MAX * lh_name + 4
        cell_h_hi = (1080 - (pad + CM.LEG_BOTTOM_PAD) - title_h
                     - CM.TITLE_GRID_GAP - name_h - CM.NAME_BLOCK_GAP) / n_lv
        cell_h = min(CM.CELL_H_MAX, max(8.0, cell_h_hi))
    cell_w = cell_h * CM.CELL_RATIO

    f_tick_size = max(14, int(cell_h * 0.42))
    f_tick = CM._font(f_tick_size)
    tick_w = max(d.textlength("35% or below", font=f_tick),
                 d.textlength("85% or above", font=f_tick))
    tick_len = max(10, int(cell_h * 0.22))
    axis_w = int(tick_w) + tick_len + 20
    col_gap = cell_w * CM.COL_GAP_FRAC
    content_w = axis_w + n * cell_w + (n - 1) * col_gap
    if content_w > avail_w:
        cell_w = (avail_w - axis_w) / (n + CM.COL_GAP_FRAC * (n - 1))
        cell_h = cell_w / CM.CELL_RATIO
        col_gap = cell_w * CM.COL_GAP_FRAC
        content_w = axis_w + n * cell_w + (n - 1) * col_gap

    f_tick_size = max(14, int(cell_h * 0.42))
    f_tick = CM._font(f_tick_size)
    tick_w = max(d.textlength("35% or below", font=f_tick),
                 d.textlength("85% or above", font=f_tick))
    tick_len = max(10, int(cell_h * 0.22))
    axis_w = int(tick_w) + tick_len + 20

    f_name_size = label_font_size(cell_w + col_gap * 0.85)
    f_name = CM._font(f_name_size)
    lh_name = int(f_name_size * 1.28)
    name_h = NAME_LINES_MAX * lh_name + 4

    box_w = int(min(max_w, max(title_w, content_w))) + 2 * pad
    cols_top = pad + title_h + CM.TITLE_GRID_GAP
    blocks_top = cols_top + name_h + CM.NAME_BLOCK_GAP
    box_h = int(blocks_top + n_lv * cell_h + CM.LEG_BOTTOM_PAD)

    img = Image.new("RGBA", (box_w, box_h), CM.LEG_BG)
    d = ImageDraw.Draw(img)
    x0 = (box_w - content_w) / 2
    x_tick_r = x0 + int(tick_w) + 6
    grid_x0 = x0 + axis_w

    first_v, last_v = CM.LEVELS[0], CM.LEVELS[-2]
    for k in range(1, n_lv + 1):
        v = CM.LEVELS[k - 1]
        is_first, is_last = (k == 1), (k == n_lv)
        if is_first:
            y = blocks_top + k * cell_h
            txt = "%d%% or below" % first_v
        elif is_last:
            y = blocks_top + (n_lv - 1) * cell_h
            txt = "%d%% or above" % last_v
        elif (v - first_v) % CM.TICK_LABEL_STEP == 0 and v < last_v:
            y = blocks_top + k * cell_h
            txt = "%d%%" % v
        else:
            continue
        d.line([x_tick_r + 4, y, x_tick_r + 4 + tick_len, y],
               fill=CM.LEG_INK + (255,), width=2)
        d.text((x_tick_r, y), txt, font=f_tick, fill=CM.LEG_INK + (255,), anchor="rm")

    name_top = blocks_top - CM.NAME_BLOCK_GAP - name_h
    for i, _lab in enumerate(PARTIES):
        x = grid_x0 + i * (cell_w + col_gap)
        cx = x + cell_w / 2
        lines = LABEL_LINES[i]
        block_h = len(lines) * lh_name
        start_y = name_top + (name_h - block_h) / 2 + lh_name / 2
        for li, line in enumerate(lines):
            _draw_en_line(d, cx, start_y + li * lh_name + f_name_size * 0.34,
                          line, f_name_size, CM.LEG_INK + (255,),
                          align="center", caps=LABEL_CAPS[i])
        y_top = blocks_top
        for k, (_pct, hx) in enumerate(stops_per_party[i]):
            d.rectangle([x, y_top + k * cell_h, x + cell_w, y_top + (k + 1) * cell_h],
                        fill=CM.hex2rgb(hx) + (255,))
        d.rectangle([x, y_top, x + cell_w, y_top + n_lv * cell_h],
                    outline=CM.LEG_BORDER, width=2)

    d.rectangle([0, 0, box_w - 1, box_h - 1], outline=CM.LEG_EDGE, width=2)
    d.text((box_w / 2, pad + lh_t * 0.55), title_lines[0],
           font=f_title, fill=CM.TEXT_COLOR, anchor="mm")
    d.text((box_w / 2, pad + lh_t * 1.55), title_lines[1],
           font=f_title, fill=CM.TEXT_COLOR, anchor="mm")
    return img


def patch_map(src_name, dst_name, title_lines):
    """在中文版已裁切、已去背的透明底地圖上，把圖例區換成英文版。
    保留來源圖的透明背景（不再鋪 #323232 灰底）。"""
    src = os.path.join(BOARD, "dist", "assets", "national", src_name)
    bx0, by0, bx1, by1 = CM.LEG_BOX
    img = Image.open(src).convert("RGBA")
    # 原本的中文圖例區塊整個挖成透明，再貼上英文圖例（保留文字/外框的 alpha）
    d = ImageDraw.Draw(img)
    d.rectangle([bx0, by0, bx1 - 1, by1 - 1], fill=(0, 0, 0, 0))
    leg = build_map_legend(title_lines)
    img.alpha_composite(leg, (bx0, by0))
    out = os.path.join(BOARD, "dist", "assets", "national", dst_name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    img.save(out, "PNG", optimize=True)
    print("  ✓ %s  %dx%d  (legend %dx%d @ %d,%d, alpha 透明底)"
          % (dst_name, img.width, img.height, leg.width, leg.height, bx0, by0))


def main():
    print("英文版素材（legend / 全國地圖英文圖例）")
    build_header_legend()
    patch_map("county.png", "county_en.png",
              ["2026 Nine-in-One Elections",
               "Leading candidate's vote share by county/city"])
    patch_map("town.png", "town_en.png",
              ["2026 Nine-in-One Elections",
               "Leading candidate's vote share by township/city"])


if __name__ == "__main__":
    main()