"""「안뜰의 오후」 — 스페인 민요풍으로 새로 지은 기타 연주곡 (사용자 2026-12-05 '스페인 민요스타일 연주곡', 산 미겔 안뜰 무대용)
   가단조 3/4(쿵-짝-짝), 안달루시아 내림 화음(Am→G→F→E), 가운데는 밝은 다장조, 긴 음은 트레몰로(잘게 되튕김), 악절 끝은 라스게아도(여러 줄을 차르륵 훑기). 약 1분
   사용: python 실사3D/스페인민요곡.py <결과.wav> [--빠르기 132] [--짧게(약 34초판)]   → <결과>.json 에 마디별 코드·시각"""
import sys, os, json
import numpy as np, soundfile as sf
a = sys.argv[1:]; out = a[0]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
BPM = float(opt("--빠르기", "132")); BEAT = 60 / BPM; SR = 44100; rng = np.random.default_rng(11)
_G = {}; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "고급기타.py"), encoding="utf-8").read(), _G)
pluck = _G["pluck_hq"]; hz = lambda n: 440 * 2 ** ((n - 69) / 12)
CH = {"Am": [45, 52, 57, 60, 64], "G": [43, 50, 55, 59, 62], "F": [41, 48, 53, 57, 60], "E": [40, 47, 52, 56, 59, 64], "C": [48, 52, 55, 60, 64], "G7": [43, 50, 53, 59, 62]}
a1 = [[(1,76),(.5,77),(.5,76),(.5,74),(.5,72)], [(2,76),(1,72)], [(1,74),(.5,76),(.5,74),(.5,72),(.5,71)], [(2,74),(1,71)]]
A = (["Am","Am","G","G","F","F","E","E"], a1 + [[(1,72),(.5,74),(.5,72),(.5,71),(.5,69)], [(2,72),(1,69)], [(1,71),(.5,72),(.5,71),(.5,69),(.5,68)], [(3,71)]])
A2 = (["Am","Am","G","G","F","E","Am","Am"], a1 + [[(1,72),(.5,74),(.5,72),(.5,71),(.5,69)], [(1,68),(1,71),(1,74)], [(1,72),(.5,71),(.5,69),(1,76)], [(3,69)]])
B = (["C","C","G7","G7","G7","G7","C","E"], [[(1,79),(1,76),(1,72)], [(1.5,76),(.5,77),(1,79)], [(1,77),(1,74),(1,71)], [(1.5,74),(.5,76),(1,77)],
     [(1,79),(.5,77),(.5,74),(1,71)], [(1,74),(1,77),(1,74)], [(1,76),(.5,72),(.5,76),(1,79)], [(1,80),(1,76),(1,71)]])
A3 = (A2[0], [[(.5,76),(.25,77),(.25,76),(.5,74),(.5,72),(.5,74),(.5,76)], [(2,76),(1,72)], [(.5,74),(.25,76),(.25,74),(.5,72),(.5,71),(.5,72),(.5,74)], [(2,74),(1,71)]] + A2[1][4:])
CODA = (["Am","G","F","E","Am"], [[(1,76),(1,72),(1,69)], [(1,74),(1,71),(1,67)], [(1,72),(1,69),(1,65)], [(1,71),(1,68),(1,64)], [(3,69)]])
INTRO = (["Am","Am","E","E"], [[], [], [], []])
SONG = [("전주", INTRO, 0.8), ("가", A, 0.85), ("가2", A2, 0.95), ("나", B, 1.0), ("가3", A3, 1.0), ("끝", CODA, 1.1)]
if "--짧게" in a: SONG = [x for x in SONG if x[0] not in ("나", "가3")]   # 약 34초판 (사용자 2026-12-06 '30초 수준'): 전주 → 가 → 가2 → 끝
NB = sum(len(s[1][0]) for s in SONG); TOTAL = NB * 3 * BEAT + 4.0; mix = np.zeros(int(SR * TOTAL) + SR)
def put(t, sig):
    i = max(0, int(t * SR)); k = min(len(sig), len(mix) - i)
    if k > 0: mix[i:i + k] += sig[:k]
