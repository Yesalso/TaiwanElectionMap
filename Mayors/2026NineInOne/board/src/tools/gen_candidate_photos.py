# -*- coding: utf-8 -*-
"""gen_candidate_photos.py —— 候選人／政黨／現任首長的「空白照片」占位圖產生器。

★ 為什麼需要這支：看板上的候選人卡與黨徽位是**先佔位、後補圖**——
  照片區畫的是一個空框（render/layers.js 的色卡／照片位），實際圖檔
  要等蒐集到手才會落到 `dist/assets/candidate/<名字>.png`。
  在那之前得先有一批**尺寸對、命名對**的白圖，版面才不會缺圖開天窗，
  之後拿到真照片只要「同名覆蓋」即可，一行程式都不用改。

   來源                                      成品
   ---------------------------------------   ------------------------------------
   src/boards/2026-*/meta.json               dist/assets/candidate/<名字>.png
     ├ candidates[]（22 縣市前 3 名）          100×100、純白、RGB（無 alpha）
     ├ candidates[]（全國看板，全是政黨）
     └ meta.header.name（現任首長）          dist/assets/candidate/incumbent/<名字>.png

★ 兩批分開放（`--kind county|incumbent|both`）：
  候選人圖在 candidate/ 根目錄，現任首長圖在 candidate/incumbent/ 子目錄。
  分開的理由：兩者是不同來源的照片（選舉公報大頭照 vs 縣市政府官網照），
  而且**現任首長不一定選**（有些縣市長已屆滿），混在一起以後不好汰換。
  ★ 兩批互不干擾：預設 `--kind county` 只跑候選人那批，現任首長要另外
    `--kind incumbent` —— 跑一批不會動到另一批的任何檔案。

★ 只做「各看板前 3 名」候選人：
  看板主卡放 2 位（左＝票高）＋ 小卡帶 1 位（election-model.js 的
  `slots.main`／`minors`），第 4 名以後根本不會印出來，也就不需要圖。
  排名口徑與引擎一致：主卡依得票遞減，小卡帶再吃 `candidates[].order`
  （全國看板靠它讓民眾黨插到第 3、無黨籍第 4）。

★ 政黨圖也做，而且**不分名次全收**（候選人限前 3 名，政黨不限）：
  23 個看板裡出現過的每一個黨籍各一張（例如「民主進步黨.png」）。
  全國看板（2026-national）就是「22+1」的那個 +1 —— 它的 candidates
  本身就是政黨，少了它，只在該看板名單裡出現的小黨（台灣團結聯盟、
  台灣麻將最大黨、臺灣SoR無法黨…）就會漏掉。

★ 現任首長只做 22 個縣市（不含全國看板的 meta.header.name＝總統）：
  那張是頁眉色卡的「時任縣市長」，屬於縣市長這一層，跟不分區看板無關。

★ 預設「只補缺檔」：已經存在的檔案一律不動（可能已經是蒐集到的真照片）。
  要整批重刷才加 `--force`。這點跟 build_party_marks.py 同一個規矩。

執行：
    python src/tools/gen_candidate_photos.py                              # 只補候選人／政黨
    python src/tools/gen_candidate_photos.py --kind incumbent             # 只補現任首長
    python src/tools/gen_candidate_photos.py --kind both                  # 兩批都補
    python src/tools/gen_candidate_photos.py --kind incumbent --dry-run    # 只看清單
    python src/tools/gen_candidate_photos.py --kind incumbent --force      # 重刷現任首長
    python src/tools/gen_candidate_photos.py 高雄市                        # 只做某縣市
    python src/tools/gen_candidate_photos.py --size 200                   # 改尺寸
"""
import argparse
import json
import os
import re
import sys

from PIL import Image

# ---------------------------------------------------------------- 路徑
# 本檔在 board/src/tools/ → 往上三層就是 board/
BOARD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BOARDS_DIR = os.path.join(BOARD, "src", "boards")
OUT_DIR = os.path.join(BOARD, "dist", "assets", "candidate")
INCUMBENT_DIR = os.path.join(OUT_DIR, "incumbent")   # 現任首長：candidate 下的子目錄

