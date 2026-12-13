# -*- coding: utf-8 -*-
"""사진 3D(TripoSR 스캔)의 옷 → MakeHuman(MPFB) 옷(.mhclo) 만들기 (실험, 2026-12-13)

방법: 스캔 모양을 그대로 쓰면 팔 각도·두께가 MPFB 몸과 안 맞아서,
  ① MPFB 기본 몸 겉면에서 재킷·바지 자리만 떼어 내 바깥으로 부풀려 옷 모양을 만들고
  ② 스캔을 몸에 맞춰 놓고(키·가운데·팔 각도) 스캔 겉면 색을 옷에 구워 옮긴 뒤
  ③ MPFB 옷 만들기 기능으로 .mhclo + .obj + .mhmat 로 저장한다.

실행:
  BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/스캔옷_만들기.py \
      <스캔 mesh.obj> <스캔 texture.png> <결과 폴더> [--이름 재킷,바지]
옷 높이(비율)는 아래 OUTFIT 표에서 고친다 (키 1 = 발바닥~정수리).
"""
import bpy, bmesh, sys, os, math, uuid, json
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
import addon_utils
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.clothesservice import ClothesService
from bl_ext.user_default.mpfb.services.locationservice import LocationService
from bl_ext.user_default.mpfb.entities.meshcrossref import MeshCrossRef

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
SCAN, TEX, OUT = args[0], args[1], os.path.abspath(args[2])
os.makedirs(OUT, exist_ok=True)

# 옷마다: 어느 뼈 자리인지, 높이 범위(키 비율), 얼마나 부풀릴지(m)
JACKET_BONES = ("spine01", "spine02", "spine03", "spine04", "breast", "clavicle", "shoulder01",
                "upperarm", "lowerarm", "neck01")
PANTS_BONES = ("spine05", "pelvis", "upperleg", "lowerleg", "foot")
OUTFIT = {
    "재킷": dict(bones=JACKET_BONES, zmin=0.575, zmax=0.835, puff=0.020, cuff=0.010, name="scan_jacket"),
    "바지": dict(bones=PANTS_BONES, zmin=0.050, zmax=0.590, puff=0.016, cuff=0.008, name="scan_pants"),
}

def log(*a): print("[스캔옷]", *a, flush=True)

# ---------- 1. MPFB 몸 ----------
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
info = HumanService._create_default_human_info_dict()
info["phenotype"].update({"gender": 0.0, "weight": 0.45, "proportions": 0.6})
st = HumanService.get_default_deserialization_settings(); st["subdiv_levels"] = 0
HumanService.deserialize_from_dict(info, st)
mh = next(o for o in bpy.data.objects if o.type == "MESH" and o.name == "Human")
rig = HumanService.add_builtin_rig(mh, "default")
bones = {b.name: (rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local) for b in rig.data.bones}
mw = mh.matrix_world
gname = {g.index: g.name for g in mh.vertex_groups}
body_gi = mh.vertex_groups["body"].index
bonegroups = {g.name for g in mh.vertex_groups if g.name in bones}
# 체형(모양 키)이 들어간 실제 몸 좌표 (v.co 는 체형 전 기본 틀이라 팔 각도가 다름)
_mods = [(m, m.show_viewport) for m in mh.modifiers]
for m, _ in _mods: m.show_viewport = False
SHAPED = bpy.data.meshes.new_from_object(mh.evaluated_get(bpy.context.evaluated_depsgraph_get()))
for m, sv_ in _mods: m.show_viewport = sv_
assert len(SHAPED.vertices) == len(mh.data.vertices)
pos = [mw @ v.co for v in SHAPED.vertices]
inbody = [any(g.group == body_gi for g in v.groups) for v in mh.data.vertices]
zb = [p.z for p, ib in zip(pos, inbody) if ib]
Z0, Z1 = min(zb), max(zb); H = Z1 - Z0
log("몸 키", round(H, 3))

def dominant(v):
    best, bw = None, 0
    for g in v.groups:
        n = gname[g.group]
        if n in bonegroups and g.weight > bw: best, bw = n, g.weight
    return best

dom = [dominant(v) for v in mh.data.vertices]
nbr = [[] for _ in mh.data.vertices]
for e in mh.data.edges:
    a_, b_ = e.vertices; nbr[a_].append(b_); nbr[b_].append(a_)

# ---------- 2. 스캔을 몸에 맞춤 ----------
bpy.ops.wm.obj_import(filepath=SCAN, forward_axis="Y", up_axis="Z")
sc = bpy.context.selected_objects[0]; sc.name = "스캔"
sc.rotation_euler.z = math.radians(-90); bpy.context.view_layer.update()
bpy.ops.object.select_all(action="DESELECT"); sc.select_set(True); bpy.context.view_layer.objects.active = sc
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
sv = sc.data.vertices
zs = [v.co.z for v in sv]; s = H / (max(zs) - min(zs)); zmin_s = min(zs)
for v in sv: v.co = (v.co - V((0, 0, zmin_s))) * s + V((0, 0, Z0))
def slice_center(points, za, zb_):
    sl = [p for p in points if za < p.z < zb_]
    return V((sum(p.x for p in sl) / len(sl), sum(p.y for p in sl) / len(sl), 0))
