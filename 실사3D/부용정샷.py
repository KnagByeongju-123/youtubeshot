# -*- coding: utf-8 -*-
"""창덕궁 부용정 난간 마루에 바이올린 연주자를 세운 샘플샷 (사용자 2026-12-10 '부용정 마루로' · '바람 부는 날 바이올린 연주샷')
자료: 국가유산청 부용정 실측모델(공공데이터포털 15114611, 공공누리 제1유형 — 설명란 "무대: 창덕궁 부용정 실측모델 (국가유산청, 공공누리 제1유형)")
      받기: python3 실사3D/국가유산_받기.py 15114611   (겉모습만 있는 모델 — 실내는 비어 있고 어두움 → 연못 쪽(남쪽) 난간 툇마루에 세움)
자리: 실측 좌표로 남쪽 툇마루 가운데 (6.4, -11.5), 마루 높이 3.34m, 난간 y≈-11.8(높이 약 0.35m), 문짝 벽 y≈-11.1. 인물은 원점에 두고 건물을 옮김. 연못 물은 판 한 장
인물: 바이올린자세.py --저장 으로 만든 자세.blend (가닥 머리 LongHair 포함). 머리색 --머리흡수 r,g,b(보라 0.85,2.4,0.45), 바람 --바람 x,y(m, 머리끝이 밀리는 양)
사용: .bpy_venv/bin/python -I 실사3D/부용정샷.py -- <자세.blend> <결과 앞이름> [--모델 여자아나운서1] [--바람 0.06,0.015 (산들바람, 사용자 2026-12-10 — 센 바람은 0.17,0.04)] [--카메라 "x,y,z,tx,ty,tz,lens;..."] [--크기 960x540] [--샘플 32] [--얼굴빛 220]"""
import bpy, sys, os, math, glob, json, numpy as np
from mathutils import Vector as V
a = sys.argv[sys.argv.index("--") + 1:]; pose, outp = os.path.abspath(a[0]), os.path.abspath(a[1])
def opt(k, d): return a[a.index(k) + 1] if k in a else d
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.open_mainfile(filepath=pose); sc = bpy.context.scene
for o in list(bpy.data.objects):
    if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o)
chars = set(bpy.data.objects)
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "32")); sc.cycles.use_denoising = True
W_, H_ = (int(x) for x in opt("--크기", "960x540").split("x")); sc.render.resolution_x, sc.render.resolution_y = W_, H_; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(opt("--노출", "0"))
# 하늘
wd = bpy.data.worlds.new("하늘"); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree; bg = nt.nodes["Background"]
env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(os.path.join(ROOT, "models", "polyhaven", "_hdri", ("kloofendal_overcast_puresky_1k.hdr" if opt("--하늘", "맑음") == "흐림" else "kloofendal_48d_partly_cloudy_puresky_1k.hdr")))
mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(float(opt("--하늘돌림", "200"))))
nt.links.new(tc.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0]); nt.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = float(opt("--하늘밝기", "0.9"))
sun = bpy.data.objects.new("해", bpy.data.lights.new("해", "SUN")); sc.collection.objects.link(sun); sun.data.energy = float(opt("--해세기", "3.0")); sun.data.angle = math.radians(3)
sun.rotation_euler = (math.radians(58), 0, math.radians(float(opt("--해방위", "35"))))      # 남쪽 조금 옆에서 얼굴 쪽으로
fl = bpy.data.objects.new("얼굴빛", bpy.data.lights.new("얼굴빛", "AREA")); sc.collection.objects.link(fl); fl.data.size = 1.6; fl.data.energy = float(opt("--얼굴빛", "220")); fl.data.color = (1.0, 0.95, 0.88)   # 처마 그늘이라 얼굴이 어두움 → 앞 비스듬히 부드러운 빛
fl.location = (1.6, -3.2, 2.3); fl.rotation_euler = (V((0, 0, 1.45)) - V(fl.location)).to_track_quat("-Z", "Y").to_euler()
# 흐린 안개 날 빛(사용자 2026-12-13 '인물도 배경과 어울리게. 약간 동떨어진 느낌'): 맑은 날 센 해 + 따뜻한 얼굴빛이면 안개 낀 바위산 사진 위에 오려 붙인 듯 보임 →
#   --하늘 흐림 이면 해를 약하고 넓게(그림자 부드럽게)·살짝 푸르게, 얼굴빛도 약하고 차갑게, 무대 둘레에 옅은 안개 공기(가까운 것보다 먼 것이 뿌옇게). --안개공기 0 이면 끔
if opt("--하늘", "맑음") == "흐림":
    if "--해세기" not in a: sun.data.energy = 1.4
    sun.data.angle = math.radians(25); sun.data.color = (0.90, 0.94, 1.0)
    if "--얼굴빛" not in a: fl.data.energy = 90
    fl.data.color = (0.94, 0.97, 1.0)
    AD = float(opt("--안개공기", "0.012"))
    if AD > 0:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 2)); fog = bpy.context.object; fog.name = "안개공기"; fog.scale = (40, 40, 16)
        fm = bpy.data.materials.new("안개공기"); fm.use_nodes = True; fnt = fm.node_tree; fnt.nodes.remove(fnt.nodes["Principled BSDF"])
        pv = fnt.nodes.new("ShaderNodeVolumePrincipled"); pv.inputs["Density"].default_value = AD; pv.inputs["Color"].default_value = (0.86, 0.89, 0.93, 1); pv.inputs["Anisotropy"].default_value = 0.2
        fnt.links.new(pv.outputs[0], fnt.nodes["Material Output"].inputs["Volume"]); fog.data.materials.append(fm)
        print("안개 공기:", AD)
