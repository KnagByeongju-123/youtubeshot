# -*- coding: utf-8 -*-
"""꽃신 + 버선 → MakeHuman(MPFB) 신발 옷(.mhclo) (사용자 2026-12-13 '꽃신도 만들어서 신겨줘')
발 겉면을 떠서 신발 몸체를 만들고, 무늬는 직접 그림: 아이보리 비단 + 분홍 꽃 수(초록 잎) + 분홍 테두리 + 나무색 밑창·굽,
신 입구 위(발목까지)는 흰 버선.
실행: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/꽃신_만들기.py <결과폴더> [--이름 hanbok_kkotsin] [--키 1.65] [--바탕 r,g,b] [--테두리 r,g,b]
"""
import bpy, bmesh, sys, os, math, uuid, json
import numpy as np
from mathutils import Vector as V
from PIL import Image, ImageDraw, ImageFilter
import addon_utils
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.clothesservice import ClothesService
from bl_ext.user_default.mpfb.services.locationservice import LocationService
from bl_ext.user_default.mpfb.entities.meshcrossref import MeshCrossRef

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
OUT = os.path.abspath(a[0]); NAME = opt("--이름", "hanbok_kkotsin"); TARGET = float(opt("--키", 1.65))
os.makedirs(os.path.join(OUT, NAME), exist_ok=True)
def log(*x): print("[꽃신]", *x, flush=True)

SOCK_TOP = 0.135      # 버선 위 끝(발바닥에서 m)
SOLE = 0.014          # 밑창 높이
HEEL = 0.022          # 뒤꿈치 굽 높이
def line_h(th):       # 신 입구 높이: 뒤 0.055, 옆 0.045, 앞(발등) 0.038
    f = (1 + math.cos(th)) / 2       # 앞=1, 뒤=0
    return 0.055 - 0.017 * f ** 1.5

