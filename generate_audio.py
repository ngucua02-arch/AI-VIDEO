import json
import math
import numpy as np
from scipy.signal import butter, lfilter, sosfilt, iirfilter
from scipy.io import wavfile

SR = 48000

def load_timeline(path="timeline.json"):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def butter_lowpass(data, cutoff, sr=SR, order=4):
    sos = butter(order, min(cutoff, sr * 0.48), btype='low', fs=sr, output='sos')
    return sosfilt(sos, data)

def butter_bandpass(data, low, high, sr=SR, order=3):
    sos = butter(order, [max(20, low), min(high, sr * 0.48)], btype='band', fs=sr, output='sos')
    return sosfilt(sos, data)

def butter_highpass(data, cutoff, sr=SR, order=3):
    sos = butter(order, max(20, cutoff), btype='high', fs=sr, output='sos')
    return sosfilt(sos, data)

def add_stereo(mix, t_sec, sig_l, sig_r=None, gain=1.0):
    if sig_r is None:
        sig_r = sig_l
    idx = int(t_sec * SR)
    n = len(sig_l)
    if idx >= mix.shape[0] or idx + n <= 0:
        return
    start_m = max(0, idx)
    end_m = min(mix.shape[0], idx + n)
    start_s = start_m - idx
    end_s = start_s + (end_m - start_m)
    mix[start_m:end_m, 0] += sig_l[start_s:end_s] * gain
    mix[start_m:end_m, 1] += sig_r[start_s:end_s] * gain

# ---- FOLEY & UI SFX GENERATORS ----

def make_key_click(rng, is_backspace=False, frantic=False):
    dur = 0.048
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    # Sharp tactile click + plastic thock
    noise = rng.normal(0, 1, len(t))
    click_hi = butter_bandpass(noise, 2400, 6200) * np.exp(-t * 260)
    f_body = rng.uniform(220, 310) if not is_backspace else rng.uniform(155, 195)
    body = np.sin(2 * np.pi * f_body * t) * np.exp(-t * 140)
    sig = click_hi * 0.65 + body * 0.45
    vol = rng.uniform(0.18, 0.28) * (1.2 if frantic else 1.0)
    pan = rng.uniform(0.42, 0.58)
    return sig * vol * (1 - pan) * 1.4, sig * vol * pan * 1.4

def make_mouse_click(rng):
    dur = 0.032
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    noise = rng.normal(0, 1, len(t))
    hi = butter_bandpass(noise, 3200, 8500) * np.exp(-t * 380)
    mid = np.sin(2 * np.pi * 1650 * t) * np.exp(-t * 280)
    sig = (hi * 0.75 + mid * 0.35) * 0.28
    return sig, sig

def make_wechat_chime():
    # Crisp two-tone modern notification bell
    dur = 0.42
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s1 = (np.sin(2 * np.pi * 880 * t) + 0.35 * np.sin(2 * np.pi * 1760 * t)) * np.exp(-t * 18) * (t < 0.14)
    t2 = np.maximum(0, t - 0.095)
    s2 = (np.sin(2 * np.pi * 1174.66 * t2) + 0.3 * np.sin(2 * np.pi * 2349.32 * t2)) * np.exp(-t2 * 13) * (t >= 0.095)
    sig = (s1 + s2) * 0.24
    return sig * 0.9, sig * 1.1  # slight right pan (WeChat is on right)

def make_send_pop():
    dur = 0.09
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    freq = np.linspace(480, 920, len(t))
    phase = 2 * np.pi * np.cumsum(freq) / SR
    sig = np.sin(phase) * np.exp(-t * 48) * 0.18
    return sig * 0.9, sig * 1.1

def make_dialog_chime():
    dur = 0.35
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    sig = (np.sin(2 * np.pi * 440 * t) + 0.4 * np.sin(2 * np.pi * 659.25 * t)) * np.exp(-t * 12) * 0.22
    return sig, sig

