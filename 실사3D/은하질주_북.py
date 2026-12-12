"""은하질주에 북·박수·셰이커·구간 시작 '쿵' 을 얹어 광고 음악처럼 힘 있게 (사용자 2026-12-12 '영상도 광고영상처럼 다이나믹하게' · '음악도 다시')
   구간(5마디씩): 1 = 셰이커만 끝에서 살짝, 2 = 북(1·3박) + 셰이커, 3 = 북 네 박 + 박수(2·4박) + 셰이커 16분, 4 = 3 과 같고 끝 마디 몰아치기, 끝 마디 = 첫 박 '쿵' 하고 멈춤
   폰 스피커에서도 들리게 북에 높은 배음(딸깍)을 섞음.
   사용: .supertonic_venv/bin/python 실사3D/은하질주_북.py <곡.wav> <결과.wav> [--활 <곡_활.json>] [--북크기 0.5]"""
import sys, json, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
a = sys.argv[1:]; src, out = a[0], a[1]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
x, SR = sf.read(src); x = x if x.ndim > 1 else np.stack([x, x], 1)
J = json.load(open(opt("--활", src.replace(".wav", "_활.json")), encoding="utf-8")); BAR = J["마디초"]; BT = BAR / J["박자"]; NB = J["마디수"]
rng = np.random.default_rng(3); D = np.zeros(len(x))
def add(t, s, g=1.0):
    i = int(t * SR); j = min(len(D), i + len(s))
    if i < len(D): D[i:j] += s[:j - i] * g
def kick():
    n = int(0.35 * SR); t = np.arange(n) / SR; f = 50 + 90 * np.exp(-t / 0.04)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.18)
    click = sosfilt(butter(2, [1800, 5000], "band", fs=SR, output="sos"), rng.standard_normal(n)) * np.exp(-t / 0.006) * 0.5
    harm = np.sin(2 * np.pi * np.cumsum(2.5 * f) / SR) * np.exp(-t / 0.07) * 0.35   # 폰 스피커용 위 배음
    return body + click + harm
def clap():
    n = int(0.25 * SR); t = np.arange(n) / SR; nz = sosfilt(butter(2, [900, 4000], "band", fs=SR, output="sos"), rng.standard_normal(n))
    env = sum(np.exp(-np.maximum(0, t - d) / 0.008) * (t >= d) for d in (0, 0.011, 0.022)) * 0.5 + np.exp(-t / 0.09) * (t >= 0.022)
    return nz * env * 0.6
def shaker(g=1.0):
    n = int(0.08 * SR); t = np.arange(n) / SR
    return sosfilt(butter(2, 6000, "high", fs=SR, output="sos"), rng.standard_normal(n)) * np.minimum(1, t / 0.01) * np.exp(-t / 0.025) * 0.25 * g
def boom():
    n = int(1.6 * SR); t = np.arange(n) / SR; f = 38 + 40 * np.exp(-t / 0.08)
    low = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.6)
    air = sosfilt(butter(2, [3000, 9000], "band", fs=SR, output="sos"), rng.standard_normal(n)) * np.exp(-t / 0.45) * 0.25   # 심벌처럼 퍼지는 소리
    return low + air + np.sin(2 * np.pi * np.cumsum(2.5 * f) / SR) * np.exp(-t / 0.2) * 0.3
K, C = kick(), clap()
for b in range(NB):
    sec = b // 5; t0 = b * BAR
    if b == NB - 1: add(t0, boom(), 1.0); add(t0, K, 1.0); break
    if b in (5, 10, 15): add(t0, boom(), 0.8)                               # 구간이 바뀌는 첫 박 '쿵'
    for k in range(4):
        tb = t0 + k * BT
        if sec == 0:
            if b >= 3: add(tb, shaker(0.4 + 0.3 * (b - 3)))
            continue
        if sec == 1 and k in (0, 2): add(tb, K, 0.9)
        if sec >= 2: add(tb, K, 0.95 if k in (0, 2) else 0.75)
        if sec >= 2 and k in (1, 3): add(tb, C, 0.8)
        for s_ in ((0, 0.5) if sec == 1 else (0, 0.25, 0.5, 0.75) if sec >= 2 else ()):
            add(tb + s_ * BT, shaker(1.0 if s_ in (0, 0.5) else 0.6))
    if b in (9, 14, 19 - 1):                                                  # 구간 끝 마디 마지막 박: 16분 북 몰아치기
        for s_ in range(4): add(t0 + 3 * BT + s_ * BT / 4, K, 0.5 + 0.12 * s_)
g = float(opt("--북크기", "0.5")); D = D / (np.abs(D).max() + 1e-9) * g
y = x * 0.9 + D[:, None]
y = y / max(1.0, np.abs(y).max() / 0.95)
sf.write(out, y, SR); print("북 얹음:", out, f"{len(y)/SR:.1f}초")
