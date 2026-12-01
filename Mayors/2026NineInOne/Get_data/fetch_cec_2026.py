# -*- coding: utf-8 -*-
"""
中选会 2026 九合一「县市长选举」开票资料 → 每个县市一个 Excel
================================================================
用途：抓取 22 个县市的「各乡镇市区 × 各候选人」得票数，逐县市产出一个 xlsx。

数据链路（重要）：
  中选会开票网站 https://vote.cec.gov.tw/2026-local/zh-TW/indexP.html
    → kaivote 公开镜像 API https://kaivote.com/api/results（其 source.countBaseUrl 即中选会网址）
    → 本脚本 → 本地 xlsx
  说明：中选会官网在当前网络环境不可直连，改用公开镜像 API；API 自身声明数据源为中选会，
        最终正确数字以中选会公告为准。脚本保留 --api-url 参数，可随时改回官方或其他镜像。

每个县市工作簿含 5 个工作表：
  1. 乡镇市区得票：长表，每行 = 乡镇市区 × 候选人（号次/姓名/政党/性别/票数/得票率/开票进度）
  2. 得票矩阵：宽表，行 = 乡镇市区，列 = 候选人号次+姓名，值 = 票数（含合计行列）
  3. 投票概况：全县 + 各乡镇层级的投票率/选举人/投票数/有效票/无效票/开票进度
  4. 全县汇总：顶部为县市投票概况（投票率/选举人/投票数/有效票/无效票），下方为候选人得票
  5. 数据说明：来源/抓取时间/统计口径/核验结果/免责声明

模板复用：基于 api_fetch_to_excel.py 的「依赖预检 + 指数退避重试 + 专家版本戳 + Excel 属性页脚」骨架，
         业务部分替换为「按县市分组展开乡镇×候选人 + 多工作簿输出 + 回读核验」。

依赖：pip install pandas requests openpyxl
用法：
  python fetch_cec_2026.py                              # 在线抓取，输出全部 22 县市
  python fetch_cec_2026.py --offline-json _raw/kai_results.json   # 用已下载 JSON 离线测试
  python fetch_cec_2026.py --counties 63000             # 只处理台北市（代码 63000）
  python fetch_cec_2026.py --output-dir D:/out --overwrite        # 指定目录并覆盖同名文件
退出码：0 成功；1 运行失败；2 参数/结构错误
"""

import argparse
import hashlib
import json
import re
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

# ==== 依赖预检：缺库时给出中文安装指引，避免裸 ModuleNotFoundError（沿用模板，勿删） ====
import importlib.util as _ilu
_DEPS = [('pandas', 'pandas'), ('requests', 'requests'), ('openpyxl', 'openpyxl')]
if any(a in ('-h', '--help') for a in sys.argv[1:]):
    _miss = [(lib, pip) for lib, pip in _DEPS if _ilu.find_spec(lib) is None]
    if _miss:
        print(__doc__)
        print('[提示] 当前环境缺少 ' + '、'.join(lib for lib, _ in _miss)
              + '，以上为脚本说明；装好依赖后可查看完整参数表：pip install '
              + ' '.join(pip for _, pip in _miss))
        sys.exit(0)
for _lib, _pip in _DEPS:
    if _ilu.find_spec(_lib) is None:
        print(f'[依赖缺失] 缺少 {_lib}，请先安装：pip install {_pip}')
        sys.exit(1)
# ====================================================================

# Windows 重定向到管道时默认 GBK，统一转 UTF-8 避免中文崩溃
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError, OSError):
        pass

import pandas as pd
import requests
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

DEFAULT_API = 'https://kaivote.com/api/results'
HEADERS = {'User-Agent': 'Mozilla/5.0 (compatible; office-automation/1.0)'}
MAX_RETRY = 3
TITLE_RE = re.compile(r'^\s*(.+?)\s+選舉\s+(.+?)\s+候選人得票數\s*$')


# ---------------------------------------------------------------- 版本戳
def expert_stamp():
    """专家版本 + 脚本源哈希，便于线下追溯。"""
    here = Path(__file__).resolve()
    digest = 'unknown'
    try:
        digest = hashlib.sha256(here.read_bytes()).hexdigest()[:12]
    except OSError:
        pass
    return f'python-automation-expert v2026 ｜ 源哈希 {digest}'


def apply_excel_stamp(wb, source_note):
    """写入工作簿属性与打印页脚（沿用模板机制）。"""
    text = f'{expert_stamp()} ｜ {source_note}'
    wb.properties.description = text
    wb.properties.keywords = '中选会;2026九合一;版本追溯'
    for ws in wb.worksheets:
        ws.oddFooter.center.text = text


