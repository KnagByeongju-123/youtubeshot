# -*- coding: utf-8 -*-
"""함선이 레이저포를 쏘는 샘플샷 (사용자 2026-12-17 '함선에서 레이저포를 쏘는 샷') — 오리지널 새벽매급 순양함(models/glb/함선_순양함.blend)
갑판 위에 쌍열 포탑 2개를 얹고(여기서 만듦), 번갈아 붉은 레이저 탄을 앞·오른쪽으로 쏨: 포구 섬광 + 포신 반동 + 탄이 빛나며 날아감.
카메라는 함선 옆에 떠서 천천히 미끄러지는 드론샷(함선 기준으로 찍음 — 별은 아주 멀어 함선이 움직여도 그대로 보임).
실행: .bpy_venv/bin/python -I 실사3D/함선_레이저샷.py -- <함선_순양함.blend> <결과.mp4> [--한장 N] [--부터 N] [--초 4] [--크기 480x270] [--색 빨강|파랑|초록]"""
import bpy, sys, os, math, subprocess, shutil
from mathutils import Vector as V, Euler

A = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = A[0], A[1]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
ONE = int(opt("--한장", 0)) or None; START = int(opt("--부터", 1)); SEC = float(opt("--초", 4))
RW, RH = (int(x) for x in opt("--크기", "480x270").split("x"))
COL = {"빨강": (1.0, 0.12, 0.06), "파랑": (0.25, 0.55, 1.0), "초록": (0.3, 1.0, 0.35)}[opt("--색", "빨강")]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(SRC))
sc = bpy.context.scene; FPS = 24; N = int(SEC * FPS); sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = N
for o in list(sc.objects):
    if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o)

# ---- 우주(별 + 희미한 성운) ----
w = bpy.data.worlds.new("우주"); sc.world = w; w.use_nodes = True; Nn = w.node_tree.nodes; L = w.node_tree.links
bg = Nn["Background"]; tc = Nn.new("ShaderNodeTexCoord")
vo = Nn.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 420; L.new(tc.outputs["Generated"], vo.inputs["Vector"])
st = Nn.new("ShaderNodeMath"); st.operation = "LESS_THAN"; st.inputs[1].default_value = 0.035; L.new(vo.outputs["Distance"], st.inputs[0])
br = Nn.new("ShaderNodeMath"); br.operation = "MULTIPLY"; L.new(st.outputs[0], br.inputs[0]); L.new(vo.outputs["Color"], br.inputs[1])
pw = Nn.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 3; L.new(br.outputs[0], pw.inputs[0])
sg = Nn.new("ShaderNodeMath"); sg.operation = "MULTIPLY"; sg.inputs[1].default_value = 6; L.new(pw.outputs[0], sg.inputs[0])
ns = Nn.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 2.5; ns.inputs["Detail"].default_value = 6; L.new(tc.outputs["Generated"], ns.inputs["Vector"])
rp = Nn.new("ShaderNodeValToRGB"); e = rp.color_ramp.elements; e[0].position = 0.45; e[0].color = (0, 0, 0, 1); e[1].position = 0.75; e[1].color = (0.05, 0.02, 0.08, 1)
L.new(ns.outputs["Fac"], rp.inputs["Fac"])
ad = Nn.new("ShaderNodeMix"); ad.data_type = "RGBA"; ad.blend_type = "ADD"; ad.inputs["Factor"].default_value = 1
L.new(rp.outputs["Color"], ad.inputs[6]); L.new(sg.outputs[0], ad.inputs[7]); L.new(ad.outputs[2], bg.inputs["Color"])

# ---- 빛: 해 + 푸른 반사광, 선체는 덜 금속스럽게 ----
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(50), math.radians(-25), math.radians(-60))); s = bpy.context.object; s.data.energy = 5; s.data.color = (1, 0.95, 0.88)
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(-150), 0, math.radians(30))); s = bpy.context.object; s.data.energy = 1.6; s.data.color = (0.45, 0.6, 1)
hm = bpy.data.materials.get("선체")
if hm:
    b = hm.node_tree.nodes["Principled BSDF"]; b.inputs["Metallic"].default_value = 0.35; b.inputs["Roughness"].default_value = 0.5
