# 물속 산호초 장면 (사용자 2026-12-16 '물속 장면도 가능한지 허깅페이스에서 찾아봐')
# 산호초 = Hugging Face wildflow/soneva-corals (몰디브 실제 산호초를 잠수부가 찍어 3D 로 만든 것, CC BY 4.0 — 설명란 출처
#          "산호초 3D: Soneva Conservation and Sustainability Maldives & Wildflow (CC BY 4.0)")
#   받기: curl -L -o models/받은자료/산호초_wildflow/hb_lod2.ply https://huggingface.co/datasets/wildflow/soneva-corals/resolve/main/maldives_soneva_hb_20260304/splats/ply/lod2.ply
#   (lod4 6MB · lod3 28MB · lod2 126MB · lod1 524MB · lod0 2GB — 숫자가 작을수록 촘촘)
# 3D 가우시안 스플랫(점 하나하나가 색 있는 흐린 덩어리)을 블렌더 Cycles 가 그릴 수 있게 '색 있는 작은 공(점 구름)'으로 바꿔 그림
#   + 물속 느낌: 푸른 물 안개(부피), 위에서 들어오는 햇빛 줄기, 떠다니는 부유물
# 사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/물속_산호초.py -- <결과.png>
#        [--ply <파일>] [--크기 960x540] [--샘플 48] [--렌즈 24] [--점크기 1.0] [--물안개 0.06] [--카메라 "x,y,z,tx,ty,tz"]
import bpy, sys, math, numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]
OUT = A[0]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
W, H = map(int, opt('--크기', '960x540').split('x')); SAMP = int(opt('--샘플', '48'))
PLY = opt('--ply', 'models/받은자료/산호초_wildflow/hb_lod2.ply')
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ── 스플랫 PLY 읽기 ──
with open(PLY, 'rb') as f:
    head = b''
    while not head.endswith(b'end_header\n'): head += f.readline()
    props = [l.split()[-1].decode() for l in head.split(b'\n') if l.startswith(b'property')]
    n = int([l for l in head.split(b'\n') if l.startswith(b'element vertex')][0].split()[-1])
    D = np.frombuffer(f.read(n * 4 * len(props)), dtype='<f4').reshape(n, len(props))
