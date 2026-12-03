import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 48000

def lp(data, cutoff, order=4):
    sos = butter(order, min(cutoff, SR * 0.48), btype='low', fs=SR, output='sos')
    return sosfilt(sos, data)

def bp(data, low, high, order=3):
    sos = butter(order, [max(20, low), min(high, SR * 0.48)], btype='band', fs=SR, output='sos')
    return sosfilt(sos, data)

def add_s(mix, t_sec, sl, sr=None, g=1.0):
    if sr is None: sr = sl
    idx = int(t_sec * SR)
    n = len(sl)
    if idx >= mix.shape[0] or idx + n <= 0: return
    sm, em = max(0, idx), min(mix.shape[0], idx + n)
    ss, es = sm - idx, sm - idx + (em - sm)
    mix[sm:em, 0] += sl[ss:es] * g
    mix[sm:em, 1] += sr[ss:es] * g

def piano(freq, dur=3.2, vol=0.20):
    t = np.linspace(0, dur, int(SR*dur), endpoint=False)
    att = np.minimum(1.0, t/0.016)
    s = (np.sin(2*np.pi*freq*t)*np.exp(-t*1.1) + 0.38*np.sin(2*np.pi*2*freq*t)*np.exp(-t*2.3) + 0.14*np.sin(2*np.pi*3*freq*t)*np.exp(-t*3.9))
    s = lp(s, 1750) * att * vol
    return s, s * 0.96

def boom(rng, gain=0.92):
    dur = 2.5
    t = np.linspace(0, dur, int(SR*dur), endpoint=False)
    f = 94*np.exp(-t*2.3) + 32
    sub = np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*1.55)
    p = lp(rng.normal(0, 1, len(t)), 420)*np.exp(-t*18)*0.66
    s = np.tanh((sub + p)*1.38)*0.58*gain
    return s, s

def swipe(rng):
    dur = 0.24
    t = np.linspace(0, dur, int(SR*dur), endpoint=False)
    s = bp(rng.normal(0, 1, len(t)), 450, 2300)*np.sin(np.pi*t/dur)*0.14
    return s, s

def tap(rng):
    dur = 0.028
    t = np.linspace(0, dur, int(SR*dur), endpoint=False)
    s = (bp(rng.normal(0, 1, len(t)), 950, 3600)*np.exp(-t*250)*0.36 + np.sin(2*np.pi*380*t)*np.exp(-t*220)*0.26)*0.42
    return s, s

def wc_chime(vol=0.42):
    dur = 0.55
    t = np.linspace(0, dur, int(SR*dur), endpoint=False)
    s1 = (np.sin(2*np.pi*1046.5*t) + 0.32*np.sin(2*np.pi*2093*t))*np.exp(-t*14)*(t<0.14)
    t2 = np.maximum(0, t-0.085)
    s2 = (np.sin(2*np.pi*1396.9*t2) + 0.28*np.sin(2*np.pi*2793.8*t2))*np.exp(-t2*10)*(t>=0.085)
    return (s1+s2)*vol, (s1+s2)*vol

def wc_send():
    dur = 0.085
    t = np.linspace(0, dur, int(SR*dur), endpoint=False)
    s = np.sin(2*np.pi*np.cumsum(np.linspace(520, 980, len(t)))/SR)*np.exp(-t*48)*0.24
    return s, s

def unlock_ok():
    dur = 0.5
    t = np.linspace(0, dur, int(SR*dur), endpoint=False)
    s = (np.sin(2*np.pi*659.25*t)*np.exp(-t*14)*(t<0.12) +
         np.sin(2*np.pi*987.77*np.maximum(0, t-0.10))*np.exp(-np.maximum(0, t-0.10)*10)*(t>=0.10))*0.28
    return s, s

def hard_cut(arr, cut_s):
    ci = int(cut_s * SR)
    fn = int(0.015 * SR)
    arr[ci-fn:ci, :] *= np.linspace(1.0, 0.0, fn)[:, None]
    arr[ci:, :] = 0.0

