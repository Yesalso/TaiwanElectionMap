# -*- coding: utf-8 -*-
"""
render_board_photo.py — 1948–2004 立法院看板「附照片版」

由 video/（2024 版）移植，2026-11-30 改版：

  1. 繼承 Render，先照原流程畫完整張看板；
  2. 再把 prepare_photos.py 做好的去背人物貼到左欄政黨卡：
       · **2026-11-30 改版**：照片由 prepare 端 cover 裁成「貼板盒子」的
         尺寸（大卡 165×251、小卡 85×151，設計 px），這裡**原點貼上**：
           x ＝ 卡片左緣（滿版貼齊卡片左邊）、y ＝ 照片框上緣、
           底 ＝ 卡片下緣 +1；
       · **卡片圓角遮罩**：遮罩用「卡片自己的圓角矩形」（半徑 24／18，
         4× 超採樣抗鋸齒），只作用在照片這塊畫布上 ——
         左下角那條圓弧因此原樣保留，照片不會再以方角蓋掉卡片圓角；
       · 照片右緣與文字之間仍是設計的 5px 間距（照片框寬 165／85 不變）；
         ``--fade-right N`` 可選：把最右 N px 的 alpha 漸層淡出，
         讓西裝的垂直切口融進黨色（預設 0＝不做，維持設計原樣）。
  3. 成品寫到 final/，不覆蓋 dist/。

與 2024 版差異：build() 前須先 RB.apply_profile(year)；照片檔名由
prepare_photos.out_name() 決定（<年>_<slot>_<政黨>_<姓名>.png）。

用法：
    python render_board_photo.py --year 2001                  # 先準備照片再出圖
    python render_board_photo.py --year 2001 --scale 1.5      # 3840×2160
    python render_board_photo.py --year 2001 --no-prepare     # 照片已做好，只重渲染
    python render_board_photo.py --year 2001 --fade-right 12  # 右緣漸層淡出
"""
import os
import sys
import argparse
import subprocess

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layout_board as L          # noqa: E402
import prepare_photos as PP       # noqa: E402
import render_board as RB         # noqa: E402

MASK_SUPERSAMPLE = 4              # 圓角遮罩超採樣倍率（抗鋸齒）


def photo_dir(year):
    return os.path.join(HERE, "final", "photos", str(year))


def card_radius_mask(size, card_w_px, card_h_px, radius_px, dx_px, dy_px,
                     aa=True, ss=MASK_SUPERSAMPLE):
    """回傳 size 大小的遮罩：**卡片自己的圓角矩形**（照片畫布局部座標）。

    ★ 為什麼不是「照片自己的圓角矩形」：照片只佔卡片左邊一條（165/1120），
      若拿照片盒子的圓角去裁，右緣（落在卡片中間）也會被切出圓角，
      西裝肩線就會缺一大塊。這裡畫的是**卡片**的圓角矩形 —— 只有左側那兩條
      弧線（上左／下左）落在畫布內，右側遠在畫布之外（PIL 自動裁掉），
      所以右緣是直邊、上下左角是圓弧，正是需求要的樣子。

    ★ 三個「必須完全重合」的細節（2026-11-30 兩次修）：
      1. **位移**：卡片上緣（208）跟照片框上緣（214）不是同一條線，遮罩若從
         畫布 (0,0) 起畫，整組弧線會往下錯位 6px —— 上弧縮進卡片裡、下弧跑到
         卡片外，看起來就是「上下弧度不對」。所以傳入 dy = 卡片 y − 照片 y。
      2. **端點慣例**：`Board.box()` 給的是 `x+w / y+h`（PIL rounded_rectangle
         是**含端點**），所以右下端點要寫 `+w / +h`，不能 −1。
      3. **不要超採樣**：卡片本身是用 PIL 硬邊柵格化畫的（沒有抗鋸齒）。遮罩若
         4× 超採樣再縮回，邊界會出現 0.25–0.75 的半透明像素，透出底下的黨色，
         沿著圓弧與下緣變成一條綠線。這裡沿用**同樣的整數座標 + 同樣的半徑**
         直接硬邊填滿 —— 整體平移整數 px 不會改變 PIL 的柵格化結果，
         照片的邊界因此與卡片那條邊**像素級重合**（弧線的階梯也一模一樣）。
    """
    w, h = size
    if not aa:
        mask = Image.new("L", (max(1, w), max(1, h)), 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            [dx_px, dy_px, dx_px + card_w_px, dy_px + card_h_px],
            radius=radius_px, fill=255)
        return mask

    # 抗鋸齒版：4× 超採樣後縮回。為了不讓「半覆蓋像素」透出底下的黨色
    # （沿圓弧變成一條綠線），整組座標往外撐 ½px —— 邊界半透明的像素落在
    # 卡片edge 之外、與深色頁面底混合，弧線就變成乾淨的柔邊。
    bias = ss // 2
    # 右／下再多撐 1 個設計 px：照片畫布的最後一列正好是卡片的最後一列，
    # 遮罩若只畫到那裡，4× 縮回後那一列只有 ~75% 覆蓋 → 透出黨色，
    # 沿著卡片下緣變成一條 1px 綠線。多撐 1px 讓最後一列吃滿，
    # 溢出的那 1px 貼在深色頁面上（等於舊版的「底＝卡片下緣+1」），看不出來。
    big = Image.new("L", (max(1, w * ss), max(1, h * ss)), 0)
    ImageDraw.Draw(big).rounded_rectangle(
        [dx_px * ss - bias, dy_px * ss - bias,
         (dx_px + card_w_px) * ss + bias + ss,
         (dy_px + card_h_px) * ss + bias + ss],
        radius=radius_px * ss + bias, fill=255)
    return big.resize((w, h), Image.LANCZOS)


