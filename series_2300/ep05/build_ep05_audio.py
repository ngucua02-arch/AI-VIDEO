import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 48000
DURATION = 65.0

def lp(data, cutoff, order=4):
    sos = butter(order, min(cutoff, SR * 0.48), btype='low', fs=SR, output='sos')
    return sosfilt(sos, data)

def bp(data, low, high, order=3):
    sos = butter(order, [max(20, low), min(high, SR * 0.48)], btype='band', fs=SR, output='sos')
    return sosfilt(sos, data)

def add_stereo(mix, t_sec, sig_l, sig_r=None, gain=1.0):
    if sig_r is None: sig_r = sig_l
    idx = int(t_sec * SR)
    n = len(sig_l)
    if idx >= mix.shape[0] or idx + n <= 0: return
    sm, em = max(0, idx), min(mix.shape[0], idx + n)
    ss = sm - idx
    es = ss + (em - sm)
    mix[sm:em, 0] += sig_l[ss:es] * gain
    mix[sm:em, 1] += sig_r[ss:es] * gain

def make_felt_piano(freq, dur=3.4, vol=0.18):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.018)
    s = (np.sin(2*np.pi*freq*t)*np.exp(-t*1.05) +
         0.38*np.sin(2*np.pi*2*freq*t)*np.exp(-t*2.2) +
         0.14*np.sin(2*np.pi*3*freq*t)*np.exp(-t*3.8))
    s = lp(s, 1750) * att * vol
    return s, s * 0.96

def make_swipe(rng):
    dur = 0.24
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = bp(rng.normal(0, 1, len(t)), 450, 2300) * np.sin(np.pi*t/dur) * 0.14
    return s, s

def make_wechat_send():
    dur = 0.085
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = np.linspace(520, 980, len(t))
    s = np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t * 48) * 0.24
    return s, s

def make_wechat_chime(vol=0.42):
    dur = 0.55
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s1 = (np.sin(2*np.pi*1046.5*t) + 0.32*np.sin(2*np.pi*2093*t)) * np.exp(-t*14) * (t < 0.14)
    t2 = np.maximum(0, t - 0.085)
    s2 = (np.sin(2*np.pi*1396.9*t2) + 0.28*np.sin(2*np.pi*2793.8*t2)) * np.exp(-t2*10) * (t >= 0.085)
    s = (s1 + s2) * vol
    return s, s

def make_security_alert():
    dur = 0.52
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = (np.sin(2*np.pi*1244.5*t)*np.exp(-t*12) + 0.5*np.sin(2*np.pi*1864.6*t)*np.exp(-t*15)) * 0.36
    return s, s

def make_boom(rng, gain=0.90):
    dur = 2.6
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = 92 * np.exp(-t*2.3) + 31
    sub = np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t*1.55)
    punch = lp(rng.normal(0, 1, len(t)), 400) * np.exp(-t*18) * 0.65
    s = np.tanh((sub + punch) * 1.35) * 0.55 * gain
    return s, s

