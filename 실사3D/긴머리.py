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
    for k_, v_ in (("Reflection", cfg.get("윤기", 0.15)), ("Secondary Reflection", 0.6)):
        if k_ in h.inputs: h.inputs[k_].default_value = v_
    if "Random Roughness" in h.inputs: h.inputs["Random Roughness"].default_value = 0.2
    if "Random Color" in h.inputs: h.inputs["Random Color"].default_value = 0.12
    nt.links.new(h.outputs[0], out.inputs["Surface"]); return m


def add_long_hair(glb, objs, arm, cfg=None, seed=3):
    jp = os.path.splitext(glb)[0] + ".긴머리.json"
    if cfg is None:
        if not os.path.exists(jp): return None
        cfg = json.load(open(jp, encoding="utf-8"))
    rng = np.random.default_rng(seed)
    dg = bpy.context.evaluated_depsgraph_get()
    body = max((o for o in objs if o.type == "MESH"), key=lambda o: len(o.data.vertices))
    ev = body.evaluated_get(dg); me = ev.to_mesh(); mw = body.matrix_world
    V = np.array([mw @ v.co for v in me.vertices]); polys = [tuple(p.vertices) for p in me.polygons]
    mats = [m.name if m else "" for m in body.data.materials]
    head_vi = sorted({i for p in me.polygons if mats[p.material_index].endswith("_head") for i in p.vertices})
    if not head_vi:                                                        # 한 덩어리 메시(여자아나운서4-1): 맨 위 12% 점 = 머리 (glb_머리줄이기.py 로 머리카락을 두피에 붙인 모델)
        zz = V[:, 2]; head_vi = list(np.where(zz > zz.max() - 0.12 * (zz.max() - zz.min()))[0])
    bvh = BVHTree.FromPolygons([Vector(x) for x in V], polys); ev.to_mesh_clear()
    zmin = V[:, 2].min(); Hgt = V[:, 2].max() - zmin; s = Hgt / cfg.get("원래키", 1.727)
    Hd = V[head_vi]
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
    front_ok = (back > -0.10) | (th < np.radians(22))     # 귀 앞 옆머리 뿌리는 목 앞으로 흘러 날렸음
    keep = (th < thmax) & front_ok
    th, ph = th[keep], ph[keep]
    sel = rng.choice(len(th), min(len(th), int(cfg.get("가닥", 14000))), replace=False); th, ph = th[sel], ph[sel]
    n = len(th)
    U = np.stack([np.sin(th) * np.sin(ph), np.sin(th) * np.cos(ph), np.cos(th)], 1)      # 단위 방향 (x, y=뒤, z=위)
    lay = rng.uniform(0.004, 0.014, n) * s * np.where(th < np.radians(40), 0.3, 1.0)   # 가닥마다 두피에서 떨어진 층, 정수리는 얇게 (이마 위로 두건 테두리처럼 보였음)
    Rl = R[None, :] + lay[:, None]
    P = C + U * Rl
    # 처음 방향: 아래로 흐르는 쪽 (정수리 근처는 바깥 수평 + 아래)
    hor = np.stack([np.sin(ph), np.cos(ph), np.zeros(n)], 1)
    fr = (np.cos(ph) < 0) & (th < np.radians(30))                                                   # 앞쪽 뿌리: 옆으로만 (가르마에서 양옆으로)
    hor[fr] = np.stack([np.where(np.sin(ph[fr]) >= 0, 1.0, -1.0), np.full(fr.sum(), 0.25), np.zeros(fr.sum())], 1)
    hor /= np.linalg.norm(hor, axis=1, keepdims=True)
    D = hor * 0.8 + np.array([0, 0, -1.0]) * 0.2; D /= np.linalg.norm(D, axis=1, keepdims=True)
    side_start = 0.5 * rx                                                  # 앞쪽 뿌리 가닥은 옆으로 이만큼 간 뒤에야 아래로
    # 끝 높이 (원래 키 기준 → 지금 크기)
    eb, es = cfg.get("뒤끝", 1.40), cfg.get("옆끝", 1.43)
    zend = zmin + (eb * (1 - np.abs(np.sin(ph))) + es * np.abs(np.sin(ph))) * s + rng.normal(0, 0.012, n) * s
    NS, ds = int(cfg.get("걸음", 90)), 0.006 * s                           # 걸음 수 × 6mm = 가닥 최대 길이 (긴 머리는 더 많이)
    path = np.zeros((NS + 1, n, 3)); path[0] = P; alive = np.ones(n, bool)
    g = np.array([0, 0, -1.0])
    STOP_SH = bool(cfg.get("어깨멈춤", True))
    for t in range(NS):
        gw = np.where(fr & (np.abs(P[:, 0] - cx) < side_start + rx * 0.5), 0.04, 0.25)[:, None]   # 앞쪽 가닥은 옆으로 충분히 간 뒤 떨어짐
        D = D * (1 - gw) + g * gw; D /= np.linalg.norm(D, axis=1, keepdims=True)
        Pn = P + D * ds * alive[:, None]
        # 부푼 두개골 밖으로
        q = (Pn - C) / Rl; rho = np.linalg.norm(q, axis=1)
        ins = rho < 1.0
        Pn[ins] = C + (q[ins] / rho[ins, None]) * Rl[ins]
        # 몸(목·깃·어깨·얼굴) 밖으로 — 두개골 가운데보다 아래에서만
        low = np.where(alive & (Pn[:, 2] < cz - 0.06 * s))[0]           # 목 높이부터 (위에서 밀면 뒤통수 위로 고리처럼 솟았음)
        off = 0.008 * s
        for i in low:
            loc, nor, _, dist = bvh.find_nearest(Vector(Pn[i]), 0.05 * s)
            if loc is None: continue
            dv = Pn[i] - np.array(loc); inside = dv @ np.array(nor) < 0
            if inside or dist < off + lay[i] * 0.5:
                nn = np.array(nor)
                Pn[i] = np.array(loc) + nn * (off + lay[i] * 0.5)
                if STOP_SH and nn[2] > 0.55 and abs(Pn[i][0] - cx) > rx * 0.9: alive[i] = False        # 옆: 어깨 위에 얹힘 → 멈춤 (긴 머리는 cfg 어깨멈춤 false → 어깨를 타고 앞·뒤로 흘러내림)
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
    out += rng.normal(0, 0.0015 * s, (n, 1, 3)) * w + np.sin(w * rng.uniform(4, 9, (n, 1, 1)) + rng.uniform(0, 6, (n, 1, 1))) * 0.0012 * s * w
    # ③ 머리카락 곡선 만들기
    hc = bpy.data.hair_curves.new("LongHair"); hc.add_curves([NP] * n)
    hc.position_data.foreach_set("vector", out.reshape(-1).astype(np.float32))
    rad = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
    rr = (np.linspace(1.0, 0.25, NP)[None, :] * 0.00036 * float(cfg.get("굵기", 1.0)) * s * rng.uniform(0.8, 1.2, (n, 1))).reshape(-1)
    rad.data.foreach_set("value", rr.astype(np.float32))
    ob = bpy.data.objects.new("LongHair", hc); bpy.context.scene.collection.objects.link(ob)
    hc.materials.append(_hair_mat(cfg))
    # ④ 머리뼈에 붙임
    hb = next((b for b in ("Head", "head", "Bip01 Head") if b in arm.pose.bones), None)
    if hb:
        ob.parent = arm; ob.parent_type = "BONE"; ob.parent_bone = hb
        bpy.context.view_layer.update(); ob.matrix_world = Matrix.Identity(4)
    print(f"  긴머리: 가닥 {n}개 (뿌리→끝 {NP}점), 머리뼈 {hb}")
    print("  긴머리 끝 높이(10·50·90%):", np.percentile(out[:, -1, 2], [10, 50, 90]).round(3), "목표", round(float(zmin + cfg.get("뒤끝", 1.40) * s), 3), "몸 바닥", round(float(zmin), 3))
    # 바람(사용자 2026-12-01 '바람에 날릴 수 있게'): 쉼 자세 점·가닥별 흔들림 값을 기억 → hair_wind(ob, t) 로 장마다 움직임
    outw = np.stack([np.sin(ph), np.cos(ph), np.zeros(n)], 1)                # 가닥 뿌리의 바깥 방향(옆·뒤)
    _WIND[ob.name] = dict(base=out.astype(np.float32), NP=NP, n=n, s=s, outw=outw, ph1=rng.uniform(0, 6.28, n), ph2=rng.uniform(0, 6.28, n),
                          f=rng.uniform(0.7, 1.3, n), amp=rng.uniform(0.75, 1.25, n), cfg=cfg)
    return ob


