"""바이올린·첼로 이중주 「촛불춤」: 한 사람(A = 1번 첼로, B = 8번 바이올린)을 컷표(컷.json)의 카메라로 장마다 투명 배경에 찍음 → 이중주_합성.py 가 고딕 홀 사진에 얹음
   (바이올린합주/합주샷.py 를 고침. 사람은 제자리, 카메라·조명을 그 사람 기준으로 옮김)
   A: 첼로자세.py --곡 촛불춤_첼로.json --저장 첼로_촛불춤.blend (키프레임) → 장마다 그 시각의 프레임, B: 바이올린합주/자세8.blend + 바이올린_움직임.py(촛불춤_활.json)
   빛 = 사진에 맞춤: 왼쪽 창 햇살(따뜻, 뒤 왼쪽 위) + 앞 채움 + 뒤 오른쪽 테두리 + 촛불
   의상(사용자 2026-12-09 '의상은 무대와 어울리게'): --의상A 와인벨벳 --의상B 검정벨벳 (의상.py 의 이름)
   사용: .bpy_venv/bin/python -I 실사3D/현악이중주/이중주샷.py -- --누구 A --폴더 <폴더> --시작장 0 --끝장 99 [--장 60,250] [--샘플 40] [--카메라 <다른 무대 카메라.py>] [--그림자판 1.2x6] [--핏기 1.5] [--피부결 1.0] [--악기실감]"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector as V, Matrix
a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
ROOT = "/home/user/youtubeshot"; os.chdir(ROOT); HERE = "실사3D/현악이중주"
K = {"__file__": os.path.abspath(opt("--카메라", os.path.join(ROOT, HERE, "이중주카메라.py")))}; exec(open(K["__file__"], encoding="utf-8").read(), K)
WHO = opt("--누구"); P = K["PEOPLE"][WHO]; OUT = opt("--폴더"); os.makedirs(OUT, exist_ok=True)
frames = [int(x) for x in opt("--장").split(",")] if opt("--장") else list(range(int(opt("--시작장", "0")), int(opt("--끝장", str(K["NF"] - 1))) + 1))
todo = [f for f in frames if (not os.path.exists(f"{OUT}/{WHO}_{f:04d}.png") or "--다시" in a) and K["visible"](K["cam"](f / K["FPS"]), WHO)]
print(WHO, "찍을 장", len(todo), "/", len(frames), flush=True)
if not todo: sys.exit(0)
bpy.ops.wm.open_mainfile(filepath=os.path.normpath(os.path.join(HERE, P["자세"]))); sc = bpy.context.scene
for o in list(bpy.data.objects):
    if o.type in ("CAMERA", "LIGHT") or o.name.startswith("바닥"): bpy.data.objects.remove(o)
if P["악기"] == "바이올린":
    vp = "실사3D/바이올린재질.py"; VM = {"__file__": vp}; exec(open(vp, encoding="utf-8").read(), VM); VM["apply"](sc)
ns = {}; exec(open("실사3D/피부실감.py", encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], ns)
ns["apply_all"]("models/glb/" + P["모델"] + ".glb", mats={m for o in sc.objects if o.type == "MESH" and o.name.startswith("버스킹.") for m in o.data.materials if m}, blush=float(opt("--핏기", "1.5")), strength=float(opt("--피부결", "1.0")))
if "--악기실감" in a:                                                     # 주황 플라스틱 같던 바이올린 → 짙은 니스칠 나무(연못정자_인물샷.py 와 같음, 사용자 2026-12-12 골목 영상)
    for m_ in bpy.data.materials:
        if not m_.use_nodes: continue
        if m_.name.startswith("바이올린_나무_실사"):                       # 바이올린재질.py 의 가문비·단풍 결은 두고 색만 짙은 적갈색으로(밝은 주황 → 오래된 니스)
            for n_ in m_.node_tree.nodes:
                if n_.type == "VALTORGB":
                    for e_ in n_.color_ramp.elements: c_ = e_.color; e_.color = (c_[0] * 0.55, c_[1] * 0.42, c_[2] * 0.4, 1)
            continue
        if not m_.name.startswith("바이올린나무"): continue
        for n_ in m_.node_tree.nodes:
            if n_.type == "VALTORGB": n_.color_ramp.elements[0].color = (0.07, 0.018, 0.008, 1); n_.color_ramp.elements[1].color = (0.24, 0.065, 0.02, 1)
            if n_.type == "BSDF_PRINCIPLED":
                n_.inputs["Roughness"].default_value = 0.3
                if "Coat Weight" in n_.inputs: n_.inputs["Coat Weight"].default_value = 0.6; n_.inputs["Coat Roughness"].default_value = 0.06
    print("악기 실감: 짙은 니스칠 나무", flush=True)
BK = bpy.data.materials.new("검은플랫"); BK.use_nodes = True; _b = BK.node_tree.nodes["Principled BSDF"]
_b.inputs["Base Color"].default_value = (0.010, 0.009, 0.010, 1); _b.inputs["Roughness"].default_value = 0.8; _b.inputs["Specular IOR Level"].default_value = 0.1
for o in sc.objects:
    if o.type == "MESH" and "ballet_flats" in o.name:
        for k in range(len(o.data.materials)): o.data.materials[k] = BK
CO = {}; exec(open(os.path.join(HERE, "의상.py"), encoding="utf-8").read(), CO); CO["apply"](sc, opt("--의상" + WHO, {"A": "와인벨벳", "B": "검정벨벳"}[WHO]))
if P["악기"] == "바이올린":
    MA = P["옵션"] + ["--활", os.path.join(HERE, P["활"])]
    mopt = lambda k, d=None: MA[MA.index(k) + 1] if k in MA else d
    mp = "실사3D/바이올린_움직임.py"; M = {"__file__": mp}; exec(open(mp, encoding="utf-8").read(), M); MOVE = M["setup"](sc, mopt)
else:
    F0, F1 = sc.frame_start, sc.frame_end
    def MOVE(t): sc.frame_set(max(F0, min(F1, int(round(t * 24)) + 1)))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.95, 0.62, 0.40, 1); bg.inputs[1].default_value = 0.12
_gp = [float(x) for x in opt("--그림자판", "30").split("x")]               # 너비x깊이(m): 골목 무대는 1.2x6(판은 사람마다 그 사람 둘레) — 길 폭보다 넓으면 그림자가 사진 벽 위에 줄로 보였음
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); bpy.context.object.scale = (_gp[0], _gp[-1], 1); bpy.context.object.is_shadow_catcher = True
Rinv = K["rz"](-P["돌림"])
def light(nm, loc, en, col, size, tgt=(0, 0, 1.1)):
    L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "AREA")); L.data.energy = en; L.data.size = size; L.data.color = col
    L.location = V(Rinv @ (np.array(loc) - np.array(P["자리"]))); t = V(Rinv @ (np.array(tgt) - np.array(P["자리"])))
    L.rotation_euler = (t - L.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(L)
E = float(opt("--빛", "1.0"))
light("창햇살", (-4.0, 1.4, 3.4), 1500 * E, (1.0, 0.80, 0.56), 1.4); light("앞채움", (0.6, -4.2, 1.7), 140 * E, (1.0, 0.84, 0.68), 3.0)
light("뒤테두리", (2.6, 3.2, 2.6), 260 * E, (1.0, 0.74, 0.48), 1.2); light("촛불", (2.4, 0.9, 1.3), 70 * E, (1.0, 0.55, 0.25), 0.6)
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "40")); sc.cycles.use_denoising = True; sc.render.use_persistent_data = True
if opt("--코어"): sc.render.threads_mode = "FIXED"; sc.render.threads = int(opt("--코어"))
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
