"""아쟁 연주 자세 — 한복 입고 바닥에 책상다리로 앉아 아쟁을 활로 켬 (사용자 2026-12-11 '이 악기는 아쟁인데 연주 샷가능해?' → '1번. 한복도 만들어지면 한복으로')
   첼로 자세(첼로자세.py)와 같은 순서: ① 몸(앉기·다리·손 자리) → ② 악기를 몸에 맞춰 얹음 → ③ 손을 확대해 고침
   · 한복(코드로 만든 오리지널): 저고리 = 몸 윗부분·팔을 한 겹 부풀린 껍질(몸 뼈 무게를 그대로 따라감) + 흰 동정 + 고름,
     치마 = 가슴에서 바닥까지 넓은 천을 옷감 흉내(cloth)로 떨어뜨려 무릎·바닥 위에 펼쳐지게, 버선 = 발을 부풀린 흰 껍질
   · 아쟁(코드로 만든 오리지널, 산조아쟁 크기): 울림통 길이 1.48m·폭 0.23m, 앞판 둥글게, 좌단·현침, 줄 8, 안족 8(비스듬한 줄), 부들·술, 봉미, 받침대(초상), 활
     머리(좌단)는 연주자 오른쪽 받침대 위, 꼬리(봉미)는 왼쪽 바닥. 오른손 = 활(현침과 안족 사이 줄을 문지름), 왼손 = 안족 왼쪽 줄을 누름
   사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/아쟁자세.py -- <인물.blend> <결과폴더> <이름>
        [--방향 앞,왼옆,오른옆] [--샘플 32] [--크기 640] [--저장 결과.blend] [--한복색 저고리,치마,고름] [--치마프레임 50]
   좌표: 인물 앞 = -Y, 인물 왼쪽 = +X, 바닥 z=0"""
import bpy, bmesh, sys, os, math
from mathutils import Vector as V, Matrix, Quaternion
a = sys.argv[sys.argv.index("--") + 1:]
src, outdir, name = a[0], a[1], a[2]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
def fv(k, d): return V(tuple(float(x) for x in opt(k, d).split(",")))
HERE = os.path.dirname(os.path.abspath(__file__))
import importlib.util as _iu0; _s0 = _iu0.spec_from_file_location("인물열기", os.path.join(HERE, "GLB_MPFB이름.py")); _m0 = _iu0.module_from_spec(_s0); _s0.loader.exec_module(_m0); _m0.열기(src); sc = bpy.context.scene
for o in list(bpy.data.objects):
    if o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); pb = arm.pose.bones; B = arm.data.bones
body = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith(".body"))
def W(n, tail=False): return arm.matrix_world @ (pb[n].tail if tail else pb[n].head)
def upd(): bpy.context.view_layer.update()
def mat(nm, col, rough, metal=0.0, sheen=0.0):
    m = bpy.data.materials.new(nm); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if sheen and "Sheen Weight" in b.inputs: b.inputs["Sheen Weight"].default_value = sheen * 0.25; b.inputs["Sheen Tint"].default_value = (*col, 1) if hasattr(b.inputs["Sheen Tint"], "default_value") and len(b.inputs["Sheen Tint"].default_value) == 4 else b.inputs["Sheen Tint"].default_value
    return m
def rot(bn, ax, deg):
    b = pb[bn]; b.rotation_mode = "QUATERNION"; b.rotation_quaternion = Quaternion(ax, math.radians(deg)) @ b.rotation_quaternion
def link(o): sc.collection.objects.link(o); return o
def hexcol(h): h = h.lstrip("#"); return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))

# ── 0. 입던 옷·신발 벗기(한복으로 갈아입음), 옷이 가리던 몸 숨김 풀기
for o in list(bpy.data.objects):
    if o.type == "MESH" and o.parent == arm and o is not body and any(isinstance(o.get(k), str) and o.get(k).lower() == "clothes" for k in o.keys()):
        print("벗음", o.name); bpy.data.objects.remove(o)
for o in list(bpy.data.objects):   # 이름으로도(옷 표시가 없는 옛 파일)
    if o.type == "MESH" and any(s in o.name.lower() for s in ("dress", "skirt", "shirt", "flats", "boots", "booties", "shoes", "suit", "t-bar")): bpy.data.objects.remove(o)
for m in [m for m in body.modifiers if m.type == "MASK" and m.name.startswith("Delete.")]: body.modifiers.remove(m)

