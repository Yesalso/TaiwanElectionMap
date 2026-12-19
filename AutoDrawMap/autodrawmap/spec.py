# -*- coding: utf-8 -*-
"""地图规格（spec）定义：一张地图需要哪些参数，全部在这里显式描述。

设计原则：
  1. 配置与绘图逻辑分离：换年份、换区域、换配色只改 spec，不改引擎代码。
  2. JSON 可序列化：CLI 直接读 JSON；Python 端也可以用 dataclass 构造。
  3. 路径相对化：JSON 中的相对路径相对于 JSON 文件所在目录解析。
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, List, Optional, Sequence, Tuple, Union

@dataclass
class CandidateSpec:
    """一个候选人/政党。

    name    : 图例显示名称
    column  : 得票数据列名（可省略，按 name 自动匹配 ``<name>得票率`` 等）
    stops   : 显式色阶 ``[(upper_percent, "#RRGGBB"), ...]``
    group   : 从 palette_file 读取的第几组色阶（0 起）
    """
    name: str
    column: Optional[str] = None
    stops: Optional[List[Tuple[float, str]]] = None
    group: Optional[int] = None
    # group 为空且未提供 stops 时，由引擎按名称自动匹配色票组


@dataclass
class DataSpec:
    """选举得票数据来源。paths 为空表示不加载数据，只画空白底图。

    paths      : Excel 路径，可以是单个路径、路径列表或 glob；
                 相对路径相对于 spec 文件目录。
    sheet      : 工作表名；默认「各里彙總」。
    level      : village / township / county，决定按哪一级行政单元填色。
    county_filter : 只保留「選舉區別」等于该县市（或列表）的资料；
                    用于一个工作表混有多县市的情况。
    palette_file : 色票文件（如 LegislationYuan/color.txt）。
    candidates : 候选人/政党列表；为空时自动从数据表头识别。
    """
    paths: List[str] = field(default_factory=list)
    candidates: List[CandidateSpec] = field(default_factory=list)
    sheet: str = "各里彙總"
    level: str = "village"          # village | township | county
    county_filter: Optional[Union[str, List[str]]] = None
    col_city: str = "選舉區別"
    col_town: str = "鄉(鎮、市、區)別"
    col_village: str = "村里別"
    valid_votes_cols: List[str] = field(default_factory=lambda: ["有效票數A", "有效票數"])
    palette_file: Optional[str] = None
    min_similarity: float = 0.5
    fuzzy_match: bool = True


@dataclass
class BaseMapSpec:
    """底图（SHP）与行政层级字段。"""
    shp_path: str
    encoding: str = "UTF-8"
    source_crs: str = "EPSG:4326"
    target_crs: str = "EPSG:3826"
    county: Optional[Union[str, List[str]]] = None
    col_county: str = "COUNTYNAME"
    col_town: str = "TOWNNAME"
    col_village: str = "VILLNAME"
    drop_hole_area_m2: float = 10000.0   # dissolve 后剔除小于此面积的微孔（1 公顷）
    make_valid: bool = True
    # 2026NineInOne 规则：这些县市的无村里名图斑（港区水域/机场/军港/海埔地）
    # 整笔不画，让空白与画布留白连成一片；其他县市的无名图斑按白区留白。
    drop_nameless_counties: List[str] = field(
        default_factory=lambda: ["基隆市", "臺中市", "雲林縣", "高雄市"])
    reattach_military_harbor: bool = True
    whole_taiwan_layout: bool = True     # 全台时把金门/连江抽为左上角附图 + 乌坵小框
    # 合并所选县市外轮廓：去掉所选县市彼此之间的界线，只保留合并后的外边界
    merge_counties: bool = False
    # 打印区域过滤：只画列出的乡镇（条目格式「县市|乡镇」，如「新北市|板橋區」）。
    # 空列表/None = 不限乡镇。县市名按 county_key 归一（旧名臺北縣→新北市 也可）。
    town_filter: Optional[List[str]] = None
    # 村里改名/改挂（底图侧）：键「县市|乡镇|村里」，值 [新乡镇, 新村里]。
    # 用于 2012 JSON 底图的「梧棲區(海)|台中港」→「梧棲區|草湳里」等历史规则。
    village_alias: Optional[dict] = None


@dataclass
class LineSpec:
    """线稿与填色显示参数（单位：像素，按 meters_per_pixel 换算）。

    惯例：村里界 1px、乡镇界 3px、县市外轮廓 5px（不选/缺省即用此惯例）。
    """
    village_width: int = 1
    township_width: int = 3
    outer_width: int = 5
    color: str = "#000000"
    # 空白/背景色
    background: str = "#FFFFFF"
    # 可选的分区界线（如立委选区白线），需配合 DataSpec 的 partition_column
    partition_width: int = 0
    partition_color: str = "#FFFFFF"


@dataclass
class RenderSpec:
    """画布、比例尺、输出与自检参数。

    AutoDrawMap 只输出纯地图：不画标题、不画图例；已移除 legend / debug 相关伪接口。
    """
    output_path: str
    meters_per_pixel: float = 10.0
    max_pixels: int = 12500
    padding_frac: float = 0.008          # 2026NineInOne 村里图留白比例
    no_data_color: str = "#FFFFFF"       # 有地名但无得票资料
    unnamed_color: str = "#FFFFFF"       # 未列入剔除名单的无村里名图斑按白区留白
    unknown_fill: str = "#CCCCCC"        # 候选人无法判断时的兜底色
    lines: LineSpec = field(default_factory=LineSpec)
    self_check: bool = True
    report_path: Optional[str] = None
    save_png_retries: int = 3


@dataclass
class MapSpec:
    data: DataSpec
    basemap: BaseMapSpec
    render: RenderSpec
    name: str = ""
    partition_column: Optional[str] = None   # 数据列：每行所属分区（如选区名）


# ----------------------------------------------------------------------
# JSON -> dataclass
# ----------------------------------------------------------------------
def _resolve(path: Optional[str], base_dir: str) -> Optional[str]:
    if path is None:
        return None
    path = str(path).strip().strip('"')
    if os.path.isabs(path):
        return os.path.normpath(path)
    return os.path.normpath(os.path.join(base_dir, path))


def _resolve_glob(path: str, base_dir: str) -> str:
    path = str(path).strip().strip('"')
    resolved = path if os.path.isabs(path) else os.path.join(base_dir, path)
    # normpath 收敛重复/混合斜杠（不影响 *?[ 通配符）
    return os.path.normpath(resolved)


def _town_filter_from(val: Any) -> Optional[List[str]]:
    """town_filter：接受 None / 字符串 / 字符串列表，条目格式「县市|乡镇」。"""
    if val is None:
        return None
    if isinstance(val, str):
        val = [val] if val.strip() else []
    items = [str(v).strip() for v in val if str(v).strip()]
    return items or None


def _village_alias_from(val: Any) -> Optional[dict]:
    """village_alias：键「县市|乡镇|村里」，值 [新乡镇, 新村里]（或字符串=只改村里名）。"""
    if not isinstance(val, dict):
        return None
    out = {}
    for k, v in val.items():
        if isinstance(v, str):
            v = [None, v]
        if isinstance(v, (list, tuple)) and len(v) == 2:
            out[str(k).strip()] = [v[0], v[1]]
    return out or None


def _candidate_from_obj(obj: Any) -> CandidateSpec:
    if isinstance(obj, str):
        return CandidateSpec(name=obj)
    if not isinstance(obj, dict):
        raise TypeError(f"candidate 应为字符串或对象：{obj!r}")
    stops = obj.get("stops")
    if stops is not None:
        stops = [(float(u), str(c)) for u, c in stops]
    return CandidateSpec(
        name=str(obj["name"]),
        column=obj.get("column"),
        stops=stops,
        group=obj.get("group"),
    )


def spec_from_dict(cfg: dict, base_dir: str = ".") -> MapSpec:
    """把 JSON/dict 转成强类型 MapSpec。base_dir 用于解析相对路径。"""
    d = cfg.get("data", {})
    b = cfg.get("basemap", {})
    r = cfg.get("render", {})
    lines_d = r.get("lines", {})
    # 已移除的伪接口：显式报错，避免旧配置看起来生效实际被忽略
    if "legend" in r:
        raise ValueError("render.legend 已移除：AutoDrawMap 只输出纯地图，不画图例/标题")
    if "save_debug_layers" in r:
        raise ValueError("render.save_debug_layers 已移除（不存在 fill_only 调试输出）")
    if "save_debug_layers" in lines_d:
        raise ValueError("render.lines.save_debug_layers 无效字段")

    raw_paths = d.get("paths", d.get("path")) or []
    if isinstance(raw_paths, str):
        raw_paths = [raw_paths] if raw_paths.strip() else []
    raw_paths = [p for p in raw_paths if str(p).strip()]
    paths = [_resolve_glob(p, base_dir) for p in raw_paths]

    palette_file = _resolve(d.get("palette_file"), base_dir)
    shp_path = _resolve_glob(b.get("shp_path", ""), base_dir)

    lines_spec = LineSpec(
        village_width=int(lines_d.get("village_width", 1)),
        township_width=int(lines_d.get("township_width", 3)),
        outer_width=int(lines_d.get("outer_width", 5)),
        color=str(lines_d.get("color", "#000000")),
        background=str(lines_d.get("background", "#FFFFFF")),
        partition_width=int(lines_d.get("partition_width", 0)),
        partition_color=str(lines_d.get("partition_color", "#FFFFFF")),
    )
    render_spec = RenderSpec(
        output_path=_resolve(r.get("output_path", "output/map.png"), base_dir),
        meters_per_pixel=float(r.get("meters_per_pixel", 10.0)),
        max_pixels=int(r.get("max_pixels", 12500)),
        padding_frac=float(r.get("padding_frac", 0.008)),
        no_data_color=str(r.get("no_data_color", "#FFFFFF")),
        unnamed_color=str(r.get("unnamed_color", "#FFFFFF")),
        unknown_fill=str(r.get("unknown_fill", "#CCCCCC")),
        lines=lines_spec,
        self_check=bool(r.get("self_check", True)),
        report_path=_resolve(r.get("report_path"), base_dir),
        save_png_retries=int(r.get("save_png_retries", 3)),
    )

    data_spec = DataSpec(
        paths=paths,
        candidates=[_candidate_from_obj(c) for c in d.get("candidates", [])],
        sheet=str(d.get("sheet", "各里彙總")),
        level=str(d.get("level", "village")).lower(),
        county_filter=d.get("county_filter"),
        col_city=str(d.get("col_city", "選舉區別")),
        col_town=str(d.get("col_town", "鄉(鎮、市、區)別")),
        col_village=str(d.get("col_village", "村里別")),
        valid_votes_cols=list(d.get("valid_votes_cols", ["有效票數A", "有效票數"])),
        palette_file=palette_file,
        min_similarity=float(d.get("min_similarity", 0.5)),
        fuzzy_match=bool(d.get("fuzzy_match", True)),
    )
    if data_spec.level not in ("village", "township", "county"):
        raise ValueError(f"未知 data.level：{data_spec.level}")

    base_spec = BaseMapSpec(
        shp_path=shp_path,
        encoding=str(b.get("encoding", "UTF-8")),
        source_crs=str(b.get("source_crs", "EPSG:4326")),
        target_crs=str(b.get("target_crs", "EPSG:3826")),
        county=b.get("county"),
        col_county=str(b.get("col_county", "COUNTYNAME")),
        col_town=str(b.get("col_town", "TOWNNAME")),
        col_village=str(b.get("col_village", "VILLNAME")),
        drop_hole_area_m2=float(b.get("drop_hole_area_m2", 10000.0)),
        make_valid=bool(b.get("make_valid", True)),
        drop_nameless_counties=list(b.get(
            "drop_nameless_counties", ["基隆市", "臺中市", "雲林縣", "高雄市"])),
        reattach_military_harbor=bool(b.get("reattach_military_harbor", True)),
        whole_taiwan_layout=bool(b.get("whole_taiwan_layout", True)),
        merge_counties=bool(b.get("merge_counties", False)),
        town_filter=_town_filter_from(b.get("town_filter")),
        village_alias=_village_alias_from(b.get("village_alias")),
    )

    return MapSpec(
        data=data_spec,
        basemap=base_spec,
        render=render_spec,
        name=str(cfg.get("name", "")),
        partition_column=cfg.get("partition_column") or d.get("partition_column"),
    )


def load_spec(path: str) -> MapSpec:
    """读取 JSON spec；相对路径按 JSON 所在目录解析。"""
    path = os.path.abspath(path)
    with open(path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    return spec_from_dict(cfg, base_dir=os.path.dirname(path))
