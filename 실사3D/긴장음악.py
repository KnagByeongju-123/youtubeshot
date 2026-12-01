"""스케이트보드 영상용 '긴장감 있는' 배경음 (직접 합성한 오리지널 곡 — 저작권 걱정 없음, 사용자 2026-12-01 '더 긴장된 음악으로')
  로파이음악.py 와 같은 박자 틀(96 BPM, 한 마디 2.5초, 15초 = 6마디, 점프 6.88초 · 착지 7.5초)
  D 단조: Dm – B♭ – Gm – A7(♭9) (두 박씩), 쉬지 않는 8분음표 베이스(같은 음을 두드림), 시계 초침 같은 곧은 16분 하이햇, 짧게 끊는 신스 화음
  1마디: 심장 박동 킥(쿵-쿵) + 째깍 소리 + 낮은 드론
  2~3마디: 드럼·베이스·화음, 점프까지 소리가 점점 차오름(필터가 열리고 상승음이 커짐), 마지막 박에 모두 멈춤
  4마디 첫 박(착지): 깊게 떨어지는 저음(서브 드롭) + 심벌 + 강한 킥 → 5~6마디 더 세게(킥 두 번, 높은 긴장음) → 끝은 저음 울림으로 끊음
사용: python 실사3D/긴장음악.py <결과.wav> [--박자 96] [--길이 15] [--착지마디 4]
"""
import sys, wave
import numpy as np

a = sys.argv[1:]; out = a[0]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
SR = 44100; BPM = opt("--박자", 96); DUR = opt("--길이", 15.0); BT = 60.0 / BPM; BAR = 4 * BT
LAND_BAR = int(opt("--착지마디", 4)); T_LAND = (LAND_BAR - 1) * BAR; T_JUMP = T_LAND - BT
N = int(SR * DUR); rng = np.random.default_rng(23)
L = np.zeros(N); R = np.zeros(N)

def add(sig, t0, gain=1.0, pan=0.0):
    i0 = int(t0 * SR); i1 = min(N, i0 + len(sig))
    if i1 <= i0 or i0 < 0: return
    L[i0:i1] += sig[: i1 - i0] * gain * np.sqrt(0.5 * (1 - pan)); R[i0:i1] += sig[: i1 - i0] * gain * np.sqrt(0.5 * (1 + pan))

def lp(x, fc):
    fc = np.broadcast_to(np.asarray(fc, float), x.shape); k = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); acc = 0.0
    for i in range(len(x)): acc = (1 - k[i]) * x[i] + k[i] * acc; y[i] = acc
    return y
def hp(x, fc): return x - lp(x, fc)
def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)
def env(n, att=0.005, dec=8.0): t = np.arange(n) / SR; return np.minimum(1, t / att) * np.exp(-t * dec)

def saw(f, dur):                                                     # 톱니파(두 개를 살짝 어긋나게 → 두껍고 날카로움)
    n = int(dur * SR); t = np.arange(n) / SR
    return sum(2 * ((f * d * t + ph) % 1) - 1 for d, ph in ((1.0, 0.0), (1.006, 0.3), (0.994, 0.6))) / 3

CHORDS = [[62, 65, 69], [58, 62, 65], [55, 58, 62], [57, 61, 64, 70]]   # Dm, B♭, Gm, A7(♭9 = B♭)
ROOTS = [38, 34, 31, 33]
def build_amt(t):                                                    # 점프까지 차오르는 정도 0→1 (2마디 동안), 착지 뒤 1
    return np.clip((t - BAR) / (T_JUMP - BAR), 0, 1) ** 1.5 if t < T_LAND else 1.0

# ── 짧게 끊는 신스 화음 (8분음표 1·3·6번째에, 긴장되게 엇박) ──
nchords = int(np.ceil(DUR / (2 * BT)))
for c in range(nchords):
    t0 = c * 2 * BT; ch = CHORDS[c % 4]
    if t0 < BAR or T_JUMP <= t0 < T_LAND: continue
    for e8 in (0, 3, 6):
        ts = t0 + e8 * BT / 2
        if ts >= DUR or T_JUMP <= ts < T_LAND: continue
        amt = build_amt(ts); dur = 0.16
        s = sum(saw(mtof(m), dur) for m in ch) / len(ch) * env(int(dur * SR), 0.003, 14)
        s = lp(s, 700 + 4500 * amt)                                   # 차오를수록 밝게
        add(s, ts, 0.3 + 0.45 * amt, pan=(-0.3 if e8 == 3 else 0.3))

# ── 쉬지 않는 8분음표 베이스 (같은 음 두드림) ──
for c in range(nchords):
    t0 = c * 2 * BT; f = mtof(ROOTS[c % 4])
    if t0 < BAR * 0.5: continue
    for e8 in range(4):
        ts = t0 + e8 * BT / 2
        if ts >= DUR or T_JUMP <= ts < T_LAND: continue
        n = int(0.2 * SR); t = np.arange(n) / SR
        s = np.tanh(2.2 * (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t))) * env(n, 0.004, 9)
        add(lp(s, 900), ts, 0.42 * (1.15 if e8 == 0 else 0.85))

# ── 드럼 ──
def kick(vel=1.0, low=45):
    n = int(0.45 * SR); t = np.arange(n) / SR; f = low + 90 * np.exp(-t * 30)
    return np.tanh(1.8 * (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7) + 0.35 * rng.standard_normal(n) * np.exp(-t * 300))) * vel