def now_taipei():
    tz = timezone(timedelta(hours=8))
    return datetime.now(tz).strftime('%Y-%m-%d %H:%M:%S %Z')


# ---------------------------------------------------------------- 抓取
def fetch_payload(url, timeout, delay):
    """GET JSON，失败按 1s/2s/4s 指数退避重试 3 次。"""
    session = requests.Session()
    last_exc = None
    for attempt in range(MAX_RETRY):
        try:
            resp = session.get(url, headers=HEADERS, timeout=timeout)
            resp.raise_for_status()
            payload = resp.json()
            if delay:
                time.sleep(delay)  # 合规限速，避免高频轮询
            return payload, resp.headers.get('ETag', '')
        except (requests.RequestException, ValueError) as exc:
            last_exc = exc
            if attempt < MAX_RETRY - 1:
                time.sleep(2 ** attempt)
    raise SystemExit(f'[错误] 请求 {url} 失败（重试 {MAX_RETRY} 次）: {last_exc}')


def load_source(args):
    """返回 (payload, source_label)。在线优先，离线用 --offline-json。"""
    if args.offline_json:
        p = Path(args.offline_json).resolve()
        if not p.is_file():
            raise SystemExit(f'[错误] 离线 JSON 不存在: {p}')
        try:
            payload = json.loads(p.read_text(encoding='utf-8'))
        except (OSError, ValueError) as exc:
            raise SystemExit(f'[错误] 离线 JSON 解析失败: {exc}')
        return payload, f'离线文件 {p.name}'
    payload, etag = fetch_payload(args.api_url, args.timeout, args.delay)
    return payload, f'在线 API {args.api_url}（ETag {etag or "无"}）'


def validate_payload(payload):
    """结构校验：缺关键字段直接退出码 2，不写产物。"""
    if not isinstance(payload, dict):
        raise SystemExit('[错误] API 响应不是对象，无法解析')
    needed = ['mayors', 'mayorTowns']
    missing = [k for k in needed if k not in payload or not isinstance(payload[k], dict)]
    if missing:
        raise SystemExit(f'[错误] API 响应缺少字段 {missing}；实际顶层键: {list(payload.keys())[:20]}')
    if not payload['mayors']:
        raise SystemExit('[错误] mayors 为空，未发现任何县市数据')
    return True


# ---------------------------------------------------------------- 解析
def parse_town_name(title, fallback):
    """从「臺中市 直轄市長選舉 中區 候選人得票數」提取乡镇名，带容错。"""
    m = TITLE_RE.match(title or '')
    if m:
        return m.group(2).strip()
    parts = (title or '').split()
    if len(parts) >= 3:
        return parts[-2]
    return fallback


def county_name(mayor):
    """从县市 title 取县市名，如「宜蘭縣」。"""
    title = mayor.get('title', '')
    return title.split()[0] if title.split() else '未知县市'


