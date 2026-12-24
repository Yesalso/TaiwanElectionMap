# -*- coding: utf-8 -*-
"""
build_boards_en.py —— 2026 九合一「英文版」看板建置器（不覆蓋中文看板）

流程（對照 LegislationYuan/1992-2024District/video1948-2004）：
  1. 讀 board/EN_TEXT.md 的 `| 中文 | English |` 對照表 → 介面文字／職稱／縣市／政黨／人名。
  2. 讀 Mayors/2026NineInOne/english_wiki.txt → 22 縣市候選人英文名、政黨英文名、
     得票數、得票率、各縣市有效票總數（以及有列出彙總數的縣市）。
     ★ 英文看板的「得票資料一律以 english_wiki.txt 為準」：
         - 縣市候選人：nameEn / partyEn / votes / pct 全部取自 wiki 的
           Candidate / Party / Votes / % 表；有效票 = wiki 的 Total 列。
         - 全國看板（政黨版）：各黨得票／得票率／席次照 wiki 的 Overall 表印出的原文
           （DPP 為 6,035,152／48.04%；即使與資訊框略有出入也照 Overall 表）。
     wiki 未列出的介面文字（例如 19 個縣市沒有列出 Invalid/Registered 彙總列）才退回
     中文看板 meta 的同欄位；無效票等不是「得票」的部分沿用 meta。
  3. 以中文看板的 meta.json 為骨架（幾何 layout、色彩 color、政黨縮寫 partyShort、
     照片用中文名 name/rawName 都不動），另存：
        src/boards_en/<id>/meta.json
        dist/boards_en/<id>/board.js
        dist/boards_en/<id>/board.files.js   （僅把全國圖例／英文地圖換成 *_en）
        dist/boards_en/<id>/index.html       （複製自中文版 dist/boards/<id>）
  4. 中文看板（src/boards、dist/boards、dist/dist_png、dist/dist_png_photo）完全不動。

用法：
  python -X utf8 src/tools/build_boards_en.py            # 建置 24 場（22 縣市 + 全國 + 全國2）
  python -X utf8 src/tools/build_boards_en.py --check    # 只核對 wiki ↔ 中文資料，不寫檔
"""
import argparse
import copy
import json
import re
import shutil
import sys
from pathlib import Path

BOARD = Path(__file__).resolve().parents[2]          # ...\2026NineInOne\board
PROJ = BOARD.parent                                   # ...\2026NineInOne
WIKI = PROJ / 'english_wiki.txt'
EN_TEXT = BOARD / 'EN_TEXT.md'
SRC_CN = BOARD / 'src' / 'boards'
DIST_CN = BOARD / 'dist' / 'boards'
SRC_EN = BOARD / 'src' / 'boards_en'
DIST_EN = BOARD / 'dist' / 'boards_en'

TITLE_ZH = '2026年九合一選舉'
TITLE_EN = '2026 Nine-in-One Elections'
DATE_EN = '28 Nov'

# 中文看板縣市 → wiki 條目「Mayoral and county magistrate elections」各節標題
WIKI_HEAD = {
    '臺北市': 'Taipei', '新北市': 'New Taipei', '桃園市': 'Taoyuan', '臺中市': 'Taichung',
    '臺南市': 'Tainan', '高雄市': 'Kaohsiung', '基隆市': 'Keelung City',
    '新竹市': 'Hsinchu City', '嘉義市': 'Chiayi City', '新竹縣': 'Hsinchu County',
    '苗栗縣': 'Miaoli County', '彰化縣': 'Changhua County', '南投縣': 'Nantou County',
    '雲林縣': 'Yunlin County', '嘉義縣': 'Chiayi County', '屏東縣': 'Pingtung County',
    '宜蘭縣': 'Yilan County', '花蓮縣': 'Hualien County', '臺東縣': 'Taitung County',
    '澎湖縣': 'Penghu County', '金門縣': 'Kinmen County', '連江縣': 'Lienchiang County',
}

# 卡片標籤／小卡副行的政黨英文：國民黨、民進黨用全名（小型大寫排版），其餘同 wiki 名稱
PARTY_LABEL = {
    'Kuomintang': 'Kuomintang',
    'Democratic Progressive Party': 'Democratic Progressive Party',
    "Taiwan People's Party": 'TPP',
    'Independent': 'Independent',
    # wiki 縣市表寫全稱「Third Force Promoting Unity Alliances」，同一份 wiki 的全國
    # Overall 表寫「Third Force Alliances」；看板政黨標籤用較短的 Overall 表寫法。
    'Third Force Promoting Unity Alliances': 'Third Force Alliances',
}

