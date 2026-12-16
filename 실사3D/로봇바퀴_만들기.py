# -*- coding: utf-8 -*-
"""바퀴형 이동 서비스 로봇(오리지널) — 블렌더 코드로 부품을 지어 .blend·.glb + 4방향 확인 그림
(사용자 2026-12-16 '사람 모양 로봇부터 만들고 나머지도 하나씩' — 시트 실사3D/옷그림/로봇1/로봇바퀴.png 의 03번)
  바퀴 4개 달린 받침(비스듬한 덮개·통풍구) + 주름 허리 + 윗몸 상자 + 둥근 어깨·팔·집게 손 + 목 + 바이저 머리
  뼈: 허리·머리·어깨·팔꿈치·손목·집게 → 팔 움직임·고개 돌리기. 키 약 1.35m
실행: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/로봇바퀴_만들기.py -- <결과폴더>
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector as V, Matrix

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "output/로봇바퀴")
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

# ---------- 받침과 바퀴 (x 옆, y 앞(-), z 위) ----------
BONE_OF = {}
R = 0.17
box("받침", (0.50, 0.62, 0.20), (0, 0, 0.26), WHITE, 0.04)
box("받침덮개", (0.44, 0.34, 0.12), (0, 0.06, 0.40), WHITE, 0.04, rot=(math.radians(-12), 0, 0))
box("받침띠", (0.52, 0.64, 0.035), (0, 0, 0.17), DARK, 0.01)
for i in range(5): box(f"통풍{i}", (0.006, 0.10, 0.008), (0.252, 0.12, 0.30 - i * 0.018), DARK, 0.002)
for i in range(3): box(f"앞불{i}", (0.05, 0.008, 0.012), (-0.08 + i * 0.08, -0.315, 0.24), GREY, 0.003)
WHEELS = []
for sx in (1, -1):
    for sy in (1, -1):
        c = V((sx * 0.30, sy * 0.21, R))
        t = cyl(f"바퀴{sx}{sy}", R, 0.13, c, DARK, verts=48, bevel=0.02)
        for k in range(24):   # 타이어 홈(가로 줄)
            a = k / 24 * 2 * math.pi
            box(f"홈{sx}{sy}_{k}", (0.13, 0.025, 0.012), c + V((0, math.cos(a) * R, math.sin(a) * R)), DARK, 0.003, rot=(a, 0, 0))
        cyl(f"바퀴휠{sx}{sy}", R * 0.55, 0.135, c, GREY, verts=32)
        cyl(f"바퀴축{sx}{sy}", R * 0.2, 0.14, c, DARK)
        WHEELS.append((f"바퀴{sx}{sy}", c))
# ---------- 허리(주름) ----------
for i in range(6): cyl(f"주름{i}", 0.11 if i % 2 else 0.12, 0.035, (0, 0.03, 0.50 + i * 0.035), DARK if i % 2 else GREY, rot=(0, 0, 0))
# ---------- 윗몸 ----------
UP = ["윗몸", "윗몸앞판", "가슴판", "가슴불", "가슴줄0", "가슴줄1", "가슴줄2", "등짐"]
box("윗몸", (0.40, 0.30, 0.38), (0, 0.03, 0.90), WHITE, 0.05)
box("윗몸앞판", (0.30, 0.02, 0.16), (0, -0.125, 0.82), DARK, 0.02)
box("가슴판", (0.30, 0.02, 0.10), (0, -0.125, 0.99), WHITE, 0.02)
box("가슴불", (0.04, 0.01, 0.008), (0.08, -0.137, 1.01), GLOW, 0.002)
for i in range(3): box(f"가슴줄{i}", (0.006, 0.01, 0.05), (-0.11 + i * 0.012, -0.137, 1.0), GREY, 0.001)
box("등짐", (0.26, 0.10, 0.28), (0, 0.22, 0.92), WHITE, 0.03)
# ---------- 목·머리 ----------
HEAD = ["목", "목링", "머리", "바이저", "눈L", "눈R", "눈빛L", "눈빛R", "귀L", "귀R"]
cyl("목", 0.035, 0.08, (0, 0.03, 1.13), DARK, rot=(0, 0, 0))
cyl("목링", 0.05, 0.02, (0, 0.03, 1.10), GREY, rot=(0, 0, 0))
box("머리", (0.24, 0.18, 0.14), (0, 0.01, 1.24), WHITE, 0.05)
box("바이저", (0.20, 0.02, 0.07), (0, -0.075, 1.24), DARK, 0.02)
for sx, nm in ((1, "L"), (-1, "R")):
    cyl("눈" + nm, 0.024, 0.02, (sx * 0.05, -0.088, 1.24), LENS, rot=(math.pi / 2, 0, 0))
    cyl("눈빛" + nm, 0.012, 0.022, (sx * 0.05, -0.09, 1.24), GLOW, rot=(math.pi / 2, 0, 0))
    cyl("귀" + nm, 0.035, 0.03, (sx * 0.125, 0.01, 1.24), GREY)
# ---------- 팔 ----------
arm = bpy.data.armatures.new("뼈대"); rig = bpy.data.objects.new("로봇바퀴_뼈대", arm); bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
eb = arm.edit_bones
r0 = eb.new("받침"); r0.head = (0, 0.1, 0.25); r0.tail = (0, -0.1, 0.25)
wa = eb.new("허리"); wa.head = (0, 0.03, 0.50); wa.tail = (0, 0.03, 0.72); wa.parent = r0
ch = eb.new("윗몸"); ch.head = (0, 0.03, 0.72); ch.tail = (0, 0.03, 1.08); ch.parent = wa; ch.use_connect = True
hb_ = eb.new("머리"); hb_.head = (0, 0.03, 1.10); hb_.tail = (0, 0.03, 1.30); hb_.parent = ch
for nm, _c in WHEELS:
    b = eb.new(nm); b.head = _c; b.tail = _c + V((0.1 if _c.x > 0 else -0.1, 0, 0)); b.parent = r0
ARMS = {}
for sx, nm in ((1, "L"), (-1, "R")):
    sh = V((sx * 0.27, 0.03, 1.02)); el = sh + V((sx * 0.04, -0.02, -0.24)); wr = el + V((sx * 0.02, -0.16, -0.10)); tip = wr + V((sx * 0.01, -0.06, -0.05))
    b1 = eb.new(nm + "_어깨"); b1.head = sh; b1.tail = el; b1.parent = ch
    b2 = eb.new(nm + "_팔꿈치"); b2.head = el; b2.tail = wr; b2.parent = b1; b2.use_connect = True
    b3 = eb.new(nm + "_손"); b3.head = wr; b3.tail = tip; b3.parent = b2; b3.use_connect = True
    ARMS[nm] = (sh, el, wr, tip, sx)
bpy.ops.object.mode_set(mode="OBJECT")
def seg(name, a, b, w, d, m, bevel=0.01):
    mid = (a + b) / 2; ln = (b - a).length; rot = (b - a).normalized().to_track_quat("Z", "Y").to_euler()
    return box(name, (w, d, ln), mid, m, bevel, rot)
for nm, (sh, el, wr, tip, sx) in ARMS.items():
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.075, location=sh); o = bpy.context.object; o.name = nm + "_어깨공"; o.data.materials.append(WHITE); PARTS.append(o); BONE_OF[o.name] = nm + "_어깨"
    o = cyl(nm + "_어깨축", 0.05, 0.10, sh - V((sx * 0.05, 0, 0)), DARK); BONE_OF[o.name] = nm + "_어깨"
    o = seg(nm + "_윗팔", sh, el, 0.075, 0.075, WHITE, 0.02); BONE_OF[o.name] = nm + "_어깨"
    o = seg(nm + "_윗팔띠", sh.lerp(el, 0.55), sh.lerp(el, 0.7), 0.085, 0.085, DARK, 0.004); BONE_OF[o.name] = nm + "_어깨"
    o = cyl(nm + "_팔꿈치원판", 0.048, 0.09, el, GREY); BONE_OF[o.name] = nm + "_팔꿈치"
    o = seg(nm + "_아래팔", el, wr, 0.065, 0.065, WHITE, 0.018); BONE_OF[o.name] = nm + "_팔꿈치"
    o = cyl(nm + "_손목", 0.035, 0.05, wr, DARK); BONE_OF[o.name] = nm + "_손"
    d = (tip - wr).normalized()
    for k, off in enumerate((0.03, -0.03)):   # 집게 두 손가락
        a = wr + V((0, 0, off)); b = tip + V((0, 0, off * 1.6))
        o = seg(f"{nm}_집게{k}", a, b, 0.02, 0.025, GREY, 0.006); BONE_OF[o.name] = nm + "_손"
        o = seg(f"{nm}_집게끝{k}", b, b + d * 0.03 - V((0, 0, off * 0.8)), 0.018, 0.022, DARK, 0.005); BONE_OF[o.name] = nm + "_손"
for o in PARTS:
    n = o.name
    if n in BONE_OF: continue
    if n in UP or n.startswith("가슴") : BONE_OF[n] = "윗몸"
    elif n in HEAD: BONE_OF[n] = "머리"
    elif n.startswith("주름"): BONE_OF[n] = "허리"
    elif n.startswith(("바퀴", "홈")):
        key = n.replace("휠", "").replace("축", "").split("_")[0].replace("홈", "바퀴"); BONE_OF[n] = key
    else: BONE_OF[n] = "받침"
for o in PARTS:
    smooth(o); o.parent = rig
    vg = o.vertex_groups.new(name=BONE_OF[o.name]); vg.add(range(len(o.data.vertices)), 1.0, "REPLACE")
    md = o.modifiers.new("뼈대", "ARMATURE"); md.object = rig

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "로봇바퀴.blend"))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "로봇바퀴.glb"), export_apply=True)

# ---------- 확인 그림 4방향 ----------
sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 640, 480; sc.render.film_transparent = False
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.56, 0.58, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(50), math.radians(10), math.radians(30))); bpy.context.object.data.energy = 3.5
bpy.ops.object.light_add(type="AREA", location=(1.5, -2, 2)); bpy.context.object.data.energy = 300; bpy.context.object.data.size = 3
bpy.ops.mesh.primitive_plane_add(size=6); fl = bpy.context.object; fl.data.materials.append(mat("바닥", (0.45, 0.45, 0.46), 0, 0.8))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
tgt = V((0, 0, 0.66))
for i, (az, el) in enumerate(((0, 8), (90, 8), (35, 22), (180, 8))):
    a, e = math.radians(az), math.radians(el); d = 3.6
    cam.location = tgt + V((math.sin(a) * math.cos(e) * d, -math.cos(a) * math.cos(e) * d, math.sin(e) * d))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, f"확인_{i}.png"); bpy.ops.render.render(write_still=True)
print("끝", OUT)
