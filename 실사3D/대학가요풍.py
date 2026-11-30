"""7080 대학가요 느낌 연주곡 (직접 지은 오리지널, 사용자 2026-11-30 '7080 대학가요 느낌의 연주곡')
   통기타 손가락 뜯기(베이스-줄-줄-줄, 박마다 베이스가 근음·5도로 번갈아) + 하모니카 가락, 사장조, 4/4 박자 100 BPM
   짜임: 전주(기타 2마디) → 1절(하모니카 8) → 후렴(하모니카 + 기타 화음 긁기 8) → 간주(기타가 가락 8) → 후렴(하모니카 + 기타 한 옥타브 아래 겹침 8) → 맺음 2
   화음: 1절 G Em C D | G Em Am D, 후렴 C D Bm Em | Am D G G — 그 시절 통기타 노래에 흔한 진행
   사용: python 실사3D/대학가요풍.py <결과.mp3> [--박자 100]"""
import sys, os, subprocess, wave
import numpy as np
from scipy.signal import lfilter
a = sys.argv[1:]; out = a[0]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
BPM = opt("--박자", 100); BT = 60 / BPM; E = BT / 2; BAR = 4 * BT; SR = 44100; rng = np.random.default_rng(78)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def env(t, dur, att, rel):
    return (0.5 - 0.5 * np.cos(np.pi * np.clip(t / att, 0, 1))) * (0.5 - 0.5 * np.cos(np.pi * np.clip((dur - t) / rel, 0, 1)))
def ks(f, dur, bright=0.5, damp=0.996):
    n = int(dur * SR); N = max(2, int(SR / f)); exc = np.zeros(n); b = rng.uniform(-1, 1, N); k = max(1, int(round((1 - bright) * 6)))
    exc[:N] = np.convolve(b, np.ones(k) / k, "same"); aa = np.zeros(N + 2); aa[0], aa[N], aa[N + 1] = 1, -0.5 * damp, -0.5 * damp
    y = lfilter([1.0], aa, exc); return y / (np.abs(y).max() + 1e-9)
def guitar(m, dur, vol, bright=0.45, vib=0.0):
    y = ks(hz(m), dur + 0.05, bright); t = np.arange(len(y)) / SR
    if vib:
        r = 2 ** (vib * np.clip((t - 0.25) / 0.3, 0, 1) * np.sin(2 * np.pi * 5.2 * t) / 12); pos = np.clip(np.cumsum(r) - r[0], 0, len(y) - 1); y = np.interp(pos, np.arange(len(y)), y)
    return y * env(t, dur + 0.05, 0.002, 0.08) * vol
def harmonica(m, dur, vol):
    """하모니카: 리드 소리(홀·짝 배음, 위로 갈수록 약하게) + 숨소리 조금 + 느린 떨림, 긴 음은 아래에서 살짝 밀어 올림"""
    n = int(dur * SR); t = np.arange(n) / SR
    st = -0.35 * np.exp(-t / 0.04) + 0.12 * np.clip((t - 0.35) / 0.4, 0, 1) * np.sin(2 * np.pi * 4.8 * t)
    ph = 2 * np.pi * np.cumsum(hz(m) * 2 ** (st / 12)) / SR; s = 0
    for k, g in ((1, 1.0), (2, 0.55), (3, 0.42), (4, 0.22), (5, 0.16), (6, 0.08), (7, 0.05)): s = s + g * np.sin(k * ph)
    br = lfilter([0.08], [1, -0.9], rng.normal(0, 1, n)) * 0.5                   # 숨소리
    trem = 1 + 0.06 * np.sin(2 * np.pi * 4.8 * t) * np.clip((t - 0.35) / 0.4, 0, 1)
    return (s + br) * trem * env(t, dur, 0.035, 0.07) * vol / 2
CH = {"G": [43, 50, 55, 59, 62, 67], "Em": [40, 47, 52, 55, 59, 64], "C": [48, 55, 60, 64, 67], "D": [50, 57, 62, 66, 69], "Am": [45, 52, 57, 60, 64], "Bm": [47, 54, 59, 62, 66]}
A_ = [("G", [(71, 2), (74, 2), (74, 2), (71, 2)]), ("Em", [(76, 3), (74, 1), (71, 4)]), ("C", [(72, 2), (76, 2), (74, 2), (72, 2)]), ("D", [(69, 6), (None, 2)]),
      ("G", [(71, 2), (74, 2), (79, 3), (78, 1)]), ("Em", [(76, 2), (74, 2), (71, 4)]), ("Am", [(72, 2), (76, 2), (74, 2), (72, 2)]), ("D", [(74, 6), (None, 2)])]
