# -*- coding: utf-8 -*-
"""AutoDrawMap —— 配置驱动的台湾选举地图绘制引擎。

对外主入口::

    from autodrawmap import load_spec, draw_map

    spec = load_spec("examples/new_taipei_2024_atlarge.json")
    result = draw_map(spec)
"""
from .spec import (
    BaseMapSpec,
    CandidateSpec,
    DataSpec,
    LineSpec,
    MapSpec,
    RenderSpec,
    load_spec,
    spec_from_dict,
)
from .pipeline import MapResult, draw_map

__all__ = [
    "BaseMapSpec",
    "CandidateSpec",
    "DataSpec",
    "LineSpec",
    "MapSpec",
    "RenderSpec",
    "MapResult",
    "load_spec",
    "spec_from_dict",
    "draw_map",
]

__version__ = "0.1.0"
