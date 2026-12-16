"""액션 쇼츠 배경음악 (사용자 2026-12-16 '배경음악도 있어야겠어' — 《주머니 속의 손》 시리즈): 매 편 같은 주제 가락 + 그 편 길이·타격 시각에 맞춘 북·베이스
   북 = VCSL 실제 녹음(CC0, 실사3D/드럼소리.py 와 같은 파일 — 없으면 저절로 받음), 베이스·가락·피아노·브라스는 코드로 합성(저작권 없음). 패드(길게 깔리는 화음)는 쓰지 않음(CLAUDE.md)
   구성(기본 45초, D단조 140 BPM): 훅(쾅 + 거꾸로 빨려 드는 소리) → 긴장(심장 박동 큰북·째깍 하이햇·꿈틀대는 베이스) → 싸움(북 전체·베이스 오스티나토·주제 가락)
     타격 시각마다 0.35초 전에 음악이 끊겼다가 '쾅'(큰북 + 크래시 + 브라스 + 낮은 울림) → 여운(피아노로 주제 가락 느리게) → 끝 한 방
   사용: .supertonic_venv/bin/python -X utf8 실사3D/액션배경음.py <결과.wav> [--길이 45] [--긴장 2.6] [--싸움 12] [--여운 35] [--끝 43] [--타격 16.3,23.9,31.6] [--빠르기 140]
   (시각은 초, 타격 시각은 영상의 맞는 장면 시각 — 박에 맞춰 조금 옮김)"""
import sys, os, wave, subprocess, numpy as np

a = sys.argv[1:]; out = a[0]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
SR = 48000
L = float(opt("--길이", 45)); BPM = float(opt("--빠르기", 140)); B = 60 / BPM
T_TEN, T_FIGHT, T_OUT, T_END = (float(opt(k, d)) for k, d in (("--긴장", 2.6), ("--싸움", 12), ("--여운", 35), ("--끝", 43)))
HITS = [float(x) for x in opt("--타격", "16.3,23.9,31.6").split(",") if x]
rng = np.random.default_rng(11)
N = int((L + 1.5) * SR); mix = np.zeros((N, 2)); duck = np.ones(N)          # duck = 타격 직전 끊김(0) 표시
def q(t):            # 박에 맞춤 (싸움 시작 박 기준 반 박 단위)
    return T_FIGHT + round((t - T_FIGHT) / (B / 2)) * (B / 2)
HITS = [q(h) for h in HITS]

