# -*- coding: utf-8 -*-
"""연못 정자 무대(실사3D/연못정자/연못정자_가벼움.blend — 부용정·애련정·숲 언덕·새벽 물안개·바닥조명)에 자세 잡은 인물을 세워 찍는 샘플샷
   (사용자 2026-12-10 '연못 정자 무대로 옮겨서 찍어줘' — 부용정 연못 쪽 난간 마루, 바이올린, 산들바람 → '두번째 위치'(연못 건너 전경) · '첫번째 조명' = 조절 전 원래 새벽 조명(마루조명만 0.3배)이 기본값, 밝은 조명 A 는 배경목록.md 에)
   무대 파일을 열고(하늘·안개·조명 그대로) 자세.blend 의 인물·악기를 불러와 자리에 세움. 머리색·바람·피부 실감은 부용정샷.py 와 같음
   자리: 기본 = 부용정 연못 쪽 툇마루 가운데(실측 좌표 6.4,-11.5,3.34 를 무대 좌표로 옮김, 연못(+Y)을 봄). 카메라 좌표는 인물 기준(인물 앞 = -y, 발밑 = 0)
   사용: .bpy_venv/bin/python -I 실사3D/연못정자_인물샷.py -- <자세.blend> <결과 앞이름> [--모델 여자아나운서1] [--자리 지붕 --지붕자리 0,-1.5 (정자 마루 자리에서 x,y m)] [--바람 0.06,0.015] [--뜬머리 물속|무중력 --물살 0.25,0 (앞→뒤, 옆) --뜬세기 1] [--머리흡수 0.85,2.4,0.45]
         [--카메라 "x,y,z,tx,ty,tz,lens;..."] [--얼굴빛 260 --얼굴빛자리 1.6,-3.2,2.3 --얼굴빛크기 1.6] [--빛배 "마루조명_부용정=0.3,물조명=0.35"] [--하늘배 1.0] [--물안개 0 --물안개높이 1.8 (0 이면 끔)] [--새벽안개 0] [--노을하늘 1 (0 이면 원래 하늘) --노을높이 0,0.07,0.15,0.30 --은하수 1.0 --은하빛 0] [--은하사진 2 (0 이면 손으로 만든 별) --은하중심 0.1,0.26 --은하기울기 25 --은하대비 1.6 --은하채도 1.2] [--노출 0] [--크기 960x540] [--샘플 32]"""
import bpy, sys, os, math, numpy as np
from mathutils import Vector as V, Matrix
a = sys.argv[sys.argv.index("--") + 1:]; pose, outp = os.path.abspath(a[0]), os.path.abspath(a[1])
def opt(k, d): return a[a.index(k) + 1] if k in a else d
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGE = opt("--무대", "연못")                                             # 연못(부용정·애련정) | 인정전(창덕궁 인정전 앞마당, 사용자 2026-12-12 '다른 배경' → '인정전 앞마당')
_SF = {"연못": ("연못정자", "연못정자_가벼움.blend"), "인정전": ("인정전마당", "인정전마당_가벼움.blend")}[STAGE]
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "실사3D", *_SF)); sc = bpy.context.scene
# 인정전 앞마당 자리: 이름 → (x, y, 도는 각도) — 인물 정면은 M 좌표 -y. 서행각 = 마당 남쪽 열린 회랑 마루(높이 0.22, 마당(+y)을 봄), 월대 = 인정전 앞 돌 기단(마당·인정문(-x)을 봄)
IJ_SPOTS = {"서행각": (1.75, -31.6, math.pi), "월대": (44.0, 0.0, -math.pi / 2)}
def _ij_spot(name):
    x, y, r = IJ_SPOTS[name]; bpy.context.view_layer.update()
    h = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), V((x, y, 2.0)), V((0, 0, -1)))   # 2m 에서 쏨(4m 면 회랑 지붕에 맞음)
    return V((x, y, h[1].z if h[0] else 0.0)), r
