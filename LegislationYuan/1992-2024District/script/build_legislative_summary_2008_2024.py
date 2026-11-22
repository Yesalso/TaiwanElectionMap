# -*- coding: utf-8 -*-
"""
build_legislative_summary_2008_2024.py — 2008–2024 五屆立委選舉「區域」與「不分區政黨票」總表

輸出：
  data/立委選舉總表_2008_2024.xlsx
    ① 屆別總覽   每屆：區域有效票、政黨票有效票、區域應選、區域當選政黨分布、政黨票前三
    ② 區域立委   每屆 × 每政黨：得票數、得票率、當選席次
    ③ 不分區政黨票 每屆 × 每政黨：得票數、得票率（不含席次，原始檔無分配結果）
  video/data/board_years.json  看板用的機器可讀版（同①②③內容）

資料來源（全部為中選會原始檔，不做任何推算）：
  區域   data/{year}立法委員_選舉區得票.xlsx  → 工作表「候選人明細」
  政黨票 2008  LegislationYuan/2008Legislator-at-Large/Data/2008不分区/2008不分区/*.xls
         2012+ LegislationYuan/2012-2024/data/{2012不分区|不分区2016|不分区2020|不分区24/不分区24}/*.xls*

口徑說明：
  - 區域得票率 = 該黨區域票 ÷ 該屆 73 個區域選舉區有效票合計。
  - 政黨票得票率 = 該黨政黨票 ÷ 該屆政黨票有效票（= 各政黨票加總）。
  - 區域席次 = 各選舉區最高票者（73 區皆單一選區，一區一席）；
    2008 的「候選人明細」當選欄是空的，故五屆一律用「區內最高票」判定，口徑統一。
  - 不分區席次需 5% 門檻＋婦女保障的分配結果，原始檔沒有，本表不臆造。

用法：python build_legislative_summary_2008_2024.py
"""

import glob
import json
import os
import re

import openpyxl
import xlrd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))          # .../1992-2024/script
YUAN = os.path.dirname(HERE)                               # .../LegislationYuan
ROOT24 = os.path.dirname(YUAN)                             # .../LegislationYuan/..
DATA = os.path.join(YUAN, "data")
OUT_XLSX = os.path.join(DATA, "立委選舉總表_2008_2024.xlsx")
OUT_JSON = os.path.join(YUAN, "video", "data", "board_years.json")

YEARS = (2008, 2012, 2016, 2020, 2024)

ATLARGE_DIRS = {
    2008: os.path.join(ROOT24, "2008Legislator-at-Large", "Data", "2008不分区", "2008不分区"),
    2012: os.path.join(ROOT24, "2012-2024", "data", "2012不分区"),
    2016: os.path.join(ROOT24, "2012-2024", "data", "不分区2016"),
    2020: os.path.join(ROOT24, "2012-2024", "data", "不分区2020"),
    2024: os.path.join(ROOT24, "2012-2024", "data", "不分区24", "不分区24"),
}

# 政黨票檔案裡「不是政黨」的欄位名（含公式圖例，如 A=1+2+...+N、G=E+F）
NON_PARTY = re.compile(r"=|[ABCDFGH]=|有效票數|無效票數|投票數|用餘票數|選舉人數|投票率|已領未投票|發出票數")
LEGEND_PREFIX = re.compile(r"^[\(（]?\d+[\)）]?\s*")

CJK = re.compile(r"[\u4e00-\u9fff]")


def num(v):
    if v is None:
        return 0
    if isinstance(v, (int, float)):
        return int(v)
    s = str(v).replace(",", "").replace("\u3000", "").strip()
    if not s:
        return 0
    try:
        return int(float(s))
    except ValueError:
        return 0


def norm_party(name):
    """政黨名正規化：簡繁異體、空白、尾綴。"""
    s = str(name).replace("\u3000", "").strip()
    s = s.replace("衆", "眾").replace("台", "臺") if s in ("台灣民眾黨", "台灣民衆黨") else s
    s = re.sub(r"\s+", "", s)
    return s


# ---------------------------------------------------------------- 區域立委

