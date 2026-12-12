"""모자를 쓴 모델: 가닥 머리(LongHair)가 모자 밖으로 삐져나온 점을 모자 아래로 내림 — 모델갱신.py 의 '숱 보충' 뒤 마지막에 (사용자 2026-12-12 3번 탐험모, 판머리_가닥.py 의 모자 정리 뒤에도
   가닥보충.py 가 6000 가닥을 더 심으면서 모자 띠 앞·꼭대기에 다시 나왔음). 지금 자세(앉기 등) 그대로 재서 고치고, .가닥머리.npz 도 같이 고침.
   모자 = 머리 꼭대기보다 높이 솟고 머리 둘레에만 있는 옷. 위로 쏜 광선이 모자에 안 닿고 아래로 닿으면 → 맞은 곳보다 --여유(1.5cm) 아래로
   사용: .bpy_venv/bin/python -I 실사3D/모자머리_정리.py -- <모델.blend> [<모델.가닥머리.npz>] [--여유 0.015]"""
import bpy, sys, os, numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; blend = a[0]; npz = a[1] if len(a) > 1 and not a[1].startswith("--") else None
M = float(a[a.index("--여유") + 1]) if "--여유" in a else 0.015
bpy.ops.wm.open_mainfile(filepath=blend); dg = bpy.context.evaluated_depsgraph_get()
hair = bpy.data.objects.get("LongHair")
body = next((o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith(".body")), None)
if not hair or not body: print("가닥 머리·몸 없음 — 그대로"); sys.exit(0)
be = body.evaluated_get(dg); bm = be.to_mesh(); zt = max((body.matrix_world @ v.co).z for v in bm.vertices); be.to_mesh_clear()   # 정수리 높이(지금 자세)
hats = []
for o in bpy.data.objects:
    if o.type != "MESH" or o is body or not o.visible_get() or o.name.startswith("머리밑") or any(x in o.name.lower() for x in ("eye", "teeth", "tongue", "brow", "lash", "hair")): continue
    e = o.evaluated_get(dg); m = e.to_mesh(); zs = [(o.matrix_world @ v.co).z for v in m.vertices] or [0]; e.to_mesh_clear()
    if max(zs) > zt + 0.005 and min(zs) > zt - 0.35: hats.append(o)
if not hats: print("모자 없음 — 그대로"); sys.exit(0)
hv, hf = [], []
for o in hats:
    e = o.evaluated_get(dg); m = e.to_mesh(); b = len(hv)
    hv += [o.matrix_world @ v.co for v in m.vertices]; hf += [tuple(b + i for i in p.vertices) for p in m.polygons]; e.to_mesh_clear()
bvh = BVHTree.FromPolygons(hv, hf); hz0 = min(v.z for v in hv); UP, DN = V((0, 0, 1)), V((0, 0, -1))
hc = hair.data; n = len(hc.points); loc = np.empty(n * 3, np.float32); hc.position_data.foreach_get("vector", loc); loc = loc.reshape(-1, 3).astype(np.float64)
W = np.array(hair.matrix_world); wp = loc @ W[:3, :3].T + W[:3, 3]; moved = 0
for i in np.where(wp[:, 2] > hz0 - 0.002)[0]:
    p = V(wp[i])
    if bvh.ray_cast(p, UP)[0] is not None: continue
    hit = bvh.ray_cast(p, DN)[0]
    if hit is not None: wp[i, 2] = hit.z - M; moved += 1
# 둘째: 내린 뒤에도 모자 겉에서 1cm 안에 있는 점(띠·꼭대기 구멍 둘레)은 굵기를 0 으로 — 가닥 마디가 껍질을 뚫고 보였음 (마디를 안쪽으로 당기는 방법은 머리가 모자 위로 더 솟아 버림)
rad = hc.attributes.get("radius"); hid = 0
if rad is not None:
    rv = np.empty(n, np.float32); rad.data.foreach_get("value", rv)
    for i in np.where(wp[:, 2] > hz0 - 0.002)[0]:
        if bvh.find_nearest(V(wp[i]), 0.01)[0] is not None and rv[i] > 0: rv[i] = 0.0; hid += 1
    rad.data.foreach_set("value", rv)
print("모자 겉 1cm 안 가닥 점", hid, "개 숨김(굵기 0)")
new = (wp - W[:3, 3]) @ np.linalg.inv(W[:3, :3]).T
hc.position_data.foreach_set("vector", new.astype(np.float32).reshape(-1)); hc.update_tag()
bpy.ops.wm.save_mainfile(filepath=blend)
if os.path.exists(blend + "1"): os.remove(blend + "1")
if npz and os.path.exists(npz):
    z = dict(np.load(npz)); P = z["pts"]
    if P.reshape(-1, 3).shape[0] == n: z["pts"] = new.reshape(P.shape).astype(P.dtype); np.savez(npz, **z)
    else: print("npz 점 수가 달라 blend 만 고침", P.shape, n)
print("모자", [o.name for o in hats], "— 모자 밖 가닥 점", moved, "개를", M, "m 아래로")
