"""옷만 그린 시트(사람 없음)의 몸 비율을 MakeHuman 몸에 맞게 위아래로 늘이고 줄임 (사용자 2026-12-15 앵커 정장 6벌)

AI 가 그린 옷 시트는 윗몸이 길고 다리가 짧은 등 실제 몸 비율과 달라, 한 배율로 맞추면 윗옷이 짧고 바지가 아래로 밀렸음
(허리·엉덩이 맨살이 드러남). 그림의 높이 기준점(옷깃 맨 위·윗옷 밑단·하의 끝)을 몸의 높이(m)에 맞춰 구간마다 늘이고 줄인
새 그림을 만들고, 그림옷_만들기.py 설정(키선·손목·밑단 줄)을 새 그림 좌표로 고쳐 씀.

  python 실사3D/옷그림_비율맞춤.py <폴더> --키 1.80 --앞 46:1.55,875:0.80,1622:0.0 --뒤 50:1.55,870:0.80,1620:0.0 [--가로 1105]
    · <폴더>/원본.png·가면.png·뒤원본.png·뒤가면.png → 원본_맞춤.png … (높이 1m = 1000픽셀, 머리 꼭대기가 y=50)
    · 기준점 = 그림 y:몸 높이(m). 첫·끝 기준점 밖은 그 구간 배율로 늘여 씀
    · --가로 = 원래 그림의 가로 픽셀/m (없으면 첫 두 기준점 사이 배율) → 가로도 1000픽셀/m 로
    · 설정.json 의 그림·가면·키선·손목·윗옷 밑단·깃·치마/몸옷 줄을 새 좌표로 바꿔 설정_맞춤.json 으로 저장
"""
import sys, os, json
import numpy as np
from PIL import Image

