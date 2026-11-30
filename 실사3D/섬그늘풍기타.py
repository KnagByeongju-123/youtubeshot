"""'섬그늘' 느낌의 기타 연주곡(새로 지은 곡) — 바닷가 섬마을 자장가 같은 6/8 다장조, 가락 기타 + 분산화음 반주 기타 + 아주 작은 파도 소리
   (사용자 2026-11-30 '섬그늘 느낌의 연주곡' — 「섬집아기」(이흥렬 작곡, 2050년까지 저작권)는 쓰지 않고 분위기만: 느린 6/8, 차분히 한 걸음씩 오르내리는 가락)
   가락 표기는 전통악기/아리랑.py 의 parse 와 같음(4. = 3칸, 4 = 2칸, 8 = 1칸, ~ 붙임줄). 마디 = 6칸
   사용: python 실사3D/섬그늘풍기타.py <결과.wav> [--칸 0.33] [--절 2] [--파도 0.12] [--가락쪽 오른쪽|왼쪽] [--코드기록 <폴더>]"""
import sys, os, json, importlib.util
import numpy as np, soundfile as sf
a = sys.argv[1:]; out = a[0]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
U = float(opt("--칸", "0.33")); VERSES = int(opt("--절", "2")); SR = 44100; BAR = 6 * U
HERE = os.path.dirname(os.path.abspath(__file__))
sp = importlib.util.spec_from_file_location("arirang", os.path.join(HERE, "..", "전통악기", "아리랑.py")); AR = importlib.util.module_from_spec(sp); sp.loader.exec_module(AR)
SCORE = """
e4. d8 e8 f8 | g4. e4. | f4 e8 d4 c8 | d4. ~ d4. |
e4. d8 e8 g8 | a4. g4. | f4 e8 d4 e8 | c4. ~ c4. |
a4. g8 a8 c8 | d4. c4. | a4 g8 e4 g8 | a4. ~ a4. |
g4. e8 g8 a8 | g4. e4. | d4 e8 f4 d8 | c4. ~ c4.
"""
MEL = AR.parse(SCORE, start=64)
assert abs(sum(d for _, d in MEL) - 16 * 6) < 1e-6, sum(d for _, d in MEL)
rng = np.random.default_rng(11)
def hz(n): return 440.0 * 2 ** ((n - 69) / 12)
def pluck(f, dur, amp=0.5, bright=0.5):
    n = int(SR * dur); N = max(2, int(SR / f)); buf = rng.uniform(-1, 1, N) * amp
    buf = np.convolve(buf, [bright, 1 - bright], "same"); o = np.empty(n); dec = 0.9965 - 0.0000015 * f
    for i in range(n):
        v = buf[i % N]; o[i] = v; buf[i % N] = dec * 0.5 * (v + buf[(i + 1) % N])
    return o * np.minimum(1, np.arange(n) / (0.003 * SR))
INTRO = 2
TOTAL = (INTRO + VERSES * 16 + 1) * BAR + 4.0
Lb = np.zeros(int(TOTAL * SR) + SR); Rb = np.zeros_like(Lb)          # Lb = 가락 기타, Rb = 반주 기타
def put(buf, t, sig):
    i = max(0, int(t * SR)); j = min(len(buf), i + len(sig)); buf[i:j] += sig[: j - i]
SCALE = [0, 2, 4, 5, 7, 9, 11]
def third_below(m):                                                    # 다장조 안에서 3도 아래
    pc = m % 12; k = min(range(7), key=lambda i: abs(SCALE[i] - pc)); k2 = (k - 2) % 7
    return m - ((pc - SCALE[k2]) % 12 or 12) if (pc - SCALE[k2]) % 12 else m - 12
bars_notes = {}
for v in range(VERSES):
    t = (INTRO + v * 16) * BAR
    for m, d in MEL:
        b = int((t / BAR) - INTRO - v * 16 + 1e-6)
        if m is not None:
            bars_notes.setdefault(b, []).extend([m % 12] * max(1, int(d)))
            lag = abs(rng.normal(0.012, 0.008))                         # 사람이 치듯 살짝 늦게
            put(Lb, t + lag, pluck(hz(m), min(d * U + 1.0, 3.6), 0.5, 0.3))
            if v == 1: put(Rb, t + lag + 0.02, pluck(hz(third_below(m)), min(d * U + 0.8, 3.0), 0.16, 0.25))   # 2절: 반주 기타가 3도 아래 화음을 살짝
        t += d * U
