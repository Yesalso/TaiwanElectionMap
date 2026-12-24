# -*- coding: utf-8 -*-
"""build_assets.py —— 2026 九合一縣市長看板素材去背管線。

★ 唯一落點：board/dist/assets/

   原始素材                              成品
   ----------------------------------    ---------------------------------
   map/<縣>_村里級.png                   dist/assets/map/<縣>/map.png   （村里級主圖）
   map/<縣>_鄉鎮級.png                   dist/assets/map/<縣>/map2.png  （鄉鎮級右欄圖）
   map/zoom/<縣>_<區域>_村里級.png        dist/assets/map/<縣>/map3.png  （放大圖，不進版面）
   Video/assets/share/徽章/<檔名>.png     dist/assets/share/<縣>.png      （縣徽）
   Video/assets/share/<分組圖>.png        dist/assets/bg/<key>.png        （背景照）

★ 2026-11-29：地圖已改吃自己的 2026 圖（county_map.MAP_SOURCE = 'own'）：
  主圖＝map/village 的村里級得票圖，輔圖＝map/town 的鄉鎮級得票圖
  （SHOW_AUX_MAP = True 時才產 map2.png）。

三種處理（與 2022 版完全相同）：
  * 地圖（map / map2）：白底轉透明 **且** 純黑界線轉白線 —— 看板底色是深色，
    黑界線看不見，轉白才浮得出來。
  * 放大圖（map3，2026-11-29）：同上，另外先把黑界線加粗（每側 +1px，
    村界 1px→3px），只產素材、版面不引用。
  * 縣徽：白底轉透明（threshold 12）。
  * 背景照：原樣複製（同組縣市共用一張，只存 dist/assets/bg/<key>.png）。

執行：
    python src/tools/build_assets.py                 # 全部 22 縣市
    python src/tools/build_assets.py 臺北市           # 只做臺北市
    python src/tools/build_assets.py --bg            # 只補背景照
"""
import io
import os
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import county_map as CM

BOARD = CM.ROOT                                  # board/
OUT_ROOT = os.path.join(BOARD, "dist", "assets")

MAP_WHITE_THRESHOLD = 12                          # 白底容差（>= 243 算白）


def white_to_transparent_black_to_white_img(img, threshold=MAP_WHITE_THRESHOLD):
    """白底轉透明＋純黑界線轉白（地圖用，記憶體內處理）。

    回傳 (白底 px 數, 黑界 px 數, 處理後的 RGBA)。
    """
    data = np.array(img)
    r, g, b, a = data[..., 0], data[..., 1], data[..., 2], data[..., 3]
    limit = 255 - threshold
    white_mask = (r >= limit) & (g >= limit) & (b >= limit)
    black_mask = (r == 0) & (g == 0) & (b == 0) & (a > 0)
    data[..., 0] = np.where(black_mask, 255, r)
    data[..., 1] = np.where(black_mask, 255, g)
    data[..., 2] = np.where(black_mask, 255, b)
    data[..., 3] = np.where(white_mask, 0, a)
    return (int(white_mask.sum()), int(black_mask.sum()),
            Image.fromarray(data, mode="RGBA"))


def white_to_transparent_black_to_white(src, dst, threshold=MAP_WHITE_THRESHOLD):
    """白底轉透明，同時把純黑界線轉白線（地圖用，檔案版）。"""
    wt, bk, img = white_to_transparent_black_to_white_img(
        Image.open(src).convert("RGBA"), threshold)
    img.save(dst, "PNG", optimize=True)
    return wt, bk


