"""스페인 춤곡 — 바이올린 가락(실사3D/바로크샹송.py --곡 골목세비야나) + 나일론 기타 · 캐스터네츠 · 손뼉(팔마스) (사용자 2026-12-12 '스페인 댄스곡으로', 스페인 골목 무대)
   3/4 한 마디: 기타 = 1박 베이스 + 2·3박 화음 긁기, 구간 끝 마디·전주 = 라스게아도(차르륵), 마지막 = 쾅
   캐스터네츠(나무 딱딱이, 직접 합성) = 1박 굴림(따르르) + 2·3박 딱 — 가' 부터, 손뼉 = 2·3박 — 나 부터, 가'' 는 손뼉이 8분음표로 몰아침
   기타는 고급기타.py(줄 튕김 합성), 바이올린은 VSCO 2 CE 녹음(CC0)
   사용: .supertonic_venv/bin/python 실사3D/스페인춤반주.py <결과.mp3> [--곡 골목세비야나]   (활 시각 = <결과>_활.json 도 함께)"""
import os, sys, json, shutil, subprocess
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
HERE = os.path.dirname(os.path.abspath(__file__))
a = sys.argv[1:]; out = a[0]; base = os.path.splitext(out)[0]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
song = opt("--곡", "골목세비야나")
vw = base + "_바이올린.wav"
subprocess.run([sys.executable, os.path.join(HERE, "바로크샹송.py"), vw, "--곡", song], check=True)
shutil.copy(vw.replace(".wav", "_활.json"), base + "_활.json")
v, SR = sf.read(vw); v = v if v.ndim > 1 else np.stack([v, v], 1)
J = json.load(open(base + "_활.json", encoding="utf-8")); BAR = J["마디초"]; NB = J["마디수"]; CHS = J["코드"]; BEAT = BAR / 3
_G = {}; exec(open(os.path.join(HERE, "고급기타.py"), encoding="utf-8").read(), _G)
pluck = _G["pluck_hq"]; hz = lambda n: 440 * 2 ** ((n - 69) / 12)
CH = {"Am": [45, 52, 57, 60, 64], "G": [43, 50, 55, 59, 62], "G7": [43, 50, 53, 59, 62], "F": [41, 48, 53, 57, 60], "E": [40, 47, 52, 56, 59, 64],
      "C": [48, 52, 55, 60, 64], "Dm": [50, 57, 62, 65]}
rng = np.random.default_rng(5); N = len(v) + SR * 3
GT = np.zeros(N); CA = np.zeros((N, 2)); PA = np.zeros((N, 2))
def put(buf, t, sig, pan=None):
    i = max(0, int(t * SR)); k = min(len(sig), len(buf) - i)
    if k <= 0: return
    if buf.ndim == 1: buf[i:i + k] += sig[:k]
    else: buf[i:i + k, 0] += sig[:k] * (1 - pan); buf[i:i + k, 1] += sig[:k] * pan
def strum(t, tones, amp, up=False, gap=0.012, dur=1.2):
    for j, n in enumerate(tones[::-1] if up else tones): put(GT, t + j * gap, pluck(hz(n), dur, amp * (0.85 if up else 1.0), 0.5))
def rasg(t, tones, amp):                                                  # 차르륵: 네 손가락이 잇달아 + 엄지 올려침
    for j in range(4): strum(t + j * 0.07, tones, amp * (0.5 + 0.15 * j), gap=0.005, dur=1.0)
    strum(t + 0.28, tones, amp * 0.8, up=True, gap=0.005, dur=1.5)
# 캐스터네츠: 단단한 나무 두 쪽이 부딪는 '딱' — 2~6kHz 잡음 + 짧게 울리는 나무 공명(2.3·3.4kHz), 15ms 안에 잦아듦
_bp = butter(2, [1800, 6500], "bandpass", fs=SR, output="sos")
def click(amp):
    n = int(0.05 * SR); t = np.arange(n) / SR
    s = sosfilt(_bp, rng.standard_normal(n)) * np.exp(-t / 0.006)
    f1 = 2300 * rng.uniform(0.97, 1.03); s += 0.6 * np.sin(2 * np.pi * f1 * t) * np.exp(-t / 0.012) + 0.3 * np.sin(2 * np.pi * f1 * 1.47 * t) * np.exp(-t / 0.008)
    return s / np.abs(s).max() * amp
