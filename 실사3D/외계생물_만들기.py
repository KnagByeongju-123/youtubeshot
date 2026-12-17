# -*- coding: utf-8 -*-
"""오리지널 외계 생물 '잿빛 갈퀴' 3D — 블렌더 코드로 만듦 (사용자 2026-12-17 '3D로 만들어줘', 설계 = 실사3D/옷그림/외계생물/설계.md)
그림 AI 시트(output/외계생물/시트1.png)는 얼굴·피부 느낌만 참고하고, 그림이 빠뜨린 팔 4개·눈 6개·뒤로 꺾인 다리는 여기서 직접 넣음.
  · 몸: 뼈대 선(점+반지름) → Skin 모디파이어 + 매끈하게(Subdivision) → 마르고 길쭉한 몸, 구부정한 자세
  · 팔 4개: 위 = 사마귀처럼 접힌 팔 + 톱니 낫, 아래 = 손가락 3개 + 갈고리 발톱
  · 다리: 짐승 다리(발끝으로 섬, 무릎이 뒤로 꺾여 보임), 발가락 3개 + 갈고리 발톱
  · 머리: 둥글넓적한 뼈 가면, 이마에 빨간 눈 6개 동그랗게, 얼굴 가운데 세로로 찢어진 입 + 바늘 이빨
  · 겉: 잿빛 도자기 판 + 틈으로 검붉은 살·희미한 붉은 빛(보로노이 금), 등뼈 따라 가시 깃
  · 뼈대(리깅): Skin 이 만든 뼈 + 머리·눈·낫·가시는 가까운 뼈에 붙임 → 움직일 수 있음
실행: .bpy_venv/bin/python -I 실사3D/외계생물_만들기.py -- <결과폴더>  (→ 외계생물_잿빛갈퀴.blend·.glb, 시트.png, 얼굴.png)
앞 = -Y, 위 = +Z, 1 단위 = 1m. GLB 는 모양·뼈만(금 무늬는 블렌더 재질이라 .blend 에서 씀)"""
import bpy, bmesh, sys, os, math
from mathutils import Vector as V, Matrix

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "output/외계생물")
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------------- 재질 ----------------
def skin_mat():
    m = bpy.data.materials.new("도자기피부"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord"); ns = N.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 6; ns.inputs["Detail"].default_value = 4
    mix = N.new("ShaderNodeVectorMath"); mix.operation = "MULTIPLY_ADD"; mix.inputs[1].default_value = (0.06, 0.06, 0.06)
    L.new(ns.outputs["Color"], mix.inputs[0]); L.new(tc.outputs["Object"], mix.inputs[2])
    vo = N.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 11
    L.new(mix.outputs[0], vo.inputs["Vector"])
    ramp = N.new("ShaderNodeValToRGB"); e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.07, 0.0, 0.0, 1); e[1].position = 0.06; e[1].color = (0.26, 0.25, 0.235, 1)
    L.new(vo.outputs["Distance"], ramp.inputs["Fac"])
    # 판 얼룩(약간 누렇고 푸른 회색 섞임)
    ns2 = N.new("ShaderNodeTexNoise"); ns2.inputs["Scale"].default_value = 3
    mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 0.35
    L.new(ramp.outputs["Color"], mul.inputs[6]); L.new(ns2.outputs["Color"], mul.inputs[7])
    L.new(mul.outputs[2], b.inputs["Base Color"])
    # 틈에서 붉은 빛
    inv = N.new("ShaderNodeMath"); inv.operation = "LESS_THAN"; inv.inputs[1].default_value = 0.022
    L.new(vo.outputs["Distance"], inv.inputs[0])
    b.inputs["Emission Color"].default_value = (1.0, 0.08, 0.03, 1)
    em = N.new("ShaderNodeMath"); em.operation = "MULTIPLY"; em.inputs[1].default_value = 0.9
    L.new(inv.outputs[0], em.inputs[0]); L.new(em.outputs[0], b.inputs["Emission Strength"])
    # 틈이 움푹 패게
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.9; bump.inputs["Distance"].default_value = 0.004
    L.new(vo.outputs["Distance"], bump.inputs["Height"]); L.new(bump.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.42
    try: b.inputs["Coat Weight"].default_value = 0.25
    except Exception: pass
    return m
def mat(name, col, rough=0.4, emit=None, es=0, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = es
    return m
M_SKIN = skin_mat()
M_BONE = mat("뼈", (0.62, 0.58, 0.48), 0.3)
M_HORN = mat("갈퀴", (0.22, 0.2, 0.19), 0.25)
M_EYE = mat("눈빛", (0.5, 0.0, 0.0), 0.1, (1, 0.02, 0.0), 4)
M_PUPIL = mat("눈동자", (0.0, 0.0, 0.0), 0.1)
M_MOUTH = mat("입속", (0.03, 0.0, 0.0), 0.5, (0.5, 0.0, 0.0), 0.25)

ROOT = bpy.data.objects.new("외계생물_잿빛갈퀴", None); sc.collection.objects.link(ROOT)
PARTS = []      # 뼈에 붙일 부품들
def add_obj(name, me, m):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.data.materials.append(m); PARTS.append(o); return o

# ---------------- 몸 뼈대 선 ----------------
P = {}; R = {}; E = []
def pt(n, xyz, r):
    P[n] = V(xyz); R[n] = r if isinstance(r, tuple) else (r, r)
def ed(*names):
    for a, b in zip(names, names[1:]): E.append((a, b))
# 몸통(구부정하게 앞으로 숙임)
pt("골반", (0, 0.06, 1.22), (0.1, 0.095)); pt("허리", (0, 0.04, 1.5), (0.075, 0.07)); pt("명치", (0, -0.06, 1.72), (0.15, 0.11))
pt("가슴", (0, -0.2, 1.95), (0.19, 0.12)); pt("어깨", (0, -0.34, 2.12), (0.17, 0.1)); pt("목", (0, -0.5, 2.24), 0.055); pt("목끝", (0, -0.6, 2.28), 0.05)
ed("골반", "허리", "명치", "가슴", "어깨", "목", "목끝")
for s, k in ((1, "L"), (-1, "R")):
    # 다리: 엉덩이 → 무릎(앞) → 발꿈치(뒤로 높이) → 발볼 → 발가락 3
    pt("엉" + k, (s * 0.13, 0.06, 1.18), 0.07); pt("무릎" + k, (s * 0.19, -0.24, 0.8), 0.05)
    pt("발목" + k, (s * 0.2, 0.16, 0.42), 0.04); pt("발볼" + k, (s * 0.2, -0.04, 0.06), 0.035)
    ed("골반", "엉" + k, "무릎" + k, "발목" + k, "발볼" + k)
    for i, a in enumerate((-28, 0, 28)):
        r = math.radians(a); d = V((s * math.sin(r) * 0.6, -math.cos(r), -0.15)).normalized()
        pt(f"발가락{k}{i}", P["발볼" + k] + d * 0.13, 0.018); ed("발볼" + k, f"발가락{k}{i}")
    # 위 팔(사마귀 낫): 어깨 → 팔꿈치(아래·앞) → 손목(위·앞으로 접힘)
    pt("윗어깨" + k, (s * 0.24, -0.36, 2.08), 0.06); pt("낫꿈치" + k, (s * 0.37, -0.52, 1.7), 0.04); pt("낫손목" + k, (s * 0.35, -0.82, 1.98), 0.035)
    ed("어깨", "윗어깨" + k, "낫꿈치" + k, "낫손목" + k)
    # 아래 팔(손): 가슴 옆 → 팔꿈치 → 손목 → 손가락 3
    pt("아랫어깨" + k, (s * 0.2, -0.2, 1.86), 0.05); pt("팔꿈치" + k, (s * 0.36, -0.12, 1.4), 0.035); pt("손목" + k, (s * 0.38, -0.3, 0.98), 0.028)
    ed("가슴", "아랫어깨" + k, "팔꿈치" + k, "손목" + k)
    for i, a in enumerate((-22, 0, 22)):
        r = math.radians(a); d = V((s * math.sin(r) * 0.5, -0.35, -1)).normalized()
        pt(f"손가락{k}{i}", P["손목" + k] + d * 0.2, 0.013); ed("손목" + k, f"손가락{k}{i}")

bm = bmesh.new(); vid = {}
for n, p in P.items(): vid[n] = bm.verts.new(p)
for a, b in E: bm.edges.new((vid[a], vid[b]))
me = bpy.data.meshes.new("몸"); bm.to_mesh(me); bm.free()
body = bpy.data.objects.new("잿빛갈퀴_몸", me); sc.collection.objects.link(body); body.data.materials.append(M_SKIN)
sk = body.modifiers.new("Skin", "SKIN"); sk.use_smooth_shade = True
names = list(P.keys())
for i, n in enumerate(names):
    d = me.skin_vertices[0].data[i]; d.radius = R[n]; d.use_root = (n == "골반")
sub = body.modifiers.new("매끈", "SUBSURF"); sub.levels = 2; sub.render_levels = 2

def tube(name, pts, r, m):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 2
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, q in enumerate(pts): sp.points[i].co = (*q, 1)
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); cu.materials.append(m); PARTS.append(o); return o
# ---------------- 머리 ----------------
H = V((0, -0.68, 2.33))
bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=1, location=H)
head = bpy.context.object; head.name = "잿빛갈퀴_머리"; head.scale = (0.165, 0.14, 0.195)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
for v in head.data.vertices:           # 얼굴 앞을 납작하게(가면), 정수리 뒤를 살짝 높게
    if v.co.y < -0.06: v.co.y = -0.06 + (v.co.y + 0.06) * 0.45
    if v.co.z > 0.05 and v.co.y > 0: v.co.z *= 1.08
    if v.co.z < 0: f = 1 + v.co.z / 0.195 * 0.45; v.co.x *= f; v.co.z *= 1.25