# wiki Overall 表（英文黨名） → 中文看板全國場 candidate.party
OVERALL_TO_ZH = {
    'Kuomintang': '中國國民黨',
    'Democratic Progressive Party': '民主進步黨',
    "Taiwan People's Party": '台灣民眾黨',
    'Independent': '無黨籍',
    'Labor Party': '台灣工黨',
    'Taiwan Solidarity Party': '台灣團結聯盟',
    'Third Force Alliances': '三勢團結促進聯盟',
    'Law Justice Party': '司法正義黨',
    'FoRmosan SoR Party': '臺灣SoR無法黨',
    'Taiwan Mahjong Greatest Party': '台灣麻將最大黨',
    'Judicial Revolution Party': '司法改革黨',
}
# 全國場主卡／小卡／其他清單的 nameEn
NAT_NAME_EN = {
    '中國國民黨': 'Kuomintang',
    '民主進步黨': 'Democratic Progressive Party',
    '台灣民眾黨': 'TPP',
    '無黨籍': 'Independent',
}
# 頁眉右側「現任首長」的政黨只寫縮寫（KMT / DPP），不寫全名
HEADER_PARTY_SHORT = {
    'Kuomintang': 'KMT',
    'Democratic Progressive Party': 'DPP',
}
# 精簡後的看板標籤（政黨縮寫欄位）
NAT_CHIP_EN = {
    '中國國民黨': 'Kuomintang',
    '民主進步黨': 'Democratic Progressive Party',
    '台灣民眾黨': 'TPP',
    '無黨籍': 'Independent',
    '台灣工黨': 'Other Parties',
    '台灣團結聯盟': 'Other Parties',
    '三勢團結促進聯盟': 'Other Parties',
    '司法正義黨': 'Other Parties',
    '臺灣SoR無法黨': 'Other Parties',
    '台灣麻將最大黨': 'Other Parties',
    '司法改革黨': 'Other Parties',
}


# --------------------------------------------------------------------------
# EN_TEXT.md 解析
# --------------------------------------------------------------------------
def parse_en_text(path):
    """回傳 {section: {zh: en}}；只吃 2 欄的 markdown 表格。"""
    sections, cur = {}, None
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if line.startswith('## '):
            cur = line[3:].strip().split('（')[0].strip()   # 去掉「（看板標題下一行）」這類括號註記
            sections[cur] = {}
            continue
        if cur is None or not line.startswith('|'):
            continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        if len(cells) < 2:
            continue
        a, b = cells[0], cells[1]
        if a in ('中文', '') or re.fullmatch(r'-{3,}', a):
            continue
        sections[cur][a] = b
    return sections


def need(sec, key, where='EN_TEXT'):
    if key not in sec:
        raise KeyError('[%s] 缺少詞條：%r' % (where, key))
    return sec[key]


# --------------------------------------------------------------------------
# english_wiki.txt 解析
# --------------------------------------------------------------------------
def _int(s):
    return int(s.replace(',', '').strip())


