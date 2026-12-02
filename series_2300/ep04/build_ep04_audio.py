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
    if sig_r is None: sig_r = sig_l
    idx = int(t_sec * SR)
    n = len(sig_l)
    if idx >= mix.shape[0] or idx + n <= 0: return
    sm, em = max(0, idx), min(mix.shape[0], idx + n)
    ss = sm - idx
    es = ss + (em - sm)
    mix[sm:em, 0] += sig_l[ss:es] * gain
    mix[sm:em, 1] += sig_r[ss:es] * gain

def make_felt_piano(freq, dur=3.2, vol=0.18):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.015)
    s = (np.sin(2*np.pi*freq*t)*np.exp(-t*1.15) + 0.38*np.sin(2*np.pi*2*freq*t)*np.exp(-t*2.4))
    s = lp(s, 1600) * att * vol
    return s, s * 0.96

def make_deadbolt_lock(rng):
    # Realistic heavy metal security door deadbolt turning & locking ("咔嚓")
    dur = 0.35
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    n = rng.normal(0, 1, len(t))
    c1 = bp(n, 1400, 5200) * np.exp(-t * 95) * 0.55 + np.sin(2*np.pi*260*t)*np.exp(-t*45)*0.4
    t2 = np.maximum(0, t - 0.14)
    c2 = (bp(n, 1800, 6800) * np.exp(-t2 * 110) * 0.7 + np.sin(2*np.pi*185*t2)*np.exp(-t2*35)*0.55) * (t >= 0.14)
    s = np.tanh((c1 + c2) * 1.2) * 0.52
    return s, s

def make_elevator_ding():
    # Distant muffled residential elevator arrival chime ("叮")
    dur = 1.1
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = (np.sin(2*np.pi*1396.9*t) + 0.3*np.sin(2*np.pi*2793.8*t)) * np.exp(-t * 3.8) * 0.12
    return lp(s, 2200), lp(s, 2200) * 0.9

def make_muffled_footstep(rng):
    dur = 0.22
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    n = rng.normal(0, 1, len(t))
    s = (lp(n, 280) * np.exp(-t * 28) * 0.55 + np.sin(2*np.pi*78*t) * np.exp(-t * 24) * 0.35) * 0.32
    return s, s

def make_distant_siren(dur=4.2):
    # Authentic muffled distant Chinese police siren rising from downstairs through window glass!
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    # Two-tone wail (~680Hz <-> ~920Hz)
    f = 780 + 135 * np.sin(2 * np.pi * 0.85 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = (np.sin(ph) + 0.28 * np.sin(2 * ph))
    env = np.sin(np.pi * t / dur) ** 0.85
    s = lp(s, 1350) * env * 0.14
    return s * 0.9, s * 1.05

def make_swipe(rng):
    dur = 0.24
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = bp(rng.normal(0, 1, len(t)), 450, 2300) * np.sin(np.pi*t/dur) * 0.14
    return s, s

def make_sms_chime():
    dur = 0.45
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s1 = np.sin(2*np.pi*987.77*t) * np.exp(-t*14) * (t < 0.12)
    t2 = np.maximum(0, t - 0.08)
    s2 = np.sin(2*np.pi*1318.5*t2) * np.exp(-t2*10) * (t >= 0.08)
    s = (s1 + s2) * 0.32
    return s, s

def make_wechat_chime(vol=0.42):
    dur = 0.55
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s1 = (np.sin(2*np.pi*1046.5*t) + 0.32*np.sin(2*np.pi*2093*t)) * np.exp(-t*14) * (t < 0.14)
    t2 = np.maximum(0, t - 0.085)
    s2 = (np.sin(2*np.pi*1396.9*t2) + 0.28*np.sin(2*np.pi*2793.8*t2)) * np.exp(-t2*10) * (t >= 0.085)
    s = (s1 + s2) * vol
    return s, s

def make_boom(rng, gain=0.88):
    dur = 2.4
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = 90 * np.exp(-t*2.4) + 32
    sub = np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t*1.65)
    punch = lp(rng.normal(0, 1, len(t)), 400) * np.exp(-t*18) * 0.65
    s = np.tanh((sub + punch) * 1.35) * 0.54 * gain
    return s, s

