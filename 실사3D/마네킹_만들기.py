"""Rocketbox 인물 GLB 를 옷·피부 무늬 없는 매장 마네킹처럼 (사용자 2026-12-03 '여자모델 6번의 전체 의상을 제외해서 마네킹처럼')
사용: .bpy_venv/bin/python -I 실사3D/마네킹_만들기.py <인물.glb> <결과.glb> [--색 0.86,0.84,0.80] [--거칠기 0.38]
  예: 실사3D/마네킹_만들기.py models/glb/여자아나운서6.glb models/glb/여자아나운서6_마네킹.glb
하는 일: 몸·머리 그림(수영복·피부·눈·눈썹·머리카락 무늬)을 한 가지 색으로 덮고, 주름·굴곡 그림(노멀 맵)을 평평하게 →
  모양(뼈대·몸매·입 모양 키)은 그대로라 촬영 도구(기타샷.py 등)에 그대로 넣어 쓸 수 있음. 묶은 머리는 모양만 남아 조각한 머리처럼 보임
"""
import bpy, sys, os
a = sys.argv[1:]
src, dst = a[0], a[1]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
COL = [float(x) for x in opt("--색", "0.86,0.84,0.80").split(",")]
ROUGH = float(opt("--거칠기", "0.38"))

SMOOTH = int(opt("--다듬기", "120"))   # 옷 자리 모양 다듬기 횟수 (0 = 안 함)

for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))

# ── 옷 모양 지우기: Rocketbox 수영복은 끈·컵 테두리·매듭이 몸 모양에 붙어 있음 → 옷 그림 자리(채도 높은 색)의 점을 매끈하게 다듬음
#    부피가 줄지 않게 Taubin 다듬기(λ/μ), 옷 자리 둘레는 고정, 모든 모양 키(입 모양 등)에 같은 만큼 옮김
import numpy as np, colorsys, mathutils
def cloth_mask(o):
    me = o.data; uvl = me.uv_layers.active
    if not uvl: return None
    img = None
    for m in me.materials:
        if m and m.node_tree and "body" in m.name:
            for n in m.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image and not any(l.to_node.type == "NORMAL_MAP" for l in n.outputs[0].links): img = n.image
    if img is None: return None
    w, h = img.size; px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    mx = px[..., :3].max(-1); mn = px[..., :3].min(-1); sat = (mx - mn) / np.maximum(mx, 1e-4)
    skin = (px[..., 0] >= px[..., 1]) & (px[..., 1] >= px[..., 2] * 0.85)   # 살색: 빨강 ≥ 초록 ≥ 파랑
    cloth = (sat > 0.35) & ~((sat < 0.55) & skin) | ((mx > 0.85) & (sat < 0.12))   # 진한 옷 색 또는 흰 고리
    hit = np.zeros(len(me.vertices), bool)
    mats_body = {i for i, m in enumerate(me.materials) if m and "body" in m.name}
    for p in me.polygons:
        if p.material_index not in mats_body: continue
        for li in p.loop_indices:
            u, v = uvl.data[li].uv; x = int(u % 1 * (w - 1)); y = int(v % 1 * (h - 1))
            if cloth[y, x]: hit[me.loops[li].vertex_index] = True
    return hit
for o in [o for o in bpy.data.objects if o.type == "MESH" and len(o.data.vertices) > 100]:
    hit = cloth_mask(o) if SMOOTH else None
    if hit is None or not hit.any(): continue
    me = o.data; nv = len(me.vertices)
    keys = me.shape_keys.key_blocks if me.shape_keys else None
    base = np.array([v.co[:] for v in me.vertices]) if keys is None else np.array([k.co[:] for k in keys[0].data])
    # 같은 자리 점(그림 솔기에서 갈라진 점)을 하나로 묶어 함께 움직임 — 안 묶으면 솔기가 벌어져 구멍
    q = np.round(base / 1e-5).astype(np.int64); _, grp = np.unique(q, axis=0, return_inverse=True); grp = grp.ravel(); ng = grp.max() + 1
    gco = np.zeros((ng, 3)); np.add.at(gco, grp, base); cnt = np.bincount(grp, minlength=ng)[:, None]; gco /= cnt
    nb = [set() for _ in range(ng)]
    for e in me.edges:
        i, j = grp[e.vertices[0]], grp[e.vertices[1]]
        if i != j: nb[i].add(j); nb[j].add(i)
    nb = [list(x) for x in nb]
    reg = np.zeros(ng, bool); reg[grp[hit]] = True
    for _ in range(2):                                   # 옷 둘레 두 칸까지 넓혀 테두리 턱도 다듬음
        reg2 = reg.copy()
        for i in np.nonzero(reg)[0]: reg2[nb[i]] = True
        reg = reg2
    idx = np.nonzero(reg)[0]; print("옷 자리 점:", int(hit.sum()), "다듬는 점:", len(idx))
    co = gco.copy()
    for it in range(SMOOTH * 2):
        lam = 0.5 if it % 2 == 0 else -0.53
        avg = np.array([co[nb[i]].mean(0) if nb[i] else co[i] for i in idx])
        co[idx] += lam * (avg - co[idx])
    d = (co - gco)[grp]
    if keys is not None:
        for k in keys:
            kc = np.array([x.co[:] for x in k.data]) + d
            k.data.foreach_set("co", kc.ravel())
    vc = base + d
    me.vertices.foreach_set("co", vc.ravel()); me.update()
    # 빛 받는 방향(노멀)도 새 모양으로 — 예전 것이 남으면 지운 끈 자리에 줄무늬 그림자가 보임. 솔기 양쪽이 같은 방향이 되게 묶음 단위로
    gn = np.zeros((ng, 3))
    for p in me.polygons:
        for vi in p.vertices: gn[grp[vi]] += np.array(p.normal) * p.area
    gn /= np.maximum(np.linalg.norm(gn, axis=1, keepdims=True), 1e-9)
    me.normals_split_custom_set_from_vertices([tuple(x) for x in gn[grp]])
    me.update()
done = set()
for o in bpy.data.objects:
    if o.type != "MESH": continue
    for m in o.data.materials:
        if not m or not m.node_tree or m.name in done: continue
        done.add(m.name)
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                im = n.image; w, h = im.size
                is_nrm = any(l.to_node.type == "NORMAL_MAP" for l in n.outputs[0].links)
                px = (0.5, 0.5, 1.0, 1.0) if is_nrm else (*COL, 1.0)   # 노멀 맵은 평평하게, 색 그림은 마네킹 색
                old = list(im.pixels) if not is_nrm else None
                new = list(px) * (w * h)
                if old is not None: new[3::4] = old[3::4]   # 투명도(속눈썹 등)는 그대로
                im.pixels = new; im.pack()
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Roughness"].default_value = ROUGH
                n.inputs["Metallic"].default_value = 0.0
                if "Subsurface Weight" in n.inputs: n.inputs["Subsurface Weight"].default_value = 0.0
        print("마네킹 재질:", m.name)
bpy.ops.export_scene.gltf(filepath=os.path.abspath(dst), export_format="GLB", export_morph=True, export_skins=True,
                          export_animations=False, export_image_format="JPEG", export_jpeg_quality=90,
                          export_morph_normal=False, export_morph_tangent=False)
print("저장:", dst)
