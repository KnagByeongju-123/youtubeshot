"""피부 그림(텍스처)의 입술에 립스틱 색을 칠함 (사용자 2026-12-04 여자모델7 '입술 색상도 선홍빛이 좀 띠게, 최신 립스틱 색칠')
   MPFB(MakeHuman) 피부 그림은 입술과 피부 색이 거의 같아(색상 6~20° 대 26°) 색만으로는 입술을 못 고름 →
   입술 자리(타원, 그림 비율 좌표)를 주고 그 안에서 붉은 기가 있는 곳일수록 더 칠함, 가장자리는 부드럽게.
   입술 결(주름·밝고 어두움)은 남기고 색만 바꿈 → 칠한 것처럼 매끈하지 않고 자연스러움
   사용: .supertonic_venv/bin/python 실사3D/립스틱.py <그림> <출력> [--중심 0.911,0.517] [--반지름 0.0165,0.023] [--색 B8243F] [--세기 0.92] [--확인 <확인.png>]
   여자모델7(MPFB young_lightskinned_female_diffuse3, 2048): 기본값 그대로"""
import sys
import numpy as np
import cv2
from PIL import Image

a = sys.argv[1:]; src, dst = a[0], a[1]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
cx, cy = (float(t) for t in opt("--중심", "0.911,0.517").split(",")); rx, ry = (float(t) for t in opt("--반지름", "0.0165,0.023").split(","))
col = opt("--색", "B8243F").lstrip("#"); C = np.array([int(col[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
K = float(opt("--세기", "0.92"))
rgb = np.asarray(Image.open(src).convert("RGB")).astype(np.float32) / 255; H, W = rgb.shape[:2]
yy, xx = np.mgrid[0:H, 0:W]; d = ((xx / W - cx) / rx) ** 2 + ((yy / H - cy) / ry) ** 2
ell = np.clip((1.0 - d) / 0.35, 0, 1)                                  # 타원 가장자리 35% 는 서서히
hsv = cv2.cvtColor((rgb * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32); h = hsv[..., 0] * 2; s = hsv[..., 1] / 255
hh = np.where(h > 180, h - 360, h)
red = np.clip((24 - hh) / 10, 0, 1) * np.clip((s - 0.30) / 0.06, 0, 1)   # 피부(26°)보다 붉고 진한 곳 = 입술
red = cv2.GaussianBlur(cv2.morphologyEx(red, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)), (0, 0), 3)
M = np.clip(ell * (0.2 + 0.8 * red) * 1.25, 0, 1) * K
M = cv2.GaussianBlur(M, (0, 0), 2)
lum = rgb.mean(2, keepdims=True); ref = np.sum(lum[..., 0] * (M > 0.3 * K)) / max(np.sum(M > 0.3 * K), 1)
paint = np.clip(C[None, None, :] * (lum / max(ref, 1e-3)) ** 0.8, 0, 1)   # 입술 결(밝고 어두움)은 남김
out = rgb * (1 - M[..., None]) + paint * M[..., None]
Image.fromarray((out * 255 + 0.5).clip(0, 255).astype(np.uint8)).save(dst); print("립스틱 칠함", int((M > 0.3 * K).sum()), "점 →", dst)
if "--확인" in a:
    y0, y1, x0, x1 = int((cy - ry * 2) * H), int((cy + ry * 2) * H), int((cx - rx * 2) * W), int((cx + rx * 2) * W)
    c = np.concatenate([rgb[y0:y1, x0:x1], out[y0:y1, x0:x1]], 1); Image.fromarray((c * 255).astype(np.uint8)).resize(((x1 - x0) * 2 * 3, (y1 - y0) * 3)).save(opt("--확인", ""))