# 건물
STG = opt("--무대blend", "")                                              # 다른 블렌더 무대 파일에 세움(사용자 2026-12-10 인정전 월대 '표시부에 배치샷'): --무대자리 x,y(무대 좌표, 높이는 위에서 광선으로 잼) --무대방향 도(인물이 보는 쪽을 무대 좌표 각도로, 180 = -X)
if STG:
    with bpy.data.libraries.load(os.path.abspath(STG), link=False) as (_s, _d): _d.objects = list(_s.objects)
    par = bpy.data.objects.new("무대", None); sc.collection.objects.link(par)
    for o in _d.objects:
        if o is None: continue
        if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o); continue
        sc.collection.objects.link(o)
        if o.parent is None: o.parent = par
    bpy.context.view_layer.update(); px, py = [float(v) for v in opt("--무대자리", "52,-2").split(",")]
    hit = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), V((px, py, float(opt("--무대천장", "3.0")))), V((0, 0, -1))); pz = hit[1].z if hit[0] else 0.0
    th = math.radians(-90 - float(opt("--무대방향", "180"))); c_, s_ = math.cos(th), math.sin(th)       # 인물은 -Y 를 봄 → 무대의 '보는 쪽'이 -Y 로 오게 돌림
    par.rotation_euler = (0, 0, th); par.location = (-(c_ * px - s_ * py), -(s_ * px + c_ * py), -pz); print(f"무대 {os.path.basename(STG)}: 자리 ({px}, {py}) 높이 {pz:.2f}")
else:
    fs = [p for p in glob.glob(os.path.join(ROOT, "models", "국가유산", "15114611_*", "**", "*"), recursive=True) if p.lower().endswith(".obj")]
    if not fs: raise SystemExit("자료 없음 → python3 실사3D/국가유산_받기.py 15114611")
    d = os.path.dirname(fs[0])
    for f in os.listdir(d):                                                   # MTL·JPG 대소문자 링크
        st, ex = os.path.splitext(f)
        for nm in (st + ex.lower(),):
            if nm != f and not os.path.exists(os.path.join(d, nm)): os.symlink(f, os.path.join(d, nm))
    bpy.ops.wm.obj_import(filepath=fs[0]); bld = [o for o in bpy.data.objects if o not in chars and o.type == "MESH"][0]
    SPOT = [float(v) for v in opt("--자리", "6.4,-11.5,3.34").split(",")]; bld.location = (-SPOT[0], -SPOT[1], -SPOT[2])
    for m in bld.data.materials:                                              # 반들거림 없이
        b_ = m.node_tree.nodes.get("Principled BSDF")
        if b_: b_.inputs["Roughness"].default_value = 0.75; b_.inputs["Specular IOR Level"].default_value = 0.2
    # 연못 물
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, float(opt("--물높이", "1.15")) - SPOT[2])); wt = bpy.context.object
    wm = bpy.data.materials.new("물"); wm.use_nodes = True; pb = wm.node_tree.nodes["Principled BSDF"]; pb.inputs["Base Color"].default_value = (0.02, 0.05, 0.035, 1); pb.inputs["Roughness"].default_value = 0.06
    nz = wm.node_tree.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 900; bm = wm.node_tree.nodes.new("ShaderNodeBump"); bm.inputs["Strength"].default_value = 0.08
    wm.node_tree.links.new(nz.outputs[0], bm.inputs["Height"]); wm.node_tree.links.new(bm.outputs[0], pb.inputs["Normal"]); wt.data.materials.append(wm)
