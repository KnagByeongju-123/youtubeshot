"""스팀펑크 숲 사진 무대의 진짜 3D 앞쪽 소품 (사용자 2026-12-03 스팀펑크 숲 무대 사진 → '배경으로 활용하기 좋은 3D 배경 모델링')
  사진무대.py 가 --소품 스팀펑크 일 때 불러 씀 (사진 = 먼 숲·나무집·다리, 이 소품 = 카메라 앞 진짜 입체 → 카메라가 조금만 움직여도 입체감)
  · 톱니바퀴: 이(톱니)·테·바큇살·굴대 구멍까지 실제 모양, 구리·놋쇠에 푸른 녹(녹청)과 붉은 녹이 얼룩, 땅에 눕거나 반쯤 묻혀 섬
  · 수정: 육각기둥 + 뾰족한 끝, 유리처럼 빛이 비치고 속에서 은은히 푸른 빛
  · 구리 관: 땅을 기다 둥글게 꺾여 올라가는 관, 이음 고리(플랜지)·밸브 손잡이·압력계, 관 끝에서 하얀 증기(부피 연기, 영상에선 피어오름)
  · 고사리: 잎줄기 따라 작은 잎이 양쪽으로, 빛이 비치는 초록 잎
  · 청록 이끼 더미(잔털이 보송하게 — 매끈한 덩어리가 만화 같다는 점 고침), 이끼 낀 돌, 등불(모래시계 모양 등, 따뜻한 빛), 떠다니는 빛 티끌
build(ctx) → update(t) 함수 (영상에서 증기·티끌 움직임)
"""
import bpy, math
import numpy as np
from mathutils import Vector as V, Matrix as M


