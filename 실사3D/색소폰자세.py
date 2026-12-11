"""MPFB 인물(.blend 또는 GLB)에 알토 색소폰 연주 자세(서서) 시험 샷 (사용자 2026-12-11 '섹소폰연주포즈도 만들어야겠어' — 트로트 반주용)
   색소폰은 코드로 직접 만든 오리지널 알토 색소폰(금빛 몸통·U자 굽은 아래·나팔꼴·진주 키·검은 마우스피스·목끈)
   순서(오르간·드럼과 같음): ① 몸(서서, 고개 살짝 숙임·턱 조금 벌림) → ② 입(앞니 앞끝)을 재서 마우스피스 끝을 입에 물림 → 목관(넥)은 입에서 몸통 위끝까지 굽은 관,
         몸통은 몸 오른쪽 앞에 비스듬히(아래가 오른쪽·앞, --옆기울임 --앞기울임) → ③ 팔 IK → 손 방향(손바닥이 관을 감쌈, 손등 마디 줄 = 관 방향) →
         손가락 끝을 키에(오르간 press 와 같은 방식: 세 마디 함께 굽힘 + 뿌리 옆 돌림), 엄지는 뒤 받침(왼손)·고리(오른손), 끝이 어긋난 만큼 손을 옮겨 다시
   좌표: 인물 앞 = -Y, 인물 왼쪽 = +X, 바닥 z=0
   사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/색소폰자세.py -- <인물.blend|.glb> <결과폴더> <이름>
         [--운지 솔(왼손 3개만)|도(왼손 2번째만)|레(양손 모두)|없음] [--방향 앞,왼옆,오른옆,비스듬] [--방향없음] [--손확대] [--샘플 32] [--저장 결과.blend]
         영상: --영상 [--빠르기 90] [--크기 640x360] [--이어서] → <이름>_프레임/0000.png… + <이름>_박자.json (소리는 색소폰소리.py)"""
import bpy, sys, os, math, json
from mathutils import Vector as V, Matrix, Quaternion
a = sys.argv[sys.argv.index("--") + 1:]
src, outdir, name = a[0], a[1], a[2]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
import importlib.util as _iu0; _s0 = _iu0.spec_from_file_location("인물열기", os.path.join(os.path.dirname(os.path.abspath(__file__)), "GLB_MPFB이름.py")); _m0 = _iu0.module_from_spec(_s0); _s0.loader.exec_module(_m0); _m0.열기(src); sc = bpy.context.scene   # 인물 열기: .glb 면 뼈 이름을 MPFB 로
for o in list(bpy.data.objects):
    if o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); pb = arm.pose.bones; MWm = arm.matrix_world
def W(n, tail=False): return arm.matrix_world @ (pb[n].tail if tail else pb[n].head)
def upd(): bpy.context.view_layer.update()
def mat(nm, col, rough, metal=0.0):
    m = bpy.data.materials.new(nm); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; return m
def rot(bn, ax, deg):
    b = pb[bn]; b.rotation_mode = "QUATERNION"; b.rotation_quaternion = Quaternion(ax, math.radians(deg)) @ b.rotation_quaternion

# ── 신발 바닥을 z=0 에(오르간과 같음)
dg = bpy.context.evaluated_depsgraph_get(); zmin = 9.0
for o in bpy.data.objects:
    if o.type == "MESH" and any(k in o.name.lower() for k in ("shoe", "boot", "flat", "heel", "sandal", ".body", "booties", "mesh_")):
        me = o.evaluated_get(dg).to_mesh(); M_ = o.matrix_world
        if len(me.vertices): zmin = min(zmin, min((M_ @ v.co).z for v in me.vertices))
        o.evaluated_get(dg).to_mesh_clear()
if zmin < 8:
    for o in bpy.data.objects:
        if o.parent is None and o.type in ("ARMATURE", "EMPTY", "MESH"): o.location.z -= zmin
    upd()

# ── 인물 실감(기타샷과 같음): 눈알 반사(수정체·각막에 빛) + 자동 모델(1·2·4·7·8·10번)은 피부결·피부톤·혈색(<인물>.혈색.json)·눈썹 — 실사3D/피부실감.py
if "--실감끔" not in a:
    _ns = {}; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "피부실감.py"), encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], _ns)
    _ns["apply_all"](os.path.abspath(src), mats={m for o in bpy.data.objects if o.type == "MESH" for m in o.data.materials if m}, strength=float(opt("--피부세기", "1.0")))
# ── 가닥 머리(<인물>.가닥머리.npz·.긴머리.json 이 있는 모델, 예: 여자모델2번): 쉼 자세에서 심고 머리뼈에 붙임 → 고개를 숙이면 함께
if "--긴머리끔" not in a:
    _hp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "긴머리.py"); _hs = {"__file__": _hp}; exec(open(_hp, encoding="utf-8").read(), _hs)
    _hs["add_long_hair"](os.path.abspath(src), [o for o in bpy.data.objects if o.type == "MESH"], arm)
    upd()
# ── ① 몸: 고개 살짝 숙임, 턱 조금 벌림(마우스피스를 묾)
for bn, k in (("neck01", 0.5), ("head", 0.5)):
    if bn in pb: rot(bn, (1, 0, 0), float(opt("--고개숙임", "8")) * k)
