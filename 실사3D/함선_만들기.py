# -*- coding: utf-8 -*-
"""오리지널 우주 함선 2종 — 블렌더 코드로 지어 .blend·.glb + 확인 그림 (사용자 2026-12-17 '함선은 유사하게 만들어서 가져와줘')
받은 BlenderKit 함선(파일 재배포 금지)과 비슷한 '큰 함선' 느낌만 가져오고 모양·이름은 새로 정함. 영화 우주선(쐐기형 전함 등)은 본뜨지 않음.
  · 새벽매급 순양함(약 180m): 육각 단면의 길쭉한 몸통(앞이 가늘게 좁아짐) + 가운데 계단식 갑판 + 몸통 가운데 앞쪽 함교 탑
    + 양옆 날개 받침에 달린 엔진 통 2개 + 뒤 주엔진 4개(푸른 불빛) + 옆 창 줄(노란 불빛) + 겉면 잔 부품(그리블)
  · 등대급 과학선(약 140m): 가는 등뼈 + 가운데 도는 고리(거주 고리) + 앞쪽 큰 접시 안테나 + 뒤 엔진 3개 + 태양판 4장
실행: .bpy_venv/bin/python -I 실사3D/함선_만들기.py -- <결과폴더>   (→ 함선_순양함·함선_과학선 .blend·.glb, 확인_*.png)
머리(앞) = -Y 쪽, 1 단위 = 1m"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector as V

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "output/함선")
os.makedirs(OUT, exist_ok=True)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(name, col, metal=0.7, rough=0.45, emit=None, es=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = es
    return m
def mats():
    return dict(hull=mat("선체", (0.42, 0.44, 0.47), 0.75, 0.42), dark=mat("어두운판", (0.12, 0.13, 0.15), 0.8, 0.5),
                trim=mat("띠", (0.55, 0.22, 0.12), 0.4, 0.5), win=mat("창빛", (0.9, 0.75, 0.4), 0, 0.3, (1.0, 0.8, 0.45), 6),
                eng=mat("엔진빛", (0.3, 0.6, 1), 0, 0.2, (0.35, 0.65, 1.0), 25), red=mat("표시등", (1, 0.1, 0.05), 0, 0.3, (1, 0.1, 0.05), 15))
ROOT = None
def link(o):
    o.parent = ROOT; return o
def box(name, size, loc, m, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.scale = size; bpy.ops.object.transform_apply(scale=True); o.data.materials.append(m)
    if bevel: md = o.modifiers.new("깎기", "BEVEL"); md.width = bevel; md.segments = 2; md.limit_method = "ANGLE"
    return link(o)
def cyl(name, r, d, loc, m, rot=(math.pi / 2, 0, 0), verts=32, r2=None):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=loc, rotation=rot, vertices=verts)
    else: bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=d, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object; o.name = name; o.data.materials.append(m); return link(o)
def loft(name, secs, m, sides=6):
    """secs = [(y, 폭, 높이, z가운데)] 로 육각(또는 n각) 단면을 이어 붙인 몸통"""
    bm = bmesh.new(); rings = []
    for y, w, h, zc in secs:
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides + math.pi / sides
            ring.append(bm.verts.new((w / 2 * math.cos(a), y, zc + h / 2 * math.sin(a))))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(sides): bm.faces.new((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o); o.data.materials.append(m)
    md = o.modifiers.new("깎기", "BEVEL"); md.width = 0.4; md.segments = 2; md.limit_method = "ANGLE"
    return link(o)
def greeble(rng, n, ys, xs, zs, M, top=True, side=None):
    """겉면 잔 부품: 작은 상자들을 면 위에 흩뿌림"""
    for i in range(n):
        y = rng.uniform(*ys); sx = rng.uniform(1.0, 6.0); sy = rng.uniform(1.0, 8.0); sz = rng.uniform(0.4, 2.2)
        mm = M["dark"] if rng.random() < 0.35 else M["hull"]
        if side is None:
            x = rng.uniform(*xs); box(f"부품{i}", (sx, sy, sz), (x, y, zs + sz / 2), mm)
        else:
            z = rng.uniform(*zs); box(f"옆부품{i}", (sz, sy, sx * 0.6), (side * (xs + sz / 2), y, z), mm)

def finish(name):
    bpy.context.view_layer.update()
    f = os.path.join(OUT, name + ".blend"); bpy.ops.wm.save_as_mainfile(filepath=f)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + ".glb"), export_apply=True)
    # 확인 그림(저장 뒤에만 조명·카메라) — 비스듬히 앞·옆·위
    sc = bpy.context.scene; eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in eng else "BLENDER_EEVEE"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.025, 0.04, 1)
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(55), math.radians(15), math.radians(40))); bpy.context.object.data.energy = 4
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(-60), 0, math.radians(200))); bpy.context.object.data.energy = 0.6
    try: sc.eevee.use_bloom = True
    except Exception: pass
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = 50; cam.data.clip_end = 5000; sc.render.resolution_x, sc.render.resolution_y = 960, 540
    for i, (az, el, d) in enumerate(((35, 18, 330), (90, 5, 300), (200, 25, 330), (0, 80, 320))):
        a, e = math.radians(az), math.radians(el); c = V((0, 0, 0))
        cam.location = c + V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * d
        cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(OUT, f"{name}_확인_{i}.png"); bpy.ops.render.render(write_still=True)
    print("저장", f)

# ================= 새벽매급 순양함 (약 180m) =================
reset(); M = mats(); rng = random.Random(11)
ROOT = bpy.data.objects.new("함선_순양함", None); bpy.context.scene.collection.objects.link(ROOT)
# 몸통: 앞(-Y)이 가늘게 좁아지는 육각 단면
loft("선체", [(-92, 4, 3, 0), (-80, 14, 8, 0), (-55, 24, 13, 0.5), (-10, 30, 16, 1), (35, 32, 17, 1), (70, 28, 15, 0.5), (82, 24, 13, 0)], M["hull"])
loft("배밑", [(-70, 10, 5, -6), (-20, 18, 6, -8), (50, 20, 6, -8), (75, 14, 5, -6)], M["dark"])
# 가운데 계단식 갑판
box("갑판1", (22, 70, 4), (0, 5, 10), M["hull"], bevel=0.3)
box("갑판2", (15, 48, 4), (0, 12, 14), M["hull"], bevel=0.3)
box("갑판띠", (22.4, 2, 1.2), (0, -29, 10.5), M["trim"])
# 함교 탑 (몸통 가운데 앞쪽, 위로 솟음)
box("함교목", (6, 9, 12), (0, -18, 18), M["hull"], bevel=0.3)
box("함교", (16, 7, 4), (0, -20, 25), M["hull"], bevel=0.3)
box("함교창", (14, 0.3, 1.0), (0, -23.6, 25.6), M["win"])
cyl("안테나", 0.25, 10, (3, -18, 31), M["dark"], rot=(0, 0, 0), verts=8); cyl("안테나2", 0.2, 7, (-3, -17, 30), M["dark"], rot=(0, 0, 0), verts=8)
cyl("꼭대기등", 0.6, 0.6, (3, -18, 36.2), M["red"], rot=(0, 0, 0), verts=12)
# 양옆 날개 받침 + 엔진 통
for s in (1, -1):
    box(f"날개{s}", (22, 26, 2.5), (s * 22, 50, 0), M["hull"], bevel=0.3)
    cyl(f"옆엔진{s}", 6, 46, (s * 34, 50, 0), M["hull"], verts=24)
    cyl(f"옆엔진앞{s}", 6, 6, (s * 34, 24, 0), M["dark"], verts=24, r2=3.5)
    cyl(f"옆엔진불{s}", 5, 0.6, (s * 34, 73.4, 0), M["eng"], verts=24)
    cyl(f"옆엔진테{s}", 6.4, 3, (s * 34, 72, 0), M["dark"], verts=24)
    for k in range(9): box(f"창줄{s}_{k}", (0.3, 6, 0.7), (s * 15.5, -40 + k * 12, 3.5), M["win"])
    for k in range(7): box(f"창줄아래{s}_{k}", (0.3, 5, 0.6), (s * 14.5, -30 + k * 13, -1.5), M["win"])
    cyl(f"날개끝등{s}", 0.7, 0.7, (s * 33, 37, 4.5), M["red"], rot=(0, 0, 0), verts=12)
# 뒤 주엔진 4개
for i, (x, z) in enumerate(((-7, 4), (7, 4), (-7, -4), (7, -4))):
    cyl(f"주엔진{i}", 4.2, 8, (x, 86, z), M["dark"], verts=24)
    cyl(f"주엔진불{i}", 3.6, 0.6, (x, 90.2, z), M["eng"], verts=24)
greeble(rng, 70, (-60, 70), (-12, 12), 8.0, M)        # 윗면 잔 부품
for s in (1, -1): greeble(rng, 35, (-60, 75), 14.5, (-4, 6), M, side=s)
finish("함선_순양함")

# ================= 등대급 과학선 (약 140m) =================
reset(); M = mats(); rng = random.Random(23)
ROOT = bpy.data.objects.new("함선_과학선", None); bpy.context.scene.collection.objects.link(ROOT)
loft("등뼈", [(-70, 5, 5, 0), (-60, 8, 8, 0), (40, 8, 8, 0), (55, 12, 10, 0), (68, 12, 10, 0)], M["hull"], sides=8)
# 앞쪽 모듈 + 큰 접시 안테나
loft("앞모듈", [(-72, 6, 6, 0), (-66, 14, 14, 0), (-52, 14, 14, 0), (-48, 8, 8, 0)], M["hull"], sides=8)
cyl("접시목", 1.0, 8, (0, -78, 0), M["dark"], verts=12)
bpy.ops.mesh.primitive_uv_sphere_add(radius=16, location=(0, -66, 0), segments=32, ring_count=16); d = bpy.context.object; d.name = "접시"
bm = bmesh.new(); bm.from_mesh(d.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > -11], context="VERTS"); bm.to_mesh(d.data); bm.free()
d.data.materials.append(M["hull"]); md = d.modifiers.new("두께", "SOLIDIFY"); md.thickness = 0.6; link(d); d.location = (0, -68, 0)
cyl("접시바늘", 0.4, 14, (0, -88, 0), M["dark"], verts=8); cyl("접시끝등", 0.8, 0.8, (0, -95, 0), M["red"], verts=12)
# 가운데 거주 고리 (도는 고리 + 바퀴살 4개)
bpy.ops.mesh.primitive_torus_add(major_radius=34, minor_radius=4, location=(0, 0, 0), rotation=(math.pi / 2, 0, 0), major_segments=64, minor_segments=12)
ring = bpy.context.object; ring.name = "거주고리"; ring.data.materials.append(M["hull"]); link(ring)
for k in range(24):
    a = 2 * math.pi * k / 24; box(f"고리창{k}", (3.2, 0.3, 1.0), (math.cos(a) * 34, -4.1, math.sin(a) * 34), M["win"], rot=(0, -a, 0))
for k in range(4):
    a = math.pi / 4 + k * math.pi / 2
    box(f"바퀴살{k}", (30, 2.4, 2.4), (math.cos(a) * 17, 0, math.sin(a) * 17), M["dark"], rot=(0, -a, 0))
cyl("고리축", 7, 12, (0, 0, 0), M["dark"], verts=24)
# 태양판 4장
for s in (1, -1):
    for zz in (1, -1):
        box(f"태양판{s}{zz}", (26, 9, 0.3), (s * 20, 30, zz * 7), M["dark"])
        box(f"태양판대{s}{zz}", (12, 1, 1), (s * 8, 30, zz * 4), M["hull"])
# 뒤 엔진 3개
for i, a in enumerate((90, 210, 330)):
    x, z = math.cos(math.radians(a)) * 6, math.sin(math.radians(a)) * 6
    cyl(f"엔진{i}", 3.4, 10, (x, 72, z), M["dark"], verts=24); cyl(f"엔진불{i}", 2.9, 0.5, (x, 77.3, z), M["eng"], verts=24)
for k in range(10): box(f"등뼈창{k}", (0.3, 4, 0.6), (4.05, -40 + k * 8, 1), M["win"]); box(f"등뼈창R{k}", (0.3, 4, 0.6), (-4.05, -40 + k * 8, 1), M["win"])
greeble(rng, 40, (-45, 50), (-3, 3), 4.0, M)
finish("함선_과학선")
