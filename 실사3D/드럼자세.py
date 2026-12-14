"""MPFB 인물 .blend 에 앉아서 치는 드럼(기본 록 세트) 연주 자세 (사용자 2026-12-09 '드럼 연주도 가능해' — 기본 록 세트·모델 7번 기본 차림·자세 샘플샷 먼저)
   세트(직접 만든 오리지널): 큰북(킥, 오른발 페달)·작은북(스네어, 두 무릎 사이)·탐 2개(큰북 위)·플로어 탐(오른쪽)·하이햇(왼쪽, 왼발 페달)·크래시(왼쪽 위)·라이드(오른쪽 위)·의자(둥근 드럼 의자)
   순서: ① 의자에 앉힘(첼로자세와 같음) → ② 세트를 몸에 맞춰 놓음(작은북 윗면 = 팔꿈치 - --작은북아래) → ③ 두 발을 페달에 →
         ④ 손: 북채가 엄지·검지 사이에서 앞으로(손바닥 아래·안쪽으로 비스듬, 매치드 그립) — 채 끝이 치는 자리에 닿게 손목을 맞춤(오르간의 손 맞춤과 같은 방식) → 손가락은 채를 감쌈
   좌표: 인물 앞 = -Y, 인물 왼쪽 = +X, 바닥 z=0
   사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/드럼자세.py -- <인물.blend> <결과폴더> <이름>
         [--치기 기본,탐,심벌,플로어] [--방향 앞,왼옆,오른옆,비스듬] [--샘플 32] [--저장 결과.blend]
   치기(손 자리) 이름: 기본(오른손 하이햇·왼손 작은북, 팔 엇갈림) · 탐(오른손 탐2·왼손 탐1) · 심벌(오른손 라이드·왼손 크래시) · 플로어(오른손 플로어 탐·왼손 작은북) · 작은북(두 손 작은북)
         + 이름 뒤에 ^ 를 붙이면 채를 든 모습(치기 직전, 채 끝이 15cm 위) 예: --치기 기본,기본^"""
import bpy, sys, os, math
from mathutils import Vector as V, Matrix, Quaternion
a = sys.argv[sys.argv.index("--") + 1:]
src, outdir, name = a[0], a[1], a[2]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
import importlib.util as _iu0; _s0 = _iu0.spec_from_file_location("인물열기", os.path.join(os.path.dirname(os.path.abspath(__file__)), "GLB_MPFB이름.py")); _m0 = _iu0.module_from_spec(_s0); _s0.loader.exec_module(_m0); _m0.열기(src); sc = bpy.context.scene   # 인물 열기: .blend 또는 .glb(뼈 이름을 MPFB 로) — 모든 모델(사용자 2026-12-10)
for o in list(bpy.data.objects):
    if o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); pb = arm.pose.bones; B = arm.data.bones
def W(n, tail=False): return arm.matrix_world @ (pb[n].tail if tail else pb[n].head)
def upd(): bpy.context.view_layer.update()
def mat(nm, col, rough, metal=0.0):
    m = bpy.data.materials.new(nm); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    return m
def rot(bn, ax, deg):
    b = pb[bn]; b.rotation_mode = "QUATERNION"; b.rotation_quaternion = Quaternion(ax, math.radians(deg)) @ b.rotation_quaternion

# ── 신발 밑창 ~ 발목 높이(선 자세에서 잼): 페달 위에 발을 올릴 때 씀
dg = bpy.context.evaluated_depsgraph_get(); zmin = 9.0
for o in bpy.data.objects:
    if o.type == "MESH" and (any(k in o.name.lower() for k in ("shoe", "boot", "flat", "heel", "sandal", ".body")) or o.name.startswith("Mesh_")):   # Mesh_ = GLB 에서 옷·신발을 합친 메시(모델 2번)
        me = o.evaluated_get(dg).to_mesh(); M_ = o.matrix_world
        zmin = min(zmin, min((M_ @ v.co).z for v in me.vertices)); o.evaluated_get(dg).to_mesh_clear()
ANK = (W("foot.L").z + W("foot.R").z) / 2 - zmin
print(f"발목 ~ 신발 바닥 {ANK * 100:.1f}cm")

# ── ① 앉힘: 엉덩관절이 의자 위 --엉덩이 에 오게 인물 전체를 옮김(의자 가운데 = x 0, y 0)
SEAT = float(opt("--의자높이", "0.52")); HIPUP = float(opt("--엉덩이", "0.09"))
hip0 = (W("upperleg01.L") + W("upperleg01.R")) / 2
DZ, DY = SEAT + HIPUP - hip0.z, float(opt("--엉덩이뒤", "0.04")) - hip0.y
for o in bpy.data.objects:
    if o.parent is None and o.type in ("ARMATURE", "EMPTY", "MESH"): o.location.z += DZ; o.location.y += DY
upd(); hip = (W("upperleg01.L") + W("upperleg01.R")) / 2
for bn, k in (("spine05", 0.25), ("spine04", 0.25), ("spine03", 0.25), ("spine02", 0.25)):
    if bn in pb: rot(bn, (1, 0, 0), float(opt("--숙임", "8")) * k)
for bn, k in (("neck01", 0.5), ("head", 0.5)):
    if bn in pb: rot(bn, (1, 0, 0), float(opt("--고개숙임", "10")) * k)
upd()
print(f"인물을 {DZ:+.3f}m 내림, 엉덩관절 {tuple(round(v, 2) for v in hip)}")

def ik(chain_end, chain, tgt, pole, mid, tag, quiet=False):
    e = bpy.data.objects.new("목표" + tag, None); e.location = tgt; sc.collection.objects.link(e)
    p = bpy.data.objects.new("폴" + tag, None); p.location = pole; sc.collection.objects.link(p)
    for bn_ in ("lowerarm02", "upperarm02", "lowerleg02", "upperleg02"):
        for sd_ in "LR":
            if f"{bn_}.{sd_}" in pb: b_ = pb[f"{bn_}.{sd_}"]; b_.lock_ik_x = b_.lock_ik_z = True
    c = pb[chain_end].constraints.new("IK"); c.target = e; c.chain_count = chain; c.iterations = 300; c.pole_target = p
    best = None
    for ang in range(-180, 180, 15):
        c.pole_angle = math.radians(ang); upd(); d = (W(mid) - pole).length
        if best is None or d < best[0]: best = (d, ang)
    c.pole_angle = math.radians(best[1]); upd()
    if not quiet: print(f"  IK {tag}: 끝 오차 {(W(chain_end, True) - tgt).length * 100:.1f}cm, 관절 {tuple(round(v, 2) for v in W(mid))}")
    return c

