"""흰 블라우스 띠(Cuff)의 손 쪽 끝을 손목 살까지 안으로 접어(입구 덮개) 띠와 손목 사이 틈(검게 보이던 소매 속)을 띠로 덮고,
   소매 끝·손목에 남은 옛 흰·회색 칠 면은 지움 — 칠로 가리지 않고 띠로 덮음 (사용자 2026-11-30 '외투 끝부분, 손에 색칠하지 말고. 띠로 커버되게')
   덮개는 띠와 같은 흰 재질·같은 뼈 무게(띠 끝 고리를 밀어냄 — bmesh extrude). 띠 점 순서: 한쪽마다 고리 --고리 개 × 48점 (glb_커프스.py)
   사용: .bpy_venv/bin/python -I 애니3D/띠입구덮기.py <입력.glb> <출력.glb> [--여유 0.0015] [--고리 6] [--칠남김]"""
import sys, bpy, bmesh, numpy as np
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
src, dst = a[0], a[1]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
MARG, NL, NA = opt("--여유", 0.0015), int(opt("--고리", 6)), 48
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); MA = np.array(arm.matrix_world)
def J(n): return (MA @ np.append(np.array(arm.data.bones[n].head_local), 1))[:3]
body = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
cuff = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Cuff"))
def world(o):
    co = np.zeros(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); return M, co @ M[:3, :3].T + M[:3, 3]
def vcol(o):
    me = o.data; col = np.zeros((len(me.vertices), 3)); cnt = np.zeros(len(me.vertices)); uvl = me.uv_layers.active.data; imgs = {}
    for p in me.polygons:
        mat = o.material_slots[p.material_index].material
        if mat not in imgs:
            bs = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            if not bs.inputs["Base Color"].links: imgs[mat] = np.array(bs.inputs["Base Color"].default_value[:3])
            else:
                nd = bs.inputs["Base Color"].links[0].from_node
                while nd.type != "TEX_IMAGE": nd = next(i.links[0].from_node for i in nd.inputs if i.links)
                im = nd.image; w_, h_ = im.size; px = np.zeros(w_ * h_ * 4, np.float32); im.pixels.foreach_get(px); imgs[mat] = (px.reshape(h_, w_, 4)[..., :3], w_, h_)
        for li in p.loop_indices:
            vi = me.loops[li].vertex_index
            if isinstance(imgs[mat], tuple):
                px, w_, h_ = imgs[mat]; u, v = uvl[li].uv; col[vi] += px[int(np.clip(v, 0, .9999) * h_), int(np.clip(u % 1, 0, .9999) * w_)]
            else: col[vi] += imgs[mat]
            cnt[vi] += 1
    return col / np.maximum(cnt, 1)[:, None]
BM, BW = world(body); CM, CW = world(cuff)
col = vcol(body); lum = col.mean(1); sat = col.max(1) - col.min(1); red = col[:, 0] - col[:, 2]
skin = (lum > 0.3) & (red > 0.06)
near = np.zeros(len(BW), bool)
for s in "LR":
    h, f = J(f"Hand.{s}"), J(f"ForeArm.{s}"); ax = (h - f) / np.linalg.norm(h - f)
    X = BW - h; t = X @ ax; r = np.linalg.norm(X - np.outer(t, ax), axis=1)
    near |= (r < 0.08) & (t > -0.06) & (t < 0.03)
# 1) 옛 칠 면 지우기: 손목 근처의 흰·회색(채도 낮고 밝은) 점이 하나라도 있는 면
paint = near & (lum > 0.38) & (sat < 0.12) & ~skin
if "--칠남김" not in a:
    bm = bmesh.new(); bm.from_mesh(body.data); bm.faces.ensure_lookup_table()
    dead = [fc for fc in bm.faces if any(paint[v.index] for v in fc.verts)]
    bmesh.ops.delete(bm, geom=dead, context="FACES_ONLY"); bm.to_mesh(body.data); bm.free(); body.data.update()
    print("옛 흰·회색 칠 면 지움:", len(dead))
# 2) 띠 입구 덮개: 띠 끝 고리(손 쪽)를 밀어내 손목 살 + 여유 까지 안으로
Ms = np.array(cuff.matrix_world); Mi = np.linalg.inv(Ms[:3, :3])
new_pos = {}
for si, s in enumerate("LR"):
    h, f = J(f"Hand.{s}"), J(f"ForeArm.{s}"); ax = (h - f) / np.linalg.norm(h - f)
    base = si * NL * NA; ring = np.arange(base + (NL - 1) * NA, base + NL * NA)
    side = 1 if CW[ring, 0].mean() > 0 else -1
    if np.sign(h[0]) != side: h, f = J(f"Hand.{'R' if s == 'L' else 'L'}"), J(f"ForeArm.{'R' if s == 'L' else 'L'}"); ax = (h - f) / np.linalg.norm(h - f)
    P = CW[ring]; c = P.mean(0); tc = (c - h) @ ax
    Xs = BW[skin & near] - c; ts = Xs @ ax; Rs = Xs - np.outer(ts, ax); rs = np.linalg.norm(Rs, axis=1)
    m0 = np.abs(ts - 0.002) < 0.004
    out = []
    for k, vi in enumerate(ring):
        R = P[k] - c; R = R - (R @ ax) * ax; r = np.linalg.norm(R)
        cs = (Rs[m0] @ R) / np.maximum(rs[m0] * r, 1e-9); mm = cs > 0.95
        rr = rs[m0][mm].max() + MARG if mm.any() else r * 0.75
        rr = min(rr, r - 0.001)
        out.append(c + ax * 0.002 + R / r * rr)
    out = np.array(out)
    # 이웃 평균으로 매끈하게
    for _ in range(3): out = (np.roll(out, 1, 0) + 2 * out + np.roll(out, -1, 0)) / 4
    for k, vi in enumerate(ring): new_pos[int(vi)] = out[k]
    print(f"{s}: 띠 끝 반지름 {np.linalg.norm(P - c, axis=1).mean()*100:.2f}cm → 덮개 안쪽 {np.linalg.norm(out - c - np.outer((out - c) @ ax, ax), axis=1).mean()*100:.2f}cm")
bm = bmesh.new(); bm.from_mesh(cuff.data); bm.verts.ensure_lookup_table()
assert len(bm.verts) == 2 * NL * NA, f"띠 점 수가 {len(bm.verts)} (고리 {NL}×48×2 아님)"
orig = {i: np.array(bm.verts[i].co) for i in new_pos}
edges = [e for e in bm.edges if e.verts[0].index in new_pos and e.verts[1].index in new_pos]
ret = bmesh.ops.extrude_edge_only(bm, edges=edges)
nv = [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]
# 새 점 = 밀어낸 원래 점의 짝: 같은 자리에서 시작하므로 가장 가까운 원래 끝 고리 점으로 짝 찾음
for v in nv:
    p = np.array(v.co); i = min(orig, key=lambda q: np.sum((orig[q] - p) ** 2))
    w = new_pos[i]; v.co = ((w - Ms[:3, 3]) @ Mi.T).tolist()
bm.to_mesh(cuff.data); bm.free(); cuff.data.update()
print("덮개 점:", len(nv))
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", export_skins=True, export_morph=True, export_animations=False, export_image_format="AUTO")
print("→", dst)
