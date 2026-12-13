# 산미겔 건축자재로 지은 예시: 고대 돌담길 + 마이산 같은 돌탑 (사용자 2026-12-13 '건축자재로 마이탑같은것도 구성해보게 · 고대 돌담길 같은거라도')
# 돌담·돌탑의 돌은 코드로 빚고 겉면은 산미겔 돌 그림, 길바닥·돌기둥·돌아치·화분은 산미겔 부품 그대로. 비상업용(산미겔) — 설명란 출처.
# 사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/산미겔_돌담길.py <결과.png> [--크기 960x540] [--샘플 64] [--저장 <파일.blend>]
import bpy, bmesh, sys, math, random
from mathutils import Vector, noise
A = sys.argv; OUT = A[A.index('--') + 1] if '--' in A else A[-1]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
W, H = map(int, opt('--크기', '960x540').split('x')); SAMP = int(opt('--샘플', '64'))
LIB = '실사3D/산미겔/산미겔_건축자재.blend'
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

with bpy.data.libraries.load(LIB, link=False) as (src, dst):
    dst.objects = ['아치_02', '아치_03', '화분_01', '화분_02', '화분_03']
    dst.materials = [m for m in src.materials if m in ('material_14', 'material_40', 'material_2', 'material_48')]
P = {o.name: o for o in dst.objects}

def put(name, loc, rot=0, s=1.0):
    o = P[name].copy(); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (0, 0, rot); o.scale = (s, s, s); return o

