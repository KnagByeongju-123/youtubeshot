"""삼중주 샘플샷 합치기: 광장 사진(칠판 둘째 줄 엉터리 글자를 지움) ×2 위에 삼중주샷.py 로 찍은 사람(투명 PNG, 그림자 포함)을 먼 사람부터 얹음
   사용: .sd_venv/bin/python 실사3D/삼중주/삼중주_합성.py <사진> <결과폴더> <먼사람.png> ... <가까운사람.png> [--자름 x0,y0,너비 (2배 사진 기준)]"""
import sys, os
import numpy as np, cv2
from PIL import Image
a = sys.argv[1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
args = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or not a[i - 1].startswith("--"))]
photo, out, layers = args[0], args[1], args[2:]
os.makedirs(out, exist_ok=True)
im = cv2.imread(photo)
# 칠판 둘째 줄(뜻 없는 글자 'Nlc Aotises' 와 그 밑 작은 글씨): 칠판 안 밝은 분필만 골라 지움 — 위 'Busking Tonight' 는 그대로
x0, y0, x1, y1 = 717, 462, 766, 493
box = im[y0:y1, x0:x1]; g = cv2.cvtColor(box, cv2.COLOR_BGR2GRAY)
m = np.zeros(im.shape[:2], np.uint8); m[y0:y1, x0:x1] = (g > 70).astype(np.uint8) * 255
m = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=2)
im = cv2.inpaint(im, m, 4, cv2.INPAINT_TELEA)
base = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB)).resize((im.shape[1] * 2, im.shape[0] * 2), Image.LANCZOS).convert("RGBA")
for L in layers:
    lay = Image.open(L).convert("RGBA")
    if lay.size != base.size: lay = lay.resize(base.size, Image.LANCZOS)
    base.alpha_composite(lay)
full = base.convert("RGB"); full.save(os.path.join(out, "삼중주_전체.jpg"), quality=93)
cx, cy, cw = (int(v) for v in opt("--자름", "120,300,1400").split(","))
ch = cw * 9 // 16
full.crop((cx, cy, cx + cw, cy + ch)).resize((1920, 1080), Image.LANCZOS).save(os.path.join(out, "삼중주_가까이.jpg"), quality=93)
print("저장", out)
