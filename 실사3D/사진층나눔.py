"""사진을 앞층(가까운 큰 나무·땅)과 뒤층(먼 숲)으로 나눔 — 카메라가 움직일 때 나무 가장자리가 늘어나 번지지 않게 (사용자 2026-12-02 '나무 등은 입체가 안 되나봐, 반 입체라도 — 카메라 쪽만 입체로')
  · 앞층 = 깊이(0 멀리 ~ 1 가까이)가 --경계 보다 가까운 곳 → 투명 바탕 그림(RGBA) + 그 깊이
  · 뒤층 = 앞층이 가리던 자리를 둘레 색으로 메운 사진(OpenCV 인페인트, Apache-2.0) + 메운 깊이(앞 나무 자리는 뒤 숲 깊이로)
  사진무대.py --층나눔 이 둘을 따로 입체 판으로 세움 (앞층은 가장자리에서 끊기고, 뒤층은 이어짐)
사용: .supertonic_venv/bin/python 실사3D/사진층나눔.py <사진.png> <깊이.npy> <결과폴더> [--경계 0.5]
"""
import sys, os
import numpy as np, cv2
from PIL import Image

a = sys.argv[1:]; img_p, dep_p, out = a[0], a[1], a[2]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
T = opt("--경계", 0.5)
os.makedirs(out, exist_ok=True)
im = np.asarray(Image.open(img_p).convert("RGB")); D = np.load(dep_p).astype(np.float32); H, W = D.shape
fg = (D > T).astype(np.uint8)
fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))         # 잔 점 없앰
ncomp, lab, st, _ = cv2.connectedComponentsWithStats(fg)                       # 작은 조각(먼 곳의 밝은 점 등)은 앞층에서 뺌
keep = np.zeros_like(fg)
for k in range(1, ncomp):
    if st[k, cv2.CC_STAT_AREA] > 0.004 * H * W: keep[lab == k] = 1
fg = keep
# 앞층 RGBA (가장자리 2px 부드럽게)
al = cv2.GaussianBlur(fg.astype(np.float32), (0, 0), 1.2)
Image.fromarray(np.dstack([im, (al * 255).astype(np.uint8)])).save(os.path.join(out, "앞층.png"))
np.save(os.path.join(out, "앞층_가림.npy"), fg.astype(np.uint8))
# 앞층 깊이: 앞층 둘레 바깥은 가장 가까운 앞층 깊이로 채움 — 가장자리 칸에서 깊이가 크게 끊겨 면이 빠지면 기둥·아치 윤곽이 계단처럼 각졌음(성 발코니)
Df = np.where(fg > 0, D, 0).astype(np.float32); m_ = fg.copy()
for _ in range(12):
    Dd = cv2.dilate(Df, np.ones((5, 5), np.uint8)); md = cv2.dilate(m_, np.ones((5, 5), np.uint8))
    Df = np.where(m_ > 0, Df, Dd); m_ = md
np.save(os.path.join(out, "앞층_깊이.npy"), np.where(m_ > 0, Df, D).astype(np.float32))
# 뒤층: 앞층 자리(조금 넓혀서)를 둘레 색으로 메움 — 큰 구멍은 작게 줄여 여러 번 메워 번짐을 줄임
hole = cv2.dilate(fg, np.ones((9, 9), np.uint8))
sm = 4; ims = cv2.resize(im, (W // sm, H // sm), interpolation=cv2.INTER_AREA); hs = cv2.resize(hole, (W // sm, H // sm), interpolation=cv2.INTER_NEAREST)
fill_s = cv2.inpaint(cv2.cvtColor(ims, cv2.COLOR_RGB2BGR), hs, 9, cv2.INPAINT_TELEA)
fill = cv2.resize(fill_s, (W, H), interpolation=cv2.INTER_CUBIC); fill = cv2.cvtColor(fill, cv2.COLOR_BGR2RGB)
fill = cv2.GaussianBlur(fill, (0, 0), 2.0)
back = np.where(hole[..., None] > 0, fill, im)
Image.fromarray(back.astype(np.uint8)).save(os.path.join(out, "뒤층.png"))
# 뒤층 깊이: 앞 나무 자리는 둘레의 먼 깊이로 (앞으로 튀어나오지 않게, 최대 T 아래로)
Ds = cv2.resize(D, (W // sm, H // sm), interpolation=cv2.INTER_AREA); Dm = np.where(hs > 0, 0, Ds)
d8 = (np.clip(Dm, 0, 1) * 255).astype(np.uint8); df = cv2.inpaint(d8, hs, 9, cv2.INPAINT_TELEA).astype(np.float32) / 255
df = cv2.resize(df, (W, H), interpolation=cv2.INTER_CUBIC); Db = np.where(hole > 0, np.minimum(df, T - 0.02), D)
Db = cv2.GaussianBlur(Db, (0, 0), 1.5)
np.save(os.path.join(out, "뒤층_깊이.npy"), Db.astype(np.float32))
print(f"  앞층 {fg.mean() * 100:.0f}% (경계 {T}), 뒤층 메움 → {out}")