# ── 1. 한복 껍질(쉰 자세에서 몸을 베껴 부풀림 → 몸과 같은 뼈 무게로 따라감)
arm.data.pose_position = "REST"
for p_ in pb: p_.rotation_mode = "QUATERNION"; p_.rotation_quaternion = Quaternion(); p_.location = V(); p_.scale = V((1, 1, 1))
upd()
bgn = {g.index: g.name for g in body.vertex_groups}
helper = body.vertex_groups.get("HelperGeometry") or next((g for g in body.vertex_groups if "helper" in g.name.lower()), None)
def dominant(v):
    gs = [g for g in v.groups if bgn[g.group] in B and g.weight > 0]
    return bgn[max(gs, key=lambda g: g.weight).group] if gs else ""
def rest_copy(nm):
    keep = [(m, m.show_viewport) for m in body.modifiers]
    for m, _ in keep: m.show_viewport = False
    upd(); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(body.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    for m, s in keep: m.show_viewport = s
    o = bpy.data.objects.new(nm, me); link(o); o.matrix_world = body.matrix_world.copy()
    for g in body.vertex_groups: o.vertex_groups.new(name=g.name)
    o.parent = arm; o.matrix_parent_inverse = arm.matrix_world.inverted() @ Matrix() if False else o.matrix_parent_inverse
    return o
SHZ = W("upperarm01.L").z   # 어깨 높이(쉰 자세)
BUSTZ = W("breast.L", True).z if "breast.L" in pb else SHZ - 0.12
JCUT = SHZ - float(opt("--저고리길이", "0.135"))   # 저고리 아랫단: 어깨에서 13.5cm 아래(가슴 위 — 치마허리가 가슴을 덮음)
CHZ = JCUT + 0.01   # 치마 허리(가슴) 높이
NECKZ = W("neck01").z; SP01Z = W("spine01").z
print(f"어깨 {SHZ:.3f}, 저고리 단 {JCUT:.3f}, 목 {NECKZ:.3f}")
TORSO = ("spine", "breast", "clavicle", "shoulder01", "neck01")
ARMB = ("upperarm", "lowerarm")
def jeogori_keep(co, bn):
    if bn.startswith(ARMB): return True
    if bn.startswith("wrist") or bn.startswith("finger") or bn.startswith("metacarpal"): return False
    if bn.startswith(TORSO) or bn.startswith("pelvis") or bn == "root":
        if co.z < JCUT: return False
        if co.z > NECKZ - 0.005: return False
        # 앞 V 깃: 앞 가운데를 목 아래 9cm 까지 열어 둠(동정·속 몸이 보임)
        if co.y < 0 and abs(co.x) < 0.075 * max(0.0, (co.z - (NECKZ - 0.115)) / 0.115) + 0.008 and co.z > NECKZ - 0.115: return False
        return True
    return False
def shell(nm, keep_fn, off, color, rough, thick=0.002, extra=None):
    o = rest_copy(nm); bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    dl = bm.verts.layers.deform.active; hidx = helper.index if helper else -1
    dead = []
    for v in bm.verts:
        dv = v[dl] if dl else {}
        if hidx in dv and dv[hidx] > 0.5: dead.append(v); continue
        gs = [(bgn[k], w) for k, w in dv.items() if bgn.get(k) in B]
        bn = max(gs, key=lambda t: t[1])[0] if gs else ""
        if not keep_fn(v.co, bn): dead.append(v)
    bmesh.ops.delete(bm, geom=dead, context="VERTS")
    bm.normal_update()
    for v in bm.verts:
        d = off(v.co) if callable(off) else off
        v.co += v.normal * d
    if extra: extra(bm)
    bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons: p.use_smooth = True
    o.data.materials.clear(); o.data.materials.append(mat(nm, color, rough, sheen=0.6))   # 몸에서 베낀 피부 재질은 빼고
    s = o.modifiers.new("두께", "SOLIDIFY"); s.thickness = thick; s.offset = 1
    am = o.modifiers.new("뼈", "ARMATURE"); am.object = arm
    o.modifiers.move(o.modifiers.find("뼈"), 0)
    sd = o.modifiers.new("매끈", "SUBSURF"); sd.levels = 1; sd.render_levels = 1
    print(f"{nm}: 점 {len(o.data.vertices)}")
    return o
JC, CC, GC = [hexcol(x) for x in opt("--한복색", "dcbc55,a3162e,6e1030").split(",")]
def j_off(co):   # 팔(소매)은 넉넉히, 몸판은 살짝
    return 0.006 if abs(co.x) < 0.17 else 0.013
jeo = shell("저고리", jeogori_keep, j_off, JC, 0.62)
WRL, WRR = W("wrist.L"), W("wrist.R")
kkeut = shell("끝동", lambda co, bn: bn.startswith("lowerarm") and min((co - WRL).length, (co - WRR).length) < float(opt("--끝동", "0.05")), 0.016, GC, 0.5)
beo = shell("버선", lambda co, bn: bn.startswith(("foot", "toe")) or (bn.startswith("lowerleg02") and co.z < 0.16), 0.004, (0.93, 0.92, 0.88), 0.7)

# 동정(흰 깃 띠): 저고리 목둘레 가장자리를 따라 1.6cm 띠
def collar():
    bm = bmesh.new(); bm.from_mesh(jeo.data); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    ed = [e for e in bm.edges if e.is_boundary and all(v.co.z > SHZ - 0.12 and abs(v.co.x) < 0.11 for v in e.verts)]
    me = bpy.data.meshes.new("동정"); vs = []; fs = []
    for e in ed:
        p0, p1 = e.verts[0].co.copy(), e.verts[1].co.copy(); n0, n1 = e.verts[0].normal.copy(), e.verts[1].normal.copy()
        k = len(vs); dn = V((0, 0, -0.016))
        vs += [p0 + n0 * 0.0025, p1 + n1 * 0.0025, p1 + n1 * 0.0035 + dn, p0 + n0 * 0.0035 + dn]; fs.append((k, k + 1, k + 2, k + 3))
    bm.free(); me.from_pydata(vs, [], fs); o = bpy.data.objects.new("동정", me); link(o); o.matrix_world = jeo.matrix_world.copy()
    o.data.materials.append(mat("동정", (0.95, 0.95, 0.93), 0.5))
    for g in body.vertex_groups: o.vertex_groups.new(name=g.name)
    dt = o.modifiers.new("무게", "DATA_TRANSFER"); dt.object = body; dt.use_vert_data = True; dt.data_types_verts = {"VGROUP_WEIGHTS"}; dt.vert_mapping = "NEAREST"
    am = o.modifiers.new("뼈", "ARMATURE"); am.object = arm
    s = o.modifiers.new("두께", "SOLIDIFY"); s.thickness = 0.0015
    print("동정 조각", len(fs)); return o
dong = collar()
arm.data.pose_position = "POSE"; upd()

# ── 2. 바닥에 책상다리로 앉기: 방석 위 엉덩관절 높이 --엉덩이
CUSH = float(opt("--방석", "0.06")); HIPZ = CUSH + float(opt("--엉덩이", "0.10"))
hip0 = (W("upperleg01.L") + W("upperleg01.R")) / 2
for o in bpy.data.objects:
    if o.parent is None and o.type in ("ARMATURE", "EMPTY", "MESH", "CURVES"): o.location.z += HIPZ - hip0.z
upd(); hip = (W("upperleg01.L") + W("upperleg01.R")) / 2
print(f"엉덩관절 높이 {hip.z:.3f}")
LEAN = float(opt("--숙임", "14"))
for bn, k in (("spine05", 0.3), ("spine04", 0.3), ("spine03", 0.2), ("spine02", 0.2)):
    if bn in pb: rot(bn, (1, 0, 0), LEAN * k)
for bn, k in (("neck01", 0.5), ("head", 0.5)):
    if bn in pb: rot(bn, (1, 0, 0), float(opt("--고개숙임", "10")) * k)
if "head" in pb: rot("head", (0, 0, 1), float(opt("--고개돌림", "-8")))   # 활 쪽(오른쪽)을 조금 봄
upd()
def ik(chain_end, chain, tgt, pole, mid, tag):
    e = link(bpy.data.objects.new("목표" + tag, None)); e.location = tgt
    p = link(bpy.data.objects.new("폴" + tag, None)); p.location = pole
    for bn_ in ("lowerarm02", "upperarm02", "lowerleg02", "upperleg02"):
        for sd_ in "LR":
            if f"{bn_}.{sd_}" in pb: b_ = pb[f"{bn_}.{sd_}"]; b_.lock_ik_x = b_.lock_ik_z = True
    c = pb[chain_end].constraints.new("IK"); c.target = e; c.chain_count = chain; c.iterations = 300; c.pole_target = p
    best = None
    for ang in range(-180, 180, 15):
        c.pole_angle = math.radians(ang); upd(); d = (W(mid) - pole).length
        if best is None or d < best[0]: best = (d, ang)
    c.pole_angle = math.radians(best[1]); upd()
    print(f"  IK {tag}: 끝 오차 {(W(chain_end, True) - tgt).length * 100:.1f}cm, 관절 {tuple(round(v, 2) for v in W(mid))}")
    return c
# 책상다리: 오른발은 왼 무릎 밑, 왼발은 오른 정강이 앞(발목이 서로 엇갈림), 무릎은 옆·앞으로 벌어져 낮게
KX, KY, KZ = float(opt("--무릎옆", "0.42")), float(opt("--무릎앞", "-0.30")), float(opt("--무릎높이", "0.17"))
AX, AY = float(opt("--발목옆", "0.17")), float(opt("--발목앞", "-0.17"))
ik("lowerleg02.L", 4, V((-AX, AY - 0.04, 0.085)), V((KX + 0.15, KY - 0.10, KZ)), "lowerleg01.L", "다리L")   # 왼발 → 오른쪽 앞
ik("lowerleg02.R", 4, V((AX, AY + 0.06, 0.07)), V((-KX - 0.15, KY - 0.10, KZ)), "lowerleg01.R", "다리R")   # 오른발 → 왼쪽(왼 정강이 밑)
for sd in "LR":   # 발등이 바깥·아래로 눕게(발바닥이 위를 봄)
    if "foot." + sd in pb: rot("foot." + sd, (0, 1, 0), 35 if sd == "L" else -35)
upd()

# ── 3. 아쟁(오리지널) — 머리가 오른쪽(-X) 받침대 위, 꼬리가 왼쪽 바닥
L_, WID = 1.48, 0.23
HEADX, TAILX = float(opt("--머리x", "-0.52")), None
YAW = math.radians(float(opt("--악기돌림", "4")))   # 꼬리가 앞으로 조금 나감
AY0 = float(opt("--악기앞", "-0.46"))
HEADB = float(opt("--머리높이", "0.20"))   # 머리 쪽 울림통 밑면 높이(받침대)
AXI = V((math.cos(YAW), math.sin(YAW), 0)).normalized()   # 머리 → 꼬리(왼쪽)
H0 = V((HEADX, AY0, 0))
def P(t, u, h):   # t: 머리 0 → 꼬리 1, u: 앞(-1)~뒤(+1) 폭 방향, h: 울림통 밑면 기준 높이
    side = V((-AXI.y, AXI.x, 0))   # 왼쪽으로 90° = 연주자 쪽(+Y)
    base = H0 + AXI * (t * L_) + side * (u * WID / 2)
    zb = HEADB + (0.004 - HEADB) * t   # 밑면: 머리 쪽은 받침대 위, 꼬리는 바닥
    return V((base.x, base.y, zb + h))
SLOPE = math.atan2(HEADB - 0.004, L_)
WOOD = mat("오동나무", (0.30, 0.15, 0.06), 0.45); DARK = mat("짙은나무", (0.11, 0.05, 0.02), 0.4); SILK = mat("명주실", (0.86, 0.80, 0.62), 0.45)
CORD = mat("부들", (0.55, 0.42, 0.25), 0.8, sheen=0.5); TASSEL = mat("술", (0.62, 0.48, 0.28), 0.8, sheen=0.7)
def loft(nm, NT, NU, fn, m):
    me = bpy.data.meshes.new(nm); bm = bmesh.new(); rows = []
    for i in range(NT + 1):
        rows.append([bm.verts.new(fn(i / NT, j / NU)) for j in range(NU + 1)])
    for i in range(NT):
        for j in range(NU): bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
    bm.to_mesh(me); bm.free(); o = link(bpy.data.objects.new(nm, me)); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o
TH = 0.065; ARCH = 0.022
def sb(t, s):   # 울림통 둘레: s 0→1 = 앞 밑 → 앞 옆 → 둥근 윗면 → 뒤 옆 → 뒤 밑
    if s < 0.1: u, h = -1, TH * s / 0.1 - 0.0
    elif s > 0.9: u, h = 1, TH * (1 - s) / 0.1
    else:
        k = (s - 0.1) / 0.8; u = -math.cos(k * math.pi) * 1.0; h = TH + ARCH * math.sin(k * math.pi) ** 1.2
        u = max(-1, min(1, u))
    w = 1.0 - 0.08 * t   # 꼬리 쪽이 조금 좁음
    return P(t, u * w, h)
box = loft("울림통", 60, 40, sb, WOOD)
bot = loft("울림통밑", 2, 2, lambda t, s: P(t, (s * 2 - 1) * (1.0 - 0.08 * t), 0.0005), DARK)
def topz(t, u): return TH + ARCH * max(0.0, 1 - u * u) ** 0.6   # 근사 윗면 높이
def cube(nm, c, s, m, rz=0.0, ry=0.0):
    me = bpy.data.meshes.new(nm); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(nm, me)); o.scale = s; o.location = c
    o.rotation_euler = (0, ry, math.atan2(AXI.y, AXI.x) + rz); o.data.materials.append(m)
    bv = o.modifiers.new("모깎기", "BEVEL"); bv.width = min(s) * 0.25; bv.segments = 2; return o
