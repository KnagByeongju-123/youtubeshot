"""Infinigen 재료로 짓는 '숲속 오솔길' 배경 (사용자 2026-12-08 'Infinigen 으로 숲속배경' → '오솔길도 넣어줘')

왜 직접 짓나: Infinigen 의 통째 생성(generate_nature)은 지형·카메라가 무작위라 오솔길을 넣을 수 없고,
  작은 서버(메모리 15GB)에서는 나무마다 모양이 달라 메모리가 넘침 → Infinigen 의 나무·덤불·고사리·바위·버섯 생성기로
  재료만 몇 개 만들고(generate_individual_assets), 이 파일이 그것을 '모음 복제(collection instance)'로 여러 번 심음
  (같은 모양은 메모리를 한 번만 씀).

  · 땅: 완만한 흙 언덕, 숲 바닥(Poly Haven forrest_ground_01, CC0) + 오솔길 흙(brown_mud_leaves_01, CC0)을
        길 가운데에서 가장자리로 섞음(가장자리는 들쭉날쭉). 길은 살짝 파여 있음
  · 길: 폭 약 1.6m, 카메라 앞에서 숲 깊이(+Y)로 완만하게 굽이침 (xc)
  · 나무: 길 양쪽 2.5m 밖부터 빽빽이, 덤불·고사리는 길 가장자리를 따라, 바위·버섯은 드문드문
  · 빛: 해 낮게(아침), 나뭇잎 사이로 빛줄기, 옅은 안개(--안개)

무대로 쓰기(바이올린_오르빗샷.py --무대 숲길): STAGE_ARGV 를 넣어 exec 하면 카메라·인물·렌더 없이 숲만 짓고,
  인물이 설 길 위 자리(--인물y)가 원점(0,0,0)·길이 +Y 로 이어지게 옮김 (인물 정면 = -Y)

사용(인피니젠 실행 환경):
  .infinigen_venv/bin/python 실사3D/인피니젠숲길.py --재료 output/infinigen_재료 --결과 out.png [--크기 960x540] [--샘플 128]
     [--blend 숲길.blend] [--씨앗 1] [--안개] [--미리보기]
재료 폴더 = generate_individual_assets 결과(<공장이름>/.../*.blend)
"""
import argparse, glob, math, os, random, sys
import bpy
import numpy as np
from mathutils import Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_ns = {"__file__": os.path.join(HERE, "해안도로무대.py")}
exec(open(os.path.join(HERE, "해안도로무대.py"), encoding="utf-8").read().split("\ndef build(")[0], _ns)
fetch = _ns["fetch"]

ap = argparse.ArgumentParser()
ap.add_argument("--재료", required=True)
ap.add_argument("--결과", default="")
ap.add_argument("--크기", default="960x540")
ap.add_argument("--샘플", type=int, default=128)
ap.add_argument("--blend", default="")
ap.add_argument("--씨앗", type=int, default=1)
ap.add_argument("--안개", type=float, nargs="?", const=0.02, default=0.0, help="숲 안개 짙기(기본 0.02 ≈ 50m 앞이 흐려짐)")
ap.add_argument("--인물", default="", help="길 위에 세울 인물 GLB (예: models/glb/여자아나운서10_바이올린.glb — 자세·바이올린·활 포함)")
ap.add_argument("--인물y", type=float, default=5.0, help="인물이 설 길 위 자리(카메라는 y=-2)")
ap.add_argument("--인물방위", type=float, default=20.0, help="0 = 카메라를 정면으로 봄, + = 인물 왼쪽으로 돌림(도)")
ap.add_argument("--렌즈", type=float, default=24.0, help="카메라 렌즈 mm (인물이 있으면 35 권장)")
ap.add_argument("--조명", default="아침", choices=["아침", "노을"], help="아침(기본) | 노을 = 낮은 주황 해가 길 끝(인물 뒤)에서 비춤")
ap.add_argument("--미리보기", action="store_true", help="재료 대신 상자로 빠르게 배치만 확인")
STAGE = globals().get("STAGE_ARGV") is not None
a = ap.parse_args(STAGE_ARGV if STAGE else (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]))

