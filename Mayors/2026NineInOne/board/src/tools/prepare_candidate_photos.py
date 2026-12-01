# -*- coding: utf-8 -*-
"""prepare_candidate_photos.py —— 候選人照片去背（白鍵控＋衣領檢查）與頭部量測。

★ 為什麼需要這支：看板主卡（`left/card`、`right/card`，452×620）目前只畫
  「政黨純色 + 一圈亮線」，照片留给使用者後製。要讓看板自己貼照片，就得先把
  `dist/assets/candidate/<姓名>.png`（官方照，白底）摳成透明 PNG。

  來源                                    成品
   -------------------------------------   ----------------------------------
   dist/assets/candidate/<姓名>.png        dist/assets/photo_cut/<姓名>.png
   （白底、不透明）                         （透明底、已裁掉四周透明邊）
                                           dist/assets/photo_cut/manifest.json

★ 去背規則（2026-11-29 使用者指定改版）：

  1. **只有「純白 #ffffff」才進背景候選**（PW_TOL=0）：舊版「與底色差 ≤ tol」
     （tol=8，即 min≥247）會把白色西裝外套（247–254）整片圈進來——陳瑩那張
     的外套就是這樣被摳光的。新版的 tol 只用於背景確定後的 1px 過渡環。
  2. **而且要「連成一大片」**：候選連通域面積 ≥ max(2000, 5%×全圖) 才可能是
     背景；邊緣小白點、細白線一律保留。
  3. **逐連通域分類（衣領檢查，沿用）**：碰上／左／右邊緣的大面積純白連通域
     ⇒ 背景，摳掉；**只碰下邊緣**的純白連通域 ⇒ 判定為衣領／衣物 ⇒ 保留；
     不碰任何邊緣的（襯衫、眼白）本來就保留。
  4. alpha 二值化後對邊界做 1px 高斯羽化，消除白底硬邊。

★ 個別照片仍有「白襯衫直接貼著白背景」的連通問題時，用 COLLAR_BAND 保護帶
  （見下方註解）；有爭議的照片用 `--tol` 調過渡環，或看 manifest 的 `bg_pct`。

執行：
    python src/tools/prepare_candidate_photos.py 桃園市          # 依看板取前 2 名
    python src/tools/prepare_candidate_photos.py 桃園市 --force  # 重摳
    python src/tools/prepare_candidate_photos.py --names 張善政 黃世杰
    python src/tools/prepare_candidate_photos.py 桃園市 --tol 12 # 放寬底色容差

★ 原圖已經是去背 PNG（有透明像素）時直接沿用它的 alpha，不再跑白鍵控。
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

# ---------------------------------------------------------------- 路徑
BOARD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC_DIR = os.path.join(BOARD, "dist", "assets", "candidate")
OUT_DIR = os.path.join(BOARD, "dist", "assets", "photo_cut")
BOARDS_DIR = os.path.join(BOARD, "dist", "boards")

TOL_DEFAULT = 8         # 過渡環容差（見 white_key：只作用在背景 1px 擴張環）
PW_TOL = 0              # 「純白」判定容差：0 = 嚴格 #ffffff（2026-11-29 使用者指定）
BG_PATCH = 14           # 四角取樣方塊邊長（px）
BG_MIN_AREA_FRAC = 0.05 # 背景連通域面積下限（佔整圖比例）：白色衣物再大也該 < 5%
BG_MIN_AREA_ABS = 2000  # 背景連通域絕對面積下限（px）：擋掉邊緣雜訊小白點
HEAD_RATIO = 0.55       # 量頭寬時只看「墨跡上緣起 55% 高度」，與參考版同口徑
EDGE_REACH = 3          # soften_edge：離背景幾 px 內的輪廓要壓 alpha
DECONTAM_DEFAULT = 2    # decontaminate：輪廓換色半徑（0 = 不做）

# ------------------------------------------------- 個別照片的「衣領保護帶」
# 格式：{姓名: (y0, y1)}（原圖像素，y1 不含）。
#
# 為什麼需要這一條：白鍵控的衣領檢查（只碰下邊緣的連通域才保留）建立在
# 「襯衫與背景之間一定有深色西裝隔開」這個前提上。**白襯衫直接貼著白背景**
# 的照片（西裝前襟敞開、襯衫一路頂到輪廓邊緣）沒有那道深色分隔，
# 襯衫會與外圍背景併成**同一個**連通域 → 整個連通域碰上邊緣 → 判成背景，
# 領口被摳穿一個洞，貼到深色卡上就是一個透明的缺口。
#
# 做法（只作用在指定的列帶內，逐列處理）：若某一列上有一段近白像素
# **左右都被前景夾住**（例如領帶 ↔ 西裝翻領之間那塊襯衫），就把它釘成前景；
# 碰到畫面左右邊緣的遊程不動（那些確實是背景）。把列帶的上緣當成「切刀」，
# 剛好切斷襯衫與上方背景的連通，剩下的襯衫自成一個連通域、
# 因為碰下邊緣而走既有的衣領檢查被保留。
#
# ★ 2026-11-29（使用者指定）：「黃國昌的衣領不要當成白色摳掉」。
#   實測原圖 715×1050：襯衫右襟 x 445–521 / y 870–955 與背景連通
#   （連通域 #1 面積 210,050、bbox x0–714 / y0–988），領口右側被摳穿。
#   實測逐列遊程（y=870 → 495–501＋503–714；y=880 → 487–506＋516–714；
#   y=920 → 465–516＋591–714；y=950 → 495–521＋657–714），
#   所以保護帶取 y 866–965：帶內那一段襯衫左右都有深色，正好被「夾住」。
COLLAR_BAND = {
    "黃國昌": (866, 965),
}


def protect_collar_runs(near, band):
    """把列帶 band 內「左右都被前景夾住」的近白遊程釘成前景（衣物）。

    near 是 0/1 的近底遮罩，這裡直接**就地**把該些像素改成 0（＝前景）。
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



