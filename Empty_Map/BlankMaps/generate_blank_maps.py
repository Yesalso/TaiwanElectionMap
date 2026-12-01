# -*- coding: utf-8 -*-
"""
generate_blank_maps.py — 空白縣市／鄉鎮／立法委員選區地圖（灰底＋海岸線＋加粗白線）

★ 線條加粗（2026-11-23 調整；2026-11-25 新增例外）
    · 縣市界（黑線）          → 6px 白線（維持不變）
    · 鄉鎮／立委選區界（原白線）→ 3px 白線（原 5px，縮細）
    · 例外：22 縣市版鄉鎮圖（township22，來源 Colorful2.png）→ 2px 白線
      （使用者指定；由 WHITE_W_OVERRIDE 按工作 key 覆寫，不影響其他圖）
    · 移植自 LegislationYuan/1992-2024District/video/build_map_assets.py
      的 dilate() 積分圖膨脹 O(h·w)；灰階判定 grayish=(max-min)<=GRAY_T
      避免把彩色填色誤判成線。
    · 線條保持「完整連續」：不再用 near_land 之類的距離濾鏡剔除離岸黑線，
      否則一條連續的縣市界會被切成斷斷續續的點（2026-11-23 修正）。

★ 小島特別處理（使用者指定：邊界線跨過小島時，小島上的線要去掉）
    原圖西海岸外有若干小島嶼（面積 115～1424px，有彩色填色或原灰 #7F7F7F），
    旁邊正好有一條連續的縣市界黑線通過。黑線膨脹 6px 後會把這些小島「洗白」，
    看起來像小島消失。處理方式：
      · 用「真正的陸地表面」land_core = 彩色填色 + 原灰 + **白線**
        做**全解析度**連通元件標記；面積 <= SMALL_ISLAND_MAX 者視為小島。
        （關鍵一：不可用「非海」當陸地，否則海面上的黑線段會被當成小島，
          進而把連續線切除成虛線。
         關鍵二：**必須納入白線（鄉鎮／選區界）**。2026-11-23 修正：白線若不
          納入，會把本島的鄉鎮色塊切成大量小連通域（鄉鎮圖達 647 個、
          主島僅 279076px），台北市／台中市等小面積縣市色塊被整塊誤判為
          小島，其上的縣市界黑線被 `& ~small` 挖掉 → 「台北、台中縣市界
          整條消失」。納入白線後鄉鎮塊連成縣市級陸塊（主島 443817px），
          縣市界完整找回（鄉鎮圖 +10989px），且不多挖任何像素。
          黑線仍**不納入**，故跨海連續縣市界維持不中斷（使用者先前要求）。
         關鍵三：不可降採樣（如 4 倍），會把 115～1424px 小島誤連到台灣本島，
          導致小島沒被保護；這裡用逐列 run + union-find，全解析度仍很快。）
      · 黑／白線先照常加粗成連續白線，最後才 `& ~small`，
        只挖掉「白線壓在小島上」的那一小塊 → 小島維持原本的灰／填色，
        而線的主體保持連續（跨海面也照樣連續，不會變成虛線）。使用者已確認
        此做法：跨海縣市界維持連續白線，僅小島保護為灰色。
      · 線條本身若恰好有像素落在小島上，也一併剔除（回填小島原色）。

★ 標註修正（2026-11-23，使用者回饋「1200,2398 附近仍有侵占」）
    使用者在 blank_county.png 座標 (1207..1242, 2398..2418) 標黑 16px，
    要求把標註處的白線去掉、回復原本底色：
      · 源圖為彩色填色（陸地）→ 回復灰色 #7F7F7F
      · 源圖為海域 #323232    → 回復透明（空白）
      · 海岸線 #0066CC        → 原樣保留藍色
    做法：在 lines 加粗完成後，把這些像素從白線遮罩挖掉（lines &= ~fix），
    合成時該處自然落回 land / sea / coast 的底色，不必個別指定顏色。
    座標由使用者兩張截圖（45×37 / 45×28）以藍色海岸線做 1:1 模板比對定位：
      截圖1 左上角 → (1201,2390)；截圖2 左上角 → (1202,2397)。

★ 填色／保留色邏輯沿用 Get_data/Convert.py 與 County/county_map_base.py
    · 彩色填色      → #7F7F7F 灰
    · #7F7F7F 原圖色 → 保留（大陸海岸、小圖外框、部分小島）
    · #0066CC 海岸線 → 保留（最後覆蓋，不被白線吞掉）
    · #323232 海域   → 透明
  合成順序：灰底 → 加粗白線（挖掉小島部分） → 海岸線最後覆蓋。

★ 來源底圖（全部 3203×4404，同一套幾何、無須重新投影或繪製）
    空白縣市   ← County/Colorful25.png（25 縣市版，make_25county_map.py 產出）
    空白縣市22 ← County/Colorful5.png（22 縣市版，make_22county_map.py 產出）
    空白鄉鎮   ← County/Colorful4.png（25 縣市版鄉鎮唯一色底圖）
    空白鄉鎮22 ← County/Colorful2.png（22 縣市版鄉鎮唯一色底圖）
    立委 2007  ← County/Legislative/Colorful73_2007.png
    立委 2010  ← County/Legislative/Colorful73_2010.png
    立委 2019  ← County/Legislative/Colorful73.png

執行：
    python generate_blank_maps.py
    python generate_blank_maps.py --only county township
    python generate_blank_maps.py --list
"""

