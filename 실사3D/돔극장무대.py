# -*- coding: utf-8 -*-
"""돔 극장 무대 (사용자 2026-12-06 '이것을 돔형 무대로 만들어줘 모델10 배치' — 오페라 극장 천장을 어안 렌즈로 찍은 둥근 그림 한 장)
   둥근 어안 그림을 큰 반구(돔) 안쪽에 그대로 입힘: 그림 가운데 = 돔 꼭대기(샹들리에), 그림 테두리 = 돔 아래 끝(지평선),
   그림 아래쪽(무대 막) = 인물 뒤(+Y), 그림 왼쪽 = 무대를 보고 섰을 때 왼쪽(-X) — 천체 투영관(돔 영상)과 같은 방식
   바닥 = 붉은 융단, 가운데 = 둥근 나무 단상(금빛 테 + 따뜻한 빛 띠), 조명 = 위 핀 조명·앞 주광·뒤 금빛 테두리 빛·샹들리에 빛
   build(sc, opt) → 인물은 원점(단상 위, 높이 0)에 서서 -Y(카메라 쪽)를 봄. 단위 m
   --돔그림 <그림>(기본 실사3D/돔극장/극장돔.jpg) --돔반지름 13 --돔빛 1.0 --돔원 0.485(그림에서 원의 반지름, 0.5 = 그림 끝까지) --돔뒤 2.0(돔 가운데를 인물 뒤로)
   --핀조명 1.0 --단상 1(0 이면 단상 없음)
   무대_선샷.py --무대 돔극장 / 기타샷 은 아직 연결 안 함"""
import bpy, bmesh, math, os, mathutils
V = mathutils.Vector
HERE = os.path.dirname(os.path.abspath(__file__))
FLOOR = -0.30


def _p(nt, name, col, rough, metal=0.0, bump=0.0, scale=40.0):
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if bump:
        tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 10
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.01
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"]); nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return b


