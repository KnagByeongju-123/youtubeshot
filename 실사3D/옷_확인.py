"""옷 입힌 GLB 확인 사진: 앞·옆·뒤 + 굽힌 자세(무릎·팔꿈치 굽힘, 살이 옷을 뚫는지) 한 장에 (실사3D/옷입히기.py 결과 검수용)
사용: .bpy_venv/bin/python -I 실사3D/옷_확인.py <인물.glb> <결과.png> [--샘플 24]"""
import bpy, sys, math, os, mathutils
from mathutils import Vector as V, Quaternion as Q
a = sys.argv[1:]; glb, out = a[0], a[1]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=os.path.abspath(glb))
for o in sc.objects:
    if o.name.startswith("Icosphere"): o.hide_render = True
arm = next(o for o in sc.objects if o.type == "ARMATURE")
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.8, 0.82, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
for nm, loc, en in (("key", (-2, -3, 3), 400), ("fill", (3, -2, 2), 150), ("back", (0, 4, 3), 250)):
    L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "AREA")); L.data.energy = en; L.data.size = 3; L.location = loc
    L.rotation_euler = (V((0, 0, 0.9)) - L.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(L)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.95
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(opt("--샘플", "24")); sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 500, 1000
def shoot(ang, path):
    t = math.radians(ang); cam.location = (8 * math.sin(t), -8 * math.cos(t), 0.88); cam.rotation_euler = (V((0, 0, 0.88)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
tmp = out + "_tmp"; os.makedirs(tmp, exist_ok=True)
for i, ang in enumerate((0, 90, 180)): shoot(ang, f"{tmp}/{i}.png")
# 굽힌 자세: 팔꿈치·무릎을 굽히고 팔을 들어 봄
pb = arm.pose.bones
def rot(n, axis, deg):
    b = pb.get(n)
    if b: b.rotation_mode = "QUATERNION"; b.rotation_quaternion = Q(axis, math.radians(deg)) @ b.rotation_quaternion
for s in "LR":
    rot(f"UpperLeg.{s}", (1, 0, 0), 0); rot(f"ForeArm.{s}", (0, 0, 1), 0)
bpy.context.view_layer.update()
import numpy as np
def rot_world(n, axis, deg):
    b = pb[n]; M = arm.matrix_world @ b.matrix; R = Q(V(axis), math.radians(deg)).to_matrix().to_4x4()
    loc = M.translation.copy(); M2 = R @ M; M2.translation = loc; b.matrix = arm.matrix_world.inverted() @ M2; bpy.context.view_layer.update()
rot_world("UpperLeg.L", (1, 0, 0), 70); rot_world("LowerLeg.L", (1, 0, 0), -90)
rot_world("UpperArm.R", (0, 1, 0), 60); rot_world("ForeArm.R", (0, 0, 1), -80)
rot_world("UpperArm.L", (1, 0, 0), 50)
shoot(30, f"{tmp}/3.png")
os.system(f'ffmpeg -loglevel error -y -i {tmp}/0.png -i {tmp}/1.png -i {tmp}/2.png -i {tmp}/3.png -filter_complex "[0][1][2][3]hstack=4" "{out}"')
print("→", out)