# ---------------------------------------------------------------- 規則
TOP_N = 3                     # 每個看板只取前 3 名（主卡 2 + 小卡 1）
SIZE = 100                    # 成品邊長（px）
WHITE = (255, 255, 255)

NATIONAL_BOARD = "2026-national"   # 「22+1」的那個 +1：不分區／政黨票看板
NOMAP_SUFFIX = "-nomap"            # 無地圖變體，資料與本體完全相同，跳過
ILLEGAL = r'[\\/:*?"<>|]'          # Windows 檔名禁用字元
WRAP = r"[\r\n\t]"                 # 排版用的換行／Tab：不是名字的一部分，直接去掉

# 不是「政黨」的類別值：資料裡拿來當 party 用的泛稱，不算黨名。
# （仍然會產生占位圖 —— 看板若拿 party 當圖名去要檔，至少不會 404。）
GENERIC_PARTY = {"無黨籍", "其他政黨", ""}


# ---------------------------------------------------------------- 工具
def safe_name(name):
    """把資料裡的名字洗成合法檔名。

    ★ 換行要**去掉**而不是換成底線：資料裡的換行是「名字太長、排版要斷行」
      的痕跡，不是名字的一部分。實際案例是嘉義市那位
      「黃宏成台灣阿成\\n世界偉人財神總統」—— 他身分證上的名字就是
      一長串沒有斷行的字，成品檔名也應該是那一長串。
      其餘禁用字元（\\ / : * ? " < > |）才轉成底線。
    """
    s = re.sub(WRAP, "", str(name or ""))
    s = re.sub(ILLEGAL, "_", s)
    s = re.sub(r"\s+", " ", s).strip().strip(".")   # 尾端句點在 Windows 也不合法
    return s


def load_board(meta_path):
    with open(meta_path, encoding="utf-8") as f:
        return json.load(f)


def rank_candidates(cands, n_main=2):
    """回傳「看板上實際印出來的順序」：主卡 n_main 位（票高者在前）＋ 小卡帶。

    完全對齊 model/election-model.js：

      1. 依 votes 遞減取前 n_main 名當主卡（`sorted` 穩定 → 同票保序）；
      2. 其餘進小卡帶，依 `candidates[].order` 排（沒宣告 order 視為 Infinity，
         仍按得票遞減）—— 全國看板靠這個讓民眾黨插到第 3、無黨籍第 4。

    這樣前 3 名就會是「看板上真的看得到的那 3 個人」，而不是單純票數前 3。
    """
    by_votes = sorted(cands, key=lambda c: c.get("votes") or 0, reverse=True)
    main, minors = by_votes[:n_main], by_votes[n_main:]

    def by_order(c):
        o = c.get("order")
        return (o if o is not None else float("inf"), -(c.get("votes") or 0))

    minors.sort(key=by_order)
    return main + minors