rng = random.Random(a.씨앗)
PW = 0.8                      # 길 반폭(m)
Y0, Y1 = -8.0, 90.0           # 땅 앞뒤 범위
XW = 26.0                     # 땅 좌우 반폭


def xc(y):                    # 길 가운데 x: 카메라 근처는 곧게, 멀어질수록 굽이침
    return 2.2 * math.sin(y / 13.0) * min(1.0, max(0.0, y) / 10.0) ** 1.4


def height(x, y):             # 땅 높이: 완만한 언덕 + 길 양옆으로 살짝 올라감 + 길은 파임
    h = 0.9 * noise.noise(Vector((x / 18.0, y / 18.0, 0.3))) + 0.25 * noise.noise(Vector((x / 5.0, y / 5.0, 1.7)))
    dx = abs(x - xc(y))
    h += 0.012 * max(0.0, dx - 2.0) ** 1.5                  # 양옆 비탈
    h -= 0.07 * max(0.0, 1.0 - dx / (PW + 0.4))            # 길 파임
    return h


def path_mask(x, y):          # 1 = 길 흙, 0 = 숲 바닥 (가장자리 들쭉날쭉)
    dx = abs(x - xc(y)) + 0.35 * noise.noise(Vector((x * 0.9, y * 0.9, 5.0)))
    return max(0.0, min(1.0, (PW + 0.25 - dx) / 0.5))


# ── 장면 비우기 (무대로 쓸 땐 부르는 쪽 장면에 그대로 지음)
if not STAGE:
    bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
BEFORE = {o.name for o in sc.objects}


def tex_nodes(nt, name, size, vec):
    f = fetch(name)
    out = {}
    for key, cs in (("diff", "sRGB"), ("rough", "Non-Color"), ("nor", "Non-Color")):
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(f[key], check_existing=True)
        t.image.colorspace_settings.name = cs; nt.links.new(vec, t.inputs["Vector"]); out[key] = t
    return out


def ground_mat():
    m = bpy.data.materials.new("숲바닥_길"); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links
    bs = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    mf = N.new("ShaderNodeMapping"); mf.inputs["Scale"].default_value = (1 / 2.5,) * 3; L.new(tc.outputs["Object"], mf.inputs["Vector"])
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / 2.0,) * 3; L.new(tc.outputs["Object"], mp.inputs["Vector"])
    fo = tex_nodes(nt, "forrest_ground_01", 2.5, mf.outputs["Vector"])
    pa = tex_nodes(nt, "brown_mud_leaves_01", 2.0, mp.outputs["Vector"])
    attr = N.new("ShaderNodeAttribute"); attr.attribute_name = "길"
    mixc = N.new("ShaderNodeMix"); mixc.data_type = "RGBA"
    L.new(attr.outputs["Fac"], mixc.inputs["Factor"]); L.new(fo["diff"].outputs["Color"], mixc.inputs[6]); L.new(pa["diff"].outputs["Color"], mixc.inputs[7])
    L.new(mixc.outputs[2], bs.inputs["Base Color"])
    mixr = N.new("ShaderNodeMix"); mixr.data_type = "FLOAT"
    L.new(attr.outputs["Fac"], mixr.inputs["Factor"]); L.new(fo["rough"].outputs["Color"], mixr.inputs[2]); L.new(pa["rough"].outputs["Color"], mixr.inputs[3])
    L.new(mixr.outputs[0], bs.inputs["Roughness"])
    mixn = N.new("ShaderNodeMix"); mixn.data_type = "RGBA"
    L.new(attr.outputs["Fac"], mixn.inputs["Factor"]); L.new(fo["nor"].outputs["Color"], mixn.inputs[6]); L.new(pa["nor"].outputs["Color"], mixn.inputs[7])
    nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.0
    L.new(mixn.outputs[2], nm.inputs["Color"]); L.new(nm.outputs["Normal"], bs.inputs["Normal"])
    return m


