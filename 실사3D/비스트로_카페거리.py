# 비스트로 건축자재로 지은 간단한 카페 거리 (사용자 2026-12-13 '간단한 카페거리배경은 만들수있겠어')
# 건물 몸통(상자)은 코드로, 겉면은 비스트로 재질(회벽·벽돌·돌바닥·지붕), 창틀·문·덧문·차양·의자·탁자·가로등·화분·스쿠터는 비스트로 부품 그대로.
# 비스트로 = CC BY 4.0 → 수익 영상 가능, 설명란 "배경: Amazon Lumberyard Bistro (NVIDIA ORCA, CC BY 4.0)"
# 사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/비스트로_카페거리.py -- <결과.png>
#        [--크기 960x540] [--샘플 64] [--시간 낮|노을] [--저장 <파일.blend>]
import bpy, bmesh, sys, math, random
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]
OUT = A[0]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
BUSK = '--버스킹' in A   # 버스킹 노천카페 거리(사용자 2026-12-13 '버스킹할만한 노천카페거리도'): 양쪽 테라스·줄전구·가운데 공연 자리, 해 진 직후
W, H = map(int, opt('--크기', '960x540').split('x')); SAMP = int(opt('--샘플', '64')); TIME = opt('--시간', '노을')
LIB = '실사3D/비스트로/비스트로_건축자재.blend'
random.seed(3)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

PARTS = ['의자_001', '탁자_001', '가로등_002', '화분_001', '사이프러스_001', '스쿠터_001', '간판_003', '등_001', '차양_003',
         '문_008', '문_009', '창틀_012', '창틀_007', '쓰레기통_001', '볼라드_001', '회양목_001', '회양목_002',
         '줄전구_002', '줄전구_008', '줄전구_011', '줄전구_012', '쇠_086', '바닥_008']
MATS = ['MASTER_Concrete_Plaster', 'MASTER_Brick_Large_White', 'MASTER_Concrete_Yellow', 'Plaster', 'MASTER_Concrete_Smooth',
        'Pavement_Cobblestone_02', 'Pavement_Ground_Wet', 'Pavement_Curbstones', 'MASTER_Roofing_Shingle_Grey', 'MASTER_Roofing_Metal_01', 'MASTER_Brick_Small_Red']
with bpy.data.libraries.load(LIB, link=False) as (src, dst):
    dst.objects = [n for n in PARTS if n in src.objects]
    dst.materials = [m for m in MATS if m in src.materials]
P = {o.name: o for o in dst.objects}; M = {m.name: m for m in dst.materials}
print('불러옴', len(P), len(M))

def straighten(o):
    """비스트로에서 비스듬히 놓였던 부품을 반듯하게: 바닥 사각형이 가장 작아지는 방향으로 돌리고, 얇은 쪽을 y(앞뒤)로"""
    me = o.data; vs = [v.co.copy() for v in me.vertices]
    best = (1e9, 0)
    for d in range(0, 180):
        a = math.radians(d); c, s = math.cos(a), math.sin(a)
        xs = [c * p.x - s * p.y for p in vs]; ys = [s * p.x + c * p.y for p in vs]
        ar = (max(xs) - min(xs)) * (max(ys) - min(ys))
        if ar < best[0]: best = (ar, a)
    R = Matrix.Rotation(best[1], 4, 'Z'); me.transform(R)
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]
    if (max(xs) - min(xs)) < (max(ys) - min(ys)): me.transform(Matrix.Rotation(math.pi / 2, 4, 'Z'))
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    me.transform(Matrix.Translation(Vector((-(min(xs) + max(xs)) / 2, -(min(ys) + max(ys)) / 2, -min(zs)))))
    me.update()
for n in ('차양_003', '문_008', '문_009', '창틀_012', '창틀_007', '간판_003', '스쿠터_001', '줄전구_008', '줄전구_011', '줄전구_012', '쇠_086'):
    if n in P: straighten(P[n])

def put(name, loc, rot=0.0, size=None, s=1.0):
    if name not in P: return None
    o = P[name].copy(); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (0, 0, rot)
    if size:  # 목표 크기(가로, 깊이, 높이) — None 인 칸은 비율대로
        d = P[name].dimensions; f = [size[i] / d[i] if size[i] and d[i] > 1e-4 else None for i in range(3)]
        g = next(x for x in f if x); o.scale = tuple(x if x else g for x in f)
    else: o.scale = (s, s, s)
    return o

