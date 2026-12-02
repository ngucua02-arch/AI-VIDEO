import os
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 48000
DURATION = 63.0
SILENCE_CUT = 57.3
BLACKOUT_T = 58.0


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


def make_piano(freq, dur=3.2, vol=0.18):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.012)
    s = (
        np.sin(2 * np.pi * freq * t) * np.exp(-t * 1.1)
        + 0.38 * np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t * 2.2)
        + 0.16 * np.sin(2 * np.pi * 3 * freq * t) * np.exp(-t * 3.8)
    )
    s = lp(s, 2300) * att * vol
    return s * 1.03, s * 0.94


def make_kick(freq=61.74, dur=0.38, vol=0.40, drive=1.6):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.005)
    f_sweep = freq + 80.0 * np.exp(-t * 30.0)
    body = np.sin(2 * np.pi * np.cumsum(f_sweep) / SR) * np.exp(-t * 6.0)
    harm = np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t * 9.5) * 0.30
    s = lp(np.tanh((body + harm) * drive) * att * vol, 380)
    return s, s


def make_arp(freq, dur=0.22, vol=0.14, bright=2600):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.003)
    s = (
        np.sin(2 * np.pi * freq * t) * 0.55
        + np.sin(2 * np.pi * 2 * freq * t) * 0.32
        + np.sin(2 * np.pi * 3 * freq * t) * 0.20
        + np.sin(2 * np.pi * 5 * freq * t) * 0.12
    ) * np.exp(-t * 14.5) * att * vol
    s = lp(s, bright)
    return s * 1.05, s * 0.91


def make_keystroke(rng, vol=0.28):
    dur = 0.055
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    # Crisp laptop/mechanical key click + hollow body thock
    click = bp(rng.normal(0, 1, len(t)), 1800, 6200) * np.exp(-t * 120) * 0.85
    thock = np.sin(2 * np.pi * 320 * t) * np.exp(-t * 85) * 0.45
    s = (click + thock) * vol
    pan = rng.uniform(0.85, 1.15)
    return s * pan, s * (2.0 - pan)


def make_tick(rng, accent=False, vol=0.10):
    dur = 0.045
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = 2900.0 if accent else 2050.0
    s = (np.sin(2 * np.pi * f * t) * np.exp(-t * 120) + bp(rng.normal(0, 1, len(t)), 1800, 6500) * np.exp(-t * 100) * 0.6) * vol
    return (s * 1.08, s * 0.86) if accent else (s * 0.86, s * 1.08)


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


def make_wechat_chime(vol=0.44):
    dur = 0.55
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s1 = (np.sin(2 * np.pi * 1046.5 * t) + 0.30 * np.sin(2 * np.pi * 2093 * t)) * np.exp(-t * 14) * (t < 0.14)
    t2 = np.maximum(0, t - 0.085)
    s2 = (np.sin(2 * np.pi * 1396.9 * t2) + 0.26 * np.sin(2 * np.pi * 2793.8 * t2)) * np.exp(-t2 * 10) * (t >= 0.085)
    s = (s1 + s2) * vol
    return s, s


def make_data_tick(freq=987.77, vol=0.25):
    dur = 0.15
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = (np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 1.5 * t)) * np.exp(-t * 28) * vol
    return s, s


def make_boom(rng, gain=1.0):
    dur = 2.6
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = 96 * np.exp(-t * 2.1) + 30
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.4)
    punch = lp(rng.normal(0, 1, len(t)), 520) * np.exp(-t * 15) * 0.72
    s = np.tanh((sub + punch) * 1.50) * 0.60 * gain
    return s, s