# ---------------------------------------------------------------- 連江主圖 L 形框
# ★ 2026-11-29（使用者手繪稿）：連江島群按真實位置分布——東引在東北角、
#   南竿／北竿在中左、莒光在左下，中間與右下是大片空海。主圖外框照手繪稿
#   走「大矩形＋左下窄欄」的 L 形（欄右緣約 30% 畫布寬、缺口上緣約 66% 畫布高，
#   分別落在南竿叢集之下、莒光叢集之上），右下缺口的空海整塊裁成透明——
#   輔圖（map2）就放在這塊缺口裡（＝主圖下方，排位見 map_manual.json）。
#   框線＝白實線（與輔圖的白虛線框同一套視覺）；只處理主圖 map.png。
LJ_FRAME_COUNTY = "連江縣"
LJ_Y_SPLIT_FRAC = 0.40      # 缺口上緣（畫布高比例）。0.657→0.50→0.40 逐步上移；
                            # 東引底僅 12.4%，南竿／北竿都在左欄（x<30%）內，
                            # 右臂下緣上移到 40% 不裁到任何墨跡
LJ_X_COL_FRAC = 0.30        # 左下欄右緣（畫布寬比例；莒光右緣僅 13.8%）
LJ_MARGIN = 36              # 框線向外擴的畫布留白（原圖 px）
LJ_LINE = 7                 # 框線寬（原圖 px；上板 ×0.46 ≈ 3.2 設計 px）


def apply_lienjiang_main_frame(img, county):
    """連江縣主圖專用：L 形白框 ＋ 右下缺口裁透明；其他縣市原樣返回。"""
    if county != LJ_FRAME_COUNTY:
        return img
    w, h = img.size
    rgb = np.asarray(img.convert("RGB")).copy()
    alpha = np.asarray(img.getchannel("A")).copy()
    y_split = int(h * LJ_Y_SPLIT_FRAC)
    x_col = int(w * LJ_X_COL_FRAC)
    ink = alpha > 16
    lost = int(ink[y_split:, x_col:].sum())
    if lost:
        print("  ⚠️ L形缺口內有 %d px 墨跡被裁掉（請檢查 Y_SPLIT/X_COL）" % lost)
    alpha[y_split:, x_col:] = 0                       # 右下缺口 → 透明
    m, lw = LJ_MARGIN, LJ_LINE
    W, H = w + 2 * m, h + 2 * m
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(Image.fromarray(np.dstack([rgb, alpha]), "RGBA"), (m, m))
    d = ImageDraw.Draw(out)
    # L 形閉合路徑：缺口右上角 → 沿大矩形（右緣→上緣→左緣）→ 左下欄（下緣→欄右緣）
    pts = [(m + x_col, m + y_split), (m + w, m + y_split), (m + w, m),
           (m, m), (m, m + h), (m + x_col, m + h),
           (m + x_col, m + y_split)]
    d.line(pts, fill=(255, 255, 255, 255), width=lw, joint="curve")
    print("  ✓ L形主圖框：缺口上緣 y=%d（%.1f%%）、欄右緣 x=%d（%.1f%%）、"
          "畫布 %d×%d" % (y_split, LJ_Y_SPLIT_FRAC * 100, x_col,
                          LJ_X_COL_FRAC * 100, W, H))
    return out


def build_map(county, bold_px=0):
    """主圖（村里級；連江縣另加 L 形框）＋ 輔圖（鄉鎮級，SHOW_AUX_MAP 時）。

    bold_px > 0 時，先把主圖的黑界線整體加粗 bold_px（原圖像素，各級線同一增量）
    —— 給「上板比例太小、線被壓到看不見」的縣市用，判斷在 bold_main_maps.py。
    """
    os.makedirs(os.path.join(OUT_ROOT, "map", county), exist_ok=True)
    level = CM.MAIN_MAP_LEVEL
    src = CM.map_source(county, level)
    dst = os.path.join(OUT_ROOT, "map", county, "map.png")
    if not os.path.isfile(src):
        print("  [缺] %s" % src)
        return
    src_img = Image.open(src).convert("RGBA")
    if bold_px:
        src_img = bold_black_lines_px(src_img, bold_px)
    wt, bk, img = white_to_transparent_black_to_white_img(src_img)
    img = apply_lienjiang_main_frame(img, county)
    img.save(dst, "PNG", optimize=True)
    print("  ✓ %s/map（%s）  白底 %d px 轉透明、黑界 %d px 轉白%s"
          % (county, level, wt, bk,
             ("、界線 +%gpx/條" % bold_px) if bold_px else ""))

    if not CM.SHOW_AUX_MAP:
        return
    aux = "town" if level == "village" else "village"
    src2 = CM.map_source(county, aux)
    dst2 = os.path.join(OUT_ROOT, "map", county, "map2.png")
    if not os.path.isfile(src2):
        print("  [缺] %s" % src2)
        return
    wt2, bk2, img2 = white_to_transparent_black_to_white_img(
        Image.open(src2).convert("RGBA"))
    img2.save(dst2, "PNG", optimize=True)
    print("  ✓ %s/map2（%s）  白底 %d px 轉透明、黑界 %d px 轉白"
          % (county, aux, wt2, bk2))


