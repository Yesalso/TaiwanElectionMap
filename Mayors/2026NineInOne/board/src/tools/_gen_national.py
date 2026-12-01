# -*- coding: utf-8 -*-
"""_gen_national.py —— 2026 九合一「全國看板（政黨版圖）」建置器。

★ 從 2022NineInOne/board 移植（2026-11-28），版式與繪製一行沒改；
  差別是「資料從哪來」與「地圖用哪兩張」（見 national_map.py 檔頭對照表）。

這一場的「候選人」是**政黨**：candidates[].votes＝全台總得票、
seats＝拿下的縣市長席次，姓名欄放政黨全稱，主卡大字印**黨主席**
（2026：鄭麗文／賴清德／黃國昌）。得票前兩名進左右主卡，其餘依票數
排進底部小卡帶（第 3 名高卡 ＋ 窄卡 ＋「其他政黨」清單格）。

★ 資料來源：**22 場縣市看板自己**（board/src/boards/2026-<slug>/meta.json）
  · 得票數：逐縣市逐候選人的 votes 按政黨彙總（＝全台總得票）。
  · 席次：逐縣市取**票數最高**的候選人，他的政黨算拿下該縣市 → 累加。
  · 選舉人數／有效票／無效票：逐縣市相加；投票率＝投票數 ÷ 選舉人數。
  這樣「全國看板」與 22 張縣市看板永遠同一組數字，不會互相打架。

★ 為什麼不讀別的來源：2026 還沒有任何一張真票，22 場的票數本來就是
  「以 2022 各政黨得票推估」的占位值（見 _gen_boards.py 檔頭）。全國場
  照著同一批占位值彙總，口徑只有一個；等真資料進來，重跑那 22 場、
  再重跑本檔，全國場自動跟著更新。**本檔不自己造任何數字。**

輸出：
  board/src/boards/2026-national/meta.json
  board/dist/boards/2026-national/{board.js, board.files.js, index.html}
  （地圖與圖例由 build_national_assets.py 產到 dist/assets/national/）

執行：
    python src/tools/build_national_assets.py     # ① 先有素材（含 maps.json）
    python src/tools/_gen_national.py             # ② 建看板
"""
import glob
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import national_map as NM
import county_map as CM

BOARD = CM.ROOT
SRC_BOARDS = os.path.join(BOARD, "src", "boards")
DIST_BOARDS = os.path.join(BOARD, "dist", "boards")
ENGINE_INDEX = os.path.join(BOARD, "src", "templates", "index.html")

BOARD_ID = "2026-national"


# ---------------------------------------------------------------- 讀 22 場
def load_county_boards():
    """回傳 22 場縣市看板的 meta（跳過 -nomap 空白版與帶 .skip 的場次）。"""
    out = []
    for d in sorted(glob.glob(os.path.join(SRC_BOARDS, "2026-*"))):
        bid = os.path.basename(d)
        if bid.endswith("-nomap") or bid == BOARD_ID:
            continue
        if os.path.isfile(os.path.join(d, ".skip")):
            continue
        p = os.path.join(d, "meta.json")
        if not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8") as f:
            out.append(json.load(f))
    if len(out) != len(CM.COUNTY_ORDER):
        raise RuntimeError("應有 %d 場縣市看板，實得 %d 場（先跑 _gen_boards.py）"
                           % (len(CM.COUNTY_ORDER), len(out)))
    return out


def aggregate(boards):
    """把 22 場彙總成「政黨版」的票數／席次／選舉數據。"""
    parties, seats, totals = {}, {}, {
        "electorate": 0, "cast": 0, "valid": 0, "invalid": 0}
    for b in boards:
        m = b["meta"]
        totals["electorate"] += m["electorate"]
        totals["cast"] += m["castVotes"]
        totals["valid"] += m["validVotes"]
        totals["invalid"] += m["invalidVotes"]

        for c in b["candidates"]:
            e = parties.setdefault(c["party"], {"votes": 0, "pct": 0.0,
                                                "cands": 0})
            e["votes"] += c["votes"]
            e["pct"] += c["pct"]
            e["cands"] += 1

        # 席次：該縣市票數最高者的政黨（占位階段＝「推估當選」）
        top = max(b["candidates"], key=lambda c: c["votes"])
        seats[top["party"]] = seats.get(top["party"], 0) + 1
    return parties, seats, totals


