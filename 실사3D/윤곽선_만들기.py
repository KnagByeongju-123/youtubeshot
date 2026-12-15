"""사진 → 얼굴 윤곽선 그림 (사용자 2026-12-15 '사진을 주면 윤곽선을 먼저만들고 그것을 기준으로 해야 확실히 될 것 같은데')
   선 그림(3·4번 모델)으로 맞췄을 때 잘 맞았음 → 사진도 먼저 같은 꼴의 선 그림으로 바꿔 '기준'으로 삼음:
   얼굴 점 478개(MediaPipe FaceLandmarker, Apache-2.0)로 얼굴 테두리·눈썹·눈·눈동자·코·입술 선 (+ 겹침 그림에만 사진 경계선(Canny) 머리·귀·목 바깥선, 노랑)
   결과: <폴더>/윤곽선.png(흰 바탕 검은 선 = 기준 그림, 얼굴대조표·샘플겹침·사진맞춤에 그대로 넣음)
         <폴더>/윤곽선_겹침.png(사진 위에 빨간 선 — 선이 사진과 맞는지 사람이 먼저 확인)
   사용: .mp_venv/bin/python -I 실사3D/윤곽선_만들기.py <사진> <폴더> [--크기 1024]
   선이 틀리면(머리카락에 가린 턱·웃어서 벌어진 입) 사용자가 고친 선 그림을 주면 그것을 기준으로 씀"""
import sys, os, numpy as np, cv2, mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
from mediapipe.tasks.python.vision import FaceLandmarksConnections as C
a = sys.argv[1:]; src, out = a[0], a[1]; os.makedirs(out, exist_ok=True)
SIZE = int(a[a.index("--크기") + 1]) if "--크기" in a else 1024
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
img = cv2.imread(src); h, w = img.shape[:2]; k = SIZE / max(h, w)
if k > 1: img = cv2.resize(img, (round(w * k), round(h * k)), interpolation=cv2.INTER_LANCZOS4)   # 작은 사진은 키워서 선을 매끄럽게
h, w = img.shape[:2]
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=os.path.join(ROOT, "models/face_landmarker.task")), num_faces=1))
r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))))
if not r.face_landmarks: print("얼굴 없음"); sys.stdout.flush(); os._exit(1)
P = np.array([[p.x * w, p.y * h] for p in r.face_landmarks[0]])
lw = max(2, round(w / 340))
def chains(conns):     # 연결 쌍 → 이어진 점 줄들
    adj = {}
    for c in conns: adj.setdefault(c.start, []).append(c.end); adj.setdefault(c.end, []).append(c.start)
    seen, out_ = set(), []
    for s in adj:
        if s in seen: continue
        st = [n for n in adj if len(adj[n]) == 1 and n not in seen]; s0 = st[0] if st else s
        ln = [s0]; seen.add(s0); cur = s0
        while True:
            nx = [n for n in adj[cur] if n not in seen]
            if not nx: break
            cur = nx[0]; ln.append(cur); seen.add(cur)
        if len(ln) > 1: out_.append(ln + ([ln[0]] if s0 in adj.get(ln[-1], []) and len(ln) > 2 else []))
    return out_
def smooth(pts, n=8):  # Catmull-Rom 으로 매끄럽게
    pts = np.asarray(pts, float); o = []
    for i in range(len(pts) - 1):
        p0 = pts[max(i - 1, 0)]; p1 = pts[i]; p2 = pts[i + 1]; p3 = pts[min(i + 2, len(pts) - 1)]
        for t in np.linspace(0, 1, n, endpoint=False):
            o.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    o.append(pts[-1]); return np.array(o)
