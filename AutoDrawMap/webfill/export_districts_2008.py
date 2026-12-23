# -*- coding: utf-8 -*-
"""导出「2008 年第 7 屆區域立法委員選舉區」原始縣市名稱版（73 區），供 webfill 填色使用。

背景：
  · 2010 五都改制後，73 個區域立委選區在 2010–2016（第 8、9 屆）沿用同一組界線，
    只把縣市名稱與選區編號改成改制後制式（臺北縣→新北市、桃園縣→桃園市、
    臺中縣/臺中市→臺中市、臺南縣/臺南市→臺南市、高雄縣/高雄市→高雄市）。
    → 該版資料（73 區、2010 對照表名稱/色票/順序）由 export_districts_2016.py 生成，
      存於 data/districts_2016.js、district_villages_2016.json。
  · 本脚本把同一組 73 個幾何「還原成 2008 第 7 屆當時的 25 個縣市名稱與原選區編號」，
    幾何、色票、村里清單完全沿用 2016 版對應區（一對一），不改任何界線。

2008 舊縣市/編號 → 2016 區 對照（73 區一對一，依 2008 xls 村里重疊率與鄉鎮組成核對）：
  臺北市 1..8   → 臺北市 1..8
  高雄市 1..5   → 高雄市 3,5,6,7,9
  臺北縣 1..12  → 新北市 1..12
  桃園縣 1..6   → 桃園市 1..6
  臺中縣 1..5   → 臺中市 1,2,7,8,3      （非按號：1→1、2→2、3→7、4→8、5→3）
  臺中市 1..3   → 臺中市 4,5,6
  臺南縣 1..3   → 臺南市 1,2,5
  臺南市 1..2   → 臺南市 3,4
  高雄縣 1..4   → 高雄市 1,2,4,8
  其餘縣市（宜蘭/新竹縣/新竹市/苗栗/彰化/南投/雲林/嘉義縣/嘉義市/屏東/臺東/花蓮/
  澎湖/基隆/金門/連江）同號不變（單一選區 no=0）。

來源：
  · 順序 & 原始名稱 = LegislationYuan/2008Legislator-at-Large/Data/区域/p07_T1_*.xls
      （依檔案序、工作表序：100 臺北市 → 200 高雄市 → 301 臺北縣 → … → 402 連江縣）
      工作表標題「第7屆立法委員區域選舉<縣市><第N選舉區>候選人在各投開票所得票數一覽表」。
  · 幾何 / 色票 / villCount / 村里清單 = data/districts_2016.js、district_villages_2016.json
      （同一個區塊，只換 key / name / county / no / 順序）。

輸出（寫到 data/）：
  districts_2008.js          window.DISTRICT_DATA_2008 = {version, era, election, source, districts:[Feature]}
  district_villages_2008.json {舊選區key: [[countyCore, townCore, villCore], ...]}
  logs_export_districts_2008.txt

重跑（系統 Python 3.13）：
    "C:/Users/Windows/AppData/Local/Programs/Python/Python313/python.exe" export_districts_2008.py
    之後：export_district_pixels.py --era 2016 / --era 2008，precompute_labels.py
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys
import unicodedata
from collections import Counter, OrderedDict

import xlrd

HERE = os.path.dirname(os.path.abspath(__file__))
AUTO_ROOT = os.path.dirname(HERE)
repo = os.path.dirname(AUTO_ROOT)  # D:\Windows\TaiwanElection

DATA_XLS = os.path.join(repo, "LegislationYuan", "2008Legislator-at-Large", "Data", "区域")
DATA_DIR = os.path.join(HERE, "data")
IN_JS = os.path.join(DATA_DIR, "districts_2016.js")
IN_MAP = os.path.join(DATA_DIR, "district_villages_2016.json")
OUT_JS = os.path.join(DATA_DIR, "districts_2008.js")
OUT_MAP = os.path.join(DATA_DIR, "district_villages_2008.json")
OUT_LOG = os.path.join(HERE, "logs_export_districts_2008.txt")

# 2008 第 7 屆 (舊縣市, 舊選區號) -> 2016 第 9 屆（五都改制後）(縣市, 選區號)
OLD_TO_2016 = {}


def _set(pairs):
    for old, new in pairs:
        if old in OLD_TO_2016:
            raise RuntimeError(f"OLD_TO_2016 重複: {old}")
        OLD_TO_2016[old] = new


_set([(("臺北市", n), ("臺北市", n)) for n in range(1, 9)])
_set([(("臺北縣", n), ("新北市", n)) for n in range(1, 13)])
_set([(("宜蘭縣", 0), ("宜蘭縣", 0))])
_set([(("桃園縣", n), ("桃園市", n)) for n in range(1, 7)])
_set([(("新竹縣", 0), ("新竹縣", 0)), (("新竹市", 0), ("新竹市", 0))])
_set([(("苗栗縣", n), ("苗栗縣", n)) for n in (1, 2)])
_set([(("臺中縣", 1), ("臺中市", 1)), (("臺中縣", 2), ("臺中市", 2)),
      (("臺中縣", 3), ("臺中市", 7)), (("臺中縣", 4), ("臺中市", 8)),
      (("臺中縣", 5), ("臺中市", 3))])
_set([(("臺中市", 1), ("臺中市", 4)), (("臺中市", 2), ("臺中市", 5)),
      (("臺中市", 3), ("臺中市", 6))])
_set([(("彰化縣", n), ("彰化縣", n)) for n in range(1, 5)])
_set([(("南投縣", n), ("南投縣", n)) for n in (1, 2)])
_set([(("雲林縣", n), ("雲林縣", n)) for n in (1, 2)])
_set([(("嘉義縣", n), ("嘉義縣", n)) for n in (1, 2)])
_set([(("嘉義市", 0), ("嘉義市", 0))])
_set([(("臺南縣", 1), ("臺南市", 1)), (("臺南縣", 2), ("臺南市", 2)),
      (("臺南縣", 3), ("臺南市", 5))])
_set([(("臺南市", 1), ("臺南市", 3)), (("臺南市", 2), ("臺南市", 4))])
_set([(("高雄縣", 1), ("高雄市", 1)), (("高雄縣", 2), ("高雄市", 2)),
      (("高雄縣", 3), ("高雄市", 4)), (("高雄縣", 4), ("高雄市", 8))])
_set([(("高雄市", 1), ("高雄市", 3)), (("高雄市", 2), ("高雄市", 5)),
      (("高雄市", 3), ("高雄市", 6)), (("高雄市", 4), ("高雄市", 7)),
      (("高雄市", 5), ("高雄市", 9))])
_set([(("屏東縣", n), ("屏東縣", n)) for n in (1, 2, 3)])
for _c in ("臺東縣", "花蓮縣", "澎湖縣", "基隆市", "金門縣", "連江縣"):
    _set([((_c, 0), (_c, 0))])


def key_of(county, no):
    return f"{county}|{no}"


def name_of(county, no):
    return f"{county}第{no}選舉區" if no else f"{county}選舉區"


def parse_xls_order():
    """依 2008 xls 檔案序 / 工作表序回傳 73 個舊選區 (縣市, 選區號, 標題, 檔名, 表名)。"""
    items = []
    for path in sorted(glob.glob(os.path.join(DATA_XLS, "p07_T1_*.xls"))):
        wb = xlrd.open_workbook(path)
        for sh in wb.sheets():
            title = unicodedata.normalize("NFKC", str(sh.cell_value(0, 0)))
            title = re.sub(r"\s+", " ", title.replace("\u3000", " ")).strip()
            body = (title.replace("第7屆立法委員區域選舉", "")
                    .replace("候選人在各投開票所得票數一覽表", "").strip())
            m = re.match(r"^(.*?)(?:第(\d+)選舉區)?$", body)
            if not m:
                raise RuntimeError(f"無法解析工作表標題: {sh.name} {title!r}")
            county = m.group(1).strip()
            no = int(m.group(2)) if m.group(2) else 0
            items.append({"county": county, "no": no, "title": title,
                          "file": os.path.basename(path), "sheet": sh.name})
    return items


def load_js(path, var):
    txt = open(path, encoding="utf-8").read()
    if "window." + var not in txt:
        raise RuntimeError(f"{path} 缺少 window.{var}")
    s = txt[txt.index("=") + 1:].strip()
    if s.endswith(";"):
        s = s[:-1]
    return json.loads(s)


def main():
    log_lines = []

    def log(msg):
        print(msg)
        log_lines.append(str(msg))

    # ---- 1. 2016 版（幾何 / 色票 / 村里清單來源）----
    dd10 = load_js(IN_JS, "DISTRICT_DATA_2016")
    in_vills = json.load(open(IN_MAP, encoding="utf-8"))
    by10 = {f["properties"]["key"]: f for f in dd10["districts"]}
    log(f"[2016來源] {os.path.basename(IN_JS)} 選區 {len(by10)}，"
        f"district_villages {len(in_vills)} 區")
    if len(by10) != 73 or len(in_vills) != 73:
        raise RuntimeError("2016 來源不是 73 區")

    # ---- 2. 2008 xls 原始順序 / 原始名稱 ----
    order = parse_xls_order()
    old_keys = [(it["county"], it["no"]) for it in order]
    log(f"[2008 xls] 讀到 {len(order)} 個選區、{len(set(c for c, _ in old_keys))} 個縣市")

    # 對照表完整性檢查
    if set(old_keys) != set(OLD_TO_2016):
        raise RuntimeError(f"2008 xls 與 OLD_TO_2016 不符："
                           f"xls缺 {sorted(set(OLD_TO_2016) - set(old_keys))}；"
                           f"表多 {sorted(set(old_keys) - set(OLD_TO_2016))}")
    new_keys = [OLD_TO_2016[k] for k in old_keys]
    if len(set(new_keys)) != 73 or set(key_of(*k) for k in new_keys) != set(by10):
        raise RuntimeError("2008 -> 2016 不是 73 區一對一，或對不到 2016 資料 key")

    # ---- 3. 組 2008 特徵（幾何 / 色票抄自對應 2016 區）----
    feats = []
    vill_map = OrderedDict()
    cnt_old = Counter()
    mismatch_vc = []
    for it in order:
        ok = (it["county"], it["no"])
        nk = OLD_TO_2016[ok]
        nk_str = key_of(*nk)
        ok_str = key_of(*ok)
        src = by10[nk_str]
        sp = src["properties"]
        name = name_of(*ok)
        vc = int(sp.get("villCount", 0))
        rows = in_vills.get(nk_str, [])
        if vc != len(rows):
            mismatch_vc.append((ok_str, nk_str, vc, len(rows)))
        feats.append({
            "type": "Feature",
            "properties": {
                "key": ok_str,
                "name": name,
                "county": ok[0],
                "no": ok[1],
                "color": sp["color"],
                "villCount": vc,
            },
            "geometry": src["geometry"],
        })
        vill_map[ok_str] = rows
        cnt_old[ok[0]] += 1

    # 名稱 / key 唯一性
    if len(set(f["properties"]["key"] for f in feats)) != 73:
        raise RuntimeError("2008 選區 key 重複")
    if len(set(f["properties"]["name"] for f in feats)) != 73:
        raise RuntimeError("2008 選區名稱重複")

    # ---- 4. 日誌：逐區對照 ----
    log("[2008→2016 逐區對照] 舊縣市|舊號 (2008 名稱) -> 2016 key (2016 名稱)")
    for it in order:
        ok = (it["county"], it["no"])
        nk = OLD_TO_2016[ok]
        log(f"    {key_of(*ok):12s} {name_of(*ok):16s} -> "
            f"{key_of(*nk):12s} {by10[key_of(*nk)]['properties']['name']}")
    log("[2008 縣市選區數] " + "、".join(f"{c}{n}" for c, n in cnt_old.items()))
    log(f"[對照合計] {len(feats)} 區；縣市數 {len(cnt_old)}")
    if mismatch_vc:
        log(f"[說明] {len(mismatch_vc)} 區 villCount 照抄 2016 版屬性"
            f"（與 district_villages 列數差為原 2019 底稿既有情況，保持一致，未改值）")
    else:
        log("[核對] 73 區 villCount 與 district_villages_2016.json 村里列數一致")

    # ---- 5. 寫出 ----
    payload = {
        "version": "115",
        "era": "2008",
        "election": "2008 第7屆區域立法委員選舉區（73 區；改制前 25 縣市原名稱/原編號）",
        "source": ("LegislationYuan/2008Legislator-at-Large/Data/区域/p07_T1_*.xls + "
                   "AutoDrawMap/webfill/data/districts_2016.js（同一組 73 區幾何/色票）"),
        "districts": feats,
    }
    with open(OUT_JS, "w", encoding="utf-8") as fh:
        fh.write("/* 自动生成，请勿手改；由 export_districts_2008.py 产出（2008 第7屆原名稱） */\n")
        fh.write("window.DISTRICT_DATA_2008 = ")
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
