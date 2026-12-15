# -*- coding: utf-8 -*-
"""스캔옷_만들기.py 로 만든 .mhclo 를 다른 체형의 MPFB 몸에 입히고, 자세를 바꿔 따라오는지 찍어 봄
실행: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/스캔옷_입혀보기.py <옷폴더> <결과.png> [몸무게 키]"""
import bpy, sys, os, json, math
from mathutils import Vector as V
import addon_utils
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
a = [x for x in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]) if not x.startswith("--")]
D, OUTP = os.path.abspath(a[0]), os.path.abspath(a[1])
wt, ht = (float(a[2]), float(a[3])) if len(a) > 3 else (0.6, 0.7)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
info = HumanService._create_default_human_info_dict()
MALE = "--남자" in sys.argv   # 남자 옷 입혀 보기 (사용자 2026-12-15 남자 앵커 정장)
info["phenotype"].update({"gender": 1.0 if MALE else 0.0, "weight": wt, "height": ht, "proportions": 0.5 if MALE else 0.6})
st = HumanService.get_default_deserialization_settings(); st["subdiv_levels"] = 0
HumanService.deserialize_from_dict(info, st)
mh = next(o for o in bpy.data.objects if o.type == "MESH" and o.name == "Human")
rig = HumanService.add_builtin_rig(mh, "default")
for p in json.load(open(os.path.join(D, "결과.json"))).values():
    HumanService.add_mhclo_asset(p, mh, asset_type="Clothes", subdiv_levels=0)
scn = bpy.context.scene
sk = bpy.data.materials.new("살"); sk.diffuse_color = (0.85, 0.66, 0.55, 1)
sk.use_nodes = True; sk.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.85, 0.62, 0.5, 1)
mh.data.materials.clear(); mh.data.materials.append(sk)
for o in bpy.data.objects:
    if o.type == "MESH" and o is not mh:
        for m in o.data.materials:
            if m and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED": n.inputs["Roughness"].default_value = 0.9
def pose(on):
    for b in rig.pose.bones: b.rotation_mode = "XYZ"; b.rotation_euler = (0, 0, 0)
    if on:
        rig.pose.bones["upperarm01.L"].rotation_euler = (0, 0, math.radians(-35))
        rig.pose.bones["upperarm01.R"].rotation_euler = (0, 0, math.radians(35))
        rig.pose.bones["lowerarm01.L"].rotation_euler = (math.radians(-50), 0, 0)
        rig.pose.bones["upperleg01.L"].rotation_euler = (math.radians(-35), 0, 0)
        rig.pose.bones["lowerleg01.L"].rotation_euler = (math.radians(45), 0, 0)
    bpy.context.view_layer.update()
scn.render.engine = "CYCLES"; scn.cycles.device = "CPU"; scn.cycles.samples = 24
scn.render.resolution_x, scn.render.resolution_y = 480, 720; scn.view_settings.view_transform = "Standard"
w = bpy.data.worlds.new("w"); scn.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.8, 0.82, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.35
for loc, e in [((-2, -3, 3), 350), ((3, -1, 2), 150), ((0, 3, 3), 200)]:
    L = bpy.data.objects.new("l", bpy.data.lights.new("l", "AREA")); L.data.energy = e; L.data.size = 2
    L.location = loc; scn.collection.objects.link(L)
    L.rotation_euler = (V((0, 0, 1)) - V(loc)).to_track_quat("-Z", "Y").to_euler()
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); scn.collection.objects.link(cam); scn.camera = cam
cam.data.lens = 50
from PIL import Image
if "--몸만" in sys.argv:   # 옷은 숨기고 몸(옷이 지운 자리 포함)만 — 몸을 잘못 잘랐는지 보기
    for o in bpy.data.objects:
        if o.type == "MESH" and o is not mh: o.hide_render = True
tiles = []
NECK = "--목" in sys.argv or "--어깨" in sys.argv
RN = 0.85 if "--어깨" in sys.argv else 0.5   # --어깨: 목 모드보다 멀리서(어깨까지)   # 목·깃 가까이(앞·비스듬히·위에서·뒤) — 깃 검사용
if NECK: scn.render.resolution_x = scn.render.resolution_y = 480
for i, (on, ang) in enumerate([(False, 0), (False, 35), (True, -30), (False, 180)] if not NECK else [(False, 0), (False, 30), (False, -1), (False, 180)]):
    pose(on)
    r = 4.2; th = math.radians(ang)
    cam.location = (r * math.sin(th), -r * math.cos(th), 0.95)
    cam.rotation_euler = (V((0, 0, 0.88)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    if NECK:
        nz = 1.47
        tgt = V((0, 0, nz)); th = math.radians(ang if ang >= 0 else 0)
        cam.location = tgt + (V((0, -0.35 * RN / 0.5, 0.25 * RN / 0.5)) if ang == -1 else V((RN * math.sin(th), -RN * math.cos(th), 0.03)))
        cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    fp = OUTP + f"_{i}.png"; scn.render.filepath = fp; bpy.ops.render.render(write_still=True); tiles.append(fp)
ims = [Image.open(t) for t in tiles]; sheet = Image.new("RGB", (480 * 4, scn.render.resolution_y), "white")
for i, im in enumerate(ims): sheet.paste(im.convert("RGB"), (480 * i, 0)); os.remove(tiles[i])
sheet.save(OUTP)