def finish_wav(bgm, sfx, path, cut_s, silence_end):
    sfx[int(cut_s*SR):int(silence_end*SR), :] = 0.0
    mix = np.tanh((bgm + sfx) * 1.12)
    pk = np.max(np.abs(mix))
    if pk > 0: mix = mix * (0.90 / pk)
    rms = float(np.sqrt(np.mean(mix[int(45*SR):int(cut_s*SR)]**2)))
    wavfile.write(path, SR, (mix * 32767).astype(np.int16))
    print(f"Saved {path} (climax_rms={rms:.3f})")

# ---- EP02: G minor (62.0s) ----
def build_ep02():
    rng = np.random.default_rng(30202)
    dur, cut = 62.0, 57.3
    N = int(dur*SR); t = np.linspace(0, dur, N, endpoint=False)
    bgm = np.zeros((N,2)); sfx = np.zeros((N,2))
    # G1=49.00Hz -> F#1=46.25Hz drone
    f = lp(np.where(t<36.5, 49.00, 46.25), 1.5)
    p1 = 2*np.pi*np.cumsum(f)/SR; p2 = 2*np.pi*np.cumsum(f*1.007)/SR
    dr = lp(np.sin(p1)+0.55*np.sin(p2)+0.32*np.sin(2*p1), 290)*(0.22+0.28*np.clip((t-18)/32,0,1))*(t<cut)
    bgm[:,0]+=dr; bgm[:,1]+=dr*0.97
    # G minor pizzicato ostinato (G4=392, Bb4=466.16, D5=587.33, C5=523.25, Ab4=415.30)
    notes = [392.0, 466.16, 587.33, 466.16, 392.0, 415.30, 554.37, 415.30]
    pt, si = 1.5, 0
    while pt < cut-0.1:
        step = 0.34 if pt<24 else (0.22 if pt<44 else 0.145)
        vol = 0.12 if pt<44 else 0.21
        fr = notes[si%len(notes)]
        tp = np.linspace(0, 0.26, int(SR*0.26), endpoint=False)
        plk = (np.sin(2*np.pi*fr*tp)*np.exp(-tp*11)+0.45*np.sin(2*np.pi*2*fr*tp)*np.exp(-tp*19))*vol
        pan = 0.32 if si%2==0 else 0.68
        add_s(bgm, pt, plk*(1-pan)*1.4, plk*pan*1.4)
        pt += step; si += 1
    # Heartbeat
    bt = 6.0
    while bt < cut-0.2:
        iv, amp = (0.78, 0.28) if bt<36 else ((0.56, 0.40) if bt<45 else (0.41, 0.56))
        for off, ra, f0 in [(0.0,1.0,58),(0.15,0.62,48)]:
            if bt+off>=cut: break
            tb = np.linspace(0,0.24,int(SR*0.24),endpoint=False)
            hb = np.sin(2*np.pi*np.cumsum(f0*np.exp(-tb*4.5)+29)/SR)*np.exp(-tb*13)*amp*ra
            add_s(bgm, bt+off, hb)
        bt += iv
    # Climax riser 44-57.3s
    rm = np.clip((t-44)/13.3,0,1)*(t<cut)
    rs = np.sin(2*np.pi*np.cumsum(392*(2**(rm*1.35)))/SR)*(rm**1.4)*0.22
    bgm[:,0]+=lp(rs,3000); bgm[:,1]+=lp(rs*0.95,3000)
    hard_cut(bgm, cut)
    add_s(bgm, 58.0, *boom(rng, 0.95))
    add_s(bgm, 58.15, *piano(196.0, 3.6, 0.22))
    for sw in [17.8, 46.5]: add_s(sfx, sw, *swipe(rng))
    for k in np.arange(19.2, 23.4, 0.14): add_s(sfx, float(k), *tap(rng))
    add_s(sfx, 23.6, *wc_send())
    for wc in [28.2, 36.2, 40.2]: add_s(sfx, wc, *wc_chime(0.42))
    for k in np.arange(51.0, 52.8, 0.28): add_s(sfx, float(k), *tap(rng))
    add_s(sfx, 53.5, *unlock_ok())
    for b,g in [(7.5,0.75),(36.25,0.90),(40.25,0.92),(53.6,0.95)]: add_s(sfx, b, *boom(rng, g))
    finish_wav(bgm, sfx, r"C:\Users\Administrator\.gemini\antigravity\scratch\screenlife-suspense\series_s3\ep02\s3_ep02_soundtrack.wav", cut, 57.99)

