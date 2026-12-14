"""바이올린 연주 움직임 (사용자 2026-12-04 '바이올린 연주 시 몸은 자연스럽게 움직이는 거야?' → '네', 4단계)
   바이올린자세.py 로 잡은 자세(.blend)에 시간에 따른 움직임을 더함 — 바이올린_오르빗샷.py 가 exec 해서 씀 (MOVE = setup(sc, opt) → MOVE(초))
   ① 활 긋기: 활(활대·활털·프로그) + 오른손 목표(손목표R·오른손방향·팔꿈치R)를 활 길이 방향으로 밀고 당김 — 음마다 내림활·올림활(활.json, 없으면 4분음표마다)
      팔꿈치가 따라 움직이도록 IK 가 오른팔을 다시 풂. 활 쓰는 길이는 음 길이에 비례(긴 음 = 길게)
   ② 몸 흔들림: 척추(spine01~05)를 천천히 좌우·앞뒤로(긴 음·마디 첫 박에 살짝 숙임) — 바이올린·왼손·활도 가슴뼈를 따라 같이 움직임
   ③ 고개·눈: 고개가 박자보다 느리게 기울고, 긴 음에서 눈을 지그시 감았다 뜸(윗눈꺼풀 뼈 orbicularis03), 가끔 깜빡임
   ④ 숨쉬기: 4초 주기로 쇄골·가슴이 아주 살짝 오르내림
   ⑤ 바이올린 기울임: 턱받침을 축으로 스크롤이 몸 물결을 따라 오르내리고 조금 구름(--바이올린기울임 1.0)
   ⑥ 왼손 운지: 음마다 줄·손가락을 정해 손가락 끝을 그 자리에 누름(실사3D/바이올린_운지.py, --운지 0 이면 끔)
   ⑨ 온몸: 두 발은 바닥에 붙이고 골반이 체중을 좌우로 옮기며 무릎이 살짝 굽었다 펴짐(--온몸 1.0, 0 이면 끔)
   옵션: --활 <바로크샹송_활.json> --활폭 0.3 --흔들 1.0 --눈감기 1 (모두 0 이면 끔)"""
import bpy, json, math
from mathutils import Vector as V, Matrix, Quaternion


# 눈동자(사용자 2026-12-10 '눈동자도 움직이게'): Rocketbox 얼굴 결합 모델(3번)은 눈알이 따로 없이 얼굴 살에 그려져 있음 →
#   눈 틈 안쪽 작은 타원(쉼 자세 좌표) 안에서만 얼굴 그림(UV)을 밀어 눈동자가 옮겨 가 보이게. 눈꺼풀·속눈썹 자리는 타원 밖이라 그대로.
#   눈 가운데(얼굴 메시 자기 좌표 x,z — 정면 평행 투영 렌더에서 눈동자 어두운 곳 무게중심으로 잼), 타원 반지름(가로, 앞뒤, 세로) m
#   (메시 이름, 꼭짓점 수) 로 모델을 가림. 2·3번 얼굴은 블렌더로 만든 것(그린 눈), 나머지 모델은 MakeHuman 얼굴(진짜 눈알 + 눈 뼈 → 필요 없음, 사용자 2026-12-10)
#   값 재기: 실사3D/그린눈_자리재기.py (3번은 옆머리가 눈 칸을 가려 손으로 잰 값)
EYE_PAINT = {("Announcer_Face_And_Body", 82634): {"눈": [(-0.0336, 1.4780), (0.0259, 1.4780)], "반지름": (0.0085, 0.008, 0.0036)},   # 3번
             ("Mesh_0", 321681): {"눈": [(-0.0288, 1.4792), (0.0267, 1.4798)], "반지름": (0.0085, 0.008, 0.0036), "감기": "키"}}   # 2번: 자기 Blink 키가 눈꺼풀을 제대로 감음 → 그 키로 깜빡임(시선만 그림 옮기기)
def eye_wet(nt, P, EYES):
    """② 눈 반짝임(사용자 2026-12-10 '인형처럼 보이지 않게' 묶음): 그린 눈은 피부와 같은 무광이라 눈 속 반사가 없어 멍해 보임 →
    눈 틈 타원 안에만 투명 코팅(Coat, 거칠기 0.03)을 입히고, 둥근 눈알처럼 가운데가 솟은 범프로 코팅 면을 굽혀 해·하늘이 작은 점으로 비치게.
    눈을 감으면(값 '눈물기' = 1-감음) 코팅이 사라짐"""
    N = nt.nodes; Ln = nt.links; bs = next((n for n in N if n.type == "BSDF_PRINCIPLED"), None)
    if bs is None or "Coat Weight" not in bs.inputs: return None
    OR = P.get("열림", (0.0135, 0.01, 0.0058)); tot = None
    for hit, J in EYES:
        ctr = N.new("ShaderNodeAttribute"); ctr.attribute_name = "쉼자리"
        sub = N.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = hit
        dv = N.new("ShaderNodeVectorMath"); dv.operation = "DIVIDE"; dv.inputs[1].default_value = (OR[0] * 0.82, OR[1], OR[2] * 0.9)
        dt = N.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"
        Ln.new(ctr.outputs["Vector"], sub.inputs[0]); Ln.new(sub.outputs[0], dv.inputs[0]); Ln.new(dv.outputs[0], dt.inputs[0]); Ln.new(dv.outputs[0], dt.inputs[1])
        dome = N.new("ShaderNodeMath"); dome.operation = "SUBTRACT"; dome.use_clamp = True; dome.inputs[0].default_value = 1.0; Ln.new(dt.outputs["Value"], dome.inputs[1])
        if tot is None: tot = dome.outputs[0]
        else:
            ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; ad.use_clamp = True; Ln.new(tot, ad.inputs[0]); Ln.new(dome.outputs[0], ad.inputs[1]); tot = ad.outputs[0]
    msk = N.new("ShaderNodeMapRange"); msk.inputs[1].default_value = 0.0; msk.inputs[2].default_value = 0.25; Ln.new(tot, msk.inputs[0])   # 가장자리 부드럽게
    wv = N.new("ShaderNodeValue"); wv.name = "눈물기"; wv.outputs[0].default_value = 1.0
    cw = N.new("ShaderNodeMath"); cw.operation = "MULTIPLY"; Ln.new(msk.outputs[0], cw.inputs[0]); Ln.new(wv.outputs[0], cw.inputs[1])
    Ln.new(cw.outputs[0], bs.inputs["Coat Weight"]); bs.inputs["Coat Roughness"].default_value = 0.015; bs.inputs["Coat IOR"].default_value = float(_OPT("--눈반짝", "1.75"))   # 1.38(실제 각막)은 반사가 약해 안 보였음 → 1.75 (사용자 2026-12-10 추천대로 "눈 반짝임 더")
    bp = N.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = 0.008; bp.inputs["Strength"].default_value = 1.0
    Ln.new(tot, bp.inputs["Height"]); Ln.new(bp.outputs["Normal"], bs.inputs["Coat Normal"])
    print("눈 반짝임(코팅) 켬")
    return wv
def skin_blush(sc, _sk, mats, k):
    """2·3번(눈이 그림인 얼굴): EYE_PAINT 눈 자리에서 볼·코끝·입술 위·눈 밑 자리를 정해 혈색 json 을 만들어 피부실감 apply_blush 로 (사용자 2026-12-10)"""
    import json, tempfile, os
    from mathutils.bvhtree import BVHTree
    o = next((o for o in sc.objects if o.type == "MESH" and (o.name.split(".")[0], len(o.data.vertices)) in EYE_PAINT), None)
    if o is None: print("혈색: 얼굴 메시 없음"); return
    me = o.data; kb = me.shape_keys.key_blocks if me.shape_keys else None
    rest = [v.co.copy() for v in (kb["Basis"].data if kb else me.vertices)]
    tree = BVHTree.FromPolygons(rest, [tuple(p.vertices) for p in me.polygons])
    (lx, lz), (rx, rz) = EYE_PAINT[(o.name.split(".")[0], len(me.vertices))]["눈"]; cx = (lx + rx) / 2; ez = (lz + rz) / 2; w = abs(rx - lx)
    def pt(nm, kind, x, z, r, s):
        hit = tree.ray_cast(V((x, -1.0, z)), V((0, 1, 0)))[0]
        return None if hit is None else {"이름": nm, "종류": kind, "메시": o.name, "xyz": list(hit), "반지름": r, "세기": s}
    P = [pt("왼볼", "혈색", lx - w * 0.15, ez - w * 0.55, w * 0.42, 0.85), pt("오른볼", "혈색", rx + w * 0.15, ez - w * 0.55, w * 0.42, 0.85),
         pt("코끝", "혈색", cx, ez - w * 0.70, w * 0.18, 0.55), pt("왼눈밑", "눈밑", lx, ez - w * 0.22, w * 0.20, 0.6),
         pt("오른눈밑", "눈밑", rx, ez - w * 0.22, w * 0.20, 0.6)]
    P = [p for p in P if p]
    jp = os.path.join(tempfile.gettempdir(), "얼굴혈색_%s.json" % len(me.vertices))
    json.dump({"점": P}, open(jp, "w", encoding="utf-8"), ensure_ascii=False)
    _sk["apply_blush"](k, jp, mats=mats); print("혈색 자리", len(P), "곳, 세기", k)

