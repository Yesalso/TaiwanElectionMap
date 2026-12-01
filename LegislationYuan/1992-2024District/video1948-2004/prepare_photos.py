# -*- coding: utf-8 -*-
"""
prepare_photos.py — 1948–2004 立法院看板候選人照片前置處理

★ 2026-11-30 改版（使用者指定）：去背演算法**移植自**
  `Mayors/2026NineInOne/board/src/tools/prepare_candidate_photos.py`，
  貼板改為「cover 裁切 ＋ 卡片圓角遮罩」（見 render_board_photo.py）。

一、去背規則（白鍵控 v3：純白閘門 ＋ 連通域分類 ＋ 近白連通生長）

  舊版（2026-11-24）只有一道門檻：三通道 ≥ 255−24 的近白、碰上／左／右緣
  就摳掉。問題有兩個：
    ① tol=24 等於「min ≥ 231」，白襯衫、淺灰西裝、白髮都落進候選遮罩，
       跟外圍背景連通後整片被摳光（2026 版實測：陳瑩的白外套 247–254 被吃光）；
    ② 只做 1px 羽化，輪廓上 229–246 的「頭髮↔白底」過渡像素仍是不透明的，
       貼到深色卡片上就是一圈淺灰白邊（4K 出圖 4–6px，俗稱「貼紙邊」）。

  新版移植 2026 版的三道閘門，並把「過渡環」升級成**近白連通生長**：

    1. 底色取樣：**只取上方兩角**小方塊的中位數（官方照人物在下半部，
       下角常是西裝；實測本目錄 22 張原圖下角全是 20–200 的深色）。
    2. 純白閘門：底色近白（min ≥ 250）時，候選遮罩只認 **min ≥ 255−PW_TOL**
       的像素（PW_TOL=2，≈ #fdfdfd 以上）。白襯衫（247–254）進不了候選。
    3. 連通域分類（「聯通白色區域」的核心）：
         · 面積 ≥ max(BG_MIN_AREA_ABS, BG_MIN_AREA_FRAC×全圖) 才可能當背景
           —— 邊緣雜訊小白點、1px 白線直接保留；
         · 碰上／左／右緣 ⇒ 背景，摳掉；
         · **只碰下緣 ⇒ 衣領／衣物，保留**（沿用舊規則）。
    4. 近白連通生長（取代舊版的 1px 過渡環）：以判定的背景為種子，在
       「min ≥ 255−tol」的近白區裡**整片連通生長**（洪水填充，不限 1px）。
       背景羽化邊、掃描件的淺灰漸層一次吃乾淨；白襯衫被深色西裝隔開、
       與種子不連通，所以不會被吃掉。
    5. 收邊（2026 版 soften_edge）：離背景 3px 內的輪廓按亮度壓 alpha
       —— min ≥ 248 → 0、min ≤ 150 → 不動，中間線性過渡。**不動形狀**，
       所以不會削掉髮絲。
    6. 去污染（2026 版 decontaminate）：輪廓最外 2px 的顏色換成最近的
       內部顏色（頭髮用頭髮色），半透明疊在深色卡上不再發灰。
    7. 裁掉四周全透明邊（trim_alpha）。

  逐張仍有「白襯衫直接貼著白背景」的連通問題時，用 COLLAR_BAND（或
  photos_map.json 條目裡的 "collar_band": [y0, y1]）指定保護帶 —— 帶內
  「左右都被前景夾住」的近白遊程釘成前景（衣物），切斷與上方背景的連通。

二、裁切規則（2026-11-30 新增，移植 2026 版 place_photo 的 cover 口徑）

  成品**不再是「照片框寬 × 自然高」**，而是**恰好等於貼板盒子的像素尺寸**
  （大卡 165×251、小卡 85×151，設計 px；見 slot_geom()["box"]）：
    · cover：短邊貼滿、長邊裁掉 —— 不變形、不留黨色邊條；
    · 頭部錨定：頭頂留 HEAD_TOP_PAD 的空白，往下裁身體（不切頭）；
    · 頭部佔框寬 < 80% 時自動再放大（沿用舊版「頭 ≥ 4/5 框寬」的規矩）。
  貼板端（render_board_photo.py）因此只需「原點貼上 ＋ 卡片圓角遮罩」，
  照片不會再蓋住卡片左下角的圓弧。

三、來源與成品
    ../candidate/<year>/<檔名>.png   →  final/photos/<year>/<年>_<slot>_<黨>_<名>.png
                                        final/photos/<year>/manifest.json

用法：
    python prepare_photos.py --year 2001                       # 依 photos_map.json
    python prepare_photos.py --year 2001 --force               # 重新去背
    python prepare_photos.py --year 2001 --tol 12              # 放寬近白生長容差
    python prepare_photos.py --year 2001 --tol 0 --decontam 0  # 關掉生長／去污染
    python prepare_photos.py --year 2001 --debug-cut           # 另存 *_cut.png 對照
"""
import os
import sys
import json
import argparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layout_board as L            # noqa: E402
import render_board as RB           # noqa: E402  （需 apply_profile 才能定位政黨卡）

