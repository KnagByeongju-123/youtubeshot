"""정원 안뜰 무대 (사용자 2026-12-14 '스폰자 정원 느낌' · '배경은 정원 안뜰' · '시간대는 저녁노을 지는 때' · '개인소장용')
   Crytek Sponza(오래된 궁전 안뜰: 두 층 아치 회랑·기둥·천 휘장, glTF 판 = Khronos glTF-Sample-Assets, CC BY 3.0 Frank Meinl/Crytek)를
   models/sponza/ 에 받아 불러오고, 안뜰을 정원으로 꾸밈 — 가운데 돌길은 그대로(연주자 자리), 양옆 기둥 줄 앞으로 꽃밭·덤불·풀 띠,
   회랑 안 화분·작은 나무, 길 위로 따뜻한 줄전구. 해 질 녘: 해는 안뜰 긴 쪽 끝(+x) 낮은 곳 → 위층 벽만 금빛, 바닥은 푸른 그늘 + 전구 불빛
   식물·물건 = Poly Haven(CC0) — models/polyhaven/<이름>/ 에 받아 둠
   좌표(블렌더): 안뜰 긴 쪽 = x(-11 ~ 10), 가운데 돌길 y 약 -0.6 ~ 1.2(가운데 0.3), 기둥 줄 y ≈ 2.1·-1.5, 바닥 z 0
   사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/정원안뜰.py -- <결과.png> [--크기 960x540] [--샘플 24]
         [--카메라 x,y,z,보는x,보는y,보는z,렌즈] [--저장 <안뜰.blend>] [--해높이 4] [--해방향 0]
   다른 도구에서 무대로: exec 할 때 STAGE_ARGS 를 주면 장면만 짓고 카메라·찍기는 하지 않음"""
import bpy, math, os, random, sys, json, urllib.request
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
STAGE = globals().get("STAGE_ARGS") is not None
a = list(STAGE_ARGS) if STAGE else sys.argv[sys.argv.index("--") + 1:]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
_o = urllib.request.build_opener(); _o.addheaders = [("User-Agent", "asset-fetcher/1.0")]; urllib.request.install_opener(_o)
if not STAGE: bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; rng = random.Random(5)

# ── 스폰자 받기·불러오기
SP = os.path.join(ROOT, "models", "sponza"); G = os.path.join(SP, "Sponza.gltf")
if not os.path.exists(G):
    os.makedirs(SP, exist_ok=True); B = "https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/Sponza/glTF/"
    urllib.request.urlretrieve(B + "Sponza.gltf", G); J = json.load(open(G))
    for u in [b["uri"] for b in J["buffers"]] + [i["uri"] for i in J["images"]]:
        if not os.path.exists(os.path.join(SP, u)): urllib.request.urlretrieve(B + u, os.path.join(SP, u))
    print("스폰자 받음")
before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=G)
SPONZA = [o for o in bpy.data.objects if o not in before]
for o in SPONZA:
    if o.type == "MESH": o.name = "무대_스폰자"          # '무대' 로 시작 → 연주자 층 찍을 때 트롯공통이 숨김