line = np.full((h, w), 255, np.uint8); ref = np.zeros((h, w), bool)
# ① 사진 경계선: 머리·귀·목 바깥선(얼굴 안쪽 주름·머리카락 결은 빼려고 흐리게 한 뒤 큰 덩어리만)
g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (0, 0), w / 300)
E = cv2.Canny(g, 30, 80); E = cv2.dilate(E, np.ones((2, 2), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(E)
face = np.zeros((h, w), np.uint8); cv2.fillPoly(face, [P[[c.start for c in C.FACE_LANDMARKS_FACE_OVAL]].astype(np.int32)], 255)
face = cv2.erode(face, np.ones((9, 9), np.uint8), iterations=2)
for i in range(1, n):
    if st[i, cv2.CC_STAT_AREA] >= w * 0.25 / 4: ref[(lab == i) & (face == 0)] = True          # 사진 경계(참고 — 겹침 그림에만 노랑)
# ② 얼굴 점 선(기준): 테두리·눈썹·눈·눈동자·코·입술
# 머리 모양(사용자 2026-12-15 '머리카락빼고 머리형태까지는 드로잉으로'): 머리카락에 가린 머리통·귀·목을 보통 비율로 그림 —
#   두 눈 가운데를 원점·눈 선 방향을 가로로(고개 기울기 맞춤), 눈 높이 = 머리 높이(정수리~턱) 가운데, 머리통 = 관자놀이(127·356)에서 올라가는 둥근 꼴,
#   귀 = 눈썹~코 밑 높이, 목 = 얼굴 폭 0.66. 얼굴 테두리 윗부분(이마 머리선)은 빼고 머리통 선으로 바꿈
eL, eR = P[468], P[473]; O = (eL + eR) / 2; ux = (eR - eL) / np.linalg.norm(eR - eL); uy = np.array([-ux[1], ux[0]])
if uy[1] < 0: uy = -uy
fr = lambda p: np.array([np.dot(p - O, ux), np.dot(p - O, uy)]); bk = lambda q: O + q[0] * ux + q[1] * uy
Hc = fr(P[152])[1] * float(a[a.index("--정수리비") + 1]) if "--정수리비" in a else fr(P[152])[1] * 0.98
Wf = abs(fr(P[454])[0] - fr(P[234])[0])
def skull(side):          # side: -1 왼쪽(127), +1 오른쪽(356)
    p0 = fr(P[127 if side < 0 else 356]); aw = abs(p0[0]) * 1.05; yw = p0[1] - 0.12 * Hc; b = Hc + yw
    q = [p0, np.array([side * aw * 0.995, (p0[1] + yw) / 2])]
    for t in np.linspace(0, np.pi / 2, 30): q.append(np.array([side * aw * np.cos(t) ** (2 / 2.3), yw - b * np.sin(t) ** (2 / 2.3)]))
    return np.array([bk(x) for x in q])
LOW = [356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127]
cv2.polylines(line, [smooth(P[LOW]).astype(np.int32)], False, 0, lw + 1, cv2.LINE_AA)
for sd in (-1, 1): cv2.polylines(line, [skull(sd).astype(np.int32)], False, 0, lw + 1, cv2.LINE_AA)
yt = (fr(P[105])[1] + fr(P[334])[1]) / 2; yb = fr(P[2])[1]; hh = yb - yt
for sd, k0 in ((-1, 234), (1, 454)):
    x0 = fr(P[k0])[0] + sd * 0.005 * Wf
    ear = [(x0, yt + 0.12 * hh), (x0 + sd * 0.07 * Wf, yt - 0.02 * hh), (x0 + sd * 0.12 * Wf, yt + 0.2 * hh), (x0 + sd * 0.11 * Wf, yt + 0.6 * hh), (x0 + sd * 0.05 * Wf, yb - 0.02 * hh), (x0 + sd * 0.005 * Wf, yb - 0.08 * hh)]
    cv2.polylines(line, [smooth([bk(np.array(e)) for e in ear]).astype(np.int32)], False, 0, lw, cv2.LINE_AA)
    inner = [(x0 + sd * 0.03 * Wf, yt + 0.2 * hh), (x0 + sd * 0.08 * Wf, yt + 0.15 * hh), (x0 + sd * 0.08 * Wf, yt + 0.55 * hh)]
    cv2.polylines(line, [smooth([bk(np.array(e)) for e in inner]).astype(np.int32)], False, 0, max(1, lw - 1), cv2.LINE_AA)
    yj = fr(P[172 if sd < 0 else 397])[1]; xn = sd * 0.33 * Wf
    neck = [(xn, yj + 0.02 * Hc), (xn * 0.97, yj + 0.25 * Hc), (xn * 1.02, fr(P[152])[1] + 0.45 * Hc)]
    nk = np.full_like(line, 255); cv2.polylines(nk, [smooth([bk(np.array(e)) for e in neck]).astype(np.int32)], False, 0, lw + 1, cv2.LINE_AA)
    fo = np.zeros_like(line); cv2.fillPoly(fo, [smooth(P[LOW]).astype(np.int32)], 255); nk[fo > 0] = 255; line = np.minimum(line, nk)   # 목 선은 턱선 밖에서부터
for conns, wd in ((C.FACE_LANDMARKS_LEFT_EYEBROW, lw), (C.FACE_LANDMARKS_RIGHT_EYEBROW, lw), (C.FACE_LANDMARKS_LEFT_EYE, lw), (C.FACE_LANDMARKS_RIGHT_EYE, lw),
                  (C.FACE_LANDMARKS_LEFT_IRIS, lw), (C.FACE_LANDMARKS_RIGHT_IRIS, lw), (C.FACE_LANDMARKS_LIPS, lw)):
    for ch in chains(conns): cv2.polylines(line, [smooth(P[ch]).astype(np.int32)], False, 0, wd, cv2.LINE_AA)
for ch in ([168, 6, 197, 195, 5, 4], [48, 64, 98, 97, 2, 326, 327, 294, 278], [129, 49, 131], [358, 279, 360]):   # 콧대·콧방울
    cv2.polylines(line, [smooth(P[ch]).astype(np.int32)], False, 0, lw, cv2.LINE_AA)
cv2.imwrite(os.path.join(out, "윤곽선.png"), line)
ov = img.copy(); ov[line < 60] = (40, 40, 230); ov[ref & (line >= 60)] = (60, 200, 255)
cv2.imwrite(os.path.join(out, "윤곽선_겹침.png"), ov); np.save(os.path.join(out, "윤곽선.png.lm.npy"), np.c_[P, np.zeros(len(P))])
print("윤곽선", os.path.join(out, "윤곽선.png"), f"{w}x{h}"); sys.stdout.flush(); os._exit(0)
