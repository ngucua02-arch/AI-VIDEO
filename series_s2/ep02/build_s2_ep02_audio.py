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


def make_felt_piano(freq, dur=3.4, vol=0.19):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.015)
    s = (
        np.sin(2 * np.pi * freq * t) * np.exp(-t * 1.0)
        + 0.40 * np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t * 2.1)
        + 0.16 * np.sin(2 * np.pi * 3 * freq * t) * np.exp(-t * 3.5)
    )
    s = lp(s, 2000) * att * vol
    return s, s * 0.94


def make_sub_kick_pulse(freq, dur=0.42, vol=0.34):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.008)
    # Pitch-drop punch + tight D-minor sub body
    f_sweep = freq + 55.0 * np.exp(-t * 28.0)
    body = np.sin(2 * np.pi * np.cumsum(f_sweep) / SR) * np.exp(-t * 5.8)
    harm = np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t * 9.0) * 0.28
    s = lp((body + harm) * att * vol, 320)
    return s, s


def make_synth_pluck(freq, dur=0.28, vol=0.14):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.004)
    # Crisp dark saw-like harmonic pluck
    s = (
        np.sin(2 * np.pi * freq * t) * 0.60
        + np.sin(2 * np.pi * 2 * freq * t) * 0.30
        + np.sin(2 * np.pi * 3 * freq * t) * 0.18
        + np.sin(2 * np.pi * 4 * freq * t) * 0.10
    ) * np.exp(-t * 14.0) * att * vol
    s = lp(s, 2600)
    return s * 1.04, s * 0.92


def make_clock_tick(rng, accent=False, vol=0.105):
    dur = 0.05
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = 2650.0 if accent else 1900.0
    click = np.sin(2 * np.pi * f * t) * np.exp(-t * 125)
    air = bp(rng.normal(0, 1, len(t)), 1600, 5600) * np.exp(-t * 95) * 0.65
    s = (click + air) * vol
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


def make_data_tick(freq=880.0, vol=0.24):
    dur = 0.16
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = (np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 1.5 * t)) * np.exp(-t * 26) * vol
    return s, s


def make_alert_ping(vol=0.34):
    dur = 0.45
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = (np.sin(2 * np.pi * 1174.66 * t) * np.exp(-t * 11) + 0.42 * np.sin(2 * np.pi * 1760.0 * t) * np.exp(-t * 15)) * vol
    return s, s


def make_boom(rng, gain=0.95):
    dur = 2.6
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = 96 * np.exp(-t * 2.2) + 32
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.45)
    punch = lp(rng.normal(0, 1, len(t)), 460) * np.exp(-t * 16) * 0.68
    s = np.tanh((sub + punch) * 1.40) * 0.58 * gain
    return s, s


