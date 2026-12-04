"""배경 타임랩스 — 뒤쪽만 밤과 낮이 빠르게 바뀜 (사용자 2026-12-04 '뒤쪽은 밤과 낮이 타임슬립하듯 빠르게 전환되고, 앞쪽은 그대로 연주자도 정상 시간으로')
  ※ 기본은 블렌더 무대 안 3D(사진무대.py --건물전환 · 실사3D/건물전환무대.py, 사용자 결정 2026-12-04) — 이 2D 도구는 카메라 고정 시험용
저녁(푸른 시간) 사진 한 장으로 하루를 빠르게 돌림: 저녁 → 밤 → 새벽 → 낮 → 저녁 …
  · 하늘: 사진에서 하늘 자리를 찾아(파랗고 밝은 위쪽) 시간마다 다른 하늘 색(밤 남색·새벽 분홍·낮 하늘색)으로, 구름이 빠르게 흘러감(낮엔 희게, 밤엔 어둡게), 밤엔 별
  · 건물: 시간마다 밝기·색 온도(밤 푸르고 어둡게, 낮 밝고 따뜻하게), 낮엔 햇빛 그림자 띠가 벽을 가로질러 지나감
  · 불빛(가로등·전구 줄·창문): 밝고 따뜻한 화소를 찾아 — 저녁에 하나씩 켜지고(덩이마다 때가 다름) 새벽에 꺼짐, 밤엔 번짐(빛 퍼짐)
  · 연주자는 이 위에 따로 정상 시간·같은 조명으로 찍어 얹음 (이 도구는 배경만)
사용: python 실사3D/타임랩스배경.py <사진> <결과폴더> [--하늘x 0.1,0.45 (하늘 덩이 가운데가 이 가로 범위 안일 때만)] [--초 8] [--하루초 2.6] [--폭 1280] [--시작 저녁] [--mp4 결과.mp4]
  --하루초: 하루가 도는 시간(초, 작을수록 빠름) · 결과폴더에 t0000.png …
"""
import sys, os, subprocess
import numpy as np, cv2

a = sys.argv[1:]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
P = cv2.imread(a[0]); out = a[1]; os.makedirs(out, exist_ok=True)
WD = int(opt("--폭", "1280")); HT = int(round(P.shape[0] * WD / P.shape[1])) // 2 * 2
P = cv2.resize(P, (WD, HT), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255.0
h, w = HT, WD; FPS = int(opt("--초당", "24")); SEC = float(opt("--초", "8")); DAY = float(opt("--하루초", "2.6"))
rng = np.random.default_rng(5)
def ease(u): u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
Bc, Gc, Rc = P[..., 0], P[..., 1], P[..., 2]; lum = 0.11 * Bc + 0.59 * Gc + 0.3 * Rc

# 하늘: 파랗고(B>R) 매끈하고 위쪽에 이어진 곳
X0, X1 = (float(v) for v in opt("--하늘x", "0,1").split(","))
sk = ((Bc - Rc > 0.10) & (Bc > Gc) & (lum > 0.25) & (yy < h * 0.55)).astype(np.uint8)
tex = cv2.GaussianBlur(np.abs(cv2.Laplacian(lum, cv2.CV_32F)), (0, 0), 2); sk &= (tex < 0.03).astype(np.uint8)
n_, lab = cv2.connectedComponents(sk); keep = np.zeros_like(sk)
for i in range(1, n_):
    m_ = lab == i
    if m_.sum() > h * w * 0.002 and yy[m_].min() < h * 0.08 and X0 <= xx[m_].mean() / w <= X1: keep[m_] = 1   # 화면 위 끝에 닿은 큰 덩이, --하늘x 범위 안만 하늘 (푸른빛 도는 벽을 하늘로 잘못 봤음)
SKY = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 1.5)
# 불빛: 밝고 따뜻한 화소 (전구·가로등·창 안)
LIT = np.clip((lum - 0.55) / 0.25, 0, 1) * np.clip((Rc - Bc + 0.05) / 0.2, 0, 1) * (1 - SKY)
LIT = cv2.GaussianBlur(LIT, (0, 0), 0.8)
n2, lab2 = cv2.connectedComponents((LIT > 0.15).astype(np.uint8)); on_t = rng.random(n2).astype(np.float32); ONT = on_t[lab2]   # 불빛 덩이마다 켜지는 때
ONT = cv2.GaussianBlur(ONT, (0, 0), 3)
GLOWSRC = P * LIT[..., None]
# 바탕(불빛 뺀 건물): 불빛 자리를 주변 색으로 메움 → 낮·꺼진 불빛
base = cv2.inpaint((P * 255).astype(np.uint8), ((LIT > 0.2) * 255).astype(np.uint8), 4, cv2.INPAINT_TELEA).astype(np.float32) / 255
# 하늘 잡음(구름)·별
def field(scale, big=3.0):
    gh, gw = max(2, int(h * big / scale)), max(2, int(w * big / scale))
    return cv2.resize(rng.random((gh, gw)).astype(np.float32), (int(w * big), int(h)), interpolation=cv2.INTER_CUBIC)[:h]
