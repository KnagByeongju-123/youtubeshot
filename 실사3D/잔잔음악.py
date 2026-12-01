"""롱보드 S자 카빙 영상용 은은한 배경음 (직접 합성한 오리지널 곡 — 저작권 걱정 없음)
  사용자 2026-12-01 '은은한 음악과 부드럽게 s자를 그리면서 보드를 타는것. 롱보드도 좋을듯'
  78 BPM, D 장조 — 화음 Dmaj7 – Bm7 – Gmaj7 – A7sus4 (한 마디에 하나, 한 바퀴 = 4마디 ≈ 12.3초)
  · 어쿠스틱 기타 손가락 뜯기(카플러스-스트롱 줄 소리): 8분음표 아르페지오, 엄지는 뿌리음
  · 1마디: 기타만 → 2마디부터 부드러운 붓 드럼(쉭쉭)·낮은 베이스 → 3마디부터 피아노 멜로디(펜타토닉, 길게)
  · 패드(길게 깔리는 화음)는 쓰지 않음(CLAUDE.md 배경음 규칙) · 끝 2초는 천천히 잦아듦 · 파도 소리를 아주 작게(--파도 0 이면 없음)
  · S자 박자: 한 번 왼쪽→오른쪽으로 도는 데 두 마디(약 6.2초) — 영상의 카빙 주기와 맞추면 좋음 (--박자 로 바꿈)
사용: python 실사3D/잔잔음악.py <결과.wav> [--박자 78] [--길이 20] [--파도 0.5]
"""
import sys, wave
import numpy as np

a = sys.argv[1:]; out = a[0]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
SR = 44100; BPM = opt("--박자", 78); DUR = opt("--길이", 20.0); BT = 60.0 / BPM; BAR = 4 * BT
N = int(SR * DUR); rng = np.random.default_rng(7)
L = np.zeros(N); R = np.zeros(N)

def add(sig, t0, gain=1.0, pan=0.0):
    i0 = int(t0 * SR); i1 = min(N, i0 + len(sig))
    if i1 <= i0 or i0 < 0: return
    g_l, g_r = gain * np.sqrt(0.5 * (1 - pan)), gain * np.sqrt(0.5 * (1 + pan))
    L[i0:i1] += sig[: i1 - i0] * g_l; R[i0:i1] += sig[: i1 - i0] * g_r

def lp(x, fc):                                             # 한 단 저역 통과
    k = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); acc = 0.0
    for i in range(len(x)): acc = (1 - k) * x[i] + k * acc; y[i] = acc
    return y
def hp(x, fc): return x - lp(x, fc)
def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)

# ── 어쿠스틱 기타 줄: 카플러스-스트롱 (부드러운 손가락, 나일론 느낌) ──
def pluck(f, dur, vel=0.5, bright=0.5):
    n = int(dur * SR); P = max(2, int(round(SR / f)))
    buf = lp(rng.uniform(-1, 1, P), 1200 + 3000 * bright)          # 손가락 살 → 처음부터 둥글게
    y = np.zeros(n); y[:P] = buf
    damp = 0.4985 + 0.0012 * bright
    for i in range(P, n): y[i] = damp * (y[i - P] + y[i - P + 1])
    t = np.arange(n) / SR
    body = lp(y, 2400) + 0.15 * hp(y, 2400) * np.exp(-t * 8)       # 울림통: 높은 쇳소리는 금방 잦아듦
    rel = np.clip((dur - t) / 0.15, 0, 1)
    return body * rel * vel

# ── 피아노 (부드럽게 누른 소리): 배음 몇 개, 높은 배음일수록 빨리 사라짐 ──
def piano(f, dur, vel=0.4):
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for h, g in ((1, 1.0), (2, 0.42), (3, 0.18), (4, 0.09), (5, 0.04)):
        s += g * np.sin(2 * np.pi * f * h * (1 + 0.0004 * h * h) * t) * np.exp(-t * (0.9 + 0.9 * h))
    att = np.minimum(1, t / 0.006); rel = np.clip((dur - t) / 0.3, 0, 1)
    return s * att * rel * vel

CH = [  # (뿌리음, 아르페지오 음들) — 기타 보이싱
    (38, [50, 57, 61, 64, 66]),   # Dmaj7  (D A C# E F#)
    (35, [47, 54, 57, 62, 66]),   # Bm7    (B F# A D F#)
    (31, [43, 50, 54, 59, 62]),   # Gmaj7  (G D F# B D)
    (33, [45, 52, 57, 62, 64]),   # A7sus4 (A E A D E)
]
PAT = [0, 2, 1, 3, 2, 4, 3, 2]      # 8분음표 손가락 순서 (엄지 뿌리음은 박 1·3)
nbar = int(np.ceil(DUR / BAR))
for bar in range(nbar):
    root, notes = CH[bar % 4]; t0 = bar * BAR
    for k, idx in enumerate(PAT):
        tk = t0 + k * BT / 2 + rng.uniform(-0.008, 0.008)              # 사람 손처럼 살짝 흔들림
        add(pluck(mtof(notes[idx]), 2.2, 0.30 + 0.06 * (k % 2 == 0), 0.35), tk, 0.9, pan=-0.35 + 0.7 * idx / 4)
    for b in (0, 2):
        add(pluck(mtof(root + 12), 2.8, 0.42, 0.2), t0 + b * BT, 0.9, pan=-0.1)

