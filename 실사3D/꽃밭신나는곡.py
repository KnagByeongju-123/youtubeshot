"""「꽃밭 소풍」 — 신나는 통기타 스트로크 + 가락 + 손뼉·북·셰이커 (새로 지음, 사용자 2026-12-07 '신나는 곡으로' — 우주돔 꽃 들판 무대용, 40초)
   120BPM 4/4, 한 마디 2초. 오른손은 8분음표마다 긁음(내림·올림 번갈아) = 1초에 2 왕복 → 기타샷.py --오른손 스트로크 --긁기 2.0 과 맞음
   다장조 18마디(36초) + 마지막 화음 울림 4초 = 40초
     가(1~8마디): C G7 Am F ×2 — 스트로크 + 박자
     나(9~16마디): 같은 코드 위에 1번 줄 높은 자리 가락이 노래함
     다(17~18마디): Dm G7 → 마지막 C 를 한 번 크게 긁고 울림
   코드는 기타샷 손 모양 표에 있는 것만 (C G7 Am F Dm)
   사용: python 실사3D/꽃밭신나는곡.py <결과.wav>  → <결과>.json (기타샷 --코드표 용)"""
import sys, os, json
import numpy as np, soundfile as sf
from scipy.signal import lfilter, butter
a = sys.argv[1:]; out = a[0]
SR = 44100; BPM = 120; BEAT = 60 / BPM; BAR = 4 * BEAT; rng = np.random.default_rng(7)
_G = {}; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "고급기타.py"), encoding="utf-8").read(), _G)
pluck = _G["pluck_hq"]; hz = lambda n: 440 * 2 ** ((n - 69) / 12)
VO = {"C": (48, 52, 55, 60, 64), "G7": (43, 47, 50, 55, 59, 65), "Am": (45, 52, 57, 60, 64), "F": (41, 48, 53, 57, 60, 65), "Dm": (50, 57, 62, 65)}   # 실제 운지 음(낮은 줄 → 높은 줄)
PROG = ["C", "G7", "Am", "F"] * 4 + ["Dm", "G7"]
AUT = tuple(float(x) for x in a[a.index("--가을") + 1].split(",")) if "--가을" in a else None   # 가을로 바뀌는 구간(초) (사용자 2026-12-07 '가을 장면은 분위기 다르게'): 빠르기는 같게,
if AUT:                                                                #   그 뒤는 Am F C G7(쓸쓸한 단조로 시작) · 북·손뼉이 잦아들고 · 긁기는 부드럽게 · 가락은 길게 · 울림은 넓게
    PROG = ["C", "G7", "Am", "F"] * 3 + ["Am", "F", "C", "G7"] + ["Dm", "G7"]
def autumn(t):
    if not AUT: return 0.0
    x = min(1.0, max(0.0, (t - AUT[0]) / (AUT[1] - AUT[0]))); return x * x * (3 - 2 * x)
NB = len(PROG); END = NB * BAR; TOTAL = END + 4.0
gtr = np.zeros(int(SR * TOTAL) + SR); lead = np.zeros_like(gtr); drum = np.zeros_like(gtr)
def put(buf, t, s):
    i = max(0, int(t * SR)); k = min(len(s), len(buf) - i); buf[i:i + k] += s[:k]
_cache = {}
def pl(n, dur, amp, br, sus):
    key = (n, round(dur, 2), round(br, 2), round(sus, 2))
    if key not in _cache: _cache[key] = pluck(hz(n), dur, 1.0, br, sustain=sus)
    return _cache[key] * amp
def strum(t, ch, down, amp, dur):
    """줄을 차례로 긁음: 내림 = 낮은 줄→높은 줄(모든 줄), 올림 = 높은 줄 3~4개만 거꾸로"""
    v = VO[ch] if down else VO[ch][-4:][::-1]
    for j, n in enumerate(v):
        s = pl(n, dur, amp * (1.0 if down else 0.7) * (0.85 + 0.15 * rng.random()), 0.55 if down else 0.65, 0.5 if dur < 1 else 1.3)
        if dur < 1:   # 손바닥으로 살짝 눌러 짧게 끊는 느낌(다음 긁기 전에 잦아듦)
            m = int(SR * (dur + 0.06)); s = s.copy(); s[m:] = 0; s[max(0, m - 1500):m] *= np.linspace(1, 0, min(1500, m))
        put(gtr, t + j * 0.009, s)
