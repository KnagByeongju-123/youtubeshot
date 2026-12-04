"""반딧불·빛의 밤 숲길 영상 배경음 — 주인공이 치는 기타(손가락 뜯기)가 중심인 몽환적인 곡 (직접 합성한 오리지널, 저작권 걱정 없음)
  사용자 2026-12-02 '여자아나운서4 환타지스러운 길을 걸으며 기타를 연주하는 씬' → '배경음악부터'
  · 75 BPM, A 단조/C 장조 — 화음 Am F C G7 | Am F E7 E7 | Am Am (한 마디에 하나, 10마디 = 32초)
  · 기타(카플러스-스트롱 나일론 줄): 8분음표 아르페지오, 엄지는 뿌리음 — 영상의 기타 손(코드 모양·뜯는 빠르기)과 맞도록 코드표 json 도 같이 씀
  · 첼레스타(오르골 같은 종소리): 3마디부터 높은 펜타토닉 가락, 반딧불처럼 반짝
  · 유리 풍경(윈드차임): 화음이 바뀔 때·가끔 흩어지듯 반짝 / 밤 숲 풀벌레 소리 아주 작게(--벌레 0 이면 없음)
  · 패드(길게 깔리는 화음)는 쓰지 않음 (CLAUDE.md 배경음 규칙)
  세 가지 곡 (사용자 2026-12-02 '음악 3개 정도 줘'): --곡 A·B·C
    A 몽환 (75 BPM, 4/4, Am F C G7 | Am F E7 E7 | Am, 오르골 가락)
    B 밝은 산책 (88 BPM, 4/4, C G7 Am F | C F G7 C | C, 부드러운 피리 가락) — 걷는 발걸음처럼 가볍게
    C 신비 왈츠 (66 BPM, 3/4, Am Dm E7 Am | F C E7 E7 | Am, 하프 같은 높은 줄 가락 + 풍경 많이)
    D 명상·축복송 (사용자 2026-12-02 '명상곡 축복송 느낌으로 기타곡만으로'): 60 BPM, C F C G7 | Am F G7 C, 기타만 —
      느린 아르페지오 + 기타로 치는 길고 단순한 가락 + 화음 바뀔 때 가끔 하모닉스(종소리 같은 기타 소리), 풍경·오르골·벌레 없음, 잔향 넉넉히
    애절한 기타곡 세 곡 (사용자 2026-12-02 '애절한 느낌으로 3곡'), 모두 기타만:
    E 트레몰로 발라드 (63 BPM, Am Dm G7 C F Dm E7 Am — 가락 음을 빠르게 거듭 튕겨 흐느끼듯, 클래식 기타 트레몰로)
    F 슬픈 왈츠 (58 BPM, 3/4, Dm A7 Dm D7 Gm C7 F A7 Dm)
    G 라멘토 (56 BPM, Am E7 Am A7 Dm Am E7 Am — 가락 음마다 반음 아래에서 미끄러져 올라 탄식하듯)
    H 파스텔 소풍 (사용자 2026-12-04 여자모델7 파스텔 무대 '연주곡을 만들고'): 120 BPM, C Am F G7 | C (5마디 = 10초, 마지막은 한 번 쓸어내림) —
      밝고 귀여운 C 장조, 기타 아르페지오 + 기타로 치는 통통 튀는 가락 — 순수 기타만(사용자 '연주곡은 순수 기타 연주만', 오르골·풍경·벌레 없음)
    I 빗방울 세레나데 (사용자 2026-12-04 비 오는 골목 카페 '다른 연주곡을 다른 배경에서'): 72 BPM, Am Dm G7 C | E7 Am (6마디 = 20초) —
      비 오는 밤 창가처럼 차분한 A 단조, 낮은 쪽에서 천천히 오르내리는 아르페지오 + 빗방울처럼 내려앉는 기타 가락, 순수 기타만
    J 빗속의 샹송 (사용자 2026-12-04 '연주곡 샹송도' → '틱틱 소리 삭제', '연주는 1분'): 108 BPM 3/4 왈츠, 36마디 = 1분 — A(D 단조 12마디) · B(F 장조 12마디) · A'(가락 한 옥타브 위 장식 + 끝맺음)
      파리 골목 카페의 샹송 느낌: 1박 낮은 뿌리음 + 2·3박 부드러운 분산 화음(짧게 긁는 '짝짝'은 틱틱 들려 뺌) 위에 D 단조 가락(C# 이끎음), 순수 기타만
사용: python 실사3D/숲길음악.py <결과.wav> [<코드표.json>] [--곡 A] [--박자 75] [--길이 32] [--음색 어쿠스틱|나일론 (I·J 기본 어쿠스틱)]
"""
import sys, wave, json
import numpy as np

