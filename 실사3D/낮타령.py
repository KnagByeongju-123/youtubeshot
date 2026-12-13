"""애련정 낮 곡 — 바이올린 가락(실사3D/바로크샹송.py --곡 연꽃굿거리|햇살세마치|그리움세마치|물결자진모리|연잎굿거리|강산세마치|강산굿거리|강산자진모리) + 장구·북·꽹과리 (사용자 2026-12-12 '새 곡 만들기, 낮시간대')
   한 마디 = 장단 한 번. 앞 1/4 = 장구만 / 다음 = + 북 / 뒤쪽 절반 = + 꽹과리(흥이 오름) / 끝 장단 = 덩·갱·쿵
   타악은 전통악기/공통.py 직접 합성 소리, 바이올린은 VSCO 2 CE 녹음(CC0)
   사용: .supertonic_venv/bin/python 실사3D/낮타령.py <곡> <결과.mp3>   (활 시각 = <결과>_활.json 도 함께)"""
import os, sys, json, shutil, subprocess
import numpy as np, soundfile as sf
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "전통악기"))
import 공통 as K
song, out = sys.argv[1], sys.argv[2]; base = os.path.splitext(out)[0]
JD = {"연꽃굿거리": ("굿거리", 12), "햇살세마치": ("세마치", 9), "그리움세마치": ("세마치", 9), "물결자진모리": ("자진모리", 12), "연잎굿거리": ("굿거리", 12), "강산세마치": ("세마치", 9), "강산세마치하이": ("세마치", 9), "강산굿거리": ("굿거리", 12), "강산자진모리": ("자진모리", 12), "강산자진모리하이": ("자진모리", 12)}[song]; JN, CELLS = JD
vw = base + "_바이올린.wav"
subprocess.run([sys.executable, os.path.join(ROOT, "실사3D", "바로크샹송.py"), vw, "--곡", song], check=True)
shutil.copy(vw.replace(".wav", "_활.json"), base + "_활.json")
v, sr = sf.read(vw); assert sr == K.SR; v = v if v.ndim > 1 else np.stack([v, v], 1)
J = json.load(open(base + "_활.json", encoding="utf-8")); BAR = J["마디초"]; U = BAR / CELLS; NB = J["마디수"]
rng = np.random.default_rng(7); P = np.zeros((len(v) + K.SR * 3, 2), np.float32)
def add(buf, t0, g):
    i = int(t0 * K.SR); j = min(len(P), i + len(buf)); P[i:j] += buf[:j - i] * g
q1, h = (0, 0) if song.endswith("하이") else (NB // 4, NB // 2)   # 하이라이트는 처음부터 장구·북·꽹과리 모두
add(K.janggu_rhythm(JN, NB, rng, end=True, unit=U), 0.0, 0.6)
add(K.buk_rhythm(JN, NB - q1, rng, unit=U, fill_every=4), q1 * BAR, 0.75)
add(K.kkwaenggwari_rhythm(JN, NB - h, rng, unit=U, end=True), h * BAR, 0.35)
P = P[:len(v)]
y = v * 0.85 + P * (0.75 * np.abs(v).max() / (np.abs(P).max() + 1e-9))
y = y / max(1.0, np.abs(y).max() / 0.95)
wav = base + ".wav"; sf.write(wav, y, K.SR)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav, "-b:a", "192k", out], check=True)
print("끝:", out, f"{len(y) / K.SR:.1f}초, 장단 {NB} ({JN}), 마디 {BAR:.2f}초")
