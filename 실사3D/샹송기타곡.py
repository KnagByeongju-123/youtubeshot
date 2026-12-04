"""샹송 기타 연주곡 — 악보(json)의 가락·마디 화음으로 기타(줄 튕김 합성) + 아코디언(뮈제트) (사용자 2026-11-29 샹송 편: 파리 다리 밑, 서서 연주)
   악보 json: {"이름", "박자": 3 또는 6(6/8), "한박": 8분음표·4분음표 길이 단위(초당이 아니라 1 = 그 음표), "빠르기": 1분에 '한박' 수,
              "가락": [[음(MIDI, 0=쉼), 길이(한박 단위)], ...] (첫 마디 못갖춘마디면 앞에 쉼표로 채움), "화음": ["F", "C7", ...] (마디마다, "-" = 없음)}
   반주: 마디 첫 박에 베이스, 나머지는 화음 음을 손가락으로 하나씩(6/8 = 베이스-3도-5도-베이스(5도)-3도-5도, 3/4 = 쿵-짝-짝 아르페지오)
   아코디언: 가락을 한 옥타브 아래로 여리게 따라 부름(--아코디언 0 이면 없음), 둘째 판(--반복 2)엔 조금 더 크게
   사용: python 실사3D/샹송기타곡.py <악보.json> <결과.wav> [--마디 0-8] [--반복 1] [--전주 2] [--아코디언 0.35] [--코드기록 <json>] [--이조 0] [--기타 고급(기본)|보통 (줄 소리)] [--기타울림 고급(기본)|보통 (몸통 울림)]"""
import sys, json
import numpy as np, soundfile as sf
a = sys.argv[1:]; song = json.load(open(a[0], encoding="utf-8")); out = a[1]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
SR = 44100; U = 60 / float(opt("--빠르기", song["빠르기"]))           # 한박(단위 음표) 길이 초
BAR = song["박자"]; TP = int(opt("--이조", "0")); rng = np.random.default_rng(11)
mel = [(n + TP if n else 0, d) for n, d in song["가락"]]; chords = song["화음"]
b0, b1 = (int(x) for x in opt("--마디", f"0-{len(chords)}").split("-")); REP = int(opt("--반복", "1")); INTRO = int(opt("--전주", "2"))
hz = lambda n: 440 * 2 ** ((n - 69) / 12)
ROOT = {"C": 48, "C#": 49, "Db": 49, "D": 50, "Eb": 51, "E": 52, "F": 53, "F#": 54, "G": 55, "Ab": 56, "A": 57, "Bb": 58, "B": 59}
def tones(c):
    r = c[:2] if len(c) > 1 and c[1] in "b#" else c[:1]; q = c[len(r):]; R = ROOT[r] + TP
    iv = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "maj7": (0, 4, 7, 11), "dim": (0, 3, 6)}[q]
    return [R + i for i in iv]
def pluck(f, dur, amp, bright=0.3):
    n = int(SR * dur); N = max(2, int(SR / f)); buf = rng.uniform(-1, 1, N) * amp
    for _ in range(3): buf = np.convolve(buf, [bright, 1 - bright], "same")       # 처음 잡음을 더 둥글게 (높은 딸깍 소리 줄임)
    o = np.empty(n); dec = 0.996 - 0.0000015 * f
    for i in range(n):
        v = buf[i % N]; o[i] = v; buf[i % N] = dec * 0.5 * (v + buf[(i + 1) % N])
    return o * np.minimum(1, np.arange(n) / (0.008 * SR)) ** 1.5             # 튕기는 순간을 부드럽게 (2ms 는 '탁' 하는 딸깍 소리가 났음, 사용자 2026-11-29)
GQ = opt("--기타", "고급") == "고급"                                     # 기타는 고급 소리가 기본(사용자 2026-12-04 '기타가 고급이면 내는 특유의 소리를 기억해 두라') = 실사3D/고급기타.py, 예전 소리는 --기타 보통
GB = opt("--기타울림", "고급") == "고급"                                  # 기타 몸통 울림은 고급 울림이 기본(사용자 2026-12-04 '고급이 있으면 그 울림을 기타 기본에') — 줄 소리는 --기타 로 고름
import os as _os; _G = {}; exec(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "고급기타.py"), encoding="utf-8").read(), _G)
if GQ:
    def pluck(f, dur, amp, bright=0.3): return _G["pluck_hq"](f, dur, amp, bright)
