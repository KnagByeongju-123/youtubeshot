"""아르페지오 합주곡 생성기 — 기타 두 대: 2번 = 아르페지오 반주(엄지 베이스 + 손가락 펼침), 3번 = 주선율 (사용자 2026-12-06 '베이스와 메인으로' → 'B로' → '왈츠 생성기보다 아르페지오 생성기가 낫겠어')
   음악을 먼저 짓고, 음마다 '언제 · 어느 손가락 · 몇 번 줄'을 json 에 적음 → 기타샷.py --오른손 악보 --파트 2|3 으로 영상 손·줄 떨림이 악보를 그대로 따라감
   (예전 합주곡은 영상 손의 정해진 차례에 음을 끼워 맞춰 가락이 갑갑했음)
   사용: .supertonic_venv/bin/python 실사3D/아르페지오생성기.py <결과.wav> [옵션]  → <결과>.json
     --진행 "Am F C G | Am F E7 Am | F G C Am | Dm E7 Am Am"   한 칸 = 한 마디, 'Am/E7' = 마디 가운데서 바뀜
     --박자 3/4|4/4|6/8 (기본 3/4)   --빠르기 120 (4분음표, 6/8 은 8분음표 기준 ×3)   --반복 1   --전주 2 (2번 혼자 마디 수)
     --패턴 pimami(기본 p-i-m-a-m-i) | pimi | pami | pima | 집기(p+ima 함께 → i m) | 트래비스(엄지가 베이스 두 줄을 번갈아)
     --선율 자동(기본) | "E5 2, D5 1 | C5 3 | …"  (마디는 |, 음 길이는 박)   --씨앗 3 (자동 선율 바꾸기)   --곡 이름
   코드 모양: 기본 열린 코드(Am C G G7 D7 Dm E E7 Em F A7 C7 Bb Gm Cm). 줄 번호 0 = 1번 줄(높은 미) … 5 = 6번 줄
   표현: 4마디 셈여림 물결 · 첫 박 강세 · 악절 끝 살짝 늦춤 · 끝 4마디 점점 느리게 · ±6ms 사람 손 · 홀 울림 · 유튜브 -14 LUFS"""
import sys, os, json
import numpy as np, soundfile as sf
from scipy.signal import fftconvolve
a = sys.argv[1:]; out = a[0]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
SR = 44100; SEED = int(opt("--씨앗", "3")); rng = np.random.default_rng(SEED)
_G = {}; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "고급기타.py"), encoding="utf-8").read(), _G)
pluck = _G["pluck_hq"]; hz = lambda n: 440 * 2 ** ((n - 69) / 12)
NN = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
def m(s):
    n = NN[s[0]]; i = 1
    while s[i] in "#b": n += 1 if s[i] == "#" else -1; i += 1
    return n + 12 * (int(s[i:]) + 1)
# 열린 코드 소리 (6번 줄 → 1번 줄, None = 안 침)
VO = {"Am": [None, 45, 52, 57, 60, 64], "C": [None, 48, 52, 55, 60, 64], "G": [43, 47, 50, 55, 59, 67], "G7": [43, 47, 50, 55, 59, 65],
      "D7": [None, None, 50, 57, 60, 66], "Dm": [None, None, 50, 57, 62, 65], "E": [40, 47, 52, 56, 59, 64], "E7": [40, 47, 50, 56, 59, 64],
      "Em": [40, 47, 52, 55, 59, 64], "F": [41, 48, 53, 57, 60, 65], "A7": [None, 45, 52, 55, 61, 64], "C7": [None, 48, 52, 58, 60, 64],
      "Bb": [None, 46, 53, 58, 62, 65], "Gm": [43, 50, 55, 58, 62, 67], "Cm": [None, 48, 55, 60, 63, 67], "D": [None, None, 50, 57, 62, 66], "A": [None, 45, 52, 57, 61, 64]}
