#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
VILLAGE_NLSC_1150817 村里界 — 縣市交界縫隙修復
=============================================
問題
----
新版相對舊版（完整無縫的原始版）在彰化、雲林、臺中三縣被裁切，
沿縣市交界留下兩類缺陷：
  (A) 內陸細縫 —— 寬度多在 0.5 ~ 13 m，總長十餘公里，成因是邊界線
      輕微錯位；破壞「村里界必須無縫鋪滿」的拓撲前提。
  (B) 河口／海岸缺口 —— 大肚溪口、濁水溪口處兩縣各被削去一塊，
      形成朝海開口的楔形空隙。
  (C) 開放海岸的大片潮間帶被整體裁掉（約 190 km²）—— 依需求不處理。

修復策略
--------
1) 以舊版為權威參考 R，新版為 S，空白區 void = ∪R − ∪S。
2) 只對「細縫型」空白區回填：以 2A/P（等效厚度）判定，≤ --max-width
   者視為細縫，整塊按 R 的所屬歸還給對應村里。寬厚的海岸裁切块不動。
3) --bridge 指定的跨縣村里對（例如大肚溪口兩村），用 R 的幾何把兩者
   之間的楔形空隙切開、各歸其位，使兩村重新共邊；楔形外側不屬於
   任一方的海域仍留空，因此不會恢復整片潮間帶。
4) 未變動的村里一概不動，其餘 19 縣市保持與原件逐位一致。

用法
----
python repair_village.py --src <新版.shp> --ref <舊版.shp> --out <目錄> \
        [--max-width 60] [--bridge 10007050008 66000250006] ...
