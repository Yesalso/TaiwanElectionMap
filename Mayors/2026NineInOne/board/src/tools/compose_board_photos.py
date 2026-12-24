# -*- coding: utf-8 -*-
"""compose_board_photos.py —— 把去背候選人照片貼進看板主卡（測版）。

★ 為什麼是「後貼」而不是改引擎：主卡（`left/card`、`right/card`）在引擎裡
  刻意只畫「政黨純色 + 一圈亮線」，照片留給後製（見 layers.js CandidateLayer
  的註解）。要驗一張「有照片的看板」，最省的做法是在已經出好的 4K PNG 上
  疊圖 —— 引擎、22 張既有成品、驗證器全部不動，隨時可以丟掉重來。

  底圖                                        成品
   ---------------------------------------    ---------------------------------
   dist/dist_png/2026/桃園市.png               dist/dist_png_photo/2026/桃園市.png
   （3840×2160，主卡是空的色卡）               （同一張，兩張主卡有照片）

★ 幾何全部從資料推得，不寫死：
  · 卡片矩形 ← `dist/boards/<id>/layout.json` 的 `elements.cards`
    （`left/card` / `right/card`，設計座標 2560×1440）；
  · 誰坐哪一邊 ← `board.js` 的 candidates 依得票遞減排（口徑同
    election-model.js）：第 1 名左卡、第 2 名右卡；
  · 出圖倍率 ← 底圖寬 ÷ 2560（現行 1.5×）。

★ 貼法（2026-11-28 使用者兩次修正後定案）
  1. **滿版、上方任其溢出**：照片寬度縮到指定的框寬、水平置中、底緣對齊指定的 y；
     **不裁頭頂** —— 使用者原話「上方任其溢出，不要強行把人物照片切掉」。
     遮罩只有「左右直邊 ＋ 下方圓角」，頂部不封口，頭頂自然冒出卡片上緣（人物出框）。
  2. 框的像素值**包含端點本身**：左卡 121–808（含）＝寬 688、右卡 3031–3718（含）、
     底 1345（含）。卡片路徑是 126–804 / 1341，差的就是那圈 6px 亮線的外半邊
     （5／4／4 px），所以 `frame_of()` 用「卡片路徑往外量」推得，不寫死桃園的數字。
     **但裁切用的是卡片路徑自己的圓角矩形** —— 照片只在亮線內可見，底部兩角
     與卡片圓角完全重合（使用者第三次修正：「下方左右兩個圓角要貼合卡片」）。
  3. 已知副作用（實測）：兩張原圖都是「頭＋肩」的緊裁，688 寬時高度 1138 / 1052，
     比卡片高 930 多出 208 / 122，多出來的只能往上冒 —— 張善政的頭髮因此壓到
     左上「桃園市」副標的下緣（該區白色文字像素被蓋掉 9.3%），黃世杰不會。
     要讓開又不動左右寬度：`--zoom 0.96`。

★ 這一版只貼前 2 名（主卡）。第 3 名高卡與小卡帶若要貼，
  改 `CARDS` 對照即可（`big/block`、`minors/block` 都在 layout.json 裡）。

執行：
    python src/tools/compose_board_photos.py 桃園市
    python src/tools/compose_board_photos.py 2026-taoyuan --zoom 1.05
    python src/tools/compose_board_photos.py 桃園市 --out dist/_preview/桃園市_照片版.png
"""
import argparse
import json
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

BOARD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BOARDS_DIR = os.path.join(BOARD, "dist", "boards")
PNG_DIR = os.path.join(BOARD, "dist", "dist_png")
OUT_DIR = os.path.join(BOARD, "dist", "dist_png_photo")
CUT_DIR = os.path.join(BOARD, "dist", "assets", "photo_cut")

DESIGN_W = 2560          # 版面設計寬（layout.js 的 Layout.W）

# 照片框比卡片路徑再往外多少（**出圖 px**，1.5× 的 4K 座標）
# 桃園市實測：左卡 121–808、右卡 3031–3718、底 1345；卡片路徑 126–804 / 1341。
# 差值就是那圈 6px 亮線的外半邊（4.5px），所以往外量 5／4／4。
FRAME_OUT_LEFT = 5
FRAME_OUT_RIGHT = 4
FRAME_OUT_BOTTOM = 4

# 主卡：第 n 名 → layout.json 裡的卡片名
CARDS = ["left/card", "right/card"]

# 小卡帶（第 3 名起）的占位框幾何 —— 與 layout.js 的 Layout.minors 一致，
# 縣市場次沒有席次條（seats 只在全國看板出現），所以照片區＝整個方塊。
MINOR_PADL = 14          # 窄卡：卡內左留白
MINOR_BLOCK = {"w": 92, "h": 118, "radius": 10}
BIG_PADL, BIG_PADV = 18, 24
BIG_BLOCK_RADIUS = 13

# ★ 2026-11-29（使用者指定）：這幾位**不貼去背照**，保留引擎畫的
#   「得票率過低」灰階人形剪影（＝一般無黨籍的處理；判定見 election-model.js
#   的 Candidate#usesLowPctPhoto：rank ≥ 3 且得票率 < 3%）。
#   · 金門 張國威：photo_cut 是一張 960×1134 的剪影＋實心底（不是真人照），
#     貼進 262×360 的框會比框寬（304px）、下緣還多出一截，看起來像圖片壞掉。
#   · 新竹市 何志勇：photo_cut 是 100×100 全透明的空檔（沒有可用照片），
#     cover 貼上去等於用黨色把剪影整片蓋掉 → 卡片變成空白方塊。
#   名單寫在這裡而不是刪素材：素材留著，之後補到真照片把名字拿掉即可。
MINOR_NO_PHOTO = {"張國威", "何志勇"}

# ★ 2026-11-29（使用者回報「臺北第 3 名照片寬度不對、沒貼合照片框」）：
#   素材「人物本身比畫布窄」時（頭最寬＜框寬），cover 貼完左右會各留一片黨色，
#   看起來像照片比框窄。走 `fill_head=True`：縮放取 max(cover, 框寬 ÷ 頭部跨度)，
#   讓**頭**填滿框寬（與主卡「人物出框」同一套）。
#   目前**空集合**：唐新民 15:25 換了新照片（191×270，頭寬 83%），cover 就貼滿了，
#   不再需要放大；留著這張表，之後遇到同類素材直接把名字加進來即可。
MINOR_FILL_HEAD = set()

