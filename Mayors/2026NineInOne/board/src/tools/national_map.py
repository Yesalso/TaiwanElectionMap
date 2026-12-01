# -*- coding: utf-8 -*-
"""national_map.py —— 2026 九合一「全國看板（政黨版圖）」的統一配置表。

★ 唯一真值來源：兩張全國地圖的來源路徑、裁切規則、圖例配色、政黨對照
  （繁體全稱 → 引擎政黨 key）、黨主席、版面常數。
  build_national_assets.py（素材）與 _gen_national.py（建看板）都讀這裡。

★★ 這一版是從 Mayors/2022NineInOne/board（2022 全國看板）移植過來的
   （2026-11-28），版式、繪製與引擎完全共用，差別只有三件事：

   | 項目       | 2022 版                          | 2026 版（本檔）                     |
   |------------|----------------------------------|-------------------------------------|
   | 縣市圖     | map/2022县市.png（不透明底）      | map/tw2024_county.png（透明底）      |
   | 鄉鎮圖     | map/2022…鄉鎮市區得票率.png       | map/tw2024_township.png（透明底）    |
   | 黨主席     | 朱立倫／蔡英文／柯文哲            | **鄭麗文／賴清德／黃國昌**           |
   | 頁眉右側   | 時任總統 蔡英文                   | **時任總統 賴清德**                  |

   ★ 兩張來源圖已經是「透明底 RGBA」（alpha 只有 0／255），所以 2022 版的
     「底色轉透明／挖掉大陸輪廓／黑線轉白」三道處理全部不需要 ——
     只要裁到兩張圖共同的墨跡外框（框＝圖，contain 後不留白邊）。
   ★ 2022 版的黑線轉白是為了讓純黑界線在深色底上浮出來；這批圖的界線
     本來就是白色，原樣保留即可（改了反而會變粗、變糊）。
"""
import ast
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import county_map as CM           # noqa: E402  只借 ROOT／21 縣市表／小黨色票

# ---------------------------------------------------------------- 路徑
ROOT = CM.ROOT                                   # board/
BASE = CM.NINE_2026                              # Mayors/2026NineInOne

# 來源：2026 九合一得票率成果圖（縣市級／鄉鎮市區級，全台單張）。
# 2026-11-29（需求）：改用這兩張已完成的地圖（自帶圖例／標題／離島放大圖）。
# 這兩張是不透明底圖（底色 #323232），build_national_assets.py 會把底色
# 摳成透明，貼到看板的深色底／街景上才不會出現兩個灰方塊。
MAP_COUNTY_SRC = os.path.join(BASE, "map", "2026九合一_县市得票率地图.png")
MAP_TOWN_SRC = os.path.join(BASE, "map", "2026九合一_乡镇市区得票率地图.png")

OUT_ASSETS = os.path.join(ROOT, "dist", "assets", "national")
OUT_COUNTY = os.path.join(OUT_ASSETS, "county.png")
OUT_TOWN = os.path.join(OUT_ASSETS, "town.png")
OUT_LEGEND = os.path.join(OUT_ASSETS, "legend.png")
OUT_META = os.path.join(OUT_ASSETS, "maps.json")   # 成品尺寸／裁切框，給建看板用

# 字型：與看板同一支（源石黑體 TW Heavy）；找不到才退回微軟正黑粗體
FONT_CANDIDATES = [
    r"C:\Users\Windows\AppData\Local\Microsoft\Windows\Fonts\gensekigothictw-heavy.ttf",
    r"C:\Windows\Fonts\msjhbd.ttc",
]

# ---------------------------------------------------------------- 裁切
# 來源圖 alpha 只有 0／255（透明底），所以「墨跡」＝ alpha > ALPHA_MIN。
# 取「整列／整行墨跡像素數 > BBOX_MIN_INK」的範圍當外框，避免零星小島點
# 把畫布拉回整張來源圖；再往外留 CROP_PAD（往內縮會切到台灣最北／最南端）。
ALPHA_MIN = 16
BBOX_MIN_INK = 40
CROP_PAD = 8