def build(ctx):
    sc, opt, ground, spot, dew_on, rng, gz, STAND, CAM = (ctx[k] for k in ("sc", "opt", "ground", "spot", "dew_on", "rng", "gz", "STAND", "CAM"))
    m_root, tx_ = ctx["m_root"], ctx["tx_"]
    # 소품 자리는 '카메라 앞 1.3m(y -3.3) ~ 인물 뒤 1.8m' 로 짜 둠 → 사진 땅이 화면 아래 끝보다 멀리서 시작하면(카메라가 높음) 그 사이로 줄여 옮김
    #   (스팀펑크 숲: 카메라 높이 2.4m 라 앞쪽 소품이 거의 화면 밖이었음)
    LO = max(ctx.get("YB", -9.0) + 0.2, -3.3); KY = (1.8 - LO) / (1.8 + 3.3)
    def Y(y): return LO + (y + 3.3) * KY
    N_ = lambda nt, t: nt.nodes.new(t)
    def link(o_):
        if o_.name not in sc.collection.objects: sc.collection.objects.link(o_)
        return o_
    def obj(name, me):
        o_ = bpy.data.objects.new(name, me); sc.collection.objects.link(o_); return o_

    # ── 재질 ──────────────────────────────────────────────
    def metal_mat(name, base, patina=0.35, rust=0.25, seed=0.0):
        """구리·놋쇠: 금속 바탕 + 녹청(청록) 얼룩 + 붉은 녹(금속 아님, 거칠게) + 잔 흠집 결"""
        mm = bpy.data.materials.new(name); mm.use_nodes = True; nt = mm.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
        tc = N_(nt, "ShaderNodeTexCoord"); mp = N_(nt, "ShaderNodeMapping"); mp.inputs["Location"].default_value = (seed, seed * 1.7, seed * 0.3); L(tc.outputs["Object"], mp.inputs["Vector"])
        n1 = N_(nt, "ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 14; n1.inputs["Detail"].default_value = 8; n1.inputs["Roughness"].default_value = 0.65; L(mp.outputs["Vector"], n1.inputs["Vector"])
        n2 = N_(nt, "ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 31; n2.inputs["Detail"].default_value = 6; L(mp.outputs["Vector"], n2.inputs["Vector"])
        pm = N_(nt, "ShaderNodeMapRange"); pm.inputs["From Min"].default_value = 0.62 - patina * 0.3; pm.inputs["From Max"].default_value = 0.70 - patina * 0.3; L(n1.outputs["Fac"], pm.inputs["Value"])   # 녹청 자리
        rm = N_(nt, "ShaderNodeMapRange"); rm.inputs["From Min"].default_value = 0.62 - rust * 0.3; rm.inputs["From Max"].default_value = 0.68 - rust * 0.3; L(n2.outputs["Fac"], rm.inputs["Value"])    # 붉은 녹 자리
        # 바탕 금속 색은 살짝 얼룩지게(밝고 어두운 결)
        gr = N_(nt, "ShaderNodeValToRGB"); e0, e1 = gr.color_ramp.elements; e0.color = (base[0] * 0.55, base[1] * 0.55, base[2] * 0.55, 1); e1.color = (*base, 1); L(n2.outputs["Fac"], gr.inputs["Fac"])
        c1 = N_(nt, "ShaderNodeMix"); c1.data_type = "RGBA"; L(pm.outputs["Result"], c1.inputs["Factor"]); L(gr.outputs["Color"], c1.inputs[6]); c1.inputs[7].default_value = (0.12, 0.38, 0.30, 1)
        c2 = N_(nt, "ShaderNodeMix"); c2.data_type = "RGBA"; L(rm.outputs["Result"], c2.inputs["Factor"]); L(c1.outputs[2], c2.inputs[6]); c2.inputs[7].default_value = (0.20, 0.07, 0.025, 1)
        L(c2.outputs[2], b.inputs["Base Color"])
        mx = N_(nt, "ShaderNodeMath"); mx.operation = "MAXIMUM"; L(pm.outputs["Result"], mx.inputs[0]); L(rm.outputs["Result"], mx.inputs[1])
        met = N_(nt, "ShaderNodeMath"); met.operation = "SUBTRACT"; met.inputs[0].default_value = 1.0; L(mx.outputs[0], met.inputs[1]); L(met.outputs[0], b.inputs["Metallic"])
        ro = N_(nt, "ShaderNodeMapRange"); ro.inputs["To Min"].default_value = 0.28; ro.inputs["To Max"].default_value = 0.85; L(mx.outputs[0], ro.inputs["Value"]); L(ro.outputs["Result"], b.inputs["Roughness"])
        bp = N_(nt, "ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.002; L(n2.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
        return mm
    def plain(name, col, rough=0.6, emit=0.0, ecol=None, metal=0.0):
        mm = bpy.data.materials.new(name); mm.use_nodes = True; b = mm.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
        if emit > 0: b.inputs["Emission Color"].default_value = (*(ecol or col), 1); b.inputs["Emission Strength"].default_value = emit
        return mm
    m_copper = [metal_mat(f"구리{k}", c, p, r, k * 3.1) for k, (c, p, r) in enumerate((((0.80, 0.42, 0.22), 0.12, 0.2), ((0.72, 0.52, 0.24), 0.05, 0.25), ((0.62, 0.30, 0.16), 0.2, 0.3)))]
    m_brass = metal_mat("놋쇠", (0.85, 0.65, 0.30), 0.15, 0.1, 7.0)
    m_dark = plain("검은쇠", (0.04, 0.035, 0.03), 0.45, metal=1.0)
    # 수정: 유리(빛이 비침) + 속에서 은은한 빛 (빛이 세면 하얗게 바래 — 색은 진하게, 빛은 약하게)
    def crystal_mat(name, col, glow):
        mm = bpy.data.materials.new(name); mm.use_nodes = True; nt = mm.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
        b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = 0.04; b.inputs["IOR"].default_value = 1.55
        b.inputs["Transmission Weight"].default_value = 1.0
        b.inputs["Emission Color"].default_value = (*col, 1)
        lw = N_(nt, "ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35                        # 모서리 쪽이 더 빛나게 (속이 빛나는 느낌)
        es = N_(nt, "ShaderNodeMath"); es.operation = "MULTIPLY"; es.inputs[1].default_value = glow; L(lw.outputs["Facing"], es.inputs[0]); L(es.outputs[0], b.inputs["Emission Strength"])
        return mm
    m_cry = [crystal_mat("수정푸름", (0.55, 0.75, 1.0), float(opt("--수정빛", "1.2"))), crystal_mat("수정보라", (0.72, 0.55, 1.0), float(opt("--수정빛", "1.2")))]
    # 고사리 잎: 초록, 빛이 잎을 비쳐 밝게(반투명 섞음), 잎맥 쪽 조금 짙게
    m_fern = bpy.data.materials.new("고사리"); m_fern.use_nodes = True; nf = m_fern.node_tree; bf = nf.nodes["Principled BSDF"]; Lf = nf.links.new
    tcf = N_(nf, "ShaderNodeTexCoord"); nzf = N_(nf, "ShaderNodeTexNoise"); nzf.inputs["Scale"].default_value = 30; Lf(tcf.outputs["Object"], nzf.inputs["Vector"])
    crf = N_(nf, "ShaderNodeValToRGB"); crf.color_ramp.elements[0].color = (0.025, 0.09, 0.02, 1); crf.color_ramp.elements[1].color = (0.09, 0.24, 0.04, 1); Lf(nzf.outputs["Fac"], crf.inputs["Fac"]); Lf(crf.outputs["Color"], bf.inputs["Base Color"])
    bf.inputs["Roughness"].default_value = 0.5
    tlf = N_(nf, "ShaderNodeBsdfTranslucent"); tlf.inputs["Color"].default_value = (0.18, 0.45, 0.06, 1); mxf = N_(nf, "ShaderNodeMixShader"); mxf.inputs["Fac"].default_value = 0.3
    outf = nf.nodes["Material Output"]; Lf(bf.outputs[0], mxf.inputs[1]); Lf(tlf.outputs[0], mxf.inputs[2]); Lf(mxf.outputs[0], outf.inputs["Surface"])
    # 청록 이끼 (사진 앞쪽 이끼가 푸른빛): 얼룩 + 잔 오돌토돌 + 보송한 광택, 그 위에 잔털(아래)
    def moss_mat(name, c0, c1, c2):
        mm = bpy.data.materials.new(name); mm.use_nodes = True; nm = mm.node_tree; b = nm.nodes["Principled BSDF"]; L = nm.links.new
        tc = N_(nm, "ShaderNodeTexCoord"); nz = N_(nm, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9.0; nz.inputs["Detail"].default_value = 10; L(tc.outputs["Object"], nz.inputs["Vector"])
        cr = N_(nm, "ShaderNodeValToRGB"); el = cr.color_ramp.elements; el[0].position = 0.3; el[0].color = (*c0, 1); el[1].position = 0.75; el[1].color = (*c2, 1); e3 = el.new(0.52); e3.color = (*c1, 1)
        L(nz.outputs["Fac"], cr.inputs["Fac"]); L(cr.outputs["Color"], b.inputs["Base Color"])
        vo = N_(nm, "ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 220.0; L(tc.outputs["Object"], vo.inputs["Vector"])
        bp = N_(nm, "ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.8; bp.inputs["Distance"].default_value = 0.002; L(vo.outputs["Distance"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
        b.inputs["Roughness"].default_value = 0.95; b.inputs["Sheen Weight"].default_value = 0.9; b.inputs["Sheen Tint"].default_value = (0.5, 1.0, 0.8, 1); b.inputs["Sheen Roughness"].default_value = 0.35
        return mm
    m_moss = moss_mat("청록이끼", (0.01, 0.05, 0.035), (0.03, 0.16, 0.11), (0.10, 0.32, 0.20))
    m_mossg = moss_mat("초록이끼", (0.015, 0.05, 0.012), (0.05, 0.15, 0.03), (0.16, 0.30, 0.05))
    m_hair = plain("이끼털", (0.10, 0.30, 0.16), 0.6)
    # 돌: Poly Haven 바위(rock_face_03, CC0) 있으면 상자 투영, 없으면 회색 결
    import os
    m_rock = bpy.data.materials.new("돌"); m_rock.use_nodes = True; nr = m_rock.node_tree; br = nr.nodes["Principled BSDF"]; br.inputs["Roughness"].default_value = 0.85
    _rd = os.path.join(ctx["here"], "..", "models", "polyhaven", "_tex", "rock_face_03")
    if os.path.exists(os.path.join(_rd, "diff.jpg")):
        tcr = N_(nr, "ShaderNodeTexCoord"); mpr = N_(nr, "ShaderNodeMapping"); mpr.inputs["Scale"].default_value = (3, 3, 3); nr.links.new(tcr.outputs["Object"], mpr.inputs["Vector"])
        ti = N_(nr, "ShaderNodeTexImage"); ti.image = bpy.data.images.load(os.path.join(_rd, "diff.jpg"), check_existing=True); ti.projection = "BOX"; ti.projection_blend = 0.3
        nr.links.new(mpr.outputs["Vector"], ti.inputs["Vector"]); nr.links.new(ti.outputs["Color"], br.inputs["Base Color"])
        tn = N_(nr, "ShaderNodeTexImage"); tn.image = bpy.data.images.load(os.path.join(_rd, "nor.jpg"), check_existing=True); tn.image.colorspace_settings.name = "Non-Color"; tn.projection = "BOX"; tn.projection_blend = 0.3
        nr.links.new(mpr.outputs["Vector"], tn.inputs["Vector"]); nmap = N_(nr, "ShaderNodeNormalMap"); nr.links.new(tn.outputs["Color"], nmap.inputs["Color"]); nr.links.new(nmap.outputs["Normal"], br.inputs["Normal"])
    else:
        br.inputs["Base Color"].default_value = (0.18, 0.17, 0.15, 1)

    # ── 톱니바퀴 ──────────────────────────────────────────
    def gear(name, R, teeth, thick, mat, spokes=5, hub=0.18, rim=0.78):
        """톱니 테(이 + 안쪽 테) + 바큇살 + 굴대(가운데 둥근 통). 원점 = 가운데, 판은 XY 평면, 두께는 Z"""
        td = R * min(0.12, 2.2 / teeth * 1.2); n = teeth * 4; vs = []; ri = R * rim
        for i in range(n):
            k = i % 4; a0 = 2 * math.pi * (i // 4) / teeth; a = a0 + 2 * math.pi / teeth * (0.0, 0.18, 0.5, 0.68)[k]
            r = R - td if k in (0, 3) else R; vs.append((r * math.cos(a), r * math.sin(a), 0)); vs.append((ri * math.cos(a), ri * math.sin(a), 0))
        fs = [(2 * i, 2 * ((i + 1) % n), 2 * ((i + 1) % n) + 1, 2 * i + 1) for i in range(n)]
        me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update(); o_ = obj(name, me)
        so = o_.modifiers.new("두께", "SOLIDIFY"); so.thickness = thick; so.offset = 0
        parts = [o_]
        # 굴대 (테보다 두껍게) + 구멍
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=R * hub, depth=thick * 1.6); hb = bpy.context.object; parts.append(hb)
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=R * hub * 0.42, depth=thick * 1.75); hole = bpy.context.object
        hole.data.materials.append(m_dark); parts.append(hole)
        for s in range(spokes):                                             # 바큇살
            a = 2 * math.pi * s / spokes + 0.3; L_ = ri - R * hub * 0.8; c = (R * hub * 0.9 + L_ / 2)
            bpy.ops.mesh.primitive_cube_add(size=1, location=(c * math.cos(a), c * math.sin(a), 0)); sp_ = bpy.context.object
            sp_.scale = (L_ + R * 0.05, R * 0.09, thick * 0.85); sp_.rotation_euler = (0, 0, a); parts.append(sp_)
        for p_ in parts:
            if not p_.data.materials: p_.data.materials.append(mat)
            bv = p_.modifiers.new("모서리", "BEVEL"); bv.width = min(thick * 0.18, 0.004); bv.segments = 2; bv.limit_method = "ANGLE"
        bpy.ops.object.select_all(action="DESELECT")
        for p_ in parts: p_.select_set(True)
        bpy.context.view_layer.objects.active = o_
        for p_ in parts:
            bpy.context.view_layer.objects.active = p_
            for md in list(p_.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
        for p_ in parts: p_.select_set(True)
        bpy.context.view_layer.objects.active = o_; bpy.ops.object.join(); bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
        return o_
    def place(o_, x, y, z, rot):
        o_.location = (x, y, z); o_.rotation_euler = rot
    ng = 0
    # 맨 앞 왼쪽 큰 톱니 (사진 왼쪽 아래처럼 땅에 비스듬히 누움), 오른쪽 반쯤 묻혀 선 톱니, 길가 작은 톱니들
    big = [(-1.55, -2.4, 0.42, 22, (math.radians(14), math.radians(-8), 0.3), 0),
           (1.75, -1.6, 0.36, 18, (math.radians(78), 0, math.radians(-25)), 1),
           (-1.15, -0.6, 0.26, 16, (math.radians(65), math.radians(5), math.radians(30)), 2),
           (1.05, -2.9, 0.18, 14, (math.radians(10), math.radians(6), 0.9), 1)]
    for x, y, R, t, rot, mk in big:
        y = Y(y)
        g_ = gear(f"톱니{ng}", R, t, R * 0.09, m_copper[mk], spokes=4 + ng % 3); z = ground(x, y)
        stand_ = abs(rot[0]) > 0.6
        place(g_, x, y, z + (R * 0.55 if stand_ else R * 0.06), rot); ng += 1
    for k in range(int(opt("--작은톱니", "10"))):
        x, y = spot(); R = float(rng.uniform(0.04, 0.12)); g_ = gear(f"톱니{ng}", R, int(10 + R * 60), R * 0.12, m_copper[int(rng.integers(3))] if rng.random() < 0.7 else m_brass, spokes=int(rng.integers(3, 6)))
        place(g_, x, y, ground(x, y) + R * 0.04, (float(rng.normal(0, 0.15)), float(rng.normal(0, 0.15)), float(rng.uniform(0, 6.3)))); ng += 1

    # ── 수정 ──────────────────────────────────────────────
    def crystal(name, h, r, mat):
        tip = r * 1.6; vs = [(r * math.cos(a), r * math.sin(a), 0) for a in [2 * math.pi * i / 6 for i in range(6)]]
        vs += [(r * 0.93 * math.cos(a), r * 0.93 * math.sin(a), h) for a in [2 * math.pi * i / 6 for i in range(6)]]; vs.append((0, 0, h + tip))
        fs = [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)] + [(6 + i, 6 + (i + 1) % 6, 12) for i in range(6)] + [tuple(range(5, -1, -1))]
        me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update(); me.materials.append(mat); return obj(name, me)
    def cluster(cx, cy, n, size, mat, light=True):
        z0 = ground(cx, cy); obs = []
        for q in range(n):
            h = size * float(rng.uniform(0.35, 1.0)) * (1.5 if q == 0 else 1); r = h * float(rng.uniform(0.16, 0.24))
            c_ = crystal("수정", h, r, mat); a = float(rng.uniform(0, 6.3)); tl = 0.0 if q == 0 else float(rng.uniform(0.3, 0.75))
            c_.location = (cx + math.cos(a) * size * 0.12 * (q > 0), cy + math.sin(a) * size * 0.12 * (q > 0), z0 - h * 0.12)
            c_.rotation_euler = (M.Rotation(a, 3, "Z") @ M.Rotation(tl, 3, "Y")).to_euler(); obs.append(c_)
        if light:                                                         # 수정 둘레 땅에 은은한 푸른 빛
            Lc = bpy.data.objects.new("수정빛", bpy.data.lights.new("수정빛", "POINT")); Lc.data.energy = float(opt("--수정조명", "6")) * size / 0.25; Lc.data.color = mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:3]
            Lc.data.shadow_soft_size = 0.05; Lc.location = (cx, cy, z0 + size * 0.5); sc.collection.objects.link(Lc)
        return obs
    for cx, cy, n, s in ((-1.25, -2.05, 5, 0.32), (1.35, -2.2, 6, 0.38), (0.95, -0.9, 3, 0.18), (-0.85, -0.25, 3, 0.14)):
        cluster(cx, Y(cy), n, s, m_cry[int(rng.integers(2))])
    for k in range(int(opt("--작은수정", "8"))):
        x, y = spot(); cluster(x, y, int(rng.integers(1, 4)), float(rng.uniform(0.04, 0.1)), m_cry[int(rng.integers(2))], light=False)

    # ── 주인공 (매크로 촬영용): 길 바로 왼쪽 압력계 달린 놋쇠 밸브 + 작은 수정 + 이슬 ─────
    HX, HY = float(opt("--주인공x", "-0.62")), Y(float(opt("--주인공y", "-1.5"))); hz = ground(HX, HY)
    # 굵은 관이 땅에서 올라와 압력계·밸브 손잡이
    pr = 0.035
    def tube(name, pts, r, mat):
        cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 4; cu.use_fill_caps = True
        sp_ = cu.splines.new("POLY"); sp_.points.add(len(pts) - 1)
        for q, p_ in enumerate(pts): sp_.points[q].co = (*p_, 1)
        cu.materials.append(mat); return obj(name, cu)
    def bend_path(P, rad=0.12, seg=8):
        """꺾인 점들 → 모서리를 반지름 rad 로 둥글게 (관 이음 굽이)"""
        out = [V(P[0])]
        for i in range(1, len(P) - 1):
            a_, b_, c_ = V(P[i - 1]), V(P[i]), V(P[i + 1]); d1 = (b_ - a_).normalized(); d2 = (c_ - b_).normalized()
            rr = min(rad, (b_ - a_).length * 0.45, (c_ - b_).length * 0.45); p1 = b_ - d1 * rr; p2 = b_ + d2 * rr
            for s in range(seg + 1):
                t = s / seg; out.append((1 - t) ** 2 * p1 + 2 * (1 - t) * t * b_ + t * t * p2)
        out.append(V(P[-1])); return out
    def flange(p, d, r, mat, w=0.018):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r * 1.38, depth=w, location=p); f_ = bpy.context.object
        f_.rotation_euler = V((0, 0, 1)).rotation_difference(d).to_euler(); f_.data.materials.append(mat)
        bv = f_.modifiers.new("모서리", "BEVEL"); bv.width = 0.003; bv.segments = 2; bpy.ops.object.shade_smooth(); return f_
    def gauge(p, d, r):
        """압력계: 놋쇠 테 + 크림색 판 + 눈금 + 검은 바늘 (d = 판이 보는 쪽)"""
        rot = V((0, 0, 1)).rotation_difference(d).to_euler(); obs = []
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=r, depth=r * 0.35, location=p); bz = bpy.context.object; bz.rotation_euler = rot; bz.data.materials.append(m_brass); obs.append(bz)
        bpy.ops.mesh.primitive_torus_add(major_radius=r * 0.95, minor_radius=r * 0.08, location=p + d * r * 0.18); tr_ = bpy.context.object; tr_.rotation_euler = rot; tr_.data.materials.append(m_brass)
        bpy.ops.object.shade_smooth()
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=r * 0.86, depth=0.002, location=p + d * r * 0.18); fc = bpy.context.object; fc.rotation_euler = rot
        fm = bpy.data.materials.new("계기판"); fm.use_nodes = True; nt = fm.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new; b.inputs["Roughness"].default_value = 0.35
        tc = N_(nt, "ShaderNodeTexCoord"); gr_ = N_(nt, "ShaderNodeTexGradient"); gr_.gradient_type = "RADIAL"; L(tc.outputs["Object"], gr_.inputs["Vector"])   # 눈금: 둘레 각도로 띠
        mt = N_(nt, "ShaderNodeMath"); mt.operation = "FRACT"; mm_ = N_(nt, "ShaderNodeMath"); mm_.operation = "MULTIPLY"; mm_.inputs[1].default_value = 40; L(gr_.outputs["Fac"], mm_.inputs[0]); L(mm_.outputs[0], mt.inputs[0])
        tk = N_(nt, "ShaderNodeMath"); tk.operation = "LESS_THAN"; tk.inputs[1].default_value = 0.12; L(mt.outputs[0], tk.inputs[0])
        sx = N_(nt, "ShaderNodeVectorMath"); sx.operation = "LENGTH"; L(tc.outputs["Object"], sx.inputs[0])
        rg = N_(nt, "ShaderNodeMath"); rg.operation = "GREATER_THAN"; rg.inputs[1].default_value = r * 0.62; L(sx.outputs["Value"], rg.inputs[0])
        mk = N_(nt, "ShaderNodeMath"); mk.operation = "MULTIPLY"; L(tk.outputs[0], mk.inputs[0]); L(rg.outputs[0], mk.inputs[1])
        cm = N_(nt, "ShaderNodeMix"); cm.data_type = "RGBA"; L(mk.outputs[0], cm.inputs["Factor"]); cm.inputs[6].default_value = (0.82, 0.74, 0.55, 1); cm.inputs[7].default_value = (0.05, 0.04, 0.03, 1)
        L(cm.outputs[2], b.inputs["Base Color"]); fc.data.materials.append(fm)
        bpy.ops.mesh.primitive_cube_add(size=1, location=p + d * r * 0.2); nd = bpy.context.object; nd.scale = (r * 0.7, r * 0.05, 0.002)
        nd.rotation_euler = (V((0, 0, 1)).rotation_difference(d).to_matrix() @ M.Rotation(0.8, 3, "Z")).to_euler(); nd.location = p + d * r * 0.2 + (V((0, 0, 1)).rotation_difference(d).to_matrix() @ M.Rotation(0.8, 3, "Z") @ V((r * 0.3, 0, 0)))
        nd.data.materials.append(m_dark)
        # 유리 덮개 (이슬 맺힘)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=r * 0.9, location=p + d * r * 0.17); gl = bpy.context.object; gl.rotation_euler = rot; gl.scale = (1, 1, 0.18)
        gm = bpy.data.materials.new("계기유리"); gm.use_nodes = True; gb = gm.node_tree.nodes["Principled BSDF"]; gb.inputs["Roughness"].default_value = 0.0; gb.inputs["Transmission Weight"].default_value = 1.0; gb.inputs["IOR"].default_value = 1.45
        gl.data.materials.append(gm); bpy.ops.object.shade_smooth(); return gl
    to_cam = (V((0, -STAND, hz + 0.3)) - V((HX, HY, hz))); to_cam.z = 0; to_cam = to_cam.normalized()
    base_ = V((HX - 0.35, HY + 0.35, hz - 0.02)); up_ = V((HX, HY, hz + 0.32))
    hero_pts = bend_path([base_ + V((-0.4, 0.3, 0)), base_, V((HX, HY, hz + 0.02)), up_], rad=0.1)
    tube("주인공관", [tuple(p) for p in hero_pts], pr, m_copper[0])
    flange(V((HX, HY, hz + 0.12)), V((0, 0, 1)), pr, m_brass)
    g_hero = gauge(up_ + to_cam * (pr + 0.01) + V((0, 0, 0.02)), to_cam, 0.075)
    # 밸브 손잡이 (위)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.008, depth=0.06, location=up_ + V((0, 0, pr + 0.03))); bpy.context.object.data.materials.append(m_brass)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.045, minor_radius=0.007, location=up_ + V((0, 0, pr + 0.06))); bpy.context.object.data.materials.append(m_copper[1]); bpy.ops.object.shade_smooth()
    for s in range(4):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.004, depth=0.09, location=up_ + V((0, 0, pr + 0.06))); bb_ = bpy.context.object; bb_.rotation_euler = (math.pi / 2, 0, s * math.pi / 4); bb_.data.materials.append(m_copper[1])
    DEW = float(opt("--이슬", "1.0"))
    if DEW > 0: dew_on(g_hero, int(30 * DEW), 0.0015, 0.004)
    cluster(HX + 0.12, HY - 0.06, 3, 0.09, m_cry[0], light=False)
    CAM["hero"] = up_ + to_cam * 0.1 + V((0, 0, 0.02))

    # ── 구리 관 (땅을 기다 올라가 증기 뿜는 관) ─────────────────
    STEAM = []
    def steam(p, d, size):
        """관 끝에서 피어오르는 증기: 점점 커지고 옅어지는 공 몇 개(부피 연기)"""
        sm = bpy.data.materials.new("증기"); sm.use_nodes = True; nt = sm.node_tree; nt.nodes.clear(); L = nt.links.new
        out = N_(nt, "ShaderNodeOutputMaterial"); pv = N_(nt, "ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (0.92, 0.92, 0.9, 1); pv.inputs["Anisotropy"].default_value = 0.3
        tc = N_(nt, "ShaderNodeTexCoord"); mp = N_(nt, "ShaderNodeMapping"); L(tc.outputs["Object"], mp.inputs["Vector"])
        nz = N_(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.5; nz.inputs["Detail"].default_value = 6; L(mp.outputs["Vector"], nz.inputs["Vector"])
        ln = N_(nt, "ShaderNodeVectorMath"); ln.operation = "LENGTH"; L(tc.outputs["Object"], ln.inputs[0])
        fo = N_(nt, "ShaderNodeMapRange"); fo.inputs["From Min"].default_value = 1.0; fo.inputs["From Max"].default_value = 0.2; L(ln.outputs["Value"], fo.inputs["Value"])   # 가장자리 옅게
        nm_ = N_(nt, "ShaderNodeMapRange"); nm_.inputs["From Min"].default_value = 0.5; nm_.inputs["From Max"].default_value = 0.8; L(nz.outputs["Fac"], nm_.inputs["Value"])
        mu = N_(nt, "ShaderNodeMath"); mu.operation = "MULTIPLY"; L(fo.outputs["Result"], mu.inputs[0]); L(nm_.outputs["Result"], mu.inputs[1])
        dn = N_(nt, "ShaderNodeMath"); dn.operation = "MULTIPLY"; dn.inputs[1].default_value = float(opt("--증기", "2.5")); L(mu.outputs[0], dn.inputs[0]); L(dn.outputs[0], pv.inputs["Density"])
        L(pv.outputs[0], out.inputs["Volume"])
        for q in range(5):
            t = q / 4; c = p + d * size * (0.6 + 3.2 * t) + V((0, 0, size * 2.2 * t * t)); r = size * (0.5 + 1.3 * t)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=c); s_ = bpy.context.object; s_.name = "증기"; s_.data.materials.append(sm)
            s_.visible_shadow = False; s_.scale = (1, 1, 1.25)
        STEAM.append(mp)
    def pipe_run(P, r, mat, steam_end=None):
        pts = bend_path(P, rad=r * 3.2); tube("구리관", [tuple(p) for p in pts], r, mat)
        for i in range(1, len(P)):                                       # 곧은 마디 가운데마다 이음 고리
            a_, b_ = V(P[i - 1]), V(P[i]); L_ = (b_ - a_).length
            if L_ > r * 10: flange(a_ + (b_ - a_) * 0.5, (b_ - a_).normalized(), r, m_brass, w=r * 0.45)
        if steam_end:
            e_ = V(P[-1]); d_ = (V(P[-1]) - V(P[-2])).normalized(); flange(e_, d_, r, m_brass, w=r * 0.5); steam(e_ + d_ * r * 0.3, d_, steam_end)
    def gpt(x, y, h=0.0): y = Y(y); return (x, y, ground(x, y) + h)
    r1 = 0.055; pipe_run([gpt(-3.0, -0.2, r1), gpt(-1.9, -0.9, r1), gpt(-1.9, -0.9, 0.9), gpt(-1.6, -0.9, 1.15)], r1, m_copper[2], steam_end=0.09)
    r2 = 0.045; pipe_run([gpt(3.0, 0.4, r2), gpt(2.0, -0.6, r2), gpt(1.55, -0.6, r2), gpt(1.55, -0.6, 0.65)], r2, m_copper[0], steam_end=0.07)
    r3 = 0.03; pipe_run([gpt(-2.6, -2.9, r3), gpt(-1.6, -3.1, r3), gpt(-0.95, -2.6, r3)], r3, m_copper[1])
    gauge(V(gpt(-1.9, -0.9, 0.55)) + V((0.0, -r1 - 0.012, 0)), V((0, -1, 0)), 0.06)

    # ── 고사리 ──────────────────────────────────────────────
    def fern(x, y, n, L0):
        z0 = ground(x, y); vs, fs = [], []
        for k in range(n):
            az = 2 * math.pi * k / n + float(rng.uniform(-0.25, 0.25)); L_ = L0 * float(rng.uniform(0.7, 1.15)); el = float(rng.uniform(0.75, 1.15))
            dirh = V((math.cos(az), math.sin(az), 0)); side = V((-math.sin(az), math.cos(az), 0)); S = 22
            prev = None
            for s in range(S + 1):
                t = s / S; ang = el - t * 1.9                              # 처음엔 위로, 끝으로 갈수록 아래로 휨
                p = V((x, y, z0)) + dirh * (L_ * t) + V((0, 0, L_ * (math.sin(el) * t - 0.55 * t * t)))
                if s == 0 or s == S: continue
                w = L_ * 0.16 * math.sin(math.pi * min(1, t * 1.15)) + 0.004; tan_ = (dirh * 1.0 + V((0, 0, math.sin(el) - 1.1 * t))).normalized()
                for sg in (-1, 1):                                          # 작은 잎 한 쌍 (앞으로 비스듬한 마름모)
                    tipp = p + side * sg * w + tan_ * w * 0.35 + V((0, 0, -w * 0.15)); mid = p + side * sg * w * 0.45; i0 = len(vs)
                    vs += [tuple(p - tan_ * w * 0.12), tuple(mid + tan_ * w * 0.18), tuple(tipp), tuple(mid - tan_ * w * 0.16)]; fs.append((i0, i0 + 1, i0 + 2, i0 + 3))
                if prev is not None:                                         # 잎줄기
                    i0 = len(vs); vs += [tuple(prev - side * 0.002), tuple(prev + side * 0.002), tuple(p + side * 0.002), tuple(p - side * 0.002)]; fs.append((i0, i0 + 1, i0 + 2, i0 + 3))
                prev = p
        me = bpy.data.meshes.new("고사리"); me.from_pydata(vs, [], fs); me.update(); me.materials.append(m_fern)
        for p_ in me.polygons: p_.use_smooth = True
        return obj("고사리", me)
    for x, y, L0 in ((-2.0, -2.6, 0.75), (2.1, -2.75, 0.7), (-2.4, -1.2, 0.6), (2.5, -1.0, 0.65), (-1.6, -3.3, 0.5), (1.6, -3.2, 0.45)):
        fern(x, Y(y), 11, L0)
    for k in range(int(opt("--고사리", "8"))):
        x, y = spot(); fern(x, y, int(rng.integers(6, 10)), float(rng.uniform(0.2, 0.45)))

    # ── 이끼 더미 (울퉁불퉁 + 잔털) · 이끼 낀 돌 ───────────────
    tx2 = bpy.data.textures.get("이끼덩이") or bpy.data.textures.new("이끼덩이", "VORONOI"); tx2.noise_scale = 0.08
    def hairy(o_, n_, ln):
        ps = o_.modifiers.new("잔털", "PARTICLE_SYSTEM").particle_system; st = ps.settings; st.type = "HAIR"; st.count = n_; st.hair_length = ln
        st.use_advanced_hair = True; st.normal_factor = 1.0; st.factor_random = 0.6; st.child_type = "INTERPOLATED"; st.child_percent = 6; st.rendered_child_count = 6
        st.root_radius = 0.0012; st.tip_radius = 0.0002; st.radius_scale = 1.0; st.render_step = 2; st.display_step = 2
        st.length_random = 0.7; st.child_length = 1.0; st.kink = "NO"
        o_.data.materials.append(m_hair)
        try: st.material_slot = m_hair.name                               # 잔털은 이끼털 색
        except Exception: pass
    def mound(x, y, r, mat, hair=True):
        z = ground(x, y); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=r, location=(x, y, z - r * 0.62)); mo = bpy.context.object; mo.scale = (1.35, 1.0, 0.55)
        d1 = mo.modifiers.new("결", "DISPLACE"); d1.texture = tx_; d1.strength = r * 0.3
        d2 = mo.modifiers.new("덩이", "DISPLACE"); d2.texture = tx2; d2.strength = r * 0.16   # 몽글몽글 덩이 (매끈한 공처럼 보이지 않게)
        bpy.ops.object.shade_smooth(); mo.data.materials.append(mat)
        if hair and opt("--이끼털", "0") != "0": hairy(mo, int(900 * r / 0.3), 0.012)   # 잔털(입자 털)은 시험에서 몇 m 짜리 초록 줄이 화면을 덮어 기본으로 끔
        return mo
    for x, y, r in ((-0.95, -2.9, 0.4), (0.9, -3.15, 0.45), (-1.9, -1.7, 0.35), (1.9, -2.1, 0.38), (0.55, -0.35, 0.22)):
        mo = mound(x, Y(y), r, m_moss)
        if DEW > 0: dew_on(mo, int(14 * DEW), 0.002, 0.005)
    for k in range(int(opt("--이끼더미", "14"))):
        x, y = spot(); mound(x, y, float(rng.uniform(0.12, 0.35)), m_moss if rng.random() < 0.6 else m_mossg, hair=rng.random() < 0.5)
    for k in range(int(opt("--돌", "12"))):
        x, y = spot(); r = float(rng.uniform(0.04, 0.16)); z = ground(x, y)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=(x, y, z - r * 0.3)); ro_ = bpy.context.object; ro_.scale = (float(rng.uniform(1.0, 1.6)), 1.0, float(rng.uniform(0.5, 0.8)))
        ro_.rotation_euler = (0, 0, float(rng.uniform(0, 6.3))); dm = ro_.modifiers.new("결", "DISPLACE"); dm.texture = tx_; dm.strength = r * 0.35; ro_.data.materials.append(m_rock)

    # ── 뿌리 (사진처럼 길 앞을 가로지르는 굵은 뿌리) ───────────
    for k in range(int(opt("--뿌리", "6"))):
        x0, y0 = spot(); ang = float(rng.uniform(0, 6.3)); L_ = float(rng.uniform(0.8, 1.8))
        cu = bpy.data.curves.new("뿌리", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = float(rng.uniform(0.025, 0.05)); cu.bevel_resolution = 3
        sp_ = cu.splines.new("NURBS"); pts = 6; sp_.points.add(pts - 1)
        for q in range(pts):
            t_ = q / (pts - 1); x = x0 + math.cos(ang) * L_ * t_ + 0.15 * math.sin(t_ * 7); y = y0 + math.sin(ang) * L_ * t_
            sp_.points[q].co = (x, y, ground(x, y) + 0.015 + 0.04 * math.sin(t_ * 3.1), 1); sp_.points[q].radius = 1.0 - 0.7 * t_
        sp_.use_endpoint_u = True; cu.materials.append(m_root); obj("뿌리", cu)

    # ── 등불 (모래시계 모양 놋쇠 등, 길 오른쪽 앞) ────────────────
    def lantern(x, y, h):
        z = ground(x, y); top = z + h
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.018, depth=h, location=(x, y, z + h / 2)); bpy.context.object.data.materials.append(m_dark)   # 기둥
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.006, depth=0.2, location=(x + 0.1, y, top)); a_ = bpy.context.object; a_.rotation_euler = (0, math.pi / 2, 0); a_.data.materials.append(m_dark)   # 팔
        lx, lz = x + 0.19, top - 0.17
        for dz, rr in ((0.12, 0.07), (-0.12, 0.07)):                      # 위·아래 놋쇠 뚜껑
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=rr, depth=0.025, location=(lx, y, lz + dz)); bpy.context.object.data.materials.append(m_brass)
        for s in range(4):                                               # 기둥 넷
            a = s * math.pi / 2 + math.pi / 4
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.005, depth=0.24, location=(lx + 0.058 * math.cos(a), y + 0.058 * math.sin(a), lz)); bpy.context.object.data.materials.append(m_brass)
        # 모래시계 유리 (가운데 잘록)
        prof = [(0.05, -0.11), (0.045, -0.06), (0.012, 0.0), (0.045, 0.06), (0.05, 0.11)]; vs = []; fs = []; K = 24
        for (r_, z_) in prof:
            for k in range(K): vs.append((lx + r_ * math.cos(2 * math.pi * k / K), y + r_ * math.sin(2 * math.pi * k / K), lz + z_))
        for j in range(len(prof) - 1):
            for k in range(K): fs.append((j * K + k, j * K + (k + 1) % K, (j + 1) * K + (k + 1) % K, (j + 1) * K + k))
        me = bpy.data.meshes.new("모래시계"); me.from_pydata(vs, [], fs); me.update()
        for p_ in me.polygons: p_.use_smooth = True
        gm = bpy.data.materials.new("등유리"); gm.use_nodes = True; gb = gm.node_tree.nodes["Principled BSDF"]; gb.inputs["Roughness"].default_value = 0.05; gb.inputs["Transmission Weight"].default_value = 1.0
        gb.inputs["Base Color"].default_value = (1.0, 0.85, 0.6, 1); me.materials.append(gm); obj("모래시계", me)
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.035, depth=0.04, location=(lx, y, lz - 0.085)); bpy.context.object.data.materials.append(plain("모래", (1.0, 0.6, 0.2), 0.8, emit=6.0, ecol=(1.0, 0.55, 0.15)))   # 빛나는 모래
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.012, location=(lx, y, lz + 0.03)); bpy.context.object.data.materials.append(plain("등심지", (1.0, 0.7, 0.3), emit=40.0, ecol=(1.0, 0.62, 0.25)))
        Ll = bpy.data.objects.new("등불빛", bpy.data.lights.new("등불빛", "POINT")); Ll.data.energy = float(opt("--등불", "25")); Ll.data.color = (1.0, 0.62, 0.3); Ll.data.shadow_soft_size = 0.03
        Ll.location = (lx, y, lz); sc.collection.objects.link(Ll)
    lantern(1.25, Y(-1.15), 1.05); lantern(-1.45, Y(0.3), 0.95)

    # ── 떠다니는 빛 티끌 (사진 속 반짝이는 점처럼, 따뜻한 흰빛) ─────────
    m_dust = plain("빛티끌", (1.0, 0.9, 0.7), emit=10.0, ecol=(1.0, 0.88, 0.65)); DUST = []
    for k in range(int(opt("--빛티끌", "45"))):
        y = float(rng.uniform(-STAND + 0.8, 2.5)); x = float(rng.uniform(-2.2, 2.2)); z = gz + float(rng.uniform(0.15, 1.8))
        if abs(x) < 0.5 and abs(y) < 0.8: continue
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=5, radius=float(rng.uniform(0.003, 0.008)), location=(x, y, z)); d_ = bpy.context.object; d_.data.materials.append(m_dust); d_.visible_shadow = False
        DUST.append((d_, V(d_.location), float(rng.uniform(0, 6.3)), float(rng.uniform(0.3, 0.8))))

    # ── 날아다니는 기계 곤충 (사용자 2026-12-03 '날아다니는 곤충은 날게 해야 해'): 사진 속 두 마리를 지운 사진(--곤충 2)과 함께 씀
    #    놋쇠 공 몸통 + 앞 뾰족 침 + 빛나는 호박색 눈 + 꼬리 침 + 박쥐 날개 같은 구리 날개 두 쌍(살대 + 반투명 막), 날갯짓하며 숲 사이를 빙글빙글
    BUGS = []
    def wing_mesh(name, span, nsp, sweep):
        """날개(왼쪽, +Y 로 뻗음): 뿌리에서 살대 nsp 개가 부채꼴로, 살대 끝 사이 뒷전은 안으로 오목(박쥐 날개)"""
        tips = []
        for k in range(nsp):
            a = math.radians(sweep[0] + (sweep[1] - sweep[0]) * k / (nsp - 1)); L_ = span * (1.0 - 0.35 * (k / (nsp - 1)) ** 1.5)
            tips.append(V((L_ * math.sin(a), L_ * math.cos(a), 0)))
        vs = [V((0, 0, 0))]; fs = []; uv = [(0, 0)]
        for k in range(nsp):
            vs.append(tips[k]); uv.append((k / (nsp - 1), 1))
            if k < nsp - 1:                                               # 살대 끝 사이 뒷전: 부드럽게 오목한 곡선 (점 하나로 하면 뾰족한 부채처럼 보였음)
                for q in range(1, 6):
                    f = q / 6; dip = 1 - 0.2 * math.sin(math.pi * f); mid = (tips[k] * (1 - f) + tips[k + 1] * f) * dip
                    vs.append(mid); uv.append(((k + f) / (nsp - 1), dip))
        n = len(vs)
        for i in range(1, n - 1): fs.append((0, i, i + 1))
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in vs], [], fs); me.update(); ul = me.uv_layers.new(name="UV")
        for p in me.polygons:
            for li in p.loop_indices: ul.data[li].uv = uv[me.loops[li].vertex_index]
        return me, tips
    m_mem = bpy.data.materials.new("곤충날개막"); m_mem.use_nodes = True; nt = m_mem.node_tree; bw = nt.nodes["Principled BSDF"]; Lw = nt.links.new
    bw.inputs["Base Color"].default_value = (0.55, 0.28, 0.1, 1); bw.inputs["Metallic"].default_value = 0.45; bw.inputs["Roughness"].default_value = 0.35
    bw.inputs["Transmission Weight"].default_value = 0.1; bw.inputs["Alpha"].default_value = 0.95   # (투명하면 살대만 보여 우산살 같았음)
    tcw = N_(nt, "ShaderNodeTexCoord"); vow = N_(nt, "ShaderNodeTexVoronoi"); vow.feature = "DISTANCE_TO_EDGE"; vow.inputs["Scale"].default_value = 9.0; Lw(tcw.outputs["UV"], vow.inputs["Vector"])   # 날개 막의 잔 맥(그물 무늬)
    vmw = N_(nt, "ShaderNodeMapRange"); vmw.inputs["From Min"].default_value = 0.03; vmw.inputs["From Max"].default_value = 0.0; Lw(vow.outputs["Distance"], vmw.inputs["Value"])
    cmw = N_(nt, "ShaderNodeMix"); cmw.data_type = "RGBA"; Lw(vmw.outputs["Result"], cmw.inputs["Factor"]); cmw.inputs[6].default_value = (0.55, 0.28, 0.1, 1); cmw.inputs[7].default_value = (0.25, 0.12, 0.04, 1)
    Lw(cmw.outputs[2], bw.inputs["Base Color"])
    am = N_(nt, "ShaderNodeMath"); am.operation = "MAXIMUM"; am.inputs[1].default_value = 0.88; Lw(vmw.outputs["Result"], am.inputs[0]); Lw(am.outputs[0], bw.inputs["Alpha"])
    m_eye = plain("곤충눈", (1.0, 0.55, 0.1), 0.2, emit=8.0, ecol=(1.0, 0.5, 0.08))
    def mech_bug(name, size):
        root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
        def part(o_, mat):
            o_.data.materials.append(mat); o_.parent = root; bpy.ops.object.shade_smooth(); return o_
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.12); b_ = part(bpy.context.object, m_brass); b_.scale = (1.35, 1.0, 0.95)   # 몸통 (앞 = +X)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.118, minor_radius=0.012); r_ = part(bpy.context.object, m_copper[1]); r_.rotation_euler = (0, math.pi / 2, 0); r_.scale = (1, 0.98, 0.93)  # 몸통 띠
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=0.065, location=(0.17, 0, 0.03)); part(bpy.context.object, m_copper[0])                 # 머리
        for sy in (-1, 1):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.022, location=(0.205, sy * 0.035, 0.05)); part(bpy.context.object, m_eye)        # 빛나는 눈
        bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.025, depth=0.28, location=(0.36, 0, 0.02)); c_ = part(bpy.context.object, m_brass); c_.rotation_euler = (0, math.pi / 2, 0)   # 앞 침
        bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.05, depth=0.42, location=(-0.33, 0, 0.0)); t_ = part(bpy.context.object, m_copper[2]); t_.rotation_euler = (0, -math.pi / 2, 0)   # 꼬리
        for k in range(3):                                                # 꼬리 마디 고리
            bpy.ops.mesh.primitive_torus_add(major_radius=0.042 - k * 0.01, minor_radius=0.008, location=(-0.17 - k * 0.07, 0, 0)); g_ = part(bpy.context.object, m_brass); g_.rotation_euler = (0, math.pi / 2, 0)
        for k, sy in ((0, -1), (1, 1), (2, -1), (3, 1)):                  # 다리 (몸 아래로 접힘)
            bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.006, depth=0.14, location=(0.04 - (k // 2) * 0.08, sy * 0.05, -0.12)); l_ = part(bpy.context.object, m_dark); l_.rotation_euler = (sy * 0.5, 0.6, 0)
        wings = []
        for (sx, span, sweep, nsp) in ((0.04, 0.48, (-25, 55), 6), (-0.08, 0.34, (-55, 20), 5)):   # 앞날개(크게)·뒷날개
            for side in (1, -1):
                me, tips = wing_mesh(f"{name}날개", span, nsp, sweep); me.materials.append(m_mem); w_ = obj(f"{name}날개", me); w_.parent = root
                w_.location = (sx, side * 0.06, 0.06); w_.scale = (1, side, 1)
                for tp in tips:                                           # 살대 (뿌리 → 끝, 놋쇠 막대)
                    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.006, depth=tp.length, location=tp * 0.5); sp_ = bpy.context.object
                    sp_.rotation_euler = V((0, 0, 1)).rotation_difference(tp.normalized()).to_euler(); sp_.data.materials.append(m_copper[1]); sp_.parent = w_
                wings.append((w_, side, sx > 0))
        root.scale = (size,) * 3
        return root, wings
    if opt("--곤충", "0") != "0":
        fw_ = math.tan(math.radians(float(opt("--사진화각", "62"))) / 2); fh_ = fw_ * 1080 / 1920; P0_, F_ = ctx["P0"], ctx["fwd"]
        UP_ = V((1, 0, 0)).cross(F_)
        for k, (u, v, D, sz, per, amp) in enumerate(((715 / 1920, 485 / 1080, 8.0, 1.0, 9.0, (1.3, 1.0, 0.35)), (1215 / 1920, 455 / 1080, 7.0, 1.15, 11.0, (1.1, 1.2, 0.4)))):   # 사진 속 자리(화소)
            d_ = (F_ + V((1, 0, 0)) * ((2 * u - 1) * fw_) + UP_ * ((1 - 2 * v) * fh_)).normalized()
            h_ = ctx["bvh"].ray_cast(P0_, d_)
            if h_[0] is not None: D = min(D, (h_[0] - P0_).length * 0.8)    # 사진 속 나무·톱니보다 앞에
            c_ = P0_ + d_ * D; root, wings = mech_bug(f"기계곤충{k}", sz)
            BUGS.append((root, wings, c_, per, V(amp), k * 2.1))
        print(f"  기계 곤충 {len(BUGS)}마리 (날갯짓하며 날아다님)")
    def fly(t):
        for root, wings, c_, per, amp, ph in BUGS:
            w = 2 * math.pi / per; a = w * t + ph
            def pos(a_): return c_ + V((amp.x * math.sin(a_), amp.y * math.sin(2 * a_) * 0.5, amp.z * math.sin(3 * a_ + 0.7)))   # 8자 비행
            p = pos(a); dp = pos(a + 0.05) - pos(a - 0.05); dpp = pos(a + 0.05) - 2 * p + pos(a - 0.05)
            yaw = math.atan2(dp.y, dp.x); pitch = -math.atan2(dp.z, math.hypot(dp.x, dp.y)) * 0.7
            turn = (dp.x * dpp.y - dp.y * dpp.x) / max(dp.length ** 3, 1e-6); roll = max(-0.6, min(0.6, -turn * 0.25))
            root.location = p + V((0, 0, 0.04 * math.sin(t * 2 * math.pi * 3.0)))   # 날갯짓에 몸이 살짝 오르내림
            root.rotation_euler = (roll, pitch, yaw)
            for w_, side, front in wings:
                fl = math.sin(2 * math.pi * float(opt("--날갯짓", "3.0")) * t + (0 if front else 1.2) + ph)
                w_.rotation_euler = (side * (0.15 + 0.6 * fl), 0, 0)      # 몸 축(X)을 중심으로 위아래로 침
    fly(float(opt("--시각", "0.6")))

    # ── 빛줄기(빛갈림): 오른쪽 위 뒤 햇살 방향으로 공중에 걸린 옅은 빛기둥 — 연주곡 세기에 따라 밝아졌다 흐려지고 천천히 흔들림 ─────
    #   (사용자 2026-12-03 '배경의 빛갈림도 연주곡에 따라 서서히 움직이는 것으로', 광고 영상 → 은은하게)
    #   빛기둥 = 길쭉한 원기둥 속 '빛나는 안개'(부피 발광, 계산이 가벼움) + 흐르는 먼지 결, 양 끝은 옅게 사라짐
    import json as _js
    MUS = _js.load(open(opt("--빛박자", ""), encoding="utf-8")) if opt("--빛박자", "") else None
    ENV = MUS.get("세기", []) if MUS else []; EDT = MUS.get("세기간격", 0.1) if MUS else 0.1
    SECS = [c["시작초"] for c in MUS.get("구간", [])][1:] if MUS else []; BARS_ = (MUS["박초"] * MUS["박자"]) if MUS else 2.0
    SUNDIR = V((-0.6, -0.12, -0.8)).normalized()                         # 사진처럼 오른쪽 위에서 왼쪽 아래로 (뒤에서 카메라 쪽으로 향하면 빛기둥이 터널·고리처럼 보였음)
    RAYS = []
    def ray_mat(name):
        """겉면만 쓰는 빛기둥: 가운데(정면으로 보이는 면)는 밝고 둘레로 갈수록 투명 — 부피 안개는 기타샷 렌더에서 고리 무늬(계단)로 보였음"""
        m_ = bpy.data.materials.new(name); m_.use_nodes = True; nt = m_.node_tree; nt.nodes.clear(); L = nt.links.new
        out = N_(nt, "ShaderNodeOutputMaterial"); em = N_(nt, "ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.82, 0.52, 1)
        tr = N_(nt, "ShaderNodeBsdfTransparent"); ad = N_(nt, "ShaderNodeAddShader")
        tc = N_(nt, "ShaderNodeTexCoord"); sp_ = N_(nt, "ShaderNodeSeparateXYZ"); L(tc.outputs["Generated"], sp_.inputs[0])
        e1 = N_(nt, "ShaderNodeMapRange"); e1.inputs["From Min"].default_value = 0.0; e1.inputs["From Max"].default_value = 0.4; L(sp_.outputs["Z"], e1.inputs["Value"])    # 아래 끝 옅게
        e2 = N_(nt, "ShaderNodeMapRange"); e2.inputs["From Min"].default_value = 1.0; e2.inputs["From Max"].default_value = 0.65; L(sp_.outputs["Z"], e2.inputs["Value"])   # 위 끝 옅게
        lw = N_(nt, "ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
        fc = N_(nt, "ShaderNodeMath"); fc.operation = "SUBTRACT"; fc.inputs[0].default_value = 1.0; L(lw.outputs["Facing"], fc.inputs[1])
        pw = N_(nt, "ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 2.5; L(fc.outputs[0], pw.inputs[0])                                        # 둘레 부드럽게
        mp = N_(nt, "ShaderNodeMapping"); L(tc.outputs["Object"], mp.inputs["Vector"]); mp.inputs["Scale"].default_value = (1.0, 1.0, 0.35)
        nz = N_(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.0; nz.inputs["Detail"].default_value = 3; L(mp.outputs["Vector"], nz.inputs["Vector"])
        e4 = N_(nt, "ShaderNodeMapRange"); e4.inputs["From Min"].default_value = 0.3; e4.inputs["From Max"].default_value = 0.7; e4.inputs["To Min"].default_value = 0.4; L(nz.outputs["Fac"], e4.inputs["Value"])
        m1 = N_(nt, "ShaderNodeMath"); m1.operation = "MULTIPLY"; L(e1.outputs["Result"], m1.inputs[0]); L(e2.outputs["Result"], m1.inputs[1])
        m2 = N_(nt, "ShaderNodeMath"); m2.operation = "MULTIPLY"; L(m1.outputs[0], m2.inputs[0]); L(pw.outputs[0], m2.inputs[1])
        m3 = N_(nt, "ShaderNodeMath"); m3.operation = "MULTIPLY"; L(m2.outputs[0], m3.inputs[0]); L(e4.outputs["Result"], m3.inputs[1])
        st = N_(nt, "ShaderNodeValue"); st.outputs[0].default_value = 1.0
        m4 = N_(nt, "ShaderNodeMath"); m4.operation = "MULTIPLY"; L(m3.outputs[0], m4.inputs[0]); L(st.outputs[0], m4.inputs[1])
        L(m4.outputs[0], em.inputs["Strength"]); L(tr.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1]); L(ad.outputs[0], out.inputs["Surface"])
        return m_, st, mp
    NR = int(opt("--빛줄기", "5")); RB = float(opt("--빛줄기세기", "0.6"))
    for k in range(NR):
        u = (k + 0.5) / NR; x0 = -2.6 + 5.4 * u + float(rng.uniform(-0.3, 0.3)); y0 = Y(float(rng.uniform(0.0, 1.8))); z0 = gz + float(rng.uniform(1.2, 2.4))   # 빛기둥이 지나는 한 점(인물 둘레·뒤쪽 공중)
        ln_ = float(rng.uniform(5.0, 7.0)); rad = float(rng.uniform(0.25, 0.55))
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=rad, depth=ln_, end_fill_type="NOTHING", location=(0, 0, 0)); c_ = bpy.context.object; c_.name = "빛줄기"
        rm, st, mp = ray_mat(f"빛줄기{k}"); c_.data.materials.append(rm); c_.visible_shadow = False; c_.visible_diffuse = False; c_.visible_glossy = False; c_.visible_transmission = False
        for p_ in c_.data.polygons: p_.use_smooth = True
        c_.rotation_mode = "QUATERNION"; q0 = (-SUNDIR).to_track_quat("Z", "Y"); c_.rotation_quaternion = q0
        piv = V((x0, y0, z0)) - SUNDIR * (ln_ * 0.5); c_.location = piv + SUNDIR * (ln_ * 0.5)   # piv = 빛이 들어오는 위 끝(흔들림 축)
        RAYS.append((c_, st, mp, piv, ln_, q0, float(rng.uniform(0, 6.3)), float(rng.uniform(0.7, 1.3))))
    def env_at(t):
        if not ENV: return 0.5
        i = t / EDT; i0 = int(max(0, min(len(ENV) - 1, math.floor(i)))); i1 = min(len(ENV) - 1, i0 + 1); f_ = i - math.floor(i)
        return ENV[i0] * (1 - f_) + ENV[i1] * f_
    def rays(t):
        e = env_at(t); sw = 0.0
        for s0 in SECS:                                                  # 구간이 바뀔 때 빛이 살짝 부풀었다 가라앉음 (2초)
            d_ = t - s0 + 0.4
            if 0 < d_ < 2.5: sw = max(sw, math.sin(math.pi * d_ / 2.5))
        per = BARS_ * 8                                                   # 여덟 마디마다 한 번 천천히 흔들림
        for c_, st, mp, piv, ln_, q0, ph, sp in RAYS:
            st.outputs[0].default_value = RB * (0.45 + 0.75 * e + 0.45 * sw) * (0.8 + 0.2 * math.sin(2 * math.pi * t / (per * sp) + ph))
            ang = math.radians(2.2) * math.sin(2 * math.pi * t / (per * sp) + ph); ax = V((0.3, -0.2, 1.0)).normalized()
            q = M.Rotation(ang, 4, ax).to_quaternion() @ q0; c_.rotation_quaternion = q
            c_.location = piv - (q @ V((0, 0, 1))) * (ln_ * 0.5)   # 위 끝(햇살 쪽)을 축으로 돎
            mp.inputs["Location"].default_value = (0.0, 0.0, t * 0.12)   # 먼지 결이 빛을 따라 천천히 흐름
        sun.data.energy = float(opt("--햇살", "3.5")) * (0.85 + 0.3 * e + 0.15 * sw)
    # ── 빛: 사진처럼 오른쪽 위 뒤에서 따뜻한 햇살, 왼쪽 앞에서 푸르스름한 숲빛 ─────
    sun = bpy.data.objects.new("햇살", bpy.data.lights.new("햇살", "SUN")); sun.data.energy = float(opt("--햇살", "3.5")); sun.data.color = (1.0, 0.86, 0.62); sun.data.angle = math.radians(3)
    sun.rotation_euler = (V((0, 0, 0)) - V((2.5, 6.0, 7.0))).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(sun)
    def area(name, loc, power, size, col, aim=(0, -1.0, 0.6)):
        L = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA")); L.data.energy = power; L.data.size = size; L.data.color = col
        sc.collection.objects.link(L); L.location = V(loc) + V((0, 0, gz)); L.rotation_euler = (V(aim) + V((0, 0, gz)) - L.location).to_track_quat("-Z", "Y").to_euler()
    area("숲빛", (-2.5, -3.5, 2.5), float(opt("--숲빛", "180")), 2.5, (0.6, 0.85, 0.75))
    area("뒤윤곽", (1.5, 2.5, 2.6), float(opt("--윤곽빛", "200")), 1.2, (1.0, 0.8, 0.55), aim=(0, 0, 1.1))
    print(f"  스팀펑크 소품: 톱니 {ng}개, 수정 무리, 구리 관·증기·압력계, 고사리, 이끼 더미(잔털), 돌, 뿌리, 등불 2, 빛 티끌")

    def update(t):
        for mp in STEAM: mp.inputs["Location"].default_value = (0.0, 0.0, -t * 0.45)   # 증기 무늬가 위로 흘러 피어오름
        for d_, p0, ph, sp in DUST: d_.location = p0 + V((0.05 * math.sin(t * sp + ph), 0.04 * math.cos(t * sp * 0.8 + ph), 0.06 * math.sin(t * sp * 0.6 + ph * 2)))
        fly(t); rays(t)
    rays(float(opt("--시각", "0.6")))
    return update
