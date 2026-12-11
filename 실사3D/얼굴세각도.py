"""얼굴 확인용 세 각도(정면·좌우 35°) 그림 — 모델 갱신 뒤 Claude 가 봄. 사용: .bpy_venv/bin/python -I 실사3D/얼굴세각도.py -- <인물.blend> <결과 앞이름> [머리 위 높이 0.06]"""
import bpy, sys, mathutils, math
a = sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); sc = bpy.context.scene
arm = next(o for o in bpy.data.objects if o.type=="ARMATURE"); h = arm.matrix_world @ arm.pose.bones["head"].head
c = h + mathutils.Vector((0, 0, float(a[2]) if len(a) > 2 else 0.06))
sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 600, 600
w = bpy.data.worlds.new("w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.8,0.8,0.82,1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.0; sc.world = w
for k, ang in enumerate((0, 35, -35)):
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); cam.data.lens = 85
    r = math.radians(ang); cam.location = c + mathutils.Vector((0.75*math.sin(r), -0.75*math.cos(r), 0.02))
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler(); sc.camera = cam
    sc.render.filepath = f"{a[1]}_{k}.png"; bpy.ops.render.render(write_still=True)