# ── 북: VCSL 녹음 ──
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "드럼소리.py"), encoding="utf-8").read()
ns = {"__file__": os.path.join(HERE, "드럼소리.py"), "np": np, "wave": wave}
exec(src[src.index("import os, subprocess"):src.index("def load(")], ns)
VD = ns["VD"]; VF = ns["VFILES"]
if not all(os.path.exists(os.path.join(VD, os.path.basename(f))) for v in VF.values() for f in v): ns["fetch"]()
def load(path, keep=None, fade=0.08):
    with wave.open(path) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, w.getnchannels()) / 32768; sr = w.getframerate()
    if x.shape[1] == 1: x = np.repeat(x, 2, 1)
    if sr != SR: x = np.stack([np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)
    aa = np.abs(x).max(1); i0 = int(np.argmax(aa > aa.max() * 0.05)); x = x[max(0, i0 - int(0.002 * SR)):]
    x = x / (np.abs(x).max() + 1e-9)
    if keep:
        n = int(keep * SR); x = x[:n + int(fade * SR)].copy(); m = len(x)
        if m > n: x[n:] *= np.linspace(1, 0, m - n)[:, None]
    return x
P = lambda k, i=0: os.path.join(VD, os.path.basename(VF[k][i % len(VF[k])]))
D = {"킥": [load(P("큰북", i), 0.32, 0.08) for i in range(2)], "쾅": [load(P("큰북", 0), 2.5, 0.5)],
     "스네어": [load(P("작은북", i), 0.5, 0.12) for i in range(2)], "햇": [load(P("하이햇", i), 0.15, 0.05) for i in range(4)],
     "탐1": [load(P("탐1"), 0.6)], "탐2": [load(P("탐2"), 0.7)], "크래시": [load(P("크래시"), 3.0, 0.8)], "라이드": [load(P("라이드"), 1.5)]}
def put(sig, t, g=1.0, pan=0.0):
    i = int(t * SR)
    if i < 0 or i >= N: return
    if sig.ndim == 1: sig = np.stack([sig, sig], 1)
    m = min(len(sig), N - i); lr = np.array([np.sqrt(0.5 - pan / 2), np.sqrt(0.5 + pan / 2)]) * 1.414
    mix[i:i + m] += sig[:m] * g * lr

# ── 합성 악기 ──
def hz(n): return 440 * 2 ** ((n - 69) / 12)
NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
def mn(s):     # "D3" "Bb2" "C#4"
    b = NOTE[s[0]] + (1 if "#" in s else -1 if "b" in s[1:] else 0); return 12 * (int(s[-1]) + 1) + b
def adsr(n, a=0.005, d=0.1, s=0.7, r=0.08):
    e = np.full(n, s); ia, idd, ir = int(a * SR), int(d * SR), int(r * SR)
    e[:ia] = np.linspace(0, 1, max(ia, 1)); e[ia:ia + idd] = np.linspace(1, s, len(e[ia:ia + idd])); e[-ir:] *= np.linspace(1, 0, ir); return e
def saw(f, dur, bright=1.0, det=0.0, vib=0.0):
    n = int(dur * SR); t = np.arange(n) / SR; ph = 2 * np.pi * f * t + (vib * np.sin(2 * np.pi * 5.5 * t) * np.minimum(1, t / 0.3) if vib else 0)
    out = np.zeros(n); K = int(min(40, 7000 / f) * bright) + 1
    for k in range(1, K + 1): out += np.sin(k * ph) / k * np.exp(-k / (K * 0.55))
    if det: out = 0.6 * out + 0.4 * saw(f * (1 + det), dur, bright)
    return out
def bass(note, t, dur, g=0.5, bright=0.5):
    n = int(dur * SR); x = (saw(hz(mn(note)), dur, bright) + 0.6 * np.sin(2 * np.pi * hz(mn(note)) / 2 * np.arange(n) / SR)) * adsr(n, 0.004, 0.12, 0.55, 0.04)
    put(np.tanh(x * 1.6) * 0.6, t, g)
def lead(note, t, dur, g=0.25, pan=0.15):
    n = int(dur * SR); x = saw(hz(mn(note)), dur, 0.8, det=0.006, vib=0.012) * adsr(n, 0.02, 0.15, 0.8, 0.12); put(x, t, g, pan); put(x, t + 0.11, g * 0.3, -pan)   # 짧은 메아리
def piano(note, t, dur=2.5, g=0.35):
    n = int(dur * SR); tt = np.arange(n) / SR; f = hz(mn(note)); x = np.zeros(n)
    for k, (amp, dec) in enumerate([(1, 1.6), (0.5, 0.9), (0.28, 0.6), (0.14, 0.4), (0.08, 0.25)], 1):
        x += amp * np.sin(2 * np.pi * f * k * (1 + 0.0004 * k * k) * tt) * np.exp(-tt / dec)
    x *= np.minimum(1, tt / 0.004); put(x * 0.5, t, g, -0.1)
def braam(t, dur=1.6, g=0.55, root="D2"):
    n = int(dur * SR); x = np.zeros(n)
    for nn in (root, "A2", "D3"): x += saw(hz(mn(nn)), dur, 0.7, det=0.004)
    x = np.tanh(x * 1.4) * adsr(n, 0.03, 0.3, 0.6, 0.6); put(x * 0.5, t, g)
def sub(t, dur=1.5, g=0.8, f0=55):
    n = int(dur * SR); tt = np.arange(n) / SR; f = f0 * (1 + 1.2 * np.exp(-tt / 0.08)); put(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.5) * 0.9, t, g)
def riser(t0, t1, g=0.25):      # 빨려 드는 숨: 잡음이 점점 커지고 밝아짐
    n = int((t1 - t0) * SR); nz = rng.standard_normal(n); e = np.linspace(0, 1, n) ** 2.5
    lo = np.convolve(nz, np.ones(24) / 24, "same"); x = lo * (1 - np.linspace(0, 1, n)) + (nz - lo) * np.linspace(0, 1, n)
    put(x * e * 0.6, t0, g)
def hit(t):      # 타격 '쾅'
    put(D["쾅"][0], t, 1.25); put(D["크래시"][0], t, 0.55, 0.2); braam(t, 1.4, 0.45); sub(t, 1.2, 0.7)

# ── 훅 ──
hit(0.05); riser(1.2, T_TEN, 0.3)
# ── 긴장: 심장 박동 큰북 + 째깍 하이햇 + 꿈틀대는 베이스 ──
t = T_TEN; k = 0
while t < T_FIGHT - 0.01:
    put(D["킥"][k % 2], t, 0.9); put(D["킥"][(k + 1) % 2], t + B * 0.55, 0.55)            # 쿵-쿵 (심장)
    for s in range(4): put(D["햇"][(k * 4 + s) % 4], t + s * B, 0.18 + 0.1 * (s % 2 == 0), 0.3)
    for s in range(8): bass("D2", t + s * B / 2, B / 2 * 0.9, 0.22 + 0.2 * (t - T_TEN) / (T_FIGHT - T_TEN), 0.25 + 0.5 * (t - T_TEN) / (T_FIGHT - T_TEN))
    t += 4 * B; k += 1
