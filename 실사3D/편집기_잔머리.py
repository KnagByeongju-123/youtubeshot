"""모델 블렌더 파일의 잔머리·옆 긴 가닥(잔머리.py 가 '잔머리'=1 표시를 붙인 곡선)을 모델 편집기에서 보이게 내보냄
(사용자 2026-12-13 '모델편집기에도 헤어 적용되게')
   편집기는 몸 점 4개를 따라 움직이는 선(가닥 하나 = 점 여러 개)으로 그림 — 판머리(MakeHuman 머리) 위에 덧그림
   쓰기: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/편집기_잔머리.py -- <모델.blend> <편집기 m/N 폴더> [--점 12]
   결과: <폴더>/strands.json + strands.b64.txt (pos·fi·fw·npts) — 없으면 편집기는 그냥 판머리만"""
import bpy, sys, os, json, base64, numpy as np, mathutils

a = sys.argv[sys.argv.index("--") + 1:]
src, out = a[0], a[1]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
NP = int(opt("--점", "12"))

bpy.ops.wm.open_mainfile(filepath=src)
for _a in [o for o in bpy.data.objects if o.type == "ARMATURE"]: _a.data.pose_position = "REST"
bpy.context.view_layer.update()
b = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith(".body"))
N = len(b.data.vertices)

# 편집기 몸 점과 같은 것(모델편집기_자료.py 와 같은 방법): 보조 점 뺀 몸, 모양 키 섞은 모양
mask = next((m for m in b.modifiers if m.type == "MASK" and "helper" in m.name.lower()), None)
keep = np.ones(N, bool)
if mask:
    gi = b.vertex_groups[mask.vertex_group].index; keep[:] = False
    for v in b.data.vertices:
        if any(g.group == gi and g.weight > 0.5 for g in v.groups): keep[v.index] = True
    if mask.invert_vertex_group: keep = ~keep
used = np.array(sorted({v for p in b.data.polygons if all(keep[v] for v in p.vertices) for v in p.vertices}))
kb = b.data.shape_keys.key_blocks; P = np.empty(N * 3, np.float32); kb["Basis"].data.foreach_get("co", P); P = P.reshape(N, 3).astype(np.float64)
for k in kb[1:]:
    if k.value:
        x = np.empty(N * 3, np.float32); k.data.foreach_get("co", x); r = np.empty(N * 3, np.float32); k.relative_key.data.foreach_get("co", r)
        P += k.value * (x - r).reshape(N, 3).astype(np.float64)
P = (np.array(b.matrix_world) @ np.c_[P, np.ones(N)].T).T[:, :3]
meta = json.load(open(os.path.join(out, "body.json"), encoding="utf-8")); raw = base64.b64decode(open(os.path.join(out, "body.b64.txt")).read())
assert meta["nbody"] == len(used), ("몸 점 수가 편집기 자료와 다름", meta["nbody"], len(used))
o_, n_, t_ = meta["arrays"]["body_pos"]; BP = np.frombuffer(raw, t_, n_, o_).reshape(-1, 3).astype(np.float64)
def tw(p): return np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1)
SHOW = tw(P[used])                 # 편집기가 처음 그리는 몸(슬라이더 기본값) = base + sd = 이 모양
sd = SHOW - BP                     # 편집기 base 와의 차이(슬라이더 몫)

def resample(Q, n):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    if d[-1] < 1e-7: return np.repeat(Q[:1], n, 0)
    t = np.linspace(0, d[-1], n); return np.stack([np.interp(t, d, Q[:, k]) for k in range(3)], 1)

S = []
for ob in bpy.data.objects:
    if ob.type != "CURVES" or "잔머리" not in ob.data.attributes: continue
    c = ob.data; at = c.attributes["잔머리"]; flag = np.zeros(len(c.curves), np.int8); at.data.foreach_get("value", flag)
    X = np.empty(len(c.points) * 3, np.float32); c.points.foreach_get("position", X); X = X.reshape(-1, 3).astype(np.float64)
    X = (np.array(ob.matrix_world) @ np.c_[X, np.ones(len(X))].T).T[:, :3]
    for i in np.nonzero(flag)[0]:
        cv = c.curves[int(i)]; S.append(resample(X[cv.first_point_index:cv.first_point_index + cv.points_length], NP))
if not S: sys.exit("'잔머리' 표시가 붙은 곡선이 없습니다 — 먼저 잔머리.py")
S = tw(np.concatenate(S))
kd = mathutils.kdtree.KDTree(len(SHOW))
for i, p in enumerate(SHOW): kd.insert(p, i)
kd.balance()
fi = np.zeros((len(S), 4), np.uint32); fw = np.zeros((len(S), 4), np.float32); pos = S.copy()
for i, p in enumerate(S):
    nb = kd.find_n(p, 4); w = np.array([1 / (d + 1e-4) for _, _, d in nb]); w /= w.sum()
    fi[i] = [j for _, j, _ in nb]; fw[i] = w; pos[i] -= (w[:, None] * sd[fi[i]]).sum(0)

bin_ = bytearray(); arrays = {}
for name, arr in (("pos", pos.astype(np.float32)), ("fi", fi), ("fw", fw)):
    while len(bin_) % 4: bin_.append(0)
    arr = np.ascontiguousarray(arr); arrays[name] = [len(bin_), int(arr.size), str(arr.dtype)]; bin_.extend(arr.tobytes())
json.dump({"npts": NP, "count": len(S) // NP, "arrays": arrays}, open(os.path.join(out, "strands.json"), "w", encoding="utf-8"))
open(os.path.join(out, "strands.b64.txt"), "w").write(base64.b64encode(bytes(bin_)).decode())
print("잔머리·긴 가닥", len(S) // NP, "올 →", out, "(편집기 몸과 차이 최대", round(float(np.abs(sd).max()), 4), "m)")