sc.cycles.samples = int(opt("--샘플", "32")); sc.cycles.use_denoising = True; sc.cycles.device = "CPU"
W_, H_ = (int(x) for x in opt("--크기", "960x540").split("x")); sc.render.resolution_x, sc.render.resolution_y = W_, H_; sc.render.resolution_percentage = 100
sc.view_settings.exposure += float(opt("--노출", "0"))
if STAGE == "연못":
    bld = bpy.data.objects["부용정"]                                           # 정자 건물 그물 (마루조명_부용정_… 같은 등기구가 아님)
    bb = [bld.matrix_world @ V(c) for c in bld.bound_box]; mn = V([min(b[i] for b in bb) for i in range(3)]); mx = V([max(b[i] for b in bb) for i in range(3)])
    T = V((mx.x, mn.y, mn.z)); spot = V((T.x - 6.4, T.y + 11.5, T.z + 3.34))                      # 실측 모델을 180° 돌려 놓은 무대 → (x,y) 뒤집힘
    bpy.context.view_layer.update(); hit = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), spot + V((0, 0, 0.9)), V((0, 0, -1)))
    if hit[0]: spot.z = hit[1].z
    if opt("--자리", "마루") == "애련정": pass
    elif opt("--자리", "마루") == "지붕":                                     # 부용정 지붕 위(사용자 2026-12-11 '지붕위'): 연못 쪽으로 튀어나온 앞 지붕의 용마루(앞뒤로 뻗은 꼭대기 줄)에 세움 — 정자 그물에만 위에서 빛을 쏴 높이를 잼(물안개 상자는 건너뜀)
        _dx, _dy = (float(v) for v in opt("--지붕자리", "0,-1.5").split(",")); _Mi = bld.matrix_world.inverted()
        _h = bld.ray_cast(_Mi @ V((spot.x + _dx, spot.y + _dy, mx.z + 3)), (_Mi.to_3x3() @ V((0, 0, -1))).normalized())
        if _h[0]: spot = V((spot.x + _dx, spot.y + _dy, (bld.matrix_world @ _h[1]).z + float(opt("--지붕발", "0.02"))))
    elif opt("--마루자리", ""):                                            # 마루 위 다른 자리(사용자 2026-12-12 '바닥으로 또는 난간으로'): 기본 마루 자리에서 x,y m 옮겨 그 자리 바닥 높이를 다시 잼 (예: 0.9,-0.4 = 앞 난간 옆 모서리)
        _dx, _dy = (float(v) for v in opt("--마루자리", "0,0").split(",")); _p = V((spot.x + _dx, spot.y + _dy, spot.z))
        _Mi = bld.matrix_world.inverted(); _h = bld.ray_cast(_Mi @ (_p + V((0, 0, 0.9))), (_Mi.to_3x3() @ V((0, 0, -1))).normalized())   # 정자 그물에만 쏨(장면 전체에 쏘면 마루를 지나 물에 닿았음)
        spot = V((_p.x, _p.y, (bld.matrix_world @ _h[1]).z if _h[0] else _p.z))
    def _ae_spot(dx=0.0, dy=0.0):                                            # 애련정 마루 자리: 마루 가운데에서 연못(-Y) 쪽 난간 앞
        _ae = bpy.data.objects["애련정"]; _ab = [_ae.matrix_world @ V(c) for c in _ae.bound_box]
        _ax = (min(b[0] for b in _ab) + max(b[0] for b in _ab)) / 2; _ay = min(b[1] for b in _ab) + float(opt("--애련정깊이", "2.6"))   # 마루 = 앞 난간(축 최소 y + 1.8) 뒤 0.8m
        _p = V((_ax + dx, _ay + dy, 3.0)); _Mi = _ae.matrix_world.inverted()
        _h = _ae.ray_cast(_Mi @ _p, (_Mi.to_3x3() @ V((0, 0, -1))).normalized())
        _hz = (_ae.matrix_world @ _h[1]).z if _h[0] else 0.61
        if _hz > 2.0: _h = _ae.ray_cast(_Mi @ V((_p.x, _p.y, 2.0)), (_Mi.to_3x3() @ V((0, 0, -1))).normalized()); _hz = (_ae.matrix_world @ _h[1]).z if _h[0] else 0.61
        return V((_p.x, _p.y, _hz))
    SPOT_BU = spot.copy()                                                     # 부용정 기본 마루 자리(건너편 인물용)
    if opt("--자리", "마루") == "애련정":                                       # 건너편 애련정 마루(사용자 2026-12-12 '다른 시간대로 애련정에서 다른 모델로'): 연못을 봄
        spot = _ae_spot(*(float(v) for v in opt("--애련정자리", "0,0").split(",")))
    print("부용정", bld.name, "범위", [round(v, 1) for v in mn], [round(v, 1) for v in mx], "→ 마루 자리", [round(v, 2) for v in spot])
else:
    spot, ROT = _ij_spot(opt("--자리", "서행각")); SPOT_BU = None
    print("인정전 앞마당 자리", opt("--자리", "서행각"), [round(v, 2) for v in spot])
with bpy.data.libraries.load(pose, link=False) as (_s, _d): _d.objects = list(_s.objects)
par = bpy.data.objects.new("인물자리", None); sc.collection.objects.link(par); chars = []
for o in _d.objects:
    if o is None: continue
    if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o); continue
    sc.collection.objects.link(o); chars.append(o)
    if o.parent is None: o.parent = par