a = sys.argv[1:]; out = a[0]; codef = a[1] if len(a) > 1 and not a[1].startswith("--") else None
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
SONG = a[a.index("--곡") + 1] if "--곡" in a else "A"
BPM = opt("--박자", {"A": 75, "B": 88, "C": 66, "D": 60, "E": 63, "F": 58, "G": 56, "H": 120, "I": 72, "J": 108}[SONG]); BEATS = 3 if SONG in ("C", "F", "J") else 4
SR = 44100; BT = 60.0 / BPM; BAR = BEATS * BT; NBAR = {"A": 10, "B": 12, "C": 12, "D": 9, "E": 9, "F": 10, "G": 9, "H": 5, "I": 6, "J": 36}[SONG]
GONLY = SONG in ("D", "E", "F", "G", "H", "I", "J"); DUR = opt("--길이", NBAR * BAR)   # 기타만인 곡(D~G): 풍경·오르골·벌레 없음, 울림 길게
N = int(SR * DUR); rng = np.random.default_rng(21)
L = np.zeros(N); R = np.zeros(N)

def add(sig, t0, gain=1.0, pan=0.0):
    i0 = int(t0 * SR); i1 = min(N, i0 + len(sig))
    if i1 <= i0 or i0 < 0: return
    gl, gr = gain * np.sqrt(0.5 * (1 - pan)), gain * np.sqrt(0.5 * (1 + pan))
    L[i0:i1] += sig[: i1 - i0] * gl; R[i0:i1] += sig[: i1 - i0] * gr

def lp(x, fc):
    k = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); acc = 0.0
    for i in range(len(x)): acc = (1 - k) * x[i] + k * acc; y[i] = acc
    return y
def hp(x, fc): return x - lp(x, fc)
def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)

TONE = a[a.index("--음색") + 1] if "--음색" in a else ("어쿠스틱" if SONG in ("I", "J") else "나일론")   # 사용자 2026-12-04 '어쿠스틱 기타음이 나을 듯' → I·J 는 쇠줄 어쿠스틱
def _ks(f, n, exc, damp):                                    # 카플러스-스트롱 줄 (P-1 칸씩 한꺼번에 계산 — 한 칸씩 돌면 1분 곡이 느림)
    P = max(2, int(round(SR / f))); y = np.zeros(n); y[:min(P, n)] = exc[:min(P, n)]; s_ = P
    while s_ < n:
        e_ = min(n, s_ + P - 1); y[s_:e_] = damp * (y[s_ - P:e_ - P] + y[s_ - P + 1:e_ - P + 1]); s_ = e_
    return y
def pluck(f, dur, vel=0.5, bright=0.4):                      # 기타 줄: 나일론(부드럽고 짧게) / 어쿠스틱(쇠줄: 밝은 피크 소리, 길게 울림, 나무 몸통 울림)
    n = int(dur * SR); P = max(2, int(round(SR / f))); t = np.arange(n) / SR
    if TONE == "어쿠스틱":
        exc = lp(rng.uniform(-1, 1, P), 3500 + 4500 * bright)
        y = _ks(f, n, exc, 0.4994 + 0.0003 * bright) + 0.5 * _ks(f * 1.0012, n, lp(rng.uniform(-1, 1, P), 3000 + 4000 * bright), 0.4993)   # 쇠줄 두 겹 살짝 어긋나 반짝임
        pick = lp(hp(rng.uniform(-1, 1, n), 1500), 5000) * np.exp(-t * 300) * 0.05    # 피크가 줄에 닿는 소리 — 아주 작게 (크면 틱틱 들림, 사용자 2026-12-04)
        body = 0.85 * y + 0.35 * hp(y, 1800) * np.exp(-t * 2.5) + 0.3 * lp(y, 220) + pick   # 높은 쇳소리는 천천히 사라지고, 낮은 나무 몸통 울림
        return body * np.minimum(1, t / 0.0015) * np.clip((dur - t) / 0.15, 0, 1) * vel * 0.8
    y = _ks(f, n, lp(rng.uniform(-1, 1, P), 1000 + 3000 * bright), 0.4986 + 0.001 * bright)
    body = lp(y, 2200) + 0.12 * hp(y, 2200) * np.exp(-t * 9)
    return body * np.clip((dur - t) / 0.15, 0, 1) * vel

