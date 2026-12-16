# 꿈의 도서관 — 밤, 신비로운 분위기 샘플 (사용자 2026-12-16 '응 밤 신비로운 분위기로 샘플 만들어줘')
# 부품은 모두 받은 자료 그대로(직접 빚지 않음): BlenderKit 무료 자료(로열티 프리 = 영상 수익 가능, 파일 재배포 금지 · CC0)
#   책장 Antique Bookcase · 큰 고딕 둥근 창 Large gothic window(Joachim Bornemann) · 나선 계단 Spiral stairs(Decor_Props)
#   청동 등불 Gothic Bronze Lantern(Ragiscal) · 판타지 벽난로(Dovydas Alytas) · 낡은 책·책 묶음·펼친 책(CC0)
#   벽 = Scaned Stone Wall(CC0), 바닥 = Wood Floor Dark Oak — 받기: python3 실사3D/블렌더킷_받기.py 받기 <id> (models/blenderkit/, 깃에 안 올림)
# 방·바닥·벽·책장 층 받침만 상자(겉면은 받은 재질), 달빛은 둥근 창 뒤 빛 + 옅은 안개로 빛줄기
# 사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/꿈의도서관.py -- <결과.png>
#        [--크기 960x540] [--샘플 48] [--카메라 x,y,z,보는x,보는y,보는z] [--렌즈 24] [--안개 0.008] [--노출 0] [--저장 <blend>]
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]
OUT = A[0]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
W, H = map(int, opt('--크기', '960x540').split('x')); SAMP = int(opt('--샘플', '48'))
random.seed(int(opt('--씨앗', '3')))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
BK = 'models/blenderkit'

def kit(name):
    """받은 자료 하나를 컬렉션으로 불러 바닥 가운데를 기준점으로 → 컬렉션 인스턴스로 여러 번 놓음. (컬렉션, 크기) 를 돌려줌"""
    f = f'{BK}/{name}/{name}.blend'
    with bpy.data.libraries.load(f, link=False) as (s, d): d.objects = list(s.objects)
    col = bpy.data.collections.new('자료_' + name); sc.collection.children.link(col)
    for o in d.objects:
        if o: col.objects.link(o)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in col.objects if o.type in ('MESH', 'CURVE') for c in o.bound_box]
    mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
    col.instance_offset = ((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)
    sc.collection.children.unlink(col)
    print('자료', name, '크기', tuple(round(x, 2) for x in mx - mn))
    return col, mx - mn

def place(kc, loc, rot=(0, 0, 0), s=1.0):
    col, _ = kc; e = bpy.data.objects.new(col.name, None); e.instance_type = 'COLLECTION'; e.instance_collection = col
    sc.collection.objects.link(e); e.location = loc; e.rotation_euler = rot; e.scale = (s, s, s) if isinstance(s, (int, float)) else s
    return e

def mat_from(name, mname):
    with bpy.data.libraries.load(f'{BK}/{name}/{name}.blend', link=False) as (s, d): d.materials = [mname]
    return d.materials[0]

def box(name, mn, mx, mat, tile=2.0):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((mn[i] + (v.co[i] + 0.5) * (mx[i] - mn[i]) for i in range(3)))
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i])); u, w = [(1, 2), (0, 2), (0, 1)][ax]
        for l in f.loops: l[uv].uv = (l.vert.co[u] / tile, l.vert.co[w] / tile)
    bm.to_mesh(me); bm.free()
    if mat: me.materials.append(mat)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o

def emit_mat(name, col, es, base=(0, 0, 0)):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1); b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = es
    return m

def point(loc, energy, col, r=0.2):
    L = bpy.data.objects.new('빛', bpy.data.lights.new('빛', 'POINT')); sc.collection.objects.link(L)
    L.data.energy = energy; L.data.color = col; L.data.shadow_soft_size = r; L.location = loc; return L

STONE = mat_from('돌벽재질', 'Scaned Stone Wall'); WOOD = mat_from('마루재질', 'Wood Floor Dark Oak')
SHELF = kit('책장'); WIN = kit('고딕창'); STAIR = kit('나선계단'); LANT = kit('청동등불')
FIRE = kit('벽난로'); BOOK = kit('낡은책'); OPEN = kit('펼친책'); PACK = kit('책묶음')

# ── 방: 폭 14m · 깊이 30m · 높이 15m ──
X0, X1, Y0, Y1, HT = -7.0, 7.0, -4.0, 30.0, 15.0
box('바닥', (X0 - 1, Y0, -0.2), (X1 + 1, Y1 + 1, 0), WOOD, 2.5)
box('뒷벽', (X0 - 1, Y1, 0), (X1 + 1, Y1 + 1, HT), STONE, 3.0)
for x in (X0 - 1, X1):
    box('옆벽', (x, Y0, 0), (x + 1, Y1, HT), STONE, 3.0)
