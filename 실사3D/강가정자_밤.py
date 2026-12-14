# 강가 정자 밤 풍경 (사용자 2026-12-14 참고 그림 '이런분위기 배경을 만들어줘' — 별 가득한 밤하늘·은하수·보름달, 강가 언덕 정자(불빛), 소나무, 돌계단, 물에 비친 달빛, 먼 산·다리 불빛)
# 부품: 정자 = 한국부품세트 취한정(국가유산청 실측, 공공누리 1유형), 소나무·바위·풀 = Poly Haven(CC0) pine_tree_01·rock_moss_set_01·grass_medium_02,
#       하늘 = ESO 은하수 전체 하늘 사진(ESO/S. Brunier, CC BY 4.0 — 설명란 출처 "은하수: ESO/S. Brunier"), 바닥 겉면 = Poly Haven leafy_grass(CC0)
#       땅·강물·먼 산 능선은 지형이라 코드로 빚음(건물은 직접 짓지 않음), 달 = 빛나는 공
# 사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/강가정자_밤.py -- <결과.png>
#        [--크기 960x540] [--샘플 64] [--렌즈 26] [--노출 0.6] [--새벽 2 (2 = 동틀녘 기본, 1 = 새벽 푸른빛, 0 = 한밤)] [--정자불 1] [--물안개 0.04] [--그림한도 4096] [--저장 <파일.blend>]
import bpy, bmesh, sys, math, glob, random, os
from mathutils import Vector, Matrix, noise
A = sys.argv[sys.argv.index('--') + 1:]
OUT = A[0]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
W, H = map(int, opt('--크기', '960x540').split('x')); SAMP = int(opt('--샘플', '64')); LENS = float(opt('--렌즈', '26'))
random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
def link(o): sc.collection.objects.link(o); return o

def mat(name, col, rough=0.8, emit=None, strength=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = strength
    return m

# ── 지형: 왼쪽 앞 언덕(정자 자리) → 물가로 내려감, 강 건너 낮은 둔치 ──
def 높이(x, y):
    shore = 1.5 + 0.12 * y + 2.5 * math.sin(y * 0.05)          # 이쪽 물가 선
    d = shore - x                                                # 물가에서 땅 안쪽으로 들어간 거리
    h = -0.6 if d < 0 else min(3.2, 0.25 + d * 0.35) + 0.6 * max(0, min(1, (d - 4) / 6)) * noise.noise(Vector((x * 0.08, y * 0.08, 0)))
    if d < 0: h = -0.6 - min(1.5, -d * 0.2)                      # 물 밑으로
    far = x - (55 + 0.35 * y)                                    # 강 건너 둔치
    if far > 0: h = max(h, min(1.2, far * 0.15) + 0.3 * noise.noise(Vector((x * 0.05, y * 0.05, 1))))
    return h
bm = bmesh.new(); NX, NY = 160, 160; X0, X1, Y0, Y1 = -45, 140, -6, 260
vs = [[bm.verts.new((X0 + (X1 - X0) * i / NX, Y0 + (Y1 - Y0) * j / NY, 0)) for j in range(NY + 1)] for i in range(NX + 1)]
for i in range(NX + 1):
    for j in range(NY + 1): v = vs[i][j]; v.co.z = 높이(v.co.x, v.co.y)
for i in range(NX):
    for j in range(NY): bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
me = bpy.data.meshes.new('땅'); bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = True
땅 = link(bpy.data.objects.new('땅', me))
bpy.context.view_layer.objects.active = 땅; 땅.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.cube_project(cube_size=3); bpy.ops.object.mode_set(mode='OBJECT')
with bpy.data.libraries.load(glob.glob('models/polyhaven/leafy_grass/*.blend')[0], link=False) as (src, dst): dst.materials = list(src.materials)
GM = dst.materials[0]; _b = next(n for n in GM.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); _lk = _b.inputs['Base Color'].links[0]
_hs = GM.node_tree.nodes.new('ShaderNodeHueSaturation'); _hs.inputs['Value'].default_value = 0.2; _hs.inputs['Saturation'].default_value = 1.1
GM.node_tree.links.new(_lk.from_socket, _hs.inputs['Color']); GM.node_tree.links.new(_hs.outputs['Color'], _b.inputs['Base Color'])
땅.data.materials.append(GM)

# 강물: 거의 거울(달빛 길이 생기게 잔물결)
bpy.ops.mesh.primitive_plane_add(size=1, location=(50, 200, -0.05)); 물 = bpy.context.object; 물.name = '강물'; 물.scale = (500, 700, 1)
wm = bpy.data.materials.new('강물'); wm.use_nodes = True; N = wm.node_tree.nodes; L = wm.node_tree.links; b = N['Principled BSDF']
b.inputs['Base Color'].default_value = (0.005, 0.012, 0.02, 1); b.inputs['Roughness'].default_value = 0.1; b.inputs['IOR'].default_value = 1.33
tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 0.35, 1)   # 앞뒤로 늘어진 물결
nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 6
bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25; bp.inputs['Distance'].default_value = 0.02
L.new(tc.outputs['Object'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], nz.inputs['Vector']); L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
물.data.materials.append(wm)