# ---- EP03: F# minor (62.0s) ----
def build_ep03():
    rng = np.random.default_rng(30303)
    dur, cut = 62.0, 57.3
    N = int(dur*SR); t = np.linspace(0, dur, N, endpoint=False)
    bgm = np.zeros((N,2)); sfx = np.zeros((N,2))
    # F#1=46.25Hz -> G1=49.00Hz heavy strings + 16th pulse
    f = lp(np.where(t<44.0, 46.25, 43.65), 1.5)
    p1 = 2*np.pi*np.cumsum(f)/SR; p2 = 2*np.pi*np.cumsum(f*1.008)/SR
    dr = lp(np.sin(p1)+0.6*np.sin(p2)+0.35*np.sin(2*p1), 310)*(0.24+0.30*np.clip((t-10)/35,0,1))*(t<cut)
    bgm[:,0]+=dr; bgm[:,1]+=dr*0.96
    vib = 1.0 + 0.0035*np.sin(2*np.pi*5.2*t)
    s_env = np.clip((t-8.0)/6.0, 0, 1)*(t<cut)
    st = (0.9*np.sin(2*np.pi*185.0*t*vib)+0.8*np.sin(2*np.pi*277.18*t*vib)+0.75*np.sin(2*np.pi*369.99*t*vib))*0.11*s_env
    rm = np.clip((t-44.0)/13.3,0,1)*(t<cut)
    rs = np.sin(2*np.pi*np.cumsum(369.99*(2**(rm*1.4)))/SR)*(rm**1.35)*0.23
    bgm[:,0]+=lp(st+rs, 3000); bgm[:,1]+=lp(st*1.03+rs*0.95, 3000)
    # Driving 16th pulse
    notes = [369.99, 440.0, 554.37, 440.0, 369.99, 392.0, 523.25, 392.0]
    pt, si = 12.0, 0
    while pt < cut-0.1:
        step = 0.26 if pt<35 else (0.18 if pt<44 else 0.14)
        vol = 0.13 if pt<44 else 0.22
        fr = notes[si%len(notes)]
        tp = np.linspace(0, 0.24, int(SR*0.24), endpoint=False)
        plk = (np.sin(2*np.pi*fr*tp)*np.exp(-tp*11)+0.45*np.sin(2*np.pi*2*fr*tp)*np.exp(-tp*19))*vol
        pan = 0.3 if si%2==0 else 0.7
        add_s(bgm, pt, plk*(1-pan)*1.4, plk*pan*1.4)
        pt += step; si += 1
    bt = 4.0
    while bt < cut-0.2:
        iv, amp = (0.76, 0.30) if bt<30 else ((0.54, 0.42) if bt<44 else (0.40, 0.58))
        for off, ra, f0 in [(0.0,1.0,59),(0.15,0.62,48)]:
            if bt+off>=cut: break
            tb = np.linspace(0,0.24,int(SR*0.24),endpoint=False)
            hb = np.sin(2*np.pi*np.cumsum(f0*np.exp(-tb*4.5)+29)/SR)*np.exp(-tb*13)*amp*ra
            add_s(bgm, bt+off, hb)
        bt += iv
    hard_cut(bgm, cut)
    add_s(bgm, 58.0, *boom(rng, 0.95))
    add_s(bgm, 58.15, *piano(185.0, 3.6, 0.22))
    for sw in [9.5, 22.0, 44.0]: add_s(sfx, sw, *swipe(rng))
    for wc in [44.2, 48.2, 52.0]: add_s(sfx, wc, *wc_chime(0.45))
    for b,g in [(12.2,0.88),(32.0,0.75),(44.25,0.95),(52.05,0.92)]: add_s(sfx, b, *boom(rng, g))
    finish_wav(bgm, sfx, r"C:\Users\Administrator\.gemini\antigravity\scratch\screenlife-suspense\series_s3\ep03\s3_ep03_soundtrack.wav", cut, 57.99)

