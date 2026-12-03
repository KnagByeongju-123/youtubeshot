"""스팀펑크 숲 영상 연주곡 — 여자아나운서1(기타)·여자아나운서4(아코디언) 두 사람이 함께 치는 곡 (직접 합성한 오리지널, 저작권 걱정 없음)
  사용자 2026-12-03 '해당 장면과 어울리는 여자아나운서1과 여자아나운서4의 기타와 아코디언 연주곡을 먼저 만들고' (영상 1분 내외)
  · 아코디언: 리드 셋을 살짝 어긋나게 한 뮈제트 소리(샹송음악.py 와 같은 방식) — 가락, 기타가 가락을 칠 땐 '쿵-짝' 왼손 화음
  · 기타(카플러스-스트롱 나일론 줄, 숲길음악.py 와 같은 소리): 스트로크·아르페지오 반주, 가운데 부분은 기타가 가락(주고받기)
  · 스팀펑크 맛: 시계 똑딱(아주 작게), 마디 처음 가끔 톱니 '찰칵', 구간이 바뀔 때 증기 '치익'
  · 화음은 영상 기타 손 모양이 있는 것만 (Am Dm E7 G7 C F A7 D7 C7 Bb Cm Eb)
  세 곡 (--곡 A·B·C):
    A 기계 태엽 왈츠 (3/4, 138 BPM, D 단조) — 오르골·회전목마처럼 빙글빙글, 신비롭고 경쾌
    B 증기기관 행진 (2/4, 112 BPM, A 단조) — 집시 스윙처럼 통통 튀는 걸음, 기타 '붐-칙' 스트로크
    C 시계탑 녹턴 (4/4, 76 BPM, D 단조) — 느리고 애틋하게, 기타 아르페지오 위로 아코디언이 노래
사용: python 실사3D/스팀펑크음악.py <결과.wav> [<코드표.json>] [--곡 A] [--길이 60]
  코드표 json: 기타 손 코드(시작초·코드) + 아코디언 바람통 박(박초) + 누가 가락을 치는지(가락: 기타/아코디언 구간)
"""
import sys, wave, json
import numpy as np

a = sys.argv[1:]; out = a[0]; codef = a[1] if len(a) > 1 and not a[1].startswith("--") else None
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
SONG = a[a.index("--곡") + 1] if "--곡" in a else "A"
SR = 44100; rng = np.random.default_rng({"A": 3, "B": 5, "C": 8}[SONG])
def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)

# ── 곡 짜임: 화음 진행(한 마디 하나) · 박자 · 빠르기 · 구간(가락 누가) ──
if SONG == "A":
    BPM, BEATS = 138, 3
    SEC = [("아코디언", "Dm A7 Dm D7 Bb F A7 A7"), ("아코디언", "Dm A7 Dm D7 Bb A7 Dm Dm"), ("기타", "F C7 F F Bb C7 F A7"),
           ("기타", "Dm A7 Dm D7 Bb A7 Dm Dm"), ("둘", "Bb F C7 F Bb A7 Dm A7"), ("아코디언", "Dm A7 Dm D7 Bb A7 Dm Dm")]
    KEY = [62, 64, 65, 67, 69, 70, 72, 73]          # D 단조(화성) — A7 에선 C#, C7·F 에선 C
elif SONG == "B":
    BPM, BEATS = 112, 2
    SEC = [("아코디언", "Am Am E7 E7 E7 E7 Am Am"), ("아코디언", "Am Am Dm Dm E7 E7 Am A7"), ("기타", "Dm Dm Am Am E7 E7 Am Am"),
           ("기타", "C C G7 G7 C C E7 E7"), ("둘", "Am Am Dm Dm Am E7 Am Am"), ("아코디언", "Am Am E7 E7 Dm E7 Am Am")]
    KEY = [57, 59, 60, 62, 64, 65, 67, 68]
else:
    BPM, BEATS = 76, 4
    SEC = [("아코디언", "Dm Bb F A7"), ("아코디언", "Dm Bb C7 F"), ("기타", "Bb F A7 Dm"), ("기타", "Bb C7 F A7"), ("둘", "Dm Bb A7 Dm")]
    KEY = [62, 64, 65, 67, 69, 70, 72, 73]
BT = 60.0 / BPM; BAR = BEATS * BT
BARS = []                                            # (화음, 가락 누가, 구간 번호)
for si, (who, prog) in enumerate(SEC):
    for ch in prog.split(): BARS.append((ch, who, si))
