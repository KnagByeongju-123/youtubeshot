"""아르페지오 합주곡 생성기 — 기타 두 대: 2번 = 아르페지오 반주(엄지 베이스 + 손가락 펼침), 3번 = 주선율 (사용자 2026-12-06 '베이스와 메인으로' → 'B로' → '왈츠 생성기보다 아르페지오 생성기가 낫겠어')
   음악을 먼저 짓고, 음마다 '언제 · 어느 손가락 · 몇 번 줄'을 json 에 적음 → 기타샷.py --오른손 악보 --파트 2|3 으로 영상 손·줄 떨림이 악보를 그대로 따라감
   (예전 합주곡은 영상 손의 정해진 차례에 음을 끼워 맞춰 가락이 갑갑했음)
   사용: .supertonic_venv/bin/python 실사3D/아르페지오생성기.py <결과.wav> [옵션]  → <결과>.json
     --진행 "Am F C G | Am F E7 Am | F G C Am | Dm E7 Am Am"   한 칸 = 한 마디, 'Am/E7' = 마디 가운데서 바뀜
     --박자 3/4|4/4|6/8 (기본 3/4)   --빠르기 120 (4분음표, 6/8 은 8분음표 기준 ×3)   --반복 1   --전주 2 (2번 혼자 마디 수)
     --패턴 pimami(기본 p-i-m-a-m-i) | pimi | pami | pima | 집기(p+ima 함께 → i m) | 트래비스(엄지가 베이스 두 줄을 번갈아)
     --선율 자동(기본) | "E5 2, D5 1 | C5 3 | …"  (마디는 |, 음 길이는 박)   --씨앗 3 (자동 선율 바꾸기)   --곡 이름
   코드 모양: 기본 열린 코드(Am C G G7 D7 Dm E E7 Em F A7 C7 Bb Gm Cm). 줄 번호 0 = 1번 줄(높은 미) … 5 = 6번 줄
   --역할 "3,2,3,함께" (4마디 악절마다 가락을 맡는 사람, 나머지는 아르페지오, 함께 = 3번 가락 + 2번 아래 3도 화음) · 가락 음역 레4~솔5, 6번 줄 낮은 베이스는 한 옥타브 위로(두 기타 음역을 가깝게)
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
      "Bb": [None, 46, 53, 58, 62, 65], "Gm": [43, 50, 55, 58, 62, 67], "Cm": [None, 48, 55, 60, 63, 67], "D": [None, None, 50, 57, 62, 66], "A": [None, 45, 52, 57, 61, 64],
      # CCM 에 흔한 열린 울림 코드 (사용자 2026-12-06 'CCM 느낌으로'): 2·1번 줄에 레·솔을 걸어 두는 G 계열
      "Cadd9": [None, 48, 52, 55, 62, 64], "Em7": [40, 47, 52, 55, 62, 67], "Gs": [43, 47, 50, 55, 62, 67], "Dsus4": [None, None, 50, 57, 62, 67],
      "Am7": [None, 45, 52, 55, 60, 64], "Dsus2": [None, None, 50, 57, 62, 64], "Asus4": [None, 45, 52, 57, 62, 64]}
SHAPE = {"G": "G7", "E": "E7", "Em": "E7", "A7": "Am", "A": "Am", "D": "D7", "Cadd9": "C", "Em7": "E7", "Gs": "G7", "Dsus4": "D7", "Am7": "Am", "Dsus2": "D7", "Asus4": "Am"}                # 영상 왼손 모양 이름(기타샷 CHORD_SHAPES 에 있는 것)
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
TR = {"2": T2, "3": T1}
def sstr(n):                                                                  # 음 → 첫 자리 줄 (0 = 1번 줄)
    for s_, lo in ((0, 64), (1, 59), (2, 55), (3, 50), (4, 45)):
        if n >= lo: return s_
    return 5
# ── 역할: 4마디 악절마다 누가 가락을 맡는지 (사용자 2026-12-06 '2번, 3번 골고루 멜로디 및 리듬') — 나머지 사람은 아르페지오, '함께' = 3번 가락 + 2번 아래 3도 화음
ROLES = [r.strip() for r in opt("--역할", "3,2,3,함께").split(",")]
def role(b): return ROLES[((b - NI) // 4) % len(ROLES)] if b >= NI else None
toks = PATS.get(PAT, PAT).split(); STEP = UNITS * SUB                          # 마디 안 8분음표 칸 수
def arp(part, b, c1, c2, quiet=1.0):
    """아르페지오 한 마디: 엄지 베이스(낮은 6번 줄 미·파·솔은 한 옥타브 올려 두 기타 음역을 가깝게) + 손가락 펼침"""
    for j in range(STEP):
        x = j / SUB; c = c2 if (c2 and x >= UNITS / 2) else c1; tok = toks[j % len(toks)]; bs = bass_str(c); d = dyn(b, int(x)) * quiet
        if j == 0 and tok[0] not in "pP": tok = "p" + tok
        for ch in tok:
            if ch in "pP":
                s = bs if (ch == "p" or bs == 0) else (bs - 1 if bs >= 4 else bs)
                if ch == "p" and j > 0 and (j % len(toks)) == 0 and (b % 2): s = max(3, bs - 1) if bs >= 4 else bs
                n = sv(c, s)
                if n < 45: n += 12; s = sstr(n)                              # 아주 낮은 베이스는 한 옥타브 위로 (음역 차이 줄임)
                play(TR[part], part, T(b, x), n, "Thumb", s, 1.8, 0.62 * d * (1.0 if j == 0 else 0.8), 0.34)
            else:
                s = FS[ch]; play(TR[part], part, T(b, x) + (0.004 if len(tok) > 1 else 0), sv(c, s), FN[ch], s, 1.2, 0.30 * d, 0.48, 0.9)
def scale_for(c):
    root = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[tonic[0]] + (-1 if "b" in tonic[1:2] else 0)
    minor = tonic.endswith("m") and not tonic.endswith("sm"); steps = (0, 2, 3, 5, 7, 8, 10) if minor else (0, 2, 4, 5, 7, 9, 11)
    pcs = {(root + s_) % 12 for s_ in steps} | {n % 12 for n in VO[c] if n is not None}
    if minor and c in ("E", "E7", "A7", "D7", "G7"): pcs -= {(root + 10) % 12}     # 단조 딸림화음에선 이끔음
    return sorted(pcs)
RHY = {3: [[2, 1], [1, 1, 1], [1.5, .5, 1], [1, 2]], 4: [[2, 2], [1, 1, 2], [1.5, .5, 1, 1], [2, 1, 1], [1, 1, 1, 1]], 6: [[3, 3], [2, 1, 3], [3, 2, 1], [2, 1, 2, 1]]}
END_RHY = {3: [3], 4: [4], 6: [6]}
LO, HI = 62, 79                                                               # 가락 음역: 레4~솔5 (예전 66~86 은 반주와 너무 멀었음)
def auto_melody():
    mel = []; cur = 69 if tonic.endswith("m") else 72
    for b in range(NI, NB - 1):
        cn = SONG[b].rstrip("!"); c1, c2 = (cn.split("/") + [None])[:2]; ph = (b - NI) % 4; last_bar = b == NB - 2
        rh = END_RHY[UNITS] if (ph == 3 and not last_bar and rng.random() < 0.55) or last_bar else RHY[UNITS][rng.integers(len(RHY[UNITS]))]
        bar = []; x = 0.0
        for k, ln in enumerate(rh):
            c = c2 if (c2 and x >= UNITS / 2) else c1; chord_pc = {n % 12 for n in VO[c] if n is not None}
            if k == 0 or ln >= 2:
                cands = [n for n in range(LO, HI + 1) if n % 12 in chord_pc]
                tgt = cur + rng.choice([-4, -2, 2, 3, 4]) if not last_bar else cur
                tgt += 2 if cur < 65 else -2 if cur > 76 else 0
                if last_bar: cands = [n for n in range(LO, HI + 1) if n % 12 == m(tonic[0] + ("b" if tonic[1:2] == "b" else "#" if tonic[1:2] == "#" else "") + "4") % 12]
                cur = min(cands, key=lambda n: abs(n - tgt) + (0.5 if n == cur else 0))
            else:
                sc = scale_for(c); up = rng.random() < (0.3 if cur > 75 else 0.7 if cur < 65 else 0.5)
                n = cur + (1 if up else -1)
                while n % 12 not in sc: n += 1 if up else -1
                cur = min(max(n, LO), HI)
            bar.append((cur, ln)); x += ln
        mel.append(bar)
    return mel
if opt("--선율", "자동") == "자동": MEL = auto_melody()
else:
    MEL = [[(m(t_.split()[0]), float(t_.split()[1])) for t_ in seg.split(",") if t_.strip() and t_.split()[0] != "r"] for seg in opt("--선율", "").split("|")]
ALT = {"2": 0, "3": 0}
def mel_note(part, b, x, n, ln, amp=0.60, last=False):
    s_ = sstr(n)
    f_ = ("Index", "Middle")[ALT[part] % 2] if s_ == 0 else ("Middle" if s_ == 1 else "Index" if s_ == 2 else "Thumb"); ALT[part] += s_ == 0
    dsec = T(b, x + ln) - T(b, x); t_ = T(b, x) + rng.normal(0, 0.005)
    put(TR[part], t_, pluck(hz(n), dsec * (3.5 if last else 1.0) + 0.35, amp * dyn(b, int(x)) * (1.06 if ln >= 2 else 1.0), 0.60, sustain=1.4 if last else 1.15))
    SC[part].append([round(t_, 4), f_, s_, int(n)])
def third_below(n, c):
    sc = scale_for(c)
    for d_ in (3, 4, 5):
        if (n - d_) % 12 in sc and d_ != 5 or d_ == 5: return n - d_
for b, cn in enumerate(SONG):
    fin = cn.endswith("!"); cn = cn.rstrip("!"); c1, c2 = (cn.split("/") + [None])[:2]
    LOG.append({"시작초": round(T(b, 0), 3), "코드": SHAPE.get(c1, c1)})
    if c2: LOG.append({"시작초": round(T(b, UNITS / 2), 3), "코드": SHAPE.get(c2, c2)})
    if fin:                                                                   # 끝: 둘이 함께 — 2번은 엄지부터 훑어 올리고 3번은 높은 세 줄
        ss = [s for s in range(5, -1, -1) if sv(c1, s) is not None]
        for j, s in enumerate(ss): play(T2, "2", T(b, 0) + 0.06 * j, sv(c1, s), "Thumb" if s >= 3 else FN["ima"[2 - s]], s, 4.0, 0.40 - 0.03 * j, 0.42, 1.5)
        for j, s in enumerate((2, 1, 0)): play(T1, "3", T(b, 0) + 0.12 + 0.07 * j, sv(c1, s) + 12 if sv(c1, s) + 12 <= 79 else sv(c1, s), FN["ima"[2 - s]], s, 4.0, 0.36, 0.5, 1.5)
        continue
    r_ = role(b)
    if r_ is None: arp("2", b, c1, c2); continue                              # 전주: 2번 혼자
    bar = MEL[b - NI] if b - NI < len(MEL) else []; lastb = b == NB - 2
    if r_ == "함께":                                                          # 3번 가락 + 2번 아래 3도 화음(같은 리듬, 마디 첫 박엔 엄지 베이스도)
        x = 0.0
        for n, ln in bar:
            c = c2 if (c2 and x >= UNITS / 2) else c1
            mel_note("3", b, x, n, ln, last=lastb and x + ln >= UNITS); mel_note("2", b, x, third_below(n, c), ln, amp=0.42, last=lastb and x + ln >= UNITS); x += ln
        n0 = sv(c1, bass_str(c1)); n0 += 12 if n0 < 45 else 0
        play(T2, "2", T(b, 0) + 0.01, n0, "Thumb", sstr(n0), 1.8, 0.55 * dyn(b, 0), 0.34)
    else:
        ap = "2" if r_ == "3" else "3"; x = 0.0
        for n, ln in bar: mel_note(r_, b, x, n, ln, last=lastb and x + ln >= UNITS); x += ln
        arp(ap, b, c1, c2)
g1, g2 = _G["guitar_body"](T1), _G["guitar_body"](T2)
mix = np.stack([g1 * 0.82 + g2 * 0.48, g1 * 0.48 + g2 * 0.82], 1)                  # 3번 왼쪽 · 2번 오른쪽 (가락이 오가면 소리도 좌우로 오감)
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
           "3번": {"연주시작": round(SC["3"][0][0] - 0.3, 2) if SC["3"] else 0}, "역할": ROLES, "코드": LOG, "악보": SC},
          open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(f"{METER} {PAT} 빠르기 {BPM:.0f} · {NB}마디 {TOTAL:.1f}초 · 음 2번 {len(SC['2'])} 3번 {len(SC['3'])} · {_pl.Meter(SR).integrated_loudness(y):.1f} LUFS → {out}")
