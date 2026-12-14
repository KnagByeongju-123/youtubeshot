# 산미겔 건축자재로 지은 멕시코풍 안뜰 정원 (사용자 2026-12-13 '사진의 정원을 샘플로 만들어봐' — 아치 회랑 + 가운데 분수 + 화분)
# 부품: 산미겔(돌기둥·아치·분수·나무 들보·판자·기와·처마띠·문·아치문·매다는 등·나무 탁자·의자·화분),
#       비스트로(창 있는 벽 회벽_001·006, 쇠난간, 회양목 울타리, 담쟁이, 꽃 바구니, 사이프러스),
#       Poly Haven(CC0: 고사리·화분 식물·작은 나무·관목·자카란다 나무). 벽·바닥·천장 판만 상자 + 부품 재질.
# 출처: 산미겔 = Guillermo M. Leal Llaguno(San Miguel, CC BY 3.0), 비스트로 = Amazon Lumberyard(NVIDIA ORCA, CC BY 4.0), Poly Haven CC0
# 사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/산미겔_안뜰정원.py -- <결과.png>
#        [--크기 960x540] [--샘플 64] [--렌즈 18] [--저장 <파일.blend>] [--그리지않음]
# 저장판: 실사3D/안뜰정원/안뜰정원.blend (155MB 라 깃에 안 올림 → 새 서버에선 이 코드를 --저장 으로 돌려 다시 만듦, 사용자 2026-12-13 '정원으로 저장해두고 다음에 활용') — 카메라·해 포함, 열어서 바로 촬영
import bpy, bmesh, sys, math, random, glob
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]
OUT = A[0]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
W, H = map(int, opt('--크기', '960x540').split('x')); SAMP = int(opt('--샘플', '64'))
random.seed(5)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
P = {}

def load(lib, names):
    with bpy.data.libraries.load(lib, link=False) as (src, dst):
        dst.objects = [n for n in names if n in src.objects]
    for o in dst.objects: P[o.name] = o
load('실사3D/산미겔/산미겔_건축자재.blend',
     ['기둥_01', '아치_07', '분수_01', '거친나무_04', '지붕_01', '판석_01', '흙기와_01', '처마장식띠_01', '테라스장식띠_01',
      '문_01', '아치문_01', '매다는등_01', '나무탁자_01', '나무의자_01', '카페의자_네모_01', '화분_01', '화분_02', '화분_03',
      '화단_01', '흙벽_02', '벽_09', '벽_12', '벽_01', '난간기둥_01', '녹슨쇠_05', '녹슨쇠_04'])
load('실사3D/비스트로/비스트로_건축자재.blend',
     ['회벽_001', '회벽_006', '쇠_086', '회양목_004', '회양목_012', '담쟁이_002', '담쟁이_013', '꽃_002', '꽃_003', '꽃_004', '사이프러스_001', '등_001'])

def straighten(o):
    """비스듬히 놓였던 부품을 반듯하게: 바닥 사각형이 가장 작아지게 돌리고 얇은 쪽을 y 로, 원점은 바닥 가운데"""
    me = o.data; vs = [v.co.copy() for v in me.vertices]; best = (1e9, 0)
    for d in range(0, 180):
        a = math.radians(d); c, s = math.cos(a), math.sin(a)
        xs = [c * p.x - s * p.y for p in vs]; ys = [s * p.x + c * p.y for p in vs]
        ar = (max(xs) - min(xs)) * (max(ys) - min(ys))
        if ar < best[0]: best = (ar, a)
    me.transform(Matrix.Rotation(best[1], 4, 'Z'))
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]
    if (max(xs) - min(xs)) < (max(ys) - min(ys)): me.transform(Matrix.Rotation(math.pi / 2, 4, 'Z'))
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    me.transform(Matrix.Translation(Vector((-(min(xs) + max(xs)) / 2, -(min(ys) + max(ys)) / 2, -min(zs))))); me.update()
for n in ('회벽_001', '회벽_006', '쇠_086'): straighten(P[n])
with bpy.data.libraries.load('실사3D/비스트로/비스트로_건축자재.blend', link=False) as (src, dst):
    dst.materials = ['Pavement_Cobblestone_02']
