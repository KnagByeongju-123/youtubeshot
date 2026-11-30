"""아코디언 + 기타 트로트 연주곡 샘플 (직접 지은 오리지널, 저작권 걱정 없음 — 사용자 2026-11-30 '아코디언과 기타로 트로트 연주곡 샘플')
   2박자 '쿵짝 쿵짝'(박마다 베이스 '쿵', 엇박에 기타 화음 '짝'), 가단조 요나누키(라·시·도·미·파) 가락에 꺾기(긴 음 아래에서 밀어 올림·끝에서 살짝 떨굼)
   짜임: 전주(아코디언 4마디) → A(아코디언 가락 8마디) → A(기타가 한 옥타브 아래로 겹침) → B(기타 가락, 아코디언은 긴 화음) → A(둘이 함께) → 맺음 4마디
   소리: 아코디언 = 리드 셋 떨림(뮈제트, 아코디언곡.py 와 같음) + 트로트처럼 깊은 떨림, 기타 = 줄 튕김 합성(카플러스-스트롱), 북 = 쿵(낮은 북)·짝(스네어) 작게
   사용: python 실사3D/트로트곡.py <결과.mp3> [--박자 120] [--베이스]
   --베이스: 베이스기타를 더함(사용자 2026-11-30 '베이스기타와 일반 기타, 아코디언 조합') — 쿵(근음·5도)은 베이스가 한 옥타브 낮게, 마디 끝엔 다음 화음으로 걸어가는 음, 일반 기타는 짝 화음만"""
import sys, os, subprocess, wave
import numpy as np
from scipy.signal import lfilter
a = sys.argv[1:]; out = a[0]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
BPM = opt("--박자", 120); BASS = "--베이스" in a; BT = 60 / BPM; E = BT / 2; BAR = 2 * BT; SR = 44100; rng = np.random.default_rng(7)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def env(t, dur, att, rel):
    return (0.5 - 0.5 * np.cos(np.pi * np.clip(t / att, 0, 1))) * (0.5 - 0.5 * np.cos(np.pi * np.clip((dur - t) / rel, 0, 1)))
def accordion(m, dur, vol, bright=0.72, bend=True):
    n = int(dur * SR); t = np.arange(n) / SR
    st = np.zeros(n)
    if bend and dur > 1.5 * E:                                            # 꺾기: 반음 아래에서 0.07초에 밀어 올리고, 끝 0.15초에 살짝 떨굼
        st += -1.0 * np.exp(-t / 0.035) - 0.35 * np.clip((t - (dur - 0.15)) / 0.15, 0, 1) ** 2
    vib = 0.18 * np.clip((t - 0.25) / 0.3, 0, 1) * np.sin(2 * np.pi * 5.8 * t)   # 트로트 떨림(반음의 0.18)
    fr = hz(m) * 2 ** ((st + vib) / 12); s = 0
    for det in (0.0, 0.0042, -0.0028):
        ph = 2 * np.pi * np.cumsum(fr * (1 + det)) / SR
        for k in range(1, 8): s = s + np.sin(k * ph) * bright ** (k - 1) / k ** 1.05
    return s * env(t, dur, 0.03, 0.08) * vol / 3
def ks(f, dur, bright=0.5, damp=0.996):
    n = int(dur * SR); N = max(2, int(SR / f)); exc = np.zeros(n); b = rng.uniform(-1, 1, N); k = max(1, int(round((1 - bright) * 6)))
    exc[:N] = np.convolve(b, np.ones(k) / k, "same"); aa = np.zeros(N + 2); aa[0], aa[N], aa[N + 1] = 1, -0.5 * damp, -0.5 * damp
    y = lfilter([1.0], aa, exc); return y / (np.abs(y).max() + 1e-9)
