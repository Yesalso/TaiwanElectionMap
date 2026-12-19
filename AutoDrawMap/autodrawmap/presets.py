# -*- coding: utf-8 -*-
"""底图版本与年代（选举届次）预设。

底图权威来源（2026-12 起）：
  - 106/108/111/115 年村里界 → SHP&JSON/coast115_osm/out/（官方字段
    VILLCODE/COUNTYNAME/TOWNNAME/VILLNAME，UTF-8，EPSG:4326）；
  - 2008/2012 年代 → Base_JSON/有效/twvillage2012.json（修復後 2012 村里界，
    8,050 筆；字段 county/town/village，EPSG:4326）。该路径含中文，
    GDAL/pyogrio 读取失败时引擎会自动回退 Python json + shapely 解析。

年代预设来自两套历史工程的实际配置：
  - 2008：LegislationYuan/2008Legislator-at-Large（中选会原始投开票所表，
    25 个 2008 旧县市名：臺北縣/臺中縣/臺南縣/高雄縣 与臺北市等并存，
    引擎按 county_key 自动归并到现行直辖市）；
  - 2012：LegislationYuan/2012Legislator-at-Large（标准得票率表，22 县市）；
  - 2016/2020/2024：LegislationYuan/2012-2024（逐年官方村里界 SHP +
    中选会原始表）。
"""
from __future__ import annotations

import os

REPO = r"D:\Windows\TaiwanElection"

# ---------------- 底图版本 ----------------
BASEMAP_VERSIONS = {
    "115": {
        "label": "115 年版（2026 现行）",
        "path": os.path.join(
            REPO, "SHP&JSON", "coast115_osm", "out", "115",
            "VILLAGE_NLSC_1150817_coastOSM_wgs84.shp"),
        "encoding": "UTF-8",
        "cols": ("COUNTYNAME", "TOWNNAME", "VILLNAME"),
    },
    "111": {
        "label": "111 年版（2024）",
        "path": os.path.join(
            REPO, "SHP&JSON", "coast115_osm", "out", "111",
            "VILLAGE_MOI_111_coastOSM_wgs84.shp"),
        "encoding": "UTF-8",
        "cols": ("COUNTYNAME", "TOWNNAME", "VILLNAME"),
    },
    "108": {
        "label": "108 年版（2020）",
        "path": os.path.join(
            REPO, "SHP&JSON", "coast115_osm", "out", "108",
            "VILLAGE_MOI_108_coastOSM_wgs84.shp"),
        "encoding": "UTF-8",
        "cols": ("COUNTYNAME", "TOWNNAME", "VILLNAME"),
    },
    "106": {
        "label": "106 年版（2016）",
        "path": os.path.join(
            REPO, "SHP&JSON", "coast115_osm", "out", "106",
            "VILLAGE_MOI_106_coastOSM_wgs84.shp"),
        "encoding": "UTF-8",
        "cols": ("COUNTYNAME", "TOWNNAME", "VILLNAME"),
    },
    "2012json": {
        "label": "2012 村里界 JSON（2008/2012 年代）",
        "path": os.path.join(REPO, "Base_JSON", "有效", "twvillage2012.json"),
        "encoding": "UTF-8",
        "cols": ("county", "town", "village"),
        # 2012 JSON 底图的历史规则：台中港海域视同梧棲區草湳里
        "village_alias": {
            "臺中市|梧棲區(海)|台中港": ["梧棲區", "草湳里"],
        },
    },
}

# 常规年份（不含 2008 旧县市名）的 22 县市清单
COUNTIES_MODERN = [
    "臺北市", "新北市", "桃園市", "臺中市", "臺南市", "高雄市",
    "基隆市", "新竹市", "嘉義市", "新竹縣", "苗栗縣", "彰化縣",
    "南投縣", "雲林縣", "嘉義縣", "屏東縣", "宜蘭縣", "花蓮縣",
    "臺東縣", "澎湖縣", "金門縣", "連江縣",
]

# 2008 年代的 25 个旧县市名（选票侧名称；底图按 county_key 归并到现行县市）
COUNTIES_2008 = [
    "臺北市", "基隆市", "新竹市", "臺中市", "嘉義市", "臺南市", "高雄市",
    "臺北縣", "桃園縣", "新竹縣", "苗栗縣", "臺中縣", "彰化縣", "南投縣",
    "雲林縣", "嘉義縣", "臺南縣", "高雄縣", "屏東縣", "宜蘭縣", "花蓮縣",
    "臺東縣", "澎湖縣", "金門縣", "連江縣",
]

# ---------------- 年代预设 ----------------
ERA_PRESETS = {
    "2008": {
        "label": "2008（第七屆立委）",
        "basemap_version": "2012json",
        "data_globs": [
            os.path.join(REPO, "LegislationYuan", "2008Legislator-at-Large",
                         "Data", "2008不分区", "2008不分区", "*.xls"),
        ],
        "counties": COUNTIES_2008,
        "note": "中选会原始投开票所表（无标准彙總工作表时引擎自动按原始表解析）；"
                "县市为 2008 旧名（臺北縣/臺中縣/臺南縣/高雄縣 独立于直辖市），"
                "底图 twvillage2012.json 按 county_key 自动归并。",
    },
    "2012": {
        "label": "2012（第八屆立委）",
        "basemap_version": "2012json",
        "data_globs": [
            os.path.join(REPO, "LegislationYuan", "2012Legislator-at-Large",
                         "Data", "2012*_得票率.xlsx"),
        ],
        "counties": COUNTIES_MODERN,
        "note": "2012 已是五都合并后的 22 县市，底图同 2012 村里界 JSON。",
    },
    "2016": {
        "label": "2016（第九屆立委）",
        "basemap_version": "106",
        "data_globs": [
            os.path.join(REPO, "LegislationYuan", "2012-2024",
                         "data", "不分区2016", "*.xls"),
        ],
        "counties": COUNTIES_MODERN,
        "note": "底图为 106 年村里界（1070205，套 2026 海岸线）。",
    },
    "2020": {
        "label": "2020（第十屆立委）",
        "basemap_version": "108",
        "data_globs": [
            os.path.join(REPO, "LegislationYuan", "2012-2024",
                         "data", "不分区2020", "*.xls"),
        ],
        "counties": COUNTIES_MODERN,
        "note": "底图为 108 年村里界（1081121，套 2026 海岸线）。",
    },
    "2024": {
        "label": "2024（第十一屆立委）",
        "basemap_version": "111",
        "data_globs": [
            os.path.join(REPO, "LegislationYuan", "2012-2024",
                         "data", "不分区24", "**", "*.xlsx"),
        ],
        "counties": COUNTIES_MODERN,
        "note": "底图为 111 年村里界（1111118，套 2026 海岸线）；"
                "2024 原始表档名为乱码，引擎从工作表名解析县市。",
    },
}


def get_basemap(version: str) -> dict:
    if version not in BASEMAP_VERSIONS:
        raise KeyError(f"未知底图版本：{version}")
    return BASEMAP_VERSIONS[version]


def get_era(era: str) -> dict:
    if era not in ERA_PRESETS:
        raise KeyError(f"未知年代预设：{era}")
    return ERA_PRESETS[era]
