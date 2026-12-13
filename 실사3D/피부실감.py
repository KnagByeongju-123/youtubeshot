"""GLB 사람 모델의 피부를 실제 사람처럼 (블렌더 Cycles 재질만 바꿈, 모델 파일은 그대로) — 사용자 2026-12-01 여자아나운서1 '피부를 더 사람답게'
AI 메시 모델은 피부·옷이 한 장의 그림(재질 하나)이라, 그림 색으로 피부 칸만 골라(살구색) 그 부분에만:
  ① 속살 빛 번짐(서브서피스) — 빛이 살 속으로 조금 들어갔다 나와 붉은 기가 돌고 부드러워짐 (플라스틱·인형 느낌을 없애는 핵심)
  ② 모공·잔결(아주 작은 울퉁불퉁) — 3D 공간 노이즈라 조각난 그림 이음매와 상관없이 고르게
  ③ 피부 결 광택 — 매끈한 고른 반사 대신 0.4~0.55 사이로 얼룩진 거칠기 (코·이마는 살짝 번들)
  ④ 아주 옅은 색 얼룩(붉은 기·노란 기) — 한 가지 색으로 칠한 듯한 느낌을 깸
  ⑤ 혈색(사용자 2026-12-01 '(가) 혈색 넣어줘'): 볼·코끝·턱끝·입꼬리에 붉은 기, 눈 밑은 살짝 어둡게.
     자리는 <인물>.혈색.json (모델 쉼 자세의 점 좌표·반지름·세기) → 점마다 '혈색'·'눈밑' 값을 꼭짓점에 저장(자세를 바꿔도 따라감)
     json 만들기: 시험 촬영의 얼굴 사진(800×800)에서 고른 화면 자리로 광선을 쏴 얼굴 위 점을 찾음 (--점찍기, 여자아나운서1 은 만들어 둠)
기본값(사용자 결정 2026-12-01): 피부결 보통(1.0) + (나) 살구색 피부톤(1.0) + 혈색 보통(1.0) — 기타샷·야외_오르빗·춤_따라하기·뉴스스튜디오가 GLB 를 불러온 뒤 1·4번에 항상 씀(끄는 옵션 없음, 사용자 2026-12-01)
다른 촬영 도구에서: `ns = {}; exec(open('실사3D/피부실감.py', encoding='utf-8').read().split('# ---- ' + '시험 촬영')[0], ns); ns['apply_all'](glb, mats)`
시험 사진: .bpy_venv/bin/python -I 실사3D/피부실감.py <인물.glb> <결과폴더> [--세기 1.0] [--피부톤 1.0(0=원래 색)] [--혈색 1.0|--혈색없음] [--눈썹 0.75(진하기 곱, 기본 BROW_K)] [--점찍기] [--샘플 64] [--크기 1024x1024]
  → 전_얼굴.png·후_얼굴.png·전_상반신.png·후_상반신.png
"""
import bpy, sys, os


def _skin_mask_nodes(nt, col_out, rb_min=0.04):
    """그림 색(RGB) → 피부일수록 1 (살구색: R 밝고, R>G>B, 붉은 기 알맞음). 남색 옷·검은 머리·흰 셔츠는 0"""
    N, L = nt.nodes, nt.links
    sep = N.new("ShaderNodeSeparateColor"); sep.name = "피부색나눔"; L.new(col_out, sep.inputs[0])
    def m(op, a, b, clamp=False):
        n = N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if isinstance(v, float): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    R, G, B = sep.outputs[0], sep.outputs[1], sep.outputs[2]
    rb = m("SUBTRACT", R, B)                                   # 붉은 기 (선형 색 공간)
    c1 = m("MULTIPLY", m("SUBTRACT", rb, rb_min), 12.0, True)    # R-B 가 충분 (흰 셔츠·회색 빠짐)
    c2 = m("MULTIPLY", m("SUBTRACT", 0.72, rb), 6.0, True)     # 너무 새빨간 것(입술 안쪽 등)은 약하게
    c3 = m("MULTIPLY", m("SUBTRACT", R, 0.12), 8.0, True)      # 밝기 (갈색 머리·남색 옷 빠짐)
    c4 = m("MULTIPLY", m("SUBTRACT", G, m("MULTIPLY", B, 1.05)), 25.0, True)   # G>B (남색·보라 빠짐)
    c5 = m("MULTIPLY", m("SUBTRACT", m("DIVIDE", G, m("MAXIMUM", R, 0.001)), 0.30), 8.0, True)  # 머리카락(갈색, G/R 낮음) 빠짐
    return m("MULTIPLY", m("MULTIPLY", m("MULTIPLY", c1, c2), m("MULTIPLY", c3, c4)), c5)


def unit_k(o):
    """모델 단위 크기: 1번·4번(키 1.903 단위)을 1 로. Rocketbox 2·3번은 센티미터 단위라 약 91"""
    sc_ = o.scale; d = o.dimensions
    h = max(d[i] / abs(sc_[i]) if sc_[i] else 0 for i in range(3))
    return h / 1.903


def _mat_k(mat):
    obs = [o for o in bpy.data.objects if o.type == "MESH" and mat.name in [m.name for m in o.data.materials if m]]
    return max((unit_k(o) for o in obs), default=1.0)


TONE_COLOR = (0.96, 0.86, 0.79)   # (나) 피부색: 하얀 도자기 색 → 자연스러운 살구색 (곱하기, 사용자 2026-12-01)