if "jaw" in pb: rot("jaw", (1, 0, 0), float(opt("--턱", "5")))
upd()
# ── ② 입: 앞니(Teeth) 앞끝 가운데 → 입술은 그보다 6mm 앞
dg = bpy.context.evaluated_depsgraph_get(); LIP = None
for o in bpy.data.objects:
    if o.type == "MESH" and "teeth" in o.name.lower():
        me = o.evaluated_get(dg).to_mesh(); P = [o.matrix_world @ v.co for v in me.vertices]; y0 = min(p.y for p in P); F_ = [p for p in P if p.y < y0 + 0.004]
        LIP = sum(F_, V()) / len(F_); LIP.y = y0 - 0.006; o.evaluated_get(dg).to_mesh_clear(); break
if LIP is None: LIP = W("head") + V((0, -0.085, -0.085)); print("앞니를 못 찾아 머리 뼈로 입 자리를 어림함")
print(f"입 {tuple(round(v, 3) for v in LIP)}")
# 입술 틈: 입 가운데 줄을 앞에서 얼굴 살(.body)로 쏴서 앞니보다 2cm 넘게 뒤까지 들어가는 곳(살에 안 닿음) = 벌어진 두 입술 사이 — 가장 앞(코끝)은 입술 겉면이 아님 → 그 가운데로 마우스피스를 물림
#   (앞니 가운데로 맞추면 마우스피스가 아랫입술·턱 쪽에 꽂혀 보였음, 사용자 2026-12-11 '섹소폰 입구가 입과 위치가 어긋난듯')
from mathutils.bvhtree import BVHTree as _BVH
_bo = next((o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith(".body")), None); SLIT = None
if _bo is not None:
    _me = _bo.evaluated_get(dg).to_mesh(); _bv = _BVH.FromPolygons([tuple(_bo.matrix_world @ v.co) for v in _me.vertices], [tuple(p_.vertices) for p_ in _me.polygons]); _bo.evaluated_get(dg).to_mesh_clear()
    hits = {}
    for dz in range(-40, 16):                                                   # 가운데 줄(x = 입 가운데)만, 1mm 간격
        loc = _bv.ray_cast(V((LIP.x, LIP.y - 0.2, LIP.z + dz * 0.001)), V((0, 1, 0)))[0]
        hits[dz] = loc.y if loc else 9.0
    if "--입보기" in a: print("  입 깊이(가운데 줄, 앞니 가운데 기준 mm: 깊이 mm):", " ".join(f"{k}:{(v - LIP.y) * 1000:.0f}" for k, v in hits.items()))
    gap = [k for k, v in hits.items() if v > LIP.y + 0.02]                  # 광선이 입 속 깊이(앞니보다 2cm 넘게 뒤)까지 = 벌어진 입술 사이
    if gap:
        zc = (min(gap) + max(gap)) / 2
        lipy = min(v for k, v in hits.items() if min(gap) - 8 <= k <= max(gap) + 8 and k not in gap)   # 틈 위아래 8mm 안 입술 겉면(코끝은 뺌)
        SLIT = V((LIP.x, lipy + 0.003, LIP.z + zc * 0.001)); print(f"입술 틈 {tuple(round(v, 3) for v in SLIT)} (앞니 가운데보다 {zc:.0f}mm, 틈 높이 {max(gap) - min(gap) + 1}mm, 입술 겉면 y {lipy:.3f})")
    else: print("입술 틈을 못 찾음(입이 닫힘?) → 앞니 가운데로")

# ── 색소폰 만들기(직접 만든 오리지널): 관은 가운데 줄을 따라 둥근 단면을 쓸어 만듦
BRASS = mat("색소폰금빛", (0.86, 0.64, 0.30), 0.20, 1.0); KEYM = mat("키금빛", (0.90, 0.70, 0.36), 0.16, 1.0)
PEARL = mat("진주키", (0.93, 0.90, 0.84), 0.28); BLACK = mat("마우스피스", (0.018, 0.018, 0.02), 0.30); SILV = mat("은빛", (0.80, 0.80, 0.82), 0.18, 1.0)
REEDM = mat("리드", (0.78, 0.66, 0.42), 0.6); STRAP = mat("목끈", (0.03, 0.03, 0.035), 0.75); PADM = mat("패드", (0.35, 0.22, 0.12), 0.7)
SAX = bpy.data.objects.new("색소폰", None); sc.collection.objects.link(SAX)
def sweep(nm, pts, rads, m, segs=28, smooth=True, cap0=False, cap1=False):
    """pts 를 따라 반지름 rads 인 관. 단면 방향은 앞 단면을 이어 받아(비틀림 없이)"""
    n = len(pts); T = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
    u = T[0].orthogonal().normalized(); vs, fs = [], []
    for i in range(n):
        if i: u = (u - T[i] * u.dot(T[i])).normalized()
        w = T[i].cross(u)
        for k in range(segs):
            t = 2 * math.pi * k / segs; vs.append(pts[i] + (u * math.cos(t) + w * math.sin(t)) * rads[i])
    for i in range(n - 1):
        for k in range(segs): fs.append((i * segs + k, i * segs + (k + 1) % segs, (i + 1) * segs + (k + 1) % segs, (i + 1) * segs + k))
    if cap0: fs.append(tuple(reversed(range(segs))))
    if cap1: fs.append(tuple((n - 1) * segs + k for k in range(segs)))
    me = bpy.data.meshes.new(nm); me.from_pydata([tuple(v) for v in vs], [], fs); me.update()
    for p in me.polygons: p.use_smooth = smooth
    o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o); o.data.materials.append(m); o.parent = SAX; return o