def build_ground():
    # 카메라 가까이는 촘촘히(0.2m), 멀면 성기게 — y 간격을 점점 넓힘
    ys, y, st = [], Y0, 0.2
    while y <= Y1:
        ys.append(y); st = 0.2 if y < 15 else (0.4 if y < 40 else 0.8); y += st
    nx = int(2 * XW / 0.25) + 1
    xs = np.linspace(-XW, XW, nx)
    verts, cols, faces = [], [], []
    for j, yy in enumerate(ys):
        for xx in xs:
            x = xx + xc(yy)
            verts.append((x, yy, height(x, yy))); cols.append(path_mask(x, yy))
    for j in range(len(ys) - 1):
        for i in range(nx - 1):
            p = j * nx + i; faces.append((p, p + 1, p + nx + 1, p + nx))
    me = bpy.data.meshes.new("땅"); me.from_pydata(verts, [], faces); me.update()
    for p in me.polygons: p.use_smooth = True
    at = me.attributes.new("길", "FLOAT", "POINT"); at.data.foreach_set("value", cols)
    o = bpy.data.objects.new("땅", me); sc.collection.objects.link(o); me.materials.append(ground_mat())
    return o


ground = build_ground()


# ── Infinigen 재료 불러오기 → 종류별 모음(collection) 목록
def load_assets(kind):
    cols = []
    if a.미리보기:
        return cols
    files = sorted(glob.glob(os.path.join(a.재료, kind, "**", "*.blend"), recursive=True))
    for i, f in enumerate(files):
        with bpy.data.libraries.load(f, link=False) as (src, dst):
            dst.objects = list(src.objects)
        col = bpy.data.collections.new(f"{kind}_{i}")
        # 재료 본체(<공장>(번호).spawn_asset(…), 부모 없음)와 그 자식만 — 같은 파일의 바닥판(Grid)·카메라·
        # 잔가지·꽃 원본(원점에 놓인 'assets:' 모음)은 넣지 않음 (원본은 노드가 알아서 불러 씀)
        roots = [o for o in dst.objects if o is not None and o.parent is None and o.name.startswith(kind + "(") and "spawn_asset" in o.name]
        objs = []
        def walk(o):
            objs.append(o)
            for ch in o.children:
                walk(ch)
        for o in roots:
            walk(o)
        for o in objs:
            col.objects.link(o)
        if not objs:
            continue
        # 재료의 '밑동' 가운데를 원점에 오게(instance_offset): 맨 아래 0.4m 점들의 가운데
        #   (잎·가지가 한쪽으로 뻗은 나무는 전체 가운데로 잡으면 줄기가 길 위에 섬)
        pts = []
        for o in objs:
            if o.type == "MESH" and o.parent is None and not o.hide_render and len(o.data.vertices):
                v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
                m = np.array(o.matrix_world); v = v @ m[:3, :3].T + m[:3, 3]; pts.append(v)
        if pts:
            v = np.concatenate(pts); zmin, zmax = v[:, 2].min(), v[:, 2].max()
            base = v[v[:, 2] < zmin + 0.4]
            col.instance_offset = (float(base[:, 0].mean()), float(base[:, 1].mean()), float(zmin))
            col["높이"] = float(zmax - zmin)
        cols.append(col)
        print("재료", kind, i, len(objs), "개 물체, 높이", round(col.get("높이", 0), 2), flush=True)
    return cols


KINDS = {k: load_assets(k) for k in ("TreeFactory", "BushFactory", "FernFactory", "BoulderFactory", "MushroomFactory", "GrassTuftFactory")}