par.rotation_euler = (0, 0, (0.0 if opt("--자리", "마루") == "애련정" else math.pi) if STAGE == "연못" else ROT); par.location = spot; bpy.context.view_layer.update(); M = par.matrix_world.copy()
if "--걸터앉기" in a:                                                   # 난간에 걸터앉기(사용자 2026-12-12 '난간에 걸터앉는게 낫겠어'): 연못 쪽 난간 윗대에 엉덩이를 얹고 다리는 난간 밖 연못 위로 내려뜨림
    #   허벅지 = 앞(연못 쪽)으로 거의 수평, 정강이 = 아래로. 골반 체중 옮김(--온몸)은 끔(발이 땅에 없음), 허리·상체 물결은 그대로. 카메라 기준 M 은 마루 자리 그대로
    if "--온몸" not in a: a += ["--온몸", "0"]
    _ar = next(o for o in chars if o.type == "ARMATURE"); _pb = _ar.pose.bones; _R3 = M.to_3x3()
    def _aim(nm, d):
        bpy.context.view_layer.update(); b_ = _pb[nm]; W3 = _ar.matrix_world.to_3x3()
        cur = (W3 @ (b_.tail - b_.head)).normalized(); q_ = cur.rotation_difference((_R3 @ V(d)).normalized())
        m_ = b_.matrix.copy(); R_ = W3.inverted() @ q_.to_matrix() @ W3; b_.matrix = Matrix.Translation(m_.translation) @ (R_ @ m_.to_3x3()).to_4x4()
    _th, _sh = (float(v) for v in opt("--앉기다리", "0.08,0.15").split(","))   # 허벅지 아래로 기울기, 정강이 뒤로(난간 쪽) 기울기
    for sd, sg in (("L", 1), ("R", -1)):
        _aim(f"upperleg01.{sd}", (sg * 0.10, -1, -_th)); _aim(f"upperleg02.{sd}", (sg * 0.10, -1, -_th))
        _aim(f"lowerleg01.{sd}", (sg * 0.03, _sh, -1)); _aim(f"lowerleg02.{sd}", (sg * 0.03, _sh, -1))
    bpy.context.view_layer.update()
    _hip = M.inverted() @ (_ar.matrix_world @ ((_pb["upperleg01.L"].head + _pb["upperleg01.R"].head) / 2))
    _ry, _rz = (float(v) for v in opt("--난간자리", "0.40,0.38").split(","))   # 마루 자리에서 난간 윗대까지 (연못 쪽 m, 높이 m) — 부용정 실측
    _bt = float(opt("--엉덩이두께", "0.10"))                                # 엉덩관절 ~ 앉는 면
    _d = V((0, -_ry - _hip.y + float(opt("--앉기앞", "0.02")), _rz + _bt - _hip.z))   # M 좌표(앞 = -y)로 사람을 옮김
    par.location = par.location + _R3 @ _d; bpy.context.view_layer.update()
    print(f"걸터앉기: 엉덩관절 {_hip.z:.2f}m → 난간 위 {_rz + _bt:.2f}m, 앞으로 {-_d.y:.2f}m")
