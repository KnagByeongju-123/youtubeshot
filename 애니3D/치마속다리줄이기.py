"""치마 속 허벅지를 가늘게 — 걸을 때 앞으로 나간 다리가 치마 끝을 뚫고 나오는 것 막기 (사용자 2026-11-29 '걸을 때 다리가 치마를 살짝 뚫고 나옴', 여자아나운서1)
   - 겉면 그림 색으로 피부(밝고 붉은 기)·치마(어두움)를 가름 (그림이 조각조각인 Meshy 모델도 점마다 UV 로 색을 읽음)
   - 치마 끝(어두운 점 중 다리 쪽 가장 낮은 높이) 위·치마 허리 아래의 '피부 점'을 그 다리 뼈 줄기(엉덩관절→무릎) 쪽으로 --줄임 배만큼 당김
     (치마 끝 바로 위 --띠 m 은 서서히 → 치마 밖으로 보이는 다리 모양은 그대로). 치마에 가려 안 보이는 곳이라 겉모습은 같음
   - 모든 모양 키(입·눈)도 같은 양만큼
   사용: .bpy_venv/bin/python -I 애니3D/치마속다리줄이기.py <입력.glb> <출력.glb> [--줄임 0.35] [--띠 0.03] [--보기]"""
import sys
import bpy
import numpy as np
import mathutils

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
src, dst = a[0], a[1]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
K, BAND = opt("--줄임", 0.35), opt("--띠", 0.03)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
o = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
me = o.data; M = np.array(o.matrix_world); Mi3 = np.linalg.inv(M[:3, :3])
co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
W = co @ M[:3, :3].T + M[:3, 3]
mat = o.material_slots[0].material
bs = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
nd = bs.inputs["Base Color"].links[0].from_node
while nd.type != "TEX_IMAGE": nd = next(i.links[0].from_node for i in nd.inputs if i.links)
img = nd.image; w_, h_ = img.size
px = np.zeros(w_ * h_ * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h_, w_, 4)[..., :3]
uvl = me.uv_layers.active.data
col = np.zeros((len(W), 3)); cnt = np.zeros(len(W))
for p in me.polygons:
    for li in p.loop_indices:
        vi = me.loops[li].vertex_index; u, v = uvl[li].uv
        col[vi] += px[int(np.clip(v, 0, 0.9999) * h_), int(np.clip(u % 1, 0, 0.9999) * w_)]; cnt[vi] += 1
col /= np.maximum(cnt, 1)[:, None]
lum = col.mean(1); red = col[:, 0] - col[:, 2]
MA = np.array(arm.matrix_world)
def J(n): return (MA @ np.append(np.array(arm.data.bones[n].head_local), 1))[:3]
legs = {sd: (J(f"UpperLeg.{sd}"), J(f"LowerLeg.{sd}")) for sd in ("L", "R")}
zhip = (legs["L"][0][2] + legs["R"][0][2]) / 2; zknee = (legs["L"][1][2] + legs["R"][1][2]) / 2
xl = max(abs(legs["L"][0][0]), abs(legs["R"][0][0]))
zone = (W[:, 2] < zhip + 0.05) & (W[:, 2] > zknee - 0.15) & (np.abs(W[:, 0]) < xl + 0.12)
dark = zone & (lum < 0.22)
skin = zone & (lum > 0.30) & (red > 0.06)
# 치마 끝 높이: 다리 둘레(가운데에서 x 0.02~xl+0.06) 어두운 점의 아래쪽 2%
hem = np.percentile(W[dark & (np.abs(W[:, 0]) > 0.02), 2], 2)
print("엉덩관절 z %.3f 무릎 z %.3f 치마 끝 z %.3f, 치마 점 %d 피부 점 %d" % (zhip, zknee, hem, dark.sum(), skin.sum()))
sel = skin & (W[:, 2] > hem - 0.005)
t = np.clip((W[:, 2] - (hem - 0.005)) / BAND, 0, 1)                 # 치마 끝 근처는 서서히
def axis_pt(P, sd):
    A, B = legs[sd]; d = B - A; s = np.clip(((P - A) @ d) / (d @ d), 0, 1)
    return A + s[:, None] * d
def apply(arr):
    Wd = arr @ M[:3, :3].T + M[:3, 3]; Wn = Wd.copy()
    for sd in ("L", "R"):
        side = sel & (np.sign(Wd[:, 0]) == np.sign(legs[sd][0][0]))
        P = Wd[side]; C = axis_pt(P, sd)
        Wn[side] = P + (C - P) * (K * t[side])[:, None]
    return (Wn - M[:3, 3]) @ Mi3.T
