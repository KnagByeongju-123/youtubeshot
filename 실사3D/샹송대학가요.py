"""샹송 느낌의 대학가요풍 기타 연주곡 (직접 지은 오리지널, 사용자 2026-12-01 '샹송 느낌의 대학가요풍')
   통기타 한 대(손가락 연주): 3/4 왈츠, 가단조(Am), 104 BPM — 샹송의 쓸쓸한 왈츠 + 7080 통기타 노래의 소박한 가락
   반주: A 부분은 베이스-화음 음을 하나씩 뜯는 아르페지오, B 부분은 쿵-짝-짝(베이스 + 화음 꼬집기)
   가락: 기타 높은 줄로(긴 음은 비브라토), 셋째·다섯째 판은 꾸밈음을 넣거나 한 옥타브 위로
   짜임: 전주 2 → A 8 → B 8 → A' 8 → B 8 → A''(높게) 8 → 맺음 3 (45마디 ≈ 78초)
   화음: A = Am Dm G7 C | F Dm E7 Am,  B = F G7 C Am | Dm G7 C E7  (기타샷.py 손 모양 표에 있는 화음만)
   사용: python 실사3D/샹송대학가요.py <결과.mp3> [--박자 104] [--코드기록 <json>](기타샷.py --코드표 용)"""
import sys, os, subprocess, wave, json
import numpy as np
from scipy.signal import lfilter
a = sys.argv[1:]; out = a[0]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
BPM = opt("--박자", 104); BT = 60 / BPM; E = BT / 2; BAR = 3 * BT; SR = 44100; rng = np.random.default_rng(1201)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def env(t, dur, att, rel):
    return (0.5 - 0.5 * np.cos(np.pi * np.clip(t / att, 0, 1))) * (0.5 - 0.5 * np.cos(np.pi * np.clip((dur - t) / rel, 0, 1)))
def ks(f, dur, bright=0.5, damp=0.996):
    n = int(dur * SR); N = max(2, int(SR / f)); exc = np.zeros(n); b = rng.uniform(-1, 1, N); k = max(1, int(round((1 - bright) * 6)))
    exc[:N] = np.convolve(b, np.ones(k) / k, "same")
    if f < 330:                                                           # 낮은 음: 튕김 소음을 부드럽게 걸러 '틱틱' 소리 없앰 (사용자 2026-12-01 '저음 전주 때 부딪히는 틱틱 소리')
        pole = 0.55 + 0.35 * (1 - f / 330); exc[:N] = lfilter([1 - pole], [1, -pole], lfilter([1 - pole], [1, -pole], exc[:N])); exc[:N] /= np.abs(exc[:N]).max() + 1e-9
    aa = np.zeros(N + 2); aa[0], aa[N], aa[N + 1] = 1, -0.5 * damp, -0.5 * damp
    y = lfilter([1.0], aa, exc); return y / (np.abs(y).max() + 1e-9)
def guitar(m, dur, vol, bright=0.45, vib=0.0, damp=0.996):
    y = ks(hz(m), dur + 0.05, bright, damp); t = np.arange(len(y)) / SR
    if vib:                                                                # 긴 음: 0.3초 뒤부터 천천히 떨림 (샹송 기타의 손가락 비브라토)
        r = 2 ** (vib * np.clip((t - 0.3) / 0.4, 0, 1) * np.sin(2 * np.pi * 5.0 * t) / 12); pos = np.clip(np.cumsum(r) - r[0], 0, len(y) - 1); y = np.interp(pos, np.arange(len(y)), y)
    return y * env(t, dur + 0.05, 0.014 if m < 57 else 0.005, 0.09) * vol
CH = {"Am": [45, 52, 57, 60, 64], "Dm": [38, 50, 57, 62, 65], "G7": [43, 50, 55, 59, 65], "C": [48, 55, 60, 64, 67],
      "F": [41, 48, 53, 57, 60], "E7": [40, 47, 52, 56, 62]}
# 가락: (음, 길이: 8분음표 단위, 한 마디 = 6)
A_ = [("Am", [(76, 4), (74, 1), (72, 1)]), ("Dm", [(74, 2), (77, 2), (76, 2)]), ("G7", [(74, 4), (72, 1), (71, 1)]), ("C", [(72, 6)]),
      ("F", [(69, 2), (72, 2), (77, 2)]), ("Dm", [(76, 3), (74, 1), (72, 2)]), ("E7", [(71, 2), (68, 2), (71, 2)]), ("Am", [(69, 6)])]
B_ = [("F", [(72, 2), (77, 2), (81, 2)]), ("G7", [(79, 4), (77, 2)]), ("C", [(76, 2), (79, 2), (84, 2)]), ("Am", [(81, 6)]),
      ("Dm", [(77, 2), (81, 2), (79, 2)]), ("G7", [(77, 2), (74, 2), (71, 2)]), ("C", [(72, 4), (76, 2)]), ("E7", [(74, 2), (71, 2), (68, 2)])]
