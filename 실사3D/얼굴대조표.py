"""얼굴 대조표 — 샘플(AI) 얼굴 사진과 모델 정면 얼굴을 격자로 겹쳐 비교 (사용자 2026-12-14 '대조표도 그리드표시해서' ·
   '눈이나 턱 등 더 세부적으로 그리드를 만들어서 해야 계산이 쉬울것같아' · '중앙에서 각 시작점과의 형태곡선이 일치하게' · '위아래 입술 두께도')
   ① 전체: 두 얼굴을 두 눈동자 사이가 같게 맞춰 가로선(눈썹·눈·코끝·코 밑·입술·턱)·세로선(눈끝·콧볼·입꼬리·턱선)을 긋고 겹쳐 봄
   ② 부위별 확대(눈썹은 털 부분을 직접 찾아 윗선·아랫선, 눈은 윗눈꺼풀 꼭대기 표시 · 코·입·턱선): 그 부위의 기준점 두 개(예: 눈 안쪽 끝·바깥 끝)를 같은 자리에 맞추고 10×10 격자 위에
      사진 윤곽(빨강)과 모델 윤곽(파랑)을 겹침 → 점마다 어긋난 양(부위 폭에 대한 %)과 평균을 적음
   얼굴 점 = MediaPipe FaceLandmarker 478점(Apache-2.0, 실사3D/얼굴피부/점찾기.py 가 만든 <그림>.lm.npy)
   사용: .supertonic_venv/bin/python 실사3D/얼굴대조표.py <사진> <모델정면.png> <결과.jpg>
     모델 정면 만들기: .bpy_venv/bin/python -I 실사3D/얼굴피부/찍기.py -- <모델.blend> <폴더>   (→ <폴더>/model_front.png, 머리카락 숨김)
                      .mp_venv/bin/python -I 실사3D/얼굴피부/점찾기.py models/face_landmarker.task <폴더>/model_front.png <사진>"""
import sys, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
ph, mo, out = sys.argv[1:4]
FONT = "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"
F = ImageFont.truetype(FONT, 26); Fs = ImageFont.truetype(FONT, 19)
RED = (230, 50, 70); BLU = (30, 150, 235); CY = (60, 220, 240)

def load(f):
    return Image.open(f).convert("RGB"), np.load(f + ".lm.npy")[:, :2]

S = 700
def norm(im, L):          # 두 눈동자 사이를 S 의 27%, 눈 가운데를 (S/2, 0.42S) 에
    eL, eR = L[468], L[473]; s = S * 0.27 / np.linalg.norm(eR - eL); c = (eL + eR) / 2
    im2 = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS); ox, oy = c[0] * s - S / 2, c[1] * s - S * 0.42
    can = Image.new("RGB", (S, S), (40, 40, 40)); can.paste(im2, (int(-ox), int(-oy))); return can, L * s - [ox, oy]
P, LP = norm(*load(ph)); M, LM = norm(*load(mo))
import os
_nl = os.path.join(os.path.dirname(mo), "model_front_nolash.png")     # 찍기.py --속눈썹숨김 으로 찍은 그림(같은 카메라)
MN = norm(Image.open(_nl).convert("RGB"), np.load(mo + ".lm.npy")[:, :2])[0] if os.path.exists(_nl) else None
_em = os.path.join(os.path.dirname(mo), "model_front_eyemask.png")   # 찍기.py --눈마스크: 눈알만 흰색 = 눈 뜬 모양 그대로 (눈 기준, 2026-12-15)
MK = norm(Image.open(_em).convert("RGB"), np.load(mo + ".lm.npy")[:, :2])[0] if os.path.exists(_em) else None
if MK is not None and MN is None: MN = M

from scipy import ndimage

