"""민요풍 기타 듀엣(새로 지은 곡) — 가락 기타 + 9/8(세마치) 코드 반주 기타 (사용자 2026-11-30 '여자아나운서 1·4 기타 합주' → '아리랑 느낌과 비슷한 작곡이 나을 듯')
   가락(SCORE)은 아리랑처럼 세마치 9/8·바장조 다섯 음(파솔라도레)·'길게 끌고 짧게 꺾는' 흐름으로 새로 지음 (A-A'-B-A'' 16마디). 표기는 전통악기/아리랑.py 의 parse 와 같음
   --아리랑 을 붙이면 원래 아리랑 가락. 줄 튕김 소리는 기타연주곡.py 와 같은 카플러스-스트롱. --가락쪽 오른쪽|왼쪽 = 가락 기타 소리 위치
   마디(9칸 = 8분음표 9개)마다 가락 음과 잘 맞는 코드(F·Bb·C7·Dm·Gm)를 고르고, 반주는 베이스-화음 8분음표 아르페지오 (2절은 첫 박에 화음을 함께 긁어 조금 더 꽉 차게)
   --곡 동요풍 = 민요풍 동요(밝고 통통 튀게, 빠르게 --칸 0.17 권장)
   --곡 홀로풍 = 홀로아리랑 느낌으로 새로 지은 곡(레 중심, 후렴에서 솟아오름, 끝은 Dm)
   사용: python 실사3D/민요풍기타듀엣.py <결과.wav> [--곡 민요풍|홀로풍|동요풍] [--칸 0.22] [--절 2] [--코드기록 <폴더>]  → <폴더>/코드_가락.json·코드_반주.json (기타샷.py --코드표)"""
import sys, os, json, importlib.util
import numpy as np, soundfile as sf
a = sys.argv[1:]; out = a[0]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
U = float(opt("--칸", "0.22")); VERSES = int(opt("--절", "2")); SR = 44100; BAR = 9 * U
HERE = os.path.dirname(os.path.abspath(__file__))
sp = importlib.util.spec_from_file_location("arirang", os.path.join(HERE, "..", "전통악기", "아리랑.py")); AR = importlib.util.module_from_spec(sp); sp.loader.exec_module(AR)
SCORE = """
a4. ~ a4 g8 f4 g8 | a4. c4 d8 c4. | d4. c4 a8 g4 a8 | g4. ~ g4. r4. |
a4. ~ a4 g8 f4 g8 | a4. c4 d8 f4 d8 | c4. a4 g8 f4 g8 | f4. ~ f4. r4. |
d'4. ~ d4 f8 d4 c8 | c4. a4 c8 d4. | f4. ~ f4 d8 c4 a8 | g4. ~ g4. r4. |
a4. ~ a4 g8 f4 g8 | a4. c4 a8 g4 f8 | d4. f4 g8 f4 d8 | f4. ~ f4. r4.
"""
HOLO = """
d4. f4 g8 a4. | c4 a8 g4 f8 g4. | a4. ~ a4 g8 f4 d8 | d4. ~ d4. r4. |
d4. f4 g8 a4. | c4 d8 c4 a8 g4. | f4. g4 a8 g4 f8 | g4. ~ g4. r4. |
d'4. ~ d4 c8 a4 c8 | d4. f4 d8 c4. | a4. c4 a8 g4 f8 | g4. ~ g4. r4. |
a4. ~ a4 c8 d4 c8 | a4. g4 f8 g4. | f4 g8 a4 g8 f4 d8 | d4. ~ d4. r4.
"""   # 홀로풍(사용자 2026-11-30 '홀로아리랑 느낌의 민요풍 연주곡, 기타 듀엣용' — 원곡(한돌)은 저작권이 있어 쓰지 않고 새로 지음): 레 중심 다섯 음(레파솔라도), 낮고 그리운 앞부분 → 높이 솟는 후렴
DONGYO = """
f4 g8 a4 g8 f4 d8 | f4 g8 a4 c8 a4. | c4 a8 g4 a8 g4 f8 | g4. ~ g4. r4. |
f4 g8 a4 g8 f4 d8 | f4 g8 a4 c8 d4. | c4 a8 g4 f8 g4 a8 | f4. ~ f4. r4. |
c'4 c8 d4 c8 a4 c8 | d4 d8 c4 a8 g4. | a4 a8 c4 a8 g4 f8 | g4. a4 g8 f4. |
c'4 c8 d4 c8 a4 c8 | d4 f8 d4 c8 a4. | c4 a8 g4 a8 g4 f8 | f4. ~ f4. r4.
"""   # 동요풍(사용자 2026-11-30 '민요풍의 동요 연주곡'): 전래동요처럼 밝고 통통 튀게 — '긴-짧은'(4 8) 리듬, 짧은 가락을 묻고 답하듯, 바장조 다섯 음
SONG = opt("--곡", "민요풍") if opt("--곡", "민요풍") in ("홀로풍", "동요풍") else "민요풍"
if SONG == "홀로풍": SCORE = HOLO
if SONG == "동요풍": SCORE = DONGYO
MEL = AR.parse(AR.SCORE if "--아리랑" in a else SCORE)         # [(MIDI|None, 칸)] — 한 절 16마디 (9칸씩)
assert abs(sum(d for _, d in MEL) - 16 * 9) < 1e-6, sum(d for _, d in MEL)
rng = np.random.default_rng(7)
def hz(n): return 440.0 * 2 ** ((n - 69) / 12)
def pluck(f, dur, amp=0.5, bright=0.5):
    n = int(SR * dur); N = max(2, int(SR / f)); buf = rng.uniform(-1, 1, N) * amp
    buf = np.convolve(buf, [bright, 1 - bright], "same"); o = np.empty(n); dec = 0.996 - 0.0000015 * f
    for i in range(n):
        v = buf[i % N]; o[i] = v; buf[i % N] = dec * 0.5 * (v + buf[(i + 1) % N])
    return o * np.minimum(1, np.arange(n) / (0.002 * SR))
