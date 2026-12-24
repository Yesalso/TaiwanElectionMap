# -*- coding: utf-8 -*-
"""从海南岛乡镇 SHP 导出纯前端填色地图数据。

输入：D:/Windows/TaiwanElection/SHP&JSON/Hainan/out/Hainan_town_new.shp
输出：data/mapdata.js（海南岛市县/乡镇 GeoJSON + 纯像素区域索引底图）

只包含两级：市县与乡镇。
海口市拆分：SHP 中 CITY=海口市、TOWN 含「区」的图斑归海口市；
其余 CITY=海口市、TOWN 不含「区」的图斑归琼山县；其他市县按 CITY。
地名展示名全部转繁体，并按要求更名：五指山市→通什縣、儋州市→儋縣，
除海口市、三亞市外其余县级市一律改稱「縣」。
用法：
    py -3.13 export_data.py
"""
from __future__ import annotations

import base64
import glob
import io
import itertools
import json
import math
import os
import shutil
import sys
import tempfile
import warnings

warnings.filterwarnings("ignore", category=DeprecationWarning)

import cv2
import geopandas as gpd
import numpy as np
from opencc import OpenCC
from PIL import Image, ImageDraw
from affine import Affine
from rasterio.features import rasterize
from shapely.geometry import Polygon, mapping, shape
from shapely.ops import split, transform as shp_transform, unary_union
from shapely.strtree import STRtree
from shapely.validation import make_valid

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(HERE))
DEFAULT_SHP = os.path.join(PROJECT_ROOT, "SHP&JSON", "Hainan", "out", "Hainan_town_new.shp")
OUT_JS = os.path.join(HERE, "data", "mapdata.js")

SHP_PATH = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SHP

# 交互地图 GeoJSON：约 5m 保拓扑简化，兼顾海岸细节与浏览器载入速度。
SIMPLIFY_TOL_DEG = 0.00005
ROUND_ND = 6
# 县市合并后清掉小于该面积的内环（空心针孔），避免 SVG 白描边画出碎线
HOLE_MIN_AREA_M2 = 10000.0

# 海口市拆分规则：名称含「区」的单元归为海口市；其余不含「区」的单元归为琼山县
HAIKOU_CITY = "海口市"
QIONGSHAN_COUNTY = "琼山县"


def _county_unit(city, town):
    if city == HAIKOU_CITY:
        return HAIKOU_CITY if "区" in town else QIONGSHAN_COUNTY
    return city


# ---- 地名展示名：繁体（台湾正体）+ 县级市更名 ----
_CC_S2TW = OpenCC("s2tw")
# 个别地名的固定用字（OpenCC 默认会转成异体字）
_TRAD_OVERRIDE = {
    "萬衝": "萬沖",   # 乐东 万冲乡
    "馬嫋": "馬裊",   # 澄迈 马袅乡
}
_KEEP_CITY = ("海口市", "三亞市")


def _to_trad(name: str) -> str:
    s = _CC_S2TW.convert(name)
    for a, b in _TRAD_OVERRIDE.items():
        s = s.replace(a, b)
    return s


def _county_display_name(unit_simplified: str) -> str:
    """县市级单元展示名：转繁体；五指山市→通什縣、儋州市→儋縣；
    除海口市、三亞市外，其余县级市一律改稱「縣」；
    自治縣去掉中间的民族名（如 白沙黎族自治縣→白沙縣、瓊中黎族苗族自治縣→瓊中縣）。"""
    name = _to_trad(unit_simplified)
    if name == "五指山市":
        return "通什縣"
    if name == "儋州市":
        return "儋縣"
    if name in _KEEP_CITY:
        return name
    if name.endswith("市"):
        return name[:-1] + "縣"
    if name.endswith("自治縣") and len(name) > 3:
        for m in ("黎族", "苗族", "回族", "壯族", "瑤族"):
            i = name.find(m)
            if i > 0:
                return name[:i] + "縣"
        return name[:-3] + "縣"
    return name


# 乡镇更名：海口（琼山）红旗乡恢复旧名土桥乡
_TOWN_RENAME = {
    "紅旗鄉": "土橋鄉",
}


def _town_display_name(name_simplified: str) -> str:
    name = _to_trad(name_simplified)
    return _TOWN_RENAME.get(name, name)


