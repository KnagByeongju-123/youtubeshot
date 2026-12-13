# -*- coding: utf-8 -*-
"""누각 무대 시간 흐름(사용자 2026-12-13 '촬영 시간 동안 낮부터 다음 날까지 시간이 흘러가고'): 영상 0~1 동안
   낮(흐림) → 노을 → 해 진 뒤 푸른 때 → 밤(달빛·별·등불·창 불빛) → 새벽(분홍) → 다음 날 아침(금빛)
   바뀌는 것: 하늘 밝기·색, 별, 해(높이·방향·색), 달빛, 뒷배경 사진 밝기·색, 안개 색, 등불·창 불빛, 인물 조명 세기·색, 노출
   바이올린_오르빗샷.py --무대 누각 이 불러 씀: TIME = setup(sc, opt) → 장마다 TIME(u) (u = 영상 0~1). --시간 0 이면 끔, --시간고정 0.5 면 그 때로 멈춤
"""
import bpy, math
from mathutils import Vector as V

#        u     하늘  색                  배경  해세기 해높이 해방위 해색               달    등불  별    인물  노출
KEYS = [(0.00, 1.00, (1.00, 1.00, 1.00), 1.00, 1.2,  35,   200, (1.00, 0.97, 0.92), 0.0,  0.0,  0.0,  1.00, 0.0),
        (0.20, 0.80, (1.00, 0.76, 0.56), 0.85, 3.0,  10,   240, (1.00, 0.66, 0.40), 0.0,  0.0,  0.0,  1.00, 0.0),
        (0.32, 0.50, (1.00, 0.50, 0.30), 0.62, 3.6,   3,   250, (1.00, 0.45, 0.22), 0.0,  0.1,  0.0,  0.90, 0.1),
        (0.42, 0.10, (0.40, 0.48, 0.95), 0.16, 0.0,  -6,   255, (1.00, 0.45, 0.30), 0.25, 0.8,  0.4,  0.70, 0.5),
        (0.52, 0.035,(0.25, 0.32, 0.75), 0.07, 0.0, -20,   260, (1.00, 0.45, 0.30), 0.45, 1.0,  1.0,  0.60, 0.8),
        (0.66, 0.035,(0.25, 0.32, 0.75), 0.07, 0.0, -20,    80, (1.00, 0.45, 0.30), 0.45, 1.0,  1.0,  0.60, 0.8),
        (0.76, 0.18, (0.85, 0.58, 0.78), 0.28, 0.4,  -2,   100, (1.00, 0.55, 0.60), 0.15, 0.6,  0.3,  0.70, 0.4),
        (0.86, 0.60, (1.00, 0.80, 0.62), 0.70, 2.5,   8,   115, (1.00, 0.72, 0.45), 0.0,  0.0,  0.0,  0.90, 0.1),
        (1.00, 1.00, (1.00, 0.95, 0.88), 1.00, 2.2,  18,   125, (1.00, 0.88, 0.70), 0.0,  0.0,  0.0,  1.00, 0.0)]

def _at(u):
    u = max(0.0, min(1.0, u))
    for a, b in zip(KEYS, KEYS[1:]):
        if u <= b[0]:
            x = (u - a[0]) / max(1e-6, b[0] - a[0]); x = x * x * (3 - 2 * x)
            out = []
            for va, vb in zip(a[1:], b[1:]):
                out.append(tuple(p + (q - p) * x for p, q in zip(va, vb)) if isinstance(va, tuple) else va + (vb - va) * x)
            return out
    return list(KEYS[-1][1:])

def _mul_node(nt, sock_in):
    """sock_in 으로 들어오는 링크 사이에 '곱하기 색' 노드를 끼움 → 그 노드 돌려줌"""
    src = sock_in.links[0].from_socket
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
    nt.links.new(src, mx.inputs["A"]); mx.inputs["B"].default_value = (1, 1, 1, 1); nt.links.new(mx.outputs["Result"], sock_in); return mx