def cyl(nm, c, ax, r, h, m, segs=24):
    ax = ax.normalized(); return sweep(nm, [c - ax * h / 2, c + ax * h / 2], [r, r], m, segs, True, True, True)
def bez(p0, p1, p2, p3, n):
    return [p0 * (1 - t) ** 3 + p1 * 3 * (1 - t) ** 2 * t + p2 * 3 * (1 - t) * t * t + p3 * t ** 3 for t in (k / (n - 1) for k in range(n))]
# 몸통 방향: 아래 끝이 연주자 오른쪽(-X)·앞(-Y)으로
DOWN = V((-math.tan(math.radians(float(opt("--옆기울임", "25")))), -math.tan(math.radians(float(opt("--앞기울임", "12")))), -1)).normalized(); UP = -DOWN
FR = V((float(opt("--앞돌림", "0.45")), -1, 0)); FR = (FR - UP * FR.dot(UP)).normalized()   # 색소폰 앞(키·나팔이 보는 쪽): 앞·연주자 왼쪽으로 조금
LFT = UP.cross(FR).normalized() * -1                                    # 관에 수직, 연주자 왼쪽(+X) 쪽
if LFT.x < 0: LFT = -LFT
MP = V((0, math.cos(math.radians(float(opt("--물림각", "35")))), math.sin(math.radians(float(opt("--물림각", "35")))))).normalized()   # 마우스피스 끝이 가리키는 쪽: 뒤(입 쪽)·위
TIP = (SLIT if SLIT is not None else LIP) + MP * float(opt("--물림깊이", "0.015"))   # 마우스피스 끝은 입술 틈에서 입 안으로 1.5cm
LMP = 0.085; P3 = TIP - MP * LMP                                         # 마우스피스 뿌리(목관 끝)
TOP = P3 - MP * 0.07 - UP * 0.09                                         # 몸통 위끝
L_BODY = 0.50
def ax_pt(d): return TOP + DOWN * d                                      # 몸통 가운데 줄 위 점(위끝에서 d 아래)
def r_body(d): return 0.0140 + (0.031 - 0.0140) * min(1, d / L_BODY)
N = 40; body_d = [L_BODY * k / (N - 1) for k in range(N)]
sweep("몸통", [ax_pt(d) for d in body_d], [r_body(d) for d in body_d], BRASS)
C = ax_pt(L_BODY) + FR * 0.042                                           # U자 굽이
bow = [C + (-FR * math.cos(t) + DOWN * math.sin(t)) * 0.042 for t in (math.pi * k / 20 for k in range(21))]
sweep("굽이", bow, [0.031 + 0.004 * k / 20 for k in range(21)], BRASS)
UB = (UP + FR * 0.12).normalized(); B0 = C + FR * 0.042; LB_ = 0.17; LFL = 0.055
bell = [B0 + UB * (LB_ * k / 20) for k in range(21)] + [B0 + UB * (LB_ + LFL * k / 12) for k in range(1, 13)]
bellr = [0.035 + 0.011 * k / 20 for k in range(21)] + [0.046 + 0.018 * (k / 12) ** 2.2 for k in range(1, 13)]
sweep("나팔", bell, bellr, BRASS); RIM = bell[-1]
bpy.ops.mesh.primitive_torus_add(major_radius=bellr[-1], minor_radius=0.0035, location=RIM, major_segments=48, minor_segments=10)
rim = bpy.context.object; rim.name = "나팔테"; rim.rotation_mode = "QUATERNION"; rim.rotation_quaternion = V((0, 0, 1)).rotation_difference(UB); rim.data.materials.append(BRASS); rim.parent = SAX
for p in rim.data.polygons: p.use_smooth = True
# 목관(넥): 몸통 위끝 → 위로 올라갔다 입 쪽으로 굽음
neck = bez(TOP, TOP + UP * 0.07, P3 - MP * 0.05, P3, 24)
sweep("목관", neck, [0.0115 - 0.0025 * k / 23 for k in range(24)], BRASS)
mp = [P3 + MP * (LMP * k / 12) for k in range(13)]
sweep("마우스피스", mp, [0.0105 - 0.0035 * (k / 12) ** 1.5 for k in range(13)], BLACK, cap1=True)
cyl("리거처", P3 + MP * 0.022, MP, 0.0112, 0.012, SILV)
SIDE_MP = MP.cross(LFT).normalized()
if SIDE_MP.z > 0: SIDE_MP = -SIDE_MP                                     # 리드는 마우스피스 아래쪽(아랫입술 쪽)
rd = bpy.data.objects.new("리드", bpy.data.meshes.new("리드")); sc.collection.objects.link(rd); rd.parent = SAX
q0 = P3 + MP * 0.01 + SIDE_MP * 0.0095; q1 = TIP - MP * 0.004 + SIDE_MP * 0.0062; wv = LFT * 0.0065
rd.data.from_pydata([tuple(q0 - wv), tuple(q0 + wv), tuple(q1 + wv * 0.9), tuple(q1 - wv * 0.9)], [], [(0, 1, 2, 3)]); rd.data.materials.append(REEDM)
# 키: 진주 키(앞), 톤홀 덮개(옆), 엄지 받침·고리(뒤), 키 막대
def surf(d, dirv, extra=0.0):
    dirv = (dirv - DOWN * dirv.dot(DOWN)).normalized(); return ax_pt(d) + dirv * (r_body(d) + extra), dirv
