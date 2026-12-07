# -*- coding: utf-8 -*-
"""저녁(기본)·밤 공연 안뜰 무대 — 산 미겔을 닮은 새 무대를 블렌더로 직접 지음 (사용자 2026-12-06 '산미겔 무대에서 유사하게 만들었으면' → '산 미겔 닮은 새 무대 · 밤 공연 조명')
   2층 아치 회랑이 세 면을 두른 옛 저택 안뜰(황토 회벽·돌기둥·나무 난간·기와 처마·붉은 벽돌 바닥) + 가운데 분수 + 돌 단상(공연 자리)
   밤: 별 하늘·달빛, 줄 전구·카페 전구(큰 둥근 호박빛 전구), 벽 등, 무대 조명 탑 2개(자홍·청록·호박 빛줄기, 옅은 안개)
   모두 직접 만든 모양·재질(받은 자료 없음) → 출처 표시 없이 수익 영상에도 쓸 수 있음
   build(sc, opt) → 인물은 원점(단상 위, 높이 0)에 서서 -Y(카메라 쪽)를 봄. 안뜰 바닥은 -0.30m. 단위 m
   --시간 저녁(기본: 해가 지평선 바로 위, 푸른·주황 하늘, --해높이 4 --해방향 70 --하늘빛 0.35 --노을세기 2.5) | 밤(별·달빛, 더 어두움)
   --식탁 0 이면 식탁·의자를 빼고 찍음 (기본은 양옆에 식탁 12개)
   --천장 반구(기본: 반구 안쪽에 우주 그림 실사3D/안뜰밤/우주하늘.png — 뒤 반쪽에 한 장, 앞 반쪽은 거울, 아래 34%는 지붕선 아래. --하늘그림 <그림> --그림빛 1.0 --그림아래 0.34 --반구반지름 15 --달빛 2200, --하늘그림 0 이면 검은 반구만) | 아치(하늘 그린 원통 아치, --천장하늘 밤|저녁) | 0(진짜 하늘)
   --분위기 우주 = 보랏빛 대리석 벽·기둥(결 속 푸른·보랏빛 발광), 젖은 흑요석 바닥(틈에서 푸른빛), 청록 네온 선(아치 띠·난간·처마·단상), 단상 윗면 우주 그림, 분수 대신 푸른 반투명 수정 + 떠다니는 빛 알갱이 + 빛나는 외계 풀, 기둥을 감은 빛나는 꽃 덩굴, 짙은 결정 가구·어두운 유리 식탁 + 작은 빛 결정, 안개 0.012, 빛번짐(--빛번짐 0.5), 18mm 샷 (사용자 2026-12-06 그림 + 바깥 프롬프트 참고) (기본 = 안뜰: 황토 회벽·벽돌·분수)
   기타샷: --무대 안뜰밤 --조명 없음 [--안개 0.012] [--무대빛 1.0] [--전구빛 1.0] [--깃발 1(색종이 깃발, 기본은 카페 전구)]
   샘플만: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/안뜰밤무대.py -- <폴더> [--크기 960x540] [--샘플 96] [--샷 0,1,2]"""
import bpy, bmesh, math, random, os, sys, mathutils
V = mathutils.Vector; M = mathutils.Matrix
FLOOR = -0.30          # 안뜰 바닥 높이 (단상 위 = 0)
HX, Y0, Y1 = 8.0, -7.0, 5.5   # 안뜰 안쪽 넓이: x ±8, y -7(카메라 쪽, 열림) ~ 5.5(뒤 회랑)
BAY = 3.2; COLH = 2.9; ARCH_R = 1.25; F2 = 4.6; DEPTH = 2.8; TOP = 8.0   # 아치 칸 너비, 기둥 높이, 아치 반지름, 2층 바닥, 회랑 깊이, 처마 높이