COBBLE = dst.materials[0]

def ph(name, lod='LOD0'):
    """Poly Haven 모델 하나를 한 덩어리 부품으로 (LOD 가 있으면 한 단계만)"""
    if not glob.glob(f'models/polyhaven/{name}/{name}_1k.blend'):   # 새 서버: 없으면 받아 옴
        import subprocess; subprocess.run(['.supertonic_venv/bin/python', '-X', 'utf8', '실사3D/폴리헤이븐_받기.py', name, '1k'], check=True)
    f = glob.glob(f'models/polyhaven/{name}/{name}_1k.blend')[0]
    with bpy.data.libraries.load(f, link=False) as (src, dst): dst.objects = list(src.objects)
    ms = [o for o in dst.objects if o and o.type == 'MESH' and ('LOD' not in o.name or o.name.endswith(lod))]
    for o in ms: sc.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in ms: o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]; bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    vs = [v.co for v in o.data.vertices]
    c = Vector(((min(v.x for v in vs) + max(v.x for v in vs)) / 2, (min(v.y for v in vs) + max(v.y for v in vs)) / 2, min(v.z for v in vs)))
    o.data.transform(Matrix.Translation(-c)); sc.collection.objects.unlink(o); o.name = name; P[name] = o
for n in ('fern_02', 'potted_plant_01', 'potted_plant_02', 'tree_small_02', 'shrub_01'): ph(n)
print('불러옴', len(P))

def put(name, loc, rot=0.0, size=None, s=1.0):
    o = P[name].copy(); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (0, 0, rot)
    if size:
        d = P[name].dimensions; f = [size[i] / d[i] if size[i] and d[i] > 1e-4 else None for i in range(3)]
        g = next(x for x in f if x); o.scale = tuple(x if x else g for x in f)
    else: o.scale = (s, s, s)
    return o
def mat(part, i=0): return P[part].data.materials[i]
def tint(m, col, name):
    """부품 재질을 복사해 색만 곱함(파란 회벽 등)"""
    m = m.copy(); m.name = name
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); inp = b.inputs['Base Color']
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 1.0
    ia = next(i for i in mix.inputs if i.identifier == 'A_Color'); ib = next(i for i in mix.inputs if i.identifier == 'B_Color')
    oc = next(o for o in mix.outputs if o.identifier == 'Result_Color')
    bw = nt.nodes.new('ShaderNodeRGBToBW'); g = nt.nodes.new('ShaderNodeMath'); g.operation = 'MULTIPLY'; g.inputs[1].default_value = 1.7
    if inp.links: nt.links.new(inp.links[0].from_socket, bw.inputs[0]); nt.links.new(bw.outputs[0], g.inputs[0]); nt.links.new(g.outputs[0], ia)
    else: ia.default_value = inp.default_value
    ib.default_value = (*col, 1); nt.links.new(oc, inp); return m
def box(name, mn, mx, m, tile=2.0):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((mn[i] + (v.co[i] + 0.5) * (mx[i] - mn[i]) for i in range(3)))
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i])); u, w = [(1, 2), (0, 2), (0, 1)][ax]
        for l in f.loops: l[uv].uv = (l.vert.co[u] / tile, l.vert.co[w] / tile)
    bm.to_mesh(me); bm.free(); me.materials.append(m)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o

STONE = COBBLE; PEACH = mat('흙벽_02'); PLASTER = mat('벽_12'); WOOD = mat('지붕_01'); BEAM = mat('거친나무_04')
BLUE = tint(mat('흙벽_02'), (0.16, 0.34, 1.0), '파란회벽')
def rail(p0, p1, z, h=1.0):
    """쇠난간 = 산미겔 세로 쇠창살(녹슨쇠_05)을 12cm 마다 + 위 손잡이 띠(녹슨쇠_04)"""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; n = max(2, int(d.length / 0.12))
    rot = math.atan2(d.y, d.x)
    for i in range(n + 1):
        q = p0 + d * (i / n); put('녹슨쇠_05', (q.x, q.y, z), rot, size=(None, None, h))
    L_ = P['녹슨쇠_04'].dimensions.y; m = max(1, round(d.length / L_))
    for i in range(m):
        q = p0 + d * ((i + 0.5) / m); put('녹슨쇠_04', (q.x, q.y, z + h - 0.04), rot + math.pi / 2, size=(None, d.length / m, None))