# ---- EP04: Warm Bb/F major (0-26s) -> Icy Drop Eb/D minor (26-57.3s) (63.0s) ----
def build_ep04():
    rng = np.random.default_rng(30404)
    dur, cut = 63.0, 57.3
    N = int(dur*SR); t = np.linspace(0, dur, N, endpoint=False)
    bgm = np.zeros((N,2)); sfx = np.zeros((N,2))
    # Warm emotional confession piano (0-25s)
    for ct, chord in [
        (0.4, [233.08, 293.66, 349.23, 466.16]),
        (6.5, [174.61, 220.00, 261.63, 349.23]),
        (13.0, [196.00, 246.94, 293.66, 392.00]),
        (19.5, [233.08, 293.66, 349.23, 466.16])
    ]:
        for i, fr in enumerate(chord):
            add_s(bgm, ct+i*0.18, *piano(fr, 4.5, 0.13))
    w_env = np.clip(t/2.5, 0, 1) * np.clip((26.2-t)/0.8, 0, 1)
    wp = (np.sin(2*np.pi*174.61*t)+0.6*np.sin(2*np.pi*261.63*t))*0.06*w_env
    bgm[:,0]+=lp(wp,1600); bgm[:,1]+=lp(wp*0.96,1600)
    # 26.2s: SUDDEN ICY DROP INTO HORROR!
    h_env = np.clip((t-26.2)/0.15, 0, 1)*(t<cut)
    f = lp(np.where(t<44.0, 38.89, 36.71), 2.0)  # Eb1 -> D1!
    p1 = 2*np.pi*np.cumsum(f)/SR; p2 = 2*np.pi*np.cumsum(f*1.008)/SR
    dr = lp(np.sin(p1)+0.6*np.sin(p2)+0.35*np.sin(2*p1), 310)*0.36*h_env
    bgm[:,0]+=dr; bgm[:,1]+=dr*0.96
    vib = 1.0+0.0038*np.sin(2*np.pi*5.6*t)
    s_diss = (0.95*np.sin(2*np.pi*311.13*t*vib)+0.88*np.sin(2*np.pi*415.30*t*vib)+0.80*np.sin(2*np.pi*622.25*t*vib))*0.15*h_env
    rm = np.clip((t-44.0)/13.3,0,1)*(t<cut)
    rs = np.sin(2*np.pi*np.cumsum(311.13*(2**(rm*1.45)))/SR)*(rm**1.35)*0.24
    bgm[:,0]+=lp(s_diss+rs,3200); bgm[:,1]+=lp(s_diss*1.04+rs*0.95,3200)
    bt = 26.4
    while bt < cut-0.2:
        iv, amp = (0.56, 0.42) if bt<44 else (0.40, 0.60)
        for off, ra, f0 in [(0.0,1.0,60),(0.15,0.65,48)]:
            if bt+off>=cut: break
            tb = np.linspace(0,0.24,int(SR*0.24),endpoint=False)
            hb = np.sin(2*np.pi*np.cumsum(f0*np.exp(-tb*4.5)+29)/SR)*np.exp(-tb*13)*amp*ra
            add_s(bgm, bt+off, hb)
        bt += iv
    hard_cut(bgm, cut)
    add_s(bgm, 58.0, *boom(rng, 0.98))
    add_s(bgm, 58.15, *piano(146.83, 4.2, 0.22))
    for sw in [10.0, 26.0, 44.0]: add_s(sfx, sw, *swipe(rng))
    for wc in [12.5, 19.5, 36.2]: add_s(sfx, wc, *wc_chime(0.42))
    for b,g in [(26.25,0.92),(36.25,0.85),(47.5,0.96)]: add_s(sfx, b, *boom(rng, g))
    finish_wav(bgm, sfx, r"C:\Users\Administrator\.gemini\antigravity\scratch\screenlife-suspense\series_s3\ep04\s3_ep04_soundtrack.wav", cut, 57.99)