# 無黨籍灰（引擎 theme.js 的 ind.main = #8d93a6）——「得票率過低」的占位框是
# 灰底＋灰人形，取樣取不到乾淨底色，所以這幾位的框底直接指定成無黨籍灰。
MINOR_IND_GRAY = (0x8d, 0x93, 0xa6)
MINOR_GRAY_FILL = {"唐新民"}

NATIONAL_BOARD = "2026-national"
# ★ 2026-11-29：「全國2」（村里圖主圖版）沿用全國看板的同一套貼圖邏輯
#   （版式／候選人／卡片幾何完全同源，只有兩張地圖不同）。
NATIONAL2_BOARD = "2026-national2"
NATIONAL2_PNG = "全國2.png"
CARD_ASPECT = 452.0 / 620.0          # 與主卡同比例（第 3 名高卡的占位框）
SEAT_BAR = {"hRatio": 0.28, "gapRatio": 0.05, "minH": 22}

# ★ 2026-11-29（使用者指定）：全國看板黨主席照片框的**手工覆蓋**。
#   「黃國昌的照片水平寬度為 149px，看板上 x 軸 1951–2099」——按原本邏輯
#   （bottom_row 釘底 + fill_head 頭部滿版）重貼，**只是照片框寬度改變**：
#   框由 seatPhotoW 公式（≈138px）改為 x 1951–2099（含端點＝149px，
#   4K 出圖 px，k=1.5）。其餘（y、高、底界 2067）一律照舊。
NATIONAL_FRAME_OVERRIDE = {
    "台灣民眾黨": (1951, 2099),      # (x0, x1) 含端點，出圖 px
}

# 沒有黨主席照片、改貼 low_pct 灰階人形剪影的政黨（與 compose_national 的
# 分支同一份名單；剪影那幾張要套「高寬比 = CARD_ASPECT」的規則，見下方）。
SILHOUETTE_PARTIES = ("無黨籍", "司法正義黨", "司法改革黨")

# ★ 2026-11-29（使用者回報「司法正義黨、黃國昌的照片沒有與照片框的左右和下端
#   兩端對齊」）：小卡的照片一律「四邊貼齊照片框」——
#     1. clip_frame=True  → 遮罩改成**照片框自己的圓角矩形**（左右、下緣一律裁在框內），
#        照片再也不會像以前那樣「置中後上下各溢一半」而凸出框外、蓋到席次條；
#     2. bottom_row=y1    → 底緣釘在照片框的最後一列（含端點），與框底完全重合；
#     3. backdrop=True    → 去背照片的人物輪廓以外是透明的，光靠「畫布貼滿」
#        仍會透出底下的政黨純色（黃國昌左右兩側的青色就是這個），
#        所以先用同一張照片的臉部區域做一層**虛化背景**把框填滿，再疊人物。
#   參數都在下面 BACKDROP 一表；想「背景更亮／更糊」只改這裡。
BACKDROP = {
    "faceW": 0.55,       # 取樣區域：寬 = 照片寬 × 0.55
    "faceH": 0.42,       #           高 = 照片高 × 0.42
    "faceTop": 0.10,     #           上緣 = 照片高 × 0.10（大約落在額頭／眼睛）
    "blurRatio": 0.12,   # 高斯模糊半徑 = 框寬 × 0.12（框越寬糊得越多，比例一致）
    "blurMin": 2.0,      # 模糊半徑下限（px）
    "dim": 0.62,         # 亮度係數（<1 壓暗，避免虛化背景搶過人物）
}