# ── ② 드럼 세트: 높이는 팔꿈치(앉은 자세) 기준
ELB = (W("lowerarm01.L").z + W("lowerarm01.R").z) / 2
ZS = ELB - float(opt("--작은북아래", "0.13"))          # 작은북 윗면
KIT = bpy.data.objects.new("드럼", None); sc.collection.objects.link(KIT)
SHELL = mat("북통", tuple(float(c) for c in opt("--북색", "0.35,0.02,0.03").split(",")), 0.25, 0.35)
try: SHELL.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.8
except Exception: pass
HEAD = mat("북가죽", (0.86, 0.85, 0.80), 0.55); HEADB = mat("앞가죽", (0.02, 0.02, 0.02), 0.4)
CHR = mat("크롬", (0.82, 0.82, 0.84), 0.12, 1.0); BRZ = mat("심벌", (0.72, 0.52, 0.22), 0.22, 1.0)
BLK = mat("검정", (0.015, 0.015, 0.017), 0.5); STK = mat("북채", (0.62, 0.42, 0.22), 0.45)
def put(o, nm, m, parent=KIT):
    o.name = nm; o.data.materials.append(m); o.parent = parent; return o
def cyl(nm, c, r, h, m, axis=V((0, 0, 1)), verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=c); o = bpy.context.object
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = V((0, 0, 1)).rotation_difference(axis.normalized())
    for f in o.data.polygons: f.use_smooth = len(f.vertices) == 4
    return put(o, nm, m)
def rod(nm, p0, p1, r=0.009, m=None):
    p0, p1 = V(p0), V(p1); return cyl(nm, (p0 + p1) / 2, r, (p1 - p0).length, m or CHR, p1 - p0, 16)
def torus(nm, c, R, r, m, axis=V((0, 0, 1))):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=48, minor_segments=8, location=c); o = bpy.context.object
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = V((0, 0, 1)).rotation_difference(axis.normalized())
    for f in o.data.polygons: f.use_smooth = True
    return put(o, nm, m)
TARGET = {}      # 치는 자리: 이름 → (채 끝 자리, 북 윗면 방향)
def drum(nm, top, r, depth, tilt=V((0, 0, 1)), lugs=8, legs=False, front=None):
    """윗면 가운데 top, 반지름 r, 깊이 depth, 윗면 방향 tilt"""
    n = tilt.normalized(); c = top - n * depth / 2
    cyl(nm + "통", c, r, depth - 0.006, SHELL, n)
    cyl(nm + "가죽", top - n * 0.002, r - 0.004, 0.003, HEAD, n)
    cyl(nm + "아래가죽", top - n * (depth - 0.002), r - 0.004, 0.003, front or HEAD, n)
    torus(nm + "테", top, r + 0.002, 0.006, CHR, n); torus(nm + "아래테", top - n * depth, r + 0.002, 0.006, CHR, n)
    u = n.orthogonal().normalized(); w = n.cross(u)
    for k in range(lugs):                                         # 북 옆 쇠 고리(러그)
        t = 2 * math.pi * k / lugs; d = u * math.cos(t) + w * math.sin(t)
        rod(f"{nm}러그{k}", top - n * (depth * 0.3) + d * (r + 0.008), top - n * (depth * 0.7) + d * (r + 0.008), 0.006)
    TARGET[nm] = (top + n * 0.004 - (top - V((0, 0, top.z))).normalized() * 0 , n, r)
    return c
def stand(base, top, spread=0.22):
    rod("받침대", base + V((0, 0, 0.12)), top, 0.011)
    for k in range(3):
        t = 2 * math.pi * k / 3 + 0.5; d = V((math.cos(t), math.sin(t), 0))
        rod("받침다리", base + V((0, 0, 0.13)), base + d * spread + V((0, 0, 0.01)), 0.008)
def cymbal(nm, c, r, tilt):
    n = tilt.normalized()
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=r, radius2=0.05, depth=0.022, location=c); o = bpy.context.object
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = V((0, 0, 1)).rotation_difference(n)
    s = o.modifiers.new("두께", "SOLIDIFY"); s.thickness = 0.002
    for f in o.data.polygons: f.use_smooth = True
    put(o, nm, BRZ)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, location=c + n * 0.004, segments=32, ring_count=12); b = bpy.context.object
    b.scale = (1, 1, 0.35); b.rotation_mode = "QUATERNION"; b.rotation_quaternion = o.rotation_quaternion; put(b, nm + "종", BRZ)
    TARGET[nm] = (c + n * 0.006, n, r)

hx = float(opt("--세트옆", "0.0"))
# 큰북(22인치): 치는 면이 연주자 쪽, 바닥에 놓임
KR, KY = 0.28, float(opt("--큰북앞", "-0.62"))
drum("큰북", V((hx - 0.04, KY, KR)), KR, 0.40, V((0, 1, 0)), 10, front=HEADB)
for sx in (1, -1): rod("큰북발", V((hx - 0.04 + sx * 0.22, KY - 0.05, 0.10)), V((hx - 0.04 + sx * 0.34, KY + 0.05, 0.005)), 0.007)
# 작은북(14인치): 두 무릎 사이 조금 왼쪽, 연주자 쪽으로 살짝 기울임
SN = V((hx + 0.13, float(opt("--작은북앞", "-0.38")), ZS)); drum("작은북", SN, 0.178, 0.14, V((0, 0.10, 1)), 10)
stand(V((SN.x, SN.y - 0.02, 0)), SN - V((0, 0, 0.15)), 0.20)
for sx in (1, -1): rod("작은북받침팔", SN - V((0, 0, 0.15)), SN + V((sx * 0.16, 0.04 * sx, -0.10)), 0.006)
# 탐 2개(12·13인치): 큰북 위, 연주자 쪽으로 기울임
ZT = ZS + float(opt("--탐높이", "0.12"))
T1 = V((hx + 0.10, -0.60, ZT)); T2 = V((hx - 0.20, -0.60, ZT - 0.005))
drum("탐1", T1, 0.152, 0.20, V((-0.10, 0.45, 1)), 6); drum("탐2", T2, 0.165, 0.22, V((0.12, 0.45, 1)), 6)
for T_ in (T1, T2): rod("탐받침", V((hx - 0.05, KY + 0.02, 2 * KR - 0.01)), T_ - V((0, -0.10, 0.18)), 0.010)
# 플로어 탐(16인치): 오른쪽, 다리 셋
FT = V((hx - 0.46, -0.30, ZS - 0.02)); drum("플로어탐", FT, 0.203, 0.40, V((0.05, 0.08, 1)), 8)
for k in range(3):
    t = 2 * math.pi * k / 3 + 0.3; d = V((math.cos(t), math.sin(t), 0)); rod("플로어탐다리", FT + d * 0.23 - V((0, 0, 0.15)), FT + d * 0.27 - V((0, 0, FT.z - 0.005)), 0.008)
