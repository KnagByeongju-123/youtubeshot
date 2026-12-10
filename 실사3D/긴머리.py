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
    if "흡수" in cfg:     # 빛 흡수(R,G,B)를 바로 — 클수록 어두움
        h.parametrization = "ABSORPTION"; h.inputs["Absorption Coefficient"].default_value = cfg["흡수"]
    else:
        h.parametrization = "MELANIN"
        h.inputs["Melanin"].default_value = cfg.get("멜라닌", 0.9); h.inputs["Melanin Redness"].default_value = cfg.get("붉은기", 0.8)
    h.inputs["Roughness"].default_value = 0.42; h.inputs["Radial Roughness"].default_value = 0.45
    # 겉 반사(흰 윤기)를 줄임 — 그대로면 사방 빛을 받아 진갈색 머리도 회색·백금색으로 보였음
    if "model" in h.bl_rna.properties and "HUANG" in h.bl_rna.properties["model"].enum_items.keys(): h.model = "HUANG"
    for k_, v_ in (("Reflection", cfg.get("윤기", 0.15)), ("Secondary Reflection", cfg.get("속윤기", 0.6))):
        if k_ in h.inputs: h.inputs[k_].default_value = v_
    if "Random Roughness" in h.inputs: h.inputs["Random Roughness"].default_value = cfg.get("결편차", 0.2)
    if "Random Color" in h.inputs: h.inputs["Random Color"].default_value = cfg.get("색편차", 0.12)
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
    print(f"  긴머리: 두개골 가운데 {C.round(3)} 반지름 {R.round(3)} (키 배율 {s:.3f})")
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
    hor[fr] = np.stack([np.where(np.sin(ph[fr]) >= 0, 1.0, -1.0), np.full(fr.sum(), 0.25), np.zeros(fr.sum())], 1)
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
        sg = np.where(np.sin(ph[isb]) >= 0, 1.0, -1.0)
        mid_ = np.abs(np.sin(ph[isb])) < 0.25                              # 가르마 가운데 뿌리: 반은 반대쪽으로 건너가 틈을 덮음 (가운데 두피가 비쳤음)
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
        D = D * (1 - gw) + g * gw; D /= np.linalg.norm(D, axis=1, keepdims=True)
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
                if nn[2] > 0.55 and abs(Pn[i][0] - cx) > rx * 0.9: alive[i] = False        # 옆: 어깨 위에 얹힘 → 멈춤
        if cfg.get("앞머리방식") == "옆으로":                             # 얼굴 앞(눈썹 아래·얼굴 폭 안·앞쪽)으로 흘러내리는 가닥은 얼굴 옆으로 비켜 감 (5번: 눈을 가렸음)
            fz_ = isb & (Pn[:, 2] < cz + 0.07 * s) & (np.abs(Pn[:, 0] - cx) < 0.86 * rx) & (Pn[:, 1] < cy - 0.3 * ry)   # 눈썹 위 2.5cm 부터 (앞머리를 눕히니 눈 위로 흘러내렸음)
            sgx = np.where(Pn[:, 0] >= cx, 1.0, -1.0); Pn[fz_, 0] = cx + sgx[fz_] * 0.86 * rx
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
        fz_ = isb[:, None] & (out[..., 2] < cz + 0.07 * s) & (np.abs(out[..., 0] - cx) < 0.86 * rx) & (out[..., 1] < cy - 0.3 * ry)
        sgx = np.where(out[..., 0] >= cx, 1.0, -1.0); out[..., 0] = np.where(fz_, cx + sgx * 0.86 * rx, out[..., 0])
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


HAIR_BASE = {}


def load_strands(sp, objs, arm, seed=3):
    """머리바람.py 가 저장한 가닥(.가닥머리.npz: pts = 머리뼈 뿌리 기준 m, height = 만들 때 키)을 지금 인물 크기에 맞춰 머리뼈에 붙임 (쉼 자세·정면(-Y)을 볼 때 부름)"""
    z = np.load(sp, allow_pickle=False); pts = z["pts"].astype(np.float64); cfg = json.loads(str(z["cfg"])); rng = np.random.default_rng(seed)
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