def _mat(name, col, rough=0.8, bump=0.0, scale=8.0, metal=0.0, vary=0.0, emit=None, es=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = es
    if bump or vary:
        tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 8
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        if bump:
            bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.02
            nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
        if vary:      # 얼룩: 큰 무늬로 색을 어둡게·밝게
            n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = scale * 0.12; n2.inputs["Detail"].default_value = 6; nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[6].default_value = (*col, 1)
            cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = 0.3; cr.color_ramp.elements[0].color = (1 - vary, 1 - vary, 1 - vary, 1); cr.color_ramp.elements[1].position = 0.7
            nt.links.new(n2.outputs["Fac"], cr.inputs[0]); nt.links.new(cr.outputs[0], mx.inputs[7]); mx.inputs[0].default_value = 1.0; nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    return m

def _tile_mat(name, c1, c2, mortar, sx, sy, rough=0.45, bump=0.6):
    """벽돌·타일 바닥 (Brick 무늬, 살짝 젖은 듯 빛이 비침)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); br = nt.nodes.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 1.0
    br.inputs["Color1"].default_value = (*c1, 1); br.inputs["Color2"].default_value = (*c2, 1); br.inputs["Mortar"].default_value = (*mortar, 1)
    br.inputs["Mortar Size"].default_value = 0.012; br.inputs["Brick Width"].default_value = sx; br.inputs["Row Height"].default_value = sy
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"]); nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 3.0; n.inputs["Detail"].default_value = 6; nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.35; mr.inputs[2].default_value = 0.7; mr.inputs[3].default_value = rough * 0.55; mr.inputs[4].default_value = rough * 1.6
    nt.links.new(n.outputs["Fac"], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.01
    nt.links.new(br.outputs["Fac"], bp.inputs["Height"]); bp.invert = True; nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m

def _marble(name, base, vein, rough=0.25, scale=1.2, glow=0.0, glow_col=(0.25, 0.35, 1.0)):
    """대리석: 짙은 바탕 + 밝은 결(물결 무늬를 비틀어 갈라진 줄처럼), 반들반들"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale * 2; n.inputs["Detail"].default_value = 10; nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    w = nt.nodes.new("ShaderNodeTexWave"); w.inputs["Scale"].default_value = scale; w.inputs["Distortion"].default_value = 9.0; w.inputs["Detail"].default_value = 8; w.wave_profile = "SIN"
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "ADD"; nt.links.new(tc.outputs["Object"], vm.inputs[0]); nt.links.new(n.outputs["Color"], vm.inputs[1]); nt.links.new(vm.outputs[0], w.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements; el[0].position = 0.0; el[0].color = (*vein, 1); el[1].position = 0.022; el[1].color = (*base, 1)
    e = el.new(0.7); e.color = (base[0] * 0.7, base[1] * 0.7, base[2] * 0.75, 1)
    nt.links.new(w.outputs["Fac"], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = 0.3
    if glow:      # 결 속에서 빛이 새어 나옴(프롬프트 'glowing internal veins, purple and deep blue')
        gm = nt.nodes.new("ShaderNodeMapRange"); gm.inputs[1].default_value = 0.03; gm.inputs[2].default_value = 0.0; nt.links.new(w.outputs["Fac"], gm.inputs[0])
        b.inputs["Emission Color"].default_value = (*glow_col, 1); ml = nt.nodes.new("ShaderNodeMath"); ml.operation = "MULTIPLY"; ml.inputs[1].default_value = glow
        nt.links.new(gm.outputs[0], ml.inputs[0]); nt.links.new(ml.outputs[0], b.inputs["Emission Strength"])
    return m

def _obsidian_floor(name):
    """젖은 흑요석 바닥 타일 + 갈라진 틈에서 새어 나오는 푸른·보랏빛(프롬프트 'cracked patterns glowing with subtle bioluminescent energy')"""
    m = _tile_mat(name, (0.022, 0.022, 0.034), (0.016, 0.016, 0.026), (0.006, 0.006, 0.01), 1.2, 0.8, 0.10, 0.8); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 0.9
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.5; nz.inputs["Detail"].default_value = 6; nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "MULTIPLY_ADD"; nt.links.new(nz.outputs["Color"], vm.inputs[0]); vm.inputs[1].default_value = (0.35, 0.35, 0.35); nt.links.new(tc.outputs["Object"], vm.inputs[2]); nt.links.new(vm.outputs[0], vo.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeMapRange"); cr.inputs[1].default_value = 0.012; cr.inputs[2].default_value = 0.0; nt.links.new(vo.outputs["Distance"], cr.inputs[0])
    mask = nt.nodes.new("ShaderNodeTexNoise"); mask.inputs["Scale"].default_value = 0.25; nt.links.new(tc.outputs["Object"], mask.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.5; mr.inputs[2].default_value = 0.62; nt.links.new(mask.outputs["Fac"], mr.inputs[0])     # 틈은 군데군데만
    ml = nt.nodes.new("ShaderNodeMath"); ml.operation = "MULTIPLY"; nt.links.new(cr.outputs[0], ml.inputs[0]); nt.links.new(mr.outputs[0], ml.inputs[1])
    ml2 = nt.nodes.new("ShaderNodeMath"); ml2.operation = "MULTIPLY"; ml2.inputs[1].default_value = 1.0; nt.links.new(ml.outputs[0], ml2.inputs[0])
    b.inputs["Emission Color"].default_value = (0.25, 0.3, 1.0, 1); nt.links.new(ml2.outputs[0], b.inputs["Emission Strength"]); b.inputs["Metallic"].default_value = 0.15
    return m

_AN0 = {}
def animate(sc, t, dome_deg=0.8, cry=(0.0, 3.6)):
    """영상용 무대 움직임 (사용자 2026-12-06 '뒤쪽 대형 수정은 서서히 색상이 바뀌고 변경되고 · 하늘 돔도 서서히 돌아가면'): 초 t 의 모습으로
       하늘 돔 = 가운데 세로축으로 초당 dome_deg° 돎 · 수정 = 색이 청록→파랑→보라→자홍 으로 천천히 갔다 돌아오고(40초 한 번),
       기둥마다 길이가 숨 쉬듯 늘었다 줄고(±12%, 서로 다른 박자), 무더기 전체가 천천히 돌며(초당 0.6°), 빛 알갱이는 더 빨리 감돎(초당 4°)"""
    import colorsys
    R = lambda deg, p: M.Translation(p) @ M.Rotation(math.radians(deg), 4, "Z") @ M.Translation(-p)
    pc = V((cry[0], cry[1], 0.0))
    for o in sc.objects:
        n = o.name
        if n in ("우주반구", "검은반구") or n.startswith("수정") or n.startswith("외계풀"):
            if n not in _AN0: _AN0[n] = o.matrix_world.copy()
            m0 = _AN0[n]
            if n in ("우주반구", "검은반구"): o.matrix_world = M.Translation(m0.translation) @ M.Rotation(math.radians(dome_deg * t), 4, "Z") @ m0.to_3x3().to_4x4()
            elif n == "수정_빛알갱이": o.matrix_world = R(4.0 * t, pc) @ m0
            elif n.startswith("수정") and n[2:].isdigit():
                k = int(n[2:]); g = 1.0 + 0.12 * math.sin(2 * math.pi * t / (9.0 + 1.7 * k) + k * 1.3)
                o.matrix_world = R(0.6 * t, pc) @ m0 @ M.Diagonal((1.0, 1.0, g, 1.0))
    hue = 0.53 + 0.31 * (0.5 - 0.5 * math.cos(2 * math.pi * t / 40.0))          # 청록 0.53 ↔ 자홍 0.84 를 천천히 오감(빨강·초록으로는 안 감)
    c = colorsys.hsv_to_rgb(hue, 0.7, 1.0); ce = colorsys.hsv_to_rgb(hue, 0.6, 1.0)
    m = bpy.data.materials.get("우주_수정")
    if m: b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Emission Color"].default_value = (*ce, 1)
    lt = sc.objects.get("수정_빛")
    if lt: lt.data.color = ce

def post(sc, bloom=0.5):
    """후처리 빛번짐(프롬프트 'natural camera bloom, glow') — 블렌더 5 합성 노드"""
    try:
        ng = bpy.data.node_groups.new("안뜰_후처리", "CompositorNodeTree"); ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers"); gl = ng.nodes.new("CompositorNodeGlare"); out = ng.nodes.new("NodeGroupOutput")
        gl.inputs["Type"].default_value = "Bloom"; gl.inputs["Quality"].default_value = "High"; gl.inputs["Threshold"].default_value = 1.0; gl.inputs["Strength"].default_value = bloom; gl.inputs["Size"].default_value = 0.6
        ng.links.new(rl.outputs["Image"], gl.inputs["Image"]); ng.links.new(gl.outputs["Image"], out.inputs[0]); sc.compositing_node_group = ng; sc.render.use_compositing = True
        print("  빛번짐(블룸) 켬", bloom)
    except Exception as e: print("  빛번짐 못 켬:", e)

class Stage:
    def __init__(s, sc, seed=7, style="안뜰"):
        s.sc = sc; s.rnd = random.Random(seed); s.root = bpy.data.objects.new("안뜰밤", None); sc.collection.objects.link(s.root); s.lights = []
        s.m_wall = _mat("안뜰_황토벽", (0.62, 0.33, 0.13), 0.9, 0.35, 14.0, vary=0.45)
        s.m_wall2 = _mat("안뜰_붉은벽", (0.42, 0.10, 0.06), 0.9, 0.35, 14.0, vary=0.4)
        s.m_white = _mat("안뜰_흰띠", (0.72, 0.66, 0.55), 0.85, 0.25, 18.0, vary=0.3)
        s.m_stone = _mat("안뜰_돌", (0.46, 0.42, 0.36), 0.8, 0.5, 30.0, vary=0.35)
        s.m_wood = _mat("안뜰_나무", (0.12, 0.065, 0.035), 0.6, 0.4, 40.0, vary=0.3)
        s.m_roof = _mat("안뜰_기와", (0.45, 0.17, 0.09), 0.75, 0.5, 20.0, vary=0.4)
        s.m_floor = _tile_mat("안뜰_벽돌바닥", (0.40, 0.17, 0.10), (0.30, 0.12, 0.07), (0.12, 0.10, 0.09), 0.42, 0.21)
        s.m_dais = _tile_mat("안뜰_단상돌", (0.42, 0.38, 0.33), (0.34, 0.31, 0.27), (0.10, 0.09, 0.08), 0.8, 0.4, 0.5, 0.4)
        s.m_iron = _mat("안뜰_검은쇠", (0.02, 0.02, 0.022), 0.45, metal=0.9)
        s.m_pot = _mat("안뜰_화분", (0.50, 0.22, 0.12), 0.8, 0.3, 20.0, vary=0.3)
        s.m_leaf = _mat("안뜰_잎", (0.05, 0.16, 0.04), 0.5, vary=0.5, scale=30.0)
        s.m_flower = _mat("안뜰_꽃", (0.65, 0.04, 0.28), 0.6, vary=0.4, scale=40.0)
        s.m_water = _mat("안뜰_물", (0.01, 0.05, 0.06), 0.03, 0.15, 6.0, emit=(0.05, 0.5, 0.6), es=0.25)
        s.m_bulb = _mat("안뜰_전구", (1, 0.8, 0.5), 0.3, emit=(1.0, 0.62, 0.28), es=40.0)
        s.m_cafe = _mat("안뜰_카페전구", (1.0, 0.6, 0.3), 0.15, emit=(1.0, 0.4, 0.09), es=7.0)
        s.m_lamp = _mat("안뜰_등불", (1, 0.7, 0.4), 0.3, emit=(1.0, 0.55, 0.2), es=25.0)
        s.m_door = _mat("안뜰_문", (0.07, 0.10, 0.11), 0.6, 0.4, 50.0, vary=0.3)
        s.m_glow = _mat("안뜰_창불빛", (1, 0.7, 0.4), 0.5, emit=(1.0, 0.5, 0.18), es=3.0)
        s.style = style; s.m_neon = _mat("안뜰_네온", (0.2, 0.9, 1.0), 0.3, emit=(0.15, 0.85, 1.0), es=12.0)
        if style == "우주":   # 우주 분위기(사용자 2026-12-06 그림 '이런 느낌도 좋을 것 같아'): 보랏빛 대리석 벽·기둥, 짙은 슬레이트 바닥(물기 반사), 네온 선, 유리 식탁, 수정 조각
            s.m_wall = _marble("우주_보라대리석", (0.07, 0.035, 0.15), (0.20, 0.13, 0.34), 0.2, 0.5, 0.4, (0.35, 0.3, 1.0))
            s.m_wall2 = _marble("우주_짙은자주벽", (0.10, 0.03, 0.07), (0.30, 0.16, 0.30), 0.5, 0.4)
            s.m_white = _marble("우주_띠대리석", (0.10, 0.07, 0.20), (0.24, 0.18, 0.38), 0.15, 0.9, 0.3, (0.3, 0.4, 1.0))
            s.m_stone = _marble("우주_기둥대리석", (0.06, 0.04, 0.13), (0.22, 0.16, 0.36), 0.12, 0.9, 0.5, (0.5, 0.25, 1.0))
            s.m_floor = _obsidian_floor("우주_흑요석바닥")
            s.m_dais = _tile_mat("우주_단상", (0.03, 0.03, 0.05), (0.025, 0.025, 0.04), (0.01, 0.01, 0.015), 1.3, 0.65, 0.1, 0.3)
            s.m_flower = _mat("우주_꽃", (0.55, 0.15, 0.85), 0.5, vary=0.4, scale=40.0, emit=(0.5, 0.15, 0.9), es=0.8)
            s.m_leaf = _mat("우주_잎", (0.03, 0.12, 0.10), 0.4, vary=0.5, scale=30.0)
            s.m_glass = bpy.data.materials.new("우주_유리상판"); s.m_glass.use_nodes = True; gb = s.m_glass.node_tree.nodes["Principled BSDF"]
            gb.inputs["Base Color"].default_value = (0.30, 0.22, 0.45, 1); gb.inputs["Transmission Weight"].default_value = 0.9; gb.inputs["Roughness"].default_value = 0.05; gb.inputs["IOR"].default_value = 1.5   # 어두운 보랏빛 결정 상판
            s.m_wood = _marble("우주_결정가구", (0.025, 0.02, 0.04), (0.25, 0.2, 0.45), 0.15, 2.0)       # 의자·난간·들보 = 짙은 결정질(반들반들)
            s.m_flower2 = _mat("우주_청록꽃", (0.1, 0.8, 0.75), 0.5, vary=0.3, scale=40.0, emit=(0.05, 0.9, 0.8), es=1.5)
            s.m_flower = _mat("우주_꽃", (0.55, 0.15, 0.85), 0.5, vary=0.4, scale=40.0, emit=(0.5, 0.15, 0.9), es=1.5)
            s.m_tipglow = _mat("우주_빛끝", (0.2, 0.9, 1.0), 0.3, emit=(0.15, 0.85, 1.0), es=2.5)

    def obj(s, name, bm, mat, mw=None, smooth=False):
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        if smooth:
            for p in me.polygons: p.use_smooth = True
        o = bpy.data.objects.new(name, me); s.sc.collection.objects.link(o); o.parent = s.root
        if mat: me.materials.append(mat)
        if mw is not None: o.matrix_world = mw
        return o
    def box(s, name, mn, mx, mat, mw=None):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        c = (V(mn) + V(mx)) / 2; d = V(mx) - V(mn)
        for v in bm.verts: v.co = V((v.co.x * d.x, v.co.y * d.y, v.co.z * d.z)) + c
        return s.obj(name, bm, mat, mw)
    def cyl(s, name, r, z0, z1, mat, at=(0, 0), mw=None, r2=None, seg=20):
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=z1 - z0)
        for v in bm.verts: v.co += V((at[0], at[1], (z0 + z1) / 2))
        return s.obj(name, bm, mat, mw, smooth=True)

    def arch_wall(s, name, n, z0, zc, r, ztop, thick, mat, mw, bay=BAY):
        """아치 n칸 벽: 칸마다 아치 구멍(기둥 꼭대기 zc 에서 반원 r)을 뚫은 판, x 는 0~n*bay, y 두께"""
        bm = bmesh.new(); seg = 14
        for i in range(n):
            x0 = i * bay; xc = x0 + bay / 2
            prof = [(xc - r, z0)] + [(xc - r * math.cos(math.pi * k / seg), zc + r * math.sin(math.pi * k / seg)) for k in range(seg + 1)] + [(xc + r, z0)]
            top = [(x0, z0)] + [(x0 + bay * k / seg, ztop) for k in range(seg + 1)] + [(x0 + bay, z0)]
            top[1] = (x0, ztop); top[-2] = (x0 + bay, ztop)
            for side in (0.0, thick):
                vs_p = [bm.verts.new((p[0], side, p[1])) for p in prof]; vs_t = [bm.verts.new((p[0], side, p[1])) for p in top]
                for k in range(len(prof) - 1):
                    f = [vs_p[k], vs_p[k + 1], vs_t[k + 1], vs_t[k]]
                    try: bm.faces.new(f if side else f[::-1])
                    except ValueError: pass
            for k in range(len(prof) - 1):      # 아치 안쪽 면
                a, b_ = prof[k], prof[k + 1]
                bm.faces.new([bm.verts.new((a[0], 0, a[1])), bm.verts.new((a[0], thick, a[1])), bm.verts.new((b_[0], thick, b_[1])), bm.verts.new((b_[0], 0, b_[1]))])
        tv = [bm.verts.new(p) for p in ((0, 0, ztop), (n * bay, 0, ztop), (n * bay, thick, ztop), (0, thick, ztop))]; bm.faces.new(tv)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return s.obj(name, bm, mat, mw)

    def wing(s, name, n, mw, door_every=1):
        """2층 아치 회랑 한 면 (x 0~n*BAY 가 안뜰 쪽 앞면, +y 가 건물 안쪽). mw 로 자리에 놓음"""
        L = n * BAY; zf = FLOOR
        s.arch_wall(name + "_1층아치", n, zf + COLH, zf + COLH, ARCH_R, F2 - 0.25, 0.45, s.m_wall, mw)
        s.box(name + "_띠", (-0.05, -0.08, F2 - 0.25), (L + 0.05, 0.53, F2), s.m_white, mw)
        s.neon(name + "_네온띠", (0, -0.10, F2 - 0.25), (L, -0.10, F2 - 0.25), mw); s.neon(name + "_네온띠위", (0, -0.10, F2 + 0.02), (L, -0.10, F2 + 0.02), mw, 0.02)
        for i in range(n + 1):                                         # 돌기둥: 받침·몸통·머리
            x = i * BAY; w = BAY / 2 - ARCH_R
            s.box(name + f"_기둥받침{i}", (x - w - 0.06, -0.10, zf), (x + w + 0.06, 0.55, zf + 0.35), s.m_stone, mw)
            s.cyl(name + f"_기둥{i}", w * 0.92, zf + 0.35, zf + COLH - 0.22, s.m_stone, (x, 0.225), mw, r2=w * 0.8)
            if s.style == "우주": s.spiral_vine(name + f"_기둥덩굴{i}", mw @ M.Translation((x, 0.225, zf + 0.35)), w * 0.95, COLH - 0.6)
            s.box(name + f"_기둥머리{i}", (x - w - 0.05, -0.08, zf + COLH - 0.22), (x + w + 0.05, 0.53, zf + COLH), s.m_stone, mw)
        s.box(name + "_회랑바닥", (0, 0, zf), (L, DEPTH + 0.4, zf + 0.08), s.m_dais, mw)       # 회랑 바닥(한 단 높음)
        s.box(name + "_안벽1", (0, DEPTH, zf), (L, DEPTH + 0.4, F2), s.m_wall2, mw)             # 1층 안벽(붉은 회벽) + 문·불 켜진 창
        s.box(name + "_걸레받이", (0, DEPTH - 0.03, zf), (L, DEPTH, zf + 0.9), s.m_white, mw)
        s.box(name + "_천장1", (0, 0.45, F2 - 0.25), (L, DEPTH, F2 - 0.12), s.m_wood, mw)
        for i in range(int(L / 0.8)): s.box(name + f"_들보{i}", (0.4 + i * 0.8 - 0.06, 0.45, F2 - 0.42), (0.4 + i * 0.8 + 0.06, DEPTH, F2 - 0.25), s.m_wood, mw)
        for i in range(n):
            xc = i * BAY + BAY / 2
            if i % 2 == door_every % 2:
                s.box(name + f"_문틀{i}", (xc - 0.75, DEPTH - 0.08, zf + 0.08), (xc + 0.75, DEPTH, zf + 2.55), s.m_stone, mw)
                s.box(name + f"_문{i}", (xc - 0.62, DEPTH - 0.11, zf + 0.08), (xc + 0.62, DEPTH - 0.05, zf + 2.42), s.m_door, mw)
            else:
                s.box(name + f"_창틀{i}", (xc - 0.6, DEPTH - 0.08, zf + 1.0), (xc + 0.6, DEPTH, zf + 2.4), s.m_wood, mw)
                s.box(name + f"_창{i}", (xc - 0.5, DEPTH - 0.1, zf + 1.1), (xc + 0.5, DEPTH - 0.06, zf + 2.3), s.m_glow, mw)
                for k in range(5): s.box(name + f"_창살{i}_{k}", (xc - 0.5 + k * 0.25 - 0.012, DEPTH - 0.14, zf + 1.1), (xc - 0.5 + k * 0.25 + 0.012, DEPTH - 0.1, zf + 2.3), s.m_iron, mw)
            s.lantern(name + f"_벽등{i}", mw @ V((i * BAY, DEPTH - 0.18, zf + 2.55)), 18.0) if 0 < i < n else None
        # 2층: 나무 기둥·난간·안벽·기와 처마
        s.box(name + "_2층바닥", (0, 0, F2), (L, DEPTH + 0.4, F2 + 0.1), s.m_dais, mw)
        s.box(name + "_안벽2", (0, DEPTH, F2), (L, DEPTH + 0.4, TOP + 0.3), s.m_wall, mw)
        for i in range(2 * n + 1):
            x = i * BAY / 2
            s.box(name + f"_2층기둥{i}", (x - 0.09, 0.12, F2 + 0.1), (x + 0.09, 0.30, TOP - 0.45), s.m_wood, mw)
            s.box(name + f"_2층받침{i}", (x - 0.32, 0.12, TOP - 0.62), (x + 0.32, 0.30, TOP - 0.45), s.m_wood, mw)
            if i < 2 * n and i % 2 == 0:
                xc = x + BAY / 2
                s.box(name + f"_2층문{i}", (xc - 0.55, DEPTH - 0.06, F2 + 0.1), (xc + 0.55, DEPTH, F2 + 2.3), s.m_door, mw)
                s.box(name + f"_2층창불{i}", (xc - 0.35, DEPTH - 0.08, F2 + 1.3), (xc + 0.35, DEPTH - 0.05, F2 + 2.1), s.m_glow, mw)
        s.box(name + "_도리", (0, 0.08, TOP - 0.45), (L, 0.34, TOP - 0.25), s.m_wood, mw)
        s.neon(name + "_네온처마", (0, 0.06, TOP - 0.47), (L, 0.06, TOP - 0.47), mw); s.neon(name + "_네온난간", (0, 0.09, F2 + 1.10), (L, 0.09, F2 + 1.10), mw, 0.02)
        s.box(name + "_난간위", (0, 0.10, F2 + 1.02), (L, 0.24, F2 + 1.09), s.m_wood, mw); s.box(name + "_난간아래", (0, 0.13, F2 + 0.18), (L, 0.21, F2 + 0.23), s.m_wood, mw)
        bm = bmesh.new()                                                 # 난간살(한 덩어리)
        for i in range(int(L / 0.14)):
            x = 0.07 + i * 0.14
            r_ = bmesh.ops.create_cube(bm, size=1.0)
            for v in r_["verts"]: v.co = V((v.co.x * 0.03 + x, v.co.y * 0.03 + 0.17, v.co.z * 0.8 + F2 + 0.62))
        s.obj(name + "_난간살", bm, s.m_wood, mw)
        bm = bmesh.new(); nseg = int(L / 0.24)                           # 기와 처마: 안뜰 쪽으로 기운 물결 지붕
        for i in range(nseg + 1):
            x = L * i / nseg; up = 0.05 * (1 if i % 2 else -1)
            bm.verts.new((x, -0.75, TOP - 0.42 + up)); bm.verts.new((x, DEPTH + 0.5, TOP + 0.75 + up))
        bm.verts.ensure_lookup_table()
        for i in range(nseg): bm.faces.new([bm.verts[2 * i], bm.verts[2 * i + 2], bm.verts[2 * i + 3], bm.verts[2 * i + 1]])
        o = s.obj(name + "_기와", bm, s.m_roof, mw); sd = o.modifiers.new("두께", "SOLIDIFY"); sd.thickness = 0.07

    def neon(s, name, p0, p1, mw=None, w=0.03):
        """네온 선(가는 빛 막대) — 우주 분위기에서만"""
        if s.style != "우주": return
        p0, p1 = V(p0), V(p1); mn = V((min(p0.x, p1.x), min(p0.y, p1.y), min(p0.z, p1.z))) - V((w, w, w)) / 2; mx = V((max(p0.x, p1.x), max(p0.y, p1.y), max(p0.z, p1.z))) + V((w, w, w)) / 2
        s.box(name, mn, mx, s.m_neon, mw)
    def lantern(s, name, p, watt):
        """벽 등: 검은 쇠 틀 + 빛나는 속 + 따뜻한 점 빛"""
        mw = M.Translation(p)
        s.box(name + "_틀", (-0.09, -0.09, -0.02), (0.09, 0.09, 0.0), s.m_iron, mw); s.box(name + "_갓", (-0.11, -0.11, 0.30), (0.11, 0.11, 0.33), s.m_iron, mw)
        s.box(name + "_불", (-0.07, -0.07, 0.0), (0.07, 0.07, 0.30), s.m_lamp, mw)
        s.light(name + "_빛", "POINT", p + V((0, 0, 0.15)), watt, (1.0, 0.6, 0.28), soft=0.08)
    def light(s, name, kind, loc, power, col, aim=None, deg=40.0, soft=0.05, blend=0.3):
        d = bpy.data.lights.new(name, kind); d.energy = power; d.color = col; d.shadow_soft_size = soft
        if kind == "SPOT": d.spot_size = math.radians(deg); d.spot_blend = blend
        L = bpy.data.objects.new(name, d); s.sc.collection.objects.link(L); L.parent = s.root; L.location = loc
        if aim is not None: L.rotation_euler = (V(aim) - V(loc)).to_track_quat("-Z", "Y").to_euler()
        s.lights.append(L); return L

    def table(s, name, at, chairs=3, rot=0.0, cloth=None):
        """카페 식탁(사용자 2026-12-06 '식탁들도 주변에 배치'): 둥근 나무 상판 + 검은 쇠 다리 + 촛불 유리병(작은 빛) + 둘레 나무 의자. cloth = 식탁보 색"""
        x, y = at; zf = FLOOR; mw = M.Translation((x, y, zf))
        if s.style == "우주": cloth = None
        top = getattr(s, "m_glass", None) if s.style == "우주" else s.m_wood if cloth is None else (bpy.data.materials.get("안뜰_식탁보%d" % int(sum(cloth) * 100)) or _mat("안뜰_식탁보%d" % int(sum(cloth) * 100), cloth, 0.9, 0.15, 60.0, vary=0.15))
        s.cyl(name + "_상판", 0.45, 0.72, 0.76, top, mw=mw, seg=28)
        if cloth is not None: s.cyl(name + "_식탁보자락", 0.47, 0.52, 0.745, top, mw=mw, seg=28, r2=0.455)
        s.cyl(name + "_다리", 0.035, 0.06, 0.72, s.m_iron, mw=mw, seg=10); s.cyl(name + "_받침", 0.26, 0.0, 0.06, s.m_iron, mw=mw, seg=20, r2=0.2)
        if s.style == "우주":   # 식탁 위 작은 빛나는 결정(프롬프트 'tiny glowing tabletop crystals')
            for k in range(3):
                h = (0.16, 0.11, 0.08)[k]; bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.022, radius2=0.0, depth=h)
                for v in bm.verts: v.co.z += h / 2
                s.obj(name + f"_결정{k}", bm, s.m_tipglow, M.Translation((x + (k - 1) * 0.04, y + (0.02 if k == 1 else -0.015), zf + 0.76)) @ M.Rotation((k - 1) * 0.35, 4, "Y"))
            s.light(name + "_결정빛", "POINT", V((x, y, zf + 0.86)), 4.0, (0.2, 0.75, 1.0), soft=0.03)
        else:
            s.cyl(name + "_촛불병", 0.04, 0.76, 0.86, s.m_cafe, mw=mw, seg=12)
            s.light(name + "_촛불", "POINT", V((x, y, zf + 0.84)), 3.0, (1.0, 0.5, 0.15), soft=0.03)
        for k in range(chairs):
            a = rot + 2 * math.pi * k / chairs + s.rnd.uniform(-0.15, 0.15); d = 0.68 + s.rnd.uniform(-0.03, 0.05)
            cm = M.Translation((x + math.cos(a) * d, y + math.sin(a) * d, zf)) @ M.Rotation(a - math.pi / 2 + s.rnd.uniform(-0.2, 0.2), 4, "Z")
            s.chair(name + f"_의자{k}", cm)
    def chair(s, name, mw):
        """나무 의자: 앉는 판(높이 0.45) + 다리 4 + 등받이(뒤 = +y 쪽, 탁자 반대편)"""
        s.box(name + "_판", (-0.21, -0.20, 0.42), (0.21, 0.20, 0.46), s.m_wood, mw)
        for dx in (-0.18, 0.18):
            for dy in (-0.17, 0.17): s.box(name + "_다리", (dx - 0.02, dy - 0.02, 0.0), (dx + 0.02, dy + 0.02, 0.42), s.m_wood, mw)
            s.box(name + "_등기둥", (dx - 0.02, 0.15, 0.46), (dx + 0.02, 0.19, 0.95), s.m_wood, mw)
        for z in (0.62, 0.78, 0.92): s.box(name + "_등살", (-0.18, 0.155, z - 0.03), (0.18, 0.185, z + 0.03), s.m_wood, mw)
    def sky_vault(s, y0, y1, half, zs, rise, glow, night=True):
        """하늘을 그린 둥근 아치 천장(사용자 2026-12-06 '천정은 하늘을 대신할 수 있게 둥근 아치로, 하늘을 묘사'):
           안뜰과 회랑 지붕 전체를 덮는 원통형 둥근 천장(가로 ±half, 지붕 끝 zs 에서 rise 만큼 솟음, y0~y1) +
           칸마다 돌 아치 갈빗대. 안쪽 면 = 저녁 하늘 그림(가장자리 살구·분홍빛 → 꼭대기 푸른빛, 길게 흐르는 구름) — 스스로 은은히 빛나 안뜰을 밝힘"""
        R = (half * half + rise * rise) / (2 * rise); zc = zs + rise - R; amax = math.asin(half / R); nu = 64; nv = max(2, int((y1 - y0) / 0.5))
        def P(t, y, off=0.0):
            a = -amax + 2 * amax * t; return V((math.sin(a) * (R - off), y, zc + math.cos(a) * (R - off)))
        bm = bmesh.new(); vs = [[bm.verts.new(P(i / nu, y0 + (y1 - y0) * j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
        for i in range(nu):
            for j in range(nv): bm.faces.new([vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]])
        m = bpy.data.materials.new("안뜰_하늘천장"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sp.inputs[0])
        ab = nt.nodes.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; nt.links.new(sp.outputs["X"], ab.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = half; mr.inputs[2].default_value = 0.0; nt.links.new(ab.outputs[0], mr.inputs[0])
        sky = nt.nodes.new("ShaderNodeValToRGB"); el = sky.color_ramp.elements
        el[0].position = 0.0; el[0].color = (1.0, 0.55, 0.32, 1); el[1].position = 1.0; el[1].color = (0.22, 0.42, 0.85, 1)
        e = el.new(0.22); e.color = (0.95, 0.48, 0.55, 1); e = el.new(0.45); e.color = (0.62, 0.50, 0.80, 1); e = el.new(0.72); e.color = (0.36, 0.52, 0.90, 1)
        nt.links.new(mr.outputs[0], sky.inputs[0])
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.16, 0.05, 0.16); nt.links.new(tc.outputs["Object"], mp.inputs[0])   # 구름: y 쪽으로 길게
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Detail"].default_value = 9; n.inputs["Roughness"].default_value = 0.62; nt.links.new(mp.outputs[0], n.inputs["Vector"])
        cl = nt.nodes.new("ShaderNodeValToRGB"); cl.color_ramp.elements[0].position = 0.5; cl.color_ramp.elements[0].color = (0, 0, 0, 1); cl.color_ramp.elements[1].position = 0.72; cl.color_ramp.elements[1].color = (1, 1, 1, 1)
        nt.links.new(n.outputs["Fac"], cl.inputs[0])
        cc = nt.nodes.new("ShaderNodeValToRGB"); cc.color_ramp.elements[0].color = (1.0, 0.72, 0.62, 1); cc.color_ramp.elements[1].color = (1.0, 0.97, 0.95, 1); nt.links.new(mr.outputs[0], cc.inputs[0])   # 구름 색: 가장자리 노을빛 → 꼭대기 흰빛
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; nt.links.new(cl.outputs[0], mx.inputs[0]); nt.links.new(sky.outputs[0], mx.inputs[6]); nt.links.new(cc.outputs[0], mx.inputs[7])
        out = mx.outputs[2]
        if night:     # 밤하늘 천장(사용자 2026-12-06 '하늘에는 달과 별이 있는 검은색으로'): 거의 검은 남색(가장자리만 아주 옅은 푸른빛) + 크고 작은 별
            while len(el) > 2: el.remove(el[1])
            el[0].color = (0.006, 0.008, 0.02, 1); el[1].color = (0.0005, 0.0006, 0.0012, 1)
            stars = []
            for sc_, sz, br in ((1.6, 0.05, 4.0), (4.5, 0.07, 1.6)):      # 별 두 겹: 드문 밝은 별 + 촘촘한 작은 별
                vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = sc_; nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
                st = nt.nodes.new("ShaderNodeMapRange"); st.inputs[1].default_value = sz; st.inputs[2].default_value = 0.0; nt.links.new(vo.outputs["Distance"], st.inputs[0])
                pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 3.0; nt.links.new(st.outputs[0], pw.inputs[0])
                rb = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(vo.outputs["Color"], rb.inputs[0])      # 별마다 밝기 다르게
                ml = nt.nodes.new("ShaderNodeMath"); ml.operation = "MULTIPLY"; nt.links.new(pw.outputs[0], ml.inputs[0]); nt.links.new(rb.outputs[0], ml.inputs[1])
                ml2 = nt.nodes.new("ShaderNodeMath"); ml2.operation = "MULTIPLY"; ml2.inputs[1].default_value = br; nt.links.new(ml.outputs[0], ml2.inputs[0]); stars.append(ml2.outputs[0])
            sm = nt.nodes.new("ShaderNodeMath"); sm.operation = "ADD"; sm.use_clamp = True; nt.links.new(stars[0], sm.inputs[0]); nt.links.new(stars[1], sm.inputs[1])
            col = nt.nodes.new("ShaderNodeMix"); col.data_type = "RGBA"; nt.links.new(sm.outputs[0], col.inputs[0]); nt.links.new(sky.outputs[0], col.inputs[6]); col.inputs[7].default_value = (0.95, 0.95, 1.0, 1)
            ec = nt.nodes.new("ShaderNodeMix"); ec.data_type = "RGBA"; nt.links.new(sm.outputs[0], ec.inputs[0]); nt.links.new(sky.outputs[0], ec.inputs[6]); ec.inputs[7].default_value = (6.0, 6.2, 7.0, 1)
            nt.links.new(col.outputs[2], b.inputs["Base Color"]); nt.links.new(ec.outputs[2], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = glow; b.inputs["Roughness"].default_value = 0.95
        else:
            nt.links.new(out, b.inputs["Base Color"]); nt.links.new(out, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = glow; b.inputs["Roughness"].default_value = 0.9
        s.obj("하늘천장", bm, m, smooth=True)
        if night:
            t_, ym = float(s._opt("--달자리", "0.30")), y0 + (y1 - y0) * 0.55; c = P(t_, ym, 0.08); nrm = (V((0, ym, zc)) - P(t_, ym)).normalized()   # 천장 면에서 안쪽(아래)으로 향함
            q = nrm.to_track_quat("Z", "Y"); mw = M.Translation(c) @ q.to_matrix().to_4x4()
            mm = bpy.data.materials.new("안뜰_달"); mm.use_nodes = True; nt2 = mm.node_tree; b2 = nt2.nodes["Principled BSDF"]
            tc2 = nt2.nodes.new("ShaderNodeTexCoord"); n2 = nt2.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 2.2; n2.inputs["Detail"].default_value = 6; nt2.links.new(tc2.outputs["Object"], n2.inputs["Vector"])
            r2 = nt2.nodes.new("ShaderNodeValToRGB"); r2.color_ramp.elements[0].position = 0.4; r2.color_ramp.elements[0].color = (0.62, 0.62, 0.58, 1); r2.color_ramp.elements[1].position = 0.65; r2.color_ramp.elements[1].color = (1.0, 0.97, 0.86, 1)
            nt2.links.new(n2.outputs["Fac"], r2.inputs[0]); nt2.links.new(r2.outputs[0], b2.inputs["Base Color"]); nt2.links.new(r2.outputs[0], b2.inputs["Emission Color"]); b2.inputs["Emission Strength"].default_value = 6.0
            bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=48, radius=0.95); s.obj("달", bm, mm, mw)
            hm = bpy.data.materials.new("안뜰_달무리"); hm.use_nodes = True; nt3 = hm.node_tree; b3 = nt3.nodes["Principled BSDF"]; 
            tc3 = nt3.nodes.new("ShaderNodeTexCoord"); gr = nt3.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"; nt3.links.new(tc3.outputs["Object"], gr.inputs[0])
            mp3 = nt3.nodes.new("ShaderNodeMapping"); mp3.inputs["Scale"].default_value = (1 / 2.6, 1 / 2.6, 1); nt3.links.new(tc3.outputs["Object"], mp3.inputs[0]); nt3.links.new(mp3.outputs[0], gr.inputs[0])
            pw3 = nt3.nodes.new("ShaderNodeMath"); pw3.operation = "POWER"; pw3.inputs[1].default_value = 3.0; nt3.links.new(gr.outputs["Fac"], pw3.inputs[0])
            tr = nt3.nodes.new("ShaderNodeBsdfTransparent"); ems = nt3.nodes.new("ShaderNodeEmission"); ems.inputs[0].default_value = (0.75, 0.82, 1.0, 1); ems.inputs[1].default_value = 1.2
            mxs = nt3.nodes.new("ShaderNodeMixShader"); nt3.links.new(pw3.outputs[0], mxs.inputs[0]); nt3.links.new(tr.outputs[0], mxs.inputs[1]); nt3.links.new(ems.outputs[0], mxs.inputs[2])
            nt3.links.new(mxs.outputs[0], nt3.nodes["Material Output"].inputs["Surface"])
            bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=48, radius=2.6); s.obj("달무리", bm, hm, mw @ M.Translation((0, 0, -0.02)))
        # 돌 아치 갈빗대(지지대)는 없음(사용자 2026-12-06 '지지대는 삭제')
        for sx in (-1, 1): s.box("천장받침띠", (min(sx * half, sx * (half - 0.4)), y0, zs - 0.35), (max(sx * half, sx * (half - 0.4)), y1, zs + 0.05), s.m_white)
        # 뒤쪽 끝막이(반달 벽)도 하늘 그림으로
        bm = bmesh.new(); bm.faces.new([bm.verts.new(P(i / nu, y1)) for i in range(nu + 1)])   # 둥근 테두리 + 아래 곧은 선으로 닫힌 반달
        s.obj("하늘천장_뒤막이", bm, m)
    def sky_dome(s, cx, cy, zs, R):
        """대형 반구 천장(사용자 2026-12-06 '천정은 검은색 대형 반구가 덮고 있는 형상으로' → '이 우주 그림을 하늘돔에 넣는 게 나을 것 같아' · '기존 그림은 삭제'):
           안뜰과 회랑 지붕 전체를 덮는 반구(지붕 끝 zs 에서 반지름 R) 안쪽에 우주 그림 한 장(성운·행성·별똥별)을 입힘"""
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=R)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.01], context="VERTS")
        pic = s._opt("--하늘그림", os.path.join(os.path.dirname(os.path.abspath(__file__)), "안뜰밤", "우주하늘.png"))
        if pic and pic != "0" and os.path.exists(pic):   # 우주 그림을 반구 안쪽에(사용자 2026-12-06 '이것을 하늘돔에 넣는 게 나을 것 같아')
            img_ = bpy.data.images.load(pic); iw_, ih_ = img_.size
            fish = s._opt("--하늘모양", "어안" if abs(iw_ - ih_) <= 2 else "펼침") == "어안"
            uv = bm.loops.layers.uv.new("UVMap"); v_lo = float(s._opt("--그림아래", "0.34"))   # 그림 아래 34%(땅·풀·바위)는 지붕선 아래로
            # 어안(동그란) 그림 (사용자 2026-12-06 '모델 뒤에 땅 두고'): 그림 동그라미 = 돔 아래 테두리, 하늘 가운데 = 돔 꼭대기, 그림 아래(땅) = 모델 뒤(+Y)
            #   --어안중심 0.5,0.596 (돔 꼭대기에 올 그림 자리, UV) --어안반지름 0.47 (동그라미 반지름, 테두리 무지개 띠는 잘라냄)
            fc_ = [float(x) for x in s._opt("--어안중심", "0.5,0.596").split(",")]; fr_ = float(s._opt("--어안반지름", "0.47"))
            for f in bm.faces:
                us = []
                for lp in f.loops:
                    d = lp.vert.co.normalized(); az = math.degrees(math.atan2(d.x, d.y)); el = math.degrees(math.asin(max(-1.0, min(1.0, d.z))))
                    if fish:
                        dx, dy = math.sin(math.radians(az)), -math.cos(math.radians(az))   # +Y(모델 뒤) → 그림 아래, +X → 그림 오른쪽
                        ox, oy = fc_[0] - 0.5, fc_[1] - 0.5; bq = ox * dx + oy * dy
                        tmax = -bq + math.sqrt(max(0.0, bq * bq - (ox * ox + oy * oy - fr_ * fr_)))   # 그 방향으로 동그라미 테두리까지 거리
                        hz_ = s._opt("--어안지평", "")   # 지평선 낮추기 '0.69,6' = 그림 속 지평선(동그라미 반지름 대비 0.69)을 돔 높이 6° 에 — 3D 꽃밭과 이어지게
                        if hz_:
                            rh_, eh_ = (float(x) for x in hz_.split(",")); e_ = max(0.0, el)
                            t_ = tmax * (rh_ * (90 - e_) / (90 - eh_) if e_ >= eh_ else rh_ + (1 - rh_) * (eh_ - e_) / eh_)
                        else: t_ = tmax * (1 - max(0.0, el) / 90)
                        us.append((fc_[0] + dx * t_, fc_[1] + dy * t_)); continue
                    if abs(az) > 90: az = math.copysign(180 - abs(az), az)     # 앞 반쪽은 거울
                    us.append(((az + 90) / 180, v_lo + (1 - v_lo) * el / 90))
                for lp, u_ in zip(f.loops, us): lp[uv].uv = u_
            m = bpy.data.materials.new("안뜰_우주반구"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
            tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img_; tx.extension = "EXTEND"; tx.interpolation = "Cubic"
            dk = nt.nodes.new("ShaderNodeMix"); dk.data_type = "RGBA"; dk.blend_type = "MULTIPLY"; dk.inputs[0].default_value = 1.0; dk.inputs[7].default_value = (0.05, 0.05, 0.05, 1)
            nt.links.new(tx.outputs["Color"], dk.inputs[6]); nt.links.new(dk.outputs[2], b.inputs["Base Color"])      # 바탕은 어둡게(숨은 달빛에 바래지 않게), 그림은 스스로 빛남
            col = tx.outputs["Color"]
            if fish:   # 어안 그림은 꼭대기에 소용돌이가 없음 → 꼭대기 바꾸기 없이 그대로
                nt.links.new(col, dk.inputs[6]); nt.links.new(col, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = float(s._opt("--그림빛", "1.0")); b.inputs["Roughness"].default_value = 1.0; b.inputs["Specular IOR Level"].default_value = 0.0
                return s.obj("우주반구", bm, m, M.Translation((cx, cy, zs)), smooth=True)
            # 꼭대기: 그림 윗줄이 한 점으로 모여 소용돌이처럼 보임 → 위 65°~82° 사이에서 그림 윗부분의 짙은 보랏빛 밤 + 별로 부드럽게 바꿈
            tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sp.inputs[0])
            fz = nt.nodes.new("ShaderNodeMapRange"); fz.inputs[1].default_value = R * math.sin(math.radians(65)); fz.inputs[2].default_value = R * math.sin(math.radians(82)); nt.links.new(sp.outputs["Z"], fz.inputs[0])
            sm_ = nt.nodes.new("ShaderNodeMath"); sm_.operation = "POWER"; sm_.inputs[1].default_value = 1.5; nt.links.new(fz.outputs[0], sm_.inputs[0])
            vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 1.4; nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
            st = nt.nodes.new("ShaderNodeMapRange"); st.inputs[1].default_value = 0.06; st.inputs[2].default_value = 0.0; nt.links.new(vo.outputs["Distance"], st.inputs[0])
            pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 3.0; nt.links.new(st.outputs[0], pw.inputs[0])
            top = nt.nodes.new("ShaderNodeMix"); top.data_type = "RGBA"; nt.links.new(pw.outputs[0], top.inputs[0]); top.inputs[6].default_value = (0.0134, 0.0068, 0.0333, 1); top.inputs[7].default_value = (0.9, 0.9, 1.0, 1)
            fade = nt.nodes.new("ShaderNodeMix"); fade.data_type = "RGBA"; nt.links.new(sm_.outputs[0], fade.inputs[0]); nt.links.new(col, fade.inputs[6]); nt.links.new(top.outputs[2], fade.inputs[7]); col = fade.outputs[2]
            nt.links.new(col, dk.inputs[6])
            nt.links.new(col, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = float(s._opt("--그림빛", "1.0")); b.inputs["Roughness"].default_value = 1.0; b.inputs["Specular IOR Level"].default_value = 0.0
            return s.obj("우주반구", bm, m, M.Translation((cx, cy, zs)), smooth=True)
        m = bpy.data.materials.new("안뜰_검은반구"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]   # 그림이 없으면 검은 반구만 (예전에 그린 해·달·행성·블랙홀은 사용자 2026-12-06 '기존 그림은 삭제'로 지움)
        b.inputs["Base Color"].default_value = (0.0006, 0.0007, 0.0014, 1); b.inputs["Roughness"].default_value = 1.0; b.inputs["Specular IOR Level"].default_value = 0.0
        return s.obj("검은반구", bm, m, M.Translation((cx, cy, zs)), smooth=True)
    def crystal(s, at):
        """빛나는 수정 무더기(우주 분위기에서 분수 대신): 끝이 뾰족한 육각 기둥 여러 개 + 받침 + 푸른 빛"""
        rn = s.rnd; x, y = at; zf = FLOOR
        m = bpy.data.materials.new("우주_수정"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (0.25, 0.65, 1.0, 1); b.inputs["Transmission Weight"].default_value = 0.9; b.inputs["Roughness"].default_value = 0.06; b.inputs["IOR"].default_value = 1.55
        b.inputs["Emission Color"].default_value = (0.35, 0.8, 1.0, 1); b.inputs["Emission Strength"].default_value = 0.45
        s.cyl("수정_받침", 1.3, 0.0, 0.35, s.m_stone, (x, y), seg=8, r2=1.1)
        for k in range(9):
            h = rn.uniform(0.8, 2.6) if k else 3.1; r = h * rn.uniform(0.1, 0.14); tilt = 0 if k == 0 else rn.uniform(0.15, 0.55); az = rn.uniform(0, 6.283)
            bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r, radius2=r, depth=h * 0.78)
            for v in bm.verts: v.co.z += h * 0.39
            g = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r, radius2=0.0, depth=h * 0.22)
            for v in g["verts"]: v.co.z += h * 0.78 + h * 0.11
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
            off = 0 if k == 0 else rn.uniform(0.25, 0.75)
            mw = M.Translation((x + math.cos(az) * off, y + math.sin(az) * off, zf + 0.3)) @ M.Rotation(az, 4, "Z") @ M.Rotation(tilt, 4, "Y")
            s.obj(f"수정{k}", bm, m, mw)
        s.light("수정_빛", "POINT", V((x, y, zf + 1.6)), 45.0, (0.3, 0.75, 1.0), soft=0.6)
        bm = bmesh.new()      # 떠다니는 빛 알갱이(프롬프트 'floating magical particle effects')
        for _ in range(90):
            a_ = rn.uniform(0, 6.283); d = rn.uniform(0.9, 2.8); r_ = rn.uniform(0.008, 0.022)   # 공마다 matrix 로 바로 그 자리에 (예전엔 verts 를 옮겨 공이 세로로 늘어나 빛줄기처럼 보였음)
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r_, matrix=M.Translation((x + math.cos(a_) * d, y + math.sin(a_) * d * 0.7, zf + rn.uniform(0.4, 3.6))))
        s.obj("수정_빛알갱이", bm, s.m_tipglow, smooth=True)
        for k in range(14):  # 둘레 외계 풀: 가는 잎 끝이 빛남
            a_ = rn.uniform(0, 6.283); d = rn.uniform(1.25, 1.9); cx_, cy_ = x + math.cos(a_) * d, y + math.sin(a_) * d * 0.8
            for j in range(5):
                h = rn.uniform(0.35, 0.8); t_ = rn.uniform(0.2, 0.5); az = rn.uniform(0, 6.283); bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.025, radius2=0.0, depth=h)
                for v in bm.verts: v.co.z += h / 2
                mw = M.Translation((cx_, cy_, zf)) @ M.Rotation(az, 4, "Z") @ M.Rotation(t_, 4, "X")
                s.obj(f"외계풀{k}_{j}", bm, s.m_leaf if j % 2 else s.m_tipglow, mw)
    def fountain(s, at):
        mw = M.Translation((at[0], at[1], FLOOR))
        s.cyl("분수_바깥", 1.55, 0.0, 0.55, s.m_stone, mw=mw, seg=8, r2=1.45); s.cyl("분수_물", 1.28, 0.50, 0.57, s.m_water, mw=mw, seg=32)
        s.cyl("분수_기둥", 0.20, 0.5, 1.45, s.m_stone, mw=mw, r2=0.13); s.cyl("분수_그릇", 0.25, 1.40, 1.62, s.m_stone, mw=mw, r2=0.75)
        s.cyl("분수_그릇물", 0.66, 1.60, 1.63, s.m_water, mw=mw, seg=24); s.cyl("분수_윗기둥", 0.09, 1.6, 2.05, s.m_stone, mw=mw, r2=0.06); s.cyl("분수_꼭지", 0.05, 2.05, 2.2, s.m_stone, mw=mw, r2=0.16)
        s.light("분수_물빛", "POINT", V((at[0], at[1], FLOOR + 0.95)), 25.0, (0.2, 0.8, 0.9), soft=0.3)

    def plant(s, name, at, h=1.2, r=0.45, flower=False):
        """화분 + 잎 덩이(작은 잎 조각 여러 장)"""
        mw = M.Translation((at[0], at[1], at[2] if len(at) > 2 else FLOOR))
        s.cyl(name + "_화분", 0.20, 0.0, 0.42, s.m_pot, mw=mw, r2=0.30)
        bm = bmesh.new(); rn = s.rnd
        for _ in range(int(260 * r / 0.45)):
            th = rn.uniform(0, 6.283); el = rn.uniform(-0.2, 1.5); rr = r * rn.uniform(0.35, 1.0)
            c = V((math.cos(th) * math.cos(el) * rr, math.sin(th) * math.cos(el) * rr, 0.45 + h * 0.45 + math.sin(el) * h * 0.5))
            a = V((rn.uniform(-1, 1), rn.uniform(-1, 1), rn.uniform(-0.6, 1))).normalized() * rn.uniform(0.10, 0.2); b_ = a.cross(V((rn.uniform(-1, 1), rn.uniform(-1, 1), 1))).normalized() * 0.05
            bm.faces.new([bm.verts.new(c - a), bm.verts.new(c + b_), bm.verts.new(c + a), bm.verts.new(c - b_)])
        s.obj(name + "_잎", bm, s.m_leaf, mw)
        s.cyl(name + "_줄기", 0.025, 0.4, 0.45 + h * 0.5, s.m_wood, mw=mw, seg=6)
        if flower:
            bm = bmesh.new()
            for _ in range(70):
                th = rn.uniform(0, 6.283); el = rn.uniform(0.0, 1.5); c = V((math.cos(th) * math.cos(el) * r, math.sin(th) * math.cos(el) * r, 0.45 + h * 0.45 + math.sin(el) * h * 0.5))
                g = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rn.uniform(0.03, 0.055))
                for v in g["verts"]: v.co += c
            s.obj(name + "_꽃", bm, s.m_flower, mw, smooth=True)

    def spiral_vine(s, name, mw, r, h, turns=2.2):
        """기둥을 감고 오르는 빛나는 덩굴(프롬프트 'alien vines and bio-glowing flowers climbing the pillars'): 나선 줄기 + 잎 + 보랏빛·청록 꽃"""
        rn = s.rnd; bl = bmesh.new(); bf = bmesh.new(); bf2 = bmesh.new(); bs = bmesh.new(); ph = rn.uniform(0, 6.283); n = 70
        pts = [V((math.cos(ph + 6.283 * turns * t) * (r + 0.02), math.sin(ph + 6.283 * turns * t) * (r + 0.02), h * t)) for t in [k / n for k in range(n + 1)]]
        for k in range(n):
            p, q = pts[k], pts[k + 1]; side = V((0, 0, 0.012)); bs.faces.new([bs.verts.new(p - side), bs.verts.new(q - side), bs.verts.new(q + side), bs.verts.new(p + side)])
        for p in pts:
            for _ in range(3):
                c = p + V((rn.uniform(-0.06, 0.06), rn.uniform(-0.06, 0.06), rn.uniform(-0.05, 0.05))); out = V((c.x, c.y, 0)).normalized() * 0.03; c = c + out
                bm = bf if rn.random() < 0.12 else bf2 if rn.random() < 0.1 else bl
                a_ = V((rn.uniform(-1, 1), rn.uniform(-1, 1), rn.uniform(-1, 1))).normalized() * rn.uniform(0.04, 0.08); b_ = a_.cross(V((0, 0, 1))).normalized() * 0.03
                bm.faces.new([bm.verts.new(c - a_), bm.verts.new(c + b_), bm.verts.new(c + a_), bm.verts.new(c - b_)])
        s.obj(name + "_줄기", bs, s.m_leaf, mw); s.obj(name + "_잎", bl, s.m_leaf, mw); s.obj(name + "_꽃", bf, s.m_flower, mw); s.obj(name + "_꽃2", bf2, getattr(s, "m_flower2", s.m_flower), mw)
    def vine(s, name, mw, w, h):
        """벽을 타고 내려온 꽃 덩굴(부겐빌레아): mw 평면(x 너비 w, z 높이 h) 위에 잎·꽃 조각"""
        rn = s.rnd; bl = bmesh.new(); bf = bmesh.new()
        for _ in range(int(420 * w * h / 6)):
            x = rn.uniform(0, w); z = h * (1 - rn.random() ** 1.6 * (0.55 + 0.45 * math.sin(x * 2.1) ** 2)); y = -rn.uniform(0.02, 0.22)
            bm = bf if rn.random() < 0.45 else bl; c = V((x, y, z))
            a = V((rn.uniform(-1, 1), rn.uniform(-0.4, 0.4), rn.uniform(-1, 1))).normalized() * rn.uniform(0.06, 0.12); b_ = V((rn.uniform(-1, 1), rn.uniform(-0.4, 0.4), rn.uniform(-1, 1))).normalized() * 0.05
            bm.faces.new([bm.verts.new(c - a), bm.verts.new(c + b_), bm.verts.new(c + a), bm.verts.new(c - b_)])
        s.obj(name + "_잎", bl, s.m_leaf, mw); s.obj(name + "_꽃", bf, s.m_flower, mw)

    def string_lights(s, name, a, b, sag, step=0.42, watt=6.0, every=4, flags=False, cafe=False):
        """줄 전구: a→b 로 늘어진 줄 + 빛나는 전구(한 덩어리) + 몇 개마다 진짜 빛. flags = 색종이 깃발"""
        a, b = V(a), V(b); n = max(2, int((b - a).length / step)); bm = bmesh.new(); bw = bmesh.new(); pts = []
        for i in range(n + 1):
            t = i / n; pts.append(a.lerp(b, t) + V((0, 0, -4 * sag * t * (1 - t))))
        for i in range(n):
            p, q = pts[i], pts[i + 1]; d = (q - p); side = d.cross(V((0, 0, 1))).normalized() * 0.006; up = V((0, 0, 0.006))
            bw.faces.new([bw.verts.new(p - side), bw.verts.new(q - side), bw.verts.new(q + side), bw.verts.new(p + side)]); bw.faces.new([bw.verts.new(p - up), bw.verts.new(q - up), bw.verts.new(q + up), bw.verts.new(p + up)])
        s.obj(name + "_줄", bw, s.m_iron)
        if flags:
            cols = [(0.85, 0.05, 0.25), (0.95, 0.55, 0.05), (0.05, 0.55, 0.6), (0.9, 0.8, 0.1), (0.45, 0.1, 0.6), (0.1, 0.5, 0.15)]; bms = [bmesh.new() for _ in cols]
            for i in range(n):
                p, q = pts[i], pts[i + 1]; g = 0.04 * (q - p); k = i % len(cols); sw = (q - p).cross(V((0, 0, 1))).normalized() * s.rnd.uniform(-0.05, 0.05)
                bms[k].faces.new([bms[k].verts.new(p + g), bms[k].verts.new(q - g), bms[k].verts.new(q - g + V((0, 0, -0.30)) + sw), bms[k].verts.new(p + g + V((0, 0, -0.30)) + sw)])
            for k, c in enumerate(cols):
                key = "안뜰_깃발%d" % k; m = bpy.data.materials.get(key) or _mat(key, c, 0.8, emit=c, es=0.15)
                s.obj(name + f"_깃발{k}", bms[k], m)
            return
        if cafe:      # 카페 전구(사용자 2026-12-06 '깃발 대신 카페용 전구'): 검은 소켓에 매달린 큰 둥근 유리 전구, 호박빛
            bs = bmesh.new()
            for i in range(1, n):
                p = pts[i]
                g = bmesh.ops.create_cone(bs, cap_ends=True, segments=10, radius1=0.022, radius2=0.018, depth=0.07)
                for v in g["verts"]: v.co += p + V((0, 0, -0.04))
                g = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=0.055)
                for v in g["verts"]: v.co = V((v.co.x, v.co.y, v.co.z * 1.25)) + p + V((0, 0, -0.135))
                if i % every == 0: s.light(name + f"_빛{i}", "POINT", p + V((0, 0, -0.14)), watt, (1.0, 0.55, 0.22), soft=0.05)
            s.obj(name + "_소켓", bs, s.m_iron, smooth=True); s.obj(name + "_전구", bm, s.m_cafe, smooth=True); return
        for i in range(1, n):
            g = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.035)
            for v in g["verts"]: v.co += pts[i] + V((0, 0, -0.06))
            if i % every == 0: s.light(name + f"_빛{i}", "POINT", pts[i] + V((0, 0, -0.07)), watt, (1.0, 0.62, 0.30), soft=0.04)
        s.obj(name + "_전구", bm, s.m_bulb, smooth=True)

    def tower(s, name, at, h, aims, power):
        """무대 조명 탑: 검은 쇠 기둥(트러스 모양) + 가로대 + 색 스포트 여러 개 (aims = [(겨눌 곳, 색, 벌림각)])"""
        x, y = at; z0 = FLOOR
        for dx, dy in ((-0.14, -0.14), (0.14, -0.14), (0.14, 0.14), (-0.14, 0.14)): s.cyl(name + "_다리", 0.022, z0, z0 + h, s.m_iron, (x + dx, y + dy), seg=8)
        for k in range(int(h / 0.45) + 1):
            z = z0 + k * 0.45
            s.box(name + "_가로", (x - 0.15, y - 0.15, z - 0.012), (x + 0.15, y - 0.125, z + 0.012), s.m_iron); s.box(name + "_가로", (x - 0.15, y + 0.125, z - 0.012), (x + 0.15, y + 0.15, z + 0.012), s.m_iron)
            s.box(name + "_가로", (x - 0.15, y - 0.15, z - 0.012), (x - 0.125, y + 0.15, z + 0.012), s.m_iron); s.box(name + "_가로", (x + 0.125, y - 0.15, z - 0.012), (x + 0.15, y + 0.15, z + 0.012), s.m_iron)
        s.box(name + "_받침", (x - 0.45, y - 0.45, z0), (x + 0.45, y + 0.45, z0 + 0.05), s.m_iron); s.box(name + "_가로대", (x - 0.9, y - 0.03, z0 + h), (x + 0.9, y + 0.03, z0 + h + 0.06), s.m_iron)
        for i, (aim, col, deg) in enumerate(aims):
            px = x - 0.75 + 1.5 * i / max(1, len(aims) - 1); p = V((px, y, z0 + h - 0.22)); q = (V(aim) - p).to_track_quat("-Z", "Y")
            mw = M.Translation(p) @ q.to_matrix().to_4x4()
            s.cyl(name + f"_등통{i}", 0.11, -0.05, 0.25, s.m_iron, mw=mw, r2=0.08, seg=16)
            key = "안뜰_렌즈_%d_%d_%d" % tuple(int(c * 9) for c in col); m = bpy.data.materials.get(key) or _mat(key, col, 0.2, emit=col, es=60.0)
            s.cyl(name + f"_렌즈{i}", 0.10, -0.06, -0.05, m, mw=mw, seg=16)
            s.light(name + f"_스포트{i}", "SPOT", p + q @ V((0, 0, -0.08)), power, col, aim=aim, deg=deg, soft=0.04, blend=0.25)

