# -*- coding: utf-8 -*-
"""
prepare_photos.py — 各屆（2008–2024）候選人照片前置處理

★ 2026-11-30 改版（根據 video1948-2004 的改造經驗移植）：
  去背從「單一近白閾值 + rembg 輔助」改成**確定性三道閘門**：
    純白閘門 → 連通域分類（面積/碰邊）→ 近白連通生長 → 收邊 → 去污染；
  裁切從「框寬 × 自然高」改成 **cover 裁到貼板盒子**（頭頂錨定、不切頭），
  貼板端再套「卡片自己的圓角遮罩」（見 render_board_photo.py）。

一、去背規則（白鍵控 v3）
  1. 底色只取**上方兩角**中位數（下角常是西裝，四角取樣會把底色判成深色）；
  2. 白底候選只認 min ≥ 255−PW_TOL 的純白（白襯衫 247–254 進不來）；
     非白底走「與底色差 ≤ tol」的差異鍵控（占位圖灰底 #e6e6e6）；
  3. 連通域面積 ≥ max(400, 4%×全圖) 才可能是背景：小白點/1px 白線保留；
     碰上/左/右緣 ⇒ 背景；**只碰下緣 ⇒ 衣領/衣物，保留**；
  4. 近白連通生長：以背景為種子，在 min ≥ 255−tol 的近白區洪水填充，
     掃描漸層、羽化邊一次吃乾淨，白襯衫被深色西裝隔開則吃不到；
  5. **人物帶白區救援（2026-12-01 新增）**：背景認定只限「一開始那片連通
     白區」，但白襯衫可能與它同色又直接相連（領口敞開）⇒ 整片被連坐摳掉。
     用非白像素（西裝/皮膚/頭髮）逐行定出人物橫向範圍，帶內且距主體
     ≤ BODY_PROX px 的白區一律救回為衣物；soften_edge 亦跳過這些像素。
     非白底（灰底占位圖）不啟動此救援。
  6. soften_edge：離背景 3px 內的輪廓按亮度壓 alpha（min≥248→0、
     min≤150→不動），收掉「貼紙白邊」但不削髮絲；
  7. decontaminate：輪廓最外 1–2px 換成最近內部色，不讓半透明邊發灰；
  8. trim_alpha：裁掉四周全透明邊。

  白襯衫直接貼白背景、又剛好在輪廓上開口時，用 item 的 "collar_band": [y0,y1]
  （原圖像素）或本檔 COLLAR_BAND 指定保護帶，帶內左右被前景夾住的近白遊程
  釘成前景。報告實測本批照片不需要，故 COLLAR_BAND 預設為空。

  rembg u2netp 由「內建必備」降為**選用**（--rembg）：舊版靠它兜底衣領，
  是因為 tol=24 會把白襯衫整片誤摳；v3 的純白閘門已從源頭避免。本機若沒裝
  rembg，預設流程完全不受影響。--no-rembg / --rembg-t / rembg_pad 保留相容。

二、裁切規則
  成品尺寸 = slot_geom()["box"] 的整數像素（大卡約 98×130、小卡約 88×118，
  設計 px）。cover：短邊貼滿、長邊裁掉；頭頂釘在盒頂 2% 處往下裁身體；
  頭寬不足盒寬 80% 時自動放大。縮放用預乘 alpha 的 LANCZOS，避免亮環。

三、來源與成品
  candidate/<year>/<檔名>.png（無黨籍用灰色人形占位圖）
    → final/photos/<year>/<年>_<slot>_<黨>_<名>.png + manifest.json
  本腳本不修改任何既有照片或 dist/ 成品。

用法：
    python prepare_photos.py                       # 2024，五屆之一
    python prepare_photos.py --force --debug-cut   # 重做並另存未裁切圖
    python prepare_photos.py --tol 12              # 放寬近白生長容差
    python prepare_photos.py --decontam 0          # 關掉邊緣換色
    python prepare_photos.py --year 2016 --rembg   # 選用：開 rembg 衣領還原
"""
import os
import sys
import json
import argparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layout_board as L  # noqa: E402

SRC_ROOT = os.path.abspath(os.path.join(HERE, "..", "candidate"))
OUT_ROOT = os.path.join(HERE, "final", "photos")
# 無黨籍占位圖（2026-11-24 使用者改指定 Video 素材庫那一份）：
#   D:/Windows/TaiwanElection/Video/assets/candidate/得票率过低.png
# 不存在時退回本專案 candidate/得票率过低.png（舊的一份）。
PLACEHOLDER_SRC = os.path.abspath(os.path.join(
    HERE, "..", "..", "..", "Video", "assets", "candidate", "得票率过低.png"))