NB = len(BARS); DUR = NB * BAR + 3.0; N = int(SR * DUR)
L = np.zeros(N); R = np.zeros(N)
def add(sig, t0, gain=1.0, pan=0.0):
    i0 = int(t0 * SR); i1 = min(N, i0 + len(sig))
    if i1 <= i0 or i0 < 0: return
    gl, gr = gain * np.sqrt(0.5 * (1 - pan)), gain * np.sqrt(0.5 * (1 + pan))
    L[i0:i1] += sig[: i1 - i0] * gl; R[i0:i1] += sig[: i1 - i0] * gr
def lp(x, fc):
    k = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); acc = 0.0
    for i in range(len(x)): acc = (1 - k) * x[i] + k * acc; y[i] = acc
    return y
def hp(x, fc): return x - lp(x, fc)

# ── 악기 ──
def pluck(f, dur, vel=0.5, bright=0.4):                      # 나일론 기타 줄 (숲길음악.py 와 같음)
    n = int(dur * SR); P = max(2, int(round(SR / f)))
    y = np.zeros(n); y[:P] = lp(rng.uniform(-1, 1, P), 1000 + 3000 * bright)
    damp = 0.4986 + 0.001 * bright
    for i in range(P, n): y[i] = damp * (y[i - P] + y[i - P + 1])
    t = np.arange(n) / SR
    body = lp(y, 2200) + 0.12 * hp(y, 2200) * np.exp(-t * 9)
    return body * np.clip((dur - t) / 0.08, 0, 1) * vel
def accordion(m, dur, vol, bright=0.62):                     # 뮈제트 아코디언 (샹송음악.py 와 같은 방식)
    n = int(dur * SR); t = np.arange(n) / SR; f = mtof(m)
    vib = 1 + 0.003 * np.sin(2 * np.pi * 5.5 * t); s = 0
    for det in (0.0, 0.0042, -0.0028):
        ph = 2 * np.pi * np.cumsum(f * (1 + det) * vib) / SR
        for k in range(1, 7): s = s + np.sin(k * ph) * (bright ** (k - 1)) / k ** 1.1
    env = np.minimum(1, t / 0.035) * np.clip((dur - t) / 0.05, 0, 1)
    return s * env * vol / 3
CH = {"Am": [45, 52, 57, 60, 64], "Dm": [50, 57, 62, 65], "E7": [40, 47, 50, 56, 59, 64], "G7": [43, 47, 50, 55, 59, 65], "C": [48, 52, 55, 60, 64],
      "F": [41, 48, 53, 57, 60, 65], "A7": [45, 52, 55, 61, 64], "D7": [50, 57, 60, 66], "C7": [48, 52, 58, 60, 64], "Bb": [46, 53, 58, 62, 65],
      "Cm": [48, 55, 60, 63, 67], "Eb": [51, 58, 63, 67, 70]}
def tones(ch): return sorted({n % 12 for n in CH[ch]})
def strum(ch, t0, vel, down=True, spread=0.012, dur=None):
    vs = CH[ch] if down else CH[ch][::-1]
    for k, m in enumerate(vs): add(pluck(mtof(m), dur or BAR, vel * (0.8 + 0.2 * rng.random()), 0.45), t0 + k * spread, 1.0, pan=-0.35)
def scale_notes(ch, lo, hi):                                # 그 화음에 맞는 음계 (A7·E7 은 이끔음 반음 올림)
    base = {n % 12 for n in KEY}
    if ch in ("C7", "F", "C", "Bb"): base = (base - {1}) | {0} if SONG != "B" else base
    if ch == "E7": base = (base - {7}) | {8}
    if ch == "G7": base = (base - {8}) | {7}
    return [m for m in range(lo, hi + 1) if m % 12 in base]

# ── 가락: 마디마다 리듬 틀 + 화음음에 내려앉는 선 (앞 음에서 가까운 화음음으로 이어짐) ──
RHY = {"A": [[(0, 1, 0), (1, 1, 1), (2, 1, 2)], [(0, 2, 0), (2, 0.5, -1), (2.5, 0.5, -2)], [(0, 1, 0), (1, 0.5, 1), (1.5, 0.5, 2), (2, 1, 1)], [(0, 3, 0)]],
       "B": [[(0, 0.5, 0), (0.5, 0.5, 1), (1, 0.5, 2), (1.5, 0.5, 1)], [(0, 0.75, 0), (0.75, 0.25, -1), (1, 1, -2)], [(0, 0.5, 0), (0.5, 0.25, 1), (0.75, 0.25, 2), (1, 0.5, 3), (1.5, 0.5, 2)], [(0, 2, 0)]],
       "C": [[(0, 1.5, 0), (1.5, 0.5, 1), (2, 1, 2), (3, 1, 1)], [(0, 1, 0), (1, 1, -1), (2, 2, -2)], [(0, 0.5, 0), (0.5, 0.5, 1), (1, 1, 2), (2, 0.5, 3), (2.5, 0.5, 2), (3, 1, 1)], [(0, 4, 0)]]}[SONG]
