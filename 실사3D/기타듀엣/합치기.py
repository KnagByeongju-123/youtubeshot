"""두 사람 합주 장면 합치기 (사용자 2026-11-30 '두 명을 더 가까이'): B 사진에서 빈 무대와 달라진 곳(사람·기타·그림자) = 가림판을 찾아 그 자리만 B, 나머지는 A
   (예전 '더하기' 방식은 두 사진의 조명 웅덩이가 달라 B 사람이 반쯤 비쳐 보였음). A·B·빈무대는 배경막·바닥이 카메라와 함께 옮겨져 배경이 같음 — 두 사람이 화면에서 겹치지만 않으면 됨
   사용: python 실사3D/기타듀엣/합치기.py <A폴더> <B폴더> <B빈무대.png 또는 폴더> <결과폴더>"""
import sys, os, glob
import numpy as np
from PIL import Image, ImageFilter
a = sys.argv[1:]; A, B, P, O = a[:4]; os.makedirs(O, exist_ok=True)
PDIR = os.path.isdir(P)                                   # 빈 무대가 폴더면 장마다 따로(카메라가 움직이는 장면), 파일이면 한 장을 모든 장에
plate0 = None if PDIR else np.asarray(Image.open(P).convert("RGB")).astype(np.float32)
for fa in sorted(glob.glob(os.path.join(A, "f*.png"))):
    n = os.path.basename(fa); fb = os.path.join(B, n)
    if not os.path.exists(fb) or (PDIR and not os.path.exists(os.path.join(P, n))): continue
    plate = np.asarray(Image.open(os.path.join(P, n)).convert("RGB")).astype(np.float32) if PDIR else plate0
    xa = np.asarray(Image.open(fa).convert("RGB")).astype(np.float32); xb = np.asarray(Image.open(fb).convert("RGB")).astype(np.float32)
    d = np.abs(xb - plate).max(2)
    m = np.clip((d - 10) / 25, 0, 1)
    mi = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2))
    m = (np.asarray(mi).astype(np.float32) / 255)[..., None]
    Image.fromarray(np.clip(xa * (1 - m) + xb * m, 0, 255).astype(np.uint8)).save(os.path.join(O, n.replace(".png", ".jpg")), quality=95)
    if "--가림판" in a: mi.save(os.path.join(O, n.replace(".png", "_가림판.png")))
print("합침 →", O)
