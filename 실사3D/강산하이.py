"""강산자진모리 하이라이트 — 광고처럼 다이나믹하게 (사용자 2026-12-13 '자진모리 하이라이트가 낫겠어' → '광고영상처럼 다이나믹하게')
   가락: 실사3D/바로크샹송.py --곡 강산자진모리하이 (10장단, 한 장단 1.8초 = 자진모리 12칸 × 0.15초)
   0초 '쿵' 임팩트(큰북 + 낮은 울림 + 덩·갱) → 장단 1~3 솟는 후렴(장구·북, 꽹과리는 둘째 장단부터)
   → 셋째 장단 뒤 절반: 타악이 빠지고 바람 소리가 차오르며 장구 채 굴림이 점점 빨라짐(빌드업)
   → 장단 4~7 모두 터짐(휘모리 장구·북 몰아치기·꽹과리 세게, 시작에 임팩트) → 장단 8~9 자진모리 → 장단 10 첫 박 '덩·갱·쿵' 맺음 + 울림
   타악은 전통악기/공통.py 직접 합성 소리, 바이올린은 VSCO 2 CE 녹음(CC0)
   사용: .supertonic_venv/bin/python 실사3D/강산하이.py <결과.mp3> [--길이 19.5] [--곡 강산자진모리하이|물결자진모리하이]   (활 시각 = <결과>_활.json)"""
import os, sys, json, shutil, subprocess
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "전통악기"))
import 공통 as K
a = sys.argv[1:]; out = a[0]; base = os.path.splitext(out)[0]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
SR = K.SR
vw = base + "_바이올린.wav"
subprocess.run([sys.executable, os.path.join(ROOT, "실사3D", "바로크샹송.py"), vw, "--곡", opt("--곡", "강산자진모리하이")], check=True)   # --곡 물결자진모리하이 도 (2026-12-13)
shutil.copy(vw.replace(".wav", "_활.json"), base + "_활.json")
v, sr = sf.read(vw); assert sr == SR; v = v if v.ndim > 1 else np.stack([v, v], 1)
J = json.load(open(base + "_활.json", encoding="utf-8")); BAR = J["마디초"]; U = BAR / 12; NB = J["마디수"]
rng = np.random.default_rng(21); N = len(v) + SR * 3; P = np.zeros((N, 2), np.float32); FX = np.zeros((N, 2), np.float32)
def add(buf, t0, g, to=None):
    to = P if to is None else to; buf = buf if buf.ndim > 1 else np.stack([buf, buf], 1)
    i = int(t0 * SR); j = min(len(to), i + len(buf)); to[i:j] += buf[:j - i] * g
def boom(dur=1.6):                                                        # 영화 예고편 같은 낮은 '쿵': 60→38Hz 사인 + 폰에서도 들리게 120Hz 배음
    t = np.arange(int(dur * SR)) / SR; f = 38 + 22 * np.exp(-t * 6); ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.exp(-t * 2.6) * (1 - np.exp(-t * 400))
    return (np.sin(ph) + 0.35 * np.sin(2 * ph)) * env
def riser(dur):                                                           # 바람처럼 차오르는 소리: 거른 잡음, 높이·크기가 함께 올라감
    n = int(dur * SR); x = rng.standard_normal(n); y = np.zeros(n); seg = n // 24
    for k in range(24):
        lo = 300 + 2600 * (k / 23) ** 1.5; sos = butter(2, [lo, lo * 2.2], "bandpass", fs=SR, output="sos")
        y[k * seg:(k + 1) * seg] = sosfilt(sos, x[k * seg:(k + 1) * seg])
    return y * np.linspace(0, 1, n) ** 2.2
def impact(t0, g=1.0):
    add(boom(), t0, 0.9 * g, FX); add(K.big_drum(f0=62, rng=rng), t0, 0.9 * g)
    add(K.janggu("덩", rng), t0, 0.8 * g); add(K.kkwaenggwari("갱", rng, force=1.2), t0, 0.5 * g)
B3 = 2 * BAR + BAR / 2                                                    # 셋째 장단 가운데 = 빌드업 시작
impact(0.0)
add(K.janggu_rhythm("자진모리", 2, rng, end=False, unit=U), 0.0, 0.55)                 # 장단 1~2
add(K.buk_rhythm("자진모리", 2, rng, unit=U), 0.0, 0.7)
add(K.kkwaenggwari_rhythm("자진모리", 1, rng, unit=U, end=False), BAR, 0.3)
add(K.janggu_rhythm("자진모리", 1, rng, end=False, unit=U)[:int(BAR / 2 * SR)], 2 * BAR, 0.6)   # 장단 3 앞 절반
add(riser(BAR / 2 + 0.05), B3, 0.35, FX)                                  # 빌드업: 바람 + 채 굴림이 점점 빨라짐
k_, t_ = 0, B3
while t_ < 3 * BAR - 0.04:
    add(K.janggu("덕", rng), t_, 0.25 + 0.55 * (t_ - B3) / (BAR / 2)); k_ += 1; t_ += max(0.035, 0.15 * (1 - (t_ - B3) / (BAR / 2)) ** 1.3)
impact(3 * BAR, 1.1)                                                      # 장단 4~7 모두 터짐
add(K.janggu_rhythm("휘모리", 4, rng, end=False, unit=U), 3 * BAR, 0.7)
add(K.buk_rhythm("휘모리", 4, rng, unit=U, fill_every=2), 3 * BAR, 0.95)
add(K.kkwaenggwari_rhythm("휘모리", 4, rng, unit=U, end=False), 3 * BAR, 0.55)
add(K.janggu_rhythm("자진모리", 2, rng, end=False, unit=U), 7 * BAR, 0.65)             # 장단 8~9
add(K.buk_rhythm("자진모리", 2, rng, unit=U, fill_every=2), 7 * BAR, 0.9)
add(K.kkwaenggwari_rhythm("자진모리", 2, rng, unit=U, end=False), 7 * BAR, 0.45)
impact(9 * BAR, 1.25)                                                     # 맺음 '덩·갱·쿵'
L_ = min(len(v), len(P)); P = P[:L_]; FX = FX[:L_]; v = v[:L_]
sw = np.ones(L_); t = np.arange(L_) / SR                                  # 바이올린 크기: 후렴 0.8 → 빌드업에서 차오름 → 터진 뒤 1.0
sw = np.where(t < B3, 0.8, np.where(t < 3 * BAR, 0.8 + 0.2 * (t - B3) / (3 * BAR - B3), 1.0))
y = v * sw[:, None] * 0.85 + P * (0.85 * np.abs(v).max() / (np.abs(P).max() + 1e-9)) + FX * (0.6 * np.abs(v).max() / (np.abs(FX).max() + 1e-9))
y = np.tanh(y / (np.abs(y).max() + 1e-9) * 1.6) / np.tanh(1.6) * 0.95  # 살짝 눌러 꽉 찬 소리(광고처럼)
LEN = float(opt("--길이", "19.5")); n = min(len(y), int(LEN * SR)); y = y[:n]; fo = int(1.2 * SR); y[-fo:] *= np.linspace(1, 0, fo)[:, None]
wav = base + ".wav"; sf.write(wav, y, SR)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav, "-b:a", "192k", out], check=True)
print("끝:", out, f"{len(y) / SR:.1f}초, 장단 {NB}, 빌드업 {B3:.1f}~{3 * BAR:.1f}초, 맺음 {9 * BAR:.1f}초")