box('천장', (X0 - 1, Y0, HT), (X1 + 1, Y1 + 1, HT + 0.5), STONE, 3.0)

# ── 양옆 책장 벽: 책장을 4층으로 쌓고 층마다 돌 받침(회랑 바닥) ──
sw, sd, sh = SHELF[1]; SS = 1.45; CW = sw * SS; CH = sh * SS
for side in (-1, 1):
    xw = (X0 if side < 0 else X1) - side * (sd * SS / 2 + 0.02)
    for row in range(4):
        z = row * (CH + 0.35)
        y = Y0 + 1.0
        while y < Y1 - 3.0:
            place(SHELF, (xw, y + CW / 2, z), (0, 0, -side * math.pi / 2), SS); y += CW
        if row > 0:
            box('회랑', ((X0 if side < 0 else X1 - 1.6), Y0, z - 0.35), ((X0 + 1.6 if side < 0 else X1), Y1 - 3.0, z), STONE, 1.5)
# ── 뒷벽: 큰 둥근 고딕 창(달빛) + 아래 벽난로 ──
wsz = WIN[1]; wf = 8.0 / max(wsz.x, wsz.y)
win = place(WIN, (0, Y1 - 0.15, 5.6), (math.pi / 2, 0, 0), wf)
glass = emit_mat('달빛유리', (0.45, 0.6, 1.0), 4.0, (0.05, 0.07, 0.12))
for o in WIN[0].objects:
    if o.type == 'MESH' and o.dimensions.z < 0.01: o.data.materials.clear(); o.data.materials.append(glass)   # 납작한 판 = 창유리
moon = bpy.data.objects.new('달빛', bpy.data.lights.new('달빛', 'SPOT')); sc.collection.objects.link(moon)
moon.data.energy = 150000; moon.data.color = (0.55, 0.7, 1.0); moon.data.spot_size = math.radians(40); moon.data.shadow_soft_size = 0.5
moon.location = (2.0, Y1 + 12, 17); moon.rotation_euler = (Vector((0, 8, 1.5)) - moon.location).to_track_quat('-Z', 'Y').to_euler()
box('창구멍', (-4.0, Y1 - 0.01, 1.6), (4.0, Y1 + 1.01, 9.6), None)   # 아래에서 바꿈: 창 자리 벽을 뚫음
hole = sc.objects['창구멍']; wall = sc.objects['뒷벽']
md = wall.modifiers.new('뚫기', 'BOOLEAN'); md.object = hole; md.operation = 'DIFFERENCE'; hole.hide_render = True; hole.display_type = 'WIRE'
# 둥근 창 구멍: 사각 구멍 대신 원기둥으로
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=3.85, depth=1.4, location=(0, Y1 + 0.5, 5.6), rotation=(math.pi / 2, 0, 0))
cyl = bpy.context.object; cyl.hide_render = True; cyl.display_type = 'WIRE'; md.object = cyl
place(FIRE, (0, Y1 - 0.6, 0), (0, 0, math.pi), 1.0)
point((0, Y1 - 1.3, 0.6), 900, (1.0, 0.45, 0.15), 0.4)                                        # 벽난로 불빛
# ── 가운데 나선 계단(위 회랑으로) ──
place(STAIR, (-4.2, 18.0, 0), (0, 0, 0), 1.0)
# ── 공중에 뜬 청동 등불 + 따뜻한 빛 ──
lz = LANT[1]
for i in range(14):
    p = Vector((random.uniform(-4.5, 4.5), random.uniform(2, Y1 - 4), random.uniform(3.0, 10.5)))
    place(LANT, p, (0, random.uniform(-0.2, 0.2), random.uniform(0, 6.28)), 0.6)
    point(p + Vector((0, 0, 0.25)), 180, (1.0, 0.62, 0.3), 0.15)
# ── 공중에 떠 있는 책(펼친 책·낡은 책) — 천천히 날아다니는 느낌 ──
NBOOK = 10 if '--우주선' in A else 26
for i in range(NBOOK):
    p = (random.uniform(-4.0, 4.0), random.uniform(1, Y1 - 5), random.uniform(1.8, 9.0))
    k = OPEN if i % 3 == 0 else BOOK
    place(k, p, (random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.6), random.uniform(0, 6.28)), random.uniform(1.0, 1.4))