ARG = a[a.index("--아르구간") + 1] if "--아르구간" in a else "12,15"     # 이 구간(초)은 손가락으로 한 줄씩 뜯음 (사용자 2026-12-07 '12~15초 사이에는 아르페지오 주법'), 없음 = 모두 스트로크
ARSEG = None if ARG == "없음" else tuple(float(x) for x in ARG.split(","))
ARP_NOTE = 4.0                                                         # 1초에 4음 = 8분음표, 기타샷 --아르구간 의 손가락 차례(엄지-검지-중지-약지-중지-검지)와 같음
PAT = [(1, 1.0), (0, 0.0), (1, 0.8), (0, 0.65), (0, 0.0), (0, 0.65), (1, 0.85), (0, 0.6)]   # 8분음표 8칸: (내림?, 세기) — 'D . D U . U D U'
LOG = []
for b, ch in enumerate(PROG):
    t0 = b * BAR; LOG.append({"시작초": round(t0, 3), "코드": ch, "구간": "가" if b < 8 else "나" if b < 16 else "다"})
    for k, (dn, amp) in enumerate(PAT):
        if amp == 0: continue
        if ARSEG and ARSEG[0] <= t0 + k * BEAT / 2 < ARSEG[1]: continue
        tk = t0 + k * BEAT / 2; au = autumn(tk)
        strum(tk + rng.normal(0, 0.004), ch, dn == 1, amp * (0.75 if b < 2 else 1.0) * (0.8 if 8 <= b < 16 else 1.0) * (1 - 0.3 * au) * (1 - 0.35 * au * (dn != 1)), BEAT / 2 * (0.9 + 0.5 * au))