if not os.path.exists(PLACEHOLDER_SRC):
    PLACEHOLDER_SRC = os.path.abspath(os.path.join(SRC_ROOT, "得票率过低.png"))
# 占位圖原色 #bebebe 貼在無黨籍卡（底色 #a6a6a6）上幾乎看不見，故改染成卡片
# 的深色 tone（render_board.PAL["ind"]["deep"] = 96,102,110）並稍降不透明度，
# 讀起來像「沒有人物」的剪影而非真人照。
PLACEHOLDER_RGB = (96, 102, 110)
PLACEHOLDER_ALPHA = 0.85

# ---------------------------------------------------------------- 去背參數
HEAD_MIN_RATIO = 0.80    # 頭部最大寬度至少佔盒子寬 4/5（沿用舊版）
HEAD_TOP_PAD = 0.020     # cover 時頭頂距盒頂的留白（× 盒高）
TOL_DEFAULT = 8          # 近白生長容差：min ≥ 255−tol（舊版 24 ≈ min≥231 會吃白襯衫）
PW_TOL = 2               # 純白判定：min ≥ 255−PW_TOL 才算背景候選
BG_PATCH = 12            # 底色取樣方塊邊長
BG_MIN_AREA_FRAC = 0.04  # 背景連通域面積下限（佔全圖比例）
BG_MIN_AREA_ABS = 400    # 背景連通域絕對面積下限（擋邊緣小白點）
EDGE_REACH = 3           # soften_edge 帶寬
DECONTAM_DEFAULT = 2     # decontaminate 半徑（0 = 不做）
SOFT_CUT, SOFT_FLOOR = 248, 150
# 「人物帶白區救援」（2026-12-01）：純白背景與白襯衫可能同屬一個連通域
# （領口敞開時兩者直接相連），整塊會被判背景。用非白像素（西裝/皮膚/頭髮）
# 逐行定出人物的橫向範圍，帶內且靠近主體的白區視為衣物，不能當背景摳掉。
BODY_WHITE_THRESH = 240  # 非白（衣物/皮膚）判定：min(RGB) < 此值
BODY_MIN_COMP = 0.01     # 主體連通域最小面積（佔全圖比例）
BODY_ROW_MIN = 0.02      # 某行要有足夠主體像素才畫「人物帶」
BODY_PROX = 30           # 救援白區距離主體的最大距離（px，原圖尺寸）；
                         # 10px 只救得到領口邊緣，三角形襯衫中心要 ≈30px
REMBG_T_DEFAULT = 128    # 選用 rembg 還原門檻
REMBG_PAD_RATIO = 0.25   # 選用 rembg 加邊補救比例
REMBG_PAD_T = 96

# ------------------------------------------------- 個別照片的「衣領保護帶」
# 格式：{姓名: (y0, y1)}（**原圖**像素，y1 不含）；item 的 collar_band 優先。
COLLAR_BAND = {}

