# -*- coding: utf-8 -*-
"""연못 정자 무대(실사3D/연못정자/연못정자_가벼움.blend — 부용정·애련정·숲 언덕·새벽 물안개·바닥조명)에 자세 잡은 인물을 세워 찍는 샘플샷
   (사용자 2026-12-10 '연못 정자 무대로 옮겨서 찍어줘' — 부용정 연못 쪽 난간 마루, 바이올린, 산들바람 → '두번째 위치'(연못 건너 전경) · '첫번째 조명' = 조절 전 원래 새벽 조명(마루조명만 0.3배)이 기본값, 밝은 조명 A 는 배경목록.md 에)
   무대 파일을 열고(하늘·안개·조명 그대로) 자세.blend 의 인물·악기를 불러와 자리에 세움. 머리색·바람·피부 실감은 부용정샷.py 와 같음
   자리: 기본 = 부용정 연못 쪽 툇마루 가운데(실측 좌표 6.4,-11.5,3.34 를 무대 좌표로 옮김, 연못(+Y)을 봄). 카메라 좌표는 인물 기준(인물 앞 = -y, 발밑 = 0)
   사용: .bpy_venv/bin/python -I 실사3D/연못정자_인물샷.py -- <자세.blend> <결과 앞이름> [--모델 여자아나운서1] [--바람 0.06,0.015] [--머리흡수 0.85,2.4,0.45]
         [--카메라 "x,y,z,tx,ty,tz,lens;..."] [--얼굴빛 260 --얼굴빛자리 1.6,-3.2,2.3 --얼굴빛크기 1.6] [--빛배 "마루조명_부용정=0.3,물조명=0.35"] [--하늘배 1.0] [--물안개 0 --물안개높이 1.8 (0 이면 끔)] [--새벽안개 0] [--노을하늘 1 (0 이면 원래 하늘) --노을높이 0,0.07,0.15,0.30 --은하수 1.0 --은하빛 0] [--은하사진 2 (0 이면 손으로 만든 별) --은하중심 0.1,0.26 --은하기울기 25 --은하대비 1.6 --은하채도 1.2] [--노출 0] [--크기 960x540] [--샘플 32]"""
import bpy, sys, os, math, numpy as np
from mathutils import Vector as V, Matrix
a = sys.argv[sys.argv.index("--") + 1:]; pose, outp = os.path.abspath(a[0]), os.path.abspath(a[1])
def opt(k, d): return a[a.index(k) + 1] if k in a else d
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "실사3D", "연못정자", "연못정자_가벼움.blend")); sc = bpy.context.scene
sc.cycles.samples = int(opt("--샘플", "32")); sc.cycles.use_denoising = True; sc.cycles.device = "CPU"
W_, H_ = (int(x) for x in opt("--크기", "960x540").split("x")); sc.render.resolution_x, sc.render.resolution_y = W_, H_; sc.render.resolution_percentage = 100
sc.view_settings.exposure += float(opt("--노출", "0"))
bld = bpy.data.objects["부용정"]                                           # 정자 건물 그물 (마루조명_부용정_… 같은 등기구가 아님)
bb = [bld.matrix_world @ V(c) for c in bld.bound_box]; mn = V([min(b[i] for b in bb) for i in range(3)]); mx = V([max(b[i] for b in bb) for i in range(3)])
T = V((mx.x, mn.y, mn.z)); spot = V((T.x - 6.4, T.y + 11.5, T.z + 3.34))                      # 실측 모델을 180° 돌려 놓은 무대 → (x,y) 뒤집힘
bpy.context.view_layer.update(); hit = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), spot + V((0, 0, 0.9)), V((0, 0, -1)))
if hit[0]: spot.z = hit[1].z
print("부용정", bld.name, "범위", [round(v, 1) for v in mn], [round(v, 1) for v in mx], "→ 마루 자리", [round(v, 2) for v in spot])
with bpy.data.libraries.load(pose, link=False) as (_s, _d): _d.objects = list(_s.objects)
par = bpy.data.objects.new("인물자리", None); sc.collection.objects.link(par); chars = []
for o in _d.objects:
    if o is None: continue
    if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o); continue
    sc.collection.objects.link(o); chars.append(o)
    if o.parent is None: o.parent = par