def celesta(f, dur, vel=0.3):                                # 오르골·첼레스타: 맑은 종소리 배음, 빨리 사라지는 높은 배음
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for h, g, d in ((1, 1.0, 1.6), (2.0, 0.35, 3.0), (3.0, 0.12, 5.0), (4.2, 0.06, 7.0), (5.4, 0.03, 9.0)):
        s += g * np.sin(2 * np.pi * f * h * t) * np.exp(-t * d)
    att = np.minimum(1, t / 0.003); return s * att * np.clip((dur - t) / 0.2, 0, 1) * vel

def chime(f, dur=3.0, vel=0.15):                             # 유리 풍경: 맞지 않는 배음(종처럼 반짝)
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for h, g in ((1, 1.0), (2.76, 0.5), (5.4, 0.25), (8.9, 0.12)):
        s += g * np.sin(2 * np.pi * f * h * t + rng.uniform(0, 6)) * np.exp(-t * (1.2 + 0.5 * h))
    return s * np.minimum(1, t / 0.002) * vel

PROG = {"A": ["Am", "F", "C", "G7", "Am", "F", "E7", "E7", "Am", "Am"],
        "B": ["C", "G7", "Am", "F", "C", "F", "G7", "C", "Am", "F", "G7", "C"],
        "C": ["Am", "Dm", "E7", "Am", "F", "C", "E7", "E7", "Am", "Dm", "E7", "Am"],
        "D": ["C", "F", "C", "G7", "Am", "F", "G7", "C", "C"],
        "E": ["Am", "Dm", "G7", "C", "F", "Dm", "E7", "Am", "Am"],
        "F": ["Dm", "A7", "Dm", "D7", "Gm", "C7", "F", "A7", "Dm", "Dm"],
        "G": ["Am", "E7", "Am", "A7", "Dm", "Am", "E7", "Am", "Am"],
        "H": ["C", "Am", "F", "G7", "C"],
        "I": ["Am", "Dm", "G7", "C", "E7", "Am"],
        "J": ["Dm", "Gm", "A7", "Dm", "Dm", "Gm", "C7", "F", "Gm", "Dm", "A7", "Dm",
              "F", "C7", "F", "Dm", "Gm", "C7", "F", "A7", "Dm", "Gm", "A7", "Dm",
              "Dm", "Gm", "A7", "Dm", "Dm", "Gm", "C7", "F", "Gm", "Dm", "A7", "Dm"]}[SONG]
VOICE = {  # (뿌리음, 아르페지오 음들) 기타 보이싱
    "Am": (45, [52, 57, 60, 64, 69]), "F": (41, [48, 53, 57, 60, 65]), "C": (48, [52, 55, 60, 64, 67]),
    "G7": (43, [50, 55, 59, 62, 65]), "E7": (40, [52, 56, 59, 62, 64]), "Dm": (50, [53, 57, 62, 65, 69]),
    "A7": (45, [52, 55, 61, 64, 69]), "D7": (50, [54, 57, 60, 62, 66]), "Gm": (43, [50, 55, 58, 62, 67]), "C7": (48, [52, 55, 58, 60, 64])}
