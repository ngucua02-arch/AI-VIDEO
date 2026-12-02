import asyncio
import os
import subprocess
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile
import edge_tts

SR = 48000
DURATION = 62.0

FFMPEG = subprocess.check_output(
    ["python", "-c", "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"],
    text=True
).strip()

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

def make_felt_piano(freq, dur=3.2, vol=0.18):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    att = np.minimum(1.0, t / 0.015)
    s = (np.sin(2*np.pi*freq*t)*np.exp(-t*1.15) + 0.38*np.sin(2*np.pi*2*freq*t)*np.exp(-t*2.4))
    s = lp(s, 1600) * att * vol
    return s, s * 0.96

def make_dtmf(f1, f2, dur=0.18, vol=0.22):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    env = np.minimum(1.0, t / 0.008) * np.minimum(1.0, (dur - t) / 0.012)
    s = (np.sin(2*np.pi*f1*t) + np.sin(2*np.pi*f2*t)) * 0.5 * env * vol
    return s, s

def make_ios_tap(rng):
    dur = 0.028
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    n = rng.normal(0, 1, len(t))
    s = (bp(n, 950, 3600)*np.exp(-t*250)*0.35 + np.sin(2*np.pi*380*t)*np.exp(-t*220)*0.25) * 0.4
    return s, s

def make_swipe(rng):
    dur = 0.24
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = bp(rng.normal(0, 1, len(t)), 450, 2300) * np.sin(np.pi*t/dur) * 0.14
    return s, s

def make_wechat_chime(vol=0.42):
    dur = 0.55
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s1 = (np.sin(2*np.pi*1046.5*t) + 0.32*np.sin(2*np.pi*2093*t)) * np.exp(-t*14) * (t < 0.14)
    t2 = np.maximum(0, t - 0.085)
    s2 = (np.sin(2*np.pi*1396.9*t2) + 0.28*np.sin(2*np.pi*2793.8*t2)) * np.exp(-t2*10) * (t >= 0.085)
    s = (s1 + s2) * vol
    return s, s

def make_exposure_shimmer(dur=4.4):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = np.linspace(220, 660, len(t))
    ph = 2*np.pi*np.cumsum(f)/SR
    env = np.sin(np.pi * t / dur)
    s = (np.sin(ph) * 0.5 + np.sin(ph*1.5) * 0.25) * env * 0.09
    return s, s * 0.94

def make_boom(rng, gain=0.88):
    dur = 2.4
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = 90 * np.exp(-t*2.4) + 32
    sub = np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t*1.65)
    punch = lp(rng.normal(0, 1, len(t)), 400) * np.exp(-t*18) * 0.65
    s = np.tanh((sub + punch) * 1.35) * 0.54 * gain
    return s, s

