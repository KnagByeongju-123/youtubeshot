"""MIDI 가락을 기타 연주곡(멜로디 + 아르페지오 반주)으로 합성 — 카플러스-스트롱 줄 튕김 + 몸통 울림 + 약한 잔향 (사용자 2026-11-29 '연주곡을 줘', 「위스키다르 가는 길」)
   사용: python 실사3D/기타연주곡.py <가락.mid> <결과.wav> [--빠르기 84] [--트랙 1]
   마디(2박)마다 가락 음과 가장 잘 맞는 화음을 골라(G단조 근처) 베이스-화음 8분음표 아르페지오로 깜"""
import sys
import numpy as np
import mido, soundfile as sf
a = sys.argv[1:]; mid, out = a[0], a[1]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
BPM = float(opt("--빠르기", "84")); TR = int(opt("--트랙", "1")); SR = 44100; BEAT = 60 / BPM
m = mido.MidiFile(mid); tt = 0; on = {}; notes = []
for msg in m.tracks[TR]:
    tt += msg.time
    if msg.type == "note_on" and msg.velocity > 0: on[msg.note] = tt
    elif msg.type in ("note_off", "note_on") and msg.note in on: notes.append((on.pop(msg.note) / m.ticks_per_beat, tt / m.ticks_per_beat, msg.note))
END = max(e for _, e, _ in notes); TOTAL = (END + 2) * BEAT + 3
rng = np.random.default_rng(5)
def pluck(f, dur, amp=0.5, bright=0.5):
    """카플러스-스트롱: 잡음으로 채운 줄을 평균 내며 되먹임 → 줄 튕김 소리"""
    n = int(SR * dur); N = max(2, int(SR / f)); buf = rng.uniform(-1, 1, N) * amp
    buf = np.convolve(buf, [bright, 1 - bright], "same"); out_ = np.empty(n); decay = 0.996 - 0.0000015 * f
    for i in range(n):
        v = buf[i % N]; out_[i] = v; buf[i % N] = decay * 0.5 * (v + buf[(i + 1) % N])
    att = np.minimum(1, np.arange(n) / (0.002 * SR)); return out_ * att
mix = np.zeros(int(SR * TOTAL) + SR)
def put(t, sig):
    i = int(t * SR); mix[i:i + len(sig)] += sig[:len(mix) - i]
hz = lambda n: 440 * 2 ** ((n - 69) / 12)
# 멜로디
for s, e, n in notes:
    put(s * BEAT + 0.01 * rng.random(), pluck(hz(n), min((e - s) * BEAT + 0.6, 2.5), 0.55, 0.35))
# 반주: 2박 마디마다 화음 고르기
CH = {"Gm": [55, 58, 62], "Cm": [48, 51, 55], "D7": [50, 54, 57, 60], "Eb": [51, 55, 58], "F": [53, 57, 60], "Bb": [46, 50, 53]}
for bar in range(int(np.ceil(END / 2))):
    b0 = bar * 2; pcs = [n % 12 for s, e, n in notes if b0 <= s < b0 + 2 for _ in range(max(1, int((e - s) * 4)))]
    best = max(CH, key=lambda c: sum(p in [x % 12 for x in CH[c]] for p in pcs) + (0.5 if c == "Gm" else 0))
    tones = CH[best]; bass = tones[0] - 12 if tones[0] > 47 else tones[0]
    pat = [bass, tones[1], tones[2], tones[1]] * 2                          # 8분음표 4개 × 2박
    for k, n in enumerate(pat):
        put((b0 + k * 0.5) * BEAT, pluck(hz(n), 1.4, 0.32 if k % 4 else 0.42, 0.45))
# 몸통 울림(짧은 되울림 몇 개) + 약한 잔향
body = np.zeros(int(0.03 * SR)); body[0] = 1; body[int(0.007 * SR)] = 0.25; body[int(0.013 * SR)] = 0.12
mix = np.convolve(mix, body)[:len(mix)]
rev = np.zeros_like(mix)
for d, g in ((0.031, 0.25), (0.047, 0.2), (0.071, 0.15), (0.113, 0.1), (0.173, 0.07)):
    k = int(d * SR); rev[k:] += mix[:-k] * g
mix = mix + rev; mix = mix[: int(SR * TOTAL)]; mix = mix / np.abs(mix).max() * 0.85
fade = int(2 * SR); mix[-fade:] *= np.linspace(1, 0, fade)
sf.write(out, np.stack([mix, mix], 1), SR); print("길이", round(len(mix) / SR, 1), "초 →", out)
