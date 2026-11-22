# -*- coding: utf-8 -*-
"""
year_data.py — 2008–2024 五屆立委看板資料（render_board.py --year / --all 切換用）

資料來源與口徑：
  · 區域得票／席次、政黨票得票 → video/data/board_years.json
    （build_legislative_summary_2008_2024.py 由中選會原始檔彙出；
     區域席次＝各選舉區最高票，五屆皆 73/73，與中選會公告一致 ——
     唯 2020 蘇震清（屏東二）原檔標民進黨、實以無黨籍當選，
     依公告修正 民 47→46、無黨籍 3→4，得票數維持原始檔歸屬）
  · 不分區席次 → 中選會公告當選名單（34 席）：
      2008 國20 民14
      2012 國16 民13 台聯3 親2
      2016 民18 國11 親3 時力2
      2020 民13 國13 眾5 時力3
  · 原住民 → 中選會結果清冊（平地＋山地逐候選人票數相加，**含落選者**），
    合併得票率分母＝兩選區有效票合計：
      2008  65,522 + 84,358  = 149,880
      2012  98,131 + 116,712 = 214,843
      2016  94,607 + 112,965 = 207,572
      2020 121,880 + 144,724 = 266,604
  · 議場半圓分塊 → 各屆總席次（區域＋原住民＋不分區）左→右分塊；
    2024 維持 render_board.py 內樣張手工分塊，不經本檔。
  · 屆次／投票日 → 中選會公告（2008-01-12、2012-01-14、2016-01-16、
    2020-01-11、2024-01-13）。
"""

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.path.join(HERE, "data", "board_years.json")
_YEARS_JSON = json.load(open(JSON_PATH, encoding="utf-8"))

YEARS = (2008, 2012, 2016, 2020, 2024)

# ---------------------------------------------------------------- 政黨註冊表
# badge＝Video/assets/party 有真徽章檔的 mark（缺者畫深色圓牌＋首字或留白）
# pal   ＝render_board.PAL 調色板 key
PARTIES = {
    "中國國民黨":   dict(badge="kmt", pal="kmt", en="KMT"),
    "民主進步黨":   dict(badge="dpp", pal="dpp", en="DPP"),
    "台灣民眾黨":   dict(badge="tpp", pal="tpp", en="TPP"),
    "時代力量":     dict(badge="npp", pal="npp", en="NPP"),
    "無黨籍":       dict(badge="ind", pal="ind", en="IND"),
    "親民黨":       dict(badge="pfp", pal="pfp", en="PFP"),
    "新黨":         dict(badge="np",  pal="np",  en="NP"),
    "無黨團結聯盟": dict(badge="nsu", pal="nsu", en="NSU"),
    "台灣團結聯盟": dict(badge="tsu", pal="tsu", en="TSU"),
    "台灣基進":     dict(badge="tba", pal="tba", en="TBA"),
}
# json 內的異體名 → 顯示名（簡繁／全稱統一）
ALIAS = {
    "臺灣民眾黨": "台灣民眾黨",
    "無黨籍及未經政黨推薦": "無黨籍",
}


def canon(name):
    """json 政黨名 → 看板顯示名。"""
    return ALIAS.get(name, name)


def meta(name):
    """顯示名 → 註冊表條目（未註冊政黨＝無徽章、無專屬色）。"""
    return PARTIES.get(canon(name), dict(badge=None, pal=None, en=None))


# ---------------------------------------------------------------- 官方數據

# 不分區席次（中選會公告，34 席）
AT_SEATS = {
    2008: [("中國國民黨", 20), ("民主進步黨", 14)],
    2012: [("中國國民黨", 16), ("民主進步黨", 13), ("台灣團結聯盟", 3), ("親民黨", 2)],
    2016: [("民主進步黨", 18), ("中國國民黨", 11), ("親民黨", 3), ("時代力量", 2)],
    2020: [("民主進步黨", 13), ("中國國民黨", 13), ("台灣民眾黨", 5), ("時代力量", 3)],
}

