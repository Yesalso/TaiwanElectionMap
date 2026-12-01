# -*- coding: utf-8 -*-
"""county_map.py —— 2026 九合一縣市長選舉 22 縣市的統一配置表。

★ 唯一真值來源：縣市繁簡對照、地圖/徽章/資料檔對應、政黨組別與色票、
  時任首長（頁眉右側色卡）、投票日、超長姓名換行。建置器（_gen_boards.py）
  與去背器（build_assets.py）都讀這裡，不要各自寫一份。

★★ 這一版是從 Mayors/2022NineInOne/board 移植過來的（2026-11-27），
   與 2022 版的差別只有「資料從哪來」，版式與繪製邏輯完全共用：

   | 項目        | 2022 版                        | 2026 版（本檔）                    |
   |-------------|--------------------------------|------------------------------------|
   | 候選人名單  | data/*.xlsx（中選會村里檔）    | ../wiki.txt 的 22 張「選舉結果」表 |
   | 得票數      | data/*.xlsx                    | **占位**：以 2022 各政黨得票推估   |
   | 村里/鄉鎮圖 | map/{village,town}/*.png       | **占位**：借 2022 專案的地圖       |
   | 投票率等    | Wikipedia.txt                  | 2022 的值 + 2026 的選舉人數        |
   | 時任首長    | 簡報 md 的「時任首長」欄       | 本檔 INCUMBENTS（= 上屆當選人）    |

   地圖占位是刻意的：2026 的村里級得票圖要等開票後才畫得出來，
   在那之前先用 2022 的圖把版面撐起來（見 MAP_SOURCE_NOTE）。
"""
import importlib.util
import os

# ---------------------------------------------------------------- 路徑
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# board/ 專案根

NINE_2026 = os.path.dirname(ROOT)          # Mayors/2026NineInOne
NINE_2022 = os.path.join(os.path.dirname(NINE_2026), "2022NineInOne")

WIKI_TXT = os.path.join(NINE_2026, "wiki.txt")           # 2026 候選人＋選舉人數（繁體）
PREDICTION_MD = os.path.join(NINE_2026, "map",
                             "全臺灣2026_九合一預測_縣市版_稽核.md")  # 可選：預測得票率

# 占位資料來源（2022 專案）。2026 的村里/鄉鎮地圖與得票資料都還沒產生，
# 先借上一屆的。
DATA_2022 = os.path.join(NINE_2022, "data")
WIKI_2022 = os.path.join(NINE_2022, "Wikipedia.txt")    # 2022 投票率／有效票／無效票
MAP_2022_VILLAGE = os.path.join(NINE_2022, "map", "village")
MAP_2022_TOWN = os.path.join(NINE_2022, "map", "town")
CM_2022_PATH = os.path.join(NINE_2022, "board", "src", "tools", "county_map.py")

# 2026 自己的地圖（開票後把村里/鄉鎮圖放進來，再改 MAP_SOURCE = 'own'）
MAP_OWN_VILLAGE = os.path.join(NINE_2026, "map", "village")
MAP_OWN_TOWN = os.path.join(NINE_2026, "map", "town")

# ★ 放大圖（map/zoom/）：去背＋界線加粗後輸出成 map3.png
#   （dist/assets/map/<縣>/map3.png）。**不進看板版面**——meta.json / layout.json
#   都不引用 map3，要不要上板之後再決定。目前只有高雄市市區 12 區一張。
ZOOM_MAP3 = {
    "高雄市": os.path.join(NINE_2026, "map", "zoom",
                          "高雄市_市區12區_村里級.png"),
}
# 界線每側加粗 px（原圖村界 1px／鄉鎮界 4px／外界 6px → 3/6/8px，
# 與上板縮放 <40% 縣市的粗線規格 3/6/9px 對齊）。
ZOOM_MAP3_BOLD = 1

# 'placeholder' = 借 2022 的地圖；'own' = 用 2026NineInOne/map/ 下的圖。
# 2026-11-28：已用 115 村里界重畫 22 縣市村里／鄉鎮圖，改吃自己的 map/。
MAP_SOURCE = "own"
MAP_SOURCE_NOTE = ("使用 2026NineInOne/map 的村里級／鄉鎮級得票圖"
                   "（115 村里界，2026-11-28 重畫）")

# ★ 2026-11-29（需求）：主圖＝村里級得票地圖（map/village），輔圖＝鄉鎮級
#   得票地圖（map/town）—— 恢復原本「主圖＋輔圖」兩張圖的佈置。
#   （期間一度改成「主圖用鄉鎮級、不放輔圖」，現依需求改回。）
MAIN_MAP_LEVEL = "village"       # 'village' | 'town'
SHOW_AUX_MAP = True              # True = 右欄再放一張鄉鎮級輔圖（map2）