CL = [(field(s), g) for s, g in ((220, 0.55), (90, 0.3), (35, 0.15))]
STAR = (rng.random((h, w)) > 0.9985).astype(np.float32); STAR = cv2.GaussianBlur(STAR, (0, 0), 0.7) * 4
# 하루 시각 표 (0=저녁 푸른 시간, .25=밤, .5=새벽, .75=낮) — 하늘 위·아래 색(BGR), 건물 밝기, 색(BGR 곱), 불빛, 구름 밝기
KEY = [(0.00, (0.62, 0.40, 0.25), (0.75, 0.62, 0.55), 1.00, (1.00, 1.00, 1.00), 1.0, 0.55),
       (0.22, (0.16, 0.06, 0.02), (0.30, 0.16, 0.08), 0.32, (1.15, 0.95, 0.80), 1.0, 0.18),
       (0.40, (0.20, 0.08, 0.03), (0.38, 0.20, 0.10), 0.36, (1.10, 0.95, 0.85), 1.0, 0.20),
       (0.52, (0.70, 0.50, 0.45), (0.65, 0.65, 0.95), 0.80, (0.95, 0.95, 1.05), 0.3, 0.75),
       (0.62, (0.98, 0.80, 0.55), (0.95, 0.88, 0.80), 1.45, (0.88, 0.97, 1.08), 0.0, 1.00),
       (0.85, (0.95, 0.75, 0.45), (0.95, 0.88, 0.78), 1.45, (0.90, 0.98, 1.08), 0.0, 1.00),
       (1.00, (0.62, 0.40, 0.25), (0.75, 0.62, 0.55), 1.00, (1.00, 1.00, 1.00), 1.0, 0.55)]
def at(ph):
    ph %= 1.0
    for i in range(len(KEY) - 1):
        k0, k1 = KEY[i], KEY[i + 1]
        if k0[0] <= ph <= k1[0]:
            u = float(ease((ph - k0[0]) / (k1[0] - k0[0])))
            return [np.array(k0[j]) * (1 - u) + np.array(k1[j]) * u if isinstance(k0[j], tuple) else k0[j] * (1 - u) + k1[j] * u for j in range(1, 7)]
ph0 = {"저녁": 0.0, "밤": 0.25, "새벽": 0.5, "낮": 0.7}[opt("--시작", "저녁")]
NF = int(round(SEC * FPS)); vgrad = np.clip(yy / (h * 0.55), 0, 1)[..., None]
for k in range(NF):
    t = k / FPS; ph = ph0 + t / DAY
    top, bot, br, tint, lit, cb = at(ph)
    # 건물: 밝기·색 + 낮엔 햇빛 그림자 띠가 왼쪽→오른쪽으로 지나감
    day = float(np.clip((br - 1.0) / 0.45, 0, 1))
    sweep = ((ph % 1.0) - 0.55) / 0.35; band = 1 - 0.35 * day * np.exp(-((xx / w - (1.2 - 1.4 * sweep)) / 0.25) ** 2)
    bld = base * br * np.array(tint, np.float32) * band[..., None]
    bld = np.clip(bld, 0, 1) ** (1.0 / (1 + 0.15 * day))
    # 불빛: 덩이마다 켜지는 때가 달라 하나씩 (lit 값이 그 덩이의 문턱을 넘으면 켜짐)
    onm = np.clip((lit - ONT * 0.8) / 0.12, 0, 1)[..., None]
    bld = bld * (1 - LIT[..., None] * onm) + P * LIT[..., None] * onm * (1.0 + 0.3 * (1 - br))
    glow = cv2.GaussianBlur(GLOWSRC * onm, (0, 0), 9) * (0.9 * (1.4 - min(br, 1.4)))
    bld = bld + glow
    # 하늘: 위·아래 색 + 빠르게 흘러가는 구름 + 밤 별
    sky = np.array(top, np.float32) * (1 - vgrad) + np.array(bot, np.float32) * vgrad
    cl = np.zeros((h, w), np.float32)
    for (f_, g_), sp in zip(CL, (1.0, 1.6, 2.4)):
        dx = int(t * 90 * sp) % (f_.shape[1] - w); cl += f_[:, dx:dx + w] * g_
    cl = np.clip((cl - 0.5) / 0.18, 0, 1)[..., None]
    sky = sky * (1 - cl * 0.8) + (np.array(bot, np.float32) * 0.5 + 0.5 * cb) * cl * 0.8
    sky = sky + (STAR * (1 - day) * max(0.0, 1 - br / 0.5))[..., None] * (1 - cl)
    fr = bld * (1 - SKY[..., None]) + sky * SKY[..., None]
    cv2.imwrite(os.path.join(out, f"t{k:04d}.png"), np.clip(fr * 255, 0, 255).astype(np.uint8))
print("장면", NF)
cv2.imwrite(os.path.join(out, "_하늘가림.png"), (SKY * 255).astype(np.uint8)); cv2.imwrite(os.path.join(out, "_불빛가림.png"), (LIT * 255).astype(np.uint8))
if "--mp4" in a:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(out, "t%04d.png"), "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "18", opt("--mp4", "")], check=True)
    print("영상", opt("--mp4", ""))
