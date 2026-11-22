# -*- coding: utf-8 -*-
"""
build_legislative_summary_1969_1989.py — 1969–1989 七屆增額立委選舉資料彙總

資料來源（全部照 txt 原樣，不自行修正、不引入外部數字）：
  LegislationYuan/1992-2024District/video1948-2004/data/{1969,1972,1975,1980,1983,1986,1989}.txt

輸出：
  LegislationYuan/1992-2024District/data/立委選舉總表_1969_1989.xlsx
    ① 總覽            每屆：投票日、改選數、名額、選舉人數、投票數、有效/無效票、投票率、
                      候選人數、選區數、當選席次政黨分布
    ② 政黨席次        每屆 × 區域等/僑選 × 政黨：席次、區域得票數、得票率
    ③ 候選人得票      每屆 × 選區 × 候選人：號次、姓名、籍貫、政黨、得票數、得票率、
                      名次、是否當選、注記
    ④ 選區核對        每屆 × 選區：名額、候選人數、候選人得票合計、有效票、差額、當選人數
    ⑤ 行政區_1969     1969 台北市/台灣省第一、第二選區：各區縣市最高票、次高票
    ⑥ 行政區_1975     1975 台灣省第一~第六、福建省選區：候選人 × 行政區得票
    ⑦ 說明            口徑、已知資料落差

解析規則：
  · 候選人表以「号次 候选人 …」表頭定位；欄位數 6 或 7（1969 有籍貫、1986 高雄有備註）。
  · 政黨欄可能換行（如「无党籍 / （民主进步党 民主进步党）」），解析時先接回同一列。
  · 當選名單以「选区 名额 政黨…」表定位，依原表順序與候選人表一一配對；
    姓名後的「*」代表黨外/民進黨身分，配對時去除，另存注記。
  · 1986 年民進黨候選人以「无党籍（民主进步党）」參選，政黨欄保留此標記；
    當選名單中標「*」的無黨籍者亦歸入同一標記，使票數與席次可對應。
  · 1980/1983 年當選名單的「*」是黨外聯誼會成員，仍計入無黨籍，僅在備註說明。
  · 部分年份（1986）團體類別的名額/投票數/投票率欄空白，總計以有值欄位為準；
    全國選舉人數、投票數、投票率取 txt「舉行」段落與資訊框的官方數字。

用法：
    python build_legislative_summary_1969_1989.py
"""

import os
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))          # .../1992-2024District/script
DISTRICT = os.path.dirname(HERE)                            # .../1992-2024District
SRC_DIR = os.path.join(DISTRICT, "video1948-2004", "data")
OUT_XLSX = os.path.join(DISTRICT, "data", "立委選舉總表_1969_1989.xlsx")

YEARS = (1969, 1972, 1975, 1980, 1983, 1986, 1989)

SESSION = {
    1969: "第一屆增選",
    1972: "第一屆第一次增額",
    1975: "第一屆第二次增額",
    1980: "第一屆第三次增額",
    1983: "第一屆第四次增額",
    1986: "第一屆第五次增額",
    1989: "第一屆第六次增額",
}

YEAR_NOTES = {
    1969: "僅台北市、台灣省兩地，無福建省與僑選名額；投票率 55.00%。",
    1972: "區域、山胞及職業團體 36 席＋總統遴選僑選 15 席＝51 席。",
    1975: "區域、山胞及職業團體 37 席＋僑選 15 席＝52 席；"
          "僑選第一區名額 1 但原表列 2 名、第三區名額 5 但原表列 4 名，"
          "本表席次依原表姓名計，名額另計；區域候選人得票合計較有效票多 199,820，"
          "故區域政黨得票率合計 103.31%。",
    1980: "區域、山胞及職業團體 70 席＋僑選 27 席＝97 席；"
          "當選名單無黨籍 12 席：標「*」的黨外聯誼會成員 9 席（與資訊框相符），"
          "另 3 席蔡勝邦、黃正安、楊登洲未標*。",
    1983: "區域、山胞及職業團體 71 席＋僑選 27 席＝98 席；"
          "當選名單無黨籍 9 席：標「*」的黨外聯誼會成員 6 席（與資訊框相符），"
          "餘 3 席蔡勝邦、林樂善、黃正安未標*。",
    1986: "區域、山胞及職業團體 73 席＋僑選 27 席＝100 席；"
          "民進黨 12 席以無黨籍參選，政黨欄記為「無黨籍（民主進步黨）」；"
          "農民/漁民/工人/工業/商業/教育團體的部分總計欄空白。",
    1989: "區域 79 席＋山胞 4 席＋職業團體 18 席＋僑選 29 席＝130 席；"
          "區域選區細分為 21 個台灣省選區及台北、高雄各 2 個選區；"
          "職業團體候選人得票合計較有效票少 235,625，故區域政黨得票率合計 97.43%。",
}