PAT = [0, 2, 1, 3, 4, 3, 2, 1] if BEATS == 4 else [0, 2, 3, 4, 3, 2]
if SONG == "D": PAT = [0, 2, 3, 4, 3, 2, 3, 1]                        # 위로 올라갔다 천천히 내려오는 물결
if SONG == "E": PAT = [0, 1, 2, 1, 0, 1, 2, 1]                        # 트레몰로 밑의 낮은 반주 (가락은 위에서 거듭 튕김)
if SONG == "G": PAT = [0, 3, 2, 1, 4, 2, 1, 2]                        # 내려앉는 물결
if SONG == "H": PAT = [0, 2, 3, 4, 1, 3, 2, 4]                        # 통통 튀는 물결
if SONG == "I": PAT = [0, 1, 2, 3, 2, 1, 3, 2]                        # 창에 흐르는 빗물처럼 낮게 오르내림
nbar = int(np.ceil(DUR / BAR)); codes = []
for bar in range(nbar):
    ch = PROG[min(bar, len(PROG) - 1)]; root, notes = VOICE[ch]; t0 = bar * BAR
    codes.append({"시작초": round(t0, 3), "코드": ch})
    last = bar == nbar - 1
    if last:                                                    # 마지막 마디: 천천히 한 번 쓸어내리고 울림
        for k, m in enumerate([root] + notes): add(pluck(mtof(m), 4.5, 0.32, 0.3), t0 + 0.07 * k, 0.9, pan=-0.3 + 0.6 * k / 5)
        continue
    if SONG == "J":                                               # 샹송 왈츠: 1박 낮은 뿌리음, 2·3박은 부드러운 분산 화음 (짧게 끊어 긁은 소리는 '틱틱' 들려 뺌, 사용자 2026-12-04)
        add(pluck(mtof(root), 2.4, 0.42, 0.2), t0 + rng.uniform(-0.008, 0.008), 0.85, pan=-0.15)
        for k, idx in enumerate([1, 2, 3, 4, 3]):
            add(pluck(mtof(notes[idx]), 2.0, 0.2 + 0.03 * (k in (1, 3)), 0.25), t0 + BT * (1 + 0.5 * k) * (1 if k < 4 else 0.94) + rng.uniform(-0.008, 0.008), 0.8, pan=-0.3 + 0.15 * idx)
        continue
    for k, idx in enumerate(PAT):
        tk = t0 + k * BT / 2 + rng.uniform(-0.01, 0.01)
        add(pluck(mtof(notes[idx]), 2.4, 0.27 + 0.05 * (k % 2 == 0), 0.35), tk, 0.9, pan=-0.35 + 0.7 * idx / 4)
    for b in ((0, 2) if BEATS == 4 else (0,)): add(pluck(mtof(root), 3.0, 0.42, 0.2), t0 + b * BT, 0.85, pan=-0.1)
def flute(f, dur, vel=0.25):                                 # 부드러운 피리: 사인 + 약한 2배음 + 숨소리, 느린 비브라토
    n = int(dur * SR); t = np.arange(n) / SR; vib = 1 + 0.004 * np.sin(2 * np.pi * 5.0 * t) * np.minimum(1, t / 0.4)
    ph = 2 * np.pi * f * np.cumsum(vib) / SR; s_ = np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.05 * np.sin(3 * ph)
    s_ += 0.06 * hp(lp(rng.standard_normal(n), 3000), 800)
    env = np.minimum(1, t / 0.07) * np.clip((dur - t) / 0.12, 0, 1); return s_ * env * vel
def harp(f, dur, vel=0.3): return pluck(f, dur, vel, 0.85)
# 가락 (3마디부터, A 단조/C 장조 펜타토닉)
MEL_A = [[(0, 76, 1), (1, 79, 0.5), (1.5, 81, 1.5), (3, 79, 1)], [(0, 77, 1.5), (1.5, 76, 0.5), (2, 72, 2)],
         [(0, 76, 1), (1, 81, 1), (2, 84, 1), (3, 83, 1)], [(0, 81, 2), (2, 79, 1), (3, 76, 1)],
         [(0, 76, 1), (1, 79, 0.5), (1.5, 81, 1.5), (3, 84, 1)], [(0, 83, 1.5), (1.5, 81, 0.5), (2, 80, 2)], [(0, 81, 3), (3, 76, 1)]]