PILLAR_H = P['기둥_01'].dimensions.z; ARCH_W = P['아치_07'].dimensions.x; ARCH_H = P['아치_07'].dimensions.z
TOP = PILLAR_H + ARCH_H      # 아치 위 = 1층 회랑 높이(약 4.8m)
SP = ARCH_W                  # 기둥 사이(가운데~가운데)

def arcade(axis, fixed, a0, n, wall, z0=0.0, ph_=PILLAR_H, wallmat=None):
    """기둥 n+1 개 + 아치 n 개를 한 줄로. axis='y' 면 x=fixed 에서 y 방향, 'x' 면 y=fixed 에서 x 방향"""
    sx = ph_ / PILLAR_H
    for i in range(n + 1):
        a = a0 + i * SP; loc = (fixed, a, z0) if axis == 'y' else (a, fixed, z0)
        put('기둥_01', loc, size=(None, None, ph_))
    for i in range(n):
        a = a0 + (i + 0.5) * SP; loc = (fixed, a, z0 + ph_) if axis == 'y' else (a, fixed, z0 + ph_)
        o = put('아치_07', loc, math.pi / 2 if axis == 'y' else 0.0)
        if wallmat: o.data = o.data.copy(); o.data.materials[0] = wallmat
    # 아치 위 벽띠 + 장식띠
    t = z0 + ph_ + ARCH_H; L_ = n * SP
    if axis == 'y': box('회랑띠', (fixed - 0.3, a0, t), (fixed + 0.3, a0 + L_, t + 0.5), wallmat or PEACH)
    else: box('회랑띠', (a0, fixed - 0.3, t), (a0 + L_, fixed + 0.3, t + 0.5), wallmat or PEACH)
    return t + 0.5

# ── 안뜰 크기: 가운데 마당 x -6~9, y 0~18 / 왼쪽·뒤·오른쪽 날개는 회랑
X0, X1, Y1 = -6.0, 9.0, 18.0
box('마당돌바닥', (-12, -6, -0.1), (14, 24, 0), STONE, 1.6)
# 가운데 단(두 계단) + 분수
cx, cy = 2.0, 9.5
box('단1', (cx - 3.4, cy - 3.4, 0), (cx + 3.4, cy + 3.4, 0.16), STONE, 1.6)
box('단2', (cx - 2.6, cy - 2.6, 0.16), (cx + 2.6, cy + 2.6, 0.32), STONE, 1.6)
put('분수_01', (cx, cy, 0.32), s=1.25)

# ── 왼쪽 날개: 1층 회랑(카메라가 그 안에 섬) + 나무 들보 천장 + 2층 창벽
n_l = 6; a0 = -3.0
t = arcade('y', X0, a0, n_l, None)
box('왼쪽뒷벽', (-11, -6, 0), (-10.6, 24, 9.5), PEACH, 3)
box('왼쪽천장판', (-10.6, -6, TOP - 0.05), (X0 + 0.3, a0 + n_l * SP, TOP + 0.05), WOOD, 1.2)
for k in range(int((a0 + n_l * SP + 6) / 0.55)):
    put('거친나무_04', (-8.15 + 0.0, -6 + k * 0.55, TOP - 0.2), math.pi / 2, size=(None, 4.6, 0.18))
box('왼쪽2층', (-10.6, -6, t), (X0 + 0.3, a0 + n_l * SP, t + 3.6), PEACH, 3)
for k in range(3):
    put('회벽_006', (X0 + 0.32, a0 + 3 + k * 6.0, t + 0.1), -math.pi / 2, size=(4.2, None, 3.4))
box('왼쪽지붕턱', (-10.6, -6, t + 3.6), (X0 + 0.5, a0 + n_l * SP, t + 3.9), PLASTER, 2)
# 회랑 안 문·등·탁자
for k, y in enumerate((1.0, 8.0, 14.0)):
    put('문_01' if k != 1 else '아치문_01', (-10.55, y, 0), 0.0)