def main():
    rng = np.random.default_rng(230404)
    N = int(DURATION * SR)
    t = np.linspace(0, DURATION, N, endpoint=False)
    bgm = np.zeros((N, 2), dtype=np.float64)
    sfx = np.zeros((N, 2), dtype=np.float64)

    silence_cut = 57.6

    # 1. Dark Analog Sub Drone
    f_dr = np.where(t < 35.0, 36.71, np.where(t < 49.8, 34.65, 32.70))
    f_dr = lp(f_dr, 1.5)
    ph1 = 2*np.pi*np.cumsum(f_dr)/SR
    ph2 = 2*np.pi*np.cumsum(f_dr*1.006)/SR
    dr = lp(np.sin(ph1) + 0.5*np.sin(ph2) + 0.26*np.sin(2*ph1), 240) * (t < silence_cut) * 0.23
    bgm[:, 0] += dr
    bgm[:, 1] += dr * 0.97

    # 2. Heartbeat Pulse (peaks during peephole confrontation & finale twist!)
    bt = 1.5
    while bt < 57.3:
        if bt < 11.5: iv, amp = 0.66, 0.30
        elif bt < 22.0: iv, amp = 0.52, 0.42  # outside the door!
        elif bt < 35.0: iv, amp = 0.78, 0.26  # cerebral analysis
        elif bt < 46.0: iv, amp = 0.62, 0.36
        else: iv, amp = 0.46, 0.48
        for off, ra, f0 in [(0.0, 1.0, 56.0), (0.15, 0.6, 47.0)]:
            if bt + off >= silence_cut: break
            d = 0.24
            tb = np.linspace(0, d, int(SR*d), endpoint=False)
            hb = np.sin(2*np.pi*np.cumsum(f0*np.exp(-tb*4.5)+28)/SR) * np.exp(-tb*14) * amp * ra
            add_stereo(bgm, bt + off, hb, hb)
        bt += iv

    # 3. Cold Suspense Pluck Ostinato (cerebral detective feel 25s -> 57.2s)
    notes = [293.66, 349.23, 440.0, 349.23, 293.66, 311.13, 415.30, 311.13]
    pt, si = 25.0, 0
    while pt < 57.3:
        step = 0.32 if pt < 39.6 else 0.22
        freq = notes[si % len(notes)]
        d = 0.32
        tp = np.linspace(0, d, int(SR*d), endpoint=False)
        plk = (np.sin(2*np.pi*freq*tp)*np.exp(-tp*9.5) +
               0.38*np.sin(2*np.pi*2*freq*tp)*np.exp(-tp*18)) * 0.11
        pan = 0.35 if si % 2 == 0 else 0.65
        add_stereo(bgm, pt, plk*(1-pan)*1.4, plk*pan*1.4)
        pt += step
        si += 1

    # 4. Bowed Tension Strings & Finale Dissonance (35.0s -> 57.6s)
    vib = 1.0 + 0.003 * np.sin(2*np.pi*5.2*t)
    s_env = np.clip((t - 25.0) / 5.0, 0, 1) * (t < silence_cut)
    s_warm = (np.sin(2*np.pi*146.83*t*vib) + 0.65*np.sin(2*np.pi*220.0*t*vib)) * 0.055 * s_env
    sting = np.clip((t - 49.8) / 0.15, 0, 1) * (t < silence_cut)
    s_diss = (0.92*np.sin(2*np.pi*311.13*t*vib) + 0.85*np.sin(2*np.pi*415.30*t*vib) +
              0.78*np.sin(2*np.pi*622.25*t*vib)) * 0.14 * sting
    r_m = np.clip((t - 49.8) / 7.8, 0, 1) * (t < silence_cut)
    r_f = 293.66 * (2.0 ** (r_m * 1.35))
    r_sig = np.sin(2*np.pi*np.cumsum(r_f)/SR) * (r_m ** 1.45) * 0.18
    bgm[:, 0] += lp(s_warm + s_diss + r_sig, 2900)
    bgm[:, 1] += lp(s_warm*0.96 + s_diss*1.04 + r_sig*0.95, 2900)

    # Hard cut at 57.6s (0.7s dead silence!)
    cut_i = int(silence_cut * SR)
    fn = int(0.015 * SR)
    bgm[cut_i - fn:cut_i, :] *= np.linspace(1.0, 0.0, fn)[:, None]
    bgm[cut_i:, :] = 0.0

    # End card single haunting low piano chord at 58.4s
    l, r = make_felt_piano(146.83, 3.4, 0.22)
    add_stereo(bgm, 58.4, l, r)

    # 5. SFX (Synced to Exact EP04 Events)
    # Heavy security door deadbolt lock at 1.2s!
    l, r = make_deadbolt_lock(rng)
    add_stereo(sfx, 1.2, l, r)

    # 12110 SMS reply chime at 7.8s
    l, r = make_sms_chime()
    add_stereo(sfx, 7.8, l, r)

    # Distant elevator ding at 8.8s + 4 slow hallway footsteps (9.8s, 10.6s, 11.4s, 12.2s)
    l, r = make_elevator_ding()
    add_stereo(sfx, 8.8, l, r)
    for ft in [9.8, 10.6, 11.4, 12.2]:
        l, r = make_muffled_footstep(rng)
        add_stereo(sfx, ft, l, r)

    # Distant police siren rising at 19.2s!
    l, r = make_distant_siren(4.2)
    add_stereo(sfx, 19.2, l, r)

    for sw in [11.4, 24.5, 45.8]:
        l, r = make_swipe(rng)
        add_stereo(sfx, sw, l, r)

    # Officer Zhang WeChat/Police chimes (44.8s banner, 49.8s "屋里根本没人", 52.8s "旧iPad和信封")
    for wc_t, wc_v in [(44.8, 0.42), (49.8, 0.45), (52.8, 0.48)]:
        l, r = make_wechat_chime(wc_v)
        add_stereo(sfx, wc_t, l, r)

    # Major dramatic booms
    for bt_m, bg in [(35.2, 0.78), (39.6, 0.85), (49.85, 0.90), (52.85, 0.96)]:
        l, r = make_boom(rng, gain=bg)
        add_stereo(sfx, bt_m, l, r)

    # Absolute dead silence 57.6s - 58.35s
    sfx[int(57.6*SR):int(58.35*SR), :] = 0.0

    mix = np.tanh((bgm + sfx) * 1.06)
    peak = np.max(np.abs(mix))
    if peak > 0:
        mix = mix * (0.88 / peak)
    wavfile.write("ep04_soundtrack.wav", SR, (mix * 32767).astype(np.int16))
    print(f"Saved ep04_soundtrack.wav ({DURATION}s, peak={np.max(np.abs(mix)):.3f})")

if __name__ == "__main__":
    main()
