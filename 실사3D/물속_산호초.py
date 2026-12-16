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

# ── 물속: 푸른 물 안개 + 위에서 드는 햇빛 ──
w = bpy.data.worlds.new('물'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.0, 0.05, 0.09, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
L = max(ext[0], ext[1]) * 3
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, top + 2)); vb = bpy.context.object; vb.name = '물'; vb.scale = (L, L, top * 2 + 12)
vm = bpy.data.materials.new('물'); vm.use_nodes = True; VN = vm.node_tree.nodes; VN.remove(VN['Principled BSDF'])
vo = VN.new('ShaderNodeVolumePrincipled'); vo.inputs['Color'].default_value = (0.25, 0.75, 0.85, 1); vo.inputs['Density'].default_value = float(opt('--물안개', '0.06'))
vo.inputs['Absorption Color'].default_value = (0.55, 0.85, 0.9, 1); vo.inputs['Anisotropy'].default_value = 0.6
vm.node_tree.links.new(vo.outputs[0], VN['Material Output'].inputs['Volume']); vb.data.materials.append(vm)
vb.visible_shadow = False
sun = bpy.data.objects.new('햇빛', bpy.data.lights.new('햇빛', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 6; sun.data.color = (0.85, 0.97, 1.0); sun.rotation_euler = (math.radians(18), math.radians(8), 0)
# 물결 그림자(빛 무늬): 물 위에 얇은 판, 구멍 난 노이즈로 햇빛을 걸러 바닥에 일렁이는 무늬
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, top + 6)); cp = bpy.context.object; cp.name = '물결빛'; cp.scale = (L, L, 1)
cm = bpy.data.materials.new('물결빛'); cm.use_nodes = True; CN = cm.node_tree.nodes; CL = cm.node_tree.links; CN.remove(CN['Principled BSDF'])
vr = CN.new('ShaderNodeTexVoronoi'); vr.feature = 'DISTANCE_TO_EDGE'; vr.inputs['Scale'].default_value = 1.2 * L / 10
cr_ = CN.new('ShaderNodeValToRGB'); cr_.color_ramp.elements[0].position = 0.0; cr_.color_ramp.elements[1].position = 0.08
tr = CN.new('ShaderNodeBsdfTransparent'); hb = CN.new('ShaderNodeHoldout'); mx = CN.new('ShaderNodeMixShader')
lp = CN.new('ShaderNodeLightPath'); mx2 = CN.new('ShaderNodeMixShader')
CL.new(vr.outputs['Distance'], cr_.inputs['Fac']); CL.new(cr_.outputs['Color'], mx.inputs[0]); CL.new(tr.outputs[0], mx.inputs[1]); CL.new(hb.outputs[0], mx.inputs[2])
CL.new(lp.outputs['Is Shadow Ray'], mx2.inputs[0]); CL.new(tr.outputs[0], mx2.inputs[1]); CL.new(mx.outputs[0], mx2.inputs[2])
CL.new(mx2.outputs[0], CN['Material Output'].inputs['Surface']); cp.data.materials.append(cm)
cp.visible_camera = False; cp.visible_glossy = False; cp.visible_diffuse = False

# ── 카메라 ──
cd = bpy.data.cameras.new('카메라'); cd.lens = float(opt('--렌즈', '24')); cd.clip_end = 500; cam = bpy.data.objects.new('카메라', cd); sc.collection.objects.link(cam); sc.camera = cam
if '--카메라' in A:
    v = [float(x) for x in opt('--카메라', '').split(',')]; cam.location = v[:3]; tgt = Vector(v[3:6])
else:
    cam.location = (P[:, 0].min() * 0.9, P[:, 1].min() * 0.55, top + ext[2] * 0.6 + 1.0); tgt = Vector((0, 0, top * 0.3))
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMP; sc.cycles.use_denoising = True; sc.cycles.volume_bounces = 1
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'AgX'
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('저장', OUT, '카메라', [round(x, 2) for x in cam.location])