PEARLS = {"L1": 0.060, "L2": 0.095, "L3": 0.130, "R1": 0.175, "R2": 0.210, "R3": 0.245}   # 키 사이 3.5cm(4cm 면 가운데 손가락이 1.4cm 모자람)
KEYPOS = {}
for k_, d in PEARLS.items():
    p, n_ = surf(d, FR, 0.011); KEYPOS[k_] = (p, n_)
    cyl("진주" + k_, p, n_, 0.0068, 0.004, PEARL); cyl("키판" + k_, p - n_ * 0.004, n_, 0.0105, 0.0025, KEYM)
    cyl("키다리" + k_, p - n_ * 0.008, n_, 0.0022, 0.009, KEYM, 10)
for k, d in enumerate([0.03 + 0.032 * i for i in range(14)]):          # 톤홀 덮개(관 양옆에 번갈아)
    side = (LFT if k % 2 else -LFT) * 0.8 + FR * 0.55
    p, n_ = surf(d, side, 0.004); cyl(f"덮개{k}", p, n_, 0.006 + 0.0006 * k, 0.005, KEYM); cyl(f"패드{k}", p - n_ * 0.003, n_, 0.0055 + 0.0006 * k, 0.002, PADM)
for sgn in (1, -1):                                                     # 키 막대(관 옆을 따라)
    sweep(f"막대{sgn}", [surf(d, LFT * sgn + FR * 0.9, 0.009)[0] for d in (0.03, 0.15, 0.30, 0.45)], [0.0018] * 4, KEYM, 8)
TR, trn = surf(0.085, -FR + LFT * 0.25, 0.006); cyl("엄지받침", TR, trn, 0.009, 0.004, BLACK)
cyl("옥타브키", surf(0.07, -FR + LFT * 0.5, 0.004)[0], surf(0.07, -FR + LFT * 0.5)[1], 0.005, 0.003, KEYM)
HK, hkn = surf(float(opt("--엄지고리", "0.215")), -FR, 0.004)   # 엄지 고리: 오른손 키 바로 뒤(0.30 이면 엄지가 4.9cm 모자람)
sweep("엄지고리", [HK, HK + hkn * 0.012, HK + hkn * 0.016 - DOWN * 0.012], [0.0025] * 3, KEYM, 10)
SPL, spn = surf(0.155, LFT + FR * 0.3, 0.008); cyl("왼새끼키", SPL, spn, 0.007, 0.003, KEYM)
SPR, srn = surf(0.270, -LFT + FR * 0.3, 0.008); cyl("오른새끼키", SPR, srn, 0.007, 0.003, KEYM)
RING, rgn = surf(0.115, -FR, 0.004); bpy.ops.mesh.primitive_torus_add(major_radius=0.006, minor_radius=0.0012, location=RING + rgn * 0.006)
rg = bpy.context.object; rg.name = "끈고리"; rg.data.materials.append(KEYM); rg.parent = SAX
# 목끈: 끈고리 → 목 양옆 → 목 뒤
nk = W("neck01"); sweep("목끈", bez(RING + rgn * 0.008, RING + V((0, 0.02, 0.12)), nk + V((0.045, -0.07, -0.04)), nk + V((0.06, 0.0, 0.01)), 16) +
                         bez(nk + V((0.06, 0.0, 0.01)), nk + V((0.05, 0.06, 0.02)), nk + V((-0.05, 0.06, 0.02)), nk + V((-0.06, 0.0, 0.01)), 12)[1:] +
                         bez(nk + V((-0.06, 0.0, 0.01)), nk + V((-0.045, -0.07, -0.04)), RING + V((0, 0.02, 0.12)), RING + rgn * 0.008, 16)[1:], [0.0045] * 42, STRAP, 10)
print(f"색소폰: 위끝 {tuple(round(v, 2) for v in TOP)} 굽이 {tuple(round(v, 2) for v in C)} 나팔 끝 {tuple(round(v, 2) for v in RIM)}")

