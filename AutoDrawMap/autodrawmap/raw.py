# -*- coding: utf-8 -*-
"""中选会原始投开票所表（2012 A05-6 / 2008 不分区 / 2008 区域立委等）解析。

关键规则（源自 LegislationYuan 2012/2008 convert_*_to_rates.py 与 MEMORY）：
  - 同一村里有多个投开票所会占多列 → 必须先按村里「逐列累加票数」，
    再以 得票数 ÷ 有效票数 × 100 计算得票率（绝不平均百分比）。
  - 一行跨多里（村里别写成「甲里、乙里」）→ 票数与有效票平均分给各里，
    保证总票数不丢不重。
  - 支持同一工作簿多选区工作表（区域立委各选区候选不同，合并列集合）。
  - 直接输出引擎标准的「各里/各鄉鎮/縣市」DataFrame，无需先落地 xlsx。
"""
from __future__ import annotations

import os
import re
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from .names import county_key, norm_text, strip_town_suffix, strip_vote_village
from .spec import DataSpec

FILENAME_COUNTY_S2T = {
    "台北市": "臺北市", "新北市": "新北市", "桃园市": "桃園市", "台中市": "臺中市",
    "台南市": "臺南市", "高雄市": "高雄市", "基隆市": "基隆市", "新竹市": "新竹市",
    "嘉义市": "嘉義市", "新竹县": "新竹縣", "苗栗县": "苗栗縣", "彰化县": "彰化縣",
    "南投县": "南投縣", "云林县": "雲林縣", "嘉义县": "嘉義縣", "屏东县": "屏東縣",
    "宜兰县": "宜蘭縣", "花莲县": "花蓮縣", "台东县": "臺東縣", "澎湖县": "澎湖縣",
    "金门县": "金門縣", "连江县": "連江縣", "桃園縣": "桃園市", "臺北縣": "新北市",
    "台中县": "臺中縣", "台南县": "臺南縣", "高雄县": "高雄縣",
}

_MARKER_RE = re.compile(r"^[\(（]?\s*[0-9０-９]+\s*[\)）]?$")


def _is_blank(v) -> bool:
    if v is None:
        return True
    if isinstance(v, float) and np.isnan(v):
        return True
    try:
        if pd.isna(v):
            return True
    except (TypeError, ValueError):
        pass
    s = str(v).strip()
    return s == "" or s.lower() == "nan"


def _clean(v) -> str:
    if _is_blank(v):
        return ""
    s = str(v).replace("\u3000", " ").strip()
    return re.sub(r"\s+", " ", s).strip()


def _num(v) -> float:
    if _is_blank(v):
        return 0.0
    s = str(v).replace(",", "").replace("\u3000", "").strip()
    try:
        return float(s)
    except (TypeError, ValueError):
        return 0.0


def _party_from_cell(v) -> str:
    """解析政党/候选人单元格：去编号行，返回名称。"""
    if _is_blank(v):
        return ""
    s = str(v).strip()
    lines = [ln.strip() for ln in re.split(r"[\r\n]+", s) if ln.strip()]
    cleaned = []
    for ln in lines:
        if _MARKER_RE.match(ln) or ln.isdigit():
            continue
        ln = re.sub(r"^[\(（]?\s*\d+\s*[\)）]?\s*", "", ln).strip()
        if ln:
            cleaned.append(ln)
    if not cleaned:
        return ""
    # 2012 单元格为 '1\n台灣國民會議\n台灣國民會議'，同名重复取一个
    uniq = []
    for x in cleaned:
        if x not in uniq:
            uniq.append(x)
    return uniq[-1] if len(uniq) >= 1 else cleaned[-1]


def _county_from_title(path: str, title: str) -> str:
    m = re.search(r"選舉\s*([\u4e00-\u9fff]{2,3}[縣市])", title)
    if m:
        return m.group(1)
    base = os.path.splitext(os.path.basename(path))[0]
    m = re.search(r"[\(（]([^\(\)（）]+)[\)）]", base)
    if m:
        raw = m.group(1)
        if raw in FILENAME_COUNTY_S2T:
            return FILENAME_COUNTY_S2T[raw]
    for k in sorted(FILENAME_COUNTY_S2T, key=len, reverse=True):
        if k in base:
            return FILENAME_COUNTY_S2T[k]
    return base


