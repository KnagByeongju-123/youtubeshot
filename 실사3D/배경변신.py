"""배경 변신 장면 전환 (사용자 2026-12-04 '뒷배경의 건물들이 조금씩 형태가 변해서 다른 건물로 변하는 장면 전환 기능')
두 배경 사진 A → B 사이를 '모핑'으로 이어 줌: 광학 흐름(OpenCV DIS, Apache 2.0)으로 A 의 각 점이 B 의 어디로 가는지 재고,
  t 만큼 A 를 B 쪽으로 밀고 · B 를 A 쪽에서 끌어와 섞음 → 창·지붕·벽의 모양이 흘러가듯 바뀌며 다른 건물이 됨 (그냥 겹쳐 사라지기와 다름)
  --아래고정 0.62 : 화면 아래(골목 바닥·카페 앞, 주인공 자리)부터는 덜 변하게 — 이 높이(0~1, 위에서부터) 아래로 갈수록 변신이 늦게·약하게
사용: python 실사3D/배경변신.py <A.png> <B.png> <결과폴더> [--장 48] [--mp4 결과.mp4] [--초당 24] [--아래고정 0.62]
  결과폴더에 m0000.png … (A=0번, B=마지막). --mp4 를 주면 앞뒤 1초씩 멈춘 화면을 붙여 확인용 영상도 만듦
"""
import sys, os, subprocess
import numpy as np, cv2

a = sys.argv[1:]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
A = cv2.imread(a[0]); B = cv2.imread(a[1]); out = a[2]; os.makedirs(out, exist_ok=True)
B = cv2.resize(B, (A.shape[1], A.shape[0]), interpolation=cv2.INTER_LANCZOS4)
NF = int(opt("--장", "48")); FPS = int(opt("--초당", "24")); LOW = float(opt("--아래고정", "0"))
h, w = A.shape[:2]

# 흐름은 작게 줄여 재고(빠르고 매끈) 원래 크기로 늘림
sc = 960.0 / w; ga = cv2.cvtColor(cv2.resize(A, None, fx=sc, fy=sc), cv2.COLOR_BGR2GRAY); gb = cv2.cvtColor(cv2.resize(B, None, fx=sc, fy=sc), cv2.COLOR_BGR2GRAY)
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
def flow(p, q):
    f = dis.calc(p, q, None); f = cv2.GaussianBlur(f, (0, 0), 6)              # 흐름을 부드럽게 (찢어짐 막기)
    return cv2.resize(f, (w, h)) / sc
fab = flow(ga, gb); fba = flow(gb, ga)
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
ry = yy / h
# 장소마다 변신 시각을 조금씩 다르게 (위·왼쪽 건물부터 차례로 물결처럼) + 아래는 늦게
delay = 0.25 * (ry + 0.5 * (xx / w)) / 1.5
if LOW > 0: delay = delay + 0.3 * np.clip((ry - LOW) / (1 - LOW), 0, 1)
def ease(u): u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)
for k in range(NF):
    T = k / (NF - 1)
    t = ease((T - delay) / np.maximum(1e-3, 1 - 0.55)).astype(np.float32)   # 점마다 0→1
    wa = cv2.remap(A, xx - fba[..., 0] * t, yy - fba[..., 1] * t, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)          # A 를 B 쪽으로
    wb = cv2.remap(B, xx - fab[..., 0] * (1 - t), yy - fab[..., 1] * (1 - t), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)   # B 를 A 쪽에서
    m = ease((t - 0.2) / 0.6)[..., None]                                     # 모양이 반쯤 바뀐 뒤 색이 넘어감
    fr = wa * (1 - m) + wb * m
    cv2.imwrite(os.path.join(out, f"m{k:04d}.png"), np.clip(fr, 0, 255).astype(np.uint8))
print("장면", NF)
if "--mp4" in a:
    mp = opt("--mp4", "")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(out, "m%04d.png"),
                    "-vf", f"tpad=start_mode=clone:start_duration=1:stop_mode=clone:stop_duration=1,scale=1280:-2", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "18", mp], check=True)
    print("영상", mp)
