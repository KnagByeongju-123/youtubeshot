# -*- coding: utf-8 -*-
"""무대에 인물을 세워 찍는 샘플샷 (사용자 2026-12-06 '7번 차콜정장 세워서 샘플샷 찍어줘') — 악기 없이 서 있는 모습
   인물 GLB(MPFB 촬영판, 뼈 이름 UpperArm.L 등)를 무대 원점(단상 위)에 세우고, 시트의 A 자세 팔을 몸 옆으로 내림(--팔내림 도),
   피부 실감·혈색은 기타샷과 같은 피부실감.py
   사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/무대_선샷.py -- <인물.glb> <폴더> [--무대 안뜰밤] [--크기 960x540] [--샘플 64] [--샷 전신,무대,반신] [--팔내림 38] [--인물방향 0]"""
import bpy, sys, os, math, mathutils
V = mathutils.Vector
a = sys.argv[sys.argv.index("--") + 1:]
glb, out = a[0], a[1]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(out, exist_ok=True)
W_, H_ = (int(x) for x in opt("--크기", "960x540").split("x"))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "64")); sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W_, H_; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(opt("--노출", "0.0"))
# 무대
stage = opt("--무대", "안뜰밤")
if stage == "안뜰밤":
    ns = {"__file__": os.path.join(HERE, "안뜰밤무대.py"), "__name__": "안뜰밤무대"}; exec(open(ns["__file__"], encoding="utf-8").read(), ns); ns["build"](sc, opt)
elif stage == "돔극장":   # 어안 그림 한 장을 입힌 돔 극장 (돔극장무대.py)
    ns = {"__file__": os.path.join(HERE, "돔극장무대.py"), "__name__": "돔극장무대"}; exec(open(ns["__file__"], encoding="utf-8").read(), ns); ns["build"](sc, opt)
# 인물
before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.abspath(glb)); objs = [o for o in bpy.data.objects if o not in before]
arm = next(o for o in objs if o.type == "ARMATURE")
for o in objs:
    if o.name.startswith("Icosphere"): o.hide_render = True
ps = {}; exec(open(os.path.join(HERE, "피부실감.py"), encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], ps)
ps["apply_all"](os.path.abspath(glb), mats={m for o in objs if o.type == "MESH" for m in o.data.materials if m})
if stage == "돔극장" and float(opt("--옷광택", "0.3")) < 1: ns["matte_cloth"](objs, float(opt("--옷광택", "0.3")))   # 핀 조명에 번들거리던 드레스를 천처럼
roots = [o for o in objs if o.parent is None]
R = bpy.data.objects.new("인물", None); sc.collection.objects.link(R)
for o in roots: o.parent = R
R.rotation_euler.z = math.radians(float(opt("--인물방향", "0"))); bpy.context.view_layer.update()
zs = [(o.matrix_world @ V(c)).z for o in objs if o.type == "MESH" and not o.hide_render for c in o.bound_box]; R.location.z -= min(zs); bpy.context.view_layer.update()
# 팔 내리기: 위팔을 몸 쪽으로(어깨 앞뒤 축으로 돌림) — 방향은 손이 실제로 내려가는 쪽을 재서 정함
down = math.radians(float(opt("--팔내림", "38")))
for side in ("L", "R"):
    pb = arm.pose.bones.get("UpperArm." + side)
    if pb is None: print("  위팔 뼈 없음", side); continue
    hb = arm.pose.bones.get("Hand." + side)
    def hand_z(): bpy.context.view_layer.update(); return (arm.matrix_world @ hb.head).z
    pb.rotation_mode = "XYZ"; best = None
    for ax in range(3):
        for sg in (1, -1):
            pb.rotation_euler = (0, 0, 0); pb.rotation_euler[ax] = sg * down; z = hand_z()
            hx = abs((arm.matrix_world @ hb.head).x)
            if best is None or z < best[0] - 1e-4 or (abs(z - best[0]) < 1e-4 and hx < best[1]): best = (z, hx, ax, sg)
    pb.rotation_euler = (0, 0, 0); pb.rotation_euler[best[2]] = best[3] * down
    print(f"  팔 내림 {side}: 축 {best[2]} 방향 {best[3]:+d} 손 높이 {best[0]:.2f}")
bpy.context.view_layer.update()
# 다리 모으기: 시트 자세는 두 발이 벌어져 뻣뻣해 보임 → 허벅지를 안쪽으로 --다리모으기 도, 발이 뜨지 않게 몸을 내림
legs = math.radians(float(opt("--다리모으기", "5")))
if legs:
    def foot(side): bpy.context.view_layer.update(); return arm.matrix_world @ arm.pose.bones["Foot." + side].head
    z0 = min(foot("L").z, foot("R").z)
    for side in ("L", "R"):
        pb = arm.pose.bones.get("UpperLeg." + side)
        if pb is None: continue
        pb.rotation_mode = "XYZ"; best = None
        for ax in range(3):
            for sg in (1, -1):
                pb.rotation_euler = (0, 0, 0); pb.rotation_euler[ax] = sg * legs; f = foot(side)
                if best is None or abs(f.x) < best[0]: best = (abs(f.x), ax, sg)
        pb.rotation_euler = (0, 0, 0); pb.rotation_euler[best[1]] = best[2] * legs
    R.location.z -= min(foot("L").z, foot("R").z) - z0; bpy.context.view_layer.update()
    print(f"  다리 모음: 두 발 사이 {abs(foot('L').x - foot('R').x):.2f}m")
# 카메라
cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam); sc.camera = cam
SH = {"전신": ((0.35, -5.2, 1.05), (0.0, 0.0, 0.92), 50, 4.0), "무대": ((0.0, -8.6, 1.5), (0.0, 1.0, 2.6), 20, 8.0),
      "반신": ((0.5, -2.4, 1.48), (0.0, 0.0, 1.36), 60, 2.0), "올려": ((0.6, -2.6, 0.45), (0.0, 0.5, 2.6), 24, 5.6),
      "천장": ((0.3, -3.6, 0.9), (0.0, 2.5, 9.0), 14, 8.0), "극장": ((0.0, -9.5, 2.4), (0.0, 2.0, 3.6), 14, 11.0)}
for nm in opt("--샷", "전신,무대,반신").split(","):
    loc, aim, lens, fst = SH[nm]; cam.location = loc; cam.rotation_euler = (V(aim) - V(loc)).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
    cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (V((0, 0, 1.45)) - V(loc)).length; cam.data.dof.aperture_fstop = fst
    sc.render.filepath = os.path.join(out, f"선샷_{nm}.png"); bpy.ops.render.render(write_still=True); print("저장", sc.render.filepath)