hair = bpy.data.objects.get("LongHair")
if hair:
    hm = bpy.data.materials.new("보라머리"); hm.use_nodes = True; hn = hm.node_tree; hn.nodes.clear(); ho = hn.nodes.new("ShaderNodeOutputMaterial"); h = hn.nodes.new("ShaderNodeBsdfHairPrincipled")
    h.parametrization = "ABSORPTION"; h.inputs["Absorption Coefficient"].default_value = [float(v) for v in opt("--머리흡수", "0.85,2.4,0.45").split(",")]
    h.inputs["Roughness"].default_value = float(opt("--머리거칠기", "0.25")); h.inputs["Radial Roughness"].default_value = 0.35; h.inputs["IOR"].default_value = float(opt("--머리반사", "1.55")) if "IOR" in h.inputs else 0; h.inputs["Coat"].default_value = 0 if "Coat" in h.inputs else 0
    if "Random Color" in h.inputs: h.inputs["Random Color"].default_value = 0.18
    if "--머리원래" not in a: hn.links.new(h.outputs[0], ho.inputs["Surface"]); hair.data.materials.clear(); hair.data.materials.append(hm)   # --머리원래: 모델 편집기에서 정한 머리색 그대로(7번 검정 등)
    if opt("--머리밑색", ""):                                             # 두피 덮개(머리밑·머리밑_보충) 색을 가닥 색에 맞춤 — 가닥 색을 --머리흡수 로 바꾸면 덮개만 원래 색(2번은 파랑)으로 남아 정수리에 비침
        _mc = [float(v) for v in opt("--머리밑색", "").split(",")]
        for o_ in bpy.data.objects:
            if o_.type == "MESH" and o_.name.startswith("머리밑"):
                for m_ in o_.data.materials:
                    for b_ in [x for x in m_.node_tree.nodes if x.type == "BSDF_PRINCIPLED"]:
                        for l_ in list(b_.inputs["Base Color"].links): m_.node_tree.links.remove(l_)
                        b_.inputs["Base Color"].default_value = (*_mc, 1)
    wx, wy = [float(v) for v in opt("--바람", "0.06,0.015").split(",")]
    FLOAT = opt("--뜬머리", "")                                           # 물속·무중력에 뜬 머리(사용자 2026-12-11 '머리카락은 수중상태로 물살이 모델정면에서 뒤쪽으로 느리게 흘러가듯') — 바람 대신 긴머리.float_hair
    if FLOAT:
        wx = wy = 0.0; _hp = os.path.join(ROOT, "실사3D", "긴머리.py"); HM = {"__file__": _hp}; exec(open(_hp, encoding="utf-8").read(), HM)
        _cf, _cb = [float(v) for v in opt("--물살", "0.25,0.0").split(",")]   # 앞→뒤 세기, 옆 세기(m) — 인물 기준(인물 앞 = 세상 +Y 이므로 앞→뒤 = -Y)
        FCUR = M.to_3x3() @ V((_cb, _cf, 0.0)); FAMT = float(opt("--뜬세기", "1.0"))
        def float_at(T):
            bpy.context.view_layer.update(); k_ = 1 + 0.15 * math.sin(T * 0.35)          # 물살 세기가 아주 천천히 오르내림
            HM["float_hair"](hair, t=T, mode=FLOAT, amt=FAMT, current=tuple(FCUR * k_))
        float_at(0.0); print(f"뜬머리: {FLOAT} 물살 {tuple(round(x, 2) for x in FCUR)}")
    if abs(wx) + abs(wy) > 0:
        hc = hair.data; n = len(hc.curves); NP = len(hc.points) // n
        P = np.zeros(n * NP * 3, np.float32); hc.attributes["position"].data.foreach_get("vector", P); P = P.reshape(n, NP, 3).astype(np.float64)
        R = hair.matrix_world.to_3x3().normalized().inverted() @ M.to_3x3(); wl = np.array(R @ V((wx, wy, 0))); up = np.array(R @ V((0, 0, 1))); sdv = np.array(R @ V((-wy, wx, 0)))
        rng = np.random.default_rng(11); seg = np.linalg.norm(np.diff(P, axis=1), axis=2); L = np.concatenate([np.zeros((n, 1)), np.cumsum(seg, 1)], 1); Lt = L[:, -1:]
        free = np.clip((L - 0.07) / 0.22, 0, 1) ** 1.5 * np.clip(Lt / 0.25, 0.25, 1.2)
        g = rng.uniform(0.55, 1.35, (n, 1)); ph = rng.uniform(0, 6.28, (n, 1)); big = (rng.random((n, 1)) < 0.03) * rng.uniform(0.4, 0.9, (n, 1))
        if opt("--가닥빼기", ""):                                          # 깜빡이는 가닥 빼기(사용자 2026-12-10 '여기부분 깜빡거림'): 번호 목록 파일의 가닥을 뿌리 한 점으로 접어 안 보이게
            _kx = np.loadtxt(opt("--가닥빼기", ""), dtype=int, ndmin=1); P[_kx] = P[_kx, :1]; print(f"가닥 뺌: {len(_kx)}올")
        HW0 = P.copy(); HWa = wl * (free * (g + big))[:, :, None] + up * (free ** 2 * 0.35 * np.hypot(wx, wy) * (g + 2 * big))[:, :, None]; HWs = sdv * (free * 0.25 * np.hypot(wx, wy) / 0.06 * 0.06 * np.sin(ph + L * 9))[:, :, None]
        if opt("--가닥빼기", ""): HWa[_kx] = 0; HWs[_kx] = 0
        P = HW0 + HWa + HWs; HWph = ph; HWL = L
        HW2 = None
        if opt("--머리채움", ""):                                          # 성긴 관자놀이 메우기(사용자 2026-12-10 '여기부분 깜빡거림' — 가닥 사이로 피부가 비쳐 깜빡임): 그 곳 가닥을 복사해 1~3mm 옆에 하나 더
            _fi = np.loadtxt(opt("--머리채움", ""), dtype=int, ndmin=1); h2 = hair.copy(); h2.data = hair.data.copy(); h2.name = "LongHair채움"
            for _c in hair.users_collection: _c.objects.link(h2)
            _r2 = np.random.default_rng(5); OFF = np.zeros((n, 1, 3)); _dir = _r2.normal(size=(len(_fi), 1, 3)); _dir /= np.linalg.norm(_dir, axis=2, keepdims=True)
            OFF[_fi] = _dir * _r2.uniform(0.001, 0.003, (len(_fi), 1, 1)) / max(1e-9, hair.matrix_world.to_scale()[0])
            MSK = np.zeros((n, 1, 1)); MSK[_fi] = 1; HW2 = (h2, OFF, MSK)
            P2 = (P + OFF) * MSK + P[:, :1] * (1 - MSK); h2.data.attributes["position"].data.foreach_set("vector", P2.reshape(-1).astype(np.float32)); h2.data.update_tag(); print(f"머리 채움: {len(_fi)}올")
        hc.attributes["position"].data.foreach_set("vector", P.reshape(-1).astype(np.float32)); hc.update_tag(); print(f"바람 머리: {n}올")