def collect(only_county=None):
    """掃 src/boards/*/meta.json，回傳 (看板清單, 政黨名稱集合, 跳過的 id)。

    boards 每項：{id, county, national, top: [候選人 dict...], incumbent, incumbentParty}
    """
    boards, parties, seen_county, skipped = [], set(), set(), []

    for d in sorted(os.listdir(BOARDS_DIR)):
        meta_path = os.path.join(BOARDS_DIR, d, "meta.json")
        if not os.path.isfile(meta_path):
            continue
        if d.endswith(NOMAP_SUFFIX):          # 無地圖變體：同一份資料，不重複做
            skipped.append(d)
            continue

        raw = load_board(meta_path)
        meta = raw.get("meta", {})
        county = meta.get("county") or d
        if county in seen_county:             # 同一縣市兩個 id 時只認第一個
            skipped.append(d)
            continue
        if only_county and only_county not in (county, d, county[:2]):
            continue
        seen_county.add(county)

        national = (d == NATIONAL_BOARD)
        cands = [c for c in (raw.get("candidates") or []) if safe_name(c.get("name"))]

        # 排名口徑照抄 election-model.js：
        #   主卡取「得票前 2」（slots.main），其餘依 byOrder（沒宣告 order 的
        #   照得票遞減）排小卡帶；`sorted` 穩定 → 同票時維持 meta.json 原順序。
        top = rank_candidates(cands)[:TOP_N]

        # ★ 政黨收「全部候選人的黨籍」，不是只收前 3 名的黨。
        #   第 4 名以後的候選人不印卡，但他的黨可能在全國看板／小卡帶出現，
        #   漏掉就會少檔（例：澎湖周倪安的台灣團結聯盟、台北郭璽的台灣麻將最大黨）。
        for c in cands:
            parties.add(safe_name(c.get("party")))
            if national:                      # 全國看板的 candidates 本身就是政黨
                parties.add(safe_name(c.get("name")))

        hdr = meta.get("header") or {}
        boards.append({
            "id": d,
            "county": county,
            "national": national,
            "top": top,
            "incumbent": safe_name(hdr.get("name")),
            "incumbentParty": safe_name(hdr.get("party")),
        })

    parties.discard("")
    return boards, parties, skipped