# 各縣市選舉結果（fetch_cec_2026.py 產出的 xlsx，一縣市一檔）
RESULT_DIR = os.path.join(NINE_2026, "Get_data", "2026九合一_县市得票")

# 中選會資料的政黨全稱 → 本專案的政黨鍵（PARTY_GROUP / PARTY_SHORT_EN 的寫法）
PARTY_ALIAS = {
    "無黨籍及未經政黨推薦": "無黨籍",
    "台聯黨": "台灣團結聯盟",
}

SEAL_SRC = r"D:\Windows\TaiwanElection\Video\assets\share\徽章"  # 縣徽原圖（簡體/簡稱檔名）
PHOTO_LOW_PCT = r"D:\Windows\TaiwanElection\Video\assets\candidate\得票率过低.png"
BG_SRC = r"D:\Windows\TaiwanElection\Video\assets\share"

# ---------------------------------------------------------------- 選舉基本資料
ELECTION = "2026年九合一選舉"
ELECTION_EN = "2026 Nine-in-One Election"
YEAR = 2026
VOTE_DATE = "11月28日"
VOTE_DATE_EN = "28 Nov"
COUNTRY = "中華民國（台灣）"
COUNTRY_EN = "Republic of China (Taiwan)"

# ---------------------------------------------------------------- 政黨
# 政黨組別 = 地圖色階組別（color.txt 由上而下：0 無黨籍灰 / 1 KMT 藍 / 2 DPP 綠 /
# 3 新黨黃 / 4 宋橘 / 5 TPP 青綠 / 6 時代力量黃）。2026 沒有新黨、親民黨、時代力量
# 候選人，但組別編號沿用 2022，方便與舊資料對照。
#
# ★ 2026 新增的小黨各自給一個獨立組別（7 起）。**組別只用來分色，
#   不影響地圖**（地圖是 2022 的既有 PNG）；小黨的顏色走 PARTY_COLOR →
#   candidates[].color，引擎用 Theme.fromColor 推導亮暗五階。
PARTY_GROUP = {
    "中國國民黨": 1,
    "民主進步黨": 2,
    "新黨": 3,
    "親民黨": 4,
    "台灣民眾黨": 5,
    "時代力量": 6,
    "無黨籍": 0,
    # ---- 2026 小黨 ----
    "台灣麻將最大黨": 7,
    "臺灣SoR無法黨": 8,
    "三勢團結促進聯盟": 9,
    "司法正義黨": 10,
    "司法改革黨": 11,
    "台灣工黨": 12,
    "台灣團結聯盟": 13,
}

PARTY_SHORT_BY_GROUP = {
    0: "無黨籍", 1: "中國國民黨", 2: "民主進步黨", 3: "新黨",
    4: "親民黨", 5: "台灣民眾黨", 6: "時代力量",
    7: "台灣麻將最大黨", 8: "臺灣SoR無法黨", 9: "三勢團結促進聯盟",
    10: "司法正義黨", 11: "司法改革黨", 12: "台灣工黨", 13: "台灣團結聯盟",
}

# 引擎只認得這幾個 partyShort（election-model.js#partyKeyOf）：
#   KMT / DPP / TPP → 有黨徽；IND → 無黨籍圓標；其餘沒有黨徽素材的，
#   一律寫 'OTH'（→ 'oth'）—— 不能留空、更不能落到 ind，否則小黨會誤掛
#   無黨籍圓標。顏色由 candidates[].color 供給。
PARTY_SHORT_EN = {
    "中國國民黨": "KMT", "民主進步黨": "DPP", "台灣民眾黨": "TPP",
    "新黨": "NSC", "親民黨": "PFP", "無黨籍": "IND", "時代力量": "NPP",
}
PARTY_EN = {
    "中國國民黨": "Kuomintang", "民主進步黨": "Democratic Progressive Party",
    "台灣民眾黨": "Taiwan People's Party", "新黨": "New Party",
    "親民黨": "People First Party", "無黨籍": "Independent",
    "時代力量": "New Power Party",
}
PARTY_SHORT_OTH = "OTH"          # 沒有黨徽的小黨統一用這個 partyShort
PARTY_EN_OTH = "Other Parties"

