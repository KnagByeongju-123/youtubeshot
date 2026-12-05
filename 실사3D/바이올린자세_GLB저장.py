# -*- coding: utf-8 -*-
"""바이올린 연주 자세(바이올린·활 포함)를 여자모델 8번 GLB·블렌더 파일로 저장 (사용자 결정 2026-12-04)
   사용: .bpy_venv/bin/python -I 실사3D/바이올린자세_GLB저장.py --   → models/glb/여자아나운서8_바이올린.glb / .blend
         다른 모델: ... -- --자세 <바이올린자세.py --저장 으로 만든 자세.blend> --결과 models/glb/여자아나운서10_바이올린  (.blend·.glb 를 붙여 저장)
   자세 = 실사3D/바이올린영상/자세.blend 에 운지·활 맞춤(1.07초, 첫 음 G4)을 입혀 동작 "바이올린자세"(1장)로 구움. GLB 는 나뭇결 노드를 못 담아 바이올린은 바탕색, 블렌더 파일은 진짜 나뭇결"""
import bpy, sys, json
a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
bpy.ops.wm.open_mainfile(filepath=opt("--자세", "실사3D/바이올린영상/자세.blend"))
OUT = opt("--결과", "models/glb/여자아나운서8_바이올린"); sc = bpy.context.scene
vp = "실사3D/바이올린재질.py"; VM = {"__file__": vp}; exec(open(vp, encoding="utf-8").read(), VM); VM["apply"](sc)
a += ["--활", "실사3D/바이올린영상/활.json"]
mp = "실사3D/바이올린_움직임.py"; M = {"__file__": mp}; exec(open(mp, encoding="utf-8").read(), M)
MOVE = M["setup"](sc, opt); MOVE(1.07); bpy.context.view_layer.update()
arm = next(o for o in sc.objects if o.type == "ARMATURE")
sc.frame_start = sc.frame_end = 1; sc.frame_set(1)
for o in sc.objects: o.select_set(False)
arm.select_set(True); bpy.context.view_layer.objects.active = arm
with bpy.context.temp_override(active_object=arm, object=arm, selected_objects=[arm], selected_editable_objects=[arm]):
    bpy.ops.object.mode_set(mode="POSE"); bpy.ops.pose.select_all(action="SELECT")
    bpy.ops.nla.bake(frame_start=1, frame_end=1, only_selected=False, visual_keying=True, clear_constraints=True, bake_types={"POSE"})
    bpy.ops.object.mode_set(mode="OBJECT")
arm.animation_data.action.name = "바이올린자세"
for o in list(sc.objects):                                              # 보조 빈 물체(IK 목표 등)는 빼고 바이올린·활은 지금 자리 그대로
    if o.type == "EMPTY" and o.name != "바이올린":
        for c in o.children: mw = c.matrix_world.copy(); c.parent = None; c.matrix_world = mw
        bpy.data.objects.remove(o)
    elif o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o)
for o in sc.objects:
    for c in list(getattr(o, "constraints", [])): o.constraints.remove(c)
bpy.ops.wm.save_as_mainfile(filepath=OUT + ".blend", compress=True)
# GLB 는 절차 무늬(나뭇결 노드)를 못 담음 → 바이올린 재질은 바탕색 하나로 (블렌더 파일에는 진짜 나뭇결 그대로)
COL = {"나무": (0.40, 0.15, 0.04), "앞판": (0.42, 0.16, 0.04), "뒤판": (0.36, 0.12, 0.03), "옆판": (0.36, 0.12, 0.03), "흑단": (0.02, 0.015, 0.012), "브리지": (0.75, 0.6, 0.4), "줄": (0.7, 0.7, 0.68), "활나무": (0.16, 0.06, 0.03), "활털": (0.9, 0.88, 0.8)}
for m in bpy.data.materials:
    if not m.node_tree: continue
    b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b is None or not b.inputs["Base Color"].is_linked: continue
    k = next((k for k in COL if k in m.name), None)
    if k is None: continue
    for l in list(b.inputs["Base Color"].links): m.node_tree.links.remove(l)
    b.inputs["Base Color"].default_value = (*COL[k], 1)
    for nm in ("Roughness", "Metallic"):
        for l in list(b.inputs[nm].links): m.node_tree.links.remove(l)
    print("GLB색", m.name, k)
bpy.ops.export_scene.gltf(filepath=OUT + ".glb", export_format="GLB", export_animations=True, export_frame_range=True, export_force_sampling=True, export_apply=True, export_image_format="JPEG", export_jpeg_quality=90)
print("끝", [o.name for o in sc.objects if o.type != "MESH"])
