# -*- coding: utf-8 -*-
"""
共用引擎：把「25 縣市各一色」底圖改成「立法委員選舉選區一色」。

年份設定集中在 YEAR_CONFIGS，每個年份只描述「選區 → 縣市」與代表縣市；
換色、讀色表、輸出等流程全部共用。

支援年份
--------
1969  台北市＋台灣省第 1–2 選區（共 3 區）
1972  台北市＋台灣省第 1–6 選區＋福建省（共 8 區）
1980  台北市＋高雄市＋台灣省第 1–6 選區＋福建省（共 9 區）

依據
----
1. 縣市底色：Name_Color_Correspondence_25.xlsx →「縣市彙總」工作表。
2. 選區劃分：
     LegislationYuan/1992-2024District/video1948-2004/data/1969.txt
     LegislationYuan/1992-2024District/video1948-2004/data/1972.txt
     LegislationYuan/1992-2024District/video1948-2004/data/1980.txt
   取各檔「選舉區包含…」句列出的縣市。
3. 選區代表色：取該選區第一個縣市的底色（1969 年第 1 選區即台北縣
   #E03887，與需求範例一致）。
4. 邊界年份：
     ‧ 新竹市、嘉義市 1982 年才升格省轄市，1969／1972／1980 年分屬
       新竹縣、嘉義縣，併入所屬選區。
     ‧ 高雄市 1979 年升格直轄市，1980 年起獨立為選區。
     ‧ 金門縣、連江縣：1969 年未辦理選舉（預設保留原色）；
       1972、1980 年為福建省選舉區（預設併為一色，取金門縣色）。

用法
----
    py district_recolor.py --year 1969
    py district_recolor.py --year 1972
    py district_recolor.py --year 1980
    py district_recolor.py --year 1980 --inplace
    py district_recolor.py --year 1969 --fujian unify

各年份的薄入口：recolor_1969_districts.py / recolor_1972_districts.py /
recolor_1980_districts.py（等同加上 --year）。
"""
import argparse
import os
import sys

import numpy as np
import openpyxl
from PIL import Image

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PALETTE_XLSX = os.path.join(BASE_DIR, "Name_Color_Correspondence_25.xlsx")

COUNTY_ORDER = [
    "台北市", "台北縣", "基隆市", "桃園縣", "新竹縣", "新竹市", "苗栗縣",
    "台中市", "台中縣", "彰化縣", "南投縣", "雲林縣", "嘉義市", "嘉義縣",
    "台南市", "台南縣", "高雄市", "高雄縣", "屏東縣", "宜蘭縣", "花蓮縣",
    "台東縣", "澎湖縣", "金門縣", "連江縣",
]

