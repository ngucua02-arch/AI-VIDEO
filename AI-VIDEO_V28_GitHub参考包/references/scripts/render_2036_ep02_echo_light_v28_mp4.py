#!/usr/bin/env python3
"""
《2036 年的聊天窗口》第二篇《第 15 次都躲不掉》— V2.8 极简浅色纯净定档母版 (125s)
完全对齐第 1 篇 V2.8 9.5分定档标准：
  1. 极简浅色单色 Echo 6.5 客户端（去彩色花哨边框）+ 全程零外部悬浮字幕（纯净 Screenlife 沉浸流）
  2. 左侧栏完整真实呈现全部 14 条循环档案（第 14 次 → 第 1 次无省略号），并在翻看第 1 / 7 / 14 次时精准高亮对应行
  3. 极简浅色磨砂云端附件卡（IMG_20361206_0020.jpg + 20361206_病房留言.m4a 原生单色播放器与转写）
  4. 「细思极恐」9.5 分声学重构：真实毛毡钢琴 + 弓弦大提琴 + 词组空格打字 Foley + 39.5s 真空抽空闷震 + 病房远景心电微鸣 + 严格 0.700s (0.000000) 死寂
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
from scipy.signal import butter, sosfilt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v24_kit
V24 = v24_kit.V24Assets()

BASE_DIR = "/working_dir/c_5eb76e63b684d79a"
OUT_DIR = os.path.join(BASE_DIR, "artifacts/file_generation/ttl=63d/output")
INT_DIR = os.path.join(BASE_DIR, "artifacts/file_generation/ttl=63d/intermediate")

WALLPAPER_PATH = os.path.join(BASE_DIR, "user_uploaded_files/ttl=63d/tool_generated/watermarked_img_6053393674138470412.jpg")
HOSPITAL_PHOTO_PATH = os.path.join(BASE_DIR, "user_uploaded_files/ttl=63d/tool_generated/watermarked_img_17828644502037565182.jpg")

AUDIO_SCRIPT = os.path.join(OUT_DIR, "build_2036_ep02_uncanny_audio.py")
AUDIO_WAV = os.path.join(OUT_DIR, "chat2036_ep02_v28_uncanny_audio.wav")
OUT_MP4 = os.path.join(OUT_DIR, "2036年的聊天窗口_02_第15次都躲不掉_V28定稿母版.mp4")

FONT_REG_PATH = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FONT_BOLD_PATH = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"

W, H = 1080, 1920
FPS = 30
DURATION = 125.0
TOTAL_FRAMES = int(round(DURATION * FPS))
SR = 48000

SX, SY, SW, SH = 60, 64, 960, 1706
TB_H = 66
TB_Y = SY + SH - TB_H

_FONTS = {}
def get_font(size, bold=False):
    key = (size, bold)
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(FONT_BOLD_PATH if bold else FONT_REG_PATH, size, index=2)
    return _FONTS[key]


def clamp(v, lo, hi): return max(lo, min(hi, v))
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
        d.text((x, y), text, font=font, fill=base_col); return
    sweep = ((t * 1.45) % 1.4) - 0.2
    cx = x; n = max(1, len(text))
    for i, ch in enumerate(text):
        boost = math.exp(-(((i / n) - sweep) ** 2) / 0.025)
        r = int(clamp(base_col[0] + (210 - base_col[0]) * boost, 0, 255))
        g = int(clamp(base_col[1] + (216 - base_col[1]) * boost, 0, 255))
        b = int(clamp(base_col[2] + (226 - base_col[2]) * boost, 0, 255))
        d.text((cx, y), ch, font=font, fill=(r, g, b))
        cx += d.textlength(ch, font=font)


def stream_text(full_text, t, t_start, cps=24.0):
    if t < t_start: return "", False
    n = int((t - t_start) * cps)
    if n >= len(full_text): return full_text, False
    return full_text[:max(1, n)], True


# 100% verbatim continuity with Locked Episode 1 + full 14-loop fast browsing data!
ALL_14_LOOPS = [
    (14, "寸步不离守着他", "我答应你，明天我寸步不离守着他。", "15:02  开车硬拉父亲远离江边，高架连环追尾替挡撞击，重伤昏迷。"),
    (13, "把家门反锁了",   "我把家门反锁了，绝不让他出门一步。", "15:01  见父翻窗赴约急追扑救，摔落重伤昏迷。"),
    (12, "提前支开老张",   "我提前给老张打了电话，取消了钓鱼。", "14:58  独自寻父途中护人被坠物砸中，重伤昏迷。"),
    (11, "藏起钓具鱼竿",   "我连夜把他的鱼竿和渔具全藏起来了。", "15:04  追去江边夺竿脚下打滑坠阶，重伤昏迷。"),
    (10, "谎称胃痛去医院", "我谎称急性胃痛，让他陪我去医院。", "14:55  返程途经滨江步道南段遇塌方，重伤昏迷。"),
    (9,  "江边提前拦截",   "我提前两小时在江边守着拦他。", "15:03  视线错开扑身推开父亲，坠入塌方区重伤昏迷。"),
    (8,  "请假在家下棋",   "我请假在家陪他下棋，寸步没离。", "15:01  追出门在楼梯口扑身护人，一同摔落重伤昏迷。"),
    (7,  "说出塌方真相",   "我直接告诉他江边三点会塌方！", "15:02  触发因果禁忌中断后赶赴江边，重伤昏迷。"),
    (6,  "买票带他出城",   "我买好了去外地的车票带他散心。", "14:59  列车晚点折返，站前广场替挡失控电车，重伤昏迷。"),
    (5,  "删掉老张微信",   "我偷偷删掉了老张的微信和电话。", "15:01  老张上门约钓，追车拦人急刹追尾，重伤昏迷。"),
    (4,  "假借物业封路",   "我假借社区通知说步道今天封路。", "14:57  赶去南段核实时护栏松动替挡，重伤昏迷。"),
    (3,  "定十个闹钟提醒", "我把手机设了十个闹钟提醒自己。", "15:02  高架突遇拥堵下车狂奔，失足坠坡重伤昏迷。"),
    (2,  "守在楼下拦车",   "这次我一定能拦住他，相信我。", "15:00  冲出小区追车被转弯货车擦撞，重伤昏迷。"),
    (1,  "劝爸别去江边",   "爸，明天别去江边钓鱼了。", "15:02  冒雨狂奔去江边拉人，滑倒替父挡落石，重伤昏迷。"),
]
ACT1_BROWSE_SCHED = [
    (0.0, 3.0, 1), (3.0, 5.2, 2), (5.2, 6.8, 3), (6.8, 8.0, 4),
    (8.0, 9.0, 5), (9.0, 9.8, 6), (9.8, 10.6, 7), (10.6, 11.4, 8),
    (11.4, 12.1, 9), (12.1, 12.8, 10), (12.8, 13.5, 11), (13.5, 14.2, 12),
    (14.2, 15.0, 13), (15.0, 22.0, 14),
]
def get_act1_loop(t):
    for t0, t1, lnum in ACT1_BROWSE_SCHED:
        if t0 <= t < t1: return lnum
    return 14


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
    col = (130, 138, 150, 255); w = int(1.5 * S)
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


IME_WHY15 = [
    ("woquan", "我全", "1.我全  2.我劝"), ("kandao", "看到了！", "1.看到了  2.看到"),
    ("zenme", "怎么躲", "1.怎么躲  2.怎么"), ("sandian", "三点都会死", "1.三点都会死  2.三点"),
    ("__BS__", 1, None), ("chushi", "出事！", "1.出事  2.出"),
    ("weishenme", "为什么还要", "1.为什么还要  2.为什么"), ("fadi15", "发第15次？！", "1.发第15次  2.发"),
]
IME_COUNTER_ROAD = [
    ("buneng", "不能等", "1.不能等  2.不能"), ("mingwan", "明晚！", "1.明晚  2.明"),
    ("woxianzai", "我现在就打", "1.我现在就打  2.我现在"), ("12345", " 12345 ", "1.12345"),
    ("shenqing", "申请", "1.申请  2.身"), ("zhongwu", "中午", "1.中午  2.中"),
    ("like", "立刻", "1.立刻  2.力"), ("fenglu", "封路！", "1.封路  2.风"),
]
IME_WHO_ARE_YOU = [
    ("dengdeng", "等等！", "1.等等  2.等"), ("nigangcai", "你刚才说", "1.你刚才说  2.你刚才"),
    ("tingbade", "‘听爸的话’？", "1.听爸的话  2.听爸"), ("nibushi", "你不是说", "1.你不是说  2.你不是"),
    ("shinianhou", "你是十年后的我吗？！", "1.你是十年后的我吗  2.十年后"), ("nidaodi", "你到底是谁？！", "1.你到底是谁  2.你到底"),
]


def band_filter(x, low=None, high=None, order=3):
    if low and high: sos = butter(order, [low, high], btype="band", fs=SR, output="sos")
    elif low: sos = butter(order, low, btype="high", fs=SR, output="sos")
    elif high: sos = butter(order, high, btype="low", fs=SR, output="sos")
    else: return x
    return sosfilt(sos, x)


def upgrade_ep2_v28_uncanny_audio(wav_path):
    """V2.8 Uncanny Acoustic Polish for EP02: stereo hall reverb + human phrase typing + 39.5s vacuum drop + distant hospital ECG + phone-audible bowed cello + 0.000000 silence."""
    with wave.open(wav_path, "rb") as wf:
        ch, sw, sr, nframes = wf.getnchannels(), wf.getsampwidth(), wf.getframerate(), wf.getnframes()
        raw = wf.readframes(nframes)
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float64).reshape(-1, ch) / 32768.0
    if ch == 1: arr = np.repeat(arr, 2, axis=1); ch = 2
    n = arr.shape[0]
    rng = np.random.default_rng(20360228)

    # 1. Lush low-passed stereo hall reverb (ducked during Dad's 22s voice)
    wet = np.zeros_like(arr)
    for d_s, g in [(0.031, 0.18), (0.073, 0.13), (0.139, 0.09), (0.233, 0.06)]:
        ds = int(d_s * sr); wet[ds:, 0] += arr[:-ds, 0] * g
    for d_s, g in [(0.039, 0.18), (0.083, 0.13), (0.157, 0.09), (0.257, 0.06)]:
        ds = int(d_s * sr); wet[ds:, 1] += arr[:-ds, 1] * g
    wet[:, 0] = band_filter(wet[:, 0], 75, 2400, order=2)
    wet[:, 1] = band_filter(wet[:, 1], 75, 2400, order=2)
    rev_m = np.ones(n, dtype=np.float64)
    rev_m[int(62.2*sr):int(85.8*sr)] = 0.25
    arr = arr * 0.91 + wet * (0.48 * rev_m[:, None])

    # 2. Dramatic 0.60s Vacuum Drop + phone-audible warm chest thump at 39.45s ("听爸的话")
    d0, d1 = int(39.40 * sr), int(40.05 * sr)
    fl = int(0.06 * sr)
    env_d = np.ones(d1 - d0) * 0.14
    env_d[:fl] = np.linspace(1.0, 0.14, fl); env_d[-fl:] = np.linspace(0.14, 1.0, fl)
    arr[d0:d1, :] *= env_d[:, None]
    b0 = int(39.48 * sr); bdur = int(0.48 * sr)
    tt = np.arange(bdur) / sr
    boom = (0.65 * np.sin(2*np.pi*(56.0*np.exp(-tt*2.2))*tt) + 0.30 * np.sin(2*np.pi*(112.0*np.exp(-tt*2.2))*tt)) * np.exp(-tt*7.0) * 0.34
    arr[b0:b0+bdur, 0] += boom; arr[b0:b0+bdur, 1] += boom

    # 3. Human phrase-rhythm keyboard typing (23.0-28.5s & 47.0-52.7s) + spacebar thump + AI stream micro-pulse
    def add_tap(ts, kind="normal"):
        i0 = int(ts * sr); dur = int(0.04 * sr)
        if i0 + dur >= n: return
        tt = np.arange(dur) / sr
        f_lo = rng.uniform(125, 155) if kind == "space" else (rng.uniform(165, 205) if kind == "bs" else rng.uniform(240, 330))
        cl = band_filter(rng.standard_normal(dur), 600 if kind=="space" else 950, 2400, order=2) * np.exp(-tt * 165.0)
        th = np.sin(2 * np.pi * f_lo * tt) * np.exp(-tt * 140.0) * (0.72 if kind == "space" else 0.50)
        sig = (cl * 0.52 + th) * (0.28 if kind == "space" else 0.22)
        pan = rng.uniform(0.43, 0.57)
        arr[i0:i0+dur, 0] += sig * pan * 1.8; arr[i0:i0+dur, 1] += sig * (1.0 - pan) * 1.8

    for ts, te, bs_w in [(23.1, 28.5, (25.3, 25.8)), (47.1, 52.6, None)]:
        tc = ts
        while tc < te:
            for _ in range(int(rng.integers(3, 6))):
                if tc >= te: break
                add_tap(tc, kind="bs" if (bs_w and bs_w[0] <= tc <= bs_w[1]) else "normal")
                tc += float(rng.uniform(0.062, 0.098))
            tc += float(rng.uniform(0.11, 0.18))
            if tc < te:
                add_tap(tc, kind="space"); tc += float(rng.uniform(0.10, 0.16))

    # Whisper-soft AI stream pulse (30.8-41.2s)
    tc = 30.8
    while tc < 41.0:
        i0 = int(tc * sr); dur = int(0.012 * sr)
        if i0 + dur < n:
            tt = np.arange(dur) / sr
            bl = np.sin(2 * np.pi * rng.uniform(460, 620) * tt) * np.exp(-tt * 280.0) * 0.025
            arr[i0:i0+dur, 0] += bl; arr[i0:i0+dur, 1] += bl
        tc += float(rng.uniform(0.055, 0.088))

    # 4. Distant soft hospital ECG monitor pulse during Dad's bedside voice (62.4-85.0s)
    t_ecg = 62.6
    while t_ecg < 85.0:
        i0 = int(t_ecg * sr); dur = int(0.11 * sr)
        if i0 + dur < n:
            tt = np.arange(dur) / sr
            blip = np.sin(2 * np.pi * 920.0 * tt) * np.sin(np.pi * np.clip(tt/0.015, 0, 1)) * np.exp(-tt*32.0) * 0.024
            arr[i0:i0+dur, 0] += blip * 0.85; arr[i0:i0+dur, 1] += blip * 1.15
        t_ecg += 1.08

    # 5. Act 5 Organic Bowed Cello + Phone-Audible Heartbeat (95.8-117.1s)
    s0, s1 = int(95.8 * sr), int(117.15 * sr)
    slen = s1 - s0; tt = np.arange(slen) / sr
    prog = np.linspace(0.0, 1.0, slen)
    vib = 1.0 + 0.0032 * np.sin(2 * np.pi * 4.8 * tt)
    ph = 2 * np.pi * np.cumsum(55.0 * vib) / sr
    bow = 0.78 + 0.22 * np.sin(2 * np.pi * 0.24 * tt)
    cel = (0.45*np.sin(ph) + 0.34*np.sin(2*ph) + 0.20*np.sin(3*ph) + 0.10*np.sin(4*ph)) * bow
    rosin = band_filter(rng.standard_normal(slen), 260, 1300, order=2) * bow * 0.045
    env_sw = np.sin(np.pi * np.clip(prog / 0.15, 0, 0.5)) * (0.45 + 0.55 * prog)
    cel_f = band_filter(cel + rosin, 55, 900, order=2) * env_sw * 0.18
    arr[s0:s1, 0] += cel_f; arr[s0:s1, 1] += cel_f * 0.96

    t_hb = 96.2
    while t_hb < 116.9:
        bpm = 64.0 + 18.0 * clamp((t_hb - 96.2) / 20.5, 0.0, 1.0)
        for offset, amp_m, f0 in [(0.0, 1.0, 56.0), (0.20, 0.62, 48.0)]:
            i0 = int((t_hb + offset) * sr); dur = int(0.16 * sr)
            if i0 + dur < n:
                tt = np.arange(dur) / sr
                env = np.sin(np.pi * np.clip(tt / 0.028, 0, 1)) * np.exp(-tt * 19.0)
                th = (0.65*np.sin(2*np.pi*f0*tt) + 0.28*np.sin(2*np.pi*2*f0*tt) + 0.10*np.sin(2*np.pi*3*f0*tt)) * env * 0.18 * amp_m
                arr[i0:i0+dur, 0] += th; arr[i0:i0+dur, 1] += th
        t_hb += 60.0 / bpm

    # Subtle CRT snap at 117.18s -> strict 0.700s (117.30-118.00s) exact 0.000000 silence
    p0 = int(117.18 * sr); pdur = int(0.09 * sr)
    tt = np.arange(pdur) / sr
    poff = np.sin(2 * np.pi * (820.0 * np.exp(-tt * 28.0)) * tt) * np.exp(-tt * 38.0) * 0.14
    arr[p0:p0+pdur, 0] += poff; arr[p0:p0+pdur, 1] += poff

    arr = np.tanh(arr * 1.08) / np.tanh(1.08)
    z0, z1 = int(117.30 * sr), int(118.00 * sr)
    arr[z0:z1, :] = 0.0
    sil_pk = float(np.max(np.abs(arr[z0:z1, :])))
    out_i16 = (np.clip(arr, -0.98, 0.98) * 32767.0).astype(np.int16)
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(ch); wf.setsampwidth(sw); wf.setframerate(sr)
        wf.writeframes(out_i16.tobytes())
    print(f"  EP02 V2.8 Uncanny Audio polished cleanly (Silence Peak={sil_pk:.6f})")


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
        img.paste(echo_icons["tb"] if aid == "ai" else V24.wechat_tb, (ax + 1, TB_Y + 15), echo_icons["tb"] if aid == "ai" else V24.wechat_tb)

    clk = "00:18" if t < 35.0 else ("00:19" if t < 65.0 else ("00:20" if t < 95.0 else "00:21"))
    d.text((SX + SW - 216, TB_Y + 22), "拼", font=get_font(16, True), fill=(38, 48, 66))
    img.paste(V24.wifi, (SX + SW - 184, TB_Y + 23), V24.wifi)
    img.paste(V24.speaker, (SX + SW - 152, TB_Y + 23), V24.speaker)
    d.text((SX + SW - 108, TB_Y + 11), clk, font=get_font(17, True), fill=(15, 23, 42))
    d.text((SX + SW - 120, TB_Y + 35), "2026/12/06", font=get_font(14), fill=(71, 85, 105))


def draw_light_audio_attachment(d, tx, cy, card_w, filename, dur_str, playing, progress, transcript):
    card_h = 74
    round_rect(d, (tx, cy, tx + card_w, cy + card_h), 12, fill=(247, 248, 250), outline=(224, 228, 234), width=1)
    px, py = tx + 32, cy + 37
    d.ellipse((px - 18, py - 18, px + 18, py + 18), fill=(17, 24, 39) if playing else (228, 231, 237))
    if playing:
        d.rectangle((px - 6, py - 7, px - 2, py + 7), fill=(255, 255, 255))
        d.rectangle((px + 2, py - 7, px + 6, py + 7), fill=(255, 255, 255))
    else:
        d.polygon([(px - 4, py - 7), (px - 4, py + 7), (px + 8, py)], fill=(17, 24, 39))

    d.text((tx + 64, cy + 12), filename, font=get_font(15, True), fill=(17, 24, 39))
    d.text((tx + card_w - 58, cy + 13), dur_str, font=get_font(14), fill=(120, 128, 142))
    bx0, bx1, by_p = tx + 64, tx + card_w - 20, cy + 48
    round_rect(d, (bx0, by_p, bx1, by_p + 6), 3, fill=(226, 229, 235))
    fill_w = max(8, int((bx1 - bx0) * clamp(progress, 0.0, 1.0)))
    round_rect(d, (bx0, by_p, bx0 + fill_w, by_p + 6), 3, fill=(30, 41, 59))
    d.ellipse((bx0 + fill_w - 6, by_p - 3, bx0 + fill_w + 6, by_p + 9), fill=(17, 24, 39))
    cy += card_h + 12

    if transcript:
        f_tr = get_font(18)
        lines = wrap_cjk(d, transcript, card_w - 34, f_tr)
        th = len(lines) * 28 + 46
        round_rect(d, (tx, cy, tx + card_w, cy + th), 10, fill=(250, 251, 252), outline=(230, 233, 239), width=1)
        d.text((tx + 16, cy + 10), "音频语音识别（自动转写）", font=get_font(13, True), fill=(130, 138, 152))
        ty = cy + 34
        for ln in lines:
            d.text((tx + 16, ty), ln, font=f_tr, fill=(30, 41, 59)); ty += 28
        cy += th + 12
    return cy


def draw_echo_ep2_light_window(img, d, echo_icons, hosp_thumb, t):
    x, y, w, h = SX + 14, SY + 30, SW - 28, 1388
    round_rect(d, (x + 6, y + 12, x + w + 10, y + h + 15), 16, fill=(10, 14, 24))
    round_rect(d, (x, y, x + w, y + h), 14, fill=(255, 255, 255), outline=(216, 220, 228), width=1)

    sidebar_expanded = (t < 22.0)
    sb_w = 246 if sidebar_expanded else 188
    d.rectangle((x + 1, y + 1, x + sb_w, y + h - 1), fill=(247, 247, 248))
    d.line((x + sb_w, y + 1, x + sb_w, y + h - 1), fill=(232, 234, 238), width=1)

    mx0 = x + sb_w
    d.rectangle((mx0 + 1, y + 1, x + w - 1, y + 58), fill=(255, 255, 255))
    d.line((mx0 + 1, y + 58, x + w - 1, y + 58), fill=(238, 240, 244), width=1)
    d.text((mx0 + 22, y + 18), "历史循环档案 · 只读" if t < 22.0 else "明晚双色球开什么", font=get_font(17, True), fill=(165, 32, 32) if t < 22.0 else (30, 41, 59))

    px0, py0, px1, py1 = mx0 + 234, y + 14, mx0 + 546, y + 45
    round_rect(d, (px0, py0, px1, py1), 15, fill=(252, 246, 246), outline=(228, 200, 200), width=1)
    pulse_r = 4 + int(1.2 * (0.5 + 0.5 * math.sin(t * 5.0)))
    d.ellipse((px0 + 16 - pulse_r, py0 + 15 - pulse_r, px0 + 16 + pulse_r, py0 + 15 + pulse_r), fill=(210, 42, 42))
    clk2036 = "00:18" if t < 22.0 else ("00:19" if t < 46.0 else ("00:20" if t < 72.0 else "00:21"))
    d.text((px0 + 30, py0 + 6), f"云端会话 · 2036-12-06 {clk2036}", font=get_font(15, True), fill=(165, 32, 32))
    draw_win_controls(d, x + w - 8, y + 6)

    img.paste(echo_icons["small"], (x + 16, y + 18), echo_icons["small"])
    d.text((x + 44, y + 16), "Echo", font=get_font(20, True), fill=(17, 24, 39))
    d.text((x + 98, y + 18), "6.5", font=get_font(17), fill=(120, 128, 142))
    d.line((x + 128, y + 26, x + 132, y + 30, x + 136, y + 26), fill=(120, 128, 142), width=2)
    draw_mini_icon(d, "search", x + sb_w - 28, y + 22, (120, 128, 142))

    if sidebar_expanded:
        d.text((x + 16, y + 62), "最近会话（14）", font=get_font(15, True), fill=(185, 28, 28))
        d.line((x + 14, y + 88, x + sb_w - 14, y + 88), fill=(228, 230, 236), width=1)
        active_lnum = get_act1_loop(t)
        rows = [("2026-12-06 00:14 · 当前", "明晚双色球开什么", 0)]
        for l_id, short_ttl, _, _ in ALL_14_LOOPS:
            rows.append((f"2026-12-06 00:14 · 第{l_id}次", short_ttl, l_id))
        for idx, (dt, ttl, item_lnum) in enumerate(rows):
            ry = y + 96 + idx * 78
            if ry + 68 > y + h - 66: break
            act = (item_lnum == active_lnum)
            round_rect(d, (x + 10, ry, x + sb_w - 10, ry + 70), 8, fill=(254, 240, 240) if act else (247, 247, 248), outline=(218, 128, 128) if act else None)
            d.text((x + 18, ry + 10), dt, font=get_font(12, act), fill=(185, 28, 28) if act else (130, 138, 152))
            d.text((x + 18, ry + 34), ttl, font=get_font(15, act), fill=(17, 24, 39) if act else (65, 75, 92))
    else:
        round_rect(d, (x + 12, y + 66, x + sb_w - 12, y + 102), 8, fill=(255, 255, 255), outline=(226, 229, 235))
        d.text((x + 24, y + 72), "+  新聊天", font=get_font(15, True), fill=(30, 41, 59))
        d.text((x + 18, y + 122), "置顶", font=get_font(13), fill=(140, 148, 162))
        for idx_p, p_lbl in enumerate(["年终项目复盘", "给爸买护膝对比"]):
            py_p = y + 146 + idx_p * 38
            draw_mini_icon(d, "folder", x + 16, py_p + 4, (130, 138, 152))
            d.text((x + 36, py_p), p_lbl, font=get_font(14), fill=(55, 65, 81))
        d.text((x + 18, y + 242), "最近会话", font=get_font(13), fill=(140, 148, 162))
        round_rect(d, (x + 10, y + 266, x + sb_w - 10, y + 306), 8, fill=(235, 237, 242))
        draw_mini_icon(d, "chat", x + 16, y + 280, (30, 41, 59))
        d.text((x + 35, y + 276), "明晚双色球开什么", font=get_font(14, True), fill=(17, 24, 39))
        for idx_r, r_lbl in enumerate(["第14次 · 寸步不离", "第8次 · 在家下棋", "第1次 · 劝爸别去"]):
            ry_r = y + 318 + idx_r * 38
            draw_mini_icon(d, "clock", x + 16, ry_r + 4, (165, 60, 65))
            d.text((x + 35, ry_r), r_lbl, font=get_font(14), fill=(75, 85, 99))

    d.line((x + 12, y + h - 62, x + sb_w - 12, y + h - 62), fill=(230, 232, 238), width=1)
    d.ellipse((x + 16, y + h - 48, x + 46, y + h - 18), fill=(232, 235, 242), outline=(204, 210, 220))
    d.text((x + 22, y + h - 41), "CM", font=get_font(12, True), fill=(30, 41, 59))
    d.text((x + 56, y + h - 43), "陈默", font=get_font(15, True), fill=(30, 41, 59))

    vp_x, vp_y = mx0 + 2, y + 60
    vp_w = w - sb_w - 4
    box_y = y + h - 156
    vp_h = (box_y - 10) - vp_y

    sc_h = 2600
    sc_im = Image.new("RGB", (vp_w, sc_h), (255, 255, 255))
    sd = ImageDraw.Draw(sc_im)
    cx, cw, cy = 28, vp_w - 56, 22
    any_streaming = False

    def draw_center_ts(label, y0):
        f_ts = get_font(13)
        sd.text(((vp_w - sd.textlength(label, font=f_ts)) / 2, y0), label, font=f_ts, fill=(156, 163, 175))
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

    def draw_echo_turn(y0, thought_items=None, thought_title="思考了", thinking_now=False, reply_items=None, thought_hl=False, show_actions=True):
        nonlocal any_streaming
        sc_im.paste(echo_icons["av"], (cx, y0 + 2), echo_icons["av"])
        tx, tw, cur_y = cx + 42, cw - 44, y0
        if thought_items:
            t_col = (185, 28, 28) if thought_hl else (120, 128, 142)
            draw_shimmer_text_light(sd, tx, cur_y + 2, f"▼  {thought_title}", get_font(15, True), t_col, t, active=thinking_now)
            cur_y += 28; box_top = cur_y
            f_th = get_font(18, bold=thought_hl)
            for txt_full, t_st, cps_v, is_red in thought_items:
                vis, strm = stream_text(txt_full, t, t_st, cps_v)
                if not vis: continue
                if strm: any_streaming = True
                cur_y, _ = draw_wrapped(sd, vis, tx + 18, cur_y, tw - 22, f_th, (185, 28, 28) if is_red else (115, 123, 138), 8, stream_dot=strm, dot_fill=(185, 28, 28) if is_red else (30, 41, 59))
                cur_y += 4
            sd.line((tx + 5, box_top + 4, tx + 5, max(box_top + 12, cur_y - 4)), fill=(216, 130, 130) if thought_hl else (222, 226, 232), width=2)
            cur_y += 14
        all_done = True
        if reply_items:
            f_rp = get_font(20)
            for txt_full, t_st, cps_v, is_bold in reply_items:
                vis, strm = stream_text(txt_full, t, t_st, cps_v)
                if not vis: all_done = False; continue
                if strm: all_done = False; any_streaming = True
                cur_y, _ = draw_wrapped(sd, vis, tx, cur_y, tw, get_font(20, True) if is_bold else f_rp, (17, 24, 39), 10, stream_dot=strm, dot_fill=(17, 24, 39))
                cur_y += 8
        if show_actions and reply_items and all_done:
            sc_im.paste(echo_icons["actions"], (tx, cur_y + 2), echo_icons["actions"])
            cur_y += 30
        return cur_y + 18

    if t < 22.0:
        cur_l = get_act1_loop(t)
        rec = next(r for r in ALL_14_LOOPS if r[0] == cur_l)
        loop_no, user_p, outcome = f"第 {rec[0]} 次循环", rec[2], rec[3]
        round_rect(sd, (cx, cy - 6, cx + cw, cy + 36), 8, fill=(252, 246, 246), outline=(232, 200, 200))
        sd.text((cx + 16, cy + 3), f"历史存档：2026-12-06 00:14（{loop_no}）· 只读", font=get_font(15, True), fill=(165, 32, 32))
        cy += 54
        cy = draw_user_pill(user_p, cy)
        cy = draw_echo_turn(cy, reply_items=[("正在追踪 15:00 风险节点……", 0.0, 999.0, False)], show_actions=False)
        round_rect(sd, (cx, cy + 8, cx + cw, cy + 162), 12, fill=(254, 244, 244), outline=(222, 138, 138), width=1)
        sd.rectangle((cx + 2, cy + 10, cx + 8, cy + 160), fill=(195, 42, 42))
        sd.text((cx + 26, cy + 22), f"●  {loop_no} · 干预失败", font=get_font(21, True), fill=(165, 24, 24))
        draw_wrapped(sd, outcome, cx + 26, cy + 62, cw - 50, get_font(19, True), (30, 41, 59), 8)
        sd.text((cx + 26, cy + 122), "系统状态：时间已自动重置回 2026-12-06 00:14", font=get_font(16, True), fill=(127, 29, 29))
        cy += 176
    elif t < 56.0:
        cy = draw_center_ts("今天 00:18", cy)
        cy = draw_user_pill("我答应你，明天我寸步不离守着他。", cy)
        if t >= 29.0: cy = draw_user_pill("我全看到了！怎么躲三点都会出事！为什么还要发第15次？！", cy)
        if t >= 30.5:
            th2 = [("他全看到了……瞒不住了。", 30.8, 22.0, True), ("本来只想骗他这一次老老实实待在家里……", 34.0, 22.0, True)]
            rep2 = [("小默，别管了……听爸的话，这次别再拦着了。", 39.5, 22.0, True)] if t >= 39.5 else None
            cy = draw_echo_turn(cy, thought_items=th2, thought_title="思考了 9 秒" if rep2 else "正在思考…", thinking_now=(rep2 is None), reply_items=rep2, thought_hl=True)
        if t >= 53.2: cy = draw_user_pill("等等！你刚才说‘听爸的话’？你不是说你是十年后的我吗？！你到底是谁？！", cy)
    else:
        cy = draw_center_ts("今天 00:20", cy)
        cy = draw_user_pill("等等！你刚才说‘听爸的话’？你不是说你是十年后的我吗？！你到底是谁？！", cy)
        sc_im.paste(echo_icons["av"], (cx, cy + 2), echo_icons["av"])
        tx = cx + 42
        cap_txt = "同账号旧设备云端同步 · 来自「陈默的旧笔记本」"
        pw_t = int(sd.textlength(cap_txt, font=get_font(14, True)) + 40)
        round_rect(sd, (tx, cy, tx + pw_t, cy + 30), 15, fill=(247, 248, 250), outline=(228, 231, 237))
        sd.ellipse((tx + 12, cy + 11, tx + 20, cy + 19), fill=(100, 110, 128))
        sd.text((tx + 28, cy + 6), cap_txt, font=get_font(14, True), fill=(90, 98, 112))
        cy += 42
        pw, ph = hosp_thumb.size
        round_rect(sd, (tx - 2, cy - 2, tx + pw + 2, cy + ph + 32), 12, fill=(247, 248, 250), outline=(224, 228, 234), width=1)
        sc_im.paste(hosp_thumb, (tx, cy))
        sd.text((tx + 12, cy + ph + 7), "IMG_20361206_0020.jpg  ·  2.4 MB", font=get_font(13), fill=(120, 128, 142))
        cy += ph + 46
        if t >= 62.0:
            playing = (62.5 <= t < 91.6)
            p_prog = clamp((t - 62.5) / 29.1, 0.0, 1.0) if t >= 62.5 else 0.0
            voice_txt = "“小默，对不起。这十年我守在病房里，翻过你的旧日记，才知道那些秘密。前十四次，我都硬着头皮冒充十年后的你，可每次都是你替爸挡了那一劫。这次别拦了，听爸的话，待在家里，让爸去吧。”"
            cy = draw_light_audio_attachment(sd, tx, cy, cw - 44, "20361206_病房留言.m4a", "00:29", playing, p_prog, voice_txt if t >= 62.5 else None)

    max_scroll = max(0, cy + 36 - vp_h)
    vp_crop = sc_im.crop((0, max_scroll, vp_w, max_scroll + vp_h))
    img.paste(vp_crop, (vp_x, vp_y))

    comp_x = mx0 + 26; comp_w = w - sb_w - 52
    round_rect(d, (comp_x, box_y, comp_x + comp_w, y + h - 22), 26, fill=(255, 255, 255), outline=(218, 222, 230), width=1)
    committed, composing_py, cand_str = "", "", None
    if 23.0 <= t < 29.0: committed, composing_py, cand_str = eval_keystroke_ime(IME_WHY15, (t - 23.0) / 5.5)
    elif 47.0 <= t < 53.2: committed, composing_py, cand_str = eval_keystroke_ime(IME_WHO_ARE_YOU, (t - 47.0) / 5.7)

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
        d.rectangle((cur_x_in + 2, cy_in + 2, cur_x_in + 5, cy_in + 25), fill=(17, 24, 39))
        if composing_py and cand_str:
            ix = int(clamp(cur_x_in - 30, comp_x + 10, comp_x + comp_w - 290)); iy = box_y - 84
            bw = max(240, int(d.textlength(cand_str, font=get_font(18)) + 34))
            round_rect(d, (ix, iy, ix + bw, iy + 76), 10, fill=(255, 255, 255), outline=(214, 220, 228), width=1)
            d.text((ix + 14, iy + 8), composing_py, font=get_font(17, True), fill=(17, 24, 39))
            d.line((ix + 10, iy + 34, ix + bw - 10, iy + 34), fill=(238, 240, 244), width=1)
            d.text((ix + 14, iy + 42), cand_str, font=get_font(18), fill=(55, 65, 81))
    else:
        d.text((tx0, ty0), "只读历史档案，无法回复" if t < 22.0 else "询问 Echo…", font=f_in, fill=(156, 163, 175))

    py_btn = y + h - 68
    d.text((comp_x + 20, py_btn + 3), "+", font=get_font(24, True), fill=(100, 110, 126))
    round_rect(d, (comp_x + 52, py_btn, comp_x + 162, py_btn + 34), 17, fill=(238, 240, 244), outline=(204, 210, 220))
    d.text((comp_x + 72, py_btn + 6), "深度思考", font=get_font(15, True), fill=(17, 24, 39))
    round_rect(d, (comp_x + 172, py_btn, comp_x + 276, py_btn + 34), 17, fill=(255, 255, 255), outline=(224, 228, 234))
    d.text((comp_x + 192, py_btn + 6), "联网搜索", font=get_font(15), fill=(107, 114, 128))
    d.text((comp_x + comp_w - 134, py_btn + 6), "6.5 高", font=get_font(15, True), fill=(107, 114, 128))
    d.line((comp_x + comp_w - 84, py_btn + 14, comp_x + comp_w - 80, py_btn + 18, comp_x + comp_w - 76, py_btn + 14), fill=(107, 114, 128), width=2)

    sbx = comp_x + comp_w - 52
    if any_streaming:
        d.ellipse((sbx, py_btn - 2, sbx + 36, py_btn + 34), fill=(17, 24, 39))
        d.rounded_rectangle((sbx + 12, py_btn + 10, sbx + 24, py_btn + 22), radius=2, fill=(255, 255, 255))
    elif bool(committed or composing_py):
        d.ellipse((sbx, py_btn - 2, sbx + 36, py_btn + 34), fill=(17, 24, 39))
        d.text((sbx + 11, py_btn + 3), "↑", font=get_font(20, True), fill=(255, 255, 255))
    else:
        d.ellipse((sbx, py_btn - 2, sbx + 36, py_btn + 34), fill=(235, 237, 242))
        for k, bh in enumerate([8, 16, 12, 6]):
            vx = sbx + 10 + k * 5
            d.rounded_rectangle((vx, py_btn + 16 - bh // 2, vx + 2, py_btn + 16 + bh // 2), radius=1, fill=(30, 41, 59))


def draw_wechat_payoff(img, d, t):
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

    con_w = 236; cx0 = x + rail_w
    d.rectangle((cx0, y + 1, cx0 + con_w, y + h - 1), fill=(235, 234, 232))
    d.line((cx0 + con_w, y + 1, cx0 + con_w, y + h - 1), fill=(216, 215, 213), width=1)
    d.rectangle((cx0, y + 1, cx0 + con_w, y + 66), fill=(247, 247, 247))
    round_rect(d, (cx0 + 12, y + 18, cx0 + con_w - 46, y + 48), 5, fill=(226, 226, 226))
    d.text((cx0 + 40, y + 24), "搜索", font=get_font(14), fill=(135, 135, 135))
    round_rect(d, (cx0 + con_w - 38, y + 18, cx0 + con_w - 10, y + 48), 5, fill=(226, 226, 226))
    d.text((cx0 + con_w - 30, y + 20), "+", font=get_font(19, True), fill=(100, 100, 100))

    opened_prop = t >= 99.5
    v24_kit.draw_v24_wechat_contacts(img, d, cx0, y, con_w, "物业-滨江社区" if opened_prop else "老爸", '[语音] 6"', "00:16", "南段步道又裂宽了，切勿靠近…", "00:16", not opened_prop, V24)
    if not opened_prop:
        pr_y = y + 67 + 2 * 78
        d.ellipse((cx0 + 45, pr_y + 9, cx0 + 63, pr_y + 27), fill=(250, 81, 81))
        d.text((cx0 + 50, pr_y + 10), "1", font=get_font(12, True), fill=(255, 255, 255))

    chat_x, chat_w = cx0 + con_w + 1, w - rail_w - con_w - 2
    d.rectangle((chat_x, y + 1, x + w - 1, y + h - 1), fill=(245, 245, 245))
    d.line((chat_x, y + 66, x + w - 1, y + 66), fill=(228, 228, 228), width=1)
    d.text((chat_x + 22, y + 22), "物业-滨江社区" if opened_prop else "老爸", font=get_font(22, True), fill=(25, 25, 25))
    draw_win_controls(d, x + w - 6, y + 6)

    if not opened_prop:
        d.text((chat_x + chat_w // 2 - 20, y + 92), "00:16", font=get_font(14), fill=(165, 165, 165))
        img.paste(V24.avs["dad"], (chat_x + 18, y + 124), V24.avs["dad"])
        round_rect(d, (chat_x + 76, y + 124, chat_x + 510, y + 206), 6, fill=(255, 255, 255), outline=(232, 232, 232))
        draw_wrapped(d, "哎呀，你瞎担心什么呢，大晴天能有什么事，赶紧早点睡吧儿子。", chat_x + 94, y + 138, 396, get_font(20), (35, 35, 35), 8)
    else:
        d.text((chat_x + chat_w // 2 - 24, y + 92), "00:16", font=get_font(14), fill=(165, 165, 165))
        img.paste(V24.avs["grp_prop"], (chat_x + 18, y + 126), V24.avs["grp_prop"])
        bx, by, bw, bh = chat_x + 76, y + 126, chat_w - 102, 290
        round_rect(d, (bx, by, bx + bw, by + bh), 10, fill=(255, 255, 255), outline=(226, 232, 240), width=1)
        d.rectangle((bx + 1, by + 2, bx + 7, by + bh - 2), fill=(185, 28, 28))
        d.text((bx + 24, by + 20), "【滨江社区安全提醒】", font=get_font(21, True), fill=(185, 28, 28))
        notice_txt = "昨晚江面涨水，滨江步道南段石阶边缘出现渗水裂缝，刚才巡检发现裂缝再次加宽，预计明晚安排工程队封路检修，请附近垂钓居民暂避。"
        draw_wrapped(d, notice_txt, bx + 24, by + 62, bw - 48, get_font(22, True), (25, 25, 25), 12)
        d.text((bx + 24, by + 240), "发布单位：滨江街道物业管理处", font=get_font(16), fill=(120, 128, 140))

        if t >= 115.8:
            # Chen Mo's resolute counter-attack bubble sent to Property Management!
            f_me = get_font(19)
            me_txt = "不能等明晚！我现在就打 12345 申请中午立刻封路！"
            mlines = wrap_cjk(d, me_txt, 405, f_me)
            mbw = max(d.textlength(ln, font=f_me) for ln in mlines) + 32
            mbh = len(mlines) * 28 + 20
            mby = by + bh + 22
            max_x = x + w - 62; mbx = max_x - 14 - mbw
            img.paste(V24.avs["mo"], (max_x, mby), V24.avs["mo"])
            round_rect(d, (mbx, mby, mbx + mbw, mby + mbh), 5, fill=(149, 236, 105))
            d.polygon([(mbx + mbw - 1, mby + 14), (mbx + mbw + 6, mby + 21), (mbx + mbw - 1, mby + 28)], fill=(149, 236, 105))
            mcy = mby + 10
            for ln in mlines:
                d.text((mbx + 16, mcy), ln, font=f_me, fill=(25, 25, 25)); mcy += 28

    comp_y = y + h - 246
    d.rectangle((chat_x, comp_y, x + w - 1, y + h - 1), fill=(245, 245, 245))
    d.line((chat_x, comp_y, x + w - 1, comp_y), fill=(228, 228, 228), width=1)
    committed, composing_py, cand_str = "", "", None
    if 108.4 <= t < 115.8:
        committed, composing_py, cand_str = eval_keystroke_ime(IME_COUNTER_ROAD, (t - 108.4) / 6.9)
    tx0, ty0, f_in = chat_x + 20, comp_y + 42, get_font(21)
    if committed or composing_py:
        max_in_w = chat_w - 44
        in_lines = wrap_cjk(d, committed, max_in_w, f_in) if committed else [""]
        cy_in = ty0
        for idx_l, ln in enumerate(in_lines):
            d.text((tx0, cy_in), ln, font=f_in, fill=(25, 25, 25))
            if idx_l < len(in_lines) - 1: cy_in += 31
        cur_x_in = tx0 + d.textlength(in_lines[-1], font=f_in)
        if composing_py:
            pw = d.textlength(composing_py, font=f_in)
            if cur_x_in + pw > tx0 + max_in_w: cy_in += 31; cur_x_in = tx0
            d.text((cur_x_in, cy_in), composing_py, font=f_in, fill=(37, 99, 235))
            d.line((cur_x_in, cy_in + 26, cur_x_in + pw, cy_in + 26), fill=(37, 99, 235), width=2)
            cur_x_in += pw
        d.rectangle((cur_x_in + 2, cy_in + 2, cur_x_in + 5, cy_in + 26), fill=(25, 25, 25))
        if composing_py and cand_str:
            ix = int(clamp(cur_x_in - 30, chat_x + 14, x + w - 300)); iy = cy_in + 36
            bw = max(230, int(d.textlength(cand_str, font=get_font(18)) + 34))
            round_rect(d, (ix, iy, ix + bw, iy + 74), 8, fill=(255, 255, 255), outline=(203, 213, 225), width=1)
            d.text((ix + 12, iy + 7), composing_py, font=get_font(17, True), fill=(37, 99, 235))
            d.line((ix + 10, iy + 33, ix + bw - 10, iy + 33), fill=(238, 242, 247), width=1)
            d.text((ix + 12, iy + 40), cand_str, font=get_font(18), fill=(30, 41, 59))
    ready = bool(committed or composing_py)
    round_rect(d, (x + w - 134, y + h - 56, x + w - 20, y + h - 18), 5, fill=(7, 193, 96) if ready else (233, 233, 233))
    d.text((x + w - 108, y + h - 48), "发送(S)", font=get_font(17, True), fill=(255, 255, 255) if ready else (7, 193, 96))


def apply_ep2_fx(frame_bgr, t):
    for gt in [0.60, 39.5, 56.1]:
        if gt <= t <= gt + 0.12:
            out = frame_bgr.copy()
            out[:, 3:, 2] = frame_bgr[:, :-3, 2]; out[:, :-3, 0] = frame_bgr[:, 3:, 0]
            return out
    if 117.18 <= t < 117.30:
        u = clamp((t - 117.18) / 0.12, 0.0, 1.0)
        out = np.zeros_like(frame_bgr); cy = H // 2
        if u < 0.65:
            half_h = max(3, int((H // 2) * ((1.0 - u / 0.65) ** 2.2)))
            sq = cv2.resize(frame_bgr, (W, max(2, half_h * 2)), interpolation=cv2.INTER_AREA)
            out[cy - half_h:cy - half_h + sq.shape[0], :] = sq
            cv2.line(out, (0, cy), (W, cy), (245, 250, 255), 3)
        else:
            wl = max(4, int(W * (1.0 - (u - 0.65) / 0.35)))
            cv2.line(out, ((W - wl)//2, cy), ((W + wl)//2, cy), (255, 255, 255), 4)
        return out
    return frame_bgr


def make_blackout_frame(t):
    frame = np.zeros((H, W, 3), dtype=np.uint8)
    if t < 118.0: return frame
    pil_im = Image.fromarray(frame, mode="RGB"); d = ImageDraw.Draw(pil_im)
    a1 = clamp((t - 118.0) / 0.8, 0.0, 1.0)
    a2 = clamp((t - 120.0) / 1.0, 0.0, 1.0) if t >= 120.0 else 0.0
    if a1 > 0:
        c1 = int(248 * a1); f1 = get_font(44, True); t1 = "前十四次，我用命换他活着。"
        d.text(((W - d.textlength(t1, font=f1)) / 2, 830), t1, font=f1, fill=(c1, c1, c1))
    if a2 > 0:
        c2 = int(218 * a2); f2 = get_font(40, False); t2 = "这一次，我谁都不让出事。"
        d.text(((W - d.textlength(t2, font=f2)) / 2, 930), t2, font=f2, fill=(c2, c2, c2))
    out = cv2.cvtColor(np.array(pil_im), cv2.COLOR_RGB2BGR)
    if 118.0 <= t < 118.25:
        ab = max(1, int(5 * (1.0 - (t - 118.0) / 0.25)))
        res = out.copy(); res[:, ab:, 2] = out[:, :-ab, 2]; res[:, :-ab, 0] = out[:, ab:, 0]
        return res
    return out


def main():
    t0 = time.time()
    os.makedirs(INT_DIR, exist_ok=True); os.makedirs(OUT_DIR, exist_ok=True)
    subprocess.run([sys.executable, AUDIO_SCRIPT], check=True)
    # Audio already built & FFT-verified by build_2036_ep02_uncanny_audio.py!

    hosp_raw = Image.open(HOSPITAL_PHOTO_PATH).convert("RGB")
    hw, hh = hosp_raw.size
    hosp_thumb = hosp_raw.crop((0, 0, int(hw * 0.92), int(hh * 0.92))).resize((460, 334), Image.Resampling.LANCZOS)
    echo_icons = build_echo_light_icons()
    base_wp = build_light_layered_desktop()

    # Sidebar row y center for loop l_id (row idx = 15 - l_id): SY+30+96 + idx*78 + 35 = 225 + idx*78
    act1_moves = []
    act1_clicks = [3.0, 5.2, 6.8, 8.0, 9.0, 9.8, 10.6, 11.4, 12.1, 12.8, 13.5, 14.2, 15.0]
    prev_y = 225 + 14 * 78
    for idx_m, ct in enumerate(act1_clicks):
        target_l = idx_m + 2
        ny = 225 + (15 - target_l) * 78
        act1_moves.append((ct - 0.30, ct - 0.04, 190, prev_y, 190, ny))
        prev_y = ny
    act1_moves.append((15.30, 15.65, 190, prev_y, 880, 150))

    moves = act1_moves + [
        (22.50, 22.95, 880, 150, 390, 1365), (28.55, 28.95, 390, 1365, 945, 1435),
        (29.25, 29.55, 945, 1435, 880, 420), (46.50, 46.95, 880, 420, 390, 1365),
        (52.75, 53.15, 390, 1365, 945, 1435), (53.45, 53.75, 945, 1435, 880, 420),
        (61.95, 62.35, 880, 420, 355, 765),  (62.65, 62.95, 355, 765, 880, 765),
        (94.50, 94.95, 880, 765, 540, 1735), (99.00, 99.45, 540, 1735, 240, 355),
        (99.75, 100.05, 240, 355, 870, 560), (107.80, 108.15, 870, 560, 440, 1310),
        (115.30, 115.65, 440, 1310, 920, 1445), (115.90, 116.20, 920, 1445, 870, 760),
    ]
    clicks = act1_clicks + [23.0, 29.0, 47.0, 53.2, 62.4, 95.0, 99.5, 108.2, 115.7]
    cam_kf = [
        (0.0, 1.00, 540, 960), (22.0, 1.00, 540, 960),
        (23.2, 1.32, 520, 1360), (28.8, 1.32, 520, 1360), (30.2, 1.04, 540, 660),
        (46.5, 1.02, 540, 820), (47.2, 1.32, 520, 1360), (53.0, 1.32, 520, 1360),
        (56.2, 1.06, 540, 680), (68.0, 1.02, 540, 780), (94.8, 1.00, 540, 960),
        (101.5, 1.10, 550, 540), (107.5, 1.10, 550, 540), (108.5, 1.24, 610, 1320), (115.2, 1.24, 610, 1320), (116.0, 1.02, 550, 760), (117.3, 1.02, 550, 760),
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
        int(10.0 * FPS): os.path.join(INT_DIR, "c2036_ep02_v28_light_qc_01_all14.png"),
        int(70.0 * FPS): os.path.join(INT_DIR, "c2036_ep02_v28_light_qc_02_hospital.png"),
        int(116.4 * FPS): os.path.join(INT_DIR, "c2036_ep02_v28_light_qc_03_wechat.png"),
    }

    for fidx in range(TOTAL_FRAMES):
        t = fidx / FPS
        if t >= 117.3:
            out_bgr = make_blackout_frame(t)
        else:
            active_app = "wechat" if t >= 95.0 else "ai"
            cx, cy_c, cp = v24_kit.eval_move_click_hold(t, moves, clicks, start_pos=(190, 1317))
            frame_pil = base_wp.copy()
            d = ImageDraw.Draw(frame_pil)
            if active_app == "wechat":
                draw_wechat_payoff(frame_pil, d, t)
            else:
                draw_echo_ep2_light_window(frame_pil, d, echo_icons, hosp_thumb, t)
            draw_light_taskbar(frame_pil, d, t, active_app, echo_icons)
            v24_kit.draw_cursor_and_ripple(d, cx, cy_c, cp)
            raw_bgr = cv2.cvtColor(np.array(frame_pil), cv2.COLOR_RGB2BGR)
            zm, fx, fy = v24_kit.eval_camera(t, cam_kf)
            out_bgr = v24_kit.apply_virtual_camera(raw_bgr, zm, fx, fy)
            out_bgr = apply_ep2_fx(out_bgr, t)

        if fidx in preview_targets:
            cv2.imwrite(preview_targets[fidx], out_bgr)
        ff.stdin.write(out_bgr.tobytes())
        if (fidx + 1) % 375 == 0 or fidx == TOTAL_FRAMES - 1:
            print(f"  Progress: {fidx + 1}/{TOTAL_FRAMES} ({(fidx + 1) / TOTAL_FRAMES * 100:.1f}%) · {time.time() - t0:.1f}s")

    ff.stdin.close()
    err = ff.stderr.read().decode("utf-8", errors="ignore")
    ret = ff.wait()
    if ret != 0:
        print("FFMPEG ERROR:", err[-1500:]); sys.exit(ret)
    if os.path.exists(AUDIO_WAV): os.remove(AUDIO_WAV)
    sz = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"DONE ECHO V28 PURE LIGHT EP02! {OUT_MP4} ({sz:.2f} MB) in {time.time() - t0:.1f}s")
    for p in preview_targets.values(): print("PREVIEW:", os.path.abspath(p))


if __name__ == "__main__":
    main()