def fade_right(im, n):
    """把最右 n px 的 alpha 線性淡出（0 → 不變）。"""
    if n <= 0 or n >= im.width:
        return im
    a = np.array(im.getchannel("A")).astype(np.float32)
    ramp = np.linspace(1.0, 0.0, n, dtype=np.float32)
    a[:, im.width - n:] *= ramp[None, :]
    out = im.copy()
    out.putalpha(Image.fromarray(np.clip(a, 0, 255).astype("uint8"), "L"))
    return out


def cover_to(im, w, h):
    """把任意尺寸的照片 cover 成 w×h（裁多餘的邊、不變形）——只給舊成品用。"""
    s = max(w / float(im.width), h / float(im.height))
    sw, sh = max(w, int(round(im.width * s))), max(h, int(round(im.height * s)))
    big = im.resize((sw, sh), Image.LANCZOS)
    x0, y0 = (sw - w) // 2, (sh - h) // 2
    return big.crop((x0, y0, x0 + w, y0 + h))


class PhotoRender(RB.Render):
    """在既有 Render 上疊一層去背候選人照片。"""

    def __init__(self, scale=1.0, fade=0):
        super().__init__(scale)
        self.fade = fade

    def place_photos(self, year=2001):
        items = PP.items_for_year(year, PP.load_map())
        for item in items:
            slot = item["slot"]
            path = os.path.join(photo_dir(year),
                                PP.out_name(year, slot, item["party"], item["name"]))
            if not os.path.exists(path):
                raise FileNotFoundError("缺去背照片：%s（先跑 prepare_photos.py）" % path)
            g = PP.slot_geom(slot, digits=len(str(item.get("seats", 0))))
            box_x, box_y, box_w, box_h = g["box"]
            im = Image.open(path).convert("RGBA")

            # 出圖 px 的貼板盒子（設計座標 × scale）
            sw, sh = self.px(box_w), self.px(box_h)
            if im.size != (sw, sh):
                # 正常情況不會進來（prepare 端已裁成盒子尺寸）；
                # 舊成品（寬=框寬、高自然）在這裡補一次 cover，形狀才不會變。
                im = cover_to(im, sw, sh)
            if self.fade:
                im = fade_right(im, int(round(self.fade * self.s)))

            mask = card_radius_mask(
                im.size,
                self.px(g["card_w"]), self.px(g["card_h"]), self.px(g["radius"]),
                self.px(g["card_x"]) - self.px(box_x),
                self.px(g["card_y"]) - self.px(box_y))
            im.putalpha(Image.fromarray(
                (np.array(im.getchannel("A")).astype(np.uint16)
                 * np.array(mask).astype(np.uint16) // 255).astype("uint8")))

            x_out, y_out = self.px(box_x), self.px(box_y)
            self.ov.alpha_composite(im, (x_out, y_out))
            print("[place] %-6s %-12s %s  %dx%d @ (%d,%d)  卡片圆角 r=%s  底=%d"
                  % (slot, item["party"], item["name"], sw, sh, x_out, y_out,
                     g["radius"], y_out + sh))


def main():
    ap = argparse.ArgumentParser(description="產生附照片的 1948–2004 立法院看板")
    ap.add_argument("--year", type=int, required=True, help="要產生的年份")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--fade-right", type=int, default=0,
                    help="照片右緣 alpha 淡出寬度（設計 px，0＝不做）")
    ap.add_argument("--no-prepare", action="store_true", help="略過照片前置處理")
    ap.add_argument("--force", action="store_true", help="強制重新去背")
    ap.add_argument("--height-mode", choices=("auto", "keep"), default="auto",
                    help="[已停用] 舊版高度模式；照片一律 cover 裁切")
    a = ap.parse_args()

    # 左欄卡全都要有照片：沒對映的年份／政黨由 prepare_photos 用
    # candidate/得票率过低.png 剪影補位，因此不再要求 photos_map.json 有該年份。
    if not a.no_prepare:
        cmd = [sys.executable, os.path.join(HERE, "prepare_photos.py"),
               "--year", str(a.year)]
        if a.force:
            cmd.append("--force")
        print("$", " ".join(cmd), flush=True)
        subprocess.run(cmd, cwd=HERE, check=True)

    RB.apply_profile(a.year)          # ← 1948–2004 版必要（build 讀模組級常數）
    r = PhotoRender(a.scale, fade=a.fade_right)
    r.build()
    r.place_photos(a.year)

    w, h = int(round(L.W * a.scale)), int(round(L.H * a.scale))
    out = a.out or os.path.join(HERE, "final",
                                "%d_立法院看板_照片版_%dx%d.png" % (a.year, w, h))
    print("saved:", out, r.save(out))


if __name__ == "__main__":
    main()