za, zb2 = Z0 + 0.62 * H, Z0 + 0.72 * H   # 가슴 아래~배 (팔 없는 높이)
cb = slice_center([p for p, ib in zip(pos, inbody) if ib and abs(p.x) < 0.16], za, zb2)
cs = slice_center([v.co for v in sv if abs(v.co.x) < 0.16], za, zb2)
for v in sv: v.co += V((cb.x - cs.x, cb.y - cs.y, 0))

# 팔 각도: 스캔 팔을 어깨 둘레로 돌려 몸 팔(A자)에 맞춤
for side, suf in ((1, ".L"), (-1, ".R")):
    S = bones["upperarm01" + suf][0]
    W = bones["wrist" + suf][0]
    arm = [v for v in sv if side * v.co.x > 0.175 and v.co.z < S.z + 0.03 and v.co.z > Z0 + 0.38 * H]
    if not arm: continue
    low = min(arm, key=lambda v: v.co.z).co
    hand = [v.co for v in arm if v.co.z < low.z + 0.06]
    Hs = V((sum(p.x for p in hand) / len(hand), 0, sum(p.z for p in hand) / len(hand)))
    a_s = math.atan2(Hs.z - S.z, Hs.x - S.x); a_b = math.atan2(W.z - S.z, W.x - S.x)
    ang = a_b - a_s
    log(f"팔{suf} 스캔각 {math.degrees(a_s):.1f} 몸각 {math.degrees(a_b):.1f} → {math.degrees(ang):.1f}도 돌림")
    R = Matrix.Rotation(-ang, 3, "Y")  # x→z 방향 각도를 Y축 둘레로
    for v in arm:
        d = (v.co - S).length
        t = min(1, max(0, (d - 0.03) / 0.10)); t = t * t * (3 - 2 * t)
        r = Matrix.Rotation(-ang * t, 3, "Y")
        v.co = S + r @ (v.co - S)
    # 손 끝을 몸 손목 길이에 맞추기(늘이기)
    L_b = (W - S).length; L_s = (Hs - V((S.x, 0, S.z))).length
    k = L_b / max(L_s, 1e-3)
    for v in arm:
        d = v.co - S; t = min(1, max(0, (d.length - 0.03) / 0.10))
        v.co = S + d * (1 + (k - 1) * t)