# ===================== 各年份選區設定 =====================
# districts: (選區名, 代表縣市, [縣市…])
# fujian:    (選區名, 代表縣市, [縣市…])；fujian_default 決定預設是否併入。
YEAR_CONFIGS = {
    "1969": {
        "src": "Colorful1969.png",
        "out": "Colorful1969_district.png",
        "fujian_default": "keep",
        "note": "新竹市、嘉義市 1982 年才升格；1969 年分屬新竹縣、嘉義縣。"
                "金門、連江 1969 年未辦理選舉。",
        "districts": [
            ("台北市選舉區", "台北市", ["台北市"]),
            ("台灣省第1選舉區", "台北縣", [
                "台北縣", "宜蘭縣", "桃園縣", "新竹縣", "新竹市",
                "苗栗縣", "台中縣", "台中市", "南投縣", "基隆市",
            ]),
            ("台灣省第2選舉區", "彰化縣", [
                "彰化縣", "雲林縣", "嘉義縣", "嘉義市", "台南縣", "台南市",
                "高雄縣", "高雄市", "屏東縣", "台東縣", "花蓮縣", "澎湖縣",
            ]),
        ],
        "fujian": ("福建省選舉區（1969年未選舉）", "金門縣", ["金門縣", "連江縣"]),
    },
    "1972": {
        "src": "Colorful1972.png",
        "out": "Colorful1972_district.png",
        "fujian_default": "unify",
        "note": "新竹市、嘉義市 1982 年才升格；1972 年分屬新竹縣、嘉義縣。"
                "福建省（金門、連江）為獨立選區。",
        "districts": [
            ("台北市選舉區", "台北市", ["台北市"]),
            ("台灣省第1選舉區（北基宜）", "台北縣", ["台北縣", "基隆市", "宜蘭縣"]),
            ("台灣省第2選舉區（桃竹苗）", "桃園縣", ["桃園縣", "新竹縣", "新竹市", "苗栗縣"]),
            ("台灣省第3選舉區（中中彰投）", "台中縣", ["台中縣", "台中市", "彰化縣", "南投縣"]),
            ("台灣省第4選舉區（雲嘉南南）", "雲林縣", ["雲林縣", "嘉義縣", "嘉義市", "台南縣", "台南市"]),
            ("台灣省第5選舉區（高高屏澎）", "高雄縣", ["高雄縣", "高雄市", "屏東縣", "澎湖縣"]),
            ("台灣省第6選舉區（花東）", "花蓮縣", ["花蓮縣", "台東縣"]),
        ],
        "fujian": ("福建省選舉區（金連）", "金門縣", ["金門縣", "連江縣"]),
    },
    "1980": {
        "src": "Colorful1980.png",
        "out": "Colorful1980_district.png",
        "fujian_default": "unify",
        "note": "高雄市 1979 年升格直轄市，1980 年獨立為選區；"
                "新竹市、嘉義市仍分屬新竹縣、嘉義縣。福建省為獨立選區。",
        "districts": [
            ("台北市選舉區", "台北市", ["台北市"]),
            ("高雄市選舉區", "高雄市", ["高雄市"]),
            ("台灣省第1選舉區（北基宜）", "台北縣", ["台北縣", "基隆市", "宜蘭縣"]),
            ("台灣省第2選舉區（桃竹苗）", "桃園縣", ["桃園縣", "新竹縣", "新竹市", "苗栗縣"]),
            ("台灣省第3選舉區（中中彰投）", "台中縣", ["台中縣", "台中市", "彰化縣", "南投縣"]),
            ("台灣省第4選舉區（雲嘉南南）", "雲林縣", ["雲林縣", "嘉義縣", "嘉義市", "台南縣", "台南市"]),
            ("台灣省第5選舉區（高屏澎）", "高雄縣", ["高雄縣", "屏東縣", "澎湖縣"]),
            ("台灣省第6選舉區（花東）", "花蓮縣", ["花蓮縣", "台東縣"]),
        ],
        "fujian": ("福建省選舉區（金連）", "金門縣", ["金門縣", "連江縣"]),
    },
}


def hex_to_rgb(value):
    """'#E03887' → (224, 56, 135)"""
    value = value.strip().lstrip("#")
    if len(value) != 6:
        raise ValueError(f"不是 6 位 HEX：{value!r}")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def load_palette(xlsx_path):
    """讀「縣市彙總」：回傳 {縣市: '#RRGGBB'}（保持檔案中的順序）。"""
    wb = openpyxl.load_workbook(xlsx_path, data_only=True)
    sheet_name = "縣市彙總" if "縣市彙總" in wb.sheetnames else wb.sheetnames[0]
    ws = wb[sheet_name]

    palette = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        county, color = row[1], row[2]
        if county and color:
            palette[str(county).strip()] = str(color).strip().upper()
    if not palette:
        raise RuntimeError(f"{xlsx_path} 的「{sheet_name}」沒有讀到縣市顏色")
    return palette


def build_assignments(palette, config, fujian_mode):
    """回傳 {縣市: (選區名, '#RRGGBB')}；未列入選區的縣市不在其中。"""
    groups = list(config["districts"])
    if fujian_mode == "unify":
        groups.append(config["fujian"])

    assignments = {}
    for district_name, anchor, counties in groups:
        if anchor not in palette:
            raise KeyError(f"對照表缺少選區代表縣市：{anchor}")
        color = palette[anchor]
        for county in counties:
            if county not in palette:
                raise KeyError(f"對照表缺少縣市：{county}")
            if county in assignments:
                raise ValueError(f"縣市重複被分到兩個選區：{county}")
            assignments[county] = (district_name, color)
    return assignments