# ---------- 몸 ----------
def make_human(h):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    info = HumanService._create_default_human_info_dict()
    info["phenotype"].update({"gender": 0.0, "weight": 0.45, "proportions": 0.6, "height": h})
    st = HumanService.get_default_deserialization_settings(); st["subdiv_levels"] = 0
    HumanService.deserialize_from_dict(info, st)
    mh = next(o for o in bpy.data.objects if o.type == "MESH" and o.name == "Human")
    mods = [(m, m.show_viewport) for m in mh.modifiers]
    for m, _ in mods: m.show_viewport = False
    sh = bpy.data.meshes.new_from_object(mh.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    for m, s_ in mods: m.show_viewport = s_
    gi = mh.vertex_groups["body"].index
    zs = [sh.vertices[v.index].co.z for v in mh.data.vertices if any(g.group == gi for g in v.groups)]
    return mh, sh, max(zs) - min(zs), min(zs)
h, slope = 0.5, 0.65
mh, SH, H, Z0 = make_human(h)
for _ in range(4):
    if abs(H - TARGET) < 0.003: break
    h2 = min(1, max(0, h + (TARGET - H) / slope)); mh, SH, H2, Z0 = make_human(h2)
    if abs(h2 - h) > 1e-4: slope = max(0.2, (H2 - H) / (h2 - h))
    h, H = h2, H2
log(f"몸 키 {H:.3f}")
rig = HumanService.add_builtin_rig(mh, "default")
bones = {b.name for b in rig.data.bones}
gname = {g.index: g.name for g in mh.vertex_groups}; body_gi = mh.vertex_groups["body"].index
mw = mh.matrix_world
pos = [mw @ v.co for v in SH.vertices]
def dominant(v):
    best, bw = None, 0
    for g in v.groups:
        n = gname[g.group]
        if n in bones and g.weight > bw: best, bw = n, g.weight
    return best
keep = set()
for i, v in enumerate(mh.data.vertices):
    if not any(g.group == body_gi for g in v.groups): continue
    d = dominant(v)
    if d and d.startswith(("foot", "toe", "lowerleg02")) and pos[i].z - Z0 < SOCK_TOP: keep.add(i)
nbr = [[] for _ in mh.data.vertices]
for e in mh.data.edges:
    x, y = e.vertices; nbr[x].append(y); nbr[y].append(x)

# ---------- 신발 그물 ----------
# 발마다 가운데(발바닥 높이 단면)
feet = {}
for side in (1, -1):
    ps = [pos[i] for i in keep if pos[i].x * side > 0 and pos[i].z - Z0 < 0.03]
    feet[side] = V((sum(p.x for p in ps) / len(ps), sum(p.y for p in ps) / len(ps), 0))
def theta(p):
    c = feet[1 if p.x > 0 else -1]
    return math.atan2((p.x - c.x) * (1 if p.x > 0 else -1), -(p.y - c.y))   # 0 = 발끝, +90 = 바깥쪽 옆
def body_part(sel, off):
    """몸 겉면 중 sel(점 번호) 면만 떠서 off 만큼 띄운 bmesh"""
    bm_ = bmesh.new(); bm_.from_mesh(mh.data)
    for v, s_ in zip(bm_.verts, SH.vertices): v.co = mw @ s_.co
    dl = bm_.verts.layers.deform.active
    if dl: bm_.verts.layers.deform.remove(dl)
    for lay in list(bm_.loops.layers.uv): bm_.loops.layers.uv.remove(lay)
    for f in list(bm_.faces):
        if not all(v.index in sel for v in f.verts): bm_.faces.remove(f)
    for v in [v for v in bm_.verts if not v.link_faces]: bm_.verts.remove(v)
    for e in [e for e in bm_.edges if not e.link_faces]: bm_.edges.remove(e)
    bm_.normal_update()
    for v in bm_.verts: v.co += v.normal * off
    return bm_
# ① 버선: 신 입구보다 1.2cm 아래부터 발목까지 (신 속으로 겹쳐 들어감)
sock_sel = {i for i in keep if pos[i].z - Z0 > line_h(theta(pos[i])) - 0.012}
bm_s = body_part(sock_sel, 0.0018)
# ② 신: 발을 감싸는 볼록 껍질(발가락 사이가 드러나지 않는 매끈한 신 모양), 위쪽 뚜껑은 지워 입구를 냄
bm = bmesh.new()
for side in (1, -1):
    hb = bmesh.new()
    for i in keep:
        p = pos[i]
        if p.x * side > 0 and p.z - Z0 < line_h(theta(p)) + 0.002: hb.verts.new(p)
    r = bmesh.ops.convex_hull(hb, input=hb.verts[:])
    bmesh.ops.delete(hb, geom=list({g for g in r["geom_interior"] + r["geom_unused"] if isinstance(g, bmesh.types.BMVert)}), context="VERTS")
    hb.normal_update()
    top = [f for f in hb.faces if f.normal.z > 0.35 and all(v.co.z - Z0 > line_h(theta(v.co)) - 0.006 for v in f.verts)]
    bmesh.ops.delete(hb, geom=top, context="FACES")
    for _ in range(2):   # 긴 변 나누기(몸을 따라 굽을 수 있게)
        long_ = [e for e in hb.edges if e.calc_length() > 0.012]
        if long_: bmesh.ops.subdivide_edges(hb, edges=long_, cuts=1, use_grid_fill=False)
        bmesh.ops.triangulate(hb, faces=hb.faces[:])
    hb.normal_update()
    nrm = {v: v.normal.copy() for v in hb.verts}
    for v in hb.verts:
        v.co += nrm[v] * 0.003
        if v.co.z - Z0 < 0.006:   # 밑창 두께(뒤꿈치는 굽)
            back = max(0.0, -math.cos(theta(v.co))); v.co.z -= 0.003 + 0.005 * back
    m_ = bpy.data.meshes.new("hull"); hb.to_mesh(m_); hb.free(); bm.from_mesh(m_)
m_ = bpy.data.meshes.new("sock"); bm_s.to_mesh(m_); bm_s.free(); bm.from_mesh(m_)
bm.normal_update()
uvl = bm.loops.layers.uv.new("UVMap")
TW, TH = 2048, 1024
for f in bm.faces:
    bottom = f.normal.z < -0.6
    us = []
    for lp in f.loops:
        p = lp.vert.co; th = theta(p)
        if bottom:   # 밑창 바닥: 오른쪽 아래 칸 나무색
            uv = (0.93 + 0.05 * (math.sin(th) + 1) / 2, 0.02 + 0.03 * (math.cos(th) + 1) / 2)
        else:
            uv = ((th + math.pi) / (2 * math.pi) * 0.9, max(0.0, min(1.0, (p.z - Z0 + 0.01) / (SOCK_TOP + 0.02))))
        us.append(uv)
    if not bottom:   # 뒤꿈치 이음매(각도 ±180)를 넘는 면은 한쪽으로
        if max(u for u, _ in us) - min(u for u, _ in us) > 0.45:
            us = [(u + 0.9 if u < 0.45 else u, v_) for u, v_ in us]
            us = [(u - 0.9 if u > 0.9 else u, v_) for u, v_ in us] if all(u > 0.45 for u, _ in us) else us
    for lp, uv in zip(f.loops, us): lp[uvl].uv = uv
me = bpy.data.meshes.new(NAME); bm.to_mesh(me); bm.free()
ob = bpy.data.objects.new(NAME, me); bpy.context.scene.collection.objects.link(ob)
if len({len(p.vertices) for p in me.polygons}) > 1:
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.object.mode_set(mode="OBJECT")
ob.scale = mh.scale
vg = ob.vertex_groups.new(name="body"); vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
log("점", len(me.vertices))

# ---------- 무늬 그림 ----------
img = Image.new("RGB", (TW, TH), (246, 246, 244)); dr = ImageDraw.Draw(img)
def zrow(z): return TH - 1 - int((z + 0.01) / (SOCK_TOP + 0.02) * (TH - 1))
def ucol(th): return int((th + math.pi) / (2 * math.pi) * 0.9 * TW)
IVORY, PINK, DPINK, LEAF, WOOD, DWOOD = (238, 232, 220), (232, 150, 160), (205, 105, 125), (120, 150, 110), (176, 128, 84), (140, 96, 60)
_rgb = lambda t: tuple(int(x) for x in t.split(","))
TRIM = DPINK
if opt("--바탕", None): IVORY = _rgb(opt("--바탕", None))      # 예 --바탕 170,25,35 (붉은 꽃신)
if opt("--테두리", None): TRIM = _rgb(opt("--테두리", None))  # 예 --테두리 40,45,110
cols = int(0.9 * TW)
for x in range(cols + 1):
    th = x / (0.9 * TW) * 2 * math.pi - math.pi
    back = max(0.0, -math.cos(th))
    top = zrow(line_h(th)); sole = zrow(SOLE + (HEEL - SOLE) * back ** 2)
    dr.line([(x, top), (x, sole)], fill=IVORY)
    dr.line([(x, sole), (x, TH)], fill=WOOD)
    dr.line([(x, top - 5), (x, top + 5)], fill=TRIM)          # 신 입구 분홍 테두리
    dr.line([(x, sole - 3), (x, sole)], fill=DWOOD)
# 비단 결
rng = np.random.default_rng(3)
arr = np.array(img).astype(np.float32)
arr += rng.normal(0, 2.5, arr.shape[:2])[..., None]
img = Image.fromarray(arr.clip(0, 255).astype(np.uint8)); dr = ImageDraw.Draw(img)
def flower(cx, cy, r):
    for k in range(3):   # 잎
        ang = math.radians(200 + k * 70)
        lx, ly = cx + math.cos(ang) * r * 1.6, cy + math.sin(ang) * r * 0.9
        dr.ellipse([lx - r * 0.8, ly - r * 0.35, lx + r * 0.8, ly + r * 0.35], fill=LEAF)
    for k in range(5):   # 꽃잎
        ang = math.radians(k * 72 - 90)
        px, py = cx + math.cos(ang) * r * 0.55, cy + math.sin(ang) * r * 0.45
        dr.ellipse([px - r * 0.55, py - r * 0.45, px + r * 0.55, py + r * 0.45], fill=PINK, outline=DPINK, width=2)
    dr.ellipse([cx - r * 0.25, cy - r * 0.22, cx + r * 0.25, cy + r * 0.22], fill=(245, 215, 150))
for thd in (-100, 100):          # 양옆 큰 꽃
    flower(ucol(math.radians(thd)), zrow(0.031), 46)
for thd in (-140, 140):          # 뒤쪽 작은 꽃
    flower(ucol(math.radians(thd)), zrow(0.034), 26)
flower(ucol(0), zrow(0.024), 30)  # 발끝
dr.rectangle([int(0.93 * TW), int(0.95 * TH), TW, TH], fill=WOOD)   # 밑창 바닥 칸
img = img.filter(ImageFilter.GaussianBlur(0.8))
TEX = NAME + "_diffuse.png"; img.save(os.path.join(OUT, NAME, TEX))

# ---------- mhclo ----------
cache_dir = LocationService.get_user_cache("basemesh_xref")
if not os.path.exists(cache_dir):
    os.makedirs(cache_dir, exist_ok=True)
    MeshCrossRef(mh, after_modifiers=False, build_faces_by_group_reference=True, cache_dir=cache_dir, write_cache=True, read_cache=False)
rep = ClothesService.mesh_is_valid_as_clothes(ob, mh)
assert rep["all_checks_ok"], rep
mc = ClothesService.create_mhclo_from_clothes_matching(mh, ob, properties_dict={
    "name": NAME, "description": "kkotsin flower shoes + beoseon socks (procedural)", "author": "youtubeshot",
    "license": "CC0", "uuid": str(uuid.uuid4())})
inner = set(keep)
for _ in range(2): inner = {i for i in inner if all(j in inner for j in nbr[i])}
mc.delverts = sorted(inner); mc.delete = True; mc.delete_group = "Delete_" + NAME
path = os.path.join(OUT, NAME, NAME + ".mhclo")
mc.write_mhclo(path, also_export_mhmat=False, also_export_obj=True, reference_scale=ClothesService.get_reference_scale(mh))
txt = open(path, encoding="utf8").read().replace("\nverts 0\n", f"\nmaterial {NAME}.mhmat\n\nverts 0\n", 1)
open(path, "w", encoding="utf8").write(txt)
with open(os.path.join(OUT, NAME, NAME + ".mhmat"), "w", encoding="utf8") as f:
    f.write(f"# Material definition for {NAME}\n\nname {NAME}\nambientColor 1.0 1.0 1.0\ndiffuseColor 1.0 1.0 1.0\n"
            "specularColor 0.15 0.15 0.15\nshininess 0.2\nopacity 1.0\ntranslucency 0.0\n\nbackfaceCull False\n"
            f"\ndiffuseTexture {TEX}\n")
log("저장", path)
