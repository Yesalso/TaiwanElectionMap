# -*- coding: utf-8 -*-
"""
generate_leader_blank_photos.py — 批量生成「政党卡领先候选人」空白照片

依据两套看板代码（真值 = 各自的 layout_board.party_geom）：
  ① video/           2008–2024 五届 —— 左栏 left1–left4 区域政党卡（有照片框）
  ② video1948-2004/  1948–2004 十三届 —— 左栏 left1–left6（build_mixed_cards(6)
                     按总席次动态排序，prepare_photos.py 同款取卡方式）

规则（使用者指定）：
  · 只有**看板上实际画出的政党卡**才生成 —— 即 slot 卡存在照片框、
    且卡片 leader ≠ "—"（无党籍不印主席 → 不生成）；
  · 每届先建立 candidate/<year>/ 年份文件夹，再写入「空白照片」
    <领袖姓名>.png（照代码 leader 字段的繁体名，不覆盖既有文件）；
  · 空白照片尺寸 = 该卡照片框（party_geom photo）设计宽高 ×4 放大，
    内容 = **纯白**（2026-11-24 使用者指定：空白＝无任何填充，只有白色），
    后续由 prepare_photos.py（rembg 去背 + 改框宽）接手。

右栏「不分区」卡是紧凑条版式（party_card_compact），**没有照片框**，
仅在区域能画照片框的左栏卡生成 —— 右栏独有的领袖列入报告但不生成。

用法：
    python script/generate_leader_blank_photos.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.abspath(os.path.join(HERE, ".."))             # 1992-2024District/
VIDEO = os.path.join(DIST, "video")                          # 2008–2024
VIDEO_OLD = os.path.join(DIST, "video1948-2004")             # 1948–2004
OUT_ROOT = os.path.join(DIST, "candidate")

SCALE_UP = 4            # 空白照片输出解析度倍率（prepare_photos 会再缩到框宽）
MIN_W = 320             # 最小输出宽度，保证 rembg 有足够解析度

LEADER_NONE = ("", "—", None)

MOD_NAMES = ("layout_board", "year_data", "blank_board", "render_board")


def load_modules(path):
    """载入某一版看板代码（各目录模块同名，先清 sys.modules 防串届）。"""
    for m in MOD_NAMES:
        sys.modules.pop(m, None)
    sys.path.insert(0, path)
    import layout_board as L          # noqa: E402
    import year_data as YD            # noqa: E402
    import render_board as R          # noqa: E402
    return L, YD, R


def unload_modules(path):
    for m in MOD_NAMES:
        sys.modules.pop(m, None)
    try:
        sys.path.remove(path)
    except ValueError:
        pass


def photo_frame(L, slot, seats, small=False):
    """slot 卡的照片框设计尺寸 (pw, ph)；放不下照片框（极窄卡）回 None。

    small=True（video1948-2004 的 left3–left6，2026-11-24 使用者指定）：
    照片框固定 85×142、与文字间距 10px —— 走 party_geom 的 small 分支；
    video/（2008–2024）的 party_geom 无 small 参数，故仅在有该参数时传入。
    """
    el = L.by_key(slot)
    x, y, w, h = el["rect"]
    c = L.CARD
    kw = dict(em_scale=c["em_scale_left"],
              photo_w_scale=c["photo_w_scale_left"],
              em_vcenter=True)
    if small:
        kw["small"] = True
    g = L.party_geom(w, h, len(str(seats)), **kw)
    return None if not g["photo"] else (g["photo"][2], g["photo"][3])


def blank_photo(path, fw, fh):
    """纯白占位图：尺寸 = 照片框设计宽高 ×SCALE_UP，无任何填充图形。"""
    from PIL import Image

    w = max(MIN_W, int(round(fw * SCALE_UP)))
    h = max(1, int(round(w * fh / max(fw, 1e-6))))
    Image.new("RGB", (w, h), (255, 255, 255)).save(path)
    return (w, h)


def collect_new(L, R, years, left_slots):
    """① video/：REGIONAL = 左栏 left1–left4 实画卡片。"""
    rows = []
    for year in years:
        R.apply_profile(year)
        for slot, d in zip(left_slots, R.REGIONAL):
            rows.append((year, slot, d))
    return rows


def collect_old(L, R, years):
    """② video1948-2004/：build_mixed_cards(6) = 左栏 left1–left6 实画卡片
    （prepare_photos.cards_by_party 同款取卡方式）。"""
    rows = []
    for year in years:
        R.apply_profile(year)
        cards, _others = R.build_mixed_cards(6)
        for slot, d in zip(("left1", "left2", "left3", "left4", "left5", "left6"),
                           cards):
            rows.append((year, slot, d))
    return rows


def main():
    import argparse
    ap = argparse.ArgumentParser(description="批量生成政党卡领先候选人空白照片")
    ap.add_argument("--force", action="store_true",
                    help="已存在的同名空白照片也重新生成（覆盖）")
    a = ap.parse_args()

    entries = []                       # (year, slot, party, leader, fw, fh)
    skipped_leader = []                # 实画但无领袖（"—"）
    skipped_no_photo = []              # 实画、有领袖但卡上无照片框

    # ---- ① video/（2008–2024，左栏 4 卡） ----
    L, YD, R = load_modules(VIDEO)
    for year, slot, d in collect_new(L, R, YD.YEARS,
                                     ("left1", "left2", "left3", "left4")):
        leader = d.get("leader")
        if leader in LEADER_NONE:
            skipped_leader.append((year, slot, d["cn"]))
            continue
        frame = photo_frame(L, slot, d["seats"])
        if frame is None:
            skipped_no_photo.append((year, slot, d["cn"], leader))
            continue
        entries.append((year, slot, d["cn"], leader, frame[0], frame[1]))
    unload_modules(VIDEO)

    # ---- ② video1948-2004/（1948–2004，左栏 6 卡） ----
    L, YD, R = load_modules(VIDEO_OLD)
    for year, slot, d in collect_old(L, R, YD.YEARS):
        leader = d.get("leader")
        if leader in LEADER_NONE:
            skipped_leader.append((year, slot, d["cn"]))
            continue
        frame = photo_frame(L, slot, d["seats"], small=(slot in L.SMALL_CARDS))
        if frame is None:
            skipped_no_photo.append((year, slot, d["cn"], leader))
            continue
        entries.append((year, slot, d["cn"], leader, frame[0], frame[1]))
    unload_modules(VIDEO_OLD)

    # ---- 生成（每届同一领袖只生成一张；既有同名文件不覆盖） ----
    done = {}
    for year, slot, party, leader, fw, fh in entries:
        year_dir = os.path.join(OUT_ROOT, str(year))
        os.makedirs(year_dir, exist_ok=True)          # 先建年份文件夹
        dst = os.path.join(year_dir, "%s.png" % leader)
        key = (year, leader)
        if key in done:
            continue                                   # 同届同领袖去重
        if os.path.exists(dst) and not a.force:
            done[key] = ("已存在，跳过", dst)
            continue
        size = blank_photo(dst, fw, fh)
        done[key] = (size, dst)

    # ---- 报告 ----
    print("=" * 72)
    print("生成结果（candidate/<year>/<领袖>.png）")
    print("-" * 72)
    for (year, leader), (info, dst) in sorted(done.items()):
        tag = "新建成品 %sx%s" % info if isinstance(info, tuple) else info
        print("  %d  %-6s  %s" % (year, leader, tag))
    if skipped_leader:
        print("-" * 72)
        print("实画但无领袖（不生成）：")
        for year, slot, party in skipped_leader:
            print("  %d  %-6s  %s" % (year, slot, party))
    if skipped_no_photo:
        print("-" * 72)
        print("实画、有领袖但卡上无照片框（不生成）：")
        for year, slot, party, leader in skipped_no_photo:
            print("  %d  %-6s  %s（%s）" % (year, slot, party, leader))
    print("=" * 72)
    print("合计：新建 %d 张 / 跳过 %d 张"
          % (sum(1 for v in done.values() if isinstance(v[0], tuple)),
             sum(1 for v in done.values() if not isinstance(v[0], tuple))))


if __name__ == "__main__":
    main()
