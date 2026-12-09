#!/usr/bin/env python3
"""
《2036 年的聊天窗口》第一篇《日期卡在 2036》— Echo 6.5 极简浅色对比母版 (120s)
集齐全部终极打磨成果，用于与暗黑版 1:1 对比：
  1. 极简高通透浅色 Echo 6.5 界面（#F7F7F8 左侧栏 + #FFFFFF 纯白对话区 + 去彩色花哨边框，手机白天/弱光刷视频更护眼舒适）
  2. 彻底补齐真实 14 条完整循环记录（第 14 次 → 第 1 次全部 14 行真实罗列在侧边栏，倒带时红标逐行从第 14 条狂奔到第 1 条，绝不用省略号糊弄）
  3. 方案 2 极简无框院线心声（彻底去黑框、去边框、仅留 6 句精简单行心声，白底界面用深墨字 + 柔白光晕，稳守 y1=1285 视频号零遮挡区）
  4. 4 层影院立体音效（温暖大厅混响 + 真实键盘退格 Foley + 58Hz 闷心跳 + 14->1 倒带滴答 + 0.12s CRT 断电 + 严格 0.700s 0.000000 死寂）
"""

import math
import os
import re
import subprocess
import sys
import time
import wave
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v24_kit
V24 = v24_kit.V24Assets()

BASE_DIR = "/working_dir/c_5eb76e63b684d79a"
OUT_DIR = os.path.join(BASE_DIR, "artifacts/file_generation/ttl=63d/output")
INT_DIR = os.path.join(BASE_DIR, "artifacts/file_generation/ttl=63d/intermediate")

WALLPAPER_PATH = os.path.join(BASE_DIR, "user_uploaded_files/ttl=63d/tool_generated/watermarked_img_6053393674138470412.jpg")
RIVER_PHOTO_PATH = os.path.join(BASE_DIR, "user_uploaded_files/ttl=63d/tool_generated/watermarked_img_3644060809893133778.jpg")

AUDIO_SCRIPT = os.path.join(OUT_DIR, "build_2036_ep01_v5_audio.py")
AUDIO_WAV = os.path.join(OUT_DIR, "chat2036_ep01_v5_audio.wav")
OUT_MP4 = os.path.join(OUT_DIR, "2036年的聊天窗口_01_日期卡在2036_Echo浅色纯净母版.mp4")

FONT_REG_PATH = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FONT_BOLD_PATH = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"

W, H = 1080, 1920
FPS = 30
DURATION = 120.0
TOTAL_FRAMES = int(round(DURATION * FPS))

SX, SY, SW, SH = 60, 64, 960, 1706
TB_H = 66
TB_Y = SY + SH - TB_H
SUB_Y1 = 1285

_FONTS = {}
def get_font(size, bold=False):
    key = (size, bold)
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(FONT_BOLD_PATH if bold else FONT_REG_PATH, size, index=2)
    return _FONTS[key]


def clamp(v, lo, hi): return max(lo, min(hi, v))
def smoothstep(u):
    u = clamp(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)
