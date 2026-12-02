import os
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 48000
DURATION = 65.0
SILENCE_CUT = 59.0
BLACKOUT_T = 59.7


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


def make_warm_piano(freq, dur=3.8, vol=0.17):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.020)
    s = (
        np.sin(2 * np.pi * freq * t) * np.exp(-t * 0.92)
        + 0.34 * np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t * 1.9)
        + 0.10 * np.sin(2 * np.pi * 3 * freq * t) * np.exp(-t * 3.4)
    )
    s = lp(s, 1650) * att * vol
    return s * 1.03, s * 0.95


def make_kick(freq=73.42, dur=0.38, vol=0.42, drive=2.0):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.005)
    f_sweep = freq + 85.0 * np.exp(-t * 30.0)
    body = np.sin(2 * np.pi * np.cumsum(f_sweep) / SR) * np.exp(-t * 6.0)
    harm = np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t * 9.5) * 0.32
    s = lp(np.tanh((body + harm) * drive) * att * vol, 400)
    return s, s


def make_dark_arp(freq, dur=0.22, vol=0.15, bright=3200):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.003)
    s = (
        np.sin(2 * np.pi * freq * t) * 0.55
        + np.sin(2 * np.pi * 2 * freq * t) * 0.32
        + np.sin(2 * np.pi * 3 * freq * t) * 0.22
        + np.sin(2 * np.pi * 5 * freq * t) * 0.14
    ) * np.exp(-t * 14.0) * att * vol
    s = lp(s, bright)
    return s * 1.06, s * 0.90


def make_metallic_tick(rng, accent=False, vol=0.11):
    dur = 0.045
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = 3000.0 if accent else 2100.0
    s = (np.sin(2 * np.pi * f * t) * np.exp(-t * 120) + bp(rng.normal(0, 1, len(t)), 1900, 7000) * np.exp(-t * 95) * 0.65) * vol
    return (s * 1.1, s * 0.85) if accent else (s * 0.85, s * 1.1)


def make_swipe(rng):
    dur = 0.24
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = bp(rng.normal(0, 1, len(t)), 480, 2300) * np.sin(np.pi * t / dur) * 0.18
    return s, s


def make_wechat_send():
    dur = 0.085
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = np.linspace(520, 980, len(t))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 48) * 0.28
    return s, s


def make_wechat_chime(vol=0.42):
    dur = 0.55
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s1 = (np.sin(2 * np.pi * 1046.5 * t) + 0.30 * np.sin(2 * np.pi * 2093 * t)) * np.exp(-t * 14) * (t < 0.14)
    t2 = np.maximum(0, t - 0.085)
    s2 = (np.sin(2 * np.pi * 1396.9 * t2) + 0.26 * np.sin(2 * np.pi * 2793.8 * t2)) * np.exp(-t2 * 10) * (t >= 0.085)
    s = (s1 + s2) * vol
    return s, s


def make_data_tick(freq=987.77, vol=0.26):
    dur = 0.16
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = (np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 1.5 * t)) * np.exp(-t * 26) * vol
    return s, s


def make_boom(rng, gain=1.0):
    dur = 2.8
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = 98 * np.exp(-t * 2.0) + 30
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.35)
    punch = lp(rng.normal(0, 1, len(t)), 540) * np.exp(-t * 14) * 0.74
    s = np.tanh((sub + punch) * 1.52) * 0.62 * gain
    return s, s


