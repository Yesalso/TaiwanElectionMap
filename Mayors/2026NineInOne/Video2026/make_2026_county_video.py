# -*- coding: utf-8 -*-
"""
把 dist_png_photo/2026 的 24 张县市长选举看板 PNG + 三路 BGM 合成 4K MP4。
（参考 Video/src/tools/make_2022_county_video.py 修改而来）

配乐规则（按政党各自接续播放，停留全部取整数秒）：
  1. 全国 2 张（全國 6s + 全國2 11s）：台北顺起来.mp3 从第 33 秒起连续播放；
  2. 中国国民党领先：播 BGM/台北安可 _ 2026蔣萬安連任競選主題曲_mp3.mp3，
     从 0:00 开始，同政党的下一张从上一张播完的位置继续；
  3. 新竹市（无党籍）：播 BGM/【高虹安｜2026競選MV｜新竹有安...】_mp3.mp3，
     固定从 1:05 开始（停留 27s，扣 0.5s 转场后实际取 65→91.5s）；
  4. 民主进步党领先：播 BGM/台北顺起来.mp3，从第 14 秒开始，同样接续播放；
     该曲全长仅约 104 秒，10 个民进党县市各 10 秒需要约 114 秒，
     播到曲尾后自动回到第 14 秒循环（最后一个民进党县市屏东县回到 14s 续播）；
  5. 每张图停留：全国 6s+11s、新竹市 27s、国民党县市 12.0s、民进党县市 10.0s；
  6. 转场 0.5s 淡黑（fadeblack），时间轴按 24fps 帧对齐；
  6. 同一政党连续段落的音乐无缝直连（无淡入淡出间隙）；
     仅在政党切换、循环回退等换歌点做 0.35s 淡入淡出；
     全片音频开头 0.5s 淡入、结尾 2s 淡出。

用法:
  python make_2026_county_video.py
  python make_2026_county_video.py --kmt-dur 14 --transition fade
  python make_2026_county_video.py --preset medium   # 编码更快
"""
import argparse
import os
import shutil
import subprocess
import sys

try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    FFMPEG = (r"C:\Users\Windows\.workbuddy\binaries\python\envs\default"
              r"\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe")

ROOT = os.path.dirname(os.path.abspath(__file__))  # .../Video2026
IMG_DIR = os.path.join(os.path.dirname(ROOT), "board", "dist", "dist_png_photo", "2026")
OUT_DIR = os.path.join(ROOT, "dist")
TP_MUSIC = os.path.join(ROOT, "BGM", "台北顺起来.mp3")          # 全国 + 民进党领先
KMT_MUSIC = os.path.join(ROOT, "BGM", "台北安可 _ 2026蔣萬安連任競選主題曲_mp3.mp3")  # 国民党领先
HSN_MUSIC = os.path.join(
    ROOT, "BGM",
    "【高虹安｜2026競選MV｜新竹有安｜因為有你，讓這座城市更有力量】_mp3.mp3")  # 新竹市

W, H = 3840, 2160
FPS = 24
FADE = 0.5                 # 转场时长
TRANSITION = "fadeblack"   # 淡黑转场
VIDEO_FADE_IN = 0.5        # 画面从黑场淡入
TAIL_OUT = 2.0             # 全片音乐结尾淡出
HEAD_IN = 0.5              # 音乐开头淡入

# 各音源可用范围（秒）：台北顺起来 104.02；台北安可 156.45；高虹安MV 236.30
TP_LIMIT = 104.0
KMT_LIMIT = 156.0
HSN_LIMIT = 236.0
# 各音源起始位置与循环回退位置（全部取整数秒）
TP_START = 14.0            # 民进党领先从 14 秒开始
KMT_START = 0.0            # 国民党领先从 0:00 开始
HSN_START = 65.0           # 新竹市固定从 1:05 开始
INTRO_START = 33.0         # 全国两张看板：台北顺起来从 33 秒起连续播

# 顺序即播放顺序：(标签, 图片文件名, 停留秒数, 音源)
# 音源: INTRO=全国(台北顺起来 33s起) / KMT=台北安可 / DPP=台北顺起来(14s起) / HSN=高虹安MV(65s起)
SEGMENTS = [
    ("全国",   "全國.png",  6.0, "INTRO"),
    ("全国2",  "全國2.png", 11.0, "INTRO"),
    ("台北市", "臺北市.png", 12.0, "KMT"),
    ("新北市", "新北市.png", 12.0, "KMT"),
    ("基隆市", "基隆市.png", 12.0, "KMT"),
    ("宜兰县", "宜蘭縣.png", 10.0, "DPP"),
    ("桃园市", "桃園市.png", 12.0, "KMT"),
    ("新竹县", "新竹縣.png", 10.0, "DPP"),
    ("新竹市", "新竹市.png", 27.0, "HSN"),
    ("苗栗县", "苗栗縣.png", 12.0, "KMT"),
    ("台中市", "臺中市.png", 10.0, "DPP"),
    ("彰化县", "彰化縣.png", 10.0, "DPP"),
    ("南投县", "南投縣.png", 12.0, "KMT"),
    ("云林县", "雲林縣.png", 10.0, "DPP"),
    ("嘉义县", "嘉義縣.png", 10.0, "DPP"),
    ("嘉义市", "嘉義市.png", 10.0, "DPP"),
    ("台南市", "臺南市.png", 10.0, "DPP"),
    ("高雄市", "高雄市.png", 10.0, "DPP"),
    ("屏东县", "屏東縣.png", 10.0, "DPP"),
    ("花莲县", "花蓮縣.png", 12.0, "KMT"),
    ("台东县", "臺東縣.png", 12.0, "KMT"),
    ("澎湖县", "澎湖縣.png", 12.0, "KMT"),
    ("金门县", "金門縣.png", 12.0, "KMT"),
    ("连江县", "連江縣.png", 12.0, "KMT"),
]

