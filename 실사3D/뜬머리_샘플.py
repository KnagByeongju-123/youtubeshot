"""무중력·물속 머리 샘플 그림 (사용자 2026-12-11): 가닥 머리가 있는 인물 .blend 를 열어 긴머리.float_hair 로 띄우고 세 각도로 찍음
사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/뜬머리_샘플.py -- <인물.blend> <결과 앞이름> [--모드 무중력|물속] [--세기 1.0] [--시간 0] [--물살 x,y,z]"""
import bpy, sys, os, math, mathutils
a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
bpy.ops.wm.open_mainfile(filepath=a[0]); sc = bpy.context.scene
_hp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "긴머리.py"); H = {"__file__": _hp}; exec(open(_hp, encoding="utf-8").read(), H)
mode = opt("--모드", "무중력")
for ob in [o for o in bpy.data.objects if o.type == "CURVES"]:
    H["float_hair"](ob, t=float(opt("--시간", "0")), mode=mode, amt=float(opt("--세기", "1.0")), current=tuple(float(x) for x in opt("--물살", "0.25,0,0.1").split(",")))
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); h = arm.matrix_world @ arm.pose.bones["head"].head
c = h + mathutils.Vector((0, 0, 0.04))
sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 600, 600
w = bpy.data.worlds.new("w"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.12, 0.32, 0.42, 1) if mode == "물속" else (0.05, 0.05, 0.08, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.0; sc.world = w
L = bpy.data.objects.new("key", bpy.data.lights.new("key", "AREA")); L.data.energy = 120; L.data.size = 1.0; sc.collection.objects.link(L)
L.location = c + mathutils.Vector((0.6, -1.0, 0.8)); L.rotation_euler = (c - L.location).to_track_quat("-Z", "Y").to_euler()
if mode == "물속": L.data.color = (0.75, 0.95, 1.0)
for k, ang in enumerate((0, 35, 90)):
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); cam.data.lens = 50
    r = math.radians(ang); cam.location = c + mathutils.Vector((1.1 * math.sin(r), -1.1 * math.cos(r), 0.0))
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler(); sc.camera = cam
    sc.render.filepath = f"{a[1]}_{k}.png"; bpy.ops.render.render(write_still=True)
