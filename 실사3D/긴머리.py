"""촬영 때 GLB 인물에 어깨까지 오는 '가닥 머리'를 심음 (블렌더 머리카락 곡선 + Principled Hair BSDF, Cycles) — 사용자 2026-12-01 '2번은 머리카락을 덧붙여 어깨까지'
<인물>.긴머리.json 이 있는 GLB 만 (애니3D/glb_머리기르기.py 가 포니테일을 지운 GLB 와 함께 만듦). 판 모양 껍질은 계단·양 갈래처럼 보여 가닥으로 바꿈
하는 일 (쉼 자세·키 맞춘 뒤, 세상 좌표: 위 +Z, 앞 -Y):
  ① 머리 그림 재질(*_head) 면의 점으로 두개골 타원체를 잼 (정수리·옆·앞뒤 폭)
  ② 정수리~뒤통수~옆머리(귀 위) 두피에 뿌리를 고르게 뿌림 (이마 앞 아래쪽은 원래 앞머리 그림이 있어 뺌)
  ③ 가닥마다 두피를 따라 흘러내리다가 아래로 떨어짐: 부푼 두개골(가닥마다 4~14mm 층)을 뚫지 않고, 몸(목·깃·어깨)에 닿으면 밖으로 밀림.
     옆에서 어깨 위에 얹히면 거기서 멈춤 (어깨를 따라 옆으로 뻗지 않게), 끝 높이는 가닥마다 ±1.5cm 들쭉날쭉
  ④ 머리뼈(Head)에 붙임 → 고개를 돌리면 함께 돎
불러 쓰기: ns = {}; exec(open('실사3D/긴머리.py', encoding='utf-8').read(), ns); ns['add_long_hair'](glb, objs, arm)
"""
import bpy, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree


def _hair_mat(cfg):
    m = bpy.data.materials.new("LongHair"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); h = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    if "색" in cfg:       # 색을 바로(선형 RGB, 모델 편집기 '색 1' — 사용자 2026-12-11)
        h.parametrization = "COLOR"; h.inputs["Color"].default_value = list(cfg["색"]) + [1.0]
    elif "흡수" in cfg:     # 빛 흡수(R,G,B)를 바로 — 클수록 어두움
        h.parametrization = "ABSORPTION"; h.inputs["Absorption Coefficient"].default_value = cfg["흡수"]
    else:
        h.parametrization = "MELANIN"
        h.inputs["Melanin"].default_value = cfg.get("멜라닌", 0.9); h.inputs["Melanin Redness"].default_value = cfg.get("붉은기", 0.8)
    h.inputs["Roughness"].default_value = cfg.get("거칠기", 0.42); h.inputs["Radial Roughness"].default_value = cfg.get("둥근거칠기", 0.45)   # 낮을수록 윤기 (사용자 2026-12-10 '머리카락 윤기 있게')
    # 겉 반사(흰 윤기)를 줄임 — 그대로면 사방 빛을 받아 진갈색 머리도 회색·백금색으로 보였음
    if "model" in h.bl_rna.properties and "HUANG" in h.bl_rna.properties["model"].enum_items.keys(): h.model = "HUANG"
    for k_, v_ in (("Reflection", cfg.get("윤기", 0.15)), ("Secondary Reflection", cfg.get("속윤기", 0.6))):
        if k_ in h.inputs: h.inputs[k_].default_value = v_
    if "Random Roughness" in h.inputs: h.inputs["Random Roughness"].default_value = cfg.get("결편차", 0.2)
    if "Random Color" in h.inputs: h.inputs["Random Color"].default_value = cfg.get("색편차", 0.12)
    # 두 번째 색 섞기(사용자 2026-12-11 '머리색은 금발과 보라색 섞인 것으로'): cfg "색2" = {"색":[r,g,b]} 또는 {"멜라닌":..,"붉은기":..}, "색2비율" = 그 색 가닥의 몫(0~1)
    #   가닥마다(Curves Info Random) 한 색을 골라 칠함 — 한 올씩 섞여 보임
    if "색2" in cfg:
        c2 = cfg["색2"]; h2 = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
        if "model" in h2.bl_rna.properties and "HUANG" in h2.bl_rna.properties["model"].enum_items.keys(): h2.model = "HUANG"
        if "색" in c2: h2.parametrization = "COLOR"; h2.inputs["Color"].default_value = list(c2["색"]) + [1.0]
        else: h2.parametrization = "MELANIN"; h2.inputs["Melanin"].default_value = c2.get("멜라닌", 0.3); h2.inputs["Melanin Redness"].default_value = c2.get("붉은기", 0.5)
        for k_ in ("Roughness", "Radial Roughness", "Reflection", "Secondary Reflection", "Random Roughness"):
            if k_ in h.inputs and k_ in h2.inputs: h2.inputs[k_].default_value = h.inputs[k_].default_value
        ci = nt.nodes.new("ShaderNodeHairInfo"); mt = nt.nodes.new("ShaderNodeMath"); mt.operation = "LESS_THAN"; mt.inputs[1].default_value = float(cfg.get("색2비율", 0.35))
        mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(ci.outputs["Random"], mt.inputs[0]); nt.links.new(mt.outputs[0], mx.inputs[0])
        nt.links.new(h.outputs[0], mx.inputs[1]); nt.links.new(h2.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"]); return m
    nt.links.new(h.outputs[0], out.inputs["Surface"]); return m


def add_long_hair(glb, objs, arm, cfg=None, seed=3):
    jp = os.path.splitext(glb)[0] + ".긴머리.json"
    sp = os.path.splitext(glb)[0] + ".가닥머리.npz"                       # 미리 심어 둔 가닥(실사3D/머리바람.py --가닥저장, 사용자 2026-12-10 '한올씩 심는 머리스타일') — 머리뼈 뿌리 기준 자리를 그대로 다시 심음
    if cfg is None and os.path.exists(sp): return load_strands(sp, objs, arm, seed)
    if cfg is None:
        if not os.path.exists(jp): return None
        cfg = json.load(open(jp, encoding="utf-8"))
    rng = np.random.default_rng(seed)
    dg = bpy.context.evaluated_depsgraph_get()
    body = max((o for o in objs if o.type == "MESH" and not o.name.startswith("Scalp")), key=lambda o: len(o.data.vertices))   # 새 두피는 빼고 (점이 더 많아 몸으로 잘못 골랐음)
    if cfg.get("판머리지우기"):
        # 원래 판 머리(반투명 재질 *_opacity)를 지우고 속눈썹만 남김 (사용자 2026-12-01 '머리카락이 날리지 않으면 효과가 떨어지는데' → 가닥 머리로)
        #   속눈썹 = 얼굴 앞, 눈 높이(정수리에서 --속눈썹높이 아래 ±1.5cm) 안쪽 작은 조각. 자리는 지금 보이는(뼈대가 옮긴) 모양으로 재고 같은 번호의 면을 지움
        import bmesh
        ev0 = body.evaluated_get(dg); me0 = ev0.to_mesh(); mw0 = body.matrix_world
        Vw = np.array([mw0 @ v.co for v in me0.vertices]); top = Vw[:, 2].max(); H0 = top - Vw[:, 2].min()
        mats0 = [m.name if m else "" for m in body.data.materials]
        eye_z = top - cfg.get("속눈썹높이", 0.140) * H0 / 1.753; front_y = Vw[np.abs(Vw[:, 2] - eye_z) < 0.03][:, 1].min()   # 눈 높이의 얼굴 앞 (몸 전체 앞끝은 발끝이었음)
        kill = []
        for p_ in me0.polygons:
            if not mats0[p_.material_index].endswith("_opacity"): continue
            c_ = Vw[list(p_.vertices)].mean(0)
            lash = abs(c_[2] - eye_z) < 0.018 * H0 / 1.753 and abs(c_[0]) < 0.06 and c_[1] < front_y + 0.05
            if not lash: kill.append(p_.index)
        ev0.to_mesh_clear()
        bm = bmesh.new(); bm.from_mesh(body.data); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill], context="FACES_ONLY"); bm.to_mesh(body.data); bm.free(); body.data.update()
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        print(f"  긴머리: 판 머리 {len(kill)}면 지움 (속눈썹은 남김)")
    if cfg.get("가닥", 1) == 0: return None
    ev = body.evaluated_get(dg); me = ev.to_mesh(); mw = body.matrix_world
    V = np.array([mw @ v.co for v in me.vertices]); polys = [tuple(p.vertices) for p in me.polygons]
    mats = [m.name if m else "" for m in body.data.materials]
    head_vi = sorted({i for p in me.polygons if mats[p.material_index].endswith("_head") for i in p.vertices})
    if not head_vi:                                                        # 머리·몸이 한 재질인 모델(MakeHuman/MPFB, 사용자 2026-12-10 '1번으로 테스트'): 정수리에서 30cm 안의 점을 머리로
        head_vi = list(np.nonzero(V[:, 2] > V[:, 2].max() - 0.30 * (V[:, 2].max() - V[:, 2].min()) / 1.727)[0])
    scalp = next((o for o in objs if o.type == "MESH" and o.name.startswith("Scalp")), None)
    if scalp is not None:                                                  # 새 두피(애니3D/glb_머리지우기.py --새두피)도 머리 면으로 — 가닥 뿌리가 그 위에
        evs = scalp.evaluated_get(dg); ms_ = evs.to_mesh(); Vs = np.array([scalp.matrix_world @ v_.co for v_ in ms_.vertices])
        polys = polys + [tuple(int(q) + len(V) for q in p_.vertices) for p_ in ms_.polygons]; evs.to_mesh_clear()
        V = np.r_[V, Vs]
        k_dark = cfg.get("두피어둡게", 0.55)                                 # 두피를 머리 뿌리처럼 짙게 (바람에 가닥이 들리면 밝은 두피가 비쳤음, 사용자 2026-12-02 '측면의 머리는 정상이야?')
        for m_ in scalp.data.materials:
            if m_ is None or not m_.use_nodes or m_.get("_어둡게"): continue
            for n_ in m_.node_tree.nodes:
                if n_.type == "BSDF_PRINCIPLED" and not n_.inputs["Base Color"].is_linked:
                    c_ = n_.inputs["Base Color"].default_value; n_.inputs["Base Color"].default_value = (c_[0] * k_dark, c_[1] * k_dark, c_[2] * k_dark, c_[3])
            m_["_어둡게"] = 1
    bvh = BVHTree.FromPolygons([Vector(x) for x in V], polys); ev.to_mesh_clear()
    zmin = V[:, 2].min(); Hgt = V[:, 2].max() - zmin; s = Hgt / cfg.get("원래키", 1.727)
    Hd = V[head_vi] if scalp is None else np.r_[V[head_vi], Vs]
    zt = Hd[:, 2].max()
    band = Hd[(Hd[:, 2] > zt - 0.12 * s) & (Hd[:, 2] < zt - 0.05 * s)]
    cx = (band[:, 0].min() + band[:, 0].max()) / 2; rx = (band[:, 0].max() - band[:, 0].min()) / 2
    cy = (band[:, 1].min() + band[:, 1].max()) / 2; ry = (band[:, 1].max() - band[:, 1].min()) / 2
    rz = 0.137 * s; cz = zt - rz
    C = np.array([cx, cy, cz]); R = np.array([rx, ry, rz])
    if cfg.get("두개골맞춤"):                                              # 머리 점이 타원 밖으로 나오지 않게 키움 (MPFB 1번: 두개골이 커서 정수리 가닥이 살갗 속에 묻혀 대머리처럼 보였음, 2026-12-10)
        q_ = (Hd[Hd[:, 2] > cz] - C) / R; R = R * max(1.0, float(np.quantile(np.linalg.norm(q_, axis=1), 0.98)))
    print(f"  긴머리: 두개골 가운데 {C.round(3)} 반지름 {R.round(3)} (키 배율 {s:.3f})")
    if cfg.get("방식") == "빗은머리": return _combed_hair(glb, cfg, bvh, V, C, R, s, zt, zmin, arm, seed)
    # ② 뿌리: 타원체 위 고르게 (피보나치 구) → 허용 구역만
    N0 = int(cfg.get("가닥", 14000)) * 3
    k = np.arange(N0) + 0.5; th = np.arccos(1 - 2 * k / N0); ph = (np.pi * (1 + 5 ** 0.5) * k) % (2 * np.pi) - np.pi
    # ph: 0 = 뒤(+Y), ±π = 앞(-Y) / th: 0 = 정수리
    back = np.cos(ph)                       # 1 뒤, -1 앞
    side = np.abs(np.sin(ph))
    thmax = np.radians(100) * (0.5 + 0.5 * back).clip(0, 1) ** 0.6 * 1.0 + np.radians(78) * (1 - (0.5 + 0.5 * back).clip(0, 1) ** 0.6)
    # 앞쪽 절반(이마 쪽)은 정수리 가까이(22° 안)만 — 이마 쪽 뿌리를 넓게 두면 가닥이 얼굴 위로 흘러내렸음
    front_ok = (back > -0.10) | (th < np.radians(cfg.get("앞쪽뿌리", 22)))   # 앞머리 없는 모델은 정수리 앞쪽까지 넓혀 가르마에서 양옆으로 (5번: 덮개가 비쳤음)     # 귀 앞 옆머리 뿌리는 목 앞으로 흘러 날렸음
    keep = (th < thmax) & front_ok
    th, ph = th[keep], ph[keep]
    sel = rng.choice(len(th), min(len(th), int(cfg.get("가닥", 14000))), replace=False); th, ph = th[sel], ph[sel]
    # 앞머리 가닥(cfg '앞머리', 사용자 2026-12-01 2번 '앞머리까지 덮어줘 색상차이가 나서'): 이마 위 앞쪽 ±55°·정수리에서 6~48° 에 뿌리 →
    #   앞으로 흘러 이마를 따라 내려와 눈썹 바로 위에서 거의 일자로 끝남 (그림 앞머리를 덮음)
    nb = int(cfg.get("앞머리가닥", 4500)) if cfg.get("앞머리") else 0
    # 앞머리 뿌리: 정수리 6° ~ 머리선 (5번 58°: 이마 위 들쭉날쭉한 머리선을 덮음)
    thb = np.radians(np.sqrt(rng.uniform(6 ** 2, cfg.get("앞머리뿌리끝", 48) ** 2, nb))); BW_ = cfg.get("앞머리폭", 55)                                            # 앞머리 뿌리 폭(°). 경계섞기면 가장자리로 갈수록 성기게 (뚝 끊기면 앞머리가 따로 얹힌 덩어리처럼 보였음)
    ang_ = rng.uniform(-BW_, BW_, nb) if not cfg.get("경계섞기") else np.clip(rng.normal(0, BW_ * 0.45, nb), -BW_, BW_)
    phb = (np.pi + np.radians(ang_ * (np.where(rng.random(nb) < cfg.get("가르마덮기", 0.0), 0.25, 1.0))) + np.pi) % (2 * np.pi) - np.pi   # 가르마덮기: 그만큼은 가운데(±14°)에 몰아 심음
    isb = np.r_[np.zeros(len(th), bool), np.ones(nb, bool)]
    th = np.r_[th, thb]; ph = np.r_[ph, phb]
    n = len(th)
    U = np.stack([np.sin(th) * np.sin(ph), np.sin(th) * np.cos(ph), np.cos(th)], 1)      # 단위 방향 (x, y=뒤, z=위)
    lay = rng.uniform(0.004, 0.014, n) * s * np.where(th < np.radians(40), 0.3, 1.0) * cfg.get("두께", 1.0)   # 두께: 작을수록 머리가 두피에 붙음(부피 작게)   # 가닥마다 두피에서 떨어진 층, 정수리는 얇게 (이마 위로 두건 테두리처럼 보였음)
    lay[isb] = rng.uniform(0.002, 0.006, nb) * s * cfg.get("앞머리두께", 1.0)
    if cfg.get("경계섞기"):                                                # 가장자리 앞머리는 옆머리 두께로 (층이 져 보였음)
        e_ = np.clip(np.abs(np.angle(np.exp(1j * (ph[isb] - np.pi)))) / np.radians(cfg.get("앞머리폭", 55)), 0, 1)
        lay[isb] = lay[isb] * (1 - e_) + rng.uniform(0.004, 0.014, nb) * s * cfg.get("두께", 1.0) * e_        # 작을수록 두피에 붙어 납작(누움)
    Rl = R[None, :] + lay[:, None]
    P = C + U * Rl
    if cfg.get("뿌리면붙이기", cfg.get("전체면따라", False)):           # 뿌리를 실제 머리 면 위(+층)에 심음 (사용자 2026-12-01 '여기도 붙여서 뜨지 않게' — 타원 위 뿌리가 정수리 양옆에서 떠 있었음)
        Uw = U * R[None, :]; Uw /= np.linalg.norm(Uw, axis=1, keepdims=True)
        for i in range(n):
            o_ = Vector(C + Uw[i] * 0.3 * s); loc, nor, _, _d = bvh.ray_cast(o_, Vector(-Uw[i]), 0.3 * s); hit = loc   # (위치, 법선, 번호, 거리) — 예전엔 순서를 잘못 읽어 법선을 위치로 썼음   # 바깥에서 가운데로 쏴 가장 바깥 머리 면을 찾음
            if hit is None or th[i] > np.radians(85): continue                   # 정수리~옆 위쪽만 (아래쪽은 어깨에 맞았음)
            q_ = np.array(loc) + Uw[i] * (lay[i] * 0.6 + 0.0015 * s)
            d0 = np.linalg.norm(P[i] - C); d1 = np.linalg.norm(q_ - C)
            if d0 - 0.025 * s < d1 < d0: P[i] = q_                              # 안쪽으로만, 2.5cm 이내 (다른 곳에 맞으면 그대로)
    # 처음 방향: 아래로 흐르는 쪽 (정수리 근처는 바깥 수평 + 아래)
    hor = np.stack([np.sin(ph), np.cos(ph), np.zeros(n)], 1)
    fr = (np.cos(ph) < 0) & (th < np.radians(max(30, cfg.get("앞쪽뿌리", 22) + 4))) & ~isb                                                   # 앞쪽 뿌리: 옆으로만 (가르마에서 양옆으로)
    PART = cfg.get("가르마", 0.0) * s                                       # 가르마 자리(m, + = 인물 왼쪽(세상 +x)) — 비대칭 가르마 (사용자 2026-12-10 '가리마 비대칭으로 하고 곱게 빗으면')
    SGP = np.where(P[:, 0] - cx - PART >= 0, 1.0, -1.0)                   # 가르마 기준 어느 쪽으로 넘기는지
    hor[fr] = np.stack([SGP[fr], np.full(fr.sum(), 0.25), np.zeros(fr.sum())], 1)
    hor /= np.linalg.norm(hor, axis=1, keepdims=True)
    D = hor * 0.8 + np.array([0, 0, -1.0]) * 0.2
    D[isb] = hor[isb] * 0.7 + np.array([0, 0, -1.0]) * 0.3; D /= np.linalg.norm(D, axis=1, keepdims=True)
    if cfg.get("눕혀출발", cfg.get("전체면따라", False)):                 # 가닥이 머리 곡선을 따라 아래로 눕게 출발 (수평으로 바깥을 향해 출발하니 정수리 양옆이 후드처럼 부풀었음)
        nrm_ = (P - C) / (R[None, :] ** 2); nrm_ /= np.linalg.norm(nrm_, axis=1, keepdims=True)
        dn_ = np.array([0, 0, -1.0])[None, :] - nrm_ * (nrm_ @ np.array([0, 0, -1.0]))[:, None]
        ok_ = np.linalg.norm(dn_, axis=1) > 0.15                                   # 정수리 꼭대기는 원래 방향대로
        dn_[ok_] /= np.linalg.norm(dn_[ok_], axis=1, keepdims=True)
        keep_ = ~isb & ok_ & (np.cos(ph) > -0.2)                                  # 옆·뒤 뿌리만 (앞쪽까지 하니 얼굴 위로 흘러내렸음)
        D[keep_] = dn_[keep_] * 0.9 + hor[keep_] * 0.1; D /= np.linalg.norm(D, axis=1, keepdims=True)
        kb_ = isb & ok_                                                    # 앞머리도 이마 곡선을 따라 눕혀 출발 (위로 솟았다 내려오며 둔덕이 져 빛을 받아 주황 띠로 보였음)
        D[kb_] = dn_[kb_] * 0.85 + D[kb_] * 0.15; D /= np.linalg.norm(D, axis=1, keepdims=True)
    side_start = 0.5 * rx                                                  # 앞쪽 뿌리 가닥은 옆으로 이만큼 간 뒤에야 아래로
    # 끝 높이 (원래 키 기준 → 지금 크기)
    eb, es = cfg.get("뒤끝", 1.40), cfg.get("옆끝", 1.43)
    zend = zmin + (eb * (1 - np.abs(np.sin(ph))) + es * np.abs(np.sin(ph))) * s + rng.normal(0, 0.012 * cfg.get("끝고르기", 1.0), n) * s
    zend[isb] = cz + cfg.get("앞머리끝", 0.036) * s + rng.normal(0, 0.0025, nb) * s           # 눈썹 바로 위
    if cfg.get("앞머리이음"):                                             # 앞머리와 옆머리 잇기 (사용자 2026-12-01 '앞머리와 옆머리 어울리게'): 가운데는 짧게, 바깥으로 갈수록 길어져 관자놀이에서 옆머리와 이어짐(커튼 앞머리)
        dev = np.abs(np.angle(np.exp(1j * (ph[isb] - np.pi)))) / np.radians(cfg.get("앞머리폭", 55))   # 0 = 가운데, 1 = 앞머리 바깥 끝
        dev = np.clip((dev - cfg.get("앞머리눈폭", 0.55)) / (1 - cfg.get("앞머리눈폭", 0.55)), 0, 1)   # 눈 폭까지는 짧게, 그 바깥부터 길어짐 (안쪽부터 길어지니 눈을 가렸음)
        zend[isb] = cz + (cfg.get("앞머리끝", 0.036) - cfg.get("앞머리이음", 0.09) * dev ** 1.6) * s + rng.normal(0, 0.0025, nb) * s
        sgo = np.where(np.sin(ph[isb]) >= 0, 1.0, -1.0); out_ = np.stack([sgo, np.zeros(nb), np.zeros(nb)], 1)
        D[isb] = D[isb] + out_ * (0.25 * dev ** 1.2)[:, None]; D /= np.linalg.norm(D, axis=1, keepdims=True)   # 바깥 가닥은 옆으로 흘러 옆머리 쪽으로
    if cfg.get("앞머리방식") == "옆으로":                                 # 앞머리 없이 가르마에서 양옆으로 넘김 (5번: 이마 위 두피 덮개를 가리고 얼굴 옆을 감싸 볼 높이까지)
        sg = SGP[isb].copy()
        mid_ = np.abs(P[isb, 0] - cx - PART) < 0.25 * rx                              # 가르마 가운데 뿌리: 반은 반대쪽으로 건너가 틈을 덮음 (가운데 두피가 비쳤음)
        sg[mid_] = np.where(rng.random(mid_.sum()) < 0.5, 1.0, -1.0)
        hb_ = np.stack([sg, np.full(nb, cfg.get("앞머리뒤로", 0.15)), np.zeros(nb)], 1); hb_ /= np.linalg.norm(hb_, axis=1, keepdims=True)
        D[isb] = hb_ * 0.9 + np.array([0, 0, -1.0]) * 0.1; D /= np.linalg.norm(D, axis=1, keepdims=True)
        fr = fr | isb                                                      # 관자놀이를 지날 때까지는 옆으로 (얼굴 위로 흘러내리지 않게)
        zend[isb] = cz - cfg.get("옆머리끝", 0.07) * s + rng.normal(0, 0.01 * cfg.get("끝고르기", 1.0), nb) * s
    NS, ds = 90, 0.006 * s
    path = np.zeros((NS + 1, n, 3)); path[0] = P; alive = np.ones(n, bool)
    g = np.array([0, 0, -1.0])
    for t in range(NS):
        gw = np.where(fr & (np.abs(P[:, 0] - cx) < side_start + rx * 0.5), np.where(isb, cfg.get("앞머리내려앉음", 0.10), 0.10), 0.25)[:, None]   # 앞쪽 가닥은 옆으로 충분히 간 뒤 떨어짐
        if cfg.get("어깨뒤로"):                                            # 어깨 뒤로 쓸어 넘김 (사용자 2026-12-10 '머리도 어깨뒤쪽으로 쓸어넘기고'): 귀 아래에선 뒤로 당겨 어깨 뒤로 흐름
            gb_ = np.where(((P[:, 2] < cz - 0.06 * s) & (P[:, 1] < cy + cfg.get("뒤선", 0.6) * ry) & ((np.sign(P[:, 0] - cx) == np.sign(PART + 1e-9)) if cfg.get("어깨뒤쪽") == "가르마쪽" else True))[:, None], np.array([0, cfg["어깨뒤로"], -1.0]) / np.linalg.norm([0, cfg["어깨뒤로"], -1.0]), g)
            D = D * (1 - gw) + gb_ * gw
        else: D = D * (1 - gw) + g * gw
        D /= np.linalg.norm(D, axis=1, keepdims=True)
        Pn = P + D * ds * alive[:, None]
        # 부푼 두개골 밖으로
        q = (Pn - C) / Rl; rho = np.linalg.norm(q, axis=1)
        ins = (rho < 1.0) & ~(isb & (cfg.get("앞머리방식") == "옆으로")) & ~(bool(cfg.get("전체면따라", False)) & (Pn[:, 2] > cz - 0.06 * s))   # 전체면따라: 위쪽은 타원 대신 실제 머리 면 (타원이 정수리 양옆에서 머리보다 커 옆머리가 들떠 테두리처럼 보였음)   # 옆으로 넘기는 앞쪽 가닥은 타원 대신 실제 얼굴 면(아래 BVH)을 따라 — 타원을 따르면 옆에서 이마 앞으로 부풀었음
        Pn[ins] = C + (q[ins] / rho[ins, None]) * Rl[ins]
        # 몸(목·깃·어깨·얼굴) 밖으로 — 두개골 가운데보다 아래에서만
        low = np.where(alive & ((Pn[:, 2] < cz - 0.06 * s) | isb | bool(cfg.get("전체면따라", False))))[0]   # 전체면따라: 머리 위쪽도 실제 머리 면 위에 얹음 (바짝 붙이니 덮개 속으로 들어가 덮개가 드러났음)       # 앞머리는 이마를 따라 처음부터           # 목 높이부터 (위에서 밀면 뒤통수 위로 고리처럼 솟았음)
        off = cfg.get("몸띄움", 0.008) * s                                   # 몸·얼굴에서 띄우는 거리 (작을수록 붙음)
        offb = cfg.get("앞쪽띄움", 0.008) * s                               # 앞쪽 가닥은 두피에 더 붙게 (5번: 옆에서 앞쪽이 부풀었음)
        for i in low:
            loc, nor, _, dist = bvh.find_nearest(Vector(Pn[i]), 0.05 * s)
            if loc is None: continue
            dv = Pn[i] - np.array(loc); inside = dv @ np.array(nor) < 0
            o_ = offb if isb[i] else off
            if inside or dist < o_ + lay[i] * 0.5:
                nn = np.array(nor)
                Pn[i] = np.array(loc) + nn * (o_ + lay[i] * 0.5)
                if nn[2] > 0.55 and abs(Pn[i][0] - cx) > rx * 0.9 and not cfg.get("어깨뒤로") and cfg.get("어깨멈춤", True): alive[i] = False        # 옆: 어깨 위에 얹힘 → 멈춤
        if cfg.get("앞머리방식") == "옆으로":                             # 얼굴 앞(눈썹 아래·얼굴 폭 안·앞쪽)으로 흘러내리는 가닥은 얼굴 옆으로 비켜 감 (5번: 눈을 가렸음)
            fz_ = (isb | (fr if PART else isb)) & (Pn[:, 2] < cz + np.where(SGP == -np.sign(PART + 1e-9), cfg.get("이마선", 0.07), 0.07) * s) & (np.abs(Pn[:, 0] - cx) < 0.86 * rx) & (Pn[:, 1] < cy - 0.3 * ry)   # 눈썹 위 2.5cm 부터 (이마선: 가르마 반대쪽 넓은 쪽은 더 내려와 이마를 덮음) (앞머리를 눕히니 눈 위로 흘러내렸음)
            sgx = np.where(Pn[:, 0] >= cx, 1.0, -1.0); Pn[fz_, 0] = cx + sgx[fz_] * 0.86 * rx
        if cfg.get("귀뒤로"):                                              # 옆머리를 귀 뒤로 넘김 (사용자 2026-12-10 '옆머리카락을 귀가 보이게 뒤로 넘겨봐'): 귀 높이 띠에서 얼굴 옆 가닥을 귀 뒤(앞뒤 가운데 + 귀뒤로×반지름)로
            wz_ = np.clip((cz + cfg.get("귀뒤시작", 0.04) * s - Pn[:, 2]) / (0.05 * s), 0, 1) * (Pn[:, 2] > cz - 0.09 * s) * np.clip((np.abs(Pn[:, 0] - cx) - 0.45 * rx) / (0.2 * rx), 0, 1)   # 관자놀이부터 서서히 (한꺼번에 밀면 귀 위에 챙처럼 튀어나왔음)
            if cfg.get("귀뒤쪽") == "가르마쪽": wz_ = wz_ * (np.sign(Pn[:, 0] - cx) == np.sign(PART + 1e-9))   # 가르마 쪽만 귀 뒤로, 넓은 쪽은 얼굴을 감쌈 (사용자 2026-12-10 그림)
            yb_ = cy + cfg["귀뒤로"] * ry; Pn[:, 1] = Pn[:, 1] + wz_ * np.maximum(0, yb_ - Pn[:, 1])
        Pn[:, 2] = np.minimum(Pn[:, 2], P[:, 2] + (0.003 if t < 8 else 0.0005) * s)   # 머리카락은 위로 솟지 않음 (덮개에 밀려 뿔처럼 솟구쳤음) — 처음 몇 걸음만 넘어갈 만큼
        D = np.where(alive[:, None], (Pn - P) / np.maximum(np.linalg.norm(Pn - P, axis=1, keepdims=True), 1e-9), D)
        alive &= Pn[:, 2] > zend
        P = np.where(alive[:, None] | (Pn[:, 2] <= zend)[:, None], Pn, P)
        path[t + 1] = P
        if not alive.any(): path[t + 2:] = P; break
    # 가닥마다 실제 길이를 따라 고른 24점으로
    NP = 24; out = np.zeros((n, NP, 3))
    for i in range(n):
        pts = path[:, i]; seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); cum = np.r_[0, np.cumsum(seg)]
        if cum[-1] < 1e-6: out[i] = pts[0]; continue
        tt = np.linspace(0, cum[-1], NP)
        for c in range(3): out[i, :, c] = np.interp(tt, cum, pts[:, c])
    # 살짝 물결·흩어짐 (뿌리는 그대로)
    w = np.linspace(0, 1, NP)[None, :, None]
    FUZZ = float(cfg.get("잔털", 1.0))                                   # 가닥마다 제각각인 흔들림 (작을수록 단정)
    out += (rng.normal(0, 0.0015 * s, (n, 1, 3)) * w + np.sin(w * rng.uniform(4, 9, (n, 1, 1)) + rng.uniform(0, 6, (n, 1, 1))) * 0.0012 * s * w) * FUZZ
    # 정리 (사용자 2026-12-01 '5번은 머리카락을 좀 더 정리'): ① 결 다듬기 — 꺾인 곳을 펴서 매끈한 곡선으로(뿌리는 그대로)
    for _ in range(int(cfg.get("다듬기", 0))):
        out[:, 1:-1] = out[:, 1:-1] * 0.5 + (out[:, :-2] + out[:, 2:]) * 0.25
    # ② 덩어리로 모으기 — 뿌리가 가까운 가닥끼리(둘레·높이 칸) 평균 길을 따라가게(끝으로 갈수록) → 결이 살아 있는 다발
    CL = float(cfg.get("뭉침", 0.0))
    if CL > 0:
        key_ = (np.floor((ph + np.pi) / (2 * np.pi) * 60 + 0.5).astype(int) * 100 + np.floor(th / np.radians(6)).astype(int)) * 2 + (isb.astype(int) if not cfg.get("경계섞기") else 0)   # 경계섞기: 앞머리·옆머리를 같은 다발로
        uk, inv = np.unique(key_, return_inverse=True)
        mean_ = np.zeros((len(uk), NP, 3)); np.add.at(mean_, inv, out - out[:, :1]); cnt = np.bincount(inv, minlength=len(uk))[:, None, None]
        mean_ /= np.maximum(cnt, 1)
        wcl = (np.linspace(0, 1, NP) ** 1.2)[None, :, None] * CL
        out = out * (1 - wcl) + (out[:, :1] + mean_[inv]) * wcl
    WAVE = float(cfg.get("웨이브", 0.0))
    if WAVE > 0:                                                         # 웨이브(물결 머리): 가닥 방향에 수직으로 2.5~3.5번 굽이침, 끝으로 갈수록 크게, 이웃 가닥끼리 비슷하게(덩어리)
        dirs = out[:, -1] - out[:, 0]; dirs /= np.linalg.norm(dirs, axis=1, keepdims=True) + 1e-9
        n1 = np.cross(dirs, np.array([0, 0, 1.0])); bad = np.linalg.norm(n1, axis=1) < 1e-3; n1[bad] = np.array([1.0, 0, 0])
        n1 /= np.linalg.norm(n1, axis=1, keepdims=True); n2 = np.cross(dirs, n1)
        clump = np.floor((ph + np.pi) / (2 * np.pi) * 40 + 0.5)                  # 둘레 40 덩어리마다 같은 물결
        fq = 2.5 + (clump % 5) * 0.25; phs = clump * 1.7 + rng.normal(0, 0.3, n)
        ww = np.linspace(0, 1, NP)[None, :]; amp = WAVE * 0.009 * s * ww ** 0.8
        arg = 2 * np.pi * fq[:, None] * ww + phs[:, None]
        out += (np.sin(arg) * amp)[..., None] * n1[:, None, :] + (np.cos(arg) * amp * 0.6)[..., None] * n2[:, None, :]
    if cfg.get("앞머리방식") == "옆으로":                                 # 마지막으로 한 번 더 얼굴 비키기 (덩어리 모으기·다듬기·웨이브가 가닥을 다시 눈 위로 끌어왔음)
        fz_ = (isb | (fr if PART else isb))[:, None] & (out[..., 2] < cz + np.where(SGP == -np.sign(PART + 1e-9), cfg.get("이마선", 0.07), 0.07)[:, None] * s) & (np.abs(out[..., 0] - cx) < 0.86 * rx) & (out[..., 1] < cy - 0.3 * ry)
        sgx = np.where(out[..., 0] >= cx, 1.0, -1.0); out[..., 0] = np.where(fz_, cx + sgx * 0.86 * rx, out[..., 0])
    if cfg.get("귀뒤로"):                                                  # 다듬기·덩어리가 귀 앞으로 끌어온 가닥을 다시 귀 뒤로
        wz_ = np.clip((cz + cfg.get("귀뒤시작", 0.04) * s - out[..., 2]) / (0.05 * s), 0, 1) * (out[..., 2] > cz - 0.09 * s) * np.clip((np.abs(out[..., 0] - cx) - 0.45 * rx) / (0.2 * rx), 0, 1)
        if cfg.get("귀뒤쪽") == "가르마쪽": wz_ = wz_ * (np.sign(out[..., 0] - cx) == np.sign(PART + 1e-9))
        out[..., 1] = out[..., 1] + wz_ * np.maximum(0, cy + cfg["귀뒤로"] * ry - out[..., 1])
    CURL = cfg.get("앞머리컬", 0.0)
    if CURL > 0 and nb:                                                    # 앞머리 컬 (사용자 2026-12-10 '앞쪽 머리카락을 컬을 주고 이마 쪽에 붙여줘'): 끝 40% 를 이마 쪽(뒤 +y)으로 말아 올림, 반지름 CURL m
        bi_ = np.nonzero(isb & (out[:, -1, 1] < cy - 0.5 * ry) & (np.abs(out[:, -1, 0] - cx) < cfg.get("컬폭", 0.8) * rx))[0]; k0 = int(NP * 0.6); seg_ = np.linalg.norm(np.diff(out[bi_, k0:], axis=1), axis=2).sum(1)   # 이마 앞에서 끝나는 가닥만 (옆으로 넘어간 가닥까지 말면 머리 위에 고리가 생겼음), seg_ = 말리는 부분 길이
        T_ = out[bi_, k0] - out[bi_, k0 - 1]; T_ /= np.linalg.norm(T_, axis=1, keepdims=True) + 1e-9
        N_ = np.array([0, 1.0, 0])[None, :] - T_ * T_[:, 1:2]; N_ /= np.linalg.norm(N_, axis=1, keepdims=True) + 1e-9
        r_ = CURL * s * rng.uniform(0.8, 1.2, len(bi_)); u_ = np.linspace(0, 1, NP - k0)[None, :]
        a_ = u_ * (seg_ / r_)[:, None]; a_ = np.minimum(a_, np.pi * cfg.get("컬각도", 0.8))                                    # 길이만큼 돌되 한 바퀴 반은 넘지 않게
        out[bi_, k0:] = out[bi_, k0][:, None, :] + r_[:, None, None] * (np.sin(a_)[..., None] * T_[:, None, :] + (1 - np.cos(a_))[..., None] * N_[:, None, :])
    SQ = cfg.get("정수리누름", 0.0)
    if SQ > 0:                                                             # 정수리 가닥을 아래로 눌러 낮게 (위로 갈수록 더, 최대 SQ m)
        top_ = out[..., 2].max(); z0_ = top_ - 0.06 * s
        out[..., 2] -= np.clip((out[..., 2] - z0_) / (top_ - z0_), 0, 1) * SQ * s
    MAXOFF = cfg.get("최대띄움", 0.0)
    if MAXOFF > 0:                                                         # 정수리~귀 높이 가닥을 머리 면에서 최대 MAXOFF 안으로 끌어붙임 (사용자 '여기도 붙여서 뜨지 않게' — 3cm 까지 떠 있었음)
        ztop_ = out[..., 2].max(); flat = out.reshape(-1, 3); upz = ~np.repeat(isb, out.shape[1]) | (flat[:, 2] < cz + 0.03 * s); mv_ = 0   # 앞머리도 눈썹 아래로 내려간 부분(옆으로 흐른 커튼)은 붙임 — 옆에서 날개처럼 떠 있었음   # 높이 제한 없이 — 대신 아래로 갈수록 허용 거리가 서서히 커짐 (높이에서 뚝 끊으니 뒷머리에 층이 졌음)   # 앞머리는 빼고 (붙이면 관자놀이에 틈이 났음)   # 앞머리는 빼고 (납작해지고 덮개가 비쳤음)
        for k in np.where(upz)[0]:
            loc, nor, _, dist = bvh.find_nearest(Vector(flat[k]), 0.2 * s)
            lim_ = MAXOFF * s + max(0.0, (cz + 0.01 * s) - flat[k][2]) * 1.0       # 뒤통수 아래로 내려갈수록 1cm 당 1cm 씩 더 허용 (목 쪽으로 끌어당기니 그림자 띠가 졌음)
            if loc is not None and dist > lim_:
                dv = flat[k] - np.array(loc); flat[k] = np.array(loc) + dv / max(dist, 1e-9) * lim_; mv_ += 1
        out = flat.reshape(out.shape)
        for _ in range(2): out[:, 1:-1] = out[:, 1:-1] * 0.5 + (out[:, :-2] + out[:, 2:]) * 0.25    # 끌어붙인 뒤 꺾임 펴기
        print(f"  긴머리: 들뜬 점 {mv_}개를 머리 면 {MAXOFF * 1000:.0f}mm 안으로")
    # ③ 머리카락 곡선 만들기
    hc = bpy.data.hair_curves.new("LongHair"); hc.add_curves([NP] * n)
    hc.position_data.foreach_set("vector", out.reshape(-1).astype(np.float32))
    rad = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
    rr = (np.linspace(1.0, 0.25, NP)[None, :] * 0.00036 * s * rng.uniform(0.8, 1.2, (n, 1))).reshape(-1)
    rad.data.foreach_set("value", rr.astype(np.float32))
    ob = bpy.data.objects.new("LongHair", hc); bpy.context.scene.collection.objects.link(ob)
    hc.materials.append(_hair_mat(cfg))
    # ④ 머리뼈에 붙임
    hb = next((b for b in ("Head", "head", "Bip01 Head") if b in arm.pose.bones), None)
    if hb:
        ob.parent = arm; ob.parent_type = "BONE"; ob.parent_bone = hb
        bpy.context.view_layer.update(); ob.matrix_world = Matrix.Identity(4)
    HAIR_BASE[ob.name] = (out.copy(), rng.uniform(0, 6.28, n), ob.matrix_world.inverted().copy())
    if cfg.get("머리띠"):                                                  # 머리띠 (사용자 2026-12-01 '머리띠를 추가하는 것도 좋겠어'): 앞머리 뿌리 바로 뒤를 귀에서 귀까지, 머리카락 위에 얹힘
        mb = cfg["머리띠"]; BT_ = np.radians(mb.get("기울기", 28)); hw_ = mb.get("폭", 0.016) * s / 2; ht_ = mb.get("두께", 0.0035) * s / 2
        top_ = np.array([0, -np.sin(BT_), np.cos(BT_)]); sidev = np.array([1.0, 0, 0]); NU = 120
        ctr = []
        for u in np.linspace(-1, 1, NU):
            al = np.radians(mb.get("범위", 98)) * u; d_ = sidev * np.sin(al) + top_ * np.cos(al)
            p_ = C + R * d_                                                  # 두피 타원체 위 → 실제 머리 면 바깥(머리카락 위)으로
            loc_, nor_, _i, _d = bvh.ray_cast(Vector(C + d_ * 0.3 * s), Vector(-d_), 0.3 * s); hit = loc_
            if hit is not None: p_ = np.array(loc_)
            hair_ = out.reshape(-1, 3); dd_ = np.linalg.norm(hair_ - p_, axis=1); near_ = hair_[dd_ < 0.02 * s]
            lift_ = (np.linalg.norm(near_ - C, axis=1).max() - np.linalg.norm(p_ - C)) if len(near_) else 0.0
            ctr.append(p_ + d_ * (max(lift_, 0.0) * 0.6 + ht_ + 0.001 * s))
        ctr = np.array(ctr)
        for _ in range(4): ctr[1:-1] = ctr[1:-1] * 0.5 + (ctr[:-2] + ctr[2:]) * 0.25
        vs_, fs_ = [], []
        for i_ in range(NU):
            t_ = ctr[min(i_ + 1, NU - 1)] - ctr[max(i_ - 1, 0)]; t_ /= np.linalg.norm(t_); nn_ = ctr[i_] - C; nn_ -= t_ * (nn_ @ t_); nn_ /= np.linalg.norm(nn_)
            w_ = np.cross(t_, nn_); taper = 1.0 - 0.35 * abs(np.linspace(-1, 1, NU)[i_]) ** 3   # 귀 쪽 끝은 조금 가늘게
            for sw, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1)): vs_.append(ctr[i_] + w_ * sw * hw_ * taper + nn_ * sn * ht_)
        for i_ in range(NU - 1):
            for k_ in range(4): a0 = i_ * 4 + k_; b0 = i_ * 4 + (k_ + 1) % 4; fs_.append((a0, b0, b0 + 4, a0 + 4))
        fs_.append((0, 3, 2, 1)); e0 = (NU - 1) * 4; fs_.append((e0, e0 + 1, e0 + 2, e0 + 3))
        mme = bpy.data.meshes.new("Headband"); mme.from_pydata([tuple(v_) for v_ in vs_], [], fs_); mme.update()
        bo_ = bpy.data.objects.new("Headband", mme); bpy.context.scene.collection.objects.link(bo_)
        bv_ = bo_.modifiers.new("b", "BEVEL"); bv_.width = ht_ * 0.8; bv_.segments = 3; bo_.modifiers.new("s", "SUBSURF").levels = 1
        for pg_ in mme.polygons: pg_.use_smooth = True
        mm_ = bpy.data.materials.new("Headband"); mm_.use_nodes = True; bb_ = mm_.node_tree.nodes["Principled BSDF"]
        bb_.inputs["Base Color"].default_value = (*mb.get("색", (0.02, 0.32, 0.30)), 1); bb_.inputs["Roughness"].default_value = mb.get("거칠기", 0.38)
        if "Sheen Weight" in bb_.inputs: bb_.inputs["Sheen Weight"].default_value = 0.4                     # 천(새틴) 느낌
        mme.materials.append(mm_)
        if hb:
            bo_.parent = arm; bo_.parent_type = "BONE"; bo_.parent_bone = hb
            bpy.context.view_layer.update(); bo_.matrix_world = Matrix.Identity(4); bpy.context.view_layer.update()
        print(f"  머리띠: 폭 {hw_ * 2000:.0f}mm, 색 {mb.get('색', (0.02, 0.32, 0.30))}")
    print(f"  긴머리: 가닥 {n}개 (뿌리→끝 {NP}점), 머리뼈 {hb}")
    return ob


