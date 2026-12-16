# 환상 고대 마을 한 조각 (사용자 2026-12-16 '건축자재로 환상도시 일부분' → '고대마을분위기' → '지중해 돌마을 (비상업)')
# 저장소 건축자재: 산미겔(흙벽·돌벽 겉면, 아치·돌기둥·분수·문·아치문·처마띠·테라스띠·매다는 등·화분 — 실사3D.md 에 비상업으로 적어 둠)
#                 + 스폰자(고대 궁전 돌벽돌·기둥·천 차양·꽃병·둥근 화분 — 비상업, 사용자 확인) + 비스트로(사이프러스, CC BY 4.0)
#                 + Poly Haven 이끼 바위(떠 있는 섬, CC0) + 은하수 사진(ESO/S. Brunier, CC BY 4.0)
#   → **수익 영상에는 쓰지 않음**. 집 몸통·축대·계단·땅·창 구멍만 상자 + 부품 겉면(모양을 코드로 빚지 않음)
# 모양: 분수 광장 → 가운데 돌계단길 → 세 층 언덕에 납작지붕 돌집(흙벽·돌벽), 맨 위 돌탑, 오른쪽 위 떠 있는 섬 위 집, 노을 진 하늘에 달 둘
# 사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/고대마을.py -- <결과.png>
#        [--크기 960x540] [--샘플 48] [--렌즈 22] [--카메라 x,y,z,보는x,보는y,보는z] [--안개 0.0015] [--섬 1] [--저장 <blend>]
import bpy, bmesh, sys, os, math, random, glob
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]
OUT = A[0]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
W, H = map(int, opt('--크기', '960x540').split('x')); SAMP = int(opt('--샘플', '48'))
random.seed(int(opt('--씨앗', '5')))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
P = {}; M = {}
def load(lib, objs, mats=()):
    with bpy.data.libraries.load(lib, link=False) as (src, dst):
        dst.objects = [n for n in objs if n in src.objects]; dst.materials = [m for m in mats if m in src.materials]
    for o in dst.objects: P[o.name] = o
    for m in dst.materials: M[m.name] = m
SM = ['기둥_01', '아치_07', '분수_01', '문_01', '아치문_01', '처마장식띠_01', '테라스장식띠_01', '매다는등_01', '화분_01', '화분_02', '화분_03',
      '화단_01', '초_01', '나무탁자_01', '나무의자_01', '거친나무_04', '난간기둥_01']
load('실사3D/산미겔/산미겔_건축자재.blend', SM,
     ['material_6', 'material_75', 'material_17', 'material_18', 'material_2', 'material_22', 'material_14', 'material_48', 'material_10', 'material_44'])
load('실사3D/스폰자/스폰자_건축자재.blend', ['기둥_001', '기둥_005', '천_001', '천_002', '천_003', '꽃병_001', '둥근화분_001'], ['bricks', 'floor'])
load('실사3D/비스트로/비스트로_건축자재.blend', ['사이프러스_001'])
print('불러옴', len(P), sorted(M))

def straighten(o):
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
for n in ('문_01', '아치문_01', '처마장식띠_01', '테라스장식띠_01', '아치_07', '천_001', '천_002', '천_003', '거친나무_04'):
    if n in P: straighten(P[n])

def put(name, loc, rot=0.0, size=None, s=1.0):
    if name not in P: return None
    o = P[name].copy(); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (0, 0, rot)
    if size:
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
DARK = flat_mat('창구멍', (0.015, 0.012, 0.01), 0.9)
LIT = [flat_mat('불창', (0.2, 0.1, 0.04), 0.7, emit=(1.0, 0.55, 0.22), es=1.4), flat_mat('불창2', (0.2, 0.12, 0.05), 0.7, emit=(1.0, 0.7, 0.35), es=1.1)]
WALLM = [M.get(n) for n in ('material_6', 'material_75', 'bricks', 'material_2', 'material_44', 'material_17') if M.get(n)]
STONE = M.get('material_10') or M.get('bricks'); GROUND = M.get('material_14') or M.get('floor'); PATIO = M.get('material_48') or GROUND

