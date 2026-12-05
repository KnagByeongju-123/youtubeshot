"""GLB 인물 A 의 머리(목 위: 얼굴·머리카락·이·입속)를 GLB 인물 B 의 몸에 옮겨 붙임 (사용자 2026-11-26 '여자아나운서2의 얼굴을 여자아나운서1의 얼굴로')
   - A 머리 = 높이 --자르기 위의 그물(A 좌표). 크기·자리는 얼굴 표지 두 개로 맞춤: 턱 끝 높이(--턱 A,B)와 코끝 앞쪽(--코앞 A,B), 배율 --배율
     (정면 가운데 줄의 앞쪽 윤곽으로 찾음: 목→턱 끝에서 앞으로 확 튀어나오는 곳, 가장 앞 = 코끝)
   - B 쪽은 머리 재질(--지울재질, 이름에 들어간 글자)의 --지우기 높이 위 점과, 속눈썹·이·머리카락 재질(--지울재질2)의 --지우기2 위 점을 지움
   - 옮긴 머리는 B 뼈대에 묶음: 목 아래쪽은 Neck, 위로 갈수록 Head (--목섞기 z0,z1, B 좌표)
   - 모양 키(MouthOpen·MouthWide·MouthRound·Blink)는 A 것을 그대로 가져감
   사용: .bpy_venv/bin/python -I 애니3D/얼굴바꾸기.py <A.glb> <B.glb> <결과.glb> --자르기 0.625 --턱 0.663,1.508 --코앞 -0.116,-0.072 --배율 0.92
         [--지우기 1.478] [--지울재질 head] [--지울재질2 opacity] [--지우기2 1.45] [--목섞기 1.48,1.53] [--머리카락아래 0.55] [--옷위 0.06] [--목색 on|off] [--옆자르기 0.655 --옆x 0.06] [--목조이기 0.85] [--조각 3000] [--이음 0.016] [--안으로 on|off] [--목색보정 1.02,1.125,1.18] [--목띠 0.025] [--목걸이 on|off] [--몸색보정 1.08,1.14,1.18] [--목색분석 on] [--목걸이경계 on] [--깃띠 1.455] [--짙은옷 on|off] [--단면맞춤 on] [--단면띠 0.05] [--목각도 on] [--검은머리 on] [--목따라 on] [--초커 on] [--초커높이 0.014] [--초커색 1E1A1C] [--머리뼈 Head] [--목뼈 Neck]"""
import os, sys
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector as _V

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
srcA, srcB, dst = a[0], a[1], a[2]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
CUT = float(opt("--자르기", "0.625")); S = float(opt("--배율", "0.92"))
CA, CB = (float(v) for v in opt("--턱", "0.663,1.508").split(","))
NA, NB = (float(v) for v in opt("--코앞", "-0.116,-0.072").split(","))
DEL = float(opt("--지우기", "1.478")); DEL2 = float(opt("--지우기2", "1.45"))
M1, M2 = opt("--지울재질", "head"), opt("--지울재질2", "opacity")
N0, N1 = (float(v) for v in opt("--목섞기", "1.48,1.53").split(","))
HEAD, NECK = opt("--머리뼈", "Head"), opt("--목뼈", "Neck")
BACKY = float(opt("--뒷머리y", "0.13"))      # B 머리 재질 중 이보다 뒤(y)는 머리 뒤 꽁지머리 → 지움
ISLMIN = int(opt("--조각", "3000"))        # 자른 곳 근처에서 이보다 점이 적은 떨어진 조각은 지움
SIDECUT = float(opt("--옆자르기", "0"))     # |x| > --옆x 인 곳은 이 높이(A 좌표) 아래를 지움 (예: 0.655)
SIDEX = float(opt("--옆x", "0.06"))
SHRINK = float(opt("--목조이기", "1.0"))    # B 목 아래쪽(머리 재질, 남는 곳 위 4cm)을 목 가운데 쪽으로 이 배율로 오므림 → A 목 안에 숨음
COLLAR = float(opt("--깃띠", "0"))          # 몸 재질 중 이 높이(B 좌표) 위, 목 둘레 안쪽 띠를 지움 (예: 1.455)
SNAP = float(opt("--이음", "0.016"))
FIXCOL = np.array([float(v) for v in opt("--목색보정", "1,1,1").split(",")])   # 촬영해 보니 B 목이 더 붉게 나옴 → 그림 색에 더 곱함 (예: 1.02,1.125,1.18)
FEATHER = float(opt("--목띠", "0.025"))     # A 목 아래 이 높이(A 좌표)를 깨끗한 목 색으로 섞음 (0 = 끔)
NECKLACE = opt("--목걸이", "on") != "off"
FILLHOLE = opt("--구멍메우기", "on") != "off"
CHAINSEAM = opt("--목걸이경계", "off") != "off"
BISECT = opt("--반듯", "on") != "off"
CLOTHCO = set()
NECKCY = 0.036
BODYFIX = np.array([float(v) for v in opt("--몸색보정", "").split(",")]) if "--몸색보정" in a else None
ANALYZE = opt("--목색분석", "off") != "off"
PUSHIN = opt("--안으로", "on") != "off"       # A 목 아래 끝 이만큼(A 좌표)을 B 목 표면에 붙임
CLOTHUP = float(opt("--옷위", "0.06"))      # 자르기 위 이만큼까지 옷 색 점을 지움
NECKCOL = []
NECKLOW = []      # --몸한색 목: A 원래 앞목 피부색(턱 아래, 지우기 전) — 몸 색·경계 색칠을 이 색 하나로 (사용자 2026-12-05 '몸색상과 목색상을 통일시키고 경계면에 색칠로 보완')
SECTION = opt("--단면맞춤", "off") != "off"   # on: B 목을 A 목 단면(이음 높이)과 같게 — --이음 0 과 함께
SECBAND = float(opt("--단면띠", "0.05"))
BROWNHAIR = opt("--갈색머리", "off") != "off"   # on: 갈색 머리(1번 얼굴)를 0번 몸에 턱선 자르기로 붙일 때 — 밝은 머리 결도 살리고 머리카락에 목 색을 칠하지 않음 (2026-12-05 여자모델3번)
BLACKHAIR = opt("--검은머리", "off") != "off"   # on: 거의 검은(살짝 푸른) 머리카락을 남색 옷으로 보고 지우지 않음(뒷머리 끝 구멍, 사용자 2026-12-05 '뒤쪽 잘린 머리카락 부드럽게')
FOLLOW = opt("--목따라", "off") != "off"   # on: 이음 위 B 목이 A 목 겉면 바로 안쪽을 따라감, A 가 뚫린 곳은 B 가 메움
CHOKER = opt("--초커", "off") != "off"     # on: 이음매를 목띠로 덮음(--단면맞춤 on 과 함께)
CHOKERH = float(opt("--초커높이", "0.014")); CHOKERC = [int(opt("--초커색", "1E1A1C")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
DARKCLOTH = opt("--짙은옷", "on") != "off"    # off: 자르기 위 짙은 색을 옷(재킷 깃)으로 보고 지우지 않음 — 검은 머리카락이 목 옆에서 잘렸음(4번 → 0번 몸)
HAIRLOW = float(opt("--머리카락아래", "9"))     # 이 높이(A 좌표)까지는 머리카락 색 점을 남김 (예: 0.55)
# 턱선 따라 자르기 (사용자 2026-12-05 '목 상단에 잘라야 표시가 나지 않음. 0번 목이 바로 4번 턱을 통과하게'):
#   --턱선 z0,k[,반지름,귀밑한도,뒤y] 이면 A 목 앞·옆을 높이 z0 + k·x² (턱 밑 선, A 좌표) 바로 아래까지 지움 → A 목이 남지 않고, 길게 늘린 B 목이 턱 안으로 들어감
#   4번: 0.672,10.5 (턱 밑이 가운데 0.672 → 옆 6cm 0.71). 뒤쪽(y>0)은 머리카락에 가려 평평한 --자르기 그대로
JAWLINE = [float(v) for v in opt("--턱선", "").split(",")] if "--턱선" in a else None

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(srcB))
objsB = set(bpy.data.objects)
armB = next(o for o in objsB if o.type == "ARMATURE")
bodyB = max((o for o in objsB if o.type == "MESH" and o.name != "Icosphere"), key=lambda o: (o.name.endswith(".body"), len(o.data.vertices)))      # 옷 입은 몸이면 구두가 점이 더 많음 → 이름이 .body 인 것 먼저
bpy.ops.import_scene.gltf(filepath=os.path.abspath(srcA))
objsA = set(bpy.data.objects) - objsB
from mathutils.bvhtree import BVHTree
_mwB = bodyB.matrix_world; _matsB = [m.name.lower() if m else "" for m in bodyB.data.materials]
_vB = [_mwB @ v.co for v in bodyB.data.vertices]
_fB = [list(f.vertices) for f in bodyB.data.polygons if M1 in _matsB[f.material_index] and 1.38 < _vB[f.vertices[0]].z < 1.52 and _vB[f.vertices[0]].y < 0.13]
neckB = BVHTree.FromPolygons(_vB, _fB) if _fB else None      # A 목 아래 끝을 붙일 B 목 표면
_ring0 = [p_ for p_ in _vB if 1.43 < p_.z < 1.48 and abs(p_.x) < 0.08 and p_.y < 0.13]
CY0 = sum(p_.y for p_ in _ring0) / len(_ring0) if _ring0 else 0.036       # B 목 가운데(앞뒤) y
ZSIDE = CB + (CUT - CA) * S
CHAIN_X = CHAIN_Z = None
if CHAINSEAM:
    # 목걸이 줄을 경계로 (사용자 2026-11-26 '목걸이선을 경계로 결합하는게 낫겠어'): B 그림에서 줄(회색) 점을 찾아 앞쪽 U자 줄의 높이 곡선 z(x)를 만듦
    _matsB = [m.name.lower() if m else "" for m in bodyB.data.materials]; _mi = next(i for i, m in enumerate(_matsB) if M1 in m)
    _ims = [n.image for n in bodyB.data.materials[_mi].node_tree.nodes if n.type == "TEX_IMAGE" and n.image]
    def _skf(im):
        q = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(q); q = q.reshape(-1, 4)[::97, :3]
        return float(((q[:, 0] > q[:, 1]) & (q[:, 1] > q[:, 2])).mean())
    _im = max(_ims, key=_skf); _W, _H = _im.size; _px = np.empty(_W * _H * 4, np.float32); _im.pixels.foreach_get(_px); _px = _px.reshape(_H, _W, 4)
    _uv = bodyB.data.uv_layers.active.data; _pts = []
    for poly in bodyB.data.polygons:
        if poly.material_index != _mi: continue
        zz_ = [_vB[i].z for i in poly.vertices]
        if max(zz_) < 1.40 or min(zz_) > 1.50: continue
        lis = list(poly.loop_indices)
        for t_ in range(1, len(lis) - 1):
            tri = [lis[0], lis[t_], lis[t_ + 1]]
            uv = np.array([tuple(_uv[li].uv) for li in tri]) * [_W, _H]; xyz = np.array([tuple(_vB[bodyB.data.loops[li].vertex_index]) for li in tri])
            x0, y0 = np.floor(uv.min(0)).astype(int); x1, y1 = np.ceil(uv.max(0)).astype(int)
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); P = np.stack([xs.ravel() + 0.5, ys.ravel() + 0.5], 1)
            Tm = np.array([[uv[0, 0] - uv[2, 0], uv[1, 0] - uv[2, 0]], [uv[0, 1] - uv[2, 1], uv[1, 1] - uv[2, 1]]])
            if abs(np.linalg.det(Tm)) < 1e-12: continue
            l_ = np.linalg.solve(Tm, (P - uv[2]).T).T; L = np.column_stack([l_, 1 - l_.sum(1)]); ins = (L >= 0).all(1)
            q = L[ins] @ xyz; pp = P[ins].astype(int); c = _px[pp[:, 1].clip(0, _H - 1), pp[:, 0].clip(0, _W - 1), :3]
            mx, mn = c.max(1), c.min(1); ok = (mx - mn < 0.10) & (mx < 0.62) & (mx > 0.15) & (q[:, 1] < CY0)
            _pts += list(q[ok])
    _pts = np.array(_pts); CHAIN_X = np.arange(-0.064, 0.0641, 0.004); CHAIN_Z = []
    for x_ in CHAIN_X:
        s_ = _pts[np.abs(_pts[:, 0] - x_) < 0.003] if len(_pts) else []
        CHAIN_Z.append(float(np.median(s_[:, 2])) if len(s_) > 5 else np.nan)
    CHAIN_Z = np.array(CHAIN_Z); ok_ = ~np.isnan(CHAIN_Z)
    CHAIN_Z = np.interp(CHAIN_X, CHAIN_X[ok_], CHAIN_Z[ok_]); CHAIN_Z = np.convolve(np.pad(CHAIN_Z, 2, mode="edge"), np.ones(5) / 5, "valid")
    print("목걸이 줄 높이(B):", dict(zip(np.round(CHAIN_X[::4], 3), np.round(CHAIN_Z[::4], 3))))