c = {p: D[:, i] for i, p in enumerate(props)}
xyz = np.stack([c['x'], c['y'], c['z']], 1).astype(np.float64)
alpha = 1 / (1 + np.exp(-c['opacity']))
col = np.clip(0.5 + 0.28209479 * np.stack([c['f_dc_0'], c['f_dc_1'], c['f_dc_2']], 1), 0, 1)
size = np.exp(np.stack([c['scale_0'], c['scale_1'], c['scale_2']], 1)).mean(1)
keep = (alpha > 0.35) & (size < np.percentile(size, 99))          # 흐린 점·너무 큰 점은 버림
xyz, col, size = xyz[keep], col[keep], size[keep]
# 바닥 면 찾기(가장 덜 퍼진 방향 = 위) → z 위로 세우고 가운데를 원점으로
cen = np.median(xyz, 0); X = xyz - cen
u, s, vt = np.linalg.svd(X[::max(1, len(X) // 20000)], full_matrices=False)
up = vt[2]
if np.mean(X @ up > 0) > 0.5: up = -up                              # 점이 많은 쪽(바닥)이 아래
ax = vt[0]; ay = np.cross(up, ax); R = np.stack([ax, ay, up])
P = X @ R.T
P[:, 2] -= np.percentile(P[:, 2], 2)
print('점', len(P), '범위', P.min(0).round(2), P.max(0).round(2), '점 크기 중간', round(float(np.median(size)), 4))

me = bpy.data.meshes.new('산호초'); me.vertices.add(len(P)); me.vertices.foreach_set('co', P.astype(np.float32).ravel())
a = me.attributes.new('색', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[col, np.ones(len(col))].astype(np.float32).ravel())
r = me.attributes.new('반지름', 'FLOAT', 'POINT'); r.data.foreach_set('value', (np.clip(size, 0, None) * 1.6 * float(opt('--점크기', '1.0'))).astype(np.float32))
reef = bpy.data.objects.new('산호초', me); sc.collection.objects.link(reef)
gn = bpy.data.node_groups.new('점으로', 'GeometryNodeTree')
gn.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); gn.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
gi = gn.nodes.new('NodeGroupInput'); go = gn.nodes.new('NodeGroupOutput'); mp = gn.nodes.new('GeometryNodeMeshToPoints')
ra = gn.nodes.new('GeometryNodeInputNamedAttribute'); ra.data_type = 'FLOAT'; ra.inputs['Name'].default_value = '반지름'
sm = gn.nodes.new('GeometryNodeSetMaterial')
gn.links.new(gi.outputs[0], mp.inputs['Mesh']); gn.links.new(ra.outputs['Attribute'], mp.inputs['Radius'])
gn.links.new(mp.outputs[0], sm.inputs['Geometry']); gn.links.new(sm.outputs[0], go.inputs[0])
m = bpy.data.materials.new('산호색'); m.use_nodes = True; N = m.node_tree.nodes; b = N['Principled BSDF']
at = N.new('ShaderNodeAttribute'); at.attribute_name = '색'; at.attribute_type = 'GEOMETRY'
m.node_tree.links.new(at.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.7
sm.inputs['Material'].default_value = m
reef.modifiers.new('점', 'NODES').node_group = gn
ext = P.max(0) - P.min(0); top = float(np.percentile(P[:, 2], 98))
L = max(ext[0], ext[1]) * 3

# ── 모래 바닥 (사용자 2026-12-16 '모래 바닥이랑 물고기 넣어줘'): Poly Haven coast_sand_01(CC0), 산호초 밑동이 살짝 묻히게 ──
SAND = 'models/polyhaven/coast_sand_01/textures/coast_sand_01_'
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, float(opt('--모래높이', '0.08')))); sd = bpy.context.object; sd.name = '모래'; sd.scale = (L * 5, L * 5, 1)   # 아주 넓게 → 끝이 물 안개 속으로 사라짐
sm_ = bpy.data.materials.new('모래'); sm_.use_nodes = True; SN = sm_.node_tree.nodes; SL = sm_.node_tree.links; sb = SN['Principled BSDF']
tc = SN.new('ShaderNodeTexCoord'); mpn = SN.new('ShaderNodeMapping'); mpn.inputs['Scale'].default_value = (0.6, 0.6, 0.6)   # 1.7m 마다 무늬 되풀이
SL.new(tc.outputs['Object'], mpn.inputs['Vector']); mpn.inputs['Scale'].default_value = (L * 5 / 1.7, L * 5 / 1.7, 1)
def _tx(nm, nonc=False):
    t = SN.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(SAND + nm); SL.new(mpn.outputs[0], t.inputs['Vector'])
    if nonc: t.image.colorspace_settings.name = 'Non-Color'
    return t
dif = _tx('diff_1k.jpg'); hs_ = SN.new('ShaderNodeHueSaturation'); hs_.inputs['Saturation'].default_value = 0.8; hs_.inputs['Value'].default_value = 0.75
SL.new(dif.outputs['Color'], hs_.inputs['Color']); SL.new(hs_.outputs['Color'], sb.inputs['Base Color'])
SL.new(_tx('rough_1k.exr', True).outputs['Color'], sb.inputs['Roughness'])
nm_ = SN.new('ShaderNodeNormalMap'); SL.new(_tx('nor_gl_1k.exr', True).outputs['Color'], nm_.inputs['Color']); SL.new(nm_.outputs['Normal'], sb.inputs['Normal'])
sd.data.materials.append(sm_)
# 모래 물결 언덕: 판을 잘게 나눠 노이즈로 살짝 높낮이 (가장자리로 갈수록 조금 낮아져 멀리서 끝이 안 보이게)
sd.modifiers.new('나눔', 'SUBSURF').levels = 0
bpy.context.view_layer.objects.active = sd; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=120); bpy.ops.object.mode_set(mode='OBJECT')
sd.modifiers.remove(sd.modifiers['나눔'])
_rng = np.random.default_rng(5); _ph = _rng.uniform(0, 6.28, 6)
for v in sd.data.vertices:
    x, y = v.co.x * sd.scale[0], v.co.y * sd.scale[1]; r_ = math.hypot(x, y)
    v.co.z = (0.05 * math.sin(x * 1.3 + _ph[0]) * math.sin(y * 0.9 + _ph[1]) + 0.12 * math.sin(x * 0.31 + y * 0.17 + _ph[2]) + 0.08 * math.sin(y * 0.4 + _ph[3]))
