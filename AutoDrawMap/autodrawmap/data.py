# -*- coding: utf-8 -*-
"""从 Excel 读取得票率表，输出统一的「匹配键 → 各候选人得票率(%)」字典。"""
from __future__ import annotations

import glob
import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

from .names import (county_key, norm_text, strip_town_suffix,
                    strip_village_suffix, strip_vote_village)
from .raw import parse_raw_excel
from .spec import CandidateSpec, DataSpec


@dataclass
class LoadedVotes:
    candidates: List[str]
    rate_columns: List[str]
    candidate_specs: List[CandidateSpec] = field(default_factory=list)
    values: Dict[Tuple, Tuple[float, ...]] = field(default_factory=dict)
    by_parent: Dict[Tuple, List[Tuple[str, Tuple[float, ...]]]] = field(default_factory=dict)
    partitions: Dict[Tuple, str] = field(default_factory=dict)
    n_rows: int = 0
    n_files: int = 0
    source_files: List[str] = field(default_factory=list)
    level: str = "village"


# 常见政党/候选人 → LegislationYuan/color.txt 色阶组
# 0 灰(其他/无党籍) 1 国民党蓝 2 民进党绿 3 新党黄 4 橘 5 民众党青绿
AUTO_GROUP_KEYWORDS = [
    ("中國國民黨", 1), ("中國国民党", 1), ("國民黨", 1),
    ("民主進步黨", 2), ("民主进步党", 2), ("民進黨", 2),
    ("台灣民眾黨", 5), ("臺灣民眾黨", 5), ("民眾黨", 5),
    ("無黨團結聯盟", 6), ("时代力量", 7), ("時代力量", 7),
    ("新黨", 3),
    ("侯友宜", 1), ("韓國瑜", 1), ("朱立倫", 1), ("馬英九", 1), ("連戰", 1),
    ("吳敦義", 1), ("張善政", 1), ("王如玄", 1), ("蕭萬長", 1), ("吳伯雄", 1),
    ("賴清德", 2), ("蔡英文", 2), ("謝長廷", 2), ("陳水扁", 2), ("呂秀蓮", 2),
    ("蘇貞昌", 2), ("陳建仁", 2), ("蕭美琴", 2),
    ("柯文哲", 5), ("吳欣盈", 5),
    ("宋楚瑜", 4), ("張昭雄", 4),
    ("王建煊", 3),
]


def auto_group_for_name(name: str) -> int:
    """按政党/候选人名称匹配默认色阶组；匹配不到归入第 0 组灰阶。"""
    s = norm_text(name)
    for kw, grp in sorted(AUTO_GROUP_KEYWORDS, key=lambda x: -len(x[0])):
        if norm_text(kw) in s:
            return grp
    return 0


def _infer_candidates(df: pd.DataFrame, spec: DataSpec) -> List[CandidateSpec]:
    """数据未显式给 candidates 时，从表头自动识别得票率/得票数列。"""
    pct_cols = [str(c) for c in df.columns
                if norm_text(str(c)).endswith("得票率")]
    vote_cols = [str(c) for c in df.columns
                 if norm_text(str(c)).endswith("得票數")]
    if pct_cols:
        cols, suffix = pct_cols, "得票率"
    elif vote_cols:
        cols, suffix = vote_cols, "得票數"
    else:
        raise ValueError(
            "未配置 candidates，且数据表中找不到「*得票率」或「*得票數」列，"
            "请在 data.candidates 中显式指定"
        )
    out: List[CandidateSpec] = []
    for c in cols:
        raw = str(c).strip()
        base = raw[:-len(suffix)] if raw.endswith(suffix) else raw
        base = base.strip()
        out.append(CandidateSpec(
            name=base,
            column=raw,
            group=auto_group_for_name(base),
        ))
    return out


def _expand_paths(patterns: Sequence[str]) -> List[str]:
    out: List[str] = []
    for pat in patterns:
        # 归一化路径：混合/重复斜杠（如 D://x//y 或 web 提交的路径）会让 pandas
        # 把 "://" 误判为 fsspec URL；normpath 不影响 *?[ 通配符。
        pat = os.path.normpath(str(pat).strip().strip('"'))
        if os.path.isdir(pat):
            # 目录模式：优先取该目录下顶层 .xlsx 标准表，否则顶层 .xls；
            # 都没有才递归（避免把同目录/子目录原始表与已转换表混读重复）。
            top = [os.path.join(pat, f) for f in sorted(os.listdir(pat))
                   if f.lower().endswith((".xlsx", ".xls"))
                   and os.path.isfile(os.path.join(pat, f))]
            xlsx = [f for f in top if f.lower().endswith(".xlsx")]
            xls = [f for f in top if f.lower().endswith(".xls")]
            if xlsx:
                found = xlsx
            elif xls:
                found = xls
            else:
                found = sorted(glob.glob(os.path.join(pat, "**", "*.xls*"), recursive=True))
        elif any(ch in pat for ch in "*?["):
            found = glob.glob(pat, recursive=True)
        else:
            found = [pat] if os.path.exists(pat) else []
        if not found:
            raise FileNotFoundError(f"找不到得票资料：{pat}")
        out.extend(sorted(found))
    # 去重保序
    seen = set()
    uniq = []
    for p in out:
        ap = os.path.abspath(p)
        if ap not in seen:
            seen.add(ap)
            uniq.append(p)
    return uniq