def ZB(x, y):
    """B 좌표 (x,y) 에서 1번 목이 끝나는 높이: 앞쪽은 목걸이 줄 가운데, 옆·뒤는 자르기 높이"""
    if CHAIN_X is None or y > CY0 or abs(x) > CHAIN_X[-1]: return ZSIDE
    return min(float(np.interp(x, CHAIN_X, CHAIN_Z)), ZSIDE)
bpy.context.view_layer.update()

# A 머리 조각: 모든 그물(얼굴·몸, 이, 입속)을 세상 좌표로 굳히고 자르기 아래를 지움 → 배율·이동 → B 뼈대에 묶음
T = Matrix.Translation((0, NB - NA * S, CB)) @ Matrix.Scale(S, 4) @ Matrix.Translation((0, 0, -CA))

# 목 각도·크기 검사 (결합 규칙, 사용자 2026-12-05 '목의 각도와 사이즈 확인이 결합 규칙에 추가되어야'):
#   앞목 선(가운데 |x|<8mm 의 가장 앞 점, 높이마다)의 기울기와 앞목 폭(앞 3cm 안 점의 좌우 폭)을 A(자르기 근처, 배율 적용)·B(이음 아래 5cm)에서 재서 비교.
#   --목각도 on 이면 A 머리를 이음 높이 둘레로 돌려 B 앞목 기울기에 맞춤. 폭 차이가 7% 넘으면 알맞은 --배율 을 알려 줌
ANGLEFIX = opt("--목각도", "off") != "off"
def _bvh(o):
    mw_ = o.matrix_world; return BVHTree.FromPolygons([mw_ @ v.co for v in o.data.vertices], [list(f.vertices) for f in o.data.polygons])
def _front_line(bv, z0, z1):          # 높이마다 앞에서 가운데(x=0)로 광선 → 앞목 겉면 y
    zs, ys = [], []
    for z_ in np.linspace(z0, z1, 9):
        h_ = bv.ray_cast(_V((0, -0.6, z_)), _V((0, 1, 0)), 1.0)
        if h_[0] is not None: zs.append(z_); ys.append(h_[0].y)
    if len(zs) < 4: return None, None
    k_ = np.polyfit(zs, ys, 1); return float(k_[0]), float(np.polyval(k_, z1))
def _front_width(bv, z_, yc, dz=0.015):   # 목 안쪽(앞목 + 4cm)에서 좌우로 광선 → 처음 닿는 목 겉면 사이 폭, 높이 몇 곳 중 가장 좁은 값(구멍으로 빠져 어깨·머리카락에 닿은 것은 빠짐)
    ws = []
    for zz in np.linspace(z_, z_ + dz, 6):
        hs = [bv.ray_cast(_V((0, yc, zz)), _V((sx, 0, 0)), 0.15) for sx in (1, -1)]
        if all(h_[0] is not None for h_ in hs): ws.append(abs(hs[0][0].x - hs[1][0].x))
    return min(ws) if ws else None
_mainA = max((o for o in objsA if o.type == "MESH" and not o.name.startswith("Icosphere")), key=lambda o: len(o.data.vertices))
_bA, _bB = _bvh(_mainA), _bvh(bodyB)
_ZJ = CB + (CUT - CA) * S
kA, yA = _front_line(_bA, CUT - 0.02, CUT + (CA - CUT) * 0.5); kB, yB = _front_line(_bB, _ZJ - 0.035, _ZJ)
if kA is not None and kB is not None:
    angA, angB = np.degrees(np.arctan(-kA)), np.degrees(np.arctan(-kB))      # 위로 갈수록 앞(-y)으로 나오면 +
    yA0 = yA - kA * (CA - CUT) * 0.5            # 자르기 높이의 앞목
    wA = _front_width(_bA, CUT, yA0 + 0.04 / S); wB = _front_width(_bB, _ZJ - 0.015, yB + 0.04)
    print(f"목 각도 검사: A 앞목 {angA:+.1f}° · B 앞목 {angB:+.1f}° (차이 {angB - angA:+.1f}°)" + ("" if abs(angB - angA) < 5 else " ← 5° 넘음: --목각도 on 으로 맞춤 권함"))
    if wA and wB:
        q_ = wA * S / wB
        print(f"목 크기 검사: A 목 폭 {wA * S * 1000:.0f}mm(배율 적용) · B 목 폭 {wB * 1000:.0f}mm (비 {q_:.2f})" + ("" if abs(q_ - 1) < 0.07 else f" ← 7% 넘음: --배율 {S / q_:.3f} 쯤 권함"))
    if ANGLEFIX:
        th_ = np.arctan2(1, kB) - np.arctan2(1, kA)          # y-z 평면에서 A 앞목 방향을 B 쪽으로 (x 축 둘레)
        piv = _V((0, yA0 + 0.04 / S, CUT))          # 자르기 높이 목 가운데 둘레로 돌림
        T = T @ Matrix.Translation(piv) @ Matrix.Rotation(th_, 4, "X") @ Matrix.Translation(-piv)
        print(f"  → A 머리를 {np.degrees(th_):+.1f}° 돌려 맞춤")
# 고개 숙이기 (사용자 2026-12-05 '4번 고개를 조금 숙여서 연결틈을 없애줘'): --숙이기 각도(+ = 앞으로 숙임) [--숙임축 y,z (A 좌표, 기본 귀 높이 목 가운데)]
#   턱 밑 선을 따라 자른 A 를 귀 높이 둘레로 돌려 턱이 목 위로 내려앉게 → 턱 뒤~귀 밑 틈이 닫힘
NOD = float(opt("--숙이기", "0"))
if NOD:
    py_, pz_ = (float(v) for v in opt("--숙임축", "0.01,0.70").split(","))
    NODLO, NODHI = (float(v) for v in opt("--숙임섞기", "0.58,0.68").split(","))   # 이 높이(A) 아래 늘어진 머리카락은 그대로, 위는 다 숙임 (머리째 돌리니 앞머리가 가슴 속으로 파묻혔음)
    print(f"  고개 숙이기 {NOD:+.1f}° (축 y {py_}, z {pz_}, 섞기 {NODLO}~{NODHI})")