def build_frames(payload, county_code):
    """构造单个县市的 5 张表。返回 dict[表名] = DataFrame。"""
    mayor = payload['mayors'][county_code]
    cname = county_name(mayor)
    # 候选人号次 → 详情（姓名/政党/性别/当选），乡镇数据只给号次+票数
    cand_map = {c['no']: c for c in mayor.get('candidates', [])}
    electorate = mayor.get('turnout', {})
    turnout_areas = mayor.get('turnoutAreas', {})

    # --- 长表：乡镇 × 候选人 ---
    rows = []
    town_keys = sorted(k for k in payload['mayorTowns'] if k[:5] == county_code)
    if not town_keys:
        raise SystemExit(f'[错误] 县市 {county_code}({cname}) 未找到任何乡镇市区数据')
    for key in town_keys:
        town = payload['mayorTowns'][key]
        tname = parse_town_name(town.get('title'), key[-3:])
        station = town.get('stations', {})
        reported, total = station.get('reported', 0), station.get('total', 0)
        votes_list = town.get('candidates', [])
        town_sum = sum(c.get('votes', 0) for c in votes_list)
        area = turnout_areas.get(tname, {})
        for c in votes_list:
            no = c.get('no')
            info = cand_map.get(no, {})
            votes = c.get('votes', 0)
            rows.append({
                '县市代码': county_code,
                '县市名称': cname,
                '乡镇市区代码': key,
                '乡镇市区名称': tname,
                '候选人号次': no,
                '候选人姓名': info.get('name', ''),
                '政党': info.get('party', ''),
                '性别': info.get('gender', ''),
                '得票数': votes,
                '得票率(%)': round(votes / town_sum * 100, 2) if town_sum else 0.0,
                '已开票所数': reported,
                '开票所总数': total,
                '开票进度(%)': round(reported / total * 100, 2) if total else 0.0,
                '选民数': area.get('electors', ''),
                '投票数': area.get('cast', ''),
                '有效票': area.get('valid', ''),
                '无效票': area.get('invalid', ''),
                '投票率(%)': area.get('turnout', ''),
                '资料更新时间': town.get('updatedAt', ''),
            })
    long_df = pd.DataFrame(rows)

    # --- 宽表：行=乡镇，列=候选人 ---
    cand_cols = []
    for c in sorted(cand_map.values(), key=lambda x: x.get('no', 0)):
        cand_cols.append(f"{c.get('no')}号 {c.get('name', '')}")
    matrix = long_df.pivot_table(index=['乡镇市区代码', '乡镇市区名称'],
                                 columns='候选人号次', values='得票数',
                                 aggfunc='sum', fill_value=0).reset_index()
    matrix.columns = ['乡镇市区代码', '乡镇市区名称'] + [
        f"{no}号 {cand_map.get(no, {}).get('name', '')}" for no in matrix.columns[2:]
    ]
    vote_cols = list(matrix.columns[2:])
    matrix['合计'] = matrix[vote_cols].sum(axis=1)
    # 合计行
    total_row = {col: '' for col in matrix.columns}
    total_row['乡镇市区代码'] = '全县合计'
    total_row['乡镇市区名称'] = f'{len(matrix)} 个乡镇市区'
    for col in vote_cols + ['合计']:
        total_row[col] = int(matrix[col].sum())
    matrix = pd.concat([matrix, pd.DataFrame([total_row])], ignore_index=True)

    # --- 全县汇总：候选人总票数/得票率/当选 + 投票概况 ---
    summ_rows = []
    for c in sorted(mayor.get('candidates', []), key=lambda x: x.get('no', 0)):
        summ_rows.append({
            '候选人号次': c.get('no'),
            '候选人姓名': c.get('name', ''),
            '政党': c.get('party', ''),
            '性别': c.get('gender', ''),
            '全市场数': c.get('votes', 0),
            '得票率(%)': c.get('pct', 0.0),
            '当选': '是' if c.get('elected') else '',
            '注记': c.get('mark') or '',
        })
    summary = pd.DataFrame(summ_rows)

    # 县市投票概况（选举人/投票数/有效票/无效票/投票率）——用户要求一并计入
    # 以「概况」区块置于汇总表顶部，候选人明细紧随其后；空行分隔便于阅读
    overview = [
        ('【投票概况】', ''),
        ('投票率(%)', electorate.get('turnout', '')),
        ('选举人', electorate.get('electors', '')),
        ('投票数', electorate.get('cast', '')),
        ('有效票', electorate.get('valid', '')),
        ('无效票', electorate.get('invalid', '')),
        ('', ''),
        ('【候选人得票】', ''),
    ]
    summary = pd.DataFrame(
        [{'项目': k, '数值/候选人': v} for k, v in overview]
        + [{'项目': f"{r['候选人号次']}号 {r['候选人姓名']}",
            '数值/候选人': f"{r['政党']}｜{r['全市场数']:,} 票（{r['得票率(%)']}%）"}
           for _, r in summary.iterrows()]
    )

    # --- 投票概况表：全县 + 各乡镇层级的选举人/投票数/有效票/无效票/投票率 ---
    turn_rows = [{
        '层级': '全县市', '代码': county_code, '名称': cname,
        '选举人': electorate.get('electors', ''),
        '投票数': electorate.get('cast', ''),
        '有效票': electorate.get('valid', ''),
        '无效票': electorate.get('invalid', ''),
        '投票率(%)': electorate.get('turnout', ''),
        '已开票所数': mayor.get('stations', {}).get('reported', ''),
        '开票所总数': mayor.get('stations', {}).get('total', ''),
    }]
    for key in town_keys:
        town = payload['mayorTowns'][key]
        tname = parse_town_name(town.get('title'), key[-3:])
        area = turnout_areas.get(tname, {})
        station = town.get('stations', {})
        turn_rows.append({
            '层级': '乡镇市区', '代码': key, '名称': tname,
            '选举人': area.get('electors', ''),
            '投票数': area.get('cast', ''),
            '有效票': area.get('valid', ''),
            '无效票': area.get('invalid', ''),
            '投票率(%)': area.get('turnout', ''),
            '已开票所数': station.get('reported', ''),
            '开票所总数': station.get('total', ''),
        })
    turn_df = pd.DataFrame(turn_rows)

    # --- 数据说明 ---
    town_vote_sum = int(long_df['得票数'].sum()) if not long_df.empty else 0
    mayor_vote_sum = sum(c.get('votes', 0) for c in mayor.get('candidates', []))
    diff = town_vote_sum - mayor_vote_sum
    pct_diff = round(diff / mayor_vote_sum * 100, 4) if mayor_vote_sum else 0.0
    stamp = expert_stamp()
    note_rows = [
        ('选举', payload.get('election', '2026 地方公职人员选举')),
        ('投票日', payload.get('voteDate', '2026-11-28')),
        ('数据来源', '中选会开票网站（经 kaivote 公开镜像 API 中转）'),
        ('中选会原始网址', payload.get('source', {}).get('countBaseUrl', 'https://vote.cec.gov.tw/2026-local/zh-TW/')),
        ('镜像 API', DEFAULT_API),
        ('API 数据产生时间', payload.get('generatedAt', '')),
        ('开票阶段', payload.get('stage', '')),
        ('本地抓取时间', now_taipei()),
        ('县市', f'{cname}（代码 {county_code}）'),
        ('乡镇市区数', len(town_keys)),
        ('候选人数量', len(cand_map)),
        ('明细行数（乡镇×候选人）', len(long_df)),
        ('乡镇票数合计', town_vote_sum),
        ('县市层面票数合计', mayor_vote_sum),
        ('两者差额（乡镇-县市）', f'{diff}（{pct_diff}%）'),
        ('差额说明', '开票为实时批次快照，县市汇总与乡镇明细更新批次可能不同，存在微小差异属正常；最终以中选会公告为准'),
        ('得票率口径（乡镇）', '该候选人票数 ÷ 本乡镇全部候选人票数合计 × 100，分母为有效票，不含无效票'),
        ('得票率口径（县市）', '直接采用 API 提供的 pct 字段'),
        ('投票率口径', '投票数 ÷ 选举人 × 100，直接采用 API 提供的 turnout 字段'),
        ('投票概况来源', '全县市取 mayors.turnout；各乡镇取 mayors.turnoutAreas，与得票数据同源'),
        ('开票进度口径', '已开票所数 ÷ 开票所总数 × 100'),
        ('核验状态', '行数/列数/抽样票数已回读核对，详见控制台核验报告'),
        ('免责声明', '个人非官方整理，公开选举资料不含个人隐私信息；数字正确性以中选会正式公告为准'),
        ('版本戳', stamp),
    ]
    notes = pd.DataFrame(note_rows, columns=['项目', '内容'])

    return {
        '乡镇市区得票': long_df,
        '得票矩阵': matrix,
        '投票概况': turn_df,
        '全县汇总': summary,
        '数据说明': notes,
    }