# 바닥 책 더미·탁자 대신 책 묶음
for x_, y_ in ((-1.6, 6), (1.8, 9), (-0.8, 14), (2.2, 20)):
    place(PACK, (x_, y_, 0), (0, 0, random.uniform(0, 6.28)), 1.2)
# 꿀벌 길의 주인공 소품(사용자 2026-12-16 '꿀벌 시점'): 출발 책 더미 · 스쳐 갈 펼친 책 · 돌아 볼 등불
place(PACK, (0.4, 3.2, 0), (0, 0, 0.3), 1.3); place(BOOK, (0.45, 3.15, 0.45), (0, 0, 0.9), 1.3)
place(OPEN, (0.7, 7.2, 1.45), (0.12, -0.08, 0.15), 1.6)
place(LANT, (2.0, 15.0, 3.8), (0, 0, 0.6), 0.6); point((2.0, 15.0, 4.05), 180, (1.0, 0.62, 0.3), 0.15)
# ── 도서관을 날아다니는 작은 우주선들(사용자 2026-12-16 '도서관 공간에 우주선들이 날아다니는게 나을듯', --우주선) ──
#   BlenderKit: Kezrek G1(CC0, AnonmalyFound) · Spaceship Jet · Spaceship Passenger Rocket(Dennis Hafemann) · UFO Flying Saucer(Dennis Scheucher) — 로열티 프리
#   실제 영화 우주선을 본뜬 자료는 쓰지 않음. 길이 2~3m(사람 키쯤)로 줄여 책장 사이를 낢, 아래쪽 푸른 엔진 빛
def _cr(ts, ks, t):  # 키 사이를 부드럽게(캣멀롬)
    i = max(0, min(len(ts) - 2, next((j for j in range(len(ts) - 1) if t <= ts[j + 1]), len(ts) - 2)))
    u = (t - ts[i]) / (ts[i + 1] - ts[i]); u = u * u * (3 - 2 * u)
    p0, p1, p2, p3 = (Vector(ks[max(i - 1, 0)]), Vector(ks[i]), Vector(ks[i + 1]), Vector(ks[min(i + 2, len(ks) - 1)]))
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
SHIPS = []; KS = []
FOLLOW = '--따라가기' in A; TT = float(opt('--따라가기', opt('--초', '0')))   # --초 = 컷 안의 시각(우주선들도 이 시각에 맞춰 날아감)
def yaw_of(d): return math.atan2(d.x, -d.y)          # 우주선 머리 = 자료의 -Y 쪽(위에서 내려다보고 확인: 엔진 불꽃이 +Y)
# 주인공 우주선(노란 제트)의 10초 길: 입구 낮게 → 오른쪽 책장 옆 → 떠오름 → 왼쪽 나선 계단 위 → 달빛 창으로
HEROP = [(0.0, (0.0, 1.5, 1.9)), (2.5, (2.6, 8.0, 2.5)), (5.0, (0.8, 14.0, 4.8)), (7.5, (-2.8, 19.5, 6.4)), (10.0, (0.0, 27.0, 5.6))]
def hero_at(t):
    ts = [k[0] for k in HEROP]; return _cr(ts, [k[1] for k in HEROP], max(0.0, min(10.0, t)))
if '--우주선' in A or FOLLOW:
    KS = [(kit(n), L) for n, L in (('우주선_케즈렉', 2.6), ('우주선_제트', 2.4), ('우주선_로켓', 2.0), ('우주선_비행접시', 2.2))]
    LANES = [((1.9, 4.2, 2.4), -1, 1.6), ((-2.3, 8.5, 4.2), 1, 1.2), ((2.6, 12.5, 6.5), -1, 2.0), ((-1.2, 22, 3.0), -1, 2.4),
             ((3.4, 18, 8.0), 1, 1.0), ((-3.6, 14, 2.4), -1, 1.4), ((0.8, 25, 8.5), 1, 0.8), ((-3.0, 26, 6.0), -1, 1.8)]
    for i in range(int(opt('--우주선', '8'))):
        (kc, L) = KS[(i + 1) % len(KS) if FOLLOW else i % len(KS)]; sz = kc[1]; f = L / max(sz.x, sz.y) * random.uniform(0.85, 1.15)
        p0, sgn, spd = LANES[i % len(LANES)]; d = Vector((random.uniform(-0.15, 0.15), sgn, random.uniform(-0.05, 0.05))).normalized()
        p = Vector(p0) + d * spd * (TT - 5.0)                                               # 영상 시간에 따라 제 길을 날아감(가운데 5초에 원래 자리)
        bob = 0.15 * math.sin(TT * 1.3 + i)
        e = place(kc, p + Vector((0, 0, bob)), (0, 0.15 * math.sin(TT + i), yaw_of(d)), f); SHIPS.append(e)
        point(p + Vector((0, 0, bob - 0.6)), 80, (0.4, 0.75, 1.0), 0.2)
    if FOLLOW:                                                                              # 주인공 제트: 길 방향으로 머리, 도는 쪽으로 몸 기울임
        (kc, L) = KS[1]; f = L / max(kc[1].x, kc[1].y)
        hp = hero_at(TT); ahead = hero_at(TT + 0.25) - hp; back = hp - hero_at(TT - 0.25)
        turn = back.to_2d().angle_signed(ahead.to_2d(), 0.0) if back.length > 1e-4 and ahead.length > 1e-4 else 0.0
        pitch = math.atan2(ahead.z, ahead.to_2d().length)
        hero = place(kc, hp, (pitch, max(-0.45, min(0.45, -turn * 3)), yaw_of(ahead)), f)
        point(hp - ahead.normalized() * 1.4, 150, (0.5, 0.7, 1.0), 0.3)                    # 엔진 뒤 푸른 빛
