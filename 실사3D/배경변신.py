"""배경 변신 장면 전환 (사용자 2026-12-04 '뒷배경의 건물들이 조금씩 형태가 변해서 다른 건물로 변하는 장면 전환 기능')
  ※ 기본은 블렌더 무대 안 3D(사진무대.py --건물전환 · 실사3D/건물전환무대.py, 사용자 결정 2026-12-04) — 이 2D 도구는 카메라 고정 시험용
두 배경 사진 A → B 를 잇는 두 방식:
  --방식 안개 (기본, 사용자 2026-12-04 '기존 건물 1개씩 안개처럼 사라지고, 사라진 자리에 새로운 건물이 나타나는 효과'):
      화면을 건물 덩어리(세로 띠, 경계는 구불구불)로 나눠 한 덩어리씩 차례로 — 안개가 피어올라 옛 건물을 덮고(안개 속에서 조각조각 흩어짐)
      → 안개 속에서 새 건물이 조각조각 드러나며 → 안개가 걷힘. 안개는 여러 겹 잡음(fbm)이 천천히 흘러가고, 색은 주변 불빛을 머금은 회청색
      --덩어리 5 : 건물 덩어리 수 · --순서 "0,1,2,3,4" : 사라지는 차례(왼쪽 0) · --덩어리초 2.2 : 한 덩어리가 바뀌는 시간 · --간격초 1.0 : 다음 덩어리가 시작하는 간격
  --방식 모핑: 광학 흐름(OpenCV DIS, Apache 2.0)으로 A 의 모양이 B 로 흘러가듯 바뀜
사용: python 실사3D/배경변신.py <A.png> <B.png> <결과폴더> [--방식 안개|모핑] [--폭 1280] [--mp4 결과.mp4] [--초당 24]
  결과폴더에 m0000.png … (A 그대로 → B 그대로). --mp4 를 주면 앞뒤 1초씩 멈춘 화면을 붙인 확인용 영상도 만듦
"""
import sys, os, subprocess
import numpy as np, cv2

a = sys.argv[1:]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
A = cv2.imread(a[0]); B = cv2.imread(a[1]); out = a[2]; os.makedirs(out, exist_ok=True)
WD = int(opt("--폭", "0")) or A.shape[1]; HT = int(round(A.shape[0] * WD / A.shape[1]))
A = cv2.resize(A, (WD, HT), interpolation=cv2.INTER_AREA).astype(np.float32)
B = cv2.resize(B, (WD, HT), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)          # 비율이 조금 달라도 화면 전체에 맞춤
FPS = int(opt("--초당", "24")); MODE = opt("--방식", "안개"); h, w = HT, WD
rng = np.random.default_rng(int(opt("--씨앗", "7")))
def ease(u): u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)
def save(k, fr): cv2.imwrite(os.path.join(out, f"m{k:04d}.png"), np.clip(fr, 0, 255).astype(np.uint8))

