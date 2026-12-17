# -*- coding: utf-8 -*-
"""로봇 3가지(4족·바퀴·6족) 움직임 시험 영상 — 뼈에 동작을 넣어 짧게 찍음 (사용자 2026-12-17 '각각 작동도 되는지 확인'·'테스트 영상')
  4족: 대각선 다리 짝이 번갈아 걷는 걸음(트롯) + 몸 위아래 흔들림, 제자리에서 앞으로 조금씩 감
  바퀴: 바퀴 굴러 앞으로 감 + 고개 돌림 + 팔 들어 흔들기 + 집게 오므렸다 폄
  6족: 세 다리씩 번갈아 드는 걸음(삼각 걸음) + 앞 집게 벌렸다 오므림
실행: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/로봇_시험영상.py -- <로봇.blend> <종류 4족|바퀴|6족> <결과폴더> [--초 3] [--크기 480x270]
  → 결과폴더/프레임_####.png (영상은 ffmpeg 로 잇기)"""
import bpy, sys, os, math
from mathutils import Vector as V

a = sys.argv[sys.argv.index("--") + 1:]
BL, KIND, OUT = a[0], a[1], os.path.abspath(a[2])
def opt(k, d): return a[a.index(k) + 1] if k in a else d
SEC = float(opt("--초", 3)); W, H = map(int, opt("--크기", "480x270").split("x")); FPS = 24
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=BL)
sc = bpy.context.scene; N = int(SEC * FPS); sc.frame_start, sc.frame_end = 1, N; sc.render.fps = FPS
rig = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
P = rig.pose.bones
for pb in P: pb.rotation_mode = "XYZ"

def key(pb, f, rot=None, loc=None):
    if rot is not None: pb.rotation_euler = rot; pb.keyframe_insert("rotation_euler", frame=f)
    if loc is not None: pb.location = loc; pb.keyframe_insert("location", frame=f)
def keyobj(o, f, loc): o.location = loc; o.keyframe_insert("location", frame=f)

CYC = FPS            # 한 걸음 주기 1초
step = 2
if KIND == "4족":
    # 대각선 두 다리씩(트롯). 실측(2026-12-17): 엉덩이 +X = 발이 뒤로, 앞무릎 -X·뒷무릎 +X = 굽혀 발 듦
    pairs = {"앞L": 0, "뒤R": 0, "앞R": 0.5, "뒤L": 0.5}
    A = 0.22; LEG = 0.47; SPD = 2 * A * LEG / 0.5   # 발이 땅을 미는 거리 = 몸이 나아가는 거리 (미끄러짐 없게)
    for f in range(1, N + 1, step):
        t = (f - 1) / CYC
        for nm, ph in pairs.items():
            ph_ = 2 * math.pi * (t + ph)
            hip = -A * math.sin(ph_)                 # 앞뒤로 흔듦 (-이면 앞)
            lift = max(0.0, math.cos(ph_)) ** 1.5     # 다리가 앞으로 갈 때만 들어 올림
            kn = 0.7 * lift * (-1 if nm.startswith("앞") else 1)
            key(P[nm + "_엉덩이"], f, rot=(hip, 0, 0))
            key(P[nm + "_무릎"], f, rot=(kn, 0, 0))
            key(P[nm + "_발"], f, rot=(hip + kn, 0, 0))   # 발바닥을 바닥과 나란히 (발 뼈는 +X 가 발끝 올림, 실측)
        key(P["몸통"], f, loc=(0, 0, 0.008 * math.cos(4 * math.pi * t)))
        keyobj(rig, f, (0, -SPD * t, 0))
