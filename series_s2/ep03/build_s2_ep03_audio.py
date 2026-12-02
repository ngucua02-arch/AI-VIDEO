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


def make_cold_bell_piano(freq, dur=3.0, vol=0.18):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.010)
    # Cold glassy C-minor thriller tone
    s = (
        np.sin(2 * np.pi * freq * t) * np.exp(-t * 1.15)
        + 0.35 * np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t * 2.4)
        + 0.18 * np.sin(2 * np.pi * 4 * freq * t) * np.exp(-t * 5.2)
    )
    s = lp(s, 2800) * att * vol
    return s * 1.03, s * 0.94


def make_industrial_kick(freq=65.41, dur=0.38, vol=0.40, drive=1.5):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.005)
    f_sweep = freq + 82.0 * np.exp(-t * 32.0)
    body = np.sin(2 * np.pi * np.cumsum(f_sweep) / SR) * np.exp(-t * 6.2)
    harm = np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t * 10.0) * 0.32
    s = np.tanh((body + harm) * drive) * att * vol
    s = lp(s, 380)
    return s, s


def make_dark_arp(freq, dur=0.22, vol=0.14, bright=2400):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.003)
    # Gritty sawtooth-inspired dark synth arp
    s = (
        np.sin(2 * np.pi * freq * t) * 0.55
        + np.sin(2 * np.pi * 2 * freq * t) * 0.32
        + np.sin(2 * np.pi * 3 * freq * t) * 0.22
        + np.sin(2 * np.pi * 5 * freq * t) * 0.12
    ) * np.exp(-t * 15.0) * att * vol
    s = lp(s, bright)
    return s * 1.06, s * 0.90


def make_metallic_tick(rng, accent=False, vol=0.11):
    dur = 0.045
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f1 = 3100.0 if accent else 2150.0
    f2 = 4650.0 if accent else 3300.0
    metal = (np.sin(2 * np.pi * f1 * t) + 0.5 * np.sin(2 * np.pi * f2 * t)) * np.exp(-t * 120)
    snap = bp(rng.normal(0, 1, len(t)), 2000, 7200) * np.exp(-t * 100) * 0.75
    s = (metal + snap) * vol
    return (s * 1.1, s * 0.85) if accent else (s * 0.85, s * 1.1)


def make_radar_ping(freq=1318.5, vol=0.32):
    dur = 0.65
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = (np.sin(2 * np.pi * freq * t) * np.exp(-t * 7.5) + 0.35 * np.sin(2 * np.pi * freq * 2 * t) * np.exp(-t * 14)) * vol
    return s, s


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


def make_wechat_chime(vol=0.45):
    dur = 0.55
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s1 = (np.sin(2 * np.pi * 1046.5 * t) + 0.30 * np.sin(2 * np.pi * 2093 * t)) * np.exp(-t * 14) * (t < 0.14)
    t2 = np.maximum(0, t - 0.085)
    s2 = (np.sin(2 * np.pi * 1396.9 * t2) + 0.26 * np.sin(2 * np.pi * 2793.8 * t2)) * np.exp(-t2 * 10) * (t >= 0.085)
    s = (s1 + s2) * vol
    return s, s


def make_data_tick(freq=932.33, vol=0.25):
    dur = 0.15
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = (np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 1.5 * t)) * np.exp(-t * 28) * vol
    return s, s


def make_boom(rng, gain=1.0):
    dur = 2.6
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = 98 * np.exp(-t * 2.1) + 31
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.4)
    punch = lp(rng.normal(0, 1, len(t)), 520) * np.exp(-t * 15) * 0.72
    s = np.tanh((sub + punch) * 1.50) * 0.60 * gain
    return s, s


