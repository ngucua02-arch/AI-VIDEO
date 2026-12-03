import os
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 48000
ROOT = r"C:\Users\Administrator\.gemini\antigravity\scratch\screenlife-suspense\series_s3"


def lp(data, cutoff, order=4):
    sos = butter(order, min(cutoff, SR * 0.48), btype='low', fs=SR, output='sos')
    return sosfilt(sos, data)


def bp(data, low, high, order=3):
    sos = butter(order, [max(20, low), min(high, SR * 0.48)], btype='band', fs=SR, output='sos')
    return sosfilt(sos, data)


def add_stereo(mix, t_sec, sig_l, sig_r=None, gain=1.0):
    if sig_r is None:
        sig_r = sig_l
    idx = int(t_sec * SR)
    n = len(sig_l)
    if idx >= mix.shape[0] or idx + n <= 0:
        return
    sm, em = max(0, idx), min(mix.shape[0], idx + n)
    ss = sm - idx
    es = ss + (em - sm)
    mix[sm:em, 0] += sig_l[ss:es] * gain
    mix[sm:em, 1] += sig_r[ss:es] * gain


def make_piano(freq, dur=3.4, vol=0.20):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.012)
    s = (
        np.sin(2 * np.pi * freq * t) * np.exp(-t * 1.05)
        + 0.40 * np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t * 2.1)
        + 0.16 * np.sin(2 * np.pi * 3 * freq * t) * np.exp(-t * 3.7)
    )
    s = lp(s, 2400) * att * vol
    return s * 1.03, s * 0.94


def make_kick(freq=58.0, dur=0.38, vol=0.44, drive=1.75):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.004)
    f_sweep = freq + 92.0 * np.exp(-t * 32.0)
    body = np.sin(2 * np.pi * np.cumsum(f_sweep) / SR) * np.exp(-t * 5.8)
    harm = np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t * 9.5) * 0.34
    s = lp(np.tanh((body + harm) * drive) * att * vol, 420)
    return s, s


def make_arp(freq, dur=0.22, vol=0.16, bright=2800):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.003)
    s = (
        np.sin(2 * np.pi * freq * t) * 0.55
        + np.sin(2 * np.pi * 2 * freq * t) * 0.34
        + np.sin(2 * np.pi * 3 * freq * t) * 0.22
        + np.sin(2 * np.pi * 5 * freq * t) * 0.13
    ) * np.exp(-t * 14.0) * att * vol
    s = lp(s, bright)
    return s * 1.06, s * 0.90


def make_tick(rng, accent=False, vol=0.11):
    dur = 0.045
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = 3050.0 if accent else 2100.0
    s = (
        np.sin(2 * np.pi * f * t) * np.exp(-t * 115)
        + bp(rng.normal(0, 1, len(t)), 1800, 6800) * np.exp(-t * 95) * 0.65
    ) * vol
    return (s * 1.10, s * 0.84) if accent else (s * 0.84, s * 1.10)


def make_keystroke(rng, vol=0.28):
    dur = 0.05
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    click = bp(rng.normal(0, 1, len(t)), 1700, 6000) * np.exp(-t * 125) * 0.82
    thock = np.sin(2 * np.pi * 330 * t) * np.exp(-t * 90) * 0.44
    s = (click + thock) * vol
    pan = rng.uniform(0.85, 1.15)
    return s * pan, s * (2.0 - pan)


def make_swipe(rng):
    dur = 0.24
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = bp(rng.normal(0, 1, len(t)), 460, 2400) * np.sin(np.pi * t / dur) * 0.20
    return s, s


def make_wechat_send():
    dur = 0.085
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = np.linspace(520, 980, len(t))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 48) * 0.28
    return s, s


def make_wechat_chime(vol=0.46):
    dur = 0.55
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s1 = (np.sin(2 * np.pi * 1046.5 * t) + 0.30 * np.sin(2 * np.pi * 2093 * t)) * np.exp(-t * 14) * (t < 0.14)
    t2 = np.maximum(0, t - 0.085)
    s2 = (np.sin(2 * np.pi * 1396.9 * t2) + 0.26 * np.sin(2 * np.pi * 2793.8 * t2)) * np.exp(-t2 * 10) * (t >= 0.085)
    s = (s1 + s2) * vol
    return s, s


