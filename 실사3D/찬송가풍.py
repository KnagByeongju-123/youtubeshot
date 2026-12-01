"""찬송가 느낌의 기타 연주곡 (둘째 판: 새 가락 + 2절 알토 화성, 마디·화음·길이는 첫 판과 같아 찍은 영상에 그대로 입힘)
    (직접 지은 오리지널, 사용자 2026-12-01 '찬송가 같은 느낌의 연주곡, 스테인드글라스 성당에서 연주')
   통기타 한 대(손가락 연주): 4/4, 다장조(C), 80 BPM — 느리고 경건한 4성부 찬송가처럼 한 음 한 음 또박또박, 마지막은 '아멘' 마침(F→C)
   짜임: 전주 2 → 1절(아르페지오 반주 + 가락) 16 → 2절(화음을 천천히 굴려 치는 합창 느낌 + 가락) 8 → 아멘 2 (28마디 ≈ 84초)
   화음: C G7 Am G7 | C F G7 C, F C Dm G7 | Am F G7 C  (기타샷.py 손 모양 표에 있는 화음만)
   사용: python 실사3D/찬송가풍.py <결과.mp3> [--박자 80] [--코드기록 <json>](기타샷.py --코드표 용)"""
import sys, os, subprocess, wave, json
import numpy as np
from scipy.signal import lfilter
a = sys.argv[1:]; out = a[0]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
BPM = opt("--박자", 80); BT = 60 / BPM; E = BT / 2; BAR = 4 * BT; SR = 44100; rng = np.random.default_rng(1225)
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
def guitar(m, dur, vol, bright=0.45, vib=0.0, damp=0.997):
    y = ks(hz(m), dur + 0.05, bright, damp); t = np.arange(len(y)) / SR
    if vib:
        r = 2 ** (vib * np.clip((t - 0.35) / 0.5, 0, 1) * np.sin(2 * np.pi * 4.6 * t) / 12); pos = np.clip(np.cumsum(r) - r[0], 0, len(y) - 1); y = np.interp(pos, np.arange(len(y)), y)
    return y * env(t, dur + 0.05, 0.014 if m < 57 else 0.005, 0.12) * vol
CH = {"C": [48, 55, 60, 64, 67], "F": [41, 48, 53, 57, 60], "G7": [43, 50, 55, 59, 65], "Am": [45, 52, 57, 60, 64],
      "Dm": [38, 50, 57, 62, 65], "E7": [40, 47, 52, 56, 62]}
# 가락: (음, 길이: 8분음표 단위, 한 마디 = 8) — 찬송가처럼 4분·2분음표 위주, 차례로 오르내림
# 둘째 판 (사용자 2026-12-01 '찬송가를 다시 만들어줘, 영상은 쓸 수 있게'): 이미 찍은 영상의 왼손 코드와 맞도록 마디 수·빠르기·마디별 화음은 그대로, 가락만 새로 —
#   도약 뒤 차례로 내려오는 찬송가다운 노래 가락, 2절(합창)엔 가락 아래 3도 화성(알토)을 함께. --가락 1 = 첫 판
if opt("--가락", 3) == 1:
    A_ = [("C", [(76, 4), (76, 2), (77, 2)]), ("G7", [(79, 4), (77, 2), (76, 2)]), ("Am", [(76, 4), (74, 2), (72, 2)]), ("G7", [(74, 8)]),
          ("C", [(76, 4), (76, 2), (77, 2)]), ("F", [(81, 4), (79, 2), (77, 2)]), ("G7", [(76, 4), (74, 4)]), ("C", [(72, 8)])]
    B_ = [("F", [(77, 4), (77, 2), (79, 2)]), ("C", [(79, 4), (76, 4)]), ("Dm", [(77, 4), (74, 2), (77, 2)]), ("G7", [(79, 8)]),
          ("Am", [(81, 4), (79, 2), (76, 2)]), ("F", [(77, 4), (76, 2), (74, 2)]), ("G7", [(74, 4), (71, 4)]), ("C", [(72, 8)])]
