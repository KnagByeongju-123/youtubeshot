# 우주선 안 조종실 샘플 (사용자 2026-12-16 '우주선 내부 같은 공간' → '로우폴리 SF 조립 부품으로')
# 부품: 실사3D/SF조립/SF조립_부품.blend (Quaternius CC0) 만으로 조립 — 바닥·천장 타일 2m, 벽 4m
#   뒤 벽 = 긴 창 2개(밖에 별·행성), 양옆 벽 = 문·작은 창, 창 앞 컴퓨터 3대, 캡슐, 기둥, 상자
#   밖 하늘 = ESO 은하수 사진(ESO/S. Brunier, CC BY 4.0 — 설명란 출처), 행성 = 빛 받는 공(코드)
# 사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/SF_우주선방.py -- <결과.png>
#        [--크기 960x540] [--샘플 64] [--렌즈 20] [--천장빛 110] [--저장 <파일.blend>]
import bpy, sys, math, os, glob
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]
OUT = A[0]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
W, H = map(int, opt('--크기', '960x540').split('x')); SAMP = int(opt('--샘플', '64')); LENS = float(opt('--렌즈', '20'))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
with bpy.data.libraries.load('실사3D/SF조립/SF조립_부품.blend', link=False) as (src, dst): dst.objects = list(src.objects)
P = {o.name: o for o in dst.objects}

def put(name, x, y, z=0.0, rot=0.0, rx=0.0, s=1.0):
    o = P[name].copy(); sc.collection.objects.link(o); o.location = (x, y, z); o.rotation_euler = (rx, 0, math.radians(rot)); o.scale = (s, s, s); return o

# ── 재질: 로우폴리 그대로 두되 조금 더 실감 나게 ──
M = {m.name: m for m in bpy.data.materials}
for m in M.values():                                             # 원본은 재질 출력이 둘(Principled·Diffuse) → Principled 쪽만 남김
    nt = m.node_tree
    for n in [n for n in nt.nodes if n.type == 'BSDF_DIFFUSE']:
        for l in n.outputs[0].links: nt.nodes.remove(l.to_node)
        nt.nodes.remove(n)
    for n in nt.nodes:
        if n.type == 'OUTPUT_MATERIAL': n.target = 'ALL'; n.is_active_output = True