def white_to_transparent(src, dst, threshold=MAP_WHITE_THRESHOLD):
    """白底轉透明（縣徽用）。"""
    img = Image.open(src).convert("RGBA")
    data = np.array(img)
    r, g, b, a = data[..., 0], data[..., 1], data[..., 2], data[..., 3]
    limit = 255 - threshold
    white_mask = (r >= limit) & (g >= limit) & (b >= limit)
    data[..., 3] = np.where(white_mask, 0, a)
    Image.fromarray(data, mode="RGBA").save(dst, "PNG", optimize=True)
    return white_mask.sum()


def bold_black_lines(img, r):
    """黑界線每側加粗 r px（PIL MaxFilter 方形膨脹），回傳新 Image。

    原圖的黑線 mask 膨脹後整條塗回純黑，相當於線寬 +2r px；
    填色與白底不動，後續再交給 white_to_transparent_black_to_white 去背。
    """
    data = np.array(img.convert("RGBA"))
    rr, gg, bb, aa = data[..., 0], data[..., 1], data[..., 2], data[..., 3]
    black = (rr == 0) & (gg == 0) & (bb == 0) & (aa > 0)
    mask = Image.fromarray((black * 255).astype(np.uint8), "L")
    mask = mask.filter(ImageFilter.MaxFilter(2 * r + 1))
    bold = np.array(mask) > 0
    data[..., 0] = np.where(bold, 0, rr)
    data[..., 1] = np.where(bold, 0, gg)
    data[..., 2] = np.where(bold, 0, bb)
    data[..., 3] = np.where(bold, 255, aa)
    return Image.fromarray(data, mode="RGBA")


def bold_black_lines_px(img, px):
    """黑界線**整條加粗 px**（原圖像素，可為小數；兩側各長 px/2）。

    ★ 2026-11-29（村里主圖依上板比例補償線寬）：`bold_black_lines()` 走的是
      PIL MaxFilter —— 只能整數半徑、而且是**方形**足跡（斜角會多長一截）。
      「各級線統一 +3px」＝每側 1.5px，整數做不到，所以改用歐氏距離場：
      對非黑像素算「到最近黑線的距離」，距離 ≤ px/2 的一律塗黑 →
      膨脹量精確、等距（斜角不會變胖），線寬正好 +px。
      村里界 1→4、鄉鎮界 3→6、外界 5→8（px，原圖座標）。
    """
    from scipy import ndimage                       # 只有這支需要 scipy

    data = np.array(img.convert("RGBA"))
    rr, gg, bb, aa = data[..., 0], data[..., 1], data[..., 2], data[..., 3]
    black = (rr == 0) & (gg == 0) & (bb == 0) & (aa > 0)
    if not black.any():
        return Image.fromarray(data, mode="RGBA")
    dist = ndimage.distance_transform_edt(~black)
    grow = (~black) & (dist <= px / 2.0)
    bold = black | grow
    data[..., 0] = np.where(bold, 0, rr)
    data[..., 1] = np.where(bold, 0, gg)
    data[..., 2] = np.where(bold, 0, bb)
    data[..., 3] = np.where(bold, 255, aa)
    return Image.fromarray(data, mode="RGBA")


