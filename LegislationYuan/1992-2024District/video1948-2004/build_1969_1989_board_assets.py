# -*- coding: utf-8 -*-
"""
build_1969_1989_board_assets.py — 把 1969–1989 七屆海報地圖轉成看板可用的透明底 PNG

2026-11-22：本目錄（video1948-2004）新增 1969–1989 七屆看板，地圖來源為
`../1969-1989/` 產出的兩張海報（draw_legislator_maps_1969_1989.py）：

  · 主圖（district）← {year}年立法委員選舉_選區當選標註地圖.png
                     （選區色階底圖 ＋ 當選人圓圈標註；左上角大陸沿海已由
                      該腳本的 BLANK_RECT 以畫布底色整塊蓋掉）
  · 輔圖（county）  ← {year}年立法委員選舉_縣市得票領先政黨地圖.png（縣市級）
  · 輔圖下（zoom）  ← {year}年立法委員選舉_台北市(高雄市)放大圖.png（直轄市放大圖，
                      2026-11-30 使用者指定新增，放在縣市輔圖正下方）

處理與 1992–2004 完全同一套（直接呼叫 build_map_assets.build）：
  黑線 (0,0,0)        → 描成 6px 白線（縣市界／海岸線）
  原白線 (>=240 灰階) → 加粗成 5px 白線
  海色 #323232        → alpha 0（其餘原樣保留，不剪裁）
  縮放交給渲染器的 contain()，素材保持 3203×4404。

執行：
    py build_1969_1989_board_assets.py
"""

import os
import sys
import glob

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from build_map_assets import build          # noqa: E402  同一套透明底／白線處理

SRC = os.path.abspath(os.path.join(HERE, os.pardir, "1969-1989"))

YEARS = (1969, 1972, 1975, 1980, 1983, 1986, 1989)

JOBS = []
for y in YEARS:
    JOBS.append((os.path.join(SRC, f"{y}年立法委員選舉_選區當選標註地圖.png"),
                 f"tw{y}_district.png", f"{y} 主圖 · 選區當選標註"))
    JOBS.append((os.path.join(SRC, f"{y}年立法委員選舉_縣市得票領先政黨地圖.png"),
                 f"tw{y}_county.png", f"{y} 輔圖 · 縣市領先政黨"))


def zoom_src(year):
    """直轄市放大圖：`{年}年立法委員選舉_台北市(高雄市)放大圖.png`（檔名含地名，
    1969–1975 只有台北市，1980 起台北市＋高雄市，1989 兩市左右並排），
    因此用 glob 匹配「{年}年*放大圖.png」。"""
    hits = glob.glob(os.path.join(SRC, f"{year}年*放大圖.png"))
    if len(hits) != 1:
        raise FileNotFoundError(f"{SRC} 下 {year} 年放大圖應恰好 1 張，實際 {hits}")
    return hits[0]


# 2026-11-30（使用者指定）：縣市輔圖往上移、下方新增「直轄市放大圖」
# （輔圖欄下半段），故多產一套 tw{y}_zoom.png。
for y in YEARS:
    JOBS.append((zoom_src(y), f"tw{y}_zoom.png", f"{y} 輔圖下 · 直轄市放大圖"))

if __name__ == "__main__":
    for s, d, r in JOBS:
        if not os.path.isfile(s):
            raise FileNotFoundError(s)
        # white_w=0：淺色選區標籤為「深字＋白描邊」，加粗白描邊會糊成白團，
        # 這批素材只把黑線（選區界／海岸線）描成 6px 白線。
        build(s, d, r, white_w=0)