if opt("--모델", "여자아나운서1") != "없음":
    _ns = {}; exec(open(os.path.join(ROOT, "실사3D", "피부실감.py"), encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], _ns)
    _ns["apply_all"](os.path.join(ROOT, "models", "glb", opt("--모델", "여자아나운서1") + ".glb"), mats={m for o in chars if o.type == "MESH" and o.name.startswith("버스킹.") for m in o.data.materials if m}, blush=float(opt("--핏기", "1.0")), strength=float(opt("--피부결", "1.0")))   # --핏기: 볼·코끝·입꼬리 혈색 배율(사용자 2026-12-12 '피부는 핏기있게' → 1.6)
LMUL = dict(kv.split("=") for kv in opt("--빛배", "마루조명_부용정=0.3").split(",") if kv)   # 무대 조명 세기 배율(이름 앞부분=배율): 마루조명(인물 옷이 분홍빛), 물조명(돌기둥 밑이 하얗게 탐), 바닥조명, 해
for o_ in bpy.data.objects:
    if o_.type == "LIGHT":
        for k_, v_ in LMUL.items():
            if o_.name.startswith(k_): o_.data.energy *= float(v_)
if opt("--피부그림", ""):                                                  # 립스틱 칠한 피부 그림으로 바꿈(사용자 2026-12-11 '립스틱 선홍색 얇게' — 실사3D/립스틱.py 로 칠함)
    _sk = bpy.data.images.load(os.path.abspath(opt("--피부그림", ""))); _sn = 0
    for o_ in bpy.data.objects:
        if o_.type != "MESH" or not o_.name.endswith(".body"): continue
        def _sw(nt):
            global _sn
            for n_ in nt.nodes:
                if n_.type == "TEX_IMAGE" and n_.image and (n_.name == "DiffuseTexture" or "_피부" in n_.image.name or "diffuse" in n_.image.name.lower()): n_.image = _sk; _sn += 1   # 피부실감이 묶음을 풀면 노드 이름이 바뀜 → 그림 이름으로도 찾음
                elif n_.type == "GROUP" and n_.node_tree: _sw(n_.node_tree)
        for m_ in o_.data.materials:
            if m_ and m_.use_nodes: _sw(m_.node_tree)
    print("피부 그림 바꿈", _sn)
if opt("--옷색", ""):                                                      # 옷 색 바꾸기(사용자 2026-12-11 '옷 색상 머리색상도 밤하늘 대비 좀 잘 보이게'): r,g,b[,금속성] — 이름에 --옷이름(기본 dress)이 든 옷
    _oc = [float(v) for v in opt("--옷색", "").split(",")]; _on = 0
    for o_ in bpy.data.objects:
        if o_.type != "MESH" or opt("--옷이름", "dress") not in o_.name.lower(): continue
        for m_ in o_.data.materials:
            if not m_ or not m_.use_nodes: continue
            for b_ in [x for x in m_.node_tree.nodes if x.type == "BSDF_PRINCIPLED"]:
                for l_ in list(b_.inputs["Base Color"].links): m_.node_tree.links.remove(l_)
                b_.inputs["Base Color"].default_value = (*_oc[:3], 1); b_.inputs["Roughness"].default_value = float(opt("--옷광택", "0.35"))
                if len(_oc) > 3: b_.inputs["Metallic"].default_value = _oc[3]
                if "Sheen Weight" in b_.inputs: b_.inputs["Sheen Weight"].default_value = 0.5
                _on += 1
    print("옷색 바꾼 재질", _on)
if "--악기실감" in a:                                                     # 인형 같지 않게(사용자 2026-12-12 '배경과 어울리게 인형표시나지않게'): 주황 플라스틱처럼 보이던 바이올린 → 짙은 니스칠 나무(겉칠 광택)
    for m_ in bpy.data.materials:
        if not m_.name.startswith("바이올린나무") or not m_.use_nodes: continue
        for n_ in m_.node_tree.nodes:
            if n_.type == "VALTORGB": n_.color_ramp.elements[0].color = (0.07, 0.018, 0.008, 1); n_.color_ramp.elements[1].color = (0.24, 0.065, 0.02, 1)
            if n_.type == "BSDF_PRINCIPLED":
                n_.inputs["Roughness"].default_value = 0.3
                if "Coat Weight" in n_.inputs: n_.inputs["Coat Weight"].default_value = 0.6; n_.inputs["Coat Roughness"].default_value = 0.06
    print("악기 실감: 짙은 니스칠 나무")