for y in (0.5, 7.5, 14.5):
    put('매다는등_01', (-8.2, y, TOP - 2.55))
for y in (2.0, 9.5):
    put('나무탁자_01', (-8.4, y, 0), 0.2)
    put('카페의자_네모_01', (-8.4, y - 1.0, 0), 0.0); put('카페의자_네모_01', (-8.4, y + 1.0, 0), math.pi)

# ── 뒤 날개(y=18): 1층 회랑 + 2층 창(발코니)
n_b = 4; b0 = -4.6
t2 = arcade('x', Y1, b0, n_b, None)
box('뒤1층벽', (-11, Y1 + 3.6, 0), (X1, Y1 + 4.0, TOP), PEACH, 3)
box('뒤천장판', (b0, Y1 - 0.3, TOP - 0.05), (b0 + n_b * SP, Y1 + 3.6, TOP + 0.05), WOOD, 1.2)
for k in range(2): put('문_01', (b0 + 3 + k * 6, Y1 + 3.58, 0), math.pi / 2)
put('매다는등_01', (b0 + SP * 2, Y1 + 1.8, TOP - 2.55))
box('뒤2층', (b0, Y1 + 0.3, t2), (b0 + n_b * SP, Y1 + 4.0, t2 + 3.8), PEACH, 3)
for k in range(2):
    put('회벽_001', (b0 + 3.4 + k * 6.8, Y1 + 0.28, t2 + 0.1), 0.0, size=(4.6, None, 3.6))
    xm = b0 + 3.4 + k * 6.8; box('발코니판', (xm - 1.4, Y1 - 0.5, t2 - 0.12), (xm + 1.4, Y1 + 0.3, t2), PLASTER, 2)
    rail((xm - 1.35, Y1 - 0.45), (xm + 1.35, Y1 - 0.45), t2, 1.0)
box('뒤지붕턱', (b0, Y1 + 0.1, t2 + 3.8), (b0 + n_b * SP, Y1 + 4.0, t2 + 4.1), PLASTER, 2)
for k in range(int(n_b * SP / 1.45)): put('흙기와_01', (b0 + 0.7 + k * 1.45, Y1 + 2.2, t2 + 4.1), 0.0)

# ── 오른쪽 날개(x=9): 파란 2층 회랑(1층·2층 모두 아치) + 2층 쇠난간
n_r = 6; r0 = -1.0
t3 = arcade('y', X1, r0, n_r, None, wallmat=BLUE)
t4 = arcade('y', X1, r0, n_r, None, z0=t3, ph_=2.6, wallmat=BLUE)
box('오른쪽뒷벽', (X1 + 3.6, -6, 0), (X1 + 4.0, 24, t4 + 0.3), PEACH, 3)
box('오른쪽천장1', (X1 - 0.3, r0, TOP - 0.05), (X1 + 3.6, r0 + n_r * SP, TOP + 0.05), WOOD, 1.2)
box('오른쪽2층바닥', (X1 - 0.35, r0, t3 - 0.5), (X1 + 3.6, r0 + n_r * SP, t3), BLUE, 3)
box('오른쪽천장2', (X1 - 0.3, r0, t4 - 0.55), (X1 + 3.6, r0 + n_r * SP, t4 - 0.45), WOOD, 1.2)
box('오른쪽지붕턱', (X1 - 0.4, r0, t4), (X1 + 3.6, r0 + n_r * SP, t4 + 0.3), PLASTER, 2)
for i in range(n_r):
    yc = r0 + (i + 0.5) * SP; rail((X1, yc - SP / 2 + 0.36), (X1, yc + SP / 2 - 0.36), t3, 1.0)
    if i % 2 == 0: put('문_01', (X1 + 3.58, r0 + (i + 0.5) * SP, 0), 0.0)
for i in range(n_r):
    put('매다는등_01', (X1 + 1.8, r0 + (i + 0.5) * SP, TOP - 2.55))
    if i % 2: put('꽃_002', (X1 - 0.2, r0 + (i + 0.5) * SP, t3 + 0.9), math.pi / 2)