elif KIND == "바퀴":
    R = 0.17
    for f in range(1, N + 1, step):
        t = (f - 1) / FPS; dist = 0.30 * t
        for pb in P:
            if pb.name.startswith("바퀴"): key(pb, f, rot=(0, dist / R * (1 if pb.head.x > 0 else -1), 0))
        key(P["머리"], f, rot=(0, 0.5 * math.sin(2 * math.pi * t / SEC * 1.0), 0))   # 고개 좌우
        wave = math.sin(2 * math.pi * t * 1.5)
        key(P["L_어깨"], f, rot=(-1.1 * min(1, t), 0, 0))                           # 왼팔 들기
        key(P["L_팔꿈치"], f, rot=(-0.6 + 0.35 * wave, 0, 0))                        # 흔들기
        key(P["R_팔꿈치"], f, rot=(-0.3 * (0.5 + 0.5 * math.sin(2 * math.pi * t)), 0, 0))
        key(P["허리"], f, rot=(0, 0.15 * math.sin(2 * math.pi * t / SEC), 0))
        keyobj(rig, f, (0, -dist, 0))
    # 집게: 손가락 부품을 손 뼈 안에서 벌리기는 어려워 손목을 돌려 보임
    for f in range(1, N + 1, step):
        t = (f - 1) / FPS
        key(P["L_손"], f, rot=(0, 0.8 * math.sin(2 * math.pi * t * 1.5), 0)); key(P["R_손"], f, rot=(0, 0.6 * math.sin(2 * math.pi * t), 0))
elif KIND == "6족":
    grp = {"L0": 0, "R1": 0, "L2": 0, "R0": 0.5, "L1": 0.5, "R2": 0.5}
    for f in range(1, N + 1, step):
        t = (f - 1) / CYC
        for nm, ph in grp.items():
            s = math.sin(2 * math.pi * (t + ph)); lift = max(0.0, s)
            sw = math.cos(2 * math.pi * (t + ph))
            key(P[nm + "_밑동"], f, rot=(0, 0, 0.28 * sw * (1 if nm[0] == "L" else -1)))
            key(P[nm + "_허벅지"], f, rot=(0.35 * lift, 0, 0))
            key(P[nm + "_정강이"], f, rot=(-0.2 * lift, 0, 0))
        cl = 0.35 * (0.5 + 0.5 * math.sin(2 * math.pi * t * 0.8))
        key(P["집게L"], f, rot=(0, 0, cl)); key(P["집게R"], f, rot=(0, 0, -cl))
        key(P["몸통"], f, loc=(0, 0, 0.01 * math.sin(4 * math.pi * t)))
        keyobj(rig, f, (0, -0.25 * t, 0))

# ---------- 무대(저장본에는 조명·카메라·바닥이 없음) ----------
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in eng else "BLENDER_EEVEE"
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.56, 0.58, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(50), math.radians(10), math.radians(30))); bpy.context.object.data.energy = 3.5
bpy.ops.mesh.primitive_plane_add(size=20); fl = bpy.context.object
fm = bpy.data.materials.new("바닥"); fm.use_nodes = True
nt = fm.node_tree; bs = nt.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = 0.8
ck = nt.nodes.new("ShaderNodeTexChecker"); ck.inputs["Scale"].default_value = 40   # 바닥 무늬 = 앞으로 가는지 보이게
ck.inputs["Color1"].default_value = (0.42, 0.42, 0.43, 1); ck.inputs["Color2"].default_value = (0.5, 0.5, 0.51, 1)
nt.links.new(ck.outputs["Color"], bs.inputs["Base Color"]); fl.data.materials.append(fm)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 40
# ---------- 카메라: 비스듬히 앞에서, 로봇을 따라감 ----------
tg = {"4족": (0.38, 2.4), "바퀴": (0.66, 3.3), "6족": (0.45, 3.3)}[KIND]
for f in range(1, N + 1, step):
    sc.frame_set(f); c = rig.location + V((0, 0, tg[0]))
    az = math.radians(35 + 25 * (f - 1) / N); el = math.radians(18); d = tg[1]
    cam.location = c + V((math.sin(az) * math.cos(el) * d, -math.cos(az) * math.cos(el) * d, math.sin(el) * d))
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
sc.render.resolution_x, sc.render.resolution_y = W, H
try: sc.eevee.taa_render_samples = 16
except Exception: pass
sc.render.filepath = os.path.join(OUT, "프레임_")
sc.render.image_settings.file_format = "PNG"
bpy.ops.render.render(animation=True)
print("끝", OUT)