def parse_wiki(path):
    lines = path.read_text(encoding='utf-8').splitlines()

    # ---- 1) 22 縣市 Candidate / Party / Votes / % 表 ----
    heads = set(WIKI_HEAD.values())
    start = lines.index('Mayoral and county magistrate elections')
    sec, cur, i = {}, None, start
    while i < len(lines):
        l = lines[i]
        if l in heads and i + 1 < len(lines) and (
                lines[i + 1].startswith('See also') or lines[i + 1].startswith('Candidate\t')):
            cur = l
            sec[cur] = {'rows': [], 'stats': {}, 'total': None}
            i += 1
            continue
        if cur and l.startswith('Candidate\t'):
            i += 1
            while i < len(lines):
                r = lines[i]
                if not r.strip():
                    break
                if r.startswith('Total'):
                    sec[cur]['total'] = _int(r.split('\t')[1])
                    break
                p = r.split('\t')
                if len(p) >= 4:
                    sec[cur]['rows'].append({
                        'name': p[0].strip(),
                        'party': p[1].strip(),
                        'votes': _int(p[2]),
                        'pct': float(p[3]),
                    })
                i += 1
            continue
        if cur:
            for pre, key in (('Valid votes\t', 'valid'), ('Invalid/blank votes\t', 'invalid'),
                             ('Total votes\t', 'total')):
                if l.startswith(pre):
                    p = l.split('\t')
                    sec[cur]['stats'][key] = _int(p[1])
            if l.startswith('Registered voters/turnout\t'):
                p = l.split('\t')
                sec[cur]['stats']['electorate'] = _int(p[1])
                sec[cur]['stats']['turnout'] = float(p[2])
        i += 1
    missing = [h for h in WIKI_HEAD.values() if h not in sec or not sec[h]['rows']]
    if missing:
        raise RuntimeError('wiki 缺少縣市表：%s' % missing)
    for h, w in sec.items():
        s = sum(r['votes'] for r in w['rows'])
        if w['total'] != s:
            raise RuntimeError('wiki %s 的 Total(%s) != 各候選人合計(%s)' % (h, w['total'], s))

    # ---- 2) 全國 Overall 表 + 資訊框 ----
    overall, total_votes = {}, None
    registered, turnout_txt, popular = None, None, None
    for k, l in enumerate(lines):
        if l.startswith('Registered\t') and registered is None:
            registered = _int(re.sub(r'\[\d+\]', '', l.split('\t')[1]))
        elif l.startswith('Turnout\t') and turnout_txt is None:
            turnout_txt = re.sub(r'\[\d+\]', '', l.split('\t')[1]).strip()
        elif l.startswith('Popular vote\t') and popular is None:
            popular = [_int(x) for x in l.split('\t')[1:4]]

    k0 = lines.index('Party\tMagistrates, mayors\tCouncillors')
    i = k0 + 1
    while i < len(lines):
        l = lines[i]
        if l.startswith('Total\t'):
            total_votes = _int(l.split('\t')[1])
            break
        p = l.split('\t')
        if len(p) >= 6 and p[1].strip().replace(',', '').isdigit():
            seats = _int(p[4]) if p[4].strip().isdigit() else 0
            overall[p[0].strip()] = {'votes': _int(p[1]), 'pct': float(p[2].strip('%')), 'seats': seats}
        i += 1
    if not overall or total_votes is None:
        raise RuntimeError('wiki 解析不到 Overall 表')

    # ★ 得票數／得票率一律照 english_wiki.txt 原文（Overall 表）——
    # DPP 該列印 6,035,152／48.04%，與資訊框 6,032,152 及 Total 略有出入，
    # 仍以 Overall 表印出的數字為準（使用者要求：資料須依據 wiki 原文）。
    dpp_row = overall['Democratic Progressive Party']
    if popular and dpp_row['votes'] != popular[1]:
        print('  · wiki Overall 表 DPP 得票 %s（資訊框 %s）→ 採用 Overall 表原文'
              % ('{:,}'.format(dpp_row['votes']), '{:,}'.format(popular[1])))
    s = sum(v['votes'] for v in overall.values())
    if s != total_votes:
        print('  · 注意：wiki Overall 各黨得票合計 %s 與 Total %s 相差 %s（保留 wiki 原文）'
              % ('{:,}'.format(s), '{:,}'.format(total_votes),
                 '{:,}'.format(s - total_votes)))
    for name, row in overall.items():
        calc = row['votes'] / total_votes * 100
        if abs(calc - row['pct']) > 0.0051:
            print('  · 注意：wiki %s 得票率 %s%% 與 votes/Total=%.4f%% 略有出入（保留 wiki 原文）'
                  % (name, row['pct'], calc))

    return {
        'counties': sec,
        'overall': overall,
        'total': total_votes,
        'registered': registered,
        'turnout': turnout_txt,
        'popular': popular,
    }


# --------------------------------------------------------------------------
# 單場轉換
# --------------------------------------------------------------------------
def party_en_of(wiki_party):
    return PARTY_LABEL.get(wiki_party, wiki_party)