bpy.ops.object.shade_smooth()

# ── 물고기 (Quaternius Animated Fish Pack, CC0): 떼 지어 헤엄치는 물고기 + 산호 가까이 흰동가리 ──
FISH = 'models/받은자료/물고기_Quaternius/Animated Fish Pack by @Quaternius/Blends/'
def _load_fish(fn):
    with bpy.data.libraries.load(FISH + fn + '.blend') as (src, dst): dst.objects = src.objects
    ar = next(o for o in dst.objects if o.type == 'ARMATURE'); mh = next(o for o in dst.objects if o.type == 'MESH')
    for m in mh.data.materials:
        if not m or not m.use_nodes: continue
        nt = m.node_tree
        for n_ in [n_ for n_ in nt.nodes if n_.type == 'BSDF_DIFFUSE']:
            if any(x.type == 'BSDF_PRINCIPLED' for x in nt.nodes):
                for l in n_.outputs[0].links:
                    if l.to_node.type == 'OUTPUT_MATERIAL': nt.nodes.remove(l.to_node)
                nt.nodes.remove(n_)
        for n_ in nt.nodes:
            if n_.type == 'OUTPUT_MATERIAL': n_.target = 'ALL'; n_.is_active_output = True
        for n_ in nt.nodes:
            if n_.type == 'BSDF_PRINCIPLED': n_.inputs['Roughness'].default_value = 0.35
    return ar, mh
def put_fish(tpl, loc, yaw, s, frame):
    ar0, mh0 = tpl; ar = ar0.copy(); mh = mh0.copy(); sc.collection.objects.link(ar); sc.collection.objects.link(mh)
    ar.animation_data_create(); ar.animation_data.action = ar0.animation_data.action if ar0.animation_data else None
    if ar.animation_data.action:   # 물고기마다 꼬리 젓는 때가 다르게: 동작을 NLA 조각으로 넣고 시작을 엇갈림
        act = ar.animation_data.action; ar.animation_data.action = None
        tr_ = ar.animation_data.nla_tracks.new(); st = tr_.strips.new('헤엄', int(act.frame_range[0]), act); st.repeat = 50; st.frame_start = -frame
    mh.parent = ar
    for md in mh.modifiers:
        if md.type == 'ARMATURE': md.object = ar
    ar.location = loc; ar.rotation_euler = (0, 0, yaw); ar.scale = (s, s, s); return ar
