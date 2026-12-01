# -*- coding: utf-8 -*-
"""build_national_assets.py —— 2026 全國看板（政黨版圖）素材管線。

兩張來源圖都是「全台單張」的成品圖，這一批**已經是透明底 RGBA**
（alpha 只有 0／255，背景 RGB 是 #323232 但 alpha=0），所以 2022 版那三道
「底色轉透明／挖掉大陸輪廓／黑線轉白」統統不需要：

  來源                                   成品（dist/assets/national/）
  -----------------------------------    ------------------------------
  map/tw2024_county.png                  county.png （縣市級）
  map/tw2024_township.png                town.png   （鄉鎮級）
  （現畫）                                legend.png （透明底圖例：四家）

只做兩件事：
  1. **裁到墨跡外框**：來源 3203×4404 的四邊各留 200–300px 空白（透明）。
     不裁的話 contain 進看板框（854 高）時，實際地圖會小掉一圈。
     外框取「整列／整行墨跡像素 > BBOX_MIN_INK」的範圍再往外 pad CROP_PAD
     —— 往內縮會切到台灣最北端與最南端。
  2. **兩張圖共用同一個裁切框**：來源同畫布同座標（實測墨跡外框逐像素相同），
     取聯集後再裁 → 兩張圖擺在一起時比例、位置、放大框全部對得齊。

圖例：與 2022 版同一套畫法（透明底、左黨名右色階、頂部比例尺對齊格線），
色階直接讀 Precident/color.txt 的四家（國民黨／民進黨／民眾黨／無黨籍）。

執行：
    python src/tools/build_national_assets.py            # 地圖 + 圖例
    python src/tools/build_national_assets.py --legend    # 只重畫圖例
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import national_map as NM

Image.MAX_IMAGE_PIXELS = None


# ---------------------------------------------------------------- 地圖
def load_fg(src):
    """回傳 (RGBA 陣列, 前景遮罩)。

    · 透明底 PNG → 前景＝alpha 大於門檻。
    · 不透明底圖（本屆的兩張得票率地圖，底色 #323232）→ 先取全圖最常見的
      顏色當背景，把它摳成透明（容差 6），其餘算前景。這樣貼到看板的深色底／
      街景上不會出現兩個灰色方塊。
    """
    arr = np.array(Image.open(src).convert("RGBA"))
    alpha = arr[..., 3]
    if alpha.min() >= 250:
        rgb = arr[..., :3].reshape(-1, 3)
        step = max(1, len(rgb) // 200000)
        colors, counts = np.unique(rgb[::step], axis=0, return_counts=True)
        bg = colors[counts.argmax()]
        diff = np.abs(arr[..., :3].astype(np.int16)
                      - bg.astype(np.int16)).max(axis=2)
        arr[..., 3] = np.where(diff <= 6, 0, 255).astype(np.uint8)
        print("  · 不透明底圖，背景色 %s 摳成透明" % (tuple(int(v) for v in bg),))
        return arr, arr[..., 3] > NM.ALPHA_MIN
    return arr, alpha > NM.ALPHA_MIN


def robust_bbox(fg, min_ink=NM.BBOX_MIN_INK):
    """墨跡外框：只算「整列／整行墨跡像素數 > min_ink」的範圍，
    避免右上角零星小島點把畫布拉到整張來源圖。"""
    rows = fg.sum(axis=1)
    cols = fg.sum(axis=0)
    ys = np.where(rows > min_ink)[0]
    xs = np.where(cols > min_ink)[0]
    if not len(ys) or not len(xs):
        raise RuntimeError("地圖沒有墨跡，來源檔可能有問題")
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def build_maps():
    os.makedirs(NM.OUT_ASSETS, exist_ok=True)
    jobs = [
        ("county", NM.MAP_COUNTY_SRC, NM.OUT_COUNTY),
        ("town", NM.MAP_TOWN_SRC, NM.OUT_TOWN),
    ]
    prepped = []
    for key, src, dst in jobs:
        if not os.path.isfile(src):
            raise RuntimeError("缺來源地圖：%s" % src)
        with Image.open(src) as im:
            src_size = im.size
        arr, fg = load_fg(src)
        prepped.append((key, arr, fg, dst, src_size))

    bbs = [robust_bbox(fg) for _, _, fg, _, _ in prepped]
    if NM.SHARED_CROP:
        crop = (min(b[0] for b in bbs), min(b[1] for b in bbs),
                max(b[2] for b in bbs), max(b[3] for b in bbs))
    h_src, w_src = prepped[0][1].shape[:2]
    p = NM.CROP_PAD
    crop = (max(0, crop[0] - p), max(0, crop[1] - p),
            min(w_src - 1, crop[2] + p), min(h_src - 1, crop[3] + p))

    info = {"crop": list(crop),
            "source_size": list(prepped[0][4]), "maps": {}}
    for (key, arr, fg, dst, src_size), bb in zip(prepped, bbs):
        im = Image.fromarray(arr, "RGBA").crop(
            (crop[0], crop[1], crop[2] + 1, crop[3] + 1))
        im.save(dst, "PNG", optimize=True)
        info["maps"][key] = {
            "file": os.path.basename(dst),
            "w": im.width, "h": im.height,
            "aspect": round(im.width / im.height, 6),
            "ink_bbox": list(bb),
            "bytes": os.path.getsize(dst),
        }
        print("  ✓ %-6s %s  %d×%d  （來源 %d×%d，墨跡框 %s，%d KB）"
              % (key, os.path.basename(dst), im.width, im.height,
                 src_size[0], src_size[1], bb, os.path.getsize(dst) // 1024))
    print("  裁切框共同適用：x %d..%d  y %d..%d（%d×%d，寬高比 %.4f）"
          % (crop[0], crop[2], crop[1], crop[3],
             crop[2] - crop[0] + 1, crop[3] - crop[1] + 1,
             (crop[2] - crop[0] + 1) / float(crop[3] - crop[1] + 1)))
    return info


# ---------------------------------------------------------------- 圖例
def _font(size):
    return ImageFont.truetype(NM.font_path(), size)


def build_legend():
    """透明底圖例：四家政黨各自的得票率色階（直接讀 color.txt）。

    版面（2× 繪製 960×236，contain 進 LEGEND_BOX 480×118）：
      · 頂部 40px（看板 20px）＝比例尺：每 2 階標一次（35%／45%／55%…），
        刻度線直接對齊下方色階的格線，右端補「以上」（最後一格是 85+）；
      · 下面四列，每列＝黨名（左，34px）＋ 該黨在 color.txt 裡的全部階色塊
        （右，各 65px 寬）。國民黨／民進黨／民眾黨各 12 階（35→100%），
        無黨籍 11 階（35→85%，沒有 100% 那階）。
    """
    W, H = int(NM.LEGEND_BOX["w"] * NM.LEGEND_SCALE), \
           int(NM.LEGEND_BOX["h"] * NM.LEGEND_SCALE)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    white = (255, 255, 255, 255)
    ramps = NM.load_ramps()

    rows = len(NM.LEGEND_PARTIES)
    f_name = _font(34)
    name_w = 178                      # 色條起點（黨名最寬 5 字 × 34 ≈ 170）
    cell = 65                         # 每一階的寬度（12 階 = 780，剛好吃滿 960−178）

    # ---- 頂部比例尺 ----
    SCALE_H = 40                      # 2× 繪製 → 看板 20px
    widest = max((ramps[p] for p in NM.LEGEND_PARTIES), key=len)
    f_tick = _font(26)
    f_unit = _font(22)
    for j in range(0, len(widest), NM.LEGEND_TICK_STEP):
        pct = widest[j][0]
        x0 = name_w + j * cell
        d.line([x0, SCALE_H - 12, x0, SCALE_H - 3],
               fill=(255, 255, 255, 120), width=2)
        d.text((x0 + 4, SCALE_H - 40), "%d%%" % pct,
               font=f_tick, fill=(255, 255, 255, 205))
    # 尺規最右端補一個「以上」（最後一格是 85+，右對齊貼齊畫布邊）
    _t = "以上"
    d.text((W - 4 - d.textlength(_t, font=f_unit), SCALE_H - 36), _t,
           font=f_unit, fill=(255, 255, 255, 140))

    pitch = (H - SCALE_H) / rows
    for i, party in enumerate(NM.LEGEND_PARTIES):
        top = SCALE_H + i * pitch
        d.text((2, top + 4), party, font=f_name, fill=white)
        ry = round(top + 4)
        rh = round(pitch - 9)
        for j, (_, hexv) in enumerate(ramps[party]):
            col = tuple(int(hexv[k:k + 2], 16) for k in (1, 3, 5))
            x0 = round(name_w + j * cell)
            d.rectangle([x0, ry, x0 + cell - 1, ry + rh], fill=col + (255,))

    img.save(NM.OUT_LEGEND, "PNG", optimize=True)
    print("  ✓ legend %s  %d×%d  （看板框 %d×%d，%d 列 × 各 %s 階，%d KB）"
          % (os.path.basename(NM.OUT_LEGEND), W, H,
             NM.LEGEND_BOX["w"], NM.LEGEND_BOX["h"], rows,
             "/".join(str(len(ramps[p])) for p in NM.LEGEND_PARTIES),
             os.path.getsize(NM.OUT_LEGEND) // 1024))
    return {"file": os.path.basename(NM.OUT_LEGEND), "w": W, "h": H,
            "box": dict(NM.LEGEND_BOX)}


def main():
    only_legend = "--legend" in sys.argv[1:]
    print("全國看板素材（2026）")
    info = {"maps": {}, "crop": None}
    if only_legend and os.path.isfile(NM.OUT_META):
        with open(NM.OUT_META, encoding="utf-8") as f:
            info = json.load(f)
    else:
        info = build_maps()
    info["legend"] = build_legend()
    with open(NM.OUT_META, "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=2)
    print("  ✓ 尺寸表 %s" % os.path.relpath(NM.OUT_META, NM.ROOT))


if __name__ == "__main__":
    main()
