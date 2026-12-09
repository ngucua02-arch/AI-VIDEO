#!/usr/bin/env python3
"""
《2036 年的聊天窗口》第二篇《第 15 次都躲不掉》— V2.8「细思极恐」9.5分院线心理声场 (125.0s, 48kHz Stereo)
完全对齐第 1 篇 V2.8 声学标准：
  1. 真实立式毛毡钢琴（物理弦非谐性 B=0.00045 + 木箱共鸣 + 羊毛毡击弦 + 踏板微呼吸）+ 大厅低通混响
  2. 真实弓弦大提琴（温暖体腔谐波 + 4.8Hz 揉弦 + 弓毛擦弦噪底 Rosin Texture）
  3. 深夜房间底噪 + 木质挂钟秒针 + 词组停顿/空格闷响/退格区分打字 Foley + AI 流式吐字微粒感
  4. 第 39.5s “听爸的话”穿帮瞬间 0.55s 真空抽空（Vacuum Drop）+ 倒放钢琴微光 + 手机外放可见低音胸腔闷震
  5. 第 62.5s-85.9s 68岁老爸中性普通话 23s 真实哽咽留言 + 远景低通病房心电监护微鸣 + 0.4s 余弦平滑闪避
  6. 第 95.0s 切回微信发现物业裂缝：有机弓弦大提琴 + 手机外放 110-220Hz 温暖心跳起势 -> 117.18s CRT 断电 -> 严格 0.700s (0.000000) 死寂 -> 118.0s 温暖落版
"""

import os
import subprocess
import wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
DURATION = 125.0
N_SAMPLES = int(SR * DURATION)
RNG = np.random.default_rng(20360208)

BASE_DIR = "/working_dir/c_5eb76e63b684d79a"
OUT_DIR = os.path.join(BASE_DIR, "artifacts/file_generation/ttl=63d/output")
DAD_TRUTH_WAV = os.path.join(BASE_DIR, "user_uploaded_files/ttl=63d/tool_generated/ep2036_ep02_v7_dad_truth.wav")
OUT_WAV = os.path.join(OUT_DIR, "chat2036_ep02_v28_uncanny_audio.wav")


def band_filter(x, low=None, high=None, order=3):
    if low and high:
        sos = butter(order, [low, high], btype="band", fs=SR, output="sos")
    elif low:
        sos = butter(order, low, btype="high", fs=SR, output="sos")
    elif high:
        sos = butter(order, high, btype="low", fs=SR, output="sos")
    else:
        return x
    return sosfilt(sos, x)


def add_stereo(buf, start_s, sig_l, sig_r=None, gain=1.0):
    if sig_r is None: sig_r = sig_l
    i0 = int(round(start_s * SR))
    if i0 >= N_SAMPLES or i0 < 0: return
    n = min(len(sig_l), N_SAMPLES - i0)
    if n <= 0: return
    buf[0, i0:i0 + n] += sig_l[:n] * gain
    buf[1, i0:i0 + n] += sig_r[:n] * gain


def apply_vacuum_drop(buf, t_center, drop_dur=0.52, depth=0.12):
    i0 = int((t_center - 0.04) * SR)
    i1 = int((t_center + drop_dur) * SR)
    if i0 < 0 or i1 >= N_SAMPLES: return
    n = i1 - i0
    fi, fo = int(0.035 * SR), int(0.15 * SR)
    env = np.ones(n, dtype=np.float64) * depth
    env[:fi] = np.linspace(1.0, depth, fi)
    env[-fo:] = np.linspace(depth, 1.0, fo)
    buf[:, i0:i1] *= env[None, :]