# 各屆左欄四張區域政黨卡中，有主席照片的才入表（slot ↔ candidate/<year>/ 檔名）：
#   2008 left1 KMT 吳伯雄 / left2 DPP 陳水扁 / left3 NSU 林炳坤 / left4 無黨籍
#   2012 left1 KMT 馬英九 / left2 DPP 蔡英文 / left3 無黨籍 / left4 NSU 林炳坤
#   2016 left1 DPP 蔡英文 / left2 KMT 朱立倫 / left3 NPP 黃國昌 / left4 無黨籍
#   2020 left1 DPP 卓榮泰 / left2 KMT 吳敦義 / left3 無黨籍 / left4 TSP 陳奕齊
#   2024 left1 KMT 朱立倫 / left2 DPP 賴清德 / left3 無黨籍 / left4 TPP 柯文哲
PHOTOS = {
    2008: [
        dict(slot="left1", src="吳伯雄.png", name="吳伯雄", party="KMT", seats=57),
        dict(slot="left2", src="陳水扁.png", name="陳水扁", party="DPP", seats=13),
        dict(slot="left3", src="林炳坤.png", name="林炳坤", party="NSU", seats=2),
        dict(slot="left4", src=PLACEHOLDER_SRC, name="無黨籍", party="IND", seats=1,
             placeholder=True),
    ],
    2012: [
        dict(slot="left1", src="馬英九.png", name="馬英九", party="KMT", seats=44),
        dict(slot="left2", src="蔡英文.png", name="蔡英文", party="DPP", seats=27),
        dict(slot="left3", src=PLACEHOLDER_SRC, name="無黨籍", party="IND", seats=1,
             placeholder=True),
        dict(slot="left4", src="林炳坤.png", name="林炳坤", party="NSU", seats=1),
    ],
    2016: [
        dict(slot="left1", src="蔡英文.png", name="蔡英文", party="DPP", seats=49),
        dict(slot="left2", src="朱立倫.png", name="朱立倫", party="KMT", seats=20,
             rembg_pad=True),
        dict(slot="left3", src="黃國昌.png", name="黃國昌", party="NPP", seats=3),
        dict(slot="left4", src=PLACEHOLDER_SRC, name="無黨籍", party="IND", seats=1,
             placeholder=True),
    ],
    2020: [
        dict(slot="left1", src="卓榮泰.png", name="卓榮泰", party="DPP", seats=47),
        dict(slot="left2", src="吳敦義.png", name="吳敦義", party="KMT", seats=22),
        dict(slot="left3", src=PLACEHOLDER_SRC, name="無黨籍", party="IND", seats=3,
             placeholder=True),
        dict(slot="left4", src="陳奕齊.png", name="陳奕齊", party="TSP", seats=1),
    ],
    2024: [
        dict(slot="left1", src="朱立倫.png", name="朱立倫", party="KMT", seats=37,
             rembg_pad=True),
        dict(slot="left2", src="賴清德.png", name="賴清德", party="DPP", seats=36),
        dict(slot="left3", src=PLACEHOLDER_SRC, name="無黨籍", party="IND", seats=0,
             placeholder=True),
        dict(slot="left4", src="柯文哲.png", name="柯文哲", party="TPP", seats=0),
    ],
}


def out_name(item, year):
    return "%d_%s_%s_%s.png" % (year, item["slot"], item["party"], item["name"])


def source_path(item, year):
    """來源照片路徑：一般主席照在 candidate/<year>/；占位圖在 candidate/ 根目錄。"""
    if item.get("placeholder"):
        return os.path.join(SRC_ROOT, item["src"])
    return os.path.join(SRC_ROOT, str(year), item["src"])


def slot_geom(item):
    """貼板位置與尺寸（設計座標）。

    ★ 2026-11-30：新增 `box` 與 `radius`。
      box = (卡片左緣, 照片框上緣, 照片框寬, 卡片下緣+1 − 照片框上緣)，整數 px；
      照片成品**恰好等於 box**，貼板端原點貼上 + 卡片圓角遮罩即可，
      不再出現方角蓋住卡片左下圓弧、或高度溢出/留黨色邊條的問題。
    """
    el = L.by_key(item["slot"])
    x, y, w, h = el["rect"]
    c = L.CARD
    g = L.party_geom(w, h, len(str(item["seats"])),
                     em_scale=c["em_scale_left"],
                     photo_w_scale=c["photo_w_scale_left"],
                     em_vcenter=True)
    if not g["photo"]:
        raise RuntimeError("%s 沒有照片框" % item["slot"])
    px, py, pw, ph = g["photo"]
    box_y = y + py
    box_h = y + h + 1 - box_y
    return dict(x=x, bottom=y + h + 1, w=pw,
                frame_x=x + px, frame_y=y + py,
                frame_w=pw, frame_h=ph,
                box=(int(round(x)), int(round(box_y)),
                     int(round(pw)), int(round(box_h))),
                radius=el.get("radius", 18),
                card_x=x, card_y=y, card_w=w, card_h=h)