# 좌단(머리 판)·현침(줄 받침 턱)·봉미(꼬리)
cube("좌단", P(0.025, 0, TH + ARCH + 0.008), (0.07, WID * 0.98, 0.022), DARK, ry=SLOPE)
NUTT = 0.07; NUTH = TH + ARCH + 0.016
cube("현침", P(NUTT, 0, NUTH), (0.016, WID * 0.86, 0.02), DARK, ry=SLOPE)
cube("머리마구리", P(0.004, 0, (TH + ARCH) / 2), (0.012, WID * 0.99, TH + ARCH), DARK, ry=SLOPE)
cube("봉미", P(0.985, 0, TH * 0.6), (0.05, WID * 0.92, TH * 1.25), DARK, ry=SLOPE)
# 줄 8 + 안족 8(머리 쪽에서 꼬리 쪽으로 비스듬한 줄 — 낮은 줄(앞)일수록 꼬리 쪽)
NS = 8; STR = []
for k in range(NS):
    u = -0.78 + 1.56 * k / (NS - 1)   # 앞(-) → 뒤(+): 연주자에게 가까운 쪽이 높은 줄
    tb = 0.50 + 0.16 * (k / (NS - 1)) * -1 + 0.12   # 안족 자리(비스듬)
    tb = 0.46 + 0.16 * (1 - k / (NS - 1))
    bh = topz(tb, u) + float(opt("--안족높이", "0.055"))
    pA = P(NUTT, u * 0.92, NUTH + 0.010); pB = P(tb, u, bh); pC = P(0.955, u * 0.55, TH * 1.15)
    STR.append((pA, pB, pC))
    # 안족: 아래가 넓은 사다리꼴 기둥(다리 둘)
    for dd in (-1, 1):
        lg = cube(f"안족{k}_{dd}", (pB + P(tb, u, topz(tb, u)) ) / 2 + AXI * dd * 0.010 + V((0, 0, -0.002)), (0.008, 0.016, bh - topz(tb, u)), WOOD, ry=SLOPE + dd * 0.35)
    cube(f"안족{k}_머리", pB + V((0, 0, -0.004)), (0.03, 0.018, 0.008), WOOD, ry=SLOPE)