# ── 담쟁이·꽃이 기둥을 타고 오름
for loc in ((X0, a0 + SP * 2, 0), (X0, a0 + SP * 4, 0), (X1, r0 + SP * 2, 0), (b0 + SP, Y1, 0)):
    put('담쟁이_002', (loc[0] + 0.3, loc[1], 0), random.uniform(0, 6.28), size=(None, None, 6.0))

# ── 정원: 분수 둘레 울타리·화분·고사리·나무
for ang in (0.6, 2.2, 3.9, 5.4):
    put('회양목_004', (cx + 4.6 * math.cos(ang), cy + 4.6 * math.sin(ang), 0), ang + math.pi / 2, size=(3.0, None, 0.55))
put('tree_small_02', (-2.6, 12.5, 0), 0.4, s=1.3)
put('tree_small_02', (6.2, 14.5, 0), 2.1, s=1.5)
POTS = ['화분_01', '화분_02', '화분_03']
# 밴드 자리(--노을·--자리·--밴드): 연주자 둘레 2.3m 안엔 화분을 두지 않음
SPOTS = {'드럼': (2.0, 16.6), '건반': (-2.8, 6.0), '베이스': (7.6, 10.5), '일렉': (5.6, 3.6), '아코디언': (-0.6, 13.6)}
BAND = any(k in A for k in ('--노을', '--자리', '--밴드'))
def busy(x, y): return BAND and any((x - a) ** 2 + (y - b) ** 2 < 2.3 ** 2 for a, b in SPOTS.values())
for k in range(60):
    ang = random.uniform(0, 6.28); r = random.uniform(3.6, 7.5)
    x, y = cx + r * math.cos(ang), cy + r * math.sin(ang)
    if not (X0 + 0.8 < x < X1 - 0.8 and 0.5 < y < Y1 - 0.8) or busy(x, y): continue
    pot = random.choice(POTS); s_ = random.uniform(0.9, 1.5); put(pot, (x, y, 0), random.uniform(0, 6.28), s=s_)
    hz = P[pot].dimensions.z * s_
    plant = random.choice(['fern_02', 'potted_plant_02', 'shrub_01', 'fern_02', '꽃_004'])
    if plant == 'potted_plant_02': put(plant, (x, y, 0), random.uniform(0, 6.28), s=s_ * 1.3)
    else: put(plant, (x, y, hz * 0.85), random.uniform(0, 6.28), s=s_ * (0.9 if plant == 'fern_02' else 1.0))
# 앞쪽 화단: 카메라 앞 오른쪽 마당에 화분 무리(사진처럼 화분이 바닥을 채움)
for k in range(60):
    x, y = random.uniform(-4.5, 8.5), random.uniform(-1.5, 6.2)
    if (x - cx) ** 2 + (y - cy) ** 2 < 3.8 ** 2 or busy(x, y): continue
    pot = random.choice(POTS); s_ = random.uniform(1.0, 1.6); put(pot, (x, y, 0), random.uniform(0, 6.28), s=s_)
    hz = P[pot].dimensions.z * s_
    plant = random.choice(['fern_02', 'potted_plant_02', 'shrub_01', '꽃_004', 'fern_02'])
    if plant == 'potted_plant_02': put(plant, (x, y, 0), random.uniform(0, 6.28), s=s_ * 1.3)
    else: put(plant, (x, y, hz * 0.85), random.uniform(0, 6.28), s=s_)
for x, y, r in ((5.5, 3.0, 0.3), (-2.5, 4.5, 1.2), (7.0, 8.0, 0.0)):
    put('회양목_012', (x, y, 0), r, s=0.8)
put('담쟁이_013', (X1 + 3.3, 21.0, 0), math.pi, size=(None, None, 9.0))
put('담쟁이_002', (X1 + 3.4, 17.5, 0), 0.5, size=(None, None, 8.0))
# 회랑 기둥 아래 화분 줄
for i in range(0, n_l + 1, 1):
    y = a0 + i * SP + 0.6
    put('화분_01', (X0 + 0.7, y, 0), s=1.2); put('fern_02', (X0 + 0.7, y, 0.56), s=1.1)