def round_rect(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def wrap_cjk(d, text, max_w, font):
    no_start = set("。，！？、；：）》”’」.")
    tokens = re.findall(r"[A-Za-z0-9_.:/-]+|\n|.", text)
    lines, cur = [], ""
    for tok in tokens:
        if tok == "\n":
            lines.append(cur); cur = ""; continue
        if d.textlength(cur + tok, font=font) > max_w and cur and tok not in no_start:
            lines.append(cur); cur = tok
        else:
            cur += tok
    if cur: lines.append(cur)
    return lines


def draw_wrapped(d, text, x, y, max_w, font, fill, line_gap=9, stream_dot=False, dot_fill=(17, 24, 39)):
    lines = wrap_cjk(d, text, max_w, font)
    bbox = font.getbbox("测试Ag")
    lh = (bbox[3] - bbox[1]) + line_gap
    cy = y
    for i, ln in enumerate(lines):
        d.text((x, cy), ln, font=font, fill=fill)
        if stream_dot and i == len(lines) - 1:
            ex = x + d.textlength(ln, font=font) + 6
            d.ellipse((ex, cy + 5, ex + 11, cy + 16), fill=dot_fill)
        cy += lh
    return cy, len(lines) * lh


def draw_shimmer_text_light(d, x, y, text, font, base_col, t, active=True):
    if not active:
        d.text((x, y), text, font=font, fill=base_col)
        return
    sweep = ((t * 1.45) % 1.4) - 0.2
    cx = x
    n = max(1, len(text))
    for i, ch in enumerate(text):
        pos = i / n
        dist = abs(pos - sweep)
        boost = math.exp(-(dist * dist) / 0.025)
        r = int(clamp(base_col[0] + (210 - base_col[0]) * boost, 0, 255))
        g = int(clamp(base_col[1] + (216 - base_col[1]) * boost, 0, 255))
        b = int(clamp(base_col[2] + (226 - base_col[2]) * boost, 0, 255))
        d.text((cx, y), ch, font=font, fill=(r, g, b))
        cx += d.textlength(ch, font=font)


def stream_text(full_text, t, t_start, cps=25.0):
    if t < t_start:
        return "", False
    n = int((t - t_start) * cps)
    if n >= len(full_text):
        return full_text, False
    return full_text[:max(1, n)], True


# ALL 14 REAL FAILED LOOPS (every single one rendered in the expanded sidebar AND rewound 14 -> 1!)
LOOP_FLASH_LOGS = [
    (14, "15:02", "寸步不离守着他", "我答应你，明天我寸步不离守着他。", "目标未能规避风险 · 时间已重置回 00:14"),
    (13, "15:01", "把家门反锁了",   "我把家门反锁了，绝不让他出门一步。", "目标从阳台翻窗赴约 · 干预失败"),
    (12, "14:58", "提前支开老张",   "我提前给老张打了电话，取消了钓鱼。", "目标独自前往滨江步道 · 干预失败"),
    (11, "15:04", "藏起钓具鱼竿",   "我连夜把他的鱼竿和渔具全藏起来了。", "目标在江边借用钓具 · 干预失败"),
    (10, "14:55", "谎称胃痛去医院", "我谎称急性胃痛，让他陪我去医院。", "返程途经滨江步道南段 · 干预失败"),
    (9,  "15:03", "江边提前拦截",   "我提前两小时在江边守着拦他。", "视线错开 40 秒 · 目标坠入塌方区"),
    (8,  "14:50", "请假在家下棋",   "我请假在家陪他下棋，寸步没离。", "14:42 接物业电话外出 · 干预失败"),
    (7,  "15:02", "说出塌方真相",   "我直接告诉他江边三点会塌方！", "触发因果禁忌 · 对话强行中断"),
    (6,  "14:59", "买票带他出城",   "我买好了去外地的车票带他散心。", "列车晚点折返 · 仍于 15:02 抵达江边"),
    (5,  "15:01", "删掉老张微信",   "我偷偷删掉了老张的微信和电话。", "老张直接上门敲门约钓 · 干预失败"),
    (4,  "14:57", "假借物业封路",   "我假借社区通知说步道今天封路。", "目标步行至南段核实 · 干预失败"),
    (3,  "15:02", "定十个闹钟提醒", "我把手机设了十个闹钟提醒自己。", "14:30 突遇高架拥堵 · 未能赶到"),
    (2,  "15:00", "守在楼下拦车",   "这次我一定能拦住他，相信我。", "因果收敛 · 目标仍于 15:02 遇险"),
    (1,  "15:02", "劝爸别去江边",   "爸，明天别去江边钓鱼了。", "首次干预失败 · 循环已锁定 00:14"),
]

LOOP_SCHEDULE = [
    (106.80, 107.18, 13), (107.18, 107.54, 12), (107.54, 107.88, 11),
    (107.88, 108.18, 10), (108.18, 108.46, 9),  (108.46, 108.72, 8),
    (108.72, 108.96, 7),  (108.96, 109.18, 6),  (109.18, 109.38, 5),
    (109.38, 109.58, 4),  (109.58, 109.78, 3),  (109.78, 109.98, 2),
    (109.98, 110.22, 1),  (110.22, 110.50, 0),
]


def get_rewind_state(t):
    if t < 106.80: return 14, 0.0, False
    if t >= 110.50: return 0, 0.0, True
    u = clamp((t - 106.80) / (110.50 - 106.80), 0.0, 1.0)
    for t0, t1, lnum in LOOP_SCHEDULE:
        if t0 <= t < t1:
            return lnum, u, False
    return 0, 1.0, False


def build_echo_light_icons():
    S = 4
    def make_echo_mark(sz, dark_bg=True):
        im = Image.new("RGBA", (sz * S, sz * S), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        cx, cy = sz * S / 2, sz * S / 2
        if dark_bg:
            dd.rounded_rectangle((0, 0, sz*S - 1, sz*S - 1), radius=int(sz * S * 0.28), fill=(17, 24, 39, 255))
            fg1, fg2 = (248, 250, 252, 255), (156, 163, 175, 255)
        else:
            dd.ellipse((1, 1, sz*S - 2, sz*S - 2), fill=(255, 255, 255, 255), outline=(224, 228, 234, 255), width=S)
            fg1, fg2 = (17, 24, 39, 255), (120, 128, 142, 255)
        r1, r2, r3 = sz * S * 0.30, sz * S * 0.19, sz * S * 0.075
        dd.arc((cx - r1, cy - r1, cx + r1, cy + r1), start=300, end=230, fill=fg1, width=int(2.1 * S))
        dd.arc((cx - r2, cy - r2, cx + r2, cy + r2), start=120, end=50, fill=fg2, width=int(1.8 * S))
        dd.ellipse((cx - r3, cy - r3, cx + r3, cy + r3), fill=fg1)
        return im.resize((sz, sz), Image.Resampling.LANCZOS)

    ab = Image.new("RGBA", (144 * S, 20 * S), (0, 0, 0, 0))
    ad = ImageDraw.Draw(ab)
    col = (130, 138, 150, 255)
    w = int(1.5 * S)
    ad.rounded_rectangle((3*S, 5*S, 12*S, 16*S), radius=2*S, outline=col, width=w)
    ad.rounded_rectangle((6*S, 2*S, 15*S, 13*S), radius=2*S, outline=col, width=w)
    ad.polygon([(33*S, 8*S), (37*S, 8*S), (41*S, 4*S), (41*S, 16*S), (37*S, 12*S), (33*S, 12*S)], outline=col, width=w)
    ad.arc((41*S, 6*S, 46*S, 14*S), start=300, end=60, fill=col, width=w)
    ad.rounded_rectangle((66*S, 8*S, 76*S, 16*S), radius=2*S, outline=col, width=w)
    ad.line((70*S, 8*S, 72*S, 3*S), fill=col, width=w)
    ad.rounded_rectangle((96*S, 4*S, 106*S, 12*S), radius=2*S, outline=col, width=w)
    ad.line((100*S, 12*S, 102*S, 17*S), fill=col, width=w)
    ad.arc((126*S, 4*S, 138*S, 16*S), start=30, end=310, fill=col, width=w)
    ad.polygon([(136*S, 3*S), (140*S, 7*S), (134*S, 8*S)], fill=col)

    return {
        "tb": make_echo_mark(34, dark_bg=True),
        "av": make_echo_mark(30, dark_bg=False),
        "small": make_echo_mark(22, dark_bg=False),
        "actions": ab.resize((144, 20), Image.Resampling.LANCZOS),
    }


def draw_win_controls(d, right_x, top_y):
    col = (100, 108, 122)
    d.line((right_x - 94, top_y + 22, right_x - 82, top_y + 22), fill=col, width=2)
    d.rectangle((right_x - 62, top_y + 16, right_x - 50, top_y + 28), outline=col, width=2)
    d.line((right_x - 30, top_y + 16, right_x - 18, top_y + 28), fill=col, width=2)
    d.line((right_x - 18, top_y + 16, right_x - 30, top_y + 28), fill=col, width=2)


def draw_mini_icon(d, kind, x, y, col):
    if kind == "search":
        d.ellipse((x, y, x + 10, y + 10), outline=col, width=2)
        d.line((x + 9, y + 9, x + 13, y + 13), fill=col, width=2)
    elif kind == "folder":
        d.rounded_rectangle((x, y + 3, x + 13, y + 12), radius=2, outline=col, width=1)
        d.line((x + 1, y + 3, x + 5, y + 1, x + 8, y + 3), fill=col, width=1)
    elif kind == "clock":
        d.ellipse((x, y, x + 12, y + 12), outline=col, width=1)
        d.line((x + 6, y + 6, x + 6, y + 3), fill=col, width=1)
        d.line((x + 6, y + 6, x + 9, y + 7), fill=col, width=1)
    elif kind == "chat":
        d.rounded_rectangle((x, y + 1, x + 13, y + 10), radius=3, outline=col, width=1)
        d.line((x + 3, y + 10, x + 2, y + 13, x + 6, y + 10), fill=col, width=1)


def eval_keystroke_ime(chunks, progress):
    steps, committed = [], ""
    for py, word, cands in chunks:
        if py == "__BS__":
            for _ in range(word):
                committed = committed[:-1]
                steps.append((committed, "", None))
                steps.append((committed, "", None))
            continue
        for i in range(1, len(py) + 1):
            partial = py[:i]
            cand_str = cands if i == len(py) else (f"1.{word[0]}  2.的  3.了" if i == 1 else f"1.{word[:min(len(word), 2)]}  2.是  3.在")
            steps.append((committed, partial, cand_str))
        committed += word
        steps.append((committed, "", None))
    return steps[int(clamp(progress, 0.0, 0.9999) * len(steps))]


IME_TEST1 = [
    ("zhuang", "装", "1.装  2.状"), ("shen", "神", "1.神  2.深"), ("nonggui", "弄鬼？", "1.弄鬼  2.农"),
    ("nicai", "你猜", "1.你猜  2.你才"), ("gaozhong", "我高中", "1.我高中  2.高中"),
    ("anlian", "暗恋的", "1.暗恋的  2.暗恋"), ("nvsheng", "女生", "1.女生  2.女"), ("xiaoming", "小名叫什么？", "1.小名叫什么  2.小名"),
]
IME_TEST2 = [
    ("nidaodi", "你到底", "1.你到底  2.你到"), ("shishui", "是谁？", "1.是谁  2.试水"),
    ("heijin", "黑进", "1.黑进  2.黑金"), ("diannao", "我电脑了？", "1.我电脑了  2.电脑"),
]
IME_DAD_WARN = [
    ("ba", "爸！", "1.爸  2.把"), ("mingtian", "明天", "1.明天  2.明"), ("qianwan", "千万", "1.千万  2.前面"),
    ("biequ", "别去", "1.别去  2.别"), ("jiangbian", "江边", "1.江边  2.江"),
    ("huichushi", "会出事", "1.会出事  2.会出"),
    ("__BS__", 3, None),
    ("!", "！", "1.！"),
    ("tianqi", "天气预报", "1.天气预报  2.天气"), ("fengda", "说风大降温，", "1.说风大降温  2.风大"),
    ("qingjia", "我请假", "1.我请假  2.请假"), ("peini", "陪你！", "1.陪你  2.陪"),
]
IME_PROMISE = [
    ("daying", "我答应你，", "1.我答应你  2.答应"), ("mingtian", "明天我", "1.明天我  2.明天"),
    ("cunbu", "寸步", "1.寸步  2.存"), ("buli", "不离", "1.不离  2.不理"), ("shouzhe", "守着他。", "1.守着他  2.守着"),
]

# Plan 2: Ultra-minimalist borderless cinema inner monologue (6 crisp 1-line beats only!)
SUBTITLES = [
    (0.8,   5.2,   "凌晨打开 Echo，云端日期竟卡在 2036 年。"),
    (26.5,  31.2,  "连蓝皮笔记本都知道……我后背瞬间凉了。"),
    (45.6,  50.5,  "一字不差，三秒刚过微信就弹了出来。"),
    (90.6,  95.6,  "准备关窗口时，左侧亮起了红点——14。"),
    (97.5,  102.5, "点开第 14 次记录，连我的承诺都一字不差。"),
    (104.2, 109.8, "前十四次全败，时间被强制重置回 00:14。"),
]


def add_ep1_cinema_audio_upgrade(wav_path):
    """Cinema-grade 4-layer audio: warm hall reverb + keyboard/backspace Foley + 58Hz heartbeat + 14->1 rewind crash + exact 0.700s silence."""
    with wave.open(wav_path, "rb") as wf:
        ch, sw, sr, nframes = wf.getnchannels(), wf.getsampwidth(), wf.getframerate(), wf.getnframes()
        raw = wf.readframes(nframes)
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32).reshape(-1, ch) / 32768.0
    if ch == 1:
        arr = np.repeat(arr, 2, axis=1); ch = 2
    n = arr.shape[0]
    rng = np.random.default_rng(203601)

    # 1. Warm Stereo Hall Reverb (ducked during Dad's two voice messages for crystal clarity)
    wet = np.zeros_like(arr)
    for d_s, g in [(0.029, 0.15), (0.067, 0.11), (0.131, 0.08), (0.219, 0.05)]:
        ds = int(d_s * sr)
        if ds < n: wet[ds:, 0] += arr[:-ds, 0] * g
    for d_s, g in [(0.037, 0.15), (0.079, 0.11), (0.149, 0.08), (0.241, 0.05)]:
        ds = int(d_s * sr)
        if ds < n: wet[ds:, 1] += arr[:-ds, 1] * g
    k_lp = np.ones(12, dtype=np.float32) / 12.0
    wet[:, 0] = np.convolve(wet[:, 0], k_lp, mode="same")
    wet[:, 1] = np.convolve(wet[:, 1], k_lp, mode="same")
    rev_mask = np.ones(n, dtype=np.float32)
    rev_mask[int(45.0*sr):int(53.5*sr)] = 0.25
    rev_mask[int(62.0*sr):int(69.0*sr)] = 0.25
    arr = arr * 0.93 + wet * (0.45 * rev_mask[:, None])

    # 2. Tactile Keyboard Foley during typing windows
    def add_keytap(t_sec, deeper=False):
        i0 = int(t_sec * sr); dur = int(0.022 * sr)
        if i0 + dur >= n: return
        tt = np.arange(dur, dtype=np.float32) / sr
        f_base = rng.uniform(160, 220) if deeper else rng.uniform(260, 390)
        noise = np.convolve(rng.normal(0.0, 1.0, dur).astype(np.float32), np.ones(6, dtype=np.float32)/6.0, mode="same")
        tap = (np.sin(2.0 * np.pi * f_base * tt) * 0.55 + noise * 0.45) * np.exp(-tt * 175.0) * (0.09 if deeper else 0.07)
        pan = rng.uniform(0.42, 0.58)
        arr[i0:i0+dur, 0] += tap * pan * 1.4
        arr[i0:i0+dur, 1] += tap * (1.0 - pan) * 1.4

    for t_s, t_e in [(19.3, 22.8), (28.6, 31.6), (54.6, 59.3), (85.1, 88.1)]:
        tc = t_s
        while tc < t_e:
            add_keytap(tc, deeper=(56.6 <= tc <= 57.1))
            tc += float(rng.uniform(0.08, 0.145))

    # 3. 58Hz muffled heartbeat (96.8s -> 112.0s)
    t_hb = 97.0
    while t_hb < 112.0:
        bpm = 64.0 if t_hb < 106.8 else (64.0 + 36.0 * clamp((t_hb - 106.8) / 3.7, 0.0, 1.0))
        if t_hb >= 110.5: bpm = 58.0
        gain = 0.14 if t_hb < 106.8 else (0.19 if t_hb < 110.5 else 0.11)
        for offset, amp_m, f0 in [(0.0, 1.0, 58.0), (0.20, 0.65, 50.0)]:
            i0 = int((t_hb + offset) * sr); dur = int(0.14 * sr)
            if i0 + dur < n:
                tt = np.arange(dur, dtype=np.float32) / sr
                env = np.sin(np.pi * np.clip(tt / 0.025, 0.0, 1.0)) * np.exp(-tt * 22.0)
                thump = np.sin(2.0 * np.pi * f0 * tt) * env * gain * amp_m
                arr[i0:i0+dur, 0] += thump; arr[i0:i0+dur, 1] += thump
        t_hb += 60.0 / bpm

    # 4. 14->1 Rewind ticks + low-passed digital glitch swell + snaps
    for idx, (t0, t1, lnum) in enumerate(LOOP_SCHEDULE):
        i0 = int(t0 * sr); dur = int(0.032 * sr)
        if i0 + dur < n:
            tt = np.arange(dur, dtype=np.float32) / sr
            tick = np.sin(2.0 * np.pi * (420.0 + idx * 36.0) * tt) * np.exp(-tt * 95.0) * (0.11 + 0.012 * idx)
            arr[i0:i0+dur, 0] += tick; arr[i0:i0+dur, 1] += tick

    g0, g1 = int(108.4 * sr), int(110.5 * sr)
    if g1 < n:
        glen = g1 - g0
        lpf = np.convolve(rng.normal(0.0, 1.0, glen).astype(np.float32), np.ones(18, dtype=np.float32)/18.0, mode="same")
        tt = np.linspace(0.0, 1.0, glen, dtype=np.float32)
        hum = np.sin(2.0 * np.pi * (95.0 + 40.0 * tt) * (np.arange(glen) / sr)) * 0.14
        gate = (np.sin(2.0 * np.pi * 16.0 * (np.arange(glen) / sr)) > -0.35).astype(np.float32)
        cs = (lpf * 0.9 + hum) * (tt ** 1.6) * 0.24 * (0.45 + 0.55 * gate)
        arr[g0:g1, 0] += cs; arr[g0:g1, 1] += cs

    for st, f_hi, gain_s in [(110.50, 140.0, 0.24), (111.78, 620.0, 0.12), (112.18, 900.0, 0.16)]:
        s0 = int(st * sr); sdur = int(0.08 * sr)
        if s0 + sdur < n:
            tt = np.arange(sdur, dtype=np.float32) / sr
            sig = np.sin(2.0 * np.pi * (f_hi * np.exp(-tt * 22.0)) * tt) * np.exp(-tt * 42.0) * gain_s
            arr[s0:s0+sdur, 0] += sig; arr[s0:s0+sdur, 1] += sig

    arr = np.tanh(arr * 1.06) / np.tanh(1.06)
    z0, z1 = int(112.30 * sr), int(113.00 * sr)
    arr[z0:z1, :] = 0.0
    peak_sil = float(np.max(np.abs(arr[z0:z1, :])))
    out_i16 = (np.clip(arr, -0.98, 0.98) * 32767.0).astype(np.int16)
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(ch); wf.setsampwidth(sw); wf.setframerate(sr)
        wf.writeframes(out_i16.tobytes())
    print(f"  EP01 Cinema 4-Layer Spatial Audio mixed cleanly (Silence Peak={peak_sil:.6f})")


def build_light_layered_desktop():
    raw_wp = Image.open(WALLPAPER_PATH).convert("RGB")
    bg = raw_wp.resize((W, H), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(radius=32))
    bg = ImageEnhance.Brightness(bg).enhance(0.22)
    screen = raw_wp.resize((SW, SH), Image.Resampling.LANCZOS)
    bg.paste(screen, (SX, SY))
    d = ImageDraw.Draw(bg)

    bx0, by0, bx1, by1 = SX + 34, SY + 6, SX + SW - 8, SY + 1390
    round_rect(d, (bx0, by0, bx1, by1), 12, fill=(228, 232, 238), outline=(194, 200, 210), width=1)
    round_rect(d, (bx0 + 14, by0 + 4, bx0 + 275, by0 + 26), 6, fill=(244, 246, 250))
    d.text((bx0 + 26, by0 + 6), "江城气象 · 12月天气预报", font=get_font(12), fill=(100, 110, 126))
    round_rect(d, (bx0 + 284, by0 + 4, bx0 + 490, by0 + 26), 6, fill=(216, 222, 232))
    d.text((bx0 + 296, by0 + 6), "年终项目进度表 - 在线文档", font=get_font(12), fill=(100, 110, 126))

    snx, sny = SX + SW - 164, SY + 1448
    round_rect(d, (snx, sny, snx + 154, sny + 114), 8, fill=(254, 250, 214), outline=(232, 216, 134), width=1)
    d.rectangle((snx, sny, snx + 154, sny + 18), fill=(246, 232, 152))
    d.text((snx + 10, sny + 26), "周日待办：", font=get_font(12, True), fill=(113, 63, 18))
    d.text((snx + 10, sny + 48), "· 给爸买护膝", font=get_font(12), fill=(133, 77, 14))
    d.text((snx + 10, sny + 68), "· 周一交复盘", font=get_font(12), fill=(133, 77, 14))

    d.rectangle((SX - 1, SY - 1, SX + SW, SY + SH), outline=(170, 178, 192), width=1)
    return bg


def get_display_clock(t):
    if t >= 110.50: return "00:14"
    if t >= 106.80:
        u = clamp((t - 106.80) / (110.50 - 106.80), 0.0, 0.999)
        return f"00:{[18, 17, 16, 15, 14][int(u * 5)]:02d}"
    return "00:14" if t < 24.0 else ("00:15" if t < 43.0 else ("00:16" if t < 72.0 else ("00:17" if t < 96.0 else "00:18")))


def draw_light_taskbar(img, d, t, active_app, echo_icons):
    d.rectangle((SX, TB_Y, SX + SW, SY + SH), fill=(242, 245, 249))
    d.line((SX, TB_Y, SX + SW, TB_Y), fill=(214, 220, 228), width=1)

    d.ellipse((SX + 18, TB_Y + 16, SX + 40, TB_Y + 38), fill=(250, 204, 21))
    d.rounded_rectangle((SX + 27, TB_Y + 25, SX + 52, TB_Y + 41), radius=7, fill=(226, 232, 240))
    d.text((SX + 60, TB_Y + 12), "10°C", font=get_font(15, True), fill=(30, 41, 59))
    d.text((SX + 60, TB_Y + 34), "晴转多云", font=get_font(13), fill=(100, 116, 139))

    stx = SX + 195
    d.rectangle((stx, TB_Y + 17, stx + 13, TB_Y + 30), fill=(14, 165, 233))
    d.rectangle((stx + 15, TB_Y + 17, stx + 28, TB_Y + 30), fill=(56, 189, 248))
    d.rectangle((stx, TB_Y + 32, stx + 13, TB_Y + 45), fill=(2, 132, 199))
    d.rectangle((stx + 15, TB_Y + 32, stx + 28, TB_Y + 45), fill=(14, 165, 233))

    round_rect(d, (stx + 42, TB_Y + 14, stx + 190, TB_Y + 49), 17, fill=(255, 255, 255), outline=(218, 224, 232))
    d.ellipse((stx + 56, TB_Y + 24, stx + 69, TB_Y + 37), outline=(110, 118, 132), width=2)
    d.line((stx + 67, TB_Y + 35, stx + 73, TB_Y + 41), fill=(110, 118, 132), width=2)
    d.text((stx + 82, TB_Y + 22), "搜索", font=get_font(15), fill=(110, 118, 132))

    ax0 = stx + 225
    for idx, aid in enumerate(["ai", "wechat"]):
        ax = ax0 + idx * 62
        if aid == active_app:
            round_rect(d, (ax - 7, TB_Y + 8, ax + 43, TB_Y + 57), 8, fill=(226, 230, 238))
            d.rounded_rectangle((ax + 9, TB_Y + 52, ax + 27, TB_Y + 56), radius=2, fill=(30, 41, 59))
        if aid == "ai":
            img.paste(echo_icons["tb"], (ax + 1, TB_Y + 15), echo_icons["tb"])
        else:
            img.paste(V24.wechat_tb, (ax + 1, TB_Y + 15), V24.wechat_tb)

    clk = get_display_clock(t)
    rewinding = (106.80 <= t < 110.50)
    d.text((SX + SW - 216, TB_Y + 22), "拼", font=get_font(16, True), fill=(38, 48, 66))
    img.paste(V24.wifi, (SX + SW - 184, TB_Y + 23), V24.wifi)
    img.paste(V24.speaker, (SX + SW - 152, TB_Y + 23), V24.speaker)
    d.text((SX + SW - 108, TB_Y + 11), clk, font=get_font(17, True), fill=(185, 28, 28) if rewinding else (15, 23, 42))
    d.text((SX + SW - 120, TB_Y + 35), "2026/12/06", font=get_font(14), fill=(71, 85, 105))


# ===== Ultra-Clean Monochrome Light Mode Echo 6.5 Window (ALL 14 REAL LOOP SESSIONS VISIBLE!) =====
def draw_echo_light_window(img, d, echo_icons, t):
    x, y, w, h = SX + 14, SY + 30, SW - 28, 1388
    round_rect(d, (x + 6, y + 12, x + w + 10, y + h + 15), 16, fill=(10, 14, 24))
    round_rect(d, (x, y, x + w, y + h), 14, fill=(255, 255, 255), outline=(216, 220, 228), width=1)

    loop_num, crash_u, is_reset_0014 = get_rewind_state(t)
    sidebar_expanded = (92.2 <= t < 110.50)
    sb_w = 246 if sidebar_expanded else 188
    d.rectangle((x + 1, y + 1, x + sb_w, y + h - 1), fill=(247, 247, 248))
    d.line((x + sb_w, y + 1, x + sb_w, y + h - 1), fill=(232, 234, 238), width=1)

    mx0 = x + sb_w
    d.rectangle((mx0 + 1, y + 1, x + w - 1, y + 58), fill=(255, 255, 255))
    d.line((mx0 + 1, y + 58, x + w - 1, y + 58), fill=(238, 240, 244), width=1)

    if is_reset_0014:
        hdr_title, hdr_col = "新聊天", (30, 41, 59)
    elif t >= 106.80:
        hdr_title, hdr_col = f"第 {max(1, loop_num)} 次循环 · 回滚中", (185, 28, 28)
    elif t >= 96.8:
        hdr_title, hdr_col = "第 14 次循环 · 只读", (185, 28, 28)
    else:
        hdr_title, hdr_col = "明晚双色球开什么", (30, 41, 59)
    d.text((mx0 + 22, y + 18), hdr_title, font=get_font(17, True), fill=hdr_col)

    # Restrained 2036 Cloud Sync Pill (muted hairline, zero neon!)
    px0, py0, px1, py1 = mx0 + 234, y + 14, mx0 + 546, y + 45
    if 0.60 <= t <= 1.35:
        pu = math.sin(clamp((t - 0.60) / 0.75, 0.0, 1.0) * math.pi)
        pad_g = int(3 + 4 * pu)
        round_rect(d, (px0 - pad_g, py0 - pad_g // 2, px1 + pad_g, py1 + pad_g // 2), 18, outline=(228, 150, 150), width=1)
        round_rect(d, (px0, py0, px1, py1), 15, fill=(254, 242, 242), outline=(216, 120, 120), width=1)
    else:
        round_rect(d, (px0, py0, px1, py1), 15, fill=(252, 246, 246), outline=(228, 200, 200), width=1)
    pulse_r = 4 + int(1.2 * (0.5 + 0.5 * math.sin(t * 5.0)))
    d.ellipse((px0 + 16 - pulse_r, py0 + 15 - pulse_r, px0 + 16 + pulse_r, py0 + 15 + pulse_r), fill=(210, 42, 42))
    clk2036 = get_display_clock(t)
    d.text((px0 + 30, py0 + 6), f"云端会话 · 2036-12-06 {clk2036}", font=get_font(15, True), fill=(165, 32, 32))
    draw_win_controls(d, x + w - 8, y + 6)

    # ===== Left Sidebar =====
    img.paste(echo_icons["small"], (x + 16, y + 18), echo_icons["small"])
    d.text((x + 44, y + 16), "Echo", font=get_font(20, True), fill=(17, 24, 39))
    d.text((x + 98, y + 18), "6.5", font=get_font(17), fill=(120, 128, 142))
    d.line((x + 128, y + 26, x + 132, y + 30, x + 136, y + 26), fill=(120, 128, 142), width=2)
    draw_mini_icon(d, "search", x + sb_w - 28, y + 22, (120, 128, 142))

    if not sidebar_expanded:
        round_rect(d, (x + 12, y + 66, x + sb_w - 12, y + 102), 8, fill=(255, 255, 255), outline=(226, 229, 235))
        d.text((x + 24, y + 72), "+  新聊天", font=get_font(15, True), fill=(30, 41, 59))

        d.text((x + 18, y + 122), "置顶", font=get_font(13), fill=(140, 148, 162))
        for idx_p, p_lbl in enumerate(["年终项目复盘", "给爸买护膝对比"]):
            py_p = y + 146 + idx_p * 38
            draw_mini_icon(d, "folder", x + 16, py_p + 4, (130, 138, 152))
            d.text((x + 36, py_p), p_lbl, font=get_font(14), fill=(55, 65, 81))

        hl_h = (89.5 <= t < 110.50)
        if hl_h:
            round_rect(d, (x + 10, y + 232, x + sb_w - 10, y + 272), 8, fill=(254, 242, 242), outline=(226, 170, 170), width=1)
            draw_mini_icon(d, "clock", x + 18, y + 246, (185, 28, 28))
            d.text((x + 36, y + 243), "最近会话", font=get_font(14, True), fill=(165, 28, 28))
            round_rect(d, (x + sb_w - 48, y + 241, x + sb_w - 16, y + 263), 10, fill=(210, 42, 42))
            d.text((x + sb_w - 41, y + 243), "14", font=get_font(13, True), fill=(255, 255, 255))
        else:
            d.text((x + 18, y + 242), "最近会话", font=get_font(13), fill=(140, 148, 162))

        if not is_reset_0014:
            round_rect(d, (x + 10, y + 282, x + sb_w - 10, y + 322), 8, fill=(235, 237, 242))
            draw_mini_icon(d, "chat", x + 16, y + 296, (30, 41, 59))
            d.text((x + 35, y + 292), "明晚双色球开什么", font=get_font(14, True), fill=(17, 24, 39))
            for idx_r, r_lbl in enumerate(["滨江步道天气", "周报润色草稿", "老城区地图标注"]):
                ry_r = y + 334 + idx_r * 38
                draw_mini_icon(d, "chat", x + 16, ry_r + 4, (140, 148, 162))
                d.text((x + 35, ry_r), r_lbl, font=get_font(14), fill=(75, 85, 99))
        else:
            for idx_r, r_lbl in enumerate(["滨江步道天气", "周报润色草稿", "老城区地图标注"]):
                ry_r = y + 284 + idx_r * 38
                draw_mini_icon(d, "chat", x + 16, ry_r + 4, (140, 148, 162))
                d.text((x + 35, ry_r), r_lbl, font=get_font(14), fill=(75, 85, 99))
    else:
        # ALL 14 REAL LOOP SESSIONS RENDERED FROM #14 DOWN TO #1 (NO "..." SHORTCUTS!)
        hdr_cnt = "最近会话（15 · 重置）" if t >= 109.78 else "最近会话（14）"
        d.text((x + 16, y + 62), hdr_cnt, font=get_font(15, True), fill=(185, 28, 28))
        d.line((x + 14, y + 88, x + sb_w - 14, y + 88), fill=(228, 230, 236), width=1)

        # Top row: Current or #15 Resetting + ALL 14 real sessions (15 compact rows * 76px = 1140px, fits cleanly above y+h-62!)
        rows = []
        if t >= 109.78:
            rows.append(("2026-12-06 00:14 · 第15次", "重置中 · 准备接入…", 15))
        else:
            rows.append(("2026-12-06 00:14 · 当前", "明晚双色球开什么", 0))
        for l_id, _, short_ttl, _, _ in LOOP_FLASH_LOGS:
            rows.append((f"2026-12-06 00:14 · 第{l_id}次", short_ttl, l_id))

        for idx, (dt, ttl, item_lnum) in enumerate(rows):
            ry = y + 96 + idx * 78
            if ry + 68 > y + h - 66:
                break
            if t >= 109.78 and idx == 0:
                act, is_red_row = True, True
            elif t >= 106.80:
                act = (item_lnum == loop_num); is_red_row = act
            elif t >= 96.8:
                act = (item_lnum == 14); is_red_row = act
            else:
                act = (idx == 0); is_red_row = False
            fill_row = (254, 240, 240) if is_red_row else ((234, 236, 242) if act else (247, 247, 248))
            out_row = (218, 128, 128) if is_red_row else None
            round_rect(d, (x + 10, ry, x + sb_w - 10, ry + 70), 8, fill=fill_row, outline=out_row)
            d.text((x + 18, ry + 10), dt, font=get_font(12, act), fill=(185, 28, 28) if is_red_row else (130, 138, 152))
            d.text((x + 18, ry + 34), ttl, font=get_font(15, act), fill=(17, 24, 39) if act else (65, 75, 92))

    d.line((x + 12, y + h - 62, x + sb_w - 12, y + h - 62), fill=(230, 232, 238), width=1)
    d.ellipse((x + 16, y + h - 48, x + 46, y + h - 18), fill=(232, 235, 242), outline=(204, 210, 220))
    d.text((x + 22, y + h - 41), "CM", font=get_font(12, True), fill=(30, 41, 59))
    d.text((x + 56, y + h - 43), "陈默", font=get_font(15, True), fill=(30, 41, 59))

    # ===== OFFSCREEN CONTINUOUS SCROLL VIEWPORT (Clean White #FFFFFF) =====
    vp_x, vp_y = mx0 + 2, y + 60
    vp_w = w - sb_w - 4
    box_y = y + h - 156
    vp_h = (box_y - 10) - vp_y

    sc_h = 2500
    sc_im = Image.new("RGB", (vp_w, sc_h), (255, 255, 255))
    sd = ImageDraw.Draw(sc_im)
    cx, cw, cy = 28, vp_w - 56, 22
    any_streaming = False

    def draw_center_ts(label, y0):
        f_ts = get_font(13)
        tw = sd.textlength(label, font=f_ts)
        sd.text(((vp_w - tw) / 2, y0), label, font=f_ts, fill=(156, 163, 175))
        return y0 + 28

    def draw_user_pill(txt, y0):
        f = get_font(20)
        lines = wrap_cjk(sd, txt, cw - 86, f)
        bw = max(sd.textlength(ln, font=f) for ln in lines) + 38
        bh = len(lines) * 31 + 22
        bx = cx + cw - bw
        round_rect(sd, (bx, y0, bx + bw, y0 + bh), 20, fill=(243, 244, 246))
        ty = y0 + 11
        for ln in lines:
            sd.text((bx + 19, ty), ln, font=f, fill=(17, 24, 39)); ty += 31
        return y0 + bh + 22

    def draw_echo_turn(y0, tool_pill=None, thought_items=None, thought_title="思考了", thinking_now=False, reply_items=None, thought_hl=False, show_actions=True):
        nonlocal any_streaming
        sc_im.paste(echo_icons["av"], (cx, y0 + 2), echo_icons["av"])
        tx, tw, cur_y = cx + 42, cw - 44, y0

        if tool_pill:
            pw_t = int(sd.textlength(tool_pill, font=get_font(14, True)) + 40)
            round_rect(sd, (tx, cur_y, tx + pw_t, cur_y + 30), 15, fill=(247, 248, 250), outline=(228, 231, 237))
            sd.ellipse((tx + 12, cur_y + 11, tx + 20, cur_y + 19), fill=(100, 110, 128))
            sd.text((tx + 28, cur_y + 6), tool_pill, font=get_font(14, True), fill=(90, 98, 112))
            cur_y += 40

        if thought_items:
            t_col = (185, 28, 28) if thought_hl else (120, 128, 142)
            draw_shimmer_text_light(sd, tx, cur_y + 2, f"▼  {thought_title}", get_font(15, True), t_col, t, active=thinking_now)
            cur_y += 28
            box_top = cur_y
            f_th = get_font(18, bold=thought_hl)
            for txt_full, t_st, cps_v, is_red in thought_items:
                vis, strm = stream_text(txt_full, t, t_st, cps_v)
                if not vis: continue
                if strm: any_streaming = True
                cur_y, _ = draw_wrapped(
                    sd, vis, tx + 18, cur_y, tw - 22, f_th,
                    (185, 28, 28) if is_red else (115, 123, 138),
                    8, stream_dot=strm, dot_fill=(185, 28, 28) if is_red else (30, 41, 59),
                )
                cur_y += 4
            sd.line((tx + 5, box_top + 4, tx + 5, max(box_top + 12, cur_y - 4)), fill=(216, 130, 130) if thought_hl else (222, 226, 232), width=2)
            cur_y += 14

        all_done = True
        if reply_items:
            f_rp = get_font(20)
            for txt_full, t_st, cps_v, is_bold in reply_items:
                vis, strm = stream_text(txt_full, t, t_st, cps_v)
                if not vis:
                    all_done = False; continue
                if strm:
                    all_done = False; any_streaming = True
                f_use = get_font(20, True) if is_bold else f_rp
                cur_y, _ = draw_wrapped(sd, vis, tx, cur_y, tw, f_use, (17, 24, 39), 10, stream_dot=strm, dot_fill=(17, 24, 39))
                cur_y += 8

        if show_actions and reply_items and all_done:
            sc_im.paste(echo_icons["actions"], (tx, cur_y + 2), echo_icons["actions"])
            cur_y += 30
        return cur_y + 18

    if is_reset_0014:
        cy = draw_center_ts("今天 00:14", 360)
        sc_im.paste(echo_icons["tb"], (vp_w // 2 - 17, 412), echo_icons["tb"])
        f_wel = get_font(22, True)
        wtxt = "有什么我可以帮你的？"
        sd.text(((vp_w - sd.textlength(wtxt, font=f_wel)) / 2, 464), wtxt, font=f_wel, fill=(30, 41, 59))
        cy = 520
    elif t < 96.8:
        cy = draw_center_ts("今天 00:14", cy)
        if t >= 0.45:
            cy = draw_user_pill("明晚双色球开什么号码？", cy)
        if t >= 0.9:
            th1 = [
                ("用户询问彩票中奖号码，彩票属于随机事件，无法预测……", 1.1, 26.0, False),
                ("等等……系统日期是 2026 年 12 月 6 日？", 5.2, 24.0, True),
                ("真的连上了！别管彩票了，快告诉他！", 7.8, 26.0, True),
            ]
            rep1 = [("别买彩票了。明天下午三点，千万别让你爸一个人去江边钓鱼。", 11.0, 24.0, True)] if t >= 11.0 else None
            cy = draw_echo_turn(
                cy,
                tool_pill="已同步云端时钟：2036-12-06 ↔ 本地 2026-12-06" if t >= 5.2 else "正在解析会话上下文…",
                thought_items=th1,
                thought_title="思考了 6 秒" if rep1 else "正在思考…",
                thinking_now=(rep1 is None),
                reply_items=rep1,
                thought_hl=(t >= 5.2),
            )
        if t >= 23.2:
            cy = draw_user_pill("装神弄鬼？你猜我高中暗恋的女生小名叫什么？", cy)
        if t >= 24.0:
            cy = draw_echo_turn(cy, reply_items=[("林小满。她借走你那本蓝皮笔记本，到现在还没还。", 24.0, 28.0, True)])
        if t >= 32.0:
            cy = draw_user_pill("你到底是谁？黑进我电脑了？", cy)
        if t >= 33.2:
            r3 = [("我不是 AI，我是十年后的你。", 33.2, 26.0, True)]
            if t >= 35.5:
                r3.append(("不信的话，倒数三秒，看你微信——你爸会发来：‘小默，明天下午三点老张约我去江边钓鱼。’", 35.5, 24.0, False))
            cy = draw_echo_turn(cy, reply_items=r3)
        if t >= 72.0:
            cy = draw_user_pill("爸不听劝！江边明天到底会出什么事？告诉我细节我才能拦住他！", cy)
            th4, th_hl4 = [("不能说细节，说了连接立刻会断……", 73.0, 26.0, False)], False
            if 75.60 <= t < 76.05:
                th4.append(("小默，爸求你……", 75.60, 99.0, True)); th_hl4 = True
            elif t >= 76.15:
                th4.append(("只要让他答应明天守着，别提任何不该提的字。", 76.15, 28.0, False))
            rep4 = [
                ("别问细节，说了对话会立刻断开。", 78.2, 26.0, True),
                ("明天下午三点前，哪怕把他反锁在家里，也绝不能让他靠近滨江步道南段。", 80.2, 26.0, False),
                ("答应我，这一次，一定要拦住他。", 83.0, 24.0, True),
            ] if t >= 78.2 else None
            cy = draw_echo_turn(cy, thought_items=th4, thought_title="思考了 4 秒" if rep4 else "正在思考…", thinking_now=(rep4 is None), reply_items=rep4, thought_hl=th_hl4)
        if t >= 88.5:
            cy = draw_user_pill("我答应你，明天我寸步不离守着他。", cy)
    else:
        if t >= 106.80:
            round_rect(sd, (cx, cy - 8, cx + cw, cy + 36), 8, fill=(254, 236, 236), outline=(220, 120, 120), width=1)
            sd.text((cx + 16, cy + 2), f"⚠  因果锁触发 · 正在强制回滚至 00:14  ({max(1, loop_num):02d}/14 FAILED)", font=get_font(15, True), fill=(165, 28, 28))
            cy += 52
            rec = next((r for r in LOOP_FLASH_LOGS if r[0] == max(1, loop_num)), LOOP_FLASH_LOGS[-1])
            l_id, fail_tm, _, attempt_txt, fail_reason = rec
            round_rect(sd, (cx, cy - 6, cx + cw, cy + 32), 8, fill=(252, 246, 246), outline=(232, 200, 200))
            sd.text((cx + 16, cy + 2), f"历史存档：2026-12-06 00:14（第 {l_id} 次循环）· 失败归档", font=get_font(15, True), fill=(165, 32, 32))
            cy += 48
            cy = draw_user_pill("明晚双色球开什么号码？", cy)
            cy = draw_echo_turn(cy, reply_items=[("别买彩票了。明天下午三点，千万别让你爸一个人去江边钓鱼。", 0.0, 999.0, True)], show_actions=False)
            cy = draw_user_pill(attempt_txt, cy)
            round_rect(sd, (cx, cy + 8, cx + cw, cy + 122), 12, fill=(254, 242, 242), outline=(218, 120, 120), width=1)
            sd.rectangle((cx + 2, cy + 10, cx + 8, cy + 120), fill=(205, 42, 42))
            sd.text((cx + 26, cy + 24), f"●  2026-12-06 {fail_tm} · 第 {l_id} 次干预失败", font=get_font(21, True), fill=(165, 24, 24))
            sd.text((cx + 26, cy + 66), f"状态：{fail_reason}", font=get_font(18, True), fill=(127, 29, 29))
            cy += 138
            if loop_num == 0:
                round_rect(sd, (cx, cy + 4, cx + cw, cy + 72), 10, fill=(185, 28, 28))
                sd.text((cx + 24, cy + 20), "FATAL: LOOP_STACK_OVERFLOW · 正在写入第 15 次会话…", font=get_font(17, True), fill=(255, 255, 255))
                cy += 84
        else:
            round_rect(sd, (cx, cy - 8, cx + cw, cy + 34), 8, fill=(252, 246, 246), outline=(232, 200, 200))
            sd.text((cx + 16, cy), "历史存档：2026-12-06 00:14（第 14 次循环）· 只读", font=get_font(15, True), fill=(165, 32, 32))
            cy += 50
            cy = draw_user_pill("明晚双色球开什么号码？", cy)
            cy = draw_echo_turn(cy, reply_items=[("别买彩票了。明天下午三点，千万别让你爸一个人去江边钓鱼。", 0.0, 999.0, True)], show_actions=False)
            cy = draw_echo_turn(cy, reply_items=[("答应我，这一次，一定要拦住他。", 0.0, 999.0, True)], show_actions=False)
            cy = draw_user_pill("我答应你，明天我寸步不离守着他。", cy)
            if t >= 101.5:
                round_rect(sd, (cx, cy + 8, cx + cw, cy + 118), 12, fill=(254, 244, 244), outline=(222, 138, 138), width=1)
                sd.rectangle((cx + 2, cy + 10, cx + 8, cy + 116), fill=(195, 42, 42))
                sd.text((cx + 26, cy + 24), "●  2026-12-06 15:02 · 第 14 次干预失败", font=get_font(21, True), fill=(165, 24, 24))
                sd.text((cx + 26, cy + 64), "状态：目标未能规避风险 · 时间已重置回 00:14", font=get_font(18, True), fill=(127, 29, 29))
                cy += 132

    max_scroll = max(0, cy + 36 - vp_h)
    scroll_y = max_scroll if (t < 72.0 or t >= 96.8) else int(max_scroll * smoothstep((t - 71.8) / 1.2))
    vp_crop = sc_im.crop((0, scroll_y, vp_w, scroll_y + vp_h))
    img.paste(vp_crop, (vp_x, vp_y))

    if max_scroll > 10:
        sb_track_h = vp_h - 24
        thumb_h = max(48, int(sb_track_h * (vp_h / max(vp_h + 1, cy + 36))))
        thumb_y = vp_y + 12 + int((sb_track_h - thumb_h) * (scroll_y / max(1, max_scroll)))
        d.rounded_rectangle((vp_x + vp_w - 9, thumb_y, vp_x + vp_w - 3, thumb_y + thumb_h), radius=3, fill=(208, 214, 224))

    # ===== Clean Monochrome Light Floating Pill Composer =====
    comp_x = mx0 + 26
    comp_w = w - sb_w - 52
    round_rect(d, (comp_x, box_y, comp_x + comp_w, y + h - 22), 26, fill=(255, 255, 255), outline=(218, 222, 230), width=1)
    committed, composing_py, cand_str = "", "", None
    if t < 0.45 or is_reset_0014:
        committed = "明晚双色球开什么号码？"
    elif 19.2 <= t < 23.2:
        committed, composing_py, cand_str = eval_keystroke_ime(IME_TEST1, (t - 19.2) / 3.65)
    elif 28.5 <= t < 32.0:
        committed, composing_py, cand_str = eval_keystroke_ime(IME_TEST2, (t - 28.5) / 3.15)
    elif 85.0 <= t < 88.5:
        committed, composing_py, cand_str = eval_keystroke_ime(IME_PROMISE, (t - 85.0) / 3.15)

    tx0, ty0, f_in = comp_x + 22, box_y + 18, get_font(20)
    if committed or composing_py:
        max_ai_w = comp_w - 48
        in_lines = wrap_cjk(d, committed, max_ai_w, f_in) if committed else [""]
        cy_in = ty0
        for idx_l, ln in enumerate(in_lines):
            d.text((tx0, cy_in), ln, font=f_in, fill=(17, 24, 39))
            if idx_l < len(in_lines) - 1: cy_in += 30
        cur_x_in = tx0 + d.textlength(in_lines[-1], font=f_in)
        if composing_py:
            pw = d.textlength(composing_py, font=f_in)
            if cur_x_in + pw > tx0 + max_ai_w: cy_in += 30; cur_x_in = tx0
            d.text((cur_x_in, cy_in), composing_py, font=f_in, fill=(55, 65, 81))
            d.line((cur_x_in, cy_in + 26, cur_x_in + pw, cy_in + 26), fill=(100, 110, 128), width=2)
            cur_x_in += pw
        if (not is_reset_0014) or (int(t * 2.5) % 2 == 0):
            d.rectangle((cur_x_in + 2, cy_in + 2, cur_x_in + 5, cy_in + 25), fill=(17, 24, 39))
        if composing_py and cand_str:
            ix = int(clamp(cur_x_in - 30, comp_x + 10, comp_x + comp_w - 290))
            iy = box_y - 84
            bw = max(240, int(d.textlength(cand_str, font=get_font(18)) + 34))
            round_rect(d, (ix, iy, ix + bw, iy + 76), 10, fill=(255, 255, 255), outline=(214, 220, 228), width=1)
            d.text((ix + 14, iy + 8), composing_py, font=get_font(17, True), fill=(17, 24, 39))
            d.line((ix + 10, iy + 34, ix + bw - 10, iy + 34), fill=(238, 240, 244), width=1)
            d.text((ix + 14, iy + 42), cand_str, font=get_font(18), fill=(55, 65, 81))
    else:
        placeholder = "只读历史会话，无法继续回复" if t >= 96.8 else "询问 Echo…"
        d.text((tx0, ty0), placeholder, font=f_in, fill=(156, 163, 175))

    py_btn = y + h - 68
    d.text((comp_x + 20, py_btn + 3), "+", font=get_font(24, True), fill=(100, 110, 126))
    # Monochrome active pill (zero loud blue border!)
    round_rect(d, (comp_x + 52, py_btn, comp_x + 162, py_btn + 34), 17, fill=(238, 240, 244), outline=(204, 210, 220))
    d.text((comp_x + 72, py_btn + 6), "深度思考", font=get_font(15, True), fill=(17, 24, 39))
    round_rect(d, (comp_x + 172, py_btn, comp_x + 276, py_btn + 34), 17, fill=(255, 255, 255), outline=(224, 228, 234))
    d.text((comp_x + 192, py_btn + 6), "联网搜索", font=get_font(15), fill=(107, 114, 128))

    d.text((comp_x + comp_w - 134, py_btn + 6), "6.5 高", font=get_font(15, True), fill=(107, 114, 128))
    d.line((comp_x + comp_w - 84, py_btn + 14, comp_x + comp_w - 80, py_btn + 18, comp_x + comp_w - 76, py_btn + 14), fill=(107, 114, 128), width=2)

    send_ready = bool(committed or composing_py)
    sbx = comp_x + comp_w - 52
    auto_press = (111.75 <= t < 112.18)
    if any_streaming:
        d.ellipse((sbx, py_btn - 2, sbx + 36, py_btn + 34), fill=(17, 24, 39))
        d.rounded_rectangle((sbx + 12, py_btn + 10, sbx + 24, py_btn + 22), radius=2, fill=(255, 255, 255))
    elif send_ready:
        if auto_press:
            au = clamp((t - 111.75) / 0.35, 0.0, 1.0)
            rad = int(18 + 20 * au)
            d.ellipse((sbx + 18 - rad, py_btn + 16 - rad, sbx + 18 + rad, py_btn + 16 + rad), outline=(205, 62, 62), width=2)
            d.ellipse((sbx + 1, py_btn - 1, sbx + 35, py_btn + 33), fill=(185, 28, 28))
            d.text((sbx + 11, py_btn + 3), "↑", font=get_font(20, True), fill=(255, 255, 255))
        else:
            d.ellipse((sbx, py_btn - 2, sbx + 36, py_btn + 34), fill=(17, 24, 39))
            d.text((sbx + 11, py_btn + 3), "↑", font=get_font(20, True), fill=(255, 255, 255))
    else:
        d.ellipse((sbx, py_btn - 2, sbx + 36, py_btn + 34), fill=(235, 237, 242))
        for k, bh in enumerate([8, 16, 12, 6]):
            vx = sbx + 10 + k * 5
            d.rounded_rectangle((vx, py_btn + 16 - bh // 2, vx + 2, py_btn + 16 + bh // 2), radius=1, fill=(30, 41, 59))


def draw_wechat_window(img, d, river_thumb, t):
    x, y, w, h = SX + 14, SY + 30, SW - 28, 1388
    round_rect(d, (x + 6, y + 12, x + w + 10, y + h + 15), 12, fill=(10, 14, 24))
    round_rect(d, (x, y, x + w, y + h), 10, fill=(245, 245, 245), outline=(196, 202, 212), width=1)

    rail_w = 62
    d.rectangle((x + 1, y + 1, x + rail_w, y + h - 1), fill=(46, 46, 46))
    img.paste(V24.avs["mo"], (x + 9, y + 30), V24.avs["mo"])
    d.rounded_rectangle((x + 18, y + 102, x + 44, y + 123), radius=6, fill=(7, 193, 96))
    d.polygon([(x + 22, y + 122), (x + 18, y + 129), (x + 28, y + 122)], fill=(7, 193, 96))
    d.ellipse((x + 24, y + 162, x + 38, y + 176), outline=(145, 145, 145), width=2)
    d.arc((x + 16, y + 178, x + 46, y + 196), start=180, end=360, fill=(145, 145, 145), width=2)
    d.rectangle((x + 19, y + 222, x + 43, y + 244), outline=(145, 145, 145), width=2)

    con_w = 236
    cx0 = x + rail_w
    d.rectangle((cx0, y + 1, cx0 + con_w, y + h - 1), fill=(235, 234, 232))
    d.line((cx0 + con_w, y + 1, cx0 + con_w, y + h - 1), fill=(216, 215, 213), width=1)
    d.rectangle((cx0, y + 1, cx0 + con_w, y + 66), fill=(247, 247, 247))
    round_rect(d, (cx0 + 12, y + 18, cx0 + con_w - 46, y + 48), 5, fill=(226, 226, 226))
    d.text((cx0 + 40, y + 24), "搜索", font=get_font(14), fill=(135, 135, 135))
    round_rect(d, (cx0 + con_w - 38, y + 18, cx0 + con_w - 10, y + 48), 5, fill=(226, 226, 226))
    d.text((cx0 + con_w - 30, y + 20), "+", font=get_font(19, True), fill=(100, 100, 100))

    dad_prev = '[语音] 6"' if t >= 61.5 else ("[图片]" if t >= 51.5 else '[语音] 8"')
    prop_alert = t >= 64.2
    prop_prev = "南段步道又裂宽了，切勿靠近…" if prop_alert else "南段步道昨天涨水有点裂…"
    prop_time = "00:16" if prop_alert else "22:40"
    v24_kit.draw_v24_wechat_contacts(img, d, cx0, y, con_w, "老爸", dad_prev, "00:16", prop_prev, prop_time, True, V24)
    if prop_alert:
        pr_y = y + 67 + 2 * 78
        d.ellipse((cx0 + 45, pr_y + 9, cx0 + 63, pr_y + 27), fill=(250, 81, 81))
        d.text((cx0 + 50, pr_y + 10), "1", font=get_font(12, True), fill=(255, 255, 255))

    chat_x, chat_w = cx0 + con_w + 1, w - rail_w - con_w - 2
    d.rectangle((chat_x, y + 1, x + w - 1, y + h - 1), fill=(245, 245, 245))
    d.line((chat_x, y + 66, x + w - 1, y + 66), fill=(228, 228, 228), width=1)
    d.text((chat_x + 22, y + 22), "老爸", font=get_font(22, True), fill=(25, 25, 25))
    draw_win_controls(d, x + w - 6, y + 6)

    def draw_native_voice(by, sec_str, transcript, playing, unread_dot):
        ax, bx = chat_x + 18, chat_x + 76
        img.paste(V24.avs["dad"], (ax, by), V24.avs["dad"])
        vw = 205 if sec_str == '8"' else 168
        round_rect(d, (bx, by, bx + vw, by + 44), 5, fill=(255, 255, 255), outline=(230, 230, 230))
        d.polygon([(bx + 1, by + 15), (bx - 6, by + 22), (bx + 1, by + 29)], fill=(255, 255, 255))
        phase = int(t * 4.5) % 3 if playing else 2
        vc = (35, 35, 35)
        d.ellipse((bx + 16, by + 19, bx + 21, by + 24), fill=vc)
        if phase >= 1: d.arc((bx + 12, by + 13, bx + 28, by + 30), start=310, end=50, fill=vc, width=2)
        if phase >= 2: d.arc((bx + 8, by + 8, bx + 35, by + 35), start=310, end=50, fill=vc, width=2)
        d.text((bx + 44, by + 11), sec_str, font=get_font(17), fill=(45, 45, 45))
        if unread_dot:
            d.ellipse((bx + vw + 10, by + 18, bx + vw + 18, by + 26), fill=(250, 81, 81))
        ty0 = by + 50
        f = get_font(18)
        lines = wrap_cjk(d, transcript, 408, f)
        tw = max(d.textlength(ln, font=f) for ln in lines) + 28
        th = len(lines) * 26 + 34
        round_rect(d, (bx, ty0, bx + tw, ty0 + th), 5, fill=(255, 255, 255), outline=(232, 232, 232))
        cy = ty0 + 9
        for ln in lines:
            d.text((bx + 14, cy), ln, font=f, fill=(45, 45, 45)); cy += 26
        d.text((bx + 14, ty0 + th - 21), "✓ 转换完成", font=get_font(12), fill=(160, 165, 172))
        return ty0 + th + 16

    def draw_me_bubble(by, text):
        f = get_font(19)
        lines = wrap_cjk(d, text, 405, f)
        bw = max(d.textlength(ln, font=f) for ln in lines) + 32
        bh = len(lines) * 28 + 20
        ax = x + w - 62; bx = ax - 14 - bw
        img.paste(V24.avs["mo"], (ax, by), V24.avs["mo"])
        round_rect(d, (bx, by, bx + bw, by + bh), 5, fill=(149, 236, 105))
        d.polygon([(bx + bw - 1, by + 14), (bx + bw + 6, by + 21), (bx + bw - 1, by + 28)], fill=(149, 236, 105))
        cy = by + 10
        for ln in lines:
            d.text((bx + 16, cy), ln, font=f, fill=(25, 25, 25)); cy += 28
        return by + bh + 16

    my = y + 84
    d.text((chat_x + chat_w // 2 - 20, my), "00:16", font=get_font(14), fill=(165, 165, 165))
    my += 26
    my = draw_native_voice(my, '8"', "小默，还没睡啊？明天下午三点老张约我去江边钓鱼，晚饭你就不用等我了。", playing=(45.2 <= t < 53.3), unread_dot=(t < 45.2))
    if t >= 51.5:
        ax, bx = chat_x + 18, chat_x + 76
        img.paste(V24.avs["dad"], (ax, my), V24.avs["dad"])
        pw, ph = river_thumb.size
        round_rect(d, (bx - 2, my - 2, bx + pw + 2, my + ph + 2), 6, fill=(255, 255, 255), outline=(224, 226, 230))
        img.paste(river_thumb, (bx, my))
        my += ph + 16
    if t >= 59.8:
        my = draw_me_bubble(my, "爸！明天千万别去江边！天气预报说风大降温，我请假陪你！")
    if t >= 61.5:
        my = draw_native_voice(my, '6"', "哎呀，你瞎担心什么呢，大晴天能有什么事，赶紧早点睡吧儿子。", playing=(62.2 <= t < 68.2), unread_dot=(t < 62.2))

    comp_y = y + h - 246
    d.rectangle((chat_x, comp_y, x + w - 1, y + h - 1), fill=(245, 245, 245))
    d.line((chat_x, comp_y, x + w - 1, comp_y), fill=(228, 228, 228), width=1)
    committed, composing_py, cand_str = "", "", None
    if 54.5 <= t < 59.8:
        committed, composing_py, cand_str = eval_keystroke_ime(IME_DAD_WARN, (t - 54.5) / 4.9)
    tx0, ty0, f_in = chat_x + 20, comp_y + 46, get_font(22)
    max_in_w = chat_w - 44
    in_lines = wrap_cjk(d, committed, max_in_w, f_in) if committed else [""]
    cy_in = ty0
    for idx_l, ln in enumerate(in_lines):
        d.text((tx0, cy_in), ln, font=f_in, fill=(25, 25, 25))
        if idx_l < len(in_lines) - 1: cy_in += 32
    cur_x_in = tx0 + d.textlength(in_lines[-1], font=f_in)
    if composing_py:
        pw = d.textlength(composing_py, font=f_in)
        if cur_x_in + pw > tx0 + max_in_w: cy_in += 32; cur_x_in = tx0
        d.text((cur_x_in, cy_in), composing_py, font=f_in, fill=(37, 99, 235))
        d.line((cur_x_in, cy_in + 27, cur_x_in + pw, cy_in + 27), fill=(37, 99, 235), width=2)
        cur_x_in += pw
    if 54.5 <= t < 59.8:
        d.rectangle((cur_x_in + 2, cy_in + 2, cur_x_in + 5, cy_in + 27), fill=(25, 25, 25))
    if composing_py and cand_str:
        ix = int(clamp(cur_x_in - 30, chat_x + 14, x + w - 300))
        iy = cy_in + 36
        bw = max(230, int(d.textlength(cand_str, font=get_font(18)) + 34))
        round_rect(d, (ix, iy, ix + bw, iy + 74), 8, fill=(255, 255, 255), outline=(203, 213, 225), width=1)
        d.text((ix + 12, iy + 7), composing_py, font=get_font(17, True), fill=(37, 99, 235))
        d.line((ix + 10, iy + 33, ix + bw - 10, iy + 33), fill=(238, 242, 247), width=1)
        d.text((ix + 12, iy + 40), cand_str, font=get_font(18), fill=(30, 41, 59))
    ready = bool(committed or composing_py)
    round_rect(d, (x + w - 134, y + h - 56, x + w - 20, y + h - 18), 5, fill=(7, 193, 96) if ready else (233, 233, 233))
    d.text((x + w - 108, y + h - 48), "发送(S)", font=get_font(17, True), fill=(255, 255, 255) if ready else (7, 193, 96))


def apply_digital_crash_fx(frame_bgr, t, fidx):
    for gt in [0.60, 5.2, 75.6, 101.5, 105.1]:
        if gt <= t <= gt + 0.12:
            out = frame_bgr.copy()
            out[:, 3:, 2] = frame_bgr[:, :-3, 2]
            out[:, :-3, 0] = frame_bgr[:, 3:, 0]
            return out

    if 106.80 <= t < 110.50:
        u = clamp((t - 106.80) / (110.50 - 106.80), 0.0, 1.0)
        rng = np.random.default_rng(fidx * 7919 + 13)
        out = frame_bgr.copy()

        n_slices = int(4 + 11 * u)
        max_shift = int(10 + 36 * (u ** 1.4))
        for _ in range(n_slices):
            sy0 = int(rng.integers(SY, SY + SH - 40))
            sh = int(rng.integers(6, 26 + int(34 * u)))
            dx = int(rng.integers(-max_shift, max_shift + 1))
            if dx > 0: out[sy0:sy0+sh, dx:] = frame_bgr[sy0:sy0+sh, :-dx]
            elif dx < 0: out[sy0:sy0+sh, :dx] = frame_bgr[sy0:sy0+sh, -dx:]

        ab = int(4 + 12 * (u ** 1.3))
        v_ab = int(1 + 3 * u)
        ch_out = out.copy()
        ch_out[:, ab:, 2] = out[:, :-ab, 2]
        ch_out[:, :-ab, 0] = out[:, ab:, 0]
        if v_ab > 0: ch_out[v_ab:, :, 0] = ch_out[:-v_ab, :, 0]

        ch_out[::4, :, :] = (ch_out[::4, :, :].astype(np.float32) * (0.94 - 0.10 * u)).astype(np.uint8)
        return ch_out

    if 110.50 <= t < 110.68:
        ab = max(1, int(6 * (1.0 - (t - 110.50) / 0.18)))
        out = frame_bgr.copy()
        out[:, ab:, 2] = frame_bgr[:, :-ab, 2]
        out[:, :-ab, 0] = frame_bgr[:, ab:, 0]
        return out

    if 112.18 <= t < 112.30:
        u = clamp((t - 112.18) / 0.12, 0.0, 1.0)
        out = np.zeros_like(frame_bgr)
        cy = H // 2
        if u < 0.65:
            half_h = max(3, int((H // 2) * ((1.0 - u / 0.65) ** 2.2)))
            squashed = cv2.resize(frame_bgr, (W, max(2, half_h * 2)), interpolation=cv2.INTER_AREA)
            out[cy - half_h:cy - half_h + squashed.shape[0], :] = squashed
            cv2.line(out, (0, cy), (W, cy), (245, 250, 255), 3)
        else:
            w_line = max(4, int(W * (1.0 - (u - 0.65) / 0.35)))
            x0 = (W - w_line) // 2
            cv2.line(out, (x0, cy), (x0 + w_line, cy), (255, 255, 255), 4)
        return out

    return frame_bgr


def draw_borderless_subtitle_light(frame_bgr, text, alpha_scale=1.0):
    """Plan 2 Borderless Cinema Subtitle tailored for Light UI:
    Crisp deep-ink charcoal text (#111827) with a soft pure-white diffused halo — ZERO box, ZERO border, effortlessly readable!
    """
    if not text or alpha_scale <= 0.01:
        return frame_bgr
    a_sc = clamp(alpha_scale, 0.0, 1.0)
    pil_im = Image.fromarray(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)).convert("RGBA")
    font = get_font(30, True)
    tmp_d = ImageDraw.Draw(pil_im)
    tw = tmp_d.textlength(text, font=font)
    tx = int((W - tw) / 2)
    ty = SUB_Y1 - 42

    pad = 26
    sh_w, sh_h = int(tw + pad * 2), 48 + pad * 2
    halo = Image.new("RGBA", (sh_w, sh_h), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    for ox, oy in [(-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (2, -2), (-2, 2), (2, 2)]:
        hd.text((pad + ox, pad + oy), text, font=font, fill=(255, 255, 255, int(235 * a_sc)))
    halo = halo.filter(ImageFilter.GaussianBlur(radius=4.0))
    pil_im.alpha_composite(halo, (tx - pad, ty - pad))

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for ox, oy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        d.text((tx + ox, ty + oy), text, font=font, fill=(255, 255, 255, int(210 * a_sc)))
    d.text((tx, ty), text, font=font, fill=(17, 24, 39, int(255 * a_sc)))
    return cv2.cvtColor(np.array(Image.alpha_composite(pil_im, ov).convert("RGB")), cv2.COLOR_RGB2BGR)


def make_blackout_frame(t):
    frame = np.zeros((H, W, 3), dtype=np.uint8)
    if t < 113.0: return frame
    pil_im = Image.fromarray(frame, mode="RGB")
    d = ImageDraw.Draw(pil_im)
    a1 = clamp((t - 113.0) / 0.8, 0.0, 1.0)
    a2 = clamp((t - 115.0) / 1.0, 0.0, 1.0) if t >= 115.0 else 0.0
    if a1 > 0:
        c1 = int(248 * a1); f1 = get_font(44, True); t1 = "你以为这是第一次收到未来来信。"
        d.text(((W - d.textlength(t1, font=f1)) / 2, 830), t1, font=f1, fill=(c1, c1, c1))
    if a2 > 0:
        c2 = int(218 * a2); f2 = get_font(40, False); t2 = "其实，你已经失败了十四次。"
        d.text(((W - d.textlength(t2, font=f2)) / 2, 930), t2, font=f2, fill=(c2, c2, c2))
    out = cv2.cvtColor(np.array(pil_im), cv2.COLOR_RGB2BGR)
    if 113.0 <= t < 113.25:
        ab = max(1, int(5 * (1.0 - (t - 113.0) / 0.25)))
        res = out.copy()
        res[:, ab:, 2] = out[:, :-ab, 2]
        res[:, :-ab, 0] = out[:, ab:, 0]
        return res
    return out


def main():
    t0 = time.time()
    os.makedirs(INT_DIR, exist_ok=True); os.makedirs(OUT_DIR, exist_ok=True)
    subprocess.run([sys.executable, AUDIO_SCRIPT], check=True)
    v24_kit.add_v24_audio_polish(AUDIO_WAV, AUDIO_WAV, 112.3, 113.0, click_times=[0.45], buzz_times=[], tame_highs_ranges=[])
    add_ep1_cinema_audio_upgrade(AUDIO_WAV)

    river_raw = Image.open(RIVER_PHOTO_PATH).convert("RGB")
    rw, rh = river_raw.size
    river_thumb = river_raw.crop((0, 0, int(rw * 0.92), int(rh * 0.92))).resize((300, 218), Image.Resampling.LANCZOS)
    echo_icons = build_echo_light_icons()
    base_wp = build_light_layered_desktop()

    moves = [
        (0.65, 1.00, 945, 1435, 880, 160),
        (18.55, 19.00, 880, 160, 390, 1365),
        (22.70, 23.10, 390, 1365, 945, 1435),
        (23.40, 23.70, 945, 1435, 880, 420),
        (27.90, 28.30, 880, 420, 390, 1365),
        (31.55, 31.90, 390, 1365, 945, 1435),
        (32.20, 32.50, 945, 1435, 880, 480),
        (44.55, 44.95, 880, 480, 475, 245),
        (45.25, 45.55, 475, 245, 840, 245),
        (53.90, 54.30, 840, 245, 440, 1300),
        (59.35, 59.70, 440, 1300, 920, 1445),
        (61.55, 61.95, 920, 1445, 475, 685),
        (62.25, 62.55, 475, 685, 840, 685),
        (84.40, 84.80, 840, 685, 390, 1365),
        (88.05, 88.40, 390, 1365, 945, 1435),
        (91.70, 92.10, 945, 1435, 168, 344),
        (96.30, 96.70, 168, 344, 195, 310),
        (97.00, 97.35, 195, 310, 880, 920),
    ]
    clicks = [0.45, 19.05, 23.15, 28.35, 31.95, 45.00, 54.35, 59.75, 62.00, 84.85, 88.45, 92.15, 96.75]
    cam_kf = [
        (0.0, 1.18, 540, 360), (8.5, 1.16, 540, 380), (11.2, 1.04, 540, 620),
        (18.5, 1.00, 540, 960), (19.3, 1.36, 520, 1360), (22.9, 1.36, 520, 1360),
        (24.0, 1.06, 540, 640), (28.0, 1.06, 540, 640), (28.6, 1.36, 520, 1360),
        (31.7, 1.36, 520, 1360), (33.2, 1.04, 540, 740), (42.8, 1.00, 540, 960),
        (44.8, 1.00, 540, 960), (51.8, 1.12, 580, 520), (53.8, 1.12, 580, 520),
        (54.7, 1.36, 620, 1360), (59.4, 1.36, 620, 1360), (60.6, 1.02, 560, 760),
        (72.0, 1.00, 540, 960), (74.8, 1.18, 540, 780), (77.0, 1.18, 540, 780),
        (78.8, 1.02, 540, 780), (84.6, 1.00, 540, 960), (85.2, 1.36, 520, 1360),
        (88.2, 1.36, 520, 1360), (89.6, 1.20, 340, 360), (96.0, 1.00, 540, 960),
        (106.8, 1.00, 540, 960), (110.4, 1.02, 540, 900),
        (110.55, 1.00, 540, 960), (112.3, 1.00, 540, 960),
    ]

    ff_cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0", "-i", AUDIO_WAV,
        "-c:v", "libx264", "-profile:v", "high", "-level:v", "4.2",
        "-crf", "15", "-preset", "fast", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-shortest", OUT_MP4,
    ]
    ff = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    preview_targets = {
        int(2.5 * FPS): os.path.join(INT_DIR, "c2036_ep01_pure_qc_01_ui_sub.png"),
        int(102.5 * FPS): os.path.join(INT_DIR, "c2036_ep01_pure_qc_02_all14_sidebar.png"),
        int(109.25 * FPS): os.path.join(INT_DIR, "c2036_ep01_pure_qc_03_rewind_glitch.png"),
    }

    for fidx in range(TOTAL_FRAMES):
        t = fidx / FPS
        if t >= 112.3:
            out_bgr = make_blackout_frame(t)
        elif 42.8 <= t < 44.8:
            out_bgr = v24_kit.draw_phone_lockscreen(t, "00:16", [(42.95, "微信  ·  老爸", '[语音] 8"')], [42.85])
        else:
            active_app = "wechat" if (44.8 <= t < 72.0) else "ai"
            cx, cy_c, cp = v24_kit.eval_move_click_hold(t, moves, clicks, start_pos=(945, 1435))
            frame_pil = base_wp.copy()
            d = ImageDraw.Draw(frame_pil)
            if active_app == "wechat":
                draw_wechat_window(frame_pil, d, river_thumb, t)
            else:
                draw_echo_light_window(frame_pil, d, echo_icons, t)
            draw_light_taskbar(frame_pil, d, t, active_app, echo_icons)
            if t < 110.50:
                v24_kit.draw_cursor_and_ripple(d, cx, cy_c, cp)
            raw_bgr = cv2.cvtColor(np.array(frame_pil), cv2.COLOR_RGB2BGR)
            zm, fx, fy = v24_kit.eval_camera(t, cam_kf)
            out_bgr = v24_kit.apply_virtual_camera(raw_bgr, zm, fx, fy)
            out_bgr = apply_digital_crash_fx(out_bgr, t, fidx)

        # Plan B: Zero floating subtitles — 100% pure Screenlife immersion (only closing blackout title cards!)

        if fidx in preview_targets:
            cv2.imwrite(preview_targets[fidx], out_bgr)
        ff.stdin.write(out_bgr.tobytes())
        if (fidx + 1) % 360 == 0 or fidx == TOTAL_FRAMES - 1:
            print(f"  Progress: {fidx + 1}/{TOTAL_FRAMES} ({(fidx + 1) / TOTAL_FRAMES * 100:.1f}%) · {time.time() - t0:.1f}s")

    ff.stdin.close()
    err = ff.stderr.read().decode("utf-8", errors="ignore")
    ret = ff.wait()
    if ret != 0:
        print("FFMPEG ERROR:", err[-1500:]); sys.exit(ret)
    if os.path.exists(AUDIO_WAV): os.remove(AUDIO_WAV)
    sz = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"DONE ECHO LIGHT EP01! {OUT_MP4} ({sz:.2f} MB) in {time.time() - t0:.1f}s")
    for p in preview_targets.values(): print("PREVIEW:", os.path.abspath(p))


if __name__ == "__main__":
    main()