import argparse
import os

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))          # D:/Windows/TaiwanElection
OUT_DIR = HERE

# ---------------------------------------------------------------- 線條參數
BLACK_T = 20          # 通道最大值 <= 20 視為黑線（縣市界）
WHITE_T = 240         # 通道最小值 >= 240 視為白線（鄉鎮／選區界）
GRAY_T = 6            # max-min <= 6 才視為灰階（排除彩色填色）
BLACK_W = 6           # 黑線 → 6px 白線（縣市界，維持）
WHITE_W = 3           # 原白線 → 3px 白線（鄉鎮／立委界，原 5px）
# 依工作 key 覆寫白線寬度：22 縣市版鄉鎮圖用 2px（其餘維持 3px）
WHITE_W_OVERRIDE = {"township22": 2}

# ---------------------------------------------------------------- 小島辨識
SMALL_ISLAND_MAX = 3000  # land_core 連通元件 <= 3000px 視為小島

# ---------------------------------------------------------------- 標註修正座標
# 使用者截圖標黑的 16px（blank_county.png 絕對座標，x,y）。
# 這些位置要把白線挖掉、回復原本底色（陸地→灰、海域→透明、海岸線→藍）。
# 兩張截圖的黑標點（已換算到全圖座標）：
#   圖1(45×37, 左上 1201,2390)：(1235,2398)(1236,2399)(1237,2399)(1238,2399)
#                               (1239,2399)(1236,2400)(1216,2411)
#   圖2(45×28, 左上 1202,2397)：(1235,2398)(1236,2399)(1237,2399)(1238,2399)
#                               (1239,2399)(1236,2400)(1217,2409)(1216,2411)
#                               (1209,2416)(1210,2416)(1208,2417)(1209,2417)
#                               (1240,2417)(1241,2417)(1242,2417)(1207,2418)
ANNOTATION_FIX_XY = [
    (1235, 2398), (1236, 2399), (1237, 2399), (1238, 2399),
    (1239, 2399), (1236, 2400), (1217, 2409), (1216, 2411),
    (1209, 2416), (1210, 2416), (1208, 2417), (1209, 2417),
    (1240, 2417), (1241, 2417), (1242, 2417), (1207, 2418),
]

# ---------------------------------------------------------------- 原圖保留色
COAST_BLUE = (0x00, 0x66, 0xCC)   # 海岸線（保留原藍色）
LAND_GRAY = (0x7F, 0x7F, 0x7F)    # 填灰（原圖此色＝大陸海岸／小圖外框，亦保留）
SEA_GRAY = (0x32, 0x32, 0x32)     # 海域 → 透明

# ---------------------------------------------------------------- 工作清單
JOBS = [
    ("county", os.path.join(ROOT, "County", "Colorful25.png"),
     "blank_county.png", "空白縣市地圖"),
    ("county22", os.path.join(ROOT, "County", "Colorful5.png"),
     "blank_county_22.png", "空白縣市地圖（22 縣市版）"),
    ("township", os.path.join(ROOT, "County", "Colorful4.png"),
     "blank_township.png", "空白鄉鎮地圖"),
    ("township22", os.path.join(ROOT, "County", "Colorful2.png"),
     "blank_township_22.png", "空白鄉鎮地圖（22 縣市版）"),
    ("leg2007", os.path.join(ROOT, "County", "Legislative", "Colorful73_2007.png"),
     "blank_legislative_2007.png", "空白立委選區圖（2007 畫法）"),
    ("leg2010", os.path.join(ROOT, "County", "Legislative", "Colorful73_2010.png"),
     "blank_legislative_2010.png", "空白立委選區圖（2010 畫法）"),
    ("leg2019", os.path.join(ROOT, "County", "Legislative", "Colorful73.png"),
     "blank_legislative_2019.png", "空白立委選區圖（2019 畫法）"),
]
JOB_KEYS = tuple(j[0] for j in JOBS)