# 하이햇(14인치 두 장): 작은북 왼쪽, 왼발 페달
HH = V((hx + 0.42, -0.34, ZS + float(opt("--하이햇높이", "0.10"))))
cymbal("하이햇", HH, 0.178, V((0, 0, 1))); cymbal("하이햇아래", HH - V((0, 0, 0.012)), 0.178, V((0, 0, -1)))
stand(V((HH.x, HH.y, 0)), HH - V((0, 0, 0.02)), 0.24); rod("하이햇봉", HH - V((0, 0, 0.02)), HH + V((0, 0, 0.06)), 0.004)
# 크래시(16인치): 왼쪽 위, 라이드(20인치): 오른쪽 위
CR = V((hx + 0.42, -0.66, ZS + float(opt("--크래시높이", "0.40")))); RD = V((hx - 0.58, -0.58, ZS + 0.32))   # 크래시: 가슴 높이(0.52 는 오른손이 얼굴 앞을 가로질렀음, 2026-12-11)
cymbal("크래시", CR, 0.203, V((-0.25, 0.35, 1))); stand(V((CR.x + 0.08, CR.y - 0.05, 0)), CR - V((0, 0, 0.03)), 0.26)
cymbal("라이드", RD, 0.254, V((0.25, 0.30, 1))); stand(V((RD.x - 0.08, RD.y - 0.05, 0)), RD - V((0, 0, 0.03)), 0.28)
# 페달: 큰북(오른발)·하이햇(왼발). 발판은 앞이 들림(--페달각)
PA = math.radians(float(opt("--페달각", "18")))
def pedal(nm, heel):
    L = 0.27; d = V((0, -math.cos(PA), math.sin(PA)))
    o = cyl(nm + "발판", heel + d * L / 2 + V((0, 0, 0.012)), 0.045, L, BLK, d, 4); o.scale = (1.0, 0.25, 1.0)
    o.rotation_quaternion = d.to_track_quat("Z", "X")
    rod(nm + "밑판", heel + V((-0.05, 0.02, 0.006)), heel + V((0.05, 0.02, 0.006)), 0.012, BLK)
    return heel + V((0, 0, 0.012)), d
PK = V((hx - 0.13, -0.36, 0.0)); KHEEL, KDIR = pedal("큰북페달", PK)
rod("큰북비터", PK + KDIR * 0.27 + V((0, -0.04, 0.05)), V((PK.x, KY + 0.01, KR - 0.05)), 0.005)
PH = V((hx + 0.30, -0.30, 0.0)); HHEEL, HDIR = pedal("하이햇페달", PH)
# 의자(둥근 드럼 의자)
cyl("의자판", V((0, 0.02, SEAT - 0.04)), 0.19, 0.08, BLK); stand(V((0, 0.02, 0)), V((0, 0.02, SEAT - 0.08)), 0.25)
print(f"작은북 윗면 {ZS:.3f} (팔꿈치 {ELB:.3f}), 탐 {ZT:.3f}, 하이햇 {HH.z:.3f}")

# ── ③ 발: 오른발 = 큰북 페달, 왼발 = 하이햇 페달 (뒤꿈치가 발판 뒤에, 발바닥이 발판 기울기)
for sd, heel, d in (("R", KHEEL, KDIR), ("L", HHEEL, HDIR)):
    s = 1 if sd == "L" else -1
    ank = heel + d * float(opt("--발목앞", "0.06")) + V((0, 0, ANK * 0.85))
    c = ik("lowerleg02." + sd, 4, ank, V((s * 0.30 + heel.x, heel.y - 0.6, 0.7)), "lowerleg01." + sd, "다리" + sd)
    mats = {b_: pb[b_].matrix.copy() for b_ in (f"upperleg01.{sd}", f"upperleg02.{sd}", f"lowerleg01.{sd}", f"lowerleg02.{sd}")}
    pb["lowerleg02." + sd].constraints.remove(c)
    for b_, m_ in mats.items(): pb[b_].matrix = m_; upd()
    f = pb["foot." + sd]; f.rotation_mode = "QUATERNION"
    cur = (W("foot." + sd, True) - W("foot." + sd)); want = d.copy(); want.x = cur.normalized().x * 0.3; want.normalize()
    Aw0 = arm.matrix_world.to_3x3()
    dq = cur.normalized().rotation_difference(want)
    M = f.matrix.copy(); t = M.translation.copy(); M2 = (Aw0.inverted() @ dq.to_matrix() @ Aw0 @ M.to_3x3()).to_4x4(); M2.translation = t; f.matrix = M2; upd()

# ── ④ 손: 팔 IK → 손 방향 → 손가락 감쌈 → 북채(엄지·검지 사이) 끝이 치는 자리에 오게 손목을 옮겨 다시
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
GRIP = {2: (40, 75), 3: (55, 85), 4: (60, 85), 5: (62, 80)}       # 손가락 뿌리·가운데 굽힘(끝 = 가운데의 0.6) — 채를 감쌈
def curl(sd):
    for f, (b, m_) in GRIP.items():
        for j, th in ((1, b), (2, m_), (3, m_ * 0.6)):
            n = f"finger{f}-{j}.{sd}"; p_ = pb[n]; p_.rotation_mode = "QUATERNION"; p_.rotation_quaternion = Quaternion((1, 0, 0), math.radians(th))
    for j, (ax, th) in enumerate((((0, 0, 1), -10), ((1, 0, 0), 15), ((1, 0, 0), 20)), 1):   # 엄지는 채 옆을 따라 펴짐
        p_ = pb[f"finger1-{j}.{sd}"]; p_.rotation_mode = "QUATERNION"; p_.rotation_quaternion = Quaternion(ax, math.radians(th * ((1 if sd == "L" else -1) if ax[2] else 1)))   # 옆으로 도는 각은 좌우 거울
    upd()