M_HULL = hm or bpy.data.materials.new("선체"); M_DARK = bpy.data.materials.get("어두운판") or M_HULL

def emat(name, col, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree.nodes
    for x in list(n): n.remove(x)
    em = n.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*col, 1); em.inputs["Strength"].default_value = strength
    o_ = n.new("ShaderNodeOutputMaterial"); m.node_tree.links.new(em.outputs[0], o_.inputs[0]); return m
M_BOLT = emat("레이저", tuple(min(1, c * 1.0 + 0.25) for c in COL), 60)      # 가운데는 희게 타는 느낌
M_GLOW = emat("레이저빛", COL, 18)

# ---- 쌍열 포탑 2개(갑판 위) ----
def obj(prim, name, m, **kw):
    getattr(bpy.ops.mesh, prim)(**kw); o = bpy.context.object; o.name = name; o.data.materials.append(m); return o
def keyhide(o, f_on, f_off):
    """f_on~f_off 동안만 보이게(크기 0 ↔ 1, 끊어서)"""
    for f, s in ((1, 0), (f_on, 1), (f_off, 0)):
        if f < 1: continue
        o.scale = (s, s, s) if s else (0.0001,) * 3; o.keyframe_insert("scale", frame=f)
    for fc in (o.animation_data.action.fcurves if hasattr(o.animation_data.action, "fcurves") else []):
        if fc.data_path == "scale":
            for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"

YAW, PITCH = 40, 20         # 포가 오른쪽(+X) 앞으로 40°, 위로 20°(함교 탑 위로 넘어감)
TURRETS = [(6, 16.0), (28, 16.0)]
TS = 1.5                    # 포탑 크기 배율
shots = []                  # (포구 위치, 방향, 쏘는 시각, 포신 물체)
for ti, (ty, tz) in enumerate(TURRETS):
    piv = bpy.data.objects.new(f"포탑{ti}", None); sc.collection.objects.link(piv); piv.location = (0, ty, tz); piv.scale = (TS, TS, TS)
    piv.rotation_euler = Euler((math.radians(-PITCH * 0.0), 0, math.radians(YAW)), "XYZ")
    base = obj("primitive_cylinder_add", f"포탑받침{ti}", M_DARK, radius=3.4, depth=1.2, vertices=24, location=(0, 0, 0.6)); base.parent = piv
    house = obj("primitive_cube_add", f"포탑몸{ti}", M_HULL, size=1, location=(0, 0.6, 2.2)); house.scale = (6.5, 7.5, 2.6); house.parent = piv
    bev = house.modifiers.new("깎기", "BEVEL"); bev.width = 0.5; bev.segments = 2
    for k, sx in enumerate((-1.2, 1.2)):
        bar = bpy.data.objects.new(f"포신축{ti}{k}", None); sc.collection.objects.link(bar); bar.parent = piv
        bar.location = (sx, -2.0, 2.4); bar.rotation_euler = (math.radians(-PITCH), 0, 0)   # 음수 = 포신이 위로
        tube = obj("primitive_cylinder_add", f"포신{ti}{k}", M_DARK, radius=0.42, depth=10, vertices=12, location=(0, -5, 0), rotation=(math.pi / 2, 0, 0)); tube.parent = bar
        tip = obj("primitive_cylinder_add", f"포구{ti}{k}", M_HULL, radius=0.6, depth=1.2, vertices=12, location=(0, -10, 0), rotation=(math.pi / 2, 0, 0)); tip.parent = bar
        bpy.context.view_layer.update()
        mw = bar.matrix_world; muzzle = mw @ V((0, -10.8, 0)); d = (mw.to_3x3() @ V((0, -1, 0))).normalized()
        shots.append((muzzle, d, bar))
