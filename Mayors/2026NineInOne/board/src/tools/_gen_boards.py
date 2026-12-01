# -*- coding: utf-8 -*-
"""_gen_boards.py —— 2026 九合一縣市長選舉 22 縣市看板建置器。

★ 從 2022NineInOne/board 移植（2026-11-27），資料來源整組換掉、版式與繪製不動。

讀三份資料，為每縣市產一場看板：
  1. ../wiki.txt —— 22 張「2026年○○選舉結果」表：號次／候選人／政黨，
     以及該縣市的「選舉人數」（2026 真值，目前只有花蓮縣缺，退回 2022 的值）。
  2. 2022NineInOne/data/*.xlsx —— **占位票數**：上一屆各候選人的得票，
     按政黨彙總後分配給本屆同黨候選人（見 placeholder_shares）。
  3. 2022NineInOne/Wikipedia.txt —— 投票率／無效票比率（拿來推估本屆的
     投票數與有效票，讓頁眉四行數據彼此自洽）。
  4. county_map.INCUMBENTS —— 頁眉右側「時任縣市長」色卡。

輸出（源碼進 src/boards/<id>/，產物進 dist/boards/<id>/）：
  board/src/boards/<id>/meta.json
  board/dist/boards/<id>/board.js       （window.BOARD，canonical）
  board/dist/boards/<id>/board.files.js （邏輯素材名 → 實際路徑）
  board/dist/boards/<id>/index.html     （薄殼，複製 template）

★ 占位票數的口徑（重要，換真資料前請先看這段）
  ------------------------------------------------------------------
  本屆（2026）還沒有任何一張票，看板上的數字全部是**占位**：

  · 每位候選人的「基礎權重」= 上一屆**同一個政黨**在該縣市的總得票，
    同黨多人（例如 2026 金門縣 6 位無黨籍）則均分。
  · 上一屆沒有同黨候選人的小黨（麻將黨、SoR、三勢、司正、司改、工黨、台聯）
    給一個名目權重：已知政黨權重合計的 1.5%（每人），免得全 0。
  · 權重正規化到 100% 後乘上「推估有效票」，再用最大餘數法取整
    （保證各候選人票數合計 = 有效票，得票率合計 = 100%）。
  · 推估有效票：選舉人數(2026) × 投票率(2022) = 投票數 → 扣掉無效票(2022 比率)。
    → 所以「投票率」印的是上一屆的實際投票率，四行數據彼此自洽。

  ★ 為什麼不直接照抄 2022 的票數：本屆候選人跟上一屆不是同一批人，
    直接抄名字對不上；按政黨彙總再分配，至少「各黨相對強弱」與上一屆一致。

  ★ 已知失真：上一屆有「同黨分裂」的縣市，按政黨彙總會失真得很明顯 ——
    例如苗栗縣 2022 藍營分裂（鍾東錦以無黨籍拿下 12 萬票、國民黨候選人只有 3 萬），
    2026 只剩國民黨籍的鍾東錦，占位數字會低估他。這類場次等開票資料進來就好。

  ★ 另一個口徑：--prediction 改用 map/ 底下那份 2026 得票率**預測**
    （全臺灣2026_九合一預測_縣市版_稽核.md）當錨點 —— 領先者直接用預測區間
    中位數，其餘候選人再依上一屆政黨得票分配剩下的百分比。
    預設**不開**：使用者要求「暫時以上一屆的數據占位」，且地圖也是 2022 的，
    兩者口徑一致比較不會互相打架。

執行：
    python src/tools/_gen_boards.py               # 全部 22 縣市（上一屆占位）
    python src/tools/_gen_boards.py 臺北市         # 只做臺北市
    python src/tools/_gen_boards.py --prediction  # 改用 2026 預測得票率當錨點
"""
import json
import os
import re
import shutil
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import county_map as CM
import map_packer as MP

BOARD = CM.ROOT
SRC_BOARDS = os.path.join(BOARD, "src", "boards")
DIST_BOARDS = os.path.join(BOARD, "dist", "boards")
ENGINE_INDEX = os.path.join(BOARD, "src", "templates", "index.html")

# 沒有上一屆同黨得票的小黨，每人拿「已知政黨權重合計」的這個比例。
UNKNOWN_PARTY_REL = 0.015


# ---------------------------------------------------------------- wiki.txt 解析
def parse_wiki_2026():
    """解析 wiki.txt 的 22 張「選舉結果」表。

    回傳 {縣市: {"candidates": [{"number","name","party"}...],
                 "electorate": int|None}}

    表的樣子（tab 分隔）：
        2026年臺北市市長選舉結果
        號次	候選人	政黨	得票數	得票率	當選標記
        1	郭璽	台灣麻將最大黨
        2	林志成	 無黨籍
        …
        選舉人數	2,031,431

    ★ 政黨欄常寫成「民主進步黨 民主進步黨」（簡稱重複一次），取第一個詞。
    ★ 嘉義市的表頭是「推薦之政黨」，欄位位置一樣（第 3 欄），不必特判。
    """
    lines = open(CM.WIKI_TXT, encoding="utf-8").read().splitlines()
    out, cur = {}, None

    for raw in lines:
        ln = raw.strip()

        # 標題：「2026年臺北市市長選舉結果」→ 臺北市
        if ln.startswith("2026年") and ln.endswith("選舉結果") and "主條目" not in ln:
            name = ln[len("2026年"):-len("選舉結果")]        # 臺北市市長 / 宜蘭縣縣長
            if name.endswith(("市市長", "縣縣長")):
                name = name[:-2]
            if name in CM.COUNTIES:
                cur = name
                out[cur] = {"candidates": [], "electorate": None}
            else:
                cur = None
            continue

        if cur is None:
            continue

        # 候選人列：「1\t郭璽\t台灣麻將最大黨\t\t\t」
        if re.match(r"^\d+\t", raw):
            cells = raw.split("\t")
            num = int(cells[0])
            name = cells[1].strip()
            party = (cells[2].strip().split() or [""])[0] if len(cells) > 2 else ""
            if name:
                out[cur]["candidates"].append(
                    {"number": num, "name": name, "party": party})
            continue

        # 選舉人數：「選舉人數\t2,031,431」
        if ln.startswith("選舉人數"):
            val = ln.split("\t")[-1].replace(",", "").strip()
            if val.isdigit():
                out[cur]["electorate"] = int(val)

    missing = [c for c in CM.COUNTY_ORDER if c not in out]
    if missing:
        raise RuntimeError("wiki.txt 缺這些縣市的候選人表：%s" % "、".join(missing))
    for c in CM.COUNTY_ORDER:
        if not out[c]["candidates"]:
            raise RuntimeError("%s 的候選人表是空的（wiki.txt 格式變了？）" % c)
    return out


# ---------------------------------------------------------------- wiki 支持關係
# 「各政黨參選情況」那張表（wiki.txt 的中段）記了誰支持誰，例如
#   嘉義縣  民主進步黨=蔡易餘  中國國民黨=（支持吳品叡）  無黨籍=蔡松益/吳品叡
#   花蓮縣  民主進步黨=（支持張峻） …
# 這批「背書」是占位票數的關鍵：沒有它，2026 只推兩人的縣市（嘉義縣、連江縣…）
# 會因為「上一屆那個黨這次沒推人」而把整黨票灌給剩下的唯一候選人，
# 出現 98% 這種一看就假的數字。
SUPPORT_COL = {0: 2, 1: 1, 2: 5}      # 欄序（去掉縣市欄後）→ 政黨組別：DPP / KMT / TPP


