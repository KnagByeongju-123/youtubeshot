# -*- coding: utf-8 -*-
"""함선 레이저 발사음·맞는 소리·폭발음을 코드로 만들어 영상에 입힘 (사용자 2026-12-17 '발사음이랑 폭발음 소리 넣어줘')
소리는 모두 여기서 계산해 만듦(남의 녹음 없음 → 저작권 걱정 없음). 시각은 함선_레이저샷.py --사건 <json> 이 적은 프레임.
  · 발사음: 높은음에서 낮은음으로 '퓨웅' 떨어지는 쇳소리 + 짧은 쿵, 포탑마다 왼쪽·오른쪽으로 살짝 나눔
  · 맞는 소리: 멀리서 '타닥' 하는 짧은 터짐(작게)
  · 폭발음: 날카로운 '쾅' + 낮게 울리는 굉음(점점 먹먹해짐) + 아주 낮은 둥 + 뒤이어 타닥거리는 잔해 + 충격파 '휘익'
  · 바탕: 아주 낮은 우주선 웅웅 소리
  · --웅장(사용자 2026-12-17 '운석파괴샷 소리는 더 웅장하게'): 터지기 전 빨려 드는 상승음 → 영화식 낮은 금관 '브람' + 더 깊고 긴 둥·굉음 + 넓은 울림(잔향)
실행: .sd_venv/bin/python -X utf8 실사3D/함선_효과음.py <사건.json> <영상.mp4> <결과.mp4> [--웅장] [--소리만]"""
import sys, json, subprocess, numpy as np
from scipy.signal import butter, sosfilt

EV = json.load(open(sys.argv[1], encoding="utf-8")); VID, OUT = sys.argv[2], sys.argv[3]
SR = 48000; FPS = EV["fps"]; DUR = EV["frames"] / FPS + 0.5
rng = np.random.default_rng(7)
L = np.zeros(int(DUR * SR)); R = np.zeros_like(L)
def t_(sec): return np.arange(int(sec * SR)) / SR
def lp(x, hz, o=2): return sosfilt(butter(o, hz, "low", fs=SR, output="sos"), x)
def hp(x, hz, o=2): return sosfilt(butter(o, hz, "high", fs=SR, output="sos"), x)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], "band", fs=SR, output="sos"), x)
def put(x, sec, gain=1.0, pan=0.0):
    i = int(sec * SR); n = min(len(x), len(L) - i)
    if n <= 0: return
    L[i:i + n] += x[:n] * gain * np.sqrt((1 - pan) / 2); R[i:i + n] += x[:n] * gain * np.sqrt((1 + pan) / 2)

def laser(pitch=1.0):
    t = t_(0.42); f = (1900 * np.exp(-t / 0.07) + 260) * pitch            # 높은음 → 낮은음으로 빠르게 떨어짐
    ph = 2 * np.pi * np.cumsum(f) / SR + 0.8 * np.sin(2 * np.pi * 34 * t)  # 살짝 떨리는 쇳소리
    x = np.sin(ph) + 0.45 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph + 0.5)
    env = np.minimum(t / 0.004, 1) * np.exp(-t / 0.11)
    th = np.sin(2 * np.pi * (95 - 40 * t) * t) * np.exp(-t / 0.05)            # 짧은 쿵
    z = bp(rng.standard_normal(len(t)), 2000, 7000) * np.exp(-t / 0.02) * 0.3  # 쏘는 순간 '칙'
    return np.tanh(1.4 * (x * env * 0.55 + th * 0.7 + z))
def hit():
    t = t_(0.5); n = rng.standard_normal(len(t))
    x = bp(n, 500, 3500) * np.exp(-t / 0.06) + lp(n, 300) * np.exp(-t / 0.15) * 2.5
    return np.tanh(x * 0.8)
def explosion():
    t = t_(4.2); n = rng.standard_normal(len(t))
    crack = hp(n, 1500) * np.exp(-t / 0.025) * 1.2                              # 날카로운 쾅
    # 굉음: 잡음을 시간에 따라 점점 더 먹먹하게(높은 소리가 먼저 사라짐) — 덩어리로 나눠 거름
    body = np.zeros_like(t); seg = int(0.05 * SR)
    for i in range(0, len(t), seg):
        c = 150 + 2200 * np.exp(-(i / SR) / 0.35)
        body[i:i + seg] = lp(n[max(0, i - 2000):i + seg], c)[-len(body[i:i + seg]):]
    body *= np.minimum(t / 0.015, 1) * (0.6 * np.exp(-t / 0.35) + 0.4 * np.exp(-t / 1.4)) * 2.2
    f = 58 * np.exp(-t / 1.2) + 30; sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 1.0) * 1.1   # 아주 낮은 둥
    crk = np.zeros_like(t)                                                     # 잔해 타닥
    for _ in range(60):
        s0 = rng.uniform(0.25, 3.2); i = int(s0 * SR); m = int(0.03 * SR)
        if i + m < len(t): crk[i:i + m] += bp(rng.standard_normal(m), 900, 4000) * np.exp(-np.arange(m) / SR / 0.006) * rng.uniform(0.2, 0.7) * np.exp(-s0 / 1.3)
    return np.tanh(crack + body + sub + crk * 1.5)
