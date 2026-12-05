# -*- coding: utf-8 -*-
"""
render_board_photo_en.py — English photo board (2008–2024, five elections).

Combines the two existing pipelines without touching either:

  * ``render_board_en.Render``  — English copy from EN_TEXT.md (single source
    of truth), Western thousands-separated vote figures, identical geometry.
  * ``render_board_photo``      — cut-out candidate photos pasted onto the
    left-column party cards (card-corner mask, optional right-edge fade).

The prepared cut-outs in ``final/photos/<year>/`` are reused as-is, so no
rembg run is needed unless ``--force`` is passed.

Usage:
    python render_board_photo_en.py --all --no-prepare   # five boards, 2560×1440
    python render_board_photo_en.py --year 2024 --no-prepare
    python render_board_photo_en.py --all --no-prepare --scale 1.5
    python render_board_photo_en.py --all --no-prepare --fade-right 12
"""
import os
import sys
import argparse
import subprocess

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import render_board_en as REN        # noqa: E402  English renderer (patches Board.text)
import render_board_photo as RP      # noqa: E402  photo helpers
import prepare_photos as PP          # noqa: E402  photo table / paths
import layout_board as L             # noqa: E402
import year_data as YD               # noqa: E402


class PhotoRenderEn(REN.Render):
    """English Render + cut-out candidate photos on the district cards."""

    def __init__(self, scale=1.0, fade=0):
        super().__init__(scale)
        self.fade = fade

    def place_photos(self, year=2024):
        for item in PP.PHOTOS[year]:
            path = os.path.join(RP.photo_dir(year), PP.out_name(item, year))
            if not os.path.exists(path):
                raise FileNotFoundError(
                    "缺去背照片：%s（先跑 prepare_photos.py）" % path)
            slot = PP.slot_geom(item)
            box_x, box_y, box_w, box_h = slot["box"]
            im = Image.open(path).convert("RGBA")

            sw, sh = self.px(box_w), self.px(box_h)
            if im.size != (sw, sh):
                im = RP.cover_to(im, sw, sh)
            if self.fade:
                im = RP.fade_right(im, int(round(self.fade * self.s)))

            mask = RP.card_radius_mask(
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
            print("[place] %-6s %-6s %-6s  %dx%d @ (%d,%d)"
                  % (item["slot"], item["party"], item["name"],
                     sw, sh, x_out, y_out))


def main():
    ap = argparse.ArgumentParser(
        description="產生附照片的英文立法院看板（2008–2024）")
    ap.add_argument("--year", type=int, default=None,
                    help="Election year (default: 2024)")
    ap.add_argument("--all", action="store_true",
                    help="Generate all five elections 2008-2024")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--out", default=None,
                    help="Single output path (only meaningful without --all)")
    ap.add_argument("--fade-right", type=int, default=0,
                    help="Right-edge alpha fade in design px (0 = none)")
    ap.add_argument("--no-prepare", action="store_true",
                    help="Reuse prepared cut-outs; skip prepare_photos.py")
    ap.add_argument("--force", action="store_true", help="Force re-cut photos")
    ap.add_argument("--tol", type=int, default=PP.TOL_DEFAULT)
    ap.add_argument("--pw-tol", type=int, default=PP.PW_TOL)
    ap.add_argument("--decontam", type=int, default=PP.DECONTAM_DEFAULT)
    ap.add_argument("--reach", type=int, default=PP.EDGE_REACH)
    a = ap.parse_args()

    years = YD.YEARS if a.all else ([a.year] if a.year else [2024])
    for y in years:
        if y not in PP.PHOTOS:
            raise SystemExit("尚無 %s 年的照片對照表" % y)

        if not a.no_prepare:
            cmd = [sys.executable, os.path.join(HERE, "prepare_photos.py"),
                   "--year", str(y), "--tol", str(a.tol),
                   "--pw-tol", str(a.pw_tol), "--decontam", str(a.decontam),
                   "--reach", str(a.reach)]
            if a.force:
                cmd.append("--force")
            print("$", " ".join(cmd), flush=True)
            subprocess.run(cmd, cwd=HERE, check=True)

        REN.apply_profile(y)
        r = PhotoRenderEn(a.scale, fade=a.fade_right)
        r.build()
        r.place_photos(y)

        w, h = int(round(L.W * a.scale)), int(round(L.H * a.scale))
        out = a.out or os.path.join(
            HERE, "final", "%d_LegislativeYuan_Photo_%dx%d.png" % (y, w, h))
        print("saved:", out, r.save(out))


if __name__ == "__main__":
    main()