if opt("--판머리광택", ""):                                                # 덩어리(판) 머리가 플라스틱처럼 번들거림(8번 땋은 머리) → 거칠게, 반사 낮춤
    _hr = float(opt("--판머리광택", "")); _nh = 0
    for o_ in chars:
        if o_.type == "MESH" and any(k_ in o_.name.lower() for k_ in ("hair", "braid", "bob", "ponytail", "bun")):
            for m_ in o_.data.materials:
                for b_ in [x for x in (m_.node_tree.nodes if m_ and m_.use_nodes else []) if x.type == "BSDF_PRINCIPLED"]:
                    b_.inputs["Roughness"].default_value = _hr
                    if "Specular IOR Level" in b_.inputs: b_.inputs["Specular IOR Level"].default_value = 0.25
                    _nh += 1
    print(f"판머리 광택 {_hr}: 재질 {_nh}개")
if hair and opt("--머리빛빼기", "마루조명") != "없음":                    # 마루조명이 머리에 띠 모양으로 반사돼 클로즈업에서 깜빡임(사용자 2026-12-10 '여기부분 깜빡거림') → 그 조명만 머리카락에 안 닿게(라이트 링킹)
    _hc = bpy.data.collections.new("머리빼기"); _hc.objects.link(hair)
    for _co in _hc.collection_objects: _co.light_linking.link_state = "EXCLUDE"
    _nl = 0
    for o_ in bpy.data.objects:
        if o_.type == "LIGHT" and any(o_.name.startswith(k_) for k_ in opt("--머리빛빼기", "마루조명").split(",")): o_.light_linking.receiver_collection = _hc; _nl += 1
    print(f"머리에서 뺀 조명: {_nl}개")
if "--낮" in a:                                                         # 낮 시간대(사용자 2026-12-12 '낮시간대'): 무대의 새벽 하늘을 맑은 낮 하늘로, 해를 높이, 바닥·마루·물 조명은 끔, 노을·은하수 하늘 안 씀
    if "--노을하늘" not in a: a += ["--노을하늘", "0"]
    _el, _az = (float(v) for v in opt("--해", "40,200").split(","))      # 해 높이°, 방위°(0 = +X, 90 = +Y) — 200 = 남서쪽 → 애련정 앞면이 밝음
    for _n in sc.world.node_tree.nodes:
        if _n.type == "TEX_SKY":
            _n.sun_elevation = math.radians(_el); _n.sun_rotation = math.radians(_az - 90)
            for _k, _v in (("air_density", 1.0), ("dust_density", 1.0)):
                if hasattr(_n, _k): setattr(_n, _k, _v)
    _bgn = sc.world.node_tree.nodes.get("Background")
    if _bgn: _bgn.inputs["Strength"].default_value = float(opt("--낮하늘", "0.3"))
    _sun = bpy.data.objects.get("해")
    if _sun:
        _sun.data.energy = float(opt("--해세기", "3.0")); _sun.data.color = (1.0, 0.97, 0.92); _sun.data.angle = math.radians(1.0)
        _sd = V((math.cos(math.radians(_el)) * math.cos(math.radians(_az)), math.cos(math.radians(_el)) * math.sin(math.radians(_az)), math.sin(math.radians(_el))))
        _sun.rotation_euler = (-_sd).to_track_quat("-Z", "Y").to_euler()
    _off = 0
    for _o in bpy.data.objects:
        if _o.type == "LIGHT" and _o.name.startswith(("마루조명", "바닥조명", "물조명")): _o.hide_render = True; _off += 1
    print(f"낮: 해 {_el}°/{_az}°, 무대 조명 {_off}개 끔")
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
if opt("--건너편", ""):                                                   # 연못 건너편 정자에 다른 인물(사용자 2026-12-12 '반대쪽에는 다른모델이 있고 번갈아가면서 촬영'): 자세 그대로 서 있음(멀리 보이는 용)
    with bpy.data.libraries.load(os.path.abspath(opt("--건너편", "")), link=False) as (_s2, _d2): _d2.objects = list(_s2.objects)
    par2 = bpy.data.objects.new("건너편자리", None); sc.collection.objects.link(par2); _n2 = 0
    for o in _d2.objects:
        if o is None: continue
        if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o); continue
        sc.collection.objects.link(o); _n2 += 1
        if o.parent is None: o.parent = par2
    if STAGE == "연못":
        _ae2 = opt("--자리", "마루") != "애련정"
        par2.location = _ae_spot() if _ae2 else SPOT_BU; par2.rotation_euler = (0, 0, 0.0 if _ae2 else math.pi); _n2nm = "애련정" if _ae2 else "부용정"
    else:                                                                  # 인정전: 서행각 ↔ 월대 (--건너편자리 로 바꿈)
        _n2nm = opt("--건너편자리", "월대" if opt("--자리", "서행각") == "서행각" else "서행각"); _l2, _r2 = _ij_spot(_n2nm)
        par2.location = _l2; par2.rotation_euler = (0, 0, _r2)
    bpy.context.view_layer.update(); print(f"건너편 인물: {_n2nm} {[round(v, 2) for v in par2.location]} ({_n2}개)")
