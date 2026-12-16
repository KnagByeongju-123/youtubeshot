"""살사 연주곡 (사용자 2026-12-16 '살사댄스와 연주곡은?') — 새로 지은 가락, 살사 기본 짜임
   악기 = VCSL 실제 녹음(CC0, 출처 표기 불필요): 콩가(콩가·킨토·툼바)·봉고·클라베·카우벨·귀로·셰이커·스타인웨이 그랜드 피아노
          베이스만 코드로 합성(뜯는 소리). 패드(길게 깔리는 화음)는 쓰지 않음(CLAUDE.md)
   짜임: 클라베 2-3 · 피아노 몬투노(엇박 반복 리듬, 화음이 반 박 먼저 바뀜) · 베이스 툼바오(2박 반·4박, 다음 화음 밑음을 미리) ·
         콩가 툼바오(2박 슬랩, 4박·4박 반 열린 소리) · 봉고 마르티요 · 카우벨 4분음 · 귀로 · 셰이커
   화음(가단조 8마디): Am | Dm | G | C | F | Dm | E7 | E7
   구성: 피아노 몬투노 혼자(4마디) → 타악기 들어옴 → 피아노 가락(8마디) → 쉬어 가기(타악기만 2마디) → 모두 → 끝 한 방
   사용: .supertonic_venv/bin/python -X utf8 실사3D/살사연주곡.py <결과.wav> [--길이 40] [--빠르기 180]"""
import sys, os, wave, subprocess, numpy as np
from scipy.signal import fftconvolve

a = sys.argv[1:]; out = a[0]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
SR = 48000
L = float(opt("--길이", 40)); BPM = float(opt("--빠르기", 180)); B = 60 / BPM; BAR = 4 * B; E = B / 2
rng = np.random.default_rng(7)
N = int((L + 2.5) * SR); mix = np.zeros((N, 2))

# ── 녹음 받기 (VCSL, 내용 없이 복제해 둔 곳에서 고른 파일만) ──
HERE = os.path.dirname(os.path.abspath(__file__))
VD = os.path.join(HERE, "..", "models", "드럼소리_VCSL"); TMP = os.path.join(VD, "_vcsl")
P = "Membranophones/Struck Membranophones/"; I = "Idiophones/Struck Idiophones/"; PN = "Chordophones/Zithers/Grand Piano, Steinway B/Sus/"
PITCH = ["C", "D", "E", "F#", "G#", "A#"]                     # 피아노는 온음마다 녹음됨 → 반음은 조금 늘이고 줄여 씀
NAMES = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
PIANO = {}
for o in range(1, 8):
    for p in PITCH:
        m = 12 * (o + 1) + NAMES[p]
        if 33 <= m <= 96: PIANO[m] = PN + f"JHPiano_Sus_Close_{p}{o}_vl3_rr1.wav"
FILES = {"콩가슬랩": [P + f"Conga/Conga_HitN_v{v}_rr{r}_Sum.wav" for v in (2, 3) for r in (1, 2)],
         "콩가막음": [P + f"Conga/Conga_HitFM_v{v}_rr{r}_Sum.wav" for v in (1, 2) for r in (1, 2)],
         "킨토": [P + f"Conga/Quinto_HitN_v{v}_rr1_Sum.wav" for v in (2, 3)],
         "툼바": [P + f"Conga/Tumba_HitN_v{v}_rr{r}_Sum.wav" for v in (2, 3) for r in (1, 2)],
         "봉고높": [P + f"Bongos/BongoH_Hit1_v{v}_rr{r}_Mid.wav" for v in (2, 3) for r in (1, 2)],
         "봉고낮": [P + f"Bongos/BongoL_Hit1_v{v}_rr{r}_Mid.wav" for v in (2, 3) for r in (1, 2)],
         "클라베": [I + "Claves/Claves1_Hit_v2_rr1_Mid.wav", I + "Claves/Claves1_Hit_v3_rr1_Mid.wav"],
         "카우벨": [I + "Cowbells/Cowbell1_Normal_v2_rr1_Mid.wav", I + "Cowbells/Cowbell1_Normal_v3_rr1_Mid.wav"],
         "카우벨막음": [I + "Cowbells/Cowbell1_Muted_v2_rr1_Mid.wav"],
         "귀로": [I + "Guiro/Guiro_Med_rr1_Mid.wav", I + "Guiro/Guiro_Hit_rr1_Mid.wav"],
         "셰이커": [I + f"Shaker, Small/Mid_ShakerDouble_{d}_rr{r}.wav" for d in ("Down", "Up") for r in (1, 2)]}
