# 가닥 머리를 어깨 높이에서 자르고 끝을 안쪽(목 쪽)으로 마는 단발 — blend 의 LongHair 와 .가닥머리.npz 를 함께 고침
import bpy, sys, json, numpy as np, mathutils
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; src, npz_in, dst, npz_out = a[:4]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
bpy.ops.wm.open_mainfile(filepath=src)
hair = bpy.data.objects["LongHair"]; arm = hair.parent; hb = arm.pose.bones[hair.parent_bone]
dg = bpy.context.evaluated_depsgraph_get(); bpy.context.view_layer.update()
hw = np.array(arm.matrix_world @ hb.head)
z = np.load(npz_in); P = z["pts"].astype(np.float64) + hw; n, NP, _ = P.shape
V, F = [], []
for o in bpy.context.scene.objects:
    if o.type != "MESH" or o.hide_render or any(k in o.name.lower() for k in ("eye", "lash", "brow", "teeth", "tongue", "high-poly")): continue
    m = o.evaluated_get(dg).to_mesh(); b0 = len(V)
    V += [tuple(o.matrix_world @ v.co) for v in m.vertices]; F += [tuple(b0 + i for i in p.vertices) for p in m.polygons]
    o.evaluated_get(dg).to_mesh_clear()
bvh = BVHTree.FromPolygons(V, F)
def top_at(x, y):
    l, *_ = bvh.ray_cast(mathutils.Vector((x, y, hw[2] + 0.5)), mathutils.Vector((0, 0, -1)), 2.0); return l.z if l else -9
cx = float(np.median(P[:, 0, 0])); ny = float(np.median(P[:, 0, 1]))
sh = max(top_at(cx + sx, ny + dy) for sx in (-0.13, 0.13) for dy in np.linspace(-0.08, 0.08, 9))
zc = sh + opt("--어깨위", 0.015); LC = opt("--컬길이", 0.040); TH = np.radians(opt("--컬각", 130))
print(f"머리뼈 {hw.round(3)} 어깨 {sh:.3f} → 자르는 높이 {zc:.3f}")
rng = np.random.default_rng(5); out = np.zeros_like(P); ncut = 0
neck = np.array([cx, ny + 0.0, 0])
for i in range(n):
    p = P[i]; seg = np.linalg.norm(np.diff(p, axis=0), axis=1); cum = np.r_[0, np.cumsum(seg)]
    zci = zc + rng.normal(0, 0.006)
    below = np.nonzero(p[:, 2] < zci)[0]
    if len(below) == 0 or below[0] < 2: out[i] = p; continue
    k = below[0]; t_ = (p[k - 1, 2] - zci) / max(p[k - 1, 2] - p[k, 2], 1e-9); Lcut = cum[k - 1] + t_ * (cum[k] - cum[k - 1])
    Ls = max(Lcut - LC, cum[1])                                            # 컬 시작 자리(자를 자리에서 LC 만큼 위)
    tt = np.linspace(0, Ls, 28); base = np.stack([np.interp(tt, cum, p[:, c]) for c in range(3)], 1)
    t0 = base[-1] - base[-2]; t0 /= np.linalg.norm(t0)
    inn = neck - base[-1]; inn[2] = 0; inn /= np.linalg.norm(inn) + 1e-9   # 안쪽(목 쪽) 수평 방향
    ax = np.cross(t0, inn); ax /= np.linalg.norm(ax) + 1e-9
    th = TH * rng.uniform(0.8, 1.1); q = base[-1].copy(); tail = []
    for s in np.linspace(0, 1, 13)[1:]:
        R_ = mathutils.Matrix.Rotation(th * s, 3, mathutils.Vector(ax)); d = np.array(R_ @ mathutils.Vector(t0))
        q = q + d * (LC / 12); tail.append(q.copy())
    pts = np.vstack([base, tail])
    for j in range(28, len(pts)):                                          # 말린 끝이 몸(목·옷깃)을 뚫지 않게
        l, nr, _, dd = bvh.find_nearest(mathutils.Vector(pts[j]), 0.05)
        if l is not None:
            dv = pts[j] - np.array(l)
            if dv @ np.array(nr) < 0.004: pts[j] = np.array(l) + np.array(nr) * 0.004
    seg2 = np.linalg.norm(np.diff(pts, axis=0), axis=1); c2 = np.r_[0, np.cumsum(seg2)]; t2 = np.linspace(0, c2[-1], NP)
    out[i] = np.stack([np.interp(t2, c2, pts[:, c]) for c in range(3)], 1); ncut += 1
PR = opt("--누름", 0.006); zear = hw[2] + opt("--귀높이", 0.03); npr = 0
if PR > 0:                                                                 # 뒤통수 위 튀어나온 볼륨을 눌러 붙임 (사용자 2026-12-10 '튀어나온 머리카락 눌러서 붙여줘'): 귀 높이 위·머리 가운데 뒤쪽 점은 두피에서 PR 안으로
    for i in range(n):
        for j in range(1, NP):
            q = out[i, j]
            if q[1] < ny - 0.02: continue
            allow = PR + max(0.0, zear - q[2]) * 0.6
            l, nr, _, dd = bvh.find_nearest(mathutils.Vector(q), 0.08)
            if l is not None and dd > allow: out[i, j] = np.array(l) + (q - np.array(l)) * (allow / dd); npr += 1
print("눌러 붙인 점", npr)
for _ in range(2): out[:, 1:-1] = out[:, 1:-1] * 0.6 + (out[:, :-2] + out[:, 2:]) * 0.2
for _ in range(2): out[:, 1:-1] = out[:, 1:-1] * 0.6 + (out[:, :-2] + out[:, 2:]) * 0.2
print(f"자르고 만 가닥 {ncut}/{n}, 끝 높이 중간 {np.median(out[:, -1, 2]):.3f}")
hc = hair.data; hc.position_data.foreach_set("vector", out.reshape(-1).astype(np.float32)); hc.update_tag()
bpy.ops.wm.save_as_mainfile(filepath=dst); print("저장", dst)
cfg = json.loads(str(z["cfg"])); cfg["단발컬"] = {"자르는높이": "어깨+%.3f" % opt("--어깨위", 0.015), "컬길이": LC, "컬각": float(np.degrees(TH))}
np.savez_compressed(npz_out, pts=(out - hw).astype(np.float16), height=z["height"], span=z["span"], cfg=json.dumps(cfg, ensure_ascii=False)); print("가닥 저장", npz_out)
