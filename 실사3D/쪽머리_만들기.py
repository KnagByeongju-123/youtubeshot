# -*- coding: utf-8 -*-
"""쪽머리 + 비녀 만들기 (사용자 2026-12-13 '쪽머리랑 비녀 만들어서 12번에 입혀줘', 참고 그림 실사3D/옷그림/쪽머리/시트원본.png)
   바탕 = MakeHuman 머리 rehmanpolanski_hair_bun_brown(뒤로 넘긴 쪽 찐 머리, AGPL3 — 작가 Rehman Polanski).
   ① 쪽(뒤통수 위쪽에 따로 붙은 뭉치)을 통째로 목덜미 쪽으로 내리고 키움(그림처럼 턱 높이쯤, 머리 너비의 약 2/3)
      → 목·뒤통수를 뚫지 않을 때까지 뒤로 물림. 머리 그림은 까맣게(빨간 머리끈 없앰)
   ② 비녀: 은 막대가 쪽을 가로로 꿰뚫고, 오른쪽(모델 기준) 끝에 꽃 장식 머리 + 산호·비취 구슬 — 옷(clothes)으로 따로 켜고 끔
   결과: <결과>/jjokmeori_hair/(머리) · <결과>/binyeo/(옷)  → MPFB data/hair · data/clothes 에 복사해서 씀
   실행: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/쪽머리_만들기.py -- <결과 폴더> [--내림 0.03] [--키움 1.05]"""
import bpy, bmesh, sys, os, math, uuid, shutil, hashlib, io
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from PIL import Image
import addon_utils
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.clothesservice import ClothesService
from bl_ext.user_default.mpfb.services.locationservice import LocationService
from bl_ext.user_default.mpfb.entities.meshcrossref import MeshCrossRef

a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
OUT = os.path.abspath(a[0]); os.makedirs(OUT, exist_ok=True)
DROP, GROW = float(opt("--내림", "0.03")), float(opt("--키움", "1.05"))
DATA = os.path.join(os.environ["BLENDER_USER_RESOURCES"], "extensions/.user/user_default/mpfb/data")
SRC = os.path.join(DATA, "hair/rehmanpolanski_hair_bun_brown")
def log(*x): print("[쪽머리]", *x, flush=True)

for o in list(bpy.data.objects): bpy.data.objects.remove(o)
info = HumanService._create_default_human_info_dict(); info["phenotype"].update({"gender": 0.0, "weight": 0.45, "proportions": 0.6, "height": 0.5})
st = HumanService.get_default_deserialization_settings(); st["subdiv_levels"] = 0
HumanService.deserialize_from_dict(info, st)
mh = next(o for o in bpy.data.objects if o.type == "MESH" and o.name == "Human")
cache_dir = LocationService.get_user_cache("basemesh_xref")
if not os.path.exists(cache_dir):
    os.makedirs(cache_dir, exist_ok=True)
    MeshCrossRef(mh, after_modifiers=False, build_faces_by_group_reference=True, cache_dir=cache_dir, write_cache=True, read_cache=False)
HumanService.add_mhclo_asset(os.path.join(SRC, "rehmanpolanski_hair_bun_brown.mhclo"), mh, asset_type="Hair", subdiv_levels=0)
src_hair = next(o for o in bpy.data.objects if o.type == "MESH" and "hair" in o.name.lower())
dg = bpy.context.evaluated_depsgraph_get()
bme = mh.evaluated_get(dg).to_mesh(); MW = mh.matrix_world
BODY = BVHTree.FromPolygons([MW @ v.co for v in bme.vertices], [tuple(p.vertices) for p in bme.polygons])
gi = mh.vertex_groups["body"].index
headz = max((MW @ v.co).z for v in mh.data.vertices if any(g.group == gi for g in v.groups))
mh.evaluated_get(dg).to_mesh_clear()

