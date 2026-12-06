"""합주 영상에 쓴 사람 모델(A = 10번, B = 8번)을 촬영 때와 같은 차림·재질(바이올린 재질·검은 플랫·피부)로 GLB 저장 — 뼈·표정(셰이프키)·바이올린·활 포함
   .bpy_venv/bin/python -I 실사3D/바이올린합주/모델_GLB저장.py -- --누구 A --결과 models/glb/여자아나운서10_합주.glb [--때 20.3]
   --때 를 주면 곡의 그 순간 연주 자세로, 없으면 파일에 저장된 자세 그대로"""
import bpy, sys, os
a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
ROOT = "/home/user/youtubeshot"; os.chdir(ROOT); HERE = "실사3D/바이올린합주"
K = {"__file__": os.path.join(ROOT, HERE, "합주카메라.py")}; exec(open(K["__file__"], encoding="utf-8").read(), K)
WHO = opt("--누구"); P = K["PEOPLE"][WHO]
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, P["자세"])); sc = bpy.context.scene
vp = "실사3D/바이올린재질.py"; VM = {"__file__": vp}; exec(open(vp, encoding="utf-8").read(), VM); VM["apply"](sc)
ns = {}; exec(open("실사3D/피부실감.py", encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], ns)
ns["apply_all"]("models/glb/" + P["모델"] + ".glb", mats={m for o in sc.objects if o.type == "MESH" and o.name.startswith("버스킹.") for m in o.data.materials if m}, blush=1.5)
BK = bpy.data.materials.new("검은플랫"); BK.use_nodes = True; _b = BK.node_tree.nodes["Principled BSDF"]
_b.inputs["Base Color"].default_value = (0.010, 0.009, 0.010, 1); _b.inputs["Roughness"].default_value = 0.8
for o in sc.objects:
    if o.type == "MESH" and "ballet_flats" in o.name:
        for k in range(len(o.data.materials)): o.data.materials[k] = BK
if opt("--때"):
    MA = P["옵션"] + ["--활", os.path.join("실사3D/비스트로FPV", "활.json" if WHO == "A" else "활2.json")]
    mopt = lambda k, d=None: MA[MA.index(k) + 1] if k in MA else d
    mp = "실사3D/바이올린_움직임.py"; M = {"__file__": mp}; exec(open(mp, encoding="utf-8").read(), M); MOVE = M["setup"](sc, mopt); MOVE(float(opt("--때")))
bpy.context.view_layer.update()
# glTF 가 읽을 수 있게 재질을 단순하게: 그림(색·알파·노멀)만 Principled 에 바로 이음. 촬영용 피부 효과(그룹 노드)·나무결(노이즈)은 GLB 에 못 들어가 → 색 그림·단색으로
def imgs(nt, seen=None):
    out = []
    for n in nt.nodes:
        if n.type == "TEX_IMAGE" and n.image: out.append(n.image)
        if n.type == "GROUP" and n.node_tree: out += imgs(n.node_tree)
    return out
FLAT = {"f홀": (0.006, 0.0035, 0.002), "바이올린": (0.42, 0.16, 0.04), "브리지": (0.62, 0.42, 0.22), "바이올린나무": (0.42, 0.16, 0.04), "흑단": (0.02, 0.018, 0.016), "줄": (0.75, 0.72, 0.68), "활나무": (0.28, 0.11, 0.04), "활털": (0.92, 0.9, 0.85), "검은플랫": (0.01, 0.009, 0.01)}
done = {}
for o in sc.objects:
    if o.type != "MESH": continue
    for i, m in enumerate(o.data.materials):
        if not m or not m.node_tree: continue
        if m.name in done: o.data.materials[i] = done[m.name]; continue
        old = m.node_tree; op = next((n for n in old.nodes if n.type == "BSDF_PRINCIPLED"), None)
        rough = op.inputs["Roughness"].default_value if op and not op.inputs["Roughness"].is_linked else 0.5
        nm = bpy.data.materials.new(m.name); nm.use_nodes = True; nt = nm.node_tree; P = nt.nodes["Principled BSDF"]; P.inputs["Roughness"].default_value = rough
        base = None
        for k in FLAT:
            if m.name.startswith(k): P.inputs["Base Color"].default_value = (*FLAT[k], 1); P.inputs["Metallic"].default_value = 0.6 if k == "줄" else 0
        if not any(m.name.startswith(k) for k in FLAT):
            L = imgs(old); low = lambda im: im.name.lower()
            col = [im for im in L if not any(x in low(im) for x in ("normal", "_nm", "spec", "rough", "bump", "ao", "translu", "sss"))]
            nrm = [im for im in L if "normal" in low(im) or "_nm" in low(im)]
            if col:
                col.sort(key=lambda im: -(im.size[0] * im.size[1])); T = nt.nodes.new("ShaderNodeTexImage"); T.image = col[0]
                nt.links.new(T.outputs["Color"], P.inputs["Base Color"])
                if any(x in m.name for x in ("hair", "eyebrow", "eyelash")): nt.links.new(T.outputs["Alpha"], P.inputs["Alpha"]); nm.blend_method = "HASHED" if hasattr(nm, "blend_method") else None
            if nrm:
                T2 = nt.nodes.new("ShaderNodeTexImage"); T2.image = nrm[0]; T2.image.colorspace_settings.name = "Non-Color"; N = nt.nodes.new("ShaderNodeNormalMap")
                nt.links.new(T2.outputs["Color"], N.inputs["Color"]); nt.links.new(N.outputs["Normal"], P.inputs["Normal"])
        done[m.name] = nm; o.data.materials[i] = nm