par.rotation_euler = (0, 0, math.pi); par.location = spot; bpy.context.view_layer.update(); M = par.matrix_world.copy()
hair = bpy.data.objects.get("LongHair")
if hair:
    hm = bpy.data.materials.new("보라머리"); hm.use_nodes = True; hn = hm.node_tree; hn.nodes.clear(); ho = hn.nodes.new("ShaderNodeOutputMaterial"); h = hn.nodes.new("ShaderNodeBsdfHairPrincipled")
    h.parametrization = "ABSORPTION"; h.inputs["Absorption Coefficient"].default_value = [float(v) for v in opt("--머리흡수", "0.85,2.4,0.45").split(",")]
    h.inputs["Roughness"].default_value = 0.25; h.inputs["Radial Roughness"].default_value = 0.35
    if "Random Color" in h.inputs: h.inputs["Random Color"].default_value = 0.18
    hn.links.new(h.outputs[0], ho.inputs["Surface"]); hair.data.materials.clear(); hair.data.materials.append(hm)
    wx, wy = [float(v) for v in opt("--바람", "0.06,0.015").split(",")]
    if abs(wx) + abs(wy) > 0:
        hc = hair.data; n = len(hc.curves); NP = len(hc.points) // n
        P = np.zeros(n * NP * 3, np.float32); hc.attributes["position"].data.foreach_get("vector", P); P = P.reshape(n, NP, 3).astype(np.float64)
        R = hair.matrix_world.to_3x3().normalized().inverted() @ M.to_3x3(); wl = np.array(R @ V((wx, wy, 0))); up = np.array(R @ V((0, 0, 1))); sdv = np.array(R @ V((-wy, wx, 0)))
        rng = np.random.default_rng(11); seg = np.linalg.norm(np.diff(P, axis=1), axis=2); L = np.concatenate([np.zeros((n, 1)), np.cumsum(seg, 1)], 1); Lt = L[:, -1:]
        free = np.clip((L - 0.07) / 0.22, 0, 1) ** 1.5 * np.clip(Lt / 0.25, 0.25, 1.2)
        g = rng.uniform(0.55, 1.35, (n, 1)); ph = rng.uniform(0, 6.28, (n, 1)); big = (rng.random((n, 1)) < 0.03) * rng.uniform(0.4, 0.9, (n, 1))
        P += wl * (free * (g + big))[:, :, None] + up * (free ** 2 * 0.35 * np.hypot(wx, wy) * (g + 2 * big))[:, :, None] + sdv * (free * 0.25 * np.hypot(wx, wy) / 0.06 * 0.06 * np.sin(ph + L * 9))[:, :, None]
        hc.attributes["position"].data.foreach_set("vector", P.reshape(-1).astype(np.float32)); hc.update_tag(); print(f"바람 머리: {n}올")
if opt("--모델", "여자아나운서1") != "없음":
    _ns = {}; exec(open(os.path.join(ROOT, "실사3D", "피부실감.py"), encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], _ns)
    _ns["apply_all"](os.path.join(ROOT, "models", "glb", opt("--모델", "여자아나운서1") + ".glb"), mats={m for o in chars if o.type == "MESH" and o.name.startswith("버스킹.") for m in o.data.materials if m})
LMUL = dict(kv.split("=") for kv in opt("--빛배", "마루조명_부용정=0.3").split(",") if kv)   # 무대 조명 세기 배율(이름 앞부분=배율): 마루조명(인물 옷이 분홍빛), 물조명(돌기둥 밑이 하얗게 탐), 바닥조명, 해
for o_ in bpy.data.objects:
    if o_.type == "LIGHT":
        for k_, v_ in LMUL.items():
            if o_.name.startswith(k_): o_.data.energy *= float(v_)