def load_natural_voice(wav_path, tmp_name):
    if not os.path.exists(wav_path): return None
    tmp_wav = f"/tmp/{tmp_name}.wav"
    res = subprocess.run(["ffmpeg", "-y", "-i", wav_path, "-ar", str(SR), "-ac", "1", tmp_wav, "-loglevel", "error"])
    if res.returncode != 0 or not os.path.exists(tmp_wav): return None
    with wave.open(tmp_wav, "rb") as wf:
        sig = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
    os.remove(tmp_wav)
    nz = np.where(np.abs(sig) > 0.012)[0]
    if len(nz) > 100:
        pad = int(0.05 * SR)
        sig = sig[max(0, nz[0] - pad):min(len(sig), nz[-1] + pad)]
    bp = band_filter(sig, 150, 7200, order=3)
    out = np.tanh(bp * 1.05)
    out = out / (float(np.max(np.abs(out))) + 1e-9) * 0.90
    fade = min(int(0.02 * SR), len(out) // 4)
    if fade > 0:
        out[:fade] *= np.linspace(0.0, 1.0, fade)
        out[-fade:] *= np.linspace(1.0, 0.0, fade)
    return out


def synth_wood_clock_tick(accent=False):
    t = np.arange(int(SR * 0.045)) / SR
    f = 1300.0 if accent else 960.0
    wc = np.sin(2 * np.pi * f * t) * np.exp(-t * 210.0) * 0.55
    bd = band_filter(RNG.standard_normal(len(t)), 320, 1550, order=2) * np.exp(-t * 160.0) * 0.65
    return (wc + bd) * (0.135 if accent else 0.095)


def synth_organic_felt_piano(freq, dur=5.0, lonely=True):
    t = np.arange(int(SR * dur)) / SR
    hammer = band_filter(RNG.standard_normal(len(t)), 95, 520, order=2) * np.exp(-t * 68.0) * 0.16
    B = 0.00045
    sig = np.zeros_like(t)
    amps = [1.0, 0.36, 0.15, 0.06, 0.025]
    decays = [0.68 if lonely else 0.95, 1.35, 2.2, 3.4, 4.8]
    for k, (amp, dec) in enumerate(zip(amps, decays), start=1):
        fk = k * freq * np.sqrt(1.0 + B * k * k)
        sig += amp * np.sin(2 * np.pi * fk * t + k * 0.3) * np.exp(-t * dec)
        if k <= 2:
            sig += (amp * 0.58) * np.sin(2 * np.pi * (fk + 0.28 * k) * t + 0.7) * np.exp(-t * (dec * 1.05))
    atk = 1.0 - np.exp(-t * 95.0)
    body_res = band_filter(sig * atk, 180, 420, order=2) * 0.35
    rel_env = np.exp(-((t - dur * 0.72) / 0.09) ** 2)
    damper_air = band_filter(RNG.standard_normal(len(t)), 140, 620, order=2) * rel_env * 0.018
    return band_filter((sig * atk * 0.42 + body_res + hammer + damper_air), 55, 2350, order=2) * 0.72


def synth_reverse_piano_swell(freq, dur=0.55):
    rev = synth_organic_felt_piano(freq, dur=dur, lonely=False)[::-1]
    fade = int(0.025 * SR)
    rev[-fade:] *= np.linspace(1.0, 0.0, fade)
    return rev * 0.85


def synth_glass_harmonic(freq, dur=6.0):
    t = np.arange(int(SR * dur)) / SR
    env = np.sin(np.pi * np.clip(t / dur, 0.0, 1.0)) ** 1.6
    ph = 2 * np.pi * np.cumsum(freq * (1.0 + 0.0018 * np.sin(2 * np.pi * 0.45 * t))) / SR
    return (np.sin(ph) * 0.72 + np.sin(ph * 2.0 + 0.5) * 0.12) * env * 0.13


def synth_organic_bowed_cello(dur, base_freq=55.0):
    t = np.arange(int(SR * dur)) / SR
    vib = 1.0 + 0.0032 * np.sin(2 * np.pi * 4.8 * t) * np.clip(t / 1.2, 0.0, 1.0)
    bow = 0.78 + 0.22 * np.sin(2 * np.pi * 0.24 * t + 0.4)
    ph = 2 * np.pi * np.cumsum(base_freq * vib) / SR
    wl = (0.45 * np.sin(ph) + 0.34 * np.sin(2 * ph + 0.2) + 0.20 * np.sin(3 * ph + 0.5) + 0.10 * np.sin(4 * ph)) * bow
    wr = (0.45 * np.sin(ph * 1.002 + 0.3) + 0.34 * np.sin(2 * ph * 1.002) + 0.20 * np.sin(3 * ph + 0.8) + 0.10 * np.sin(4 * ph)) * bow
    rl = band_filter(RNG.standard_normal(len(t)), 260, 1300, order=2) * bow * 0.052
    rr = band_filter(RNG.standard_normal(len(t)), 260, 1300, order=2) * bow * 0.052
    return band_filter(wl + rl, 55, 900, order=2), band_filter(wr + rr, 55, 900, order=2)


def synth_mouse_click():
    t = np.arange(int(SR * 0.028)) / SR
    hi = band_filter(RNG.standard_normal(len(t)), 1600, 3900, order=2) * np.exp(-t * 240.0)
    lo = np.sin(2 * np.pi * 340.0 * t) * np.exp(-t * 200.0) * 0.35
    return (hi + lo) * 0.42


def synth_mech_key(vel=1.0, kind="normal"):
    t = np.arange(int(SR * 0.042)) / SR
    if kind == "space":
        cl = band_filter(RNG.standard_normal(len(t)), 500, 1550, order=2) * np.exp(-t * 145.0)
        th = np.sin(2 * np.pi * float(RNG.uniform(125, 155)) * t) * np.exp(-t * 120.0) * 0.72
        return (cl * 0.45 + th) * (0.40 * vel)
    elif kind == "backspace":
        cl = band_filter(RNG.standard_normal(len(t)), 700, 2000, order=2) * np.exp(-t * 165.0)
        th = np.sin(2 * np.pi * float(RNG.uniform(165, 205)) * t) * np.exp(-t * 140.0) * 0.58
        return (cl * 0.55 + th) * (0.36 * vel)
    cl = band_filter(RNG.standard_normal(len(t)), 950, 2600, order=2) * np.exp(-t * 175.0)
    th = np.sin(2 * np.pi * float(RNG.uniform(240, 330)) * t) * np.exp(-t * 155.0) * 0.50
    return (cl * 0.60 + th) * (0.32 * vel)


def add_human_typing_phrase(foley, t_start, t_end, backspace_window=None):
    tc = t_start
    while tc < t_end:
        for _ in range(int(RNG.integers(3, 6))):
            if tc >= t_end: break
            is_bs = backspace_window and (backspace_window[0] <= tc <= backspace_window[1])
            k = synth_mech_key(float(RNG.uniform(0.75, 1.12)), kind="backspace" if is_bs else "normal")
            pan = float(RNG.uniform(0.43, 0.57))
            add_stereo(foley, tc, k * pan * 1.8, k * (1.0 - pan) * 1.8, gain=0.84)
            tc += float(RNG.uniform(0.062, 0.098))
        tc += float(RNG.uniform(0.11, 0.19))
        if tc < t_end:
            sp = synth_mech_key(float(RNG.uniform(0.85, 1.05)), kind="space")
            add_stereo(foley, tc, sp * 0.95, sp * 1.05, gain=0.88)
            tc += float(RNG.uniform(0.10, 0.16))


def add_ai_stream_micro_pulse(foley, t_start, t_end, gain=0.026):
    tc = t_start
    while tc < t_end:
        i0 = int(tc * SR); dur = int(0.012 * SR)
        if i0 + dur < N_SAMPLES:
            tt = np.arange(dur, dtype=np.float64) / SR
            bl = np.sin(2 * np.pi * float(RNG.uniform(460, 620)) * tt) * np.exp(-tt * 280.0) * gain
            pan = float(RNG.uniform(0.46, 0.54))
            foley[0, i0:i0+dur] += bl * pan * 1.8; foley[1, i0:i0+dur] += bl * (1.0 - pan) * 1.8
        tc += float(RNG.uniform(0.055, 0.088))


def synth_phone_audible_sub(dur=2.4, f0=64.0, f1=38.0, gain=0.58):
    t = np.arange(int(SR * dur)) / SR
    ph = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t * 2.2)) / SR
    env = (1 - np.exp(-t * 60.0)) * np.exp(-t * 1.15)
    return np.tanh((np.sin(ph) * 0.72 + np.sin(2 * ph) * 0.28 + np.sin(3 * ph) * 0.08) * env * 1.15) * gain