def _nod(me_):
    if not NOD: return
    def f_(co):
        c = co.reshape(-1, 3); t_ = np.clip((c[:, 2] - NODLO) / (NODHI - NODLO), 0, 1); th = np.radians(NOD) * t_ * t_ * (3 - 2 * t_)
        y0, z0 = c[:, 1] - py_, c[:, 2] - pz_; out = c.copy()
        out[:, 1] = py_ + y0 * np.cos(th) - z0 * np.sin(th); out[:, 2] = pz_ + y0 * np.sin(th) + z0 * np.cos(th); return out.ravel()
    n_ = len(me_.vertices); c_ = np.empty(n_ * 3); me_.vertices.foreach_get("co", c_); me_.vertices.foreach_set("co", f_(c_))
    if me_.shape_keys:
        for kb in me_.shape_keys.key_blocks:
            k_ = np.empty(n_ * 3); kb.data.foreach_get("co", k_); kb.data.foreach_set("co", f_(k_))
    me_.update()
keep = []
for o in sorted(objsA, key=lambda x: x.name):
    if o.type != "MESH" or o.name.startswith("Icosphere"): continue
    for m in list(o.modifiers): o.modifiers.remove(m)
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = Matrix()
    o.data.transform(mw, shape_keys=True)
    hairv = set(); clothv = set(); HAIRCO = set()
    if o.data.uv_layers and o.data.materials:      # 머리카락 끝은 자르기 아래까지 살림(그림 색이 갈색·어두움, 파랑 옷·흰 셔츠·피부는 빼고)
        img = next((n.image for m in o.data.materials if m and m.node_tree for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image), None)
        if img is not None:
            W_, H_ = img.size; px = np.empty(W_ * H_ * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H_, W_, 4)
            uvd = o.data.uv_layers.active.data
            for lp in o.data.loops:
                v = lp.vertex_index; co_ = o.data.vertices[v].co; z = co_.z
                if JAWLINE and co_.y < -0.03 and 0.002 < z - min(JAWLINE[0] + JAWLINE[1] * co_.x ** 2, JAWLINE[3] if len(JAWLINE) > 3 else 9) < 0.03:
                    # 턱선 바로 위 얼굴 피부(턱·볼 아래) — 4번 원래 앞목 그림은 흰 옷깃이 비쳐 거의 흰색이었음
                    u, w = uvd[lp.index].uv; c3 = px[min(int(w * H_), H_ - 1) % H_, min(int(u * W_), W_ - 1) % W_, :3]
                    if c3[0] > c3[1] > c3[2] and c3[0] - c3[2] > 0.06 and c3[0] > 0.5: NECKLOW.append(tuple(c3))
                if v in hairv or z > max(CUT + CLOTHUP, SIDECUT) or (z < CUT and z < HAIRLOW): continue
                u, w = uvd[lp.index].uv; r, g, b = px[min(int(w * H_), H_ - 1) % H_, min(int(u * W_), W_ - 1) % W_, :3]
                mx, mn = max(r, g, b), min(r, g, b)
                if CUT <= z < SIDECUT and (co_.y > 0.0 or abs(co_.x) > SIDEX) and mx < 0.6 and r >= g >= b and not (mx > 0.45 and r - b > 0.15 and mn > 0.3):
                    clothv.add(v); continue     # 뒤 가운데 머리카락도 옆과 같은 높이로 (안쪽으로 말린 뒷머리가 따로 늘어져 보였음)
                if z >= CUT:                    # 자르기 위 옷(남색 재킷 깃·흰 셔츠)은 빼고, 목 앞 피부색은 모음
                    frontneck = abs(co_.x) < 0.065 and co_.y < -0.005      # 목 앞쪽은 피부 — 색으로 지우면 끝이 들쭉날쭉했음
                    darkcloth = DARKCLOTH and mx < 0.4 and b >= r - 0.02 and not (abs(co_.x) < 0.07 and co_.y < 0.03)   # 짙은 남색 재킷 깃 — 목 앞·옆 피부의 어두운 자국은 빼고(지웠더니 목 옆에 구멍)
                    if darkcloth or (not frontneck and ((b > r + 0.01 and not (BLACKHAIR and mx < 0.12)) or (mn > 0.75 and mx - mn < 0.06 and abs(co_.x) > 0.04))): clothv.add(v)
                    elif abs(co_.x) < 0.035 and co_.y < 0 and CUT + 0.03 < z < CUT + 0.06: NECKCOL.append((r, g, b))   # 깨끗한 목 피부(아래 띠는 셔츠 깃 그림자 얼룩)
                    continue
                if r >= g >= b and mx < 0.55 and mx - mn > 0.04 and mx > 0.04 and not (r > 0.35 and (r - b) > 0.12 and mx > 0.45): hairv.add(v)
                elif BROWNHAIR and r >= g >= b and mx < 0.8 and mn < 0.45 and mx - mn > 0.08 and (abs(co_.x) > 0.045 or co_.y > 0.0): hairv.add(v)      # 밝은 갈색 머리 결(1번 단발)도 살림 — 안 그러면 머리끝이 들쭉날쭉 (--갈색머리 on, 목 앞 피부 그늘은 빼고)
                elif BLACKHAIR and mx < 0.12 and mx - mn < 0.05: hairv.add(v)      # 새까만 머리카락(4번)도 자르기 아래까지 살림 (2026-12-05 턱 밑 자르기 시험)
            print("  자르기 아래 머리카락 점", len(hairv), "· 자르기 위 옷 점", len(clothv))
            CLOTHCO = {tuple(round(c, 5) for c in o.data.vertices[i].co) for i in clothv}
            HAIRCO = {tuple(round(c, 5) for c in o.data.vertices[i].co) for i in hairv}
            if FEATHER > 0 and (NECKCOL or (JAWLINE and "--몸한색" in a and (opt("--몸한색", "auto") != "목" or NECKLOW))):      # 목 아래 띠(--목띠 높이)의 그림 색을 깨끗한 목 색으로 점점 섞음 — 하얀 얼룩·경계선 없앰 (사용자 2026-11-26 앞목 경계 표시)
                tgt = np.median(np.array(NECKCOL), 0) if NECKCOL else None; n_ = 0; done_ = np.zeros((H_, W_), bool)
                if JAWLINE and "--몸한색" in a and opt("--몸한색", "auto") == "목" and NECKLOW: tgt = np.median(np.array(NECKLOW), 0); print("  A 턱선 위 피부색", tgt.round(3), "점", len(NECKLOW))
                elif JAWLINE and "--몸한색" in a and opt("--몸한색", "auto") not in ("auto", "목"): tgt = np.array([float(v) for v in opt("--몸한색", "").split(",")])
                def _jl(xx_): return np.minimum(JAWLINE[0] + JAWLINE[1] * xx_ * xx_, JAWLINE[3] if len(JAWLINE) > 3 else 9)
                # 턱선 자르기면 띠를 턱 밑 선 위로 (사용자 2026-12-05 '부착경계면을 조화롭게': 얼굴 피부 그림과 몸 한 색이 경계에서 딱 끊겼음)
                V_ = o.data.vertices
                for poly in o.data.polygons:
                    zs_ = [V_[i].co.z for i in poly.vertices]
                    if JAWLINE:
                        cs_ = [V_[i].co for i in poly.vertices]; dz_ = [c.z - float(_jl(c.x)) for c in cs_]
                        if min(dz_) > FEATHER or max(dz_) < -0.01 or min(c.y for c in cs_) > JAWLINE[4] + 0.01: continue
                    elif min(zs_) > CUT + FEATHER or max(zs_) < CUT - 0.01: continue
                    lis = list(poly.loop_indices)
                    for t_ in range(1, len(lis) - 1):
                        tri = [lis[0], lis[t_], lis[t_ + 1]]
                        uv = np.array([tuple(uvd[li].uv) for li in tri]) * [W_, H_]
                        xyz = np.array([tuple(V_[o.data.loops[li].vertex_index].co) for li in tri])
                        x0, y0 = np.floor(uv.min(0)).astype(int); x1, y1 = np.ceil(uv.max(0)).astype(int)
                        if x1 - x0 > 200 or y1 - y0 > 200: continue
                        xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); pts = np.stack([xs.ravel() + 0.5, ys.ravel() + 0.5], 1)
                        Tm = np.array([[uv[0, 0] - uv[2, 0], uv[1, 0] - uv[2, 0]], [uv[0, 1] - uv[2, 1], uv[1, 1] - uv[2, 1]]])
                        if abs(np.linalg.det(Tm)) < 1e-9: continue
                        l12 = np.linalg.solve(Tm, (pts - uv[2]).T).T; L = np.column_stack([l12, 1 - l12.sum(1)]); ins = (L >= -0.35).all(1)   # 삼각형 둘레도 칠함(그림 경계의 어두운 칸이 섞여 목 끝에 가는 검은 줄)
                        if not ins.any(): continue
                        q = np.clip(L[ins], 0, 1); q = (q / q.sum(1, keepdims=True)) @ xyz; pp = pts[ins].astype(int); xx = pp[:, 0].clip(0, W_ - 1); yy = pp[:, 1].clip(0, H_ - 1)
                        keep_ = ~done_[yy, xx]; xx, yy, q = xx[keep_], yy[keep_], q[keep_]
                        t = np.clip((q[:, 2] - (_jl(q[:, 0]) if JAWLINE else CUT)) / FEATHER, 0, 1); w = 1 - t * t * (3 - 2 * t)
                        cur = px[yy, xx, :3]; skin = (cur[:, 0] > cur[:, 1]) & (cur[:, 1] > cur[:, 2]) & (cur[:, 0] > 0.5)
                        if BROWNHAIR: w = w * ~((cur.max(1) < 0.8) & (cur.min(1) < 0.45) & (cur[:, 0] - cur[:, 2] > 0.08))      # 갈색 머리카락엔 목 색을 칠하지 않음(머리카락에 살색 띠)
                        w = w * (skin | ((w > 0.5) & ~(BLACKHAIR & (cur.max(1) < 0.15))))   # 새까만 머리카락은 목 색으로 칠하지 않음(머리 끝 살색 띠)          # 목 끝 가까이는 피부가 아니어도(그림 경계 어두운 칸) 칠함
                        px[yy, xx, :3] = cur * (1 - w[:, None]) + tgt * w[:, None]; done_[yy, xx] = True; n_ += int((w > 0).sum())
                img.pixels.foreach_set(px.ravel())
                tmpA = os.path.join(os.path.dirname(os.path.abspath(dst)), "_목띠.png"); img.filepath_raw = tmpA; img.file_format = "PNG"; img.save(); img.pack()
                print("  목 아래 띠 섞은 그림 점", n_, "색", tgt.round(3))
    bm = bmesh.new(); bm.from_mesh(o.data)
    if BISECT and len(bm.verts) > 10000:      # 자르는 높이에서 면을 반듯하게 갈라 끝이 톱니처럼 들쭉날쭉하지 않게 (사용자 2026-11-26 '목경계와 뒷머리카락')
        for zc in [CUT] + ([SIDECUT] if SIDECUT > CUT else []):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=(0, 0, zc), plane_no=(0, 0, 1))
        bm.verts.ensure_lookup_table(); bm.verts.index_update()
        hairv = {v.index for v in bm.verts if v.co.z < CUT - 1e-5 and tuple(round(c, 5) for c in v.co) in HAIRCO}   # 번호가 바뀌어 좌표로 다시 찾음
        clothv = {v.index for v in bm.verts if v.co.z >= CUT and v.co.z <= max(CUT + CLOTHUP, SIDECUT) and tuple(round(c, 5) for c in v.co) in CLOTHCO}
    def _below(co):    # A 좌표 점이 1번 목 끝(B 좌표 ZB)보다 아래인가
        return (co.z - CA) * S + CB < ZB(co.x * S, co.y * S + NB - NA * S) - 1e-5
    gone = [v for v in bm.verts if (v.co.z < CUT - 1e-5 and _below(v.co) and v.index not in hairv) or v.index in clothv
            ]   # 단발 끝은 머리카락 색 점만 자름(위 clothv) — 높이만 보고 자르면 목 옆 피부까지 잘려 깃 뒤로 구멍이 났음 (사용자 2026-11-26 '오른쪽 목 옆 구멍')          # 어깨 위 머리카락 끝(바깥으로 말린 곳): B 어깨가 좁아 떠 보여서 단발 끝을 고르게 자름
    if JAWLINE and len(bm.verts) > 10000:
        jz0, jk = JAWLINE[0], JAWLINE[1]; jr = JAWLINE[2] if len(JAWLINE) > 2 else 0.065; gs = set(gone); nj = 0
        jtop = JAWLINE[3] if len(JAWLINE) > 3 else 9; jy = JAWLINE[4] if len(JAWLINE) > 4 else 0.0   # 귀 밑 높이 한도(귓불 보호), 뒤로 어디까지(y)
        for v in bm.verts:
            x_, y_, z_ = v.co
            if v not in gs and v.index not in hairv and CUT - 1e-5 <= z_ < min(jz0 + jk * x_ * x_, jtop) - 0.002 and abs(x_) < jr and y_ < jy:
                gone.append(v); nj += 1
        print("  턱선 따라 지운 A 목 점", nj)
        # 목에 붙어 있던 안쪽 머리카락 겹(A 목을 지우면 너덜하게 드러남, 사용자 '더 위쪽 깔끔하게'): 목 축(x=0, y=-0.01)에서 --안머리 반지름 안, 앞·옆(y<0.02)
        HR = float(opt("--안머리", "0")); nh = 0; HRB, HBK = (float(v) for v in opt("--안머리뒤", "0,0.03").split(","))      # 목 옆·뒤쪽(축에서 뒤로 0.03 넘어 HBK 까지)은 반지름 HRB 안만 — 단발 안쪽에서 목으로 뻗은 선반 같은 조각(1번)
        AXY = float(opt("--목축y", "-0.01"))      # 목 축의 앞뒤 자리(A 좌표) — 4번은 -0.01, 1번은 얼굴이 4cm 뒤라 0.03
        if HR > 0:
            gs = set(gone)
            for v in bm.verts:
                x_, y_, z_ = v.co
                if v not in gs and z_ < min(jz0 + jk * x_ * x_, jtop) and y_ < AXY + HBK and (x_ * x_ + (y_ - AXY) ** 2) ** 0.5 < (HR if y_ < AXY + 0.03 else HRB) and (z_ < CUT or v.index in hairv):
                    gone.append(v); nh += 1
            print("  목에 붙은 안쪽 머리카락 점", nh)
    bmesh.ops.delete(bm, geom=gone, context="VERTS")
    if JAWLINE and len(bm.verts) > 10000 and int(opt("--경계다듬기", "0")) > 0:
        # 잘린 턱 밑 가장자리 톱니 다듬기 (사용자 2026-12-05 '부착경계면을 조화롭게'): 점 단위로 지워 들쭉날쭉한 가장자리 줄을
        #   줄을 따라 이웃 두 점 가운데로 여러 번 당김(가장자리 점만, 모양 키도 같이) → 매끈한 곡선, 바로 안쪽 한 줄 점도 절반만 따라와 꺾임 없음
        shl = list(bm.verts.layers.shape.values()); it_ = int(opt("--경계다듬기", "0"))
        def _rim(v):
            x_, y_, z_ = v.co
            jl_ = min(jz0 + jk * x_ * x_, jtop)     # 잘린 선 바로 곁만 (그림 이음선도 가장자리라 볼까지 당겨져 틈이 벌어졌음)
            return v.is_boundary and (abs(z_ - jl_) < 0.004 or abs(z_ - CUT) < 0.002) and y_ < JAWLINE[4] + 0.004 and (x_ * x_ + (y_ + 0.01) ** 2) ** 0.5 < 0.1
        rim = [v for v in bm.verts if _rim(v)]
        # 같은 자리 짝 점(그림 이음선)은 한 묶음으로 똑같이 움직임 (사용자 2026-12-05 '목쪽에 조금 갈라진 곳': 한쪽만 당겨 Y자 금이 생겼음)
        from mathutils.kdtree import KDTree as _KD
        kd_ = _KD(len(bm.verts))
        for v in bm.verts: kd_.insert(v.co, v.index)
        kd_.balance(); bm.verts.ensure_lookup_table()
        gid = {}; groups = []
        for v in rim:
            if v in gid: continue
            mem = [bm.verts[i_] for _, i_, _ in kd_.find_range(v.co, 1e-5)]
            for m_ in mem: gid[m_] = len(groups)
            groups.append(mem)
        twin = lambda v: len(groups[gid[v]]) > 1 if v in gid else False
        nbg = [set() for _ in groups]
        for g_, mem in enumerate(groups):
            for v in mem:
                for e in v.link_edges:
                    w_ = e.other_vert(v)
                    if e.is_boundary and w_ in gid and gid[w_] != g_ and not (twin(v) and twin(w_)):   # 이음선 가장자리(양 끝 모두 짝 점)는 이웃으로 안 봄
                        nbg[g_].add(gid[w_])
        pos = [mem[0].co.copy() for mem in groups]; start = [p_.copy() for p_ in pos]
        for _ in range(it_):
            pos = [(pos[g_] + (pos[a_] + pos[b_]) * 0.5) * 0.5 if len(nbg[g_]) == 2 and (a_ := sorted(nbg[g_])[0]) is not None and (b_ := sorted(nbg[g_])[1]) is not None else pos[g_] for g_ in range(len(groups))]
        ring = {}; rs = set(gid)
        for g_, mem in enumerate(groups):
            d_ = pos[g_] - start[g_]
            for v in mem:
                v.co += d_
                for L_ in shl: v[L_] += d_
                for e in v.link_edges:
                    w_ = e.other_vert(v)
                    if w_ not in rs: ring.setdefault(w_, []).append(d_)
        for w_, ds in ring.items():
            d_ = sum(ds, _V((0, 0, 0))) / len(ds) * 0.5; w_.co += d_
            for L_ in shl: w_[L_] += d_
        rim = groups
        print("  턱 밑 가장자리 다듬은 점", len(rim), "· 따라온 안쪽 점", len(ring))
    if JAWLINE and len(bm.verts) > 10000 and "--목조임" in a:
        # 목 두께 줄이기 (사용자 2026-12-05 '목두께를 줄이라고 똑같이'): 몸 목을 목_굵게.py 로 가늘게 한 만큼 A 의 남은 목(턱 밑 선 아래·뒷목)도 같은 배율로 목 축 쪽으로,
        #   턱 밑 선 위 --목조임 의 두 번째 값(띠) 동안 점점 1 로 → 턱·볼은 그대로, 주름 없이
        ff, band = [float(v) for v in opt("--목조임", "0.92,0.02").split(",")]
        shl = list(bm.verts.layers.shape.values()); nn = 0
        for v in bm.verts:
            x_, y_, z_ = v.co; r_ = (x_ * x_ + (y_ + 0.01) ** 2) ** 0.5
            if r_ > 0.095 or z_ < CUT - 0.05: continue
            jl = min(jz0 + jk * x_ * x_, jtop); t_ = min(max((z_ - jl) / band, 0), 1); w_ = 1 - t_ * t_ * (3 - 2 * t_)
            if w_ <= 0: continue
            kk = 1 - (1 - ff) * w_; d_ = _V((x_ * (kk - 1), (y_ + 0.01) * (kk - 1), 0))
            v.co += d_
            for L_ in shl: v[L_] += d_
            nn += 1
        print("  A 남은 목 조인 점", nn, "배율", ff)
    if JAWLINE and len(bm.verts) > 10000 and float(opt("--가장자리안으로", "0")) > 0:
        # 잘린 턱 밑 가장자리를 목 안쪽(축 쪽)·위로 말아 넣음 → B 목 바깥으로 들뜬 톱니 가장자리가 턱 그늘 속으로 숨음
        dd = float(opt("--가장자리안으로", "0")); nb = 0
        for v in bm.verts:
            if not v.is_boundary: continue
            x_, y_, z_ = v.co
            if z_ < CUT - 0.003 or z_ > min(jz0 + jk * x_ * x_, jtop) + 0.004 or y_ > JAWLINE[4] + 0.005 if len(JAWLINE) > 4 else y_ > 0.005: continue
            r_ = (x_ * x_ + (y_ + 0.01) ** 2) ** 0.5
            if r_ < 1e-4: continue
            v.co.x -= x_ / r_ * dd; v.co.y -= (y_ + 0.01) / r_ * dd; v.co.z += dd * 0.5; nb += 1
        print("  턱 밑 가장자리 안으로 말아 넣은 점", nb)
    # 예전에 구멍을 메운 어두운 덧댐(재질 이름 '틈막음')은 목 둘레에 검은 띠로 보였음 → 지움 (사용자 2026-11-26 '목 이음매')
    fill_mi = {i for i, m in enumerate(o.data.materials) if m and "틈막음" in m.name}
    if fill_mi:
        ff = [f for f in bm.faces if f.material_index in fill_mi]
        bmesh.ops.delete(bm, geom=ff, context="FACES_ONLY"); print("  덧댐 면 지움", len(ff))
        lone = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=lone, context="VERTS")
    # 자른 곳 근처에 떨어져 남은 작은 조각(옷 끄트머리·머리카락 부스러기·목 옆 잔재) 지우기 (사용자 2026-11-26 '옆쪽 목주변의 잔재들 삭제')
    from mathutils.kdtree import KDTree
    b2 = bm.copy() if len(bm.verts) > 10000 else bmesh.new()   # 얼굴·몸 그물만 (이·입속은 작아서 통째로 지워졌음)
    bmesh.ops.remove_doubles(b2, verts=b2.verts, dist=1e-4)   # 그림 이음선에서 같은 자리 점이 둘로 나뉘어 있음 → 붙여서 조각을 셈
    b2.verts.ensure_lookup_table(); seen = set(); smallco = []
    for v0 in b2.verts:
        if v0.index in seen: continue
        st = [v0]; isl = []; seen.add(v0.index)
        while st:
            v = st.pop(); isl.append(v)
            for e in v.link_edges:
                w_ = e.other_vert(v)
                if w_.index not in seen: seen.add(w_.index); st.append(w_)
        if len(isl) < ISLMIN and min(v.co.z for v in isl) < CUT + CLOTHUP + 0.02: smallco += [v.co.copy() for v in isl]
    b2.free(); small = []
    if smallco:
        kd = KDTree(len(smallco))
        for i, c in enumerate(smallco): kd.insert(c, i)
        kd.balance(); small = [v for v in bm.verts if kd.find(v.co)[2] < 2e-4]
    if small: bmesh.ops.delete(bm, geom=small, context="VERTS"); print("  목 근처 작은 조각 점", len(small))
    if FILLHOLE and len(bm.verts) > 10000:
        # 목 옆 구멍 메우기 (사용자 2026-11-26 '오른쪽 목 옆에 구멍도 메워주고'): 1번은 목 옆에 머리카락이 붙어 있던 자리에 피부가 없어
        # 머리카락 조각을 지우면 구멍이 남음 → 같은 자리 점을 붙여 본 진짜 테두리 고리 중 목 높이의 작은 고리를 면으로 메우고 깨끗한 목 피부 그림 자리를 입힘
        b3 = bm.copy(); bmesh.ops.remove_doubles(b3, verts=b3.verts, dist=1e-4); b3.edges.ensure_lookup_table()
        bnd = [e for e in b3.edges if e.is_boundary]; used = set(); loops_ = []
        adj = {}
        for e in bnd:
            for v in e.verts: adj.setdefault(v.index, []).append(e)
        for e0 in bnd:
            if e0.index in used: continue
            ring_ = [e0.verts[0]]; cur = e0.verts[1]; prev = e0; used.add(e0.index); ok = True
            while cur.index != ring_[0].index:
                ring_.append(cur); nx_ = [e for e in adj.get(cur.index, []) if e.index not in used]
                if not nx_: ok = False; break
                prev = nx_[0]; used.add(prev.index); cur = prev.other_vert(cur)
                if len(ring_) > 400: ok = False; break
            if ok: loops_.append([v.co.copy() for v in ring_])
        from mathutils.kdtree import KDTree as _KD
        kd2 = _KD(len(bm.verts))
        for v in bm.verts: kd2.insert(v.co, v.index)
        kd2.balance(); bm.verts.ensure_lookup_table(); uvl = bm.loops.layers.uv.active; nf = 0
        skin_uv = None
        for f in bm.faces:      # 깨끗한 목 피부 자리(앞 가운데, 자른 곳 위 4cm)의 그림 좌표
            c = f.calc_center_median()
            if abs(c.x) < 0.01 and c.y < 0 and CUT + 0.035 < c.z < CUT + 0.045: skin_uv = f.loops[0][uvl].uv.copy(); break
        for ring_ in loops_:
            zs_ = [c.z for c in ring_]; xs_ = [c.x for c in ring_]
            per = sum((ring_[i] - ring_[i - 1]).length for i in range(len(ring_)))
            if min(zs_) < CUT + 0.004 or max(zs_) > CUT + 0.12 or per > 0.12 or max(abs(x) for x in xs_) > 0.085: continue   # 자른 목 끝 고리·큰 고리는 아님
            vs_ = []
            for c in ring_:
                _, i_, d_ = kd2.find(c)
                if d_ < 2e-4 and bm.verts[i_] not in vs_: vs_.append(bm.verts[i_])
            if len(vs_) < 3: continue
            try: nfc = bm.faces.new(vs_)
            except ValueError: continue
            res = bmesh.ops.triangulate(bm, faces=[nfc]); nf += 1
            cen = sum((v.co for v in vs_), vs_[0].co * 0) / len(vs_)
            for tf in res["faces"]:
                if tf.normal.dot(tf.calc_center_median() - _V((0, cen.y + 0.03, tf.calc_center_median().z))) < 0: tf.normal_flip()
                if skin_uv is not None:
                    for lp in tf.loops: lp[uvl].uv = skin_uv
        b3.free(); print("  목 옆 구멍 메움", nf, "곳")
    bm.to_mesh(o.data); bm.free()
    if not len(o.data.vertices): bpy.data.objects.remove(o); continue
    _nod(o.data)        # 자른 뒤에 숙임 (자르기 전에 숙이면 턱선 자르기가 숙인 턱을 잘랐음)
    o.data.transform(T, shape_keys=True)
    if neckB is not None and SNAP > 0 and len(o.data.vertices) > 10000:
        # 목 아래 끝 띠(--이음 높이)를 B 목 원래 겉면으로 옆(가운데 축에서 바깥 방향)으로 옮김 → 1번 목 끝이 2번 목에 턱 없이 이어짐
        # (사용자 2026-11-26 '체크부분 목선 부드럽게': 1번 목 끝이 2번 목보다 3mm 바깥에 떠서 가로선이 보였음). 위로 갈수록 덜 (부드러운 곡선)
        from mathutils import Vector as _V3
        zb = CB + (CUT - CA) * S; band = SNAP * S; n_ = 0
        ring = [p_ for p_ in _vB if zb - 0.01 < p_.z < zb + band + 0.01 and abs(p_.x) < 0.08 and p_.y < 0.13]
        cy_ = sum(p_.y for p_ in ring) / len(ring) if ring else 0.0
        kb_ = o.data.shape_keys.key_blocks if o.data.shape_keys else []
        for v in o.data.vertices:
            zb = ZB(v.co.x, v.co.y)
            if v.co.z >= zb + band: continue
            d = _V3((v.co.x, v.co.y - cy_, 0.0))
            if d.length < 1e-6: continue
            d.normalize(); org = _V3((0.0, cy_, v.co.z)); hit = neckB.ray_cast(org, d, 0.2)
            if hit[0] is None: continue
            rB = (hit[0] - org).length; rA = _V3((v.co.x, v.co.y - cy_, 0)).length
            if abs(rB - rA) > 0.02: continue
            t = max(v.co.z - zb, 0) / band; w_ = 1 - t * t * (3 - 2 * t)
            tuck = 0.0015 * max(0.0, 1 - t / 0.35)     # 맨 아래 끝은 2번 겉면 1.5mm 안으로 숨김 — 두 겉면이 딱 겹치면 검은 줄(그림자 자국)이 생겼음
            dd = d * ((rB - tuck - rA) * w_); v.co += dd; n_ += 1
            for kb in kb_: kb.data[v.index].co += dd
        print("  목 끝 띠를 B 겉면에 맞춘 점", n_, "가운데 y", round(cy_, 3)); NECKCY = cy_
    o.vertex_groups.clear()
    gh, gn = o.vertex_groups.new(name=HEAD), o.vertex_groups.new(name=NECK)
    for v in o.data.vertices:
        t = min(max((v.co.z - N0) / (N1 - N0), 0.0), 1.0)
        if t > 0: gh.add([v.index], t, "REPLACE")
        if t < 1: gn.add([v.index], 1 - t, "REPLACE")
    o.parent = armB; o.matrix_parent_inverse = armB.matrix_world.inverted()
    md = o.modifiers.new("Armature", "ARMATURE"); md.object = armB
    keep.append(o); print("옮긴 조각", o.name, len(o.data.vertices), "점", "키", [k.name for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else [])
for o in list(objsA):
    try:
        if o not in keep: bpy.data.objects.remove(o)
    except ReferenceError: pass       # 자르기 아래만 있어 위에서 이미 지운 그물
mainA = max(keep, key=lambda x: len(x.data.vertices))
bvhA = BVHTree.FromPolygons([v.co.copy() for v in mainA.data.vertices], [list(f.vertices) for f in mainA.data.polygons])   # A 는 세상 좌표로 굳혀 둠
ZBOT = CB + (CUT - CA) * S
if SECTION:
    # 목 단면 맞춤 (사용자 2026-12-05 '합칠 경우 목의 사이즈와 단면을 동일하게 해서 결합'): 이음 높이(ZBOT)에서 각도마다 A 목 반지름을 재서
    #   B 목을 그 단면과 같게(1mm 안쪽) — 이음 높이와 그 위는 같게, 아래로 --단면띠 동안 점점 원래 B 목으로. 이음 위는 더 좁게(A 목 안으로). A 는 그대로(--이음 0 과 함께 씀)
    from mathutils import Vector as _VS
    VB_ = np.array([tuple(p_) for p_ in _vB])      # 가운데는 B 목에서(A 는 목 둘레에 머리카락이 섞여 가운데가 뒤로 갔음)
    rg_ = VB_[(np.abs(VB_[:, 2] - ZBOT) < 0.004) & (np.abs(VB_[:, 0]) < 0.07) & (VB_[:, 1] > -0.12) & (VB_[:, 1] < 0.09)]
    cxs, cys = (rg_[:, 0].min() + rg_[:, 0].max()) / 2, (rg_[:, 1].min() + rg_[:, 1].max()) / 2
    th_ = np.linspace(-np.pi, np.pi, 73); rA_, rB_ = [], []
    for t_ in th_:
        d_ = _VS((np.cos(t_), np.sin(t_), 0))
        hA = bvhA.ray_cast(_VS((cxs, cys, ZBOT + 0.003)), d_, 0.2); hB = neckB.ray_cast(_VS((cxs, cys, ZBOT)), d_, 0.2) if neckB else (None,)
        rA_.append((hA[0] - _VS((cxs, cys, ZBOT + 0.003))).length if hA[0] is not None else np.nan)
        rB_.append((hB[0] - _VS((cxs, cys, ZBOT))).length if hB[0] is not None else np.nan)
    rA_, rB_ = np.array(rA_), np.array(rB_); ok_ = ~np.isnan(rA_) & ~np.isnan(rB_)
    q_ = np.where(ok_, rA_ * 0.98 / np.where(ok_, rB_, 1), np.nan)      # 이음 높이에서 A 목보다 2% 안쪽
    good = ok_ & (np.abs(q_ - 1) < 0.2)                         # 머리카락·깃까지 간 광선(뒤쪽)은 빼고 그 자리는 잘 잰 곳의 가운데값
    ratio = np.where(good, q_, np.median(q_[good]) if good.any() else 1.0)
    ratio = np.convolve(np.pad(ratio, 3, mode="wrap"), np.ones(7) / 7, "valid")
    print("  각도별 A/B 반지름(mm):", " ".join(f"{int(np.degrees(t))}:{a_*1000:.0f}/{b_*1000:.0f}" for t, a_, b_ in list(zip(th_, rA_, rB_))[::6]))
    print(f"목 단면 맞춤: 가운데 ({cxs:+.3f},{cys:+.3f}) A 반지름 {np.nanmin(rA_):.3f}~{np.nanmax(rA_):.3f} B {np.nanmin(rB_):.3f}~{np.nanmax(rB_):.3f} 배율 {ratio.min():.2f}~{ratio.max():.2f}")
    mwS = bodyB.matrix_world; MS = np.array(mwS); MSi = np.linalg.inv(MS)
    meS = bodyB.data; nS = len(meS.vertices); PS = np.empty(nS * 3); meS.vertices.foreach_get("co", PS); PW = PS.reshape(-1, 3) @ MS[:3, :3].T + MS[:3, 3]
    matsS = [m.name.lower() if m else "" for m in meS.materials]; fmi = np.empty(len(meS.polygons), np.int64); meS.polygons.foreach_get("material_index", fmi)
    inM1 = np.zeros(nS, bool)
    for f_ in meS.polygons:
        if M1 in matsS[f_.material_index]: inM1[list(f_.vertices)] = True
    dx_, dy_ = PW[:, 0] - cxs, PW[:, 1] - cys; rr_ = np.hypot(dx_, dy_); ang = np.arctan2(dy_, dx_)
    t_z = np.clip((PW[:, 2] - (ZBOT - SECBAND)) / SECBAND, 0, 1); w_ = t_z * t_z * (3 - 2 * t_z)
    near = inM1 & (PW[:, 2] > ZBOT - SECBAND) & (rr_ < np.interp(ang, th_, rB_ if ok_.all() else np.interp(th_, th_[ok_], rB_[ok_])) * 1.6) & (PW[:, 2] < DEL + 0.05)
    # 위로 갈수록 좁게 (사용자 2026-12-05 '몸통의 목은 상단으로 갈수록 좁게 해서 이식할 얼굴이 잘 결합되도록'):
    #   이음 아래 --단면띠 동안 원래 B → A 단면 98%, 이음 위 1.5cm 동안 더 좁아져 90% (A 목 안에 숨음)
    up_ = np.clip((PW[:, 2] - ZBOT) / 0.015, 0, 1); up_ = up_ * up_ * (3 - 2 * up_)
    f_ = (1 + (np.interp(ang, th_, ratio) - 1) * w_) * (1 - (1 - 0.90 / 0.98) * up_)
    if FOLLOW:
        # 이음 위는 A 목 겉면을 따라 바로 안쪽(--목따라 on, 사용자 2026-12-05 목 뒤 옆 턱진 곳 '안 보이게'): A 목이 깃에 가려 있다 지워져 뚫린 곳(광선이 머리카락까지 감)은
        #   좁히지 않고 이음 높이의 A 단면 그대로 → B 목이 그 구멍을 메움
        nf = 0
        for i in np.where(near & (PW[:, 2] > ZBOT))[0]:
            r0 = rr_[i] * np.interp(ang[i], th_, ratio)       # 이음 높이 A 단면(98%) 기준 반지름
            o_ = _VS((cxs, cys, PW[i, 2])); h_ = bvhA.ray_cast(o_, _VS((np.cos(ang[i]), np.sin(ang[i]), 0)), 0.2)
            if h_[0] is not None and 0.6 * r0 < (h_[0] - o_).length < 1.12 * r0:
                f_[i] = (h_[0] - o_).length * 0.985 / max(rr_[i], 1e-6)
            else:
                f_[i] = r0 / max(rr_[i], 1e-6); nf += 1
        print("  목따라: A 겉면 없는(구멍) 점", nf)
    D_ = np.zeros_like(PW); D_[near, 0] = dx_[near] * (f_[near] - 1); D_[near, 1] = dy_[near] * (f_[near] - 1)
    DL = D_ @ MSi[:3, :3].T
    if meS.shape_keys:
        for kb in meS.shape_keys.key_blocks:
            c_ = np.empty(nS * 3); kb.data.foreach_get("co", c_); kb.data.foreach_set("co", (c_.reshape(-1, 3) + DL).ravel())
    meS.vertices.foreach_set("co", (PS.reshape(-1, 3) + DL).ravel()); meS.update()
    _vB = [mwS @ v.co for v in meS.vertices]
    print("  B 목 단면 맞춘 점", int(near.sum()))

def tex_of(obj, pick_skin=True):
    """그 그물의 겉면 색 그림(여러 개면 피부색이 가장 많은 것)"""
    ims = [n.image for m in obj.data.materials if m and m.node_tree for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image]
    def sk(im):
        q = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(q); q = q.reshape(-1, 4)[::97, :3]
        return float(((q[:, 0] > q[:, 1]) & (q[:, 1] > q[:, 2])).mean())
    if not ims: return None
    return max(ims, key=sk) if pick_skin else ims[0]      # A 는 첫 그림(목띠 섞기와 같은 그림) — 피부 비율로 고르면 다른 그림이 잡혔음

if NECKLACE:   # 목걸이 줄 살리기 (사용자 2026-11-26 '목걸이 선을 살려줘'): B 그림에 그려진 줄 중 A 목에 가려지는 곳(목 옆·뒤)을 A 목 그림의 같은 자리에 옮겨 그림
    mwB_ = bodyB.matrix_world; matsB_ = [m.name.lower() if m else "" for m in bodyB.data.materials]
    miB = next(i for i, m in enumerate(matsB_) if M1 in m)
    imB = tex_of(bodyB); WB, HB = imB.size; pxB = np.empty(WB * HB * 4, np.float32); imB.pixels.foreach_get(pxB); pxB = pxB.reshape(HB, WB, 4)
    uvB = bodyB.data.uv_layers.active.data; VB = bodyB.data.vertices; chain = []
    for poly in bodyB.data.polygons:
        if poly.material_index != miB: continue
        zs_ = [(mwB_ @ VB[i].co).z for i in poly.vertices]
        if max(zs_) < 1.40 or min(zs_) > DEL + 0.04: continue
        lis = list(poly.loop_indices)
        for t_ in range(1, len(lis) - 1):
            tri = [lis[0], lis[t_], lis[t_ + 1]]
            uv = np.array([tuple(uvB[li].uv) for li in tri]) * [WB, HB]; xyz = np.array([tuple(mwB_ @ VB[bodyB.data.loops[li].vertex_index].co) for li in tri])
            x0, y0 = np.floor(uv.min(0)).astype(int); x1, y1 = np.ceil(uv.max(0)).astype(int)
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); P = np.stack([xs.ravel() + 0.5, ys.ravel() + 0.5], 1)
            Tm = np.array([[uv[0, 0] - uv[2, 0], uv[1, 0] - uv[2, 0]], [uv[0, 1] - uv[2, 1], uv[1, 1] - uv[2, 1]]])
            if abs(np.linalg.det(Tm)) < 1e-12: continue
            l_ = np.linalg.solve(Tm, (P - uv[2]).T).T; L = np.column_stack([l_, 1 - l_.sum(1)]); ins = (L >= 0).all(1)
            q = L[ins] @ xyz; pp = P[ins].astype(int); c = pxB[pp[:, 1].clip(0, HB - 1), pp[:, 0].clip(0, WB - 1), :3]
            mx, mn = c.max(1), c.min(1); ok = (mx - mn < 0.10) & (mx < 0.62) & (mx > 0.15) & (q[:, 1] < 0.12) & (q[:, 2] > min(ZBOT, 1.40) - 0.01)
            chain += [(tuple(q[k]), c[k]) for k in np.where(ok)[0]]
    imA = tex_of(mainA, False); WA, HA = imA.size; pxA = np.empty(WA * HA * 4, np.float32); imA.pixels.foreach_get(pxA); pxA = pxA.reshape(HA, WA, 4)
    uvA = mainA.data.uv_layers.active.data; nA = 0
    from mathutils import Vector as _V2
    from mathutils.geometry import barycentric_transform
    for co_, c in chain:
        hit = bvhA.find_nearest(_V2(co_))
        if hit[0] is None or hit[3] > 0.004 or hit[0].z < ZB(hit[0].x, hit[0].y) - 0.0005: continue   # 1번 목 겉면에 닿는 점만 (아래 점이 목 끝 가장자리에 몰려 가로줄이 됐음)
        poly = mainA.data.polygons[hit[2]]; vi = list(poly.vertices)[:3]; li = list(poly.loop_indices)[:3]
        P3 = [mainA.data.vertices[i].co for i in vi]; U3 = [_V2((*uvA[k].uv, 0)) for k in li]
        uvp = barycentric_transform(hit[0], P3[0], P3[1], P3[2], U3[0], U3[1], U3[2])
        x_, y_ = int(uvp.x * WA), int(uvp.y * HA)
        for dx in (0, 1):
            for dy in (0, 1):
                if 0 <= x_ + dx < WA and 0 <= y_ + dy < HA: pxA[y_ + dy, x_ + dx, :3] = c * 0.9; nA += 1
    if nA:
        imA.pixels.foreach_set(pxA.ravel()); tmpN = os.path.join(os.path.dirname(os.path.abspath(dst)), "_목걸이.png")
        imA.filepath_raw = tmpN; imA.file_format = "PNG"; imA.save(); imA.pack()
    print("목걸이 줄 옮겨 그린 점", len(chain), "→ 그림 칸", nA)

