# -*- coding: utf-8 -*-
"""_gen_national2.py —— 「全國2」看板建置器（2026-11-29 需求）。

與 _gen_national.py（全國.png）的唯一差別是**兩張地圖**：
  · 主圖（map，面積更大）：全臺灣2026年九合一選舉_縣市長村里得票率地圖.png
    —— 村里級白底圖，已由 build_national2_assets.py 摳透明＋白線統一加粗
    2px（村里 1→3、鄉鎮 3→5、縣市界/海岸 5→7）。
  · 輔助圖（map2，小一點）：2026九合一_县市得票率地图.png 的既有成品
    dist/assets/national/county.png（直接沿用，不重製）。
版式其餘全部照抄 2026-national：候選人（政黨）、席次、頁眉、圖例、小卡帶
一字不改 —— 直接讀 src/boards/2026-national/meta.json 克隆，只換
id／ county（PNG 檔名 → 全國2.png）／dataNote／兩個地圖框。

版面：主圖以水平寬度定尺寸（4K 出圖 1050px → 版面 700，高隨寬走 ≈963），
  輔助圖縮到 480 高並相對主圖垂直置中；兩框合體在兩張主卡之間的
  可用區（x 560..2004）置中。

輸出：
  board/src/boards/2026-national2/meta.json
  board/dist/boards/2026-national2/{board.js, board.files.js, index.html}

執行：
    python src/tools/build_national2_assets.py    # ① 先有 village.png
    python src/tools/_gen_national2.py            # ② 建看板
    node src/tools/render_boards.mjs --boards 2026-national2   # ③ 出 全國2.png
"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import national_map as NM

BOARD = NM.ROOT
SRC_BOARDS = os.path.join(BOARD, "src", "boards")
DIST_BOARDS = os.path.join(BOARD, "dist", "boards")

BOARD_ID = "2026-national2"
NATIONAL_META = os.path.join(SRC_BOARDS, "2026-national", "meta.json")
MAPS2 = os.path.join(BOARD, "dist", "assets", "national2", "maps2.json")
MAPS1 = os.path.join(BOARD, "dist", "assets", "national", "maps.json")

# 版面：★ 2026-11-29 第三次指定——主圖以**水平寬度**定尺寸、輔圖再縮小。
#   主圖：水平寬度固定 1050px（4K 出圖 px，k=1.5 → 版面座標 700），
#         高隨寬走（村里圖 aspect 0.7268 → 高 ≈963，y 242 起、下緣 ≈1205；
#         南端尖角落在 x 中央窄區，不壓到底部「其他政黨」清單與小卡）。
#   輔圖：480 高（主圖的 50%，面積約 25%），相對主圖垂直置中。
#   兩框合體仍在兩張主卡之間的可用區（x 560..2004）置中。
MAP_Y = 242                 # 覆寫 national_map.MAP_Y(248)
MAP_W = 700                 # ★ 主圖寬（版面 px）＝4K 出圖 1050px ÷ 1.5
MAP2_H = 480


def plan_maps():
    with open(MAPS2, encoding="utf-8") as f:
        m2 = json.load(f)
    with open(MAPS1, encoding="utf-8") as f:
        m1 = json.load(f)
    asp_v = m2["maps"]["village"]["aspect"]     # 主圖（村里）
    asp_c = m1["maps"]["county"]["aspect"]      # 輔助圖（縣市）

    w1 = MAP_W                                  # 700，主圖以寬度定尺寸
    h1 = round(w1 / asp_v, 1)                   # ≈963，高隨寬走
    h2 = MAP2_H
    w2 = round(h2 * asp_c, 1)
    total = w1 + w2 + NM.MAP_GAP
    env = NM.MAP_ENV_X1 - NM.MAP_ENV_X0
    if total > env:
        raise RuntimeError("兩圖合寬 %.1f 超過可用區 %.1f" % (total, env))
    x0 = round(NM.MAP_ENV_X0 + (env - total) / 2, 1)
    y2 = round(MAP_Y + (h1 - h2) / 2, 1)        # 輔助圖垂直置中
    box1 = {"x": x0, "y": MAP_Y, "w": w1, "h": h1}
    box2 = {"x": round(x0 + w1 + NM.MAP_GAP, 1), "y": y2, "w": w2, "h": h2}
    return box1, box2


def build():
    with open(NATIONAL_META, encoding="utf-8") as f:
        src = json.load(f)

    box1, box2 = plan_maps()
    print("  · 地圖框  map(村里,主) %s / map2(縣市,輔) %s" % (box1, box2))

    meta = src["meta"]
    layout = src["layout"]
    layout["map"] = dict(box1, src="assets/map.png")
    layout["map2"] = dict(box2, src="assets/map2.png", enabled=True,
                          allowWithLegend=True)

    meta2 = dict(meta)
    meta2["id"] = BOARD_ID
    # PNG 檔名取 meta.county → 全國2.png；版面上縣市名不畫（countyLine=false）
    meta2["county"] = "全國2"
    meta2["dataNote"] = (
        "「全國2」版式：主圖＝全臺灣2026年九合一選舉_縣市長村里得票率地圖"
        "（白線統一加粗2px：村里1→3、鄉鎮3→5、縣市界/海岸5→7，摳白底透明）；"
        "輔助圖＝2026九合一_县市得票率地图；票數席次與全國看板同源")

    board = {
        "meta": dict(meta2, id=BOARD_ID, layout=layout),
        "candidates": src["candidates"],
        "districts": [],
        "geojson": {"type": "FeatureCollection", "features": []},
    }

    src_dir = os.path.join(SRC_BOARDS, BOARD_ID)
    out_dir = os.path.join(DIST_BOARDS, BOARD_ID)
    os.makedirs(src_dir, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)

    with open(os.path.join(src_dir, "meta.json"), "w", encoding="utf-8") as f:
        json.dump({"id": BOARD_ID, "meta": meta2, "candidates": src["candidates"],
                   "districts": [], "layout": layout},
                  f, ensure_ascii=False, indent=2)

    with open(os.path.join(out_dir, "board.js"), "w", encoding="utf-8") as f:
        f.write("/* 自動產生，請勿手改。\n"
                "   來源：board/src/boards/2026-national/meta.json（克隆換圖）\n"
                "   建置：board/src/tools/_gen_national2.py（全國2：村里圖主圖版）\n"
                "*/\n")
        f.write("window.BOARD = " + json.dumps(board, ensure_ascii=False) + ";\n")

    files = {
        "emblem.png": "../../assets/share/emblem.png",
        "roc_flag.png": "../../assets/share/roc_flag.png",
        "street_bg.png": "../../assets/bg/north.png",
        "mark_elected.png": "../../assets/share/mark_elected.png",
        "legend.png": "../../assets/national/legend.png",
    }
    # ★ 其餘素材（徽章／黨徽／現任總統照片等）整份照抄全國看板的登記，
    #   只覆寫兩張地圖 —— 之後全國板素材有增減，這裡自動跟著對齊。
    nat_files = os.path.join(DIST_BOARDS, "2026-national", "board.files.js")
    with open(nat_files, encoding="utf-8") as f:
        nat = f.read()
    body = nat.split("window.BOARD_FILES = ", 1)[1].rsplit(";", 1)[0]
    files = dict(json.loads(body)["files"])
    files["map.png"] = "../../assets/national2/village.png"
    files["map2.png"] = "../../assets/national/county.png"

    with open(os.path.join(out_dir, "board.files.js"), "w", encoding="utf-8") as f:
        f.write("/* 自動產生，請勿手改。邏輯素材名 -> 實際檔案。\n"
                "   建置：board/src/tools/_gen_national2.py\n*/\n")
        f.write("window.BOARD_FILES = " +
                json.dumps({"files": files}, ensure_ascii=False, indent=2) + ";\n")

    shutil.copyfile(os.path.join(DIST_BOARDS, "2026-national", "index.html"),
                    os.path.join(out_dir, "index.html"))

    print("  ✓ %s  檔名 → 全國2.png" % BOARD_ID)
    print("    主圖  village.png（白線+2px）%s" % (files["map.png"],))
    print("    輔圖  county.png（沿用全國素材）%s" % (files["map2.png"],))


if __name__ == "__main__":
    if not os.path.isfile(MAPS2):
        raise SystemExit("缺 dist/assets/national2/maps2.json —— 先跑 "
                         "python src/tools/build_national2_assets.py")
    build()
