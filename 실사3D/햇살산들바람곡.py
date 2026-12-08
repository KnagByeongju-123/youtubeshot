"""「햇살 산들바람」 — 경쾌한 통기타(2·4박 '착' 뮤트) + 휘파람 가락 + 카혼·탬버린 (새로 지음, 사용자 2026-12-08 '다른 곡으로 하나 더' — 숲길 발걸음과 다른 느낌)
   120BPM 4/4, 한 마디 2초, 8분음표 긁기 → 기타샷.py --오른손 스트로크 --긁기 2.0 과 맞음
   바장조 8마디(16초) + 마지막 울림 4초 = 20초
     가(1~4마디): F C7 Dm Bb — 기타 + 카혼(2마디부터), 휘파람 짧게 부름
     나(5~8마디): F C7 Bb·C7 F — 휘파람이 가락을 노래, 탬버린 더함 → 마지막 F
   코드는 기타샷 손 모양 표에 있는 것만 (F C7 Dm Bb)
   사용: python 실사3D/햇살산들바람곡.py <결과.wav>  → <결과>.json (기타샷 --코드표 용)"""
import sys, os, json, warnings
import numpy as np, soundfile as sf
from scipy.signal import lfilter, butter
warnings.simplefilter("ignore")
a = sys.argv[1:]; out = a[0]
SR = 44100; BPM = 120; BEAT = 60 / BPM; BAR = 4 * BEAT; rng = np.random.default_rng(23)
_G = {}; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "고급기타.py"), encoding="utf-8").read(), _G)
pluck = _G["pluck_hq"]; body = _G["guitar_body"]; hz = lambda n: 440 * 2 ** ((n - 69) / 12)
VO = {"F": (41, 48, 53, 57, 60, 65), "C7": (48, 52, 58, 60, 64), "Dm": (50, 57, 62, 65), "Bb": (46, 53, 58, 62, 65)}   # 실제 운지 음
PROG = [["F"], ["C7"], ["Dm"], ["Bb"], ["F"], ["C7"], ["Bb", "C7"], ["F"]]   # 7마디는 반 마디씩
NB = len(PROG); END = NB * BAR; TOTAL = END + 4.0
gtr = np.zeros(int(SR * TOTAL) + SR); lead = np.zeros_like(gtr); drum = np.zeros_like(gtr)
def put(buf, t, s):
    i = max(0, int(t * SR)); k = min(len(s), len(buf) - i); buf[i:i + k] += s[:k]
_cache = {}
def pl(n, dur, amp, br, sus):
    key = (n, round(dur, 2), round(br, 2), round(sus, 2))
    if key not in _cache: _cache[key] = pluck(hz(n), dur, 1.0, br, sustain=sus)
    return _cache[key] * amp
def strum(t, ch, down, amp, dur):
    v = VO[ch] if down else VO[ch][-4:][::-1]
    for j, n in enumerate(v):
        s = pl(n, dur, amp * (1.0 if down else 0.7) * (0.85 + 0.15 * rng.random()), 0.6 if down else 0.7, 0.5 if dur < 1 else 1.3)
        if dur < 1:
            m = int(SR * (dur + 0.04)); s = s.copy(); s[m:] = 0; s[max(0, m - 1200):m] *= np.linspace(1, 0, min(1200, m))
        put(gtr, t + j * 0.008, s)
def chick(t, amp=0.55):
    """2·4박 '착': 손바닥으로 줄을 덮고 긁어 음 없이 탁 — 짧은 잡음 + 아주 짧은 줄 소리"""
    n = int(0.06 * SR); tt = np.arange(n) / SR; x = rng.normal(0, 1, n); bb, aa = butter(2, [1500 / (SR / 2), 6000 / (SR / 2)], "band")
    put(gtr, t, lfilter(bb, aa, x) * np.exp(-tt * 70) * amp)