def grip_point(sd):
    """채가 지나는 곳 = 엄지 끝마디 뿌리와 검지 가운데 마디 사이(조금 손바닥 쪽)"""
    fdir, palm = hand_frame(sd)                                     # 채는 손바닥 쪽으로 조금(손가락이 채를 감싸고 살을 뚫지 않게)
    return (W(f"finger1-3.{sd}") + W(f"finger2-2.{sd}")) / 2 + palm * float(opt("--채손바닥", "0.016"))
LF = float(opt("--채앞길이", "0.29")); LB = float(opt("--채뒤길이", "0.115"))   # 북채 41cm: 잡는 곳에서 앞 29cm·뒤 11.5cm
STICK = {}
def make_stick(sd):
    o = cyl("북채" + sd, V((0, 0, 0)), 0.0075, LF + LB, STK, V((0, 0, 1)), 16); o.parent = None
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0065, location=(0, 0, 0), segments=16, ring_count=8); t = bpy.context.object; put(t, "채끝" + sd, STK, o)
    t.scale = (1, 1, 1.5); STICK[sd] = (o, t)
def place_stick(sd, gp, tip):
    if sd not in STICK: make_stick(sd)
    o, t = STICK[sd]; d = (tip - gp).normalized(); L = LF + LB
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = V((0, 0, 1)).rotation_difference(d)
    o.location = gp + d * (LF - LB) / 2; t.location = V((0, 0, L / 2))
REST = {}; GRIPDIR = {}
def pose_hand(sd, tip, up=0.0):
    """채 끝을 tip(치는 자리) 에. 채 방향 후보(위에서 본 방향 ± · 내려가는 각)마다 손을 맞춰 보고 손목이 가장 덜 꺾이는 것을 고름
       손 방향 = 채를 엄지 반대쪽으로 --채비틈 돌린 것(채는 엄지·검지 사이에서 손바닥을 비스듬히 지남), 손바닥은 아래에서 안쪽으로 --손바닥안쪽"""
    s = 1 if sd == "L" else -1; nm = "왼손" if sd == "L" else "오른손"
    CH = [f"{b}.{sd}" for b in ("upperarm01", "upperarm02", "lowerarm01", "lowerarm02", "wrist")]
    HB = CH + [f"finger{f}-{j}.{sd}" for f in range(1, 6) for j in (1, 2, 3)]
    for b_ in HB: pb[b_].rotation_mode = "QUATERNION"
    if sd not in REST: REST[sd] = {b_: pb[b_].matrix_basis.copy() for b_ in HB}
    if sd not in GRIPDIR:                                             # 채가 손 안에서 지나는 길을 한 번 잼: 엄지·검지 사이(A) → 손바닥 아래를 비스듬히 지나 손날 쪽 손목 앞(B)
        for b_ in HB: pb[b_].matrix_basis = REST[sd][b_]
        curl(sd); f_, p_ = hand_frame(sd); s_ = f_.cross(p_); A_ = grip_point(sd); w_ = W("wrist." + sd)
        sg = 1 if (W(f"finger5-1.{sd}") - W(f"finger2-1.{sd}")).dot(s_) > 0 else -1
        B_ = w_ + s_ * sg * float(opt("--채뒤새끼쪽", "0.020")) + p_ * float(opt("--채뒤손바닥", "0.036")) + f_ * 0.010
        d_ = (A_ - B_).normalized(); l1 = V((d_.dot(f_), d_.dot(p_), d_.dot(s_))); l2 = V((0, 1, 0)) - l1 * l1[1]; l2.normalize(); GRIPDIR[sd] = (l1, l2, l1.cross(l2))
        print(f"  {nm} 채 길: 손 방향에서 옆으로 {math.degrees(math.atan2(abs(l1[2]), l1[0])):.0f}°, 손바닥 쪽으로 {math.degrees(math.asin(-l1[1])):.0f}°")
    sh = W(f"upperarm01.{sd}"); tipw = tip + V((0, 0, up))
    hz0 = (tip - sh); hz0.z = 0; hz0.normalize()
    inward = V((-s, 0, 0)); pa = math.radians(float(opt("--손바닥안쪽", "35")))
    def solve(dyaw, pitch, nit=2):
        hz = Quaternion(V((0, 0, 1)), math.radians(dyaw)) @ hz0
        D = (hz * math.cos(math.radians(pitch)) + V((0, 0, -math.sin(math.radians(pitch))))).normalized()
        DP0 = V((0, 0, -1)) * math.cos(pa) + inward * math.sin(pa); DP0 = (DP0 - D * DP0.dot(D)).normalized()   # 손바닥 방향(채에 수직)
        l1, l2, l3 = GRIPDIR[sd]; e3_ = D.cross(DP0)                   # 손 안에서 채가 지나는 방향(잰 것)이 D 와 겹치게 손을 돌림
        DF = (D * l1[0] + DP0 * l2[0] + e3_ * l3[0]).normalized(); DP = D * l1[1] + DP0 * l2[1] + e3_ * l3[1]; DP = (DP - DF * DP.dot(DF)).normalized()
        want = tipw - D * LF; tgt = want + V((0, 0.07, 0.03))
        for it in range(nit):
            for b_ in HB: pb[b_].matrix_basis = REST[sd][b_]
            upd()
            c = ik(f"lowerarm02.{sd}", 4, tgt, sh + V((s * float(opt("--팔꿈치옆", "0.22")), float(opt("--팔꿈치뒤", "0.25")), -0.50)), f"lowerarm01.{sd}", "팔" + sd, quiet=True)
            mats = {b_: pb[b_].matrix.copy() for b_ in CH}
            pb[f"lowerarm02.{sd}"].constraints.remove(c)
            for b_ in CH: pb[b_].matrix = mats[b_]; upd()
            e1, e2, e3 = orient(sd, DF, DP); curl(sd)
            gp = grip_point(sd); tgt = tgt + (want - gp)
        err = (want - gp).length
        elb = W(f"lowerarm01.{sd}")                                    # 팔꿈치가 어깨보다 뒤로·위로 빠지면 벌점(사용자 2026-12-11 '팔동작이 자연스럽게' — 팔은 몸 옆에 편하게)
        cost = e3 + 0.5 * e2 + 1000 * err + 0.3 * abs(pitch - (float(opt("--채각", "15")) - up * 250))   # 든 모습은 채 끝이 위로
        cost += float(opt("--팔꿈치벌점", "150")) * (max(0.0, elb.y - sh.y - 0.04) + max(0.0, elb.z - (sh.z - 0.20)))
        return cost, (D, want, gp, e1, e2, e3, dyaw, pitch)
    best = None
    for dyaw in (-40, -20, 0, 20, 40):
        for pitch in (5, 20, 35):
            r_ = solve(dyaw, pitch - up * 300)
            if best is None or r_[0] < best[0]: best = r_
    _, (D, want, gp, e1, e2, e3, dy, pt) = best
    for dyaw in (dy - 10, dy, dy + 10):                              # 가까이 다시 촘촘히
        for pitch in (pt - 7, pt, pt + 7):
            r_ = solve(dyaw, pitch)
            if r_[0] < best[0]: best = r_
    _, (D, want, gp, e1, e2, e3, dy, pt) = best
    _, (D, want, gp, e1, e2, e3, dy, pt) = solve(dy, pt, 4)
    place_stick(sd, gp, gp + D * LF)
    print(f"  {nm}: 채 끝 오차 {(gp + D * LF - tipw).length * 1000:.0f}mm, 채 방향 {dy:+.0f}° 내려감 {pt:.0f}°, 손바닥 {e2:.0f}° 손목 꺾임 {e3:.0f}°")
