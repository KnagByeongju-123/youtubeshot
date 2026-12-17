# -*- coding: utf-8 -*-
"""사람 모양 로봇(로봇1 옷을 입힌 MPFB 남자 몸) 움직임 시험 영상 프레임 — 걷다가 멈춰 손 흔들기
실행: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/로봇사람_시험영상.py -- <옷 폴더(결과.json)> <결과폴더> [--초 3] [--크기 480x270] [--한장 프레임번호] [--저장 <로봇.blend>](로봇만 블렌더·GLB 로 저장하고 끝)
옷 폴더 예: output/옷만들기/로봇1 (그림옷_만들기.py 결과). 프레임은 <결과폴더>/프레임_####.png → ffmpeg 로 이어 붙임"""
import bpy, sys, os, json, math
from mathutils import Vector as V
import addon_utils
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
def opt(k, d):
    return argv[argv.index(k) + 1] if k in argv else d
pos = []; i = 0
while i < len(argv):
    if argv[i].startswith("--"): i += 2; continue
    pos.append(argv[i]); i += 1
D, OUT = os.path.abspath(pos[0]), os.path.abspath(pos[1]); os.makedirs(OUT, exist_ok=True)
SEC = float(opt("--초", 3)); W, H = map(int, opt("--크기", "480x270").split("x")); ONE = opt("--한장", None)
FPS = 24; N = int(SEC * FPS)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
info = HumanService._create_default_human_info_dict()
info["phenotype"].update({"gender": 1.0, "weight": 0.5, "height": 0.7, "proportions": 0.5})
st = HumanService.get_default_deserialization_settings(); st["subdiv_levels"] = 0
HumanService.deserialize_from_dict(info, st)
mh = next(o for o in bpy.data.objects if o.type == "MESH" and o.name == "Human")
rig = HumanService.add_builtin_rig(mh, "default")
for p in json.load(open(os.path.join(D, "결과.json"))).values():
    HumanService.add_mhclo_asset(p, mh, asset_type="Clothes", subdiv_levels=0)
suit = [o for o in bpy.data.objects if o.type == "MESH" and o is not mh and o.name.startswith("Human.")]
mhm = [(m, m.show_viewport) for m in mh.modifiers]
for m, _ in mhm: m.show_viewport = False   # 몸 가림(Delete) 때문에 면이 없어져 무게를 못 옮겼음
for so in suit:   # 로봇 겉모습이 팔·손을 따라오도록 몸의 뼈 무게를 가까운 면에서 그대로 옮김 (옷 묶음 방식은 팔이 안 따라왔음, 2026-12-17)
    for vg in list(so.vertex_groups): so.vertex_groups.remove(vg)
    for vg in mh.vertex_groups:
        if vg.name in rig.data.bones: so.vertex_groups.new(name=vg.name)
    dt = so.modifiers.new("무게", "DATA_TRANSFER"); dt.object = mh; dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}; dt.vert_mapping = "POLYINTERP_NEAREST"
    dt.layers_vgroup_select_src = "ALL"; dt.layers_vgroup_select_dst = "NAME"
    bpy.context.view_layer.objects.active = so
    while so.modifiers[0] != dt: bpy.ops.object.modifier_move_up(modifier=dt.name)
    bpy.ops.object.modifier_apply(modifier=dt.name)
    if not any(m.type == "ARMATURE" for m in so.modifiers):
        am = so.modifiers.new("뼈", "ARMATURE"); am.object = rig
for m, v in mhm: m.show_viewport = v
for o in bpy.data.objects:   # 온몸 옷이라 사람 몸은 숨김 (옷 틈으로 살이 비치지 않게)
    if o.type == "MESH" and (o is mh or o.name.lower().startswith(("eye", "high", "low", "teeth", "tongue", "eyebrow", "eyelash"))): o.hide_render = True
SAVE = opt("--저장", None)   # 로봇만 블렌더 파일로 남김(사용자 2026-12-17 '사람모양로봇은 블랜더로 저장해둬'): 사람 몸은 지우고 로봇 겉모습 + 뼈대만
if SAVE:
    for so in suit:
        mw = so.matrix_world.copy(); so.parent = rig; so.matrix_world = mw; so.hide_render = False; so.hide_viewport = False
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o not in suit]: bpy.data.objects.remove(o)
    rig.name = "로봇사람_뼈대"
    for so in suit: so.name = "로봇사람_겉모습"
    SAVE = os.path.abspath(SAVE); os.makedirs(os.path.dirname(SAVE), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=SAVE)
    bpy.ops.export_scene.gltf(filepath=os.path.splitext(SAVE)[0] + ".glb", export_format="GLB")
    print("저장", SAVE); sys.exit(0)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, N
