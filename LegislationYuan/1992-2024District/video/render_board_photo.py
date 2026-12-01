# -*- coding: utf-8 -*-
"""
render_board_photo.py — 立法院看板「附照片版」（2008–2024 五屆）

★ 2026-11-30 改版（移植 video1948-2004 的改造經驗）：

  1. 繼承 Render，先照原流程畫完整張看板；
  2. 再把 prepare_photos.py 做好的去背人物貼到左欄政黨卡：
       · prepare 端已把照片 **cover 裁成貼板盒子**（大卡約 98×130、
         小卡約 88×118 設計 px），這裡**原點貼上**：
           x = 卡片左緣、y = 照片框上緣、底 = 卡片下緣 +1；
       · **卡片圓角遮罩**：遮罩畫的是「卡片自己的圓角矩形」（半徑 18/16），
         只有左側兩條弧線落在照片畫布內，右側在畫布外 —— 左下圓弧因此
         原樣保留，照片不再以方角蓋掉卡片；
       · ``--fade-right N`` 可選：右緣 N px 的 alpha 漸層淡出，讓西裝的
         垂直切口融進黨色（預設 0＝維持設計原樣）。
  3. 成品寫到 video/final/，不覆蓋 video/dist/。

與 1948–2004 版差異：本版五年共用一套 ELEMENTS，不需要 apply_profile；
照片檔名由 prepare_photos.out_name(item, year) 決定。

用法：
    python render_board_photo.py                       # 先準備照片再出圖（2560×1440）
    python render_board_photo.py --scale 1.5           # 3840×2160
    python render_board_photo.py --no-prepare          # 照片已做好，只重渲染
    python render_board_photo.py --fade-right 12       # 右緣渐層淡出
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

MASK_SUPERSAMPLE = 4              # 圓角遮罩超採樣倍率（½px 外撐做柔邊）


def photo_dir(year):
    return os.path.join(HERE, "final", "photos", str(year))


def card_radius_mask(size, card_w_px, card_h_px, radius_px, dx_px, dy_px,
                     aa=True, ss=MASK_SUPERSAMPLE):
    """回傳 size 大小的遮罩：**卡片自己的圓角矩形**（照片畫布局部座標）。

    ★ 為什麼不是「照片自己的圓角矩形」：照片只佔卡片左邊一條（98/656），
      拿照片盒子的圓角去裁會把右緣（落在卡片中間）也切出圓角，肩線缺一塊。
      畫卡片的圓角矩形，右側弧線落在畫布外（PIL 自動裁掉），所以右緣直邊、
      上下左角圓弧，正是要的樣子。

    ★ 三個「必須完全重合」的細節：
      1. 位移：卡片上緣（208）與照片框上緣（約 211）不是同一條線，必須傳
         dy = 卡片 y − 照片 y，否則整組弧線錯位；
      2. 端點：Board.box() 給的是 `x+w / y+h`（PIL rounded_rectangle 含端點），
        右下端點寫 `+w / +h`，不能 −1，否則遮罩小 1px 露出一條底色線；
      3. 卡片本身是 PIL 硬邊柵格化（無抗鋸齒）。aa=False 用完全相同的整數
        座標與半徑硬邊填滿 → 與卡片那條邊像素級重合；aa=True（預設）把整組
        座標往外撐 ½px 再做 4× 超採樣，半透明像素落在卡片外、與深色頁面底
        混合，既是柔邊又不會讓黨色從弧線透出來。右/下再多撐 1px 讓畫布
        最後一列吃滿，避免下緣出現 1px 底色的線。
    """
    w, h = size
    if not aa:
        mask = Image.new("L", (max(1, w), max(1, h)), 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            [dx_px, dy_px, dx_px + card_w_px, dy_px + card_h_px],
            radius=radius_px, fill=255)
        return mask

    bias = ss // 2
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
    """把舊成品 cover 成 w×h（只給形狀尚未更新的舊照片用）。

    用 prepare 端的預乘 alpha 縮放，放大到 4K 也不會浮出亮環。
    """
    s = max(w / float(im.width), h / float(im.height))
    sw, sh = max(w, int(round(im.width * s))), max(h, int(round(im.height * s)))
    big = PP.resize_rgba(im, (sw, sh))
    x0, y0 = (sw - w) // 2, (sh - h) // 2
    return big.crop((x0, y0, x0 + w, y0 + h))


class PhotoRender(RB.Render):
    """在既有 Render 上疊一層去背候選人照片。"""

    def __init__(self, scale=1.0, fade=0):
        super().__init__(scale)
        self.fade = fade

    def place_photos(self, year=2024):
        for item in PP.PHOTOS[year]:
            path = os.path.join(photo_dir(year), PP.out_name(item, year))
            if not os.path.exists(path):
                raise FileNotFoundError("缺去背照片：%s（先跑 prepare_photos.py）" % path)
            slot = PP.slot_geom(item)
            box_x, box_y, box_w, box_h = slot["box"]
            im = Image.open(path).convert("RGBA")

            # 出圖 px 的貼板盒子（設計座標 × scale）
            sw, sh = self.px(box_w), self.px(box_h)
            if im.size != (sw, sh):
                # 正常不會進來（prepare 端已裁成盒子尺寸）；舊成品在這裡補 cover。
                im = cover_to(im, sw, sh)
            if self.fade:
                im = fade_right(im, int(round(self.fade * self.s)))

            mask = card_radius_mask(
                im.size,
                self.px(slot["card_w"]), self.px(slot["card_h"]),
                self.px(slot["radius"]),
                self.px(slot["card_x"]) - self.px(box_x),
                self.px(slot["card_y"]) - self.px(box_y))
            im.putalpha(Image.fromarray(
                (np.array(im.getchannel("A")).astype(np.uint16)
                 * np.array(mask).astype(np.uint16) // 255).astype("uint8")))

            x_out, y_out = self.px(box_x), self.px(box_y)
            self.ov.alpha_composite(im, (x_out, y_out))
            print("[place] %-6s %-6s %-6s  %dx%d @ (%d,%d)  卡片圓角 r=%s  底=%d"
                  % (item["slot"], item["party"], item["name"],
                     sw, sh, x_out, y_out, slot["radius"], y_out + sh))


def main():
    ap = argparse.ArgumentParser(description="產生附照片的各屆立法院看板（2008–2024）")
    ap.add_argument("--year", type=int, default=2024)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--fade-right", type=int, default=0,
                    help="照片右緣 alpha 淡出寬度（設計 px，0＝不做）")
    ap.add_argument("--no-prepare", action="store_true", help="略過照片前置處理")
    ap.add_argument("--force", action="store_true", help="強制重新去背")
    ap.add_argument("--tol", type=int, default=PP.TOL_DEFAULT,
                    help="近白生長容差（預設 %d）" % PP.TOL_DEFAULT)
    ap.add_argument("--pw-tol", type=int, default=PP.PW_TOL,
                    help="純白候選容差（預設 %d）" % PP.PW_TOL)
    ap.add_argument("--decontam", type=int, default=PP.DECONTAM_DEFAULT,
                    help="輪廓換色半徑 px（0=不做）")
    ap.add_argument("--reach", type=int, default=PP.EDGE_REACH,
                    help="輪廓壓 alpha 帶寬 px")
    ap.add_argument("--height-mode", choices=("auto", "keep"), default="auto",
                    help="[已停用] 新版一律 cover 裁切")
    a = ap.parse_args()
    if a.year not in PP.PHOTOS:
        raise SystemExit("尚無 %s 年的照片對照表" % a.year)
    if a.height_mode != "auto":
        print("[note] --height-mode 已停用：照片一律 cover 裁切到貼板盒子")

    if not a.no_prepare:
        cmd = [sys.executable, os.path.join(HERE, "prepare_photos.py"),
               "--year", str(a.year), "--tol", str(a.tol),
               "--pw-tol", str(a.pw_tol), "--decontam", str(a.decontam),
               "--reach", str(a.reach)]
        if a.force:
            cmd.append("--force")
        print("$", " ".join(cmd), flush=True)
        subprocess.run(cmd, cwd=HERE, check=True)

    RB.apply_profile(a.year)          # 整組覆寫模組級資料常數（議場分塊/地圖源等）
    r = PhotoRender(a.scale, fade=a.fade_right)
    r.build()
    r.place_photos(a.year)

    w, h = int(round(L.W * a.scale)), int(round(L.H * a.scale))
    out = a.out or os.path.join(HERE, "final",
                                "%d_立法院看板_照片版_%dx%d.png" % (a.year, w, h))
    print("saved:", out, r.save(out))


if __name__ == "__main__":
    main()