def house(x0, w, yf, z0, floors, D=7.0, k=0, glow=None):
    """앞이 -Y 인 납작지붕 돌집: 몸통(흙벽·돌벽 겉면) + 창 구멍(불 켜진 곳 섞음) + 문·아치문 + 지붕 끝 처마띠, 가끔 위에 작은 한 칸 더"""
    FLh = 3.0; h = FLh * floors; wm = WALLM[k % len(WALLM)]
    box('집', (x0, yf, z0), (x0 + w, yf + D, z0 + h), wm, 2.5)
    for f in range(floors):
        nwin = max(1, int(w // 2.4))
        for i in range(nwin):
            xi = x0 + (i + 0.5) * w / nwin
            if f == 0 and i == nwin // 2:                                    # 1층 가운데 = 문
                nm = '아치문_01' if (k % 3 == 0 and w > 5) else '문_01'
                put(nm, (xi, yf - 0.02, z0), 0, size=(1.6 if nm == '문_01' else 2.4, None, 2.7 if nm == '문_01' else 3.2))
                if random.random() < 0.6: put(random.choice(['천_001', '천_002', '천_003']), (xi, yf - 0.55, z0 + 2.9), 0, size=(2.6, None, None))
                if random.random() < 0.7: put(random.choice(['화분_01', '둥근화분_001', '꽃병_001', '화분_02']), (xi + 1.4, yf - 0.4, z0), 0, s=0.6 if random.random() < 0.5 else 0.9)
                continue
            if random.random() < 0.15: continue
            gm = glow or (random.choice(LIT) if random.random() < 0.35 else DARK)
            wz = z0 + f * FLh + 1.0
            box('창', (xi - 0.42, yf - 0.02, wz), (xi + 0.42, yf + 0.01, wz + 1.15), gm, 1.0)
            box('창턱', (xi - 0.55, yf - 0.12, wz - 0.1), (xi + 0.55, yf + 0.01, wz), STONE, 1.0)
            box('창머리', (xi - 0.55, yf - 0.06, wz + 1.15), (xi + 0.55, yf + 0.01, wz + 1.35), STONE, 1.0)
    n = max(1, int(round(w / 1.38)))
    for i in range(n): put('처마장식띠_01', (x0 + (i + 0.5) * w / n, yf - 0.05, z0 + h - 0.35), 0, size=(w / n + 0.01, None, None))
    if floors >= 2 and random.random() < 0.45:                                  # 지붕 위 작은 한 칸(계단식 집)
        w2 = w * 0.45; x2 = x0 + random.choice([0.0, w - w2])
        box('윗칸', (x2, yf + D * 0.4, z0 + h), (x2 + w2, yf + D, z0 + h + 2.6), wm, 2.5)
        box('윗창', (x2 + w2 / 2 - 0.4, yf + D * 0.4 - 0.02, z0 + h + 0.9), (x2 + w2 / 2 + 0.4, yf + D * 0.4 + 0.01, z0 + h + 2.0), random.choice(LIT + [DARK]), 1.0)
    return z0 + h

def stairs(xa, xb, y_top, z_lo, z_hi, step=0.19, run=0.34):
    n = max(1, int(round((z_hi - z_lo) / step))); hh = (z_hi - z_lo) / n
    for i in range(n):
        y1 = y_top - (n - 1 - i) * run
        box('계단', (xa, y1 - run, z_lo), (xb, y1 + 0.02, z_lo + hh * (i + 1)), STONE, 1.0)

# ── 땅: 분수 광장 + 세 층 축대(가운데 돌계단길) ──
LV = [(-20, 6, 0.0), (6, 20, 3.5), (20, 34, 7.5), (34, 64, 12.0)]
for i, (ya, yb, z) in enumerate(LV):
    box('바닥', (-36, ya, z - 0.6), (36, yb, z), PATIO if i == 0 else GROUND, 2.5)
    if i > 0:
        zp = LV[i - 1][2]
        box('축대', (-36, ya - 0.5, zp - 0.2), (36, ya + 0.02, z), M.get('bricks') or STONE, 2.0)
        stairs(-2.2, 2.2, ya - 0.5, zp, z)
        for x_ in (-2.6, 2.6): box('계단벽', (x_ - 0.2, ya - 0.5 - (z - zp) / 0.19 * 0.34, zp), (x_ + 0.2, ya - 0.5, zp + 0.7), STONE, 1.0)
        for x_ in random.sample(range(-30, 31, 4), 5):
            put(random.choice(['화단_01', '둥근화분_001', '꽃병_001']), (x_, ya + 0.6, z), 0, s=0.8)
k = 0
for li, (ya, yb, z) in enumerate(LV[1:]):
    yf = ya + 2.8
    for side in (-1, 1):
        x = 3.2 if side > 0 else -3.2
        while abs(x) < 34:
            w = random.choice([5.0, 5.5, 6.0, 7.0])
            x0 = x if side > 0 else x - w
            fl = random.choice([1, 2, 2]) if li < 2 else random.choice([2, 2, 3])
            if li == 2 and abs(x) < 5: x += side * w; continue
            house(x0, w, yf + random.uniform(-0.6, 0.6), z, fl, k=k); k += 1
            x += side * (w + random.uniform(0.0, 0.6))
        if li < 2:
            for xx in (-4.5, 4.5) if side > 0 else (): put('사이프러스_001', (xx, ya + 1.5, z), s=1.2)
# 맨 위 돌탑: 스폰자 돌벽돌 몸통 + 층마다 창, 꼭대기 테라스띠 + 성가퀴(돌 상자)
TZ = LV[3][2]; TW = 6.0; TY = 40.0; TH = 24.0
TOWERM = flat_mat('탑창빛', (0.2, 0.12, 0.05), 0.6, emit=(1.0, 0.62, 0.3), es=2.0)
box('탑', (-TW / 2, TY, TZ), (TW / 2, TY + TW, TZ + TH), M.get('bricks') or STONE, 2.5)
for f in range(1, 8):
    box('탑창', (-0.4, TY - 0.02, TZ + f * 3.0), (0.4, TY + 0.01, TZ + f * 3.0 + 1.3), TOWERM, 1.0)
for i in range(5): put('테라스장식띠_01', (-TW / 2 + (i + 0.5) * TW / 5, TY - 0.06, TZ + TH - 0.3), 0, size=(TW / 5 + 0.01, None, None))
for i in range(4):
    for side_y in (TY - 0.1, TY + TW - 0.5):
        box('성가퀴', (-TW / 2 + i * 1.6, side_y, TZ + TH), (-TW / 2 + i * 1.6 + 0.9, side_y + 0.6, TZ + TH + 1.0), M.get('bricks') or STONE, 1.0)
put('아치문_01', (0, TY - 0.03, TZ), 0, size=(2.6, None, 3.6))
# 광장: 가운데 분수, 양옆 돌기둥 아치 회랑(산미겔 기둥 + 아치), 사이프러스·화분·탁자
put('분수_01', (0, -6, 0.0), s=1.3)
for side in (-1, 1):
    xx = 9.5 * side
    for j in range(5):
        yy = -16 + j * 3.42
        put('기둥_01', (xx, yy, 0.0))
        if j < 4: put('아치_07', (xx, yy + 1.71, 3.0), math.pi / 2)
    box('회랑지붕', (xx - 1.5, -16.4, 4.7), (xx + 1.5, -2.0, 5.0), STONE, 1.5)
    box('회랑벽', (xx + 1.8 * side - 0.2, -18, 0), (xx + 1.8 * side + 0.2, -1.5, 5.0), WALLM[0], 2.5)
    for yy in (-14.3, -10.9, -7.5, -4.1): put('매다는등_01', (xx, yy, 2.1), s=0.8)
for x_, y_ in ((-6, -12), (6, -12), (-6, 1), (6, 1)): put('사이프러스_001', (x_, y_, 0.0), s=1.15)
for x_, y_ in ((-4, -3), (4, -3), (-4, -9), (4, -9)): put(random.choice(['둥근화분_001', '꽃병_001']), (x_, y_, 0.0), s=0.7)
put('나무탁자_01', (-6.5, -7, 0.0)); put('나무의자_01', (-7.3, -7, 0.0), -math.pi / 2); put('나무의자_01', (-5.7, -7, 0.0), math.pi / 2)
put('초_01', (-6.5, -7, 0.83), s=1.5)
for x0 in (-36, -30, 24, 30): house(x0, 6.0, -1.0, 0.0, 2, k=k); k += 1

# ── 떠 있는 섬 위의 돌집 (Poly Haven 이끼 바위, CC0) ──
if opt('--섬', '1') != '0':
    FX, FY, FZ = 11.0, 20.0, 24.0
    box('섬바닥', (FX - 4.5, FY - 1, FZ - 1.0), (FX + 4.5, FY + 9.0, FZ), GROUND, 2.0)
    house(FX - 3.0, 6.0, FY + 0.5, FZ, 2, D=6.5, k=3)
    put('사이프러스_001', (FX + 3.6, FY, FZ), s=0.9)
    rf = glob.glob('models/polyhaven/rock_moss_set_01/*.blend')
    if rf:
        with bpy.data.libraries.load(rf[0], link=False) as (src, dst2): dst2.objects = list(src.objects)
        rocks = sorted([o for o in dst2.objects if o and o.type == 'MESH'], key=lambda o: -o.dimensions.x * o.dimensions.y)
        for i, (dx, dy, s_, dz) in enumerate(((0, 4.0, 1.0, 0), (-2.5, 2, 0.6, 0.5), (2.6, 6.2, 0.6, 0.6), (0, 4.3, 0.45, 3.2))):
            r0 = rocks[i % len(rocks)]; r = r0.copy(); sc.collection.objects.link(r)
            d = r0.dimensions; f = 10.0 / max(d.x, d.y) * s_
            r.scale = (f, f, f * 1.6); r.rotation_euler = (math.pi, 0, random.uniform(0, 6.28)); r.location = (FX + dx, FY + dy, FZ - 0.9 - dz)
        for i in range(5):
            r = rocks[-1 - i % 3].copy(); sc.collection.objects.link(r); f = random.uniform(1.0, 2.5) / max(rocks[-1].dimensions.x, 0.1)
            r.scale = (f, f, f); r.rotation_euler = (random.uniform(0, 6), random.uniform(0, 6), 0)
            r.location = (FX + random.uniform(-8, 8), FY + random.uniform(-3, 12), FZ + random.uniform(-6, 2))
# 등불: 매다는 등 재질을 따뜻하게 빛나게 + 작은 빛
for o in [o for o in sc.objects if o.name.startswith('매다는등')]:
    L_ = bpy.data.objects.new('등빛', bpy.data.lights.new('등빛', 'POINT')); sc.collection.objects.link(L_)
    L_.data.energy = 40; L_.data.color = (1, 0.6, 0.3); L_.data.shadow_soft_size = 0.2; L_.location = o.location + Vector((0, 0, 0.3))

# ── 하늘: 노을(아래 주황 → 위 보라) + 은하수 + 달 둘 ──
wd = bpy.data.worlds.new('하늘'); sc.world = wd; wd.use_nodes = True; WN = wd.node_tree.nodes; WL = wd.node_tree.links
tc = WN.new('ShaderNodeTexCoord'); nv = WN.new('ShaderNodeVectorMath'); nv.operation = 'NORMALIZE'; WL.new(tc.outputs['Generated'], nv.inputs[0])
sp = WN.new('ShaderNodeSeparateXYZ'); WL.new(nv.outputs[0], sp.inputs[0])
cr = WN.new('ShaderNodeValToRGB'); WL.new(sp.outputs['Z'], cr.inputs[0]); e = cr.color_ramp.elements
e[0].position = 0.0; e[0].color = (0.95, 0.5, 0.25, 1); e[1].position = 0.6; e[1].color = (0.04, 0.03, 0.1, 1)
for p_, c_ in ((0.06, (0.75, 0.38, 0.35, 1)), (0.16, (0.35, 0.18, 0.4, 1)), (0.32, (0.1, 0.06, 0.22, 1))): x_ = e.new(p_); x_.color = c_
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
    fd = WN.new('ShaderNodeMapRange'); WL.new(sp.outputs['Z'], fd.inputs[0]); fd.inputs[1].default_value = 0.15; fd.inputs[2].default_value = 0.45; fd.inputs[4].default_value = 0.6
    mm = WN.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; mm.inputs['Factor'].default_value = 1; WL.new(gmn.outputs['Color'], mm.inputs[6]); WL.new(fd.outputs[0], mm.inputs[7])
    ad = WN.new('ShaderNodeMix'); ad.data_type = 'RGBA'; ad.blend_type = 'ADD'; ad.inputs['Factor'].default_value = 1; WL.new(SKY, ad.inputs[6]); WL.new(mm.outputs[2], ad.inputs[7]); SKY = ad.outputs[2]
WL.new(SKY, WN['Background'].inputs['Color']); WN['Background'].inputs['Strength'].default_value = 1.3
for nm, dvec, rad, col, es in (('큰달', (-0.45, 1.0, 0.42), 60, (1.0, 0.92, 0.85), 8), ('작은달', (0.55, 1.0, 0.62), 22, (0.8, 0.85, 1.0), 10)):
    dv = Vector(dvec).normalized(); bpy.ops.mesh.primitive_uv_sphere_add(radius=rad, location=dv * 2200, segments=32, ring_count=16)
    mo = bpy.context.object; mo.name = nm; mo.data.materials.append(flat_mat(nm, (0, 0, 0), 1, emit=col, es=es)); mo.visible_shadow = False
sun = bpy.data.objects.new('노을해', bpy.data.lights.new('노을해', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 2.2; sun.data.color = (1.0, 0.58, 0.35); sun.data.angle = math.radians(2); sun.rotation_euler = (math.radians(78), 0, math.radians(130))
if float(opt('--안개', '0.0015')) > 0:
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 20, 20)); fg = bpy.context.object; fg.name = '공기'; fg.scale = (160, 160, 60)
    fm = bpy.data.materials.new('공기'); fm.use_nodes = True; FN = fm.node_tree.nodes; FN.remove(FN['Principled BSDF'])
    vo = FN.new('ShaderNodeVolumePrincipled'); vo.inputs['Color'].default_value = (0.9, 0.7, 0.75, 1); vo.inputs['Density'].default_value = float(opt('--안개', '0.0015'))
    fm.node_tree.links.new(vo.outputs[0], FN['Material Output'].inputs['Volume']); fg.data.materials.append(fm); fg.visible_shadow = False

# ── 카메라 ──
cd = bpy.data.cameras.new('카메라'); cd.lens = float(opt('--렌즈', '22')); cd.clip_end = 5000
cam = bpy.data.objects.new('카메라', cd); sc.collection.objects.link(cam); sc.camera = cam
v = [float(x) for x in opt('--카메라', '-2,-30,6,1,28,15').split(',')]
cam.location = v[:3]; cam.rotation_euler = (Vector(v[3:6]) - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMP; sc.cycles.use_denoising = True; sc.cycles.texture_limit_render = opt('--그림한도', '2048')
sc.cycles.volume_bounces = 0; sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = float(opt('--노출', '0.4'))
if '--저장' in A: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt('--저장', '')))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('완료', OUT)