def skin_spots(mats, k):
    """잔잡티·주근깨: 작은 점 무늬로 피부 마스크 안만 아주 살짝 갈색 (사용자 2026-12-10 — 너무 깨끗해서 인형 같음)"""
    import bpy
    for mat in mats:
        nt = mat.node_tree if mat and mat.use_nodes else None
        if nt is None or "피부마스크" not in nt.nodes or "잡티곱" in nt.nodes: continue
        N, L = nt.nodes, nt.links; bs = next(n for n in N if n.type == "BSDF_PRINCIPLED"); cur = bs.inputs["Base Color"].links[0].from_socket
        tc = N.new("ShaderNodeTexCoord"); vo = N.new("ShaderNodeTexVoronoi"); vo.feature = "F1"
        K = max(1.0, max(o.dimensions.z for o in bpy.data.objects if o.type == "MESH" and mat.name in [m.name for m in o.data.materials if m]) / 1.7)
        vo.inputs["Scale"].default_value = 700.0 / K; vo.inputs["Randomness"].default_value = 1.0; L.new(tc.outputs["Object"], vo.inputs["Vector"])
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 90.0 / K; L.new(tc.outputs["Object"], nz.inputs["Vector"])
        sp = N.new("ShaderNodeMapRange"); L.new(vo.outputs["Distance"], sp.inputs[0]); sp.inputs[1].default_value = 0.0; sp.inputs[2].default_value = 0.22; sp.inputs[3].default_value = 1.0; sp.inputs[4].default_value = 0.0
        gate = N.new("ShaderNodeMapRange"); L.new(nz.outputs["Fac"], gate.inputs[0]); gate.inputs[1].default_value = 0.5; gate.inputs[2].default_value = 0.65
        f1 = N.new("ShaderNodeMath"); f1.operation = "MULTIPLY"; L.new(sp.outputs[0], f1.inputs[0]); L.new(gate.outputs[0], f1.inputs[1])
        f2 = N.new("ShaderNodeMath"); f2.operation = "MULTIPLY"; f2.use_clamp = True; L.new(f1.outputs[0], f2.inputs[0]); L.new(N["피부마스크"].outputs[0], f2.inputs[1])
        f3 = N.new("ShaderNodeMath"); f3.operation = "MULTIPLY"; L.new(f2.outputs[0], f3.inputs[0]); f3.inputs[1].default_value = 0.35 * k
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.name = "잡티곱"
        L.new(f3.outputs[0], mx.inputs["Factor"]); L.new(cur, mx.inputs[6]); mx.inputs[7].default_value = (0.80, 0.66, 0.58, 1); L.new(mx.outputs[2], bs.inputs["Base Color"])
    print("잡티 세기", k)

def eye_setup(sc, opt):
    from mathutils.bvhtree import BVHTree
    o = next((o for o in sc.objects if o.type == "MESH" and (o.name.split(".")[0], len(o.data.vertices)) in EYE_PAINT), None)
    if o is None: return None
    P = EYE_PAINT[(o.name.split(".")[0], len(o.data.vertices))]; me = o.data; kb = me.shape_keys.key_blocks if me.shape_keys else None
    rest = [v.co.copy() for v in (kb["Basis"].data if kb else me.vertices)]
    if "쉼자리" not in me.attributes: me.attributes.new("쉼자리", "FLOAT_VECTOR", "POINT")
    at = me.attributes["쉼자리"]
    for i, c in enumerate(rest): at.data[i].vector = c
    tree = BVHTree.FromPolygons(rest, [tuple(p.vertices) for p in me.polygons]); uvd = me.uv_layers.active.data
    mat = o.active_material; nt = mat.node_tree; N = nt.nodes; Ln = nt.links
    uvn = N.new("ShaderNodeUVMap"); uvn.uv_map = me.uv_layers.active.name; cur = uvn.outputs[0]; out = []; EYES = []
    for ex, ez in P["눈"]:
        hit, nrm, fi, _ = tree.ray_cast(V((ex, -1.0, ez)), V((0, 1, 0)))
        if hit is None: print("눈동자: 눈 자리를 못 찾음", ex, ez); return None
        poly = me.polygons[fi]; pts = [(rest[me.loops[l].vertex_index], uvd[l].uv) for l in poly.loop_indices][:3]
        (a, ua), (b, ub), (c, uc) = pts                                   # 삼각형 하나로 (x,z) → (u,v) 기울기
        M = Matrix(((b.x - a.x, c.x - a.x), (b.z - a.z, c.z - a.z))); Mi = M.inverted()
        dU = Matrix(((ub.x - ua.x, uc.x - ua.x), (ub.y - ua.y, uc.y - ua.y))); J = dU @ Mi
        ctr = N.new("ShaderNodeAttribute"); ctr.attribute_name = "쉼자리"
        sub = N.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = hit
        dv = N.new("ShaderNodeVectorMath"); dv.operation = "DIVIDE"; dv.inputs[1].default_value = P["반지름"]
        ln_ = N.new("ShaderNodeVectorMath"); ln_.operation = "LENGTH"
        mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; mr.inputs[1].default_value = 0.55; mr.inputs[2].default_value = 1.0; mr.inputs[3].default_value = 1.0; mr.inputs[4].default_value = 0.0
        cx = N.new("ShaderNodeCombineXYZ"); sca = N.new("ShaderNodeVectorMath"); sca.operation = "SCALE"
        ad = N.new("ShaderNodeVectorMath"); ad.operation = "ADD"
        Ln.new(ctr.outputs["Vector"], sub.inputs[0]); Ln.new(sub.outputs[0], dv.inputs[0]); Ln.new(dv.outputs[0], ln_.inputs[0]); Ln.new(ln_.outputs["Value"], mr.inputs[0])
        Ln.new(cx.outputs[0], sca.inputs[0]); Ln.new(mr.outputs[0], sca.inputs["Scale"]); Ln.new(cur, ad.inputs[0]); Ln.new(sca.outputs[0], ad.inputs[1]); cur = ad.outputs[0]
        out.append((cx, (tuple(J[0]), tuple(J[1])))); EYES.append((hit, J))
    for n in N:
        if n.type == "TEX_IMAGE" and not n.inputs[0].links: Ln.new(cur, n.inputs[0])
    # 눈 감기(사용자 2026-12-10 '깜빡이도록'): 그린 눈에는 눈꺼풀이 없음(3번 'Blink' 키는 눈썹만 찌푸림) →