def guitar(m, dur, vol, bright=0.5, vib=0.0):
    y = ks(hz(m), dur + 0.05, bright); t = np.arange(len(y)) / SR
    if vib:                                                              # 가락 기타: 긴 음에 떨림 (시간 늘이기)
        r = 2 ** (vib * np.clip((t - 0.2) / 0.3, 0, 1) * np.sin(2 * np.pi * 5.5 * t) / 12); pos = np.clip(np.cumsum(r) - r[0], 0, len(y) - 1); y = np.interp(pos, np.arange(len(y)), y)
    return y * env(t, dur + 0.05, 0.002, 0.06) * vol
def bassg(m, dur, vol):
    """부드러운 베이스기타 (사용자 2026-11-30 '베이스 기타 잡음이 좀 들림 — 부드러운 베이스 음'): 줄 튕김 잡음(카플러스-스트롱)을 빼고
       맑은 바탕음 + 약한 2·3배음(배음은 더 빨리 잦아듦), 시작 12ms 를 부드럽게, 손가락으로 둥글게 뜯은 소리"""
    n = int((dur + 0.1) * SR); t = np.arange(n) / SR; ph = 2 * np.pi * hz(m) * t
    # 낮게 울리는 느낌 (사용자 2026-11-30 '베이스는 낮게 울리는 듯한 느낌'): 바탕음을 길게(1.6초에 걸쳐 잦아듦), 한 옥타브 아래 울림을 더하고, 2배음은 약하게
    y = np.sin(ph) * np.exp(-t / 1.6) + 0.45 * np.sin(ph / 2) * np.exp(-t / 1.2) + 0.16 * np.sin(2 * ph) * np.exp(-t / 0.3)
    return y * env(t, dur + 0.1, 0.015, 0.14) * vol
def kick(vol):
    t = np.arange(int(0.25 * SR)) / SR; return np.sin(2 * np.pi * (55 + 90 * np.exp(-t / 0.03)) * t) * np.exp(-t / 0.12) * vol
def snare(vol):
    t = np.arange(int(0.18 * SR)) / SR; nz = lfilter([1, -0.6], [1], rng.uniform(-1, 1, len(t)))
    return (nz * 0.7 + 0.3 * np.sin(2 * np.pi * 190 * t)) * np.exp(-t / 0.06) * vol
CH = {"Am": (45, 52, [57, 60, 64]), "Dm": (50, 45, [57, 62, 65]), "E7": (40, 47, [56, 59, 62, 64]), "F": (41, 48, [57, 60, 65])}
INTRO = [("Am", [(81, 1), (76, 1), (72, 1), (76, 1)]), ("Dm", [(77, 1), (76, 1), (72, 1), (71, 1)]), ("E7", [(71, 1), (72, 1), (71, 1), (68, 1)]), ("E7", [(64, 4)])]
A_ = [("Am", [(76, 2), (77, 1), (76, 1)]), ("Am", [(72, 2), (71, 1), (69, 1)]), ("Dm", [(77, 3), (76, 1)]), ("Am", [(72, 4)]),
      ("Dm", [(81, 2), (77, 1), (76, 1)]), ("Am", [(76, 2), (72, 1), (71, 1)]), ("E7", [(71, 2), (72, 1), (71, 1)]), ("Am", [(69, 4)])]
B_ = [("Dm", [(74, 2), (77, 1), (81, 1)]), ("Am", [(81, 3), (77, 1)]), ("F", [(77, 2), (76, 1), (72, 1)]), ("E7", [(76, 4)]),
      ("Dm", [(77, 2), (81, 1), (77, 1)]), ("Am", [(76, 2), (72, 1), (69, 1)]), ("E7", [(71, 1), (72, 1), (71, 1), (68, 1)]), ("Am", [(69, 4)])]
END = [("Am", [(81, 2), (76, 2)]), ("Dm", [(77, 1), (76, 1), (72, 1), (71, 1)]), ("E7", [(71, 2), (68, 2)]), ("Am", [(69, 4)])]
# (화음, 가락, 가락 악기) — 악기: a=아코디언, g=기타(한 옥타브 아래), ag=아코디언+기타 겹침, gA=기타 가락 + 아코디언 긴 화음
SONG = [(c, m, "a") for c, m in INTRO] + [(c, m, "a") for c, m in A_] + [(c, m, "ag") for c, m in A_] + [(c, m, "gA") for c, m in B_] + [(c, m, "ag") for c, m in A_] + [(c, m, "ag") for c, m in END]
DUR = len(SONG) * BAR + 3.5; N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
def put(sig, t, pan=0.0):
    i = int(t * SR)
    if i >= N: return
    n = min(len(sig), N - i); L[i:i + n] += sig[:n] * (1 - pan) ; R[i:i + n] += sig[:n] * (1 + pan)
