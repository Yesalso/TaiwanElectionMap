# -*- coding: utf-8 -*-
"""
2026 九合一選舉 —— 縣市長選舉「各投開票所」得票數 → 村（里）級彙總表
================================================================
資料來源：Mayors/2026NineInOne/data/計票/<縣市代碼+名稱>/縣表3-1-*.xls
    （115 年縣市長選舉候選人在各投開票所得票數一覽表，22 縣市）

表結構（各縣市一致）：
    row1：欄位名（行政區別 | 村里別 | 投開票所別 | 各候選人得票情形 | A 有效票數 | B..H）
    row2：候選人「號次\\n姓名\\n政黨」（政黨「無」＝無黨籍）
    資料列：行政區別只在每區首列出現（向下沿用）；村里別可能為
        ① 單一村（里）
        ② 「馬祖村、」＋下方連續數列（同一投開票所涵蓋多村，票數只在首列）
        ③ 空白＝鄉鎮市區小計／全縣市合計列（不計入村里彙總）

彙總規則（對比／領先者判定）：
    * 各村（里）＝該村所有投開票所候選人得票數加總
    * 「無黨籍」候選人**不合併**：同一村若有多位無黨籍候選人，
      只取得票數最高的無黨籍候選人參與對比（領先者判定），
      其餘無黨籍候選人的票**不**加總到任何候選人身上
      —— 即領先者＝「單一候選人」得票數最大者（每位候選人獨立比較）
    * 得票率 ＝ 該候選人得票數 ÷ 該村全體候選人得票數合計（有效票口徑）

輸出：
    Mayors/2026NineInOne/data/村里彙總/2026縣市長選舉_村里得票彙總.xlsx
        工作表「村里彙總」：縣市 | 鄉鎮市區 | 村里 | <候選人>_得票數…
        | 有效票合計 | 領先者 | 領先者政黨 | 領先得票率(%) | 平票
        工作表「政黨統計」：各縣市各村（里）領先政黨的村里數

執行：
    py Aggregate_2026_Village_Votes.py
"""
import glob
import os
import re
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)                      # ...\2026NineInOne
JIPIAO_DIR = os.path.join(PROJECT_DIR, "data", "計票")
OUT_DIR = os.path.join(PROJECT_DIR, "data", "村里彙總")
OUT_XLSX = os.path.join(OUT_DIR, "2026縣市長選舉_村里得票彙總.xlsx")

INDEP_PARTIES = {"無": "無黨籍", "無黨籍": "無黨籍"}


# ===================== 通用工具 =====================
def to_num(v):
    """'69,269' / 443 / nan → float（無效→0）"""
    if pd.isna(v):
        return 0.0
    s = str(v).strip().replace(",", "").replace("\u00a0", "")
    try:
        return float(s)
    except ValueError:
        return 0.0


def clean_village(s):
    """村里名清理：去空白、去結尾「、」，回傳正規名（或 None）。"""
    if pd.isna(s):
        return None
    s = str(s).strip()
    s = re.sub(r"[\s\u00a0]+", "", s)
    s = s.rstrip("、，,")
    return s if s else None


def split_villages(s):
    """村里儲存格可能為「A村、B村」→ 逐村拆開。"""
    names = []
    if pd.isna(s):
        return names
    txt = str(s).strip()
    txt = txt.replace("\u00a0", "")
    for p in re.split(r"[、，,]", txt):
        p = p.strip()
        if p:
            names.append(p)
    return names


# ===================== 讀取單一縣市 =====================
def parse_county_file(path):
    """讀一個縣表3-1 xls → (county_name, cands, rows)。

    cands : [(num, name, party)]（政黨「無」→「無黨籍」）
    rows  : [(town, [village, ...], [votes])] 只含有效投開票所資料列
    """
    fname = os.path.basename(path)
    m = re.match(r"縣表3-1-(\d+)\((.+?)\)-", fname)
    county_name = m.group(2) if m else ""

    df = pd.read_excel(path, header=None, dtype=str)
    ncol = df.shape[1]

    # ---- 候選人表頭（row 2：「1\\n郭璽\\n台灣麻將最大黨」）----
    cands = []
    for j in range(3, ncol):
        cell = df.iloc[2, j] if j < ncol else None
        if pd.isna(cell):
            continue
        txt = str(cell).strip()
        if not re.match(r"^\d+\n", txt):
            continue
        parts = txt.split("\n")
        num = int(parts[0].strip())
        name = parts[1].strip() if len(parts) > 1 else f"候選人{num}"
        party = parts[2].strip() if len(parts) > 2 else "無黨籍"
        party = INDEP_PARTIES.get(party, party)
        cands.append((num, name, party))
    n_cand = len(cands)
    if n_cand == 0:
        raise ValueError(f"{fname} 未解析到候選人表頭")

    # ---- 資料列 ----
    rows = []
    cur_town = None
    i = 3
    nrow = len(df)
    while i < nrow:
        town_cell = df.iloc[i, 0]
        vill_cell = df.iloc[i, 1]
        votes = [to_num(df.iloc[i, 3 + k]) if 3 + k < ncol else 0.0
                 for k in range(n_cand)]
        has_votes = any(v != 0.0 for v in votes)

        if not pd.isna(town_cell) and str(town_cell).strip():
            cur_town = str(town_cell).strip()

        if has_votes and clean_village(vill_cell):
            # 投開票所資料列：村里 = 本列 + 下方連續的純村里名列（同一投開票所涵蓋多村）
            vills = split_villages(vill_cell)
            j = i + 1
            while j < nrow:
                t2 = df.iloc[j, 0]
                v2 = df.iloc[j, 1]
                votes2 = [to_num(df.iloc[j, 3 + k]) if 3 + k < ncol else 0.0
                          for k in range(n_cand)]
                if not pd.isna(t2) and str(t2).strip():
                    break                       # 下一鄉鎮市區開始
                if any(v != 0.0 for v in votes2):
                    break                       # 下一投開票所開始
                cont = clean_village(v2)
                if cont is None:
                    break
                vills.extend(split_villages(v2))
                j += 1
            if cur_town:
                rows.append((cur_town, vills, votes))
            i = j
            continue

        # 其他列（鄉鎮小計／全縣合計／空列）→ 跳過
        i += 1

    return county_name, cands, rows