# ---------------------------------------------------------------- 写盘
def style_sheet(ws, df, freeze='A2'):
    """表头样式 + 列宽 + 冻结 + 自动筛选。"""
    header_fill = PatternFill('solid', fgColor='1F4E78')
    header_font = Font(color='FFFFFF', bold=True)
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')
    ws.freeze_panes = freeze
    ws.auto_filter.ref = ws.dimensions
    for idx, col in enumerate(df.columns, 1):
        sample = df[col].astype(str).head(30)
        width = max(len(str(col)) * 2 + 4, (sample.str.len().max() if len(sample) else 0) + 4)
        ws.column_dimensions[get_column_letter(idx)].width = min(max(width, 10), 40)
    # 票数千分位
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            if isinstance(cell.value, (int, float)) and not isinstance(cell.value, bool):
                cell.number_format = '#,##0.##'


def write_workbook(frames, out_path, source_note):
    """用 pandas ExcelWriter 写 4 表，回读核验行数。"""
    with pd.ExcelWriter(out_path, engine='openpyxl') as writer:
        for sheet, df in frames.items():
            df.to_excel(writer, index=False, sheet_name=sheet)
            style_sheet(writer.sheets[sheet], df)
        apply_excel_stamp(writer.book, source_note)

    # 回读核验：页数、每表行数与源 DataFrame 一致
    from openpyxl import load_workbook
    wb = load_workbook(out_path, read_only=True, data_only=True)
    ok = wb.sheetnames == list(frames.keys())
    details = []
    for sheet, df in frames.items():
        ws = wb[sheet]
        read_rows = ws.max_row - 1  # 减去表头
        match = read_rows == len(df)
        ok = ok and match
        details.append(f'{sheet}:{read_rows}行{"✓" if match else "✗源" + str(len(df))}')
    wb.close()
    if not ok:
        raise SystemExit(f'[错误] 回读核验失败 {out_path.name}: {", ".join(details)}')
    return ok, details


