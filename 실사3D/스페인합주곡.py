"""「햇살 룸바」 — 경쾌한 스페인풍 기타 두 대 합주 (새로 지음, 사용자 2026-12-06 '경쾌한 스페인풍, 기타 두 대 합주로')
   4/4 룸바 플라멩카(빠르기 120): 기타 2 = 룸바 긁기(쿵-차르륵 + 몸통 치는 '탁' 골페), 기타 1 = 가락(빠른 피카도 달리기)
   구성 16마디 약 35초: 전주(기타 2 혼자 → 기타 1 들어옴) · 가(Am-G-F-E, 기타 1 가락) · 가'(한 옥타브 위 변주) ·
   나(Dm-Am-E7-Am, 역할 바꿈: 기타 2 낮은 가락 + 기타 1 가벼운 긁기) · 끝(둘이 같이 내달린 뒤 차르륵 · 탁 · 쾅)
   기타 1 은 왼쪽, 기타 2 는 오른쪽에서 들림(두 사람 합주)
   사용: python 실사3D/스페인합주곡.py <결과.wav> [--빠르기 120]  → <결과>.json 에 마디별 코드·시각(기타샷 --코드표 용, G→G7·E→E7)"""
import sys, os, json
import numpy as np, soundfile as sf
a = sys.argv[1:]; out = a[0]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
BPM = float(opt("--빠르기", "120")); BEAT = 60 / BPM; BAR = 4 * BEAT; SR = 44100; rng = np.random.default_rng(7)
_G = {}; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "고급기타.py"), encoding="utf-8").read(), _G)
pluck = _G["pluck_hq"]; hz = lambda n: 440 * 2 ** ((n - 69) / 12)
CH = {"Am": [45, 52, 57, 60, 64], "G": [43, 47, 50, 55, 59, 67], "F": [41, 48, 53, 57, 60, 65], "E": [40, 47, 52, 56, 59, 64],
      "Dm": [50, 57, 62, 65], "E7": [40, 47, 50, 56, 59, 64]}
NBAR = 16; TOTAL = NBAR * BAR + 3.5
T1 = np.zeros(int(SR * TOTAL) + SR); T2 = np.zeros_like(T1); PERC = np.zeros_like(T1)
def put(tr, t, sig):
    i = max(0, int(t * SR)); k = min(len(sig), len(tr) - i)
    if k > 0: tr[i:i + k] += sig[:k]
def strum(tr, t, tones, amp, up=False, gap=0.012, dur=1.4, mute=0.0):
    for j, n in enumerate(tones[::-1] if up else tones):
        s = pluck(hz(n), dur, amp * (0.85 if up else 1.0), 0.55)
        if mute: s = s[: int(mute * 6 * SR)] * np.exp(-np.arange(min(len(s), int(mute * 6 * SR))) / (mute * SR))   # 손바닥으로 눌러 짧게
        put(tr, t + j * gap, s)
def golpe(t, amp):                                                       # 몸통을 손가락으로 '탁'
    m = int(0.09 * SR); n_ = rng.standard_normal(m) * np.exp(-np.arange(m) / (0.012 * SR))
    body = np.sin(2 * np.pi * 180 * np.arange(m) / SR) * np.exp(-np.arange(m) / (0.03 * SR))
    put(PERC, t, (n_ * 0.5 + body) * amp)
def rasg(tr, t, tones, amp):                                             # 차르륵 (네 손가락 잇달아)
    for j in range(4): strum(tr, t + j * 0.035, tones, amp * (0.5 + 0.15 * j), gap=0.005, dur=1.0)
def rumba(tr, t0, tones, amp, light=False):
    """한 마디 룸바: 1(쿵·아래) 1&(위) 2(탁+눌러 긁기) 2&(위) 3(아래) 3&(위) 4(탁+눌러 긁기) 4&(위)"""
    sw = lambda k: t0 + k * BEAT / 2 + max(0, rng.normal(0.004, 0.003))
    if not light: rasg(tr, sw(0), tones, amp * 0.9)
    else: strum(tr, sw(0), tones, amp)
    strum(tr, sw(1), tones[2:], amp * 0.55, up=True, gap=0.008, dur=0.8)
    golpe(sw(2), amp * (0.9 if not light else 0.55)); strum(tr, sw(2), tones, amp * 0.6, gap=0.006, mute=0.035)
    strum(tr, sw(3), tones[2:], amp * 0.5, up=True, gap=0.008, dur=0.8)
    strum(tr, sw(4), tones, amp * 0.85, gap=0.010)
    strum(tr, sw(5), tones[2:], amp * 0.5, up=True, gap=0.008, dur=0.8)
    golpe(sw(6), amp * (0.9 if not light else 0.55)); strum(tr, sw(6), tones, amp * 0.6, gap=0.006, mute=0.035)
    strum(tr, sw(7), tones[2:], amp * 0.55, up=True, gap=0.008, dur=0.8)
def melody(tr, t0, notes, amp, bright=0.45, oct_dbl=False):
    p = 0.0
    for d, n in notes:
        if n:
            tt = t0 + p * BEAT + max(0, rng.normal(0.005, 0.003)); acc = 1.12 if abs(p - round(p)) < 1e-6 else 0.95
            put(tr, tt, pluck(hz(n), min(d * BEAT + 0.5, 2.0), amp * acc, bright))
            if oct_dbl: put(tr, tt, pluck(hz(n - 12), min(d * BEAT + 0.4, 1.6), amp * 0.35, 0.35))
        p += d
