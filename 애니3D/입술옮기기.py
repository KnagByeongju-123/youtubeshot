"""GLB 인물 A 의 입술(입체 모양 + 입술 색)을 GLB 인물 B 의 입에 옮김 (사용자 2026-12-05 '모델 1의 입을 모델4에 적용해줘' — 입술 모양(입체)까지)
   · 두 인물의 입 크기·자리는 <인물>.혈색.json 의 입꼬리 두 점으로 맞춤: 가운데 = 두 점 사이, 크기 = 입 너비 w
     위아래는 '입 틈 줄'(입을 벌리면 내려가는 아래 입술과 안 움직이는 위 입술 사이)에 맞춤 → 두 사람 입 틈이 겹치게
   · 모양: 얼굴 앞에서 쏜 광선으로 A·B 입 둘레의 앞뒤 깊이 지도(입 너비 비율)를 재고, 차이만큼 B 꼭짓점을 앞뒤(y)로 옮김
       - 넓게 퍼진 큰 차이(턱이 들어간 정도·코밑 높이)는 빼서(--저역 흐림) B 얼굴 윤곽(턱·코)은 그대로, 입술 결만 옮김
       - 앞면에서 --속 (입 너비 비율) 넘게 뒤에 있는 점(입속)은 덜 옮김, 모든 모양 키(립싱크 입 모양)에 같은 만큼 더함 → 입 움직임은 B 그대로
   · 색: 입 둘레 격자(u, v')마다 A 그림(A 의 <인물>.립스틱.png 또는 피부 그림) 색 → <결과>.입술.png (투명도 = 덮는 정도, 가장자리 부드럽게)
       B 몸 그물에 새 UV '입술'(꼭짓점의 u, v')을 넣어 피부실감.apply_lipstick 이 피부 그림 위에 덮음
       (B 피부 그림에 바로 칠하면 입 둘레가 1mm 칸이라 모자이크처럼 깨졌음). A 피부색은 둘레 띠에서 B 피부색에 맞춤(입술은 그대로)
   사용: .bpy_venv/bin/python -I 애니3D/입술옮기기.py -- <A.glb> <B.glb> <결과.glb> [--세기 1.0] [--색 on|off] [--윗입술고르게 1.0(0=끔)] [--다듬기 15] [--꼬리끝 0.53] [--꼬리두께 0.06]
         [--가로 0.85] [--위 0.45] [--아래 0.70] [--저역 0.2] [--속 0.15,0.35] [--확인 <깊이그림.png>]
   결과 옆에 B 의 .혈색.json 을 복사하고, 색을 옮기면 <결과>.입술.png 를 만듦"""
import os, sys, json, shutil, subprocess
import numpy as np

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
HERE = os.path.dirname(os.path.abspath(__file__))