# B 머리 지우기
mw = bodyB.matrix_world; mats = [m.name.lower() if m else "" for m in bodyB.data.materials]
bm = bmesh.new(); bm.from_mesh(bodyB.data); bm.verts.ensure_lookup_table()
gone = set()
for f in bm.faces:
    nm = mats[f.material_index] if f.material_index < len(mats) else ""
    lim = DEL if M1 in nm else DEL2 if M2 in nm else None
    if lim is None:
        # 옷(몸 재질) 중 목을 감싸는 안쪽 띠: B 의 굵은 목 안에 숨어 있었는데 A 목이 가늘어 검은 띠로 드러났음 (사용자 2026-11-26 '목 이음매')
        if COLLAR > 0:
            ps_ = [mw @ v.co for v in f.verts]
            if min(p.z for p in ps_) > COLLAR and max(abs(p.x) for p in ps_) < 0.075 and min(p.y for p in ps_) < 0.06: gone.add(f)
        # 옷 조각 중 A 목 겉면 안쪽·바로 위(2mm)에 있는 것 = 원래 B 목 속에 숨어 있던 깃 안쪽 → A 목 밖으로 검은 점처럼 튀어나옴 → 지움 (사용자 '오른쪽 목 옆 구멍')
        ps_ = [mw @ v.co for v in f.verts]; cz = sum(p.z for p in ps_) / len(ps_)
        if cz > ZBOT + 0.003 and abs(sum(p.x for p in ps_) / len(ps_)) < 0.08:
            from mathutils import Vector as _V4
            cx_, cyy = sum(p.x for p in ps_) / len(ps_), sum(p.y for p in ps_) / len(ps_)
            d4 = _V4((cx_, cyy - NECKCY, 0));
            if d4.length > 1e-6:
                d4.normalize(); o4 = _V4((0, NECKCY, cz)); h4 = neckB.ray_cast(o4, d4, 0.2) if neckB else (None,)
                # 원래 B 목 겉면 안쪽·바로 바깥(4mm)에 있던 옷 = B 목에 가려 안 보이던 깃 안쪽 → 이제 드러나 검은 점
                if h4[0] is not None and _V4((cx_, cyy - NECKCY, 0)).length < (h4[0] - o4).length + 0.004: gone.add(f)
        continue
    ps_ = [mw @ v.co for v in f.verts]
    if max(p.z for p in ps_) > lim or (min(p.y for p in ps_) > BACKY and max(p.z for p in ps_) > 1.2): gone.add(f)   # 뒷머리(묶은 머리)도