def wrap_big_name(name):
    """英文姓名比中文寬很多：第 3 名高卡（big.nameSize=50、maxTextW=300）放不下時，
    照 video1948-2004 的英文做法「長英文名拆成兩行，不縮字」—— 引擎的 wrapName()
    本來就會把 name 以 '\\n' 拆行，bigStackHeight() 也會跟著加行高。
    只有 >= 11 個字元且含空格的姓名才拆；以「最長的半行最短」為準（'Li Wu' / 'Ying-chih'）。"""
    name = name.strip()
    if len(name) < 11 or ' ' not in name:
        return name
    words = name.split(' ')
    if len(words) == 2:
        return '\n'.join(words)
    best = None
    for k in range(1, len(words)):
        a, b = ' '.join(words[:k]), ' '.join(words[k:])
        score = (max(len(a), len(b)), abs(len(a) - len(b)))
        if best is None or score < best[0]:
            best = (score, a + '\n' + b)
    return best[1]


# 英文版小卡（第 4 名以後）共同字級：比中文版把得票率放大（32 → 40）、
# 票數 23 → 28、姓名 27 → 28；文字欄寬上限 250 → 280 讓長英文黨名副行不縮字。
# 位置微調：票數基線 152 → 154，讓 40px 得票率與 28px 票數不黏在一起。
EN_MINOR_BASE = {
    'nameSize': 28, 'subSize': 17,
    'pctSize': 40, 'votesSize': 28, 'votesCjkSize': 16,
    'maxTextW': 280,
    'votesBase': 154,
}


# 全國英文看板：英文黨名（Taiwan Mahjong Greatest Party 等）遠比中文 4~7 字長，
# 小卡帶 1430px 塞不下 2 張小卡 + 7 個小黨清單。英文版逐場覆寫 layout.minors：
#   - smallMax 2 → 1：只留 TPP 小卡（有主席姓名），司法正義黨起 7 黨全走「其他政黨」清單；
#   - big.nameSize 50 → 46：「Independent」單字無法拆行，略降字級讓高卡不再吃滿 537px；
#   - others 清單：7 列在 226px 高度內，字級 22 → 26、列高 29、內距縮小，
#     長英文黨名一行完整顯示不縮字（othersMaxTextW 420 → 520）。
#   - 全國看板數字放大：主卡得票率 128 → 142、票數 80 → 96；
#     高卡得票率 62 → 82、票數 38 → 52；TPP 小卡得票率 42、票數 30。
# 這些只是 ENG 看板的版面覆寫（寫在 boards_en/<id> 的 layout），中文看板不動。
# 英文版主卡「政黨列」（色卡下方的徽章＋黨名；全國看板另有右／左側席次牌）：
# 統一在 boards_en 的 meta.layout.chip 覆寫，中文看板完全不受影響。
# - 縣市看板：徽章 79.8 → 112（×1.4，chip.h 84 → 112）、黨名 40 → 56（×1.4）、
#   列寬 452 → 520（兩側各留 12px 內距、徽章與黨名間距 12px），讓「Democratic
#   Progressive Party」仍是單行（放不下才縮字，最小 10px）。
# - 全國看板：徽章 79.8 → 108（×1.35）、黨名 40 → 46、列寬 452 → 580，
#   席次牌水平寬度固定 160（版面座標；4K 出圖 ×1.5 = 240px）。
EN_COUNTY_CHIP = {
    'w': 520, 'h': 112, 'y': 922,
    'nameSize': 56, 'markRatio': 1.0,
    'padX': 12, 'gap': 12,
}
EN_NATIONAL_CHIP = {
    'w': 580, 'h': 108, 'y': 928,
    'nameSize': 46, 'markRatio': 1.0,
    'padX': 12, 'gap': 12,
    'seatW': 160,
}


def national_layout(layout):
    lay = copy.deepcopy(layout)
    mm = lay.setdefault('minors', {})
    mm.update(EN_MINOR_BASE)
    mm.update({
        'smallMax': 1,
        'othersMaxTextW': 520,
        'maxTextW': 320,
        'nameSize': 30, 'subSize': 19,
        'pctSize': 42, 'votesSize': 30,
        'nameCy': 40, 'subCy': 74,
        'pctBase': 123, 'votesBase': 153,
    })
    mm['big'] = {
        'h': 288, 'radius': 18,
        'padL': 18, 'padR': 22, 'padV': 24,
        'blockAspect': 452.0 / 620.0, 'blockRadius': 13,
        'blockGap': 22,
        'nameSize': 46, 'subSize': 22, 'partySize': 18,
        'lineGap1': 12, 'lineGap2': 8,
        'stackGap': 16,
        'votesGap': 6,
        'pctSize': 82, 'votesSize': 52, 'votesCjkSize': 26,
        'capRatio': 0.72,
        'maxTextW': 340,
        'scaleMin': 0.8, 'scaleMax': 1.15,
    }
    mm['others'] = {
        'title': '', 'titleSize': 22,
        'padV': 8, 'padL': 18, 'padR': 18,
        'rowH': 29, 'minRowH': 22,
        'maxH': 226,                      # 全國2 主圖（村里圖）墨跡底 ~y1205，清單格頂要留在其下
        'size': 26,
        'dash': '-',
        'dashGap': 10, 'colGap': 18,
        'rule': True,
        'ruleColor': 'rgba(255,255,255,0.07)',
        'maxTextW': 520,
    }
    lay['candidate'] = {'pct': {'size': 142}, 'votes': {'size': 96}}
    lay['chip'] = dict(EN_NATIONAL_CHIP)
    lay['name'] = {'y': 1118}
    return lay