a = sys.argv[1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
D = a[0]; H = float(opt("--키", 1.65)); PPM = 1000.0; PAD = 50
def anchors(s): return sorted([(float(y), float(h)) for y, h in (p.split(":") for p in s.split(","))])
AF, AB = anchors(opt("--앞")), anchors(opt("--뒤", opt("--앞")))

def h_of(y, A):
    """그림 y → 몸 높이(m), 구간마다 직선, 밖은 끝 구간 배율로"""
    ys = [p[0] for p in A]; hs = [p[1] for p in A]
    if y <= ys[0]: i = 0
    elif y >= ys[-1]: i = len(ys) - 2
    else: i = max(j for j in range(len(ys) - 1) if ys[j] <= y)
    t = (y - ys[i]) / (ys[i + 1] - ys[i]); return hs[i] + t * (hs[i + 1] - hs[i])
def y_of(h, A):
    """몸 높이 → 원래 그림 y (h_of 의 거꾸로)"""
    ys = [p[0] for p in A]; hs = [p[1] for p in A]
    if h >= hs[0]: i = 0
    elif h <= hs[-1]: i = len(ys) - 2
    else: i = max(j for j in range(len(ys) - 1) if hs[j] >= h)
    t = (h - hs[i]) / (hs[i + 1] - hs[i]); return ys[i] + t * (ys[i + 1] - ys[i])
def new_y(y, A): return PAD + (H - h_of(y, A)) * PPM

def warp(img, A, xs_ppm, resample):
    W0, H0 = img.size
    NW = int(round(W0 * PPM / xs_ppm)); NH = int(PAD * 2 + H * PPM)
    rows = np.array([y_of(H - (yy - PAD) / PPM, A) for yy in range(NH)])
    arr = np.asarray(img); out = np.zeros((NH, NW) + arr.shape[2:], arr.dtype)
    if arr.ndim == 3: out[:] = arr[0, 0]   # 바탕색(왼쪽 위 점)
    xs = np.clip((np.arange(NW) * xs_ppm / PPM).round().astype(int), 0, W0 - 1)
    ok = (rows >= 0) & (rows <= H0 - 1)
    if resample == "near":
        ri = np.clip(rows.round().astype(int), 0, H0 - 1)
        out[ok] = arr[ri[ok]][:, xs]
    else:   # 줄 사이를 섞음(그림)
        r0 = np.clip(np.floor(rows).astype(int), 0, H0 - 1); r1 = np.clip(r0 + 1, 0, H0 - 1); f = (rows - r0)[:, None, None]
        m = (arr[r0][:, xs].astype(float) * (1 - f) + arr[r1][:, xs].astype(float) * f).astype(arr.dtype)
        out[ok] = m[ok]
    return Image.fromarray(out)

def xppm(A): return abs(A[1][0] - A[0][0]) / abs(A[0][1] - A[1][1])
XF = float(opt("--가로", xppm(AF))); XB = float(opt("--가로", xppm(AB)))
for name, A, X in (("원본", AF, XF), ("뒤원본", AB, XB)):
    warp(Image.open(os.path.join(D, name + ".png")).convert("RGB"), A, X, "lin").save(os.path.join(D, name + "_맞춤.png"))
for name, A, X in (("가면", AF, XF), ("뒤가면", AB, XB)):
    warp(Image.open(os.path.join(D, name + ".png")).convert("L"), A, X, "near").save(os.path.join(D, name + "_맞춤.png"))

# 옷 바깥(흰 배경)을 가장 가까운 옷 색으로 채움 — 몸이 그림 옷보다 조금 넓은 곳(어깨 위 등)이 흰 배경을 집어 흰 얼룩이 났음
from scipy import ndimage
for name, mk in (("원본", "가면"), ("뒤원본", "뒤가면")):
    im = np.array(Image.open(os.path.join(D, name + "_맞춤.png")).convert("RGB")); m = np.array(Image.open(os.path.join(D, mk + "_맞춤.png"))) > 128
    m = ndimage.binary_erosion(m, iterations=3)   # 가장자리 한두 줄은 배경과 섞인 색이라 빼고
    _, (iy, ix) = ndimage.distance_transform_edt(~m, return_indices=True)
    Image.fromarray(im[iy, ix]).save(os.path.join(D, name + "_맞춤.png"))

C = json.load(open(os.path.join(D, "설정.json"), encoding="utf-8"))
fy = lambda y: int(round(new_y(y, AF))); by = lambda y: int(round(new_y(y, AB)))
fx = lambda x: int(round(x * PPM / XF)); bx = lambda x: int(round(x * PPM / XB))
C.update({"그림": "원본_맞춤.png", "가면": "가면_맞춤.png", "뒤그림": "뒤원본_맞춤.png", "뒤가면": "뒤가면_맞춤.png",
          "키선": [PAD, int(PAD + H * PPM)], "키": H})
if C.get("손목"): C["손목"] = [[fx(x), fy(y)] for x, y in C["손목"]]
if C.get("뒤손목"): C["뒤손목"] = [[bx(x), by(y)] for x, y in C["뒤손목"]]
w = C.get("윗옷") or {}
for k in ("밑단", "깃"):
    if k in w: w[k] = fy(w[k])
if "뒤깃" in w: w["뒤깃"] = by(w["뒤깃"])
if w.get("깃V"): w["깃V"] = [[fx(x), fy(y)] for x, y in w["깃V"]]
s = C.get("치마") or {}
for k in ("위", "윗색", "밑단"):
    if k in s: s[k] = fy(s[k])
for m in C.get("몸옷", []):
    for k in ("위", "아래"):
        if k in m: m[k] = fy(m[k])
    if m.get("곧게자름"): m["곧게자름"] = [fy(y) for y in m["곧게자름"]]
C["비율맞춤"] = {"앞": AF, "뒤": AB, "가로": [XF, XB]}
json.dump(C, open(os.path.join(D, "설정_맞춤.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("맞춤 끝", D, "키선", C["키선"], "손목", C.get("손목"), "윗옷", w, "치마", s, [(m["이름"], m.get("곧게자름")) for m in C.get("몸옷", [])])
