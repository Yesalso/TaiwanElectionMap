# -*- coding: utf-8 -*-
"""导出「2016 年第 9 屆區域立法委員選舉區」界线数据（五都改制後版，與 2012 第 8 屆同界線），供 webfill 前端填色使用。

数据来源（用户指定）：
  · 选区组成（村里层级）= LegislationYuan/2008Legislator-at-Large/Data/区域/p07_T1_*.xls
      每张工作表 = 一个 2008 第 7 届区域立委选区；行 5 起：
        「鄉(鎮、市、區)別」列有值、村里別空 = 乡镇合计行；
        「鄉(鎮、市、區)別」空、村里別有值 = 该乡镇下属村里（含多投开票所重复行）。
  · 选区名称 / 顺序 / 色票 = County/Legislative/Name_Color_Correspondence_73_2010.xlsx
      「選區彙總」73 列：序號、選舉區、顏色(HEX)、縣市、鄉鎮市區數、村里數、鄉鎮市區、備註。
      该表是 2010 五都改制后、与 2008 第 7 届相同的 73 个选区（只改名/重新编号：臺北縣→新北市、
      桃園縣→桃園市、臺中縣/市→臺中市、臺南縣/市→臺南市、高雄縣/市→高雄市）。
      其中「新北市第7選舉區」在鄉鎮市區彙總層為 0（板橋區村里分屬第 6/7 區，
      市區多數歸第 6），但村里層仍是獨立選區，本脚本按 2008 村里組成保留。

范围（用户明确）：
  · 只有 新竹縣、高雄市、屏東縣、臺南市（含原臺南縣/市）的选区与现行（2020/2024）
    webfill 不同 → 用 2008 xls 的乡镇/村里组成 + 115 底图重建几何。
      新竹縣：全縣 1 區（現行 2 區）
      屏東縣：3 區（現行 2 區）
      臺南市：原臺南縣 1/2/3 + 原臺南市 1/2 → 臺南市 1/2/5/3/4（現行 6 區）
      高雄市：原高雄縣 1/2/3/4 + 原高雄市 1/2/3/4/5 → 高雄市 1..9
              （三民區、前鎮區為村里層拆分：三民 41里→第5區 / 45里→第6區；
                前鎮 8里→第7區 / 51里→第9區，依 2008 xls 村里名對應 115 底圖）
  · 其余 19 個縣市 55 區：選區界線維持現行 webfill 幾何原樣，只依 2010 對照表
    更新/確認名稱與色票（名稱與現行相同，無實際改名；色票寫入 properties.color）。

底图 = SHP&JSON/coast115_osm/out/115/VILLAGE_NLSC_1150817_coastOSM_wgs84.shp
  （与 webfill 现有乡镇/县市底图、export_districts.py 同源；load_base_layers 全台布局）

输出（写到 data/）：
  districts_2016.js        window.DISTRICT_DATA_2016 = {version, election, source, districts:[Feature]}
     properties: {key, name, county, no, color, villCount}
  district_villages_2016.json {选区key: [[countyCore, townCore, villCore], ...]}
  logs_export_districts_2016.txt

执行（系统 Python 3.13，含 xlrd/openpyxl/geopandas）：
    "C:/Users/Windows/AppData/Local/Programs/Python/Python313/python.exe" export_districts_2016.py
    之后重跑 export_district_pixels.py（PNG 像素底图）与 precompute_labels.py（地名版式）。
"""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import sys
import unicodedata
from collections import Counter, defaultdict

import openpyxl
import xlrd
from shapely.geometry import mapping
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
AUTO_ROOT = os.path.dirname(HERE)
repo = os.path.dirname(AUTO_ROOT)  # D:\Windows\TaiwanElection

DATA_2008 = os.path.join(repo, "LegislationYuan", "2008Legislator-at-Large", "Data", "区域")
XLSX_2010 = os.path.join(repo, "County", "Legislative", "Name_Color_Correspondence_73_2010.xlsx")
SHP = os.path.join(repo, "SHP&JSON", "coast115_osm", "out", "115",
                   "VILLAGE_NLSC_1150817_coastOSM_wgs84.shp")
DATA_DIR = os.path.join(HERE, "data")
BASE_JS = os.path.join(DATA_DIR, "districts.js")            # 2019（现行）版，未变更县市几何来源
BASE_MAP = os.path.join(DATA_DIR, "district_villages.json")
OUT_JS = os.path.join(DATA_DIR, "districts_2016.js")        # window.DISTRICT_DATA_2016
OUT_MAP = os.path.join(DATA_DIR, "district_villages_2016.json")
OUT_LOG = os.path.join(HERE, "logs_export_districts_2016.txt")
BAK_DIR = os.path.join(DATA_DIR, "_bak_before_2008")

