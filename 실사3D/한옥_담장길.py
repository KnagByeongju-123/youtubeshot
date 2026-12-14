# 한옥 담장길 샘플 (사용자 2026-12-14 '이제 샘플로 짧은 담장길을 만들어봐' · '잘라서써도돼' · '직접만들어넣지만 않으면 조각분리해도되고')
# 받은 실측 모델을 잘라 조각으로 씀 — 직접 빚은 건물·담장 없음:
#   담장 = 사직단 남·서·동신문 좌우담장(돌 쌓은 담 + 기와 지붕)에서 문 없는 14m 쯤을 잘라 골목 양옆에
#   담 너머 지붕 = 창덕궁 낙선재 · 경복궁 집경당 서행각, 골목 끝 = 경복궁 건숙문
#   바닥 = Poly Haven grassy_cobblestone(CC0), 나무 = Poly Haven pine_tree_01 · tree_small_02(CC0)
# 출처: 국가유산청 3D 실측모델링(공공데이터포털, 사직단 남신문·건숙문 = 이용허락범위 제한 없음, 나머지 = 공공누리 1유형) → 수익 영상 가능, 설명란 출처
# 사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/한옥_담장길.py -- <결과.png>
#        [--크기 960x540] [--샘플 64] [--렌즈 24] [--그림한도 4096] [--저장 <파일.blend>]
# 메모리: 실측 모델 그림이 8K 여럿이라 15GB 서버에선 --그림한도 4096(기본) 이하로
import bpy, bmesh, sys, math, glob, subprocess, statistics
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]
OUT = A[0]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
W, H = map(int, opt('--크기', '960x540').split('x')); SAMP = int(opt('--샘플', '64')); LENS = float(opt('--렌즈', '24'))
R = 'models/받은자료/'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def obj(path):
    bpy.ops.wm.obj_import(filepath=R + path)
    o = bpy.context.selected_objects[0]; o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)   # 가져올 때 돌린 축을 점에 반영
    sc.collection.objects.unlink(o); return o

def cut(bm, co, no):
    """평면 no 쪽(바깥)을 잘라 버림"""
    g = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=g, plane_co=co, plane_no=no, clear_outer=True)

def 담조각(src, ax, a0, a1, 골목쪽, 이름):
    """긴 담장 모델에서 ax 축 a0~a1 구간을 잘라 담만 남김.
    결과: 담이 x 축을 따라 놓이고, 골목 쪽 담 면이 y=0 (골목은 -y 쪽), 땅이 z=0, 가운데 x=0"""
    me = src.data.copy(); M = Matrix.Identity(4)
    if ax == 1: M = Matrix.Rotation(-math.pi / 2, 4, 'Z')          # 긴 축을 x 로
    if 골목쪽 > 0: M = Matrix.Rotation(math.pi, 4, 'Z') @ M          # 골목 쪽을 -y 로
    me.transform(M)
    if 골목쪽 > 0: a0, a1 = -a1, -a0                                  # 180° 돌린 만큼 구간 위치도 뒤집힘
    vs = [v.co for v in me.vertices if a0 < v.co.x < a1]
    # 가로 단면: 0.1m 칸마다 가장 높은 곳 → 땅보다 0.8m 넘게 높은 칸 = 담
    b = {}
    for v in vs:
        k = round(v.y * 10); b[k] = max(b.get(k, -1e9), v.z)
    ks = sorted(b); 땅 = statistics.median([b[k] for k in ks[:3] + ks[-3:]])
    담 = [k for k in ks if b[k] > 땅 + 0.8]; y0, y1 = 담[0] / 10 - 0.05, 담[-1] / 10 + 0.05
    # 양 끝 땅 높이(골목 쪽 땅 띠 위) → 기울기 바로잡기
    def 끝땅(x):
        zs = [v.co.z for v in me.vertices if abs(v.co.x - x) < 0.6 and y0 - 0.7 < v.co.y < y0 - 0.15]
        return max(zs) if zs else 땅
    z0, z1 = 끝땅(a0 + 0.6), 끝땅(a1 - 0.6)
    bm = bmesh.new(); bm.from_mesh(me)
    cut(bm, (a0, 0, 0), (-1, 0, 0)); cut(bm, (a1, 0, 0), (1, 0, 0))
    cut(bm, (0, y0, 0), (0, -1, 0)); cut(bm, (0, y1, 0), (0, 1, 0))
    bm.to_mesh(me); bm.free()
    c = (a0 + a1) / 2; zc = (z0 + z1) / 2; ang = math.atan2(z1 - z0, a1 - a0)
    me.transform(Matrix.Rotation(ang, 4, 'Y') @ Matrix.Translation((-c, -y0 - 0.05, -zc)))
    bm = bmesh.new(); bm.from_mesh(me); cut(bm, (0, 0, -0.25), (0, 0, -1)); bm.to_mesh(me); bm.free()   # 땅 밑 덩어리 버림
    o = bpy.data.objects.new(이름, me); print(이름, '길이', round(a1 - a0, 1), '두께', round(y1 - y0, 2), '기울기', round(math.degrees(ang), 2))
    return o