P = rig.pose.bones
for b in P: b.rotation_mode = "XYZ"
def key(nm, f, rot):
    b = P[nm]; b.rotation_euler = rot; b.keyframe_insert("rotation_euler", frame=f)
WALK = int(N * 0.6)   # 앞 60% 걷기, 뒤는 멈춰 손 흔들기
CYC = 24              # 한 걸음 주기(프레임) = 1초에 두 걸음
SPEED = 1.15          # m/초 — 보폭(다리 20도)에 맞춤, 빠르면 발이 미끄러짐
y = 0.0
for f in range(1, N + 1, 2):
    walking = f <= WALK; t = (f - 1) / CYC
    a = math.sin(2 * math.pi * t) if walking else 0.0
    for s, sg in ((".L", 1), (".R", -1)):
        sw = a * sg                                # 다리 앞뒤 흔들기
        lift = max(0.0, math.sin(2 * math.pi * t + (0 if sg > 0 else math.pi) + math.pi / 2)) if walking else 0.0
        # MPFB 기본 뼈: 허벅지 -X = 앞, 무릎 +X = 굽힘, 위팔 +X = 앞, 아래팔 +X = 굽힘 (2026-12-17 실측)
        u_ = math.radians(-20 * sw); l_ = math.radians(45 * lift)
        key("upperleg01" + s, f, (u_, 0, 0))
        key("lowerleg01" + s, f, (l_, 0, 0))
        key("foot" + s, f, (-(u_ + l_) * 0.7, 0, 0))   # 발바닥을 바닥과 나란히
        key("upperarm01" + s, f, (math.radians(-18 * sw), 0, math.radians(-30 * (1 if s == ".L" else -1))))   # 팔은 A자에서 내리고 같은 쪽 다리와 반대로 흔듦 (왼다리 앞 = 왼팔 뒤)
        key("lowerarm01" + s, f, (math.radians(15 + 15 * max(0, -sw)), 0, 0))
    if not walking:   # 오른팔 들어 손 흔들기
        k = min(1.0, (f - WALK) / 10)
        wv = math.sin(2 * math.pi * (f - WALK) / 12)
        key("upperarm01.R", f, (0, math.radians(90 * k), math.radians(30 - 70 * k)))   # 옆으로 들고 팔을 돌려 굽히는 쪽이 위로 (실측)
        key("lowerarm01.R", f, (math.radians((80 + 20 * wv) * k), 0, 0))   # 아래팔을 세워 좌우로 흔듦
    key("spine03", f, (0, math.radians(4 * a), 0))
    key("neck01", f, (0, math.radians(-6 * math.sin(2 * math.pi * f / N)), 0))
    if walking: y = -SPEED * (f - 1) / FPS
    rig.location = (0, y, 0.012 * abs(math.sin(2 * math.pi * t)) if walking else 0); rig.keyframe_insert("location", frame=f)

eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in eng else "BLENDER_EEVEE"
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.56, 0.58, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(50), math.radians(10), math.radians(30))); bpy.context.object.data.energy = 3.5
bpy.ops.mesh.primitive_plane_add(size=30); fl = bpy.context.object
fm = bpy.data.materials.new("바닥"); fm.use_nodes = True
nt = fm.node_tree; bs = nt.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = 0.8
ck = nt.nodes.new("ShaderNodeTexChecker"); ck.inputs["Scale"].default_value = 60
ck.inputs["Color1"].default_value = (0.42, 0.42, 0.43, 1); ck.inputs["Color2"].default_value = (0.5, 0.5, 0.51, 1)
nt.links.new(ck.outputs["Color"], bs.inputs["Base Color"]); fl.data.materials.append(fm)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 45
for f in range(1, N + 1, 2):
    sc.frame_set(f); c = V((0, rig.location.y, 0.95))
    az = math.radians(30 - 20 * (f - 1) / N); el = math.radians(8); d = 5.2
    cam.location = c + V((math.sin(az) * math.cos(el) * d, -math.cos(az) * math.cos(el) * d, math.sin(el) * d))
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
sc.render.resolution_x, sc.render.resolution_y = W, H
try: sc.eevee.taa_render_samples = 16
except Exception: pass
sc.render.image_settings.file_format = "PNG"
if ONE:
    sc.frame_set(int(ONE)); sc.render.filepath = os.path.join(OUT, f"한장_{int(ONE):04d}.png"); bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = os.path.join(OUT, "프레임_"); bpy.ops.render.render(animation=True)
print("끝", OUT)