# 머리: 색 + 바람
hair = bpy.data.objects.get("LongHair")
if hair:
    hm = bpy.data.materials.new("보라머리"); hm.use_nodes = True; hn = hm.node_tree; hn.nodes.clear(); ho = hn.nodes.new("ShaderNodeOutputMaterial"); h = hn.nodes.new("ShaderNodeBsdfHairPrincipled")
    h.parametrization = "ABSORPTION"; h.inputs["Absorption Coefficient"].default_value = [float(v) for v in opt("--머리흡수", "0.85,2.4,0.45").split(",")]
    h.inputs["Roughness"].default_value = 0.25; h.inputs["Radial Roughness"].default_value = 0.35
    if "Random Color" in h.inputs: h.inputs["Random Color"].default_value = 0.18
    hn.links.new(h.outputs[0], ho.inputs["Surface"]); hair.data.materials.clear(); hair.data.materials.append(hm)
    wx, wy = [float(v) for v in opt("--바람", "0.06,0.015").split(",")]
    if abs(wx) + abs(wy) > 0:
        bpy.context.view_layer.update(); hc = hair.data; n = len(hc.curves); NP = len(hc.points) // n
        P = np.zeros(n * NP * 3, np.float32); hc.attributes["position"].data.foreach_get("vector", P); P = P.reshape(n, NP, 3).astype(np.float64)
        R = hair.matrix_world.to_3x3().normalized().inverted(); wl = np.array(R @ V((wx, wy, 0))); up = np.array(R @ V((0, 0, 1))); sdv = np.array(R @ V((-wy, wx, 0)))
        rng = np.random.default_rng(11); seg = np.linalg.norm(np.diff(P, axis=1), axis=2); L = np.concatenate([np.zeros((n, 1)), np.cumsum(seg, 1)], 1); Lt = L[:, -1:]
        free = np.clip((L - 0.07) / 0.22, 0, 1) ** 1.5 * np.clip(Lt / 0.25, 0.25, 1.2)      # 뿌리 7cm 는 두피에 붙어 그대로, 길수록 많이 날림
        g = rng.uniform(0.55, 1.35, (n, 1)); ph = rng.uniform(0, 6.28, (n, 1)); big = (rng.random((n, 1)) < 0.06) * rng.uniform(0.6, 1.4, (n, 1))   # 몇 올은 크게 날림
        P += wl * (free * (g + big))[:, :, None] + up * (free ** 2 * 0.35 * np.hypot(wx, wy) * (g + 2 * big))[:, :, None] + sdv * (free * 0.25 * np.sin(ph + L * 22))[:, :, None]
        hc.attributes["position"].data.foreach_set("vector", P.reshape(-1).astype(np.float32)); hc.update_tag(); print(f"바람 머리: {n}올, 끝 밀림 약 {np.hypot(wx, wy) * 100:.0f}cm")
# 피부 실감·혈색
if opt("--모델", "여자아나운서1") != "없음":
    _ns = {}; exec(open(os.path.join(ROOT, "실사3D", "피부실감.py"), encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], _ns)
    _ns["apply_all"](os.path.join(ROOT, "models", "glb", opt("--모델", "여자아나운서1") + ".glb"), mats={m for o in chars if o.type == "MESH" and o.name.startswith("버스킹.") for m in o.data.materials if m})