def drawing_eye(im, L, side):
    """선 그림(흑백 스케치) 샘플의 눈 뜬 곳 = 눈꺼풀 선 안쪽의 흰 곳 + 눈동자 — 모델(흰자+눈동자 오리기)과 같은 기준으로 재려고.
       선 그림에선 점 찾기가 굵은 속눈썹 선·눈꼬리 날개까지 눈으로 잡아 눈이 길게 나옴 (사용자 2026-12-15 '기준을 만들어야겠어')"""
    import cv2
    g = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2GRAY).astype(float); D = np.linalg.norm(L[473] - L[468])
    ic = L[468 if side == 0 else 473]; x0 = int(ic[0] - 0.42 * D); x1 = int(ic[0] + 0.42 * D); y0 = int(ic[1] - 0.25 * D); y1 = int(ic[1] + 0.25 * D)
    Z = g[y0:y1, x0:x1]; rr = np.mean([np.linalg.norm(L[k] - ic) for k in ((469, 470, 471, 472) if side == 0 else (474, 475, 476, 477))])
    yy, xx = np.mgrid[y0:y1, x0:x1]; disk = (xx - ic[0]) ** 2 + (yy - ic[1]) ** 2 < (rr * 1.05) ** 2
    light = (Z > 170) & ~disk
    lab_, n = ndimage.label(light)
    keep = set()
    for dx in (-1.6, -1.3, 1.3, 1.6):                          # 눈동자 양옆 흰자 자리에서 시작
        px, py = int(ic[0] + dx * rr) - x0, int(ic[1]) - y0
        if 0 <= px < Z.shape[1] and lab_[py, px]: keep.add(lab_[py, px])
    m = np.isin(lab_, list(keep))
    if not keep or m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any(): return None     # 선이 열려 바깥으로 샘 → 점 찾기로
    m = ndimage.binary_fill_holes(m | disk)
    m = ndimage.binary_opening(m, iterations=1)
    lab_, n = ndimage.label(m); m = lab_ == 1 + np.argmax(ndimage.sum(m, lab_, range(1, n + 1)))
    # 눈동자 원이 눈꺼풀 선 밖으로 나온 곳은 뺌(위·아래 선에 가려진 부분)
    cols = [x for x in range(m.shape[1]) if m[:, x].any()]
    top = np.array([(x0 + x, y0 + np.nonzero(m[:, x])[0].min()) for x in cols], float); bot = np.array([(x0 + x, y0 + np.nonzero(m[:, x])[0].max() + 1) for x in cols], float)
    return top, bot

def is_drawing(im):
    a = np.asarray(im.convert("HSV")).astype(float)
    return float(np.median(a[..., 1])) < 12
PDRAW = is_drawing(P)
def brow_edges(im, L, side):
    """눈썹 점(MediaPipe)은 눈썹뼈를 따라가 실제 털과 어긋남 → 눈 위 어두운 털 부분을 직접 찾아 윗선·아랫선(x마다)을 돌려줌"""
    g = np.asarray(im.convert("L")).astype(float); D = np.linalg.norm(L[473] - L[468])
    bi = [70, 63, 105, 66, 107, 46, 53, 52, 65, 55] if side == 0 else [336, 296, 334, 293, 300, 285, 295, 282, 283, 276]
    ei = [33, 246, 161, 160, 159, 158, 157, 173, 133] if side == 0 else [362, 398, 384, 385, 386, 387, 388, 466, 263]
    B = L[bi]; Ey = L[ei][:, 1].min()
    x0 = int(B[:, 0].min() - 0.12 * D); x1 = int(B[:, 0].max() + 0.12 * D)
    y0 = int(B[:, 1].min() - 0.22 * D); y1 = int(Ey - 0.06 * D)
    R = g[y0:y1, x0:x1]; sk = np.percentile(R, 75); thr = sk - max(18, 0.5 * (sk - np.percentile(R, 5)))
    m = ndimage.binary_closing(ndimage.binary_opening(R < thr, iterations=1), iterations=2)
    lab, n = ndimage.label(m)
    if n == 0: return None
    m = lab == (1 + np.argmax(ndimage.sum(m, lab, range(1, n + 1))))
    xs = [x for x in range(m.shape[1]) if m[:, x].sum() >= 2]
    top = np.array([(x0 + x, y0 + np.nonzero(m[:, x])[0].min()) for x in xs], float)
    bot = np.array([(x0 + x, y0 + np.nonzero(m[:, x])[0].max()) for x in xs], float)
    k = 5; sm = lambda a: np.c_[a[:, 0], np.convolve(np.pad(a[:, 1], k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), "valid")]
    return sm(top), sm(bot)