# 먼 산 능선 세 겹(멀수록 옅은 푸른빛)
def 산(dist, hmax, seed, col):
    bm = bmesh.new(); n = 220; top = []; bot = []
    for i in range(n + 1):
        a = math.radians(-75 + 170 * i / n)                     # 카메라 앞 왼쪽 ~ 오른쪽
        x, y = math.sin(a) * dist + 30, math.cos(a) * dist
        h = hmax * (0.45 + 0.55 * (noise.noise(Vector((i * 0.025, seed, 0))) * 0.5 + 0.5)) + hmax * 0.25 * noise.noise(Vector((i * 0.1, seed, 3)))
        top.append(bm.verts.new((x, y, h))); bot.append(bm.verts.new((x, y, -5)))
    for i in range(n): bm.faces.new((bot[i], bot[i + 1], top[i + 1], top[i]))
    me = bpy.data.meshes.new('산'); bm.to_mesh(me); bm.free(); o = link(bpy.data.objects.new('산', me)); o.data.materials.append(mat('산', col, 0.9, col, 0.6)); return o   # 먼 산은 밤안개 빛이 살짝 돌게
산(500, 55, 1, (0.012, 0.02, 0.025)); 산(800, 95, 2, (0.03, 0.045, 0.065)); 산(1150, 130, 3, (0.05, 0.07, 0.1))

# ── 정자(취한정) · 불빛 ──
with bpy.data.libraries.load('실사3D/한국부품세트/한국부품세트_정자.blend', link=False) as (src, dst): dst.objects = ['취한정']
JX, JY = -6.0, 30.0
정자 = link(dst.objects[0]); 정자.location = (JX, JY, 높이(JX, JY) - 0.15); 정자.rotation_euler = (0, 0, math.radians(15))
for dx, dy in ((0, 0), (1.0, 0.8), (-1.0, -0.6)):
    l = link(bpy.data.objects.new('정자불', bpy.data.lights.new('정자불', 'POINT'))); l.data.energy = 90 * float(opt('--정자불', '1')); l.data.color = (1.0, 0.62, 0.3); l.data.shadow_soft_size = 0.3
    l.location = (JX + dx, JY + dy, 정자.location.z + 2.3)

# ── Poly Haven 부품 ──
def ph(name, objs, join=False):
    f = glob.glob(f'models/polyhaven/{name}/*.blend')[0]
    with bpy.data.libraries.load(f, link=False) as (src, dst): dst.objects = [o for o in objs if o in src.objects]
    objs_ = [o for o in dst.objects if o.type == 'MESH']
    if join:                                                     # 여러 조각(줄기·잎)을 한 덩어리로
        for o in objs_: link(o)
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs_: o.select_set(True)
        bpy.context.view_layer.objects.active = objs_[0]; bpy.ops.object.join(); objs_ = [objs_[0]]
        for o in objs_: sc.collection.objects.unlink(o)
    out = []
    for o in objs_:
        if o.type != 'MESH': continue
        link(o); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        vs = [v.co for v in o.data.vertices]
        o.data.transform(Matrix.Translation((-(min(v.x for v in vs) + max(v.x for v in vs)) / 2, -(min(v.y for v in vs) + max(v.y for v in vs)) / 2, -min(v.z for v in vs))))
        sc.collection.objects.unlink(o); out.append(o)
    return out