# 쏘는 순서: 포탑0 왼쪽 → 포탑1 왼쪽 → 포탑0 오른쪽 → 포탑1 오른쪽 … (0.4초마다)
order = [0, 2, 1, 3]
times = [0.45 + 0.35 * i for i in range(int((SEC - 0.6) / 0.35) + 1)]
SPEED = 650                 # 탄 속도 m/s
BOLT = 26                   # 탄 길이 m
for i, t0 in enumerate(times):
    muzzle, d, bar = shots[order[i % 4]]
    f0 = int(round(t0 * FPS)) + 1
    # 포신 반동(뒤로 0.9m 밀렸다 돌아옴)
    rest = bar.location.copy(); back = V((0, 0.9, 0))
    bar.location = rest; bar.keyframe_insert("location", frame=max(f0 - 1, 1))
    bar.location = rest + V((0, 0.9 * math.cos(math.radians(PITCH)), -0.9 * math.sin(math.radians(PITCH)) * 0)); bar.keyframe_insert("location", frame=f0)
    bar.location = rest; bar.keyframe_insert("location", frame=f0 + 6)
    # 탄: 가는 심지(흰빛) + 굵은 빛 껍질, 포구에서 날아감
    q = d.to_track_quat("Z", "Y")
    core = obj("primitive_cylinder_add", f"탄{i}", M_BOLT, radius=0.35, depth=BOLT, vertices=10, location=muzzle)
    glow = obj("primitive_cylinder_add", f"탄빛{i}", M_GLOW, radius=0.9, depth=BOLT * 1.1, vertices=10, location=muzzle)
    for o in (core, glow):
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = q
        for f in (f0, N + 1):
            tt = (f - f0) / FPS; o.location = muzzle + d * (BOLT / 2 + SPEED * tt); o.keyframe_insert("location", frame=f)
        for fc in (o.animation_data.action.fcurves if hasattr(o.animation_data.action, "fcurves") else []):
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
        keyhide(o, f0, N + 2)
    # 포구 섬광: 빛 공 + 점광원(번쩍 → 0.2초에 사라짐)
    fl = obj("primitive_uv_sphere_add", f"섬광{i}", M_GLOW, radius=1.8, segments=12, ring_count=8, location=muzzle + d * 1.0)
    keyhide(fl, f0, f0 + 3)
    bpy.ops.object.light_add(type="POINT", location=muzzle + d * 2 + V((0, 0, 1.5))); lt = bpy.context.object; lt.data.color = COL; lt.data.shadow_soft_size = 1
    for f, en in ((f0 - 1, 0), (f0, 7e4), (f0 + 2, 3e4), (f0 + 5, 0)):
        if f >= 1: lt.data.energy = en; lt.data.keyframe_insert("energy", frame=f)

# ---- 카메라: 함선 오른쪽 위에 떠서 천천히 앞쪽으로 미끄러짐 ----
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 32; cam.data.clip_end = 20000
for f in range(1, N + 1, 2):
    t = (f - 1) / FPS; u = t / SEC
    loc = V((78 - 8 * u, 58 - 30 * u, 26 - 4 * u)) + V((math.sin(t * 6.3) * 0.12, 0, math.sin(t * 4.7) * 0.1))
    tgt = V((6, 2 - 18 * u, 13))
    cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)

# ---- 그리기: EEVEE + 빛 번짐 ----
en = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in en else "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = RW, RH
try: sc.eevee.taa_render_samples = 24
except Exception: pass
try:
    ng = bpy.data.node_groups.new("합성", "CompositorNodeTree"); sc.compositing_node_group = ng
    rl = ng.nodes.new("CompositorNodeRLayers"); gl = ng.nodes.new("CompositorNodeGlare")
    try: gl.inputs["Type"].default_value = "Fog Glow"
    except Exception: pass
    for k, v in (("Threshold", 1.0), ("Strength", 0.8), ("Size", 0.7)):
        try: gl.inputs[k].default_value = v
        except Exception: pass
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); go = ng.nodes.new("NodeGroupOutput")
    ng.links.new(rl.outputs["Image"], gl.inputs["Image"]); ng.links.new(gl.outputs["Image"], go.inputs[0]); print("빛 번짐 켬")
except Exception as ex:
    print("빛 번짐 건너뜀", ex)

tmp = OUT + "_프레임"; os.makedirs(tmp, exist_ok=True)
for f in ([ONE] if ONE else range(START, N + 1)):
    sc.frame_set(f); sc.render.filepath = os.path.join(tmp, f"{f:04d}.png"); bpy.ops.render.render(write_still=True)
if ONE:
    shutil.copy(os.path.join(tmp, f"{ONE:04d}.png"), OUT); shutil.rmtree(tmp); print("한장", OUT)
else:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", OUT], check=True)
    shutil.rmtree(tmp); print("완료", OUT)