def eye_mask(L, side):
    """눈 마스크 그림(눈알만 흰색)에서 그 눈의 윗선·아랫선"""
    D = np.linalg.norm(L[473] - L[468]); ic = L[468 if side == 0 else 473]
    x0 = int(ic[0] - 0.45 * D); x1 = int(ic[0] + 0.45 * D); y0 = int(ic[1] - 0.25 * D); y1 = int(ic[1] + 0.25 * D)
    m = np.asarray(MK)[y0:y1, x0:x1, 0] > 128
    lab_, n = ndimage.label(m); m = lab_ == 1 + np.argmax(ndimage.sum(m, lab_, range(1, n + 1)))
    xs = [x for x in range(m.shape[1]) if m[:, x].any()]
    return (np.array([(x0 + x, y0 + np.nonzero(m[:, x])[0].min()) for x in xs], float), np.array([(x0 + x, y0 + np.nonzero(m[:, x])[0].max() + 1) for x in xs], float))

def eye_pixels(im, L, side):
    if MK is not None: return eye_mask(L, side)
    """속눈썹 숨긴 모델 그림에서 눈 뜬 곳(흰자+눈동자)을 바로 오려 윗선·아랫선을 돌려줌 — 3D 그림에선 점 찾기가 눈 끝을 엉뚱하게 잡음"""
    import cv2
    lab = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2LAB).astype(float); D = np.linalg.norm(L[473] - L[468])
    ic = L[468 if side == 0 else 473]; x0 = int(ic[0] - 0.42 * D); x1 = int(ic[0] + 0.42 * D); y0 = int(ic[1] - 0.25 * D); y1 = int(ic[1] + 0.25 * D)
    Z = lab[y0:y1, x0:x1]; sk = np.median(np.concatenate([Z[:4].reshape(-1, 3), Z[-4:].reshape(-1, 3)]), 0)
    ch = np.hypot(Z[..., 1] - 128, Z[..., 2] - 128); skc = np.hypot(sk[1] - 128, sk[2] - 128)
    sc = (ch < skc * 0.6) & (Z[..., 0] > sk[0] * 0.5)                       # 흰자: 색기 적고 밝음 (눈화장 그늘은 색기가 있어 빠짐)
    rr = np.mean([np.linalg.norm(L[k] - ic) for k in ((469, 470, 471, 472) if side == 0 else (474, 475, 476, 477))])
    yy, xx = np.mgrid[y0:y1, x0:x1]; disk = (xx - ic[0]) ** 2 + (yy - ic[1]) ** 2 < (rr * 1.08) ** 2
    m = ndimage.binary_opening(sc, iterations=1) | (disk & (Z[..., 0] < sk[0] - 30))   # + 눈동자 원 안의 어두운 곳
    lab_, n = ndimage.label(m)
    keep = []                                                    # 눈동자 둘레(가로 2.6배·세로 1.1배 반지름 안)에 가운데가 있는 덩어리 = 흰자 조각들
    for k, cm_ in enumerate(ndimage.center_of_mass(m, lab_, range(1, n + 1)), 1):
        if (lab_ == k).sum() >= 6 and abs(cm_[1] + x0 - ic[0]) < 2.6 * rr and abs(cm_[0] + y0 - ic[1]) < 1.1 * rr: keep.append(k)
    m = np.isin(lab_, keep) | (disk & (Z[..., 0] < sk[0] - 30))
    m = ndimage.binary_fill_holes(ndimage.binary_closing(m, iterations=3))
    lab_, n = ndimage.label(m); m = lab_ == 1 + np.argmax(ndimage.sum(m, lab_, range(1, n + 1)))
    xs = [x for x in range(m.shape[1]) if m[:, x].any()]
    top = np.array([(x0 + x, y0 + np.nonzero(m[:, x])[0].min()) for x in xs], float); bot = np.array([(x0 + x, y0 + np.nonzero(m[:, x])[0].max() + 1) for x in xs], float)
    return top, bot

