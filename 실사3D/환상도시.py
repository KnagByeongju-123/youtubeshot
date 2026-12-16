# 환상 도시 한 조각 (사용자 2026-12-16 '건축자재로 환상도시 일부분을 만들어봐' · '깃허브에 조립부품있지않아?')
# 저장소 건축자재 = 비스트로(파리 건물 부품, CC BY 4.0 → 수익 영상 가능, 설명란 "배경: Amazon Lumberyard Bistro (NVIDIA ORCA, CC BY 4.0)")
#   건물 앞면 벽·창틀·문·지붕·굴뚝·가로등·등·화분·나무는 부품 그대로, 건물 몸통·축대·계단·땅만 상자 + 비스트로 겉면(코드로 빚지 않음)
#   + 떠 있는 섬 위 집(Poly Haven 이끼 바위 CC0), 공중에 뜬 등불, 보랏빛 저녁 하늘 + 은하수 사진(ESO/S. Brunier, CC BY 4.0) + 달 둘
# 모양: 광장에서 가운데 계단길이 세 층 언덕 마을을 지나 맨 위 시계탑으로 올라감 (시계: Poly Haven wall_clock CC0)
# 사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/환상도시.py -- <결과.png>
#        [--크기 960x540] [--샘플 48] [--렌즈 24] [--카메라 x,y,z,보는x,보는y,보는z] [--등불 40] [--안개 0.004] [--저장 <blend>]
import bpy, bmesh, sys, os, math, random, glob
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]
OUT = A[0]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
W, H = map(int, opt('--크기', '960x540').split('x')); SAMP = int(opt('--샘플', '48'))
LIB = '실사3D/비스트로/비스트로_건축자재.blend'
random.seed(int(opt('--씨앗', '5')))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

PARTS = ['벽돌_001', '벽돌_004', '벽돌_005', '회벽_001', '회벽_006', '문_008', '문_009', '창틀_012', '창틀_007',
         '지붕_008', '지붕_021', '지붕_020', '지붕_013', '지붕_006', '굴뚝_001', '굴뚝_003', '굴뚝_004',
         '가로등_002', '등_001', '사이프러스_001', '회양목_002', '화분_001', '바닥_008', '차양_003', '탁자_001', '의자_001',
         '담쟁이_001', '담쟁이_002', '담쟁이_003', '줄전구_002', '장식_012', '처마장식_001', '지붕_002']
MATS = ['MASTER_Concrete_Plaster', 'MASTER_Brick_Large_White', 'MASTER_Concrete_Yellow', 'Plaster', 'MASTER_Concrete_Smooth',
        'Pavement_Cobblestone_02', 'Pavement_Ground_Wet', 'Pavement_Curbstones', 'MASTER_Brick_Small_Red']
with bpy.data.libraries.load(LIB, link=False) as (src, dst):
    dst.objects = [n for n in PARTS if n in src.objects]
    dst.materials = [m for m in MATS if m in src.materials]
P = {o.name: o for o in dst.objects}; M = {m.name: m for m in dst.materials}
print('불러옴', len(P), len(M), '없음', [n for n in PARTS if n not in P])

