"""묶은 머리는 그대로 두고 얼굴 옆으로 흘러내린 잔머리(옆머리 몇 가닥 다발)만 심음 — 사용자 2026-12-03 Rocketbox Female_Adult_07 '묶은 머리는 그대로 두고 옆머리카락 조금 추가'
<인물>.옆머리.json 이 있는 GLB 만 (기타샷·야외_오르빗이 촬영 때 부름). 블렌더 머리카락 곡선 + Principled Hair BSDF (Cycles)
하는 일 (쉼 자세, 위 +Z, 앞 -Y):
  ① 머리 그림 재질(*_head) 면으로 두개골 크기를 잼
  ② 관자놀이(귀 앞·위) 머리선 자리를 머리 면에서 찾아 다발 뿌리로 (양쪽 --다발 개, 다발마다 가닥 --다발가닥)
  ③ 가닥은 머리 면을 따라 아래로 흐르다가 볼·턱 옆으로 늘어짐: 몸 면(얼굴·목·깃)을 뚫지 않게 밖으로 밀고, 얼굴 앞(눈·볼 가운데)으로는 들어가지 않음
  ④ 끝으로 갈수록 가늘고 다발 끝이 살짝 흩어짐, 머리뼈(Head)에 붙임 → 고개를 돌리면 함께 돎
  ⑤ 브릿지(사용자 2026-12-03 '거기에 브릿지를'): 양쪽 맨 앞 다발을 물들인 색으로 — json "브릿지": {"색": [r,g,b], "다발": 1}
json: {"원래키": 키, "다발": 3, "다발가닥": 90, "길이": [0.13, 0.22], "멜라닌": 0.8, "붉은기": 0.5, "앞": 0.55, "높이": 0.35, "곱슬": 0.004}
"""
import bpy, os, json
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree


def _mat(cfg, dye=None):
    m = bpy.data.materials.new("SideHair" if dye is None else "Bridge"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); h = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    if dye is None:
        h.parametrization = "MELANIN"; h.inputs["Melanin"].default_value = cfg.get("멜라닌", 0.8); h.inputs["Melanin Redness"].default_value = cfg.get("붉은기", 0.5)
    else:                                                                    # 브릿지(물들인 한 줄기): 탈색(멜라닌 낮게) + 염색(Tint) — 색을 바로 주면 형광처럼 떠 보였음
        h.parametrization = "MELANIN"; h.inputs["Melanin"].default_value = cfg.get("브릿지", {}).get("멜라닌", 0.3); h.inputs["Melanin Redness"].default_value = cfg.get("브릿지", {}).get("붉은기", 0.9)
        h.inputs["Tint"].default_value = (*dye, 1)
    h.inputs["Roughness"].default_value = 0.4; h.inputs["Radial Roughness"].default_value = 0.45
    if "model" in h.bl_rna.properties and "HUANG" in h.bl_rna.properties["model"].enum_items.keys(): h.model = "HUANG"
    for k_, v_ in (("Reflection", 0.15), ("Secondary Reflection", 0.4), ("Random Color", 0.1), ("Random Roughness", 0.2)):
        if k_ in h.inputs: h.inputs[k_].default_value = v_
    nt.links.new(h.outputs[0], out.inputs["Surface"]); return m