def put(o, x, y, rot=None, s=1.0, dz=0.0):
    c = o.copy(); link(c); c.location = (x, y, 높이(x, y) + dz); c.rotation_euler = (0, 0, random.uniform(0, 6.28) if rot is None else rot); c.scale = (s, s, s); return c
소나무 = ph('pine_tree_01', ['pine_tree_01_a_LOD1'])[0]
put(소나무, -10, 17, 0.6, 1.0, -0.2)
put(소나무, -15, 38, 2.0, 1.15, -0.2)
버들 = ph('tree_small_02', ['tree_small_02_trunk', 'tree_small_02_LOD0'] + [f'tree_small_02_leaves_{c}_LOD0' for c in 'abcd'], join=True)[0]
put(버들, 2.2, 34, 1.0, 1.2, -0.3)   # 물가 나무(참고 그림의 버드나무 자리)
바위 = ph('rock_moss_set_01', [f'rock_moss_set_01_rock0{i}' for i in range(1, 7)])
for y in range(4, 46, 2):                                        # 물가를 따라 바위
    x = 1.5 + 0.12 * y + 2.5 * math.sin(y * 0.05) + random.uniform(-0.8, 0.3)
    put(random.choice(바위), x, y + random.uniform(-0.5, 0.5), None, random.uniform(0.6, 1.4), -0.3)
for k in range(7):                                               # 정자로 오르는 돌계단(바위를 납작하게)
    t = k / 6; x = 0.5 + (JX + 2 - 0.5) * t; y = 12 + (JY - 4 - 12) * t
    s = put(바위[k % 6], x, y, 0.3, 0.9, -0.15); s.scale = (1.1, 0.8, 0.3)
풀 = ph('grass_medium_02', [f'grass_medium_02_{c}' for c in 'abcde'])
for _ in range(1400):
    x, y = random.uniform(-22, 5), (random.uniform(-1, 50) if random.random() < 0.6 else random.uniform(-1, 14))   # 카메라 앞을 더 촘촘히
    if 높이(x, y) < -0.2: continue
    if math.hypot(x - JX, y - JY) < 5: continue
    put(random.choice(풀), x, y, None, random.uniform(2.5, 4.5))

# 강 건너 마을·다리 불빛(작은 빛 점) + 다리
lm = mat('먼불빛', (0, 0, 0), 1, (1.0, 0.7, 0.35), 12)
for i in range(26):
    x = 58 + 0.35 * 190 + random.uniform(-30, 30); y = 180 + random.uniform(-25, 25)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=random.uniform(0.15, 0.3), location=(x, y, 높이(x, y) + random.uniform(1, 4)) if False else (x, y, 1.5 + random.uniform(0, 3)), segments=8, ring_count=6); bpy.context.object.data.materials.append(lm)
for i in range(9):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.35, location=(20 + i * 6, 230, 4.5), segments=8, ring_count=6); bpy.context.object.data.materials.append(lm)

# ── 하늘: 남색 그라데이션 + 은하수 사진 · 보름달 ──
w = bpy.data.worlds.new('밤하늘'); sc.world = w; w.use_nodes = True; WN = w.node_tree.nodes; WL = w.node_tree.links
tc = WN.new('ShaderNodeTexCoord'); nv = WN.new('ShaderNodeVectorMath'); nv.operation = 'NORMALIZE'; WL.new(tc.outputs['Generated'], nv.inputs[0])
sp = WN.new('ShaderNodeSeparateXYZ'); WL.new(nv.outputs[0], sp.inputs[0])
cr = WN.new('ShaderNodeValToRGB'); WL.new(sp.outputs['Z'], cr.inputs[0]); e = cr.color_ramp.elements
DAWN = float(opt('--새벽', '2'))                               # 새벽감(사용자 2026-12-14 '새벽감'): 지평선이 푸르스름하게 밝아 옴 + 동쪽 낮은 하늘에 옅은 분홍빛, 물안개. 0 이면 한밤
if DAWN >= 2:                                                    # 동틀녘(사용자 2026-12-14 '동틀녘이 낫겠어', 기본): 지평선 복숭아빛 → 보랏빛 → 푸름 → 남색, 별·은하수는 옅게
    e[0].position = 0.0; e[0].color = (0.62, 0.36, 0.22, 1); e[1].position = 0.55; e[1].color = (0.02, 0.035, 0.085, 1)
    for p_, c_ in ((0.05, (0.36, 0.27, 0.36, 1)), (0.14, (0.13, 0.17, 0.32, 1)), (0.3, (0.05, 0.08, 0.17, 1))): x_ = e.new(p_); x_.color = c_