# 區域席次／得票對 json（區內最高票）的修正
# 2026-11-21（使用者指定）：2020 屏東第二選區蘇震清**應為民進黨籍**——
# 原始檔誤標無黨籍：民進黨 47 席／6,548,080 票、無黨籍 3 席／797,435 票
# （民進黨總席次＝區域 47＋原住民 2＋不分區 13＝62）
REG_SEAT_FIX = {
    2020: {"民主進步黨": dict(votes=6548080, seats=47),
           "無黨籍": dict(votes=797435, seats=3)},
}

# 原住民（平地＋山地合併）：總有效票 ＋ 各政黨（票數、席次），票數降序
INDIG = {
    2008: dict(total=149880, rows=[
        ("中國國民黨", 82275, 4), ("親民黨", 26190, 1), ("無黨團結聯盟", 20012, 1),
        ("無黨籍", 10662, 0), ("民主進步黨", 10130, 0)]),
    2012: dict(total=214843, rows=[
        ("中國國民黨", 110688, 4), ("無黨籍", 33450, 0), ("親民黨", 29525, 1),
        ("無黨團結聯盟", 29520, 1), ("民主進步黨", 9968, 0)]),
    2016: dict(total=207572, rows=[
        ("中國國民黨", 101610, 4), ("民主進步黨", 33710, 1), ("無黨團結聯盟", 27690, 1),
        ("無黨籍", 19070, 0), ("親民黨", 6191, 0)]),
    2020: dict(total=266604, rows=[
        ("中國國民黨", 128246, 3), ("無黨籍", 73116, 1), ("民主進步黨", 51615, 2)]),
}

# 投票日當天的政黨主席（無黨籍印「—」；僅看板卡片上的政黨需要）
LEADERS = {
    2008: {"中國國民黨": "吳伯雄", "民主進步黨": "陳水扁", "無黨團結聯盟": "林炳坤",
           "新黨": "郁慕明", "台灣團結聯盟": "黃昆輝"},
    2012: {"中國國民黨": "馬英九", "民主進步黨": "蔡英文", "無黨團結聯盟": "林炳坤",
           "親民黨": "宋楚瑜", "台灣團結聯盟": "黃昆輝"},
    2016: {"民主進步黨": "蔡英文", "中國國民黨": "朱立倫", "時代力量": "黃國昌",
           "親民黨": "宋楚瑜"},
    2020: {"民主進步黨": "卓榮泰", "中國國民黨": "吳敦義", "台灣民眾黨": "柯文哲",
           "時代力量": "徐永明", "台灣基進": "陳奕齊"},
}

# 議場半圓分塊（2026-11-21 下午使用者指定，各屆統一規則）：
# **國民黨從左邊起、民進黨從右邊起**，中間政黨依席次降序把兩黨之間的
# 席次補全（左→右）。合計必須＝113。
HEMI = {
    2008: [("kmt", 81), ("nsu", 3), ("pfp", 1), ("ind", 1), ("dpp", 27)],
    2012: [("kmt", 64), ("tsu", 3), ("pfp", 3), ("nsu", 2), ("ind", 1), ("dpp", 40)],
    2016: [("kmt", 35), ("npp", 5), ("pfp", 3), ("nsu", 1), ("ind", 1), ("dpp", 68)],
    2020: [("kmt", 38), ("tpp", 5), ("ind", 4), ("npp", 3), ("tba", 1), ("dpp", 62)],
    2024: [("kmt", 53), ("tpp", 8), ("ind", 1), ("dpp", 51)],
}

SESSION = {2008: "第七屆", 2012: "第八屆", 2016: "第九屆", 2020: "第十屆", 2024: "第十一屆"}
VOTE_DATE = {2008: (2008, 1, 12), 2012: (2012, 1, 14), 2016: (2016, 1, 16),
             2020: (2020, 1, 11), 2024: (2024, 1, 13)}


# ---------------------------------------------------------------- 設定檔組裝

