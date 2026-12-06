"""「새벽 빛」 — 한 줄씩 천천히 뜯는 기타 아르페지오 독주 (새로 지음, 사용자 2026-12-06 '천천히 한줄씩 연주하는 아르페지오' → '연주곡부터')
   영상의 오른손과 한 음씩 맞음: 기타샷.py --오른손 아르페지오 --음 2 의 손가락 차례
   엄지(베이스 줄) → 검지(3번 줄) → 중지(2번 줄) → 약지(1번 줄) → 중지 → 검지 = 한 마디(6/8, 3초), 1초에 2음.
   소리는 손가락이 줄을 놓는 순간(그 음 차례 + 0.2초)에 남 — 기타샷 의 줄 떨림 시작과 같은 때.
   코드: Am · Fmaj7 · C · G · Am · Dm · E7 · Am (마지막 마디는 여리게, 그 뒤 손은 멈추고 소리만 울림 — json 연주끝초), 약지 음(1번 줄)이 마디마다 조금씩 바뀌어 가락이 됨
   사용: python 실사3D/느린아르페지오곡.py <결과.wav> [--마디 8]  → <결과>.json (기타샷 --코드표 용: 코드·시작초·아르페지오_초당 2)"""
import sys, os, json
import numpy as np, soundfile as sf
a = sys.argv[1:]; out = a[0]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
SR = 44100; NOTE = 2.0; BAR = 6 / NOTE; rng = np.random.default_rng(3)
_G = {}; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "고급기타.py"), encoding="utf-8").read(), _G)
pluck = _G["pluck_hq"]; hz = lambda n: 440 * 2 ** ((n - 69) / 12)
# 코드마다 (베이스, 3번 줄, 2번 줄, 1번 줄) — 실제 기타 운지에서 나는 음 (MIDI 번호)
SH = {"Am": (45, 57, 60, 64), "Fmaj7": (41, 57, 60, 64), "C": (48, 55, 60, 64), "G": (43, 55, 59, 67),
      "Dm": (50, 57, 62, 65), "E7": (40, 56, 62, 64)}
PROG = [("Am", 64), ("Fmaj7", 65), ("C", 67), ("G", 67), ("Am", 69), ("Dm", 65), ("E7", 64), ("Am", 64)]   # (코드, 이번 마디 1번 줄 음)
NB = int(opt("--마디", str(len(PROG)))); PROG = PROG[:NB]
TOTAL = NB * BAR + 3.5; mix = np.zeros(int(SR * TOTAL) + SR)
def put(t, s):
    i = int(t * SR); k = min(len(s), len(mix) - i); mix[i:i + k] += s[:k]
LOG = []
for b, (c, top) in enumerate(PROG):
    t0 = b * BAR; LOG.append({"시작초": round(t0, 3), "코드": {"Fmaj7": "F", "G": "G7"}.get(c, c), "구간": "가"})
    bs, s3, s2, s1 = SH[c]
    order = [(bs, 0.62, 0.38), (s3, 0.42, 0.45), (s2, 0.40, 0.48), (top, 0.50, 0.52), (s2, 0.36, 0.48), (s3, 0.34, 0.45)]   # (음, 세기, 밝기)
    for j, (n, amp, br) in enumerate(order):
        tt = t0 + (j + 0.4) / NOTE + rng.normal(0, 0.006)
        last = b == NB - 1
        if last: amp *= 1.0 - 0.07 * j                                         # 마지막 마디는 점점 여리게, 길게 울림 (손도 여기서 멈춤 — json 의 연주끝초)
        put(tt, pluck(hz(n), (4.5 if j == 0 else 3.2) * (1.5 if last else 1.0), amp * (1.08 if j == 3 else 1.0), br, sustain=1.4 if last else 1.2))
g = _G["guitar_body"](mix)
def room(x):
    y = x.copy()
    for d, gg in ((0.031, 0.22), (0.047, 0.17), (0.071, 0.13), (0.113, 0.09), (0.171, 0.06), (0.26, 0.04), (0.39, 0.025)):
        k = int(d * SR); y[k:] += x[:-k] * gg
    return y
L = room(g); R = room(np.concatenate([np.zeros(int(0.0007 * SR)), g])[:len(g)])
n = int(SR * TOTAL); st = np.stack([L[:n], R[:n]], 1); st = st / np.abs(st).max() * 0.85
f = int(2.0 * SR); st[-f:] *= np.linspace(1, 0, f)[:, None]
sf.write(out, st, SR)
json.dump({"곡": "새벽 빛", "박자": "6/8", "박초": BAR / 2, "길이초": round(TOTAL, 1), "아르페지오_초당": NOTE, "연주끝초": NB * BAR, "코드": LOG},
          open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("길이", round(TOTAL, 1), "초 →", out)
