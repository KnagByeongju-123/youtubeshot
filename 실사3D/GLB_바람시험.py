"""GLB 인물을 촬영 도구처럼 불러(가닥 머리 .가닥머리.npz / .긴머리.json, 피부 실감·눈 반사) 바람에 날리는 머리를 여러 순간 찍어 한 장으로 모음
   (사용자 2026-12-10 '완료시 메인업로드 및 바람테스트를해줘' — 모델을 고친 뒤 GLB 가 촬영에서 제대로 나오는지 확인용)
   사용(저장소 맨 위에서): .bpy_venv/bin/python -I 실사3D/GLB_바람시험.py -- <인물.glb> <결과폴더> [--바람 0.10,0.10,0] [--장 6] [--샘플 32] [--각도 35] [--깜빡 3] [--영상 --초 2]
     --바람 = 머리끝이 밀리는 양(m, +X 인물 왼쪽, +Y 뒤), 장마다 세기가 0.3~1배로 바뀌고 펄럭이는 시각도 바뀜, --깜빡 N = N번째 장은 눈을 감음(Blink)"""
import bpy, sys, os, math, mathutils
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
glb, outdir = os.path.abspath(a[0]), a[1]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
HERE = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=glb)
objs = list(sc.objects); arm = next(o for o in objs if o.type == "ARMATURE")
for o in objs:
    if o.name.startswith("Icosphere"): o.hide_render = True
_hp = os.path.join(HERE, "긴머리.py"); _hs = {"__file__": _hp}; exec(open(_hp, encoding="utf-8").read(), _hs)
HAIR = _hs["add_long_hair"](glb, [o for o in objs if o.type == "MESH" and not o.name.startswith("Icosphere")], arm)
_sk = {}; exec(open(os.path.join(HERE, "피부실감.py"), encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], _sk)
if opt("--눈IOR"): _sk["EYE_GLOSS"]["겉막IOR"] = float(opt("--눈IOR"))
if opt("--눈겉막"): _sk["EYE_GLOSS"]["겉막세기"] = float(opt("--눈겉막"))
_sk["apply_all"](glb, mats={m for o in objs if o.type == "MESH" for m in o.data.materials if m})
bpy.context.view_layer.update()
hb = arm.matrix_world @ arm.pose.bones["head"].head if "head" in arm.pose.bones else Vector((0, 0, 1.5))
c = Vector((hb.x, hb.y, hb.z - 0.08))
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.93, 0.93, 0.93, 1); bg.inputs[1].default_value = 0.6
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(opt("--샘플", "32")); sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 560, 760
try: sc.view_settings.view_transform = 'AgX'
except Exception: pass
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85
for nm, loc, en, sz in (("key", (-1.6, -2.4, 2.2), 140, 1.5), ("fill", (2.0, -1.8, 1.7), 45, 2.0), ("rim", (0.8, 2.6, 2.3), 80, 1.2), ("rim2", (-1.2, 2.4, 2.0), 50, 1.2), ("backfill", (0, 3.0, 1.6), 120, 2.5)):
    Lo = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "AREA")); Lo.data.energy = en; Lo.data.size = sz; Lo.location = Vector(loc) + Vector((0, 0, c.z - 1.4))
    Lo.rotation_euler = (c - Lo.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(Lo)
t_ = math.radians(float(opt("--각도", "35"))); r = 1.45
if "--얼굴" in a: r = float(opt("--거리", "0.55")); c.z += 0.10                            # 얼굴 가까이(눈·입 확인용)
VID = "--영상" in a      # --영상 [--초 2]: 이어지는 움직임을 24fps mp4 로 (영상 규칙: 가장 가까워도 무릎~머리가 다 나오게, 사용자 2026-12-10)
if VID: sc.render.resolution_x, sc.render.resolution_y = 540, 720
if VID and "--얼굴" not in a:                                        # --영상 --얼굴 이면 얼굴 가까이(사용자 2026-12-10 얼굴 가까이 촬영 허용)
    kz = min((arm.matrix_world @ pb.head).z for pb in arm.pose.bones if any(k in pb.name.lower() for k in ("lowerleg", "shin", "calf", "knee"))) if any(any(k in pb.name.lower() for k in ("lowerleg", "shin", "calf", "knee")) for pb in arm.pose.bones) else hb.z * 0.3
    top = hb.z + 0.22; c = Vector((hb.x, hb.y, (kz - 0.05 + top) / 2)); cam.data.lens = 50
    r = ((top - kz + 0.15) / 2) / math.tan(math.atan(18 / 50))
cam.location = c + Vector((-math.sin(t_) * r, -math.cos(t_) * r, 0.03)); cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
W = Vector(tuple(float(x) for x in opt("--바람", "0.10,0.10,0").split(",")))
N = int(opt("--장", "6")); blink = int(opt("--깜빡", "3"))
keys = [o.data.shape_keys.key_blocks["Blink"] for o in objs if o.type == "MESH" and o.data.shape_keys and "Blink" in o.data.shape_keys.key_blocks]
os.makedirs(outdir, exist_ok=True); files = []
FPS = 24
if VID: N = int(float(opt("--초", "2")) * FPS)
for i in range(N):
    if VID:                                                               # 바람이 2.5초마다 셌다 약했다(부드럽게), 1초쯤 한 번 깜빡(0.15초)
        tt = i / FPS; s = 0.55 + 0.45 * math.sin(2 * math.pi * tt / 2.5); bv = max(0.0, 1 - abs(tt - 1.0) / 0.075)
    else: tt = i * 0.4; s = 0.3 + 0.7 * (0.5 + 0.5 * math.sin(i * 1.3)); bv = 1.0 if i == blink else 0.0
    if HAIR is not None: _hs["blow"](HAIR, W * s, t=tt, lift=0.2, flutter=0.35)
    for k in keys: k.value = bv
    bpy.context.view_layer.update()
    fp = os.path.join(outdir, f"바람_{i}.png"); sc.render.filepath = fp; bpy.ops.render.render(write_still=True); files.append(fp); print("찍음", fp, "세기", round(s, 2), flush=True)
if VID:
    import subprocess
    mp = os.path.join(outdir, "바람시험.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(outdir, "바람_%d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", mp], check=True)
    print("영상", mp); sys.exit(0)
from PIL import Image
ims = [Image.open(f).convert("RGB") for f in files]; w, h = ims[0].size; cols = 3; rows = (N + cols - 1) // cols
sheet = Image.new("RGB", (w * cols, h * rows), "white")
for i, im in enumerate(ims): sheet.paste(im, ((i % cols) * w, (i // cols) * h))
sheet.save(os.path.join(outdir, "바람시험_모음.jpg"), quality=90); print("모음", os.path.join(outdir, "바람시험_모음.jpg"))