mel_who = []
prev = 74 if SONG != "B" else 69
for bi, (ch, who, si) in enumerate(BARS):
    t0 = 1.0 + bi * BAR; pos = bi % 8 if SONG != "C" else bi % 4
    last = pos == (7 if SONG != "C" else 3)
    pat = RHY[3] if last else RHY[[0, 1, 2, 0, 2, 1, 0][pos % 7] if SONG != "C" else [0, 2, 1][pos % 3]]
    lo, hi = (67, 86) if who != "기타" else (59, 79)
    sc = scale_notes(ch, lo, hi); ct = [m for m in sc if m % 12 in tones(ch)]
    anchor = min(ct, key=lambda m: abs(m - prev) + (0.5 if m < prev and rng.random() < 0.5 else 0))   # 앞 음에서 가장 가까운 화음음
    if last: anchor = min(ct, key=lambda m: abs(m - prev))
    ai = sc.index(anchor); ph_up = 1 if (bi // 2) % 2 == 0 else -1                                 # 두 마디마다 오르고 내림
    for on, du, st in pat:
        m = sc[max(0, min(len(sc) - 1, ai + st * ph_up))]; d = du * BT
        if who in ("아코디언", "둘"):
            add(accordion(m, d * 0.96, 0.5 if who == "아코디언" else 0.42), t0 + on * BT, 1.0, pan=0.3)
        if who in ("기타", "둘"):
            mg = m if who == "기타" else m - 12
            add(pluck(mtof(mg), max(d + 0.8, 1.2), 0.62 if who == "기타" else 0.4, 0.7), t0 + on * BT + 0.005, 1.0, pan=-0.3)
        prev = m
    mel_who.append(who)

# ── 반주: 가락을 안 치는 쪽이 받쳐 줌 ──
for bi, (ch, who, si) in enumerate(BARS):
    t0 = 1.0 + bi * BAR; root = CH[ch][0]
    # 기타 반주 (아코디언이 가락일 때 / 둘일 때)
    if who in ("아코디언", "둘"):
        if SONG == "A":                                   # 왈츠: 쿵(뿌리음) - 짝 - 짝
            add(pluck(mtof(root), BAR, 0.55, 0.35), t0, 1.0, pan=-0.35)
            for b in (1, 2): strum(ch, t0 + b * BT, 0.22, down=True, dur=BT * 0.9)
        elif SONG == "B":                                 # 행진·집시 스윙: 붐(아래) - 칙(위, 짧게)
            for b in range(BEATS):
                add(pluck(mtof(root + (7 if b % 2 else 0) - (12 if root > 47 else 0)), BT, 0.5, 0.35), t0 + b * BT, 1.0, pan=-0.35)
                strum(ch, t0 + b * BT + BT * 0.5, 0.2, down=False, spread=0.006, dur=BT * 0.35)
        else:                                             # 녹턴: 8분음표 아르페지오
            vs = CH[ch]; seq = [vs[0], vs[2], vs[-1], vs[1 if len(vs) > 3 else 0], vs[-2], vs[2], vs[-1], vs[1]]
            for k, m in enumerate(seq): add(pluck(mtof(m), BT * 2.5, 0.42 if k == 0 else 0.3, 0.4), t0 + k * BT / 2, 1.0, pan=-0.35)
    # 아코디언 왼손 반주 (기타가 가락일 때 / 둘일 때 작게)
    if who in ("기타", "둘"):
        g = 0.32 if who == "기타" else 0.2; tri = sorted({60 + (n - 60) % 12 for n in CH[ch][-3:]})[:3]
        if SONG == "A":
            add(accordion(root - 12 if root > 47 else root, BT * 0.9, g * 1.3, 0.5), t0, 1.0, pan=0.3)
            for b in (1, 2):
                for m in tri: add(accordion(m - 12, BT * 0.55, g * 0.5, 0.55), t0 + b * BT, 1.0, pan=0.3)
        elif SONG == "B":
            for b in range(BEATS):
                add(accordion(root - 12 if root > 47 else root, BT * 0.45, g * 1.2, 0.5), t0 + b * BT, 1.0, pan=0.3)
                for m in tri: add(accordion(m - 12, BT * 0.3, g * 0.5, 0.55), t0 + b * BT + BT * 0.5, 1.0, pan=0.3)
        else:
            for m in [root - 12 if root > 47 else root] + [x - 12 for x in tri]: add(accordion(m, BAR * 0.97, g * 0.45, 0.45), t0, 1.0, pan=0.3)   # 길게 받쳐 주는 화음
# 끝맺음: 마지막 화음을 둘이 함께 길게
lastch = BARS[-1][0]; tE = 1.0 + NB * BAR
strum(lastch, tE, 0.45, dur=3.0)
for m in CH[lastch][-3:]: add(accordion(m + 12, 2.2, 0.35), tE, 1.0, pan=0.3)

# ── 스팀펑크 소리: 시계 똑딱 · 톱니 찰칵 · 증기 치익 ──
def tick(vol, hi=True):
    n = int(0.03 * SR); t = np.arange(n) / SR; f = 3200 if hi else 2400
    return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.73 * t)) * np.exp(-t * 260) * vol