def orn(bars):                                                             # A': 긴 음 앞에 꾸밈음(위 이웃음에서 내려옴), 마디 끝 지나가는 음
    r = []
    for c, mel in bars:
        m2 = []
        for m, d in mel:
            if d >= 4: m2 += [(m + 2, 1), (m, d - 1)]
            else: m2.append((m, d))
        r.append((c, m2))
    return r
up = lambda bars: [(c, [(m + 12, d) for m, d in mel]) for c, mel in bars]
INTRO = [("Am", []), ("E7", [])]; OUT = [("Dm", [(77, 2), (76, 2), (74, 2)]), ("E7", [(71, 3), (68, 3)]), ("Am", [(69, 6)])]
SONG = ([(c, m, "arp") for c, m in INTRO] + [(c, m, "arp") for c, m in A_] + [(c, m, "waltz") for c, m in B_] + [(c, m, "arp") for c, m in orn(A_)]
        + [(c, m, "waltz") for c, m in B_] + [(c, m, "arp") for c, m in up(A_)] + [(c, m, "end") for c, m in OUT])
DUR = len(SONG) * BAR + 4.0; N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
def put(sig, t, pan=0.0):
    i = int(t * SR)
    if i >= N: return
    n = min(len(sig), N - i); L[i:i + n] += sig[:n] * (1 - pan); R[i:i + n] += sig[:n] * (1 + pan)
ARP = [0, 2, 3, 4, 3, 2]                                                    # 8분음표마다 뜯는 줄: 베이스-3도-위-맨위-위-3도
for b, (cn, mel, kind) in enumerate(SONG):
    t0 = b * BAR; ch = CH[cn]; last = b == len(SONG) - 1; hum = lambda: 0.006 * rng.random()
    if last:                                                                # 마지막 화음: 아래에서 위로 천천히 훑어 길게 울림
        for j, m in enumerate(ch): put(guitar(m, 4.5, 0.20 if j else 0.30, 0.45), t0 + j * 0.06, -0.2)
    elif kind in ("arp", "end"):
        for k, ix in enumerate(ARP): put(guitar(ch[min(ix, len(ch) - 1)], E * 2.6, 0.30 if k == 0 else 0.16, 0.42), t0 + k * E + hum(), -0.2)
    else:                                                                   # 쿵-짝-짝: 1박 베이스, 2·3박 위 세 줄 꼬집기 (짧게 끊음)
        put(guitar(ch[0], BT * 2.8, 0.32, 0.40), t0 + hum(), -0.2)
        for bt in (1, 2):
            for j, m in enumerate(ch[-3:]): put(guitar(m, BT * 0.7, 0.12, 0.5, damp=0.99), t0 + bt * BT + j * 0.008 + hum(), -0.15)
    t = t0
    for m, d in mel:                                                        # 가락: 높은 줄, 조금 밝게, 긴 음은 비브라토
        dd = (d * E + 3.0) if last else d * E + 0.05
        put(guitar(m, dd, 0.40, 0.62, vib=0.22 if d >= 3 else 0.0), t + 0.004, 0.15); t += d * E
mix = np.stack([L, R], 1); rev = np.zeros_like(mix)
# 울림: 또렷한 메아리 몇 개를 겹치면 튕기는 순간이 '틱틱' 되풀이되어 들렸음 (2026-12-01) → 울림에 보낼 소리는 높은 소리를 걸러(부드럽게) 촘촘하고 고르지 않은 메아리 여러 개로
from scipy.signal import butter as _bt
_b, _a = _bt(2, 2500 / (SR / 2)); wet = lfilter(_b, _a, mix, axis=0); _r = np.random.default_rng(7)
RV = 1.2 if "찬송" in __file__ else 0.6
for k_ in range(28):
    dl = 0.02 + (RV - 0.02) * (k_ / 27) ** 1.6 + _r.uniform(-0.004, 0.004); g = 0.22 * np.exp(-3.2 * dl / RV)
    k = int(dl * SR); rev[k:, 0] += wet[:-k, 0] * g; k2 = int((dl + _r.uniform(0.001, 0.006)) * SR); rev[k2:, 1] += wet[:-k2, 1] * g
mix = mix + rev; mix[:int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))[:, None]; fo = int(3.0 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
mix /= np.abs(mix).max() / 0.88; wp = out[:-4] + ".wav"
with wave.open(wp, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
if out.endswith(".mp3"): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wp, "-b:a", "192k", out], check=True); os.remove(wp)
if "--코드기록" in a:
    json.dump({"빠르기": BPM, "박초": BT, "길이초": round(DUR, 3), "아르페지오_초당": round(1 / E, 3),
               "코드": [{"시작초": round(b * BAR, 3), "코드": c} for b, (c, _, _) in enumerate(SONG)]},
              open(a[a.index("--코드기록") + 1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("→", out, f"({DUR:.1f}초, {BPM:.0f} BPM, {len(SONG)}마디)")