cam = bpy.data.objects.new("인물카메라", bpy.data.cameras.new("인물카메라")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4.0; cam.data.clip_end = 2000
if opt("--손크기", ""):                                                    # 손 작고 가늘게: --손크기 전체,굵기 (별빛산책 영상만 0.8,0.75 — 기본은 쓰지 않음, 사용자 2026-12-12 "손가락은 기본사이즈로 다음부터")
    _hs, _hw = (float(v) for v in (opt("--손크기", "") + ",0.85").split(",")[:2]); _ha = next((o for o in chars if o.type == "ARMATURE"), None)
    if _ha:
        for _sd in ("L", "R"):
            if f"wrist.{_sd}" in _ha.pose.bones: _ha.pose.bones[f"wrist.{_sd}"].scale = (_hs, _hs, _hs)
            for _pb in _ha.pose.bones:
                if _pb.name.startswith("finger") and _pb.name.endswith("." + _sd):
                    _ha.data.bones[_pb.name].inherit_scale = "ALIGNED"; _pb.scale = (_hw, 1.0, _hw)   # 손가락 굵기만 줄임(길이는 그대로) — 굽혀도 비틀리지 않게 축 맞춰 물려받음
        bpy.context.view_layer.update(); print(f"손 크기 {_hs}, 손가락 굵기 {_hw}")
VID = opt("--영상", "")                                                   # 연주 영상(사용자 2026-12-10 '추천 구성으로 찍어줘'): --영상 <컷.json> --활 <곡_활.json> --초 42
if VID:
    import json
    CUTS = json.load(open(VID, encoding="utf-8")); DUR = float(opt("--초", str(CUTS[-1]["끝"]))); FPS = 24; NF = int(round(DUR * FPS))
    _mp = os.path.join(ROOT, "실사3D", "바이올린_움직임.py"); _M = {"__file__": _mp}; exec(open(_mp, encoding="utf-8").read(), _M); MOVE = _M["setup"](sc, opt)
    def ease(x): return x * x * (3 - 2 * x)
    def path(P, k):                                                        # 점 셋 이상이면 부드러운 곡선
        P = [V(p) for p in P]
        if len(P) <= 2: return P[0].lerp(P[-1], k)
        n_ = len(P) - 1; f_ = min(n_ - 1e-6, max(0.0, k * n_)); i_ = int(f_); u = f_ - i_
        p0, p1, p2, p3 = P[max(0, i_ - 1)], P[i_], P[i_ + 1], P[min(n_, i_ + 2)]
        return 0.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
    def camat(T):
        s0 = 0.0
        for c in CUTS:
            if T <= c["끝"] or c is CUTS[-1]:
                x = min(1.0, max(0.0, (T - s0) / max(1e-6, c["끝"] - s0))); k = 1 - (1 - x) ** float(c.get("감속", 3)) if c.get("움직임") == "빠르게천천히" else 0.5 * x + 0.5 * ease(x)   # 빠르게 다가가 천천히(사용자 2026-12-12): 처음에 크게 움직이고 점점 느려짐   # 컷 안에서 멈추지 않고 계속 움직임
                L_ = c.get("렌즈", [35, 35]); return path(c["위치"], k), path(c["보기"], k), L_[0] + (L_[-1] - L_[0]) * k, c.get("조리개", 4.0)
            s0 = c["끝"]
    FACE = V((0, 0, float(opt("--초점높이", "1.55"))))                       # 눈 높이(예전 1.45 = 턱이라 눈이 살짝 흐렸음)
    _arm = next((o for o in chars if o.type == "ARMATURE"), None)          # 키 맞춤(사용자 2026-12-11 '버스트샷 얼굴이 엉망'): 컷은 머리 높이 1.51m 모델(예전 1번)에 맞춰 짬 → 키 큰 모델(2번 1.64m)은 카메라가 얼굴 밑에서 올려다봄
    if _arm and "head" in _arm.pose.bones and opt("--키맞춤", "1") != "0":
        _hz = (M.inverted() @ (_arm.matrix_world @ _arm.pose.bones["head"].head)).z; _dz = _hz - 1.51
        for c in CUTS:
            for k_ in ("위치", "보기"): c[k_] = [[p_[0], p_[1], p_[2] + _dz] for p_ in c[k_]]
        FACE.z += _dz; print(f"키 맞춤: 머리 높이 {_hz:.2f}m → 컷 높이 {_dz:+.2f}m")
    def frame(T, fp):
        MOVE(T)
        if hair and opt("--뜬머리", ""): float_at(T)
        if hair and "HW0" in globals():                                      # 산들바람: 바람 세기가 천천히 오르내리고 가닥마다 조금씩 늦게 흔들림
            gust = 1 + 0.28 * math.sin(T * 0.9) + 0.12 * math.sin(T * 2.3 + 1)
            sw = (1 + 0.3 * np.sin(T * 2.6 + HWph - HWL * 6))[:, :, None]
            P_ = HW0 + HWa * gust * sw + HWs * (1 + 0.6 * math.sin(T * 1.7))
            hair.data.attributes["position"].data.foreach_set("vector", P_.reshape(-1).astype(np.float32)); hair.data.update_tag()
            if HW2: _h2, _O, _Mk = HW2; _P2 = (P_ + _O) * _Mk + P_[:, :1] * (1 - _Mk); _h2.data.attributes["position"].data.foreach_set("vector", _P2.reshape(-1).astype(np.float32)); _h2.data.update_tag()
        loc, tgt, ln, fs = camat(T); place(cam, tuple(loc), tuple(tgt)); cam.data.lens = ln; cam.data.dof.aperture_fstop = fs
        if opt("--가닥보기", ""):                                          # 화면 상자(x0,y0,x1,y1 픽셀, 위가 0) 안을 지나는 가닥 번호를 파일로
            from bpy_extras.object_utils import world_to_camera_view as _w2c
            bpy.context.view_layer.update(); x0, y0, x1, y1 = [float(v) for v in opt("--가닥보기", "").split(",")]
            Pw = np.zeros(len(hair.data.points) * 3, np.float32); hair.data.attributes["position"].data.foreach_get("vector", Pw); Pw = Pw.reshape(-1, 3)
            Mw = np.array(hair.matrix_world); Pw = Pw @ Mw[:3, :3].T + Mw[:3, 3]; NPp = len(hair.data.points) // len(hair.data.curves)
            hit = np.zeros(len(Pw), bool)
            for k_ in range(len(Pw)):
                c_ = _w2c(sc, cam, V(Pw[k_].tolist())); px, py = c_.x * W_, (1 - c_.y) * H_
                hit[k_] = x0 <= px <= x1 and y0 <= py <= y1
            cnt = hit.reshape(-1, NPp).sum(1); idx = np.nonzero(cnt >= 2)[0]
            np.savetxt(f"{outp}_가닥.txt", idx, fmt="%d"); print(f"상자 안 가닥 {len(idx)}올 → {outp}_가닥.txt", flush=True)
        cam.data.dof.focus_distance = (M @ FACE - M @ loc).length
        sc.render.filepath = fp; bpy.ops.render.render(write_still=True); print(f"장 T={T:.2f}초 렌즈 {ln:.0f}", flush=True)
    if opt("--손재기", ""):                                              # 왼손 방향을 시간마다 잼(그림 없이) — 손이 뒤집히는 순간 찾기
        a_ = _arm; pb_ = a_.pose.bones; MW_ = a_.matrix_world; prev = None
        vio = next((o for o in sc.objects if o.type == "MESH" and "바이올린" in o.name and o.parent is None), None) or next((o for o in sc.objects if "바이올린" in o.name), None)
        for i in range(0, int(float(opt("--초", "42")) * 24), int(opt("--손재기", "6"))):
            T = i / 24; MOVE(T); bpy.context.view_layer.update()
            w = MW_ @ pb_["wrist.L"].head; k2 = MW_ @ pb_["finger2-1.L"].head; k5 = MW_ @ pb_["finger5-1.L"].head
            n = (k2 - w).cross(k5 - k2).normalized()                         # 손바닥 쪽 방향(손등 반대)
            R = vio.matrix_world.to_3x3().inverted() if vio else Matrix.Identity(3); nl = (R @ n).normalized()
            tw = math.degrees(pb_["lowerarm02.L"].rotation_quaternion.to_swing_twist("Y")[1]) if pb_["lowerarm02.L"].rotation_mode == "QUATERNION" else 0
            jump = math.degrees(nl.angle(prev)) if prev is not None else 0; prev = nl
            print(f"손 T={T:6.2f} 손바닥(바이올린 기준) {nl.x:+.2f},{nl.y:+.2f},{nl.z:+.2f}  위로{n.z:+.2f}  아래팔비틀기 {tw:+5.0f}°  변화 {jump:4.0f}°", flush=True)
        print("끝"); sys.exit(0)
    if opt("--시험", ""):
        for x in opt("--시험", "").split(","): frame(float(x), f"{outp}_시험_{float(x):05.2f}.png")
    else:
        os.makedirs(outp, exist_ok=True)
        for i in range(int(opt("--시작장", "0")), min(int(opt("--끝장", str(NF - 1))), NF - 1) + 1):
            fp = os.path.join(outp, f"{i:04d}.png")
            if not os.path.exists(fp): frame(i / FPS, fp)
    print("끝"); sys.exit(0)
for i, c in enumerate(opt("--카메라", "4,-20,0.4,0,0,2.2,35").split(";")):
    x, y, z, tx, ty, tz, ln = [float(v) for v in c.split(",")]; place(cam, (x, y, z), (tx, ty, tz)); cam.data.lens = ln; cam.data.dof.focus_distance = (V((x, y, z)) - V((0, 0, 1.4))).length
    sc.render.filepath = f"{outp}_{i}.png"; bpy.ops.render.render(write_still=True); print("찍음", sc.render.filepath)