# ---------------------------------------------------------------- 讀資料
def load_board(board_id):
    """讀 dist/boards/<id>/board.js（`window.BOARD = {...}` 是一段純 JSON）。"""
    path = os.path.join(BOARDS_DIR, board_id, "board.js")
    if not os.path.isfile(path):
        raise SystemExit("找不到 %s（先跑 _gen_boards.py）" % path)
    with open(path, encoding="utf-8") as f:
        s = f.read()
    return json.loads(s[s.index("{"): s.rindex("}") + 1])


def find_board_id(county):
    """縣市名或看板 id（`2026-taoyuan`）→ 看板 id。"""
    if os.path.isdir(os.path.join(BOARDS_DIR, county)):
        return county
    for d in sorted(os.listdir(BOARDS_DIR)):
        if d.endswith("-nomap"):
            continue
        try:
            meta = load_board(d).get("meta", {})
        except Exception:                                   # noqa: BLE001
            continue
        if meta.get("county") == county or meta.get("countyShort") == county:
            return d
    raise SystemExit("找不到縣市「%s」的看板" % county)


def top_names(board_id, n=2):
    """看板上實際印在主卡的 n 位（依得票遞減）—— 口徑同 election-model.js。"""
    board = load_board(board_id)
    cands = board.get("candidates") or []
    ranked = sorted(cands, key=lambda c: c.get("votes") or 0, reverse=True)
    return [c["name"] for c in ranked[:n]]


