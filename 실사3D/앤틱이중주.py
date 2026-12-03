"""앤틱 이중주 — 아코디언(가락) + 기타(반주) 오리지널 3곡 (직접 지음, 사용자 2026-12-03 '두 주인공이 할 수 있는 연주곡 3개, 앤틱하게')
   여자모델5번 기타 + 남자모델2번 아코디언 (비 오는 골목 카페). 옛 축음기 소리: 소리 폭을 좁히고(낮은·높은 소리 깎음) 판 긁힘·쉬익 소리·느린 회전 흔들림
   곡 1 「몽마르트르 왈츠」  Am 3/4 138 BPM — 뮈제트 왈츠, 기타 쿵-짝-짝
   곡 2 「센 강의 탱고」     Dm 4/4 100 BPM — 하바네라 리듬(둥-.둥 둥 둥), 아코디언은 끊어 치다 길게 끔
   곡 3 「옛 카페의 스윙」   Gm 4/4 150 BPM — 집시 스윙, 기타 라 퐁프(쿵-착 쿵-착), 8분음표 길게-짧게
   화음은 기타샷.py 손 모양 표에 있는 것만 (Gm D7 Cm Bb Eb F Am Dm G7 C E7 C7 A7)
   사용: python 실사3D/앤틱이중주.py <곡번호 1~3> <결과.mp3> [--코드기록 <json>](기타 왼손) [--악보기록 <json>](아코디언 손가락, [시작박, 끝박, 음]) [--옛소리 1.0]"""
import sys, os, subprocess, wave, json
import numpy as np
from scipy.signal import lfilter, butter
a = sys.argv[1:]; SONG_NO = int(a[0]); out = a[1]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
SR = 44100; rng = np.random.default_rng(1203 + SONG_NO)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
CH = {"Am": [45, 52, 57, 60, 64], "Dm": [38, 50, 57, 62, 65], "E7": [40, 47, 52, 56, 62], "C": [48, 55, 60, 64, 67], "G7": [43, 50, 55, 59, 65],
      "A7": [45, 52, 55, 61, 64], "Gm": [43, 50, 55, 58, 62], "F": [41, 48, 53, 57, 60], "C7": [48, 52, 58, 60, 64], "Cm": [48, 55, 60, 63, 67],
      "D7": [38, 50, 57, 60, 66], "Bb": [46, 53, 58, 62, 65], "Eb": [39, 51, 58, 63, 67]}
# ── 곡 (가락: (음, 길이 8분음표 단위), 0 = 쉼) ──
if SONG_NO == 1:
    NAME, BPM, PER, STYLE = "몽마르트르 왈츠", 138, 6, "waltz"
    A_ = [("Am", [(76, 2), (75, 1), (76, 1), (81, 2)]), ("Am", [(79, 2), (77, 2), (76, 2)]), ("Dm", [(77, 2), (76, 1), (77, 1), (81, 2)]), ("Am", [(76, 6)]),
          ("E7", [(74, 2), (71, 2), (68, 2)]), ("E7", [(71, 1), (74, 1), (76, 1), (74, 1), (71, 2)]), ("Am", [(72, 2), (71, 2), (69, 2)]), ("E7", [(68, 4), (71, 2)])]
    B_ = [("C", [(72, 2), (76, 2), (79, 2)]), ("G7", [(77, 4), (74, 2)]), ("C", [(76, 2), (79, 2), (84, 2)]), ("Am", [(81, 6)]),
          ("Dm", [(77, 2), (81, 2), (77, 2)]), ("E7", [(76, 2), (74, 2), (71, 2)]), ("Am", [(69, 2), (72, 2), (76, 2)]), ("Am", [(81, 6)])]
    INTRO, END = ["Am", "E7"], [("Am", [(69, 6)])]
