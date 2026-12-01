"""두 사람 장면에서 한 사람만 다시 찍어 덮어쓰기 (사용자 2026-12-01 '아코디언 장면만 다시 찍어서 바꿔줘': 검은 건반 위치를 고친 뒤)
   예전 합친 영상의 장마다, 새로 찍은 그 사람 그림을 그 사람 실루엣(--가림판 m####.png, 조금 넓혀 부드럽게)으로 덮음 — 배경·다른 사람은 예전 그대로
   사용: python 덮어쓰기.py <예전 조각.mp4> <첫 장 번호> <새로 찍은 폴더(f####.png, m####.png)> <결과 폴더>"""
import sys, os, glob, subprocess
import numpy as np
from PIL import Image, ImageFilter
old, S, NEW, O = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]; os.makedirs(O, exist_ok=True)
tmp = os.path.join(O, "_old"); os.makedirs(tmp, exist_ok=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", old, "-start_number", str(S), os.path.join(tmp, "f%04d.png")], check=True)
for fo in sorted(glob.glob(os.path.join(tmp, "f*.png"))):
    n = os.path.basename(fo); fn = os.path.join(NEW, n); mf = os.path.join(NEW, "m" + n[1:])
    x = np.asarray(Image.open(fo).convert("RGB")).astype(np.float32)
    if os.path.exists(fn) and os.path.exists(mf):
        al = Image.open(mf).convert("RGBA").split()[3].filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2))
        m = (np.asarray(al).astype(np.float32) / 255)[..., None]; xb = np.asarray(Image.open(fn).convert("RGB")).astype(np.float32)
        x = x * (1 - m) + xb * m
    Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)).save(os.path.join(O, n))
print("덮어씀 →", O)