SRC_ROOT = os.path.abspath(os.path.join(HERE, "..", "candidate"))
OUT_ROOT = os.path.join(HERE, "final", "photos")
MAP_PATH = os.path.join(HERE, "photos_map.json")

# 無對映照片的左欄卡一律改用這張預設剪影（2026-11-24 使用者指定）
FALLBACK_SRC = os.path.join(SRC_ROOT, "得票率过低.png")
FALLBACK_NAME = "得票率过低"

# ---------------------------------------------------------------- 參數
HEAD_MIN_RATIO = 0.80    # 頭部最大寬度至少佔框寬 4/5（沿用舊版）
HEAD_TOP_PAD = 0.020     # cover 裁切時，頭頂距盒子頂端的留白（× 盒高）
TOL_DEFAULT = 8          # 近白生長容差：min ≥ 255−tol 的近白可被背景連通吃掉
                         #（舊版預設 24 ≈ min≥231，白襯衫會被摳穿）
PW_TOL = 2               # 純白判定容差：min ≥ 255−PW_TOL 才算「背景候選」
BG_PATCH = 12            # 取樣方塊邊長（px）
BG_MIN_AREA_FRAC = 0.04  # 背景連通域面積下限（佔整圖比例）
BG_MIN_AREA_ABS = 400    # 背景連通域絕對面積下限（px）：擋邊緣雜訊小白點
EDGE_REACH = 3           # soften_edge：離背景幾 px 內的輪廓要壓 alpha
DECONTAM_DEFAULT = 2     # decontaminate：輪廓換色半徑（0 = 不做）
SOFT_CUT, SOFT_FLOOR = 248, 150   # soften_edge 的亮度斜坡（見 soften_edge）

# ------------------------------------------------- 個別照片的「衣領保護帶」
# 格式：{姓名: (y0, y1)}（**原圖**像素，y1 不含）。
#
# 為什麼需要：白鍵控的衣領檢查（只碰下緣的連通域才保留）建立在「襯衫與背景
# 之間一定有深色西裝隔開」這個前提上。白襯衫直接貼著白背景、又剛好在輪廓上
# 開一個口子的照片（西裝前襟敞開、襯衫一路頂到輪廓邊），襯衫會跟外圍背景
# 併成**同一個**連通域 → 碰邊緣 → 判成背景，領口被摳穿一個洞。
# 做法：指定一條列帶，帶內「左右都被前景夾住」的近白遊程釘成前景（衣物），
# 等於用一把水平切刀切斷襯衫與上方背景的連通。
#
# 也可以在 photos_map.json 的條目裡寫 "collar_band": [y0, y1]（優先於此表）。
COLLAR_BAND = {}

LEFT_KEYS = ("left1", "left2", "left3", "left4", "left5", "left6")


# ---------------------------------------------------------------- 讀資料
def load_map():
    """讀 photos_map.json。格式見同目錄的 photos_map.example.json。"""
    if not os.path.exists(MAP_PATH):
        return {}
    with open(MAP_PATH, encoding="utf-8") as f:
        return json.load(f)


def cards_by_party(year):
    """回傳 {政黨名: slot key}，由 build_mixed_cards(6) 動態決定。"""
    RB.apply_profile(year)
    cards, _ = RB.build_mixed_cards(6)
    out = {}
    for key, d in zip(LEFT_KEYS, cards):
        out[d.get("cn")] = key
    return out


def resolve_slot(year, party, map_entry):
    """決定貼板 slot：優先用地圖查到的政黨→卡；查不到再用明確指定的 slot。"""
    by_party = cards_by_party(year)
    slot = by_party.get(party)
    if slot:
        return slot
    slot = map_entry.get("slot")
    if slot in LEFT_KEYS:
        return slot
    raise RuntimeError("找不到 %s 在 %s 年左欄的卡片，請在 photos_map.json 指定 slot"
                       % (party, year))


