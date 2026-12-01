"""스케이트보드 영상용 로파이 힙합 배경음 (직접 합성한 오리지널 곡 — 저작권 걱정 없음, 사용자 2026-12-01 '스케이트보드 영상의 배경음악' → 로파이 힙합, 15초)
  96 BPM (한 마디 2.5초 → 15초 = 6마디), 화음 Fmaj7 – Em7 – Dm7 – Cmaj7(9) 를 두 박씩(한 마디에 두 화음)
  1마디: 레코드판 지직 소리 + 먹먹한 전자피아노(드럼 없음)
  2~3마디: 붐뱁 드럼(킥·스네어·스윙 하이햇) + 베이스 + 전자피아노
  3마디 마지막 박(점프 = --점프 초, 기본 7.0): 드럼이 멈추고 소리가 위로 솟음(노이즈 상승)
  4마디 첫 박(착지 = 7.5초): 심벌 + 낮은 킥으로 다시 터짐 → 5~6마디 그루브, 끝은 테이프가 느려지며 멈춤
사용: python 실사3D/로파이음악.py <결과.wav> [--박자 96] [--길이 15] [--착지마디 4]
"""
import sys, wave
import numpy as np

a = sys.argv[1:]; out = a[0]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
SR = 44100; BPM = opt("--박자", 96); DUR = opt("--길이", 15.0); BT = 60.0 / BPM; BAR = 4 * BT
LAND_BAR = int(opt("--착지마디", 4))                     # 착지 = 이 마디의 첫 박 (1부터 셈)
T_LAND = (LAND_BAR - 1) * BAR; T_JUMP = T_LAND - BT       # 점프 = 착지 한 박 전
N = int(SR * DUR); rng = np.random.default_rng(11)
L = np.zeros(N); R = np.zeros(N)

def add(sig, t0, gain=1.0, pan=0.0):
    i0 = int(t0 * SR); i1 = min(N, i0 + len(sig))
    if i1 <= i0: return
    g_l, g_r = gain * np.sqrt(0.5 * (1 - pan)), gain * np.sqrt(0.5 * (1 + pan))
    L[i0:i1] += sig[: i1 - i0] * g_l; R[i0:i1] += sig[: i1 - i0] * g_r

def lp(x, fc):                                             # 한 단 저역 통과 (먹먹하게)
    k = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); acc = 0.0
    for i in range(len(x)): acc = (1 - k) * x[i] + k * acc; y[i] = acc
    return y

def hp(x, fc): return x - lp(x, fc)

def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)

# ── 전자피아노(로즈 느낌): FM 종소리 + 트레몰로 + 살짝 흔들리는 음정(테이프) ──
def epiano(f, dur, vel=0.6):
    n = int(dur * SR); t = np.arange(n) / SR
    wob = 1 + 0.0025 * np.sin(2 * np.pi * 0.7 * t + rng.uniform(0, 6))          # 테이프 흔들림
    idx = 1.6 * np.exp(-t * 6) + 0.25
    ph = 2 * np.pi * f * np.cumsum(wob) / SR
    s = np.sin(ph + idx * np.sin(ph * 1.0)) * np.exp(-t * 1.1) + 0.25 * np.sin(2 * ph) * np.exp(-t * 3)
    s *= (1 + 0.18 * np.sin(2 * np.pi * 4.5 * t))                               # 트레몰로
    att = np.minimum(1, t / 0.008); rel = np.minimum(1, (dur - t) / 0.12).clip(0, 1)
    return s * att * rel * vel

CHORDS = [[53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60], [48, 52, 55, 59, 62]]   # Fmaj7, Em7, Dm7, Cmaj9 (낮은 쪽 보이싱)
ROOTS = [41, 40, 38, 36]
nchords = int(np.ceil(DUR / (2 * BT)))
for c in range(nchords):
    t0 = c * 2 * BT; ch = CHORDS[c % 4]
    for k, m in enumerate(ch):                                                   # 살짝 흩어 누름(스트럼)
        add(lp(epiano(mtof(m), 2 * BT + 0.25, 0.32), 2600), t0 + 0.012 * k + rng.uniform(0, 0.006), 0.9, pan=-0.25 + 0.5 * k / len(ch))
    if c % 2 == 1 and t0 + BT * 1.5 < DUR:                                       # 마디 끝 작은 멜로디(높은 음 두 개)
        top = ch[-1] + 12
        for j, (dt, m) in enumerate(((1.5 * BT, top), (1.75 * BT, top - 3))):
            add(lp(epiano(mtof(m), 0.5, 0.18), 3200), t0 + dt + 0.02, 0.8, pan=0.3)

# ── 드럼 ──
def kick(vel=1.0):
    n = int(0.5 * SR); t = np.arange(n) / SR; f = 45 + 75 * np.exp(-t * 28)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7) + 0.3 * rng.standard_normal(n) * np.exp(-t * 300)
    return np.tanh(1.6 * s) * vel
def snare(vel=1.0):
    n = int(0.35 * SR); t = np.arange(n) / SR
    nz = hp(lp(rng.standard_normal(n), 6000), 900) * np.exp(-t * 16); tone = np.sin(2 * np.pi * 185 * t) * np.exp(-t * 22)
    return (0.9 * nz + 0.5 * tone) * vel
def hat(vel=1.0, open_=False):
    n = int((0.25 if open_ else 0.06) * SR); t = np.arange(n) / SR
    return hp(rng.standard_normal(n), 7000) * np.exp(-t * (14 if open_ else 70)) * vel