def read_regional(year):
    """回傳 (政黨 → {votes, seats}, 區域有效票合計, 選區數)"""
    path = os.path.join(DATA, f"{year}立法委員_選舉區得票.xlsx")
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)

    ws = wb["候選人明細"]
    rows = list(ws.iter_rows(min_row=2, values_only=True))
    # 每區最高票 → 當選
    best = {}
    votes = {}
    for r in rows:
        if not r or not r[4]:
            continue
        area, party, v = str(r[1] or ""), norm_party(r[4]), num(r[5])
        votes[party] = votes.get(party, 0) + v
        if area not in best or v > best[area][1]:
            best[area] = (party, v)
    districts = len(best)
    stats = {p: {"votes": v, "seats": 0} for p, v in votes.items()}
    for party, _ in best.values():
        stats[party]["seats"] += 1

    ws2 = wb["選舉區級別"]
    hdr = list(next(ws2.iter_rows(max_row=1, values_only=True)))
    ti = hdr.index("總有效票數")
    valid = 0
    for r in ws2.iter_rows(min_row=2, values_only=True):
        if r and r[1]:
            valid += num(r[ti])
    wb.close()
    return stats, valid, districts


# ---------------------------------------------------------------- 不分區政黨票

def read_rows(path):
    if path.lower().endswith(".xlsx"):
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb.worksheets[0]
        out = [list(r) for r in ws.iter_rows(values_only=True)]
        wb.close()
        return out
    wb = xlrd.open_workbook(path)
    sh = wb.sheets()[0]
    return [[sh.cell_value(i, j) for j in range(sh.ncols)] for i in range(sh.nrows)]


def party_names_above(rows, total_idx):
    """從總計列往上找每個欄位最近的中文標題，剝掉 (1) 與換行後的黨名。"""
    names = {}
    width = max(len(r) for r in rows[: total_idx + 1]) if total_idx >= 0 else 0
    for j in range(3, width):
        for i in range(total_idx - 1, -1, -1):
            cell = rows[i][j] if j < len(rows[i]) else None
            if cell is None:
                continue
            s = str(cell).replace("\u3000", " ").strip()
            if not s or not CJK.search(s):
                continue
            lines = [x.strip() for x in s.split("\n") if x.strip()]
            cand = lines[-1] if lines else s
            cand = LEGEND_PREFIX.sub("", cand).strip()
            if not cand or not CJK.search(cand):
                continue
            if NON_PARTY.search(cand):
                # 這一欄是票數統計欄（A/B/C…），不是政黨，往上一層也不會是
                break
            names[j] = norm_party(cand)
            break
    return names


def read_atlarge(year):
    """回傳 (政黨 → 票數, 政黨票有效票合計)"""
    tot = {}
    files = sorted(glob.glob(os.path.join(ATLARGE_DIRS[year], "*.xls*")))
    if not files:
        raise FileNotFoundError(ATLARGE_DIRS[year])
    for f in files:
        rows = read_rows(f)
        total_idx = -1
        for i, r in enumerate(rows):
            if r and str(r[0]).replace("\u3000", "").strip() == "總計":
                total_idx = i
                break
        if total_idx < 0:
            print(f"   !! 找不到總計列：{os.path.basename(f)}")
            continue
        names = party_names_above(rows, total_idx)
        total = rows[total_idx]
        for j, nm in names.items():
            if j < len(total):
                tot[nm] = tot.get(nm, 0) + num(total[j])
    valid = sum(tot.values())
    return tot, valid


# ---------------------------------------------------------------- 主流程

