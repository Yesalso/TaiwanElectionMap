# -*- coding: utf-8 -*-
"""AutoDrawMap 本地网页服务。

用法::

    cd D:\\Windows\\TaiwanElection\\AutoDrawMap
    python -m autodrawmap serve

启动后打开 http://127.0.0.1:8766/ ，网页点击「确认并生成地图」会调用
POST /api/generate 直接执行 draw_map()，生成的 PNG 固定写入
AutoDrawMap/output/，并通过 /output/<文件名> 在网页中预览。

网页交互地图数据来自 GET /api/mapgeo?version=<版本>，返回 WGS84 的
乡镇与县市轮廓 GeoJSON（按版本缓存），前端投影为像素坐标后绘制 SVG。
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import sys
import threading
import time
import traceback
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Optional

from .pipeline import draw_map
from .presets import BASEMAP_VERSIONS, ERA_PRESETS
from .spec import spec_from_dict

PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))
AUTO_ROOT = os.path.dirname(PACKAGE_DIR)          # ...\AutoDrawMap
WEB_DIR = os.path.join(AUTO_ROOT, "web")
OUTPUT_DIR = os.path.join(AUTO_ROOT, "output")
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8766

# 乡镇清单缓存：version -> {county: [town, ...]}
_TOWN_CACHE: dict = {}
_TOWN_CACHE_LOCK = threading.Lock()
# 地图 GeoJSON（乡镇 + 县市轮廓，供网页交互地图）：version -> {"towns": [...], "counties": [...], "county_geoms": {...}}
_MAPGEO_CACHE: dict = {}
_MAPGEO_CACHE_LOCK = threading.Lock()
# 合并县市外轮廓缓存：version|county1,county2... -> GeoJSON geometry
_MERGED_CACHE: dict = {}
_MERGED_CACHE_LOCK = threading.Lock()


def _town_list_for_version(version: str) -> dict:
    """读取底图，返回 {县市: [乡镇名, ...]}（按版本缓存，县市名保持原始写法）。"""
    info = BASEMAP_VERSIONS[version]
    with _TOWN_CACHE_LOCK:
        cached = _TOWN_CACHE.get(version)
    if cached is not None:
        return cached
    from collections import defaultdict
    from .basemap import read_basemap_file
    from .names import county_key

    b = {"shp_path": info["path"], "encoding": info["encoding"]}
    if len(info["cols"]) == 3:
        b["col_county"], b["col_town"], b["col_village"] = info["cols"]
    from .spec import BaseMapSpec
    spec = BaseMapSpec(**b)
    gdf = read_basemap_file(spec)
    cc, tc = info["cols"][0], info["cols"][1]
    groups = defaultdict(set)
    for county, town in zip(gdf[cc].tolist(), gdf[tc].tolist()):
        county_s = str(county).strip() if county is not None else ""
        town_s = str(town).strip() if town is not None else ""
        if not county_s or not town_s or town_s.lower() in ("nan", "none", "null"):
            continue
        if county_s.lower() in ("nan", "none", "null"):
            continue
        groups[county_key(county_s)].add(town_s)
    # 清单按原始乡镇名显示（勾选后条目「县市|原始乡镇名」；
    # 引擎匹配时两侧都会做县市归一/乡镇去后缀，不受影响）
    result = {}
    for c, towns in groups.items():
        names = sorted({t for t in towns if t and "(海)" not in t})
        result[c] = names
    with _TOWN_CACHE_LOCK:
        _TOWN_CACHE[version] = result
    return result


def _mapgeo_for_version(version: str) -> dict:
    """乡镇与县市轮廓 GeoJSON（WGS84，供网页交互地图）：dissolve + 简化 + 缓存。

    直接复用绘图主管线的 load_base_layers()：
      - town_gdf   = 村里按「县市 + 乡镇」dissolve 并做回针/微孔清理
      - county_gdf = 村里按「县市」dissolve 并做回针/微孔清理
    因此县市轮廓是精确的县市边界，不会夹带乡镇/村里的内部界线。
    """
    with _MAPGEO_CACHE_LOCK:
        cached = _MAPGEO_CACHE.get(version)
    if cached is not None:
        return cached

    import json as _json
    import geopandas as gpd
    from shapely.geometry import mapping
    from shapely.ops import unary_union
    from .basemap import load_base_layers, strip_far_parts_by_part, drop_degenerate_holes
    from .spec import BaseMapSpec

    info = BASEMAP_VERSIONS[version]
    cols = info.get("cols") or ("COUNTYNAME", "TOWNNAME", "VILLNAME")
    spec = BaseMapSpec(
        shp_path=info["path"], encoding=info["encoding"],
        col_county=cols[0], col_town=cols[1], col_village=cols[2],
        # 与绘图全台版一致：剔除距本岛 >100km 远岛、金门/连江/乌坵附图布局，
        # 避免地图包围盒被钓鱼台等远岛拉到整片海域。
        whole_taiwan_layout=True,
        village_alias=info.get("village_alias"),
    )

    def _safe_union(geoms):
        """安全合并多边形（先修复非法几何，再 union），旧底图也适用。"""
        from shapely import make_valid
        polys = []
        for g in geoms:
            if g is None or g.is_empty:
                continue
            try:
                if not g.is_valid:
                    try:
                        g = make_valid(g)
                    except Exception:  # noqa: BLE001
                        g = g.buffer(0)
            except Exception:  # noqa: BLE001
                continue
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
        except Exception:  # noqa: BLE001
            try:
                return unary_union([p.buffer(0) for p in polys])
            except Exception:  # noqa: BLE001
                return None

    def _repair_geom(geom):
        """修复 overlapping MultiPolygon：并集合并重叠部件，消除县市内部多余界线。"""
        if geom is None or geom.is_empty:
            return geom
        if not geom.is_valid:
            parts = []
            for p in (list(geom.geoms) if hasattr(geom, "geoms") else [geom]):
                if p.geom_type == "Polygon":
                    parts.append(p)
                elif hasattr(p, "geoms"):
                    parts.extend(q for q in p.geoms if q.geom_type == "Polygon")
            if parts:
                fixed = _safe_union(parts)
                if fixed is not None and not fixed.is_empty:
                    geom = fixed
        # union 修复重叠部件时会冒出亚米级退化小孔，按绘图规则剔除 <1ha 微孔
        geom = drop_degenerate_holes(geom, 10000.0)
        return geom

    def _round_obj(obj, nd=6):
        if isinstance(obj, dict):
            return {k: _round_obj(v, nd) for k, v in obj.items()}
        if isinstance(obj, (list, tuple)):
            if obj and isinstance(obj[0], (int, float)):
                return [round(float(x), nd) for x in obj]
            return [_round_obj(x, nd) for x in obj]
        return obj

    def _to_feature(geom, props):
        geom = _repair_geom(geom)
        if geom is None or geom.is_empty:
            return None
        # 高精度：2m 保拓扑简化（原 150m 会让海岸/县界明显变粗糙），坐标保留 6 位小数
        simp = geom.simplify(2.0, preserve_topology=True)
        if simp is None or simp.is_empty:
            simp = geom
        wgs84 = gpd.GeoSeries([simp], crs="EPSG:3826").to_crs("EPSG:4326").iloc[0]
        return {
            "type": "Feature",
            "properties": props,
            "geometry": _round_obj(mapping(wgs84), 6),
        }

    town_features = []
    county_features = []
    county_geoms = {}
    try:
        # 优先复用绘图主管线：字段识别、make_valid、特别村里处理、
        # 乡镇/县市 dissolve、回针清理、微孔清理、远岛剔除与全台附图布局全部与出图一致。
        layers = load_base_layers(spec, level="county")
        for _, row in layers.town_gdf.iterrows():
            ck = str(row.get("_county_key", "")).strip()
            # 显示/搜索用原始乡镇名（含「區/鄉/鎮/市」，如 左鎮區）；
            # _town_key 是去后缀键，只用于引擎内部匹配。
            town = str(row.get(spec.col_town, "")).strip()
            if not town or town.lower() in ("nan", "none", "null"):
                town = str(row.get("_town_key", "")).strip()
            if not ck or not town:
                continue
            feat = _to_feature(row.geometry, {"county": ck, "town": town})
            if feat is not None:
                town_features.append(feat)
        for _, row in layers.county_gdf.iterrows():
            ck = str(row.get("_county_key", "")).strip()
            if not ck:
                continue
            g_rep = _repair_geom(row.geometry)
            if g_rep is not None and not g_rep.is_empty:
                county_geoms[ck] = g_rep
            feat = _to_feature(g_rep, {"county": ck})
            if feat is not None:
                county_features.append(feat)
    except Exception as exc:  # noqa: BLE001
        # 个别旧底图（2012 JSON）在通用清理路径上可能不兼容，退回直接 dissolve。
        sys.stdout.write(f"[web] 通用底图管线不可用，改用直接 dissolve：{exc}\n")
        town_features, county_features = [], []
        from .basemap import read_basemap_file, _ensure_base_columns, _apply_village_alias
        from .names import county_key
        gdf = read_basemap_file(spec)
        if gdf.crs is None:
            gdf = gdf.set_crs(spec.source_crs)
        gdf = _ensure_base_columns(gdf, spec)
        # 回退路径也必须套用底图侧村里改挂（如 2012 JSON 的
        # 梧棲區(海)|台中港 → 梧棲區|草湳里），否则港区图斑会被
        # 下面的 "(海)" 过滤整笔跳过，网页地图就缺一块台中港。
        gdf = _apply_village_alias(gdf, spec)
        gdf = gdf.to_crs("EPSG:3826")
        cc, tc = spec.col_county, spec.col_town
        town_groups, county_groups = {}, {}
        for county, town, geom in zip(gdf[cc].tolist(), gdf[tc].tolist(), gdf.geometry.tolist()):
            county_s = str(county).strip() if county is not None else ""
            town_s = str(town).strip() if town is not None else ""
            if not county_s or county_s.lower() in ("nan", "none", "null"):
                continue
            if not town_s or town_s.lower() in ("nan", "none", "null") or "(海)" in town_s:
                continue
            ck = county_key(county_s)
            town_groups.setdefault((ck, town_s), []).append(geom)
            county_groups.setdefault(ck, []).append(geom)
        town_rows = []
        for (ck, town), parts in sorted(town_groups.items()):
            geom = _repair_geom(_safe_union(parts))
            if geom is not None and not geom.is_empty:
                town_rows.append({"_county_key": ck, "_town_key": town, "geometry": geom})
        county_rows = []
        for ck, parts in sorted(county_groups.items()):
            geom = _repair_geom(_safe_union(parts))
            if geom is not None and not geom.is_empty:
                county_rows.append({"_county_key": ck, "geometry": geom})
        town_df = gpd.GeoDataFrame(town_rows, geometry="geometry", crs="EPSG:3826")
        county_df = gpd.GeoDataFrame(county_rows, geometry="geometry", crs="EPSG:3826")
        try:
            town_df = strip_far_parts_by_part(town_df, 100.0, ("金門縣", "連江縣"))
            county_df = strip_far_parts_by_part(county_df, 100.0, ("金門縣", "連江縣"))
        except Exception as strip_exc:  # noqa: BLE001
            sys.stdout.write(f"[web] 远岛清理跳过（旧底图兼容）：{strip_exc}\n")
        for _, row in town_df.iterrows():
            feat = _to_feature(row.geometry, {
                "county": str(row["_county_key"]), "town": str(row["_town_key"])})
            if feat is not None:
                town_features.append(feat)
        for _, row in county_df.iterrows():
            ck = str(row["_county_key"])
            g_rep = _repair_geom(row.geometry)
            if g_rep is not None and not g_rep.is_empty:
                county_geoms[ck] = g_rep
            feat = _to_feature(g_rep, {"county": ck})
            if feat is not None:
                county_features.append(feat)

    town_features.sort(key=lambda f: (f["properties"]["county"], f["properties"]["town"]))
    county_features.sort(key=lambda f: f["properties"]["county"])
    result = {"towns": town_features, "counties": county_features,
              "county_geoms": county_geoms}
    with _MAPGEO_CACHE_LOCK:
        _MAPGEO_CACHE[version] = result
    return result


def _towngeo_for_version(version: str) -> dict:
    """乡镇级 GeoJSON（兼容旧接口）。"""
    return {"type": "FeatureCollection",
            "features": _mapgeo_for_version(version)["towns"]}


class _Server(ThreadingHTTPServer):
    # Windows 默认 SO_REUSEADDR 会允许两个进程绑定同一端口，
    # 导致浏览器连接到旧进程（旧进程可能直接断开连接）。Windows 上必须关闭。
    allow_reuse_address = (os.name != "nt")
    allow_reuse_port = False


class _Handler(BaseHTTPRequestHandler):
    server_version = "AutoDrawMapWeb/1.0"

    def log_message(self, fmt, *args):
        # 保持控制台简洁
        sys.stdout.write(f"[web] {self.address_string()} {fmt % args}\n")

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_bytes(self, status: int, data: bytes, content_type: str):
        try:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self._cors()
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            # 浏览器刷新/取消请求后 socket 已断开，属正常现象，不打印堆栈
            pass
        finally:
            try:
                sys.stdout.flush()
            except Exception:  # noqa: BLE001
                pass

    def _send_json(self, status: int, obj):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self._send_bytes(status, data, "application/json; charset=utf-8")

    def _send_file(self, path: str, content_type: str):
        try:
            with open(path, "rb") as f:
                data = f.read()
        except FileNotFoundError:
            self._send_json(404, {"ok": False, "error": "文件不存在"})
            return
        self._send_bytes(200, data, content_type)

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.send_header("Content-Length", "0")
        try:
            self.end_headers()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass

    def do_GET(self):
        parsed = urllib.parse.urlsplit(self.path)
        path = urllib.parse.unquote(parsed.path)
        if path in ("/", "/index.html"):
            self._send_file(os.path.join(WEB_DIR, "index.html"), "text/html; charset=utf-8")
            return
        if path.startswith("/css/") or path.startswith("/js/"):
            rel = path.lstrip("/")
            web_root = os.path.realpath(WEB_DIR)
            full = os.path.realpath(os.path.join(WEB_DIR, *rel.split("/")))
            if not full.startswith(web_root + os.sep):
                self._send_json(403, {"ok": False, "error": "非法路径"})
                return
            ext = os.path.splitext(full)[1].lower()
            ctype = "text/css; charset=utf-8" if ext == ".css" else (
                "application/javascript; charset=utf-8" if ext == ".js" else None)
            if ctype is None:
                self._send_json(404, {"ok": False, "error": "文件不存在"})
                return
            self._send_file(full, ctype)
            return
        if path == "/api/health":
            self._send_json(200, {"ok": True, "app": "AutoDrawMap", "output_dir": OUTPUT_DIR})
            return
        if path == "/api/config":
            self._send_json(200, {
                "ok": True,
                "basemap_versions": {
                    k: {"label": v["label"], "path": v["path"], "encoding": v["encoding"],
                        "cols": list(v["cols"]), "village_alias": v.get("village_alias") or {}}
                    for k, v in BASEMAP_VERSIONS.items()},
                "eras": {
                    k: {"label": v["label"], "basemap_version": v["basemap_version"],
                        "data_globs": v["data_globs"], "counties": v["counties"],
                        "note": v["note"]}
                    for k, v in ERA_PRESETS.items()},
            })
            return
        if path == "/api/mapgeo":
            q = urllib.parse.parse_qs(parsed.query)
            version = (q.get("version") or ["115"])[0]
            if version not in BASEMAP_VERSIONS:
                self._send_json(400, {"ok": False, "error": f"未知底图版本：{version}"})
                return
            try:
                geo = _mapgeo_for_version(version)
                payload = {
                    "ok": True,
                    "version": version,
                    "counties": {"type": "FeatureCollection", "features": geo["counties"]},
                    "towns": {"type": "FeatureCollection", "features": geo["towns"]},
                }
            except Exception as exc:  # noqa: BLE001
                self._send_json(500, {"ok": False, "error": str(exc)})
                return
            # 发送阶段与业务异常分开：客户端中途断开（刷新/切版本）时
            # 不应再尝试回写 500，避免 ConnectionAbortedError 刷堆栈。
            self._send_json(200, payload)
            return
        if path == "/api/mergedcounty":
            q = urllib.parse.parse_qs(parsed.query)
            version = (q.get("version") or ["115"])[0]
            if version not in BASEMAP_VERSIONS:
                self._send_json(400, {"ok": False, "error": f"未知底图版本：{version}"})
                return
            raw_counties = q.get("counties") or []
            counties = [c.strip() for item in raw_counties
                        for c in item.split(",") if c.strip()]
            if not counties:
                self._send_json(400, {"ok": False, "error": "缺少 counties 参数"})
                return
            try:
                from shapely.geometry import mapping
                from shapely.ops import unary_union
                import geopandas as gpd
                from .basemap import fast_union, drop_degenerate_holes
                geo = _mapgeo_for_version(version)
                geoms_map = geo.get("county_geoms") or {}
                keys = sorted({c for c in counties if c in geoms_map})
                if not keys:
                    self._send_json(404, {"ok": False, "error": "所选县市不存在"})
                    return
                cache_key = version + "|" + ",".join(keys)
                with _MERGED_CACHE_LOCK:
                    cached = _MERGED_CACHE.get(cache_key)
                if cached is None:
                    parts = [geoms_map[k] for k in keys]
                    merged = fast_union(parts) if len(parts) > 1 else parts[0]
                    if not merged.is_valid:
                        ps = list(merged.geoms) if hasattr(merged, "geoms") else [merged]
                        merged = unary_union(ps)
                    merged = drop_degenerate_holes(merged, 10000.0)
                    simp = merged.simplify(2.0, preserve_topology=True)
                    if simp is None or simp.is_empty:
                        simp = merged
                    wgs84 = gpd.GeoSeries([simp], crs="EPSG:3826").to_crs("EPSG:4326").iloc[0]

                    def _round_obj(obj, nd=6):
                        if isinstance(obj, dict):
                            return {k: _round_obj(v, nd) for k, v in obj.items()}
                        if isinstance(obj, (list, tuple)):
                            if obj and isinstance(obj[0], (int, float)):
                                return [round(float(x), nd) for x in obj]
                            return [_round_obj(x, nd) for x in obj]
                        return obj

                    cached = _round_obj(mapping(wgs84), 6)
                    with _MERGED_CACHE_LOCK:
                        _MERGED_CACHE[cache_key] = cached
                payload = {
                    "ok": True, "version": version,
                    "counties": keys, "geometry": cached,
                }
            except Exception as exc:  # noqa: BLE001
                self._send_json(500, {"ok": False, "error": str(exc)})
                return
            self._send_json(200, payload)
            return
        if path == "/api/towngeo":
            q = urllib.parse.parse_qs(parsed.query)
            version = (q.get("version") or ["115"])[0]
            if version not in BASEMAP_VERSIONS:
                self._send_json(400, {"ok": False, "error": f"未知底图版本：{version}"})
                return
            counties = q.get("counties") or []
            counties = [c.strip() for item in counties for c in item.split(",") if c.strip()]
            try:
                from .names import county_key
                fc = _towngeo_for_version(version)
                if counties:
                    wanted = {county_key(c) for c in counties}
                    feats = [f for f in fc["features"]
                             if f["properties"].get("county") in wanted]
                else:
                    feats = fc["features"]
                self._send_json(200, {"ok": True, "version": version,
                                      "features": feats})
            except Exception as exc:  # noqa: BLE001
                self._send_json(500, {"ok": False, "error": str(exc)})
            return
        if path == "/api/towns":
            q = urllib.parse.parse_qs(parsed.query)
            version = (q.get("version") or ["111"])[0]
            if version not in BASEMAP_VERSIONS:
                self._send_json(400, {"ok": False, "error": f"未知底图版本：{version}"})
                return
            counties = q.get("counties") or []
            counties = [c.strip() for item in counties for c in item.split(",") if c.strip()]
            try:
                from .names import county_key
                towns = _town_list_for_version(version)
                if counties:
                    wanted = {county_key(c) for c in counties}
                    towns = {k: v for k, v in towns.items() if k in wanted}
                self._send_json(200, {"ok": True, "version": version, "towns": towns})
            except Exception as exc:  # noqa: BLE001
                self._send_json(500, {"ok": False, "error": str(exc)})
            return
        if path.startswith("/output/"):
            filename = os.path.basename(path[len("/output/"):])
            if not filename:
                self._send_json(404, {"ok": False, "error": "缺少文件名"})
                return
            full = os.path.realpath(os.path.join(OUTPUT_DIR, filename))
            if not full.startswith(os.path.realpath(OUTPUT_DIR) + os.sep):
                self._send_json(403, {"ok": False, "error": "非法路径"})
                return
            ext = os.path.splitext(full)[1].lower()
            ctype = "image/png" if ext == ".png" else (
                "text/markdown; charset=utf-8" if ext in (".md", ".txt") else "application/octet-stream")
            self._send_file(full, ctype)
            return
        self._send_json(404, {"ok": False, "error": "未知路径：" + path})

    def do_POST(self):
        parsed = urllib.parse.urlsplit(self.path)
        if parsed.path != "/api/generate":
            self._send_json(404, {"ok": False, "error": "未知接口：" + parsed.path})
            return
        try:
            length = int(self.headers.get("Content-Length", "0") or "0")
            raw = self.rfile.read(length) if length > 0 else b"{}"
            payload = json.loads(raw.decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("请求体必须是 JSON 对象")
            result = _generate_from_payload(payload)
        except Exception as exc:  # noqa: BLE001
            tb = traceback.format_exc()
            try:
                self._send_json(500, {
                    "ok": False,
                    "error": str(exc) or exc.__class__.__name__,
                    "traceback": tb,
                })
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                pass
            return
        self._send_json(200, result)


def _generate_from_payload(payload: dict) -> dict:
    """接收网页提交的 MapSpec dict，强制输出到 AutoDrawMap/output/ 并生成。"""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    payload = json.loads(json.dumps(payload, ensure_ascii=False))  # 深拷贝
    render = payload.setdefault("render", {})
    raw_out = str(render.get("output_path") or payload.get("name") or "map.png")
    filename = os.path.basename(raw_out.replace("\\", "/")) or "map.png"
    filename = filename.replace("\x00", "")
    if not filename.lower().endswith(".png"):
        filename += ".png"
    out_path = os.path.join(OUTPUT_DIR, filename)
    render["output_path"] = out_path

    # 网页生成时不需要报告文件；如显式传入也限制在 output 目录
    if render.get("report_path"):
        rp = os.path.basename(str(render["report_path"]).replace("\\", "/"))
        render["report_path"] = os.path.join(OUTPUT_DIR, rp)

    spec = spec_from_dict(payload, base_dir=AUTO_ROOT)
    buf = io.StringIO()
    t0 = time.time()
    with contextlib.redirect_stdout(buf):
        result = draw_map(spec)
    elapsed = round(time.time() - t0, 3)

    url = "/output/" + urllib.parse.quote(os.path.basename(result.output_path))
    return {
        "ok": True,
        "output_path": result.output_path,
        "output_url": url,
        "filename": os.path.basename(result.output_path),
        "width": result.width,
        "height": result.height,
        "map_width": result.map_width,
        "map_height": result.map_height,
        "stats": result.stats,
        "checks": result.checks,
        "elapsed": elapsed,
        "logs": buf.getvalue(),
    }


def make_server(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> ThreadingHTTPServer:
    return _Server((host, port), _Handler)


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(prog="autodrawmap serve", description="启动 AutoDrawMap 本地网页生成服务")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)

    # 端口被占用时自动顺延尝试，避免连到旧进程
    httpd = None
    chosen_port = args.port
    for attempt in range(20):
        chosen_port = args.port + attempt
        try:
            httpd = make_server(args.host, chosen_port)
            break
        except OSError:
            print(f"端口 {chosen_port} 已被占用，尝试 {chosen_port + 1} ...")
    if httpd is None:
        print("没有可用端口，请用 --port 指定其他端口。")
        return 1
    url = f"http://{args.host}:{chosen_port}/"
    print(f"AutoDrawMap 网页服务已启动：{url}")
    print(f"输出目录：{OUTPUT_DIR}")
    print("按 Ctrl+C 停止服务。")
    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
