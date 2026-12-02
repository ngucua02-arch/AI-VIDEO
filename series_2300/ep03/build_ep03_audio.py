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

def make_ios_tap(rng):
    dur = 0.028
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    n = rng.normal(0, 1, len(t))
    s = (bp(n, 950, 3600)*np.exp(-t*250)*0.36 + np.sin(2*np.pi*380*t)*np.exp(-t*220)*0.26) * 0.42
    return s, s

def make_swipe(rng):
    dur = 0.24
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = bp(rng.normal(0, 1, len(t)), 450, 2300) * np.sin(np.pi*t/dur) * 0.14
    return s, s

def make_camera_shutter(rng):
    dur = 0.14
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    n = rng.normal(0, 1, len(t))
    c1 = bp(n, 2200, 9500) * np.exp(-t * 100)
    t2 = np.maximum(0, t - 0.045)
    c2 = bp(n, 1600, 7500) * np.exp(-t2 * 115) * (t >= 0.045)
    s = (c1 + 0.72 * c2) * 0.32
    return s, s

def make_wechat_send():
    dur = 0.085
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = np.linspace(520, 980, len(t))
    s = np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t * 48) * 0.25
    return s, s

def make_wechat_chime(vol=0.42):
    dur = 0.55
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s1 = (np.sin(2*np.pi*1046.5*t) + 0.32*np.sin(2*np.pi*2093*t)) * np.exp(-t*14) * (t < 0.14)
    t2 = np.maximum(0, t - 0.085)
    s2 = (np.sin(2*np.pi*1396.9*t2) + 0.28*np.sin(2*np.pi*2793.8*t2)) * np.exp(-t2*10) * (t >= 0.085)
    s = (s1 + s2) * vol
    return s, s

def make_ios_sys_alert():
    # Cold iOS system alert chime (Find My stopped / Door unlocked)
    dur = 0.48
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = (np.sin(2*np.pi*1318.5*t)*np.exp(-t*12) +
         0.45*np.sin(2*np.pi*1975.5*t)*np.exp(-t*16)) * 0.34
    return s, s