if a[0] == "--칠하기":
    # ── 2단계(cv2): 입 둘레 격자(u, v')마다 A 그림 색을 가져와 '입술 그림'(<결과>.입술.png, 투명도 = 덮는 정도)을 만듦
    #   B 피부 그림 위에 바로 칠하면 B 얼굴 그림이 입 둘레에서 1mm 칸이라 모자이크처럼 깨졌음 → 입만 따로 고운 그림 + 새 UV(입술)로 덮음
    import cv2
    d = np.load(a[1]); out = a[2]
    def rd(p):
        im = cv2.imread(str(p), cv2.IMREAD_UNCHANGED); return im[:, :, :3].astype(np.float32)
    imgA, imgB = rd(d["imgA"]), rd(d["imgB"])
    def samp(img, uvg):
        h, w = img.shape[:2]
        return cv2.remap(img, (uvg[..., 0] * w - 0.5).astype(np.float32), ((1 - uvg[..., 1]) * h - 0.5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    colA, colB = samp(imgA, d["uvgA"]), samp(imgB, d["uvgB"])
    al, ring = d["alpha"].astype(np.float32), d["ring"]
    hsv = cv2.cvtColor(np.clip(colA, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
    hue = np.where(hsv[..., 0] > 90, hsv[..., 0] - 180, hsv[..., 0])
    lipA = np.clip((hsv[..., 1] / 255 - 0.25) / 0.25, 0, 1) * np.clip((22 - np.abs(hue - 2)) / 12, 0, 1)
    sk = ring & (lipA < 0.05)
    gain = np.median(colB[sk], 0) / np.maximum(np.median(colA[sk], 0), 1) if sk.sum() > 50 else np.ones(3)
    print(f"  A 피부 → B 피부색 맞춤 (BGR 배율 {np.round(gain, 3)}, 띠 {int(sk.sum())}칸)")
    col = colA * (gain * (1 - lipA[..., None]) + lipA[..., None])
    # A 립스틱 그림의 톱니(그림 조각 경계에서 생긴 뾰족한 칠) 다듬기: 입술 자리를 열고 닫아(--다듬기 칸) 매끈한 테두리로,
    #   테두리 안은 입술 색을 이웃에서 채우고 밖은 피부색으로 채움
    KO = int(opt("--다듬기", "15"))
    if KO > 1:
        def nblur(img, wgt, s):
            num = cv2.GaussianBlur(img * wgt[..., None], (0, 0), s); den = cv2.GaussianBlur(wgt, (0, 0), s)
            return num / np.maximum(den, 1e-4)[..., None]
        ke = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (KO, KO))
        mb = (lipA > 0.5).astype(np.uint8)
        mb = cv2.morphologyEx(cv2.morphologyEx(mb, cv2.MORPH_OPEN, ke), cv2.MORPH_CLOSE, ke)
        # 입꼬리: 다듬기로 가는 끝이 잘려 입꼬리 주름 앞에서 색이 멈췄음(사용자 2026-12-05 왼쪽 입꼬리 체크) → 입 틈 줄(v'=0)을 따라
        #   입꼬리(|u|=--꼬리끝)까지 가늘어지는 쐐기를 더함 (두께 --꼬리두께, 입 너비 비율)
        UU_, VV_ = np.meshgrid(d["GU2"], d["GV2"])
        TE, TT = float(opt("--꼬리끝", "0.53")), float(opt("--꼬리두께", "0.06"))
        th = TT * np.clip((TE - np.abs(UU_)) / 0.25, 0, 1) ** 0.8
        mb = np.maximum(mb, ((np.abs(VV_) < th) & (np.abs(UU_) > 0.2)).astype(np.uint8))
        m = cv2.GaussianBlur(mb.astype(np.float32), (0, 0), KO / 4)
        lw_ = (lipA > 0.6).astype(np.float32) * mb
        lipc = nblur(col, lw_, 3.0)      # 입술 안 결도 톱니가 있어 고르게
        far = cv2.GaussianBlur(lw_, (0, 0), 3.0) < 0.05          # 쐐기 끝처럼 입술 색이 멀리 있는 곳은 넓게 채움
        lipc[far] = nblur(col, lw_, 14.0)[far]
        skw = (lipA < 0.05).astype(np.float32)
        skin = np.where((skw > 0)[..., None], col, nblur(col, skw, 6.0))
        col = skin * (1 - m[..., None]) + lipc * m[..., None]
    rgba = np.dstack([np.clip(col, 0, 255), np.clip(al * 255, 0, 255)])[::-1]      # 줄 0 = 맨 위(v' 큼)
    rgba = cv2.resize(rgba, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(out, np.clip(rgba, 0, 255).astype(np.uint8)); print("  입술 그림:", out, rgba.shape[1], "x", rgba.shape[0])
    sys.exit(0)

# ── 1단계(블렌더)
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
srcA, srcB, dst = a[0], a[1], a[2]
K = float(opt("--세기", "1.0"))
RU, RVU, RVD = float(opt("--가로", "0.85")), float(opt("--위", "0.45")), float(opt("--아래", "0.70"))
LOWS = float(opt("--저역", "0.2"))
IN0, IN1 = (float(v) for v in opt("--속", "0.15,0.35").split(","))
G = 0.01; GU = np.arange(-1.3, 1.3 + 1e-6, G); GV = np.arange(-1.1, 1.1 + 1e-6, G)

def corners(glb):
    pts = {p["이름"]: p for p in json.load(open(os.path.splitext(glb)[0] + ".혈색.json", encoding="utf-8"))["점"]}
    L, R = np.array(pts["왼입꼬리"]["xyz"]), np.array(pts["오른입꼬리"]["xyz"])
    return pts["왼입꼬리"]["메시"], (L + R) / 2, np.linalg.norm(L - R)

def body_arrays(name):
    o = bpy.data.objects[name]; me = o.data; n = len(me.vertices)
    P = np.empty(n * 3); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3)
    O = np.empty(n * 3); me.shape_keys.key_blocks["MouthOpen"].data.foreach_get("co", O); D = O.reshape(-1, 3) - P
    me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    tv = np.empty(nt * 3, np.int64); me.loop_triangles.foreach_get("vertices", tv); tv = tv.reshape(-1, 3)
    tl = np.empty(nt * 3, np.int64); me.loop_triangles.foreach_get("loops", tl); tl = tl.reshape(-1, 3)
    uv = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    return o, me, P, D, tv, uv[tl]

def slit(q, D, tv):
    """입 틈 줄 s(u): u 마다 위 입술 맨 아래와 아래 입술 맨 위의 가운데 (입 너비 비율)"""
    box = (np.abs(q[:, 0]) < 0.6) & (np.abs(q[:, 2]) < 0.6) & (q[:, 1] < 0.4)
    mx = np.abs(D[box, 2]).max(); low = D[:, 2] < -0.12 * mx
    tn = np.cross(q[tv[:, 1]] - q[tv[:, 0]], q[tv[:, 2]] - q[tv[:, 0]])
    vn = np.zeros_like(q); np.add.at(vn, tv[:, 0], tn); np.add.at(vn, tv[:, 1], tn); np.add.at(vn, tv[:, 2], tn)
    front = vn[:, 1] < -0.2 * np.linalg.norm(vn, axis=1)
    us, ss = [-0.5, 0.5], [0.0, 0.0]
    for u0 in np.arange(-0.4, 0.41, 0.05):
        s = box & front & (np.abs(q[:, 0] - u0) < 0.03) & (np.abs(q[:, 2]) < 0.45)
        up, lo = s & ~low & (q[:, 2] < 0.3), s & low
        if up.sum() < 2 or lo.sum() < 2: continue
        us.append(u0); ss.append((q[up, 2].min() + q[lo, 2].max()) / 2)
    wgt = [5, 5] + [1] * (len(us) - 2)
    cf = np.polyfit(us, ss, 4, w=wgt)
    print("   입 틈 줄:", " ".join(f"{u:+.2f}:{s:+.3f}" for u, s in sorted(zip(us, ss))))
    return lambda u: np.polyval(cf, np.clip(u, -0.5, 0.5)) * np.clip((0.8 - np.abs(u)) / 0.3, 0, 1)

def grid_cast(P, tv, c, w, sfun, want_uv=None, gu=GU, gv=GV):
    """(u, v'=입 틈 기준 높이) 칸마다 앞(-y)에서 광선 → 깊이(입 너비 비율), 맞은 삼각형·uv"""
    q = (P - c) / w
    keep = np.all((np.abs(q[tv, 0]) < 1.6) & (np.abs(q[tv, 2]) < 1.6) & (q[tv, 1] < 0.8), axis=1)
    sub = np.where(keep)[0]
    bvh = BVHTree.FromPolygons([tuple(v) for v in P], [tuple(t) for t in tv[sub]])
    UU, VV = np.meshgrid(gu, gv); depth = np.full(UU.shape, np.nan); hit_uv = np.zeros(UU.shape + (2,))
    X = c[0] + UU * w; Z = c[2] + (sfun(UU) + VV) * w; y0 = c[1] - 0.6
    d_ = Vector((0, 1, 0))
    for i in range(UU.shape[0]):
        for j in range(UU.shape[1]):
            loc, nrm, idx, dist = bvh.ray_cast(Vector((X[i, j], y0, Z[i, j])), d_, 1.2)
            if loc is None or nrm.y > -0.15: continue
            depth[i, j] = (loc.y - c[1]) / w
            if want_uv is not None:
                t = sub[idx]; A_, B_, C_ = P[tv[t]]
                v0, v1, v2 = B_ - A_, C_ - A_, np.array(loc) - A_
                d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
                den = d00 * d11 - d01 * d01 or 1e-12
                bb = (d11 * d20 - d01 * d21) / den; cc = (d00 * d21 - d01 * d20) / den
                hit_uv[i, j] = want_uv[t, 0] * (1 - bb - cc) + want_uv[t, 1] * bb + want_uv[t, 2] * cc
    # 입 틈 사이로 들어가 입속을 맞힌 광선(둘레보다 훨씬 깊음)은 빼고 채움
    lm = np.nanmin(np.stack([np.roll(np.roll(np.nan_to_num(depth, nan=9), di, 0), dj, 1) for di in range(-3, 4) for dj in range(-3, 4)]), 0)
    depth[depth > lm + 0.12] = np.nan
    return depth, hit_uv

def blur(x, s):
    r = int(3 * s) + 1; k = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2); k /= k.sum()
    x = np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode="edge"), k, "valid"), 0, x)
    return np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode="edge"), k, "valid"), 1, x)

