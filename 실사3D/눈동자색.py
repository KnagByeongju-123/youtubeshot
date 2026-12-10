"""MPFB 눈알 그림(brown_eye.png 등)에서 눈동자(채도가 높은 홍채)만 다른 색으로 칠한 새 그림을 만듦 (흰자·핏줄은 그대로)
   (사용자 2026-12-10 '눈동자색은 짙은갈색으로' — 원래 brown_eye 는 붉은 갈색)
   사용: python 실사3D/눈동자색.py <원래눈.png> <결과.png> [--색상 0.07] [--채도 0.65] [--밝기 0.5]
     색상 = 0~1 색상환(0.07 ≈ 짙은 갈색), 채도 = 홍채 채도 배율 상한, 밝기 = 홍채 밝기 배율(작을수록 짙음)
   그다음 블렌더에서 눈 재질 diffuseTexture 의 그림을 결과로 바꾸면 GLB 에도 그대로 들어감"""
import sys, numpy as np
from PIL import Image
a = sys.argv[1:]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
src, dst = a[0], a[1]
im0 = Image.open(src); im = im0.convert("RGB"); hsv = np.asarray(im.convert("HSV")).astype(np.float32) / 255.
h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
mask = np.clip((s - 0.22) / 0.2, 0, 1)                          # 홍채만(흰자는 채도가 낮음)
nh = np.full_like(h, opt("--색상", 0.07)); ns = np.minimum(s * 0.85, opt("--채도", 0.65)); nv = v * opt("--밝기", 0.5)
out = np.stack([h * (1 - mask) + nh * mask, s * (1 - mask) + ns * mask, v * (1 - mask) + nv * mask], -1)
res = Image.fromarray((out * 255).clip(0, 255).astype(np.uint8), "HSV").convert("RGB")
if "A" in im0.getbands(): res.putalpha(im0.getchannel("A"))       # 투명도(각막 겉막이 비치는 자리)는 원래 그대로 — 빼면 눈 겉막이 하늘색 덮개가 됨
res.save(dst)
print("눈동자 색 바꿈 →", dst)