SHAPE = {"G": "G7", "E": "E7", "Em": "E7", "A7": "Am", "A": "Am", "D": "D7"}                # 영상 왼손 모양 이름(기타샷 CHORD_SHAPES 에 있는 것)
def sv(c, s): return VO[c][5 - s]                                             # 줄 s(0=1번 줄)의 음
def bass_str(c): return max(s for s in range(6) if sv(c, s) is not None)
METER = opt("--박자", "3/4"); UNITS = {"3/4": 3, "4/4": 4, "6/8": 6}[METER]       # 마디당 박(6/8 은 8분음표 6개)
BPM = float(opt("--빠르기", "120")); Q0 = 60 / BPM / (2 if METER == "6/8" else 1)   # 6/8: 한 '박' = 8분음표
SUB = 1 if METER == "6/8" else 2                                              # 반주는 8분음표 (6/8 은 박 = 8분음표)
PAT = opt("--패턴", "pimami")
PATS = {"pimami": "p i m a m i", "pimi": "p i m i", "pami": "p a m i", "pima": "p i m a", "집기": "pima i m", "트래비스": "p i P m"}
FS = {"i": 2, "m": 1, "a": 0}; FN = {"p": "Thumb", "P": "Thumb", "i": "Index", "m": "Middle", "a": "Ring"}
bars = []
for _ in range(int(opt("--반복", "1"))):
    bars += [x.split() for x in opt("--진행", "Am F C G | Am F E7 Am | F G C Am | Dm E7 Am Am").split("|")]
bars = [c for bar in bars for c in bar]                                       # 한 칸 = 한 마디 ('Am/E7' 은 가운데서 바뀜)
NI = int(opt("--전주", "2")); SONG = bars[:NI] + bars                         # 전주 = 2번 혼자 첫 마디들
tonic = bars[-1].split("/")[-1]; SONG.append(tonic + "!")                      # 마지막: 으뜸화음 한 번 길게
NB = len(SONG)
def beat_len(b, k):
    s = 1.0
    if b > NI and (b - NI) % 4 == 3 and k >= UNITS - 1: s *= 1.06            # 4마디 악절 끝 살짝 늦춤
    if b >= NB - 4: s *= 1.0 + 0.045 * (b - (NB - 4) + k / UNITS) ** 1.3
    return Q0 * s
BT = [0.0]
for b in range(NB):
    for k in range(UNITS): BT.append(BT[-1] + beat_len(b, k))
def T(b, x):
    x = min(x, UNITS); i = b * UNITS + int(x); i = min(i, len(BT) - 2); f = x - (i - b * UNITS); return BT[i] + f * (BT[i + 1] - BT[i])
TOTAL = BT[-1] + 3.0
T1 = np.zeros(int(SR * TOTAL) + SR); T2 = np.zeros_like(T1); SC = {"2": [], "3": []}; LOG = []
def put(tr, t, s):
    i = max(0, int(t * SR)); k = min(len(s), len(tr) - i); tr[i:i + k] += s[:k]
def dyn(b, x): return (0.88 + 0.12 * np.sin(np.pi * (((b - NI) % 4) + x / UNITS) / 4)) * (1.12 if x == 0 else 1.0)
def play(tr, part, t, n, f_, s_, dur, amp, br, sus=1.0):
    t += rng.normal(0, 0.006); put(tr, t, pluck(hz(n), dur, amp, br, sustain=sus)); SC[part].append([round(t, 4), f_, s_, int(n)])
