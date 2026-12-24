# -*- coding: utf-8 -*-
"""
把 dist_png_photo_EN/2026 的 24 张英文版县市长选举看板 PNG + 单曲 BGM 合成 4K MP4。

规则（2026-12-24 改版，含片头免责声明）：
  0. 片头先放 dist/免责声明.mp4 的前 9.0 秒（854x426 保持 2:1 比例放大 + 上下补黑边到 4K，
     转 24fps，216 帧），该段完全无音乐；9s 后（含原片结尾黑场）剪掉，经 0.5s 淡黑转场进臺北市。
  1. 全片配乐统一为《Ray YT｜群星｜台灣有你真好｜歌詞.mp4》音轨（全长 215.47s），
     从 9.0s 起连续播放（铺满主片 224.0-9.0=215.0s），开头 0.5s 淡入、结尾 2s 淡出。
  2. 顺序：22 个县市按地理顺序（北→中→南→东→离岛），全国 2 张看板放在最后两张。
  3. 各段停留（整数秒）重新配平，使主片时长恰好贴合整首歌：
       直辖市（台北/新北/桃园/台中/台南/高雄） 11s
       其余县市 9s
       全国 7s + 全国2 10s（压轴）
     纯停留合计 227s，扣掉 23 次 0.5s 转场重叠 11.5s → 主片 215.5s；
     全片 = 9.0 + 215.5 - 0.5 = 224.0s（5376 帧）。
  4. 转场 0.5s 淡黑（fadeblack），时间轴按 24fps 帧对齐。

用法:
  python make_2026_county_video.py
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
IMG_DIR = os.path.join(os.path.dirname(ROOT), "board", "dist", "dist_png_photo_EN", "2026")
OUT_DIR = os.path.join(ROOT, "dist")
BGM_MUSIC = os.path.join(ROOT, "BGM", "Ray YT｜群星｜台灣有你真好｜歌詞.mp4")  # 全片单曲
DISCLAIMER = os.path.join(OUT_DIR, "免责声明.mp4")  # 片头免责声明（无音轨、黑底、854x426@30fps）
DIS_FRAMES = 216           # 免责声明只截取前 9.0 秒（216/24），9s 之后（含结尾黑场）不剪入

W, H = 3840, 2160
FPS = 24
FADE = 0.5                 # 转场时长
TRANSITION = "fadeblack"   # 淡黑转场
VIDEO_FADE_IN = 0.5        # 画面从黑场淡入
TAIL_OUT = 2.0             # 全片音乐结尾淡出
HEAD_IN = 0.5              # 音乐开头淡入
BGM_DUR = 215.47           # 《台灣有你真好》音轨全长（秒）

# 顺序即播放顺序：(标签, 图片文件名, 停留秒数)
# 22 个县市按地理顺序，全国两张压轴放最后
SEGMENTS = [
    ("台北市", "臺北市.png", 11.0),
    ("新北市", "新北市.png", 11.0),
    ("基隆市", "基隆市.png",  9.0),
    ("宜兰县", "宜蘭縣.png",  9.0),
    ("桃园市", "桃園市.png", 11.0),
    ("新竹县", "新竹縣.png",  9.0),
    ("新竹市", "新竹市.png",  9.0),
    ("苗栗县", "苗栗縣.png",  9.0),
    ("台中市", "臺中市.png", 11.0),
    ("彰化县", "彰化縣.png",  9.0),
    ("南投县", "南投縣.png",  9.0),
    ("云林县", "雲林縣.png",  9.0),
    ("嘉义县", "嘉義縣.png",  9.0),
    ("嘉义市", "嘉義市.png",  9.0),
    ("台南市", "臺南市.png", 11.0),
    ("高雄市", "高雄市.png", 11.0),
    ("屏东县", "屏東縣.png",  9.0),
    ("花莲县", "花蓮縣.png",  9.0),
    ("台东县", "臺東縣.png",  9.0),
    ("澎湖县", "澎湖縣.png",  9.0),
    ("金门县", "金門縣.png",  9.0),
    ("连江县", "連江縣.png",  9.0),
    ("全国",   "全國.png",    7.0),
    ("全国2",  "全國2.png",  10.0),
]

# ffmpeg 输入序号：0=免责声明视频，1~24 为图片，25=单曲 BGM（mp4，只取音频流）
IMG_BASE = 1
BGM_INPUT = IMG_BASE + len(SEGMENTS)
DIS_INPUT = 0


def segment_frames():
    return [int(round(d * FPS)) for _l, _i, d in SEGMENTS]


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


def main_frames():
    """各县市+全国部分总帧数（不含片头免责声明）。"""
    return total_frames()


def grand_frames():
    """全片帧数 = 免责声明 + 主片 - 两者之间的 1 次 xfade 重叠。"""
    return DIS_FRAMES + total_frames() - fade_frames()


def grand_duration():
    return round(grand_frames() / FPS, 4)


def dis_duration():
    return DIS_FRAMES / FPS


def build_filter(n, total, with_music):
    parts = []
    # 片头免责声明：保持原 2:1 比例缩到 3840 宽，上下补黑边到 2160（黑底无缝）；
    # 转 24fps，取 273 帧（11.375s），无音乐。
    parts.append(
        f"[{DIS_INPUT}:v]scale={W}:-2:flags=lanczos,"
        f"pad={W}:{H}:0:(oh-ih)/2:color=black,setsar=1,fps={FPS},"
        f"trim=end_frame={DIS_FRAMES},setpts=PTS-STARTPTS,"
        f"format=yuv420p,fps={FPS}[dv]"
    )
    for i in range(n):
        parts.append(
            f"[{IMG_BASE + i}:v]scale={W}:{H}:flags=lanczos,setsar=1,fps={FPS},"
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

    parts.append(f"[{prev}]fade=t=in:st=0:d={VIDEO_FADE_IN}[mainv]")
    # 免责声明（截取前 9.0s）→ 主片：fadeblack 0.5s 转场，与片内其它转场一致
    dis_xfade_off = dis_duration() - FADE
    parts.append(
        f"[dv][mainv]xfade=transition={TRANSITION}:"
        f"duration={FADE:.4f}:offset={dis_xfade_off:.4f}[vout]"
    )

    alabel = None
    if with_music:
        # 单曲只铺主片（从免责声明结束处 9.0s 起），免责声明段完全静音；
        # 音频长度 = 全片 - 9.0s，尾部补静音，首尾淡入淡出 + 限幅，最后整体后移。
        audio_len = grand_duration() - dis_duration()
        parts.append(
            f"[{BGM_INPUT}:a]aformat=sample_rates=48000:sample_fmts=fltp:"
            f"channel_layouts=stereo,"
            f"atrim=0:{audio_len:.4f},asetpts=PTS-STARTPTS,"
            f"apad=whole_dur={audio_len:.4f},"
            f"afade=t=in:st=0:d={HEAD_IN},"
            f"afade=t=out:st={max(audio_len - TAIL_OUT, 0):.4f}:d={TAIL_OUT},"
            f"alimiter=limit=0.891:attack=5:release=50,"
            f"adelay={int(round(dis_duration() * 1000))}:all=1,"
            f"apad=whole_dur={grand_duration():.4f}[afin]"
        )
        alabel = "afin"
    return ";".join(parts), alabel


def print_timeline():
    n = len(SEGMENTS)
    dis_xfade_off = dis_duration() - FADE
    print("  片头 免责声明（无音乐） 画面 %7.2f → %7.2fs"
          % (0.0, dis_duration()))
    for i, (label, _img, dur) in enumerate(SEGMENTS):
        start = 0.0 if i == 0 else xfade_offset(i)
        end = total_duration() if i == n - 1 else xfade_offset(i + 1) + FADE
        print("  %-4s 图%5.1fs  画面 %7.2f → %7.2fs  音乐 %7.2f → %7.2fs"
              % (label, dur, start + dis_xfade_off, end + dis_xfade_off,
                 start + dis_duration(), end + dis_duration()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT_DIR)
    ap.add_argument("--img-dir", default=IMG_DIR, help="看板 PNG 目录")
    ap.add_argument("--name", default="2026County_EN_3840x2160_BGM.mp4")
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

    for label, img_name, _d in SEGMENTS:
        img = os.path.join(img_dir, img_name)
        if not os.path.isfile(img):
            sys.exit(f"缺图: {img}")
    if not os.path.isfile(BGM_MUSIC):
        sys.exit(f"缺音乐: {BGM_MUSIC}")
    if not os.path.isfile(DISCLAIMER):
        sys.exit(f"缺片头免责声明: {DISCLAIMER}")

    cmd = [FFMPEG, "-y", "-loglevel", "error", "-stats"]
    cmd += ["-i", DISCLAIMER]
    for (_label, img_name, _dur), nframes in zip(SEGMENTS, frames):
        cmd += ["-loop", "1", "-framerate", str(FPS), "-t", f"{nframes / FPS:.4f}",
                "-i", os.path.join(img_dir, img_name)]
    cmd += ["-i", BGM_MUSIC]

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

    print("片头免责声明 %.2fs（无音乐，只取前 9s）+ 主片 %.2fs − 转场 %.2fs → 全片 %.2f 秒 (%d:%05.2f)；"
          "转场 %s / %.2fs；编码 preset=%s crf=%d"
          % (dis_duration(), total, FADE, grand_duration(),
             int(grand_duration()) // 60, grand_duration() % 60,
             args.transition, FADE, args.preset, args.crf))
    print("BGM 单曲 %.2fs 仅铺主片；时间轴：" % BGM_DUR)
    print_timeline()
    subprocess.run(cmd, check=True)

    dst = os.path.join(args.out, args.name)
    shutil.move(raw, dst)
    print("完成:", dst, "%.1f MB" % (os.path.getsize(dst) / 1048576))


if __name__ == "__main__":
    main()