def to_clothes(ob, name, kind_dir, tex_img, mhmat_extra=""):
    """ob(세상 좌표 그물) → MakeHuman .mhclo/.obj/.mhmat/그림"""
    ob.scale = mh.scale
    vg = ob.vertex_groups.new(name="body"); vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
    rep = ClothesService.mesh_is_valid_as_clothes(ob, mh)
    if not rep["all_checks_ok"]: log(name, "검사 실패", rep); sys.exit(1)
    props = {"name": name, "description": f"{name} (youtubeshot)", "author": "youtubeshot", "license": "AGPL3" if "hair" in name else "CC0", "uuid": str(uuid.uuid4())}
    mc = ClothesService.create_mhclo_from_clothes_matching(mh, ob, properties_dict=props)
    d = os.path.join(OUT, name); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    path = os.path.join(d, name + ".mhclo")
    mc.write_mhclo(path, also_export_mhmat=False, also_export_obj=True, reference_scale=ClothesService.get_reference_scale(mh))
    buf = io.BytesIO(); tex_img.save(buf, "PNG"); tn = f"{name}_diffuse_{hashlib.md5(buf.getvalue()).hexdigest()[:6]}.png"
    open(os.path.join(d, tn), "wb").write(buf.getvalue())
    txt = open(path, encoding="utf8").read().replace("\nverts 0\n", f"\nmaterial {name}.mhmat\n\nverts 0\n", 1)
    open(path, "w", encoding="utf8").write(txt)
    with open(os.path.join(d, name + ".mhmat"), "w", encoding="utf8") as f:
        f.write(f"# Material definition for {name}\n\nname {name}\nambientColor 1.0 1.0 1.0\ndiffuseColor 1.0 1.0 1.0\n"
                f"specularColor 0.1 0.1 0.1\nshininess 0.2\nopacity 1.0\ntranslucency 0.0\n\nbackfaceCull False\n{mhmat_extra}\ndiffuseTexture {tn}\n")
    log(name, "저장", path, "점", len(ob.data.vertices))
    return path