def main():
    rng = np.random.default_rng(20260202)
    N = int(DURATION * SR)
    t = np.linspace(0, DURATION, N, endpoint=False)

    bgm = np.zeros((N, 2), dtype=np.float64)
    sfx = np.zeros((N, 2), dtype=np.float64)

    # 1. Dark D-minor sub-pad + tension riser (~85% of Season 1 intensity)
    bgm[:, 0] += lp(rng.normal(0, 1, N), 400) * 0.015
    bgm[:, 1] += lp(rng.normal(0, 1, N), 400) * 0.015

    env_pad = np.clip(t / 1.5, 0, 1) * (0.62 + 0.38 * np.clip((t - 12.0) / 36.0, 0, 1))
    lfo = 0.82 + 0.18 * np.sin(2 * np.pi * 0.85 * t)
    d1 = np.sin(2 * np.pi * 55.0 * t) * 0.16  # deep A1/D2 weight
    d2 = np.sin(2 * np.pi * 73.42 * t + 0.25 * np.sin(2 * np.pi * 0.22 * t)) * 0.24
    a2 = np.sin(2 * np.pi * 110.0 * t + 0.20 * np.sin(2 * np.pi * 0.28 * t)) * 0.12
    f3 = np.sin(2 * np.pi * 174.61 * t) * np.clip((t - 8.0) / 10.0, 0, 1) * 0.085
    eb3 = np.sin(2 * np.pi * 155.56 * t) * np.clip((t - 42.0) / 10.0, 0, 1) * 0.10

    # Rising tension strings + filtered noise sweep into 57.3s silence cut
    riser_env = np.clip((t - 43.0) / 14.0, 0, 1) ** 1.5
    riser_f = 440.0 + 260.0 * riser_env
    high_str = (
        np.sin(2 * np.pi * np.cumsum(riser_f) / SR) * 0.42
        + np.sin(2 * np.pi * 622.25 * t) * 0.38
        + np.sin(2 * np.pi * 659.25 * t) * 0.28
    ) * riser_env * 0.15
    sweep_noise = bp(rng.normal(0, 1, N), 700, 3800) * (riser_env ** 2.0) * 0.085

    bgm[:, 0] += lp((d1 + d2 + a2 + f3 + eb3), 760) * env_pad * lfo + high_str + sweep_noise
    bgm[:, 1] += lp((d1 + d2 * 0.96 + a2 * 1.04 + f3 * 0.94 + eb3 * 1.04), 720) * env_pad * lfo + high_str * 0.93 + sweep_noise * 0.95

    # 2. Driving thriller bass pulse + dark synth ostinato + crisp clockwork ticks
    bass_notes = [73.42, 73.42, 87.31, 82.41, 73.42, 73.42, 65.41, 69.30]
    pluck_notes = [293.66, 349.23, 329.63, 293.66, 233.08, 293.66, 277.18, 220.00]
    step = 0.50  # 120 BPM crisp thriller momentum (half-time bass + 8th ticks in climax)
    cur_t = 3.0
    idx = 0
    while cur_t < 57.0:
        prog = np.clip((cur_t - 3.0) / 52.0, 0, 1)
        # Punchy sub-bass pulse on every beat
        bl, br = make_sub_kick_pulse(bass_notes[(idx // 2) % len(bass_notes)], dur=0.42, vol=0.26 + 0.15 * prog)
        add_stereo(bgm, cur_t, bl, br)

        # Crisp clockwork tick on every beat, doubling to 8th-note urgency after 44.8s!
        tl, tr = make_clock_tick(rng, accent=(idx % 2 == 0), vol=0.08 + 0.055 * prog)
        add_stereo(bgm, cur_t, tl, tr)
        if cur_t >= 44.8:
            t2l, t2r = make_clock_tick(rng, accent=False, vol=0.065 + 0.04 * prog)
            add_stereo(bgm, cur_t + step * 0.5, t2l, t2r)

        # Dark suspense synth pluck from 14.5s onward
        if cur_t >= 14.5:
            pl, pr = make_synth_pluck(pluck_notes[idx % len(pluck_notes)], dur=0.26, vol=0.095 + 0.075 * prog)
            add_stereo(bgm, cur_t, pl, pr)
            if cur_t >= 44.8 and idx % 2 == 1:
                p2l, p2r = make_synth_pluck(pluck_notes[(idx + 2) % len(pluck_notes)] * 0.5, dur=0.22, vol=0.11)
                add_stereo(bgm, cur_t + step * 0.5, p2l, p2r)

        cur_t += step
        idx += 1

    # 3. Emotional felt piano anchors
    piano_notes = [
        (0.5, 293.66, 0.18),
        (4.0, 329.63, 0.16),
        (7.0, 233.08, 0.20),
        (15.0, 293.66, 0.18),
        (21.0, 277.18, 0.20),
        (33.5, 293.66, 0.18),
        (46.0, 293.66, 0.18),
        (50.6, 277.18, 0.21),
    ]
    for ts, freq, vol in piano_notes:
        pl, pr = make_felt_piano(freq, dur=3.4, vol=vol)
        add_stereo(bgm, ts, pl, pr)

    # 4. Frame-accurate UI SFX
    add_stereo(sfx, 0.6, *make_data_tick(740.0, 0.20))
    add_stereo(sfx, 3.0, *make_data_tick(880.0, 0.20))
    add_stereo(sfx, 7.0, *make_alert_ping(0.36))
    add_stereo(sfx, 7.05, *make_boom(rng, gain=0.76))
    add_stereo(sfx, 9.4, *make_data_tick(587.33, 0.24))

    add_stereo(sfx, 14.3, *make_swipe(rng))
    add_stereo(sfx, 15.5, *make_data_tick(660.0, 0.20))
    add_stereo(sfx, 17.0, *make_data_tick(740.0, 0.22))
    add_stereo(sfx, 18.5, *make_data_tick(830.6, 0.24))
    add_stereo(sfx, 21.0, *make_boom(rng, gain=0.84))
    add_stereo(sfx, 25.5, *make_alert_ping(0.28))

    add_stereo(sfx, 32.3, *make_swipe(rng))
    add_stereo(sfx, 35.0, *make_data_tick(784.0, 0.24))
    add_stereo(sfx, 37.2, *make_data_tick(880.0, 0.26))
    add_stereo(sfx, 39.2, *make_data_tick(1046.5, 0.28))
    add_stereo(sfx, 41.0, *make_boom(rng, gain=0.72))

    add_stereo(sfx, 44.8, *make_swipe(rng))
    add_stereo(sfx, 45.6, *make_wechat_send())
    add_stereo(sfx, 48.2, *make_wechat_chime(0.42))
    add_stereo(sfx, 50.6, *make_wechat_chime(0.46))
    add_stereo(sfx, 50.65, *make_boom(rng, gain=0.86))
    add_stereo(sfx, 54.0, *make_wechat_chime(0.48))
    add_stereo(sfx, 54.05, *make_alert_ping(0.34))

    # 5. Hard 0.7s absolute silence cut (57.3s -> 58.0s)
    cut_idx = int(SILENCE_CUT * SR)
    blk_idx = int(BLACKOUT_T * SR)
    fade_n = int(0.012 * SR)
    bgm[cut_idx - fade_n:cut_idx] *= np.linspace(1.0, 0.0, fade_n)[:, None]
    sfx[cut_idx - fade_n:cut_idx] *= np.linspace(1.0, 0.0, fade_n)[:, None]
    bgm[cut_idx:] = 0.0
    sfx[cut_idx:blk_idx] = 0.0

    # 6. Blackout deep boom
    add_stereo(sfx, BLACKOUT_T, *make_boom(rng, gain=1.0))
    pl, pr = make_felt_piano(146.83, dur=4.5, vol=0.20)
    add_stereo(bgm, BLACKOUT_T + 0.1, pl, pr)

    mix = np.tanh((bgm + sfx) * 1.18) * 0.90
    peak = np.max(np.abs(mix))
    if peak > 0.96:
        mix = mix / peak * 0.96

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 's2_ep02_soundtrack.wav')
    wavfile.write(out_path, SR, (mix * 32767).astype(np.int16))
    rms = float(np.sqrt(np.mean(mix ** 2)))
    print(f'Wrote {out_path} ({DURATION}s @ {SR}Hz stereo, rms={rms:.4f}, peak={np.max(np.abs(mix)):.3f})')


if __name__ == '__main__':
    main()