# 沒有預設政黨色的政黨 → 主色（寫成 candidates[].color）。
# 選色原則：避開 KMT 藍／DPP 綠／TPP 青綠／IND 灰這四個已經佔用的色相。
PARTY_COLOR = {
    "台灣麻將最大黨": "#E8384F",     # 紅
    "臺灣SoR無法黨": "#7B4FD1",     # 紫
    "三勢團結促進聯盟": "#F2A104",   # 橙黃
    "司法正義黨": "#D6408B",        # 洋紅
    "司法改革黨": "#A45A2A",        # 棕
    "台灣工黨": "#C1121F",          # 深紅
    "台灣團結聯盟": "#5B8C3A",      # 橄欖綠
}

# ---------------------------------------------------------------- 22 縣市配置
# xlsx 是 2022 的得票檔（本屆的占位票數由它推估）；seal 是縣徽原圖檔名。
COUNTIES = {
    "臺北市": dict(xlsx="2022直轄市長選舉_台北市.xlsx", seal="台北市市徽.png"),
    "新北市": dict(xlsx="2022直轄市長選舉_新北市.xlsx", seal="新北市徽.png"),
    "桃園市": dict(xlsx="2022直轄市長選舉_桃園市.xlsx", seal="桃园.png"),
    "臺中市": dict(xlsx="2022直轄市長選舉_臺中市.xlsx", seal="台中.png"),
    "臺南市": dict(xlsx="2022直轄市長選舉_臺南市.xlsx", seal="台南.png"),
    "高雄市": dict(xlsx="2022直轄市長選舉_高雄市.xlsx", seal="高雄.png"),
    "南投縣": dict(xlsx="2022縣市長選舉_南投縣.xlsx", seal="南投.png"),
    "嘉義市": dict(xlsx="2022縣市長選舉_嘉義市.xlsx", seal="嘉义市.png"),
    "嘉義縣": dict(xlsx="2022縣市長選舉_嘉義縣.xlsx", seal="嘉义县.png"),
    "基隆市": dict(xlsx="2022縣市長選舉_基隆市.xlsx", seal="基隆.png"),
    "宜蘭縣": dict(xlsx="2022縣市長選舉_宜蘭縣.xlsx", seal="宜兰.png"),
    "屏東縣": dict(xlsx="2022縣市長選舉_屏東縣.xlsx", seal="屏东.png"),
    "彰化縣": dict(xlsx="2022縣市長選舉_彰化縣.xlsx", seal="彰化.png"),
    "新竹市": dict(xlsx="2022縣市長選舉_新竹市.xlsx", seal="新竹市.png"),
    "新竹縣": dict(xlsx="2022縣市長選舉_新竹縣.xlsx", seal="新竹县.png"),
    "澎湖縣": dict(xlsx="2022縣市長選舉_澎湖縣.xlsx", seal="澎湖.png"),
    "臺東縣": dict(xlsx="2022縣市長選舉_臺東縣.xlsx", seal="台东.png"),
    "花蓮縣": dict(xlsx="2022縣市長選舉_花蓮縣.xlsx", seal="花莲.png"),
    "苗栗縣": dict(xlsx="2022縣市長選舉_苗栗縣.xlsx", seal="苗栗.png"),
    "連江縣": dict(xlsx="2022縣市長選舉_連江縣.xlsx", seal="马祖.png"),
    "金門縣": dict(xlsx="2022縣市長選舉_金門縣.xlsx", seal="金门.png"),
    "雲林縣": dict(xlsx="2022縣市長選舉_雲林縣.xlsx", seal="云林.png"),
}

# 顯示順序（由北而南、本島而離島），同時是 wiki.txt 章節順序的對照表
COUNTY_ORDER = [
    "臺北市", "新北市", "桃園市", "臺中市", "臺南市", "高雄市",
    "基隆市", "新竹市", "新竹縣", "苗栗縣", "彰化縣", "南投縣",
    "雲林縣", "嘉義市", "嘉義縣", "宜蘭縣", "花蓮縣", "臺東縣",
    "屏東縣", "澎湖縣", "金門縣", "連江縣",
]

COUNTY_SHORT = {
    "臺北市": "臺北", "新北市": "新北", "桃園市": "桃園", "臺中市": "臺中",
    "臺南市": "臺南", "高雄市": "高雄", "基隆市": "基隆", "新竹市": "新竹市",
    "新竹縣": "新竹縣", "苗栗縣": "苗栗", "彰化縣": "彰化", "南投縣": "南投",
    "雲林縣": "雲林", "嘉義市": "嘉義市", "嘉義縣": "嘉義縣", "宜蘭縣": "宜蘭",
    "花蓮縣": "花蓮", "臺東縣": "臺東", "屏東縣": "屏東", "澎湖縣": "澎湖",
    "金門縣": "金門", "連江縣": "連江",
}