def build_zoom_map3(county):
    """放大圖（map/zoom，如高雄市市區 12 區村里級）→ map3.png。

    處理與主圖/輔圖相同：界線加粗（ZOOM_MAP3_BOLD px/側）＋白底轉透明＋
    黑界轉白。只產素材檔 dist/assets/map/<縣>/map3.png，**版面不引用**
    （meta.json / layout.json 都沒有 map3，要不要上板之後再決定）。
    """
    src = CM.ZOOM_MAP3.get(county)
    if not src or not os.path.isfile(src):
        return
    os.makedirs(os.path.join(OUT_ROOT, "map", county), exist_ok=True)
    dst = os.path.join(OUT_ROOT, "map", county, "map3.png")

    img = Image.open(src)
    bold_px = getattr(CM, "ZOOM_MAP3_BOLD", 1)
    if bold_px > 0:
        img = bold_black_lines(img, bold_px)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    wt, bk = white_to_transparent_black_to_white(buf, dst)
    with Image.open(dst) as done:
        size = done.size
    print("  ✓ %s/map3（放大圖 %s，界線每側 +%dpx）  白底 %d px 轉透明、"
          "黑界 %d px 轉白  %d×%d"
          % (county, os.path.basename(src), bold_px, wt, bk, size[0], size[1]))


def build_seal(county):
    """縣徽（白底轉透明）。"""
    os.makedirs(os.path.join(OUT_ROOT, "share"), exist_ok=True)
    src = CM.seal_source(county)
    dst = os.path.join(OUT_ROOT, "share", "%s.png" % county)
    if not os.path.isfile(src):
        print("  [缺] %s" % src)
        return
    wt = white_to_transparent(src, dst)
    print("  ✓ 縣徽 %s  白底 %d px 轉透明" % (county, wt))