"""
import argparse, os, shutil
import shapefile
from shapely.geometry import shape, Polygon, MultiPolygon
from shapely.ops import unary_union, transform
from pyproj import Transformer

EPSG_TARGET = 3826  # TWD97 / TM2 zone 121


# ---------------- I/O ----------------
def load(path, src_epsg=None):
    r = shapefile.Reader(path, encoding='utf-8')
    fields = r.fields[1:]
    recs = []
    for sr in r.iterShapeRecords():
        d = sr.record.as_dict()
        d['geom'] = shape(sr.shape.__geo_interface__)
        recs.append(d)
    if src_epsg and src_epsg != EPSG_TARGET:
        tr = Transformer.from_crs(src_epsg, EPSG_TARGET, always_xy=True)
        for d in recs:
            d['geom'] = transform(tr.transform, d['geom'])
    return recs, fields


def _rings(g):
    """轉為 shapefile 的 ring 串：外環順時針、內環逆時針。"""
    from shapely.geometry.polygon import orient
    from shapely.geometry import GeometryCollection
    if g.geom_type == 'GeometryCollection':
        g = unary_union([x for x in g.geoms if x.geom_type in ('Polygon', 'MultiPolygon')])
    if g.is_empty:
        return []
    polys = list(g.geoms) if g.geom_type == 'MultiPolygon' else [g]
    rings = []
    for p in polys:
        if p.is_empty or p.geom_type != 'Polygon':
            continue
        p = orient(p, sign=-1.0)
        rings.append([tuple(map(float, c)) for c in p.exterior.coords])
        for i in p.interiors:
            rings.append([tuple(map(float, c)) for c in i.coords])
    return rings


def drop_micro_holes(g, min_area=0.05):
    """移除面積小於 min_area 的內環（聯集運算殘留的數值毛邊）。"""
    from shapely.geometry import Polygon as _Poly
    polys = list(g.geoms) if g.geom_type == 'MultiPolygon' else [g]
    out = []
    for p in polys:
        if p.geom_type != 'Polygon':
            continue
        keep = [r for r in p.interiors if _Poly(r).area >= min_area]
        out.append(_Poly(p.exterior, keep))
    return unary_union(out) if len(out) > 1 else (out[0] if out else g)


def write_shp(path, recs, fields, prj=None):
    w = shapefile.Writer(path, shapeType=shapefile.POLYGON, encoding='utf-8')
    for f in fields:
        w.field(f[0], f[1], f[2], f[3])
    names = [f[0] for f in fields]
    for d in recs:
        parts = _rings(d['geom'])
        if not parts:
            continue
        w.poly(parts)
        w.record(*[d.get(n, '') for n in names])
    w.close()
    if prj and os.path.exists(prj):
        shutil.copyfile(prj, path[:-4] + '.prj')
    with open(path[:-4] + '.cpg', 'w', encoding='ascii') as fh:
        fh.write('UTF-8')


# ---------------- 拓撲度量 ----------------
def thickness(g):
    """等效厚度 2A/P，用來區分細縫與大塊。"""
    if g.length == 0:
        return 0.0
    return 2.0 * g.area / g.length


def components(g):
    if g.is_empty:
        return []
    return list(g.geoms) if g.geom_type.startswith('Multi') else [g]


def border_profile(la, lb, ga, gb, step=20.0):
    """沿參考界線取樣，回傳兩縣間距序列。"""
    L = la.length
    if L == 0:
        return []
    n = max(int(L / step), 2)
    pts = [la.interpolate(i * L / (n - 1)) for i in range(n)]
    return [p.distance(ga) + p.distance(gb) for p in pts], L, n


def shared_border_line(gA, gB):
    """兩縣在參考版中的共用界線。"""
    inter = gA.boundary.intersection(gB)
    if inter.is_empty:
        inter = gA.boundary.intersection(gB.buffer(0.5))
    return inter


# ---------------- 主流程 ----------------
def build_void(recs_s, recs_r):
    us = unary_union([d['geom'] for d in recs_s])
    ur = unary_union([d['geom'] for d in recs_r])
    return ur.difference(us), us, ur


def repair(src, ref, out_dir, max_width=60.0, bridges=(), keep_deleted=False,
           bridge_width=2000.0, suffix='_fixed', iterations=3):
    from shapely.strtree import STRtree
    from collections import defaultdict

    recs_s, fields = load(src)
    recs_r, _ = load(ref, src_epsg=4326)
    S = {d['VILLCODE']: d for d in recs_s}
    R = {d['VILLCODE']: d for d in recs_r}

    us = unary_union([d['geom'] for d in recs_s])
    ur = unary_union([d['geom'] for d in recs_r])
    void0 = ur.difference(us)
    comps = components(void0)
    thin, thick = [], []
    for c in comps:
        (thin if thickness(c) <= max_width else thick).append(c)
    print(f'[1] 空白區 {void0.area/1e6:.3f} km² / {len(comps)} 塊'
          f'（細縫 {len(thin)} 塊 {sum(c.area for c in thin)/1e4:.2f} ha；'
          f'寬厚海岸塊 {len(thick)} 塊 {sum(c.area for c in thick)/1e6:.3f} km²）')

    # 參考版村里的空間索引
    codes = list(R)
    tree = STRtree([R[c]['geom'] for c in codes])
    patches = defaultdict(list)

    def assign(region, tag):
        n = 0; area = 0.0
        for gi in tree.query(region):
            code = codes[gi]
            p = region.intersection(R[code]['geom'])
            if not p.is_empty and p.area > 0.01:
                patches[code].append(p); n += 1; area += p.area
        print(f'    {tag}：回填 {n} 個村里 / {area/1e4:.3f} ha')
        return area

    # ---- 2) 定向接壤（指定村里對之間的河口楔形空隙）----
    cur = us
    if bridges:
        bfill = []
        for c1, c2 in bridges:
            if c1 not in S or c2 not in S or c1 not in R or c2 not in R:
                print(f'    ! 跳過 ({c1},{c2})：代碼不存在'); continue
            line = R[c1]['geom'].boundary.intersection(R[c2]['geom'].buffer(0.5))
            if line.is_empty:
                print(f'    ! {c1}↔{c2} 在參考版中不相鄰'); continue
            P = void0.intersection(line.buffer(bridge_width))
            if P.is_empty:
                print(f'    ! {c1}↔{c2} 之間查無空隙'); continue
            bfill.append(P)
            print(f'[2] 定向接壤 {c1}({R[c1]["VILLNAME"] or "-"}) ↔ '
                  f'{c2}({R[c2]["VILLNAME"] or "-"})：帶寬 ±{bridge_width:.0f} m')
        if bfill:
            assign(unary_union(bfill), '定向接壤')
            cur = unary_union([cur] + bfill)

    # ---- 3) 細縫迭代回填（含接壤後新露出的細縫）----
    for it in range(iterations):
        v = ur.difference(cur)
        rr = [c for c in components(v) if thickness(c) <= max_width]
        if not rr:
            break
        f = unary_union(rr)
        print(f'[3.{it+1}] 細縫 {len(rr)} 塊 / {f.area/1e4:.3f} ha')
        assign(f, f'細縫第{it+1}輪')
        cur = unary_union([cur, f])

    # ---- 4) 套用到村里 ----
    out = []
    touched = 0
    for d in recs_s:
        c = d['VILLCODE']
        g = d['geom']
        ps = [x for x in patches.get(c, []) if not x.is_empty]
        if ps:
            g = unary_union([g] + ps); touched += 1
        nd = dict(d); nd['geom'] = drop_micro_holes(g) if ps else g
        out.append(nd)
    if keep_deleted:
        miss = [c for c in codes if c not in S]
        print(f'[4] 回復被刪除村里 {len(miss)} 個 / '
              f'{sum(R[c]["geom"].area for c in miss)/1e4:.1f} ha')
        out += [dict(R[c]) for c in miss]

    print(f'[5] 動到的村里 {touched} 個（輸出圖元 {len(out)}）')
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, os.path.basename(src)[:-4] + suffix + '.shp')
    write_shp(dst, out, fields, prj=src[:-4] + '.prj')
    print(f'[6] 輸出 {dst}')
    return dst, out


def verify(recs, label, counties_of_interest=None, ref_counties=None):
    from shapely.strtree import STRtree
    from shapely.geometry import Polygon as _P
    nat = unary_union([d['geom'] for d in recs])
    _all = list(nat.geoms) if nat.geom_type.startswith('Multi') else [nat]
    polys = [x for x in _all if x.geom_type == 'Polygon']
    holes = [Polygon(r) for p in polys for r in p.interiors]
    geoms = [d['geom'] for d in recs]
    tree = STRtree(geoms)
    ov = 0.0
    for i, g in enumerate(geoms):
        for j in tree.query(g):
            if j > i and g.intersects(geoms[j]):
                ov += g.intersection(geoms[j]).area
    print(f'\n=== 拓撲檢核 · {label} ===')
    print(f'  圖元 {len(recs)}   面積和 {sum(g.area for g in geoms)/1e6:.3f} km²   '
          f'聯集 {nat.area/1e6:.3f} km²')
    print(f'  封閉縫隙(孔洞) {len(holes)} 個 / {sum(h.area for h in holes)/1e4:.2f} ha')
    print(f'  重疊 {ov:.2f} m²')
    if counties_of_interest:
        cu = {}
        for d in recs:
            cu.setdefault(d['COUNTYNAME'], []).append(d['geom'])
        cu = {k: unary_union(v) for k, v in cu.items()}
        for a, b in counties_of_interest:
            if a not in cu or b not in cu:
                continue
            la = ref_counties[a].boundary.intersection(ref_counties[b].buffer(1))
            lines = list(la.geoms) if la.geom_type == 'MultiLineString' else [la]
            w = []
            for l in lines:
                if l.geom_type != 'LineString' or l.length == 0:
                    continue
                n = max(int(l.length / 20), 2)
                for i in range(n):
                    p = l.interpolate(i * l.length / (n - 1))
                    w.append(p.distance(cu[a]) + p.distance(cu[b]))
            if w:
                w.sort()
                bad = sum(1 for x in w if x > 1.0)
                print(f'  {a}-{b}: 採樣 {len(w)}，縫隙>1m {100*bad/len(w):.2f}%，'
                      f'中位 {w[len(w)//2]:.2f} m，最大 {w[-1]:.0f} m')
    return holes, ov


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--ref', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--max-width', type=float, default=60.0)
    ap.add_argument('--bridge-width', type=float, default=2000.0)
    ap.add_argument('--suffix', default='_fixed')
    ap.add_argument('--iterations', type=int, default=3)
    ap.add_argument('--bridge', nargs=2, action='append', default=[])
    ap.add_argument('--keep-deleted', action='store_true')
    a = ap.parse_args()

    recs_s, _ = load(a.src)
    recs_r, _ = load(a.ref, src_epsg=4326)
    def cu_of(rs):
        d = {}
        for r in rs:
            d.setdefault(r['COUNTYNAME'], []).append(r['geom'])
        return {k: unary_union(v) for k, v in d.items()}
    pairs = [('彰化縣', '雲林縣'), ('彰化縣', '南投縣'), ('彰化縣', '臺中市')]
    verify(recs_s, '修復前', pairs, cu_of(recs_r))
    dst, out = repair(a.src, a.ref, a.out, a.max_width, a.bridge, a.keep_deleted,
                      a.bridge_width, a.suffix, a.iterations)
    verify(out, '修復後', pairs, cu_of(recs_r))