def snare(vel=1.0):
    n = int(0.3 * SR); t = np.arange(n) / SR
    return (0.9 * hp(lp(rng.standard_normal(n), 7000), 1200) * np.exp(-t * 18) + 0.5 * np.sin(2 * np.pi * 200 * t) * np.exp(-t * 25)) * vel
def tick(vel=1.0):                                                   # 째깍(시계 초침)
    n = int(0.03 * SR); t = np.arange(n) / SR
    return hp(rng.standard_normal(n), 5000) * np.exp(-t * 180) * vel + 0.4 * np.sin(2 * np.pi * 3200 * t) * np.exp(-t * 250) * vel
def crash():
    n = int(2.5 * SR); t = np.arange(n) / SR; return hp(rng.standard_normal(n), 4000) * np.exp(-t * 1.6) * 0.55

for bar in range(1, 7):
    b0 = (bar - 1) * BAR
    for b in range(4):
        tb = b0 + b * BT
        if T_JUMP <= tb < T_LAND or tb >= DUR: continue
        if bar == 1:                                                 # 심장 박동: 쿵-쿵 (박마다)
            add(kick(0.7, 40), tb, 0.9); add(kick(0.45, 40), tb + 0.17, 0.9)
            add(tick(0.6), tb + BT / 2, 0.5, pan=0.5); continue
        amt = build_amt(tb); after = tb >= T_LAND
        if b in (0, 2): add(kick(1.0), tb, 0.95)
        if after and b in (1, 3): add(kick(0.7), tb + 0.75 * BT, 0.85)          # 착지 뒤: 킥 하나 더 (더 몰아침)
        if b in (1, 3): add(snare(1.0), tb, 0.55 + 0.15 * amt)
        for s16 in range(4):                                         # 곧은 16분 하이햇 (스윙 없음)
            if s16 % 2 or after or amt > 0.3: add(tick(0.45 + 0.25 * (s16 == 2)), tb + s16 * BT / 4, 0.35, pan=0.4)
    if bar == LAND_BAR - 1:                                          # 점프 직전: 스네어 몰아치기(16분 셋잇단처럼 빨라짐)
        for k in range(8):
            add(snare(0.35 + 0.08 * k), b0 + 2 * BT + k * BT / 8, 0.4)

# ── 낮은 드론(긴장 깔림) + 점프까지 상승음 ──
n_d = int(T_JUMP * SR); t_d = np.arange(n_d) / SR
drone = (np.sin(2 * np.pi * mtof(26) * t_d) + 0.5 * np.sin(2 * np.pi * mtof(26) * 1.5 * t_d + 0.3)) * 0.12
drone *= np.minimum(1, t_d / 1.0)
add(lp(drone, 400), 0.0, 1.0)
n_r = int((T_JUMP + BT * 0.95 - BAR) * SR); t_r = np.arange(n_r) / SR; frac = t_r / t_r[-1]
rise_f = 200 * 2 ** (frac * 4.5)                                     # 쉬익 상승: 높아지는 노이즈 + 올라가는 음
riser = hp(rng.standard_normal(n_r), 600) * frac ** 2.0 * 0.55 + np.sin(2 * np.pi * np.cumsum(rise_f) / SR) * frac ** 2.5 * 0.3   # 차오름을 크게 (0.22·0.12 는 약했음)
add(riser, BAR, 1.0)
# ── 착지: 서브 드롭(깊게 떨어지는 저음) + 심벌 + 킥 ──
n_s = int(1.6 * SR); t_s = np.arange(n_s) / SR; fs_ = 60 * np.exp(-t_s * 1.2) + 28
add(np.tanh(2 * np.sin(2 * np.pi * np.cumsum(fs_) / SR)) * np.exp(-t_s * 1.6) * 0.7, T_LAND, 1.0)
add(crash(), T_LAND, 0.85, pan=-0.2); add(kick(1.3), T_LAND, 1.0)
# ── 착지 뒤: 높은 긴장음(두 음이 반음 차이로 떨림) ──
n_h = int((DUR - T_LAND - 1.0) * SR); t_h = np.arange(n_h) / SR
hi = (np.sin(2 * np.pi * mtof(81) * t_h) + np.sin(2 * np.pi * mtof(82) * t_h)) * 0.035 * np.minimum(1, t_h / 2.0) * (1 + 0.5 * np.sin(2 * np.pi * 6 * t_h))
add(hi, T_LAND + 0.5, 1.0, pan=0.2)
# ── 끝: 마지막 0.6초 앞에서 모두 끊고 저음 한 번 울림 ──
i_c = int((DUR - 0.75) * SR); L[i_c:] *= 0.0; R[i_c:] *= 0.0
n_e = int(0.75 * SR); t_e = np.arange(n_e) / SR
add(np.sin(2 * np.pi * mtof(26) * t_e) * np.exp(-t_e * 4) * 0.8, DUR - 0.75, 1.0)
add(kick(1.1), DUR - 0.75, 0.9)

L = lp(L, 11000); R = lp(R, 11000)
fade = np.minimum(1, np.arange(N) / (0.03 * SR)); L *= fade; R *= fade
mx = max(np.abs(L).max(), np.abs(R).max()); L, R = np.tanh(L / mx * 1.4) / np.tanh(1.4) * 0.89, np.tanh(R / mx * 1.4) / np.tanh(1.4) * 0.89
st = (np.stack([L, R], 1) * 32767).astype(np.int16)
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
print(f"→ {out}  {DUR:.1f}초, {BPM:.0f} BPM, 점프 {T_JUMP:.2f}초 · 착지 {T_LAND:.2f}초")
