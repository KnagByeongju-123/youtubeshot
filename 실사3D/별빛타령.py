"""별빛타령 — 바이올린 독주 자진모리풍 가락 + 장구·북·꽹과리 (사용자 2026-12-12 '타령 느낌이 좋을 듯', 광고처럼 다이나믹하게)
   가락: 실사3D/바로크샹송.py --곡 별빛타령 (한 마디 = 자진모리 한 장단 12칸, 한 칸 0.15초 → 5장단 = 9초씩 네 구간 + 끝 장단)
   구간 1 = 장구만 / 2 = 장구 + 북 / 3 = + 꽹과리(절정) / 4 = 휘모리로 몰아침(북 장단 끝 몰아치기) / 끝 = 덩·갱·쿵 한 번
   타악 소리는 전통악기/공통.py 의 직접 합성 소리(저작권 걱정 없음), 바이올린은 VSCO 2 CE 녹음(CC0)
   사용: .supertonic_venv/bin/python 실사3D/별빛타령.py <결과.mp3>   (활 시각 = <결과>_활.json 도 함께)"""
import os, sys, json, shutil, subprocess
import numpy as np, soundfile as sf
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "전통악기"))
import 공통 as K
out = sys.argv[1]; base = os.path.splitext(out)[0]
vw = base + "_바이올린.wav"
subprocess.run([sys.executable, os.path.join(ROOT, "실사3D", "바로크샹송.py"), vw, "--곡", "별빛타령"], check=True)
shutil.copy(vw.replace(".wav", "_활.json"), base + "_활.json")
v, sr = sf.read(vw); assert sr == K.SR; v = v if v.ndim > 1 else np.stack([v, v], 1)
J = json.load(open(base + "_활.json", encoding="utf-8")); BAR = J["마디초"]; U = BAR / 12; NB = J["마디수"]
rng = np.random.default_rng(12); P = np.zeros((len(v) + K.SR * 2, 2), np.float32)
def add(buf, t0, g):
    i = int(t0 * K.SR); j = min(len(P), i + len(buf)); P[i:j] += buf[:j - i] * g
add(K.janggu_rhythm("자진모리", 10, rng, end=False, unit=U), 0.0, 0.55)                       # 구간 1·2
add(K.buk_rhythm("자진모리", 5, rng, unit=U), 5 * BAR, 0.8)                                  # 구간 2
add(K.janggu_rhythm("자진모리", 5, rng, end=False, unit=U), 10 * BAR, 0.6)                   # 구간 3
add(K.buk_rhythm("자진모리", 5, rng, unit=U, fill_every=5), 10 * BAR, 0.9)
add(K.kkwaenggwari_rhythm("자진모리", 5, rng, unit=U, end=False), 10 * BAR, 0.45)
add(K.janggu_rhythm("휘모리", 5, rng, end=True, unit=U), 15 * BAR, 0.65)                     # 구간 4 + 끝 '덩'
add(K.buk_rhythm("휘모리", 5, rng, unit=U, fill_every=1), 15 * BAR, 0.95)
add(K.kkwaenggwari_rhythm("휘모리", 5, rng, unit=U, end=True), 15 * BAR, 0.5)
P = P[:len(v)]
y = v * 0.85 + P * (0.85 * np.abs(v).max() / (np.abs(P).max() + 1e-9))
y = y / max(1.0, np.abs(y).max() / 0.95)
wav = base + ".wav"; sf.write(wav, y, K.SR)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav, "-b:a", "192k", out], check=True)
print("끝:", out, f"{len(y) / K.SR:.1f}초, 장단 {NB}, 구간 경계 {[round(5 * BAR * k, 2) for k in (1, 2, 3, 4)]}초")