# ── ③ 손: 오르간 도구의 팔 IK·손 방향·손가락 누름을 빌림
def ik(chain_end, chain, tgt, pole, mid, tag):
    e = bpy.data.objects.new("목표" + tag, None); e.location = tgt; sc.collection.objects.link(e)
    p = bpy.data.objects.new("폴" + tag, None); p.location = pole; sc.collection.objects.link(p)
    for bn_ in ("lowerarm02", "upperarm02"):
        for sd_ in "LR":
            if f"{bn_}.{sd_}" in pb: b_ = pb[f"{bn_}.{sd_}"]; b_.lock_ik_x = b_.lock_ik_z = True
    c = pb[chain_end].constraints.new("IK"); c.target = e; c.chain_count = chain; c.iterations = 300; c.pole_target = p
    best = None
    for ang in range(-180, 180, 15):
        c.pole_angle = math.radians(ang); upd(); d = (W(mid) - pole).length
        if best is None or d < best[0]: best = (d, ang)
    c.pole_angle = math.radians(best[1]); upd()
Aw = arm.matrix_world.to_3x3()
def hand_frame(sd):
    w = W("wrist." + sd); k3 = W(f"finger3-1.{sd}"); fdir = (k3 - w).normalized()
    tipv = W(f"finger3-3.{sd}", True) - k3; palm = (tipv - fdir * tipv.dot(fdir)).normalized()
    return fdir, palm
def frame_m(f, p):
    p = (p - f * p.dot(f)).normalized(); return Matrix((f, p, f.cross(p))).transposed()
def turn(bn, dq_world):
    b_ = pb[bn]; M = b_.matrix.copy(); t = M.translation.copy()
    dq = (Aw.inverted() @ dq_world.to_matrix() @ Aw); M2 = (dq @ M.to_3x3()).to_4x4(); M2.translation = t; b_.matrix = M2; upd()
def orient(sd, DF, DP):
    for it in range(3):
        f0, p0 = hand_frame(sd); dq = (frame_m(DF, DP) @ frame_m(f0, p0).inverted()).to_quaternion()
        fa = (W(f"lowerarm02.{sd}", True) - W(f"lowerarm01.{sd}")).normalized()
        sw = V((dq.x, dq.y, dq.z)); pr = fa * sw.dot(fa); tw = Quaternion((dq.w, pr.x, pr.y, pr.z)).normalized()
        tang = tw.angle * (1 if V((tw.x, tw.y, tw.z)).dot(fa) >= 0 else -1); tang = (tang + math.pi) % (2 * math.pi) - math.pi
        if it == 0:
            for bn_ in (f"lowerarm01.{sd}", f"lowerarm02.{sd}"): turn(bn_, Quaternion(fa, tang * 0.4))
        f0, p0 = hand_frame(sd); dq = (frame_m(DF, DP) @ frame_m(f0, p0).inverted()).to_quaternion(); turn(f"wrist.{sd}", dq)
    f0, p0 = hand_frame(sd)
    return math.degrees(f0.angle(DF)), math.degrees(p0.angle(DP)), math.degrees(f0.angle((W(f'lowerarm02.{sd}', True) - W(f'lowerarm01.{sd}')).normalized()))
def rot_world(name_, q):
    p_ = pb[name_]; R = (Aw.inverted() @ q.to_matrix() @ Aw).to_4x4()
    p_.matrix = Matrix.Translation(p_.head) @ R @ Matrix.Translation(-p_.head) @ p_.matrix
def press(sd, f, tgt, thumb=False):
    """손가락 f(1 = 엄지 … 5 = 새끼) 끝을 tgt 로(오르간 도구와 같은 방식)"""
    ch = [f"finger{f}-{j}.{sd}" for j in (1, 2, 3)]
    for n in ch: pb[n].rotation_mode = "QUATERNION"; pb[n].rotation_quaternion = (1, 0, 0, 0)
    upd(); rad = math.radians
    if thumb:
        for _ in range(30):
            for n in reversed(ch):
                for axv in (V((1, 0, 0)), V((0, 0, 1))):
                    upd(); tip = MWm @ pb[ch[2]].tail; h = MWm @ pb[n].head; ax = ((MWm @ pb[n].matrix).to_3x3() @ axv).normalized()
                    v1 = tip - h; v2 = tgt - h; v1 -= ax * v1.dot(ax); v2 -= ax * v2.dot(ax)
                    if v1.length < 1e-5 or v2.length < 1e-5: continue
                    ang = v1.angle(v2) * (1 if v1.cross(v2).dot(ax) > 0 else -1); rot_world(n, Quaternion(ax, max(-rad(10), min(rad(10), ang))))
        upd(); return (MWm @ pb[ch[2]].tail - tgt).length
    z1 = ((MWm @ pb[ch[0]].matrix).to_3x3() @ V((0, 0, 1))).normalized()
    hs = [MWm @ pb[n].head for n in ch] + [MWm @ pb[ch[2]].tail]; ds0 = [hs[i + 1] - hs[i] for i in range(3)]
    xs0 = [((MWm @ pb[n].matrix).to_3x3() @ V((1, 0, 0))).normalized() for n in ch]
    def fk3(y, b, a_):                                            # 마디마다: 그 마디의 굽힘 축(지금까지 돌린 R 을 거친 x 축)으로 굽힘
        R = Quaternion(z1, y).to_matrix(); p_ = hs[0].copy()
        for i, th in enumerate((b, a_, a_ * 0.6)):
            R = Quaternion((R @ xs0[i]).normalized(), th).to_matrix() @ R; p_ = p_ + R @ ds0[i]
        return p_
    NB, NA = rad(float(opt("--자연뿌리", "30"))), rad(float(opt("--자연굽힘", "40")))
    cost = lambda y, b, a_: (fk3(y, b, a_) - tgt).length + 0.002 * (abs(b - NB) + abs(a_ - NA)) + 0.002 * abs(y)
    best = min((cost(rad(y), rad(b), rad(a_)), y, b, a_) for y in range(-30, 31, 6) for b in range(-10, 86, 6) for a_ in range(0, 106, 6))
    _, y0, b0, a0 = min((cost(rad(y), rad(b), rad(a_)), y, b, a_) for y in range(best[1] - 4, best[1] + 5, 2) for b in range(best[2] - 4, best[2] + 5, 2) for a_ in range(max(0, best[3] - 4), best[3] + 5, 2))
    rot_world(ch[0], Quaternion(z1, rad(y0))); upd()
    for n, th in zip(ch, (rad(b0), rad(a0), rad(a0) * 0.6)):
        upd(); rot_world(n, Quaternion(((MWm @ pb[n].matrix).to_3x3() @ V((1, 0, 0))).normalized(), th))
    ds = ds0
    upd(); tip_ = MWm @ pb[ch[2]].tail
    if "--손가락보기" in a: print(f"    {sd}{f}: 옆 {y0}° 뿌리 {b0}° 가운데 {a0}° 끝-목표 {tuple(round((tip_ - tgt)[i] * 1000) for i in range(3))}mm, 뿌리→목표 {(tgt - hs[0]).length * 1000:.0f}mm 손가락 길이 {sum(d.length for d in ds) * 1000:.0f}mm")
    return (tip_ - tgt).length