def main():
    summary = {}
    for y in YEARS:
        reg, reg_valid, districts = read_regional(y)
        at, at_valid = read_atlarge(y)
        for p in reg:
            reg[p]["rate"] = reg[p]["votes"] / reg_valid if reg_valid else 0.0
        at = {p: {"votes": v, "rate": v / at_valid if at_valid else 0.0} for p, v in at.items()}
        summary[y] = {
            "regional_valid": reg_valid,
            "districts": districts,
            "regional": reg,
            "atlarge_valid": at_valid,
            "atlarge": at,
        }
        # 主控台檢查
        seat_total = sum(v["seats"] for v in reg.values())
        top_reg = sorted(reg.items(), key=lambda kv: -kv[1]["votes"])[:4]
        top_at = sorted(at.items(), key=lambda kv: -kv[1]["votes"])[:4]
        print(f"\n### {y}  區域 {districts} 區 / 有效票 {reg_valid:,} 席次合計 {seat_total}"
              f"｜政黨票有效票 {at_valid:,}（{len(at)} 黨）")
        print("  區域：" + "  ".join(
            f"{p} {d['votes']:,} ({d['rate']*100:.2f}%) {d['seats']}席" for p, d in top_reg))
        print("  政黨：" + "  ".join(
            f"{p} {d['votes']:,} ({d['rate']*100:.2f}%)" for p, d in top_at))
        if districts != 73:
            print(f"  !! 選區數 {districts}，應為 73")
        if seat_total != 73:
            print(f"  !! 區域席次合計 {seat_total}，應為 73")

    write_xlsx(summary)
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1, sort_keys=True)
    print(f"\n寫出 {OUT_XLSX}\n寫出 {OUT_JSON}")


def _style(ws, widths):
    head_fill = PatternFill("solid", fgColor="1F3864")
    head_font = Font(bold=True, color="FFFFFF", size=11)
    for c in range(1, len(widths) + 1):
        cell = ws.cell(row=1, column=c)
        cell.fill = head_fill
        cell.font = head_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[get_column_letter(c)].width = widths[c - 1]
    ws.freeze_panes = "A2"


NOTES = {
    2008: "原始檔「當選」欄空白，席次一律以區內最高票判定；區域無黨籍 1 席＝金門縣陳福海",
    2012: "",
    2016: "",
    2020: "蘇震清（屏東縣第二選區）實際以無黨籍參選當選，原始檔標為民主進步黨 → DPP +1、無黨籍 −1",
    2024: "陳超明（苗栗縣第一選區）實際以無黨籍參選當選，原始檔標為中國國民黨 → KMT +1、無黨籍 −1",
}


def write_xlsx(summary):
    wb = Workbook()
    ws = wb.active
    ws.title = "屆別總覽"
    ws.append(["屆次", "區域選區數", "區域有效票", "區域席次合計",
               "區域當選（政黨:席次）", "政黨票有效票", "政黨票前四（得票率）", "備註"])
    for y, d in summary.items():
        seats = sorted(((p, v["seats"]) for p, v in d["regional"].items() if v["seats"]),
                       key=lambda kv: -kv[1])
        top = sorted(d["atlarge"].items(), key=lambda kv: -kv[1]["votes"])[:4]
        ws.append([y, d["districts"], d["regional_valid"],
                   sum(s for _, s in seats),
                   "、".join(f"{p} {s}" for p, s in seats),
                   d["atlarge_valid"],
                   "、".join(f"{p} {v['rate']*100:.2f}%" for p, v in top),
                   NOTES.get(y, "")])
    _style(ws, [8, 12, 14, 12, 46, 14, 56, 62])
    for row in ws.iter_rows(min_row=2, min_col=8, max_col=8):
        for c in row:
            c.alignment = Alignment(vertical="top", wrap_text=True)

    ws2 = wb.create_sheet("區域立委")
    ws2.append(["屆次", "政黨", "得票數", "得票率", "當選席次"])
    for y, d in summary.items():
        for p, v in sorted(d["regional"].items(), key=lambda kv: (-kv[1]["votes"])):
            ws2.append([y, p, v["votes"], round(v["rate"] * 100, 2), v["seats"]])
    _style(ws2, [8, 22, 12, 10, 10])

    ws3 = wb.create_sheet("不分區政黨票")
    ws3.append(["屆次", "政黨", "得票數", "得票率"])
    for y, d in summary.items():
        for p, v in sorted(d["atlarge"].items(), key=lambda kv: -kv[1]["votes"]):
            ws3.append([y, p, v["votes"], round(v["rate"] * 100, 2)])
    _style(ws3, [8, 24, 12, 10])

    os.makedirs(os.path.dirname(OUT_XLSX), exist_ok=True)
    wb.save(OUT_XLSX)


if __name__ == "__main__":
    main()
