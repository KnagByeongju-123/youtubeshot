"""러시아 정교회 성가풍 연주곡 — 엄숙하게 (직접 지은 오리지널, 사용자 2026-12-01 '좀 더 엄숙한 느낌 있는 곡으로', 정교회 성당 배경, 4번 기타·1번 아코디언)
   아코디언 = 성가대: 바닥에 으뜸음(A)을 끝없이 지속하는 '이손' + 화음을 숨 쉬듯 길게 + 좁은 음역에서 차례로 오르내리는 성가 가락(후반엔 3도 아래 둘째 목소리)
   기타 = 종: 마디 첫 박의 낮은 음 + 맑은 옥타브 위 울림, 천천히 화음을 짚음. 가 단조 4/4, 60 BPM, 21마디(약 90초), 큰 성당 울림
   사용: python 실사3D/러시아성가풍.py <결과.mp3> [--코드기록 <json>]"""
import sys, os, subprocess, wave, json
import numpy as np
from scipy.signal import lfilter, butter
a = sys.argv[1:]; out = a[0]
SR = 44100; rng = np.random.default_rng(988)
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
BPM = 60; BT = 60 / BPM; E = BT / 2; BAR = 4 * BT
# 성가풍 가락: 좁은 음역에서 차례로 오르내림(정교회 성가처럼), 8분음표 단위, 한 마디 = 8
A_ = [("Am", [(69, 4), (71, 2), (72, 2)]), ("Dm", [(74, 4), (72, 2), (71, 2)]), ("Am", [(72, 4), (71, 2), (69, 2)]), ("E7", [(71, 8)]),
      ("Am", [(72, 4), (74, 2), (76, 2)]), ("F", [(77, 4), (76, 2), (74, 2)]), ("Dm", [(74, 4), (72, 2), (71, 2)]), ("E7", [(71, 6), (68, 2)])]
B_ = [("F", [(77, 4), (76, 2), (77, 2)]), ("C", [(79, 4), (77, 2), (76, 2)]), ("Dm", [(77, 4), (76, 2), (74, 2)]), ("Am", [(76, 8)]),
      ("Dm", [(74, 4), (76, 2), (77, 2)]), ("Am", [(76, 4), (74, 2), (72, 2)]), ("E7", [(71, 4), (72, 2), (71, 2)]), ("Am", [(69, 8)])]
END = [("Dm", [(74, 4), (72, 4)]), ("E7", [(71, 8)]), ("Am", [(69, 8)])]
BARS = [("Am", [], "intro"), ("Am", [], "intro")] + [(c, m, "A") for c, m in A_] + [(c, m, "B") for c, m in B_] + [(c, m, "end") for c, m in END]
SC = [0, 2, 3, 5, 7, 8, 11]                                                  # 가 단조(화성) 음계 — 3도 아래 화음용
def third_below(m):
    pc = (m - 9) % 12; o = m - pc; i_ = max(k_ for k_, v_ in enumerate(SC) if v_ <= pc); j_ = i_ - 2
    return o + SC[j_] if j_ >= 0 else o - 12 + SC[j_ + 7]
DUR = len(BARS) * BAR + 7.0; N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
def put(sig, t, pan=0.0):
    i = int(t * SR)
    if i >= N or i < 0: return
    n = min(len(sig), N - i); L[i:i + n] += sig[:n] * (1 - pan); R[i:i + n] += sig[:n] * (1 + pan)
def guitar(m, dur, vol, bright=0.42):
    y = ks(hz(m), dur + 0.05, bright, 0.998); t = np.arange(len(y)) / SR; return y * env(t, dur + 0.05, 0.016 if m < 57 else 0.006, 0.2) * vol
def bell(m, dur, vol):                                                      # 기타로 치는 종소리: 낮은 음 + 12프렛 하모닉(맑은 옥타브 위)
    return guitar(m, dur, vol * 0.8, 0.35) + 0.45 * guitar(m + 12, dur, vol * 0.6, 0.25)
