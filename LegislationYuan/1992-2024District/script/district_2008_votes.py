#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2008 區域立委「鄉鎮市區級」得票率修正資料源。

問題背景
--------
data/2008立法委員_政黨鄉鎮得票.xlsx 的「無黨籍及未經政黨推薦」欄，
是舊抓取器留下的單一候選人票數（同一鄉鎮有多位無黨籍時只留下其中一位），
且得票率分母也偏低。繪圖腳本直接拿這個值與其他政黨比較，等於「沒有把
得票第 1 的無黨籍候選人拿出來跟政黨候選人比」。

修正方式
--------
直接讀 2008 原始 xls（候選人層級投開票所一覽表）重算各鄉鎮市區得票率：

  * 非無黨籍：同黨候選人票數合計（一個鄉鎮可能跨多個選區，故需相加）；
  * 無黨籍：只取該鄉鎮「得票最高的那一位」候選人，不合計、不取最後一位；
    欄名仍沿用「無黨籍及未經政黨推薦」，以維持圖例／色階相容；
  * 得票率分母＝該鄉鎮全部區域候選人有效票合計（與原始 xls 一致）。

對外介面
--------
  parse_raw(old_county_map, variant_char_map, variant_word_map,
            town_merge, special_town) -> (data, labels, indep_top, multi_count)
      找不到原始資料時回傳 None。
  winner_name(rec, labels) -> 得票率最高的欄名
"""
import os
import re
from collections import OrderedDict, defaultdict

_LEGISLATION_YUAN_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DIR_2008 = os.path.join(_LEGISLATION_YUAN_DIR, "2008Legislator-at-Large", "Data", "区域")
INDEP_LABEL = "無黨籍及未經政黨推薦"


def _blank(v):
    return v is None or (isinstance(v, str) and v.strip() == "")


def _to_int(v):
    if v in ("", None):
        return 0
    try:
        return int(round(float(str(v).strip().replace(",", ""))))
    except (TypeError, ValueError):
        return 0


def _norm_core(name, variant_char_map, variant_word_map):
    core = re.sub(r"[鄉鎮市區]$", "", str(name).strip())
    core = core.translate(variant_char_map)
    return variant_word_map.get(core, core)


def parse_raw(old_county_map, variant_char_map, variant_word_map,
              town_merge, special_town, data_dir=DIR_2008):
    """由 2008 原始 xls 重算鄉鎮級得票率（無黨籍取區內最高票者）。

    回傳 (data, labels, indep_top, multi_count)：
      data      : {(目標縣市, 鄉鎮核心名): {欄名: 得票率(%)}}
      labels    : 欄名清單（與 xlsx 的政黨欄位同名同序）
      indep_top : {(目標縣市, 鄉鎮核心名): (姓名, 票數, 得票率(%))}
      multi_count: 有兩位以上無黨籍候選人的鄉鎮數
    """
    if not os.path.isdir(data_dir):
        return None
    try:
        import xlrd
    except ImportError:
        return None

    # key -> {(候選人姓名, 政黨): 票數}
    raw = defaultdict(lambda: defaultdict(int))
    labels = OrderedDict()

    for fn in sorted(os.listdir(data_dir)):
        if not fn.lower().endswith(".xls"):
            continue
        wb = xlrd.open_workbook(os.path.join(data_dir, fn))
        for sh in wb.sheets():
            title = str(sh.cell_value(0, 0))
            src_county = next((c for c in old_county_map if c in title), None)
            if src_county is None:
                continue

            # 行 3 候選人、行 4 政黨，欄位自第 3 欄起
            n_cand = 0
            while (3 + n_cand) < sh.ncols and not _blank(sh.cell_value(3, 3 + n_cand)):
                n_cand += 1
            cands = [str(sh.cell_value(3, 3 + j)).strip() for j in range(n_cand)]
            parties = [str(sh.cell_value(4, 3 + j)).strip() for j in range(n_cand)]
            for p in parties:
                if p:
                    labels.setdefault(p, None)

            # 總計列之後為鄉鎮市區彙總列（col0 有值、col1 空白）
            total_row = None
            for r in range(sh.nrows):
                v = sh.cell_value(r, 0)
                if not _blank(v) and "總" in str(v):
                    total_row = r
                    break
            if total_row is None:
                continue

            target = old_county_map.get(src_county)
            if target is None:
                continue
            target = target.translate(variant_char_map)

            for r in range(total_row + 1, sh.nrows):
                c0 = "" if _blank(sh.cell_value(r, 0)) else str(sh.cell_value(r, 0)).strip()
                c1 = "" if _blank(sh.cell_value(r, 1)) else str(sh.cell_value(r, 1)).strip()
                if not c0 or c1 or "計" in c0:
                    continue
                core = _norm_core(c0, variant_char_map, variant_word_map)
                merge = town_merge.get((src_county, core))
                if merge:
                    core = merge
                core = special_town.get((src_county, core), core)
                key = (target, core)
                for j, (cand, party) in enumerate(zip(cands, parties)):
                    if not cand:
                        continue
                    votes = _to_int(sh.cell_value(r, 3 + j))
                    if votes:
                        raw[key][(cand, party)] += votes

    data = {}
    indep_top = {}
    multi_count = 0
    for key, rec in raw.items():
        total = sum(rec.values())
        if not total:
            continue
        party_votes = defaultdict(int)
        independents = []
        for (cand, party), votes in rec.items():
            if party.startswith("無黨籍"):
                independents.append((cand, votes))
            else:
                party_votes[party] += votes

        rates = {p: v / total * 100.0 for p, v in party_votes.items()}
        if independents:
            if len(independents) > 1:
                multi_count += 1
            cand, votes = max(independents, key=lambda x: x[1])
            rates[INDEP_LABEL] = votes / total * 100.0
            indep_top[key] = (cand, votes, votes / total * 100.0)
        data[key] = rates

    return data, list(labels), indep_top, multi_count


def winner_name(rec, labels):
    """回傳 rec 中得票率最高的欄名；全為無效值時回傳 None。"""
    best, best_v = None, -1.0
    for name in labels:
        try:
            v = float(rec.get(name, float("nan")))
        except (TypeError, ValueError):
            continue
        if v != v or v < 0:          # NaN / 無資料
            continue
        if v > best_v:
            best_v, best = v, name
    return best
