"""고래 섬 정원 — 그림 한 장을 8초 반복 영상으로 (사용자 2026-12-06 '이런 느낌의 영상' → '고래섬 정원으로 해줘')
   바깥 AI 영상 도구 없이 그림 조각을 직접 움직임(OpenCV·numpy):
   · 바다: 수평선 아래가 깊이에 따라 일렁임(가로로 흔들리는 물결) + 반짝이는 잔물결 빛
   · 고래·정원·할머니: 한 덩어리로 위아래 출렁임(4초 주기) + 아주 살짝 기울기, 그 아래 물에 동그란 물결이 퍼짐
   · 갈매기 두 마리: 조금씩 떠다니며 날갯짓(세로로 살짝 접혔다 펴짐)
   · 물뿌리개: 물방울이 떨어짐, 해: 은은하게 숨 쉬듯 밝아졌다 어두워짐
   사용: .sd_venv/bin/python -X utf8 동화움직임/고래섬정원_움직임.py <그림> <마스크폴더> <결과.mp4> [--초 8] [--크기 1080]"""
import sys, os, math, subprocess, numpy as np, cv2
a = sys.argv[1:]; IMG, MD, OUT = a[0], a[1], a[2]
opt = lambda k, d: a[a.index(k) + 1] if k in a else d
SEC = float(opt("--초", "8")); FPS = 24; NF = int(SEC * FPS); WOUT = int(opt("--크기", "1080"))
src = cv2.imread(IMG); h0, w0 = src.shape[:2]; S = WOUT / w0; W, H = WOUT, int(round(h0 * S / 2)) * 2
img = cv2.resize(src, (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
P = lambda x, y: (int(x * S), int(y * S))                                   # 원본 그림 좌표 → 영상 좌표
def mask(name):
    m = cv2.imread(os.path.join(MD, name), cv2.IMREAD_GRAYSCALE); return cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255
fg = mask("고래.png")
# 정원(집·해바라기·나무·울타리)은 SAM 윤곽에 구멍이 많아 손으로 정한 영역을 합침(고래 등 위 띠)
gard = np.zeros((H, W), np.float32)
poly = np.array([P(85, 560), P(88, 470), P(120, 430), P(185, 382), P(245, 410), P(290, 418), P(335, 425), P(350, 395), P(405, 338), P(462, 350),
                 P(470, 420), P(492, 515), P(495, 580)], np.int32)
cv2.fillPoly(gard, [poly], 1.0)
fg = np.maximum(fg, gard); fg = cv2.GaussianBlur(fg, (0, 0), 1.6 * S)
gulls = [mask("갈매기1.png"), mask("갈매기2.png")]
# 배경판: 움직이는 것들을 지우고 주변으로 메움
hole = ((fg > 0.05) | (gulls[0] > 0.05) | (gulls[1] > 0.05)).astype(np.uint8) * 255
hole = cv2.dilate(hole, np.ones((int(9 * S), int(9 * S)), np.uint8))
small = 0.5; bg_s = cv2.inpaint(cv2.resize(img, None, fx=small, fy=small).astype(np.uint8), cv2.resize(hole, None, fx=small, fy=small), 9, cv2.INPAINT_TELEA)
bg = img.copy(); hb = hole.astype(bool); bg[hb] = cv2.resize(bg_s, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32)[hb]
HZ = int(528 * S)                                                             # 수평선
ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
depth = np.clip((ys - HZ) / (H - HZ), 0, 1)                                   # 0 = 수평선, 1 = 맨 아래
TAU = 2 * math.pi
def loop(t, per): return TAU * t / per                                        # 영상 길이를 나누어떨어지는 주기만 씀 → 끝과 처음이 이어짐
gpatch = []
for gm in gulls:
    yy, xx = np.where(gm > 0.05); y0, y1, x0, x1 = yy.min() - 6, yy.max() + 6, xx.min() - 6, xx.max() + 6
    gpatch.append((img[y0:y1, x0:x1].copy(), gm[y0:y1, x0:x1].copy(), (x0 + x1) / 2, (y0 + y1) / 2))
SUN = P(301, 291); SUNR = 75 * S
cx, cy = P(290, 640)                                                          # 고래 가운데(기울기 축)
SPOUT = P(321, 523); DROP_END = P(326, 552)
rng = np.random.default_rng(3); spark = [(rng.uniform(0, W), rng.uniform(HZ + 10, H), rng.uniform(0, 1), rng.uniform(1.0, 2.0) * S) for _ in range(55)]
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "slow", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
for f in range(NF):
    t = f / FPS
    # ① 바다 일렁임: 깊을수록 크게, 두 물결을 겹쳐 자연스럽게
    amp = (1.2 + 5.5 * depth) * S * 0.55
    dx = amp * (np.sin(ys / (9 * S) * (1 + depth) - loop(t, 2)) * 0.65 + np.sin(ys / (23 * S) + xs / (90 * S) + loop(t, 4)) * 0.35)
    dy = amp * 0.25 * np.sin(xs / (60 * S) + loop(t, 8 / 3))
    water = (ys > HZ)
    mx = np.where(water, xs + dx, xs).astype(np.float32); my = np.where(water, ys + dy, ys).astype(np.float32)
    fr = cv2.remap(bg, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    # ② 해: 숨 쉬듯 은은하게
    glow = np.exp(-(((xs - SUN[0]) ** 2 + (ys - SUN[1]) ** 2) / (2 * (SUNR * 1.6) ** 2))) * (0.05 + 0.035 * math.sin(loop(t, 4)))
    fr = fr * (1 + glow[..., None])
    # ③ 물결 고리: 고래 둘레에서 퍼져 나가는 동그란 물결(두 개가 엇갈려)
    for k in range(2):
        ph = ((t / 4 + k * 0.5) % 1.0); rx = (230 + 110 * ph) * S; ry = rx * 0.16
        ring = np.abs(((xs - cx) / rx) ** 2 + ((ys - (cy + 95 * S)) / ry) ** 2 - 1)
        band = np.clip(1 - ring / 0.045, 0, 1) * (1 - ph) * 0.20 * water
        fr = fr * (1 - band[..., None]) + 255 * band[..., None] * 0.9
    # ④ 반짝이는 잔물결 빛: 흐릿한 작은 빛방울을 따로 그려 번지게 한 뒤 더함(납작한 흰 줄로 보이지 않게)
    gl = np.zeros((H, W), np.float32)
    for (sx, sy, sp, sr) in spark:
        v = max(0.0, math.sin(TAU * (t / 2 + sp))) ** 4
        if v > 0.03: cv2.ellipse(gl, (int(sx + 6 * S * math.sin(loop(t, 2) + sp * 9)), int(sy)), (max(1, int(sr * 1.6)), max(1, int(sr * 0.5))), 0, 0, 360, float(v), -1, cv2.LINE_AA)
    gl = cv2.GaussianBlur(gl, (0, 0), 1.6 * S) * 0.55
    fr = fr + gl[..., None] * np.array([150, 200, 255], np.float32)
    # ⑤ 고래 덩어리: 출렁임 + 살짝 기울기
    bob = 5.0 * S * math.sin(loop(t, 4)); rot = 0.55 * math.sin(loop(t, 4) + 0.9)
    M = cv2.getRotationMatrix2D((cx, cy), rot, 1.0); M[1, 2] += bob
    fgi = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    fgm = cv2.warpAffine(fg, M, (W, H), flags=cv2.INTER_LINEAR)[..., None]
    fr = fr * (1 - fgm) + fgi * fgm
    # ⑥ 물뿌리개 물방울(고래와 함께 출렁이는 자리에서)
    for k in range(7):
        ph = (t * 2.0 + k / 7) % 1.0
        x = SPOUT[0] + (DROP_END[0] - SPOUT[0]) * ph + 1.5 * S * math.sin(k * 2.1); y = SPOUT[1] + (DROP_END[1] - SPOUT[1]) * ph * ph * 1.0
        p = M @ np.array([x, y, 1.0])
        al = 0.75 * (1 - ph * 0.6)
        ov = fr.copy(); cv2.ellipse(ov, (int(p[0]), int(p[1])), (max(1, int(1.3 * S)), max(2, int(2.2 * S))), 0, 0, 360, (250, 245, 235), -1, cv2.LINE_AA)
        fr = fr * (1 - al) + ov * al
    # ⑦ 갈매기: 떠다니며 날갯짓
    for i, (pi, pm, gx, gy) in enumerate(gpatch):
        ox = (14 * S) * math.sin(loop(t, 8) + i * 1.7); oy = (8 * S) * math.sin(loop(t, 4) + i * 2.3)
        flap = 1 - 0.16 * abs(math.sin(loop(t, 0.8) + i))
        ph_, pw_ = pi.shape[:2]; nh = max(4, int(ph_ * flap))
        pi2 = cv2.resize(pi, (pw_, nh)); pm2 = cv2.resize(pm, (pw_, nh))[..., None]
        X0 = int(gx - pw_ / 2 + ox); Y0 = int(gy - nh / 2 + oy)
        if 0 <= X0 and X0 + pw_ <= W and 0 <= Y0 and Y0 + nh <= H:
            roi = fr[Y0:Y0 + nh, X0:X0 + pw_]; fr[Y0:Y0 + nh, X0:X0 + pw_] = roi * (1 - pm2) + pi2 * pm2
    ff.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
    if f % 48 == 0: print(f"  {f}/{NF}", flush=True)
ff.stdin.close(); ff.wait(); print("저장", OUT)
