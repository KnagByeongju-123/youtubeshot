"""「노을 회랑」 — 두 기타 아르페지오 합주 (새로 지음, 사용자 2026-12-06 '이런 느낌을 산 미겔 배경으로 모델 2,3번 합주에서 … 느낌 있는 연주곡으로')
   두 사람 모두 영상의 오른손과 한 음씩 맞음 (기타샷.py --오른손 아르페지오 의 손가락 차례: 엄지-검지-중지-약지-중지-검지)
   · 2번(반주, 오른쪽에서 들림): 낮게, 1초에 2음(--음 2), 처음부터
   · 3번(가락, 왼쪽): 한 옥타브 위, 1초에 4음(--음 4), 3번째 마디(6초)부터 — 약지 음(1번 줄)이 가락
   6/8 한 마디 3초 × 12마디(36초) + 울림 3.5초. 코드: Am F C G | Am F Dm E7 | F G Am Am
   소리는 손가락이 줄을 놓는 순간(그 음 차례 + 0.4음)에 남
   사용: python 실사3D/새벽합주곡.py <결과.wav> [--곡 1|2|3]  → <결과>.json (기타샷 --코드표 용, 3번은 json "3번" 의 --음·--연주시작)
   곡 (사용자 2026-12-06 '합주곡 3종류를 줘 고를게'): 1 「노을 회랑」 가단조 한 마디 3초 · 2 「금빛 마당」 다장조 밝게 2.7초 · 3 「돌담 그림자」 라단조 느리게 3.3초 · 4 「봄 장터」 러시아 민요풍 밝은 춤곡 2.4초"""
import sys, os, json
import numpy as np, soundfile as sf
a = sys.argv[1:]; out = a[0]; NO = int(a[a.index("--곡") + 1]) if "--곡" in a else 1
SONGS = {1: dict(이름="노을 회랑", BAR=3.0, PROG=["Am", "F", "C", "G", "Am", "F", "Dm", "E7", "F", "G", "Am", "Am"],
                 MEL={2: (79, 76), 3: (74, 71), 4: (72, 76), 5: (77, 81), 6: (77, 74), 7: (76, 80), 8: (81, 77), 9: (79, 74), 10: (76, 72), 11: (76, 81)}),
         2: dict(이름="금빛 마당", BAR=2.7, PROG=["C", "G", "Am", "F", "C", "F", "G7", "C", "F", "G7", "C", "C"],
                 MEL={2: (76, 72), 3: (77, 81), 4: (79, 76), 5: (81, 77), 6: (79, 74), 7: (76, 72), 8: (77, 81), 9: (79, 77), 10: (76, 79), 11: (84, 79)}),
         3: dict(이름="돌담 그림자", BAR=3.3, PROG=["Dm", "Bb", "C", "F", "Gm", "Dm", "A7", "Dm", "Bb", "A7", "Dm"],
                 MEL={2: (79, 76), 3: (77, 81), 4: (79, 82), 5: (81, 77), 6: (76, 73), 7: (74, 77), 8: (77, 82), 9: (81, 79), 10: (74, 81)}),
         # 4 「봄 장터」 러시아 민요풍 밝은 춤곡 (사용자 2026-12-06 '러시아풍으로 해줘 밝은 곡'): 가단조로 시작해 다장조로 환하게 열림,
         #   3번 가락은 한 바퀴에 약지·중지 두 음(짧-짧, 춤 박), 마디에 네 음 — MEL4
         4: dict(이름="봄 장터", BAR=2.4, PROG=["C", "G7", "Am", "Dm", "E7", "Am", "C", "F", "G7", "C", "F", "C", "G7", "C"],
                 MEL4={2: (72, 76, 81, 79), 3: (77, 76, 74, 77), 4: (76, 74, 71, 74), 5: (72, 71, 69, 76), 6: (79, 79, 81, 79), 7: (77, 77, 81, 77),
                       8: (79, 77, 74, 71), 9: (72, 76, 79, 84), 10: (81, 81, 84, 81), 11: (79, 79, 76, 79), 12: (77, 74, 71, 74), 13: (72, 76, 79, 84)})}
SG = SONGS[NO]
SR = 44100; BAR = SG["BAR"]; rng = np.random.default_rng(8 + NO)
_G = {}; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "고급기타.py"), encoding="utf-8").read(), _G)
pluck = _G["pluck_hq"]; hz = lambda n: 440 * 2 ** ((n - 69) / 12)
SH = {"Am": (45, 57, 60, 64), "F": (41, 57, 60, 65), "C": (48, 55, 60, 64), "G": (43, 55, 59, 67),
      "Dm": (50, 57, 62, 65), "E7": (40, 56, 62, 64), "G7": (43, 55, 59, 65), "Bb": (46, 58, 62, 65), "Gm": (43, 55, 58, 67), "A7": (45, 57, 61, 64)}