# 兩張來源圖同畫布、同座標，實測墨跡外框逐像素相同（x231..3112 / y295..4163），
# 但為了「以後換圖也不會走鐘」，仍然照 2022 版的做法取兩者的聯集。
SHARED_CROP = True

# ---------------------------------------------------------------- 圖例色階
# 地圖填色來自 Precident/color.txt（35% 起、5% 一階，深＝得票率高），
# 圖例直接讀這個檔，畫出四家各自的色階；除黨名與頂部比例尺外不加任何文字。
COLOR_TXT = r"D:\Windows\TaiwanElection\Precident\color.txt"
# color.txt 的組別索引（由上而下）：0 無黨籍／1 國民黨／2 民進黨／3 新黨／
# 4 宋楚瑜／5 民眾黨
RAMP_GROUP = {"中國國民黨": 1, "民主進步黨": 2, "台灣民眾黨": 5, "無黨籍": 0}
# 圖例顯示順序（沿用 2022：國民黨 → 民進黨 → 民眾黨 → 無黨籍）
LEGEND_PARTIES = ["中國國民黨", "民主進步黨", "台灣民眾黨", "無黨籍"]

LEGEND_BOX = {"x": 1600, "y": 62, "w": 480, "h": 118}
LEGEND_SCALE = 2            # 2× 繪製（960×236），contain 進 480×118 仍清楚
LEGEND_TICK_STEP = 2        # 每 2 階標一次 = 每 10 個百分點（35／45／55…）


def load_ramps():
    """讀 color.txt（Python 串列字面）→ {政黨: [(上限%, "#RRGGBB"), …]}。"""
    with open(COLOR_TXT, encoding="utf-8") as f:
        text = f.read()
    lines = [ln for ln in text.splitlines() if not ln.strip().startswith("#")]
    stops = ast.literal_eval("\n".join(lines).split("=", 1)[1])
    return {p: stops[RAMP_GROUP[p]] for p in LEGEND_PARTIES}


def all_ramp_colors():
    """color.txt 裡所有組的階色（＝地圖上合法的填色）。

    2026 版不去背，用不到；留著是給「以後換回不透明底圖」時直接沿用，
    以及 map_audit 之類的工具核對填色是否合法。
    """
    with open(COLOR_TXT, encoding="utf-8") as f:
        text = f.read()
    lines = [ln for ln in text.splitlines() if not ln.strip().startswith("#")]
    stops = ast.literal_eval("\n".join(lines).split("=", 1)[1])
    out = set()
    for group in stops:
        for _, hexv in group:
            h = hexv.lstrip("#")
            out.add((int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)))
    return out


# ---------------------------------------------------------------- 政黨對照
# 繁體全稱 → (引擎 partyShort, 英文全稱)
# 引擎只認得 KMT／DPP／TPP（有黨徽）、IND（無黨籍圓標）；沒有黨徽素材的
# 小黨一律寫 'OTH'，顏色走 candidates[].color（見 county_map.PARTY_COLOR）。
PARTY_SHORT = {
    "中國國民黨": ("KMT", "Kuomintang"),
    "民主進步黨": ("DPP", "Democratic Progressive Party"),
    "台灣民眾黨": ("TPP", "Taiwan People's Party"),
    "無黨籍": ("IND", "Independent"),
    "其他政黨": ("OTH", "Others"),
}

# 沒有預設政黨色／沒有黨徽的政黨主色（寫成 candidates[].color，
# 引擎用 Theme.fromColor 推導亮暗階）。OTH 也不能落到 ind 灰。
PARTY_COLOR = {
    "其他政黨": "#5f6779",
}

# ★ 2026 黨主席（2026-11-28 使用者指定）：
#   中國國民黨＝鄭麗文、民主進步黨＝賴清德、台灣民眾黨＝黃國昌。
#   主卡的大字姓名印的是黨主席，黨名留在政黨標籤（chip）上；
#   無黨籍／其他政黨沒有單一負責人 → 不列，副行留白。
PARTY_LEADER = {
    "中國國民黨": "鄭麗文",
    "民主進步黨": "賴清德",
    "台灣民眾黨": "黃國昌",
}

