#!/usr/bin/env python3
"""
《2036 年的聊天窗口》第一篇 — 「细思极恐」9.5 分院线心理声场终极版 (120.0s, 48kHz Stereo)
全面攻克 8.6 -> 9.5 分的 3 大声学短板：
  1. 彻底去除合成器/电钢味：
     - 真实立式毛毡钢琴（物理弦非谐性 B=0.00045 + 木箱共鸣 + 羊毛毡击弦瞬态 + 极轻踏板抬起空气呼吸声）
     - 真实弓弦大提琴（温暖谐波体腔滤波 + 4.8Hz 克制揉弦 + 随弓压起伏的低通弓毛擦弦噪底 Rosin Texture）
  2. 手机外放低频穿透增强：
     - 56Hz 闷心跳与低音大提琴同步补齐 110-220Hz 温暖胸腔二次谐波，不戴耳机刷视频号也能清晰感受压迫感
  3. 真实交互 Foley 呼吸感 + AI 极轻流式吐字微粒感 + 中段过渡牵引：
     - 真人打字改用“词组连击 → 选词停顿 → 空格键低沉闷响”真实节奏
     - Echo 思考与流式吐字期间铺设极柔微粒脉动（贴近听觉阈值，彻底消除“眼动耳静”割裂感）
     - 严格保留 5.2s 挂钟卡顿、3 处真空抽空、75.6s 倒放微光、110.5s 归零后平静滴答及 0.700s (0.000000) 绝对死寂
"""

import os
import subprocess
import wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
DURATION = 120.0
N_SAMPLES = int(SR * DURATION)
RNG = np.random.default_rng(20360950)

BASE_DIR = "/working_dir/c_5eb76e63b684d79a"
OUT_DIR = os.path.join(BASE_DIR, "artifacts/file_generation/ttl=63d/output")
DAD_V1_WAV = os.path.join(BASE_DIR, "user_uploaded_files/ttl=63d/tool_generated/ep2036_ep01_v5_dad_voice1.wav")
DAD_V2_WAV = os.path.join(BASE_DIR, "user_uploaded_files/ttl=63d/tool_generated/ep2036_ep01_v5_dad_voice2_fix.wav")
OUT_WAV = os.path.join(OUT_DIR, "chat2036_ep01_uncanny_audio.wav")

LOOP_SCHEDULE = [
    (106.80, 107.18, 13), (107.18, 107.54, 12), (107.54, 107.88, 11),
    (107.88, 108.18, 10), (108.18, 108.46, 9),  (108.46, 108.72, 8),
    (108.72, 108.96, 7),  (108.96, 109.18, 6),  (109.18, 109.38, 5),
    (109.38, 109.58, 4),  (109.58, 109.78, 3),  (109.78, 109.98, 2),
    (109.98, 110.22, 1),  (110.22, 110.50, 0),
]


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
    if sig_r is None:
        sig_r = sig_l
    i0 = int(round(start_s * SR))
    if i0 >= N_SAMPLES or i0 < 0:
        return
    n = min(len(sig_l), N_SAMPLES - i0)
    if n <= 0:
        return
    buf[0, i0:i0 + n] += sig_l[:n] * gain
    buf[1, i0:i0 + n] += sig_r[:n] * gain


def apply_vacuum_drop(buf, t_center, drop_dur=0.42, depth=0.14):
    i0 = int((t_center - 0.04) * SR)
    i1 = int((t_center + drop_dur) * SR)
    if i0 < 0 or i1 >= N_SAMPLES:
        return
    n = i1 - i0
    fade_in = int(0.035 * SR)
    fade_out = int(0.14 * SR)
    env = np.ones(n, dtype=np.float64) * depth
    env[:fade_in] = np.linspace(1.0, depth, fade_in)
    env[-fade_out:] = np.linspace(depth, 1.0, fade_out)
    buf[:, i0:i1] *= env[None, :]


