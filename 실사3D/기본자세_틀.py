# -*- coding: utf-8 -*-
"""MakeHuman(MPFB) 기본자세(A자) 몸을 앞·뒤 정사영으로 찍은 '옷 그림 틀'
이 틀 위에 옷을 그린 그림(AI·직접)을 받으면, 같은 자리에서 옷 3D 에 바로 비춰 입힐 수 있다.
실행: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/기본자세_틀.py <결과폴더>"""
import bpy, sys, os, math, json
from mathutils import Vector as V
import addon_utils; addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
OUT = os.path.abspath(sys.argv[-1]); os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
info = HumanService._create_default_human_info_dict()
info["phenotype"].update({"gender": 0.0, "weight": 0.45, "proportions": 0.6})
st = HumanService.get_default_deserialization_settings(); st["subdiv_levels"] = 1
HumanService.deserialize_from_dict(info, st)
mh = next(o for o in bpy.data.objects if o.type == "MESH" and o.name == "Human")
m = bpy.data.materials.new("몸"); m.use_nodes = True
m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.72, 0.72, 0.72, 1)
m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
mh.data.materials.clear(); mh.data.materials.append(m)
dg = bpy.context.evaluated_depsgraph_get(); me = mh.evaluated_get(dg).to_mesh()
zs = [(mh.matrix_world @ v.co).z for v in me.vertices]; z0, z1 = min(zs), max(zs)
scn = bpy.context.scene; scn.render.engine = "CYCLES"; scn.cycles.samples = 32
W, H = 1024, 1536; scn.render.resolution_x, scn.render.resolution_y = W, H
scn.view_settings.view_transform = "Standard"; scn.render.film_transparent = False
w = bpy.data.worlds.new("w"); scn.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); scn.collection.objects.link(cam); scn.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = (z1 - z0) * 1.08 * W / H if W > H else (z1 - z0) * 1.08
cz = (z0 + z1) / 2
info_out = {"ortho_scale": cam.data.ortho_scale, "center_z": cz, "size": [W, H], "phenotype": info["phenotype"]}
for name, loc, rot in [("앞", (0, -6, cz), (math.pi / 2, 0, 0)), ("뒤", (0, 6, cz), (math.pi / 2, 0, math.pi))]:
    cam.location = loc; cam.rotation_euler = rot
    scn.render.filepath = os.path.join(OUT, f"기본자세_{name}.png"); bpy.ops.render.render(write_still=True)
json.dump(info_out, open(os.path.join(OUT, "틀정보.json"), "w"), ensure_ascii=False, indent=1)