def make_unlock_chime():
    dur = 0.55
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    s1 = np.sin(2 * np.pi * 587.33 * t) * np.exp(-t * 14)
    t2 = np.maximum(0, t - 0.11)
    s2 = np.sin(2 * np.pi * 880.0 * t2) * np.exp(-t2 * 10) * (t >= 0.11)
    sig = (s1 + s2) * 0.24
    return sig, sig

def make_ai_chime():
    dur = 0.35
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    sig = (np.sin(2 * np.pi * 740 * t) * 0.6 + np.sin(2 * np.pi * 1110 * t) * 0.3) * np.exp(-t * 14) * 0.18
    return sig * 1.1, sig * 0.9  # slight left pan (AI is on left)

def make_shutter(rng):
    dur = 0.12
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    n = rng.normal(0, 1, len(t))
    c1 = butter_bandpass(n, 2000, 9000) * np.exp(-t * 95)
    t2 = np.maximum(0, t - 0.045)
    c2 = butter_bandpass(n, 1500, 7000) * np.exp(-t2 * 110) * (t >= 0.045)
    sig = (c1 + 0.7 * c2) * 0.26
    return sig, sig

def make_alert_beep():
    dur = 0.22
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    sig = (np.sin(2 * np.pi * 622.25 * t) + 0.45 * np.sin(2 * np.pi * 932.33 * t)) * np.exp(-t * 14) * 0.26
    return sig, sig

def make_delete_swoosh(rng):
    dur = 0.35
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    n = rng.normal(0, 1, len(t))
    sig = butter_bandpass(n, 600, 3200) * np.sin(np.pi * t / dur) * np.exp(-t * 6) * 0.25
    return sig, sig

def make_boom(rng):
    dur = 2.4
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    freq = 92 * np.exp(-t * 2.2) + 34
    phase = 2 * np.pi * np.cumsum(freq) / SR
    sub = np.sin(phase) * np.exp(-t * 1.65)
    punch = butter_lowpass(rng.normal(0, 1, len(t)), 420) * np.exp(-t * 16) * 0.7
    sig = np.tanh((sub * 0.95 + punch) * 1.4) * 0.55
    return sig, sig

def make_voice_static(rng, dur):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    n = rng.normal(0, 1, len(t))
    # Phone/voice-memo bandpassed static + muffled cadence + abrupt scramble burst at end
    hiss = butter_bandpass(n, 450, 2600) * 0.09
    mod = 0.5 + 0.5 * np.sin(2 * np.pi * 3.8 * t) * np.sin(2 * np.pi * 1.1 * t)
    muffled = butter_bandpass(rng.normal(0, 1, len(t)), 280, 950) * mod * 0.12
    # Sharp rustle/cut near end
    rustle_mask = np.clip((t - (dur - 0.65)) / 0.15, 0, 1) * np.exp(-np.maximum(0, t - (dur - 0.5)) * 8)
    rustle = butter_bandpass(rng.normal(0, 1, len(t)), 300, 4200) * rustle_mask * 0.32
    env = np.minimum(1.0, t / 0.15) * np.minimum(1.0, (dur - t) / 0.08)
    sig = (hiss + muffled + rustle) * env
    return sig, sig

def make_door_knock(rng, pitch_scale=1.0):
    # Hyper-realistic heavy hollow-core / metal security door knock ("咚")
    dur = 0.45
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    # 1. Sharp knuckle transient
    n = rng.normal(0, 1, len(t))
    knuckle = butter_bandpass(n, 700, 3200) * np.exp(-t * 135) * 0.75
    # 2. Hollow door cavity resonance modes (strong low thud ~105Hz, ~215Hz, ~410Hz)
    m1 = np.sin(2 * np.pi * (102 * pitch_scale) * t) * np.exp(-t * 22) * 1.15
    m2 = np.sin(2 * np.pi * (212 * pitch_scale) * t + 0.4) * np.exp(-t * 34) * 0.65
    m3 = np.sin(2 * np.pi * (425 * pitch_scale) * t + 1.1) * np.exp(-t * 55) * 0.30
    # 3. Subtle room air reflection
    room = butter_lowpass(rng.normal(0, 1, len(t)), 650) * np.exp(-t * 14) * 0.18
    raw = knuckle + m1 + m2 + m3 + room
    sig = np.tanh(raw * 1.15) * 0.82
    # Slight stereo depth (door is slightly off-center right/behind)
    return sig * 0.94, sig * 1.04