def castanet_bar(t0, amp, end=False):
    for k in range(4): put(CA, t0 + k * BEAT / 8, click(amp * (0.45 + 0.15 * k)), 0.35)       # 따르르(굴림) → 1박에 닿음
    if not end:
        put(CA, t0 + BEAT, click(amp * 0.9), 0.65); put(CA, t0 + 2 * BEAT, click(amp * 0.8), 0.65)
# 손뼉: 손바닥 두세 번이 몇 ms 차이로 겹친 '짝' — 0.7~3kHz 잡음, 40ms
_bc = butter(2, [700, 3200], "bandpass", fs=SR, output="sos")
def clap(amp):
    n = int(0.12 * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for d in (0, rng.uniform(0.004, 0.009), rng.uniform(0.010, 0.016)):
        k = int(d * SR); s[k:] += sosfilt(_bc, rng.standard_normal(n - k)) * np.exp(-t[:n - k] / 0.03) * rng.uniform(0.6, 1.0)
    return s / np.abs(s).max() * amp
# 구간: 전주 0~1, 가 2~9, 가' 10~17, 나 18~25, 가'' 26~33, 끝 34~35
SEC_END = {1, 9, 17, 25, 33}
for b in range(NB):
    t0 = b * BAR; tones = CH[CHS[b]]; dyn = 0.8 if b < 10 else 0.9 if b < 26 else 1.0
    if b == NB - 1:                                                                             # 끝: 쾅 + 딱
        rasg(t0, tones, 0.32); put(CA, t0 + 0.28, click(1.0), 0.5); put(PA, t0 + 0.28, clap(0.9), 0.5); continue
    if b < 2:                                                                                   # 전주: 차르륵 + 2·3박 긁기 + 캐스터네츠 (바이올린 없이도 꽉 차게)
        rasg(t0, tones, 0.3); strum(t0 + BEAT, tones[1:], 0.22, gap=0.01); strum(t0 + 1.5 * BEAT, tones[2:], 0.14, up=True, gap=0.008, dur=0.5)
        strum(t0 + 2 * BEAT, tones[1:], 0.22, gap=0.01); castanet_bar(t0, 0.55)
    elif b in SEC_END:
        rasg(t0, tones, 0.26 * dyn); strum(t0 + 2 * BEAT, tones[1:], 0.2 * dyn, up=True)
    else:
        put(GT, t0 + max(0, rng.normal(0.004, 0.003)), pluck(hz(tones[0]), 1.8, 0.4 * dyn, 0.4))
        strum(t0 + BEAT, tones[1:], 0.17 * dyn, gap=0.01, dur=0.9)
        strum(t0 + 1.5 * BEAT, tones[2:], 0.10 * dyn, up=True, gap=0.008, dur=0.5)              # 짝 사이 올려 긁기(춤 걸음)
        strum(t0 + 2 * BEAT, tones[1:], 0.15 * dyn, gap=0.01, dur=0.9)
    if b >= 10: castanet_bar(t0, 0.5 * dyn, end=b == NB - 1)
    if b >= 18:
        for k in ((1, 2) if b < 26 else (1, 1.5, 2, 2.5)): put(PA, t0 + k * BEAT + rng.normal(0, 0.004), clap(0.45 * (1.0 if k in (1, 2) else 0.7)), 0.5)
GT = _G["guitar_body"](GT); rev = np.zeros_like(GT)
for d, g in ((0.029, 0.2), (0.047, 0.16), (0.071, 0.12), (0.11, 0.08), (0.17, 0.05)): k = int(d * SR); rev[k:] += GT[:-k] * g
GT = GT + rev
P = np.stack([GT * 0.55, GT * 0.45], 1) / (np.abs(GT).max() + 1e-9) * 0.55 + CA / (np.abs(CA).max() + 1e-9) * 0.30 + PA / (np.abs(PA).max() + 1e-9) * 0.30
P = P[:len(v)]; pv = np.abs(v).max()
y = v * 0.9 + P * pv * 1.35                                                                # 반주는 바이올린보다 6dB 쯤 작게 — 춤 박자가 들리게
y = y / max(1.0, np.abs(y).max() / 0.95)
wav = base + ".wav"; sf.write(wav, y, SR)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav, "-b:a", "192k", out], check=True)
print("끝:", out, f"{len(y) / SR:.1f}초, 마디 {NB}, 마디 {BAR:.3f}초")
