# 유럽 광장 무대 (사용자 2026-12-14 '무대도 유럽거리 입체3D 건물들로' → '무대는 유럽광장 분위기') — 트로트 밴드 연주 영상의 진짜 3D 무대
# 비스트로 카페거리(실사3D/비스트로_카페거리.py)의 건물·부품을 네모난 광장 네 둘레에 세움: 돌바닥 광장(폭 ~24m) · 양옆 노천카페 테라스 ·
# 광장을 가로지르는 줄전구 · 가로등 · 앞쪽 왼편 둥근 분수 · 뒤쪽(밴드 뒤) 붉은 벽돌 큰 건물. 해 진 직후(푸른 하늘 + 따뜻한 불빛)
# 비스트로 = CC BY 4.0 → 수익 영상 가능, 설명란 "배경: Amazon Lumberyard Bistro (NVIDIA ORCA, CC BY 4.0)"
# 밴드 자리: 광장 가운데 뒤쪽, 연주자 무대 좌표 (x, y) 에 BAND_Y(6m) 를 더한 곳 — 밴드는 -Y(앞쪽 관객·카메라)를 봄
# 사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/유럽광장.py -- <결과.png> [--크기 960x540] [--샘플 32]
#        [--카메라 x,y,z,보는x,보는y,보는z,렌즈] [--저장 <광장.blend>] [--그림없음]
#   다른 도구에서 무대로: exec 로 불러 STAGE_ARGS 를 주면 장면만 짓고(카메라·찍기 없음) BAND_Y·광장빛 을 남김
import bpy, bmesh, sys, math, random, os
from mathutils import Vector, Matrix
A = list(STAGE_ARGS) if globals().get('STAGE_ARGS') is not None else sys.argv[sys.argv.index('--') + 1:]
OUT = A[0] if A else None
def opt(k, d): return A[A.index(k) + 1] if k in A else d
BUSK = '--버스킹' in A   # 버스킹 노천카페 거리(사용자 2026-12-13 '버스킹할만한 노천카페거리도'): 양쪽 테라스·줄전구·가운데 공연 자리, 해 진 직후
W, H = map(int, opt('--크기', '960x540').split('x')); SAMP = int(opt('--샘플', '64')); TIME = opt('--시간', '노을')
LIB = '실사3D/비스트로/비스트로_건축자재.blend'
random.seed(3)
if globals().get('STAGE_ARGS') is None: bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

PARTS = ['의자_001', '탁자_001', '가로등_002', '화분_001', '사이프러스_001', '스쿠터_001', '간판_003', '등_001', '차양_003',
         '문_008', '문_009', '창틀_012', '창틀_007', '쓰레기통_001', '볼라드_001', '회양목_001', '회양목_002',
         '줄전구_002', '줄전구_008', '줄전구_011', '줄전구_012', '쇠_086', '바닥_008',
         '벽돌_001', '벽돌_004', '벽돌_005', '회벽_001', '회벽_006']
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
for n in ('차양_003', '문_008', '문_009', '창틀_012', '창틀_007', '간판_003', '스쿠터_001', '줄전구_008', '줄전구_011', '줄전구_012', '쇠_086', '벽돌_001', '벽돌_004', '벽돌_005', '회벽_001', '회벽_006'):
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


