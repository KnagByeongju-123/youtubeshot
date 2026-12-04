"""두 사람을 따로 찍은 사진 무대 샷(기타샷.py --인물옆 -x / +x)을 한 장으로 — 왼쪽 반은 A, 오른쪽 반은 B, 가운데는 부드럽게 이어 붙임
  (무대·소품·빛·카메라를 통째로 옮겨 찍어서 두 배경이 똑같음 → 이음매가 안 보임. 사용자 2026-12-03 스팀펑크 숲 아나운서1 기타 · 4 아코디언)
  + 인물이 배경에 어울리게 (사용자 2026-12-03 '캐릭터 가장자리가 배경과 어울리게, 붕 떠 있는 느낌'):
    · 인물 자리 = 두 그림이 다른 곳 (A 엔 사람 A, B 엔 사람 B) → 사람 뒤 진짜 배경은 다른 쪽 그림에 있음
    · 가장자리 빛 번짐(라이트 랩): 흐린 배경 빛이 윤곽 안쪽으로 스며듦 → 오려 붙인 듯한 딱딱한 테두리가 사라짐
    · 공기 원근: 7m 떨어진 숲 안개를 사람에게도 조금 (--안개 0.08), 색감을 둘레 배경 쪽으로 조금 (--색맞춤 0.3)
    · 윤곽 1px 부드럽게, 화면 전체에 옅은 필름 알갱이(사진의 결과 같게)
한 사람(사용자 2026-12-04 여자모델7 파스텔 무대 '가장자리와 배경어울림도 참조'): --한사람 → A = 사람 샷, B = 같은 카메라의 빈 무대(기타샷 --사람숨김), 가림판은 A 의 m####.png
사용: python 실사3D/두사람합치기.py <A.png 또는 폴더> <B.png 또는 폴더> <결과.png 또는 폴더> [--가운데 0.5] [--띠 0.06] [--랩 0.55] [--안개 0.08] [--색맞춤 0.3] [--알갱이 2.0]
  폴더를 주면 같은 이름의 그림끼리 모두 합침 (영상 장면들)
"""
import sys, os
import numpy as np
import cv2

a = sys.argv[1:]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
A, B, O = a[0], a[1], a[2]; CX, BW = opt("--가운데", 0.5), opt("--띠", 0.06)
if "--한사람" in a: CX = 2.0                                            # 화면 전체 = A(사람), 사람 뒤 배경 = B(빈 무대)
WRAP, HAZE, CM, GR = opt("--랩", 0.55), opt("--안개", 0.08), opt("--색맞춤", 0.3), opt("--알갱이", 2.0)

def amask(p):                                                           # 가림판(기타샷 --가림판 m####.png, 사람·악기만 알파) — 회색 그림이면 그 밝기
    if not p or not os.path.exists(p): return None
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED).astype(np.float32) / (65535 if cv2.imread(p, cv2.IMREAD_UNCHANGED).dtype == np.uint16 else 255)
    return im[..., 3] if im.ndim == 3 and im.shape[2] == 4 else (im if im.ndim == 2 else im.mean(2))

def one(pa, pb, po, seed=0, ma=None, mb=None):
    ia, ib = cv2.imread(pa).astype(np.float32) / 255, cv2.imread(pb).astype(np.float32) / 255
    h, w = ia.shape[:2]; x = np.arange(w) / w
    t = np.clip((x - (CX - BW / 2)) / BW, 0, 1); t = t * t * (3 - 2 * t); T = t[None, :, None]
    out = ia * (1 - T) + ib * T                                        # 왼쪽 = A(사람 A 있음), 오른쪽 = B(사람 B 있음)
    bg = ib * (1 - T) + ia * T                                         # 사람 뒤 진짜 배경 (반대쪽 그림)
    if ma is not None and mb is None and "--한사람" in a: mb = np.zeros_like(ma)
    if ma is not None and mb is not None:                              # 가림판이 있으면 (영상: 카메라가 옆으로 돌아 가운데 나눔이 안 맞음) 사람 모양대로
        A3, B3 = ma[..., None], mb[..., None]
        out = ia * (1 - B3) + ib * B3; bg = ib * (1 - A3) * (1 - B3) + ib * A3 + ia * B3
        m = ((np.maximum(ma, mb) > 0.5)).astype(np.uint8)
    else:
        d = np.abs(ia - ib).max(2); d = cv2.GaussianBlur(d, (0, 0), 1.0)
        m = (d > 0.05).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    n_, lab, st, _ = cv2.connectedComponentsWithStats(m)                # 작은 얼룩(빛 잡음 차이)은 버림
    keep = np.zeros_like(m)
    for i in range(1, n_):
        if st[i, cv2.CC_STAT_AREA] > h * w * 0.002: keep[lab == i] = 1
    M = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 0.8)          # 윤곽 1px 부드럽게
    out = bg * (1 - M[..., None]) + out * M[..., None]
    if keep.any():
        ring = (cv2.dilate(keep, np.ones((31, 31), np.uint8)) - keep).astype(bool)
        if CM > 0 and ring.any():                                       # 색감 맞춤: 사람 평균색을 둘레 배경 평균색 쪽으로 조금
            pm, rm = out[keep.astype(bool)].mean(0), bg[ring].mean(0)
            gain = (rm / np.maximum(rm.mean(), 1e-4)) / (pm / np.maximum(pm.mean(), 1e-4)); gain = 1 + (gain - 1) * CM
            out = out * (1 + (gain[None, None, :] - 1) * M[..., None])
        inner = np.clip(M - cv2.GaussianBlur(cv2.erode(keep, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 3.0), 0, 1)   # 윤곽 안쪽 띠
        inner = cv2.GaussianBlur(inner, (0, 0), 1.5) / max(inner.max(), 1e-4)
        wrapc = cv2.GaussianBlur(bg, (0, 0), 9)
        out = out + (1 - out) * wrapc * (WRAP * inner)[..., None]       # 배경 빛이 윤곽으로 스며듦 (스크린 섞기)
        haze = cv2.GaussianBlur(bg, (0, 0), 25)
        out = out * (1 - HAZE * M[..., None]) + haze * (HAZE * M[..., None])
    if GR > 0:
        g = np.random.default_rng(seed).normal(0, GR / 255, (h, w, 1)).astype(np.float32); out = out + cv2.GaussianBlur(g, (0, 0), 0.6)[..., None]
    cv2.imwrite(po, np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8))

if os.path.isdir(A):
    os.makedirs(O, exist_ok=True); n = 0
    for f in sorted(os.listdir(A)):
        if f.endswith(".png") and f.startswith("f") and os.path.exists(os.path.join(B, f)):
            mf = "m" + f[1:]; one(os.path.join(A, f), os.path.join(B, f), os.path.join(O, f), n, amask(os.path.join(A, mf)), amask(os.path.join(B, mf))); n += 1
    print(f"→ {O} ({n}장)")
else:
    one(A, B, O); print("→", O)