# 연주 순간 자세(사용자 2026-12-13 '바이올린 잡는 왼손, 오른손 위치교정필요'): 자세.blend 는 쉬는 자세라 왼손이 스크롤을 쥐고 오른손이 활대를 주먹 쥠 →
#   바이올린_움직임.py 로 곡의 한 순간(운지: 손가락 끝을 줄 위에, 활손: 손가락을 활대에 얹음, 활 긋기·몸 흔들림)을 입혀 찍음. --연주시각 0 이면 끔
if opt("--연주시각", "6.0") != "0":
    if "--활" not in a: a += ["--활", os.path.join(ROOT, "실사3D", "영화당바이올린", "활.json")]
    _mp = os.path.join(ROOT, "실사3D", "바이올린_움직임.py"); _M = {"__file__": _mp}; exec(open(_mp, encoding="utf-8").read(), _M)
    MOVE = _M["setup"](sc, opt); MOVE(float(opt("--연주시각", "6.0"))); bpy.context.view_layer.update(); print("연주 순간 자세:", opt("--연주시각", "6.0"), "초")
else: MOVE = None
# 뒷배경 사진(사용자 2026-12-13 '배경느낌' — 안개 낀 바위산): 누각만들기.py 와 같은 둥근 막(반지름 240m, 270°) + 안개 띠 세 겹, 무대 땅은 반지름 --터 m 원으로 줄임
BGP = opt("--배경사진", "")
if BGP:
    import bmesh
    import random; random.seed(5); gz = 0.0
    for o in list(bpy.data.objects):                                      # 평평한 풀밭 대신 바위 봉우리 꼭대기(가장자리는 절벽으로 꺾여 안개 속으로)
        if o.type == "MESH" and o.name.startswith("땅"): gz = o.matrix_world.translation.z; o.hide_render = True; o.hide_viewport = True
    TR = float(opt("--터", "9")); bm = bmesh.new(); SEG = 96
    prof = [(r, 0.0) for r in (0.0, 2.5, 5.0, 7.0)] + [(TR, -0.15), (TR + 1.2, -0.9), (TR + 2.5, -3.0), (TR + 4.0, -8.0), (TR + 6.0, -18.0), (TR + 8.0, -40.0)]
    rows = []
    for j, (r, z) in enumerate(prof):
        row = []
        for i in range(SEG if r > 0 else 1):
            t = 2 * math.pi * i / SEG; jit = 1.0 + (0.18 * math.sin(3 * t + 1.3) + 0.10 * math.sin(7 * t + 0.4) + 0.06 * random.uniform(-1, 1)) * (1 if j >= 4 else 0.3)
            zz = z * (1.0 + 0.25 * math.sin(5 * t + 2.0)) + (random.uniform(-0.12, 0.12) if 0 < j < 4 else 0)
            row.append(bm.verts.new((r * jit * math.cos(t), r * jit * math.sin(t), gz + zz)))
        rows.append(row)
    for j in range(1, len(rows)):
        A, B = rows[j - 1], rows[j]
        for i in range(SEG):
            if len(A) == 1: bm.faces.new((A[0], B[i], B[(i + 1) % SEG]))
            else: bm.faces.new((A[i], B[i], B[(i + 1) % SEG], A[(i + 1) % SEG]))
    me = bpy.data.meshes.new("봉우리"); bm.to_mesh(me); bm.free(); pk = bpy.data.objects.new("봉우리", me); sc.collection.objects.link(pk)
    for f_ in me.polygons: f_.use_smooth = True
    rm = bpy.data.materials.new("바위"); rm.use_nodes = True; N, L = rm.node_tree.nodes, rm.node_tree.links; b_ = N["Principled BSDF"]
    TXD = os.path.join(ROOT, "models", "polyhaven", "_tex", "aerial_rocks_02")      # Poly Haven aerial_rocks_02 (CC0)
    tcr = N.new("ShaderNodeTexCoord"); mpr = N.new("ShaderNodeMapping"); mpr.inputs["Scale"].default_value = (0.8, 0.8, 0.8); L.new(tcr.outputs["Object"], mpr.inputs[0])
    def _img(k, col):
        n_ = N.new("ShaderNodeTexImage"); n_.image = bpy.data.images.load(os.path.join(TXD, k + ".jpg")); n_.projection = "BOX"; n_.projection_blend = 0.3
        if not col: n_.image.colorspace_settings.name = "Non-Color"
        L.new(mpr.outputs[0], n_.inputs[0]); return n_
    dif = _img("Diffuse", True)
    def _mixc(fac, a_, b_c):                                              # 색 섞기(Mix 노드 색 칸은 번호로: 6·7 → 결과 2)
        n_ = N.new("ShaderNodeMix"); n_.data_type = "RGBA"
        if isinstance(fac, float): n_.inputs[0].default_value = fac
        else: L.new(fac, n_.inputs[0])
        for k_, v_ in ((6, a_), (7, b_c)):
            if isinstance(v_, tuple): n_.inputs[k_].default_value = v_
            else: L.new(v_, n_.inputs[k_])
        return n_.outputs[2]
    def _nz(scale, detail=6):
        n_ = N.new("ShaderNodeTexNoise"); n_.inputs["Scale"].default_value = scale; n_.inputs["Detail"].default_value = detail; L.new(tcr.outputs["Object"], n_.inputs["Vector"]); return n_.outputs["Fac"]
    def _rng(v, a0, a1, b0=0.0, b1=1.0):
        n_ = N.new("ShaderNodeMapRange"); n_.inputs["From Min"].default_value = a0; n_.inputs["From Max"].default_value = a1; n_.inputs["To Min"].default_value = b0; n_.inputs["To Max"].default_value = b1; L.new(v, n_.inputs["Value"]); return n_.outputs[0]
    # 무늬 반복 깨기(사용자 2026-12-13 '바위 무늬 반복 안 보이게 자연스럽게'): 크기·각도가 다른 두 번째 뿌림을 큰 얼룩으로 섞고, 아주 큰 밝기 얼룩을 곱함
    mp2 = N.new("ShaderNodeMapping"); mp2.inputs["Scale"].default_value = (0.31, 0.31, 0.31); mp2.inputs["Rotation"].default_value = (0, 0, 0.65); mp2.inputs["Location"].default_value = (3.7, 1.9, 0); L.new(tcr.outputs["Object"], mp2.inputs[0])
    dif2 = N.new("ShaderNodeTexImage"); dif2.image = bpy.data.images.load(os.path.join(TXD, "Diffuse.jpg")); dif2.projection = "BOX"; dif2.projection_blend = 0.3; L.new(mp2.outputs[0], dif2.inputs[0])
    dmix = _mixc(_rng(_nz(0.12, 4), 0.42, 0.58), dif.outputs[0], dif2.outputs[0])
    hsv = N.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = 0.6; hsv.inputs["Value"].default_value = 0.7; L.new(dmix, hsv.inputs["Color"])
    big = N.new("ShaderNodeMix"); big.data_type = "RGBA"; big.blend_type = "MULTIPLY"; L.new(_rng(_nz(0.05, 3), 0.35, 0.65, 0.0, 1.0), big.inputs[0]); L.new(hsv.outputs[0], big.inputs[6]); big.inputs[7].default_value = (0.62, 0.6, 0.58, 1)
    moss = _mixc(_rng(_nz(0.6, 8), 0.56, 0.68, 0.0, 0.8), big.outputs[2], (0.03, 0.05, 0.02, 1))      # 짙은 초록 이끼 얼룩
    # 눈: 평평한 윗면에 얼룩덜룩(사용자 2026-12-13 '눈으로 부분적으로 덮는게 나음') — 비탈·절벽엔 덜, 바위 결(밝기)에 따라 가장자리가 들쭉날쭉. 끄기 --눈 0
    SNOW = float(opt("--눈", "0.8")); rough_ = _img("Rough", False).outputs[0]
    if SNOW > 0:
        gm_ = N.new("ShaderNodeNewGeometry"); sz = N.new("ShaderNodeSeparateXYZ"); L.new(gm_.outputs["Normal"], sz.inputs[0])
        flat = _rng(sz.outputs[2], 0.80, 0.97)
        bw = N.new("ShaderNodeRGBToBW"); L.new(dif.outputs[0], bw.inputs[0])
        pat = N.new("ShaderNodeMath"); pat.operation = "ADD"; L.new(_nz(0.35, 10), pat.inputs[0]); bwm = N.new("ShaderNodeMath"); bwm.operation = "MULTIPLY"; L.new(bw.outputs[0], bwm.inputs[0]); bwm.inputs[1].default_value = 0.35; L.new(bwm.outputs[0], pat.inputs[1])
        th = 0.78 - 0.30 * SNOW; sm = _rng(pat.outputs[0], th, th + 0.06)
        sf = N.new("ShaderNodeMath"); sf.operation = "MULTIPLY"; L.new(sm, sf.inputs[0]); L.new(flat, sf.inputs[1])
        base_c = _mixc(sf.outputs[0], moss, (0.82, 0.85, 0.9, 1))
        rmx = N.new("ShaderNodeMix"); rmx.data_type = "FLOAT"; L.new(sf.outputs[0], rmx.inputs[0]); L.new(rough_, rmx.inputs[2]); rmx.inputs[3].default_value = 0.55; rough_ = rmx.outputs[0]
    else: base_c = moss
    L.new(base_c, b_.inputs["Base Color"])
    L.new(rough_, b_.inputs["Roughness"])
    nmp = N.new("ShaderNodeNormalMap"); L.new(_img("nor_gl", False).outputs[0], nmp.inputs["Color"]); L.new(nmp.outputs[0], b_.inputs["Normal"]); me.materials.append(rm)
    def _nodes(m): return m.node_tree.nodes, m.node_tree.links
    def ring(name, r, z0, z1, a0, a1, seg, cy=0.0):
        bm = bmesh.new(); uv = bm.loops.layers.uv.new(); cols = []
        for i in range(seg + 1):
            t = a0 + (a1 - a0) * i / seg; x, y = r * math.cos(t), cy + r * math.sin(t)
            cols.append((bm.verts.new((x, y, z0)), bm.verts.new((x, y, z1)), i / seg))
        for (a_, b_, u0), (c_, d_, u1) in zip(cols, cols[1:]):
            f = bm.faces.new((c_, a_, b_, d_))
            for lp, (uu, vv) in zip(f.loops, ((u1, 0), (u0, 0), (u0, 1), (u1, 1))): lp[uv].uv = (uu, vv)
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
        for k in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"): setattr(ob, k, False)
        return ob
    def cam_only(m, shader_out):
        N, L = _nodes(m); out = N["Material Output"]; N.remove(N["Principled BSDF"])
        lp = N.new("ShaderNodeLightPath"); tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
        L.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(shader_out, mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
    img = bpy.data.images.load(os.path.abspath(BGP)); asp = img.size[0] / img.size[1]
    RB = 240.0; hgt = RB * math.radians(90) / asp; zb0 = float(opt("--배경높이", "0.0")) - 0.41 * hgt
    mb = bpy.data.materials.new("뒷배경_사진"); mb.use_nodes = True; N, L = _nodes(mb)
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = float(opt("--배경밝기", "1.0"))
    tu = N.new("ShaderNodeTexCoord"); mpb = N.new("ShaderNodeMapping"); mpb.inputs["Scale"].default_value = (3.0, 1, 1); mpb.inputs["Location"].default_value = (-1.0, 0, 0)
    ti = N.new("ShaderNodeTexImage"); ti.image = img; ti.extension = "MIRROR"
    L.new(tu.outputs["UV"], mpb.inputs[0]); L.new(mpb.outputs[0], ti.inputs[0]); L.new(ti.outputs[0], em.inputs[0])
    spb = N.new("ShaderNodeSeparateXYZ"); L.new(tu.outputs["UV"], spb.inputs[0])
    fd = N.new("ShaderNodeMapRange"); fd.interpolation_type = "SMOOTHSTEP"; fd.inputs["From Min"].default_value = 0.72; fd.inputs["From Max"].default_value = 0.97
    L.new(spb.outputs[1], fd.inputs["Value"]); trb = N.new("ShaderNodeBsdfTransparent"); mxb = N.new("ShaderNodeMixShader")
    L.new(fd.outputs[0], mxb.inputs[0]); L.new(em.outputs[0], mxb.inputs[1]); L.new(trb.outputs[0], mxb.inputs[2]); cam_only(mb, mxb.outputs[0])
    ring("뒷배경", RB, zb0, zb0 + hgt, math.radians(90 + 135), math.radians(90 - 135), 180).data.materials.append(mb)
    # 구름 바다 바닥(2026-12-13 취한정 광고: 드론이 높이 떠 내려다보면 둥근 막 아래로 흰 하늘이 보이고 막 아랫단이 하얀 줄로 보였음) → 막 아랫단 높이에 원판, 회색 구름 무늬, 카메라에만
    bpy.ops.mesh.primitive_circle_add(vertices=180, radius=RB + 5, fill_type="NGON", location=(0, 0, zb0 + 0.5)); cs = bpy.context.object; cs.name = "구름바다"
    for k_ in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"): setattr(cs, k_, False)
    mc = bpy.data.materials.new("구름바다"); mc.use_nodes = True; N, L = _nodes(mc)
    tc = N.new("ShaderNodeTexCoord"); nzc = N.new("ShaderNodeTexNoise"); nzc.inputs["Scale"].default_value = 0.012; nzc.inputs["Detail"].default_value = 8; nzc.inputs["Roughness"].default_value = 0.6
    L.new(tc.outputs["Object"], nzc.inputs["Vector"])
    rc = N.new("ShaderNodeMapRange"); rc.inputs["From Min"].default_value = 0.35; rc.inputs["From Max"].default_value = 0.65; L.new(nzc.outputs["Fac"], rc.inputs["Value"])
    mxc = N.new("ShaderNodeMix"); mxc.data_type = "RGBA"; L.new(rc.outputs[0], mxc.inputs[0])
    mxc.inputs[6].default_value = (0.36, 0.38, 0.39, 1); mxc.inputs[7].default_value = (0.66, 0.68, 0.69, 1)
    emc = N.new("ShaderNodeEmission"); L.new(mxc.outputs[2], emc.inputs["Color"]); emc.inputs["Strength"].default_value = float(opt("--배경밝기", "1.0"))
    cam_only(mc, emc.outputs[0]); cs.data.materials.append(mc)
    # 안개띠는 아래로 구름 바다 바닥까지 늘임(2026-12-13 취한정 광고: 드론이 높이 뜨면 띠 아래 끝이 하얀 줄로 보였음) — 짙기는 높이(z)로 재서 원래 높이 안은 예전과 같고, 그 아래는 가장 짙게
    for k, (r, z0, z1, dens) in ([] if opt("--안개", "1") == "0" else enumerate(((float(opt("--터", "9")) + 6, gz - 30, gz - 0.6, 0.95), (85, -30, 30, 0.85), (140, -50, 45, 0.7)))):
        mm = bpy.data.materials.new(f"안개{k}"); mm.use_nodes = True; N, L = _nodes(mm)
        tu = N.new("ShaderNodeTexCoord"); sp_ = N.new("ShaderNodeSeparateXYZ"); L.new(tu.outputs["Object"], sp_.inputs[0])
        vz = N.new("ShaderNodeMapRange"); vz.clamp = True; vz.inputs["From Min"].default_value = z0; vz.inputs["From Max"].default_value = z1; L.new(sp_.outputs[2], vz.inputs["Value"])
        gp = N.new("ShaderNodeMath"); gp.operation = "SUBTRACT"; gp.inputs[0].default_value = 1.0; L.new(vz.outputs[0], gp.inputs[1])
        pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; L.new(gp.outputs[0], pw.inputs[0]); pw.inputs[1].default_value = 1.6
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.035; nz.inputs["Detail"].default_value = 6; L.new(tu.outputs["Object"], nz.inputs["Vector"])
        nr = N.new("ShaderNodeMapRange"); nr.inputs["From Min"].default_value = 0.3; nr.inputs["From Max"].default_value = 0.7; nr.inputs["To Min"].default_value = 0.35; L.new(nz.outputs["Fac"], nr.inputs["Value"])
        al = N.new("ShaderNodeMath"); al.operation = "MULTIPLY"; L.new(pw.outputs[0], al.inputs[0]); L.new(nr.outputs[0], al.inputs[1])
        al2 = N.new("ShaderNodeMath"); al2.operation = "MULTIPLY"; L.new(al.outputs[0], al2.inputs[0]); al2.inputs[1].default_value = dens
        emm = N.new("ShaderNodeEmission"); emm.inputs["Color"].default_value = (0.70, 0.72, 0.73, 1); emm.inputs["Strength"].default_value = 1.0
        trm = N.new("ShaderNodeBsdfTransparent"); mxm = N.new("ShaderNodeMixShader")
        L.new(al2.outputs[0], mxm.inputs[0]); L.new(trm.outputs[0], mxm.inputs[1]); L.new(emm.outputs[0], mxm.inputs[2]); cam_only(mm, mxm.outputs[0])
        ring(f"안개띠{k}", r, min(z0, zb0 + 0.6), z1, 0, 2 * math.pi, 160).data.materials.append(mm)
    print("뒷배경 사진:", os.path.basename(BGP))
cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4.0
# ── 영상 모드(사용자 2026-12-13 '촬영 컷 구성 짜서 영상을 제작해줘'): --컷 <컷.json> --장폴더 <폴더> [--시작장 0 --끝장 N] → 장마다 카메라(컷 사이 보간)·연주 순간 자세(MOVE(장/fps))로 찍어 <폴더>/%04d.png, 있는 장은 건너뜀
#    컷.json: {"fps":24,"길이":19.5,"컷":[{"시작":0,"끝":2.7,"부터":[x,y,z,tx,ty,tz,렌즈],"까지":[...],"움직임":"부드럽게|빠르게천천히|일정"} 또는 {"시작","끝","궤도":{"반지름":r,"높이":[z0,z1],"각":[a0,a1](도, 0 = 정면 -Y, + = 인물 왼쪽 +X),"표적":[x,y,z],"렌즈":[l0,l1]},"움직임":...}]}
if opt("--컷", ""):
    CJ = json.load(open(opt("--컷", ""), encoding="utf-8")); FPS = CJ.get("fps", 24); NFR = int(round(CJ["길이"] * FPS))
    FD = os.path.abspath(opt("--장폴더", outp + "_장")); os.makedirs(FD, exist_ok=True)
    def ease(u, kind):
        u = max(0.0, min(1.0, u))
        if kind == "빠르게천천히": return 1 - (1 - u) ** 3
        if kind == "일정": return u
        return u * u * (3 - 2 * u)
    def cam_at(t):
        cs = CJ["컷"]; c_ = next((c for c in cs if c["시작"] <= t < c["끝"]), cs[-1]); u = ease((t - c_["시작"]) / max(1e-6, c_["끝"] - c_["시작"]), c_.get("움직임", "부드럽게"))
        if "궤도" in c_:
            g = c_["궤도"]; an = math.radians(g["각"][0] + (g["각"][1] - g["각"][0]) * u); hz = g["높이"]; hz = hz[0] + (hz[1] - hz[0]) * u if isinstance(hz, list) else hz
            r_ = g["반지름"]; r_ = r_[0] + (r_[1] - r_[0]) * u if isinstance(r_, list) else r_
            ln_ = g["렌즈"]; ln_ = ln_[0] + (ln_[1] - ln_[0]) * u if isinstance(ln_, list) else ln_
            return V((r_ * math.sin(an), -r_ * math.cos(an), hz)), V(g["표적"]), ln_
        A_, B_ = c_["부터"], c_["까지"]; q = [A_[k] + (B_[k] - A_[k]) * u for k in range(7)]
        return V(q[:3]), V(q[3:6]), q[6]
    import json as _j
    S0 = int(opt("--시작장", "0")); E0 = min(NFR - 1, int(opt("--끝장", str(NFR - 1))))
    FR = [int(x) for x in opt("--장목록", "").split(",") if x] or range(S0, E0 + 1)   # --장목록 0,64,... = 시험으로 몇 장만
    for f in FR:
        fp = os.path.join(FD, "%04d.png" % f)
        if os.path.exists(fp): continue
        t = f / FPS; P_, T_, ln = cam_at(t)
        if MOVE: MOVE(t)
        bpy.context.view_layer.update()
        cam.location = P_; cam.rotation_euler = (T_ - P_).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = ln; cam.data.dof.focus_distance = (P_ - V((0, 0, 1.35))).length
        sc.render.filepath = fp; bpy.ops.render.render(write_still=True); print("장", f, flush=True)
    print("영상 장 끝", S0, E0); raise SystemExit(0)
for i, c in enumerate(opt("--카메라", "0.6,-4.4,1.35,0,0,1.22,50;5.5,-13,1.6,0,2.5,2.2,28").split(";")):
    vs_ = [float(v) for v in c.split(",")]; x, y, z, tx, ty, tz, ln = vs_[:7]
    if len(vs_) > 7 and MOVE: MOVE(vs_[7]); bpy.context.view_layer.update(); print("  이 샷의 연주 시각", vs_[7], "초")   # 8번째 값 = 곡의 몇 초 순간(샷마다 다르게)
    cam.location = (x, y, z); cam.rotation_euler = (V((tx, ty, tz)) - V((x, y, z))).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = ln; cam.data.dof.focus_distance = (V((x, y, z)) - V((0, 0, 1.4))).length
    sc.render.filepath = f"{outp}_{i}.png"; bpy.ops.render.render(write_still=True); print("찍음", sc.render.filepath)