# 목색 맞추기: B 머리 재질 그림(남는 곳 = 목 아래·가슴)을 A 목 피부색 쪽으로 (채널마다 배율)
if NECKCOL and opt("--목색", "on") != "off":
    mi = next(i for i, m in enumerate(mats) if M1 in m); mat = bodyB.data.materials[mi]
    img = next((n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and "color" in n.image.name.lower()), None) or \
          next((n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image), None)
    W_, H_ = img.size; px = np.empty(W_ * H_ * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H_, W_, 4)
    uvd = bodyB.data.uv_layers.active.data; cols = []
    for poly in bodyB.data.polygons:
        if poly.material_index != mi: continue
        for li in poly.loop_indices:
            co_ = mw @ bodyB.data.vertices[bodyB.data.loops[li].vertex_index].co
            if DEL - 0.05 < co_.z < DEL and abs(co_.x) < 0.035 and co_.y < 0.02:
                u, w = uvd[li].uv; cols.append(px[min(int(w * H_), H_ - 1) % H_, min(int(u * W_), W_ - 1) % W_, :3])
    if cols:
        ga = np.median(np.array(NECKCOL), 0); gb = np.median(np.array(cols), 0); k = np.clip(ga / np.maximum(gb, 1e-3), 0.5, 2.0) * FIXCOL
        rgb_ = px[..., :3]; skin_ = ((rgb_[..., 0] > rgb_[..., 1]) & (rgb_[..., 1] > rgb_[..., 2]) & (rgb_[..., 0] > 0.3))[..., None]   # 피부만 (목걸이·옷은 그대로)
        if ANALYZE:
            # 1번 목 피부 색 분석 → 2번 목·가슴에 적용 (사용자 2026-11-26 '1번 목 색상분석해서 2번 목부분 적용'):
            # Lab 색 공간에서 2번 피부의 평균·퍼짐(표준편차)을 1번 목 피부의 평균·퍼짐으로 옮김(밝기·붉은 기·노란 기와 얼룩 정도까지) → 그 위에 --목색보정(촬영 차이)
            def _lab(c):
                c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
                X = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]])
                X = X / np.array([0.9505, 1.0, 1.089]); f_ = np.where(X > 0.008856, np.cbrt(X), 7.787 * X + 16 / 116)
                return np.stack([116 * f_[..., 1] - 16, 500 * (f_[..., 0] - f_[..., 1]), 200 * (f_[..., 1] - f_[..., 2])], -1)
            def _rgb(L):
                fy = (L[..., 0] + 16) / 116; fx = fy + L[..., 1] / 500; fz = fy - L[..., 2] / 200
                F = np.stack([fx, fy, fz], -1); X = np.where(F ** 3 > 0.008856, F ** 3, (F - 16 / 116) / 7.787) * np.array([0.9505, 1.0, 1.089])
                c = X @ np.linalg.inv(np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]))
                c = np.clip(c, 0, 1); return np.where(c > 0.0031308, 1.055 * c ** (1 / 2.4) - 0.055, 12.92 * c)
            la = _lab(np.array(NECKCOL)); lb = _lab(np.array(cols)); ma, sa = la.mean(0), la.std(0) + 1e-3; mb, sb = lb.mean(0), lb.std(0) + 1e-3
            sc_ = np.clip(sa / sb, 0.5, 2.0); m2 = skin_[..., 0]
            Lp = _lab(rgb_[m2]); Lp = (Lp - mb) * sc_ + ma; new_ = np.clip(_rgb(Lp) * FIXCOL, 0, 1)
            out_ = rgb_.copy(); out_[m2] = new_; px[..., :3] = out_; img.pixels.foreach_set(px.ravel())
            print("목색 분석 1번 Lab 평균", ma.round(1), "퍼짐", sa.round(1), "/ 2번", mb.round(1), lb.std(0).round(1))
        else:
            px[..., :3] = np.where(skin_, np.clip(rgb_ * k, 0, 1), rgb_); img.pixels.foreach_set(px.ravel())
        tmp = os.path.join(os.path.dirname(os.path.abspath(dst)), "_목색맞춤.png"); img.filepath_raw = tmp; img.file_format = "PNG"; img.save(); img.pack()
        print("목색 맞춤 A", ga.round(3), "B", gb.round(3), "배율", k.round(3))