PARTY_ALIASES = {
    "国民党": "中国国民党",
    "中国国民党": "中国国民党",
    "青年党": "中国青年党",
    "中国青年党": "中国青年党",
    "民社党": "中国民主社会党",
    "中国民主社会党": "中国民主社会党",
    "民进党": "民主进步党",
    "民主进步党": "民主进步党",
    "无党": "无党籍",
    "无党籍": "无党籍",
    "劳动党": "劳动党",
    "工党": "工党",
    "中国中和党": "中国中和党",
    "中华共和党": "中华共和党",
    "大公党": "大公党",
    "忠义致公党": "忠义致公党",
    "台湾自由党": "台湾自由党",
}

TOTAL_LABELS = ("选举人数", "投票数", "有效票", "无效票", "投票率")

HEADING_RE = re.compile(
    r"^(?:"
    r"(?:台北市|高雄市|台湾省|福建省)"
    r"(?:第[一二三四五六七八九十百]+)?(?:选举区|选区)?(?:（[^）]*）)?"
    r"|(?:平地山胞|山地山胞|山胞)(?:选举区|选区)?"
    r"|(?:农民团体|渔民团体|工人团体|劳工团体|工业团体|商业团体|教育团体|妇女团体|青年团体)"
    r"|职业团体"
    r")$"
)

FOOTNOTE_RE = re.compile(r"\[\s*注\s*\d+\s*\]")


# ---------------------------------------------------------------- 基本工具

def num(value):
    """把 '　1,234' / ' 1,234[查证请求] ' 轉成 int；空白或非數字回傳 None。"""
    if value is None:
        return None
    text = re.sub(r"\[[^\]]*\]", "", str(value))
    text = text.replace(",", "").replace("\u3000", "")
    text = text.replace(" ", "").strip()
    if text in ("", "-", "—", "－"):
        return None
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    return None


def rate(value):
    """把 '43.57%' 轉成 43.57；'同额竞选' 或空白回傳 None。"""
    if value is None:
        return None
    text = re.sub(r"\[[^\]]*\]", "", str(value))
    text = text.replace("\u3000", "").replace(" ", "").strip()
    text = text.replace("％", "%")
    match = re.fullmatch(r"([\d.]+)%", text)
    return float(match.group(1)) if match else None


def clean_name(value):
    """人名正規化：去 *、[注 n]、空白，並統一常見異體字。"""
    text = FOOTNOTE_RE.sub("", str(value))
    text = re.sub(r"[*＊]", "", text)
    text = text.replace("\u3000", "")
    text = re.sub(r"\s+", "", text).strip()
    for old, new in (("峯", "峰"), ("臺", "台"), ("崑", "昆"), ("啓", "啟")):
        text = text.replace(old, new)
    return text


def clean_party(value):
    """政黨欄正規化；保留『無黨籍（民主進步黨）』這個 1986 專用標記。"""
    text = FOOTNOTE_RE.sub("", str(value))
    text = text.replace("\u3000", " ").replace("\n", " ")
    text = re.sub(r"\s+", "", text)
    if not text:
        return ""
    if text.startswith("无党籍") and "民主进步党" in text:
        return "无党籍（民主进步党）"
    if "民主进步党" in text:
        return "民主进步党"
    if text.startswith("无党籍"):
        return "无党籍"
    for key in sorted(PARTY_ALIASES, key=len, reverse=True):
        if key in text:
            return PARTY_ALIASES[key]
    return text


def party_sort_key(party):
    order = {
        "中国国民党": 0,
        "民主进步党": 1,
        "无党籍（民主进步党）": 1,
        "中国青年党": 2,
        "中国民主社会党": 3,
        "无党籍": 9,
        "": 99,
    }
    return (order.get(party, 50), party)


def district_display(raw):
    """把當選名單的選區字串整理成顯示名稱，例如
    『台湾省第一选区（北基宜）』→『台湾省第一选举区』（說明另存）。
    """
    if not raw:
        return ""
    name = re.sub(r"（[^）]*）", "", raw)
    name = name.replace("\u3000", "").strip()
    name = name.replace("选区", "选举区")
    for base in ("台北市", "高雄市", "台湾省", "福建省", "平地山胞", "山地山胞", "山胞"):
        if name == base + "选举区":
            return base
    return name


def district_note(raw):
    if not raw:
        return ""
    match = re.search(r"（([^）]*)）", raw)
    return match.group(1).strip() if match else ""