def load_natural_voice(wav_path, tmp_name):
    if not os.path.exists(wav_path):
        return None
    tmp_wav = f"/tmp/{tmp_name}.wav"
    res = subprocess.run(["ffmpeg", "-y", "-i", wav_path, "-ar", str(SR), "-ac", "1", tmp_wav, "-loglevel", "error"])
    if res.returncode != 0 or not os.path.exists(tmp_wav):
        return None
    with wave.open(tmp_wav, "rb") as wf:
        sig = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
    os.remove(tmp_wav)
    nz = np.where(np.abs(sig) > 0.012)[0]
    if len(nz) > 100:
        pad = int(0.04 * SR)
        sig = sig[max(0, nz[0] - pad):min(len(sig), nz[-1] + pad)]
    bp = band_filter(sig, 160, 7200, order=3)
    out = np.tanh(bp * 1.06)
    out = out / (float(np.max(np.abs(out))) + 1e-9) * 0.88
    fade = min(int(0.018 * SR), len(out) // 4)
    if fade > 0:
        out[:fade] *= np.linspace(0.0, 1.0, fade)
        out[-fade:] *= np.linspace(1.0, 0.0, fade)
    return out


def synth_wood_clock_tick(accent=False, reverse=False):
    t = np.arange(int(SR * 0.045)) / SR
    f = 1320.0 if accent else 980.0
    wood_click = np.sin(2 * np.pi * f * t) * np.exp(-t * 210.0) * 0.55
    body = band_filter(RNG.standard_normal(len(t)), 320, 1600, order=2) * np.exp(-t * 160.0) * 0.65
    sig = (wood_click + body) * (0.145 if accent else 0.105)
    if reverse:
        sig = sig[::-1] * 1.15
    return sig


def synth_organic_felt_piano(freq, dur=5.0, lonely=True):
    """Organic upright felt piano: string inharmonicity + wooden soundboard resonance + wool hammer + subtle pedal breath."""
    t = np.arange(int(SR * dur)) / SR
    # 1. Soft wool-felt hammer thump (warm low-mid transient)
    hammer = band_filter(RNG.standard_normal(len(t)), 95, 520, order=2) * np.exp(-t * 68.0) * 0.16
    # 2. Stiff steel-string inharmonicity (fk = k * f0 * sqrt(1 + B*k^2)) + slight unison detune
    B = 0.00045
    sig = np.zeros_like(t)
    amps = [1.0, 0.36, 0.15, 0.06, 0.025]
    decays = [0.68 if lonely else 0.95, 1.35, 2.2, 3.4, 4.8]
    for k, (amp, dec) in enumerate(zip(amps, decays), start=1):
        fk = k * freq * np.sqrt(1.0 + B * k * k)
        sig += amp * np.sin(2 * np.pi * fk * t + k * 0.3) * np.exp(-t * dec)
        if k <= 2:
            # Unison second string slightly detuned (+0.28Hz) for authentic acoustic warmth
            sig += (amp * 0.58) * np.sin(2 * np.pi * (fk + 0.28 * k) * t + 0.7) * np.exp(-t * (dec * 1.05))
    atk = 1.0 - np.exp(-t * 95.0)
    # 3. Subtle wooden cabinet body resonance (180-420Hz)
    body_res = band_filter(sig * atk, 180, 420, order=2) * 0.35
    # 4. Ultra-subtle felt damper release breath near 75% of note duration
    rel_t = dur * 0.72
    rel_env = np.exp(-((t - rel_t) / 0.09) ** 2)
    damper_air = band_filter(RNG.standard_normal(len(t)), 140, 620, order=2) * rel_env * 0.018
    out = band_filter((sig * atk * 0.42 + body_res + hammer + damper_air), 55, 2400, order=2)
    return out * 0.72


def synth_reverse_piano_swell(freq, dur=0.55):
    raw = synth_organic_felt_piano(freq, dur=dur, lonely=False)
    rev = raw[::-1]
    fade = int(0.025 * SR)
    rev[-fade:] *= np.linspace(1.0, 0.0, fade)
    return rev * 0.85


def synth_glass_harmonic(freq, dur=6.0):
    t = np.arange(int(SR * dur)) / SR
    env = np.sin(np.pi * np.clip(t / dur, 0.0, 1.0)) ** 1.6
    vib = 1.0 + 0.0018 * np.sin(2 * np.pi * 0.45 * t)
    ph = 2 * np.pi * np.cumsum(freq * vib) / SR
    s = np.sin(ph) * 0.72 + np.sin(ph * 2.0 + 0.5) * 0.12
    return s * env * 0.135


def synth_organic_bowed_cello(dur, base_freq=73.42):
    """Organic bowed cello with rosin friction texture, 4.8Hz vibrato & phone-audible 147-220Hz warm harmonics."""
    t = np.arange(int(SR * dur)) / SR
    vib = 1.0 + 0.0032 * np.sin(2 * np.pi * 4.8 * t) * np.clip(t / 1.2, 0.0, 1.0)
    bow_breath = 0.78 + 0.22 * np.sin(2 * np.pi * 0.24 * t + 0.4)
    ph = 2 * np.pi * np.cumsum(base_freq * vib) / SR
    # Rich bowed harmonic series (including 2nd/3rd/4th harmonics so phone speakers hear warm cello body!)
    wave_l = (0.45 * np.sin(ph) + 0.34 * np.sin(2 * ph + 0.2) + 0.20 * np.sin(3 * ph + 0.5) + 0.10 * np.sin(4 * ph)) * bow_breath
    wave_r = (0.45 * np.sin(ph * 1.002 + 0.3) + 0.34 * np.sin(2 * ph * 1.002) + 0.20 * np.sin(3 * ph + 0.8) + 0.10 * np.sin(4 * ph)) * bow_breath
    # Authentic bowed rosin air friction noise (subtle, warm, breathes with the bow)
    rosin_l = band_filter(RNG.standard_normal(len(t)), 260, 1350, order=2) * bow_breath * 0.055
    rosin_r = band_filter(RNG.standard_normal(len(t)), 260, 1350, order=2) * bow_breath * 0.055
    out_l = band_filter(wave_l + rosin_l, 55, 920, order=2)
    out_r = band_filter(wave_r + rosin_r, 55, 920, order=2)
    return out_l, out_r


def synth_mouse_click():
    t = np.arange(int(SR * 0.028)) / SR
    hi = band_filter(RNG.standard_normal(len(t)), 1600, 4200, order=2) * np.exp(-t * 240.0)
    lo = np.sin(2 * np.pi * 340.0 * t) * np.exp(-t * 200.0) * 0.35
    return (hi + lo) * 0.42


def synth_mech_key(vel=1.0, kind="normal"):
    t = np.arange(int(SR * 0.042)) / SR
    if kind == "space":
        # Deeper, warmer muted spacebar thump for Chinese IME commit!
        click = band_filter(RNG.standard_normal(len(t)), 500, 1600, order=2) * np.exp(-t * 145.0)
        thock = np.sin(2 * np.pi * float(RNG.uniform(125, 155)) * t) * np.exp(-t * 120.0) * 0.72
        return (click * 0.45 + thock) * (0.42 * vel)
    elif kind == "backspace":
        click = band_filter(RNG.standard_normal(len(t)), 700, 2100, order=2) * np.exp(-t * 165.0)
        thock = np.sin(2 * np.pi * float(RNG.uniform(165, 205)) * t) * np.exp(-t * 140.0) * 0.58
        return (click * 0.55 + thock) * (0.38 * vel)
    else:
        click = band_filter(RNG.standard_normal(len(t)), 950, 2800, order=2) * np.exp(-t * 175.0)
        thock = np.sin(2 * np.pi * float(RNG.uniform(240, 330)) * t) * np.exp(-t * 155.0) * 0.50
        return (click * 0.62 + thock) * (0.34 * vel)


def add_human_typing_phrase(foley, t_start, t_end, backspace_window=None):
    """Authentic human typing cadence: 3-6 rapid keystrokes -> brief candidate pause -> deeper spacebar commit thump!"""
    tc = t_start
    while tc < t_end:
        burst_n = int(RNG.integers(3, 6))
        for _ in range(burst_n):
            if tc >= t_end: break
            is_bs = backspace_window and (backspace_window[0] <= tc <= backspace_window[1])
            k = synth_mech_key(float(RNG.uniform(0.75, 1.12)), kind="backspace" if is_bs else "normal")
            pan = float(RNG.uniform(0.43, 0.57))
            add_stereo(foley, tc, k * pan * 1.8, k * (1.0 - pan) * 1.8, gain=0.84)
            tc += float(RNG.uniform(0.062, 0.098))
        # Brief human IME selection pause + deeper spacebar commit!
        tc += float(RNG.uniform(0.11, 0.19))
        if tc < t_end:
            sp = synth_mech_key(float(RNG.uniform(0.85, 1.05)), kind="space")
            add_stereo(foley, tc, sp * 0.95, sp * 1.05, gain=0.88)
            tc += float(RNG.uniform(0.10, 0.16))


def add_ai_stream_micro_pulse(foley, t_start, t_end, gain=0.026):
    """Whisper-soft organic digital ink/pulse micro-ticks synced to Echo streaming text (eliminates 'moving eyes, silent ears')."""
    tc = t_start
    while tc < t_end:
        i0 = int(tc * SR); dur = int(0.012 * SR)
        if i0 + dur < N_SAMPLES:
            tt = np.arange(dur, dtype=np.float64) / SR
            f = float(RNG.uniform(460, 640))
            blip = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 280.0) * gain
            pan = float(RNG.uniform(0.46, 0.54))
            foley[0, i0:i0+dur] += blip * pan * 1.8
            foley[1, i0:i0+dur] += blip * (1.0 - pan) * 1.8
        tc += float(RNG.uniform(0.055, 0.088))


