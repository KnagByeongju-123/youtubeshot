"""「드림 트롯」 — 트로트 밴드 연주곡 (새로 지음, 사용자 2026-12-14 '트롯 연주곡을 만들어줘')
   밴드 = 트로트무대.py 의 다섯 연주자: 드럼 · 베이스 · 건반(오르간) · 일렉 기타 · 아코디언 + 주선율 색소폰(녹음)
   가단조, 빠르기 126, 4/4 '쿵짝' 두 박 리듬(큰북 1·3박, 작은북 2·4박, 하이햇 8분), 22마디 ≈ 42초
     전주 4마디(아코디언 가락) → A 8마디(색소폰) → B 8마디(색소폰, 더 높게) → 끝 2마디(색소폰·아코디언 함께, 크래시)
   소리: 드럼 = VCSL 실제 녹음(CC0, models/드럼소리_VCSL, 드럼소리.py 가 받아 둠) · 색소폰 = 아이오와 대학 녹음(색소폰녹음.py 가 받아 둠)
         · 베이스·기타 = 고급기타.py 의 줄 소리 · 오르간·아코디언 = 배음 합성(아코디언은 리드 세 개를 조금 어긋나게 = 뮤제트 떨림)
   색소폰 '꺾기'(트로트 꾸밈): 긴 음 시작을 반음 아래에서 밀어 올리고, 마디 끝 긴 음은 끝을 살짝 떨굼
   사용: .sd_venv/bin/python -X utf8 실사3D/트롯연주곡.py <결과.wav>  → <결과>.json (빠르기·마디 시각·악기별 치는 박 — 연주 영상 맞추기용)
         --악기따로 <폴더>: 악기별 wav 도 저장"""
import sys, os, glob, json, wave
import numpy as np, soundfile as sf

a = sys.argv[1:]; out = a[0]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
HERE = os.path.dirname(os.path.abspath(__file__)); MOD = os.path.join(HERE, "..", "models")
SR = 44100; BPM = 126; BEAT = 60 / BPM; BAR = 4 * BEAT; rng = np.random.default_rng(14)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
_G = {}; exec(open(os.path.join(HERE, "고급기타.py"), encoding="utf-8").read(), _G); pluck = _G["pluck_hq"]

# ── 악보 ── 음 = (마디 안 박, 길이(박), midi)   A4=69 C5=72 D5=74 E5=76 F5=77 G5=79 G#4=68 B4=71
CHORD = {"Am": (45, 52, (57, 60, 64)), "Dm": (38, 45, (57, 62, 65)), "E7": (40, 47, (56, 62, 64)), "F": (41, 48, (57, 60, 65)),
         "G": (43, 50, (55, 59, 62)), "C": (36, 43, (55, 60, 64))}          # (베이스 근음, 5음, 기타·오르간 화음)
PROG = ["Am", "Dm", "E7", "Am"] + ["Am", "Am", "Dm", "Am", "F", "E7", "Am", "Am"] + ["Dm", "Am", "G", "C", "F", "Dm", "E7", "Am"] + ["E7", "Am"]
ACC = {0: [(0, .5, 76), (.5, .5, 74), (1, .5, 72), (1.5, .5, 71), (2, 1, 69), (3, 1, 76)],        # 전주
       1: [(0, 1, 77), (1, .5, 76), (1.5, .5, 74), (2, 1, 74), (3, 1, 69)],
       2: [(0, .5, 71), (.5, .5, 72), (1, .5, 74), (1.5, .5, 76), (2, 1, 68), (3, 1, 71)],
       3: [(0, 2, 69), (2.5, .5, 64), (3, .5, 69), (3.5, .5, 71)],
       11: [(2, .5, 76), (2.5, .5, 74), (3, .5, 72), (3.5, .5, 71)],                               # 색소폰이 쉬는 곳 메움
       19: [(1, .5, 72), (1.5, .5, 74), (2, .5, 76), (2.5, .5, 77), (3, 1, 76)],
       20: [(0, 1, 72), (1, .5, 71), (1.5, .5, 69), (2, 1, 68), (3, 1, 64)], 21: [(0, 4, 64)]}      # 끝: 색소폰 아래 화음
