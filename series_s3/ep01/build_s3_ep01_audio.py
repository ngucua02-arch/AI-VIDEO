import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 48000
DURATION = 63.0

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

# E minor cold felt piano
def make_piano(freq, dur=3.0, vol=0.20):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.015)
    s = (np.sin(2*np.pi*freq*t)*np.exp(-t*1.15) +
         0.40*np.sin(2*np.pi*2*freq*t)*np.exp(-t*2.4) +
         0.16*np.sin(2*np.pi*3*freq*t)*np.exp(-t*4.0))
    return lp(s, 1750) * att * vol, lp(s, 1750) * att * vol * 0.95

def make_swipe(rng):
    dur = 0.24
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = bp(rng.normal(0, 1, len(t)), 450, 2300) * np.sin(np.pi*t/dur) * 0.14
    return s, s

def make_ios_chime(vol=0.40):
    dur = 0.50
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = (np.sin(2*np.pi*1174.66*t)*np.exp(-t*12) + 0.42*np.sin(2*np.pi*1760.0*t)*np.exp(-t*16)) * vol
    return s, s

def make_boom(rng, gain=0.92):
    dur = 2.5
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = 96 * np.exp(-t*2.3) + 33
    sub = np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t*1.55)
    punch = lp(rng.normal(0, 1, len(t)), 420) * np.exp(-t*18) * 0.68
    s = np.tanh((sub + punch) * 1.4) * 0.60 * gain
    return s, s

