"""처량한 트로트 연주곡 — 기타 2명 + 아코디언 1명 (직접 지은 오리지널, 사용자 2026-11-30 '흥남부두같이 처량한 느낌의 트롯 연주곡' — 분위기만, 가락은 새로 지음)
   느린 2박자(96 BPM) '쿵짝', 가단조 요나누키(라·시·도·미·파), 긴 음마다 깊은 꺾기·떨림
   기타1(왼쪽) = 사이 가락(아코디언이 길게 끄는 마디 뒤 반에 대답하는 내림 가락) + B 에서 떨어 치기(트레몰로) 가락
   기타2(오른쪽) = 쿵(근음·5도)·짝(엇박 화음), 아코디언(가운데) = 전주·A 가락, B 에선 긴 화음
   짜임: 전주 4 → A 8 → A' 8 → B(기타 떨어 치기) 8 → A'(아코디언+기타 함께) 8 → 맺음 2
   사용: python 실사3D/처량트롯.py <결과.mp3> [--박자 96] [--듀오(기타 1 반주 + 아코디언 가락, 2026-12-01)] [--기타만(아코디언 없이 기타 듀엣: 아코디언 가락을 기타1이 맡음)] [--코드기록 <폴더>(기타 손 모양용 코드표: 처량_반주.json·처량_가락.json)]"""
import sys, os, subprocess, wave
import numpy as np
from scipy.signal import lfilter
a = sys.argv[1:]; out = a[0]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
# 듀오: 기타(왼쪽 4번) 쿵짝 반주 + 아코디언(오른쪽 1번) 가락 전부
BPM = opt("--박자", 96); GONLY = "--기타만" in a; DUO = "--듀오" in a; GP, AP = (-0.45, 0.4) if DUO else (0.45, 0.0); BT = 60 / BPM; E = BT / 2; BAR = 2 * BT; SR = 44100; rng = np.random.default_rng(11)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def env(t, dur, att, rel):
    return (0.5 - 0.5 * np.cos(np.pi * np.clip(t / att, 0, 1))) * (0.5 - 0.5 * np.cos(np.pi * np.clip((dur - t) / rel, 0, 1)))
def accordion(m, dur, vol, bright=0.7, bend=True):
    n = int(dur * SR); t = np.arange(n) / SR; st = np.zeros(n)
    if bend and dur > 1.5 * E:                                            # 꺾기: 반음 아래에서 밀어 올리고 끝에서 반음 가까이 떨굼 (처량하게 깊게)
        st += -1.0 * np.exp(-t / 0.05) - 0.5 * np.clip((t - (dur - 0.22)) / 0.22, 0, 1) ** 2
    vib = 0.24 * np.clip((t - 0.3) / 0.4, 0, 1) * np.sin(2 * np.pi * 5.4 * t)
    fr = hz(m) * 2 ** ((st + vib) / 12); s = 0
    for det in (0.0, 0.0042, -0.0028):
        ph = 2 * np.pi * np.cumsum(fr * (1 + det)) / SR
        for k in range(1, 8): s = s + np.sin(k * ph) * bright ** (k - 1) / k ** 1.05
    return s * env(t, dur, 0.04, 0.1) * vol / 3
def ks(f, dur, bright=0.5, damp=0.996):
    n = int(dur * SR); N = max(2, int(SR / f)); exc = np.zeros(n); b = rng.uniform(-1, 1, N); k = max(1, int(round((1 - bright) * 6)))
    exc[:N] = np.convolve(b, np.ones(k) / k, "same")
    if f < 330:                                                           # 낮은 음: 튕김 소음을 걸러 '틱틱' 소리 없앰 (사용자 2026-12-01)
        pole = 0.55 + 0.35 * (1 - f / 330); exc[:N] = lfilter([1 - pole], [1, -pole], lfilter([1 - pole], [1, -pole], exc[:N])); exc[:N] /= np.abs(exc[:N]).max() + 1e-9
    aa = np.zeros(N + 2); aa[0], aa[N], aa[N + 1] = 1, -0.5 * damp, -0.5 * damp
    y = lfilter([1.0], aa, exc); return y / (np.abs(y).max() + 1e-9)