def main():
    rng = np.random.default_rng(20260205)
    N = int(DURATION * SR)
    t = np.linspace(0, DURATION, N, endpoint=False)

    bgm = np.zeros((N, 2), dtype=np.float64)
    sfx = np.zeros((N, 2), dtype=np.float64)

    # 1. ACT 1 (0s - 37.5s): Warm, relieved F-major / D-minor reflective pad + gentle piano
    warm_env = np.clip(t / 2.0, 0, 1) * (1.0 - np.clip((t - 36.0) / 2.5, 0, 1))
    f2 = np.sin(2 * np.pi * 87.31 * t) * 0.14
    c3 = np.sin(2 * np.pi * 130.81 * t) * 0.09
    a3 = np.sin(2 * np.pi * 220.00 * t) * 0.06
    bgm[:, 0] += lp(f2 + c3 + a3, 520) * warm_env
    bgm[:, 1] += lp(f2 + c3 * 0.95 + a3 * 1.05, 520) * warm_env

    # Warm piano chords (relief & closure before the ultimate twist!)
    for ts, notes in [
        (0.8, [261.63, 349.23, 440.00]),   # F major
        (5.6, [220.00, 329.63, 392.00]),   # Am7
        (11.0, [233.08, 293.66, 349.23]),  # Bb major
        (16.2, [261.63, 329.63, 392.00]),  # C major
        (20.5, [293.66, 349.23, 440.00]),  # Dm
        (25.2, [233.08, 349.23, 440.00]),  # Bbmaj7
        (30.2, [261.63, 329.63, 392.00]),  # C
        (34.5, [293.66, 349.23]),          # D-F (ambiguous)
    ]:
        for f in notes:
            pl, pr = make_warm_piano(f, dur=3.8, vol=0.11)
            add_stereo(bgm, ts, pl, pr)

    # 2. ACT 2 (38.5s - 59.0s): ICE-COLD REVERSAL -> SEASON 2 STRONGEST AGGRESSIVE CLIMAX!
    dark_env = np.clip((t - 38.3) / 1.0, 0, 1)
    climax_env = np.clip((t - 46.3) / 12.5, 0, 1)

    d1 = np.sin(2 * np.pi * 36.71 * t) * 0.22 * dark_env
    d2 = np.sin(2 * np.pi * 73.42 * t) * 0.26 * dark_env
    eb_growl = np.tanh((np.sin(2 * np.pi * 77.78 * t) + 0.6 * np.sin(2 * np.pi * 155.56 * t)) * 2.4) * (climax_env ** 1.1) * 0.24

    # Piercing rising dissonance + filtered white-noise rush into 59.0s hard silence cut!
    riser_f1 = 587.33 + 420.0 * (climax_env ** 1.35)
    riser_f2 = 622.25 + 455.0 * (climax_env ** 1.35)
    high_tension = (
        np.sin(2 * np.pi * np.cumsum(riser_f1) / SR) * 0.50
        + np.sin(2 * np.pi * np.cumsum(riser_f2) / SR) * 0.44
    ) * (climax_env ** 1.25) * 0.24
    noise_rush = bp(rng.normal(0, 1, N), 900, 5600) * (climax_env ** 1.7) * 0.16

    bgm[:, 0] += lp(d1 + d2 + eb_growl, 920) + high_tension + noise_rush
    bgm[:, 1] += lp(d1 + d2 * 0.96 + eb_growl, 880) + high_tension * 0.92 + noise_rush * 0.95

    # Aggressive 128 BPM industrial pulse from 38.5s -> 58.8s!
    step = 0.468
    bass_seq = [73.42, 73.42, 77.78, 73.42, 65.41, 69.30, 73.42, 61.74]
    arp_seq = [293.66, 311.13, 349.23, 440.00, 466.16, 440.00, 311.13, 277.18]
    cur_t = 38.5
    idx = 0
    while cur_t < 58.7:
        prog = np.clip((cur_t - 38.5) / 20.0, 0, 1)
        in_final = cur_t >= 46.3

        kl, kr = make_kick(bass_seq[(idx // 2) % len(bass_seq)], dur=0.38, vol=(0.30 + 0.16 * prog) * (1.25 if in_final else 1.0), drive=2.2 if in_final else 1.6)
        add_stereo(bgm, cur_t, kl, kr)
        if in_final and cur_t >= 51.0:
            k2l, k2r = make_kick(bass_seq[(idx // 2) % len(bass_seq)], dur=0.28, vol=0.34, drive=2.3)
            add_stereo(bgm, cur_t + step * 0.5, k2l, k2r)

        tl, tr = make_metallic_tick(rng, accent=(idx % 2 == 0), vol=0.09 + 0.06 * prog)
        add_stereo(bgm, cur_t, tl, tr)
        if in_final:
            t2l, t2r = make_metallic_tick(rng, accent=False, vol=0.08 + 0.04 * prog)
            add_stereo(bgm, cur_t + step * 0.5, t2l, t2r)
        if cur_t >= 52.5:
            t3l, t3r = make_metallic_tick(rng, accent=False, vol=0.085)
            add_stereo(bgm, cur_t + step * 0.25, t3l, t3r)
            add_stereo(bgm, cur_t + step * 0.75, t3l, t3r)

        al, ar = make_dark_arp(arp_seq[idx % len(arp_seq)], dur=0.22, vol=0.12 + 0.10 * prog, bright=3800 if in_final else 2500)
        add_stereo(bgm, cur_t, al, ar)
        if in_final:
            a2l, a2r = make_dark_arp(arp_seq[(idx + 3) % len(arp_seq)], dur=0.18, vol=0.14, bright=4000)
            add_stereo(bgm, cur_t + step * 0.5, a2l, a2r)

        cur_t += step
        idx += 1

    # 3. Frame-accurate UI SFX (EP05 cues)
    add_stereo(sfx, 0.8, *make_wechat_chime(0.40))
    add_stereo(sfx, 6.4, *make_wechat_chime(0.40))
    add_stereo(sfx, 13.5, *make_wechat_chime(0.42))

    add_stereo(sfx, 19.3, *make_swipe(rng))
    add_stereo(sfx, 20.2, *make_wechat_send())
    add_stereo(sfx, 24.4, *make_wechat_chime(0.40))
    add_stereo(sfx, 29.0, *make_wechat_send())

    add_stereo(sfx, 33.8, *make_swipe(rng))
    # 38.5s: THE CHILLING DISCOVERY OF THE 10-DAY-AGO AI HISTORY THREAD!
    add_stereo(sfx, 38.5, *make_boom(rng, gain=0.95))
    add_stereo(sfx, 38.55, *make_data_tick(1174.66, 0.30))

    add_stereo(sfx, 46.3, *make_swipe(rng))
    add_stereo(sfx, 47.2, *make_boom(rng, gain=0.88))
    add_stereo(sfx, 51.0, *make_data_tick(880.0, 0.28))
    add_stereo(sfx, 53.0, *make_data_tick(987.77, 0.30))
    add_stereo(sfx, 55.0, *make_boom(rng, gain=0.92))

    # 4. Hard 0.7s absolute silence cut (59.0s -> 59.7s)
    cut_idx = int(SILENCE_CUT * SR)
    blk_idx = int(BLACKOUT_T * SR)
    fade_n = int(0.012 * SR)
    bgm[cut_idx - fade_n:cut_idx] *= np.linspace(1.0, 0.0, fade_n)[:, None]
    sfx[cut_idx - fade_n:cut_idx] *= np.linspace(1.0, 0.0, fade_n)[:, None]
    bgm[cut_idx:] = 0.0
    sfx[cut_idx:blk_idx] = 0.0

    # 5. Season 2 Finale Blackout impact boom + haunting low D3
    add_stereo(sfx, BLACKOUT_T, *make_boom(rng, gain=1.08))
    pl, pr = make_warm_piano(146.83, dur=5.0, vol=0.22)
    add_stereo(bgm, BLACKOUT_T + 0.1, pl, pr)

    mix = np.tanh((bgm + sfx) * 1.22) * 0.91
    peak = np.max(np.abs(mix))
    if peak > 0.96:
        mix = mix / peak * 0.96

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 's2_ep05_soundtrack.wav')
    wavfile.write(out_path, SR, (mix * 32767).astype(np.int16))
    rms = float(np.sqrt(np.mean(mix ** 2)))
    climax_rms = float(np.sqrt(np.mean(mix[int(46.5*SR):int(59*SR)] ** 2)))
    print(f'Wrote {out_path} ({DURATION}s @ {SR}Hz stereo, rms={rms:.4f}, climax_rms={climax_rms:.4f}, peak={np.max(np.abs(mix)):.3f})')


if __name__ == '__main__':
    main()
