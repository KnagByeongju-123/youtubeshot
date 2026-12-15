"""샘플 겹침 ① (블렌더): 모델 머리를 정면·옆(왼쪽을 봄) 평행 카메라로 찍음 — 머리카락·모자 숨김 → <폴더>/front.png·side.png + geo.json(정수리·코끝 픽셀)
   (사용자 2026-12-15 '샘플을 모델과 겹쳐서 체크해봐') ② 는 실사3D/샘플겹침.py
   사용: .bpy_venv/bin/python -I 실사3D/샘플겹침_찍기.py -- <모델.blend> <폴더>"""
import bpy, sys, json, os, numpy as np, mathutils
a = sys.argv[sys.argv.index("--") + 1:]; blend, out = a[0], a[1]; os.makedirs(out, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); h = arm.matrix_world @ arm.pose.bones["head"].head
SCALE = 0.36; W = 1024
for o in bpy.data.objects:
    n = o.name.lower()
    if o.type == "CURVES" or "머리밑" in o.name or any(k in n for k in ("hair", "bob", "helmet", "hat", "cap")): o.hide_render = True
body = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith(".body"))
dg = bpy.context.evaluated_depsgraph_get(); me = body.evaluated_get(dg).to_mesh()
CO = np.array([body.matrix_world @ v.co for v in me.vertices])
hd = CO[CO[:, 2] > h.z - 0.02]                                    # 목 위
crown = hd[hd[:, 2].argmax()]; tip = hd[hd[:, 1].argmin()]        # 정수리, 가장 앞(코끝)
c = mathutils.Vector((float(hd[:, 0].mean()), float(hd[:, 1].mean()), float(crown[2]) - 0.11))
sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.use_denoising = True; sc.render.resolution_x = sc.render.resolution_y = W
w = bpy.data.worlds.new("w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.9, 0.9, 1); sc.world = w
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); cam.data.type = "ORTHO"; cam.data.ortho_scale = SCALE; sc.camera = cam
k = W / SCALE
def px_front(v): return [W / 2 + (v[0] - c.x) * k, W / 2 - (v[2] - c.z) * k]
def px_side(v): return [W / 2 + (v[1] - c.y) * k, W / 2 - (v[2] - c.z) * k]
cam.location = c + mathutils.Vector((0, -2, 0)); cam.rotation_euler = (1.5707963, 0, 0)
sc.render.filepath = out + "/front.png"; bpy.ops.render.render(write_still=True)
cam.location = c + mathutils.Vector((2, 0, 0)); cam.rotation_euler = (1.5707963, 0, 1.5707963)
sc.render.filepath = out + "/side.png"; bpy.ops.render.render(write_still=True)
json.dump({"k": k, "crown_front": px_front(crown), "crown_side": px_side(crown), "tip_side": px_side(tip)}, open(out + "/geo.json", "w"))
print("끝", out)