# ---- 立法委员选区（示范）划分方案 ----
# 参考 D:/Windows/Documents/海南省村界/海南省村界/WebMap/districts_记录.md 的 65 个分区方案：
# 不跨市县、不拆乡镇、每区七普人口 12–25 万、地理连片。
# 键为旧市县名（同 SHP 的 CITY，海口拆分为 海口市 / 琼山县），值按参考方案顺序列出各选区，
# 每个选区为成员乡镇（SHP 原始简体 TOWN 名，运行时再转展示名）。
# 与参考方案的差异（按参考几何重叠 / 邻接关系对齐到现行 SHP 的 326 个乡镇）：
#   - 三亚：牛岭乡→半岭乡、鹿回头区→亚龙区、六道乡→榆东乡（参考几何重叠 88%–100%）
#   - 临高：城东乡→文澜江乡；和正乡、德禄乡现行 SHP 已并入邻乡，不再列出；新增的美良乡并入临高1
#   - 儋州：新英乡、松鸣乡并入儋州2；定安：龙州乡、仙沟乡并入定安2，中瑞乡、坡寨乡、永丰乡并入定安1；
#     陵水：文罗乡并入陵水1
DISTRICT_PLAN = {
    "海口市": [
        ["海港区", "金贸区"],
        ["长流区", "西秀区", "新海区"],
        ["秀英区", "海秀区"],
        ["海垦区"],
        ["城西区"],
        ["金宇区", "大同区"],
        ["国兴区", "蓝天区"],
        ["白龙区", "白沙区", "和平南区"],
        ["海府区", "中山区", "博爱区"],
        ["海甸区", "新埠区"],
        ["人民路区", "滨海区"],
    ],
    "琼山县": [
        ["府城市北"],
        ["府城市南"],
        ["龙泉镇", "龙塘乡", "新坡乡", "龙桥乡", "遵谭乡", "薛样乡", "美仁坡乡"],
        ["东山镇", "永兴镇", "石山乡", "美安乡"],
        ["三门坡乡", "甲子乡", "旧州乡", "大坡乡", "红旗乡", "谭文乡", "新民乡"],
        ["桂林洋镇", "演丰镇", "大致坡镇", "三江镇", "演海乡"],
        ["灵山市", "云龙乡", "东营乡"],
    ],
    "三亚市": [
        ["崖城镇", "保港乡", "育才乡", "梅山乡", "雅亮乡"],
        ["天涯镇", "羊栏镇", "半岭乡", "高峰乡"],
        ["亚龙区", "河东区南", "南海区"],
        ["河西区"],
        ["河东区北"],
        ["红沙区", "荔枝沟区"],
        ["田独区", "林旺乡", "藤桥乡", "榆东乡"],
    ],
    "五指山市": [
        ["通什市", "毛阳乡", "南圣乡", "番阳乡", "毛道乡", "畅好乡", "水满乡", "红山乡", "保国乡"],
    ],
    "琼海市": [
        ["温泉镇", "万泉镇", "阳江乡", "会山乡", "石壁乡", "龙江乡"],
        ["博鳌镇", "潭门乡", "乐会镇", "不偏乡", "福田乡", "九曲江乡", "文市乡", "朝阳乡", "上埇乡", "东海乡"],
        ["嘉积市"],
        ["长坡镇", "大路乡", "泮水乡", "塔洋乡", "烟塘乡", "新市乡"],
    ],
    "儋州市": [
        ["洋浦市", "三都乡", "中和镇", "木棠乡", "峨蔓乡", "兰训乡"],
        ["白马井镇", "新州镇", "海头镇", "排浦乡", "富克乡", "新英乡", "松鸣乡"],
        ["雅星镇", "大成乡", "南丰乡", "王五乡", "兰洋乡", "番加乡"],
        ["那大市北"],
        ["那大市南"],
        ["洛基乡", "光村乡", "和庆乡", "长坡乡", "东成乡", "松林乡"],
    ],
    "文昌市": [
        ["铺前镇", "锦山镇", "翁田镇", "抱罗乡", "湖山乡", "罗豆乡", "冯坡乡", "公坡乡", "龙马乡"],
        ["文城市", "潭牛乡", "东路乡", "新桥乡", "头苑乡"],
        ["清澜镇", "迈号乡", "会文镇", "重兴镇", "南阳乡", "蓬莱乡"],
        ["东郊镇", "龙楼镇", "东阁乡", "文教乡", "昌洒乡", "宝芳乡"],
    ],
    "万宁市": [
        ["东澳镇", "礼纪镇", "长丰乡", "三更罗乡", "北大乡", "兴隆乡", "牛漏乡", "南桥乡", "新梅乡"],
        ["万城市", "北坡镇", "港北乡"],
        ["和乐镇", "后安镇", "大茂镇", "禄马乡", "龙滚乡", "乐来乡", "山根乡"],
    ],
    "东方市": [
        ["八所市", "墩头乡"],
        ["罗带镇", "板桥乡", "感城镇", "新龙乡", "中沙乡"],
        ["东河乡", "四更乡", "新街乡", "三家镇", "大田乡", "公爱乡", "天安乡", "抱板乡", "广坝乡", "江边乡"],
    ],
    "定安县": [
        ["龙河镇", "黄竹乡", "翰林乡", "岭口乡", "龙门乡", "龙湖乡", "中瑞乡", "坡寨乡", "永丰乡"],
        ["定城市", "雷鸣镇", "新竹乡", "富文乡", "龙州乡", "仙沟乡"],
    ],
    "屯昌县": [
        ["屯郊乡", "新兴乡", "大同乡", "藤寨乡", "乌坡乡", "黄岭乡", "南坤乡"],
        ["屯城市", "南吕乡", "枫木乡", "坡心乡", "西昌乡"],
    ],
    "澄迈县": [
        ["金江市", "福山镇", "桥头乡"],
        ["长安乡", "中兴乡", "山口乡", "加乐乡", "文儒乡", "石浮乡", "红岗乡", "太平乡", "仁兴乡"],
        ["老城镇", "白莲镇", "美亭乡", "永发乡", "瑞溪镇", "大丰乡", "新吴乡"],
    ],
    "临高县": [
        ["调楼镇", "新盈镇", "波莲镇", "东英乡", "古柳乡", "美夏乡", "美良乡"],
        ["加来乡", "博厚镇", "美台乡", "皇桐乡", "和舍乡", "南宝乡", "东江乡", "龙波乡", "尧文乡", "马袅乡"],
        ["临城市", "文澜江乡", "文潭乡"],
    ],
    "白沙黎族自治县": [
        ["牙叉市", "七坊乡", "打安乡", "邦溪乡", "狮球乡", "荣邦乡", "白沙乡", "金波乡", "青松乡", "元门乡", "细水乡", "阜龙乡", "南开乡"],
    ],
    "昌江黎族自治县": [
        ["十月田乡", "乌烈镇", "海尾乡", "七叉乡", "昌化乡", "叉河乡", "昌城乡", "保平乡", "南罗乡", "王下乡"],
        ["石碌市", "大坡乡"],
    ],
    "乐东黎族自治县": [
        ["黄流镇", "尖峰镇", "佛罗镇", "莺歌海镇"],
        ["利国镇", "九所市", "千家乡", "志仲乡", "大安乡", "福报乡"],
        ["抱由市", "山荣乡", "万冲乡", "永明乡", "三平乡", "峰岭乡"],
    ],
    "陵水黎族自治县": [
        ["英州镇", "隆广乡", "本号乡", "新村乡", "提蒙乡", "群英乡", "文罗乡"],
        ["椰林市", "光坡乡", "三才乡", "黎安乡"],
    ],
    "保亭黎族苗族自治县": [
        ["保城市", "新政乡", "响水乡", "三道乡", "什玲乡", "加茂乡", "南林乡", "六弓乡", "毛感乡"],
    ],
    "琼中黎族苗族自治县": [
        ["营根市", "湾岭乡", "黎母山乡", "红毛乡", "长征乡", "和平乡", "中平乡", "吊罗山乡", "上安乡", "什运乡"],
    ],
}


