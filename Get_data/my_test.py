import requests
from scrape_legislator_2001_party import fetch_page, parse_candidates, START_URL
#    ↑ 同文件夹的 .py 文件名（不带.py后缀）就能当库 import！

session = requests.Session()
html = fetch_page(session, START_URL)    # 复用现成的下载函数（自带重试+编码处理）
cands = parse_candidates(html)           # 复用现成的解析函数
print(len(cands), "位候選人")
print(cands[0])                          # 看第一个候选人的信息字典