sys.path.insert(0, AUTO_ROOT)

# 2008 旧县市名 -> 现行县市名（2020/2024 webfill 与 2010 對照表用名）
OLD_COUNTY_TO_NEW = {
    "臺北縣": "新北市", "桃園縣": "桃園市",
    "臺中縣": "臺中市", "臺中市": "臺中市",
    "臺南縣": "臺南市", "臺南市": "臺南市",
    "高雄縣": "高雄市", "高雄市": "高雄市",
}
# 与现行不同、必须按 2008 重建的县市（用户指定）
CHANGED_COUNTIES = ("新竹縣", "屏東縣", "臺南市", "高雄市")

# 2008 (旧县市, 选区号; 单一选区号=0) -> 2010 對照表 (县市, 选区号)
# 未列出的县市：维持现行几何，只按 2010 對照表取名/色票。
OLD_TO_NEW_DISTRICT = {
    ("新竹縣", 0): ("新竹縣", 0),
    ("屏東縣", 1): ("屏東縣", 1),
    ("屏東縣", 2): ("屏東縣", 2),
    ("屏東縣", 3): ("屏東縣", 3),
    ("臺南縣", 1): ("臺南市", 1),
    ("臺南縣", 2): ("臺南市", 2),
    ("臺南縣", 3): ("臺南市", 5),
    ("臺南市", 1): ("臺南市", 3),
    ("臺南市", 2): ("臺南市", 4),
    ("高雄縣", 1): ("高雄市", 1),
    ("高雄縣", 2): ("高雄市", 2),
    ("高雄縣", 3): ("高雄市", 4),
    ("高雄縣", 4): ("高雄市", 8),
    ("高雄市", 1): ("高雄市", 3),
    ("高雄市", 2): ("高雄市", 5),
    ("高雄市", 3): ("高雄市", 6),
    ("高雄市", 4): ("高雄市", 7),
    ("高雄市", 5): ("高雄市", 9),
}
# 2008 舊高雄市「三民區」「前鎮區」為村里層拆分：直接讀 2008 xls 各區村里集合
SPLIT_TOWN_RULES = {
    # 115 townCore -> {2008 (county,no): target (newCounty,newNo)}
    "三民": {("高雄市", 2): ("高雄市", 5), ("高雄市", 3): ("高雄市", 6)},
    "前鎮": {("高雄市", 4): ("高雄市", 7), ("高雄市", 5): ("高雄市", 9)},
}
# 2008 高雄縣「三民鄉」= 現行那瑪夏區（去後綴會與高雄市三民區撞名，先改名）
TOWN_RENAME_2008 = {("高雄縣", "三民"): "那瑪夏"}
# 常見異體字/新舊里名收斂（比對用）
NORM_MAP = str.maketrans({
    "臺": "台", "裡": "里", "褔": "福", "峯": "峰",
    "舘": "館", "脚": "腳", "濓": "濂", "曹": "槽", "磘": "窯", "獇": "羌",
    "廍": "部", "𥕢": "槽", "欍": "瓊",
})


def norm(s):
    if s is None:
        return ""
    s = str(s).strip()
    if s.lower() == "nan":
        return ""
    s = unicodedata.normalize("NFKC", s).replace("\u3000", " ")
    s = "".join(c for c in s if unicodedata.category(c)[0] != "M")
    s = re.sub(r"[\u200B-\u200F\uFEFF]", "", s)
    s = s.replace("[", "").replace("]", "").replace("霧臺", "霧台")
    return s.translate(NORM_MAP).strip()


def tcore(s):
    return re.sub(r"[鄉鎮市區]$", "", re.sub(r"\s+", "", norm(s)))


def vcore(s):
    return re.sub(r"[村里]$", "", re.sub(r"\s+", "", norm(s)))


