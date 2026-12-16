# -*- coding: utf-8 -*-
"""4족 보행 탐사 로봇(오리지널) — 블렌더 코드로 부품을 지어 .blend·.glb + 4방향 확인 그림
(사용자 2026-12-16 '사람 모양 로봇부터 만들고 나머지도 하나씩' — 시트 실사3D/옷그림/로봇1/로봇4족.png 의 02번)
  몸통(모서리 깎은 상자) + 앞 카메라 머리 + 손잡이 + 등 위 원통 탱크 + 다리 4개(엉덩이 원판·허벅지·무릎 원판·정강이·발)
  다리마다 뼈 3개(엉덩이·무릎·발목) → 걷기 동작을 넣을 수 있음. 키 약 0.75m, 길이 약 1.0m
실행: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/로봇4족_만들기.py -- <결과폴더>
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector as V, Matrix

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "output/로봇4족")
os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)

def mat(name, col, metal=0.6, rough=0.35):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough
    return m
WHITE = mat("흰판", (0.80, 0.81, 0.83), 0.25, 0.35)
GREY = mat("회색", (0.35, 0.36, 0.38), 0.7, 0.35)
DARK = mat("검은관절", (0.06, 0.065, 0.07), 0.8, 0.4)
LENS = mat("렌즈", (0.02, 0.05, 0.08), 0.2, 0.05)
GLOW = bpy.data.materials.new("빛"); GLOW.use_nodes = True
_b = GLOW.node_tree.nodes["Principled BSDF"]; _b.inputs["Base Color"].default_value = (0.3, 0.85, 1, 1)
_b.inputs["Emission Color"].default_value = (0.3, 0.85, 1, 1); _b.inputs["Emission Strength"].default_value = 4.0

PARTS = []
def box(name, size, loc, m, bevel=0.012, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.scale = size; bpy.ops.object.transform_apply(scale=True)
    if bevel:
        md = o.modifiers.new("깎기", "BEVEL"); md.width = bevel; md.segments = 3; md.limit_method = "ANGLE"
    o.data.materials.append(m); PARTS.append(o); return o
def cyl(name, r, depth, loc, m, rot=(0, math.pi / 2, 0), verts=32, bevel=0.004):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts); o = bpy.context.object; o.name = name
    if bevel:
        md = o.modifiers.new("깎기", "BEVEL"); md.width = bevel; md.segments = 2; md.limit_method = "ANGLE"
    o.data.materials.append(m); PARTS.append(o); return o
def smooth(o):
    for p in o.data.polygons: p.use_smooth = True

# ---------- 몸통 (x = 옆, y = 앞(-)·뒤(+), z = 위) ----------
H0 = 0.52          # 몸통 가운데 높이
L, W, T = 0.78, 0.36, 0.20
body = box("몸통", (W, L, T), (0, 0, H0), WHITE, 0.03)
box("몸통_옆띠L", (0.01, L * 0.8, T * 0.45), (W / 2 + 0.004, 0, H0 - 0.01), GREY, 0.004)
box("몸통_옆띠R", (0.01, L * 0.8, T * 0.45), (-W / 2 - 0.004, 0, H0 - 0.01), GREY, 0.004)
box("배판", (W * 0.8, L * 0.85, 0.03), (0, 0, H0 - T / 2 - 0.012), DARK, 0.008)
for i, yy in enumerate((-0.18, -0.09, 0.0)):   # 옆 통풍구
    for sx in (1, -1): box(f"통풍구{i}{sx}", (0.006, 0.05, 0.012), (sx * (W / 2 + 0.01), yy - 0.05, H0 + 0.045), DARK, 0.002)
# 앞 카메라 머리
hd = box("머리", (W * 0.62, 0.12, T * 0.85), (0, -L / 2 - 0.05, H0 + 0.01), WHITE, 0.025)
box("머리테", (W * 0.66, 0.02, T * 0.9), (0, -L / 2 - 0.005, H0 + 0.01), GREY, 0.006)
cyl("렌즈큰", 0.038, 0.03, (0, -L / 2 - 0.115, H0 + 0.03), LENS, rot=(math.pi / 2, 0, 0))
cyl("렌즈테", 0.046, 0.02, (0, -L / 2 - 0.108, H0 + 0.03), DARK, rot=(math.pi / 2, 0, 0))
cyl("렌즈작은", 0.016, 0.02, (0, -L / 2 - 0.112, H0 - 0.035), LENS, rot=(math.pi / 2, 0, 0))
cyl("빛점L", 0.007, 0.01, (0.06, -L / 2 - 0.112, H0 + 0.05), GLOW, rot=(math.pi / 2, 0, 0))
cyl("빛점R", 0.007, 0.01, (-0.06, -L / 2 - 0.112, H0 + 0.05), GLOW, rot=(math.pi / 2, 0, 0))
# 머리 위 손잡이(ㄷ자)
for sx in (1, -1): box(f"손잡이기둥{sx}", (0.02, 0.02, 0.07), (sx * 0.075, -L / 2 - 0.03, H0 + T / 2 + 0.04), GREY, 0.004)
box("손잡이", (0.17, 0.022, 0.02), (0, -L / 2 - 0.03, H0 + T / 2 + 0.075), GREY, 0.006)
# 등 위 탱크·덮개
cyl("탱크", 0.045, 0.34, (0, 0.06, H0 + T / 2 + 0.05), GREY, rot=(math.pi / 2, 0, 0))
for yy in (-0.07, 0.19): cyl(f"탱크띠{yy}", 0.05, 0.02, (0, yy, H0 + T / 2 + 0.05), DARK, rot=(math.pi / 2, 0, 0))
box("등판", (W * 0.7, L * 0.55, 0.03), (0, 0.04, H0 + T / 2 + 0.01), WHITE, 0.01)
cyl("관", 0.008, 0.25, (0.1, 0.02, H0 + T / 2 + 0.04), DARK, rot=(math.pi / 2, 0, 0))

# ---------- 다리 4개 ----------
arm = bpy.data.armatures.new("뼈대"); rig = bpy.data.objects.new("로봇4족_뼈대", arm); bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
eb = arm.edit_bones; root = eb.new("몸통"); root.head = (0, 0.1, H0); root.tail = (0, -0.1, H0)
LEGS = {}
UP, LO = 0.24, 0.26
for nm, sx, sy, back in (("앞L", 1, -1, False), ("앞R", -1, -1, False), ("뒤L", 1, 1, True), ("뒤R", -1, 1, True)):
    hip = V((sx * (W / 2 + 0.045), sy * (L / 2 - 0.09), H0 - 0.01))
    kd = 1 if back else -1                 # 무릎 굽는 쪽: 앞다리는 뒤로(-y 쪽으로 튀어나옴 X) — 시트처럼 앞다리 무릎은 뒤, 뒷다리 무릎은 앞
    knee = hip + V((0, -kd * 0.10, -UP * 0.92))
    foot = V((hip.x, hip.y + kd * 0.01, 0.035))
    b1 = eb.new(nm + "_엉덩이"); b1.head = hip; b1.tail = knee; b1.parent = root
    b2 = eb.new(nm + "_무릎"); b2.head = knee; b2.tail = foot; b2.parent = b1; b2.use_connect = True
    b3 = eb.new(nm + "_발"); b3.head = foot; b3.tail = foot + V((0, -0.06, 0)); b3.parent = b2
    LEGS[nm] = (hip, knee, foot, sx)
bpy.ops.object.mode_set(mode="OBJECT")

def seg(name, a, b, w, d, m, bevel=0.01):
    mid = (a + b) / 2; ln = (b - a).length; dirv = (b - a).normalized()
    rot = dirv.to_track_quat("Z", "Y").to_euler()
    o = box(name, (w, d, ln), mid, m, bevel, rot); return o
BONE_OF = {}
for nm, (hip, knee, foot, sx) in LEGS.items():
    o = cyl(nm + "_엉덩이원판", 0.07, 0.06, hip, GREY); BONE_OF[o.name] = nm + "_엉덩이"
    o = cyl(nm + "_엉덩이캡", 0.045, 0.075, hip, DARK); BONE_OF[o.name] = nm + "_엉덩이"
    o = seg(nm + "_허벅지", hip, knee, 0.055, 0.085, WHITE, 0.015); BONE_OF[o.name] = nm + "_엉덩이"
    o = seg(nm + "_허벅지속", hip.lerp(knee, 0.15), hip.lerp(knee, 0.85), 0.065, 0.04, DARK, 0.006); BONE_OF[o.name] = nm + "_엉덩이"
    o = cyl(nm + "_무릎원판", 0.045, 0.07, knee, GREY); BONE_OF[o.name] = nm + "_무릎"
    o = cyl(nm + "_무릎캡", 0.028, 0.08, knee, DARK); BONE_OF[o.name] = nm + "_무릎"
    o = seg(nm + "_정강이", knee, foot + V((0, 0, 0.03)), 0.042, 0.06, WHITE, 0.012); BONE_OF[o.name] = nm + "_무릎"
    o = seg(nm + "_정강이띠", knee.lerp(foot, 0.45), knee.lerp(foot, 0.6), 0.05, 0.068, DARK, 0.004); BONE_OF[o.name] = nm + "_무릎"
    o = cyl(nm + "_발목", 0.025, 0.06, foot + V((0, 0, 0.03)), DARK); BONE_OF[o.name] = nm + "_발"
    o = box(nm + "_발", (0.07, 0.10, 0.035), foot + V((0, -0.015, -0.015)), DARK, 0.012); BONE_OF[o.name] = nm + "_발"

# 부품 → 뼈에 붙임 (통째로 따라 움직임)
for o in PARTS:
    smooth(o)
    o.parent = rig
    bn = BONE_OF.get(o.name, "몸통")
    vg = o.vertex_groups.new(name=bn); vg.add(range(len(o.data.vertices)), 1.0, "REPLACE")
    md = o.modifiers.new("뼈대", "ARMATURE"); md.object = rig
for o in PARTS:   # 이름 붙임(부모 바꾼 뒤 위치 보정 없음: 뼈대가 원점이라 그대로)
    o.matrix_parent_inverse = rig.matrix_world.inverted()

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "로봇4족.blend"))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "로봇4족.glb"), export_apply=True)

# ---------- 확인 그림 4방향 ----------
sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 640, 480; sc.render.film_transparent = False
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.56, 0.58, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(50), math.radians(10), math.radians(30))); bpy.context.object.data.energy = 3.5
bpy.ops.object.light_add(type="AREA", location=(1.5, -2, 2)); bpy.context.object.data.energy = 300; bpy.context.object.data.size = 3
bpy.ops.mesh.primitive_plane_add(size=6); fl = bpy.context.object; fl.data.materials.append(mat("바닥", (0.45, 0.45, 0.46), 0, 0.8))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
tgt = V((0, 0, 0.38))
for i, (az, el) in enumerate(((0, 8), (90, 8), (35, 22), (180, 8))):
    a, e = math.radians(az), math.radians(el); d = 2.6
    cam.location = tgt + V((math.sin(a) * math.cos(e) * d, -math.cos(a) * math.cos(e) * d, math.sin(e) * d))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, f"확인_{i}.png"); bpy.ops.render.render(write_still=True)
print("끝", OUT)