_bg = sc.world.node_tree.nodes.get("Background")
if _bg: _bg.inputs["Strength"].default_value *= float(opt("--하늘배", "1.0"))
NS = float(opt("--노을하늘", "1"))                                       # 저녁노을 하늘 + 은하수(사용자 2026-12-10 '저녁노을빛 하늘 은하수도 보이게', '검은색 푸른색 붉은색 그라데이션 하늘'): 카메라에 보이는 하늘만 바꾸고 무대 빛은 원래 하늘
if NS > 0 and _bg:
    wt = sc.world.node_tree; WN = wt.nodes; WL = wt.links
    def nd(t, **kw):
        n = WN.new(t)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    tc = nd("ShaderNodeTexCoord"); dirv = nd("ShaderNodeVectorMath", operation="NORMALIZE"); WL.new(tc.outputs["Generated"], dirv.inputs[0])
    sep = nd("ShaderNodeSeparateXYZ"); WL.new(dirv.outputs[0], sep.inputs[0])
    cr = nd("ShaderNodeValToRGB"); WL.new(sep.outputs["Z"], cr.inputs[0]); el = cr.color_ramp; el.interpolation = "B_SPLINE"
    HZ = [float(x) for x in opt("--노을높이", "0.0,0.07,0.15,0.30").split(",")]   # 하늘 높이(사인값): 붉은 지평선 → 주황빛 붉음 → 푸름 → 검정
    cols = [(0.55, 0.07, 0.02, 1), (0.30, 0.03, 0.03, 1), (0.015, 0.03, 0.12, 1), (0.001, 0.0015, 0.005, 1)]
    el.elements[0].position = HZ[0]; el.elements[0].color = cols[0]; el.elements[1].position = HZ[3]; el.elements[1].color = cols[3]
    for h_, c_ in zip(HZ[1:3], cols[1:3]): e_ = el.elements.new(h_); e_.color = c_
    # 은하수: 남쪽 낮은 하늘을 비스듬히 가로지르는 띠(큰 원), 구름 같은 빛 + 먼지 띠 + 띠 안에 더 촘촘한 별
    d1 = V((-0.196, -1.058, 0.08)).normalized(); d2 = V((0.539, -0.911, 0.38)).normalized(); bn = d1.cross(d2).normalized()   # 카메라 화면 오른쪽 아래(나무 위) → 왼쪽 위로 비스듬히 (사용자 2026-12-10 '하늘에 은하수를 넣어줘')
    dot = nd("ShaderNodeVectorMath", operation="DOT_PRODUCT"); WL.new(dirv.outputs[0], dot.inputs[0]); dot.inputs[1].default_value = bn
    ab = nd("ShaderNodeMath", operation="ABSOLUTE"); WL.new(dot.outputs["Value"], ab.inputs[0])
    band = nd("ShaderNodeMapRange", interpolation_type="SMOOTHERSTEP"); WL.new(ab.outputs[0], band.inputs[0]); band.inputs[1].default_value = 0.0; band.inputs[2].default_value = 0.13; band.inputs[3].default_value = 1.0; band.inputs[4].default_value = 0.0
    nz = nd("ShaderNodeTexNoise"); WL.new(dirv.outputs[0], nz.inputs["Vector"]); nz.inputs["Scale"].default_value = 16.0; nz.inputs["Detail"].default_value = 10; nz.inputs["Roughness"].default_value = 0.6
    nzc = nd("ShaderNodeMapRange"); WL.new(nz.outputs["Fac"], nzc.inputs[0]); nzc.inputs[1].default_value = 0.35; nzc.inputs[2].default_value = 0.75; nzc.inputs[3].default_value = 0.4; nzc.inputs[4].default_value = 1.0   # 띠 전체에 이어진 은은한 빛 + 결
    dust = nd("ShaderNodeTexNoise"); WL.new(dirv.outputs[0], dust.inputs["Vector"]); dust.inputs["Scale"].default_value = 30.0; dust.inputs["Detail"].default_value = 8
    dc = nd("ShaderNodeMapRange"); WL.new(dust.outputs["Fac"], dc.inputs[0]); dc.inputs[1].default_value = 0.5; dc.inputs[2].default_value = 0.62; dc.inputs[3].default_value = 1.0; dc.inputs[4].default_value = 0.12
    glow = nd("ShaderNodeMath", operation="MULTIPLY"); WL.new(band.outputs[0], glow.inputs[0]); WL.new(nzc.outputs[0], glow.inputs[1])
    glow2 = nd("ShaderNodeMath", operation="MULTIPLY"); WL.new(glow.outputs[0], glow2.inputs[0]); WL.new(dc.outputs[0], glow2.inputs[1])
    def stars(scale, rad):
        vo = nd("ShaderNodeTexVoronoi"); WL.new(dirv.outputs[0], vo.inputs["Vector"]); vo.inputs["Scale"].default_value = scale; vo.inputs["Randomness"].default_value = 1.0
        mr = nd("ShaderNodeMapRange"); WL.new(vo.outputs["Distance"], mr.inputs[0]); mr.inputs[1].default_value = 0.0; mr.inputs[2].default_value = rad; mr.inputs[3].default_value = 1.0; mr.inputs[4].default_value = 0.0
        sp = nd("ShaderNodeSeparateColor"); WL.new(vo.outputs["Color"], sp.inputs[0])
        br = nd("ShaderNodeMath", operation="POWER"); WL.new(sp.outputs[0], br.inputs[0]); br.inputs[1].default_value = 6.0       # 밝은 별은 드물게
        m_ = nd("ShaderNodeMath", operation="MULTIPLY"); WL.new(mr.outputs[0], m_.inputs[0]); WL.new(br.outputs[0], m_.inputs[1]); return m_
    s1 = stars(110, 0.10); s2 = stars(300, 0.22)   # 별 크기 ≈ 화면 1~2칸(960 기준), 너무 작으면 안 보임
    s3 = stars(520, 0.3); s23 = nd("ShaderNodeMath", operation="ADD"); WL.new(s2.outputs[0], s23.inputs[0]); WL.new(s3.outputs[0], s23.inputs[1])
    s2b = nd("ShaderNodeMath", operation="MULTIPLY"); WL.new(s23.outputs[0], s2b.inputs[0]); WL.new(band.outputs[0], s2b.inputs[1])   # 은하수 = 띠 안에 촘촘한 별
    sall = nd("ShaderNodeMath", operation="ADD"); WL.new(s1.outputs[0], sall.inputs[0]); WL.new(s2b.outputs[0], sall.inputs[1])
    fade = nd("ShaderNodeMapRange"); WL.new(sep.outputs["Z"], fade.inputs[0]); fade.inputs[1].default_value = HZ[1] * 0.8; fade.inputs[2].default_value = HZ[2] * 1.3   # 노을빛 밝은 지평선 근처는 별·은하수가 묻힘
    MW = float(opt("--은하수", "1.0"))
    gm = nd("ShaderNodeMath", operation="MULTIPLY"); WL.new(glow2.outputs[0], gm.inputs[0]); WL.new(fade.outputs[0], gm.inputs[1])
    gk = nd("ShaderNodeMath", operation="MULTIPLY"); WL.new(gm.outputs[0], gk.inputs[0]); gk.inputs[1].default_value = float(opt("--은하빛", "0")) * MW   # 뿌연 빛(구름처럼 보임)은 뺌(사용자 2026-12-10 '구름제외'), 별 띠만
    sm = nd("ShaderNodeMath", operation="MULTIPLY"); WL.new(sall.outputs[0], sm.inputs[0]); WL.new(fade.outputs[0], sm.inputs[1])
    sk = nd("ShaderNodeMath", operation="MULTIPLY"); WL.new(sm.outputs[0], sk.inputs[0]); sk.inputs[1].default_value = 2.5 * MW
    gcol = nd("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); gcol.inputs["Factor"].default_value = 1.0; WL.new(gk.outputs[0], gcol.inputs[6]); gcol.inputs[7].default_value = (1.0, 0.9, 0.85, 1)
    a1 = nd("ShaderNodeMix", data_type="RGBA", blend_type="ADD"); a1.inputs["Factor"].default_value = 1.0; WL.new(cr.outputs["Color"], a1.inputs[6]); WL.new(gcol.outputs[2], a1.inputs[7])
    a2 = nd("ShaderNodeMix", data_type="RGBA", blend_type="ADD"); a2.inputs["Factor"].default_value = 1.0; WL.new(a1.outputs[2], a2.inputs[6]); WL.new(sk.outputs[0], a2.inputs[7])
    SKYCOL = a2.outputs[2]
    MAPF = os.path.join(ROOT, "models", "별지도", "eso0932a_large.jpg")   # 실제 은하수 전체 하늘 사진(ESO/S. Brunier, CC BY 4.0 — 설명란 출처), 제미나이 참고 그림처럼(사용자 2026-12-10 '은하수참조용')
    MG = float(opt("--은하사진", "2"))
    if MG > 0 and os.path.exists(MAPF):
        sk.inputs[1].default_value = 0.0                                  # 손으로 만든 별은 끔
        f_ = V((0.196, -0.98, 0.0)).normalized(); r_ = V((-0.98, -0.196, 0.0)); up_ = V((0, 0, 1))   # 카메라 앞·오른쪽
        cx, cy = [float(x) for x in opt("--은하중심", "0.1,0.26").split(",")][:2]
        C = (f_ + r_ * cx + up_ * cy).normalized()                         # 은하 한가운데(밝은 곳): 정자 위 조금 오른쪽
        ang = math.radians(float(opt("--은하기울기", "25")))
        T = (r_ * -math.cos(ang) + up_ * math.sin(ang)); T = (T - C * T.dot(C)).normalized()   # 띠가 오른쪽 아래 → 왼쪽 위로
        N = C.cross(T).normalized(); Ey = N.cross(C)
        comps = []
        for row in (C, Ey, N):   # 그림 가운데(u=0.5) = 블렌더 +X 방향
            dp = nd("ShaderNodeVectorMath", operation="DOT_PRODUCT"); WL.new(dirv.outputs[0], dp.inputs[0]); dp.inputs[1].default_value = row; comps.append(dp)
        cxyz = nd("ShaderNodeCombineXYZ")
        for i_, c_ in enumerate(comps): WL.new(c_.outputs["Value"], cxyz.inputs[i_])
        et = nd("ShaderNodeTexEnvironment"); et.image = bpy.data.images.load(MAPF); et.interpolation = "Cubic"; WL.new(cxyz.outputs[0], et.inputs["Vector"])
        gam = nd("ShaderNodeGamma"); WL.new(et.outputs["Color"], gam.inputs["Color"]); gam.inputs["Gamma"].default_value = float(opt("--은하대비", "1.6"))   # 흐린 빛을 눌러 띠를 가늘게, 별은 또렷하게
        hsv = nd("ShaderNodeHueSaturation"); WL.new(gam.outputs["Color"], hsv.inputs["Color"]); hsv.inputs["Saturation"].default_value = float(opt("--은하채도", "1.2"))   # 참고 그림처럼 주황·보랏빛
        mg = nd("ShaderNodeMath", operation="MULTIPLY"); WL.new(fade.outputs[0], mg.inputs[0]); mg.inputs[1].default_value = MG
        mm = nd("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); mm.inputs["Factor"].default_value = 1.0; WL.new(hsv.outputs["Color"], mm.inputs[6]); WL.new(mg.outputs[0], mm.inputs[7])
        ad = nd("ShaderNodeMix", data_type="RGBA", blend_type="ADD"); ad.inputs["Factor"].default_value = 1.0; WL.new(a2.outputs[2], ad.inputs[6]); WL.new(mm.outputs[2], ad.inputs[7])
        SKYCOL = ad.outputs[2]; print(f"은하수 사진 하늘: 밝기 {MG}")
    skyb = nd("ShaderNodeBackground"); WL.new(SKYCOL, skyb.inputs["Color"]); skyb.inputs["Strength"].default_value = NS
    lp = nd("ShaderNodeLightPath"); mix = nd("ShaderNodeMixShader")
    mx_ = nd("ShaderNodeMath", operation="MAXIMUM"); WL.new(lp.outputs["Is Camera Ray"], mx_.inputs[0]); WL.new(lp.outputs["Is Glossy Ray"], mx_.inputs[1]); WL.new(mx_.outputs[0], mix.inputs[0]); WL.new(_bg.outputs[0], mix.inputs[1]); WL.new(skyb.outputs[0], mix.inputs[2])   # 물에도 노을·은하수가 비침
    WL.new(mix.outputs[0], WN["World Output"].inputs["Surface"]); print(f"저녁노을 하늘 + 은하수(밝기 {NS}, 은하수 {MW})")
if opt("--새벽안개", "0") == "0" and bpy.data.objects.get("물안개"): bpy.data.objects["물안개"].hide_render = True   # 물안개 뺌(사용자 2026-12-10 '물안개 제외'), 무대의 옅은 새벽 안개도
MF = float(opt("--물안개", "0"))                                       # 물 위에 자욱하게 깔린 물안개(사용자 2026-12-10 '물안개가 자욱하게 깔림'): 물에서 --물안개높이 m 까지 짙고 위로 옅어짐, 마루(인물)보다 낮게
if MF > 0:
    _f0 = bpy.data.objects.get("물안개"); WZ = (_f0.location.z - 4.7) if _f0 else -1.6; FH = float(opt("--물안개높이", "1.8"))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, WZ + 1.5)); mb = bpy.context.object; mb.name = "짙은물안개"; mb.scale = (160, 160, 3.0)
    mm = bpy.data.materials.new("짙은물안개"); mm.use_nodes = True; mn_ = mm.node_tree; mn_.nodes.remove(mn_.nodes["Principled BSDF"])
    vo = mn_.nodes.new("ShaderNodeVolumePrincipled"); vo.inputs["Color"].default_value = (0.93, 0.95, 0.98, 1); vo.inputs["Anisotropy"].default_value = 0.4
    tc_ = mn_.nodes.new("ShaderNodeTexCoord"); gm = mn_.nodes.new("ShaderNodeSeparateXYZ"); mn_.links.new(tc_.outputs["Object"], gm.inputs[0])
    zr = mn_.nodes.new("ShaderNodeMapRange"); zr.inputs["From Min"].default_value = -0.5 + 0.3 / 3.0; zr.inputs["From Max"].default_value = -0.5 + (1.5 + FH * 0.5) / 3.0   # 물 위 0.3m~ 위로 갈수록 옅게
    zr.inputs["To Min"].default_value = 1.0; zr.inputs["To Max"].default_value = 0.0; mn_.links.new(gm.outputs[2], zr.inputs["Value"])
    nz_ = mn_.nodes.new("ShaderNodeTexNoise"); nz_.inputs["Scale"].default_value = 60; nz_.inputs["Detail"].default_value = 4; mp_ = mn_.nodes.new("ShaderNodeMapping"); mp_.inputs["Scale"].default_value = (1, 1, 0.08)
    mn_.links.new(tc_.outputs["Object"], mp_.inputs[0]); mn_.links.new(mp_.outputs[0], nz_.inputs["Vector"])
    ws_ = mn_.nodes.new("ShaderNodeMapRange"); ws_.inputs["From Min"].default_value = 0.3; ws_.inputs["From Max"].default_value = 0.7; ws_.inputs["To Min"].default_value = 0.25; mn_.links.new(nz_.outputs["Fac"], ws_.inputs["Value"])   # 뭉게뭉게 짙고 옅은 결
    k1 = mn_.nodes.new("ShaderNodeMath"); k1.operation = "MULTIPLY"; mn_.links.new(zr.outputs[0], k1.inputs[0]); mn_.links.new(ws_.outputs[0], k1.inputs[1])
    k2 = mn_.nodes.new("ShaderNodeMath"); k2.operation = "MULTIPLY"; k2.inputs[1].default_value = MF; mn_.links.new(k1.outputs[0], k2.inputs[0]); mn_.links.new(k2.outputs[0], vo.inputs["Density"])
    mn_.links.new(vo.outputs[0], mn_.nodes["Material Output"].inputs["Volume"]); mb.data.materials.append(mm); print(f"짙은 물안개: 밀도 {MF}, 물 높이 {WZ:.2f}, 물 위 {FH}m 까지")
