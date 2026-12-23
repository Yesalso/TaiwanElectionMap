# -*- coding: utf-8 -*-
"""导出「区域立法委员选举区」界线数据，供 webfill 前端填色使用。

数据来源：
  村里清单 = LegislationYuan/2024DistrictLegislator/data 下的 xlsx
    - data/1/<县市>.xlsx 的「各選區所含里別」工作表（整理版，覆盖 15 县市 47 区）
    - data/第11屆區域立法委員選舉<县市>...一覽表.xlsx 的每个工作表（原始版，覆盖全部 73 区）
  两Sources 合并去重，共 73 个区域选区、约 7748 条选区-村里记录。
  2020（第10届）与 2024（第11届）选区划分相同，故同一份可用于 2020 年。

底图 = SHP&JSON/coast115_osm/out/115/VILLAGE_NLSC_1150817_coastOSM_wgs84.shp
  （与 webfill 现有乡镇/县市底图同源，保证选区界与乡镇界完全吻合）

输出（写到 data/）：
  districts.js         window.DISTRICT_DATA = {version, source, districts:[Feature]}
    Feature.properties: {key, name, county, no, villCount}
    geometry 与 mapdata.js 同一投影（WGS84 经纬度，前端用同一 Mercator 投影）
  district_villages.json  {选区key: [[countyKey, townCore, villCore], ...]}  供像素底图脚本用
  匹配报告 logs_export_districts.txt

执行：
    "C:/Users/Windows/AppData/Local/Programs/Python/Python313/python.exe" export_districts.py
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict

import openpyxl
import geopandas as gpd
from shapely import make_valid
from shapely.geometry import mapping
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
AUTO_ROOT = os.path.dirname(HERE)
repo = os.path.dirname(AUTO_ROOT)  # D:\Windows\TaiwanElection

DATA_DIR = os.path.join(repo, "LegislationYuan", "2024DistrictLegislator", "data")
SHP = os.path.join(repo, "SHP&JSON", "coast115_osm", "out", "115",
                   "VILLAGE_NLSC_1150817_coastOSM_wgs84.shp")
OUT_JS = os.path.join(HERE, "data", "districts.js")
OUT_MAP = os.path.join(HERE, "data", "district_villages.json")
OUT_LOG = os.path.join(HERE, "logs_export_districts.txt")

sys.path.insert(0, AUTO_ROOT)
from autodrawmap.names import county_key  # noqa: E402

# xlsx 疑难字归一化（表格用字 vs 图资用字不同）
VAR = str.maketrans({
    "濓": "濂", "曹": "槽", "磘": "窯", "獇": "羌", "舘": "館",
    "廍": "部", "峯": "峰", "脚": "腳", "𥕢": "槽", "欍": "瓊",
})
# 个别 xlsx 罕见字 / 合并写法 -> 底图归一写法（底图疑难字用 [] 标注，norm 会去掉）
VILL_ALIAS = {
    "公\ue006里": "公塭里", "\ue006南里": "塭南里",
    "𦰡拔里": "那拔里", "龜売里": "龜壳里",
    "東西庄里": "東庄里|西庄里", "縣口里": "縣衙里",
}
COUNTY_ALIAS = {"桃園縣": "桃園市", "臺北縣": "新北市"}
CN2INT = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
          "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}

# ---- 用户指定的选区归属修正（2026-12-21）----
# ① 按 VILLCODE 把特殊/无名图斑强制归入指定选区（key 为选区显示名）。
#    新竹空军基地（新竹市北區/香山區两块无名图斑）→ 新竹市選舉區。
#    台中清泉崗军事基地 → 台中市第1選舉區；高雄岡山军事基地 → 高雄市第2選舉區。
VILLCODE_FORCE = {
    "10018030S01": "新竹市選舉區",   # 新竹空軍基地（香山區）
    "10018020S01": "新竹市選舉區",   # 新竹空軍基地（北區）
    "66000120S02": "臺中市第1選舉區",  # 清泉崗軍事基地
    "64000190S01": "高雄市第2選舉區",  # 岡山軍事用地
}
# ② 新北市内部无名空地 → 分别划归临近选区（同乡镇多数选区）。
#    由 NALESS_TO_NEAREST_TOWN = True 开启：无名图斑按所在乡镇多数选区归属。
NALESS_TO_NEAREST_TOWN = True
# ③ 村里改挂：覆盖 xlsx 原归属。(countyKey, townCore, villCore) -> 目标选区显示名。
#    桃園區民有里（桃园第4选区内的孤立飞地）→ 桃園市第1選舉區。
VILLAGE_REASSIGN = {
    ("桃園市", "桃園", "民有"): "桃園市第1選舉區",
}
# ④ 几何裁剪：自西向东画一条直线，把线北侧（东北尖刺）从 src 选区裁掉划给 dst 选区。
#    新北市第3選舉區东北沿淡水河的尖刺（原本河道）→ 划给新北市第2選舉區。
#    线端点为 WGS84 经纬度 (lon, lat)，A 在西、B 在东；北侧 = 行进方向的左半平面（叉积>0）。
#    2026-12-21 按用户所画黑线（_diag_nt3_spike.png）精确取点：
#    A=(121.4982366,25.0838257) 落在第2选区橙线尖端，B=(121.5008946,25.0853616) 落在第3选区红线；
#    该线北侧切下的 part2(约 0.00004132°) 即东北楔形尖刺。
GEOM_CUTS = [
    {
        "src": "新北市|3", "dst": "新北市|2",
        "A": (121.4982366, 25.0838257), "B": (121.5008946, 25.0853616),
    },
]


def norm(s):
    if s is None:
        return ""
    s = str(s).strip()
    s = unicodedata.normalize("NFKC", s)
    s = "".join(c for c in s if unicodedata.category(c)[0] != "M")
    s = re.sub(r"[\uFE00-\uFE0F\U000E0100-\U000E01EF]", "", s)
    s = re.sub(r"[\u200B-\u200F\uFEFF]", "", s)
    return s.replace("[", "").replace("]", "").translate(VAR).replace("臺", "台")


def ccore(s):
    s = norm(s)
    return COUNTY_ALIAS.get(s, s)


def tcore(s):
    return re.sub(r"[鄉鎮市區]$", "", norm(s))


def vcore(s):
    return re.sub(r"[村里]$", "", norm(s))


def split_vill(v):
    """一个单元格可能含顿号分隔的多个村里，或为原住民统计行。"""
    v = str(v).strip()
    if not v or "原住民" in v or "各里" in v:
        return []
    return [x.strip() for x in re.split(r"[、,，]", v) if x.strip()]


def cn2int(s):
    if s.isdigit():
        return int(s)
    if "十" in s:
        a, b = s.split("十", 1)
        return (CN2INT.get(a, 1) if a else 1) * 10 + (CN2INT.get(b, 0) if b else 0)
    return CN2INT.get(s, 0)


def district_parts(name):
    """选区名 -> ( countyKey, no, displayName )。"""
    s = re.sub(r"\s+", "", str(name).strip())
    m = re.match(r"^(.*?[縣市])第([0-9一二三四五六七八九十]+)選(?:舉)?區$", s)
    if m:
        ck = county_key(core_county(m.group(1)))
        return ck, cn2int(m.group(2)), s
    m = re.match(r"^(.*?[縣市])選(?:舉)?區$", s)
    if m:
        return county_key(core_county(m.group(1))), 0, s
    return county_key(core_county(s)), 0, s


def core_county(s):
    """归一成 county_key 能识别的写法（把 台 -> 臺）。"""
    return str(s).strip().replace("台", "臺")


def main():
    log_lines = []

    def log(msg):
        print(msg)
        log_lines.append(str(msg))

    # ---------- 1. 提取选区 -> [(town, vill)] ----------
    districts = defaultdict(set)
    src1, src2 = set(), set()
    for p in sorted(glob.glob(os.path.join(DATA_DIR, "1", "*.xlsx"))):
        if "_得票率" in p or "_整理" in p:
            continue
        wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
        if "各選區所含里別" not in wb.sheetnames:
            continue
        ws = wb["各選區所含里別"]
        for i, row in enumerate(ws.iter_rows(values_only=True)):
            if i == 0 or not row[0]:
                continue
            z = str(row[0]).strip()
            t = str(row[1]).strip() if len(row) > 1 and row[1] is not None else ""
            v = row[2] if len(row) > 2 else None
            for vv in split_vill(v):
                districts[z].add((t, vv))
            src1.add(z)
    for p in sorted(glob.glob(os.path.join(DATA_DIR, "第11屆*.xlsx"))):
        wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
        for sh in wb.sheetnames:
            for i, row in enumerate(wb[sh].iter_rows(values_only=True)):
                if i < 5:
                    continue
                t = row[1] if len(row) > 1 else None
                v = row[2] if len(row) > 2 else None
                if t is None or v is None:
                    continue
                t = str(t).strip()
                if not t or "總" in t or "計" in t:
                    continue
                for vv in split_vill(v):
                    districts[sh].add((t, vv))
            src2.add(sh)

    log(f"[选区] 整理版 {len(src1)} 区 + 原始版 {len(src2)} 区 -> 合并 {len(districts)} 区")
    log(f"[选区] 选区-村里记录合计 {sum(len(v) for v in districts.values())}")

    # ---------- 2. 底图村里索引 ----------
    # 复用绘图主管线 load_base_layers(level="village")：几何已做附图布局、
    # 远岛剪裁、军事用地併回、微孔清理，与 mapdata.js 乡镇/县市底图完全同源。
    from autodrawmap.basemap import load_base_layers
    from autodrawmap.spec import BaseMapSpec
    from autodrawmap.presets import BASEMAP_VERSIONS
    info = BASEMAP_VERSIONS["115"]
    cols = info["cols"]
    spec = BaseMapSpec(
        shp_path=info["path"], encoding=info["encoding"],
        col_county=cols[0], col_town=cols[1], col_village=cols[2],
        whole_taiwan_layout=True, village_alias=info.get("village_alias"))
    layers = load_base_layers(spec, level="village")
    gdf = layers.village_gdf.reset_index(drop=True)  # EPSG:3826，已附图布局
    log(f"[底图] load_base_layers(village) 要素 {len(gdf)}，CRS={gdf.crs}")
    base_index = defaultdict(list)  # (c,t,v) -> row idx
    for idx, r in gdf.iterrows():
        key = (ccore(r["COUNTYNAME"]), tcore(r["TOWNNAME"]), vcore(r["VILLNAME"]))
        base_index[key].append(idx)

    assigned = defaultdict(set)       # row idx -> set(选区名)
    town_zones = defaultdict(Counter)  # (c,t) -> 选区计数（用于新村里归属）
    unmatched = []
    for z, vlist in districts.items():
        ck, no, disp = district_parts(z)
        for t, v in vlist:
            c = ccore(core_county(ck))
            tc = tcore(t)
            idxs = list(base_index.get((c, tc, vcore(v)), []))
            if not idxs:
                for av in VILL_ALIAS.get(str(v).strip(), "").split("|"):
                    if av:
                        idxs += base_index.get((c, tc, vcore(av)), [])
            if not idxs:
                unmatched.append((z, c, t, v))
                continue
            for i in idxs:
                assigned[i].add(z)
                town_zones[(c, tc)][z] += 1

    log(f"[匹配] xlsx 村里未匹配底图 {len(unmatched)} 条（多为底图已整编消失的旧里名）")
    for x in unmatched:
        log(f"    未匹配: {x}")

    # ---------- 2b. 用户指定归属修正 ----------
    # ③ 村里改挂：把 (县市,乡镇,村里) 从原选区移到目标选区（如桃园民有里飞地）。
    reassign_log = []
    for (c, t, v), target_z in VILLAGE_REASSIGN.items():
        if target_z not in districts:
            log(f"[警告] 改挂目标选区不存在: {target_z}")
            continue
        for i in base_index.get((c, t, v), []):
            old = set(assigned.get(i, set()))
            for oz in old:
                if town_zones[(c, t)][oz] > 0:
                    town_zones[(c, t)][oz] -= 1
            assigned[i] = {target_z}
            town_zones[(c, t)][target_z] += 1
            reassign_log.append((c, t, v, ",".join(sorted(old)) or "(未归属)", target_z))
    log(f"[改挂] 村里改挂 {len(reassign_log)} 条")
    for x in reassign_log:
        log(f"    改挂: {x}")

    # ① VILLCODE 强制归属：特殊/无名图斑（新竹空军基地、台中/高雄军事基地）。
    code_index = {}
    for idx, r in gdf.iterrows():
        code_index[str(r["VILLCODE"]).strip()] = idx
    force_log = []
    for code, target_z in VILLCODE_FORCE.items():
        if target_z not in districts:
            log(f"[警告] 强制归属目标选区不存在: {target_z}")
            continue
        i = code_index.get(code)
        if i is None:
            log(f"[警告] 底图无此 VILLCODE: {code}")
            continue
        r = gdf.iloc[i]
        key = (ccore(r["COUNTYNAME"]), tcore(r["TOWNNAME"]))
        for oz in set(assigned.get(i, set())):
            if town_zones[key][oz] > 0:
                town_zones[key][oz] -= 1
        assigned[i] = {target_z}
        town_zones[key][target_z] += 1
        force_log.append((code, str(r["TOWNNAME"]), str(r["VILLNAME"]), target_z))
    log(f"[强制] VILLCODE 强制归属 {len(force_log)} 条")
    for x in force_log:
        log(f"    强制: {x}")

    # ---------- 3. 未覆盖底图村里归属到同乡镇多数选区 ----------
    fallback = []
    for idx, r in gdf.iterrows():
        if idx in assigned:
            continue
        vn = vcore(r["VILLNAME"])
        c = ccore(r["COUNTYNAME"])
        key = (c, tcore(r["TOWNNAME"]))
        cz = town_zones.get(key)
        if not cz:
            continue
        if not vn or vn.lower() == "nan":
            # 无名图斑：默认跳过（海域/远礁留白）；新北内部空地按临近选区归属。
            if not (NALESS_TO_NEAREST_TOWN and c == "新北市"):
                continue
        z = cz.most_common(1)[0][0]
        assigned[idx].add(z)
        fallback.append((idx, str(r["COUNTYNAME"]), str(r["TOWNNAME"]),
                         str(r["VILLNAME"]), z))

    log(f"[归属] 底图未覆盖村里按同乡镇多数选区归属 {len(fallback)} 条"
        f"（含新北内部空地）")
    for x in fallback:
        log(f"    归属: {x}")

    covered = len(assigned)
    log(f"[覆盖] 底图 {len(gdf)} 村里中 {covered} 已归入选区；"
        f"其余 {len(gdf) - covered} 为无名海域/远礁")

    # ---------- 4. 按选区 dissolve ----------
    zones_order = []
    for z in districts:
        if z not in zones_order:
            zones_order.append(z)
    # 加上仅靠 fallback 出现的选区（理论不会发生）
    for zs in assigned.values():
        for z in zs:
            if z not in zones_order:
                zones_order.append(z)

    geoms_by_zone = defaultdict(list)
    for idx, zs in assigned.items():
        geom = gdf.geometry.iloc[idx]
        if geom is None or geom.is_empty:
            continue
        for z in zs:
            geoms_by_zone[z].append(geom)

    def safe_union(geoms):
        polys = []
        for g in geoms:
            if g is None or g.is_empty:
                continue
            try:
                if not g.is_valid:
                    g = make_valid(g)
            except Exception:
                g = g.buffer(0)
            if g is None or g.is_empty:
                continue
            if g.geom_type == "Polygon":
                polys.append(g)
            elif hasattr(g, "geoms"):
                for p in g.geoms:
                    if p.geom_type == "Polygon":
                        polys.append(p)
                    elif hasattr(p, "geoms"):
                        polys.extend(q for q in p.geoms if q.geom_type == "Polygon")
        if not polys:
            return None
        try:
            return unary_union(polys)
        except Exception:
            try:
                return unary_union([p.buffer(0) for p in polys])
            except Exception:
                return None

    import geopandas as _gpd
    feats = []
    vill_map = {}
    for z in zones_order:
        ck, no, disp = district_parts(z)
        ug = safe_union(geoms_by_zone.get(z, []))
        if ug is None or ug.is_empty:
            log(f"[警告] 选区 {z} 无几何，跳过")
            continue
        # 几何在 EPSG:3826（米）：先 2m 保拓扑简化，再转回 EPSG:4326 输出，
        # 与 mapgeo 管线 _to_feature 的做法一致（含附图布局坐标）。
        try:
            simp = ug.simplify(2.0, preserve_topology=True)
            if simp is None or simp.is_empty:
                simp = ug
        except Exception:
            simp = ug
        wgs84 = _gpd.GeoSeries([simp], crs="EPSG:3826").to_crs("EPSG:4326").iloc[0]
        geom_json = json.loads(json.dumps(mapping(wgs84)))
        key = f"{ck}|{no}" if no else f"{ck}|0"
        feats.append({
            "type": "Feature",
            "properties": {
                "key": key, "name": disp, "county": ck,
                "no": no, "villCount": len(geoms_by_zone.get(z, [])),
            },
            "geometry": geom_json,
        })
        vill_map[key] = [[ccore(core_county(ck)), tcore(t), vcore(v)]
                         for t, v in sorted(districts.get(z, set()))]

    # ---------- 4b. 几何裁剪：自西向东直线切掉 src 北侧尖刺，划给 dst ----------
    if GEOM_CUTS:
        from shapely.geometry import shape as _shape, LineString as _LineString, Polygon as _Polygon
        import math as _math
        feat_by_key = {f["properties"]["key"]: f for f in feats}
        for cut in GEOM_CUTS:
            sk, dk_ = cut["src"], cut["dst"]
            if sk not in feat_by_key or dk_ not in feat_by_key:
                log(f"[警告] 几何裁剪跳过（选区不存在）: {sk} -> {dk_}")
                continue
            A, B = cut["A"], cut["B"]
            dx, dy = B[0] - A[0], B[1] - A[1]
            ln = _math.hypot(dx, dy)
            nx, ny = -dy / ln, dx / ln          # 行进方向左法向 = 北侧
            K = 5.0
            P1 = (A[0] - dx * K, A[1] - dy * K)
            P2 = (B[0] + dx * K, B[1] + dy * K)
            north_half = _Polygon([P1, P2,
                                   (P2[0] + nx * K, P2[1] + ny * K),
                                   (P1[0] + nx * K, P1[1] + ny * K)])
            gs = _shape(feat_by_key[sk]["geometry"])
            gd = _shape(feat_by_key[dk_]["geometry"])
            spike = gs.intersection(north_half)
            if spike.is_empty:
                log(f"[裁剪] {sk} 北侧无尖刺，跳过")
                continue
            new_src = gs.difference(north_half)
            new_dst = unary_union([gd, spike])
            feat_by_key[sk]["geometry"] = json.loads(json.dumps(mapping(new_src)))
            feat_by_key[dk_]["geometry"] = json.loads(json.dumps(mapping(new_dst)))
            log(f"[裁剪] {sk} 北侧尖刺 {spike.area:.8f}°² → {dk_}；"
                f"{sk} {gs.area:.8f}→{new_src.area:.8f}，"
                f"{dk_} {gd.area:.8f}→{new_dst.area:.8f}")

    log(f"[输出] 选区要素 {len(feats)} 个")

    # ---------- 5. 写出 ----------
    payload = {
        "version": "115",
        "election": "2020/2024 区域立法委员选举区（两届划分相同）",
        "source": "LegislationYuan/2024DistrictLegislator/data/*.xlsx + coast115_osm/out/115",
        "districts": feats,
    }
    os.makedirs(os.path.dirname(OUT_JS), exist_ok=True)
    with open(OUT_JS, "w", encoding="utf-8") as fh:
        fh.write("/* 自动生成，请勿手改；由 export_districts.py 产出 */\n")
        fh.write("window.DISTRICT_DATA = ")
        fh.write(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
        fh.write(";\n")
    with open(OUT_MAP, "w", encoding="utf-8") as fh:
        json.dump(vill_map, fh, ensure_ascii=False)

    mb = os.path.getsize(OUT_JS) / 1048576
    log(f"[写出] {OUT_JS} ({mb:.2f} MB)")
    log(f"[写出] {OUT_MAP}")
    with open(OUT_LOG, "w", encoding="utf-8") as fh:
        fh.write("\n".join(log_lines) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