# ---------------------------------------------------------------- 去背
def bg_color(arr, patch=BG_PATCH):
    """取**上方兩角**小方塊的中位數當底色。下角常是西裝，不能四角取樣。"""
    import numpy as np

    h, w = arr.shape[:2]
    p = max(2, min(patch, h // 4, w // 4))
    corners = np.concatenate([
        arr[:p, :p].reshape(-1, 3), arr[:p, -p:].reshape(-1, 3),
    ])
    return np.median(corners, axis=0)


def protect_collar_runs(near, band):
    """帶內「左右都被前景夾住」的近白遊程釘成前景（就地改 near）。"""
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
            if s > 0 and e < w - 1:
                row[s:e + 1] = 0
                n_px += e - s + 1
    return n_px


def tl_floor(tol):
    """非白底時的核心容差：底色有雜訊，核心收緊一點交給生長區補。"""
    return max(6, min(tol, 12))


def body_white_rescue(arr, bgmask, thresh=BODY_WHITE_THRESH,
                      min_comp=BODY_MIN_COMP, row_min=BODY_ROW_MIN,
                      prox=BODY_PROX):
    """把「人物帶內」被誤判為背景的白襯衫救回來。

    ★ 為什麼需要（2026-12-01 使用者回報）：白鍵控的背景認定只看**一開始那片
      連通白區**。當襯衫與背景直接相連（領口敞開）時，兩者是**同一個**純白
      連通域，碰上/左/右緣 ⇒ 整片連襯衫一起被摳掉（實測 2024 賴清德左側
      襯衫消失，只剩領口一圈白邊）。白襯衫不是背景，是人物的一部分。

    做法：不看顏色看「形狀」——
      1. 非白像素（min(RGB) < thresh：西裝、皮膚、頭髮、領帶）當主體錨點，
         只留上面積足夠大的連通域（擋掉背景雜訊）；
      2. 逐行取主體最左/最右端，中間整段視為「人物帶」；
      3. 帶內、距離主體 ≤ prox px、且被判為背景的近白像素 ⇒ 還原為前景。
    這樣背景（人物帶之外）仍照摳，領口內的白襯衫不會再被吃掉。

    回傳 (救援遮罩 bool, 救援像素數)。
    """
    import numpy as np
    import cv2
    from scipy import ndimage

    mn = arr.min(axis=2)
    h, w = mn.shape
    strong = (mn < thresh).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(strong, connectivity=8)
    keep_ids = [cid for cid in range(1, n)
                if stats[cid, 4] >= max(50, int(min_comp * h * w))]
    body = np.isin(lab, keep_ids) if keep_ids else np.zeros((h, w), bool)
    if not body.any():
        return np.zeros((h, w), bool), 0

    band = np.zeros((h, w), bool)
    min_row = max(2, int(row_min * w))
    for y in range(h):
        xs = np.where(body[y])[0]
        if xs.size >= min_row:
            band[y, xs.min(): xs.max() + 1] = True
    near = ndimage.binary_dilation(body, iterations=prox)
    rescue = bgmask & band & near & (mn >= thresh)
    return rescue, int(rescue.sum())


def white_key(im, tol=TOL_DEFAULT, protect=None, pw_tol=PW_TOL,
              session=None, rembg_t=REMBG_T_DEFAULT):
    """白鍵控 v3：純白閘門 + 連通域分類 + 近白連通生長。

    session 非 None 時才做選用 rembg 還原（白鍵控判背景但模型認為是前景 ⇒ 保留）。
    回傳 (RGBA, stat)。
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
        core = (mn >= 255 - pw_tol).astype(np.uint8)
        grow = (mn >= 255 - tol)
    else:
        diff = np.abs(arr.astype(np.int16)
                      - bg.reshape(1, 1, 3).astype(np.int16)).max(axis=2)
        core = (diff <= tl_floor(tol)).astype(np.uint8)
        grow = (diff <= tol)

    protect_px = 0
    if protect:
        protect_px = protect_collar_runs(grow, protect)
        protect_collar_runs(core, protect)

    area_min = (max(BG_MIN_AREA_ABS, int(BG_MIN_AREA_FRAC * h * w)) if white_bg else 0)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(core, connectivity=8)
    bg_ids, kept_bottom = [], []
    for cid in range(1, n):
        left, top, cw, chh, area = (int(stats[cid, 0]), int(stats[cid, 1]),
                                    int(stats[cid, 2]), int(stats[cid, 3]),
                                    int(stats[cid, 4]))
        if area < area_min:
            continue
        if top == 0 or left == 0 or left + cw >= w:
            bg_ids.append(cid)
        elif top + chh >= h:
            kept_bottom.append(area)

    bgmask = (np.isin(lab, np.array(bg_ids, dtype=lab.dtype)) if bg_ids
              else np.zeros(core.shape, bool))

    # 選用 rembg：把被誤摳的衣領還原（在生長之前，避免生長又吃掉）
    restored_px = 0
    if session is not None and bg_ids:
        from rembg import remove
        ra = np.array(remove(im, session=session).getchannel("A"))
        restored = bgmask & (ra >= rembg_t)
        restored_px = int(restored.sum())
        if restored_px:
            print("[key] rembg 輔助還原 %dpx（衣領/衣物）" % restored_px)
            bgmask = bgmask & ~restored

    grow_px = 0
    if bg_ids and grow.any():
        gn, glab = cv2.connectedComponents(grow.astype(np.uint8), connectivity=8)
        seeds = np.unique(glab[bgmask & grow])
        seeds = seeds[seeds > 0]
        if seeds.size:
            grown = np.isin(glab, seeds)
            grow_px = int((grown & ~bgmask).sum())
            bgmask |= grown

    # 最後一道：人物帶內的白襯衫不能被「一開始那片連通白區」連坐摳掉。
    # 必須放在生長之後，否則救回的白區又會被生長重新吃掉。
    # 非白底（灰底占位圖）沒有「白襯衫與白底混在一起」的問題，不啟動救援。
    rescue, rescue_px = (body_white_rescue(arr, bgmask) if white_bg
                         else (np.zeros((h, w), bool), 0))
    if rescue_px:
        bgmask = bgmask & ~rescue

    alpha = np.where(bgmask, 0, 255).astype("uint8")
    soft = np.array(Image.fromarray(alpha, "L").filter(ImageFilter.GaussianBlur(1.0)))
    alpha = np.where(bgmask, 0, soft)

    out = im.convert("RGBA").copy()
    out.putalpha(Image.fromarray(alpha, "L"))
    stat = dict(mode="white-key" if white_bg else "diff-key",
                tol=tol, pw_tol=pw_tol, bg=[int(v) for v in bg],
                bg_pct=round(float(bgmask.mean()) * 100, 2),
                bg_area_min=area_min, bg_components=len(bg_ids),
                grow_px=grow_px, restored_px=restored_px,
                body_white_px=rescue_px,
                # 私有的 bool 陣列：交給 soften_edge 跳過收邊，不進 manifest
                _rescue_mask=rescue,
                protect_px=protect_px, collar_kept=kept_bottom)
    if alpha.mean() < 5.0:
        print("[warn] 去背後近乎全透明（mean alpha %.1f），請確認來源照片" % alpha.mean())
    return out, stat


def soften_edge(im, reach=EDGE_REACH, cut=SOFT_CUT, floor=SOFT_FLOOR, protect=None):
    """貼近背景的輪廓按亮度壓 alpha，收掉白邊；不變形、不削髮絲。

    protect：救援回來的白襯衫遮罩。這些像素顏色本來就是近白，若不跳過，
    收邊會把它們壓回透明（等於白救一場）。
    """
    import numpy as np
    from scipy import ndimage
    from PIL import Image

    arr = np.array(im)
    alpha = arr[:, :, 3].astype(np.float32)
    fg = alpha > 0
    bg = alpha < 16
    band = fg & ndimage.binary_dilation(bg, iterations=reach)
    if protect is not None:
        # 保护带内的救援像素照常参与「背景膨胀」，但不压自己的 alpha
        band = band & ~protect
    m = arr[:, :, :3].min(axis=2).astype(np.float32)
    f = np.clip((cut - m) / float(cut - floor), 0.0, 1.0)
    hit = band & (f < 1.0)
    alpha[band] *= f[band]
    arr[:, :, 3] = np.clip(alpha, 0, 255).astype("uint8")
    return Image.fromarray(arr, "RGBA"), int(hit.sum())


def decontaminate(im, radius=DECONTAM_DEFAULT):
    """輪廓最外 radius px 換成最近內部色（alpha 不動），避免半透明邊發灰。"""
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
    """裁掉四周全透明的邊（留 pad px 給羽化邊）。"""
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
    """墨跡上緣起 ratio 高度內的最大水平跨度（頭寬）與頭部中心。"""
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
    """把單色剪影的 RGB 統一成前景中位色（alpha 不動），殺掉降採樣亮邊。"""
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
    """預乘 alpha 的縮放：避免「顏色還是白、alpha 已很低」的像素混出亮環。"""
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
    """把去背圖 cover 裁成恰好 box_w×box_h：不變形、不切頭。"""
    import numpy as np
    from PIL import Image

    cw, ch = cut.size
    s = max(box_w / float(cw), box_h / float(ch))
    hd = head_info(cut) if not center else dict(head_w=0, head_cx=cw // 2,
                                                ink_top=0, ink_h=ch)
    if not center and hd["head_w"] > 0:
        s = max(s, min_ratio * box_w / float(hd["head_w"]))
    sw, sh = max(box_w, int(round(cw * s))), max(box_h, int(round(ch * s)))
    big = resize_rgba(cut, (sw, sh))

    if center:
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


def tint_placeholder(cut, rgb=PLACEHOLDER_RGB, alpha=PLACEHOLDER_ALPHA):
    """把占位圖的灰色人形染成指定色（保留 alpha）。"""
    from PIL import Image
    import numpy as np

    a = np.array(cut.getchannel("A")).astype("float32") * alpha
    out = Image.new("RGBA", cut.size, tuple(rgb) + (0,))
    out.putalpha(Image.fromarray(a.clip(0, 255).astype("uint8"), "L"))
    return out


def pad_assist(im, cut, session, ratio=REMBG_PAD_RATIO, th=REMBG_PAD_T):
    """選用 rembg 的「白襯衫＋白底」加邊補救（兩張 alpha 取並集）。"""
    from rembg import remove
    from PIL import Image, ImageFilter
    import numpy as np

    w, h = im.size
    pad = int(max(w, h) * ratio)
    canvas = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (255, 255, 255, 255))
    canvas.paste(im, (pad, pad), im)
    a2 = np.array(remove(canvas, session=session)
                  .crop((pad, pad, pad + w, pad + h)).getchannel("A"))
    a1 = np.array(cut.getchannel("A"))
    fg = np.maximum(a1, a2) >= th
    alpha = (fg * 255).astype("uint8")
    soft = np.array(Image.fromarray(alpha, "L").filter(ImageFilter.GaussianBlur(1.0)))
    alpha = np.where(fg, soft, 0).astype("uint8")
    out = im.convert("RGBA").copy()
    out.putalpha(Image.fromarray(alpha, "L"))
    print("[pad] 加邊 rembg 併集：前景 %.1f%%（原 %.1f%%）"
          % (fg.mean() * 100, (a1 >= th).mean() * 100))
    return out


# ---------------------------------------------------------------- 主流程
def prepare_one(item, year, force, tol=TOL_DEFAULT, decontam=DECONTAM_DEFAULT,
                reach=EDGE_REACH, debug_cut=False, session=None,
                rembg_t=REMBG_T_DEFAULT, pw_tol=PW_TOL):
    from PIL import Image

    ph = bool(item.get("placeholder"))
    src = source_path(item, year)
    if not os.path.exists(src):
        raise FileNotFoundError(src)
    dst_dir = os.path.join(OUT_ROOT, str(year))
    dst = os.path.join(dst_dir, out_name(item, year))
    if os.path.exists(dst) and not force:
        return dict(slot=item["slot"], src=item["src"], out=os.path.basename(dst),
                    status="skip", size=Image.open(dst).size)

    g = slot_geom(item)
    box_x, box_y, box_w, box_h = g["box"]
    im = Image.open(src).convert("RGBA")
    ow, oh = im.size

    if ph:
        # 占位圖是單色灰人形：走非白底差異鍵控，不開 rembg；染成卡片深色 tone。
        cut, stat = white_key(im, tol, pw_tol=pw_tol)
        cut = tint_placeholder(flatten_flat_shape(cut))
    else:
        protect = item.get("collar_band") or COLLAR_BAND.get(item.get("name"))
        cut, stat = white_key(im, tol, protect=protect, pw_tol=pw_tol,
                              session=session, rembg_t=rembg_t)
        stat["protect"] = list(protect) if protect else []
        if item.get("rembg_pad") and session is not None:
            cut = pad_assist(im, cut, session)

    # 救援遮罩是 white_key 的私有資料（bool 陣列），不能進 manifest.json。
    rescue_mask = stat.pop("_rescue_mask", None)
    cut, soft_px = soften_edge(cut, reach, protect=rescue_mask)
    cut = trim_alpha(cut)
    out, info = fit_to_box(cut, box_w, box_h, center=ph)

    # 去污染在**成品尺寸**做：白邊/亮環本來就是貼板尺寸上 1–2px 的東西。
    decon_r = decontam if box_w >= 90 else max(1, decontam - 1)
    out, decon_px = decontaminate(out, decon_r)

    os.makedirs(dst_dir, exist_ok=True)
    out.save(dst)
    if debug_cut:
        cut.save(dst.replace(".png", "_cut.png"))

    stat.update(name=item.get("name"), party=item.get("party"),
                placeholder=ph,
                source_size=[ow, oh], cut_size=list(cut.size),
                output_size=list(out.size),
                soften_px=soft_px, decontam_px=decon_px,
                decontam_r=decon_r,
                box=[box_x, box_y, box_w, box_h],
                radius=g["radius"], fit=info, tol=tol,
                decontam=decontam, reach=reach)
    return dict(slot=item["slot"], src=item["src"],
                out=os.path.basename(dst), status="done", **stat)


def main():
    ap = argparse.ArgumentParser(
        description="候選人照片去背（純白閘門＋連通域分類）＋cover 裁切（2008–2024）")
    ap.add_argument("--year", type=int, default=2024)
    ap.add_argument("--tol", type=int, default=TOL_DEFAULT,
                    help="近白生長容差：min ≥ 255−tol（預設 %d）" % TOL_DEFAULT)
    ap.add_argument("--pw-tol", type=int, default=PW_TOL,
                    help="純白候選容差（預設 %d）" % PW_TOL)
    ap.add_argument("--decontam", type=int, default=DECONTAM_DEFAULT,
                    help="輪廓換色半徑 px（0=不做，預設 %d）" % DECONTAM_DEFAULT)
    ap.add_argument("--reach", type=int, default=EDGE_REACH,
                    help="輪廓壓 alpha 帶寬 px（預設 %d）" % EDGE_REACH)
    ap.add_argument("--debug-cut", action="store_true", help="另存未裁切的去背圖")
    ap.add_argument("--force", action="store_true", help="已存在的成品也重做")
    ap.add_argument("--rembg", action="store_true",
                    help="選用：開 rembg u2netp 還原衣領（需安裝 rembg；預設關閉）")
    ap.add_argument("--no-rembg", action="store_true",
                    help="[相容保留] 新版預設即不使用 rembg")
    ap.add_argument("--rembg-t", type=int, default=REMBG_T_DEFAULT,
                    help="[選用] rembg 還原門檻（預設 %d）" % REMBG_T_DEFAULT)
    ap.add_argument("--height-mode", choices=("auto", "keep"), default="auto",
                    help="[已停用] 新版一律 cover 裁到貼板盒子")
    a = ap.parse_args()
    if a.year not in PHOTOS:
        raise SystemExit("尚無 %s 年的照片對照表，可用：%s" % (a.year, list(PHOTOS)))
    if a.height_mode != "auto":
        print("[note] --height-mode 已停用：照片一律 cover 裁切到貼板盒子")

    session = None
    if a.rembg:
        try:
            from rembg import new_session
            session = new_session("u2netp")
        except ImportError:
            raise SystemExit("未安裝 rembg；新版 v3 去背不需要它，去掉 --rembg 即可。")

    rows = []
    for item in PHOTOS[a.year]:
        row = prepare_one(item, a.year, a.force, a.tol, a.decontam,
                          a.reach, a.debug_cut, session, a.rembg_t, a.pw_tol)
        rows.append(row)
        fit = row.get("fit") or {}
        print("[photo] %-6s %-6s %-6s %s→%s 背景%.1f%%(生長%d) 收邊%d 換色%d 頭%.0f%%→%.0f%%%s"
              % (row["slot"], row.get("status"), item["name"],
                 row.get("source_size", row.get("size")), row.get("output_size"),
                 row.get("bg_pct", 0), row.get("grow_px", 0),
                 row.get("soften_px", 0), row.get("decontam_px", 0),
                 100 * (fit.get("head_ratio_before") or 0),
                 100 * (fit.get("head_ratio_after") or 0),
                 " (占位剪影)" if item.get("placeholder") else ""))

    manifest = dict(year=a.year, tol=a.tol, pw_tol=a.pw_tol,
                    decontam=a.decontam, reach=a.reach,
                    algo="white-key v3 (pure-white gate + CC classify + near-white flood)"
                         " + cover crop + card radius mask",
                    rembg=bool(session),
                    source_root=os.path.relpath(SRC_ROOT, HERE), items=rows)
    path = os.path.join(OUT_ROOT, str(a.year), "manifest.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print("manifest:", path)


if __name__ == "__main__":
    main()