def synth_wechat_ping():
    t = np.arange(int(SR * 0.34)) / SR
    env1 = np.exp(-t * 17.0) * (1 - np.exp(-t * 380.0))
    t2 = np.maximum(0.0, t - 0.085)
    env2 = np.where(t >= 0.085, np.exp(-t2 * 14.0) * (1 - np.exp(-t2 * 380.0)), 0.0)
    return (np.sin(2 * np.pi * 987.77 * t) * env1 * 0.40 + np.sin(2 * np.pi * 1318.5 * t2) * env2 * 0.48) * 0.46


def synth_phone_vibrate():
    t = np.arange(int(SR * 0.65)) / SR
    b = (((t >= 0.00) & (t < 0.16)) | ((t >= 0.26) & (t < 0.44))).astype(np.float64)
    return band_filter((0.65 * np.sin(2 * np.pi * 162.0 * t) + 0.30 * np.sin(2 * np.pi * 324.0 * t)) * b, 90, 580, order=2) * 0.34


def synth_phone_audible_sub(dur=2.4, f0=64.0, f1=38.0, gain=0.58):
    """Deep sub-bass WITH warm 2nd harmonic (110-130Hz) so phone speakers feel the chest drop too!"""
    t = np.arange(int(SR * dur)) / SR
    freq = f1 + (f0 - f1) * np.exp(-t * 2.2)
    ph = 2 * np.pi * np.cumsum(freq) / SR
    env = (1 - np.exp(-t * 60.0)) * np.exp(-t * 1.15)
    sig = (np.sin(ph) * 0.72 + np.sin(2 * ph) * 0.28 + np.sin(3 * ph) * 0.08) * env
    return np.tanh(sig * 1.15) * gain


