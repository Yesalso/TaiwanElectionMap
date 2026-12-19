# -*- coding: utf-8 -*-
"""地名正規化与匹配。

移植自 LegislationYuan 各绘图脚本的公共规则：
  NFKC → 去除组合字符/变体选择符/零宽字符/方括号 → 异体字映射
  → 去「鄉鎮市區」「村里」后缀 → 先精确、后同乡镇异体字模糊匹配。
"""
from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher
from typing import Dict, Iterable, List, Optional, Tuple

import numpy as np
import pandas as pd

VARIANT_CHAR_MAP = str.maketrans({
    "台": "臺", "濓": "濂", "曹": "槽", "嗂": "窯", "塩": "鹽",
    "槺": "糠", "菓": "果", "双": "雙", "坂": "板", "厦": "廈",
    "壳": "殼", "哢": "弄", "壠": "壟", "蜣": "羌", "褔": "福",
    "穀": "谷", "榖": "谷",
    "\U00025562": "槽",   # 坪林區石𕢥里 / 石槽
    "\ue006": "塭",       # 臺南安南區公塭里（中選會私用區字形）
    "\U00026c21": "那",   # 臺南新化區那拔里
    "磘": "窯",
    "獇": "羌",
    "舘": "館",
    "廍": "部",
    "峯": "峰",
    "脚": "腳",
    "売": "殼",
    "欍": "春",
    "衆": "眾",
})

# 萬用字元：中選會 xls 的 U+FFFD(�)、底圖「■」與私用區 PUA
WILDCARD_CHARS = {"\ufffd", "■"} | {chr(c) for c in range(0xE000, 0xF900)}


def is_wild(ch: str) -> bool:
    return ch in WILDCARD_CHARS


def wildcard_equal(a: str, b: str, allow_no_solid: bool = False) -> bool:
    """同長度、非萬用字元位置全等即視為同一名稱（沿用 2008 atlarge）。"""
    if len(a) != len(b):
        return False
    solid = 0
    for ca, cb in zip(a, b):
        if ca == cb:
            if not is_wild(ca):
                solid += 1
            continue
        if is_wild(ca) or is_wild(cb):
            continue
        return False
    return True if allow_no_solid else solid > 0

VARIANT_FUZZY_GROUPS = [
    {"峯", "峰"},
    {"舘", "館"},
    {"磘", "窯"},
    {"獇", "羌"},
    {"曹", "槽"},
    {"脚", "腳"},
]


def norm_text(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and np.isnan(v):
        return ""
    if pd.isna(v):
        return ""
    s = str(v).strip()
    if s.lower() == "nan":
        return ""
    s = unicodedata.normalize("NFKC", s)
    s = "".join(c for c in s if unicodedata.category(c)[0] != "M")
    s = re.sub(r"[\uFE00-\uFE0F\U000E0100-\U000E01EF]", "", s)
    s = re.sub(r"[\u200B-\u200F\u202A-\u202E\u2060-\u206F\uFEFF]", "", s)
    s = s.replace("[", "").replace("]", "")
    s = s.translate(VARIANT_CHAR_MAP)
    return s


def strip_town_suffix(s) -> str:
    if pd.isna(s):
        return ""
    return re.sub(r"[鄉鎮市區]$", "", norm_text(s))


def strip_village_suffix(s) -> str:
    if pd.isna(s):
        return ""
    return re.sub(r"[村里]$", "", norm_text(s))


def strip_vote_village(s) -> str:
    """选票数据侧村里名称修复：去前导误植编号（如「2龍德里」）与村/里后缀。"""
    if pd.isna(s):
        return ""
    t = norm_text(s)
    t = re.sub(r"^[0-9０-９]+", "", t).strip()
    return re.sub(r"[村里]$", "", t)


COUNTY_ALIAS = {
    "臺北縣": "新北市",
    "桃園縣": "桃園市",
    "臺中縣": "臺中市",
    "臺南縣": "臺南市",
    "高雄縣": "高雄市",
}


def county_key(s) -> str:
    """县市键：统一点台/臺，并把旧县市名并入现行直辖市名（避免 2012 资料对不上 111 SHP）。"""
    k = norm_text(s)
    return COUNTY_ALIAS.get(k, k)


def _char_pairs_diff_one(a: str, b: str) -> Optional[Tuple[str, str]]:
    if len(a) != len(b):
        return None
    diffs = [(x, y) for x, y in zip(a, b) if x != y]
    return diffs[0] if len(diffs) == 1 else None


def is_variant_fuzzy(a: str, b: str, min_similarity: float = 0.5) -> bool:
    if SequenceMatcher(None, a, b).ratio() < min_similarity:
        return False
    diff = _char_pairs_diff_one(a, b)
    if diff is None:
        return False
    ca, cb = diff
    return any(ca in g and cb in g for g in VARIANT_FUZZY_GROUPS)


def fuzzy_lookup(
    key: Tuple,
    by_key: Dict[Tuple, Tuple[float, ...]],
    by_parent: Dict[Tuple, List[Tuple[str, Tuple[float, ...]]]],
    min_similarity: float = 0.5,
    allow_fuzzy: bool = True,
) -> Tuple[Optional[str], Optional[Tuple[float, ...]], str]:
    """返回 `(matched_name, values, match_type)`。

    key 最后一项是村/里核心名；by_parent 以「去掉最后一项的 key」分组。
    """
    if key in by_key:
        return str(key[-1]), by_key[key], "exact"
    if not key or not key[-1]:
        return None, None, "none"
    name = str(key[-1])
    parent = key[:-1]
    pool = by_parent.get(parent, [])
    # ③ 萬用字元（資料側 U+FFFD / 底圖 ■ / PUA），只在同縣市同鄉鎮內找
    wild_hits = [(cn, val) for cn, val in pool
                 if cn != name and wildcard_equal(name, cn)]
    if len(wild_hits) == 1:
        cn, val = wild_hits[0]
        return cn, val, f"wildcard:{cn}"
    # ③b 消去法：整串都是萬用字元時，同鄉鎮同長度唯一候選才採用
    loose = [(cn, val) for cn, val in pool
             if cn != name and wildcard_equal(name, cn, allow_no_solid=True)]
    if len(loose) == 1:
        cn, val = loose[0]
        return cn, val, f"elimination:{cn}"
    if not allow_fuzzy:
        return None, None, "none"
    best_name, best_val, best_ratio = None, None, -1.0
    for cand_name, val in pool:
        ratio = SequenceMatcher(None, name, cand_name).ratio()
        if ratio > best_ratio:
            best_ratio, best_name, best_val = ratio, cand_name, val
    if best_val is None or best_ratio < min_similarity:
        return None, None, "none"
    if not is_variant_fuzzy(name, best_name, min_similarity):
        return None, None, "none"
    return best_name, best_val, f"fuzzy:{best_name}({best_ratio:.2f})"