def hit(nm, toward=0.35):
    """북·심벌 위 치는 자리: 가운데에서 연주자 쪽으로 반지름의 toward 만큼"""
    c, n, r = TARGET[nm]; to_me = V((0, 0.0, 0)) - c; to_me = (to_me - n * to_me.dot(n)).normalized()
    return c + to_me * r * toward + n * 0.006
SNT = float(opt("--작은북자리", "0.0"))      # 작은북은 가운데를 침(몸 쪽으로 당기면 팔꿈치가 뒤로 빠지거나 손목이 꺾임)
POSES = {"기본": ("하이햇", "작은북"), "탐": ("탐2", "탐1"), "심벌": ("라이드", "크래시"), "플로어": ("플로어탐", "작은북"), "작은북": ("작은북", "작은북")}
def pose(p):
    up = 0.15 if p.endswith("^") else 0.0; R_, L_ = POSES[p.rstrip("^")]
    print(f"치기 {p}: 오른손 {R_} · 왼손 {L_}" + (" (채 듦)" if up else ""))
    tR, tL = hit(R_, 0.55 if R_ in ("하이햇", "라이드", "크래시") else 0.3), hit(L_, SNT if L_ == "작은북" else 0.3)
    if R_ == L_: tR += V((-0.05, 0, 0)); tL += V((0.05, 0, 0))
    pose_hand("L", tL, up); pose_hand("R", tR + V((0, 0, 0.0)), up)
SEQ = opt("--치기", "기본,탐,심벌,플로어").split(",")
pose(SEQ[0])

# ── 확인 샷: 검은 배경, 짙은 바닥
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0, 0, 0, 1); bg.inputs[1].default_value = 0.0
bpy.ops.mesh.primitive_plane_add(size=20); fl = bpy.context.object; fl.name = "바닥"; fl.data.materials.append(mat("바닥", (0.05, 0.05, 0.055), 0.7))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
c0 = V((0, -0.3, 0.8))
for nm_, loc, en in (("key", (-2, -3, 3), 500), ("fill", (3, -2, 2), 250), ("back", (0, 4, 3), 400), ("top", (0, -0.5, 4), 200)):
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
VIEWS = {"앞": ((0, -4.4, 1.2), 40), "왼옆": ((4.4, -0.3, 1.1), 40), "오른옆": ((-4.4, -0.3, 1.1), 40), "비스듬": ((-2.8, -3.4, 1.6), 40), "뒤": ((0, 4.4, 1.3), 40)}
look = V((0, -0.30, 0.78))
if "--방향없음" not in a:
    sheet([(t, VIEWS[t][0], look, VIEWS[t][1]) for t in opt("--방향", "앞,왼옆,오른옆,비스듬").split(",")], (520, 680), "방향")
if len(SEQ) > 1 or "--치기사진" in a:                    # 치기마다 두 장(연주자 오른쪽 앞 위·왼쪽 앞 위, 허리 위)
    rows = []
    for k, p in enumerate(SEQ):
        pose(p); hc = V((0, -0.12, ZS + 0.30))
        sheet([(f"치기{k}가", hc + V((-0.35, -2.1, 0.75)), hc, 34), (f"치기{k}나", hc + V((2.0, -0.55, 0.35)), hc + V((0, -0.1, 0)), 34)], (640, 420), f"치기{k}")
        rows.append(os.path.abspath(f"{outdir}/{name}_치기{k}.png"))
    out = np.concatenate([np.array(bpy.data.images.load(f).pixels[:], np.float32).reshape(420, 1280, 4) for f in rows][::-1], axis=0)
    oi = bpy.data.images.new("치기모음", 1280, 420 * len(rows)); oi.pixels = out.ravel(); oi.filepath_raw = os.path.abspath(f"{outdir}/{name}_치기모음.png"); oi.file_format = "PNG"; oi.save()
    pose(SEQ[0])