def box_col(name, size, col):     # 미리보기용 대역
    c = bpy.data.collections.new(name)
    me = bpy.data.meshes.new(name); s = size
    me.from_pydata([(-s[0], -s[1], 0), (s[0], -s[1], 0), (s[0], s[1], 0), (-s[0], s[1], 0),
                    (-s[0], -s[1], s[2]), (s[0], -s[1], s[2]), (s[0], s[1], s[2]), (-s[0], s[1], s[2])], [],
                   [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    o = bpy.data.objects.new(name, me); c.objects.link(o)
    m = bpy.data.materials.new(name); m.diffuse_color = (*col, 1); m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*col, 1); me.materials.append(m)
    return [c]


if a.미리보기:
    KINDS = {"TreeFactory": box_col("나무", (0.3, 0.3, 12), (0.3, 0.2, 0.1)), "BushFactory": box_col("덤불", (0.6, 0.6, 1.0), (0.1, 0.4, 0.1)),
             "FernFactory": box_col("고사리", (0.3, 0.3, 0.5), (0.2, 0.6, 0.2)), "BoulderFactory": box_col("바위", (0.5, 0.4, 0.4), (0.5, 0.5, 0.5)),
             "MushroomFactory": box_col("버섯", (0.05, 0.05, 0.1), (0.8, 0.7, 0.6))}

holder = bpy.data.collections.new("심은것"); sc.collection.children.link(holder)
placed = []   # (x, y, 반경)


def free(x, y, r):
    return all((x - px) ** 2 + (y - py) ** 2 > (r + pr) ** 2 for px, py, pr in placed)


def plant(kind, x, y, r, scale=(0.8, 1.2), tilt=0.0, fit_h=None):
    cols = KINDS.get(kind) or []
    if not cols or not free(x, y, r):
        return False
    col = rng.choice(cols)
    e = bpy.data.objects.new(f"{kind}_심음", None); e.instance_type = "COLLECTION"; e.instance_collection = col
    s = rng.uniform(*scale)
    if fit_h and col.get("높이", 0) > 0:          # 원하는 높이에 맞춤 (재료마다 크기가 제각각)
        s *= fit_h / col["높이"]
    e.scale = (s, s, s)
    e.location = (x, y, height(x, y) - 0.05)
    e.rotation_euler = (rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt), rng.uniform(0, 2 * math.pi))
    holder.objects.link(e); placed.append((x, y, r)); return True


# 나무: 길 양쪽, 카메라 바로 앞 시야는 비움
for _ in range(4000):
    y = rng.uniform(Y0 + 2, Y1 - 5); side = rng.choice((-1, 1))
    dx = 3.0 + rng.expovariate(1 / 6.0)
    if dx > XW - 2: continue
    x = xc(y) + side * dx
    if y < 4 and dx < 4.5: continue
    if STAGE and y < 1.5 and dx < 8: continue   # 무대: 카메라(크레인·드론, 숲 y -6~-2)가 나뭇가지 속에 들어가지 않게
    plant("TreeFactory", x, y, 1.6, scale=(0.85, 1.15), fit_h=rng.uniform(11, 17))
# 덤불: 길 가장자리 따라
for _ in range(1500):
    y = rng.uniform(-1, Y1 - 10); side = rng.choice((-1, 1)); dx = rng.uniform(PW + 0.9, 7)
    plant("BushFactory", xc(y) + side * dx, y, 0.8, fit_h=rng.uniform(0.7, 1.6))
# 고사리: 길 바로 옆에 많이
for _ in range(2500):
    y = rng.uniform(-1, 50); side = rng.choice((-1, 1)); dx = rng.uniform(PW + 0.7, 5)
    plant("FernFactory", xc(y) + side * dx, y, 0.35, fit_h=rng.uniform(0.4, 0.9))
# 풀: 길 가장자리에 촘촘히(길 위 가장자리까지 살짝), 숲 바닥에도
for _ in range(6000):
    y = rng.uniform(-2, 45); side = rng.choice((-1, 1)); dx = rng.uniform(PW - 0.1, 3.5) if rng.random() < 0.7 else rng.uniform(3.5, 12)
    plant("GrassTuftFactory", xc(y) + side * dx, y, 0.12, fit_h=rng.uniform(0.15, 0.35))
# 바위·버섯: 드문드문
for _ in range(60):
    y = rng.uniform(1, 60); side = rng.choice((-1, 1)); dx = rng.uniform(PW + 0.5, 10)
    plant("BoulderFactory", xc(y) + side * dx, y, 0.7, tilt=0.2, fit_h=rng.uniform(0.3, 1.0))
for _ in range(80):
    y = rng.uniform(0, 25); side = rng.choice((-1, 1)); dx = rng.uniform(PW + 0.2, 3)
    plant("MushroomFactory", xc(y) + side * dx, y, 0.1, fit_h=rng.uniform(0.06, 0.14))
from collections import Counter
print("심음", Counter(o.name.split("_")[0] for o in holder.objects), flush=True)