def find_heading(lines, header_idx):
    """從候選人表頭往上找最近的一個選區標題。"""
    for idx in range(header_idx - 1, max(-1, header_idx - 60), -1):
        text = lines[idx].strip()
        if not text:
            continue
        if HEADING_RE.match(text):
            return text
        if text.startswith("号次"):
            return None
    return None


# ---------------------------------------------------------------- 候選人表

def is_candidate_header(line):
    fields = line.split("\t")
    return len(fields) >= 2 and fields[0].strip() == "号次" and "候选人" in fields[1]


def parse_candidate_row(record):
    fields = [part.strip() for part in record.split("\t")]
    if len(fields) < 4:
        return None
    try:
        number = int(fields[0])
    except ValueError:
        return None
    name = clean_name(fields[1])
    if not name:
        return None

    vote_idx = None
    for idx in range(2, len(fields)):
        cleaned = re.sub(r"\[[^\]]*\]", "", fields[idx])
        if not re.fullmatch(r"[\d,]+", cleaned):
            continue
        follow = fields[idx + 1] if idx + 1 < len(fields) else ""
        follow_clean = re.sub(r"\[[^\]]*\]", "", follow)
        if follow_clean == "" or follow_clean == "同额竞选" or rate(follow) is not None:
            vote_idx = idx
            break
    if vote_idx is None or vote_idx < 3:
        return None

    party_raw = fields[vote_idx - 1]
    birthplace = fields[2] if vote_idx >= 4 else ""
    rate_raw = fields[vote_idx + 1] if vote_idx + 1 < len(fields) else ""
    notes = [part for part in fields[vote_idx + 2:] if part]
    if rate_raw == "同额竞选":
        notes.insert(0, "同额竞选")

    return {
        "number": number,
        "name": name,
        "birthplace": clean_name(birthplace) if birthplace else "",
        "party_raw": re.sub(r"\s+", " ", party_raw.replace("\n", " ")).strip(),
        "party": clean_party(party_raw),
        "votes": num(fields[vote_idx]) or 0,
        "rate": rate(rate_raw),
        "rate_raw": rate_raw,
        "notes": "；".join(notes),
        "elected": False,
    }


def parse_totals(lines, start, end):
    totals = {}
    idx = start
    while idx < end:
        text = lines[idx].strip()
        if not text:
            idx += 1
            continue
        label = text.split("\t")[0].strip()
        if label not in TOTAL_LABELS:
            break
        parts = text.split("\t")
        value = parts[1].strip() if len(parts) > 1 else ""
        totals[label] = rate(value) if label == "投票率" else num(value)
        idx += 1
    return totals


def parse_candidate_tables(lines):
    headers = [idx for idx, line in enumerate(lines) if is_candidate_header(line)]
    tables = []
    for pos, header_idx in enumerate(headers):
        stop = headers[pos + 1] if pos + 1 < len(headers) else len(lines)
        total_idx = None
        for idx in range(header_idx + 1, stop):
            if lines[idx].strip().startswith("选举人数"):
                total_idx = idx
                break
        if total_idx is None:
            continue
        raw_rows = []
        current = None
        for idx in range(header_idx + 1, total_idx):
            text = lines[idx].rstrip()
            if not text.strip():
                continue
            if re.match(r"^\d+\t", text):
                if current:
                    raw_rows.append(current)
                current = text
            elif current is not None:
                current += " " + text.strip()
        if current:
            raw_rows.append(current)
        candidates = [row for row in (parse_candidate_row(raw) for raw in raw_rows) if row]
        tables.append({
            "header_idx": header_idx,
            "heading": find_heading(lines, header_idx),
            "candidates": candidates,
            "totals": parse_totals(lines, total_idx, stop),
        })
    return tables


# ---------------------------------------------------------------- 當選名單

def parse_seat_tables(lines):
    tables = []
    current = None
    for idx, line in enumerate(lines):
        text = line.strip()
        fields = [part.strip() for part in line.split("\t")]
        if fields and fields[0] == "选区" and "名额" in fields:
            current = {"header": fields, "rows": [], "start": idx}
            tables.append(current)
            continue
        if current is None:
            continue
        if (text.startswith("侨选立委遴选名单") or text.startswith("得票统计")
                or text.startswith("参考资料") or text.startswith("注释")
                or text.startswith("标注者") or text.startswith("分类")):
            current = None
            continue
        if not text or text.startswith("选区") or text.startswith("包含地区"):
            continue
        name_idx = None
        for pos, field in enumerate(fields):
            if re.fullmatch(r"\d+", field):
                name_idx = pos
                break
        if name_idx is None or name_idx == 0:
            if HEADING_RE.match(text) or text == "职业团体":
                current = None
            continue
        district_raw = "".join(fields[:name_idx])
        quota = int(fields[name_idx])
        current["rows"].append({
            "district_raw": district_raw,
            "quota": quota,
            "cells": fields[name_idx + 1:],
            "line": idx,
        })
    return [table for table in tables if table["rows"]]