def main():
    rng = np.random.default_rng(230505)
    N = int(DURATION * SR)
    t = np.linspace(0, DURATION, N, endpoint=False)
    bgm = np.zeros((N, 2), dtype=np.float64)
    sfx = np.zeros((N, 2), dtype=False) if False else np.zeros((N, 2), dtype=np.float64)

    silence_cut = 58.8

    # 1. PHASE 1 (0 - 20s): Emotional Revelation Piano (D minor -> F major warmth)
    for pt, pf, pv in [
        (0.3, 293.66, 0.16), (2.5, 349.23, 0.15), (4.8, 440.00, 0.16),
        (7.2, 392.00, 0.14), (9.6, 349.23, 0.15), (12.2, 329.63, 0.14),
        (15.0, 293.66, 0.15), (17.8, 440.00, 0.15)
    ]:
        l, r = make_felt_piano(pf, 3.4, pv)
        add_stereo(bgm, pt, l, r)

    # 2. PHASE 2 (20 - 42s): WARM RELIEF MAJOR CHORDS (F major -> C major -> Bb major!)
    # Makes the 44.2s twist hit 100x harder!
    warm_chords = [
        (20.5, [174.61, 220.00, 261.63, 349.23]),  # F major
        (25.5, [196.00, 246.94, 293.66, 392.00]),  # G / warm lift
        (31.0, [261.63, 329.63, 392.00, 523.25]),  # C major (reunion!)
        (36.0, [233.08, 293.66, 349.23, 466.16])   # Bb major (peaceful!)
    ]
    for ct, freqs in warm_chords:
        for i, f in enumerate(freqs):
            l, r = make_felt_piano(f, 4.8, 0.11)
            add_stereo(bgm, ct + i * 0.18, l, r)

    # Warm soft string pad during relief (20s - 43.2s, drops to silence right before 44.2s!)
    w_env = np.clip((t - 20.0)/3.0, 0, 1) * np.clip((43.4 - t)/1.2, 0, 1)
    w_pad = (np.sin(2*np.pi*174.61*t) + 0.6*np.sin(2*np.pi*261.63*t) + 0.45*np.sin(2*np.pi*329.63*t)) * 0.055 * w_env
    bgm[:, 0] += lp(w_pad, 1800)
    bgm[:, 1] += lp(w_pad * 0.96, 1800)

    # 3. PHASE 3 (44.2s - 58.8s): TOTAL HORROR COLLAPSE (THE THIRD PERSON!)
    # Sub drone slams back in at 44.2s!
    h_env = np.clip((t - 44.2)/0.15, 0, 1) * (t < silence_cut)
    f_h = np.where(t < 52.6, 36.71, 32.70)
    f_h = lp(f_h, 2.0)
    ph1 = 2*np.pi*np.cumsum(f_h)/SR
    ph2 = 2*np.pi*np.cumsum(f_h*1.008)/SR
    h_dr = lp(np.sin(ph1) + 0.55*np.sin(ph2) + 0.30*np.sin(2*ph1), 260) * h_env * 0.28
    bgm[:, 0] += h_dr
    bgm[:, 1] += h_dr * 0.97

    # Rapid pounding heartbeat (44.4s -> 58.5s)
    bt = 44.4
    while bt < 58.4:
        iv = 0.56 if bt < 52.6 else 0.42
        amp = 0.38 if bt < 52.6 else 0.52
        for off, ra, f0 in [(0.0, 1.0, 56.0), (0.15, 0.62, 46.0)]:
            if bt + off >= silence_cut: break
            d = 0.24
            tb = np.linspace(0, d, int(SR*d), endpoint=False)
            hb = np.sin(2*np.pi*np.cumsum(f0*np.exp(-tb*4.5)+28)/SR) * np.exp(-tb*14) * amp * ra
            add_stereo(bgm, bt + off, hb, hb)
        bt += iv

    # Dissonant Horror Strings & Piercing Shepard Riser (44.2s -> 58.8s)
    vib = 1.0 + 0.0035 * np.sin(2*np.pi*5.6*t)
    s_diss = (0.95*np.sin(2*np.pi*311.13*t*vib) + 0.88*np.sin(2*np.pi*415.30*t*vib) +
              0.82*np.sin(2*np.pi*622.25*t*vib)) * 0.14 * np.clip((t - 52.6)/0.12, 0, 1) * (t < silence_cut)
    r_m = np.clip((t - 49.0)/9.8, 0, 1) * (t < silence_cut)
    r_f = 293.66 * (2.0 ** (r_m * 1.55))
    r_sig = np.sin(2*np.pi*np.cumsum(r_f)/SR) * (r_m ** 1.5) * 0.19
    bgm[:, 0] += lp(s_diss + r_sig, 3000)
    bgm[:, 1] += lp(s_diss*1.04 + r_sig*0.95, 3000)

    # Hard cut at 58.8s (0.9s ABSOLUTE DEAD SILENCE!)
    cut_i = int(silence_cut * SR)
    fn = int(0.015 * SR)
    bgm[cut_i - fn:cut_i, :] *= np.linspace(1.0, 0.0, fn)[:, None]
    bgm[cut_i:, :] = 0.0

    # Haunting final D-minor chord on black Season 1 End Card at 59.8s
    for i, f in enumerate([146.83, 220.00, 293.66, 349.23]):
        l, r = make_felt_piano(f, 4.8, 0.14)
        add_stereo(bgm, 59.8 + i*0.09, l, r)

    # 4. SFX
    for sw in [19.0, 30.8]:
        l, r = make_swipe(rng)
        add_stereo(sfx, sw, l, r)

    # Police & Reunion WeChat chimes
    for wc_t, wc_v in [(20.2, 0.34), (25.2, 0.34), (35.2, 0.36)]:
        l, r = make_wechat_chime(wc_v)
        add_stereo(sfx, wc_t, l, r)

    # Gu Yan sends (32.4s warm, 46.8s panic)
    for sp in [32.4, 46.8]:
        l, r = make_wechat_send()
        add_stereo(sfx, sp, l, r)

    # THE CHILLING 23:00:01 TWIST CHIMES!
    for wc_t, wc_v in [(44.2, 0.48), (49.2, 0.44), (55.2, 0.48), (57.0, 0.50)]:
        l, r = make_wechat_chime(wc_v)
        add_stereo(sfx, wc_t, l, r)

    # WeChat Security Center unknown Windows PC alert at 52.6s!
    l, r = make_security_alert()
    add_stereo(sfx, 52.6, l, r)

    # Massive Sub Booms on the final 3 blows
    for bt_m, bg in [(44.25, 0.94), (52.65, 0.96), (57.05, 1.00)]:
        l, r = make_boom(rng, gain=bg)
        add_stereo(sfx, bt_m, l, r)

    # Absolute dead silence 58.8s - 59.75s
    sfx[int(58.8*SR):int(59.75*SR), :] = 0.0

    mix = np.tanh((bgm + sfx) * 1.05)
    peak = np.max(np.abs(mix))
    if peak > 0:
        mix = mix * (0.88 / peak)
    wavfile.write("ep05_soundtrack.wav", SR, (mix * 32767).astype(np.int16))
    print(f"Saved ep05_soundtrack.wav ({DURATION}s, peak={np.max(np.abs(mix)):.3f})")

if __name__ == "__main__":
    main()
