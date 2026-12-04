"""사진 속 가까운 사람 지우기 (사용자 2026-12-04 카루젤 개선문 무대: 가까운 사람이 입체 무대에서 길게 늘어져 보였음)
   사진층나눔 의 앞층 가림(앞층_가림.npy) 중 사람(땅띠 위·진한 색)을 골라 지우고, 같은 높이에서 옆으로 옮긴 깨끗한 자리를 붙임(seamlessClone)
   사용: .supertonic_venv/bin/python 실사3D/사진_사람지우기.py <사진> <사진>_층/앞층_가림.npy <결과.jpg> <땅띠 시작 비율 0.775>"""
import cv2, numpy as np, sys
img = cv2.imread(sys.argv[1]); m = np.load(sys.argv[2]).astype(bool); H, W = m.shape
hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV); V_ = hsv[..., 2].astype(int); S_ = hsv[..., 1].astype(int)
yy = np.arange(H)[:, None].repeat(W, 1)
gb = int(H * float(sys.argv[4]))                     # 땅띠가 시작하는 줄
person = m & ((yy < gb) | (V_ < 70) | (S_ > 90))
person = cv2.morphologyEx(person.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
person = cv2.dilate(person, np.ones((31, 31), np.uint8))
# 땅 아래쪽에 남은 작은 점(돌·잎)은 그대로: 너무 작은 덩어리는 버림
n, lab, st, _ = cv2.connectedComponentsWithStats(person)
keep = np.zeros_like(person)
for i in range(1, n):
    if st[i, cv2.CC_STAT_AREA] > 4000: keep[lab == i] = 1
out = cv2.inpaint(img, keep * 255, 15, cv2.INPAINT_TELEA)
cv2.imwrite(sys.argv[3], out, [cv2.IMWRITE_JPEG_QUALITY, 94]); 
print("지운 면적 %.1f%%" % (keep.mean() * 100))
# 2단계: 지운 곳을 세로 띠(240px)로 나눠, 띠마다 같은 높이에서 옆으로 옮긴 깨끗한 자리를 가져와 붙임 → 번진 자국 대신 진짜 자갈 결·먼 사람 무리
res = out.copy(); CW = 240
for x in range(0, W, CW):
    col = keep[:, x:x + CW]
    ys_ = np.where(col.any(1))[0]
    if len(ys_) == 0: continue
    y, y2 = ys_.min(), ys_.max() + 1; w = col.shape[1]; h = y2 - y
    best = None
    for dx in sorted(range(-1800, 1801, 60), key=abs):
        if dx == 0 or x + dx < 0 or x + dx + w > W: continue
        bad = keep[y:y2, x + dx:x + dx + w].mean()
        if best is None or bad < best[0] - 0.02: best = (bad, dx)
    dx = best[1]; patch = res[y:y2, x + dx:x + dx + w].copy()
    msk = (col[y:y2] > 0).astype(np.uint8) * 255; msk = cv2.dilate(msk, np.ones((21, 21), np.uint8))
    msk[0, :] = msk[-1, :] = 0; msk[:, 0] = msk[:, -1] = 0
    try: res = cv2.seamlessClone(patch, res, msk, (x + w // 2, y + h // 2), cv2.NORMAL_CLONE)
    except Exception as e: print("건너뜀", x, e)
cv2.imwrite(sys.argv[3], res, [cv2.IMWRITE_JPEG_QUALITY, 94]); print("옮겨 붙임 끝")