def fill(depth, uvs=None):
    ok = ~np.isnan(depth); v = np.nan_to_num(depth); out = depth.copy()
    for s in (1.5, 3, 6, 12, 24):
        num, den = blur(v * ok, s), blur(ok.astype(float), s)
        m = np.isnan(out) & (den > 1e-3); out[m] = num[m] / den[m]
    if uvs is not None:            # uv 는 섞으면 안 됨(그림 조각이 다름) → 가장 가까운 칸 것을 그대로
        idx = np.where(ok, np.arange(ok.size).reshape(ok.shape), -1)
        for _ in range(40):
            if (idx >= 0).all(): break
            for ax, sh in ((0, 1), (0, -1), (1, 1), (1, -1)):
                nb = np.roll(idx, sh, ax); m = (idx < 0) & (nb >= 0); idx[m] = nb[m]
        uvs = uvs.reshape(-1, 2)[np.maximum(idx, 0).ravel()].reshape(uvs.shape)
    return out, uvs

def interp(grid, u, v):
    fi = (v - GV[0]) / G; fj = (u - GU[0]) / G
    i0 = np.clip(np.floor(fi).astype(int), 0, len(GV) - 2); j0 = np.clip(np.floor(fj).astype(int), 0, len(GU) - 2)
    ti = np.clip(fi - i0, 0, 1); tj = np.clip(fj - j0, 0, 1)
    return (grid[i0, j0] * (1 - ti) * (1 - tj) + grid[i0 + 1, j0] * ti * (1 - tj) + grid[i0, j0 + 1] * (1 - ti) * tj + grid[i0 + 1, j0 + 1] * ti * tj)