def _cn_num(n: int) -> str:
    """1–99 的汉字序号（十一、十二…），用于选区名「第N選區」。"""
    digits = "零一二三四五六七八九"
    if n < 10:
        return digits[n]
    if n == 10:
        return "十"
    if n < 20:
        return "十" + digits[n - 10]
    return digits[n // 10] + "十" + (digits[n % 10] if n % 10 else "")

# 纯像素导出底图：视图逻辑坐标 1000 宽，栅格宽 8000px。
VIEW_W = 1000.0
VIEW_PAD_FRAC = 0.02     # 四周留白，与 app.js / precompute_labels.py 保持一致
RASTER_W = 8000
TILE_SIZE = 2000
TOWN_LINE_W = 8
CITY_LINE_W = 12
# 乡镇模式下县市界线的宽度（栅格像素，8000 宽）：比乡镇界线粗，仅画在相邻县市之间的陆上界线
TOWN_COUNTY_LINE_W = 16

# 市县聚焦后单独导出的高精度像素底图长边
CITY_LONG = 5500


def _round_obj(obj, nd: int):
    if isinstance(obj, dict):
        return {k: _round_obj(v, nd) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        if obj and isinstance(obj[0], (int, float)):
            return [round(float(x), nd) for x in obj]
        return [_round_obj(x, nd) for x in obj]
    return obj


def _feature(geom, props):
    return {
        "type": "Feature",
        "properties": props,
        "geometry": _round_obj(mapping(geom), ROUND_ND),
    }


def _iter_polys(geom):
    if geom is None or geom.is_empty:
        return
    t = geom.geom_type
    if t == "Polygon":
        yield geom
    elif t == "MultiPolygon":
        for p in geom.geoms:
            yield p


def _as_polygonal(geom):
    """把 GeometryCollection 等结果归一成 Polygon / MultiPolygon。"""
    if geom is None or geom.is_empty:
        return geom
    if geom.geom_type in ("Polygon", "MultiPolygon"):
        return geom
    parts = []
    for q in getattr(geom, "geoms", []):
        q = _as_polygonal(q)
        if q is None or q.is_empty:
            continue
        if q.geom_type == "Polygon":
            parts.append(q)
        elif q.geom_type == "MultiPolygon":
            parts.extend(list(q.geoms))
    return unary_union(parts) if parts else geom


def _ring_area_m2(coords):
    """EPSG:4326 环的近似面积（m²），只用于剔除极小针孔。"""
    n = len(coords)
    if n < 4:
        return 0.0
    s = 0.0
    lat_sum = 0.0
    for i in range(n - 1):
        x1, y1 = coords[i][0], coords[i][1]
        x2, y2 = coords[i + 1][0], coords[i + 1][1]
        s += x1 * y2 - x2 * y1
        lat_sum += y1
    lat = lat_sum / (n - 1)
    deg2 = abs(s) * 0.5
    return deg2 * (111320.0 ** 2) * math.cos(math.radians(lat))


def _clean_tiny_holes(geom, min_area_m2=HOLE_MIN_AREA_M2):
    """去掉 area < min_area_m2 的内环；保留真实大洞/飞地。"""
    geom = _as_polygonal(geom)
    if geom is None or geom.is_empty:
        return geom
    out_polys = []
    for poly in _iter_polys(geom):
        holes = [r for r in poly.interiors if _ring_area_m2(r.coords) >= min_area_m2]
        if len(holes) == len(poly.interiors):
            out_polys.append(poly)
            continue
        cleaned = Polygon(poly.exterior, holes)
        if not cleaned.is_valid:
            cleaned = _as_polygonal(make_valid(cleaned))
        if cleaned is None or cleaned.is_empty:
            continue
        if cleaned.geom_type == "Polygon":
            out_polys.append(cleaned)
        elif cleaned.geom_type == "MultiPolygon":
            out_polys.extend(list(cleaned.geoms))
    if not out_polys:
        return geom
    return unary_union(out_polys)


def _geom_rings_px(geom):
    """把几何所有环转成像素整数坐标 + 包围盒，供分瓦片画线。"""
    out = []
    for poly in _iter_polys(geom):
        rings = [poly.exterior] + list(poly.interiors)
        for ring in rings:
            pts = [(int(math.floor(x)), int(math.floor(y))) for x, y in ring.coords]
            if len(pts) < 2:
                continue
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            out.append((min(xs), min(ys), max(xs), max(ys), pts))
    return out


def _draw_tile_lines(rings, width, tx, ty, tw, th):
    """PIL/Bresenham 在瓦片内逐段绘制 width 像素宽纯黑白线（无抗锯齿）。"""
    im = Image.new("L", (tw, th), 255)
    d = ImageDraw.Draw(im)
    for rx0, ry0, rx1, ry1, pts in rings:
        if rx1 < tx - 2 or rx0 > tx + tw + 2 or ry1 < ty - 2 or ry0 > ty + th + 2:
            continue
        local = [(x - tx, y - ty) for x, y in pts]
        d.line(local, fill=0, width=width)
    arr = np.asarray(im) < 128
    del im
    return arr


def _iter_lines(geom):
    if geom is None or geom.is_empty:
        return
    t = geom.geom_type
    if t in ("LineString", "LinearRing"):
        yield geom
    elif t in ("MultiLineString", "GeometryCollection"):
        for q in geom.geoms:
            yield from _iter_lines(q)


def _shared_county_borders(raw_geoms, eps=2e-4, min_len=1e-4):
    """提取相邻县市之间的共享界线（只取陆上县市界，不含海岸线）。

    相邻县市边界由两侧乡镇边界拼成，坐标并不完全重合（偏移数米～数十米），
    两条边界直接求交交不上；这里取 A 的边界落在 B 外扩 eps（约 22m）范围内的线段。
    """
    out = []
    names = list(raw_geoms.keys())
    for a, b in itertools.combinations(names, 2):
        A, B = raw_geoms[a], raw_geoms[b]
        if A.distance(B) > eps:
            continue
        inter = A.boundary.intersection(B.buffer(eps))
        for ln in _iter_lines(inter):
            if ln.length >= min_len:
                out.append(ln)
    return out


HAND_BOUNDARY_GLOB = "boundaries-*.shp"


def _load_hand_lines(town_geoms, town_counties):
    """从项目目录最新的 boundaries-*.shp 中提取新增的手绘界线。

    boundaries-*.shp 是边界编辑器导出的整岛界线（既含原有乡镇界，也含手绘新线），
    这里逐条计算它与现有乡镇边界的重合长度，重合比例低于 50% 的即为新增手绘界线，
    并按穿越的乡镇图斑归属到对应县市（展示名）。返回 [(county, LineString), ...]。
    """
    cands = sorted(glob.glob(os.path.join(HERE, HAND_BOUNDARY_GLOB)))
    if not cands:
        return []
    src = cands[-1]
    # 导出的 SHP 可能没有 .shx/.dbf：复制到临时目录后恢复 SHX 再读，不污染原文件
    tmpd = tempfile.mkdtemp(prefix="handbnd_")
    try:
        dst = os.path.join(tmpd, "b.shp")
        shutil.copyfile(src, dst)
        os.environ["SHAPE_RESTORE_SHX"] = "YES"
        hb = gpd.read_file(dst)
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)
    if hb.crs is not None and hb.crs.to_epsg() != 4326:
        hb = hb.to_crs("EPSG:4326")
    bounds = [g_.boundary for g_ in town_geoms]
    tree = STRtree(bounds)
    out = []
    for geom in hb.geometry:
        if geom is None or geom.is_empty:
            continue
        for ln in _iter_lines(geom):
            if ln.is_empty or ln.length <= 0:
                continue
            inter = 0.0
            for j in tree.query(ln):
                inter += ln.intersection(bounds[j]).length
            if inter / ln.length >= 0.5:
                continue  # 与既有乡镇界重合，属于原有界线
            # 归属县市：与哪个县市的乡镇图斑重合（线在乡镇内部）最长
            by_county = {}
            for j in tree.query(ln):
                l = ln.intersection(town_geoms[j]).length
                if l > 0:
                    c = town_counties[j]
                    by_county[c] = by_county.get(c, 0.0) + l
            county = max(by_county, key=by_county.get) if by_county else town_counties[0]
            out.append((county, ln))
    print(f"[手绘界线] {os.path.basename(src)} → 新增手绘界线 {len(out)} 条"
          + ("：" + "、".join(f"{c}({ln.length * 105:.1f}km)" for c, ln in out) if out else ""))
    return out


def _split_direction_names(pieces):
    """给被手绘界线切开的各块命名：两块按质心纬度分 北/南（偏北的称北、偏南的称南），
    三块及以上按相对整体质心的八方位（東/東北/北…），重名时加序号。"""
    n = len(pieces)
    if n <= 1:
        return [""]
    if n == 2:
        ca, cb = pieces[0].centroid, pieces[1].centroid
        return ["北", "南"] if ca.y > cb.y else ["南", "北"]
    c = unary_union(pieces).centroid
    names8 = ["東", "東北", "北", "西北", "西", "西南", "南", "東南"]
    out, seen = [], {}
    for p_ in pieces:
        pc = p_.centroid
        ang = math.degrees(math.atan2(pc.y - c.y, pc.x - c.x)) % 360
        d_ = names8[int(((ang + 22.5) % 360) // 45)]
        seen[d_] = seen.get(d_, 0) + 1
        out.append(d_ if seen[d_] == 1 else f"{d_}{seen[d_]}")
    return out


_CN_NUM = "一二三四五六七八九十"


def _partition_towns(geoms, k):
    """把同一县市的乡镇按邻接关系划成 k 个连通选区（示范划分：最远点选种 + 均衡生长）。

    返回乡镇下标分组列表；选区不跨县市，组内乡镇在邻接图上连通（离岛用最近乡镇挂靠）。
    """
    n = len(geoms)
    if k <= 1 or n <= 1:
        return [list(range(n))]
    # 邻接图：两乡镇边界距离 <= 2e-4 度（约 22m）视为相邻
    adj = [set() for _ in range(n)]
    for i in range(n):
        gi = geoms[i]
        for j in range(i + 1, n):
            if gi.distance(geoms[j]) <= 2e-4:
                adj[i].add(j)
                adj[j].add(i)
    # 连通分量（由大到小）
    comps, seen = [], set()
    for s in range(n):
        if s in seen:
            continue
        stack = [s]
        seen.add(s)
        comp = []
        while stack:
            u = stack.pop()
            comp.append(u)
            for v in adj[u]:
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    main_comp = comps[0]
    k = min(k, len(main_comp))
    if k <= 1:
        return [list(range(n))]
    # 离岛等非最大分量：用最近距离的一条边挂到主分量上（保证选区能覆盖到）
    main_set = set(main_comp)
    for comp in comps[1:]:
        best = None
        for i in comp:
            for j in main_set:
                d = geoms[i].distance(geoms[j])
                if best is None or d < best[0]:
                    best = (d, i, j)
        if best is not None:
            adj[best[1]].add(best[2])
            adj[best[2]].add(best[1])
        main_set.update(comp)
    # 等距近似坐标
    lat0 = sum(g.centroid.y for g in geoms) / n
    kx = math.cos(math.radians(lat0))
    pts = [(g.representative_point().x * kx, g.representative_point().y) for g in geoms]

    def d2(a, b):
        return (pts[a][0] - pts[b][0]) ** 2 + (pts[a][1] - pts[b][1]) ** 2

    # 最远点选种（只在主连通分量里选）
    cx = sum(pts[i][0] for i in main_comp) / len(main_comp)
    cy = sum(pts[i][1] for i in main_comp) / len(main_comp)
    seed0 = min(main_comp, key=lambda i: (pts[i][0] - cx) ** 2 + (pts[i][1] - cy) ** 2)
    seeds = [seed0]
    while len(seeds) < k:
        nxt = max((i for i in main_comp if i not in seeds),
                  key=lambda i: min(d2(i, s) for s in seeds))
        seeds.append(nxt)
    region_of = [-1] * n
    groups = []
    for ri, s in enumerate(seeds):
        region_of[s] = ri
        groups.append([s])
    remaining = n - len(seeds)
    while remaining > 0:
        # 当前乡镇数最少的选区优先认领相邻乡镇，保持各选区规模大致均衡
        order = sorted(range(k), key=lambda ri: (len(groups[ri]), ri))
        grown = False
        for ri in order:
            cand = set()
            for m in groups[ri]:
                for nb in adj[m]:
                    if region_of[nb] == -1:
                        cand.add(nb)
            if not cand:
                continue
            grp = groups[ri]
            gx = sum(pts[m][0] for m in grp) / len(grp)
            gy = sum(pts[m][1] for m in grp) / len(grp)
            t = min(cand, key=lambda x: ((pts[x][0] - gx) ** 2 + (pts[x][1] - gy) ** 2, x))
            region_of[t] = ri
            grp.append(t)
            remaining -= 1
            grown = True
            break
        if not grown:
            break
    for i in range(n):
        if region_of[i] == -1:
            groups[0].append(i)
    return [sorted(grp) for grp in groups]


def _county_border_band_tile(county_geoms, tx, ty, tw, th, width, total_w, total_h):
    """瓦片内「靠近两个不同县市」的像素带（只覆盖县市之间的陆上界线，海岸不在此带内）。"""
    r = max(1, width // 2)
    pad = r + 1
    ex = max(0, tx - pad)
    ey = max(0, ty - pad)
    ex1 = min(total_w, tx + tw + pad)
    ey1 = min(total_h, ty + th + pad)
    ew, eh = ex1 - ex, ey1 - ey
    used = []
    for i, g_ in enumerate(county_geoms):
        x0, y0, x1, y1 = g_.bounds
        if x1 < ex or x0 > ex1 or y1 < ey or y0 > ey1:
            continue
        used.append((g_, i + 1))
    if len(used) < 2:
        return np.zeros((th, tw), dtype=bool)
    cid = rasterize(
        used,
        out_shape=(eh, ew),
        transform=Affine.translation(ex, ey),
        fill=0,
        dtype="int16",
        all_touched=False,
    )
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    cnt = np.zeros((eh, ew), dtype=np.uint8)
    for _, idx in used:
        m = cid == idx
        if not m.any():
            continue
        cnt += cv2.dilate(m.astype(np.uint8), k)
        del m
    band = cnt >= 2
    del cnt, cid
    oy, ox = ty - ey, tx - ex
    return band[oy:oy + th, ox:ox + tw]


def _assign_region_ids(geoms, line_mask, shape_, transform, nregions):
    """线稿作堤坝，4-连通块取众数区域 ID，保证颜色不跨线。"""
    h, w = shape_
    raw_ids = rasterize(
        ((g, i + 1) for i, g in enumerate(geoms)),
        out_shape=shape_,
        transform=transform,
        fill=0,
        dtype="int32",
        all_touched=False,
    )
    free = (~line_mask).astype(np.uint8)
    ncomp, comp = cv2.connectedComponents(free, connectivity=4)
    del free
    comp_flat = comp.ravel()
    ids_flat = raw_ids.ravel()

    seed = np.zeros(ncomp, dtype=np.int32)
    seed[comp_flat] = ids_flat
    cnt_all = np.bincount(comp_flat, minlength=ncomp)
    cnt_ok = np.zeros(ncomp, dtype=np.int64)
    step = 2_000_000
    for start in range(0, comp_flat.size, step):
        end = min(start + step, comp_flat.size)
        cf = comp_flat[start:end]
        agree = ids_flat[start:end] == seed[cf]
        if agree.any():
            cnt_ok += np.bincount(cf[agree], minlength=ncomp)
        del cf, agree
    bad = np.nonzero(cnt_ok < 0.5 * cnt_all)[0]
    for b in bad:
        if b == 0:
            continue
        m = comp == b
        vals = raw_ids[m].ravel()
        seed[b] = int(np.bincount(vals, minlength=nregions + 1).argmax())
    del comp_flat, ids_flat, raw_ids

    out = np.zeros(shape_, dtype=np.int32)
    rows_per_chunk = max(1, 4_000_000 // max(w, 1))
    for y0 in range(0, h, rows_per_chunk):
        y1 = min(y0 + rows_per_chunk, h)
        out[y0:y1] = seed[comp[y0:y1]]
    out[line_mask] = 0
    return out


def _encode_index_png(ids, black_mask):
    h, w = ids.shape
    rgb = np.zeros((h, w, 3), dtype=np.uint8)
    rgb[..., 0] = (ids & 0xFF).astype(np.uint8)
    rgb[..., 1] = ((ids >> 8) & 0xFF).astype(np.uint8)
    rgb[..., 2] = black_mask.astype(np.uint8) * 255
    buf = io.BytesIO()
    Image.fromarray(rgb, mode="RGB").save(buf, format="PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return "data:image/png;base64," + b64, len(buf.getvalue())


def _ring_area(ring):
    a = 0.0
    n = len(ring)
    for i in range(n):
        p1, p2 = ring[i], ring[(i + 1) % n]
        a += p1[0] * p2[1] - p2[0] * p1[1]
    return abs(a / 2.0)


def _ring_centroid(ring):
    cx = cy = A = 0.0
    n = len(ring)
    for i in range(n):
        p1, p2 = ring[i], ring[(i + 1) % n]
        f = p1[0] * p2[1] - p2[0] * p1[1]
        A += f
        cx += (p1[0] + p2[0]) * f
        cy += (p1[1] + p2[1]) * f
    A *= 0.5
    if abs(A) < 1e-9:
        sx = sum(p[0] for p in ring) / n
        sy = sum(p[1] for p in ring) / n
        return [sx, sy]
    return [cx / (6 * A), cy / (6 * A)]


def _geom_meta(geom, to_view):
    rings = []
    for poly in _iter_polys(geom):
        rings.append([to_view(x, y) for x, y in poly.exterior.coords])
        for interior in poly.interiors:
            rings.append([to_view(x, y) for x, y in interior.coords])
    x0 = y0 = 1e18
    x1 = y1 = -1e18
    best_ring = None
    best_area = -1.0
    for ring in rings:
        if len(ring) > 1 and abs(ring[0][0] - ring[-1][0]) < 1e-12 \
                and abs(ring[0][1] - ring[-1][1]) < 1e-12:
            ring = ring[:-1]
        if len(ring) < 3:
            continue
        for x, y in ring:
            if x < x0: x0 = x
            if x > x1: x1 = x
            if y < y0: y0 = y
            if y > y1: y1 = y
        area = _ring_area(ring)
        if area > best_area:
            best_area = area
            best_ring = ring
    lp = _ring_centroid(best_ring) if best_ring else [(x0 + x1) / 2, (y0 + y1) / 2]
    return {
        "lp": [round(lp[0], 3), round(lp[1], 3)],
        "bbox": [round(x0, 3), round(y0, 3), round(x1, 3), round(y1, 3)],
    }


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if not os.path.exists(SHP_PATH):
        print(f"[错误] 找不到底图：{SHP_PATH}")
        return 1
    print(f"[读取] {SHP_PATH}")
    g = gpd.read_file(SHP_PATH)
    if g.crs is None:
        g = g.set_crs("EPSG:4326")
    elif g.crs.to_epsg() != 4326:
        g = g.to_crs("EPSG:4326")
    for col in ("CITY", "TOWN", "CODE"):
        if col not in g.columns:
            print(f"[错误] SHP 缺少字段 {col}，实际字段：{list(g.columns)}")
            return 1
    g = g[~g.geometry.is_empty & g.geometry.notna()].copy()
    g["geometry"] = g.geometry.map(lambda x: x if x.is_valid else make_valid(x))
    print(f"[底图] {len(g)} 个乡镇图斑，CRS={g.crs}")

    # 县市级单元：海口市按「区」拆为海口市 / 琼山县，其余市县保持 CITY；再统一转繁体并更名
    g["COUNTY_UNIT"] = [
        _county_display_name(_county_unit(str(c), str(t)))
        for c, t in zip(g["CITY"].tolist(), g["TOWN"].tolist())
    ]
    # 乡镇展示名：繁体（含个别更名）
    g["TOWN_NAME"] = [_town_display_name(str(t)) for t in g["TOWN"].tolist()]
    g["BASE_TOWN"] = g["TOWN_NAME"]   # 拆分前的原乡镇名（选区方案按原名匹配成员）

    # ---- 新增手绘界线：boundaries-*.shp 中比现有乡镇界多出的线，按正常乡镇界线处理 ----
    # 用这些线切分其所在乡镇；切出的各块按方位命名为「原名+東/西/南/北」，成为独立乡镇图斑。
    hand_border_lines = _load_hand_lines(list(g.geometry), list(g["COUNTY_UNIT"]))
    if hand_border_lines:
        lines_by_row = {}
        for _county, ln in hand_border_lines:
            best_i, best_l = -1, 0.0
            for i, geom in enumerate(g.geometry):
                l = geom.intersection(ln).length
                if l > best_l:
                    best_l, best_i = l, i
            if best_i >= 0 and best_l > 0:
                lines_by_row.setdefault(best_i, []).append(ln)
        new_rows = []
        for i, (_, row) in enumerate(g.iterrows()):
            if i not in lines_by_row:
                new_rows.append(row.to_dict())
                continue
            pieces = [row.geometry]
            for ln in lines_by_row[i]:
                nxt = []
                for p_ in pieces:
                    sp = None
                    if p_.intersection(ln).length > 0.99 * ln.length:
                        try:
                            sp = split(p_, ln)
                        except Exception:
                            sp = None
                    if sp is not None and hasattr(sp, "geoms") and len(sp.geoms) >= 2:
                        nxt.extend(list(sp.geoms))
                    else:
                        nxt.append(p_)
                pieces = nxt
            pieces.sort(key=lambda p_: p_.area, reverse=True)
            dirs = _split_direction_names(pieces)
            names = []
            for k, (p_, dir_char) in enumerate(zip(pieces, dirs)):
                d = dict(row.to_dict())
                d["geometry"] = p_
                d["TOWN_NAME"] = f"{row['TOWN_NAME']}{dir_char}"
                d["TOWN"] = f"{row['TOWN']}{dir_char}"
                d["CODE"] = f"{row['CODE']}-{k + 1}"
                new_rows.append(d)
                names.append(d["TOWN_NAME"])
            print(f"[手绘界线] 切分 {row['COUNTY_UNIT']}|{row['TOWN_NAME']} → {len(pieces)} 块："
                  + " / ".join(f"{n}({p_.area * 11000:.1f}km²)" for n, p_ in zip(names, pieces)))
        g = gpd.GeoDataFrame(new_rows, geometry="geometry", crs=g.crs).reset_index(drop=True)

    # 市县顺序按 SHP 中首次出现顺序（保持原表顺序，不重排）
    city_order = []
    for c in g["COUNTY_UNIT"].tolist():
        if c not in city_order:
            city_order.append(c)

    # 乡镇层交互几何：各图斑独立简化（乡镇模式靠 1.5px 白描边覆盖细节）
    g["geom_s"] = g.geometry.simplify(SIMPLIFY_TOL_DEG, preserve_topology=True)
    g["geom_s"] = g["geom_s"].map(lambda x: _as_polygonal(x if x.is_valid else make_valid(x)))

    # 投影范围：与前端 buildMapModel 完全一致（由简化后的乡镇几何取极值）
    min_lon = min_lat = 1e9
    max_lon = max_lat = -1e9
    for geom in g["geom_s"]:
        for poly in _iter_polys(geom):
            bx0, by0, bx1, by1 = poly.bounds
            min_lon = min(min_lon, bx0); max_lon = max(max_lon, bx1)
            min_lat = min(min_lat, by0); max_lat = max(max_lat, by1)

    pi = math.pi

    def mx(lng):
        return lng * pi / 180.0

    def my(lat):
        return math.log(math.tan(pi / 4.0 + lat * pi / 360.0))

    x0f, x1f = mx(min_lon), mx(max_lon)
    y0f, y1f = my(min_lat), my(max_lat)
    pad_x = (x1f - x0f) * VIEW_PAD_FRAC
    pad_y = (y1f - y0f) * VIEW_PAD_FRAC
    x0f -= pad_x; x1f += pad_x
    y0f -= pad_y; y1f += pad_y
    view_scale = VIEW_W / (x1f - x0f)
    view_h = round((y1f - y0f) * view_scale, 2)
    raster_w = RASTER_W
    raster_h = int(round(view_h * raster_w / VIEW_W))
    sx = raster_w / (x1f - x0f)
    sy = raster_h / (y1f - y0f)

    def to_view(lng, lat):
        return ((mx(lng) - x0f) * view_scale, (y1f - my(lat)) * view_scale)

    def proj_geom(geom):
        def fn(x, y, z=None):
            x = np.asarray(x, dtype=float)
            y = np.asarray(y, dtype=float)
            px = (np.deg2rad(x) - x0f) * sx
            py = (y1f - np.log(np.tan(pi / 4.0 + np.deg2rad(y) / 2.0))) * sy
            return px, py
        return shp_transform(fn, geom)

    # ---- 组织交互地图要素 ----
    towns = []
    town_records = []
    town_pix_geoms = []
    town_rings = []
    for _, row in g.iterrows():
        city = str(row["COUNTY_UNIT"])
        town = str(row["TOWN_NAME"])
        code = str(row["CODE"])
        meta = _geom_meta(row["geom_s"], to_view)
        props = {
            "key": city + "|" + town,
            "code": code,
            "county": city,
            "town": town,
            "lp": meta["lp"],
            "bbox": meta["bbox"],
        }
        towns.append(_feature(row["geom_s"], props))
        town_records.append({"key": city + "|" + town, "county": city, "town": town,
                             "base": str(row["BASE_TOWN"]), "geom": row.geometry})
        pg = proj_geom(row.geometry)
        town_pix_geoms.append(pg)
        town_rings.extend(_geom_rings_px(pg))

    cities = []
    city_pix_geoms = []
    city_rings = []
    city_raw_geoms = {}
    for city in city_order:
        # 关键：县市层必须先把原始乡镇图斑合并，再简化县市整体；
        # 不能合并“各自简化后的乡镇”，否则相邻公共边错位会留下成千上万个针孔内环。
        sub_raw = g[g["COUNTY_UNIT"] == city].geometry
        geom_raw = _as_polygonal(unary_union(list(sub_raw)))
        if not geom_raw.is_valid:
            geom_raw = _as_polygonal(make_valid(geom_raw))
        geom_raw = _clean_tiny_holes(geom_raw, HOLE_MIN_AREA_M2)
        city_raw_geoms[city] = geom_raw

        geom_s = geom_raw.simplify(SIMPLIFY_TOL_DEG, preserve_topology=True)
        if not geom_s.is_valid:
            geom_s = _as_polygonal(make_valid(geom_s))
        geom_s = _clean_tiny_holes(geom_s, HOLE_MIN_AREA_M2)

        meta = _geom_meta(geom_s, to_view)
        props = {
            "key": city,
            "county": city,
            "lp": meta["lp"],
            "bbox": meta["bbox"],
        }
        cities.append(_feature(geom_s, props))
        pg = proj_geom(geom_raw)
        city_pix_geoms.append(pg)
        city_rings.extend(_geom_rings_px(pg))

    city_holes = 0
    city_hole_deg2 = 0.0
    for feat in cities:
        for poly in _iter_polys(shape(feat["geometry"])):
            for ring in poly.interiors:
                city_holes += 1
                city_hole_deg2 += Polygon(ring).area
    print(f"[校验] 县市层内环 {city_holes} 个（面积 {city_hole_deg2:.8f} 平方度）")

    # 相邻县市之间的共享界线（供前端「乡镇模式」叠画加粗县市界；不含海岸线）
    border_lines = [ln.simplify(SIMPLIFY_TOL_DEG) for ln in _shared_county_borders(city_raw_geoms)]
    border_lines = [ln for ln in border_lines if not ln.is_empty and ln.length > 0]
    border_fc = {
        "type": "MultiLineString",
        "coordinates": _round_obj([list(ln.coords) for ln in border_lines], ROUND_ND),
    }
    border_km = sum(ln.length for ln in border_lines) * 111.0 * math.cos(math.radians(19.0))
    print(f"[县市界] 共享界线 {len(border_lines)} 段，总长约 {border_km:.0f} km")

    # ---- 立法委员选区（示范划分）：按参考方案 districts_记录.md 的 65 个选区划分 ----
    # 选区不跨县市；选区内各乡乡镇图斑先合并成一个整体，内部乡镇界线自然被擦除。
    by_county = {}
    for idx, rec in enumerate(town_records):
        by_county.setdefault(rec["county"], []).append(idx)
    plan_by_city = {_county_display_name(cu): groups for cu, groups in DISTRICT_PLAN.items()}
    used_town_idxs = set()
    constituencies = []
    district_pix_geoms = []
    district_rings = []
    for city in city_order:
        idxs = by_county.get(city, [])
        if not idxs:
            continue
        raw_groups = plan_by_city.get(city)
        if not raw_groups:
            print(f"[错误] 选区方案缺少县市：{city}")
            return 1
        # 支持两种写法：原乡镇名（base）→ 其全部拆分块；拆分后的方位名（如 河東區南）→ 仅该块
        idxs_of_base = {}
        for i in idxs:
            tr = town_records[i]
            idxs_of_base.setdefault(tr["base"], []).append(i)
            if tr["town"] != tr["base"]:
                idxs_of_base[tr["town"]] = [i]
        groups = []
        for raw_names in raw_groups:
            grp = []
            for raw_t in raw_names:
                dt = _town_display_name(raw_t)
                if dt not in idxs_of_base:
                    print(f"[错误] 选区方案中的乡镇 {city}/{raw_t}（展示名 {dt}）不在底图中")
                    return 1
                for idx_j in idxs_of_base[dt]:
                    if idx_j in used_town_idxs:
                        print(f"[错误] 乡镇被多个选区重复使用：{city}/{town_records[idx_j]['town']}")
                        return 1
                    used_town_idxs.add(idx_j)
                    grp.append(idx_j)
            groups.append(grp)
        unused = [town_records[i]["town"] for i in idxs if i not in used_town_idxs]
        if unused:
            print(f"[错误] 选区方案未覆盖 {city} 的乡镇：{unused}")
            return 1
        kreal = len(groups)
        for gi, grp in enumerate(groups):
            sub = ("第" + _cn_num(gi + 1) + "選區") if kreal > 1 else "選區"
            key = city + "|" + sub
            g_raw = _as_polygonal(unary_union([town_records[j]["geom"] for j in grp]))
            if not g_raw.is_valid:
                g_raw = _as_polygonal(make_valid(g_raw))
            g_raw = _clean_tiny_holes(g_raw, HOLE_MIN_AREA_M2)
            g_s = g_raw.simplify(SIMPLIFY_TOL_DEG, preserve_topology=True)
            if not g_s.is_valid:
                g_s = _as_polygonal(make_valid(g_s))
            g_s = _clean_tiny_holes(g_s, HOLE_MIN_AREA_M2)
            meta = _geom_meta(g_s, to_view)
            props = {
                "key": key,
                "county": city,
                "name": sub,
                "label": city + sub,
                "seq": gi + 1,
                "towns": [town_records[j]["town"] for j in grp],
            }
            constituencies.append(_feature(g_s, props))
            pg = proj_geom(g_raw)
            district_pix_geoms.append(pg)
            district_rings.extend(_geom_rings_px(pg))
        print(f"[选区] {city}: {len(idxs)} 乡镇 → {kreal} 个选区")
    print(f"[选区] 合计 {len(constituencies)} 个立法委员选区（示范划分，参考 districts_记录.md 的 65 区方案）")

    print(f"[要素] 市县 {len(cities)} / 乡镇 {len(towns)} / 选区 {len(constituencies)}")
    print(f"[投影] 视图 {VIEW_W:.0f}×{view_h:.2f}，栅格 {raster_w}×{raster_h}")

    def build_tiles_for(geoms, rings, total_w, total_h, line_w, label, verbose=True, extra_line_fn=None):
        tiles = []
        total_bytes = 0
        n = 0
        tiles_x = (total_w + TILE_SIZE - 1) // TILE_SIZE
        tiles_y = (total_h + TILE_SIZE - 1) // TILE_SIZE
        for ty_i in range(tiles_y):
            ty = ty_i * TILE_SIZE
            th = min(TILE_SIZE, total_h - ty)
            for tx_i in range(tiles_x):
                tx = tx_i * TILE_SIZE
                tw = min(TILE_SIZE, total_w - tx)
                line_mask = _draw_tile_lines(rings, line_w, tx, ty, tw, th)
                if extra_line_fn is not None:
                    line_mask |= extra_line_fn(tx, ty, tw, th)
                black_mask = np.zeros((th, tw), dtype=bool)
                ids = _assign_region_ids(
                    geoms, line_mask, (th, tw), Affine.translation(tx, ty), len(geoms))
                del line_mask
                png, nbytes = _encode_index_png(ids, black_mask)
                del ids, black_mask
                tiles.append({"x": tx, "y": ty, "w": tw, "h": th, "png": png})
                total_bytes += nbytes
                n += 1
                if verbose:
                    print(f"[像素] {label} 瓦片 {n}/{tiles_x * tiles_y} "
                          f"({tx},{ty},{tw}×{th}) {nbytes / 1024:.0f} KB")
        return tiles, total_bytes

    print("[像素] 栅格化全岛乡镇图…")
    town_tiles, town_bytes = build_tiles_for(
        town_pix_geoms, town_rings, raster_w, raster_h, TOWN_LINE_W, "全岛乡镇", verbose=False,
        extra_line_fn=lambda tx, ty, tw, th: _county_border_band_tile(
            city_pix_geoms, tx, ty, tw, th, TOWN_COUNTY_LINE_W, raster_w, raster_h))
    print(f"[像素] 全岛乡镇瓦片合计 {town_bytes / 1024:.0f} KB")

    print("[像素] 栅格化全岛市县图…")
    city_tiles, city_bytes = build_tiles_for(
        city_pix_geoms, city_rings, raster_w, raster_h, CITY_LINE_W, "全岛市县", verbose=False)
    print(f"[像素] 全岛市县瓦片合计 {city_bytes / 1024:.0f} KB")

    print("[像素] 栅格化全岛立法委员选区图…")
    district_tiles, district_bytes = build_tiles_for(
        district_pix_geoms, district_rings, raster_w, raster_h, CITY_LINE_W, "全岛选区", verbose=False)
    print(f"[像素] 全岛选区瓦片合计 {district_bytes / 1024:.0f} KB")

    # 各市县单独高精度底图（长边 5500px，前端按需懒加载）
    pixel_dir = os.path.join(HERE, "data", "pixels")
    os.makedirs(pixel_dir, exist_ok=True)
    # 清理旧的市县像素文件，避免旧数据残留
    for fn in os.listdir(pixel_dir):
        if fn.startswith("city_") and fn.endswith(".js"):
            os.remove(os.path.join(pixel_dir, fn))
    city_files = {}
    view_per_global_x = VIEW_W / raster_w
    view_per_global_y = view_h / raster_h

    def to_local_geom(geom, crop_x, crop_y, crop_w, crop_h, out_w, out_h):
        def fn(x, y, z=None):
            x = np.asarray(x, dtype=float)
            y = np.asarray(y, dtype=float)
            vx = x * view_per_global_x
            vy = y * view_per_global_y
            return ((vx - crop_x) * out_w / crop_w,
                    (vy - crop_y) * out_h / crop_h)
        return shp_transform(fn, geom)

    print(f"[像素] 生成 {len(cities)} 个市县单独高精度底图（长边 {CITY_LONG}px）…")
    for ci, cfeat in enumerate(cities):
        ckey = cfeat["properties"]["county"]
        idxs = [i for i, tf in enumerate(towns) if tf["properties"]["county"] == ckey]
        if not idxs:
            continue
        bx0 = by0 = 1e18
        bx1 = by1 = -1e18
        for i in idxs:
            gb = town_pix_geoms[i].bounds
            vx0, vy0 = gb[0] * view_per_global_x, gb[1] * view_per_global_y
            vx1, vy1 = gb[2] * view_per_global_x, gb[3] * view_per_global_y
            bx0 = min(bx0, vx0); by0 = min(by0, vy0)
            bx1 = max(bx1, vx1); by1 = max(by1, vy1)
        cw = bx1 - bx0
        ch = by1 - by0
        pad = max(cw, ch) * 0.02
        crop_x0 = bx0 - pad
        crop_y0 = by0 - pad
        crop_w = cw + pad * 2
        crop_h = ch + pad * 2
        if crop_w >= crop_h:
            out_w = CITY_LONG
            out_h = max(1, int(round(CITY_LONG * crop_h / crop_w)))
        else:
            out_h = CITY_LONG
            out_w = max(1, int(round(CITY_LONG * crop_w / crop_h)))
        local_geoms = [to_local_geom(town_pix_geoms[i], crop_x0, crop_y0,
                                     crop_w, crop_h, out_w, out_h) for i in idxs]
        local_rings = []
        for lg in local_geoms:
            local_rings.extend(_geom_rings_px(lg))
        line_w = max(2, int(round(CITY_LONG * 0.0009)))
        c_tiles, c_bytes = build_tiles_for(
            local_geoms, local_rings, out_w, out_h, line_w, ckey, verbose=False)
        keys = [towns[i]["properties"]["key"] for i in idxs]
        ds = {"w": out_w, "h": out_h, "keys": keys, "tiles": c_tiles}
        fname = f"city_{ci}.js"
        rel = "./data/pixels/" + fname
        with open(os.path.join(pixel_dir, fname), "w", encoding="utf-8") as fh:
            fh.write("window.PIXEL_CITIES=window.PIXEL_CITIES||{};")
            fh.write("window.PIXEL_CITIES[")
            fh.write(json.dumps(ckey, ensure_ascii=False))
            fh.write("]=")
            fh.write(json.dumps(ds, ensure_ascii=False, separators=(",", ":")))
            fh.write(";\n")
        city_files[ckey] = rel
        print(f"[像素] 市县 {ci + 1}/{len(cities)} {ckey}: "
              f"{out_w}×{out_h}，{len(c_tiles)} 块瓦片，{c_bytes / 1024:.0f} KB")

    payload = {
        "version": "hainan_town_new",
        "source": SHP_PATH.replace("\\", "/"),
        "simplify_tol_deg": SIMPLIFY_TOL_DEG,
        "round_nd": ROUND_ND,
        "cities": cities,
        "towns": towns,
        "countyBorders": border_fc,
        "constituencies": constituencies,
        "pixel": {
            "w": raster_w,
            "h": raster_h,
            "viewW": VIEW_W,
            "viewH": view_h,
            "cityKeys": [c["properties"]["key"] for c in cities],
            "townKeys": [t["properties"]["key"] for t in towns],
            "districtKeys": [c["properties"]["key"] for c in constituencies],
            "cityTiles": city_tiles,
            "townTiles": town_tiles,
            "districtTiles": district_tiles,
            "cityFiles": city_files,
            "cityLongSide": CITY_LONG,
        },
    }

    compact = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    os.makedirs(os.path.dirname(OUT_JS), exist_ok=True)
    with open(OUT_JS, "w", encoding="utf-8") as fh:
        fh.write("/* 自动生成，请勿手改；由 export_data.py 从海南岛乡镇 SHP 产出 */\n")
        fh.write("window.MAPDATA = ")
        fh.write(compact)
        fh.write(";\n")
    mb = os.path.getsize(OUT_JS) / 1048576
    print(f"[写出] {OUT_JS}（{mb:.2f} MB）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())