elif SONG_NO == 2:
    NAME, BPM, PER, STYLE = "센 강의 탱고", 100, 8, "habanera"
    A_ = [("Dm", [(74, 3), (76, 1), (77, 2), (76, 2)]), ("A7", [(73, 6), (69, 2)]), ("A7", [(76, 3), (77, 1), (79, 2), (77, 2)]), ("Dm", [(74, 8)]),
          ("Gm", [(79, 3), (81, 1), (82, 2), (81, 2)]), ("Dm", [(77, 3), (76, 1), (74, 4)]), ("A7", [(76, 2), (73, 2), (76, 2), (79, 2)]), ("Dm", [(77, 4), (74, 4)])]
    B_ = [("F", [(81, 3), (79, 1), (77, 2), (81, 2)]), ("C7", [(79, 6), (76, 2)]), ("F", [(77, 3), (79, 1), (81, 2), (84, 2)]), ("Dm", [(86, 8)]),
          ("Gm", [(82, 3), (81, 1), (79, 2), (77, 2)]), ("Dm", [(81, 3), (77, 1), (74, 4)]), ("A7", [(73, 2), (76, 2), (79, 2), (76, 2)]), ("Dm", [(74, 8)])]
    INTRO, END = ["Dm", "A7"], [("Dm", [(74, 8)])]
else:
    NAME, BPM, PER, STYLE = "옛 카페의 스윙", 150, 8, "pompe"
    A_ = [("Gm", [(67, 1), (70, 1), (74, 2), (72, 1), (70, 1), (67, 2)]), ("Gm", [(74, 2), (79, 4), (77, 2)]), ("Cm", [(75, 1), (74, 1), (72, 2), (75, 2), (79, 2)]), ("Gm", [(74, 6), (0, 2)]),
          ("D7", [(72, 1), (74, 1), (72, 1), (69, 1), (66, 2), (69, 2)]), ("D7", [(72, 4), (74, 2), (72, 2)]), ("Gm", [(70, 2), (74, 2), (79, 2), (74, 2)]), ("D7", [(78, 4), (0, 4)])]
    B_ = [("Cm", [(79, 2), (77, 1), (75, 1), (72, 4)]), ("F", [(77, 2), (75, 1), (74, 1), (72, 4)]), ("Bb", [(74, 2), (77, 2), (82, 4)]), ("Eb", [(79, 6), (0, 2)]),
          ("Cm", [(75, 1), (77, 1), (79, 2), (84, 4)]), ("D7", [(81, 2), (78, 2), (74, 4)]), ("Gm", [(79, 8)]), ("D7", [(78, 2), (74, 2), (72, 2), (69, 2)])]
    INTRO, END = ["Gm", "D7"], [("Gm", [(67, 8)])]
BT = 60 / BPM; E = BT / 2; BAR = PER * E
def orn(bars):                                                              # 둘째 A: 긴 음 앞에 위 이웃음 꾸밈 (아코디언다운 장식)
    r = []
    for c, mel in bars:
        m2 = []
        for m, d in mel:
            if m and d >= 4: m2 += [(m + 1 if (m % 12) in (4, 11) else m + 2, 1), (m, d - 1)]
            else: m2.append((m, d))
        r.append((c, m2))
    return r
SONG = [(c, [], "intro") for c in INTRO] + [(c, m, "A") for c, m in A_] + [(c, m, "B") for c, m in B_] + [(c, m, "A2") for c, m in orn(A_)] + \
       ([(c, m, "B") for c, m in orn(B_)] + [(c, m, "A") for c, m in A_] if SONG_NO == 1 or "--길게" in a else []) + [(c, m, "end") for c, m in END]   # 1번은 B·A 한 번 더 → 약 1분 (사용자 2026-12-03 '1번곡 1분 정도 길게')
DUR = len(SONG) * BAR + 3.5; N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
def put(sig, t, pan=0.0):
    i = int(max(0.0, t) * SR)
    if i >= N: return
    n = min(len(sig), N - i); L[i:i + n] += sig[:n] * (1 - pan); R[i:i + n] += sig[:n] * (1 + pan)
def env(t, dur, att, rel):
    return (0.5 - 0.5 * np.cos(np.pi * np.clip(t / att, 0, 1))) * (0.5 - 0.5 * np.cos(np.pi * np.clip((dur - t) / rel, 0, 1)))