def make_unlock_ok():
    dur = 0.50
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = (
        np.sin(2 * np.pi * 659.25 * t) * np.exp(-t * 14) * (t < 0.12)
        + np.sin(2 * np.pi * 987.77 * np.maximum(0, t - 0.10)) * np.exp(-np.maximum(0, t - 0.10) * 10) * (t >= 0.10)
    ) * 0.32
    return s, s


def make_boom(rng, gain=1.0):
    dur = 2.6
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = 98 * np.exp(-t * 2.1) + 29
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.35)
    punch = lp(rng.normal(0, 1, len(t)), 540) * np.exp(-t * 15) * 0.78
    s = np.tanh((sub + punch) * 1.62) * 0.64 * gain
    return s, s


def make_braaam(freq=55.0, dur=2.2, vol=0.34):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.05)
    env = att * np.exp(-t * 1.15)
    raw = (
        np.sin(2 * np.pi * freq * t)
        + 0.72 * np.sin(2 * np.pi * freq * 1.006 * t)
        + 0.55 * np.sin(2 * np.pi * freq * 2.0 * t)
        + 0.35 * np.sin(2 * np.pi * freq * 3.0 * t)
        + 0.22 * np.sin(2 * np.pi * freq * 4.0 * t)
    )
    s = lp(np.tanh(raw * 2.3), 720) * env * vol
    return s * 1.03, s * 0.97


def add_climax_riser(bgm, rng, t, start_s, cut_s, base_f=440.0, growl_f=55.0, gain=1.0):
    N = len(t)
    c_env = np.clip((t - start_s) / max(0.5, cut_s - start_s), 0, 1) * (t < cut_s)
    growl = np.tanh((np.sin(2 * np.pi * growl_f * t) + 0.60 * np.sin(2 * np.pi * 2 * growl_f * t)) * 2.4) * (c_env ** 1.15) * 0.24 * gain
    r1 = base_f + 390.0 * (c_env ** 1.4)
    r2 = base_f * 1.0595 + 425.0 * (c_env ** 1.4)  # chilling minor-2nd semitone rub!
    tension = (
        np.sin(2 * np.pi * np.cumsum(r1) / SR) * 0.50
        + np.sin(2 * np.pi * np.cumsum(r2) / SR) * 0.44
    ) * (c_env ** 1.30) * 0.24 * gain
    rush = bp(rng.normal(0, 1, N), 900, 5600) * (c_env ** 1.75) * 0.17 * gain
    bgm[:, 0] += lp(growl, 680) + tension + rush
    bgm[:, 1] += lp(growl * 0.96, 650) + tension * 0.92 + rush * 0.94