COUNTY_SLUG = {
    "臺北市": "taipei", "新北市": "newtaipei", "桃園市": "taoyuan", "臺中市": "taichung",
    "臺南市": "tainan", "高雄市": "kaohsiung", "基隆市": "keelung", "新竹市": "hsinchucity",
    "新竹縣": "hsinchucounty", "苗栗縣": "miaoli", "彰化縣": "changhua", "南投縣": "nantou",
    "雲林縣": "yunlin", "嘉義市": "chiayicity", "嘉義縣": "chiayicounty", "宜蘭縣": "yilan",
    "花蓮縣": "hualien", "臺東縣": "taitung", "屏東縣": "pingtung", "澎湖縣": "penghu",
    "金門縣": "kinmen", "連江縣": "lienjiang",
}

# ---------------------------------------------------------------- 時任首長
# 頁眉右側色卡畫的是**選舉當下在位者**（不是本屆候選人）。
# 2026 的來源是 wiki.txt「當選人」表的『上屆當選人』欄
#   （＝2022 當選、現仍在任者）；只有「因案停職／代理」需要人工指定。
#
# ★ 個案：宜蘭縣 —— 林姿妙 2024-12-31 一審判刑後依法停職，由副縣長林茂盛代理，
#   她的任期到 2026-12-25 屆滿，所以投票當天的在位者是代理縣長。
#   （wiki.txt 的備註欄自己就寫了「因案停職」。）
INCUMBENTS = {
    "臺北市": ("蔣萬安", "中國國民黨"),
    "新北市": ("侯友宜", "中國國民黨"),
    "桃園市": ("張善政", "中國國民黨"),
    "臺中市": ("盧秀燕", "中國國民黨"),
    "臺南市": ("黃偉哲", "民主進步黨"),
    "高雄市": ("陳其邁", "民主進步黨"),
    "基隆市": ("謝國樑", "中國國民黨"),
    "宜蘭縣": ("林茂盛", "無黨籍"),          # 代理（林姿妙停職）
    "新竹縣": ("楊文科", "中國國民黨"),
    "新竹市": ("高虹安", "無黨籍"),          # 2022 以民眾黨當選，2026 為無黨籍
    "苗栗縣": ("鍾東錦", "中國國民黨"),
    "彰化縣": ("王惠美", "中國國民黨"),
    "南投縣": ("許淑華", "中國國民黨"),
    "雲林縣": ("張麗善", "中國國民黨"),
    "嘉義縣": ("翁章梁", "民主進步黨"),
    "嘉義市": ("黃敏惠", "中國國民黨"),
    "屏東縣": ("周春米", "民主進步黨"),
    "臺東縣": ("饒慶鈴", "中國國民黨"),
    "花蓮縣": ("徐榛蔚", "中國國民黨"),
    "澎湖縣": ("林皆興", "無黨籍"),            # 代理（陳光復因傷無法視事）；
                                              # 2026-11-29 使用者更正：林皆興為無黨籍，非中國國民黨
    "金門縣": ("陳福海", "無黨籍"),
    "連江縣": ("王忠銘", "中國國民黨"),
}

# 角色標籤（2026-11-28 使用者指定）：直轄市「現任市長」、縣「現任縣長」，
# 代理者寫「代理縣長」—— 不要再用「時任縣市長」這種混稱。
INCUMBENT_ROLE = {
    "宜蘭縣": "代理縣長",                      # 林茂盛代理（林姿妙停職）
    "澎湖縣": "代理縣長",                      # 林皆興代理（陳光復去職）
}
_DIRECT_CITIES = ("臺北市", "新北市", "桃園市", "臺中市", "臺南市", "高雄市")
for _c in INCUMBENTS:
    if _c not in INCUMBENT_ROLE:
        INCUMBENT_ROLE[_c] = "現任市長" if _c in _DIRECT_CITIES else "現任縣長"

# 逐場投票日覆寫（預設 2026-11-28 全国同日投票）。
# 2026 沒有 2022 嘉義市那種延期個案，表留著給突發狀況用。
COUNTY_DATE = {}

# 超長姓名的看板顯示換行（純顯示用，不影響任何判斷）。
NAME_WRAP = {
    "黃宏成台灣阿成世界偉人財神總統": "黃宏成台灣阿成\n世界偉人財神總統",
}

