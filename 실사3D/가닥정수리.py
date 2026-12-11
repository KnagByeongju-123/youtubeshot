"""가닥 머리의 정수리 빈 곳(뿌리가 하나도 없는 곳)에 새 가닥을 심음 (사용자 2026-12-11 여자모델2번 '머리빈곳 잔머리추가' — 정수리 두피 덮개가 갈색 얼룩으로 보였음)
   가닥보충.py 는 뿌리가 있는 곳의 숱만 재서 뿌리가 아예 없는 정수리는 못 찾음 → 이 도구:
   ① GLB 의 몸·두피 덮개 겉면을 위에서 쏘아 정수리 자리를 잼 ② 5mm 안에 뿌리가 없는 자리를 고름(빈 곳)
   ③ 빈 곳마다 가장 가까운 기존 뿌리의 가닥을 베껴, 처음 부분은 새 뿌리에서 출발해 겉면을 따라(1.5mm 위) 그 가닥 흐름으로 이어지게 섞음
   blend 의 LongHair(있으면) 와 .가닥머리.npz 를 함께 고침.
   사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/가닥정수리.py -- <인물.glb> <원본.blend> <원본.가닥머리.npz> <결과.blend> <결과.npz> [--간격 0.0028] [--빈거리 0.005] [--높이 0.075]"""
import bpy, sys, os, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; glb, src, npz_in, dst, npz_out = a[:5]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
z = np.load(npz_in); P = z["pts"].astype(np.float64); n, NP, _ = P.shape; r = P[:, 0]; rng = np.random.default_rng(5)
# ① 실제 머리 겉면: GLB 를 열어 몸·두피 덮개(머리밑) 면을 머리뼈 기준 좌표로 → 위에서 아래로 쏘아 닿는 곳 = 정수리 겉(덮개 위)
#   (뿌리로 구를 맞추면 정수리가 1.2cm 낮게 나와 새 가닥이 머리 속에 묻혔음)
import importlib.util as _iu; _s = _iu.spec_from_file_location("m", os.path.join(os.path.dirname(os.path.abspath(__file__)), "GLB_MPFB이름.py")); _m = _iu.module_from_spec(_s); _s.loader.exec_module(_m); _m.열기(glb)
from mathutils import Vector
from mathutils.bvhtree import BVHTree
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); hw0 = arm.matrix_world @ arm.pose.bones["head"].head
dg = bpy.context.evaluated_depsgraph_get(); VV, FF = [], []
for o in bpy.data.objects:
    if o.type != "MESH" or not (o.name.startswith("머리밑") or o.name.endswith(".body") or "scalp" in o.name.lower()): continue
    me = o.evaluated_get(dg).to_mesh(); b0 = len(VV)
    VV += [tuple(o.matrix_world @ v.co - hw0) for v in me.vertices]; FF += [tuple(b0 + i for i in p_.vertices) for p_ in me.polygons]
bvh = BVHTree.FromPolygons(VV, FF)
def surf_hit(x, y):
    h = bvh.ray_cast(Vector((x, y, 0.4)), Vector((0, 0, -1)))
    return None if h[0] is None else np.array(h[0])
def push_out(p_, lift):
    loc, nrm, _, d = bvh.find_nearest(Vector(p_))
    if loc is None: return p_
    v = Vector(p_) - loc
    if v.dot(nrm) < 0 or d < lift: return np.array(loc + nrm * lift)
    return p_
# ② 머리 위(가장 높은 뿌리에서 --높이 아래까지) 격자를 위에서 쏴서 겉면 자리를 얻고, 가장 가까운 뿌리가 --빈거리 넘게 먼 곳 = 빈 곳
g = opt("--간격", 0.0028); ztop = r[:, 2].max(); cand = []
for x in np.arange(r[:, 0].min(), r[:, 0].max(), g):
    for y in np.arange(r[:, 1].min(), r[:, 1].max(), g):
        h = surf_hit(x + rng.uniform(-g, g) * 0.4, y + rng.uniform(-g, g) * 0.4)
        if h is not None and h[2] > ztop - opt("--높이", 0.075): cand.append(h)
cand = np.array(cand)
from mathutils.kdtree import KDTree
kd = KDTree(n)
for i, v in enumerate(r): kd.insert(v, i)
kd.balance(); dist = np.array([kd.find(v)[2] for v in cand])
holes = cand[dist > opt("--빈거리", 0.005)]
print(f"정수리 격자 {len(cand)}곳 중 빈 곳 {len(holes)}곳 (정수리 겉 z {cand[:, 2].max():.3f}, 가장 높은 뿌리 {ztop:.3f})")
holes = np.concatenate([holes, holes + rng.normal(0, g * 0.35, holes.shape) * np.array([1, 1, 0])])
holes = np.array([push_out(h, 0.0005) for h in holes])
nb = np.array([kd.find_n(v, 3)[rng.integers(0, 3)][1] for v in holes])   # 가까운 셋 중 하나를 따라감(결이 한 줄로 몰리지 않게)
src_p = P[nb]; off = holes - src_p[:, 0]
# ③ 처음 45% 마디: 새 뿌리 → 이웃 가닥으로 부드럽게, 겉면에서 1.5mm 위(머리 속으로 파고들지 않게)
kk = np.linspace(0, 1, NP); w = np.clip(1 - kk / 0.45, 0, 1); w = w * w * (3 - 2 * w)
new = src_p + off[:, None, :] * w[None, :, None]
for i in range(len(new)):
    for j in range(1, NP):
        if w[j] <= 0: break
        new[i, j] = push_out(new[i, j], 0.0015)
new[:, 0] = holes
out = np.concatenate([P, new]); N2 = len(out); M = len(new)
print(f"새로 심음 {M}올 → 모두 {N2}올")
if os.path.exists(src) and src.endswith(".blend"):
    bpy.ops.wm.open_mainfile(filepath=src)
    hair = bpy.data.objects.get("LongHair")
    if hair is not None and hair.parent is not None:
        arm = hair.parent; bpy.context.view_layer.update()
        hw = np.array(arm.matrix_world @ arm.pose.bones[hair.parent_bone].head); old = hair.data
        rad0 = np.zeros(n * NP, np.float32); old.attributes["radius"].data.foreach_get("value", rad0); rad0 = rad0.reshape(n, NP)
        hc = bpy.data.hair_curves.new("LongHair"); hc.add_curves([NP] * N2); hc.position_data.foreach_set("vector", (out + hw).reshape(-1).astype(np.float32))
        ra = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT"); ra.data.foreach_set("value", np.concatenate([rad0, rad0[nb]]).reshape(-1))
        for m in old.materials: hc.materials.append(m)
        hair.data = hc; bpy.data.hair_curves.remove(old)
        bpy.ops.wm.save_as_mainfile(filepath=dst); print("저장", dst)
    else: print("blend 에 LongHair 가 없어 npz 만 고침")
np.savez_compressed(npz_out, pts=out.astype(np.float16), height=z["height"], span=z["span"], cfg=z["cfg"]); print("가닥 저장", npz_out)
