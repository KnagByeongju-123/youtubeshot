"""「아침 행진」 — 베이스(2번) + 주선율(3번) 기타 합주 행진곡 (새로 지음, 사용자 2026-12-06 '합주가 아닌 것 같아. 베이스와 메인으로 가야 하는데 다른 행진곡으로')
   6/8 행진곡(한 마디 = 두 걸음, 걸음마다 셋잇단) 사장조, 밝게. 한 마디 1.2초 = 영상 오른손 한 바퀴(엄지-검지-중지-약지-중지-검지) 6음과 꼭 맞음
   · 2번 = 베이스: 첫 걸음 엄지 자리에 근음(낮게), 둘째 걸음 약지 자리에 5음, 걸음 끝(중지·검지 자리)에 짧은 화음 '짝' → 쿵-짝 쿵-짝. 코드 바뀌기 전엔 걸어 내려가는 베이스
   · 3번 = 주선율: 같은 1초 5음 자리에 가락(쉼표 = 그 손가락은 소리 없이 지나감), 5마디째(4.8초)부터 — 앞 4마디는 2번 베이스만
   소리는 손가락이 줄을 놓는 순간(그 음 차례 + 0.4음)에 남
   사용: python 실사3D/행진곡합주.py <결과.wav>  → <결과>.json (기타샷 --코드표 용, 2번 --음 5 · 3번 --음 5 --연주시작 4.8)"""
import sys, os, json
import numpy as np, soundfile as sf
a = sys.argv[1:]; out = a[0]
SR = 44100; BAR = 1.2; NOTE = 6 / BAR; rng = np.random.default_rng(21)
_G = {}; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "고급기타.py"), encoding="utf-8").read(), _G)
pluck = _G["pluck_hq"]; hz = lambda n: 440 * 2 ** ((n - 69) / 12)
# 코드: (근음, 5음, 짝 화음 두 음)
CH = {"G": (43, 50, (59, 62)), "C": (48, 43, (60, 64)), "D7": (50, 45, (60, 66)), "Am": (45, 40, (60, 64))}
INTRO = ["G", "D7", "G", "D7"]
A = [("G", (67, 0, 71, 74, 0, 0)), ("G", (79, 0, 78, 76, 0, 74)), ("D7", (72, 0, 74, 76, 0, 78)), ("G", (79, 0, 0, 74, 0, 0)),
     ("C", (76, 0, 76, 76, 0, 79)), ("G", (74, 0, 71, 67, 0, 71)), ("D7", (69, 0, 72, 74, 0, 72)), ("G", (71, 0, 0, 67, 0, 0))]
B = [("C", (72, 0, 76, 79, 0, 0)), ("C", (84, 0, 79, 76, 0, 72)), ("G", (74, 0, 71, 79, 0, 0)), ("G", (74, 0, 79, 83, 0, 0)),
     ("Am", (81, 0, 79, 76, 0, 72)), ("D7", (74, 0, 78, 81, 0, 78)), ("G", (79, 0, 74, 71, 0, 74)), ("D7", (78, 0, 0, 74, 0, 0))]
A2 = A[:7] + [("G", (79, 0, 0, 0, 0, 0))]                                         # 끝 악절: 마지막은 길게 울림
SONG = [(c, None) for c in INTRO] + A + B + A2
NB = len(SONG); END = NB * BAR; TOTAL = END + 3.0
T1 = np.zeros(int(SR * TOTAL) + SR); T2 = np.zeros_like(T1)
def put(tr, t, s):
    i = int(t * SR); k = min(len(s), len(tr) - i); tr[i:i + k] += s[:k]
def at(b, j): return b * BAR + (j + 0.4) / NOTE
LOG = []
for b, (c, mel) in enumerate(SONG):
    LOG.append({"시작초": round(b * BAR, 3), "코드": c, "구간": "베이스" if mel is None else ("합주" if b < NB - 1 else "끝")})
    r, f, (h1, h2) = CH[c]; last = b == NB - 1; nxt = SONG[b + 1][0] if b + 1 < NB else c
    # 2번 베이스: 0 = 근음(쿵), 3 = 5음(쿵), 2·5 = 짝(짧은 두 음 화음), 코드가 바뀌기 직전 5 자리는 다음 근음으로 걸어감
    walk = CH[nxt][0] + (-2 if CH[nxt][0] > r else 2) if nxt != c else None
    for j in range(6):
        tt = at(b, j) + rng.normal(0, 0.004)
        if j == 0: put(T2, tt, pluck(hz(r), 2.6 * (2.2 if last else 1), 0.95, 0.30, sustain=1.4 if last else 0.9))
        elif j == 3 and not last: put(T2, tt, pluck(hz(f), 2.2, 0.80, 0.30, sustain=0.9))
        elif j == 5 and walk and not last: put(T2, tt, pluck(hz(walk), 1.6, 0.62, 0.32, sustain=0.8))
        elif j in (2, 5) and not last:
            for h in (h1, h2): put(T2, tt + (0.006 if h == h2 else 0), pluck(hz(h), 0.45, 0.20, 0.55, sustain=0.6))   # 짧게 끊는 '짝'
        elif last and j == 0:
            for h in (h1, h2): put(T2, tt + 0.02, pluck(hz(h), 3.0, 0.22, 0.45, sustain=1.3))
    # 3번 주선율
    if mel:
        for j, n in enumerate(mel):
            if not n: continue
            nl = next((k for k in range(j + 1, 6) if mel[k]), 6) - j                 # 다음 음까지 칸 수 = 울림 길이
            put(T1, at(b, j) + rng.normal(0, 0.003), pluck(hz(n), (0.5 + 0.28 * nl) * (4 if last else 1), 0.62 if j in (0, 3) else 0.50, 0.62, sustain=1.4 if last else 1.0))
g1, g2 = _G["guitar_body"](T1) * 1.9, _G["guitar_body"](T2) * 0.75     # 주선율이 앞에 들리게 (베이스는 받쳐 주기만)
L = g1 * 0.78 + g2 * 0.50; R = g1 * 0.46 + g2 * 0.80                                  # 주선율 왼쪽(3번) · 베이스 오른쪽(2번)
def room(x):
    y = x.copy()
    for d, gg in ((0.029, 0.20), (0.047, 0.15), (0.071, 0.11), (0.11, 0.08), (0.17, 0.05), (0.26, 0.03)):
        k = int(d * SR); y[k:] += x[:-k] * gg
    return y
L, R = room(L), room(R); n = int(SR * TOTAL); st = np.stack([L[:n], R[:n]], 1); st = st / np.abs(st).max() * 0.88
fo = int(1.8 * SR); st[-fo:] *= np.linspace(1, 0, fo)[:, None]
sf.write(out, st, SR)
json.dump({"곡": "아침 행진", "박자": "6/8", "박초": BAR / 2, "길이초": round(TOTAL, 2), "아르페지오_초당": NOTE, "연주끝초": round(END, 2),
           "3번": {"음": NOTE, "연주시작": round(len(INTRO) * BAR, 2)}, "코드": LOG},
          open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("길이", round(TOTAL, 1), "초 →", out)