def out_name(year, slot, party, name):
    return "%d_%s_%s_%s.png" % (year, slot, party, name)


def slot_geom(slot, digits=2):
    """貼板幾何：設計座標下的照片框、貼板盒子與卡片圓角。

    ★ 2026-11-30 改版：新增 `box` —— 照片的**實際貼板矩形**。
      照片左緣＝卡片左緣（2026-11-24 指定，滿版貼齊卡片左邊），上緣＝照片框
      上緣（大卡距卡頂 6px、小卡 4px，`party_geom` 的垂直置中），下緣＝卡片
      下緣 +1（沿用舊版，蓋住卡片最後一列）。高度因此比照片框多 5–9px。
      貼板端用「卡片圓角遮罩」把左下角的圓弧還回去，所以照片雖然滿版到
      卡片邊緣，也不會出現方角。

    小卡（left3–left6，2026-11-24 使用者指定）：照片框固定 85×142、
    與文字間距 5px（party_geom 的 small 分支）。
    """
    el = L.by_key(slot)
    x, y, w, h = el["rect"]
    c = L.CARD
    g = L.party_geom(w, h, digits,
                     em_scale=c["em_scale_left"],
                     photo_w_scale=c["photo_w_scale_left"],
                     em_vcenter=True,
                     small=slot in L.SMALL_CARDS)
    if not g["photo"]:
        raise RuntimeError("%s 沒有照片框" % slot)
    px, py, pw, ph = g["photo"]
    box_y = y + py
    box_h = int(round(y + h + 1 - box_y))
    return dict(x=x, bottom=y + h + 1, w=pw,
                frame_x=x + px, frame_y=y + py,
                frame_w=pw, frame_h=ph,
                box=(int(round(x)), int(round(box_y)),
                     int(round(pw)), box_h),
                radius=el.get("radius", 24),
                card_x=x, card_y=y, card_w=w, card_h=h)