def ranked_names(board_id):
    """看板上**全部**候選人（依得票遞減）。

    ★ 2026-11-29（需求）：「花蓮魏嘉賢的圖片也在裡面，要把他的照片加上去」——
      魏嘉賢是花蓮第 3 名，坐在第 3 名高卡（`minorCards` 的 `big:`），
      舊版只去背前 2 名，所以他一直沒有去背圖、卡片是空的黨色方塊。
      現在改成：前 2 名照舊（缺原圖→剪影佔位），第 3 名以後**只要有原圖就去背**，
      沒有原圖的不產剪影（保持黨色方塊，避免整排小卡都變灰人形）。
    """
    board = load_board(board_id)
    cands = board.get("candidates") or []
    ranked = sorted(cands, key=lambda c: c.get("votes") or 0, reverse=True)
    return [c["name"] for c in ranked]


def has_source(name):
    return os.path.isfile(os.path.join(SRC_DIR, name + ".png"))


# ---------------------------------------------------------------- 去背
def bg_color(arr, patch=BG_PATCH):
    """取**上方兩角**小方塊的中位數當底色。官方照是純白 (255,255,255)。

    ★ 只取上方兩角，不是四角：半身照的人物一定在下半部，下方兩角
      往往是西裝（張善政：實測四角中位數 [164,165,171] → 整張判不出背景，
      背景 0%、頭寬被量成 100%），上方兩角則一定還是底色。
    """
    h, w = arr.shape[:2]
    p = max(2, min(patch, h // 4, w // 4))
    corners = np.concatenate([
        arr[:p, :p].reshape(-1, 3), arr[:p, -p:].reshape(-1, 3),
    ])
    return np.median(corners, axis=0)


def white_key(im, tol=TOL_DEFAULT, protect=None):
    """白鍵控去背（含衣領檢查）。回傳 (RGBA, 統計 dict)。

    ★ 2026-11-29（使用者指定）新規則：**只有「純白 #ffffff」而且「連成一大片」
      才視為背景**。舊規則用「與底色差 ≤ tol（tol=8，即 min≥247）」圈近底，
      白色西裝外套（實測 陳瑩那張外套像素全落在 247–254）整片落進近底遮罩、
      又跟外圍背景連通，結果整件外套被摳光，貼到深色卡上只剩圍巾和頭髮。

      新規則三道閘門，衣服要被誤殺得同時踩中全部：
      1. **純白**：min(R,G,B) ≥ 255 − PW_TOL（PW_TOL=0，嚴格 #ffffff）才進候選遮罩。
         白外套是「有一點點白」（247–254），根本進不了候選。
      2. **一大片**：候選連通域面積 ≥ max(BG_MIN_AREA_ABS,
         BG_MIN_AREA_FRAC×全圖) 才可能是背景——邊緣雜訊小白點、1px 白線
         直接出局（保留成前景，不再像舊版「碰上/左/右緣一律殺」）。
      3. **碰上/左/右緣**（沿用舊規則）；**只碰下緣 ⇒ 衣領/衣物，保留**（沿用）。

    實測 陳瑩 290×456：純白像素 26.3%，全部屬於同一個碰上/左/右緣的
      34,733px 連通域（＝真背景，含髮梢與畫面邊之間的縫）；外套純白像素
      幾乎為 0，與背景連通域**不**相連 → 外套整件保留。

    ★ 底色**不是白**的照片（吳秀華：灰底 168 + 深色西裝）不存在「白衣物被
      誤判」的問題，嚴格純白反而會把灰底全留下（實測摳掉 0.0%）。所以：
      底色近白（bg_color 三通道 ≥ 250）⇒ 走「嚴格純白」候選；
      底色非白 ⇒ 沿用舊的「與底色差 ≤ tol」候選。兩種都套同一道
      「一大片」面積閘門與上/左/右緣、下緣衣領規則。

    其餘流程沿用：
      · protect：衣領保護帶（原圖 y 範圍，見 COLLAR_BAND）——帶內「左右都被
        前景夾住」的近白遊程直接釘成前景，切斷襯衫與上方背景的連通。
      · tol：白底時只做**過渡環**——背景確定後向外擴 1px、只吃「與白差 ≤ tol」
        的過渡像素（羽化邊那圈）；非白底時仍是圈背景本體的容差。
      · 背景保持 0、前景邊界 1px 高斯羽化。
    """
    import cv2

    rgb = im.convert("RGB")
    arr = np.array(rgb)
    bg = bg_color(arr)
    h, w = arr.shape[:2]

    # 1) 候選遮罩：白底 → 嚴格純白；非白底 → 與底色差 ≤ tol（舊規則）
    mn = arr.min(axis=2)
    if int(bg.min()) >= 250:
        near = (mn >= 255 - PW_TOL)
        diff = np.abs(arr.astype(np.int16) - 255).max(axis=2)
    else:
        diff = np.abs(arr.astype(np.int16) - bg.reshape(1, 1, 3).astype(np.int16)).max(axis=2)
        near = (diff <= tol)
    near = near.astype(np.uint8)

    kept_collar = 0
    if protect:
        kept_collar = protect_collar_runs(near, protect)

    # 2)+3) 連通域分類。
    #   白底：純白 + 一大片 + 碰上/左/右緣 ⇒ 背景（面積閘門擋小白點與白衣物）。
    #   非白底（灰底等）：衣服不可能跟底色混淆，**不需要**面積閘門——
    #   吳秀華實測 0.9% 的灰底小角落若被閘門擋下會留灰塊，所以沿用舊規則。
    n, lab = cv2.connectedComponents(near, connectivity=8)
    white_bg = int(bg.min()) >= 250
    area_min = (max(BG_MIN_AREA_ABS, int(BG_MIN_AREA_FRAC * h * w)) if white_bg else 0)
    bg_ids, kept_bottom = [], []
    for cid in range(1, n):
        ys, xs = np.where(lab == cid)
        if len(ys) < area_min:
            continue                             # 太小：雜訊/衣領白點，保留
        if ys.min() == 0 or xs.min() == 0 or xs.max() == w - 1:
            bg_ids.append(cid)                   # 背景
        elif ys.max() == h - 1:
            kept_bottom.append((cid, len(ys)))   # 衣領／衣物，保留
    bgmask = (np.isin(lab, np.array(bg_ids, dtype=lab.dtype)) if bg_ids
              else np.zeros(near.shape, bool))

    # 過渡環：白底時背景向外擴 1px，只吃與白差 ≤ tol 的過渡像素（羽化邊那圈）
    if bg_ids and tol > 0 and int(bg.min()) >= 250:
        ring = cv2.dilate(bgmask.astype(np.uint8), np.ones((3, 3), np.uint8),
                          iterations=1).astype(bool) & (diff <= tol) & ~bgmask
        bgmask |= ring

    alpha = np.where(bgmask, 0, 255).astype("uint8")
    soft = np.array(Image.fromarray(alpha, "L").filter(ImageFilter.GaussianBlur(1.0)))
    alpha = np.where(bgmask, 0, soft)

    out = im.convert("RGBA").copy()
    out.putalpha(Image.fromarray(alpha, "L"))
    stat = dict(tol=tol, pw_tol=PW_TOL, bg=[int(v) for v in bg],
                bg_pct=round(float(bgmask.mean()) * 100, 2),
                bg_area_min=area_min,
                collar_kept=[n_ for _, n_ in kept_bottom],
                collar_band_px=kept_collar)
    if alpha.mean() < 5.0:
        print("  [warn] 去背後近乎全透明（mean alpha %.1f），請確認來源照片" % alpha.mean())
    return out, stat


def trim_alpha(im, pad=2):
    """裁掉四周全透明的邊（保留 pad px 餘裕，羽化邊緣不會被切到）。"""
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


def soften_edge(im, reach=3, cut=248, floor=150):
    """**收掉輪廓白邊**：貼近背景的那一圈，按亮度把 alpha 壓下去。

    ★ 為什麼光靠白鍵控不夠：人物輪廓最外圈是「頭髮 ↔ 白底」的過渡像素，
      實測 246–229 這種中間值（比 tol=8 的門檻 247 只低一級）。它們不是近底、
      所以被保留成 alpha=255，貼到深綠／深藍色卡上就是**一圈淺灰白邊**
      （4K 出圖約 4–6px，遠看是「貼紙邊」，近看像沒摳乾淨）。

    ★ 做法：只在前景「離背景 reach px 以內」的帶狀區動作，
      alpha *= clamp((cut − min(R,G,B)) / (cut − floor), 0, 1)：
        · min ≥ 248（幾乎就是白底）→ 0，白邊直接消失
        · min ≤ 150（正常頭髮／皮膚／西裝）→ 1，alpha 完全不動
        · 中間值 → 按亮度線性過渡，等於把過渡像素「本來就該有的半透明」還回去
      **不動顏色、不動形狀**，只在最外 3px 做軟化；深色輪廓（西裝、黑髮）不受影響。

    ★ 為什麼不是「侵蝕 1px」：實測侵蝕會把髮絲削掉、邊緣變鋸齒，
      而亮度斜坡保留原本的輪廓形狀，只是把不該滿版的過渡像素變淡。

    ★ 帶狀區的「背景」用 alpha < 16 判，不是 alpha == 0：
      白鍵控之後輪廓有 1px 高斯羽化，貼著邊界的一圈是 alpha 12–200 的過渡像素；
      若拿「alpha > 0」當前景，`binary_dilation(~fg)` 從真背景往外擴時會被這一圈
      擋住。實測 (146,30) 那顆 (245,245,246)、alpha 255 的純白點離真背景只有
      1px，卻因為中間隔著 alpha=18 的羽化像素而落在 3px 帶之外，白邊就活下來了。
    """
    from scipy import ndimage

    arr = np.array(im)
    alpha = arr[:, :, 3].astype(np.float32)
    fg = alpha > 0
    bg = alpha < 16
    band = fg & ndimage.binary_dilation(bg, iterations=reach)
    m = arr[:, :, :3].min(axis=2).astype(np.float32)
    f = np.clip((cut - m) / float(cut - floor), 0.0, 1.0)
    alpha[band] *= f[band]
    arr[:, :, 3] = np.clip(alpha, 0, 255).astype("uint8")
    return Image.fromarray(arr, "RGBA")


def decontaminate(im, radius=2):
    """**邊緣換色**：輪廓最外 radius px 的顏色換成「內部最近的顏色」。

    soften_edge 只把白邊的 alpha 壓淡；留在輪廓上的半透明像素顏色還是白的，
    疊在深色卡片上仍會泛白。這裡把那一圈改成最近的**內部顏色**（頭髮用頭髮色、
    西裝用西裝色），半透明疊上去才不會發灰。

    ★ 做法：前景往內侵蝕 radius px 當「核心」，輪廓帶每個像素取最近的核內像素顏色
      （scipy 的 distance_transform_edt 回傳最近點索引）；**alpha 完全不動**。
    """
    from scipy import ndimage

    arr = np.array(im)
    alpha = arr[:, :, 3]
    fg = alpha > 0
    if not fg.any():
        return im
    core = ndimage.binary_erosion(fg, iterations=radius)
    if not core.any():
        core = fg
    _, (iy, ix) = ndimage.distance_transform_edt(~core, return_indices=True)
    band = fg & ~core
    arr[band, 0] = arr[iy[band], ix[band], 0]
    arr[band, 1] = arr[iy[band], ix[band], 1]
    arr[band, 2] = arr[iy[band], ix[band], 2]
    return Image.fromarray(arr, "RGBA")


def head_info(im, ratio=HEAD_RATIO):
    """量頭部：墨跡上緣起 ratio 高度內，「不透明像素最大水平跨度」。

    回傳 {head_w, head_cx, ink_top, ink_h}（單位＝成品像素）。
    compose 端用 head_w 決定縮放，用 ink_top 決定头顶留白。
    """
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


# ---------------------------------------------------------------- 主流程
FALLBACK_SRC = os.path.join(BOARD, "dist", "assets", "share", "low_pct.png")
FALLBACK_TINT = (96, 102, 110)      # 剪影染色（＝theme ind 的 deep 色調，灰卡上看得到）
FALLBACK_ALPHA = 0.85
NATIONAL_BOARD = "2026-national"    # 全國看板候選人是政黨，不貼人物照片


def tint_silhouette(im):
    """把灰階剪影染成 FALLBACK_TINT、alpha 打 85 折（佔位感）。"""
    arr = np.array(im.convert("RGBA")).astype(np.float32)
    a = arr[:, :, 3]
    arr[:, :, 0] = FALLBACK_TINT[0]
    arr[:, :, 1] = FALLBACK_TINT[1]
    arr[:, :, 2] = FALLBACK_TINT[2]
    arr[:, :, 3] = a * FALLBACK_ALPHA
    return Image.fromarray(np.clip(arr, 0, 255).astype("uint8"), "RGBA")


def prepare_one(name, tol=TOL_DEFAULT, force=False, decontam=DECONTAM_DEFAULT,
                reach=EDGE_REACH):
    src = os.path.join(SRC_DIR, name + ".png")
    fallback = False
    if not os.path.isfile(src):
        # ★ 缺原圖不再整批中斷（批量跑 22 縣市時一張缺圖不該害死其它），
        #   改用引擎既有的灰階剪影佔位（assets/share/low_pct.png）染色，
        #   規矩與 video 專案的「無照片卡貼剪影」一致。manifest 會標 fallback: true。
        if not os.path.isfile(FALLBACK_SRC):
            print("  [miss] %-8s 無原圖、也沒有剪影素材 → 該卡保持黨色" % name)
            return None, None
        src = FALLBACK_SRC
        fallback = True
        print("  [fall] %-8s 無原圖 → 用剪影佔位（染色 %s／alpha %.2f）"
              % (name, FALLBACK_TINT, FALLBACK_ALPHA))
    dst = os.path.join(OUT_DIR, name + ".png")
    if os.path.exists(dst) and not force and not fallback:
        print("  [skip] %s（已存在，--force 可重摳）" % name)
        return None, None

    im = Image.open(src)
    im.load()
    alpha = np.array(im.convert("RGBA").getchannel("A"))
    if fallback:
        # low_pct.png 是「白底、不透明」的剪影（實測 alpha 全 255）——直接染色會把
        # 整張白底一起染成灰板，卡片看起來就是一塊空灰紙。先白鍵控把白底摳掉，
        # 只剩人形，再染色。
        sil, _ = white_key(im, 24) if alpha.min() >= 250 else (im.convert("RGBA"), None)
        cut = tint_silhouette(sil)
        stat = dict(tol=None, mode="fallback", bg=[], bg_pct=0.0, collar_kept=[])
    elif alpha.min() < 250:                   # 已經是去背圖 → 沿用它的 alpha
        cut, stat = im.convert("RGBA"), dict(tol=None, mode="already-cut",
                                             bg=[], bg_pct=round(
                                                 float((alpha < 8).mean()) * 100, 2),
                                             collar_kept=[])
    else:
        cut, stat = white_key(im, tol, protect=COLLAR_BAND.get(name))
        stat["protect"] = COLLAR_BAND.get(name) or []
        stat["mode"] = "white-key"
        if stat["bg_pct"] < 5.0:
            print("  [warn] %-8s 白鍵控只摳掉 %.1f%% —— 底色可能不是白底，請人工檢查"
                  % (name, stat["bg_pct"]))

    cut = soften_edge(cut, reach)
    if decontam:
        cut = decontaminate(cut, decontam)
    cut = trim_alpha(cut)
    info = head_info(cut)
    os.makedirs(OUT_DIR, exist_ok=True)
    cut.save(dst, "PNG", optimize=True)

    stat.update(name=name, size=list(cut.size), decontam=decontam, fallback=fallback,
                head_pct=round(info["head_w"] / cut.width * 100, 1), head=info)
    print("  [cut] %-6s %4dx%-4d  底色%s tol=%s  背景%.1f%%  衣領保留%s  頭寬 %d%%  壓邊%dpx/換色%dpx"
          % (name, cut.width, cut.height, stat["bg"], stat["tol"], stat["bg_pct"],
             stat["collar_kept"] or "-", stat["head_pct"], reach, decontam))
    return dst, stat


def all_board_ids():
    """22 縣市（排除全國看板與 -nomap 變體）的看板 id。"""
    out = []
    for d in sorted(os.listdir(BOARDS_DIR)):
        if d.endswith("-nomap") or d == NATIONAL_BOARD:
            continue
        if os.path.isfile(os.path.join(BOARDS_DIR, d, "board.js")):
            out.append(d)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="候選人照片去背（白鍵控＋衣領檢查）")
    ap.add_argument("county", nargs="*",
                    help="縣市名／看板 id（可給多個）；省略＝全部 22 縣市")
    ap.add_argument("--names", nargs="*", help="直接指定姓名")
    ap.add_argument("--tol", type=int, default=TOL_DEFAULT,
                    help="底色容差（預設 %d；太大會吃掉近白的襯衫）" % TOL_DEFAULT)
    ap.add_argument("--decontam", type=int, default=DECONTAM_DEFAULT,
                    help="輪廓換色半徑 px（預設 %d；0 = 不做）" % DECONTAM_DEFAULT)
    ap.add_argument("--reach", type=int, default=EDGE_REACH,
                    help="輪廓壓 alpha 的帶寬 px（預設 %d）" % EDGE_REACH)
    ap.add_argument("--kind", choices=("candidate", "incumbent"), default="candidate",
                    help="candidate＝候選人（主卡）；incumbent＝頁眉現任首長照片"
                         "（來源 candidate/incumbent/，輸出 photo_cut/incumbent/）")
    ap.add_argument("--force", action="store_true", help="已存在的成品也重摳")
    args = ap.parse_args(argv)

    global SRC_DIR, OUT_DIR
    if args.kind == "incumbent":
        SRC_DIR = os.path.join(SRC_DIR, "incumbent")
        OUT_DIR = os.path.join(OUT_DIR, "incumbent")

    if args.names:
        names, seq = args.names, None
    elif args.kind == "incumbent":
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import county_map as CM
        names = sorted({v[0] for v in CM.INCUMBENTS.values()})
        seq = None
    else:
        ids = [find_board_id(c) for c in args.county] if args.county else all_board_ids()
        names, seq = [], []
        for bid in ids:
            meta = load_board(bid).get("meta", {})
            county = meta.get("county", bid)
            for i, n in enumerate(ranked_names(bid)):
                # 前 2 名（主卡）一定要有圖：缺原圖就產剪影佔位；
                # 第 3 名以後（第 3 名高卡＋小卡帶）只在有原圖時去背。
                if i < 2 or has_source(n):
                    names.append(n)
                    seq.append((county, n))

    print("去背目標：%d 位" % len(names))
    manifest_path = os.path.join(OUT_DIR, "manifest.json")
    manifest = {}
    if os.path.exists(manifest_path):
        with open(manifest_path, encoding="utf-8") as f:
            manifest = json.load(f)

    if seq:                                   # 多縣市：先印縣市名再印該縣的兩位
        cur = None
        for county, name in seq:
            if county != cur:
                cur = county
                print("── %s" % county)
            _, stat = prepare_one(name, args.tol, args.force, args.decontam, args.reach)
            if stat:
                manifest[name] = stat
    else:
        for name in names:
            _, stat = prepare_one(name, args.tol, args.force, args.decontam, args.reach)
            if stat:
                manifest[name] = stat

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    print("→ %s（manifest %d 位）" % (OUT_DIR, len(manifest)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