# ── 2번: 아르페지오 반주
toks = PATS.get(PAT, PAT).split(); STEP = UNITS * SUB                          # 마디 안 8분음표 칸 수
for b, cn in enumerate(SONG):
    fin = cn.endswith("!"); cn = cn.rstrip("!"); c1, c2 = (cn.split("/") + [None])[:2]
    LOG.append({"시작초": round(T(b, 0), 3), "코드": SHAPE.get(c1, c1)})
    if c2: LOG.append({"시작초": round(T(b, UNITS / 2), 3), "코드": SHAPE.get(c2, c2)})
    if fin:                                                                   # 끝: 엄지부터 천천히 훑어 올림
        c = c1; ss = [s for s in range(5, -1, -1) if sv(c, s) is not None]
        for j, s in enumerate(ss): play(T2, "2", T(b, 0) + 0.06 * j, sv(c, s), "Thumb" if s >= 3 else FN["ima"[2 - s] if s <= 2 else "p"], s, 4.0, 0.42 - 0.03 * j, 0.42, 1.5)
        continue
    for j in range(STEP):
        x = j / SUB; c = c2 if (c2 and x >= UNITS / 2) else c1; tok = toks[j % len(toks)]; bs = bass_str(c); d = dyn(b, int(x))
        if j == 0 and tok[0] not in "pP": tok = "p" + tok                    # 마디 첫 칸은 언제나 베이스
        for ch in tok:
            if ch in "pP":
                s = bs if (ch == "p" or bs == 0) else (bs - 1 if bs >= 4 else bs)   # P = 엇갈린 베이스(한 줄 위)
                if ch == "p" and j > 0 and (j % len(toks)) == 0 and (b % 2): s = max(3, bs - 1) if bs >= 4 else bs   # 같은 마디 둘째 바퀴는 5음 쪽 줄
                play(T2, "2", T(b, x), sv(c, s), "Thumb", s, 2.0, 0.85 * d * (1.0 if j == 0 else 0.8), 0.32)
            else:
                s = FS[ch]; play(T2, "2", T(b, x) + (0.004 if len(tok) > 1 else 0), sv(c, s), FN[ch], s, 1.2, 0.30 * d, 0.48, 0.9)
# ── 3번: 주선율
def scale_for(c):
    root = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[tonic[0]] + (-1 if "b" in tonic[1:2] else 0)
    minor = tonic.endswith("m"); steps = (0, 2, 3, 5, 7, 8, 10) if minor else (0, 2, 4, 5, 7, 9, 11)
    pcs = {(root + s_) % 12 for s_ in steps} | {n % 12 for n in VO[c] if n is not None}
    if minor and c in ("E", "E7", "A7", "D7", "G7"): pcs -= {(root + 10) % 12}     # 단조 딸림화음에선 이끔음
    return sorted(pcs)
RHY = {3: [[2, 1], [1, 1, 1], [1.5, .5, 1], [1, 2]], 4: [[2, 2], [1, 1, 2], [1.5, .5, 1, 1], [2, 1, 1], [1, 1, 1, 1]], 6: [[3, 3], [2, 1, 3], [3, 2, 1], [2, 1, 2, 1]]}
END_RHY = {3: [3], 4: [4], 6: [6]}
def auto_melody():
    mel = []; cur = 72 if tonic.endswith("m") else 76
    for b in range(NI, NB - 1):
        cn = SONG[b].rstrip("!"); c1, c2 = (cn.split("/") + [None])[:2]; ph = (b - NI) % 4; last_bar = b == NB - 2
        rh = END_RHY[UNITS] if (ph == 3 and not last_bar and rng.random() < 0.55) or last_bar else RHY[UNITS][rng.integers(len(RHY[UNITS]))]
        bar = []; x = 0.0
        for k, ln in enumerate(rh):
            c = c2 if (c2 and x >= UNITS / 2) else c1; chord_pc = {n % 12 for n in VO[c] if n is not None}
            if k == 0 or ln >= 2:                                             # 박 머리·긴 음 = 화음 음(가까운 것, 위아래 흐름)
                cands = [n for n in range(66, 86) if n % 12 in chord_pc]
                tgt = cur + rng.choice([-4, -2, 2, 3, 5]) if not last_bar else cur
                if last_bar: cands = [n for n in range(66, 86) if n % 12 == m(tonic[:-1] + "4" if tonic.endswith("m") else tonic + "4") % 12]
                cur = min(cands, key=lambda n: abs(n - tgt) + (0.5 if n == cur else 0))
            else:                                                             # 짧은 음 = 음계 따라 한 걸음
                sc = scale_for(c); up = rng.random() < (0.35 if cur > 80 else 0.65 if cur < 70 else 0.5)
                n = cur + (1 if up else -1)
                while n % 12 not in sc: n += 1 if up else -1
                cur = n
            bar.append((cur, ln)); x += ln
        mel.append(bar)
    return mel
