# -*- coding: utf-8 -*-
"""色票读取与得票率查色。

色票文件沿用各子项目惯例（如 LegislationYuan/color.txt）：
文件中存在 `RATE_COLOR_STOPS = [ [ (35, "#..."), ... ], ... ]` 的 Python 列表字面。
"""
from __future__ import annotations

import ast
import re
from typing import Dict, List, Optional, Sequence, Tuple

Stops = List[Tuple[float, str]]

_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")


def normalize_hex(hx: str) -> str:
    m = _HEX_RE.match(str(hx).strip())
    if not m:
        raise ValueError(f"无效颜色：{hx!r}")
    return "#" + m.group(1).upper()


def hex_to_rgb(hx: str) -> Tuple[float, float, float]:
    h = normalize_hex(hx)[1:]
    return (
        int(h[0:2], 16) / 255.0,
        int(h[2:4], 16) / 255.0,
        int(h[4:6], 16) / 255.0,
    )


def hex_to_rgb255(hx: str) -> Tuple[int, int, int]:
    r, g, b = hex_to_rgb(hx)
    return int(round(r * 255)), int(round(g * 255)), int(round(b * 255))


def _extract_list_literal(text: str, var_name: str = "RATE_COLOR_STOPS") -> list:
    """从可能含注释/其他语法的文本中截取指定变量的完整列表字面。"""
    m = re.search(rf"\b{re.escape(var_name)}\s*=\s*\[", text)
    if not m:
        raise ValueError(f"色票文件中找不到 {var_name} = [...]")
    start = text.index("[", m.start())
    depth = 0
    in_str = None
    escape = False
    for i in range(start, len(text)):
        ch = text[i]
        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == in_str:
                in_str = None
            continue
        if ch in ("'", '"'):
            in_str = ch
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                return ast.literal_eval(text[start:i + 1])
    raise ValueError(f"{var_name} 列表括号未闭合")


def load_color_stops(path: str) -> List[Stops]:
    """读取色票文件，返回 `[stops_group, ...]`。每组内部按上限升序。"""
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    raw = _extract_list_literal(text)
    groups: List[Stops] = []
    for idx, group in enumerate(raw):
        if not isinstance(group, (list, tuple)):
            raise ValueError(f"色票第 {idx} 组不是列表")
        stops: Stops = []
        for item in group:
            upper, hx = item[0], item[1]
            stops.append((float(upper), normalize_hex(hx)))
        stops.sort(key=lambda x: x[0])
        groups.append(stops)
    return groups


def parse_stops(obj: Sequence[Sequence]) -> Stops:
    """把 JSON 里的 [[35, "#..."], ...] 转为规范的 stops 并校验。"""
    stops = [(float(u), normalize_hex(c)) for u, c in obj]
    stops.sort(key=lambda x: x[0])
    if not stops:
        raise ValueError("stops 不能为空")
    return stops


def color_for_rate(rate: Optional[float], stops: Stops) -> Optional[str]:
    """按「上限色阶」查色：val <= upper 取该档颜色，超过最高档取最高档。"""
    if rate is None:
        return None
    try:
        val = float(rate)
    except (TypeError, ValueError):
        return None
    if val != val or val < 0:      # NaN or negative
        return None
    for upper, hx in stops:
        if val <= upper:
            return hx
    return stops[-1][1]