# ── Poly Haven 모델(1k blend) 받아 부품으로
PH = os.path.join(ROOT, "models", "polyhaven")
def api(p): return json.load(urllib.request.urlopen("https://api.polyhaven.com/" + p))
PART = {}
def part(name):
    if name in PART: return PART[name]
    d = os.path.join(PH, name); bl = [x for x in os.listdir(d) if x.endswith(".blend")] if os.path.isdir(d) else []
    if not bl:
        b = api(f"files/{name}")["blend"]["1k"]["blend"]; os.makedirs(d, exist_ok=True)
        urllib.request.urlretrieve(b["url"], os.path.join(d, os.path.basename(b["url"])))
        for k, v in b.get("include", {}).items():
            p = os.path.join(d, k); os.makedirs(os.path.dirname(p), exist_ok=True); urllib.request.urlretrieve(v["url"], p)
        bl = [os.path.basename(b["url"])]
    with bpy.data.libraries.load(os.path.join(d, bl[0]), link=False) as (src, dst): dst.objects = [n for n in src.objects]
    obs = [o for o in dst.objects if o is not None and o.type == "MESH"]
    for im in bpy.data.images:                       # 그림 경로: 받은 폴더 안에서 이름으로 찾음(상대 경로가 엉뚱한 곳을 가리켜 보라색이 났음)
        fp = bpy.path.abspath(im.filepath) if im.filepath else ""
        if fp and not os.path.exists(fp):
            hit = [os.path.join(r_, f_) for r_, _, fs_ in os.walk(d) for f_ in fs_ if f_ == os.path.basename(fp)]
            if hit: im.filepath = hit[0]; im.reload()
    for o in obs:                                    # 변형마다 옆으로 늘어놓은 파일 → 메시를 바닥 가운데로 옮김(안 하면 꽃이 길 위로 흩어졌음)
        me = o.data.copy(); o.data = me; vs = [v.co for v in me.vertices]
        if not vs: continue
        cx = (min(v.x for v in vs) + max(v.x for v in vs)) / 2; cy = (min(v.y for v in vs) + max(v.y for v in vs)) / 2; z0 = min(v.z for v in vs)
        for v in me.vertices: v.co -= V((cx, cy, z0))
        o.location = (0, 0, 0)
    PART[name] = obs; return obs
def put(name, loc, rot=None, s=1.0, pick=None):
    obs = part(name)
    if not obs: return
    srcs = [obs[pick % len(obs)]] if pick is not None else obs
    for o in srcs:
        c = o.copy(); sc.collection.objects.link(c); c.parent = None
        c.location = V(loc)
        c.rotation_euler = (o.rotation_euler.x, o.rotation_euler.y, (rot if rot is not None else rng.uniform(0, 6.283)))
        c.scale = tuple(v * s for v in o.scale)

# ── 정원: 기둥 줄 앞 꽃밭 띠(양옆, 폭 ~0.75m) — 덤불 + 꽃 + 풀, 길 쪽 가장자리는 낮은 회양목 줄
Y_IN = (1.30, -0.70)                  # 길 가장자리(꽃밭 시작) y
Y_OUT = (2.00, -1.40)                 # 기둥 줄 바로 앞
FLOWERS = ["flower_gazania", "flower_ursinia", "flower_heliophila", "periwinkle_plant"]
SHRUBS = ["shrub_01", "shrub_02", "shrub_03", "shrub_04"]
for k, (yi, yo) in enumerate(zip(Y_IN, Y_OUT)):
    sg = 1 if yo > yi else -1
    x = -10.3
    while x < 9.3:
        put(rng.choice(SHRUBS), (x, yo - sg * 0.22, 0), s=rng.uniform(0.32, 0.45), pick=rng.randrange(8))
        for j in range(4):
            put(rng.choice(FLOWERS), (x + rng.uniform(-0.45, 0.45), yi + sg * rng.uniform(0.08, 0.45), 0), s=rng.uniform(0.9, 1.3), pick=rng.randrange(8))
        put(rng.choice(["grass_medium_01", "grass_medium_02"]), (x + rng.uniform(-0.3, 0.3), yi + sg * 0.05, 0), s=rng.uniform(0.5, 0.75), pick=rng.randrange(8))
        x += rng.uniform(0.7, 0.95)
# 회랑 안: 기둥 사이 화분과 작은 나무
for xx in (-8.0, -4.2, -0.4, 3.4, 7.2):
    for yy in (3.3, -2.6):
        put(rng.choice(["potted_plant_01", "potted_plant_02", "potted_plant_04"]), (xx + rng.uniform(-0.3, 0.3), yy, 0), s=1.0, pick=0)
for xx, yy in ((-10.2, 3.6), (9.0, 3.6), (-10.2, -2.9), (9.0, -2.9)):
    put("tree_small_02", (xx, yy, 0), s=0.8)

# ── 줄전구: 길 위로 양옆 기둥 줄 사이를 가로질러(높이 3.6m, 가운데 30cm 처짐), 2.2m 마다
def mat_emit(nm, col, k):
    m = bpy.data.materials.new(nm); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = k; return m
