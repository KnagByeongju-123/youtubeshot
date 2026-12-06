"""실제 같은 바이올린 재질 (사용자 2026-12-04 '바이올린 텍스처를 실제처럼')
   바이올린 몸통 메시(Cylinder) 하나에 면 방향으로 나눠 나무를 입힘 — 이미지 없이 Blender 절차 텍스처만(파일 받을 것 없음)
   · 앞판 = 가문비나무: 긴 쪽을 따라 가는 나뭇결 줄(약 2mm 간격, 조금씩 굽음), 황금빛 호박색 니스
   · 뒤판·옆판·목·스크롤 = 단풍나무: 결을 가로지르는 물결무늬(플레임, '호랑이 줄'), 붉은 갈색 니스 — 보는 각도에 따라 줄이 밝았다 어두워짐
   · 니스: 맑은 겉칠(코트) + 살짝 호박색, 테두리·모서리는 더 짙게(오래 만진 악기처럼), 가운데는 조금 밝게 닳음
   · 지판·줄감개 = 흑단(거의 검은 나무, 은은한 결), 브리지 = 밝은 단풍나무(무늬 반점, 니스 없음), 줄 = 금속(E 은빛, 나머지 감은 줄은 조금 따뜻한 빛)
   · 이 모델엔 지판이 따로 없어(줄 밑이 나무색) → 너트부터 몸통 위까지 흑단 지판을 새로 얹음(줄 바로 밑, 위가 둥근 판)
   사용: exec 해서 apply(sc) — 바이올린_오르빗샷.py 가 인물을 불러온 뒤 부름 (--바이올린재질 0 이면 예전 재질)"""
import bpy, math
from mathutils import Vector as V