def guitar(m, dur, vol, bright=0.5, vib=0.0, slide=False):
    y = ks(hz(m) * (2 ** (-1 / 12) if slide else 1), dur + 0.05, bright); t = np.arange(len(y)) / SR
    st = (np.clip(t / 0.08, 0, 1) if slide else 0) + vib * np.clip((t - 0.2) / 0.3, 0, 1) * np.sin(2 * np.pi * 5.3 * t)   # 미끄러져 올라감·떨림
    if slide or vib:
        r = 2 ** (np.asarray(st) / 12) * np.ones(len(y)); pos = np.clip(np.cumsum(r) - r[0], 0, len(y) - 1); y = np.interp(pos, np.arange(len(y)), y)
    return y * env(t, dur + 0.05, 0.014 if m < 57 else 0.002, 0.07) * vol
def tremolo(m, dur, vol):                                                 # 떨어 치기: 16분음표마다 다시 튕김, 세기를 조금씩 다르게
    n = int(dur * SR) + int(0.3 * SR); y = np.zeros(n); step = E / 2; k = 0
    while k * step < dur - 0.02:
        g = guitar(m, step * 1.6, vol * (0.85 + 0.15 * rng.random()) * (1.0 if k % 2 == 0 else 0.8), 0.6, vib=0.12); i = int(k * step * SR); j = min(n, i + len(g)); y[i:j] += g[: j - i]; k += 1
    return y
CH = {"Am": (45, 52, [57, 60, 64]), "Dm": (50, 45, [57, 62, 65]), "E7": (40, 47, [56, 59, 62, 64]), "F": (41, 48, [57, 60, 65])}
INTRO = [("Am", [(76, 4)]), ("Dm", [(77, 2), (76, 1), (72, 1)]), ("E7", [(71, 2), (72, 1), (71, 1)]), ("Am", [(69, 4)])]
A1 = [("Am", [(69, 2), (72, 2)]), ("Am", [(76, 3), (77, 1)]), ("Dm", [(76, 2), (72, 1), (71, 1)]), ("Am", [(69, 4)]),
      ("F", [(72, 2), (76, 2)]), ("Am", [(77, 2), (76, 1), (72, 1)]), ("E7", [(71, 3), (72, 1)]), ("E7", [(71, 4)])]
A2 = [("Am", [(69, 2), (72, 2)]), ("Am", [(76, 3), (77, 1)]), ("Dm", [(81, 2), (77, 1), (76, 1)]), ("Am", [(76, 4)]),
      ("Dm", [(77, 2), (76, 1), (72, 1)]), ("Am", [(72, 2), (71, 1), (69, 1)]), ("E7", [(71, 2), (72, 1), (71, 1)]), ("Am", [(69, 4)])]
B_ = [("Dm", [(77, 2), (81, 2)]), ("Am", [(81, 3), (77, 1)]), ("Dm", [(77, 2), (76, 1), (77, 1)]), ("Am", [(76, 4)]),
      ("F", [(72, 2), (76, 1), (77, 1)]), ("Am", [(76, 2), (72, 1), (69, 1)]), ("E7", [(71, 3), (72, 1)]), ("E7", [(71, 4)])]
END = [("Dm", [(77, 2), (76, 1), (71, 1)]), ("Am", [(69, 4)])]
SONG = ([(c, m, "a") for c, m in INTRO] + [(c, m, "a") for c, m in A1] + [(c, m, "a") for c, m in A2] + [(c, m, "g") for c, m in B_]
        + [(c, m, "ag") for c, m in A2] + [(c, m, "ag") for c, m in END])
FILL = {"Am": [(76, 1), (72, 1)], "E7": [(74, 1), (71, 1)], "Dm": [(77, 1), (74, 1)], "F": [(77, 1), (72, 1)]}   # 기타1 대답(둘째 박 8분 두 개, 내려감)
DUR = len(SONG) * BAR + 4.0; N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
def put(sig, t, pan=0.0):
    i = int(t * SR)
    if i >= N: return
    n = min(len(sig), N - i); L[i:i + n] += sig[:n] * (1 - pan); R[i:i + n] += sig[:n] * (1 + pan)