SCHOOL = []
NF = int(opt('--물고기', '30'))
if NF > 0:
    TF = {k: _load_fish(k) for k in ('Fish1', 'Fish2', 'Fish3')}
    rng = np.random.default_rng(11)
    sch = Vector(tuple(float(x) for x in opt('--물고기떼', '-4.0,-1.6,3.6').split(',')))     # 떼 가운데
    yaw0 = math.radians(float(opt('--떼방향', '200')))
    for i in range(NF):                                                   # 떼: 한 방향으로, 납작한 구름 모양
        o_ = Vector((rng.normal(0, 1.1), rng.normal(0, 0.7), rng.normal(0, 0.35)))
        SCHOOL.append(put_fish(TF['Fish2' if i % 3 else 'Fish1'], sch + o_, yaw0 + rng.normal(0, 0.12), 0.022 * rng.uniform(0.8, 1.15), int(rng.integers(0, 40))))
    for i in range(max(3, NF // 5)):                                      # 흰동가리: 산호 위 가까이, 제각각
        x_, y_ = rng.uniform(-2.5, 3), rng.uniform(-2.5, 2.5)
        put_fish(TF['Fish3'], (x_, y_, top * rng.uniform(0.5, 1.0) + 0.15), rng.uniform(0, 6.28), 0.014 * rng.uniform(0.8, 1.2), int(rng.integers(0, 40)))
    sc.frame_set(12)

# ── 물속: 푸른 물 안개 + 위에서 드는 햇빛 ──
w = bpy.data.worlds.new('물'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.0, 0.05, 0.09, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
L = max(ext[0], ext[1]) * 3
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, top + 2)); vb = bpy.context.object; vb.name = '물'; vb.scale = (L * 5, L * 5, top * 2 + 12)   # 모래 끝까지 물 안개
vm = bpy.data.materials.new('물'); vm.use_nodes = True; VN = vm.node_tree.nodes; VN.remove(VN['Principled BSDF'])
vo = VN.new('ShaderNodeVolumePrincipled'); vo.inputs['Color'].default_value = (0.25, 0.75, 0.85, 1); vo.inputs['Density'].default_value = float(opt('--물안개', '0.06'))
vo.inputs['Absorption Color'].default_value = (0.55, 0.85, 0.9, 1); vo.inputs['Anisotropy'].default_value = 0.6
vm.node_tree.links.new(vo.outputs[0], VN['Material Output'].inputs['Volume']); vb.data.materials.append(vm)
vb.visible_shadow = False
sun = bpy.data.objects.new('햇빛', bpy.data.lights.new('햇빛', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 6; sun.data.color = (0.85, 0.97, 1.0); sun.rotation_euler = (math.radians(18), math.radians(8), 0)
# 물결 그림자(빛 무늬): 물 위에 얇은 판, 구멍 난 노이즈로 햇빛을 걸러 바닥에 일렁이는 무늬
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, top + 6)); cp = bpy.context.object; cp.name = '물결빛'; cp.scale = (L * 5, L * 5, 1)
cm = bpy.data.materials.new('물결빛'); cm.use_nodes = True; CN = cm.node_tree.nodes; CL = cm.node_tree.links; CN.remove(CN['Principled BSDF'])
vr = CN.new('ShaderNodeTexVoronoi'); vr.voronoi_dimensions = '4D'; vr.feature = 'DISTANCE_TO_EDGE'; vr.inputs['Scale'].default_value = 0.9 * L * 5   # 1.1m 쯤 크기의 빛 그물 (4D: W 를 바꾸면 일렁임)
cr_ = CN.new('ShaderNodeValToRGB'); cr_.color_ramp.elements[0].position = 0.0; cr_.color_ramp.elements[1].position = 0.045
# 빛 그물이 바둑판·타일처럼 반듯하지 않게: 좌표를 노이즈로 일그러뜨림 (2026-12-16 첫 시험이 금 간 타일처럼 보였음)
tcc = CN.new('ShaderNodeTexCoord'); nz = CN.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.35 * L * 5 / 10; nz.inputs['Detail'].default_value = 3
mxv = CN.new('ShaderNodeVectorMath'); mxv.operation = 'MULTIPLY_ADD'; mxv.inputs[1].default_value = (0.006, 0.006, 0.006)
CL.new(tcc.outputs['Generated'], nz.inputs['Vector']); CL.new(nz.outputs['Color'], mxv.inputs[0]); CL.new(tcc.outputs['Generated'], mxv.inputs[2]); CL.new(mxv.outputs[0], vr.inputs['Vector'])
tr = CN.new('ShaderNodeBsdfTransparent'); hb = CN.new('ShaderNodeHoldout'); mx = CN.new('ShaderNodeMixShader')
lp = CN.new('ShaderNodeLightPath'); mx2 = CN.new('ShaderNodeMixShader')
CL.new(vr.outputs['Distance'], cr_.inputs['Fac'])
# 빛을 완전히 막지 않고 칸 안쪽은 반쯤만 막음(그물 줄은 밝게) — 완전히 막으면 칸이 어두워 금 간 타일처럼 보였음
cr_.color_ramp.elements[0].color = (1, 1, 1, 1); cr_.color_ramp.elements[1].color = (0.42, 0.42, 0.42, 1); cr_.color_ramp.elements[1].position = 0.07
tr2 = CN.new('ShaderNodeBsdfTransparent'); CL.new(cr_.outputs['Color'], tr2.inputs['Color']); mx.inputs[0].default_value = 1.0; CL.new(tr2.outputs[0], mx.inputs[2])
CL.new(lp.outputs['Is Shadow Ray'], mx2.inputs[0]); CL.new(tr.outputs[0], mx2.inputs[1]); CL.new(mx.outputs[0], mx2.inputs[2])
CL.new(mx2.outputs[0], CN['Material Output'].inputs['Surface']); cp.data.materials.append(cm)
cp.visible_camera = False; cp.visible_glossy = False; cp.visible_diffuse = False


# ── 인물이 헤엄침 (사용자 2026-12-16 '여자모델1이 물속에서 헤엄치는 테스트샷'): --인물 <glb> [--인물위치 x,y,z] [--인물방향 도] ──
#   몸을 엎드려 눕히고(머리 = 헤엄쳐 가는 쪽) 한 팔은 앞으로 쭉, 한 팔은 몸 옆으로 당기고, 다리는 번갈아 차는 자세, 머리카락은 물속에 뜸(긴머리.float_hair '물속')
HERO = None
if '--인물' in A:
    import os
    HERE = os.path.dirname(os.path.abspath(__file__)); glb = os.path.abspath(opt('--인물', ''))
    before = set(sc.objects); bpy.ops.import_scene.gltf(filepath=glb); objs = [o for o in sc.objects if o not in before]
    arm = next(o for o in objs if o.type == 'ARMATURE')
    for o in objs:
        if o.name.startswith('Icosphere'): o.hide_render = True
    _hp = os.path.join(HERE, '긴머리.py'); _hs = {'__file__': _hp}; exec(open(_hp, encoding='utf-8').read(), _hs)
    HAIR = _hs['add_long_hair'](glb, [o for o in objs if o.type == 'MESH' and not o.name.startswith('Icosphere')], arm)
    _sk = {}; exec(open(os.path.join(HERE, '피부실감.py'), encoding='utf-8').read().split('# ---- ' + '시험 촬영')[0], _sk)
    _sk['apply_all'](glb, mats={m for o in objs if o.type == 'MESH' for m in o.data.materials if m})
    PB = {b.name.lower(): b for b in arm.pose.bones}
    REST = {b.name: b.matrix_basis.copy() for b in arm.pose.bones}
    def aim(nm, d):                                                    # 뼈를 (서 있는 몸 기준) 방향 d 로 돌림
        pb = PB.get(nm.lower())
        if pb is None: print('  뼈 없음', nm); return
        bpy.context.view_layer.update(); M_ = pb.matrix.copy(); h_ = M_.translation.copy()
        q = (pb.tail - pb.head).rotation_difference(Vector(d).normalized())
        pb.matrix = Matrix.Translation(h_) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h_) @ M_; bpy.context.view_layer.update()
    # 서 있는 몸 기준: 얼굴 = -Y, 왼쪽(.L) = +X, 머리 = +Z → 나중에 몸을 눕히면 +Z 가 헤엄쳐 가는 쪽
    POSE = [('Spine', (0, 0.06, 1)), ('Chest', (0, 0.10, 1)), ('Neck', (0, 0.25, 1)), ('Head', (0, 0.32, 1)),
            ('UpperArm.R', (-0.18, -0.12, 1)), ('ForeArm.R', (-0.08, -0.18, 1)), ('Hand.R', (-0.05, -0.22, 1)),
            ('UpperArm.L', (0.30, 0.18, -1)), ('ForeArm.L', (0.18, 0.32, -1)), ('Hand.L', (0.12, 0.4, -1)),
            ('UpperLeg.L', (0.07, -0.22, -1)), ('LowerLeg.L', (0.05, 0.12, -1)), ('Foot.L', (0.02, 0.55, -1)),
            ('UpperLeg.R', (-0.07, 0.18, -1)), ('LowerLeg.R', (-0.05, 0.45, -1)), ('Foot.R', (-0.02, 0.9, -1))]
    for nm, d in POSE: aim(nm, d)
    if HAIR is not None: _hs['float_hair'](HAIR, t=float(opt('--시각', '3.0')), mode='물속', amt=1.0, current=(0, 0.12, 0.03))
    tilt = math.radians(float(opt('--몸기울기', '78'))); yaw = math.radians(float(opt('--인물방향', '0')))
    arm.rotation_mode = 'XYZ'; arm.rotation_euler = (tilt, 0, yaw); bpy.context.view_layer.update()
    hip = PB.get('hips') or arm.pose.bones[0]; want = Vector(tuple(float(x) for x in opt('--인물위치', '0.6,0.2,2.3').split(',')))
    arm.location += want - arm.matrix_world @ hip.head; bpy.context.view_layer.update(); HERO = arm.matrix_world @ hip.head
    # 얼굴이 아래를 보므로 밑에서 받쳐 주는 약한 빛(모래·산호에서 되비친 빛 흉내)
    fl = bpy.data.objects.new('되비침', bpy.data.lights.new('되비침', 'AREA')); sc.collection.objects.link(fl)
    fl.data.energy = float(opt('--되비침', '60')); fl.data.size = 3; fl.data.color = (0.75, 0.95, 1.0); fl.location = HERO + Vector((0, -0.6, -1.6))
    fl.rotation_euler = (HERO - fl.location).to_track_quat('-Z', 'Y').to_euler(); fl.visible_camera = False
    print('인물 엉덩이', [round(x, 2) for x in HERO])