def strum(t, tones, amp, up=False, gap=0.014, dur=1.6):               # 여러 줄을 차례로 훑음
    for j, n in enumerate(tones[::-1] if up else tones): put(t + j * gap, pluck(hz(n), dur, amp * (0.9 if up else 1.0), 0.5))
def rasgueado(t, tones, amp):                                          # 차르륵: 손가락 넷이 잇달아 내려치고 엄지가 올려침
    for j in range(4): strum(t + j * 0.085, tones, amp * (0.55 + 0.15 * j), gap=0.006, dur=1.2)
    strum(t + 4 * 0.085, tones, amp * 0.8, up=True, gap=0.006, dur=1.8)
LOG = []; bar = 0
for name, (chords, mel), dyn in SONG:
    for i, c in enumerate(chords):
        t0 = bar * 3 * BEAT; tones = CH[c]; LOG.append({"마디": bar + 1, "구간": name, "시작초": round(t0, 3), "코드": c}); last = i == len(chords) - 1
        if name == "전주" or (name == "끝" and i < 4) or (last and name in ("가", "나")):       # 라스게아도 마디
            rasgueado(t0, tones, 0.26 * dyn); strum(t0 + 2 * BEAT, tones[1:], 0.2 * dyn, up=True)
            if name == "전주": strum(t0 + 1.5 * BEAT, tones[1:], 0.16 * dyn)
        elif name == "끝":
            strum(t0, tones, 0.34, gap=0.03, dur=4.0)
        else:                                                           # 쿵-짝-짝
            put(t0 + rng.normal(0.004, 0.003), pluck(hz(tones[0]), 2.2, 0.42 * dyn, 0.4))
            for b in (1, 2): strum(t0 + b * BEAT + max(0, rng.normal(0.004, 0.004)), tones[2:], 0.15 * dyn * (1.0 if b == 1 else 0.85), gap=0.01, dur=1.0)
            if name in ("나", "가3"): put(t0 + 2.5 * BEAT, pluck(hz(tones[1]), 0.8, 0.14 * dyn, 0.4))
        p = 0.0
        for d, n in (mel[i] if i < len(mel) else []):
            tt = t0 + p * BEAT + max(0, rng.normal(0.008, 0.005))
            if d >= 2:                                                  # 긴 음 = 트레몰로
                k = int(d * 4)
                for j in range(k): put(tt + j * BEAT / 4, pluck(hz(n), 0.9 if j < k - 1 else 2.0, (0.5 if j == 0 else 0.26 + 0.1 * j / k) * dyn, 0.32))
            else:
                put(tt, pluck(hz(n), min(d * BEAT + 0.7, 2.2), 0.52 * dyn * (1.08 if p == 0 else 1.0), 0.32))
                if name == "가3" and d >= 1: put(tt, pluck(hz(n - 12), 1.2, 0.2 * dyn, 0.4))
            p += d
        bar += 1
mix = _G["guitar_body"](mix); rev = np.zeros_like(mix)
for d, g in ((0.031, 0.22), (0.047, 0.18), (0.071, 0.14), (0.113, 0.1), (0.173, 0.07), (0.26, 0.05), (0.37, 0.035)):
    k = int(d * SR); rev[k:] += mix[:-k] * g
mix = (mix + rev)[: int(SR * TOTAL)]; mix = mix / np.abs(mix).max() * 0.85; f = int(2 * SR); mix[-f:] *= np.linspace(1, 0, f)
sf.write(out, np.stack([mix, mix], 1), SR)
json.dump({"곡": "안뜰의 오후", "박자": "3/4", "빠르기": BPM, "박초": BEAT, "코드": LOG}, open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("길이", round(len(mix) / SR, 1), "초 →", out)