def dilate(mask, size):
    """方形結構元素膨脹：把 1px 線加粗到 size px（積分圖，O(h·w)）。

    與 build_map_assets.py 的 dilate 一致：
      偶數 size → lo=-(n//2)+1, hi=n//2；奇數 size → lo=-(n//2), hi=n//2
    """
    h, w = mask.shape
    m = mask.astype(np.int32)
    ii = np.zeros((h + 1, w + 1), dtype=np.int32)
    ii[1:, 1:] = m.cumsum(0).cumsum(1)
    lo = -(size // 2) if size % 2 else -(size // 2) + 1
    hi = size // 2
    y0 = np.clip(np.arange(h) + lo, 0, h)
    y1 = np.clip(np.arange(h) + hi + 1, 0, h)
    x0 = np.clip(np.arange(w) + lo, 0, w)
    x1 = np.clip(np.arange(w) + hi + 1, 0, w)
    win = (ii[np.ix_(y1, x1)] - ii[np.ix_(y0, x1)]
           - ii[np.ix_(y1, x0)] + ii[np.ix_(y0, x0)])
    return win > 0


def find_small_islands(land_core, shape):
    """在全解析度「真正的陸地表面」上找小島（連通元件 <= SMALL_ISLAND_MAX）。

    land_core 含彩色填色 + 原灰 + 白線（鄉鎮／選區界），不含黑線、海岸線、
    海域。白線必須納入，否則本島鄉鎮色塊會被切碎誤判為小島，進而挖掉
    縣市界（2026-11-23 修正）。黑線不納入，海面上的黑線段就不會被誤判
    成小島，連續縣市界才能保持不中斷。

    ★ 必須用全解析度：降採樣（例如 4 倍）會把 115～1400px 的小島
      誤連到台灣本島，導致小島沒被保護、被 6px 白線洗白。
      這裡用「逐列 run + union-find」做 4-鄰域標記，O(像素) 且只需
      numpy + 純 Python，不倚賴 scipy / cv2。
    """
    h, w = shape
    parent = []

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    labels = np.zeros((h, w), dtype=np.int32)
    prev = []                      # 上一列 [(start, end, root), ...]
    next_id = 1
    parent.append(0)
    for y in range(h):
        row = land_core[y]
        d = np.diff(np.concatenate(([0], row.view(np.int8), [0])))
        starts = np.flatnonzero(d == 1)
        ends = np.flatnonzero(d == -1) - 1
        cur = []
        for s, e in zip(starts, ends):
            lab = next_id
            parent.append(lab)
            next_id += 1
            labels[y, s:e + 1] = lab
            cur.append((int(s), int(e), lab))
        # 與上一列重疊的 run 合併（4-鄰域）
        for s, e, lab in cur:
            for ps, pe, pl in prev:
                if s <= pe and ps <= e:
                    union(lab, pl)
        prev = cur

    # 解析最終 root 並統計面積
    roots = np.array([find(i) for i in range(next_id)], dtype=np.int32)
    labels = roots[labels]
    counts = np.bincount(labels.ravel())
    if counts.size > 0:
        counts[0] = 0                      # label 0 = 海域背景，不算陸塊
    small_ids = np.flatnonzero((counts > 0) & (counts <= SMALL_ISLAND_MAX))
    main_size = int(counts.max()) if counts.size else 0
    if small_ids.size == 0:
        return np.zeros((h, w), bool), 0, main_size
    small = np.isin(labels, small_ids)
    return small, int(small_ids.size), main_size


def build(src, dst, label="", white_w=WHITE_W):
    """來源底圖 → 灰底＋海岸線＋加粗白線的透明海域空白圖。

    white_w：鄉鎮／立委選區界加粗後的寬度，預設 WHITE_W=3；
             特定工作（township22）由 WHITE_W_OVERRIDE 傳入 2。
    """
    im = Image.open(src).convert("RGB")
    a = np.asarray(im).astype(np.int16)
    h, w = a.shape[:2]

    # ① 原圖保留色 + 海域（精確比對，與 Convert.py 同口徑）
    coast = (a == COAST_BLUE).all(axis=2)
    gray_orig = (a == LAND_GRAY).all(axis=2)
    sea = (a == SEA_GRAY).all(axis=2)
    n_coast = int(coast.sum())

    # ② 線條 mask（完整保留，不做距離濾鏡 → 線保持連續）
    grayish = (a.max(axis=2) - a.min(axis=2)) <= GRAY_T
    black = grayish & (a.max(axis=2) <= BLACK_T)
    white = grayish & (a.min(axis=2) >= WHITE_T)

    # ③ 真正的陸地表面（含白線，不含黑線）→ 找出小島
    #    白線納入：讓鄉鎮／選區色塊連成縣市級陸塊，避免小面積縣市
    #    （台北／台中市等）被誤判為小島而挖掉整條縣市界。
    #    黑線不納入：海面上的縣市界黑線段不當成小島，維持連續不中斷。
    fill0 = ~(coast | gray_orig | sea | black | white)
    land_core = fill0 | gray_orig | white
    small, n_small, main_size = find_small_islands(land_core, (h, w))

    # ④ 線條本身若落在小島上，先剔除（回填小島原色）；其餘完整保留
    n_on_island = int(((black | white) & small).sum())
    black = black & ~small
    white = white & ~small
    n_black, n_white = int(black.sum()), int(white.sum())

    # ⑤ 彩色填色 → 灰；被剔除的小島線 pixels 也在這裡補回小島原色
    fill = ~(coast | gray_orig | sea | black | white)
    n_fill = int(fill.sum())

    # ⑥ 加粗成連續白線，最後只挖掉「壓在小島上」的部分
    #    → 小島維持灰／填色，線主體保持連續（跨海面也照樣連續，不會變虛線）
    black_d = dilate(black, BLACK_W) & ~small
    white_d = dilate(white, white_w) & ~small
    lines = black_d | white_d

    # ⑦ 標註修正：把使用者標黑的像素從白線挖掉，讓原本底色顯露出來。
    #    合成順序不變，此處只改 lines：
    #      · 標註點若原為陸地填色 → 白線被挖 → 合成時落到 land → 灰色 #7F7F7F
    #      · 標註點若原為海域     → 白線被挖 → 合成時保持透明（空白）
    #      · 海岸線在下一步最後覆蓋 → Blue 不變
    ann_y = np.array([p[1] for p in ANNOTATION_FIX_XY])
    ann_x = np.array([p[0] for p in ANNOTATION_FIX_XY])
    ann_mask = np.zeros((h, w), dtype=bool)
    ann_mask[ann_y, ann_x] = True
    lines = lines & ~ann_mask

    # ⑧ 合成（由下而上：灰底 → 白線 → 海岸線最後覆蓋）
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    land = fill | gray_orig
    rgba[land] = (*LAND_GRAY, 255)
    rgba[lines] = (255, 255, 255, 255)
    rgba[coast] = (*COAST_BLUE, 255)
    # 海域保持初始值 (0,0,0,0) → 透明

    out = os.path.join(OUT_DIR, dst)
    Image.fromarray(rgba, "RGBA").save(out)
    print(f"{label}：{os.path.basename(src)} → {dst}  {w}×{h}  "
          f"小島 {n_small} 個（主島 {main_size}px）／島上線剔除 {n_on_island}px／"
          f"填灰 {n_fill}px＋原灰 {int(gray_orig.sum())}px／"
          f"黑線 {n_black}→{int(black_d.sum())}px（{BLACK_W}px）／"
          f"白線 {n_white}→{int(white_d.sum())}px（{white_w}px）／"
          f"海岸線 {n_coast}px／海域透明")
    return out


def select_jobs(only=None):
    keys = set(only) if only else set(JOB_KEYS)
    return [j for j in JOBS if j[0] in keys]


def main():
    ap = argparse.ArgumentParser(
        description="空白縣市／鄉鎮／立委選區地圖（灰底＋海岸線＋加粗白線，3203×4404）")
    ap.add_argument("--only", nargs="+", choices=JOB_KEYS, default=None,
                    help="只跑指定項目：" + " / ".join(JOB_KEYS))
    ap.add_argument("--list", action="store_true", help="只列出來源→目的，不執行")
    args = ap.parse_args()

    jobs = select_jobs(args.only)
    if not jobs:
        raise SystemExit("沒有符合條件的項目，請檢查 --only")

    for key, src, dst, label in jobs:
        if not os.path.exists(src):
            raise SystemExit(f"找不到來源底圖：{src}")
        if args.list:
            print(f"[dry] {label}：{src} → {os.path.join(OUT_DIR, dst)}")
        else:
            build(src, dst, label, WHITE_W_OVERRIDE.get(key, WHITE_W))
    if not args.list:
        print(f"完成 {len(jobs)} 張，輸出目錄：{OUT_DIR}")


if __name__ == "__main__":
    main()