def apply_skin(strength=1.0, mats=None, tone=1.0):
    """그림을 쓰는 Principled 재질마다 피부 칸에 실감 효과를 덧붙임. strength 0~1.5, tone 0(원래 피부색)~1(살구색)"""
    done = 0
    for mat in (mats or bpy.data.materials):
        if not mat.use_nodes: continue
        nt = mat.node_tree; N, L = nt.nodes, nt.links
        bs = next((n for n in N if n.type == "BSDF_PRINCIPLED"), None)
        if bs is None or not bs.inputs["Base Color"].is_linked: continue
        col_out = bs.inputs["Base Color"].links[0].from_socket
        if "피부마스크" in N: continue
        K = _mat_k(mat)          # 모공·얼룩 노이즈는 모델 자기 좌표라 단위에 맞춤
        # Rocketbox(2·3번): 거칠기가 그림 없이 한 숫자(0.86, 무광)·반사 2배 → 1·4번처럼 광택(0.40~0.56)을 주면 각진 얼굴면마다
        #   번들거리는 얼룩이 생겼음(사용자 2026-12-01 2·3번 적용 때) → 무광 그대로 둘레로, 피부 칸도 조금 넓게(이마 옅은 곳이 남아 얼룩)
        flat = (not bs.inputs["Roughness"].is_linked) and bs.inputs["Roughness"].default_value > 0.7
        sk = _skin_mask_nodes(nt, col_out, 0.015 if flat else 0.04)
        mk = N.new("ShaderNodeMath"); mk.name = "피부마스크"; mk.operation = "MULTIPLY"; mk.use_clamp = True
        L.new(sk, mk.inputs[0]); mk.inputs[1].default_value = 1.0
        mask = mk.outputs[0]
        tc = N.new("ShaderNodeTexCoord")
        # ④ 옅은 색 얼룩: 큰 노이즈로 붉은 기·노란 기를 조금씩
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 18.0 / K; nz.inputs["Detail"].default_value = 3.0
        L.new(tc.outputs["Object"], nz.inputs["Vector"])
        ramp = N.new("ShaderNodeValToRGB"); L.new(nz.outputs["Fac"], ramp.inputs[0])
        ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[0].color = (1.0, 0.93, 0.90, 1)   # 붉은 기
        ramp.color_ramp.elements[1].position = 0.65; ramp.color_ramp.elements[1].color = (1.0, 0.99, 0.95, 1)   # 노란 기
        mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
        fac = N.new("ShaderNodeMath"); fac.operation = "MULTIPLY"; L.new(mask, fac.inputs[0]); fac.inputs[1].default_value = 0.6 * strength
        L.new(fac.outputs[0], mul.inputs["Factor"]); L.new(col_out, mul.inputs[6]); L.new(ramp.outputs["Color"], mul.inputs[7])
        out_col = mul.outputs[2]
        if tone > 0:   # 피부색 살구색으로 (피부 마스크 칸만)
            tm = N.new("ShaderNodeMix"); tm.data_type = "RGBA"; tm.blend_type = "MULTIPLY"; tm.name = "피부톤"
            tf = N.new("ShaderNodeMath"); tf.operation = "MULTIPLY"; L.new(mask, tf.inputs[0]); tf.inputs[1].default_value = tone
            L.new(tf.outputs[0], tm.inputs["Factor"]); L.new(out_col, tm.inputs[6]); tm.inputs[7].default_value = (*TONE_COLOR, 1); out_col = tm.outputs[2]
        L.new(out_col, bs.inputs["Base Color"])
        # ① 속살 빛 번짐
        sw = N.new("ShaderNodeMath"); sw.operation = "MULTIPLY"; L.new(mask, sw.inputs[0]); sw.inputs[1].default_value = min(1.0, 0.35 * strength)
        L.new(sw.outputs[0], bs.inputs["Subsurface Weight"])
        bs.subsurface_method = "RANDOM_WALK_SKIN"
        bs.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.20)
        bs.inputs["Subsurface Scale"].default_value = 0.006     # 미터 단위 (살 속 6mm 쯤)
        if "Subsurface IOR" in bs.inputs: bs.inputs["Subsurface IOR"].default_value = 1.4
        # ③ 피부 결 광택: 원래 거칠기(그림)와 피부 거칠기를 마스크로 섞음
        nr = N.new("ShaderNodeTexNoise"); nr.inputs["Scale"].default_value = 60.0 / K; nr.inputs["Detail"].default_value = 2.0
        L.new(tc.outputs["Object"], nr.inputs["Vector"])
        rr = N.new("ShaderNodeMapRange"); L.new(nr.outputs["Fac"], rr.inputs[0]); rr.inputs[3].default_value = 0.72 if flat else 0.40; rr.inputs[4].default_value = 0.84 if flat else 0.56
        rmix = N.new("ShaderNodeMix"); rmix.data_type = "FLOAT"; L.new(mask, rmix.inputs["Factor"])
        if bs.inputs["Roughness"].is_linked: L.new(bs.inputs["Roughness"].links[0].from_socket, rmix.inputs[2])
        else: rmix.inputs[2].default_value = bs.inputs["Roughness"].default_value
        L.new(rr.outputs[0], rmix.inputs[3]); L.new(rmix.outputs[0], bs.inputs["Roughness"])
        if "Specular IOR Level" in bs.inputs:
            sp = N.new("ShaderNodeMix"); sp.data_type = "FLOAT"; L.new(mask, sp.inputs["Factor"])
            sp.inputs[2].default_value = bs.inputs["Specular IOR Level"].default_value; sp.inputs[3].default_value = 0.25 if flat else 0.42
            L.new(sp.outputs[0], bs.inputs["Specular IOR Level"])
        # ② 모공·잔결: 아주 작은 노이즈 두 겹을 범프로 (원래 노멀 그림 위에)
        p1 = N.new("ShaderNodeTexNoise"); p1.inputs["Scale"].default_value = 2200.0 / K; p1.inputs["Detail"].default_value = 1.0
        p2 = N.new("ShaderNodeTexVoronoi"); p2.inputs["Scale"].default_value = 1400.0 / K
        for p in (p1, p2): L.new(tc.outputs["Object"], p.inputs["Vector"])
        pm = N.new("ShaderNodeMath"); pm.operation = "ADD"; L.new(p1.outputs["Fac"], pm.inputs[0]); L.new(p2.outputs["Distance"], pm.inputs[1])
        bump = N.new("ShaderNodeBump"); bump.inputs["Distance"].default_value = 0.00025
        st = N.new("ShaderNodeMath"); st.operation = "MULTIPLY"; L.new(mask, st.inputs[0]); st.inputs[1].default_value = 0.35 * strength
        L.new(st.outputs[0], bump.inputs["Strength"]); L.new(pm.outputs[0], bump.inputs["Height"])
        if bs.inputs["Normal"].is_linked: L.new(bs.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
        L.new(bump.outputs["Normal"], bs.inputs["Normal"])
        done += 1
    print(f"  피부 실감: 재질 {done}개 (세기 {strength}, 피부톤 {tone})")
    return done


BLUSH_COLOR = (0.97, 0.62, 0.60)      # 볼·코끝 붉은 기 (곱하기)
UNDER_EYE_COLOR = (0.86, 0.79, 0.82)  # 눈 밑 옅은 그늘 (보라 섞인 갈색)


def blush_json_path(glb):
    p_ = os.path.splitext(glb)[0] + ".혈색.json"
    if not os.path.exists(p_):                                          # models/ 는 깃에 없음 → 새 서버(분업 세션)는 저장소에 넣어 둔 복사본(실사3D/혈색자리/)을 씀
        r_ = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(glb)))), "실사3D", "혈색자리", os.path.basename(p_))
        if os.path.exists(r_): return r_
    return p_