elif opt("--가락", 3) == 3:
    # 셋째 판 (사용자 2026-12-01 '축복이 있는 느낌의 중독성 있는 멜로디로'): 짧은 꾸밈 가락(솔-솔라-솔-미)을 한 음씩 내려 되풀이(귀에 붙음),
    #   되풀이 끝에 높은 도로 뛰어오르는 밝은 '축복' 느낌, 후렴은 더 높고 기쁘게, 마지막 아멘은 높은 도로 맺음
    A_ = [("C", [(79, 2), (79, 1), (81, 1), (79, 2), (76, 2)]), ("G7", [(77, 2), (77, 1), (79, 1), (77, 2), (74, 2)]), ("Am", [(76, 2), (76, 1), (77, 1), (76, 2), (72, 2)]), ("G7", [(74, 2), (79, 2), (79, 4)]),
          ("C", [(79, 2), (79, 1), (81, 1), (79, 2), (84, 2)]), ("F", [(81, 2), (81, 1), (84, 1), (81, 2), (77, 2)]), ("G7", [(79, 2), (77, 2), (74, 2), (76, 1), (77, 1)]), ("C", [(76, 4), (72, 4)])]
    B_ = [("F", [(81, 3), (81, 1), (84, 2), (81, 2)]), ("C", [(79, 3), (76, 1), (79, 4)]), ("Dm", [(77, 3), (77, 1), (81, 2), (77, 2)]), ("G7", [(79, 4), (83, 2), (86, 2)]),
          ("Am", [(84, 3), (84, 1), (83, 2), (81, 2)]), ("F", [(81, 3), (81, 1), (84, 2), (81, 2)]), ("G7", [(79, 2), (77, 2), (74, 2), (83, 2)]), ("C", [(84, 8)])]
else:
    A_ = [("C", [(72, 2), (76, 2), (79, 3), (77, 1)]), ("G7", [(77, 2), (74, 2), (71, 4)]), ("Am", [(72, 2), (76, 2), (81, 3), (79, 1)]), ("G7", [(79, 6), (77, 2)]),
          ("C", [(76, 2), (79, 2), (84, 3), (83, 1)]), ("F", [(81, 2), (77, 2), (81, 2), (79, 2)]), ("G7", [(77, 2), (76, 2), (74, 4)]), ("C", [(72, 8)])]
    B_ = [("F", [(77, 3), (76, 1), (77, 2), (81, 2)]), ("C", [(79, 4), (76, 4)]), ("Dm", [(77, 2), (74, 2), (77, 2), (81, 2)]), ("G7", [(79, 8)]),
          ("Am", [(81, 2), (84, 2), (83, 2), (81, 2)]), ("F", [(81, 2), (79, 2), (77, 2), (76, 2)]), ("G7", [(74, 4), (79, 4)]), ("C", [(76, 8)])]
SCALE = [0, 2, 4, 5, 7, 9, 11]
def third_below(m):                                                         # 다장조 음계에서 3도 아래 (알토)
    pc = m % 12; o = m - pc; i_ = max(k_ for k_, v_ in enumerate(SCALE) if v_ <= pc); j_ = i_ - 2
    return o + SCALE[j_] if j_ >= 0 else o - 12 + SCALE[j_ + 7]
INTRO = [("C", []), ("G7", [(79, 2), (79, 1), (81, 1), (79, 4)] if opt("--가락", 3) == 3 else [])]; AMEN = [("F", [(77, 4), (81, 4)]), ("C", [(84, 8)])] if opt("--가락", 3) == 3 else [("F", [(77, 4), (76, 4)]), ("C", [(76, 8)])] if opt("--가락", 3) != 1 else [("F", [(77, 8)]), ("C", [(76, 8)])]
SONG = ([(c, m, "arp") for c, m in INTRO] + [(c, m, "arp") for c, m in A_] + [(c, m, "arp") for c, m in B_]
        + [(c, m, "hymn") for c, m in A_] + [(c, m, "end") for c, m in AMEN])
