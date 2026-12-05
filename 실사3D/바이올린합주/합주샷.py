"""바이올린 합주 영상: 한 사람(A=10번 제1바이올린, B=8번 제2바이올린)을 컷표(컷.json)의 카메라로 장마다 투명 배경에 찍음 → 합주_합성.py 가 두 사람을 무대 사진에 얹음
   (움직임 도구가 한 장면에 한 사람만 다루므로 따로 찍음. 사람은 제자리에 두고 카메라·조명을 그 사람 기준으로 옮김)
   사용: .bpy_venv/bin/python -I 실사3D/바이올린합주/합주샷.py -- --누구 A --시작장 0 --끝장 83 --폴더 /tmp/조각01 [--샘플 40] [--장 0,100,200]"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector as V, Matrix
a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
ROOT = "/home/user/youtubeshot"; os.chdir(ROOT); HERE = "실사3D/바이올린합주"
K = {"__file__": os.path.join(ROOT, HERE, "합주카메라.py")}; exec(open(K["__file__"], encoding="utf-8").read(), K)
WHO = opt("--누구"); P = K["PEOPLE"][WHO]; OUT = opt("--폴더"); os.makedirs(OUT, exist_ok=True)
frames = [int(x) for x in opt("--장").split(",")] if opt("--장") else list(range(int(opt("--시작장", "0")), int(opt("--끝장", str(K["NF"] - 1))) + 1))
todo = [f for f in frames if not os.path.exists(f"{OUT}/{WHO}_{f:04d}.png") and K["visible"](K["cam"](f / K["FPS"]), WHO)]
print(WHO, "찍을 장", len(todo), "/", len(frames), flush=True)
if not todo: sys.exit(0)
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, P["자세"])); sc = bpy.context.scene
for o in list(bpy.data.objects):
    if o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o)
vp = "실사3D/바이올린재질.py"; VM = {"__file__": vp}; exec(open(vp, encoding="utf-8").read(), VM); VM["apply"](sc)
ns = {}; exec(open("실사3D/피부실감.py", encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], ns)
ns["apply_all"]("models/glb/" + P["모델"] + ".glb", mats={m for o in sc.objects if o.type == "MESH" and o.name.startswith("버스킹.") for m in o.data.materials if m}, blush=1.5)
BK = bpy.data.materials.new("검은플랫"); BK.use_nodes = True; _b = BK.node_tree.nodes["Principled BSDF"]
_b.inputs["Base Color"].default_value = (0.010, 0.009, 0.010, 1); _b.inputs["Roughness"].default_value = 0.8; _b.inputs["Specular IOR Level"].default_value = 0.1
for o in sc.objects:
    if o.type == "MESH" and "ballet_flats" in o.name:
        for k in range(len(o.data.materials)): o.data.materials[k] = BK
MA = P["옵션"] + ["--활", os.path.join(HERE, P["활"])]
mopt = lambda k, d=None: MA[MA.index(k) + 1] if k in MA else d
mp = "실사3D/바이올린_움직임.py"; M = {"__file__": mp}; exec(open(mp, encoding="utf-8").read(), M); MOVE = M["setup"](sc, mopt)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (1.0, 0.62, 0.38, 1); bg.inputs[1].default_value = 0.10
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0)); bpy.context.object.is_shadow_catcher = True
Rinv = K["rz"](-P["돌림"])                                                # 세계 → 이 사람 기준(사람은 원점에서 -y 를 봄)
def light(nm, loc, en, col, size, tgt=(0, 0, 1.2)):                      # 무대 조명은 세계에 고정(사람마다 같은 자리 관계) — 카메라가 돌아도 빛은 그대로
    L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "AREA")); L.data.energy = en; L.data.size = size; L.data.color = col; L.location = V(Rinv @ np.array(loc)); t = V(Rinv @ np.array(tgt))
    L.rotation_euler = (t - L.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(L)
light("샹들리에", (0.3, -1.2, 4.2), 430, (1.0, 0.72, 0.45), 1.6); light("앞채움", (-2.5, -3.5, 1.8), 100, (1.0, 0.80, 0.62), 3.0)
light("창역광L", (-2.2, 3.2, 2.6), 240, (0.55, 0.70, 1.0), 1.2); light("창역광R", (2.4, 3.0, 2.4), 190, (0.55, 0.70, 1.0), 1.2); light("촛불", (2.8, -0.5, 1.2), 90, (1.0, 0.55, 0.25), 1.0)
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "40")); sc.cycles.use_denoising = True; sc.render.use_persistent_data = True
sc.render.threads_mode = "FIXED"; sc.render.threads = int(opt("--코어", "2"))
sc.render.film_transparent = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.resolution_x, sc.render.resolution_y = K["W"], K["H"]; sc.render.resolution_percentage = 100
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_width = K["SENSOR"]; cam.data.sensor_fit = "HORIZONTAL"; cam.data.clip_start = 0.05
import time; t0 = time.time()
for n, f in enumerate(todo):
    t = f / K["FPS"]; C = K["cam"](t); MOVE(t - K["LEAD"])
    pos = Rinv @ (C["pos"] - np.array(P["자리"])); R = Rinv @ C["R"]
    m = Matrix.Identity(4)
    for i in range(3):
        for j in range(3): m[i][j] = R[i, j]
        m[i][3] = pos[i]
    cam.matrix_world = m; cam.data.lens = C["lens"]; bpy.context.view_layer.update()
    sc.render.filepath = f"{OUT}/{WHO}_{f:04d}.png"; bpy.ops.render.render(write_still=True)
    print(f"[{WHO}] {n + 1}/{len(todo)} 장 {f} 컷 {C['컷'] + 1} {time.time() - t0:.0f}초", flush=True)