# ── 카메라 ──
cd = bpy.data.cameras.new('카메라'); cd.lens = float(opt('--렌즈', '24')); cd.clip_end = 500; cam = bpy.data.objects.new('카메라', cd); sc.collection.objects.link(cam); sc.camera = cam
if '--카메라' in A:
    v = [float(x) for x in opt('--카메라', '').split(',')]; cam.location = v[:3]; tgt = Vector(v[3:6])
else:
    cam.location = (P[:, 0].min() * 0.9, P[:, 1].min() * 0.55, top + ext[2] * 0.6 + 1.0); tgt = Vector((0, 0, top * 0.3))
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMP; sc.cycles.use_denoising = True; sc.cycles.volume_bounces = 1
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'AgX'
if '--영상' not in A:
    sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('저장', OUT, '카메라', [round(x, 2) for x in cam.location]); sys.exit(0)

# ── 짧은 헤엄 영상 (사용자 2026-12-16 '헤엄치는 테스트 짧은 영상 만들어줘. 이미지연결해서 붙이기'): --영상 --초 3 → OUT 폴더에 장면 그림 + 헤엄.mp4 ──
#   팔은 자유형처럼 번갈아 젓고(한 번에 2.4초), 다리는 번갈아 차고(0.9초), 몸은 젓는 팔 쪽으로 살짝 구르며 앞으로 나아감,
#   카메라는 따라감, 물고기 떼는 반대쪽으로 지나감, 바닥 빛 그물·머리카락은 천천히 일렁임
import os, subprocess
from mathutils import Euler, Quaternion
os.makedirs(OUT, exist_ok=True); FPS = 24; NFR = int(float(opt('--초', '3')) * FPS)
TA, TK, SPD = 2.4, 0.9, float(opt('--속도', '0.35'))
def _path(K, ph):                                                     # 고리 모양으로 이어진 방향들 사이를 부드럽게
    n_ = len(K); x = (ph % 1.0) * n_; i = int(x); f = x - i; f = f * f * (3 - 2 * f)
    a_ = Vector(K[i % n_]).normalized(); b_ = Vector(K[(i + 1) % n_]).normalized(); return a_.lerp(b_, f)
