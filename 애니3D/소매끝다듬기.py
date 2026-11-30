"""겉옷 소매 끝을 손 쪽으로 늘이고 좁혀 흰 블라우스 띠(Cuff)가 가늘게 보이게 (사용자 2026-11-30 '소매 끝도 같이 줄여서 더 작게, 소매 끝은 여자아나운서4번을 카피')
   4번: 소매가 손목 관절 바로 앞(t≈0)까지 와서 흰 띠가 1cm 쯤만 보임. 1번: 소매가 t≈-1.5cm 에서 끝나 띠가 2.5cm 보였음.
   - 겉면 그림 색이 남색(어두움)인 손목 근처 점 = 소매 → 아래팔 줄기를 따라 손 쪽으로 --늘임 m (소매 끝에서 --범위 m 위까지 서서히)
   - 소매 끝과 Cuff 띠를 같은 줄(띠 가운데 줄기)로 --좁힘 배만큼 좁힘 (띠가 소매 안에 그대로 숨게) — 띠는 손목 살보다 --틈 만큼은 크게
   - 모양 키도 같은 양
   사용: .bpy_venv/bin/python -I 애니3D/소매끝다듬기.py <입력.glb> <출력.glb> [--늘임 0.012] [--좁힘 0.12] [--범위 0.05] [--틈 0.002]"""
import sys, bpy, numpy as np
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
src, dst = a[0], a[1]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
EXT, K, SPAN, GAP = opt("--늘임", 0.012), opt("--좁힘", 0.12), opt("--범위", 0.05), opt("--틈", 0.002)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); MA = np.array(arm.matrix_world)
def J(n): return (MA @ np.append(np.array(arm.data.bones[n].head_local), 1))[:3]
body = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
cuff = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Cuff"))
def world(o):
    co = np.zeros(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); return co, M, co @ M[:3, :3].T + M[:3, 3]
def vcol(o):
    me = o.data; col = np.zeros((len(me.vertices), 3)); cnt = np.zeros(len(me.vertices)); uvl = me.uv_layers.active.data; imgs = {}
    for p in me.polygons:
        mat = o.material_slots[p.material_index].material
        if mat not in imgs:
            bs = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            if not bs.inputs["Base Color"].links: imgs[mat] = np.array(bs.inputs["Base Color"].default_value[:3])     # 그림 없는 재질은 바탕색
            else:
                nd = bs.inputs["Base Color"].links[0].from_node
                while nd.type != "TEX_IMAGE": nd = next(i.links[0].from_node for i in nd.inputs if i.links)
                im = nd.image; w_, h_ = im.size; px = np.zeros(w_ * h_ * 4, np.float32); im.pixels.foreach_get(px); imgs[mat] = (px.reshape(h_, w_, 4)[..., :3], w_, h_)
        if not isinstance(imgs[mat], tuple):
            for li in p.loop_indices: col[me.loops[li].vertex_index] += imgs[mat]; cnt[me.loops[li].vertex_index] += 1
            continue
        px, w_, h_ = imgs[mat]
        for li in p.loop_indices:
            vi = me.loops[li].vertex_index; u, v = uvl[li].uv
            col[vi] += px[int(np.clip(v, 0, .9999) * h_), int(np.clip(u % 1, 0, .9999) * w_)]; cnt[vi] += 1
    return col / np.maximum(cnt, 1)[:, None]