if STAGE:   # 인물이 설 자리 발밑 풀·고사리 치움 (인물은 부르는 쪽이 세움)
    for e in list(holder.objects):
        if (Vector(e.location[:2]) - Vector((xc(a.인물y), a.인물y))).length < 0.6:
            bpy.data.objects.remove(e)

# ── 인물(사용자 2026-12-08 '여자모델10번 바이올린연주를 배치'): GLB(자세 그대로)를 길 가운데에 세움, 발바닥 = 땅
if a.인물 and not STAGE:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(a.인물))
    new = [o for o in bpy.data.objects if o not in before]
    for o in [o for o in new if o.name.startswith("Icosphere")]:   # GLB 에 딸려 온 지름 2m 공(발밑이 검게 보였음) — 인물·바이올린 아님
        new.remove(o); bpy.data.objects.remove(o)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    zmin = 1e9
    for o in new:
        if o.type == "MESH":
            ev = o.evaluated_get(dg); me = ev.to_mesh()
            for v in me.vertices:
                zmin = min(zmin, (o.matrix_world @ v.co).z)
            ev.to_mesh_clear()
    root = bpy.data.objects.new("인물자리", None); sc.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    px = xc(a.인물y)
    ahead = Vector((xc(a.인물y - 1.0) - px, -1.0, 0))      # 카메라 쪽(길 따라 -Y)
    yaw = math.atan2(ahead.x, -ahead.y) + math.radians(a.인물방위)   # GLB 를 불러오면 정면이 -Y → 회전 θ 뒤 정면 (sinθ, -cosθ)
    root.location = (px, a.인물y, height(px, a.인물y) - zmin + 0.01)
    root.rotation_euler = (0, 0, yaw)
    # 인물 발밑 풀·고사리는 치움
    for e in list(holder.objects):
        if (Vector(e.location[:2]) - Vector((px, a.인물y))).length < 0.6:
            bpy.data.objects.remove(e)
    # 피부 실감·혈색(기타샷·오르빗샷과 같은 규칙): <모델>.혈색.json 이 있으면
    base = os.path.basename(a.인물).split("_")[0].replace(".glb", "")
    gl = os.path.join(HERE, "..", "models", "glb", base + ".glb")
    try:
        _sk = {}; exec(open(os.path.join(HERE, "피부실감.py"), encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], _sk)
        _mt = {m for o in new if o.type == "MESH" for m in o.data.materials if m}
        if base in _sk["AUTO_MODELS"]:
            _sk["apply_all"](gl, mats=_mt)
            print("피부 실감 입힘", base, flush=True)
        else: _sk["apply_eye_gloss"](_mt)   # 눈알 반사는 모든 모델 기본
    except Exception as ex:
        print("피부 실감 건너뜀:", ex, flush=True)
    print("인물", base, "자리", tuple(round(v, 2) for v in root.location), "물체", len(new), flush=True)

# ── 하늘·해
wd = bpy.data.worlds.new("하늘"); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree
sky = nt.nodes.new("ShaderNodeTexSky")
try: sky.sky_type = "NISHITA"                 # 블렌더 4.x
except TypeError: sky.sky_type = "MULTIPLE_SCATTERING"   # 블렌더 5.0 에서 바뀐 이름
sky.sun_elevation = math.radians(22); sky.sun_rotation = math.radians(200)
DUST = "dust_density" if hasattr(sky, "dust_density") else "aerosol_density"   # 5.0 에서 이름 바뀜
sky.air_density = 1.0; setattr(sky, DUST, 2.0)
nt.links.new(sky.outputs["Color"], nt.nodes["Background"].inputs["Color"]); nt.nodes["Background"].inputs["Strength"].default_value = 0.35
sun = bpy.data.objects.new("해", bpy.data.lights.new("해", "SUN")); sc.collection.objects.link(sun)
sun.data.energy = 3.5; sun.data.color = (1.0, 0.88, 0.7); sun.data.angle = math.radians(1.5)
sun.rotation_euler = (math.radians(90 - 22), 0, math.radians(200 - 180 + 90))
if a.조명 == "노을":   # 저녁노을(사용자 2026-12-08 '조명은 저녁노을이 나을까?'): 해 높이 7°, 길 끝 오른쪽에서 역광, 주황빛, 하늘 어둡게
    el, az = math.radians(12), math.radians(18)               # az = 길 방향(+Y)에서 오른쪽으로
    d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))   # 땅 → 해
    sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sun.data.energy = 9.0; sun.data.color = (1.0, 0.45, 0.15); sun.data.angle = math.radians(2.5)
    sky.sun_elevation = el; sky.sun_rotation = math.atan2(d.x, d.y); setattr(sky, DUST, 5.0)
    nt.nodes["Background"].inputs["Strength"].default_value = 0.9