def straighten(o):
    """비스듬히 놓였던 부품을 반듯하게(바닥 사각형이 가장 작은 방향, 얇은 쪽 = y), 원점 = 바닥 가운데 (비스트로_카페거리.py 와 같음)"""
    me = o.data; vs = [v.co.copy() for v in me.vertices]; best = (1e9, 0)
    for d in range(0, 180, 2):
        a = math.radians(d); c, s = math.cos(a), math.sin(a)
        xs = [c * p.x - s * p.y for p in vs]; ys = [s * p.x + c * p.y for p in vs]
        ar = (max(xs) - min(xs)) * (max(ys) - min(ys))
        if ar < best[0]: best = (ar, a)
    me.transform(Matrix.Rotation(best[1], 4, 'Z'))
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]
    if (max(xs) - min(xs)) < (max(ys) - min(ys)): me.transform(Matrix.Rotation(math.pi / 2, 4, 'Z'))
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    me.transform(Matrix.Translation(Vector((-(min(xs) + max(xs)) / 2, -(min(ys) + max(ys)) / 2, -min(zs))))); me.update()
for n in ('차양_003', '문_008', '문_009', '창틀_012', '창틀_007', '벽돌_001', '벽돌_004', '벽돌_005', '회벽_001', '회벽_006',
          '지붕_008', '지붕_021', '지붕_020', '지붕_013', '지붕_006', '담쟁이_001', '담쟁이_002', '담쟁이_003'):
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
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((mn[i] + (v.co[i] + 0.5) * (mx[i] - mn[i]) for i in range(3)))
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i])); u, w = [(1, 2), (0, 2), (0, 1)][ax]
        for l in f.loops: l[uv].uv = (l.vert.co[u] / tile, l.vert.co[w] / tile)
    bm.to_mesh(me); bm.free()
    if mat: me.materials.append(mat)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o