def _arm_k(sx):  # 앞으로 뻗음 → 몸 밑으로 당김 → 엉덩이 옆으로 밀어냄 → 옆으로 빼냄 → 위로 돌려 다시 앞으로
    up = [(sx*0.15, -0.15, 1), (sx*0.12, -1.0, 0.35), (sx*0.25, -0.2, -1), (sx*0.9, 0.45, -0.2), (sx*0.7, 0.3, 0.8)]
    fo = [(sx*0.08, -0.2, 1), (sx*0.05, -0.9, -0.4), (sx*0.2, 0.1, -1), (sx*0.6, 0.2, -0.6), (sx*0.4, 0.05, 0.9)]
    return up, fo
AK = {'R': _arm_k(-1), 'L': _arm_k(1)}
def swim_pose(t):
    for b in arm.pose.bones: b.matrix_basis = REST[b.name]
    bpy.context.view_layer.update()
    sw = math.sin(2 * math.pi * t / TA)
    for nm, d in (('Spine', (0.04 * sw, 0.06, 1)), ('Chest', (0.05 * sw, 0.10, 1)), ('Neck', (0, 0.25, 1)), ('Head', (-0.04 * sw, 0.32, 1))): aim(nm, d)
    for side, ph0 in (('R', 0.0), ('L', 0.5)):
        up, fo = AK[side]; ph = t / TA + ph0
        aim('UpperArm.' + side, _path(up, ph)); d_ = _path(fo, ph); aim('ForeArm.' + side, d_); aim('Hand.' + side, d_ + Vector((0, 0.08, 0)))
    w = 2 * math.pi / TK
    for side, sx, p_ in (('L', 1, 0.0), ('R', -1, math.pi)):
        k1 = math.sin(w * t + p_); k2 = math.sin(w * t + p_ - 1.0)
        # 다리를 내려 찰 때(허벅지가 몸 앞쪽 = 아래로 갈 때) 무릎이 먼저 접혔다가 펴짐 (사용자 2026-12-16 '다리가 내려올때 조금 접히는게 맞을듯')
        down = max(0.0, -math.cos(w * t + p_))                            # 허벅지가 아래로 움직이는 빠르기(0~1)
        #   사용자 그림(2026-12-16): 허벅지는 몸과 거의 일직선, 종아리가 무릎에서 위(등 쪽)로 35~40° 꺾임, 발끝은 다시 몸 방향(수평)으로 쭉
        sh = 0.17 * k1 + 0.12 + 0.68 * down ** 1.2
        aim('UpperLeg.' + side, (sx * 0.07, 0.17 * k1, -1)); aim('LowerLeg.' + side, (sx * 0.05, sh, -1))
        aim('Foot.' + side, (sx * 0.02, 0.15 + 0.25 * sh, -1))                # 발끝은 몸 방향으로 펴서 수평에 가깝게
    return sw