# 빛나는 먼지(마법 가루): 아주 작은 빛 알갱이
dust = emit_mat('가루빛', (0.8, 0.75, 1.0), 8)
me = bpy.data.meshes.new('가루'); bm = bmesh.new()
for i in range(160):
    c = Vector((random.uniform(-5, 5), random.uniform(0, Y1 - 2), random.uniform(0.5, 11)))
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=random.uniform(0.008, 0.02), matrix=Matrix.Translation(c))
bm.to_mesh(me); bm.free(); me.materials.append(dust); sc.collection.objects.link(bpy.data.objects.new('가루', me))

# ── 하늘·공기 ──
wd = bpy.data.worlds.new('밤'); sc.world = wd; wd.use_nodes = True
wd.node_tree.nodes['Background'].inputs['Color'].default_value = (0.02, 0.025, 0.06, 1); wd.node_tree.nodes['Background'].inputs['Strength'].default_value = 1
if float(opt('--안개', '0.008')) > 0:
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, (Y0 + Y1) / 2, HT / 2)); fg = bpy.context.object; fg.name = '공기'
    fg.scale = (X1 - X0 - 0.2, Y1 - Y0 - 0.2, HT - 0.2)
    fm = bpy.data.materials.new('공기'); fm.use_nodes = True; FN = fm.node_tree.nodes; FN.remove(FN['Principled BSDF'])
    vo = FN.new('ShaderNodeVolumePrincipled'); vo.inputs['Color'].default_value = (0.75, 0.8, 1.0, 1); vo.inputs['Density'].default_value = float(opt('--안개', '0.008'))
    fm.node_tree.links.new(vo.outputs[0], FN['Material Output'].inputs['Volume']); fg.data.materials.append(fm); fg.visible_shadow = False

# ── 카메라 ──
cd = bpy.data.cameras.new('카메라'); cd.lens = float(opt('--렌즈', '22')); cd.clip_end = 500
cam = bpy.data.objects.new('카메라', cd); sc.collection.objects.link(cam); sc.camera = cam
v = [float(x) for x in opt('--카메라', '0.5,-2.5,2.2,0,30,6').split(',')]
cam.location = v[:3]; cam.rotation_euler = (Vector(v[3:6]) - cam.location).to_track_quat('-Z', 'Y').to_euler()
# 꿀벌 시점(--꿀벌 <초>): 10초 비행 길 — 책 더미에서 떠오름 → 펼친 책 위를 스침 → 오른쪽 책장 앞을 훑음 → 등불 둘레를 돎 → 달빛 창으로 휙
#   초광각 14mm · 앞 물체만 또렷(얕은 심도) · 날갯짓 잔떨림 + 둥실거림 · 멈칫(호버링)했다 휙 달려가는 빠르기
BEE = [(0.0, (0.40, 2.35, 0.22), (0.42, 3.4, 0.30)),   (1.6, (0.40, 2.70, 0.85), (0.60, 6.0, 1.20)),
       (3.0, (0.55, 6.30, 1.62), (0.75, 7.6, 1.52)),   (4.6, (4.80, 9.20, 1.40), (6.60, 10.4, 1.30)),
       (5.8, (6.05, 11.0, 1.25), (6.30, 13.5, 1.30)),  (7.2, (2.90, 14.6, 3.85), (2.00, 15.0, 3.85)),
       (7.75, (2.55, 15.75, 3.9), (2.00, 15.0, 3.85)), (8.3, (1.20, 15.5, 3.95), (2.00, 15.0, 3.85)),  (10.0, (0.30, 23.0, 5.20), (0.00, 30.0, 5.60))]
