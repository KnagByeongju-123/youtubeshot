"""러시아 민요풍 연주곡 (직접 지은 오리지널, 사용자 2026-12-01 '러시아 민요풍 연주곡 먼저 mp3로')
   기본 편성 = 기타 + 아코디언(사용자 2026-12-01 '악기를 기타와 아코디언으로 다시 편성' — 4번 기타·1번 아코디언 영상용), --편성 발랄라이카 = 첫 판
   발랄라이카(세모 몸통 세 줄 악기: 가늘고 밝은 줄 소리, 긴 음은 빠르게 떨어 치는 트레몰로) + 바얀(러시아 버튼 아코디언: 리드가 덜 어긋난 맑은 소리) + 콘트라베이스 발랄라이카
   짜임: 전주(바얀 화음, 느리게) 2 → 노래(가 단조 4/4, 72 BPM, 발랄라이카 트레몰로 가락 + 바얀 화음) 8 →
         춤(2/4, 쿵-짝) 16마디를 세 번, 점점 빨라짐(104 → 132 → 168 BPM, 마지막엔 바얀이 가락을 겹침) → 끝 '쾅-쾅'
   화음은 기타샷.py 손 모양 표에 있는 것만(Am Dm E7 C F G7) — 나중에 연주 영상으로도 쓸 수 있게
   사용: python 실사3D/러시아민요풍.py <결과.mp3> [--코드기록 <json>]"""
import sys, os, subprocess, wave, json
import numpy as np
from scipy.signal import lfilter, butter
a = sys.argv[1:]; out = a[0]
SR = 44100; rng = np.random.default_rng(1917)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def env(t, dur, att, rel):
    return (0.5 - 0.5 * np.cos(np.pi * np.clip(t / att, 0, 1))) * (0.5 - 0.5 * np.cos(np.pi * np.clip((dur - t) / rel, 0, 1)))
def ks(f, dur, bright=0.5, damp=0.996):
    n = int(dur * SR); N = max(2, int(SR / f)); exc = np.zeros(n); b = rng.uniform(-1, 1, N); k = max(1, int(round((1 - bright) * 6)))
    exc[:N] = np.convolve(b, np.ones(k) / k, "same")
    if f < 330:                                                           # 낮은 음: 튕김 소음을 걸러 '틱' 없앰
        pole = 0.55 + 0.35 * (1 - f / 330); exc[:N] = lfilter([1 - pole], [1, -pole], lfilter([1 - pole], [1, -pole], exc[:N])); exc[:N] /= np.abs(exc[:N]).max() + 1e-9
    aa = np.zeros(N + 2); aa[0], aa[N], aa[N + 1] = 1, -0.5 * damp, -0.5 * damp
    y = lfilter([1.0], aa, exc); return y / (np.abs(y).max() + 1e-9)
def balalaika(m, dur, vol, damp=0.992):
    """발랄라이카: 짧게 울리는 밝은 줄(줄 두 개를 같은 음으로 함께 침 — 살짝 어긋남)"""
    y = ks(hz(m), dur + 0.05, 0.78, damp) + 0.7 * ks(hz(m) * 1.003, dur + 0.05, 0.78, damp); t = np.arange(len(y)) / SR
    return y * env(t, dur + 0.05, 0.003, 0.05) * vol / 1.7
def tremolo(m, dur, vol, rate=13.0):
    """트레몰로: 긴 음을 손가락으로 빠르게 떨어 침(초당 rate 번), 세기는 물결치듯"""
    sig = np.zeros(int((dur + 0.3) * SR)); k = 0; t_ = 0.0
    while t_ < dur:
        s_ = balalaika(m, 0.22, vol * (0.75 + 0.25 * np.sin(2 * np.pi * t_ * 0.9)) * (1.0 if k % 2 == 0 else 0.8)); i = int(t_ * SR); n = min(len(s_), len(sig) - i); sig[i:i + n] += s_[:n]
        t_ += 1 / rate * (1 + 0.06 * rng.uniform(-1, 1)); k += 1
    tt = np.arange(len(sig)) / SR; return sig * env(tt, len(sig) / SR, 0.01, 0.15)
