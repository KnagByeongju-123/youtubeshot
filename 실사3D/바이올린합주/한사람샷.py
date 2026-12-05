"""합주 샘플샷: 한 사람을 연주 중 한 순간의 자세(활·운지·온몸 움직임)로 투명 배경에 찍음 → 두 장을 무대 사진 위에 얹음 (사용자 2026-12-05 8번+10번 「즐거운 무도회」 2중주)
   사용: .bpy_venv/bin/python -I 실사3D/바이올린합주/한사람샷.py -- --자세 <바이올린자세.py --저장 자세.blend> --모델 여자아나운서10 --활 실사3D/바이올린합주/즐거운무도회_이중주_활.json --때 20.3 --온몸 1.6 --흔들 1.3 [--몸위상 2.1 --몸주기 1.15] --각 30 --결과 <png>"""
import bpy, sys, os, math
from mathutils import Vector as V
a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
ROOT = "/home/user/youtubeshot"; os.chdir(ROOT)
bpy.ops.wm.open_mainfile(filepath=opt("--자세")); sc = bpy.context.scene
for o in list(bpy.data.objects):
    if o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o)
vp = "실사3D/바이올린재질.py"; VM = {"__file__": vp}; exec(open(vp, encoding="utf-8").read(), VM); VM["apply"](sc)
ns = {}; exec(open("실사3D/피부실감.py", encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], ns)
ns["apply_all"]("models/glb/" + opt("--모델") + ".glb", mats={m for o in sc.objects if o.type == "MESH" and o.name.startswith("버스킹.") for m in o.data.materials if m}, blush=float(opt("--혈색", "1.5")))
BK = bpy.data.materials.new("검은플랫"); BK.use_nodes = True; _b = BK.node_tree.nodes["Principled BSDF"]
_b.inputs["Base Color"].default_value = (0.010, 0.009, 0.010, 1); _b.inputs["Roughness"].default_value = 0.8; _b.inputs["Specular IOR Level"].default_value = 0.1
for o in sc.objects:
    if o.type == "MESH" and "ballet_flats" in o.name:
        for k in range(len(o.data.materials)): o.data.materials[k] = BK
mp = "실사3D/바이올린_움직임.py"; M = {"__file__": mp}; exec(open(mp, encoding="utf-8").read(), M); MOVE = M["setup"](sc, opt)
MOVE(float(opt("--때", "10"))); bpy.context.view_layer.update()
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (1.0, 0.62, 0.38, 1); bg.inputs[1].default_value = 0.10
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0)); bpy.context.object.is_shadow_catcher = True
t = math.radians(float(opt("--각", "20"))); Rz = lambda v: V((v[0] * math.cos(t) - v[1] * math.sin(t), v[0] * math.sin(t) + v[1] * math.cos(t), v[2]))   # 조명도 카메라와 함께 돌림(무대 빛은 화면 기준)
def light(nm, loc, en, col, size, tgt=V((0, 0, 1.2))):
    L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "AREA")); L.data.energy = en; L.data.size = size; L.data.color = col; L.location = Rz(loc)
    L.rotation_euler = (tgt - L.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(L)
light("샹들리에", (0.3, -1.2, 4.2), 430, (1.0, 0.72, 0.45), 1.6); light("앞채움", (-2.5, -3.5, 1.8), 100, (1.0, 0.80, 0.62), 3.0)
light("창역광L", (-2.2, 3.2, 2.6), 240, (0.55, 0.70, 1.0), 1.2); light("창역광R", (2.4, 3.0, 2.4), 190, (0.55, 0.70, 1.0), 1.2); light("촛불", (2.8, -0.5, 1.2), 90, (1.0, 0.55, 0.25), 1.0)
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 64; sc.cycles.use_denoising = True
sc.render.film_transparent = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70
tgt = V((0.05, -0.05, 0.86)); dist, el = 7.0, math.radians(11); sc.render.resolution_x, sc.render.resolution_y = 1400, 1700
cam.location = (tgt.x + dist * math.cos(el) * math.sin(t), tgt.y - dist * math.cos(el) * math.cos(t), tgt.z + dist * math.sin(el))
cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.render.filepath = opt("--결과"); bpy.ops.render.render(write_still=True)