def make_door_card_beep():
    # Authentic residential building RFID gate unlock "BEEP-BEEP" + subtle lock click
    dur = 0.38
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    b1 = np.sin(2*np.pi*2600*t) * (t < 0.08) * 0.26
    b2 = np.sin(2*np.pi*3100*t) * ((t >= 0.12) & (t < 0.22)) * 0.28
    s = (b1 + b2) * np.exp(-t * 2.5)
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
    rng = np.random.default_rng(230303)
    N = int(DURATION * SR)
    t = np.linspace(0, DURATION, N, endpoint=False)
    bgm = np.zeros((N, 2), dtype=np.float64)
    sfx = np.zeros((N, 2), dtype=np.float64)

    silence_cut = 57.6

    # 1. Dark Sub Drone (continuous oppressive tension)
    f_dr = np.where(t < 46.4, 36.71, 34.65)
    f_dr = lp(f_dr, 1.5)
    ph1 = 2*np.pi*np.cumsum(f_dr)/SR
    ph2 = 2*np.pi*np.cumsum(f_dr*1.006)/SR
    dr = lp(np.sin(ph1) + 0.5*np.sin(ph2) + 0.26*np.sin(2*ph1), 240) * (t < silence_cut) * 0.23
    bgm[:, 0] += dr
    bgm[:, 1] += dr * 0.97

    # 2. Heartbeat Pulse (accelerates to panic 140 BPM after "你拉窗帘干嘛？" at 46.4s!)
    bt = 1.8
    while bt < 57.3:
        if bt < 21.5: iv, amp = 0.84, 0.24
        elif bt < 34.5: iv, amp = 0.70, 0.30
        elif bt < 46.4: iv, amp = 0.58, 0.36
        else: iv, amp = 0.42, 0.50
        for off, ra, f0 in [(0.0, 1.0, 56.0), (0.15, 0.6, 47.0)]:
            if bt + off >= silence_cut: break
            d = 0.24
            tb = np.linspace(0, d, int(SR*d), endpoint=False)
            hb = np.sin(2*np.pi*np.cumsum(f0*np.exp(-tb*4.5)+28)/SR) * np.exp(-tb*14) * amp * ra
            add_stereo(bgm, bt + off, hb, hb)
        bt += iv

    # 3. Cold Suspense Ostinato (double-time after 29s)
    notes = [293.66, 311.13, 415.30, 311.13, 293.66, 329.63, 440.0, 311.13]
    pt, si = 3.2, 0
    while pt < 57.3:
        step = 0.36 if pt < 29.0 else (0.24 if pt < 46.4 else 0.19)
        freq = notes[si % len(notes)]
        d = 0.32
        tp = np.linspace(0, d, int(SR*d), endpoint=False)
        plk = (np.sin(2*np.pi*freq*tp)*np.exp(-tp*9.5) +
               0.38*np.sin(2*np.pi*2*freq*tp)*np.exp(-tp*18)) * 0.105
        pan = 0.35 if si % 2 == 0 else 0.65
        add_stereo(bgm, pt, plk*(1-pan)*1.4, plk*pan*1.4)
        pt += step
        si += 1

    # 4. Bowed Tension Strings + Suffocating Finale Riser (46.4s -> 57.6s)
    vib = 1.0 + 0.003 * np.sin(2*np.pi*5.4*t)
    s_env = np.clip((t - 21.5) / 6.0, 0, 1) * (t < silence_cut)
    s_warm = (np.sin(2*np.pi*146.83*t*vib) + 0.65*np.sin(2*np.pi*220.0*t*vib)) * 0.055 * s_env
    sting = np.clip((t - 46.4) / 0.12, 0, 1) * (t < silence_cut)
    s_diss = (0.92*np.sin(2*np.pi*311.13*t*vib) + 0.85*np.sin(2*np.pi*415.30*t*vib) +
              0.78*np.sin(2*np.pi*622.25*t*vib)) * 0.14 * sting
    r_m = np.clip((t - 46.4) / 11.2, 0, 1) * (t < silence_cut)
    r_f = 293.66 * (2.0 ** (r_m * 1.45))
    r_sig = np.sin(2*np.pi*np.cumsum(r_f)/SR) * (r_m ** 1.5) * 0.18
    bgm[:, 0] += lp(s_warm + s_diss + r_sig, 2900)
    bgm[:, 1] += lp(s_warm*0.96 + s_diss*1.04 + r_sig*0.95, 2900)

    # Hard cut at 57.6s (0.7s dead silence!)
    cut_i = int(silence_cut * SR)
    fn = int(0.015 * SR)
    bgm[cut_i - fn:cut_i, :] *= np.linspace(1.0, 0.0, fn)[:, None]
    bgm[cut_i:, :] = 0.0

    # End card single low piano note at 58.4s
    l, r = make_felt_piano(146.83, 3.4, 0.22)
    add_stereo(bgm, 58.4, l, r)

    # 5. SFX (Synced to Exact EP03 Events)
    for sw in [2.6, 8.4, 21.5, 34.5, 48.2]:
        l, r = make_swipe(rng)
        add_stereo(sfx, sw, l, r)

    # Zoom taps on iOS Camera (12.0s -> 3x, 15.2s -> 5x)
    for zt in [12.0, 15.2]:
        l, r = make_ios_tap(rng)
        add_stereo(sfx, zt, l, r)

    # Camera Shutter at 18.2s!
    l, r = make_camera_shutter(rng)
    add_stereo(sfx, 18.2, l, r)

    # WeChat incoming chimes (1.2s, 46.4s, 51.2s, 54.0s)
    for wc_t, wc_v in [(1.2, 0.40), (46.4, 0.45), (51.2, 0.46), (54.0, 0.48)]:
        l, r = make_wechat_chime(wc_v)
        add_stereo(sfx, wc_t, l, r)

    # iOS Keyboard taps while typing "稍等，我正穿鞋，两分钟就下去。" (35.8 - 40.4s)
    kt = 35.8
    while kt < 40.4:
        l, r = make_ios_tap(rng)
        add_stereo(sfx, kt, l, r)
        kt += rng.uniform(0.10, 0.17)

    # WeChat send pop at 40.8s
    l, r = make_wechat_send()
    add_stereo(sfx, 40.8, l, r)

    # Find My stopped system chime at 44.5s
    l, r = make_ios_sys_alert()
    add_stereo(sfx, 44.5, l, r)

    # Building Gate RFID card unlock beep at 55.8s!
    l, r = make_door_card_beep()
    add_stereo(sfx, 55.8, l, r)

    # Major dramatic booms
    for bt_m, bg in [(29.2, 0.78), (46.45, 0.92), (54.05, 0.88), (55.85, 0.96)]:
        l, r = make_boom(rng, gain=bg)
        add_stereo(sfx, bt_m, l, r)

    # Absolute dead silence 57.6s - 58.35s
    sfx[int(57.6*SR):int(58.35*SR), :] = 0.0

    mix = np.tanh((bgm + sfx) * 1.06)
    peak = np.max(np.abs(mix))
    if peak > 0:
        mix = mix * (0.88 / peak)
    wavfile.write("ep03_soundtrack.wav", SR, (mix * 32767).astype(np.int16))
    print(f"Saved ep03_soundtrack.wav ({DURATION}s, peak={np.max(np.abs(mix)):.3f})")

if __name__ == "__main__":
    main()
