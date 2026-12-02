"""반딧불·빛의 밤 숲길 영상 배경음 — 주인공이 치는 기타(손가락 뜯기)가 중심인 몽환적인 곡 (직접 합성한 오리지널, 저작권 걱정 없음)
  사용자 2026-12-02 '여자아나운서4 환타지스러운 길을 걸으며 기타를 연주하는 씬' → '배경음악부터'
  · 75 BPM, A 단조/C 장조 — 화음 Am F C G7 | Am F E7 E7 | Am Am (한 마디에 하나, 10마디 = 32초)
  · 기타(카플러스-스트롱 나일론 줄): 8분음표 아르페지오, 엄지는 뿌리음 — 영상의 기타 손(코드 모양·뜯는 빠르기)과 맞도록 코드표 json 도 같이 씀
  · 첼레스타(오르골 같은 종소리): 3마디부터 높은 펜타토닉 가락, 반딧불처럼 반짝
  · 유리 풍경(윈드차임): 화음이 바뀔 때·가끔 흩어지듯 반짝 / 밤 숲 풀벌레 소리 아주 작게(--벌레 0 이면 없음)
  · 패드(길게 깔리는 화음)는 쓰지 않음 (CLAUDE.md 배경음 규칙)
사용: python 실사3D/숲길음악.py <결과.wav> [<코드표.json>] [--박자 75] [--길이 32]
"""
import sys, wave, json
import numpy as np

a = sys.argv[1:]; out = a[0]; codef = a[1] if len(a) > 1 and not a[1].startswith("--") else None
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
SR = 44100; BPM = opt("--박자", 75); BT = 60.0 / BPM; BAR = 4 * BT; DUR = opt("--길이", 10 * BAR)
N = int(SR * DUR); rng = np.random.default_rng(21)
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
def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)

def pluck(f, dur, vel=0.5, bright=0.4):                      # 나일론 기타 줄
    n = int(dur * SR); P = max(2, int(round(SR / f)))
    y = np.zeros(n); y[:P] = lp(rng.uniform(-1, 1, P), 1000 + 3000 * bright)
    damp = 0.4986 + 0.001 * bright
    for i in range(P, n): y[i] = damp * (y[i - P] + y[i - P + 1])
    t = np.arange(n) / SR
    body = lp(y, 2200) + 0.12 * hp(y, 2200) * np.exp(-t * 9)
    return body * np.clip((dur - t) / 0.15, 0, 1) * vel

def celesta(f, dur, vel=0.3):                                # 오르골·첼레스타: 맑은 종소리 배음, 빨리 사라지는 높은 배음
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for h, g, d in ((1, 1.0, 1.6), (2.0, 0.35, 3.0), (3.0, 0.12, 5.0), (4.2, 0.06, 7.0), (5.4, 0.03, 9.0)):
        s += g * np.sin(2 * np.pi * f * h * t) * np.exp(-t * d)
    att = np.minimum(1, t / 0.003); return s * att * np.clip((dur - t) / 0.2, 0, 1) * vel

def chime(f, dur=3.0, vel=0.15):                             # 유리 풍경: 맞지 않는 배음(종처럼 반짝)
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for h, g in ((1, 1.0), (2.76, 0.5), (5.4, 0.25), (8.9, 0.12)):
        s += g * np.sin(2 * np.pi * f * h * t + rng.uniform(0, 6)) * np.exp(-t * (1.2 + 0.5 * h))
    return s * np.minimum(1, t / 0.002) * vel

PROG = ["Am", "F", "C", "G7", "Am", "F", "E7", "E7", "Am", "Am"]
VOICE = {  # (뿌리음, 아르페지오 음들) 기타 보이싱
    "Am": (45, [52, 57, 60, 64, 69]), "F": (41, [48, 53, 57, 60, 65]), "C": (48, [52, 55, 60, 64, 67]),
    "G7": (43, [50, 55, 59, 62, 65]), "E7": (40, [52, 56, 59, 62, 64]), "Dm": (50, [53, 57, 62, 65, 69])}