WALLS = ['MASTER_Concrete_Plaster', 'MASTER_Brick_Large_White', 'MASTER_Concrete_Yellow', 'Plaster', 'MASTER_Concrete_Smooth']
FL = 3.3
UPPER = ['벽돌_004', '회벽_006', '회벽_001']   # 위층 벽 부품(창 구멍이 난 두 층짜리 벽) — 건물마다 돌아가며
def building(side, y0, w, floors, wall, cafe=False, k=0):
    """건물 앞면 = 비스트로 벽 부품을 건물 폭에 맞춰 늘여 쌓음 (사용자 2026-12-13 '건물도 비스트로 벽돌 벽 부품으로')
    1층: 민벽(벽돌_001) 앞에 진열창 틀·문 부품, 위층: 창 구멍 난 두 층 벽(벽돌_004·회벽_006·회벽_001), 창 구멍 뒤는 어두운 유리"""
    xf = XF * side
    rot = -math.pi / 2 if side > 0 else math.pi / 2
    fx = xf - 0.03 * side
    wx = xf + 0.12 * side                 # 벽 부품 가운데
    put('벽돌_001', (wx, y0 + w / 2, 0.15), rot, size=(w + 0.02, None, FL))
    up = UPPER[k % len(UPPER)]
    for f in range(1, floors, 2):
        put(up, (wx, y0 + w / 2, 0.15 + FL * f), rot, size=(w + 0.02, None, FL * 2))
    # 창 구멍 뒤 유리(하늘이 비치지 않게)
    gx = xf + 0.6 * side
    box('창뒤유리', (min(gx, gx + 0.02 * side), y0, 0.15 + FL), (max(gx, gx + 0.02 * side), y0 + w, 0.15 + FL * floors), GLASS, 1.0)
    # 1층 가게
    n = max(1, int(w // 3.2))
    for i in range(n):
        yc = y0 + (i + 0.5) * w / n
        if cafe or i % 2 == 0:
            box('진열창', (min(fx, fx - 0.04 * side), yc - 1.1, 0.5), (max(fx, fx - 0.04 * side), yc + 1.1, 3.0), SHOP if (cafe or random.random() < 0.35) else GLASS, 1.0)
            put('창틀_012', (fx - 0.06 * side, yc, 0.45), rot, size=(2.35, 0.12, 2.7))
        else:
            put('문_009' if i % 4 == 1 else '문_008', (fx - 0.05 * side, yc, 0.15), rot, size=(1.3, 0.15, 2.6))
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

STAGE = globals().get("STAGE_ARGS") is not None
BAND_Y = 6.0
def group(fn, R=None, T=(0, 0, 0)):
    """fn 이 만든 물체를 모아 (원점 둘레로) R 만큼 돌리고 T 만큼 옮김 — 같은 건물 줄을 광장 네 둘레에 돌려 세울 때"""
    before = set(sc.objects); fn(); new = [o for o in sc.objects if o not in before]
    bpy.context.view_layer.update()        # put() 이 놓은 자리를 matrix_world 에 먼저 반영(안 하면 원점 근처로 돌아가 광장 가운데 모였음)
    M_ = Matrix.Translation(T) @ (Matrix.Rotation(R, 4, 'Z') if R else Matrix.Identity(4))
    for o in new:
        if o.parent is None: o.matrix_world = M_ @ o.matrix_world
    return new

# ── 광장 바닥: 돌바닥(가운데) + 건물 앞 0.15m 높은 인도 띠
HX, HY0, HY1 = 12.0, -15.0, 15.0          # 광장 안쪽 크기: x ±12, y -15 ~ +15 (앞·뒤 건물 앞면)
box('광장', (-HX, HY0, -0.1), (HX, HY1, 0), M.get('Pavement_Cobblestone_02'), 2.0)
for s_ in (-1, 1):
    box('인도', (min(s_ * HX, s_ * (HX - 2.6)), HY0, -0.1), (max(s_ * HX, s_ * (HX - 2.6)), HY1, 0.15), M.get('Pavement_Ground_Wet'), 2.5)
    box('연석', (s_ * (HX - 2.6) - 0.15, HY0, -0.1), (s_ * (HX - 2.6) + 0.15, HY1, 0.16), M.get('Pavement_Curbstones'), 1.0)

# ── 건물 줄: 양옆(x = ±12, 1층 노천카페 몇 곳) + 뒤(y = +15, 밴드 뒤) + 앞(y = -15, 거꾸로 찍을 때)
XF = HX
def row(side, y_from, y_to, seed, cafes):
    random.seed(seed); y = y_from; i = 0
    while y < y_to - 3:
        w = min(random.choice([6.5, 7.0, 7.5, 8.0]), y_to - y)
        building(side, y, w, random.choice([4, 5, 5]), WALLS[(i * 2 + seed) % len(WALLS)], i in cafes, i + seed)
        y += w; i += 1
row(-1, HY0, HY1, 1, (1, 2)); row(1, HY0, HY1, 2, (1, 2))
XF = HY1                                   # 뒤 줄: 오른쪽 줄(side +1, x = 15)로 지어 +90° 돌림 → y = +15 에서 앞(-Y)을 봄
group(lambda: row(1, -HX, HX, 3, ()), math.pi / 2)
XF = -HY0                                  # 앞 줄: -90° 돌림 → y = -15 에서 뒤(+Y)를 봄
group(lambda: row(1, -HX, HX, 4, (1,)), -math.pi / 2)
for cx in (-1, 1):                         # 네 모서리 틈 메움(회벽 덩어리)
    for cy in (-1, 1):
        box('모서리', (min(cx * HX, cx * (HX + 4)), min(cy * HY1, cy * (HY1 + 4)), -0.1), (max(cx * HX, cx * (HX + 4)), max(cy * HY1, cy * (HY1 + 4)), 16.5), M.get('Plaster'), 3.0)

# ── 분수(앞쪽 왼편): 둥근 돌 물받이 + 물 + 가운데 기둥과 작은 접시
STONE = M.get('MASTER_Concrete_Smooth') or TRIM
WATER = flat_mat('분수물', (0.02, 0.05, 0.06), 0.02, 0.0); WATER.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 0.6
FX_, FY_ = -6.5, -6.0
def cyl(nm, c, r, h, m, v=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h, location=(c[0], c[1], c[2] + h / 2)); o = bpy.context.object; o.name = nm; o.data.materials.append(m)
    bpy.ops.object.shade_smooth(); return o
cyl('분수테', (FX_, FY_, 0), 2.2, 0.55, STONE); cyl('분수물', (FX_, FY_, 0), 2.0, 0.5, WATER)
cyl('분수기둥', (FX_, FY_, 0), 0.25, 1.6, STONE); cyl('분수접시', (FX_, FY_, 1.6), 0.8, 0.12, STONE); cyl('분수꼭대기', (FX_, FY_, 1.72), 0.12, 0.5, STONE)

# ── 가로등·화분·사이프러스
for xx in (-HX + 2.2, HX - 2.2):
    for yy in (-11, -3, 5, 12):
        put('가로등_002', (xx, yy, 0.15), 0 if xx > 0 else math.pi)
for xx, yy in ((-3.6, BAND_Y + 3.2), (3.6, BAND_Y + 3.2), (-9.4, 13.4), (9.4, 13.4)):
    put('화분_001', (xx, yy, 0.0)); put('회양목_002', (xx, yy, 0.35), s=0.6)
put('사이프러스_001', (HX - 1.0, 14.0, 0.15), s=0.9); put('사이프러스_001', (-HX + 1.0, 14.0, 0.15), s=0.9)

# ── 줄전구: 양옆 건물 사이를 가로질러 4m 마다(높이 5.5m), 전선 위 0.55m 마다 전구
for j, yy in enumerate(range(-12, 15, 4)):
    wn = ('줄전구_008', '줄전구_011', '줄전구_012')[j % 3]
    wo = put(wn, (0, yy, 5.5), 0, size=(2 * HX - 0.4, None, None))
    if wo is None: continue
    bpy.context.view_layer.update()
    pts = sorted((wo.matrix_world @ v.co for v in wo.data.vertices), key=lambda p: p.x); nx = -HX
    for p_ in pts:
        if p_.x >= nx: put('줄전구_002', (p_.x, p_.y, p_.z - 0.13), 0, s=1.4); nx = p_.x + 0.6
for m in bpy.data.materials:
    if 'StringLights' in m.name and 'Emissive' in m.name and m.node_tree:
        for n_ in m.node_tree.nodes:
            if n_.type == 'BSDF_PRINCIPLED': n_.inputs['Emission Strength'].default_value = max(8, n_.inputs['Emission Strength'].default_value)
            if n_.type == 'EMISSION': n_.inputs['Strength'].default_value = max(8, n_.inputs['Strength'].default_value)
SHOP.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.35   # 가게 진열창이 베이지 판처럼 밝게 떠 보였음(거리 샘플)

# ── 하늘·해(해 진 직후) + 밴드 위 따뜻한 빛
w_ = bpy.data.worlds.new('하늘'); sc.world = w_; w_.use_nodes = True; N_ = w_.node_tree.nodes
sky = N_.new('ShaderNodeTexSky')
try: sky.sky_type = 'NISHITA'
except Exception: pass
try: sky.sun_elevation = math.radians(2); sky.sun_rotation = math.radians(300)
except Exception: pass
w_.node_tree.links.new(sky.outputs['Color'], N_['Background'].inputs['Color']); N_['Background'].inputs['Strength'].default_value = float(opt('--하늘밝기', '0.3'))
sun = bpy.data.objects.new('해', bpy.data.lights.new('해', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 1.2; sun.data.color = (1, 0.72, 0.48); sun.data.angle = math.radians(1.5); sun.rotation_euler = (math.radians(88), 0, math.radians(300))
pl = bpy.data.objects.new('공연빛', bpy.data.lights.new('공연빛', 'AREA')); sc.collection.objects.link(pl)
pl.data.energy = 1200; pl.data.size = 4; pl.data.color = (1, 0.75, 0.5); pl.location = (0, BAND_Y + 1.0, 7.0)

if not STAGE:
    cam = bpy.data.objects.new('카메라', bpy.data.cameras.new('카메라')); sc.collection.objects.link(cam); sc.camera = cam
    cv = [float(v) for v in opt('--카메라', '0,-11,2.2,0,7,1.6,28').split(',')]
    cam.location = cv[:3]; cam.rotation_euler = (Vector(cv[3:6]) - Vector(cv[:3])).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = cv[6]
    sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMP; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'AgX'
    if '--저장' in A: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt('--저장', '')))
    if '--그림없음' not in A: sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('완료', OUT)