BULB = mat_emit("전구", (1.0, 0.45, 0.12), float(opt("--전구", "6")))
WIRE = bpy.data.materials.new("전선"); WIRE.use_nodes = True; WIRE.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.028, segments=12, ring_count=8); BULB_ME = bpy.context.object.data; bpy.data.objects.remove(bpy.context.object)
BULB_ME.materials.append(BULB)
for xx in [x_ * 2.2 - 9.9 for x_ in range(10)]:
    pts = []
    for i in range(21):
        u = i / 20; y = Y_OUT[1] + (Y_OUT[0] - Y_OUT[1]) * u; z = 3.6 - 0.3 * 4 * u * (1 - u); pts.append((xx + 0.35 * (u - 0.5), y, z))
    cu = bpy.data.curves.new("전선", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.006; sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p_, q in zip(sp.points, pts): p_.co = (*q, 1)
    w = bpy.data.objects.new("전선", cu); sc.collection.objects.link(w); cu.materials.append(WIRE)
    for i in range(1, 20, 2):
        b = bpy.data.objects.new("전구", BULB_ME); sc.collection.objects.link(b); b.location = V(pts[i]) - V((0, 0, 0.06))

for xx in (-8.0, -4.0, 0.0, 4.0, 8.0):
    lp = bpy.data.objects.new("등불빛", bpy.data.lights.new("등불빛", "POINT")); sc.collection.objects.link(lp)
    lp.data.energy = float(opt("--등불빛", "120")); lp.data.color = (1.0, 0.55, 0.25); lp.data.shadow_soft_size = 0.4; lp.location = (xx, 0.3, 3.3)
# ── 해 질 녘 하늘·해 + 은은한 하늘빛(안뜰 아래는 푸른 그늘)
EL = float(opt("--해높이", "12")); AZ = float(opt("--해방향", "0"))   # 해방향 0 = 해가 +x 쪽 끝에서 비침(안뜰 길이 방향)
w_ = bpy.data.worlds.new("노을"); sc.world = w_; w_.use_nodes = True; N = w_.node_tree.nodes
sky = N.new("ShaderNodeTexSky")
try: sky.sky_type = "NISHITA"; sky.sun_elevation = math.radians(EL); sky.sun_rotation = math.radians(90 + AZ); sky.air_density = 2.5; sky.dust_density = 3.0
except Exception: pass
w_.node_tree.links.new(sky.outputs["Color"], N["Background"].inputs["Color"]); N["Background"].inputs["Strength"].default_value = float(opt("--하늘밝기", "0.9"))
sun = bpy.data.objects.new("노을해", bpy.data.lights.new("노을해", "SUN")); sc.collection.objects.link(sun)
sun.data.energy = float(opt("--해세기", "7")); sun.data.color = (1.0, 0.55, 0.28); sun.data.angle = math.radians(1.2)
sun.rotation_euler = (math.radians(90 - EL), 0, math.radians(90 + AZ))
fl = bpy.data.objects.new("하늘그늘빛", bpy.data.lights.new("하늘그늘빛", "AREA")); sc.collection.objects.link(fl)
fl.data.energy = float(opt("--그늘빛", "900")); fl.data.shape = "RECTANGLE"; fl.data.size = 20; fl.data.size_y = 4; fl.location = (-0.5, 0.3, 10.0); fl.data.color = (0.55, 0.65, 1.0)
sc.render.engine = "CYCLES"; sc.cycles.use_denoising = True
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(opt("--노출", "0.7"))

if not STAGE:
    W_, H_ = (int(v) for v in opt("--크기", "960x540").split("x")); sc.render.resolution_x, sc.render.resolution_y = W_, H_; sc.cycles.samples = int(opt("--샘플", "24"))
    cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam); sc.camera = cam
    if opt("--저장", ""): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--저장", "")))
    for k, cv in enumerate(opt("--카메라", "9.0,0.3,1.6,-8,0.3,1.8,20").split(";")):
        cv = [float(v) for v in cv.split(",")]
        cam.location = cv[:3]; cam.rotation_euler = (V(cv[3:6]) - V(cv[:3])).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = cv[6]
        out = a[0] if k == 0 else a[0].replace(".png", f"_{k}.png"); sc.render.filepath = out; bpy.ops.render.render(write_still=True); print("완료", out)
