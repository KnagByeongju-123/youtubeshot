"""MIDI 가락을 기타 연주곡(멜로디 + 아르페지오 반주)으로 합성 — 카플러스-스트롱 줄 튕김 + 몸통 울림 + 약한 잔향 (사용자 2026-11-29 '연주곡을 줘', 「위스키다르 가는 길」)
   사용: python 실사3D/기타연주곡.py <가락.mid> <결과.wav> [--빠르기 84] [--트랙 1] [--북 국악|다르부카|없음] [--북크기 0.8] [--분위기 보통|슬픔] [--이조 -5] [--조 장조(D장조 밝은 화음)] [--멜로디 0.45] [--기타 고급(기본)|보통 (줄 소리)] [--기타울림 고급(기본)|보통 (몸통 울림)]
   마디(2박)마다 가락 음과 가장 잘 맞는 화음을 골라(G단조 근처) 베이스-화음 8분음표 아르페지오로 깜"""
import sys
import numpy as np
import mido, soundfile as sf
a = sys.argv[1:]; mid, out = a[0], a[1]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
SAD = opt("--분위기", "보통") == "슬픔"      # 느리고 우울하게 (사용자 2026-11-29 '느린 곡으로, 우울한 느낌 있게')
BPM = float(opt("--빠르기", "56" if SAD else "84")); TR = int(opt("--트랙", "1")); SR = 44100; BEAT = 60 / BPM
m = mido.MidiFile(mid); tt = 0; on = {}; notes = []
for msg in m.tracks[TR]:
    tt += msg.time
    if msg.type == "note_on" and msg.velocity > 0: on[msg.note] = tt
    elif msg.type in ("note_off", "note_on") and msg.note in on: notes.append((on.pop(msg.note) / m.ticks_per_beat, tt / m.ticks_per_beat, msg.note))
TP = int(opt("--이조", "0"))                       # 반음 단위로 옮김 (노래가 너무 높았음 → -5, 사용자 2026-11-29)
notes = [(s_, e_, n_ + TP) for s_, e_, n_ in notes]
END = max(e for _, e, _ in notes); TOTAL = (END + 2) * BEAT + 3
rng = np.random.default_rng(5)
def pluck(f, dur, amp=0.5, bright=0.5):
    """카플러스-스트롱: 잡음으로 채운 줄을 평균 내며 되먹임 → 줄 튕김 소리"""
    n = int(SR * dur); N = max(2, int(SR / f)); buf = rng.uniform(-1, 1, N) * amp
    buf = np.convolve(buf, [bright, 1 - bright], "same"); out_ = np.empty(n); decay = 0.996 - 0.0000015 * f
    for i in range(n):
        v = buf[i % N]; out_[i] = v; buf[i % N] = decay * 0.5 * (v + buf[(i + 1) % N])
    att = np.minimum(1, np.arange(n) / (0.002 * SR)); return out_ * att
GQ = opt("--기타", "고급") == "고급"                                     # 기타는 고급 소리가 기본(사용자 2026-12-04 '기타가 고급이면 내는 특유의 소리를 기억해 두라') = 실사3D/고급기타.py, 예전 소리는 --기타 보통
GB = opt("--기타울림", "고급") == "고급"                                  # 기타 몸통 울림은 고급 울림이 기본(사용자 2026-12-04 '고급이 있으면 그 울림을 기타 기본에') — 줄 소리는 --기타 로 고름
import os as _os; _G = {}; exec(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "고급기타.py"), encoding="utf-8").read(), _G)
if GQ:
    _pl0 = pluck
    def pluck(f, dur, amp=0.5, bright=0.5): return _G["pluck_hq"](f, dur, amp, bright)
mix = np.zeros(int(SR * TOTAL) + SR)
def put(t, sig):
    i = max(0, int(t * SR))
    if i >= len(mix): return
    k = min(len(sig), len(mix) - i); mix[i:i + k] += sig[:k]