def flat_mat(name, col, rough=0.5, metal=0.0, emit=None, es=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = es
    return m
GLASS = flat_mat('창유리', (0.02, 0.025, 0.035), 0.05, 0.3)
# 불 켜진 창: 19세기 가스등·촛불처럼 어둑한 주황빛(하얗게 뜨지 않게), 가끔 보랏빛 마법 창
LIT = [flat_mat('불창1', (0.05, 0.03, 0.015), 0.6, emit=(1.0, 0.42, 0.12), es=0.3), flat_mat('불창2', (0.04, 0.03, 0.05), 0.6, emit=(0.6, 0.35, 1.0), es=0.3),
       flat_mat('불창3', (0.05, 0.035, 0.02), 0.6, emit=(1.0, 0.55, 0.22), es=0.22)]
STONE = M.get('Pavement_Curbstones'); COBBLE = M.get('Pavement_Cobblestone_02')
WALLS = [m for m in ('MASTER_Concrete_Plaster', 'MASTER_Brick_Large_White', 'MASTER_Concrete_Yellow', 'Plaster', 'MASTER_Concrete_Smooth') if m in M]
FL = 3.3
UPPER = ['벽돌_004', '회벽_006', '회벽_001']
ROOFS = ['지붕_008', '지붕_021', '지붕_020', '지붕_013']

def building(x0, w, yf, z0, floors, D=8.0, k=0, roof=None, shop=True, glow=None):
    """앞면이 -Y 를 보는 건물: 앞면 = 비스트로 벽 부품(1층 민벽 + 창 구멍 난 두 층 벽), 창 뒤 유리(불 켜진 창 섞음), 몸통 상자, 지붕·굴뚝 부품"""
    xc = x0 + w / 2; wy = yf + 0.12
    put('벽돌_001', (xc, wy, z0), 0, size=(w + 0.02, None, FL))
    up = UPPER[k % len(UPPER)]
    for f in range(1, floors, 2):
        put(up, (xc, wy, z0 + FL * f), 0, size=(w + 0.02, None, FL * 2))
        gm = glow or (random.choice(LIT) if random.random() < 0.45 else GLASS)
        box('창뒤', (x0, yf + 0.6, z0 + FL * f), (x0 + w, yf + 0.62, z0 + FL * (f + 2)), gm, 1.0)
    top = z0 + FL * (1 + 2 * ((floors - 1) // 2))
    box('몸통', (x0 + 0.02, yf + 0.63, z0), (x0 + w - 0.02, yf + D, top), M.get(WALLS[k % len(WALLS)]), 3.0)
    if shop:
        n = max(1, int(w // 3.2))
        for i in range(n):
            xi = x0 + (i + 0.5) * w / n
            if i % 2 == 0:
                box('진열창', (xi - 1.1, yf + 0.04, z0 + 0.4), (xi + 1.1, yf + 0.08, z0 + 2.9), random.choice([LIT[0], LIT[2]]), 1.0)
                put('창틀_012', (xi, yf - 0.06, z0 + 0.35), 0, size=(2.35, 0.12, 2.7))
            else:
                put('문_008' if i % 4 == 1 else '문_009', (xi, yf - 0.05, z0), 0, size=(1.3, 0.15, 2.6))
    put(roof or ROOFS[k % len(ROOFS)], (xc, yf + D / 2 + 0.3, top - 0.05), 0, size=(w + 0.5, D + 0.4, None))
    if random.random() < 0.7:
        put(random.choice(['굴뚝_001', '굴뚝_003', '굴뚝_004']), (x0 + random.uniform(1, w - 1), yf + D * 0.7, top), 0)
    return top

def stairs(xa, xb, y_top, z_lo, z_hi, step=0.19, run=0.34):
    n = max(1, int(round((z_hi - z_lo) / step))); h = (z_hi - z_lo) / n
    for i in range(n):
        y1 = y_top - (n - 1 - i) * run
        box('계단', (xa, y1 - run, z_lo), (xb, y1 + 0.02, z_lo + h * (i + 1)), STONE, 1.2)

# ── 땅: 광장 + 세 층 축대(가운데 계단길) ──
LV = [(-18, 6, 0.0), (6, 20, 3.5), (20, 34, 7.5), (34, 64, 12.0)]   # (앞 y, 뒤 y, 높이)
for i, (ya, yb, z) in enumerate(LV):
    box('바닥', (-34, ya, z - 0.6), (34, yb, z), COBBLE if i == 0 else M.get('Pavement_Ground_Wet'), 2.2)
    if i > 0:
        zp = LV[i - 1][2]
        box('축대', (-34, ya - 0.5, zp - 0.2), (34, ya + 0.02, z), STONE, 1.6)          # 축대 앞면(돌)
        stairs(-2.2, 2.2, ya - 0.5, zp, z)
        for x_ in (-2.5, 2.5):                                                            # 계단 옆 낮은 돌난간
            box('난간', (x_ - 0.15, ya - 0.5 - (z - zp) / 0.19 * 0.34, zp), (x_ + 0.15, ya - 0.5, zp + 0.6), STONE, 1.0)
        for x_ in random.sample(range(-30, 30, 3), 6):                                  # 축대에 늘어진 담쟁이
            put(random.choice(['담쟁이_001', '담쟁이_002', '담쟁이_003']), (x_, ya - 0.55, zp + random.uniform(0.5, 1.5)), 0, s=random.uniform(0.8, 1.3))
        put('가로등_002', (-3.0, ya + 0.6, z)); put('가로등_002', (3.0, ya + 0.6, z))
    if i > 0:                                                                              # 길 위를 가로지르는 줄전구(비스트로 부품)
        for yy in (ya + 0.8, ya + 2.0):                                                # 비스트로 전구 부품을 늘어진 줄(얇은 선)에 매닮
            pts = [(x_ / 10 * 6.4 - 3.2, yy, z + 5.4 - 0.7 * (1 - (x_ / 5 - 1) ** 2)) for x_ in range(11)]
            cu = bpy.data.curves.new('줄', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.008
            sp_ = cu.splines.new('POLY'); sp_.points.add(len(pts) - 1)
            for j, q in enumerate(pts): sp_.points[j].co = (*q, 1)
            co_ = bpy.data.objects.new('줄', cu); sc.collection.objects.link(co_); cu.materials.append(GLASS)
            for q in pts[1:-1]: put('줄전구_002', (q[0], q[1], q[2] - 0.12), 0, s=2.2)

if '줄전구_002' in P:                                                                     # 전구 알은 따뜻한 주황·분홍 빛
    me_ = P['줄전구_002'].data; bm_ = flat_mat('전구빛', (1, 0.7, 0.4), 0.3, emit=(1.0, 0.6, 0.3), es=18)
    for i_ in range(len(me_.materials)): me_.materials[i_] = bm_
# ── 건물: 층마다 가운데 길(폭 6m)을 두고 양쪽으로 ──
k = 0
for li, (ya, yb, z) in enumerate(LV[1:]):
    yf = ya + 3.0
    for side in (-1, 1):
        x = 3.0 if side > 0 else -3.0
        while abs(x) < 33:
            w = random.choice([6.0, 6.5, 7.0, 7.5])
            x0 = x if side > 0 else x - w
            fl = random.choice([3, 3, 5]) if li < 2 else random.choice([5, 5, 7])
            if li == 2 and abs(x) < 4: x += side * w; continue
            building(x0, w, yf + random.uniform(-0.4, 0.4), z, fl, k=k); k += 1
            x += side * (w + random.uniform(0.0, 0.3))
# 맨 위 가운데 시계탑(사용자 2026-12-16 '탑을 시계탑처럼'): 비스트로 벽 5층 몸통 → 처마 띠 → 시계층(네 면 시계) → 기둥만 선 종탑 → 뾰족 지붕
#   시계 = Poly Haven wall_clock(CC0)을 3m 로 키움, 기둥 = 비스트로 장식 기둥, 처마 = 비스트로 처마장식, 지붕 = 비스트로 지붕_006 을 위로 늘임
TZ = LV[3][2]; TW = 7.0; TY = 40.0; TD = 7.0; cx_, cy_ = 0.0, TY + TD / 2
top = building(-TW / 2, TW, TY, TZ, 5, D=TD, k=1, roof='지붕_002', shop=True)
TST = M.get('Pavement_Curbstones'); TWL = M.get('MASTER_Concrete_Yellow') or TST
def ring(z, pad, h=0.5):
    put('처마장식_001', (cx_, cy_, z), 0, size=(TW + pad, TD + pad, h))
ring(top - 0.1, 0.9)
CH = 4.6; box('시계층', (-TW / 2 - 0.2, TY - 0.2, top), (TW / 2 + 0.2, TY + TD + 0.2, top + CH), TWL, 3.0)
cf = glob.glob('models/polyhaven/wall_clock/*.blend')
if cf:
    with bpy.data.libraries.load(cf[0], link=False) as (src, dst3): dst3.objects = list(src.objects)
    for m in bpy.data.materials:                                                          # 시계 판은 안에서 불이 켜진 듯 은은히(밤 시계탑)
        if m.name == 'wall_clock' and m.node_tree:
            NT = m.node_tree; bs = next(n for n in NT.nodes if n.type == 'BSDF_PRINCIPLED')
            tx = next((n for n in NT.nodes if n.type == 'TEX_IMAGE' and 'diff' in (n.image.name if n.image else '')), None)
            if tx: NT.links.new(tx.outputs['Color'], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = 0.9
    f_ = 3.2 / 0.32
    for loc_, r_ in (((cx_, TY - 0.45, top + CH / 2), 0.0), ((TW / 2 + 0.45, cy_, top + CH / 2), math.pi / 2), ((-TW / 2 - 0.45, cy_, top + CH / 2), -math.pi / 2)):
        for o0 in dst3.objects:
            if o0 and o0.type == 'MESH':
                o = o0.copy(); sc.collection.objects.link(o); o.scale = (f_, f_, f_)
                o.rotation_euler = (0, 0, r_); o.location = loc_
ring(top + CH, 1.1)
BZ = top + CH + 0.45; BH = 4.2                                                            # 종탑: 네 귀퉁이 기둥 + 가운데 보랏빛(마법 종)
for sx in (-1, 1):
    for sy in (-1, 1):
        put('장식_012', (sx * (TW / 2 - 0.6), cy_ + sy * (TD / 2 - 0.6), BZ), 0, size=(1.0, 1.0, BH))
        put('장식_012', (sx * (TW / 2 - 0.6), cy_ + sy * 0.0, BZ), 0, size=(0.7, 0.7, BH)) if sy > 0 else None
box('종탑천장', (-TW / 2 + 0.1, TY + 0.1, BZ + BH), (TW / 2 - 0.1, TY + TD - 0.1, BZ + BH + 0.5), TWL, 3.0)
ring(BZ + BH + 0.4, 0.9)
bell = flat_mat('종빛', (0.6, 0.45, 0.2), 0.3, 0.9, emit=(0.7, 0.45, 1.0), es=3.0)
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=1.0, radius2=0.45, depth=1.4, location=(cx_, cy_, BZ + BH - 1.2)); bpy.context.object.data.materials.append(bell)
rf_ = put('지붕_006', (cx_, cy_, BZ + BH + 0.85), 0, size=(TW + 0.6, TD + 0.6, None))
if rf_: rf_.scale.z *= 3.6                                                                # 뾰족 첨탑
for zz, en, col in ((BZ + BH / 2, 700, (0.6, 0.4, 1.0)), (top + CH / 2, 0, (1, 0.7, 0.4))):
    if en <= 0: continue
    Lt = bpy.data.objects.new('탑빛', bpy.data.lights.new('탑빛', 'POINT')); sc.collection.objects.link(Lt)
    Lt.data.energy = en; Lt.data.color = col; Lt.data.shadow_soft_size = 1.5; Lt.location = (cx_, cy_, zz)
# 광장: 둥근 돌판·사이프러스·화분·가로등·노천 탁자
put('바닥_008', (0, -3, 0.0), size=(6.0, 6.0, None))
for x_, y_ in ((-6, -6), (6, -6), (-6, 2), (6, 2)): put('사이프러스_001', (x_, y_, 0.0), s=1.1)
for x_ in (-3.6, 3.6):
    put('화분_001', (x_, -3, 0.0)); put('회양목_002', (x_, -3, 0.38), s=0.6)
for x_, y_ in ((-9.5, -1), (-9.5, -5), (9.5, -3)): put('가로등_002', (x_, y_, 0.0))
for x_, y_ in ((-12, -2), (-12, -6.5)):
    put('탁자_001', (x_, y_, 0.0)); put('의자_001', (x_ - 0.75, y_, 0.0), -math.pi / 2); put('의자_001', (x_ + 0.75, y_, 0.0), math.pi / 2)
# 광장 양옆 건물(1층 가게 + 차양) — 광장이 마을 속에 들어앉게
# 광장 양옆 끝 건물(앞이 -Y) — 광장이 마을 속에 들어앉게
for x0 in (-33, -26, 19, 26):
    building(x0, 7.0, -1.0 if abs(x0) > 25 else 0.0, 0.0, 3, k=k); k += 1

# ── 떠 있는 섬 위의 집 (Poly Haven 이끼 바위, CC0) ──
FX, FY, FZ = float(opt('--섬x', '11')), float(opt('--섬y', '20')), float(opt('--섬높이', '24'))
box('섬바닥', (FX - 4.5, FY - 1, FZ - 1.0), (FX + 4.5, FY + 9.5, FZ), COBBLE, 2.0)
building(FX - 3.5, 7.0, FY + 0.5, FZ, 3, D=7.5, k=2, roof='지붕_013')
rf = glob.glob('models/polyhaven/rock_moss_set_01/*.blend')
if rf:
    with bpy.data.libraries.load(rf[0], link=False) as (src, dst2): dst2.objects = list(src.objects)
    rocks = sorted([o for o in dst2.objects if o and o.type == 'MESH'], key=lambda o: -o.dimensions.x * o.dimensions.y)
    for i, (dx, dy, s_, dz) in enumerate(((0, 4.2, 1.0, 0), (-2.5, 2, 0.6, 0.5), (2.6, 6.5, 0.6, 0.6), (0, 4.5, 0.45, 3.2))):
        r0 = rocks[i % len(rocks)]; r = r0.copy(); sc.collection.objects.link(r)
        d = r0.dimensions; f = 10.0 / max(d.x, d.y) * s_
        r.scale = (f, f, f * 1.6); r.rotation_euler = (math.pi, 0, random.uniform(0, 6.28)); r.location = (FX + dx, FY + dy, FZ - 0.9 - dz)
    for i in range(5):                                                                    # 둘레에 떠 있는 작은 바위
        r = rocks[-1 - i % 3].copy(); sc.collection.objects.link(r); f = random.uniform(1.0, 2.5) / max(rocks[-1].dimensions.x, 0.1)
        r.scale = (f, f, f); r.rotation_euler = (random.uniform(0, 6), random.uniform(0, 6), 0)
        r.location = (FX + random.uniform(-8, 8), FY + random.uniform(-3, 12), FZ + random.uniform(-6, 2))

# ── 공중에 떠 있는 등불(비스트로 등 부품 + 작은 빛) ──
lamp_m = flat_mat('등불빛', (1, 0.7, 0.4), 0.4, emit=(1.0, 0.62, 0.3), es=30)
for i in range(int(opt('--등불', '55'))):
    x_, y_ = random.uniform(-16, 16), random.uniform(-8, 46)
    zg = max(z for ya, yb, z in LV if y_ >= ya) if y_ >= LV[0][0] else 0
    o = put('등_001', (x_, y_, zg + random.uniform(3.0, 9.0)), random.uniform(0, 6.28), s=random.uniform(0.9, 1.3))
    if o:
        o.rotation_euler = (0, random.uniform(-0.25, 0.25), random.uniform(0, 6.28))   # 원래 재질 그대로, 살짝 기울어 떠 있음
        if True:
            L_ = bpy.data.objects.new('등불', bpy.data.lights.new('등불', 'POINT')); sc.collection.objects.link(L_)
            L_.data.energy = 40; L_.data.color = (1, 0.65, 0.35); L_.data.shadow_soft_size = 0.3; L_.location = o.location + Vector((0, 0, 0.3))
for o in sc.objects:                                                                       # 가로등·줄전구 불빛 세게(가스등 주황)
    if o.name.startswith('가로등'):
        for m in o.data.materials:
            if m and m.node_tree:
                for n_ in m.node_tree.nodes:
                    if n_.type == 'BSDF_PRINCIPLED' and n_.inputs['Emission Strength'].default_value > 0: n_.inputs['Emission Strength'].default_value = 25; n_.inputs['Emission Color'].default_value = (1.0, 0.62, 0.3, 1)

# ── 하늘: 보랏빛 저녁 + 은하수 사진 + 달 둘 ──
wd = bpy.data.worlds.new('하늘'); sc.world = wd; wd.use_nodes = True; WN = wd.node_tree.nodes; WL = wd.node_tree.links
tc = WN.new('ShaderNodeTexCoord'); nv = WN.new('ShaderNodeVectorMath'); nv.operation = 'NORMALIZE'; WL.new(tc.outputs['Generated'], nv.inputs[0])
sp = WN.new('ShaderNodeSeparateXYZ'); WL.new(nv.outputs[0], sp.inputs[0])
cr = WN.new('ShaderNodeValToRGB'); WL.new(sp.outputs['Z'], cr.inputs[0]); e = cr.color_ramp.elements
e[0].position = 0.0; e[0].color = (0.75, 0.38, 0.32, 1); e[1].position = 0.6; e[1].color = (0.03, 0.02, 0.08, 1)
for p_, c_ in ((0.06, (0.5, 0.25, 0.45, 1)), (0.16, (0.22, 0.12, 0.38, 1)), (0.32, (0.08, 0.05, 0.2, 1))): x_ = e.new(p_); x_.color = c_
SKY = cr.outputs['Color']
MAPF = 'models/별지도/eso0932a_large.jpg'
if os.path.exists(MAPF):
    C = Vector((0.3, 1.0, 0.7)).normalized(); T = Vector((0.8, 0.0, 0.6)); T = (T - C * T.dot(C)).normalized()
    Nn = C.cross(T).normalized(); Ey = Nn.cross(C); comps = []
    for row in (C, Ey, Nn):
        dp = WN.new('ShaderNodeVectorMath'); dp.operation = 'DOT_PRODUCT'; WL.new(nv.outputs[0], dp.inputs[0]); dp.inputs[1].default_value = row; comps.append(dp)
    cx = WN.new('ShaderNodeCombineXYZ')
    for i, c in enumerate(comps): WL.new(c.outputs['Value'], cx.inputs[i])
    et = WN.new('ShaderNodeTexEnvironment'); et.image = bpy.data.images.load(os.path.abspath(MAPF)); WL.new(cx.outputs[0], et.inputs['Vector'])
    gmn = WN.new('ShaderNodeGamma'); gmn.inputs['Gamma'].default_value = 1.5; WL.new(et.outputs['Color'], gmn.inputs['Color'])
    fd = WN.new('ShaderNodeMapRange'); WL.new(sp.outputs['Z'], fd.inputs[0]); fd.inputs[1].default_value = 0.1; fd.inputs[2].default_value = 0.4; fd.inputs[4].default_value = 0.8
    mm = WN.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; mm.inputs['Factor'].default_value = 1; WL.new(gmn.outputs['Color'], mm.inputs[6]); WL.new(fd.outputs[0], mm.inputs[7])
    ad = WN.new('ShaderNodeMix'); ad.data_type = 'RGBA'; ad.blend_type = 'ADD'; ad.inputs['Factor'].default_value = 1; WL.new(SKY, ad.inputs[6]); WL.new(mm.outputs[2], ad.inputs[7]); SKY = ad.outputs[2]
WL.new(SKY, WN['Background'].inputs['Color']); WN['Background'].inputs['Strength'].default_value = 1.3
for nm, dvec, rad, col, es in (('큰달', (-0.45, 1.0, 0.42), 60, (1.0, 0.92, 0.85), 8), ('작은달', (0.55, 1.0, 0.62), 22, (0.8, 0.85, 1.0), 10)):
    dv = Vector(dvec).normalized(); bpy.ops.mesh.primitive_uv_sphere_add(radius=rad, location=dv * 2200, segments=32, ring_count=16)
    mo = bpy.context.object; mo.name = nm; mo.data.materials.append(flat_mat(nm, (0, 0, 0), 1, emit=col, es=es)); mo.visible_shadow = False
sun = bpy.data.objects.new('저녁해', bpy.data.lights.new('저녁해', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 1.6; sun.data.color = (1.0, 0.55, 0.4); sun.data.angle = math.radians(2); sun.rotation_euler = (math.radians(80), 0, math.radians(160))
moon = bpy.data.objects.new('달빛', bpy.data.lights.new('달빛', 'SUN')); sc.collection.objects.link(moon)
moon.data.energy = 0.4; moon.data.color = (0.6, 0.65, 1.0); moon.rotation_euler = (Vector((0.45, -1.0, -0.42))).to_track_quat('-Z', 'Y').to_euler()
if float(opt('--안개', '0.0015')) > 0:                                                    # 멀리 갈수록 보랏빛으로 흐려지는 공기
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 20, 20)); fg = bpy.context.object; fg.name = '공기'; fg.scale = (160, 160, 60)
    fm = bpy.data.materials.new('공기'); fm.use_nodes = True; FN = fm.node_tree.nodes; FN.remove(FN['Principled BSDF'])
    vo = FN.new('ShaderNodeVolumePrincipled'); vo.inputs['Color'].default_value = (0.7, 0.6, 0.9, 1); vo.inputs['Density'].default_value = float(opt('--안개', '0.0015'))
    fm.node_tree.links.new(vo.outputs[0], FN['Material Output'].inputs['Volume']); fg.data.materials.append(fm); fg.visible_shadow = False

# ── 카메라 ──
cd = bpy.data.cameras.new('카메라'); cd.lens = float(opt('--렌즈', '22')); cd.clip_end = 5000
cam = bpy.data.objects.new('카메라', cd); sc.collection.objects.link(cam); sc.camera = cam
v = [float(x) for x in opt('--카메라', '-2,-30,6,1,28,15').split(',')]
cam.location = v[:3]; cam.rotation_euler = (Vector(v[3:6]) - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMP; sc.cycles.use_denoising = True; sc.cycles.texture_limit_render = opt('--그림한도', '2048')
sc.cycles.volume_bounces = 0; sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = float(opt('--노출', '0.5'))
if '--저장' in A: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt('--저장', '')))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('완료', OUT)