# Hyper-realistic 50Hz Industrial Electrical Box Buzz + Underground Subway Train Passing!
def make_industrial_hum_and_subway(rng, dur=4.8):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    # 1. Authentic AC mains 50Hz transformer buzz (rich odd & even harmonics + slight electrical grit)
    hum = (1.00 * np.sin(2*np.pi*50*t) +
           0.65 * np.sin(2*np.pi*100*t + 0.3) +
           0.42 * np.sin(2*np.pi*150*t + 0.8) +
           0.26 * np.sin(2*np.pi*200*t + 1.2) +
           0.16 * np.sin(2*np.pi*250*t + 1.9) +
           0.10 * np.sin(2*np.pi*300*t + 2.4))
    hum_grit = bp(rng.normal(0, 1, len(t)), 180, 950) * (0.5 + 0.5*np.sin(2*np.pi*100*t)) * 0.14
    hum_sig = (hum * 0.14 + hum_grit) * np.minimum(1.0, t/0.25) * np.minimum(1.0, (dur-t)/0.35)

    # 2. Authentic Underground Subway Passing (low tunnel roar + rhythmic rail-joint "kuang-dang, kuang-dang")
    train_env = np.sin(np.pi * np.clip((t - 0.35) / (dur - 0.5), 0, 1)) ** 1.35
    n_sub = rng.normal(0, 1, len(t))
    tunnel_roar = bp(n_sub, 38, 185) * 0.95 + bp(n_sub, 185, 520) * 0.25
    # Rhythmic bogie wheel clack-clack over rail joints (~every 0.62s: double thud 0.13s apart)
    clacks = np.zeros_like(t)
    ct = 0.75
    while ct < dur - 0.5:
        for off, a in [(0.0, 1.0), (0.14, 0.75)]:
            idx = int((ct + off) * SR)
            d = 0.16
            tc = np.linspace(0, d, int(SR*d), endpoint=False)
            thud = (np.sin(2*np.pi*68*tc)*np.exp(-tc*26) +
                    bp(rng.normal(0, 1, len(tc)), 140, 620)*np.exp(-tc*35)*0.65) * a * 0.55
            end_i = min(len(clacks), idx + len(thud))
            clacks[idx:end_i] += thud[:end_i - idx]
        ct += 0.64
    subway = (tunnel_roar + clacks) * train_env * 0.72
    # Stereo movement left -> right as subway passes beneath!
    pan = np.clip(t / dur, 0.15, 0.85)
    sig_l = hum_sig + subway * (1.15 - pan * 0.5)
    sig_r = hum_sig * 0.96 + subway * (0.65 + pan * 0.5)
    return sig_l, sig_r

def make_button_beep(vol=0.28):
    # Sharp physical voice-recorder stop button "di" beep
    dur = 0.14
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s = (np.sin(2*np.pi*2240*t) + 0.3*np.sin(2*np.pi*4480*t)) * np.exp(-t*32) * vol
    return s, s