def box(name, mn, mx, mat, tile=3.0):
    """상자 + 겉면 그림 좌표(면마다 평평하게 펴서 tile m 마다 한 번)"""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((mn[i] + (v.co[i] + 0.5) * (mx[i] - mn[i]) for i in range(3)))
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i])); u, w = [(1, 2), (0, 2), (0, 1)][ax]
        for l in f.loops: l[uv].uv = (l.vert.co[u] / tile, l.vert.co[w] / tile)
    bm.to_mesh(me); bm.free(); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o

def flat_mat(name, col, rough=0.5, metal=0.0, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 0.9
    return m
GLASS = flat_mat('창유리', (0.02, 0.025, 0.03), 0.05, 0.3)
SHOP = flat_mat('가게안', (0.15, 0.08, 0.04), 0.6, emit=(1.0, 0.62, 0.3))
TRIM = flat_mat('처마띠', (0.85, 0.82, 0.76), 0.7)
IRON = flat_mat('쇠난간', (0.02, 0.02, 0.02), 0.4, 0.8)

# ── 길: 차도(돌바닥) 6m + 양쪽 인도 3m(0.15m 높음) + 연석
L = 60.0; Y0 = -6
box('차도', (-3, Y0, -0.1), (3, L, 0), M.get('Pavement_Cobblestone_02'), 2.0)
for s_ in (-1, 1):
    x0, x1 = (3, 6.2) if s_ > 0 else (-6.2, -3)
    box('인도', (x0, Y0, -0.1), (x1, L, 0.15), M.get('Pavement_Ground_Wet'), 2.5)
    xc = 3 if s_ > 0 else -3
    box('연석', (xc - 0.15, Y0, -0.1), (xc + 0.15, L, 0.16), M.get('Pavement_Curbstones'), 1.0)

# ── 건물: 양쪽에 폭 6~8m·높이 4~5층 건물을 붙여 세움, 1층은 가게(큰 창 + 문), 위층은 창 + 덧문 + 쇠난간
WALLS = ['MASTER_Concrete_Plaster', 'MASTER_Brick_Large_White', 'MASTER_Concrete_Yellow', 'Plaster', 'MASTER_Concrete_Smooth']
FL = 3.3
def building(side, y0, w, floors, wall, cafe=False):
    xf = 6.2 * side                       # 앞면 x
    xb = xf + 9 * side
    mn = (min(xf, xb), y0, 0.15); mx = (max(xf, xb), y0 + w, 0.15 + FL * floors + 0.6)
    box('건물', mn, mx, M.get(wall) or TRIM, 3.0)
    rot = -math.pi / 2 if side > 0 else math.pi / 2    # 부품 앞(-y)이 거리 쪽을 보게
    fx = xf - 0.03 * side                 # 벽 바로 앞
    # 처마띠·지붕
    box('처마띠', (min(xf - 0.35 * side, xf), y0, mx[2] - 0.6), (max(xf - 0.35 * side, xf), y0 + w, mx[2] - 0.3), TRIM, 1.0)
    rf = box('지붕', (min(xf, xb), y0, mx[2]), (max(xf, xb), y0 + w, mx[2] + 2.2), M.get('MASTER_Roofing_Shingle_Grey') or TRIM, 2.0)
    # 지붕 앞쪽을 비스듬히(망사르드)
    for v in rf.data.vertices:
        if v.co.z > mx[2] + 1 and abs(v.co.x - xf) < 0.01: v.co.x -= 1.6 * side * -1
    # 1층 가게
    n = max(1, int(w // 3.2))
    for i in range(n):
        yc = y0 + (i + 0.5) * w / n
        if cafe or i % 2 == 0:
            box('진열창', (min(fx, fx - 0.04 * side), yc - 1.1, 0.5), (max(fx, fx - 0.04 * side), yc + 1.1, 3.0), SHOP if (cafe or random.random() < 0.35) else GLASS, 1.0)
            put('창틀_012', (fx - 0.06 * side, yc, 0.45), rot, size=(2.35, 0.12, 2.7))
        else:
            put('문_009' if i % 4 == 1 else '문_008', (fx - 0.05 * side, yc, 0.15), rot, size=(1.3, 0.15, 2.6))
    # 위층 창
    for f in range(1, floors):
        z = 0.15 + FL * f
        for i in range(n):
            yc = y0 + (i + 0.5) * w / n
            box('창', (min(fx, fx - 0.04 * side), yc - 0.6, z + 0.55), (max(fx, fx - 0.04 * side), yc + 0.6, z + 2.55), GLASS, 1.0)
            put('창틀_012', (fx - 0.06 * side, yc, z + 0.5), rot, size=(1.3, 0.1, 2.1))
            for dy in (-0.95, 0.95):
                put('창틀_007', (fx - 0.06 * side, yc + dy, z + 0.55), rot, size=(0.62, 0.06, 2.0))
            if f == 2 or (f == 1 and i % 2 == 0):   # 쇠난간 발코니
                box('발코니', (min(fx, fx - 0.7 * side), yc - 0.9, z + 0.35), (max(fx, fx - 0.7 * side), yc + 0.9, z + 0.45), TRIM, 1.0)
                put('쇠_086', (fx - 0.69 * side, yc, z + 0.45), rot, size=(1.8, None, 0.95))
    if cafe:
        # 차양(가게 위) + 테라스 의자·탁자 + 등
        put('차양_003', (fx - 1.2 * side, y0 + w / 2, 3.05), rot, size=(w - 0.6, 2.5, 1.0))
        for i in range(3):
            yc = y0 + 1.6 + i * (w - 3.2) / 2
            tx = fx - 1.9 * side
            put('탁자_001', (tx, yc, 0.15))
            put('의자_001', (tx, yc - 0.75, 0.15), 0)
            put('의자_001', (tx, yc + 0.75, 0.15), math.pi)
        put('간판_003', (fx - 2.6 * side, y0 - 0.2, 0.15), rot)
        put('화분_001', (fx - 0.45 * side, y0 + 0.4, 0.15)); put('회양목_002', (fx - 0.45 * side, y0 + 0.4, 0.5), s=0.6)
        put('화분_001', (fx - 0.45 * side, y0 + w - 0.4, 0.15)); put('회양목_002', (fx - 0.45 * side, y0 + w - 0.4, 0.5), s=0.6)

y = Y0
for k, side in enumerate((1, -1)):
    y = Y0
    i = 0
    while y < L - 4:
        w = random.choice([6.5, 7.0, 7.5, 8.0])
        cafe = (side > 0 and i == 1) or (BUSK and i in (1, 2))
        building(side, y, w, random.choice([4, 5, 5, 6]), WALLS[(i * 2 + k) % len(WALLS)], cafe)
        y += w; i += 1

# 길 끝을 막는 붉은 벽돌 건물 — 1층 가운데 문, 위층 창틀(부품) (사용자 2026-12-13 '앞쪽 막는것은 벽돌등으로 · 문이있는 벽돌건물')
box('끝건물', (-16, L - 1, 0), (16, L + 8, 17.5), M.get('MASTER_Brick_Small_Red') or TRIM, 1.5)
box('끝처마', (-16, L - 1.35, 16.9), (16, L - 1, 17.3), TRIM, 1.0)
for xx in (-1.0, 1.0):
    put('문_008', (xx * 0.8, L - 1.06, 0.0), 0, size=(1.6, 0.15, 2.8))
put('등_001', (-2.2, L - 1.25, 2.6)); put('등_001', (2.2, L - 1.25, 2.6))
for xx in (-12, -8, -4.5, 4.5, 8, 12):
    box('끝진열창', (xx - 1.1, L - 1.04, 0.5), (xx + 1.1, L - 1.0, 3.0), SHOP if abs(xx) < 6 else GLASS, 1.0)
    put('창틀_012', (xx, L - 1.06, 0.45), 0, size=(2.35, 0.12, 2.7))
for f in range(1, 5):
    for xx in range(-14, 15, 3):
        box('끝창', (xx - 0.6, L - 1.04, 0.7 + FL * f), (xx + 0.6, L - 1.0, 2.7 + FL * f), GLASS, 1.0)
        put('창틀_012', (xx, L - 1.06, 0.65 + FL * f), 0, size=(1.3, 0.1, 2.1))
        for dy in (-0.95, 0.95): put('창틀_007', (xx + dy, L - 1.06, 0.7 + FL * f), 0, size=(0.62, 0.06, 2.0))
# 다른 가게 몇 곳도 불 켜진 진열창
# 가로등·볼라드·사이프러스·스쿠터
for yy in range(0, int(L), 12):
    for side in (1, -1):
        put('가로등_002', (3.45 * side, yy + (6 if side < 0 else 0), 0.15), 0 if side > 0 else math.pi)
for yy in (2, 4, 18, 20):
    put('볼라드_001', (-3.4, yy, 0.15))
put('사이프러스_001', (5.6, 5.6 + 0.6, 0.15), s=0.9)
if not BUSK: put('스쿠터_001', (-2.2, 4.5, 0.0), math.radians(80))
if BUSK:
    # 공연 자리: 길 가운데 둥근 돌판 + 둘레 화분, 그 위로 줄전구
    put('바닥_008', (0, 13, 0.0), size=(3.2, 3.2, None))
    for a_ in (0.7, 2.45):
        for sgn in (1, -1):
            put('화분_001', (sgn * 1.9 * math.cos(a_), 13 - 1.9 * math.sin(a_), 0.0)); put('회양목_002', (sgn * 1.9 * math.cos(a_), 13 - 1.9 * math.sin(a_), 0.35), s=0.55)
    # 줄전구: 비스트로 전선(줄전구_008·011·012)을 길 폭에 맞춰 걸고, 전선 위 점마다 비스트로 전구(줄전구_002)
    for j, yy in enumerate(range(2, 34, 4)):
        wn = ('줄전구_008', '줄전구_011', '줄전구_012')[j % 3]
        wo = put(wn, (0, yy, 4.5), 0, size=(12.2, None, None))
        if wo is None: continue
        bpy.context.view_layer.update()
        pts = sorted((wo.matrix_world @ v.co for v in wo.data.vertices), key=lambda p: p.x)
        nx = -5.8
        for p_ in pts:
            if p_.x >= nx:
                put('줄전구_002', (p_.x, p_.y, p_.z - 0.13), 0, s=1.4); nx = p_.x + 0.55
    for m in bpy.data.materials:
        if 'StringLights' in m.name and 'Emissive' in m.name and m.node_tree:
            for n_ in m.node_tree.nodes:
                if n_.type == 'BSDF_PRINCIPLED': n_.inputs['Emission Strength'].default_value = max(8, n_.inputs['Emission Strength'].default_value)
                if n_.type == 'EMISSION': n_.inputs['Strength'].default_value = max(8, n_.inputs['Strength'].default_value)
    # 공연 자리를 비춰 주는 따뜻한 빛
    pl = bpy.data.objects.new('공연빛', bpy.data.lights.new('공연빛', 'AREA')); sc.collection.objects.link(pl)
    pl.data.energy = 900; pl.data.size = 3; pl.data.color = (1, 0.75, 0.5); pl.location = (0, 13, 6.5)
put('쓰레기통_001', (-3.6, 10.0, 0.15))

# ── 빛·하늘·카메라
w = bpy.data.worlds.new('하늘'); sc.world = w; w.use_nodes = True; N = w.node_tree.nodes
sky = N.new('ShaderNodeTexSky')
try: sky.sky_type = 'NISHITA'
except Exception: pass
el, az = (2, 300) if BUSK else ((9, 300) if TIME == '노을' else (38, 220))
try: sky.sun_elevation = math.radians(el); sky.sun_rotation = math.radians(az)
except Exception: pass
w.node_tree.links.new(sky.outputs['Color'], N['Background'].inputs['Color']); N['Background'].inputs['Strength'].default_value = 0.3
sun = bpy.data.objects.new('해', bpy.data.lights.new('해', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = (1.2 if BUSK else 3.0) if TIME == '노을' else 4.0; sun.data.color = (1, 0.72, 0.48) if TIME == '노을' else (1, 0.95, 0.88)
sun.data.angle = math.radians(1.5); sun.rotation_euler = (math.radians(90 - el), 0, math.radians(az))
cam = bpy.data.objects.new('카메라', bpy.data.cameras.new('카메라')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = float(opt('--렌즈', '24')); cam.location = (-1.6, -5.5, 1.65) if not BUSK else (-0.6, 2.0, 1.7)
cam.rotation_euler = ((Vector((3.0, 26, 3.0)) if not BUSK else Vector((0.4, 20, 2.6))) - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMP; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'AgX'
sc.render.filepath = OUT
if '--저장' in A: bpy.ops.wm.save_as_mainfile(filepath=opt('--저장', ''))
bpy.ops.render.render(write_still=True)
print('완료', OUT)