def build(sc, opt=None):
    opt = opt or (lambda k, d=None: d)
    haze = float(opt("--안개", "0.012" if opt("--분위기", "안뜰") == "우주" else "0.006" if opt("--시간", "저녁") != "밤" else "0.012")); kS = float(opt("--무대빛", "0.6" if opt("--시간", "저녁") != "밤" else "1.0")); kB = float(opt("--전구빛", "1.0")); flags = opt("--깃발", "0") != "0"
    style = opt("--분위기", "안뜰"); s = Stage(sc, style=style); s._opt = opt; zf = FLOOR
    nb = int(round(2 * HX / BAY)); Lb = nb * BAY; ns = int(round((Y1 - Y0) / BAY)); Ls = ns * BAY
    s.box("안뜰_바닥", (-HX - 6, Y0 - 14, zf - 0.2), (HX + 6, Y1 + 6, zf), s.m_floor)
    s.wing("뒤", nb, M.Translation((-Lb / 2, Y1, 0)))                                                     # 뒤 회랑 (인물 뒤)
    s.wing("왼", ns, M.Translation((-HX, Y1, 0)) @ M.Rotation(math.radians(90), 4, "Z") @ M.Translation((-Ls, 0, 0)), door_every=0)   # 왼쪽(x-) 회랑
    s.wing("오른", ns, M.Translation((HX, Y1, 0)) @ M.Rotation(math.radians(-90), 4, "Z"), door_every=0)                               # 오른쪽(x+) 회랑
    for sx in (-1, 1):                                                                                    # 뒤 모서리를 메우는 벽·지붕
        s.box("모서리벽", (sx * HX, Y1, zf), (sx * (HX + DEPTH + 0.4), Y1 + DEPTH + 0.4, TOP + 0.3), s.m_wall)
        s.box("모서리지붕", (sx * (HX - 0.7), Y1 - 0.7, TOP + 0.25), (sx * (HX + DEPTH + 0.6), Y1 + DEPTH + 0.6, TOP + 0.4), s.m_roof)
    # 돌 단상(공연 자리): 위 = 높이 0, 앞·옆 계단 한 단
    s.box("단상", (-2.6, -1.5, zf), (2.6, 1.7, -0.002), s.m_dais); s.box("단상_테", (-2.68, -1.58, -0.07), (2.68, 1.78, -0.004), s.m_stone); s.box("단상_계단", (-3.0, -1.9, zf), (3.0, 2.0, zf + 0.15), s.m_stone)
    if style == "우주":
        s.crystal((0.0, 3.6))
        # 단상 윗면에 우주 그림 + 둘레 네온 두 줄
        pic = opt("--하늘그림", os.path.join(os.path.dirname(os.path.abspath(__file__)), "안뜰밤", "우주하늘.png"))
        if pic and pic != "0" and os.path.exists(pic):
            md = bpy.data.materials.new("우주_단상그림"); md.use_nodes = True; nt = md.node_tree; b = nt.nodes["Principled BSDF"]
            tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.get(os.path.basename(pic)) or bpy.data.images.load(pic)
            nt.links.new(tx.outputs["Color"], b.inputs["Base Color"]); nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 0.35; b.inputs["Roughness"].default_value = 0.08; b.inputs["Coat Weight"].default_value = 1.0
            bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); vs = [bm.verts.new(p) for p in ((-2.6, -1.5, 0.0), (2.6, -1.5, 0.0), (2.6, 1.7, 0.0), (-2.6, 1.7, 0.0))]; f = bm.faces.new(vs)
            for lp, u_ in zip(f.loops, ((0.1, 0.35), (0.9, 0.35), (0.9, 0.85), (0.1, 0.85))): lp[uv].uv = u_
            s.obj("단상그림", bm, md)
        for k, (x0, y0, x1, y1, z) in enumerate([(-2.68, -1.58, 2.68, 1.78, 0.0), (-3.0, -1.9, 3.0, 2.0, zf + 0.15)]):
            s.neon(f"단상네온{k}a", (x0, y0, z), (x1, y0, z)); s.neon(f"단상네온{k}b", (x0, y1, z), (x1, y1, z)); s.neon(f"단상네온{k}c", (x0, y0, z), (x0, y1, z)); s.neon(f"단상네온{k}d", (x1, y0, z), (x1, y1, z))
    else:
        s.fountain((0.0, 3.6))
    if opt("--식탁", "1") != "0":   # 식탁 배치 — 카메라 길(단상 앞 |x| < 2.8)은 비움
        CL = [None, (0.55, 0.12, 0.10), (0.85, 0.78, 0.62), (0.15, 0.30, 0.38)]
        for i, (x, y, n_) in enumerate([(-5.4, -5.6, 3), (-4.2, -3.0, 2), (-5.4, -0.4, 3), (-5.8, 2.0, 2), (5.4, -5.2, 3), (4.3, -2.6, 2), (5.4, -0.1, 3), (5.8, 2.1, 2),
                                         (-3.6, -6.4, 2), (3.7, -6.5, 2), (-4.0, 4.3, 2), (4.0, 4.3, 2)]):
            s.table(f"식탁{i}", (x, y), n_, rot=s.rnd.uniform(0, 6.28), cloth=CL[i % 4])
    # 화분·덩굴
    for i, (x, y, h, r, fl) in enumerate([(-3.4, 1.9, 1.5, 0.55, False), (3.4, 1.9, 1.5, 0.55, False), (-HX + 0.9, -1.0, 1.1, 0.42, True), (HX - 0.9, -1.0, 1.1, 0.42, True),
                                          (-HX + 0.9, -4.2, 1.3, 0.5, False), (HX - 0.9, -4.2, 1.3, 0.5, False), (-2.2, Y1 - 0.5, 0.9, 0.4, True), (2.2, Y1 - 0.5, 0.9, 0.4, True),
                                          (-5.4, Y1 - 0.5, 1.2, 0.45, False), (5.4, Y1 - 0.5, 1.2, 0.45, False), (-1.9, 3.3, 0.7, 0.33, True), (1.9, 3.3, 0.7, 0.33, True)]):
        s.plant(f"화분{i}", (x, y), h, r, fl)
    for i in range(nb + 1): s.plant(f"난간화분{i}", (-Lb / 2 + i * BAY + 0.5, Y1 + 0.05, F2 + 1.09), 0.35, 0.25, i % 2 == 0)
    s.vine("덩굴_뒤왼", M.Translation((-Lb / 2 + 0.2, Y1 - 0.02, F2 - 1.6)), 2.6, 2.6); s.vine("덩굴_뒤오른", M.Translation((Lb / 2 - 3.4, Y1 - 0.02, F2 - 1.2)), 3.2, 2.2)
    s.vine("덩굴_왼", M.Translation((-HX + 0.02, 1.2, F2 - 1.5)) @ M.Rotation(math.radians(90), 4, "Z") @ M.Scale(-1, 4, (0, 1, 0)), 3.0, 2.5)
    s.vine("덩굴_오른", M.Translation((HX - 0.02, -1.8, F2 - 1.5)) @ M.Rotation(math.radians(90), 4, "Z"), 3.0, 2.5)
    # 줄 전구: 2층 난간 사이를 가로지름 + 뒤 처마 따라 / 색종이 깃발 두 줄
    zs = F2 + 1.9
    for i, (ya, yb) in enumerate([(-5.6, -2.2), (-2.2, 1.2), (1.2, 4.6), (-5.6, 1.2), (4.6, -2.2)]):
        s.string_lights(f"줄전구{i}", (-HX + 0.2, ya, zs), (HX - 0.2, yb, zs), 1.5 + 0.2 * (i % 2), watt=7.0 * kB, every=4)
    s.string_lights("줄전구_뒤", (-Lb / 2 + 0.2, Y1 + 0.05, F2 - 0.3), (Lb / 2 - 0.2, Y1 + 0.05, F2 - 0.3), 0.25, step=0.35, watt=5.0 * kB, every=5)
    if flags:     # 색종이 깃발은 기본 끔(사용자 2026-12-06 '상단부 깃발은 제거' → 카페 전구로), --깃발 1 이면 다시 걺
        s.string_lights("깃발0", (-HX + 0.2, -4.0, zs - 0.5), (HX - 0.2, -0.4, zs - 0.5), 1.0, step=0.36, flags=True); s.string_lights("깃발1", (-HX + 0.2, 2.8, zs - 0.5), (HX - 0.2, -0.8, zs - 0.5), 1.0, step=0.36, flags=True)
    else:
        s.string_lights("카페전구0", (-HX + 0.2, -4.0, zs - 0.5), (HX - 0.2, -0.4, zs - 0.5), 1.0, step=0.55, watt=9.0 * kB, every=2, cafe=True)
        s.string_lights("카페전구1", (-HX + 0.2, 2.8, zs - 0.5), (HX - 0.2, -0.8, zs - 0.5), 1.0, step=0.55, watt=9.0 * kB, every=2, cafe=True)
    # 무대 조명 탑 2개(단상 뒤 양옆): 자홍·청록 역광 + 호박빛, 그리고 앞 위에서 단상을 비추는 따뜻한 주광 2개
    MG, TL, AM, WW = (1.0, 0.08, 0.55), (0.05, 0.75, 1.0), (1.0, 0.55, 0.12), (1.0, 0.86, 0.68)
    s.tower("조명탑_왼", (-3.6, 2.3), 4.4, [((-1.0, -0.5, 0.0), MG, 26), ((0.0, 0.0, 1.2), TL, 22), ((1.8, -2.5, 0.0), AM, 30)], 2600 * kS)
    s.tower("조명탑_오른", (3.6, 2.3), 4.4, [((-1.8, -2.5, 0.0), AM, 30), ((0.0, 0.0, 1.2), MG, 22), ((1.0, -0.5, 0.0), TL, 26)], 2600 * kS)
    s.light("주광_왼", "SPOT", V((-4.6, -5.2, F2 + 1.3)), 1500 * kS, WW, aim=(0.0, 0.0, 1.1), deg=20, soft=0.12, blend=0.4)
    s.light("주광_오른", "SPOT", V((4.6, -5.2, F2 + 1.3)), 900 * kS, WW, aim=(0.0, 0.0, 1.1), deg=20, soft=0.12, blend=0.4)
    for sx, col in ((-1, TL), (1, MG)):                                                                    # 뒤 회랑 아치를 물들이는 바닥 조명
        s.light(f"아치빛{sx}", "SPOT", V((sx * 5.0, Y1 - 1.6, zf + 0.15)), 500 * kS, col, aim=(sx * 5.0, Y1 + 1.0, 3.2), deg=95, soft=0.2, blend=0.6)
    ceil = opt("--천장", "반구")
    if ceil == "반구":   # 검은 대형 반구(기본): 안뜰 한가운데 위, 지붕 끝 높이에서 반지름 15m — 건물 네 귀퉁이까지 덮음
        s.sky_dome(0.0, (Y0 - 3.0 + Y1 + DEPTH + 0.5) / 2, TOP + 0.5, float(opt("--반구반지름", "15")))
    elif ceil == "아치":   # 예전: 하늘 그린 원통 아치 천장(--천장하늘 밤|저녁)
        night_ceil = opt("--천장하늘", "밤") == "밤"
        s.sky_vault(Y0 - 3.0, Y1 + DEPTH + 0.5, HX + DEPTH + 0.5, TOP + 0.8, float(opt("--천장높이", "4.0")), float(opt("--천장빛", "1.0" if night_ceil else "1.2")), night_ceil)
    if ceil in ("반구", "아치") and opt("--천장하늘", "밤") == "밤":   # 검은 천장은 안뜰을 비추지 못함 → 천장 아래 숨은 넓은 달빛(카메라엔 안 보임)
        L = s.light("달빛채움", "AREA", V((-1.5, -0.5, TOP + 0.6)), float(opt("--달빛", "2200")), (0.62, 0.52, 1.0) if style == "우주" else (0.70, 0.78, 1.0), aim=(0.5, 0.5, 0.0)); L.data.shape = "RECTANGLE"; L.data.size = 2 * HX; L.data.size_y = Y1 - Y0
        L.visible_camera = False; L.visible_glossy = False
    if opt("--시간", "저녁") == "밤":     # 밤하늘: 짙은 남색 + 별, 푸른 달빛
        w = bpy.data.worlds.new("안뜰밤하늘"); w.use_nodes = True; sc.world = w; nt = w.node_tree; bg = nt.nodes["Background"]
        tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 900.0; n.inputs["Detail"].default_value = 0
        cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = 0.775; cr.color_ramp.elements[0].color = (0.004, 0.007, 0.02, 1); cr.color_ramp.elements[1].position = 0.83; cr.color_ramp.elements[1].color = (0.7, 0.75, 1.0, 1)
        nt.links.new(tc.outputs["Generated"], n.inputs["Vector"]); nt.links.new(n.outputs["Fac"], cr.inputs[0]); nt.links.new(cr.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.0
        moon = s.light("달빛", "SUN", V((0, 0, 20)), 0.06, (0.55, 0.7, 1.0)); moon.rotation_euler = (math.radians(50), 0, math.radians(35)); moon.data.angle = math.radians(1.5)
    else:     # 저녁 무렵(사용자 2026-12-06 '저녁 무렵 조명이 낫겠어, 너무 어두워'): 해가 뒤 회랑 너머 지평선 바로 위 — 하늘은 위 푸른빛·아래 주황빛, 안뜰은 부드러운 하늘빛 + 지붕 끝에 노을빛
        el = float(opt("--해높이", "4")); w = bpy.data.worlds.new("안뜰저녁하늘"); w.use_nodes = True; sc.world = w; nt = w.node_tree; bg = nt.nodes["Background"]
        st = nt.nodes.new("ShaderNodeTexSky")
        try: st.sky_type = "MULTIPLE_SCATTERING"
        except Exception: pass
        st.sun_elevation = math.radians(el); st.sun_rotation = math.radians(float(opt("--해방향", "70")))
        try: st.sun_intensity = 0.5; st.sun_size = math.radians(2.0); st.air_density = 1.4; st.aerosol_density = 2.0
        except Exception: pass
        nt.links.new(st.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = float(opt("--하늘빛", "0.35"))
        sun = s.light("노을빛", "SUN", V((0, 0, 20)), float(opt("--노을세기", "2.5")), (1.0, 0.5, 0.22)); sun.data.angle = math.radians(3.0)
        sun.rotation_euler = (math.radians(90 - el), 0, math.radians(float(opt("--해방향", "70")) + 90))
        fill = s.light("하늘채움", "SUN", V((0, 0, 20)), 0.25, (0.55, 0.65, 1.0)); fill.rotation_euler = (math.radians(30), 0, math.radians(200)); fill.data.angle = math.radians(40)
    if haze > 0:                                                                                          # 옅은 안개(빛줄기가 보이게)
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts: v.co = V((v.co.x * (2 * HX + 0.2), v.co.y * (Y1 - Y0 + 8), v.co.z * (F2 + 1.2))) + V((0, (Y0 - 8 + Y1) / 2, zf + (F2 + 1.2) / 2))
        m = bpy.data.materials.new("안뜰_안개"); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"])
        pv = nt.nodes.new("ShaderNodeVolumePrincipled"); pv.inputs["Density"].default_value = haze; pv.inputs["Anisotropy"].default_value = 0.45; pv.inputs["Color"].default_value = (0.9, 0.92, 1, 1)
        nt.links.new(pv.outputs[0], nt.nodes["Material Output"].inputs["Volume"]); o = s.obj("안뜰_안개", bm, m); o.display_type = "WIRE"
        try: sc.cycles.volume_step_rate = 4.0; sc.cycles.volume_max_steps = 64
        except Exception: pass
    print(f"  안뜰밤 무대: 물체 {len(s.root.children)}개, 빛 {len(s.lights)}개"); return s.root

def flower_field(s, R, n_fl=4000, n_gr=60000, clear=0.45, seed=11):
    """3D 꽃밭(사용자 2026-12-07 '주인공이 꽃밭에 있어야될듯'): 인물 둘레 반지름 R 안에 풀잎 + 양귀비·데이지·노란 꽃·분홍 꽃·라벤더 (직접 만든 단순 모양, 색마다 한 물체)"""
    rnd = random.Random(seed)
    def pm(name, col, rough=0.55, sss=0.0):
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
        try: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (0.05, 0.05, 0.02)
        except Exception: pass
        return m
    M_ = {"줄기": pm("꽃_줄기", (0.06, 0.20, 0.03)), "빨강": pm("꽃_양귀비", (0.75, 0.04, 0.01), 0.45, 0.3), "하양": pm("꽃_데이지", (0.85, 0.85, 0.82), 0.5, 0.3),
          "노랑": pm("꽃_노랑", (0.95, 0.55, 0.02), 0.45, 0.3), "분홍": pm("꽃_분홍", (0.80, 0.25, 0.45), 0.45, 0.3), "보라": pm("꽃_라벤더", (0.25, 0.12, 0.55), 0.5, 0.2),
          "가운데": pm("꽃_가운데", (0.9, 0.6, 0.02), 0.6), "검정": pm("꽃_검은속", (0.02, 0.02, 0.015), 0.6), "풀": pm("꽃_풀잎", (0.09, 0.26, 0.04), 0.5, 0.15)}
    B = {k: bmesh.new() for k in M_}
    def spot(rmin):
        while True:
            r = math.sqrt(rnd.uniform(rmin ** 2, R ** 2)); a = rnd.uniform(0, 2 * math.pi); return r * math.cos(a), r * math.sin(a)
    for _ in range(n_gr):   # 풀잎: 가는 세모
        x, y = spot(0.0); h = rnd.uniform(0.12, 0.38) * (0.4 if math.hypot(x, y) < clear else 1); a = rnd.uniform(0, math.pi); w = rnd.uniform(0.006, 0.012)
        lx, ly = rnd.uniform(-0.08, 0.08), rnd.uniform(-0.08, 0.08); bm = B["풀"]
        v = [bm.verts.new((x - w * math.cos(a), y - w * math.sin(a), 0)), bm.verts.new((x + w * math.cos(a), y + w * math.sin(a), 0)), bm.verts.new((x + lx, y + ly, h))]; bm.faces.new(v)
    kinds = ["빨강"] * 30 + ["하양"] * 22 + ["노랑"] * 22 + ["분홍"] * 12 + ["보라"] * 14
    for _ in range(n_fl):
        x, y = spot(clear); k = rnd.choice(kinds); h = rnd.uniform(0.22, 0.55); tx, ty = rnd.uniform(-0.06, 0.06), rnd.uniform(-0.06, 0.06); top = V((x + tx, y + ty, h))
        bm = B["줄기"]; w = 0.004; v = [bm.verts.new((x - w, y, 0)), bm.verts.new((x + w, y, 0)), bm.verts.new((top.x + w, top.y, top.z)), bm.verts.new((top.x - w, top.y, top.z))]; bm.faces.new(v)
        v = [bm.verts.new((x, y - w, 0)), bm.verts.new((x, y + w, 0)), bm.verts.new((top.x, top.y + w, top.z)), bm.verts.new((top.x, top.y - w, top.z))]; bm.faces.new(v)
        rot = M.Rotation(rnd.uniform(-0.45, 0.45), 4, "X") @ M.Rotation(rnd.uniform(-0.45, 0.45), 4, "Y"); sz = rnd.uniform(1.1, 1.7)
        mw = M.Translation(top) @ rot @ M.Scale(sz, 4)
        if k == "보라":   # 라벤더: 작은 공 여러 개를 세로로
            for j in range(7): bmesh.ops.create_icosphere(B["보라"], subdivisions=1, radius=0.011 - j * 0.0008, matrix=mw @ M.Translation((0, 0, j * 0.018)))
            continue
        rad = {"빨강": 0.05, "하양": 0.035, "노랑": 0.03, "분홍": 0.045}[k]
        if k in ("빨강", "노랑"):   # 컵 모양 꽃잎
            bmesh.ops.create_cone(B[k], cap_ends=False, segments=10, radius1=rad * 0.35, radius2=rad, depth=rad * 0.8, matrix=mw @ M.Translation((0, 0, rad * 0.4)))
            bmesh.ops.create_cone(B["검정" if k == "빨강" else "가운데"], cap_ends=True, segments=8, radius1=rad * 0.3, radius2=rad * 0.2, depth=rad * 0.3, matrix=mw @ M.Translation((0, 0, rad * 0.25)))
        else:                      # 납작한 접시 꽃 + 노란 가운데
            bmesh.ops.create_cone(B[k], cap_ends=True, segments=14, radius1=rad, radius2=rad * 0.9, depth=0.004, matrix=mw)
            bmesh.ops.create_cone(B["가운데"], cap_ends=True, segments=8, radius1=rad * 0.3, radius2=rad * 0.22, depth=0.012, matrix=mw @ M.Translation((0, 0, 0.005)))
    for k, bm in B.items():
        if len(bm.verts): s.obj(f"꽃밭_{k}", bm, M_[k])
    print(f"  꽃밭: 꽃 {n_fl}송이, 풀잎 {n_gr}개")

def build_dome(sc, opt=None):
    """우주돔 무대(사용자 2026-12-06 '반구형 무대 + 반구형 돔 안 배경' → '무대는 없이 테스트'): 안뜰 건물 없이
       육면체 단상(기본, --단상모양 원 = 둥근 단상, 위 = 높이 0, 인물 자리) + 흑요석 바닥 + 그 위를 통째로 덮는 반구 돔(안쪽에 어안 우주 그림, 땅 쪽 = 인물 뒤) + 무대 빛
       --돔반지름 12 --단상반지름 2.4 --단상높이 0.3 --돔빛 1.0(그림빛) --무대빛 1.0"""
    opt = opt or (lambda k, d=None: d)
    s = Stage(sc, style="우주"); s._opt = opt; kS = float(opt("--무대빛", "1.0"))
    R = float(opt("--돔반지름", "12")); r = float(opt("--단상반지름", "2.4")); h = float(opt("--단상높이", "0.3")); z0 = -h
    shape = opt("--단상모양", "사각")
    if shape == "없음": h = 0.0; z0 = 0.0   # 단상 없이 바닥에 바로 섬 (사용자 2026-12-06 '단상은 없이')
    fl = _mat("돔_풀바닥", (0.10, 0.22, 0.05), 0.85, 0.6, 60.0, vary=0.5) if opt("--바닥", "흑요석") == "풀" else _obsidian_floor("돔_흑요석바닥")   # --바닥 풀 = 낮 꽃 들판용
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=128, radius=R + 0.5); s.obj("돔_바닥", bm, fl, M.Translation((0, 0, z0)))
    if opt("--꽃밭", "0") != "0": flower_field(s, R - 0.3, int(opt("--꽃수", "4000")), int(opt("--풀수", "60000")))
    if shape == "없음": pass
    elif shape == "사각":   # 육면체 단상 (사용자 2026-12-06 '원구 안에 육면체의 무대 배치가 나을 듯'): 가로 --단상가로 5.2 × 깊이 --단상깊이 3.6, 위 = 높이 0, 계단 한 단
        hx, hy = float(opt("--단상가로", "5.2")) / 2, float(opt("--단상깊이", "3.6")) / 2
        s.box("돔_단상", (-hx, -hy, z0), (hx, hy, -0.002), s.m_dais); s.box("돔_단상테", (-hx - 0.08, -hy - 0.08, -0.07), (hx + 0.08, hy + 0.08, -0.004), s.m_stone)
        s.box("돔_단상계단", (-hx - 0.4, -hy - 0.4, z0), (hx + 0.4, hy + 0.4, z0 + h / 2), s.m_stone)
        for k_, (x0, y0, x1, y1, z) in enumerate([(-hx - 0.08, -hy - 0.08, hx + 0.08, hy + 0.08, 0.0), (-hx - 0.4, -hy - 0.4, hx + 0.4, hy + 0.4, z0 + h / 2)]):   # 모서리 네온 선
            s.neon(f"돔_네온{k_}a", (x0, y0, z), (x1, y0, z)); s.neon(f"돔_네온{k_}b", (x0, y1, z), (x1, y1, z)); s.neon(f"돔_네온{k_}c", (x0, y0, z), (x0, y1, z)); s.neon(f"돔_네온{k_}d", (x1, y0, z), (x1, y1, z))
    else:   # 둥근 단상(--단상모양 원)
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=96, radius1=r + 0.12, radius2=r, depth=h)
        s.obj("돔_단상", bm, s.m_dais, M.Translation((0, 0, z0 / 2)), smooth=True)
        for k_, (rr, zz) in enumerate(((r, -0.01), (r + 0.12, z0 + 0.02))):     # 단상 가장자리 네온 띠 두 줄
            bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=96, radius1=rr + 0.012, radius2=rr + 0.012, depth=0.02); s.obj(f"돔_네온띠{k_}", bm, s.m_neon, M.Translation((0, 0, zz)))
    s.sky_dome(0.0, 0.0, z0, R)
    WW, MG, TL = (1.0, 0.86, 0.68), (1.0, 0.08, 0.55), (0.05, 0.75, 1.0)
    s.light("돔_주광", "SPOT", V((1.6, -4.2, 4.2)), 1400 * kS, WW, aim=(0.0, 0.0, 1.1), deg=22, soft=0.15, blend=0.45)
    s.light("돔_채움", "SPOT", V((-3.2, -3.6, 2.6)), 350 * kS, (0.75, 0.7, 1.0), aim=(0.0, 0.0, 1.0), deg=35, soft=0.4, blend=0.6)
    s.light("돔_윤곽왼", "SPOT", V((-2.6, 2.8, 3.4)), 900 * kS, MG, aim=(0.0, 0.0, 1.2), deg=20, soft=0.1, blend=0.4)
    s.light("돔_윤곽오른", "SPOT", V((2.6, 2.8, 3.4)), 900 * kS, TL, aim=(0.0, 0.0, 1.2), deg=20, soft=0.1, blend=0.4)
    if float(opt("--해", "0")) > 0:   # 낮 그림(꽃 들판 등): 햇빛 --해 3 (세기) --해높이 50 --해방향 60
        sun = s.light("돔_햇빛", "SUN", V((0, 0, 20)), float(opt("--해", "3")), (1.0, 0.93, 0.82)); sun.data.angle = math.radians(2.0)
        sun.rotation_euler = (math.radians(90 - float(opt("--해높이", "50"))), 0, math.radians(float(opt("--해방향", "60"))))
    w = bpy.data.worlds.new("돔_세상"); w.use_nodes = True; sc.world = w; w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
    print(f"  우주돔 무대: 물체 {len(s.root.children)}개, 빛 {len(s.lights)}개"); return s.root

