"""구슬픈 한이 느껴지는 남도풍 민요 — 기타 듀엣(새로 지은 곡) (사용자 2026-11-30 '남도풍 민요 연주곡' → '듀엣 기타 연주곡이어야 해')
가락은 전통악기/남도한.py 의 JANGDAN(육자배기토리: 낮은 미는 떨고, 라는 곧게, 높은 도는 시로 꺾어 내림, 올라가는 음은 밀어 올림)을
가락 기타가 줄을 밀고·떨어 냄(음마다 높낮이 곡선을 그려 카플러스-스트롱 줄 소리를 시간으로 늘이고 줄임). 반주 기타는 중모리(12박) 반 장단마다 코드(Am·Dm·E7·F·C)를 천천히 뜯음.
사용: python 실사3D/남도한기타듀엣.py <결과.wav> [--박 0.55] [--가락쪽 오른쪽|왼쪽] [--장구 0] [--코드기록 <폴더>]  (scipy 필요)"""
import sys, os, json, importlib.util
import numpy as np, soundfile as sf
from scipy.signal import lfilter
a = sys.argv[1:]; out = a[0]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
BEAT = float(opt("--박", "0.55")); SR = 44100; BAR = 12 * BEAT
HERE = os.path.dirname(os.path.abspath(__file__)); TR = os.path.join(HERE, "..", "전통악기"); sys.path.insert(0, TR)
sp = importlib.util.spec_from_file_location("namdo", os.path.join(TR, "남도한.py")); ND = importlib.util.module_from_spec(sp); sp.loader.exec_module(ND)
rng = np.random.default_rng(9)
def hz(n): return 440.0 * 2 ** ((n - 69) / 12)
def ks(f, dur, bright=0.35, damp=0.997):
    n = int(dur * SR); N = max(2, int(SR / f)); exc = np.zeros(n); b = rng.uniform(-1, 1, N); k = max(1, int(round((1 - bright) * 6)))
    exc[:N] = np.convolve(b, np.ones(k) / k, "same"); aa = np.zeros(N + 2); aa[0], aa[N], aa[N + 1] = 1, -0.5 * damp, -0.5 * damp
    y = lfilter([1.0], aa, exc); return y / (np.abs(y).max() + 1e-9)
def guitar(m, dur, role="plain", amp=0.6):
    """줄을 밀고(push)·떨고(shake)·꺾어 내리는(fall) 기타 한 음: 높낮이 곡선 → 시간 늘이기로 줄 소리에 입힘"""
    n = int(dur * SR); t = np.arange(n) / SR; u = t / dur; s = np.zeros(n)
    if role == "shake":   # 떠는 음: 넓고 느긋한 떨림(반음의 0.45), 음의 25% 뒤부터 점점 깊게
        s += 0.45 * np.clip((u - 0.25) / 0.4, 0, 1) * np.sin(2 * np.pi * 5.2 * t * (1 - 0.1 * u))
    elif role == "fall":  # 꺾는 음: 60% 지점부터 한 반음 아래로 미끄러져 내림
        s += -1.0 * np.clip((u - 0.6) / 0.3, 0, 1) ** 1.5 + 0.12 * np.sin(2 * np.pi * 5 * t) * (u < 0.6)
    elif role == "push":  # 밀어 올림: 한 반음 아래에서 시작해 0.15초에 제 음으로
        s += -1.0 * np.exp(-t / 0.08)
    else:
        s += 0.06 * np.sin(2 * np.pi * 5 * t) * np.clip((u - 0.4) / 0.4, 0, 1)
    ratio = 2 ** (s / 12); src = ks(hz(m) * 2 ** (np.min(s) / 12) if np.min(s) < 0 else hz(m), dur * 1.1)
    if np.min(s) < 0: ratio = ratio / 2 ** (np.min(s) / 12)          # 낮게 튕긴 줄을 위로 밀어 올리는 셈
    pos = np.cumsum(ratio); pos = pos[0] * 0 + pos - pos[0]; pos = np.clip(pos, 0, len(src) - 1)
    y = np.interp(pos, np.arange(len(src)), src)
    env = np.minimum(1, t / 0.003) * np.exp(-t / max(1.6, dur)) ** 0.6 * np.clip((dur - t) / 0.08, 0, 1)
    return y * env * amp
INTRO = 1; JD = ND.JANGDAN; NB = len(JD)
TOTAL = (INTRO + NB) * BAR + 5.0
Lb = np.zeros(int(TOTAL * SR) + SR); Rb = np.zeros_like(Lb)      # Lb = 가락 기타, Rb = 반주 기타
def put(buf, t, sig):
    i = max(0, int(t * SR)); j = min(len(buf), i + len(sig)); buf[i:j] += sig[: j - i]