def parse_wiki_support():
    """回傳 {縣市: {候選人姓名: {組別, ...}}}（含被背書政黨的組別）。

    表格是 tab 分隔、**儲存格裡有換行**（一個格子放多位候選人），
    所以同一縣市會橫跨好幾行：以「行首是縣市名」判斷新的一列，
    其餘行併回上一列的最後一格（用 \\n 接，不要用 tab）。
    """
    lines = open(CM.WIKI_TXT, encoding="utf-8").read().splitlines()
    records, cur = [], None
    for raw in lines:
        if "\t" not in raw:
            continue
        head = raw.split("\t")[0].strip()
        if head in CM.COUNTIES:
            cur = {"county": head, "cells": raw.split("\t")[1:]}
            records.append(cur)
        elif cur is not None:
            cur["cells"][-1] += "\n" + raw

    out = {}
    for rec in records:
        county = rec["county"]
        cells = rec["cells"]
        # ★ 同一縣市在檔案裡會出現兩次（「各政黨參選情況」與「當選人」表），
        #   後者沒有背書資訊 —— 用 update 疊上去，不能用 = 覆寫成空的。
        sup = out.setdefault(county, {})
        for col, group in SUPPORT_COL.items():
            if col >= len(cells):
                continue
            cell = cells[col]
            for name in re.findall(r"（支持([^）]+)）", cell):
                name = name.strip()
                sup.setdefault(name, set()).add(group)
    return out


# ---------------------------------------------------------------- 2022 占位資料
def parse_2022_persons(county):
    """2022 該縣市每位候選人的得票與黨籍組別 → {姓名: (票數, 組別)}。

    xlsx 是「一欄一位候選人」（欄名 <姓名>（<號次>）_得票數），
    黨籍查 2022 專案的 CAND_PARTY（與 2022 看板同一份表）。
    """
    df = pd.read_excel(CM.data_path(county), sheet_name="縣市級別")
    row = df.iloc[0]
    out = {}
    for col in df.columns:
        if not col.endswith("_得票數") or col == "當選人":
            continue
        name = CM.clean_name(re.sub(r"（\d+）$", "", col[: -len("_得票數")]))
        grp = CM.CM2022.CAND_PARTY.get(name, CM.CM2022.CAND_PARTY.get(
            CM.CM2022.clean_name(name), 0))
        out[name] = (int(row[col]), grp)
    return out


def parse_2022_stats():
    """2022 各縣市的選舉人數／投票數／有效票／無效票／投票率。

    照 2022 看板建置器的做法：先記「標題行 → 縣市」，遇到「选举人数」行
    往上找最近的標題（Wikipedia.txt 是簡體、「鍵\\t　數值」五行連寫）。
    """
    # Wikipedia.txt（2022）是簡體標題，這裡只做「標題字串 → 繁體縣市 key」對照
    title_map = {
        "台北市": "臺北市", "新北市": "新北市", "桃园市": "桃園市", "台中市": "臺中市",
        "台南市": "臺南市", "高雄市": "高雄市", "基隆市": "基隆市", "宜兰县": "宜蘭縣",
        "新竹县": "新竹縣", "新竹市": "新竹市", "苗栗县": "苗栗縣", "彰化县": "彰化縣",
        "南投县": "南投縣", "云林县": "雲林縣", "嘉义县": "嘉義縣", "嘉义市": "嘉義市",
        "屏东县": "屏東縣", "花莲县": "花蓮縣", "台东县": "臺東縣", "澎湖县": "澎湖縣",
        "金门县": "金門縣", "连江县": "連江縣",
    }
    lines = open(CM.WIKI_2022, encoding="utf-8").read().splitlines()

    def num(s):
        s = s.replace(",", "").replace("％", "%").replace("%", "").strip()
        return float(s)

    title_at = {}
    for i, ln in enumerate(lines):
        m = re.search(r"2022年(.+?)(?:市|县)长选举结果", ln)
        if m and title_map.get(m.group(1)):
            title_at[i] = title_map[m.group(1)]

    out = {}
    for i, ln in enumerate(lines):
        if "选举人数" not in ln:
            continue
        key = None
        for j in range(i, -1, -1):
            if j in title_at:
                key = title_at[j]
                break
        if key is None or key in out:
            continue
        d = {}
        for k in range(i, min(i + 6, len(lines))):
            line = lines[k]
            if "选举人数" in line:
                d["electorate"] = int(num(line.split("选举人数")[1]))
            elif "投票数" in line:
                d["cast"] = int(num(line.split("投票数")[1]))
            elif "有效票" in line:
                d["valid"] = int(num(line.split("有效票")[1]))
            elif "无效票" in line:
                d["invalid"] = int(num(line.split("无效票")[1]))
            elif "投票率" in line:
                d["turnout"] = num(line.split("投票率")[1])
        if d.get("cast"):
            out[key] = d
    return out


# ---------------------------------------------------------------- 真實開票結果
def parse_results_2026():
    """讀 fetch_cec_2026.py 產出的 <縣市>_2026县市长选举.xlsx（「全县汇总」表）。

    回傳 {縣市: {"electorate","turnout","cast","valid","invalid",
                 "candidates":[{number,name,party,votes,pct}...]}}

    ★ 中選會的政黨全稱與本專案不同（無黨籍及未經政黨推薦／台聯黨），
      一律先過 county_map.normalize_party 再交給 party_group / party_short。
    """
    out = {}
    for county in CM.COUNTY_ORDER:
        path = os.path.join(CM.RESULT_DIR, "%s_2026县市长选举.xlsx" % county)
        if not os.path.isfile(path):
            continue
        df = pd.read_excel(path, sheet_name="全县汇总", header=0)

        def num(val):
            if val is None or val == "":
                return None
            return int(float(str(val).replace(",", "").strip()))

        kv = {}
        for _, row in df.iterrows():
            key = row.iloc[0]
            if isinstance(key, str) and key.strip():
                kv[key.strip()] = row.iloc[1]

        cands = []
        for key, val in kv.items():
            m = re.match(r"^(\d+)\s*号\s*(.+)$", key)
            if not m or not isinstance(val, str):
                continue
            mm = re.match(r"^(.+?)｜\s*([\d,]+)\s*票（([\d.]+)%）", val)
            if not mm:
                continue
            cands.append({
                "number": int(m.group(1)),
                "name": m.group(2).strip(),
                "party": CM.normalize_party(mm.group(1).strip()),
                "votes": int(mm.group(2).replace(",", "")),
                "pct": float(mm.group(3)),
            })
        if not cands:
            continue
        cands.sort(key=lambda c: c["number"])
        out[county] = {
            "electorate": num(kv.get("选举人")),
            "turnout": float(str(kv.get("投票率(%)", 0)).replace("%", "")),
            "cast": num(kv.get("投票数")),
            "valid": num(kv.get("有效票")),
            "invalid": num(kv.get("无效票")),
            "candidates": cands,
        }
    return out