fl = bpy.data.objects.new("얼굴빛", bpy.data.lights.new("얼굴빛", "AREA")); sc.collection.objects.link(fl); fl.data.size = 1.6; fl.data.energy = float(opt("--얼굴빛", "260")); fl.data.color = (1.0, 0.93, 0.85)
def place(o, loc, tgt): o.matrix_world = Matrix.Translation(M @ V(loc)) @ ((M @ V(tgt)) - (M @ V(loc))).to_track_quat("-Z", "Y").to_matrix().to_4x4()
place(fl, [float(v) for v in opt("--얼굴빛자리", "1.6,-3.2,2.3").split(",")], (0, 0, 1.3)); fl.data.size = float(opt("--얼굴빛크기", "1.6"))
cam = bpy.data.objects.new("인물카메라", bpy.data.cameras.new("인물카메라")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4.0; cam.data.clip_end = 2000
for i, c in enumerate(opt("--카메라", "4,-20,0.4,0,0,2.2,35").split(";")):
    x, y, z, tx, ty, tz, ln = [float(v) for v in c.split(",")]; place(cam, (x, y, z), (tx, ty, tz)); cam.data.lens = ln; cam.data.dof.focus_distance = (V((x, y, z)) - V((0, 0, 1.4))).length
    sc.render.filepath = f"{outp}_{i}.png"; bpy.ops.render.render(write_still=True); print("찍음", sc.render.filepath)