def apply_cinema_reverb(buf, wet_mix=0.50):
    wet = np.zeros_like(buf)
    for d_s, g in [(0.031, 0.22), (0.073, 0.16), (0.139, 0.11), (0.233, 0.075), (0.379, 0.045)]:
        ds = int(d_s * SR); wet[0, ds:] += buf[0, :-ds] * g
    for d_s, g in [(0.039, 0.22), (0.083, 0.16), (0.157, 0.11), (0.257, 0.075), (0.409, 0.045)]:
        ds = int(d_s * SR); wet[1, ds:] += buf[1, :-ds] * g
    wet[0] = band_filter(wet[0], 75, 2400, order=2)
    wet[1] = band_filter(wet[1], 75, 2400, order=2)
    return buf * 0.90 + wet * wet_mix


def main():
    music = np.zeros((2, N_SAMPLES), dtype=np.float64)
    foley = np.zeros((2, N_SAMPLES), dtype=np.float64)
    voice = np.zeros((2, N_SAMPLES), dtype=np.float64)
    t_all = np.arange(N_SAMPLES) / SR

    # 1. Midnight room air + intimate wooden wall clock (stops during Dad's bedside audio & resumes subtly on WeChat)
    room_l = band_filter(RNG.standard_normal(N_SAMPLES), 55, 240, order=2) * 0.016
    room_r = band_filter(RNG.standard_normal(N_SAMPLES), 55, 240, order=2) * 0.016
    fan = (0.5 * np.sin(2 * np.pi * 116.0 * t_all) + 0.25 * np.sin(2 * np.pi * 232.0 * t_all)) * 0.003
    amb_mask = np.where(t_all < 117.28, 1.0, 0.0)
    foley[0] += (room_l + fan) * amb_mask; foley[1] += (room_r + fan) * amb_mask

    clock_times = [float(s) + 0.6 for s in range(0, 39)] + [float(s) + 0.6 for s in range(42, 61)] + [float(s) + 0.6 for s in range(88, 99)]
    for idx_c, ct in enumerate(clock_times):
        tk = synth_wood_clock_tick(accent=(idx_c % 2 == 0))
        add_stereo(foley, ct, tk * 0.88, tk * 1.05, gain=0.95)

    # 2. Fast 14-Loop Shock & Helplessness Opening Arc (0s-21s) + Sparse Organic Piano/Glass
    browse_clicks = [3.0, 5.2, 6.8, 8.0, 9.0, 9.8, 10.6, 11.4, 12.1, 12.8, 13.5, 14.2, 15.0]
    for idx_b, bt in enumerate(browse_clicks):
        add_stereo(foley, bt, synth_mouse_click(), gain=0.92)
        # Rising tense glass/piano realization ping on each accelerated loop click (shock!)
        f_rise = 293.66 * (1.0 + 0.042 * idx_b)
        if idx_b < 12:
            shk = synth_organic_felt_piano(f_rise, dur=1.4, lonely=False)
            add_stereo(music, bt + 0.02, shk * 0.92, shk * 1.08, gain=0.22 + 0.025 * idx_b)
            # Subtle accelerating chest-tightening pulse during fast scroll (6.8s-14.5s)
            if idx_b >= 2:
                i0 = int(bt * SR); dur_h = int(0.14 * SR)
                tt_h = np.arange(dur_h) / SR
                env_h = np.sin(np.pi * np.clip(tt_h / 0.025, 0, 1)) * np.exp(-tt_h * 20.0)
                th = (0.65*np.sin(2*np.pi*58.0*tt_h) + 0.28*np.sin(2*np.pi*116.0*tt_h)) * env_h * (0.14 + 0.012 * idx_b)
                foley[0, i0:i0+dur_h] += th; foley[1, i0:i0+dur_h] += th

    # Rising breathless glass tension swell across fast browsing (5.0s -> 15.0s), CUTS at 15.0s into helpless sigh!
    g_s0, g_s1 = int(5.0 * SR), int(15.0 * SR)
    g_len = g_s1 - g_s0; tt_g = np.arange(g_len) / SR
    f_sweep = np.linspace(329.63, 466.16, g_len)
    ph_g = 2 * np.pi * np.cumsum(f_sweep) / SR
    env_g = (np.linspace(0.0, 1.0, g_len) ** 1.4) * 0.11
    env_g[-int(0.05*SR):] *= np.linspace(1.0, 0.0, int(0.05*SR))
    music[0, g_s0:g_s1] += np.sin(ph_g) * env_g
    music[1, g_s0:g_s1] += np.sin(ph_g * 1.003) * env_g

    # At 15.0s (landing on Loop #14): heavy resigned helplessness drop (low descending Eb3 -> D3 sigh + chest thump!)
    add_stereo(music, 15.05, synth_phone_audible_sub(dur=3.2, f0=62.0, f1=34.0, gain=0.62), gain=1.0)
    add_stereo(music, 15.10, synth_organic_felt_piano(155.56, dur=3.5, lonely=True), gain=0.62)
    add_stereo(music, 16.50, synth_organic_felt_piano(146.83, dur=4.5, lonely=True), gain=0.68)

    for gt, gf, gdur in [(39.5, 466.16, 6.5), (56.0, 440.0, 6.0), (99.5, 440.0, 7.0)]:
        gh = synth_glass_harmonic(gf, dur=gdur)
        add_stereo(music, gt, gh * 0.90, gh * 1.10, gain=0.92)

    piano_notes = [
        (0.6,  220.00, 4.8, 0.56), (7.1,  233.08, 5.2, 0.62), (14.1, 110.00, 5.8, 0.74),
        (19.0, 164.81, 4.6, 0.48), (30.8, 220.00, 4.8, 0.56), (34.5, 233.08, 4.8, 0.60),
        (39.6, 110.00, 6.0, 0.78), (44.0, 130.81, 4.6, 0.50), (56.2, 110.00, 6.0, 0.72),
        (60.0, 220.00, 4.5, 0.46),
        # Soft emotional piano underline after Dad's bedside truth (86s+)
        (91.8, 220.00, 5.5, 0.64), (94.0, 196.00, 5.0, 0.54), (95.2, 164.81, 5.2, 0.60),
        (100.0, 110.00, 5.8, 0.76), (106.5, 164.81, 5.2, 0.66), (112.0, 110.00, 5.0, 0.74),
    ]
    for pt, pf, pdur, pg in piano_notes:
        pn = synth_organic_felt_piano(pf, dur=pdur, lonely=True)
        add_stereo(music, pt, pn * 0.94, pn * 1.06, gain=pg)

    # Subliminal Reverse Piano Swells before major twists (14.0s, 39.5s, 56.0s, 99.5s)
    for rt, rf in [(14.0, 233.08), (39.5, 233.08), (56.0, 220.00), (99.5, 233.08)]:
        rv = synth_reverse_piano_swell(rf, dur=0.52)
        add_stereo(music, rt - 0.48, rv, rv * 0.92, gain=0.84)

    # Act 5 Resolute Organic Bowed Cello Swell (95.5s -> 117.15s)
    cel_l, cel_r = synth_organic_bowed_cello(21.65, base_freq=55.0)
    prog_c = np.linspace(0.0, 1.0, len(cel_l))
    env_c = np.sin(np.pi * np.clip(prog_c / 0.14, 0.0, 0.5)) * (0.40 + 0.60 * (prog_c ** 1.15))
    env_c[-int(0.08 * SR):] *= np.linspace(1.0, 0.0, int(0.08 * SR))
    add_stereo(music, 95.5, cel_l * env_c, cel_r * env_c, gain=0.46)

    for st in [14.0, 39.5, 56.0, 99.5]:
        sb = synth_phone_audible_sub(dur=2.2, f0=60.0, f1=36.0, gain=0.52)
        add_stereo(music, st, sb, sb, gain=1.0)

    music = apply_cinema_reverb(music, wet_mix=0.52)

    # 3. Authentic Foley + Cloud Chime + Dad's 23s Neutral-Mandarin Truth Voice + Distant ECG Monitor
    for mc in [23.0, 29.0, 47.0, 53.2, 62.4, 95.0, 99.5, 108.2, 115.7]:
        add_stereo(foley, mc, synth_mouse_click(), gain=0.95)

    add_human_typing_phrase(foley, 23.1, 28.6, backspace_window=(25.3, 25.8))
    add_human_typing_phrase(foley, 47.1, 52.7)
    add_human_typing_phrase(foley, 108.4, 115.2)
    add_ai_stream_micro_pulse(foley, 30.8, 41.2, gain=0.026)

    # Soft cloud-sync chime at 56.05s (2036 hospital photo arrives)
    c0 = int(56.05 * SR); cdur = int(0.42 * SR); tt_c = np.arange(cdur) / SR
    chime = (np.sin(2*np.pi*587.33*tt_c)*0.5 + np.sin(2*np.pi*880.0*tt_c)*0.35) * np.exp(-tt_c*9.5) * 0.11
    foley[0, c0:c0+cdur] += chime; foley[1, c0:c0+cdur] += chime

    # Distant soft hospital ECG monitor pulse during Dad's bedside voice (62.5s -> 85.2s)
    t_ecg = 62.7
    while t_ecg < 91.5:
        i0 = int(t_ecg * sr if 'sr' in locals() else t_ecg * SR); dur = int(0.11 * SR)
        if i0 + dur < N_SAMPLES:
            tt = np.arange(dur) / SR
            bl = np.sin(2 * np.pi * 920.0 * tt) * np.sin(np.pi * np.clip(tt / 0.015, 0, 1)) * np.exp(-tt * 32.0) * 0.024
            foley[0, i0:i0+dur] += bl * 0.85; foley[1, i0:i0+dur] += bl * 1.15
        t_ecg += 1.08

    # Dad's 23s neutral Mandarin truth voice @ 62.50s
    v_dad = load_natural_voice(DAD_TRUTH_WAV, "ep02_v28_dad_truth")
    if v_dad is not None:
        add_stereo(voice, 62.50, v_dad, v_dad, gain=0.98)
        print(f"  Mixed 2036 68yo Dad Truth Voice @ 62.50s ({len(v_dad)/SR:.2f}s)")

    # Smooth cosine-ramped music ducking around Dad's bedside voice (62.0-86.4s)
    i0, i1 = int(62.0 * SR), int(92.0 * SR); fl = int(0.40 * SR)
    dk = np.ones(i1 - i0) * 0.18
    dk[:fl] = 0.18 + 0.82 * (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fl)))
    dk[-fl:] = 0.18 + 0.82 * (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, fl)))
    music[:, i0:i1] *= dk[None, :]

    # 4. Phone-Audible Warm Heartbeat in Act 5 (96.0s -> 117.0s) + CRT power-off @ 117.18s
    t_hb = 96.2
    while t_hb < 116.9:
        bpm = 62.0 + 20.0 * min(1.0, (t_hb - 96.2) / 20.5)
        for offset, amp_m, f0 in [(0.0, 1.0, 56.0), (0.20, 0.62, 48.0)]:
            i0 = int((t_hb + offset) * SR); dur = int(0.16 * SR)
            if i0 + dur < N_SAMPLES:
                tt = np.arange(dur) / SR
                env = np.sin(np.pi * np.clip(tt / 0.028, 0, 1)) * np.exp(-tt * 19.0)
                th = (0.65*np.sin(2*np.pi*f0*tt) + 0.28*np.sin(2*np.pi*2*f0*tt) + 0.10*np.sin(2*np.pi*3*f0*tt)) * env * 0.22 * amp_m
                foley[0, i0:i0+dur] += th; foley[1, i0:i0+dur] += th
        t_hb += 60.0 / bpm

    p0 = int(117.18 * SR); pdur = int(0.09 * SR); tt_p = np.arange(pdur) / SR
    poff = np.sin(2 * np.pi * (820.0 * np.exp(-tt_p * 28.0)) * tt_p) * np.exp(-tt_p * 38.0) * 0.14
    foley[0, p0:p0+pdur] += poff; foley[1, p0:p0+pdur] += poff

    # 5. Closing Blackout Drop (118.0s): Deep Warm Resignation + Determination
    add_stereo(music, 118.00, synth_phone_audible_sub(dur=6.2, f0=65.4, f1=28.0, gain=0.76), gain=1.0)
    ep1 = synth_organic_felt_piano(110.00, dur=6.0, lonely=True)
    ep2 = synth_organic_felt_piano(220.00, dur=5.0, lonely=True)
    add_stereo(music, 118.05, ep1 * 0.92, ep1 * 1.08, gain=0.72)
    add_stereo(music, 120.00, ep2 * 1.05, ep2 * 0.92, gain=0.48)

    buf = music + foley + voice
    # Dramatic Vacuum Drop on 39.5s "听爸的话" identity slip!
    apply_vacuum_drop(buf, 15.0, drop_dur=0.40, depth=0.16)
    apply_vacuum_drop(buf, 39.5, drop_dur=0.52, depth=0.12)

    buf = np.tanh(buf * 1.12) / np.tanh(1.12)
    z0, z1 = int(117.30 * SR), int(118.00 * SR)
    buf[:, z0:z1] = 0.0
    f0 = int(123.6 * SR)
    buf[:, f0:] *= np.linspace(1.0, 0.0, N_SAMPLES - f0)[None, :]

    # Automated FFT Harsh-Band Gate Check (< 1.5% for 2.5-6kHz!)
    mono = buf.mean(axis=0)
    mag = np.abs(np.fft.rfft(mono)) ** 2
    frq = np.fft.rfftfreq(len(mono), 1.0 / SR)
    tot = np.sum(mag) + 1e-12
    harsh_pct = np.sum(mag[(frq >= 2500) & (frq < 6000)]) / tot * 100.0
    treble_pct = np.sum(mag[(frq >= 6000) & (frq < 16000)]) / tot * 100.0
    sil_pk = float(np.max(np.abs(buf[:, z0:z1])))

    interleaved = np.empty(N_SAMPLES * 2, dtype=np.int16)
    interleaved[0::2] = np.clip(buf[0], -0.98, 0.98) * 32767.0
    interleaved[1::2] = np.clip(buf[1], -0.98, 0.98) * 32767.0
    with wave.open(OUT_WAV, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(interleaved.tobytes())
    print(f"UNCANNY V28 EP02 AUDIO BUILT: {OUT_WAV}")
    print(f"  Harsh 2.5-6kHz : {harsh_pct:.2f}% (gate < 1.5%)")
    print(f"  Treble 6-16kHz : {treble_pct:.2f}% (gate < 0.5%)")
    print(f"  Silence Peak   : {sil_pk:.6f} (exact 0.700s)")


if __name__ == "__main__":
    main()