# 몸 재질(손 등) 피부도 밝기·색조 맞춤 (사용자 2026-11-26 '2번 몸색을 조금 밝게, 색조를 조금 조절') — --몸색보정 r,g,b
if BODYFIX is not None:
    for mi_, m_ in enumerate(bodyB.data.materials):
        if not m_ or M1 in m_.name.lower() or M2 in m_.name.lower(): continue
        ims_ = [n.image for n in m_.node_tree.nodes if n.type == "TEX_IMAGE" and n.image]
        if not ims_: continue
        def _sk(im):
            q = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(q); q = q.reshape(-1, 4)[::97, :3]
            return float(((q[:, 0] > q[:, 1]) & (q[:, 1] > q[:, 2]) & (q[:, 0] > 0.4)).mean())
        imb = max(ims_, key=_sk); Wb, Hb = imb.size; pb = np.empty(Wb * Hb * 4, np.float32); imb.pixels.foreach_get(pb); pb = pb.reshape(Hb, Wb, 4)
        rgb_ = pb[..., :3]; sk_ = ((rgb_[..., 0] > rgb_[..., 1]) & (rgb_[..., 1] > rgb_[..., 2]) & (rgb_[..., 0] > 0.3) & (rgb_[..., 0] - rgb_[..., 2] > 0.08))[..., None]
        pb[..., :3] = np.where(sk_, np.clip(rgb_ * BODYFIX, 0, 1), rgb_); imb.pixels.foreach_set(pb.ravel())
        tmpb = os.path.join(os.path.dirname(os.path.abspath(dst)), f"_몸색_{mi_}.png"); imb.filepath_raw = tmpb; imb.file_format = "PNG"; imb.save(); imb.pack()
        print("몸 재질 피부 색 보정", m_.name, BODYFIX)
