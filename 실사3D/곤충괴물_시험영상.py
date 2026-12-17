# -*- coding: utf-8 -*-
"""블렌더킷 '돌연변이 곤충 괴물'(models/blenderkit/곤충괴물N) 시험 영상 — 숨쉬기 → 몸을 숙이며 팔을 치켜듦(위협) → 돌아옴 (사용자 2026-12-17)
받은 파일엔 움직임이 서 있는 자세 하나뿐이라 여기서 움직임을 직접 넣음(Auto-Rig Pro 뼈대: 발·손 IK 조절 뼈, 등뼈 c_spine_0N, 머리 c_head.x).
뼈마다 축이 달라서, 세상 기준(앞 = -Y)의 회전·이동을 뼈의 쉬는 자세 축으로 바꿔 넣음.
실행: .bpy_venv/bin/python -I 실사3D/곤충괴물_시험영상.py -- <곤충괴물.blend> <결과.mp4> [--한장 N] [--초 4] [--부터 N]"""
import bpy, sys, os, math, subprocess, shutil
from mathutils import Vector as V, Quaternion as Q

A = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = A[0], A[1]
ONE = int(A[A.index("--한장") + 1]) if "--한장" in A else None
SEC = float(A[A.index("--초") + 1]) if "--초" in A else 4.0
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(SRC))
sc = bpy.context.scene; FPS = 24; N = int(SEC * FPS)
sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = N
rig = bpy.data.objects["rig"]; W3 = rig.matrix_world.to_3x3()

def pb(n):
    p = rig.pose.bones[n]; p.rotation_mode = "QUATERNION"; return p
def rot_world(n, axis, deg, f):
    p = pb(n); la = ((W3 @ p.bone.matrix_local.to_3x3()).inverted() @ V(axis)).normalized()
    p.rotation_quaternion = Q(la, math.radians(deg)); p.keyframe_insert("rotation_quaternion", frame=f)
def rot_world2(n, rots, f):
    p = pb(n); q = Q()
    for axis, deg in rots:
        la = ((W3 @ p.bone.matrix_local.to_3x3()).inverted() @ V(axis)).normalized(); q = Q(la, math.radians(deg)) @ q
    p.rotation_quaternion = q; p.keyframe_insert("rotation_quaternion", frame=f)
def move_world(n, d, f):
    p = rig.pose.bones[n]; p.location = (W3 @ p.bone.matrix_local.to_3x3()).inverted() @ V(d); p.keyframe_insert("location", frame=f)

def ease(t): return t * t * (3 - 2 * t)
def threat(t):
    """0 → 1 → 0: 1.3초쯤부터 숙이며 위협, 2.9초쯤 정점, 끝에 돌아옴"""
    a = ease(min(max((t - 1.2) / 1.0, 0), 1)); b = ease(min(max((t - 3.2) / 0.8, 0), 1))
    return a * (1 - b * 0.6)
for f in range(1, N + 1, 2):
    t = (f - 1) / FPS; br = math.sin(2 * math.pi * t / 1.6); k = threat(t)
    move_world("c_root_master.x", (0, -0.05 * k, -0.02 * br - 0.12 * k), f)
    for i, sp in enumerate(("c_spine_01.x", "c_spine_02.x", "c_spine_03.x")):
        rot_world(sp, (1, 0, 0), 1.5 * br + 9 * k, f)
    look = 18 * math.sin(2 * math.pi * t / 4.0) * (1 - k)          # 두리번거림
    rot_world2("c_head.x", [((0, 0, 1), look), ((1, 0, 0), -2 * br - 22 * k)], f)   # 위협할 때 고개를 쳐듦
    for s, side in ((1, "l"), (-1, "r")):
        sw = math.sin(2 * math.pi * t / 1.6 + (0 if s > 0 else 1.0))
        move_world(f"c_hand_ik.{side}", (s * (0.04 * sw + 0.25 * k), -0.08 * sw - 0.55 * k, 0.03 * br + 0.75 * k), f)
for fc in (rig.animation_data.action.fcurves if hasattr(rig.animation_data.action, "fcurves") else []):
    for kp in fc.keyframe_points: kp.interpolation = "BEZIER"

# ---- 무대: 어두운 바닥, 차가운 윗빛 + 붉은 뒷빛, 안개 느낌 ----
for o in list(sc.objects):
    if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o)
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in eng else "BLENDER_EEVEE"
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.012, 0.014, 0.02, 1)
bpy.ops.mesh.primitive_plane_add(size=40); fl = bpy.context.object
m = bpy.data.materials.new("바닥"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.03, 0.032, 0.035, 1); b.inputs["Roughness"].default_value = 0.35; fl.data.materials.append(m)
def area(loc, tgt, e, col, size):
    bpy.ops.object.light_add(type="AREA", location=loc); l = bpy.context.object; l.data.energy = e; l.data.size = size; l.data.color = col
    l.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler()
area((-2.2, -3.0, 4.2), (0, 0, 1), 450, (0.75, 0.85, 1.0), 2.5)     # 차가운 윗빛
area((1.2, 2.6, 3.2), (0, 0, 1.4), 550, (1.0, 0.2, 0.1), 1.5)       # 붉은 뒷빛(윤곽)
area((3.0, -2.0, 0.6), (0, 0, 0.8), 80, (0.5, 0.6, 1.0), 1.5)       # 약한 아래 채움빛
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 35; cam.data.dof.use_dof = False
for f, (loc, tgt) in ((1, ((-1.6, -5.2, 0.7), (0, 0, 1.0))), (N, ((-0.9, -3.6, 0.55), (0, 0, 1.15)))):   # 낮은 앵글로 천천히 다가감
    cam.location = loc; cam.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
sc.render.resolution_x, sc.render.resolution_y = 480, 270
try:
    sc.eevee.use_gtao = True; sc.eevee.taa_render_samples = 32
except Exception: pass

tmp = OUT + "_프레임"; os.makedirs(tmp, exist_ok=True)
START = int(A[A.index("--부터") + 1]) if "--부터" in A else 1     # 끊긴 촬영 이어 찍기(이미 있는 프레임은 그대로)
frames = [ONE] if ONE else range(START, N + 1)
for f in frames:
    sc.frame_set(f); sc.render.filepath = os.path.join(tmp, f"{f:04d}.png"); bpy.ops.render.render(write_still=True)
if ONE:
    shutil.copy(os.path.join(tmp, f"{ONE:04d}.png"), OUT); print("한장", OUT)
else:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", OUT], check=True)
    shutil.rmtree(tmp); print("완료", OUT)