def _to_num(series: pd.Series) -> pd.Series:
    s = series.astype(str).str.replace(",", "", regex=False)
    s = s.str.replace("%", "", regex=False).str.replace("\u00a0", "", regex=False).str.strip()
    return pd.to_numeric(s, errors="coerce")


def _col_lookup(columns: Sequence[str]) -> Dict[str, str]:
    """标准化列名 → 原列名。"""
    mapped: Dict[str, str] = {}
    for c in columns:
        mapped.setdefault(norm_text(c), c)
    return mapped


def load_votes(spec: DataSpec, partition_column: Optional[str] = None) -> LoadedVotes:
    """读取并合并所有数据文件，按 spec.level 生成匹配键。

    - 标准表：缺工作表时自动尝试按中选会原始投开票所表解析（2008/2012 等）。
    - 同村里多列（多投开票所）先累加票数/有效票，再算得票率；
      若只有得票率列则按有效票数加权。
    - 一行跨多里（「甲里、乙里」）平均分摊票数与有效票。
    """
    paths = _expand_paths(spec.paths)
    frames: List[pd.DataFrame] = []
    for p in paths:
        xl = pd.ExcelFile(p)
        sheet = spec.sheet
        if sheet in xl.sheet_names:
            df = pd.read_excel(p, sheet_name=sheet)
        else:
            raw_df = parse_raw_excel(p, xl, spec.level)
            if raw_df is None:
                raise ValueError(
                    f"{os.path.basename(p)} 缺少工作表「{sheet}」，"
                    f"也无法识别为中选会原始投开票所表；现有：{xl.sheet_names}")
            df = raw_df
        df.columns = [str(c) for c in df.columns]
        df["__source_file"] = os.path.basename(p)
        frames.append(df)
    df = pd.concat(frames, ignore_index=True, sort=False)

    candidate_specs = list(spec.candidates)
    if not candidate_specs:
        candidate_specs = _infer_candidates(df, spec)

    # 有效票列（用于得票数列换算 / 得票率列加权）
    valid_col = None
    for c in spec.valid_votes_cols:
        if c in df.columns:
            valid_col = c
            break
    valid_series = _to_num(df[valid_col]) if valid_col else pd.Series(
        np.nan, index=df.index, dtype=float)

    rate_cols: List[str] = []
    cand_modes: List[str] = []   # "count" 或 "rate"
    cand_values: List[pd.Series] = []
    lookup = _col_lookup(df.columns)
    for idx, cand in enumerate(candidate_specs):
        col = None
        if cand.column:
            raw = str(cand.column)
            col = raw if raw in df.columns else lookup.get(norm_text(raw))
            if not col:
                raise ValueError(f"找不到候选人 {cand.name} 指定的列：{raw}")
        else:
            for want in (f"{cand.name}得票率", f"{cand.name}得票數", cand.name):
                col = lookup.get(norm_text(want))
                if col:
                    break
            if not col:
                for c in df.columns:
                    base = norm_text(str(c))
                    if base.endswith("得票率"):
                        base = base[:-3]
                    if base == norm_text(cand.name):
                        col = c
                        break
        if not col:
            raise ValueError(
                f"找不到候选人 {cand.name} 的得票列（已尝试 <name>得票率/<name>得票數/<name>）"
            )
        cn = norm_text(str(col))
        if cn.endswith("得票數"):
            if valid_col is None:
                raise ValueError(
                    f"列 {col} 是得票数，但找不到有效票数栏：{spec.valid_votes_cols}")
            cand_modes.append("count")
            cand_values.append(_to_num(df[col]))
        else:
            cand_modes.append("rate")
            cand_values.append(_to_num(df[col]))
        rate_cols.append(f"__rate_{idx}")

    # 县市过滤
    filter_set = None
    if spec.county_filter:
        raw_f = spec.county_filter if isinstance(spec.county_filter, (list, tuple)) else [spec.county_filter]
        filter_set = {county_key(x) for x in raw_f}

    # 列名定位（county 层级不需要乡镇/村里列；township 层级不需要村里列）
    required = []
    if spec.level in ("village", "township"):
        required.append(("col_town", spec.col_town))
    if spec.level == "village":
        required.append(("col_village", spec.col_village))
    for need, col in required:
        if col not in df.columns:
            raise ValueError(f"数据缺少列「{col}」（{need}）")

    loaded = LoadedVotes(
        candidates=[c.name for c in candidate_specs],
        rate_columns=rate_cols,
        candidate_specs=candidate_specs,
        n_rows=0,
        n_files=len(paths),
        source_files=[os.path.basename(p) for p in paths],
        level=spec.level,
    )
    part_col = None
    if partition_column and partition_column in df.columns:
        part_col = partition_column

    n = len(candidate_specs)
    acc = {}
    order: List[Tuple] = []
    part_map: Dict[Tuple, str] = {}

    for ridx, row in df.iterrows():
        county = county_key(row[spec.col_city]) if spec.col_city in df.columns else ""
        if not county and filter_set and len(filter_set) == 1:
            county = next(iter(filter_set))
        if filter_set and county not in filter_set:
            continue
        town = strip_town_suffix(row[spec.col_town]) if spec.col_town in df.columns else ""
        raw_vill = row[spec.col_village] if spec.col_village in df.columns else ""
        if spec.level == "village":
            # 一行跨多里：平均分摊票数/有效票（保持总量不变）
            raw_s = "" if pd.isna(raw_vill) else str(raw_vill)
            parts = [p.strip() for p in re.split(r"[、,，]", raw_s) if p.strip()]
            if not parts:
                continue
            vill_parts = [strip_vote_village(p) for p in parts]
            vill_parts = [v for v in vill_parts if v]
            if not vill_parts or not county or not town:
                continue
        else:
            vill_parts = [""]
            if spec.level == "township":
                if not county or not town:
                    continue
            elif not county:
                continue

        v_num = valid_series.iloc[ridx]
        try:
            valid_row = float(v_num)
        except (TypeError, ValueError):
            valid_row = float("nan")
        if not np.isfinite(valid_row):
            valid_row = float("nan")
        share = len(vill_parts)
        row_vals = []
        for j in range(n):
            try:
                fv = float(cand_values[j].iloc[ridx])
            except (TypeError, ValueError):
                fv = float("nan")
            row_vals.append(fv)
        if not any(np.isfinite(v) for v in row_vals):
            continue
        loaded.n_rows += 1

        for vp in vill_parts:
            if spec.level == "village":
                key: Tuple = (county, town, vp)
            elif spec.level == "township":
                key = (county, town)
            else:
                key = (county,)
            if key not in acc:
                acc[key] = {
                    "votes": np.zeros(n, dtype=float),
                    "valid_count": 0.0,
                    "rate_w": np.zeros(n, dtype=float),
                    "valid_rate": np.zeros(n, dtype=float),
                    "rate_plain": np.zeros(n, dtype=float),
                    "rate_plain_n": np.zeros(n, dtype=float),
                }
                order.append(key)
            a = acc[key]
            if np.isfinite(valid_row):
                a["valid_count"] += valid_row / share
            for j in range(n):
                fv = row_vals[j]
                if cand_modes[j] == "count":
                    if np.isfinite(fv):
                        a["votes"][j] += fv / share
                else:
                    if not np.isfinite(fv):
                        continue
                    if np.isfinite(valid_row) and valid_row > 0:
                        w = valid_row / share
                        a["rate_w"][j] += fv * w
                        a["valid_rate"][j] += w
                    else:
                        a["rate_plain"][j] += fv
                        a["rate_plain_n"][j] += 1.0
            if part_col and not pd.isna(row[part_col]) and key not in part_map:
                part_map[key] = norm_text(row[part_col])

    for key in order:
        a = acc[key]
        vals = []
        for j in range(n):
            if cand_modes[j] == "count":
                vals.append(a["votes"][j] / a["valid_count"] * 100.0
                            if a["valid_count"] > 0 else float("nan"))
            else:
                if a["valid_rate"][j] > 0:
                    vals.append(a["rate_w"][j] / a["valid_rate"][j])
                elif a["rate_plain_n"][j] > 0:
                    vals.append(a["rate_plain"][j] / a["rate_plain_n"][j])
                else:
                    vals.append(float("nan"))
        if not any(np.isfinite(v) for v in vals):
            continue
        tval = tuple(vals)
        loaded.values[key] = tval
        loaded.by_parent.setdefault(key[:-1], []).append((str(key[-1]), tval))
    loaded.partitions = part_map
    return loaded