def write_white(path, size):
    """寫一張 size×size 的純白 PNG（RGB，不帶 alpha —— 這是要被當照片用的）。"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.new("RGB", (size, size), WHITE).save(path, "PNG", optimize=True)


def write_batch(entries, out_dir, size, force, dry_run):
    """entries = [(檔名不含副檔名, 來源標籤)]；回傳 (新寫清單, 保留清單)。

    ★ 已存在一律不動（除非 --force）—— 這是「真照片不會被白圖蓋掉」的保命規則。
    """
    created, kept = [], []
    for name, _ in entries:
        path = os.path.join(out_dir, name + ".png")
        if os.path.exists(path) and not force:
            kept.append(name)
            continue
        if not dry_run:
            write_white(path, size)
        created.append(name)
    return created, kept


def verify_batch(entries, out_dir, size):
    """逐張回讀，確認尺寸／色彩模式；回傳問題清單（空＝全過）。"""
    bad = []
    for name, _ in entries:
        p = os.path.join(out_dir, name + ".png")
        try:
            with Image.open(p) as im:
                if im.size != (size, size) or im.mode != "RGB":
                    bad.append(f"{name}.png {im.size} {im.mode}")
        except Exception as e:                      # noqa: BLE001
            bad.append(f"{name}.png 讀不到：{e}")
    return bad


def print_write_result(entries, out_dir, size, force, dry_run):
    """寫檔 + 印結果 + 回讀檢查；回傳 0 成功 / 1 有問題。"""
    created, kept = write_batch(entries, out_dir, size, force, dry_run)
    verb = "待寫" if dry_run else "已寫"
    print(f"\n{verb} {len(created)} 張、保留既有 {len(kept)} 張 → {out_dir}")
    if created:
        print("  " + "  ".join(created))
    if kept:
        print("  保留（已存在，未覆蓋）：" + "  ".join(kept))
    print(f"  尺寸 {size}×{size}、純白、RGB（無 alpha）")

    if dry_run:
        return 0
    bad = verify_batch(entries, out_dir, size)
    if bad:
        print("\n★ 檢查未過：")
        for x in bad:
            print("  " + x)
        return 1
    print("  檢查：全部尺寸／模式正確 ✓")
    return 0


# ---------------------------------------------------------------- 兩批各自成章
def gen_candidates(boards, parties, args):
    """第一批：候選人（各縣市前 3 名、全國看板政黨）＋ 政黨 → candidate/ 根目錄。"""
    cand_names, seen = [], set()
    for b in boards:
        if b["national"]:            # 全國看板的 candidates 是政黨 → 算在政黨那份
            continue
        for c in b["top"]:
            n = safe_name(c.get("name"))
            if n and n not in seen:
                seen.add(n)
                cand_names.append(n)
    party_names = sorted(p for p in parties if p not in seen)
    entries = ([(n, "候選人") for n in cand_names]
               + [(p, "政黨") for p in party_names])

    print(f"[候選人] 看板 {len(boards)} 場（22 縣市 + "
          f"{'全國' if any(b['national'] for b in boards) else '無全國'}）"
          f"，每場取前 {TOP_N} 名")
    for b in boards:
        tag = "[全國]" if b["national"] else "[縣市]"
        line = "  ".join(
            f"{safe_name(c.get('name'))}({c.get('party')} {c.get('votes'):,})"
            if c.get("votes") is not None
            else f"{safe_name(c.get('name'))}({c.get('party')})"
            for c in b["top"]
        )
        print(f"  {tag} {b['county']:<5} {line}")

    print(f"\n候選人 {len(cand_names)} 位：")
    print("  " + "  ".join(cand_names))
    print(f"\n政黨 {len(party_names)} 個（所有候選人黨籍 + 全國看板政黨，不分名次）：")
    print("  " + "  ".join(p + ("*" if p in GENERIC_PARTY else "") for p in party_names))
    if any(p in GENERIC_PARTY for p in party_names):
        print("  * 泛稱（無黨籍／其他政黨），不是黨名，仍給占位圖避免缺檔")

    return print_write_result(entries, args.out, args.size, args.force, args.dry_run)


def gen_incumbents(boards, args):
    """第二批：22 縣市現任首長 → candidate/incumbent/。

    ★ 不含全國看板：那張 header 是「總統」，不屬於縣市長這一層。
    ★ 與候選人同名的人照樣各做一張（例：蔣萬安既是臺北市長也是候選人）：
      兩邊是不同來源的照片，資料夾分開才能各自汰換。
    """
    rows = [b for b in boards if not b["national"] and b["incumbent"]]

    print(f"\n[現任首長] {len(rows)} 個縣市（不含全國看板）")
    for b in rows:
        inc = b["incumbent"]
        mark = "  ← 同場候選人" if any(safe_name(c.get("name")) == inc for c in b["top"]) else ""
        print(f"  [縣市] {b['county']:<5} {inc}({b['incumbentParty']}){mark}")

    entries = [(b["incumbent"], "現任首長") for b in rows]
    names = [n for n, _ in entries]
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        print(f"  ★ 同名重複：{'、'.join(dup)}（只會產生一張）")

    return print_write_result(entries, args.incumbent_out, args.size,
                              args.force, args.dry_run)


# ---------------------------------------------------------------- 主流程
def main(argv=None):
    ap = argparse.ArgumentParser(description="產生候選人／政黨／現任首長的空白占位照片")
    ap.add_argument("county", nargs="?", help="只做某個縣市（例如 高雄市）；省略＝全部")
    ap.add_argument("--kind", choices=("county", "incumbent", "both"), default="county",
                    help="做哪一批：county＝候選人＋政黨（預設）、"
                         "incumbent＝現任首長、both＝兩批都做")
    ap.add_argument("--size", type=int, default=SIZE, help=f"邊長 px（預設 {SIZE}）")
    ap.add_argument("--out", default=OUT_DIR, help="候選人輸出目錄（預設 dist/assets/candidate）")
    ap.add_argument("--incumbent-out", default=None,
                    help="現任首長輸出目錄（預設 <out>/incumbent）")
    ap.add_argument("--force", action="store_true", help="已存在的檔案也重刷成白圖")
    ap.add_argument("--dry-run", action="store_true", help="只印清單，不寫檔")
    args = ap.parse_args(argv)
    if not args.incumbent_out:
        args.incumbent_out = os.path.join(args.out, "incumbent")

    boards, parties, skipped = collect(args.county)
    if not boards:
        print(f"找不到看板資料（{BOARDS_DIR}）")
        return 1
    if skipped:
        print(f"跳過變體：{', '.join(skipped)}")

    rc = 0
    if args.kind in ("county", "both"):
        rc |= gen_candidates(boards, parties, args)
    if args.kind in ("incumbent", "both"):
        rc |= gen_incumbents(boards, args)
    return rc


if __name__ == "__main__":
    sys.exit(main())