def _n(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n


def _bsdf(m):
    m.use_nodes = True; nt = m.node_tree; b = nt.nodes.get("Principled BSDF")
    if b is None:
        nt.nodes.clear(); b = nt.nodes.new("ShaderNodeBsdfPrincipled"); o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(b.outputs[0], o.inputs[0])
    return nt, b


def _coat(b, w=1.0, r=0.05):
    for k, v in (("Coat Weight", w), ("Coat Roughness", r), ("Coat IOR", 1.52)):
        if k in b.inputs: b.inputs[k].default_value = v
    if "Coat Tint" in b.inputs: b.inputs["Coat Tint"].default_value = (1.0, 0.93, 0.80, 1)


def wood(name):
    """앞판(가문비)·뒤판(단풍 플레임)을 면 방향으로 섞은 나무 + 니스. 메시 로컬: y = 긴 축, x = 폭, +z = 앞판 쪽"""
    m = bpy.data.materials.new(name); nt, b = _bsdf(m); L = nt.links.new
    tc = _n(nt, "ShaderNodeTexCoord"); sep_n = _n(nt, "ShaderNodeSeparateXYZ"); L(tc.outputs["Normal"], sep_n.inputs[0])
    front = _n(nt, "ShaderNodeMapRange", **{"From Min": 0.35, "From Max": 0.75}); L(sep_n.outputs["Z"], front.inputs["Value"])   # 1 = 앞판
    # 가문비 결: x 를 따라 바뀌는 줄(긴 쪽 y 로 뻗음), 조금 굽게
    mpS = _n(nt, "ShaderNodeMapping"); mpS.inputs["Scale"].default_value = (1.0, 0.08, 1.0); L(tc.outputs["Object"], mpS.inputs["Vector"])
    wvS = _n(nt, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="X", Scale=1.2, Distortion=2.0, Detail=3.0, **{"Detail Scale": 0.6})
    L(mpS.outputs[0], wvS.inputs["Vector"])
    late = _n(nt, "ShaderNodeMath", operation="POWER"); late.inputs[1].default_value = 3.5; L(wvS.outputs["Fac"], late.inputs[0])   # 늦은 나이테(가늘고 짙은 줄)
    rS = _n(nt, "ShaderNodeValToRGB"); rS.color_ramp.elements[0].color = (0.30, 0.10, 0.024, 1); rS.color_ramp.elements[1].color = (0.20, 0.060, 0.015, 1)
    L(late.outputs[0], rS.inputs["Fac"])
    # 단풍 플레임: 긴 쪽(y)을 따라 되풀이되는 가로 물결, 비스듬히 + 잡음으로 일렁임
    mpM = _n(nt, "ShaderNodeMapping"); mpM.inputs["Rotation"].default_value = (0, 0, math.radians(14)); mpM.inputs["Scale"].default_value = (0.25, 1.0, 1.0)
    L(tc.outputs["Object"], mpM.inputs["Vector"])
    wvM = _n(nt, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="Y", Scale=0.55, Distortion=6.0, Detail=4.0, **{"Detail Scale": 1.2, "Detail Roughness": 0.6})
    L(mpM.outputs[0], wvM.inputs["Vector"])
    rM = _n(nt, "ShaderNodeValToRGB"); rM.color_ramp.elements[0].color = (0.085, 0.020, 0.006, 1); rM.color_ramp.elements[1].color = (0.30, 0.085, 0.022, 1)
    rM.color_ramp.elements[0].position = 0.35; rM.color_ramp.elements[1].position = 0.75
    L(wvM.outputs["Fac"], rM.inputs["Fac"])
    # 결 위에 얼룩·닳음(큰 잡음): 가운데는 밝게, 모서리(오목·볼록이 큰 곳)는 짙게
    nzB = _n(nt, "ShaderNodeTexNoise", Scale=0.18, Detail=4.0); L(tc.outputs["Object"], nzB.inputs["Vector"])
    mixW = _n(nt, "ShaderNodeMix", data_type="RGBA"); L(front.outputs["Result"], mixW.inputs["Factor"]); L(rM.outputs["Color"], mixW.inputs[6]); L(rS.outputs["Color"], mixW.inputs[7])
    wr = _n(nt, "ShaderNodeMapRange", **{"From Min": 0.3, "From Max": 0.7, "To Min": 0.8, "To Max": 1.12}); L(nzB.outputs["Fac"], wr.inputs["Value"])
    wc = _n(nt, "ShaderNodeCombineColor"); [L(wr.outputs["Result"], wc.inputs[i]) for i in range(3)]
    wear = _n(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); wear.inputs["Factor"].default_value = 1.0   # 얼룩·닳음: 밝기만 ±
    L(mixW.outputs[2], wear.inputs[6]); L(wc.outputs[0], wear.inputs[7])
    try:
        geo = _n(nt, "ShaderNodeNewGeometry"); edge = _n(nt, "ShaderNodeMapRange", **{"From Min": 0.48, "From Max": 0.62, "To Min": 1.0, "To Max": 0.55})
        L(geo.outputs["Pointiness"], edge.inputs["Value"])                   # 볼록한 모서리 = 닳아 밝게? (Cycles) → 짙게 테두리 효과는 반대로
        dark = _n(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); dark.inputs["Factor"].default_value = 1.0
        L(wear.outputs[2], dark.inputs[6]); cc = _n(nt, "ShaderNodeCombineColor"); [L(edge.outputs["Result"], cc.inputs[i]) for i in range(3)]; L(cc.outputs[0], dark.inputs[7])
        col = dark.outputs[2]
    except Exception:
        col = wear.outputs[2]
    L(col, b.inputs["Base Color"])
    # 플레임은 보는 각도에 따라 반짝임이 달라짐 → 거칠기를 줄무늬로 조금 바꿈, 결은 살짝 도드라지게(범프)
    rg = _n(nt, "ShaderNodeMapRange", **{"To Min": 0.30, "To Max": 0.18}); L(wvM.outputs["Fac"], rg.inputs["Value"]); L(rg.outputs["Result"], b.inputs["Roughness"])
    bm = _n(nt, "ShaderNodeBump", Strength=0.06, Distance=0.02); bsrc = _n(nt, "ShaderNodeMix", data_type="FLOAT"); L(front.outputs["Result"], bsrc.inputs["Factor"])
    L(wvM.outputs["Fac"], bsrc.inputs[2]); L(late.outputs[0], bsrc.inputs[3]); L(bsrc.outputs[0], bm.inputs["Height"]); L(bm.outputs["Normal"], b.inputs["Normal"])
    if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = 0.45
    _coat(b, 1.0, 0.045)
    return m


def ebony(name, rough=0.28, coat=0.25):
    m = bpy.data.materials.new(name); nt, b = _bsdf(m); L = nt.links.new
    tc = _n(nt, "ShaderNodeTexCoord"); mp = _n(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.0, 0.15, 2.0); L(tc.outputs["Object"], mp.inputs["Vector"])
    nz = _n(nt, "ShaderNodeTexNoise", Scale=6.0, Detail=6.0); L(mp.outputs[0], nz.inputs["Vector"])
    r = _n(nt, "ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (0.010, 0.008, 0.007, 1); r.color_ramp.elements[1].color = (0.045, 0.030, 0.022, 1)
    L(nz.outputs["Fac"], r.inputs["Fac"]); L(r.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough; _coat(b, coat, 0.15)
    return m


def bridge_maple(name):
    m = bpy.data.materials.new(name); nt, b = _bsdf(m); L = nt.links.new
    tc = _n(nt, "ShaderNodeTexCoord"); vo = _n(nt, "ShaderNodeTexVoronoi", Scale=9.0); L(tc.outputs["Object"], vo.inputs["Vector"])
    r = _n(nt, "ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (0.62, 0.45, 0.27, 1); r.color_ramp.elements[1].color = (0.80, 0.64, 0.42, 1)
    r.color_ramp.elements[0].position = 0.05; r.color_ramp.elements[1].position = 0.25
    L(vo.outputs["Distance"], r.inputs["Fac"]); L(r.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.55
    return m


def metal(name, col, rough):
    m = bpy.data.materials.new(name); nt, b = _bsdf(m)
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Metallic"].default_value = 1.0; b.inputs["Roughness"].default_value = rough
    if "Anisotropic" in b.inputs: b.inputs["Anisotropic"].default_value = 0.6
    return m


def fingerboard(vio, strings, mat):
    """너트부터 몸통 위까지 흑단 지판(줄 바로 밑). strings = 줄 메시(바이올린 부모 좌표: z 긴 축, -y 앞)"""
    me = strings.data; ML = strings.matrix_local
    P = [ML @ v.co for v in me.vertices]
    nut_z, nut_y = 25.0, None
    ys = [p for p in P if abs(p.z - nut_z) < 0.6]
    nut_y = min(p.y for p in ys) if ys else -1.97
    br = min(P, key=lambda p: p.y)                                       # 브리지 꼭대기
    def ystr(z): return nut_y + (br.y - nut_y) * (nut_z - z) / (nut_z - br.z)
    Z0, Z1 = nut_z - 0.15, nut_z - 31.0                                  # 지판 길이 ≈ 27cm (1 = 8.7mm)
    W0, W1 = 1.45, 2.45                                                  # 반폭: 너트 24mm → 끝 42mm
    G0, G1 = 0.25, 0.17                                                  # 줄과 지판 사이 높이(너트 쪽 낮게)
    TH = 0.65; SEG = 10; vs = []; fs = []
    for i, z in enumerate((Z0, Z1)):
        w = W0 if i == 0 else W1; g = G0 if i == 0 else G1; top = ystr(z) + g
        for k in range(SEG + 1):
            u = -1 + 2 * k / SEG; x = u * w; y = top + 0.18 * u * u          # 위가 둥근 판(가운데가 줄 쪽으로 솟음)
            vs.append((x, y, z))
        for k in range(SEG + 1):
            u = -1 + 2 * k / SEG; vs.append((u * w * 0.92, top + TH, z))
    n = SEG + 1
    def idx(end, layer, k): return end * 2 * n + layer * n + k
    for k in range(SEG):
        fs.append((idx(0, 0, k), idx(0, 0, k + 1), idx(1, 0, k + 1), idx(1, 0, k)))      # 윗면
        fs.append((idx(0, 1, k + 1), idx(0, 1, k), idx(1, 1, k), idx(1, 1, k + 1)))      # 밑면
    for k_ in (0, SEG):                                                   # 옆면
        fs.append((idx(0, 0, k_), idx(1, 0, k_), idx(1, 1, k_), idx(0, 1, k_)))
    for e in (0, 1):                                                      # 양 끝
        fs.append(tuple([idx(e, 0, k) for k in range(n)] + [idx(e, 1, k) for k in reversed(range(n))]))
    mesh = bpy.data.meshes.new("지판"); mesh.from_pydata(vs, [], fs); mesh.validate(); mesh.materials.append(mat)
    for p in mesh.polygons: p.use_smooth = False
    ob = bpy.data.objects.new("지판", mesh); bpy.context.scene.collection.objects.link(ob); ob.parent = vio; ob.matrix_parent_inverse.identity()
    bv = ob.modifiers.new("모서리", "BEVEL"); bv.width = 0.08; bv.segments = 2
    return ob


def f_holes(vio, body, bridge):
    """앞판 f홀 두 개(사용자 2026-12-06 '바이올린 울림통이 구멍이 나 있어? 없으면 추가'): 몸통이 한 덩어리라 실제로 뚫지 않고,
       앞판 겉면에 꼭 붙는 얇은 f 모양(안쪽이 어두운 구멍 빛깔)을 얹음. 치수는 실제 바이올린(mm) — 브리지 선이 f홀 가운데 홈에 옴
       · 위 눈 반지름 3.4mm(두 위 눈 사이 42mm), 아래 눈 4.6mm, 줄기는 S 자로 굽고 가운데가 가장 넓음(약 6.5mm) + 가운데 양옆 작은 홈"""
    import bmesh
    U = 1.0 / 8.7278                                                     # 1 mm = 몸통 단위
    bm_ = body.matrix_local.inverted() @ bridge.matrix_local
    yb = min((bm_ @ v.co).y for v in bridge.data.vertices) * 0.5 + max((bm_ @ v.co).y for v in bridge.data.vertices) * 0.5
    dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg)
    def onto(x, y):                                                      # 몸통 앞판(+z) 위의 점
        ok, loc, nrm, _ = ev.ray_cast(V((x, y, 30.0)), V((0, 0, -1)), depsgraph=dg)
        return (loc + nrm * 0.03) if ok else V((x, y, 3.0))
    def bez(t, P):
        a = 1 - t; return P[0] * a ** 3 + P[1] * 3 * a * a * t + P[2] * 3 * a * t * t + P[3] * t ** 3
    P = [V((21, 34)), V((17, 16)), V((52, -16)), V((47, -34))]            # mm, 브리지 가운데 기준, +y = 스크롤 쪽
    vs, fs = [], []
    def add_strip(L, R):
        o = len(vs); n = len(L)
        for a, b in zip(L, R): vs.extend([a, b])
        for i in range(n - 1): fs.append((o + 2 * i, o + 2 * i + 1, o + 2 * i + 3, o + 2 * i + 2))
    def add_disc(cx, cy, r, sx):
        o = len(vs); vs.append(onto(sx * cx * U, yb + cy * U)); K = 20
        for k in range(K):
            a = 2 * math.pi * k / K; vs.append(onto(sx * (cx + r * math.cos(a)) * U, yb + (cy + r * math.sin(a)) * U))
        for k in range(K): fs.append((o, o + 1 + k, o + 1 + (k + 1) % K))
    for sx in (1, -1):
        N = 48; L, R = [], []
        for i in range(N + 1):
            t = i / N; c = bez(t, P); d = (bez(min(1, t + 1e-3), P) - bez(max(0, t - 1e-3), P)).normalized(); nn = V((-d.y, d.x))
            w = 0.9 + 2.35 * math.sin(math.pi * t) ** 0.8                  # 반폭 mm: 눈 쪽 가늘고 가운데 넓게
            if abs(t - 0.5) < 0.035: w += 1.1 * (1 - abs(t - 0.5) / 0.035)  # 가운데 양옆 홈(노치)
            a, b = c + nn * w, c - nn * w
            L.append(onto(sx * a.x * U, yb + a.y * U)); R.append(onto(sx * b.x * U, yb + b.y * U))
        if sx < 0: L, R = R, L                                           # 거울로 뒤집힌 면 방향 바로잡기
        add_strip(L, R); add_disc(P[0].x, P[0].y, 3.4, sx); add_disc(P[3].x, P[3].y, 4.6, sx)
    me = bpy.data.meshes.new("f홀"); me.from_pydata([tuple(v) for v in vs], [], fs); me.validate()
    for p_ in me.polygons: p_.use_smooth = True
    m = bpy.data.materials.new("f홀_구멍"); nt, b = _bsdf(m)
    b.inputs["Base Color"].default_value = (0.006, 0.0035, 0.002, 1); b.inputs["Roughness"].default_value = 0.95
    if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = 0.0
    me.materials.append(m)
    ob = bpy.data.objects.new("f홀", me); (body.users_collection[0] if body.users_collection else bpy.context.scene.collection).objects.link(ob)
    ob.parent = body; ob.matrix_parent_inverse.identity()
    for p_ in me.polygons:                                               # 모든 면이 앞(+z)을 보게
        if p_.normal.z < 0: p_.flip()
    return ob


def apply(sc):
    vio = next((o for o in sc.objects if o.name.startswith("바이올린") and o.type == "EMPTY"), None)
    if vio is None: print("바이올린재질: 바이올린을 못 찾음"); return
    W = wood("바이올린_나무_실사"); EB = ebony("흑단_실사"); BR = bridge_maple("브리지_단풍")
    SE = metal("줄_E", (0.86, 0.86, 0.88), 0.18); SW = metal("줄_감은", (0.80, 0.74, 0.62), 0.30)
    strings = None; body = None; bridge = None
    for c in vio.children:
        if c.type != "MESH" or not c.data.materials: continue
        mn = c.data.materials[0].name
        if mn.startswith("줄"): strings = c; c.data.materials[0] = SW
        elif mn.startswith("바이올린나무"): c.data.materials[0] = W; body = c
        elif mn.startswith("흑단"):
            ML = c.matrix_local; zs = [(ML @ v.co).z for v in c.data.vertices]
            c.data.materials[0] = BR if max(zs) < 0 else EB                    # 몸통 위 가운데(z<0) = 브리지, 머리 쪽 = 줄감개
            if max(zs) < 0: bridge = c
    if strings is not None:
        fingerboard(vio, strings, EB)
    if body is not None and bridge is not None and not any(c.name.startswith("f홀") for c in body.children):
        f_holes(vio, body, bridge)
    print("바이올린재질: f홀, 가문비 앞판·단풍 플레임 뒤판·니스, 흑단 지판·줄감개, 단풍 브리지, 금속 줄")