# ── 베이스 (2마디부터, 둥근 사인) ──
for bar in range(1, nbar):
    root, _ = CH[bar % 4]; f = mtof(root); t0 = bar * BAR
    for dt, du in ((0, 1.8 * BT), (2.5 * BT, 1.3 * BT)):
        n = int(du * SR); t = np.arange(n) / SR
        s = (np.sin(2 * np.pi * f * t) + 0.15 * np.sin(4 * np.pi * f * t)) * np.minimum(1, t / 0.02) * np.clip((du - t) / 0.1, 0, 1)
        add(s, t0 + dt, 0.32)

# ── 붓 드럼 (2마디부터): 낮고 부드러운 킥, 붓으로 쓸어내는 스네어, 셰이커 ──
def softkick():
    n = int(0.4 * SR); t = np.arange(n) / SR; f = 50 + 40 * np.exp(-t * 25)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)
def brush(sweep=False):
    n = int((0.5 if sweep else 0.18) * SR); t = np.arange(n) / SR
    env = np.sin(np.pi * np.clip(t / (0.5 if sweep else 0.18), 0, 1)) ** (1.5 if sweep else 0.4) * (1 if sweep else np.exp(-t * 18))
    return hp(lp(rng.standard_normal(n), 5000), 1200) * env
def shaker():
    n = int(0.09 * SR); t = np.arange(n) / SR
    return hp(rng.standard_normal(n), 6000) * np.sin(np.pi * t / 0.09) ** 2
for bar in range(1, nbar):
    t0 = bar * BAR
    add(softkick(), t0, 0.55); add(softkick(), t0 + 2.5 * BT, 0.35)
    for b in (1, 3): add(brush(), t0 + b * BT, 0.16, pan=0.1)
    add(brush(True), t0 + 3.2 * BT, 0.07, pan=0.15)
    for e in range(8): add(shaker(), t0 + e * BT / 2 + (0.03 if e % 2 else 0), 0.05 if e % 2 else 0.035, pan=0.4)

# ── 피아노 멜로디 (3마디부터): D 장조 펜타토닉, 길고 느리게 — 반복되면 조금 바꿈 ──
MEL = [  # (마디 안 박, 음, 길이 박)
    [(0, 78, 1.5), (1.5, 76, 0.5), (2, 73, 2)],
    [(0, 74, 1.5), (1.5, 73, 0.5), (2, 71, 2)],
    [(0, 71, 1), (1, 74, 1), (2, 76, 2)],
    [(0, 73, 3), (3, 76, 1)],
]
for bar in range(2, nbar):
    for b, m, d in MEL[(bar - 2) % 4]:
        add(piano(mtof(m), d * BT + 0.8, 0.22), bar * BAR + b * BT + 0.01, 0.8, pan=0.2)

# ── 파도 (아주 작게): 느리게 밀려왔다 빠지는 쉬이 소리 ──
WV = opt("--파도", 0.5)
if WV > 0:
    t = np.arange(N) / SR; nz = lp(rng.standard_normal(N), 900)
    env = 0.35 + 0.65 * (0.5 - 0.5 * np.cos(2 * np.pi * t / 7.5)) ** 2
    L += nz * env * 0.05 * WV; R += np.roll(nz, 2000) * env * 0.05 * WV

# ── 마무리: 살짝 둥글게, 앞 0.3초 서서히 · 끝 2초 잦아듦 ──
L, R = lp(L, 11000), lp(R, 11000)
t = np.arange(N) / SR; fade = np.minimum(1, t / 0.3) * np.clip((DUR - t) / 2.0, 0, 1) ** 1.5
L *= fade; R *= fade
mx = max(np.abs(L).max(), np.abs(R).max()); L, R = np.tanh(L / mx * 1.1) / np.tanh(1.1) * 0.85, np.tanh(R / mx * 1.1) / np.tanh(1.1) * 0.85
st = (np.stack([L, R], 1) * 32767).astype(np.int16)
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
print(f"→ {out}  {DUR:.1f}초, {BPM:.0f} BPM, S자 한 번(두 마디) = {2 * BAR:.2f}초")