UP = 12; halves = {}                                               # 한 옥타브 올려 또렷하게
t = INTRO * BAR
for bi, jd in enumerate(JD):
    for m, d, role in jd:
        if m is not None:
            h = int((t - INTRO * BAR) // (BAR / 2)); halves.setdefault(h, []).extend([m % 12] * d)
            put(Lb, t + abs(rng.normal(0.01, 0.006)), guitar(m + UP, d * BEAT + (0.5 if role == "shake" else 0.2), role, 0.62))
        t += d * BEAT
CH = {"Am": [45, 52, 57, 60, 64], "Dm": [50, 57, 62, 65], "E7": [40, 52, 56, 59, 62], "F": [41, 53, 57, 60], "C": [48, 55, 60, 64]}
PREF = {"Am": 0.6, "Dm": 0.3, "E7": 0.25, "F": 0.15, "C": 0.05}
LOG = [{"시작초": 0.0, "코드": "Am"}, {"시작초": round(BAR / 2, 3), "코드": "E7"}]
PROG = ["Am", "E7", "Am", "F", "Am", "Dm", "E7", "Am", "Am", "F", "Dm", "E7", "F", "Dm", "E7", "Am"]   # 반 장단마다 (가락에 맞춰 손으로 정함 — 자동으로 고르면 거의 Am 하나였음)
for h in range(NB * 2):
    if len(PROG) == NB * 2: best = PROG[h]
    else:
        pcs = halves.get(h, []); best = max(CH, key=lambda c: sum(p in [x % 12 for x in CH[c]] for p in pcs) + PREF[c])
        if h == NB * 2 - 1: best = "Am"
        if h == NB * 2 - 2: best = "E7"
    LOG.append({"시작초": round((INTRO * BAR + h * BAR / 2), 3), "코드": best})
END = (INTRO + NB) * BAR
for e in LOG:                                                       # 반 장단(6박) = 박마다 한 음: 베이스 · 5도 · 근음 위 · 3도 · 5도 · 근음 위
    tones = CH[e["코드"]]; bass = tones[0]; t0 = e["시작초"]
    pat = [bass, tones[1], tones[2], tones[3] if len(tones) > 3 else tones[2], tones[2], tones[1]]
    for k, n in enumerate(pat):
        put(Rb, t0 + k * BEAT + 0.006 * rng.random(), guitar(n, 2.2, "plain", 0.32 if k == 0 else 0.2))
for k, n in enumerate([45, 52, 57, 60, 64]):                       # 끝: 반주 기타가 Am 을 천천히 흘림, 가락 기타가 낮은 미를 떨며 맺음
    put(Rb, END + 0.09 * k, guitar(n, 4.5, "plain", 0.28))
put(Lb, END + 0.3, guitar(52 + UP, 4.5, "shake", 0.5))
if float(opt("--장구", "0")) > 0:                                  # 장구를 아주 작게 받칠 때만
    import 공통 as K
    jg = K.janggu_rhythm("중모리", INTRO + NB, rng, end=True, unit=BEAT)[:, 0]; Rb[: len(jg)] += jg[: len(Rb)] / (np.abs(jg).max() + 1e-6) * float(opt("--장구", "0"))
def room(x):
    body = np.zeros(int(0.03 * SR)); body[0] = 1; body[int(0.007 * SR)] = 0.25; body[int(0.013 * SR)] = 0.12
    x = np.convolve(x, body)[: len(x)]; r = np.zeros_like(x)
    for d, g in ((0.031, 0.25), (0.047, 0.2), (0.071, 0.16), (0.113, 0.13), (0.173, 0.1), (0.26, 0.08), (0.37, 0.06), (0.52, 0.045), (0.7, 0.03)):
        k = int(d * SR); r[k:] += x[:-k] * g
    return x + r
Lb, Rb = room(Lb), room(Rb)
if opt("--가락쪽", "오른쪽") == "오른쪽": left, right = 0.32 * Lb + 0.72 * Rb, 0.72 * Lb + 0.32 * Rb
else: left, right = 0.72 * Lb + 0.32 * Rb, 0.32 * Lb + 0.72 * Rb
mix = np.stack([left, right], 1)[: int(TOTAL * SR)]; mix = mix / np.abs(mix).max() * 0.85
fo = int(3 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
sf.write(out, mix, SR); print("길이", round(len(mix) / SR, 1), "초 →", out, "| 코드:", " ".join(e["코드"] for e in LOG[2:]))
if "--코드기록" in a:
    d_ = opt("--코드기록", "."); os.makedirs(d_, exist_ok=True)
    base = {"빠르기": round(60 / BEAT, 1), "박초": BEAT, "길이초": round(len(mix) / SR, 3), "코드": LOG}
    json.dump(dict(base, 아르페지오_초당=round(1 / BEAT, 3)), open(os.path.join(d_, "남도_반주.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(dict(base, 아르페지오_초당=round(0.7 / BEAT, 3)), open(os.path.join(d_, "남도_가락.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