def parse_party_columns(header, quota_idx):
    columns = []
    for raw in header[quota_idx + 1:]:
        party = clean_party(raw)
        if not party:
            continue
        if columns and columns[-1] == party:
            continue
        columns.append(party)
    return columns


def parse_seat_rows(table):
    header = table["header"]
    quota_idx = header.index("名额")
    parties = parse_party_columns(header, quota_idx)
    rows = []
    for row in table["rows"]:
        names = {}
        starred = set()
        for party, cell in zip(parties, row["cells"]):
            cell_names = []
            for raw_name in re.split(r"[、,，]", cell or ""):
                name = clean_name(raw_name)
                if not name:
                    continue
                cell_names.append(name)
                if "*" in raw_name or "＊" in raw_name:
                    starred.add(name)
            names[party] = cell_names
        rows.append({
            "district_raw": row["district_raw"],
            "quota": row["quota"],
            "names": names,
            "starred": starred,
        })
    return rows, parties


# ---------------------------------------------------------------- 行政區表

def parse_admin_tables(lines):
    """回傳 1969 型與 1975 型行政區表。"""
    admin_1969 = []
    admin_1975 = []
    current_district = None
    idx = 0
    while idx < len(lines):
        text = lines[idx].strip()
        if is_candidate_header(lines[idx]):
            current_district = find_heading(lines, idx) or current_district
        elif text == "选举区内行政区投票结果":
            probe = idx + 1
            while probe < len(lines) and not lines[probe].strip():
                probe += 1
            if probe >= len(lines):
                idx += 1
                continue
            first = lines[probe]
            if first.startswith("区\t") or first.startswith("县市\t"):
                # 1969 型：行政區、選民、投票、最高票、次高票、無效票、投票率
                row_idx = probe + 2  # 跳過「姓名/政黨…」副表頭
                while row_idx < len(lines):
                    row = lines[row_idx].strip()
                    if not row:
                        row_idx += 1
                        continue
                    parts = [part.strip() for part in row.split("\t")]
                    if (len(parts) < 12 or not re.fullmatch(r"[\d,]+", parts[1] or "")
                            or not re.fullmatch(r"[\d,]+", parts[2] or "")):
                        break
                    admin_1969.append({
                        "district": district_display(current_district),
                        "area": parts[0],
                        "electorate": num(parts[1]),
                        "votes": num(parts[2]),
                        "top_name": clean_name(parts[3]),
                        "top_party": clean_party(parts[4]),
                        "top_votes": num(parts[5]),
                        "top_rate": rate(parts[6]),
                        "second_name": clean_name(parts[7]),
                        "second_party": clean_party(parts[8]),
                        "second_votes": num(parts[9]),
                        "second_rate": rate(parts[10]),
                        "invalid": num(parts[11]),
                        "turnout": rate(parts[12]) if len(parts) > 12 else None,
                    })
                    row_idx += 1
                idx = row_idx
                continue
            if first.startswith("候选人\t"):
                # 1975 型：候選人 × 行政區（票數＋得票率）
                names_idx = probe + 1
                if names_idx >= len(lines):
                    idx += 1
                    continue
                areas = [part.strip() for part in lines[names_idx].split("\t") if part.strip()]
                row_idx = names_idx + 1
                while row_idx < len(lines):
                    row = lines[row_idx].strip()
                    if not row:
                        row_idx += 1
                        continue
                    parts = [part.strip() for part in row.split("\t")]
                    if len(parts) < 3 or not re.fullmatch(r"[\d,]+", parts[1] or ""):
                        break
                    candidate = clean_name(parts[0])
                    for area_idx, area in enumerate(areas):
                        vote_pos = 1 + area_idx * 2
                        rate_pos = vote_pos + 1
                        if vote_pos >= len(parts):
                            break
                        admin_1975.append({
                            "district": district_display(current_district),
                            "area": area,
                            "candidate": candidate,
                            "votes": num(parts[vote_pos]),
                            "rate": rate(parts[rate_pos]) if rate_pos < len(parts) else None,
                        })
                    row_idx += 1
                idx = row_idx
                continue
        idx += 1
    return admin_1969, admin_1975


# ---------------------------------------------------------------- 官方數字

def parse_cn_number(first, second):
    value = int(first.replace(",", ""))
    if second:
        value = value * 10000 + int(second.replace(",", ""))
    return value