bpy.ops.object.shade_smooth(); head.data.materials.append(M_SKIN); PARTS.append(head)
def face_y(x, dz):
    """머리 겉면(얼굴 앞) y — 타원체를 납작하게 한 것과 같은 식"""
    if dz < 0: x = x / max(1 + dz / 1.25 / 0.195 * 0.45, 0.3); dz = dz / 1.25
    q = 1 - (x / 0.165) ** 2 - (dz / 0.195) ** 2
    y = -0.14 * math.sqrt(max(q, 0.0))
    if y < -0.06: y = -0.06 + (y + 0.06) * 0.45
    return H.y + y
FACE_Y = face_y(0, 0)
def fix(o):
    bpy.context.view_layer.objects.active = o
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
# 눈썹 뼈 능선
for s in (1, -1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1, location=(s * 0.055, face_y(s * 0.055, 0.14) + 0.012, H.z + 0.14))
    o = bpy.context.object; o.scale = (0.065, 0.022, 0.02); o.rotation_euler = (0, -s * 0.45, 0); o.name = f"눈썹뼈{s}"; fix(o)
    bpy.ops.object.shade_smooth(); o.data.materials.append(M_SKIN); PARTS.append(o)
# 눈 6개(이마에 동그랗게)
EC = V((0, 0, H.z + 0.085))
for i in range(6):
    a = 2 * math.pi * i / 6 + math.pi / 6
    p = EC + V((math.cos(a) * 0.045, 0, math.sin(a) * 0.04)); p.y = face_y(p.x, p.z - H.z) - 0.002
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.013, location=p)
    o = bpy.context.object; o.name = f"눈{i}"; bpy.ops.object.shade_smooth(); o.data.materials.append(M_EYE); PARTS.append(o)
    bpy.ops.mesh.primitive_cube_add(size=1, location=p + V((0, -0.0125, 0)))
    o = bpy.context.object; o.scale = (0.003, 0.002, 0.018); o.name = f"눈동자{i}"; fix(o); o.data.materials.append(M_PUPIL); PARTS.append(o)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.016, minor_radius=0.004, location=p + V((0, 0.004, 0)), rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object; o.name = f"눈테{i}"; o.data.materials.append(M_BONE); PARTS.append(o)