R = lambda *ns: [(0.25, n) for n in ns]                                  # 16분음 달리기(피카도)
A = [("Am", [(.5, 76), (.5, 77), (.5, 76), (.5, 74), (1, 72), (1, 76)]),
     ("G",  [(.5, 74), (.5, 76), (.5, 74), (.5, 72), (1, 71), (1, 74)]),
     ("F",  [(.5, 72), (.5, 74), (.5, 72), (.5, 71), (1, 69), (1, 72)]),
     ("E",  R(71, 72, 71, 69) + [(.5, 68), (.5, 71), (2, 76)])]
A2 = [("Am", [(1, 81), (.5, 79), (.5, 77), (.5, 76), (.5, 77), (1, 76)]),
      ("G",  [(1, 79), (.5, 77), (.5, 76), (.5, 74), (.5, 76), (1, 74)]),
      ("F",  [(1, 77), (.5, 76), (.5, 74), (.5, 72), (.5, 74), (1, 72)]),
      ("E",  R(71, 72, 74, 76, 77, 76, 74, 72) + [(1, 68), (1, 76)])]
B = [("Dm", [(1, 62), (.5, 65), (.5, 69), (1, 67), (1, 65)]),
     ("Am", [(1, 64), (.5, 60), (.5, 64), (1, 69), (1, 67)]),
     ("E7", [(.5, 68), (.5, 69), (.5, 71), (.5, 74), (1, 72), (1, 71)]),
     ("Am", [(1, 69), (1, 64), (2, 69)])]
B_ANS = [[(3, None)] + R(77, 76, 74, 72), [(3, None)] + R(76, 74, 72, 71), [(3, None)] + R(74, 72, 71, 68), [(2, None), (.5, 76), (.5, 77), (1, 76)]]   # 기타 1 이 마디 끝에 대답
LOG = []
def log(t, c, part): LOG.append({"시작초": round(t, 3), "코드": {"G": "G7", "E": "E7"}.get(c, c), "구간": part})
bar = 0
# 전주 2마디: 기타 2 룸바 혼자, 두 번째 마디 끝에 기타 1 이 달려 들어옴
for i in range(2):
    t0 = bar * BAR; log(t0, "Am", "전주"); rumba(T2, t0, CH["Am"], 0.30)
    if i == 1: melody(T1, t0, [(2, None)] + R(64, 65, 68, 69, 71, 72, 74, 76), 0.42)
    bar += 1
for part, sec, dyn in (("가", A, 0.9), ("가2", A2, 1.0)):
    for c, mel in sec:
        t0 = bar * BAR; log(t0, c, part); rumba(T2, t0, CH[c], 0.30 * dyn); melody(T1, t0, mel, 0.50 * dyn, oct_dbl=(part == "가2")); bar += 1
for k, (c, mel) in enumerate(B):                                         # 나: 역할 바꿈
    t0 = bar * BAR; log(t0, c, "나"); rumba(T1, t0, CH[c], 0.22, light=True); melody(T2, t0, mel, 0.55, bright=0.35); melody(T1, t0, B_ANS[k], 0.36); bar += 1
# 끝 2마디: 둘이 같이 내달림(F→E) → 차르륵 · 탁 · 마지막 Am
t0 = bar * BAR; log(t0, "F", "끝"); log(t0 + 2 * BEAT, "E", "끝")
run = R(77, 76, 74, 72, 71, 69, 68, 69, 71, 72, 74, 76, 77, 76, 74, 72)
melody(T1, t0, run, 0.48); melody(T2, t0, [(.25, n - 12) for _, n in run], 0.40, bright=0.35)
rasg(T2, t0, CH["F"], 0.22); rasg(T1, t0 + 2 * BEAT, CH["E"], 0.20); rasg(T2, t0 + 2 * BEAT, CH["E"], 0.22); bar += 1
t0 = bar * BAR; log(t0, "Am", "끝")
for tr in (T1, T2): rasg(tr, t0, CH["Am"], 0.34)
golpe(t0 + BEAT, 0.9); golpe(t0 + 1.5 * BEAT, 0.7)
for tr in (T1, T2): strum(tr, t0 + 2 * BEAT, CH["Am"] + [69], 0.40, gap=0.004, dur=3.0)
melody(T1, t0 + 2 * BEAT, [(2, 81)], 0.45)
# 섞기: 몸통 울림 → 기타 1 왼쪽·기타 2 오른쪽 → 방 울림
g1, g2 = _G["guitar_body"](T1), _G["guitar_body"](T2)
L = g1 * 0.72 + g2 * 0.42 + PERC * 0.5; Rt = g1 * 0.42 + g2 * 0.72 + PERC * 0.5
def room(x):
    y = x.copy()
    for d, g in ((0.029, 0.20), (0.043, 0.16), (0.067, 0.12), (0.109, 0.08), (0.167, 0.05), (0.25, 0.035)):
        k = int(d * SR); y[k:] += x[:-k] * g
    return y
L, Rt = room(L), room(Rt); n = int(SR * TOTAL); mix = np.stack([L[:n], Rt[:n]], 1)
mix = mix / np.abs(mix).max() * 0.88; f = int(1.5 * SR); mix[-f:] *= np.linspace(1, 0, f)[:, None]
sf.write(out, mix, SR)
json.dump({"곡": "햇살 룸바", "박자": "4/4", "빠르기": BPM, "박초": BEAT, "길이초": round(NBAR * BAR + 3.0, 1), "아르페지오_초당": 6.0, "코드": LOG},
          open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("길이", round(n / SR, 1), "초 →", out)