if ARSEG:   # 아르페지오: j 번째 음 = j/4 초, 엄지 → 베이스 줄, 검지 3번 · 중지 2번 · 약지 1번 줄 (줄 번호 kk: 0 = 1번 줄)
    SEQ = ("Thumb", "Index", "Middle", "Ring", "Middle", "Index"); FS = {"Index": 2, "Middle": 1, "Ring": 0}
    BASS = {"Am": 4, "C": 4, "Dm": 3, "G7": 5, "F": 5}
    for j in range(int(round(ARSEG[0] * ARP_NOTE)), int(round(ARSEG[1] * ARP_NOTE))):
        tj = j / ARP_NOTE; ch = PROG[min(NB - 1, int(tj // BAR))]; v = VO[ch]
        f = SEQ[j % len(SEQ)]; kk = BASS[ch] if f == "Thumb" else FS[f]
        n = v[len(v) - 1 - kk] if kk < len(v) else v[0]
        put(gtr, tj + rng.normal(0, 0.003), pl(n, 1.6, (1.05 if f == "Thumb" else 0.85) * (0.9 + 0.1 * rng.random()), 0.5, 1.3))
strum(END, "C", True, 1.1, 3.5)    # 마지막 C 를 한 번 크게, 길게
LOG.append({"시작초": round(END, 3), "코드": "C", "구간": "끝"})
# 가락(나 구간): 8분음표 단위 (마디 안 박자, 음, 길이(8분 칸))
MEL = [[(0, 76, 2), (2, 79, 2), (4, 79, 1), (5, 77, 1), (6, 76, 2)],          # C
       [(0, 74, 3), (3, 71, 1), (4, 74, 2), (6, 77, 2)],                       # G7
       [(0, 76, 2), (2, 72, 1), (3, 76, 1), (4, 81, 3), (7, 79, 1)],           # Am
       [(0, 77, 2), (2, 76, 1), (3, 74, 1), (4, 72, 4)],                       # F
       [(0, 76, 1), (1, 79, 1), (2, 84, 2), (4, 83, 1), (5, 81, 1), (6, 79, 2)],
       [(0, 77, 2), (2, 74, 2), (4, 79, 2), (6, 77, 2)],
       [(0, 76, 2), (2, 81, 1), (3, 79, 1), (4, 76, 2), (6, 72, 2)],
       [(0, 77, 1), (1, 76, 1), (2, 74, 2), (4, 79, 4)]]
if AUT:   # 가을 가락 (13~16마디, Am F C G7): 길게 끌며 내려앉음
    MEL[4:8] = [[(0, 76, 4), (4, 72, 4)], [(0, 77, 3), (3, 76, 1), (4, 72, 4)], [(0, 76, 2), (2, 79, 2), (4, 76, 4)], [(0, 74, 4), (4, 71, 2), (6, 74, 2)]]
MSH = int(a[a.index("--가락높이") + 1]) if "--가락높이" in a else -12   # 가락 높이(반음) (사용자 2026-12-07 '고음이 너무 높음': B4~C6 → 한 옥타브 내려 B3~C5), 0 = 예전 높이
for i, bar in enumerate(MEL):
    t0 = (8 + i) * BAR
    for pos, n, ln in bar:
        put(lead, t0 + pos * BEAT / 2 + rng.normal(0, 0.003), pl(n + MSH, ln * BEAT / 2, 0.55 * (1.25 if MSH < 0 else 1.0), 0.6, 0.9))
# 박자: 킥(1·3박), 손뼉(2·4박), 셰이커(8분), 마지막 마디 끝에 북 몰아치기
def kick():
    t = np.arange(int(0.35 * SR)) / SR; f = 50 + 90 * np.exp(-t * 30); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)
def clap():
    n = int(0.25 * SR); t = np.arange(n) / SR; x = rng.normal(0, 1, n); bb, aa = butter(2, [900 / (SR / 2), 3500 / (SR / 2)], "band"); x = lfilter(bb, aa, x)
    env = np.exp(-t * 22);
    for d in (0.0, 0.011, 0.022): env += 0.6 * (t >= d) * np.exp(-np.clip(t - d, 0, None) * 120)
    return x * env * 0.5
def shaker():
    n = int(0.08 * SR); t = np.arange(n) / SR; x = rng.normal(0, 1, n); bb, aa = butter(2, 6000 / (SR / 2), "high"); return lfilter(bb, aa, x) * np.exp(-t * 60) * 0.18
K, C_ = kick(), clap()
for b in range(NB):
    t0 = b * BAR
    if b < 1: continue                            # 첫 마디는 기타만으로 시작
    for bt in range(4):
        tt = t0 + bt * BEAT
        if bt in (0, 2): put(drum, tt, K * 0.9)
        if bt in (1, 3): put(drum, tt, C_ * (0.8 if b < 8 else 1.0))
        for h in range(2): put(drum, tt + h * BEAT / 2, shaker() * (1.0 if h else 0.6))
    if b == NB - 1:                               # 끝으로 가는 몰아치기(16분 손뼉)
        for h in range(4): put(drum, t0 + 3 * BEAT + h * BEAT / 4, C_ * (0.5 + 0.15 * h))
put(drum, END, K * 1.1); put(drum, END, C_ * 1.0)
# 소리 다듬기: 기타 = 깨끗한 전자기타(낮은 웅웅·높은 쇳소리 살짝 깎음) + 코러스, 가락 = 짧은 메아리
def tone(x, lo=90, hi=5000, drive=1.0):
    bh, ah = butter(2, lo / (SR / 2), "high"); bl, al = butter(2, hi / (SR / 2), "low"); y = lfilter(bl, al, lfilter(bh, ah, x)); y = y / (np.abs(y).max() + 1e-9)
    return np.tanh(drive * y) / np.tanh(drive)
def chorus(x, ph):
    t = np.arange(len(x)) / SR; d = (0.006 + 0.0015 * np.sin(2 * np.pi * 0.9 * t + ph)) * SR
    idx = np.arange(len(x)) - d; i0 = np.clip(np.floor(idx).astype(int), 0, len(x) - 1); fr = idx - np.floor(idx)
    return x + (0.15 if ACOUSTIC else 0.4) * (x[i0] * (1 - fr) + x[np.clip(i0 + 1, 0, len(x) - 1)] * fr)
ACOUSTIC = (a[a.index("--기타") + 1] if "--기타" in a else "통") == "통"   # 통기타 기본 (사용자 2026-12-07 '기타는 통기타'), --기타 전자 = 예전 전자기타 소리
if ACOUSTIC:   # 통기타: 몸통 울림을 입히고 일그러짐 없이
    body = _G["guitar_body"]
    def tone(x, lo=70, hi=9000, drive=0.0):
        y = body(x); bh, ah = butter(2, lo / (SR / 2), "high"); y = lfilter(bh, ah, y); return y / (np.abs(y).max() + 1e-9)
g = tone(gtr, 90, 5000, 1.2); ld = tone(lead, 110 if MSH < 0 else 150, 6000, 1.6)
ldL, ldR = ld.copy(), ld.copy(); dk = int(0.25 * SR); ldR[dk:] += 0.3 * ld[:-dk]; dk2 = int(0.5 * SR); ldL[dk2:] += 0.18 * ld[:-dk2]
dr = drum / (np.abs(drum).max() + 1e-9)
TT = np.arange(len(dr)) / SR; AU = np.array([autumn(x) for x in TT[::441]]); AU = np.interp(TT, TT[::441], AU)
dr = dr * (1 - 0.85 * AU)                                               # 가을: 북·손뼉이 잦아듦
L = 0.62 * chorus(g, 0.0) + 0.42 * ldL + 0.55 * dr
R = 0.62 * chorus(g, np.pi) + 0.42 * ldR + 0.55 * dr
def room(x, sp):
    y = np.zeros_like(x)
    for dms, fb in ((23.1, 0.72), (27.7, 0.71), (31.3, 0.70), (35.9, 0.69)):
        D = int((dms + sp) * SR / 1000); aa = np.zeros(D + 1); aa[0] = 1; aa[D] = -fb; y += lfilter([1.0], aa, x)
    bl2, al2 = butter(1, 5000 / (SR / 2), "low"); return lfilter(bl2, al2, y) / 4
L = L + (0.12 + 0.18 * AU[:len(L)]) * room(L, 0.0); R = R + (0.12 + 0.18 * AU[:len(R)]) * room(R, 1.1)   # 가을: 울림이 넓어짐
n = int(SR * TOTAL); st = np.stack([L[:n], R[:n]], 1); st = st / np.abs(st).max() * 0.89
f = int(2.0 * SR); st[-f:] *= np.linspace(1, 0, f)[:, None]
sf.write(out, st, SR)
json.dump({"곡": "꽃밭 소풍", "박자": "4/4", "빠르기": BPM, "박초": BEAT, "길이초": round(TOTAL, 1), "긁기_초당왕복": 2.0, "아르페지오_초당": ARP_NOTE, "아르구간": list(ARSEG) if ARSEG else None, "가을": list(AUT) if AUT else None, "연주끝초": END + 0.5, "코드": LOG},
          open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("길이", round(TOTAL, 1), "초 →", out)