hz = lambda n: 440 * 2 ** ((n - 69) / 12)
# 멜로디
MEL = float(opt("--멜로디", "1"))                 # 노래와 함께면 기타 멜로디를 작게 (노래합성.py)
for s, e, n in notes:
    if MEL <= 0: break
    lag = rng.normal(0.025, 0.012) if SAD else 0.01 * rng.random()       # 슬픔: 사람이 치듯 살짝 늦게·흔들리게
    put(s * BEAT + max(0, lag), pluck(hz(n), min((e - s) * BEAT + (1.2 if SAD else 0.6), 3.5 if SAD else 2.5), (0.5 if SAD else 0.55) * (MEL if s >= 16 else 1.0), 0.18 if SAD else 0.35))   # 전주(16박 전)는 그대로
# 반주: 2박 마디마다 화음 고르기
CH = {"Gm": [55, 58, 62], "Cm": [48, 51, 55], "D7": [50, 54, 57, 60], "Eb": [51, 55, 58], "F": [53, 57, 60], "Bb": [46, 50, 53]}
HOME = "Gm"
if opt("--조", "") == "장조":   # D장조 밝은 화음(사용자 2026-12-15 거리 걷기 배경음 — 기본 화음표는 G단조뿐이라 밝은 곡이 어둡게 들림)
    CH = {"D": [50, 54, 57], "G": [55, 59, 62], "A7": [45, 49, 52, 55], "Bm": [47, 50, 54], "Em": [52, 55, 59]}; HOME = "D"
CHORD_LOG = []
for bar in range(int(np.ceil(END / 2))):
    b0 = bar * 2; pcs = [n % 12 for s, e, n in notes if b0 <= s < b0 + 2 for _ in range(max(1, int((e - s) * 4)))]
    best = max(CH, key=lambda c: sum(p in [(x + TP) % 12 for x in CH[c]] for p in pcs) + (0.5 if c == HOME else 0))
    CHORD_LOG.append({"시작초": round(b0 * BEAT, 3), "코드": best})
    tones = [x + TP for x in CH[best]]
    if TP < -2: tones = [x + 12 if x < 45 else x for x in tones]        # 너무 낮아지면 한 옥타브 올림
    bass = tones[0] - 12 if tones[0] > 47 else tones[0]
    pat = [bass, tones[1], tones[2], tones[1]] * 2                          # 8분음표 4개 × 2박
    for k, n in enumerate(pat):
        if SAD:                                                             # 여리게, 낮은 음은 길게
            put((b0 + k * 0.5) * BEAT + max(0, rng.normal(0.015, 0.01)), pluck(hz(n), 3.0 if k % 4 == 0 else 1.8, 0.3 if k % 4 == 0 else 0.17, 0.25))
        else:
            put((b0 + k * 0.5) * BEAT, pluck(hz(n), 1.4, 0.32 if k % 4 else 0.42, 0.45))
# 북: 다르부카(중동 손북) 장단 (사용자 2026-11-29 '북소리도 추가') — 둠(가운데, 낮음)·텍(가장자리, 높고 짧음)·카(작은 텍)
#   2박 마디: 둠(0) 텍(0.75) 둠(1.0, 약하게) 텍(1.5) 카(1.75), 네 마디마다 끝 박에 텍 몰아치기. 폰 스피커에서도 들리게 둠에 치는 순간 배음(200~400Hz)
def dum(amp):
    n = int(0.45 * SR); t = np.arange(n) / SR; f = 70 + 60 * np.exp(-t / 0.03)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.16)
    over = (np.sin(2 * np.pi * 230 * t) * 0.5 + np.sin(2 * np.pi * 370 * t) * 0.3) * np.exp(-t / 0.05)
    hit = rng.normal(0, 1, n) * np.exp(-t / 0.008) * 0.25
    return (body + over + hit) * amp
def tek(amp, short=1.0):
    n = int(0.12 * SR); t = np.arange(n) / SR; nz = rng.normal(0, 1, n); nz = nz - np.convolve(nz, np.ones(6) / 6, "same")   # 높은 잡음
    ring = np.sin(2 * np.pi * 820 * t) * 0.6 + np.sin(2 * np.pi * 1340 * t) * 0.35
    return (nz * 0.6 + ring) * np.exp(-t / (0.025 * short)) * amp
