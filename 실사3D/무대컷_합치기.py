"""3D 무대 두 사람 합주: 두 사람을 같은 무대·같은 카메라(기타샷 --구도 무대컷 --가림판)로 따로 찍은 장을 한 장으로
   (사용자 2026-12-05 산 미겔 합주영상 — 카메라가 움직여도 두 번 모두 같은 컷표라 배경이 딱 맞음)
   바탕 = 두 그림의 어두운 쪽(두 사람의 바닥 그림자가 다 남음), 그 위에 가림판(m####.png 알파)으로 각 사람을 얹음 — 카메라에 가까운 사람이 위
   사용: python 실사3D/무대컷_합치기.py <A폴더(무대 x<0 쪽 사람)> <B폴더> <결과폴더> [--컷표 json (가까운 사람 정하기)] [--크기 1920x1080] [--알갱이 1.5]"""
import sys, os, glob, json
import numpy as np, cv2
a = sys.argv[1:]; A, B, O = a[0], a[1], a[2]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
GR = float(opt("--알갱이", "1.5")); SZ = tuple(int(x) for x in opt("--크기", "0x0").split("x")); CUTS = json.load(open(opt("--컷표", ""), encoding="utf-8"))["컷"] if "--컷표" in a else None
def cam_x(i):                                                            # 그 장의 카메라 x (무대 가운데 기준) — 음수면 A 쪽이 가까움
    if not CUTS: return 0.0
    t = i / 24; k = next((j for j, c in enumerate(CUTS) if t < c["끝초"]), len(CUTS) - 1); c = CUTS[k]; t0 = CUTS[k - 1]["끝초"] if k else 0.0
    u = min(1, max(0, (t - t0) / max(1e-6, c["끝초"] - t0))); e = u * u * (3 - 2 * u); x0 = c["카메라"][0]
    if "오르빗" in c:
        import math; dx, dy = c["카메라"][0] - c["보는곳"][0], c["카메라"][1] - c["보는곳"][1]; an = math.radians(c["오르빗"]) * e
        return c["보는곳"][0] + dx * math.cos(an) - dy * math.sin(an)
    return x0 + (c.get("카메라2", c["카메라"])[0] - x0) * e
def alpha(p):
    m = cv2.imread(p, cv2.IMREAD_UNCHANGED).astype(np.float32); m = m[..., 3] / (65535.0 if m.max() > 255 else 255.0)
    return cv2.GaussianBlur(m, (0, 0), 0.7)[..., None]
os.makedirs(O, exist_ok=True); n = 0
for pa in sorted(glob.glob(os.path.join(A, "f[0-9]*.png"))):
    nm = os.path.basename(pa); i = int(nm[1:5]); pb = os.path.join(B, nm); ma, mb = os.path.join(A, "m" + nm[1:]), os.path.join(B, "m" + nm[1:])
    if not all(os.path.exists(p) for p in (pb, ma, mb)): continue
    ia, ib = cv2.imread(pa, cv2.IMREAD_COLOR).astype(np.float32), cv2.imread(pb, cv2.IMREAD_COLOR).astype(np.float32); aa, ab = alpha(ma), alpha(mb)
    o = np.minimum(ia, ib)
    for im, al in (((ib, ab), (ia, aa)) if cam_x(i) < 0 else ((ia, aa), (ib, ab))): o = o * (1 - al) + im * al     # 먼 사람 먼저, 가까운 사람을 위에
    if SZ[0] and (o.shape[1], o.shape[0]) != SZ: o = cv2.resize(o, SZ, interpolation=cv2.INTER_LANCZOS4)
    if GR > 0: o += np.random.default_rng(i).normal(0, GR, o.shape[:2])[..., None]
    cv2.imwrite(os.path.join(O, nm), np.clip(o, 0, 255).astype(np.uint8)); n += 1
print("합침", n, "장 →", O)