base_q = Euler((tilt, 0, yaw)).to_quaternion(); fwd = base_q @ Vector((0, 0, 1)); fwd.z = 0; fwd.normalize()
arm.rotation_mode = 'QUATERNION'
mid = HERO.copy(); cam0 = cam.location.copy(); tgt0 = tgt.copy()
fish0 = [(o, o.location.copy(), Vector((math.sin(o.rotation_euler.z), -math.cos(o.rotation_euler.z), 0))) for o in SCHOOL]   # 물고기 머리 = -Y
for f in range(0, NFR, int(opt('--간격', '1'))):   # --간격 N = N장마다 하나만(움직임 빨리 확인)
    t = f / FPS; sc.frame_set(12 + f)
    sw = swim_pose(t)
    arm.rotation_quaternion = base_q @ Quaternion((0, 0, 1), 0.28 * sw)          # 젓는 팔 쪽으로 몸이 구름
    bpy.context.view_layer.update()
    want = mid + fwd * SPD * (t - NFR / FPS / 2) + Vector((0, 0, 0.03 * math.sin(2 * math.pi * t / TA * 2)))
    arm.location += want - arm.matrix_world @ hip.head; bpy.context.view_layer.update()
    if HAIR is not None: _hs['float_hair'](HAIR, t=3.0 + t, mode='물속', amt=1.0, current=(0, 0.12, 0.03))
    d_ = want - mid; cam.location = cam0 + d_ * 0.85; cam.rotation_euler = (tgt0 + d_ - cam.location).to_track_quat('-Z', 'Y').to_euler()
    fl.location = want + Vector((0, -0.6, -1.6))
    for o, l0, hd in fish0: o.location = l0 + hd * 0.3 * t
    vr.inputs['W'].default_value = 0.35 * t
    fp = os.path.join(OUT, f'f_{f:03d}.png'); sc.render.filepath = fp; bpy.ops.render.render(write_still=True); print('장면', f + 1, '/', NFR, flush=True)
mp = os.path.join(OUT, '헤엄.mp4')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(OUT, 'f_%03d.png'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', mp], check=True)
print('영상', mp)