# 세로로 찢어진 입 + 바늘 이빨
MZ0, MZ1 = H.z - 0.15, H.z + 0.02
FACE_Y = face_y(0, -0.06)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, FACE_Y + 0.004, (MZ0 + MZ1) / 2))
o = bpy.context.object; o.scale = (0.022, 0.03, MZ1 - MZ0); o.name = "입속"; fix(o); o.data.materials.append(M_MOUTH); PARTS.append(o)
for s in (1, -1):
    tube(f"입술{s}", [V((s * (0.016 + 0.004 * ((j % 2) * 2 - 1) * (j not in (0, 12))), FACE_Y - 0.003, MZ0 + j * (MZ1 - MZ0) / 12)) for j in range(13)], 0.007, M_SKIN)
    for j in range(13):
        z = MZ0 + 0.01 + j * (MZ1 - MZ0 - 0.02) / 12
        bpy.ops.mesh.primitive_cone_add(radius1=0.0035, radius2=0, depth=0.04 if j % 2 else 0.028, vertices=6,
                                        location=(s * 0.004, FACE_Y - 0.008, z), rotation=(0, -s * math.pi / 2, 0))
        o = bpy.context.object; o.name = f"이빨{s}_{j}"; o.data.materials.append(M_BONE); PARTS.append(o)