# ---- MULTI-TRACK CINEMATIC SUSPENSE BGM ----

def synthesize_bgm(duration, silence_cut, rng):
    N = int(duration * SR)
    t = np.linspace(0, duration, N, endpoint=False)
    bgm = np.zeros((N, 2), dtype=np.float64)

    # Smooth tension envelope (0.0 -> 1.0 across the 158s)
    # 0-34: 0.18, 34-76: 0.42, 76-108: 0.65, 108-144: 0.88, 144-158: 1.0
    env_points_t = [0, 8, 34, 62, 76, 108, 123, 144, 153, 157.95, 158.0, duration]
    env_points_v = [0.14, 0.20, 0.36, 0.50, 0.64, 0.82, 0.90, 0.96, 1.00, 1.00, 0.0, 0.0]
    tension = np.interp(t, env_points_t, env_points_v)

    # 1. DARK REESE BASS DRONE (D1 = 36.71 Hz, D2 = 73.42 Hz)
    # Shifts down to C#1 / dissonant tension at 108s!
    base_f = np.where(t < 108.0, 36.71, np.where(t < 134.0, 34.65, 36.71))
    # Smooth pitch transitions
    base_f = butter_lowpass(base_f, 1.2)
    ph1 = 2 * np.pi * np.cumsum(base_f * 1.000) / SR
    ph2 = 2 * np.pi * np.cumsum(base_f * 1.006) / SR
    ph3 = 2 * np.pi * np.cumsum(base_f * 1.996) / SR
    # Soft saw-like harmonic content
    drone_l = (np.sin(ph1) + 0.5 * np.sin(ph2) + 0.32 * np.sin(ph3) + 0.18 * np.sin(3 * ph1))
    drone_r = (np.sin(ph1 + 0.3) + 0.5 * np.sin(ph2 * 1.001) + 0.32 * np.sin(ph3 + 0.7) + 0.18 * np.sin(3 * ph2))
    drone_l = butter_lowpass(drone_l, 260) * (0.14 + 0.14 * tension)
    drone_r = butter_lowpass(drone_r, 260) * (0.14 + 0.14 * tension)
    bgm[:, 0] += drone_l
    bgm[:, 1] += drone_r

    # 2. SUB-BASS HEARTBEAT PULSE (starts at 34s, accelerates after 108s & 144s)
    beat_t = 34.0
    while beat_t < silence_cut - 0.3:
        if beat_t < 76.0:
            interval = 0.88   # ~68 BPM calm tension
            amp = 0.24
        elif beat_t < 108.0:
            interval = 0.72   # ~83 BPM rising
            amp = 0.32
        elif beat_t < 144.0:
            interval = 0.58   # ~103 BPM panic
            amp = 0.40
        else:
            interval = 0.44   # ~136 BPM suffocating
            amp = 0.48

        # Double lub-dub heartbeat
        for offset, rel_amp, f0 in [(0.0, 1.0, 56.0), (0.18, 0.62, 48.0)]:
            bt = beat_t + offset
            if bt >= silence_cut:
                break
            d = 0.28
            tb = np.linspace(0, d, int(SR * d), endpoint=False)
            bf = f0 * np.exp(-tb * 4.5) + 28
            hb = np.sin(2 * np.pi * np.cumsum(bf) / SR) * np.exp(-tb * 14) * amp * rel_amp
            add_stereo(bgm, bt, hb, hb)
        beat_t += interval

    # 3. COLD SUSPENSE OSTINATO / PLUCK (D minor: D4, F4, A4, Bb4, A4, F4, E4, C#4)
    notes_p2 = [293.66, 349.23, 440.00, 349.23, 293.66, 329.63, 440.00, 329.63]
    notes_p4 = [293.66, 311.13, 415.30, 311.13, 293.66, 311.13, 440.00, 311.13]  # D, Eb, Ab (tritone!)
    pt = 34.0
    step_i = 0
    while pt < silence_cut - 0.15:
        if pt < 76.0:
            step = 0.44
            notes = notes_p2
            vol = 0.085
        elif pt < 108.0:
            step = 0.22   # double-time tension!
            notes = notes_p2
            vol = 0.105
        else:
            step = 0.22
            notes = notes_p4
            vol = 0.115

        freq = notes[step_i % len(notes)]
        d = 0.38
        tp = np.linspace(0, d, int(SR * d), endpoint=False)
        # Cold metallic/glassy pluck with damped harmonics
        plk = (np.sin(2 * np.pi * freq * tp) * np.exp(-tp * 9.0) +
               0.45 * np.sin(2 * np.pi * 2 * freq * tp) * np.exp(-tp * 18.0) +
               0.18 * np.sin(2 * np.pi * 3 * freq * tp) * np.exp(-tp * 26.0)) * vol
        pan = 0.35 if (step_i % 2 == 0) else 0.65
        add_stereo(bgm, pt, plk * (1 - pan) * 1.4, plk * pan * 1.4)
        # Subtle ping-pong echo
        if pt + 0.33 < silence_cut:
            add_stereo(bgm, pt + 0.33, plk * pan * 0.42, plk * (1 - pan) * 0.42)
        pt += step
        step_i += 1

    # 4. BOWED DARK STRINGS & DISSONANT HORROR SWELL
    # Enters softly at 60s, shifts to eerie minor-2nd/tritone cluster at 108s, swells to 158s
    str_mask = np.clip((t - 58.0) / 10.0, 0, 1) * (t < silence_cut)
    # Slow vibrato
    vib = 1.0 + 0.003 * np.sin(2 * np.pi * 5.2 * t)
    # Chord notes: D3 (146.83), A3 (220.0), F4 (349.23) -> at 108s adds Eb4 (311.13) & Ab4 (415.30)
    diss_mask = np.clip((t - 108.0) / 1.2, 0, 1) * (t < silence_cut)
    s_base = (np.sin(2 * np.pi * 146.83 * t * vib) +
              0.7 * np.sin(2 * np.pi * 220.00 * t * vib + 0.5) +
              0.5 * np.sin(2 * np.pi * 349.23 * t * vib + 1.2))
    s_diss = (0.85 * np.sin(2 * np.pi * 311.13 * t * vib) +
              0.75 * np.sin(2 * np.pi * 415.30 * t * vib + 0.8) +
              0.60 * np.sin(2 * np.pi * 622.25 * t * vib + 1.7))
    # Rising pitch tension from 134s to 158s (cinematic riser!)
    riser_mask = np.clip((t - 134.0) / 24.0, 0, 1) * (t < silence_cut)
    riser_f = 293.66 * (2.0 ** (riser_mask * 1.45))
    riser_ph = 2 * np.pi * np.cumsum(riser_f) / SR
    riser_sig = (np.sin(riser_ph) + 0.5 * np.sin(riser_ph * 1.008)) * (riser_mask ** 1.6) * 0.16

    pad_l = (s_base * 0.065 * str_mask + s_diss * 0.075 * diss_mask + riser_sig)
    pad_r = (s_base * 0.062 * str_mask + s_diss * 0.078 * diss_mask + riser_sig * 0.95)
    bgm[:, 0] += butter_lowpass(pad_l, 2400)
    bgm[:, 1] += butter_lowpass(pad_r, 2400)

    # 5. Subtle room-tone air floor (cuts completely at 158.0s!)
    room_noise = butter_bandpass(rng.normal(0, 1, N), 120, 900) * 0.006 * (t < silence_cut)
    bgm[:, 0] += room_noise
    bgm[:, 1] += room_noise

    # Hard cut at silence_cut with ultra-short 15ms de-click fade so it's razor sharp!
    cut_idx = int(silence_cut * SR)
    fade_n = int(0.015 * SR)
    if cut_idx < N:
        bgm[cut_idx - fade_n:cut_idx, :] *= np.linspace(1.0, 0.0, fade_n)[:, None]
        bgm[cut_idx:, :] = 0.0

    return bgm

