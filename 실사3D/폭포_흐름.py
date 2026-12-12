# -*- coding: utf-8 -*-
"""
사진 한 장 속 폭포에 물이 떨어지는 움직임을 넣어 짧은 영상으로 만듦 (2D, 그래픽카드 없이 빠름).

  .supertonic_venv/bin/python -X utf8 실사3D/폭포_흐름.py <사진> <결과.mp4> [--초 6] [--확대 1.04] [--속도 1.0]

방법(쉽게):
  ① 물줄기 찾기: 밝고 색이 옅은(흰) 곳 = 물. 위쪽 하늘 안개는 뺌 → '물 가면'
  ② 물줄기 결: 세로로 길게 늘인 무늬를 아래로 굴림(위아래가 이어진 무늬라 끊김 없음) → 물 가면 안에서만
     밝기를 조금씩 바꾸고 그림을 살짝 아래로 끌어 '흘러내리는' 느낌
  ③ 물보라: 폭포 아래 웅덩이 쪽에 흐린 흰 안개가 천천히 피어오름
  ④ 카메라: 아주 천천히 앞으로 다가감(--확대)
"""
import sys, argparse, subprocess, numpy as np, cv2

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--초", type=float, default=6); ap.add_argument("--fps", type=int, default=24)
ap.add_argument("--확대", type=float, default=1.04); ap.add_argument("--속도", type=float, default=1.0)
ap.add_argument("--크기", default="")          # 예 1920x1080 (기본: 사진 크기)
ap.add_argument("--가면", default="")          # 물 가면 그림 저장(확인용)
a = ap.parse_args()

img = cv2.imread(a.src, cv2.IMREAD_COLOR).astype(np.float32) / 255
if a.크기:
    W, H = map(int, a.크기.split("x")); img = cv2.resize(img, (W, H), interpolation=cv2.INTER_LANCZOS4)
H, W = img.shape[:2]; s = W / 1024                     # 1024 폭 기준 크기 맞춤
rng = np.random.default_rng(7)

# ① 물 가면
hsv = cv2.cvtColor((img * 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
v, sat = hsv[..., 2], hsv[..., 1]
m = np.clip((v - 150) / 60, 0, 1) * np.clip((80 - sat) / 40, 0, 1)
# 가는 물줄기: 주변보다 확 밝고 색이 옅은 세로 줄 (주변 평균과의 차이)
loc = v - cv2.GaussianBlur(v, (0, 0), 9 * s)
m2 = np.clip((loc - 18) / 25, 0, 1) * np.clip((95 - sat) / 40, 0, 1) * np.clip((v - 105) / 40, 0, 1)
m2 = cv2.morphologyEx(m2, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(3, int(9 * s)))))  # 세로로 길어야 물
m = np.maximum(m, m2)
yy = np.arange(H)[:, None] / H
m *= np.clip((yy - 0.17) / 0.06, 0, 1)                  # 맨 위 하늘 안개 빼기
# 작은 점(잎 반짝임) 빼기: 덩어리 크기가 작으면 지움
n, lab, st, _ = cv2.connectedComponentsWithStats((m > 0.3).astype(np.uint8))
keep = np.zeros(n, bool); keep[1:] = (st[1:, cv2.CC_STAT_HEIGHT] >= 25 * s)
m *= keep[lab]
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (3, int(45 * s))))  # 끊긴 가는 물줄기 위아래 잇기
m = cv2.GaussianBlur(cv2.dilate(m, np.ones((5, 5), np.uint8)), (0, 0), 2.5 * s)
m = np.clip(m * 1.3, 0, 1)
if a.가면: cv2.imwrite(a.가면, (m * 255).astype(np.uint8))

# 웅덩이(물보라 자리): 가면 아래쪽 넓게
cols = np.where(m.max(0) > 0.4)[0]; rows = np.where(m.max(1) > 0.4)[0]
by = rows.max() if len(rows) else int(H * .85)
pool = np.zeros((H, W), np.float32)
lowm = m.copy(); lowm[: int(by - 0.25 * H)] = 0
pool = cv2.GaussianBlur(lowm, (0, 0), 30 * s); pool /= pool.max() + 1e-6

# ② 위아래 이어진 세로 결 무늬 (가로 W, 세로 P 를 굴림)
def streaks(P, sy, sx, seed):
    r = np.random.default_rng(seed).random((P, W)).astype(np.float32)
    r = np.vstack([r, r, r]); r = cv2.GaussianBlur(r, (0, 0), sigmaX=sx * s, sigmaY=sy * s)[P:2 * P]
    r = (r - r.mean()) / (r.std() + 1e-6); return r
P = H
L1, L2, L3 = streaks(P, 14, 1.2, 1), streaks(P, 40, 3.0, 2), streaks(P, 5, 0.7, 3)
mist = cv2.GaussianBlur(rng.random((H, W)).astype(np.float32), (0, 0), 18 * s); mist = (mist - mist.mean()) / (mist.std() + 1e-6)

N = int(a.초 * a.fps)
gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                       "-r", str(a.fps), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", a.out], stdin=subprocess.PIPE)
for f in range(N):
    t = f / a.fps; sp = a.속도 * s
    r1 = np.roll(L1, int(t * 420 * sp) % P, 0); r2 = np.roll(L2, int(t * 260 * sp) % P, 0); r3 = np.roll(L3, int(t * 600 * sp) % P, 0)
    fl = 0.55 * r1 + 0.3 * r2 + 0.35 * r3
    # 그림을 살짝 위에서 끌어옴(흘러내림) + 결 밝기
    dy = (fl * 2.2 * s) * m
    dx = (r2 * 0.6 * s) * m
    fr = cv2.remap(img, gx + dx, gy - dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    fr = fr + (m * fl * 0.07)[..., None]
    # ③ 물보라: 천천히 위·옆으로 피어오름
    ms = np.roll(np.roll(mist, -int(t * 18 * s), 0), int(np.sin(t * .7) * 12 * s), 1)
    fog = np.clip(ms * 0.5 + 0.35, 0, 1) * pool * 0.22
    fr = fr * (1 - fog[..., None]) + 0.92 * fog[..., None]
    # ④ 천천히 다가가기
    z = 1 + (a.확대 - 1) * (f / max(1, N - 1))
    M = cv2.getRotationMatrix2D((W / 2, H * 0.55), 0, z)
    fr = cv2.warpAffine(np.clip(fr, 0, 1), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    ff.stdin.write((fr * 255 + 0.5).astype(np.uint8).tobytes())
ff.stdin.close(); ff.wait()
print("완성:", a.out, f"{W}x{H} {N}장")