def clank(vol):                                               # 작은 쇠 톱니가 물리는 소리: 맞지 않는 배음 몇 개 짧게
    n = int(0.25 * SR); t = np.arange(n) / SR; s = 0
    for h, d in ((1, 30), (2.76, 45), (5.4, 70), (8.9, 90)): s = s + np.sin(2 * np.pi * 820 * h * t) * np.exp(-t * d) / h
    return s * vol
def hiss(dur, vol):
    n = int(dur * SR); t = np.arange(n) / SR; nz = hp(rng.uniform(-1, 1, n), 2500)
    return nz * np.minimum(1, t / 0.05) * np.exp(-t * 2.2 / dur) * vol
TK = opt("--똑딱", 1.0)
for b in range(int((NB * BAR) / BT)):
    add(tick(0.05 * TK, b % 2 == 0), 1.0 + b * BT, 1.0, pan=0.6 if b % 2 else -0.6)
for bi in range(NB):
    if bi % 4 == 3: add(clank(0.06 * TK), 1.0 + bi * BAR + BT * (BEATS - 0.5), 1.0, pan=float(rng.uniform(-0.6, 0.6)))
prevsi = -1
for bi, (ch, who, si) in enumerate(BARS):
    if si != prevsi and bi > 0: add(hiss(1.4, 0.05 * TK), 1.0 + bi * BAR - 0.6, 1.0, pan=float(rng.choice([-0.8, 0.8])))
    prevsi = si

# ── 마무리: 짧은 잔향, 페이드 ──
def reverb(x):
    y = x.copy()
    for d, g in ((0.029, 0.32), (0.043, 0.28), (0.067, 0.22), (0.109, 0.17), (0.163, 0.12), (0.23, 0.08)):
        k = int(d * SR); y[k:] += g * x[:-k]
    return y
L, R = reverb(lp(L, 11000)), reverb(lp(R, 11000))
t = np.arange(N) / SR; fade = np.minimum(1, t / 0.4) * np.clip((DUR - t) / 2.0, 0, 1) ** 1.2
L *= fade; R *= fade
mx = max(np.abs(L).max(), np.abs(R).max()); L, R = np.tanh(L / mx * 1.1) / np.tanh(1.1) * 0.85, np.tanh(R / mx * 1.1) / np.tanh(1.1) * 0.85
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([L, R], 1) * 32767).astype(np.int16).tobytes())
if codef:
    codes = [{"시작초": round(1.0 + bi * BAR, 3), "코드": ch} for bi, (ch, who, si) in enumerate(BARS)] + [{"시작초": round(tE, 3), "코드": lastch}]
    secs = [];
    for bi, (ch, who, si) in enumerate(BARS):
        if not secs or secs[-1]["구간"] != si: secs.append({"구간": si, "시작초": round(1.0 + bi * BAR, 3), "가락": who})
    mono = (np.abs(L) + np.abs(R)) * 0.5; hop = int(0.1 * SR); env = np.array([np.sqrt(np.mean(mono[i:i + hop] ** 2)) for i in range(0, N - hop, hop)])
    k_ = np.ones(10) / 10; env = np.convolve(env, k_, "same"); env = np.clip((env - np.percentile(env, 5)) / max(np.percentile(env, 98) - np.percentile(env, 5), 1e-6), 0, 1)   # 1초로 고르게 → 0~1 (빛줄기 세기용)
    json.dump({"세기간격": 0.1, "세기": [round(float(v), 3) for v in env], "곡": SONG, "빠르기": BPM, "박초": BT, "박자": BEATS, "길이초": round(DUR, 3), "아르페지오_초당": round(2 / BT, 2), "코드": codes, "구간": secs},
              open(codef, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"→ {out}  {DUR:.1f}초, {BPM} BPM {BEATS}/4, {NB}마디" + (f", 코드표 {codef}" if codef else ""))