def official_numbers(text):
    result = {"electorate": None, "votes": None, "turnout": None}
    match = re.search(
        r"选举人数为([\d,]+)(?:万([\d,]+))?.*?投票人数(?:为)?([\d,]+)(?:万([\d,]+))?",
        text,
    )
    if match:
        result["electorate"] = parse_cn_number(match.group(1), match.group(2))
        result["votes"] = parse_cn_number(match.group(3), match.group(4))
    match = re.search(r"^投票率\t([\d.]+)%", text, re.MULTILINE)
    if match:
        result["turnout"] = float(match.group(1))
    return result


def parse_date(text):
    match = re.search(r"^投票日\t(.+)$", text, re.MULTILINE)
    return match.group(1).strip() if match else ""


def parse_reelect_count(text):
    match = re.search(r"^改选数\t(\d+)席", text, re.MULTILINE)
    return int(match.group(1)) if match else None


# ---------------------------------------------------------------- 主流程

def build_year(year):
    path = os.path.join(SRC_DIR, "%d.txt" % year)
    with open(path, encoding="utf-8-sig") as handle:
        text = handle.read()
    lines = text.splitlines()

    candidate_tables = parse_candidate_tables(lines)
    seat_tables = parse_seat_tables(lines)
    main_tables = [table for table in seat_tables if "包含地区" not in table["header"]]
    overseas_tables = [table for table in seat_tables if "包含地区" in table["header"]]
    main_table = main_tables[0] if main_tables else None
    overseas_table = overseas_tables[0] if overseas_tables else None

    main_rows, main_parties = parse_seat_rows(main_table) if main_table else ([], [])
    overseas_rows, overseas_parties = (
        parse_seat_rows(overseas_table) if overseas_table else ([], []))

    # 依原表順序配對候選人表與當選名單
    pairs = list(zip(candidate_tables, main_rows))
    if len(candidate_tables) != len(main_rows):
        pairs = []
        seat_by_name = {district_display(row["district_raw"]): row for row in main_rows}
        for table in candidate_tables:
            key = district_display(table["heading"])
            pairs.append((table, seat_by_name.get(key)))

    districts = []
    for table, seat_row in pairs:
        raw = seat_row["district_raw"] if seat_row else table["heading"]
        display = district_display(table["heading"] or raw)
        note = district_note(raw) or district_note(table["heading"])
        candidates = table["candidates"]
        earned = set()
        if seat_row:
            for names in seat_row["names"].values():
                earned.update(names)
        for cand in candidates:
            cand["elected"] = cand["name"] in earned
        ranked = sorted(candidates, key=lambda item: -item["votes"])
        last_votes = None
        last_rank = 0
        for position, cand in enumerate(ranked, 1):
            if cand["votes"] != last_votes:
                last_rank = position
                last_votes = cand["votes"]
            cand["rank"] = last_rank
        districts.append({
            "raw": raw,
            "display": display,
            "note": note,
            "candidates": candidates,
            "totals": table["totals"],
            "seat": seat_row,
        })

    # 政黨資料
    party_votes = {}
    for district in districts:
        for cand in district["candidates"]:
            party_votes[cand["party"]] = party_votes.get(cand["party"], 0) + cand["votes"]

    valid_total = sum(district["totals"].get("有效票") or 0 for district in districts)
    invalid_total = sum(district["totals"].get("无效票") or 0 for district in districts)
    votes_total = sum(district["totals"].get("投票数") or 0 for district in districts)

    # 統計席次（區域等、僑選）
    def seat_counts(rows, parties, main=True):
        counts = {}
        for row in rows:
            for party in parties:
                for name in row["names"].get(party, []):
                    label = party
                    if main and year == 1986 and name in row["starred"] and party == "无党籍":
                        label = "无党籍（民主进步党）"
                    counts[label] = counts.get(label, 0) + 1
        return counts

    main_seats = seat_counts(main_rows, main_parties, main=True)
    overseas_seats = seat_counts(overseas_rows, overseas_parties, main=False)

    official = official_numbers(text)
    admin_1969, admin_1975 = parse_admin_tables(lines)

    # 行政區表的政黨補齊（1975 型）
    if admin_1975:
        party_lookup = {}
        for district in districts:
            for cand in district["candidates"]:
                party_lookup[(district["display"], cand["name"])] = cand["party"]
        for row in admin_1975:
            row["party"] = party_lookup.get((row["district"], row["candidate"]), "")

    return {
        "year": year,
        "session": SESSION[year],
        "date": parse_date(text),
        "reelect": parse_reelect_count(text),
        "official": official,
        "main_quota": sum(row["quota"] for row in main_rows),
        "overseas_quota": sum(row["quota"] for row in overseas_rows),
        "main_seats": main_seats,
        "overseas_seats": overseas_seats,
        "party_votes": party_votes,
        "valid_total": valid_total,
        "invalid_total": invalid_total,
        "votes_total": votes_total,
        "districts": districts,
        "admin_1969": admin_1969,
        "admin_1975": admin_1975,
        "candidate_count": sum(len(district["candidates"]) for district in districts),
    }