if opt("--영상"):   # 리듬 영상(사용자 2026-12-10 '영상테스트해줘'): 손마다 치는 자리별 자세(친 모습·든 모습)를 한 번씩 풀어 두고 프레임마다 박자에 맞춰 섞음 → 프레임 그림, mp4 는 밖에서
    BPM = float(opt("--빠르기", "100")); BEAT = 60 / BPM; BARS = int(opt("--마디", "2")); LEAD = BEAT
    SONG = __import__("json").load(open(opt("--곡"), encoding="utf-8")) if opt("--곡") else None   # 트롯연주곡.py 의 곡.json (사용자 2026-12-14 트로트 밴드 영상)
    if SONG: BPM = SONG["빠르기"]; BEAT = 60 / BPM; LEAD = SONG["앞"]; BARS = len(SONG["코드"])
    FPS = int(opt("--fps", "24")); sc.render.fps = FPS
    # ── 리듬(사용자 2026-12-11 '다른 리듬도 테스트'): 사건 = (박, 손, 치는 자리), 큰북 = 박 목록. 0 = 첫 박
    RHY = opt("--리듬", "8비트")
    def bar8(o, ev, kk, hh="하이햇"):                                    # 8비트: 오른손 8분음표(하이햇·라이드), 왼손 2·4박 작은북, 큰북 1·3·3&
        ev += [(o + k * 0.5, "R", hh) for k in range(8)] + [(o + 1, "L", "작은북"), (o + 3, "L", "작은북")]; kk += [o, o + 2, o + 2.5]
    def bar16(o, ev, kk):                                                # 16비트: 오른손 하이햇 16분음표, 왼손 2·4박, 큰북 1·2&·3
        ev += [(o + k * 0.25, "R", "하이햇") for k in range(16)] + [(o + 1, "L", "작은북"), (o + 3, "L", "작은북")]; kk += [o, o + 1.5, o + 2, o + 3.5]
    def fill(o, ev, kk, start=2.0):                                      # 필인: start 박부터 16분음표로 오른손·왼손 번갈아 작은북 → 탐1 → 탐2 → 플로어탐
        seq = ["작은북", "작은북", "탐1", "탐1", "탐2", "탐2", "플로어탐", "플로어탐"]
        n = int((4 - start) / 0.25); seq = (seq * 2)[:n] if n <= 8 else seq + ["플로어탐"] * (n - 8)
        if n < 8: seq = seq[8 - n:]
        ev += [(o + start + k * 0.25, "RL"[k % 2], seq[k]) for k in range(n)]; kk += [o + start]
    EV, KK = [], []
    if RHY == "8비트":
        for b in range(BARS): bar8(b * 4, EV, KK)
    elif RHY == "16비트":
        for b in range(BARS): bar16(b * 4, EV, KK)
    elif RHY == "록필":                                                  # 8비트 → 크래시+라이드 → 마디 끝 필인 → 크래시로 끝
        for b in range(BARS):
            o = b * 4; last = b == BARS - 1; mid = b == BARS // 2
            if last:
                EV += [(o + k * 0.5, "R", "라이드") for k in range(4)] + [(o + 1, "L", "작은북")]; KK += [o, o + 1.5]; fill(o, EV, KK, 2.0)
            elif mid:
                e2, k2 = [], []; bar8(o, e2, k2, "라이드"); EV += e2 + [(o, "L", "크래시")]; KK += k2   # 크래시(왼쪽)는 왼손 — 오른손으로 치면 팔이 얼굴 앞을 가림
            else: bar8(o, EV, KK)
        EV += [(BARS * 4, "R", "라이드")]; KK += [BARS * 4]                 # 끝: 오른손 라이드(오른쪽) 세게 — 필인 끝 플로어탐 바로 옆
    elif RHY == "트롯" and SONG:                                         # 곡.json 의 치는 박 그대로: 오른손 하이햇, 왼손 2·4박 작은북·크래시, 넘김(작은북 둘 → 탐 둘)은 두 손 번갈아
        H_ = SONG["치는박"]; fills = {round(b_, 3) for b_ in H_["탐"]}
        # 넘김(작은북 3·3.25박 → 탐 3.5·3.75박) 손 나눔 (사용자 2026-12-14 '드럼 오른손 너무 빠르게 순간이동'):
        #   예전엔 오른손이 하이햇 → 작은북 → 탐1 → 하이햇을 반 박(0.24초, 3장)마다 옮겨 다녀 순간이동처럼 보였음 →
        #   왼손 = 작은북 첫 타(3박) 뒤 크래시로 여유 있게, 오른손 = 작은북 3.25 → 탐1 → 탐2 로 가까운 곳을 쓸고 지나감,
        #   넘김 앞 반 박·뒤 한 마디 반 박의 하이햇은 비워 오른손이 옮겨 갈 시간을 줌(크래시 치는 동안 오른손은 쉼)
        FS = sorted({math.floor(b_ / 4) * 4 + 3 for b_ in H_["탐"]})
        EV += [(b_, "R", "하이햇") for b_ in H_["하이햇"] if not any(f_ - 0.75 <= b_ < f_ + 2.0 for f_ in FS)]
        for b_ in H_["작은북"]:
            if (b_ % 4) in (3.0, 3.25) and any(abs(b_ - f_) < 0.3 for f_ in FS): EV.append((b_, "L" if (b_ % 4) == 3.0 else "R", "작은북"))   # 넘김 시작
            else: EV.append((b_, "L", "작은북"))
        for b_ in H_["탐"]: EV.append((b_, "R", "탐1" if (b_ % 4) == 3.5 else "탐2"))
        EV += [(b_, "L", "크래시") for b_ in H_["크래시"]]               # 크래시(왼쪽 위)는 왼손 — 오른손이면 팔이 얼굴 앞을 가림
        KK += list(H_["큰북"])
    else: raise SystemExit(f"리듬 이름을 모름: {RHY} (8비트·16비트·록필·트롯)")
    EV.sort(); END = max(e[0] for e in EV) + (2.0 if RHY == "록필" else 0)
    def hb(sd): return [f"{b}.{sd}" for b in ("upperarm01", "upperarm02", "lowerarm01", "lowerarm02", "wrist")] + [f"finger{f}-{j}.{sd}" for f in range(1, 6) for j in (1, 2, 3)]
    def grab(sd):
        upd()                                                         # 채 자리를 먼저 갱신(안 하면 앞 자세의 채가 저장돼 채 끝이 늘 치는 자리에 붙어 있었음, 2026-12-11)
        Mw = arm.matrix_world @ pb["wrist." + sd].matrix
        return {b: pb[b].matrix_basis.copy() for b in hb(sd)}, Mw.inverted() @ STICK[sd][0].matrix_world
    UPH = {"하이햇": float(opt("--하이햇듦", "0.10")), "라이드": 0.10, "크래시": 0.14}   # 다 들었을 때 채 끝 높이(m), 나머지 북은 --드는높이
    KEY, TPOS = {}, {}
    both = {t for t in {e[2] for e in EV} if {e[1] for e in EV if e[2] == t} == {"R", "L"}}   # 두 손이 같이 치는 북은 손마다 4cm 비켜 침
    for sd in ("R", "L"):
        for tg in sorted({e[2] for e in EV if e[1] == sd}):
            t_ = hit(tg, 0.55 if tg in ("하이햇", "라이드", "크래시") else (SNT if tg == "작은북" else 0.3)) + (V(((-0.04 if sd == "R" else 0.04), 0, 0)) if tg in both else V((0, 0, 0)))
            TPOS[(sd, tg)] = t_; print(f" {sd} {tg}:", flush=True)
            pose_hand(sd, t_, 0.0); KEY[(sd, tg, 0)] = grab(sd)
            pose_hand(sd, t_, UPH.get(tg, float(opt("--드는높이", "0.16")))); KEY[(sd, tg, 1)] = grab(sd)
    PW = tuple(float(v) for v in opt("--손목먼저", "1.4,0.7").split(","))   # 손목이 먼저 꺾여 올라가고 팔은 뒤따름(채찍처럼)
    def blend_pose(sd, tg, w):
        (A, SA), (Bk, SB) = KEY[(sd, tg, 0)], KEY[(sd, tg, 1)]; wa, ww = w ** PW[0], w ** PW[1]; out = {}
        for b in hb(sd):
            la, ra, _ = A[b].decompose(); lb, rb, _ = Bk[b].decompose(); w_ = wa if ("arm" in b) else ww
            out[b] = (la.lerp(lb, w_), ra.slerp(rb, w_))
        la, ra, _ = SA.decompose(); lb, rb, _ = SB.decompose(); return out, (la.lerp(lb, w), ra.slerp(rb, w))
    def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
    def hand_state(sd, tb):
        """지금 손: 앞 치기 p·다음 치기 n 사이에서 높이 w(0 = 친 모습, 1 = 다 든 모습)와 자리 옮김 m(0 = p 자리, 1 = n 자리)
           치고 → 튕겨 쉬는 높이로 → (다음 자리로 옮기며) 끝까지 듦 → 점점 빨라지며 내려침. 치는 사이가 짧으면(16분음표·필인) 작게"""
        hs = [e for e in EV if e[1] == sd]; prv = [e for e in hs if e[0] <= tb + 1e-6]; nxt = [e for e in hs if e[0] > tb + 1e-6]
        if not prv and not nxt: return None
        if not prv: p, n = None, nxt[0]
        else: p, n = prv[-1], (nxt[0] if nxt else None)
        gap = (n[0] - p[0]) if (p and n) else 2.0
        up_t, down_t = min(0.30, 0.32 * gap), min(0.26, 0.36 * gap); prep_t = max(0.0, min(0.55, gap - up_t - down_t))
        rest = 0.30 if gap >= 1 else 0.55; amp = min(1.0, gap / 0.5) ** 0.7
        if n and n[2] in ("하이햇", "라이드") and abs(n[0] % 1 - 0.5) < 1e-6: amp *= 0.8      # 엇박 앞은 조금 덜 듦
        if n and (n[2] == "크래시" or n is EV[-1]): amp = 1.0            # 크래시·마지막 치기는 크게
        if p: x = min(1.0, (tb - p[0]) / up_t); bounce = rest * amp * (1 - (1 - x) ** 2)
        else: bounce = rest * amp
        if not n: return (p[2], p[2], bounce, 0.0)
        d = n[0] - tb
        if d >= down_t + prep_t: w = bounce
        elif d >= down_t: w = bounce + (amp - bounce) * ease((down_t + prep_t - d) / max(prep_t, 1e-6))
        else: w = amp * (1 - (1 - d / down_t) ** 2)
        if not p: return (n[2], n[2], w, 1.0)
        s0 = p[0] + up_t * 0.3; m = 1.0 if d < down_t else ease((tb - s0) / max(1e-6, (n[0] - down_t) - s0))
        if gap < 0.6 and p[2] != n[2]:                                 # 빠른 넘김(16분음표)에서 다른 북으로: 치는 사이 내내 옮겨 감 — 예전엔 1~2장 사이에 20cm 를 건너뛰어 순간이동처럼 보였음(2026-12-14)
            m = ease((tb - p[0]) / gap)
        return (p[2], n[2], w, m)
    def set_hand(sd, st):
        a_, b_, w, m = st; Pa, Sa = blend_pose(sd, a_, w)
        if a_ != b_ and m > 0:
            Pb, Sb = blend_pose(sd, b_, w); P = {b: (Pa[b][0].lerp(Pb[b][0], m), Pa[b][1].slerp(Pb[b][1], m)) for b in Pa}; S_ = (Sa[0].lerp(Sb[0], m), Sa[1].slerp(Sb[1], m))
        else: P, S_ = Pa, Sa
        for b, (l_, r_) in P.items(): pb[b].matrix_basis = Matrix.Translation(l_) @ r_.to_matrix().to_4x4()
        return Matrix.Translation(S_[0]) @ S_[1].to_matrix().to_4x4()
    def focus(sd, st):
        a_, b_, w, m = st; return TPOS[(sd, a_)].lerp(TPOS[(sd, b_)], m)
    fb = pb["foot.R"]; F0 = fb.matrix_basis.copy(); HD = {b: pb[b].matrix_basis.copy() for b in ("neck01", "head") if b in pb}
    SPB = [b for b in ("spine02", "spine03", "spine04", "spine05") if b in pb]; SP0 = {b: pb[b].matrix_basis.copy() for b in SPB}
    BASEF = None
    PL = bpy.data.objects.get("큰북페달발판"); PL0 = PL.matrix_world.copy() if PL else None
    def kick_w(tb):
        d = min([tb - k for k in KK if tb - k >= -0.12] + [9]); return math.exp(-max(0, d) / 0.12) if d > -0.12 else 0.0
    camA, camB = V(tuple(float(v) for v in opt("--캠시작", "0.6,-2.4,1.9").split(","))), V(tuple(float(v) for v in opt("--캠끝", "0.4,-1.85,1.7").split(",")))
    lookc = V((0, -0.22, ZS + 0.18)); cam.data.lens = float(opt("--렌즈", "35"))
    sc.render.resolution_x, sc.render.resolution_y = (int(v) for v in opt("--크기", "640x360").split("x"))
    NF = int(round((LEAD + max(BARS * 4, END) * BEAT + 0.6) * FPS)); fr = opt("--프레임"); f0, f1 = (int(v) for v in fr.split("-")) if fr else (0, NF - 1)
    fdir = os.path.abspath(f"{outdir}/{name}_프레임"); os.makedirs(fdir, exist_ok=True)
    SND = {"큰북": KK}
    for b_, sd_, tg_ in EV: SND.setdefault(tg_, []).append(b_)
    import json as _js; _js.dump({"빠르기": BPM, "앞": LEAD, **{k: SND.get(k, []) for k in ("하이햇", "작은북", "큰북")}, **{k: v for k, v in SND.items() if k not in ("하이햇", "작은북", "큰북")}, "fps": FPS, "프레임수": NF, "리듬": RHY},
              open(f"{outdir}/{name}_박자.json", "w"), ensure_ascii=False)
    TRT = None
    if opt("--트롯표"):                                                   # 트로트 밴드 영상: 카메라·빛은 무대 카메라표(실사3D/트롯공통.py), 투명 바탕
        _TR = {}; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "트롯공통.py"), encoding="utf-8").read(), _TR)
        TRT = _TR["준비"](sc, cam, opt("--트롯표"), opt("--트롯이름", "드럼"), os.path.abspath(outdir), int(opt("--샘플", "24")))
        NF = TRT.N; f0, f1 = (int(v) for v in fr.split("-")) if fr else (0, NF - 1)
    print(f"영상: {RHY} {BPM:.0f}BPM {BARS}마디, {NF}프레임, 치기 {len(EV)}번", flush=True)
    for f in range(f0, min(f1, NF - 1) + 1):
        t = f / FPS; tb = (t - LEAD) / BEAT
        if TRT and os.path.exists(TRT.파일(f)): continue
        for b in SPB: pb[b].matrix_basis = SP0[b]
        ST = {sd: hand_state(sd, tb) for sd in ("R", "L")}; SREL = {sd: set_hand(sd, ST[sd]) for sd in ("R", "L") if ST[sd]}
        upd(); UA = {sd: pb[f"upperarm01.{sd}"].matrix.copy() for sd in SREL}
        # 상체(사용자 2026-12-11 '상체도 조금 움직이면서'): 두 손이 치는 곳 쪽으로 몸을 살짝 돌리고(멀리 있는 탐은 조금 숙임) + 고개와 같은 박으로 앞뒤 물결
        fc = (focus("R", ST["R"]) + focus("L", ST["L"])) / 2 if (ST["R"] and ST["L"]) else None
        if fc is not None and BASEF is None: BASEF = (TPOS.get(("R", "하이햇"), fc) + TPOS.get(("L", "작은북"), fc)) / 2
        NB = float(opt("--끄덕박", "2")); ph = ((tb - 0.15) / NB) if tb > 0 else 0.0
        groove = (0.5 - 0.5 * math.cos(2 * math.pi * ph)) * min(1.0, max(0.0, tb) / NB)
        yaw = max(-7.0, min(7.0, float(opt("--몸돌림", "10")) * (fc.x - BASEF.x))) if fc is not None else 0.0
        lean = max(0.0, min(3.0, float(opt("--몸숙임", "7")) * (BASEF.y - fc.y))) + float(opt("--몸물결", "1.2")) * groove if fc is not None else 0.0
        for b in SPB:
            turn(b, Quaternion(V((0, 0, 1)), math.radians(yaw / len(SPB))))
            side = (Aw @ pb[b].matrix.to_3x3() @ V((1, 0, 0))).normalized(); turn(b, Quaternion(side, math.radians(lean / len(SPB))))
        for sd, M in UA.items():                                         # 팔은 방향 그대로 두고 어깨를 따라 옮겨만 감 → 채 끝이 북 위에서 벗어나지 않음
            M2 = M.copy(); M2.translation = pb[f"upperarm01.{sd}"].matrix.translation; pb[f"upperarm01.{sd}"].matrix = M2; upd()
        for sd, R_ in SREL.items(): STICK[sd][0].matrix_world = arm.matrix_world @ pb["wrist." + sd].matrix @ R_
        kw = kick_w(tb); ax = ((arm.matrix_world @ pb["foot.R"].matrix).to_3x3() @ V((1, 0, 0))).normalized()
        fb.matrix_basis = F0; upd(); M = fb.matrix.copy(); t0_ = M.translation.copy()
        M2 = (Aw.inverted() @ Quaternion(ax, math.radians(-14 * kw)).to_matrix() @ Aw @ M.to_3x3()).to_4x4(); M2.translation = t0_; fb.matrix = M2
        if PL: PL.matrix_world = Matrix.Translation(KHEEL) @ Matrix.Rotation(math.radians(14 * kw), 4, "X") @ Matrix.Translation(-KHEEL) @ PL0
        bob = float(opt("--끄덕각", "3.0")) * groove                     # 고개: NB 박에 한 번, 물결처럼 부드럽게 앞뒤(사용자 2026-12-11 '목이 너무 빠르게 움직임 — 앞뒤는 좋은데')
        for b, m_ in HD.items(): pb[b].matrix_basis = m_ @ Quaternion((1, 0, 0), math.radians(bob)).to_matrix().to_4x4()
        upd()
        tip = {sd: (STICK[sd][0].matrix_world @ V((0, 0, (LF + LB) / 2))) for sd in SREL}
        print(f"  {f:04d} 박 {tb:5.2f} 몸 돌림 {yaw:+.1f}° 숙임 {lean:.1f}°  " + "  ".join(f"{sd} {ST[sd][0]}→{ST[sd][1]} w{ST[sd][2]:.2f} m{ST[sd][3]:.2f} 끝({tip[sd].x:+.2f},{tip[sd].y:+.2f},{tip[sd].z:.2f})" for sd in SREL), flush=True)
        if TRT: TRT.찍기(f); continue
        CUT2 = (LEAD + max(1, BARS // 2) * 4 * BEAT) if opt("--컷", "1") == "2" else 1e9   # 컷 2개(사용자 2026-12-10): 앞 절반 = 앞 비스듬 다가가기, 뒤 절반 = 연주자 왼쪽 옆 허리 높이 옆 이동
        if t < CUT2:
            T1 = min(CUT2, NF / FPS); u = t / T1; u = u * u * (3 - 2 * u); cam.location = camA.lerp(camB, u); lk = lookc; cam.data.lens = float(opt("--렌즈", "35"))
        else:
            u = (t - CUT2) / max(0.1, NF / FPS - CUT2); u = u * u * (3 - 2 * u)
            cam.location = V((2.05, -0.95, ZS + 0.35)).lerp(V((2.0, -0.35, ZS + 0.30)), u); lk = V((0.05, -0.30, ZS - 0.02)); cam.data.lens = float(opt("--렌즈2", "32"))
        cam.rotation_euler = (lk - cam.location).to_track_quat("-Z", "Y").to_euler()
        if "--이어서" in a and os.path.exists(f"{fdir}/{f:04d}.png"): continue   # 서버가 다시 켜져 멈췄을 때: 이미 그린 장면은 건너뜀
        if "--그림없이" not in a: sc.render.filepath = f"{fdir}/{f:04d}.png"; bpy.ops.render.render(write_still=True)
if opt("--저장"): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--저장")))
print("끝")