def _parse_sheet(df: pd.DataFrame, path: str):
    """返回 (county, display_names, records)。records 每项 votes/valid/town/village。"""
    if len(df) < 6 or df.shape[1] < 5:
        return None
    # 定位表头行
    header_row = None
    for r in range(min(6, len(df))):
        row_txt = " ".join(_clean(x) for x in df.iloc[r].tolist())
        if ("鄉" in row_txt and ("村里" in row_txt or "村" in row_txt)):
            header_row = r
            break
    if header_row is None:
        return None
    # 有效票数列
    valid_col = None
    for r in range(header_row, min(header_row + 3, len(df))):
        for c in range(2, df.shape[1]):
            s = _clean(df.iloc[r, c])
            if "有效票數" in s:
                valid_col = c
                break
        if valid_col is not None:
            break
    if valid_col is None:
        for c in range(2, df.shape[1]):
            if "無效票數" in _clean(df.iloc[header_row, c]):
                valid_col = c - 1
                break
    if valid_col is None:
        valid_col = df.shape[1] - 3 if df.shape[1] >= 6 else 3
    if valid_col <= 3:
        return None
    # 总计行
    total_row = None
    for r in range(header_row, len(df)):
        c0 = _clean(df.iloc[r, 0])
        if c0 and ("總" in c0 or "总" in c0):
            total_row = r
            break
    if total_row is None:
        return None

    # 找出政党/候选人名称行（位于 header 与 total 之间；最后一个文本行为政党行）
    text_rows = []
    for r in range(header_row + 1, total_row):
        vals = []
        for c in range(3, valid_col):
            v = df.iloc[r, c]
            vals.append("" if _is_blank(v) else str(v).strip())
        # 过滤纯编号标记行（保留单元格内换行，供 2012 A05-6 提取政党名）
        meaningful = []
        for v in vals:
            s = v.strip()
            if not s:
                continue
            if _MARKER_RE.match(s) or s.isdigit():
                continue
            meaningful.append(s)
        if meaningful:
            text_rows.append((r, vals))
    if not text_rows:
        return None
    cand_vals = None
    if len(text_rows) >= 2:
        cand_vals = text_rows[-2][1]
    party_vals = text_rows[-1][1]

    party_cols: List[int] = []
    parties: List[str] = []
    cands: List[str] = []
    for k, c in enumerate(range(3, valid_col)):
        p = _party_from_cell(party_vals[k]) if k < len(party_vals) else ""
        if not p:
            continue
        cd = _party_from_cell(cand_vals[k]) if cand_vals and k < len(cand_vals) else ""
        party_cols.append(c)
        parties.append(p)
        cands.append(cd)
    if not party_cols:
        return None
    display_names: List[str] = []
    for cd, p in zip(cands, parties):
        if cd and cd != p:
            nm = f"{cd}（{p}）"
        else:
            nm = p
        if nm in display_names:
            nm = f"{nm}#{display_names.count(nm) + 1}"
        display_names.append(nm)

    title = _clean(df.iloc[0, 0]) if len(df) > 0 else ""
    county = _county_from_title(path, title)

    cur_town = None
    records = []
    for r in range(total_row + 1, len(df)):
        c0 = _clean(df.iloc[r, 0])
        c1 = _clean(df.iloc[r, 1])
        if c0 and ("總" in c0 or "总" in c0):
            continue
        if c0 and not c1:
            cur_town = strip_town_suffix(c0)
            continue
        if not c1 or not cur_town:
            continue
        raw_vill = c1
        votes = [_num(df.iloc[r, c]) for c in party_cols]
        valid = _num(df.iloc[r, valid_col])
        if valid <= 0 and sum(votes) <= 0:
            continue
        # 一行跨多里（如「樂英里、金華里」）：票数与有效票平均分配
        parts = [p.strip() for p in re.split(r"[、,，]", raw_vill) if p.strip()]
        if not parts:
            parts = [raw_vill]
        share = len(parts)
        for part in parts:
            records.append({
                "county": county,
                "town": cur_town,
                "village": strip_vote_village(part),
                "votes": [v / share for v in votes],
                "valid": valid / share,
            })
    return county, display_names, records


def parse_raw_excel(path: str, xl: pd.ExcelFile, level: str) -> Optional[pd.DataFrame]:
    """若工作簿为中选会原始投开票所表，返回标准汇总 DataFrame；否则 None。"""
    all_records = []
    names_union: List[str] = []
    counties: List[str] = []
    for sname in xl.sheet_names:
        try:
            df = pd.read_excel(xl, sheet_name=sname, header=None)
        except Exception:
            continue
        parsed = _parse_sheet(df, path)
        if parsed is None:
            continue
        county, names, records = parsed
        if county:
            counties.append(county)
        for nm in names:
            if nm not in names_union:
                names_union.append(nm)
        for rec in records:
            # 映射本表候选人到全局列序列
            idx_map = {}
            for local_i, nm in enumerate(names):
                idx_map[names_union.index(nm)] = rec["votes"][local_i]
            all_records.append({
                "county": rec["county"],
                "town": rec["town"],
                "village": rec["village"],
                "votes": idx_map,
                "valid": rec["valid"],
            })
    if not all_records or not names_union:
        return None
    county_default = counties[0] if counties else ""
    level = level.lower()

    # 按层级合并键；同键多投开票所/多选区先累加票数与有效票
    grouped: Dict[Tuple, dict] = {}
    order: List[Tuple] = []
    for rec in all_records:
        c = county_key(rec["county"] or county_default)
        t = rec["town"]
        v = rec["village"]
        if level == "village":
            key = (c, t, v)
        elif level == "township":
            key = (c, t)
        else:
            key = (c,)
        if key not in grouped:
            grouped[key] = {"county": c, "town": t, "village": v,
                            "votes": np.zeros(len(names_union), dtype=float),
                            "valid": 0.0}
            order.append(key)
        g = grouped[key]
        for idx, val in rec["votes"].items():
            g["votes"][idx] += float(val)
        g["valid"] += float(rec["valid"])

    rows = []
    for key in order:
        g = grouped[key]
        valid = g["valid"]
        row = {"選舉區別": g["county"]}
        if level in ("village", "township"):
            row["鄉(鎮、市、區)別"] = g["town"]
        if level == "village":
            row["村里別"] = g["village"]
        for i, nm in enumerate(names_union):
            row[f"{nm}得票數"] = g["votes"][i]
        for i, nm in enumerate(names_union):
            row[f"{nm}得票率"] = (g["votes"][i] / valid * 100.0) if valid > 0 else np.nan
        row["有效票數A" if level == "village" else "有效票數"] = valid
        rows.append(row)
    return pd.DataFrame(rows)
