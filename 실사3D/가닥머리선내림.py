"""가닥 머리의 이마 옆~관자놀이 머리선에 머리카락을 더 심어 머리선을 얼굴 쪽으로 내림 (사용자 2026-12-10 '여기 부분 머리카락 추가' — 이마 모서리가 넓어 보임)
   한쪽(+x/-x) 머리선 가장자리 가닥을 골라, 두피를 따라 얼굴 쪽(이마에선 아래, 관자놀이에선 앞)으로 4~12mm 옮겨 베껴 심음. 두피에 붙어 있던 점은 옮긴 뒤에도 같은 높이로 붙임
   사용: .bpy_venv/bin/python -I 실사3D/가닥머리선내림.py -- <원본.blend> <원본.npz> <결과.blend> <결과.npz> [--쪽 +x] [--올 2600] [--내림 0.004,0.012]"""
import bpy, sys, numpy as np, mathutils
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; src, npz_in, dst, npz_out = a[:4]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
sd = -1.0 if opt("--쪽", "+x") == "-x" else 1.0; N = int(opt("--올", 2600)); d0, d1 = [float(v) for v in opt("--내림", "0.004,0.012").split(",")]
z = np.load(npz_in); P = z["pts"].astype(np.float64); n, NP, _ = P.shape; rng = np.random.default_rng(57)
bpy.ops.wm.open_mainfile(filepath=src); hair = bpy.data.objects["LongHair"]; arm = hair.parent; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
hw = np.array(arm.matrix_world @ arm.pose.bones[hair.parent_bone].head); V, F = [], []
b = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith(".body")); m = b.evaluated_get(dg).to_mesh()
V = [tuple(np.array(b.matrix_world @ v.co) - hw) for v in m.vertices]; F = [tuple(p.vertices) for p in m.polygons]; bvh = BVHTree.FromPolygons(V, F)
r = P[:, 0]; sx = r[:, 0] * sd; fr = (sx > 0.008) & (r[:, 1] < -0.02) & (r[:, 2] > 0.03) & ((P[:, -1, 0] * sd) > 0); edge = np.zeros(n, bool)
for x0 in np.arange(0.008, 0.05, 0.005):                                # 이마: x 칸마다 가장 낮은 뿌리들
    c = np.nonzero(fr & (sx >= x0) & (sx < x0 + 0.005) & (r[:, 1] < -0.05))[0]
    if len(c) > 8: edge[c[r[c, 2] < np.percentile(r[c, 2], 30)]] = True
for z0 in np.arange(0.045, 0.10, 0.005):                                # 관자놀이: 높이 칸마다 가장 앞쪽 뿌리들
    c = np.nonzero(fr & (sx >= 0.04) & (r[:, 2] >= z0) & (r[:, 2] < z0 + 0.005))[0]
    if len(c) > 8: edge[c[r[c, 1] < np.percentile(r[c, 1], 30)]] = True
cand = np.nonzero(edge)[0]; pick = rng.choice(cand, N); new = P[pick].copy(); print(f"머리선 가장자리 가닥 {len(cand)}올")
for k in range(N):
    p = new[k]; d = rng.uniform(d0, d1); jit = rng.normal(0, 0.0025)
    for j in range(NP):
        q = p[j]; w = np.clip((q[2] - 0.02) / 0.03, 0, 1)
        if w <= 0: continue
        l, nr, _, dist = bvh.find_nearest(mathutils.Vector(q), 0.06)
        if l is None: continue
        nn = np.array(nr); t = np.array([0.0, -1.0, -1.0]); t -= nn * (t @ nn); t[0] = 0; tl = np.linalg.norm(t)
        if tl < 1e-6: continue
        q2 = q + t / tl * d * w + np.array([jit * w, 0, 0])
        if dist < 0.008:
            l2, n2, _, _ = bvh.find_nearest(mathutils.Vector(q2), 0.06)
            if l2 is not None: q2 = np.array(l2) + np.array(n2) * max(dist, 0.0008)
        p[j] = q2
    for _ in range(2): p[1:-1] = p[1:-1] * 0.5 + (p[:-2] + p[2:]) * 0.25
out = np.concatenate([P, new]); idx = np.concatenate([np.arange(n), pick]); old = hair.data
rad = np.zeros(n * NP, np.float32); old.attributes["radius"].data.foreach_get("value", rad); rad = rad.reshape(n, NP)
hc = bpy.data.hair_curves.new("LongHair"); hc.add_curves([NP] * len(out)); hc.position_data.foreach_set("vector", (out + hw).reshape(-1).astype(np.float32))
ra = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT"); ra.data.foreach_set("value", rad[idx].reshape(-1))
for m_ in old.materials: hc.materials.append(m_)
hair.data = hc; bpy.data.hair_curves.remove(old); bpy.ops.wm.save_as_mainfile(filepath=dst)
np.savez_compressed(npz_out, pts=out.astype(np.float16), height=z["height"], span=z["span"], cfg=z["cfg"]); print(f"더 심음 {N}올 → {len(out)}올, 저장", dst)
