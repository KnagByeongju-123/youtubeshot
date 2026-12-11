"""앞머리선(이마 위)에서 두피 덮개만 보이고 가닥이 없는 띠에 '길이 있는 잔머리'를 심음 (사용자 2026-12-11 여자모델2번 '여기 길이가 있는 잔머리 채워줘')
   ① GLB 의 몸·두피 덮개(머리밑)를 앞에서 쏴서, 덮개에 닿았는데 4mm 안에 뿌리가 없는 곳 = 빈 띠 (--아래 보다 위만: 이마 살 쪽은 뺌)
   ② 빈 띠의 자리마다 여러 올: 뿌리에서 옆(--쪽 +1 = 인물 왼쪽)으로 비스듬히 내려가며 겉면을 따라 1.5~4mm 위로 흐르고,
      관자놀이(눈 바깥)를 지나면 아래로 떨어져 옆머리에 섞임. 길이는 --길이 0.11~0.17m, 올마다 조금씩 다르게
   blend 의 LongHair(있으면) 와 .가닥머리.npz 를 함께 고침.
   사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/가닥앞머리채움.py -- <인물.glb> <원본.blend> <원본.npz> <결과.blend> <결과.npz>
         [--쪽 1] [--아래 0.086] [--간격 0.0025] [--올 3] [--길이 0.11,0.17] [--기울기 0.35] [--관자 0.058]"""
import bpy, sys, os, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; glb, src, npz_in, dst, npz_out = a[:5]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
z = np.load(npz_in); P = z["pts"].astype(np.float64); n, NP, _ = P.shape; r = P[:, 0]; rng = np.random.default_rng(8)
import importlib.util as _iu; _s = _iu.spec_from_file_location("m", os.path.join(os.path.dirname(os.path.abspath(__file__)), "GLB_MPFB이름.py")); _m = _iu.module_from_spec(_s); _s.loader.exec_module(_m); _m.열기(glb)
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); hw0 = arm.matrix_world @ arm.pose.bones["head"].head
dg = bpy.context.evaluated_depsgraph_get(); VV, FF, OB = [], [], []
for o in bpy.data.objects:
    if o.type != "MESH" or not (o.name.startswith("머리밑") or o.name.endswith(".body")): continue
    me = o.evaluated_get(dg).to_mesh(); b0 = len(VV)
    VV += [tuple(o.matrix_world @ v.co - hw0) for v in me.vertices]; FF += [tuple(b0 + i for i in p_.vertices) for p_ in me.polygons]; OB += [o.name.startswith("머리밑")] * len(me.polygons)
bvh = BVHTree.FromPolygons(VV, FF)
kd = KDTree(n)
for i, v in enumerate(r): kd.insert(v, i)
kd.balance()
def push_out(p_, lift):
    loc, nrm, _, d = bvh.find_nearest(Vector(p_))
    if loc is None: return np.array(p_)
    v = Vector(p_) - loc
    if v.dot(nrm) < 0 or d < lift: return np.array(loc + nrm * lift)
    return np.array(p_)
# ① 빈 띠
g = float(opt("--간격", 0.0025)); zlo = float(opt("--아래", 0.086)); roots = []
for zz in np.arange(zlo, 0.16, g):
    for x in np.arange(-0.07, 0.071, g):
        loc, nrm, fi, _ = bvh.ray_cast(Vector((x, -0.4, zz)), Vector((0, 1, 0)))
        if loc is None or not OB[fi] or nrm.y > -0.2: continue
        if kd.find(loc)[2] > 0.004: roots.append(np.array(loc))
roots = np.array(roots); K = int(opt("--올", 3))
print(f"빈 띠 {len(roots)}곳: x {roots[:, 0].min():.3f}~{roots[:, 0].max():.3f}, z {roots[:, 2].min():.3f}~{roots[:, 2].max():.3f} → 자리마다 {K}올")
roots = np.concatenate([roots + rng.normal(0, g * 0.35, roots.shape) for _ in range(K)])
roots = np.array([push_out(p_, 0.0005) for p_ in roots])
# ② 가닥 길
side = float(opt("--쪽", 1)); tilt = float(opt("--기울기", 0.35)); xt = float(opt("--관자", 0.058)) * side
L0, L1 = (float(v) for v in opt("--길이", "0.11,0.17").split(","))
new = np.zeros((len(roots), NP, 3))
for i, p0 in enumerate(roots):
    L = rng.uniform(L0, L1); st = L / (NP - 1); p_ = p0.copy(); d = np.array([side, -0.25, -tilt]); d /= np.linalg.norm(d)
    d += rng.normal(0, 0.08, 3); d /= np.linalg.norm(d); new[i, 0] = p_
    for j in range(1, NP):
        k = j / (NP - 1)
        past = np.clip((p_[0] - xt) * side / 0.02, 0, 1)                       # 관자놀이를 지나면 아래로 떨어짐
        d = d + np.array([0, 0.05 * past, -1]) * (0.015 + 0.40 * past) + np.array([side, 0, 0]) * 0.04 * (1 - past)
        d /= np.linalg.norm(d); p_ = p_ + d * st
        p_ = push_out(p_, 0.0015 + 0.0025 * k)                                # 겉면 위로(끝으로 갈수록 조금 더 뜸)
        new[i, j] = p_
out = np.concatenate([P, new]); N2 = len(out); M = len(new)
print(f"잔머리 {M}올 심음 → 모두 {N2}올, 끝 자리 x {new[:, -1, 0].min():.3f}~{new[:, -1, 0].max():.3f} z {new[:, -1, 2].min():.3f}~{new[:, -1, 2].max():.3f}")
if src.endswith(".blend") and os.path.exists(src):
    bpy.ops.wm.open_mainfile(filepath=src)
    hair = bpy.data.objects.get("LongHair")
    if hair is not None and hair.parent is not None:
        arm = hair.parent; bpy.context.view_layer.update()
        hw = np.array(arm.matrix_world @ arm.pose.bones[hair.parent_bone].head); old = hair.data
        rad0 = np.zeros(n * NP, np.float32); old.attributes["radius"].data.foreach_get("value", rad0); rad0 = rad0.reshape(n, NP)
        hc = bpy.data.hair_curves.new("LongHair"); hc.add_curves([NP] * N2); hc.position_data.foreach_set("vector", (out + hw).reshape(-1).astype(np.float32))
        ra = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT"); ra.data.foreach_set("value", np.concatenate([rad0, rad0[rng.integers(0, n, M)] * 0.8]).reshape(-1))
        for m in old.materials: hc.materials.append(m)
        hair.data = hc; bpy.data.hair_curves.remove(old)
        bpy.ops.wm.save_as_mainfile(filepath=dst); print("저장", dst)
    else: print("blend 에 LongHair 가 없어 npz 만 고침")
np.savez_compressed(npz_out, pts=out.astype(np.float16), height=z["height"], span=z["span"], cfg=z["cfg"]); print("가닥 저장", npz_out)