for b, (cn, mel, inst) in enumerate(SONG):
    t0 = b * BAR; root, fifth, ch = CH[cn]; last = b == len(SONG) - 1; intro = b < 4
    if not last:
        nxt = CH[SONG[b + 1][0]][0] if b + 1 < len(SONG) else root
        for k, bn in enumerate((root, fifth)):                                          # 쿵: 기타 낮은 줄 (박마다) / 베이스기타가 있으면 베이스가 한 옥타브 낮게
            if BASS:
                if k == 1 and not intro and b % 2 == 1 and nxt != root:                   # 두 마디마다 둘째 박: 5도 → 다음 화음 반음·온음 앞 음으로 걸어감 (8분 두 개)
                    put(bassg(fifth - 12, E * 1.0, 0.62), t0 + BT, 0.0); put(bassg(nxt - 12 + (1 if nxt < fifth else -2), E * 1.05, 0.58), t0 + BT + E, 0.0)
                else: put(bassg(bn - 12, BT * 1.02, 0.7), t0 + k * BT, 0.0)   # 다음 박까지 이어 울림
            else: put(guitar(bn, BT * 0.9, 0.42, 0.35), t0 + k * BT, 0.25)
            for j, m in enumerate(ch):                                                  # 짝: 엇박에 화음 긁기 (줄마다 8ms 차)
                put(guitar(m, E * 0.85, 0.16, 0.55), t0 + k * BT + E + j * 0.008, 0.3)
        if not intro:
            put(kick(0.35), t0); put(kick(0.28), t0 + BT); put(snare(0.10), t0 + E + BT)   # 북: 쿵·쿵, 둘째 박 엇박에 짝
    if inst == "gA":                                                                  # B: 아코디언은 긴 화음 (한 마디)
        for m in ch[:3]: put(accordion(m, BAR * 0.98, 0.06, 0.55, bend=False), t0, -0.2)
    t = t0
    for m, d in mel:
        dd = (d * E + 2.5) if last else d * E + 0.05
        if inst in ("a", "ag"): put(accordion(m, dd, 0.26), t, -0.2)
        if inst == "ag": put(guitar(m - 12, dd, 0.20, 0.6, vib=0.25), t + 0.01, 0.3)
        if inst == "gA": put(guitar(m - 12, dd, 0.34, 0.65, vib=0.35), t, 0.2); put(guitar(m, dd, 0.12, 0.7), t + 0.012, 0.25)
        t += d * E
    if last:
        for m in (45, 57, 60, 64, 69):
            put(accordion(m, 3.0, 0.09, 0.5, bend=False), t0, -0.2); put(guitar(m, 3.0, 0.14, 0.5), t0 + 0.02 * (m % 5), 0.3)
        if BASS: put(bassg(33, 3.0, 0.75), t0)
        put(kick(0.4), t0)
mix = np.stack([L, R], 1)
rev = np.zeros_like(mix)
for dl, g in ((0.027, 0.2), (0.043, 0.16), (0.071, 0.12), (0.113, 0.09), (0.173, 0.06), (0.26, 0.04)):
    k = int(dl * SR); rev[k:] += mix[:-k] * g
mix = mix + rev; mix[:int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))[:, None]; fo = int(1.5 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
mix /= np.abs(mix).max() / 0.88; wp = out[:-4] + ".wav"
with wave.open(wp, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
if out.endswith(".mp3"): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wp, "-b:a", "192k", out], check=True); os.remove(wp)
print("→", out, f"({DUR:.1f}초, {BPM:.0f} BPM 2박자, {len(SONG)}마디)")