def apply_cinema_reverb(buf, wet_mix=0.50):
    wet = np.zeros_like(buf)
    taps_l = [(0.031, 0.22), (0.073, 0.16), (0.139, 0.11), (0.233, 0.075), (0.379, 0.045), (0.541, 0.025)]
    taps_r = [(0.039, 0.22), (0.083, 0.16), (0.157, 0.11), (0.257, 0.075), (0.409, 0.045), (0.587, 0.025)]
    for d_s, g in taps_l:
        ds = int(d_s * SR); wet[0, ds:] += buf[0, :-ds] * g
    for d_s, g in taps_r:
        ds = int(d_s * SR); wet[1, ds:] += buf[1, :-ds] * g
    wet[0] = band_filter(wet[0], 75, 2500, order=2)
    wet[1] = band_filter(wet[1], 75, 2500, order=2)
    return buf * 0.90 + wet * wet_mix


def main():
    music = np.zeros((2, N_SAMPLES), dtype=np.float64)
    foley = np.zeros((2, N_SAMPLES), dtype=np.float64)
    voice = np.zeros((2, N_SAMPLES), dtype=np.float64)
    t_all = np.arange(N_SAMPLES) / SR

    # ===== 1. Intimate Midnight Room Air + Wooden Wall Clock (5.2s Stutter + 110.5s Calm Reset) =====
    room_l = band_filter(RNG.standard_normal(N_SAMPLES), 55, 240, order=2) * 0.017
    room_r = band_filter(RNG.standard_normal(N_SAMPLES), 55, 240, order=2) * 0.017
    fan = (0.5 * np.sin(2 * np.pi * 116.0 * t_all) + 0.25 * np.sin(2 * np.pi * 232.0 * t_all)) * 0.0032
    amb_mask = np.where(t_all < 112.28, 1.0, 0.0)
    foley[0] += (room_l + fan) * amb_mask
    foley[1] += (room_r + fan) * amb_mask

    clock_times = [0.8, 1.8, 2.8, 3.8, 4.8, 5.28, 5.46, 6.8, 7.8, 8.8, 9.8]
    clock_times += [float(s) + 0.8 for s in range(11, 42)]
    clock_times += [float(s) + 0.6 for s in range(72, 97)]
    clock_times += [110.75, 111.75]
    for idx_c, ct in enumerate(clock_times):
        tk = synth_wood_clock_tick(accent=(idx_c % 2 == 0))
        add_stereo(foley, ct, tk * 0.88, tk * 1.05, gain=1.0)

    # ===== 2. Organic Felt Piano + Glass Harmonics + Bowed Cello =====
    for gt, gf, gdur in [
        (5.2, 587.33, 6.5),
        (24.0, 622.25, 5.5),
        (33.2, 587.33, 7.5),
        (68.8, 587.33, 4.2),  # Subtle mid-episode bridge pulling viewer back from WeChat to Echo!
        (75.5, 622.25, 5.5),
        (90.5, 440.00, 7.0),
    ]:
        gh = synth_glass_harmonic(gf, dur=gdur)
        add_stereo(music, gt, gh * 0.90, gh * 1.10, gain=0.95)

    piano_notes = [
        (0.6,  293.66, 4.8, 0.56),
        (6.2,  311.13, 5.4, 0.62),
        (11.1, 146.83, 6.0, 0.78),
        (15.2, 220.00, 4.8, 0.50),
        (24.1, 155.56, 5.2, 0.74),
        (33.3, 146.83, 6.2, 0.78),
        (37.5, 293.66, 4.5, 0.46),
        (69.0, 311.13, 4.2, 0.52),  # Mid-episode WeChat -> Echo uneasy bridge note!
        (73.2, 293.66, 4.8, 0.52),
        (78.4, 220.00, 5.0, 0.58),
        (83.0, 174.61, 5.4, 0.66),
        (96.8, 146.83, 4.5, 0.72),
        (99.8, 155.56, 4.5, 0.74),
        (102.0, 146.83, 5.0, 0.82),
        (105.0, 146.83, 4.8, 0.84),
    ]
    for pt, pf, pdur, pg in piano_notes:
        pn = synth_organic_felt_piano(pf, dur=pdur, lonely=True)
        add_stereo(music, pt, pn * 0.94, pn * 1.06, gain=pg)

    for rt, rf in [(5.15, 311.13), (23.95, 311.13), (33.15, 293.66), (75.55, 622.25), (101.45, 311.13)]:
        rv = synth_reverse_piano_swell(rf, dur=0.52)
        add_stereo(music, max(0.0, rt - 0.48), rv, rv * 0.92, gain=0.85)

    # Organic Bowed Cello Swell (96.5s -> 110.50s) with rosin texture & phone-audible body!
    c_dur = 14.0
    cel_l, cel_r = synth_organic_bowed_cello(c_dur, base_freq=73.42)
    prog_c = np.linspace(0.0, 1.0, len(cel_l))
    env_c = np.sin(np.pi * np.clip(prog_c / 0.14, 0.0, 0.5)) * (0.42 + 0.58 * (prog_c ** 1.25))
    env_c[-int(0.06 * SR):] *= np.linspace(1.0, 0.0, int(0.06 * SR))
    add_stereo(music, 96.5, cel_l * env_c, cel_r * env_c, gain=0.50)

    for st in [11.0, 24.0, 33.2, 101.5]:
        sb = synth_phone_audible_sub(dur=2.2, f0=64.0, f1=38.0, gain=0.56)
        add_stereo(music, st, sb, sb, gain=1.0)

    music = apply_cinema_reverb(music, wet_mix=0.52)
    music[:, int(110.52 * SR):int(113.00 * SR)] = 0.0

    # ===== 3. Human Phrase-Rhythm Foley + AI Subliminal Token Stream + Real Dad Voices =====
    for mc in [0.45, 19.05, 23.15, 28.35, 31.95, 45.0, 54.35, 59.75, 62.0, 84.85, 88.45, 92.15, 96.75]:
        add_stereo(foley, mc, synth_mouse_click(), gain=0.95)

    add_human_typing_phrase(foley, 19.2, 22.9)
    add_human_typing_phrase(foley, 28.5, 31.7)
    add_human_typing_phrase(foley, 54.5, 59.4, backspace_window=(56.4, 57.1))
    add_human_typing_phrase(foley, 85.0, 88.2)

    # Whisper-soft AI token-streaming tactile feedback
    for ts, te in [(1.1, 4.5), (5.2, 13.8), (24.0, 25.8), (33.2, 39.8), (73.0, 84.5)]:
        add_ai_stream_micro_pulse(foley, ts, te, gain=0.028)

    add_stereo(foley, 42.85, synth_phone_vibrate(), gain=1.0)
    add_stereo(foley, 42.95, synth_wechat_ping(), gain=0.82)
    add_stereo(foley, 59.80, synth_wechat_ping(), gain=0.45)
    add_stereo(foley, 64.20, synth_wechat_ping(), gain=0.24)

    v1 = load_natural_voice(DAD_V1_WAV, "ep01_uncanny_dad1")
    if v1 is not None:
        add_stereo(voice, 45.20, v1, v1, gain=0.98)
        print(f"  Mixed Dad Voice 1 @ 45.20s ({len(v1)/SR:.2f}s)")
    v2 = load_natural_voice(DAD_V2_WAV, "ep01_uncanny_dad2")
    if v2 is not None:
        add_stereo(voice, 62.20, v2, v2, gain=0.98)
        print(f"  Mixed Dad Voice 2 @ 62.20s ({len(v2)/SR:.2f}s)")

    # Smooth cosine-ramped music ducking around Dad's two voices (no abrupt reverb chop!)
    for vs, ve in [(44.6, 53.6), (61.6, 68.7)]:
        i0, i1 = int(vs * SR), int(ve * SR)
        fl = int(0.35 * SR)
        dk = np.ones(i1 - i0, dtype=np.float64) * 0.24
        dk[:fl] = 0.24 + 0.76 * (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fl)))
        dk[-fl:] = 0.24 + 0.76 * (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, fl)))
        music[:, i0:i1] *= dk[None, :]

    # ===== 4. Phone-Audible Warm Heartbeat (56Hz + 112Hz/168Hz) + 14->1 Mechanical Clock Rewind =====
    t_hb = 97.2
    while t_hb < 110.3:
        bpm = 62.0 if t_hb < 106.8 else (62.0 + 34.0 * min(1.0, (t_hb - 106.8) / 3.7))
        gain = 0.22 if t_hb < 106.8 else 0.30
        for offset, amp_m, f0 in [(0.0, 1.0, 56.0), (0.20, 0.62, 48.0)]:
            i0 = int((t_hb + offset) * SR); dur = int(0.16 * SR)
            if i0 + dur < N_SAMPLES:
                tt = np.arange(dur, dtype=np.float64) / SR
                env = np.sin(np.pi * np.clip(tt / 0.028, 0.0, 1.0)) * np.exp(-tt * 19.0)
                # Include 2nd & 3rd warm chest harmonics so mobile speakers feel the heartbeat!
                th = (0.65 * np.sin(2 * np.pi * f0 * tt) + 0.28 * np.sin(2 * np.pi * (f0 * 2.0) * tt) + 0.10 * np.sin(2 * np.pi * (f0 * 3.0) * tt)) * env * gain * amp_m
                foley[0, i0:i0+dur] += th; foley[1, i0:i0+dur] += th
        t_hb += 60.0 / bpm

    for idx, (t0, t1, lnum) in enumerate(LOOP_SCHEDULE):
        rtk = synth_wood_clock_tick(accent=(idx % 2 == 0), reverse=True)
        add_stereo(foley, t0, rtk * (1.1 + 0.08 * idx), rtk * (0.95 + 0.08 * idx), gain=1.0)
        if idx >= 4:
            add_stereo(foley, (t0 + t1) * 0.5, rtk * 0.7, rtk * 0.85, gain=0.85)

    g0, g1 = int(108.6 * SR), int(110.50 * SR)
    glen = g1 - g0
    tape = band_filter(RNG.standard_normal(glen), 180, 1400, order=2)
    tape_sig = tape * (np.linspace(0.0, 1.0, glen) ** 1.8) * 0.24
    foley[0, g0:g1] += tape_sig; foley[1, g0:g1] += tape_sig * 0.92

    add_stereo(foley, 110.50, synth_phone_audible_sub(dur=0.28, f0=115.0, f1=45.0, gain=0.28), gain=1.0)
    add_stereo(foley, 111.78, synth_mouse_click(), gain=0.75)
    p0 = int(112.18 * SR); pdur = int(0.09 * SR)
    tt_p = np.arange(pdur, dtype=np.float64) / SR
    poff = np.sin(2 * np.pi * (820.0 * np.exp(-tt_p * 28.0)) * tt_p) * np.exp(-tt_p * 38.0) * 0.14
    foley[0, p0:p0+pdur] += poff; foley[1, p0:p0+pdur] += poff

    # ===== 5. Closing Blackout Drop (113.0s) =====
    end_sub = synth_phone_audible_sub(dur=6.2, f0=73.42, f1=28.0, gain=0.76)
    end_piano = synth_organic_felt_piano(146.83, dur=6.0, lonely=True)
    end_piano_hi = synth_organic_felt_piano(293.66, dur=5.0, lonely=True)
    add_stereo(music, 113.00, end_sub, end_sub, gain=1.0)
    add_stereo(music, 113.05, end_piano * 0.92, end_piano * 1.08, gain=0.72)
    add_stereo(music, 115.00, end_piano_hi * 1.05, end_piano_hi * 0.92, gain=0.48)

    buf = music + foley + voice
    apply_vacuum_drop(buf, 11.0, drop_dur=0.40, depth=0.14)
    apply_vacuum_drop(buf, 24.0, drop_dur=0.38, depth=0.14)
    apply_vacuum_drop(buf, 33.2, drop_dur=0.42, depth=0.12)

    buf = np.tanh(buf * 1.15) / np.tanh(1.15)
    z0, z1 = int(112.30 * SR), int(113.00 * SR)
    buf[:, z0:z1] = 0.0
    f0 = int(118.8 * SR)
    buf[:, f0:] *= np.linspace(1.0, 0.0, N_SAMPLES - f0)[None, :]

    climax_rms = float(np.sqrt(np.mean(buf[:, int(102.0*SR):int(110.5*SR)] ** 2)))
    sil_peak = float(np.max(np.abs(buf[:, z0:z1])))
    interleaved = np.empty(N_SAMPLES * 2, dtype=np.int16)
    interleaved[0::2] = np.clip(buf[0], -0.98, 0.98) * 32767.0
    interleaved[1::2] = np.clip(buf[1], -0.98, 0.98) * 32767.0
    with wave.open(OUT_WAV, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(interleaved.tobytes())
    print(f"UNCANNY V95 EP01 AUDIO BUILT: {OUT_WAV}")
    print(f"  Climax RMS   : {climax_rms:.4f}")
    print(f"  Silence Peak : {sil_peak:.6f} (exact 0.700s)")


if __name__ == "__main__":
    main()