_WIND = {}


def hair_wind(ob, t, amt=None, wind_dir=None):
    """장마다 머리카락을 바람에 날림 — 끝으로 갈수록 크게, 가닥마다 다른 박자로 펄럭, 9초마다 센 바람(돌풍).
       amt: 끝이 밀리는 정도(m, 기본 cfg '바람' 또는 0.10). wind_dir: 세상 좌표 바람 방향(앞 -Y → 뒤 +Y 로 불면 (0,1,0))"""
    W_ = _WIND.get(ob.name)
    if not W_: return
    cfg = W_["cfg"]; amt = float(cfg.get("바람", 0.10) if amt is None else amt)
    if amt <= 0: return
    n, NP, s = W_["n"], W_["NP"], W_["s"]
    wd = np.array(wind_dir if wind_dir is not None else cfg.get("바람방향", [0.45, 1.0, 0.12]), float); wd /= np.linalg.norm(wd)
    gust = 0.55 + 0.25 * math.sin(2 * math.pi * t / 4.3) + 0.35 * max(0.0, math.sin(2 * math.pi * t / 9.0)) ** 3
    w = (np.linspace(0, 1, NP) ** 1.6)[None, :, None]
    dirv = wd[None, :] * 0.7 + W_["outw"] * 0.5; dirv /= np.linalg.norm(dirv, axis=1, keepdims=True)                 # 바람 + 가닥이 난 쪽 바깥 (앞 가닥이 몸을 뚫고 뒤로 가지 않게)
    perp = np.cross(dirv, np.array([0, 0, 1.0])); perp /= np.maximum(np.linalg.norm(perp, axis=1, keepdims=True), 1e-6)
    k = np.linspace(0, 1, NP)[None, :]
    fl1 = np.sin(2 * math.pi * 1.1 * W_["f"][:, None] * t + W_["ph1"][:, None] - 3.0 * k)                            # 끝으로 갈수록 늦게 따라오는 펄럭임
    fl2 = np.sin(2 * math.pi * 2.3 * W_["f"][:, None] * t + W_["ph2"][:, None] - 5.0 * k)
    mag = amt * s * W_["amp"][:, None] * gust
    disp = (dirv[:, None, :] * (0.75 + 0.25 * fl1)[:, :, None] + perp[:, None, :] * (0.30 * fl2)[:, :, None] + np.array([0, 0, 0.18 * gust])[None, None, :]) * (mag[:, :, None] * w)
    Rinv = np.array(ob.matrix_world.to_3x3().inverted())
    pos = W_["base"].reshape(n, NP, 3) + (disp @ Rinv.T)
    ob.data.position_data.foreach_set("vector", pos.reshape(-1).astype(np.float32)); ob.data.update_tag()