def setup(sc, opt):
    if opt("--시간", "1") == "0": return None
    wd = sc.world; wn = wd.node_tree; bg = next(n for n in wn.nodes if n.type == "BACKGROUND")
    sky = _mul_node(wn, bg.inputs["Color"])
    # 별: 방향 좌표 보로노이 점 → 작고 밝은 점만, 하늘 위쪽에만
    tc = wn.nodes.new("ShaderNodeTexCoord"); vo = wn.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 260
    wn.links.new(tc.outputs["Generated"], vo.inputs["Vector"])
    mr = wn.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.035; mr.inputs["From Max"].default_value = 0.0; mr.inputs["To Max"].default_value = 3.0
    wn.links.new(vo.outputs["Distance"], mr.inputs["Value"])
    sx = wn.nodes.new("ShaderNodeSeparateXYZ"); wn.links.new(tc.outputs["Generated"], sx.inputs[0])
    up = wn.nodes.new("ShaderNodeMapRange"); up.inputs["From Min"].default_value = 0.05; up.inputs["From Max"].default_value = 0.35; wn.links.new(sx.outputs[2], up.inputs["Value"])
    st = wn.nodes.new("ShaderNodeMath"); st.operation = "MULTIPLY"; wn.links.new(mr.outputs[0], st.inputs[0]); wn.links.new(up.outputs[0], st.inputs[1])
    sf = wn.nodes.new("ShaderNodeMath"); sf.operation = "MULTIPLY"; wn.links.new(st.outputs[0], sf.inputs[0]); sf.inputs[1].default_value = 0.0
    ad = wn.nodes.new("ShaderNodeMix"); ad.data_type = "RGBA"; ad.blend_type = "ADD"; wn.links.new(sf.outputs[0], ad.inputs["Factor"])
    wn.links.new(sky.outputs["Result"], ad.inputs["A"]); ad.inputs["B"].default_value = (0.8, 0.85, 1.0, 1); wn.links.new(ad.outputs["Result"], bg.inputs["Color"])
    bg0 = bg.inputs["Strength"].default_value
    # 뒷배경 사진·안개: 빛(emission) 색에 곱하기
    bd, mist = [], []
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.type == "EMISSION":
                if m.name.startswith("뒷배경"): bd.append((n, n.inputs["Strength"].default_value))
                elif m.name.startswith("안개"): mist.append((n, tuple(n.inputs["Color"].default_value)))
    # 해·달
    def sunlamp(nm, col):
        o = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "SUN")); o.data.angle = math.radians(1.5); o.data.color = col; sc.collection.objects.link(o); return o
    SUN = sunlamp("시간_해", (1, 1, 1)); MOON = sunlamp("시간_달", (0.62, 0.72, 1.0)); MOON.rotation_euler = (math.radians(35), 0, math.radians(-30))
    lamps = [o for o in sc.objects if o.type == "LIGHT" and o.name.startswith("등불빛")]
    lampm = [m for m in bpy.data.materials if m.name in ("등불", "안쪽_어둠")]
    people = [(o, o.data.energy, tuple(o.data.color)) for o in sc.objects if o.type == "LIGHT" and not o.name.startswith(("등불빛", "시간_", "역광"))]
    fix = float(opt("--시간고정", "-1"))
    def TIME(u):
        if fix >= 0: u = fix
        skyv, tint, bdv, se, sel, saz, scol, moon, lamp, star, ppl, expo = _at(u)
        sky.inputs["B"].default_value = (*tint, 1); bg.inputs["Strength"].default_value = bg0 * skyv; sf.inputs[1].default_value = star
        for n, s0 in bd:
            n.inputs["Strength"].default_value = s0 * bdv
            if not n.inputs["Color"].is_linked: n.inputs["Color"].default_value = (*tint, 1)
        for n, c0 in mist: n.inputs["Color"].default_value = (c0[0] * tint[0] * bdv, c0[1] * tint[1] * bdv, c0[2] * tint[2] * bdv, 1)
        SUN.data.energy = se if sel > -1 else 0.0; SUN.data.color = scol
        SUN.rotation_euler = (math.radians(90 - max(sel, -1)), 0, math.radians(saz))     # 높이 sel°, 방위 saz°(0 = +Y 쪽에서 비춤)
        MOON.data.energy = moon
        for o in lamps: o.data.energy = 60.0 * lamp
        for m in lampm:
            b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Emission Strength"].default_value = (6.0 if m.name == "등불" else 1.2) * lamp
        warm = (1.0, 0.72, 0.5)
        for o, e0, c0 in people:
            o.data.energy = e0 * ppl; w = min(1.0, lamp)
            sunc = tuple(c * (0.35 + 0.65 * q) for c, q in zip(c0, scol))      # 해 색(노을이면 주황)을 인물 빛에도 — 지붕 밑이라 햇빛이 안 닿아도 노을 느낌
            o.data.color = tuple(c * (1 - w) + h * w for c, h in zip(sunc, warm))
        sc.view_settings.exposure += expo                                  # 오르빗샷이 장마다 노출을 처음 값으로 되돌린 뒤 부름
        return expo
    print("시간 흐름 켬: 낮 → 노을 → 밤 → 새벽 → 아침", "(고정 %.2f)" % fix if fix >= 0 else "")
    return TIME