# 옷에 가려지는 몸 부분(MASK 모디파이어)을 메시에서 실제로 지움 — GLB 는 모디파이어를 안 가져가 몸이 옷을 뚫고 보임 (표정 셰이프키는 그대로 남음)
import bmesh
for o in sc.objects:
    if o.type != "MESH": continue
    for md in [m for m in o.modifiers if m.type == "MASK" and m.vertex_group in o.vertex_groups]:
        gi = o.vertex_groups[md.vertex_group].index; bm = bmesh.new(); bm.from_mesh(o.data); dl = bm.verts.layers.deform.verify()
        kill = [v for v in bm.verts if ((gi in v[dl] and v[dl][gi] > 0.0) == md.invert_vertex_group)]
        bmesh.ops.delete(bm, geom=kill, context="VERTS"); bm.to_mesh(o.data); bm.free(); vg = md.vertex_group; o.modifiers.remove(md); print("  가림 지움", o.name, vg, len(kill))
    for md in [m for m in o.modifiers if m.type == "SUBSURF"]: o.modifiers.remove(md)
# 연주 자세를 GLB 의 기본 모양으로 굳힘 — GLB 는 블렌더의 '부피 보존' 휘기를 못 해 팔을 든 어깨가 접혀 주름·혹이 생김(사용자 지적 2026-12-06)
#  → 블렌더에서 보이는 모양(부피 보존 휘기)을 메시에 그대로 넣고, 지금 자세를 뼈의 기본 자세로 바꿈(뼈는 살아 있어 다른 자세로 움직일 수 있음)
arm = next(o for o in sc.objects if o.type == "ARMATURE")
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
def deformed(o):
    e = o.evaluated_get(dg); return [v.co.copy() for v in e.data.vertices]
baked = {}
for o in sc.objects:
    if o.type != "MESH" or not any(m.type == "ARMATURE" and m.object == arm for m in o.modifiers): continue
    keep = [m for m in o.modifiers if m.type != "ARMATURE"]
    for m in keep: m.show_viewport = False
    kb = o.data.shape_keys.key_blocks if o.data.shape_keys else []
    if kb:
        o.show_only_shape_key = True; shapes = []
        for i in range(len(kb)):
            o.active_shape_key_index = i; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); shapes.append(deformed(o))
        o.show_only_shape_key = False; o.active_shape_key_index = 0
    else:
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); shapes = [deformed(o)]
    for m in keep: m.show_viewport = True
    if len(shapes[0]) != len(o.data.vertices): print("  굳히기 건너뜀(점 수 다름)", o.name); continue
    baked[o.name] = shapes
# 지금 보이는 뼈 자세를 그대로 적고, 자세를 움직이던 장치(제약·드라이버·움직임·프레임 함수)를 떼어 냄
vis = {pb.name: pb.matrix.copy() for pb in arm.pose.bones}
for h in (bpy.app.handlers.frame_change_pre, bpy.app.handlers.frame_change_post): h.clear()
for pb in arm.pose.bones:
    for c in list(pb.constraints): pb.constraints.remove(c)
if arm.animation_data:
    arm.animation_data.action = None
    for d in list(arm.animation_data.drivers): arm.animation_data.drivers.remove(d)
def depth(b): return 0 if not b.parent else 1 + depth(b.parent)
for pb in sorted(arm.pose.bones, key=depth):
    pb.matrix = vis[pb.name]; bpy.context.view_layer.update()
bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = arm; arm.select_set(True)
bpy.ops.object.mode_set(mode="POSE"); bpy.ops.pose.armature_apply(selected=False); bpy.ops.object.mode_set(mode="OBJECT")
for n, shapes in baked.items():
    o = sc.objects[n]; kb = o.data.shape_keys.key_blocks if o.data.shape_keys else []
    flat = [c for co in shapes[0] for c in co]; o.data.vertices.foreach_set("co", flat)
    for i, k in enumerate(kb): k.data.foreach_set("co", [c for co in shapes[i] for c in co])
    o.data.update()
print("  자세 굳힘", len(baked), "개 메시")
# 연주 자세를 한 장 움직임으로 넣음(뼈는 그대로 살아 있음 — 다른 프로그램에서 열면 그 자세로 보임)
arm = next(o for o in sc.objects if o.type == "ARMATURE")
for pb in arm.pose.bones:
    pb.keyframe_insert("location", frame=1); pb.keyframe_insert("rotation_quaternion" if pb.rotation_mode == "QUATERNION" else "rotation_euler", frame=1); pb.keyframe_insert("scale", frame=1)
if arm.animation_data and arm.animation_data.action: arm.animation_data.action.name = "연주자세"
sc.frame_start = sc.frame_end = 1
for o in sc.objects: o.select_set(o.type in ("MESH", "ARMATURE", "EMPTY") and not o.hide_render and o.visible_get())
out = os.path.abspath(opt("--결과")); os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=True, export_apply=False, export_skins=True, export_morph=True,
                          export_animations=True, export_frame_range=True, export_force_sampling=True, export_image_format="AUTO", export_yup=True)
print("저장", out, f"{os.path.getsize(out) / 1e6:.1f}MB")