INTRO = 2                                                              # 반주만 두 마디
TOTAL = (INTRO + VERSES * 16 + 1) * BAR + 3.0
L = np.zeros(int(TOTAL * SR) + SR); R = np.zeros_like(L)
def put(buf, t, sig):
    i = max(0, int(t * SR)); j = min(len(buf), i + len(sig)); buf[i:j] += sig[: j - i]
# ── 가락(왼쪽 기타) ──
bars_notes = {}                                                        # 마디 → 가락 음 (코드 고르기)
for v in range(VERSES):
    t = (INTRO + v * 16) * BAR
    for m, d in MEL:
        b = int((t / BAR) - INTRO - v * 16 + 1e-6)
        if m is not None:
            bars_notes.setdefault(b, []).extend([m % 12] * max(1, int(d)))
            put(L, t + 0.008 * rng.random(), pluck(hz(m), min(d * U + 0.7, 2.8), 0.55 if v == 0 else 0.6, 0.38))
        t += d * U
# ── 코드 고르기 (바장조) ──
CH = {"F": [53, 57, 60], "Bb": [46, 50, 53, 58], "C7": [48, 52, 55, 58], "Dm": [50, 53, 57], "Gm": [43, 50, 55, 58]}
PREF = {"F": 0.5, "C7": 0.3, "Bb": 0.2, "Dm": 0.1, "Gm": 0.1}
if SONG == "홀로풍":
    CH["A7"] = [45, 49, 52, 55]; PREF = {"Dm": 0.6, "Gm": 0.25, "F": 0.25, "C7": 0.2, "Bb": 0.15, "A7": 0.0}
chord_of = {}
for b in range(16):
    pcs = bars_notes.get(b, [])
    chord_of[b] = max(CH, key=lambda c: sum(p in [x % 12 for x in CH[c]] for p in pcs) + PREF[c])
