# -*- coding: utf-8 -*-
"""验证 coast115_osm / twvillage2012.json 底图、town_filter、village_alias、2008 数据。"""
import io
import json
import os
import sys
import contextlib
import time

sys.path.insert(0, r"D:\Windows\TaiwanElection\AutoDrawMap")
os.environ["PYTHONIOENCODING"] = "utf-8"

from autodrawmap.presets import BASEMAP_VERSIONS, ERA_PRESETS
from autodrawmap.spec import spec_from_dict, BaseMapSpec
from autodrawmap.basemap import read_basemap_file
from autodrawmap.pipeline import draw_map

OUT = r"D:\Windows\TaiwanElection\AutoDrawMap\output"


def check(name, cfg, base_dir=None):
    print(f"\n=== {name} ===")
    t0 = time.time()
    buf = io.StringIO()
    spec = spec_from_dict(cfg, base_dir=base_dir or OUT)
    with contextlib.redirect_stdout(buf):
        result = draw_map(spec)
    print(f"耗时 {time.time()-t0:.1f}s  尺寸 {result.width}x{result.height}")
    print("stats:", json.dumps(result.stats, ensure_ascii=False, default=str)[:300])
    print("checks:", json.dumps(result.checks, ensure_ascii=False, default=str)[:300])
    return result


# ① 2012 JSON 底图 + 嘉義市空白图（GeoJSON 中文路径回退读取）
cfg1 = {
    "name": "test_2012json_嘉義市空白",
    "data": {"paths": [], "level": "village"},
    "basemap": {
        "shp_path": BASEMAP_VERSIONS["2012json"]["path"],
        "encoding": "UTF-8",
        "col_county": "county", "col_town": "town", "col_village": "village",
        "county": "嘉義市",
    },
    "render": {"output_path": os.path.join(OUT, "test_2012json_嘉義市空白.png"),
               "meters_per_pixel": 10, "max_pixels": 4000},
}
check("① 2012JSON 嘉義市空白", cfg1)

# ② coast115_osm 111 SHP + 新北市 town_filter（板橋區+新莊區）空白图
cfg2 = {
    "name": "test_townfilter_板橋新莊",
    "data": {"paths": [], "level": "village"},
    "basemap": {
        "shp_path": BASEMAP_VERSIONS["111"]["path"],
        "encoding": "UTF-8",
        "county": "新北市",
        "town_filter": ["新北市|板橋區", "新北市|新莊區"],
    },
    "render": {"output_path": os.path.join(OUT, "test_townfilter_板橋新莊.png"),
               "meters_per_pixel": 5, "max_pixels": 4000},
}
check("② town_filter 板橋+新莊", cfg2)

# ③ 2008 年代：2012 JSON 底图 + 2008 原始表数据（嘉義市）+ village_alias（台中港→草湳里 全台不跑，仅确认 alias 生效）
cfg3 = {
    "name": "test_2008_嘉義市",
    "data": {
        "paths": ERA_PRESETS["2008"]["data_globs"],
        "level": "village",
        "county_filter": "嘉義市",
        "palette_file": r"D:\Windows\TaiwanElection\LegislationYuan\color.txt",
    },
    "basemap": {
        "shp_path": BASEMAP_VERSIONS["2012json"]["path"],
        "encoding": "UTF-8",
        "col_county": "county", "col_town": "town", "col_village": "village",
        "county": "嘉義市",
        "village_alias": BASEMAP_VERSIONS["2012json"]["village_alias"],
    },
    "render": {"output_path": os.path.join(OUT, "test_2008_嘉義市.png"),
               "meters_per_pixel": 10, "max_pixels": 4000},
}
check("③ 2008 嘉義市得票图", cfg3)

# ④ village_alias 生效性：台中港图斑是否被改挂为 梧棲區|草湳里（只读底图，不出图）
print("\n=== ④ village_alias 生效性 ===")
b = BaseMapSpec(
    shp_path=BASEMAP_VERSIONS["2012json"]["path"], encoding="UTF-8",
    col_county="county", col_town="town", col_village="village",
    county="臺中市",
    village_alias=dict(BASEMAP_VERSIONS["2012json"]["village_alias"]),
)
gdf = read_basemap_file(b)
m = gdf["town"].astype(str).str.contains("梧棲") | gdf["village"].astype(str).str.contains("台中港|草湳")
sub = gdf[m][["county", "town", "village"]]
print(sub.groupby(["town", "village"]).size().to_string())

# ⑤ 网页式配置：不写 col_* 字段，引擎自动识别 twvillage2012.json 的 county/town/village
cfg5 = {
    "name": "test_web_style_2008",
    "data": {"paths": ERA_PRESETS["2008"]["data_globs"],
             "level": "village", "county_filter": "嘉義市",
             "palette_file": r"D:\Windows\TaiwanElection\LegislationYuan\color.txt"},
    "basemap": {
        "shp_path": BASEMAP_VERSIONS["2012json"]["path"],
        "encoding": "UTF-8",
        "county": "嘉義市",
        "village_alias": BASEMAP_VERSIONS["2012json"]["village_alias"],
    },
    "render": {"output_path": os.path.join(OUT, "test_web_style_2008.png"),
               "meters_per_pixel": 15, "max_pixels": 4000},
}
check("⑤ 网页式配置（无 col_*）", cfg5)

print("\n全部完成")