# ---------- ① 쪽머리 ----------
me = bpy.data.meshes.new_from_object(src_hair.evaluated_get(dg)); me.transform(src_hair.matrix_world)
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
par = list(range(len(bm.verts)))
def root(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
for e in bm.edges: par[root(e.verts[0].index)] = root(e.verts[1].index)
comps = {}
for v in bm.verts: comps.setdefault(root(v.index), []).append(v)
big = sorted(comps.values(), key=len, reverse=True)
back = [c for c in comps.values() if min(v.co.y for v in c) > 0.035]                 # 뒤통수에서 떨어진 조각들
bun = [v for c in back if min(v.co.y for v in c) > 0.045 for v in c]                 # 쪽 뭉치(동그란 덩이)
base = [v for c in back if min(v.co.y for v in c) <= 0.045 for v in c]               # 쪽 받침 고리(뒤통수를 덮음) — 제자리에 두고 가운데 구멍만 메움
lo, hi = V([min(v.co[k] for v in bun) for k in range(3)]), V([max(v.co[k] for v in bun) for k in range(3)])
ctr = (lo + hi) / 2
log(f"쪽 점 {len(bun)}개, 가운데 {tuple(round(x, 3) for x in ctr)}, 너비 {hi.x - lo.x:.3f} 깊이 {hi.y - lo.y:.3f} 높이 {hi.z - lo.z:.3f}")
tgt = V((0, ctr.y, ctr.z - DROP))
DEEP = float(opt("--두께", "1.6"))   # 앞뒤로 부풀림 — 원래 쪽은 납작한 도넛이라 옆에서 알약처럼 보였음(그림은 둥근 쪽)
for v in bun: d_ = v.co - ctr; v.co = tgt + V((d_.x * GROW, d_.y * GROW * DEEP, d_.z * GROW * 0.95))
for v in base:   # 받침 고리는 뒤통수에 바짝(판처럼 튀어나왔음)
    loc, nrm, _, dist = BODY.find_nearest(v.co)
    if dist > 0.007: v.co = loc + (v.co - loc).normalized() * 0.007
def clash():
    n = 0
    for v in bun:
        loc, nrm, _, dist = BODY.find_nearest(v.co)
        if dist < 0.006 or (v.co - loc).dot(nrm) < 0: n += 1
    return n
moved, LIM = 0.0, 0.04 * len(bun)   # 쪽 윗부분이 뒤통수에 조금 묻히는 것(4%)은 괜찮음 — 하나도 안 닿게 하면 목 뒤에 떠 있었음
while clash() > LIM and moved < 0.08:
    for v in bun: v.co.y += 0.003
    moved += 0.003
while clash() <= LIM and moved > -0.08:   # 떠 있으면 앞(목·뒤통수)으로 붙임 — 그림처럼 목덜미에 붙은 쪽
    for v in bun: v.co.y -= 0.002
    moved -= 0.002
for v in bun: v.co.y += 0.002
moved += 0.002
log(f"쪽을 {DROP * 100:.0f}cm 내리고 {GROW}배, 앞뒤로 {moved * 100:+.1f}cm(목에 붙게)")
# 쪽 받침 고리의 가운데 구멍을 메움(쪽이 덮던 자리 — 흰 살이 둥글게 비쳤음). 새 면의 그림 자리는 구멍 둘레의 평균(까만 머리)
bunset, baseset = set(bun), set(base)
uvk = bm.loops.layers.uv.active
be = [e for e in bm.edges if e.is_boundary and set(e.verts) <= baseset]
pr = {}
def rt(x):
    while pr.get(x, x) != x: x = pr[x]
    return x
for e in be: pr[rt(e.verts[0])] = rt(e.verts[1])
loops_ = {}
for e in be: loops_.setdefault(rt(e.verts[0]), []).append(e)
inner = min(loops_.values(), key=lambda es: max((v.co - ctr).length for e in es for v in e.verts)) if loops_ else []   # 가운데에 가까운 둘레 = 안쪽 구멍
avg = {}
for e in inner:
    for v in e.verts: avg[v] = sum((l[uvk].uv for l in v.link_loops), V((0, 0))) / max(1, len(v.link_loops))
r_ = bmesh.ops.holes_fill(bm, edges=inner, sides=0) if inner else {"faces": []}
for f in r_["faces"]:
    for l in f.loops: l[uvk].uv = avg.get(l.vert, l[uvk].uv)
if len({len(f.verts) for f in bm.faces}) > 1: bmesh.ops.triangulate(bm, faces=bm.faces[:])   # 세모·네모 섞이면 옷 검사에서 떨어짐
log(f"쪽 받침 구멍 메움: 둘레 {len(inner)} 선 → 면 {len(r_['faces'])}개 (받침 둘레 {len(loops_)}개)")
bm.to_mesh(me); bm.free()
hair_ob = bpy.data.objects.new("jjokmeori_hair", me); bpy.context.scene.collection.objects.link(hair_ob)
img = Image.open(os.path.join(SRC, "Hair_bun_brown.png")).convert("RGBA"); arr = np.array(img).astype(np.float32)
lum = arr[..., :3] @ np.array([0.3, 0.55, 0.15])
dark = np.clip(lum * 0.32, 0, 255)   # 까만 머리(빨간 머리끈도 머리 색으로 — 가닥 만들 때 장식으로 남지 않게)
arr[..., 0], arr[..., 1], arr[..., 2] = dark * 1.05, dark * 0.95, dark * 0.9
hair_tex = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
p_hair = to_clothes(hair_ob, "jjokmeori_hair", "hair", hair_tex)

# ---------- ② 비녀: 용잠(용머리 비녀) 그림(옆·위)을 따라 돌려 깎고 그 그림을 입힘 (사용자 2026-12-13 '비녀는 이렇게', 실사3D/옷그림/비녀/시트원본.png) ----------
BD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "옷그림", "비녀")
PL, RK = float(opt("--비녀길이", "0.24")), float(opt("--비녀굵기", "0.75"))   # 길이(m), 굵기 배율(그림 그대로면 막대가 1cm 넘게 굵어 보임)
def prof(img):   # 열마다 위·아래 끝(배경과 다른 곳) — 아래쪽 글씨(SIDE VIEW)는 뺌
    a_ = np.array(img).astype(int); bg = np.median(a_[:5].reshape(-1, 3), 0); d_ = np.abs(a_ - bg).sum(-1) > 45
    d_[int(img.height * 0.92):] = False
    out = {}
    for x in range(img.width):
        ys = np.where(d_[:, x])[0]
        if len(ys) and ys.max() - ys.min() < img.height * 0.85: out[x] = (ys.min(), ys.max())
    return out
SIDE, TOP = Image.open(os.path.join(BD, "옆.png")).convert("RGB"), Image.open(os.path.join(BD, "위.png")).convert("RGB")
ps, pt = prof(SIDE), prof(TOP)
xs_ = sorted(set(ps) & set(pt)); x0, x1 = xs_[0] + 2, xs_[-1] - 2
mpp = PL / (x1 - x0)                                   # 그림 1픽셀 = m
ax_s = np.median([(ps[x][0] + ps[x][1]) / 2 for x in xs_ if x > x0 + (x1 - x0) * 0.5])   # 막대 가운데 줄(옆)
ax_t = np.median([(pt[x][0] + pt[x][1]) / 2 for x in xs_ if x > x0 + (x1 - x0) * 0.5])   # (위)
NR, NA = 140, 16
cols = np.linspace(x0, x1, NR)
def sm(arr, k=3): return np.convolve(np.pad(arr, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), mode="valid")
def get(pp, ax):
    lo = np.array([pp.get(int(round(c)), (ax, ax))[0] for c in cols], float); hi = np.array([pp.get(int(round(c)), (ax, ax))[1] for c in cols], float)
    return sm((lo + hi) / 2 - ax), sm((hi - lo) / 2)
