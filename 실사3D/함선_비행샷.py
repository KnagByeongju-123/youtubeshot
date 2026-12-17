# -*- coding: utf-8 -*-
"""함선이 날아가는 샘플샷 (사용자 2026-12-17 '함선이 날아가는 장면 샘플샷') — 오리지널 함선(models/glb/함선_*.blend, 깃에 있음)
우주(별 + 큰 행성 + 해) 속에서 함선이 카메라 위를 스쳐 지나 멀어짐: 앞머리가 머리 위로 → 긴 배 밑 → 엔진 불빛이 멀어짐.
카메라는 제자리에서 함선을 따라 고개를 돌림(약간 늦게) + 살짝 흔들림.
실행: .bpy_venv/bin/python -I 실사3D/함선_비행샷.py -- <함선.blend> <결과.mp4> [--한장 N] [--부터 N] [--초 4] [--크기 480x270]"""
import bpy, sys, os, math, subprocess, shutil
from mathutils import Vector as V

A = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = A[0], A[1]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
ONE = int(opt("--한장", 0)) or None; START = int(opt("--부터", 1)); SEC = float(opt("--초", 4))
RW, RH = (int(x) for x in opt("--크기", "480x270").split("x"))
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(SRC))
sc = bpy.context.scene; FPS = 24; N = int(SEC * FPS); sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = N
root = [o for o in sc.objects if o.type == "EMPTY" and o.parent is None][0]
for o in list(sc.objects):
    if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o)

# ---- 우주: 별(보로노이 점) + 희미한 성운 ----
w = bpy.data.worlds.new("우주"); sc.world = w; w.use_nodes = True; nt = w.node_tree; Nn = nt.nodes; L = nt.links
bg = Nn["Background"]; tc = Nn.new("ShaderNodeTexCoord")
vo = Nn.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 420; vo.inputs["Randomness"].default_value = 1
L.new(tc.outputs["Generated"], vo.inputs["Vector"])
st = Nn.new("ShaderNodeMath"); st.operation = "LESS_THAN"; st.inputs[1].default_value = 0.035; L.new(vo.outputs["Distance"], st.inputs[0])
br = Nn.new("ShaderNodeMath"); br.operation = "MULTIPLY"; L.new(st.outputs[0], br.inputs[0]); L.new(vo.outputs["Color"], br.inputs[1])   # 별마다 밝기 다르게
pw = Nn.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 3; L.new(br.outputs[0], pw.inputs[0])
sg = Nn.new("ShaderNodeMath"); sg.operation = "MULTIPLY"; sg.inputs[1].default_value = 6; L.new(pw.outputs[0], sg.inputs[0])
ns = Nn.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 2.5; ns.inputs["Detail"].default_value = 6; L.new(tc.outputs["Generated"], ns.inputs["Vector"])
rp = Nn.new("ShaderNodeValToRGB"); e = rp.color_ramp.elements; e[0].position = 0.45; e[0].color = (0, 0, 0, 1); e[1].position = 0.75; e[1].color = (0.05, 0.02, 0.08, 1)
L.new(ns.outputs["Fac"], rp.inputs["Fac"])
ad = Nn.new("ShaderNodeMix"); ad.data_type = "RGBA"; ad.blend_type = "ADD"; ad.inputs["Factor"].default_value = 1
L.new(rp.outputs["Color"], ad.inputs[6]); L.new(sg.outputs[0], ad.inputs[7]); L.new(ad.outputs[2], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 1

# ---- 큰 행성(아래 오른쪽 멀리) + 대기 테두리 ----
def pmat():
    m = bpy.data.materials.new("행성"); m.use_nodes = True; t = m.node_tree; n = t.nodes; b = n["Principled BSDF"]
    no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 3; no.inputs["Detail"].default_value = 10
    r = n.new("ShaderNodeValToRGB"); el = r.color_ramp.elements
    el[0].position = 0.45; el[0].color = (0.02, 0.08, 0.25, 1); el[1].position = 0.55; el[1].color = (0.35, 0.28, 0.18, 1)
    c = r.color_ramp.elements.new(0.68); c.color = (0.8, 0.8, 0.82, 1)
    t.links.new(no.outputs["Fac"], r.inputs["Fac"]); t.links.new(r.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.8
    return m
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=2600, location=(2200, -5200, -2600))
pl = bpy.context.object; bpy.ops.object.shade_smooth(); pl.data.materials.append(pmat())
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=2680, location=pl.location)
at = bpy.context.object; bpy.ops.object.shade_smooth()
m = bpy.data.materials.new("대기"); m.use_nodes = True; t = m.node_tree; n = t.nodes
for x in list(n): n.remove(x)
lw = n.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.25
em = n.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.3, 0.55, 1.0, 1)
tr = n.new("ShaderNodeBsdfTransparent"); mx = n.new("ShaderNodeMixShader"); o_ = n.new("ShaderNodeOutputMaterial")
sm = n.new("ShaderNodeMath"); sm.operation = "MULTIPLY"; sm.inputs[1].default_value = 1.6
t.links.new(lw.outputs["Facing"], sm.inputs[0]); t.links.new(sm.outputs[0], em.inputs["Strength"])
t.links.new(lw.outputs["Facing"], mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(em.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o_.inputs[0])
try: m.surface_render_method = "BLENDED"
except Exception: m.blend_method = "BLEND"
at.data.materials.append(m)

# ---- 해(옆 위에서 강하게) + 약한 푸른 반사광 ----
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(50), math.radians(-25), math.radians(-60))); s = bpy.context.object; s.data.energy = 5; s.data.color = (1, 0.95, 0.88)
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(-150), 0, math.radians(30))); s = bpy.context.object; s.data.energy = 1.6; s.data.color = (0.45, 0.6, 1)   # 아래(행성 쪽)에서 오는 푸른 반사광
hm = bpy.data.materials.get("선체")      # 금속이 검은 우주만 비춰 너무 어두움 → 덜 금속스럽게
if hm:
    b = hm.node_tree.nodes["Principled BSDF"]; b.inputs["Metallic"].default_value = 0.35; b.inputs["Roughness"].default_value = 0.5

