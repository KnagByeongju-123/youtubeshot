"""「숲길 발걸음」 — 경쾌한 통기타 스트로크 + 높은 가락 + 손뼉·셰이커·나무 블록 (새로 지음, 사용자 2026-12-08 '경쾌한 연주곡 20초 내외' — Infinigen 숲 기타샷용)
   120BPM 4/4, 한 마디 2초, 8분음표마다 긁음 → 기타샷.py --오른손 스트로크 --긁기 2.0 과 맞음
   다장조 8마디(16초) + 마지막 화음 울림 4초 = 20초
     가(1~4마디): C Am Dm G7 — 스트로크 + 박자(첫 마디는 기타만)
     나(5~8마디): C E7 Am F → 마지막 G7 반 마디 몰아치기 → C 크게 한 번
   코드는 기타샷 손 모양 표에 있는 것만 (C Am Dm G7 E7 F)
   사용: python 실사3D/숲길발걸음곡.py <결과.wav>  → <결과>.json (기타샷 --코드표 용)"""
import sys, os, json
import numpy as np, soundfile as sf
from scipy.signal import lfilter, butter
a = sys.argv[1:]; out = a[0]
SR = 44100; BPM = 120; BEAT = 60 / BPM; BAR = 4 * BEAT; rng = np.random.default_rng(11)
_G = {}; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "고급기타.py"), encoding="utf-8").read(), _G)
pluck = _G["pluck_hq"]; hz = lambda n: 440 * 2 ** ((n - 69) / 12)
VO = {"C": (48, 52, 55, 60, 64), "Am": (45, 52, 57, 60, 64), "Dm": (50, 57, 62, 65), "G7": (43, 47, 50, 55, 59, 65),
      "E7": (40, 47, 50, 56, 59, 64), "F": (41, 48, 53, 57, 60, 65)}   # 실제 운지 음(낮은 줄 → 높은 줄)
PROG = ["C", "Am", "Dm", "G7", "C", "E7", "Am", "F"]
NB = len(PROG); END = NB * BAR; TOTAL = END + 4.0
gtr = np.zeros(int(SR * TOTAL) + SR); lead = np.zeros_like(gtr); drum = np.zeros_like(gtr)
def put(buf, t, s):
    i = max(0, int(t * SR)); k = min(len(s), len(buf) - i); buf[i:i + k] += s[:k]
_cache = {}
def pl(n, dur, amp, br, sus):
    key = (n, round(dur, 2), round(br, 2), round(sus, 2))
    if key not in _cache: _cache[key] = pluck(hz(n), dur, 1.0, br, sustain=sus)
    return _cache[key] * amp
def strum(t, ch, down, amp, dur):
    v = VO[ch] if down else VO[ch][-4:][::-1]
    for j, n in enumerate(v):
        s = pl(n, dur, amp * (1.0 if down else 0.7) * (0.85 + 0.15 * rng.random()), 0.6 if down else 0.7, 0.5 if dur < 1 else 1.3)
        if dur < 1:   # 손바닥으로 살짝 눌러 짧게 끊음 → 통통 튀는 느낌
            m = int(SR * (dur + 0.04)); s = s.copy(); s[m:] = 0; s[max(0, m - 1200):m] *= np.linspace(1, 0, min(1200, m))
        put(gtr, t + j * 0.008, s)
PAT = [(1, 1.0), (0, 0.0), (1, 0.8), (0, 0.7), (0, 0.0), (0, 0.7), (1, 0.9), (0, 0.65)]   # 'D . D U . U D U'
LOG = []
for b, ch in enumerate(PROG):
    t0 = b * BAR; LOG.append({"시작초": round(t0, 3), "코드": ch, "구간": "가" if b < 4 else "나"})
    last = b == NB - 1
    for k, (dn, amp) in enumerate(PAT):
        if amp == 0: continue
        if last and k >= 4: break                 # 마지막 마디 뒤 반은 G7 몰아치기
        tk = t0 + k * BEAT / 2
        strum(tk + rng.normal(0, 0.004), ch, dn == 1, amp * (0.8 if b == 0 else 1.0), BEAT / 2 * 0.85)
    if last:                                      # F 반 마디 → G7 16분음표로 몰아침
        tg = t0 + 2 * BEAT; LOG.append({"시작초": round(tg, 3), "코드": "G7", "구간": "몰아치기"})
        for h in range(8): strum(tg + h * BEAT / 4, "G7", h % 2 == 0, 0.7 + 0.05 * h, BEAT / 4 * 0.9)
strum(END, "C", True, 1.15, 3.5)
LOG.append({"시작초": round(END, 3), "코드": "C", "구간": "끝"})
# 가락(나 구간, 5~8마디): 8분음표 단위 (칸, 음, 길이) — 짧게 튀는 음과 꾸밈 위주
MEL = [[(0, 72, 1), (1, 76, 1), (2, 79, 1), (3, 76, 1), (4, 84, 2), (6, 79, 2)],      # C
       [(0, 80, 2), (2, 76, 1), (3, 80, 1), (4, 83, 3), (7, 80, 1)],                  # E7
       [(0, 81, 1), (1, 79, 1), (2, 76, 1), (3, 72, 1), (4, 76, 2), (6, 81, 2)],      # Am
       [(0, 77, 1), (1, 81, 1), (2, 84, 2), (4, 83, 1), (5, 79, 1), (6, 77, 2)]]      # F → G7