def region(u, v):
    rv = np.where(v > 0, RVU, RVD); return np.sqrt((u / RU) ** 2 + (v / rv) ** 2)

def smooth01(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

# A 재기
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(srcA))
nA, cA, wA = corners(srcA)
oA, meA, PA, DA, tvA, uvA = body_arrays(nA)
print(f"A {nA}: 꼭짓점 {len(PA)}, 입 너비 {wA:.4f}")
sA = slit((PA - cA) / wA, DA, tvA)
dA, _ = grid_cast(PA, tvA, cA, wA, sA)
GU2 = np.arange(-1.1, 1.1 + 1e-6, 0.004); GV2 = np.arange(-0.9, 0.9 + 1e-6, 0.004)
dA2, uvgA = grid_cast(PA, tvA, cA, wA, sA, want_uv=uvA, gu=GU2, gv=GV2)
_, uvgA = fill(dA2, uvgA)
imgA = None
lpA = os.path.splitext(srcA)[0] + ".립스틱.png"
if os.path.exists(lpA): imgA = os.path.abspath(lpA)
else:
    mat = next(m for m in meA.materials if m and m.name == "Material_0")
    img = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE").image
    imgA = os.path.join(os.path.dirname(os.path.abspath(dst)), "_A피부.png"); img.filepath_raw = imgA; img.file_format = "PNG"; img.save()