def bsdf(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
for n, (rough, metal) in {'Main': (0.35, 0.0), 'Accent': (0.3, 0.85), 'DarkAccent': (0.35, 0.7), 'DarkGrey': (0.5, 0.2), 'Pipes': (0.4, 0.6), 'Black': (0.3, 0.0)}.items():
    if n in M: b = bsdf(M[n]); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
if 'Light' in M:                                                 # 빛 띠: 차가운 흰빛
    e_ = next(n for n in M['Light'].node_tree.nodes if n.type == 'EMISSION'); e_.inputs['Color'].default_value = (0.75, 0.88, 1.0, 1); e_.inputs['Strength'].default_value = 14
# Glass 는 원래대로 투명(창 밖 하늘이 보임)

# ── 방: 가로 16m(x -8~8) × 세로 8m(y -4~4) ──
X0, X1, Y0, Y1, HZ = -8, 8, -4, 4, 4.43
바닥 = ['FloorTile_Basic', 'FloorTile_Basic2', 'FloorTile_Empty', 'FloorTile_Basic']
천장 = ['RoofTile_Plate', 'RoofTile_Vents', 'RoofTile_Pipes1', 'RoofTile_Details', 'RoofTile_SmallVents', 'RoofTile_Plate2']
for i, x in enumerate(range(X0 + 1, X1, 2)):
    for j, y in enumerate(range(Y0 + 1, Y1, 2)):
        put(바닥[(i + j * 3) % 4], x, y)
        put(천장[(i * 2 + j) % 6], x, y, HZ, 0, math.pi)          # 뒤집어 무늬가 아래로
# 뒤 벽(y=+4): 가운데 긴 창 둘, 양끝 벽 — 벽은 180° 돌려 무늬(SideA)가 방 안(-y)을 봄
for x, n in ((-6, 'Wall_2'), (-2, 'LongWindow_Wall_SideA'), (2, 'LongWindow_Wall_SideA'), (6, 'Wall_3')):
    put(n, x, Y1, 0, 180)
# 앞 벽(y=-4, 카메라 뒤)
for x, n in ((-6, 'Wall_1'), (-2, 'Wall_4'), (2, 'Wall_5'), (6, 'Wall_1')):
    put(n, x, Y0, 0, 0)
# 옆 벽: 왼쪽 문 + 벽, 오른쪽 작은 창 + 벽
for y, n in ((-2, 'Wall_5'), (2, 'DoorDouble_Wall_SideA')):
    put(n, X0, y, 0, -90)
put('Door_Double', X0, 2, 0, -90)
for y, n in ((-2, 'SmallWindows_Wall_SideA'), (2, 'Wall_2')):
    put(n, X1, y, 0, 90)
# 기둥(모서리·창 사이)
for x, y in ((X0 + 0.35, Y1 - 0.35), (X1 - 0.35, Y1 - 0.35), (0, Y1 - 0.35), (X0 + 0.35, Y0 + 0.35), (X1 - 0.35, Y0 + 0.35)):
    put('Column_3' if x == 0 else 'Column_1', x, y)
# 소품: 창 앞 조종 컴퓨터 3대(창을 봄), 캡슐, 상자, 선반, 순간이동판
for x in (-2.6, 0.0, 2.6): put('Props_Computer', x, 2.3, 0, 180)
put('Props_Base', 0, -0.6); put('Props_Teleporter_2', 0, -0.6, 0.32)
put('Props_Pod', -6.3, 2.4, 0, 0); put('Props_Capsule', 6.6, 2.9); put('Props_Capsule', 5.6, 3.0)
put('Props_Shelf', -7.3, -1.6, 0, -90); put('Props_CrateLong', 6.5, -2.8, 0, 15); put('Props_Crate', 7.1, -1.7, 0, -10); put('Props_ContainerFull', -4.8, -3.2)
put('Props_Vessel_Tall', 4.2, 3.3); put('Props_Vessel', 4.6, 3.4)

# ── 바깥: 별 하늘 + 행성 ──
w = bpy.data.worlds.new('우주'); sc.world = w; w.use_nodes = True; WN = w.node_tree.nodes; WL = w.node_tree.links
et = WN.new('ShaderNodeTexEnvironment'); et.image = bpy.data.images.load(os.path.abspath('models/별지도/eso0932a_large.jpg'))
mp = WN.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (math.radians(70), 0, math.radians(20)); tc = WN.new('ShaderNodeTexCoord')
WL.new(tc.outputs['Generated'], mp.inputs['Vector']); WL.new(mp.outputs['Vector'], et.inputs['Vector'])
gm = WN.new('ShaderNodeGamma'); gm.inputs['Gamma'].default_value = 1.4; WL.new(et.outputs['Color'], gm.inputs['Color'])
WL.new(gm.outputs['Color'], WN['Background'].inputs['Color']); WN['Background'].inputs['Strength'].default_value = 0.6
bpy.ops.mesh.primitive_uv_sphere_add(radius=60, location=(55, 160, -25), segments=96, ring_count=48); pl = bpy.context.object; pl.name = '행성'
bpy.ops.object.shade_smooth()
pm = bpy.data.materials.new('행성'); pm.use_nodes = True; PN = pm.node_tree.nodes; PL = pm.node_tree.links; pb = PN['Principled BSDF']
nz = PN.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.5; nz.inputs['Detail'].default_value = 12
cr = PN.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
e[0].position = 0.45; e[0].color = (0.03, 0.12, 0.35, 1); e[1].position = 0.62; e[1].color = (0.55, 0.42, 0.28, 1)
x_ = e.new(0.53); x_.color = (0.08, 0.3, 0.55, 1)
PL.new(nz.outputs['Fac'], cr.inputs['Fac']); PL.new(cr.outputs['Color'], pb.inputs['Base Color']); pb.inputs['Roughness'].default_value = 0.6
pl.data.materials.append(pm)
sun = bpy.data.objects.new('항성빛', bpy.data.lights.new('항성빛', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 4; sun.data.color = (1.0, 0.95, 0.88)
sun.rotation_euler = (Vector((-1, 0.4, -0.5))).to_track_quat('-Z', 'Y').to_euler()   # 행성 옆쪽을 비춤(초승달처럼 반쯤 밝게)

# ── 방 안 조명: 천장 면광 + 컴퓨터 화면 쪽 푸른빛 ──
for x in (-5, 0, 5):
    l = bpy.data.objects.new('천장빛', bpy.data.lights.new('천장빛', 'AREA')); sc.collection.objects.link(l)
    l.data.size = 3; l.data.energy = float(opt('--천장빛', '110')); l.data.color = (0.9, 0.95, 1.0); l.location = (x, 0, HZ - 0.3)
l = bpy.data.objects.new('창빛', bpy.data.lights.new('창빛', 'AREA')); sc.collection.objects.link(l)
l.data.size = 6; l.data.energy = 300; l.data.color = (0.55, 0.7, 1.0); l.location = (0, 3.4, 2.0); l.rotation_euler = (math.radians(90), 0, math.radians(180))

cd = bpy.data.cameras.new('카메라'); cd.lens = LENS; cd.clip_end = 1000; cam = bpy.data.objects.new('카메라', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (-3.0, -3.3, 1.6)
cam.rotation_euler = (Vector((-0.5, 4, 2.0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMP; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.filepath = OUT
if '--저장' in A:
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=opt('--저장', ''), compress=True)
bpy.ops.render.render(write_still=True)
print('저장', OUT)