SAX = {4: [(0, 1.5, 69), (1.5, .5, 72), (2, 2, 76)], 5: [(0, 1, 74), (1, .5, 72), (1.5, .5, 71), (2, 2, 69)],
       6: [(0, 1.5, 77), (1.5, .5, 76), (2, 1, 74), (3, 1, 69)], 7: [(0, 1, 72), (1, .5, 71), (1.5, .5, 69), (2, 2, 76)],
       8: [(0, 1, 77), (1, .5, 76), (1.5, .5, 74), (2, 2, 72)], 9: [(0, 1, 71), (1, .5, 72), (1.5, .5, 74), (2, 1, 76), (3, 1, 68)],
       10: [(0, 1, 69), (1, 1, 72), (2, .5, 71), (2.5, .5, 69), (3, 1, 68)], 11: [(0, 2, 69)],
       12: [(0, 1, 74), (1, 1.5, 77), (2.5, .5, 76), (3, 1, 74)], 13: [(0, 3, 76), (3, 1, 72)],
       14: [(0, 1, 74), (1, .5, 71), (1.5, .5, 74), (2, 2, 79)], 15: [(0, 1, 76), (1, 1, 79), (2, 1, 76), (3, 1, 72)],
       16: [(0, 2, 77), (2, 1, 76), (3, 1, 74)], 17: [(0, 1, 74), (1, .5, 76), (1.5, .5, 77), (2, 2, 69)],
       18: [(0, 1, 71), (1, 1, 74), (2, 1, 76), (3, 1, 68)], 19: [(0, 1, 69)],
       20: [(0, 1, 76), (1, .5, 74), (1.5, .5, 72), (2, 1, 71), (3, 1, 68)], 21: [(0, 4, 69)]}
NB = len(PROG); LEAD = 0.3; TOTAL = LEAD + NB * BAR + 3.5
def T(b, beat): return LEAD + b * BAR + beat * BEAT
TR = {k: np.zeros((int(TOTAL * SR), 2)) for k in ("드럼", "베이스", "기타", "건반", "아코디언", "색소폰")}
def put(k, t, s, g=1.0, pan=0.0):
    i = int(t * SR); s = s if s.ndim == 2 else np.stack([s * ((1 - pan) / 2) ** .5, s * ((1 + pan) / 2) ** .5], 1)
    m = min(len(s), len(TR[k]) - i); TR[k][i:i + m] += s[:m] * g
HIT = {"큰북": [], "작은북": [], "하이햇": [], "탐": [], "크래시": []}