def smooth(pts, n=12):    # 점 사이를 부드러운 곡선으로(Catmull-Rom) — 꼭짓점이 점 자리에 꺾여 보이지 않게
    pts = np.asarray(pts, float); P_ = np.vstack([pts[0], pts, pts[-1]]); out = []
    for i in range(1, len(P_) - 2):
        p0, p1, p2, p3 = P_[i - 1], P_[i], P_[i + 1], P_[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1]); return np.array(out)

# ── ① 전체 격자
ROWS = [("눈썹", [70, 63, 105, 66, 107, 336, 296, 334, 293, 300]), ("눈", [468, 473]), ("코끝", [1]), ("코 밑", [2]),
        ("윗입술 위", [0]), ("입", [13, 14]), ("아랫입술 밑", [17]), ("턱", [152])]
COLS = [("눈 바깥", [33], [263]), ("눈 안쪽", [133], [362]), ("콧볼", [64], [294]), ("입꼬리", [61], [291]), ("턱선", [172], [397])]
def lines(L):
    return {n: L[i][:, 1].mean() for n, i in ROWS}, {n: (L[a][:, 0].mean(), L[b][:, 0].mean()) for n, a, b in COLS}
rp, cp = lines(LP); rm, cm = lines(LM)
def draw(img, r, c, col, dash=False, lab=True):
    d = ImageDraw.Draw(img)
    def seg(p, q):
        if not dash: d.line([p, q], fill=col, width=2); return
        n = int(max(abs(q[0] - p[0]), abs(q[1] - p[1])) / 7)
        for k in range(0, n, 2): d.line([(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n), (p[0] + (q[0] - p[0]) * (k + 1) / n, p[1] + (q[1] - p[1]) * (k + 1) / n)], fill=col, width=2)
    for n, y in r.items():
        seg((0, y), (S, y))
        if lab: d.text((6, y - 22), n, fill=col, font=Fs)
    for n, (a, b) in c.items(): seg((a, 0), (a, S)); seg((b, 0), (b, S))
A = P.copy(); draw(A, rp, cp, RED)
B = M.copy(); draw(B, rm, cm, CY)
C = Image.blend(P, M, 0.5); draw(C, rp, cp, RED, lab=False); draw(C, rm, cm, CY, dash=True)
fh = rp["턱"] - rp["눈썹"]
items = [f"{n} 높이 {100 * (rm[n] - rp[n]) / fh:+.1f}%" for n, _ in ROWS]
tp, tm = rp["입"] - rp["윗입술 위"], rm["입"] - rm["윗입술 위"]; items.append(f"윗입술 두께 {100 * (tm - tp) / tp:+.0f}% (사진 {100 * tp / fh:.1f}·모델 {100 * tm / fh:.1f})")
bp, bm = rp["아랫입술 밑"] - rp["입"], rm["아랫입술 밑"] - rm["입"]; items.append(f"아랫입술 두께 {100 * (bm - bp) / bp:+.0f}% (사진 {100 * bp / fh:.1f}·모델 {100 * bm / fh:.1f})")
for nm, (i, j) in (("오른눈 가로(눈 크기)", (33, 133)), ("왼눈 가로(눈 크기)", (362, 263))):
    wp, wm = np.linalg.norm(LP[i] - LP[j]), np.linalg.norm(LM[i] - LM[j]); items.append(f"{nm} {100 * (wm - wp) / wp:+.1f}% (사진 {100 * wp / fh:.1f}·모델 {100 * wm / fh:.1f})")
