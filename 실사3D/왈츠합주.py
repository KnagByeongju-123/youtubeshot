"""「노을 왈츠」 — 베이스(2번) + 주선율(3번) 기타 합주 왈츠 (새로 지음, 사용자 2026-12-06 '왈츠곡으로')
   3/4 사장조, 한 마디 1.4초 = 영상 오른손 한 바퀴(엄지-검지-중지-약지-중지-검지) 6음 = 8분음표 여섯 개 (한 박 = 두 손가락)
   · 2번 = 베이스: 첫 박 엄지 자리에 근음(쿵, 같은 코드 둘째 마디는 5음), 둘째·셋째 박(중지·중지 자리)에 짧은 화음 → 쿵-짝-짝
   · 3번 = 주선율: 같은 자리에 가락(쉼표 = 소리 없이 지나감, 긴 음은 다음 음까지 울림), 3번째 마디(2.8초)부터
   사용: python 실사3D/왈츠합주.py <결과.wav>  → <결과>.json (기타샷 --코드표 용, 2번·3번 --음 은 json 아르페지오_초당, 3번 --연주시작 2.8)"""
import sys, os, json
import numpy as np, soundfile as sf
a = sys.argv[1:]; out = a[0]
SR = 44100; BAR = 1.4; NOTE = 6 / BAR; rng = np.random.default_rng(21)
_G = {}; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "고급기타.py"), encoding="utf-8").read(), _G)
pluck = _G["pluck_hq"]; hz = lambda n: 440 * 2 ** ((n - 69) / 12)
# 코드: (근음, 5음, 짝 화음 두 음)
CH = {"G": (43, 50, (59, 62)), "C": (48, 43, (60, 64)), "D7": (50, 45, (60, 66)), "Am": (45, 40, (60, 64)), "E7": (40, 47, (56, 62))}
INTRO = ["G", "D7"]
A = [("G", (71, 0, 0, 0, 74, 0)), ("G", (79, 0, 0, 0, 78, 0)), ("Am", (76, 0, 0, 75, 76, 72)), ("D7", (74, 0, 0, 0, 0, 0)),
     ("D7", (72, 0, 0, 0, 74, 0)), ("D7", (78, 0, 0, 0, 76, 0)), ("G", (74, 0, 0, 0, 71, 0)), ("G", (67, 0, 0, 0, 0, 0))]
B = [("C", (76, 0, 79, 0, 84, 0)), ("C", (84, 0, 0, 0, 83, 0)), ("G", (83, 0, 81, 0, 79, 0)), ("G", (74, 0, 0, 0, 0, 0)),
     ("E7", (80, 0, 0, 0, 76, 0)), ("Am", (81, 0, 0, 0, 76, 0)), ("D7", (78, 0, 0, 0, 81, 0)), ("G", (79, 0, 0, 0, 0, 0))]
A2 = A[:6] + [("G", (74, 0, 0, 0, 78, 0)), ("G", (79, 0, 0, 0, 0, 0))]                 # 끝 악절: 마지막은 길게 울림
SONG = [(c, None) for c in INTRO] + A + B + A2
NB = len(SONG); END = NB * BAR; TOTAL = END + 3.0
T1 = np.zeros(int(SR * TOTAL) + SR); T2 = np.zeros_like(T1)
def put(tr, t, s):
    i = int(t * SR); k = min(len(s), len(tr) - i); tr[i:i + k] += s[:k]
def at(b, j): return b * BAR + (j + 0.4) / NOTE
LOG = []; LASTB = [None]
for b, (c, mel) in enumerate(SONG):
    LOG.append({"시작초": round(b * BAR, 3), "코드": c, "구간": "베이스" if mel is None else ("합주" if b < NB - 1 else "끝")})
    r, f, (h1, h2) = CH[c]; last = b == NB - 1; nxt = SONG[b + 1][0] if b + 1 < NB else c
    # 2번 베이스: 0 = 근음(쿵, 같은 코드가 이어지는 둘째 마디는 5음), 2·4 = 짝·짝(짧은 두 음 화음)
    prev = SONG[b - 1][0] if b else None; bn = f if (prev == c and LASTB[0] == r and not last) else r; LASTB[0] = bn
    for j in range(6):
        tt = at(b, j) + rng.normal(0, 0.004)
        if j == 0: put(T2, tt, pluck(hz(bn), 2.8 * (2.0 if last else 1), 0.95, 0.30, sustain=1.4 if last else 1.0))
        elif j in (2, 4) and not last:
            for h in (h1, h2): put(T2, tt + (0.006 if h == h2 else 0), pluck(hz(h), 0.55, 0.22 if j == 2 else 0.19, 0.55, sustain=0.65))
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
json.dump({"곡": "노을 왈츠", "박자": "3/4", "박초": BAR / 3, "길이초": round(TOTAL, 2), "아르페지오_초당": NOTE, "연주끝초": round(END, 2),
           "3번": {"음": NOTE, "연주시작": round(len(INTRO) * BAR, 2)}, "코드": LOG},
          open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("길이", round(TOTAL, 1), "초 →", out)