bco, BM, BW = world(body); cco, CM, CW = world(cuff)
col = vcol(body); lum = col.mean(1); red = col[:, 0] - col[:, 2]
navy = lum < 0.25; skin = (lum > 0.3) & (red > 0.06)
BN, CN = BW.copy(), CW.copy()
for s in "LR":
    h, f = J(f"Hand.{s}"), J(f"ForeArm.{s}"); ax = (h - f) / np.linalg.norm(h - f)
    cs = np.sign(CW[:, 0]) == np.sign(h[0])
    c = CW[cs].mean(0); c = c - ((c - h) @ ax) * ax           # 띠 가운데 줄기 (손목 관절 높이)
    Xb = BW - c; tb = Xb @ ax; Rb = Xb - np.outer(tb, ax); rb = np.linalg.norm(Rb, axis=1)
    reg = (rb < 0.075) & (tb > -0.15) & (tb < 0.03) & (np.sign(BW[:, 0]) == np.sign(h[0]))
    sl = reg & navy
    end = np.percentile(tb[sl & (tb > -0.06)], 99)            # 소매 끝 높이
    w = np.clip((tb - (end - SPAN)) / SPAN, 0, 1) ** 1.5
    sc = 1 - K * w
    BN[sl] = c + np.outer(tb[sl] + EXT * w[sl], ax) + Rb[sl] * sc[sl][:, None]
    # 띠: 같은 줄기로 같은 배율 (소매 끝 너머는 끝 배율 그대로)
    Xc = CW[cs] - c; tc = Xc @ ax; Rc = Xc - np.outer(tc, ax); rc = np.linalg.norm(Rc, axis=1)
    wc = np.clip((tc - (end - SPAN)) / SPAN, 0, 1) ** 1.5; scc = 1 - K * wc; nr = rc * scc
    # 손목 살보다는 --틈 만큼 크게 (같은 높이·같은 방향의 살)
    sk = reg & skin; Rs = Rb[sk]; ts = tb[sk]; rs = rb[sk]; nb = 0
    for i in range(len(tc)):
        m = (np.abs(ts - tc[i]) < 0.004)
        if m.any():
            cosang = (Rs[m] @ Rc[i]) / np.maximum(rs[m] * rc[i], 1e-9); mm = cosang > 0.97
            if mm.any():
                lim = rs[m][mm].max() + GAP
                if nr[i] < lim: nr[i] = min(lim, rc[i]); nb += 1
    # 소매 안: 띠가 (새) 소매 안쪽 면보다 --틈 만큼 안에 들어가게 — 1번은 띠가 소매 밖을 덮어 소매를 늘여도 흰 띠가 그대로 길게 보였음 (4번은 띠가 소매 안)
    Xn = BN[sl] - c; tn = Xn @ ax; Rn = Xn - np.outer(tn, ax); rn = np.linalg.norm(Rn, axis=1); endn = end + EXT; ni = 0
    # 띠 윗부분을 소매 끝 위 --겹침 m 까지만 (원래 소매 안 3cm → 띠가 좁힌 소매를 뚫고 흰 얼룩으로 보였음): 띠 고리들을 [소매끝-겹침, 띠 끝] 으로 모음
    OV = opt("--겹침", 0.010); t_lo, t_hi = tc.min(), tc.max(); nlo = min(endn - OV, t_hi - 0.004)
    tc2 = nlo + (tc - t_lo) * (t_hi - nlo) / (t_hi - t_lo)
    Rc = Rc * 1.0; tc = tc2
    for i in range(len(tc)):
        if tc[i] > endn - 0.002: continue
        m = np.abs(tn - tc[i]) < 0.006
        if not m.any(): continue
        cosang = (Rn[m] @ Rc[i]) / np.maximum(rn[m] * rc[i], 1e-9); mm = cosang > 0.9
        if not mm.any(): continue
        lim = rn[m][mm].min() - 2 * GAP
        if nr[i] > lim: nr[i] = lim; ni += 1
    # 다시 살보다 크게 (살·소매 사이가 좁으면 가운데)
    for i in range(len(tc)):
        m = (np.abs(ts - tc[i]) < 0.004)
        if m.any():
            cosang = (Rs[m] @ Rc[i]) / np.maximum(rs[m] * rc[i], 1e-9); mm = cosang > 0.97
            if mm.any(): nr[i] = max(nr[i], rs[m][mm].max() + 0.001)
    print(f"   띠를 소매 안으로 넣은 점 {ni}")
    CN[np.where(cs)[0]] = c + np.outer(tc, ax) + Rc * (nr / np.maximum(rc, 1e-9))[:, None]
    print(f"{s}: 소매 점 {sl.sum()}개, 소매 끝 t {end*100:+.1f}cm → {(end+EXT)*100:+.1f}cm, 끝 좁힘 {K*100:.0f}%, 띠 반지름 {rc.mean()*100:.2f}→{nr.mean()*100:.2f}cm (살에 막힌 점 {nb})")
def put(o, co, M, Wold, Wnew):
    Mi = np.linalg.inv(M[:3, :3]); d = (Wnew - Wold) @ Mi.T
    me = o.data; me.vertices.foreach_set("co", (co + d).ravel())
    for kb in (me.shape_keys.key_blocks if me.shape_keys else []):
        arr = np.zeros(len(co) * 3); kb.data.foreach_get("co", arr); kb.data.foreach_set("co", (arr.reshape(-1, 3) + d).ravel())
    me.update()
put(body, bco, BM, BW, BN); put(cuff, cco, CM, CW, CN)
# 몸에 그려져 있던 옛 흰 커프스(손목 둘레의 흰 칠 면)는 지움 — 소매를 좁히면 소매를 뚫고 흰 얼룩으로 보였음. 새 Cuff 띠가 그 자리를 덮음 (--옛띠남김 이면 그대로)
if "--옛띠남김" not in a:
    import bmesh
    white = (lum > 0.6) & (np.abs(red) < 0.1)
    near = np.zeros(len(BW), bool)
    for s in "LR":
        h, f = J(f"Hand.{s}"), J(f"ForeArm.{s}"); ax = (h - f) / np.linalg.norm(h - f)
        X = BW - h; t = X @ ax; r = np.linalg.norm(X - np.outer(t, ax), axis=1)
        near |= (r < 0.08) & (t > -0.05) & (t < 0.025)
    wn = white & near
    bm = bmesh.new(); bm.from_mesh(body.data); bm.faces.ensure_lookup_table()
    dead = [fc for fc in bm.faces if sum(wn[v.index] for v in fc.verts) >= 2]
    bmesh.ops.delete(bm, geom=dead, context="FACES_ONLY"); bm.to_mesh(body.data); bm.free(); body.data.update()
    print("옛 흰 커프스 면 지움:", len(dead))
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", export_skins=True, export_morph=True, export_animations=False, export_image_format="AUTO")
print("→", dst)
