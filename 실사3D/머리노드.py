"""블렌더 기본 머리 노드(Procedural Hair Node Assets, 블렌더에 들어 있음 — 무료·오픈소스)로 가닥 머리 결을 다듬고 사진을 찍음
   (사용자 2026-12-11 '머리스타일 만드는 오픈소스' → '블렌더 머리 노드로 긴 생머리 샘플')
   바탕 가닥은 머리바람.py --저장 으로 심은 것(이름 LongHair, 블렌더 머리카락 곡선). 그 위에 노드를 차례로 얹음:
     ① Smooth Hair Curves  — 가닥을 매끈하게 폄(생머리)
     ② Clump Hair Curves   — 이웃 가닥을 몇 올씩 모아 머리 '결'(다발)이 보이게
     ③ Frizz Hair Curves   — 끝 쪽에 아주 작은 잔머리
     ④ Set Hair Curve Profile — 뿌리 굵고 끝 가늘게
   사용(저장소 맨 위에서): .bpy_venv/bin/python -I 실사3D/머리노드.py -- <가닥.blend> <결과폴더> <이름>
       [--펴기 0.6] [--뭉침 0.45] [--뭉침거리 0.008] [--끝퍼짐 0.003] [--잔머리 0.0015] [--굵기 0.00030]
       [--뷰 0,1,4 (0 앞·1 반측면·2 왼옆·3 오른옆·4 뒤)] [--샘플 32] [--저장 <결과.blend>]"""
import bpy, sys, os, math, mathutils

a = sys.argv[sys.argv.index("--") + 1:]
src, outdir, name = a[0], a[1], a[2]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
os.makedirs(outdir, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=src)
sc = bpy.context.scene
hair = next(o for o in bpy.data.objects if o.type == "CURVES")
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")

ASSET = os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles", "assets", "nodes", "procedural_hair_node_assets.blend")
STACK = [("Smooth Hair Curves", {"Amount": float(opt("--펴기", "0.6")), "Iterations": 8, "Preserve Length": True}),
         ("Clump Hair Curves", {"Factor": float(opt("--뭉침", "0.45")), "Shape": 0.6, "Tip Spread": float(opt("--끝퍼짐", "0.003")),
                                "Guide Distance": float(opt("--뭉침거리", "0.008")), "Existing Guide Map": False, "Preserve Length": True, "Seed": 3}),
         ("Frizz Hair Curves", {"Factor": 0.12, "Distance": float(opt("--잔머리", "0.0015")), "Shape": 0.85, "Seed": 5, "Cumulative Offset": False}),   # 누적하면 끝이 수 cm 흩날려 잔털 구름이 생겼음
         ("Set Hair Curve Profile", {"Replace Radius": True, "Radius": float(opt("--굵기", "0.00030")), "Shape": 0.6})]
with bpy.data.libraries.load(ASSET) as (s_, d_): d_.node_groups = [n for n, _ in STACK if n not in bpy.data.node_groups]
for gname, vals in STACK:
    g = bpy.data.node_groups[gname]
    m = hair.modifiers.new(gname, "NODES"); m.node_group = g
    ids = {it.name: it.identifier for it in g.interface.items_tree if it.item_type == "SOCKET" and it.in_out == "INPUT"}
    for k, v in vals.items():
        if k in ids: m[ids[k]] = v
    print("노드:", gname, vals)
if opt("--저장"):
    bpy.ops.wm.save_as_mainfile(filepath=opt("--저장")); print("저장", opt("--저장"))

# 사진: 머리바람.py 와 같은 조명·카메라(밝은 회색 바탕, AgX, 주광·보조광·윤곽광 다섯, 85mm 상반신 1.45m)
for o in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")]: bpy.data.objects.remove(o)
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "32")); sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 560, 760
try: sc.view_settings.view_transform = "AgX"
except Exception: pass
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.93, 0.93, 0.93, 1); bg.inputs[1].default_value = 0.6
bpy.context.view_layer.update()
hb = next(b for b in ("Head", "head") if b in arm.pose.bones)
hc = arm.matrix_world @ arm.pose.bones[hb].head
c = mathutils.Vector((hc.x, hc.y, hc.z - 0.10))
for nm, loc, en, sz in (("key", (-1.6, -2.4, 2.2), 140, 1.5), ("fill", (2.0, -1.8, 1.7), 45, 2.0), ("rim", (0.8, 2.6, 2.3), 80, 1.2), ("rim2", (-1.2, 2.4, 2.0), 50, 1.2), ("backfill", (0, 3.0, 1.6), 120, 2.5)):
    Lo = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "AREA")); Lo.data.energy = en; Lo.data.size = sz
    Lo.location = mathutils.Vector(loc) + mathutils.Vector((0, 0, c.z - 1.4)); Lo.rotation_euler = (c - Lo.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(Lo)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85
NAMES = {0: ("앞", 0), 1: ("반측면", 35), 2: ("왼옆", 90), 3: ("오른옆", -90), 4: ("뒤", 180)}
for k in [int(x) for x in opt("--뷰", "0,1,4").split(",")]:
    nm, az = NAMES[k]; t = math.radians(az); r = 1.45
    cam.location = c + mathutils.Vector((-math.sin(t) * r, -math.cos(t) * r, 0.03))
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    fp = os.path.join(outdir, f"{name}_{k}_{nm}.png"); sc.render.filepath = fp; bpy.ops.render.render(write_still=True); print("찍음", fp)
