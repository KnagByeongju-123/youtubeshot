"""비스트로 밤 테라스에서 8번·10번 바이올린 2중주 — FPV 드론 샘플샷 (사용자 2026-12-05 'FPV드론샷을 위주로 영상을 만들 계획', '비스트로 FPV 드론 샘플샷 찍어줘')
   먼저 사람굳히기.py 로 A·B 를 굳힌 .blend 를 만든 뒤:
   .bpy_venv/bin/python -I 실사3D/바이올린합주/비스트로FPV샷.py -- --A <A.blend> --B <B.blend> --샷 저공돌진 --결과 <png> [--크기 1280x720 --샘플 48 --노출 0.8]
   --샷 지도 = 위에서 내려다본 배치도(길 짜기용)
   FPV 느낌: 아주 넓은 렌즈(14~18mm), 기울어진 수평(롤), 빠른 움직임의 흔들림(모션 블러 — 카메라 속도를 앞뒤 장에 넣어 셔터 동안 움직임)
   좌표: 두 사람 가운데 발밑 = 원점, 사람은 -Y(거리 쪽)를 봄, 뒤(+Y)는 불 켜진 카페 테라스"""
import bpy, sys, os, math
from mathutils import Vector as V, Euler, Matrix
a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
ROOT = "/home/user/youtubeshot"; os.chdir(ROOT)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
T = {"__file__": "실사3D/비스트로테라스.py", "__name__": "x"}; exec(open(T["__file__"], encoding="utf-8").read(), T)
T["load"](sc, opt("--자리", "테라스"), night=True)
for w in "AB":
    with bpy.data.libraries.load(opt("--" + w), link=False) as (src, dst): dst.collections = list(src.collections)
    for c in dst.collections: sc.collection.children.link(c)
def soft(nm, loc, en, col, size, tgt=(0, 0, 1.3)):
    L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "AREA")); L.data.energy = en; L.data.size = size; L.data.color = col
    L.location = loc; L.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(L)
soft("앞빛", (1.4, -2.6, 2.6), float(opt("--앞빛", "90")), (1.0, 0.75, 0.5), 1.6); soft("윤곽", (-1.0, 2.0, 2.4), 70, (1.0, 0.8, 0.6), 0.8)
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "48")); sc.cycles.use_denoising = True
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(opt("--노출", "0.8"))
sc.render.resolution_x, sc.render.resolution_y = map(int, opt("--크기", "1280x720").split("x")); sc.render.resolution_percentage = 100
cam = bpy.data.objects.new("드론", bpy.data.cameras.new("드론")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_width = 36; cam.data.clip_start = 0.05
# 샷: 카메라 자리, 보는 곳, 렌즈, 롤(도, +면 오른쪽으로 기욺), 속도(m/s, 셔터 동안 움직임 = 흔들림), 초점(0 = 끔)
SHOTS = {
    "저공돌진": ((-10.5, -3.6, 0.75), (0.0, 0.0, 1.25), 15, -10, (9.0, 2.5, 0.5), 0),
    "내리꽂기": ((0.8, -3.4, 7.5), (0.0, 0.2, 0.9), 16, 14, (-0.5, 2.0, -7.0), 0),
    "바이올린스침": ((-0.15, -0.95, 1.45), (-0.55, 0.1, 1.38), 14, 18, (-3.5, 1.0, 0.3), 0),
    "사이통과": ((0.0, -0.9, 1.25), (0.0, 6.0, 1.6), 16, -6, (0.0, 7.0, 0.3), 0),
    "솟아오름": ((-8.5, -2.5, 9.0), (0.0, 0.3, 0.8), 18, -10, (-2.0, -0.5, 6.0), 0),
}
s = opt("--샷", "저공돌진")
if s == "지도":
    cam.data.type = "ORTHO"; cam.data.ortho_scale = float(opt("--넓이", "40")); cam.location = (0, 0, 60); cam.rotation_euler = (0, 0, 0)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 3.0; sc.view_settings.exposure = 2.0
else:
    p, t, lens, roll, vel, fs = SHOTS[s]; p, t, vel = V(p), V(t), V(vel)
    q = (t - p).to_track_quat("-Z", "Y"); q = q @ Euler((0, 0, math.radians(-roll))).to_quaternion()
    cam.data.lens = lens; cam.rotation_mode = "QUATERNION"; fps = 24
    for f, k in ((1, -1), (2, 0), (3, 1)):
        cam.location = p + vel * (k / fps); cam.rotation_quaternion = q; cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f)
    sc.frame_set(2); sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = float(opt("--셔터", "0.5"))
    if fs: cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (t - p).length; cam.data.dof.aperture_fstop = fs
sc.render.filepath = opt("--결과"); import time; t0 = time.time(); bpy.ops.render.render(write_still=True); print("찍음", s, f"{time.time() - t0:.0f}초")