if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
    out = a[0]; os.makedirs(out, exist_ok=True); W_, H_ = (int(x) for x in opt("--크기", "960x540").split("x"))
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "96")); sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = W_, H_; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(opt("--노출", "0.0"))
    (build_dome if opt("--무대", "") == "우주돔" else build)(sc, opt)
    if opt("--분위기", "안뜰") == "우주" or opt("--빛번짐"): post(sc, float(opt("--빛번짐", "0.3")))
    cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam); sc.camera = cam
    SHOTS = [((0.0, -8.5, 1.55), (0.0, 1.0, 2.4), 18 if opt("--분위기", "안뜰") == "우주" else 20), ((-5.8, -6.2, 1.3), (1.0, 1.5, 2.2), 24), ((5.0, -9.5, 6.2), (0.0, 0.5, 1.0), 22), ((1.6, -3.4, 1.2), (-0.3, 0.6, 1.5), 35), ((-0.4, 1.0, 1.5), (0.6, -6.0, 2.6), 16), ((0.0, -6.0, 1.3), (0.0, 2.5, 9.0), 14)]
    for i in [int(x) for x in opt("--샷", "0,1,2").split(",")]:
        loc, aim, lens = SHOTS[i]; cam.location = loc; cam.rotation_euler = (V(aim) - V(loc)).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
        sc.render.filepath = os.path.join(out, f"안뜰밤_{i}.png"); bpy.ops.render.render(write_still=True); print("저장", sc.render.filepath)