# ---------------------------------------------------------------- 版面
def plan_maps():
    """兩張全國地圖的框：高度吃滿頁眉下緣→小卡帶上緣，寬度＝高 × 成品寬高比。"""
    with open(NM.OUT_META, encoding="utf-8") as f:
        meta = json.load(f)
    asp = meta["maps"]["county"]["aspect"]
    h = NM.MAP_H
    w = round(h * asp, 1)
    total = w * 2 + NM.MAP_GAP
    env = NM.MAP_ENV_X1 - NM.MAP_ENV_X0
    if total > env:
        # 寬度不夠 → 改由寬度決定（高度跟著縮），並回報實際餘裕
        w = round((env - NM.MAP_GAP) / 2, 1)
        h = round(w / asp, 1)
        total = w * 2 + NM.MAP_GAP
    x0 = round(NM.MAP_ENV_X0 + (env - total) / 2, 1)
    box1 = {"x": x0, "y": NM.MAP_Y, "w": w, "h": h}
    box2 = {"x": round(x0 + w + NM.MAP_GAP, 1), "y": NM.MAP_Y, "w": w, "h": h}
    return box1, box2, meta


def wan(n):
    """與引擎 Utils.voteWan 同一套「萬」制寫法（頁眉四行數據用）。"""
    n = int(round(n))
    if abs(n) <= 10000:
        return str(n)
    w, rest = divmod(n, 10000)
    return ("%d萬" % w) if rest == 0 else ("%d萬%04d" % (w, rest))