put('potted_plant_01', (-4.6, -0.6, 0), s=1.4)
put('화단_01', (X1 - 1.2, 6.0, 0), math.pi / 2); put('shrub_01', (X1 - 1.2, 6.0, 0.5), s=2.5)

# ── 빛·하늘·카메라: 늦은 오후 따뜻한 햇빛
w = bpy.data.worlds.new('하늘'); sc.world = w; w.use_nodes = True; N = w.node_tree.nodes
sky = N.new('ShaderNodeTexSky')
try: sky.sky_type = 'NISHITA'
except Exception: pass
NOEUL = '--노을' in A   # 해 질 녘(사용자 2026-12-14 '저녁노을지는 때'): 낮은 주황 해 + 매다는 등 켬
el, az = (2.5, 250) if NOEUL else (32, 235)
try: sky.sun_elevation = math.radians(el); sky.sun_rotation = math.radians(az)
except Exception: pass
if NOEUL:
    for k, v in (('dust_density', 4.0), ('air_density', 1.6)):
        try: setattr(sky, k, v)
        except Exception: pass
w.node_tree.links.new(sky.outputs['Color'], N['Background'].inputs['Color']); N['Background'].inputs['Strength'].default_value = 0.35
sun = bpy.data.objects.new('해', bpy.data.lights.new('해', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.5; sun.data.color = (1, 0.88, 0.72); sun.data.angle = math.radians(1.5)
sun.rotation_euler = (math.radians(90 - el), 0, math.radians(az))
if NOEUL:
    N['Background'].inputs['Strength'].default_value = 0.6
    sun.data.energy = 4.0; sun.data.color = (1.0, 0.52, 0.26)
    bpy.context.view_layer.update()
    for o in list(sc.objects):   # 매다는 등마다 따뜻한 불빛
        if o.name.startswith('매다는등'):
            L = bpy.data.objects.new('등불', bpy.data.lights.new('등불', 'POINT')); sc.collection.objects.link(L)
            L.data.energy = 150; L.data.color = (1.0, 0.62, 0.3); L.data.shadow_soft_size = 0.15
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; L.location = sum(bb, Vector()) / 8 - Vector((0, 0, 0.3))
# 연주자 자리 표시(시험용, --자리): 키 1.65m 기둥
if '--자리' in A:
    for k, (x, y) in SPOTS.items():
        bpy.ops.mesh.primitive_cylinder_add(radius=0.25, depth=1.65, location=(x, y, 0.83))
        m = bpy.data.materials.new(k); m.diffuse_color = (0.9, 0.1, 0.1, 1); m.use_nodes = True
        m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.9, 0.08, 0.08, 1)
        bpy.context.object.data.materials.append(m)
cam = bpy.data.objects.new('카메라', bpy.data.cameras.new('카메라')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = float(opt('--렌즈', '18')); cam.location = (-7.2, -2.0, 1.6)
cam.rotation_euler = (Vector((7.0, 9.5, 2.9)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
if '--보기' in A:   # 카메라 자리·바라보는 곳 x,y,z,tx,ty,tz
    v = [float(t) for t in opt('--보기', '').split(',')]; cam.location = v[:3]
    cam.rotation_euler = (Vector(v[3:]) - cam.location).to_track_quat('-Z', 'Y').to_euler()
if '--위' in A:   # 위에서 내려다본 배치도(시험용)
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 30; cam.location = (1.5, 9, 40); cam.rotation_euler = (0, 0, 0)
    for o in list(sc.objects):
        if o.type == 'MESH' and o.location.z > 3.5 or any(k in o.name for k in ('천장', '2층', '지붕')): o.hide_render = True
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMP; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'AgX'
sc.render.filepath = OUT
if '--저장' in A:   # 겉면 그림까지 파일 안에 넣어 저장(다른 서버에서도 그대로 열림)
    try: bpy.ops.file.pack_all()
    except Exception as e: print('pack 실패', e)
    bpy.ops.wm.save_as_mainfile(filepath=opt('--저장', ''), compress=True)
    print('저장', opt('--저장', ''))
if '--그리지않음' in A: sys.exit(0)
bpy.ops.render.render(write_still=True)
print('완료', OUT)