def _combed_hair(glb, cfg, bvh, V, C, R, s, zt, zmin, arm, seed=3):
    """빗은 긴 생머리 (사용자 2026-12-10 참고 시트 '단정한 롱 헤어': 한쪽 가르마, 앞머리 없이 이마가 드러나고 넓은 쪽이 이마 바깥을 비스듬히 덮음,
       가르마 쪽은 귀 뒤로 넘겨 귀·볼이 보이고, 반대쪽은 귀를 덮고 어깨 앞으로 흘러내림, 뒤는 등 가운데까지·끝은 층지게)
       가닥마다 뿌리에서 한 걸음(5mm)씩: 정수리에선 가르마에서 멀어지는 쪽으로 머리 면을 따라 빗기고 → 귀 높이부터 아래로 늘어짐.
       지키는 것: ① 이마 선(가운데는 머리선, 바깥으로 갈수록 눈썹 쪽으로 내려옴) ② 옆얼굴 선(볼이 보이게 귀 앞까지만, 넘기는 쪽은 귀 뒤)
       ③ 몸(목·어깨·가슴·등) 밖으로, 어깨 위에 얹히면 앞이나 뒤로 미끄러져 내려감(옆으로 벌어지지 않게 폭 제한)"""
    import hashlib, time
    cx, cy, cz = C; t0 = time.time()
    key = hashlib.md5((json.dumps(cfg, sort_keys=True, ensure_ascii=False) + str(os.path.getmtime(globals()["__file__"]) if "__file__" in globals() else 0)
                       + f"{len(V)}{V.sum():.4f}{seed}").encode()).hexdigest()[:12]
    cache = os.path.splitext(glb)[0] + f".긴머리캐시_{key}.npz"
    # ── 얼굴 치수 재기 ──
    band = V[(V[:, 2] > zt - 0.21 * s) & (V[:, 2] < zt - 0.08 * s)]
    eL, eR = band[band[:, 0].argmax()], band[band[:, 0].argmin()]
    ear_x = (eL[0] - eR[0]) / 2; ear_y = (eL[1] + eR[1]) / 2; ear_z = (eL[2] + eR[2]) / 2
    def top_at(x, y):                                                      # 그 자리 몸 겉면 높이 (위에서 아래로 쏨)
        loc, *_ = bvh.ray_cast(Vector((x, y, zt + 0.1)), Vector((0, 0, -1)), 2.0); return loc.z if loc is not None else -1.0
    ys = np.linspace(ear_y - 0.12 * s, ear_y + 0.12 * s, 25); hs = np.array([max(top_at(cx + 0.13 * s, y_), top_at(cx - 0.13 * s, y_)) for y_ in ys])
    sh_z = float(hs.max()); sh_y = float(ys[hs.argmax()])                # 어깨 마루 높이·앞뒤 자리
    z_brow = ear_z + cfg.get("눈썹높이", 0.040) * s; z_jaw = ear_z - 0.075 * s
    wf = cfg.get("이마폭", 0.80) * ear_x                                    # 이마 가운데에서 이만큼까지는 얼굴 (그 바깥은 머리카락이 내려올 수 있음)
    xp = cx + cfg.get("가르마", 0.02) * s; side_tuck = 1.0 if xp >= cx else -1.0     # 가르마 쪽 = 귀 뒤로 넘기는 쪽
    print(f"  빗은머리: 귀 x±{ear_x:.3f} y{ear_y:.3f} z{ear_z:.3f} · 눈썹 z{z_brow:.3f} · 턱각 z{z_jaw:.3f} · 어깨 z{sh_z:.3f} y{sh_y:.3f} · 정수리 z{zt:.3f} · 가르마 x{xp:.3f}")
    if os.path.exists(cache):
        out = np.load(cache)["out"]; n, NP = out.shape[:2]; print(f"  빗은머리: 저장해 둔 가닥 {n}개 불러옴")
    else:
        rng = np.random.default_rng(seed)
        # ── 뿌리: 머리선 안쪽 두피 (뒤 100°·옆 78°·앞 '머리선각') ──
        N0 = int(cfg.get("가닥", 30000)) * 3
        k = np.arange(N0) + 0.5; th = np.arccos(1 - 2 * k / N0); ph = (np.pi * (1 + 5 ** 0.5) * k) % (2 * np.pi) - np.pi     # ph 0 = 뒤, ±π = 앞
        bk = np.cos(ph); FL = cfg.get("머리선각", 52)
        thmax = np.radians(np.where(bk >= 0, 80 + 20 * bk, 80 - (80 - FL) * bk * bk))
        keep = th < thmax; th, ph, thmax = th[keep], ph[keep], thmax[keep]
        pw = 1.0 + cfg.get("이마선숱", 2.5) * (np.cos(ph) < -0.2) * np.clip(1 - (thmax - th) / np.radians(22), 0, 1); pw /= pw.sum()   # 이마선 가까이는 숱을 더 (두피 비침 막기)
        sel = rng.choice(len(th), min(len(th), int(cfg.get("가닥", 30000))), replace=False, p=pw); th, ph = th[sel], ph[sel]; n = len(th)
        U = np.stack([np.sin(th) * np.sin(ph), np.sin(th) * np.cos(ph), np.cos(th)], 1); Uw = U * R[None, :]; Uw /= np.linalg.norm(Uw, axis=1, keepdims=True)
        P = np.zeros((n, 3)); ok = np.ones(n, bool)
        for i in range(n):
            loc, *_ = bvh.ray_cast(Vector(C + Uw[i] * 0.3 * s), Vector(-Uw[i]), 0.3 * s)
            if loc is None: ok[i] = False
            else: P[i] = np.array(loc) + Uw[i] * 0.0008 * s
        P, th, ph = P[ok], th[ok], ph[ok]; n = len(P)
        z_hl = float(P[(np.abs(P[:, 0] - cx) < 0.02 * s) & (P[:, 1] < cy)][:, 2].min())          # 이마 가운데 머리선 높이
        yA = float(P[np.abs(P[:, 0] - xp) < 0.01 * s][:, 1].min()); yB = cy + cfg.get("가르마끝", 0.35) * R[1]   # 가르마 선: 앞 머리선 ~ 정수리 뒤
        lay = rng.uniform(0.0, 1.0, n) ** 1.5 * cfg.get("두께", 0.022) * s + 0.003 * s        # 가닥마다 두피에서 뜬 층 (대부분 얇고 몇 가닥만 두껍게)
        side0 = np.where(P[:, 0] >= xp, 1.0, -1.0)                                           # 가르마 어느 쪽 뿌리인지
        # 끝 높이: 뒤 가운데가 가장 길고(등 가운데), 옆·앞은 가슴 위. 층지게 들쭉날쭉 + 일부는 더 짧게
        zb, zs_ = sh_z - cfg.get("뒤길이", 0.20) * s, sh_z - cfg.get("옆길이", 0.15) * s
        zend = zb + (zs_ - zb) * np.abs(np.sin(ph)) ** 1.5 + rng.normal(0, 0.012 * s, n) + np.where(rng.random(n) < 0.3, rng.uniform(0, cfg.get("층", 0.12) * s, n), 0)
        fan = rng.uniform(-0.05, 1.0, n) * cfg.get("퍼짐", 0.30); xback = cfg.get("뒤폭", 0.150) * s; xfront = cfg.get("앞폭", 0.125) * s
        VOL = cfg.get("볼륨", 0.0) * s; vy_ = cy + cfg.get("볼륨자리", 0.035) * s
        NS = 190; ds = 0.005 * s; g = np.array([0, 0, -1.0])
        path = np.zeros((NS + 1, n, 3)); path[0] = P; alive = np.ones(n, bool)
        D = np.zeros((n, 3)); D[:, 2] = -1; z_stick = ear_z + 0.045 * s; xmax = ear_x + cfg.get("폭여유", 0.030) * s
        BT = cfg.get("뒤로빗기", 0.35); FC = cfg.get("이마덮기", 0.015) * s; TK = cfg.get("귀뒤", 0.022) * s; SB = cfg.get("귀앞", 0.030) * s; TP = cfg.get("관자", 0.050) * s
        for t in range(NS):
            idx = np.nonzero(alive)[0]
            if not len(idx): path[t + 1:] = P; break
            p = P[idx]; dx = p[:, 0] - cx
            # 빗는 방향: 가르마 선에서 멀어지는 수평 방향 (+ 앞쪽 가닥은 조금 뒤로)
            h = np.stack([p[:, 0] - xp, p[:, 1] - np.clip(p[:, 1], yA, yB), np.zeros(len(idx))], 1); hn = np.linalg.norm(h, axis=1)
            tiny = hn < 0.004 * s; h[tiny] = np.stack([side0[idx][tiny], np.zeros(tiny.sum()), np.zeros(tiny.sum())], 1); hn[tiny] = 1
            h /= hn[:, None]; h[:, 1] += BT * (p[:, 1] < cy); h /= np.linalg.norm(h, axis=1, keepdims=True)
            a = np.clip((p[:, 2] - z_stick) / (0.05 * s), 0, 1) * cfg.get("빗는힘", 0.72)                         # 정수리 쪽일수록 빗는 방향, 아래는 그냥 늘어짐
            inF = (p[:, 1] < ear_y - 0.03 * s) & (np.abs(dx) < wf) & (p[:, 2] < z_hl + 0.03 * s)   # 이마 위를 지나는 동안은 옆으로 계속
            a = np.where(inF, np.maximum(a, 0.8), a)
            w = h * a[:, None] + g[None, :] * (1 - a)[:, None]
            tz_ = (np.where(dx >= 0, 1.0, -1.0) == side_tuck) & (np.abs(dx) > wf * 0.7) & (p[:, 2] > ear_z - 0.01 * s) & (p[:, 2] < z_brow + 0.06 * s) & (p[:, 1] < ear_y + TK)
            w[:, 1] += np.where(tz_, cfg.get("넘기는힘", 1.1), 0.0)                              # 넘기는 쪽 관자놀이 머리는 귀 위를 지나 뒤로 비스듬히
            w /= np.linalg.norm(w, axis=1, keepdims=True)
            d = D[idx] * 0.45 + w * 0.55; d /= np.linalg.norm(d, axis=1, keepdims=True)
            pn = p + d * ds; dxn = pn[:, 0] - cx; sd = np.where(dxn >= 0, 1.0, -1.0)
            # ① 이마 선: 가운데는 머리선, 바깥으로 갈수록 눈썹 위(FC)까지 내려옴
            mF = (pn[:, 1] < ear_y - 0.03 * s) & (np.abs(dxn) < wf)
            zlim = z_hl - (z_hl - z_brow - FC) * np.clip(np.abs(dxn) / wf, 0, 1) ** 1.6
            pn[:, 2] = np.where(mF, np.maximum(pn[:, 2], zlim), pn[:, 2])
            # ② 옆얼굴 선: 눈썹~턱각 높이에서 귀 앞(SB)·관자놀이(TP)까지만 앞으로, 넘기는 쪽은 귀 뒤(TK)
            u = np.clip((pn[:, 2] - (ear_z + 0.03 * s)) / (0.04 * s), 0, 1)                   # 0 = 귀 높이, 1 = 관자놀이 높이
            ycov = ear_y - (SB + (TP - SB) * u); ytuck = np.where(pn[:, 2] < ear_z + 0.04 * s, np.minimum(ear_y + TK, pn[:, 1] + 1.2 * ds), -9.0)   # 귀 높이부터만, 한 걸음씩 뒤로
            ymin = np.where(sd == side_tuck, ytuck, ycov)
            mS = (np.abs(dxn) >= wf * 0.85) & (pn[:, 2] > z_jaw) & (pn[:, 2] < z_brow + 0.045 * s)
            pn[:, 1] = np.where(mS, np.maximum(pn[:, 1], ymin), pn[:, 1])
            # ③ 몸 밖으로 (정수리~귀 위는 머리 면에 붙여 빗고, 그 아래는 밀어내기만)
            for j, i in enumerate(idx):
                loc, nor, _, dist = bvh.find_nearest(Vector(pn[j]), 0.10 * s)
                if loc is None: continue
                nn = np.array(nor); dv = pn[j] - np.array(loc); inside = dv @ nn < 0
                off = min(lay[i] * (0.25 + 0.75 * min(1.0, max(0.0, (z_stick + 0.04 * s - pn[j][2]) / (0.07 * s)))), 0.0008 * s + t * 0.0012 * s)   # 정수리에선 층을 얇게(삐죽 가닥 막기)                                # 뿌리에서 서서히 제 층으로
                off += VOL * min(1.0, t / 30.0) * np.exp(-((pn[j][1] - vy_) ** 2 + (pn[j][0] - cx) ** 2) / (0.085 * s) ** 2)   # 정수리 뒤쪽 볼륨 (앞보다 뒤가 높게)
                if pn[j][2] > z_stick: pn[j] = np.array(loc) + nn * off      # 붙여 빗기
                elif inside or dist < off + 0.003 * s: pn[j] = np.array(loc) + nn * (off + 0.003 * s)
            low = pn[:, 2] < z_jaw
            pn[:, 0] += np.where(low, sd * fan[idx] * ds, 0)                                  # 턱 아래로는 조금씩 부채처럼 퍼짐 (어깨 폭 안에서)
            xm_ = np.where(pn[:, 1] > sh_y, xback, xfront) * np.clip((z_jaw - pn[:, 2]) / (0.10 * s), 0, 1) + xmax * (1 - np.clip((z_jaw - pn[:, 2]) / (0.10 * s), 0, 1))
            pn[:, 0] = np.where(low, cx + np.clip(pn[:, 0] - cx, -xm_, xm_), pn[:, 0])       # 턱 아래로는 옆으로 벌어지지 않게
            stuck = low & (p[:, 2] - pn[:, 2] < 0.2 * ds)                                       # 어깨 위에 얹힘 → 앞이나 뒤로 미끄러짐
            pn[:, 1] += np.where(stuck, np.where(p[:, 1] < sh_y + cfg.get("앞뒤가름", 0.0) * s, -1.0, 1.0) * ds * 0.9, 0)
            pn[:, 2] = np.minimum(pn[:, 2], p[:, 2] + 0.0008 * s)                               # 위로 솟지 않음
            mv = pn - p; ml = np.linalg.norm(mv, axis=1, keepdims=True); D[idx] = np.where(ml > 1e-9, mv / np.maximum(ml, 1e-9), D[idx])
            P[idx] = pn; alive[idx] = pn[:, 2] > zend[idx]; path[t + 1] = P
        NP = 32; out = np.zeros((n, NP, 3))
        for i in range(n):
            pts = path[:, i]; seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); cum = np.r_[0, np.cumsum(seg)]
            if cum[-1] < 1e-6: out[i] = pts[0]; continue
            tt = np.linspace(0, cum[-1], NP) ** 1.0
            for c in range(3): out[i, :, c] = np.interp(tt, cum, pts[:, c])
        for _ in range(int(cfg.get("다듬기", 4))): out[:, 1:-1] = out[:, 1:-1] * 0.5 + (out[:, :-2] + out[:, 2:]) * 0.25
        wv = np.linspace(0, 1, NP)[None, :, None]
        out += rng.normal(0, 0.0012 * s, (n, 1, 3)) * wv * cfg.get("잔털", 0.5)
        K = int(cfg.get("옆잔머리", 0))                                       # 애교머리 (사용자 2026-12-10 '짧은 머리는 얼굴에 붙이지 말고 애교머리로'):
        if K > 0:                                                             #   관자놀이 머리선에서 귀 앞으로 가는 몇 가닥 묶음이 얼굴에서 살짝 떠서 늘어지고, 끝은 얼굴 쪽으로 살짝 휨
            sw = np.zeros((K, NP, 3)); good = np.ones(K, bool); nc = int(cfg.get("애교묶음", 3))
            cl = {sd: [(ear_y - rng.uniform(0.022, 0.045) * s, rng.uniform(0.0, 1.0)) for _ in range(nc)] for sd in (-1.0, 1.0)}
            for i in range(K):
                sd = 1.0 if i % 2 else -1.0; yc, ph_ = cl[sd][rng.integers(nc)]
                y0 = yc + rng.normal(0, 0.0025 * s); z0 = z_brow + rng.uniform(0.025, 0.05) * s
                z1 = ear_z - (cfg.get("애교길이", 0.055) + rng.normal(0, 0.008)) * s; gap = (cfg.get("애교뜸", 0.008) + rng.normal(0, 0.002)) * s
                for k, tk in enumerate(np.linspace(0, 1, NP)):
                    z = z0 + (z1 - z0) * tk; y = y0 - 0.008 * s * np.sin(np.pi * 0.5 * tk) * (0.5 + ph_)          # 끝으로 갈수록 살짝 앞으로
                    loc, *_ = bvh.ray_cast(Vector((cx + sd * 0.25, y, z)), Vector((-sd, 0, 0)), 0.3)
                    if loc is None: good[i] = False; break
                    off = 0.001 * s + gap * np.sin(np.pi * min(1.0, tk / 0.7) * 0.5) - 0.004 * s * max(0.0, tk - 0.75) / 0.25   # 뿌리는 붙고, 가운데는 뜨고, 끝은 안쪽으로 휨
                    sw[i, k] = (loc.x + sd * max(off, 0.0015 * s), y, z)
            sw = sw[good]
            for _ in range(4): sw[:, 1:-1] = sw[:, 1:-1] * 0.5 + (sw[:, :-2] + sw[:, 2:]) * 0.25
            out = np.concatenate([out, sw]); n = len(out); print(f"  빗은머리: 애교머리 {len(sw)}개")
        LS = int(cfg.get("옆긴머리", 0))                                      # 넓은 쪽 얼굴 옆 긴 머리 (사용자 2026-12-10 '여기 부분 긴 머리 추가': 관자놀이~볼 옆 맨살 자리)
        if LS > 0:                                                            #   관자놀이 머리선에서 얼굴 옆면을 따라 수직으로 내려와 턱 아래로는 그대로 가슴까지
            sdp = 1.0 if side_tuck < 0 else -1.0; ls = np.zeros((LS, NP, 3)); ok_ = np.ones(LS, bool)
            for i in range(LS):
                yr = ear_y - rng.uniform(0.020, 0.048) * s; z0 = z_brow + rng.uniform(0.025, 0.06) * s
                z1 = sh_z - cfg.get("옆길이", 0.15) * s + rng.normal(0, 0.012 * s); xr = None
                for k_, tk in enumerate(np.linspace(0, 1, NP)):
                    z = z0 + (z1 - z0) * tk ** 1.3; y = yr + 0.01 * s * tk
                    hit, *_ = bvh.ray_cast(Vector((cx + sdp * 0.3, y, z)), Vector((-sdp, 0, 0)), 0.3)
                    xs = cx + sdp * 0.03 * s if hit is None else hit.x
                    x = xs + sdp * rng.uniform(0.0015, 0.004) * s if xr is None else (max(xr, xs + sdp * 0.0015 * s) if sdp > 0 else min(xr, xs - 0.0015 * s))
                    if z < z_jaw - 0.02 * s and xr is not None:                # 턱 아래: 옆으로 더 벌어지지 않고, 몸(어깨·가슴)에 닿으면 앞으로 비켜 내려감
                        x = xr; fh, *_ = bvh.ray_cast(Vector((x, cy - 0.4, z)), Vector((0, 1, 0)), 0.8)
                        if fh is not None and fh.y < y + 0.002 * s: y = fh.y - 0.002 * s
                    ls[i, k_] = (x, y, z); xr = x
            for _ in range(4): ls[:, 1:-1] = ls[:, 1:-1] * 0.5 + (ls[:, :-2] + ls[:, 2:]) * 0.25
            out = np.concatenate([out, ls]); n = len(out); print(f"  빗은머리: 옆 긴머리 {LS}개")
        G = int(cfg.get("가르마옆잔머리", 0))                                 # 가르마 바로 옆 이마선 잔머리 (사용자 2026-12-10 '여기 부분에 잔머리 추가' — 가르마에서 넓은 쪽으로 빗긴 머리 밑에 두피가 붉게 비침):
        if G > 0:                                                             #   그 자리 두피에 뿌리를 두고 빗는 쪽(가르마 반대·조금 아래)으로 두피에 붙어 누운 2~4cm 머리
            r0 = out[:, 0]; cand = np.nonzero((r0[:, 0] - xp > -0.003 * s) & (r0[:, 0] - xp < 0.030 * s) & (r0[:, 1] < cy - 0.1 * R[1]) & (r0[:, 2] > z_hl + 0.008 * s))[0]   # 가르마 바로 옆, 이마선보다 위만
            gs = np.zeros((G, NP, 3)); ok_ = np.ones(G, bool); sdp = 1.0 if xp >= cx else -1.0             # 가르마에서 멀어지는 쪽(빗는 결과 같게)
            for i in range(G):
                p0 = out[rng.choice(cand), 0] + rng.normal(0, 0.003 * s, 3); Lg = rng.uniform(0.015, 0.035) * s
                d0 = np.array([sdp, rng.uniform(0.3, 0.8), -rng.uniform(0.05, 0.25)]); q = p0.copy()
                for k in range(NP):
                    loc, nor, _, _ = bvh.find_nearest(Vector(q), 0.1 * s)
                    if loc is None: ok_[i] = False; break
                    nn = np.array(nor); gs[i, k] = np.array(loc) + nn * (0.0009 * s + 0.0004 * s * k / NP)
                    t_ = d0 - nn * (d0 @ nn); t_ /= np.linalg.norm(t_) + 1e-9; q = gs[i, k] + t_ * Lg / (NP - 1)
            gs = gs[ok_]; out = np.concatenate([out, gs]); n = len(out); print(f"  빗은머리: 가르마 옆 잔머리 {len(gs)}개")
        M = int(cfg.get("짧은머리", 14000))                                    # 빈 곳 메우는 짧은 머리카락 (사용자 2026-12-10 '빈곳은 짧은 머리카락으로 보완, 특히 앞머리 이마쪽')
        if M > 0:                                                             # 긴 가닥의 뿌리 쪽 2~6cm 만 베껴 뿌리를 2~3mm 옮겨 심음 → 같은 결로 두피에 붙어 누움. 이마·가르마 근처에 더 많이
            r0 = out[:, 0]; pw = 1.0 + 3.0 * (r0[:, 1] < cy - 0.25 * R[1]) + 3.0 * (np.abs(r0[:, 0] - xp) < 0.02 * s) + 2.0 * (np.abs(r0[:, 0] - cx) > 0.8 * ear_x) * (r0[:, 1] < ear_y) \
                 + cfg.get("가르마옆숱", 0.0) * (r0[:, 0] - xp > -0.004 * s) * (r0[:, 0] - xp < 0.05 * s) * (r0[:, 1] < cy)   # 가르마 바로 옆(넓은 쪽) 앞부분 잔머리 (사용자 2026-12-10 '여기 부분에 잔머리 추가')
            pick = rng.choice(n, M, p=pw / pw.sum()); L = rng.uniform(0.02, 0.06, M) * s
            seg = np.linalg.norm(np.diff(out[pick], axis=1), axis=2); cum = np.concatenate([np.zeros((M, 1)), np.cumsum(seg, 1)], 1)
            sh_ = np.zeros((M, NP, 3)); tt = np.linspace(0, 1, NP)
            for i in range(M):
                for c in range(3): sh_[i, :, c] = np.interp(tt * min(L[i], cum[i, -1]), cum[i], out[pick[i], :, c])
            un = r0[pick] - C[None, :]; un /= np.linalg.norm(un, axis=1, keepdims=True)
            jit = rng.normal(0, 0.0028 * s, (M, 3)); jit -= un * (jit * un).sum(1, keepdims=True)          # 두피 면을 따라서만 옮김
            sh_ += (jit + un * 0.0006 * s)[:, None, :]
            out = np.concatenate([out, sh_]); n = len(out)
        tmp = cache + f".{os.getpid()}.npz"; np.savez_compressed(tmp, out=out.astype(np.float32)); os.replace(tmp, cache)
        print(f"  빗은머리: 가닥 {n}개 만듦 ({time.time() - t0:.0f}초)")
    rng = np.random.default_rng(seed + 1)                                    # 굵기·펄럭임은 늘 같은 난수로 (나눠 찍어도 같은 머리)
    hc = bpy.data.hair_curves.new("LongHair"); hc.add_curves([NP] * n)
    hc.position_data.foreach_set("vector", out.reshape(-1).astype(np.float32))
    rad = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
    rr = (np.linspace(1.0, 0.25, NP)[None, :] * cfg.get("굵기", 0.00045) * s * rng.uniform(0.8, 1.2, (n, 1))).reshape(-1)
    rad.data.foreach_set("value", rr.astype(np.float32))
    ob = bpy.data.objects.new("LongHair", hc); bpy.context.scene.collection.objects.link(ob)
    hc.materials.append(_hair_mat(cfg))
    hb = next((b for b in ("Head", "head", "Bip01 Head") if b in arm.pose.bones), None)
    if hb:
        ob.parent = arm; ob.parent_type = "BONE"; ob.parent_bone = hb
        bpy.context.view_layer.update(); ob.matrix_world = Matrix.Identity(4)
    HAIR_BASE[ob.name] = (out.astype(np.float64), rng.uniform(0, 6.28, n), ob.matrix_world.inverted().copy())
    if cfg.get("리본"): add_ribbon(cfg, bvh, C, R, s, arm)
    return ob