elif DAWN > 0:
    e[0].position = 0.0; e[0].color = (0.16, 0.22, 0.34, 1); e[1].position = 0.5; e[1].color = (0.004, 0.006, 0.018, 1)
    for p_, c_ in ((0.06, (0.07, 0.11, 0.2, 1)), (0.18, (0.018, 0.03, 0.065, 1))): x_ = e.new(p_); x_.color = c_
else:
    e[0].position = 0.0; e[0].color = (0.035, 0.06, 0.11, 1); e[1].position = 0.45; e[1].color = (0.004, 0.006, 0.016, 1)
MAPF = 'models/별지도/eso0932a_large.jpg'
C = Vector((0.15, 1.0, 0.55)).normalized()                       # 은하 한가운데: 화면 가운데 위
T = Vector((0.6, 0.0, 0.8)); T = (T - C * T.dot(C)).normalized()  # 띠가 거의 세로로(참고 그림)
Nn = C.cross(T).normalized(); Ey = Nn.cross(C); comps = []
for row in (C, Ey, Nn):
    dp = WN.new('ShaderNodeVectorMath'); dp.operation = 'DOT_PRODUCT'; WL.new(nv.outputs[0], dp.inputs[0]); dp.inputs[1].default_value = row; comps.append(dp)
cx = WN.new('ShaderNodeCombineXYZ')
for i, c in enumerate(comps): WL.new(c.outputs['Value'], cx.inputs[i])
et = WN.new('ShaderNodeTexEnvironment'); et.image = bpy.data.images.load(os.path.abspath(MAPF)); WL.new(cx.outputs[0], et.inputs['Vector'])
gm = WN.new('ShaderNodeGamma'); gm.inputs['Gamma'].default_value = 1.5; WL.new(et.outputs['Color'], gm.inputs['Color'])
fd = WN.new('ShaderNodeMapRange'); WL.new(sp.outputs['Z'], fd.inputs[0]); fd.inputs[1].default_value = 0.02; fd.inputs[2].default_value = 0.2; fd.inputs[4].default_value = 0.45 if DAWN >= 2 else 1.6
mm = WN.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; mm.inputs['Factor'].default_value = 1; WL.new(gm.outputs['Color'], mm.inputs[6]); WL.new(fd.outputs[0], mm.inputs[7])
ad = WN.new('ShaderNodeMix'); ad.data_type = 'RGBA'; ad.blend_type = 'ADD'; ad.inputs['Factor'].default_value = 1; WL.new(cr.outputs['Color'], ad.inputs[6]); WL.new(mm.outputs[2], ad.inputs[7])
SKY = ad.outputs[2]
if DAWN > 0:
    dd = WN.new('ShaderNodeVectorMath'); dd.operation = 'DOT_PRODUCT'; WL.new(nv.outputs[0], dd.inputs[0]); dd.inputs[1].default_value = Vector((-0.35, 1.0, 0.0)).normalized()   # 동쪽 = 화면 가운데 조금 왼쪽(정자 너머)
    dr = WN.new('ShaderNodeMapRange'); WL.new(dd.outputs['Value'], dr.inputs[0]); dr.inputs[1].default_value = 0.35; dr.inputs[2].default_value = 1.0
    hz = WN.new('ShaderNodeMapRange'); WL.new(sp.outputs['Z'], hz.inputs[0]); hz.inputs[1].default_value = 0.0; hz.inputs[2].default_value = 0.14; hz.inputs[3].default_value = 1.0; hz.inputs[4].default_value = 0.0
    gl = WN.new('ShaderNodeMath'); gl.operation = 'MULTIPLY'; WL.new(dr.outputs[0], gl.inputs[0]); WL.new(hz.outputs[0], gl.inputs[1])
    gk = WN.new('ShaderNodeMath'); gk.operation = 'MULTIPLY'; WL.new(gl.outputs[0], gk.inputs[0]); gk.inputs[1].default_value = 2.2 if DAWN >= 2 else 0.35
    gc = WN.new('ShaderNodeMix'); gc.data_type = 'RGBA'; gc.blend_type = 'MULTIPLY'; gc.inputs['Factor'].default_value = 1; WL.new(gk.outputs[0], gc.inputs[6]); gc.inputs[7].default_value = (1.0, 0.5, 0.22, 1) if DAWN >= 2 else (1.0, 0.55, 0.45, 1)
    a3 = WN.new('ShaderNodeMix'); a3.data_type = 'RGBA'; a3.blend_type = 'ADD'; a3.inputs['Factor'].default_value = 1; WL.new(SKY, a3.inputs[6]); WL.new(gc.outputs[2], a3.inputs[7]); SKY = a3.outputs[2]