def mat(name, col, rough=0.6, metal=0.0, bump=0.0, scale=40.0, emit=None, es=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = _p(m.node_tree, name, col, rough, metal, bump, scale)
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = es
    return m


def link(sc, name, bm, m, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); o.location = loc; sc.collection.objects.link(o); return o


def dome(sc, pic, R, C, strength, rmax):
    """반구 안쪽에 어안 그림: 꼭대기에서 잰 각 θ(0~90°) → 그림 가운데에서의 거리 r = rmax·θ/90°, 방향은 그대로"""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new(); NT, NP = 64, 160
    top = bm.verts.new((0, 0, R)); rows = []
    for i in range(1, NT + 1):
        th = math.radians(90.0) * i / NT
        rows.append([bm.verts.new((R * math.sin(th) * math.cos(2 * math.pi * j / NP), R * math.sin(th) * math.sin(2 * math.pi * j / NP), R * math.cos(th))) for j in range(NP)])
    for j in range(NP): bm.faces.new((top, rows[0][(j + 1) % NP], rows[0][j]))
    for i in range(NT - 1):
        for j in range(NP): bm.faces.new((rows[i][j], rows[i][(j + 1) % NP], rows[i + 1][(j + 1) % NP], rows[i + 1][j]))
    for f in bm.faces:
        for lp in f.loops:
            d = lp.vert.co / R; th = math.acos(max(-1.0, min(1.0, d.z))); h = math.hypot(d.x, d.y)
            r = rmax * th / (math.pi / 2); hx, hy = (d.x / h, d.y / h) if h > 1e-6 else (0.0, 0.0)
            lp[uv].uv = (0.5 + r * hx, 0.5 - r * hy)        # +Y(인물 뒤) → 그림 아래(무대 막), -X → 그림 왼쪽
    m = bpy.data.materials.new("돔극장_돔"); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(os.path.abspath(pic)); tex.interpolation = "Cubic"; tex.extension = "EXTEND"
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = strength
    nt.links.new(tex.outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    o = link(sc, "극장돔", bm, m, C)
    o.visible_shadow = False                               # 돔은 빛을 내는 벽 — 그림자를 만들지 않음(안쪽 조명이 막히지 않게)
    return o


def disk(r, z0, z1, n=96):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r, depth=z1 - z0, matrix=mathutils.Matrix.Translation((0, 0, (z0 + z1) / 2)))
    return bm


def light(sc, name, kind, loc, aim, power, col, size=1.0, spot=None):
    ld = bpy.data.lights.new(name, kind); ld.energy = power; ld.color = col
    if kind == "AREA": ld.size = size
    if kind == "SPOT": ld.spot_size = math.radians(spot or 30); ld.spot_blend = 0.35; ld.shadow_soft_size = size
    o = bpy.data.objects.new(name, ld); o.location = loc; o.rotation_euler = (V(aim) - V(loc)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o); return o


def build(sc, opt=None):
    opt = opt or (lambda k, d=None: d)
    R = float(opt("--돔반지름", "13")); back = float(opt("--돔뒤", "2.0"))
    pic = opt("--돔그림", os.path.join(HERE, "돔극장", "극장돔.jpg"))
    w = sc.world or bpy.data.worlds.new("세계"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1)
    dome(sc, pic, R, (0, back, FLOOR), float(opt("--돔빛", "1.0")), float(opt("--돔원", "0.485")))
    # 바닥: 짙은 붉은 융단
    link(sc, "융단", disk(R + 0.5, FLOOR - 0.05, FLOOR, 128), mat("돔극장_융단", (0.16, 0.012, 0.018), 0.92, bump=0.25, scale=180), (0, back, 0))
    if opt("--단상", "1") != "0":   # 둥근 나무 단상(윗면 = 0) + 금빛 테 + 아래 따뜻한 빛 띠
        link(sc, "단상", disk(2.4, FLOOR, -0.02), mat("돔극장_단상옆", (0.55, 0.36, 0.12), 0.32, metal=1.0, bump=0.1, scale=60))
        link(sc, "단상윗면", disk(2.32, -0.02, 0.0), mat("돔극장_마루", (0.07, 0.035, 0.018), 0.22, bump=0.08, scale=12))
        link(sc, "단상빛띠", disk(2.44, FLOOR + 0.02, FLOOR + 0.05), mat("돔극장_빛띠", (1.0, 0.7, 0.35), 0.5, emit=(1.0, 0.62, 0.28), es=6.0))
    k = float(opt("--핀조명", "1.0"))
    light(sc, "핀조명", "SPOT", (0.0, -2.2, 8.5), (0, 0, 1.0), 2600 * k, (1.0, 0.9, 0.78), 0.25, 18)          # 위에서 인물만 동그랗게
    light(sc, "앞주광", "AREA", (1.8, -4.2, 3.2), (0, 0, 1.3), 260 * k, (1.0, 0.92, 0.82), 2.5)               # 얼굴을 부드럽게
    light(sc, "뒤테두리", "AREA", (-0.8, 2.6, 2.8), (0, 0, 1.3), 220 * k, (1.0, 0.72, 0.4), 1.5)              # 머리·어깨 금빛 테두리
    light(sc, "샹들리에빛", "POINT", (0, back, FLOOR + R * 0.82), (0, back, 0), 3000 * k, (1.0, 0.8, 0.55), 1.2)  # 돔 꼭대기 샹들리에가 아래를 비춤
    print(f"  돔 극장: 반지름 {R}m, 그림 {os.path.basename(pic)}")


CLOTH_WORDS = ("gown", "dress", "skirt", "shirt", "top", "suit", "jacket", "pants", "camisole")


def matte_cloth(objs, gloss=0.3):
    """옷을 천처럼 무광으로(사용자 2026-12-06 '드레스 번들거림 줄이고'): 옷 이름(gown·dress…)이 든 메시 재질의
       거칠기를 높이고(1 - 0.5·gloss), 반사 세기를 gloss 배로, 코팅은 끄고, 천 결(시른)을 살짝 — 핀 조명에 비닐처럼 번들거리던 것"""
    done = set()
    for o in objs:
        if o is None or o.type != "MESH" or not any(w in o.name.lower() for w in CLOTH_WORDS): continue
        for m in o.data.materials:
            if not m or not m.use_nodes or m.name in done: continue
            done.add(m.name)
            for b in m.node_tree.nodes:
                if b.type != "BSDF_PRINCIPLED": continue
                for k, v in (("Roughness", 1.0 - 0.5 * gloss), ("Coat Weight", 0.0), ("Sheen Weight", 0.5), ("Sheen Roughness", 0.6)):
                    i = b.inputs.get(k)
                    if i is None: continue
                    for l in list(i.links): m.node_tree.links.remove(l)
                    i.default_value = v
                sp = b.inputs.get("Specular IOR Level")
                if sp is not None:
                    for l in list(sp.links): m.node_tree.links.remove(l)
                    sp.default_value = 0.5 * gloss
            print(f"  옷 무광: {o.name} / {m.name}")


def gloss_hair(objs, shine=0.6):
    """머리카락에 윤기(사용자 2026-12-07 '머리카락이 좀 윤기가 흐르는게 나을것같아'): 이름에 hair 가 든 메시 재질의
       거칠기를 0.7 → 0.7-0.45·shine 로 낮추고 반사 세기를 올리며, 얇은 코팅(0.3·shine, 거칠기 0.25)으로 핀 조명에 결 따라 밝은 띠가 생기게"""
    done = set()
    for o in objs:
        if o is None or o.type != "MESH" or "hair" not in o.name.lower(): continue
        for m in o.data.materials:
            if not m or not m.use_nodes or m.name in done: continue
            done.add(m.name)
            for b in m.node_tree.nodes:
                if b.type != "BSDF_PRINCIPLED": continue
                for k, v in (("Roughness", 0.7 - 0.45 * shine), ("Specular IOR Level", 0.5 + 0.4 * shine), ("Coat Weight", 0.3 * shine), ("Coat Roughness", 0.25)):
                    i = b.inputs.get(k)
                    if i is None: continue
                    for l in list(i.links): m.node_tree.links.remove(l)
                    i.default_value = v
            print(f"  머리 윤기: {o.name} / {m.name}")