# ---------------------------------------------------------------- 2026 預測（可選）
def parse_prediction():
    """解析 map/ 底下的 2026 得票率預測表 → {縣市: (政黨, 取色得票率)}。

    只在 --prediction 模式用到。表格長這樣：
        | 1 | 臺北市 | 中國國民黨 | 50–55 | 52.5 | `#00A2E8` | — |
    """
    if not os.path.isfile(CM.PREDICTION_MD):
        return {}
    out = {}
    for ln in open(CM.PREDICTION_MD, encoding="utf-8"):
        if not ln.lstrip().startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) < 5 or not cells[0].isdigit():
            continue
        county, party = cells[1], cells[2]
        try:
            share = float(cells[4])
        except ValueError:
            continue
        if county in CM.COUNTIES:
            out[county] = (party, share)
    return out


# ---------------------------------------------------------------- 票數分配
def _weights(cands, persons, support):
    """每位候選人的基礎權重（＝上一屆得票的「續用＋移轉」）。

    規則（把每一張 2022 的票都指派給**唯一**一位 2026 候選人，不重複計算）：

      ① 上一屆本人再戰 → 他自己的票直接歸他（例：蔣萬安、鍾東錦、高虹安）。
      ② 上一屆同黨、這次沒選的人 → 進「政黨票池」，由本屆該黨候選人均分。
      ③ 上一屆有背書關係（wiki 的「（支持○○）」）→ 被背書者也可分該黨票池。
      ④ 同一組別裡「本人已經自帶同黨票」的不再從票池分一次（避免重複）。

    這一步是占位數字的關鍵：沒有 ③，2026 只推兩人的縣市（嘉義縣、連江縣）
    會把「上一屆那個黨」的票硬塞給剩下的唯一候選人，出現 98% 這種假數字。
    """
    names = {c["name"] for c in cands}
    pool = {}
    for name, (votes, grp) in persons.items():
        if name not in names:
            pool[grp] = pool.get(grp, 0) + votes

    conn, personal_grp, w = [], {}, []
    for c in cands:
        g = c["group"]
        groups = {g} | support.get(c["name"], set())
        conn.append(groups)
        own = persons.get(c["name"])
        personal_grp[c["name"]] = own[1] if own else None
        w.append(own[0] if own else 0)

    # 政黨票池：分給「有連結、且自己沒有同組票」的候選人
    for g, votes in pool.items():
        ben = [i for i, c in enumerate(cands)
               if g in conn[i] and personal_grp[c["name"]] != g]
        if not ben:
            continue
        for i in ben:
            w[i] += votes / float(len(ben))

    if sum(w) <= 0:                       # 整場都對不上（資料大改時）→ 均分
        return [1.0] * len(cands)

    # 完全沒有基礎權重的（新小黨）給名目權重，免得 0 票
    nominal = sum(w) * UNKNOWN_PARTY_REL
    return [x if x > 0 else nominal for x in w]


def placeholder_shares(cands, persons, support, pred=None):
    """回傳每位候選人的得票率（%，合計 100）。"""
    w = _weights(cands, persons, support)

    # --prediction：領先者吃預測區間中位數，其餘候選人分剩下的
    if pred:
        lead_party, lead_share = pred
        idx = [i for i, c in enumerate(cands) if c["party"] == lead_party]
        if idx:
            lead = idx[0]
            rest = [i for i in range(len(cands)) if i != lead]
            rest_total = sum(w[i] for i in rest)
            shares = [0.0] * len(cands)
            shares[lead] = lead_share
            for i in rest:
                shares[i] = ((100.0 - lead_share) * (w[i] / rest_total)
                             if rest_total > 0 else
                             (100.0 - lead_share) / max(1, len(rest)))
            return shares

    total = sum(w)
    return [x / total * 100.0 for x in w]


def votes_from_shares(shares, valid):
    """把得票率換成整數票，用最大餘數法讓合計剛好等於有效票。"""
    raw = [s / 100.0 * valid for s in shares]
    out = [int(x) for x in raw]
    rest = valid - sum(out)
    order = sorted(range(len(raw)), key=lambda i: raw[i] - out[i], reverse=True)
    for i in range(rest):
        out[order[i % len(order)]] += 1
    return out


# ---------------------------------------------------------------- 兩張地圖的擺位
# 與 2022 版逐字相同：框＝圖（依各自寬高比反算），取兩張面積和最大的一組。
MAP_ENV = {"x": 552, "y": 196, "w": 1464}
MAP_TOP_SAFE = 236
# ★ 2026-11-29（需求）：「各個縣市的主地圖放大一點」——
#   上下界重寫成下面三個常數，圖可以往上頂到圖例下緣、往下吃小卡帶上緣。
#   墨跡判定與讓位算法見 _plan_single_map()。
MAP_TOP_MIN = 200          # 圖頂上限（圖例 62..180 之下再留 20px）
MAP_BOTTOM_MINOR = 1256    # 有小卡帶：底線（小卡帶 1272 之上 16px）
MAP_BOTTOM_FREE = 1432     # 只有 2 位候選人（沒有小卡帶）：底線（同小卡帶底緣）
INK_PAD = 8                # 墨跡與卡片之間至少留的淨空
MAX_SHIFT = 200            # 為了避開第 3 名高卡，最多允許偏離置中多少 px
# ★ 2026-11-28（需求）：底部得票比例帶移除後，小卡帶從 1230–1390 下移到
#   1272–1432，地圖可多往下吃 42px。兩個底線同步 +42：
#     - 堆疊版（村圖在上、鄉鎮圖在下）原底線 1092 → 1134；
#     - 併排版（村圖高卡、鄉鎮圖在右）原底線 1230 → 1272。
#   逐縣市專用底線可寫進下面兩張表（鍵＝縣市全稱），沒寫的用預設值。
MAP_BOTTOM_SAFE = 1134
MAP_BOTTOM_TALL = 1272
MAP_BOTTOM_SAFE_BY_COUNTY = {}
MAP_BOTTOM_TALL_BY_COUNTY = {}
MAP_GAP = 36
TOWN_MIN_SHORT = 200
TOWN_MIN_REL = 0.40

