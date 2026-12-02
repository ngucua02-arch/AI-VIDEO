import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 48000
DURATION = 62.0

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

def make_felt_piano(freq, dur=2.8, vol=0.18):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.015)
    s = (np.sin(2*np.pi*freq*t) * np.exp(-t*1.2) +
         0.40 * np.sin(2*np.pi*2*freq*t) * np.exp(-t*2.6) +
         0.16 * np.sin(2*np.pi*3*freq*t) * np.exp(-t*4.2))
    s = lp(s, 1700) * att * vol
    return s, s * 0.96

def make_stab(freq, dur=0.85, vol=0.22):
    # Sharp cinematic suspense pluck/stab for each of the 6 red letters!
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.008)
    s = (np.sin(2*np.pi*freq*t) +
         0.55 * np.sin(2*np.pi*2*freq*t) +
         0.30 * np.sin(2*np.pi*1.006*freq*t)) * np.exp(-t * 4.5) * att * vol
    return s, s * 0.94

def make_ios_tap(rng):
    dur = 0.028
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    n = rng.normal(0, 1, len(t))
    pop = bp(n, 950, 3600) * np.exp(-t * 250) * 0.38
    thump = np.sin(2*np.pi*rng.uniform(350, 420)*t) * np.exp(-t * 220) * 0.30
    s = (pop + thump) * rng.uniform(0.35, 0.48)
    return s, s

def make_wechat_send():
    dur = 0.085
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = np.linspace(520, 980, len(t))
    s = np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t * 48) * 0.25
    return s, s

def make_wechat_incoming():
    dur = 0.55
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s1 = (np.sin(2*np.pi*1046.5*t) + 0.32*np.sin(2*np.pi*2093*t)) * np.exp(-t*14) * (t < 0.14)
    t2 = np.maximum(0, t - 0.085)
    s2 = (np.sin(2*np.pi*1396.9*t2) + 0.28*np.sin(2*np.pi*2793.8*t2)) * np.exp(-t2*10) * (t >= 0.085)
    s = (s1 + s2) * 0.42
    return s, s

def make_swipe_whoosh(rng):
    dur = 0.24
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    n = rng.normal(0, 1, len(t))
    s = bp(n, 450, 2300) * np.sin(np.pi * t / dur) * 0.14
    return s, s

def make_tick():
    dur = 0.025
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = np.sin(2*np.pi*1850*t) * np.exp(-t * 260) * 0.16
    return s, s

def make_boom(rng, gain=0.88):
    dur = 2.4
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = 90 * np.exp(-t * 2.4) + 32
    sub = np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t * 1.65)
    punch = lp(rng.normal(0, 1, len(t)), 400) * np.exp(-t * 18) * 0.65
    s = np.tanh((sub + punch) * 1.35) * 0.54 * gain
    return s, s