def build_bg(county, done=None):
    """背景照：原樣複製到 dist/assets/bg/<key>.png（同組只做一次）。"""
    key = CM.bg_key(county)
    if done is not None and key in done:
        return
    os.makedirs(os.path.join(OUT_ROOT, "bg"), exist_ok=True)
    src = CM.bg_source(county)
    dst = os.path.join(OUT_ROOT, "bg", "%s.png" % key)
    if not os.path.isfile(src):
        print("  [缺] %s" % src)
        return
    shutil.copyfile(src, dst)
    if done is not None:
        done.add(key)
    print("  ✓ 背景 %s → bg/%s.png  %s  %d KB"
          % (os.path.basename(src), key, Image.open(dst).size,
             os.path.getsize(dst) // 1024))


def build_photo_fallback():
    """低得票率候選人的圖片框占位圖：原樣複製到 dist/assets/share/low_pct.png。

    排名 ≥ 3 且得票率 < 3% 的候選人，圖片框改畫這張（灰階人形剪影）。
    判斷式在 election-model.js 的 usesLowPctPhoto()。
    """
    os.makedirs(os.path.join(OUT_ROOT, "share"), exist_ok=True)
    src = CM.PHOTO_LOW_PCT
    dst = os.path.join(OUT_ROOT, "share", "low_pct.png")
    if not os.path.isfile(src):
        print("  [缺] %s" % src)
        return
    shutil.copyfile(src, dst)
    print("  ✓ 占位頭像 %s → share/low_pct.png  %s  %d KB"
          % (os.path.basename(src), Image.open(dst).size,
             os.path.getsize(dst) // 1024))


def build_county_legends():
    """縣市看板用的小圖例（4 黨得票率色階）：直式 / 橫式各一張。

    直接讀 national_map.load_ramps()（＝ Precident/color.txt 的同一組色階），
    所以縣市地圖的填色與圖例是同一套顏色。透明底、白字，貼在深色底上直接可讀。
    """
    import national_map as NM
    from PIL import ImageDraw, ImageFont

    ramps = NM.load_ramps()
    parties = NM.LEGEND_PARTIES
    font_path = NM.font_path()
    os.makedirs(os.path.join(OUT_ROOT, "share"), exist_ok=True)

    def draw(w, h, name_w, font_size, out_path):
        S = 2                                    # 2× 繪製，contain 回設計尺寸仍清楚
        W, H = w * S, h * S
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        f = ImageFont.truetype(font_path, font_size * S)
        row_h = H / float(len(parties))
        for i, p in enumerate(parties):
            y = i * row_h
            d.text((2 * S, y + row_h / 2), p, font=f,
                   fill=(255, 255, 255, 235), anchor="lm")
            x0 = name_w * S
            bw = W - x0 - 2 * S
            stops = ramps[p]
            for j, (_pct, hexv) in enumerate(stops):
                col = tuple(int(hexv[k:k + 2], 16) for k in (1, 3, 5))
                d.rectangle([x0 + bw * j / len(stops), y + row_h * 0.26,
                             x0 + bw * (j + 1) / len(stops), y + row_h * 0.74],
                            fill=col + (255,))
        img.save(out_path, "PNG", optimize=True)
        print("  ✓ 圖例 %s  %d×%d（版面 %d×%d）"
              % (os.path.basename(out_path), W, H, w, h))

    draw(200, 170, 86, 15, os.path.join(OUT_ROOT, "share", "legend_v.png"))
    draw(420, 92, 150, 13, os.path.join(OUT_ROOT, "share", "legend_h.png"))


def build_share_static():
    """國旗／國徽／當選印記：看板每次都固定要用的三張小圖。

    2022 版是由總統看板專案的 dist 直接沿用；這裡從同一批原圖複製，
    沒有原圖時退回 2022 專案 dist 的既有成品（只影響占位階段）。
    """
    os.makedirs(os.path.join(OUT_ROOT, "share"), exist_ok=True)
    need = ["emblem.png", "roc_flag.png", "mark_elected.png"]
    src_dirs = [
        os.path.join(CM.NINE_2022, "board", "dist", "assets", "share"),
    ]
    for name in need:
        dst = os.path.join(OUT_ROOT, "share", name)
        if os.path.isfile(dst):
            continue
        for d in src_dirs:
            src = os.path.join(d, name)
            if os.path.isfile(src):
                shutil.copyfile(src, dst)
                print("  ✓ %s ← %s" % (name, src))
                break
        else:
            print("  [缺] %s（國旗／國徽／當選印記，看板會退回預設圖形）" % name)

    # 當選標誌去白底：原素材是白底紅章，直接貼到深色看板會多出白色方塊。
    # 這裡把近白像素轉透明（195~235 做羽化過渡），透明底素材不會被改動。
    me = os.path.join(OUT_ROOT, "share", "mark_elected.png")
    if os.path.isfile(me):
        im = Image.open(me).convert("RGBA")
        arr = np.array(im).astype(np.int16)
        rgb, a = arr[..., :3], arr[..., 3]
        m = rgb.min(axis=2)
        if ((m >= 235) & (a > 0)).any():
            soft = np.clip((235 - m) / 40.0, 0, 1)
            arr[..., 3] = (a * np.where(m >= 235, 0, np.where(m <= 195, 1.0, soft))).astype(np.uint8)
            Image.fromarray(arr.astype(np.uint8), "RGBA").save(me, optimize=True)
            print("  ✓ mark_elected.png 去白底 → 透明")


def main():
    args = [a for a in sys.argv[1:] if a]
    bg_only = "--bg" in args
    counties = [a for a in args if not a.startswith("-") and a in CM.COUNTIES] \
        or CM.COUNTY_ORDER
    print("[地圖來源] %s（%s）" % (CM.MAP_SOURCE, CM.MAP_SOURCE_NOTE))
    build_share_static()
    build_photo_fallback()          # 22 場共用一張，做一次就夠
    build_county_legends()          # 22 場共用的小圖例（直式／橫式）
    done_bg = set()
    for c in counties:
        print(c)
        build_bg(c, done_bg)
        if bg_only:
            continue
        build_map(c)
        build_seal(c)
        build_zoom_map3(c)


if __name__ == "__main__":
    main()
