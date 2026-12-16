# -*- coding: utf-8 -*-
"""다리 여섯 개 중장비 탐사 로봇(오리지널) — 블렌더 코드로 부품을 지어 .blend·.glb + 4방향 확인 그림
(사용자 2026-12-16 '사람 모양 로봇부터 만들고 나머지도 하나씩' — 시트 실사3D/옷그림/로봇1/로봇6족.png 의 04번)
  각진 장갑 몸통 + 앞 카메라 묶음 + 앞 집게 두 개 + 뒤 윈치(줄 감는 통) + 거미처럼 꺾인 다리 6개
  다리마다 뼈 3개(밑동·허벅지·정강이), 집게 뼈 → 걷기·집기 동작. 키 약 0.9m, 길이 약 1.5m
실행: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/로봇6족_만들기.py -- <결과폴더>
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector as V, Matrix

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "output/로봇6족")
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

# ---------- 몸통 (x 옆, y 앞(-), z 위) ----------
BONE_OF = {}
H0 = 0.62
def hexprism(name, w, l, h, loc, m, taper=0.7):
    bm = bmesh.new()
    pts = [(-w/2, -l/2), (w/2, -l/2), (w/2, l/2), (-w/2, l/2)]
    vs = []
    for z, s in ((-h/2, 0.85), (-h/6, 1.0), (h/6, 1.0), (h/2, taper)):
        vs.append([bm.verts.new((x * s, y * (s if z > 0 else 1.0), z)) for x, y in pts])
    for a, b in zip(vs, vs[1:]):
        for i in range(4): bm.faces.new((a[i], a[(i+1)%4], b[(i+1)%4], b[i]))
    bm.faces.new(vs[0][::-1]); bm.faces.new(vs[-1])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.location = loc
    md = o.modifiers.new("깎기", "BEVEL"); md.width = 0.02; md.segments = 2; md.limit_method = "ANGLE"
    o.data.materials.append(m); PARTS.append(o); return o
hexprism("장갑", 0.62, 0.95, 0.34, (0, 0.05, H0), WHITE)
hexprism("장갑위", 0.40, 0.60, 0.10, (0, 0.10, H0 + 0.21), WHITE, 0.8)
box("장갑띠", (0.64, 0.97, 0.03), (0, 0.05, H0 - 0.01), GREY, 0.01)
box("배", (0.44, 0.70, 0.10), (0, 0.05, H0 - 0.20), DARK, 0.02)
for i in range(4): box(f"위홈{i}", (0.30, 0.008, 0.006), (0, -0.08 + i * 0.07, H0 + 0.262), DARK, 0.002)
for sx in (1, -1): box(f"손잡이{sx}", (0.02, 0.18, 0.02), (sx * 0.12, 0.35, H0 + 0.30), GREY, 0.005)
box("손잡이가로", (0.26, 0.02, 0.02), (0, 0.44, H0 + 0.30), GREY, 0.005)
# 앞 카메라 묶음
box("얼굴판", (0.30, 0.06, 0.16), (0, -0.46, H0 - 0.04), GREY, 0.02)
cyl("카메라큰", 0.045, 0.04, (0, -0.495, H0 - 0.03), LENS, rot=(math.pi / 2, 0, 0))
cyl("카메라테", 0.055, 0.03, (0, -0.49, H0 - 0.03), DARK, rot=(math.pi / 2, 0, 0))
for i, (dx, dz) in enumerate(((0.09, 0.03), (0.09, -0.03), (-0.09, 0.0))):
    cyl(f"작은눈{i}", 0.018, 0.03, (dx, -0.495, H0 - 0.03 + dz), LENS, rot=(math.pi / 2, 0, 0))
cyl("빛L", 0.006, 0.01, (0.12, -0.50, H0 + 0.02), GLOW, rot=(math.pi / 2, 0, 0)); cyl("빛R", 0.006, 0.01, (-0.12, -0.50, H0 + 0.02), GLOW, rot=(math.pi / 2, 0, 0))
# 뒤 윈치
box("윈치틀", (0.34, 0.16, 0.20), (0, 0.60, H0 + 0.08), GREY, 0.02)
cyl("윈치통", 0.07, 0.26, (0, 0.62, H0 + 0.08), DARK)
cyl("윈치줄", 0.075, 0.22, (0, 0.62, H0 + 0.08), mat("구리줄", (0.45, 0.28, 0.15), 0.9, 0.35), verts=48)
arm = bpy.data.armatures.new("뼈대"); rig = bpy.data.objects.new("로봇6족_뼈대", arm); bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
eb = arm.edit_bones; root = eb.new("몸통"); root.head = (0, 0.15, H0); root.tail = (0, -0.15, H0)
LEGS = {}; CLAWS = {}
for side, sx in (("L", 1), ("R", -1)):
    for k, yy in enumerate((-0.30, 0.05, 0.38)):
        nm = f"{side}{k}"; spread = (-0.35, 0.0, 0.35)[k]
        dirv = V((sx * math.cos(spread), math.sin(spread), 0))
        a = V((sx * 0.31, yy, H0 - 0.06)); b = a + dirv * 0.12 + V((0, 0, 0.02))
        c = b + dirv * 0.30 + V((0, 0, 0.16)); d = c + dirv * 0.22 + V((0, 0, -0.0)); d.z = 0.03
        b1 = eb.new(nm + "_밑동"); b1.head = a; b1.tail = b; b1.parent = root
        b2 = eb.new(nm + "_허벅지"); b2.head = b; b2.tail = c; b2.parent = b1; b2.use_connect = True
        b3 = eb.new(nm + "_정강이"); b3.head = c; b3.tail = d; b3.parent = b2; b3.use_connect = True
        LEGS[nm] = (a, b, c, d)
    a = V((sx * 0.08, -0.48, H0 - 0.14)); b = a + V((sx * 0.04, -0.14, -0.05)); c = b + V((-sx * 0.05, -0.07, -0.02))
    b1 = eb.new("집게" + side); b1.head = a; b1.tail = b; b1.parent = root
    b2 = eb.new("집게끝" + side); b2.head = b; b2.tail = c; b2.parent = b1; b2.use_connect = True
    CLAWS[side] = (a, b, c)
bpy.ops.object.mode_set(mode="OBJECT")
def seg(name, a, b, w, d, m, bevel=0.01):
    mid = (a + b) / 2; ln = (b - a).length; rot = (b - a).normalized().to_track_quat("Z", "Y").to_euler()
    return box(name, (w, d, ln), mid, m, bevel, rot)
for nm, (a, b, c, d) in LEGS.items():
    o = cyl(nm + "_밑동관절", 0.055, 0.08, a, DARK, rot=(0, 0, 0)); BONE_OF[o.name] = nm + "_밑동"
    o = seg(nm + "_밑동", a, b, 0.08, 0.08, GREY, 0.015); BONE_OF[o.name] = nm + "_밑동"
    o = cyl(nm + "_허벅지관절", 0.045, 0.09, b, DARK, rot=(math.pi / 2, 0, 0)); BONE_OF[o.name] = nm + "_허벅지"
    o = seg(nm + "_허벅지", b, c, 0.075, 0.10, WHITE, 0.02); BONE_OF[o.name] = nm + "_허벅지"
    o = seg(nm + "_허벅지판", b.lerp(c, 0.25), b.lerp(c, 0.75), 0.085, 0.06, GREY, 0.006); BONE_OF[o.name] = nm + "_허벅지"
    o = cyl(nm + "_무릎", 0.042, 0.10, c, DARK, rot=(math.pi / 2, 0, 0)); BONE_OF[o.name] = nm + "_정강이"
    o = seg(nm + "_정강이", c, d + V((0, 0, 0.05)), 0.06, 0.075, WHITE, 0.015); BONE_OF[o.name] = nm + "_정강이"
    o = seg(nm + "_정강이띠", c.lerp(d, 0.5), c.lerp(d, 0.62), 0.07, 0.085, DARK, 0.004); BONE_OF[o.name] = nm + "_정강이"
    o = box(nm + "_발", (0.09, 0.09, 0.04), d + V((0, 0, -0.005)), DARK, 0.015); BONE_OF[o.name] = nm + "_정강이"
for side, (a, b, c) in CLAWS.items():
    o = seg("집게팔" + side, a, b, 0.05, 0.05, GREY, 0.012); BONE_OF[o.name] = "집게" + side
    o = cyl("집게관절" + side, 0.03, 0.06, b, DARK); BONE_OF[o.name] = "집게끝" + side
    o = seg("집게끝" + side, b, c, 0.035, 0.05, DARK, 0.01); BONE_OF[o.name] = "집게끝" + side
    for t in range(3): 
        p = b.lerp(c, 0.3 + t * 0.25); o = box(f"집게이{side}{t}", (0.02, 0.012, 0.025), p + V((-0.02 if side == "L" else 0.02, 0, 0)), GREY, 0.003); BONE_OF[o.name] = "집게끝" + side
for o in PARTS:
    smooth(o); o.parent = rig
    bn = BONE_OF.get(o.name, "몸통")
    vg = o.vertex_groups.new(name=bn); vg.add(range(len(o.data.vertices)), 1.0, "REPLACE")
    md = o.modifiers.new("뼈대", "ARMATURE"); md.object = rig

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "로봇6족.blend"))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "로봇6족.glb"), export_apply=True)

# ---------- 확인 그림 4방향 ----------
sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 640, 480; sc.render.film_transparent = False
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.56, 0.58, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(50), math.radians(10), math.radians(30))); bpy.context.object.data.energy = 3.5
bpy.ops.object.light_add(type="AREA", location=(1.5, -2, 2)); bpy.context.object.data.energy = 300; bpy.context.object.data.size = 3
bpy.ops.mesh.primitive_plane_add(size=6); fl = bpy.context.object; fl.data.materials.append(mat("바닥", (0.45, 0.45, 0.46), 0, 0.8))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
tgt = V((0, 0, 0.45))
for i, (az, el) in enumerate(((0, 8), (90, 8), (35, 22), (180, 8))):
    a, e = math.radians(az), math.radians(el); d = 3.6
    cam.location = tgt + V((math.sin(a) * math.cos(e) * d, -math.cos(a) * math.cos(e) * d, math.sin(e) * d))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, f"확인_{i}.png"); bpy.ops.render.render(write_still=True)
print("끝", OUT)