# 한 색 몸(0번 마네킹)을 얼굴 목 색으로 (--몸한색 auto 또는 r,g,b 그림 색, 2026-12-05 0번 몸 + 4번 얼굴 시험: 하얀 몸에 살색 얼굴이 따로 놀았음)
ONECOL = opt("--몸한색", "")
if ONECOL:
    c_ = np.median(np.array(NECKLOW), 0) if ONECOL == "목" and NECKLOW else np.median(np.array(NECKCOL), 0) if ONECOL == "auto" and NECKCOL else np.array([float(v) for v in ONECOL.split(",")])
    lin_ = np.where(c_ <= 0.04045, c_ / 12.92, ((c_ + 0.055) / 1.055) ** 2.4)      # 그림 색(sRGB) → 재질 색(선형)
    for m_ in bodyB.data.materials:
        if not m_ or not m_.node_tree: continue
        for n_ in m_.node_tree.nodes:
            if n_.type == "BSDF_PRINCIPLED":
                for l_ in list(n_.inputs["Base Color"].links): m_.node_tree.links.remove(l_)     # 마네킹 한 색 그림 대신
                n_.inputs["Base Color"].default_value = (*lin_, 1); print("몸 한 색", m_.name, np.round(c_, 3))
bmesh.ops.delete(bm, geom=list(gone), context="FACES")
# 머리를 지운 뒤 목 근처에 떨어져 남은 작은 옷 조각(깃 안쪽 끄트머리 몇 면)은 1번 목 앞에 검은 점처럼 보였음 → 지움 (사용자 '오른쪽 목 옆 구멍')
bm.faces.ensure_lookup_table(); seenf = set(); lone = []
for f0 in bm.faces:
    if f0.index in seenf: continue
    st = [f0]; isl = []; seenf.add(f0.index)
    while st:
        f = st.pop(); isl.append(f)
        for e in f.edges:
            for g in e.link_faces:
                if g.index not in seenf: seenf.add(g.index); st.append(g)
    if len(isl) < 40 and max((mw @ v.co).z for f in isl for v in f.verts) > ZBOT - 0.01 and min((mw @ v.co).z for f in isl for v in f.verts) > 1.3:
        lone += isl