def add_ribbon(cfg, bvh, C, R, s, arm):
    """뒤통수 위쪽 나비 리본 (사용자 2026-12-10 '머리 뒤쪽 상단에 나비 리본을 추가'): 날개 고리 둘 + 가운데 매듭 + 아래로 늘어진 꼬리 둘(끝 V 자).
       띠를 길 따라 만들고 두께·부드럽게(Solidify·Subdivision), 새틴 재질, 머리뼈에 붙임. 설정 "리본": true 또는 {"색": [r,g,b], "크기": 1.0, "높이": 0.55}"""
    rc = cfg["리본"] if isinstance(cfg.get("리본"), dict) else {}
    k = rc.get("크기", 1.0) * s; col = rc.get("색", [0.010, 0.014, 0.055])
    d = np.array([0.0, 1.0, rc.get("높이", 0.55)]); d /= np.linalg.norm(d)
    loc, nor, *_ = bvh.ray_cast(Vector(C + d * 0.4 * s), Vector(-d), 0.4 * s)
    n_ = np.array(nor); u_ = np.array([1.0, 0, 0]); u_ -= n_ * (u_ @ n_); u_ /= np.linalg.norm(u_); v_ = np.cross(u_, n_)   # u_ = 옆, v_ = 위, n_ = 바깥
    o_ = np.array(loc) + n_ * rc.get("띄움", 0.022) * s
    def L(a, b, c): return o_ + u_ * a + v_ * b + n_ * c
    W = rc.get("리본폭", 0.030) * k; Lw = 0.050 * k; Dw = 0.011 * k
    strips = []                                                            # (길 점들, 폭 방향들, 폭들, 닫힘)
    for sd in (-1, 1):                                                     # 날개: 가운데에서 옆으로 나갔다 돌아오는 납작한 고리 (뒤에서 보면 띠 겉면이 보임), 바깥쪽이 넓게
        t = np.linspace(0, 2 * np.pi, 48)[:-1]; e = (1 - np.cos(t)) / 2
        pts = np.array([L(sd * (0.005 * k + Lw * ee), -0.006 * k * ee * np.sin(tt), Dw * (1 + np.sin(tt)) * (0.4 + 0.6 * ee)) for tt, ee in zip(t, e)])
        strips.append((pts, [v_] * len(t), W * (0.45 + 0.75 * e), True))
    for sd in (-1, 1):                                                     # 꼬리: 매듭에서 아래로 조금씩 벌어지며 늘어짐
        t = np.linspace(0, 1, 20); dr = np.array([sd * 0.30, -1.0]); dr /= np.linalg.norm(dr)
        pts = np.array([L(sd * 0.004 * k + dr[0] * 0.085 * k * tt, dr[1] * 0.085 * k * tt, 0.008 * k * (1 - tt) + 0.003 * k * np.sin(np.pi * tt)) for tt in t])
        wd = np.cross(n_, pts[-1] - pts[0]); wd /= np.linalg.norm(wd)
        strips.append((pts, [wd] * len(t), W * (0.55 + 0.25 * t), False))
    t = np.linspace(0, 2 * np.pi, 24)[:-1]                                # 매듭: 가운데를 감는 띠 (폭은 옆 방향)
    strips.append((np.array([L(0.0, 0.009 * k * np.cos(tt), 0.010 * k + 0.008 * k * np.sin(tt)) for tt in t]), [u_] * len(t), np.full(len(t), W * 0.5), True))
    V_, F_ = [], []
    for pts, wd, ws, closed in strips:
        b0 = len(V_); m = len(pts)
        for p_, w_, ww in zip(pts, wd, ws): V_ += [p_ - w_ * ww / 2, p_ + w_ * ww / 2]
        for i in range(m if closed else m - 1):
            j = (i + 1) % m; F_.append((b0 + 2 * i, b0 + 2 * j, b0 + 2 * j + 1, b0 + 2 * i + 1))
        if not closed:                                                     # 꼬리 끝 V 자로 자름
            V_[b0 + 2 * (m - 1)] = V_[b0 + 2 * (m - 1)] - v_ * 0.012 * k; V_[b0 + 2 * (m - 1) + 1] = V_[b0 + 2 * (m - 1) + 1] - v_ * 0.012 * k
            V_.append(pts[-1] + 0.0); F_.append((b0 + 2 * (m - 1), b0 + 2 * (m - 1) + 1, len(V_) - 1))
    me = bpy.data.meshes.new("Ribbon"); me.from_pydata([tuple(x) for x in V_], [], F_); me.update()
    ob = bpy.data.objects.new("Ribbon", me); bpy.context.scene.collection.objects.link(ob)
    sm = ob.modifiers.new("두께", "SOLIDIFY"); sm.thickness = 0.0010 * s; sm.offset = 0
    sb = ob.modifiers.new("부드럽게", "SUBSURF"); sb.levels = sb.render_levels = 2
    for pl in me.polygons: pl.use_smooth = True
    mt = bpy.data.materials.new("Ribbon"); mt.use_nodes = True; b_ = mt.node_tree.nodes["Principled BSDF"]
    b_.inputs["Base Color"].default_value = (*col, 1); b_.inputs["Roughness"].default_value = 0.32
    if "Anisotropic" in b_.inputs: b_.inputs["Anisotropic"].default_value = 0.6
    me.materials.append(mt)
    hb = next((b for b in ("Head", "head", "Bip01 Head") if b in arm.pose.bones), None)
    if hb:
        ob.parent = arm; ob.parent_type = "BONE"; ob.parent_bone = hb
        bpy.context.view_layer.update(); ob.matrix_world = Matrix.Identity(4)
    print(f"  리본: 뒤통수 {np.round(o_, 3)} 크기 {rc.get('크기', 1.0)}")
    return ob

