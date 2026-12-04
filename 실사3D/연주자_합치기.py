"""배경 장면(건물전환 합성 등) 위에 사진 무대에서 찍은 연주자를 얹음 (사용자 2026-12-04 '연주자를 배치해서 샷' — 뒤쪽만 건물이 바뀌고 앞 연주자는 그대로)
  기타샷.py 를 사진 카메라 자리 그대로(--구도 사진무빙 --다가감 0 --줌배율 1 --오르빗각 0) --가림판 으로 찍으면 f####.png(무대+사람)·m####.png(사람 실루엣)가 나옴
  → 결과 = 배경 장면 × (1 − 실루엣) + 무대그림 × 실루엣, 그리고 발밑 그림자: 무대그림 ÷ 원래 사진 의 어두워진 만큼(사람 아래쪽 상자 안만)을 배경에 곱함
사용: python 실사3D/연주자_합치기.py <배경장면폴더(m####.png)> <연주자폴더(f/m####.png)> <원래사진> <결과폴더> [--장 12,55,156 | 비우면 연주자폴더의 모든 장]
"""
import sys, os, glob
import numpy as np, cv2

a = sys.argv[1:]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
BG, PF, PH, OUT = a[0], a[1], a[2], a[3]; os.makedirs(OUT, exist_ok=True)
frames = [int(x) for x in opt("--장", "").split(",") if x] or sorted(int(os.path.basename(p)[1:5]) for p in glob.glob(os.path.join(PF, "m*.png")))
for k in frames:
    bg = cv2.imread(os.path.join(BG, f"m{k:04d}.png")).astype(np.float32); H, W = bg.shape[:2]
    f = cv2.resize(cv2.imread(os.path.join(PF, f"f{k:04d}.png")), (W, H)).astype(np.float32)
    m = cv2.resize(cv2.imread(os.path.join(PF, f"m{k:04d}.png"), cv2.IMREAD_UNCHANGED), (W, H))[..., 3].astype(np.float32) / 255
    ph = cv2.resize(cv2.imread(PH), (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    ys, xs = np.nonzero(m > 0.5)
    sh = np.ones((H, W), np.float32)
    if len(ys):                                                                 # 발밑 그림자: 사람 아래 1/3 ~ 조금 더 아래, 좌우로 넓게
        y0, y1 = int(ys.min() + 0.6 * (ys.max() - ys.min())), min(H, int(ys.max() + 0.08 * H)); x0, x1 = max(0, xs.min() - int(0.08 * W)), min(W, xs.max() + int(0.08 * W))
        r = (cv2.GaussianBlur(f.mean(axis=2), (0, 0), 3) + 4) / (cv2.GaussianBlur(ph.mean(axis=2), (0, 0), 3) + 4)
        box = np.zeros((H, W), np.float32); box[y0:y1, x0:x1] = 1; box = cv2.GaussianBlur(box, (0, 0), 0.02 * W)
        sh = 1 - (1 - np.clip(r, 0.35, 1.0)) * box
    out = bg * sh[..., None]; mm = m[..., None]; out = out * (1 - mm) + f * mm
    cv2.imwrite(os.path.join(OUT, f"c{k:04d}.png"), np.clip(out, 0, 255).astype(np.uint8)); print("합침", k)