# ---------------------------------------------------------------- 背景照分組
BG_GROUPS = [
    ("街景1.png", "north",
     ["臺北市", "新北市", "基隆市", "宜蘭縣", "桃園市"]),
    ("新竹.png", "hsinchu",
     ["新竹縣", "新竹市", "苗栗縣", "臺中市", "彰化縣",
      "南投縣", "雲林縣", "嘉義縣", "嘉義市", "臺南市"]),
    ("高雄.png", "kaohsiung",
     ["高雄市", "屏東縣", "花蓮縣", "臺東縣", "澎湖縣", "金門縣", "連江縣"]),
]
BG_BY_COUNTY = {c: (fn, key) for fn, key, cs in BG_GROUPS for c in cs}


# ---------------------------------------------------------------- 取路徑
def _load_2022():
    """載入 2022 專案的 county_map.py（只為了它的 CAND_PARTY 與 xlsx 檔名）。

    兩支模組同名，不能直接 import，用 importlib 以別名載入。
    2022 專案是占位資料的唯一真值來源，這裡不改它、也不複製它的表。
    """
    spec = importlib.util.spec_from_file_location("county_map_2022", CM_2022_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


try:
    CM2022 = _load_2022()
except Exception as exc:      # noqa: BLE001
    raise RuntimeError(
        "讀不到 2022 專案的 county_map.py（占位資料來源）：%s\n  %s\n"
        "  2026 的占位票數與地圖都借自 2022NineInOne，請確認該目錄還在。"
        % (CM_2022_PATH, exc))


def county_file(county):
    """該縣市 2022 得票 xlsx 檔名（占位資料）。"""
    return COUNTIES[county]["xlsx"]


def data_path(county):
    return os.path.join(DATA_2022, COUNTIES[county]["xlsx"])


def seal_source(county):
    return os.path.join(SEAL_SRC, COUNTIES[county]["seal"])


def _map_dir(level):
    if MAP_SOURCE == "own":
        return MAP_OWN_VILLAGE if level == "village" else MAP_OWN_TOWN
    return MAP_2022_VILLAGE if level == "village" else MAP_2022_TOWN


def map_source(county, level):
    """該縣市村里級/鄉鎮級地圖原圖路徑。level: 'village' | 'town'

    檔名慣例（兩種並存，都認）：
      * <縣市>_村里級.png / <縣市>_鄉鎮級.png（Draw_CountyMayor_2026.py）
      * 2026縣市長選舉_村里得票率_<縣市>.png（Draw_2026_Village_VoteRate_Map.py，
        map/village 目前的 22 張村里圖用這個名字）
    """
    d = _map_dir(level)
    if level == "village":
        p = os.path.join(d, "%s_村里級.png" % county)
        if os.path.isfile(p):
            return p
        return os.path.join(d, "2026縣市長選舉_村里得票率_%s.png" % county)
    return os.path.join(d, "%s_鄉鎮級.png" % county)


def map_aspect(county, level="village"):
    """該縣市地圖 PNG 的寬高比（整張畫布，即渲染時 contain 的對象）。"""
    from PIL import Image
    with Image.open(map_source(county, level)) as im:
        w, h = im.size
    return float(w) / float(h)


def map_ink_ratio(county):
    return map_aspect(county, "village")


def bg_source(county):
    return os.path.join(BG_SRC, BG_BY_COUNTY[county][0])


def bg_key(county):
    return BG_BY_COUNTY[county][1]


# ---------------------------------------------------------------- 政黨工具
def normalize_party(party):
    """中選會全稱 → 本專案政黨鍵（無黨籍／台聯等別名先歸一）。"""
    p = (party or "").strip()
    return PARTY_ALIAS.get(p, p)


def party_group(party):
    """政黨全稱 → 組別（未登記的一律 0 無黨籍灰）。"""
    return PARTY_GROUP.get(party, 0)


def party_short(party):
    """政黨全稱 → 引擎認得的 partyShort。

    有黨徽／有預設色的三大黨與無黨籍照舊；其餘小黨一律 'OTH'
    （election-model.js#partyKeyOf 會把它變成 'oth'，不掛任何徽章，
    顏色改由 candidates[].color 指定）。
    """
    return PARTY_SHORT_EN.get(party, PARTY_SHORT_OTH)


def party_en(party):
    return PARTY_EN.get(party, PARTY_EN_OTH)


def party_color(party):
    """小黨主色（沒有登記的政黨回 None）。"""
    return PARTY_COLOR.get(party)


def clean_name(name):
    """候選人姓名清理：去掉英文羅馬拼音（第一個空白之後）。"""
    if not name:
        return name
    return name.replace("\u3000", " ").split(" ")[0].strip()