# ---------------------------------------------------------------- 建一場
def build():
    boards = load_county_boards()
    parties, est_seats, totals = aggregate(boards)
    valid = totals["valid"]
    turnout = round(totals["cast"] / float(totals["electorate"]) * 100, 2)

    # ★ 2026-11-28（使用者指定）：看板上印的席次是「國民黨 15／民進黨 6／
    #   民眾黨 1」（見 national_map.PARTY_SEATS），不是逐場推估出來的。
    #   推估值仍然算出來寫進 log，方便之後比對。
    seats = {p: NM.PARTY_SEATS.get(p, NM.UNLISTED_SEATS) for p in parties}
    seats_total = sum(seats.values())
    # ★ 2026-11-29：使用者指定的席次合計（11+9+1+0=21）與應選 22 席差 1，
    #   依使用者指示照印這組數字，不再因為合計對不上而中斷。
    if seats_total != len(boards):
        print("  [提醒] 指定席次合計 %d ≠ 應選 %d 席（使用者指定值，照印）"
              % (seats_total, len(boards)))

    # ---- 候選人（＝政黨） ----
    # 「有名有姓的大黨」= national_map.PARTY_SHORT 收錄的；其餘一律算其他政黨，
    # 逐黨列名（＝台北市底部那一套清單格），真的多到列不下才收成一列。
    named = [p for p in parties if p in NM.PARTY_SHORT]
    named.sort(key=lambda p: -parties[p]["votes"])
    others = [{"name": p, "votes": parties[p]["votes"],
               "seats": seats.get(p, 0)}
              for p in parties if p not in NM.PARTY_SHORT]
    others.sort(key=lambda o: -o["votes"])

    cands = []
    for p in named:
        short, en = NM.PARTY_SHORT[p]
        leader = NM.PARTY_LEADER.get(p)
        cand = {
            "key": short.lower(),
            "name": p,
            "nameEn": "",
            "party": p,
            "partyShort": short,
            "partyEn": en,
            "number": len(cands) + 1,
            "votes": parties[p]["votes"],
            "pct": round(parties[p]["votes"] / float(valid) * 100, 2),
            "elected": False,          # 政黨沒有「當選」這回事，主卡不蓋當選章
            "seats": seats.get(p, 0),  # → 姓名左邊的席次牌（c.seats）
            # 副行＝黨主席；沒有主席（無黨籍）就留白，卡片仍保留四行的節奏
            "sub": leader or "",
        }
        if leader:
            # 主卡（得票前兩名）的大字姓名印主席名，黨名留在 chip 上
            cand["leader"] = leader
        col = CM.PARTY_COLOR.get(p) or NM.PARTY_COLOR.get(p)
        if col:
            cand["color"] = col
        cands.append(cand)

    n_others = len(others)
    if n_others > NM.OTHERS_MAX_ROWS:
        others_votes = sum(parties[p]["votes"] for p in others)
        others_seats = sum(seats.get(p, 0) for p in others)
        others = [{"name": "其他政黨", "votes": others_votes,
                   "seats": others_seats}]
    for o in others:
        cands.append({
            "key": "oth%d" % (len(cands) + 1),
            "name": o["name"],
            "nameEn": "",
            "party": "其他政黨",         # 只影響 chip 分組，清單格不印政黨
            "partyShort": "OTH",
            "partyEn": "",
            "number": len(cands) + 1,
            "votes": o["votes"],
            "pct": round(o["votes"] / float(valid) * 100, 2),
            "elected": False,
            "seats": o["seats"],
            "sub": "",
            # 小黨各自的主色（county_map.PARTY_COLOR）；沒有登記的用統一灰藍
            "color": CM.PARTY_COLOR.get(o["name"]) or NM.PARTY_COLOR["其他政黨"],
        })
    print("  · 其他政黨 %d 家 → %s" % (n_others,
          "清單格逐黨列出" if n_others <= NM.OTHERS_MAX_ROWS
          else "超過上限 %d，收成單列「其他政黨」" % NM.OTHERS_MAX_ROWS))

    # ★ 2026-11-28（使用者指定）：
    #   ① 台灣民眾黨排第 3、無黨籍排第 4（不看得票多寡）；
    #   ② 第 4 名以後（無黨籍＋所有小黨）一律用無黨籍那個灰，不再各給一個顏色。
    for c in cands:
        if c["party"] not in NM.COLOR_PARTIES:
            c["color"] = NM.GRAY_COLOR
        o = NM.PARTY_ORDER.get(c["party"])
        if o is not None:
            c["order"] = o

    # ---- 版面 ----
    map_box, map2_box, asset_meta = plan_maps()
    legend_box = dict(asset_meta["legend"]["box"])
    layout = {
        # 圖例擺在頁眉右側 → allowInHeader 讓 verify_layout 的 L3 不對整塊頁眉判定
        "legend": dict(legend_box, disabled=False, inner=0, title="",
                       allowInHeader=True),
        # ★ 地圖不加底板（與 2022 版一致）：直接貼在看板底色／街景上
        "map": dict(map_box, src="assets/map.png"),
        "map2": dict(map2_box, src="assets/map2.png", enabled=True,
                     allowWithLegend=True),
        # ★ 底部得票比例帶關掉：小卡帶已經把席次／得票率／票數都講完了
        "ribbon": {"disabled": True},
        # 政黨多 → 只留 2 張窄卡，其餘（其他政黨）進清單格
        "minors": dict(NM.MINORS),
    }

    # ---- 頁眉 ----
    # ★ 2026-11-28（使用者要求）：右側色卡改成「時任總統」賴清德
    #   （2026/11/28 投票當下在位）。與 2022 版同一個位置、同一套三行字。
    header = {
        "role": "時任總統",
        "name": "賴清德",
        "party": "民主進步黨",
        "partyShort": "DPP",
        "stats": [
            {"label": "投票率", "value": "%.2f%%" % turnout},
            {"label": "有效票", "value": wan(valid) + " 票"},
            {"label": "無效票", "value": wan(totals["invalid"]) + " 票"},
            {"label": "選舉人數", "value": wan(totals["electorate"]) + " 人"},
        ],
    }

    meta_meta = {
        "election": CM.ELECTION,
        "electionEn": CM.ELECTION_EN,
        "year": CM.YEAR,
        "date": CM.VOTE_DATE, "dateEn": CM.VOTE_DATE_EN,
        "country": CM.COUNTRY,
        "countryEn": CM.COUNTRY_EN,
        # 所有阿拉伯數字改用日期塊那支字型（與 2022 全國看板一致）
        "figures": "display",
        "office": "全國 22 縣市長",
        "officeEn": "County Magistrates & Mayors, All 22",
        "county": "全國", "countyShort": "全國",
        # ★ 2026-11-28（使用者要求）：標題下面那行縣市名不畫（見 layers.js）。
        #   meta.county 仍留「全國」—— PNG 檔名、清單、rail 都靠它。
        "countyLine": False,
        "electorate": totals["electorate"],
        "turnout": turnout,
        "validVotes": valid,
        "invalidVotes": totals["invalid"],
        "castVotes": totals["cast"],
        # 資料來源說明（引擎不讀，寫給人看 / 之後比對用）
        "dataNote": ("票數＝22 場縣市看板（中選會 2026 開票結果）逐場彙總；"
                     "席次＝國民黨 15／民進黨 6／民眾黨 1（2026-11-28 指定）；"
                     "地圖＝2026九合一_县市得票率地图／2026九合一_乡镇市区得票率地图"),
        "header": header,
    }

    meta = {"id": BOARD_ID, "meta": meta_meta, "candidates": cands,
            "districts": [], "layout": layout}
    board = {
        "meta": dict(meta_meta, id=BOARD_ID, layout=layout),
        "candidates": cands, "districts": [],
        "geojson": {"type": "FeatureCollection", "features": []},
    }

    src_dir = os.path.join(SRC_BOARDS, BOARD_ID)
    out_dir = os.path.join(DIST_BOARDS, BOARD_ID)
    os.makedirs(src_dir, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)

    with open(os.path.join(src_dir, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    with open(os.path.join(out_dir, "board.js"), "w", encoding="utf-8") as f:
        f.write("/* 自動產生，請勿手改。\n"
                "   來源：board/src/boards/2026-<縣市>/meta.json（22 場彙總）\n"
                "   建置：board/src/tools/_gen_national.py（2026 全國縣市長看板）\n"
                "*/\n")
        f.write("window.BOARD = " + json.dumps(board, ensure_ascii=False) + ";\n")

    files = {
        "emblem.png": "../../assets/share/emblem.png",
        "roc_flag.png": "../../assets/share/roc_flag.png",
        "street_bg.png": "../../assets/bg/north.png",
        "mark_elected.png": "../../assets/share/mark_elected.png",
        "map.png": "../../assets/national/county.png",
        "map2.png": "../../assets/national/town.png",
        "legend.png": "../../assets/national/legend.png",
    }
    # 政黨徽章：只有真的有素材的才登記（其他政黨沒有 → 引擎退回色塊）
    for s in sorted({c["partyShort"] for c in cands}):
        key = s.lower()
        if os.path.isfile(os.path.join(BOARD, "dist", "assets", "party",
                                       "party_%s.png" % key)):
            files["party_%s.png" % key] = "../../assets/party/party_%s.png" % key

    with open(os.path.join(out_dir, "board.files.js"), "w", encoding="utf-8") as f:
        f.write("/* 自動產生，請勿手改。邏輯素材名 -> 實際檔案。\n"
                "   建置：board/src/tools/_gen_national.py\n*/\n")
        f.write("window.BOARD_FILES = " +
                json.dumps({"files": files}, ensure_ascii=False, indent=2) + ";\n")

    shutil.copyfile(ENGINE_INDEX, os.path.join(out_dir, "index.html"))

    # ---- log ----
    print("  ✓ %s  縣市 %d 場  應選 %d 席  有效票 %s  投票率 %.2f%%"
          % (BOARD_ID, len(boards), seats_total, format(valid, ","), turnout))
    print("    席次（指定，看板印這組）：" + "／".join(
        "%s %d" % (k, v) for k, v in
        sorted(seats.items(), key=lambda kv: -kv[1]) if v))
    print("    席次（逐場推估，僅供對照）：" + "／".join(
        "%s %d" % (k, v) for k, v in
        sorted(est_seats.items(), key=lambda kv: -kv[1])))
    print("    地圖框  map %s / map2 %s（成品 %d×%d，寬高比 %.4f）"
          % (map_box, map2_box, asset_meta["maps"]["county"]["w"],
             asset_meta["maps"]["county"]["h"],
             asset_meta["maps"]["county"]["aspect"]))
    for c in cands:
        print("    %-12s %-4s %10s  %5.2f%%  %2d 席  %s"
              % (c["name"], c["partyShort"], format(c["votes"], ","),
                 c["pct"], c["seats"], c.get("leader") or c.get("sub") or ""))


def main():
    if not os.path.isfile(NM.OUT_META):
        raise SystemExit("缺 dist/assets/national/maps.json —— 先跑 "
                         "python src/tools/build_national_assets.py")
    build()


if __name__ == "__main__":
    main()