PAT = [0, 2, 1, 3, 4, 3, 2, 1]
nbar = int(np.ceil(DUR / BAR)); codes = []
for bar in range(nbar):
    ch = PROG[min(bar, len(PROG) - 1)]; root, notes = VOICE[ch]; t0 = bar * BAR
    codes.append({"시작초": round(t0, 3), "코드": ch})
    last = bar == nbar - 1
    if last:                                                    # 마지막 마디: 천천히 한 번 쓸어내리고 울림
        for k, m in enumerate([root] + notes): add(pluck(mtof(m), 4.5, 0.32, 0.3), t0 + 0.07 * k, 0.9, pan=-0.3 + 0.6 * k / 5)
        continue
    for k, idx in enumerate(PAT):
        tk = t0 + k * BT / 2 + rng.uniform(-0.01, 0.01)
        add(pluck(mtof(notes[idx]), 2.4, 0.27 + 0.05 * (k % 2 == 0), 0.35), tk, 0.9, pan=-0.35 + 0.7 * idx / 4)
    for b in (0, 2): add(pluck(mtof(root), 3.0, 0.42, 0.2), t0 + b * BT, 0.85, pan=-0.1)
# 첼레스타 가락 (3마디부터, A 단조 펜타토닉: A C D E G)
MEL = [[(0, 76, 1), (1, 79, 0.5), (1.5, 81, 1.5), (3, 79, 1)], [(0, 77, 1.5), (1.5, 76, 0.5), (2, 72, 2)],
       [(0, 76, 1), (1, 81, 1), (2, 84, 1), (3, 83, 1)], [(0, 81, 2), (2, 79, 1), (3, 76, 1)],
       [(0, 76, 1), (1, 79, 0.5), (1.5, 81, 1.5), (3, 84, 1)], [(0, 83, 1.5), (1.5, 81, 0.5), (2, 80, 2)],
       [(0, 81, 3), (3, 76, 1)]]
for i, bar in enumerate(range(2, min(nbar - 1, 2 + len(MEL)))):
    for b, m, d in MEL[i]: add(celesta(mtof(m), d * BT + 1.5, 0.22), bar * BAR + b * BT + 0.01, 0.75, pan=0.25)
# 유리 풍경: 화음이 바뀔 때 하나 + 반딧불처럼 흩어진 반짝임
for bar in range(nbar):
    add(chime(mtof(88 + int(rng.choice([0, 3, 5, 7]))), 3.0, 0.08), bar * BAR + 0.02, 0.8, pan=float(rng.uniform(-0.7, 0.7)))
for k in range(int(DUR * 0.9)):
    t_ = float(rng.uniform(1.0, DUR - 3)); add(chime(mtof(91 + int(rng.choice([0, 2, 4, 7, 9]))), 2.0, 0.03), t_, 0.7, pan=float(rng.uniform(-0.9, 0.9)))
# 밤 숲 풀벌레 (아주 작게): 짧은 쯔르르 소리가 드문드문
BUG = opt("--벌레", 0.5)
if BUG > 0:
    for k in range(int(DUR * 1.2)):
        t_ = float(rng.uniform(0, DUR - 1)); f_ = float(rng.uniform(4200, 5200)); n_ = int(0.25 * SR); tt = np.arange(n_) / SR
        s_ = np.sin(2 * np.pi * f_ * tt) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 38 * tt))) * np.sin(np.pi * tt / 0.25) ** 2
        add(s_ * 0.006 * BUG, t_, 1.0, pan=float(rng.uniform(-1, 1)))
# 마무리: 살짝 둥글게, 짧은 잔향, 시작 0.3초·끝 2.5초 페이드
def reverb(x):
    y = x.copy()
    for d, g in ((0.031, 0.35), (0.047, 0.3), (0.071, 0.25), (0.113, 0.2), (0.167, 0.15)):
        k = int(d * SR); y[k:] += g * x[:-k]
    return y
L, R = reverb(lp(L, 12000)), reverb(lp(R, 12000))
t = np.arange(N) / SR; fade = np.minimum(1, t / 0.3) * np.clip((DUR - t) / 2.5, 0, 1) ** 1.3
L *= fade; R *= fade
mx = max(np.abs(L).max(), np.abs(R).max()); L, R = np.tanh(L / mx * 1.1) / np.tanh(1.1) * 0.85, np.tanh(R / mx * 1.1) / np.tanh(1.1) * 0.85
st = (np.stack([L, R], 1) * 32767).astype(np.int16)
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
if codef:
    json.dump({"빠르기": BPM, "박초": BT, "길이초": round(DUR, 3), "아르페지오_초당": round(2 / BT, 2), "코드": codes}, open(codef, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"→ {out}  {DUR:.1f}초, {BPM:.0f} BPM, 화음 {' '.join(PROG[:nbar])}" + (f", 코드표 {codef}" if codef else ""))