# ★ 2026-11-29（需求）：高雄市／新竹縣／宜蘭縣的主圖再放大一點。
#   這三張都是「高瘦」圖，原本高度被 MAP_BOTTOM_SAFE(1134) 卡住；放寬到 1264
#   （仍在小卡帶 1272 之上），並在會壓到第 3 名高卡時把圖貼左（見 _plan_single_map）。
MAP_BOTTOM_BY_COUNTY = {"高雄市": 1264, "新竹縣": 1264, "宜蘭縣": 1264}
# ★ 2026-11-29（需求）：「嘉義市的地圖太大了需要留白」——
#   嘉義市圖形方正，_plan_single_map 會把外接框撐到 MAP_ENV 全寬
#   （1464×1043），左右幾乎貼到主卡、上下貼到圖例與小卡帶。
#   這裡給逐縣市的「地圖縮放係數」（<1 縮小）：h_max 先乘上係數再進入
#   原本的尺寸／置中搜尋，縮完的地圖照樣居中，四周自然留出白。
#   沒列到的縣市＝1.0（行為不變）。
MAP_SCALE_BY_COUNTY = {"嘉義市": 0.85}
MINOR1_LEFT = 1490          # 第 3 名高卡左緣約 1496，留 6px 淨空
# ★ 2026-11-28 第二輪：使用者指出「輔助圖太小」。原本為了放大主圖把下限
#   壓到 0.30，反而讓鄉鎮圖縮到 300px 上下，方向不對。現在改成：
#     - 候選人多（底部小卡帶佔滿）的縣市 → 下限提到 0.50，主圖略縮、
#       輔助圖放大到 470–650px（詳見 place_map2 的空位搜尋）。
#     - 候選人少（≤3 人）的縣市 → 下限維持 0.30 讓主圖最大，
#       輔助圖改放到底部空出來的「第 4 名以後」區域，面積可以多好幾倍。
TOWN_MIN_REL_BY_COUNTY = {
    "新北市": 0.50, "新竹市": 0.50, "苗栗縣": 0.50,
    "嘉義市": 0.50, "臺南市": 0.50, "金門縣": 0.50,
    "基隆市": 0.50, "彰化縣": 0.50, "雲林縣": 0.50,
}
VILLAGE_AREA_MIN = 1.35
# 逐場的輔助圖裝飾（白虛線外框）。空的縣市不畫。
MAP2_DASH_BY_COUNTY = {
    # inset 取負值 = 框線畫在圖框外面：馬祖的島一直長到圖框邊緣，
    # 往內縮的框線會直接切在島上。
    "連江縣": {"color": "#ffffff", "width": 3, "pattern": [18, 14],
               "radius": 26, "inset": -16, "opacity": 0.92},
}
# 台北原本為避開主圖墨跡把右欄往右推 85px；主圖 frame 收窄後墨跡右緣
# 約 x1426，右欄從 x1503 起就够安全， inset 已不需要（L10 會把關）。
MAP_BAND_INSET = {}
# 候選人只有 3 位時，底部只剩第 3 名高卡（右緣約 x1485 起），
# 左邊整片可讓給輔助圖；保守取 x ≤ 1460。
MINOR1_RIGHT = 1460
# 小卡帶底緣（Layout.minors.y + h = 1432）；沒有小卡時輔助圖可用到這裡。
MINORS_BOTTOM = 1432
MAP_TALL_OFF = {"彰化縣"}

# ★ 手排版位（2026-11-28 需求）：「這幾場的兩張地圖是我們自己在修圖軟體裡擺好的」。
#
#   做法：先出「不放地圖」的空白版（dist/dist_png_nomap/2026/<縣市>.png），
#   在 Photoshop 之類的工具裡把 map.png / map2.png 拖到想要的落點與大小，
#   存檔後就成了一張**設計稿**。設計稿是像素，引擎要的是 {x, y, w, h} ——
#   src/tools/map_measure.py 負責把像素量回參數（差分 → 逐檔掃縮放的掩膜 SSD
#   → 兩種疊放次序各做一次座標下降 → 換算回 2560×1440）。
#
#   表裡有的縣市**直接採用**，不再交給 map_packer / place_map2 重排：
#   自動排法會排出「面積更大」但跟我們設計不一樣的構圖（這也是要這張表的原因）。
#   要改某一場的位置，改 map_manual.json 就好，不必動程式。
MANUAL_MAP_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "map_manual.json")
_MANUAL_CACHE = None


def manual_map(county):
    """手排版位：回傳 {"map": {...}, "map2": {...}}（版面座標）或 None。"""
    global _MANUAL_CACHE
    if _MANUAL_CACHE is None:
        try:
            with open(MANUAL_MAP_JSON, encoding="utf-8") as f:
                _MANUAL_CACHE = json.load(f)
        except (OSError, ValueError):
            _MANUAL_CACHE = {}
    e = _MANUAL_CACHE.get(county)
    if not e or "map" not in e or "map2" not in e:
        return None
    return e


def _cap_town(area1, w2, r2):
    h2 = w2 / r2
    max_a2 = area1 / VILLAGE_AREA_MIN
    if w2 * h2 > max_a2:
        k = (max_a2 / (w2 * h2)) ** 0.5
        w2 *= k
        h2 *= k
    return w2, h2


def _ok(w1, h1, w2, h2, rel):
    a1, a2 = w1 * h1, w2 * h2
    if a1 < VILLAGE_AREA_MIN * a2:
        return False
    s1, s2 = max(w1, h1), max(w2, h2)
    if s2 < TOWN_MIN_SHORT:
        return False
    return s2 >= rel * s1


def _plan_one(r1, r2, W, H1, H2, gap, mode, rel=TOWN_MIN_REL):
    best = None
    if mode == "stack":
        w1_max = min(W, r1 * (H1 - gap))
        w1 = 4
        while w1 <= w1_max:
            h1 = w1 / r1
            rem = H1 - gap - h1
            if rem > 0:
                w2, h2 = _cap_town(w1 * h1, min(W, rem * r2), r2)
                if _ok(w1, h1, w2, h2, rel):
                    score = w1 * h1 + w2 * h2
                    if best is None or score > best[0]:
                        best = (score, w1, h1, w2, h2)
            w1 += 4
    else:
        h1_max = min(H1, W / r1)
        h1 = 4
        while h1 <= h1_max:
            w1 = r1 * h1
            rem = W - gap - w1
            if rem > 0:
                w2, h2 = _cap_town(w1 * h1, min(H2, rem / r2) * r2, r2)
                if _ok(w1, h1, w2, h2, rel):
                    score = w1 * h1 + w2 * h2
                    if best is None or score > best[0]:
                        best = (score, w1, h1, w2, h2)
            h1 += 4
    return None if best is None else best[1:]