cz, rz = get(ps, ax_s); cyy, ry = get(pt, ax_t)
rz[0] = rz[-1] = ry[0] = ry[-1] = 0.3                    # 양 끝을 닫음
AT = Image.new("RGB", (SIDE.width, SIDE.height + TOP.height)); AT.paste(SIDE, (0, 0)); AT.paste(TOP, (0, SIDE.height))
AWb, AHb = AT.size
bb = bmesh.new(); uvl = bb.loops.layers.uv.new("UVMap")
bc = tgt.copy(); bc.y += moved                           # 쪽 가운데(뒤로 물린 만큼)
side = -1                                                # 용머리는 모델의 오른쪽(-x) 끝
start = bc + V((side * PL * 0.55, 0, 0))                 # 머리 쪽 끝 — 쪽 가운데에서 길이의 55%
rings = []
for i_, c in enumerate(cols):
    X = start.x - side * (c - x0) * mpp                  # 머리 → 끝 방향으로 +x
    ring = []
    for k in range(NA):
        ph = 2 * math.pi * k / NA
        Yo = (cyy[i_] + ry[i_] * math.cos(ph)) * mpp * RK   # 앞뒤(뒤 = +y 가 그림의 위쪽 줄)
        Zo = -(cz[i_] + rz[i_] * math.sin(ph)) * mpp * RK   # 위아래(그림 아래 = -z)
        ring.append(bb.verts.new((X, bc.y + Yo, bc.z + Zo)))
    rings.append(ring)
for i_ in range(NR - 1):
    for k in range(NA):
        k2 = (k + 1) % NA
        f = bb.faces.new((rings[i_][k], rings[i_ + 1][k], rings[i_ + 1][k2], rings[i_][k2]))
for i_ in (0, NR - 1):   # 끝 마개
    f = bb.faces.new(rings[i_] if i_ == NR - 1 else rings[i_][::-1])
bmesh.ops.recalc_face_normals(bb, faces=bb.faces[:])
def _loc(co):
    c = x0 + abs(co.x - start.x) / mpp
    return c, (co.y - bc.y) / (mpp * RK), -(co.z - bc.z) / (mpp * RK), np.interp(c, cols, cz), np.interp(c, cols, rz), np.interp(c, cols, cyy), np.interp(c, cols, ry)
for f in bb.faces:
    c, dy, dz, czc, rzc, cyc, ryc = _loc(f.calc_center_median())
    use_side = abs(dy - cyc) / max(ryc, 1e-3) >= abs(dz - czc) / max(rzc, 1e-3)   # 면 단위로(점마다 고르면 한 면에 두 그림이 섞여 흰 톱니 줄)
    for l in f.loops:
        c, dy, dz, czc, rzc, cyc, ryc = _loc(l.vert.co)
        if use_side:   # 앞·뒤(뒤통수 쪽에서 보이는 면) → 옆 그림(용 옆모습), 위·아래 → 위 그림
            u_, v_ = c, ax_s + czc + max(-rzc * 0.92, min(rzc * 0.92, dz - czc))   # 테두리 바로 안쪽(배경 흰색을 집지 않게)
        else:
            u_, v_ = c, SIDE.height + ax_t + cyc + max(-ryc * 0.92, min(ryc * 0.92, dy - cyc))
        l[uvl].uv = (min(AWb - 1, max(0, u_)) / AWb, 1 - min(AHb - 1, max(0, v_)) / AHb)
bmesh.ops.triangulate(bb, faces=bb.faces[:])   # 세모·네모가 섞이면 MakeHuman 옷 검사에서 떨어짐
pin = bpy.data.meshes.new("binyeo"); bb.to_mesh(pin); bb.free()
pin_ob = bpy.data.objects.new("binyeo", pin); bpy.context.scene.collection.objects.link(pin_ob)
log(f"비녀: 길이 {PL * 100:.0f}cm, 막대 굵기 {2 * np.median(rz[NR // 2:]) * mpp * RK * 1000:.1f}mm, 용머리 굵기 {2 * rz[:NR // 4].max() * mpp * RK * 1000:.1f}mm")
p_pin = to_clothes(pin_ob, "binyeo", "clothes", AT)
log("끝", p_hair, p_pin)