if opt("--선율", "자동") == "자동": MEL = auto_melody()
else:
    MEL = [[(m(t_.split()[0]), float(t_.split()[1])) for t_ in seg.split(",") if t_.strip() and t_.split()[0] != "r"] for seg in opt("--선율", "").split("|")]
def mstr(n):
    for s_, lo in ((0, 64), (1, 59), (2, 55)):
        if n >= lo: return s_
    return 3
alt = 0
for i, bar in enumerate(MEL):
    b = NI + i
    if b >= NB: break
    x = 0.0
    for n, ln in bar:
        s_ = mstr(n); f_ = ("Index", "Middle")[alt % 2] if s_ == 0 else ("Middle" if s_ == 1 else "Index" if s_ == 2 else "Thumb"); alt += s_ == 0
        last = b == NB - 2 and x + ln >= UNITS
        dsec = T(b, x + ln) - T(b, x)
        t_ = T(b, x) + rng.normal(0, 0.005); put(T1, t_, pluck(hz(n), dsec * (3.5 if last else 1.0) + 0.35, 0.62 * dyn(b, int(x)) * (1.06 if ln >= 2 else 1.0), 0.62, sustain=1.4 if last else 1.15))
        SC["3"].append([round(t_, 4), f_, s_, int(n)]); x += ln
g1, g2 = _G["guitar_body"](T1) * 1.5, _G["guitar_body"](T2) * 0.9
mix = np.stack([g1 * 0.80 + g2 * 0.50, g1 * 0.50 + g2 * 0.80], 1)                  # 3번 선율 왼쪽 · 2번 반주 오른쪽
n_ = int(2.6 * SR); ir = rng.standard_normal((n_, 2)) * np.exp(-np.arange(n_) / (0.5 * SR))[:, None]; ir[:int(0.025 * SR)] = 0
for d_, g_ in ((0.029, 0.5), (0.043, 0.4), (0.061, 0.3)): ir[int(d_ * SR)] += g_ * 40
wet = np.stack([fftconvolve(mix[:, c], ir[:, c])[: len(mix)] for c in range(2)], 1); wet *= np.abs(mix).max() / (np.abs(wet).max() + 1e-9)
y = (mix * 0.78 + wet * 0.30)[: int(SR * TOTAL)]; y = y / np.abs(y).max() * 0.89
fo = int(2.0 * SR); y[-fo:] *= np.linspace(1, 0, fo)[:, None]
import pyloudnorm as _pl
y = y * 10 ** ((-14 - _pl.Meter(SR).integrated_loudness(y)) / 20)
pk = 10 ** (-1 / 20); need = np.minimum(1, pk / np.maximum(np.abs(y).max(1), 1e-9)); w = int(0.005 * SR)
from scipy.ndimage import minimum_filter1d as _mf, uniform_filter1d as _uf
y = np.clip(y * np.minimum(_uf(_mf(need, size=8 * w + 1), size=4 * w + 1), 1)[:, None], -pk, pk)
sf.write(out, y.astype(np.float32), SR)
for k in SC: SC[k].sort()
json.dump({"곡": opt("--곡", "아르페지오 합주"), "박자": METER, "빠르기": BPM, "패턴": PAT, "진행": opt("--진행", ""), "박초": Q0, "길이초": round(TOTAL, 2),
           "아르페지오_초당": round(SUB / Q0, 3), "연주끝초": round(T(NB - 1, 0) + 0.5, 2), "마디시작초": [round(T(b, 0), 3) for b in range(NB)],
           "3번": {"연주시작": round(T(NI, 0) - 0.3, 2)}, "코드": LOG, "악보": SC},
          open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(f"{METER} {PAT} 빠르기 {BPM:.0f} · {NB}마디 {TOTAL:.1f}초 · 음 2번 {len(SC['2'])} 3번 {len(SC['3'])} · {_pl.Meter(SR).integrated_loudness(y):.1f} LUFS → {out}")
