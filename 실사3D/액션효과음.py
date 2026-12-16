# 액션 효과음 — 녹음 없이 계산으로 만듦(저작권 걱정 없음) (사용자 2026-12-16 '좀비 여러 마리 … 효과음도 있으면 좋은데')
#   .supertonic_venv/bin/python -X utf8 실사3D/액션효과음.py <결과.wav> --길이 15 --사건 "신음:1.0:1.6,휙:5.29,주먹:5.29,쿵:5.8,..."
#   사건 = 종류:초[:길이]  (휙 은 그 초에 끝나도록 앞에서 시작 — 맞는 순간을 그대로 적으면 됨)
#   종류: 휙(바람 가르는 소리) 주먹(주먹 맞음) 발차기(발 맞음, 더 묵직) 쿵(몸이 땅에 떨어짐) 착지(발로 내려섬) 신음(좀비 그르렁, 길이) 비명(맞고 내는 짧은 그르렁)
#   + 바닥에 옅은 바람 소리. 좌우 위치는 사건 뒤에 @-0.5(왼쪽)~0.5(오른쪽) 를 붙이면 됨 (예: 신음:2.0:1.5@-0.4)
import sys, math, wave
import numpy as np

SR = 48000
a = sys.argv[1:]
OUT = a[0]
DUR = float(a[a.index("--길이") + 1]) if "--길이" in a else 10.0
EV = [e for e in (a[a.index("--사건") + 1].split(",") if "--사건" in a else []) if e.strip()]
rng = np.random.default_rng(7)
N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)


def env(n, att, rel):
    t = np.arange(n) / SR
    return np.minimum(1.0, t / max(att, 1e-4)) * np.exp(-t / max(rel, 1e-4))


def bandpass(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))


def lowpass(x, hi):
    return bandpass(x, 0, hi)


def put(sig, t0, pan=0.0, gain=1.0):
    i = int(t0 * SR)
    if i >= N: return
    if i < 0: sig = sig[-i:]; i = 0
    sig = sig[:N - i] * gain
    gl = math.cos((pan + 1) * math.pi / 4); gr = math.sin((pan + 1) * math.pi / 4)
    L[i:i + len(sig)] += sig * gl * 1.41; R[i:i + len(sig)] += sig * gr * 1.41


def whoosh(d=0.32):
    n = int(d * SR); x = rng.standard_normal(n)
    # 가운데가 높아지는 띠 소리: 짧은 조각마다 다른 높이로 거름
    out = np.zeros(n); seg = 1024
    for k in range(0, n, seg // 2):
        u = k / n; c = 400 + 2600 * math.sin(math.pi * u) ** 2
        w = np.hanning(seg); piece = x[k:k + seg]
        if len(piece) < seg: break
        out[k:k + seg] += bandpass(piece * w, c * 0.6, c * 1.5)
    e = np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5
    return out / (np.abs(out).max() + 1e-9) * e * 0.55


def impact(heavy=False):
    n = int(0.45 * SR); t = np.arange(n) / SR
    f0 = 95 if heavy else 120
    thump = np.sin(2 * np.pi * (f0 * t - 30 * t * t)) * env(n, 0.002, 0.09 if heavy else 0.06)
    crack = bandpass(rng.standard_normal(n), 1800, 7000) * env(n, 0.0005, 0.012)
    smack = bandpass(rng.standard_normal(n), 300, 1500) * env(n, 0.001, 0.035)
    s = thump * 1.0 + crack * 0.5 + smack * 0.6
    if heavy: s += lowpass(rng.standard_normal(n), 180) * env(n, 0.003, 0.15) * 2.0
    return s / (np.abs(s).max() + 1e-9) * (0.95 if heavy else 0.8)


def body_fall():
    n = int(0.9 * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * (62 * t)) * env(n, 0.004, 0.18) * 1.0
    s += lowpass(rng.standard_normal(n), 400) * env(n, 0.003, 0.12) * 2.5
    s += bandpass(rng.standard_normal(n), 500, 3000) * env(n, 0.002, 0.05) * 0.3     # 옷·흙 스침
    k = int(0.11 * SR); s2 = np.zeros(n); s2[k:] = s[:n - k] * 0.35                    # 한 번 더 튕김
    s = s + s2
    return s / (np.abs(s).max() + 1e-9) * 0.9


def landing():
    n = int(0.3 * SR)
    s = lowpass(rng.standard_normal(n), 300) * env(n, 0.002, 0.05) + bandpass(rng.standard_normal(n), 800, 4000) * env(n, 0.001, 0.02) * 0.2
    return s / (np.abs(s).max() + 1e-9) * 0.45


def groan(d=1.5, pitch=85.0, hurt=False):
    n = int(d * SR); t = np.arange(n) / SR
    # 떨리는 낮은 소리(목 울림) + 거친 숨소리, 모음처럼 울리는 두 띠(입 모양)
    jit = np.cumsum(rng.standard_normal(n)) / SR * 6.0
    f = pitch * (1 + 0.08 * np.sin(2 * np.pi * 5.5 * t) + 0.04 * np.sin(2 * np.pi * 1.3 * t)) * (1 + (0.25 if hurt else 0.0) * np.exp(-t / 0.15)) + jit
    ph = np.cumsum(f) / SR * 2 * np.pi
    src = sum(np.sin(k * ph) / k for k in range(1, 30))                                  # 톱니 같은 목소리 바탕
    src *= 1 + 0.6 * np.abs(np.sin(2 * np.pi * 17 * t + rng.random()))                   # 그르렁(목 떨림)
    breath = rng.standard_normal(n) * 0.35
    x = src + breath
    v = bandpass(x, 250, 900) * 1.0 + bandpass(x, 900, 1600) * 0.5 + bandpass(x, 60, 250) * 0.8
    e = np.minimum(1, t / 0.12) * np.minimum(1, (d - t) / 0.35) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.9 * t))
    v = v * np.clip(e, 0, 1)
    return v / (np.abs(v).max() + 1e-9) * (0.6 if hurt else 0.42)


for e in EV:
    pan = 0.0
    if "@" in e: e, p = e.split("@"); pan = float(p)
    k = e.split(":"); kind = k[0]; t0 = float(k[1]); d = float(k[2]) if len(k) > 2 else None
    if kind == "휙": s = whoosh(d or 0.32); put(s, t0 - len(s) / SR * 0.85, pan)
    elif kind == "주먹": put(impact(False), t0, pan)
    elif kind == "발차기": put(impact(True), t0, pan)
    elif kind == "쿵": put(body_fall(), t0, pan)
    elif kind == "착지": put(landing(), t0, pan)
    elif kind == "신음": put(groan(d or 1.5, 75 + 30 * rng.random()), t0, pan)
    elif kind == "비명": put(groan(d or 0.7, 110 + 20 * rng.random(), hurt=True), t0, pan)
    else: print("모르는 사건:", kind)

# 바닥 바람(아주 옅게, 천천히 커졌다 작아짐)
wind = lowpass(rng.standard_normal(N), 500) * (0.5 + 0.5 * np.sin(2 * np.pi * np.arange(N) / SR / 6.0) ** 2) * 0.05
L += wind; R += lowpass(rng.standard_normal(N), 500) * 0.04 + wind * 0.3
pk = max(np.abs(L).max(), np.abs(R).max(), 1e-9)
L, R = L / pk * 0.89, R / pk * 0.89
st = (np.stack([L, R], 1) * 32767).astype(np.int16)
with wave.open(OUT, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
print(f"효과음: {OUT} ({DUR}초, 사건 {len(EV)}개)")