# 운지: 누르는 키(진주 키를 3mm 누름), 안 누르는 손가락은 키 위 1.2cm
FING = {"솔": {"L1", "L2", "L3"}, "도": {"L2"}, "레": {"L1", "L2", "L3", "R1", "R2", "R3"}, "없음": set()}[opt("--운지", "솔")]
def targets(sd):
    T = {}; keys = ("L1", "L2", "L3") if sd == "L" else ("R1", "R2", "R3")
    for f, k_ in zip((2, 3, 4), keys):
        p, n_ = KEYPOS[k_]; T[f] = p + n_ * (0.004 + (-0.001 if k_ in FING else 0.012)) + n_ * 0.006   # 손가락 살 두께 6mm
    if sd == "L": T[1] = TR + trn * 0.012; T[5] = SPL + spn * 0.014
    else: T[1] = HK + hkn * 0.010 - DOWN * 0.008; T[5] = SPR + srn * 0.014
    return T
REST = {}
def pose_hand(sd):
    s = 1 if sd == "L" else -1; nm = "왼손" if sd == "L" else "오른손"
    CH = [f"{b}.{sd}" for b in ("upperarm01", "upperarm02", "lowerarm01", "lowerarm02", "wrist")]
    HB = CH + [f"finger{f}-{j}.{sd}" for f in range(1, 6) for j in (1, 2, 3)]
    for b_ in HB: pb[b_].rotation_mode = "QUATERNION"
    if sd not in REST: REST[sd] = {b_: pb[b_].matrix_basis.copy() for b_ in HB}
    T = targets(sd); kc_t = (T[2] + T[4]) / 2
    SIDE = LFT * s                                                          # 손이 오는 쪽(왼손 = 관의 연주자 왼쪽, 오른손 = 오른쪽)
    DF = (-SIDE * 0.55 + FR * 0.85).normalized()                            # 손가락: 관 옆에서 앞으로 감쌈
    DP = (-SIDE - DF * (-SIDE).dot(DF)).normalized()                        # 손바닥: 관 쪽
    WANT = kc_t - DF * float(opt("--마디뒤", "0.042")) - DP * float(opt("--마디위", "0.040"))   # 손등 마디(검지~새끼 뿌리) 가운데: 키에서 손가락 방향으로 4cm 뒤·손바닥 반대쪽으로 4cm → 손가락이 둥글게 굽어 키에 닿음
    tgt = WANT + SIDE * 0.06 - FR * 0.03
    for it in range(int(opt("--손맞춤반복", "5"))):
        for b_ in HB: pb[b_].matrix_basis = REST[sd][b_]
        upd(); ik(f"lowerarm02.{sd}", 4, tgt, W(f"upperarm01.{sd}") + V((s * 0.30, 0.20, -0.30)), f"lowerarm01.{sd}", "팔" + sd)
        mats = {b_: pb[b_].matrix.copy() for b_ in CH}
        for c_ in list(pb[f"lowerarm02.{sd}"].constraints): pb[f"lowerarm02.{sd}"].constraints.remove(c_)
        for b_ in CH: pb[b_].matrix = mats[b_]; upd()
        e1, e2, e3 = orient(sd, DF, DP)
        kc = sum((W(f"finger{k}-1.{sd}") for k in (2, 3, 4, 5)), V()) / 4
        tgt = tgt + (WANT - kc) * 0.9
    errs = {f: press(sd, f, T[f], thumb=(f == 1)) for f in (2, 3, 4, 5, 1)}
    print(f"  {nm}: 손등 마디 남은 거리 {(WANT - kc).length * 1000:.0f}mm, 손 방향 오차 {e1:.0f}° 손바닥 {e2:.0f}° 손목 꺾임 {e3:.0f}°, 손가락 끝 오차 " +
          " · ".join(f"{f}번 {e * 1000:.0f}mm" for f, e in errs.items()))
