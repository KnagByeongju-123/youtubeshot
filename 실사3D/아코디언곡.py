"""아코디언 연주곡 샘플 (직접 지은 오리지널 3박자 왈츠, 저작권 걱정 없음 — 사용자 2026-11-30 '아코디언 연주곡 샘플 mp3')
   A(가 단조, 16마디: 쓸쓸하게) → B(다 장조, 16마디: 밝게) → A 다시(끝 화음으로 맺음). 아코디언 소리는 샹송음악.py 의 '뮈제트'(리드 셋을 살짝 어긋나게 떨림)
   오른손 = 가락(B 에선 3도 아래 화음을 같이), 왼손 = 쿵(베이스, 근음·5도 번갈아)-짝-짝(화음 단추). 바람통을 밀고 당기듯 두 마디마다 소리가 살짝 부풂
   사용: python 실사3D/아코디언곡.py <결과.mp3> [--박자 160]"""
import sys, os, subprocess, wave
import numpy as np
a = sys.argv[1:]; out = a[0]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
BPM = opt("--박자", 160); beat = 60 / BPM; SR = 44100
f = lambda m: 440 * 2 ** ((m - 69) / 12)
CH = {"Am": (45, 52, [57, 60, 64]), "Dm": (50, 45, [57, 62, 65]), "E7": (40, 47, [56, 59, 62]), "G": (43, 50, [55, 59, 62]),
      "G7": (43, 50, [53, 59, 62]), "C": (48, 43, [55, 60, 64]), "F": (41, 48, [57, 60, 65])}
A_CH = "Am Dm E7 Am Dm G C E7 Am Dm G C F Dm E7 Am".split()
A_MEL = [[(76, 1.5), (74, .5), (72, 1)], [(69, 2), (77, 1)], [(76, 1.5), (74, .5), (71, 1)], [(72, 3)],
         [(74, 1), (77, 1), (81, 1)], [(79, 1.5), (77, .5), (74, 1)], [(76, 2), (72, 1)], [(71, 1), (68, 1), (71, 1)],
         [(69, 1), (72, 1), (76, 1)], [(77, 1.5), (76, .5), (74, 1)], [(74, 1), (71, 1), (67, 1)], [(72, 1.5), (74, .5), (76, 1)],
         [(77, 2), (81, 1)], [(77, 1), (76, 1), (74, 1)], [(76, 1.5), (74, .5), (71, 1)], [(69, 3)]]
B_CH = "C Am F G7 C E7 Am G7 F G7 C Am Dm G7 C E7".split()
B_MEL = [[(79, 1.5), (76, .5), (72, 1)], [(81, 2), (76, 1)], [(77, 1), (81, 1), (84, 1)], [(83, 2), (79, 1)],
         [(76, 1.5), (79, .5), (84, 1)], [(83, 1.5), (80, .5), (76, 1)], [(81, 1), (79, 1), (76, 1)], [(74, 3)],
         [(72, 1), (77, 1), (81, 1)], [(71, 1), (74, 1), (79, 1)], [(76, 1.5), (74, .5), (72, 1)], [(69, 2), (72, 1)],
         [(74, 1.5), (76, .5), (77, 1)], [(79, 1.5), (77, .5), (74, 1)], [(72, 2), (76, 1)], [(71, 1), (74, 1), (68, 1)]]
BARS = [(c, m, 0) for c, m in zip(A_CH, A_MEL)] + [(c, m, 1) for c, m in zip(B_CH, B_MEL)] + [(c, m, 2) for c, m in zip(A_CH, A_MEL)]
DUR = len(BARS) * 3 * beat + 3.0; N = int(DUR * SR); mix = np.zeros(N)
def add(sig, at):
    i = int(at * SR)
    if i >= N: return
    n = min(len(sig), N - i); mix[i:i + n] += sig[:n]