def store_blush(json_path, strength=1.0):
    """혈색 json 의 점 둘레(가우스)로 꼭짓점 값 '혈색'·'눈밑'을 만듦 (메시 쉼 자세 좌표). 메시마다 저장"""
    import json, numpy as np
    pts = json.load(open(json_path, encoding="utf-8"))["점"]
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name != pts[0]["메시"]: continue
        me = o.data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        if me.shape_keys and len(me.shape_keys.key_blocks) > 1:            # 모양 키를 섞은 얼굴로 잼 — MPFB .blend 는 Basis 얼굴이 GLB(모양 키를 구운 것)보다 4~5cm 낮아 혈색이 이마에 갔음(4번, 2026-12-12)
            kb = me.shape_keys.key_blocks; base = np.empty(n * 3, np.float32); kb[0].data.foreach_get("co", base); base = base.reshape(-1, 3); co = base.copy()
            for k in kb[1:]:
                if k.mute or k.value == 0: continue
                kc = np.empty(n * 3, np.float32); k.data.foreach_get("co", kc); rk = np.empty(n * 3, np.float32); k.relative_key.data.foreach_get("co", rk)
                co += k.value * (kc.reshape(-1, 3) - rk.reshape(-1, 3))
        vals = {"혈색": np.zeros(n, np.float32), "눈밑": np.zeros(n, np.float32)}
        for p in pts:
            d2 = ((co - np.array(p["xyz"], np.float32)) ** 2).sum(1)
            w = p["세기"] * np.exp(-d2 / (p["반지름"] ** 2))
            v = vals[p["종류"]]; np.maximum(v, w, out=v)
        for k, v in vals.items():
            at = me.attributes.get(k) or me.attributes.new(k, "FLOAT", "POINT")
            at.data.foreach_set("value", np.clip(v * strength, 0, 1))
        print(f"  혈색: {o.name} 꼭짓점 {n}개 (혈색 최대 {vals['혈색'].max():.2f})")


def apply_blush(strength=1.0, json_path=None, mats=None):
    """apply_skin 다음에 부름: 피부 마스크 × 꼭짓점 값으로 볼·코끝 붉게, 눈 밑 살짝 어둡게"""
    if json_path: store_blush(json_path, strength)
    for mat in (mats or bpy.data.materials):
        nt = mat.node_tree if mat.use_nodes else None
        if nt is None or "피부마스크" not in nt.nodes or "혈색곱" in nt.nodes: continue
        N, L = nt.nodes, nt.links; bs = next(n for n in N if n.type == "BSDF_PRINCIPLED")
        cur = bs.inputs["Base Color"].links[0].from_socket
        # 혈색용 마스크는 느슨하게: 밝고(머리카락·남색 옷 아님) 갈색이 아니면 됨 — 피부 마스크를 그대로 쓰면
        #   그림의 가는 흰 긁힘 자국만 빠져 붉은 볼 위에 흰 줄로 드러났음
        sep = N["피부색나눔"]      # (glTF 가 넣은 거칠기 그림용 Separate Color 와 헷갈리지 않게 이름으로)
        def m(op, x, y):
            n = N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = op == "MULTIPLY"
            for i, v in enumerate((x, y)):
                if isinstance(v, float): n.inputs[i].default_value = v
                else: L.new(v, n.inputs[i])
            return n.outputs[0]
        R, G = sep.outputs[0], sep.outputs[1]
        mask = m("MULTIPLY", m("MULTIPLY", m("SUBTRACT", R, 0.25), 8.0), m("MULTIPLY", m("SUBTRACT", m("DIVIDE", G, m("MAXIMUM", R, 0.001)), 0.45), 8.0))
        for name, col in (("혈색", BLUSH_COLOR), ("눈밑", UNDER_EYE_COLOR)):
            at = N.new("ShaderNodeAttribute"); at.attribute_type = "GEOMETRY"; at.attribute_name = name
            f = N.new("ShaderNodeMath"); f.operation = "MULTIPLY"; f.use_clamp = True; L.new(at.outputs["Fac"], f.inputs[0]); L.new(mask, f.inputs[1])
            mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.name = name + "곱"
            L.new(f.outputs[0], mx.inputs["Factor"]); L.new(cur, mx.inputs[6]); mx.inputs[7].default_value = (*col, 1)
            cur = mx.outputs[2]
        L.new(cur, bs.inputs["Base Color"])
        # 붉은 곳은 빛 번짐도 조금 더 붉게 (피가 도는 살)
        bs.inputs["Subsurface Radius"].default_value = (1.0, 0.30, 0.18)