for n, _, _ in COLS:
    wp, wm = cp[n][1] - cp[n][0], cm[n][1] - cm[n][0]; items.append(f"{n} 폭 {100 * (wm - wp) / fh:+.1f}%")
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109, 10]
def oval_w(L, y):          # 얼굴 테두리(점 찾기 윤곽)가 가로줄 y 와 만나는 두 곳 사이 폭
    xs = []
    for a_, b_ in zip(OVAL[:-1], OVAL[1:]):
        (x1, y1), (x2, y2) = L[a_], L[b_]
        if (y1 - y) * (y2 - y) <= 0 and y1 != y2: xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
    return (max(xs) - min(xs)) if len(xs) >= 2 else None
for nm, f_ in (("얼굴 폭(눈 높이)", lambda L: (L[468][1] + L[473][1]) / 2), ("얼굴 폭(코끝 높이)", lambda L: L[1][1]),
               ("얼굴 폭(입 높이)", lambda L: L[13][1]), ("얼굴 폭(입~턱 가운데)", lambda L: (L[13][1] + L[152][1]) / 2)):
    wp, wm = oval_w(LP, f_(LP)), oval_w(LM, f_(LM))
    if wp and wm: items.append(f"{nm} {100 * (wm - wp) / wp:+.1f}% (사진 {wp / np.linalg.norm(LP[473] - LP[468]):.2f}·모델 {wm / np.linalg.norm(LM[473] - LM[468]):.2f}배)")

