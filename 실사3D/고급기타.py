"""고급 기타 소리 (사용자 2026-12-04 '기타도 고급 성능으로') — 연주곡 도구들이 함께 씀 (바로크샹송.py·샹송기타곡.py·기타연주곡.py)
   · pluck_hq(f, dur, amp, bright): 줄 하나를 튕긴 소리를 배음(부분음)마다 계산 — 음높이가 정확하고(예전 카플러스-스트롱은 높은 음이 조금 어긋남)
       - 튕긴 자리(줄 길이의 13%, 울림구멍 근처)에 따라 배음 크기가 달라짐 → 실제 기타의 '퉁' 하는 결
       - 높은 배음일수록 빨리 잦아듦, 낮은 음은 길게(여운 3~6초)
       - 줄이 두 방향으로 떨려 아주 느린 맥놀이(살아 있는 소리), 아주 조금 어긋난 배음(실제 줄의 뻣뻣함)
       - 손가락·손톱이 줄에 닿는 짧은 소리
   · guitar_body(x): 기타 몸통 울림을 덧씌움 — 울림구멍 공기(약 100Hz)·앞판(200Hz)·앞뒤판(390·460·600Hz) + 700~5000Hz 촘촘한 울림, 바로 가는 소리
   사용: G = load(); y = G.pluck_hq(196, 2.0, 0.5, 0.4); 트랙 = G.guitar_body(트랙)"""
import numpy as np
from scipy.signal import fftconvolve, butter, sosfilt
SR = 44100
_rng = np.random.default_rng(21)


def pluck_hq(f, dur, amp=0.5, bright=0.4, pos=0.13, sustain=1.0):
    ring = min(6.0, max(1.2, 3.5 * (196 / f) ** 0.5)) * sustain      # 낮은 음은 오래 울림
    n = int(SR * min(dur + ring * 0.6, ring)); t = np.arange(n) / SR; s = np.zeros(n)
    B = 0.00008                                                         # 줄 뻣뻣함(배음이 아주 조금 높아짐)
    kmax = int(min(40, 9000 / f))
    for k in range(1, kmax + 1):
        fk = k * f * np.sqrt(1 + B * k * k)
        a_ = abs(np.sin(np.pi * k * pos)) / k ** (1.35 - 0.5 * bright)   # 튕긴 자리·밝기
        tau = ring / (1 + 0.6 * (k - 1) ** 1.15)                         # 높은 배음일수록 빨리 잦아듦
        ph = _rng.uniform(0, 6.283)
        d = 0.35 + 0.15 * _rng.random()                                  # 두 방향 떨림: 조금 다른 높이·잦아듦 → 느린 맥놀이
        s += a_ * (np.sin(2 * np.pi * fk * t + ph) * np.exp(-t / tau) * 0.6 + np.sin(2 * np.pi * (fk + d) * t + ph) * np.exp(-t / (tau * 1.4)) * 0.4)
    m = int(0.012 * SR)                                                  # 손가락·손톱이 줄에 닿는 소리
    tick = sosfilt(butter(2, [1500, 7000], "band", fs=SR, output="sos"), _rng.standard_normal(m)) * np.exp(-np.arange(m) / (0.0025 * SR))
    s[:m] += tick * 0.12 * (0.5 + bright)
    s *= np.minimum(1, t / 0.0015)                                       # 아주 짧게 일어남 (딸깍 소리 없게)
    return s / (np.abs(s).max() + 1e-9) * amp


def guitar_body(x):
    n = int(0.4 * SR); t = np.arange(n) / SR; ir = np.zeros(n); r2 = np.random.default_rng(5)
    modes = [(100, 1.3, 14), (196, 1.2, 22), (285, 0.5, 25), (390, 0.7, 30), (460, 0.6, 30), (600, 0.45, 35)]
    for f in r2.uniform(700, 5000, 120): modes.append((f, 0.25 * r2.uniform(0.4, 1.0) * (1.3 if 2000 < f < 3500 else 1.0), r2.uniform(35, 80)))
    for f, a_, q in modes: ir += a_ * np.exp(-np.pi * f * t / q) * np.sin(2 * np.pi * f * t + r2.uniform(0, 6))
    ir /= np.abs(ir).max(); ir[0] += 2.5                                 # 바로 가는 줄 소리 + 몸통 울림
    y = fftconvolve(x, ir)[: len(x)]
    return y / (np.abs(y).max() + 1e-9) * (np.abs(x).max() + 1e-9)


def load():
    """다른 도구에서: G = (이 파일을 실행해 얻은 모듈 같은 것) — import 경로 없이 쓰려고"""
    import types; m = types.SimpleNamespace(pluck_hq=pluck_hq, guitar_body=guitar_body); return m