MEL_B = [[(0, 72, 1), (1, 74, 1), (2, 76, 1.5), (3.5, 79, 0.5)], [(0, 79, 2), (2, 77, 1), (3, 74, 1)],
         [(0, 76, 1.5), (1.5, 72, 0.5), (2, 69, 2)], [(0, 72, 1), (1, 77, 1), (2, 76, 1), (3, 74, 1)],
         [(0, 72, 1), (1, 74, 1), (2, 76, 1.5), (3.5, 79, 0.5)], [(0, 81, 1.5), (1.5, 79, 0.5), (2, 77, 2)],
         [(0, 79, 1), (1, 77, 1), (2, 74, 1), (3, 71, 1)], [(0, 72, 3)], [(0, 76, 1), (1, 79, 1), (2, 81, 2)], [(0, 77, 2), (2, 74, 2)]]
MEL_C = [[(0, 81, 1), (1, 84, 1), (2, 83, 1)], [(0, 81, 2), (2, 77, 1)], [(0, 80, 1.5), (1.5, 83, 1.5)], [(0, 81, 3)],
         [(0, 77, 1), (1, 81, 1), (2, 84, 1)], [(0, 83, 1), (1, 79, 2)], [(0, 80, 1), (1, 76, 1), (2, 80, 1)], [(0, 83, 3)], [(0, 81, 1), (1, 84, 1), (2, 88, 1)]]
MEL_D = [[(0, 72, 2), (2, 76, 2)], [(0, 77, 3), (3, 76, 1)], [(0, 79, 2), (2, 76, 1), (3, 74, 1)], [(0, 74, 4)],
         [(0, 76, 2), (2, 72, 2)], [(0, 77, 2), (2, 81, 2)], [(0, 79, 3), (3, 74, 1)]]
def gmel(f, dur, vel=0.4): return pluck(f, min(dur + 2.5, 6.0), vel, 0.6)           # 기타로 치는 가락: 조금 밝게, 길게 울림
MEL_E = [[(0, 76, 2), (2, 74, 1), (3, 72, 1)], [(0, 77, 3), (3, 76, 1)], [(0, 74, 2), (2, 71, 2)], [(0, 72, 4)],
         [(0, 77, 2), (2, 76, 1), (3, 74, 1)], [(0, 74, 2), (2, 72, 1), (3, 71, 1)], [(0, 71, 2), (2, 68, 2)], [(0, 69, 4)]]
MEL_F = [[(0, 74, 1), (1, 77, 1), (2, 76, 1)], [(0, 73, 2), (2, 76, 1)], [(0, 74, 1.5), (1.5, 72, 0.5), (2, 74, 1)], [(0, 78, 2), (2, 74, 1)],
         [(0, 79, 1), (1, 77, 1), (2, 74, 1)], [(0, 76, 2), (2, 72, 1)], [(0, 77, 1), (1, 76, 1), (2, 74, 1)], [(0, 73, 3)], [(0, 74, 3)]]
MEL_G = [[(0, 81, 2), (2, 79, 1), (3, 77, 1)], [(0, 76, 3), (3, 74, 1)], [(0, 72, 2), (2, 74, 1), (3, 76, 1)], [(0, 79, 2), (2, 73, 2)],
         [(0, 77, 2), (2, 76, 1), (3, 74, 1)], [(0, 72, 2), (2, 71, 1), (3, 69, 1)], [(0, 71, 2), (2, 68, 1), (3, 64, 1)], [(0, 69, 4)]]
MEL_H = [[(0, 76, 0.5), (0.5, 79, 0.5), (1, 84, 1), (2, 83, 0.5), (2.5, 81, 0.5), (3, 79, 1)],
         [(0, 81, 0.5), (0.5, 79, 0.5), (1, 76, 1), (2, 72, 1), (3, 76, 1)],
         [(0, 77, 0.5), (0.5, 81, 0.5), (1, 84, 1.5), (2.5, 81, 0.5), (3, 77, 1)],
         [(0, 79, 1), (1, 83, 0.5), (1.5, 86, 0.5), (2, 84, 1), (3, 83, 1)]]
MEL_I = [[(0, 76, 1.5), (1.5, 74, 0.5), (2, 72, 1), (3, 69, 1)],
         [(0, 77, 1.5), (1.5, 76, 0.5), (2, 74, 1), (3, 72, 1)],
         [(0, 71, 1), (1, 74, 1), (2, 77, 1.5), (3.5, 76, 0.5)],
         [(0, 76, 2), (2, 72, 1), (3, 79, 1)],
         [(0, 80, 1.5), (1.5, 77, 0.5), (2, 76, 1), (3, 74, 1)]]