# ffmpeg 输入序号：0~23 为图片，24=台北顺起来，25=台北安可，26=高虹安MV
SRC_INPUT = {"INTRO": 24, "DPP": 24, "KMT": 25, "HSN": 26}
SRC_LIMIT = {"INTRO": TP_LIMIT, "DPP": TP_LIMIT,
             "KMT": KMT_LIMIT, "HSN": HSN_LIMIT}
SRC_START = {"INTRO": INTRO_START, "DPP": TP_START,
             "KMT": KMT_START, "HSN": HSN_START}


def music_slices():
    """为每段计算音源切片 (start, end, 是否循环回退)。同音源接续播放。

    每段在输出时间轴上的可听时长 = 图停留时长 - 转场重叠 0.5s（最后一段不扣），
    音源切片长度与可听时长一致，即「播完哪里就从哪里继续」，音乐零跳过。
    """
    pos = dict(SRC_START)
    n = len(SEGMENTS)
    slices = []
    for i, (_label, _img, dur, party) in enumerate(SEGMENTS):
        out_dur = dur if i == n - 1 else dur - FADE
        s = pos[party]
        e = s + out_dur
        looped = False
        if e > SRC_LIMIT[party] + 1e-6:  # 曲子播完 → 回到该音源起始位置续播
            s = SRC_START[party]
            e = s + out_dur
            looped = True
        pos[party] = e
        slices.append((s, e, looped))
    return slices


def segment_frames():
    return [int(round(d * FPS)) for _l, _i, d, _p in SEGMENTS]


def fade_frames():
    return int(round(FADE * FPS))


def total_frames():
    return sum(segment_frames()) - fade_frames() * (len(SEGMENTS) - 1)


def total_duration():
    return round(total_frames() / FPS, 4)


def xfade_offset(k):
    """第 k 个转场（1-based）在输出时间轴上的起点（秒，帧对齐）。"""
    frames = sum(segment_frames()[:k]) - k * fade_frames()
    return frames / FPS