# ★ 2026-11-29（使用者指定）：無黨籍排第 3（高卡）、台灣民眾黨排第 4（小卡）。
#   第 3 名起預設依得票數排（民眾黨票數比無黨籍少），這裡用 candidates[].order
#   覆寫（數字小的排前面，見 election-model.js）。沒列到的照舊依票數遞減。
PARTY_ORDER = {
    "無黨籍": 1,
    "台灣民眾黨": 2,
}

# ★ 2026-11-28（使用者指定）「第 4 名以後所有政黨都是和無黨籍一樣的灰色」：
#   只有三大家（國民黨／民進黨／民眾黨）保有自己的政黨色，其餘一律用這個灰
#   （＝ theme.js 的 ind 主色 #8d93a6，這樣小卡色塊與無黨籍完全同一個灰）。
COLOR_PARTIES = ("中國國民黨", "民主進步黨", "台灣民眾黨")
GRAY_COLOR = "#8d93a6"

# 「其他政黨」在清單格裡最多列幾列。超過就退回單列「其他政黨」
# （清單格高度上限 268px、每列下限 22px → 實際可放約 10 列；這裡留餘裕）
OTHERS_MAX_ROWS = 8

# ---------------------------------------------------------------- 席次（指定值）
# ★ 2026-11-29（使用者指定）：民進黨 10、國民黨 11、無黨籍 1、民眾黨 0。
#   （2026-11-29 第二次指定：民進黨由 9 改為 10。）
#   這張表是**覆寫值**：_gen_national.py 仍會照 22 場縣市看板算出「依票數推估」
#   的席次（寫進 log 對照），但看板上印的是這裡的數字。要改席次只改這張表。
PARTY_SEATS = {
    "中國國民黨": 11,
    "民主進步黨": 10,
    "無黨籍": 1,
    "台灣民眾黨": 0,
}
UNLISTED_SEATS = 0          # 表上沒有的政黨（其他小黨）＝ 0 席

# ---------------------------------------------------------------- 版面常數
# 看板座標（2560×1440）。兩張地圖的框由「成品寬高比」反算（框＝圖）；
# 高度吃滿頁眉下緣到小卡帶上緣這一段，左右置中於兩張主卡之間。
#   y 248 = 頁眉線 236 + 12px 淨空；下緣 1102 = 第 3 名高卡上緣。
MAP_Y = 248
MAP_H = 854                 # 1102 − 248
MAP_ENV_X0 = 560            # 可用區左界（左主卡色卡右緣 536 + 24）
MAP_ENV_X1 = 2004           # 可用區右界（右主卡色卡左緣 2024 − 20）
MAP_GAP = 36                # 兩張圖之間

# 底部小卡帶（政黨多 → 只留 2 張窄卡，其餘進「其他政黨」清單格）
# ★ 2026-11-28：預設小卡帶是 x0 560 / x1 1990、groupGap 36、othersMaxTextW 338
#   （2022 全國場的數字，當時是 6 家其他政黨）。2026 的內容不一樣了：
#   第 3 名換成民眾黨（高卡較寬）＋其他政黨 7 家，整條帶的自然寬度比可用寬度
#   多約 50px，引擎的 fit 迴圈會把字級縮到 0.97 才塞得下，落點剛好會差幾 px
#   越過 560（verify_layout 的 L8 會直接報錯）。
#   兩個調整：
#     · groupGap 36 → 22：這條只用在「左群 ↔ 第 3 名高卡」之間，縮它是整體平移；
#     · othersMaxTextW 338 → 300：清單格文字欄收窄一級（字級約 20px，仍清楚）；
#     · x0 560 → 548：帶的左界往左讓 12px。左主卡色卡右緣是 536，
#       留 12px 淨空（預設是 24px）—— 目視看不出來，但讓排布有餘裕、不再貼邊。
MINORS = {
    "smallMax": 2,
    "groupGap": 16,
    "padL": 10,
    "padR": 12,
    "subInk": "rgba(255,255,255,0.86)",
    "othersMaxTextW": 285,
}


def font_path():
    for p in FONT_CANDIDATES:
        if os.path.isfile(p):
            return p
    raise RuntimeError("找不到可用的中文字型：%s" % FONT_CANDIDATES)