def add_driving_pulse(bgm, rng, start_t, end_t, step, bass_seq, arp_seq, climax_t, arp_start_t, double_kick_t):
    cur_t = start_t
    idx = 0
    total_span = max(1.0, end_t - start_t)
    while cur_t < end_t:
        prog = np.clip((cur_t - start_t) / total_span, 0, 1)
        in_climax = cur_t >= climax_t

        k_vol = (0.30 + 0.15 * prog) * (1.28 if in_climax else 1.0)
        kl, kr = make_kick(bass_seq[(idx // 2) % len(bass_seq)], dur=0.38, vol=k_vol, drive=2.2 if in_climax else 1.55)
        add_stereo(bgm, cur_t, kl, kr)

        if cur_t >= double_kick_t:
            k2l, k2r = make_kick(bass_seq[(idx // 2) % len(bass_seq)], dur=0.28, vol=0.35, drive=2.25)
            add_stereo(bgm, cur_t + step * 0.5, k2l, k2r)

        tl, tr = make_tick(rng, accent=(idx % 2 == 0), vol=0.085 + 0.065 * prog)
        add_stereo(bgm, cur_t, tl, tr)
        if cur_t >= start_t + total_span * 0.35:
            t2l, t2r = make_tick(rng, accent=False, vol=0.065 + 0.055 * prog)
            add_stereo(bgm, cur_t + step * 0.5, t2l, t2r)
        if in_climax:
            t3l, t3r = make_tick(rng, accent=False, vol=0.085)
            add_stereo(bgm, cur_t + step * 0.25, t3l, t3r)
            add_stereo(bgm, cur_t + step * 0.75, t3l, t3r)

        if cur_t >= arp_start_t:
            al, ar = make_arp(arp_seq[idx % len(arp_seq)], dur=0.22, vol=0.11 + 0.10 * prog, bright=3600 if in_climax else 2300)
            add_stereo(bgm, cur_t, al, ar)
            if in_climax:
                a2l, a2r = make_arp(arp_seq[(idx + 3) % len(arp_seq)], dur=0.18, vol=0.14, bright=4000)
                add_stereo(bgm, cur_t + step * 0.5, a2l, a2r)

        cur_t += step
        idx += 1


def finalize(bgm, sfx, cut_s, blackout_s, out_rel, end_boom_gain=1.08, end_piano_freq=164.81, end_chord=None):
    cut_idx = int(cut_s * SR)
    blk_idx = int(blackout_s * SR)
    fade_n = int(0.012 * SR)
    bgm[cut_idx - fade_n:cut_idx] *= np.linspace(1.0, 0.0, fade_n)[:, None]
    sfx[cut_idx - fade_n:cut_idx] *= np.linspace(1.0, 0.0, fade_n)[:, None]
    bgm[cut_idx:] = 0.0
    sfx[cut_idx:blk_idx] = 0.0

    rng = np.random.default_rng(99911)
    if end_chord is not None:
        for i, fr in enumerate(end_chord):
            add_stereo(bgm, blackout_s + 0.1 + i * 0.12, *make_piano(fr, 6.0, 0.18))
    else:
        add_stereo(sfx, blackout_s, *make_boom(rng, gain=end_boom_gain))
        add_stereo(bgm, blackout_s + 0.08, *make_piano(end_piano_freq, 4.4, 0.24))

    mix = np.tanh((bgm + sfx) * 1.24) * 0.93
    pk = np.max(np.abs(mix))
    if pk > 0.96:
        mix = mix / pk * 0.96
    out_path = os.path.join(ROOT, out_rel)
    wavfile.write(out_path, SR, (mix * 32767).astype(np.int16))
    rms = float(np.sqrt(np.mean(mix ** 2)))
    c_rms = float(np.sqrt(np.mean(mix[int(44 * SR):int(cut_s * SR)] ** 2)))
    print(f"Wrote {out_rel} (rms={rms:.3f}, climax_rms={c_rms:.3f}, peak={np.max(np.abs(mix)):.3f})")


# ---- EP01: E minor (63.0s, 122 BPM) ----
def build_ep01():
    rng = np.random.default_rng(30101)
    dur, cut = 63.0, 57.3
    N = int(dur * SR); t = np.linspace(0, dur, N, endpoint=False)
    bgm = np.zeros((N, 2)); sfx = np.zeros((N, 2))

    # Dark E-minor sub-drone
    env = np.clip(t / 1.4, 0, 1) * (0.58 + 0.42 * np.clip((t - 14.0) / 30.0, 0, 1))
    e1 = np.sin(2 * np.pi * 41.20 * t + 0.22 * np.sin(2 * np.pi * 0.25 * t)) * 0.26
    b1 = np.sin(2 * np.pi * 61.74 * t) * 0.14
    g2 = np.sin(2 * np.pi * 98.00 * t) * np.clip((t - 14.0) / 10.0, 0, 1) * 0.10
    bgm[:, 0] += lp(e1 + b1 + g2, 820) * env
    bgm[:, 1] += lp(e1 * 0.96 + b1 * 1.04 + g2 * 0.94, 780) * env

    add_climax_riser(bgm, rng, t, 46.5, cut, base_f=440.0, growl_f=43.65, gain=1.05)
    add_driving_pulse(
        bgm, rng, 1.8, 57.1, 0.492,
        bass_seq=[41.20, 41.20, 49.00, 46.25, 41.20, 41.20, 43.65, 38.89],
        arp_seq=[329.63, 392.00, 493.88, 523.25, 493.88, 392.00, 349.23, 311.13],
        climax_t=46.5, arp_start_t=14.8, double_kick_t=50.5
    )

    for ts, fr, v in [(0.4, 329.63, 0.19), (7.8, 349.23, 0.21), (17.5, 329.63, 0.22), (35.5, 349.23, 0.23), (50.8, 329.63, 0.24)]:
        add_stereo(bgm, ts, *make_piano(fr, 3.2, v))

    # Braaam stabs & SFX synced to EP01 beats
    for sw in [14.8, 30.8, 48.2]:
        add_stereo(sfx, sw, *make_swipe(rng))
    add_stereo(sfx, 7.8, *make_boom(rng, 0.85))
    add_stereo(sfx, 17.5, *make_boom(rng, 0.98))
    add_stereo(bgm, 17.55, *make_braaam(41.20, 2.2, 0.34))
    add_stereo(sfx, 35.5, *make_wechat_chime(0.46))
    add_stereo(sfx, 35.6, *make_boom(rng, 1.02))
    add_stereo(bgm, 35.65, *make_braaam(43.65, 2.3, 0.36))
    add_stereo(sfx, 50.8, *make_wechat_chime(0.48))
    add_stereo(sfx, 50.9, *make_boom(rng, 0.96))

    finalize(bgm, sfx, cut, 58.0, r"ep01\s3_ep01_soundtrack.wav", end_boom_gain=1.10, end_piano_freq=164.81)


# ---- EP02: G minor (62.0s, 126 BPM) ----
def build_ep02():
    rng = np.random.default_rng(30202)
    dur, cut = 62.0, 57.3
    N = int(dur * SR); t = np.linspace(0, dur, N, endpoint=False)
    bgm = np.zeros((N, 2)); sfx = np.zeros((N, 2))

    env = np.clip(t / 1.4, 0, 1) * (0.58 + 0.42 * np.clip((t - 15.0) / 30.0, 0, 1))
    g1 = np.sin(2 * np.pi * 49.00 * t + 0.22 * np.sin(2 * np.pi * 0.24 * t)) * 0.25
    d2 = np.sin(2 * np.pi * 73.42 * t) * 0.14
    bb2 = np.sin(2 * np.pi * 116.54 * t) * np.clip((t - 14.0) / 10.0, 0, 1) * 0.10
    bgm[:, 0] += lp(g1 + d2 + bb2, 850) * env
    bgm[:, 1] += lp(g1 * 0.96 + d2 * 1.04 + bb2 * 0.94, 810) * env

    add_climax_riser(bgm, rng, t, 45.0, cut, base_f=466.16, growl_f=51.91, gain=1.08)
    add_driving_pulse(
        bgm, rng, 1.5, 57.1, 0.476,
        bass_seq=[49.00, 49.00, 58.27, 55.00, 49.00, 49.00, 51.91, 46.25],
        arp_seq=[392.00, 466.16, 587.33, 622.25, 587.33, 466.16, 415.30, 369.99],
        climax_t=45.0, arp_start_t=10.0, double_kick_t=49.5
    )

    for sw in [17.8, 46.5]:
        add_stereo(sfx, sw, *make_swipe(rng))
    for k in np.arange(19.2, 23.4, 0.14):
        add_stereo(sfx, float(k), *make_keystroke(rng, 0.30))
    add_stereo(sfx, 23.6, *make_wechat_send())
    for wc in [28.2, 36.2, 40.2]:
        add_stereo(sfx, wc, *make_wechat_chime(0.46))
    for k in np.arange(50.8, 52.6, 0.30):
        add_stereo(sfx, float(k), *make_keystroke(rng, 0.32))
    add_stereo(sfx, 53.5, *make_unlock_ok())

    for b, g in [(5.4, 0.86), (36.25, 1.02), (40.25, 1.05), (53.6, 1.04)]:
        add_stereo(sfx, b, *make_boom(rng, g))
    add_stereo(bgm, 36.3, *make_braaam(49.00, 2.3, 0.35))
    add_stereo(bgm, 53.65, *make_braaam(51.91, 2.2, 0.36))

    finalize(bgm, sfx, cut, 58.0, r"ep02\s3_ep02_soundtrack.wav", end_boom_gain=1.10, end_piano_freq=196.00)


# ---- EP03: F# minor (62.0s, 128 BPM) ----
def build_ep03():
    rng = np.random.default_rng(30303)
    dur, cut = 62.0, 57.3
    N = int(dur * SR); t = np.linspace(0, dur, N, endpoint=False)
    bgm = np.zeros((N, 2)); sfx = np.zeros((N, 2))

    env = np.clip(t / 1.4, 0, 1) * (0.60 + 0.40 * np.clip((t - 10.0) / 34.0, 0, 1))
    fs1 = np.sin(2 * np.pi * 46.25 * t + 0.22 * np.sin(2 * np.pi * 0.26 * t)) * 0.26
    cs2 = np.sin(2 * np.pi * 69.30 * t) * 0.14
    a2 = np.sin(2 * np.pi * 110.00 * t) * np.clip((t - 10.0) / 8.0, 0, 1) * 0.10
    bgm[:, 0] += lp(fs1 + cs2 + a2, 860) * env
    bgm[:, 1] += lp(fs1 * 0.96 + cs2 * 1.04 + a2 * 0.94, 820) * env

    add_climax_riser(bgm, rng, t, 44.0, cut, base_f=440.0, growl_f=49.00, gain=1.10)
    add_driving_pulse(
        bgm, rng, 1.5, 57.1, 0.468,
        bass_seq=[46.25, 46.25, 55.00, 51.91, 46.25, 46.25, 49.00, 43.65],
        arp_seq=[369.99, 440.00, 554.37, 587.33, 554.37, 440.00, 392.00, 349.23],
        climax_t=44.0, arp_start_t=9.5, double_kick_t=48.0
    )

    for sw in [9.5, 22.0, 45.5]:
        add_stereo(sfx, sw, *make_swipe(rng))
    for wc in [44.2, 48.2, 52.0]:
        add_stereo(sfx, wc, *make_wechat_chime(0.48))
    for b, g in [(10.0, 0.98), (32.0, 0.88), (44.25, 1.06), (52.05, 1.02)]:
        add_stereo(sfx, b, *make_boom(rng, g))
    add_stereo(bgm, 10.05, *make_braaam(46.25, 2.4, 0.36))
    add_stereo(bgm, 44.30, *make_braaam(49.00, 2.4, 0.38))

    finalize(bgm, sfx, cut, 58.0, r"ep03\s3_ep03_soundtrack.wav", end_boom_gain=1.12, end_piano_freq=185.00)


# ---- EP04: Warm Bb/F Major (0-25.8s) -> SUDDEN 130 BPM HORROR DROP (25.8-57.3s) ----
def build_ep04():
    rng = np.random.default_rng(30404)
    dur, cut = 63.0, 57.3
    N = int(dur * SR); t = np.linspace(0, dur, N, endpoint=False)
    bgm = np.zeros((N, 2)); sfx = np.zeros((N, 2))

    # Act 1 (0 - 25.8s): Warm emotional confession piano (creates HUGE contrast for 25.8s drop!)
    for ct, chord in [
        (0.4, [233.08, 293.66, 349.23, 466.16]),
        (6.4, [174.61, 220.00, 261.63, 349.23]),
        (12.8, [196.00, 246.94, 293.66, 392.00]),
        (19.2, [233.08, 293.66, 349.23, 466.16]),
    ]:
        for i, fr in enumerate(chord):
            add_stereo(bgm, ct + i * 0.18, *make_piano(fr, 4.6, 0.16))
    w_env = np.clip(t / 2.2, 0, 1) * np.clip((25.8 - t) / 0.35, 0, 1)
    wp = (np.sin(2 * np.pi * 174.61 * t) + 0.65 * np.sin(2 * np.pi * 261.63 * t)) * 0.08 * w_env
    bgm[:, 0] += lp(wp, 1800)
    bgm[:, 1] += lp(wp * 0.96, 1800)

    # Act 2 (25.8 - 57.3s): SUDDEN ICY 130 BPM THRILLER HORROR DROP!
    h_env = np.clip((t - 25.8) / 0.12, 0, 1) * (t < cut)
    eb1 = np.sin(2 * np.pi * 38.89 * t + 0.25 * np.sin(2 * np.pi * 0.30 * t)) * 0.28
    bb1 = np.sin(2 * np.pi * 58.27 * t) * 0.16
    bgm[:, 0] += lp(eb1 + bb1, 820) * h_env
    bgm[:, 1] += lp(eb1 * 0.96 + bb1 * 1.04, 780) * h_env

    add_climax_riser(bgm, rng, t, 43.8, cut, base_f=466.16, growl_f=41.20, gain=1.12)
    add_driving_pulse(
        bgm, rng, 25.9, 57.1, 0.461,
        bass_seq=[38.89, 38.89, 46.25, 43.65, 38.89, 38.89, 41.20, 36.71],
        arp_seq=[311.13, 369.99, 466.16, 493.88, 466.16, 369.99, 329.63, 293.66],
        climax_t=43.8, arp_start_t=26.0, double_kick_t=47.5
    )

    for sw in [9.8, 25.8, 43.8]:
        add_stereo(sfx, sw, *make_swipe(rng))
    add_stereo(sfx, 17.8, *make_wechat_send())
    add_stereo(sfx, 35.6, *make_wechat_chime(0.48))
    for b, g in [(25.85, 1.08), (35.65, 0.98), (46.8, 1.08)]:
        add_stereo(sfx, b, *make_boom(rng, g))
    add_stereo(bgm, 25.90, *make_braaam(38.89, 2.5, 0.38))
    add_stereo(bgm, 46.85, *make_braaam(41.20, 2.5, 0.40))

    finalize(bgm, sfx, cut, 58.0, r"ep04\s3_ep04_soundtrack.wav", end_boom_gain=1.14, end_piano_freq=146.83)


# ---- EP05: High-Octane 132 BPM C-minor Sting (0-38.0s) -> Radiant F Major Closure (38.0-57.3s) ----
def build_ep05():
    rng = np.random.default_rng(30505)
    dur, cut = 65.0, 57.3
    N = int(dur * SR); t = np.linspace(0, dur, N, endpoint=False)
    bgm = np.zeros((N, 2)); sfx = np.zeros((N, 2))

    # Phase 1 (0 - 38.0s): Full-adrenaline C-minor police sting!
    st_env = np.clip(t / 1.0, 0, 1) * np.clip((38.2 - t) / 0.8, 0, 1)
    c1 = np.sin(2 * np.pi * 32.70 * t + 0.22 * np.sin(2 * np.pi * 0.28 * t)) * 0.26
    g1 = np.sin(2 * np.pi * 49.00 * t) * 0.16
    c2 = np.sin(2 * np.pi * 65.41 * t) * 0.12
    bgm[:, 0] += lp(c1 + g1 + c2, 860) * st_env
    bgm[:, 1] += lp(c1 * 0.96 + g1 * 1.04 + c2 * 0.94, 820) * st_env

    add_climax_riser(bgm, rng, t, 20.0, 32.0, base_f=392.0, growl_f=49.00, gain=0.95)
    add_driving_pulse(
        bgm, rng, 1.2, 37.2, 0.454,
        bass_seq=[65.41, 65.41, 77.78, 73.42, 65.41, 65.41, 69.30, 61.74],
        arp_seq=[261.63, 311.13, 392.00, 415.30, 392.00, 311.13, 293.66, 246.94],
        climax_t=20.0, arp_start_t=4.0, double_kick_t=25.6
    )

    # Phase 2 (38.0 - 57.3s): Radiant Warm F Major Emotional Release!
    for ct, chord in [
        (38.3, [174.61, 220.00, 261.63, 349.23]),
        (43.0, [233.08, 293.66, 349.23, 466.16]),
        (47.8, [261.63, 329.63, 392.00, 523.25]),
        (52.4, [174.61, 220.00, 261.63, 349.23, 440.00]),
    ]:
        for i, fr in enumerate(chord):
            add_stereo(bgm, ct + i * 0.16, *make_piano(fr, 5.0, 0.21))
    w_env = np.clip((t - 38.0) / 2.2, 0, 1) * (t < cut)
    wp = (np.sin(2 * np.pi * 174.61 * t) + 0.65 * np.sin(2 * np.pi * 261.63 * t) + 0.50 * np.sin(2 * np.pi * 349.23 * t)) * 0.12 * w_env
    bgm[:, 0] += lp(wp, 2100)
    bgm[:, 1] += lp(wp * 0.96, 2100)

    for sw in [19.6, 25.6, 37.8, 46.6]:
        add_stereo(sfx, sw, *make_swipe(rng))
    for ts in [12.1, 20.6, 54.0]:
        add_stereo(sfx, ts, *make_wechat_send())
    for wc in [5.4, 26.2, 31.8, 48.8, 51.6]:
        add_stereo(sfx, wc, *make_wechat_chime(0.45))
    add_stereo(sfx, 42.6, *make_unlock_ok())
    for b, g in [(26.25, 1.06), (31.85, 1.04)]:
        add_stereo(sfx, b, *make_boom(rng, g))
    add_stereo(bgm, 26.30, *make_braaam(65.41, 2.3, 0.36))

    finalize(bgm, sfx, cut, 58.0, r"ep05\s3_ep05_soundtrack.wav", end_chord=[174.61, 220.00, 261.63, 349.23])


if __name__ == "__main__":
    build_ep01()
    build_ep02()
    build_ep03()
    build_ep04()
    build_ep05()
    print("ALL 5 HIGH-INTENSITY S3 SOUNDTRACKS BUILT!")