# ---------------- 갈퀴(발톱)·낫·가시 ----------------
def claw(name, base, dirv, length, r, bend=0.5):
    """끝이 아래로 휘는 갈고리: 짧은 원뿔 3마디"""
    d = V(dirv).normalized(); down = V((0, 0, -1)); p = V(base); rr = r
    for k in range(3):
        dk = (d + down * bend * k / 2).normalized(); L = length / 3
        bpy.ops.mesh.primitive_cone_add(radius1=rr, radius2=rr * 0.6 if k < 2 else 0, depth=L, vertices=8, location=p + dk * L / 2)
        o = bpy.context.object; o.rotation_euler = dk.to_track_quat("Z", "Y").to_euler(); o.name = f"{name}{k}"
        o.data.materials.append(M_HORN); PARTS.append(o); p = p + dk * L * 0.95; rr *= 0.6
for k in "LR":
    for i in range(3):
        b = P[f"발가락{k}{i}"]; d = b - P["발볼" + k]; claw(f"발톱{k}{i}", b, (d.x, d.y, 0), 0.08, 0.012, 1.4)
        b = P[f"손가락{k}{i}"]; d = b - P["손목" + k]; claw(f"손톱{k}{i}", b, d, 0.07, 0.008, 0.8)
    pt_ = P["발목" + k]; claw(f"며느리발톱{k}", pt_ + V((0, 0.03, 0)), (0, 1, -0.3), 0.07, 0.012, 0.6)   # 발꿈치 뒤 가시

def scythe(name, wrist, s):
    """손목에서 아래로 휘어 몸 쪽으로 돌아오는 톱니 낫(사마귀 앞발처럼 접힘)"""
    bm = bmesh.new(); outer = []; inner = []; n = 18
    for i in range(n + 1):
        t = i / n; a = math.radians(-10 + 150 * t)               # 앞→아래→뒤로 반원보다 조금 덜
        c = V((0, -math.sin(a) * 0.16, -math.sin(a * 0.5) * 0.5))
        w = 0.07 * (1 - t) + 0.004
        nrm = V((0, math.cos(a), -0.4)).normalized()
        outer.append(c - nrm * w * 0.3); inner.append(c + nrm * w * 0.7)
    vs = []
    for i in range(n + 1):
        th = 0.012 * (1 - i / n) + 0.002
        for side in (1, -1):
            for q in (outer[i], inner[i]): vs.append(bm.verts.new(q + V((side * th, 0, 0))))
    for i in range(n):
        a0 = i * 4; a1 = (i + 1) * 4    # [o+, i+, o-, i-]
        for f in ((a0, a1, a1 + 1, a0 + 1), (a0 + 2, a0 + 3, a1 + 3, a1 + 2), (a0, a0 + 2, a1 + 2, a1), (a0 + 1, a1 + 1, a1 + 3, a0 + 3)):
            bm.faces.new([vs[j] for j in f])
    bm.faces.new([vs[j] for j in (0, 1, 3, 2)])
    me_ = bpy.data.meshes.new(name); bm.to_mesh(me_); bm.free()
    o = add_obj(name, me_, M_HORN); o.location = wrist
    # 안쪽 날 톱니
    for i in range(2, n - 1, 2):
        q = inner[i]; nx = (inner[i] - outer[i]).normalized()
        bpy.ops.mesh.primitive_cone_add(radius1=0.008, radius2=0, depth=0.035, vertices=4, location=wrist + q + nx * 0.012)
        t = bpy.context.object; t.rotation_euler = nx.to_track_quat("Z", "Y").to_euler(); t.name = f"{name}톱니{i}"
        t.data.materials.append(M_HORN); PARTS.append(t)
    return o
