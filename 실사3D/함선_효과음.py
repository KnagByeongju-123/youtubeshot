# -*- coding: utf-8 -*-
"""함선 레이저 발사음·맞는 소리·폭발음을 코드로 만들어 영상에 입힘 (사용자 2026-12-17 '발사음이랑 폭발음 소리 넣어줘')
소리는 모두 여기서 계산해 만듦(남의 녹음 없음 → 저작권 걱정 없음). 시각은 함선_레이저샷.py --사건 <json> 이 적은 프레임.
  · 발사음: 높은음에서 낮은음으로 '퓨웅' 떨어지는 쇳소리 + 짧은 쿵, 포탑마다 왼쪽·오른쪽으로 살짝 나눔
  · 맞는 소리: 멀리서 '타닥' 하는 짧은 터짐(작게)
  · 폭발음: 날카로운 '쾅' + 낮게 울리는 굉음(점점 먹먹해짐) + 아주 낮은 둥 + 뒤이어 타닥거리는 잔해 + 충격파 '휘익'
  · 바탕: 아주 낮은 우주선 웅웅 소리
실행: .sd_venv/bin/python -X utf8 실사3D/함선_효과음.py <사건.json> <영상.mp4> <결과.mp4> [--소리만 <결과.wav>]"""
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

for s in EV["shots"]:
    put(laser(rng.uniform(0.95, 1.06)), (s["frame"] - 1) / FPS, 0.55, -0.35 if s["turret"] == 0 else 0.35)
for h in EV["hits"][:-1]:
    put(hit(), (h - 1) / FPS, 0.25, rng.uniform(-0.2, 0.2))
if EV.get("explode"):
    te = (EV["explode"] - 1) / FPS
    ex = explosion(); put(ex, te, 0.9, -0.08); put(ex, te + 0.012, 0.9, 0.08)   # 양쪽 귀에 아주 조금 어긋나게(넓게 들림)
    put(whoosh(), te + 0.6, 0.35, 0.5)
hum = np.sin(2 * np.pi * 48 * np.arange(len(L)) / SR) * 0.03 + lp(rng.standard_normal(len(L)), 200) * 0.02   # 바탕 웅웅
L += hum; R += hum
pk = max(np.abs(L).max(), np.abs(R).max()); L, R = L / pk * 0.89, R / pk * 0.89
END = int(EV["frames"] / FPS * SR); fd = int(0.4 * SR)          # 영상 끝에서 0.4초 동안 줄어듦
L[END - fd:END] *= np.linspace(1, 0, fd); R[END - fd:END] *= np.linspace(1, 0, fd); L[END:] = 0; R[END:] = 0
import soundfile as sf
wav = OUT.rsplit(".", 1)[0] + "_소리.wav"
sf.write(wav, np.stack([L, R], 1).astype(np.float32), SR)
if "--소리만" not in sys.argv:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", VID, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", OUT], check=True)
print("완료", OUT, wav)