# ---- EP05: C minor High-Octane Sting (0-38s) -> Warm F Major Resolution (38-57.3s) (65.0s) ----
def build_ep05():
    rng = np.random.default_rng(30505)
    dur, cut = 65.0, 57.3
    N = int(dur*SR); t = np.linspace(0, dur, N, endpoint=False)
    bgm = np.zeros((N,2)); sfx = np.zeros((N,2))
    # Phase 1: High-octane C minor sting operation (0-38s)!
    st_env = np.clip((38.2-t)/1.0, 0, 1)
    f = 32.70  # C1
    p1 = 2*np.pi*f*t; p2 = 2*np.pi*f*1.007*t
    dr = lp(np.sin(p1)+0.6*np.sin(p2)+0.35*np.sin(2*p1), 300)*0.30*st_env
    bgm[:,0]+=dr; bgm[:,1]+=dr*0.97
    notes = [261.63, 311.13, 392.0, 311.13, 261.63, 349.23, 392.0, 349.23]
    pt, si = 1.0, 0
    while pt < 37.2:
        step = 0.22 if pt<20 else 0.15
        vol = 0.15 if pt<20 else 0.22
        fr = notes[si%len(notes)]
        tp = np.linspace(0, 0.22, int(SR*0.22), endpoint=False)
        plk = (np.sin(2*np.pi*fr*tp)*np.exp(-tp*11)+0.42*np.sin(2*np.pi*2*fr*tp)*np.exp(-tp*19))*vol
        pan = 0.32 if si%2==0 else 0.68
        add_s(bgm, pt, plk*(1-pan)*1.4, plk*pan*1.4)
        pt += step; si += 1
    bt = 2.0
    while bt < 37.0:
        iv, amp = (0.58, 0.38) if bt<20 else (0.44, 0.50)
        for off, ra, f0 in [(0.0,1.0,58),(0.15,0.62,48)]:
            tb = np.linspace(0,0.24,int(SR*0.24),endpoint=False)
            hb = np.sin(2*np.pi*np.cumsum(f0*np.exp(-tb*4.5)+28)/SR)*np.exp(-tb*13)*amp*ra
            add_s(bgm, bt+off, hb)
        bt += iv
    # Phase 2: Radiant Warm F Major Closure Piano (38.2s - 57.3s)!
    for ct, chord in [
        (38.4, [174.61, 220.00, 261.63, 349.23]),
        (43.2, [233.08, 293.66, 349.23, 466.16]),
        (48.0, [261.63, 329.63, 392.00, 523.25]),
        (52.5, [174.61, 220.00, 261.63, 349.23, 440.00])
    ]:
        for i, fr in enumerate(chord):
            add_s(bgm, ct+i*0.16, *piano(fr, 4.8, 0.18))
    w_env = np.clip((t-38.0)/2.5, 0, 1)*(t<cut)
    wp = (np.sin(2*np.pi*174.61*t)+0.65*np.sin(2*np.pi*261.63*t)+0.5*np.sin(2*np.pi*349.23*t))*0.10*w_env
    bgm[:,0]+=lp(wp, 2000); bgm[:,1]+=lp(wp*0.96, 2000)
    hard_cut(bgm, cut)
    # Peaceful warm final chord on black end card at 58.1s
    for i, fr in enumerate([174.61, 220.00, 261.63, 349.23]):
        add_s(bgm, 58.1+i*0.12, *piano(fr, 6.0, 0.16))
    for sw in [19.8, 26.5, 38.0, 46.8]: add_s(sfx, sw, *swipe(rng))
    add_s(sfx, 12.2, *wc_send()); add_s(sfx, 21.0, *wc_send()); add_s(sfx, 54.0, *wc_send())
    for wc in [5.5, 32.2, 48.8, 51.6]: add_s(sfx, wc, *wc_chime(0.38))
    add_s(sfx, 42.6, *unlock_ok())
    for b,g in [(27.8,0.88),(32.25,0.82)]: add_s(sfx, b, *boom(rng, g))
    finish_wav(bgm, sfx, r"C:\Users\Administrator\.gemini\antigravity\scratch\screenlife-suspense\series_s3\ep05\s3_ep05_soundtrack.wav", cut, 57.99)

if __name__ == "__main__":
    build_ep02()
    build_ep03()
    build_ep04()
    build_ep05()
