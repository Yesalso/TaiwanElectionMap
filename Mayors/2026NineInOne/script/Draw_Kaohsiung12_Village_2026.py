# -*- coding: utf-8 -*-
"""
高雄市「市區 12 區」村里級放大圖 —— 資料來源＝村里彙總（2026-11-29）
================================================================
背景：Draw_CountyMayor_2026.py 的 ZOOM_REGIONS 已有高雄市市區 12 區放大圖代碼，
    但其得票資料取自 Get_data 的「鄉鎮市區級」開票結果（村里沿用所屬鄉鎮填色）。
    2026-11-29 起改用真正的村里級資料：
        data/村里彙總/2026縣市長選舉_村里得票彙總.xlsx（工作表「村里彙總」）
        由 Aggregate_2026_Village_Votes.py 自 data/計票 縣表3-1（各投開票所）彙總，
        每村（里）一列：各候選人得票數、有效票合計、領先者、領先者政黨、平票。

本腳本：完整重用 Draw_CountyMayor_2026.build_county_map 的繪圖管線
    （115 村里界 SHP／線寬 village 1px・town 4px・outer 6px／洪水填充／平票斜線紋／
      無村里名留白／軍事用地併回），只把填色資料換成村里彙總的真實村里級得票：
    勝選者＝該村（里）得票率最高候選人；色階深淺＝其得票率；
    第 1、2 名得票數完全相等 → 雙色對角斜線紋。

輸出（覆寫原放大圖）：
    Mayors/2026NineInOne/map/zoom/旧高雄市_村里級.png

執行：
    py Draw_Kaohsiung12_Village_2026.py
"""
import os
import re
import sys

import numpy as np
import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

# 重用 12 區放大圖管線（ZOOM_REGIONS / build_county_map / load_shp / 色階）
import Draw_CountyMayor_2026 as dcm

VOTE_XLSX = (r"D:\Windows\TaiwanElection\Mayors\2026NineInOne\data"
             r"\村里彙總\2026縣市長選舉_村里得票彙總.xlsx")
COUNTY = "高雄市"

# 中選會 PUA 字碼 → 正字（同 Draw_2026_Village_VoteRate_Map.py 的對齊方式）
# 注意：str.translate 的映射鍵必須是字元碼（整數），故以 str.maketrans 建立
PUA_MAP = str.maketrans({
    "\ue000": "那", "\ue001": "曹", "\ue006": "塭", "\ue007": "壳",
    "\ue008": "磘", "\ue02d": "廍", "\ue012": "檨",
})

# 候選人得票欄位：「姓名（政黨）_得票數」
CAND_COL_RE = re.compile(r"^(.+?)（(.+?)）_得票數$")


def _num(v):
    """'69,269' / 443 / nan → float（無效→0）"""
    if pd.isna(v):
        return 0.0
    s = str(v).strip().replace(",", "").replace("\u00a0", "")
    try:
        return float(s)
    except ValueError:
        return 0.0


def load_kaohsiung_village_data():
    """讀村里彙總 → (vill_rates, vill_votes, candidates)。

    vill_rates : {(縣市正規, 鄉鎮核心, 村里核心): {候選人: 得票率(%)}}（3 鍵）
    vill_votes : 同鍵結構的得票數（供平票判定：第 1、2 名得票數相等 → 斜線紋）
    candidates : 候選人名（依全市總得票數由高到低排序）
    候選人 → 色階組別：由欄位名「姓名（政黨）_得票數」內的政黨即時判定。
    """
    df = pd.read_excel(VOTE_XLSX, sheet_name="村里彙總")
    df.columns = [str(c) for c in df.columns]
    county_canon = dcm.canon_county(COUNTY)
    df = df[df["縣市"].apply(lambda s: dcm.canon_county(s) == county_canon)].copy()
    print(f"  村里彙總（{COUNTY}）：{len(df)} 村（里）")

    # ---- 候選人欄位（全 22 縣市混在一張表，只取高雄有票的候選人）----
    cand_party = {}
    for col in df.columns:
        m = CAND_COL_RE.match(col)
        if not m:
            continue
        name, party = m.group(1).strip(), m.group(2).strip()
        if _num(pd.to_numeric(df[col], errors="coerce").fillna(0).sum()) > 0:
            cand_party[name] = party
    # 候選人 → 色階組別（0 灰／1 藍／2 綠／5 青；小黨一律灰）
    for name, party in cand_party.items():
        dcm.CAND_PARTY[name] = dcm.party_to_group(party)
    print(f"  候選人 {len(cand_party)}：" +
          "、".join(f"{n}（{p}）" for n, p in cand_party.items()))

    # ---- 逐村（里）得票率／得票數 ----
    vill_rates, vill_votes = {}, {}
    totals = {n: 0.0 for n in cand_party}
    for _, r in df.iterrows():
        town = dcm.strip_town_suffix(r.get("鄉鎮市區"))
        vill_raw = "" if pd.isna(r.get("村里")) else \
            str(r.get("村里")).translate(PUA_MAP)
        if not town or not vill_raw.strip():
            continue
        votes = {n: _num(r.get(f"{n}（{p}）_得票數"))
                 for n, p in cand_party.items()}
        total = _num(r.get("有效票合計"))
        if total <= 0:
            total = sum(votes.values())
        if total <= 0:
            continue
        for n, v in votes.items():
            totals[n] += v
        rate = {n: v / total * 100.0 for n, v in votes.items()}
        # 村里儲存格可能為「A村、B村」→ 逐村拆開（票數同屬首列口徑，照搬彙總規則）
        for part in re.split(r"[、，,]", vill_raw.strip()):
            vill_core = dcm.strip_village_suffix(dcm.normalize_text(part.strip()))
            if not vill_core:
                continue
            key = (county_canon, town, vill_core)
            if key in vill_rates:
                continue
            vill_rates[key] = rate
            vill_votes[key] = votes

    candidates = sorted(cand_party, key=lambda n: -totals[n])
    return vill_rates, vill_votes, candidates