def put(o, loc, rot=0.0, s=1.0, copy=True):
    if copy: o = o.copy()
    sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (0, 0, rot); o.scale = (s, s, s); return o

# ── 담장 조각 ──
남 = obj('15092135_사직단_남신문및좌우담장/S_SM_low.obj')
서 = obj('15115304_사직단_서신문및좌우담장/W_SM_low.obj')
동 = obj('15115301_사직단_동신문및좌우담장/E_SM_low.obj')
L1 = 담조각(남, 0, 4, 18, -1, '담_남1')
L2 = 담조각(서, 0, -30, -16, -1, '담_서1')
R1 = 담조각(동, 1, 4, 18, -1, '담_동1')
R2 = 담조각(서, 0, 16, 30, 1, '담_서2')
for o in (남, 서, 동): bpy.data.meshes.remove(o.data)

폭 = 3.2; 굽음 = math.radians(9)
# 골목: 카메라 쪽(x=0)에서 +x 로 뻗고, 7m 쯤에서 살짝 왼쪽으로 굽음
put(L1, (7, 폭 / 2, 0), 0, copy=False)                                # 왼쪽 담(면이 -y = 골목을 봄)
put(R1, (7, -폭 / 2, 0), math.pi, copy=False)                         # 오른쪽 담(180° 돌려 면이 +y)
ex, ey = 14, 0
put(L2, (ex + 7 * math.cos(굽음), 폭 / 2 + 7 * math.sin(굽음) + 0.05, 0), 굽음, copy=False)
put(R2, (ex + 7 * math.cos(굽음), -폭 / 2 + 7 * math.sin(굽음) - 0.05, 0), math.pi + 굽음, copy=False)

# ── 담 너머 한옥 지붕 · 골목 끝 문 ──
def 건물(path, loc, rot, 땅높이):
    o = obj(path); me = o.data
    zs = sorted(v.co.z for v in me.vertices)
    me.transform(Matrix.Translation((0, 0, -zs[int(len(zs) * 0.02)])))   # 바닥(아래 2%)을 0 으로
    return put(o, (loc[0], loc[1], 땅높이), rot, copy=False)
건물('15114607_창덕궁_낙선재/NakSJ_low.obj', (9, 12.5, 0), math.radians(180), -0.6)
건물('15115279_경복궁_집경당_서행각/JGD_W_HG_low.obj', (14, -8.0, 0), 0, -0.2)
건물('15092144_경복궁_건숙문/GSM_L.obj', (30, 2.6, 0), math.radians(90) + 굽음, -0.15)

# ── 바닥: 막돌 판석(Poly Haven grassy_cobblestone, 사이사이 풀) — 갈색을 덜어 회색 돌로 ──
if not glob.glob('models/polyhaven/grassy_cobblestone/*.blend'):
    subprocess.run(['.supertonic_venv/bin/python', '-X', 'utf8', '실사3D/폴리헤이븐_받기.py', 'grassy_cobblestone', '2k'], check=True)
with bpy.data.libraries.load(glob.glob('models/polyhaven/grassy_cobblestone/*.blend')[0], link=False) as (src, dst):
    dst.materials = list(src.materials)
GR = dst.materials[0]; nt = GR.node_tree
bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); lk = bs.inputs['Base Color'].links[0]
hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.45; hs.inputs['Value'].default_value = 1.1
nt.links.new(lk.from_socket, hs.inputs['Color']); nt.links.new(hs.outputs['Color'], bs.inputs['Base Color'])
bpy.ops.mesh.primitive_plane_add(size=1); g = bpy.context.active_object
g.scale = (70, 50, 1); g.location = (15, 0, 0.01); bpy.ops.object.transform_apply(scale=True)
g.data.materials.append(GR)
for l in g.data.uv_layers[0].data: l.uv = (l.uv[0] * 35, l.uv[1] * 25)      # 그림 한 장 = 2m