def crash():
    n = int(2.2 * SR); t = np.arange(n) / SR
    return hp(rng.standard_normal(n), 4500) * np.exp(-t * 1.8) * 0.5
SW = 0.58                                                                         # 스윙(16분음표 뒤쪽을 늦춤)
def groove(bar_t, last_bar=False, fill=False):
    for b in range(4):
        tb = bar_t + b * BT
        if b in (0, 2) or (b == 3 and fill): add(kick(1.0 if b == 0 else 0.8), tb + (0.5 * BT if b == 2 and fill else 0), 0.9)
        if b == 2: add(kick(0.55), tb + 0.75 * BT, 0.8)
        if b in (1, 3): add(snare(0.9), tb + 0.01, 0.55, pan=0.05)
        for s16 in range(4):
            off = (s16 // 2) * 0.5 * BT + (s16 % 2) * (SW * 0.5 * BT)
            if s16 % 2 == 0 or rng.random() < 0.5: add(hat(0.35 if s16 % 2 else 0.5), tb + off, 0.35, pan=0.35)

for bar in range(1, 7):
    bt0 = (bar - 1) * BAR
    if bar == 1: continue                                                         # 1마디: 드럼 없이
    if bar == LAND_BAR - 1:                                                       # 점프 전 마디: 마지막 박에서 드럼이 멈춤
        for b in range(3):
            tb = bt0 + b * BT
            if b in (0, 2): add(kick(0.9), tb, 0.9)
            if b == 1: add(snare(0.9), tb, 0.55)
            for s16 in (0, 1): add(hat(0.45), tb + s16 * SW * 0.5 * BT, 0.35, pan=0.35)
        continue
    groove(bt0)
# 점프: 노이즈가 위로 솟음(한 박) / 착지: 심벌 + 깊은 킥 + 낮은 붐
n_r = int(BT * SR); t_r = np.arange(n_r) / SR; rise = rng.standard_normal(n_r)
rise = hp(rise, 800) * (t_r / BT) ** 2 * 0.35
add(rise, T_JUMP, 1.0)
add(crash(), T_LAND, 0.8, pan=-0.2); add(kick(1.2), T_LAND, 1.0)
n_b = int(1.2 * SR); t_b = np.arange(n_b) / SR; add(np.sin(2 * np.pi * 42 * t_b) * np.exp(-t_b * 2.5) * 0.6, T_LAND, 1.0)

# ── 베이스: 화음 뿌리음, 박에 맞춰 부드럽게 ──
for c in range(nchords):
    t0 = c * 2 * BT; f = mtof(ROOTS[c % 4])
    if t0 < BAR: continue
    for dt, du in ((0, 0.9 * BT), (1.25 * BT, 0.6 * BT)):
        if T_JUMP <= t0 + dt < T_LAND: continue
        n = int(du * SR); t = np.arange(n) / SR
        s = (np.sin(2 * np.pi * f * t) + 0.2 * np.sin(4 * np.pi * f * t)) * np.minimum(1, t / 0.01) * np.minimum(1, (du - t) / 0.05)
        add(s, t0 + dt, 0.45)

# ── 레코드판 지직 + 잔잔한 쉿 ──
cr = np.zeros(N); pos = rng.integers(0, N, int(DUR * 18)); cr[pos] = rng.uniform(-1, 1, len(pos)) * rng.uniform(0.2, 1.0, len(pos))
cr = hp(cr, 1500) * 0.5 + hp(rng.standard_normal(N), 3000) * 0.012
L += cr * 0.35; R += np.roll(cr, 37) * 0.35

# ── 마무리: 전체 먹먹하게(테이프), 1마디는 더 먹먹하게(라디오에서 들리듯 시작), 킥에 맞춰 살짝 숨쉬기, 끝은 테이프가 느려지며 멈춤 ──
def tape(x):
    full = lp(x, 9000); muff = lp(x, 900)
    w = np.clip((np.arange(N) / SR - (BAR - 0.4)) / 0.4, 0, 1)                    # 1마디 끝에서 먹먹함이 풀림
    return muff * (1 - w) + full * w
L, R = tape(L), tape(R)
duck = np.ones(N)
for bar in range(2, 7):
    for b in (0, 2):
        tk = (bar - 1) * BAR + b * BT
        if T_JUMP <= tk < T_LAND: continue
        i0 = int(tk * SR); n = int(0.25 * SR); i1 = min(N, i0 + n)
        duck[i0:i1] *= 1 - 0.25 * np.exp(-np.arange(i1 - i0) / SR * 12)
L *= duck; R *= duck
STOP = 0.9                                                                         # 끝 0.9초: 테이프가 느려지며 멈춤(음정이 내려감)
i_s = int((DUR - STOP) * SR)
for ch in (L, R):
    seg = ch[i_s:].copy(); n = len(seg); t = np.arange(n) / n
    rate = (1 - t) ** 1.5; src = np.cumsum(rate); src = src / src[-1] * (n - 1) * 0.55
    ch[i_s:] = np.interp(src, np.arange(n), seg) * (1 - t) ** 0.6
fade = np.minimum(1, np.arange(N) / (0.05 * SR)); L *= fade; R *= fade
mx = max(np.abs(L).max(), np.abs(R).max()); L, R = np.tanh(L / mx * 1.3) / np.tanh(1.3) * 0.89, np.tanh(R / mx * 1.3) / np.tanh(1.3) * 0.89
st = (np.stack([L, R], 1) * 32767).astype(np.int16)
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
print(f"→ {out}  {DUR:.1f}초, {BPM:.0f} BPM, 점프 {T_JUMP:.2f}초 · 착지 {T_LAND:.2f}초")