for b, (cn, mel, inst) in enumerate(SONG):
    t0 = b * BAR; root, fifth, ch = CH[cn]; last = b == len(SONG) - 1
    if not last:                                                          # 기타2: 쿵(근음·5도) 짝(엇박 화음) — 오른쪽
        for k, bn in enumerate((root, fifth)):
            put(guitar(bn, BT * 0.95, 0.40, 0.32), t0 + k * BT, GP)
            for j, m in enumerate(ch): put(guitar(m, E * 0.8, 0.12, 0.5), t0 + k * BT + E + j * 0.012, GP)
    if inst == "g":                                                       # B: 아코디언은 긴 화음(가운데), 기타1 떨어 치기 가락(왼쪽)
        if not GONLY and not DUO:
            for m in ch[:3]: put(accordion(m, BAR * 0.98, 0.055, 0.5, bend=False), t0, 0.0)
    t = t0
    for m, d in mel:
        dd = (d * E + 3.0) if last else d * E + 0.06
        if (inst in ("a", "ag") or DUO) and not GONLY: put(accordion(m, dd, 0.27), t, AP)
        if inst in ("a", "ag") and GONLY:                                  # 기타 듀엣: 기타1이 가락 (긴 음은 떨어 치기, 짧은 음은 떨림·미끄럼)
            if d >= 3: put(tremolo(m - 12, dd, 0.22), t, -0.45)
            else: put(guitar(m - 12, dd, 0.34, 0.62, vib=0.3, slide=d >= 2), t, -0.45)
        if inst == "ag" and not GONLY and not DUO: put(guitar(m - 12, dd, 0.16, 0.55, vib=0.3, slide=d >= 2), t + 0.012, -0.45)
        if inst == "g" and not DUO:
            if d >= 2: put(tremolo(m - 12, dd, 0.20), t, -0.45)
            else: put(guitar(m - 12, dd, 0.3, 0.6, vib=0.2), t, -0.45)
        t += d * E
    if inst in ("a",) and len(mel) == 1 and b >= 4 and not GONLY and not DUO:                       # 아코디언이 한 마디를 길게 끄는 곳: 기타1이 뒤 반에 대답
        for k, (m, d) in enumerate(FILL[cn]): put(guitar(m - 12, E * 1.2, 0.26, 0.6, vib=0.25, slide=k == 0), t0 + BT + k * E, -0.45)
    if last:
        for m in (45, 57, 60, 64, 69):
            if not GONLY: put(accordion(m, 3.5, 0.08, 0.5, bend=False), t0, AP)
            put(guitar(m, 3.5, 0.13, 0.45), t0 + 0.03 * (m % 5), -0.3)
        if not DUO: put(tremolo(57, 2.5, 0.12), t0 + BT, -0.45)
mix = np.stack([L, R], 1); rev = np.zeros_like(mix)
for dl, g in ((0.031, 0.24), (0.053, 0.19), (0.089, 0.15), (0.137, 0.12), (0.211, 0.09), (0.32, 0.07), (0.47, 0.05), (0.68, 0.03)):   # 처량하게 울림을 넉넉히
    k = int(dl * SR); rev[k:] += mix[:-k] * g
mix = mix + rev; mix[:int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))[:, None]; fo = int(2.0 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
mix /= np.abs(mix).max() / 0.88; wp = out[:-4] + ".wav"
with wave.open(wp, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
if out.endswith(".mp3"): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wp, "-b:a", "192k", out], check=True); os.remove(wp)
print("→", out, f"({DUR:.1f}초, {BPM:.0f} BPM, {len(SONG)}마디)")
if "--코드기록" in a:                                                     # 기타샷.py --코드표 용 (마디마다 코드, 2026-11-30 3중주 영상)
    import json
    d_ = a[a.index("--코드기록") + 1]; os.makedirs(d_, exist_ok=True)
    base = {"빠르기": BPM, "박초": BT, "길이초": round(DUR, 3), "코드": [{"시작초": round(b * BAR, 3), "코드": c} for b, (c, _, _) in enumerate(SONG)]}
    json.dump(dict(base, 아르페지오_초당=round(1 / E, 3)), open(os.path.join(d_, "처량_반주.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(dict(base, 아르페지오_초당=round(1 / BT, 3)), open(os.path.join(d_, "처량_가락.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    notes, tb_ = [], 0.0                                                    # 가락 음표(박 단위: 시작, 끝, 음) — 기타샷.py --악보 (긴 음에서 눈을 지그시 감음)
    for c_, mel_, _ in SONG:
        for m_, dd_ in mel_: notes.append([round(tb_, 3), round(tb_ + dd_ / 2, 3), m_]); tb_ += dd_ / 2
    json.dump(notes, open(os.path.join(d_, "처량_악보.json"), "w", encoding="utf-8"))
    print("코드표·악보 →", d_)