def smooth_env(t, dur, att, rel):
    """시작·끝을 코사인 곡선으로 부드럽게 (사용자 2026-11-30 '음 바뀔 때 미세하게 튀는 부분' — 직선으로 짧게 끊어 틱 소리가 났음)"""
    a_ = 0.5 - 0.5 * np.cos(np.pi * np.clip(t / att, 0, 1)); r_ = 0.5 - 0.5 * np.cos(np.pi * np.clip((dur - t) / rel, 0, 1)); return a_ * r_
def accordion(m, dur, vol, bright=0.7):
    n = int(dur * SR); t = np.arange(n) / SR; vib = 1 + 0.0035 * np.sin(2 * np.pi * 5.6 * t); s = 0
    for det in (0.0, 0.0042, -0.0028):                                   # 뮈제트 떨림
        ph = 2 * np.pi * np.cumsum(f(m) * (1 + det) * vib) / SR
        for k in range(1, 8): s = s + np.sin(k * ph) * (bright ** (k - 1)) / k ** 1.05
    return s * smooth_env(t, dur, 0.045, 0.09) * vol / 3
def bass(m, dur, vol):
    n = int(dur * SR); t = np.arange(n) / SR; ph = 2 * np.pi * f(m) * t
    return (np.sin(ph) + 0.45 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)) * np.exp(-t / 0.45) * smooth_env(t, dur, 0.012, 0.12) * vol   # 끝을 잘라 '틱' 소리가 났음
THIRD = {0: 3, 2: 4, 4: 3, 5: 4, 7: 3, 9: 3, 11: 3}                       # 다장조 음계에서 3도 아래 반음 수
for b, (cn, mel, sec) in enumerate(BARS):
    t0 = b * 3 * beat; root, fifth, ch = CH[cn]; sw = 1 + 0.12 * np.sin(np.pi * (b % 2 + 0.5) / 2)   # 바람통 부풂
    add(bass(root if b % 2 == 0 else fifth, beat * 0.95, 0.5), t0)                                  # 쿵
    for k in (1, 2):                                                                              # 짝 짝
        for m in ch: add(accordion(m, beat * 0.55, 0.075 * sw, 0.5), t0 + k * beat)
    last = b == len(BARS) - 1; t = t0
    for m, d in mel:
        dd = (d + 2.5) * beat if last else d * beat + 0.06     # 다음 음과 살짝 겹쳐(레가토) 이음매가 끊기지 않게
        add(accordion(m, dd, 0.27 * sw), t)
        if sec == 1: add(accordion(m - THIRD.get(m % 12, 3), dd, 0.15 * sw), t)              # B: 3도 아래 화음
        if sec == 2 and b >= len(BARS) - 4: add(accordion(m - 12, dd, 0.12 * sw), t)            # 끝 네 마디: 옥타브 아래 겹침
        t += d * beat
    if last:
        for m in (45, 57, 60, 64, 69): add(accordion(m, 3 * beat + 2.5, 0.10, 0.5), t0)          # 끝 화음
mix[:int(0.03 * SR)] *= np.linspace(0, 1, int(0.03 * SR)); fo = int(1.5 * SR); mix[-fo:] *= np.linspace(1, 0, fo)
rev = np.zeros_like(mix)
for dl, g in ((0.029, 0.22), (0.047, 0.17), (0.083, 0.12), (0.131, 0.09), (0.197, 0.06), (0.29, 0.04)):
    k = int(dl * SR); rev[k:] += mix[:-k] * g
mix = mix + rev; mix /= np.abs(mix).max() / 0.85
st = np.stack([mix, np.roll(mix, int(0.008 * SR))], 1); wp = out[:-4] + ".wav"
with wave.open(wp, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
if out.endswith(".mp3"): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wp, "-b:a", "192k", out], check=True); os.remove(wp)
print("→", out, f"({DUR:.1f}초, {BPM:.0f} BPM 왈츠, {len(BARS)}마디)")