def main():
    tl = load_timeline()
    duration = tl["duration"]
    ev = tl["events"]
    rng = np.random.default_rng(20260419)

    print(f"Synthesizing {duration}s cinematic soundtrack at {SR}Hz...")
    mix = synthesize_bgm(duration, ev["silence_cut"], rng)

    # Add synced Foley & UI SFX
    for t_c in ev["wechat_chimes"]:
        l, r = make_wechat_chime()
        add_stereo(mix, t_c, l, r)

    for t_s in ev["wechat_send"]:
        l, r = make_send_pop()
        add_stereo(mix, t_s, l, r)

    for t_m in ev["mouse_clicks"]:
        l, r = make_mouse_click(rng)
        add_stereo(mix, t_m, l, r)

    for t_d in ev["dialog_chimes"]:
        l, r = make_dialog_chime()
        add_stereo(mix, t_d, l, r)

    for t_u in ev["unlock_chimes"]:
        l, r = make_unlock_chime()
        add_stereo(mix, t_u, l, r)

    for t_a in ev["ai_chimes"]:
        l, r = make_ai_chime()
        add_stereo(mix, t_a, l, r)

    for t_sh in ev["shutter_clicks"]:
        l, r = make_shutter(rng)
        add_stereo(mix, t_sh, l, r)

    for t_al in ev["alert_beeps"]:
        l, r = make_alert_beep()
        add_stereo(mix, t_al, l, r)

    for t_del in ev["delete_swoosh"]:
        l, r = make_delete_swoosh(rng)
        add_stereo(mix, t_del, l, r)

    for b in ev["booms"]:
        l, r = make_boom(rng)
        add_stereo(mix, b["t"], l, r, gain=b["gain"])

    vs = ev["voice_static"]
    l, r = make_voice_static(rng, vs["end"] - vs["start"])
    add_stereo(mix, vs["start"], l, r)

    for tb in ev["typing_bursts"]:
        cur = tb["start"]
        is_bs = tb["mode"] == "backspace"
        is_fr = tb["mode"] == "frantic"
        while cur < tb["end"]:
            l, r = make_key_click(rng, is_backspace=is_bs, frantic=is_fr)
            add_stereo(mix, cur, l, r)
            jitter = rng.uniform(0.65, 1.35)
            cur += (1.0 / tb["rate"]) * jitter

    # Ensure absolute silence between silence_cut and first door knock!
    c_start = int(ev["silence_cut"] * SR)
    c_end = int((ev["door_knocks"][0] - 0.01) * SR)
    mix[c_start:c_end, :] = 0.0

    # Add the two chilling security-door knocks ("咚、咚")
    for i, t_k in enumerate(ev["door_knocks"]):
        l, r = make_door_knock(rng, pitch_scale=(1.0 if i == 0 else 0.96))
        add_stereo(mix, t_k, l, r, gain=1.0)

    # Gentle soft-clip mastering & normalize to -1.5 dBFS
    mix = np.tanh(mix * 1.05)
    peak = np.max(np.abs(mix))
    if peak > 0:
        mix = mix * (0.84 / peak)

    pcm16 = (mix * 32767).astype(np.int16)
    out_path = "soundtrack.wav"
    wavfile.write(out_path, SR, pcm16)
    print(f"Done! Saved {out_path} ({len(pcm16)/SR:.2f}s, peak={np.max(np.abs(mix)):.3f})")

if __name__ == "__main__":
    main()