# ── ② 부위별 확대 격자
REG = [  # 이름, 윤곽 점 묶음들, 기준점 두 개(같은 자리에 맞춤), 기준선이 놓일 높이(그림 높이 비율), 기준 두 점 사이가 차지하는 폭 비율
    ("오른눈", [[33, 246, 161, 160, 159, 158, 157, 173, 133], [33, 7, 163, 144, 145, 153, 154, 155, 133]], (33, 133), 0.5, 0.6),
    ("왼눈", [[362, 398, 384, 385, 386, 387, 388, 466, 263], [362, 382, 381, 380, 374, 373, 390, 249, 263]], (362, 263), 0.5, 0.6),
    ("오른 눈썹(두 눈동자 기준)", "BROW0", (33, 133), 0.85, 0.5),
    ("왼 눈썹(두 눈동자 기준)", "BROW1", (362, 263), 0.85, 0.5),
    ("코(눈 안쪽 끝 기준)", [[6, 197, 195, 5, 4, 1], [129, 64, 98, 97, 2, 326, 327, 294, 358], [48, 115, 220], [278, 344, 440]], (133, 362), 0.12, 0.32),
    ("입(입꼬리 기준)", [[61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291], [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291],
                      [78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308], [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308]], (61, 291), 0.45, 0.6),
    ("턱선(두 눈 기준)", [[234, 93, 132, 58, 172, 136, 150, 149, 176, 148, 152, 377, 400, 378, 379, 365, 397, 288, 361, 323, 454]], (468, 473), 0.08, 0.36),
]
PW, PH = 640, 420; N = 10
def panel(nm, groups, ref, ay, span):
    a_p, b_p = LP[ref[0]], LP[ref[1]]; a_m, b_m = LM[ref[0]], LM[ref[1]]
    def T(L, a, b):       # 기준 두 점 → 그림의 (W(0.5-span/2), 기준 y) · (W(0.5+span/2), 기준 y)
        v = b - a; ln = np.linalg.norm(v); ux = v / ln; uy = np.array([-ux[1], ux[0]]); s = PW * span / ln
        y0 = PH * ay
        return lambda p: (PW * (0.5 - span / 2) + np.dot(p - a, ux) * s, y0 + np.dot(p - a, uy) * s), s
    tp_, sp = T(LP, a_p, b_p); tm_, sm = T(LM, a_m, b_m)
    EYE = nm in ("오른눈", "왼눈") and MN is not None
    if EYE or isinstance(groups, str): tm_ = tp_                                          # 눈: 모델 눈 끝 점이 틀릴 수 있어 두 눈동자로 맞춘 자리 그대로 겹침
    # 사진 조각을 같은 변환으로 펴서 바탕에
    v = b_p - a_p; ln = np.linalg.norm(v); ux = v / ln; uy = np.array([-ux[1], ux[0]])
    x0, y0_ = tp_(a_p)
    inv = []   # 그림 픽셀 → 사진 픽셀 (어파인)
    A_ = np.array([[ux[0], uy[0]], [ux[1], uy[1]]]) / sp
    off = a_p - A_ @ np.array([x0, y0_])
    bg = P.transform((PW, PH), Image.AFFINE, (A_[0, 0], A_[0, 1], off[0], A_[1, 0], A_[1, 1], off[1]), Image.BILINEAR)
    bg = Image.blend(bg, Image.new("RGB", (PW, PH), (245, 245, 245)), 0.35)
    d = ImageDraw.Draw(bg)
    for k in range(N + 1):                                     # 10×10 격자 (기준 두 점 사이를 기준으로)
        gx = PW * (0.5 - span / 2) + PW * span * k / N
        d.line([(gx, 0), (gx, PH)], fill=(170, 170, 170) if k % 5 else (110, 110, 110), width=1)
    step = PW * span / N; yc = y0_
    for k in range(-30, 31):
        gy = yc + step * k
        if 0 <= gy <= PH: d.line([(0, gy), (PW, gy)], fill=(170, 170, 170) if k % 5 else (110, 110, 110), width=1)
    errs = []; notes = []
    def dash(d, pts, col, w=3):
        for j in range(0, len(pts) - 1, 2): d.line([tuple(pts[j]), tuple(pts[j + 1])], fill=col, width=w)
    def mark(d, q, col):      # 가장 높은 점 표시(세모 + 가로선)
        x, y = q; d.line([(x - 40, y), (x + 40, y)], fill=col, width=2); d.polygon([(x, y - 2), (x - 9, y - 16), (x + 9, y - 16)], fill=col)
    W_ = PW * span
    if isinstance(groups, str):                                 # 눈썹: 털 부분을 직접 찾은 윗선·아랫선
        side = int(groups[-1]); bp = brow_edges(P, LP, side); bm = brow_edges(M, LM, side)
        cp = [np.array([tp_(q) for q in e]) for e in bp]; cm = [np.array([tm_(q) for q in e]) for e in bm]
        for e in cp: d.line([tuple(q) for q in e], fill=RED, width=3)
        for e in cm: dash(d, e, BLU)
        lo = max(cp[0][:, 0].min(), cm[0][:, 0].min()); hi = min(cp[0][:, 0].max(), cm[0][:, 0].max())
        xs_ = np.linspace(lo, hi, 11)
        for e_p, e_m in zip(cp, cm):
            yp = np.interp(xs_, *e_p[np.argsort(e_p[:, 0])].T); ym = np.interp(xs_, *e_m[np.argsort(e_m[:, 0])].T)
            errs += [np.array([0, (b - a) / W_ * 100]) for a, b in zip(yp, ym)]
        pk_p = cp[0][np.argmin(cp[0][:, 1])]; pk_m = cm[0][np.argmin(cm[0][:, 1])]; mark(d, pk_p, RED); mark(d, pk_m, BLU)
        inn = lambda e: e[:, 0].max() if side == 0 else e[:, 0].min(); out_ = lambda e: e[:, 0].min() if side == 0 else e[:, 0].max()
        thick = lambda c: float(np.median(c[1][:, 1] - c[0][:, 1]))
        sg = 1 if side == 0 else -1
        notes = [f"꼭대기 높이 {(pk_m[1]-pk_p[1])/W_*100:+.1f}%(+ = 모델이 낮음) · 꼭대기 자리 {sg*(pk_m[0]-pk_p[0])/W_*100:+.0f}%(+ = 코 쪽)",
                 f"시작점 {sg*(inn(cm[0])-inn(cp[0]))/W_*100:+.0f}%(+ = 코 쪽으로 더 들어감) · 끝점 {sg*(out_(cp[0])-out_(cm[0]))/W_*100:+.0f}%(+ = 더 김) · 폭 사진 {thick(cp)/W_*100:.0f}·모델 {thick(cm)/W_*100:.0f}"]
        groups = []
    if EYE:                                                     # 사진 = 점 찾기 윤곽(사진에선 정확), 모델 = 그림에서 오린 윤곽
        side = 0 if nm == "오른눈" else 1
        pt = smooth([tp_(LP[i]) for i in groups[0]]); pb = smooth([tp_(LP[i]) for i in groups[1]])
        de = drawing_eye(P, LP, side) if PDRAW else None
        if de is not None:                                     # 선 그림: 점 찾기 대신 선 안쪽 흰 곳(모델과 같은 기준)
            pt, pb = [np.array([tp_(q) for q in e]) for e in de]; k_ = 3
            pt = np.c_[pt[:, 0], np.convolve(np.pad(pt[:, 1], k_, mode="edge"), np.ones(2 * k_ + 1) / (2 * k_ + 1), "valid")]
            pb = np.c_[pb[:, 0], np.convolve(np.pad(pb[:, 1], k_, mode="edge"), np.ones(2 * k_ + 1) / (2 * k_ + 1), "valid")]
        mt, mb = [np.array([tm_(q) for q in e]) for e in eye_pixels(MN, LM, side)]
        k = 3; sm1 = lambda a: np.c_[a[:, 0], np.convolve(np.pad(a[:, 1], k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), "valid")]
        mt, mb = sm1(mt), sm1(mb)
        for e in (pt, pb): d.line([tuple(q) for q in e], fill=RED, width=3)
        for e in (mt, mb): dash(d, e, BLU)
        kp = pt[np.argmin(pt[:, 1])]; km = mt[np.argmin(mt[:, 1])]; mark(d, kp, RED); mark(d, km, BLU)
        pw = pt[:, 0].max() - pt[:, 0].min(); mw = mt[:, 0].max() - mt[:, 0].min()
        ph_ = (pb[:, 1].max() - pt[:, 1].min()); mh_ = (mb[:, 1].max() - mt[:, 1].min())
        xs_ = np.linspace(max(pt[:, 0].min(), mt[:, 0].min()), min(pt[:, 0].max(), mt[:, 0].max()), 11)
        for a_, b_ in ((pt, mt), (pb, mb)):
            ya = np.interp(xs_, *a_[np.argsort(a_[:, 0])].T); yb = np.interp(xs_, *b_[np.argsort(b_[:, 0])].T)
            errs += [np.array([0, (y2 - y1) / W_ * 100]) for y1, y2 in zip(ya, yb)]
        inn = (lambda e: e[:, 0].max()) if side == 0 else (lambda e: e[:, 0].min()); out_ = (lambda e: e[:, 0].min()) if side == 0 else (lambda e: e[:, 0].max())
        sg = 1 if side == 0 else -1
        notes = [f"눈 폭 사진 {pw/W_*100:.0f}·모델 {mw/W_*100:.0f} · 높이 사진 {ph_/W_*100:.0f}·모델 {mh_/W_*100:.0f} (높이÷폭 {ph_/pw:.2f}·{mh_/mw:.2f})",
                 f"안쪽 끝 {sg*(inn(pt)-inn(mt))/W_*100:+.0f}% · 바깥 끝 {sg*(out_(mt)-out_(pt))/W_*100:+.0f}% (+ = 모델이 짧음) · 꼭대기 높이 {(km[1]-kp[1])/W_*100:+.1f}%"]
        groups = []
    for gi, g in enumerate(groups):
        pp = [tp_(LP[i]) for i in g]; mm = [tm_(LM[i]) for i in g]
        sp_ = smooth(pp); sm_ = smooth(mm)
        d.line([tuple(q) for q in sp_], fill=RED, width=3); dash(d, sm_, BLU)
        for q in mm: d.ellipse([q[0] - 3, q[1] - 3, q[0] + 3, q[1] + 3], outline=BLU, width=2)
        if nm in ("오른눈", "왼눈") and gi == 0:          # 윗눈꺼풀 가장 높은 점 → 그 자리 기준으로 비교
            kp = sp_[np.argmin(sp_[:, 1])]; km = sm_[np.argmin(sm_[:, 1])]; mark(d, kp, RED); mark(d, km, BLU)
            x_in = tp_(LP[ref[1]])[0]
            notes = [f"꼭대기 높이 {(km[1]-kp[1])/W_*100:+.1f}% · 꼭대기 자리(눈 안쪽 끝에서) 사진 {abs(x_in-kp[0])/W_*100:.0f}%·모델 {abs(x_in-km[0])/W_*100:.0f}%"]
        errs += [np.subtract(m_, p_) / (PW * span) * 100 for p_, m_ in zip(pp, mm)]
    E = np.array(errs); mean = np.abs(E).mean(0); worst = np.abs(E).max()
    d.rectangle([0, 0, PW, 30], fill=(25, 25, 28)); d.text((8, 3), f"{nm}  평균 어긋남 가로 {mean[0]:.1f}%·세로 {mean[1]:.1f}% (최대 {worst:.1f}%)", fill=(255, 230, 140), font=Fs)
    for k, t in enumerate(notes):
        d.rectangle([0, PH - 28 * (len(notes) - k), PW, PH - 28 * (len(notes) - k - 1)], fill=(25, 25, 28)); d.text((8, PH - 28 * (len(notes) - k) + 3), t, fill=(255, 230, 140), font=Fs)
    return bg, (nm, mean, E, notes)