def format_seat_counts(counts):
    return "、".join(
        "%s %d" % (party, count)
        for party, count in sorted(counts.items(), key=lambda item: (-item[1], party_sort_key(item[0])))
        if count
    )


# ---------------------------------------------------------------- 寫出 Excel

HEADER_FILL = PatternFill("solid", fgColor="1F3864")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)


def style_sheet(ws, widths, number_formats=None, auto_filter=True):
    for col, width in enumerate(widths, 1):
        cell = ws.cell(row=1, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(col)].width = width
    ws.row_dimensions[1].height = 32
    ws.freeze_panes = "A2"
    if auto_filter and ws.max_row > 1:
        ws.auto_filter.ref = ws.dimensions
    for col, fmt in (number_formats or {}).items():
        for row in range(2, ws.max_row + 1):
            ws.cell(row=row, column=col).number_format = fmt
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="center")


def write_summary(wb, years_data):
    ws = wb.active
    ws.title = "總覽"
    ws.append([
        "年份", "屆次", "投票日", "改選數", "區域等名額", "僑選名額", "名額合計",
        "選舉人數(官方)", "投票數(官方)", "分區投票數合計", "有效票(分區合計)",
        "無效票(投票數−有效票)", "無效票(分區表合計)", "投票率(%)",
        "候選人數", "選區數", "區域等席次政黨分布", "僑選席次政黨分布", "備註",
    ])
    for data in years_data:
        official = data["official"]
        electorate = official["electorate"]
        votes = official["votes"]
        valid = data["valid_total"] or None
        invalid = votes - valid if votes is not None and valid is not None else None
        turnout = official["turnout"]
        if turnout is None and electorate and votes is not None:
            turnout = round(votes / electorate * 100, 2)
        ws.append([
            data["year"], data["session"], data["date"], data["reelect"],
            data["main_quota"], data["overseas_quota"],
            data["main_quota"] + data["overseas_quota"],
            electorate, votes, data["votes_total"], valid, invalid,
            data["invalid_total"], turnout,
            data["candidate_count"], len(data["districts"]),
            format_seat_counts(data["main_seats"]),
            format_seat_counts(data["overseas_seats"]) or "—",
            YEAR_NOTES.get(data["year"], ""),
        ])
    style_sheet(ws, [8, 22, 14, 9, 10, 9, 9, 12, 12, 13, 13, 14, 14, 9, 9, 7, 46, 34, 70],
                number_formats={8: "#,##0", 9: "#,##0", 10: "#,##0", 11: "#,##0",
                                12: "#,##0", 13: "#,##0", 14: "0.00"})
    for row in ws.iter_rows(min_row=2, min_col=17, max_col=19):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)


def write_party_seats(wb, years_data):
    ws = wb.create_sheet("政黨席次")
    ws.append(["年份", "類別", "政黨", "席次", "區域得票數", "得票率(%)", "備註"])
    for data in years_data:
        total_valid = data["valid_total"]
        parties = set(data["main_seats"]) | set(data["party_votes"])
        for party in sorted(
                parties,
                key=lambda name: (-data["main_seats"].get(name, 0),
                                  -data["party_votes"].get(name, 0),
                                  party_sort_key(name))):
            seats = data["main_seats"].get(party, 0)
            votes = data["party_votes"].get(party, 0)
            note = ""
            if data["year"] == 1986 and party == "无党籍（民主进步党）":
                note = "原表以無黨籍參選，姓名標*者 12 席"
            elif data["year"] in (1980, 1983) and party == "无党籍":
                note = "含黨外聯誼會標*者"
            elif seats == 0:
                note = "有得票、未當選"
            ws.append([
                data["year"], "區域等", party, seats, votes,
                round(votes / total_valid * 100, 2) if votes and total_valid else None,
                note,
            ])
        for party, seats in sorted(
                data["overseas_seats"].items(),
                key=lambda item: (-item[1], party_sort_key(item[0]))):
            note = "總統遴選；無區域得票"
            if data["year"] == 1975:
                note += "；第一區名額1表列2名、第三區名額5表列4名"
            ws.append([data["year"], "僑選", party, seats, None, None, note])
    style_sheet(ws, [8, 9, 28, 7, 13, 10, 46],
                number_formats={5: "#,##0", 6: "0.00"})
    for row in ws.iter_rows(min_row=2, min_col=7, max_col=7):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)