SCORE = []                                                                  # 아코디언 가락 음표 [시작 박, 끝 박, 음] (기타샷.py --악보: 손가락이 이대로 누름)
for b, (cn, mel, kind) in enumerate(BARS):
    t0 = 0.6 + b * BAR; ch = CH[cn]; last = b == len(BARS) - 1; low = ch[0] + (12 if ch[0] < 40 else 0)
    # 아코디언 = 성가대처럼 바닥에 '이손'(으뜸음 A 를 끝없이 지속) + 화음을 숨 쉬듯 길게
    put(bayan(45, BAR * (2.0 if last else 1.02), 0.16, 0.5), t0, -0.25); put(bayan(52, BAR * (2.0 if last else 1.02), 0.08, 0.5), t0, -0.25)
    if kind != "intro":
        for m in ch[1:]: put(bayan(m - 12, BAR * (2.0 if last else 1.02), 0.07 if kind == "A" else 0.10, 0.55), t0 + 0.05, -0.2)
    # 기타 = 종처럼 무겁게: 전주·마디 첫 박에 낮은 종, A 는 4분음표로 천천히 화음을 짚고, B 는 8분음표로 조금 더 흐름
    if kind == "intro": put(bell(45 if b == 0 else 40, BAR * 1.2, 0.34), t0, 0.3); put(bell(52, BAR * 0.6, 0.18), t0 + 2 * BT, 0.3)
    elif kind == "A":
        put(bell(low, BAR * 1.1, 0.26), t0, 0.3)
        for k, m in enumerate(ch[1:]): put(guitar(m, BT * 2.5, 0.12), t0 + (k + 1) * BT, 0.3)
    elif kind == "B":
        put(bell(low, BAR * 1.1, 0.28), t0, 0.3)
        for k, ix in enumerate([1, 2, 3, 2, 1, 2, 3]): put(guitar(ch[ix], E * 3.5, 0.11), t0 + (k + 1) * E, 0.3)
    else:
        put(bell(low, BAR * (2.4 if last else 1.2), 0.32), t0, 0.3)
        for j, m in enumerate(ch[1:]): put(guitar(m, BAR * (2.4 if last else 1.0), 0.12), t0 + 0.12 * (j + 1), 0.3)
    t = t0
    for m, d in mel:                                                        # 가락 = 아코디언(성가 선창), B·끝은 3도 아래 둘째 목소리
        dd = (d * E + 4.0) if last else d * E + 0.06
        put(bayan(m, dd, 0.30, 0.55), t, -0.15); SCORE.append([round(t / BT, 3), round((t + d * E) / BT, 3), m])
        if kind in ("B", "end"): put(bayan(third_below(m), dd, 0.16, 0.5), t + 0.01, -0.15); SCORE.append([round(t / BT, 3), round((t + d * E) / BT, 3), third_below(m)])
        t += d * E
mix = np.stack([L, R], 1); rev = np.zeros_like(mix)
_b, _a = butter(2, 2200 / (SR / 2)); wet = lfilter(_b, _a, mix, axis=0); _r = np.random.default_rng(5)
for k_ in range(34):                                                        # 큰 성당처럼 길고 부드러운 울림
    dl = 0.025 + 1.8 * (k_ / 33) ** 1.7 + _r.uniform(-0.005, 0.005); g = 0.24 * np.exp(-3.0 * dl / 1.8)
    k = int(dl * SR); rev[k:, 0] += wet[:-k, 0] * g; k2 = int((dl + _r.uniform(0.001, 0.008)) * SR); rev[k2:, 1] += wet[:-k2, 1] * g
mix = mix + rev; mix[:int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))[:, None]; fo = int(4.0 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
mix /= np.abs(mix).max() / 0.88; wp = out[:-4] + ".wav"
with wave.open(wp, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
if out.endswith(".mp3"): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wp, "-b:a", "192k", out], check=True); os.remove(wp)
if "--코드기록" in a:
    json.dump({"빠르기": BPM, "박초": BT, "길이초": round(DUR, 3), "아르페지오_초당": round(1 / E, 3),
               "코드": [{"시작초": round(0.6 + b * BAR, 3), "코드": c} for b, (c, _, _) in enumerate(BARS)]},
              open(a[a.index("--코드기록") + 1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if "--악보기록" in a: json.dump(SCORE, open(a[a.index("--악보기록") + 1], "w", encoding="utf-8"))
print("→", out, f"({DUR:.1f}초, {BPM} BPM, {len(BARS)}마디)")