sc.data.update()
# 스캔 재질(구울 때 색을 읽음)
m = bpy.data.materials.new("스캔색"); m.use_nodes = True
nt = m.node_tree; img = bpy.data.images.load(os.path.abspath(TEX))
tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = img
nt.links.new(tn.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
sc.data.materials.clear(); sc.data.materials.append(m)

# ---------- 3. 옷 모양 + 색 굽기 + mhclo ----------
cache_dir = LocationService.get_user_cache("basemesh_xref")
if not os.path.exists(cache_dir):
    os.makedirs(cache_dir, exist_ok=True)
    MeshCrossRef(mh, after_modifiers=False, build_faces_by_group_reference=True, cache_dir=cache_dir, write_cache=True, read_cache=False)
    log("몸 짝맞춤 캐시 만듦")

scn = bpy.context.scene
scn.render.engine = "CYCLES"; scn.cycles.device = "CPU"; scn.cycles.samples = 4
results = {}
for kor, cfg in OUTFIT.items():
    zlo, zhi = Z0 + cfg["zmin"] * H, Z0 + cfg["zmax"] * H
    keep = set()
    for i, (p, d, ib) in enumerate(zip(pos, dom, inbody)):
        if ib and d and d.startswith(cfg["bones"]) and zlo <= p.z <= zhi:
            # 소매는 손목 3cm 앞에서 끝냄
            if d.startswith("lowerarm02") and (p - bones["wrist" + d[-2:]][0]).length < 0.035: continue
            keep.add(i)
    bm = bmesh.new(); bm.from_mesh(mh.data)
    for v, p_ in zip(bm.verts, SHAPED.vertices): v.co = p_.co; bm.verts.ensure_lookup_table()
    for f in list(bm.faces):
        if not all(v.index in keep for v in f.verts): bm.faces.remove(f)
    for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
    for e in [e for e in bm.edges if not e.link_faces]: bm.edges.remove(e)
    # 작은 조각(떨어진 섬) 버리기: 가장 큰 덩어리들만
    bm.verts.ensure_lookup_table()
    seen, islands = set(), []
    for v in bm.verts:
        if v in seen: continue
        st_, isl = [v], []
        seen.add(v)
        while st_:
            x = st_.pop(); isl.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y not in seen: seen.add(y); st_.append(y)
        islands.append(isl)
    islands.sort(key=len, reverse=True)
    big = len(islands[0])
    for isl in islands:
        if len(isl) < big * 0.05: bmesh.ops.delete(bm, geom=isl, context="VERTS")
    bm.transform(mw)
    dl = bm.verts.layers.deform.active
    if dl: bm.verts.layers.deform.remove(dl)
    for lay in list(bm.loops.layers.uv): bm.loops.layers.uv.remove(lay)
    bm.normal_update()
    # 부풀리기: 끝(소매·밑단) 가까이는 덜
    bnd = {v for v in bm.verts if v.is_boundary}
    dist = {v: 0 if v in bnd else 99 for v in bm.verts}
    frontier = list(bnd)
    for step in range(1, 6):
        nxt = []
        for v in frontier:
            for e in v.link_edges:
                y = e.other_vert(v)
                if dist[y] > step: dist[y] = step; nxt.append(y)
        frontier = nxt
    nrm = {v: v.normal.copy() for v in bm.verts}
    for v in bm.verts:
        t = min(dist[v], 4) / 4
        v.co += nrm[v] * (cfg["cuff"] + (cfg["puff"] - cfg["cuff"]) * t)
    for _ in range(3):  # 겨드랑이·가랑이 엉킴 줄이기
        bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if v not in bnd], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    me = bpy.data.meshes.new(cfg["name"]); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(cfg["name"], me); scn.collection.objects.link(ob)
    if len({len(p.vertices) for p in me.polygons}) > 1:
        bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.object.mode_set(mode="OBJECT")
    ob.scale = mh.scale
    vg = ob.vertex_groups.new(name="body"); vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    log(kor, "점", len(me.vertices), "면", len(me.polygons))
    # UV 펴기
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.01)
    bpy.ops.object.mode_set(mode="OBJECT")
    # 색 굽기 (스캔 → 옷)
    tex_name = cfg["name"] + "_diffuse.png"
    bimg = bpy.data.images.new(tex_name, 1024, 1024)
    gm = bpy.data.materials.new(cfg["name"]); gm.use_nodes = True
    gtn = gm.node_tree.nodes.new("ShaderNodeTexImage"); gtn.image = bimg
    gm.node_tree.links.new(gtn.outputs[0], gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    gm.node_tree.nodes.active = gtn
    ob.data.materials.append(gm)
    bpy.ops.object.select_all(action="DESELECT"); sc.select_set(True); ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    scn.render.bake.use_selected_to_active = True
    scn.render.bake.cage_extrusion = 0.06; scn.render.bake.max_ray_distance = 0.14
    scn.render.bake.margin = 8
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"})
    bimg.filepath_raw = os.path.join(OUT, tex_name); bimg.file_format = "PNG"; bimg.save()
    # mhclo
    rep = ClothesService.mesh_is_valid_as_clothes(ob, mh)
    if not rep["all_checks_ok"]:
        log("옷 검사 실패", rep); continue
    props = {"name": cfg["name"], "description": f"{kor} made from TripoSR scan (experiment)",
             "author": "youtubeshot", "license": "CC0", "uuid": str(uuid.uuid4())}
    mhclo = ClothesService.create_mhclo_from_clothes_matching(mh, ob, properties_dict=props)
    mhclo.material = cfg["name"] + ".mhmat"
    # 옷 밑 몸 숨기기(살이 옷을 뚫고 나오지 않게): 옷 자리에서 가장자리 두 줄을 뺀 안쪽
    inner = set(keep)
    for _ in range(2):
        inner = {i for i in inner if all(j in inner for j in nbr[i])}
    mhclo.delverts = sorted(inner); mhclo.delete = True; mhclo.delete_group = "Delete_" + cfg["name"]
    log(kor, "숨길 몸 점", len(inner))
    path = os.path.join(OUT, cfg["name"], cfg["name"] + ".mhclo")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    mhclo.write_mhclo(path, also_export_mhmat=False, also_export_obj=True,
                      reference_scale=ClothesService.get_reference_scale(mh))
    txt = open(path, encoding="utf8").read().replace("\nverts 0\n", f"\nmaterial {cfg['name']}.mhmat\n\nverts 0\n", 1)
    open(path, "w", encoding="utf8").write(txt)
    os.replace(os.path.join(OUT, tex_name), os.path.join(os.path.dirname(path), tex_name))
    with open(os.path.join(os.path.dirname(path), cfg["name"] + ".mhmat"), "w", encoding="utf8") as f:
        f.write(f"# Material definition for {cfg['name']}\n\nname {cfg['name']}\n"
                "ambientColor 1.0 1.0 1.0\ndiffuseColor 1.0 1.0 1.0\nspecularColor 0.1 0.1 0.1\n"
                "shininess 0.1\nopacity 1.0\ntranslucency 0.0\n\nbackfaceCull False\n"
                f"\ndiffuseTexture {tex_name}\n")
    results[kor] = path
    log(kor, "저장", path)
json.dump(results, open(os.path.join(OUT, "결과.json"), "w"), ensure_ascii=False, indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "맞춤확인.blend"))