def write_candidates(wb, years_data):
    ws = wb.create_sheet("候選人得票")
    ws.append([
        "年份", "選區", "選區說明", "號次", "候選人", "籍貫", "政黨（原文）",
        "政黨（標準化）", "得票數", "得票率(%)", "名次", "是否當選", "注記",
    ])
    for data in years_data:
        for district in data["districts"]:
            for cand in district["candidates"]:
                ws.append([
                    data["year"], district["display"], district["note"],
                    cand["number"], cand["name"], cand["birthplace"],
                    cand["party_raw"], cand["party"], cand["votes"],
                    cand["rate"], cand.get("rank"), "是" if cand["elected"] else "",
                    cand["notes"],
                ])
    style_sheet(ws, [8, 22, 26, 6, 11, 9, 28, 24, 11, 10, 6, 8, 20],
                number_formats={9: "#,##0", 10: "0.00"})


def write_checks(wb, years_data):
    ws = wb.create_sheet("選區核對")
    ws.append([
        "年份", "選區", "名額", "候選人數", "候選人得票合計", "有效票",
        "差額(候選合計-有效票)", "當選人數", "備註",
    ])
    for data in years_data:
        for district in data["districts"]:
            candidates = district["candidates"]
            total = sum(cand["votes"] for cand in candidates)
            valid = district["totals"].get("有效票")
            elected = sum(1 for cand in candidates if cand["elected"])
            quota = district["seat"]["quota"] if district["seat"] else None
            notes = []
            if valid is not None and total != valid:
                notes.append("候選人票數合計與有效票差 %+d" % (total - valid))
            if quota is not None and elected != quota:
                notes.append("當選人數 %d / 名額 %d" % (elected, quota))
            if valid is None:
                notes.append("原表有效票空白")
            numbers = [cand["number"] for cand in candidates]
            if numbers:
                missing = [number for number in range(1, max(numbers) + 1)
                           if number not in set(numbers)]
                if missing:
                    notes.append("原表缺號次 " + "、".join(str(number) for number in missing))
            ws.append([
                data["year"], district["display"], quota, len(candidates), total,
                valid, (total - valid) if valid is not None else None,
                elected, "；".join(notes),
            ])
    style_sheet(ws, [8, 24, 7, 9, 14, 12, 18, 9, 40],
                number_formats={5: "#,##0", 6: "#,##0", 7: "+#,##0;-#,##0;0"})


def write_admin_1969(wb, years_data):
    ws = wb.create_sheet("行政區_1969")
    ws.append([
        "年份", "選區", "行政區", "選民人數", "投票人數",
        "最高票候選人", "政黨", "得票數", "得票率(%)",
        "次高票候選人", "政黨", "得票數", "得票率(%)",
        "無效票", "投票率(%)",
    ])
    for data in years_data:
        for row in data["admin_1969"]:
            ws.append([
                data["year"], row["district"], row["area"], row["electorate"],
                row["votes"], row["top_name"], row["top_party"], row["top_votes"],
                row["top_rate"], row["second_name"], row["second_party"],
                row["second_votes"], row["second_rate"], row["invalid"],
                row["turnout"],
            ])
    style_sheet(ws, [8, 22, 12, 11, 11, 13, 22, 10, 10, 13, 22, 10, 10, 9, 9],
                number_formats={4: "#,##0", 5: "#,##0", 8: "#,##0", 9: "0.00",
                                12: "#,##0", 13: "0.00", 14: "#,##0", 15: "0.00"})


def write_admin_1975(wb, years_data):
    ws = wb.create_sheet("行政區_1975")
    ws.append(["年份", "選區", "行政區", "候選人", "政黨", "得票數", "得票率(%)"])
    for data in years_data:
        for row in data["admin_1975"]:
            ws.append([
                data["year"], row["district"], row["area"], row["candidate"],
                row.get("party", ""), row["votes"], row["rate"],
            ])
    style_sheet(ws, [8, 22, 10, 12, 24, 11, 10],
                number_formats={6: "#,##0", 7: "0.00"})