def whoosh():
    t = t_(1.1); n = rng.standard_normal(len(t)); x = np.zeros_like(t); seg = int(0.03 * SR)
    for i in range(0, len(t), seg):
        c = 300 + 1800 * np.sin(np.pi * i / len(t)); x[i:i + seg] = bp(n[max(0, i - 1500):i + seg], c * 0.7, c * 1.3)[-len(x[i:i + seg]):]
    return x * np.sin(np.pi * t / t[-1]) ** 2 * 1.4

BIG = "--웅장" in sys.argv
def riser(sec):
    """터지기 직전 빨려 드는 상승음: 잡음이 점점 밝아지고 커짐 + 올라가는 음"""
    t = t_(sec); n = rng.standard_normal(len(t)); x = np.zeros_like(t); seg = int(0.03 * SR)
    for i in range(0, len(t), seg):
        c = 200 + 3500 * (i / len(t)) ** 2; x[i:i + seg] = bp(n[max(0, i - 1500):i + seg], c * 0.6, c * 1.4)[-len(x[i:i + seg]):]
    f = 80 + 300 * (t / sec) ** 2; tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.4
    return (x * 1.2 + tone) * (t / sec) ** 2.5
def braam(sec):
    """영화 예고편 같은 낮은 금관 '브람': 낮은 톱니파 화음, 천천히 열리는 필터"""
    t = t_(sec); x = np.zeros_like(t)
    for f0, g in ((41.2, 1.0), (61.7, 0.7), (82.4, 0.6), (49.0, 0.45)):          # 미·시·미·솔 아래 화음
        for d in (-0.4, 0.4):
            ph = (f0 + d) * t; x += g * (2 * (ph - np.floor(ph + 0.5)))
    y = np.zeros_like(t); seg = int(0.04 * SR)
    for i in range(0, len(t), seg):
        c = 180 + 1400 * np.exp(-((i / SR) - 0.25) ** 2 / 0.25); y[i:i + seg] = lp(x[max(0, i - 2000):i + seg], c, 4)[-len(y[i:i + seg]):]
    env = np.minimum(t / 0.06, 1) * np.exp(-t / 1.6)
    return np.tanh(y * env * 0.9) * 1.2
def big_boom(sec):
    """아주 깊고 긴 둥(낮은 음이 폰에서도 들리게 살짝 찌그러뜨려 배음을 만듦)"""
    t = t_(sec); f = 45 * np.exp(-t / 1.8) + 24
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 2.0) * np.minimum(t / 0.01, 1)
    rum = lp(rng.standard_normal(len(t)), 110, 4) * np.exp(-t / 2.6) * 6
    return np.tanh(2.2 * (x + rum)) * 0.9
def reverb(x, sec=2.8, wet=0.35, seed=0):
    """넓은 울림: 점점 작아지고 먹먹해지는 잡음으로 소리를 펼침"""
    g = np.random.default_rng(seed); t = t_(sec)
    ir = g.standard_normal(len(t)) * np.exp(-t / (sec / 5)); ir = lp(ir, 3000); ir /= np.sqrt((ir ** 2).sum())
    from scipy.signal import fftconvolve
    y = fftconvolve(x, ir)[:len(x)]; return x * (1 - wet) + y * wet * 3

for s in EV["shots"]:
    put(laser(rng.uniform(0.95, 1.06)), (s["frame"] - 1) / FPS, 0.55, -0.35 if s["turret"] == 0 else 0.35)
for h in EV["hits"][:-1]:
    put(hit(), (h - 1) / FPS, 0.25, rng.uniform(-0.2, 0.2))
if EV.get("explode"):
    te = (EV["explode"] - 1) / FPS
    ex = explosion(); put(ex, te, 0.9, -0.08); put(ex, te + 0.012, 0.9, 0.08)   # 양쪽 귀에 아주 조금 어긋나게(넓게 들림)
    put(whoosh(), te + 0.6, 0.35, 0.5)
    if BIG:
        put(riser(1.0), te - 1.0, 0.35)
        bm = braam(4.0); put(bm, te + 0.02, 0.75, -0.15); put(bm, te + 0.035, 0.75, 0.15)
        put(big_boom(4.5), te, 0.6)
if BIG:
    L, R = reverb(L, seed=1), reverb(R, seed=2)        # 양쪽 다른 울림 → 넓게
hum = np.sin(2 * np.pi * 48 * np.arange(len(L)) / SR) * 0.03 + lp(rng.standard_normal(len(L)), 200) * 0.02   # 바탕 웅웅
L += hum; R += hum
pk = max(np.abs(L).max(), np.abs(R).max()); L, R = L / pk, R / pk
if BIG:     # 큰 둥 때문에 전체가 작아짐 → 부드럽게 눌러 전체 크기를 올림(폰에서도 크게)
    L, R = np.tanh(L * 3.2) / np.tanh(3.2), np.tanh(R * 3.2) / np.tanh(3.2)
L, R = L * 0.89, R * 0.89
END = int(EV["frames"] / FPS * SR); fd = int(0.4 * SR)          # 영상 끝에서 0.4초 동안 줄어듦
L[END - fd:END] *= np.linspace(1, 0, fd); R[END - fd:END] *= np.linspace(1, 0, fd); L[END:] = 0; R[END:] = 0
import soundfile as sf
wav = OUT.rsplit(".", 1)[0] + "_소리.wav"
sf.write(wav, np.stack([L, R], 1).astype(np.float32), SR)
if "--소리만" not in sys.argv:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", VID, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", OUT], check=True)
print("완료", OUT, wav)