def place_map2(map_box, map2_box, county, minor_count):
    """把輔助圖放進「目前還沒被佔走的最大空位」，並放大到填滿該空位。

    ★ 2026-11-28 第二輪需求：輔助圖太小。舊邏輯把它垂直置中在主圖旁邊，
      上方留出一大片空白（台北 y236–406、嘉義市 y236–616 都是空的）。
      現在先把主圖定下來，再在兩個候選空位裡挑面積大的：
        - right：主圖右側整欄，從頁眉下緣 y236 開始往下（可一口氣往上挪）；
        - bottom：主圖下方整片，候選人少時可以吃到小卡帶底緣 y1432 ——
          也就是第 4 名以後的得票率／票數本來會放的那片區域
          （台中 3 人只有第 3 名高卡，嘉義縣／苗栗等 2 人連高卡都沒有）。
      兩個空位都與主圖框保持 MAP_GAP，因此不會壓到主圖墨跡（L10 再把關）。
    """
    r2 = map2_box["w"] / map2_box["h"]
    x_left = MAP_ENV["x"]
    x_right = MAP_ENV["x"] + MAP_ENV["w"]
    safe_bottom = MAP_BOTTOM_SAFE_BY_COUNTY.get(county, MAP_BOTTOM_SAFE)
    slots = []

    # right：右欄往上貼到頁眉下緣；只有第 3 名高卡時右欄仍要在 1134 收住
    # （高卡從 y1144 起、x1485 起，右欄與它同一水平帶會撞）。
    sx0 = map_box["x"] + map_box["w"] + MAP_GAP
    if x_right - sx0 >= TOWN_MIN_SHORT:
        slots.append((sx0, MAP_TOP_SAFE, x_right, safe_bottom, "right"))

    # bottom：主圖下方。0 位小卡（2 人）可用到 1432；1 位（3 人）只剩左半邊；
    # 2 位以上小卡帶已佔滿底部，維持 1134。
    by0 = map_box["y"] + map_box["h"] + MAP_GAP
    bx1 = x_right if minor_count == 0 else (MINOR1_RIGHT if minor_count == 1 else x_right)
    by1 = MINORS_BOTTOM if minor_count <= 1 else safe_bottom
    if by0 < by1 and bx1 - x_left >= TOWN_MIN_SHORT:
        slots.append((x_left, by0, bx1, by1, "bottom"))

    best = None
    for x0, y0, x1, y1, name in slots:
        sw, sh = x1 - x0, y1 - y0
        if sw / r2 <= sh:
            w, h = sw, sw / r2
        else:
            h, w = sh, sh * r2
        if w < TOWN_MIN_SHORT or h < TOWN_MIN_SHORT:
            continue
        if best is None or w * h > best[0]:
            # right 往上貼齊；bottom 往下貼齊（用掉候選人空出來的区域）
            py = y0 if name == "right" else y1 - h
            best = (w * h, w, h, x0, py, name)

    if best is None:
        return map2_box
    _, w, h, x0, y0, _ = best
    return {"x": round(x0, 1), "y": round(y0, 1),
            "w": round(w, 1), "h": round(h, 1)}


def _plan_single_map(county, minor_count=0):
    """本屆（SHOW_AUX_MAP=False）：只擺一張主圖 —— **放到最大、並且盡量置中**。

    可用區：左右主卡之間（MAP_ENV.x .. +w）、頁眉下（MAP_TOP_MIN）到小卡帶上緣。

    ★ 2026-11-29（使用者三條需求合併）：
      ·「各個縣市的主地圖放大一點」
      ·「高雄、新竹縣、宜蘭的地圖太靠邊了，希望地圖居中一些」
      舊版是「先把外接框塞進矩形，塞不下就整張貼左緣」，結果
        ① 高度被 MAP_BOTTOM_SAFE(1134) 卡住，圖偏小；
        ② 貼左緣的三場（高雄／新竹縣／宜蘭）明顯偏一邊。
      新版改成**墨跡感知**的搜尋（與 verify_layout L9 用同一套 48 段墨跡框）：

        1. 尺寸由大到小試（每 4px 一階，最小退到最大值的 82%）；
        2. 每個尺寸先試「置中」，再依「偏離置中多少」由小到大試左右位移
           （上限 MAX_SHIFT）—— 所以能居中就一定居中，
           只有形狀真的頂到第 3 名高卡時才讓開，而且只讓到剛好夠；
        3. 垂直同理：由「垂直置中」往上下找；
        4. 任何一段墨跡碰到「第 3 名高卡／第 4 名起小卡帶」就換下一個。

      → 優先序是「尺寸 > 置中」：先保證放大，再在可行的尺寸裡挑最居中的。
        形狀夠窄的縣市（高雄、新竹縣、宜蘭、屏東…）因此可以比舊版大 10% 上下，
        而且不再貼邊。
    """
    r = CM.map_aspect(county, CM.MAIN_MAP_LEVEL)
    x0, W = MAP_ENV["x"], MAP_ENV["w"]
    top = MAP_TOP_MIN
    bottom = MAP_BOTTOM_FREE if minor_count == 0 else MAP_BOTTOM_MINOR

    # 障礙物：第 3 名高卡、第 4 名起小卡帶（矩形取自 Layout.minors / 實測）
    blocks = []
    if minor_count >= 1:
        blocks.append((MINOR1_LEFT - 12, 1144, 1996, 1436))
    if minor_count >= 2:
        blocks.append((MAP_ENV["x"], 1268, MINOR1_LEFT - 12, 1436))

    geo, _ = MP._source(county, CM.MAIN_MAP_LEVEL)
    bands = geo["bands"]

    def hits(box):
        bx, by, bw, bh = box
        for fy0, fy1, fx0, fx1 in bands:
            xa, xb = bx + fx0 * bw - INK_PAD, bx + fx1 * bw + INK_PAD
            ya, yb = by + fy0 * bh - INK_PAD, by + fy1 * bh + INK_PAD
            for rx0, ry0, rx1, ry1 in blocks:
                if xb > rx0 and xa < rx1 and yb > ry0 and ya < ry1:
                    return True
        return False

    def offsets(span, step=16.0):
        """0, +step, -step, +2step, -2step …（先近後遠），夾在 span 內。"""
        seq = [0.0]
        k = 1
        while k * step <= span:
            seq.append(k * step)
            seq.append(-k * step)
            k += 1
        return [v for v in seq if abs(v) <= span + 0.01]

    # 尺寸由大到小掃一遍，每個尺寸掃「左右位移 × 上下位移」，用
    # score = 面積 × 置中折扣 挑最好的：
    #   面積是主目標（要放大），折扣只懲罰「不必要的偏移」——
    #   偏移 240px（≈可用寬的 16%）要換到 >10% 的面積才划算。
    h_max = min(bottom - top, W / r) * MAP_SCALE_BY_COUNTY.get(county, 1.0)
    best = None
    h = h_max
    while h >= h_max * 0.82:
        w = h * r
        if w > W:                                   # 寬度先到頂 → 退回寬度受限
            w = W
            h = W / r
        cx = x0 + (W - w) / 2.0
        y_mid = top + (bottom - top - h) / 2.0
        span_x = min(MAX_SHIFT, (W - w) / 2.0)
        span_y = (bottom - top - h) / 2.0
        for dx in offsets(span_x):
            x = cx + dx
            for dy in offsets(span_y):
                y = y_mid + dy
                if hits((x, y, w, h)):
                    continue
                score = (w * h
                         * (1.0 - 0.90 * abs(dx) / W
                                - 0.15 * abs(dy) / max(1.0, bottom - top)))
                if best is None or score > best[0]:
                    best = (score, x, y, w, h)
        h -= 8.0
    if best is not None:
        _, x, y, w, h = best
        return {"x": round(x, 1), "y": round(y, 1),
                "w": round(w, 1), "h": round(h, 1)}
    # 後備：舊行為（保底不炸）
    hh = min(bottom - top, W / r) * MAP_SCALE_BY_COUNTY.get(county, 1.0)
    ww = min(W, hh * r)
    hh = ww / r
    return {"x": round(x0 + (W - ww) / 2.0, 1),
            "y": round(top + (bottom - top - hh) / 2.0, 1),
            "w": round(ww, 1), "h": round(hh, 1)}