if lone: bmesh.ops.delete(bm, geom=lone, context="FACES"); print("B 목 근처 작은 조각 면 지움", len(lone))
if PUSHIN:   # 겹친 곳의 B 목을 A 목 안쪽으로 밀어 넣음 → 틈 없이 겹치고 B 가 A 밖으로 삐져나오지 않음
    # 목 가운데 축에서 바깥으로 같은 높이의 A 겉면을 찾아(광선) 그보다 3mm 안쪽으로 (A 목 끝 바로 아래 3mm 도 — 경계 위로 물결처럼 튀어나왔음)
    from mathutils import Vector as _V
    mi = next(i for i, m in enumerate(mats) if M1 in m); inv = mw.inverted(); n_ = 0
    vs = [v for v in {v for f in bm.faces if f.material_index == mi for v in f.verts} if (mw @ v.co).z > min(ZBOT, ZB((mw @ v.co).x, (mw @ v.co).y)) - 0.001]
    if vs:
        cy = sum((mw @ v.co).y for v in vs) / len(vs)
        for v in vs:
            p = mw @ v.co; zbl = ZB(p.x, p.y); zz = max(p.z, zbl + 0.0015)
            d = _V((p.x, p.y - cy, 0.0))
            if d.length < 1e-6: continue
            d.normalize(); hit = bvhA.ray_cast(_V((0.0, cy, zz)), d, 0.2)
            if hit[0] is None: continue
            rA = (hit[0] - _V((0.0, cy, zz))).length; rB = _V((p.x, p.y - cy, 0)).length
            if p.z < zbl + (0.001 if CHAINSEAM and zbl < ZSIDE - 1e-4 else 0.6 * SNAP * S): continue   # 목걸이 경계 앞쪽은 줄이 이음매를 덮으니 바로 위부터 안으로        # 1번 목 끝 띠(2번 겉면에 맞춘 곳)의 2번 목은 그대로 — 넣으면 접혀서 검은 줄
            dep = 0.004
            if rB > rA - dep:
                k = (rA - dep) / rB; p.x *= k; p.y = cy + (p.y - cy) * k; v.co = inv @ p; n_ += 1
    print("B 목 안으로 넣은 점", n_)
if SHRINK < 1.0:      # A 목보다 굵은 B 목 윗부분이 A 목 밖으로 삐져나와 들쭉날쭉한 띠로 보였음 → 안쪽으로 오므림
    mi = next(i for i, m in enumerate(mats) if M1 in m); inv = mw.inverted()
    vs = {v for f in bm.faces if f.material_index == mi for v in f.verts if (mw @ v.co).z > CB + (CUT - CA) * S}
    if vs:
        yc = sum((mw @ v.co).y for v in vs) / len(vs)
        for v in vs:
            p = mw @ v.co; z0_ = CB + (CUT - CA) * S + 0.002; t = min(max((p.z - z0_) / 0.012, 0), 1); k = 1 - (1 - SHRINK) * t
            p.x *= k; p.y = yc + (p.y - yc) * k; v.co = inv @ p
        print("B 목 오므림 점", len(vs))
bm.to_mesh(bodyB.data); bm.free()
print("B 머리 면 지움", len(gone))
if CHOKER and SECTION:
    # 이음매를 목띠(초커)로 덮음 (사용자 2026-12-05 '결합부에 목띠 같은 걸로 커버하면 되겠어'): 이음 높이의 목 단면(각도마다 반지름) + 1.5mm,
    #   높이 --초커높이(이음 아래 40%·위 60%), 가장자리는 둥글게. 뼈는 같은 높이의 A 점과 같은 Neck·Head 섞기
    import bmesh as _bm
    rN = np.array(rB_, float); rN = np.where(np.isnan(rN), np.nanmedian(rN), rN) * ratio / 0.98 + 0.0015
    rN = np.convolve(np.pad(rN, 3, mode="wrap"), np.ones(7) / 7, "valid")
    hgt = CHOKERH; zs_ = ZBOT + np.array([-0.4, -0.33, 0.0, 0.53, 0.6]) * hgt; bul = np.array([0.0, 0.0012, 0.0016, 0.0012, 0.0])
    me_c = bpy.data.meshes.new("목띠"); bmc = _bm.new(); rows = []
    for zi, bz in zip(zs_, bul):
        rows.append([bmc.verts.new((cxs + (rN[i] + bz) * np.cos(t), cys + (rN[i] + bz) * np.sin(t), zi)) for i, t in enumerate(th_[:-1])])
    na = len(th_) - 1
    for r0, r1 in zip(rows[:-1], rows[1:]):
        for i in range(na): bmc.faces.new((r0[i], r0[(i + 1) % na], r1[(i + 1) % na], r1[i]))
    _bm.ops.recalc_face_normals(bmc, faces=bmc.faces[:]); bmc.to_mesh(me_c); bmc.free()
    for pl in me_c.polygons: pl.use_smooth = True
    ob_c = bpy.data.objects.new("목띠", me_c); bpy.context.scene.collection.objects.link(ob_c)
    mt_c = bpy.data.materials.new("목띠"); mt_c.use_nodes = True; bs_c = mt_c.node_tree.nodes["Principled BSDF"]
    bs_c.inputs["Base Color"].default_value = (*[c ** 2.2 for c in CHOKERC], 1); bs_c.inputs["Roughness"].default_value = 0.55
    me_c.materials.append(mt_c)
    sol = ob_c.modifiers.new("두께", "SOLIDIFY"); sol.thickness = 0.0015; sol.offset = -1
    bpy.context.view_layer.objects.active = ob_c; bpy.ops.object.modifier_apply(modifier="두께")
    gh_, gn_ = ob_c.vertex_groups.new(name=HEAD), ob_c.vertex_groups.new(name=NECK)
    for v in me_c.vertices:
        t = min(max((v.co.z - N0) / (N1 - N0), 0.0), 1.0)
        if t > 0: gh_.add([v.index], t, "REPLACE")
        if t < 1: gn_.add([v.index], 1 - t, "REPLACE")
    ob_c.parent = armB; ob_c.matrix_parent_inverse = armB.matrix_world.inverted()
    md_c = ob_c.modifiers.new("Armature", "ARMATURE"); md_c.object = armB
    print(f"목띠: 높이 {hgt*1000:.0f}mm 반지름 {rN.min()*1000:.0f}~{rN.max()*1000:.0f}mm 색 {CHOKERC}")
for o in list(bpy.data.objects):
    if o.name.startswith("Icosphere"): bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=os.path.abspath(dst), export_format="GLB", export_morph=True, export_skins=True, export_animations=False)
print("저장", dst)