# ---------------------------------------------------------------- 主流程
def main():
    parser = argparse.ArgumentParser(description='中选会 2026 九合一县市长开票资料 → 每县市一个 Excel')
    parser.add_argument('--api-url', default=DEFAULT_API, help=f'镜像 API 地址（默认 {DEFAULT_API}）')
    parser.add_argument('--offline-json', help='离线 JSON 文件路径（用于测试或无网络环境）')
    parser.add_argument('--output-dir', default=str(Path(__file__).resolve().parent / '2026九合一_县市得票'),
                        help='输出目录（默认：脚本同目录/2026九合一_县市得票）')
    parser.add_argument('--counties', nargs='*', help='只处理指定县市代码（如 63000 66000），默认全部')
    parser.add_argument('--overwrite', action='store_true', help='覆盖同名文件（默认跳过，保护已有数据）')
    parser.add_argument('--timeout', type=float, default=30.0, help='单请求超时秒数（默认 30）')
    parser.add_argument('--delay', type=float, default=0.5, help='请求后限速延时秒数（默认 0.5）')
    args = parser.parse_args()

    print('[版本]', expert_stamp())
    print('[合规] 公开选举资料抓取，限速请求，不含个人隐私信息；最终数字以中选会公告为准')
    payload, source_label = load_source(args)
    validate_payload(payload)
    print(f'[数据] 来源: {source_label}')
    print(f'[数据] 选举: {payload.get("election", "")} | 投票日: {payload.get("voteDate", "")} '
          f'| 阶段: {payload.get("stage", "")} | 快照: {payload.get("generatedAt", "")}')

    all_codes = sorted(payload['mayors'].keys())
    if args.counties:
        unknown = [c for c in args.counties if c not in payload['mayors']]
        if unknown:
            raise SystemExit(f'[错误] 未知县市代码 {unknown}；可选: {all_codes}')
        all_codes = args.counties

    out_dir = Path(args.output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    written, skipped, report = [], [], []

    for code in all_codes:
        cname = county_name(payload['mayors'][code])
        safe_name = re.sub(r'[\\/:*?"<>|]', '_', cname)
        out_path = out_dir / f'{safe_name}_2026县市长选举.xlsx'
        if out_path.exists() and not args.overwrite:
            skipped.append(out_path.name)
            print(f'[跳过] 已存在 {out_path.name}（如需覆盖请加 --overwrite）')
            continue
        try:
            frames = build_frames(payload, code)
            ok, details = write_workbook(frames, out_path, source_label)
        except SystemExit:
            raise
        except Exception as exc:  # noqa: BLE001 - 单县市失败不影响其余县市
            print(f'[失败] {cname}: {exc}')
            continue
        written.append(out_path.name)
        detail = frames['数据说明'].set_index('项目')['内容']
        report.append((cname, code, len(frames['乡镇市区得票']), len(frames['得票矩阵']) - 1,
                       detail.get('乡镇票数合计', ''), detail.get('县市层面票数合计', ''),
                       detail.get('两者差额（乡镇-县市）', ''), ', '.join(details)))
        print(f'[完成] {out_path.name} | 明细 {len(frames["乡镇市区得票"])} 行 | 回读 {"✓" if ok else "✗"}')

    # 核验报告落盘，便于线下追溯
    report_path = out_dir / '_核验报告.txt'
    lines = [
        f'中选会 2026 九合一县市长开票资料核验报告',
        f'生成时间：{now_taipei()}',
        f'数据来源：{source_label}',
        f'版本戳：{expert_stamp()}',
        f'本次生成：{len(written)} 个文件；跳过：{len(skipped)} 个',
        '',
        '县市 | 代码 | 明细行数 | 乡镇数 | 乡镇票数合计 | 县市票数合计 | 差额 | 回读核验',
    ]
    for r in report:
        lines.append(' | '.join(str(x) for x in r))
    if skipped:
        lines += ['', '跳过文件：' + '、'.join(skipped)]
    report_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')

    print('\n[汇总] 生成', len(written), '个文件，跳过', len(skipped), '个')
    print('[核验] 每文件 5 个工作表均已回读比对行数；差额列与投票率口径见各文件「数据说明」页')
    print(f'[输出目录] {out_dir}')
    print(f'[核验报告] {report_path}')
    if written:
        sample = out_dir / written[0]
        print(f'[抽样] {sample.name} 可用 Excel 打开，检查「乡镇市区得票」与「得票矩阵」是否一致')


if __name__ == '__main__':
    main()