def bayan(m, dur, vol, bright=0.62):
    """바얀: 리드 둘을 아주 조금만 어긋나게(맑은 소리), 바람통처럼 천천히 부풂"""
    n = int(dur * SR); t = np.arange(n) / SR; s = 0
    for det in (0.0, 0.0012):
        ph = 2 * np.pi * np.cumsum(hz(m) * (1 + det) * np.ones(n)) / SR
        for k in range(1, 7): s = s + np.sin(k * ph) * (bright ** (k - 1)) / k
    return s * (0.85 + 0.15 * np.sin(np.pi * np.clip(t / max(dur, 1e-3), 0, 1))) * env(t, dur, 0.04, 0.08) * vol / 2
def guitar(m, dur, vol, bright=0.45):                                       # 통기타 (줄 튕김)
    y = ks(hz(m), dur + 0.05, bright, 0.996); t = np.arange(len(y)) / SR; return y * env(t, dur + 0.05, 0.014 if m < 57 else 0.005, 0.09) * vol
GA = "--편성" not in a or a[a.index("--편성") + 1] != "발랄라이카"                # 기본 = 기타 + 아코디언 (사용자 2026-12-01 '악기를 기타와 아코디언으로 다시 편성'), --편성 발랄라이카 = 첫 판
def cbass(m, dur, vol):                                                     # 콘트라베이스 발랄라이카(낮고 둥근 튕김)
    y = ks(hz(m), dur + 0.05, 0.3, 0.997); t = np.arange(len(y)) / SR; return y * env(t, dur + 0.05, 0.012, 0.1) * vol
CH = {"Am": [45, 57, 60, 64], "Dm": [38, 57, 62, 65], "E7": [40, 56, 59, 62], "C": [48, 55, 60, 64], "F": [41, 57, 60, 65], "G7": [43, 53, 59, 62]}
# 노래 부분 (4/4, 8분음표 단위, 한 마디 = 8)
SONG = [("Am", [(76, 4), (74, 2), (72, 2)]), ("Dm", [(74, 3), (72, 1), (69, 4)]), ("E7", [(71, 2), (72, 2), (74, 2), (76, 2)]), ("Am", [(72, 4), (69, 4)]),
        ("F", [(72, 3), (74, 1), (77, 4)]), ("C", [(76, 2), (74, 2), (72, 4)]), ("E7", [(71, 3), (68, 1), (71, 2), (74, 2)]), ("Am", [(69, 8)])]
# 춤 부분 (2/4, 8분음표 단위, 한 마디 = 4)
DANCE = [("Am", [(69, 1), (72, 1), (76, 1), (76, 1)]), ("Am", [(76, 1), (74, 1), (72, 2)]), ("Dm", [(74, 1), (77, 1), (81, 1), (81, 1)]), ("Dm", [(81, 1), (79, 1), (77, 2)]),
         ("G7", [(79, 1), (77, 1), (74, 1), (71, 1)]), ("C", [(72, 1), (76, 1), (79, 2)]), ("E7", [(76, 1), (74, 1), (71, 1), (68, 1)]), ("Am", [(69, 2), (None, 2)]),
         ("Am", [(69, 1), (72, 1), (76, 1), (76, 1)]), ("Am", [(76, 1), (74, 1), (72, 2)]), ("Dm", [(74, 1), (77, 1), (81, 1), (81, 1)]), ("Dm", [(81, 1), (79, 1), (77, 2)]),
         ("F", [(77, 1), (76, 1), (74, 1), (72, 1)]), ("E7", [(71, 1), (72, 1), (74, 2)]), ("Am", [(72, 1), (71, 1), (69, 2)]), ("Am", [(69, 2), (None, 2)])]
BARS = [("Am", [], "intro", 72, 4), ("E7", [], "intro", 72, 4)] + [(c, m, "song", 72, 4) for c, m in SONG]
for k_, bpm in enumerate((104, 132, 168)):
    for j_, (c, m) in enumerate(DANCE): BARS.append((c, m, f"dance{k_}", bpm - (0 if j_ > 1 or k_ == 0 else 0), 2))