# 8칸: 'D . 착 U . U 착 U' — 1박 내림, 2박 착, 2&·3& 올림, 4박 착
PAT = [("D", 1.0), (None, 0), ("X", 1.0), ("U", 0.7), ("D", 0.8), ("U", 0.7), ("X", 1.0), ("U", 0.65)]
LOG = []
for b, chs in enumerate(PROG):
    t0 = b * BAR
    for hi, ch in enumerate(chs):
        LOG.append({"시작초": round(t0 + hi * BAR / len(chs), 3), "코드": ch, "구간": "가" if b < 4 else "나"})
    for k, (kind, amp) in enumerate(PAT):
        if kind is None: continue
        tk = t0 + k * BEAT / 2; ch = chs[min(len(chs) - 1, int(k * len(chs) / 8))]
        if kind == "X": chick(tk + rng.normal(0, 0.003))
        else: strum(tk + rng.normal(0, 0.004), ch, kind == "D", amp * (0.8 if b == 0 else 1.0), BEAT / 2 * 0.8)
strum(END, "F", True, 1.15, 3.5); LOG.append({"시작초": round(END, 3), "코드": "F", "구간": "끝"})
# 휘파람: 사인파 + 약한 2배음 + 숨소리, 0.15초 뒤부터 떨림(비브라토), 음 사이를 살짝 미끄러짐
def whistle(n, dur, amp=1.0, slide_from=None):
    m = int((dur + 0.12) * SR); t = np.arange(m) / SR; f = hz(n) * np.ones(m)
    if slide_from is not None: k = int(0.05 * SR); f[:k] = np.linspace(hz(slide_from), hz(n), k)
    f = f * (1 + 0.012 * np.sin(2 * np.pi * 5.6 * t) * np.clip((t - 0.15) / 0.2, 0, 1))
    ph = 2 * np.pi * np.cumsum(f) / SR; y = np.sin(ph) + 0.08 * np.sin(2 * ph)
    br = rng.normal(0, 1, m); bb, aa = butter(2, [hz(n) * 0.8 / (SR / 2), min(0.95, hz(n) * 2.5 / (SR / 2))], "band"); y += 0.12 * lfilter(bb, aa, br)
    env = np.minimum(1, t / 0.03) * np.clip((dur + 0.12 - t) / 0.12, 0, 1); return y * env * amp
# (마디, 칸, 음, 길이 칸) — 가 구간은 짧은 부름, 나 구간은 노래
MEL = [(1, 4, 81, 1), (1, 5, 79, 1), (1, 6, 77, 2),
       (3, 4, 82, 1), (3, 5, 81, 1), (3, 6, 79, 2),
       (4, 0, 77, 1), (4, 1, 81, 1), (4, 2, 84, 2), (4, 4, 81, 1), (4, 5, 84, 1), (4, 6, 89, 2),
       (5, 0, 88, 3), (5, 3, 84, 1), (5, 4, 82, 2), (5, 6, 79, 2),
       (6, 0, 82, 1), (6, 1, 81, 1), (6, 2, 79, 2), (6, 4, 81, 1), (6, 5, 82, 1), (6, 6, 84, 2),
       (7, 0, 81, 2), (7, 2, 79, 1), (7, 3, 76, 1), (7, 4, 77, 4)]
prev = None
for bar, pos, n, ln in MEL:
    n -= 12   # 휘파람은 C5~F6 쯤이 자연스러움
    put(lead, bar * BAR + pos * BEAT / 2 + rng.normal(0, 0.004), whistle(n, ln * BEAT / 2 * 0.92, 0.5, prev if prev and abs(prev - n) <= 4 else None)); prev = n
put(lead, END, whistle(77 - 12, 2.2, 0.45))
# 카혼(낮은 '둥' 1·3박, 높은 '탁' 2·4박) + 탬버린(나 구간 8분)
def cajon_low():
    t = np.arange(int(0.3 * SR)) / SR; f = 75 + 60 * np.exp(-t * 40); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 12)