DUR = len(SONG) * BAR + 5.0; N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
def put(sig, t, pan=0.0):
    i = int(t * SR)
    if i >= N: return
    n = min(len(sig), N - i); L[i:i + n] += sig[:n] * (1 - pan); R[i:i + n] += sig[:n] * (1 + pan)
ARP = [0, 2, 3, 4, 1, 2, 3, 4]                                              # 8분음표마다: 베이스-3도-위-맨위, 5도 베이스-3도-위-맨위
for b, (cn, mel, kind) in enumerate(SONG):
    t0 = b * BAR; ch = CH[cn]; last = b == len(SONG) - 1; hum = lambda: 0.006 * rng.random()
    if kind == "arp":
        for k, ix in enumerate(ARP): put(guitar(ch[min(ix, len(ch) - 1)], E * 3.0, 0.28 if ix <= 1 else 0.14, 0.40), t0 + k * E + hum(), -0.2)
    else:                                                                    # 합창처럼: 박마다 화음을 아래→위로 천천히 굴려 침(오르간 대신 기타로), 아멘은 마디 전체를 길게
        beats = (0,) if kind == "end" else (0, 1, 2, 3)
        for bt in beats:
            dd = (BAR * (2.2 if last else 1.0)) if kind == "end" else BT * 1.3
            for j, m in enumerate(ch): put(guitar(m, dd, (0.20 if j == 0 else 0.12) * (1.0 if bt in (0, 2) else 0.8), 0.42), t0 + bt * BT + j * 0.035 + hum(), -0.2)
    t = t0
    for m, d in mel:                                                         # 가락: 높은 줄, 긴 음은 은은한 비브라토
        dd = (d * E + 3.5) if last else d * E + 0.08
        put(guitar(m, dd, 0.42 if kind != "hymn" else 0.46, 0.6, vib=0.18 if d >= 4 else 0.0), t + 0.004, 0.15)
        if kind in ("hymn", "end") and opt("--가락", 3) != 1: put(guitar(third_below(m), dd, 0.22, 0.5, vib=0.12 if d >= 4 else 0.0), t + 0.012, 0.05)   # 알토
        t += d * E
mix = np.stack([L, R], 1); rev = np.zeros_like(mix)
# 울림: 또렷한 메아리 몇 개를 겹치면 튕기는 순간이 '틱틱' 되풀이되어 들렸음 (2026-12-01) → 울림에 보낼 소리는 높은 소리를 걸러(부드럽게) 촘촘하고 고르지 않은 메아리 여러 개로
from scipy.signal import butter as _bt
_b, _a = _bt(2, 2500 / (SR / 2)); wet = lfilter(_b, _a, mix, axis=0); _r = np.random.default_rng(7)
RV = 1.2 if "찬송" in __file__ else 0.6
for k_ in range(28):
    dl = 0.02 + (RV - 0.02) * (k_ / 27) ** 1.6 + _r.uniform(-0.004, 0.004); g = 0.22 * np.exp(-3.2 * dl / RV)
    k = int(dl * SR); rev[k:, 0] += wet[:-k, 0] * g; k2 = int((dl + _r.uniform(0.001, 0.006)) * SR); rev[k2:, 1] += wet[:-k2, 1] * g
mix = mix + rev; mix[:int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))[:, None]; fo = int(3.5 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
mix /= np.abs(mix).max() / 0.88; wp = out[:-4] + ".wav"
with wave.open(wp, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
if out.endswith(".mp3"): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wp, "-b:a", "192k", out], check=True); os.remove(wp)
if "--코드기록" in a:
    json.dump({"빠르기": BPM, "박초": BT, "길이초": round(DUR, 3), "아르페지오_초당": round(1 / E, 3),
               "코드": [{"시작초": round(b * BAR, 3), "코드": c} for b, (c, _, _) in enumerate(SONG)]},
              open(a[a.index("--코드기록") + 1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("→", out, f"({DUR:.1f}초, {BPM:.0f} BPM, {len(SONG)}마디)")