# ---------------- 1. 2010 對照表 ----------------
def parse_2010_xlsx():
    wb = openpyxl.load_workbook(XLSX_2010, data_only=True)
    ws = wb["選區彙總"]
    rows = []
    for i, row in enumerate(ws.iter_rows(values_only=True)):
        if i == 0:
            continue
        seq, name, color, county, ntown, nvill, towns, note = row[:8]
        name = str(name).strip()
        m = re.search(r"第(\d+)選舉區$", name)
        no = int(m.group(1)) if m else 0
        key = f"{county}|{no}" if no else f"{county}|0"
        rows.append({
            "seq": int(seq), "key": key, "name": name, "color": str(color).strip().upper(),
            "county": str(county).strip(), "no": no,
            "towns_txt": str(towns or ""),
        })
    # 明細（乡镇层级，仅用来核对多数归属）
    detail = {}
    ws2 = wb["鄉鎮市區明細"]
    for i, row in enumerate(ws2.iter_rows(values_only=True)):
        if i == 0:
            continue
        town, county, dno, dname, nv, split, split_txt, basis = row[:8]
        detail[(str(county).strip(), tcore(town))] = str(dname).strip()
    return rows, detail


# ---------------- 2. 2008 區域 xls ----------------
def parse_2008_xls():
    """回傳 {(舊縣市, 選區號): {towns:set, vills:set[(townCore, villCore)], n_towns, n_vills}}"""
    out = {}
    for path in sorted(glob.glob(os.path.join(DATA_2008, "p07_T1_*.xls"))):
        wb = xlrd.open_workbook(path)
        for sh in wb.sheets():
            # 保留原标題的「臺」（不經 norm 的臺→台），縣市名與 2010 對照表一致
            title = unicodedata.normalize("NFKC", str(sh.cell_value(0, 0)))
            title = re.sub(r"\s+", " ", title.replace("\u3000", " ")).strip()
            body = (title.replace("第7屆立法委員區域選舉", "")
                    .replace("候選人在各投開票所得票數一覽表", "").strip())
            m = re.match(r"^(.*?)(?:第(\d+)選舉區)?$", body)
            county = m.group(1)
            no = int(m.group(2)) if m.group(2) else 0
            towns, vills, cur = set(), set(), None
            for r in range(5, sh.nrows):
                row = sh.row_values(r)
                if len(row) < 2:
                    continue
                c0, c1 = norm(row[0]), norm(row[1])
                if not c0 and not c1:
                    continue
                if "總" in c0 and "計" in c0:
                    continue
                if c0 and not c1:
                    cur = tcore(c0)
                    towns.add(cur)
                elif c1 and cur:
                    vills.add((cur, vcore(c1)))
            out[(county, no)] = {
                "title": title, "towns": towns, "vills": vills,
                "file": os.path.basename(path), "sheet": sh.name,
            }
    return out


def safe_union(geoms):
    polys = []
    for g in geoms:
        if g is None or g.is_empty:
            continue
        try:
            if not g.is_valid:
                from shapely import make_valid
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
        return unary_union([p.buffer(0) for p in polys])