HOME = "Dm" if SONG == "홀로풍" else "F"; DOM = "A7" if SONG == "홀로풍" else "C7"
chord_of[15] = HOME; chord_of[3] = HOME if SONG == "홀로풍" else chord_of[3]; chord_of[14] = DOM if SONG == "홀로풍" else chord_of.get(14, "C7")
if SONG == "동요풍": chord_of[0] = chord_of[4] = "F"                 # 밝게 시작 (단조로 시작하면 동요 느낌이 안 났음)
LOG = [{"시작초": 0.0, "코드": HOME}, {"시작초": round(BAR, 3), "코드": DOM}]
for v in range(VERSES):
    for b in range(16): LOG.append({"시작초": round((INTRO + v * 16 + b) * BAR, 3), "코드": chord_of[b]})
LOG.append({"시작초": round((INTRO + VERSES * 16) * BAR, 3), "코드": HOME})
# ── 반주(오른쪽 기타): 세마치 9칸 = 3박(점4분) — 박마다 베이스·화음·화음 ──
for e in LOG:
    t0 = e["시작초"]; tones = CH[e["코드"]]; bass = tones[0] - 12 if tones[0] >= 48 else tones[0]
    last = t0 >= (INTRO + VERSES * 16) * BAR - 1e-6
    v2 = t0 >= (INTRO + 16) * BAR - 1e-6
    if last:                                                           # 끝: 두 기타가 함께 F 화음을 길게 긁음
        for k, n in enumerate([bass] + tones + [tones[0] + 12]):
            put(R, t0 + 0.018 * k, pluck(hz(n), 3.2, 0.36, 0.42)); put(L, t0 + 0.02 + 0.018 * k, pluck(hz(n + 12 if n < 55 else n), 3.0, 0.3, 0.4))
        continue
    pat = [bass, tones[1], tones[2], tones[0] if tones[0] >= 48 else tones[0] + 12, tones[1], tones[2], bass + 7, tones[1], tones[2]]
    for k, n in enumerate(pat):
        acc = 0.40 if k % 3 == 0 else 0.24
        put(R, t0 + k * U + 0.006 * rng.random(), pluck(hz(n), 1.5, acc, 0.42))
    if v2:                                                             # 2절: 첫 박에 화음을 살짝 함께 긁음
        for k, n in enumerate(tones): put(R, t0 + 0.012 * (k + 1), pluck(hz(n + 12), 1.2, 0.13, 0.5))
# ── 몸통 울림·잔향·소리 위치 ──
def room(x):
    body = np.zeros(int(0.03 * SR)); body[0] = 1; body[int(0.007 * SR)] = 0.25; body[int(0.013 * SR)] = 0.12
    x = np.convolve(x, body)[: len(x)]; r = np.zeros_like(x)
    for d, g in ((0.031, 0.25), (0.047, 0.2), (0.071, 0.15), (0.113, 0.1), (0.173, 0.07), (0.25, 0.05)):
        k = int(d * SR); r[k:] += x[:-k] * g
    return x + r
L, R = room(L), room(R)
if opt("--가락쪽", "오른쪽") == "오른쪽": L, R = R, L                         # L·R 은 가락·반주 → 소리 위치로 (기본: 가락 = 오른쪽 사람 1번, 사용자 2026-11-30)
left = 0.72 * L + 0.32 * R; right = 0.32 * L + 0.72 * R
mix = np.stack([left, right], 1)[: int(TOTAL * SR)]; mix = mix / np.abs(mix).max() * 0.85
fade = int(2.5 * SR); mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
sf.write(out, mix, SR); print("길이", round(len(mix) / SR, 1), "초 →", out)
if "--코드기록" in a:
    d_ = opt("--코드기록", "."); os.makedirs(d_, exist_ok=True)
    base = {"빠르기": round(60 / (3 * U), 1), "박초": round(3 * U, 4), "길이초": round(len(mix) / SR, 3), "코드": LOG}
    json.dump(dict(base, 아르페지오_초당=round(1 / U, 3)), open(os.path.join(d_, "코드_반주.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(dict(base, 아르페지오_초당=round(1 / U * 0.6, 3)), open(os.path.join(d_, "코드_가락.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("코드:", " ".join(chord_of[b] for b in range(16)), "→", d_)