MEL_J = [[(0, 69, 1), (1, 74, 1), (2, 77, 1)], [(0, 79, 2), (2, 77, 0.5), (2.5, 76, 0.5)], [(0, 76, 1), (1, 73, 1), (2, 69, 1)], [(0, 74, 2), (2, 76, 1)],
         [(0, 77, 1), (1, 76, 0.5), (1.5, 77, 0.5), (2, 81, 1)], [(0, 79, 1.5), (1.5, 77, 0.5), (2, 74, 1)], [(0, 76, 1), (1, 79, 1), (2, 82, 1)], [(0, 81, 2), (2, 77, 1)],
         [(0, 79, 1), (1, 82, 1), (2, 79, 1)], [(0, 77, 1), (1, 74, 1), (2, 77, 1)], [(0, 76, 1.5), (1.5, 73, 0.5), (2, 79, 1)]]
MEL_JB = [[(0, 72, 1), (1, 77, 1), (2, 81, 1)], [(0, 79, 2), (2, 76, 1)], [(0, 77, 1.5), (1.5, 76, 0.5), (2, 77, 1)], [(0, 74, 3)],
          [(0, 70, 1), (1, 74, 1), (2, 79, 1)], [(0, 76, 1), (1, 79, 1), (2, 82, 1)], [(0, 81, 2), (2, 77, 1)], [(0, 76, 1), (1, 73, 1), (2, 76, 1)],
          [(0, 77, 1.5), (1.5, 76, 0.5), (2, 74, 1)], [(0, 79, 1), (1, 77, 1), (2, 74, 1)], [(0, 73, 1.5), (1.5, 76, 0.5), (2, 79, 1)], [(0, 77, 2), (2, 76, 1)]]
MEL_J = MEL_J + [[(0, 74, 3)]] + MEL_JB + [[(b, m + (12 if m < 76 else 0), d) for b, m, d in bar_] for bar_ in MEL_J]   # A + 쉼 마디 + B + A'(낮은 음은 옥타브 위로)
def gslide(f, dur, vel=0.4):                                          # 반음 아래에서 미끄러져 오르는 가락 (손가락 슬라이드)
    s_ = pluck(f, min(dur + 2.5, 6.0), vel, 0.55); n = len(s_); t = np.arange(n) / SR
    ratio = 2 ** ((-1 + np.clip(t / 0.09, 0, 1)) / 12)                # 0.09초 동안 반음 위로
    src = np.cumsum(ratio); src = np.clip(src, 0, n - 1); return np.interp(src, np.arange(n), s_)
MEL, INST, MG = {"A": (MEL_A, celesta, 0.22), "B": (MEL_B, flute, 0.2), "C": (MEL_C, harp, 0.28), "D": (MEL_D, gmel, 0.42),
                 "E": (MEL_E, gmel, 0.2), "F": (MEL_F, gmel, 0.4), "G": (MEL_G, gslide, 0.42), "H": (MEL_H, gmel, 0.38), "I": (MEL_I, gmel, 0.4), "J": (MEL_J, gmel, 0.36)}[SONG]
MEL0 = {"D": 1, "E": 0, "F": 0, "G": 0, "H": 0, "I": 0, "J": 0}.get(SONG, 2)                 # 명상곡은 2마디부터, 애절한 곡은 처음부터 가락
for i, bar in enumerate(range(MEL0, min(nbar - 1, MEL0 + len(MEL)))):
    for b, m, d in MEL[i]:
        if SONG == "E":                                               # 트레몰로: 가락 음을 0.11초마다 거듭 튕김 (세기는 살짝씩 다르게, 음 끝으로 갈수록 여리게)
            nrep = max(1, int(d * BT / 0.11))
            for r in range(nrep):
                add(pluck(mtof(m), 0.7, MG * (0.85 + 0.25 * rng.random()) * (1 - 0.35 * r / nrep), 0.55), bar * BAR + b * BT + r * 0.11 + rng.uniform(-0.006, 0.006), 0.75, pan=0.2)
        else:
            add(INST(mtof(m), d * BT + (1.5 if INST is not flute else 0.05), MG), bar * BAR + b * BT + 0.01, 0.75, pan=0.25)