def audit_match(shp, vill_rates):
    """12 區底圖村里 vs 資料鍵 對位稽核（只列未匹配，供人工檢查）。"""
    zr = dcm.ZOOM_REGIONS[COUNTY]
    want = {dcm.strip_town_suffix(t) for t in zr["towns"]}
    g = shp[shp["county_canon"] == dcm.canon_county(COUNTY)].copy()
    g = g[g["TOWNNAME"].notna() & ~g["TOWNNAME"].isin(["", "nan", "None"])]
    tc = g["TOWNNAME"].apply(dcm.strip_town_suffix)
    g = g[tc.isin(want)]
    have = set()
    for _, r in g.iterrows():
        if pd.isna(r["VILLNAME"]) or str(r["VILLNAME"]).strip() in ("", "nan", "None"):
            continue
        vill = dcm.strip_village_suffix(
            str(r["VILLNAME"]).translate(PUA_MAP))
        if vill:
            have.add((dcm.canon_county(r["COUNTYNAME"]),
                      dcm.strip_town_suffix(r["TOWNNAME"]), vill))
    miss = sorted(have - set(vill_rates))
    print(f"  對位稽核：12 區底圖村里 {len(have)}，資料命中 {len(have) - len(miss)}，"
          f"無資料（將填淺灰 {dcm.NO_DATA_COLOR}）{len(miss)}")
    for c, t, v in miss:
        print(f"    - {t}｜{v}")


def main():
    t0 = __import__("time").time()
    print("=" * 62)
    print(f"  高雄市市區 12 區 村里級放大圖（資料＝村里彙總真實村里得票）")
    print(f"  得票資料：{VOTE_XLSX}")
    print("=" * 62)
    if not os.path.exists(VOTE_XLSX):
        raise FileNotFoundError("找不到村里彙總：" + VOTE_XLSX)
    if not os.path.exists(dcm.SHP_PATH):
        raise FileNotFoundError("找不到村里界 SHP：" + dcm.SHP_PATH)

    vill_rates, vill_votes, candidates = load_kaohsiung_village_data()
    print(f"  村里級記錄：{len(vill_rates)} 筆；"
          f"候選人（依總票數）：{'、'.join(candidates)}")

    shp = dcm.load_shp()
    audit_match(shp, vill_rates)

    zr = dcm.ZOOM_REGIONS[COUNTY]
    print(f"  局部放大：{zr['stem']} 共 {len(zr['towns'])} 區（{zr['note']}）")
    dcm.build_county_map(
        COUNTY, shp, vill_rates, vill_votes, candidates, "village",
        towns_only=zr["towns"], out_sub="zoom",
        out_stem=f"{zr['stem']}_村里級",
        line_px=zr.get("line_px"),
        meters_per_pixel=zr.get("meters_per_pixel"))
    print(f"  耗時 {__import__('time').time() - t0:.1f} 秒")
    print("==== 高雄市 12 區（村里彙總資料）完成 ====")


if __name__ == "__main__":
    main()