if a.안개 > 0:   # 숲 안개 — 숲을 감싼 큰 상자 안에만 (세상 전체에 넣으면 먼 해빛까지 막혀 새까매짐). 렌더 2~3배 느려짐
    bpy.ops.mesh.primitive_cube_add(size=1)
    fog = bpy.context.active_object; fog.name = "안개"
    fog.scale = (2 * XW + 10, (Y1 - Y0) + 20, 24); fog.location = (0, (Y0 + Y1) / 2, 9)
    fm = bpy.data.materials.new("안개"); fm.use_nodes = True; fn = fm.node_tree; fn.nodes.remove(fn.nodes["Principled BSDF"])
    vs = fn.nodes.new("ShaderNodeVolumePrincipled"); vs.inputs["Density"].default_value = a.안개
    vs.inputs["Anisotropy"].default_value = 0.45     # 해 쪽으로 빛이 번짐(빛줄기)
    vs.inputs["Color"].default_value = (0.9, 0.93, 0.97, 1) if a.조명 != "노을" else (1.0, 0.85, 0.7, 1)
    fn.links.new(vs.outputs["Volume"], fn.nodes["Material Output"].inputs["Volume"]); fog.data.materials.append(fm)
    sc.cycles.volume_step_rate = 4.0; sc.cycles.volume_max_steps = 256

if not STAGE:
    # ── 카메라: 길 위 눈높이, 길 따라 앞을 봄
    cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam); sc.camera = cam
    cy = -2.0; cam.location = (xc(cy), cy, height(xc(cy), cy) + 1.65)
    look = Vector((xc(18), 18, height(xc(18), 18) + 1.4))
    if a.인물:   # 인물이 화면 가운데 조금 아래, 뒤로 길이 이어지게
        ly = a.인물y + 3; look = Vector((xc(ly), ly, height(xc(ly), ly) + 0.95))   # 인물 전신이 화면 가운데, 머리 위로 숲
    cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = a.렌즈; cam.data.clip_end = 300
if a.조명 == "노을":
    if a.인물 or STAGE:   # 노을 인물 조명: 뒤 오른쪽 위에서 주황 윤곽빛(머리·어깨 테두리) + 카메라 쪽에서 분홍빛 은은한 앞빛
        px, py = xc(a.인물y), a.인물y; gz = height(px, py)
        for nm, loc, col, w, size in (("윤곽빛", (px + 1.6, py + 2.6, gz + 2.4), (1.0, 0.5, 0.2), 260, 1.2),
                                      ("앞빛", (px - 0.8, py - 3.0, gz + 1.7), (1.0, 0.72, 0.62), 70, 2.5)):
            L_ = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "AREA")); sc.collection.objects.link(L_)
            L_.data.energy = w; L_.data.color = col; L_.data.size = size; L_.location = loc
            L_.rotation_euler = (Vector((px, py, gz + 1.2)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

if not STAGE:
    # ── 렌더
    W, H = (int(v) for v in a.크기.split("x"))
    r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
    sc.cycles.device = "CPU"; sc.cycles.samples = a.샘플; sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 16
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = 0.3
    r.image_settings.file_format = "PNG"; r.filepath = os.path.abspath(a.결과)
    if a.blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))
    bpy.ops.render.render(write_still=True)
    print("완성", r.filepath, flush=True)
else:   # 무대: 인물 자리를 원점으로
    P0 = Vector((xc(a.인물y), a.인물y, height(xc(a.인물y), a.인물y)))
    for o in sc.objects:
        if o.parent is None and o.name not in BEFORE and o.type != "CAMERA":
            o.location = o.location - P0
    print("숲길 무대: 인물 자리", tuple(round(v, 2) for v in P0), "→ 원점", flush=True)