for k in "LR": scythe("낫" + k, P["낫손목" + k], 1 if k == "L" else -1)

# 드러난 갈비뼈(가슴 앞쪽 능선)
pa, pb = P["명치"], P["어깨"]; t = (pb - pa).normalized(); back = t.cross(V((1, 0, 0))).normalized()
if back.y < 0: back = -back
for j in range(6):
    f = 0.08 + j * 0.15; c = pa.lerp(pb, f); rx = (R["명치"][0] * (1 - f) + R["어깨"][0] * f) * 1.08; ry = (R["명치"][1] * (1 - f) + R["어깨"][1] * f) * 1.12
    for sd in (1, -1):
        pts = []
        for k in range(10):
            th = math.radians(12 + k * 11); pts.append(c + V((sd * math.sin(th) * rx, 0, 0)) - back * math.cos(th) * ry - t * 0.03 * k / 9)
        tube(f"갈비{j}{sd}", pts, 0.011, M_SKIN)
# 등뼈 가시 깃: 허리~목까지, 몸 등 쪽 바깥으로 비스듬히 뒤·위
chain = ["허리", "명치", "가슴", "어깨", "목"]
q = 0
for a, b in zip(chain, chain[1:]):
    pa, pb = P[a], P[b]; t = (pb - pa).normalized(); back = t.cross(V((1, 0, 0))).normalized()
    if back.y < 0: back = -back
    for j in range(5):
        f = j / 5; p = pa.lerp(pb, f); r = R[a][1] * (1 - f) + R[b][1] * f
        for side in (-1, 0, 1):
            if side and j % 2: continue
            L = 0.16 + 0.22 * math.sin(math.pi * (q + 2) / 24) * (0.6 if side else 1)
            d = (back * 1.0 + t * -0.55 + V((side * 0.35, 0, 0))).normalized()
            base = p + back * r * 0.85 + V((side * 0.04, 0, 0))
            bpy.ops.mesh.primitive_cone_add(radius1=0.007, radius2=0, depth=L, vertices=6, location=base + d * L / 2)
            o = bpy.context.object; o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); o.name = f"가시{q}_{side}"
            o.data.materials.append(M_HORN); PARTS.append(o)
        q += 1

# ---------------- 뼈대 만들기(움직일 수 있게) ----------------
for o in bpy.context.selected_objects: o.select_set(False)
bpy.context.view_layer.objects.active = body; body.select_set(True)
bpy.ops.object.skin_armature_create(modifier="Skin")
arm = [o for o in sc.objects if o.type == "ARMATURE"][0]; arm.name = "잿빛갈퀴_뼈대"
# Skin → Armature → 매끈 순서로
mods = body.modifiers
for i, m in enumerate(list(mods)):
    pass
order = ["Skin"] + [m.name for m in mods if m.type == "ARMATURE"] + ["매끈"]
for idx, nm in enumerate(order):
    bpy.ops.object.modifier_move_to_index(modifier=nm, index=idx)
# 뼈 이름을 위치로 알아보기 쉽게
bpy.context.view_layer.objects.active = arm
bones = arm.data.bones
def nearest_bone(p):
    best = None; bd = 1e9
    for bn in bones:
        h = arm.matrix_world @ bn.head_local; t = arm.matrix_world @ bn.tail_local
        seg = t - h; u = max(0, min(1, (p - h).dot(seg) / max(seg.length_squared, 1e-9))); d = (h + seg * u - p).length
        if d < bd: bd = d; best = bn.name
    return best
