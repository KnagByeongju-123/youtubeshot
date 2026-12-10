"""드럼 영상 소리: 드럼자세.py --영상 이 남긴 <이름>_박자.json(박 단위 치는 때)을 읽어 큰북·작은북·하이햇 소리를 코드로 만듦(녹음 없음, 직접 합성)
   사용: .supertonic_venv/bin/python -X utf8 실사3D/드럼소리.py <이름>_박자.json <결과.wav>"""
import sys, json, numpy as np, wave
SR = 44100
J = json.load(open(sys.argv[1], encoding="utf-8")); out = sys.argv[2]
BEAT = 60 / J["빠르기"]; LEAD = J["앞"]; DUR = J["프레임수"] / J["fps"] + 0.5
rng = np.random.default_rng(7)
def env(n, a, d):
    t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-t / d)
def kick():
    n = int(0.45 * SR); t = np.arange(n) / SR
    f = 48 + 90 * np.exp(-t / 0.035); ph = 2 * np.pi * np.cumsum(f) / SR          # 높이가 빠르게 내려가는 낮은 울림
    click = rng.standard_normal(n) * np.exp(-t / 0.003) * 0.25                     # 비터가 가죽에 닿는 딸깍
    return (np.sin(ph) * env(n, 0.001, 0.16) + click) * 0.9
def snare():
    n = int(0.35 * SR); t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * 185 * t) * env(n, 0.001, 0.05) * 0.5
    nz = rng.standard_normal(n); nz = nz - np.convolve(nz, np.ones(4) / 4, "same")   # 밝은 쇠줄(스내어) 소리
    return tone + nz * env(n, 0.001, 0.09) * 0.45
def hihat(open_=False):
    n = int((0.25 if open_ else 0.09) * SR); nz = rng.standard_normal(n)
    for _ in range(3): nz = nz - np.convolve(nz, np.ones(3) / 3, "same")            # 높은 쇳소리만 남김
    return nz * env(n, 0.0005, 0.08 if open_ else 0.025) * 0.35
mix = np.zeros(int(DUR * SR))
def add(sig, tb, gain=1.0):
    i = int((LEAD + tb * BEAT) * SR)
    if 0 <= i < len(mix): m = min(len(sig), len(mix) - i); mix[i:i + m] += sig[:m] * gain
for k, tb in enumerate(J["하이햇"]): add(hihat(), tb, 1.0 if k % 2 == 0 else 0.7)     # 박 위가 조금 셈
for tb in J["작은북"]: add(snare(), tb)
for tb in J["큰북"]: add(kick(), tb)
mix = mix / max(1e-6, np.abs(mix).max()) * 0.85
with wave.open(out, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
print("소리:", out, f"{DUR:.1f}초")