# ---------------------------------------------------------------- 縣市圖例擺位
# ★ 2026-11-29（需求）：「各縣市圖例的位置要和全國看板的圖例位置相同」。
#   全國看板的圖例擺在頁眉右側（national_map.LEGEND_BOX：480×118 @ 1600,62），
#   縣市看板**逐像素照抄那一格** —— x 由 1712 改回 1600（原本 1712 是
#   「接著四行數據往右排」，跟全國對不上）。
#
#   ★ 讓位的是四行數據，不是圖例：圖例左緣 1600 會壓到部分縣市的數據欄
#     （例如臺北市「203萬1431 人」右緣到 1679）。所以在引擎
#     （render/layers.js 的 HeaderLayer）加了「四行數據讓開圖例」：
#     先把「標籤＋值」的寬量出來，整條數據欄越過圖例左緣就把
#     日期塊（圓盤／年份／投票日／縣徽／數據）一起往左推，右緣停在圖例前 20px。
#     全國看板本來就放得下（數據右緣 1553），位移為 0，一格不動。
#
#   因此：圖例不再繞著地圖找空位，也不再為了讓位把地圖縮小；
#   圖例直接用全國看板那一張（同一組 color.txt 色階、含 % 刻度）。
LEG_NAT = {"src": "assets/legend_nat.png", "w": 480, "h": 118,
           "x": 1600, "y": 62}


def plan_legend(county, map_box, n):
    """回傳 (legend_layout, map_box)：圖例固定在頁眉右上角，地圖不動。"""
    lay = {"src": LEG_NAT["src"], "x": LEG_NAT["x"], "y": LEG_NAT["y"],
           "w": LEG_NAT["w"], "h": LEG_NAT["h"],
           "inner": 0, "opacity": 1, "title": "",
           "allowInHeader": True}
    return lay, map_box


def plan_maps(county, minor_count=0):
    """回傳 (map_box, map2_box)：兩張圖各佔的框（框＝圖，不留白邊）。"""
    # ★ 2026-11-29（需求）：本屆主圖用鄉鎮級、不放輔圖 → 只排一張。
    if not CM.SHOW_AUX_MAP:
        return _plan_single_map(county, minor_count), None

    # ★ 手排版位優先：設計稿反解出來的參數就是最終答案，不進自動排布。
    hand = manual_map(county)
    if hand:
        b1 = {k: round(float(hand["map"][k]), 1) for k in ("x", "y", "w", "h")}
        b2 = {k: round(float(hand["map2"][k]), 1) for k in ("x", "y", "w", "h")}
        print("    · 手排版位（設計稿反解，殘差 %.2f）：主圖 %.0f×%.0f@%.0f,%.0f  "
              "輔圖 %.0f×%.0f@%.0f,%.0f"
              % (float(hand.get("residual", 0)), b1["w"], b1["h"], b1["x"], b1["y"],
                 b2["w"], b2["h"], b2["x"], b2["y"]))
        return b1, b2

    r1 = CM.map_aspect(county, "village")
    r2 = CM.map_aspect(county, "town")
    W = MAP_ENV["w"]
    bottom_safe = MAP_BOTTOM_SAFE_BY_COUNTY.get(county, MAP_BOTTOM_SAFE)
    bottom_tall = MAP_BOTTOM_TALL_BY_COUNTY.get(county, MAP_BOTTOM_TALL)
    h_safe = bottom_safe - MAP_ENV["y"]
    h_tall = bottom_tall - MAP_ENV["y"]
    rel = TOWN_MIN_REL_BY_COUNTY.get(county, TOWN_MIN_REL)

    cands = []
    for mode in ("stack", "side"):
        if mode == "stack":
            got = _plan_one(r1, r2, W, h_safe, h_safe, MAP_GAP, mode, rel)
        else:
            got = _plan_one(r1, r2, W, h_tall, bottom_safe - MAP_TOP_SAFE,
                            MAP_GAP, mode, rel)
        if got:
            w1, h1, w2, h2 = got
            cands.append((mode, w1, h1, w2, h2))
    if not cands:
        raise RuntimeError("地圖擺位無解：%s" % county)

    cands.sort(key=lambda c: (c[1] * c[2] + c[3] * c[4], c[1] * c[2]), reverse=True)
    mode, w1, h1, w2, h2 = cands[0]

    inset = MAP_BAND_INSET.get(county, 0) if mode == "side" else 0
    if mode == "side" and county in MAP_TALL_OFF:
        got = _plan_one(r1, r2, W, h_safe, bottom_safe - MAP_TOP_SAFE,
                        MAP_GAP, "side", rel)
        if got:
            w1, h1, w2, h2 = got
            h_tall = h_safe
    if inset:
        got = _plan_one(r1, r2, W - inset, h_tall, bottom_safe - MAP_TOP_SAFE,
                        MAP_GAP, "side", rel)
        if got:
            w1, h1, w2, h2 = got
        else:
            inset = 0

    if mode == "stack":
        total = h1 + MAP_GAP + h2
        top = MAP_ENV["y"] + (h_safe - total) / 2.0
        x1 = MAP_ENV["x"] + (W - w1) / 2.0
        x2 = MAP_ENV["x"] + (W - w2) / 2.0
        map_box = {"x": x1, "y": top, "w": w1, "h": h1}
        map2_box = {"x": x2, "y": top + h1 + MAP_GAP, "w": w2, "h": h2}
    else:
        total = w1 + MAP_GAP + w2
        left = MAP_ENV["x"] + inset + (W - inset - total) / 2.0
        y1 = MAP_ENV["y"] + (h_tall - h1) / 2.0
        y2 = y1 + (h1 - h2) / 2.0
        y2 = min(y2, bottom_safe - h2)
        y2 = max(y2, MAP_TOP_SAFE)
        map_box = {"x": left, "y": y1, "w": w1, "h": h1}
        map2_box = {"x": left + w1 + MAP_GAP, "y": y2, "w": w2, "h": h2}

    for b in (map_box, map2_box):
        for k in ("x", "y", "w", "h"):
            b[k] = round(b[k], 1)
    map2_box = place_map2(map_box, map2_box, county, minor_count)

    # ★ 2026-11-28 第三輪：上面仍是「矩形互不重疊」的舊排法，這裡改按
    #   兩張圖的真實輪廓（逐掃描線墨跡跨度）在驗證器同一套模型下重新求
    #   最大總面積。以舊排法為 seed → 只增不減；形狀專用規則見 map_packer。
    packed = MP.pack(county, minor_count, seed=(map_box, map2_box),
                     time_limit=8.0)
    return packed if packed else (map_box, map2_box)


def vote_wan(n):
    """與引擎 Utils.voteWan 同一套寫法：> 1 萬用「N萬NNNN」，其餘原樣。

    頁眉四行數據是自己組字串（見下面的 header.stats），所以要在 Python 這邊
    先算成跟看板其他地方一致的格式。
    """
    v = int(round(n))
    if abs(v) <= 10000:
        return str(v)
    wan = int(v / 10000)
    rest = abs(v % 10000)
    if rest == 0:
        return "%d萬" % wan
    return "%d萬%04d" % (wan, rest)


# ---------------------------------------------------------------- 建一場
# 「不放地圖」的空白版：這幾個縣市另外出一版，主卡與頁眉照舊、中間留空，
# 方便後期自己貼圖。原版不受影響（另存 -nomap 場次 + .skip 標記）。
NOMAP_COUNTIES = ["雲林縣", "臺南市", "新北市", "臺中市", "桃園市"]