# B 재기·고치기
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(srcB))
nB, cB, wB = corners(srcB)
oB, meB, PB, DB, tvB, uvB = body_arrays(nB)
print(f"B {nB}: 꼭짓점 {len(PB)}, 입 너비 {wB:.4f}")
sB = slit((PB - cB) / wB, DB, tvB)
dB, _ = grid_cast(PB, tvB, cB, wB, sB)
fA, _ = fill(dA); fB, _ = fill(dB)
fA, fB = np.nan_to_num(fA), np.nan_to_num(fB)
diff = blur(fA - fB, 1.0)
UU, VV = np.meshgrid(GU, GV); r = region(UU, VV)
# 큰 차이(턱이 들어가고 나온 정도·코밑 높이)는 B 그대로: 차이를 크게 흐린 것(--저역, 입 너비 비율)을 빼고 입술 결만 옮김
base = blur(diff, LOWS / G)
Wt = 1 - smooth01(0.6, 1.0, r)
dy = K * Wt * (diff - base)
print(f"   옮김 최대 앞 {dy.min() * wB * 1000:.1f}mm 뒤 {dy.max() * wB * 1000:.1f}mm")
if "--확인" in a:
    np.savez(opt("--확인", "") + ".npz", fA=fA, fB=fB, dy=dy, GU=GU, GV=GV)
    mid = np.argmin(np.abs(GU))
    with open(opt("--확인", "") + ".txt", "w", encoding="utf-8") as f:
        for i in range(0, len(GV), 3):
            f.write(f"v'={GV[i]:+.2f}  A {fA[i, mid]:+.3f}  B {fB[i, mid]:+.3f}  새B {fB[i, mid] + dy[i, mid]:+.3f}\n")

q = (PB - cB) / wB
u, v = q[:, 0], q[:, 2] - sB(q[:, 0])
inbox = (np.abs(u) < GU[-1]) & (np.abs(v) < GV[-1])
mv = np.zeros(len(PB))
behind = q[inbox, 1] - interp(fB, u[inbox], v[inbox])
mv[inbox] = interp(dy, u[inbox], v[inbox]) * (1 - smooth01(IN0, IN1, behind)) * wB
print(f"   옮긴 꼭짓점 {(np.abs(mv) > 1e-5).sum()}개")
off = np.zeros((len(PB), 3)); off[:, 1] = mv
for kb in meB.shape_keys.key_blocks:
    co = np.empty(len(PB) * 3); kb.data.foreach_get("co", co); kb.data.foreach_set("co", (co.reshape(-1, 3) + off).ravel())
co = np.empty(len(PB) * 3); meB.vertices.foreach_get("co", co); meB.vertices.foreach_set("co", (co.reshape(-1, 3) + off).ravel())
meB.update()

# 윗입술 가운데(입 틈 위)를 고르게 — 모양은 그대로, 빛 받는 방향(노멀)만 매끈하게 (사용자 2026-12-05 '여기 부분만 고르게' → '이렇게 칠만 해도 되는데')
#   작은 접힌 삼각형마다 빛을 다르게 받아 밝은 얼룩이 보였음. 꼭짓점을 다듬는 방법은 입술이 오그라들어 다문 입에 이가 보이거나(전체 섞기)
#   접힌 삼각형이 안 펴졌음(앞뒤만·매끈한 면으로 옮기기) → 그 자리 노멀을 흐린 깊이 지도의 앞면 방향으로 바꿈(GLB 노멀에 저장, 뼈를 따라 돎)
NS = float(opt("--윗입술고르게", "1.0"))
if NS > 0:
    bq = np.full(len(PB), 9.0); bq[inbox] = behind
    sw = NS * (1 - smooth01(0.25, 0.42, np.abs(u))) * smooth01(-0.10, -0.03, v) * (1 - smooth01(0.20, 0.32, v)) * (1 - smooth01(0.25, 0.35, bq))
    smf = blur(fB + dy, 6.0)                                 # 깊이 y = f(u, v') (입 너비 비율), 칸 6개(=0.06w) 흐림
    gz, gx = np.gradient(smf, G, G)                          # ∂y/∂v', ∂y/∂u
    nl = len(meB.loops); lv = np.empty(nl, np.int64); meB.loops.foreach_get("vertex_index", lv)
    cn = np.empty(nl * 3); meB.corner_normals.foreach_get("vector", cn); cn = cn.reshape(-1, 3)
    wl = np.clip(sw[lv], 0, 1); sl = wl > 1e-3
    fx = interp(gx, u[lv[sl]], v[lv[sl]]); fz = interp(gz, u[lv[sl]], v[lv[sl]])
    ns_ = np.stack([fx, -np.ones_like(fx), fz], 1); ns_ /= np.linalg.norm(ns_, axis=1, keepdims=True)
    cn[sl] = cn[sl] * (1 - wl[sl, None]) + ns_ * wl[sl, None]
    cn /= np.maximum(np.linalg.norm(cn, axis=1, keepdims=True), 1e-9)
    meB.normals_split_custom_set([tuple(x) for x in cn])
    print(f"   윗입술 고르게(노멀): 꼭짓점 {(sw > 1e-3).sum()}개")