def _merge(d):
    """json 政黨 dict（異體名合併）→ {顯示名: votes/seats}。
    政黨票原始檔無席次欄（seats 缺時補 0，席次由 AT_SEATS 官方值提供）。"""
    out = {}
    for name, v in d.items():
        cn = canon(name)
        r = out.setdefault(cn, {"votes": 0, "seats": 0})
        r["votes"] += v["votes"]
        r["seats"] += v.get("seats", 0)
    return out


def get_profile(year):
    """回傳一屆的看板資料（year=2024 由 render_board 既有常數直用，不走本檔）。"""
    assert year in AT_SEATS, f"year_data 沒有 {year} 的官方數據"
    j = _YEARS_JSON[str(year)]
    leaders = LEADERS[year]

    # --- 區域立委 ---
    reg = _merge(j["regional"])
    valid = j["regional_valid"]
    for cn, fix in REG_SEAT_FIX.get(year, {}).items():
        if cn in reg:
            reg[cn].update(fix)
    order = sorted(reg.items(), key=lambda kv: (-kv[1]["seats"], -kv[1]["votes"]))
    top4 = order[:4]

    def card(cn, d):
        m = meta(cn)
        pal = m["pal"] or "ind"
        return dict(cn=cn, en=m["en"] or pal.upper(), pal=pal,
                    pct=round(d["votes"] / valid * 100.0, 2),
                    votes=d["votes"], seats=d["seats"],
                    mark=m["badge"], leader=leaders.get(cn, "—"))

    regional = [card(cn, d) for cn, d in top4]
    reg_others = [(cn, d["votes"]) for cn, d in
                  sorted(order[4:], key=lambda kv: -kv[1]["votes"])]

    # --- 不分區政黨票 ---
    at = _merge(j["atlarge"])
    at_valid = j["atlarge_valid"]
    at_order = sorted(at.items(), key=lambda kv: -kv[1]["votes"])
    seat_map = dict(AT_SEATS[year])
    atlarge = []
    for i, (cn, d) in enumerate(at_order[:4]):
        c = card(cn, d)
        c["pct"] = round(d["votes"] / at_valid * 100.0, 2)
        c["seats"] = seat_map.get(cn, 0)
        atlarge.append(c)
    atl_others = [(cn, d["votes"]) for cn, d in at_order[4:]]

    # --- 原住民（平地＋山地合併） ---
    ig = INDIG[year]
    indig_all = [(cn, votes, "%.2f%%" % (votes / ig["total"] * 100.0), seats)
                 for cn, votes, seats in ig["rows"]]

    # --- 總席次卡（區域＋原住民＋不分區） ---
    total = {}
    for cn, d in reg.items():
        total[cn] = total.get(cn, 0) + d["seats"]
    for cn, votes, _p, seats in indig_all:
        total[cn] = total.get(cn, 0) + seats
    for cn, _d in at.items():
        total[cn] = total.get(cn, 0) + seat_map.get(cn, 0)
    total = [(cn, n) for cn, n in sorted(total.items(), key=lambda kv: -kv[1])
             if n > 0]

    hemi = HEMI[year]
    assert sum(n for _, n in hemi) == 113, f"{year} 半圓分塊合計≠113"
    assert sum(n for _, n in total) == 113, f"{year} 總席次合計≠113（得 {sum(n for _, n in total)}）"

    return {
        "title": f"{SESSION[year]}立法院立法委員選舉",
        "date": VOTE_DATE[year],
        "regional": regional,
        "reg_others": reg_others,
        "atlarge": atlarge,
        "atl_others": atl_others,
        "indig_all": indig_all,
        "total": total,
        "hemicycle": hemi,
    }


if __name__ == "__main__":
    for y in YEARS[:4]:
        p = get_profile(y)
        print(y, p["title"], p["date"])
        print("  區域卡:", [(d["cn"], d["votes"], d["pct"], d["seats"]) for d in p["regional"]])
        print("  政黨卡:", [(d["cn"], d["votes"], d["pct"], d["seats"]) for d in p["atlarge"]])
        print("  總席次:", p["total"])
        print("  原住民:", p["indig_all"])
        print("  清單:", len(p["reg_others"]), "+", len(p["atl_others"]), "黨")