# ── 나무 ──
def ph(name):
    if not glob.glob(f'models/polyhaven/{name}/{name}_1k.blend'):
        subprocess.run(['.supertonic_venv/bin/python', '-X', 'utf8', '실사3D/폴리헤이븐_받기.py', name, '1k'], check=True)
    with bpy.data.libraries.load(glob.glob(f'models/polyhaven/{name}/{name}_1k.blend')[0], link=False) as (src, dst):
        dst.objects = list(src.objects)
    ms = [o for o in dst.objects if o and o.type == 'MESH' and ('LOD' not in o.name or o.name.endswith('LOD0'))]
    for o in ms: sc.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in ms: o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]; bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    vs = [v.co for v in o.data.vertices]
    o.data.transform(Matrix.Translation((-(min(v.x for v in vs) + max(v.x for v in vs)) / 2, -(min(v.y for v in vs) + max(v.y for v in vs)) / 2, -min(v.z for v in vs))))
    sc.collection.objects.unlink(o); o.name = name
    print(name, '높이', round(max(v.z for v in vs) - min(v.z for v in vs), 1)); return o
작은나무 = ph('tree_small_02')   # 소나무(pine_tree_01)는 600MB 라 메모리가 넘쳐 뺌
put(작은나무, (8.5, -2.7, 0), 1.0, 1.3)          # 오른쪽 담 너머로 가지가 넘어옴(감나무 자리)
put(작은나무, (21, -3.4, 0), 2.5, 0.95)
put(작은나무, (34, 4.5, 0), 4.0, 1.6); put(작은나무, (36, -2.5, 0), 0.7, 1.8); put(작은나무, (40, 1, 0), 2.0, 2.0)   # 문 너머 빈 하늘 가림
# 담 밑 풀: 관목 · 고사리 · 덩굴풀(Poly Haven CC0)
import random; random.seed(3)
풀 = [ph('shrub_01'), ph('fern_02'), ph('periwinkle_plant')]
for i in range(20):                                  # 오른쪽 담 밑에 무더기로(카메라 쪽 담, 길 가운데는 비움)
    x = 4.0 + i * 0.55 + random.uniform(-0.2, 0.2); k = random.choice(풀[:2])     # 덩굴풀은 옆으로 넓게 퍼져 길을 덮어 뺌
    put(k, (x, -폭 / 2 + random.uniform(0.05, 0.12), 0), random.uniform(0, 6.28), random.uniform(1.0, 1.4))
for i in range(8):
    x = 3 + i * 1.4 + random.uniform(-0.3, 0.3); k = random.choice(풀[:2])
    put(k, (x, 폭 / 2 - random.uniform(0.05, 0.12), 0), random.uniform(0, 6.28), random.uniform(1.0, 1.4))

# ── 하늘 · 해(늦은 오후) ──
w = bpy.data.worlds.new('하늘'); sc.world = w; w.use_nodes = True; N = w.node_tree.nodes
env = N.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(glob.glob('models/polyhaven/_hdri/kloofendal_48d_partly_cloudy_puresky_1k.hdr')[0])
w.node_tree.links.new(env.outputs['Color'], N['Background'].inputs['Color']); N['Background'].inputs['Strength'].default_value = 0.7
sun = bpy.data.objects.new('해', bpy.data.lights.new('해', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 4.0; sun.data.angle = math.radians(1.5); sun.data.color = (1.0, 0.9, 0.78)
sun.rotation_euler = (math.radians(90 - 30), 0, math.radians(-125))

# ── 카메라: 골목 어귀, 사람 눈높이 ──
cd = bpy.data.cameras.new('카메라'); cd.lens = LENS; cam = bpy.data.objects.new('카메라', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (-0.5, -0.55, 1.5)                                   # 오른쪽 담에 붙어 골목 안쪽을 봄(사용자 참고 사진 구도)
cam.rotation_euler = (Vector((16, -0.3, 2.3)) - cam.location).to_track_quat('-Z', 'Y').to_euler()

sc.render.engine = 'CYCLES'; sc.cycles.texture_limit_render = opt('--그림한도', '4096'); sc.cycles.samples = SAMP; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'AgX'
sc.render.filepath = OUT
if '--저장' in A:
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=opt('--저장', ''), compress=True)
bpy.ops.render.render(write_still=True)
print('저장', OUT)