def ks(f, dur, bright=0.5, damp=0.996):
    n = int(dur * SR); Nn = max(2, int(SR / f)); exc = np.zeros(n); b = rng.uniform(-1, 1, Nn); k = max(1, int(round((1 - bright) * 6)))
    exc[:Nn] = np.convolve(b, np.ones(k) / k, "same"); aa = np.zeros(Nn + 2); aa[0], aa[Nn], aa[Nn + 1] = 1, -0.5 * damp, -0.5 * damp
    y = lfilter([1.0], aa, exc); return y / (np.abs(y).max() + 1e-9)
def guitar(m, dur, vol, bright=0.45, damp=0.996):
    y = ks(hz(m), dur + 0.05, bright, damp); t = np.arange(len(y)) / SR; return y * env(t, dur + 0.05, 0.002, 0.07) * vol
def accordion(m, dur, vol, bright=0.72):
    n = int((dur + 0.05) * SR); t = np.arange(n) / SR; vib = 1 + 0.0035 * np.sin(2 * np.pi * 5.2 * t); s = 0
    for det in (0.0, 0.0042, -0.0035):                                     # 뮈제트: 리드 셋을 살짝 어긋나게 (떨리는 파리 아코디언 소리)
        ph = 2 * np.pi * np.cumsum(hz(m) * (1 + det) * vib) / SR
        for k in range(1, 8): s = s + np.sin(k * ph) * (bright ** (k - 1)) / k ** 1.05
    return s * env(t, dur + 0.05, 0.035, 0.06) * vol / 3
# ── 기타 반주 ──
for b, (cn, mel, part) in enumerate(SONG):
    t0 = b * BAR; ch = CH[cn]; last = part == "end"; hum = lambda: 0.007 * rng.random()
    if last:
        for j, m in enumerate(ch): put(guitar(m, 3.5, 0.22 if j else 0.32), t0 + j * 0.05, -0.25)
        continue
    if STYLE == "waltz":                                                    # 쿵-짝-짝
        put(guitar(ch[0], BT * 1.6, 0.34, 0.4), t0 + hum(), -0.25)
        for bt in (1, 2):
            for j, m in enumerate(ch[-3:]): put(guitar(m, BT * 0.55, 0.13, 0.5, 0.99), t0 + bt * BT + j * 0.007 + hum(), -0.2)
    elif STYLE == "habanera":                                               # 둥-.둥 둥 둥 (16분음표 0·3·4·6 / 8·11·12·14)
        for k16, kind in ((0, "b"), (3, "c"), (4, "c"), (6, "c"), (8, "b5"), (11, "c"), (12, "c"), (14, "c")):
            tt = t0 + k16 * BT / 4 + hum()
            if kind == "b": put(guitar(ch[0], BT * 0.9, 0.34, 0.38), tt, -0.25)
            elif kind == "b5": put(guitar(ch[1], BT * 0.9, 0.30, 0.38), tt, -0.25)
            else:
                for j, m in enumerate(ch[-3:]): put(guitar(m, BT * 0.4, 0.11, 0.5, 0.99), tt + j * 0.006, -0.2)
    else:                                                                   # 라 퐁프: 1·3박 베이스+화음 짧게, 2·4박 화음 세게 끊어 침
        for bt in range(4):
            tt = t0 + bt * BT + hum()
            if bt in (0, 2): put(guitar(ch[0] if bt == 0 else ch[1], BT * 0.5, 0.32, 0.4, 0.993), tt, -0.25)
            for j, m in enumerate(ch[-4:]): put(guitar(m, BT * (0.22 if bt % 2 else 0.35), 0.10 if bt % 2 == 0 else 0.14, 0.55, 0.985), tt + j * 0.005, -0.2)