BARS += [("E7", [(71, 1)], "end", 168, 2), ("Am", [(81, 1)], "end", 100, 2)]
starts = []; tt = 0.5
for c, m, kind, bpm, beats in BARS: starts.append(tt); tt += beats * 60 / bpm
DUR = tt + 3.5; N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
def put(sig, t, pan=0.0):
    i = int(t * SR)
    if i >= N or i < 0: return
    n = min(len(sig), N - i); L[i:i + n] += sig[:n] * (1 - pan); R[i:i + n] += sig[:n] * (1 + pan)
def play_ga(b, cn, mel, kind, bpm, beats, t0):
    """기타 + 아코디언 편성: 노래 = 아코디언이 가락(숨 쉬듯 부풂), 기타는 손가락 아르페지오 / 춤 = 기타가 쿵(베이스)-짝(화음 긁기), 아코디언이 가락,
       마지막 판은 기타도 가락을 한 옥타브 위로 겹침 / 끝 = 둘이 함께 '쾅-쾅'"""
    BT = 60 / bpm; E = BT / 2; ch = CH[cn]; hum = lambda: 0.005 * rng.random(); low = ch[0] + (12 if ch[0] < 40 else 0)
    gch = [low] + [m - 12 if m > 62 else m for m in ch[1:]] + [ch[-1]]
    if kind == "intro":
        for j, m in enumerate(ch): put(bayan(m + (12 if j == 0 else 0), beats * BT * 1.05, 0.2 if j else 0.16), t0 + j * 0.03, -0.25)
        for k, ix in enumerate([0, 1, 2, 3, 4, 3, 2, 1]): put(guitar(gch[ix], E * 3, 0.26 if ix == 0 else 0.15), t0 + k * E + hum(), 0.3)
    elif kind == "song":
        for k, ix in enumerate([0, 2, 3, 4, 1, 2, 3, 4]): put(guitar(gch[ix], E * 3, 0.28 if ix <= 1 else 0.15), t0 + k * E + hum(), 0.3)
    elif kind.startswith("dance"):
        lvl = int(kind[-1])
        put(guitar(low, BT * 0.9, 0.34), t0 + hum(), 0.25); put(guitar(low + (7 if low < 50 else -5), BT * 0.9, 0.30), t0 + BT + hum(), 0.25)
        for bt in (0.5, 1.5):
            for j, m in enumerate(gch[1:]): put(guitar(m, BT * 0.35, 0.10 + 0.02 * lvl, 0.55), t0 + bt * BT + j * 0.007, 0.3)
            for m in ch[1:]: put(bayan(m - 12, BT * 0.3, 0.05 + 0.015 * lvl), t0 + bt * BT, -0.25)
    else:
        last = b == len(BARS) - 1
        for j, m in enumerate(gch): put(guitar(m, 1.8 if last else 0.3, 0.24, 0.55), t0 + j * 0.01, 0.3)
        for m in ch: put(bayan(m + 12, 1.8 if last else 0.3, 0.18), t0, -0.25)
    t = t0
    for m, d in mel:
        dd = d * E
        if m is not None:
            if kind == "song": put(bayan(m, dd * 1.02, 0.34), t, -0.2)
            elif kind.startswith("dance"):
                lvl = int(kind[-1]); put(bayan(m, dd * 0.92, 0.30 + 0.03 * lvl), t, -0.2)
                if lvl == 2: put(guitar(m + 12 if m < 76 else m, dd * 1.2, 0.26, 0.6), t + 0.003, 0.3)
            elif kind == "end": put(bayan(m, 0.4, 0.34), t, -0.2)
        t += dd