def main():
    log_lines = []

    def log(msg):
        print(msg)
        log_lines.append(str(msg))

    os.makedirs(BAK_DIR, exist_ok=True)
    for fn in ("districts.js", "district_villages.json", "district_pixels.js", "label_layouts.js"):
        src = os.path.join(DATA_DIR, fn)
        dst = os.path.join(BAK_DIR, fn)
        if os.path.exists(src) and not os.path.exists(dst):
            shutil.copy2(src, dst)
            log(f"[备份] 现行 {fn} -> {os.path.relpath(dst, HERE)}")

    # 2019（现行）版 districts.js：未变更县市几何原样沿用（写 2008 版前先备份的存在性检查）
    txt = open(BASE_JS, encoding="utf-8").read()
    old_dd = json.loads(txt[txt.index("=") + 1:].strip().rstrip(";"))
    old_by_key = {f["properties"]["key"]: f for f in old_dd["districts"]}
    old_vills = json.load(open(BASE_MAP, encoding="utf-8"))
    log(f"[2019基準] districts.js 要素 {len(old_dd['districts'])}，district_villages {len(old_vills)} 区")

    xl_rows, xl_detail = parse_2010_xlsx()
    xl_by_key = {r["key"]: r for r in xl_rows}
    log(f"[2010對照表] 選區 {len(xl_rows)}：{xl_rows[0]['name']} … {xl_rows[-1]['name']}")

    d2008 = parse_2008_xls()
    log(f"[2008區域xls（來源村里）] 選區 {len(d2008)} 個")

    # 核对 2008 -> 2010 映射覆盖
    for old_k, new_k in OLD_TO_NEW_DISTRICT.items():
        if old_k not in d2008:
            log(f"[警告] 2008 xls 缺選區 {old_k}")
        nk = f"{new_k[0]}|{new_k[1]}" if new_k[1] else f"{new_k[0]}|0"
        if nk not in xl_by_key:
            log(f"[警告] 2010 對照表缺選區 {new_k}")

    # ---------------- 3. 115 底圖 ----------------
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
    gdf = layers.village_gdf.reset_index(drop=True)
    log(f"[底圖] load_base_layers(village) 要素 {len(gdf)}，CRS={gdf.crs}")

    # 2008 各縣市 town -> target key 表（用於變更縣市）
    # 以及 2008 高雄市三民/前鎮 村里集合
    town_to_key = {c: {} for c in CHANGED_COUNTIES}
    split_vills = {t: {} for t in SPLIT_TOWN_RULES}
    for old_k, new_k in OLD_TO_NEW_DISTRICT.items():
        d = d2008[old_k]
        new_county, new_no = new_k
        new_key = f"{new_county}|{new_no}" if new_no else f"{new_county}|0"
        old_county, old_no = old_k
        for t in d["towns"]:
            t_norm = TOWN_RENAME_2008.get((old_county, t), t)
            if new_county == "高雄市" and t_norm in SPLIT_TOWN_RULES:
                # 村里層拆分：這裡先記下 2008 (county,no) -> target key 及村里集合
                split_vills[t_norm][(old_county, old_no)] = (
                    new_key, {v for (tt, v) in d["vills"] if tt == t})
                continue
            prev = town_to_key[new_county].get(t_norm)
            if prev is not None and prev != new_key:
                raise RuntimeError(f"乡镇归属冲突: {new_county} {t_norm}: {prev} vs {new_key}")
            town_to_key[new_county][t_norm] = new_key

    # 逐村里归属（仅变更县市）
    assigned = {}  # gdf idx -> new_key
    for idx, r in gdf.iterrows():
        county = str(r["COUNTYNAME"]).strip()
        if county not in CHANGED_COUNTIES:
            continue
        t = tcore(r["TOWNNAME"])
        v = vcore(r["VILLNAME"])
        if county == "高雄市" and t in SPLIT_TOWN_RULES:
            hit = None
            for src_k, (target, vset) in split_vills[t].items():
                if v and v in vset:
                    hit = target
                    break
            if hit is None:
                # 新里/更名里不在 2008 名單：由村里數較多的一側收留（三民→第6、前鎮→第9）
                majority = max(split_vills[t].items(), key=lambda kv: len(kv[1][1]))[1][0]
                hit = majority
                log(f"[村里未對上2008] {county} {t} {r['VILLNAME']!r} -> 收留 {hit}")
            assigned[idx] = hit
        else:
            key = town_to_key[county].get(t)
            if key is None:
                raise RuntimeError(f"乡镇未对应 2008 选区: {county} {r['TOWNNAME']} (idx {idx})")
            assigned[idx] = key

    # 统计（villCount 与现行口径一致：只计有村里名的 115 图斑，无村里名海棚/港区不计）
    cnt_115 = Counter(assigned.values())
    named_cnt = Counter(k for idx, k in assigned.items() if norm(gdf.iloc[idx]["VILLNAME"]))
    log("[重建县市] 115 底图村里数按 2016 選區（含无名图斑 / 有村里名）：")
    order_idx = {r["key"]: i for i, r in enumerate(xl_rows)}
    for k in sorted(cnt_115, key=lambda x: order_idx.get(x, 999)):
        log(f"    {k} {xl_by_key[k]['name'] if k in xl_by_key else '?'}: "
            f"{cnt_115[k]} / {named_cnt[k]}")

    # ---------------- 4. 变更县市 dissolve ----------------
    geoms_by_key = defaultdict(list)
    for idx, key in assigned.items():
        g = gdf.geometry.iloc[idx]
        if g is not None and not g.is_empty:
            geoms_by_key[key].append(g)

    import geopandas as gpd
    new_feats = {}
    for key, geoms in geoms_by_key.items():
        ug = safe_union(geoms)
        if ug is None or ug.is_empty:
            log(f"[警告] {key} 无几何")
            continue
        try:
            simp = ug.simplify(2.0, preserve_topology=True)
            if simp is None or simp.is_empty:
                simp = ug
        except Exception:
            simp = ug
        wgs84 = gpd.GeoSeries([simp], crs="EPSG:3826").to_crs("EPSG:4326").iloc[0]
        if not wgs84.is_valid:
            # 个别小岛礁经 2m 简化 + 投影后环退化（Too few points）：buffer(0) 重建有效几何
            fixed = wgs84.buffer(0)
            if not fixed.is_empty:
                log(f"    [几何修复] {key}: 4326 无效 → buffer(0)（{wgs84.geom_type}→{fixed.geom_type}）")
                wgs84 = fixed
        new_feats[key] = json.loads(json.dumps(mapping(wgs84)))
        # 面积核对（km²）
        log(f"    [dissolve] {key}: {len(geoms)} 村里, 3826 面积 {ug.area/1e6:.4f} km²")

    # ---------------- 5. 组装 73 区（按 2010 對照表顺序） ----------------
    feats = []
    vill_map = {}
    for row in xl_rows:
        key, name, county, no, color = (row["key"], row["name"], row["county"],
                                        row["no"], row["color"])
        if county in CHANGED_COUNTIES:
            if key not in new_feats:
                raise RuntimeError(f"变更县市缺几何: {key} {name}")
            geom = new_feats[key]
            villCount = named_cnt.get(key, 0)
            feats.append({
                "type": "Feature",
                "properties": {"key": key, "name": name, "county": county,
                               "no": no, "color": color, "villCount": villCount},
                "geometry": geom,
            })
        else:
            old = old_by_key.get(key)
            if old is None:
                raise RuntimeError(f"现行 districts.js 缺少未变更选区 {key} {name}")
            op = old["properties"]
            if op.get("name") != name:
                log(f"[改名] {key}: {op.get('name')} -> {name}")
            feats.append({
                "type": "Feature",
                "properties": {"key": key, "name": name, "county": county,
                               "no": no, "color": color,
                               "villCount": op.get("villCount", 0)},
                "geometry": old["geometry"],
            })

    # district_villages.json：变更县市按本次 115 归属生成；其余沿用现行
    ordered_keys = [r["key"] for r in xl_rows]
    for key in ordered_keys:
        county = xl_by_key[key]["county"]
        if county in CHANGED_COUNTIES:
            rows = []
            for idx, k in assigned.items():
                if k != key:
                    continue
                r = gdf.iloc[idx]
                vn = norm(r["VILLNAME"])
                if not vn:
                    continue
                rows.append([norm(r["COUNTYNAME"]), tcore(r["TOWNNAME"]), vcore(r["VILLNAME"])])
            vill_map[key] = rows
        else:
            vill_map[key] = old_vills.get(key, [])

    # 核对 2010 明細（乡镇多数选区）与结果一致
    check_bad = []
    for (c, t), dname in xl_detail.items():
        # 收集该乡镇在本次结果中的村里数分布
        dist = Counter()
        for key, rows in vill_map.items():
            for (cc, tt, vv) in rows:
                if cc.replace("台", "臺") == c and tt == t:
                    dist[xl_by_key[key]["name"]] += 1
        if not dist:
            continue
        maj = dist.most_common(1)[0][0]
        if maj != dname:
            check_bad.append((c, t, dname, maj, dict(dist)))
    if check_bad:
        log(f"[核对] 與 2010 明細「乡镇多数选区」不一致 {len(check_bad)} 筆：")
        for x in check_bad[:20]:
            log(f"    {x}")
    else:
        log("[核对] 全部 368 鄉鎮市區的村里多數歸屬與 2010 對照表明細一致")

    # 写出 districts.js
    payload = {
        "version": "115",
        "era": "2016",
        "election": "2016 第9屆區域立法委員選舉區（73 區；五都改制後名稱/順序，與 2012 第8屆同界線，名稱/色票採 2010 五都改制對照表）",
        "source": ("LegislationYuan/2008Legislator-at-Large/Data/区域/p07_T1_*.xls + "
                   "County/Legislative/Name_Color_Correspondence_73_2010.xlsx + "
                   "SHP&JSON/coast115_osm/out/115"),
        "districts": feats,
    }
    with open(OUT_JS, "w", encoding="utf-8") as fh:
        fh.write("/* 自动生成，请勿手改；由 export_districts_2016.py 产出（2016 第9屆選區） */\n")
        fh.write("window.DISTRICT_DATA_2016 = ")
        fh.write(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
        fh.write(";\n")
    with open(OUT_MAP, "w", encoding="utf-8") as fh:
        json.dump(vill_map, fh, ensure_ascii=False)

    mb = os.path.getsize(OUT_JS) / 1048576
    log(f"[写出] {OUT_JS} ({mb:.2f} MB, {len(feats)} 区)")
    log(f"[写出] {OUT_MAP} ({len(vill_map)} 区)")
    with open(OUT_LOG, "w", encoding="utf-8") as fh:
        fh.write("\n".join(log_lines) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
