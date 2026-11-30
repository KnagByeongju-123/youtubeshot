"""세 사람 합주 장면 합치기 (사용자 2026-11-30 '3명이 처량한 트롯 3중주'): 첫 사람 사진을 바탕으로, 다른 사람마다 '그 사람 사진 − 그 사람 빈 무대' 로 가림판을 찾아 그 자리만 덮음
   (기타듀엣/합치기.py 와 같은 방식, 사람 수만 늘림). 배경막·바닥은 카메라와 함께 옮겨져 사진마다 같음
   사용: python 실사3D/트롯3중주/합치기3.py <결과폴더> <바탕폴더> <사람2폴더> <사람2빈무대폴더> [<사람3폴더> <사람3빈무대폴더> ...]"""
import sys, os, glob
import numpy as np
from PIL import Image, ImageFilter
a = sys.argv[1:]; O, BASE = a[0], a[1]; PAIRS = list(zip(a[2::2], a[3::2])); os.makedirs(O, exist_ok=True)
for fb in sorted(glob.glob(os.path.join(BASE, "f*.png"))):
    n = os.path.basename(fb)
    if not all(os.path.exists(os.path.join(d, n)) for pr in PAIRS for d in pr): continue
    x = np.asarray(Image.open(fb).convert("RGB")).astype(np.float32)
    for P, PL in PAIRS:
        xp = np.asarray(Image.open(os.path.join(P, n)).convert("RGB")).astype(np.float32); pl = np.asarray(Image.open(os.path.join(PL, n)).convert("RGB")).astype(np.float32)
        m = np.clip((np.abs(xp - pl).max(2) - 10) / 25, 0, 1)
        mf = os.path.join(P, "m" + n[1:])                                  # 사람 실루엣(--가림판)이 있으면 그것을 함께 — 배경과 색이 비슷한 다리도 빠지지 않게 (차이 가림판은 그림자용으로 남김)
        if os.path.exists(mf):
            al = np.asarray(Image.open(mf).convert("RGBA"))[..., 3].astype(np.float32) / 255; m = np.maximum(m, al)
        mi = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2)); m = (np.asarray(mi).astype(np.float32) / 255)[..., None]
        x = x * (1 - m) + xp * m
    Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)).save(os.path.join(O, n.replace(".png", ".jpg")), quality=95)
print("합침 →", O)