def tube(nm, pts, r, m):
    cu = bpy.data.curves.new(nm, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 2
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
    o = link(bpy.data.objects.new(nm, cu)); o.data.materials.append(m); return o
for k, (pA, pB, pC) in enumerate(STR):
    tube(f"줄{k}", [pA, pB, pC], 0.0011 if k < 4 else 0.0009, SILK)
# 부들: 꼬리 쪽에서 줄이 꼰 줄 고리로 이어지고 봉미를 넘어 아래로 감김 + 술
for k, (pA, pB, pC) in enumerate(STR):
    pts = []
    for i in range(41):
        s = i / 40; tt = 0.955 + 0.05 * s; ang = s * math.pi * 1.2
        c = P(tt, (-0.78 + 1.56 * k / (NS - 1)) * 0.55, TH * 1.15 - 0.06 * s)
        pts.append(c + V((0, 0, 0.012 * math.sin(ang * 3))) + AXI * 0.008 * math.cos(ang * 3))
    tube(f"부들{k}", pts, 0.0032, CORD)
for j, uu in enumerate((-0.35, 0.35)):   # 큰 매듭 두 개
    c = P(0.93, uu, TH * 1.3)
    for r_ in (0.028, 0.022):
        tube(f"매듭{j}_{r_}", [c + V((r_ * math.cos(q / 20 * 2 * math.pi) * AXI.x, r_ * math.cos(q / 20 * 2 * math.pi) * AXI.y, r_ * 0.6 * math.sin(q / 20 * 2 * math.pi))) for q in range(21)], 0.004, CORD)
    top = c + V((0, -0.11 if uu < 0 else -0.11, -0.02))
    for q in range(12):   # 술: 늘어진 실 다발
        ang = q / 12 * 2 * math.pi; s0 = P(0.94, uu - 0.9, TH * 0.9) if False else c + V((0, -0.125, -0.02))
        tube(f"술{j}_{q}", [s0, s0 + V((0.006 * math.cos(ang), 0.006 * math.sin(ang), -0.09))], 0.0016, TASSEL)
# 받침대(초상): 머리 쪽 밑, 두 다리 + 가로대
for dd in (-1, 1):
    pS = P(0.11, dd * 0.75, 0); cube(f"받침다리{dd}", V((pS.x, pS.y, pS.z / 2)), (0.03, 0.04, pS.z), DARK)
cube("받침가로", (P(0.11, 0, 0) * 1.0) + V((0, 0, -0.006)), (0.05, WID * 1.12, 0.03), DARK, ry=0)
print(f"아쟁: 머리 {tuple(round(v, 2) for v in P(0, 0, TH))}, 꼬리 {tuple(round(v, 2) for v in P(1, 0, 0))}, 기울기 {math.degrees(SLOPE):.1f}°")

# ── 4. 팔: 오른손 = 활(현침과 안족 사이, 줄 위), 왼손 = 안족 왼쪽 줄 위
BOWT = float(opt("--활자리", "0.20"))
bc = (STR[3][0] + (STR[3][1] - STR[3][0]) * ((BOWT - NUTT) / (0.46 + 0.16 * (1 - 3 / 7) - NUTT)))   # 4번 줄의 활 닿는 점
bc4 = (STR[4][0] + (STR[4][1] - STR[4][0]) * ((BOWT - NUTT) / (0.46 + 0.16 * (1 - 4 / 7) - NUTT)))
BC = (bc + bc4) / 2
side = V((-AXI.y, AXI.x, 0))
BD = (-side * 0.92 + V((0, 0, 0.30)) + AXI * 0.10).normalized()   # 활 방향: 손(연주자 쪽) → 활 끝(앞으로), 조금 위로
RH = BC + side * float(opt("--활손", "0.13")) + V((0, 0, float(opt("--활손높이", "0.06"))))
LT = float(opt("--왼손자리", "0.68"))
LP = P(LT, 0.10, TH + ARCH + 0.06)
ik("lowerarm02.R", 4, RH, RH + V((-0.28, 0.16, 0.12)), "lowerarm01.R", "팔R")
ik("lowerarm02.L", 4, LP + V((0, 0.03, 0.05)), LP + V((0.25, 0.20, 0.25)), "lowerarm01.L", "팔L")
upd()
# 손가락: 오른손은 활을 쥐듯 오므림, 왼손은 줄을 누르듯 살짝 둥글게
CURL = {"L": float(opt("--오므림L", "28")), "R": float(opt("--오므림R", "62"))}
for sd_ in "LR":
    for f in range(1, 6):
        for j in range(1, 4):
            bn = f"finger{f}-{j}.{sd_}"
            if bn in pb: rot(bn, (1, 0, 0), CURL[sd_] * (0.4 if f == 1 else 1))
upd()
# 활: 활을 손에 맞춤(첼로에서 배운 것) — 활대가 오므린 손가락이 둘러싼 빈 곳(손마디~손끝 가운데)을 지나 줄의 활 자리 BC 에 닿음
KNm = sum((W(f"finger{k}-1.R") for k in (2, 3, 4)), V()) / 3; TPm = sum((W(f"finger{k}-3.R", True) for k in (2, 3, 4)), V()) / 3
Hh = KNm * 0.45 + TPm * 0.55
BD = (BC + V((0, 0, 0.007)) - Hh).normalized()
FROG = Hh - BD * float(opt("--활잡는곳", "0.05"))
print(f"활: 손 → 줄 {(BC - Hh).length * 100:.1f}cm, 기울기 {math.degrees(math.asin(-BD.z)):.0f}°")
TIP = FROG + BD * 0.70
mid = (FROG + TIP) / 2 + V((0, 0, 0.025))
tube("활대", [FROG - BD * 0.03, mid, TIP], 0.0045, mat("활대", (0.32, 0.17, 0.08), 0.4))
tube("말총", [FROG + V((0, 0, -0.012)), TIP + V((0, 0, -0.004))], 0.0022, mat("말총", (0.85, 0.82, 0.74), 0.6))

# ── 5. 방석·바닥, 치마(옷감 흉내로 떨어뜨림)
me = bpy.data.meshes.new("방석"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()
cus = link(bpy.data.objects.new("방석", me)); cus.scale = (0.56, 0.52, CUSH); cus.location = (0, -0.04, CUSH / 2)
bv = cus.modifiers.new("둥글", "BEVEL"); bv.width = 0.025; bv.segments = 4; cus.data.materials.append(mat("방석", (0.35, 0.08, 0.10), 0.8, sheen=0.5))
bpy.ops.mesh.primitive_plane_add(size=8); floor = bpy.context.active_object; floor.name = "바닥"
floor.data.materials.append(mat("바닥", (0.30, 0.20, 0.12), 0.5))
upd()
# 치마: 가슴 둘레(지금 자세)에서 시작하는 넓은 종 모양 → 위 고리 고정, 몸·방석·바닥·악기에 부딪히며 떨어짐
dg = bpy.context.evaluated_depsgraph_get(); be = body.evaluated_get(dg); mb = be.to_mesh()
chest = [body.matrix_world @ v.co for v in mb.vertices]
zc = W("spine01").z - (SP01Z - JCUT) + float(opt("--치마허리", "0.012"))   # 지금 자세의 저고리 단 높이(조금 겹침)
near = [p for p in chest if abs(p.z - zc) < 0.012 and abs(p.x) < 0.2]
be.to_mesh_clear()
zc = sum(p.z for p in near) / len(near) + 0.005
cx = sum(p.x for p in near) / len(near); cy = sum(p.y for p in near) / len(near)
rx = max(abs(p.x - cx) for p in near) + 0.012; ry_ = max(abs(p.y - cy) for p in near) + 0.012
print(f"치마 허리: 높이 {zc:.3f}, 반지름 {rx:.3f}×{ry_:.3f}")
NA, NR = 72, 26; vs = []; fs = []
for i in range(NR + 1):
    s = i / NR; z = zc - (zc - 0.02) * s
    grow = 1 + 3.6 * s ** 1.3
    for j in range(NA):
        q = j / NA * 2 * math.pi; vs.append((cx + rx * grow * math.cos(q), cy + ry_ * grow * math.sin(q) * (1.0 + 0.25 * s), z))
for i in range(NR):
    for j in range(NA): fs.append((i * NA + j, i * NA + (j + 1) % NA, (i + 1) * NA + (j + 1) % NA, (i + 1) * NA + j))
me = bpy.data.meshes.new("치마"); me.from_pydata(vs, [], fs); chima = link(bpy.data.objects.new("치마", me))
for p in chima.data.polygons: p.use_smooth = True
pin = chima.vertex_groups.new(name="고정"); pin.add(list(range(NA)), 1.0, "REPLACE")
chima.data.materials.append(mat("치마", CC, 0.55, sheen=0.8))
for o in (body, cus, floor, box):
    c = o.modifiers.new("부딪힘", "COLLISION"); o.collision.thickness_outer = 0.006; o.collision.cloth_friction = 8
cl = chima.modifiers.new("옷감", "CLOTH"); cs = cl.settings; cs.quality = 6; cs.mass = 0.25; cs.tension_stiffness = 12; cs.compression_stiffness = 12
cs.bending_stiffness = 0.4; cs.vertex_group_mass = "고정"; cs.air_damping = 2.0
cl.collision_settings.use_self_collision = False; cl.collision_settings.distance_min = 0.006; cl.collision_settings.collision_quality = 3
NFR = int(opt("--치마프레임", "50")); cl.point_cache.frame_start = 1; cl.point_cache.frame_end = NFR; sc.frame_start = 1; sc.frame_end = NFR
for f in range(1, NFR + 1): sc.frame_set(f)
print("치마 떨어뜨림", NFR, "프레임")
sd_ = chima.modifiers.new("두께", "SOLIDIFY"); sd_.thickness = 0.002
ss = chima.modifiers.new("매끈", "SUBSURF"); ss.levels = ss.render_levels = 1
# 고름: 오른쪽 가슴(저고리 단 위)에서 늘어지는 긴 띠 두 가닥
upd(); gp = None
bp = W("breast.R", True) if "breast.R" in pb else W("spine01")
g0 = V((bp.x * 0.6 - 0.02, bp.y - 0.10, zc + 0.035))
dg = bpy.context.evaluated_depsgraph_get(); be = body.evaluated_get(dg); mb = be.to_mesh()
mw = body.matrix_world; pts = [mw @ v.co for v in mb.vertices if abs((mw @ v.co).z - (zc + 0.035)) < 0.01 and (mw @ v.co).y < -0.02]
be.to_mesh_clear()
if pts: g0 = min(pts, key=lambda p: (p.x - (-0.075)) ** 2 + 0.3 * p.y ** 2) + V((0, -0.012, 0))
GM = mat("고름", GC, 0.45, sheen=0.6)
for j, (ln, dx) in enumerate(((0.36, 0.012), (0.28, -0.020))):
    me = bpy.data.meshes.new("고름"); vs = []; fs = []
    for i in range(13):
        s = i / 12; z = g0.z - ln * s; y = g0.y - 0.02 * math.sin(s * math.pi) - 0.035 * s
        y = min(y, g0.y - 0.004)
        vs += [(g0.x + dx - 0.024, y, z), (g0.x + dx + 0.024, y, z)]
    for i in range(12): fs.append((i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2))
    me.from_pydata(vs, [], fs); o = link(bpy.data.objects.new(f"고름{j}", me)); o.data.materials.append(GM)
    o.modifiers.new("두께", "SOLIDIFY").thickness = 0.0015
# 몸 숨김: 저고리·치마 아래의 몸(목 아래 몸통·팔·다리·발) — 뚫고 나옴 막기
hid = body.vertex_groups.new(name="한복가림"); ids = []
for v in body.data.vertices:
    gs = [g for g in v.groups if bgn.get(g.group) in B and g.weight > 0]
    if not gs: continue
    bn = bgn[max(gs, key=lambda g: g.weight).group]
    if bn.startswith(("upperleg", "lowerleg", "foot", "toe", "pelvis", "spine05", "spine04", "spine03")) or bn == "root" or bn.startswith(ARMB): ids.append(v.index)
hid.add(ids, 1.0, "REPLACE"); mk = body.modifiers.new("한복가림", "MASK"); mk.vertex_group = hid.name; mk.invert_vertex_group = True
print("한복 아래 몸 숨김", len(ids))

# ── 6. 확인 그림: 흰 바탕 아님 — 바닥 위 따뜻한 빛, 세 방향
os.makedirs(outdir, exist_ok=True)
cd = bpy.data.cameras.new("cam"); cam = link(bpy.data.objects.new("cam", cd)); sc.camera = cam; cd.lens = float(opt("--렌즈", "40"))
for nm_, loc, en, rot_ in (("키", (-1.6, -2.0, 2.6), 130, None), ("채움", (2.2, -1.2, 1.4), 35, None), ("뒤", (0.6, 2.2, 2.4), 110, None)):
    ld = bpy.data.lights.new(nm_, "AREA"); ld.energy = en; ld.size = 1.5; lo = link(bpy.data.objects.new(nm_, ld)); lo.location = loc
    lo.rotation_euler = (V((0, -0.2, 0.5)) - V(loc)).to_track_quat("-Z", "Y").to_euler()
sc.world = sc.world or bpy.data.worlds.new("w"); sc.world.use_nodes = True; sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.52, 0.5, 1); sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.08
sc.view_settings.view_transform = opt("--색변환", "Standard"); sc.view_settings.look = "None"; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "32")); sc.cycles.use_denoising = True
RS = int(opt("--크기", "640")); sc.render.resolution_x = RS; sc.render.resolution_y = int(RS * 9 / 16); sc.render.film_transparent = False
LOOK = V((0.05, -0.30, 0.42))
VIEWS = {"앞": V((0.15, -2.6, 1.15)), "왼옆": V((2.4, -1.4, 1.1)), "오른옆": V((-2.3, -1.5, 1.1)), "위": V((0.1, -1.4, 2.6)), "비스듬": V((-1.3, -2.2, 1.3))}
for vn in opt("--방향", "앞,왼옆,오른옆").split(","):
    cam.location = VIEWS[vn]; cam.rotation_euler = (LOOK - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(outdir, f"{name}_{vn}.png"); bpy.ops.render.render(write_still=True); print("그림", sc.render.filepath)
if opt("--저장"): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--저장")))