if "--보기" in a:
    print("고를 점", int(sel.sum()))
# 치마 무게(--치마무게, 기본 켬): 가운데 쪽 치마 점이 왼다리·오른다리 무게를 반씩 나눠 갖게 — 한 다리만 따라가 치마 앞이 뒤로 끌려가며 벌어지던 것 막기
if "--스판" in a:
    # 스판 치마(사용자 2026-11-29 '치마는 스판 있는 것으로'): 치마 점이 아래로 갈수록 허벅지를 따라감 — 허리는 골반(Hips), 치마 끝은 그쪽 다리,
    # 가운데는 두 다리를 좌우 위치에 따라 부드럽게 섞음 → 다리를 들거나 벌리면 치마가 늘어나며 따라가 다리가 뚫고 나오지 않음
    vg = {g.name: g.index for g in o.vertex_groups}
    gH = vg.get("Hips"); gL = vg.get("UpperLeg.L"); gR = vg.get("UpperLeg.R")
    xL = legs["L"][0][0]; hwid = abs(legs["L"][0][0] - legs["R"][0][0]) / 2
    ztop = zhip + float(opt("--허리", 0.07)); FOL = opt("--따라감", 0.95)
    sk = dark & (W[:, 2] < ztop) & (W[:, 2] > hem - 0.015) & (np.abs(W[:, 0]) < hwid + 0.16)
    n_ = 0
    for vi in map(int, np.where(sk)[0]):
        z_, x_ = W[vi, 2], W[vi, 0]
        g_ = float(np.clip((ztop - z_) / (ztop - hem), 0, 1)) ** 0.8 * FOL
        sd = float(np.clip(x_ / (hwid * opt("--가름", 1.2)), -1, 1)) * np.sign(xL); sd = sd * (1.5 - 0.5 * sd * sd)   # 부드럽게 (smoothstep 꼴)
        wl, wr = g_ * (0.5 + 0.5 * sd), g_ * (0.5 - 0.5 * sd)
        v = me.vertices[vi]
        for gi in [g.group for g in v.groups]: o.vertex_groups[gi].remove([vi])
        o.vertex_groups[gH].add([vi], 1 - g_, "REPLACE"); o.vertex_groups[gL].add([vi], wl, "REPLACE"); o.vertex_groups[gR].add([vi], wr, "REPLACE"); n_ += 1
    print("스판 치마 무게:", n_, "점 (허리 z %.3f, 치마 끝 z %.3f)" % (ztop, hem))
elif "--무게그대로" not in a:
    vg = {g.name: g.index for g in o.vertex_groups}
    pairs = [(vg.get(f"UpperLeg.L"), vg.get(f"UpperLeg.R")), (vg.get(f"LowerLeg.L"), vg.get(f"LowerLeg.R"))]
    sk = dark & (W[:, 2] < zhip) & (W[:, 2] > hem - 0.01)
    CW = opt("--가운데", 0.09)
    nchg = 0
    for vi in map(int, np.where(sk)[0]):
        f = float(np.clip(1 - abs(W[vi, 0]) / CW, 0, 1))
        if f <= 0: continue
        v = me.vertices[vi]; gw = {g.group: g.weight for g in v.groups}
        for gl, gr in pairs:
            if gl is None or gr is None: continue
            wl, wr = gw.get(gl, 0.0), gw.get(gr, 0.0)
            if wl + wr <= 0: continue
            m_ = (wl + wr) / 2
            nl, nr = wl + (m_ - wl) * f, wr + (m_ - wr) * f
            o.vertex_groups[gl].add([vi], nl, "REPLACE"); o.vertex_groups[gr].add([vi], nr, "REPLACE"); nchg += 1
    print("치마 무게 반씩:", nchg)
nb = apply(co)
for kb in (me.shape_keys.key_blocks if me.shape_keys else []):
    arr = np.zeros(len(co) * 3); kb.data.foreach_get("co", arr); kb.data.foreach_set("co", apply(arr.reshape(-1, 3)).ravel())
me.vertices.foreach_set("co", nb.ravel()); me.update()
print("옮긴 점", int(sel.sum()), "최대 %.1fmm" % (np.linalg.norm(nb - co, axis=1).max() * 1000))
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", export_skins=True, export_morph=True, export_animations=False, export_image_format="AUTO")
print("→", dst)