pans = [panel(*r) for r in REG]

H = S + 60; cols = 3; prow = (len(pans) + cols - 1) // cols
o = Image.new("RGB", (S * 3, H + 50 + 44 * ((len(items) + 2) // 3) + 40 + prow * (PH + 20)), (25, 25, 28)); d = ImageDraw.Draw(o)
for k, (im, t) in enumerate([(A, "샘플 사진 (빨간 선)"), (B, "모델 (파란 선)"), (C, "겹쳐 보기 (빨강=사진, 파랑 점선=모델)")]):
    o.paste(im, (k * S, 60)); d.text((k * S + 12, 16), t, fill=(255, 230, 140), font=F)
y = H + 10; d.text((12, y), "차이 (두 눈동자 사이를 같게 맞춘 뒤 눈썹~턱 길이에 대한 %, + = 모델이 아래·넓음 · 3% 넘으면 주황)", fill=(230, 230, 230), font=F); y += 44
for i, t in enumerate(items):
    v = abs(float([w for w in t.split() if w.endswith("%")][0][:-1]))
    d.text((12 + (i % 3) * S, y + (i // 3) * 44), t, fill=(255, 255, 255) if v < 3 else (255, 150, 120), font=F)
y += 44 * ((len(items) + 2) // 3) + 10
d.text((12, y), "부위별 확대 — 10칸 격자 = 기준 두 점 사이를 10등분 · 빨강 = 사진 윤곽, 파랑 점선 = 모델 윤곽", fill=(255, 230, 140), font=F); y += 40
for k, (im, _) in enumerate(pans):
    o.paste(im, (20 + (k % cols) * (PW + 60), y + (k // cols) * (PH + 20)))
o.save(out, quality=90)
print("\n".join(items))
for _, (nm, mean, E, nt) in pans: print(f"{nm}: 평균 가로 {mean[0]:.1f}% 세로 {mean[1]:.1f}%  " + " / ".join(nt))
json.dump({"items": items, "부위": {nm: {"가로": round(float(m[0]), 2), "세로": round(float(m[1]), 2), "메모": nt} for _, (nm, m, _, nt) in pans}},
          open(out.rsplit(".", 1)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
