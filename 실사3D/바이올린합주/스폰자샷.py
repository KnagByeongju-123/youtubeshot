"""스폰자 안뜰에서 8번·10번 바이올린 2중주 샘플샷 (사용자 2026-12-05 '스폰자로 샘플샷 찍어줘')
   먼저 사람굳히기.py 로 A·B 자세를 굳힌 .blend 를 만든 뒤:
   .bpy_venv/bin/python -I 실사3D/바이올린합주/스폰자샷.py -- --A <A.blend> --B <B.blend> --샷 정면 --결과 <png> [--크기 960x540 --샘플 64 --해높이 38 --해방위 120]
   두 사람(합주카메라.py 의 자리·돌림)을 안뜰 가운데 --자리 x,y 에 두고 --향 도(0 = 사람이 -X 쪽을 봄) 로 돌림"""
import bpy, sys, os, math
from mathutils import Vector as V, Matrix, Euler
a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
ROOT = "/home/user/youtubeshot"; os.chdir(ROOT)
bpy.ops.wm.open_mainfile(filepath="models/받은자료/스폰자/스폰자.blend"); sc = bpy.context.scene
cx, cy = map(float, opt("--자리", "1.5,-1.5").split(",")); face = math.radians(-90 + float(opt("--향", "0")))
root = bpy.data.objects.new("두사람", None); sc.collection.objects.link(root); root.location = (cx, cy, 0); root.rotation_euler = (0, 0, face)
for w in "AB":
    with bpy.data.libraries.load(opt("--" + w), link=False) as (src, dst): dst.collections = list(src.collections)
    for c in dst.collections:
        sc.collection.children.link(c)
        for o in c.objects:
            if o.parent is None: o.parent = root
bpy.context.view_layer.update()
# 하늘·해 (낮, 뚫린 지붕으로 들어오는 햇빛)
w = bpy.data.worlds.new("하늘"); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]
sky = nt.nodes.new("ShaderNodeTexSky"); sky.sky_type = "MULTIPLE_SCATTERING"; sky.sun_elevation = math.radians(float(opt("--해높이", "38"))); sky.sun_rotation = math.radians(float(opt("--해방위", "120")))
sky.sun_intensity = 0.6; sky.air_density = 1.2; nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = float(opt("--하늘세기", "0.35"))
sun = bpy.data.objects.new("해", bpy.data.lights.new("해", "SUN")); sun.data.energy = float(opt("--해세기", "4.5")); sun.data.angle = math.radians(1.5); sun.data.color = (1.0, 0.93, 0.82)
sun.rotation_euler = Euler((math.radians(90 - float(opt("--해높이", "38"))), 0, sky.sun_rotation + math.radians(90))); sc.collection.objects.link(sun)
def soft(nm, loc, en, col, size, tgt):                                   # 인물 얼굴 채움빛(화면 밖 반사판 느낌, 사람 쪽 좌표)
    L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "AREA")); L.data.energy = en; L.data.size = size; L.data.color = col
    L.parent = root; L.location = loc; L.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(L)
soft("앞채움", (-1.5, -4.0, 2.2), float(opt("--채움", "160")), (1.0, 0.9, 0.8), 3.0, (0, 0, 1.3))
soft("뒤윤곽", (2.0, 3.0, 2.8), 120, (1.0, 0.85, 0.7), 1.5, (0, 0, 1.4))
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "64")); sc.cycles.use_denoising = True
sc.cycles.texture_limit_render = opt("--그림한계", "2048"); sc.render.use_persistent_data = True
sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 8
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(opt("--노출", "1.2"))
sc.render.resolution_x, sc.render.resolution_y = map(int, opt("--크기", "960x540").split("x")); sc.render.resolution_percentage = 100
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_width = 36
SHOTS = {  # 사람 쪽 좌표(두 사람 가운데 발밑 = 원점, 사람은 -y 를 봄): 카메라 자리, 보는 곳, 렌즈, 조리개
    "정면": ((0.0, -7.5, 1.45), (0, 0, 1.05), 50, 2.8),
    "와이드": ((-1.0, -9.0, 0.8), (0, 0, 2.4), 24, 0),
    "높은곳": ((0.0, -6.8, 5.6), (0, 0, 0.9), 30, 0),
    "10번": ((-1.6, -2.6, 1.55), (-0.62, 0, 1.38), 85, 2.0),
}
p, t, lens, fs = SHOTS[opt("--샷", "정면")]
M = root.matrix_world; cam.location = M @ V(p); cam.rotation_euler = ((M @ V(t)) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
if fs: cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (M @ V(t) - cam.location).length; cam.data.dof.aperture_fstop = fs
sc.render.filepath = opt("--결과"); import time; t0 = time.time(); bpy.ops.render.render(write_still=True); print("찍음", opt("--결과"), f"{time.time() - t0:.0f}초")