def build(county, wiki, stats2022, supports, preds, use_pred, nomap=False, real=None):
    info = wiki[county]
    stats = stats2022[county]
    real = real or {}
    elected_idx = -1

    if real:
        # ---- 真實開票結果（fetch_cec_2026.py 產出的 xlsx「全县汇总」）
        cands, votes, pcts = [], [], []
        for c in real["candidates"]:
            party = c["party"] or "無黨籍"
            cands.append({"number": c["number"], "name": c["name"],
                          "party": party, "group": CM.party_group(party)})
            votes.append(c["votes"])
            pcts.append(c["pct"])
        electorate = real["electorate"]
        turnout = real["turnout"]
        cast = real["cast"]
        valid = real["valid"]
        invalid = real["invalid"]
        # 中選會這份快照的 elected 全部是 False，且專案的「當選標誌」素材目前是
        # 佔位圖（紅色和平符號）→ 不蓋章，避免畫錯。要蓋章時把 elected 設 True 即可。
        el_from = "中選會"
        data_note = ("真實開票結果：%s 中選會各縣市彙總（fetch_cec_2026.py）；"
                     "主圖＝%s得票地圖%s"
                     % (county,
                        "村里級" if CM.MAIN_MAP_LEVEL == "village" else "鄉鎮級",
                        "＋輔圖＝鄉鎮級得票地圖" if CM.SHOW_AUX_MAP
                        else "、不放輔圖"))
    else:
        # ---- 候選人（本屆）：補組別、partyShort、色票
        cands = []
        for c in info["candidates"]:
            party = c["party"] or "無黨籍"
            cands.append({
                "number": c["number"],
                "name": c["name"],
                "party": party,
                "group": CM.party_group(party),
            })

        # ---- 占位票數
        persons = parse_2022_persons(county)
        support = supports.get(county, {})
        pred = preds.get(county) if use_pred else None
        shares = placeholder_shares(cands, persons, support, pred)

        # ---- 有效票（2026 選舉人數 × 2022 投票率 → 2022 無效票比率）
        electorate = info["electorate"]
        el_from = "wiki"
        if electorate is None:                    # 花蓮縣的 wiki 表沒有「選舉人數」列
            electorate = stats["electorate"]
            el_from = "2022"
        el_note = ("選舉人數取自 wiki.txt" if el_from == "wiki" else
                   "wiki.txt 該縣市沒有「選舉人數」列，沿用 2022 的 %s 人"
                   % format(electorate, ","))
        turnout = stats["turnout"]
        cast = int(round(electorate * turnout / 100.0))
        invalid = int(round(cast * (stats["invalid"] / float(stats["cast"]))))
        valid = cast - invalid

        votes = votes_from_shares(shares, valid)
        pcts = [round(votes[i] / valid * 100.0, 2) if valid else 0.0
                for i in range(len(cands))]
        data_note = ("占位：票數依 2022 得票推估（本人續用＋政黨票池＋背書移轉），"
                     "投票率與無效票比率沿用 2022；%s" % el_note)

    cands_out = []
    for i, c in enumerate(cands):
        party = c["party"]
        cand = {
            "key": "c%d" % (i + 1),
            "name": CM.NAME_WRAP.get(c["name"], c["name"]),
            "nameEn": "",
            "party": party,
            "partyShort": CM.party_short(party),
            "partyEn": CM.party_en(party),
            "number": c["number"],
            "votes": votes[i],
            "pct": pcts[i],
            # 真實結果：得票最高者蓋當選印記（引擎讀 elected）。
            "elected": (i == elected_idx),
        }
        color_hex = CM.party_color(party)
        if color_hex:
            cand["color"] = color_hex
        cands_out.append(cand)

    # ---- 頁眉：現任首長（色卡 ＋ 去背照片）
    #   照片來源：dist/assets/photo_cut/incumbent/<姓名>.png（prepare_candidate_photos.py --kind incumbent）
    #   複製到 dist/assets/incumbent/<county>.png 並以 photoSrc 給引擎
    #   （layers.js 的 HeaderLayer 會把這張圖 cover 進色卡、圓角裁切）。
    inc_name, inc_party = CM.INCUMBENTS[county]
    header = {
        "role": CM.INCUMBENT_ROLE.get(county, "現任縣市長"),
        "name": inc_name,
        "party": inc_party,
        "partyShort": CM.party_short(inc_party),
        # ★ 四行數據自己給（引擎的預設字串是簡體的「无效票／选举人数」）。
        #   這裡寫繁體標籤，格式與引擎的 Utils.voteWan 一致。
        "stats": [
            {"label": "投票率", "value": "%.2f%%" % turnout},
            {"label": "有效票", "value": vote_wan(valid) + " 票"},
            {"label": "無效票", "value": vote_wan(invalid) + " 票"},
            {"label": "選舉人數", "value": vote_wan(electorate) + " 人"},
        ],
    }
    inc_cut = os.path.join(BOARD, "dist", "assets", "photo_cut", "incumbent",
                           inc_name + ".png")
    if os.path.isfile(inc_cut):
        inc_rel_dir = os.path.join(BOARD, "dist", "assets", "incumbent")
        os.makedirs(inc_rel_dir, exist_ok=True)
        shutil.copyfile(inc_cut, os.path.join(inc_rel_dir, county + ".png"))
        header["photoSrc"] = "assets/incumbent/%s.png" % county
        inc_file_key = county + ".png"
    else:
        inc_file_key = None

    # ---- 版面
    n_cand = len(cands)
    map_box, map2_box = plan_maps(county, max(0, n_cand - 2))
    legend_layout = None
    if not nomap:
        # 每個縣市都要有一個小圖例（4 黨色階），固定在頁眉右上角
        # （＝全國看板那一格）。兩張圖並存的場次，輔圖靠 meta.layout.map2
        # .allowWithLegend = true 放行（圖例在頁眉、與輔圖欄不重疊）。
        legend_layout, map_box = plan_legend(county, map_box, n_cand)
    # 輔助圖的「白虛線外框」（引擎 opt-in 欄位，見 Layout.map2.dash）
    # ★ 只有連江縣要：兩張圖都是散在畫布上的島群，光看圖分不出哪張是村裡版，
    #   給第二張圖圍一圈白虛線，一眼就能分辨。
    if nomap:
        # 空白版：兩張圖都不畫（引擎的 opt-in 開關，見 Layout.map.enabled）
        layout = {"legend": {"disabled": True},
                  "map": {"enabled": False},
                  "map2": {"enabled": False}}
    elif map2_box is None:
        # 只放一張主圖、不放輔圖；圖例逐場擺位。
        layout = {"legend": (legend_layout or {"disabled": True}),
                  "map": map_box,
                  "map2": {"enabled": False}}
    else:
        # 兩張圖並存：主圖（村里級）＋ 輔圖（鄉鎮級）。圖例固定在頁眉右上角，
        # 與輔圖欄不重疊 → 用 allowWithLegend 放行輔圖（見 layers.js Map2Layer）。
        map2_extra = {"enabled": True}
        if legend_layout:
            map2_extra["allowWithLegend"] = True
        dash = MAP2_DASH_BY_COUNTY.get(county)
        if dash:
            map2_extra["dash"] = dash
        layout = {"legend": (legend_layout or {"disabled": True}),
                  "map": map_box,
                  "map2": dict(map2_box, **map2_extra)}

    slug = CM.COUNTY_SLUG[county]
    bid = "2026-%s%s" % (slug, "-nomap" if nomap else "")
    date = CM.COUNTY_DATE.get(county, (CM.VOTE_DATE, CM.VOTE_DATE_EN))

    meta = {
        "id": bid,
        "meta": {
            "election": CM.ELECTION,
            "electionEn": CM.ELECTION_EN,
            "year": CM.YEAR,
            "date": date[0], "dateEn": date[1],
            "country": CM.COUNTRY,
            "countryEn": CM.COUNTRY_EN,
            "office": "%s長" % county[:-1],
            "officeEn": "County Magistrate / Mayor of %s" % county,
            "county": county, "countyShort": CM.COUNTY_SHORT[county],
            "electorate": electorate,
            "turnout": turnout,
            "validVotes": valid,
            "invalidVotes": invalid,
            "castVotes": cast,
            # 資料來源說明（引擎不讀，寫給人看 / 之後比對用）
            "dataNote": data_note,
            "header": header,
        },
        "candidates": cands_out,
        "districts": [],
        "layout": layout,
    }

    board = {
        "meta": dict(meta["meta"], id=bid, layout=layout),
        "candidates": cands_out,
        "districts": [],
        "geojson": {"type": "FeatureCollection", "features": []},
    }

    src_dir = os.path.join(SRC_BOARDS, bid)
    out_dir = os.path.join(DIST_BOARDS, bid)
    os.makedirs(src_dir, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)

    with open(os.path.join(src_dir, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    with open(os.path.join(out_dir, "board.js"), "w", encoding="utf-8") as f:
        f.write("/* 自動產生，請勿手改。\n"
                "   來源：中選會開票結果（Get_data/2026九合一_县市得票/*.xlsx，\n"
                "         fetch_cec_2026.py 產出）＋ 2026NineInOne/map 的\n"
                "         village（村里級主圖）與 town（鄉鎮級輔圖）\n"
                "   建置：board/src/tools/_gen_boards.py（2026 九合一縣市長）\n"
                "*/\n")
        f.write("window.BOARD = " + json.dumps(board, ensure_ascii=False) + ";\n")

    # board.files.js：邏輯素材名 → 實際路徑（相對 dist/boards/<id>/）
    files = {
        "emblem.png": "../../assets/share/emblem.png",
        "roc_flag.png": "../../assets/share/roc_flag.png",
        "street_bg.png": "../../assets/bg/%s.png" % CM.bg_key(county),
        "mark_elected.png": "../../assets/share/mark_elected.png",
        "city_seal.png": "../../assets/share/%s.png" % county,
        "map.png": "../../assets/map/%s/map.png" % county,
        # 輔圖（鄉鎮級右欄圖）。SHOW_AUX_MAP=False 時引擎讀不到檔會自動跳過。
        "map2.png": "../../assets/map/%s/map2.png" % county,
        "low_pct.png": "../../assets/share/low_pct.png",
        "legend_v.png": "../../assets/share/legend_v.png",
        "legend_h.png": "../../assets/share/legend_h.png",
        # 頁眉右上角的圖例：直接沿用全國看板那一張（同色階、含 % 刻度）
        "legend_nat.png": "../../assets/national/legend.png",
    }
    if inc_file_key:
        # ★ 鍵名必須與 photoSrc 經 resolveAsset 換算後一致（去掉 assets/ 前綴）：
        #   photoSrc "assets/incumbent/<county>.png" → 查 "incumbent/<county>.png"
        files["incumbent/%s.png" % county] = "../../assets/incumbent/%s" % inc_file_key
    for s in sorted({c["partyShort"] for c in cands_out}):
        key = s.lower()
        p = os.path.join(BOARD, "dist", "assets", "party", "party_%s.png" % key)
        if os.path.isfile(p):
            files["party_%s.png" % key] = "../../assets/party/party_%s.png" % key

    with open(os.path.join(out_dir, "board.files.js"), "w", encoding="utf-8") as f:
        f.write("/* 自動產生，請勿手改。邏輯素材名 -> 實際檔案。\n"
                "   建置：board/src/tools/_gen_boards.py\n*/\n")
        f.write("window.BOARD_FILES = " +
                json.dumps({"files": files}, ensure_ascii=False, indent=2) + ";\n")

    shutil.copyfile(ENGINE_INDEX, os.path.join(out_dir, "index.html"))

    if nomap:
        # .skip：render_boards.mjs --all 會跳過這一場（避免空白版覆蓋正常 PNG）。
        # ★ 標記要放在 **src/boards/<id>/** —— 渲染器列場次掃的是 src/boards，
        #   放到 dist/boards 是不會被讀到的（第一次就踩了這個坑）。
        with open(os.path.join(src_dir, ".skip"), "w", encoding="utf-8") as f:
            f.write("空白版（不放地圖）：請用\n"
                    "  node src/tools/render_boards.mjs --boards %s "
                    "--out dist/dist_png_nomap --layout-root dist/boards_nomap\n"
                    "單獨渲染。\n" % bid)

    # ---- 建置 log
    top = max(cands_out, key=lambda c: c["votes"])
    print("  ✓ %s  (%s)  候選 %d 人  選舉人數 %s（%s）  投票率 %.2f%%  有效票 %s"
          % (bid, county, len(cands_out), format(electorate, ","), el_from,
             turnout, format(valid, ",")))
    for c in sorted(cands_out, key=lambda x: x["number"]):
        lead = "★" if c["key"] == top["key"] else " "
        cw = max(1, 8 - len(c["name"]) * 2)
        print("    %s %d. %s%s %-9s %10s  %5.2f%%"
              % (lead, c["number"], c["name"], " " * cw,
                 c["party"][:12], format(c["votes"], ","), c["pct"]))


def main():
    args = sys.argv[1:]
    use_pred = "--prediction" in args
    nomap = "--nomap" in args
    counties = [a for a in args if not a.startswith("-") and a in CM.COUNTIES] \
        or (NOMAP_COUNTIES if nomap else CM.COUNTY_ORDER)

    wiki = parse_wiki_2026()
    supports = parse_wiki_support()
    stats2022 = parse_2022_stats()
    preds = parse_prediction() if use_pred else {}
    if use_pred and not preds:
        print("[警告] 找不到 2026 預測表，退回上一屆占位：%s" % CM.PREDICTION_MD)

    results = parse_results_2026()
    missing = [c for c in counties if c not in results]
    if missing:
        print("[警告] 缺開票結果，這些縣市退回占位：%s" % "、".join(missing))

    print("[口徑] 中選會 2026 開票結果（%d 縣市）；%s"
          % (len(results), "缺資料者退回 2022 占位"))
    for c in counties:
        print(c)
        build(c, wiki, stats2022, supports, preds, bool(preds),
              nomap=nomap, real=results.get(c))
    print("\n完成 %d 場。" % len(counties))


if __name__ == "__main__":
    main()