def main():
    rng = np.random.default_rng(20260204)
    N = int(DURATION * SR)
    t = np.linspace(0, DURATION, N, endpoint=False)

    bgm = np.zeros((N, 2), dtype=np.float64)
    sfx = np.zeros((N, 2), dtype=np.float64)

    # 1. B-minor dark thriller sub-drone + aggressive climax riser (45.3s -> 57.3s)
    bgm[:, 0] += lp(rng.normal(0, 1, N), 420) * 0.015
    bgm[:, 1] += lp(rng.normal(0, 1, N), 420) * 0.015

    env_pad = np.clip(t / 1.5, 0, 1) * (0.55 + 0.45 * np.clip((t - 15.0) / 30.0, 0, 1))
    b1 = np.sin(2 * np.pi * 61.74 * t + 0.22 * np.sin(2 * np.pi * 0.24 * t)) * 0.24
    fs2 = np.sin(2 * np.pi * 92.50 * t) * 0.12
    d3 = np.sin(2 * np.pi * 146.83 * t) * np.clip((t - 12.0) / 10.0, 0, 1) * 0.085

    climax_env = np.clip((t - 45.3) / 11.8, 0, 1)
    c_growl = np.tanh((np.sin(2 * np.pi * 65.41 * t) + 0.55 * np.sin(2 * np.pi * 130.81 * t)) * 2.2) * (climax_env ** 1.2) * 0.20

    riser_f1 = 493.88 + 380.0 * (climax_env ** 1.4)
    riser_f2 = 523.25 + 410.0 * (climax_env ** 1.4)
    high_tension = (
        np.sin(2 * np.pi * np.cumsum(riser_f1) / SR) * 0.48
        + np.sin(2 * np.pi * np.cumsum(riser_f2) / SR) * 0.42
    ) * (climax_env ** 1.35) * 0.22
    noise_rush = bp(rng.normal(0, 1, N), 900, 5200) * (climax_env ** 1.8) * 0.14

    bgm[:, 0] += lp(b1 + fs2 + d3 + c_growl, 880) * env_pad + high_tension + noise_rush
    bgm[:, 1] += lp(b1 * 0.96 + fs2 * 1.04 + d3 * 0.94 + c_growl, 840) * env_pad + high_tension * 0.92 + noise_rush * 0.94

    # 2. B-minor 124 BPM pulse -> Aggressive 16th-note climax!
    step = 0.484
    bass_seq = [61.74, 61.74, 73.42, 69.30, 61.74, 61.74, 65.41, 58.27]
    arp_seq = [246.94, 293.66, 369.99, 392.00, 369.99, 293.66, 261.63, 233.08]

    cur_t = 2.0
    idx = 0
    while cur_t < 57.0:
        prog = np.clip((cur_t - 2.0) / 53.0, 0, 1)
        in_climax = cur_t >= 45.3

        k_vol = (0.26 + 0.14 * prog) * (1.28 if in_climax else 1.0)
        kl, kr = make_kick(bass_seq[(idx // 2) % len(bass_seq)], dur=0.38, vol=k_vol, drive=2.1 if in_climax else 1.45)
        add_stereo(bgm, cur_t, kl, kr)

        if in_climax and cur_t >= 50.0:
            k2l, k2r = make_kick(bass_seq[(idx // 2) % len(bass_seq)], dur=0.28, vol=0.32, drive=2.2)
            add_stereo(bgm, cur_t + step * 0.5, k2l, k2r)

        tl, tr = make_tick(rng, accent=(idx % 2 == 0), vol=0.075 + 0.06 * prog)
        add_stereo(bgm, cur_t, tl, tr)
        if cur_t >= 26.0:
            t2l, t2r = make_tick(rng, accent=False, vol=0.06 + 0.05 * prog)
            add_stereo(bgm, cur_t + step * 0.5, t2l, t2r)
        if in_climax and cur_t >= 50.5:
            t3l, t3r = make_tick(rng, accent=False, vol=0.075)
            add_stereo(bgm, cur_t + step * 0.25, t3l, t3r)
            add_stereo(bgm, cur_t + step * 0.75, t3l, t3r)

        if cur_t >= 14.8:
            al, ar = make_arp(arp_seq[idx % len(arp_seq)], dur=0.22, vol=0.10 + 0.09 * prog, bright=3400 if in_climax else 2200)
            add_stereo(bgm, cur_t, al, ar)
            if in_climax:
                a2l, a2r = make_arp(arp_seq[(idx + 3) % len(arp_seq)], dur=0.18, vol=0.13, bright=3800)
                add_stereo(bgm, cur_t + step * 0.5, a2l, a2r)

        cur_t += step
        idx += 1

    # 3. B-minor piano hits
    for ts, freq, vol in [
        (0.5, 246.94, 0.17),
        (5.2, 293.66, 0.16),
        (15.5, 246.94, 0.18),
        (23.2, 261.63, 0.21),  # C4 semitone chill on LIN_WORK reveal
        (33.2, 246.94, 0.19),
        (45.5, 246.94, 0.20),
        (50.2, 261.63, 0.22),
    ]:
        pl, pr = make_piano(freq, dur=3.2, vol=vol)
        add_stereo(bgm, ts, pl, pr)

    # 4. Frame-accurate UI SFX + Live Remote Keystrokes!
    add_stereo(sfx, 1.0, *make_wechat_send())
    add_stereo(sfx, 5.2, *make_wechat_chime(0.44))
    add_stereo(sfx, 9.5, *make_wechat_send())

    add_stereo(sfx, 14.8, *make_swipe(rng))
    add_stereo(sfx, 17.0, *make_data_tick(739.99, 0.24))
    add_stereo(sfx, 20.0, *make_data_tick(880.00, 0.26))
    add_stereo(sfx, 23.2, *make_data_tick(987.77, 0.28))
    add_stereo(sfx, 26.8, *make_boom(rng, gain=0.80))

    add_stereo(sfx, 32.8, *make_swipe(rng))
    add_stereo(sfx, 33.1, *make_boom(rng, gain=0.82))
    add_stereo(sfx, 36.0, *make_data_tick(987.77, 0.26))

    add_stereo(sfx, 45.3, *make_swipe(rng))
    add_stereo(sfx, 45.5, *make_boom(rng, gain=0.85))

    # Crisp remote keyboard keystrokes synced to LINE1 (47.0-49.2s, 7 chars) & LINE2 (50.2-54.0s, 17 chars)
    for k in range(7):
        add_stereo(sfx, 47.0 + k * (2.2 / 7.0), *make_keystroke(rng, vol=0.34))
    for k in range(17):
        add_stereo(sfx, 50.2 + k * (3.8 / 17.0), *make_keystroke(rng, vol=0.36))

    # 5. Hard 0.7s absolute silence cut (57.3s -> 58.0s)
    cut_idx = int(SILENCE_CUT * SR)
    blk_idx = int(BLACKOUT_T * SR)
    fade_n = int(0.012 * SR)
    bgm[cut_idx - fade_n:cut_idx] *= np.linspace(1.0, 0.0, fade_n)[:, None]
    sfx[cut_idx - fade_n:cut_idx] *= np.linspace(1.0, 0.0, fade_n)[:, None]
    bgm[cut_idx:] = 0.0
    sfx[cut_idx:blk_idx] = 0.0

    # 6. Blackout massive impact boom
    add_stereo(sfx, BLACKOUT_T, *make_boom(rng, gain=1.05))
    pl, pr = make_piano(123.47, dur=4.5, vol=0.22)  # Low B2
    add_stereo(bgm, BLACKOUT_T + 0.1, pl, pr)

    mix = np.tanh((bgm + sfx) * 1.22) * 0.91
    peak = np.max(np.abs(mix))
    if peak > 0.96:
        mix = mix / peak * 0.96

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 's2_ep04_soundtrack.wav')
    wavfile.write(out_path, SR, (mix * 32767).astype(np.int16))
    rms = float(np.sqrt(np.mean(mix ** 2)))
    climax_rms = float(np.sqrt(np.mean(mix[int(45*SR):int(57*SR)] ** 2)))
    print(f'Wrote {out_path} ({DURATION}s @ {SR}Hz stereo, rms={rms:.4f}, climax_rms={climax_rms:.4f}, peak={np.max(np.abs(mix)):.3f})')


if __name__ == '__main__':
    main()