def cajon_slap():
    n = int(0.15 * SR); t = np.arange(n) / SR; x = rng.normal(0, 1, n); bb, aa = butter(2, [600 / (SR / 2), 4000 / (SR / 2)], "band")
    return (lfilter(bb, aa, x) * np.exp(-t * 35) + 0.5 * np.sin(2 * np.pi * 220 * t) * np.exp(-t * 30)) * 0.55
def tamb():
    n = int(0.12 * SR); t = np.arange(n) / SR; x = rng.normal(0, 1, n); bb, aa = butter(2, 7000 / (SR / 2), "high")
    jing = sum(np.sin(2 * np.pi * f * t) for f in (5200, 6900, 8300)) * 0.05
    return (lfilter(bb, aa, x) * 0.6 + jing) * np.exp(-t * 30) * 0.22
LOW, SLAP = cajon_low(), cajon_slap()
for b in range(1, NB):
    t0 = b * BAR
    for bt in range(4):
        tt = t0 + bt * BEAT
        put(drum, tt, LOW if bt in (0, 2) else SLAP)
        if bt == 2 and b % 2: put(drum, tt + BEAT / 2, LOW * 0.6)       # 엇박 '둥'
        if b >= 4:
            for h in range(2): put(drum, tt + h * BEAT / 2, tamb() * (1.0 if h else 0.6))
put(drum, END, LOW * 1.2); put(drum, END, tamb() * 1.5)
def chorus(x, ph):
    t = np.arange(len(x)) / SR; d = (0.006 + 0.0015 * np.sin(2 * np.pi * 0.9 * t + ph)) * SR
    idx = np.arange(len(x)) - d; i0 = np.clip(np.floor(idx).astype(int), 0, len(x) - 1); fr = idx - np.floor(idx)
    return x + 0.15 * (x[i0] * (1 - fr) + x[np.clip(i0 + 1, 0, len(x) - 1)] * fr)
bh, ah = butter(2, 70 / (SR / 2), "high"); g = lfilter(bh, ah, body(gtr)); g /= np.abs(g).max() + 1e-9
ld = lead / (np.abs(lead).max() + 1e-9); ldL, ldR = ld.copy(), ld.copy(); dk = int(0.375 * SR); ldR[dk:] += 0.25 * ld[:-dk]
dr = drum / (np.abs(drum).max() + 1e-9)
L = 0.62 * chorus(g, 0.0) + 0.38 * ldL + 0.5 * dr
R = 0.62 * chorus(g, np.pi) + 0.38 * ldR + 0.5 * dr
def room(x, sp):
    y = np.zeros_like(x)
    for dms, fb in ((23.1, 0.72), (27.7, 0.71), (31.3, 0.70), (35.9, 0.69)):
        D = int((dms + sp) * SR / 1000); aa = np.zeros(D + 1); aa[0] = 1; aa[D] = -fb; y += lfilter([1.0], aa, x)
    bl2, al2 = butter(1, 5000 / (SR / 2), "low"); return lfilter(bl2, al2, y) / 4
L = L + 0.16 * room(L, 0.0); R = R + 0.16 * room(R, 1.1)
n = int(SR * TOTAL); st = np.stack([L[:n], R[:n]], 1); st = st / np.abs(st).max() * 0.89
f = int(2.0 * SR); st[-f:] *= np.linspace(1, 0, f)[:, None]
try:
    import pyloudnorm as pyln
    st = pyln.normalize.loudness(st, pyln.Meter(SR).integrated_loudness(st), -14.0); st = 0.89 * np.tanh(st / 0.89)
except ImportError:
    pass
sf.write(out, st, SR)
json.dump({"곡": "햇살 산들바람", "박자": "4/4", "빠르기": BPM, "박초": BEAT, "길이초": round(TOTAL, 1), "긁기_초당왕복": 2.0, "아르페지오_초당": 4.0, "아르구간": None, "연주끝초": END + 0.5, "코드": LOG},
          open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("길이", round(TOTAL, 1), "초 →", out)