def main():
    rng = np.random.default_rng(30101)
    N = int(DURATION * SR)
    t = np.linspace(0, DURATION, N, endpoint=False)
    bgm = np.zeros((N, 2), dtype=np.float64)
    sfx = np.zeros((N, 2), dtype=np.float64)

    silence_cut = 57.3

    # 1. E Minor Cold Piano Motif (E4=329.63, G4=392.0, F#4=369.99, B3=246.94, C4=261.63)
    for pt, pf, pv in [
        (0.2, 329.63, 0.18), (2.4, 392.00, 0.17), (4.6, 369.99, 0.17),
        (7.8, 246.94, 0.20), (11.2, 261.63, 0.17), (15.0, 246.94, 0.18),
        (17.5, 329.63, 0.21), (22.0, 311.13, 0.19)  # D#4 tension!
    ]:
        l, r = make_piano(pf, 3.2, pv)
        add_stereo(bgm, pt, l, r)

    # 2. Deep E1 (41.20 Hz) -> F1 (43.65 Hz) Reese Sub Drone (high energy climax!)
    f_dr = np.where(t < 35.5, 41.20, np.where(t < 48.2, 38.89, 41.20))
    f_dr = lp(f_dr, 1.5)
    ph1 = 2*np.pi*np.cumsum(f_dr)/SR
    ph2 = 2*np.pi*np.cumsum(f_dr*1.007)/SR
    dr_env = (0.22 + 0.30 * np.clip((t - 17.5)/32.0, 0, 1)) * (t < silence_cut)
    dr = lp(np.sin(ph1) + 0.58*np.sin(ph2) + 0.35*np.sin(2*ph1) + 0.20*np.sin(3*ph1), 300) * dr_env
    bgm[:, 0] += dr
    bgm[:, 1] += dr * 0.96

    # 3. Escalating Aggressive Heartbeat & 16th-Note Pulse (targets strong climax RMS ~0.33!)
    bt = 8.0
    while bt < 57.1:
        if bt < 17.5: iv, amp = 0.84, 0.28
        elif bt < 35.5: iv, amp = 0.68, 0.36
        elif bt < 45.0: iv, amp = 0.54, 0.44
        else: iv, amp = 0.40, 0.58  # aggressive driving climax!
        for off, ra, f0 in [(0.0, 1.0, 60.0), (0.15, 0.65, 49.0)]:
            if bt + off >= silence_cut: break
            d = 0.24
            tb = np.linspace(0, d, int(SR*d), endpoint=False)
            hb = np.sin(2*np.pi*np.cumsum(f0*np.exp(-tb*4.5)+30)/SR) * np.exp(-tb*13) * amp * ra
            add_stereo(bgm, bt + off, hb, hb)
        bt += iv

    # 4. E-Minor Driving 16th-Note Synth Pulse (17.5s -> 57.2s)
    notes = [329.63, 392.00, 493.88, 392.00, 329.63, 349.23, 466.16, 349.23]  # E minor -> F/Bb tritone!
    pt, si = 17.5, 0
    while pt < 57.15:
        step = 0.28 if pt < 35.5 else (0.19 if pt < 45.0 else 0.14)  # 16th-note surge in climax!
        vol = 0.13 if pt < 45.0 else 0.22
        freq = notes[si % len(notes)]
        d = 0.28
        tp = np.linspace(0, d, int(SR*d), endpoint=False)
        plk = (np.sin(2*np.pi*freq*tp)*np.exp(-tp*10) +
               0.48*np.sin(2*np.pi*2*freq*tp)*np.exp(-tp*18)) * vol
        pan = 0.32 if si % 2 == 0 else 0.68
        add_stereo(bgm, pt, plk*(1-pan)*1.4, plk*pan*1.4)
        pt += step
        si += 1

    # 5. Aggressive Bowed Dissonant Strings & Climax Riser (35.5s -> 57.3s)
    vib = 1.0 + 0.0035 * np.sin(2*np.pi*5.5*t)
    s_env = np.clip((t - 35.5)/4.0, 0, 1) * (t < silence_cut)
    s_diss = (0.95*np.sin(2*np.pi*164.81*t*vib) + 0.85*np.sin(2*np.pi*329.63*t*vib) +
              0.80*np.sin(2*np.pi*349.23*t*vib) + 0.72*np.sin(2*np.pi*466.16*t*vib)) * 0.14 * s_env
    r_m = np.clip((t - 45.0)/12.3, 0, 1) * (t < silence_cut)
    r_f = 329.63 * (2.0 ** (r_m * 1.45))
    r_sig = np.sin(2*np.pi*np.cumsum(r_f)/SR) * (r_m ** 1.35) * 0.24
    bgm[:, 0] += lp(s_diss + r_sig, 3200)
    bgm[:, 1] += lp(s_diss*1.04 + r_sig*0.95, 3200)

    # 0.7s ABSOLUTE SILENCE CUT (57.3s - 58.0s)!
    cut_i = int(silence_cut * SR)
    fn = int(0.015 * SR)
    bgm[cut_i - fn:cut_i, :] *= np.linspace(1.0, 0.0, fn)[:, None]
    bgm[cut_i:, :] = 0.0

    # End card low boom + haunting E2 piano chord at 58.0s!
    l, r = make_boom(rng, gain=0.95)
    add_stereo(bgm, 58.0, l, r)
    l, r = make_piano(164.81, 4.5, 0.22)
    add_stereo(bgm, 58.15, l, r)

    # 6. UI SFX
    for sw in [14.8, 30.8, 48.2]:
        l, r = make_swipe(rng)
        add_stereo(sfx, sw, l, r)

    for bt_m, bg in [(7.8, 0.72), (17.5, 0.85), (35.5, 0.88), (50.85, 0.96)]:
        l, r = make_boom(rng, gain=bg)
        add_stereo(sfx, bt_m, l, r)

    # Cloud recycle bin banner chime at 50.8s
    l, r = make_ios_chime(0.42)
    add_stereo(sfx, 50.8, l, r)

    # Guarantee 0.7s dead silence 57.3s - 57.99s
    sfx[int(57.3*SR):int(57.99*SR), :] = 0.0

    mix = np.tanh((bgm + sfx) * 1.15)
    peak = np.max(np.abs(mix))
    if peak > 0:
        mix = mix * (0.90 / peak)

    climax_rms = float(np.sqrt(np.mean(mix[int(46*SR):int(57.2*SR)]**2)))
    wavfile.write("s3_ep01_soundtrack.wav", SR, (mix * 32767).astype(np.int16))
    print(f"Saved s3_ep01_soundtrack.wav ({DURATION}s, peak={np.max(np.abs(mix)):.3f}, climax_rms={climax_rms:.3f})")

if __name__ == "__main__":
    main()
