"""비스트로 밤 테라스 2중주 FPV 드론 영상 — 조각 촬영 (드론 길 = 경로.py, 사람 = 굳히기.py 가 만든 <폴더>/A_*, B_*)
   .bpy_venv/bin/python -I 실사3D/비스트로FPV/촬영.py -- --폴더 /tmp/조각01 --시작장 0 --끝장 167 [--샘플 32] [--크기 960x540] [--건너 1]
   → <폴더>/장/NNNN.png (처음·끝 어두워짐은 본 세션이 이어 붙일 때 넣음). 이미 찍은 장은 건너뜀. 굳힌 장(npz)이 아직 없으면 생길 때까지 기다림(굳히기와 함께 돌려도 됨)
   --검사 = 찍지 않고 드론 길이 건물·물건을 뚫는지만 검사"""
import bpy, sys, os, math, time
import numpy as np
from mathutils import Vector as V, Euler, Matrix
a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
ROOT = "/home/user/youtubeshot"; os.chdir(ROOT); HERE = "실사3D/비스트로FPV"
G = {"__file__": os.path.join(ROOT, HERE, "경로.py"), "__name__": "x"}; exec(open(G["__file__"], encoding="utf-8").read(), G)
FPS = G["FPS"]; F0, F1 = int(opt("--시작장", "0")), int(opt("--끝장", str(G["NF"] - 1))); STEP = int(opt("--건너", "1")); OUT = opt("--폴더")
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
T = {"__file__": "실사3D/비스트로테라스.py", "__name__": "x"}; exec(open(T["__file__"], encoding="utf-8").read(), T)
T["load"](sc, "테라스", night=True)
if "--검사" in a:
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); bad = 0; prev = None
    for f in range(0, G["NF"]):
        p = V(G["pos"](f / FPS)); near = 9
        for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (.7, .7, 0), (-.7, .7, 0), (.7, -.7, 0), (-.7, -.7, 0)):
            h, loc, *_ = sc.ray_cast(dg, p, V(d), distance=3)
            if h: near = min(near, (loc - p).length)
        cut = False
        if prev is not None and (p - prev).length > 1e-5:
            cut, *_ = sc.ray_cast(dg, prev, (p - prev).normalized(), distance=(p - prev).length)
        if cut or near < 0.25: bad += 1; print(f"★ {f / FPS:5.2f}초 장 {f} 자리 {tuple(round(x, 2) for x in p)} 가까운 면 {near:.2f}m {'뚫음' if cut else ''}")
        prev = p
    print("검사 끝, 걸린 장", bad); sys.exit()
os.makedirs(OUT + "/장", exist_ok=True); OBJ = {}
for w in "AB":
    while not os.path.exists(f"{OUT}/{w}_기준.blend"): time.sleep(5)
    with bpy.data.libraries.load(f"{OUT}/{w}_기준.blend", link=False) as (src, dst): dst.collections = list(src.collections)
    for c in dst.collections: sc.collection.children.link(c); OBJ[w] = list(c.objects)
def soft(nm, loc, en, col, size, tgt=(0, 0, 1.3)):
    L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "AREA")); L.data.energy = en; L.data.size = size; L.data.color = col
    L.location = loc; L.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(L)
soft("앞빛", (1.4, -2.6, 2.6), 90, (1.0, 0.75, 0.5), 1.6); soft("윤곽", (-1.0, 2.0, 2.4), 70, (1.0, 0.8, 0.6), 0.8)
for L in ("앞빛", "윤곽"): bpy.data.objects[L].visible_camera = False
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "32")); sc.cycles.use_denoising = True; sc.render.use_persistent_data = True
sc.render.threads_mode = "FIXED"; sc.render.threads = int(opt("--코어", str(os.cpu_count())))
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(opt("--노출", "0.8"))
sc.render.resolution_x, sc.render.resolution_y = map(int, opt("--크기", f"{G['W']}x{G['H']}").split("x")); sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
cam = bpy.data.objects.new("드론", bpy.data.cameras.new("드론")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_width = 36; cam.data.clip_start = 0.05; cam.data.lens = G["LENS"]; cam.rotation_mode = "QUATERNION"
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
def pose(t):
    p, g = V(G["pos"](t)), V(G["tgt"](t)); q = (g - p).to_track_quat("-Z", "Y") @ Euler((0, 0, math.radians(-G["roll_s"](t)))).to_quaternion(); return p, q
todo = [f for f in range(F0, F1 + 1, STEP) if not os.path.exists(f"{OUT}/장/{f:04d}.png")]; t0 = time.time(); print("찍을 장", len(todo), flush=True)
for i, f in enumerate(todo):
    for w in "AB":
        pth = f"{OUT}/{w}_{f:04d}.npz"
        while not os.path.exists(pth): time.sleep(3)
        d = np.load(pth)
        for k, o in enumerate(OBJ[w]):
            o.data.vertices.foreach_set("co", d[f"v{k}"]); o.data.update(); o.matrix_world = Matrix(d[f"m{k}"].tolist())
    prevq = None
    for fr, dk in ((1, -1), (2, 0), (3, 1)):
        p, q = pose((f + dk) / FPS)
        if prevq is not None and q.dot(prevq) < 0: q.negate()
        prevq = q.copy(); cam.location = p; cam.rotation_quaternion = q; cam.keyframe_insert("location", frame=fr); cam.keyframe_insert("rotation_quaternion", frame=fr)
    sc.frame_set(2); tmp = f"{OUT}/장/_{f:04d}.png"; sc.render.filepath = tmp; bpy.ops.render.render(write_still=True); os.replace(tmp, f"{OUT}/장/{f:04d}.png")
    print(f"[촬영] {i + 1}/{len(todo)} 장 (장 {f}, {time.time() - t0:.0f}초)", flush=True)
print("촬영 끝", flush=True)