def main():
    rng = np.random.default_rng(230099)
    N = int(DURATION * SR)
    t = np.linspace(0, DURATION, N, endpoint=False)
    bgm = np.zeros((N, 2), dtype=np.float64)
    sfx = np.zeros((N, 2), dtype=np.float64)

    silence_cut = 57.2

    # 1. Lonely Felt Piano (0 - 23s)
    for pt, pf, pv in [
        (0.2, 293.66, 0.16), (2.4, 349.23, 0.15), (4.6, 329.63, 0.14),
        (6.8, 220.00, 0.16), (9.4, 293.66, 0.14), (11.6, 233.08, 0.16),
        (16.0, 311.13, 0.16), (19.2, 220.00, 0.17)
    ]:
        l, r = make_felt_piano(pf, 3.0, pv)
        add_stereo(bgm, pt, l, r)

    # 2. Dark Analog Sub Drone (enters at 5.5s, deepens on every twist)
    dr_env = np.clip((t - 5.2) / 4.0, 0, 1) * (t < silence_cut)
    f_dr = np.where(t < 33.5, 36.71, np.where(t < 51.5, 34.65, 36.71))
    f_dr = lp(f_dr, 1.5)
    ph1 = 2*np.pi*np.cumsum(f_dr)/SR
    ph2 = 2*np.pi*np.cumsum(f_dr*1.006)/SR
    dr = lp(np.sin(ph1) + 0.5*np.sin(ph2) + 0.28*np.sin(2*ph1), 240) * dr_env * 0.24
    bgm[:, 0] += dr
    bgm[:, 1] += dr * 0.97

    # 3. Escalating Heartbeat Pulse (9.5s -> 57.0s)
    bt = 9.5
    while bt < 56.9:
        if bt < 23.0:
            iv, amp = 0.86, 0.24
        elif bt < 33.5:
            iv, amp = 0.70, 0.30
        elif bt < 44.0:
            iv, amp = 0.60, 0.36
        else:
            iv, amp = 0.48, 0.44
        for off, ra, f0 in [(0.0, 1.0, 56.0), (0.16, 0.6, 47.0)]:
            if bt + off >= silence_cut:
                break
            d = 0.25
            tb = np.linspace(0, d, int(SR*d), endpoint=False)
            hb = np.sin(2*np.pi*np.cumsum(f0*np.exp(-tb*4.5)+28)/SR) * np.exp(-tb*14) * amp * ra
            add_stereo(bgm, bt + off, hb, hb)
        bt += iv

    # 4. Cold Suspense Pluck Ostinato (15.5s -> 57.0s, dips 29.5-33.4s for maximum silence contrast)
    notes = [293.66, 349.23, 440.0, 349.23, 293.66, 311.13, 415.30, 311.13]
    pt, si = 15.5, 0
    while pt < 56.9:
        if not (29.6 <= pt <= 33.4):
            step = 0.34 if pt < 33.5 else 0.24
            freq = notes[si % len(notes)]
            d = 0.34
            tp = np.linspace(0, d, int(SR*d), endpoint=False)
            plk = (np.sin(2*np.pi*freq*tp)*np.exp(-tp*9.5) +
                   0.4*np.sin(2*np.pi*2*freq*tp)*np.exp(-tp*18)) * 0.11
            pan = 0.35 if si % 2 == 0 else 0.65
            add_stereo(bgm, pt, plk*(1-pan)*1.4, plk*pan*1.4)
            pt += step
            si += 1
        else:
            pt += 0.25

    # 5. Bowed Strings & Escalating Dissonance (33.5s -> 57.2s)
    vib = 1.0 + 0.003 * np.sin(2*np.pi*5.2*t)
    s_env1 = np.clip((t - 33.5) / 0.15, 0, 1) * (t < silence_cut)
    s_diss = (0.85*np.sin(2*np.pi*311.13*t*vib) + 0.75*np.sin(2*np.pi*415.30*t*vib) +
              0.60*np.sin(2*np.pi*622.25*t*vib)) * 0.11 * s_env1
    # Pitch riser from 45s -> 57.2s!
    r_mask = np.clip((t - 45.0) / 12.2, 0, 1) * (t < silence_cut)
    r_f = 293.66 * (2.0 ** (r_mask * 1.35))
    r_sig = np.sin(2*np.pi*np.cumsum(r_f)/SR) * (r_mask ** 1.5) * 0.16
    bgm[:, 0] += lp(s_diss + r_sig, 2800)
    bgm[:, 1] += lp(s_diss * 1.04 + r_sig * 0.95, 2800)

    # Hard cut BGM at 57.2s (0.7s dead silence!)
    cut_i = int(silence_cut * SR)
    fn = int(0.015 * SR)
    bgm[cut_i - fn:cut_i, :] *= np.linspace(1.0, 0.0, fn)[:, None]
    bgm[cut_i:, :] = 0.0

    # End card single haunting piano chord at 58.0s
    l, r = make_felt_piano(146.83, 3.8, 0.22)
    add_stereo(bgm, 58.0, l, r)

    # 6. SFX (Exact UI Sync)
    for sw in [5.5, 15.5, 16.2, 20.4, 35.8, 44.0]:
        l, r = make_swipe_whoosh(rng)
        add_stereo(sfx, sw, l, r)

    # Booms on major reveals
    for bt_m, bg in [(11.2, 0.72), (33.5, 0.95), (38.2, 0.70), (55.2, 0.95)]:
        l, r = make_boom(rng, gain=bg)
        add_stereo(sfx, bt_m, l, r)

    # iOS Keyboard taps synced to typing window (23.6 - 28.9s)
    kt = 23.6
    while kt < 28.9:
        l, r = make_ios_tap(rng)
        add_stereo(sfx, kt, l, r)
        kt += rng.uniform(0.095, 0.17)

    # WeChat Send pop (29.2s) & AI Send pop (36.8s)
    for sp in [29.2, 36.8]:
        l, r = make_wechat_send()
        add_stereo(sfx, sp, l, r)

    # Tense ticks during "对方正在输入..." (31.8 - 33.3s)
    for tk in [31.8, 32.3, 32.8, 33.2]:
        l, r = make_tick()
        add_stereo(sfx, tk, l, r)

    # Incoming WeChat chime at 33.5s
    l, r = make_wechat_incoming()
    add_stereo(sfx, 33.5, l, r)

    # 6 ESCALATING STABS as the 6 red letters light up: 快 救 我 他 在 看!
    stab_times = [51.2, 51.85, 52.5, 53.15, 53.8, 54.45]
    stab_freqs = [329.63, 349.23, 392.00, 415.30, 466.16, 523.25]
    for st_t, st_f in zip(stab_times, stab_freqs):
        l, r = make_stab(st_f, 0.8, 0.24)
        add_stereo(sfx, st_t, l, r)

    # Absolute dead silence 57.2s - 57.95s
    sfx[int(57.2*SR):int(57.95*SR), :] = 0.0

    mix = np.tanh((bgm + sfx) * 1.06)
    peak = np.max(np.abs(mix))
    if peak > 0:
        mix = mix * (0.88 / peak)
    wavfile.write("ep01_soundtrack.wav", SR, (mix * 32767).astype(np.int16))
    print(f"Saved high-density ep01_soundtrack.wav ({DURATION}s, peak={np.max(np.abs(mix)):.3f})")

if __name__ == "__main__":
    main()
