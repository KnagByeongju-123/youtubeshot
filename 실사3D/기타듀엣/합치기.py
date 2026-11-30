"""두 사람 합주 장면 합치기: 합친 그림 = A + (B − B빈무대) — B 사람·기타·그림자·조명 웅덩이만 A 위에 더함 (사용자 2026-11-30 '두 명을 더 가까이')
   A·B·빈무대는 같은 배경(배경막·바닥이 카메라와 함께 옮겨짐)이라 가운데 이음매가 없음. 두 사람이 화면에서 겹치지만 않으면 됨
   사용: python 실사3D/기타듀엣/합치기.py <A폴더> <B폴더> <B빈무대.png> <결과폴더> [--시작장 0 --끝장 N]"""
import sys, os, glob
import numpy as np
from PIL import Image
a = sys.argv[1:]; A, B, P, O = a[:4]; os.makedirs(O, exist_ok=True)
plate = np.asarray(Image.open(P).convert("RGB")).astype(np.float32)
for fa in sorted(glob.glob(os.path.join(A, "f*.png"))):
    n = os.path.basename(fa); fb = os.path.join(B, n)
    if not os.path.exists(fb): continue
    x = np.asarray(Image.open(fa).convert("RGB")).astype(np.float32) + np.asarray(Image.open(fb).convert("RGB")).astype(np.float32) - plate
    Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)).save(os.path.join(O, n.replace(".png", ".jpg")), quality=95)
print("합침 →", O)