WL.new(SKY, WN['Background'].inputs['Color']); WN['Background'].inputs['Strength'].default_value = 1.6 if DAWN > 0 else 1.0

달방향 = Vector((0.5, 1.0, 0.27)).normalized()
bpy.ops.mesh.primitive_uv_sphere_add(radius=22, location=달방향 * 1500, segments=32, ring_count=16); 달 = bpy.context.object; 달.name = '달'
달.data.materials.append(mat('달', (0, 0, 0), 1, (1.0, 0.97, 0.9), 6 if DAWN >= 2 else 30))   # 동틀녘엔 희미한 낮달처럼; 달.visible_shadow = False
sun = link(bpy.data.objects.new('달빛', bpy.data.lights.new('달빛', 'SUN'))); sun.data.energy = 0.35; sun.data.color = (0.7, 0.8, 1.0); sun.data.angle = math.radians(0.6)
sun.rotation_euler = (-달방향).to_track_quat('-Z', 'Y').to_euler()

if DAWN > 0 and float(opt('--물안개', '0.04')) > 0:              # 강 위에 낮게 깔린 물안개(물 위 0~3m, 위로 옅어짐)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(150, 200, 1.5)); fg = bpy.context.object; fg.name = '물안개'; fg.scale = (330, 440, 3.0)
    fm = bpy.data.materials.new('물안개'); fm.use_nodes = True; FN = fm.node_tree.nodes; FL = fm.node_tree.links; FN.remove(FN['Principled BSDF'])
    vo = FN.new('ShaderNodeVolumePrincipled'); vo.inputs['Color'].default_value = (0.75, 0.82, 0.95, 1)
    t_ = FN.new('ShaderNodeTexCoord'); s_ = FN.new('ShaderNodeSeparateXYZ'); FL.new(t_.outputs['Generated'], s_.inputs[0])
    zr = FN.new('ShaderNodeMapRange'); FL.new(s_.outputs['Z'], zr.inputs[0]); zr.inputs[3].default_value = 1.0; zr.inputs[4].default_value = 0.0
    n_ = FN.new('ShaderNodeTexNoise'); n_.inputs['Scale'].default_value = 40; FL.new(t_.outputs['Generated'], n_.inputs['Vector'])
    m1 = FN.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; FL.new(zr.outputs[0], m1.inputs[0]); FL.new(n_.outputs['Fac'], m1.inputs[1])
    m2 = FN.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; FL.new(m1.outputs[0], m2.inputs[0]); m2.inputs[1].default_value = float(opt('--물안개', '0.04'))
    FL.new(m2.outputs[0], vo.inputs['Density']); FL.new(vo.outputs[0], FN['Material Output'].inputs['Volume']); fg.data.materials.append(fm)

# ── 카메라: 물가 아래쪽에서 정자·강·달을 한눈에 ──
cd = bpy.data.cameras.new('카메라'); cd.lens = LENS; cd.clip_end = 3000; cam = link(bpy.data.objects.new('카메라', cd)); sc.camera = cam
cam.location = (-3.0, -2.0, 높이(-3, -2) + 1.7)
cam.rotation_euler = (Vector((12, 60, 4.5)) - cam.location).to_track_quat('-Z', 'Y').to_euler()

sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMP; sc.cycles.use_denoising = True; sc.cycles.texture_limit_render = opt('--그림한도', '4096')
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = float(opt('--노출', '0.6'))
sc.render.filepath = OUT
if '--저장' in A:
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=opt('--저장', ''), compress=True)
bpy.ops.render.render(write_still=True)
print('저장', OUT)