def img_of(mat):
    return next(n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE')

def box_mat(name, img, scale, tint=(1, 1, 1)):
    """둥근 돌처럼 UV 가 없는 물체에 그림을 사방에서 비춰 입힘(상자 투영)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes
    bs = N['Principled BSDF']; bs.inputs['Roughness'].default_value = 0.85
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale,) * 3
    ti = N.new('ShaderNodeTexImage'); ti.image = img; ti.projection = 'BOX'; ti.projection_blend = 0.3
    oi = N.new('ShaderNodeObjectInfo'); ns = N.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 3
    # 돌마다 밝기·색 조금씩 다르게(돌 하나 = 따로 떨어진 조각 → 조각 무작위 값)
    ga = N.new('ShaderNodeAttribute'); ga.attribute_name = '돌색'
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], ti.inputs['Vector'])
    nt.links.new(ti.outputs['Color'], mix.inputs['A']); nt.links.new(ga.outputs['Color'], mix.inputs['B'])
    nt.links.new(mix.outputs['Result'], bs.inputs['Base Color'])
    bm_ = N.new('ShaderNodeBump'); bm_.inputs['Strength'].default_value = 0.35
    nt.links.new(ti.outputs['Color'], bm_.inputs['Height']); nt.links.new(bm_.outputs['Normal'], bs.inputs['Normal'])
    return m

STONE = box_mat('돌', img_of(bpy.data.materials['material_40']), 1.6)
STONE2 = box_mat('주황돌', img_of(bpy.data.materials['material_2']), 1.2)

def stone(bm, col, c, size, flat=1.0):
    """찌그러진 공 하나 = 돌 하나"""
    r = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
    vs = r['verts']; sd = Vector((random.random() * 50, random.random() * 50, random.random() * 50))
    for v in vs:
        p = v.co.copy(); n = noise.noise(p * 1.3 + sd) * 0.22 + noise.noise(p * 3 + sd) * 0.06
        q = p * (1 + n)
        q.x = max(-1, min(1, q.x * 1.25)) * size[0] / 2; q.y = max(-1, min(1, q.y * 1.25)) * size[1] / 2; q.z = max(-1, min(1, q.z * 1.25)) * size[2] / 2 * flat
        v.co = q + Vector(c)
    # 깨진 돌처럼 2~3 군데를 평면으로 잘라냄
    for _ in range(random.randint(2, 3)):
        geom = list({e for v in vs if v.is_valid for e in v.link_edges}) + [v for v in vs if v.is_valid] + list({f for v in vs if v.is_valid for f in v.link_faces})
        nv = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-0.6, 0.6))).normalized()
        cut = Vector(c) + Vector((nv.x * size[0], nv.y * size[1], nv.z * size[2] * flat)) * random.uniform(0.3, 0.42)
        r2 = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=cut, plane_no=nv, clear_outer=True)
        ed = [e for e in r2['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        if ed:
            try: bmesh.ops.edgeloop_fill(bm, edges=ed)
            except Exception: pass
        vs = [v for v in vs if v.is_valid] + [v for v in r2['geom_cut'] if isinstance(v, bmesh.types.BMVert)]
    t = random.uniform(0.55, 1.0); tint = (t * random.uniform(0.92, 1.05), t * random.uniform(0.9, 1.0), t * random.uniform(0.85, 0.98), 1)
    for f in {f for v in vs if v.is_valid for f in v.link_faces}:
        for l in f.loops: l[col] = tint

def new_obj(name, mat):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); col = bm.loops.layers.color.new('돌색'); return me, bm, col

def finish(me, bm, mat, name):
    bm.to_mesh(me); bm.free(); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = False
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o

# 1) 길바닥: 산미겔 돌바닥 겉면
L = 18.0; PW = 2.8
bpy.ops.mesh.primitive_plane_add(size=1); g = bpy.context.object; g.name = '돌길'; g.scale = (PW + 0.4, L, 1); g.location = (0, L / 2 - 2, 0)
bpy.ops.object.transform_apply(scale=True)
for lp in g.data.uv_layers[0].data: lp.uv = (lp.uv.x * (PW + 0.4) / 1.5, lp.uv.y * L / 1.5)
g.data.materials.append(bpy.data.materials['material_14'])
# 길 밖 흙·풀
bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 150, -0.01)); gr = bpy.context.object
gm = bpy.data.materials.new('풀흙'); gm.use_nodes = True; gn = gm.node_tree.nodes
ns = gn.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 8; cr = gn.new('ShaderNodeValToRGB')
cr.color_ramp.elements[0].color = (0.10, 0.09, 0.05, 1); cr.color_ramp.elements[1].color = (0.16, 0.22, 0.07, 1)
gm.node_tree.links.new(ns.outputs['Fac'], cr.inputs['Fac']); gm.node_tree.links.new(cr.outputs['Color'], gn['Principled BSDF'].inputs['Base Color'])
gr.data.materials.append(gm)

# 먼 언덕과 귀 모양 두 봉우리
bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=80, size=1, location=(0, 0, 0)); hl = bpy.context.object; hl.name = '먼산'
for v in hl.data.vertices:
    x = v.co.x * 600; y = v.co.y * 420 + 190
    h = max(0, noise.noise(Vector((x / 60, y / 60, 1))) * 14 + 8) * min(1, max(0, (y - 25) / 60))
    for px, pw, ph in ((-95, 22, 78), (-52, 18, 64)):   # 두 봉우리
        dd = math.hypot((x - px) / pw, (y - 330) / (pw * 1.3)); h = max(h, ph * max(0, 1 - dd ** 1.6) * (1 + 0.06 * noise.noise(Vector((x / 4, y / 4, 3)))))
    v.co = Vector((x, y, h - 0.5))
hm = bpy.data.materials.new('먼산'); hm.use_nodes = True; hn = hm.node_tree.nodes; hk = hm.node_tree.links
# 숲 색(얼룩) → 멀수록 하늘색으로 흐려짐(대기 원근)
ns2 = hn.new('ShaderNodeTexNoise'); ns2.inputs['Scale'].default_value = 0.05; ns2.inputs['Detail'].default_value = 8
cr2 = hn.new('ShaderNodeValToRGB'); cr2.color_ramp.elements[0].color = (0.012, 0.03, 0.012, 1); cr2.color_ramp.elements[1].color = (0.05, 0.065, 0.03, 1)
hk.new(ns2.outputs['Fac'], cr2.inputs['Fac'])
cd = hn.new('ShaderNodeCameraData'); mr = hn.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 30; mr.inputs['From Max'].default_value = 900; mr.inputs['To Max'].default_value = 0.6
hk.new(cd.outputs['View Distance'], mr.inputs['Value'])
mx2 = hn.new('ShaderNodeMix'); mx2.data_type = 'RGBA'; mx2.inputs['B'].default_value = (0.3, 0.38, 0.48, 1)
hk.new(mr.outputs['Result'], mx2.inputs['Factor']); hk.new(cr2.outputs['Color'], mx2.inputs['A']); hk.new(mx2.outputs['Result'], hn['Principled BSDF'].inputs['Base Color'])
hn['Principled BSDF'].inputs['Roughness'].default_value = 1
hl.data.materials.append(hm)
for p in hl.data.polygons: p.use_smooth = True
# 2) 양쪽 돌담 (메쌓기: 아래는 큰 돌, 위로 갈수록 작게, 줄마다 엇갈림)
for side in (-1, 1):
    me, bm, col = new_obj('돌담', STONE)
    x0 = side * (PW / 2 + 0.45)
    z = 0.0
    for row in range(6):
        h = 0.30 - row * 0.025; y = -2 + random.uniform(0, 0.3) + (row % 2) * 0.2
        top = 1.45 + 0.25 * math.sin(row)  # 담 높이 1.4~1.6m
        if z > 1.45: break
        while y < L - 2.2:
            w = random.uniform(0.35, 0.6) * (1.15 - row * 0.06)
            stone(bm, col, (x0 + random.uniform(-0.05, 0.05), y + w / 2, z + h / 2), (random.uniform(0.55, 0.7), w * 1.12, h * 1.15))
            y += w * 0.93
        z += h * 0.86
    # 담 꼭대기 갓돌(납작한 돌)
    y = -2
    while y < L - 2.2:
        w = random.uniform(0.4, 0.7); stone(bm, col, (x0, y + w / 2, z + 0.05), (0.75, w * 1.1, 0.16)); y += w * 0.9
    finish(me, bm, STONE, '돌담')

# 3) 마이산 같은 돌탑: 길 끝 쪽 담 너머에 큰 탑 둘 + 길가 작은 탑
def tower(base, height, r0, name, mat):
    me, bm, col = new_obj(name, mat); z = 0.0; rr = r0
    while z < height:
        k = max(1, int(2 * math.pi * rr / 0.32)) if rr > 0.2 else 1
        h = random.uniform(0.12, 0.2) * (0.7 + 0.5 * rr / r0)
        for i in range(k):
            a = 2 * math.pi * (i + random.random() * 0.3) / k + z
            c = (base[0] + rr * math.cos(a), base[1] + rr * math.sin(a), base[2] + z + h / 2) if k > 1 else (base[0], base[1], base[2] + z + h / 2)
            s = max(0.14, min(0.42, 2 * math.pi * rr / k * 1.15)) if k > 1 else rr * 2.2 + 0.12
            stone(bm, col, c, (s, s * random.uniform(0.8, 1.0), h * 1.25))
        if k > 1:  # 속 채움
            stone(bm, col, (base[0], base[1], base[2] + z + h / 2), (rr * 1.9, rr * 1.9, h * 1.2))
        z += h * 0.82; rr = r0 * (1 - z / height) ** 1.15
    # 꼭대기 뾰족한 돌
    stone(bm, col, (base[0], base[1], base[2] + z + 0.12), (0.16, 0.14, 0.32))
    return finish(me, bm, mat, name)
tower((-3.6, 13.5, 0), 4.2, 1.15, '돌탑_큰', STONE)
tower((3.9, 15.5, 0), 3.4, 0.95, '돌탑_큰2', STONE)
tower((-1.15, 6.5, 0), 0.9, 0.28, '돌탑_작은', STONE2)
tower((1.2, 9.8, 0), 0.7, 0.22, '돌탑_작은2', STONE)

# 4) 산미겔 돌기둥 + 돌아치 = 길 문
for x in (-1.6, 1.6):
    put('아치_03', (x, 3.0, 0))
arch = put('아치_02', (0, 3.0, 2.70), rot=math.pi / 2, s=0.98)
# 5) 산미겔 화분들 담 밑에
for nm, p in (('화분_01', (-1.15, 1.2, 0)), ('화분_02', (1.15, 4.6, 0)), ('화분_01', (-1.15, 8.6, 0)), ('화분_03', (1.12, 12.0, 0))):
    put(nm, p)

# 빛·하늘·카메라
w = bpy.data.worlds.new('하늘'); sc.world = w; w.use_nodes = True; N = w.node_tree.nodes
sky = N.new('ShaderNodeTexSky')
try: sky.sky_type = 'NISHITA'
except Exception: pass
try: sky.sun_elevation = math.radians(16); sky.sun_rotation = math.radians(205)
except Exception: pass
w.node_tree.links.new(sky.outputs['Color'], N['Background'].inputs['Color']); N['Background'].inputs['Strength'].default_value = 0.35
sun = bpy.data.objects.new('해', bpy.data.lights.new('해', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.2; sun.data.color = (1, 0.82, 0.6); sun.data.angle = math.radians(2); sun.rotation_euler = (math.radians(72), 0, math.radians(205))
cam = bpy.data.objects.new('카메라', bpy.data.cameras.new('카메라')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = float(opt('--렌즈', '28')); cam.location = (0.3, -4.2, 1.6)
cam.rotation_euler = (Vector((-0.6, 14, 2.6)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMP; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'AgX'
sc.render.filepath = OUT
if '--저장' in A: bpy.ops.wm.save_as_mainfile(filepath=opt('--저장', ''))
bpy.ops.render.render(write_still=True)
print('완료', OUT)