MSH = -12   # 기타샷 곡과 같이 한 옥타브 내림(너무 높으면 귀가 아픔)
for i, bar in enumerate(MEL):
    t0 = (4 + i) * BAR
    for pos, n, ln in bar:
        put(lead, t0 + pos * BEAT / 2 + rng.normal(0, 0.003), pl(n + MSH, ln * BEAT / 2, 0.7, 0.65, 0.9))
put(lead, END, pl(72, 3.0, 0.7, 0.6, 1.3))
# 박자: 킥(1·3박), 손뼉(2·4박), 셰이커(8분), 나무 블록(엇박) — 숲 느낌
def kick():
    t = np.arange(int(0.3 * SR)) / SR; f = 55 + 90 * np.exp(-t * 32); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 10)
def clap():
    n = int(0.22 * SR); t = np.arange(n) / SR; x = rng.normal(0, 1, n); bb, aa = butter(2, [900 / (SR / 2), 3500 / (SR / 2)], "band"); x = lfilter(bb, aa, x)
    env = np.exp(-t * 24)
    for d in (0.0, 0.010, 0.021): env += 0.6 * (t >= d) * np.exp(-np.clip(t - d, 0, None) * 120)
    return x * env * 0.5
def shaker():
    n = int(0.07 * SR); t = np.arange(n) / SR; x = rng.normal(0, 1, n); bb, aa = butter(2, 6000 / (SR / 2), "high"); return lfilter(bb, aa, x) * np.exp(-t * 65) * 0.18
def woodblock(f0=1100):
    n = int(0.09 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f0 * t) + 0.4 * np.sin(2 * np.pi * f0 * 2.7 * t)) * np.exp(-t * 55) * 0.35
K, C_, WB, WB2 = kick(), clap(), woodblock(1100), woodblock(850)
for b in range(NB):
    if b < 1: continue
    t0 = b * BAR
    for bt in range(4):
        tt = t0 + bt * BEAT
        if bt in (0, 2): put(drum, tt, K * 0.9)
        if bt in (1, 3): put(drum, tt, C_ * (0.85 if b < 4 else 1.0))
        for h in range(2): put(drum, tt + h * BEAT / 2, shaker() * (1.0 if h else 0.6))
    for p in (3, 6) if b < 4 else (1, 3, 6, 7): put(drum, t0 + p * BEAT / 2, (WB if p % 2 else WB2))
put(drum, END, K * 1.1); put(drum, END, C_)
def chorus(x, ph):
    t = np.arange(len(x)) / SR; d = (0.006 + 0.0015 * np.sin(2 * np.pi * 0.9 * t + ph)) * SR
    idx = np.arange(len(x)) - d; i0 = np.clip(np.floor(idx).astype(int), 0, len(x) - 1); fr = idx - np.floor(idx)
    return x + 0.15 * (x[i0] * (1 - fr) + x[np.clip(i0 + 1, 0, len(x) - 1)] * fr)
body = _G["guitar_body"]
def tone(x, lo):
    y = body(x); bh, ah = butter(2, lo / (SR / 2), "high"); y = lfilter(bh, ah, y); return y / (np.abs(y).max() + 1e-9)
g = tone(gtr, 70); ld = tone(lead, 110)
ldL, ldR = ld.copy(), ld.copy(); dk = int(0.25 * SR); ldR[dk:] += 0.3 * ld[:-dk]; dk2 = int(0.5 * SR); ldL[dk2:] += 0.18 * ld[:-dk2]
dr = drum / (np.abs(drum).max() + 1e-9)
L = 0.62 * chorus(g, 0.0) + 0.45 * ldL + 0.5 * dr
R = 0.62 * chorus(g, np.pi) + 0.45 * ldR + 0.5 * dr
def room(x, sp):
    y = np.zeros_like(x)
    for dms, fb in ((23.1, 0.72), (27.7, 0.71), (31.3, 0.70), (35.9, 0.69)):
        D = int((dms + sp) * SR / 1000); aa = np.zeros(D + 1); aa[0] = 1; aa[D] = -fb; y += lfilter([1.0], aa, x)
    bl2, al2 = butter(1, 5000 / (SR / 2), "low"); return lfilter(bl2, al2, y) / 4
L = L + 0.14 * room(L, 0.0); R = R + 0.14 * room(R, 1.1)
n = int(SR * TOTAL); st = np.stack([L[:n], R[:n]], 1); st = st / np.abs(st).max() * 0.89
f = int(2.0 * SR); st[-f:] *= np.linspace(1, 0, f)[:, None]
try:   # 유튜브 기준 크기 -14 LUFS (pyloudnorm 이 있으면)
    import pyloudnorm as pyln
    meter = pyln.Meter(SR); import warnings; warnings.simplefilter("ignore")
    st = pyln.normalize.loudness(st, meter.integrated_loudness(st), -14.0); st = 0.89 * np.tanh(st / 0.89)   # 끝을 둥글게 눌러 찢어짐 없이
except ImportError:
    pass
sf.write(out, st, SR)
json.dump({"곡": "숲길 발걸음", "박자": "4/4", "빠르기": BPM, "박초": BEAT, "길이초": round(TOTAL, 1), "긁기_초당왕복": 2.0, "아르페지오_초당": 4.0, "아르구간": None, "연주끝초": END + 0.5, "코드": LOG},
          open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("길이", round(TOTAL, 1), "초 →", out)