PROG = SG["PROG"]; MEL = SG.get("MEL", {}); MEL4 = SG.get("MEL4", {})   # MEL = 3번 약지 가락(마디마다 두 음)
NB = len(PROG); END = NB * BAR; IN3 = 2 * BAR; TOTAL = END + 3.5
T1 = np.zeros(int(SR * TOTAL) + SR); T2 = np.zeros_like(T1)
def put(tr, t, s):
    i = int(t * SR); k = min(len(s), len(tr) - i); tr[i:i + k] += s[:k]
LOG = []
for b, c in enumerate(PROG):
    t0 = b * BAR; LOG.append({"시작초": t0, "코드": {"G": "G7"}.get(c, c), "구간": "가" if b < 2 else ("합주" if b < NB - 1 else "끝")})
    bs, s3, s2, s1 = SH[c]; last = b == NB - 1
    # 2번: 1초 2음 — 엄지 베이스 · 검지 3번 줄 · 중지 2번 줄 · 약지 1번 줄 · 중지 · 검지
    for j, (n, amp, br) in enumerate([(bs, 0.60, 0.36), (s3, 0.38, 0.42), (s2, 0.36, 0.44), (s1, 0.42, 0.46), (s2, 0.33, 0.44), (s3, 0.31, 0.42)]):
        tt = t0 + (j + 0.4) * BAR / 6 + rng.normal(0, 0.005)
        put(T2, tt, pluck(hz(n), (4.2 if j == 0 else 3.0) * (1.5 if last else 1), amp * (1 - 0.06 * j if last else 1), br, sustain=1.3 if last else 1.15))
    # 3번: 1초 4음, 한 옥타브 위, 마디에 두 바퀴 — 약지가 가락
    if b >= 2:
        m1, m2 = MEL[b] if b in MEL else (MEL4[b][0], MEL4[b][2])
        for cyc, top in enumerate((m1, m2)):
            sec_ = (MEL4[b][1 + 2 * cyc], 0.48, 0.58) if b in MEL4 else (s2 + 12, 0.27, 0.52)      # MEL4: 약지 다음 중지도 가락
            for j, (n, amp, br) in enumerate([(bs + 12, 0.40, 0.42), (s3 + 12, 0.30, 0.50), (s2 + 12, 0.30, 0.52), (top, 0.56, 0.58), sec_, (s3 + 12, 0.25, 0.50)]):
                k = cyc * 6 + j; tt = t0 + (k + 0.4) * BAR / 12 + rng.normal(0, 0.004)
                if j in (3, 4) and b in MEL4 or j == 3: amp *= 1.0 + 0.15 * np.sin(np.pi * (b - 2) / (NB - 3))          # 가운데(6~8마디)로 갈수록 가락이 살짝 커짐
                put(T1, tt, pluck(hz(n), (3.4 if j == 3 or (j == 4 and b in MEL4) else 2.4) * (1.6 if last else 1), amp * (1 - 0.04 * k if last else 1), br, sustain=1.35 if last else 1.15))
g1, g2 = _G["guitar_body"](T1), _G["guitar_body"](T2)
L = g1 * 0.74 + g2 * 0.46; R = g1 * 0.44 + g2 * 0.76
def room(x):
    y = x.copy()
    for d, gg in ((0.033, 0.22), (0.051, 0.17), (0.077, 0.13), (0.12, 0.09), (0.18, 0.06), (0.27, 0.04), (0.41, 0.025), (0.6, 0.015)):
        k = int(d * SR); y[k:] += x[:-k] * gg
    return y
L, R = room(L), room(R); n = int(SR * TOTAL); st = np.stack([L[:n], R[:n]], 1); st = st / np.abs(st).max() * 0.86
f = int(2.0 * SR); st[-f:] *= np.linspace(1, 0, f)[:, None]
sf.write(out, st, SR)
json.dump({"곡": SG["이름"], "박자": "6/8", "박초": BAR / 2, "길이초": round(TOTAL, 2), "아르페지오_초당": round(6 / BAR, 4), "연주끝초": round(END, 2),
           "3번": {"음": round(12 / BAR, 4), "연주시작": round(IN3, 2)}, "코드": LOG}, open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("길이", TOTAL, "초 →", out)
