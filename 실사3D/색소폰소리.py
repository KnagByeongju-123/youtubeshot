"""색소폰 영상 소리: 색소폰자세.py --영상 이 남긴 <이름>_박자.json(박·길이·운지 이름)을 읽어 알토 색소폰 비슷한 소리를 합성
   운지 이름은 '적힌 음'(알토 색소폰 악보) → 실제 소리는 장6도(9반음) 아래 (적힌 솔 = 실제 시♭)
   소리: 배음을 쌓은 관악기 소리(밝은 쪽 배음을 조금 살림) + 숨소리 + 0.3초 뒤부터 비브라토 + 짧은 울림(방 소리)
   사용: .supertonic_venv/bin/python -X utf8 실사3D/색소폰소리.py <이름>_박자.json <결과.wav>"""
import sys, json, wave
import numpy as np

src, out = sys.argv[1], sys.argv[2]
J = json.load(open(src, encoding="utf-8"))
SR = 44100; spb = 60 / J["빠르기"]
WRIT = {"도": 72, "레": 62, "미": 64, "파": 65, "솔": 67, "라": 69, "시": 71}   # 적힌 음(낮은 레~가운데 도)
end = max(b + d for b, d, _ in J["음"]) * spb + 2.0
y = np.zeros(int(end * SR))
rng = np.random.default_rng(7)

def note(t0, dur, midi):
    f0 = 440 * 2 ** ((midi - 9 - 69) / 12)                      # 실제 소리 = 적힌 음 - 9반음
    n = int((dur + 0.12) * SR); t = np.arange(n) / SR
    vib = np.where(t > 0.3, np.minimum(1, (t - 0.3) / 0.3), 0) * 0.004 * np.sin(2 * np.pi * 5.2 * t)
    sc = 1 + 0.006 * np.exp(-t / 0.04) * -1                     # 시작할 때 아주 조금 낮게 들어와 제 음으로
    ph = 2 * np.pi * np.cumsum(f0 * sc * (1 + vib)) / SR
    s = np.zeros(n)
    for h in range(1, 16):
        fh = f0 * h
        if fh > 9000: break
        amp = (1 / h ** 0.85) * (1 + 1.2 * np.exp(-((fh - 1300) / 900) ** 2)) * (0.75 if h == 1 else 1)
        s += amp * np.sin(h * ph + h * 0.7)
    s = np.tanh(s * 0.6)                                         # 리드가 떨리는 거친 맛
    br = rng.standard_normal(n); br = np.convolve(br, np.ones(6) / 6, "same") * 0.05
    env = np.minimum(1, t / 0.045) * np.clip((dur + 0.02 - t) / 0.10, 0, 1)
    env *= 0.85 + 0.15 * np.exp(-t / 0.15)                       # 혀로 끊는 첫 소리가 조금 셈
    s = (s + br * (0.6 + 0.4 * np.exp(-t / 0.08))) * env
    i0 = int(t0 * SR); y[i0:i0 + n] += s[: len(y) - i0]

for b, d, nm in J["음"]:
    note(b * spb, d * spb * 0.95, WRIT[nm])
# 방 울림: 짧게 잦아드는 소음과 겹침
ir_t = np.arange(int(0.9 * SR)) / SR; ir = rng.standard_normal(len(ir_t)) * np.exp(-ir_t / 0.25) * 0.08; ir[0] = 1
nfft = 1 << int(np.ceil(np.log2(len(y) + len(ir)))); wet = np.fft.irfft(np.fft.rfft(y, nfft) * np.fft.rfft(ir, nfft), nfft)[: len(y)]   # 긴 겹침은 FFT 로(바로 하면 몇 분)
y = 0.8 * y + 0.2 * wet
y = y / (np.abs(y).max() + 1e-9) * 0.8
st = np.stack([y, y], 1)
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
print(f"소리 {end:.1f}초 → {out}")