if MODE == "안개":
    def field(scale, big=1.6):                                              # 부드러운 잡음 판 (화면보다 크게 만들어 흘려 씀)
        gh, gw = max(2, int(h * big / scale)), max(2, int(w * big / scale))
        return cv2.resize(rng.random((gh, gw)).astype(np.float32), (int(w * big), int(h * big)), interpolation=cv2.INTER_CUBIC)
    OCT = [(field(s), s, g) for s, g in ((260, 0.5), (120, 0.28), (55, 0.15), (24, 0.07))]
    def fbm(t, sp=1.0):                                                     # t 초에 흘러간 안개 결 (0~1 근처)
        acc = np.zeros((h, w), np.float32)
        for f_, s_, g_ in OCT:
            dx = int((t * 38 * sp * (300 / s_) ** 0.3) % (f_.shape[1] - w)); dy = int((t * 9 * sp) % (f_.shape[0] - h))
            acc += f_[dy:dy + h, dx:dx + w] * g_
        return (acc - 0.5) / 0.6 + 0.5
    NB = int(opt("--덩어리", "5")); ORD = [int(x) for x in opt("--순서", ",".join(map(str, range(NB)))).split(",")]
    DUR = float(opt("--덩어리초", "2.2")); GAP = float(opt("--간격초", "1.0"))
    # 덩어리 = 세로 띠, 경계가 위아래로 구불구불 (건물 윤곽처럼) — 이웃 띠와 부드럽게 겹침
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); wob = cv2.resize(rng.random((8, 3)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    xn = xx / w + 0.05 * (wob - 0.5)
    edges = np.linspace(0, 1, NB + 1); soft = 0.03
    masks = [ease((xn - edges[k] + soft) / (2 * soft)) * (1 - ease((xn - edges[k + 1] + soft) / (2 * soft))) if 0 < k < NB - 1 else
             ((1 - ease((xn - edges[1] + soft) / (2 * soft))) if k == 0 else ease((xn - edges[k] + soft) / (2 * soft))) for k in range(NB)]
    tot = sum(masks); masks = [m_ / tot for m_ in masks]
    T_ALL = GAP * (NB - 1) + DUR; NF = int(round(T_ALL * FPS)) + 1
    grain = field(18, 1.0)[:h, :w]                                         # 흩어지는 조각 결 (고정)
    for k in range(NF):
        t = k / FPS; fz = fbm(t); sw = np.zeros((h, w), np.float32); fa = np.zeros((h, w), np.float32)
        for slot, b in enumerate(ORD):
            u = (t - slot * GAP) / DUR                                        # 이 덩어리의 진행 0→1
            if u <= 0: continue
            dens = np.sin(np.pi * np.clip(u, 0, 1)) ** 0.8                     # 안개 짙기: 피어올라 가운데서 가장 짙고 걷힘
            th = ease((u - 0.38) / 0.24)                                      # 가운데쯤(안개가 가장 짙을 때) 옛 건물 → 새 건물이 조각조각
            sw += masks[b] * ease((th - (0.65 * grain + 0.35 * fz) + 0.5) / 0.18) if 0 < th < 1 else masks[b] * th
            fa += masks[b] * np.clip(dens * (0.55 + 0.9 * (fz - 0.5) + 0.45), 0, 1) * (u < 1)
        fa = np.clip(fa, 0, 0.96)[..., None]; sw = np.clip(sw, 0, 1)[..., None]
        base = A * (1 - sw) + B * sw
        glow = cv2.GaussianBlur(base, (0, 0), 35)                             # 안개는 주변 불빛을 머금음 (밤 장면: 회청색 + 불빛 색)
        fogc = 0.55 * np.clip(glow * 1.7, 0, 255) + 0.45 * np.array([150, 140, 128], np.float32) * (0.75 + 0.5 * fz[..., None])
        save(k, base * (1 - fa) + fogc * fa)
elif MODE == "붕괴":
    # 사용자 2026-12-04 '기존 건물은 부서지듯 흘러내리고, 새로운 건물이 솟아나는 전환': 덩어리마다
    #   ① 옛 건물이 조각(울퉁불퉁한 벽돌 덩이)마다 조금씩 다른 때에 떨어지기 시작해 중력처럼 빨라지며 아래로 쏟아져 내림 (아래쪽 조각부터 먼저 무너짐)
    #   ② 바닥에서 먼지가 피어오름 ③ 빈자리에 새 건물이 땅에서 밀려 올라오듯 솟아남(끝에 살짝 넘쳤다 자리 잡음) ④ 먼지가 가라앉음
    NB = int(opt("--덩어리", "5")); ORD = [int(x) for x in opt("--순서", ",".join(map(str, range(NB)))).split(",")]
    DUR = float(opt("--덩어리초", "2.6")); GAP = float(opt("--간격초", "1.2"))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    wob = cv2.resize(rng.random((8, 3)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC); xn = xx / w + 0.04 * (wob - 0.5)
    edges = np.linspace(0, 1, NB + 1); bid = np.clip(np.searchsorted(edges[1:-1], xn), 0, NB - 1)   # 화소마다 어느 덩어리인지 (경계 구불구불)
    # 조각: 작은 격자 칸을 잡음으로 흔들어 울퉁불퉁한 덩이로, 덩이마다 무너지는 때가 다름
    CS = max(10, w // 70); jit = cv2.resize(rng.random((h // CS + 2, w // CS + 2)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    cx = ((xx + 14 * (jit - 0.5)) // CS).astype(np.int32); cy = ((yy + 14 * (jit - 0.5)) // CS).astype(np.int32)
    cell = rng.random((h // CS + 4, w // CS + 4)).astype(np.float32); cr = cell[np.clip(cy + 1, 0, cell.shape[0] - 1), np.clip(cx + 1, 0, cell.shape[1] - 1)]
    start = 0.05 + 0.25 * (1 - yy / h) * 0.6 + 0.22 * cr                     # 아래 조각이 먼저, 덩이마다 흩어져서
    def field(scale, big=1.6):
        gh, gw = max(2, int(h * big / scale)), max(2, int(w * big / scale))
        return cv2.resize(rng.random((gh, gw)).astype(np.float32), (int(w * big), int(h * big)), interpolation=cv2.INTER_CUBIC)
    OCT = [(field(s), s, g) for s, g in ((200, 0.5), (90, 0.3), (40, 0.15), (18, 0.07))]
    def fbm(t):
        acc = np.zeros((h, w), np.float32)
        for f_, s_, g_ in OCT:
            dx = int((t * 25 * (200 / s_) ** 0.3) % (f_.shape[1] - w)); dy = int((t * 30) % (f_.shape[0] - h)); acc += f_[f_.shape[0] - h - dy:f_.shape[0] - dy, dx:dx + w] * g_
        return (acc - 0.5) / 0.6 + 0.5
    sky = cv2.GaussianBlur((A[: h // 6].mean(axis=(0, 1)) * 0.5 + B[: h // 6].mean(axis=(0, 1)) * 0.5), (1, 1), 0).reshape(1, 1, 3)
    behind = np.broadcast_to(sky, (h, w, 3)) * (1 - 0.5 * yy[..., None] / h)   # 무너진 뒤 잠깐 보이는 하늘(위는 하늘색, 아래로 갈수록 어둡게)
    DUSTC = np.array([118, 128, 138], np.float32)                           # 먼지 색 (BGR, 흙먼지 회갈색)
    T_ALL = GAP * (NB - 1) + DUR; NF = int(round(T_ALL * FPS)) + 1
    for k in range(NF):
        t = k / FPS; fz = fbm(t); U = np.full((h, w), -1.0, np.float32)
        for slot, b in enumerate(ORD): U[bid == b] = (t - slot * GAP) / DUR    # 화소마다 그 덩어리의 진행
        # ① 옛 건물 무너짐: 조각마다 start 뒤부터 중력처럼 아래로 (0.55 진행이면 다 떨어짐)
        fu = np.clip((U / 0.55 - start) / 0.5, 0, None); dy = fu * fu * h * 1.3
        sx = xx + 6 * (fz - 0.5) * np.minimum(fu, 1) * 4; syA = yy - dy
        fallA = cv2.remap(A, sx, syA, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        okA = ((syA >= 0) & (U < 0.75)).astype(np.float32) * np.where(U <= 0, 1.0, np.clip(1 - fu * 0.35, 0, 1))
        okA = np.where(U <= 0, 1.0, okA)
        # ③ 새 건물 솟아남: 0.45~0.95 진행에서 아래에서 위로 (끝에 2% 넘쳤다 자리 잡음)
        v = np.clip((U - 0.45) / 0.5, 0, 1); rise = (1 - ease(v)) * h * 0.9 - np.sin(np.pi * np.clip((v - 0.75) / 0.25, 0, 1)) * h * 0.012
        syB = yy + rise; riseB = cv2.remap(B, xx, syB, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        okB = ((syB < h) & (v > 0)).astype(np.float32); okB = np.where(U >= 1, 1.0, okB)
        fr = behind * 1.0; fr = fr * (1 - okB[..., None]) + riseB * okB[..., None]; fr = fr * (1 - okA[..., None]) + fallA * okA[..., None]
        # ② 먼지: 무너질 때 아래에서 피어올라 솟아날 때까지, 위로 갈수록 옅게
        dd = np.sin(np.pi * np.clip((U - 0.1) / 0.85, 0, 1)) ** 0.7
        hgt = np.clip((yy / h - (0.95 - 0.55 * dd)) / 0.35, 0, 1)            # 먼지가 올라온 높이
        da = np.clip(dd * hgt * (0.55 + 1.1 * (fz - 0.5)) * 1.25, 0, 0.92)
        da = cv2.GaussianBlur(da, (0, 0), 6)[..., None]
        fr = fr * (1 - da) + (DUSTC * (0.7 + 0.6 * fz[..., None]) * 0.5 + cv2.GaussianBlur(fr, (0, 0), 25) * 0.5) * da
        save(k, fr)
else:
    sc = 960.0 / w; ga = cv2.cvtColor(cv2.resize(A, None, fx=sc, fy=sc).astype(np.uint8), cv2.COLOR_BGR2GRAY); gb = cv2.cvtColor(cv2.resize(B, None, fx=sc, fy=sc).astype(np.uint8), cv2.COLOR_BGR2GRAY)
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    def flow(p, q): f = cv2.GaussianBlur(dis.calc(p, q, None), (0, 0), 6); return cv2.resize(f, (w, h)) / sc
    fab = flow(ga, gb); fba = flow(gb, ga); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    delay = 0.25 * (yy / h + 0.5 * xx / w) / 1.5; NF = int(opt("--장", "48"))
    for k in range(NF):
        t = ease(((k / (NF - 1)) - delay) / 0.45).astype(np.float32)
        wa = cv2.remap(A, xx - fba[..., 0] * t, yy - fba[..., 1] * t, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        wb = cv2.remap(B, xx - fab[..., 0] * (1 - t), yy - fab[..., 1] * (1 - t), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        m = ease((t - 0.2) / 0.6)[..., None]; save(k, wa * (1 - m) + wb * m)
print("장면", NF)
if "--mp4" in a:
    mp = opt("--mp4", "")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(out, "m%04d.png"),
                    "-vf", "tpad=start_mode=clone:start_duration=1:stop_mode=clone:stop_duration=1,scale=1280:-2", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "18", mp], check=True)
    print("영상", mp)