BUK = opt("--북", "국악")
if BUK == "국악":
    # 국악 북 (사용자 2026-11-29 '한국 국악용 북 만든 거'): 전통악기/공통.py 의 big_drum (낮고 탁하게, 폰에서도 치는 순간이 들림, BUK_LOW)
    #   2박 마디: 첫 박 세게·둘째 박 중간·뒷박 작게, 네 마디마다 점점 세게(KKW_SWELL) + 마지막 마디는 끝을 '쿵쿵쿵' 몰아침
    import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "전통악기")); import 공통 as K
    DV = float(opt("--북크기", "0.8")); bars = int(np.ceil(END / 2)) + 1
    for bar in range(bars):
        b0 = bar * 2
        if b0 * BEAT > TOTAL - 2.5: break
        sw = K.KKW_SWELL[bar % 4]
        hits = [(0, 1.0), (1.0, 0.6), (1.5, 0.35)] if bar % 4 != 3 else [(0, 1.0), (1.0, 0.65), (1.25, 0.8), (1.5, 1.0)]
        if SAD: hits = [(0, 0.55)] if bar % 2 == 0 else []                  # 슬픔: 두 마디에 한 번 여리게 '쿵' (심장 소리처럼)
        for pos, f in hits:
            f = f * sw * (0.93 + 0.14 * rng.random())
            snd = K.big_drum(62 * K.BUK_LOW, 1.2 if f > 0.75 else 0.7, rng)
            put((b0 + pos) * BEAT + rng.normal(0, 0.004), snd * DV * min(f, 1.3) ** 1.4)
elif BUK == "다르부카":
    DV = float(opt("--북크기", "0.55"))
    for bar in range(int(np.ceil(END / 2)) + 1):
        b0 = bar * 2
        if b0 * BEAT > TOTAL - 2.5: break
        last = bar % 4 == 3
        for pos, kind, amp in ((0, "d", 1.0), (0.75, "t", 0.7), (1.0, "d", 0.55), (1.5, "t", 0.8), (1.75, "k", 0.45)):
            if last and pos >= 1.5: continue
            put((b0 + pos) * BEAT, dum(amp * DV) if kind == "d" else tek(amp * DV, 0.7 if kind == "k" else 1.0))
        if last:                                                                # 몰아치기: 16분음표 텍 4번, 점점 세게
            for j in range(4): put((b0 + 1.0 + j * 0.25) * BEAT, tek(DV * (0.5 + 0.15 * j)))
# 몸통 울림(짧은 되울림 몇 개) + 약한 잔향
body = np.zeros(int(0.03 * SR)); body[0] = 1; body[int(0.007 * SR)] = 0.25; body[int(0.013 * SR)] = 0.12
mix = _G["guitar_body"](mix) if GB else np.convolve(mix, body)[:len(mix)]
rev = np.zeros_like(mix)
TAPS = ((0.031, 0.25), (0.047, 0.2), (0.071, 0.15), (0.113, 0.1), (0.173, 0.07))
if SAD: TAPS = TAPS + ((0.23, 0.12), (0.31, 0.1), (0.41, 0.08), (0.53, 0.06), (0.67, 0.045), (0.83, 0.03))   # 길고 깊은 울림
for d, g in TAPS:
    k = int(d * SR); rev[k:] += mix[:-k] * g
mix = mix + rev; mix = mix[: int(SR * TOTAL)]; mix = mix / np.abs(mix).max() * 0.85
fade = int(2 * SR); mix[-fade:] *= np.linspace(1, 0, fade)
sf.write(out, np.stack([mix, mix], 1), SR); print("길이", round(len(mix) / SR, 1), "초 →", out)
if "--코드기록" in a:                                                   # 영상의 손(코드 바꾸기·튕기는 박자)을 음악에 맞추는 기록
    import json
    json.dump({"빠르기": BPM, "박초": BEAT, "길이초": round(len(mix) / SR, 3), "아르페지오_초당": 2 / BEAT * 2, "코드": CHORD_LOG}, open(opt("--코드기록", ""), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("코드 기록 →", opt("--코드기록", ""))