# 입술 그림용 UV(이름 '입술'): 꼭짓점마다 (u, v') 를 그림 자리로. 앞면에서 --속 넘게 뒤(입속)는 그림 밖 투명한 귀퉁이로
outdir = os.path.dirname(os.path.abspath(dst)); base_out = os.path.splitext(os.path.abspath(dst))[0]
shutil.copy(os.path.splitext(srcB)[0] + ".혈색.json", base_out + ".혈색.json")
if opt("--색", "on") != "off":
    P2 = PB + off; q2 = (P2 - cB) / wB
    u2 = q2[:, 0]; v2 = q2[:, 2] - sB(u2)
    UVv = np.stack([(u2 - GU2[0]) / (GU2[-1] - GU2[0]), (v2 - GV2[0]) / (GV2[-1] - GV2[0])], 1)
    bh = np.full(len(PB), 9.0); ib = (np.abs(u2) < 1.2) & (np.abs(v2) < 1.0)
    bh[ib] = q2[ib, 1] - interp(fB + dy, u2[ib], v2[ib])
    bad = (bh > IN1) | (UVv.min(1) < 0.002) | (UVv.max(1) > 0.998)
    lv = np.empty(len(meB.loops), np.int64); meB.loops.foreach_get("vertex_index", lv)
    luv = UVv[lv]
    # 면 단위로: 한 꼭짓점이라도 밖(입속·그림 밖)이면 면 전체를 투명한 귀퉁이로 — 꼭짓점만 옮기면 그 면이 그림을 가로질러 늘어나
    #   볼에 빨간 톱니 줄이 생겼음 (사용자 2026-12-05 얼굴 사진)
    np_ = len(meB.polygons); ls_ = np.empty(np_, np.int64); lt_ = np.empty(np_, np.int64)
    meB.polygons.foreach_get("loop_start", ls_); meB.polygons.foreach_get("loop_total", lt_)
    pid = np.repeat(np.arange(np_), lt_)
    pbad = np.zeros(np_, bool); np.logical_or.at(pbad, pid, bad[lv])
    luv[pbad[pid]] = (0.001, 0.001)
    lay = meB.uv_layers.new(name="입술"); lay.data.foreach_set("uv", luv.ravel())
    meB.uv_layers.active_index = 0
    dB2, uvgB = grid_cast(P2, tvB, cB, wB, sB, want_uv=uvB, gu=GU2, gv=GV2)
    _, uvgB = fill(dB2, uvgB)
    UU2, VV2 = np.meshgrid(GU2, GV2); r2 = region(UU2, VV2)
    alpha = 1 - smooth01(0.65, 0.95, r2)
    alpha[0, 0] = 0; alpha[:2, :] = 0; alpha[:, :2] = 0
    mat = next(m for m in meB.materials if m and m.name == "Material_0")
    img = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE").image
    imgB = os.path.join(outdir, "_B피부.png"); img.filepath_raw = imgB; img.file_format = "PNG"; img.save()
    npz = os.path.join(outdir, "_입술옮기기.npz")
    np.savez(npz, uvgA=uvgA, uvgB=uvgB, alpha=alpha, ring=(r2 > 0.65) & (r2 < 0.95), imgA=imgA, imgB=imgB, GU2=GU2, GV2=GV2)

bpy.ops.export_scene.gltf(filepath=os.path.abspath(dst), export_format="GLB", export_morph=True, export_skins=True, export_animations=False)
print("  저장:", dst)
if opt("--색", "on") != "off":
    r_ = subprocess.run([os.path.join(HERE, "..", ".supertonic_venv", "bin", "python"), os.path.abspath(__file__), "--칠하기", npz, base_out + ".입술.png"])
    os.remove(npz); os.remove(imgB)
    sys.exit(r_.returncode)