# 少數縣市「小卡副行是小黨長英文名」＋「高卡姓名長」→ 2 張小卡 + 清單格會超過 1430px 帶寬
# 被引擎壓到 0.69~0.84 倍。英文版逐場把小卡減到 1 張（smallMax=1），其餘照票數進清單格
# （姓名、票數完整保留；只是不再是小卡），整條小卡帶就能以原字級放進同一幾何。
COUNTY_MINORS_SMALLMAX1 = {'2026-taipei', '2026-kinmen', '2026-penghu'}


# ★ 2026-12-24（需求）：高雄、連江的地圖重排，讓地圖不壓到左右候選人欄
# （含放大後的主卡政黨列與下方小卡帶）。座標皆為版面 2560×1440。
# 高雄：主圖內容縮到 713×878（x600..1313、y250..1128，避開下方小卡帶 y1144），
#       輔圖內容 577×710 放在右側（x1353..1930、y334..1044，離右欄 ≥60px）。
# 連江：主圖內容縮到 1360×1080（x600..1960、y250..1330），
#       輔圖維持原尺寸放到 L 形空位（x1045..1898、y720..1398）。
EN_MAP_OVERRIDES = {
    '2026-kaohsiung': {
        'map':  {'x': 594.6, 'y': 241.1, 'w': 724.2, 'h': 896.0},
        'map2': {'x': 1348.0, 'y': 325.7, 'w': 587.2, 'h': 726.7},
    },
    '2026-lienjiang': {
        'map':  {'x': 585.4, 'y': 235.1, 'w': 1388.8, 'h': 1109.4},
        'map2': {'x': 1037.1, 'y': 713.8, 'w': 869.0, 'h': 690.0},
    },
}


def county_layout(bid, layout):
    lay = copy.deepcopy(layout)
    mm = lay.setdefault('minors', {})
    mm.update(EN_MINOR_BASE)
    if bid in COUNTY_MINORS_SMALLMAX1:
        mm['smallMax'] = 1
    lay['chip'] = dict(EN_COUNTY_CHIP)
    lay['name'] = {'y': 1118}
    if bid in EN_MAP_OVERRIDES:
        for key, ov in EN_MAP_OVERRIDES[bid].items():
            lay.setdefault(key, {}).update(ov)
    return lay


def clean_role(role):
    """英文頁眉角色：Incumbent 後面不要再接 Mayor/Magistrate/President；
    代理首長只留 Acting。"""
    s = (role or '').strip()
    if s.startswith('Incumbent'):
        return 'Incumbent'
    if s.startswith('Acting'):
        return 'Acting'
    return s