CH = {"C": [48, 52, 55, 60], "F": [41, 53, 57, 60], "G7": [43, 50, 53, 59], "Am": [45, 52, 57, 60], "Dm": [50, 53, 57, 62]}
PREF = {"C": 0.5, "G7": 0.3, "F": 0.25, "Am": 0.15, "Dm": 0.1}
chord_of = {b: max(CH, key=lambda c: sum(p in [x % 12 for x in CH[c]] for p in bars_notes.get(b, [])) + PREF[c]) for b in range(16)}
chord_of[7] = "C"; chord_of[15] = "C"; chord_of[3] = "G7"
LOG = [{"시작초": 0.0, "코드": "C"}, {"시작초": round(BAR, 3), "코드": "G7"}]
for v in range(VERSES):
    for b in range(16): LOG.append({"시작초": round((INTRO + v * 16 + b) * BAR, 3), "코드": chord_of[b]})
LOG.append({"시작초": round((INTRO + VERSES * 16) * BAR, 3), "코드": "C"})
for e in LOG:
    t0 = e["시작초"]; tones = CH[e["코드"]]; bass = tones[0]
    if t0 >= (INTRO + VERSES * 16) * BAR - 1e-6:                      # 끝: 두 기타가 천천히 C 화음을 흘려 내림
        for k, n in enumerate([bass] + tones[1:] + [tones[-1] + 4, tones[-1] + 7]):
            put(Rb, t0 + 0.06 * k, pluck(hz(n), 4.5, 0.3, 0.3)); put(Lb, t0 + 0.4 + 0.07 * k, pluck(hz(n + 12), 4.0, 0.18, 0.3))
        continue
    pat = [bass, tones[1], tones[2], tones[3], tones[2], tones[1]]     # 6/8 흔들리는 분산화음
    for k, n in enumerate(pat):
        put(Rb, t0 + k * U + 0.008 * rng.random(), pluck(hz(n), 2.0, 0.30 if k == 0 else (0.2 if k == 3 else 0.15), 0.28))
# 파도 소리 (아주 작게): 낮게 거른 잡음을 6~9초 주기로 밀려왔다 빠지게
n_ = len(Lb); wn = rng.normal(0, 1, (n_, 2))
for _ in range(3): wn = (wn + np.roll(wn, 1, 0) + np.roll(wn, 2, 0)) / 3        # 거칠게 저역 통과
tt = np.arange(n_) / SR; env = np.zeros(n_)
t_ = 0.0
while t_ < TOTAL:
    per = rng.uniform(6.0, 9.0); m_ = (tt >= t_) & (tt < t_ + per); x = (tt[m_] - t_) / per
    env[m_] = np.sin(np.pi * np.clip(x / 0.45, 0, 1)) ** 2 * (x < 0.45) + np.exp(-(x - 0.45) * 5) * (x >= 0.45) * 0.6; t_ += per
WAVE = float(opt("--파도", "0.12"))
def room(x):
    body = np.zeros(int(0.03 * SR)); body[0] = 1; body[int(0.007 * SR)] = 0.25; body[int(0.013 * SR)] = 0.12
    x = np.convolve(x, body)[: len(x)]; r = np.zeros_like(x)
    for d, g in ((0.031, 0.25), (0.047, 0.2), (0.071, 0.15), (0.113, 0.12), (0.173, 0.09), (0.26, 0.07), (0.37, 0.05), (0.52, 0.035)):
        k = int(d * SR); r[k:] += x[:-k] * g
    return x + r
Lb, Rb = room(Lb), room(Rb)
if opt("--가락쪽", "오른쪽") == "오른쪽": left, right = 0.32 * Lb + 0.72 * Rb, 0.72 * Lb + 0.32 * Rb
else: left, right = 0.72 * Lb + 0.32 * Rb, 0.32 * Lb + 0.72 * Rb
mix = np.stack([left, right], 1); mix = mix / np.abs(mix).max() * 0.8
mix = mix + wn / np.abs(wn).max() * env[:, None] * WAVE
mix = mix[: int(TOTAL * SR)]; mix = mix / np.abs(mix).max() * 0.85
fi = int(1.5 * SR); mix[:fi] *= np.linspace(0, 1, fi)[:, None] ** 0.5; fo = int(3.0 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
sf.write(out, mix, SR); print("길이", round(len(mix) / SR, 1), "초 →", out, "| 코드:", " ".join(chord_of[b] for b in range(16)))
if "--코드기록" in a:
    d_ = opt("--코드기록", "."); os.makedirs(d_, exist_ok=True)
    base = {"빠르기": round(60 / (3 * U), 1), "박초": round(3 * U, 4), "길이초": round(len(mix) / SR, 3), "코드": LOG}
    json.dump(dict(base, 아르페지오_초당=round(1 / U, 3)), open(os.path.join(d_, "섬그늘_반주.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(dict(base, 아르페지오_초당=round(0.6 / U, 3)), open(os.path.join(d_, "섬그늘_가락.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