def main():
    rng = np.random.default_rng(20260203)
    N = int(DURATION * SR)
    t = np.linspace(0, DURATION, N, endpoint=False)

    bgm = np.zeros((N, 2), dtype=np.float64)
    sfx = np.zeros((N, 2), dtype=np.float64)

    # 1. Cold C-minor industrial sub-drone + aggressive climax riser (45s -> 57.3s)
    bgm[:, 0] += lp(rng.normal(0, 1, N), 420) * 0.015
    bgm[:, 1] += lp(rng.normal(0, 1, N), 420) * 0.015

    env_pad = np.clip(t / 1.5, 0, 1) * (0.55 + 0.45 * np.clip((t - 15.0) / 30.0, 0, 1))
    c2 = np.sin(2 * np.pi * 65.41 * t + 0.25 * np.sin(2 * np.pi * 0.25 * t)) * 0.24
    g2 = np.sin(2 * np.pi * 98.00 * t) * 0.12
    eb3 = np.sin(2 * np.pi * 155.56 * t) * np.clip((t - 12.0) / 10.0, 0, 1) * 0.085
    # Phrygian Db3 (138.59Hz) gritty bass growl enters hard at 44.6s!
    climax_env = np.clip((t - 44.6) / 12.5, 0, 1)
    db_growl = np.tanh((np.sin(2 * np.pi * 69.30 * t) + 0.55 * np.sin(2 * np.pi * 138.59 * t)) * 2.2) * (climax_env ** 1.2) * 0.20

    # Aggressive climax rising dissonance + air rush (44.6s -> 57.3s)
    riser_f1 = 523.25 + 360.0 * (climax_env ** 1.4)
    riser_f2 = 554.37 + 390.0 * (climax_env ** 1.4)  # sharp semitone friction
    high_tension = (
        np.sin(2 * np.pi * np.cumsum(riser_f1) / SR) * 0.48
        + np.sin(2 * np.pi * np.cumsum(riser_f2) / SR) * 0.42
    ) * (climax_env ** 1.35) * 0.22
    noise_rush = bp(rng.normal(0, 1, N), 900, 5200) * (climax_env ** 1.8) * 0.14

    bgm[:, 0] += lp(c2 + g2 + eb3 + db_growl, 880) * env_pad + high_tension + noise_rush
    bgm[:, 1] += lp(c2 * 0.96 + g2 * 1.04 + eb3 * 0.94 + db_growl, 840) * env_pad + high_tension * 0.92 + noise_rush * 0.94

    # 2. Fresh C-minor 126 BPM syncopated pulse -> Aggressive 16th-note climax!
    step = 0.476  # ~126 BPM
    bass_seq = [65.41, 65.41, 77.78, 73.42, 65.41, 65.41, 69.30, 61.74]  # C2, Eb2, D2, Db2, B1
    arp_seq = [261.63, 311.13, 392.00, 415.30, 392.00, 311.13, 277.18, 246.94]  # C4-Eb4-G4-Ab4-G4-Eb4-Db4-B3

    cur_t = 2.0
    idx = 0
    while cur_t < 57.0:
        prog = np.clip((cur_t - 2.0) / 53.0, 0, 1)
        in_climax = cur_t >= 44.6

        # Punchy industrial sub-kick (harder & faster in climax!)
        k_vol = (0.26 + 0.14 * prog) * (1.28 if in_climax else 1.0)
        k_drive = 2.1 if in_climax else 1.4
        kl, kr = make_industrial_kick(bass_seq[(idx // 2) % len(bass_seq)], dur=0.38, vol=k_vol, drive=k_drive)
        add_stereo(bgm, cur_t, kl, kr)

        # In climax (44.6s+), add aggressive off-beat kick hits on 8th notes!
        if in_climax and cur_t >= 50.0:
            k2l, k2r = make_industrial_kick(bass_seq[(idx // 2) % len(bass_seq)], dur=0.28, vol=0.32, drive=2.2)
            add_stereo(bgm, cur_t + step * 0.5, k2l, k2r)

        # Metallic percussive ticks: quarter -> 8th -> aggressive 16th-note drive in climax!
        tl, tr = make_metallic_tick(rng, accent=(idx % 2 == 0), vol=0.075 + 0.06 * prog)
        add_stereo(bgm, cur_t, tl, tr)
        if cur_t >= 26.0:
            t2l, t2r = make_metallic_tick(rng, accent=False, vol=0.06 + 0.05 * prog)
            add_stereo(bgm, cur_t + step * 0.5, t2l, t2r)
        if in_climax and cur_t >= 50.4:
            t3l, t3r = make_metallic_tick(rng, accent=False, vol=0.075)
            add_stereo(bgm, cur_t + step * 0.25, t3l, t3r)
            add_stereo(bgm, cur_t + step * 0.75, t3l, t3r)

        # Cold C-minor dark synth arp (enters at 15.3s, doubles in climax!)
        if cur_t >= 15.3:
            al, ar = make_dark_arp(arp_seq[idx % len(arp_seq)], dur=0.22, vol=0.10 + 0.09 * prog, bright=3400 if in_climax else 2200)
            add_stereo(bgm, cur_t, al, ar)
            if in_climax:
                a2l, a2r = make_dark_arp(arp_seq[(idx + 3) % len(arp_seq)], dur=0.18, vol=0.13, bright=3800)
                add_stereo(bgm, cur_t + step * 0.5, a2l, a2r)

        cur_t += step
        idx += 1

    # 3. Cold glassy C-minor piano hits
    for ts, freq, vol in [
        (0.5, 261.63, 0.17),
        (4.5, 311.13, 0.16),
        (8.8, 246.94, 0.17),
        (16.0, 261.63, 0.18),
        (26.2, 277.18, 0.21),  # Db4 chill on -38 dBm
        (34.0, 261.63, 0.18),
        (45.2, 261.63, 0.19),
        (53.6, 277.18, 0.23),
    ]:
        pl, pr = make_cold_bell_piano(freq, dur=3.0, vol=vol)
        add_stereo(bgm, ts, pl, pr)

    # 4. Frame-accurate UI SFX (EP03 cues)
    add_stereo(sfx, 1.2, *make_wechat_send())
    add_stereo(sfx, 4.2, *make_wechat_send())
    add_stereo(sfx, 8.6, *make_wechat_chime(0.42))

    add_stereo(sfx, 15.3, *make_swipe(rng))
    add_stereo(sfx, 18.2, *make_radar_ping(1174.66, 0.34))
    add_stereo(sfx, 21.2, *make_data_tick(783.99, 0.24))
    add_stereo(sfx, 22.8, *make_data_tick(932.33, 0.26))
    add_stereo(sfx, 24.4, *make_data_tick(1046.5, 0.26))
    add_stereo(sfx, 26.2, *make_radar_ping(1567.98, 0.38))
    add_stereo(sfx, 26.25, *make_boom(rng, gain=0.86))

    add_stereo(sfx, 32.3, *make_swipe(rng))
    add_stereo(sfx, 35.0, *make_data_tick(783.99, 0.24))
    add_stereo(sfx, 37.2, *make_data_tick(932.33, 0.26))
    add_stereo(sfx, 39.2, *make_data_tick(1046.5, 0.28))
    add_stereo(sfx, 41.0, *make_boom(rng, gain=0.76))

    add_stereo(sfx, 44.6, *make_swipe(rng))
    add_stereo(sfx, 45.4, *make_wechat_send())
    add_stereo(sfx, 48.0, *make_wechat_chime(0.44))
    add_stereo(sfx, 50.4, *make_wechat_chime(0.48))
    add_stereo(sfx, 50.45, *make_boom(rng, gain=0.88))
    add_stereo(sfx, 53.6, *make_wechat_chime(0.50))
    add_stereo(sfx, 53.65, *make_radar_ping(1567.98, 0.36))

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
    pl, pr = make_cold_bell_piano(130.81, dur=4.5, vol=0.22)  # Low C3
    add_stereo(bgm, BLACKOUT_T + 0.1, pl, pr)

    mix = np.tanh((bgm + sfx) * 1.22) * 0.91
    peak = np.max(np.abs(mix))
    if peak > 0.96:
        mix = mix / peak * 0.96

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 's2_ep03_soundtrack.wav')
    wavfile.write(out_path, SR, (mix * 32767).astype(np.int16))
    rms = float(np.sqrt(np.mean(mix ** 2)))
    climax_rms = float(np.sqrt(np.mean(mix[int(45*SR):int(57*SR)] ** 2)))
    print(f'Wrote {out_path} ({DURATION}s @ {SR}Hz stereo, rms={rms:.4f}, climax_rms={climax_rms:.4f}, peak={np.max(np.abs(mix)):.3f})')


if __name__ == '__main__':
    main()