def write_notes(wb):
    ws = wb.create_sheet("說明")
    rows = [
        ("資料來源", "LegislationYuan/1992-2024District/video1948-2004/data/{1969,1972,1975,1980,1983,1986,1989}.txt（維基百科選舉條目與投票結果列表）。"),
        ("席次", "區域、山胞及職業團體席次取自主條目「當選名單」表，依原表姓名計數；僑選席次取自「僑選立委遴選名單」表。名額合計另以各表「名額」欄加總。"),
        ("資訊框席次", "各年條目右上資訊框的「贏得席次」與當選名單姓名計數不完全一致，本表一律採用當選名單："
                     "1969 框列國民黨 11 席（實為國民黨 8、無黨籍 3）；"
                     "1972 框列 50／1（名單為國民黨 41、無黨籍 9、青年黨 1）；"
                     "1975 框列 51／1（名單為國民黨 43、無黨籍 8、青年黨 1）；"
                     "1980 框列 58／9（9 僅指標*黨外；區域等實際國民黨 58、無黨籍 12，另僑選 27 未列）；"
                     "1983 框列 83／6（6 僅指標*黨外；無黨籍含僑選共 12，青年黨 2、民社黨 1 未列）；"
                     "1986、1989 框列與名單一致。"),
        ("得票", "候選人得票、有效票、投票率取自「投票結果列表」各選區表；全國選舉人數、投票數、投票率取自主條目「舉行」段落與資訊框。"),
        ("無效票", "總覽「無效票(投票數−有效票)」＝官方投票數−各選區有效票合計；「無效票(分區表合計)」為各選區表列無效票相加。"
                 "兩者差異（分區表合計−推算）：1972 +2,050、1975 −197,047、1983 −501、1986 −8,326"
                 "（漁民、商業團體原表無效票空白）、1989 −2,001；1969、1980 相符。"
                 "「分區投票數合計」與官方投票數差異：1972 +2,050、1975 −197,048、1983 −491、"
                 "1986 −139,950（多個團體的選舉人數/投票數空白）、1989 −2,001；1969、1980 相符。"
                 "以上均為原表數字問題，本表不調整。"),
        ("當選判定", "以當選名單的姓名與候選人表姓名比對；原表「當選標記」欄多為空白，故不採用。"),
        ("1986 民進黨", "1986 年民進黨候選人以無黨籍參選，候選人表政黨欄作「無黨籍（民主進步黨）」；當選名單中姓名標*的無黨籍者亦歸入此類。"),
        ("1980/1983 黨外", "當選名單中姓名標*者為黨外聯誼會成員；本表仍依原表政黨欄計入無黨籍，僅在備註說明。"),
        ("資料落差", "部分選區候選人得票合計與表列有效票有差異，為原表數字如此，本表不調整；"
                     "明細見「選區核對」。較大者：1969 台北市 −5；1975 台北市 −180、"
                     "台灣省第二選區 +200,000（呂學儀 290,165；若作 90,165，三人合計恰等於有效票 609,367，"
                     "疑為原表多打一個 2，本表照原樣保留）；"
                     "1980 台灣省第三選區 −67,351（原表缺號次 5）；1989 各職業團體合計較有效票少"
                     "（農民 −9,270、漁民 −9,793、勞工 −165,640、工業 −11,573、商業 −24,868、"
                     "教育 −14,481），故 1989 政黨得票率合計 97.43%。"),
        ("1986 空白欄", "1986 年農民、漁民、工人、工業、商業、教育團體的選舉人數/投票數/無效票/投票率"
                       "部分空白；總覽的全國選舉人數、投票數、投票率取自主條目「舉行」段落與資訊框，"
                       "有效票為各選區表列有效票合計，無效票＝全國投票數−有效票。"),
        ("行政區表", "1969 年表為「最高票/次高票候選人」格式；1975 年表為「候選人 × 行政區」格式。其他年份的 txt 沒有行政區明細表。"),
        ("投影片", "本工作簿只整理 txt 既有數字，不含圖形或地圖。"),
    ]
    ws.append(["項目", "說明"])
    for item in rows:
        ws.append(list(item))
    style_sheet(ws, [18, 120], auto_filter=False)
    for row in ws.iter_rows(min_row=2, min_col=2, max_col=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)


def main():
    years_data = [build_year(year) for year in YEARS]

    print("年份  區域等名額  僑選  候選人  選區  有效票合計  官方投票數")
    for data in years_data:
        print("%d  %8d  %4d  %6d  %4d  %10s  %10s" % (
            data["year"], data["main_quota"], data["overseas_quota"],
            data["candidate_count"], len(data["districts"]),
            format(data["valid_total"], ","),
            format(data["official"]["votes"], ",") if data["official"]["votes"] else "—"))

    wb = Workbook()
    write_summary(wb, years_data)
    write_party_seats(wb, years_data)
    write_candidates(wb, years_data)
    write_checks(wb, years_data)
    write_admin_1969(wb, years_data)
    write_admin_1975(wb, years_data)
    write_notes(wb)

    os.makedirs(os.path.dirname(OUT_XLSX), exist_ok=True)
    wb.save(OUT_XLSX)
    print("寫出 %s" % OUT_XLSX)


if __name__ == "__main__":
    main()