if SONG in ("H", "I", "J"):                                           # 끝 마디: 가락 마지막 음을 길게 (H 도, I 라, J 레)
    add(gmel(mtof({"H": 84, "I": 81, "J": 74}[SONG]), 3.0, 0.4), (nbar - 1) * BAR + 0.15, 0.75, pan=0.25)
def harmonic(f, dur=4.0, vel=0.12):                               # 기타 하모닉스: 거의 순음, 길게 맑게
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.08 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 0.9) * np.minimum(1, t / 0.004) * vel
if SONG == "D":
    for bar in (0, 2, 4, 7):
        r_ = VOICE[PROG[bar]][0]; add(harmonic(mtof(r_ + 24)), bar * BAR + 0.02, 0.9, pan=0.15); add(harmonic(mtof(r_ + 31), 4.0, 0.07), bar * BAR + 0.5, 0.8, pan=-0.2)
# 유리 풍경: 화음이 바뀔 때 하나 + 반딧불처럼 흩어진 반짝임 (명상곡 D 는 기타만이라 없음)
for bar in (range(nbar) if not GONLY else []):
    add(chime(mtof(88 + int(rng.choice([0, 3, 5, 7]))), 3.0, 0.08), bar * BAR + 0.02, 0.8, pan=float(rng.uniform(-0.7, 0.7)))
for k in range(int(DUR * (1.8 if SONG == "C" else 0.4 if SONG in ("B", "H") else 0.0 if GONLY else 0.9))):
    t_ = float(rng.uniform(1.0, DUR - 3)); add(chime(mtof(91 + int(rng.choice([0, 2, 4, 7, 9]))), 2.0, 0.03), t_, 0.7, pan=float(rng.uniform(-0.9, 0.9)))
# 밤 숲 풀벌레 (아주 작게): 짧은 쯔르르 소리가 드문드문
BUG = opt("--벌레", 0.0 if GONLY or SONG == "H" else 0.5)
if BUG > 0:
    for k in range(int(DUR * 1.2)):
        t_ = float(rng.uniform(0, DUR - 1)); f_ = float(rng.uniform(4200, 5200)); n_ = int(0.25 * SR); tt = np.arange(n_) / SR
        s_ = np.sin(2 * np.pi * f_ * tt) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 38 * tt))) * np.sin(np.pi * tt / 0.25) ** 2
        add(s_ * 0.006 * BUG, t_, 1.0, pan=float(rng.uniform(-1, 1)))
# 마무리: 살짝 둥글게, 짧은 잔향, 시작 0.3초·끝 2.5초 페이드
def reverb(x):
    y = x.copy()
    for d, g in (((0.031, 0.35), (0.047, 0.3), (0.071, 0.25), (0.113, 0.2), (0.167, 0.15)) + (((0.23, 0.14), (0.31, 0.1), (0.43, 0.07)) if GONLY else ())):   # 기타만인 곡은 울림 길게
        k = int(d * SR); y[k:] += g * x[:-k]
    return y
L, R = reverb(lp(L, 12000)), reverb(lp(R, 12000))
t = np.arange(N) / SR; fade = np.minimum(1, t / 0.3) * np.clip((DUR - t) / 2.5, 0, 1) ** 1.3
L *= fade; R *= fade
mx = max(np.abs(L).max(), np.abs(R).max()); L, R = np.tanh(L / mx * 1.1) / np.tanh(1.1) * 0.85, np.tanh(R / mx * 1.1) / np.tanh(1.1) * 0.85
st = (np.stack([L, R], 1) * 32767).astype(np.int16)
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
if codef:
    json.dump({"빠르기": BPM, "박초": BT, "길이초": round(DUR, 3), "아르페지오_초당": round(2 / BT, 2), "코드": codes}, open(codef, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"→ {out}  {DUR:.1f}초, {BPM:.0f} BPM, 화음 {' '.join(PROG[:nbar])}" + (f", 코드표 {codef}" if codef else ""))