# ===================== 主程式 =====================
def main():
    print("=" * 62)
    print("  2026 九合一（縣市長）投開票所 → 村（里）得票彙總")
    print("=" * 62)

    files = sorted(glob.glob(os.path.join(JIPIAO_DIR, "*", "縣表3-1-*.xls")))
    print(f"  找到資料檔：{len(files)} 個")
    if not files:
        raise SystemExit("找不到任何 縣表3-1 資料檔：" + JIPIAO_DIR)

    all_cand_meta = {}      # (county, num) -> (name, party)
    county_cand_order = {}  # county -> [num,...]（按號次）
    agg = {}                # (county, town, vill) -> {num: votes}
    n_places = 0

    for path in files:
        county, cands, rows = parse_county_file(path)
        county_cand_order[county] = [num for num, _, _ in cands]
        for num, name, party in cands:
            all_cand_meta[(county, num)] = (name, party)
        for town, vills, votes in rows:
            n_places += 1
            for vill in vills:
                key = (county, town, vill)
                rec = agg.setdefault(key, {})
                for k, (num, _, _) in enumerate(cands):
                    rec[num] = rec.get(num, 0.0) + votes[k]
        print(f"    {county}：投開票所 {len(rows)} 個、候選人 {len(cands)} 位")

    # ---- 組表格 ----
    # 候選人欄排序：直轄市在先（63000..）其後縣市（10002..），縣市內按號次
    def county_sort_key(c):
        m = re.match(r"(\d+)", str(c))
        return int(m.group(1)) if m else 99999

    counties = sorted(county_cand_order, key=county_sort_key)
    cand_cols = []          # [(county, num)]
    for county in counties:
        cand_cols += [(county, num) for num in county_cand_order[county]]

    col_names = {}
    for (county, num) in cand_cols:
        name, party = all_cand_meta[(county, num)]
        col_names[(county, num)] = f"{name}（{party}）"

    recs = []
    tie_list = []
    party_win_stat = {}
    for (county, town, vill), votes in agg.items():
        total = sum(votes.values())
        if total <= 0:
            continue
        local = [num for num in county_cand_order[county]]
        local.sort(key=lambda n: (-votes.get(n, 0.0), n))
        top_num, second_num = local[0], (local[1] if len(local) > 1 else None)
        tied = (second_num is not None
                and abs(votes.get(top_num, 0) - votes.get(second_num, 0)) < 1e-9)
        if tied:
            tie_list.append(f"{county}{town}{vill}")
        win_name, win_party = all_cand_meta[(county, top_num)]
        rate = votes.get(top_num, 0.0) / total * 100.0
        party_win_stat.setdefault(win_party, 0)
        party_win_stat[win_party] += 1

        row = {
            "縣市": county,
            "鄉鎮市區": town,
            "村里": vill,
        }
        for (c, num) in cand_cols:
            if c == county:
                row[f"{col_names[(c, num)]}_得票數"] = votes.get(num, 0.0)
        row["有效票合計"] = total
        row["領先者"] = win_name
        row["領先者政黨"] = win_party
        row["領先得票率(%)"] = round(rate, 4)
        row["平票"] = "是" if tied else ""
        recs.append(row)

    df_out = pd.DataFrame(recs)
    # 排序：縣市（代碼）→ 鄉鎮市區 → 村里
    df_out["_ck"] = df_out["縣市"].map(county_sort_key)
    df_out = df_out.sort_values(["_ck", "鄉鎮市區", "村里"]).drop(columns="_ck")

    print(f"\n  投開票所合計       : {n_places}")
    print(f"  村（里）彙總筆數   : {len(df_out)}")
    if tie_list:
        print(f"  ※ 得票數平票（領先者按號次優先）: {len(tie_list)} 村里 → "
              + "、".join(tie_list[:15]) + ("…" if len(tie_list) > 15 else ""))
    print("  各政黨領先村里數   :")
    for p, n in sorted(party_win_stat.items(), key=lambda kv: -kv[1]):
        print(f"      {p}: {n}")

    # ---- 輸出 Excel ----
    os.makedirs(OUT_DIR, exist_ok=True)
    df_stat = (df_out.groupby(["縣市", "領先者政黨"]).size()
               .unstack(fill_value=0).reset_index())
    with pd.ExcelWriter(OUT_XLSX, engine="openpyxl") as w:
        df_out.to_excel(w, sheet_name="村里彙總", index=False)
        df_stat.to_excel(w, sheet_name="政黨統計", index=False)
    print(f"  輸出               : {OUT_XLSX}")
    print(f"     工作表：村里彙總（{len(df_out)} 列 × {df_out.shape[1]} 欄）"
          f"、政黨統計（{len(df_stat)} 列）")
    print("=" * 62)


if __name__ == "__main__":
    main()