HAIR_BASE = {}


def fade_cap(objs, edge=0.014):
    """두피 덮개(머리밑)의 가장자리를 흐리게 — GLB 에는 '가장자리' 값·투명 재질이 안 실려(사용자 2026-12-10 확인: 이마 머리선에 네모난 짙은 조각)
       덮개 테두리에서 edge(m) 안쪽까지 서서히 투명하게 다시 만듦 (머리바람.py 의 덮개와 같은 모양)"""
    import bmesh, mathutils
    for o in [o for o in objs if o.type == "MESH" and o.name.startswith("머리밑")]:
        me = o.data; bm = bmesh.new(); bm.from_mesh(me)
        bnd = [v.index for v in bm.verts if any(e.is_boundary for e in v.link_edges)]; bm.free()
        if not bnd: continue
        mw = o.matrix_world; co = [mw @ v.co for v in me.vertices]
        kd = mathutils.kdtree.KDTree(len(bnd))
        for i, vi in enumerate(bnd): kd.insert(co[vi], i)
        kd.balance()
        at = me.attributes.get("가장자리") or me.attributes.new("가장자리", "FLOAT", "POINT")
        for i, c in enumerate(co): at.data[i].value = float(min(1.0, kd.find(c)[2] / edge))
        _col = (0.035, 0.022, 0.016, 1)                                   # 원래 덮개 색(머리색에 맞춘 받침색)이 있으면 그대로 씀
        try: _col = tuple(next(n for n in me.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value)
        except Exception: pass
        m = bpy.data.materials.new("머리밑"); m.use_nodes = True; bs = m.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value = _col; bs.inputs["Roughness"].default_value = 1.0; bs.inputs["Specular IOR Level"].default_value = 0.0
        an = m.node_tree.nodes.new("ShaderNodeAttribute"); an.attribute_name = "가장자리"; m.node_tree.links.new(an.outputs["Fac"], bs.inputs["Alpha"])
        try: m.surface_render_method = "DITHERED"
        except Exception: pass
        me.materials.clear(); me.materials.append(m)
        print(f"  두피 덮개 가장자리 흐리게: 테두리 점 {len(bnd)}개")


def load_strands(sp, objs, arm, seed=3):
    """머리바람.py 가 저장한 가닥(.가닥머리.npz: pts = 머리뼈 뿌리 기준 m, height = 만들 때 키)을 지금 인물 크기에 맞춰 머리뼈에 붙임 (쉼 자세·정면(-Y)을 볼 때 부름)"""
    z = np.load(sp, allow_pickle=False); pts = z["pts"].astype(np.float64); cfg = json.loads(str(z["cfg"])); rng = np.random.default_rng(seed)
    fade_cap(objs)
    hb = next((b for b in ("Head", "head", "Bip01 Head") if b in arm.pose.bones), None)
    bpy.context.view_layer.update()
    hw = np.array(arm.matrix_world @ arm.pose.bones[hb].head) if hb else np.zeros(3)
    span = hw[2] - min((arm.matrix_world @ b.head).z for b in arm.pose.bones)      # 머리뼈 높이 − 가장 낮은 뼈(발) : 만들 때와의 비율이 크기 배율 (그물 상자로 재면 딴 물체가 섞여 틀렸음)
    s = span / float(z["span"])
    out = pts * s + hw; n, NP, _ = out.shape
    hc = bpy.data.hair_curves.new("LongHair"); hc.add_curves([NP] * n); hc.position_data.foreach_set("vector", out.reshape(-1).astype(np.float32))
    rad = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
    rad.data.foreach_set("value", (np.linspace(1.0, 0.3, NP)[None, :] * 0.00034 * s * rng.uniform(0.8, 1.2, (n, 1))).reshape(-1).astype(np.float32))
    ob = bpy.data.objects.new("LongHair", hc); bpy.context.scene.collection.objects.link(ob); hc.materials.append(_hair_mat(cfg))
    if hb:
        ob.parent = arm; ob.parent_type = "BONE"; ob.parent_bone = hb
        bpy.context.view_layer.update(); ob.matrix_world = Matrix.Identity(4)
    HAIR_BASE[ob.name] = (out.copy(), rng.uniform(0, 6.28, n), ob.matrix_world.inverted().copy())
    print(f"  가닥머리: {n}올 불러옴 (크기 배율 {s:.3f}, 머리뼈 {hb})")
    return ob


def blow(ob, wind, t=0.0, lift=0.35, flutter=0.3):
    """바람에 날리는 머리 (사용자 2026-12-01 '머리카락이 날리지 않으면 효과가 떨어지는데'): wind = 세상 좌표 바람 벡터(m, 끝이 밀리는 양),
       뿌리는 그대로, 끝으로 갈수록(1.5제곱) 바람 쪽으로 밀리고 위로 조금 들림, 가닥마다 다른 펄럭임(t 초에 따라 흔들림). 점프할 땐 lift 를 크게"""
    out, phase, _ = HAIR_BASE[ob.name]
    n, NP, _ = out.shape
    R = ob.matrix_world.to_3x3().normalized().inverted()                  # 세상 → 머리(뼈) 좌표 방향
    wl = np.array(R @ Vector(wind)); up = np.array(R @ Vector((0, 0, np.linalg.norm(wind))))
    side = np.cross(wl, up); side /= np.linalg.norm(side) + 1e-9; amt = np.linalg.norm(wind)
    w0 = np.linspace(0, 1, NP)[None, :, None]
    # 머리통 가까이(두피에서 1.5cm 안) 지나는 곳은 그대로 붙어 있고, 머리에서 떨어져 늘어진 곳(귀 아래·뒤)만 바람에 날림
    #   (길이로만 정하면 옆머리가 귀 위 관자놀이를 지나는 곳이 밀려 피부가 드러났음, 사용자 2026-12-02 '측면의 머리는 정상이야?')
    C_ = out[:, 0].mean(0); R_ = float(np.linalg.norm(out[:, 0] - C_, axis=1).mean())
    dist_ = np.linalg.norm(out - C_[None, None, :], axis=2)[..., None]
    k_ = 1.0 / max(ob.matrix_world.to_scale()[0], 1e-9)                    # 세상 m → 머리(뼈) 좌표 단위
    hold_ = np.clip((dist_ - (R_ + 0.015 * k_)) / (0.07 * k_), 0, 1)
    w = np.clip((w0 - 0.15) / 0.85, 0, 1) * hold_
    fl = np.sin(2 * np.pi * 1.8 * t + phase[:, None, None] + 7 * w) * flutter * amt
    disp = wl[None, None, :] * w ** 1.5 * (0.85 + 0.3 * np.sin(phase))[:, None, None] + up[None, None, :] * lift * w ** 2 + side[None, None, :] * fl * w ** 2
    ob.data.position_data.foreach_set("vector", (out + disp).reshape(-1).astype(np.float32)); ob.data.update_tag()


def float_hair(ob, t=0.0, mode="무중력", amt=1.0, current=(0.0, 0.0, 0.0), seed=7):
    """무중력·물속에 뜬 머리 (사용자 2026-12-11 '무중력상태라고 하면 머리카락이 중력없어 흐트러지는거야?' · '수중에도 마찬가지일거고' → '네'):
       가닥 길이는 그대로, 뿌리 쪽(두피에 붙은 곳)은 원래 결을 따르다가 끝으로 갈수록 두피에서 나온 방향(머리 중심 → 뿌리)으로 펴져 사방으로 퍼짐 +
       가까운 가닥끼리 같이(덩어리로) 천천히 물결침(t 초).
       mode '무중력' = 조금 빠르고 크게 퍼짐 / '물속' = 느리고(물 저항) 덜 퍼지며 물살(current, 세상 좌표 방향·세기) 쪽으로 끌리고 아주 살짝 가라앉음.
       amt 0~1 = 얼마나 뜨는지(0 = 원래 늘어진 머리)"""
    if ob.name not in HAIR_BASE:
        P = np.empty(len(ob.data.points) * 3, np.float32); ob.data.position_data.foreach_get("vector", P)
        n_ = len(ob.data.curves); HAIR_BASE[ob.name] = (P.reshape(n_, -1, 3).astype(np.float64), np.random.default_rng(seed).uniform(0, 6.28, n_), ob.matrix_world.inverted().copy())
    out, phase, _ = HAIR_BASE[ob.name]
    n, NP, _ = out.shape
    water = (mode == "물속")
    R = ob.matrix_world.to_3x3().normalized().inverted()                  # 세상 → 머리(뼈) 좌표 방향
    k = 1.0 / max(ob.matrix_world.to_scale()[0], 1e-9)                    # 세상 m → 머리(뼈) 좌표 단위
    # 원래 가닥 모양은 그대로 두고 '머리에서 떨어진 곳'만 바깥으로 밀어 냄 (가닥을 뿌리에서 통째로 돌리면 긴 머리가 얼굴을 가로질렀음 — 첫 시험)
    root = out[:, 0]; C = root.mean(0); Rh = float(np.linalg.norm(root - C, axis=1).mean()); C = C - np.array([0, 0, 1.0]) * Rh * 0.3
    v = out - C[None, None, :]; dist = np.linalg.norm(v, axis=2, keepdims=True); dr = v / np.maximum(dist, 1e-9)
    dr[..., 1] = np.where(dr[..., 1] < 0, dr[..., 1] * 0.1, dr[..., 1])  # 얼굴 앞(-Y)으로는 밀지 않음
    dr[..., 2] += (0.15 if water else 1.1)                                 # 무중력은 위로 떠오름(0.45 는 거의 늘어져 보였음), 물속은 조금만
    face = (out[..., 1] < C[1] - 0.3 * Rh) & (np.abs(out[..., 0] - C[0]) < 0.9 * Rh)   # 얼굴 앞에 늘어진 곳 → 옆으로
    dr[..., 0] += np.where(face, np.sign(out[..., 0] - C[0] + 1e-6) * 1.2, 0)
    dr /= np.linalg.norm(dr, axis=2, keepdims=True) + 1e-9
    seg = np.diff(out, axis=1); L = np.linalg.norm(seg, axis=2, keepdims=True); arc = np.concatenate([np.zeros((n, 1, 1)), np.cumsum(L, axis=1)], axis=1)
    hold = np.clip((dist - (Rh + 0.012 * k)) / (0.05 * k), 0, 1)       # 두피 가까이(1.2cm) 지나는 곳은 그대로
    s_ = np.linspace(0, 1, NP)[None, :, None]; w = np.clip((s_ - 0.1) / 0.5, 0, 1); w = w * w * (3 - 2 * w) * np.maximum(hold, s_) * amt
    sp = root @ np.array([23.0, 17.0, 29.0]) / k; sp2 = root @ np.array([-19.0, 31.0, 13.0]) / k             # 가까운 뿌리끼리 같은 흔들림 → 덩어리
    ph = (sp + 0.2 * phase)[:, None, None]; ph2 = (sp2 + 0.2 * phase * 1.3)[:, None, None]
    f = 0.12 if water else 0.25                                           # 물결 빠르기(Hz) — 물속은 물 저항으로 느리게
    a1 = np.cross(dr, np.array([0, 0, 1.0])); a1 /= np.linalg.norm(a1, axis=2, keepdims=True) + 1e-9; a2 = np.cross(dr, a1)
    wav = (np.sin(2 * np.pi * f * t + ph + 6.0 * s_) * a1 + np.sin(2 * np.pi * f * 0.8 * t + ph2 + 5.0 * s_) * a2) * 0.035 * k
    push = (0.45 if water else 0.9) * arc                                # 뿌리에서 멀수록 더 밀림
    disp = (dr * push + wav) * w
    if water:
        cur = np.array(R @ Vector(current)) * k; disp += cur[None, None, :] * w * s_ * 1.2
        disp += np.array([0, 0, -0.02 * k])[None, None, :] * w * s_        # 머리카락이 물보다 조금 무거움 → 아주 살짝 가라앉음
    pos = out + disp
    d = np.diff(pos, axis=1); d /= np.linalg.norm(d, axis=2, keepdims=True) + 1e-9   # 가닥 길이는 그대로 (늘어나지 않게 방향만 씀)
    new = np.concatenate([root[:, None, :], root[:, None, :] + np.cumsum(d * L, axis=1)], axis=1)
    ob.data.position_data.foreach_set("vector", new.reshape(-1).astype(np.float32)); ob.data.update_tag()