async def gen_wechat_voice(rng):
    os.makedirs("voices", exist_ok=True)
    src = r"C:\Users\Administrator\.gemini\antigravity\brain\2702ad3c-2547-46a8-be61-f87d3900c8e3\.user_uploaded\uploaded_media_1796183554723.wav"
    wav = "voices/niannian_user_48k.wav"
    subprocess.run([FFMPEG, "-y", "-i", src, "-ar", str(SR), "-ac", "1", wav],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    sr, data = wavfile.read(wav)
    sig = data.astype(np.float64) / 32768.0
    # Gently trim only dead silence at the very start/end, keeping her natural breath intact!
    nz = np.where(np.abs(sig) > 0.008)[0]
    if len(nz) > 0:
        sig = sig[max(0, nz[0] - int(0.15*SR)):min(len(sig), nz[-1] + int(0.15*SR))]

    # Normalize speech level cleanly before WeChat phone-mic character
    peak_s = np.max(np.abs(sig))
    if peak_s > 0:
        sig = sig / peak_s * 0.85

    # Tasteful WeChat voice-message character (keeps her authentic breathy emotion!)
    sig_ph = bp(sig, 260, 3800, order=3)
    ref1 = np.pad(sig_ph, (int(0.011*SR), 0))[:len(sig_ph)] * 0.16
    sig_ph = np.tanh((sig_ph + ref1) * 1.15) * 0.82

    # Pad 0.6s tail for the 0.35s post-speech physical button "di" beep + subtle 50Hz hum
    tail = np.zeros(int(0.60 * SR))
    full = np.concatenate([sig_ph, tail])
    tf = np.linspace(0, len(full)/SR, len(full), endpoint=False)
    hiss = bp(rng.normal(0, 1, len(full)), 400, 2800) * 0.018
    hum50 = (np.sin(2*np.pi*50*tf) + 0.45*np.sin(2*np.pi*100*tf)) * 0.032
    beep_t = len(sig_ph) / SR + 0.32
    b_l, _ = make_button_beep(vol=0.26)
    b_idx = int(beep_t * SR)
    end_b = min(len(full), b_idx + len(b_l))
    full = full + hiss + hum50
    full[b_idx:end_b] += b_l[:end_b - b_idx]
    print(f"Processed USER real voice clip: {len(full)/SR:.2f}s (beep @ +{beep_t:.2f}s)")
    return full

async def main():
    rng = np.random.default_rng(230205)
    wc_voice = await gen_wechat_voice(rng)

    N = int(DURATION * SR)
    t = np.linspace(0, DURATION, N, endpoint=False)
    bgm = np.zeros((N, 2), dtype=np.float64)
    sfx = np.zeros((N, 2), dtype=np.float64)

    silence_cut = 57.8

    # 1. Dark Analog Sub Drone
    f_dr = np.where(t < 21.6, 36.71, np.where(t < 53.6, 34.65, 36.71))
    f_dr = lp(f_dr, 1.5)
    ph1 = 2*np.pi*np.cumsum(f_dr)/SR
    ph2 = 2*np.pi*np.cumsum(f_dr*1.006)/SR
    dr = lp(np.sin(ph1) + 0.5*np.sin(ph2) + 0.25*np.sin(2*ph1), 240) * (t < silence_cut) * 0.22
    bgm[:, 0] += dr
    bgm[:, 1] += dr * 0.97

    # 2. Heartbeat Pulse
    bt = 2.0
    while bt < 57.5:
        if bt < 21.6: iv, amp = 0.86, 0.24
        elif bt < 35.0: iv, amp = 0.74, 0.28
        elif bt < 53.6: iv, amp = 0.62, 0.34
        else: iv, amp = 0.44, 0.48
        for off, ra, f0 in [(0.0, 1.0, 56.0), (0.16, 0.6, 47.0)]:
            if bt + off >= silence_cut: break
            d = 0.25
            tb = np.linspace(0, d, int(SR*d), endpoint=False)
            hb = np.sin(2*np.pi*np.cumsum(f0*np.exp(-tb*4.5)+28)/SR) * np.exp(-tb*14) * amp * ra
            add_stereo(bgm, bt + off, hb, hb)
        bt += iv

    # 3. Cold Suspense Pluck Ostinato (pauses during WeChat voice & forensic solo!)
    notes = [293.66, 311.13, 415.30, 311.13, 293.66, 349.23, 440.0, 349.23]
    pt, si = 3.0, 0
    while pt < 57.5:
        if not (24.2 <= pt <= 32.2) and not (37.8 <= pt <= 46.2):
            step = 0.36 if pt < 36.0 else 0.24
            freq = notes[si % len(notes)]
            d = 0.34
            tp = np.linspace(0, d, int(SR*d), endpoint=False)
            plk = (np.sin(2*np.pi*freq*tp)*np.exp(-tp*9.5) +
                   0.38*np.sin(2*np.pi*2*freq*tp)*np.exp(-tp*18)) * 0.10
            pan = 0.35 if si % 2 == 0 else 0.65
            add_stereo(bgm, pt, plk*(1-pan)*1.4, plk*pan*1.4)
            pt += step
            si += 1
        else:
            pt += 0.2

    # 4. Dissonant Strings & Finale Riser
    vib = 1.0 + 0.003 * np.sin(2*np.pi*5.2*t)
    s_env = np.clip((t - 36.0) / 4.0, 0, 1) * (t < silence_cut)
    s_base = (np.sin(2*np.pi*146.83*t*vib) + 0.65*np.sin(2*np.pi*220.0*t*vib)) * 0.055 * s_env
    sting = np.clip((t - 53.6) / 0.1, 0, 1) * (t < silence_cut)
    s_diss = (0.9*np.sin(2*np.pi*311.13*t*vib) + 0.85*np.sin(2*np.pi*415.30*t*vib) +
              0.75*np.sin(2*np.pi*622.25*t*vib)) * 0.14 * sting
    r_m = np.clip((t - 53.6) / 4.2, 0, 1) * (t < silence_cut)
    r_f = 311.13 * (2.0 ** (r_m * 1.45))
    r_sig = np.sin(2*np.pi*np.cumsum(r_f)/SR) * (r_m ** 1.4) * 0.18
    bgm[:, 0] += lp(s_base + s_diss + r_sig, 2800)
    bgm[:, 1] += lp(s_base*0.96 + s_diss*1.04 + r_sig*0.95, 2800)

    # Duck BGM cleanly during WeChat voice (24.3-32.2s) and Spectrogram Forensic Solo (38.0-46.2s)!
    duck = np.ones(N, dtype=np.float64)
    duck[int(24.3*SR):int(32.2*SR)] = 0.18
    duck[int(38.0*SR):int(46.0*SR)] = 0.24
    duck = lp(duck, 4.0)
    bgm *= duck[:, None]

    # Hard cut at 57.8s (0.7s dead silence!)
    cut_i = int(silence_cut * SR)
    fn = int(0.015 * SR)
    bgm[cut_i - fn:cut_i, :] *= np.linspace(1.0, 0.0, fn)[:, None]
    bgm[cut_i:, :] = 0.0

    # End card low piano chord at 58.6s
    l, r = make_felt_piano(146.83, 3.3, 0.22)
    add_stereo(bgm, 58.6, l, r)

    # 5. SFX + Realistic WeChat Voice + Forensic Stems!
    for sw in [2.6, 5.4, 9.6, 22.6, 35.2, 50.4, 54.4]:
        l, r = make_swipe(rng)
        add_stereo(sfx, sw, l, r)

    for tp in [8.4, 24.7, 54.2]:
        l, r = make_ios_tap(rng)
        add_stereo(sfx, tp, l, r)

    l, r = make_exposure_shimmer(4.4)
    add_stereo(sfx, 11.2, l, r)

    for bt_m, bg in [(16.5, 0.78), (46.2, 0.82), (53.65, 0.96)]:
        l, r = make_boom(rng, gain=bg)
        add_stereo(sfx, bt_m, l, r)

    l, r = make_wechat_chime(0.40)
    add_stereo(sfx, 21.6, l, r)
    l, r = make_wechat_chime(0.46)
    add_stereo(sfx, 53.6, l, r)

    # Authentic WeChat 7" Voice Message at 24.5s!
    add_stereo(sfx, 24.5, wc_voice, wc_voice, gain=1.12)

    # Forensic Spectrogram Audio Solo (38.5s amplified button beep + 41.2s-46.0s realistic 50Hz industrial hum & subway!)
    b_l, b_r = make_button_beep(vol=0.38)
    add_stereo(sfx, 38.7, b_l, b_r)
    add_stereo(sfx, 39.45, b_l, b_r, gain=0.85)  # quick forensic replay!
    sub_l, sub_r = make_industrial_hum_and_subway(rng, 4.8)
    add_stereo(sfx, 41.2, sub_l, sub_r, gain=1.05)

    # DTMF 1-1-0
    l, r = make_dtmf(697, 1209)
    add_stereo(sfx, 51.4, l, r)
    add_stereo(sfx, 52.0, l, r)
    l0, r0 = make_dtmf(941, 1336)
    add_stereo(sfx, 52.6, l0, r0)

    # Absolute dead silence 57.8s - 58.55s
    sfx[int(57.8*SR):int(58.55*SR), :] = 0.0

    mix = np.tanh((bgm + sfx) * 1.05)
    peak = np.max(np.abs(mix))
    if peak > 0:
        mix = mix * (0.88 / peak)
    wavfile.write("ep02_soundtrack.wav", SR, (mix * 32767).astype(np.int16))
    print(f"Saved upgraded ep02_soundtrack.wav ({DURATION}s, peak={np.max(np.abs(mix)):.3f})")

if __name__ == "__main__":
    asyncio.run(main())
