# -*- coding: utf-8 -*-
"""국가유산청 실측모델 샘플샷 — 받은 폴더 하나를 넣으면 마당에 세워 3장(비스듬·정면·올려다봄) 찍음 (2026-12-10)
  (OBJ 또는 FBX — 경복궁 행각 등은 FBX 로 옴)
사용: .bpy_venv/bin/python -I 실사3D/국가유산_샘플.py -- <받은 폴더> <결과 앞이름> [--돌림 0]
  · 저용량 OBJ 를 찾아 엶. MTL·JPG 이름 대소문자가 OBJ 와 달라 소문자 링크를 만들어 텍스처가 저절로 붙게 함(여러 장이어도)
  · 스캔 아래 땅 덩어리: 둘레 네 변을 위에서 쏴 잰 높이의 가운데값 = 마당 높이 0 → 덩어리를 땅에 묻음
  · 정면 = -Y 라고 보고 찍음. 뒤가 정면이면 --돌림 180
"""
import bpy, sys, os, math, statistics, glob
from mathutils import Vector as V
a = sys.argv[sys.argv.index("--") + 1:]
src, out = a[0], a[1]; rot = float(a[a.index("--돌림") + 1]) if "--돌림" in a else 0
objs = [p for p in glob.glob(os.path.join(src, "**", "*"), recursive=True) if p.lower().endswith((".obj", ".fbx"))]
obj = sorted(objs, key=lambda p: ("저용량" not in p, os.path.getsize(p)))[0]
d = os.path.dirname(obj)
for f in os.listdir(d):                               # 대소문자 링크
    lo = os.path.join(d, f.lower())
    if f != f.lower() and not os.path.exists(lo): os.symlink(f, lo)
    stem, ext = os.path.splitext(f)
    if ext in (".JPG", ".MTL", ".PNG"):
        for e in (ext.lower(), ext.upper()):
            p2 = os.path.join(d, stem + e)
            if not os.path.exists(p2): os.symlink(f, p2)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
if obj.lower().endswith(".fbx"):                       # FBX(텍스처 안에 묶임) — 여러 조각이면 하나로 합침
    bpy.ops.import_scene.fbx(filepath=obj)
    ms = [x for x in bpy.context.selected_objects if x.type == 'MESH']
    bpy.context.view_layer.objects.active = ms[0]
    for x in bpy.context.selected_objects:
        if x.type != 'MESH': x.select_set(False)
    if len(ms) > 1: bpy.ops.object.join()
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o = bpy.context.active_object
    if max(o.dimensions) < 5:                          # 단위가 cm 로 들어와 1/100 크기 → 100 배
        o.scale = (100, 100, 100); bpy.ops.object.transform_apply(scale=True)
else:
    bpy.ops.wm.obj_import(filepath=obj, forward_axis='NEGATIVE_Z', up_axis='Y')
    o = bpy.context.selected_objects[0]
o.rotation_euler.z = math.radians(rot); bpy.ops.object.transform_apply(rotation=True)
for m in o.data.materials:
    if m and m.use_nodes:
        b = m.node_tree.nodes.get("Principled BSDF")
        if b: b.inputs["Roughness"].default_value = 0.85; b.inputs["Specular IOR Level"].default_value = 0.3
tex = [i.filepath for i in bpy.data.images]
bb = [o.matrix_world @ V(c) for c in o.bound_box]
x0, x1 = min(v.x for v in bb), max(v.x for v in bb); y0, y1 = min(v.y for v in bb), max(v.y for v in bb)
dg = bpy.context.evaluated_depsgraph_get(); hits = []
for i in range(1, 16):
    t = i / 16
    for p in ((x0 + (x1 - x0) * t, y0 + 0.2), (x0 + (x1 - x0) * t, y1 - 0.2), (x0 + 0.2, y0 + (y1 - y0) * t), (x1 - 0.2, y0 + (y1 - y0) * t)):
        ok, loc, *_ = sc.ray_cast(dg, V((p[0], p[1], 500)), V((0, 0, -1)))
        if ok: hits.append(loc.z)
gz = statistics.median(hits)
o.location = V((-(x0 + x1) / 2, -(y0 + y1) / 2, -gz)); bpy.ops.object.transform_apply(location=True)
H = max(v.z for v in bb) - gz; R = max(x1 - x0, y1 - y0)
print(f"모델 {os.path.basename(obj)}  크기 {x1-x0:.1f}×{y1-y0:.1f}m 높이 {H:.1f}m  땅 {gz:.2f}  텍스처 {len(tex)}장", flush=True)
# 마당(흙 + 바깥 풀빛)
bpy.ops.mesh.primitive_plane_add(size=max(300, 6 * R), location=(0, 0, 0)); g = bpy.context.object
gm = bpy.data.materials.new("마당"); gm.use_nodes = True; nt = gm.node_tree; gb = nt.nodes["Principled BSDF"]
ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 0.3; ns.inputs["Detail"].default_value = 8
cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.06, 0.07, 0.03, 1); cr.color_ramp.elements[1].color = (0.15, 0.13, 0.08, 1)
nt.links.new(ns.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], gb.inputs["Base Color"]); gb.inputs["Roughness"].default_value = 1
g.data.materials.append(gm)
w = bpy.data.worlds.new("하늘"); sc.world = w; w.use_nodes = True; sk = w.node_tree.nodes.new("ShaderNodeTexSky")
try: sk.sky_type = 'NISHITA'
except Exception: pass
sk.sun_elevation = math.radians(26); sk.sun_rotation = math.radians(140)
w.node_tree.links.new(sk.outputs[0], w.node_tree.nodes["Background"].inputs[0]); w.node_tree.nodes["Background"].inputs[1].default_value = 0.25
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(64), 0, math.radians(230))); bpy.context.object.data.energy = 3.0; bpy.context.object.data.angle = math.radians(1)
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = -0.3
sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 960, 540
cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam); sc.camera = cam
k = max(R, H * 1.4)
L, Dp = x1 - x0, y1 - y0
if L > 30 and L > 2.5 * Dp:                             # 긴 행각·회랑: 따라 보기 + 양쪽 면
    e = L / 2
    shots = {"따라앞": ((e * 0.85, -(Dp / 2 + 6), 1.6), (-e * 0.3, -Dp * 0.1, H * 0.35), 24),
             "따라뒤": ((-e * 0.85, Dp / 2 + 6, 1.6), (e * 0.3, Dp * 0.1, H * 0.35), 24),
             "앞면": ((0, -(Dp / 2 + 28), 1.6), (0, 0, H * 0.4), 24),
             "뒷면": ((0, Dp / 2 + 28, 1.6), (0, 0, H * 0.4), 24)}
else:
    shots = {"비스듬": ((0.95 * k, -1.05 * k, 1.7), (0, 0, H * 0.4), 28),
             "정면": ((0, -1.4 * k, 1.6), (0, 0, H * 0.42), 35),
             "올려다봄": ((0.3 * k, -0.6 * k, 0.5), (0, 0, H * 0.7), 20)}
for n, (p, t, l) in shots.items():
    cam.location = p; cam.data.lens = l; cam.rotation_euler = (V(t) - V(p)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f"{out}_{n}.png"; bpy.ops.render.render(write_still=True); print("찍음", n, flush=True)