def self_backdrop(cut, w, h, radius):
    """用同一張去背照片的「臉部區域」做一層虛化背景，把小卡照片框填滿。

    ★ 為什麼要做：主卡／小卡貼的都是**去背**（透明底）照片，人物輪廓以外是
      alpha=0。照片畫布雖然貼滿了框，但透出去的是底下的政黨純色 ——
      小框（149×153）裡左右各露出一條 10 px 上下的青色，
      看起來就是「照片沒有貼到框邊」。使用者 2026-11-29 回報的正是這個。

    做法：從原照片裁一塊以臉為中心的區域（BACKDROP 的 faceW/faceH/faceTop）、
    放大鋪滿整個框、高斯模糊、壓暗，再按框的圓角遮罩裁切。
    這樣框內四邊都是「這張照片自己的顏色」（膚色／髮色虛化），
    人物疊上去之後不會再看到純色邊條，也不會出現白色或黑色的硬底。
    """
    cw = max(1, int(cut.width * BACKDROP["faceW"]))
    ch = max(1, int(cut.height * BACKDROP["faceH"]))
    cx0 = max(0, cut.width // 2 - cw // 2)
    cy0 = max(0, min(int(cut.height * BACKDROP["faceTop"]), cut.height - ch))
    face = cut.crop((cx0, cy0, cx0 + cw, cy0 + ch)).convert("RGB")
    bg = face.resize((w, h), Image.LANCZOS)
    bg = bg.filter(ImageFilter.GaussianBlur(
        max(BACKDROP["blurMin"], w * BACKDROP["blurRatio"])))
    bg = ImageEnhance.Brightness(bg).enhance(BACKDROP["dim"]).convert("RGBA")
    bg.putalpha(rounded_mask(w, h, radius))
    return bg



def _seat_photo_box(x, y, w, h):
    """有席次條時，照片區的實際矩形（與 layers.js minorBlock / seatPhotoW 同算法）。

    h 是「方塊高度」（已扣掉卡片上下內距 / 8px），席次條吃掉下方 chipH+gap，
    第 3 名高卡的寬度還會按比例收窄（seatPhotoW）。
    """
    chip = max(SEAT_BAR["minH"], int(round(h * SEAT_BAR["hRatio"])))
    gap = max(4, int(round(h * SEAT_BAR["gapRatio"])))
    return {"x": x, "y": y, "w": w, "h": h - chip - gap}


# ---------------------------------------------------------------- 讀資料
def find_board_id(county):
    if os.path.isdir(os.path.join(BOARDS_DIR, county)):
        return county
    for d in sorted(os.listdir(BOARDS_DIR)):
        if d.endswith("-nomap"):
            continue
        try:
            board = load_board(d)
        except Exception:                                   # noqa: BLE001
            continue
        meta = board.get("meta", {})
        if meta.get("county") == county or meta.get("countyShort") == county:
            return d
    raise SystemExit("找不到縣市「%s」的看板" % county)


def load_board(board_id):
    path = os.path.join(BOARDS_DIR, board_id, "board.js")
    with open(path, encoding="utf-8") as f:
        s = f.read()
    return json.loads(s[s.index("{"): s.rindex("}") + 1])


def load_layout(board_id):
    path = os.path.join(BOARDS_DIR, board_id, "layout.json")
    if not os.path.isfile(path):
        raise SystemExit("缺 %s（先跑 render_boards.mjs --boards <id> --report）" % path)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- 貼圖
def rounded_mask(w, h, r, ss=4):
    """圓角矩形遮罩（ss× 超採樣後縮回，邊角抗鋸齒）。"""
    big = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(big).rounded_rectangle(
        [0, 0, w * ss - 1, h * ss - 1], radius=int(r * ss), fill=255)
    return big.resize((w, h), Image.LANCZOS)


def flat_fill_card(base, card, k):
    """把卡片那圈 6px 亮線抹掉：用卡片自己的底色重畫同一塊圓角矩形。

    ★ 為什麼需要：照片是**去背**的，人物輪廓以外是透明的，所以卡片原本畫的
      亮線會從透明處透出來 —— 即使照片已經貼到框外緣，人物旁邊仍會看到
      「一圈淺藍線」。使用者要求「完全覆蓋邊框、外面不要一圈藍框」，
      而透明處擋不住底下畫的東西，唯一辦法是**先把線擦掉**再貼照片。

    ★ 底色是純色（實測 KMT (47,107,216)、DPP (35,164,85) 整張卡片只有一個值），
      所以取樣一點重畫即可，不會出現色塊接縫。
      重畫範圍＝照片框那塊圓角矩形（比卡片路徑外擴 5／4／4 px、半徑 +5），
      圓心與卡片圓角重合，擦完的輪廓與後面貼的照片完全一致。
    """
    x0, x1, y1 = frame_of(card, k)
    y0 = int(round(card["y"] * k)) - FRAME_OUT_LEFT       # 上緣同樣外擴（卡片頂端那條線也擦掉）
    r = int(round(card["radius"] * k)) + FRAME_OUT_LEFT
    w, h = x1 - x0 + 1, y1 - y0 + 1
    fill = base.getpixel(((x0 + x1) // 2, y0 + int(h * 0.25)))
    base.paste(Image.new("RGBA", (w, h), fill),
               (x0, y0), rounded_mask(w, h, r))


def frame_of(card, k):
    """照片框（出圖 px，**左右與底都含端點**）。

    使用者 2026-11-28 給的桃園市座標：左卡 x 121–808、右卡 x 3031–3718、底 1345。
    卡片路徑本身是 126–804 / 1341 —— 差的 5 / 4 / 4 px 就是那圈 6px 亮線的外半邊，
    所以直接以「卡片路徑往外 5（左）／4（右）／4（底）」推得，不寫死桃園的數字。
    """
    x0 = int(round(card["x"] * k - FRAME_OUT_LEFT))
    x1 = int(round((card["x"] + card["w"]) * k + FRAME_OUT_RIGHT))     # 含
    y1 = int(round((card["y"] + card["h"]) * k + FRAME_OUT_BOTTOM))    # 含
    return x0, x1, y1


def place_photo(base, card, cut, k, zoom=1.0):
    """把去背照片**滿版**貼進一張卡片：完全覆蓋卡片（含原亮線區），上方任其溢出。

    card: {x, y, w, h, radius}（設計座標）  k: 設計 → 出圖倍率
    zoom: 額外放大係數（1 = 貼滿；>1 再放大）

    ★ 2026-11-28 使用者多次修正後定案：
      1. 擺位：x 121–808（含端點）、底 y 1345 —— 卡片路徑往外 5／4／4 px（亮線外半邊），
         由 `frame_of()` 從卡片路徑推得，不寫死桃園的數字。
      2. **上方任其溢出、不切人物**（頭頂冒出卡片上緣）。
      3. **★ bug 修正（使用者回報「有些候選人的卡片突然被截掉」）**：
         原本一律「寬度貼滿」，遇到**比卡片還寬**的照片（例如大頭照 0.79 vs 卡片 0.73），
         縮完的高度比卡片矮 → 底部對齊後頭頂上方會多出一截黨色，
         緊裁的照片（頭頂本來就貼著圖片上緣）看起來就像**頭被切掉一截**。
         改成 cover 口徑：
           · 照片比框瘦高（w/h ≤ 框的 w/h）→ 維持寬度貼滿，高度長出去、上方溢出；
           · 照片比框矮胖（w/h > 框的 w/h）→ 改**高度貼滿**，左右置中、超出的兩側裁掉
             （大頭照因此會填滿整張卡，頭頂切齊卡片上緣，看起來是「出框」而不是「被切」）。

    ★ 遮罩：**框的圓角矩形 ∪ 框上方同寬的直邊區** ——
      下緣與左右都被框住（矮胖照片超出框的兩側會被裁掉），上方不封口（頭頂可以冒出去）。
      半徑取卡片半徑 +5（圓心與卡片圓角重合，弧線剛好壓在原亮線外緣上）。
    """
    x0, x1, y1 = frame_of(card, k)
    y0 = int(round(card["y"] * k)) - FRAME_OUT_LEFT       # 框上緣
    fw, fh = x1 - x0 + 1, y1 - y0 + 1

    scale = max(fw / cut.width, fh / cut.height) * zoom
    pw, ph = max(1, int(round(cut.width * scale))), max(1, int(round(cut.height * scale)))
    photo = cut.resize((pw, ph), Image.LANCZOS)
    px = int(round(x0 + (fw - pw) / 2))                   # 水平置中（瘦高時 pw==fw）
    py = y1 - ph + 1                                      # 底緣含端點對齊 y1

    # 遮罩：框的圓角矩形 ∪ 框上方同寬的直邊（上不封口）。照片局部座標。
    r = int(round(card["radius"] * k)) + FRAME_OUT_LEFT
    fx0, fx1 = x0 - px, x1 - px
    fy0, fy1 = y0 - py, y1 - py
    mask = Image.new("L", (pw, ph), 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle([fx0, fy0, fx1, fy1], radius=r, fill=255)
    if fy0 > 0:
        d.rectangle([fx0, 0, fx1, fy0], fill=255)         # 溢出區：同寬直邊，頭頂不封口
    photo.putalpha(Image.fromarray(
        (np.array(photo.getchannel("A")).astype(np.uint16)
         * np.array(mask).astype(np.uint16) // 255).astype("uint8")))

    base.alpha_composite(photo, (px, py))
    return pw, ph, py                                     # 照片頂端的 y


# ---------------------------------------------------------------- 主流程
def main(argv=None):
    ap = argparse.ArgumentParser(description="把去背照片貼進看板主卡（測版）")
    ap.add_argument("county", nargs="?", default=None,
                    help="縣市名／看板 id；省略或 all ＝ 全部 22 縣市（不含全國看板）")
    ap.add_argument("--zoom", type=float, default=1.0,
                    help="照片額外放大係數（1=寬度貼滿；<1 左右留窄邊、頭頂溢更少）")
    ap.add_argument("--out", default=None, help="輸出檔路徑")
    ap.add_argument("--boards-dir", default=None,
                    help="看板產物目錄（預設 dist/boards；英文版用 dist/boards_en）")
    ap.add_argument("--png-dir", default=None,
                    help="看板底圖目錄（預設 dist/dist_png；英文版用 dist/dist_png_en）")
    ap.add_argument("--out-dir", default=None,
                    help="輸出目錄（預設 dist/dist_png_photo；英文版用 dist/dist_png_photo_EN）")
    args = ap.parse_args(argv)

    global BOARDS_DIR, PNG_DIR, OUT_DIR
    if args.boards_dir:
        BOARDS_DIR = os.path.abspath(args.boards_dir)
    if args.png_dir:
        PNG_DIR = os.path.abspath(args.png_dir)
    if args.out_dir:
        OUT_DIR = os.path.abspath(args.out_dir)

    target = (args.county or "").strip()
    all_mode = (not target) or target.lower() in ("all", "全部")
    national = all_mode or target in ("全國", "全国", "national", "2026-national")
    national2 = (all_mode or
                 target in ("全國2", "全国2", "national2", "2026-national2"))
    if all_mode:
        board_ids = [d for d in sorted(os.listdir(BOARDS_DIR))
                     if not d.endswith("-nomap") and d != NATIONAL_BOARD
                     and d != NATIONAL2_BOARD
                     and os.path.isfile(os.path.join(BOARDS_DIR, d, "board.js"))]
    elif national or national2:
        board_ids = []
    else:
        board_ids = [find_board_id(target)]
    rc = 0
    for bid in board_ids:
        rc = compose_one(bid, args) or rc
    if national:
        rc = compose_national(args) or rc
    if national2:
        rc = compose_national(args, board_id=NATIONAL2_BOARD,
                              png_name=NATIONAL2_PNG) or rc
    return rc


def flat_fill_block(base, rect, k, radius, pad_out=2, fill=None):
    """把占位框那圈 2px 亮線（rgba(255,255,255,0.28)）擦掉再貼照片。

    與主卡的 `flat_fill_card()` 同一個道理：照片是**去背**的，人物輪廓以外
    是透明的，底下那圈亮線會從透明處透出來 —— 看起來就是「照片外面還有
    一圈淺色框」。占位框的底色是政黨純色，取樣一點重畫即可，不會有色塊接縫。

    pad_out：亮線是「置中描邊 2px」→ 路徑外約 1px（1.5× 出圖 1.5px），
             往外擦 2px 剛好蓋掉；擦出來的這 2px 仍是政黨色，
             與卡片底色相同，所以看不出痕跡。

    fill：直接指定底色（不取樣）。給「得票率過低」的淺灰占位框用 ——
          那種框內部是灰底＋灰人形，取樣點會抓到人形那塊，重畫出來
          是一片淺灰墊子（使用者 2026-11-29：「把背景改為無黨籍的灰色」）。
    """
    x0 = int(round(rect["x"] * k)) - pad_out
    y0 = int(round(rect["y"] * k)) - pad_out
    x1 = int(round((rect["x"] + rect["w"]) * k)) + pad_out
    y1 = int(round((rect["y"] + rect["h"]) * k)) + pad_out
    w, h = x1 - x0 + 1, y1 - y0 + 1
    if fill is None:
        fill = base.getpixel((int(round((rect["x"] + rect["w"] / 2.0) * k)),
                              int(round((rect["y"] + rect["h"] * 0.22) * k))))
    base.paste(Image.new("RGBA", (w, h), fill),
               (x0, y0), rounded_mask(w, h, int(round(radius * k)) + pad_out))


def ink_head_span(cut, ratio=0.55):
    """人物頭部（墨跡上緣起 55% 高度內）的最大水平跨度，px。

    與 prepare_candidate_photos.head_info 同口徑（manifest 的 head_w 就是它）。
    回傳 0 = 量不出來（全透明等），呼叫端要退回 cover 行為。
    """
    a = np.array(cut.getchannel("A"))
    rows = np.where((a > 128).any(axis=1))[0]
    if rows.size == 0:
        return 0
    top, bot = int(rows.min()), int(rows.max())
    ink_h = bot - top + 1
    best = 0
    for row in a[top: top + max(1, int(ink_h * ratio))]:
        xs = np.where(row > 128)[0]
        if xs.size:
            best = max(best, int(xs.max() - xs.min() + 1))
    return best


def place_in_rect(base, rect, cut, k, radius=14, mode="cover", bottom_row=None,
                  fill_head=False, clip_frame=False, top_overflow=True,
                  backdrop=False, pad_out=0):
    """把去背圖貼進一個矩形（設計座標）並圓角裁切；cover/contain 可選。

    ★ 端點慣例與主卡一致（`frame_of()` 是「含端點」）：矩形的右緣／下緣
      各多算 1px —— 也就是「下邊界 y」是**不含**的那一條線。
      實例：全國看板民眾黨小卡的照片區設計值 y 1276 高 101 → 下邊界
      1377×1.5 = 2065.5，取整 2066（含端點的最後一列像素）。
      用 `round(h*k)` 會得到 2065，少 1px、跟席次條之間留一條縫。

    ★ bottom_row（2026-11-29 使用者指定）：**底部對齊**而非垂直置中。
      照片比框瘦高時（例如黃國昌 715×1036，縮到框寬 139 後高 201 > 框高 153），
      cover 縮完再置中會上下各溢 24px —— 底緣落到 2090，**蓋掉席次條**
      （席次條頂約 2078）。傳入 bottom_row（含端點的像素行）就把底緣釘在那裡，
      頭頂往上冒，與主卡「上方任其溢出」同一套規矩。

    ★ fill_head（2026-11-29 使用者指定「黃國昌左右兩側沒填滿」）：**頭部滿版**。
      cover 只保證「圖的畫布」填滿框寬；人物本身窄（頭寬只占畫布 90%、
      西裝要到最後幾列才到邊），小框裡左右兩側整片黨色，看起來像沒貼滿。
      改成：縮放係數再取 max(cover, 框寬 ÷ 頭部跨度) —— 讓**頭**填滿框寬。

    ★ clip_frame / top_overflow / backdrop（2026-11-29 第二輪，使用者回報
      「司法正義黨、黃國昌的照片沒有與照片框的左右和下端對齊」）：
      · clip_frame=True  遮罩改用**照片框自己的圓角矩形**：左右兩側與下緣
                         一律裁在框內，照片不可能再凸出框外（以前只有
                         fill_head 且 pw>w 時才裁，其餘一律用照片自己的
                         圓角矩形 → 置中後上下各溢一半、甚至蓋住席次條）。
                         實測司法正義黨剪影：框高 153、剪影 cover 後 185，
                         置中讓底緣落到 2082，比框底 2066 多出 16px。
      · top_overflow    clip_frame 時上緣要不要封口：人物照要（頭頂可以冒出框，
                        沿用「不切人物」的規矩）；灰階剪影不要（剪影沒有頭頂
                        可言，凸出去只是多一塊灰方塊）。
      · backdrop        True → 先鋪一層 `self_backdrop()` 的虛化背景再疊人物，
                        把去背照片的透明區填掉，框內不會再透出政黨純色。
      · pad_out         貼圖區往外擴幾 px（預設 0）。占位框那圈 2px 亮線是「置中
                        描邊」，路徑外還有約 1px 落在框外；`flat_fill_block()`
                        已經往外擦了 2px（擦成政黨色），若不跟著外擴，照片與框之間
                        就會留一圈 1–2px 的政黨色細線（實測修完仍有 72 個青色像素，
                        全部是沿著框緣那一圈）。傳 2 = 照片蓋到框的外緣。
                        圓角半徑同步 +pad_out，弧線才與擦掉的那圈完全重合。
    """
    x0 = int(round(rect["x"] * k)) - pad_out
    y0 = int(round(rect["y"] * k)) - pad_out
    x1 = int(round((rect["x"] + rect["w"]) * k)) + pad_out      # 含
    y1 = int(round((rect["y"] + rect["h"]) * k)) + pad_out      # 含
    radius = int(round(radius * k)) + pad_out if pad_out else int(radius * k)
    #（pad_out=0 時維持原本的 int(radius*k) 口徑，其餘場次的圓角一 px 都不動）
    w = max(1, x1 - x0 + 1)
    h = max(1, y1 - y0 + 1)
    if mode == "contain":
        s = min(w / cut.width, h / cut.height)
    else:
        s = max(w / cut.width, h / cut.height)
    if fill_head:
        span = ink_head_span(cut)
        if span > 0:
            s = max(s, w / float(span))               # 頭填滿框寬（≥ cover）
    pw = max(1, int(round(cut.width * s)))
    ph = max(1, int(round(cut.height * s)))
    photo = cut.resize((pw, ph), Image.LANCZOS)
    px = x0 + (w - pw) // 2
    if bottom_row is not None:
        py = int(bottom_row) + pad_out - ph + 1       # 底緣含端點釘在 bottom_row
    else:
        py = y0 + (h - ph) // 2
    if clip_frame:
        # 框形遮罩：左右與下緣一律裁在照片區之內（照片框就是邊界）。
        # 上緣依 top_overflow 決定要不要封口（人物照不封、剪影封）。
        fx0, fx1 = x0 - px, x1 - px
        fy0, fy1 = y0 - py, y1 - py
        m = Image.new("L", (pw, ph), 0)
        d = ImageDraw.Draw(m)
        d.rounded_rectangle([fx0, fy0, fx1, fy1], radius=radius, fill=255)
        if top_overflow and fy0 > 0:
            d.rectangle([fx0, 0, fx1, fy0], fill=255)
    elif fill_head and pw > w:
        # 滿版側溢：遮罩＝照片區的圓角矩形 ∪ 其上方同寬直邊（頭頂不封口）。
        # 兩側超出照片區的部分（西裝）裁掉；頭頂可以冒出照片區上緣。
        fx0, fx1 = x0 - px, x1 - px
        fy0, fy1 = y0 - py, y1 - py
        m = Image.new("L", (pw, ph), 0)
        d = ImageDraw.Draw(m)
        d.rounded_rectangle([fx0, fy0, fx1, fy1], radius=radius, fill=255)
        if fy0 > 0:
            d.rectangle([fx0, 0, fx1, fy0], fill=255)
    else:
        m = rounded_mask(pw, ph, radius)
    photo.putalpha(Image.fromarray(
        (np.array(photo.getchannel("A")).astype(np.uint16)
         * np.array(m).astype(np.uint16) // 255).astype("uint8")))
    if backdrop:
        # 先鋪虛化背景（同一張照片的臉部區域），框內才不會透出政黨純色。
        base.alpha_composite(self_backdrop(cut, w, h, radius), (x0, y0))
    base.alpha_composite(photo, (px, py))


def compose_national(args, board_id=NATIONAL_BOARD, png_name="全國.png"):
    """全國看板：主卡貼黨主席照片，第 3 名（民眾黨）貼主席，
    無黨籍與司法改革黨（司法正義黨）小卡貼「得票率過低」的灰階人形剪影。

    ★ 2026-11-29：「全國2」（村里圖主圖版，board 2026-national2）沿用同一套
      貼圖邏輯 —— 版式/候選人與 2026-national 完全同源，只有兩張地圖不同，
      所以卡片幾何、黨主席照片、席次條座標全部通用，傳入 board_id 與
      png_name（全國2.png）即可；layout.json 優先讀自己的，缺了退回全國版。
    """
    board = load_board(board_id)
    meta = board.get("meta", {})
    year = meta.get("year") or 2026
    base_path = os.path.join(PNG_DIR, str(year), png_name)
    if not os.path.isfile(base_path):
        print("  [skip] %s 缺底圖 %s" % (png_name, base_path))
        return 1
    if os.path.isfile(os.path.join(BOARDS_DIR, board_id, "layout.json")):
        layout = load_layout(board_id)
    else:
        layout = load_layout(NATIONAL_BOARD)
    els = layout.get("elements", {})
    cards = {c["name"]: c["rect"] for c in els.get("cards", [])}
    ranked = sorted(board.get("candidates") or [],
                    key=lambda c: c.get("votes") or 0, reverse=True)
    base = Image.open(base_path).convert("RGBA")
    k = base.width / DESIGN_W
    print("%s（%s）×%.2f  %dx%d" % (png_name, board_id, k, base.width, base.height))

    # 1) 左右主卡：第 1／2 名（政黨）→ 黨主席照片
    for i, slot in enumerate(CARDS):
        if i >= len(ranked):
            break
        cand = ranked[i]
        leader = cand.get("leader") or ""
        cut_path = os.path.join(CUT_DIR, leader + ".png") if leader else ""
        if not leader or not os.path.isfile(cut_path):
            print("  [skip] %s：缺黨主席去背圖（%s）" % (slot, leader or "無"))
            continue
        card = dict(cards[slot])
        card.setdefault("radius", 40)
        cut = Image.open(cut_path).convert("RGBA")
        flat_fill_card(base, card, k)
        place_photo(base, card, cut, k, args.zoom)
        print("  [貼] %-5s %-4s %s" % (slot.split("/")[0], cand.get("partyShort", ""),
                                      leader))

    # 2) 第 3 名高卡 + 第 4 名起小卡：有黨主席貼主席照片；無黨籍貼 low_pct 剪影。
    mcards = els.get("minorCards") or []
    low = os.path.join(BOARD, "dist", "assets", "share", "low_pct.png")
    low_img = Image.open(low).convert("RGBA") if os.path.isfile(low) else None

    # ★ 2026-11-29 第三輪（真正病灶）：照片框的內距要跟**引擎**用同一組，
    #   不能寫死 14／92。全國看板的 meta.layout.minors 把 padL 覆寫成 10
    #   （padR 12、groupGap 16，見 src/boards/2026-national/meta.json），
    #   layers.js 的 drawSmall 是 `x + m.padL` —— 也就是方塊左緣在 r.x+10。
    #   貼圖腳本原本寫死 14 → 照片框整體右偏 4 個設計 px（出圖 6px），
    #   於是「司法正義黨的剪影旁邊多一圈政黨色、右側又壓到卡片留白」。
    #   這裡改成從 board 的 meta 讀覆寫值，缺項才退回 Layout 的預設。
    mo = ((meta.get("layout") or {}).get("minors") or {})
    pad_small = mo.get("padL", MINOR_PADL)
    pad_big = (mo.get("big") or {}).get("padL", BIG_PADL)
    mblk = dict(MINOR_BLOCK)
    mblk.update(mo.get("block") or {})
    mbig = (mo.get("big") or {})
    print("  [內距] 小卡 padL=%g 方塊 %gx%g｜高卡 padL=%g"
          % (pad_small, mblk["w"], mblk["h"], pad_big))

    def leader_cut(party):
        c = next((x for x in (board.get("candidates") or [])
                  if x.get("party") == party), None)
        leader = (c or {}).get("leader") or ""
        p = os.path.join(CUT_DIR, leader + ".png") if leader else ""
        return leader, (Image.open(p).convert("RGBA")
                        if leader and os.path.isfile(p) else None)

    for item in mcards:
        name = str(item.get("name", ""))
        if ":" not in name:
            continue
        kind, party = name.split(":", 1)
        r = item.get("rect")
        if not r:
            continue
        blkH = r["h"] - 8                       # 有席次條：方塊吃满卡片高度
        if kind == "big":
            blkW = blkH * CARD_ASPECT
            chip = max(SEAT_BAR["minH"], int(round(blkH * SEAT_BAR["hRatio"])))
            gap = max(4, int(round(blkH * SEAT_BAR["gapRatio"])))
            blkW = int(round((blkH - chip - gap) * (blkW / blkH)))   # seatPhotoW
            block = _seat_photo_box(r["x"] + pad_big,
                                    r["y"] + (r["h"] - blkH) / 2.0,
                                    blkW, blkH)
            radius = mbig.get("blockRadius", 13)
        elif kind == "small":
            block = _seat_photo_box(r["x"] + pad_small,
                                    r["y"] + (r["h"] - blkH) / 2.0,
                                    mblk["w"], blkH)
            radius = mblk["radius"]
        else:
            continue
        # ★ 2026-11-29 第四輪（使用者指定：「司法正義黨的頭頂被截掉了，把照片框的
        #   高寬比調成無黨籍的比例，寬度不變、調整高度」）：
        #   小卡的照片區是 92×101（0.911），比 low_pct 剪影原圖 960×1280（0.75）
        #   **寬扁**；cover 只能把上下各裁一截 —— 實測上緣被切 34px，頭頂整片削平。
        #   無黨籍高卡的照片區 137×188 正好是 CARD_ASPECT（452:620 = 0.729），
        #   剪影幾乎不需要裁切。這裡照同一把尺：寬度沿用 mblk.w = 92，
        #   高度 = 92 ÷ 0.729 ≈ 126.2，**底緣不動（仍釘在席次條上方）、往上長**，
        #   中間那截本來是卡片上方的空白（地圖框底 1230 < 新上緣 1251），不會壓東西。
        #   只套在剪影（low_pct）那幾張；黃國昌的照片框維持原尺寸（未指定）。
        if kind == "small" and party in SILHOUETTE_PARTIES:
            h_old = block["h"]
            h_lock = block["w"] / CARD_ASPECT
            block = dict(block, y=block["y"] + block["h"] - h_lock, h=h_lock)
            print("  [比例] %-4s 照片框高度 %.0f → %.1f（高寬比 0.729，同無黨籍；"
                  "底緣不動、往上長）" % (party, h_old, block["h"]))
        leader, cut = leader_cut(party)
        # ★ 2026-11-29（使用者指定）：照片框 x 覆蓋（見檔頭 NATIONAL_FRAME_OVERRIDE）。
        #   只改水平位置與寬度，y／高／底界沿用上面算出的值。
        # ★ 英文版（meta.lang == 'en'）：全國看板小卡帶改用英文 layout（smallMax=1，
        #   民眾黨小卡位置不同），黃國昌的 1951–2099 手工覆蓋是中文版實測值，不套用。
        ov = None if meta.get("lang") == "en" else NATIONAL_FRAME_OVERRIDE.get(party)
        if ov:
            px0, px1 = ov
            # place_in_rect 的 x1 = round((x+w)*k) 是「含端點」的最後像素列，
            # 所以設計寬 = (px1-px0)/k（不是 +1）——否則右緣會多出 1px。
            block = dict(block, x=px0 / k, w=(px1 - px0) / k)
            print("  [框覆蓋] %-4s 照片框 x %d–%d（寬 %dpx，出圖 px）"
                  % (party, px0, px1, px1 - px0 + 1))
        if cut is not None:
            flat_fill_block(base, block, k, radius)   # 擦掉占位框亮線
            # ★ 2026-11-29 第二輪（使用者回報「黃國昌的照片沒有與照片框的左右和
            #   下端對齊」）：底緣改釘在**照片框自己的最後一列**（含端點），
            #   不再 +1 —— 之前 +1 是沿用使用者給的「y 下界 2067」，
            #   但框的最後一列其實是 2066，多出來那 1px 就是「沒有對齊」的最底邊。
            #   clip_frame：左右與下緣一律裁在框內；頭頂照舊可以冒出框。
            # ★ 2026-11-29 第三輪（使用者指定「黃國昌背景改回原本的青色」）：
            #   不再鋪虛化背景（backdrop=False）—— 人物輪廓外的透明區
            #   就透出政黨純色（民眾黨青 #00A89C），也就是原本那一版。
            #   想改回虛化背景只要把 backdrop 打開（self_backdrop／BACKDROP 都在上面）。
            y_bottom = int(round((block["y"] + block["h"]) * k))     # 框最後一列（含）
            place_in_rect(base, block, cut, k, radius=radius, mode="cover",
                          bottom_row=y_bottom, fill_head=True,
                          clip_frame=True, top_overflow=True, backdrop=False,
                          pad_out=2)
            print("  [貼] %-5s %-4s %s（照片框 %dx%d@%.0f,%.0f，底 y=%d，四邊貼齊）"
                  % (kind, party, leader, block["w"], block["h"],
                     block["x"], block["y"], y_bottom))
        # ★ 2026-11-29（使用者指定）：司法改革黨／司法正義黨的照片用無黨籍的
        #   同一款（low_pct 灰階人形剪影）—— 小黨沒有黨主席照片，與無黨籍
        #   同一套「得票率過低」剪影。
        # ★ 2026-11-29 第二輪（使用者回報「司法正義黨的剪影沒有與框對齊」）：
        #   原本沒傳 bottom_row、也沒裁框 → 剪影 cover 後高 185、比框高 153，
        #   置中讓它上下各凸 16px（底緣 2082，越過框底 2066、壓到席次條）。
        #   現在：底緣釘框底、左右與下緣裁在框內、上緣也封口（剪影沒有「頭頂」，
        #   凸出去只會多一塊灰方塊）→ 四邊完全貼齊照片框。
        elif party in SILHOUETTE_PARTIES and low_img is not None:
            flat_fill_block(base, block, k, radius)   # 擦掉占位框亮線
            y_bottom = int(round((block["y"] + block["h"]) * k))
            place_in_rect(base, block, low_img, k, radius=radius, mode="cover",
                          bottom_row=y_bottom, clip_frame=True,
                          top_overflow=False, pad_out=2)
            print("  [貼] %-5s %-4s → low_pct 剪影（照片框 %dx%d@%.0f,%.0f，"
                  "底 y=%d，四邊貼齊）"
                  % (kind, party, block["w"], block["h"], block["x"], block["y"],
                     y_bottom))

    out = args.out or os.path.join(OUT_DIR, str(year), png_name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    rgb = base.convert("RGB")
    for attempt in (1, 2, 3):
        try:
            tmp = out + ".tmp.png"
            rgb.save(tmp, "PNG", optimize=True)
            os.replace(tmp, out)
            break
        except OSError as e:
            if attempt == 3:
                print("  [fail] 存檔失敗 %s：%s" % (out, e))
                return 1
            time.sleep(2)
    print("→ %s  %dx%d" % (out, rgb.width, rgb.height))
    return 0


def compose_minors(base, layout, k):
    """小卡帶（第 3 名起）也貼照片：占位框幾何取自 layout.json 的 minorCards。

    ★ 2026-11-29（需求）：「花蓮魏嘉賢是有圖片的」—— 之前只貼左右主卡，
      第 3 名高卡與窄卡一律是空的黨色方塊／剪影。這裡照 minors 的內距規則
      算出每張卡的照片框（窄卡 92×118、高卡 240 高 × 452:620），把去背圖
      cover 貼進去；沒有去背圖的（例如未參選前二的其他人）保持原樣。

    ★ 2026-11-29（使用者回報「彰化第 3 名照片位置太靠下方」）：
      原本 cover 後**上下各溢一半**（`place_in_rect` 預設置中）。照片比框瘦高
      時（邱建富 326×569，框 263×360）溢出 47+47px，硬切的身體就吊在占位框
      下緣外、甚至跑出卡片 —— 實測彰化是全 22 場唯一「照片上下都溢出卡片」的
      一場（上溢 11px、下溢 11px，其餘場次都在卡片內縮 18–34px）。
      改成與主卡同一套規矩：**底緣釘在占位框底緣**（`bottom_row`），多出來的高度
      全部往上冒（頭頂出框），身體不會再垂到框外。
    """
    cards = (layout.get("elements") or {}).get("minorCards") or []
    n_pasted = 0
    for item in cards:
        name = str(item.get("name", ""))
        rect = item.get("rect") or {}
        if ":" not in name or not rect:
            continue
        kind, who = name.split(":", 1)
        if who in MINOR_NO_PHOTO:
            print("  [略] %-5s %-6s 指定不貼照片（保留引擎的「得票率過低」剪影）"
                  % (kind, who))
            continue
        cut_path = os.path.join(CUT_DIR, who + ".png")
        if not os.path.isfile(cut_path):
            continue
        cut = Image.open(cut_path).convert("RGBA")
        if kind == "big":
            bh = rect["h"] - BIG_PADV * 2
            bw = bh * CARD_ASPECT
            block = {"x": rect["x"] + BIG_PADL, "y": rect["y"] + BIG_PADV,
                     "w": bw, "h": bh}
            radius = BIG_BLOCK_RADIUS
        elif kind == "small":
            block = {"x": rect["x"] + MINOR_PADL,
                     "y": rect["y"] + (rect["h"] - MINOR_BLOCK["h"]) / 2.0,
                     "w": MINOR_BLOCK["w"], "h": MINOR_BLOCK["h"]}
            radius = MINOR_BLOCK["radius"]
        else:                                   # others（清單格）沒有照片框
            continue
        # 框底：預設取占位框自己的底色；名單內的人（得票率過低的灰底＋灰人形
        # 占位框，取樣會抓到人形）直接指定無黨籍灰。
        flat_fill_block(base, block, k, radius,
                        fill=(MINOR_IND_GRAY if who in MINOR_GRAY_FILL else None))
        # 底緣釘在占位框底緣（含端點那一列），避免硬切線垂到框外／卡片外
        bottom_row = int(round((block["y"] + block["h"]) * k))
        # ★ 2026-11-29（使用者回報「臺北第 3 名照片寬度不對、沒貼合照片框」）：
        #   clip_frame=True —— 遮罩改成**照片框自己的圓角矩形**（左右、下緣一律
        #   裁在框內），照片畫布不會再凸出框外（唐新民 268×402 對 262×360 的框，
        #   原本上下各凸 14／18px，看起來像照片比框寬）；頭頂照舊可以冒出上緣
        #   （top_overflow），與主卡同一套規矩。
        #   fill_head：素材人物比畫布窄的人（見 MINOR_FILL_HEAD）讓頭填滿框寬。
        #   pad_out=2：**照片要蓋住框線**（不是躺在框內）——占位框那圈 2px 亮線
        #   是置中描邊，路徑外還約 1px；`flat_fill_block()` 已往外擦 2px，
        #   貼圖區同步外擴 2px，照片的邊才會與擦掉的範圍完全重合，
        #   框緣不會再留一圈黨色細線（使用者 2026-11-29：「照片要覆蓋邊框」）。
        place_in_rect(base, block, cut, k, radius=radius, mode="cover",
                      bottom_row=bottom_row, clip_frame=True, top_overflow=True,
                      fill_head=(who in MINOR_FILL_HEAD), pad_out=2)
        n_pasted += 1
        print("  [貼] %-5s %-6s 框 %.0fx%.0f@%.0f,%.0f 底 %d（釘框底）"
              % (kind, who, block["w"], block["h"], block["x"], block["y"],
                 bottom_row))
    return n_pasted


def compose_one(board_id, args):
    board = load_board(board_id)
    meta = board.get("meta", {})
    county = meta.get("county") or board_id
    year = meta.get("year") or 2026

    base_path = os.path.join(PNG_DIR, str(year), county + ".png")
    if not os.path.isfile(base_path):
        print("  [skip] %s 缺底圖 %s（先跑 render_boards.mjs --boards %s）"
              % (county, base_path, board_id))
        return 1

    ranked = sorted(board.get("candidates") or [],
                    key=lambda c: c.get("votes") or 0, reverse=True)
    layout = load_layout(board_id)
    cards = {c["name"]: c["rect"] for c in layout["elements"]["cards"]}

    base = Image.open(base_path).convert("RGBA")
    k = base.width / DESIGN_W
    print("%s（%s）×%.2f  %dx%d" % (county, board_id, k, base.width, base.height))

    for i, slot in enumerate(CARDS):
        if i >= len(ranked):
            break
        cand = ranked[i]
        name = cand["name"]
        cut_path = os.path.join(CUT_DIR, name + ".png")
        if not os.path.isfile(cut_path):
            print("  [skip] %s：缺去背圖（先跑 prepare_candidate_photos.py）" % name)
            continue
        card = dict(cards[slot])
        card.setdefault("radius", 40)
        cut = Image.open(cut_path).convert("RGBA")
        flat_fill_card(base, card, k)          # 先擦掉卡片那圈亮線（透明處會透出來）
        pw, ph, top = place_photo(base, card, cut, k, args.zoom)
        x0, x1, y1 = frame_of(card, k)
        rising = max(0, int(round(card["y"] * k)) - top)      # 冒出卡片上緣多少
        print("  [貼] %-5s %-4s %-4s 框 x %d–%d（寬 %d）底 %d ｜ 照片 %d×%d，"
              "頂端 y=%d，冒出卡片上緣 %d px"
              % (slot.split("/")[0], cand.get("partyShort", "")[:4], name,
                 x0, x1, x1 - x0 + 1, y1, pw, ph, top, rising))

    # 小卡帶（第 3 名起）：有去背圖就貼，讓整排卡片都是真人照片
    compose_minors(base, layout, k)

    out = args.out or os.path.join(OUT_DIR, str(year), county + ".png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    rgb = base.convert("RGB")
    for attempt in (1, 2, 3):             # Windows 偶發檔案鎖（預覽面板／掃描），隔 2s 重試
        try:
            tmp = out + ".tmp.png"
            rgb.save(tmp, "PNG", optimize=True)
            os.replace(tmp, out)
            break
        except OSError as e:
            if attempt == 3:
                print("  [fail] 存檔失敗 %s：%s" % (out, e))
                return 1
            time.sleep(2)
    print("→ %s  %dx%d" % (out, rgb.width, rgb.height))
    return 0


if __name__ == "__main__":
    sys.exit(main())
