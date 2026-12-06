"""「별 아래 빗소리」 — 우울한 깨끗한 전자기타 아르페지오 독주 (새로 지음, 사용자 2026-12-06 '이제 우울한 연주곡 30초~40초' — 무대1(우주 안뜰) 전자기타 연주용)
   영상의 오른손과 한 음씩 맞음: 기타샷.py --오른손 아르페지오 --음 2 의 손가락 차례
   엄지(베이스 줄) → 검지(3번 줄) → 중지(2번 줄) → 약지(1번 줄) → 중지 → 검지 = 한 마디(6/8, 3초), 1초에 2음
   라단조, 12마디(36초) + 울림 3초 ≈ 39초. 코드: Am F Dm E7 | Am F C G7 | Dm Am E7 Am (기타샷 손 모양 표에 있는 화음만)
   앞 4마디는 낮게 조용히, 가운데 4마디는 1번 줄 음이 한 옥타브 위로 올라가 울고, 끝 4마디는 다시 내려와 여리게 맺음
   소리: 고급기타.py 의 줄 튕김(통기타 몸통 울림은 빼고) → 전자기타 픽업 소리(낮은 웅웅·높은 쇳소리 깎음, 살짝 따뜻하게 일그러뜨림)
         → 코러스(좌우로 살짝 흔들림) → 점 8분 메아리(좌우로 번갈아) → 넓은 홀 잔향
   사용: python 실사3D/무대1곡.py <결과.wav> [--마디 12]  → <결과>.json (기타샷 --코드표 용)"""
import sys, os, json
import numpy as np, soundfile as sf
from scipy.signal import lfilter, butter
a = sys.argv[1:]; out = a[0]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
SR = 44100; NOTE = 2.0; BAR = 6 / NOTE; rng = np.random.default_rng(11)
_G = {}; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "고급기타.py"), encoding="utf-8").read(), _G)
pluck = _G["pluck_hq"]; hz = lambda n: 440 * 2 ** ((n - 69) / 12)
# 코드마다 (베이스, 3번 줄, 2번 줄) — 실제 운지 음(MIDI 번호), 1번 줄 음은 마디마다 가락으로
SH = {"Am": (45, 57, 60), "F": (41, 57, 60), "Dm": (50, 57, 62), "E7": (40, 56, 62), "C": (48, 55, 60), "G7": (43, 55, 59)}
PROG = [("Am", 64), ("F", 65), ("Dm", 65), ("E7", 64),
        ("Am", 76), ("F", 77), ("C", 76), ("G7", 74),          # 가운데: 1번 줄 높은 자리(12프렛 근처)에서 울음
        ("Dm", 69), ("Am", 72), ("E7", 68), ("Am", 69)]
NB = int(opt("--마디", str(len(PROG)))); PROG = PROG[:NB]
TOTAL = NB * BAR + 3.0; mix = np.zeros(int(SR * TOTAL) + SR)
def put(t, s):
    i = int(t * SR); k = min(len(s), len(mix) - i); mix[i:i + k] += s[:k]
LOG = []
for b, (c, top) in enumerate(PROG):
    t0 = b * BAR; LOG.append({"시작초": round(t0, 3), "코드": c, "구간": "가" if b < 4 else "나" if b < 8 else "다"})
    bs, s3, s2 = SH[c]; mid = 4 <= b < 8; last = b == NB - 1
    order = [(bs, 0.60, 0.30), (s3, 0.36, 0.38), (s2, 0.34, 0.40), (top, 0.55 if mid else 0.46, 0.45), (s2, 0.30, 0.40), (s3, 0.28, 0.38)]   # (음, 세기, 밝기)
    for j, (n, amp, br) in enumerate(order):
        tt = t0 + (j + 0.4) / NOTE + rng.normal(0, 0.008)
        if last: amp *= 1.0 - 0.08 * j                                           # 마지막 마디는 점점 여리게, 길게 울림 (손도 여기서 멈춤 — json 의 연주끝초)
        if b == 0: amp *= 0.75 + 0.05 * j                                          # 첫 마디는 조심스럽게 시작
        put(tt, pluck(hz(n), (4.0 if j == 0 else 3.0) * (1.5 if last else 1.0), amp, br, sustain=1.5 if last else 1.25))
# 전자기타 픽업 소리: 90Hz 아래 웅웅·3.2kHz 위 쇳소리를 깎고, 살짝 따뜻하게 일그러뜨림
bh, ah = butter(2, 90 / (SR / 2), "high"); bl, al = butter(2, 3200 / (SR / 2), "low")
g = lfilter(bl, al, lfilter(bh, ah, mix)); g = g / np.abs(g).max()
g = np.tanh(1.6 * g) / np.tanh(1.6)
# 코러스: 7ms ± 2ms 로 흔들리는 지연을 좌우 반대로 섞음
def chorus(x, ph):
    t = np.arange(len(x)) / SR; d = (0.007 + 0.002 * np.sin(2 * np.pi * 0.7 * t + ph)) * SR
    idx = np.arange(len(x)) - d; i0 = np.clip(np.floor(idx).astype(int), 0, len(x) - 1); fr = idx - np.floor(idx)
    return x + 0.45 * (x[i0] * (1 - fr) + x[np.clip(i0 + 1, 0, len(x) - 1)] * fr)
L, R = chorus(g, 0.0), chorus(g, np.pi)
# 점 8분 메아리(0.375초), 좌우로 번갈아 4번
for k in range(1, 5):
    dk = int(0.375 * k * SR); amp = 0.32 * 0.55 ** (k - 1)
    tgt = R if k % 2 else L; tgt[dk:] += g[:-dk] * amp
# 넓은 홀 잔향 (슈뢰더: 빗살 4개 + 올패스 2개, 좌우 길이를 조금 다르게)
def reverb(x, sp):
    y = np.zeros_like(x)
    for dms, fb in ((29.7, 0.84), (37.1, 0.83), (41.1, 0.82), (43.7, 0.81)):
        D = int((dms + sp) * SR / 1000); aa = np.zeros(D + 1); aa[0] = 1; aa[D] = -fb
        y += lfilter([1.0], aa, x)
    for dms, gg in ((5.0, 0.7), (1.7, 0.7)):
        D = int(dms * SR / 1000); bb = np.zeros(D + 1); bb[0] = -gg; bb[D] = 1; aa = np.zeros(D + 1); aa[0] = 1; aa[D] = -gg
        y = lfilter(bb, aa, y)
    bl2, al2 = butter(1, 4500 / (SR / 2), "low"); return lfilter(bl2, al2, y) / 4
L = L + 0.30 * reverb(L, 0.0); R = R + 0.30 * reverb(R, 1.3)
n = int(SR * TOTAL); st = np.stack([L[:n], R[:n]], 1); st = st / np.abs(st).max() * 0.85
f = int(2.5 * SR); st[-f:] *= np.linspace(1, 0, f)[:, None]
sf.write(out, st, SR)
json.dump({"곡": "별 아래 빗소리", "박자": "6/8", "박초": BAR / 2, "길이초": round(TOTAL, 1), "아르페지오_초당": NOTE, "연주끝초": NB * BAR, "코드": LOG},
          open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("길이", round(TOTAL, 1), "초 →", out)