def transform_county(obj, wiki, gloss, src_id):
    meta = obj['meta']
    county = meta['county']
    w = wiki['counties'][WIKI_HEAD[county]]
    cn = dict(meta)                                     # 原中文數值備查

    # ---- 候選人：名字／政黨／票數／得票率 全部以 wiki 為準 ----
    # 中文看板 meta 的票數可能仍是舊版統計（例如重新計票後更新），因此不再用票數
    # 當對照鍵：先用既有英文 meta 的「英文姓名（正規化空白）→ 號次」橋接，
    # 再依號次對到中文看板骨架的候選人（中文姓名／照片 key 保持不變）。
    def _norm(n):
        return ' '.join(str(n).split())
    prev_path = SRC_EN / src_id / 'meta.json'
    prev = json.loads(prev_path.read_text(encoding='utf-8')) if prev_path.is_file() else None
    if prev:
        prev_by_name = {_norm(c['nameEn']): c for c in prev['candidates']}
    else:
        prev_by_name = {}
    cn_by_num = {c['number']: c for c in obj['candidates']}
    wiki_by_num = {}
    for r in w['rows']:
        nm = _norm(r['name'].rstrip('*').strip())
        pc = prev_by_name.get(nm)
        if pc is None:
            raise RuntimeError('%s：wiki 候選人英文名 %r 在既有英文看板找不到對應號次' % (county, nm))
        wiki_by_num[pc['number']] = r
    if set(wiki_by_num) != set(cn_by_num):
        raise RuntimeError('%s：wiki 候選人號次 %s 與中文看板 %s 對不上'
                           % (county, sorted(wiki_by_num), sorted(cn_by_num)))
    matched = {}
    for c in obj['candidates']:
        r = wiki_by_num[c['number']]
        c['nameEn'] = r['name'].rstrip('*').strip()
        c['partyEn'] = party_en_of(r['party'])
        c['votes'] = r['votes']
        c['pct'] = r['pct']
        matched[c['key']] = (c['name'], r['name'])
        # 防重複名（例如同一人）
    if len(set(v[1] for v in matched.values())) != len(matched):
        raise RuntimeError('%s：英文名重複 %s' % (county, matched))

    # 第 3 名（高卡）英文名不再預先拆行：引擎會把整行等比縮字塞進文字欄，
    # 姓名維持單行、不換行（使用者要求）。
    ranked = sorted(obj['candidates'], key=lambda c: -c['votes'])
    # ★ 每場縣市看板：得票數最高的候選人貼「當選標誌」。
    for c in obj['candidates']:
        c['elected'] = False
    if ranked:
        ranked[0]['elected'] = True

    # ---- 有效票／無效票／選舉人數／投票率 ----
    st = w['stats']
    valid = w['total']
    if all(k in st for k in ('valid', 'invalid', 'total', 'electorate', 'turnout')):
        invalid, cast, elec, turnout = st['invalid'], st['total'], st['electorate'], st['turnout']
        src_note = 'wiki'
    else:
        invalid = cn['invalidVotes']
        elec = cn['electorate']
        cast = valid + invalid
        turnout = round(cast / elec * 100, 2)
        src_note = 'wiki(有效票) + meta(無效票/選舉人數)'
    meta['lang'] = 'en'
    meta['election'] = TITLE_EN
    meta['dateEn'] = meta.get('dateEn') or DATE_EN
    meta['countyEn'] = need(gloss['縣市'], county)
    meta['validVotes'] = valid
    meta['invalidVotes'] = invalid
    meta['electorate'] = elec
    meta['castVotes'] = cast
    meta['turnout'] = turnout

    # ---- 頁眉：職稱／姓名／政黨 / 四行數據 ----
    hdr = meta['header']
    hdr['role'] = clean_role(need(gloss['頁眉現任首長角色'], hdr['role']))
    hdr['name'] = need(gloss['頁眉首長與黨主席姓名'], hdr['name'])
    hdr['party'] = HEADER_PARTY_SHORT.get(
        need(gloss['政黨全稱'], hdr['party']), need(gloss['政黨全稱'], hdr['party']))
    # partyShort 保持 KMT/DPP/IND...（政黨色卡與黨徽靠它）
    stat_label = gloss['頁眉四行數據']
    hdr['stats'] = [
        {'label': need(stat_label, '投票率'), 'value': '%.2f%%' % turnout},
        {'label': need(stat_label, '有效票'), 'value': '{:,}'.format(valid)},
        {'label': need(stat_label, '無效票'), 'value': '{:,}'.format(invalid)},
        {'label': need(stat_label, '選舉人數'), 'value': '{:,}'.format(elec)},
    ]
    for c in obj['candidates']:
        c['share'] = round(c['votes'] / cast * 100, 2) if cast else 0
    return src_note