# ---------------------------------------------------------------- 去背
def bg_color(arr, patch=BG_PATCH):
    """取**上方兩角**小方塊的中位數當底色（移植 2026 版）。

    ★ 只取上方兩角，不是四角：半身照的人物一定在下半部，下方兩角往往是西裝
      （本目錄實測：蔣經國下角 39,43,52、陳水扁 29,33,52、連戰 10,19,24），
      四角取中位數會把底色算成深色，整張判不出背景。
    """
    import numpy as np

    h, w = arr.shape[:2]
    p = max(2, min(patch, h // 4, w // 4))
    corners = np.concatenate([
        arr[:p, :p].reshape(-1, 3), arr[:p, -p:].reshape(-1, 3),
    ])
    return np.median(corners, axis=0)


def protect_collar_runs(near, band):
    """把列帶 band 內「左右都被前景夾住」的近白遊程釘成前景（衣物）。

    near 是 0/1 的近白遮罩，這裡直接**就地**把該些像素改成 0（＝前景）。
    只看同一列：碰到畫面左右邊緣的遊程一律不動（那是背景）。
    """
    h, w = near.shape
    y0 = max(0, min(h, int(band[0])))
    y1 = max(0, min(h, int(band[1])))
    n_px = 0
    for y in range(y0, y1):
        row = near[y]
        x = 0
        while x < w:
            if not row[x]:
                x += 1
                continue
            s = x
            while x < w and row[x]:
                x += 1
            e = x - 1
            if s > 0 and e < w - 1:          # 左右都還有像素 → 被前景夾住
                row[s:e + 1] = 0
                n_px += e - s + 1
    return n_px


def white_key(im, tol=TOL_DEFAULT, protect=None, pw_tol=PW_TOL):
    """白鍵控去背 v3（純白閘門 ＋ 連通域分類 ＋ 近白連通生長）。

    參數
      tol      近白生長容差：min ≥ 255−tol 的近白區可被背景種子連通吃掉
      protect  衣領保護帶 (y0, y1)（原圖像素）；None = 不做
      pw_tol   純白容差：min ≥ 255−pw_tol 才算背景候選

    回傳 (RGBA, stat)。stat 供 manifest 與報告統計：
      mode/bg/bg_pct/bg_area_min/collar_kept/grow_px/protect_px
    """
    import numpy as np
    import cv2
    from PIL import Image, ImageFilter

    rgb = im.convert("RGB")
    arr = np.array(rgb)
    bg = bg_color(arr)
    h, w = arr.shape[:2]
    mn = arr.min(axis=2)
    white_bg = int(bg.min()) >= 250

    if white_bg:
        # 白底：候選只認純白（白襯衫 247–254 進不了候選）
        core = (mn >= 255 - pw_tol).astype(np.uint8)
        diff = np.abs(arr.astype(np.int16) - 255).max(axis=2)
        grow = (mn >= 255 - tol)              # 生長區：近白（含掃描漸層）
    else:
        # 非白底（灰底等）：沒有「白衣物被誤判」的問題，沿用「與底色差 ≤ tol」
        diff = np.abs(arr.astype(np.int16) - bg.reshape(1, 1, 3).astype(np.int16)).max(axis=2)
        core = (diff <= tl_floor(tol)).astype(np.uint8)
        grow = (diff <= tol)

    protect_px = 0
    if protect:
        protect_px = protect_collar_runs(grow, protect)
        protect_collar_runs(core, protect)

    # ---- 連通域分類（白底才套面積閘門；非白底衣服不可能跟底色混淆）
    area_min = (max(BG_MIN_AREA_ABS, int(BG_MIN_AREA_FRAC * h * w)) if white_bg else 0)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(core, connectivity=8)
    bg_ids, kept_bottom = [], []
    for cid in range(1, n):
        left, top, cw, chh, area = (int(stats[cid, 0]), int(stats[cid, 1]),
                                    int(stats[cid, 2]), int(stats[cid, 3]),
                                    int(stats[cid, 4]))
        if area < area_min:
            continue                                   # 太小：雜訊／白點，保留
        if top == 0 or left == 0 or left + cw >= w:
            bg_ids.append(cid)                         # 背景
        elif top + chh >= h:
            kept_bottom.append(area)                   # 衣領／衣物，保留
    bgmask = (np.isin(lab, np.array(bg_ids, dtype=lab.dtype)) if bg_ids
              else np.zeros(core.shape, bool))

    # ---- 近白連通生長：以背景為種子，在近白區裡整片連通（洪水填充）
    grow_px = 0
    if bg_ids and grow.any():
        gn, glab = cv2.connectedComponents(grow.astype(np.uint8), connectivity=8)
        seeds = np.unique(glab[bgmask & grow])
        seeds = seeds[seeds > 0]
        if seeds.size:
            grown = np.isin(glab, seeds)
            grow_px = int((grown & ~bgmask).sum())
            bgmask |= grown

    alpha = np.where(bgmask, 0, 255).astype("uint8")
    soft = np.array(Image.fromarray(alpha, "L").filter(ImageFilter.GaussianBlur(1.0)))
    alpha = np.where(bgmask, 0, soft)

    out = im.convert("RGBA").copy()
    out.putalpha(Image.fromarray(alpha, "L"))
    stat = dict(mode="white-key" if white_bg else "diff-key",
                tol=tol, pw_tol=pw_tol, bg=[int(v) for v in bg],
                bg_pct=round(float(bgmask.mean()) * 100, 2),
                bg_area_min=area_min, bg_components=len(bg_ids),
                grow_px=grow_px, protect_px=protect_px,
                collar_kept=kept_bottom)
    if alpha.mean() < 5.0:
        print("[warn] 去背後近乎全透明（mean alpha %.1f），請確認來源照片" % alpha.mean())
    return out, stat


def tl_floor(tol):
    """非白底時的「核心」容差：底色本來就有雜訊，核心收緊一點交給生長區補。"""
    return max(6, min(tol, 12))


def soften_edge(im, reach=EDGE_REACH, cut=SOFT_CUT, floor=SOFT_FLOOR):
    """**收掉輪廓白邊**（移植 2026 版）：貼近背景的那一圈按亮度壓 alpha。

    ★ 為什麼光靠白鍵控不夠：人物輪廓最外圈是「頭髮 ↔ 白底」的過渡像素，
      實測 229–246 這種中間值。它們不是純白、所以留下 alpha=255，貼到深色
      卡片上就是**一圈淺灰白邊**（4K 出圖 4–6px，遠看是「貼紙邊」）。

    ★ 做法：只在前景「離背景 reach px 以內」的帶狀區動作，
      alpha *= clamp((cut − min(R,G,B)) / (cut − floor), 0, 1)：
        · min ≥ 248（幾乎就是白底）→ 0，白邊直接消失
        · min ≤ 150（正常頭髮／皮膚／西裝）→ 1，alpha 完全不動
        · 中間值 → 按亮度線性過渡，把過渡像素「本來就該有的半透明」還回去
      **不動顏色、不動形狀**，深色輪廓（西裝、黑髮）不受影響。

    ★ 背景用 alpha < 16 判（不是 alpha == 0）：白鍵控之後輪廓有 1px 羽化，
      貼著邊界的一圈是 alpha 12–200 的過渡像素，拿「alpha > 0」當前景會讓
      背景擴不進來。
    回傳 (RGBA, 被壓過的像素數)
    """
    import numpy as np
    from scipy import ndimage
    from PIL import Image

    arr = np.array(im)
    alpha = arr[:, :, 3].astype(np.float32)
    fg = alpha > 0
    bg = alpha < 16
    band = fg & ndimage.binary_dilation(bg, iterations=reach)
    m = arr[:, :, :3].min(axis=2).astype(np.float32)
    f = np.clip((cut - m) / float(cut - floor), 0.0, 1.0)
    hit = band & (f < 1.0)
    alpha[band] *= f[band]
    arr[:, :, 3] = np.clip(alpha, 0, 255).astype("uint8")
    return Image.fromarray(arr, "RGBA"), int(hit.sum())


def decontaminate(im, radius=DECONTAM_DEFAULT):
    """**邊緣換色**（移植 2026 版）：輪廓最外 radius px 換成最近的內部顏色。

    soften_edge 只把白邊 alpha 壓淡；留在輪廓上的半透明像素顏色還是白的，
    疊在深色卡片上仍會泛灰。這裡把那一圈改成最近的**內部顏色**（頭髮用頭髮
    色、西裝用西裝色），半透明疊上去才不會發灰。**alpha 完全不動**。
    回傳 (RGBA, 被換色的像素數)
    """
    import numpy as np
    from scipy import ndimage
    from PIL import Image

    if radius <= 0:
        return im, 0
    arr = np.array(im)
    alpha = arr[:, :, 3]
    fg = alpha > 0
    if not fg.any():
        return im, 0
    core = ndimage.binary_erosion(fg, iterations=radius)
    if not core.any():
        core = fg
    _, (iy, ix) = ndimage.distance_transform_edt(~core, return_indices=True)
    band = fg & ~core
    arr[band, 0] = arr[iy[band], ix[band], 0]
    arr[band, 1] = arr[iy[band], ix[band], 1]
    arr[band, 2] = arr[iy[band], ix[band], 2]
    return Image.fromarray(arr, "RGBA"), int(band.sum())


def trim_alpha(im, pad=2):
    """裁掉四周全透明的邊（保留 pad px 餘裕，羽化邊緣不會被切到）。"""
    import numpy as np

    a = np.array(im.getchannel("A"))
    rows = np.where((a > 8).any(axis=1))[0]
    cols = np.where((a > 8).any(axis=0))[0]
    if rows.size == 0:
        return im
    x0 = max(0, cols.min() - pad)
    y0 = max(0, rows.min() - pad)
    x1 = min(im.width, cols.max() + 1 + pad)
    y1 = min(im.height, rows.max() + 1 + pad)
    return im.crop((x0, y0, x1, y1))


def head_info(im, ratio=0.55):
    """量頭部（移植 2026 版 head_info）：墨跡上緣起 ratio 高度內的最大水平跨度。

    回傳 {head_w, head_cx, ink_top, ink_h}（單位＝輸入影像像素）。
    """
    import numpy as np

    a = np.array(im.getchannel("A"))
    rows = np.where((a > 128).any(axis=1))[0]
    if rows.size == 0:
        return dict(head_w=0, head_cx=im.width // 2, ink_top=0, ink_h=0)
    top, bot = int(rows.min()), int(rows.max())
    ink_h = bot - top + 1
    zone = a[top: top + max(1, int(ink_h * ratio))]
    best_w, best_mid, sum_mid, nrow = 0, im.width // 2, 0, 0
    for row in zone:
        xs = np.where(row > 128)[0]
        if xs.size == 0:
            continue
        span = int(xs.max() - xs.min() + 1)
        mid = int((xs.max() + xs.min()) // 2)
        sum_mid += mid
        nrow += 1
        if span > best_w:
            best_w, best_mid = span, mid
    return dict(head_w=best_w, head_cx=best_mid if nrow else im.width // 2,
                ink_top=top, ink_h=ink_h)


def flatten_flat_shape(im):
    """把「單色剪影」的 RGB 統一成同一個顏色（alpha 不動）。

    ★ 為什麼：`得票率过低.png` 是**單色**灰人形（實測：白 573k px＋灰 190
      496k px＋不到 0.2% 的抗鋸齒過渡），邊緣那圈 191–254 的過渡像素在
      960→85（×0.09）的降採樣後，會在輪廓外留下 1px 比本體亮 12 級的亮邊
      （實測 202 vs 190）—— 貼在同色系灰卡上很明顯。
      剪影本來就不需要明暗層次，直接把 RGB 統一成前景中位色，
      留下的 alpha 邊緣就是抗鋸齒的柔邊，乾淨且不影響形狀。
    """
    import numpy as np
    from PIL import Image

    a = np.array(im)
    fg = a[:, :, 3] > 128
    if not fg.any():
        return im
    med = np.median(a[fg][:, :3], axis=0).astype("uint8")
    a[:, :, :3] = med
    return Image.fromarray(a, "RGBA")


def resize_rgba(im, size, resample=None):
    """**预乘 alpha** 的缩放：避免「白边外溢」（2026-11-30 修）。

    ★ 为什么需要：PIL 的 resize 把 RGBA 当四条独立通道算，RGB 里那些
      「颜色还是白的、alpha 已经很低」的过渡像素会被照权重混进结果 ——
      大倍率降采样时（剪影 960×1125 → 85×147，×0.09；蒋经国 669×1014 → 165，
      ×0.25），轮廓外会浮出一圈比本体亮 10–15 的**亮环**，贴在深色卡上就是
      「白描边」。剪影（灰 190 + 白底）最明显。
    ★ 做法：先 RGB×alpha 预乘 → 逐通道 LANCZOS → 再除以缩回来的 alpha。
      低 alpha 的白色像素权重被 alpha 压掉，不再污染轮廓颜色。
    """
    import numpy as np
    from PIL import Image

    if resample is None:
        resample = Image.LANCZOS
    a = np.array(im.convert("RGBA")).astype(np.float32)
    al = a[:, :, 3:4]
    pm = a[:, :, :3] * (al / 255.0)
    chans = [np.asarray(Image.fromarray(pm[:, :, c], mode="F").resize(size, resample))
             for c in range(3)]
    af = np.asarray(Image.fromarray(al[:, :, 0], mode="F").resize(size, resample))
    af = np.clip(af, 0.0, 255.0)
    rgb = np.stack(chans, axis=2) * 255.0 / np.maximum(af[:, :, None], 1e-3)
    out = np.zeros((size[1], size[0], 4), np.float32)
    out[:, :, :3] = np.clip(rgb, 0, 255)
    out[:, :, 3] = af
    return Image.fromarray(out.astype("uint8"), "RGBA")


def fit_to_box(cut, box_w, box_h, min_ratio=HEAD_MIN_RATIO,
               top_pad=HEAD_TOP_PAD, center=False):
    """把去背圖 **cover 裁切**成恰好 box_w×box_h（不變形、不切頭）。

    ★ 2026-11-30（使用者指定「照片要進行一定的裁減」）：取代舊版
      「等比縮到框寬 → 只裁兩側透明邊 → 高度自然」的做法。舊做法有三個問題：
        · 照片比框高時底部對齊、頂部溢出卡片，頭被卡片上緣切掉（大頭照最明顯）；
        · 照片比框矮時下方留一條黨色，看起來像「沒貼滿」；
        · 兩側永遠是方形直角，蓋掉卡片左下角的圓弧。
      改成 cover（短邊貼滿、長邊裁掉）之後，照片畫布與貼板盒子完全重合。

    錨定規則：
      · 垂直：頭頂釘在盒頂往下 top_pad×盒高 的位置，**往下裁身體**（不切頭）；
        頭頂上方本來就沒有內容，等於給頭一點呼吸空間。
      · 水平：以頭部中心對齊盒中心；頭部量不出來時退回置中。
      · 頭部佔盒寬 < min_ratio（預設 80%）時**再放大**到剛好 80%，
        沿用舊版「頭 ≥ 4/5 框寬」的規矩（小圖放大也靠這條）。

    center=True：剪影補位用 —— 不量頭，直接置中裁（剪影沒有頭頂可言）。
    回傳 (Image, info)。
    """
    import numpy as np
    from PIL import Image

    cw, ch = cut.size
    s = max(box_w / float(cw), box_h / float(ch))
    hd = head_info(cut) if not center else dict(head_w=0, head_cx=cw // 2,
                                                ink_top=0, ink_h=ch)
    if not center and hd["head_w"] > 0:
        s = max(s, min_ratio * box_w / float(hd["head_w"]))   # 頭部滿版下限
    sw, sh = max(box_w, int(round(cw * s))), max(box_h, int(round(ch * s)))
    big = resize_rgba(cut, (sw, sh))     # 预乘缩放，防白边外溢

    if center:
        # 剪影補位：不量頭，但上緣同樣留 top_pad 的呼吸空間
        # （trim_alpha 會把四周透明邊裁掉，不留這一手剪影會頂到照片框最上緣）
        y0 = min(sh - box_h, int(round(top_pad * box_h)))
    else:
        y0 = int(round(hd["ink_top"] * s - top_pad * box_h))
    y0 = max(0, min(sh - box_h, y0))

    x0 = int(round(hd["head_cx"] * s - box_w / 2.0))
    x0 = max(0, min(sw - box_w, x0))

    out = big.crop((x0, y0, x0 + box_w, y0 + box_h))
    after = hd["head_w"] * s / float(box_w) if hd["head_w"] else 0.0
    info = dict(head_w_source=hd["head_w"], head_cx_source=hd["head_cx"],
                ink_top_source=hd["ink_top"],
                scale=round(s, 4), scaled=[sw, sh], crop=[x0, y0],
                head_ratio_after=round(after, 3),
                head_ratio_before=round(hd["head_w"] / float(cw), 3),
                upscaled=bool(s > 1.0))
    return out, info


# ---------------------------------------------------------------- 主流程
def prepare_one(item, year, height_mode, force, tol=TOL_DEFAULT,
                decontam=DECONTAM_DEFAULT, reach=EDGE_REACH, debug_cut=False):
    from PIL import Image

    src = os.path.join(SRC_ROOT, str(year), item["src"])
    if not os.path.exists(src):
        raise FileNotFoundError(src)

    slot = item["slot"]
    dst_dir = os.path.join(OUT_ROOT, str(year))
    dst = os.path.join(dst_dir, out_name(year, slot, item["party"], item["name"]))
    if os.path.exists(dst) and not force:
        return dict(slot=slot, src=item["src"], out=os.path.basename(dst),
                    status="skip", size=Image.open(dst).size)

    g = slot_geom(slot, digits=len(str(item.get("seats", 0))))
    box_x, box_y, box_w, box_h = g["box"]

    im = Image.open(src).convert("RGBA")
    ow, oh = im.size
    alpha0 = im.getchannel("A")
    already = alpha0.getextrema()[0] < 250      # 原圖已是去背 PNG → 沿用 alpha

    if already:
        import numpy as np
        cut = im
        stat = dict(mode="already-cut", tol=None, bg=[],
                    bg_pct=round(100.0 * float((np.array(alpha0) < 8).mean()), 2),
                    collar_kept=[], grow_px=0, protect_px=0)
    else:
        protect = item.get("collar_band") or COLLAR_BAND.get(item.get("name"))
        cut, stat = white_key(im, tol, protect=protect)
        stat["protect"] = list(protect) if protect else []
        if item.get("fallback"):
            cut = flatten_flat_shape(cut)

    cut, soft_px = soften_edge(cut, reach)     # 源尺寸：按亮度壓掉近白的 alpha
    cut = trim_alpha(cut)
    out, info = fit_to_box(cut, box_w, box_h, center=bool(item.get("fallback")))
    # ★ 去污染放在**縮放之後**（2026-11-30 修）：白邊／亮環是「貼板尺寸」上
    #   1–2px 的東西。在源尺寸做（半徑 2px）遇到大倍率降採樣（剪影 960→85、
    #   蔣經國 669→165）會被縮圖平均成一圈更寬的亮環 —— 剪影（灰 190＋白底）
    #   實測輪廓外浮出 202–203 的亮邊。改成在成品上換最外 1–2px，
    #   無論原圖多大，換色帶寬都剛好是「看得到的那 1–2px」。
    decon_r = decontam if box_w >= 120 else max(1, decontam - 1)
    out, decon_px = decontaminate(out, decon_r)

    os.makedirs(dst_dir, exist_ok=True)
    out.save(dst)
    if debug_cut:
        cut.save(dst.replace(".png", "_cut.png"))

    stat.update(name=item.get("name"), party=item.get("party"),
                fallback=bool(item.get("fallback")),
                source_size=[ow, oh], cut_size=list(cut.size),
                output_size=list(out.size),
                soften_px=soft_px, decontam_px=decon_px,
                decontam_r=decon_r,
                box=[box_x, box_y, box_w, box_h],
                radius=g["radius"], fit=info, tol=tol,
                decontam=decontam, reach=reach)
    return dict(slot=slot, src=item["src"],
                out=os.path.basename(dst), status="done", **stat)


def items_for_year(year, mapping, fallback=True):
    """把 {政黨: {...}} 轉成含 slot 的項目列表。

    2026-11-24 使用者指定：左欄**每一張**卡都要有照片 ——
    photos_map.json 沒有對映的卡一律用 FALLBACK_SRC（灰人形剪影）補位。
    """
    entries = mapping.get(str(year), [])
    if isinstance(entries, dict):
        entries = [dict(party=k, **v) for k, v in entries.items()]
    out = []
    covered = set()
    for e in entries:
        item = dict(e)
        item["slot"] = resolve_slot(year, e["party"], e)
        covered.add(item["slot"])
        out.append(item)
    if fallback:
        RB.apply_profile(year)
        cards, _ = RB.build_mixed_cards(6)
        for key, d in zip(LEFT_KEYS, cards):
            if key in covered:
                continue
            out.append(dict(party=d["cn"], src=FALLBACK_SRC,
                            name=FALLBACK_NAME, seats=d["seats"],
                            slot=key, fallback=True))
    return out


def main():
    ap = argparse.ArgumentParser(
        description="1948–2004 候選人照片去背（純白閘門＋連通域分類）＋cover 裁切")
    ap.add_argument("--year", type=int, required=True, help="要比對的年份")
    ap.add_argument("--tol", type=int, default=TOL_DEFAULT,
                    help="近白生長容差：min ≥ 255−tol 的近白可被背景連通（預設 %d）"
                         % TOL_DEFAULT)
    ap.add_argument("--decontam", type=int, default=DECONTAM_DEFAULT,
                    help="輪廓換色半徑 px（預設 %d；0 = 不做）" % DECONTAM_DEFAULT)
    ap.add_argument("--reach", type=int, default=EDGE_REACH,
                    help="輪廓壓 alpha 的帶寬 px（預設 %d）" % EDGE_REACH)
    ap.add_argument("--height-mode", choices=("auto", "keep"), default="auto",
                    help="[已停用] 舊版高度模式；新版一律 cover 裁到貼板盒子")
    ap.add_argument("--debug-cut", action="store_true",
                    help="另存未裁切的去背圖（*_cut.png）方便對照")
    ap.add_argument("--force", action="store_true", help="已存在的成品也重做")
    a = ap.parse_args()
    if a.height_mode != "auto":
        print("[note] --height-mode 已停用：照片一律 cover 裁切到貼板盒子")

    mapping = load_map()
    items = items_for_year(a.year, mapping)
    if not items:
        raise SystemExit("%s 年沒有照片對照，請編輯 %s" % (a.year, MAP_PATH))

    rows = []
    for item in items:
        row = prepare_one(item, a.year, a.height_mode, a.force, a.tol,
                          a.decontam, a.reach, a.debug_cut)
        rows.append(row)
        fit = row.get("fit") or {}
        print("[photo] %-6s %-8s %-6s %s→%s  背景%.1f%%(生長%d) 收邊%d 換色%d 頭%.0f%%→%.0f%%%s"
              % (row["slot"], row.get("party", ""), item["name"],
                 row.get("source_size", row.get("size")), row.get("output_size"),
                 row.get("bg_pct", 0), row.get("grow_px", 0),
                 row.get("soften_px", 0), row.get("decontam_px", 0),
                 100 * (fit.get("head_ratio_before") or 0),
                 100 * (fit.get("head_ratio_after") or 0),
                 " (剪影置中)" if item.get("fallback") else ""))

    manifest = dict(year=a.year, tol=a.tol, decontam=a.decontam, reach=a.reach,
                    algo="white-key v3 (pure-white gate + CC classify + near-white flood)"
                         " + cover crop + card radius mask",
                    source_root=os.path.relpath(SRC_ROOT, HERE), items=rows)
    path = os.path.join(OUT_ROOT, str(a.year), "manifest.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print("manifest:", path)


if __name__ == "__main__":
    main()