def pick_blush_points(cam, sc, picks, W, H, out_json):
    """화면 자리(px,py) 목록 → 얼굴 위 3D 점 (메시 자기 좌표) → json"""
    import json, mathutils
    dg = bpy.context.evaluated_depsgraph_get()
    fr = [cam.matrix_world @ v for v in cam.data.view_frame(scene=sc)]   # 오른쪽위·오른쪽아래·왼쪽아래·왼쪽위
    TR, BR, BL, TL = fr; res = []
    for name, kind, px, py, r, s in picks:
        tgt = TL + (TR - TL) * (px / W) + (BL - TL) * (py / H)
        hit, loc, nor, idx, ob, mw = sc.ray_cast(dg, cam.location, (tgt - cam.location).normalized())
        if not hit: print("  못 찾음", name); continue
        # 맞은 면의 꼭짓점 중 가장 가까운 것의 '원래(쉼 자세 데이터)' 좌표로 저장 — Rocketbox(2·3번)는 뼈대가 메시를 옮겨 놓아
        #   화면 위치를 그대로 거꾸로 바꾸면 데이터 좌표와 어긋났음(혈색 0)
        ev = ob.evaluated_get(dg); em = ev.to_mesh(); poly = em.polygons[idx]
        vi = min(poly.vertices, key=lambda i: (ev.matrix_world @ em.vertices[i].co - loc).length)
        lp = ob.data.vertices[vi].co.copy(); ev.to_mesh_clear()
        import numpy as np
        dco = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", dco); dco = dco.reshape(-1, 3)
        k_ = float((dco.max(0) - dco.min(0)).max()) / 1.903      # 데이터 좌표 기준 모델 단위
        res.append({"이름": name, "종류": kind, "메시": ob.name, "xyz": [round(v, 5) for v in lp], "반지름": round(r * k_, 5), "세기": s})
        print(f"  {name}: {ob.name} {tuple(round(v, 3) for v in loc)}")
    json.dump({"설명": "피부실감.py 혈색 자리 (메시 쉼 자세 좌표, 미터)", "점": res}, open(out_json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("  저장", out_json)


# 2·3번(Rocketbox)은 볼을 0.6 으로: 꼭짓점이 성겨(5천 개) 같은 값이면 볼이 더 넓고 진하게 보였음
# 시험 얼굴 사진(800×800, 시험 촬영 '얼굴' 카메라)에서 고른 자리: 이름, 종류, x, y, 반지름(모델 단위, 두 모델 모두 키 1.903), 세기
PICKS_800 = {}
PICKS_800["여자아나운서1"] = [   # 예전 1번(AI 메시) 자리 — 새 1번은 10번의 .혈색.json 을 그대로 씀
             ("왼볼", "혈색", 272, 515, 0.024, 0.8), ("오른볼", "혈색", 503, 515, 0.024, 0.8),
             ("코끝", "혈색", 383, 568, 0.010, 0.5), ("턱끝", "혈색", 385, 700, 0.015, 0.22),
             ("왼입꼬리", "혈색", 318, 625, 0.007, 0.25), ("오른입꼬리", "혈색", 462, 622, 0.007, 0.25),
             ("왼눈밑", "눈밑", 290, 465, 0.010, 0.55), ("오른눈밑", "눈밑", 495, 465, 0.010, 0.55)]
PICKS_800["여자아나운서4"] = [("왼볼", "혈색", 285, 500, 0.024, 0.8), ("오른볼", "혈색", 515, 500, 0.024, 0.8),
             ("코끝", "혈색", 400, 548, 0.010, 0.5), ("턱끝", "혈색", 400, 705, 0.015, 0.22),
             ("왼입꼬리", "혈색", 318, 600, 0.007, 0.25), ("오른입꼬리", "혈색", 487, 600, 0.007, 0.25),
             ("왼눈밑", "눈밑", 295, 440, 0.010, 0.55), ("오른눈밑", "눈밑", 500, 440, 0.010, 0.55)]


PICKS_800["여자아나운서7"] = [("왼볼", "혈색", 312, 318, 0.027, 0.85), ("오른볼", "혈색", 488, 318, 0.027, 0.85),   # MPFB 7번(사용자 2026-12-04 '피부질감도 기존 모델 참조'), 왼쪽은 앞머리에 가려 머리를 숨기고 찍음
             ("코끝", "혈색", 400, 282, 0.010, 0.45), ("턱끝", "혈색", 400, 452, 0.015, 0.22),
             ("왼입꼬리", "혈색", 348, 368, 0.007, 0.25), ("오른입꼬리", "혈색", 452, 368, 0.007, 0.25),
             ("왼눈밑", "눈밑", 320, 212, 0.010, 0.5), ("오른눈밑", "눈밑", 480, 212, 0.010, 0.5)]


def model_key(glb):
    """파일 이름 → 모델 이름 ('여자아나운서7_라벤더_촬영' → '여자아나운서7': 같은 사람의 옷판·촬영판도 같은 피부)"""
    return os.path.splitext(os.path.basename(glb))[0].split("_")[0]


AUTO_MODELS = {"여자아나운서1", "여자아나운서2", "여자아나운서4", "여자아나운서7", "여자아나운서8", "여자아나운서10", "여자아나운서12"}   # 촬영 도구가 자동으로 피부 실감을 입히는 모델 (사용자 2026-12-01 '피부 자동 적용은 1, 4 모델만', 2026-12-04 7번 더함) — 다른 모델은 원래 피부


# 살구색 피부톤 곱(모델별): 1·4번은 '피부색은 중간으로'(사용자 2026-12-05) — 원래 하얀 피부와 살구색의 가운데
TONE_K = {"여자아나운서4": 0.5}   # 1번은 2026-12-08 부터 10번 바탕 MPFB 모델 → 기본 값


def apply_lip_image(glb, mats=None):
    """<모델>.입술.png(애니3D/입술옮기기.py 가 다른 모델 입술 색으로 만든 입 둘레 그림, 투명도 = 덮는 정도)가 있으면
       몸 그물의 두 번째 UV(입술)로 피부 그림 위에 덮음 (사용자 2026-12-05 '모델 1의 입을 모델4에 적용해줘')"""
    lp = os.path.splitext(glb)[0] + ".입술.png"
    if not os.path.exists(lp): return
    for mat in (mats or bpy.data.materials):
        if not mat.use_nodes or mat.name != "Material_0" or "입술그림" in mat.node_tree.nodes: continue
        nt = mat.node_tree; N, L = nt.nodes, nt.links
        bs = next((n for n in N if n.type == "BSDF_PRINCIPLED"), None)
        if bs is None or not bs.inputs["Base Color"].is_linked: continue
        ob = next((o for o in bpy.data.objects if o.type == "MESH" and mat.name in [m.name for m in o.data.materials if m] and len(o.data.uv_layers) > 1), None)
        if ob is None: continue
        src = bs.inputs["Base Color"].links[0].from_socket
        uvn = N.new("ShaderNodeUVMap"); uvn.uv_map = ob.data.uv_layers[1].name
        im = N.new("ShaderNodeTexImage"); im.name = "입술그림"; im.image = bpy.data.images.load(lp); im.extension = "CLIP"
        im.image.colorspace_settings.name = "sRGB"; L.new(uvn.outputs[0], im.inputs[0])
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
        L.new(im.outputs["Alpha"], mx.inputs["Factor"]); L.new(src, mx.inputs[6]); L.new(im.outputs["Color"], mx.inputs[7])
        L.new(mx.outputs[2], bs.inputs["Base Color"])
        print("  입술 그림:", os.path.basename(lp), "UV", uvn.uv_map)


def apply_lipstick(glb, mats=None):
    """<모델>.립스틱.png(립스틱_GLB.py 로 입술을 칠한 피부 그림)가 있으면 몸 재질의 피부 그림을 바꿔 끼움 (사용자 2026-12-05 '1,4번 립스틱')"""
    apply_lip_image(glb, mats)
    lp = os.path.splitext(glb)[0] + ".립스틱.png"
    if not os.path.exists(lp): return
    for mat in (mats or bpy.data.materials):
        if not mat.use_nodes or mat.name != "Material_0": continue
        bs = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bs is None or not bs.inputs["Base Color"].is_linked: continue
        tex = bs.inputs["Base Color"].links[0].from_node
        if tex.type != "TEX_IMAGE" or tex.image is None or tex.image.name == "립스틱": continue
        old = tex.image; new = bpy.data.images.load(lp); new.name = "립스틱"; new.colorspace_settings.name = old.colorspace_settings.name
        for n_ in mat.node_tree.nodes:
            if n_.type == "TEX_IMAGE" and n_.image == old: n_.image = new
        print("  립스틱 그림:", os.path.basename(lp))


# 입속(사용자 2026-12-05 '1,4번은 다른 모델 입속처럼'): 1·4번(AI 메시)은 입 안 그물이 없어 벌리면 새까맸음
#   → MPFB(7·8번) 입속처럼 짙은 장밋빛: 입술 바로 뒤 둥근 막(머리 뼈 따라감, 야외_오르빗 --입속 과 같은 방법) + 원래 입속 재질 색도 같게
MOUTH_MODELS = {"여자아나운서4"}   # 새 1번(MPFB, 2026-12-08)은 입속이 있음
MOUTH_COLOR = (0.40, 0.17, 0.17)     # 화면 색(0~1) — 8번 입속을 보고 맞춤
# 입술 안쪽 살(Mouth_Inside, 이 앞 입술 뒤 띠): 4번은 벌리면 윗입술과 이 사이가 검은 띠로 보였음(그늘진 뒷면)
#   → 입술 안쪽 분홍 + 조금 더 빛 (사용자 2026-12-05 '모델4는 윗입술 검은 띠를 수정해줘'; 숨기면 입꼬리 쪽이 새까매지고 빛만 키우면 갈색 띠가 남았음)
INNER_LIP = {"여자아나운서4": ((0.72, 0.38, 0.38), 0.5)}


def apply_mouth(mats=None, col=MOUTH_COLOR, inner=None):
    import bmesh, mathutils
    lin = tuple(c ** 2.2 for c in col)
    for mat in bpy.data.materials:          # 원래 입속 재질(Mouth_Inside 짙은 빨강·Mouth_Interior_Dark 검정)도 같은 색
        if mat.use_nodes and mat.name.startswith(("Mouth_Inside", "Mouth_Interior", "틈막음_어두움")):   # 틈막음_어두움 = 입술 사이 줄에 걸친 면(벌리면 보이는 검은 띠)
            bs = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bs is not None and not bs.inputs["Base Color"].is_linked:
                c_, e_ = (tuple(c ** 2.2 for c in inner[0]), inner[1]) if inner and mat.name.startswith("Mouth_Inside") else (lin, 0.25)
                bs.inputs["Base Color"].default_value = (*c_, 1); bs.inputs["Roughness"].default_value = 0.55
                # 입 안은 빛이 거의 안 들어 색을 바꿔도 새까맸음(광선으로 보니 Mouth_Inside 뒷면 그늘) → 막처럼 살짝 빛
                bs.inputs["Emission Color"].default_value = (*c_, 1); bs.inputs["Emission Strength"].default_value = e_
    obs = [o for o in bpy.data.objects if o.type == "MESH" and (mats is None or any(m in mats for m in o.data.materials if m))]
    bodyM = max((o for o in obs if o.data.shape_keys and "MouthOpen" in o.data.shape_keys.key_blocks), key=lambda o: len(o.data.vertices), default=None)
    if bodyM is None or "입속" in bpy.data.objects: return
    kb_ = bodyM.data.shape_keys.key_blocks; mw_ = bodyM.matrix_world
    import numpy as np
    n = len(bodyM.data.vertices); b0 = np.empty(n * 3, np.float32); k1 = np.empty(n * 3, np.float32)
    kb_["Basis"].data.foreach_get("co", b0); kb_["MouthOpen"].data.foreach_get("co", k1); b0 = b0.reshape(-1, 3); k1 = k1.reshape(-1, 3)
    idx = np.where(np.linalg.norm(k1 - b0, axis=1) > 0.002 / max(mw_.to_scale()))[0]
    if not len(idx): return
    mv = [mw_ @ mathutils.Vector(b0[i]) for i in idx]
    fy0 = min(v.y for v in mv); lp = [v for v in mv if v.y < fy0 + 0.010]          # 입술 앞쪽만
    cx_ = sum(v.x for v in lp) / len(lp); cz_ = sum(v.z for v in lp) / len(lp)
    wd_ = (max(v.x for v in lp) - min(v.x for v in lp)) * 0.40     # 더 크게(0.55·높이 1.8cm)하면 막이 턱 밖·이 앞으로 나왔음
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=1.0)
    for v in bm.verts: v.co = mathutils.Vector((cx_ + v.co.x * wd_, fy0 + 0.024 + v.co.y * 0.014, cz_ + v.co.z * 0.012))
    me_ = bpy.data.meshes.new("입속"); bm.to_mesh(me_); bm.free()
    ob_ = bpy.data.objects.new("입속", me_); bpy.context.scene.collection.objects.link(ob_)
    mt_ = bpy.data.materials.new("입속"); mt_.use_nodes = True; bs_ = mt_.node_tree.nodes["Principled BSDF"]
    bs_.inputs["Base Color"].default_value = (*lin, 1); bs_.inputs["Roughness"].default_value = 0.55
    bs_.inputs["Emission Color"].default_value = (*lin, 1); bs_.inputs["Emission Strength"].default_value = 0.25   # 그늘에서도 색이 보이게 살짝
    me_.materials.append(mt_)
    am_ = next((m for m in bodyM.modifiers if m.type == "ARMATURE"), None)
    inv_ = mw_.inverted()
    for v in me_.vertices: v.co = inv_ @ v.co
    ob_.parent = bodyM.parent; ob_.matrix_parent_inverse = bodyM.matrix_parent_inverse.copy(); ob_.matrix_basis = bodyM.matrix_basis.copy()
    if am_:
        ob_.vertex_groups.new(name="Head").add(list(range(len(me_.vertices))), 1.0, "REPLACE")
        m2_ = ob_.modifiers.new("Armature", "ARMATURE"); m2_.object = am_.object
    print("  입속 막:", tuple(round(c, 3) for c in (cx_, fy0, cz_)), "폭", round(wd_ * 2, 3))


def lip_matte(mats=None, rough=0.75):
    """립스틱 칠한 곳(붉은 기가 아주 강한 곳: G/R 낮음)만 거칠기를 올려 무광으로 — 4번은 입술 그물의 작은 요철마다 번들거려
       하얀 반점처럼 보였음 (사용자 2026-12-05 '요철이 있으면 메꾸고'). apply_skin 다음에 부름"""
    for mat in (mats or bpy.data.materials):
        if not mat.use_nodes or mat.name != "Material_0" or "립스틱무광" in mat.node_tree.nodes: continue
        nt = mat.node_tree; N, L = nt.nodes, nt.links
        bs = next((n for n in N if n.type == "BSDF_PRINCIPLED"), None)
        if bs is None or not bs.inputs["Base Color"].is_linked: continue
        sep = N.new("ShaderNodeSeparateColor"); L.new(bs.inputs["Base Color"].links[0].from_socket, sep.inputs[0])
        dv = N.new("ShaderNodeMath"); dv.operation = "DIVIDE"; L.new(sep.outputs[1], dv.inputs[0])
        mx = N.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; L.new(sep.outputs[0], mx.inputs[0]); mx.inputs[1].default_value = 0.001; L.new(mx.outputs[0], dv.inputs[1])
        sb = N.new("ShaderNodeMath"); sb.operation = "SUBTRACT"; sb.inputs[0].default_value = 0.35; L.new(dv.outputs[0], sb.inputs[1])
        mk = N.new("ShaderNodeMath"); mk.operation = "MULTIPLY"; mk.use_clamp = True; L.new(sb.outputs[0], mk.inputs[0]); mk.inputs[1].default_value = 5.0
        mix = N.new("ShaderNodeMix"); mix.data_type = "FLOAT"; mix.name = "립스틱무광"; L.new(mk.outputs[0], mix.inputs["Factor"])
        r_ = bs.inputs["Roughness"]
        if r_.is_linked: L.new(r_.links[0].from_socket, mix.inputs[2])
        else: mix.inputs[2].default_value = r_.default_value
        mix.inputs[3].default_value = rough; L.new(mix.outputs[0], r_)
        print("  립스틱 무광:", mat.name)


# 혈색 진하기 곱(모델별): 1·4번은 '혈색 조금 더 진하게'(사용자 2026-12-05) — 볼 가운데는 1 에서 멈춤
BLUSH_K = {"여자아나운서4": 1.5, "여자아나운서7": 1.3}   # 7번: 사용자 2026-12-10 '얼굴은 사람처럼 핏기있게' (1.0·1.6 비교 → 1.3, 혈색 자리는 혈색자리_눈기준.py)


# 눈썹 진하기(투명도 곱): 8번은 '눈썹은 좀 연하게'(사용자 2026-12-05) — 얼굴형_바꾸기 때 1.6배로 올린 진하기를 낮춤
BROW_K = {"여자아나운서8": 0.75, "여자아나운서10": 0.75, "여자아나운서1": 0.75}   # 0.6 은 거의 안 보였음


def apply_brow(k, mats=None):
    """눈썹 재질(이름에 eyebrow)의 진하기 곱(1.6배)에 k 를 곱함 — k<1 이면 연하게"""
    for mat in (mats or bpy.data.materials):
        if "eyebrow" not in mat.name.lower() or not mat.use_nodes: continue
        nt = mat.node_tree; bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bs is None or "눈썹연하게" in nt.nodes: continue
        # MPFB 눈썹은 그림 투명도에 1.6배(Math)를 곱해 진하게 해 둠(.blend·GLB 모두) → 그 값만 낮춤 (한 번만, 이름 '눈썹연하게')
        a_ = bs.inputs["Alpha"]; src_ = a_.links[0].from_node if a_.is_linked else None
        if src_ is None or src_.type != "MATH" or src_.operation != "MULTIPLY" or src_.inputs[1].is_linked: continue
        v0 = src_.inputs[1].default_value; src_.inputs[1].default_value = v0 * k; src_.name = "눈썹연하게"
        print(f"  눈썹: {mat.name} 진하기 {v0:.2f} → {v0 * k:.2f}")


def flatten_group_skin(mats=None):
    """MPFB 가 만든 .blend 의 몸 재질은 묶음(그룹 노드) 하나라 Principled 가 겉에 없어 피부 실감·혈색이 몸을 건너뛰었음(2026-12-05, 10번 바이올린 자세에서 찾음)
    → 묶음 안 피부 그림(DiffuseTexture)을 Principled 한 겹으로 풀어 GLB 로 내보냈을 때와 같은 모양으로 만듦"""
    for m in list(mats or bpy.data.materials):
        nt = m.node_tree if m.use_nodes else None
        if nt is None or any(n.type == "BSDF_PRINCIPLED" for n in nt.nodes): continue
        g = next((n for n in nt.nodes if n.type == "GROUP" and n.node_tree), None)
        img = next((n.image for n in g.node_tree.nodes if n.type == "TEX_IMAGE" and n.name == "DiffuseTexture"), None) if g else None
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if img is None or out is None: continue
        nt.nodes.remove(g); bs = nt.nodes.new("ShaderNodeBsdfPrincipled"); tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img
        nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"]); nt.links.new(tx.outputs["Alpha"], bs.inputs["Alpha"]); bs.inputs["Roughness"].default_value = 0.45
        nt.links.new(bs.outputs[0], out.inputs["Surface"]); print("  묶음 피부 재질 풀기:", m.name)


EYE_GLOSS = {"거칠기": 0.25, "겉막거칠기": 0.015, "겉막IOR": 1.4, "바탕반사": 0.1, "겉막세기": 1.0}   # 겉막IOR 1.75 → 1.4(사용자 2026-12-10 '눈은 맨우측 짙은색': 짙은 눈동자가 회색 반사에 덮이지 않게), 바탕반사: 눈알 바탕의 흐린 반사(짙은 눈동자가 회색으로 덮여 보였음, 2026-12-10) — 또렷한 빛점은 겉막이 냄   # 1.75 는 짙은 눈동자가 회색으로 덮여 보여 1.4 로 (사용자 2026-12-10 "눈은 맨우측 짙은색")


def apply_eye_gloss(mats=None):
    """눈알 반사(사용자 2026-12-10 '눈반사도 눈깜빡임처럼 기본으로 넣어줘. 모든모델에 적용되게'): 따로 된 눈알(MakeHuman 'high-poly',
       이름에 eye 가 든 눈알 재질 — 눈썹·속눈썹·그림자 빼고)에 매끈한 겉막(코트)을 입혀 수정체·각막에 빛이 맺힘. 원래 거칠기 0.7 이라 인형 눈 같았음.
       눈알이 얼굴 그림에 그려진 모델(2·3번)은 촬영 도구의 eye_wet(바이올린_움직임)이 따로 함"""
    n = 0
    for o in bpy.data.objects:
        if o.type != "MESH": continue
        for m in o.data.materials:
            if m is None or not m.use_nodes or (mats is not None and m not in mats): continue
            nm = (o.name + " " + m.name).lower()
            if not ("high-poly" in nm or "eyeball" in nm or ("eye" in nm and not any(k in nm for k in ("brow", "lash", "shadow", "lid")))): continue
            for bs in [x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"]:
                if "Coat Weight" not in bs.inputs or bs.inputs["Coat Weight"].is_linked: continue
                if not bs.inputs["Roughness"].is_linked: bs.inputs["Roughness"].default_value = min(bs.inputs["Roughness"].default_value, EYE_GLOSS["거칠기"])
                if "Specular IOR Level" in bs.inputs and not bs.inputs["Specular IOR Level"].is_linked: bs.inputs["Specular IOR Level"].default_value = EYE_GLOSS["바탕반사"]
                bs.inputs["Coat Weight"].default_value = EYE_GLOSS["겉막세기"]; bs.inputs["Coat Roughness"].default_value = EYE_GLOSS["겉막거칠기"]; bs.inputs["Coat IOR"].default_value = EYE_GLOSS["겉막IOR"]; n += 1
    if n: print("  눈알 반사(겉막):", n, "곳")


def apply_all(glb, mats=None, strength=1.0, tone=1.0, blush=1.0):
    """촬영 도구용 한 번에: 피부결 + 피부톤 + 혈색(<인물>.혈색.json 이 있으면). mats = 인물 재질만 (배경 사진 재질이 피부로 잘못 잡히지 않게)
       눈알 반사는 모든 모델에 (피부 실감 자동 모델이 아니어도)"""
    apply_eye_gloss(mats)
    if model_key(glb) not in AUTO_MODELS or "마네킹" in os.path.basename(glb):   # 마네킹(한 색)은 피부 아님
        print("  피부 실감: 원래 피부 그대로 (", os.path.basename(glb), ")"); return
    flatten_group_skin(mats)
    apply_lipstick(glb, mats)
    if model_key(glb) in MOUTH_MODELS: apply_mouth(mats, inner=INNER_LIP.get(model_key(glb)))
    apply_skin(strength, mats=mats, tone=tone * TONE_K.get(model_key(glb), 1.0))
    if any(os.path.exists(os.path.splitext(glb)[0] + x) for x in (".립스틱.png", ".입술.png")): lip_matte(mats)
    bj = blush_json_path(glb)
    if blush > 0 and not os.path.exists(bj) and os.path.exists(glb):      # 혈색 자리가 없으면 눈 자리에서 자동으로 만듦(사용자 2026-12-11 '핏기와 수정체 반사는 기본으로') — 새 서버·새 모델도 핏기가 빠지지 않게
        import subprocess
        _sc = os.path.join(os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else "실사3D", "혈색자리_눈기준.py")
        if not os.path.exists(_sc): _sc = os.path.join("실사3D", "혈색자리_눈기준.py")
        try: subprocess.run([sys.executable, "-I", _sc, glb], capture_output=True, timeout=600); print("  혈색 자리 새로 만듦:", os.path.basename(bj), os.path.exists(bj))
        except Exception as e_: print("  혈색 자리 만들기 실패:", e_)
    if blush > 0 and os.path.exists(bj): apply_blush(blush * BLUSH_K.get(model_key(glb), 1.0), bj, mats=mats); print(f"  혈색: {blush * BLUSH_K.get(model_key(glb), 1.0):.2f} ({os.path.basename(bj)})", flush=True)
    elif blush > 0: print("  혈색 자리 없음(", os.path.basename(bj), ") — 피부결·피부톤만")
    if model_key(glb) in BROW_K: apply_brow(BROW_K[model_key(glb)], mats=mats)



# ---- 시험 촬영 ----
if __name__ == "__main__":
    import mathutils
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    glb, out = a[0], a[1]; os.makedirs(out, exist_ok=True)
    def opt(k, d): return a[a.index(k) + 1] if k in a else d
    S = float(opt("--세기", "1.0")); SPP = int(opt("--샘플", "64")); W, H = map(int, opt("--크기", "1024x1024").split("x"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Base Contrast"
    wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True
    wd.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.64, 0.68, 1); wd.node_tree.nodes["Background"].inputs[1].default_value = 0.35
    bpy.ops.import_scene.gltf(filepath=glb)
    objs = [o for o in sc.objects if o.type == "MESH"]
    zt = max((o.matrix_world @ mathutils.Vector(c)).z for o in objs for c in o.bound_box)
    fz = zt - 0.15                                    # 눈 높이 (머리 꼭대기 15cm 아래)
    def light(name, loc, energy, size, color=(1, 1, 1)):
        l = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA")); l.data.energy = energy; l.data.size = size; l.data.color = color
        l.location = loc; l.rotation_euler = (mathutils.Vector((0, 0, fz)) - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(l)
    light("key", (-0.9, -1.4, fz + 0.6), float(opt("--빛", "90")), 1.0, (1.0, 0.96, 0.9))     # 왼쪽 위 큰 부드러운 빛
    light("fill", (1.2, -1.2, fz), float(opt("--빛", "90")) * 0.3, 1.5, (0.9, 0.95, 1.0))
    light("rim", (0.6, 1.2, fz + 0.5), 120, 0.8)                         # 뒤에서 머리·어깨 테두리
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    shots = {"얼굴": ((0, -0.80, fz + 0.0), (0, 0, fz - 0.06), 85), "상반신": ((0, -1.9, fz - 0.15), (0, 0, fz - 0.28), 70)}
    def render(tag):
        for k, (p, t, lens) in shots.items():
            cam.location = p; cam.data.lens = lens
            cam.rotation_euler = (mathutils.Vector(t) - mathutils.Vector(p)).to_track_quat("-Z", "Y").to_euler()
            sc.render.filepath = os.path.join(out, f"{tag}_{k}.png"); bpy.ops.render.render(write_still=True); print("  찍음", sc.render.filepath)
    if "--점찍기" in a:
        p, t, lens = shots["얼굴"]; cam.location = p; cam.data.lens = lens
        cam.rotation_euler = (mathutils.Vector(t) - mathutils.Vector(p)).to_track_quat("-Z", "Y").to_euler(); bpy.context.view_layer.update()
        hid_ = [o for o in sc.objects if any(k in o.name.lower() for k in ("bob", "hair", "ponytail", "braid"))]   # 앞머리가 얼굴을 덮은 모델: 머리를 숨기고 피부를 찍음
        for o in hid_: o.hide_viewport = True
        bpy.context.view_layer.update()
        pick_blush_points(cam, sc, PICKS_800[model_key(glb)], 800, 800, blush_json_path(glb))
        for o in hid_: o.hide_viewport = False
    if "--후만" not in a: render("전")
    apply_lipstick(glb)
    if model_key(glb) in MOUTH_MODELS: apply_mouth(inner=INNER_LIP.get(model_key(glb)))
    apply_skin(S, tone=float(opt("--피부톤", str(TONE_K.get(model_key(glb), 1.0)))))
    if any(os.path.exists(os.path.splitext(glb)[0] + x) for x in (".립스틱.png", ".입술.png")): lip_matte()
    BJ = blush_json_path(glb)
    if "--혈색없음" not in a and os.path.exists(BJ): apply_blush(float(opt("--혈색", str(BLUSH_K.get(model_key(glb), 1.0)))), BJ)
    bk = float(opt("--눈썹", str(BROW_K.get(model_key(glb), 1.0))))
    if bk != 1.0: apply_brow(bk)
    render("후")