# 주제 맛보기(긴장 끝 두 마디): D-F-E-A
for j, nn in enumerate(["D4", "F4", "E4", "A3"]): piano(nn, T_FIGHT - 8 * B + j * 2 * B, 2.0, 0.28)
riser(T_FIGHT - 2 * B, T_FIGHT, 0.22); put(D["스네어"][0], T_FIGHT - B / 2, 0.5); put(D["스네어"][1], T_FIGHT - B / 4, 0.6)
# ── 싸움 ──
OST = ["D2", "D2", "F2", "D2", "G2", "D2", "F2", "E2"]                  # 베이스 오스티나토(8분음표)
THEME = [("D5", 1), ("F5", 1), ("E5", 0.5), ("D5", 0.5), ("A4", 1), ("C5", 1.5), ("D5", 2.5)]   # 시리즈 주제 가락(박)
THEME2 = [("F5", 1), ("G5", 1), ("A5", 1), ("G5", 0.5), ("F5", 0.5), ("E5", 2), ("D5", 2)]
t = T_FIGHT; bar = 0
while t < T_OUT - 0.01:
    for s in range(8): bass(OST[s], t + s * B / 2, B / 2 * 0.85, 0.42, 0.6)
    for s in range(16): put(D["햇"][s % 4], t + s * B / 4, 0.22 if s % 4 == 0 else 0.13, 0.35)
    for bt in (0, 1.5, 2.5): put(D["킥"][int(bt * 2) % 2], t + bt * B, 1.0)
    for bt in (1, 3): put(D["스네어"][bar % 2], t + bt * B, 0.8)
    if bar % 4 == 3:                                                    # 네 마디마다 탐 몰아치기
        for s, tm in enumerate(["탐1", "탐1", "탐2", "탐2"]): put(D[tm][0], t + 3 * B + s * B / 4, 0.7, -0.3 + 0.2 * s)
    if bar % 4 == 0: put(D["크래시"][0], t, 0.35, -0.2)
    if bar % 4 in (0, 2):                                               # 주제 가락(두 마디 길이)
        ph = THEME if (bar // 2) % 2 == 0 else THEME2; tt = t
        for nn, ln in ph: lead(nn, tt, ln * B * 0.95, 0.2); tt += ln * B
    t += 4 * B; bar += 1
for h in HITS:                                                          # 타격: 0.35초 전 끊김 → 쾅
    i0, i1 = int((h - 0.35) * SR), int(h * SR); duck[i0:i1] = 0.0
    duck[i0 - int(0.02 * SR):i0] = np.linspace(1, 0, int(0.02 * SR))
mix[:, 0] *= duck; mix[:, 1] *= duck
for h in HITS: hit(h)
# ── 여운: 피아노로 주제 가락 느리게 + 낮은 베이스 한 음씩 ──
t = T_OUT; put(D["크래시"][0], t, 0.3)
for nn, ln in THEME: piano(nn.replace("5", "4"), t, max(2.0, ln * B * 2.2), 0.4); t += ln * B * 1.6
for j, nn in enumerate(["D2", "Bb1", "C2", "A1"]): bass(nn, T_OUT + j * 2 * B * 1.6, 2 * B * 1.5, 0.25, 0.2)
# ── 끝 한 방 ──
riser(T_END - 1.0, T_END, 0.2); piano("D6", T_END, 2.5, 0.35); sub(T_END, 1.8, 0.8, 41); put(D["쾅"][0], T_END, 0.9)

# ── 울림(짧은 방 울림) ──
ir_n = int(1.2 * SR); ir = rng.standard_normal((ir_n, 2)) * np.exp(-np.arange(ir_n) / SR / 0.35)[:, None]; ir[0] = 0
M = 1 << int(np.ceil(np.log2(N + ir_n)))
wet = np.stack([np.fft.irfft(np.fft.rfft(mix[:, c], M) * np.fft.rfft(ir[:, c], M), M)[:N] for c in (0, 1)], 1)
y = mix + wet * (0.12 / (np.abs(wet).max() + 1e-9)) * np.abs(mix).max()
y = y[:int((L + 0.8) * SR)]; y[-int(0.8 * SR):] *= np.linspace(1, 0, int(0.8 * SR))[:, None]
y = np.tanh(y / (np.abs(y).max() + 1e-9) * 1.3) * 0.9                    # 살짝 눌러 크기 맞춤
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype(np.int16).tobytes())
mp3 = out.rsplit(".", 1)[0] + ".mp3"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", out, "-b:a", "192k", mp3])
print("배경음:", out, "·", mp3, f"({L:.0f}초, 타격 {', '.join(f'{h:.2f}' for h in HITS)}초)")