def recolor(src_path, out_path, palette, assignments):
    with Image.open(src_path) as im:
        has_alpha = im.mode == "RGBA"
        arr = np.array(im.convert("RGBA"))
    rgb = arr[..., :3].copy()  # 用原始色計算遮罩，避免先換的顏色影響後面的比對

    print("\n縣市換色明細：")
    print(f"  {'縣市':<6}{'原色':<10}{'選區色':<10}{'像素數':>10}  選區")
    changed_total = 0
    ordered = [c for c in COUNTY_ORDER if c in palette]
    ordered += [c for c in palette if c not in ordered]
    for county in ordered:
        old_hex = palette[county]
        old_rgb = np.array(hex_to_rgb(old_hex), dtype=np.uint8)
        mask = np.all(rgb == old_rgb, axis=-1)
        count = int(mask.sum())

        if county in assignments:
            district_name, new_hex = assignments[county]
        else:
            district_name, new_hex = "（保留原色）", old_hex

        if new_hex != old_hex:
            arr[mask, :3] = np.array(hex_to_rgb(new_hex), dtype=np.uint8)
            changed_total += count
        mark = "→" if new_hex != old_hex else "="
        print(f"  {county:<6}{old_hex:<10}{mark} {new_hex:<8}{count:>10}  {district_name}")

    out = Image.fromarray(arr, mode="RGBA")
    if not has_alpha:
        out = out.convert("RGB")
    out.save(out_path)
    print(f"\n共替換 {changed_total:,} 個像素；輸出：{out_path}")


def print_district_summary(year, config, palette, fujian_mode):
    print(f"{year} 年立委選區配色：")
    for district_name, anchor, counties in config["districts"]:
        print(f"  {district_name}：{palette[anchor]}（取 {anchor}）")
        print(f"      {'、'.join(counties)}")

    if fujian_mode == "unify":
        district_name, anchor, counties = config["fujian"]
        print(f"  {district_name}：{palette[anchor]}（取 {anchor}）")
        print(f"      {'、'.join(counties)}")
    else:
        print("  金門縣、連江縣：保留原色（--fujian unify 可併為福建省選區）")
    if config.get("note"):
        print(f"  備註：{config['note']}")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="把 25 縣市底圖改成歷屆立委選舉選區配色")
    parser.add_argument("--year", choices=sorted(YEAR_CONFIGS), default="1969",
                        help="選舉年份（預設 1969）")
    parser.add_argument("--src", default=None, help="來源 PNG（預設依年份）")
    parser.add_argument("--out", default=None, help="輸出 PNG（預設依年份）")
    parser.add_argument("--inplace", action="store_true", help="直接覆寫來源檔")
    parser.add_argument("--fujian", choices=("keep", "unify"), default=None,
                        help="金門、連江處理方式（預設：1969 保留原色，1972/1980 併為福建省選區）")
    args = parser.parse_args(argv)

    config = YEAR_CONFIGS[args.year]
    src_path = args.src or os.path.join(BASE_DIR, config["src"])
    out_path = args.out or os.path.join(BASE_DIR, config["out"])
    fujian_mode = args.fujian or config["fujian_default"]

    if not os.path.exists(src_path):
        sys.exit(f"找不到來源圖：{src_path}")
    if not os.path.exists(PALETTE_XLSX):
        sys.exit(f"找不到配色表：{PALETTE_XLSX}")

    palette = load_palette(PALETTE_XLSX)
    assignments = build_assignments(palette, config, fujian_mode)

    print_district_summary(args.year, config, palette, fujian_mode)
    recolor(src_path, src_path if args.inplace else out_path, palette, assignments)


if __name__ == "__main__":
    main()