def transform_national(obj, wiki, gloss, src_id):
    meta = obj['meta']
    cn = dict(meta)
    ov = wiki['overall']
    by_zh = {OVERALL_TO_ZH[en]: row for en, row in ov.items()}
    chip_en = gloss['政黨']
    names = gloss['頁眉首長與黨主席姓名']

    for c in obj['candidates']:
        zh = c['name'] if c['party'] == '其他政黨' else c['party']
        if zh not in by_zh:
            raise RuntimeError('%s：全國場政黨 %r 不在 wiki Overall 表' % (src_id, zh))
        row = by_zh[zh]
        c['votes'] = row['votes']
        c['pct'] = row['pct']
        if c.get('seats') is not None and c['seats'] != row['seats']:
            raise RuntimeError('%s：%s 席次 中文=%s wiki=%s' % (src_id, zh, c['seats'], row['seats']))
        c['seats'] = row['seats']
        if zh in NAT_NAME_EN:
            c['nameEn'] = NAT_NAME_EN[zh]
        else:
            c['nameEn'] = need(chip_en, zh)
        c['partyEn'] = NAT_CHIP_EN[zh]
        if c.get('leader'):
            c['leaderEn'] = need(names, c['leader'])
            sub = c.get('sub')
            c['subEn'] = need(names, sub) if sub else ''
        else:
            c['leaderEn'] = ''
            c['subEn'] = ''

    valid = wiki['total']
    invalid = cn['invalidVotes']                  # wiki Overall 表沒有全國無效票
    elec = wiki['registered']
    cast = valid + invalid
    meta['lang'] = 'en'
    meta['election'] = TITLE_EN
    meta['dateEn'] = meta.get('dateEn') or DATE_EN
    meta['countyEn'] = 'Taiwan'
    meta['validVotes'] = valid
    meta['invalidVotes'] = invalid
    meta['electorate'] = elec
    meta['castVotes'] = cast
    meta['turnout'] = float(wiki['turnout'].strip('%'))

    hdr = meta['header']
    hdr['role'] = clean_role(need(gloss['頁眉現任首長角色'], hdr['role']))
    hdr['name'] = need(gloss['頁眉首長與黨主席姓名'], hdr['name'])
    hdr['party'] = HEADER_PARTY_SHORT.get(
        need(gloss['政黨全稱'], hdr['party']), need(gloss['政黨全稱'], hdr['party']))
    sl = gloss['頁眉四行數據']
    hdr['stats'] = [
        {'label': need(sl, '投票率'), 'value': wiki['turnout']},          # wiki 資訊框：65.0%
        {'label': need(sl, '有效票'), 'value': '{:,}'.format(valid)},
        {'label': need(sl, '無效票'), 'value': '{:,}'.format(invalid)},
        {'label': need(sl, '選舉人數'), 'value': '{:,}'.format(elec)},
    ]
    for c in obj['candidates']:
        c['share'] = round(c['votes'] / cast * 100, 2) if cast else 0
    return 'wiki(Overall/資訊框) + meta(全國無效票)'


def rewrite_files_js(text):
    """board.files.js：只把全國頁眉圖例換成 legend_en；
    ★ 2026-12-24（需求）：全國看板的兩張地圖不重新生成，直接用原本的
      county.png / town.png（不再換成 *_en 重繪版）。"""
    return text.replace('assets/national/legend.png', 'assets/national/legend_en.png')


# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true', help='只核對，不寫檔')
    ap.add_argument('--only', nargs='*', help='只處理指定 id')
    args = ap.parse_args()

    gloss = parse_en_text(EN_TEXT)
    for sec, key in [('標題與日期', TITLE_ZH), ('圖例與地圖', '2026年九合一選舉')]:
        need(gloss[sec], key)
    wiki = parse_wiki(WIKI)

    ids = sorted(d.name for d in SRC_CN.iterdir()
                 if d.is_dir() and not d.name.endswith('-nomap') and (d / 'meta.json').exists())
    if args.only:
        ids = [i for i in ids if i in args.only]

    for bid in ids:
        src_meta = SRC_CN / bid / 'meta.json'
        dist_js = DIST_CN / bid / 'board.js'
        dist_files = DIST_CN / bid / 'board.files.js'
        dist_html = DIST_CN / bid / 'index.html'
        if not (dist_js.exists() and dist_files.exists() and dist_html.exists()):
            raise RuntimeError('%s：中文 dist 產物不完整（%s）' % (bid, DIST_CN / bid))
        raw_txt = dist_js.read_text(encoding='utf-8')
        dist_obj = json.loads(raw_txt[raw_txt.index('{'):].rstrip().rstrip(';'))
        # 確認 dist board.js 與 src meta 同源（dist meta 多包了 id / layout 兩個鍵）
        src_obj = json.loads(src_meta.read_text(encoding='utf-8'))
        cn_meta = {k: v for k, v in dist_obj['meta'].items() if k not in ('id', 'layout')}
        src_cmp = {k: v for k, v in src_obj['meta'].items() if k != 'id'}
        assert json.dumps(cn_meta, sort_keys=True) == json.dumps(src_cmp, sort_keys=True), bid
        assert json.dumps(dist_obj['candidates'], sort_keys=True) == json.dumps(src_obj['candidates'], sort_keys=True), bid
        obj = {
            'meta': cn_meta,
            'candidates': dist_obj['candidates'],
            'districts': dist_obj.get('districts', []),
            'geojson': dist_obj.get('geojson', {'type': 'FeatureCollection', 'features': []}),
        }

        county = obj['meta']['county']
        if county in WIKI_HEAD:
            note = transform_county(obj, wiki, gloss, bid)
            kind = 'county'
        elif bid in ('2026-national', '2026-national2'):
            note = transform_national(obj, wiki, gloss, bid)
            kind = 'national'
        else:
            raise RuntimeError('未知場次：%s（county=%s）' % (bid, county))

        # 英文版 layout：全國兩場依英文黨名長度略調小卡帶（見 national_layout）
        if kind == 'national':
            en_layout = national_layout(src_obj['layout'])
        else:
            en_layout = county_layout(bid, src_obj['layout'])
        # src/boards_en/<id>/meta.json：與中文 src/boards/<id>/meta.json 同結構
        out_obj = {
            'id': bid,
            'meta': obj['meta'],
            'candidates': obj['candidates'],
            'districts': obj.get('districts', []),
            'layout': en_layout,
        }
        # dist/boards_en/<id>/board.js：meta 內要帶 id / layout（layout.js 讀 BOARD.meta.layout 覆寫版面）
        board_meta = dict(obj['meta'])
        board_meta['id'] = bid
        board_meta['layout'] = en_layout
        board_obj = {
            'meta': board_meta,
            'candidates': obj['candidates'],
            'districts': obj.get('districts', []),
            'geojson': obj.get('geojson', {'type': 'FeatureCollection', 'features': []}),
        }
        if not args.check:
            (SRC_EN / bid).mkdir(parents=True, exist_ok=True)
            (SRC_EN / bid / 'meta.json').write_text(
                json.dumps(out_obj, ensure_ascii=False, indent=2), encoding='utf-8')
            (DIST_EN / bid).mkdir(parents=True, exist_ok=True)
            (DIST_EN / bid / 'board.js').write_text(
                '/* 英文版看板（自動產生，請勿手改）。\n'
                '   建置：board/src/tools/build_boards_en.py\n'
                '   文案：board/EN_TEXT.md ＋ english_wiki.txt（得票資料以 wiki 為準）\n'
                '   幾何／配色／照片路徑沿用中文看板，不覆蓋 dist/boards。 */\n'
                'window.BOARD = ' + json.dumps(board_obj, ensure_ascii=False) + ';\n',
                encoding='utf-8')
            files_txt = rewrite_files_js(dist_files.read_text(encoding='utf-8'))
            (DIST_EN / bid / 'board.files.js').write_text(files_txt, encoding='utf-8')
            shutil.copyfile(dist_html, DIST_EN / bid / 'index.html')

        m = obj['meta']
        print('  %-18s %-8s %-14s valid=%-10s %s  cands=%d' % (
            bid, kind, m['countyEn'][:14], '{:,}'.format(m['validVotes']), note, len(obj['candidates'])))
        if kind == 'county':
            top = sorted(obj['candidates'], key=lambda c: -c['votes'])[:3]
            print('       ' + ' | '.join('%s %s %s %s%%' % (c['nameEn'], c['partyEn'], '{:,}'.format(c['votes']), c['pct']) for c in top))
        else:
            for c in sorted(obj['candidates'], key=lambda c: -c['votes']):
                print('       %-28s %-15s %-10s %s  seats=%s leader=%s' % (
                    c['nameEn'], c['partyEn'], '{:,}'.format(c['votes']), c['pct'], c['seats'], c.get('leaderEn') or '-'))

    print('\n完成 %d 場%s。' % (len(ids), '（--check 未寫檔）' if args.check else ' → %s / %s' % (SRC_EN, DIST_EN)))


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('[错误]', e, file=sys.stderr)
        raise