# ── 드럼(실제 녹음) ──
VD = os.path.join(MOD, "드럼소리_VCSL")
def ld(name, keep=None, fade=0.08):
    x, sr = sf.read(os.path.join(VD, name)); x = x if x.ndim == 2 else np.stack([x, x], 1)
    if sr != SR: x = np.stack([np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)
    a_ = np.abs(x).max(1); x = x[max(0, int(np.argmax(a_ > a_.max() * .05)) - 88):]
    if keep: n = int(keep * SR); x = x[:n + int(fade * SR)].copy(); x[n:] *= np.linspace(1, 0, len(x) - n)[:, None]
    return x / (np.abs(x).max() + 1e-9)
D = {"큰북": [ld("BDrumNew_hit_v5_rr1_Sum.wav", .3), ld("BDrumNew_hit_v5_rr2_Sum.wav", .3)],
     "작은북": [ld("Snare2_HitSN_v7_rr1_Mid.wav", .35), ld("Snare2_HitSN_v7_rr2_Mid.wav", .35)],
     "하이햇": [ld(f"HiHat_HitC_v{v}_rr{r}_Mid.wav", .12, .04) for v in (3, 2) for r in (1, 2)], "열린햇": [ld("HiHat_HitO_rr1_Mid.wav", .4)],
     "탐": [ld("TomH_HitS_v3_rr1_Mid.wav", .5), ld("TomL_HitS_v3_rr1_Mid.wav", .6)], "크래시": [ld("cymbal_crash1_mf1.wav", 2.5, .8)]}
for b in range(NB):
    last = b == NB - 1; fill = b in (3, 11, 19)
    if b in (4, 12, 20, 21): put("드럼", T(b, 0), D["크래시"][0], .55); HIT["크래시"].append(b * 4)
    if last: put("드럼", T(b, 0), D["큰북"][0], 1.0); HIT["큰북"].append(b * 4); continue
    for bt in (0, 2): put("드럼", T(b, bt), D["큰북"][bt // 2], 1.0); HIT["큰북"].append(b * 4 + bt)
    if b >= 4 and b % 2: put("드럼", T(b, 2.5), D["큰북"][1], .55); HIT["큰북"].append(b * 4 + 2.5)   # 두 마디에 한 번 '쿵쿵'
    for bt in (1, 3):
        if fill and bt == 3: continue
        put("드럼", T(b, bt), D["작은북"][bt // 2 % 2], .8); HIT["작은북"].append(b * 4 + bt)
    for k in range(8):
        bt = k / 2
        if fill and bt >= 3: continue
        op = (k == 7 and b % 4 == 3 and not fill)
        put("드럼", T(b, bt), (D["열린햇"][0] if op else D["하이햇"][k % 4]), (.32 if k % 2 else .45), pan=.25); HIT["하이햇"].append(b * 4 + bt)
    if fill:                                                        # 넘어가기: 작은북 둘 + 탐 둘
        for j, (bt, s, g) in enumerate([(3, D["작은북"][0], .7), (3.25, D["작은북"][1], .6), (3.5, D["탐"][0], .9), (3.75, D["탐"][1], .9)]):
            put("드럼", T(b, bt), s, g, pan=(-.2 if j > 1 else 0)); HIT["탐" if j > 1 else "작은북"].append(b * 4 + bt)

# ── 베이스: 1박 근음, 3박 5음(쿵-짝 두 박), 다음 코드로 걸어가는 음 ──
for b, c in enumerate(PROG):
    r, f5, _ = CHORD[c]; nx = CHORD[PROG[b + 1]][0] if b + 1 < NB else r
    if b == NB - 1: put("베이스", T(b, 0), pluck(hz(r - 12 if r > 40 else r), 3.0, .9, .25, .2), 1.0); continue
    put("베이스", T(b, 0), pluck(hz(r), BEAT * 1.6, .9, .25, .2)[: int(BEAT * 1.8 * SR)], 1.0)
    put("베이스", T(b, 2), pluck(hz(f5 - 12 if f5 > r + 7 else f5), BEAT * 1.2, .8, .25, .2)[: int(BEAT * 1.3 * SR)], .9)
    if nx != r and b >= 3: put("베이스", T(b, 3.5), pluck(hz(nx + (1 if nx < r else -1)), BEAT * .4, .6, .25, .2)[: int(BEAT * .5 * SR)], .7)

# ── 일렉 기타: 2·4박 짧게 끊는 화음 '짝' (전주는 쉼) ──
def chop(notes, dur):
    s = sum(pluck(hz(m + 12), dur, .4, .65, .1, .4)[: int(dur * SR)] for m in notes)
    n = len(s); s *= np.clip((n - np.arange(n)) / (.02 * SR), 0, 1); return s
for b, c in enumerate(PROG):
    if b < 4 or b == NB - 1: continue
    for bt in (1, 3): put("기타", T(b, bt), chop(CHORD[c][2], BEAT * .35), .5, pan=-.45)
    if b % 2: put("기타", T(b, 3.5), chop(CHORD[c][2], BEAT * .25), .3, pan=-.45)

# ── 건반(오르간): 2·4박 화음 + 마디 끝 짧은 화음, 끝 마디는 길게 ──
def organ(m, dur):
    n = int((dur + .08) * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for mul, g in ((0.5, .5), (1, 1), (2, .55), (3, .3), (4, .25)): s += g * np.sin(2 * np.pi * hz(m) * mul * t)
    s *= 1 + .12 * np.sin(2 * np.pi * 6.2 * t)                      # 돌림 스피커 떨림
    return s * np.minimum(1, t / .008) * np.clip((dur + .08 - t) / .06, 0, 1)
for b, c in enumerate(PROG):
    ch = CHORD[c][2]
    if b == NB - 1: put("건반", T(b, 0), sum(organ(m, 3.0) for m in ch), .25, pan=.4); continue
    if b < 2: continue
    for bt in (1, 3): put("건반", T(b, bt), sum(organ(m, BEAT * .55) for m in ch), .22, pan=.4)

# ── 아코디언: 리드 세 개(가운데·조금 높게·조금 낮게) 배음 합성 ──
def accordion(m, dur):
    n = int((dur + .12) * SR); t = np.arange(n) / SR; s = np.zeros(n); f = hz(m)
    for det in (1.0, 1.0035, 0.9968):
        k = np.arange(1, int(min(28, 6000 / f)) + 1)
        for kk in k: s += np.sin(2 * np.pi * f * det * kk * t + kk) / kk ** 1.15 * (1.3 if 3 <= kk <= 6 else 1.0)
    env = np.minimum(1, t / .035) * np.clip((dur + .12 - t) / .1, 0, 1) * (1 + .05 * np.sin(2 * np.pi * 5 * t))
    return s * env
for b, ns in ACC.items():
    g = .55 if b < 4 else .42
    for bt, d, m in ns:
        put("아코디언", T(b, bt), accordion(m, d * BEAT), g, pan=-.15)
        if b >= 20: put("아코디언", T(b, bt), accordion(m - 12, d * BEAT), g * .5, pan=-.15)   # 끝은 옥타브 아래도

# ── 색소폰(녹음) + 꺾기 ──
SD = os.path.join(MOD, "받은자료", "Iowa_알토색소폰", "음"); SM = {}
for f in glob.glob(os.path.join(SD, "*.wav")):
    d, mm = os.path.basename(f)[:-4].split("_"); SM.setdefault(d, []).append((float(mm), f))
assert SM, "색소폰 녹음이 없음 → 먼저 실사3D/색소폰녹음.py 를 한 번 돌림"
CA = {}
def sload(f):
    if f not in CA:
        y, sr = sf.read(f); y = y.mean(1) if y.ndim > 1 else y
        if sr != SR: y = np.interp(np.arange(int(len(y) * SR / sr)) * sr / SR, np.arange(len(y)), y)
        y = y[np.argmax(np.abs(y) > np.abs(y).max() * .02):]; CA[f] = y / (np.sqrt(np.mean(y[: int(SR * 1.5)] ** 2)) + 1e-9)
    return CA[f]
def sax(dyn, m, n, scoop=0.0, fall=0.0):
    mm, f = min(SM[dyn], key=lambda q: abs(q[0] - m)); y = sload(f)
    t = np.arange(n) / SR; dur = n / SR
    bend = -scoop * np.clip(1 - t / .09, 0, 1) ** 1.5 - fall * np.clip((t - (dur - .18)) / .18, 0, 1) ** 2
    pos = np.cumsum(2 ** ((m - mm + bend) / 12)); pos -= pos[0]
    if pos[-1] >= len(y) - 2:                                          # 녹음보다 길면 가운데를 겹쳐 이어 늘림
        a0, a1 = int(.6 * SR), len(y) - int(.5 * SR); seg = y[a0:a1]; xf = int(.25 * SR); w = np.linspace(0, 1, xf); o = y[:a1].copy()
        while len(o) < pos[-1] + 2: o[-xf:] = o[-xf:] * (1 - w) + seg[:xf] * w; o = np.concatenate([o, seg[xf:]])
        y = o
    return np.interp(pos, np.arange(len(y)), y)
for b, ns in SAX.items():
    for bt, d, m in ns:
        dur = d * BEAT; n = int((dur + .06) * SR); long_ = d >= 1.5
        sc = .9 if long_ or (d >= 1 and bt == 0) else 0.0; fa = 1.2 if (long_ and bt + d >= 4 and b < NB - 1 and m <= 70) else 0.0
        s = .6 * sax("pp", m, n, sc, fa) + .4 * sax("mf", m, n, sc, fa)
        t = np.arange(n) / SR; s *= np.clip((dur + .06 - t) / (.08 if d < 1.5 else .25), 0, 1) * np.minimum(1, t / .012)
        if b == NB - 1: s *= np.clip((dur + .06 - t) / 1.2, 0, 1)
        put("색소폰", T(b, bt), s, 1.0, pan=.1)

# ── 섞기: 악기별 크기 맞춤 → 울림 → 저장 ──
GAIN = {"드럼": .65, "베이스": .4, "기타": .3, "건반": .22, "아코디언": .38, "색소폰": .5}
mix = np.zeros_like(TR["드럼"])
for k, x in TR.items():
    pk = np.abs(x).max() + 1e-9; TR[k] = x / pk * GAIN[k]; mix += TR[k]
ir_t = np.arange(int(2.2 * SR)) / SR; ir = rng.standard_normal(len(ir_t)) * np.exp(-ir_t / .55) * .045; ir[0] = 1
nf = 1 << int(np.ceil(np.log2(len(mix) + len(ir)))); W = .22
for c in (0, 1):
    wet = np.fft.irfft(np.fft.rfft(mix[:, c] - TR["드럼"][:, c] * .6 - TR["베이스"][:, c], nf) * np.fft.rfft(ir, nf), nf)[: len(mix)]   # 북·베이스는 울림 적게
    mix[:, c] = mix[:, c] + W * (wet - (mix[:, c] - TR["드럼"][:, c] * .6 - TR["베이스"][:, c]))
mix = np.tanh(mix / (np.abs(mix).max() + 1e-9) * 1.3) / np.tanh(1.3) * .89
sf.write(out, mix, SR, subtype="PCM_16")
if opt("--악기따로"):
    os.makedirs(opt("--악기따로"), exist_ok=True)
    for k, x in TR.items(): sf.write(os.path.join(opt("--악기따로"), f"{k}.wav"), x, SR, subtype="PCM_16")
json.dump({"빠르기": BPM, "앞": LEAD, "마디초": round(BAR, 4), "코드": PROG, "구간": {"전주": [0, 4], "A": [4, 12], "B": [12, 20], "끝": [20, 22]},
           "치는박": HIT, "색소폰": {str(b): v for b, v in SAX.items()}, "아코디언": {str(b): v for b, v in ACC.items()}},
          open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False)
print(f"트롯 연주곡 {TOTAL:.1f}초 → {out}")