def accordion(m, dur, vol):
    n = int(dur * SR); t = np.arange(n) / SR; vib = 1 + 0.004 * np.sin(2 * np.pi * 5.5 * t); s = 0
    for det in (0.0, 0.0045, -0.003):
        ph = 2 * np.pi * np.cumsum(hz(m) * (1 + det) * vib) / SR
        for k in range(1, 7): s = s + np.sin(k * ph) * 0.8 ** (k - 1) / k ** 1.1
    env = np.minimum(1, t / 0.05) * np.clip((dur - t) / 0.08, 0, 1)
    return s * env * vol / 3
# 마디로 나눈 가락 (시작 단위, 길이, 음)
ev = []; pos = 0
for n, d in mel: ev.append((pos, d, n)); pos += d
nb = len(chords); TOTAL = (INTRO * BAR + (b1 - b0) * BAR * REP) * U + 4
mix = np.zeros(int(SR * TOTAL)); LOG = []
def put(t, sig):
    i = max(0, int(t * SR)); k = min(len(sig), len(mix) - i)
    if k > 0: mix[i:i + k] += sig[:k]
def accomp(t0, c):
    tn = tones(c); bass = tn[0] - 12 if tn[0] > 50 else tn[0]; up = [x + 12 if x < 55 else x for x in tn[1:3]]
    pat = [bass, up[0], up[1], tn[2] - 12 if tn[2] > 52 else tn[2], up[0], up[1]] if BAR == 6 else [bass, up[0], up[1], up[0], up[1], up[0]]
    step = U if BAR == 6 else U / 2                                          # 3/4 는 8분음표 6개로 펼침
    for k, n in enumerate(pat):
        put(t0 + k * step + max(0, rng.normal(0.012, 0.006)), pluck(hz(n), 2.6 if k == 0 else 1.6, 0.30 if k == 0 else 0.16, 0.25))
    LOG.append({"시작초": round(t0, 3), "코드": c})
t = 0.0
first = next(c for c in chords[b0:b1] if c != "-")
for _ in range(INTRO): accomp(t, first); t += BAR * U                     # 전주: 첫 화음 반주만
ACC = float(opt("--아코디언", "0.35"))
for r in range(REP):
    base = t - b0 * BAR * U
    for bi in range(b0, b1):
        if chords[bi] != "-": accomp(base + bi * BAR * U, chords[bi])
    for s, d, n in ev:
        if not n or not (b0 * BAR <= s < b1 * BAR): continue
        ts = base + s * U; lag = max(0, rng.normal(0.02, 0.01))
        put(ts + lag, pluck(hz(n), min(d * U + 1.0, 3.0), 0.5, 0.2))
        if ACC > 0: put(ts, accordion(n - 12, d * U * 0.95, ACC * (1.0 if r == 0 else 1.5)))
    t += (b1 - b0) * BAR * U
# 몸통 울림 + 잔향
body = np.zeros(int(0.03 * SR)); body[0] = 1; body[int(0.007 * SR)] = 0.25; body[int(0.013 * SR)] = 0.12
mix = _G["guitar_body"](mix) if GB else np.convolve(mix, body)[:len(mix)]
# 잔향: 띄엄띄엄 메아리를 몇 번 겹치면 '탁탁탁' 하고 끊겨 들렸음(사용자 2026-11-29) → 고르게 퍼지며 잦아드는 울림(1.6초, 높은 소리는 빨리 사라짐)
ir_n = int(1.6 * SR); ti = np.arange(ir_n) / SR; ir = rng.normal(0, 1, ir_n) * np.exp(-ti / 0.38) * np.minimum(1, ti / 0.02)
for _ in range(4): ir = np.convolve(ir, np.ones(5) / 5, "same")
ir = ir / np.sqrt((ir ** 2).sum()) * 0.35
L = len(mix) + ir_n; nf = 1 << (L - 1).bit_length(); rev = np.fft.irfft(np.fft.rfft(mix, nf) * np.fft.rfft(ir, nf), nf)[:len(mix)]
mix = mix + rev; mix = mix / np.abs(mix).max() * 0.85; fade = int(2.5 * SR); mix[-fade:] *= np.linspace(1, 0, fade)
sf.write(out, np.stack([mix, mix], 1), SR); print(song["이름"], "길이", round(len(mix) / SR, 1), "초 →", out)
if "--코드기록" in a:
    beat = U * (3 if BAR == 6 else 1)                                       # 몸짓 박 = 6/8 은 점4분음표, 3/4 는 4분음표
    json.dump({"빠르기": 60 / beat, "박초": beat, "길이초": round(len(mix) / SR, 3), "아르페지오_초당": 1 / U if BAR == 6 else 2 / U, "코드": LOG},
              open(opt("--코드기록", ""), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("코드 기록 →", opt("--코드기록", ""))