allf = [f for v in FILES.values() for f in v] + list(PIANO.values())
loc = lambda f: os.path.join(VD, "살사", os.path.basename(f))
if not all(os.path.exists(loc(f)) for f in allf):
    os.makedirs(os.path.join(VD, "살사"), exist_ok=True)
    if not os.path.isdir(TMP):
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", "https://github.com/sgossner/VCSL", TMP], check=True, env={**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"})
    need = [f for f in allf if not os.path.exists(loc(f))]
    for k in range(0, len(need), 40): subprocess.run(["git", "-C", TMP, "checkout", "-q", "HEAD", "--"] + need[k:k + 40], check=True)
    for f in need: os.replace(os.path.join(TMP, f), loc(f))

def load(path, keep=None, fade=0.05):
    with wave.open(path) as w:
        sw = w.getsampwidth(); raw = np.frombuffer(w.readframes(w.getnframes()), np.uint8); sr = w.getframerate(); nc = w.getnchannels()
    if sw == 3:                                                    # 24비트 녹음
        b3 = raw.reshape(-1, 3).astype(np.int32); x = (b3[:, 0] | (b3[:, 1] << 8) | (b3[:, 2] << 16)); x = np.where(x >= 2 ** 23, x - 2 ** 24, x) / 2 ** 23
    else: x = raw.view(np.int16 if sw == 2 else np.int32) / (32768 if sw == 2 else 2 ** 31)
    x = x.astype(np.float32).reshape(-1, nc)
    if x.shape[1] == 1: x = np.repeat(x, 2, 1)
    if sr != SR: x = np.stack([np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)
    a_ = np.abs(x).max(1); i0 = int(np.argmax(a_ > a_.max() * 0.05)); x = x[max(0, i0 - int(0.002 * SR)):]
    if keep:
        n = int(keep * SR); x = x[:n + int(fade * SR)].copy()
        if len(x) > n: x[n:] *= np.linspace(1, 0, len(x) - n)[:, None]
    return x / max(1e-6, np.abs(x).max())
S = {k: [load(loc(f), 0.5 if k != "귀로" else 0.6) for f in v] for k, v in FILES.items()}
PS = {m: load(loc(f), 1.6, 0.4) for m, f in PIANO.items()}

def add(sig, t, g=1.0, pan=0.0):
    i = int(t * SR)
    if i < 0 or i >= N: return
    m = min(len(sig), N - i); mix[i:i + m, 0] += sig[:m, 0] * g * (1 - pan) ; mix[i:i + m, 1] += sig[:m, 1] * g * (1 + pan)
cnt = {}
def hit(k, t, g=1.0, pan=0.0):
    c = cnt.get(k, 0); cnt[k] = c + 1
    add(S[k][c % len(S[k])], t + rng.normal(0, 0.004), g * (0.9 + 0.2 * rng.random()), pan)   # 사람 손처럼 조금씩 어긋나고 세기가 다름
def piano(m, t, g=1.0, dur=None, pan=0.0):
    base = min(PS, key=lambda k: abs(k - m)); s = PS[base]; d = m - base
    if d:
        r = 2 ** (d / 12); n = int(len(s) / r); s = np.stack([np.interp(np.arange(n) * r, np.arange(len(s)), s[:, c]) for c in (0, 1)], 1)
    if dur:
        n = int(dur * SR); s = s[:n + int(0.06 * SR)].copy()
        if len(s) > n: s[n:] *= np.linspace(1, 0, len(s) - n)[:, None]
    add(s, t + rng.normal(0, 0.003), g, pan)
def bass(m, t, g=1.0, dur=None):                                    # 뜯는 베이스: 밑음 + 배음, 빨리 어두워짐
    dur = dur or E * 1.6; f = 440 * 2 ** ((m - 69) / 12); n = int((dur + 0.15) * SR); tt = np.arange(n) / SR
    env = np.minimum(1, tt / 0.006) * np.exp(-tt / (dur * 0.9)); env[int(dur * SR):] *= np.linspace(1, 0, n - int(dur * SR))
    w = np.sin(2 * np.pi * f * tt) + 0.45 * np.exp(-tt * 9) * np.sin(4 * np.pi * f * tt) + 0.2 * np.exp(-tt * 16) * np.sin(6 * np.pi * f * tt)
    s = np.tanh(1.4 * w * env)[:, None].repeat(2, 1); add(s, t, 0.55 * g)

GUIT = "--기타없음" not in a                                     # 나일론 기타(사용자 2026-12-16 '기타 연주도 옆에' — 화면 속 연주자와 맞춤): 8분음표 아르페지오, 카플러스-스트롱 줄 튕김
_kc = {}
def guitar(m, t, g=1.0, dur=0.9):
    f = 440 * 2 ** ((m - 69) / 12); n = int(dur * SR); Np = max(2, int(round(SR / f)))
    key = (m, n)
    if key not in _kc:
        buf = rng.uniform(-1, 1, Np); buf = np.convolve(buf, [0.5, 0.5], "same"); out_ = np.zeros(n); dec = 0.997 - 0.000002 * f
        for k_ in range(n):                                          # 줄을 평균 내며 되먹임
            v = buf[k_ % Np]; out_[k_] = v; buf[k_ % Np] = dec * 0.5 * (v + buf[(k_ + 1) % Np])
        out_ = np.convolve(out_, np.exp(-np.arange(int(0.004 * SR)) / (0.0012 * SR)), "same")   # 나무 몸통 울림(짧게)
        out_ *= np.minimum(1, np.linspace(0, 40, n)); _kc[key] = out_ / max(1e-6, np.abs(out_).max())
    s = _kc[key][:, None].repeat(2, 1); add(s, t + rng.normal(0, 0.004), 0.30 * g, 0.35)
# ── 화음·가락 ──
CH = [("A", "m"), ("D", "m"), ("G", ""), ("C", ""), ("F", ""), ("D", "m"), ("E", "7"), ("E", "7")]
def tones(ch):
    r, q = ch; root = NAMES[r]; iv = {"m": (0, 3, 7), "": (0, 4, 7), "7": (0, 4, 7, 10)}[q]
    return root, [root + x for x in iv]
def near(pc, lo):                                               # lo 이상에서 가장 가까운 그 음
    m = lo + ((pc - lo) % 12); return m
MEL = [(0, "E5", 1.5), (1.5, "D5", .5), (2, "C5", 1), (3, "B4", .5), (3.5, "C5", .5), (4, "A4", 2.5), (7, "E4", 1),   # 박, 음, 길이 — 새로 지은 가락
       (8, "F4", .5), (8.5, "A4", .5), (9, "D5", 1.5), (10.5, "C5", .5), (11, "B4", 1), (12, "D5", .5), (12.5, "B4", 1), (14, "G4", 2),
       (16, "C5", .5), (16.5, "E5", .5), (17, "G5", 1.5), (18.5, "F5", .5), (19, "E5", 1), (20, "C5", 1), (21, "A4", 1), (22, "C5", .5), (22.5, "F5", 1.5),
       (24, "E5", 1), (25, "D5", .5), (25.5, "C5", .5), (26, "B4", 1), (27, "G#4", .5), (27.5, "B4", .5), (28, "E5", 3)]
def mid(nm): return 12 * (int(nm[-1]) + 1) + NAMES[nm[:-1]]

NB = int(L / BAR); T0 = 0.15
SEC = {}                                                           # 마디별 구성
for b in range(NB):
    if b < 4: SEC[b] = "피아노"
    elif b < 12: SEC[b] = "모두"
    elif b < 20: SEC[b] = "가락"
    elif b < 22: SEC[b] = "쉼"
    else: SEC[b] = "가락" if b < NB - 1 else "끝"
for b in range(NB):
    t = T0 + b * BAR; s = SEC[b]; ch = CH[b % 8]; nx = CH[(b + 1) % 8]; root, tn = tones(ch); nroot, ntn = tones(nx)
    if s == "끝":                                                  # 끝 한 방: 모두 첫 박에 맞춰 치고 울림
        for m in (45, 57, 60, 64, 69): piano(m, t, 0.5)
        bass(33, t, 1.3, 1.5); hit("툼바", t, 1.0); hit("콩가슬랩", t, 0.8); hit("카우벨", t, 0.6); hit("클라베", t, 0.5)
        break
    perc = s in ("모두", "가락", "쉼")
    # 클라베 2-3: 앞 마디(2쪽) 2박·3박, 뒤 마디(3쪽) 1박·2박 반·4박
    if perc:
        side = b % 2
        for x in ((1, 2) if side == 0 else (0, 1.5, 3)): hit("클라베", t + x * B, 0.55, 0.3)
    if perc:                                                       # 콩가 툼바오(한 마디 8칸): 막음·막음·슬랩·막음·막음·막음·열림(툼바)·열림
        pat = ["콩가막음", None, "콩가슬랩", "콩가막음", "콩가막음", None, "툼바", "툼바"]
        for k, nm in enumerate(pat):
            if nm: hit(nm, t + k * E, {"콩가막음": 0.35, "콩가슬랩": 0.8, "툼바": 0.75}[nm], -0.35)
        if b % 4 == 3: hit("킨토", t + 7.5 * E / 1, 0.5, -0.5)
    if s in ("모두", "가락"):                                       # 카우벨 4분음(큰 종), 봉고 마르티요(8분, 4박 낮은 봉고)
        for k in range(4): hit("카우벨", t + k * B, 0.42 if k % 2 == 0 else 0.32, 0.45)
        for k in range(8): hit("봉고낮" if k in (3, 7) else "봉고높", t + k * E, 0.3 if k % 2 else 0.22, 0.2)
        for k in range(8): hit("셰이커", t + k * E, 0.12 if k % 2 else 0.18, -0.15)
        if b % 2 == 0: hit("귀로", t, 0.25, 0.1)
    if s == "쉼":                                                   # 쉬어 가기: 타악기만, 마지막 박에 봉고 몰아침
        for k in range(4): hit("봉고높", t + (6 + k * 0.5) * E, 0.4, 0.2)
    # 베이스 툼바오: 2박 반 = 5도, 4박 = 다음 화음 밑음(미리)
    if s in ("모두", "가락"):
        bass(near(root + 7, 36), t + 1.5 * B, 1.0); bass(near(nroot, 33), t + 3 * B, 1.1, E * 2.6)
        if b == 4: bass(near(root, 33), t, 1.0)
    # 피아노 몬투노(두 마디 16칸): 엇박 반복, 7·15칸은 다음 화음을 미리 — 두 옥타브로 겹쳐 침
    if s != "쉼":
        hits_ = [0, 2, 3, 5, 6, 7] if b % 2 == 0 else [1, 2, 4, 5, 7]
        top = [near(x, 64) for x in tn]; ntop = [near(x, 64) for x in ntn]
        for k in hits_:
            use = ntop if k == 7 else top; v = sorted(use)
            mel = v[(k * 2 + b) % len(v)]; lo = v[(k + 1) % len(v)] - 12
            g = 0.32 if s == "피아노" else 0.24
            piano(mel, t + k * E, g, E * 0.9, -0.1); piano(mel - 12, t + k * E, g * 0.8, E * 0.9, -0.1); piano(lo, t + k * E, g * 0.55, E * 0.9, -0.1)
    if GUIT and s != "쉼":                                          # 기타: 밑음(낮게) - 화음 음들 위아래로 8분음표 (가락 구간은 조금 작게)
        lo_ = near(root, 40); up_ = sorted(near(x, 52) for x in tn)[:3]; seq = [lo_, up_[0], up_[1], up_[2], up_[1], up_[0], up_[1], up_[2]]
        for k, m in enumerate(seq): guitar(m, t + k * E, (0.9 if k == 0 else 0.65) * (0.75 if s == "가락" else 1.0), 0.9)
    if s == "가락":                                                 # 피아노 오른손 가락(옥타브)
        bb = (b - (12 if b < 20 else 22)) % 8; tm = bb * 4
        for (st, nm, du) in MEL:
            if tm <= st < tm + 4: m = mid(nm); tt_ = t + (st - tm) * B; piano(m + 12, tt_, 0.38, du * B * 0.95, 0.15); piano(m, tt_, 0.3, du * B * 0.95, 0.15)

# ── 울림·마무리 ──
irn = int(1.4 * SR); ir = rng.normal(0, 1, (irn, 2)) * np.exp(-np.arange(irn) / SR / 0.35)[:, None]; ir[0] = 1.0
ir[1:] *= 0.06
wet = np.stack([fftconvolve(mix[:, c], ir[:, c])[:N] for c in (0, 1)], 1)
y = mix * 0.85 + wet * 0.35
y /= max(1e-6, np.percentile(np.abs(y), 99.9)); y = np.tanh(y * 0.9) * 0.85
fade = int(0.8 * SR); y[-fade:] *= np.linspace(1, 0, fade)[:, None]
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
mp3 = out.rsplit(".", 1)[0] + ".mp3"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", out, "-b:a", "192k", mp3])
print("살사 연주곡:", out, "·", mp3, f"({L:.0f}초, {BPM:.0f} BPM, {NB}마디)")