def add_side_hair(glb, objs, arm, cfg=None, seed=5):
    jp = os.path.splitext(glb)[0] + ".옆머리.json"
    if cfg is None:
        if not os.path.exists(jp): return None
        cfg = json.load(open(jp, encoding="utf-8"))
    rng = np.random.default_rng(seed); dg = bpy.context.evaluated_depsgraph_get()
    body = max((o for o in objs if o.type == "MESH"), key=lambda o: len(o.data.vertices))
    ev = body.evaluated_get(dg); me = ev.to_mesh(); mw = body.matrix_world
    V = np.array([mw @ v.co for v in me.vertices]); mats = [m.name if m else "" for m in body.data.materials]
    polys = [tuple(p.vertices) for p in me.polygons if not mats[p.material_index].endswith("_opacity")]   # 반투명 판(묶은 머리 다발·속눈썹)은 부딪힘에서 뺌
    head_vi = sorted({i for p in me.polygons if mats[p.material_index].endswith("_head") for i in p.vertices}); ev.to_mesh_clear()
    bvh = BVHTree.FromPolygons([Vector(x) for x in V], polys)
    zmin = V[:, 2].min(); s = (V[:, 2].max() - zmin) / cfg.get("원래키", 1.72)
    Hd = V[head_vi]; zt = Hd[:, 2].max()
    band = Hd[(Hd[:, 2] > zt - 0.12 * s) & (Hd[:, 2] < zt - 0.05 * s)]
    cx = (band[:, 0].min() + band[:, 0].max()) / 2; rx = (band[:, 0].max() - band[:, 0].min()) / 2
    cy = (band[:, 1].min() + band[:, 1].max()) / 2; ry = (band[:, 1].max() - band[:, 1].min()) / 2
    cz = zt - 0.137 * s; C = np.array([cx, cy, cz])
    face_y = Hd[np.abs(Hd[:, 2] - (cz - 0.02 * s)) < 0.01 * s][:, 1].min()            # 눈 높이 얼굴 앞
    ph_ = cfg.get("앞", 0.55); hz = cfg.get("높이", 0.35)
    NB, NS = int(cfg.get("다발", 3)), int(cfg.get("다발가닥", 90)); L0, L1 = cfg.get("길이", [0.13, 0.22])
    NP = 28; step = 0.008 * s; strands = []; dyed = []
    BR = cfg.get("브릿지"); NBR = int(BR.get("다발", 1)) if BR else 0
    for sd in (-1, 1):
        for b in range(NB):
            # 다발 뿌리: 관자놀이 머리선 — 옆(±x)에서 앞쪽으로 ph_ 만큼, 눈썹 위 높이 hz (두개골 반지름 비)
            a_ = np.radians(rng.uniform(55, 80)) * (ph_ + 0.25 * b / max(1, NB - 1))
            d0 = np.array([sd * np.cos(a_), -np.sin(a_), hz + 0.12 * b / max(1, NB - 1) + rng.normal(0, 0.03)]); d0 /= np.linalg.norm(d0)
            loc, nor, _, _ = bvh.ray_cast(Vector(C + d0 * 0.3 * s), Vector(-d0), 0.4 * s)
            if loc is None: continue
            R0 = np.array(loc); N0 = np.array(nor); Lb = rng.uniform(L0, L1) * s
            for k in range(NS):
                # 다발 뿌리는 머리선을 따라 길게(위아래 ±SPR), 앞뒤로는 좁게 퍼짐 — 한 점에 모으면 딱딱한 띠처럼 보였음
                up_ = np.array([0, 0, 1.0]) - N0 * N0[2]; up_ /= max(np.linalg.norm(up_), 1e-9); fw_ = np.cross(N0, up_)
                r = R0 + up_ * rng.normal(0, cfg.get("퍼짐", 0.012) * s) + fw_ * rng.normal(0, 0.004 * s)
                lo2, no2, _, _ = bvh.find_nearest(Vector(r), 0.05 * s)
                if lo2 is None: continue
                r = np.array(lo2); n_ = np.array(no2); off = rng.uniform(0.002, 0.006) * s
                p = r + n_ * off; d = np.array([sd * 0.08, -0.1, -1.0]); d /= np.linalg.norm(d)
                pts = [r.copy(), p.copy()]; Lk = Lb * rng.uniform(0.8, 1.1); ln = 0.0
                while ln < Lk and len(pts) < 200:
                    g = np.array([sd * 0.04, 0.0, -1.0]); d = d * 0.8 + g * 0.2; d /= np.linalg.norm(d)
                    q = p + d * step
                    lo, no, _, dist = bvh.find_nearest(Vector(q), 0.08 * s)
                    if lo is not None:
                        lo = np.array(lo); no = np.array(no); v_ = q - lo; dd_ = v_ @ no
                        if dd_ < off: q = lo + no * off                     # 몸 면 안·너무 가까이 → 면 밖 off 거리로
                        elif dd_ < 0.03 * s and q[2] < cz - 0.04 * s: q = q - no * (dd_ - off * 3) * cfg.get("붙음", 0.12)   # 광대 아래에서만 얼굴·목 쪽으로 살며시 (세게 붙이니 피부에 납작하게 그려진 듯했음)
                    if q[1] < face_y + 0.012 * s and abs(q[0] - cx) < rx * 0.88 and q[2] < cz + 0.02 * s:   # 얼굴 앞으로 들어가지 않게 옆으로
                        q[0] = q[0] * 0.6 + (cx + sd * rx * 0.88) * 0.4                # 한 번에 옮기면 고리처럼 꺾였음
                    ln += np.linalg.norm(q - p); d = (q - p) / max(np.linalg.norm(q - p), 1e-9); p = q; pts.append(q.copy())
                P = np.array(pts); seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
                u = np.linspace(0, seg[-1], NP); Q = np.stack([np.interp(u, seg, P[:, i]) for i in range(3)], 1)
                w = np.linspace(0, 1, NP)[:, None] ** 1.6                    # 끝으로 갈수록 흩어짐 + 살짝 굽이
                Q = Q + rng.normal(0, cfg.get("곱슬", 0.004) * s, 3) * w + np.sin(np.linspace(0, np.pi * rng.uniform(1, 2.5), NP))[:, None] * rng.normal(0, 0.002 * s, 3) * w
                strands.append(Q); dyed.append(b < NBR)
    if not strands: print("  옆머리: 뿌리를 못 찾음"); return None
    hb = next((b for b in ("Head", "head") if b in arm.pose.bones), None); dyed = np.array(dyed); obs = []
    for nm, sel, dye in (("SideHair", ~dyed, None), ("Bridge", dyed, BR.get("색") if BR else None)):
        out = np.array(strands)[sel]; n = len(out)
        if n == 0: continue
        hc = bpy.data.hair_curves.new(nm); hc.add_curves([NP] * n); hc.position_data.foreach_set("vector", out.reshape(-1).astype(np.float32))
        rad = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
        rad.data.foreach_set("value", (np.linspace(1.0, 0.2, NP)[None, :] * 0.00034 * s * rng.uniform(0.8, 1.2, (n, 1))).reshape(-1).astype(np.float32))
        ob = bpy.data.objects.new(nm, hc); bpy.context.scene.collection.objects.link(ob); hc.materials.append(_mat(cfg, dye))
        if hb: ob.parent = arm; ob.parent_type = "BONE"; ob.parent_bone = hb; bpy.context.view_layer.update(); ob.matrix_world = Matrix.Identity(4)
        obs.append(ob)
    print(f"  옆머리: 다발 {NB}×2, 가닥 {len(strands)}개 (브릿지 {int(dyed.sum())}), 길이 {L0:.2f}~{L1:.2f}m, 머리뼈 {hb}")
    return obs[0]