pose_hand("L"); pose_hand("R")

# ── 영상용: 운지마다 손가락(검지·중지·약지) 자세를 미리 풀어 둠(팔은 그대로, 손가락만 바뀜)
UNJI = {"시": {"L1"}, "라": {"L1", "L2"}, "솔": {"L1", "L2", "L3"}, "파": {"L1", "L2", "L3", "R1"}, "미": {"L1", "L2", "L3", "R1", "R2"},
        "레": {"L1", "L2", "L3", "R1", "R2", "R3"}, "도": {"L2"}, "쉼": set()}
FB = [f"finger{f}-{j}.{sd}" for sd in "LR" for f in (2, 3, 4) for j in (1, 2, 3)]
FPOSE = {}
if "--영상" in a:
    for un, keys in UNJI.items():
        FING = keys; worst = 0
        for sd in "LR":
            T = targets(sd)
            for f in (2, 3, 4): worst = max(worst, press(sd, f, T[f]))
        upd(); FPOSE[un] = {b_: pb[b_].rotation_quaternion.copy() for b_ in FB}
        print(f"  운지 {un}: 손가락 끝 최대 오차 {worst * 1000:.0f}mm")

# ── 확인 샷: 검은 배경, 짙은 바닥
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0, 0, 0, 1); bg.inputs[1].default_value = 0.0
bpy.ops.mesh.primitive_plane_add(size=20); fl = bpy.context.object; fl.name = "바닥"; fl.data.materials.append(mat("바닥", (0.05, 0.05, 0.055), 0.7))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
c0 = V((0, -0.2, 1.2))
for nm_, loc, en in (("key", (-2, -3, 3.2), 520), ("fill", (3, -2, 2.2), 260), ("back", (0, 4, 3), 420), ("top", (0, -0.5, 4.2), 200)):
    L = bpy.data.objects.new(nm_, bpy.data.lights.new(nm_, "AREA")); L.data.energy = en; L.data.size = 3; L.location = loc
    L.rotation_euler = (c0 - L.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(L)
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "32")); sc.cycles.use_denoising = True
os.makedirs(outdir, exist_ok=True)
import numpy as np
def sheet(shots, size, outname):
    files = []
    for tag, loc, look, lens in shots:
        cam.location = loc; cam.data.lens = lens; cam.rotation_euler = (look - V(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.render.resolution_x, sc.render.resolution_y = size
        f = os.path.abspath(f"{outdir}/{name}_{tag}.png"); sc.render.filepath = f; bpy.ops.render.render(write_still=True); files.append(f)
    Wd, Hd = size; out = np.ones((Hd, Wd * len(files), 4), np.float32)
    for k, f in enumerate(files):
        im = bpy.data.images.load(f); out[:, k * Wd:(k + 1) * Wd] = np.array(im.pixels[:], np.float32).reshape(Hd, Wd, 4)
    oi = bpy.data.images.new("모음", Wd * len(files), Hd); oi.pixels = out.ravel(); oi.filepath_raw = os.path.abspath(f"{outdir}/{name}_{outname}.png"); oi.file_format = "PNG"; oi.save()
VIEWS = {"앞": ((0, -4.2, 1.25), 45), "왼옆": ((4.2, -0.4, 1.2), 45), "오른옆": ((-4.2, -0.4, 1.2), 45), "비스듬": ((-2.6, -3.3, 1.5), 45), "뒤": ((0, 4.2, 1.3), 45)}
look = V((0, -0.15, 0.95))
if "--영상" in a:
    # 곡(직접 지은 짧은 가락, 4/4 박자 4마디, 적힌 음 = 알토 색소폰 운지 이름): (박, 길이, 음)
    SONG = [(0, 1, "솔"), (1, 1, "라"), (2, 1.5, "시"), (3.5, 0.5, "라"), (4, 1, "솔"), (5, 1, "미"), (6, 2, "레"),
            (8, 1, "미"), (9, 1, "솔"), (10, 1, "라"), (11, 1, "시"), (12, 1, "도"), (13, 1, "시"), (14, 2, "솔")]
    BPM = float(opt("--빠르기", "90")); LEAD = 1.0; TAIL = 1.5; FPS = 24; SPB_ = 60 / BPM
    TOT = LEAD + 16 + TAIL; NF = int(TOT * SPB_ * FPS)
    json.dump({"빠르기": BPM, "앞": LEAD, "음": [[LEAD + b, d, n] for b, d, n in SONG]}, open(f"{outdir}/{name}_박자.json", "w"), ensure_ascii=False)
    # 색소폰을 가슴(spine05)에 붙임 → 상체가 흔들려도 입·손·악기가 함께 움직임
    upd(); SAX.parent = arm; SAX.parent_type = "BONE"; SAX.parent_bone = "spine05"; upd(); SAX.matrix_world = Matrix.Identity(4); upd()
    PO = {k_: bpy.data.objects["진주" + k_] for k_ in PEARLS}; PL0 = {k_: o.location.copy() for k_, o in PO.items()}
    SPB = [b for b in ("spine02", "spine03") if b in pb]; SP0 = {b: pb[b].matrix_basis.copy() for b in SPB}
    def unji_at(tb):                                                     # tb 박에 쥐고 있는 운지, 다음 운지, 바뀌는 정도(음 시작 0.06초 전부터 바꿈)
        cur, nxt, nt = "쉼", "쉼", None
        for b, d, n in SONG:
            if LEAD + b <= tb: cur = n
            elif nt is None: nxt, nt = n, LEAD + b
        if tb > LEAD + 16: cur = "쉼"
        if nt is None and tb <= LEAD + 16: nxt, nt = "쉼", LEAD + 16 + 0.25
        if nt is None: return cur, cur, 0
        k = (tb - (nt - 0.06 / SPB_)) / (0.06 / SPB_); k = max(0, min(1, k)); return cur, nxt, k * k * (3 - 2 * k)
    hc = V((-0.05, -0.12, LIP.z - 0.17)); sc.render.resolution_x, sc.render.resolution_y = (int(v) for v in opt("--크기", "640x360").split("x")); sc.render.fps = FPS
    fdir = os.path.abspath(f"{outdir}/{name}_프레임"); os.makedirs(fdir, exist_ok=True)
    for fi in range(NF):
        f = f"{fdir}/{fi:04d}.png"
        if "--이어서" in a and os.path.exists(f): continue
        t = fi / FPS; tb = t / SPB_; cur, nxt, k = unji_at(tb)
        for b_ in FB: pb[b_].rotation_quaternion = FPOSE[cur][b_].slerp(FPOSE[nxt][b_], k)
        keys_down = UNJI[cur] if k < 0.5 else UNJI[nxt]
        for k_, o in PO.items(): o.location = PL0[k_] - KEYPOS[k_][1] * (0.003 if k_ in keys_down else 0)
        # 상체: 두 마디에 한 번 옆으로 흔들림, 가락이 오를 때(마디 3~4) 조금 뒤로 젖힘, 숨 쉬는 박(앞·끝)엔 살짝 숙임
        for b in SPB: pb[b].matrix_basis = SP0[b]
        upd(); side = 1.6 * math.sin(2 * math.pi * (tb - LEAD) / 8); fwd = 1.2 * math.sin(2 * math.pi * (tb - LEAD) / 16 + 0.6) + 0.6 * math.sin(2 * math.pi * tb / 2)
        for b in SPB:
            rot_world(b, Quaternion(V((0, 1, 0)), math.radians(side) / len(SPB)) @ Quaternion(V((1, 0, 0)), math.radians(fwd) / len(SPB)))
        upd()
        u = fi / max(1, NF - 1); ang = math.radians(-12 + 20 * u); dist = 2.25 - 0.2 * u   # 천천히 오른쪽에서 왼쪽으로 돌며 조금 다가감(허리 위까지만)
        cam.location = hc + V((math.sin(ang) * dist, -math.cos(ang) * dist, 0.10)); cam.data.lens = 50
        cam.rotation_euler = (hc + V((0, 0, -0.06)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = f; bpy.ops.render.render(write_still=True)
        print(f" 장면 {fi + 1}/{NF} 박 {tb:.2f} 운지 {cur}→{nxt} {k:.2f}", flush=True)
    print("끝"); sys.exit(0)
if "--방향없음" not in a:
    sheet([(t, VIEWS[t][0], look, VIEWS[t][1]) for t in opt("--방향", "앞,왼옆,오른옆,비스듬").split(",")], (480, 720), "방향")
if "--상체" in a or "--방향없음" not in a:                                 # 허리 위 상체(영상에서 가장 가까운 거리, 사용자 2026-12-09 규칙)
    hc = V((-0.05, -0.12, 1.22))
    sheet([("상체앞", hc + V((0.25, -1.7, 0.15)), hc, 50), ("상체옆", hc + V((-1.4, -1.0, 0.1)), hc, 50), ("상체왼", hc + V((1.5, -0.8, 0.12)), hc, 50)], (560, 560), "상체")
if "--손확대" in a:                                                        # 확인용(Claude 만 봄)
    sheet([(f"손{k}", ax_pt(0.17) + d * 0.5, ax_pt(0.17), 50) for k, d in enumerate((FR, -LFT * 1.0 + FR * 0.6, LFT + FR * 0.4, -FR + LFT * 0.3))], (420, 420), "손확대")
if "--머리보기" in a:                                                      # 확인용(Claude 만 봄): 머리·앞머리선 가까이 앞·비스듬·위
    hh = W("head") + V((0, -0.02, 0.09))
    sheet([("머리앞", hh + V((0, -0.75, 0.05)), hh, 85), ("머리비스듬", hh + V((0.45, -0.6, 0.12)), hh, 85), ("머리위", hh + V((0, -0.45, 0.55)), hh, 85)], (600, 600), "머리보기")
if opt("--저장"): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--저장")))
print("끝")