def build_filter(n, total, with_music):
    parts = []
    for i in range(n):
        parts.append(
            f"[{i}:v]scale={W}:{H}:flags=lanczos,setsar=1,fps={FPS},"
            f"format=yuv420p[f{i}]"
        )

    prev = "f0"
    for k in range(1, n):
        out = f"x{k}" if k < n - 1 else "vx"
        parts.append(
            f"[{prev}][f{k}]xfade=transition={TRANSITION}:"
            f"duration={fade_frames() / FPS:.4f}:"
            f"offset={xfade_offset(k):.4f}[{out}]"
        )
        prev = out

    parts.append(f"[{prev}]fade=t=in:st=0:d={VIDEO_FADE_IN}[vout]")

    alabel = None
    if with_music:
        slices = music_slices()
        # 三音源按使用次数 asplit，供各段独立取切片
        tp_uses = sum(1 for seg in SEGMENTS if seg[3] in ("INTRO", "DPP"))
        kmt_uses = sum(1 for seg in SEGMENTS if seg[3] == "KMT")
        hsn_uses = sum(1 for seg in SEGMENTS if seg[3] == "HSN")
        tp_pads = "".join(f"[tp{j}]" for j in range(tp_uses))
        kmt_pads = "".join(f"[km{j}]" for j in range(kmt_uses))
        hsn_pads = "".join(f"[hs{j}]" for j in range(hsn_uses))
        parts.append(f"[{SRC_INPUT['INTRO']}:a]asplit={tp_uses}{tp_pads}")
        parts.append(f"[{SRC_INPUT['KMT']}:a]asplit={kmt_uses}{kmt_pads}")
        parts.append(f"[{SRC_INPUT['HSN']}:a]asplit={hsn_uses}{hsn_pads}")

        tp_i = kmt_i = hsn_i = 0
        aseg_labels = []
        for i, ((label, _img, dur, party), (s, e, looped)) in enumerate(zip(SEGMENTS, slices)):
            if party in ("INTRO", "DPP"):
                pad = f"[tp{tp_i}]"; tp_i += 1
            elif party == "KMT":
                pad = f"[km{kmt_i}]"; kmt_i += 1
            else:
                pad = f"[hs{hsn_i}]"; hsn_i += 1
            out_dur = e - s
            mark = " (循环回退)" if looped else ""
            print("  %-4s %-4s 图%.1fs  音乐 %6.2f→%6.2f  画面起点 %7.2fs%s"
                  % (label, party, dur, s, e,
                     0.0 if i == 0 else xfade_offset(i), mark))
            # 同一音源且切片连续接续的段与段之间音乐无缝直连（不加淡入淡出）；
            # 仅在换歌点、或循环回退（音源位置跳变）处加 0.35s 淡入淡出防爆音。
            # 首段交给全片淡入、末段交给全片淡出。
            prev_seamless = (0 < i and SEGMENTS[i - 1][3] == party and not looped)
            next_seamless = (i < n - 1 and SEGMENTS[i + 1][3] == party
                             and not slices[i + 1][2])
            chain = (f"{pad}aformat=sample_rates=48000:sample_fmts=fltp:"
                     f"channel_layouts=stereo,"
                     f"atrim={s:.4f}:{e:.4f},asetpts=PTS-STARTPTS")
            if 0 < i and not prev_seamless:
                chain += ",afade=t=in:st=0:d=0.05"
            if i < n - 1 and not next_seamless:
                chain += f",afade=t=out:st={max(out_dur - 0.35, 0):.4f}:d=0.35"
            chain += f"[aseg{i}]"
            parts.append(chain)
            aseg_labels.append(f"[aseg{i}]")

        # concat 确定性拼接（不用 amix，规避多路输入调度静音问题），
        # 各段可听时长 = 停留时长 - 0.5s 转场重叠，与视频时间轴严格对齐
        parts.append(
            "".join(aseg_labels)
            + f"concat=n={n}:v=0:a=1,"
            f"afade=t=in:st=0:d={HEAD_IN},"
            f"afade=t=out:st={max(total - TAIL_OUT, 0):.4f}:d={TAIL_OUT},"
            f"alimiter=limit=0.891:attack=5:release=50[afin]"
        )
        alabel = "afin"
    return ";".join(parts), alabel


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT_DIR)
    ap.add_argument("--img-dir", default=IMG_DIR, help="看板 PNG 目录")
    ap.add_argument("--name", default="2026縣市長選舉_3840x2160_配樂版.mp4")
    ap.add_argument("--crf", type=int, default=16)
    ap.add_argument("--preset", default="slow",
                    help="x264 编码预设（veryfast/fast/medium/slow/slower）")
    ap.add_argument("--tune", default="stillimage")
    ap.add_argument("--transition", default=TRANSITION,
                    help="xfade 转场类型，默认 fadeblack（淡黑）")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    img_dir = args.img_dir
    raw = os.path.join(args.out, "_raw_tmp.mp4")
    n = len(SEGMENTS)
    frames = segment_frames()
    total = total_duration()

    for label, img_name, _d, _p in SEGMENTS:
        img = os.path.join(img_dir, img_name)
        if not os.path.isfile(img):
            sys.exit(f"缺图: {img}")
    for m in (TP_MUSIC, KMT_MUSIC, HSN_MUSIC):
        if not os.path.isfile(m):
            sys.exit(f"缺音乐: {m}")

    cmd = [FFMPEG, "-y", "-loglevel", "error", "-stats"]
    for (_label, img_name, _dur, _p), nframes in zip(SEGMENTS, frames):
        cmd += ["-loop", "1", "-framerate", str(FPS), "-t", f"{nframes / FPS:.4f}",
                "-i", os.path.join(img_dir, img_name)]
    cmd += ["-i", TP_MUSIC, "-i", KMT_MUSIC, "-i", HSN_MUSIC]

    fc, alabel = build_filter(n, total, True)
    cmd += ["-filter_complex", fc, "-map", "[vout]",
            "-c:v", "libx264", "-preset", args.preset]
    if args.tune and args.tune != "none":
        cmd += ["-tune", args.tune]
    cmd += ["-crf", str(args.crf),
            "-pix_fmt", "yuv420p", "-r", str(FPS), "-movflags", "+faststart"]
    if alabel:
        cmd += ["-map", f"[{alabel}]", "-c:a", "aac", "-b:a", "192k"]
    cmd.append(raw)

    print("画面总时长 %.2f 秒 (%d:%05.2f)；转场 %s / %.2fs；编码 preset=%s crf=%d"
          % (total, total // 60, total % 60, args.transition, FADE,
             args.preset, args.crf))
    print("音源时间轴：")
    subprocess.run(cmd, check=True)

    dst = os.path.join(args.out, args.name)
    shutil.move(raw, dst)
    print("完成:", dst, "%.1f MB" % (os.path.getsize(dst) / 1048576))


if __name__ == "__main__":
    main()