if FOLLOW:                                                                                 # 우주선 따라가기: 0.5초 뒤·조금 위에서 드론처럼 따라감
    hp = hero_at(TT); fw = (hero_at(TT + 0.3) - hero_at(TT - 0.3)).normalized()
    cp = hp - fw * 3.4 + Vector((0, 0, 0.9)); look = hp + fw * 1.5 + Vector((0, 0, 0.1))
    cam.location = cp + Vector((0.01 * math.sin(TT * 23), 0, 0.01 * math.sin(TT * 19))); cam.rotation_euler = (look - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cd.lens = float(opt('--렌즈', '20')); cd.clip_start = 0.05
CUT = int(opt('--컷', '0'))
if CUT == 1:                                                                               # 컷1 크레인 업(4초): 바닥 책 더미 앞 → 위로 솟으며 도서관 전체가 드러남
    u = max(0.0, min(1.0, TT / 4.0)); u = u * u * (3 - 2 * u)
    pos = Vector((0.3, 1.9, 0.32)).lerp(Vector((0.2, 0.2, 6.8)), u); look = Vector((0.42, 3.25, 0.32)).lerp(Vector((0.0, 22.0, 4.6)), u)
    cam.location = pos; cam.rotation_euler = (look - pos).to_track_quat('-Z', 'Y').to_euler()
    cd.lens = 18 + 4 * u; cd.clip_start = 0.02; cd.dof.use_dof = True; cd.dof.aperture_fstop = 1.8 + 6 * u; cd.dof.focus_distance = (look - pos).length if u > 0.3 else 1.3
if CUT == 3 and KS:                                                                       # 컷3 꿀벌 시점(3초): 펼친 책 위를 스치고, 앞에서 오던 우주선이 머리 위로 쌩 지나감
    u = max(0.0, min(1.0, TT / 3.0))
    pos = Vector((0.25, 6.45, 1.63)).lerp(Vector((1.25, 8.7, 1.78)), u); look = Vector((0.8, 7.6, 1.5)).lerp(Vector((1.7, 10.2, 1.85)), u)
    pos += Vector((0.005 * math.sin(TT * 157), 0.004 * math.sin(TT * 131 + 1), 0.02 * math.sin(TT * 7.3) + 0.005 * math.sin(TT * 173)))
    cam.location = pos; cam.rotation_euler = (look - pos).to_track_quat('-Z', 'Y').to_euler(); cam.rotation_euler.rotate_axis('Z', 0.1 * math.sin(TT * 2.1))
    cd.lens = 14; cd.clip_start = 0.01; cd.dof.use_dof = True; cd.dof.focus_distance = 0.35 + 0.3 * u; cd.dof.aperture_fstop = 1.4
    (kc, L) = KS[1]; f = L / max(kc[1].x, kc[1].y); sp = Vector((0.75, 7.6 + 6.0 * (1.5 - TT), 2.35))   # 초속 6m 로 다가와 1.5초에 머리 위
    place(kc, sp, (0.05, 0.25, 0.0), f); point(sp + Vector((0, 1.4, 0)), 150, (0.5, 0.7, 1.0), 0.3)
if '--꿀벌' in A:
    t = float(opt('--꿀벌', '0')); ts = [k[0] for k in BEE]
    pos = _cr(ts, [k[1] for k in BEE], t); look = _cr(ts, [k[2] for k in BEE], t)
    pos += Vector((0.006 * math.sin(t * 157), 0.004 * math.sin(t * 131 + 1), 0.025 * math.sin(t * 7.3) + 0.006 * math.sin(t * 173)))   # 날갯짓 떨림 + 둥실
    cam.location = pos; q = (look - pos).to_track_quat('-Z', 'Y'); cam.rotation_euler = q.to_euler()
    cam.rotation_euler.rotate_axis('Z', 0.12 * math.sin(t * 1.9))                                                   # 몸을 기울이며 도는 느낌
    cd.lens = float(opt('--렌즈', '14')); cd.dof.use_dof = True; cd.dof.focus_distance = max(0.15, (look - pos).length * 0.55); cd.dof.aperture_fstop = 1.4
    cd.clip_start = 0.01
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMP; sc.cycles.use_denoising = True; sc.cycles.texture_limit_render = '1024'
sc.cycles.volume_bounces = 1; sc.render.resolution_x, sc.render.resolution_y = W, H
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(opt('--노출', '1.0'))
if '--저장' in A: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt('--저장', '')))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('완료', OUT)