for b, ((cn, mel, kind, bpm, beats), t0) in enumerate(zip(BARS, starts)):
    if GA: play_ga(b, cn, mel, kind, bpm, beats, t0); continue
    BT = 60 / bpm; E = BT / 2; ch = CH[cn]; hum = lambda: 0.005 * rng.random()
    if kind == "intro":                                                     # 바얀 화음을 길게 (바람통을 천천히 미는 소리)
        for j, m in enumerate(ch): put(bayan(m + (12 if j == 0 else 0), beats * BT * 1.05, 0.22 if j else 0.18), t0 + j * 0.03, -0.1)
    elif kind == "song":                                                    # 1·3박 베이스, 바얀 화음을 2박씩 은은히
        for bt in (0, 2):
            put(cbass(ch[0] - (0 if bt == 0 else -7 if ch[0] < 44 else 5), BT * 1.9, 0.30), t0 + bt * BT + hum(), -0.25)
            for m in ch[1:]: put(bayan(m, BT * 1.9, 0.10), t0 + bt * BT + 0.02, -0.1)
    elif kind.startswith("dance"):                                          # 쿵(베이스)-짝(바얀 화음 짧게 + 발랄라이카 화음 긁기)
        lvl = int(kind[-1])
        put(cbass(ch[0], BT * 0.9, 0.36), t0 + hum(), -0.25); put(cbass(ch[0] + (7 if ch[0] < 44 else -5), BT * 0.9, 0.30), t0 + BT + hum(), -0.25)
        for bt in (0.5, 1.5):
            for j, m in enumerate(ch[1:]): put(bayan(m, BT * 0.38, 0.12 + 0.03 * lvl), t0 + bt * BT, -0.1); put(balalaika(m, BT * 0.4, 0.07 + 0.02 * lvl), t0 + bt * BT + j * 0.006, 0.3)
    else:                                                                   # 끝 '쾅-쾅'
        for j, m in enumerate(ch): put(balalaika(m + 12, 1.8 if b == len(BARS) - 1 else 0.3, 0.2), t0 + j * 0.008, 0.2); put(bayan(m, 1.8 if b == len(BARS) - 1 else 0.3, 0.2), t0, -0.1)
        put(cbass(ch[0], 1.5, 0.4), t0, -0.2)
    t = t0
    for m, d in mel:
        dd = d * E
        if m is not None:
            if kind == "song": put(tremolo(m, dd * 0.98, 0.34), t, 0.2)
            elif kind.startswith("dance"):
                lvl = int(kind[-1]); put(balalaika(m, dd * 1.2, 0.36 + 0.04 * lvl), t + 0.002, 0.2)
                if lvl == 2: put(bayan(m - 12, dd * 0.9, 0.16), t, -0.15)         # 마지막 판: 바얀이 한 옥타브 아래로 가락을 겹침
            elif kind == "end": put(balalaika(m, 0.4, 0.4), t, 0.2)
        t += dd
mix = np.stack([L, R], 1); rev = np.zeros_like(mix)
_b, _a = butter(2, 2500 / (SR / 2)); wet = lfilter(_b, _a, mix, axis=0); _r = np.random.default_rng(3)
for k_ in range(24):                                                        # 촘촘하고 부드러운 울림 (틱틱 되풀이 없게)
    dl = 0.02 + 0.6 * (k_ / 23) ** 1.6 + _r.uniform(-0.004, 0.004); g = 0.2 * np.exp(-3.2 * dl / 0.6)
    k = int(dl * SR); rev[k:, 0] += wet[:-k, 0] * g; k2 = int((dl + _r.uniform(0.001, 0.006)) * SR); rev[k2:, 1] += wet[:-k2, 1] * g
mix = mix + rev; mix[:int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))[:, None]; fo = int(2.5 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
mix /= np.abs(mix).max() / 0.88; wp = out[:-4] + ".wav"
with wave.open(wp, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
if out.endswith(".mp3"): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wp, "-b:a", "192k", out], check=True); os.remove(wp)
if "--코드기록" in a:
    json.dump({"빠르기": 72, "박초": 60 / 72, "길이초": round(DUR, 3), "아르페지오_초당": 4.0,
               "코드": [{"시작초": round(s_, 3), "코드": c} for s_, (c, *_r2) in zip(starts, BARS)]},
              open(a[a.index("--코드기록") + 1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("→", out, f"({DUR:.1f}초, {len(BARS)}마디)")