# ── 아코디언 가락 ──
NOTES = []                                                                  # [시작 박, 끝 박, 음] (기타샷 --악보: 아코디언 손가락)
for b, (cn, mel, part) in enumerate(SONG):
    t = b * BAR; last = part == "end"
    for m, d in mel:
        if STYLE == "pompe":                                                 # 스윙: 8분음표 두 개 = 길게(2/3)-짧게(1/3)
            pos = (t - b * BAR) / E; on_beat = abs(pos - round(pos / 2) * 2) < 1e-6
            dd = d * E + ((E / 3) if (d == 1 and on_beat) else (-E / 3) if (d == 1) else 0)
            ts = t + ((E / 3) if (d == 1 and not on_beat) else 0)
        else: dd, ts = d * E, t
        if m:
            L_ = (dd + 2.5) if last else dd * (0.62 if STYLE == "habanera" and d <= 1 else 0.95)
            put(accordion(m, L_, 0.36 if part != "A2" else 0.40), ts + 0.003, 0.25)
            NOTES.append([round(ts / BT, 3), round((ts + L_) / BT, 3), m])
        t += d * E
    if part in ("B",) and STYLE != "pompe":                                 # B 부분: 아코디언 왼손 화음을 마디 첫 박에 옅게
        put(accordion(CH[cn][2], BAR * 0.9, 0.08, 0.5), b * BAR, 0.3)
mix = np.stack([L, R], 1); rev = np.zeros_like(mix)
for dl, g in ((0.019, 0.2), (0.037, 0.15), (0.061, 0.11), (0.097, 0.08), (0.151, 0.05)):   # 작은 카페 울림
    k = int(dl * SR); rev[k:] += mix[:-k] * g
mix = mix + rev
# ── 옛 축음기 소리 ──
OLD = float(opt("--옛소리", "1.0"))
if OLD > 0:
    b_, a_ = butter(2, [220 / (SR / 2), 5200 / (SR / 2)], "band"); band = lfilter(b_, a_, mix, axis=0)
    mono = band.mean(1, keepdims=True); band = 0.55 * band + 0.45 * mono       # 옛 녹음처럼 좌우를 좁힘
    t = np.arange(N) / SR; wow = 0.0018 * OLD * np.sin(2 * np.pi * 0.55 * t) + 0.0006 * OLD * np.sin(2 * np.pi * 7.3 * t)   # 판 회전 흔들림
    pos = np.clip(np.arange(N) + np.cumsum(wow), 0, N - 1)
    band = np.stack([np.interp(pos, np.arange(N), band[:, c]) for c in range(2)], 1)
    hiss = lfilter(*butter(1, 2500 / (SR / 2), "high"), rng.normal(0, 1, N)) * 0.006 * OLD
    crk = np.zeros(N); idx = rng.choice(N, int(DUR * 9 * OLD), replace=False); crk[idx] = rng.uniform(-1, 1, len(idx)) * rng.uniform(0.05, 0.35, len(idx))
    crk = lfilter(*butter(2, 1800 / (SR / 2), "high"), crk) * 0.5
    thump = np.zeros(N); per_ = int(SR * 60 / 78)                              # 78회전 판이 한 바퀴 돌 때마다 낮게 '툭'
    for i in range(0, N, per_): thump[i:i + 400] += np.hanning(400) * 0.02 * OLD
    noise = (hiss + crk + thump)[:, None]
    mix = (1 - min(1.0, OLD)) * mix + min(1.0, OLD) * band + noise
mix[:int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))[:, None]; fo = int(2.5 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
mix /= np.abs(mix).max() / 0.88; wp = out[:-4] + ".wav"
with wave.open(wp, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
if out.endswith(".mp3"): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wp, "-b:a", "192k", out], check=True); os.remove(wp)
if "--코드기록" in a:
    json.dump({"이름": NAME, "빠르기": BPM, "박초": BT, "길이초": round(DUR, 3), "아르페지오_초당": round(1 / E, 3),
               "코드": [{"시작초": round(b * BAR, 3), "코드": c} for b, (c, _, _) in enumerate(SONG)]},
              open(opt("--코드기록", ""), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if "--악보기록" in a: json.dump(NOTES, open(opt("--악보기록", ""), "w", encoding="utf-8"))
print("→", out, f"「{NAME}」 {DUR:.1f}초, {BPM} BPM, {len(SONG)}마디")
