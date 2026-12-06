"""오르골 반복 곡 (사용자 2026-12-06 '오르골 배경음 넣어줘', 고래 섬 정원 샘플): 패드 없이 오르골 소리만(NO_PAD 규칙)
   · 직접 지은 왈츠 4마디(F장조 F–Dm–B♭–C, 90bpm 3/4 = 8초) — 위 가락 + 아래 펼침화음
   · 오르골 소리 = 쇠막대 울림(기본음 + 2배 + 3배 + 5.4배 높은 '팅' 배음, 높은 음일수록 빨리 사라짐) + 작은 방 울림
   · 끝에서 남는 울림을 처음으로 감아 넣음 → 반복 재생해도 끊김 없음
   사용: .supertonic_venv/bin/python 동화움직임/오르골.py <결과.wav> [--초 8] [--최고 0.45]"""
import sys, numpy as np, wave
a = sys.argv[1:]; OUT = a[0]; opt = lambda k, d: a[a.index(k) + 1] if k in a else d
SR = 48000; SEC = float(opt("--초", "8")); N = int(SR * SEC); BEAT = 60 / 90
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def tine(m, vel):
    f = hz(m); d = float(np.clip(2.6 - (m - 60) * 0.06, 0.7, 2.4)); t = np.arange(int(SR * min(d * 3, SEC))) / SR
    s = (np.sin(2 * np.pi * f * t) * np.exp(-t / d) + 0.22 * np.sin(2 * np.pi * 2.0 * f * t) * np.exp(-t / (d * 0.5))
         + 0.10 * np.sin(2 * np.pi * 3.0 * f * t) * np.exp(-t / (d * 0.3)) + 0.12 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-t / 0.05))
    s *= np.minimum(1, t / 0.002)
    return (s * vel).astype(np.float32)
mel = [[(81, 1), (84, 1), (81, .5), (79, .5)], [(77, 1.5), (79, .5), (81, 1)], [(82, 1), (81, .5), (79, .5), (77, 1)], [(79, 1), (76, .5), (77, .5), (79, 1)]]
acc = [[65, 72, 69], [62, 69, 65], [58, 65, 62], [60, 67, 64]]          # 마디마다 아래 펼침화음(근음·5도·3도)
L = np.zeros(N, np.float32); R = np.zeros(N, np.float32)
def put(sig, t0, pan):
    i = int(t0 * SR) % N; idx = (np.arange(len(sig)) + i) % N             # 넘치는 울림은 처음으로 감김
    np.add.at(L, idx, sig * (1 - pan)); np.add.at(R, idx, sig * pan)
rng = np.random.default_rng(5)
for b in range(4):
    t = b * 3 * BEAT
    for (m, d) in mel[b]:
        put(tine(m, 0.55 * rng.uniform(0.9, 1.0)), t + rng.uniform(0, 0.008), 0.58); t += d * BEAT
    for k, m in enumerate(acc[b]): put(tine(m, (0.32 if k == 0 else 0.22) * rng.uniform(0.9, 1.0)), b * 3 * BEAT + k * BEAT + 0.004, 0.42)
# 작은 방 울림(원형으로 감아 끊김 없이)
ir_t = np.arange(int(SR * 1.2)) / SR; ir = (rng.standard_normal(len(ir_t)) * np.exp(-ir_t / 0.35)).astype(np.float32); ir[0] = 0; ir *= 0.12 / np.sqrt((ir ** 2).sum())
def circ(x): return np.real(np.fft.ifft(np.fft.fft(x) * np.fft.fft(ir, len(x)))).astype(np.float32)
L2, R2 = L + circ(L) * 2.2, R + circ(np.roll(R, 37)) * 2.2
st = np.stack([L2, R2], 1); st *= float(opt("--최고", "0.45")) / np.abs(st).max()
with wave.open(OUT, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
print("저장", OUT, f"{SEC}s")