# 머리에 붙는 것들은 모두 목 끝 뼈로
neck_bone = nearest_bone(P["목끝"] + V((0, -0.01, 0.01)))
for o in PARTS:
    nm = o.name
    if nm.startswith(("잿빛갈퀴_머리", "광대", "눈", "입", "이빨")): bname = neck_bone
    elif nm.startswith("낫"): bname = nearest_bone(P["낫손목" + nm[1]])
    else: bname = nearest_bone(o.matrix_world.translation)
    bpy.context.view_layer.update(); mw = o.matrix_world.copy()
    pb = arm.pose.bones[bname]
    pm = arm.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))
    o.parent = arm; o.parent_type = "BONE"; o.parent_bone = bname
    o.matrix_parent_inverse = pm.inverted(); o.matrix_basis = mw
body.parent = arm; body.matrix_parent_inverse = arm.matrix_world.inverted()
arm.parent = ROOT
print("뼈", len(bones), "부품", len(PARTS))

name = "외계생물_잿빛갈퀴"
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, name + ".blend"))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + ".glb"), export_apply=True)

# ---------------- 시트 그림(앞·옆·옆·뒤) + 얼굴 ----------------
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in eng else "BLENDER_EEVEE"
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.05, 0.06, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
bpy.ops.object.light_add(type="AREA", location=(-2.5, -3, 4)); l = bpy.context.object; l.data.energy = 420; l.data.size = 3
l.rotation_euler = (V((0, 0, 1.5)) - l.location).to_track_quat("-Z", "Y").to_euler()
bpy.ops.object.light_add(type="AREA", location=(3, 2.5, 3.5)); l = bpy.context.object; l.data.energy = 260; l.data.size = 2
l.rotation_euler = (V((0, 0, 1.6)) - l.location).to_track_quat("-Z", "Y").to_euler(); l.data.color = (1, 0.35, 0.3)
bpy.ops.object.light_add(type="AREA", location=(0, 3, 2.5)); l = bpy.context.object; l.data.energy = 300; l.data.size = 2; l.data.color = (1, 0.15, 0.1)
l.rotation_euler = (V((0, 0, 1.8)) - l.location).to_track_quat("-Z", "Y").to_euler()
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0)); fl = bpy.context.object; fl.data.materials.append(mat("바닥", (0.05, 0.05, 0.055), 0.7))
try: sc.eevee.use_gtao = True
except Exception: pass
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y = 480, 864
cam.data.lens = 50
C = V((0, -0.2, 1.3))
shots = []
for i, az in enumerate((0, 90, -90, 180)):       # 앞·오른옆·왼옆·뒤
    a = math.radians(az); cam.location = C + V((math.sin(a), -math.cos(a), 0.05)) * 6.2
    cam.rotation_euler = (C - cam.location).to_track_quat("-Z", "Y").to_euler()
    f = os.path.join(OUT, f"_시트{i}.png"); sc.render.filepath = f; bpy.ops.render.render(write_still=True); shots.append(f)
sc.render.resolution_x, sc.render.resolution_y = 960, 540; cam.data.lens = 85
for nm, az, el, d, tgt in (("얼굴", 25, 5, 1.6, H + V((0, 0, -0.03))), ("비스듬히", 35, 12, 5.0, V((0, -0.25, 1.4)))):
    a, e = math.radians(az), math.radians(el)
    cam.location = tgt + V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * d
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, f"{nm}.png"); bpy.ops.render.render(write_still=True)
import numpy as np
imgs = [bpy.data.images.load(f) for f in shots]
W, Hh = 480, 864; big = np.zeros((Hh, W * 4, 4), np.float32)
for i, im in enumerate(imgs):
    a = np.array(im.pixels[:], np.float32).reshape(Hh, W, 4); big[:, i * W:(i + 1) * W] = a
out = bpy.data.images.new("시트", W * 4, Hh, alpha=True); out.pixels = big.ravel(); out.filepath_raw = os.path.join(OUT, "시트.png"); out.file_format = "PNG"; out.save()
for f in shots: os.remove(f)
print("완료", OUT)