#   눈 틈 타원(P["열림"]) 안에서 위에서부터 살색 눈꺼풀(눈 둘레 살 색의 가운데 값)이 ‿ 모양으로 내려와 덮고, 그 끝에 가는 속눈썹 선
    bc = next((l for l in nt.links if l.to_node.type == "BSDF_PRINCIPLED" and l.to_socket.name == "Base Color"), None)
    wet = eye_wet(nt, P, EYES) if opt("--실감", "1") != "0" else None
    if P.get("감기") == "키": return {"눈": out, "감음": None, "키": True, "젖음": wet}
    lidv = N.new("ShaderNodeValue"); lidv.name = "눈감음"; lidv.outputs[0].default_value = 0.0
    if bc is None: print("눈 감기: 바탕색 줄을 못 찾음"); return {"눈": out, "감음": None, "젖음": wet}
    src_tex = bc.from_node; col_out = bc.from_socket
    # 눈꺼풀 색 = 눈 둘레 살(눈 위·아래 7~11mm) 그림 색의 가운데 값 — 그림을 옮겨 붙이면 그려진 속눈썹이 번져 얼룩처럼 보였음(사용자 2026-12-10 '감겼을 때 모습이 이상')
    import numpy as np
    img = src_tex.image if src_tex.type == "TEX_IMAGE" else None; skin = (0.62, 0.48, 0.42)
    if img is not None:
        W_, H_ = img.size; arr = np.empty(W_ * H_ * 4, dtype=np.float32); img.pixels.foreach_get(arr); arr = arr.reshape(H_, W_, 4)
        smp = []
        for hit, J in EYES:
            for dx in (-0.006, -0.003, 0, 0.003, 0.006):
                for dz in (0.007, 0.009, 0.011, -0.007, -0.009):
                    h2, _n, f2, _d = tree.ray_cast(V((hit.x + dx, -1.0, hit.z + dz)), V((0, 1, 0)))
                    if h2 is None: continue
                    pl = me.polygons[f2]; uv = uvd[pl.loop_indices[0]].uv
                    smp.append(arr[min(H_ - 1, int(uv.y * H_)), min(W_ - 1, int(uv.x * W_)), :3])
        if smp:
            med = np.median(np.array(smp), axis=0)
            skin = tuple(float(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in med) if not img.is_float else tuple(float(c) for c in med)
    K = tuple(float(x) for x in opt("--눈꺼풀색", "0.94,0.9,0.9").split(","))   # 감은 눈꺼풀은 둘레보다 아주 조금 어둡게
    lidcol = tuple(skin[i] * K[i] for i in range(3)) + (1,)
    covs = []; lashes = []; OR = P.get("열림", (0.0135, 0.01, 0.0058))
    for hit, J in EYES:
        at2 = N.new("ShaderNodeAttribute"); at2.attribute_name = "쉼자리"
        sb = N.new("ShaderNodeVectorMath"); sb.operation = "SUBTRACT"; sb.inputs[1].default_value = hit
        dv2 = N.new("ShaderNodeVectorMath"); dv2.operation = "DIVIDE"; dv2.inputs[1].default_value = OR
        Ln.new(at2.outputs["Vector"], sb.inputs[0]); Ln.new(sb.outputs[0], dv2.inputs[0])
        lg = N.new("ShaderNodeVectorMath"); lg.operation = "LENGTH"; Ln.new(dv2.outputs[0], lg.inputs[0])
        om = N.new("ShaderNodeMapRange"); om.interpolation_type = "SMOOTHSTEP"; om.inputs[1].default_value = 0.78; om.inputs[2].default_value = 1.0; om.inputs[3].default_value = 1.0; om.inputs[4].default_value = 0.0; Ln.new(lg.outputs["Value"], om.inputs[0])
        sp = N.new("ShaderNodeSeparateXYZ"); Ln.new(dv2.outputs[0], sp.inputs[0])
        x2 = N.new("ShaderNodeMath"); x2.operation = "MULTIPLY"; Ln.new(sp.outputs["X"], x2.inputs[0]); Ln.new(sp.outputs["X"], x2.inputs[1])
        e = N.new("ShaderNodeMath"); e.operation = "MULTIPLY_ADD"; e.inputs[1].default_value = -1.75; e.inputs[2].default_value = 1.1; Ln.new(lidv.outputs[0], e.inputs[0])   # 가운데 끝 높이: 1.1(뜸) → -0.65(감음)
        ec = N.new("ShaderNodeMath"); ec.operation = "MULTIPLY_ADD"; ec.inputs[1].default_value = 0.45; Ln.new(x2.outputs[0], ec.inputs[0]); Ln.new(e.outputs[0], ec.inputs[2])   # 눈꼬리 쪽이 높은 ‿ 모양
        e0 = N.new("ShaderNodeMath"); e0.operation = "SUBTRACT"; e0.inputs[1].default_value = 0.06; Ln.new(ec.outputs[0], e0.inputs[0])
        cv = N.new("ShaderNodeMapRange"); cv.interpolation_type = "SMOOTHSTEP"; cv.inputs[3].default_value = 0.0; cv.inputs[4].default_value = 1.0
        Ln.new(sp.outputs["Z"], cv.inputs[0]); Ln.new(e0.outputs[0], cv.inputs[1]); Ln.new(ec.outputs[0], cv.inputs[2])
        cm = N.new("ShaderNodeMath"); cm.operation = "MULTIPLY"; Ln.new(cv.outputs[0], cm.inputs[0]); Ln.new(om.outputs[0], cm.inputs[1]); covs.append(cm.outputs[0])
        dd = N.new("ShaderNodeMath"); dd.operation = "SUBTRACT"; Ln.new(sp.outputs["Z"], dd.inputs[0]); Ln.new(ec.outputs[0], dd.inputs[1])
        ab = N.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; Ln.new(dd.outputs[0], ab.inputs[0])
        lb = N.new("ShaderNodeMapRange"); lb.interpolation_type = "SMOOTHSTEP"; lb.inputs[1].default_value = 0.0; lb.inputs[2].default_value = 0.09; lb.inputs[3].default_value = 1.0; lb.inputs[4].default_value = 0.0; Ln.new(ab.outputs[0], lb.inputs[0])
        gt = N.new("ShaderNodeMapRange"); gt.inputs[1].default_value = 0.05; gt.inputs[2].default_value = 0.25; Ln.new(lidv.outputs[0], gt.inputs[0])
        sm_ = N.new("ShaderNodeMapRange"); sm_.interpolation_type = "SMOOTHSTEP"; sm_.inputs[1].default_value = 0.55; sm_.inputs[2].default_value = 0.95; sm_.inputs[3].default_value = 1.0; sm_.inputs[4].default_value = 0.0; Ln.new(lg.outputs["Value"], sm_.inputs[0])   # 속눈썹 선은 눈꼬리 앞에서 가늘어져 끝남
        l1 = N.new("ShaderNodeMath"); l1.operation = "MULTIPLY"; Ln.new(lb.outputs[0], l1.inputs[0]); Ln.new(sm_.outputs[0], l1.inputs[1])
        l2 = N.new("ShaderNodeMath"); l2.operation = "MULTIPLY"; Ln.new(l1.outputs[0], l2.inputs[0]); Ln.new(gt.outputs[0], l2.inputs[1]); lashes.append(l2.outputs[0])
    def _sum(xs):
        a_ = xs[0]
        for x in xs[1:]:
            m_ = N.new("ShaderNodeMath"); m_.operation = "ADD"; m_.use_clamp = True; Ln.new(a_, m_.inputs[0]); Ln.new(x, m_.inputs[1]); a_ = m_.outputs[0]
        return a_
    mx1 = N.new("ShaderNodeMix"); mx1.data_type = "RGBA"; Ln.new(_sum(covs), mx1.inputs["Factor"]); Ln.new(col_out, mx1.inputs[6]); mx1.inputs[7].default_value = lidcol
    lf = N.new("ShaderNodeMath"); lf.operation = "MULTIPLY"; lf.inputs[1].default_value = 0.85; Ln.new(_sum(lashes), lf.inputs[0])
    mx2 = N.new("ShaderNodeMix"); mx2.data_type = "RGBA"; mx2.inputs[7].default_value = (0.04, 0.025, 0.02, 1); Ln.new(lf.outputs[0], mx2.inputs["Factor"]); Ln.new(mx1.outputs[2], mx2.inputs[6])
    Ln.new(mx2.outputs[2], bc.to_socket)
    print("눈꺼풀 색:", tuple(round(c, 3) for c in lidcol[:3]))
    print("눈동자·눈 감기 켬:", o.name, [tuple(round(x, 2) for x in r) for _, (r, _r) in out])
    return {"눈": out, "감음": lidv, "젖음": wet}
def gaze(t, ln):
    G = float(_OPT("--시선", "1.5")) * 0.001                              # 눈동자 옮김 m (1.5 = 최대 약 2.7mm, 1.0 은 작아 보였음)
    import random
    k = int(t / 1.7); tt = t - k * 1.7
    def tgt(i):
        r = random.Random(1000 + i); return (r.uniform(-1.6, 1.6), r.uniform(-0.8, 0.6))
    a, b = tgt(k - 1), tgt(k); e = min(1.0, tt / 0.12); e = e * e * (3 - 2 * e)
    x = a[0] + (b[0] - a[0]) * e; z = a[1] + (b[1] - a[1]) * e
    x = x * (1 - ln) + 1.5 * ln; z = z * (1 - ln) - 1.0 * ln          # 긴 음: 바이올린(인물 왼쪽 아래)을 봄
    return G * x, G * z
_OPT = lambda k, d: d
def setup(sc, opt):
    global _OPT; _OPT = opt
    arm = next(o for o in sc.objects if o.type == "ARMATURE"); pb = arm.pose.bones
    G = lambda n: sc.objects.get(n)
    bow = [G(n) for n in ("활대", "활털", "프로그") if G(n)]
    hand_r = [G(n) for n in ("손목표R", "오른손방향", "팔꿈치R") if G(n)]
    carry = [G(n) for n in ("바이올린", "손목표L", "팔꿈치L") if G(n)] + bow + hand_r     # 가슴을 따라가는 것
    bpy.context.view_layer.update()
    st = bow[0]; P = [st.matrix_world @ v.co for v in st.data.vertices]
    c = sum(P, V()) / len(P); bdir = max((p - c for p in P), key=lambda v: v.length).normalized()
    fr = G("프로그").matrix_world.translation if G("프로그") else c
    if (fr - c).dot(bdir) < 0: bdir = -bdir                              # bdir = 프로그(손) 쪽
    base = {o.name: o.matrix_world.copy() for o in carry}
    # ⑤ 바이올린 기울임 (사용자 2026-12-04 '연주 시 몸 움직임에 따라 바이올린도 기울어지듯이'): 턱받침(머리에 가장 가까운 끝)을 축으로
    #    머리 쪽 끝 → 스크롤 쪽이 오르내리고(숙이면 내려감, 긴 음·끝맺음에서 올라감), 긴 축으로 조금 구름 — 활·두 손이 함께 따라감
    vio = G("바이올린"); hd = arm.matrix_world @ pb["head"].head
    VP = [c.matrix_world @ v.co for c in vio.children if c.type == "MESH" for v in c.data.vertices]
    PIV = min(VP, key=lambda p: (p - hd).length); SCR = max(VP, key=lambda p: (p - PIV).length)
    LAX = (SCR - PIV).normalized(); PAX = LAX.cross(V((0, 0, 1))).normalized()     # 긴 축, 스크롤을 들어 올리는 축
    # 바이올린 앞으로 기울이기 (사용자 2026-12-04 '바이올린도 조금 앞으로 기울이면 (왼손이 줄을 잡기) 쉬울 것 같은데'): 턱받침을 축으로 긴 축 둘레로
    #   앞판이 앞(주인공이 보는 쪽)을 조금 더 보게 --앞기울임 15° 돌림 — 활·두 손 목표도 함께
    FT = math.radians(float(opt("--앞기울임", "15")))
    if abs(FT) > 1e-4:
        fwd = (arm.matrix_world.to_3x3() @ V((0, -1, 0))).normalized()
        top = (vio.matrix_world.to_3x3() @ V((0, -1, 0))).normalized()
        sgn = 1 if (Matrix.Rotation(0.1, 3, LAX) @ top).dot(fwd) > top.dot(fwd) else -1
        Rt = Matrix.Translation(PIV) @ Matrix.Rotation(sgn * FT, 4, LAX) @ Matrix.Translation(-PIV)
        for o in carry: o.matrix_world = Rt @ o.matrix_world
        bpy.context.view_layer.update(); base = {o.name: o.matrix_world.copy() for o in carry}
        PAX = LAX.cross(V((0, 0, 1))).normalized()
    TILT = float(opt("--바이올린기울임", "1.0"))
    # ⓪ 오른손이 활을 쥐는 손 모양 (한 번만 — 손과 활은 늘 함께 움직임)
    try:
        import os; _H = {"__file__": os.path.join(os.path.dirname(os.path.abspath(__file__)), "바이올린_활손.py") if "__file__" in globals() else "실사3D/바이올린_활손.py"}
        exec(open(_H["__file__"], encoding="utf-8").read(), _H); _H["setup"](sc, opt)
        bpy.context.view_layer.update()
        for o_ in hand_r: base[o_.name] = o_.matrix_world.copy()
    except Exception as e_: print("활손 건너뜀:", e_)
    rest = {b.name: (b.rotation_mode, b.rotation_quaternion.copy(), b.rotation_euler.copy()) for b in pb}
    spines = [b for b in ("spine01", "spine02", "spine03", "spine04", "spine05") if b in pb]
    # ⑨ 온몸 움직임 (사용자 2026-12-05 '연주 시 온몸이 부드럽게 움직여야 자연스러움'): 예전엔 허리 위만 흔들리고 골반·다리는 굳어 있었음
    #    → 두 발은 바닥에 붙여 두고(발목 목표 IK) 골반(root)이 좌우로 체중을 옮기며 살짝 가라앉았다 올라옴 → 무릎이 저절로 굽었다 펴짐.
    #    골반이 물결의 시작(허리보다 0.35초 먼저), 골반도 조금 틀어짐. --온몸 0 이면 끔, 숫자는 크기 배율
    BODY = float(opt("--온몸", "1.0")); LEG = None
    # 합주(사용자 2026-12-05 '8번과 합주' · '몸움직임도 자유롭게'): 두 사람이 똑같이 흔들리면 인형 같음 → 사람마다 --몸위상 초(물결을 늦추거나 당김)·--몸주기 배(물결 빠르기)·--온몸·--흔들 을 다르게 줌
    PH = float(opt("--몸위상", "0")); PK = float(opt("--몸주기", "1.0"))
    if BODY > 0 and all(n in pb for n in ("root", "lowerleg02.L", "lowerleg02.R", "foot.L", "foot.R")):
        bpy.context.view_layer.update()
        for s_ in "LR":
            f_ = pb["foot." + s_]; e_ = bpy.data.objects.new("발목표" + s_, None); sc.collection.objects.link(e_); e_.matrix_world = arm.matrix_world @ f_.matrix
            ik_ = pb["lowerleg02." + s_].constraints.new("IK"); ik_.target = e_; ik_.chain_count = 4; ik_.use_stretch = False
            cr_ = f_.constraints.new("COPY_ROTATION"); cr_.target = e_                      # 발바닥은 바닥에 그대로
        LEG = (pb["root"].location.copy(), (arm.matrix_world.to_3x3() @ pb["root"].bone.matrix_local.to_3x3()).inverted(), pb["root"].bone.matrix_local.to_quaternion())
    chest = "spine01" if "spine01" in pb else spines[-1]                 # MPFB: spine01 이 가슴 위쪽
    C0 = (arm.matrix_world @ pb[chest].matrix).copy()
    ELW = float(opt("--어깨부드럽게", "0.3"))                              # 팔꿈치 목표를 앞뒤 몇 초 섞을지(0 = 끔)
    WAIST = float(opt("--허리", "1.8"))                                    # 허리 흔들림 배율(예전 1.0)
    # ⑧ 표정 (사용자 2026-12-04 '표정도 바뀌면서'): MPFB 얼굴 움직임(ARKit faceunits01, CC0)을 몸·눈썹에 넣고 곡을 따라 바꿈 —
    #    높은 음이 이어지는 밝은 대목 = 미소가 짙어지고 눈썹이 올라감, 긴 음 = 안쪽 눈썹을 올리며 몰입(눈은 ③이 지그시 감음), 낮은 대목 = 살짝 진지하게(눈썹 내림·입 다묾)
    FACE = []; RBF = []
    if opt("--표정", "1") != "0":                                       # Rocketbox 얼굴(2·3번: HB_07_MouthSmile·Blink 키, 눈썹 키·눈꺼풀 뼈 없음) → 그 키로 표정(사용자 2026-12-10 '3번도 2번처럼 표정이 자유롭게')
        RBF = [o for o in sc.objects if o.type == "MESH" and o.data.shape_keys and "HB_07_MouthSmile" in o.data.shape_keys.key_blocks and "browInnerUp" not in o.data.shape_keys.key_blocks]
        for o in RBF:
            for kb_ in o.data.shape_keys.key_blocks: kb_.slider_min = -0.5
        if RBF: print("표정 켬(Rocketbox 키):", [o.name for o in RBF])
    EYEN = eye_setup(sc, opt) if RBF and opt("--눈동자", "1") != "0" else None
    if opt("--실감", "1") != "0":                                       # ② 진짜 눈알이 있는 MakeHuman 모델(0·7·8·10번…): 눈알 재질(high-poly·eye)이 무광(거칠기 0.7) → 투명 코팅으로 촉촉하게 (모든 모델, 사용자 2026-12-10)
        for o in sc.objects:
            if o.type != "MESH" or not any(k in o.name.lower() for k in ("high-poly", "eyeball", ".eye")) or any(k in o.name.lower() for k in ("brow", "lash")): continue
            for m in o.data.materials:
                b_ = next((n for n in (m.node_tree.nodes if m and m.node_tree else []) if n.type == "BSDF_PRINCIPLED"), None)
                if b_ is not None and "Coat Weight" in b_.inputs:
                    b_.inputs["Coat Weight"].default_value = 1.0; b_.inputs["Coat Roughness"].default_value = 0.015; b_.inputs["Coat IOR"].default_value = 1.5
                    print("눈알 코팅:", o.name)
    if RBF and opt("--실감", "1") != "0":                               # ① 피부 속 빛(사용자 2026-12-10 묶음): 2·3번 얼굴(Rocketbox)·몸에 피부실감(속살 빛 번짐·모공·결) — 색(피부톤)은 그대로
        _sk = {}; exec(open("실사3D/피부실감.py", encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], _sk)
        _M = {m for o in sc.objects if o.type == "MESH" and (o in RBF or o.name.endswith(".body")) for m in o.data.materials if m}
        _sk["apply_skin"](1.0, mats=_M, tone=float(opt("--피부톤", "0")))   # 피부톤 0 = 원래 색, 0.5 = 반쯤 살구색 (사용자 2026-12-10 '피부부터 고쳐서')
        if float(opt("--혈색", "0")) > 0: skin_blush(sc, _sk, _M, float(opt("--혈색", "0")))
        if float(opt("--잡티", "0")) > 0: skin_spots(_M, float(opt("--잡티", "0")))
    if opt("--표정", "1") != "0" and not RBF:
        try:
            body_ = next(o for o in sc.objects if o.type == "MESH" and o.name.endswith(".body"))
            if not (body_.data.shape_keys and "mouthSmileLeft" in body_.data.shape_keys.key_blocks):
                import addon_utils; addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
                from bl_ext.user_default.mpfb.services.faceservice import FaceService
                FaceService.load_targets(body_, load_microsoft_visemes=False, load_arkit_faceunits=True); FaceService.interpolate_targets(body_)
            FACE = [o for o in sc.objects if o.type == "MESH" and o.data.shape_keys and "browInnerUp" in o.data.shape_keys.key_blocks]
            print("표정 켬:", [o.name for o in FACE])
        except Exception as e_: print("표정 건너뜀:", e_)
    # 집중 연주(사용자 2026-12-14 '바이올린 연주에도 적용' — 기타 참고 영상 둘): 눈을 반쯤 내리깔아 현·손을 보고, 미소 거의 없이 차분히,
    #   가끔 ① 몰입 숙임(상체가 앞으로 기울어 스크롤이 내려감) ↔ ② 고개 들고 눈 감기(스크롤도 올라감)를 번갈아 6~8초 간격. 턱이 악기를 받치므로 고개만 크게 숙이지 않고 몸으로
    _bpm = None
    if opt("--활", ""):
        try: _bpm = float(json.load(open(opt("--활", ""), encoding="utf-8")).get("빠르기") or 0) or None
        except Exception: _bpm = None
    _gam = opt("--곡느낌", "") == "감성" or (opt("--곡느낌", "") == "" and _bpm is not None and _bpm <= 100)   # 감성곡 = 느린 곡(100bpm 이하) 또는 --곡느낌 감성 (사용자 2026-12-14 '감성곡일 때 적용')
    FOC = float(opt("--집중", "1" if _gam else "0"))
    SMILE = float(opt("--미소", "0.15" if FOC > 0 else "0.5"))
    import random as _rnd_; _fe = _rnd_.Random(int(float(opt("--몸위상", "0")) * 100) + 18); FEV = []; _tf = _fe.uniform(3.0, 6.0)
    while _tf < 600: FEV.append((_tf, len(FEV) % 2 == 0, _fe.uniform(1.6, 2.4))); _tf += _fe.uniform(5.5, 8.5)
    def focus_ev(t):
        dv = uv = 0.0
        if FOC <= 0: return 0.0, 0.0
        for t0, dip_, dur in FEV:
            if t0 - 0.6 < t < t0 + dur + 0.8:
                e = min(1.0, (t - t0 + 0.6) / 0.6, max(0.0, (t0 + dur + 0.8 - t) / 0.8)); e = e * e * (3 - 2 * e)
                if dip_: dv = max(dv, e)
                else: uv = max(uv, e)
        return FOC * dv, FOC * uv
    if FOC > 0: print("집중 연주 얼굴 켬(바이올린):", FOC, [(round(a_, 1), "숙임" if b_ else "들기") for a_, b_, _ in FEV[:4]], flush=True)
    AMP = float(opt("--활폭", "0.3")); EYE = float(opt("--눈감기", "1.0"))
    SW = float(opt("--흔들", "1.5"))                                     # 상체 흔들림 1.5배(사용자 2026-12-10 '상체도 좀 움직이면서', 예전 1.0)
    Q = 60 / 76.0; strokes = []; J = None
    if opt("--활", ""):
        J = json.load(open(opt("--활", ""), encoding="utf-8")); strokes = [(s["시작"], s["길이"], 1 if s["방향"] == "내림" else -1, s.get("음", "")) for s in J["활"]]
        Q = J["마디초"] / J.get("박자", 3)                              # 한 박 길이(예전엔 늘 3으로 나눠 4박자 곡에서 긴 음 기준이 어긋났음)
    END = (strokes[-1][0] + strokes[-1][1]) if strokes else 1e9
    SHIFT = float(opt("--활중심", "0"))                                  # 활 쓰는 자리를 활 끝 쪽으로 옮김(사용자 2026-12-07 '오른쪽손이 가슴을 파고드는게 보임': 프로그 쪽에서 손이 가슴에 묻힘) — 0.2 = 0.2×활폭 만큼
    def bow_pos(t):
        return _bow_pos2(t) + SHIFT
    def _bow_pos2(t):                                                    # 곡이 끝나면 1.5초 동안 활을 가운데로 천천히 되돌림(마지막 샷 오른손이 멀리 뻗어 있지 않게, 사용자 2026-12-04)
        if t > END:
            k = min(1.0, (t - END) / 1.5); k = 0.5 - 0.5 * math.cos(math.pi * k)
            return _bow_pos(END) * (1 - k)
        return _bow_pos(t)
    # 활 긋기 계획 (사용자 2026-12-04 '음에 맞도록 활이 제대로 움직이게'): 예전엔 ① 내림활인데 손이 바이올린 쪽으로 다가옴(방향이 거꾸로)
    #   ② 음 길이가 바뀌는 곳마다 활이 한 프레임에 2~3cm 씩 튐(음마다 가운데 기준으로 따로 계산해서) 이었음.
    #   지금: 음마다 앞 음이 끝난 자리에서 이어서 시작, 내림활 = 손이 바이올린에서 멀어짐(+), 올림활 = 다가옴(-), 긴 음일수록 활을 길게 씀, 쉼표에선 멈춤
    PLAN = []; LIMB = 0.5
    if strokes:
        p_ = None
        # 이음줄(활.json '활묶음' 이 같은 음들, 사용자 2026-12-04 '연주자처럼'): 여러 음을 활 한 번에 — 묶음 전체를 한 번의 긋기로 계획
        GR = [g_.get("활묶음", i_) for i_, g_ in enumerate(J["활"])] if J else list(range(len(strokes)))
        merged = []
        for i_, (t0, d, dr, *_r) in enumerate(strokes):
            if merged and GR[i_] == merged[-1][3]: merged[-1][1] = t0 + d - merged[-1][0]
            else: merged.append([t0, d, dr, GR[i_]])
        for (t0, d, dr, _g) in merged:
            L = min(1.0, 0.45 + 0.35 * d / Q)
            if p_ is None: p_ = -dr * L / 2
            e_ = max(-LIMB, min(LIMB, p_ + dr * L)); PLAN.append((t0, d, p_, e_)); p_ = e_
    def _bow_pos(t):                                                     # -0.5(손이 바이올린 가까이 = 프로그 근처가 줄에) ~ +0.5(손이 멀리 = 활 끝 쪽이 줄에)
        if PLAN:
            if t <= PLAN[0][0]: return PLAN[0][2]
            s = next(x for x in reversed(PLAN) if x[0] <= t); t0, d, a_, b_ = s
            u = min(1, max(0, (t - t0) / max(d, 1e-3))); e = 0.5 - 0.5 * math.cos(math.pi * u)
            return a_ + (b_ - a_) * e
        u = (t / Q) % 2; return math.cos(math.pi * u) * 0.5              # 4분음표마다 방향 바뀜
    def rot(b, q):
        p_ = pb[b]; m_, q0, e0 = rest[b]
        if m_ == "QUATERNION": p_.rotation_quaternion = q0 @ q
        else: p_.rotation_mode = m_; p_.rotation_euler = (e0.to_quaternion() @ q).to_euler(m_)
    def long_note(t):
        return sum(_ln(t + d) for d in (-0.4, -0.2, 0, 0.2, 0.4)) / 5
    def _ln(t):                                                    # 지금 긴 음(1.5박 이상)의 가운데쯤인지 0~1
        if not strokes: return 0.0
        s = next((x for x in reversed(strokes) if x[0] <= t), None)
        if s is None or s[1] < 1.4 * Q: return 0.0
        u = (t - s[0]) / s[1]; return max(0.0, math.sin(math.pi * min(1, max(0, u))))
    FING = None                                                          # ⑥ 왼손 운지 (실사3D/바이올린_운지.py, --운지 0 이면 끔)
    if strokes and opt("--운지", "1") != "0":
        import os
        _fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "바이올린_운지.py") if "__file__" in globals() else "실사3D/바이올린_운지.py"
        _F = {"__file__": _fp}; exec(open(_fp, encoding="utf-8").read(), _F); FING = _F["setup"](sc, opt, strokes)
        bpy.context.view_layer.update(); base = {o.name: o.matrix_world.copy() for o in carry}   # 운지가 왼손 자리를 옮겼으면 다시 잼
    # ⑦ 활이 지금 음의 줄 위에 (사용자 2026-12-04 '오른손 활과 현의 줄 위 위치 체크' — 재 보니 활털이 네 줄 모두보다 10~13mm 밑(몸통 쪽)을 지나가고
    #    줄이 바뀌어도 활 각도가 그대로였음): 음마다 줄을 정해(운지와 같은 규칙) 활털을 그 줄 위(브리지에서 --활자리 3cm, 지판 끝과 브리지 사이)에 얹고,
    #    활을 긴 축 둘레로 줄마다 다르게 기울임 — G +22°(손이 높이) · D +8° · A -8° · E -22°(손이 낮게). 줄 넘기기는 아래 --줄넘김(종 모양 섞기).
    #    활대·활털·프로그와 오른손 목표(손목·손 방향·팔꿈치)를 한 덩어리로 옮김 → 오른손은 계속 프로그를 쥔 채 따라감
    BOWFIT = None; nonlocal_b0c = [bdir]
    WELB = float(opt("--팔꿈치돌림", "-40"))                             # 손목굴림을 켜면 팔꿈치를 어깨-손목 줄 둘레로 이만큼 돌림(-40 = 손목 옆 꺾임이 45°→17° 로 줄었음)
    WRK = float(opt("--손목굴림비", "0"))                                 # 60 = 활 자리에 따라 손을 활 둘레로 굴림(아래 손목 꺾임 줄이기)
    WROLL = float(opt("--손목굴림", "0"))                                # 0 = 예전 그대로, 45 = 활 둘레로 ±45° 안에서 손목이 가장 덜 꺾이게
    if "wrist.R" in pb and "lowerarm02.R" in pb:
        _B = arm.data.bones; WREST_HY = (_B["lowerarm02.R"].matrix_local.to_3x3().inverted() @ _B["wrist.R"].matrix_local.to_3x3()).col[1].normalized()   # 차렷 때 손끝 방향(아래팔 기준)
    if FING is not None and opt("--활맞춤", "1") != "0" and G("활털"):
        from mathutils.geometry import intersect_line_line
        hM = base["활털"]; zs = [v.co.z for v in G("활털").data.vertices]; e0, e1 = hM @ V((0, 0, min(zs))), hM @ V((0, 0, max(zs)))
        frp = base["프로그"].translation if G("프로그") else e1
        if (e1 - frp).length > (e0 - frp).length: e0, e1 = e1, e0          # e1 = 프로그 쪽 끝
        b0 = (e1 - e0).normalized(); PWm = FING.PW(); brA, nutA = FING.STR["A"]
        c0 = intersect_line_line(e0, e1, PWm @ brA, PWm @ nutA)[0]
        al0, es0, fr0 = FING.frame_dirs(); u0 = (fr0 - b0 * fr0.dot(b0)).normalized()
        ANG = {"G": 22.0, "D": 8.0, "A": -8.0, "E": -22.0}; BK = float(opt("--활기울임배", "1.0"))
        _ch, _mi = _F["choose"], _F["midi"]; bnotes = [(n_[0], _ch(_mi(n_[1]))[0]) for n_ in FING.notes]
        SPOT = float(opt("--활자리", "0.03")); HR = float(opt("--활털높이", "0.003"))
        def bow_frame(st):                                              # 줄 st 위에 얹힌 활의 (닿는 점, 활 방향(프로그 쪽), 위)
            al, es, fr = FING.frame_dirs(); Pm = FING.PW(); br, nut = FING.STR[st]; br, nut = Pm @ br, Pm @ nut
            flat = es if es.dot(nonlocal_b0c[0]) > 0 else -es                        # 프로그 쪽을 보는 가로 방향
            q1 = Quaternion(al, math.radians(ANG[st] * BK)); b1 = q1 @ flat
            if (ANG[st] > 0) != (b1.dot(fr) > flat.dot(fr)): b1 = Quaternion(al, -math.radians(ANG[st] * BK)) @ flat   # G 줄 = 프로그(손) 쪽이 위로
            up = (fr - b1 * fr.dot(b1)).normalized()
            return br + (nut - br).normalized() * SPOT + up * HR, b1, up
        # 줄 넘기기를 부드럽게(사용자 2026-12-06 '줄 방향을 바꿀 때 오른쪽 팔목이 상하 너무 딱딱하게'): 예전엔 0.08초(2장) 만에 꺾였음
        #  → 줄마다 정해진 활 자리를 앞뒤 --줄넘김 초 동안 종 모양으로 섞음: 다음 줄로 미리 조금씩 넘어가고, 줄이 빠르게 오가면 팔이 두 줄 사이에서 물결치듯
        XW = float(opt("--줄넘김", "0.16")); LEAD = 0.04
        def _str_at(tt):
            k = -1
            for i, (t0, _) in enumerate(bnotes):
                if t0 - LEAD <= tt: k = i
                else: break
            return bnotes[k][1] if k >= 0 else (bnotes[0][1] if bnotes else "A")
        def bow_now(t):
            if XW <= 0:
                return bow_frame(_str_at(t))
            wsum = {}
            for k in range(-8, 9):
                w_ = math.exp(-0.5 * (k / 4.0) ** 2); st = _str_at(t + XW * k / 8); wsum[st] = wsum.get(st, 0.0) + w_
            tot = sum(wsum.values()); c1 = V(); b1 = V(); u1 = V()
            for st, w_ in wsum.items():
                c_, b_, u_ = bow_frame(st); c1 += c_ * (w_ / tot); b1 += b_ * (w_ / tot); u1 += u_ * (w_ / tot)
            b1 = b1.normalized(); u1 = (u1 - b1 * u1.dot(b1)).normalized()
            return c1, b1, u1
        def ang_now(t):                                                 # 지금 활 기울임 각(줄마다 정한 각을 bow_now 와 같은 종 모양으로 섞음 — 부드럽게 변함)
            wsum = {}
            for k in range(-8, 9):
                w_ = math.exp(-0.5 * (k / 4.0) ** 2); st = _str_at(t + max(XW, 1e-3) * k / 8); wsum[st] = wsum.get(st, 0.0) + w_
            return sum(ANG[st] * BK * w_ for st, w_ in wsum.items()) / sum(wsum.values())
        nonlocal_b0c[0] = b0; BOWFIT = (c0, b0, u0, bow_now, ang_now)
    _NM = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    def _midi(nm):
        try: return 12 * (int(nm[-1]) + 1) + _NM[nm[0]] + nm[1:-1].count("#") - nm[1:-1].count("b")
        except Exception: return None
    PIT = [(s_[0], s_[1], _midi(s_[3])) for s_ in strokes if _midi(s_[3]) is not None]
    def bright(t):                                                       # 앞뒤 1.5초 음 높이 평균 → 0(G4 아래) ~ 1(G5 위)
        ws = [(1 - abs(t0 + d / 2 - t) / 1.5, mi) for t0, d, mi in PIT if abs(t0 + d / 2 - t) < 1.5]
        if not ws: return 0.3
        av = sum(w * mi for w, mi in ws) / sum(w for w, _ in ws); return max(0.0, min(1.0, (av - 67) / 12))
    MOA = opt("--입", "자동")                                             # 연주 중 입 미세 움직임 세기(사용자 2026-12-13 '연주시 입도 미세하게 움직이는 것도' → '0.5~1.5 적당히'):
    MOF = None if MOA == "자동" else float(MOA)                           #   자동 = 곡을 따라 0.5~1.5 (밝고 높은 대목·9.7초 물결에 크게, 조용한 대목·긴 음엔 작게), 숫자면 그 세기 고정, 0 = 끔
    import bisect; STS = sorted(s_[0] for s_ in strokes)
    def set_face(t, ln, tb=None):
        E = sum(bright(t + d) for d in (-0.6, -0.3, 0, 0.3, 0.6)) / 5   # 천천히 바뀌게
        wob = 0.5 + 0.5 * math.sin(2 * math.pi * t / 7.3 + 0.7)
        sm = SMILE * (0.25 + 0.65 * E) * (0.85 + 0.15 * wob) * (1 - 0.35 * ln)
        # 입 미세 움직임: 숨 들이쉴 때 입술이 살짝 벌어짐(④ 숨쉬기와 같은 시간) · 활 바꿀 때 입술을 잠깐 지그시 · 긴 음에서 살짝 오므림 · 입꼬리가 가끔 옆으로
        MO = MOF if MOF is not None else 0.5 + max(0.0, min(1.0, 0.6 * E + 0.4 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 9.7 + 0.4)) - 0.25 * ln))
        tb = t if tb is None else tb; inh = max(0.0, math.cos(2 * math.pi * tb / 4.0))
        k_ = bisect.bisect(STS, t); dc = min([abs(t - STS[j]) for j in (k_ - 1, k_) if 0 <= j < len(STS)] or [9.0]); pul = math.exp(-(dc / 0.09) ** 2)
        side = math.sin(2 * math.pi * t / 5.3 + 1.1) * (0.6 + 0.4 * math.sin(2 * math.pi * t / 11.7))
        mouth = {"jawOpen": MO * (0.015 + 0.04 * inh * (1 - 0.6 * ln) + 0.02 * E * wob) * (1 - 0.7 * pul),
                 "mouthPucker": MO * 0.12 * ln, "mouthRollLower": MO * (0.08 * ln + 0.05 * pul), "mouthShrugLower": MO * 0.08 * max(0.0, 0.6 - E),
                 "mouthLeft": MO * 0.07 * max(0.0, side), "mouthRight": MO * 0.07 * max(0.0, -side)}
        val = {"mouthSmileLeft": sm, "mouthSmileRight": sm * 0.92, "cheekSquintLeft": 0.45 * sm, "cheekSquintRight": 0.42 * sm,
               "eyeSquintLeft": 0.25 * sm, "eyeSquintRight": 0.25 * sm,
               "browInnerUp": min(1, 0.55 * ln + 0.25 * E), "browOuterUpLeft": 0.3 * E, "browOuterUpRight": 0.3 * E,
               "browDownLeft": 0.3 * max(0, 0.4 - E), "browDownRight": 0.3 * max(0, 0.4 - E),
               "mouthPressLeft": 0.35 * max(0, 0.5 - E) + MO * 0.15 * pul, "mouthPressRight": 0.35 * max(0, 0.5 - E) + MO * 0.15 * pul}
        val.update(mouth)
        for o in FACE:
            kb = o.data.shape_keys.key_blocks
            for k, v in val.items():
                if k in kb: kb[k].value = v
    apply_face = set_face
    def set_face_rb(t, ln, close):
        E = sum(bright(t + d) for d in (-0.6, -0.3, 0, 0.3, 0.6)) / 5
        wob = 0.5 + 0.5 * math.sin(2 * math.pi * t / 7.3 + 0.7)
        burst = max(0.0, math.sin(2 * math.pi * (t - 1.3) / 6.1)) ** 6     # 6초쯤마다 한 번 번지는 미소
        sm = SMILE * (1.1 * (E - 0.3) * (0.8 + 0.4 * wob) + 0.55 * burst) * (1 - 0.5 * ln)   # 기본 미소는 GLB 에 굳어 있음 → 위아래로 더하고 뺌
        val = {"HB_07_MouthSmile": max(-0.25, min(0.5, sm)),
               "AU_24_LipPressor": 0.35 * max(0.0, 0.45 - E) * (1 - burst),
               "MouthOpen": 0.07 * max(0.0, E - 0.2) * (0.5 + 0.5 * math.sin(2 * math.pi * t / 3.1)) + 0.05 * burst}
        for o in RBF:
            kb = o.data.shape_keys.key_blocks
            for k, v in val.items():
                if k in kb: kb[k].value = v
        if "Blink" in RBF[0].data.shape_keys.key_blocks and (not EYEN or EYEN.get("키")):   # 그린 눈이 아니거나 2번(키로 감음)이면 Blink 키가 있으면 그 키로
            for o in RBF:                                                # 머리밑(두피 덮개)처럼 Blink 키가 없는 것은 건너뜀(2026-12-13)
                if "Blink" in o.data.shape_keys.key_blocks: o.data.shape_keys.key_blocks["Blink"].value = min(1.0, close)
        if EYEN and EYEN["감음"]: EYEN["감음"].outputs[0].default_value = min(1.0, close)
        if EYEN and EYEN.get("젖음"): EYEN["젖음"].outputs[0].default_value = max(0.0, 1.0 - 1.6 * min(1.0, close))
        if EYEN:                                                         # 눈동자: 긴 음엔 바이올린 쪽(아래·왼쪽), 그 밖엔 1~2.5초마다 휙 옮겨 보는 눈길(사카드)
            gx, gz = gaze(t, ln)
            for nd, J in EYEN["눈"]:
                nd.inputs[0].default_value = J[0][0] * gx + J[0][1] * gz; nd.inputs[1].default_value = J[1][0] * gx + J[1][1] * gz
    def apply(t):
        for b in rest:
            m_, q0, e0 = rest[b]
            if m_ == "QUATERNION": pb[b].rotation_quaternion = q0
            else: pb[b].rotation_euler = e0
        # ② 몸 흔들림 — 물결 흐르듯(사용자 2026-12-04 '물결 흐르듯 부드럽게'): 긴 주기 하나의 물결이 허리 → 가슴 → 고개로 조금씩 늦게 전해짐
        ln = long_note(t); t_real = t; t = (t + PH) / PK                 # 몸 물결만 사람마다 다른 시간으로 (활·운지·표정은 아래에서 진짜 시간으로)
        if LEG:                                                          # ⑨ 골반: 체중 옮김(좌우) + 무릎 굽힘(아래) + 앞뒤 + 틀기
            th = t + 0.35; sx = math.sin(2 * math.pi * th / 4.8)
            dx = BODY * 0.024 * sx
            dy = BODY * 0.008 * math.sin(2 * math.pi * th / 6.4 + 0.6)
            dz = -BODY * (0.012 + 0.006 * (0.5 + 0.5 * math.sin(2 * math.pi * th / 6.4 + 0.6)) + 0.010 * ln + 0.005 * sx * sx)
            pb["root"].location = LEG[0] + LEG[1] @ V((dx, dy, dz))
            qw = Quaternion((0, 0, 1), BODY * math.radians(2.2) * math.sin(2 * math.pi * th / 4.8 + 1.4))
            rot("root", LEG[2].inverted() @ qw @ LEG[2])
        dip, up_ = focus_ev(t_real)
        for i, b in enumerate(spines[::-1]):                             # spine05(허리) 먼저, spine01(가슴) 나중
            lag = 0.35 * i
            side = SW * math.radians(2.4) * math.sin(2 * math.pi * (t - lag) / 4.8)
            fwd = SW * (math.radians(1.8) * math.sin(2 * math.pi * (t - lag) / 6.4 + 0.6) + math.radians(2.2) * ln) + math.radians(6.0 * dip - 3.0 * up_)
            twist = SW * math.radians(1.4) * math.sin(2 * math.pi * (t - lag) / 4.8 + 1.4)
            w_ = WAIST if b in ("spine05", "spine04") else 1.0              # 허리(아래 등뼈) 더 크게 (사용자 2026-12-04 '연주 시 허리 움직임도 조금 더')
            rot(b, Quaternion((1, 0, 0), w_ * fwd / len(spines)) @ Quaternion((0, 0, 1), w_ * side / len(spines)) @ Quaternion((0, 1, 0), w_ * twist / len(spines)))
        # ④ 숨쉬기
        br = math.sin(2 * math.pi * t / 4.0); BR = float(opt("--숨", "2.0"))   # 숨 2배(사용자 2026-12-10 '인형처럼 보이지 않게' 묶음, 예전 1): 어깨 오르내림 + 가슴이 살짝 펴짐
        for b in ("clavicle.L", "clavicle.R"):
            if b in pb: rot(b, Quaternion((0, 0, 1), BR * math.radians(0.9) * br * (1 if b.endswith("L") else -1)))
        if BR > 1 and spines:                                            # 가슴뼈(이미 흔들림이 들어간 회전)에 숨 회전을 덧곱함
            _p = pb[spines[0]]; _x = Quaternion((1, 0, 0), -(BR - 1) * math.radians(0.7) * br)
            if _p.rotation_mode == "QUATERNION": _p.rotation_quaternion = _p.rotation_quaternion @ _x
            else: _p.rotation_euler = (_p.rotation_euler.to_quaternion() @ _x).to_euler(_p.rotation_mode)
        # ③ 고개: 박자보다 느리게, 긴 음에서 조금 더 숙임
        if "head" in pb:
            hl = 0.35 * len(spines)                                      # 고개는 물결의 끝 (가슴보다 더 늦게)
            rot("head", Quaternion((1, 0, 0), SW * (math.radians(1.2) * math.sin(2 * math.pi * (t - hl) / 6.4 + 0.6) + math.radians(1.8) * ln) + math.radians(3.0 * dip - 5.0 * up_)) @ Quaternion((0, 0, 1), SW * math.radians(1.6) * math.sin(2 * math.pi * (t - hl) / 4.8)))
        tw = t; t = t_real                                                # tw = 몸 물결 시간(바이올린 기울임에도 씀)
        # 눈: 긴 음에서 지그시 감기 + 3~5초마다 깜빡임
        blink = 0.0; tb = t % 4.3
        if tb < 0.22: blink = math.sin(math.pi * tb / 0.22)
        lid_ = FOC * (0.35 + 0.05 * math.sin(2 * math.pi * t / 4.7)) if FOC > 0 else 0.0   # 집중: 반쯤 내리깐 눈(현·손을 봄)
        close = max(EYE * 0.75 * ln, blink * EYE, lid_, 0.9 * up_)
        for b in ("orbicularis03.L", "orbicularis03.R"):
            if b in pb: rot(b, Quaternion((1, 0, 0), math.radians(float(opt("--눈꺼풀각", "-28"))) * close))
        if FACE: set_face(t, ln, tw)
        if RBF: set_face_rb(t, ln, close)
        bpy.context.view_layer.update()
        # 가슴뼈를 따라 바이올린·왼손·활·오른손 목표를 옮김
        C1 = arm.matrix_world @ pb[chest].matrix; D = C1 @ C0.inverted()
        off = bdir * (AMP * bow_pos(t))                                    # ① 활 긋기
        ln_ = long_note(t); hl = 0.35 * len(spines) + 0.2               # 몸 물결보다 조금 더 늦게
        pitch = TILT * (math.radians(3.5) * math.sin(2 * math.pi * (tw - hl) / 6.4 + 0.6 + math.pi) + math.radians(3.0) * ln_ - math.radians(4.0) * dip + math.radians(4.0) * up_)   # 앞으로 숙이면 스크롤이 내려감(몰입 숙임도), 고개 들면 올라감
        roll = TILT * math.radians(2.5) * math.sin(2 * math.pi * (tw - hl) / 4.8 + 0.8)
        p_ = D @ PIV; R3 = (Matrix.Rotation(pitch, 3, D.to_3x3() @ PAX) @ Matrix.Rotation(roll, 3, D.to_3x3() @ LAX)).to_4x4()
        E = Matrix.Translation(p_) @ R3 @ Matrix.Translation(-p_)
        for o in carry:
            M = E @ D @ base[o.name]
            if (o in bow or o in hand_r) and not BOWFIT: M = Matrix.Translation((E @ D).to_3x3() @ off) @ M
            o.matrix_world = M
        bpy.context.view_layer.update()
        if BOWFIT:
            nonlocal_b0c[0] = ((E @ D).to_3x3() @ BOWFIT[1]).normalized()
            c0w = (E @ D) @ BOWFIT[0]; b0w = nonlocal_b0c[0]; u0w = ((E @ D).to_3x3() @ BOWFIT[2]).normalized()
            c1, b1, u1 = BOWFIT[3](t)
            R0 = Matrix((b0w, u0w, b0w.cross(u0w))).transposed(); R1 = Matrix((b1, u1, b1.cross(u1))).transposed()
            def _T(tt):
                c_, b_, u_ = BOWFIT[3](tt); R_ = Matrix((b_, u_, b_.cross(u_))).transposed()
                return Matrix.Translation(c_ + b_ * (AMP * bow_pos(tt))) @ (R_ @ R0.inverted()).to_4x4() @ Matrix.Translation(-c0w)
            T = _T(t)
            # 팔꿈치(오른팔 IK 방향 잡이)는 앞뒤 ELW초를 고르게 섞은 자리로 → 활 방향이 바뀌거나 줄을 넘을 때 어깨(위팔) 각도가 덜 꺾임
            #   (사용자 2026-12-04 '활이 전후진할 때 어깨 각도 움직임은 조금 더 부드럽게'). 손목·손은 그대로 활을 쥠
            elp = None
            if ELW > 0 and G("팔꿈치R"):
                p0 = G("팔꿈치R").matrix_world.translation.copy(); acc_ = V(); ws = 0.0
                for k in range(-4, 5):
                    w_ = math.exp(-0.5 * (k / 2.0) ** 2); acc_ += _T(t + ELW * k / 4) @ p0 * w_; ws += w_
                elp = acc_ / ws
            for o in bow + hand_r: o.matrix_world = T @ o.matrix_world
            if elp is not None: G("팔꿈치R").matrix_world.translation = elp
            bpy.context.view_layer.update()
            if (WROLL > 0 or WRK) and "wrist.R" in pb and "lowerarm02.R" in pb:
                # 오른손목 꺾임 줄이기(사용자 2026-12-07 '오른쪽 손목이 저정도 꺾인게 맞는지' — 재 보니 곧은 손목 대비 50~85°, 실제 연주자는 20~30°):
                #   손 방향이 활에 묶여 있어 팔뚝 방향과 어긋난 만큼 손목에서 다 꺾였음 → 손(손목 목표·손 방향·팔꿈치)을 활털 줄(c1, b1) 둘레로 굴려
                #   (활대를 손가락에 쥔 채 손을 활 위로 엎거나 세우는 것 — 실제 연주자도 함) 손목 꺾임이 가장 작은 각을 찾음(±WROLL°)
                hr_ = [o for o in hand_r]; M0 = {o.name: o.matrix_world.copy() for o in hr_}; EL = G("팔꿈치R"); EL0 = EL.matrix_world.copy() if EL else None
                sh_ = arm.matrix_world @ pb["upperarm01.R"].head if "upperarm01.R" in pb else None
                cur = [0.0, 0.0]                                            # [활 둘레 굴림°, 팔꿈치를 어깨-손목 줄 둘레로 돌림°]
                def _bend(a_deg, e_deg):
                    Rm = Matrix.Translation(c1) @ Matrix.Rotation(math.radians(a_deg), 4, b1) @ Matrix.Translation(-c1)
                    for o in hr_: o.matrix_world = Rm @ M0[o.name]
                    if EL is not None and sh_ is not None and e_deg:
                        wr_ = G("손목표R").matrix_world.translation; ax_ = (wr_ - sh_).normalized()
                        EL.matrix_world = Matrix.Translation(sh_) @ Matrix.Rotation(math.radians(e_deg), 4, ax_) @ Matrix.Translation(-sh_) @ (Rm @ EL0)
                    bpy.context.view_layer.update()
                    fa_ = pb["lowerarm02.R"].matrix.to_3x3(); hd_ = pb["wrist.R"].matrix.to_3x3()
                    hyn_ = (fa_.inverted() @ hd_).col[1]
                    return math.degrees(hyn_.normalized().angle(WREST_HY)) + 0.15 * abs(a_deg)
                def _gs(f, lo_, hi_):                                       # 황금 분할 찾기(같은 t 면 늘 같은 답 — 여러 세션이 나눠 찍어도 이어짐)
                    for _ in range(12):
                        m1 = hi_ - (hi_ - lo_) * 0.618; m2 = lo_ + (hi_ - lo_) * 0.618
                        if f(m1) < f(m2): hi_ = m2
                        else: lo_ = m1
                    return (lo_ + hi_) / 2
                cur[0] = max(-30.0, min(30.0, WRK * (bow_pos(t) - SHIFT)))   # 활 둘레 굴림 = 활 자리 × 비(프로그 쪽 -, 활 끝 쪽 +): 장마다 가장 덜 꺾이는 각을 재 보니 활 자리와 거의 직선(60°/1) — 활 자리처럼 부드럽게 변함
                cur[1] = WELB if (EL is not None and sh_ is not None) else 0.0   # 팔꿈치는 정한 각만큼 늘 같이(장마다 찾으면 팔꿈치가 튐)
                if WROLL >= 5:                                              # 활 둘레 굴림은 장마다 답이 -27°↔+45° 로 튀어 손이 깜빡임 → 기본은 굴리지 않음(0)
                    g_ = min((_bend(a, cur[1]), a) for a in range(-int(WROLL), int(WROLL) + 1, 5))[1]
                    cur[0] = _gs(lambda a: _bend(a, cur[1]), g_ - 5, g_ + 5)
                best = cur[0]; bb = _bend(cur[0], cur[1])
                if opt("--손목보기", "0") == "1": print("손목굴림 t=%.2f 활자리 %.2f 굴림 %.0f° 팔꿈치 %.0f° → 꺾임 %.0f°" % (t, bow_pos(t), best, cur[1], bb - 0.15 * abs(best)), flush=True)
            if opt("--활보기", "0") == "1":
                hw = G("활털").matrix_world; za = [v.co.z for v in G("활털").data.vertices]; q0, q1 = hw @ V((0, 0, min(za))), hw @ V((0, 0, max(za)))
                dd = (c1 - q0) - (q1 - q0).normalized() * (c1 - q0).dot((q1 - q0).normalized())
                Pm = FING.PW(); print("활보기 t=%.2f c1-활털선 %.1fmm" % (t, dd.length * 1000), {k: [tuple(round(x, 3) for x in Pm @ v) for v in FING.STR[k]] for k in "GE"}, "up", tuple(round(x, 2) for x in u1), "b1", tuple(round(x, 2) for x in b1))
        if FING:
            FING(t); apply.fing = FING.info
    apply.FING = FING; apply.bow_pos = bow_pos; apply.AMP = AMP
    return apply