# ---- 엔진 불빛이 몸통을 비추게 + 뒤로 뻗는 불꽃 ----
eng = [o for o in sc.objects if o.type == "MESH" and o.data.materials and o.data.materials[0].name.startswith("엔진빛")]
fm = bpy.data.materials.new("불꽃"); fm.use_nodes = True; t = fm.node_tree; n = t.nodes
for x in list(n): n.remove(x)
lw = n.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.6
em = n.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.35, 0.6, 1.0, 1); em.inputs["Strength"].default_value = 3
tr = n.new("ShaderNodeBsdfTransparent"); mx = n.new("ShaderNodeMixShader"); o_ = n.new("ShaderNodeOutputMaterial")
inv = n.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1; t.links.new(lw.outputs["Facing"], inv.inputs[1])
hf = n.new("ShaderNodeMath"); hf.operation = "MULTIPLY"; hf.inputs[1].default_value = 0.45; t.links.new(inv.outputs[0], hf.inputs[0])
t.links.new(hf.outputs[0], mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(em.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o_.inputs[0])
try: fm.surface_render_method = "BLENDED"
except Exception: fm.blend_method = "BLEND"
for o in eng:
    c = o.matrix_world.translation.copy(); r = max(o.dimensions.x, o.dimensions.z) / 2
    bpy.ops.object.light_add(type="POINT", location=c + V((0, 4, 0))); l = bpy.context.object; l.data.energy = 4e5; l.data.color = (0.4, 0.65, 1); l.data.shadow_soft_size = r
    l.parent = root; l.matrix_parent_inverse = root.matrix_world.inverted()
    # (뒤로 뻗는 불꽃 원뿔은 회색 가시처럼 보여서 뺌 — 엔진 원판 빛 + 빛 번짐만)

# ---- 움직임: 함선은 앞(-Y)으로 날아감, 카메라는 거의 제자리에서 따라 봄 ----
CAM = V((38, 10, -34))
def ship_y(t): return 230 - 115 * t            # 초속 115m
for f in (1, N):
    t = (f - 1) / FPS; root.location = (0, ship_y(t), 0); root.rotation_euler = (0, math.radians(-4 * t / SEC), 0)
    root.keyframe_insert("location", frame=f); root.keyframe_insert("rotation_euler", frame=f)
for fc in (root.animation_data.action.fcurves if hasattr(root.animation_data.action, "fcurves") else []):
    for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 24; cam.data.clip_end = 20000
for f in range(1, N + 1, 2):
    t = (f - 1) / FPS
    tgt = V((0, ship_y(max(t - 0.35, 0)) - 40, 2))            # 조금 늦게 따라감(앞쪽을 봄)
    sh = V((math.sin(t * 7.1) * 0.15, 0, math.sin(t * 5.3) * 0.12))
    cam.location = CAM + V((0, -6 * t, 0)) + sh
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)

# ---- 그리기: EEVEE + 빛 번짐(합성 Glare) ----
en = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in en else "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = RW, RH
try: sc.eevee.taa_render_samples = 32
except Exception: pass
try:
    ng = bpy.data.node_groups.new("합성", "CompositorNodeTree"); sc.compositing_node_group = ng
    rl = ng.nodes.new("CompositorNodeRLayers"); gl = ng.nodes.new("CompositorNodeGlare")
    try: gl.inputs["Type"].default_value = "Fog Glow"
    except Exception:
        try: gl.glare_type = "FOG_GLOW"
        except Exception: pass
    for k, v in (("Threshold", 1.0), ("Strength", 0.6), ("Size", 0.6)):
        try: gl.inputs[k].default_value = v
        except Exception: pass
    out = ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); go = ng.nodes.new("NodeGroupOutput")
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