B_ = [("C", [(76, 2), (79, 2), (79, 2), (76, 2)]), ("D", [(78, 3), (76, 1), (74, 4)]), ("Bm", [(74, 2), (78, 2), (74, 2), (71, 2)]), ("Em", [(76, 6), (None, 2)]),
      ("Am", [(72, 2), (76, 2), (81, 2), (79, 2)]), ("D", [(78, 2), (76, 2), (74, 2), (78, 2)]), ("G", [(79, 8)]), ("G", [(None, 2), (74, 2), (76, 2), (78, 2)])]
INTRO = [("G", []), ("D", [])]; OUT = [("C", [(76, 4), (74, 4)]), ("G", [(79, 8)])]
SONG = ([(c, m, "-") for c, m in INTRO] + [(c, m, "h") for c, m in A_] + [(c, m, "hS") for c, m in B_] + [(c, m, "g") for c, m in A_]
        + [(c, m, "hgS") for c, m in B_] + [(c, m, "hg") for c, m in OUT])
DUR = len(SONG) * BAR + 4.0; N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
def put(sig, t, pan=0.0):
    i = int(t * SR)
    if i >= N: return
    n = min(len(sig), N - i); L[i:i + n] += sig[:n] * (1 - pan); R[i:i + n] += sig[:n] * (1 + pan)
PAT = [0, 3, 4, 5, 1, 3, 4, 5]                                             # 8분음표마다 뜯는 줄(화음 안 번호): 베이스·위 세 줄·5도 베이스·위 세 줄
for b, (cn, mel, inst) in enumerate(SONG):
    t0 = b * BAR; ch = CH[cn]; last = b == len(SONG) - 1
    for k, ix in enumerate(PAT if not last else [0]):                      # 통기타 손가락 뜯기 (왼쪽)
        m = ch[min(ix, len(ch) - 1)]; put(guitar(m, (E * 2.2) if not last else 4.0, 0.30 if ix <= 1 else 0.19, 0.42), t0 + k * E + 0.004 * rng.random(), -0.35)
    if "S" in inst:                                                         # 후렴: 둘째 기타가 화음을 긁음 (오른쪽, 쿵-짝짝-짝)
        for bt, d_ in ((0, 1), (1.5, -1), (2, 1), (3, -1)):
            for j, m in enumerate(ch[1:] if d_ > 0 else ch[1:][::-1]): put(guitar(m, BT * 0.9, 0.09, 0.55), t0 + bt * BT + j * 0.012, 0.4)
    t = t0
    for m, d in mel:
        dd = (d * E + 2.5) if last else d * E + 0.04
        if m is not None:
            if "h" in inst: put(harmonica(m, dd, 0.30), t, 0.1)
            if inst == "g": put(guitar(m - 12 if m > 74 else m, dd, 0.34, 0.62, vib=0.25), t, 0.25)          # 간주: 기타가 가락
            if "g" in inst and "h" in inst: put(guitar(m - 12, dd, 0.14, 0.55, vib=0.2), t + 0.01, 0.3)
        t += d * E
mix = np.stack([L, R], 1); rev = np.zeros_like(mix)
for dl, g in ((0.023, 0.2), (0.041, 0.16), (0.067, 0.12), (0.109, 0.09), (0.163, 0.07), (0.25, 0.05), (0.37, 0.03)):
    k = int(dl * SR); rev[k:] += mix[:-k] * g
mix = mix + rev; mix[:int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))[:, None]; fo = int(2.5 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
mix /= np.abs(mix).max() / 0.88; wp = out[:-4] + ".wav"
with wave.open(wp, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
if out.endswith(".mp3"): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wp, "-b:a", "192k", out], check=True); os.remove(wp)
print("→", out, f"({DUR:.1f}초, {BPM:.0f} BPM, {len(SONG)}마디)")
