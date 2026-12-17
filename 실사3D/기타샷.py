"""GLB 인물이 서서 어쿠스틱 기타를 메고 치는 정지 샷 (블렌더 Cycles, 그래픽카드 없이) — 사용자 2026-11-29 '기타 치는 샷을 만들어줘' (참고 그림: 정장, 기타 몸통은 허리 앞, 오른손은 울림구멍, 왼손은 지판)
   기타는 블렌더로 직접 만듦(오리지널): 드레드넛 몸통(가문비 앞판·로즈우드 옆판), 울림구멍·로제트, 픽가드, 브리지·새들·핀, 지판·프렛·자개 점, 너트, 헤드·줄감개, 줄 6개, 가죽 끈
   팔은 손목 목표점 + 팔꿈치 방향으로 두 마디 IK(직접 계산), 손은 손가락 방향·손바닥 방향을 맞추고 손가락 굽힘
   사용: .bpy_venv/bin/python -I 실사3D/기타샷.py <인물.glb> <결과폴더> [--크기 1080x1440] [--샘플 48] [--키 1.62] [--샷 전신,상반신] [--의상 3(아이보리 트위드)] [--손목꺾임 30]
         두 사람 합주: --영상 ... --카메라옆 ±0.8 --카메라뒤 5 --렌즈 50 --카메라봄 0.98 (사람마다 따로 찍어 합침)
         영상: --영상 [--초 4] [--시작장 0 --끝장 96] [--오른손 스트로크|아르페지오] [--기타색 나무|선버스트|블랙|와인|코아|스팀펑크|피아노블랙|라벤더|민트|크림|피치|하늘|레몬|핑크|#16진수] [--끈색 EFE6D2] [--긁기 2.0(초당 왕복)] [--음 5(아르페지오 초당 음)] → 폴더/f0000.png …"""
import bpy, sys, os, math, mathutils
V = mathutils.Vector
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
glb, folder = a[0], a[1]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
# 기본 무대 조명 (사용자 2026-11-30 '이 조명을 기본 무대 조명으로', '기본에 등대 조명 같은 것은 제외'): --조명 기본무대 = 무대 + 광고식 조명(윤곽 스트립·헤어라이트) + 렘브란트 각도 주광 + 밤
#   따로 준 값이 있으면 그 값이 먼저 (예: --등대 8)
# 기본 영상 촬영 = 영화처럼 + 50mm f1.8 (사용자 2026-11-30 '영상 촬영 기법은 영화처럼 50mm f1.8 렌즈도 기본으로'): --영상 인데 구도·카메라를 따로 안 주면
#   --구도 영화(음악 마디마다 장면을 바꿔 다가가기·돌기·올려다보기·손·얼굴) + --렌즈 50 + --조리개 1.8(얼굴에 초점, 배경 흐림). 여러 사람 합성처럼 카메라를 정한 경우는 그대로
if "--영상" in a and "--구도" not in a and not any(k_ in a for k_ in ("--카메라뒤", "--카메라옆", "--카메라이동", "--카메라높이")):
    a += ["--구도", "영화"]
if "--영상" in a and "--구도" in a and a[a.index("--구도") + 1] == "영화":
    if "--렌즈" not in a: a += ["--렌즈", "50"]
    if "--조리개" not in a: a += ["--조리개", "1.8"]
if "--무대" in a and a[a.index("--무대") + 1] in ("무대1", "안뜰밤", "우주돔", "환상숲", "절벽오솔길", "해안도로"):   # 사용자 2026-12-13 '11번부터 28번까지는 삭제' — 이 무대 파일은 지웠음(깃 기록엔 남음)
    sys.exit("이 무대는 삭제됨(2026-12-13): " + a[a.index("--무대") + 1] + " — 남은 무대는 실사3D/배경목록.md")
if "--무대" in a and a[a.index("--무대") + 1] == "무대1":     # 무대1 = 우주 안뜰 공연 무대 (사용자 2026-12-06 '이것은 무대1 으로 저장') — 안뜰밤 + 우주 분위기 + 전자기타, 스튜디오 빛 없음
    a[a.index("--무대") + 1] = "안뜰밤"
    for k_, v_ in (("--분위기", "우주"), ("--조명", "없음"), ("--기타종류", "전자")):
        if k_ not in a: a += [k_, v_]
if "--조명" in a and a[a.index("--조명") + 1] == "기본무대":
    a[a.index("--조명") + 1] = "무대"
    for k_, v_ in (("--광고조명", None), ("--렘브란트주광", None), ("--밤", None)):   # 등대 역광 같은 효과는 기본에서 뺌(사용자 2026-11-30) — 필요하면 --등대 6 을 따로
        if k_ not in a: a += [k_] + ([v_] if v_ is not None else [])
W_, H_ = (int(x) for x in opt("--크기", "1080x1440").split("x")); SPP = int(opt("--샘플", "48")); HEIGHT = float(opt("--키", "1.62"))
SHOTS = opt("--샷", "전신,상반신").split(",")
OUTP = "스케이트보드" if opt("--악기", "기타") == "스케이트보드" else "기타"   # 결과 파일 이름 앞부분 (사용자 2026-12-01 "스케이트보드샷으로 저장해야" — 다른 악기는 예전대로 기타_ : 그 이름을 쓰는 작업이 있음)
# ── 장면 ──
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SPP; sc.cycles.use_denoising = opt("--노이즈제거", "1") != "0"
if opt("--노이즈제거", "1") == "약하게":                                            # 머리카락 결을 덜 뭉개게 (기본 노이즈 제거는 가는 가닥을 찰흙처럼 뭉갰음)
    sc.cycles.use_denoising = True; sc.cycles.denoising_input_passes = "RGB"; sc.cycles.denoising_prefilter = "NONE"
sc.render.resolution_x, sc.render.resolution_y = W_, H_; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes["Background"].inputs[0].default_value = (0.012, 0.016, 0.035, 1); wd.node_tree.nodes["Background"].inputs[1].default_value = 1.0
# 가을 숲 배경 (사용자 2026-11-29 '가을 풍경 벤치 샹송', '서서히 움직이는 배경'): Poly Haven 360° 사진(CC0)을 세상 전체로 — 카메라엔 고화질 사진, 빛은 HDR
#   --가을 <장소>(기본 autumn_crossing, models/polyhaven/_hdri/ 에 받아 둠) --배경방향 0.5 --세상빛 0.8 --배경돌기 0.6(초당 도, 서서히 돎) --낙엽 80(떨어지는 잎 수)
BGMAP = None; GPROJ = None; FLOOR_BL = [None]
if "--가을" in a:
    _hd = opt("--배경폴더", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", "polyhaven", "_hdri")); PL = opt("--가을", "autumn_crossing")   # 나눠 찍는 세션용: 깃에 올린 배경 폴더 (실사3D/샹송/배경)
    nt_w = wd.node_tree; nt_w.nodes.clear(); tc_ = nt_w.nodes.new("ShaderNodeTexCoord"); BGMAP = nt_w.nodes.new("ShaderNodeMapping"); nt_w.links.new(tc_.outputs["Generated"], BGMAP.inputs["Vector"])
    BG0 = math.radians((float(opt("--배경방향", "0.5")) - 0.75) * 360); BGMAP.inputs["Rotation"].default_value = (0, 0, BG0)
    ec = nt_w.nodes.new("ShaderNodeTexEnvironment"); ec.image = bpy.data.images.load(os.path.join(_hd, f"{PL}.jpg"))
    el = nt_w.nodes.new("ShaderNodeTexEnvironment"); el.image = bpy.data.images.load(os.path.join(_hd, f"{PL}_1k.hdr"))
    for e_ in (ec, el): nt_w.links.new(BGMAP.outputs["Vector"], e_.inputs["Vector"])
    bc = nt_w.nodes.new("ShaderNodeBackground"); bl = nt_w.nodes.new("ShaderNodeBackground"); bl.inputs["Strength"].default_value = float(opt("--세상빛", "0.6" if opt("--조명", "") == "가을" else "1.4"))
    # 저녁 무렵 (사용자 2026-11-29 '저녁 무렵 시간대'): 사진·빛을 어둡고 노을빛(주황)으로 — --저녁 0(낮)~1(해 질 녘)
    EV = float(opt("--저녁", "0.7"))
    for src_, dst_ in ((ec, bc), (el, bl)):
        mm = nt_w.nodes.new("ShaderNodeMix"); mm.data_type = "RGBA"; mm.blend_type = "MULTIPLY"; mm.inputs["Factor"].default_value = 1.0
        mm.inputs[7].default_value = (1 - 0.35 * EV, 1 - 0.55 * EV, 1 - 0.72 * EV, 1)
        nt_w.links.new(src_.outputs["Color"], mm.inputs[6]); nt_w.links.new(mm.outputs[2], dst_.inputs["Color"])
    lp_ = nt_w.nodes.new("ShaderNodeLightPath"); mx_ = nt_w.nodes.new("ShaderNodeMixShader"); out_ = nt_w.nodes.new("ShaderNodeOutputWorld")
    nt_w.links.new(lp_.outputs["Is Camera Ray"], mx_.inputs["Fac"]); nt_w.links.new(bl.outputs[0], mx_.inputs[1]); nt_w.links.new(bc.outputs[0], mx_.inputs[2]); nt_w.links.new(mx_.outputs[0], out_.inputs["Surface"])
    sc.view_settings.look = "AgX - Base Contrast"
    GPROJ = None
    if opt("--바닥투영", "1.7") != "0" and "--무대" not in a:   # 블렌더 무대(--무대)를 쓰면 사진 바닥·그림자 판 없음
        # 바닥에 사진 투영 (2026-11-29 나눠 찍던 세션: '인물이 자물쇠 난간 위에 떠 보임' — 360° 사진은 무한히 먼 벽이라 발밑 바닥이 맞지 않았음)
        #   넓은 둥근 바닥(반지름 30m)에 '사진을 찍은 높이(--바닥투영 m)에서 그 점을 본 방향'의 사진 색을 입힘 → 발이 사진 속 바닥(타일)에 닿음, 그림자도 받음
        HC = float(opt("--바닥투영", "1.7"))
        bpy.ops.mesh.primitive_circle_add(vertices=96, radius=30, fill_type="NGON", location=(0, 0, 0)); gd = bpy.context.object; gd.name = "Plane"
        gm = bpy.data.materials.new("사진바닥"); gm.use_nodes = True; gn = gm.node_tree; gn.nodes.clear()
        geo_ = gn.nodes.new("ShaderNodeNewGeometry"); sub_ = gn.nodes.new("ShaderNodeVectorMath"); sub_.operation = "SUBTRACT"; sub_.inputs[1].default_value = (0, 0, HC)
        GPROJ = gn.nodes.new("ShaderNodeMapping"); GPROJ.vector_type = "VECTOR"; GPROJ.inputs["Rotation"].default_value = (0, 0, BG0)
        et = gn.nodes.new("ShaderNodeTexEnvironment"); et.image = ec.image
        tint = gn.nodes.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.inputs["Factor"].default_value = 1.0
        tint.inputs[7].default_value = (1 - 0.35 * EV, 1 - 0.55 * EV, 1 - 0.72 * EV, 1)
        dg_ = gn.nodes.new("ShaderNodeMix"); dg_.data_type = "RGBA"; dg_.blend_type = "MULTIPLY"; dg_.inputs["Factor"].default_value = 1.0
        dg_.inputs[7].default_value = (float(opt("--바닥받는빛", "0.45")),) * 3 + (1,)          # 조명을 받는 정도 (크면 둥근 바닥만 밝게 떠 보였음)
        emi = gn.nodes.new("ShaderNodeEmission"); dif = gn.nodes.new("ShaderNodeBsdfDiffuse"); add_ = gn.nodes.new("ShaderNodeAddShader"); outm = gn.nodes.new("ShaderNodeOutputMaterial")
        emi.inputs["Strength"].default_value = float(opt("--바닥빛", "0.3"))
        for o_, i_ in ((geo_.outputs["Position"], sub_.inputs[0]), (sub_.outputs["Vector"], GPROJ.inputs["Vector"]), (GPROJ.outputs["Vector"], et.inputs["Vector"]),
                       (et.outputs["Color"], tint.inputs[6]), (tint.outputs[2], emi.inputs["Color"]), (tint.outputs[2], dg_.inputs[6]), (dg_.outputs[2], dif.inputs["Color"]),
                       (emi.outputs[0], add_.inputs[0]), (dif.outputs[0], add_.inputs[1])): gn.links.new(o_, i_)
        # 가장자리는 투명하게 녹여 뒤의 360° 사진으로 이어짐 (멀리까지 투영하면 난간·기둥이 바닥에 깨진 그림처럼 늘어졌음)
        GR = float(opt("--바닥반지름", "1.9")); ln_ = gn.nodes.new("ShaderNodeVectorMath"); ln_.operation = "LENGTH"   # 2.6 은 뒤쪽 난간·벤치 아랫부분을 덮고 기둥이 바닥에 늘어져 보였음(나눠 찍은 세션 검수)
        xy_ = gn.nodes.new("ShaderNodeVectorMath"); xy_.operation = "MULTIPLY"; xy_.inputs[1].default_value = (1, 1, 0)
        mr_ = gn.nodes.new("ShaderNodeMapRange"); mr_.inputs["From Min"].default_value = GR - 0.9; mr_.inputs["From Max"].default_value = GR; mr_.interpolation_type = "SMOOTHSTEP"
        trn = gn.nodes.new("ShaderNodeBsdfTransparent"); mxm = gn.nodes.new("ShaderNodeMixShader")
        for o_, i_ in ((geo_.outputs["Position"], xy_.inputs[0]), (xy_.outputs["Vector"], ln_.inputs[0]), (ln_.outputs["Value"], mr_.inputs["Value"]), (mr_.outputs["Result"], mxm.inputs["Fac"]),
                       (add_.outputs[0], mxm.inputs[1]), (trn.outputs[0], mxm.inputs[2]), (mxm.outputs[0], outm.inputs["Surface"])): gn.links.new(o_, i_)
        gd.data.materials.append(gm)
    elif "--무대" not in a:
        bpy.ops.mesh.primitive_circle_add(vertices=48, radius=1.3, fill_type="NGON", location=(0, 0, 0)); bpy.context.object.name = "Plane"; bpy.context.object.is_shadow_catcher = True   # 발밑 그림자만 받는 둥근 판 (큰 판은 화면 아래 절반을 어둡게 했음)
bpy.ops.import_scene.gltf(filepath=glb)
objs = [o for o in sc.objects if o.name != "Plane"]; arm = next(o for o in objs if o.type == "ARMATURE")
for o in objs:
    if o.name.startswith("Icosphere"): o.hide_render = True
# 피부 실감: 여자아나운서1·4 는 항상 적용(사용자 결정 2026-12-01 '메인에 피부실감 아나운서1,4 에 항상 적용', 끄는 옵션 없음) — 다른 모델은 피부실감.py 의 AUTO_MODELS 밖이라 원래 피부 — 실사3D/피부실감.py
if True:
    _ns = {}; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "피부실감.py"), encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], _ns)
    _ns["apply_all"](os.path.abspath(glb), mats={m for o in objs if o.type == "MESH" for m in o.data.materials if m}, strength=float(opt("--피부세기", "1.0")))   # --피부세기 1.5 = 피부결 진하게 (사용자 2026-12-05 '인형처럼 보이니 사람처럼')
# 손목 블라우스 띠(Cuff)가 재킷 소매를 뚫고 나왔음 (사용자 2026-11-30 '손목 블라우스 띠가 외투를 뚫고 나오지 않게 조금 줄여줘')
#   → 왼·오른 띠마다 고리 가운데(팔 축)로 --소매띠 배(기본 0.85) 가늘게 (팔 방향 길이는 그대로)
if "Cuff" in bpy.data.objects and opt("--소매띠", "0.95") != "1":
    import numpy as np
    _c = bpy.data.objects["Cuff"]; _m = _c.data; _n = len(_m.vertices); _co = np.empty(_n * 3, np.float32); _m.vertices.foreach_get("co", _co); _co = _co.reshape(-1, 3).astype(np.float64)
    _gn = {g.index: g.name for g in _c.vertex_groups}; _sd = np.array([("L" if _gn[max(v.groups, key=lambda g: g.weight).group].endswith(".L") else "R") if v.groups else "R" for v in _m.vertices])
    for sd_ in "LR":
        ix = np.where(_sd == sd_)[0]
        if len(ix) < 10: continue
        c0 = _co[ix].mean(0); ax_ = np.linalg.svd(_co[ix] - c0)[2][2]               # 고리 두께 방향 = 팔 축
        hx = np.array([_gn[max(_m.vertices[i].groups, key=lambda g: g.weight).group].startswith("Hand") for i in ix]) if True else None
        if hx.any() and (~hx).any():
            tw_ = _co[ix][hx].mean(0) - _co[ix][~hx].mean(0); ax_ = ax_ if ax_ @ tw_ > 0 else -ax_   # 손 쪽 방향
        d_ = _co[ix] - c0; al_ = (d_ @ ax_)[:, None] * ax_[None, :]; _co[ix] = c0 + al_ + (d_ - al_) * float(opt("--소매띠", "0.95")) + ax_ * float(opt("--소매띠당김", "0.012"))   # 손 쪽으로 살짝 빼서 소매 끝과 겹치지 않게
    _m.vertices.foreach_set("co", _co.astype(np.float32).reshape(-1)); _m.update(); print("  손목 띠 가늘게", opt("--소매띠", "0.95"))
# 팔 가늘게 (사용자 2026-12-06 '어깨와 팔목 사이에 살이 많은데 조금 줄여줘'): 위팔·아래팔 살을 팔 뼈 축 쪽으로 --팔살 배 당김 — 기본 1(그대로, 사용자 결정 2026-12-09 '모든 모델 1배 상태'), 예전 기본 0.88
#   어깨 쪽 끝(12%)·손목 쪽 끝(8%)은 점점 덜 당겨 몸통·손과 이음매가 안 생기게, 팔 무게(뼈 영향)가 작은 겨드랑이·가슴 옆은 거의 그대로. 옷·표정(셰이프키)도 같이
_SLIM = float(opt("--팔살", "1.0"))
if _SLIM != 1.0:
    _ns = {}; exec(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "애니3D", "팔_가늘게.py"), encoding="utf-8").read().split("if __name__")[0], _ns)
    _ns["slim_arms"](objs, arm, _SLIM)
_SHO = float(opt("--어깨살", "1.0"))                                     # 어깨 근육살(삼각근) 줄이기 (사용자 2026-12-06 '어깨 근육살 조금 줄여') — 0.85 = 15% 줄임, 1 = 그대로
if _SHO != 1.0:
    _ns = {}; exec(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "애니3D", "팔_가늘게.py"), encoding="utf-8").read().split("if __name__")[0], _ns)
    _ns["slim_shoulders"](objs, arm, _SHO)
# 발·구두 틈을 메운 '틈막음_밝음'(살색) 조각이 다리를 꼬면 구두 안쪽 뒤꿈치에 분홍 날개처럼 드러났음 (사용자 2026-11-29 '오른쪽 구두 안쪽 수정')
#   → 구두색(틈막음_어두움과 같은 색)으로. --틈살색 이면 예전대로
if "--틈살색" not in a and "틈막음_밝음" in bpy.data.materials and "틈막음_어두움" in bpy.data.materials:
    _mb, _md = bpy.data.materials["틈막음_밝음"], bpy.data.materials["틈막음_어두움"]
    for _n in _mb.node_tree.nodes:
        if _n.type == "BSDF_PRINCIPLED": _n.inputs["Base Color"].default_value = _md.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:]; _n.inputs["Roughness"].default_value = 0.35
# (구두·머리카락 그림 자리는 의상 색 바꾸기에서 뺌 — 머리카락이 주황 얼룩으로 물들었음, 2026-11-29)
# 발이 구두 밖으로 나오지 않게 (사용자 2026-11-29 '구두 바깥으로 발이 나오지 않게 발을 살짝 줄여'): 발 뼈 무게가 큰 점 중 살색 점을
#   발 단면 가운데 쪽으로 --발줄임 배(기본 0.9, 발 길이 방향은 그대로). 구두 그림 자리는 의상 색 바꾸기에서 뺌(남색 구두가 붉게 물들었음)
SHOE_UV = None
import numpy as np
for o in objs:
    if o.type != "MESH" or not o.data.materials or len(o.data.vertices) < 100000: continue
    me0 = o.data; vgn = {g.index: g.name for g in o.vertex_groups}; nv = len(me0.vertices)
    side = np.zeros(nv, np.int8); headw = np.zeros(nv)
    for v in me0.vertices:
        for g in v.groups:
            if g.weight > 0.2 and vgn[g.group] in ("Foot.L", "Foot.R"): side[v.index] = 1 if vgn[g.group] == "Foot.L" else 2   # 0.5 는 구두 일부가 빠져 붉게 물들었음
            if vgn[g.group] == "Head": headw[v.index] += g.weight
    if not side.any(): continue
    im0 = next((nd.image for nd in o.data.materials[0].node_tree.nodes if nd.type == "TEX_IMAGE" and nd.image and nd.image.colorspace_settings.name == "sRGB"), None)
    if im0 is None: continue
    tw_, th_ = im0.size; tp = np.empty(tw_ * th_ * 4, np.float32); im0.pixels.foreach_get(tp); tp = tp.reshape(th_, tw_, 4)[:, :, :3]
    uv0 = np.empty(len(me0.loops) * 2, np.float32); me0.uv_layers.active.data.foreach_get("uv", uv0); uv0 = uv0.reshape(-1, 2)
    lv0 = np.empty(len(me0.loops), np.int64); me0.loops.foreach_get("vertex_index", lv0)
    fl = side[lv0] > 0; ux = np.clip((uv0[:, 0] * tw_).astype(int), 0, tw_ - 1); uy = np.clip((uv0[:, 1] * th_).astype(int), 0, th_ - 1)
    SHOE_UV = np.zeros((th_, tw_), bool); SHOE_UV[uy[fl], ux[fl]] = True
    for _ in range(4): SHOE_UV = SHOE_UV | np.roll(SHOE_UV, 1, 0) | np.roll(SHOE_UV, -1, 0) | np.roll(SHOE_UV, 1, 1) | np.roll(SHOE_UV, -1, 1)
    hl = headw[lv0] > float(opt("--머리무게", "0.95")); HM = np.zeros((th_, tw_), bool); HM[uy[hl], ux[hl]] = True      # 머리카락 자리: 머리 뼈만 따르는 점(옷깃은 목·가슴이 섞여 빠짐), 조금만 넓힘
    for _ in range(2): HM = HM | np.roll(HM, 1, 0) | np.roll(HM, -1, 0) | np.roll(HM, 1, 1) | np.roll(HM, -1, 1)
    SHOE_UV |= HM
    col_ = tp[uy, ux]; vc = np.zeros((nv, 3)); cnt_ = np.zeros(nv); np.add.at(vc, lv0, col_); np.add.at(cnt_, lv0, 1); vc /= np.maximum(cnt_, 1)[:, None]
    skin = (vc.max(1) > 0.4) & (vc[:, 0] > vc[:, 2] * 1.1)
    co0 = np.empty(nv * 3, np.float32); me0.vertices.foreach_get("co", co0); co0 = co0.reshape(-1, 3)
    SHR = float(opt("--발줄임", "0.9")); moved = 0
    for sd_ in (1, 2):
        ix = np.where(side == sd_)[0]; P_ = co0[ix].astype(np.float64); c0 = P_.mean(0); ax_ = np.linalg.svd(P_ - c0)[2][0]
        tt = (P_ - c0) @ ax_; bins = np.clip(((tt - tt.min()) / (np.ptp(tt) + 1e-9) * 24).astype(int), 0, 23)
        for b_ in range(24):
            sel = bins == b_
            if not sel.any(): continue
            cc = P_[sel].mean(0); sk = sel & skin[ix]
            if not sk.any(): continue
            d_ = P_[sk] - cc; along = (d_ @ ax_)[:, None] * ax_[None, :]
            P_[sk] = cc + along + (d_ - along) * SHR; moved += int(sk.sum())
        co0[ix] = P_
    me0.vertices.foreach_set("co", co0.reshape(-1)); me0.update(); print(f"  발 살색 점 {moved}개를 {SHR}배로 줄임")
    if opt("--구두막기", "0") != "0":
        # 구두 안쪽 옆(두 발이 마주 보는 쪽)이 낮게 파여 발뒤꿈치 살·안감이 보였음 — 서 있을 땐 반대 발에 가려 안 보이다가 다리를 꼬면 드러남
        #   (사용자 2026-11-29 '오른쪽 구두 안쪽 수정') → 발 안쪽을 향하고 발목뼈 높이보다 낮은 밝은 점(살·안감)을 구두색으로 칠함
        nrm = np.empty(nv * 3, np.float32); me0.vertices.foreach_get("normal", nrm); nrm = nrm.reshape(-1, 3)
        dark = vc.max(1) < 0.2; shoe_col = np.median(vc[(side > 0) & dark], 0); paint = np.zeros(nv, bool); HG_ = np.ptp(co0, 0).max()
        gi2 = {g.name: g.index for g in o.vertex_groups}
        def cen(nm):
            ix_ = [v.index for v in me0.vertices if any(g.group == gi2[nm] and g.weight > 0.9 for g in v.groups)]; return co0[ix_].mean(0)
        latn_ = cen("UpperLeg.L") - cen("UpperLeg.R"); latn_ /= np.linalg.norm(latn_)
        for sd_, sg_ in ((1, -1), (2, 1)):                                   # 왼발 안쪽 = 오른쪽(−), 오른발 안쪽 = 왼쪽(+)
            nm_ = "LR"[sd_ - 1]; upv = cen(f"LowerLeg.{nm_}") - cen(f"Foot.{nm_}"); upv /= np.linalg.norm(upv)
            ix = np.where(side == sd_)[0]; hh = (co0[ix] - co0[ix].mean(0)) @ upv; hmax = np.percentile(hh, 97)
            inner = (nrm[ix] @ latn_) * sg_ > 0.35
            sel = inner & ~dark[ix] & (hh < hmax - float(opt("--구두막기높이", "0.012")) * HG_)
            paint[ix[sel]] = True
        if paint.any():
            pl = paint[lv0]; PM = np.zeros((th_, tw_), bool); PM[uy[pl], ux[pl]] = True
            for _ in range(2): PM = PM | np.roll(PM, 1, 0) | np.roll(PM, -1, 0) | np.roll(PM, 1, 1) | np.roll(PM, -1, 1)
            full = np.empty(tw_ * th_ * 4, np.float32); im0.pixels.foreach_get(full); full = full.reshape(th_, tw_, 4)
            full[PM, :3] = shoe_col; im0.pixels.foreach_set(full.reshape(-1)); im0.update()
            print(f"  구두 막기: 발 안쪽 밝은 점 {int(paint.sum())}점을 구두색으로")
    if ("--앉기" in a or "--꼬기단계" in a) and opt("--앉기모양", "꼬기") == "꼬기":
        # 다리 꼬기: 치마 속 다리 살은 왼·오른 다리 무게가 반반 섞여 있어(치마 스판) 오른 다리를 들면 안쪽 살이 왼 다리에 붙어 구겨졌음
        #   (사용자 2026-11-29 '위에 있는 오른쪽 다리 살이 아래 왼쪽 다리로 붙은 것 같음') → 살색 점은 자기 쪽 다리만 따르게 (가운데 ±키 1.5% 는 부드럽게)
        gi_ = {g.name: g.index for g in o.vertex_groups}; HG = np.ptp(co0, 0).max()
        cL = np.zeros(3); cR = np.zeros(3); nL = nR = 0
        for v in me0.vertices:
            for g in v.groups:
                if g.weight > 0.9 and vgn[g.group] == "UpperLeg.L": cL += co0[v.index]; nL += 1
                elif g.weight > 0.9 and vgn[g.group] == "UpperLeg.R": cR += co0[v.index]; nR += 1
        lat = (cL / max(nL, 1) - cR / max(nR, 1)); mid = (cL / max(nL, 1) + cR / max(nR, 1)) / 2; latn = lat / np.linalg.norm(lat)
        fixed = 0
        for bn in ("UpperLeg", "LowerLeg", "Foot"):
            iL, iR = gi_[f"{bn}.L"], gi_[f"{bn}.R"]
            for v in me0.vertices:
                if bn == "UpperLeg" and not skin[v.index]: continue          # 허벅지는 살만(치마 천은 두 다리 사이로 늘어나야 함), 무릎 아래·발·구두는 모두
                # (구두 안쪽 뒤꿈치가 반대쪽 발도 따라가 다리를 꼬면 찢어져 보였음 — 사용자 2026-11-29 '오른쪽 구두 안쪽 수정')
                wl_ = wr_ = 0.0
                for g in v.groups:
                    if g.group == iL: wl_ = g.weight
                    elif g.group == iR: wr_ = g.weight
                if wl_ < 0.03 or wr_ < 0.03: continue
                tL = float(np.clip(0.5 + ((co0[v.index] - mid) @ latn) / (0.03 * HG), 0, 1)); tL = tL * tL * (3 - 2 * tL); tw_ = wl_ + wr_
                o.vertex_groups[iL].add([v.index], tw_ * tL, "REPLACE"); o.vertex_groups[iR].add([v.index], tw_ * (1 - tL), "REPLACE"); fixed += 1
        print(f"  다리 꼬기: 왼·오른 다리가 섞인 살 {fixed}점을 자기 쪽 다리로")
# 옷 물들이기 (사용자 2026-12-07 '옷 색상은 어울리는 색으로' — 7번 검은 정장을 꽃밭에 맞게): --옷물 "suit=E9DCC0;bootie=9C7350"
#   재질 이름에 앞말(suit·bootie·dress 등)이 든 옷만, 그림의 어두운 곳(밝기 --옷물문턱 0.22 아래 = 검은 천)을 새 색으로 — 밝은 셔츠는 그대로, 주름 결은 밝기로 살림
if opt("--옷물", ""):
    for part in opt("--옷물", "").split(";"):
        key, hx = part.split("="); cc = tuple(int(hx[i:i + 2], 16) / 255 for i in (0, 2, 4)); cl = tuple(c ** 2.2 for c in cc); thr = float(opt("--옷물문턱", "0.22"))
        for o in objs:
            if o.type != "MESH": continue
            for ms in o.material_slots:
                mt = ms.material
                if not mt or not mt.use_nodes or key.lower() not in mt.name.lower() or mt.get("옷물"): continue
                nt = mt.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if bsdf is None or not bsdf.inputs["Base Color"].is_linked: continue
                src = bsdf.inputs["Base Color"].links[0].from_socket
                bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(src, bw.inputs[0])
                mk = nt.nodes.new("ShaderNodeMapRange"); mk.inputs[1].default_value = thr; mk.inputs[2].default_value = thr * 0.55; nt.links.new(bw.outputs[0], mk.inputs[0])   # 어두울수록 1
                sh = nt.nodes.new("ShaderNodeMath"); sh.operation = "MULTIPLY_ADD"; sh.inputs[1].default_value = 5.0; sh.inputs[2].default_value = 0.62; nt.links.new(bw.outputs[0], sh.inputs[0])   # 주름 결: 0.62 + 5×밝기
                nc = nt.nodes.new("ShaderNodeMix"); nc.data_type = "RGBA"; nc.blend_type = "MULTIPLY"; nc.inputs[0].default_value = 1.0; nc.inputs[6].default_value = (*cl, 1)
                cv = nt.nodes.new("ShaderNodeCombineColor"); [nt.links.new(sh.outputs[0], cv.inputs[i]) for i in range(3)]; nt.links.new(cv.outputs[0], nc.inputs[7])
                mx_ = nt.nodes.new("ShaderNodeMix"); mx_.data_type = "RGBA"; nt.links.new(mk.outputs[0], mx_.inputs[0]); nt.links.new(src, mx_.inputs[6]); nt.links.new(nc.outputs[2], mx_.inputs[7])
                nt.links.new(mx_.outputs[2], bsdf.inputs["Base Color"]); mt["옷물"] = 1; print(f"  옷 물들임: {mt.name} → #{hx}")
# 의상 바꾸기: 옷 그림에서 남색(색상 195~255°, 채도 > 0.12)만 새 색으로 — 밝기 결(주름·그림자)은 살림 (사용자 2026-11-29 '의상은 3번' = 아이보리 트위드)
OUTFITS = {"3": ((226, 212, 184), "트위드"), "5": ((172, 128, 84), "울"),       # 5 = 카멜 베이지 (사용자 2026-11-29)
           "6": ((112, 36, 44), "울"), "7": ((188, 140, 48), "울"), "8": ((168, 78, 42), "울"), "9": ((98, 98, 58), "울"), "10": ((96, 62, 42), "울"),
           "11": ((40, 38, 42), "울"), "12": ((84, 84, 88), "울"),
           "13": ((34, 92, 70), "울"),
           "14": ((122, 70, 38), "울"), "15": ((86, 26, 30), "울"), "16": ((44, 96, 88), "울")}   # 스팀펑크 (사용자 2026-12-03 스팀펑크 숲 합주): 14 구릿빛 갈색 · 15 짙은 와인(옥스블러드) · 16 녹청(구리 녹빛)   # 13 에메랄드 그린 (사용자 2026-12-01: 1번 차콜그레이 울 = 12, 4번 에메랄드 그린 = 13)   # 경건한 검은 계열 (사용자 2026-12-01 '성당 연주, 옷은 검은 계열'): 11 검정 · 12 차콜   # 가을 색 (사용자 2026-11-29): 6 버건디 · 7 머스터드 · 8 테라코타 · 9 올리브 카키 · 10 초콜릿 브라운
if opt("--의상", "0") in OUTFITS:
    import numpy as np
    col, kind = OUTFITS[opt("--의상", "0")]; done_ = set()
    for o in objs:
        if o.type != "MESH": continue
        for ms in o.material_slots:
            if not ms.material or not ms.material.use_nodes: continue
            for nd in ms.material.node_tree.nodes:
                if nd.type != "TEX_IMAGE" or nd.image is None or nd.image.name in done_: continue
                if nd.image.colorspace_settings.name != "sRGB": continue          # 노멀맵(푸른색)·거칠기 그림은 건드리지 않음 — 바꾸면 얼굴·다리에 얼룩
                img = nd.image; done_.add(img.name); w_, h_ = img.size
                if w_ * h_ < 512 * 512: continue
                px = np.empty(w_ * h_ * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(-1, 4); rgb = px[:, :3]
                mx, mn = rgb.max(1), rgb.min(1); dlt = mx - mn; sat = np.where(mx > 1e-4, dlt / np.maximum(mx, 1e-4), 0)
                r_, g_, b_ = rgb[:, 0], rgb[:, 1], rgb[:, 2]; hue = np.zeros(len(rgb), np.float32); dd = np.maximum(dlt, 1e-6)
                hue = np.where(mx == r_, (g_ - b_) / dd % 6, np.where(mx == g_, (b_ - r_) / dd + 2, (r_ - g_) / dd + 4)) * 60
                m = ((hue >= 195) & (hue <= 255) & (sat > 0.12) & (mx > 0.03) & ~((sat < 0.32) & (mx < 0.10))).astype(np.float32)   # 어둡고 흐린 푸른 기(머리카락)는 빼고 옷의 남색만
                if SHOE_UV is not None and SHOE_UV.size == len(m): m *= ~SHOE_UV.reshape(-1)          # 구두는 그대로
                if m.mean() < 0.02: continue
                if "--옷주름" in a:                    # 옷 남색 둘레(5px 안)의 거의 검은 주름·구김 자국도 같은 색으로 — 밝은 옷(카키)에서 검게 찢어진 자국처럼 보였음 (사용자 2026-11-30 1번 상반신)
                    m2 = m.reshape(h_, w_); dil = m2.copy()
                    for dy_ in range(-5, 6):
                        for dx_ in range(-5, 6): dil = np.maximum(dil, np.roll(np.roll(m2, dy_, 0), dx_, 1))
                    dk = ((dil.reshape(-1) > 0) & (m < 0.5) & (mx < 0.14) & (sat < 0.6)).astype(np.float32)
                    if SHOE_UV is not None and SHOE_UV.size == len(dk): dk *= ~SHOE_UV.reshape(-1)
                    m = np.maximum(m, dk); print(f"  옷 주름 자국 {dk.mean() * 100:.2f}% 도 바꿈")
                lum = rgb.mean(1); med = float(np.median(lum[m > 0.5])); fac = np.clip((lum / max(med, 1e-3)) ** 0.7, 0.45, 1.6)
                rng = np.random.default_rng(3); n_ = rng.normal(0, 1, (h_, w_)).astype(np.float32)
                n_ = (n_ + np.roll(n_, 1, 0) + np.roll(n_, 1, 1) + np.roll(n_, -1, 0) + np.roll(n_, -1, 1)) / 5        # 트위드 결: 작은 얼룩
                fl = (rng.random((h_, w_)) < (0.06 if kind == "트위드" else 0.0)).astype(np.float32)                                         # 갈색·베이지 섞인 실
                newc = (np.array(col, np.float32) / 255)[None, :] * fac[:, None] * (1 + (0.12 if kind == "트위드" else 0.05) * n_.reshape(-1, 1))
                newc = newc * (1 - 0.6 * fl.reshape(-1, 1)) + (np.array((176, 150, 112), np.float32) / 255)[None, :] * fac[:, None] * 0.6 * fl.reshape(-1, 1)
                rgb[:] = rgb * (1 - m[:, None]) + np.clip(newc, 0, 1) * m[:, None]
                img.pixels.foreach_set(px.reshape(-1)); img.update(); print(f"  의상 {opt('--의상', '0')}: {img.name} 의 {m.mean() * 100:.0f}% 를 바꿈")
# 옷 구역 색 바꾸기 (사용자 2026-12-03 '복장 색상·재질은 분위기에 어울리게' — Rocketbox 몸 그림의 구역마다): --옷색 "구역;구역..."
#   구역 = x0,y0,x1,y1:R,G,B[:조건...] (x·y = 몸 그림 위 왼쪽 0 ~ 오른쪽 아래 1). 조건: h=a-b(색상°, a>b면 360 넘어감) · s<v · s>v ·
#   섞기=f(원래 무늬 살리고 색만 f 만큼 물들임, 트위드) · 평평=f(밝기 결을 f 제곱으로 눌러 청바지 바랜 자국을 지움 → 울 바지) · 결=f(울 잔결)
#   이름 묶음: --옷색 카페5 (여자모델5번: 청바지 → 차콜 울 바지, 분홍 스카프 → 머스터드), --옷색 카페남2 (남자모델2번: 회색 트위드 → 따뜻한 갈색 트위드, 검은 바지 → 짙은 회갈색)
CLOTHC = {"카페5": "0,0.54,0.31,0.885:54,48,50:평평=0.45:결=0.06;0.69,0.54,1,0.885:54,48,50:평평=0.45:결=0.06;0.44,0.55,0.56,0.66:184,136,52:h=290-15:s>0.25",
          "카페남2": "0.35,0,0.65,0.87:118,88,60:s<0.3:섞기=0.45;0,0.43,0.28,0.83:118,88,60:s<0.3:섞기=0.45;0.72,0.43,1,0.83:118,88,60:s<0.3:섞기=0.45;0,0,0.29,0.43:86,76,66:평평=0.6:결=0.04;0.69,0,0.98,0.43:86,76,66:평평=0.6:결=0.04"}   # 검은 바지는 어두운 돌바닥에 묻혀 다리 한쪽이 안 보였음 (사용자 2026-12-03) → 짙은 회갈색
if opt("--옷색", ""):
    import numpy as np
    spec_ = CLOTHC.get(opt("--옷색", ""), opt("--옷색", "")); bimg = None
    for o in objs:
        if o.type != "MESH": continue
        for ms in o.material_slots:
            if ms.material and ms.material.use_nodes and "body" in ms.material.name.lower():
                for nd in ms.material.node_tree.nodes:
                    if nd.type == "TEX_IMAGE" and nd.image and nd.image.colorspace_settings.name == "sRGB" and bimg is None: bimg = nd.image
    if bimg is not None:
        w_, h_ = bimg.size; px = np.empty(w_ * h_ * 4, np.float32); bimg.pixels.foreach_get(px); px = px.reshape(h_, w_, 4); rgb = px[..., :3]
        mx, mn = rgb.max(2), rgb.min(2); dlt = mx - mn; sat = np.where(mx > 1e-4, dlt / np.maximum(mx, 1e-4), 0); dd = np.maximum(dlt, 1e-6)
        r_, g_, b_ = rgb[..., 0], rgb[..., 1], rgb[..., 2]; hue = np.where(mx == r_, (g_ - b_) / dd % 6, np.where(mx == g_, (b_ - r_) / dd + 2, (r_ - g_) / dd + 4)) * 60
        lum = rgb.mean(2); nz_ = np.random.default_rng(5).normal(0, 1, (h_, w_)).astype(np.float32)
        for part in spec_.split(";"):
            bits = part.split(":"); x0, y0, x1, y1 = (float(v) for v in bits[0].split(",")); col = np.array([float(v) for v in bits[1].split(",")], np.float32) / 255
            m = np.zeros((h_, w_), bool); m[int((1 - y1) * h_):int((1 - y0) * h_), int(x0 * w_):int(x1 * w_)] = True   # 블렌더 그림은 아래가 0행
            mix_, flat_, grain_ = 1.0, 0.7, 0.0
            for c_ in bits[2:]:
                if c_.startswith("h="): ha, hb = (float(v) for v in c_[2:].split("-")); m &= ((hue >= ha) & (hue <= hb)) if ha <= hb else ((hue >= ha) | (hue <= hb))
                elif c_.startswith("s<"): m &= sat < float(c_[2:])
                elif c_.startswith("s>"): m &= sat > float(c_[2:])
                elif c_.startswith("섞기="): mix_ = float(c_[3:])
                elif c_.startswith("평평="): flat_ = float(c_[3:])
                elif c_.startswith("결="): grain_ = float(c_[2:])
            if not m.any(): continue
            med = float(np.median(lum[m])); fac = np.clip((lum / max(med, 1e-3)) ** flat_, 0.4, 1.6)
            if mix_ < 1.0:                                                      # 무늬(체크)는 두고 색만 물들임: 밝기는 원래대로, 색은 새 색 쪽으로
                tgt = col[None, None, :] * (lum / max(float(col.mean()), 1e-3))[..., None]; newc = rgb * (1 - mix_) + tgt * mix_
            else: newc = col[None, None, :] * fac[..., None] * (1 + grain_ * nz_[..., None])
            rgb[m] = np.clip(newc[m], 0, 1); print(f"  옷 색: {bits[0]} → {bits[1]} ({m.mean() * 100:.1f}%)")
        bimg.pixels.foreach_set(px.reshape(-1)); bimg.update()
# 옷 그림 바꾸기 (사용자 2026-12-06 무대1 'D2-19' — 층층 치마 홀터 드레스를 원래 빨간 물방울 무늬로): --옷그림 "재질이름일부=그림.png" — 그 옷 재질의 바탕 그림을 통째로 바꿈
if opt("--옷그림", ""):
    _k, _f = opt("--옷그림", "").split("=", 1); _img = bpy.data.images.load(os.path.abspath(_f))
    for o in objs:
        if o.type != "MESH": continue
        for ms in o.material_slots:
            if ms.material and ms.material.use_nodes and _k in ms.material.name:
                for nd in ms.material.node_tree.nodes:
                    if nd.type == "TEX_IMAGE" and nd.image and nd.image.colorspace_settings.name == "sRGB": nd.image = _img; print("  옷 그림:", ms.material.name, "←", _f)
# 네온 옷 (사용자 2026-12-06 '의상은 네온빛이 들어간 의상이 낫지 않아?'): 옷 가장자리(밑단·목선·팔 구멍)를 따라 빛나는 띠
#   옷 메시의 가장자리 점에서 살을 따라 잰 거리(cm)를 점마다 적어 두고(색 속성 '네온거리'), 재질이 그 거리 --네온폭 m 안을 빛나게 → 몸을 움직여도 띠가 옷에 붙어 감
#   --네온옷 색(16진, 기본 4FE3FF 청록) · --네온빛 세기(기본 8) · --네온폭(기본 0.012) · --옷바탕 R,G,B(옷 바탕을 이 색으로, 기본 그대로)
if opt("--네온옷", ""):
    import bmesh, heapq
    _nc = opt("--네온옷", "4FE3FF"); _nc = tuple(((int(_nc[i:i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4)); NW_ = float(opt("--네온폭", "0.012"))
    for o in objs:
        if o.type != "MESH" or not any(k_ in o.name.lower() for k_ in ("dress", "skirt", "shirt", "top", "suit", "jacket")): continue
        bm_ = bmesh.new(); bm_.from_mesh(o.data); bm_.verts.ensure_lookup_table(); dist = [9.0] * len(bm_.verts); hq = []
        for e_ in bm_.edges:
            if e_.is_boundary:
                for v_ in e_.verts: dist[v_.index] = 0.0; hq.append((0.0, v_.index))
        heapq.heapify(hq)
        while hq:                                                              # 가장자리에서 살을 따라 가장 가까운 거리(3cm 까지만)
            d_, i_ = heapq.heappop(hq)
            if d_ > dist[i_] or d_ > 0.03: continue
            for e_ in bm_.verts[i_].link_edges:
                j_ = e_.other_vert(bm_.verts[i_]).index; nd_ = d_ + e_.calc_length()
                if nd_ < dist[j_]: dist[j_] = nd_; heapq.heappush(hq, (nd_, j_))
        bm_.free(); at_ = o.data.color_attributes.new("네온거리", "FLOAT_COLOR", "POINT")
        for i_, d_ in enumerate(dist): at_.data[i_].color = (d_, 0, 0, 1)
        for ms in o.material_slots:
            if not ms.material or not ms.material.use_nodes: continue
            m_ = ms.material.copy(); ms.material = m_; nt_ = m_.node_tree; b_ = next(n_ for n_ in nt_.nodes if n_.type == "BSDF_PRINCIPLED")
            if opt("--옷바탕", ""):
                for l_ in list(nt_.links):
                    if l_.to_socket == b_.inputs["Base Color"]: nt_.links.remove(l_)
                b_.inputs["Base Color"].default_value = (*[float(x_) for x_ in opt("--옷바탕", "").split(",")], 1)
            an_ = nt_.nodes.new("ShaderNodeAttribute"); an_.attribute_name = "네온거리"; sp_ = nt_.nodes.new("ShaderNodeSeparateColor")
            mr_ = nt_.nodes.new("ShaderNodeMapRange"); mr_.inputs[1].default_value = NW_; mr_.inputs[2].default_value = NW_ * 0.5; mr_.inputs[4].default_value = float(opt("--네온빛", "8"))
            nt_.links.new(an_.outputs["Color"], sp_.inputs[0]); nt_.links.new(sp_.outputs[0], mr_.inputs[0]); nt_.links.new(mr_.outputs[0], b_.inputs["Emission Strength"])
            b_.inputs["Emission Color"].default_value = (*_nc, 1)
        print(f"  네온 옷: {o.name} 가장자리 띠 {NW_ * 100:.1f}cm")
# 머리카락 색 (사용자 2026-11-30 '머리카락 색은 금발로'): 머리·머리카락 재질 그림에서 갈색(색상 5~45°, 채도 > 0.25, 어두운~중간 밝기)만 새 색으로, 결(밝기)은 살림
#   얼굴 그림 왼쪽 아래(눈알·입속 자리)는 뺌 — 눈동자도 갈색이라 같이 물들었음. --머리색 금발|애쉬|밝은갈색
HAIRC = {"금발": (214, 172, 104), "애쉬": (190, 178, 160), "밝은갈색": (150, 100, 58)}
# 보라 머리 (사용자 2026-12-05 '여자모델 7번 머리 색깔을 보라색으로'): MPFB 머리(bob02 등)는 은회색이라 위의 갈색 고르기에 안 걸림 →
#   MPFB 머리카락 재질 그림 전체를 새 색으로 물들임(밝기 결은 살림). --머리색 라벤더|바이올렛|플럼 또는 --머리색 R,G,B
HAIRP = {"라벤더": (178, 150, 212), "바이올렛": (128, 82, 176), "플럼": (96, 48, 104)}
_hp = opt("--머리색", "")
if _hp in HAIRP or (_hp.count(",") == 2 and _hp not in HAIRC):
    import numpy as np
    hc_ = np.array(HAIRP[_hp] if _hp in HAIRP else [float(x) for x in _hp.split(",")], np.float32) / 255; done_h = set()
    MPFB_HAIR = ("bob0", "long0", "ponytail", "short0", "braid", "afro", "hair")
    for o in objs:
        if o.type != "MESH": continue
        for ms in o.material_slots:
            mt_ = ms.material
            if not mt_ or not mt_.use_nodes or not any(k in mt_.name.lower().split(".")[-1] for k in MPFB_HAIR): continue
            for nd in mt_.node_tree.nodes:
                if nd.type != "TEX_IMAGE" or nd.image is None or nd.image.name in done_h or nd.image.colorspace_settings.name != "sRGB": continue
                img = nd.image; done_h.add(img.name); w_, h_ = img.size
                px = np.empty(w_ * h_ * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h_, w_, 4); rgb = px[..., :3]
                lum = rgb.mean(2); med = float(np.median(lum[px[..., 3] > 0.3])) if (px[..., 3] > 0.3).any() else float(lum.mean())
                fac = np.clip((lum / max(med, 1e-3)) ** 0.8, 0.3, 1.8)                     # 결(밝은 가닥·어두운 뿌리)은 살림
                rgb[:] = np.clip(hc_[None, None, :] * fac[..., None], 0, 1)
                img.pixels.foreach_set(px.reshape(-1)); img.update(); print(f"  머리색 {_hp}: {mt_.name} ({img.name}) 물들임")
if opt("--머리색", "") in HAIRC:
    import numpy as np
    hc_ = np.array(HAIRC[opt("--머리색", "")], np.float32) / 255; done_h = set()
    for o in objs:
        if o.type != "MESH": continue
        for ms in o.material_slots:
            mt_ = ms.material
            if not mt_ or not mt_.use_nodes or not any(k in mt_.name.lower() for k in ("head", "opacity", "hair", "머리")): continue
            for nd in mt_.node_tree.nodes:
                if nd.type != "TEX_IMAGE" or nd.image is None or nd.image.name in done_h or nd.image.colorspace_settings.name != "sRGB": continue
                img = nd.image; done_h.add(img.name); w_, h_ = img.size
                if w_ * h_ < 512 * 512: continue
                px = np.empty(w_ * h_ * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h_, w_, 4); rgb = px[..., :3]
                mx, mn = rgb.max(2), rgb.min(2); dlt = mx - mn; sat = np.where(mx > 1e-4, dlt / np.maximum(mx, 1e-4), 0)
                r_, g_, b_ = rgb[..., 0], rgb[..., 1], rgb[..., 2]; dd = np.maximum(dlt, 1e-6)
                hue = np.where(mx == r_, (g_ - b_) / dd % 6, np.where(mx == g_, (b_ - r_) / dd + 2, (r_ - g_) / dd + 4)) * 60
                m = ((hue >= 5) & (hue <= 45) & (sat > 0.25) & (mx < 0.62) & (mx > 0.02)).astype(np.float32)
                if "head" in mt_.name.lower():                                     # 블렌더 그림은 아래가 0행 → 그림 왼쪽 아래 = 행 0~38%, 열 0~42%
                    m[: int(h_ * 0.38), : int(w_ * 0.42)] = 0
                if m.mean() < 0.01: continue
                lum = rgb.mean(2); med = float(np.median(lum[m > 0.5])); fac = np.clip((lum / max(med, 1e-3)) ** 0.75, 0.35, 1.7)
                newc = hc_[None, None, :] * fac[..., None]
                rgb[:] = rgb * (1 - m[..., None]) + np.clip(newc, 0, 1) * m[..., None]
                img.pixels.foreach_set(px.reshape(-1)); img.update(); print(f"  머리색 {opt('--머리색', '')}: {img.name} 의 {m.mean() * 100:.0f}%")
# 립스틱 색 (사용자 2026-11-30 '입술 색은 조금 더 핑크 립스틱'): 입 모양 키(MouthOpen)로 가장 많이 움직이는 점 = 입술 → 그 점들의 그림 자리(조금 넓힘)에서
#   붉은 기 있는 픽셀만 핑크(--립스틱 핑크|코랄|레드 또는 R,G,B 0~1)로 — 밝기 결은 살림, --립스틱세기 0~1
LIPC = {"핑크": (0.86, 0.36, 0.52), "코랄": (0.9, 0.42, 0.36), "레드": (0.75, 0.1, 0.14)}
if opt("--립스틱", "핑크") != "없음":                                 # 기본 = 핑크 립스틱 (사용자 2026-11-30 '이걸 기본으로'), 끄려면 --립스틱 없음
    import numpy as np
    lc_ = opt("--립스틱", "핑크"); lc_ = np.array(LIPC[lc_] if lc_ in LIPC else [float(v) for v in lc_.split(",")], np.float32); LS = float(opt("--립스틱세기", "0.75"))
    for o in objs:
        if o.type != "MESH" or not o.data.shape_keys or "MouthOpen" not in o.data.shape_keys.key_blocks or not o.data.uv_layers: continue
        me0 = o.data; nv = len(me0.vertices); kb_ = me0.shape_keys.key_blocks
        c0 = np.empty(nv * 3, np.float32); kb_[0].data.foreach_get("co", c0); c1 = np.empty(nv * 3, np.float32); kb_["MouthOpen"].data.foreach_get("co", c1)
        mv = np.linalg.norm((c1 - c0).reshape(-1, 3), axis=1); lipv = mv > mv.max() * float(opt("--립스틱기준", "0.5"))   # 턱살까지 잡혀 턱선에 분홍 줄이 번졌음 → 크게 움직이는 점만
        if lipv.sum() < 10: continue
        uv0 = np.empty(len(me0.loops) * 2, np.float32); me0.uv_layers.active.data.foreach_get("uv", uv0); uv0 = uv0.reshape(-1, 2)
        lv0 = np.empty(len(me0.loops), np.int64); me0.loops.foreach_get("vertex_index", lv0); sel = lipv[lv0]
        for ms in o.material_slots:
            if not ms.material or not ms.material.use_nodes: continue
            img = next((nd.image for nd in ms.material.node_tree.nodes if nd.type == "TEX_IMAGE" and nd.image and nd.image.colorspace_settings.name == "sRGB"), None)
            if img is None: continue
            w_, h_ = img.size; px = np.empty(w_ * h_ * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h_, w_, 4); rgb = px[..., :3]
            M_ = np.zeros((h_, w_), bool); ux = np.clip((uv0[sel, 0] * w_).astype(int), 0, w_ - 1); uy = np.clip((uv0[sel, 1] * h_).astype(int), 0, h_ - 1); M_[uy, ux] = True
            for _ in range(int(opt("--립스틱넓힘", "4"))): M_ = M_ | np.roll(M_, 1, 0) | np.roll(M_, -1, 0) | np.roll(M_, 1, 1) | np.roll(M_, -1, 1)
            r_, g_, b_ = rgb[..., 0], rgb[..., 1], rgb[..., 2]; red = M_ & (r_ > g_ * 1.4) & (r_ > b_ * 1.15) & (r_ > 0.2)     # 입술의 붉은 픽셀만 (살색은 G 가 높아 빠짐)
            if red.sum() < 20: continue
            lum = rgb.mean(2); md = float(np.median(lum[red])); fac = np.clip(lum / max(md, 1e-3), 0.4, 1.6) ** 0.8
            newc = lc_[None, None, :] * fac[..., None]; wgt = (red * LS)[..., None]
            rgb[:] = rgb * (1 - wgt) + np.clip(newc, 0, 1) * wgt; img.pixels.foreach_set(px.reshape(-1)); img.update()
            print(f"  립스틱 {opt('--립스틱', '핑크')}: {img.name} 의 {int(red.sum())}픽셀")
# 피부를 조금 어둡고 따뜻하게 (사용자 2026-11-29 '얼굴 조명이 너무 밝아 인형처럼 보임' — 조명을 낮춰도 피부 그림이 하얘서 그대로였음)
SKIN = float(opt("--피부", "1.0"))      # 기본은 원래 피부색 (사용자 2026-11-29 '피부색은 복귀') — 0.82 등으로 낮출 수 있음
if SKIN != 1.0:
    import numpy as np
    for img in list(bpy.data.images):
        if img.colorspace_settings.name != "sRGB" or img.size[0] * img.size[1] < 512 * 512: continue
        w_, h_ = img.size; px = np.empty(w_ * h_ * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(-1, 4); rgb = px[:, :3]
        r_, g_, b_ = rgb[:, 0], rgb[:, 1], rgb[:, 2]
        skin = (r_ > 0.45) & (r_ > g_) & (g_ > b_) & (r_ - b_ > 0.06) & (r_ - b_ < 0.45)            # 밝은 살구색 = 피부
        if skin.mean() < 0.01: continue
        rgb[skin] = rgb[skin] * np.array([SKIN, SKIN * 0.97, SKIN * 0.93], np.float32)
        img.pixels.foreach_set(px.reshape(-1)); img.update(); print(f"  피부 {img.name}: {skin.mean() * 100:.0f}% 를 {SKIN} 배로")
sc.view_settings.exposure = float(opt("--노출", "-0.3"))
roots = [o for o in objs if o.parent is None]; bpy.context.view_layer.update()
zs = [(o.matrix_world @ V(c)).z for o in objs if o.type == "MESH" and not o.name.startswith("Icosphere") for c in o.bound_box]   # 숨은 공(Icosphere)은 빼고 — 여자아나운서2 는 공이 사람보다 커서 키가 잘못 맞춰졌음
s_ = HEIGHT / (max(zs) - min(zs))
for r in roots: r.scale = r.scale * s_; r.location = r.location * s_
bpy.context.view_layer.update()
zs = [(o.matrix_world @ V(c)).z for o in objs if o.type == "MESH" and not o.name.startswith("Icosphere") for c in o.bound_box]   # 숨은 공(Icosphere)은 빼고 — 여자아나운서2 는 공이 사람보다 커서 키가 잘못 맞춰졌음
for r in roots: r.location.z -= min(zs)
if opt("--무대", "") == "절벽오솔길":   # 바닷가 절벽 오솔길 (사용자 2026-12-01 참고 사진) — 하늘을 돌려 해가 앞쪽에 오게
    _sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "절벽오솔길무대.py"); _st = {"__file__": _sp}; exec(open(_sp, encoding="utf-8").read(), _st)
    _r = _st["build"](sc, opt, BG0 if "--가을" in a else 0.0, os.path.join(_hd, f"{PL}_1k.hdr") if "--가을" in a else None)
    if BGMAP is not None and _r is not None: BG0 = _r; BGMAP.inputs["Rotation"].default_value = (0, 0, BG0)
if opt("--무대", "") == "해안도로":   # 블렌더로 만든 노을 절벽 해안도로 (사용자 2026-12-01) — 인물 크기를 맞춘 뒤에 만듦(먼저 만들면 무대까지 인물로 여겨 크기를 맞췄음)
    _sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "해안도로무대.py"); _st = {"__file__": _sp}; exec(open(_sp, encoding="utf-8").read(), _st)
    _st["build"](sc, opt, BG0 if "--가을" in a else 0.0, os.path.join(_hd, f"{PL}_1k.hdr") if "--가을" in a else None)
FOREST = None
if opt("--무대", "") == "환상숲":   # 반딧불·빛의 밤 숲길 (사용자 2026-12-02 '환타지스러운 길을 걸으며 기타를 연주하는 씬') — 실사3D/환상숲길무대.py
    _sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "환상숲길무대.py"); FOREST = {"__file__": _sp}; exec(open(_sp, encoding="utf-8").read(), FOREST)
    FOREST["build"](sc, opt)
PHOTO = None; BISTRO_CAM = None; STAGE_ANIM = None
if opt("--무대", "") == "사진":   # 사진 한 장을 깊이로 입체 무대로 (사용자 2026-12-02 빛나는 숲 무대 사진) — 실사3D/사진무대.py
    _sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "사진무대.py"); PHOTO = {"__file__": _sp}; exec(open(_sp, encoding="utf-8").read(), PHOTO)
    _pb = set(bpy.data.objects); _gz = PHOTO["build"](sc, opt); PHOTO["objs"] = [o_ for o_ in set(bpy.data.objects) - _pb if o_.parent is None]
    for r in roots: r.location.z += _gz
    bpy.context.view_layer.update()
if opt("--무대", "") == "비스트로":   # 비스트로 3D 세트장(CC BY 4.0) 밤 테라스 앞 (사용자 2026-12-04 '2번 테라스에서 밤으로', '기타연주로') — 실사3D/비스트로테라스.py, --자리 테라스|테라스옆
    _sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "비스트로테라스.py"); _bs = {"__file__": _sp, "__name__": "비스트로테라스"}; exec(open(_sp, encoding="utf-8").read(), _bs)
    _bs["load"](sc, opt("--자리", "테라스"), night="--낮" not in a); bpy.context.view_layer.update()
    #   다이나믹 컷(--구도 다이나믹)용 기준 카메라: 인물 앞 --카메라거리 m (길 건너 건물이 약 4.3m 뒤라 3.8m 기본), 눈 높이쯤, 넓은 렌즈
    BISTRO_CAM = {"loc": V((0.25, -float(opt("--카메라거리", "3.8")), 1.45)), "fwd": V((-0.02, 1.0, -0.06)).normalized(), "lens": float(opt("--기준렌즈", "24"))}
if opt("--무대", "") == "산미겔":     # 산 미겔 3D 안뜰(멕시코 옛 저택, CC BY 3.0) 낮 — 실사3D/산미겔무대.py (사용자 2026-12-05 '산 미겔 배경으로 연주샷')
    _sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "산미겔무대.py"); _sm = {"__file__": _sp, "__name__": "산미겔무대"}; exec(open(_sp, encoding="utf-8").read(), _sm)
    _sm["load"](sc, opt("--자리", "분수앞"), float(opt("--인물옆", "0")), float(opt("--해높이", "38")), float(opt("--해방향", "150")), float(opt("--하늘빛", "1.0")), float(opt("--길폭", "1.3")), float(opt("--길길이", "6.5")), abs(float(opt("--인물옆", "0")))); bpy.context.view_layer.update()
    BISTRO_CAM = {"loc": V((0.25, -float(opt("--카메라거리", "3.8")), 1.45)), "fwd": V((-0.02, 1.0, -0.06)).normalized(), "lens": float(opt("--기준렌즈", "24"))}
if opt("--무대", "") == "우주돔":     # 건물 없이 둥근 단상 + 어안 우주 그림 반구 돔 (사용자 2026-12-06 '무대는 없이 테스트') — 실사3D/안뜰밤무대.py 의 build_dome
    _sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "안뜰밤무대.py"); _an = {"__file__": _sp, "__name__": "안뜰밤무대"}; exec(open(_sp, encoding="utf-8").read(), _an)
    if "--하늘그림" not in a: a += ["--하늘그림", os.path.join(os.path.dirname(os.path.abspath(__file__)), "안뜰밤", "우주돔_어안.jpg")]
    _an["build_dome"](sc, opt); bpy.context.view_layer.update(); _an["post"](sc, float(opt("--빛번짐", "0.3")))
SEASON = None
if "--계절" in a:                    # 봄 → 가을 계절 전환 (사용자 2026-12-07 「꽃밭 소풍」 '계절이 서서히 바뀜') — 실사3D/계절전환.py
    _sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "계절전환.py"); _se = {"__file__": _sp, "__name__": "계절전환"}; exec(open(_sp, encoding="utf-8").read(), _se)
    SEASON = _se["build"](sc, opt, objs, a)
    BISTRO_CAM = {"loc": V((0.25, -float(opt("--카메라거리", "4.5")), 1.45)), "fwd": V((-0.02, 1.0, -0.06)).normalized(), "lens": float(opt("--기준렌즈", "24"))}
if opt("--무대", "") == "안뜰밤":     # 산 미겔을 닮은 밤 공연 안뜰(직접 지은 무대, 출처 표시 없음) — 실사3D/안뜰밤무대.py (사용자 2026-12-06 '산 미겔 닮은 새 무대 · 밤 공연 조명')
    _sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "안뜰밤무대.py"); _an = {"__file__": _sp, "__name__": "안뜰밤무대"}; exec(open(_sp, encoding="utf-8").read(), _an)
    _an["build"](sc, opt); bpy.context.view_layer.update()
    if opt("--분위기", "안뜰") == "우주" or opt("--빛번짐"): _an["post"](sc, float(opt("--빛번짐", "0.3")))   # 우주 분위기는 빛번짐(블룸) 후처리
    if opt("--분위기", "안뜰") == "우주" and opt("--무대움직임", "on") == "on": STAGE_ANIM = lambda t_: _an["animate"](sc, t_, float(opt("--돔회전", "0.8")))   # 영상: 하늘 돔 돌기·수정 색·모양 바뀜
    BISTRO_CAM = {"loc": V((0.25, -float(opt("--카메라거리", "4.5")), 1.45)), "fwd": V((-0.02, 1.0, -0.06)).normalized(), "lens": float(opt("--기준렌즈", "24"))}
if opt("--무대", "") == "중세마을":   # 저녁 환타지 중세 마을 광장 (사용자 2026-12-07 '기타연주샷') — 실사3D/중세마을만들기.py 를 무대로(--마을자리 x,y 가 인물 자리, --세월·--환상·--저녁 그대로 넘어감)
    _sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "중세마을만들기.py"); _mv = {"__file__": _sp, "__name__": "중세마을", "STAGE_ARGS": a + (["--마을자리", "0.5,-3"] if "--마을자리" not in a else [])}
    exec(open(_sp, encoding="utf-8").read(), _mv); bpy.context.view_layer.update()
    BISTRO_CAM = {"loc": V((0.25, -float(opt("--카메라거리", "4.2")), 1.45)), "fwd": V((-0.02, 1.0, -0.06)).normalized(), "lens": float(opt("--기준렌즈", "28"))}
# 가닥 머리(사용자 2026-12-01): <인물>.긴머리.json 이 있는 GLB 만 (지금은 여자아나운서2 — 예전 5번은 2026-12-03 사용자 결정으로 브릿지 모델(Rocketbox Female_Adult_07)로 교체) — 실사3D/긴머리.py, 바람은 FPV 샷에서 blow()
HAIR = None; _hs = {}
if "--긴머리끔" not in a:
    _hp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "긴머리.py"); _hs = {"__file__": _hp}; exec(open(_hp, encoding="utf-8").read(), _hs)
    HAIR = _hs["add_long_hair"](os.path.abspath(glb), [o for o in objs if o.type == "MESH" and not o.name.startswith("Icosphere")], arm)
    _sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "옆머리.py"); _ss = {"__file__": _sp}; exec(open(_sp, encoding="utf-8").read(), _ss)   # 묶은 머리 + 옆 잔머리 (<인물>.옆머리.json, 2026-12-03 Rocketbox 07)
    _ss["add_side_hair"](os.path.abspath(glb), [o for o in objs if o.type == "MESH" and not o.name.startswith("Icosphere")], arm)
bpy.context.view_layer.update()
def area(name, loc, power, size, aim=(0, 0, 1.1), color=(1, 1, 1)):
    L = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA")); L.data.energy = power; L.data.size = size; L.data.color = color; sc.collection.objects.link(L)
    L.location = loc; L.rotation_euler = (V(aim) - V(loc)).to_track_quat("-Z", "Y").to_euler()
def spot(name, loc, power, size_deg, aim, color=(1, 1, 1), blend=0.35):
    L = bpy.data.objects.new(name, bpy.data.lights.new(name, "SPOT")); L.data.energy = power; L.data.spot_size = math.radians(size_deg); L.data.spot_blend = blend
    L.data.shadow_soft_size = 0.05; L.data.color = color; sc.collection.objects.link(L); L.location = loc; L.rotation_euler = (V(aim) - V(loc)).to_track_quat("-Z", "Y").to_euler(); return L
if opt("--조명", "렘브란트") == "무대":
    # 무대 조명 (사용자 2026-11-29 '주인공만 비추는 무대조명, 빛이 비치는 영역이 영화 장면처럼'): 위 앞에서 따뜻한 스포트라이트 하나, 뒤에서 푸른 윤곽 스포트,
    # 바닥에 둥근 빛 웅덩이, 공기 중 옅은 안개로 빛줄기가 보이게. 주변은 거의 검게
    wd.node_tree.nodes["Background"].inputs[0].default_value = (0.0015, 0.0018, 0.003, 1)
    # 주 조명 = 렘브란트 각도(얼굴 기준 카메라 왼쪽 45°·위 45°) 스포트, 역광 = 뒤 오른쪽 위에서 푸르스름하게(머리·어깨 윤곽), 보조는 아주 약하게
    #   (사용자 2026-11-29: 얼굴이 너무 밝음 → '조명은 렘브란트, 역광도 좀 있는 게 낫지 않아?')
    SPW = float(opt("--빛", "750")); fz = 1.50; dk = 2.6; hk = dk * math.cos(math.radians(45))      # 얼굴 조명 낮춤 (사용자 2026-11-29: 1500 → 1200 → 750 '얼굴이 너무 밝아 인형처럼 보임')
    KA, KE = math.radians(float(opt("--빛방향", "-45"))), math.radians(float(opt("--빛높이", "45")))   # 주 조명 방향: 카메라 기준 좌우(− 왼쪽, + 오른쪽, 180 = 뒤)·높이 (사용자 2026-11-29 '조명 방향은 바꿔도 돼')
    hk = dk * math.cos(KE)
    spot("무대주", (hk * math.sin(KA), -hk * math.cos(KA), fz + dk * math.sin(KE)), SPW, 30, (0, 0, float(opt("--빛중심", "1.05"))), color=(1.0, 0.88, 0.72))   # 중심을 가슴 쪽으로 — 얼굴은 빛 가장자리에서 부드럽게
    spot("역광", (0.9, 2.0, 3.3), SPW * float(opt("--역광", "0.8")), 24, (0, 0, 1.35), color=(0.65, 0.78, 1.0))
    area("무대보조", (1.9, -2.2, 1.3), SPW * 0.012, 2.0, aim=(0, 0, 1.3), color=(0.9, 0.94, 1.0))
    bpy.ops.mesh.primitive_plane_add(size=16, location=(0, 0, 0)); fl_ = bpy.context.object; fm_ = bpy.data.materials.new("무대바닥"); fm_.use_nodes = True
    fb_ = fm_.node_tree.nodes["Principled BSDF"]; fb_.inputs["Base Color"].default_value = (0.035, 0.03, 0.028, 1); fb_.inputs["Roughness"].default_value = float(opt("--바닥거칠기", "0.35")); fl_.data.materials.append(fm_)   # 배경벽 앞에선 0.85 (반짝이는 바닥에 벽 그림이 비쳐 소용돌이 얼룩처럼 보였음)
    if "--바닥무광" in a: fb_.inputs["Roughness"].default_value = 1.0; fb_.inputs["Specular IOR Level"].default_value = 0.05   # 반사 없는 무대 바닥 (배경막이 비쳐 가로 띠가 생겼음)
    if opt("--무대바닥", "") == "마루":                               # 한옥 마루처럼 짙은 나무 널판 (사용자 2026-11-30 '고급스럽게', 한옥마을 배경)
        nt_f = fm_.node_tree; tcf = nt_f.nodes.new("ShaderNodeTexCoord"); mpf = nt_f.nodes.new("ShaderNodeMapping"); mpf.inputs["Scale"].default_value = (0.8, 6.0, 1.0)
        bk = nt_f.nodes.new("ShaderNodeTexBrick"); bk.inputs["Color1"].default_value = (0.16, 0.075, 0.03, 1); bk.inputs["Color2"].default_value = (0.11, 0.05, 0.02, 1)
        bk.inputs["Mortar"].default_value = (0.02, 0.01, 0.005, 1); bk.inputs["Mortar Size"].default_value = 0.008; bk.inputs["Brick Width"].default_value = 1.6; bk.inputs["Row Height"].default_value = 0.5; bk.offset = 0.37
        wvf = nt_f.nodes.new("ShaderNodeTexWave"); wvf.wave_type = "BANDS"; wvf.bands_direction = "X"; wvf.inputs["Scale"].default_value = 2.0; wvf.inputs["Distortion"].default_value = 8.0
        mxf = nt_f.nodes.new("ShaderNodeMix"); mxf.data_type = "RGBA"; mxf.blend_type = "MULTIPLY"; mxf.inputs["Factor"].default_value = 0.25
        nt_f.links.new(tcf.outputs["Object"], mpf.inputs["Vector"]); nt_f.links.new(mpf.outputs["Vector"], bk.inputs["Vector"]); nt_f.links.new(mpf.outputs["Vector"], wvf.inputs["Vector"])
        nt_f.links.new(bk.outputs["Color"], mxf.inputs[6]); nt_f.links.new(wvf.outputs["Color"], mxf.inputs[7]); nt_f.links.new(mxf.outputs[2], fb_.inputs["Base Color"])
        fb_.inputs["Roughness"].default_value = float(opt("--바닥거칠기", "0.8")); fb_.inputs["Specular IOR Level"].default_value = 0.2   # 반질하면 밝은 배경이 거울처럼 비쳤음
    if opt("--무대바닥", "") == "돌":                                 # 성당 돌바닥 (사용자 2026-12-01 성당 연주): 따뜻한 베이지 큰 돌판, 줄눈, 살짝 윤기(빛줄기가 맺힘)
        nt_f = fm_.node_tree; tcf = nt_f.nodes.new("ShaderNodeTexCoord"); mpf = nt_f.nodes.new("ShaderNodeMapping"); mpf.inputs["Scale"].default_value = (1.4, 1.4, 1.0)
        bk = nt_f.nodes.new("ShaderNodeTexBrick"); bk.inputs["Color1"].default_value = (0.42, 0.33, 0.24, 1); bk.inputs["Color2"].default_value = (0.34, 0.27, 0.20, 1)
        bk.inputs["Mortar"].default_value = (0.12, 0.09, 0.07, 1); bk.inputs["Mortar Size"].default_value = 0.006; bk.inputs["Brick Width"].default_value = 0.9; bk.inputs["Row Height"].default_value = 0.6; bk.offset = 0.5
        nt_f.links.new(tcf.outputs["Object"], mpf.inputs["Vector"]); nt_f.links.new(mpf.outputs["Vector"], bk.inputs["Vector"]); nt_f.links.new(bk.outputs["Color"], fb_.inputs["Base Color"])
        fb_.inputs["Roughness"].default_value = float(opt("--바닥거칠기", "0.55")); fb_.inputs["Specular IOR Level"].default_value = 0.3
    if opt("--무대바닥", "") == "흙길":                               # 꽃밭 사이 흙길·풀 (사용자 2026-11-30 꽃밭 배경 3중주): 흙색과 풀색을 얼룩 무늬로 섞음, 무광
        nt_f = fm_.node_tree; tcf = nt_f.nodes.new("ShaderNodeTexCoord"); nz = nt_f.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.6; nz.inputs["Detail"].default_value = 8.0
        crf = nt_f.nodes.new("ShaderNodeValToRGB"); el_ = crf.color_ramp.elements; el_[0].position = 0.42; el_[0].color = (0.42, 0.33, 0.25, 1); el_[1].position = 0.6; el_[1].color = (0.30, 0.38, 0.22, 1)
        nt_f.links.new(tcf.outputs["Object"], nz.inputs["Vector"]); nt_f.links.new(nz.outputs["Fac"], crf.inputs["Fac"]); nt_f.links.new(crf.outputs["Color"], fb_.inputs["Base Color"])
        fb_.inputs["Roughness"].default_value = 1.0; fb_.inputs["Specular IOR Level"].default_value = 0.05
        nt_f.links.new(crf.outputs["Color"], fb_.inputs["Emission Color"]); fb_.inputs["Emission Strength"].default_value = float(opt("--바닥빛", "0.35"))   # 어두운 무대 띠처럼 보였음 → 은은히 밝혀 꽃밭 배경과 이음
    if "--카메라옆" in a: fl_.location.x += float(opt("--카메라옆", "0"))   # 바닥 무늬도 카메라와 같이 (합친 이음매 막기)
    for o_ in bpy.data.objects:                                         # 무대 바닥이 그림자를 받으므로 발밑 투명 원판(그림자만 받는 판)은 끔 — 그 판을 통해 바닥 아래 배경막이 비쳐 보였음 (2026-11-30)
        if o_.type == "MESH" and o_.is_shadow_catcher: o_.hide_render = True        # 조명도 is_shadow_catcher 가 켜져 있어 함께 꺼졌었음(사람이 검게)
    if opt("--안개", "0.012") != "0":
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 2.5)); fog = bpy.context.object; fog.scale = (9, 9, 5); fog.name = "안개"
        vm = bpy.data.materials.new("안개"); vm.use_nodes = True; nt_ = vm.node_tree; nt_.nodes.remove(nt_.nodes["Principled BSDF"])
        pv = nt_.nodes.new("ShaderNodeVolumePrincipled"); pv.inputs["Density"].default_value = float(opt("--안개", "0.012")); pv.inputs["Anisotropy"].default_value = 0.45
        nt_.links.new(pv.outputs[0], nt_.nodes["Material Output"].inputs["Volume"]); fog.data.materials.append(vm)
        sc.cycles.volume_step_rate = 4.0; sc.cycles.volume_max_steps = 64
    if "--빛갈래" in a:
        # 빛의 갈래 (사용자 2026-12-01 '드라마틱한 영상, 빛의 갈래도 잘 보이게' — 성당 스테인드글라스): 뒤쪽 높은 창에서 비스듬히 내려오는 좁은 빛줄기 몇 개,
        #   안개 속에서 줄기가 보임. 창 색처럼 금빛·장밋빛·푸른빛. --빛갈래 세기(기본 1.0), 안개는 --안개 0.03 쯤 함께
        GR = float(opt("--빛갈래", "1.0"))
        #   왼쪽 뒤 높은 창 → 오른쪽 앞 바닥으로 비스듬히 (수직이면 흐린 기둥처럼만 보였음): 좁은 빛(4°)·가장자리 또렷하게
        for k_, (x_, y_, z_, ax_, col_) in enumerate(((-3.6, 3.0, 4.9, (-0.2, -0.4, 0.0), (1.0, 0.80, 0.50)), (-3.9, 1.9, 4.9, (-0.5, -1.0, 0.0), (1.0, 0.62, 0.52)),
                                                     (-3.3, 4.1, 4.9, (0.35, 0.6, 0.0), (0.62, 0.74, 1.0)), (-4.2, 0.8, 4.9, (0.4, -1.4, 0.0), (1.0, 0.86, 0.6)))):
            L_ = spot(f"빛갈래{k_}", (x_, y_, z_), 9000 * GR, float(opt("--빛갈래폭", "4.5")), ax_, color=col_, blend=0.06); L_.data.shadow_soft_size = 0.03
if "--무대배경" in a:
    # 무대 뒤에 세운 평평한 배경막 (사용자 2026-11-30 '가을 배경이 낫겠어, 무대 배경처럼 세워줘'): 마루 무대 끝(--막거리 m 뒤)에 그림 한 장을 똑바로 세움,
    #   너비 --막너비 m(높이는 그림 비율), 바닥에 붙여 세움. 스스로 은은히 빛나고(--막빛) 조명도 받음. --카메라옆 만큼 함께 옮김(사람마다 따로 찍어 합쳐도 같은 자리)
    _bi = bpy.data.images.load(os.path.abspath(opt("--무대배경", ""))); BW_ = float(opt("--막너비", "6.6")); BH_ = BW_ * _bi.size[1] / _bi.size[0]; BY_ = float(opt("--막거리", "2.5"))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(float(opt("--카메라옆", "0")), BY_, BH_ / 2 + float(opt("--막높이", "0")))); bd_ = bpy.context.object; bd_.name = "배경막"
    bd_.rotation_euler = (math.pi / 2, 0, 0); bd_.scale = (BW_, BH_, 1); bd_.visible_shadow = False
    XST = float(opt("--막늘림", "1"))                                   # 판만 양옆으로 늘림(그림 크기는 그대로, 바깥은 그림 가장자리 색을 이어 씀) — 한 사람 장면에서 카메라가 옆으로 가면 막 끝이 보여 검게 비었음 (2026-11-30)
    bd_.scale.x *= XST
    bm_m = bpy.data.materials.new("배경막"); bm_m.use_nodes = True; nb = bm_m.node_tree; pb_ = nb.nodes["Principled BSDF"]; ti_b = nb.nodes.new("ShaderNodeTexImage"); ti_b.image = _bi; ti_b.extension = "EXTEND"
    if XST != 1:
        tcb = nb.nodes.new("ShaderNodeTexCoord"); mpb = nb.nodes.new("ShaderNodeMapping"); mpb.inputs["Scale"].default_value = (XST, 1, 1); mpb.inputs["Location"].default_value = (-(XST - 1) / 2, 0, 0)
        nb.links.new(tcb.outputs["UV"], mpb.inputs["Vector"]); nb.links.new(mpb.outputs["Vector"], ti_b.inputs["Vector"])
    hs_b = nb.nodes.new("ShaderNodeHueSaturation"); hs_b.inputs["Saturation"].default_value = float(opt("--막채도", "0.7")); hs_b.inputs["Value"].default_value = float(opt("--막밝기", "0.85"))   # 배경이 너무 진했음 (사용자 2026-11-30)
    nb.links.new(ti_b.outputs["Color"], hs_b.inputs["Color"])
    fd_b = nb.nodes.new("ShaderNodeMix"); fd_b.data_type = "RGBA"; fd_b.inputs["Factor"].default_value = float(opt("--막바램", "0"))   # 빛바랜 느낌: 옅은 미색을 섞음 (사용자 2026-11-30 '빛바랜 느낌, 연한 색')
    fd_b.inputs[7].default_value = (0.80, 0.76, 0.70, 1); nb.links.new(hs_b.outputs["Color"], fd_b.inputs[6])
    if "--밤" in a and opt("--막밤", "1") != "0":                    # 밤 (사용자 2026-11-30 '전체적으로 밤 분위기'): 배경막을 어둡고 푸른 밤빛으로 (--막밤 0: 이미 밤인 그림은 색 그대로)
        nt_n = nb.nodes.new("ShaderNodeMix"); nt_n.data_type = "RGBA"; nt_n.blend_type = "MULTIPLY"; nt_n.inputs["Factor"].default_value = 1.0
        nt_n.inputs[7].default_value = (0.30, 0.36, 0.62, 1); nb.links.new(fd_b.outputs[2], nt_n.inputs[6]); fd_b = nt_n
    nb.links.new(fd_b.outputs[2], pb_.inputs["Base Color"]); nb.links.new(fd_b.outputs[2], pb_.inputs["Emission Color"]); pb_.inputs["Emission Strength"].default_value = float(opt("--막빛", "0.6")); pb_.inputs["Roughness"].default_value = 0.9
    if float(opt("--막불투명", "1")) < 1:                            # 반쯤 비치게 (사용자 2026-11-30 '불투명도를 조절해서') — 뒤의 어두운 무대와 섞임
        tr_b = nb.nodes.new("ShaderNodeBsdfTransparent"); mx_b = nb.nodes.new("ShaderNodeMixShader"); mx_b.inputs["Fac"].default_value = float(opt("--막불투명", "1"))
        out_b = nb.nodes["Material Output"]; nb.links.new(tr_b.outputs[0], mx_b.inputs[1]); nb.links.new(pb_.outputs[0], mx_b.inputs[2]); nb.links.new(mx_b.outputs[0], out_b.inputs["Surface"])
    bd_.data.materials.append(bm_m)
if "--배경벽" in a:
    # 주인공을 빙 둘러싼 반투명 그림 벽 (사용자 2026-11-29 '위스키다르 가는 길처럼 주인공 주변에 벽으로 반투명 그림이 둘러 있는')
    #   둥근 벽(반지름 --벽반지름 2.4m, 높이 3m)에 그림을 --벽반복 3 번 이어 붙임, 어둠 속에서 은은하게 빛나고(--벽빛) 반쯤 비침(--벽불투명 0.45)
    import bmesh as _bm
    WR, WH, WN = float(opt("--벽반지름", "2.8")), float(opt("--벽높이", "2.6")), int(opt("--벽반복", "4")); seg = 144     # 반복은 짝수: 좌우로 번갈아 뒤집어 이어서 이음매 없음
    me_ = bpy.data.meshes.new("그림벽"); bm_ = _bm.new(); uvl = bm_.loops.layers.uv.new()
    ARCW = "--벽각도" in a                                              # 펼친 파노라마 한 장을 인물 뒤 활 모양 벽으로 (사용자 2026-11-30 제미나이 절벽 그림): 각도·크기는 그림 비율로, 그림의 지평선이 눈높이에
    if ARCW:
        _im = bpy.data.images.load(os.path.abspath(opt("--배경벽", ""))); _asp = _im.size[0] / _im.size[1]
        ARC = math.radians(float(opt("--벽각도", "200"))); WH = WR * ARC / _asp; HZ = float(opt("--벽지평선", "0.68"))   # 지평선 = 그림 아래에서 몇 % 높이
        Z0 = float(opt("--눈높이", "1.35")) - HZ * WH; WN = 1
        th = lambda k: math.pi - ARC / 2 + ARC * k / seg
        ring = [(bm_.verts.new((WR * math.sin(th(k)), -WR * math.cos(th(k)), Z0)), bm_.verts.new((WR * math.sin(th(k)), -WR * math.cos(th(k)), Z0 + WH))) for k in range(seg + 1)]
    else:
        ring = [(bm_.verts.new((WR * math.sin(2 * math.pi * k / seg), -WR * math.cos(2 * math.pi * k / seg), 0)), bm_.verts.new((WR * math.sin(2 * math.pi * k / seg), -WR * math.cos(2 * math.pi * k / seg), WH))) for k in range(seg + 1)]
    for k in range(seg):
        f_ = bm_.faces.new((ring[k][0], ring[k + 1][0], ring[k + 1][1], ring[k][1]))
        if ARCW:
            for lp, uv in zip(f_.loops, ((1 - k / seg, 0), (1 - (k + 1) / seg, 0), (1 - (k + 1) / seg, 1), (1 - k / seg, 1))): lp[uvl].uv = uv
            continue
        pp = (lambda t: 1 - abs((t % 2.0) - 1)) if opt("--벽거울", "예") == "예" else (lambda t: t % 1.0)   # 거울로 번갈아 / 그대로 이어서(파노라마)
        u0, u1 = pp(k / seg * WN), pp((k + 1) / seg * WN)
        if u1 < u0 and opt("--벽거울", "예") != "예": u1 = 1.0
        for lp, uv in zip(f_.loops, ((u0, 0), (u1, 0), (u1, 1), (u0, 1))): lp[uvl].uv = uv
    for f_ in bm_.faces:                                                      # 면 방향 = 안쪽(주인공 쪽)
        if f_.normal.dot(-f_.calc_center_median().copy().to_2d().to_3d()) < 0: f_.normal_flip()
    bm_.to_mesh(me_); bm_.free(); wall = bpy.data.objects.new("그림벽", me_); sc.collection.objects.link(wall)
    if "--카메라옆" in a: wall.location.x += float(opt("--카메라옆", "0"))   # 두 사람 합주: 벽도 카메라와 같이 옮김 → 사람마다 따로 찍어도 배경이 똑같이 찍혀 합친 이음매가 안 보임
    wm_ = bpy.data.materials.new("그림벽"); wm_.use_nodes = True; nt_ = wm_.node_tree; nt_.nodes.remove(nt_.nodes["Principled BSDF"])
    ti = nt_.nodes.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load(os.path.abspath(opt("--배경벽", ""))); ti.extension = "REPEAT"
    em = nt_.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = float(opt("--벽빛", "0.25"))
    df = nt_.nodes.new("ShaderNodeBsdfDiffuse"); ad = nt_.nodes.new("ShaderNodeAddShader"); tr = nt_.nodes.new("ShaderNodeBsdfTransparent"); mx = nt_.nodes.new("ShaderNodeMixShader")
    # 카메라 쪽 앞벽(바깥면이 보임 = 뒷면)은 옅게, 주인공 뒤 벽(안쪽면)은 진하게 — 앞벽이 주인공을 가렸음
    #   앞벽 판정 = 벽 점 위치(가로)와 카메라 쪽 방향(Incoming)이 같은 쪽이면 앞벽 — 면 방향으로 가렸더니 뒤에서 찍을 때 반대로 나왔음
    geo = nt_.nodes.new("ShaderNodeNewGeometry"); xy = nt_.nodes.new("ShaderNodeVectorMath"); xy.operation = "MULTIPLY"; xy.inputs[1].default_value = (1, 1, 0)
    dt = nt_.nodes.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"; mr = nt_.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.3; mr.inputs["From Max"].default_value = 0.3
    mr.inputs["To Min"].default_value = float(opt("--벽불투명", "0.7")); mr.inputs["To Max"].default_value = float(opt("--앞벽불투명", "0"))
    nt_.links.new(geo.outputs["Position"], xy.inputs[0]); nt_.links.new(xy.outputs["Vector"], dt.inputs[0]); nt_.links.new(geo.outputs["Incoming"], dt.inputs[1])
    nt_.links.new(dt.outputs["Value"], mr.inputs["Value"]); nt_.links.new(mr.outputs["Result"], mx.inputs["Fac"])
    for o_, i_ in ((ti.outputs["Color"], em.inputs["Color"]), (ti.outputs["Color"], df.inputs["Color"]), (em.outputs[0], ad.inputs[0]), (df.outputs[0], ad.inputs[1]),
                   (tr.outputs[0], mx.inputs[1]), (ad.outputs[0], mx.inputs[2]), (mx.outputs[0], nt_.nodes["Material Output"].inputs["Surface"])): nt_.links.new(o_, i_)
    wall.data.materials.append(wm_); wall.visible_shadow = False
    if ARCW and opt("--벽바닥", "그림") != "없음":                       # --벽바닥 없음: 비춘 그림 바닥 대신 무대 바닥(--무대바닥 마루) — 두 사람 합주에서 바닥 그림 조각이 얼룩·이음매로 보였음
        # 바닥 = 벽 그림을 눈 위치에서 비춘 것 (벽 아래 그림 속 풀밭이 발밑까지 이어짐, 그림자도 받음) — 그림자만 받는 판은 벽을 가려 바닥이 검게 나왔음
        EYE = float(opt("--눈높이", "1.35"))
        bpy.ops.mesh.primitive_circle_add(vertices=96, radius=WR * 0.995, fill_type="NGON", location=(0, 0, 0)); fd = bpy.context.object; fd.name = "Plane"
        fm = bpy.data.materials.new("벽그림바닥"); fm.use_nodes = True; fn = fm.node_tree; fn.nodes.clear(); L_ = fn.links.new
        def M(op, a_=None, b_=None, va=None, vb=None):
            n_ = fn.nodes.new("ShaderNodeMath"); n_.operation = op
            if a_ is not None: L_(a_, n_.inputs[0])
            elif va is not None: n_.inputs[0].default_value = va
            if b_ is not None: L_(b_, n_.inputs[1])
            elif vb is not None: n_.inputs[1].default_value = vb
            return n_.outputs[0]
        gg = fn.nodes.new("ShaderNodeNewGeometry"); sx = fn.nodes.new("ShaderNodeSeparateXYZ"); L_(gg.outputs["Position"], sx.inputs[0])
        X, Y = sx.outputs["X"], sx.outputs["Y"]
        r_ = M("SQRT", M("ADD", M("MULTIPLY", X, X), M("MULTIPLY", Y, Y)))
        zc = M("MULTIPLY", M("SUBTRACT", None, M("DIVIDE", None, r_, va=WR), va=1.0), vb=EYE)          # 벽에 닿는 높이 = 눈높이·(1 − R/r)
        v_ = M("DIVIDE", M("SUBTRACT", zc, vb=Z0), vb=WH)
        th_ = M("ARCTAN2", X, M("MULTIPLY", Y, vb=-1.0))
        th_ = M("ADD", th_, M("MULTIPLY", M("LESS_THAN", th_, vb=0.0), vb=2 * math.pi))               # 0..2π
        u_ = M("PINGPONG", M("SUBTRACT", None, M("DIVIDE", M("SUBTRACT", th_, vb=math.pi - ARC / 2), vb=ARC), va=1.0), vb=1.0)
        # 발 가까이(반지름 --바닥근처 m 안)는 그림 아래 가운데 풀밭 조각을 바닥에 평평하게 깔아 씀 (비춘 그림이 발밑에서 부채꼴로 늘어졌음)
        RN = float(opt("--바닥근처", "4.5")); TS = float(opt("--풀조각", "0.35"))
        up = M("ADD", M("MULTIPLY", M("FRACT", M("MULTIPLY", X, vb=TS)), vb=0.18), vb=0.41)
        vp = M("ADD", M("MULTIPLY", M("FRACT", M("MULTIPLY", Y, vb=TS)), vb=0.14), vb=0.05)
        bl = fn.nodes.new("ShaderNodeMapRange"); bl.interpolation_type = "SMOOTHSTEP"; FLOOR_BL[0] = (bl, RN); bl.inputs["From Min"].default_value = RN * 0.35; bl.inputs["From Max"].default_value = RN * 1.2; L_(r_, bl.inputs["Value"])
        u_ = M("ADD", M("MULTIPLY", up, M("SUBTRACT", None, bl.outputs["Result"], va=1.0)), M("MULTIPLY", u_, bl.outputs["Result"]))
        v_ = M("ADD", M("MULTIPLY", vp, M("SUBTRACT", None, bl.outputs["Result"], va=1.0)), M("MULTIPLY", v_, bl.outputs["Result"]))
        cb = fn.nodes.new("ShaderNodeCombineXYZ"); L_(u_, cb.inputs[0]); L_(v_, cb.inputs[1])
        ft = fn.nodes.new("ShaderNodeTexImage"); ft.image = _im; ft.extension = "EXTEND"; L_(cb.outputs[0], ft.inputs["Vector"])
        fe = fn.nodes.new("ShaderNodeEmission"); fe.inputs["Strength"].default_value = float(opt("--벽빛", "1.0")) * 0.75
        fdf = fn.nodes.new("ShaderNodeBsdfDiffuse"); fad = fn.nodes.new("ShaderNodeAddShader"); fo = fn.nodes.new("ShaderNodeOutputMaterial")
        dm = fn.nodes.new("ShaderNodeMix"); dm.data_type = "RGBA"; dm.blend_type = "MULTIPLY"; dm.inputs["Factor"].default_value = 1.0; dm.inputs[7].default_value = (0.35, 0.35, 0.35, 1)
        L_(ft.outputs["Color"], fe.inputs["Color"]); L_(ft.outputs["Color"], dm.inputs[6]); L_(dm.outputs[2], fdf.inputs["Color"])
        L_(fe.outputs[0], fad.inputs[0]); L_(fdf.outputs[0], fad.inputs[1]); L_(fad.outputs[0], fo.inputs["Surface"])
        fd.data.materials.append(fm)
if opt("--조명", "렘브란트") in ("무대", "없음"):   # 없음 = 스튜디오 빛 없이 무대 소품의 빛만 (사용자 2026-12-03 비 골목 — 무대 조명의 바닥판이 분홍 얼룩으로 보였음)
    if "--렘브란트빛" in a:                                              # 사진 무대 밤 장면에서 주인공에게만 렘브란트 조명 (사용자 2026-12-04 '주인공 쪽에는 렘브란트 조명') — 사진(배경)은 스스로 빛나는 재질이라 영향 없음
        #   주광 = 얼굴 기준 카메라 쪽 45°·위 45° 작은 광원(또렷한 그림자 → 그늘진 뺨에 빛 삼각형), 따뜻한 색(카페 창 불빛에서 온 빛처럼), 보조광 없음(그늘은 어둡게), 반대쪽 뒤에서 아주 약한 윤곽광
        RB_ = float(opt("--렘브란트빛", "120")); sd_ = -1 if opt("--렘브란트방향", "오른") == "왼" else 1; fz_ = 1.42 if "--앉기" in a else 1.5; dk_ = 2.2
        cf_ = V((PHOTO["CAM"]["fwd"].x, PHOTO["CAM"]["fwd"].y, 0)).normalized() if PHOTO and "CAM" in PHOTO else V((0, 1, 0)); cr_ = V((cf_.y, -cf_.x, 0)).normalized()          # 카메라가 보는 방향 · 카메라 오른쪽
        hz_ = dk_ * math.cos(math.radians(45)); kp_ = (-cf_ * math.cos(math.radians(45)) + cr_ * sd_ * math.sin(math.radians(45))).normalized() * hz_ + V((0, 0, fz_ + dk_ * math.sin(math.radians(45))))
        area("렘브란트주광", tuple(kp_), RB_, 0.6, aim=(0, 0, fz_ - 0.05), color=(1.0, 0.86, 0.68))
        rp_ = cf_ * 1.6 - cr_ * sd_ * 1.0 + V((0, 0, fz_ + 1.0)); area("렘브란트윤곽", tuple(rp_), RB_ * 0.35, 0.8, aim=(0, 0, fz_), color=(0.7, 0.8, 1.0))
elif opt("--조명", "렘브란트") == "가을":
    # 흐린 가을 숲: 빛은 대부분 사진(HDR)에서, 얼굴 쪽에 따뜻한 큰 부드러운 빛 하나(오후 햇살 느낌, --빛 세기·--빛방향)
    KA = math.radians(float(opt("--빛방향", "-35"))); LK = float(opt("--빛", "100"))   # 사용자 2026-12-01 '조명을 좀 더 낮춰, 얼굴이 너무 밝음' (예전 450)
    area("가을햇살", (2.6 * math.sin(KA), -2.6 * math.cos(KA), float(opt("--빛높이", "2.4"))), LK, 1.5, aim=(0, 0, 1.45), color=(1.0, 0.72, 0.45))   # --빛방향 ±90 = 옆빛(측광), --빛높이 = 얼굴 높이 근처
    if opt("--노을해", "2.0") != "0":                                     # 낮게 비치는 노을 해 → 발밑에 길게 그림자 (공중에 떠 보이지 않게)
        sun_ = bpy.data.objects.new("노을해", bpy.data.lights.new("노을해", "SUN")); sun_.data.energy = float(opt("--노을해", "2.0")); sun_.data.angle = math.radians(3)
        sun_.data.color = (1.0, 0.62, 0.35); sc.collection.objects.link(sun_)
        sun_.rotation_euler = (V((0, 0, 0)) - V((1.2, 3.0, 1.35))).to_track_quat("-Z", "Y").to_euler()     # 뒤쪽 오른편 낮은 곳에서 → 그림자가 앞으로
    spot("노을역광", (0.8, 3.0, 1.9), LK * float(opt("--노을역광", "3")), 30, (0, 0, 1.2), color=(1.0, 0.55, 0.25), blend=0.8)   # 6배는 뒷모습에서 머리가 은색·옷이 분홍으로 날아갔음          # 뒤에서 낮게 노을빛 윤곽(머리·어깨)
elif opt("--조명", "렘브란트") == "렘브란트":
    # 렘브란트 조명 (사용자 2026-11-29): 주 조명은 얼굴 기준 카메라 왼쪽 45°·위 45°, 작게(또렷한 그림자 → 그늘진 뺨에 빛 삼각형), 보조는 약하게(약 4:1), 뒤 윤곽 조명
    LK = float(opt("--빛", "230")); fz = 1.50; dk = 2.4; hk = dk * math.cos(math.radians(45))        # 빛 세기 (사용자 2026-11-29 '빛이 너무 밝다': 주 420 → 230)
    area("key", (-hk * math.sin(math.radians(45)), -hk * math.cos(math.radians(45)), fz + dk * math.sin(math.radians(45))), LK, 0.9, aim=(0, 0, fz - 0.05), color=(1.0, 0.96, 0.9))
    area("fill", (1.9, -2.2, 1.3), LK * 0.11, 2.0, aim=(0, 0, 1.3), color=(0.9, 0.94, 1.0))
    area("rim", (1.0, 2.2, 2.4), LK * 0.52, 1.2, aim=(0, 0, 1.3), color=(0.85, 0.9, 1.0))
else:
    area("key", (-1.6, -2.6, 2.6), 380, 1.6); area("fill", (1.9, -2.2, 1.4), 120, 2.0, color=(0.92, 0.95, 1.0)); area("rim", (0.8, 2.2, 2.4), 260, 1.2, aim=(0, 0, 1.2), color=(0.85, 0.9, 1.0))
if "--노을햇살" in a:
    # 해질녘 오후 햇살 (사용자 2026-12-06 '해질녘 오후 햇살이 비치는 마당'): 산 미겔 안뜰은 담에 둘러싸여 하늘의 낮은 해가 담에 막힘 → 흐린 날처럼 보임
    #   ① 낮은 노을 해(SUN, 주황, 담 위·나무에 걸림) ② 인물 뒤 비스듬히 위에서 마당 안으로 들어오는 빛줄기(좁은 스포트, 또렷한 그림자 → 바닥에 긴 그림자·머리카락·기타 테두리가 금빛)
    NH_ = float(opt("--노을햇살", "1.0")); NA_ = math.radians(float(opt("--노을쪽", "35")))      # 노을쪽 = 인물 뒤에서 오른쪽으로 몇 도 (0 = 바로 뒤)
    sd_ = V((math.sin(NA_), math.cos(NA_), 0))
    if "--노을쪽" not in a:                                              # 인물 가슴에서 빛 자리까지 막힘(담·지붕·나무)이 없는 방향을 골라 (뒤쪽에 가까울수록 좋음 = 역광)
        bpy.context.view_layer.update(); dg_ = bpy.context.evaluated_depsgraph_get(); best_ = None
        for dgr_ in sorted(range(-170, 180, 10), key=abs):
            v_ = V((math.sin(math.radians(dgr_)), math.cos(math.radians(dgr_)), 0)); p_ = v_ * 3.6 + V((0, 0, 3.0)); q_ = V((0, 0, 1.3)) + v_ * 0.45
            hit_, *_r = sc.ray_cast(dg_, q_, (p_ - q_).normalized(), distance=(p_ - q_).length)
            if not hit_: best_ = dgr_; break
        if best_ is not None: NA_ = math.radians(best_); sd_ = V((math.sin(NA_), math.cos(NA_), 0))
        print("  노을 빛줄기 방향", best_, "도 (0 = 인물 바로 뒤)")
    sun_ = bpy.data.objects.new("노을해", bpy.data.lights.new("노을해", "SUN")); sun_.data.energy = 3.0 * NH_; sun_.data.angle = math.radians(1.5)
    sun_.data.color = (1.0, 0.58, 0.30); sc.collection.objects.link(sun_)
    sun_.rotation_euler = (-(sd_ * math.cos(math.radians(14)) + V((0, 0, math.sin(math.radians(14)))))).to_track_quat("-Z", "Y").to_euler()
    bp_ = sd_ * 3.6 + V((0, 0, 3.0)); spot("노을빛줄기", tuple(bp_), 900 * NH_, 26, (0, 0, 1.0), color=(1.0, 0.56, 0.28), blend=0.35)
    bpy.data.objects["노을빛줄기"].data.shadow_soft_size = 0.04
if "--광고조명" in a:
    # 광고 촬영식 조명 (사용자 2026-11-30 '배경 어둡고, 조명은 광고 촬영 기법으로'): 큰 소프트박스 주광(앞 왼쪽 위) + 약한 채움광(오른쪽 앞)
    #   + 뒤 양쪽 세로로 긴 윤곽광(스트립, 머리·어깨·기타 테두리) + 머리 위 헤어라이트. 무대 스포트는 약하게(바닥 빛 웅덩이만 은은히). --광고빛 배율
    AK = float(opt("--광고빛", "0.32"))   # 1.0 은 검은 기타까지 하얗게 바랬음
    for n_ in ("무대주", "역광"):
        if n_ in bpy.data.objects: bpy.data.objects[n_].data.energy *= 0.3
    NT = "--밤" in a; RIMC = (0.62, 0.76, 1.0) if NT else (1.0, 0.95, 0.88)          # 밤이면 윤곽광은 달빛처럼 푸르게, 채움은 푸르고 약하게
    if NT: wd.node_tree.nodes["Background"].inputs[0].default_value = (0.002, 0.003, 0.009, 1)
    if "--렘브란트주광" in a:                                          # 주연 얼굴은 렘브란트 각도 (사용자 2026-11-30 '주연들도 렘브란트 각도 조명'): 얼굴 기준 카메라 왼쪽 45°·위 45°, 작은 광원(또렷한 그림자 → 그늘진 뺨에 빛 삼각형)
        rk = 2.4; area("광고주광", (-rk * math.cos(math.radians(45)) * math.sin(math.radians(45)), -rk * math.cos(math.radians(45)) * math.cos(math.radians(45)), 1.5 + rk * math.sin(math.radians(45))),
                       300 * AK * (0.85 if NT else 1), 0.8, aim=(0, 0, 1.45), color=(1.0, 0.9, 0.78) if NT else (1.0, 0.97, 0.93))
    else: area("광고주광", (-1.9, -2.5, 2.4), 520 * AK * (0.85 if NT else 1), 2.2, aim=(0, 0, 1.25), color=(1.0, 0.9, 0.78) if NT else (1.0, 0.97, 0.93))
    area("광고채움", (2.3, -2.2, 1.4), 140 * AK * (0.6 if NT else 1), 2.6, aim=(0, 0, 1.2), color=(0.7, 0.8, 1.0) if NT else (0.96, 0.98, 1.0))
    for nm_, x_ in (("윤곽왼", -1.5), ("윤곽오른", 1.5)):
        L_ = bpy.data.objects.new(nm_, bpy.data.lights.new(nm_, "AREA")); L_.data.shape = "RECTANGLE"; L_.data.size, L_.data.size_y = 0.35, 1.9
        L_.data.energy = 420 * AK * (1.2 if NT else 1); L_.data.color = RIMC; sc.collection.objects.link(L_); L_.location = (x_, 1.4, 1.5)
        L_.rotation_euler = (V((0, 0, 1.25)) - V(L_.location)).to_track_quat("-Z", "Y").to_euler()
    area("헤어라이트", (0.0, 0.7, 3.2), 110 * AK, 0.8, aim=(0, 0, 1.55), color=(1.0, 0.96, 0.9))
    for mt_ in bpy.data.materials:                                         # 바닥은 어둡게 — 주광이 바닥까지 비춰 하얗게 떴음
        if mt_.name == "무대바닥" and mt_.use_nodes:
            for nd_ in mt_.node_tree.nodes:
                if nd_.type == "VALTORGB":
                    for el_ in nd_.color_ramp.elements: el_.color = tuple(c * 0.35 for c in el_.color[:3]) + (1,)
                if nd_.type == "BSDF_PRINCIPLED": nd_.inputs["Emission Strength"].default_value = 0.0
BEACON = None
if "--등대" in a:
    # 등대 불빛 역광 (사용자 2026-11-30 '뒤쪽에 등대 불빛처럼 돌면서 주인공 쪽으로 비추는 역광'): 사람 뒤 높은 곳에서 좁은 스포트가 수평으로 빙빙 돌고,
    #   빛줄기(옅게 빛나는 투명 원뿔)가 함께 돎 — 카메라 쪽(사람 쪽)을 지날 때 머리·어깨 윤곽이 번쩍 밝아짐. 자리는 --카메라옆 만큼 함께 옮김(사람마다 따로 찍어 합쳐도 같은 자리)
    #   --등대 <한 바퀴 초, 기본 6> --등대높이 2.8 --등대거리 2.2(사람 뒤 m) --등대빛 3000
    import bmesh as _bmb
    BX, BY, BZ = float(opt("--카메라옆", "0")), float(opt("--등대거리", "2.2")), float(opt("--등대높이", "2.8"))
    BEAC = bpy.data.objects.new("등대", bpy.data.lights.new("등대", "SPOT")); BEAC.data.energy = float(opt("--등대빛", "3000")); BEAC.data.spot_size = math.radians(14)
    BEAC.data.spot_blend = 0.5; BEAC.data.shadow_soft_size = 0.05; BEAC.data.color = (1.0, 0.93, 0.78); sc.collection.objects.link(BEAC); BEAC.location = (BX, BY, BZ); BEAC.rotation_mode = "XYZ"
    me_b = bpy.data.meshes.new("빛줄기"); bmb = _bmb.new(); LEN, RAD = float(opt("--빛줄기길이", "4.5")), 0.55                        # 꼭짓점(등대)에서 -Z(빛 방향)로 뻗는 원뿔
    tip = bmb.verts.new((0, 0, 0)); ring = [bmb.verts.new((RAD * math.cos(2 * math.pi * k / 24), RAD * math.sin(2 * math.pi * k / 24), -LEN)) for k in range(24)]
    for k in range(24): bmb.faces.new((tip, ring[k], ring[(k + 1) % 24]))
    bmb.to_mesh(me_b); bmb.free(); cone = bpy.data.objects.new("빛줄기", me_b); sc.collection.objects.link(cone); cone.parent = BEAC
    cm = bpy.data.materials.new("빛줄기"); cm.use_nodes = True; nt_c = cm.node_tree; nt_c.nodes.clear(); oc = nt_c.nodes.new("ShaderNodeOutputMaterial")
    tc_c = nt_c.nodes.new("ShaderNodeTexCoord"); sx = nt_c.nodes.new("ShaderNodeSeparateXYZ"); mr_c = nt_c.nodes.new("ShaderNodeMapRange"); mr_c.inputs["From Min"].default_value = -LEN; mr_c.inputs["From Max"].default_value = 0.0
    mr_c.inputs["To Min"].default_value = 0.0; mr_c.inputs["To Max"].default_value = 1.0
    em_c = nt_c.nodes.new("ShaderNodeEmission"); em_c.inputs["Color"].default_value = (1.0, 0.92, 0.75, 1); tr_c = nt_c.nodes.new("ShaderNodeBsdfTransparent"); ad_c = nt_c.nodes.new("ShaderNodeAddShader")
    mt_c = nt_c.nodes.new("ShaderNodeMath"); mt_c.operation = "MULTIPLY"; mt_c.inputs[1].default_value = float(opt("--빛줄기", "0.18"))   # 등대 가까울수록 밝고 멀수록 옅게
    lp_c = nt_c.nodes.new("ShaderNodeLightPath")
    lw_c = nt_c.nodes.new("ShaderNodeLayerWeight"); lw_c.inputs["Blend"].default_value = 0.5; iv_c = nt_c.nodes.new("ShaderNodeMath"); iv_c.operation = "POWER"; iv_c.inputs[1].default_value = 3.0
    sb_c = nt_c.nodes.new("ShaderNodeMath"); sb_c.operation = "SUBTRACT"; sb_c.inputs[0].default_value = 1.0; m2_c = nt_c.nodes.new("ShaderNodeMath"); m2_c.operation = "MULTIPLY"
    nt_c.links.new(lw_c.outputs["Facing"], sb_c.inputs[1]); nt_c.links.new(sb_c.outputs[0], iv_c.inputs[0])          # 빛줄기 가장자리는 옅게(각진 흰 삼각형처럼 보였음)
    nt_c.links.new(mt_c.outputs[0], m2_c.inputs[0]); nt_c.links.new(iv_c.outputs[0], m2_c.inputs[1])
    for o_, i_ in ((tc_c.outputs["Object"], sx.inputs[0]), (sx.outputs["Z"], mr_c.inputs["Value"]), (mr_c.outputs["Result"], mt_c.inputs[0]), (m2_c.outputs[0], em_c.inputs["Strength"]),
                   (em_c.outputs[0], ad_c.inputs[0]), (tr_c.outputs[0], ad_c.inputs[1]), (ad_c.outputs[0], oc.inputs["Surface"])): nt_c.links.new(o_, i_)
    cone.data.materials.append(cm); cone.visible_shadow = False; cone.visible_diffuse = False; cone.visible_glossy = False
    PER = float(opt("--등대", "6"))
    def BEACON(t):                                                       # 수평으로 돎(0초에 카메라 쪽), 살짝 아래를 향함
        th = 2 * math.pi * (t if t is not None else 0.0) / PER
        d_ = V((math.sin(th), -math.cos(th), -0.18)).normalized(); BEAC.rotation_euler = d_.to_track_quat("-Z", "Y").to_euler()
    BEACON(0.0)
# 몸 앞면 (허리 높이 재킷 앞) — 기타 뒤판을 그 앞에
import numpy as np
dg = bpy.context.evaluated_depsgraph_get(); BODY = []; FLOOR0 = 9.0
for o in objs:
    if o.type != "MESH" or o.name.startswith("Icosphere"): continue
    me = o.evaluated_get(dg).to_mesh(); mw = np.array(o.matrix_world); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]; FLOOR0 = min(FLOOR0, float(co[:, 2].min()))
    if not any(k_ in o.name.lower() for k_ in ("bob", "hair", "ponytail", "braid", "eyebrow", "eyelash", "high-poly", "teeth", "tongue")):   # 따로 된 머리카락 물체는 몸으로 안 셈 (MPFB 단발 끝을 어깨 위로 읽어 기타끈이 공중에 떴음, 2026-12-04)
        BODY.append(co[(co[:, 2] > 0.6) & (co[:, 2] < 1.6) & (np.abs(co[:, 0]) < 0.35)])
    o.evaluated_get(dg).to_mesh_clear()
BODY = np.concatenate(BODY); wm = (BODY[:, 2] > 0.88) & (BODY[:, 2] < 1.08) & (np.abs(BODY[:, 0]) < 0.16); front = float(BODY[wm, 1].min())
def body_front(x, z, back=False):                                   # 그 자리(x, 높이) 몸 앞면 y (back=True 면 등 쪽 뒷면 y, 몸이 없으면 None)
    m = (np.abs(BODY[:, 0] - x) < 0.025) & (np.abs(BODY[:, 2] - z) < 0.025)
    return (float(BODY[m, 1].max()) if back else float(BODY[m, 1].min())) if m.any() else None
def body_top(x, y):                                                 # 그 자리 위쪽 끝 높이 (어깨 위)
    m = (np.abs(BODY[:, 0] - x) < 0.025) & (np.abs(BODY[:, 1] - y) < 0.03)
    return float(BODY[m, 2].max()) if m.any() else None
def body_side(z, sgn):                                              # 그 높이 몸 옆 끝 x (sgn=-1 오른쪽, 허리·엉덩이)
    for wy_ in (0.06, 0.12, 0.25, 9.0):                              # 몸 가운데 둘레에서 못 찾으면 범위를 넓힘 (남자모델 2번은 0.06 안에 점이 없어 멈췄음, 2026-12-07)
        m = (np.abs(BODY[:, 2] - z) < 0.02) & (np.abs(BODY[:, 1] - np.median(BODY[:, 1])) < wy_) & (np.abs(BODY[:, 0]) < 0.25)
        if m.any(): return float((BODY[m, 0] * sgn).max() * sgn)
    return 0.16 * sgn
print("허리 앞면 y", round(front, 3))
# ── 재질 ──
def mat(name, col, rough=0.4, metal=0.0, coat=0.0, wood=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if coat: b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.08
    if wood:                                                      # 나뭇결: 결 방향(로컬 x)으로 늘린 물결 + 잡음
        c2, scale_ = wood; tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, scale_, scale_)
        wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "Y"; wv.inputs["Scale"].default_value = 3.0; wv.inputs["Distortion"].default_value = 6.0; wv.inputs["Detail"].default_value = 4.0
        cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (*col, 1); cr.color_ramp.elements[1].color = (*c2, 1)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"]); nt.links.new(wv.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    return m
M_TOP = mat("가문비앞판", (0.40, 0.19, 0.055), 0.6, coat=0.08, wood=((0.30, 0.13, 0.035), 40.0))
M_TOP.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.15     # 앞판을 위로 눕히면 조명이 하얗게 비쳐 나뭇결이 바랬음
M_SIDE = mat("로즈우드옆판", (0.07, 0.022, 0.008), 0.3, coat=0.6, wood=((0.035, 0.011, 0.004), 25.0))
GCOL = opt("--기타색", "와인")   # 기본 = 와인 버스트 (사용자 2026-11-30 '이걸 기본으로', 예전 기본은 나무)          # 기타 색 (사용자 2026-11-30 '기타 색상도 느낌 있는 색상으로' → 선버스트·블랙)
if GCOL == "블랙":                         # 무광에 가까운 검정(살짝 윤기), 옆판도 검정
    M_TOP = mat("블랙앞판", (0.010, 0.010, 0.011), 0.42, coat=0.25); M_SIDE = mat("블랙옆판", (0.010, 0.010, 0.011), 0.38, coat=0.3)
elif GCOL == "선버스트":                    # 빈티지 선버스트: 울림구멍 둘레는 호박색, 가장자리로 갈수록 붉은 갈색 → 거의 검은 갈색 (나뭇결은 살짝)
    M_TOP = mat("선버스트앞판", (0.5, 0.25, 0.06), 0.45, coat=0.5); nt = M_TOP.node_tree; b_ = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = (-0.03, 0, 0); mp.inputs["Scale"].default_value = (1 / 0.27, 1 / 0.205, 1)
    gr = nt.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"; cr = nt.nodes.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements
    el[0].position = 0.0; el[0].color = (0.018, 0.007, 0.003, 1); el[1].position = 0.62; el[1].color = (0.62, 0.33, 0.07, 1)
    e2 = el.new(0.16); e2.color = (0.09, 0.025, 0.008, 1); e3 = el.new(0.36); e3.color = (0.36, 0.11, 0.025, 1)
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "Y"; wv.inputs["Scale"].default_value = 3.0; wv.inputs["Distortion"].default_value = 6.0
    mp2 = nt.nodes.new("ShaderNodeMapping"); mp2.inputs["Scale"].default_value = (1.0, 40.0, 40.0); mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 0.18
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], gr.inputs["Vector"]); nt.links.new(gr.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(tc.outputs["Object"], mp2.inputs["Vector"]); nt.links.new(mp2.outputs["Vector"], wv.inputs["Vector"])
    nt.links.new(cr.outputs["Color"], mx.inputs[6]); nt.links.new(wv.outputs["Color"], mx.inputs[7]); nt.links.new(mx.outputs[2], b_.inputs["Base Color"])
    b_.inputs["Specular IOR Level"].default_value = 0.25
if GCOL in ("와인", "와인버스트"):                                       # 고급 색 (사용자 2026-11-30 '기타 색은 고급스럽게'): 깊은 와인빛 버스트, 거울 같은 광택
    M_TOP = mat("와인앞판", (0.3, 0.02, 0.03), 0.25, coat=1.0); nt = M_TOP.node_tree; b_ = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = (-0.03, 0, 0); mp.inputs["Scale"].default_value = (1 / 0.27, 1 / 0.205, 1)
    gr = nt.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"; cr = nt.nodes.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements
    el[0].position = 0.0; el[0].color = (0.012, 0.002, 0.003, 1); el[1].position = 0.6; el[1].color = (0.36, 0.025, 0.04, 1); e2 = el.new(0.25); e2.color = (0.09, 0.006, 0.01, 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], gr.inputs["Vector"]); nt.links.new(gr.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], b_.inputs["Base Color"])
    b_.inputs["Coat Roughness"].default_value = 0.03; M_SIDE = mat("와인옆판", (0.05, 0.004, 0.006), 0.25, coat=1.0)
    if "--가을" in a:                                                   # 바깥(흐린 하늘): 거울 같은 광택이 하늘을 비춰 앞판이 하얗게 바랬음 (2026-12-01) → 광택 약하게
        b_.inputs["Coat Weight"].default_value = float(opt("--기타광택", "0.25")); b_.inputs["Coat Roughness"].default_value = 0.25; b_.inputs["Roughness"].default_value = 0.45
elif GCOL in ("코아", "코아나무"):                                       # 꿀빛 금색 원목, 진한 나뭇결 + 광택
    M_TOP = mat("코아앞판", (0.42, 0.2, 0.05), 0.3, coat=0.9, wood=((0.2, 0.08, 0.02), 18.0)); M_SIDE = mat("코아옆판", (0.24, 0.1, 0.03), 0.3, coat=0.9, wood=((0.1, 0.04, 0.012), 14.0))
elif GCOL == "스팀펑크":                                                 # 스팀펑크 (사용자 2026-12-03): 짙은 호두나무 버스트(가운데 꿀빛 → 가장자리 거의 검정) + 놋쇠 픽가드·줄감개
    M_TOP = mat("호두앞판", (0.2, 0.09, 0.03), 0.32, coat=0.7, wood=((0.07, 0.03, 0.01), 20.0)); nt = M_TOP.node_tree; b_ = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = (-0.03, 0, 0); mp.inputs["Scale"].default_value = (1 / 0.27, 1 / 0.205, 1)
    gr = nt.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"; cr = nt.nodes.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements
    el[0].position = 0.0; el[0].color = (0.012, 0.005, 0.002, 1); el[1].position = 0.6; el[1].color = (0.32, 0.15, 0.045, 1); e2 = el.new(0.22); e2.color = (0.07, 0.025, 0.008, 1)
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
    lk_ = [l_ for l_ in nt.links if l_.to_socket == b_.inputs["Base Color"]]; wood_ = lk_[0].from_socket if lk_ else None
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], gr.inputs["Vector"]); nt.links.new(gr.outputs["Fac"], cr.inputs["Fac"])
    if wood_ is not None:                                                # 나뭇결을 버스트 색 위에 살짝 (결 색 ÷ 바탕 색 비율로)
        nt.links.new(cr.outputs["Color"], mx.inputs[6]); nt.links.new(wood_, mx.inputs[7]); mx.inputs["Factor"].default_value = 0.35; nt.links.new(mx.outputs[2], b_.inputs["Base Color"])
    else: nt.links.new(cr.outputs["Color"], b_.inputs["Base Color"])
    M_SIDE = mat("호두옆판", (0.03, 0.012, 0.005), 0.3, coat=0.7, wood=((0.012, 0.005, 0.002), 22.0))
elif GCOL in ("피아노블랙", "블랙골드"):                                   # 거울처럼 반짝이는 검정
    M_TOP = mat("피아노블랙앞판", (0.006, 0.006, 0.007), 0.12, coat=1.0); M_SIDE = mat("피아노블랙옆판", (0.006, 0.006, 0.007), 0.12, coat=1.0)
    for m_ in (M_TOP, M_SIDE): m_.node_tree.nodes["Principled BSDF"].inputs["Coat Roughness"].default_value = 0.02
PASTEL_G = {"라벤더": "C9B8EC", "민트": "A8DEC6", "크림": "F3EAD6", "피치": "F7C1A0", "하늘": "A9D4F0", "레몬": "F8E38E", "핑크": "F4B6C8"}   # 파스텔 기타 (사용자 2026-12-04 '기타 색상도 배경·복장과 어울리는 색으로')
def _lin(h): h = h.lstrip("#"); return tuple(((int(h[i:i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4))
if GCOL in PASTEL_G or GCOL.startswith("#"):                               # 칠한 파스텔 몸통(새틴 광택), 옆판은 같은 색 조금 짙게 — --기타색 민트 또는 --기타색 '#A8DEC6'
    c_ = _lin(PASTEL_G.get(GCOL, GCOL)); M_TOP = mat("파스텔앞판", c_, 0.32, coat=0.5); M_SIDE = mat("파스텔옆판", tuple(x * 0.8 for x in c_), 0.32, coat=0.5)
    for m_ in (M_TOP, M_SIDE): m_.node_tree.nodes["Principled BSDF"].inputs["Coat Roughness"].default_value = 0.12
BASS = opt("--기타종류", "통기타") == "베이스"   # 베이스 기타 (사용자 2026-12-14 트로트 반주 4인조): 전자기타 몸통을 1.12배, 목 길이 34인치(86.6cm), 줄 4개(굵고 넓게), 픽업 하나(나뉜 P형), 줄감개 한쪽 4개
ELEC = opt("--기타종류", "통기타") in ("전자", "베이스")   # 전자기타 (사용자 2026-12-06 '기타도 배경에 어울리는 전자기타'): 얇은 통(4.5cm) 두 뿔 몸통, 픽업·손잡이, 가장자리 빛 띠
if ELEC:
    M_CHROME = mat("크롬", (0.85, 0.86, 0.9), 0.12, 1.0); M_PUP = mat("픽업", (0.012, 0.012, 0.014), 0.35); M_PUR = mat("픽업테", (0.02, 0.02, 0.025), 0.2, coat=1.0)
    M_KNOB = mat("손잡이", (0.02, 0.02, 0.024), 0.25, 0.6)
    _ec = _lin(opt("--빛띠색", "4FE3FF")); M_EDGE = bpy.data.materials.new("가장자리빛"); M_EDGE.use_nodes = True; _b = M_EDGE.node_tree.nodes["Principled BSDF"]
    _b.inputs["Base Color"].default_value = (*_ec, 1); _b.inputs["Emission Color"].default_value = (*_ec, 1); _b.inputs["Emission Strength"].default_value = float(opt("--빛띠", "6"))
    if "--기타색" not in a:                                               # 기본 = 우주 메탈릭: 짙은 남보라 + 잔 반짝이(금속 가루), 거울 같은 칠
        M_TOP = mat("우주메탈앞판", (0.03, 0.012, 0.09), 0.35, 0.5, coat=1.0); nt = M_TOP.node_tree; b_ = nt.nodes["Principled BSDF"]; b_.inputs["Coat Roughness"].default_value = 0.03
        tc = nt.nodes.new("ShaderNodeTexCoord"); gr = nt.nodes.new("ShaderNodeTexNoise"); gr.inputs["Scale"].default_value = 6.0; nt.links.new(tc.outputs["Object"], gr.inputs["Vector"])
        cr = nt.nodes.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements; el[0].position = 0.35; el[0].color = (0.02, 0.01, 0.07, 1); el[1].position = 0.7; el[1].color = (0.07, 0.015, 0.14, 1)
        vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 900.0; nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "ADD"; mx.inputs["Factor"].default_value = 0.12
        nt.links.new(gr.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], mx.inputs[6]); nt.links.new(vo.outputs["Color"], mx.inputs[7]); nt.links.new(mx.outputs[2], b_.inputs["Base Color"])
        M_SIDE = M_TOP
    M_DOT = M_EDGE                                                       # 지판 점도 빛나게
else: M_DOT = None
M_NECK = mat("마호가니목", (0.15, 0.05, 0.016), 0.35, coat=0.4, wood=((0.10, 0.032, 0.01), 30.0))
M_FB = mat("흑단지판", (0.012, 0.007, 0.005), 0.6)
M_BLACK = mat("울림구멍", (0.004, 0.003, 0.003), 0.9); M_CREAM = mat("상아", (0.80, 0.74, 0.60), 0.35); M_ROS = mat("로제트", (0.04, 0.018, 0.008), 0.4)
M_PG = mat("픽가드", (0.045, 0.008, 0.003), 0.55, coat=0.08, wood=((0.012, 0.003, 0.0015), 6.0))
M_PG.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.15
M_FRET = mat("프렛", (0.85, 0.83, 0.80), 0.2, 1.0); M_STR = mat("쇠줄", (0.80, 0.80, 0.82), 0.25, 1.0); M_BRONZE = mat("청동줄", (0.78, 0.56, 0.30), 0.3, 1.0)
M_GOLD = mat("금색줄감개", (0.85, 0.62, 0.28), 0.25, 1.0); M_STRAP = mat("가죽끈", (0.022, 0.011, 0.006), 0.5)
if GCOL == "스팀펑크":                                                    # 놋쇠 픽가드(어둡고 거친 광 — 밝으면 연둣빛 얼룩처럼 보였음), 갈색 가죽끈
    M_PG = mat("놋쇠픽가드", (0.26, 0.16, 0.05), 0.55, 1.0); M_STRAP = mat("가죽끈", (0.09, 0.04, 0.016), 0.55)
    for m_ in (M_TOP, M_SIDE):                                           # 밝은 사진 하늘을 비춰 앞판이 잿빛으로 바랬음 → 광택 약하게
        b_ = m_.node_tree.nodes["Principled BSDF"]; b_.inputs["Coat Weight"].default_value = 0.2; b_.inputs["Coat Roughness"].default_value = 0.3; b_.inputs["Roughness"].default_value = 0.5; b_.inputs["Specular IOR Level"].default_value = 0.2
if GCOL in PASTEL_G or GCOL.startswith("#"):                                # 파스텔 기타: 흰 진주빛 픽가드, 끈은 --끈색(기본 크림)
    M_PG = mat("흰픽가드", (0.82, 0.81, 0.79), 0.35, coat=0.3); M_STRAP = mat("천끈", _lin(opt("--끈색", "EFE6D2")), 0.7)
if ELEC: M_GOLD = M_CHROME; M_BRONZE = M_STR                            # 전자기타: 줄감개·끈단추는 크롬, 줄은 모두 쇠줄
# ── 기타 (로컬: x = 꼬리→머리, y = 위쪽 가장자리 방향, z = 앞판 쪽, 몸통 가운데 원점, 깊이 10cm) ──
G = bpy.data.objects.new("기타", None); sc.collection.objects.link(G)
parts = []
def link(o, m=None):
    if m is not None: o.data.materials.clear(); o.data.materials.append(m)
    o.parent = G; parts.append(o); return o
ZT = 0.05; ZFB = ZT + 0.006; NUT = 0.604; SCALE = 0.645
if BASS: NUT, SCALE = 0.824, 0.8665                                  # 브리지(-0.0425)~너트 = 86.6cm
half = [(-0.25, 0.0), (-0.238, 0.095), (-0.195, 0.165), (-0.12, 0.197), (-0.04, 0.178), (0.03, 0.142), (0.075, 0.137), (0.13, 0.147), (0.185, 0.14), (0.228, 0.112), (0.25, 0.06)]
outline = half + [(x, -y) for x, y in reversed(half[1:-1])] + [(0.25, -0.06)]
outline = half[:-1] + [(0.25, 0.06), (0.25, -0.06)] + [(x, -y) for x, y in reversed(half[1:-1])]
def flat_shape(name, pts, depth, z, m):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"; cu.extrude = depth / 2; cu.resolution_u = 24
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1)
    for bp_, (x, y) in zip(sp.bezier_points, pts): bp_.co = (x, y, 0); bp_.handle_left_type = bp_.handle_right_type = "AUTO"
    sp.use_cyclic_u = True; o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); o.location = (0, 0, z)
    for o2 in sc.objects: o2.select_set(False)          # 선택된 인물까지 메쉬로 굳히지 않게 (뼈와 떨어져 자세가 안 먹었음)
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.convert(target="MESH"); o.select_set(False)
    o.data.materials.append(m); return link(o)
E_OUT = [(-0.242, 0.0), (-0.236, 0.075), (-0.205, 0.14), (-0.14, 0.168), (-0.07, 0.15), (-0.01, 0.122), (0.06, 0.128), (0.13, 0.15), (0.185, 0.145), (0.205, 0.122),
         (0.185, 0.09), (0.155, 0.055), (0.15, 0.032), (0.25, 0.03), (0.25, -0.03), (0.15, -0.034), (0.16, -0.065), (0.2, -0.1), (0.21, -0.128), (0.18, -0.148),
         (0.12, -0.152), (0.05, -0.138), (-0.02, -0.142), (-0.09, -0.168), (-0.16, -0.172), (-0.215, -0.14), (-0.238, -0.075)]   # 전자기타 몸통(두 뿔, 위 뿔이 짧음) — 직접 그린 모양
if BASS: E_OUT = [(x * 1.12 if x < 0.2 else x, y * 1.12 if abs(y) > 0.031 else y) for x, y in E_OUT]   # 베이스: 몸통만 크게(목 붙는 자리는 그대로)
if ELEC: body = flat_shape("몸통", E_OUT, 0.045, ZT - 0.0225, M_TOP); body.data.materials.append(M_SIDE)
else: body = flat_shape("몸통", outline, 0.10, 0.0, M_TOP); body.data.materials.append(M_SIDE)
for f in body.data.polygons: f.material_index = 0 if (abs(f.normal.z) > 0.9 and f.center.z > (ZT - 0.0225 if ELEC else 0)) else 1
if os.environ.get("DBG"):
    import collections; print("DBG 몸통 재질", [m_.name for m_ in body.data.materials], collections.Counter((f.material_index, round(f.normal.z, 1), round(f.center.z, 3)) for f in body.data.polygons if abs(f.normal.z) > 0.5).most_common(6))
bpy.context.view_layer.objects.active = body; bpy.ops.object.shade_smooth()
for f in body.data.polygons:
    if abs(f.normal.z) > 0.9: f.use_smooth = False
bev = body.modifiers.new("b", "BEVEL"); bev.width = 0.004; bev.segments = 3
def cyl(name, r, h, loc, m, rot=(0, 0, 0), verts=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=verts); o = bpy.context.object; o.name = name
    bpy.ops.object.shade_smooth(); return link(o, m)
def box(name, x0, x1, w0, w1, z0, z1, m, y=0.0):
    import bmesh
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new((x, y + s * w / 2, z)) for x, w in ((x0, w0), (x1, w1)) for z in (z0, z1) for s in (-1, 1)]
    for f_ in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): bm.faces.new([vs[k] for k in f_])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return link(o, m)
SH = 0.112                                                         # 울림구멍 가운데
if not ELEC:                                                       # 통기타만: 로제트·울림구멍·픽가드·브리지 핀
    cyl("로제트겉", 0.064, 0.0008, (SH, 0, ZT + 0.0003), M_ROS); cyl("로제트상아", 0.059, 0.0009, (SH, 0, ZT + 0.0004), M_CREAM)
    cyl("로제트안", 0.0555, 0.001, (SH, 0, ZT + 0.0005), M_ROS)
    HOLE = opt("--울림구멍", "구멍") == "구멍"
    if not HOLE: cyl("울림구멍", 0.051, 0.0012, (SH, 0, ZT + 0.0006), M_BLACK)
    else:
        # 진짜 구멍 (사용자 2026-12-06 '기타의 울림통은 구멍이 나 있어야 하는 거 아냐?' — 매크로로 보니 검은 원판이 잿빛 판처럼 보였음):
        #   몸통 속을 비우고(앞·뒤·옆판 두께 3mm) 앞판에 구멍을 뚫음 → 구멍 너머로 어두운 속, 안쪽 버팀목·뒤판의 상표 종이가 살짝 보임
        M_IN = mat("속나무", (0.30, 0.19, 0.10), 0.75, wood=((0.18, 0.10, 0.05), 40.0))
        def _cutter(o_):
            parts.remove(o_); o_.hide_render = True; o_.hide_viewport = True; o_.display_type = "WIRE"; return o_
        _inn = _cutter(flat_shape("몸통속", [(x * 0.985, y * 0.968) for x, y in outline], 0.094, 0.0, M_IN))
        _hc = _cutter(cyl("구멍칼", 0.051, 0.04, (SH, 0, ZT), M_IN, verts=96))
        for cut_ in (_inn, _hc):
            bo_ = body.modifiers.new("속비움" if cut_ is _inn else "구멍", "BOOLEAN"); bo_.operation = "DIFFERENCE"; bo_.object = cut_; bo_.solver = "EXACT"
            bo_.material_mode = "TRANSFER"
        for nm_ in ("로제트겉", "로제트상아", "로제트안"):
            rz_ = next(o_ for o_ in parts if o_.name.startswith(nm_)); bo_ = rz_.modifiers.new("구멍", "BOOLEAN"); bo_.operation = "DIFFERENCE"; bo_.object = _hc; bo_.solver = "EXACT"
        for xb_ in (SH + 0.072, SH - 0.075):                                  # 앞판 밑 가로 버팀목
            box("버팀목", xb_ - 0.004, xb_ + 0.004, 0.30, 0.30, ZT - 0.003 - 0.012, ZT - 0.003, M_IN)
        box("상표", SH - 0.035, SH + 0.005, 0.05, 0.05, -0.047, -0.0466, mat("상표종이", (0.62, 0.55, 0.40), 0.8))
    pg = flat_shape("픽가드", [(0.13, -0.052), (0.085, -0.066), (0.03, -0.074), (-0.01, -0.095), (0.0, -0.13), (0.05, -0.135), (0.11, -0.115), (0.15, -0.085)], 0.0008, ZT + 0.0005, M_PG)
    box("브리지", -0.066, -0.036, 0.155, 0.155, ZT, ZT + 0.009, M_FB); box("새들", -0.044, -0.041, 0.074, 0.074, ZT + 0.009, ZT + 0.0125, M_CREAM)
    for k in range(6): cyl(f"핀{k}", 0.0028, 0.006, (-0.058, -0.0265 + k * 0.0106, ZT + 0.0105), M_CREAM, verts=16)
else:                                                              # 전자기타 부품: 쇠 브리지·꼬리판, 험버커 픽업 2개, 손잡이 4개, 토글 스위치, 가장자리 빛 띠
    box("전자브리지", -0.066, -0.036, 0.085, 0.085, ZT, ZT + 0.0115, M_CHROME); box("꼬리판", -0.105, -0.088, 0.09, 0.09, ZT, ZT + 0.009, M_CHROME)
    for k in range(4 if BASS else 6): box(f"새들{k}", -0.047, -0.038, 0.009 if BASS else 0.007, 0.009 if BASS else 0.007, ZT + 0.0115, ZT + 0.0128, M_CHROME, y=(-0.024 + k * 0.016) if BASS else (-0.0265 + k * 0.0106))
    if BASS:                                                       # 나뉜 P형 픽업 하나(두 조각이 엇갈림), 조각마다 자석 4개
        for xc_, yc_ in ((0.075, -0.016), (0.095, 0.016)):
            box("픽업테", xc_ - 0.016, xc_ + 0.016, 0.044, 0.044, ZT, ZT + 0.004, M_PUR, y=yc_); box("픽업", xc_ - 0.012, xc_ + 0.012, 0.036, 0.036, ZT, ZT + 0.0085, M_PUP, y=yc_)
            for k in range(2):
                for dx_ in (-0.005, 0.005): cyl("자석", 0.0024, 0.001, (xc_ + dx_, yc_ - 0.008 + k * 0.016, ZT + 0.0088), M_CHROME, verts=12)
    for xc_ in (() if BASS else (0.005, 0.118)):
        box("픽업테", xc_ - 0.024, xc_ + 0.024, 0.088, 0.088, ZT, ZT + 0.004, M_PUR)
        box("픽업", xc_ - 0.019, xc_ + 0.019, 0.072, 0.072, ZT, ZT + 0.0075, M_PUP)
        for k in range(6):
            for dx_ in (-0.009, 0.009): cyl("자석", 0.0022, 0.001, (xc_ + dx_, -0.0265 + k * 0.0106, ZT + 0.0078), M_CHROME, verts=12)
    for kx_, ky_ in ((-0.115, -0.095), (-0.08, -0.12), (-0.165, -0.085), (-0.13, -0.135)):
        cyl("손잡이", 0.0105, 0.016, (kx_, ky_, ZT + 0.008), M_KNOB, verts=32); cyl("손잡이빛", 0.0108, 0.0015, (kx_, ky_, ZT + 0.0161), M_EDGE, verts=32)
    cyl("스위치받침", 0.007, 0.002, (0.09, 0.115, ZT + 0.001), M_CHROME, verts=20); cyl("스위치", 0.0018, 0.022, (0.09, 0.115, ZT + 0.012), M_CHROME, rot=(0.35, 0, 0), verts=10)
    flat_shape("가장자리빛", [(x * 1.006, y * 1.012) for x, y in E_OUT], 0.0035, ZT - 0.0045, M_EDGE)
if "--손가락매크로허용" not in a and (opt("--구도", "") == "손가락흐름" or ("--컷표" in a and "손가락흐름" in open(opt("--컷표", ""), encoding="utf-8").read())):
    sys.exit("손가락 매크로 샷(손가락흐름)은 쓰지 않음(사용자 결정 2026-12-07 '무슨 의미인지 모르겠으니 사용 금지') — 컷표에서 빼거나, 사용자가 다시 허락하면 --손가락매크로허용")
DUST = None
if "--역광" in a or opt("--구도", "") == "손가락흐름":           # 역광 (사용자 2026-12-06 '줄의 흔들림까지 역광의 느낌도'): 손 너머(줄 위쪽·앞) 따뜻한 빛이 카메라 쪽으로 →
    #   쇠줄이 반짝이는 선으로 빛나고 손가락 가장자리가 밝게 테두리 짐 (기타에 붙어 같이 움직임). --역광 세기(W, 기본 14)
    _bd = bpy.data.lights.new("역광", "AREA"); _bd.energy = float(opt("--역광", "14") if opt("--역광", "14")[0].isdigit() else 14); _bd.size = 0.12; _bd.color = (1.0, 0.74, 0.46)
    _bl = bpy.data.objects.new("역광", _bd); sc.collection.objects.link(_bl); _bl.parent = G
    _bp = V((0.09, 0.45, 0.30)); _bl.location = _bp; _bl.rotation_euler = (V((0.09, -0.02, 0.06)) - _bp).to_track_quat("-Z", "Y").to_euler()
    # 떠다니는 먼지 (사용자 2026-12-06 '줄이 떨면서 미세먼지도 반사되어 비치는 것도 멋질 듯'): 손 둘레 공중에 아주 작은 알갱이(0.15~0.5mm)가
    #   역광을 받아 반짝이며 천천히 떠다님 — 초점 밖 알갱이는 둥근 빛망울로 번짐. --먼지 개수(0 = 끔)
    NDUST = int(opt("--먼지", "220"))
    if NDUST > 0:
        import bmesh as _bm_
        _rg = np.random.default_rng(11); _ms = bpy.data.meshes.new("먼지"); _b = _bm_.new(); _bm_.ops.create_icosphere(_b, subdivisions=1, radius=1.0); _ico = np.array([v.co[:] for v in _b.verts], np.float32)
        _fc = [[v.index for v in f.verts] for f in _b.faces]; _b.free(); _nv = len(_ico)
        _ms.from_pydata([tuple(c) for c in np.tile(_ico, (NDUST, 1))], [], [[i_ + k_ * _nv for i_ in f_] for k_ in range(NDUST) for f_ in _fc]); _ms.update()
        _md = bpy.data.materials.new("먼지빛"); _md.use_nodes = True; _nt = _md.node_tree; _nt.nodes.clear()
        _em = _nt.nodes.new("ShaderNodeEmission"); _em.inputs[0].default_value = (1.0, 0.86, 0.66, 1); _em.inputs[1].default_value = float(opt("--먼지빛", "6"))
        _out = _nt.nodes.new("ShaderNodeOutputMaterial"); _nt.links.new(_em.outputs[0], _out.inputs[0]); _ms.materials.append(_md)
        _do = bpy.data.objects.new("먼지", _ms); sc.collection.objects.link(_do); _do.parent = G; _do.visible_shadow = False
        DUST = dict(o=_do, ico=_ico, n=NDUST, lo=np.array((0.09 - 0.13, -0.11, ZT + 0.005)), span=np.array((0.26, 0.22, 0.17)),
                    p0=_rg.random((NDUST, 3)), vel=_rg.normal(0, 1, (NDUST, 3)) * np.array((0.012, 0.010, 0.006)) + np.array((0.0, 0.0, 0.004)),
                    wa=_rg.uniform(0.002, 0.006, (NDUST, 3)), wf=_rg.uniform(0.15, 0.6, (NDUST, 3)), wp=_rg.uniform(0, 6.28, (NDUST, 3)),
                    r=(_rg.uniform(0.15, 0.5, NDUST) ** 1.0 * 0.001).astype(np.float32))
def wid(x): return 0.0435 + (0.056 - 0.0435) * (NUT - x) / (NUT - 0.163)      # 지판 폭
FB_END = NUT - SCALE * (1 - 2 ** (-20 / 12))
box("지판", FB_END, NUT, wid(FB_END), wid(NUT), ZT, ZFB, M_FB)
nk = box("목", 0.236, NUT, wid(0.25), wid(NUT), ZT - 0.024, ZT, M_NECK); bv = nk.modifiers.new("b", "BEVEL"); bv.width = 0.009; bv.segments = 4
box("뒤꿈치", 0.236, 0.27, wid(0.25), wid(0.27), -0.05, ZT - 0.01, M_NECK)
box("너트", NUT, NUT + 0.005, wid(NUT), wid(NUT), ZFB, ZFB + 0.004, M_CREAM)
for n in range(1, 21):
    x = NUT - SCALE * (1 - 2 ** (-n / 12)); cyl(f"프렛{n}", 0.0011, wid(x), (x, 0, ZFB), M_FRET, rot=(math.pi / 2, 0, 0), verts=12)
for n in (3, 5, 7, 9, 15, 17):
    x = NUT - SCALE * (1 - 2 ** (-(n - 0.5) / 12)); cyl(f"점{n}", 0.003, 0.0006, (x, 0, ZFB + 0.0002), (M_DOT or M_CREAM), verts=20)
x12 = NUT - SCALE * (1 - 2 ** (-11.5 / 12))
for yy in (-0.011, 0.011): cyl("점12", 0.003, 0.0006, (x12, yy, ZFB + 0.0002), (M_DOT or M_CREAM), verts=20)
# 머리(헤드): 너트에서 뒤로 13° 꺾임
HD = bpy.data.objects.new("헤드축", None); sc.collection.objects.link(HD); HD.parent = G; HD.location = (NUT + 0.005, 0, ZFB); HD.rotation_euler = (0, math.radians(13), 0)
hd = box("헤드", 0.0, 0.19, 0.074, 0.088, -0.015, 0.0, M_NECK); hd.parent = HD
hd2 = box("헤드판", 0.0, 0.19, 0.074, 0.088, 0.0, 0.0012, mat("헤드판", (0.03, 0.01, 0.004), 0.55)); hd2.parent = HD
for k in range(4 if BASS else 3):
    xx = (0.035 + k * 0.042) if BASS else (0.045 + k * 0.05)
    for sgn in ((1,) if BASS else (-1, 1)):
        p_ = cyl("줄감개기둥", 0.0035, 0.013, (xx, sgn * 0.026, 0.006), M_GOLD, verts=16); p_.parent = HD
        b_ = cyl("줄감개손잡이", 0.008, 0.006, (xx, sgn * 0.063, -0.008), M_GOLD, rot=(math.pi / 2, 0, 0), verts=24); b_.parent = HD
        s2 = cyl("줄감개축", 0.0025, 0.03, (xx, sgn * 0.048, -0.008), M_GOLD, rot=(math.pi / 2, 0, 0), verts=12); s2.parent = HD
# 줄 6개: 새들 → 너트
STRINGS = {}
for k in range(4 if BASS else 6):
    ys, yn = (-0.024 + k * 0.016, -0.0165 + k * 0.011) if BASS else (-0.0265 + k * 0.0106, -0.0182 + k * 0.0073)
    p0, p1 = V((-0.0425, ys, ZT + 0.0125)), V((NUT, yn, ZFB + 0.0042)); d = p1 - p0
    r = (0.0005, 0.00065, 0.0008, 0.00095)[k] if BASS else (0.00028, 0.00036, 0.00048, 0.00062, 0.00078, 0.00095)[k]
    if "--영상" in a and opt("--줄떨림", "on") == "on":                 # 줄 떨림용: 길이 방향으로 160마디 관 (사용자 2026-12-06 '줄 튕길 때 줄의 흔들림까지')
        NR_, NV_ = 160, 6; me_ = bpy.data.meshes.new(f"줄{k}"); vs_ = []; fs_ = []
        for i_ in range(NR_ + 1):
            for j_ in range(NV_): an_ = 2 * math.pi * j_ / NV_; vs_.append((r * math.cos(an_), r * math.sin(an_), d.length * i_ / NR_))
        for i_ in range(NR_):
            for j_ in range(NV_): fs_.append((i_ * NV_ + j_, i_ * NV_ + (j_ + 1) % NV_, (i_ + 1) * NV_ + (j_ + 1) % NV_, (i_ + 1) * NV_ + j_))
        me_.from_pydata(vs_, [], fs_); me_.update(); o = bpy.data.objects.new(f"줄{k}", me_); sc.collection.objects.link(o); link(o, M_STR if (k < 2 or BASS) else M_BRONZE)
        for f_ in me_.polygons: f_.use_smooth = True
        o.location = p0; o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        Rinv_ = o.rotation_euler.to_matrix().inverted()
        STRINGS[k] = dict(o=o, v0=np.array(vs_, np.float32), u=np.repeat(np.arange(NR_ + 1) / NR_, NV_).astype(np.float32),
                          lat=np.array(Rinv_ @ V((0, 1, 0)), np.float32), nor=np.array(Rinv_ @ V((0, 0, 1)), np.float32))
    else:
        o = cyl(f"줄{k}", r, d.length, (p0 + p1) / 2, M_STR if (k < 2 or BASS) else M_BRONZE, verts=12 if BASS else 8)
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
cyl("끈단추", 0.006, 0.012, (-0.248, 0, ZT - 0.0225) if ELEC else (-0.256, 0, 0.0), M_GOLD, rot=(0, math.pi / 2, 0), verts=16)
# 기타 놓기: 목은 인물 왼쪽(+x) 위로 TILT°, 앞판은 카메라 쪽(-y), 뒤판은 재킷 앞 1cm
TILT = math.radians(float(opt("--기타각", "22"))); CX, CZ = float(opt("--기타x", "-0.11")), float(opt("--기타높이", "0.96"))
XG = V((math.cos(TILT), 0, math.sin(TILT))); ZG = V((0, -1, 0)); YG = ZG.cross(XG)
Mg = mathutils.Matrix((XG, YG, ZG)).transposed()
# 팔을 꺾는 대신 기타 각도로 (사용자 2026-11-29): 앞판을 위로 눕힘(--앞판눕힘°, 몸통 길이축 둘레) + 목이 카메라 쪽으로 나오게 돌림(--목앞으로°, 세로축 둘레)
LAY, YAW = math.radians(float(opt("--앞판눕힘", "14"))), math.radians(float(opt("--목앞으로", "10")))
Mg = mathutils.Matrix.Rotation(-YAW, 3, "Z") @ mathutils.Matrix.Rotation(-LAY, 3, XG) @ Mg
GS = float(opt("--기타크기", "0.88"))          # 기타 크기 배율 (작을수록 오른팔이 줄에 닿기 쉬움, 사용자 2026-11-29 '기타를 좀 더 작게')
CY = front - 0.012 - ((ZT - 0.045) * -1 if ELEC else 0.05) * GS        # 뒤판(통기타 z=-0.05, 전자기타 z=+0.005)이 몸 앞 1.2cm
G.matrix_world = mathutils.Matrix.Translation((CX, CY, CZ)) @ Mg.to_4x4() @ mathutils.Matrix.Scale(GS, 4); bpy.context.view_layer.update()
# 뒤판이 몸(재킷) 앞 8mm 에 닿게 앞뒤 자리 맞춤 — 돌리면 몸통 한쪽이 재킷 속으로 들어감
gap = []
for x_, y_ in outline[::2]:
    p_ = G.matrix_world @ V((x_ * 0.92, y_ * 0.92, -0.05)); bf = body_front(p_.x, p_.z)
    if bf is not None: gap.append(bf - 0.008 - p_.y)
if gap:
    CY += min(gap); G.matrix_world = mathutils.Matrix.Translation((CX, CY, CZ)) @ Mg.to_4x4() @ mathutils.Matrix.Scale(GS, 4); bpy.context.view_layer.update()
    print(f"  기타 앞뒤 맞춤 {min(gap) * 100:+.1f}cm")
def GW(x, y, z): return G.matrix_world @ V((x, y, z))
def GD(x, y, z): return (Mg @ V((x, y, z))).normalized()     # 방향 (크기 배율과 무관)
if "--기타저장" in a:   # 기타만 .blend 로 저장하고 끝 (사용자 2026-12-15 '기타를 어깨에 메고 걸어가는 게 나을듯' — 야외_오르빗.py --기타메기 가 불러 등에 멤). 로컬 축은 위 '기타' 설명 그대로
    _keep = {G} | {o for o in sc.objects if o.parent is G or (o.parent and o.parent.parent is G)}
    for _o in list(sc.objects):
        if _o not in _keep: bpy.data.objects.remove(_o, do_unlink=True)
    G.matrix_world = mathutils.Matrix.Identity(4); bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--기타저장", "")), compress=True); print("기타 저장", opt("--기타저장", ""), len(_keep)); sys.exit(0)
# ── 자세 ──
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="POSE")
MW = arm.matrix_world; MWi = MW.inverted(); PB = arm.pose.bones
STRAP = {}                                                          # 영상용 끈 따라가기 자료 (strap_follow)
for b in PB: b.rotation_mode = "QUATERNION"
# 어깨 폭 (사용자 2026-12-06 '어깨넓이만 좀 줄이면 되겠어'): 쇄골 뼈(Shoulder)를 길이 방향으로 --어깨폭 배 줄임 → 어깨 끝이 몸 쪽으로 들어옴.
#   위팔은 줄어들지 않게 크기를 물려받지 않음(팔 길이·굵기 그대로)
_SW = float(opt("--어깨폭", "1.0"))
if _SW != 1.0:
    for sd in "LR":
        if f"Shoulder.{sd}" in PB and f"UpperArm.{sd}" in arm.data.bones:
            arm.data.bones[f"UpperArm.{sd}"].inherit_scale = "NONE"; PB[f"Shoulder.{sd}"].scale = (1.0, _SW, 1.0)
    bpy.context.view_layer.update(); print("  어깨 폭", _SW)
def W(n):
    if n not in PB and n.startswith("Toes.") and f"Foot.{n[5:]}" in PB: return MW @ PB[f"Foot.{n[5:]}"].tail   # 발가락 뼈가 없는 인물(여자아나운서4): 발 뼈 끝을 발가락 자리로
    return MW @ PB[n].head
def tip_w(nm):
    """끝마디 뼈(…3.R)의 손끝 자리(월드). 보통은 뼈 끝(tail). 뼈 끝이 엉터리인 모델(남자모델 2번: cm 단위로 만들어져 끝마디 뼈 길이가 2~4m 로 잡힘, 2026-12-07)은
       끝마디 시작점에서 앞 마디 방향으로 앞 마디 길이의 0.9 만큼"""
    h3 = MW @ PB[nm].head; t3 = MW @ PB[nm].tail; pn = nm.replace("3.", "2.")
    if pn not in PB: return t3
    h2 = MW @ PB[pn].head; seg = (h3 - h2).length
    if (t3 - h3).length <= 2.5 * seg + 0.005: return t3
    d = (t3 - h3).normalized() if (t3 - h3).length > 1e-6 else (h3 - h2).normalized()
    return h3 + d * seg * 0.9
def rot_world(name, q):
    pb = PB[name]; R = (MWi.to_3x3() @ q.to_matrix() @ MW.to_3x3()).to_4x4()
    pb.matrix = mathutils.Matrix.Translation(pb.head) @ R @ mathutils.Matrix.Translation(-pb.head) @ pb.matrix; bpy.context.view_layer.update()
def aim(name, child, target_dir):
    bpy.context.view_layer.update(); cur = (W(child) - W(name)).normalized(); rot_world(name, cur.rotation_difference(target_dir.normalized()))
def shrug(sd, d, k=0.5):
    if f"Shoulder.{sd}" not in PB: return
    down = V((0, 0, -1)); d = d.normalized(); amt = max(0.0, down.angle(d) - math.radians(40)) * k; ax = down.cross(d)
    if amt > 1e-4 and ax.length > 1e-6: rot_world(f"Shoulder.{sd}", mathutils.Quaternion(ax.normalized(), amt))
palm = {}
for sd in "LR":
    h_, i1, l1 = W(f"Hand.{sd}"), W(f"Index1.{sd}"), W(f"Little1.{sd}"); n = (i1 - h_).cross(l1 - h_).normalized()
    if n.dot(W(f"Thumb3.{sd}") - h_) < 0: n = -n
    palm[sd] = PB[f"Hand.{sd}"].matrix.to_3x3().inverted() @ MWi.to_3x3() @ n
def palm_now(sd): bpy.context.view_layer.update(); return (MW.to_3x3() @ PB[f"Hand.{sd}"].matrix.to_3x3() @ palm[sd]).normalized()
def arm_to(sd, wrist, pole):
    """두 마디 IK: 어깨→손목 거리로 팔꿈치 자리를 계산(팔꿈치는 pole 쪽), 위팔·아래팔을 그쪽으로"""
    S = W(f"UpperArm.{sd}"); l1 = (W(f"ForeArm.{sd}") - S).length; l2 = (W(f"Hand.{sd}") - W(f"ForeArm.{sd}")).length
    d = min((wrist - S).length, (l1 + l2) * 0.995); u = (wrist - S).normalized(); a_ = (l1 * l1 - l2 * l2 + d * d) / (2 * d); h_ = math.sqrt(max(l1 * l1 - a_ * a_, 0))
    p = pole - S; p = (p - u * p.dot(u)).normalized(); E = S + u * a_ + p * h_
    shrug(sd, E - S); S = W(f"UpperArm.{sd}")
    aim(f"UpperArm.{sd}", f"ForeArm.{sd}", E - S); aim(f"ForeArm.{sd}", f"Hand.{sd}", wrist - W(f"ForeArm.{sd}"))
    print(f"  팔 {sd}: 손목까지 {(wrist - S).length:.3f} / 팔 길이 {l1 + l2:.3f}")
WRIST = math.radians(float(opt("--손목꺾임", "30")))
if "--다리모으기" in a and "--앉기" not in a:      # 사용자 2026-12-05 '서서 연주하는 자세로. 다리는 기본적으로 모아야 됨': 선 자세에서 두 허벅지를 안쪽으로 --다리모으기 도(기본 5) 돌려 발을 모으고, 발은 그만큼 되돌려 바닥에 평평하게
    _ang = math.radians(float(opt("--다리모으기", "5"))); bpy.context.view_layer.update()
    for _sd in "LR":
        _s = 1.0 if W(f"UpperLeg.{_sd}").x > 0 else -1.0; _q = mathutils.Quaternion((0, 1, 0), _s * _ang)
        rot_world(f"UpperLeg.{_sd}", _q); rot_world(f"Foot.{_sd}", _q.inverted())
if opt("--부피보존", "off") == "on":      # 사용자 2026-12-05 '왼손목이 기타 넥을 잡을 때 가늘어지지 않게': 뼈를 비틀어도 살 굵기가 줄지 않는 계산(Preserve Volume)으로 — 손목·팔뚝이 사탕 포장지처럼 가늘어지지 않음
    for o_ in bpy.data.objects:
        for m_ in (o_.modifiers if o_.type == "MESH" else ()):
            if m_.type == "ARMATURE": m_.use_deform_preserve_volume = True
def hand_to(sd, fdir, pdir):
    """손: 손목→가운데 손가락 뿌리 = fdir, 손바닥 = pdir. 손이 팔뚝 방향에서 WRIST° 넘게 꺾이지 않게
       (크게 꺾으면 흰 소매 띠·재킷 소매가 일그러졌음, 사용자 2026-11-29 '손목 수정')"""
    fa = (W(f"Hand.{sd}") - W(f"ForeArm.{sd}")).normalized(); fdir = fdir.normalized(); ang = fa.angle(fdir)
    if ang > WRIST:
        ax = fa.cross(fdir)
        if ax.length > 1e-6: fdir = mathutils.Quaternion(ax.normalized(), WRIST) @ fa
    aim(f"Hand.{sd}", f"Middle1.{sd}", fdir); f = (W(f"Middle1.{sd}") - W(f"Hand.{sd}")).normalized()
    c = palm_now(sd); c = (c - f * c.dot(f)).normalized(); t = (pdir - f * pdir.dot(f)).normalized()
    rot_world(f"Hand.{sd}", mathutils.Quaternion(f, math.atan2(f.dot(c.cross(t)), c.dot(t))))
    # 팔뚝 비틀림 나누기 (사용자 2026-12-05 '손목에 뼈가 없는 것 같은데' · '왼손목은 비틀어지지 않고'): 손만 돌리면 손목 한 곳에서 사탕 포장지처럼 꼬임
    #   → 손이 팔뚝 축 둘레로 돈 각도를 재서 팔뚝 뼈 두 마디(ForeArm·lowerarm02, MPFB 몸)에 나눠 주고 손은 그만큼 되돌림 (--팔뚝비틀림 0.8 = 손목엔 20%만 남김)
    tb = f"lowerarm02.{sd}"; TWK = float(opt("--팔뚝비틀림", "0.8"))
    if tb in PB and TWK > 0:
        bpy.context.view_layer.update()
        hb = PB[f"Hand.{sd}"]; q = hb.matrix_basis.to_quaternion()
        al = (hb.bone.matrix_local.inverted() @ PB[tb].bone.matrix_local).to_3x3().col[1].normalized()      # 팔뚝 축(손 뼈 기준)
        pr = mathutils.Vector((q.x, q.y, q.z)).dot(al); th = 2 * math.atan2(pr, q.w)
        th = (th + math.pi) % (2 * math.pi) - math.pi
        fa2 = (W(f"Hand.{sd}") - W(f"ForeArm.{sd}")).normalized()
        rot_world(f"ForeArm.{sd}", mathutils.Quaternion(fa2, th * TWK * 0.4)); rot_world(tb, mathutils.Quaternion(fa2, th * TWK * 0.6))
        rot_world(f"Hand.{sd}", mathutils.Quaternion(fa2, -th * TWK)); print(f"  팔뚝 비틀림 {sd}: 손 돌림 {math.degrees(th):.0f}° 중 {TWK:.0%} 를 팔뚝에")
def curl(sd, amt, thumb=None, only=None, per=None):
    for fn in (only or ("Index", "Middle", "Ring", "Little", "Thumb")):
        th0 = (thumb if thumb is not None else amt * 0.5) if fn == "Thumb" else (per or {}).get(fn, amt)
        fm = {"Index": 0.92, "Middle": 1.0, "Ring": 1.05, "Little": 1.1, "Thumb": 1.0}[fn]
        for k in (1, 2, 3):
            th = th0 * fm * ((0.85, 1.2, 0.8) if fn != "Thumb" else (0.5, 1.0, 1.0))[k - 1]; nm = f"{fn}{k}.{sd}"
            if nm not in PB: continue
            cur = (W(f"{fn}{k + 1}.{sd}") - W(nm)).normalized() if k < 3 else (W(nm) - W(f"{fn}{k - 1}.{sd}")).normalized()
            ax = cur.cross(palm_now(sd))
            if ax.length > 1e-6: rot_world(nm, mathutils.Quaternion(ax.normalized(), th))
bpy.context.view_layer.update()
# 앉기 (사용자 2026-11-29 '가을 풍경 벤치에 앉아 샹송 기타 연주'): 상체 높이는 그대로 두고 다리만 굽힌 뒤 바닥·벽을 내리고 그 자리에 벤치
#   허벅지 = 앞으로 거의 수평(무릎이 --허벅지각° 높게, 두 무릎 --무릎벌림° 벌림), 정강이 = 아래로 조금 앞으로(--정강이각°), 발바닥은 새 바닥에
SIT = "--앉기" in a
if (SIT or "--꼬기단계" in a) and opt("--무릎다듬기", "0.6") != "0":
    # 무릎 다듬기 (사용자 2026-11-29 '다리 무릎 부분 다듬어줘'): 무릎을 크게 굽히면 오금(무릎 뒤) 살이 접혀 구겨지고 주름·틈이 생김
    #   → 무릎 둘레 살에만 '고쳐 펴기'(Corrective Smooth: 굽힌 모양을 처음 모양의 고른 면에 맞춰 폄)를 뼈 움직임 뒤에 씀 (--무릎다듬기 세기 0~1)
    for o in objs:
        if o.type != "MESH" or len(o.data.vertices) < 100000 or not any(m_.type == "ARMATURE" for m_ in o.modifiers): continue
        gi = {g.name: g.index for g in o.vertex_groups}
        if not all(f"{b}.{sd}" in gi for b in ("UpperLeg", "LowerLeg") for sd in "LR"): continue
        nv = len(o.data.vertices); co_ = np.empty(nv * 3, np.float32); o.data.vertices.foreach_get("co", co_); co_ = co_.reshape(-1, 3)
        wu = np.zeros((nv, 2)); wl = np.zeros((nv, 2))
        for v in o.data.vertices:
            for g in v.groups:
                for k_, sd in enumerate("LR"):
                    if g.group == gi[f"UpperLeg.{sd}"]: wu[v.index, k_] = g.weight
                    elif g.group == gi[f"LowerLeg.{sd}"]: wl[v.index, k_] = g.weight
        hgt = np.ptp(co_, 0).max(); kg = o.vertex_groups.new(name="무릎다듬기"); tot = 0
        for k_ in range(2):
            mix = (wu[:, k_] > 0.2) & (wl[:, k_] > 0.2)
            if not mix.any(): continue
            kc = co_[mix].mean(0); d_ = np.linalg.norm(co_ - kc, axis=1) / hgt
            w_ = np.clip(1 - (d_ - 0.03) / 0.05, 0, 1) ** 2 * ((wu[:, k_] + wl[:, k_]) > 0.5)
            for i_ in np.where(w_ > 0.01)[0]: kg.add([int(i_)], float(w_[i_]), "REPLACE")
            tot += int((w_ > 0.01).sum())
        if opt("--앉기모양", "꼬기") == "꼬기":
            # 꼬아 올린 오른 허벅지 (사용자 2026-11-29 '오른쪽 다리를 좀 더 다듬어줘' — 허벅지 밑·치마 끝 쪽에 접힌 주름·틈): 오른 허벅지 살 전체 + 엉덩이 쪽 이어지는 곳까지
            kR_ = (wu[:, 1] > 0.05) & skin[:nv] if len(globals().get('skin', ())) >= nv else (wu[:, 1] > 0.05)      # 피부 그림이 없는 몸(얼굴만 끼운 모델)은 skin 이 없음
            wr_ = np.where(wu[:, 1] < 0.97, 1.0, float(opt("--허벅지다듬기", "0.7"))) * kR_
            for i_ in np.where(wr_ > 0.01)[0]: kg.add([int(i_)], float(wr_[i_]), "ADD")
            tot += int((wr_ > 0.01).sum())
        # 같은 자리 겹친 점(그림 이음매에서 갈라진 점)을 하나로 — 갈라진 채로 펴면 다리 살에 금이 가듯 갈라졌음 (사용자 2026-11-30 '다리살 갈라짐 수정')
        import bmesh as _bm3
        bmw = _bm3.new(); bmw.from_mesh(o.data); nb_ = len(bmw.verts); dl_ = bmw.verts.layers.deform.active; kgi = kg.index
        _bm3.ops.remove_doubles(bmw, verts=[v_ for v_ in bmw.verts if dl_ is not None and v_[dl_].get(kgi, 0) > 0], dist=1e-6)   # 다듬는 곳만 (발·구두까지 합치면 구두가 구겨졌음)
        bmw.to_mesh(o.data); o.data.update(); print(f"  겹친 점 {nb_ - len(bmw.verts)}개 합침"); bmw.free()
        cs = o.modifiers.new("무릎다듬기", "CORRECTIVE_SMOOTH"); cs.vertex_group = "무릎다듬기"; cs.factor = float(opt("--무릎다듬기", "0.6"))
        cs.iterations = int(opt("--무릎반복", "12")); cs.smooth_type = "LENGTH_WEIGHTED"; cs.rest_source = "ORCO"; cs.use_pin_boundary = False
        print(f"  무릎 다듬기: 살 {tot}점")
if SIT:
    TH_, SP_, SH_ = (math.radians(float(opt(k, d))) for k, d in (("--허벅지각", "8"), ("--무릎벌림", "6"), ("--정강이각", "8")))
    foot_h = min(W("Foot.L").z, W("Foot.R").z) - FLOOR0
    CROSS = opt("--앉기모양", "꼬기") == "꼬기"
    for sd, sg in (("L", 1), ("R", -1)):
        aim(f"UpperLeg.{sd}", f"LowerLeg.{sd}", V((sg * math.sin(SP_), -math.cos(SP_) * math.cos(TH_), math.sin(TH_))))
        aim(f"LowerLeg.{sd}", f"Foot.{sd}", V((sg * 0.03, -math.sin(SH_), -math.cos(SH_))))
    bpy.context.view_layer.update()
    if CROSS:
        # 다리 꼬기 (사용자 2026-11-29 '다리를 꼬고 옆으로 비스듬히 앉아야 됨'): 오른 무릎을 왼 무릎 위로(--꼬기높이), 오른 정강이는 왼 정강이 앞을 비스듬히 지나 발끝이 떠 있음
        kL = W("LowerLeg.L"); kR = kL + V((float(opt("--꼬기옆", "0.02")), -float(opt("--꼬기앞", "0.04")), float(opt("--꼬기높이", "0.15"))))   # 옆 + = 왼 무릎 너머로 감싸듯
        aim("UpperLeg.R", "LowerLeg.R", kR - W("UpperLeg.R")); bpy.context.view_layer.update()
        sd_ = [float(v) for v in opt("--꼬기정강이", "0.26,-0.55,-0.8").split(",")]       # 오른 정강이: 왼 정강이 앞쪽으로 비스듬히 (뒤로 가면 왼 무릎을 파고듦)
        aim("LowerLeg.R", "Foot.R", V(sd_)); bpy.context.view_layer.update()
    FLOOR = W("Foot.L").z - foot_h; HIPZ = W("UpperLeg.R").z
    # 기타를 허벅지 위에 얹음: 기타 테두리 점이 허벅지 윗면(뼈 선 + --허벅지두께) 아래로 들어가면 그만큼 기타를 올림 (처음엔 허벅지가 기타 몸통을 뚫었음)
    TT = float(opt("--허벅지두께", "0.075")); lift = 0.0
    for sd in "LR":
        h_, k_ = W(f"UpperLeg.{sd}"), W(f"LowerLeg.{sd}"); ax_ = k_ - h_
        for x_, y_ in outline:
            for zz in (-0.05, 0.0, 0.05):
                p_ = G.matrix_world @ V((x_, y_, zz)); u = (p_ - h_).dot(ax_) / ax_.length_squared
                if not 0.05 < u < 1.0: continue
                c_ = h_ + ax_ * u
                if abs(p_.x - c_.x) < 0.07 and c_.z + TT - p_.z > lift: lift = c_.z + TT - p_.z; dbg_ = (sd, round(x_, 3), round(y_, 3), zz, round(u, 2), tuple(round(v, 3) for v in p_), tuple(round(v, 3) for v in c_), tuple(round(v, 3) for v in h_), tuple(round(v, 3) for v in k_))
    print("  앉기 디버그", dbg_ if lift > 0 else None)
    CZ += lift + float(opt("--기타띄움", "0.005"))
    G.matrix_world = mathutils.Matrix.Translation((CX, CY, CZ)) @ Mg.to_4x4() @ mathutils.Matrix.Scale(GS, 4); bpy.context.view_layer.update()
    print(f"  앉기: 기타를 허벅지 위로 {lift * 100:+.1f}cm")
    for nm_ in ("Plane", "그림벽"):
        if nm_ in bpy.data.objects: bpy.data.objects[nm_].location.z += FLOOR
    if PHOTO is not None:                                                   # 사진 무대에 앉기 (사용자 2026-12-03 비 골목 카페 테이블): 사진 땅·소품·빛·사진 카메라를 함께 내림
        for o_ in PHOTO["objs"]: o_.location.z += FLOOR
        PHOTO["CAM"]["loc"] = PHOTO["CAM"]["loc"] + V((0, 0, FLOOR)); bpy.context.view_layer.update()
    # 벤치 (직접 만든 나무 공원 벤치): 앉는 판 위 = 엉덩관절 아래 --엉덩이두께, 앞 끝 = 무릎 뒤, 등받이는 등 뒤
    SEAT = HIPZ - float(opt("--엉덩이두께", "0.09")); yk = W("LowerLeg.R").y; yb = float(np.percentile(BODY[(BODY[:, 2] > HIPZ) & (BODY[:, 2] < HIPZ + 0.25), 1], 99))
    bpy.ops.object.mode_set(mode="OBJECT")
    bw = mat("벤치나무", (0.32, 0.19, 0.10), rough=0.6); bi_ = mat("벤치쇠", (0.04, 0.04, 0.045), rough=0.4, metal=1.0)
    def slab(nm, cx, cy, cz, sx, sy, sz, m):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, cz)); o = bpy.context.object; o.name = nm; o.scale = (sx, sy, sz); o.data.materials.append(m)
        bpy.ops.object.modifier_add(type="BEVEL"); o.modifiers[-1].width = min(0.006, sz / 3, sy / 3); return o
    y0, y1 = yk + 0.07, yb + 0.06                                           # 앉는 판 앞·뒤
    for k in range(4):                                                      # 앉는 판 나무 4쪽
        w_ = (y1 - y0) / 4; slab(f"벤치판{k}", 0, y0 + w_ * (k + 0.5), SEAT - 0.02, 1.6, w_ - 0.012, 0.04, bw)
    for k in range(3):                                                      # 등받이 3쪽 (뒤로 12° 기울임)
        o = slab(f"벤치등{k}", 0, y1 + 0.03 + 0.03 * k, SEAT + 0.16 + 0.13 * k, 1.6, 0.03, 0.1, bw); o.rotation_euler.x = math.radians(-12)
    for sx_ in (-0.7, 0.7):                                                 # 쇠 다리·팔걸이 옆판
        slab("벤치다리앞", sx_, y0 + 0.04, (SEAT + FLOOR) / 2 - 0.02, 0.05, 0.05, SEAT - FLOOR - 0.04, bi_)
        slab("벤치다리뒤", sx_, y1 - 0.02, (SEAT + 0.55 + FLOOR) / 2, 0.05, 0.05, SEAT + 0.55 - FLOOR, bi_)
    BA = math.radians(float(opt("--벤치각", "25")))                         # 옆으로 비스듬히 앉음 = 벤치를 사람 둘레로 돌림 (사람·기타·조명·카메라는 그대로)
    for o in sc.objects:
        if o.name.startswith("벤치"):
            o.location = mathutils.Matrix.Rotation(BA, 3, "Z") @ o.location; o.rotation_euler.z += BA
    if opt("--의자", "벤치") == "카페":                                      # 카페 의자 (사용자 2026-12-03 '배경에 있는 테이블을 사용' — 사진 테라스 탁자 옆): 둥근 나무 앉는 판 + 가는 검은 쇠다리 + 둥근 등받이 (벤치 대신)
        for o in [o for o in sc.objects if o.name.startswith("벤치")]: bpy.data.objects.remove(o, do_unlink=True)
        ccy = (W("UpperLeg.L").y + W("UpperLeg.R").y) / 2 + 0.03; ccx = 0.0; RS = 0.22   # 엉덩이 바로 밑 (허벅지 가운데에 두니 의자 판이 허벅지 앞으로 보여 떠 앉은 듯했음)
        SEAT = HIPZ - float(opt("--카페엉덩이", "0.035")); LH = SEAT - FLOOR - 0.03
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=RS, depth=0.03, location=(ccx, ccy, SEAT - 0.015)); o = bpy.context.object; o.name = "의자판"; o.data.materials.append(mat("카페의자나무", (0.10, 0.06, 0.035), rough=0.55))
        bpy.ops.object.modifier_add(type="BEVEL"); o.modifiers[-1].width = 0.008; o.modifiers[-1].segments = 2
        for k in range(4):                                                  # 다리 4개 (바깥으로 살짝 벌어짐)
            a_ = math.radians(45 + 90 * k); tx_, ty_ = math.cos(a_), math.sin(a_)
            p_top = V((ccx + tx_ * RS * 0.7, ccy + ty_ * RS * 0.7, SEAT - 0.03)); p_bot = V((ccx + tx_ * RS * 0.95, ccy + ty_ * RS * 0.95, FLOOR)); mid = (p_top + p_bot) / 2; dv = p_top - p_bot
            bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.011, depth=dv.length, location=mid); o = bpy.context.object; o.name = "의자다리"; o.rotation_euler = dv.to_track_quat("Z", "Y").to_euler(); o.data.materials.append(bi_)
        bpy.ops.mesh.primitive_torus_add(major_radius=RS * 0.75, minor_radius=0.008, major_segments=40, minor_segments=8, location=(ccx, ccy, FLOOR + LH * 0.35)); o = bpy.context.object; o.name = "의자고리"; o.data.materials.append(bi_)
        for sx_ in (-1, 1):                                                 # 등받이 기둥 2개 + 둥근 등받이 띠 (등 뒤)
            bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.01, depth=0.42, location=(ccx + sx_ * RS * 0.6, ccy + RS * 0.85, SEAT + 0.2)); o = bpy.context.object; o.name = "의자등기둥"; o.rotation_euler.x = math.radians(-8); o.data.materials.append(bi_)
        bpy.ops.mesh.primitive_torus_add(major_radius=RS * 0.75, minor_radius=0.012, major_segments=40, minor_segments=8, location=(ccx, ccy + 0.06, SEAT + 0.38)); o = bpy.context.object; o.name = "의자등"; o.scale = (1, 0.55, 1); o.data.materials.append(bi_)
        print("  앉기: 카페 의자")
    if opt("--의자", "벤치") == "나무":                                      # 낡은 나무 의자 (사용자 2026-12-05 고딕 무대 '의자를 무대에 어울리는 낡은 나무 의자로'): 닳은 짙은 나무 틀 + 빛바랜 벨벳 방석·등판, 깎은 다리, 등받이 위 둥근 장식
        for o in [o for o in sc.objects if o.name.startswith("벤치")]: bpy.data.objects.remove(o, do_unlink=True)
        ccy = (W("UpperLeg.L").y + W("UpperLeg.R").y) / 2 + 0.05; ccx = 0.0; SEAT = HIPZ - float(opt("--카페엉덩이", "0.035"))
        def _oldmat(nm, c0, c1, rough, sc_=14.0, bump=0.25):
            m_ = bpy.data.materials.new(nm); m_.use_nodes = True; nt_ = m_.node_tree; bs_ = next(n for n in nt_.nodes if n.type == "BSDF_PRINCIPLED")
            tc_ = nt_.nodes.new("ShaderNodeTexCoord"); mp_ = nt_.nodes.new("ShaderNodeMapping"); mp_.inputs["Scale"].default_value = (1.0, 1.0, 6.0); nt_.links.new(tc_.outputs["Object"], mp_.inputs["Vector"])
            nz_ = nt_.nodes.new("ShaderNodeTexNoise"); nz_.inputs["Scale"].default_value = sc_; nz_.inputs["Detail"].default_value = 8.0; nt_.links.new(mp_.outputs["Vector"], nz_.inputs["Vector"])
            cr_ = nt_.nodes.new("ShaderNodeValToRGB"); cr_.color_ramp.elements[0].position = 0.38; cr_.color_ramp.elements[0].color = (*c0, 1); cr_.color_ramp.elements[1].position = 0.72; cr_.color_ramp.elements[1].color = (*c1, 1)
            nt_.links.new(nz_.outputs["Fac"], cr_.inputs["Fac"]); nt_.links.new(cr_.outputs["Color"], bs_.inputs["Base Color"]); bs_.inputs["Roughness"].default_value = rough
            bp_ = nt_.nodes.new("ShaderNodeBump"); bp_.inputs["Strength"].default_value = bump; nt_.links.new(nz_.outputs["Fac"], bp_.inputs["Height"]); nt_.links.new(bp_.outputs["Normal"], bs_.inputs["Normal"])
            return m_
        wd_ = _oldmat("낡은나무", (0.035, 0.020, 0.012), (0.17, 0.115, 0.07), 0.72); vv_ = _oldmat("빛바랜벨벳", (0.045, 0.05, 0.035), (0.13, 0.13, 0.09), 0.95, 60.0, 0.1)
        def _box(nm, loc, dim, m_, rx=0.0, bev=0.008):
            bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o_ = bpy.context.object; o_.name = nm; o_.scale = dim; o_.rotation_euler.x = rx; o_.data.materials.append(m_)
            bpy.ops.object.modifier_add(type="BEVEL"); o_.modifiers[-1].width = bev; o_.modifiers[-1].segments = 3; return o_
        def _leg(nm, top, bot, r0, r1):
            dv = top - bot; bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=r1, radius2=r0, depth=dv.length, location=(top + bot) / 2); o_ = bpy.context.object; o_.name = nm
            o_.rotation_euler = dv.to_track_quat("Z", "Y").to_euler(); o_.data.materials.append(wd_); return o_
        SW, SD = 0.44, 0.42; TB = math.radians(-9)
        _box("의자틀", (ccx, ccy, SEAT - 0.06), (SW, SD, 0.06), wd_); _box("의자방석", (ccx, ccy - 0.005, SEAT - 0.018), (SW - 0.05, SD - 0.05, 0.045), vv_, bev=0.02)
        for sx_ in (-1, 1):
            _leg("의자앞다리", V((ccx + sx_ * (SW / 2 - 0.03), ccy - SD / 2 + 0.03, SEAT - 0.08)), V((ccx + sx_ * (SW / 2 - 0.015), ccy - SD / 2 - 0.01, FLOOR)), 0.026, 0.014)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.03, location=(ccx + sx_ * (SW / 2 - 0.028), ccy - SD / 2 + 0.024, SEAT - 0.115)); o = bpy.context.object; o.name = "의자다리마디"; o.scale = (1, 1, 0.7); o.data.materials.append(wd_)
            pb_ = V((ccx + sx_ * (SW / 2 - 0.03), ccy + SD / 2 + 0.03, FLOOR)); pt_ = V((ccx + sx_ * (SW / 2 - 0.04), ccy + SD / 2 - 0.02, SEAT - 0.03)); pu_ = pt_ + V((0, 0.085, 0.55))
            _leg("의자뒷다리", pt_, pb_, 0.022, 0.015); _leg("의자등기둥", pu_, pt_, 0.015, 0.022)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.024, location=pu_ + V((0, 0, 0.015))); o = bpy.context.object; o.name = "의자기둥꼭지"; o.data.materials.append(wd_)
            _box("의자옆대", (ccx + sx_ * (SW / 2 - 0.03), ccy, FLOOR + (SEAT - FLOOR) * 0.3), (0.018, SD - 0.06, 0.022), wd_, bev=0.004)
        _box("의자앞대", (ccx, ccy - SD / 2 + 0.02, FLOOR + (SEAT - FLOOR) * 0.42), (SW - 0.08, 0.018, 0.022), wd_, bev=0.004)
        yb_ = ccy + SD / 2 - 0.02
        _box("의자등아래", (ccx, yb_ + 0.02, SEAT + 0.12), (SW - 0.08, 0.022, 0.04), wd_, TB); _box("의자등위", (ccx, yb_ + 0.078, SEAT + 0.5), (SW - 0.06, 0.026, 0.07), wd_, TB)
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.11, depth=0.024, location=(ccx, yb_ + 0.086, SEAT + 0.545)); o = bpy.context.object; o.name = "의자등장식"; o.rotation_euler.x = math.radians(90) + TB; o.scale = (1.25, 1, 0.55); o.data.materials.append(wd_)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(ccx, yb_ + 0.048, SEAT + 0.31)); o = bpy.context.object; o.name = "의자등판"; o.scale = (SW - 0.14, 0.05, 0.30); o.rotation_euler.x = TB; o.data.materials.append(vv_)
        print("  앉기: 낡은 나무 의자")
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="POSE")
    print(f"  앉기: 바닥 {FLOOR:+.2f} · 앉는 판 {SEAT:.2f} (바닥 위 {SEAT - FLOOR:.2f}m)")
elif "--발모으기" in a:
    # 서서 연주할 때 다리를 벌리지 않고 모음 (사용자 2026-12-05 '다리를 벌리지 말고 좀 모으는 게'): 다리 전체를 엉덩관절에서 안쪽으로 돌려
    #   두 발목 사이(가운데끼리)를 --발모으기 m 로, 발은 반대로 돌려 바닥에 평평하게 둠
    GAP_ = float(opt("--발모으기", "0.14"))
    fc_ = (W("Foot.L") + W("Foot.R")) / 2; g0_ = abs(W("Foot.L").x - W("Foot.R").x)
    for sd in "LR":
        hip_, ft_ = W(f"UpperLeg.{sd}"), W(f"Foot.{sd}"); sg_ = 1 if ft_.x > fc_.x else -1
        q_ = (ft_ - hip_).rotation_difference(V((fc_.x + sg_ * GAP_ / 2, ft_.y, ft_.z)) - hip_)
        rot_world(f"UpperLeg.{sd}", q_); rot_world(f"Foot.{sd}", q_.inverted())
    print(f"  발 모으기: 발목 사이 {g0_:.2f} → {abs(W('Foot.L').x - W('Foot.R').x):.2f}m")
# 머리·몸: 고개를 아주 살짝 기울이고 미소 (몸은 곧게)
rot_world("Head", mathutils.Quaternion(V((0, 1, 0)), math.radians(-3)))
# 가슴을 비틀어 오른쪽 어깨를 앞으로 (오른팔이 기타를 뚫지 않고 줄 위로 오게, 사용자 2026-11-29), 얼굴은 다시 카메라 쪽으로
TW = math.radians(float(opt("--어깨비틀기", "6")))
rot_world("Spine", mathutils.Quaternion(V((0, 0, 1)), TW * 0.4)); rot_world("Chest", mathutils.Quaternion(V((0, 0, 1)), TW * 0.6))
rot_world("Shoulder.R", mathutils.Quaternion(V((0, 0, 1)), math.radians(float(opt("--오른어깨", "0")))))
rot_world("Neck", mathutils.Quaternion(V((0, 0, 1)), -TW * 0.6)); rot_world("Head", mathutils.Quaternion(V((0, 0, 1)), -TW * 0.4))
# 오른손: 손목은 위쪽 가장자리 너머 앞판 위, 손가락은 울림구멍과 브리지 사이 줄 쪽으로
#   손가락 끝(검지·가운데 끝 마디 끝)이 목표점에 오도록 손목 자리를 몇 번 고쳐 맞춤 (사용자 2026-11-29 '오른손은 기타 줄 위에', '왼손이 줄을 파고듦')
BASE = {}                                                          # 손 맞추기 전 자세 (영상에서 장마다 여기서 다시 시작)
def fit_hand(sd, tip, wr, pole, fdir, pdir, amt, thumb, n=5, per=None):
    names = [k for k in PB.keys() if k.endswith("." + sd) and k[:-2].rstrip("123") in ("Shoulder", "UpperArm", "ForeArm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little")]
    for k in names: BASE.setdefault(k, PB[k].matrix_basis.copy())
    base_ = BASE
    def tip_now():
        t = [W(f"{fn}3.{sd}") + (W(f"{fn}3.{sd}") - W(f"{fn}2.{sd}")) * 0.8 for fn in ("Index", "Middle")]
        return (t[0] + t[1]) / 2
    for it in range(n):
        for k in names: PB[k].matrix_basis = base_[k]
        bpy.context.view_layer.update()
        arm_to(sd, wr, pole); hand_to(sd, fdir, pdir); curl(sd, amt, thumb=thumb, per=per)
        err = tip - tip_now(); wr = wr + err
    if not VIDEO: print(f"  {sd} 손 끝 오차 {err.length * 100:.1f}cm")
VIDEO = "--영상" in a
def fret_x(n): return NUT - SCALE * (1 - 2 ** (-n / 12))
# 코드 순서(영상): (손가락이 누르는 칸, 손가락별 굽힘, 손끝 위아래) — 1초마다 바꿈, 0.2초 동안 손을 살짝 들어 옮김
CHORDS = [(3.5, {"Index": 0.80, "Middle": 0.85, "Ring": 0.75, "Little": 0.55}, 0.008),
          (2.0, {"Index": 0.70, "Middle": 0.90, "Ring": 0.95, "Little": 0.70}, 0.000),
          (5.5, {"Index": 0.85, "Middle": 0.75, "Ring": 0.85, "Little": 0.80}, 0.012),
          (3.0, {"Index": 0.90, "Middle": 0.80, "Ring": 0.70, "Little": 0.50}, 0.004)]
SWAY_B = {}
LOOKW = 0.0                                                         # 지금 상대를 쳐다보는 정도 0~1 (sway 가 정하고 face 가 미소에 씀)
def sway(t):
    """부드러운 몸짓 (사용자 2026-11-29 '부드러운 동작으로'): 네 박마다 몸이 아주 작게 좌우로, 고개는 천천히 기울고 박자마다 살짝 끄덕임, 숨쉬기"""
    if t is None or "--몸짓없음" in a: return
    for n in ("Spine", "Chest", "Neck", "Head"):
        SWAY_B.setdefault(n, PB[n].matrix_basis.copy()); PB[n].matrix_basis = SWAY_B[n]
    bpy.context.view_layer.update()
    bt = (CODE["박초"] if CODE else 1.0); ph = 2 * math.pi * t / (4 * bt)
    rot_world("Spine", mathutils.Quaternion(V((0, 1, 0)), math.radians(1.2) * math.sin(ph)))                 # 좌우로
    if FLOW > 0:                                                       # 온몸 물결: 허리는 골반과 반대로 휘고(머리가 제자리), 가슴·고개는 조금씩 늦게
        pf_ = 2 * math.pi * t / FLOWT
        rot_world("Spine", mathutils.Quaternion(V((0, 1, 0)), -math.radians(3.2 * FLOW) * math.sin(pf_ - 0.35)))
        rot_world("Chest", mathutils.Quaternion(V((0, 1, 0)), -math.radians(1.6 * FLOW) * math.sin(pf_ - 0.8)))
        rot_world("Chest", mathutils.Quaternion(V((0, 0, 1)), -math.radians(2.5 * FLOW) * math.sin(pf_ - 1.0)))
        rot_world("Chest", mathutils.Quaternion(V((1, 0, 0)), math.radians(1.5 * FLOW) * math.sin(pf_ / 2 + 0.4)))
        rot_world("Neck", mathutils.Quaternion(V((0, 1, 0)), math.radians(2.0 * FLOW) * math.sin(pf_ - 1.4)))
    rot_world("Chest", mathutils.Quaternion(V((1, 0, 0)), math.radians(0.8) * math.sin(2 * math.pi * t / 3.6)))   # 숨
    # 감정 실은 고개 (사용자 2026-11-29 '얼굴도 감정이 실리면 좋겠어, 고개를 앞뒤·좌우로, 눈도 감고'):
    #   소절(8박)마다 한쪽으로 천천히 기울었다 돌아옴(±6°), 박자마다 조금 깊게 끄덕(2.6°), 소절 끝 2박은 고개를 살짝 들어 여운(−4°)
    EMO = float(opt("--감정", "1.0"))
    if FOCUS > 0:
        # 집중 연주(사용자 2026-12-14 참고 영상 '기타 연주 시 얼굴 움직임·표정'): 고개를 숙여 지판·손을 내려다보고(숙임 14°+목 6°) 기타 목 쪽으로 돌림(12°)·기울임(4°),
        #   박자와 상관없이 6~7초 주기로 천천히 목 쪽 ↔ 몸 쪽을 오감(±6°, 머리 자리 ±3cm 쯤), 1초 안팎의 고르지 않은 작은 끄덕임(±1.2°). 위로 고개를 드는 일은 거의 없음
        F_ = FOCUS
        #   + 참고 영상 둘째(2026-12-14): 7초 넘게 거의 가만히 있다가 가끔 ① 몰입 숙임(상체가 목 쪽 앞으로 기울고 고개를 손 가까이까지 깊이 숙였다 2초쯤 뒤 돌아옴)
        #     ② 고개를 들고 눈을 감아 음악을 느낌 — focus_events(t) 가 둘의 세기(0~1)를 줌
        dip, up_ = focus_events(t)
        yaw = 12.0 + 4.0 * math.sin(2 * math.pi * t / 6.6 + 0.4) + 1.4 * math.sin(2 * math.pi * t / 2.3 + 1.1) + 6.0 * dip
        pit = 14.0 + 2.0 * math.sin(2 * math.pi * t / 5.1 + 1.0) + 1.0 * (math.sin(2 * math.pi * t / 1.3) + 0.6 * math.sin(2 * math.pi * t / 0.87 + 2.0)) + 11.0 * dip - 12.0 * up_
        rol = 4.0 + 2.0 * math.sin(2 * math.pi * t / 7.3 + 2.2) + 3.0 * dip
        rot_world("Chest", mathutils.Quaternion(V((1, 0, 0)), math.radians(6.0 * dip * F_)))                 # 상체 앞으로
        rot_world("Spine", mathutils.Quaternion(V((0, 0, 1)), -float(opt("--집중쪽", "1")) * math.radians(5.0 * dip * F_)))   # 목 쪽으로 몸을 조금 돌림
        sg = float(opt("--집중쪽", "1"))                                  # 기타 목 쪽 돌림 방향(왼손잡이 자세면 -1)
        rot_world("Neck", mathutils.Quaternion(V((1, 0, 0)), math.radians(6.0 * F_)))
        rot_world("Neck", mathutils.Quaternion(V((0, 0, 1)), -sg * math.radians(yaw * 0.45 * F_)))   # 세상 Z 축 −쪽 = 인물 왼쪽(기타 목) — 시험에서 + 는 오른손 쪽이었음
        rot_world("Head", mathutils.Quaternion(V((0, 0, 1)), -sg * math.radians(yaw * 0.55 * F_)))
        rot_world("Head", mathutils.Quaternion(V((1, 0, 0)), math.radians(pit * F_)))
        rot_world("Head", mathutils.Quaternion(V((0, 1, 0)), sg * math.radians(rol * F_)))
    else:
        rot_world("Head", mathutils.Quaternion(V((0, 1, 0)), math.radians(6.0 * EMO) * math.sin(2 * math.pi * t / (8 * bt) + 0.7)))
        rot_world("Neck", mathutils.Quaternion(V((0, 0, 1)), math.radians(4.0 * EMO) * math.sin(2 * math.pi * t / (16 * bt))))     # 천천히 좌우로 돌아봄
        nod = max(0.0, math.cos(2 * math.pi * t / bt)) ** 3
        pb_ = (t / bt) % 8; lift = math.sin(math.pi * min(1, max(0, (pb_ - 6) / 2))) if pb_ > 6 else 0.0
        rot_world("Head", mathutils.Quaternion(V((1, 0, 0)), math.radians(2.6 * EMO) * nod - math.radians(4.0 * EMO) * lift))
    if "--쳐다보기" in a:                     # 두 사람 합주: 정한 때(초 구간)에 고개를 돌려 서로 쳐다봄 (사용자 2026-11-30 '가끔씩 서로를 쳐다보는 장면')
        LW = 0.0                               #   --쳐다보기 "0.5-3.5,18-21,…" --쳐다볼쪽 1(화면 오른쪽) | -1(왼쪽), --쳐다볼각 30
        for seg_ in opt("--쳐다보기", "").split(","):
            t0_, t1_ = (float(x_) for x_ in seg_.split("-")); r_ = min(1.0, max(0.0, (t - t0_) / 0.6), max(0.0, (t1_ - t) / 0.6)); LW = max(LW, r_ * r_ * (3 - 2 * r_))
        global LOOKW; LOOKW = LW
        if LW > 0:
            # 자연스럽게 쳐다보기 (사용자 2026-12-03 '1번은 서로 쳐다보는 동작이 잘 안 됨, 표정도 딱딱 — 4번처럼'):
            #   고개만 돌리면 목만 꺾인 듯 → 가슴도 조금(--쳐다볼몸 0.2) 같이 돌고, 턱을 살짝 들어(--쳐다볼들기 4°, 기타를 내려다보던 고개가 상대에게로)
            #   상대 쪽으로 고개를 살짝 갸웃(--쳐다볼갸웃 4°) + 미소가 짙어짐(face 의 --쳐다볼미소)
            sd_ = float(opt("--쳐다볼쪽", "1")); ang_ = math.radians(float(opt("--쳐다볼각", "30"))) * sd_ * LW; kb_ = float(opt("--쳐다볼몸", "0.2"))
            rot_world("Chest", mathutils.Quaternion(V((0, 0, 1)), ang_ * kb_))
            rot_world("Neck", mathutils.Quaternion(V((0, 0, 1)), ang_ * (1 - kb_) * 0.45)); rot_world("Head", mathutils.Quaternion(V((0, 0, 1)), ang_ * (1 - kb_) * 0.55))
            rot_world("Head", mathutils.Quaternion(V((1, 0, 0)), -math.radians(float(opt("--쳐다볼들기", "4"))) * LW))
            rot_world("Head", mathutils.Quaternion(V((0, 1, 0)), math.radians(float(opt("--쳐다볼갸웃", "4"))) * sd_ * LW))
THUMB_ANG = math.radians(float(opt("--엄지쓸기", "18"))); THUMB_SIGN = float(opt("--엄지방향", "1"))
def thumb_sweep(sd, s):
    """엄지 쓸기: s = -1(바깥: 손가락에서 벌어짐) … +1(안쪽: 검지 쪽) — 손바닥 면 안에서 돌림(굽힘 아님)"""
    if f"Thumb1.{sd}" not in PB: return
    # 엄지 뿌리(Thumb1)만 크게 돌리면 엄지·검지 사이 살이 찢어지고 덧살이 생겼음 (사용자 2026-12-01 '손 덧살, 깨짐 수정') →
    #   뿌리는 조금(--엄지뿌리 0.25), 나머지는 가운데 마디(Thumb2)에서 돌림
    k1 = float(opt("--엄지뿌리", "0.25")); pn = palm_now(sd)
    rot_world(f"Thumb1.{sd}", mathutils.Quaternion(pn, THUMB_SIGN * THUMB_ANG * s * k1))
    if f"Thumb2.{sd}" in PB: rot_world(f"Thumb2.{sd}", mathutils.Quaternion(pn, THUMB_SIGN * THUMB_ANG * s * (1 - k1)))
def thumb_tip_local(sd):
    """엄지 끝(Thumb3 끝)의 기타 로컬 좌표 (y = 줄을 가로지르는 방향, + 쪽이 6번 굵은 줄)"""
    bpy.context.view_layer.update(); nm = f"Thumb3.{sd}"
    return G.matrix_world.inverted() @ (tip_w(nm)) if nm in PB else None
def thumb_strings(sd, s, k=None, d=None):
    """엄지가 기타 줄 위에 있게 (사용자 2026-12-04 '아르페지오 때 오른손 엄지는 기타줄을 벗어나지 않은 위치에, 지금은 많이 벗어남'):
       재 보니 엄지 끝이 6번 줄 바깥 2.6cm·줄 위 2.4cm 에 떠 있었음(쓸기만으로는 못 고침) → 엄지 세 마디를 차례로 돌려(CCD)
       엄지 끝을 줄 바로 위 목표점에 붙임. 쓸기 s = -1(쉼: 6번 줄 위) … +1(튕겨 내려감: 4번 줄 쪽)"""
    nm = f"Thumb3.{sd}"
    if nm not in PB: thumb_sweep(sd, s); return
    p0 = thumb_tip_local(sd); u = (s + 1) / 2
    ys = float(opt("--엄지줄", "0.024")); tgt_l = V((p0.x, ys - 0.016 * u, ZT + 0.0125 + float(opt("--엄지높이", "-0.002"))))
    if k is not None:                                                  # 맡은 베이스 줄 기준 (2026-12-07): 줄 바깥(굵은 줄 쪽)에 얹었다가 → 안쪽으로 밀어 튕기고 → 들어 돌아옴
        dy_, dz_ = pluck_path(d, -1)                                    #   예전: 늘 6번 줄 자리에서 16mm 쓸고 줄 위 6~8mm 에 떠 있었음
        sy_, sz_ = string_yz(k, p0.x); tgt_l = V((p0.x, sy_ + dy_ / 1000, sz_ + dz_ / 1000 + float(opt("--엄지높이", "-0.002"))))
    tgt = G.matrix_world @ tgt_l
    def _ccd():
      for _ in range(int(opt("--엄지반복", "16"))):
        for b, w in ((f"Thumb3.{sd}", 1.0), (f"Thumb2.{sd}", 0.9), (f"Thumb1.{sd}", float(opt("--엄지뿌리무게", "1.0")))):
            bpy.context.view_layer.update(); tip = tip_w(nm); h = MW @ PB[b].head
            v1, v2 = tip - h, tgt - h
            if v1.length < 1e-5 or v2.length < 1e-5: continue
            q = v1.rotation_difference(v2); ang = min(q.angle * w, math.radians(35)); rot_world(b, mathutils.Quaternion(q.axis, ang))
    _ccd()
    # 엄지가 줄까지 못 내려가면(엄지 마디만으론 1.5cm 떠 있었음, 사용자 2026-12-06 '엄지는 줄에 닿지 않는 것 같음') 손을 손가락 축 둘레로 엄지 쪽으로 살짝 굴려 내림
    for _ in range(4):
        p_ = thumb_tip_local(sd)
        if p_ is None or p_.z - tgt_l.z < 0.0015 or f"Middle1.{sd}" not in PB: break
        bpy.context.view_layer.update(); hp_ = MW @ PB[f"Hand.{sd}"].head; ax_ = (MW @ PB[f"Middle1.{sd}"].head - hp_).normalized()
        tip_ = tip_w(nm); want_ = G.matrix_world @ V((p_.x, p_.y, tgt_l.z))
        v1_ = tip_ - hp_; v2_ = want_ - hp_; v1_ -= ax_ * v1_.dot(ax_); v2_ -= ax_ * v2_.dot(ax_)
        if v1_.length < 1e-4 or v2_.length < 1e-4: break
        an_ = v1_.angle(v2_) * (1 if v1_.cross(v2_).dot(ax_) > 0 else -1); an_ = max(-math.radians(float(opt("--손굴림최대", "25"))), min(math.radians(float(opt("--손굴림최대", "25"))), an_))
        rot_world(f"Hand.{sd}", mathutils.Quaternion(ax_, an_)); _ccd()
    if "--엄지보기" in a:
        p = thumb_tip_local(sd); print(f"엄지끝 y={p.y:.3f} z={p.z:.3f} (목표 y={tgt_l.y:.3f} z={tgt_l.z:.3f}, 처음 y={p0.y:.3f} z={p0.z:.3f})")
def string_yz(k, x):
    """k번째 줄(0 = 1번 가는 줄 … 5 = 6번 굵은 줄)의 기타 로컬 x 자리에서 (y, z)"""
    ys, yn = -0.0265 + k * 0.0106, -0.0182 + k * 0.0073; f = (x + 0.0425) / (NUT + 0.0425)
    return ys + (yn - ys) * f, (ZT + 0.0125) + ((ZFB + 0.0042) - (ZT + 0.0125)) * f
def pluck_measure(t, E):
    """손끝 재기(--손끝재기): 손가락마다 손끝이 맡은 줄(엄지 = 베이스, 검지 3번 · 중지 2번 · 약지 1번)에서 옆(mm)·위(mm)로 얼마나 떨어졌는지"""
    bpy.context.view_layer.update(); Gi = G.matrix_world.inverted(); out = []
    cn_ = ""
    if CODE:
        ts_ = [c["시작초"] for c in CODE["코드"]]; cn_ = CODE["코드"][max(0, sum(1 for x in ts_ if x <= t) - 1)]["코드"]
    for fn, k in (("Thumb", BASS_STR.get(cn_, 4)), ("Index", 2), ("Middle", 1), ("Ring", 0)):
        nm = f"{fn}3.R"
        if nm not in PB: continue
        p = Gi @ (tip_w(nm)); sy, sz = string_yz(k, p.x)
        out.append(f"{fn[:2]}{k + 1}:E{E.get(fn, 0):.2f} 옆{(p.y - sy) * 1000:+5.1f} 위{(p.z - sz) * 1000:+5.1f} x{p.x * 1000:4.0f}")
    print(f"손끝 t={t:5.2f}", " | ".join(out))
def strum_pos(c):
    """스트로크 손 자리 -1(가는 줄 쪽 끝) … +1(굵은 줄 쪽 끝), c = 지난 왕복 수. 내려침(+1 → -1)은 빠르게, 올려침은 느긋하게"""
    u = c % 1.0; DN = float(opt("--내려침비율", "0.42")); sm = lambda x: x * x * (3 - 2 * x)
    return 1 - 2 * sm(u / DN) if u < DN else -1 + 2 * sm((u - DN) / (1 - DN))
def flick_dirs(fd, pd, t):
    """손목 털기 (2026-12-07): 손끝은 줄 높이 길을 그대로 따라가고, 손 기울기만 팔보다 늦게 따라옴 →
       내려칠 땐 손목이 먼저 가고 손끝이 뒤처져(손이 서고), 끝에서 손끝이 휙 넘어감(손이 눕고). 기울기 = (늦은 자리 − 지금 자리) × --털기각 30°
       (손을 줄 길이 축으로 그냥 돌리면 손가락이 줄을 가로질러 뻗어 있어 손끝이 줄 위 2cm 로 떴음)"""
    if t is None or "--예전스트로크" in a: return fd, pd
    c = STRUM * t; lag = float(opt("--털기늦음", "0.09"))
    ang = math.radians(float(opt("--털기각", "30")) * float(opt("--털기", "1.0"))) * (strum_pos(c - lag) - strum_pos(c))
    R = mathutils.Matrix.Rotation(ang, 3, "X"); return tuple(R @ V(fd)), tuple(R @ V(pd))
def wrist_flick(sd, c):
    """손목 털기 덧붙임: 팔뚝이 조금 돌아감(손 축 둘레, 늦게 따라옴) — 손 기울기는 flick_dirs 가 fit_hand 안에서"""
    FL = float(opt("--털기", "1.0"))
    if not FL: return
    lag = float(opt("--털기늦음", "0.09"))
    fa = (W(f"Middle1.{sd}") - W(f"Hand.{sd}")).normalized()           # 손 축 둘레로 살짝 (팔뚝 돌림)
    rot_world(f"Hand.{sd}", mathutils.Quaternion(fa, math.radians(7.0 * FL) * strum_pos(c - lag * 1.6)))
def chord_at(t):
    if not CODE: return ""
    ts_ = [c["시작초"] for c in CODE["코드"]]; return CODE["코드"][max(0, sum(1 for x in ts_ if x <= t) - 1)]["코드"]
def pluck_path(d, sg):
    """튕김 길(mm, 줄 기준 옆·위). sg = +1: 검지·중지·약지(손바닥 쪽 = 굵은 줄 쪽으로 당겨 튕김), -1: 엄지(가는 줄 쪽으로 밀어 튕김)
       d = 그 음의 진행(env_ 와 같은 눈금: -0.5~0 준비, 0~0.4 튕김, 0.4~1.9 풀림), None = 쉼(줄 위에 살짝 떠 대기)"""
    sm = lambda x: (lambda c: c * c * (3 - 2 * c))(min(1.0, max(0.0, x)))
    C_ = float(opt("--줄닿음", "1.0")); HV = float(opt("--대기높이", "5.0")); PY = float(opt("--튕김폭", "8.0")); PZ = float(opt("--튕김들림", "3.5"))
    y0, z0 = -2.5, HV                                                   # 대기: 줄 바로 앞(튕기는 반대쪽) 위
    if d is None or d < -0.5 or d >= 1.9: y, z = y0, z0
    elif d < 0.0: e = sm((d + 0.5) / 0.5); y, z = y0, z0 + (C_ - z0) * e                    # 준비: 손끝을 줄에 내려 얹음
    elif d < 0.4: e = sm(d / 0.4); y, z = y0 + (PY - y0) * e, C_ + (PZ - C_) * e * e        # 튕김: 줄을 밀고 넘어감 (넘을 때 줄 높이)
    else:                                                               # 풀림: 줄 위로 들어 대기 자리로 (줄을 다시 건드리지 않게 위로 크게 돎)
        e = sm((d - 0.4) / 1.5); y = PY + (y0 - PY) * e; z = PZ + (z0 - PZ) * e + 4.0 * math.sin(math.pi * e)
    return sg * y, z
def finger_string(sd, fn, k, d):
    """손끝(끝 마디 끝)을 k번째 줄의 튕김 길(pluck_path) 위 점에 — 끝·가운데 마디는 굽힘 축으로만(옆으로 꺾이지 않게, 뒤로 젖히지 않게), 뿌리 마디는 벌림도"""
    tipn = f"{fn}3.{sd}"
    if tipn not in PB: return
    Gi = G.matrix_world.inverted(); bpy.context.view_layer.update()
    px = (Gi @ (MW @ PB[f"{fn}1.{sd}"].head)).x + float(opt("--손끝앞", "0.0"))   # 줄 길이 방향 자리는 손가락 뿌리 마디에 맞춰 고정 (손끝 자리를 쓰면 굽힐 때 브리지 쪽으로 미끄러지며 줄 밑으로 파고들었음)
    sy, sz = string_yz(k, px); dy, dz = pluck_path(d, 1)
    tgt = G.matrix_world @ V((px, sy + dy / 1000, sz + dz / 1000))
    def bdir(b):                                                       # 마디 방향 = 다음 마디 시작점 쪽 (뼈 끝이 엉터리인 모델도 맞게)
        k_ = int(b[-3]); nx_ = b[:-3] + f"{k_ + 1}" + b[-2:]
        return ((MW @ PB[nx_].head if k_ < 3 and nx_ in PB else tip_w(b)) - MW @ PB[b].head).normalized()
    for _ in range(int(opt("--손끝반복", "40"))):                     # 손끝이 0.5mm 안에 오면 멈춤 (0번 약지처럼 거의 펴야 닿으면 12번으론 4mm 남았음)
        bpy.context.view_layer.update()
        if (tip_w(tipn) - tgt).length < 0.0005: break
        for kk, w in ((2, 1.0), (1, 0.8), (3, 0.0)):                     # 끝마디(3)는 따로 풀지 않고 가운데 마디 굽힘의 --끝마디비 0.65 로 따라감 (사람 손가락처럼; 따로 풀면 끝마디만 84° 꺾여 갈고리 · 마디에 주름)
            b = f"{fn}{kk}.{sd}"; bpy.context.view_layer.update(); tip = tip_w(tipn); h = MW @ PB[b].head
            v1, v2 = tip - h, tgt - h
            if v1.length < 1e-5 or v2.length < 1e-5: continue
            if kk == 1:
                q = v1.rotation_difference(v2); rot_world(b, mathutils.Quaternion(q.axis, min(q.angle * w, math.radians(15)))); continue
            pd = bdir(f"{fn}{kk - 1}.{sd}"); ax = pd.cross(palm_now(sd))      # 굽힘 축은 윗마디 기준 (이 마디 기준이면 젖혀질 때 축이 뒤집혀 -84° 까지 젖혀졌음)
            if ax.length < 1e-6: continue
            ax.normalize(); v1 = v1 - ax * v1.dot(ax); v2 = v2 - ax * v2.dot(ax)
            if v1.length < 1e-5 or v2.length < 1e-5: continue
            an = v1.angle(v2) * (1 if v1.cross(v2).dot(ax) > 0 else -1)
            def bend_(): cd_ = bdir(b); return math.atan2(pd.cross(cd_).dot(ax), pd.dot(cd_))
            b0 = bend_()
            if kk == 3:
                p2_ = bdir(f"{fn}1.{sd}"); c2_ = bdir(f"{fn}2.{sd}"); ax2_ = p2_.cross(palm_now(sd)).normalized()
                an = float(opt("--끝마디비", "0.65")) * math.atan2(p2_.cross(c2_).dot(ax2_), p2_.dot(c2_)) - b0
                rot_world(b, mathutils.Quaternion(ax, an)); continue
            an = max(math.radians(-5) - b0, min(math.radians(110) - b0, an * w))      # 마디 굽힘 -5°~110° 안에서
            rot_world(b, mathutils.Quaternion(ax, max(-math.radians(20), min(math.radians(20), an))))
            bpy.context.view_layer.update(); b1 = bend_()
            if b1 < math.radians(-5) or b1 > math.radians(110): rot_world(b, mathutils.Quaternion(ax, min(math.radians(110), max(math.radians(-5), b1)) - b1))
    if "--손끝디버그" in a and fn == opt("--디버그손가락", "Middle"):
        bpy.context.view_layer.update(); tip = tip_w(tipn); bs_ = []
        for kk in (2, 3):
            pd = bdir(f"{fn}{kk - 1}.{sd}"); ax = pd.cross(palm_now(sd)).normalized(); cd = bdir(f"{fn}{kk}.{sd}")
            bs_.append(round(math.degrees(math.atan2(pd.cross(cd).dot(ax), pd.dot(cd)))))
        kn_ = MW @ PB[f"{fn}1.{sd}"].head; L_ = (tip_w(tipn) - kn_).length
        print(f"  {fn} d={d} 굽힘 {bs_} 남은오차 {(tip - tgt).length * 1000:.1f}mm 뿌리→목표 {(tgt - kn_).length * 1000:.0f}mm 손가락길이 {L_ * 1000:.0f}mm 뿌리높이(줄위) {((Gi @ kn_).z - sz) * 1000:.0f}mm")
def hands(t=None, _force=None):
    """t=None: 정지 샷. t(초): 오른손은 위아래로 줄을 긁고(초당 STRUM 번 왕복), 왼손은 1초마다 코드를 바꿈
       --아르구간 12,15 (사용자 2026-12-07 '12~15초 사이에는 아르페지오 주법'): 그 구간만 손가락으로 뜯고, 끝나기 0.2초 전부터 스트로크 손으로 부드럽게 옮겨 감"""
    if _force is None and t is not None and ARSEG:
        w_ = min(1.0, max(0.0, (t - (ARSEG[1] - 0.2)) / 0.2)) if ARSEG[0] <= t < ARSEG[1] else 1.0
        if 0.0 < w_ < 1.0:                                              # 두 손 모양을 다 만든 뒤 오른팔·손 뼈를 섞음
            nm_ = [k for k in PB.keys() if k.endswith(".R") and k[:-2].rstrip("123") in ("Shoulder", "UpperArm", "ForeArm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little")]
            hands(t, "아르페지오"); A_ = {k: PB[k].matrix_basis.copy() for k in nm_}
            hands(t, "스트로크"); B_ = {k: PB[k].matrix_basis.copy() for k in nm_}
            ws_ = w_ * w_ * (3 - 2 * w_)
            for k in nm_:
                la, ra, sa = A_[k].decompose(); lb, rb, sb = B_[k].decompose()
                PB[k].matrix_basis = mathutils.Matrix.LocRotScale(la.lerp(lb, ws_), ra.slerp(rb, ws_), sa.lerp(sb, ws_))
            bpy.context.view_layer.update(); return
    RM_ = _force or (("아르페지오" if ARSEG[0] <= t < ARSEG[1] else RMODE) if (ARSEG and t is not None) else RMODE)
    ch0_name = ch1_name = ""
    if t is None: sy, sz, ch0, ch1, u = 0.0, 0.0, CHORDS[0], CHORDS[0], 1.0
    else:
        ph = 2 * math.pi * STRUM * t; sy = 0.032 * math.sin(ph); sz = 0.008 * (1 - math.cos(ph)) / 2     # 줄을 가로질러 위아래, 올라갈 때 살짝 뜸
        if "--예전스트로크" not in a:
            # 손목 털기 (사용자 2026-12-07 '스트로크는 손목을 조금 털어주는 느낌, 위아래 같은 동작이라 어색'): 내려칠 때 빠르게(한 번의 42%) · 올려칠 땐 느긋하게,
            #   팔(손 자리)은 조금만 오가고 손목이 늦게 따라오다 끝에서 꺾임(wrist_flick), 올려칠 땐 손을 살짝 들어 가는 줄 쪽만 스침
            sy, sz = 0.032 * float(opt("--팔폭", "1.0")) * strum_pos(STRUM * t), 0.0
            uu = (STRUM * t) % 1.0; DN = float(opt("--내려침비율", "0.42"))
            if uu >= DN: sz = 0.007 * math.sin(math.pi * (uu - DN) / (1 - DN))
        if CODE:                                                         # 음악의 코드 기록에 맞춤: 마디가 끝나기 0.25초 전부터 다음 코드로 옮김
            ts = [c["시작초"] for c in CODE["코드"]]; k = max(0, sum(1 for x in ts if x <= t) - 1)
            nxt = ts[k + 1] if k + 1 < len(ts) else ts[k] + 2 * CODE["박초"]
            ch0_name = CODE["코드"][k]["코드"]; ch1_name = CODE["코드"][min(k + 1, len(ts) - 1)]["코드"]; ch0 = CHORD_SHAPES[ch0_name]; ch1 = CHORD_SHAPES[ch1_name]
            u = min(1.0, max(0.0, (t - (nxt - 0.25)) / 0.25))
        else:
            k = int(t // 1.0); f_ = t - k; ch0, ch1 = CHORDS[k % len(CHORDS)], CHORDS[(k + 1) % len(CHORDS)]
            u = 0.0 if f_ < 0.8 else (f_ - 0.8) / 0.2
        u = u * u * (3 - 2 * u)
        if u >= 1.0: ch0 = ch1; ch0_name = ch1_name; u = 0.0
    sway(t)
    if t is not None and RM_ in ("아르페지오", "악보"):
        # 아르페지오: 손목은 울림구멍 위에 거의 그대로, 손가락을 줄에 걸치고 엄지-검지-중지-약지-중지-검지 차례로 한 줄씩 튕김 (초당 NOTE 번)
        rest = {"Index": 0.38, "Middle": 0.38, "Ring": 0.36, "Little": 0.30}
        fit_hand("R", GW(0.09, -0.012, ZFB + float(opt("--아르손높이", "-0.004"))), GW(0.08, 0.08, ZT + 0.07), GW(*ELBOW_R),   # 손끝이 줄에 닿게 (예전 0.013 은 매크로로 보니 손끝이 줄 위 4~7mm 에 떠 있었음, 2026-12-06)
                 GD(0.12, -0.62, -0.78), GD(0.0, 0.78, -0.62), 0.38, 0.15, per=rest)
        q = t * NOTE + AOFF; seq = ("Thumb", "Index", "Middle", "Ring", "Middle", "Index")
        if "--예전아르페지오" in a:                                     # 예전: 한 손가락만 짧게 굽혔다 바로 멈춤 (비교용)
            fn = seq[int(q) % len(seq)]; ph_ = q - int(q)
            pl = math.sin(math.pi * min(ph_ / 0.35, 1.0)) if ph_ < 0.35 else 0.0
            tq = t * NOTE; tph = tq - int(tq); thumb_on = seq[int(tq) % len(seq)] == "Thumb"
            sw = (-1.0 + 2.0 * min(tph / 0.25, 1.0) ** 1.5) if (thumb_on and tph < 0.25) else (1.0 - 2.0 * min((tph - 0.25) / 0.6, 1.0) if thumb_on else -1.0)
            thumb_strings("R", sw)
            if pl > 0 and fn != "Thumb": curl("R", 0.0, only=(fn,), per={fn: PLUCK * pl})
        else:
            # 부드러운 아르페지오 (사용자 2026-12-06 '아르페지오 오른손이 딱딱하게 움직임'): 예전엔 한 손가락만 0.06초 굽혔다 '딱' 멈추고
            #   나머지 손가락·손목은 꼼짝 안 해서 기계처럼 보였음 → 손가락마다 ① 줄에 미리 닿으며 살짝 굽음(준비) ② 줄을 밀어 튕김
            #   ③ 천천히 풀림(1.5음) 이 겹쳐 이어지고, 이웃 손가락이 따라 조금 움직이며(약지↔새끼), 손목도 튕길 때마다 아주 조금 줄 쪽으로 눌렸다 숨쉬듯 흔들림
            sm = lambda x: (lambda c: c * c * (3 - 2 * c))(min(1.0, max(0.0, x)))
            def env_(d):                                               # d = 그 손가락이 칠 때부터 지난 음 수
                if d < -0.5: return 0.0
                if d < 0.0: return 0.18 * sm((d + 0.5) / 0.5)           # 준비: 줄에 손끝을 얹음
                if d < 0.4: return 0.18 + 0.82 * sm(d / 0.4)            # 튕김
                return sm(1 - (d - 0.4) / 1.5)                          # 풀림
            k0 = int(math.floor(q)); E = {f_: 0.0 for f_ in ("Thumb", "Index", "Middle", "Ring")}
            D = {f_: None for f_ in E}; K = {"Thumb": BASS_STR.get(chord_at(t), 4), "Index": 2, "Middle": 1, "Ring": 0}   # 손가락마다 지금 맡은 음의 진행(d)·줄
            NEND_ = int(round(CODE["연주끝초"] * NOTE)) if CODE and "연주끝초" in CODE else 10 ** 9   # 곡이 끝나면 손가락은 쉼(마지막 음이 풀린 뒤)
            NST_ = int(round(float(opt("--연주시작", "0")) * NOTE))                  # 늦게 들어오는 사람 (합주에서 가락이 3번째 마디부터)
            if ARSEG: NST_ = max(NST_, int(round(ARSEG[0] * NOTE))); NEND_ = min(NEND_, int(round(ARSEG[1] * NOTE)))
            if SCORE:                                                   # 악보를 따라: 음마다 그 손가락이 소리 나는 때(튕김 0.4 지점)에 맞춰 준비·튕김·풀림 (한 음 = 0.25초 눈금)
                import bisect as _bs
                for e_ in SCORE[_bs.bisect_left(SCORE_T, t - 0.6):_bs.bisect_right(SCORE_T, t + 0.3)]:
                    if e_[1] in E:
                        d_ = (t - e_[0]) * 4.0 + 0.4; v_ = env_(d_)
                        if D[e_[1]] is None or v_ > E[e_[1]]: E[e_[1]] = max(E[e_[1]], v_); D[e_[1]] = d_; K[e_[1]] = int(e_[2])
            else:
              for k_ in range(k0 - 3, k0 + 2):
                if k_ < NST_ or k_ >= NEND_: continue
                f_ = seq[k_ % len(seq)]; v_ = env_(q - k_)
                if D[f_] is None or v_ > E[f_]: E[f_] = max(E[f_], v_); D[f_] = q - k_
                if f_ == "Thumb" and v_ > 0: K["Thumb"] = BASS_STR.get(chord_at((k_ + 0.4) / NOTE), 4)
            AR = float(opt("--아르부드럽", "1.0"))                     # 0 = 손가락만, 1 = 이웃 손가락·손목도
            cpl = {"Index": E["Index"] + 0.25 * AR * E["Middle"], "Middle": E["Middle"] + 0.2 * AR * (E["Index"] + E["Ring"]),
                   "Ring": E["Ring"] + 0.25 * AR * E["Middle"], "Little": 0.55 * AR * E["Ring"] + 0.1 * AR * E["Middle"]}
            if AR > 0:                                                  # 손목(손가락보다 먼저): 튕길 때 줄 쪽으로 1° 남짓 눌림 + 박자에 맞춘 아주 작은 흔들림
                bt_ = (CODE["박초"] if CODE else 0.5); tot = sum(E.values())
                pn_ = palm_now("R"); ax_ = pn_.cross(V((0, 0, 1))); ax_ = ax_.normalized() if ax_.length > 1e-4 else V((1, 0, 0))
                rot_world("Hand.R", mathutils.Quaternion(ax_, math.radians(AR * (1.2 * min(tot, 1.5) + 0.8 * math.sin(2 * math.pi * t / (2 * bt_))))))
                rot_world("Hand.R", mathutils.Quaternion(palm_now("R"), math.radians(AR * 1.5 * (E["Thumb"] - 0.4 * E["Ring"]))))
            # 엄지: 바깥(-1)에서 안쪽(+1)으로 쓸어 튕기고 천천히 돌아옴
            ON_STR = opt("--줄맞춤", "on") == "on"
            thumb_strings("R", -1.0 + 2.0 * E["Thumb"], k=K["Thumb"] if ON_STR else None, d=D["Thumb"])
            curl("R", 0.0, only=("Index", "Middle", "Ring", "Little"), per={f_: PLUCK * 0.85 * (v_ - float(opt("--아르중심", "0.28"))) for f_, v_ in cpl.items()})   # 평균 굽힘이 쉼 자세와 같게(겹친 움직임에 손이 갈고리처럼 오므라들지 않게)
            if ON_STR:                                                  # 손끝을 맡은 줄에 (사용자 2026-12-07 '여자모델 2번 아르페지오에서 손가락이 줄을 튕기는 상태 확인')
                for f_ in ("Index", "Middle", "Ring"): finger_string("R", f_, K[f_], D[f_])
            if "--손끝재기" in a: pluck_measure(t, E)
            if "--엄지보기" in a:
                bpy.context.view_layer.update(); print("손끝 높이(줄 0.0625)", {f_: round((G.matrix_world.inverted() @ (tip_w(f"{f_}3.R"))).z, 4) for f_ in ("Thumb", "Index", "Middle", "Ring", "Little") if f"{f_}3.R" in PB})
    else:
        # 스트로크: 손가락을 거의 펴서 줄 위에 살짝 얹고 위아래로 긁음 — 사용자 '오므리지 말고 줄에 살짝 얹은 느낌, 자연스럽게 펴'
        #   기본 = 손 모음 (사용자 2026-12-01 '스트로크는 손을 모아야 됨, 손바닥으로 스트로크는 아닌 듯'): 피크를 쥔 듯 검지를 굽히고 엄지를 그 위에 얹고,
        #   나머지 손가락도 가볍게 말아 모음 → 손톱·검지 마디 쪽이 줄을 스침.  --스트로크손 펴기 = 예전(손가락을 펴서 줄에 얹음)
        if opt("--스트로크손", "모음") == "모음":
            gp = {"Index": 1.00, "Middle": 0.80, "Ring": 0.88, "Little": 0.95}; gp = {k_: v_ * float(opt("--모음세기", "1.0")) for k_, v_ in gp.items()}
            fd_, pd_ = flick_dirs((0.15, -0.90, -0.40), (0.0, 0.40, -0.90), t)
            fit_hand("R", GW(0.09, -0.025 + sy, ZFB + 0.010 + sz), GW(0.08, 0.09, ZT + 0.08), GW(*ELBOW_R),
                     GD(*fd_), GD(*pd_), 0.85, float(opt("--엄지모음", "0.55")), per=gp)
        else:
            fd_, pd_ = flick_dirs((0.15, -0.90, -0.40), (0.0, 0.40, -0.90), t)
            fit_hand("R", GW(0.09, -0.025 + sy, ZFB + 0.016 + sz), GW(0.08, 0.09, ZT + 0.08), GW(*ELBOW_R),
                     GD(*fd_), GD(*pd_), float(opt("--오른손굽힘", "0.08")), 0.10)
        if t is not None and "--예전스트로크" not in a: wrist_flick("R", STRUM * t)
        if t is not None and "--손끝재기" in a:
            bpy.context.view_layer.update(); Gi_ = G.matrix_world.inverted(); ti_ = Gi_ @ (tip_w("Index3.R")); hw_ = Gi_ @ W("Hand.R")
            print(f"스트로크 t={t:5.2f} 손목y {hw_.y * 1000:+6.1f} 검지끝 y {ti_.y * 1000:+6.1f} z {(ti_.z - ZT - 0.0125) * 1000:+5.1f}")
    # 왼손: 손목은 목 아래, 손가락은 목을 감아 손끝이 지판의 줄 바로 위에 (줄을 파고들지 않게)
    fr = ch0[0] + (ch1[0] - ch0[0]) * u; lift = 0.012 * math.sin(math.pi * u)
    per = {k_: (ch0[1][k_] + (ch1[1][k_] - ch0[1][k_]) * u) * float(opt("--왼손말기", "1.2")) for k_ in ch0[1]}; yo = ch0[2] + (ch1[2] - ch0[2]) * u
    xf = fret_x(fr)
    fit_hand("L", GW(xf, 0.008 + yo, ZFB + 0.011 + lift), GW(xf - 0.01, -0.05, ZT - 0.04), GW(xf - 0.25, -0.35, -0.30),
             GD(0.10, 0.62, 0.78), GD(0.0, 0.78, -0.62), float(opt("--왼손굽힘", "0.80")), 0.25, per=per)
    # 손가락마다 다른 자리 (사용자 2026-12-01 '왼손 코드도 손가락이 조금 변화가, 지금은 플랫(바레)을 누르는 것처럼 보임'):
    #   네 손가락이 한 칸에 나란히 눕지 않게 — 지판 길이 방향으로 부채꼴로 벌려(검지는 머리 쪽, 약지·새끼는 몸통 쪽 칸) 서로 다른 칸·줄을 짚음,
    #   코드마다 벌림·들린 손가락이 달라짐 (--손가락벌림 1.0, 0 = 예전)
    SPR = float(opt("--손가락벌림", "1.0"))
    if SPR:
        sp0 = CHORD_SPREAD.get(ch0_name, DEF_SPREAD); sp1 = CHORD_SPREAD.get(ch1_name, DEF_SPREAD)
        pn = palm_now("L")
        for fn_ in ("Index", "Middle", "Ring", "Little"):
            ang_ = math.radians(SPR * FAN_SIGN * (sp0[fn_] + (sp1[fn_] - sp0[fn_]) * u))
            if f"{fn_}1.L" in PB and ang_: rot_world(f"{fn_}1.L", mathutils.Quaternion(pn, ang_))
    # 왼손 엄지: 기타 목 뒤쪽에 걸침 (사용자 '왼손 엄지는 기타 목 뒤쪽으로 걸치고')
    TH = GW(xf - 0.012, -0.006, ZT - 0.031)
    for k_ in (1, 2):
        for _ in range(3): aim(f"Thumb{k_}.L", f"Thumb{k_ + 1}.L", TH - W(f"Thumb{k_}.L"))
def dust_update(t):
    """먼지 알갱이가 천천히 떠다님(아래위로 살랑, 조금씩 위로 떠오름) — 상자 밖으로 나가면 반대편에서 다시 들어옴"""
    if DUST is None or t is None: return
    d = DUST; p = d["lo"] + ((d["p0"] * d["span"] + d["vel"] * t + d["wa"] * np.sin(2 * np.pi * d["wf"] * t + d["wp"]) - 0) % d["span"])
    co = (p[:, None, :] + d["ico"][None, :, :] * d["r"][:, None, None]).reshape(-1, 3).astype(np.float32)
    d["o"].data.vertices.foreach_set("co", co.ravel()); d["o"].data.update()
    if "--먼지보기" in a: print("먼지", co.min(0).round(3), co.max(0).round(3), "반지름", d["r"].min(), d["r"].max(), "점", len(d["o"].data.vertices), len(co))
BASS_STR = {"Am": 4, "A7": 4, "C": 4, "C7": 4, "Dm": 3, "D7": 3, "E": 5, "E7": 5, "G": 5, "G7": 5, "F": 5, "Gm": 5, "Bb": 4, "Cm": 4, "Eb": 4}
def strings_vibrate(t):
    """줄 떨림 (사용자 2026-12-06 '기타줄 튕길 때 줄의 흔들림까지'): 실제 줄은 1초에 수백 번 떨려 영상(24장/초)엔 못 담김 →
       폰 영상에서 보이는 '물결치며 흐르는 줄'(롤링 셔터 물결)처럼: 튕긴 줄이 1~1.5mm 폭으로 물결치다 0.9초 남짓 동안 잦아듦.
       아르페지오 차례(엄지 → 베이스 줄, 검지 3번 · 중지 2번 · 약지 1번 줄)대로, 손가락이 줄을 놓는 순간(튕김 0.4음)부터"""
    if not STRINGS or t is None or (RMODE not in ("아르페지오", "악보") and not ARSEG): return
    seq = ("Thumb", "Index", "Middle", "Ring", "Middle", "Index"); FS = {"Index": 2, "Middle": 1, "Ring": 0}
    TAU = float(opt("--줄잦아듦", "0.9")); AMP = float(opt("--줄떨림폭", "1.0"))
    last = {}
    if SCORE:                                                           # 악보: 음마다 적힌 줄이 그 소리 나는 때부터 떨림
        import bisect as _bs
        for e_ in SCORE[_bs.bisect_left(SCORE_T, t - TAU * 5):_bs.bisect_right(SCORE_T, t)]: last[e_[2]] = max(last.get(e_[2], -1.0), e_[0])
    j1 = int(math.floor(t * NOTE - 0.4 + AOFF)) if not SCORE else -10 ** 6
    for j in range(j1 - int(NOTE * TAU * 4) - 6, j1 + 1):
        if j < round(float(opt("--연주시작", "0")) * NOTE) or (CODE and "연주끝초" in CODE and j >= round(CODE["연주끝초"] * NOTE)): continue
        if ARSEG and not (ARSEG[0] * NOTE <= j < ARSEG[1] * NOTE): continue
        tr = (j + 0.4 - AOFF) / NOTE
        if tr > t: continue
        f_ = seq[j % len(seq)]
        if f_ == "Thumb":
            cn_ = ""
            if CODE:
                ts_ = [c["시작초"] for c in CODE["코드"]]; cn_ = CODE["코드"][max(0, sum(1 for x in ts_ if x <= tr) - 1)]["코드"]
            kk = BASS_STR.get(cn_, 4)
        else: kk = FS[f_]
        last[kk] = max(last.get(kk, -1.0), tr)
    for kk, st in STRINGS.items():
        dt = t - last.get(kk, -99.0)
        if dt > TAU * 5 or dt < 0:
            if st.get("moved"): st["o"].data.vertices.foreach_set("co", st["v0"].ravel()); st["o"].data.update(); st["moved"] = False
            continue
        A = AMP * (0.0022 - 0.00018 * (5 - kk)) * math.exp(-dt / TAU) * min(1.0, dt / 0.03)
        u = st["u"]; m_ = 2.2 + 0.45 * (5 - kk); ph = 2 * math.pi * (1.6 + 0.25 * kk) * t + kk * 1.3
        env = np.sin(np.pi * u)
        dl = 0.6 * A * env * (0.75 * np.sin(2 * np.pi * m_ * u - ph) + 0.25 * np.sin(2 * np.pi * (m_ * 0.5) * u + 1.7 * ph))
        dn = A * env * (0.8 * np.sin(2 * np.pi * m_ * u - ph + 0.8) + 0.2 * np.sin(2 * np.pi * (m_ * 0.5) * u + 1.3 * ph))   # 앞판에 수직으로도 떨림(옆에서 찍는 매크로에서 보임)
        co = st["v0"] + dl[:, None] * st["lat"][None, :] + dn[:, None] * st["nor"][None, :]
        st["o"].data.vertices.foreach_set("co", co.astype(np.float32).ravel()); st["o"].data.update(); st["moved"] = True
ELBOW_R = tuple(float(v) for v in opt("--오른팔꿈치", "-0.13,0.20,0.06").split(","))   # 오른 팔꿈치 쪽 기준점(기타 기준: 길이·위아래·앞뒤) — 기타 위쪽 가장자리 위, 팔뚝이 기타에 얹히게 (사용자 2026-11-29)
# 코드별 왼손 모양 (누르는 칸, 손가락별 굽힘, 손끝 위아래) — 음악 코드 기록(기타연주곡.py --코드기록)에 맞춰 바꿈
# 코드별 손가락 벌림(도, 지판 길이 방향: + = 머리 쪽) — 실제 코드처럼 손가락이 서로 다른 칸에 (2026-12-01)
FAN_SIGN = float(opt("--벌림방향", "1"))
DEF_SPREAD = {"Index": 7, "Middle": 1, "Ring": -5, "Little": -10}
CHORD_SPREAD = {"Am": {"Index": 9, "Middle": -1, "Ring": -4, "Little": -12}, "C": {"Index": 10, "Middle": 0, "Ring": -9, "Little": -14},
                "Dm": {"Index": 8, "Middle": -2, "Ring": -10, "Little": -6}, "E7": {"Index": 9, "Middle": 0, "Ring": -3, "Little": -12},
                "F": {"Index": 3, "Middle": 0, "Ring": -8, "Little": -12}, "G7": {"Index": 9, "Middle": 2, "Ring": -6, "Little": -13},
                "G": {"Index": 9, "Middle": 2, "Ring": -6, "Little": -14}}
CHORD_SHAPES = {"Gm": (3.0, {"Index": 0.80, "Middle": 0.85, "Ring": 0.75, "Little": 0.55}, 0.008),
                "D7": (2.0, {"Index": 0.70, "Middle": 0.90, "Ring": 0.95, "Little": 0.70}, 0.000),
                "Cm": (3.5, {"Index": 0.90, "Middle": 0.80, "Ring": 0.70, "Little": 0.50}, 0.004),
                "Bb": (1.5, {"Index": 0.85, "Middle": 0.75, "Ring": 0.85, "Little": 0.80}, 0.012),
                "Eb": (6.0, {"Index": 0.85, "Middle": 0.75, "Ring": 0.85, "Little": 0.80}, 0.006),
                "F": (1.0, {"Index": 0.90, "Middle": 0.80, "Ring": 0.70, "Little": 0.60}, 0.010),
                # 샹송 왈츠 화음 (사용자 2026-11-29 「가을 다리 밑 왈츠」): 낮은 칸 열린 화음 모양
                "Am": (1.5, {"Index": 0.75, "Middle": 0.90, "Ring": 0.90, "Little": 0.40}, 0.004),
                "Dm": (2.5, {"Index": 0.70, "Middle": 0.85, "Ring": 0.95, "Little": 0.45}, 0.010),
                "G7": (2.5, {"Index": 0.65, "Middle": 0.90, "Ring": 0.60, "Little": 0.85}, 0.002),
                "C": (2.0, {"Index": 0.80, "Middle": 0.90, "Ring": 0.95, "Little": 0.40}, 0.006),
                "E7": (1.5, {"Index": 0.70, "Middle": 0.90, "Ring": 0.50, "Little": 0.45}, 0.000),
                "C7": (2.5, {"Index": 0.80, "Middle": 0.90, "Ring": 0.95, "Little": 0.75}, 0.006),
                "A7": (1.5, {"Index": 0.60, "Middle": 0.90, "Ring": 0.85, "Little": 0.45}, 0.004),
                "G": (2.5, {"Index": 0.65, "Middle": 0.90, "Ring": 0.55, "Little": 0.90}, 0.002)}   # 트로트 「드림 트롯」 (2026-12-14): 열린 G — G7 과 같은 자리, 새끼가 1번 줄 3칸
import json as _json
CODE = _json.load(open(opt("--코드표", ""), encoding="utf-8")) if "--코드표" in a else None
STRUM = float(opt("--긁기", "2.0")); RMODE = opt("--오른손", "스트로크"); NOTE = float(opt("--음", str(CODE["아르페지오_초당"]) if CODE else "5")); PLUCK = float(opt("--튕김", "0.7"))
ARSEG = tuple(float(x) for x in opt("--아르구간", "").split(",")) if opt("--아르구간", "") else None   # 스트로크 곡에서 이 구간(초)만 아르페지오 (사용자 2026-12-07)
AOFF = 0.4 if ("--아르박맞춤" in a or ARSEG) else 0.0              # 소리 나는 순간(튕김 0.4음)을 박자 눈금 j/NOTE 에 맞춤 — 곡이 박에 맞춰 뜯을 때   # --오른손 스트로크|아르페지오 (사용자 2026-11-29 '아르페지오, 스트로크도')
SCORE = sorted(CODE["악보"][opt("--파트", "2")]) if (RMODE == "악보" and CODE and "악보" in CODE) else None   # 아르페지오 생성기 악보: [소리 나는 초, 손가락, 줄, 음] (사용자 2026-12-06 '아르페지오 생성기')
SCORE_T = [e[0] for e in SCORE] if SCORE else []
ACC = opt("--악기", "기타") == "아코디언"
if ACC:
    # ── 아코디언 (사용자 2026-11-30 '아코디언 연주 샷 — 아나운서2, 빨강 아코디언, 직접 만들어 줘') ──
    #   블렌더로 직접 만든 피아노 아코디언(오리지널): 오른쪽(인물 기준) 건반 상자(빨간 셀룰로이드·은빛 그릴·건반 41개), 가운데 주름 바람통(빨강·검은 모서리),
    #   왼쪽 베이스 상자(단추 72개·손 끈), 어깨끈 둘. 로컬: x = 인물 오른쪽(-)→왼쪽(+), y = 앞(-)→가슴(+), z = 위. 기타는 숨김
    import bmesh
    for o_ in parts: o_.hide_render = True; o_.hide_viewport = True
    A = bpy.data.objects.new("아코디언", None); sc.collection.objects.link(A); APARTS = []
    M_CEL = mat("빨강셀룰로이드", (0.42, 0.012, 0.014), 0.22, coat=0.9); M_BEL = mat("바람통", (0.36, 0.01, 0.014), 0.55)
    M_BELK = mat("바람통모서리", (0.02, 0.02, 0.022), 0.35, 0.6); M_GRL = mat("그릴", (0.75, 0.74, 0.72), 0.3, 1.0)
    if opt("--아코디언색", "빨강") == "스팀펑크":                        # 스팀펑크 (사용자 2026-12-03): 짙은 갈색 셀룰로이드(거북등 결) · 옥스블러드 가죽 바람통 · 놋쇠 철망·모서리
        M_CEL = mat("갈색셀룰로이드", (0.06, 0.022, 0.008), 0.22, coat=0.9, wood=((0.025, 0.008, 0.003), 9.0)); M_BEL = mat("바람통", (0.11, 0.025, 0.018), 0.6)
        M_BELK = mat("바람통모서리", (0.66, 0.46, 0.2), 0.3, 1.0); M_GRL = mat("그릴", (0.7, 0.5, 0.22), 0.3, 1.0)
    M_WK = mat("흰건반", (0.86, 0.84, 0.79), 0.25, coat=0.4); M_BK = mat("검은건반", (0.012, 0.011, 0.012), 0.3, coat=0.4)
    M_BTN = mat("베이스단추", (0.85, 0.83, 0.78), 0.3, coat=0.3); M_ABLK = mat("검은테", (0.015, 0.012, 0.012), 0.4)
    def alink(o, m=None, par=None):
        if m is not None: o.data.materials.clear(); o.data.materials.append(m)
        o.parent = par or A; APARTS.append(o); return o
    def cube(nm, c, s, m, par=None, bev=0.003):
        bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.name = nm; o.scale = s
        if bev: b_ = o.modifiers.new("b", "BEVEL"); b_.width = bev; b_.segments = 3
        return alink(o, m, par)
    def acyl(nm, r, h, c, m, rot=(0, 0, 0), par=None, verts=24):
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=c, rotation=rot, vertices=verts); o = bpy.context.object; o.name = nm
        bpy.ops.object.shade_smooth(); return alink(o, m, par)
    AH, AD = 0.40, 0.17                                                     # 높이, 두께(앞뒤)
    XT0, XT1 = -0.215, -0.125                                               # 건반 상자 (인물 오른쪽)
    XB0, XB1 = 0.035, 0.115                                                 # 베이스 상자 (닫힌 바람통 기준)
    # 건반 상자: 셀룰로이드 몸 + 바깥 끝면 은빛 그릴 + 검은 테
    cube("건반상자", ((XT0 + XT1) / 2 + 0.004, 0.004, 0), (XT1 - XT0 - 0.008, AD - 0.008, AH), M_CEL, bev=0.006)
    cube("그릴", (XT0 + 0.006, 0.006, 0.02), (0.004, AD * 0.78, AH * 0.72), M_GRL, bev=0.002)
    for k in range(9):                                                      # 그릴 가로 장식 줄
        cube(f"그릴줄{k}", (XT0 + 0.0035, 0.006, -0.11 + k * 0.03), (0.003, AD * 0.74, 0.004), M_ABLK, bev=0)
    cube("상자테", (XT1 - 0.004, 0, 0), (0.008, AD + 0.004, AH + 0.004), M_ABLK, bev=0.002)
    # 건반: 상자 앞면(-y)에 세로로 흰 건반 24개, 검은 건반은 피아노 차례(2·3 묶음). 건반은 x 방향으로 길고, 바깥(인물 오른쪽)으로 18° 돌려 앞·바깥을 봄
    KB = bpy.data.objects.new("건반판", None); sc.collection.objects.link(KB); KB.parent = A
    KB.location = ((XT0 + XT1) / 2 - 0.006, -AD / 2, 0.0); KB.rotation_euler = (0, 0, math.radians(-float(opt("--건반각", "18"))))   # 건반 면이 앞에서 바깥(인물 오른쪽)으로 돌아간 각
    NW = 24; KW = (AH - 0.03) / NW
    cube("건반바닥", (0, 0.004, 0), (0.088, 0.012, AH - 0.01), M_ABLK, par=KB, bev=0.002)
    for k in range(NW):
        zc = -AH / 2 + 0.015 + KW * (k + 0.5)
        cube(f"흰건반{k}", (-0.002, -0.008, zc), (0.082, 0.012, KW - 0.0012), M_WK, par=KB, bev=0.0012)
        if k % 7 not in (2, 6) and k < NW - 1:                           # 검은 건반 (흰 건반 사이, 더 짧고 높게) — 바람통 쪽(안쪽)에: 피아노 아코디언 건반은 바람통 쪽을 향해 놓이고 손은 바깥에서 짚음(사용자 2026-12-01 검은 건반 위치 지적, 예전엔 바깥쪽에 있었음)
            cube(f"검은건반{k}", (float(opt("--검은건반x", "0.020")), -0.017, zc + KW / 2), (0.044, 0.009, KW * 0.42), M_BK, par=KB, bev=0.001)
    # 바람통: 주름(접힌 곳 안쪽 1.2cm), 접힌 곳마다 검은 쇠 모서리
    BEL = bpy.data.objects.new("바람통축", None); sc.collection.objects.link(BEL); BEL.parent = A; BEL.location = (XT1, 0, 0)
    NF = 16; LB = XB0 - XT1; me_ = bpy.data.meshes.new("바람통"); bm = bmesh.new(); rings = []
    for i in range(NF * 2 + 1):
        x_ = LB * i / (NF * 2); ins = 0.0 if i % 2 == 0 else 0.013; hy, hz = AD / 2 - 0.004 - ins, AH / 2 - 0.004 - ins
        rings.append([bm.verts.new((x_, sy * hy, sz * hz)) for sy, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(4): bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
    bm.to_mesh(me_); bm.free(); bo = bpy.data.objects.new("바람통", me_); sc.collection.objects.link(bo); alink(bo, M_BEL, BEL)
    for i in range(0, NF * 2 + 1, 2):                                       # 바깥 접힌 곳 모서리 쇠
        for sy in (-1, 1):
            for sz in (-1, 1):
                cube(f"모서리{i}", (LB * i / (NF * 2), sy * (AD / 2 - 0.012), sz * (AH / 2 - 0.012)), (0.004, 0.026, 0.026), M_BELK, par=BEL, bev=0.001)
    for i in range(0, NF * 2 + 1, 4):                                       # 바람통 흰 줄무늬(가장자리 테)
        for sz in (-1, 1): cube(f"바람통테{i}", (LB * i / (NF * 2), 0, sz * (AH / 2 - 0.002)), (0.002, AD * 0.7, 0.003), M_GRL, par=BEL, bev=0)
    # 베이스 상자 (바람통이 펴지면 왼쪽으로 움직임): 셀룰로이드 몸, 바깥 끝면에 단추 6줄×12, 손 끈
    BB = bpy.data.objects.new("베이스축", None); sc.collection.objects.link(BB); BB.parent = A; BB.location = (0, 0, 0)
    cube("베이스상자", ((XB0 + XB1) / 2, 0.004, 0), (XB1 - XB0, AD - 0.008, AH), M_CEL, par=BB, bev=0.006)
    cube("베이스테", (XB0 + 0.004, 0, 0), (0.008, AD + 0.004, AH + 0.004), M_ABLK, par=BB, bev=0.002)
    for r in range(6):
        for k in range(12):
            acyl(f"베이스단추{r}_{k}", 0.0045, 0.006, (XB1 + 0.002, -AD / 2 + 0.018 + r * 0.011, -0.14 + k * 0.024 + (r % 2) * 0.006), M_BTN, rot=(0, math.pi / 2, 0), par=BB, verts=14)
    cube("손끈", (XB1 + 0.012, 0.03, 0.0), (0.006, 0.05, 0.24), mat("손끈가죽", (0.03, 0.012, 0.008), 0.5), par=BB, bev=0.003)
    for sy in (-1, 1): cube("끈고리", (XB1 + 0.004, 0.03, sy * 0.125), (0.014, 0.03, 0.012), M_GRL, par=BB, bev=0.002)
    # 놓기: 가슴 앞, 뒤판(+y)이 몸 앞 1cm
    AZ = float(opt("--아코디언높이", "1.05")); AXc = float(opt("--아코디언x", "0.03"))
    fr_ = [body_front(AXc + dx, AZ + dz) for dx in (-0.1, 0, 0.1) for dz in (-0.12, 0, 0.12)]
    fr_ = min(v for v in fr_ if v is not None); AY = fr_ - 0.01 - AD / 2
    A.location = (AXc, AY, AZ); bpy.context.view_layer.update()
    for o_ in APARTS: o_.select_set(False)
    print(f"  아코디언: 가슴 앞 y {fr_:.3f}, 가운데 ({AXc:.2f}, {AY:.3f}, {AZ:.2f})")
    def AW(x, y, z): return A.matrix_world @ V((x, y, z))
    OPEN = [0.0]
    def acc_open(t):                                                        # 바람통 펴짐 (m): 4박 동안 펴고 4박 동안 접음
        if t is None: return 0.035
        bt = (CODE["박초"] if CODE else 0.5); BA = float(opt("--바람통", "0.04"))   # 펴짐 폭(m) — 크면 왼팔이 더 크게 밀고 당김
        return 0.035 + BA * (1 + math.sin(2 * math.pi * t / (8 * bt) - math.pi / 2))
    ACC_NOTES = sorted(_json.load(open(opt("--악보", ""), encoding="utf-8"))) if "--악보" in a else []   # [시작 박, 끝 박, 음] — 오른손가락이 이대로 건반을 누름
    ACC_BT = CODE["박초"] if CODE else 0.5
    BEL_KIDS = [(c, c.location.copy()) for c in bpy.data.objects if c.parent == BEL]
    BEL_CO = np.array([v.co[:] for v in me_.vertices])
    def fan(op, th):
        """바람통을 부채꼴로 (사용자 2026-12-01 '바람 넣고 뺄 때 위쪽을 기울이며, 반대로 할 땐 위쪽을 반대로'): 펼 때는 위쪽이 먼저 더 벌어지고,
           접을 때는 위쪽이 먼저 닫힘(아래가 더 벌어짐) — 베이스 상자를 바람통 끝 가운데를 축으로 th 만큼 돌리고, 주름은 높이에 따라 벌어진 만큼 늘림"""
        tn = math.tan(th); co = BEL_CO.copy(); f_ = co[:, 0] / LB; co[:, 0] = f_ * (LB + op + co[:, 2] * tn)
        me_.vertices.foreach_set("co", co.reshape(-1).astype(np.float32)); me_.update(); BEL.scale = (1, 1, 1)
        for c, l0 in BEL_KIDS:
            f2 = l0.x / LB; c.location = (f2 * (LB + op + l0.z * tn), l0.y, l0.z); c.rotation_euler = (0, th * f2, 0)
        R = mathutils.Matrix.Rotation(th, 3, "Y"); cpv = V((XB0, 0, 0)); BB.rotation_euler = (0, th, 0); BB.location = V((op, 0, 0)) + cpv - R @ cpv
    def hands(t=None):
        sway(t); op = acc_open(t)
        bt_ = (CODE["박초"] if CODE else 0.5); th = -math.radians(float(opt("--바람통기울기", "8"))) * (math.sin(2 * math.pi * t / (8 * bt_)) if t is not None else 0.0)
        fan(op, th); bpy.context.view_layer.update()
        # 오른손: 손바닥이 건반(뒤쪽)을 보고 손가락은 안쪽(인물 왼쪽)·아래로, 손끝이 건반 위 — 영상에선 손가락이 차례로 건반을 누름
        kz = 0.05 + (0.025 * math.sin(2 * math.pi * t / 2.0) if t is not None else 0.0)
        per = {"Index": 0.55, "Middle": 0.55, "Ring": 0.5, "Little": 0.45}
        if t is not None and ACC_NOTES:
            # 악보대로 (사용자 2026-12-01 '손가락 움직임도 잘해줘'): 지금 울리는 음마다 그 음에 맞는 손가락이 건반을 누르고 음이 끝날 때까지 누른 채,
            #   손은 음 높이를 따라 건반 위아래로 옮겨 감(피아노 아코디언은 낮은 음이 위쪽) — 음이 바뀔 때 0.12초 동안 부드럽게
            b_ = t / ACC_BT; act = [n_ for n_ in ACC_NOTES if n_[0] <= b_ < n_[1]]
            prev = [n_ for n_ in ACC_NOTES if n_[1] <= b_ + 1e-6]; top = max(act, key=lambda n_: n_[2]) if act else (prev[-1] if prev else ACC_NOTES[0])
            pz = lambda m_: max(-0.12, min(0.12, 0.10 - (m_ - 64) / 17 * 0.20))
            kz = pz(top[2])
            if act and prev:
                u_ = min(1.0, (b_ - top[0]) * ACC_BT / 0.12); kz = pz(prev[-1][2]) + (kz - pz(prev[-1][2])) * (u_ * u_ * (3 - 2 * u_))
            FN = ("Index", "Middle", "Ring", "Little")
            for n_ in act:
                fn = FN[(n_[2] - top[2] + 7 * 4) // 2 % 4] if n_ is not top else FN[(top[2] // 2) % 3]
                if n_ is not top and fn == FN[(top[2] // 2) % 3]: fn = "Little"
                a_ = min(1.0, (b_ - n_[0]) * ACC_BT / 0.06); r_ = min(1.0, (n_[1] - b_) * ACC_BT / 0.08); per[fn] += 0.38 * min(a_, r_)
        elif t is not None:
            q = t * float(opt("--음", "4")); fn = ("Index", "Middle", "Ring", "Middle", "Index", "Little")[int(q) % 6]; ph_ = q - int(q)
            per[fn] += 0.35 * (math.sin(math.pi * min(ph_ / 0.4, 1.0)) if ph_ < 0.4 else 0.0)
        kb_tip = KB.matrix_world @ V((0.0, -0.016, kz))
        fit_hand("R", kb_tip, kb_tip + V((-0.07, -0.05, 0.05)), AW(-0.45, 0.02, -0.18), V((0.6, 0.35, -0.72)), V((0.25, 0.97, 0.0)), 0.5, 0.25, per=per)
        # 왼손: 손 끈 아래로 베이스 상자 바깥 끝면에 손바닥, 손가락은 앞쪽 단추 줄로
        bx = XB1 + op
        perL = None
        if t is not None:                                                   # 왼손: 박마다 베이스 단추(근음)·화음 단추를 손가락으로 번갈아 누름
            bq = t / ACC_BT; fnL = ("Middle", "Index", "Ring", "Index")[int(bq) % 4]; phL = bq - int(bq)
            perL = {"Index": 0.6, "Middle": 0.6, "Ring": 0.55, "Little": 0.5}; perL[fnL] += 0.3 * (math.sin(math.pi * min(phL / 0.3, 1.0)) if phL < 0.3 else 0.0)
        fit_hand("L", AW(bx + 0.004, -AD / 2 + 0.02, 0.0), AW(bx + 0.018, 0.035, 0.03), AW(bx + 0.35, 0.08, -0.15),
                 V((-0.1, -0.8, -0.55)), V((-1.0, 0.0, 0.0)), 0.6, 0.2, per=perL)
    def strap(pts, nm, w=0.032):
        cp = []
        for i in range(len(pts) - 1):
            p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
            for k in range(12):
                t_ = k / 12; cp.append(0.5 * ((2 * p1) + (-p0 + p2) * t_ + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t_ * t_ + (-p0 + 3 * p1 - 3 * p2 + p3) * t_ ** 3))
        cp.append(pts[-1]); bm = bmesh.new(); prev = None
        for i, p in enumerate(cp):
            tg = (cp[min(i + 1, len(cp) - 1)] - cp[max(i - 1, 0)]).normalized(); side = V((1, 0, 0)) - tg * tg.x; side.normalize(); nrm = tg.cross(side).normalized()
            ring = [bm.verts.new(p + side * sw * w / 2 + nrm * nw * 0.002) for sw, nw in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            if prev:
                for k in range(4): bm.faces.new((prev[k], prev[(k + 1) % 4], ring[(k + 1) % 4], ring[k]))
            prev = ring
        me2 = bpy.data.meshes.new(nm); bm.to_mesh(me2); bm.free(); so = bpy.data.objects.new(nm, me2); sc.collection.objects.link(so); so.data.materials.append(M_STRAP)
    def shoulder_straps():
        OFF = 0.012
        for sd, xs in (("R", -0.075), ("L", 0.085)):
            ua = W(f"UpperArm.{sd}"); xs_ = (ua.x + xs) / 2; tz = min(body_top(xs_, ua.y) or (ua.z + 0.08), ua.z + 0.085)
            pts = [AW(xs - AXc * 0, AD / 2 - 0.01, AH / 2 - 0.02),
                   V((xs_, (body_front(xs_, tz - 0.08) or ua.y - 0.08) - OFF, tz - 0.08)), V((xs_, ua.y, tz + OFF)),
                   V((xs_, (body_front(xs_, tz - 0.1, True) or ua.y + 0.1) + OFF, tz - 0.1)),
                   V((xs_ * 1.25, (body_front(xs_, AZ + 0.05, True) or ua.y + 0.1) + OFF * 0.5, AZ + 0.05)),
                   AW(xs, AD / 2 - 0.01, -AH / 2 + 0.03)]
            strap(pts, f"어깨끈{sd}")
BIKE = opt("--악기", "기타") == "자전거"
if BIKE:
    # ── 자전거 (사용자 2026-11-30 '자전거 타는 여자아나운서1 샷') ──
    #   블렌더로 직접 만든 레트로 시티 자전거(오리지널): 바퀴 둘(타이어·림·바큇살 24·허브), 다이아몬드 몸체(관), 안장, 핸들(손잡이), 체인링·크랭크·페달, 앞 바구니
    #   방향: 자전거 앞 = -y(카메라 쪽). 안장은 엉덩관절 바로 밑, 페달은 다리 IK, 손은 핸들 손잡이, 몸은 앞으로 --숙임° 숙임. 영상이면 페달이 돎(--페달 초당 바퀴 수)
    import bmesh
    for o_ in parts: o_.hide_render = True; o_.hide_viewport = True
    B = bpy.data.objects.new("자전거", None); sc.collection.objects.link(B); BPARTS = []
    BC = tuple(float(v) for v in opt("--자전거색", "0.36,0.66,0.6").split(","))          # 레트로 민트
    M_FR = mat("자전거몸체", BC, 0.3, coat=0.7); M_TI = mat("타이어", (0.02, 0.02, 0.02), 0.7); M_CR = mat("크롬", (0.85, 0.85, 0.86), 0.18, 1.0)
    M_SA = mat("안장", (0.32, 0.18, 0.09), 0.45, coat=0.3); M_GR = mat("손잡이", (0.30, 0.17, 0.08), 0.55); M_BK = mat("바구니", (0.55, 0.38, 0.2), 0.7, wood=((0.42, 0.27, 0.13), 12.0))
    def blink_(o, m):
        o.data.materials.clear(); o.data.materials.append(m); o.parent = B; BPARTS.append(o); return o
    def tube(nm, p0, p1, r, m, verts=20):
        d = V(p1) - V(p0); bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=(V(p0) + V(p1)) / 2, vertices=verts); o = bpy.context.object; o.name = nm
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); bpy.ops.object.shade_smooth(); return blink_(o, m)
    def torus(nm, c, R, r, m):
        bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=c, rotation=(0, math.pi / 2, 0), major_segments=64, minor_segments=12); o = bpy.context.object; o.name = nm
        bpy.ops.object.shade_smooth(); return blink_(o, m)
    hipL, hipR = W("UpperLeg.L"), W("UpperLeg.R"); hip = (hipL + hipR) / 2
    SZ = hip.z - float(opt("--안장아래", "0.075")); SY = hip.y + 0.03                  # 안장 윗면
    WR = 0.33; BBZ = 0.29; BBY = SY - 0.17; RAY = BBY + 0.43; FAY = BBY - 0.63; AZ = WR
    HTt, HTb = V((0, FAY + 0.17, 0.93)), V((0, FAY + 0.08, 0.66))                     # 머리관 위·아래
    ST = V((0, SY + 0.005, SZ - 0.09))                                                 # 안장 기둥 위
    for nm, p0, p1, r in (("안장관", (0, BBY, BBZ), ST, 0.016), ("아래관", (0, BBY, BBZ), HTb, 0.018),
                          ("머리관", HTb, HTt, 0.019)):
        tube(nm, p0, p1, r, M_FR)
    LT0, LT1 = HTt + (HTb - HTt) * 0.35, V((0, BBY + (ST.y - BBY) * 0.35, BBZ + (ST.z - BBZ) * 0.35))   # 여성용(스텝스루) 낮은 관 — 치마를 입고 타기 좋게 윗관 대신 (사용자 2026-11-30)
    LTm = (LT0 + LT1) / 2 + V((0, 0, -0.12)); tube("낮은관1", LT0, LTm, 0.016, M_FR); tube("낮은관2", LTm, LT1, 0.016, M_FR)
    for sx in (-0.045, 0.045):
        tube("뒤아래관", (sx * 0.5, BBY, BBZ), (sx, RAY, AZ), 0.009, M_FR); tube("뒤위관", (sx * 0.4, ST.y, ST.z - 0.04), (sx, RAY, AZ), 0.008, M_FR)
        tube("앞포크", (sx * 0.6, HTb.y, HTb.z), (sx, FAY, AZ), 0.010, M_FR)
    for cy in (RAY, FAY):                                                              # 바퀴
        torus("타이어", (0, cy, AZ), WR - 0.018, 0.018, M_TI); torus("림", (0, cy, AZ), WR - 0.04, 0.007, M_CR)
        tube("허브", (-0.05, cy, AZ), (0.05, cy, AZ), 0.018, M_CR, 16)
        for k in range(24):
            an = 2 * math.pi * k / 24; side = -0.03 if k % 2 else 0.03
            tube("바큇살", (side, cy, AZ), (0, cy + (WR - 0.045) * math.cos(an), AZ + (WR - 0.045) * math.sin(an)), 0.0012, M_CR, 6)
    tube("안장기둥", ST, ST + V((0, 0.005, 0.07)), 0.012, M_CR)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0, SY + 0.03, SZ - 0.02)); sa = bpy.context.object; sa.name = "안장"; sa.scale = (0.085, 0.14, 0.03); bpy.ops.object.shade_smooth(); blink_(sa, M_SA)
    HB = HTt + V((0, 0.0, 0.14)); tube("핸들기둥", HTt, HB, 0.012, M_CR)
    GRX = 0.27; GR = {s: HB + V((s * GRX, float(opt("--핸들당김", "0.2")), 0.03)) for s in (-1, 1)}                # 손잡이 (뒤로 휘어 사람 쪽)
    tube("핸들", HB + V((-0.12, 0, 0)), HB + V((0.12, 0, 0)), 0.011, M_CR)
    for s in (-1, 1):
        tube("핸들굽이", HB + V((s * 0.12, 0, 0)), GR[s] + V((-s * 0.05, -0.02, 0)), 0.011, M_CR); tube("손잡이", GR[s] + V((-s * 0.05, -0.02, 0)), GR[s] + V((s * 0.04, 0.01, 0)), 0.016, M_GR)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.095, depth=0.006, location=(-0.06, BBY, BBZ), rotation=(0, math.pi / 2, 0), vertices=40); blink_(bpy.context.object, M_CR)   # 체인링(오른쪽 = -x)
    tube("체인위", (-0.06, BBY, BBZ + 0.09), (-0.06, RAY, AZ + 0.04), 0.003, M_TI, 6); tube("체인아래", (-0.06, BBY, BBZ - 0.09), (-0.06, RAY, AZ - 0.04), 0.003, M_TI, 6)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, FAY - 0.04, HTt.z - 0.1)); bk_ = bpy.context.object; bk_.name = "바구니"; bk_.scale = (0.32, 0.24, 0.2)
    bpy.context.view_layer.objects.active = bk_; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.subdivide(number_cuts=7)
    bpy.ops.mesh.select_all(action="DESELECT"); bpy.ops.object.mode_set(mode="OBJECT")
    for f_ in bk_.data.polygons: f_.select = f_.normal.z > 0.9                     # 윗면은 열어 둠(바구니 입구)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.delete(type="FACE"); bpy.ops.object.mode_set(mode="OBJECT")
    m_ = bk_.modifiers.new("w", "WIREFRAME"); m_.thickness = 0.006; blink_(bk_, M_BK)   # 엮은 바구니 (살만 보이던 것 → 촘촘하게)
    CR = bpy.data.objects.new("크랭크축", None); sc.collection.objects.link(CR); CR.parent = B; CR.location = (0, BBY, BBZ)
    CRANK = 0.17; PED = {}
    for s, ph in ((-1, 0.0), (1, math.pi)):                                            # 오른쪽(-x) 크랭크 0°, 왼쪽 180°
        arm_ = bpy.data.objects.new(f"크랭크{s}", None); sc.collection.objects.link(arm_); arm_.parent = CR; arm_.rotation_euler = (ph, 0, 0)
        o = tube("크랭크팔", (s * 0.075, 0, 0), (s * 0.085, -CRANK, 0), 0.008, M_CR); o.parent = arm_
        o = tube("페달", (s * 0.085, -CRANK, 0), (s * 0.15, -CRANK, 0), 0.012, M_TI, 8); o.parent = arm_
        PED[s] = arm_
    bpy.context.view_layer.update()
    BIKEC = V((0, (RAY + FAY) / 2, 0.78))
    print(f"  자전거: 안장 높이 {SZ:.2f}, 바퀴 지름 {2 * WR:.2f}")
    LEAN = math.radians(float(opt("--숙임", "20")))
    _n0 = W("Neck").copy()                                               # 골반부터 앞으로 (등뼈만 굽히면 거의 꼿꼿해 보였음) — 다리는 아래에서 페달로 다시 맞춤
    for bn_, f_ in (("Hips", 0.5), ("Spine", 0.3), ("Chest", 0.2)):
        if bn_ in PB: rot_world(bn_, mathutils.Quaternion(V((1, 0, 0)), LEAN * f_))
    print("  숙임 목 이동", tuple(round(v, 3) for v in (W("Neck") - _n0)))
    rot_world("Neck", mathutils.Quaternion(V((1, 0, 0)), -LEAN * 0.5)); rot_world("Head", mathutils.Quaternion(V((1, 0, 0)), -LEAN * 0.4))   # 얼굴은 앞을 봄
    def _leg_to(sd, ank, pole):                                          # 다리 두 마디 IK (leg_to 는 뒤에서 정의돼 여기서 따로)
        S = W(f"UpperLeg.{sd}"); l1 = (W(f"LowerLeg.{sd}") - S).length; l2 = (W(f"Foot.{sd}") - W(f"LowerLeg.{sd}")).length
        d = min((ank - S).length, (l1 + l2) * 0.999); u = (ank - S).normalized(); a_ = (l1 * l1 - l2 * l2 + d * d) / (2 * d); h_ = math.sqrt(max(l1 * l1 - a_ * a_, 0))
        p = pole - S; p = (p - u * p.dot(u)).normalized(); E = S + u * a_ + p * h_
        aim(f"UpperLeg.{sd}", f"LowerLeg.{sd}", E - S); aim(f"LowerLeg.{sd}", f"Foot.{sd}", ank - W(f"LowerLeg.{sd}"))
    PEDS = float(opt("--페달", "0.9"))
    def hands(t=None):
        sway(t)
        th = 2 * math.pi * PEDS * (t or 0.0) + math.radians(float(opt("--크랭크각", "60")))
        CR.rotation_euler = (th, 0, 0); bpy.context.view_layer.update()
        for s, sd in ((-1, "R"), (1, "L")):
            p_ = PED[s].matrix_world @ V((s * 0.12, -CRANK, 0.0)) + V((0, 0, 0.055))       # 발목 = 페달 위 5.5cm
            _leg_to(sd, p_, p_ + V((0, -0.6, 0.35)))                                          # 무릎은 앞쪽 위로
        for s, sd in ((-1, "R"), (1, "L")):
            g_ = GR[s] + V((0, 0.0, 0.035))
            fit_hand(sd, g_ + V((-s * 0.0, -0.03, -0.035)), g_ + V((0, 0.07, 0.01)), g_ + V((s * 0.35, 0.25, -0.25)), V((-s * 0.25, -0.75, -0.6)), V((0, 0.1, -1)), 0.75, 0.4)
SKATE = opt("--악기", "기타") == "스케이트보드"
if SKATE:
    # ── 스케이트보드 (사용자 2026-12-01 '여자아나운서2번 스케이트보드 타는 장면샷') ──
    #   블렌더로 직접 만든 스케이트보드(오리지널): 앞뒤가 들린 데크(옆으로 살짝 오목, 위는 검은 사포 면, 아래는 색 그림), 트럭 둘(받침판·축), 바퀴 넷
    #   자세: 옆으로 선 기본 자세(왼발 앞, 가는 쪽 = 인물 왼쪽 +X), 왼발은 앞 트럭 위에 비스듬히, 오른발은 뒤 트럭 위에 가로로, 무릎 굽혀 몸을 낮춤,
    #   상체는 가는 쪽으로 조금 돌리고, 두 팔은 몸 옆으로 벌려 균형, 고개는 가는 쪽을 봄
    import bmesh
    for o_ in parts: o_.hide_render = True; o_.hide_viewport = True
    SB = bpy.data.objects.new("스케이트보드", None); sc.collection.objects.link(SB); SBP = []
    M_GRIP = mat("사포", (0.025, 0.025, 0.027), 0.95); M_DECK = mat("데크아래", tuple(float(v) for v in opt("--보드색", "0.75,0.12,0.06").split(",")), 0.45, coat=0.5)
    M_TRK = mat("트럭", (0.62, 0.63, 0.66), 0.3, 1.0); M_WHL = mat("바퀴", tuple(float(v) for v in opt("--바퀴색", "0.85,0.82,0.7").split(",")), 0.5)
    def sl(o, m=None):
        if m is not None: o.data.materials.clear(); o.data.materials.append(m)
        o.parent = SB; SBP.append(o); return o
    WR_, WW_ = 0.028, 0.034; TX = 0.205; AXZ = WR_; DB = AXZ + 0.040; DT = 0.012          # 바퀴 반지름·폭, 트럭 자리, 축 높이, 데크 밑 높이, 데크 두께
    HL, HW, KT = 0.40, 0.104, 0.27; KICK = math.radians(17); AXH = 0.105
    LONG = opt("--보드", "") == "롱보드"
    if LONG:   # 롱보드 (사용자 2026-12-01 '부드럽게 S자를 그리면서 보드를 타는것. 롱보드도 좋을듯'): 길이 약 1m, 끝이 갸름한 핀테일, 거의 평평(끝만 살짝), 넓은 트럭·크고 무른 바퀴
        WR_, WW_ = 0.035, 0.050; TX = 0.33; AXZ = WR_; DB = AXZ + 0.048; DT = 0.013; HL, HW, KT = 0.49, 0.118, 0.40; KICK = math.radians(6); AXH = 0.125
    me_ = bpy.data.meshes.new("데크"); bm = bmesh.new(); NXs, NYs = 64, 9; grid = []
    for i in range(NXs):
        x = -HL + 2 * HL * i / (NXs - 1); ax = abs(x)
        if LONG: w = HW * max(0.0, 1 - (ax / HL) ** 2.2) ** 0.55 + 0.012          # 핀테일: 가운데 넓고 양끝으로 갸름하게
        else: w = HW if ax < HL - HW else HW * math.sqrt(max(0.0, 1 - ((ax - (HL - HW)) / HW) ** 2)) + 0.002
        row = []
        for jj in range(NYs):
            y = -w + 2 * w * jj / (NYs - 1); z = DB + DT + 0.005 * (y / HW) ** 2 + (math.tan(KICK) * (ax - KT) if ax > KT else 0.0)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for i in range(NXs - 1):
        for jj in range(NYs - 1): bm.faces.new((grid[i][jj], grid[i + 1][jj], grid[i + 1][jj + 1], grid[i][jj + 1]))
    bm.to_mesh(me_); bm.free(); dk = bpy.data.objects.new("데크", me_); sc.collection.objects.link(dk)
    for p_ in me_.polygons: p_.use_smooth = True
    dk.data.materials.append(M_GRIP); dk.data.materials.append(M_DECK); SBP.append(dk); dk.parent = SB
    so_ = dk.modifiers.new("두께", "SOLIDIFY"); so_.thickness = DT; so_.offset = -1; so_.material_offset = 1; so_.material_offset_rim = 1
    bv_ = dk.modifiers.new("b", "BEVEL"); bv_.width = 0.003; bv_.segments = 2
    def scyl(nm, r, p0, p1, m, verts=24):
        d = V(p1) - V(p0); bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=(V(p0) + V(p1)) / 2, vertices=verts); o = bpy.context.object; o.name = nm
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); bpy.ops.object.shade_smooth(); b2 = o.modifiers.new("b", "BEVEL"); b2.width = min(0.004, r * 0.3); b2.segments = 3; return sl(o, m)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(sx * TX, 0, DB - 0.006)); o = bpy.context.object; o.scale = (0.085, 0.064, 0.012); sl(o, M_TRK)          # 받침판
        bpy.ops.mesh.primitive_cube_add(size=1, location=(sx * TX - sx * 0.012, 0, (AXZ + DB) / 2)); o = bpy.context.object; o.scale = (0.045, 0.05, DB - AXZ - 0.004); o.rotation_euler = (0, sx * 0.35, 0); sl(o, M_TRK)   # 트럭 몸
        scyl("축", 0.006, (sx * TX, -AXH, AXZ), (sx * TX, AXH, AXZ), M_TRK, 12)
        scyl("행어", 0.013, (sx * TX, -AXH + 0.035, AXZ + 0.004), (sx * TX, AXH - 0.035, AXZ + 0.004), M_TRK, 16)
        for sy in (-1, 1): scyl("바퀴", WR_, (sx * TX, sy * (AXH - WW_), AXZ), (sx * TX, sy * AXH, AXZ), M_WHL, 32)
    # 놓기: 인물 발밑, 길이 방향 = X
    hipL, hipR = W("UpperLeg.L"), W("UpperLeg.R"); BX = (hipL.x + hipR.x) / 2 + float(opt("--보드x", "0.0")); BY = (hipL.y + hipR.y) / 2 + float(opt("--보드y", "0.02"))
    GZ0 = float(_st["ground_z"](BX, BY)) if "ground_z" in globals().get("_st", {}) else 0.0   # 길 높이 (무대에 있으면)
    SB.location = (BX, BY, GZ0); bpy.context.view_layer.update()
    DECKZ = DB + DT                                                         # 데크 윗면 (가운데)
    # 몸을 데크 높이만큼 올리고, 무릎 굽힌 만큼(--무릎굽힘) 내림
    ANK0 = (W("Foot.L").z + W("Foot.R").z) / 2                             # 서 있을 때 발목 높이(바닥 0 기준)
    FOOT0 = {sd: ((MW @ PB[f"Foot.{sd}"].matrix).to_3x3(), (MW @ PB[f"Foot.{sd}"].tail) - W(f"Foot.{sd}")) for sd in "LR"}
    SHIN0 = {sd: (MW @ PB[f"LowerLeg.{sd}"].matrix).to_3x3() for sd in "LR"}                     # 서 있을 때 정강이 방향 (기마 자세: 정강이·발은 그대로 세움)   # 서 있을 때 발 방향 (발가락 뼈 없는 인물용)
    RISE = DECKZ - float(opt("--무릎굽힘", "0.18"))        # 무릎을 굽혀 낮게 (0.075 면 꼿꼿이 서 보였음)
    LEGS_REST = "--다리그대로" in a                           # 다리는 서 있는 모양 그대로, 몸 전체를 데크 위로만 올림 (여자아나운서4: 다리를 굽히면 자동 리깅 정강이가 꺾여 보였음, 사용자 2026-12-02 '4번 롱보드에 서있는 샷')
    if LEGS_REST: RISE = DECKZ + 0.004
    for r_ in roots: r_.location.z += RISE + GZ0
    bpy.context.view_layer.update(); bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="POSE")
    print(f"  스케이트보드: 데크 높이 {DECKZ:.3f}m, 몸 {RISE * 100:+.1f}cm, 발목 높이 {ANK0:.3f}")
    def leg_sk(sd, ank, pole, toe_dir):
        S = W(f"UpperLeg.{sd}"); l1 = (W(f"LowerLeg.{sd}") - S).length; l2 = (W(f"Foot.{sd}") - W(f"LowerLeg.{sd}")).length
        d = min((ank - S).length, (l1 + l2) * 0.999); u = (ank - S).normalized(); a_ = (l1 * l1 - l2 * l2 + d * d) / (2 * d); h_ = math.sqrt(max(l1 * l1 - a_ * a_, 0))
        p = pole - S; p = (p - u * p.dot(u)).normalized(); E = S + u * a_ + p * h_
        aim(f"UpperLeg.{sd}", f"LowerLeg.{sd}", E - S); aim(f"LowerLeg.{sd}", f"Foot.{sd}", ank - W(f"LowerLeg.{sd}"))
        if f"Toes.{sd}" not in PB:
            # 발가락 뼈가 없는 인물(여자아나운서4, 굽 있는 구두): 서 있을 때의 발 기울기(굽 포함) 그대로, 발끝만 toe_dir 로 돌림
            #   (발을 눕히면 굽·밑창이 데크에서 15cm 떠 다리가 사라진 듯 보였음, 사용자 2026-12-01 '다리부분이 사라진듯')
            R0_, td0_ = FOOT0[sd]; q_ = V((td0_.x, td0_.y, 0)).normalized().rotation_difference(V((toe_dir.x, toe_dir.y, 0)).normalized())
            M_ = (q_.to_matrix() @ R0_).to_4x4(); M_.translation = W(f"Foot.{sd}"); PB[f"Foot.{sd}"].matrix = MWi @ M_; bpy.context.view_layer.update()
            return (W(f"Foot.{sd}") - ank).length
        # 발: 발가락 쪽이 toe_dir, 발바닥은 데크에 평평하게 (발등→발가락 방향을 데크 면에 눕힘)
        ft = (W(f"Toes.{sd}") - W(f"Foot.{sd}")); tgt = V((toe_dir.x, toe_dir.y, 0)).normalized() * ft.length; tgt.z = -(W(f"Foot.{sd}").z - (DECKZ + 0.025))   # 발가락 뿌리 = 데크 위 2.5cm
        aim(f"Foot.{sd}", f"Toes.{sd}", tgt)
        return (W(f"Foot.{sd}") - ank).length
    STANCE = float(opt("--발간격", "0.52" if LONG else "0.40"))
    def hands(t=None):
        sway(t)
        # 상체: 가는 쪽(+X)으로 조금 돌리고 살짝 숙임, 고개는 가는 쪽
        rot_world("Spine", mathutils.Quaternion(V((0, 0, 1)), math.radians(float(opt("--상체돌림", "18")))))
        rot_world("Spine", mathutils.Quaternion(V((1, 0, 0)), math.radians(float(opt("--숙임", "16")) * 0.6)))
        rot_world("Chest", mathutils.Quaternion(V((1, 0, 0)), math.radians(float(opt("--숙임", "16")) * 0.6)))
        rot_world("Neck", mathutils.Quaternion(V((0, 0, 1)), math.radians(float(opt("--고개돌림", "45")) * 0.4)))
        rot_world("Head", mathutils.Quaternion(V((0, 0, 1)), math.radians(float(opt("--고개돌림", "45")) * 0.6)))
        rot_world("Head", mathutils.Quaternion(V((1, 0, 0)), math.radians(-4)))
        # 다리: 왼발 = 앞 트럭 위 비스듬히(발끝이 앞·가는 쪽 45°), 오른발 = 뒤 트럭 위 가로(발끝이 앞)
        AH = ANK0 + 0.004
        aL = V((BX + STANCE * 0.48, BY + 0.045, DECKZ + AH)); aR = V((BX - STANCE * 0.52, BY + 0.05, DECKZ + AH))
        if LEGS_REST:
            eL = eR = 0.0
            # 다리 벌리고 무릎 굽혀 안정된 자세 (사용자 2026-12-02): IK 대신 관절을 정해진 각도로만 돌림 — 엉덩관절(벌림 --다리벌림각°, 앞으로 α), 무릎(뒤로 2α), 발은 서 있던 방향 그대로
            #   (여자아나운서4 자동 리깅은 IK 로 정강이를 비틀면 꺾여 보였음) → 발이 올라간 만큼 몸 전체를 내려 발바닥이 데크에
            KA = math.radians(float(opt("--무릎굽힘각", "0"))); SP = math.radians(float(opt("--다리벌림각", "0")))
            if KA > 0 or SP > 0:
                for sd, sg in (("L", -1), ("R", 1)):
                    rot_world(f"UpperLeg.{sd}", mathutils.Quaternion(V((0, 1, 0)), sg * SP))
                    rot_world(f"UpperLeg.{sd}", mathutils.Quaternion(V((1, 0, 0)), -KA))
                    if "--기마" in a:
                        # 기마 자세 (사용자 2026-12-02 '다리를 좀 벌리고 무릎을 살짝 굽혀서 기마자세로'): 허벅지만 밖·앞으로, 정강이는 서 있을 때처럼 곧게 세움
                        #   → 발목이 전혀 꺾이지 않아 구두·발목이 구겨지지 않음 (무릎에서만 굽음), 발도 서 있던 방향 그대로
                        M_ = SHIN0[sd].to_4x4(); M_.translation = W(f"LowerLeg.{sd}"); PB[f"LowerLeg.{sd}"].matrix = MWi @ M_; bpy.context.view_layer.update()
                        continue
                    rot_world(f"LowerLeg.{sd}", mathutils.Quaternion(V((1, 0, 0)), 2 * KA))
                    # 발: 서 있던 방향과 정강이를 따라 기운 방향의 사이 (--발따라 0.5) — 발을 데크에 딱 붙이면 굽 있는 구두 발목이 구겨졌음(사용자 2026-12-02 '다리쪽이 엉클어짐')
                    R0_, _ = FOOT0[sd]; Rc_ = (MW @ PB[f"Foot.{sd}"].matrix).to_3x3(); sc_ = R0_.to_scale()
                    q_ = R0_.normalized().to_quaternion().slerp(Rc_.normalized().to_quaternion(), float(opt("--발따라", "0.5")))
                    M_ = (q_.to_matrix() @ mathutils.Matrix.Diagonal(sc_)).to_4x4(); M_.translation = W(f"Foot.{sd}"); PB[f"Foot.{sd}"].matrix = MWi @ M_; bpy.context.view_layer.update()
                # 구두 가장 낮은 곳을 데크 윗면에 (뼈 높이로 맞추면 굽이 데크에 묻혔음)
                _dg = bpy.context.evaluated_depsgraph_get(); zlow_ = 9.0; fz_ = min(W("Foot.L").z, W("Foot.R").z)
                for o_ in objs:
                    if o_.type != "MESH" or o_.hide_render: continue
                    e_ = o_.evaluated_get(_dg); m_ = e_.to_mesh(); co_ = np.empty(len(m_.vertices) * 3, np.float32); m_.vertices.foreach_get("co", co_); e_.to_mesh_clear()
                    co_ = co_.reshape(-1, 3) @ np.array(o_.matrix_world.to_3x3()).T + np.array(o_.matrix_world.translation)
                    near_ = co_[co_[:, 2] < fz_ + 0.05]
                    if len(near_): zlow_ = min(zlow_, float(near_[:, 2].min()))
                dz_ = (GZ0 + DECKZ + 0.002) - zlow_
                for r_ in roots: r_.location.z += dz_
                bpy.context.view_layer.update()
                if not VIDEO: print(f"  다리: 벌림 {math.degrees(SP):.0f}°, 무릎 {math.degrees(KA):.0f}°, 몸 {dz_ * 100:+.1f}cm")
        else:
            eL = leg_sk("L", aL, aL + V((0.18, -0.6, 0.45)), V((0.6, -0.8, 0)))
            eR = leg_sk("R", aR, aR + V((-0.15, -0.6, 0.45)), V((-0.08, -1.0, 0)))
        # 팔: 균형 잡듯 몸 옆으로 벌림 — 앞(왼)팔은 가는 쪽 앞으로, 뒤(오른)팔은 뒤쪽 아래로
        sL, sR = W("UpperArm.L"), W("UpperArm.R")
        #   팔꿈치는 살짝 굽혀 힘을 뺌, 손은 아래로 늘어뜨림 (처음엔 인형처럼 뻣뻣하게 벌어졌음)
        if "--손바닥아래" in a:                                      # 두 팔을 옆으로 벌려 균형, 손바닥은 펴서 아래로(손등이 위) (사용자 2026-12-02)
            arm_to("L", sL + V((0.42, -0.10, -0.30)), sL + V((0.10, 0.35, -0.15))); hand_to("L", V((1.0, -0.2, -0.15)), V((0, 0, -1))); curl("L", 0.04, thumb=0.0)
            arm_to("R", sR + V((-0.42, -0.10, -0.30)), sR + V((-0.10, 0.35, -0.15))); hand_to("R", V((-1.0, -0.2, -0.15)), V((0, 0, -1))); curl("R", 0.04, thumb=0.0)
        else:
            arm_to("L", sL + V((0.20, -0.17, -0.37)), sL + V((0.05, 0.35, -0.10))); hand_to("L", V((0.25, -0.3, -0.9)), V((0.3, 0.5, -0.5))); curl("L", 0.25, thumb=0.15)
            arm_to("R", sR + V((-0.21, 0.05, -0.39)), sR + V((-0.05, 0.35, -0.10))); hand_to("R", V((-0.25, 0.05, -0.95)), V((-0.3, 0.5, -0.5))); curl("R", 0.25, thumb=0.15)
        if not VIDEO: print(f"  발목 오차 L {eL * 100:.1f}cm R {eR * 100:.1f}cm")
MIC = opt("--악기", "기타") == "마이크"
if MIC:
    # ── 방송용 마이크 (사용자 2026-11-30 '방송용 마이크 앞에서 노래 부르는 모델4 샷') ──
    #   블렌더로 직접 만든 스튜디오 콘덴서 마이크(오리지널): 은빛 몸통 + 금빛 그물 머리, 충격 흡수 고리(줄 매단 링 둘), 둥근 팝 필터(얇은 망) + 거위목, 무거운 원판 받침 스탠드·붐대
    #   입 앞 --마이크거리(0.10m). 기타는 그대로 메고 치며(사용자 '기타도 들고 있어야 됨'), 스탠드는 기타 목과 반대쪽(인물 오른쪽 앞)에서 붐대로 뻗음. 입은 벌리고(--입벌림) 눈은 지그시(--눈감음)
    K = bpy.data.objects.new("마이크", None); sc.collection.objects.link(K)
    M_MB = mat("마이크몸통", (0.75, 0.75, 0.77), 0.22, 1.0); M_MG = mat("마이크그물", (0.62, 0.5, 0.28), 0.35, 1.0); M_ST = mat("스탠드", (0.03, 0.03, 0.035), 0.35, 0.6)
    M_PF = mat("팝필터", (0.01, 0.01, 0.01), 0.6)
    def kl(o, m):
        o.data.materials.clear(); o.data.materials.append(m); o.parent = K; return o
    def ktube(nm, p0, p1, r, m, verts=20):
        d = V(p1) - V(p0); bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=(V(p0) + V(p1)) / 2, vertices=verts); o = bpy.context.object; o.name = nm
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); bpy.ops.object.shade_smooth(); return kl(o, m)
    MZ = HEIGHT - float(opt("--입높이", "0.168")); MY = (body_front(0.0, MZ) or -0.1)                # 입 자리(앞면)
    MD_ = float(opt("--마이크거리", "0.10")); MC = V((0.0, MY - MD_ - 0.03, MZ - float(opt("--마이크낮춤", "0.085"))))   # 마이크 가운데 — 입보다 조금 낮게(얼굴을 가렸음)
    KM = bpy.data.objects.new("마이크머리", None); sc.collection.objects.link(KM); KM.parent = K; KM.location = MC
    _kl0 = kl
    def kl(o, m, _p=None):
        o = _kl0(o, m); return o
    ktube("마이크몸통", MC + V((0, 0, -0.11)), MC + V((0, 0, 0.02)), 0.027, M_MB, 32)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.029, location=MC + V((0, 0, 0.035)), segments=32, ring_count=16); g_ = bpy.context.object; g_.scale = (1, 1, 1.5); bpy.ops.object.shade_smooth(); kl(g_, M_MG)
    wf = g_.modifiers.new("w", "WIREFRAME"); wf.thickness = 0.0012; wf.use_replace = False                                             # 그물 무늬
    bpy.ops.mesh.primitive_cylinder_add(radius=0.026, depth=0.075, location=MC + V((0, 0, 0.035)), vertices=24); kl(bpy.context.object, M_PF)   # 그물 속 어두운 캡슐
    for dz in (-0.07, 0.0):                                                                                                          # 충격 흡수 고리
        bpy.ops.mesh.primitive_torus_add(major_radius=0.05, minor_radius=0.004, location=MC + V((0, 0, dz)), major_segments=48); bpy.ops.object.shade_smooth(); kl(bpy.context.object, M_ST)
    PX = float(opt("--스탠드옆", "0.66")); PY = MC.y + 0.02; PZ = MC.z + 0.02                                                       # 스탠드 기둥: 인물 왼쪽 옆, 기타 머리 바깥 (앞에 두면 기타·몸을 가로질렀음) — 붐대가 수평으로 마이크까지
    bpy.ops.mesh.primitive_cylinder_add(radius=0.15, depth=0.025, location=(PX, PY, 0.0125), vertices=48); bpy.ops.object.shade_smooth(); kl(bpy.context.object, M_ST)
    ktube("기둥", (PX, PY, 0.02), (PX, PY, PZ), 0.012, M_ST); ktube("붐대", (PX, PY, PZ - 0.02), MC + V((0.05, 0, -0.09)), 0.009, M_ST)
    ktube("고리팔", MC + V((0.05, 0, -0.09)), MC + V((0.05, 0, -0.07)), 0.006, M_ST)
    if "--팝필터" in a:                                                                                                           # 팝 필터는 넣을 때만 (얼굴을 검은 원으로 가렸음)
        PF = V((0.0, (MC.y + MY) / 2 + 0.005, MZ + 0.005))                                                                                 # 팝 필터 (마이크와 입 사이)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.075, minor_radius=0.004, location=PF, rotation=(math.pi / 2, 0, 0), major_segments=48); bpy.ops.object.shade_smooth(); kl(bpy.context.object, M_ST)
        bpy.ops.mesh.primitive_circle_add(radius=0.074, location=PF, rotation=(math.pi / 2, 0, 0), vertices=48, fill_type="NGON"); pf_ = bpy.context.object; kl(pf_, M_PF)
        nt_p = M_PF.node_tree; bs_p = nt_p.nodes["Principled BSDF"]; tr_p = nt_p.nodes.new("ShaderNodeBsdfTransparent"); mx_p = nt_p.nodes.new("ShaderNodeMixShader"); mx_p.inputs["Fac"].default_value = 0.55
        nt_p.links.new(tr_p.outputs[0], mx_p.inputs[1]); nt_p.links.new(bs_p.outputs[0], mx_p.inputs[2]); nt_p.links.new(mx_p.outputs[0], nt_p.nodes["Material Output"].inputs["Surface"])
        ktube("거위목", PF + V((-0.07, -0.01, -0.03)), (PX * 0.5, (PY + MC.y) / 2, PZ - 0.03), 0.004, M_ST, 8)
    bpy.context.view_layer.update(); print(f"  마이크: 입 높이 {MZ:.2f}, 마이크 앞 {MD_ * 100:.0f}cm")
    rot_world("Head", mathutils.Quaternion(V((1, 0, 0)), math.radians(-6)))                                                           # 고개를 살짝 들고 노래
    _guitar_hands = hands
    def hands(t=None):                                                                                                                 # 기타 치는 손 그대로 + 노래하는 얼굴
        _guitar_hands(t)
        if t is not None and globals().get("LIP") is not None: return                                                                                  # 립싱크 영상이면 입은 face() 가 노래에 맞춤
        for o_ in objs:
            if o_.type == "MESH" and o_.data.shape_keys:
                kb_ = o_.data.shape_keys.key_blocks
                for nm_, v_ in (("MouthOpen", float(opt("--입벌림", "0.5"))), ("AA_VI_13_O", 0.25), ("Blink", float(opt("--눈감음", "0.35")))):
                    if nm_ in kb_: kb_[nm_].value = v_
hands(None)
if SKATE and LEGS_REST:                                               # 보드 가운데에 인물 (사용자 2026-12-02 '보드중앙에 캐릭터배치'): 두 발(발목~발끝) 가운데로 보드를 옮김
    bpy.context.view_layer.update()
    fc_ = sum((W(f"Foot.{sd}") + MW @ PB[f"Foot.{sd}"].tail for sd in "LR"), V((0, 0, 0))) / 4
    SB.location.x, SB.location.y = fc_.x, fc_.y; BX, BY = fc_.x, fc_.y; bpy.context.view_layer.update()
    print(f"  보드 가운데: ({BX:.3f}, {BY:.3f})")
if "--디버그발" in a:
    bpy.context.view_layer.update(); _dg = bpy.context.evaluated_depsgraph_get()
    for o_ in objs:
        if o_.type != "MESH": continue
        e_ = o_.evaluated_get(_dg); m_ = e_.to_mesh(); zz_ = [ (o_.matrix_world @ v_.co).z for v_ in m_.vertices ]; e_.to_mesh_clear()
        print("  [발] 메시", o_.name, len(zz_), "최저", round(min(zz_), 3), "최고", round(max(zz_), 3), "부모", o_.parent.name if o_.parent else None, o_.parent_type, [md.type for md in o_.modifiers])
    for n_ in ("UpperLeg.L", "LowerLeg.L", "Foot.L", "Toes.L", "Head"): print("  [발] 뼈", n_, tuple(round(c, 3) for c in W(n_)))
    print("  [발] arm", arm.name, tuple(arm.scale), arm.parent)
SCARF = None
if "--머플러" in a:                                                    # 목 머플러 + 바람에 날리는 끝자락 (사용자 2026-12-01, 실사3D/머플러.py)
    _mf = {"__file__": os.path.join(os.path.dirname(os.path.abspath(__file__)), "머플러.py")}; exec(open(_mf["__file__"], encoding="utf-8").read(), _mf)
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="OBJECT")
    _body = max((o for o in objs if o.type == "MESH" and "Scalp" not in o.name), key=lambda o: len(o.data.vertices))
    SCARF = _mf["make"](sc, arm, _body, tuple(float(x) / 255 for x in opt("--머플러색", "92,16,22").split(",")), length=float(opt("--머플러길이", "0.75")))
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="POSE")
def scarf_wind(t, wind, key=None):
    if SCARF is not None: _mf["update"](SCARF, t, wind, key)
CARVE = None
LBV = SKATE and "--롱보드영상" in a
if SKATE and (float(opt("--카빙", "0")) != 0 or LBV):
    # 카빙 (S자로 부드럽게 도는 순간): 사람·데크를 데크 밑 높이에서 보드 길이 방향(X) 둘레로 --카빙° 기울임 — + = 뒤꿈치 쪽(+Y, 바다 쪽), - = 발끝 쪽(카메라·산 쪽)
    #   트럭·바퀴는 기울지 않고 땅에 붙어 있음(진짜 롱보드처럼 — 다 같이 기울이면 바퀴 한 줄이 떴음), 전체는 가는 쪽으로 --카빙방향° 틀어짐. 머리카락은 머리 뼈에 붙어 따라감
    CARVE = bpy.data.objects.new("카빙", None); sc.collection.objects.link(CARVE); CARVE.location = (BX, BY, 0.0)
    TILT = bpy.data.objects.new("카빙기울임", None); sc.collection.objects.link(TILT); TILT.parent = CARVE; TILT.location = (0.0, 0.0, DB)
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="OBJECT"); bpy.context.view_layer.update()
    for o_ in roots + [SB] + SBP:
        mw_ = o_.matrix_world.copy(); o_.parent = TILT if (o_ in roots or o_ is dk) else CARVE; o_.matrix_world = mw_
    bpy.context.view_layer.update()
    TILT.rotation_euler = (-math.radians(float(opt("--카빙", "0"))), 0.0, 0.0); CARVE.rotation_euler = (0.0, 0.0, math.radians(float(opt("--카빙방향", "0"))))
    bpy.context.view_layer.update(); print(f"  카빙: {opt('--카빙', '0')}° 기울임, {opt('--카빙방향', '0')}° 틀어짐")
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="POSE")
if ACC: shoulder_straps()
_e = G.matrix_world.inverted() @ W("ForeArm.R"); print(f"  오른 팔꿈치 (기타 기준) 길이 {_e.x:.3f} 위아래 {_e.y:+.3f} 앞뒤 {_e.z - ZT:+.3f} — 위쪽 가장자리는 위아래 +0.15~0.20, 앞판 0")
if opt("--끈", "있음") == "있음" and not ACC and not BIKE and not SKATE:                                  # 가죽 끈 — 어깨에 걸쳐 등으로 (사용자 2026-11-29 '없애고' → '어깨에 걸치도록 다시')
    # 가죽 끈: 뒤꿈치 → 왼쪽 가슴 앞 → 왼쪽 어깨 위 → 등
    ua = W("UpperArm.L"); nk_ = W("Neck")
    OFF = 0.012                                                          # 끈은 몸 겉에서 1.2cm (사용자 2026-11-29 확인: 등 뒤 끈이 허공에 떠 있었음)
    uax = ua.x - 0.05; tz = min(body_top(uax, ua.y) or (ua.z + 0.08), ua.z + 0.085)       # 머리카락 높이를 어깨로 잘못 재지 않게
    pts = [GW(0.19, 0.125, ZT - 0.0225) if ELEC else GW(0.262, 0.0, -0.03),                                                        # 목 쪽 끈 단추
           V((0.14, body_front(0.14, 1.18) - OFF, 1.18)), V((0.15, body_front(0.15, 1.30) - OFF, 1.30)),   # 왼쪽 가슴 앞
           V((uax, ua.y - 0.02, tz + OFF)),                                              # 왼쪽 어깨 위
           V((0.11, body_front(0.11, 1.30, True) + OFF, 1.30)), V((0.0, body_front(0.0, 1.14, True) + OFF, 1.14)),   # 등을 대각선으로
           V((-0.12, body_front(-0.12, 0.99, True) + OFF, 0.99)),
           V((body_side(0.95, -1) - OFF, body_front(-0.10, 0.95, True) * 0.3, 0.95)),   # 오른쪽 허리를 돌아
           GW(-0.255, 0.0, ZT - 0.0225) if ELEC else GW(-0.262, 0.0, 0.0)]                                                         # 몸통 꼬리 끈 단추
    import bmesh
    def catmull(ps, n=14):
        out = []
        for i in range(len(ps) - 1):
            p0, p1, p2, p3 = ps[max(i - 1, 0)], ps[i], ps[i + 1], ps[min(i + 2, len(ps) - 1)]
            for k in range(n):
                t = k / n; out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
        out.append(ps[-1]); return out
    cp = catmull(pts)
    # 끈이 어깨·가슴을 파고들지 않게 (사용자 2026-11-30 '기타 끈이 어깨를 파고들지 않게'): 끈 자리는 기본 자세의 몸으로 잡았는데 기타를 잡으며 어깨가 올라가 몸속으로 들어갔음
    #   → 지금 자세의 몸 겉면 점으로 KD 트리를 만들어, 끈 점이 겉면에서 --끈띄움(1.8cm)보다 가까우면 그만큼 바깥으로 밀어냄 (몇 번 되풀이·이웃끼리 고르게)
    from mathutils.kdtree import KDTree
    dg2 = bpy.context.evaluated_depsgraph_get(); PP = []
    for o_ in objs:
        if o_.type != "MESH": continue
        me2 = o_.evaluated_get(dg2).to_mesh(); mw2 = o_.matrix_world; PP += [mw2 @ v.co for v in me2.vertices if (mw2 @ v.co).z > 0.85]; o_.evaluated_get(dg2).to_mesh_clear()
    kd = KDTree(len(PP))
    for k_, p_ in enumerate(PP): kd.insert(p_, k_)
    kd.balance(); GAP = float(opt("--끈띄움", "0.018"))
    for _ in range(6):
        for k_ in range(2, len(cp) - 2):
            co_, ix_, dd_ = kd.find(cp[k_])
            if dd_ < GAP: cp[k_] = co_ + (cp[k_] - co_).normalized() * GAP if dd_ > 1e-6 else cp[k_]
        cp = [cp[0], cp[1]] + [(cp[k_ - 1] + 2 * cp[k_] + cp[k_ + 1]) / 4 for k_ in range(2, len(cp) - 2)] + cp[-2:]
    bm = bmesh.new(); prev = None; ax_c = V((0.0, ua.y, 0))
    for i, p in enumerate(cp):
        tg = (cp[min(i + 1, len(cp) - 1)] - cp[max(i - 1, 0)]).normalized()
        nrm = p - V((ax_c.x, ax_c.y, min(p.z, ua.z - 0.02))); nrm = (nrm - tg * nrm.dot(tg)).normalized(); side = tg.cross(nrm).normalized()
        ring = [bm.verts.new(p + side * sw * 0.026 + nrm * nw * 0.002) for sw, nw in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if prev:
            for k in range(4): bm.faces.new((prev[k], prev[(k + 1) % 4], ring[(k + 1) % 4], ring[k]))
        prev = ring
    me = bpy.data.meshes.new("끈"); bm.to_mesh(me); bm.free(); so = bpy.data.objects.new("가죽끈", me); sc.collection.objects.link(so); so.data.materials.append(M_STRAP)
    if VIDEO and "--저장" not in a:                                       # 영상: 끈이 가운데(어깨·가슴·등)는 가슴 뼈를, 두 끝(끈 단추)은 기타를 따라가게
        # (사용자 2026-12-06 '끈이 어깨 위에서 틱틱 순간이동': 예전엔 가슴 뼈에 붙여 놓고 body_move 가 매 장 위치를 덮어써
        #  앞 장과 이번 장 가슴 차이만큼만 움직여 튀었음 → 매 장 처음 모양에서 새로 계산 (strap_follow)
        bpy.context.view_layer.update(); cb_ = "Chest" if "Chest" in arm.data.bones else "Spine"
        v0_ = np.array([so.matrix_world @ v.co for v in me.vertices], dtype=np.float64); nk_ = len(cp); seg_ = 14
        sm_ = lambda u: min(u, 1.0) ** 2 * (3 - 2 * min(u, 1.0)); w_ = np.array([min(sm_(k_ / seg_), sm_((nk_ - 1 - k_) / seg_)) for k_ in range(nk_) for _r in range(4)])
        STRAP.update(obj=so, v0=np.c_[v0_, np.ones(len(v0_))], w=w_[:, None], bone=cb_, C0=(MW @ PB[cb_].matrix).copy(), G0=G.matrix_world.copy())
bpy.ops.object.mode_set(mode="OBJECT")
if "--저장" in a:
    # 기타를 멘 인물을 GLB 로 저장 (사용자 2026-11-29 '여자아나운서4기타 로 저장해둬'): 옷(--의상)·지금 자세·기타·끈, 뼈대 그대로
    #   기타·끈은 허리(Spine) 뼈에 붙여 몸을 따라 움직이게. 무대·조명·그림 벽은 넣지 않음
    bpy.context.view_layer.update(); sp_ = arm.pose.bones["Spine"]
    def to_bone(o):
        mw_ = o.matrix_world.copy(); o.parent = arm; o.parent_type = "BONE"; o.parent_bone = "Spine"; bpy.context.view_layer.update()
        o.matrix_world = mw_
    keep = [G] + parts + [o for o in sc.objects if o.name in ("가죽끈", "헤드축")]
    for o in [G] + [o for o in sc.objects if o.name == "가죽끈"]: to_bone(o)
    for o in sc.objects: o.select_set(False)
    for o in objs + keep: o.select_set(True)
    for img in bpy.data.images:
        if img.is_dirty: img.pack()                                       # 바꾼 옷 그림이 파일에 들어가게
    for o in parts:                                                       # 계산으로 만든 나뭇결은 GLB 에 안 담김(앞판이 하얗게 나왔음) → 나무 색 한 가지로
        for ms in o.material_slots:
            m_ = ms.material
            if not m_ or not m_.use_nodes: continue
            b_ = m_.node_tree.nodes.get("Principled BSDF"); cr_ = next((n for n in m_.node_tree.nodes if n.type == "VALTORGB"), None)
            if b_ is not None and cr_ is not None and b_.inputs["Base Color"].is_linked:
                c0, c1 = cr_.color_ramp.elements[0].color, cr_.color_ramp.elements[1].color
                for l_ in list(b_.inputs["Base Color"].links): m_.node_tree.links.remove(l_)
                b_.inputs["Base Color"].default_value = tuple((c0[i] + c1[i]) / 2 for i in range(3)) + (1,)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(opt("--저장", "")), use_selection=True, export_format="GLB", export_rest_position_armature=False, export_apply=False, export_image_format=opt("--그림형식", "JPEG"), export_jpeg_quality=90, export_morph_normal=False, export_morph_tangent=False)   # PNG 면 191MB (깃허브 100MB 제한)
    print("저장", opt("--저장", ""))
if os.environ.get("DBG_HIDE"):
    for o in sc.objects:
        if o.type == "MESH" and (o.parent is not None and o.parent.type == "ARMATURE" or any(o.name.startswith(k) for k in os.environ["DBG_HIDE"].split(","))): o.hide_render = True
if opt("--장면저장", ""):   # 인물+악기 장면을 .blend 로 (트로트무대.py 가 여러 연주자를 한 무대에 모을 때, 사용자 2026-12-14)
    for img in bpy.data.images:
        if img.is_dirty: img.pack()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--장면저장", ""))); print("장면 저장", opt("--장면저장", ""))
# ── 찍기 ──
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
os.makedirs(folder, exist_ok=True)
# ── 입·눈 (노래 립싱크, 사용자 2026-11-29): 애니3D/입모양_프레임.py 결과(--입)로 15가지 입 모양 + 눈 깜빡임 — 야외_오르빗.py 의 face() 와 같은 방식
LIP = _json.load(open(opt("--입", ""), encoding="utf-8")) if "--입" in a else None
LIP_T0 = float(opt("--입시작", "0"))                              # 입 모양 첫 장 = 영상 몇 초
keyed = [o for o in objs if o.type == "MESH" and o.data.shape_keys]
for o in keyed: o.data.shape_keys.animation_data_clear()
def set_shape(name, v):
    for o in keyed:
        kb = o.data.shape_keys.key_blocks.get(name)
        if kb is not None:
            if v < kb.slider_min: kb.slider_min = -1.0
            kb.value = v
import random as _rnd
_rg = _rnd.Random(int(opt("--깜빡씨앗", "7"))); BLINKS = []; _tb = 1.3   # 사람마다 씨앗을 달리 (같으면 두 사람이 동시에 깜빡였음)
while _tb < 600: BLINKS.append(_tb); _tb += _rg.uniform(2.5, 5.5)
def blink_v(t):
    v = 0.0
    for c in BLINKS:
        d = t - c
        if -0.06 < d <= 0: v = max(v, 1 + d / 0.06)
        elif 0 < d < 0.11: v = max(v, 1 - d / 0.11)
    return v
PUCK = (0.75, 0.5, 0.9); MS = float(opt("--입세기", "0.8"))
# 눈 지그시 감기: 노래 중 길게 끄는 음(0.75박 이상)에서 감고 음이 바뀌면 천천히 뜸, 전주에 한 번(--악보 의 음표, 박 단위)
NOTES_ = _json.load(open(opt("--악보", ""), encoding="utf-8")) if "--악보" in a else []
EMO_SMILE = float(opt("--미소", "0.35"))
_BPM = round(60.0 / CODE["박초"]) if CODE and CODE.get("박초") else None
_GAM = opt("--곡느낌", "") == "감성" or (opt("--곡느낌", "") == "" and _BPM is not None and _BPM <= 100)   # 감성곡 = 느린 곡(100bpm 이하) 또는 --곡느낌 감성 (사용자 2026-12-14 '감성곡 아르페지오일때 적용')
FOCUS = float(opt("--집중", "1" if opt("--오른손", "") == "아르페지오" and _GAM else "0"))   # 집중 연주 얼굴(사용자 2026-12-14 참고 영상 둘 · '아르페지오 연주 시 적용'): 아르페지오면 기본 켬, 그 밖엔 예전(박자 끄덕임·미소). --집중 0 으로 끔
_FE = _rnd.Random(int(opt("--깜빡씨앗", "7")) + 11); FEV = []; _tf = _FE.uniform(3.0, 6.0)
while _tf < 600: FEV.append((_tf, "숙임" if len(FEV) % 2 == 0 else "들기", _FE.uniform(1.6, 2.4))); _tf += _FE.uniform(5.5, 8.5)   # 몰입 숙임과 고개 들기를 번갈아 6~8초 간격(두 참고 영상: 13~16초에 한두 번씩)
def focus_events(t):
    """집중 연주의 가끔 오는 큰 움직임 (0~1): 0.6초에 걸쳐 들어가 머물다 0.8초에 걸쳐 돌아옴"""
    dv = uv = 0.0
    for t0, kind, dur in FEV:
        if t0 - 0.6 < t < t0 + dur + 0.8:
            e = min(1.0, (t - t0 + 0.6) / 0.6, max(0.0, (t0 + dur + 0.8 - t) / 0.8)); e = e * e * (3 - 2 * e)
            if kind == "숙임": dv = max(dv, e)
            else: uv = max(uv, e)
    return dv, uv
if FOCUS > 0: print("집중 연주 얼굴 켬:", FOCUS, "큰 움직임", [(round(t0, 1), k) for t0, k, _ in FEV[:4]], flush=True)
SONGT = _json.load(open(opt("--노래시각", ""), encoding="utf-8")) if "--노래시각" in a else []   # 노래 음절 시각 [음절, 시작, 끝] (실사3D/노래음절시각.py)
SONG_LONG = float(opt("--긴음", "0.55"))
def song_feel(t):
    """노래 감정 (사용자 2026-11-30 '얼굴에 감정 표현이 조금 들어가야'): 길게 끄는 음(--긴음 초 이상)에서 시작 0.2초 뒤부터 눈을 지그시 감고(0.4초에 걸쳐), 끝나면 0.35초에 걸쳐 뜸"""
    if not SONGT or t is None: return 0.0
    v = 0.0
    for _, s_, e_ in SONGT:
        if e_ - s_ < SONG_LONG or t < s_ or t > e_ + 0.35: continue
        v = max(v, min(1.0, max(0.0, (t - s_ - 0.2) / 0.4)) if t <= e_ else max(0.0, 1 - (t - e_) / 0.35))
    return v
def feel_eyes(t):
    if SONGT: return float(opt("--노래눈감기", "0.7")) * song_feel(t)
    if not NOTES_ or not CODE: return 0.0
    bt = CODE["박초"]; b = t / bt; v = 0.0
    for s_, e_, _ in NOTES_:
        if s_ >= 16 and (e_ - s_) >= float(opt("--눈감기박", "0.75")) and s_ + 0.25 <= b < e_ + 0.2:          # 긴 음: 시작 0.25박 뒤부터 감고, 끝나고 0.2박 동안 뜸
            v = max(v, min(1.0, (b - s_ - 0.25) / 0.35) if b < e_ else max(0.0, 1 - (b - e_) / 0.2))
    if 8.0 <= b < 11.5: v = max(v, min(1.0, (b - 8.0) / 0.6) if b < 11.0 else max(0.0, 1 - (b - 11.0) / 0.5))   # 전주에서 한 번
    return 0.85 * v
def face(t):
    if LIP:
        i = int(round((t - LIP_T0) * LIP["fps"])); lf = LIP["frames"][i] if 0 <= i < len(LIP["frames"]) else [0.0] * 15
        if len(lf) >= 15:
            aa, ih, ou, ee, oh, pp, dd, nn, rr, ss, ch, kk = lf[3:15]
            set_shape("MouthWide", ih * MS); set_shape("AA_VI_11_E", ee * MS)
            ro, ru = min(1.0, oh * 1.3), min(1.0, ou * 1.3); rr_ = max(ro, ru)
            set_shape("HB_07_MouthSmile", -0.45 * rr_); set_shape("AA_VI_13_O", 0.4 * ro); set_shape("AK_32_MouthFunnel", 0.5 * ro)
            set_shape("AU_18_LipPuckerer", PUCK[0] * ru); set_shape("AU_22_LipFunneler", 0.3 * ro + PUCK[1] * ru)
            set_shape("MouthOpen", aa * MS * (1 - 0.5 * rr_)); set_shape("MouthRound", 0.0)
            set_shape("AA_VI_01_PP", pp * 0.6); set_shape("AU_24_LipPressor", pp * 0.5)
            set_shape("AA_VI_04_DD", dd * 0.6 * MS); set_shape("AA_VI_08_nn", nn * 0.6 * MS); set_shape("AA_VI_09_RR", rr * 0.6 * MS)
            set_shape("AA_VI_07_SS", ss * 0.7 * MS); set_shape("AA_VI_06_CH", ch * 0.7 * MS); set_shape("AA_VI_05_KK", kk * 0.5 * MS)
        else:
            set_shape("MouthOpen", lf[0] * MS); set_shape("MouthWide", lf[1] * MS); set_shape("MouthRound", lf[2] * MS)
    if FOCUS > 0 and LIP is None and t is not None:                     # 집중 연주 표정: 눈은 반쯤 내리깔아 손을 봄(깜빡임은 그 위에), 미소 없이 편안히 다문 입, 가끔 입술을 지그시 눌렀다 풂, 안쪽 눈썹 살짝
        dip, up_ = focus_events(t)
        lid = 0.42 + 0.06 * math.sin(2 * math.pi * t / 4.7) + 0.1 * dip
        set_shape("Blink", max(lid * FOCUS, 0.88 * up_ * FOCUS, blink_v(t), feel_eyes(t)))          # 고개를 들 땐 눈을 감고 음악을 느낌
        set_shape("HB_07_MouthSmile", 0.04); set_shape("MouthSmile", 0.0)
        press = max(0.0, math.sin(2 * math.pi * t / 7.9 + 0.5)) ** 4
        set_shape("AU_24_LipPressor", 0.22 * press * FOCUS); set_shape("AU_01_InnerBrowRaiser", (0.10 + 0.12 * press) * FOCUS)
        return
    SIM_ = float(opt("--심취", "0"))
    if SIM_ > 0:                                                         # 음악에 심취 (사용자 2026-12-03 '얼굴 표정이 음악에 심취'): 눈을 지그시 감고(몇 초 감았다 잠깐 뜸), 안쪽 눈썹을 살짝 올리고, 입술을 살짝 벌린 옅은 미소, 고개를 기타 쪽으로 기울임
        ph_ = 0.5 + 0.5 * math.sin(2 * math.pi * (t or 0.0) / float(opt("--심취주기", "11")) + 1.2)    # 1 = 깊이 빠짐 (천천히 오르내림)
        e_ = SIM_ * (min(1.0, ph_ * 1.6) if "--입장면초" not in a else 1.0)
        set_shape("Blink", max(blink_v(t), feel_eyes(t), 0.82 * min(1.0, max(0.0, (e_ - 0.25) / 0.6))))
        set_shape("AU_01_InnerBrowRaiser", 0.45 * e_); set_shape("AU_25_LipsPart", 0.22 * e_); set_shape("HB_07_MouthSmile", 0.25 + 0.15 * e_)
        rot_world("Head", mathutils.Quaternion(V((0, 1, 0)), math.radians(float(opt("--심취갸웃", "7"))) * e_))     # 기타 목 쪽(인물 왼쪽)으로 갸웃
        rot_world("Head", mathutils.Quaternion(V((1, 0, 0)), math.radians(float(opt("--심취숙임", "6"))) * e_))     # 살짝 숙임
        return
    set_shape("Blink", max(blink_v(t), feel_eyes(t)))
    if SONGT and t is not None:                                       # 긴 음에서 고개를 살짝 들고 옆으로 조금 기울임 (몸짓 sway 가 장마다 고개를 되돌려 쌓이지 않음)
        e_ = song_feel(t); rot_world("Head", mathutils.Quaternion(V((1, 0, 0)), -math.radians(float(opt("--노래고개", "7"))) * e_))
        rot_world("Head", mathutils.Quaternion(V((0, 1, 0)), math.radians(4) * e_ * (1 if int(t / 8) % 2 else -1)))
    if LIP is not None and EMO_SMILE > 0:                              # 노래 안 할 때 옅은 미소
        i_ = int(round((t - LIP_T0) * LIP["fps"])); lf_ = LIP["frames"][i_] if 0 <= i_ < len(LIP["frames"]) else [0.0]
        set_shape("HB_07_MouthSmile", EMO_SMILE * max(0.0, 1 - lf_[0] * 3))
    elif LIP is None and EMO_SMILE > 0 and t is not None:              # 연주만(입 다묾): 옅은 미소가 천천히 짙어졌다 옅어짐 (사용자 2026-11-30 '연주만 하는 캐릭터')
        set_shape("HB_07_MouthSmile", min(1.0, EMO_SMILE * (0.55 + 0.45 * math.sin(2 * math.pi * t / 9.0 + 1.0)) + float(opt("--쳐다볼미소", "0.3")) * LOOKW))   # 쳐다볼 때 더 웃음
# ── 기대는 나무 (사용자 2026-11-30 '나무에 기대어 넓은 들판을 바라보며 기타 연주'): 인물 바로 뒤에 굵은 나무줄기(직접 만듦) — 위로 갈수록 가늘고 굽이짐, 짙은 나무껍질, 밑동은 뿌리로 퍼짐
if "--나무" in a:
    _bk = bpy.data.materials.new("기댄나무껍질"); _bk.use_nodes = True; _nt = _bk.node_tree; _bs = _nt.nodes["Principled BSDF"]
    _tc = _nt.nodes.new("ShaderNodeTexCoord"); _mp = _nt.nodes.new("ShaderNodeMapping"); _mp.inputs["Scale"].default_value = (10, 10, 1.6)
    _nz = _nt.nodes.new("ShaderNodeTexNoise"); _nz.inputs["Scale"].default_value = 3.0; _nz.inputs["Detail"].default_value = 10.0
    _cr = _nt.nodes.new("ShaderNodeValToRGB"); _cr.color_ramp.elements[0].color = (0.010, 0.008, 0.006, 1); _cr.color_ramp.elements[1].color = (0.085, 0.065, 0.045, 1)
    _bp = _nt.nodes.new("ShaderNodeBump"); _bp.inputs["Strength"].default_value = 0.9
    for o_, i_ in ((_tc.outputs["Object"], _mp.inputs["Vector"]), (_mp.outputs["Vector"], _nz.inputs["Vector"]), (_nz.outputs["Fac"], _cr.inputs["Fac"]),
                   (_cr.outputs["Color"], _bs.inputs["Base Color"]), (_nz.outputs["Fac"], _bp.inputs["Height"]), (_bp.outputs["Normal"], _bs.inputs["Normal"])): _nt.links.new(o_, i_)
    _bs.inputs["Roughness"].default_value = 0.9
    TR = float(opt("--나무굵기", "0.30")); TY = float(BODY[:, 1].max()) + TR + float(opt("--나무틈", "0.02")); TH = 7.0
    bpy.ops.object.mode_set(mode="OBJECT") if bpy.context.object and bpy.context.object.mode != "OBJECT" else None
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=TR, depth=TH, location=(0.05, TY, TH / 2)); _tr = bpy.context.object; _tr.name = "기댄나무"
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.subdivide(number_cuts=12); bpy.ops.object.mode_set(mode="OBJECT")
    for v in _tr.data.vertices:
        z_ = v.co.z + TH / 2; an_ = math.atan2(v.co.y, v.co.x)
        k_ = (1 - 0.35 * z_ / TH) * (1 + 0.05 * math.sin(6 * an_ + z_ * 1.3) + 0.03 * math.sin(13 * an_)) + 0.5 * max(0, 0.35 - z_) / 0.35
        v.co.x *= k_; v.co.y *= k_; v.co.x += 0.18 * math.sin(z_ * 0.45)
    _tr.data.materials.append(_bk); bpy.ops.object.shade_smooth()
# ── 서서히 움직이는 배경 (사용자 2026-11-29): 360° 사진이 천천히 돌고(--배경돌기 초당 °), 단풍잎이 바람에 흔들리며 떨어짐(--낙엽 개수)
LEAVES = []
if "--가을" in a and int(opt("--낙엽", "140")) > 0:
    # 바람에 날리는 낙엽 (사용자 2026-12-01 '낙엽이 바람에 날려 떨어지는 것도'): 잎을 크게(6~11cm)·많이, 바람(--바람 m/s, +면 화면 오른쪽→왼쪽 아님: 인물 기준 +x)에
    #   옆으로 흘러가며 빙글빙글 떨어짐, 가끔 센 바람(돌풍)에 한꺼번에 더 멀리 — 예전(작은 잎이 거의 곧게 떨어짐)은 화면에서 점처럼 보였음
    import random as _rnd
    _r = _rnd.Random(7); lcols = [(0.42, 0.16, 0.03), (0.5, 0.3, 0.05), (0.32, 0.07, 0.03), (0.42, 0.26, 0.07), (0.28, 0.15, 0.04)]   # 어둡게: 밝은 색은 불똥처럼 빛나 보였음 (2026-12-01)
    lmats = []
    for k_, c_ in enumerate(lcols):
        m_ = bpy.data.materials.new(f"잎{k_}"); m_.use_nodes = True; b_ = m_.node_tree.nodes["Principled BSDF"]; b_.inputs["Base Color"].default_value = (*c_, 1)
        b_.inputs["Roughness"].default_value = 0.6; b_.inputs["Subsurface Weight"].default_value = 0.2; lmats.append(m_)
    import bmesh as _bm2
    me_l = bpy.data.meshes.new("잎"); bm_l = _bm2.new()
    pts = [(0.5 * math.cos(2 * math.pi * k / 16), 0.27 * math.sin(2 * math.pi * k / 16) * abs(math.sin(2 * math.pi * k / 16)) ** 0.2 * (1 - 0.25 * math.cos(2 * math.pi * k / 16)), 0) for k in range(16)]   # 끝이 뾰족한 길쭉한 잎 (별 모양은 '분홍·노란 별'처럼 보였음)
    bm_l.faces.new([bm_l.verts.new(p_) for p_ in pts]); bm_l.to_mesh(me_l); bm_l.free()
    for k_ in range(int(opt("--낙엽", "140"))):
        o_ = bpy.data.objects.new(f"낙엽{k_}", me_l.copy()); o_.data.materials.append(lmats[k_ % len(lmats)]); sc.collection.objects.link(o_)
        sz = _r.uniform(0.06, 0.11); o_.scale = (sz, sz * _r.uniform(0.8, 1.1), sz); o_.visible_shadow = False
        LEAVES.append((o_, _r.uniform(-3.0, 3.0), _r.uniform(-2.2, 3.5), _r.uniform(0, 12), _r.uniform(5, 8), _r.uniform(0.15, 0.4), _r.uniform(0.6, 1.4), _r.uniform(0, 6.28)))
def bg(t):
    if BEACON is not None: BEACON(t)
    if BGMAP is not None: BGMAP.inputs["Rotation"].default_value = (0, 0, BG0 + math.radians(float(opt("--배경돌기", "0.6")) * t))
    if BGMAP is not None and GPROJ is not None: GPROJ.inputs["Rotation"].default_value = (0, 0, BG0 + math.radians(float(opt("--배경돌기", "0.6")) * t))
    zt, zb = 3.2, (FLOOR if SIT else 0.0); WIND = float(opt("--바람", "0.7"))
    gust = lambda x: 1 + 0.6 * max(0.0, math.sin(2 * math.pi * x / 9.0)) ** 3          # 9초마다 한 번 센 바람
    for o_, x0, y0, ph, dur, amp, fr, rp in LEAVES:
        u = ((t + ph) % dur) / dur; z = zt + (zb - zt) * u * (1 - 0.15 * math.sin(math.pi * u))   # 바람에 잠깐 떠오르듯 처음엔 천천히
        drift = WIND * dur * (u - 0.5) * gust(t)                                       # 바람 따라 옆으로 흘러감 (잎마다 화면을 가로지름)
        o_.location = (x0 + drift + amp * math.sin(2 * math.pi * fr * t / 2 + rp), y0 + 0.5 * amp * math.cos(2 * math.pi * fr * t / 2 + rp), z)
        sp = 1 + 0.8 * abs(WIND)                                                        # 바람이 셀수록 더 빨리 뒤집히며 돎
        o_.rotation_euler = (1.4 * math.sin(fr * t * 2.1 * sp + rp), 1.1 * math.cos(fr * t * 1.7 * sp + rp), rp + fr * t * sp)
        o_.hide_render = z < zb + 0.01
# ── 영화식 카메라 (사용자 2026-11-29 '카메라 무빙도 영화 느낌이 나게, 오르빗만 하니 밋밋해') ──
#   음악 마디(2박 = 약 2.14초)에 맞춰 장면을 바꿈(바로 자르기), 장면 안에서는 천천히 다가가기·돌기·올라가기(부드러운 가속), 가까운 장면은 얕은 초점(배경 흐림)
def _ease(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)
CUR_OFF = [V((0, 0, 0))]                                                # 지금 몸이 옮겨 간 양 (body_move 가 채움)
def _orb(deg, r, h): a_ = math.radians(deg); return V((r * math.sin(a_), -r * math.cos(a_), h))
def film_cam(t):
    """t 초 → (카메라 자리, 보는 곳, 렌즈 mm, 조리개 f)"""
    o_ = CUR_OFF[0]                                                     # 걷기로 옮겨 간 만큼은 빼고(부르는 쪽에서 더함 — 두 번 더해져 손 샷이 빗나갔음)
    hd, hr, hl = W("Head") - o_ + V((0, -0.03, 0.06)), W("Hand.R") - o_, W("Hand.L") - o_; ch = V((0, 0, 1.15)); body = V((0, 0, 1.0))
    B = (CODE["길이초"] / 26.6) if CODE else 2.14                      # 장면 한 칸 = 곡 길이의 1/26.6 (위스키다르 57초 = 2.14초) — 박자로 정하면 빠른 곡은 장면이 일찍 끝나 뒤 절반이 물러나기만 했음(샹송 편)
    shots = [  # (끝 마디, 함수 u→(자리, 보는 곳, 렌즈, f))
        (4,  lambda u: (_orb(-8, 5.6 - 1.5 * u, 1.7 - 0.35 * u), body, 30, 5.6)),                                 # 넓은 풍경, 다가감
        (8,  lambda u: (_orb(-35 + 45 * u, 2.6, 1.3), ch, 45, 3.5)),                                               # 상반신, 왼쪽→오른쪽 돎
        (10, lambda u: (hd + (_orb(12, 1.45 - 0.25 * u, 0) - V((0, 0, 0))) + V((0, 0, 0.02)), hd, 85, 2.0)),       # 얼굴 가까이 (노래 시작)
        (12, lambda u: (hr + V((-0.30 + 0.12 * u, -0.72, 0.28)), hr + V((0.05, 0, 0)), 55, 2.2)),                   # 오른손
        (14, lambda u: (_orb(-70 + 18 * u, 2.1, 1.35), ch, 50, 2.8)),                                               # 옆모습
        (16, lambda u: (_orb(20, 2.2, 0.55 + 0.35 * u), V((0, 0, 1.3)), 35, 4.0)),                                  # 아래에서 올려다봄
        (18, lambda u: (hd + _orb(-25, 1.3 - 0.15 * u, 0.0) + V((0, 0, 0.03)), hd, 85, 2.0)),                     # 얼굴 (왼쪽에서)
        (20, lambda u: (hl + V((0.22 - 0.1 * u, -0.62, 0.22)), hl + V((-0.05, 0, 0.02)), 55, 2.2)),                 # 왼손·지판
        (22, lambda u: (V((-0.75 + 0.3 * u, 1.55, 1.62)), V((0.35, -2.5, 1.15)), 32, 5.6)),                         # 어깨 너머로 위스키다르
        (24, lambda u: (_orb(5, 2.3 - 0.45 * u, 1.3), ch, 50, 2.8)),                                                # 정면 상반신, 다가감
        (99, lambda u: (_orb(-5 + 10 * u, 2.4 + 3.0 * u, 1.3 + 1.0 * u), body, 40 - 12 * u, 5.6)),                  # 마무리: 물러나며 올라감
    ]
    TOT = float(opt("--곡길이", str(CODE["길이초"] if CODE else (len(LIP["frames"]) / LIP["fps"] if LIP else 57))))   # --곡길이: 노래 일부만 영상으로 만들 때 그 끝 초 (마지막 8초에 물러남)
    if TOT > 70:                                                        # 긴 곡(노래 4분 등, 사용자 2026-11-30): 장면 한 칸 2.4초, 중간 장면(4~24칸)을 되풀이, 마지막 8초는 물러나며 끝
        B = float(opt("--장면칸", "2.4"))
        if t >= TOT - 8: return shots[-1][1](_ease((t - (TOT - 8)) / 8))
        bar = t / B
        if bar >= 24: bar = 4 + (bar - 4) % 20
    else: bar = t / B
    prev = 0
    for k, (end, fn) in enumerate(shots):
        if bar < end or k == len(shots) - 1:
            dur = (min(end, TOT / B) - prev) if TOT <= 70 else (end - prev); u = _ease((bar - prev) / max(dur, 1e-3))
            return fn(u)
        prev = end
_film_cam_raw = film_cam
def film_cam(t):
    """최대 확대 = 상반신 (사용자 2026-12-01 '최대 확대는 상반신으로 하는 것도 기준에'): 얼굴·손 가까이 장면도 화면 세로가 --상체높이(0.95m, 머리~허리)보다
       좁아지지 않게 — 카메라 방향은 그대로 두고, 보는 곳을 가슴(상반신 가운데)으로 옮기고 그만큼 뒤로 물러남. --최대확대 없음 = 예전(얼굴·손 가까이)"""
    l_, t_, ln_, fs_ = _film_cam_raw(t)
    if opt("--최대확대", "상반신") == "없음": return l_, t_, ln_, fs_
    HMIN = float(opt("--상체높이", "0.95")); h_ = (l_ - t_).length * 20.25 / ln_
    if h_ >= HMIN: return l_, t_, ln_, fs_
    d_ = (l_ - t_).normalized(); tg_ = V((0, 0, 1.17))
    return tg_ + d_ * (HMIN * ln_ / 20.25), tg_, ln_, max(fs_, 2.8)
ROLL = [0.0]                                                            # 카메라 옆으로 기울임(라디안, 드론 샷)
def upper_cam(t):
    """상체 구도 카메라 (사용자 2026-11-30 '얼굴만 담는 것보다 상체까지만 담는 것으로'): 머리~허리가 늘 화면에 들어오게(세로 약 0.95m),
       각도·높이·거리를 바꿔 가며 천천히 돌고 다가감. 화면 세로 ≈ 거리 × 20.25 / 렌즈mm 로 거리를 정함 → (자리, 보는 곳, 렌즈, 조리개)"""
    L = CODE["길이초"] if CODE else 57.0; B = L / 26.6; tg = V((0, 0, 1.17)); FR = float(opt("--상체높이", "0.95"))
    r_ = lambda lens: FR * lens / 20.25
    ROLL[0] = 0.0
    def drone(u):                                                       # FPV 드론처럼 (사용자 2026-11-30 'FPV 드론 샷도 살짝'): 호수 쪽 높은 곳에서 휘어 내려오며 기울었다(뱅크) 바로 서며 인물 앞에 멈춤
        a0, a1 = -70.0, -6.0; an = a0 + (a1 - a0) * u; rr = 7.5 - (7.5 - r_(40) - 0.4) * u ** 0.8; hh = 3.4 - (3.4 - 1.32) * u ** 0.7
        ROLL[0] = math.radians(14) * math.sin(math.pi * u) * (1 - u)
        return (_orb(an, rr, hh), tg.lerp(V((0, 0, 0.9)), (1 - u) * 0.6), 28 + 12 * u, 5.6)
    END_WIDE = "--끝전신" in a                                          # 마지막에 전신이 보이게 물러나 발밑 그림자까지 (사용자 2026-11-30 '마지막에 그림자가 있어야 공중에 뜬 느낌이 안 들 것 같아')
    shots = [
        (4,  (lambda u: drone(u)) if "--드론" in a else (lambda u: (_orb(-6, r_(40) + 0.5 * (1 - u), 1.32), tg, 40, 4.0))),   # 정면, 천천히 다가감 (--드론: 날아 들어옴)
        (8,  lambda u: (_orb(-35 + 40 * u, r_(50), 1.30), tg, 50, 3.2)),                                 # 왼쪽 앞 → 정면 쪽으로 돎
        (11, lambda u: (_orb(38, r_(55) + 0.25 * (1 - u), 1.36), tg + V((0, 0, 0.02)), 55, 2.8)),       # 오른쪽 앞 45°, 다가감
        (14, lambda u: (_orb(-62 + 14 * u, r_(50), 1.28), tg, 50, 3.0)),                                 # 인물 오른쪽 옆
        (17, lambda u: (_orb(18, r_(45), 0.98 + 0.12 * u), tg + V((0, 0, 0.04)), 45, 3.5)),             # 조금 낮은 데서 올려다봄
        (20, lambda u: (V((0.45 - 0.9 * u, -r_(55), 1.34)), tg, 55, 2.8)),                              # 정면에서 옆으로 미끄러짐
        (23, lambda u: (_orb(50 - 18 * u, r_(55), 1.40), tg, 55, 2.8)),                                  # 왼쪽 앞에서 살짝 내려다봄
        (99, (lambda u: (_orb(-4 + 14 * u, r_(40) + 2.6 * u, 1.32 + 0.45 * u), tg.lerp(V((0, 0, 0.85)), u), 40 - 8 * u, 4.0 + 1.6 * u)) if END_WIDE
             else (lambda u: (_orb(-4 + 8 * u, r_(40) + 0.6 * u, 1.32 + 0.1 * u), tg, 40, 4.0))),      # 마무리: 천천히 물러남 (--끝전신: 발밑 그림자까지 보이게)
    ]
    bar = t / B; prev = 0
    for k, (end, fn) in enumerate(shots):
        if bar < end or k == len(shots) - 1:
            dur = (min(end, L / B) - prev); u = _ease((bar - prev) / max(dur, 1e-3)); return fn(u)
        prev = end
def orbit_cam(t):
    """오르빗 + 드론 (사용자 2026-11-30 '카메라가 주인공을 오르빗으로 높낮이를 서서히 변화시키면서, 드론 촬영 기법 등 자유스러운 연주'):
       처음 12% = 드론이 높고 먼 왼쪽 앞에서 비스듬히 내려와 다가옴 → 가운데 = 인물 둘레를 크게 오가며(앞쪽 반원 ±75°) 높이(무릎~머리 위)·거리를 천천히 바꿈
       → 끝 15% = 드론처럼 위로 솟으며 물러나 절벽·바다 전체가 보이게. 렌즈 --렌즈(기본 50), 초점은 얼굴"""
    L = CODE["길이초"] if CODE else float(opt("--초", "57")); x = t / L; hd = V((0, 0, 1.38)); LN = float(opt("--렌즈", "50"))
    ROLL[0] = 0.0
    if x < 0.12:                                                        # 드론 날아 들어옴
        u = _ease(x / 0.12); ROLL[0] = math.radians(12) * math.sin(math.pi * u) * (1 - u)
        return (_orb(-32 + 7 * u, 7.0 - 4.2 * u ** 0.8, 2.3 - 0.85 * u ** 0.7), hd.lerp(V((0, 0, 1.0)), 1 - u), 28 + (LN - 28) * u, 4.0)   # 너무 높으면 바닥 그림이 섬처럼 보이고 벽 끝이 드러났음
    if x > 0.85:                                                        # 드론 솟아오르며 물러남
        u = _ease((x - 0.85) / 0.15); ROLL[0] = -math.radians(6) * math.sin(math.pi * u)
        a0 = -30.0
        return (_orb(a0 - 10 * u, 2.8 + 4.5 * u, 1.45 + 0.8 * u), hd.lerp(V((0, 0, 1.0)), u), LN - (LN - 32) * u, 1.5 + 4.0 * u)
    u = (x - 0.12) / 0.73                                               # 0~1 오르빗
    an = -10 + 55 * math.sin(2 * math.pi * u * 1.25)                          # 앞쪽에서 크게 오감 (-65° ~ +45°, 더 돌면 벽 끝이 보였음)
    hh = 1.15 + 0.55 * (0.5 - 0.5 * math.cos(2 * math.pi * u * 1.7))          # 높이 1.15 ~ 1.7m 천천히
    rr = 2.8 + 0.5 * math.sin(2 * math.pi * u * 0.9 + 1.0)                    # 거리 2.3 ~ 3.3m
    ROLL[0] = math.radians(2.5) * math.sin(2 * math.pi * u * 2.3)                 # 손으로 든 듯 살짝 기울기
    return (_orb(an, rr, hh), hd + V((0, 0, -0.12)), LN, float(opt("--조리개", "1.5")))
def apply_cam(loc, tgt, lens, fst):
    cam.location = loc; cam.data.lens = float(opt("--렌즈", str(lens))) if opt("--구도", "") != "오르빗드론" else lens; q_ = (tgt - loc).to_track_quat("-Z", "Y")   # --렌즈 50 = 모든 장면 50mm
    if ROLL[0]: q_ = q_ @ mathutils.Quaternion(V((0, 0, 1)), ROLL[0])
    cam.rotation_euler = q_.to_euler()
    # 초점은 주인공 얼굴, 배경은 흐리게 (사용자 2026-11-30 '배경은 아웃포커싱으로 조금 흐리게, 초점은 주인공 얼굴') — --조리개 로 흐림 세기(작을수록 흐림)
    cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (W("Head") + V((0, -0.06, 0.08)) - loc).length if "--초점보는곳" not in a else (tgt - loc).length
    cam.data.dof.aperture_fstop = float(opt("--조리개", str(fst)))
# ── 걷기·들썩임 (사용자 2026-11-29 샹송 편 '조금씩 부드럽게 걸어가는 장면도 괜찮고 기타를 상하로 조금씩 움직이는 것도 좋을 듯')
#   --걷기 "5-14,30-40": 그 초 구간에 앞(카메라 정면 쪽)으로 천천히 걸음(1초 동안 천천히 출발·멈춤, --걸음빠르기 m/s, --보폭 m)
#   발은 디딘 자리에 붙어 있고(미끄러지지 않게) 다른 발이 들려 앞으로 — 다리는 두 마디 IK. 몸·기타·끈·카메라가 같이 옮겨 감
#   --들썩임 m: 박마다 몸과 기타가 살짝 내려앉았다 올라옴(무릎이 살짝 굽음), --기타끄덕 °: 두 박마다 기타 목이 살짝 오르내림
WALK = [tuple(float(x) for x in w_.split("-")) for w_ in opt("--걷기", "").split(",") if w_]
WV, WL = float(opt("--걸음빠르기", "0.25")), float(opt("--보폭", "0.30")); BOB = float(opt("--들썩임", "0.010")); GT = math.radians(float(opt("--기타끄덕", "1.5")))
WDIR = V((0, -1, 0)); _TS = np.arange(0, 600, 1 / 240.0)
def _wenv(t): return max([_ease((t - a_) / 1.0) * _ease((b_ - t) / 1.0) for a_, b_ in WALK] or [0.0])
_SC = np.cumsum([WV * _wenv(x) / 240 for x in _TS]) if WALK else None
MV = {}
FLOW = float(opt("--온몸", "0")); FLOWT = float(opt("--온몸주기", "4.8"))   # 온몸이 부드럽게 (사용자 2026-12-05 '다리는 모으고 온몸이 부드럽게 움직이듯 자유롭게'): 발은 제자리, 골반이 좌우로 무게를 옮기고 허리·가슴·고개가 물결처럼 조금씩 늦게 따라옴
def leg_to(sd, ank, pole):
    S = W(f"UpperLeg.{sd}"); l1 = (W(f"LowerLeg.{sd}") - S).length; l2 = (W(f"Foot.{sd}") - W(f"LowerLeg.{sd}")).length
    d = min((ank - S).length, (l1 + l2) * 0.999); u = (ank - S).normalized(); a_ = (l1 * l1 - l2 * l2 + d * d) / (2 * d); h_ = math.sqrt(max(l1 * l1 - a_ * a_, 0))
    p = pole - S; p = (p - u * p.dot(u)).normalized(); E = S + u * a_ + p * h_
    aim(f"UpperLeg.{sd}", f"LowerLeg.{sd}", E - S); aim(f"LowerLeg.{sd}", f"Foot.{sd}", ank - W(f"LowerLeg.{sd}"))
def strap_follow():
    """끈 점마다: 처음 모양 v0 를 가슴 뼈 움직임(가운데)과 기타 움직임(두 끝)을 섞어 옮김 — 매 장 처음 모양에서 계산해 튀지 않음"""
    if not STRAP: return
    bpy.context.view_layer.update(); so_ = STRAP["obj"]; so_.matrix_world = mathutils.Matrix.Identity(4)
    Tc = np.array((MW @ PB[STRAP["bone"]].matrix) @ STRAP["C0"].inverted()); Tg = np.array(G.matrix_world @ STRAP["G0"].inverted())
    v = STRAP["w"] * (STRAP["v0"] @ Tc.T) + (1 - STRAP["w"]) * (STRAP["v0"] @ Tg.T)
    so_.data.vertices.foreach_set("co", v[:, :3].astype(np.float32).ravel()); so_.data.update()
    if os.environ.get("STRAPDBG"): k_ = int(len(v) * 0.4); print("끈점검", [round(x_, 4) for x_ in v[k_, :3]], "어깨", [round(x_, 4) for x_ in W("UpperArm.L")])
def body_move(t):
    """그 초의 몸 옮김(걷기 거리 + 들썩임)을 몸·기타·끈·그림자판에 넣고 옮긴 양을 돌려줌"""
    if t is None or SIT or not (WALK or BOB > 0 or GT > 0 or FLOW > 0): return V((0, 0, 0))
    if not MV:
        MV["G"] = G.matrix_world.copy(); so_ = bpy.data.objects.get("가죽끈"); MV["끈"] = (so_, so_.matrix_world.copy() if so_ else None)
        sh_ = bpy.data.objects.get("Plane"); MV["판"] = (sh_, sh_.location.copy() if sh_ else None)
        for n_ in ("Hips", "UpperLeg.L", "UpperLeg.R", "LowerLeg.L", "LowerLeg.R", "Foot.L", "Foot.R"): MV[n_] = PB[n_].matrix_basis.copy()
        bpy.context.view_layer.update()
        for sd in "LR": MV["발" + sd] = W(f"Foot.{sd}"); MV["발방향" + sd] = (MW.to_3x3() @ PB[f"Foot.{sd}"].matrix.to_3x3()).to_quaternion()
        MV["중심"] = G.matrix_world.translation.copy()
    for n_ in ("Hips", "UpperLeg.L", "UpperLeg.R", "LowerLeg.L", "LowerLeg.R", "Foot.L", "Foot.R"): PB[n_].matrix_basis = MV[n_]
    bpy.context.view_layer.update()
    bt = CODE["박초"] if CODE else 0.6
    s_ = float(np.interp(t, _TS, _SC)) if WALK else 0.0; e_ = _wenv(t) if WALK else 0.0; ph = s_ / (2 * WL)
    dz = -BOB * (0.5 + 0.5 * math.cos(2 * math.pi * t / bt)) - 0.012 * e_ * (0.5 - 0.5 * math.cos(4 * math.pi * ph))
    off = WDIR * s_ + V((0, 0, dz))
    if FLOW > 0:
        pf_ = 2 * math.pi * t / FLOWT
        off = off + V((0.028 * FLOW * math.sin(pf_), 0.010 * FLOW * math.sin(pf_ / 2 + 0.9), -0.007 * FLOW * (0.5 - 0.5 * math.cos(2 * pf_))))
    pb = PB["Hips"]; pb.matrix = mathutils.Matrix.Translation(MWi.to_3x3() @ off) @ pb.matrix; bpy.context.view_layer.update()
    if FLOW > 0:                                                       # 무게 실린 쪽 골반이 올라가고 조금 돌아감 (다리는 아래에서 발 제자리에 다시 맞춤)
        rot_world("Hips", mathutils.Quaternion(V((0, 1, 0)), math.radians(2.5 * FLOW) * math.sin(pf_)))
        rot_world("Hips", mathutils.Quaternion(V((0, 0, 1)), math.radians(2.0 * FLOW) * math.sin(pf_ - 0.6)))
    for sd, o_ in (("L", 0.0), ("R", 0.5)):
        c_ = ph + o_; n_ = math.floor(c_); f_ = c_ - n_
        if f_ < 0.6: P = (n_ - o_ + 0.3) * 2 * WL; lift = 0.0; tip = 0.0
        else: uu = (f_ - 0.6) / 0.4; P = (n_ - o_ + 0.3 + _ease(uu)) * 2 * WL; lift = 0.05 * math.sin(math.pi * uu); tip = math.sin(math.pi * uu)
        ank = MV["발" + sd] + WDIR * (s_ + e_ * (P - s_)) + V((0, 0, lift * e_))
        leg_to(sd, ank, W(f"LowerLeg.{sd}") + WDIR * 0.6 + V((0, 0, 0.1))); bpy.context.view_layer.update()
        q0 = MV["발방향" + sd] if tip * e_ < 1e-3 else mathutils.Quaternion(V((1, 0, 0)), math.radians(-12) * tip * e_) @ MV["발방향" + sd]
        cur = (MW.to_3x3() @ PB[f"Foot.{sd}"].matrix.to_3x3()).to_quaternion(); rot_world(f"Foot.{sd}", q0 @ cur.inverted())
    c0 = MV["중심"]; nrm = (MV["G"].to_3x3() @ V((0, 0, 1))).normalized(); tl = GT * math.sin(math.pi * t / bt)
    G.matrix_world = mathutils.Matrix.Translation(off) @ mathutils.Matrix.Translation(c0) @ mathutils.Matrix.Rotation(tl, 4, nrm) @ mathutils.Matrix.Translation(-c0) @ MV["G"]
    if MV["판"][0] and GPROJ is None: MV["판"][0].location = MV["판"][1] + V((off.x, off.y, 0))
    bpy.context.view_layer.update(); CUR_OFF[0] = off.copy(); return off
DECO = None
if os.environ.get("OBJLIST"):                                       # 고치기용: 장면 물체 목록
    for o_ in sc.objects: print("물체", o_.name, o_.type, "숨김" if o_.hide_render else "", "그림자판" if o_.is_shadow_catcher else "", tuple(round(x_, 2) for x_ in o_.location), tuple(round(x_, 2) for x_ in o_.dimensions))
if "--청사초롱" in a or "--홀로그램" in a:                         # 무대 공간 채우기: 떠다니는 청사초롱 + 홀로그램 문양 (사용자 2026-11-30, 실사3D/무대장식.py)
    import importlib.util as _iu
    _sp = _iu.spec_from_file_location("무대장식", os.path.join(os.path.dirname(os.path.abspath(__file__)), "무대장식.py")); DECO = _iu.module_from_spec(_sp); _sp.loader.exec_module(DECO)
    DECO.setup(sc, float(opt("--카메라옆", "0")), int(opt("--청사초롱", "12")), int(opt("--홀로그램", "6")), os.path.abspath(folder))
if LBV:
    # ── 롱보드 S자 카빙 영상 (사용자 2026-12-01 '은은한 음악과 부드럽게 s자를 그리면서 보드를 타는것. 롱보드도 좋을듯') → 폴더/f0000.png …
    #   길(무대의 S자 길 yc)을 따라 --속도 m/s 로 가며, 길 안에서 ±--카빙폭 m 로 S자를 그림 (한 번 왼쪽·오른쪽 = --카빙주기 초, 음악 두 마디 6.15초에 맞춤)
    #   도는 쪽 안으로 몸·데크가 기울고(--카빙 최대°, 바퀴는 땅에), 보드 머리가 가는 쪽을 향함. 바퀴가 구르고, 머리카락이 날리고, 갈매기가 날갯짓하며 날아감
    #   카메라(드론): 0~7초 뒤에서 낮게 따라감 → 7~14초 산 쪽 앞옆으로 돌아 FPV(기울임) → 14~20초 앞에서 뒤로 물러나며 올라가 바다·노을을 보여 줌 (사이는 1.5초 부드럽게)
    #   나눠 찍기: --시작장 --끝장 (24fps). 모든 움직임은 시각으로만 정해져 어느 세션이 어느 장을 찍어도 같은 영상
    FPS = 24; NF = int(float(opt("--초", "20")) * FPS); i0, i1 = int(opt("--시작장", "0")), min(int(opt("--끝장", str(NF))), NF)
    yc_ = _st["yc"]; V0 = float(opt("--속도", "4.0")); AMP = float(opt("--카빙폭", "0.7")); TC = float(opt("--카빙주기", "6.15")); LMAX = float(opt("--카빙", "13") if float(opt("--카빙", "0")) != 0 else "13")
    OM = 2 * math.pi / TC; X0_, Y0_ = CARVE.location.x, CARVE.location.y; Y0r = float(yc_(X0_))
    def ride(t):
        x = X0_ + V0 * t; y = Y0_ + float(yc_(x)) - Y0r + AMP * math.sin(OM * t)
        gz_ = float(_st["ground_z"](x, y)) - GZ0 if "ground_z" in _st else 0.0
        dydx = (float(yc_(x + 0.05)) - float(yc_(x - 0.05))) / 0.1
        heading = math.atan2(dydx * V0 + AMP * OM * math.cos(OM * t), V0)
        lean = LMAX * -math.sin(OM * t)                                     # 옆으로 쏠리는 힘(-sin) 쪽으로 기울임 (+ = +Y 쪽)
        return V((x, y, gz_)), heading, lean, math.atan2(dydx, 1.0)
    def smooth(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)
    def camera(t):
        P, _, _, rh = ride(t); f = V((math.cos(rh), math.sin(rh), 0)); sd = V((-math.sin(rh), math.cos(rh), 0)); up = V((0, 0, 1))
        A = (P - f * 3.0 - sd * 0.35 + up * 1.35, P + f * 6.0 + up * 0.55, 24.0, 0.0)                                  # 뒤에서
        B = (P + f * 1.35 - sd * 1.15 + up * 0.38, P + up * 0.62 + f * 0.1, 17.0, 10.0)                                 # 앞옆 FPV (산 쪽, 기울임)
        u = max(0.0, t - 14.0); C = (P + f * (2.6 + 0.55 * u) + sd * 0.4 + up * (0.55 + 0.32 * u), P + up * 0.85 + sd * 0.3 * min(1, u / 6), 26.0, 0.0)   # 앞에서 물러나며 올라감
        w1 = smooth((t - 6.25) / 1.5); w2 = smooth((t - 13.25) / 1.5)
        mix = lambda a_, b_, w: a_ * (1 - w) + b_ * w
        out = [mix(mix(A[k], B[k], w1), C[k], w2) for k in range(4)]
        # 옮겨 가는 동안 인물을 뚫고 지나가지 않게 산 쪽·위로 크게 돌아감 (미리보기 7.1초에 몸을 통과했음)
        out[0] = out[0] - sd * 1.3 * math.sin(math.pi * w1) + up * 0.35 * math.sin(math.pi * w1) - sd * 0.6 * math.sin(math.pi * w2) + up * 0.3 * math.sin(math.pi * w2)
        return out
    wheels_ = [o_ for o_ in SBP if o_.name.startswith("바퀴")]
    gulls_ = [(o_, o_.location.copy(), o_.rotation_euler.copy(), o_.scale.copy(), (k_ * 0.6180339) % 1.0) for k_, o_ in enumerate(sorted((o_ for o_ in sc.objects if o_.name.startswith("갈매기")), key=lambda o_: o_.name))]   # 세션마다 같게 (hash 는 실행마다 달라짐)
    cam.rotation_mode = "QUATERNION"
    def place(t, key=None):
        P, hd, ln, _ = ride(t); CARVE.location = P; CARVE.rotation_euler = (0, 0, hd); TILT.rotation_euler = (-math.radians(ln), 0, 0)
        for o_ in wheels_: o_.delta_rotation_euler = (0, 0, (V0 * t) / WR_)
        l_, t_, ln_, rl_ = camera(t); cam.location = l_; cam.data.lens = ln_
        cam.rotation_quaternion = (t_ - l_).to_track_quat("-Z", "Y") @ mathutils.Quaternion(V((0, 0, 1)), math.radians(rl_))
        for g_, l0_, r0_, s0_, ph_ in gulls_:                               # 갈매기: 머리 쪽(-Y 지역축)으로 초속 5~8m, 날갯짓(날개 끝이 오르내림), 살짝 오르내림
            fw_ = g_.matrix_world.to_3x3() @ V((0, -1, 0)); fw_.z = 0; fw_ = fw_.normalized() if fw_.length > 1e-6 else V((1, 0, 0))
            g_.location = l0_ + fw_ * (5 + 3 * ph_) * t + V((0, 0, 0.3 * math.sin(1.3 * t + 6 * ph_)))
            g_.scale = (s0_.x, s0_.y, s0_.z * (0.35 + 0.65 * math.cos(2 * math.pi * (2.2 + ph_) * t + 6 * ph_)))
        if key is not None:
            for o_, dp_ in ((CARVE, ("location", "rotation_euler")), (TILT, ("rotation_euler",)), (cam, ("location", "rotation_quaternion"))):
                for d_ in dp_: o_.keyframe_insert(d_, frame=key)
            for o_ in wheels_: o_.keyframe_insert("delta_rotation_euler", frame=key)
            for g_, *_ in gulls_: g_.keyframe_insert("location", frame=key); g_.keyframe_insert("scale", frame=key)
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="OBJECT")
    frames_ = [int(x) for x in opt("--장목록", "").split(",")] if "--장목록" in a else list(range(i0, i1))
    sc.render.use_motion_blur = "--흐림없음" not in a; sc.render.motion_blur_shutter = float(opt("--셔터", "0.25"))   # 0.4 는 카메라가 옮겨 갈 때 너무 흐렸음
    for i in frames_:
        for f_ in (i - 1, i, i + 1): place(f_ / FPS, key=f_)            # 앞뒤 장까지 움직임을 적어 둠 → 모션 블러가 바르게
        sc.frame_set(i); bpy.context.view_layer.update()
        if HAIR is not None:
            _hd0 = ride(i / FPS)[1]; _hs["blow"](HAIR, V((-math.cos(_hd0), -math.sin(_hd0), 0.0)) * float(opt("--머리바람", "0.05")) * V0, t=i / FPS, lift=float(opt("--머리들림", "0.08")))   # 뒤에서 보면 많이 들린 머리가 모자 챙처럼 보였음
        for f_ in (i - 1, i + 1, i):                                    # 머플러 뼈 자세를 앞뒤 장까지 적어 둠 (모션 블러)
            sc.frame_set(f_); _hd0 = ride(f_ / FPS)[1]; scarf_wind(f_ / FPS, V((-math.cos(_hd0), -math.sin(_hd0), 0.0)) * V0, key=f_ if SCARF is not None else None)
        sc.render.filepath = os.path.join(os.path.abspath(folder), f"f{i:04d}.png"); bpy.ops.render.render(write_still=True)
        if i % 12 == 0: print("찍음", i, "/", NF, flush=True)
    SHOTS = []
def CAMTAB_AT(path_, gi_):
    """--카메라표 <json>: 컷마다 카메라 [{"시작":장,"끝":장,"카메라":[x,y,z,보는x,보는y,보는z,렌즈],"카메라2":[…](없으면 고정),"빠르기":"부드럽게|빠르게천천히|점점빠르게|일정"}]
    — 기타 연주자 자리 기준 좌표, 전체 장 번호 (사용자 2026-12-16 살사 합주 '가까이 다가가는 컷외 다양하게 섞어줘')"""
    import json as _j
    for c_ in _j.load(open(path_, encoding="utf-8")):
        if c_["시작"] <= gi_ < c_["끝"]:
            u_ = (gi_ - c_["시작"]) / max(1, c_["끝"] - c_["시작"] - 1); ez_ = c_.get("빠르기", "부드럽게")
            u_ = 1 - (1 - u_) ** 3 if ez_ == "빠르게천천히" else u_ ** 2 if ez_ == "점점빠르게" else u_ if ez_ == "일정" else u_ * u_ * (3 - 2 * u_)
            p_, q_ = c_["카메라"], c_.get("카메라2", c_["카메라"])
            return [x_ + (y_ - x_) * u_ for x_, y_ in zip(p_[:7], q_[:7])] + [float(c_.get("따라감", 0.0))]   # 8번째 = 인물을 따라가는 정도(1 = 인물 자리 기준 좌표)
    return None
if VIDEO:                                                          # 장마다 손을 다시 맞추고 상반신 구도로 찍음 → f0000.png …
    FPS = 24; N = int(float(opt("--초", str(CODE["길이초"]) if CODE else "4")) * FPS); i0, i1 = int(opt("--시작장", "0")), int(opt("--끝장", str(N)))
    ORBIT = opt("--구도", "상반신") == "오르빗"
    if ORBIT: cam.data.lens = 40
    if opt("--구도", "상반신") == "손":                               # 두 손 가까이 (사용자 2026-11-29 '손 가까이 찍어서 아르페지오')
        mid = (W("Hand.R") + W("Hand.L")) / 2 + V((0.0, 0, -0.02)); cam.data.lens = 45
        cam.location = mid + V((-0.08, -1.05, 0.22)); cam.rotation_euler = (mid - cam.location).to_track_quat("-Z", "Y").to_euler()
    else:
        cam.data.lens = float(opt("--렌즈", "58")); cam.location = (0.16, -float(opt("--카메라뒤", "2.45")), float(opt("--카메라높이", "1.2"))); cam.rotation_euler = (V((0.16, 0, float(opt("--카메라봄", "1.08")))) - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="POSE"); CAMB = cam.location.copy()
    def macro_cam(e_, P=None):
        """손가락 매크로 카메라 (사용자 2026-12-06 '손가락이 화면에 꽉 차게, 줄 높이에서 옆으로 흐르듯'): e_ 0→1 흐름, P = 컷표에서 덮어쓸 값(흐름쪽·흐름거리·렌즈…)"""
        P = P or {}; _o = lambda k, d: str(P[k]) if k in P else opt("--" + k, d)
        #   100mm 매크로, 1번 줄 쪽(아래) 기타 앞판 바로 위 높이에서 손끝을 올려다보며 브리지 쪽 → 지판 쪽으로 천천히 옆으로 흐름, 초점은 손끝
        ft_ = sum((tip_w(f"{f_}3.R") for f_ in ("Index", "Middle", "Ring") if f"{f_}3.R" in PB), V((0, 0, 0))) / 3
        ftl_ = G.matrix_world.inverted() @ ft_; SL_ = float(_o("흐름폭", "0.22"))
        lcl_ = V((ftl_.x + SL_ * (2 * e_ - 1), ftl_.y + (1 if _o("흐름쪽", "아래") == "위" else -1) * float(_o("흐름거리", "0.36")), ZT + float(_o("흐름높이", "0.05"))))
        if _o("흐름쪽", "아래") == "브리지":                       # 줄을 따라 브리지 쪽에서 (손끝·엄지가 줄 높이에 닿는지 보기 좋음)
            lcl_ = V((ftl_.x - float(_o("흐름거리", "0.36")), ftl_.y + 0.5 * SL_ * (2 * e_ - 1), ZT + float(_o("흐름높이", "0.05"))))
        lc_ = G.matrix_world @ lcl_; cam.location = lc_; cam.data.lens = float(_o("렌즈", "100"))
        up_ = (G.matrix_world.to_3x3() @ V((0, 0, 1))).normalized(); fw_ = (ft_ + up_ * float(_o("흐름위", "0.018")) - lc_).normalized()   # 손끝보다 조금 위를 봐서 손가락이 잘리지 않게
        cam.rotation_euler = fw_.to_track_quat("-Z", "Y").to_euler()
        zc_ = -fw_; xc_ = up_.cross(zc_)
        if xc_.length > 1e-4:                                       # 화면 위 = 앞판 바깥쪽(줄 위)
            xc_ = xc_.normalized(); yc_ = zc_.cross(xc_); cam.rotation_euler = mathutils.Matrix((xc_, yc_, zc_)).transposed().to_euler()
        if "--흐름보기" in a: print("흐름", "손끝", tuple(round(v, 3) for v in ft_), "로컬", tuple(round(v, 3) for v in ftl_), "카메라", tuple(round(v, 3) for v in lc_), "앞판위", tuple(round(v, 2) for v in up_))
        cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (ft_ - lc_).length; cam.data.dof.aperture_fstop = float(_o("조리개", "4"))   # 카메라는 덜 따라가고(걸음이 보이게) 보는 곳은 인물
    def guitar_cam(e_, P, wl_=None, wg_=None, wln_=None):
        """기타에 붙은 카메라 길 (사용자 2026-12-06 '넥 끝에서 아르페지오 손가락샷' · '매크로로 기타 줄 따라 쭉 가다가 턴해서 장면을 담기'):
           P["점"]·P["봄"] = 기타 기준 [x(너트 0.604·울림구멍 0.112·손 0.09), y(줄 가로), z(앞판 위 높이)] 들 — e_ 에 따라 곡선으로 지나감, P["렌즈"]·P["렌즈2"]
           P["전환"] = 0~1: 그때부터 컷의 카메라2·보는곳2(무대 좌표)로 부드럽게 넘어가며 몸을 돌려 장면을 담음"""
        def cr_(L_, e):
            L_ = [V(x_) for x_ in L_]
            if len(L_) == 1: return L_[0]
            x_ = min(max(e, 0.0), 1.0) * (len(L_) - 1); k = min(int(x_), len(L_) - 2); f = x_ - k
            p0, p1, p2, p3 = L_[max(k - 1, 0)], L_[k], L_[k + 1], L_[min(k + 2, len(L_) - 1)]
            return 0.5 * ((2 * p1) + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (-p0 + 3 * p1 - 3 * p2 + p3) * f ** 3)
        t0_ = float(P.get("전환", 1.0)); el_ = min(1.0, e_ / max(t0_, 1e-3))
        el_ = el_ * el_ * (3 - 2 * el_) if P.get("부드럽게", True) else el_
        gl_ = cr_(P["점"], el_) + V((0, 0, ZT)); gt_ = cr_(P["봄"], el_) + V((0, 0, ZT))
        lc_ = G.matrix_world @ gl_; tg_ = G.matrix_world @ gt_; ln_ = P.get("렌즈", 35) + (P.get("렌즈2", P.get("렌즈", 35)) - P.get("렌즈", 35)) * el_
        if t0_ < 1.0 and wl_ is not None and e_ > t0_:
            w_ = (e_ - t0_) / (1 - t0_); w_ = w_ * w_ * (3 - 2 * w_)
            lc_ = lc_.lerp(wl_, w_); tg_ = tg_.lerp(wg_, w_); ln_ = ln_ + (wln_ - ln_) * w_
        cam.location = lc_; cam.data.lens = ln_; cam.data.clip_start = 0.003
        ug_ = (G.matrix_world.to_3x3() @ V((0, 0, 1))).normalized(); wu_ = 0.0 if t0_ >= 1.0 or e_ <= t0_ else (lambda w: w * w * (3 - 2 * w))((e_ - t0_) / (1 - t0_))
        zc_ = -(tg_ - lc_).normalized(); upw_ = ug_.lerp(V((0, 0, 1)), wu_).normalized(); xc_ = upw_.cross(zc_)   # 화면 위 = 기타 앞판 바깥쪽(줄 위) → 장면으로 넘어가며 하늘 쪽
        if xc_.length > 1e-4:
            xc_ = xc_.normalized(); q_ = mathutils.Matrix((xc_, zc_.cross(xc_), zc_)).transposed().to_quaternion()
            if P.get("롤"): q_ = q_ @ mathutils.Quaternion(V((0, 0, 1)), math.radians(float(P["롤"])) * (1 - el_))
            cam.rotation_euler = q_.to_euler()
        cam.data.dof.use_dof = True; cam.data.dof.focus_distance = max(0.02, (tg_ - lc_).length); cam.data.dof.aperture_fstop = float(P.get("조리개", 2.8))
    def inside_cam(e_, P=None):
        """기타 통 안에서 울림구멍 너머 줄·손가락을 올려다봄 (사용자 2026-12-06 '기타통 안에서 바깥 줄 튕기는 장면'): 초광각, 통 안에서 천천히 옆으로"""
        P = P or {}; _o = lambda k, d: float(P[k]) if k in P else float(opt("--" + k, d))
        ox_, oy_ = _o("통안x", "-0.012"), _o("통안폭", "0.03") * (2 * e_ - 1)
        lcl_ = V((SH + ox_, oy_, _o("통안높이", "-0.012"))); tgl_ = V((0.085 + 0.02 * (2 * e_ - 1), -0.006, ZT + _o("통안봄", "0.12")))
        lc_ = G.matrix_world @ lcl_; tg_ = G.matrix_world @ tgl_; cam.location = lc_; cam.data.lens = _o("통안렌즈", "13")
        zc_ = -(tg_ - lc_).normalized(); upg_ = (G.matrix_world.to_3x3() @ V((0, 1, 0))).normalized(); xc_ = upg_.cross(zc_)
        if xc_.length > 1e-4: xc_ = xc_.normalized(); cam.rotation_euler = mathutils.Matrix((xc_, zc_.cross(xc_), zc_)).transposed().to_euler()
        cam.data.clip_start = 0.002; cam.data.dof.use_dof = True; cam.data.dof.focus_distance = max(0.02, (G.matrix_world @ V((0.09, 0, ZT + 0.0125)) - lc_).length); cam.data.dof.aperture_fstop = _o("통안조리개", "2.8")
    TRT = None
    if "--트롯표" in a:                                                  # 트로트 밴드 영상(사용자 2026-12-14): 카메라·빛은 무대 카메라표(실사3D/트롯공통.py), 투명 바탕 + 그림자 바닥
        _TR = {}; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "트롯공통.py"), encoding="utf-8").read(), _TR)
        TRT = _TR["준비"](sc, cam, opt("--트롯표", ""), opt("--트롯이름", ""), os.path.abspath(folder), int(opt("--샘플", "24")))
        N = TRT.N; i1 = min(int(opt("--끝장", str(N))), N)
    for i in ([int(x) for x in opt("--장목록", "").split(",")] if "--장목록" in a else range(i0, min(i1, N))):   # --장목록 12,40,…: 그 장들만 (확인용)
        if TRT and os.path.exists(TRT.파일(i)): continue
        off_ = body_move(i / FPS); offc_ = off_ * float(opt("--카메라따라", "0.6")); hands(i / FPS); STAGE_ANIM and STAGE_ANIM(i / FPS); SEASON and SEASON(i / FPS); strings_vibrate(i / FPS); dust_update(i / FPS); strap_follow(); face(i / FPS); bg(i / FPS); DECO and DECO.update(i / FPS); FOREST and FOREST['update'](i / FPS); PHOTO and PHOTO['update'](i / FPS);
        if "--빛따라" in a:                                           # 걸어간 만큼 인물 조명(주광·채움·윤곽)도 따라감 (사용자 2026-12-02 숲길: 걸어 나가면 빛 밖으로 벗어나 검은 그림자처럼 보였음)
            if "_LB" not in globals(): globals()["_LB"] = {o_.name: o_.location.copy() for o_ in sc.objects if o_.type == "LIGHT" and o_.parent is None and o_.data.type != "SUN" and not o_.name.startswith("구슬빛")}
            for n_, p_ in _LB.items(): sc.objects[n_].location = p_ + V((off_.x, off_.y, 0))
        bpy.context.view_layer.update()
        if TRT:
            TRT.찍기(i)
            if i % 12 == 0: print("찍음", i, "/", N, flush=True)
            continue
        if opt("--구도", "") == "오르빗드론": l_, t_, ln_, fs_ = orbit_cam(i / FPS); apply_cam(l_ + offc_, t_ + off_, ln_, fs_)
        if opt("--구도", "") == "상체": l_, t_, ln_, fs_ = upper_cam(i / FPS); apply_cam(l_ + offc_, t_ + off_, ln_, fs_)
        if opt("--구도", "") == "손가락흐름":                           # 손가락 매크로 (macro_cam)
            u_ = (i / FPS) / max(N / FPS, 1e-3); macro_cam(u_ * u_ * (3 - 2 * u_) * 0.6 + u_ * 0.4)
        if opt("--구도", "") == "통안": u_ = (i / FPS) / max(N / FPS, 1e-3); inside_cam(u_ * u_ * (3 - 2 * u_))
        if opt("--구도", "") == "사진무빙" and PHOTO is not None:          # 사진 무대 카메라 (사용자 2026-12-02 '트래킹 인, 줌 인, 트래킹 아웃'): 사진 카메라 자리 근처에서만 움직여 사진이 늘어나지 않게
            C_ = PHOTO["CAM"]; T_ = float(opt("--초", "20")); u_ = (i / FPS) / T_; DI = float(opt("--다가감", "0.5")); L0 = C_["lens"]; ZM = float(opt("--줌배율", "1.8"))
            if u_ < 0.35: e_ = _ease(u_ / 0.35); lc_, ln_ = C_["loc"] + C_["fwd"] * DI * e_, L0                                  # 트래킹 인: 천천히 다가감
            elif u_ < 0.65: e_ = _ease((u_ - 0.35) / 0.3); lc_, ln_ = C_["loc"] + C_["fwd"] * DI, L0 * (1 + (ZM - 1) * e_)        # 줌 인: 멈춰 서서 렌즈만 당김
            else:                                                         # 트래킹 아웃 + 오르빗 (사용자 '줌아웃 시 오르빗'): 물러나며 인물 둘레를 --오르빗각° 만큼 돌았다 돌아옴, 렌즈도 처음으로
                e_ = _ease((u_ - 0.65) / 0.35); lc_, ln_ = C_["loc"] + C_["fwd"] * DI * (1 - e_), L0 * (ZM - (ZM - 1) * e_)
                pv_ = V((0, 0, lc_.z)); an_ = math.radians(float(opt("--오르빗각", "6"))) * math.sin(math.pi * e_)
                lc_ = pv_ + mathutils.Matrix.Rotation(an_, 3, "Z") @ (lc_ - pv_)
            tg_ = lc_ + (W("Chest") + V((0, 0, 0.05)) - lc_).normalized() * 5 * (ln_ - L0) / max(ZM * L0 - L0, 1e-3) + C_["fwd"] * 5 * (1 - (ln_ - L0) / max(ZM * L0 - L0, 1e-3))   # 넓을 땐 사진 방향, 당길수록 인물 가슴 쪽
            apply_cam(lc_, tg_, ln_, float(opt("--조리개", "4.0")))
        if opt("--구도", "") == "사진근접" and PHOTO is not None:          # 사진 무대 + 얼굴·눈망울까지 다가가는 1분 카메라 (사용자 2026-12-04 여자모델7 차콜 정장 '상의까지 촬영 제한을 해지하고 눈망울까지도 근접 가능')
            #   (초, 보는 곳, 화면 세로 m(None = 사진 렌즈 그대로), 앞으로 다가감 m, 조리개). 가까운 장면은 긴 렌즈 + 얕은 흐림 → 뒤 사진이 늘어나도 흐려서 티 안 남. --초 가 60 이 아니면 비율대로
            C_ = PHOTO["CAM"]; T_ = float(opt("--초", "60")); s_ = (i / FPS) * 60.0 / T_; L0 = C_["lens"]
            #   다가감은 0 — 사진 카메라 자리에서 렌즈만 (앞으로 1m 넘게 나가면 사진 깊이 판(탁자)이 인물 앞을 가려 흐린 탁자만 보였음)
            DK_ = float(opt("--근접다가감", "0"))
            KEYS_ = [(0, "넓게", None, 0.0, 4.0), (7, "가슴", 1.6, 0.3 * DK_, 4.0), (14, "가슴", 0.95, 0.5 * DK_, 3.2), (21, "얼굴", 0.45, 0.8 * DK_, 2.8), (27, "눈", 0.13, DK_, 2.8), (33, "눈", 0.10, DK_, 2.8),
                     (38, "손", 0.5, 0.8 * DK_, 2.8), (44, "가슴", 0.95, 0.5 * DK_, 3.2), (50, "얼굴", 0.35, 0.8 * DK_, 2.8), (55, "가슴", 1.3, 0.4 * DK_, 3.5), (60, "넓게", None, 0.0, 4.0)]
            k_ = 0
            while k_ < len(KEYS_) - 2 and s_ > KEYS_[k_ + 1][0]: k_ += 1
            ka_, kb_ = KEYS_[k_], KEYS_[k_ + 1]; e_ = _ease(min(1.0, max(0.0, (s_ - ka_[0]) / (kb_[0] - ka_[0]))))
            lc_ = C_["loc"] + C_["fwd"] * (ka_[3] + (kb_[3] - ka_[3]) * e_)
            def _pt(nm_):
                if nm_ == "넓게": return lc_ + C_["fwd"] * 7.0
                if nm_ == "가슴": return W("Chest") + V((0, 0, 0.05))
                if nm_ == "얼굴": return W("Head") + V((0, -0.04, 0.09))
                if nm_ == "눈": return (W("eye.L") + W("eye.R")) / 2 if "eye.L" in PB else W("Head") + V((0, -0.08, 0.1))
                return W("Hand.R") * 0.5 + W("Hand.L") * 0.5 if nm_ == "손" else W("Chest")
            def _ln(k): return L0 if k[2] is None else (_pt(k[1]) - lc_).length * 20.25 / k[2]
            tg_ = _pt(ka_[1]).lerp(_pt(kb_[1]), e_); ln_ = math.exp(math.log(_ln(ka_)) * (1 - e_) + math.log(_ln(kb_)) * e_)
            apply_cam(lc_, tg_, ln_, ka_[4] + (kb_[4] - ka_[4]) * e_)
            if "--디버그카메라" in a:
                bpy.context.view_layer.update(); hm_ = [o for o in sc.objects if o.type == "MESH" and "body" in o.name.lower()]
                print("  카메라", tuple(round(v, 3) for v in lc_), "보는곳", tuple(round(v, 3) for v in tg_), "렌즈", round(ln_, 1), "눈", tuple(round(v, 3) for v in W("eye.L")),
                      "몸", [tuple(round(v, 2) for v in (o.matrix_world @ V(o.bound_box[0]))) + tuple(round(v, 2) for v in (o.matrix_world @ V(o.bound_box[6]))) for o in hm_][:2])
                from bpy_extras.object_utils import world_to_camera_view as _w2c
                dg_ = bpy.context.evaluated_depsgraph_get(); d_ = (W("eye.L") - cam.matrix_world.translation); hit_ = sc.ray_cast(dg_, cam.matrix_world.translation, d_.normalized(), distance=d_.length)
                print("  눈까지 가리는 것", hit_[0] and (hit_[4].name, round((hit_[1] - cam.matrix_world.translation).length, 2)), "눈 거리", round(d_.length, 2))
                print("  눈 화면 자리", tuple(round(v, 3) for v in _w2c(sc, cam, W("eye.L"))), "카메라 실제", tuple(round(v, 3) for v in cam.matrix_world.translation), cam.data.lens, cam.data.sensor_width, cam.data.sensor_fit)
            cam.data.dof.focus_distance = (tg_ - lc_).length if ka_[1] != "넓게" or kb_[1] != "넓게" else cam.data.dof.focus_distance   # 초점 = 보는 곳(눈망울·손)
            cam.data.clip_start = 0.05
        if opt("--구도", "") == "다이나믹" and (PHOTO is not None or BISTRO_CAM is not None):          # 사진 무대 + 다이나믹 컷 (사용자 2026-12-04 '영상 촬영 기법은 다이나믹하게', 눈망울까지 근접)
            #   곡 마디에 맞춰 컷(바로 바뀜) — 컷마다 스냅 줌(순간 당김)·풀아웃 리빌·더치 앵글(기울임)·핸드헬드 흔들림·좌우 흘림·낮은 앵글·휩 팬(빠르게 쓸어 넘김)
            #   카메라는 사진 자리에서 옆·위아래로 30cm 안만 (앞으로 나가면 사진 판이 인물을 가림), 가까운 장면은 긴 렌즈 + 얕은 흐림
            C_ = PHOTO["CAM"] if PHOTO is not None else BISTRO_CAM; L0 = C_["lens"]; BAR_ = (CODE["박초"] * (3 if "3/4" in str(CODE.get("박자", "")) or len(CODE["코드"]) > 30 else 4)) if CODE else 60.0 / 36
            if CODE and len(CODE["코드"]) > 1: BAR_ = CODE["코드"][1]["시작초"] - CODE["코드"][0]["시작초"]   # 코드표의 한 마디 길이
            #   (시작 마디, 끝 마디, [시작: 보는 곳, 화면 세로 m, 옆 m, 높이 m, 기울기°, 조리개], [끝: …], 움직임 방식)
            #   가장 가까이 = 상반신(머리~허리, 화면 세로 0.95m) — 사용자 2026-12-04 '최대 트래킹은 상반신으로 기존처럼' (눈망울·손 근접은 뺌)
            SH_ = [(0, 4, ("넓게", None, 0.0, 0.0, 0, 4.0), ("넓게", "z1.35", 0.25, 0.0, 0, 4.0), "느리게"),
                   (4, 6, ("상체", 2.4, -0.2, 0.0, 4, 3.5), ("상체", 1.0, -0.25, 0.0, 4, 3.5), "스냅"),
                   (6, 8, ("상체", 1.15, -0.25, 0.0, 0, 3.5), ("상체", 1.05, 0.25, 0.0, 0, 3.5), "흔들"),
                   (8, 10, ("상체", 1.7, 0.1, -0.3, 0, 4.0), ("상체", 1.2, 0.0, -0.3, 0, 4.0), "느리게"),
                   (10, 12, ("상체", 0.95, 0.0, 0.0, -3, 3.5), ("상체", 0.95, 0.1, 0.0, 3, 3.5), "흔들"),
                   (12, 16, ("상체", 0.95, 0.0, 0.0, 0, 3.5), ("넓게", "z1.15", -0.2, 0.0, 0, 4.0), "리빌"),
                   (16, 18, ("상체", 1.05, -0.3, 0.1, 5, 3.5), ("상체", 1.0, -0.3, 0.1, 5, 3.5), "흔들"),
                   (18, 20, ("상체", 1.5, 0.3, 0.05, 0, 4.0), ("상체", 1.05, 0.3, 0.05, 0, 3.5), "느리게"),
                   (20, 22, ("상체", 0.95, 0.2, 0.0, 0, 3.5), ("상체", 0.95, -0.2, 0.0, 0, 3.5), "느리게"),
                   (22, 24, ("상체", 1.0, -0.3, 0.0, -4, 3.5), ("상체", 1.0, 0.3, 0.0, 4, 3.5), "휩"),
                   (24, 28, ("상체", 1.6, -0.3, 0.1, -3, 4.0), ("상체", 1.4, 0.3, 0.1, 3, 4.0), "흔들"),
                   (28, 30, ("상체", 2.4, 0.0, 0.0, 0, 3.5), ("상체", 0.95, 0.0, 0.0, 0, 3.5), "스냅"),
                   (30, 32, ("상체", 1.3, 0.2, -0.3, 4, 4.0), ("상체", 1.15, 0.2, -0.3, 4, 4.0), "느리게"),
                   (32, 37, ("상체", 1.0, 0.0, 0.0, 0, 3.5), ("넓게", None, 0.0, 0.0, 0, 4.0), "리빌")]
            NB0_ = 36
            if "--오르빗컷" in a:                                                      # 오르빗 컷 표 (사용자 2026-12-04 '촬영기법은 다이나믹하게 / 오르빗도 가능하면') — 44마디(눈길 왈츠) 기준
                #   여섯째 칸 = 오르빗(인물 둘레로 카메라가 도는 각도°, 시작→끝, + = 카메라가 왼쪽으로). 17~23마디는 길 끝 건물이 무너지고 솟는 동안 → 넓게(인물+건물)
                SH_ = [(0, 4, ("넓게", "z1.12", 0.0, 0.0, 0, 4.0), ("넓게", "z1.3", 0.0, 0.0, 0, 4.0), "느리게", (-4, 0)),   # z1.0·-7° 는 왼쪽 끝에 사진 바깥(검은 띠)이 보였음
                       (4, 6, ("상체", 2.4, -0.2, 0.0, 4, 3.5), ("상체", 1.0, -0.2, 0.0, 4, 3.5), "스냅", (0, 0)),
                       (6, 8, ("상체", 1.15, -0.25, 0.0, 0, 3.5), ("상체", 1.05, 0.25, 0.0, 0, 3.5), "흔들", (0, 0)),
                       (8, 11, ("상체", 1.6, 0.0, -0.2, 0, 4.0), ("상체", 1.2, 0.0, -0.2, 0, 4.0), "느리게", (-2, 9)),
                       (11, 13, ("상체", 0.95, 0.0, 0.0, -3, 3.5), ("상체", 0.95, 0.1, 0.0, 3, 3.5), "흔들", (9, 9)),
                       (13, 17, ("상체", 1.0, 0.0, 0.0, 0, 3.5), ("넓게", "z1.15", 0.0, 0.0, 0, 4.0), "리빌", (6, -3)),
                       (17, 23, ("넓게", "z1.05", 0.0, 0.05, 0, 4.0), ("넓게", "z1.3", 0.0, 0.05, 0, 4.0), "느리게", (-5, 5)),
                       (23, 25, ("상체", 2.4, 0.0, 0.0, 0, 3.5), ("상체", 0.95, 0.0, 0.0, 0, 3.5), "스냅", (5, 5)),
                       (25, 28, ("상체", 1.35, 0.0, -0.3, 3, 4.0), ("상체", 1.15, 0.0, -0.3, 3, 4.0), "느리게", (-9, 1)),
                       (28, 30, ("상체", 1.0, -0.3, 0.0, -4, 3.5), ("상체", 1.0, 0.3, 0.0, 4, 3.5), "휩", (0, 0)),
                       (30, 33, ("상체", 1.5, 0.2, 0.0, 0, 4.0), ("상체", 1.05, 0.2, 0.0, 0, 3.5), "흔들", (4, 4)),
                       (33, 36, ("상체", 0.95, 0.0, 0.0, 0, 3.5), ("넓게", "z1.1", 0.0, 0.0, 0, 4.0), "리빌", (8, 0)),
                       (36, 38, ("상체", 1.2, 0.0, 0.0, 0, 4.0), ("상체", 1.1, 0.0, 0.0, 0, 4.0), "느리게", (7, -7)),
                       (38, 40, ("상체", 2.4, 0.0, 0.0, 0, 3.5), ("상체", 1.0, 0.0, 0.0, 0, 3.5), "스냅", (-4, -4)),
                       (40, 45, ("상체", 1.0, 0.0, 0.0, 0, 3.5), ("넓게", "z1.12", 0.0, 0.0, 0, 4.0), "리빌", (0, -4))]
                NB0_ = 44
                if BISTRO_CAM is not None or "--광각" in a:                         # 광각 근접 컷 (사용자 2026-12-04 '렌즈를 광각도 사용해줘'): 3D 무대에선 카메라가 다가갈 수 있음 —
                    #   "w렌즈:거리" = 그 렌즈(mm)로 인물에서 그 거리(m)까지 다가가 찍음 → 가까운 인물은 크고 뒤 거리·불빛은 넓게 퍼짐 (낮은 앵글과 함께)
                    SH_[3] = (8, 11, ("상체", "w20:1.5", 0.0, -0.35, 0, 4.0), ("상체", "w20:1.25", 0.0, -0.35, 0, 4.0), "느리게", (-4, 14))
                    SH_[8] = (25, 28, ("상체", "w16:1.35", 0.0, -0.4, 3, 4.0), ("상체", "w16:1.15", 0.0, -0.4, 3, 4.0), "느리게", (-14, 4))
                    SH_[12] = (36, 38, ("상체", "w22:1.7", 0.0, 0.1, 0, 4.0), ("상체", "w22:1.5", 0.0, 0.1, 0, 4.0), "느리게", (12, -12))
            if CODE and len(CODE["코드"]) != NB0_:                                   # 마디 수가 다른 곡(눈길 왈츠 44마디 등): 컷 계획을 곡 길이에 맞춰 늘리고 줄임 (컷은 그대로 마디 경계에서)
                sc_ = len(CODE["코드"]) / float(NB0_)
                SH_ = [(int(round(r_[0] * sc_)), int(round(r_[1] * sc_))) + tuple(r_[2:]) for r_ in SH_]
            t_ = i / FPS; b_ = t_ / BAR_; k_ = 0
            while k_ < len(SH_) - 1 and b_ >= SH_[k_][1]: k_ += 1
            s0_, s1_, A_, B_, mode_ = SH_[k_][:5]; OR_ = SH_[k_][5] if len(SH_[k_]) > 5 else (0, 0); u_ = min(1.0, max(0.0, (b_ - s0_) / (s1_ - s0_)))
            e_ = {"스냅": 1 - (1 - min(1.0, u_ / 0.12)) ** 3, "리빌": _ease(min(1.0, u_ / 0.55)), "휩": _ease(min(1.0, max(0.0, (u_ - 0.45) / 0.12)))}.get(mode_, _ease(u_))
            mx_ = lambda j: A_[j] + (B_[j] - A_[j]) * e_
            rt_ = V((C_["fwd"].y, -C_["fwd"].x, 0)).normalized()
            lc_ = C_["loc"] + rt_ * mx_(2) + V((0, 0, mx_(3)))
            def _pt(nm_):
                if nm_ == "넓게": return C_["loc"] + C_["fwd"] * 7.0
                if nm_ == "상체": return (W("Head") + V((0, 0, 0.12))) * 0.5 + W("Hips") * 0.5   # 머리 꼭대기~엉덩이 가운데
                if nm_ == "가슴": return W("Chest") + V((0, 0, 0.05))
                if nm_ == "얼굴": return W("Head") + V((0, -0.04, 0.09))
                if nm_ == "눈": return (W("eye.L") + W("eye.R")) / 2 if "eye.L" in PB else W("Head") + V((0, -0.08, 0.1))
                if nm_ == "오른손": return W("Hand.R")
                if nm_ == "왼손": return W("Hand.L")
                return W("Chest")
            def _ln(sp_):
                if sp_[1] is None: return L0
                if isinstance(sp_[1], str) and sp_[1][0] == "w": return float(sp_[1][1:].split(":")[0])   # w20:1.5 = 광각 20mm
                if isinstance(sp_[1], str): return L0 * float(sp_[1][1:])                  # z1.35 = 넓은 장면에서 렌즈만 1.35배
                return (_pt(sp_[0]) - lc_).length * 20.25 / sp_[1]
            tg_ = _pt(A_[0]).lerp(_pt(B_[0]), e_); ln_ = math.exp(math.log(_ln(A_)) * (1 - e_) + math.log(_ln(B_)) * e_)
            _wd = lambda sp_: float(sp_[1].split(":")[1]) if isinstance(sp_[1], str) and sp_[1][0] == "w" else None
            if _wd(A_) is not None and _wd(B_) is not None:                           # 광각 컷: 보는 곳에서 정한 거리까지 카메라를 당김 (높이 차이는 그대로)
                dw_ = _wd(A_) + (_wd(B_) - _wd(A_)) * e_; hv_ = V((lc_.x - tg_.x, lc_.y - tg_.y, 0)).normalized()
                lc_ = V((tg_.x, tg_.y, lc_.z)) + hv_ * dw_
            orb_ = math.radians(OR_[0] + (OR_[1] - OR_[0]) * (_ease(u_) if mode_ != "스냅" else e_))
            if abs(orb_) > 1e-4:                                                      # 오르빗: 인물(엉덩이 밑) 둘레로 카메라를 돌림 — 거리는 그대로라 사진 판이 인물을 가리지 않음, 넓은 장면은 보는 곳도 같이 돎
                pv_ = W("Hips"); pv_ = V((pv_.x, pv_.y, 0)); from mathutils import Matrix as _Mx; Rz_ = _Mx.Rotation(-orb_, 3, "Z")
                lc_ = pv_ + Rz_ @ (lc_ - pv_)
                if A_[0] == "넓게" and B_[0] == "넓게": tg_ = pv_ + Rz_ @ (tg_ - pv_)
            if mode_ in ("흔들", "휩", "스냅") or ln_ > 3 * L0:                         # 핸드헬드: 화면 크기에 비례한 작은 흔들림 (긴 렌즈일수록 같은 비율)
                fh_ = (tg_ - lc_).length * 20.25 / ln_; amp_ = fh_ * (0.022 if mode_ == "흔들" else 0.01)
                tg_ = tg_ + V((amp_ * (math.sin(t_ * 1.7) + 0.5 * math.sin(t_ * 4.1 + 1)), 0, amp_ * (math.sin(t_ * 2.3 + 2) + 0.4 * math.sin(t_ * 5.3))))
            ROLL[0] = math.radians(mx_(4))
            apply_cam(lc_, tg_, ln_, mx_(5))
            if "--디버그카메라" in a:
                bpy.context.view_layer.update(); from bpy_extras.object_utils import world_to_camera_view as _w2c
                dg_ = bpy.context.evaluated_depsgraph_get(); d_ = W("Head") - cam.matrix_world.translation; hit_ = sc.ray_cast(dg_, cam.matrix_world.translation, d_.normalized(), distance=d_.length)
                print("  [다이나믹] 컷", k_, mode_, "e", round(e_, 2), "카메라", tuple(round(v, 2) for v in lc_), "보는곳", tuple(round(v, 2) for v in tg_), "렌즈", round(ln_, 1),
                      "머리 화면", tuple(round(v, 2) for v in _w2c(sc, cam, W("Head"))), "가림", hit_[0] and (hit_[4].name, round((hit_[1] - cam.matrix_world.translation).length, 2)), "머리거리", round(d_.length, 2))
            if A_[0] == "넓게" and B_[0] == "넓게": cam.data.dof.use_dof = False      # 넓은 장면은 흐림 없음, 나머지 초점은 얼굴(apply_cam)
            ROLL[0] = 0.0; cam.data.clip_start = 0.05
        if opt("--구도", "") == "합주" and PHOTO is not None:            # 두 사람 따로 찍어 합치는 사진 무대 영상 (사용자 2026-12-03 스팀펑크 합주, 광고 영상): 카메라를 '무대' 좌표로 정해 두 번 찍어도 똑같이
            C_ = PHOTO["CAM"]; sh_ = C_.get("shift", V((0, 0, 0))); DX_ = abs(float(opt("--인물옆", "0.75"))); DY_ = float(opt("--인물앞", "0")); L0 = C_["lens"]
            KEYS_ = [(0.0, 0.0, 1.0, 1.0, 0.0), (5.0, 0.2, 1.05, 1.3, 0.15), (12.0, DX_, 1.3, 2.7, 0.3), (16.5, DX_, 1.3, 2.7, 0.3),   # (초, 보는 곳 x(무대), 높이, 렌즈 배율, 다가감 m)
                     (21.0, -DX_, 1.3, 2.7, 0.3), (31.0, -DX_ * 0.8, 1.25, 2.6, 0.3), (36.0, 0.0, 1.15, 2.0, 0.2), (44.0, 0.1, 1.1, 2.15, 0.2),
                     (48.0, DX_ * 0.6, 1.2, 2.3, 0.25), (float(opt("--초", "54.4")), 0.0, 0.9, 1.0, 0.0)]
            #   곡 B 구간: 아코디언 가락 1~18초 → 넓게에서 4번(아코디언) 가까이 / 기타 가락 18~35초 → 1번(기타) 가까이 / 둘이 함께 35~44초 → 두 사람 (돌거나 많이 다가가면 사진이 늘어나 번졌음 → 렌즈 위주, 다가감 0.3m 까지) / 아코디언 44초~ → 4번 쪽 → 물러나며 넓게 끝
            t_ = i / FPS; k_ = 0
            while k_ < len(KEYS_) - 2 and t_ > KEYS_[k_ + 1][0]: k_ += 1
            ka_, kb_ = KEYS_[k_], KEYS_[k_ + 1]; e_ = _ease((t_ - ka_[0]) / max(kb_[0] - ka_[0], 1e-3)); mix_ = lambda j: ka_[j] + (kb_[j] - ka_[j]) * e_
            tg_ = sh_ + V((mix_(1), DY_, mix_(2))); lc_ = C_["loc"] + C_["fwd"] * mix_(4); ln_ = L0 * mix_(3)
            w_ = _ease((mix_(3) - 1.0) / 0.6); tg_ = (lc_ + C_["fwd"] * 7.0) * (1 - w_) + tg_ * w_   # 넓을 땐 사진 방향 그대로 (사람 쪽으로 숙이면 사진 아래 끝 밖의 검은 곳이 보였음), 렌즈를 당길수록 사람 쪽
            cam.location = lc_; cam.data.lens = ln_; cam.rotation_euler = (tg_ - lc_).to_track_quat("-Z", "Y").to_euler(); cam.data.dof.use_dof = False   # 흐림 없음(초점이 두 번 찍을 때 달라지면 배경이 달라 이음매가 보임)
        if opt("--구도", "") == "영화컷" and PHOTO is not None:            # 일반 영화처럼 컷을 나눠 (사용자 2026-12-03 '일반 영화처럼 촬영', 비 골목 카페 앤틱 이중주 1번 곡)
            #   컷은 곡 마디(1.304초)에 맞춰 바뀜. 카메라는 사진 카메라 자리 근처에서만(앞으로 조금 들어가기·옆으로 조금·높낮이) 움직이고 가까운 장면은 긴 렌즈로 당김 → 사진이 늘어나지 않음
            #   보는 곳·초점은 '무대' 좌표(여자 0,0 · 남자 --벌남자) → 두 사람을 따로 찍어도 같은 화면(가림판으로 합침)
            C_ = PHOTO["CAM"]; sh_ = C_.get("shift", V((0, 0, 0))) + V((0, 0, globals().get("FLOOR", 0.0) if "--앉기" in a else 0.0)); L0 = C_["lens"]
            c0_ = C_["loc"] - sh_; fw_ = V((C_["fwd"].x, C_["fwd"].y, 0)).normalized(); rt_ = V((fw_.y, -fw_.x, 0)); mx_, my_ = (float(v_) for v_ in opt("--벌남자", "-0.8,-0.15").split(","))
            BR_ = 60.0 / 138 * 3                                                         # 한 마디(초)
            P = {"둘": V((mx_ * 0.45, -0.05, 1.0)), "남가슴": V((mx_, my_ - 0.1, 1.12)), "건반": V((mx_ - 0.17, my_ - 0.18, 1.02)), "남얼굴": V((mx_, my_, 1.42)),   # 미리보기: 얼굴이 화면 아래에 걸려 낮춤
                 "여가슴": V((0.0, -0.05, 0.85)), "오른손": V((-0.05, -0.2, 0.74)), "왼손": V((0.32, -0.15, 0.9)), "여얼굴": V((0.0, -0.02, 1.02)), "먼곳": None}
            CUTS = [  # (시작 마디, 끝 마디, 카메라 처음(앞 m, 옆 m, 높이 m), 카메라 끝, 보는 곳 처음, 끝, 렌즈 배율 처음, 끝)
                (0, 4, (0.0, 0.0, 0.0), (0.45, 0.0, -0.05), "먼곳", "먼곳", 1.0, 1.08),              # 1 넓은 골목: 천천히 들어감 (네온 깜빡임)
                (4, 8, (0.3, -0.15, 0.0), (0.45, -0.25, 0.0), "남가슴", "남가슴", 2.4, 2.7),           # 2 아코디언 아저씨 (가락 시작)
                (8, 10, (0.4, -0.3, -0.1), (0.4, -0.15, -0.1), "건반", "건반", 5.0, 5.0),              # 3 건반 위 손가락 (옆으로 미끄러짐)
                (10, 14, (0.35, 0.2, -0.05), (0.45, 0.3, -0.05), "여가슴", "여가슴", 2.6, 2.9),        # 4 기타 치는 여자
                (14, 18, (0.4, 0.25, -0.15), (0.4, 0.25, -0.15), "오른손", "여얼굴", 4.6, 4.2),        # 5 줄 튕기는 손 → 얼굴로 초점 옮김(랙 포커스)
                (18, 22, (0.2, 0.0, -0.55), (0.35, 0.05, -0.5), "둘", "둘", 1.6, 1.75),                # 6 낮은 자리에서 두 사람
                (22, 26, (0.4, -0.2, 0.05), (0.42, -0.2, 0.05), "남얼굴", "남얼굴", 5.0, 5.4),         # 7 아저씨 얼굴 (음악에 빠짐)
                (26, 30, (0.4, 0.25, -0.05), (0.42, 0.25, -0.05), "여얼굴", "여얼굴", 5.0, 5.5),       # 8 여자 얼굴
                (30, 34, (0.3, -0.25, -0.1), (0.3, 0.25, -0.1), "둘", "둘", 2.0, 2.0),                 # 9 두 사람을 옆으로 훑음 (트래킹)
                (34, 37, (0.4, 0.3, -0.05), (0.4, 0.3, -0.05), "왼손", "왼손", 5.0, 5.2),              # 10 코드 잡는 왼손
                (37, 40, (0.4, -0.25, 0.0), (0.4, -0.3, 0.0), "건반", "남얼굴", 3.2, 3.2),            # 11 건반에서 얼굴로 올려다봄 (틸트)
                (40, 46, (0.35, 0.0, -0.05), (0.0, 0.0, 0.25), "둘", "먼곳", 1.9, 1.0)]               # 12 물러나며 올라가 넓은 골목으로 (끝)
            t_ = i / FPS; b_ = t_ / BR_; k_ = 0
            while k_ < len(CUTS) - 1 and b_ >= CUTS[k_][1]: k_ += 1
            cu_ = CUTS[k_]; u_ = min(1.0, max(0.0, (b_ - cu_[0]) / (cu_[1] - cu_[0]))); e_ = _ease(u_) if k_ in (10, 11) else u_ * 0.35 + _ease(u_) * 0.65   # 대부분 고르게(영화 달리), 틸트·마지막은 부드럽게
            cp_ = lambda q: c0_ + fw_ * q[0] + rt_ * q[1] + V((0, 0, q[2]))
            lc_ = cp_(cu_[2]) * (1 - e_) + cp_(cu_[3]) * e_
            def tgt(nm_, l_): return l_ + C_["fwd"] * 7.0 if P[nm_] is None else P[nm_]
            ta_, tb_ = tgt(cu_[4], cp_(cu_[2])), tgt(cu_[5], cp_(cu_[3])); tg_ = ta_ * (1 - e_) + tb_ * e_
            ln_ = L0 * (cu_[6] * (1 - e_) + cu_[7] * e_)
            cam.location = lc_ + sh_; cam.data.lens = ln_; cam.rotation_euler = (tg_ + sh_ - (lc_ + sh_)).to_track_quat("-Z", "Y").to_euler()
            fcs_ = cu_[5] if (cu_[4] != cu_[5] and u_ > 0.45) else cu_[4]                # 랙 포커스: 가운데쯤 초점이 넘어감
            if P[fcs_] is not None:
                fu_ = _ease((u_ - 0.35) / 0.3) if cu_[4] != cu_[5] else 1.0; fa_ = P[cu_[4]] if P[cu_[4]] is not None else tg_; fb_ = P[cu_[5]] if P[cu_[5]] is not None else tg_
                cam.data.dof.use_dof = True; cam.data.dof.focus_distance = ((fa_ * (1 - fu_) + fb_ * fu_) - lc_).length; cam.data.dof.aperture_fstop = 2.8 if ln_ > L0 * 3 else 5.6
            else: cam.data.dof.use_dof = False
        if opt("--구도", "") == "벌" and PHOTO is not None:              # 벌의 눈으로 날며 찍기 (사용자 2026-12-03 '벌(bee)의 1인칭 시점으로 날아다니며 촬영', 16:9 유지)
            #   카메라 길은 '무대' 좌표(여자 = 0,0 · 남자 = --벌남자 x,y)로 정해 두 사람을 따로 찍어도 똑같이 → 가림판으로 합침. 사진 카메라 자리 앞쪽으로만 파고듦(옆·뒤로 돌면 사진이 늘어남)
            #   벌다움: 낮게 붕붕 떠 있음(초당 7~9번 1~2cm 떨림), 몸이 기울며 돎(롤), 다음 자리로는 휙(빠른 출발·멈춤), 넓은 렌즈, 가까운 것에 초점(얕은 흐림)
            C_ = PHOTO["CAM"]; sh_ = C_.get("shift", V((0, 0, 0))) + V((0, 0, globals().get("FLOOR", 0.0) if "--앉기" in a else 0.0)); L0 = C_["lens"]
            c0_ = C_["loc"] - sh_; mx_, my_ = (float(v_) for v_ in opt("--벌남자", "-0.8,-0.15").split(","))
            T_ = float(opt("--초", "15")); tt_ = (i / FPS) * 15.0 / T_                      # 15초 길을 --초 에 맞춰 늘림
            BK_ = [  # (초, 벌 자리 x·y·z(땅 위), 보는 곳 x·y·z, 렌즈 배율) — 가까이선 사진 방향(앞)을 똑바로 봄: 옆으로 돌아보면 뒤 사진이 늘어나 번졌음 (미리보기 1차)
                (0.0, (c0_.x * 0.6 + mx_ * 0.2, c0_.y + 1.2, 0.55), (mx_ * 0.4, 0.0, 0.9), 1.0),      # 화분 높이에 떠서 두 사람을 멀리
                (2.6, (mx_ * 0.5, c0_.y + 2.6, 0.22), (mx_ * 0.6, my_, 0.5), 1.0),                    # 젖은 돌바닥을 스치듯 낮게
                (5.2, (mx_ + 0.04, my_ - 0.8, 1.12), (mx_ + 0.04, my_ + 2.0, 1.12), 1.0),             # 아코디언 건반 앞으로 휙
                (7.4, (mx_ + 0.08, my_ - 0.65, 0.78), (mx_ + 0.06, my_ + 2.0, 1.35), 1.0),            # 아래에서 올려다보는 바람통
                (9.6, (0.04, -0.72, 0.84), (0.04, 2.0, 0.8), 1.0),                                    # 기타 울림통 앞으로
                (12.0, (0.0, -0.85, 1.0), (0.0, 2.0, 0.98), 1.0),                                     # 떠올라 연주하는 얼굴 (앉은 얼굴 높이 — 1.22 는 얼굴이 화면 아래에 걸렸음)
                (15.0, (c0_.x * 0.5 + mx_ * 0.2, c0_.y + 1.6, 1.0), (mx_ * 0.4, 0.0, 0.95), 1.0)]     # 뒤로 물러나 두 사람
            k_ = 0
            while k_ < len(BK_) - 2 and tt_ > BK_[k_ + 1][0]: k_ += 1
            ka_, kb_ = BK_[k_], BK_[k_ + 1]; u_ = min(1.0, max(0.0, (tt_ - ka_[0]) / (kb_[0] - ka_[0])))
            e_ = _ease(min(1.0, u_ * 1.6)) if k_ not in (0,) else _ease(u_)       # 휙 날아가 일찍 멈추고 남은 시간엔 그 자리에서 맴돎
            P_ = V(ka_[1]) * (1 - e_) + V(kb_[1]) * e_; Q_ = V(ka_[2]) * (1 - e_) + V(kb_[2]) * e_; z_ = ka_[3] * (1 - e_) + kb_[3] * e_
            P_ += V((0, 0, 0.12 * math.sin(math.pi * e_))) if (kb_[1][2] - ka_[1][2]) > -0.2 else V((0, 0, 0))   # 옮길 때 살짝 떠올랐다 내려앉음
            tq_ = i / FPS; hz_ = float(opt("--벌떨림", "1.0"))
            P_ += V((0.012 * math.sin(2 * math.pi * 7.3 * tq_) + 0.008 * math.sin(2 * math.pi * 3.1 * tq_ + 1.0), 0.006 * math.sin(2 * math.pi * 5.7 * tq_ + 2.0),
                      0.015 * math.sin(2 * math.pi * 8.9 * tq_ + 0.5) + 0.01 * math.sin(2 * math.pi * 1.3 * tq_))) * hz_
            Q_ += V((0.02 * math.sin(2 * math.pi * 0.7 * tq_), 0, 0.015 * math.sin(2 * math.pi * 0.9 * tq_ + 1)))
            vel_ = (V(kb_[1]) - V(ka_[1])) * (6 * u_ * (1 - u_))                                  # 옆으로 날 때 그쪽으로 기울임
            ROLL[0] = math.radians(max(-18.0, min(18.0, -vel_.x * 9.0)) + 4.0 * math.sin(2 * math.pi * 0.8 * tq_)) * hz_
            lc_ = P_ + sh_; tg_ = Q_ + sh_; ln_ = L0 * z_
            apply_cam(lc_, tg_, ln_, float(opt("--조리개", "4.0"))); ROLL[0] = 0.0
            fd_ = min((P_ - V((mx_, my_, P_.z))).length, (P_ - V((0.0, 0.0, P_.z))).length) - 0.12      # 가까운 사람(악기 앞면)에 초점
            cam.data.dof.focus_distance = max(0.25, fd_); cam.data.dof.aperture_fstop = 1.8 if fd_ < 1.2 else 4.0   # 가까이선 벌 눈처럼 얕은 흐림 → 뒤 사진의 늘어남도 가려짐
        if opt("--구도", "") == "영화": l_, t_, ln_, fs_ = film_cam(i / FPS); fo_ = off_ if (l_ - t_).length < 2.2 else offc_; apply_cam(l_ + fo_, t_ + fo_, ln_, fs_)   # 가까운 샷은 인물을 그대로 따라감(걸어오는 인물에 카메라가 묻혔음), 먼 샷만 덜 따라가 걸음이 보이게
        if ORBIT:                                                    # 카메라가 인물 둘레를 한 바퀴 (앞에서 시작해 인물 왼쪽으로 돌아감)
            ARC = float(opt("--오르빗각", "120"))                        # 360 = 한 바퀴. 그보다 작으면 앞쪽에서 ±각/2 만큼 천천히 오감(노래하는 얼굴이 늘 보이게, 사용자 2026-11-29)
            an = 2 * math.pi * i / N if ARC >= 360 else math.radians(ARC / 2) * math.sin(2 * math.pi * i / N)
            an += math.radians(float(opt("--오르빗중심", "0")))                 # 가운데 각도 (45 = 인물 왼쪽 앞)
            cam.location = (3.4 * math.sin(an), -3.4 * math.cos(an), 1.35)
            cam.rotation_euler = (V((0, 0, 0.98)) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.location += offc_
        if not ORBIT and opt("--구도", "") not in ("영화", "상체", "오르빗드론", "사진무빙", "합주", "벌", "영화컷", "다이나믹", "사진근접", "무대컷", "손가락흐름", "통안"): cam.location = CAMB + offc_
        if "--카메라이동" in a and not ORBIT and opt("--구도", "") not in ("영화", "상체", "오르빗드론", "손", "사진무빙", "합주", "벌", "영화컷", "다이나믹", "사진근접", "무대컷"):   # 광고처럼 다가가기·물러나기 (사용자 2026-11-30 '촬영 기법은 광고처럼 다이나믹')
            for seg_ in opt("--카메라이동", "").split(","):                  #   "시작초-끝초:거리1>거리2" 여럿 (거리 = 카메라뒤 m), 구간 안에서 부드럽게(smoothstep)
                tr_, dd_ = seg_.split(":"); t0_, t1_ = (float(x_) for x_ in tr_.split("-")); d0_, d1_ = (float(x_) for x_ in dd_.split(">"))
                if t0_ <= i / FPS <= t1_:
                    u_ = (i / FPS - t0_) / max(t1_ - t0_, 1e-3); u_ = u_ * u_ * (3 - 2 * u_); cam.location.y = -(d0_ + (d1_ - d0_) * u_)
        if FLOOR_BL[0]:                                                     # 카메라가 높을수록 발밑 풀 조각 자리를 넓힘 (드론 높이에서 비춘 바닥이 소용돌이처럼 보였음)
            bl_, rn_ = FLOOR_BL[0]; rr_ = rn_ + max(0.0, cam.location.z - 1.6) * 4.5
            bl_.inputs["From Min"].default_value = rr_ * 0.35; bl_.inputs["From Max"].default_value = rr_ * 1.2
        for lf_ in LEAVES:                                                  # 카메라 바로 앞(0.9m 안)을 지나는 낙엽은 숨김 — 얼굴 위에 큰 점처럼 보였음 (나눠 찍은 세션 검수 2026-11-30)
            p_ = V(lf_[0].location); c_ = cam.location; h_ = W("Head") + V((0, 0, 0.05)); d_ = h_ - c_; u_ = max(0.0, min(1.0, (p_ - c_).dot(d_) / d_.length_squared))
            if (p_ - (c_ + d_ * u_)).length < float(opt("--낙엽거리", "0.3")) or (p_ - c_).length < 0.9: lf_[0].hide_render = True   # 카메라와 얼굴 사이를 지나는 잎도 숨김
        if opt("--구도", "") == "무대컷":       # 3D 무대 두 사람 합주, 광고처럼 움직이는 카메라 (사용자 2026-12-05 산 미겔 '합주영상' · '다이나믹 영상촬영, 광고처럼'): --컷표 json 의 컷마다
            #   카메라·보는곳·렌즈가 시작값 → 끝값(카메라2·보는곳2·렌즈2)으로 부드럽게 흐름(오르빗·다가감·물러남·옆으로 훑기), 스냅(컷 시작에 순간 당김)·흔들(핸드헬드)·롤(기울임). 좌표는 무대 가운데 기준(두 사람 x=∓인물옆) →
            #   한 사람은 무대째(전체), 다른 사람은 --사람만(무대는 카메라에 안 보이고 빛·그림자만, 바닥은 그림자만 받음, 투명 PNG)으로 찍어 실사3D/무대컷_합치기.py 로 얹음
            if "_CUTS" not in globals(): globals()["_CUTS"] = _json.load(open(opt("--컷표", ""), encoding="utf-8"))["컷"]
            t_ = i / FPS; k_ = next((j_ for j_, x_ in enumerate(_CUTS) if t_ < x_["끝초"]), len(_CUTS) - 1); c_ = _CUTS[k_]; t0_ = _CUTS[k_ - 1]["끝초"] if k_ else 0.0
            u_ = min(1.0, max(0.0, (t_ - t0_) / max(1e-6, c_["끝초"] - t0_))); fl_ = c_.get("흐름", "부드럽게")
            e_ = {"부드럽게": u_ * u_ * (3 - 2 * u_), "고르게": u_, "가속": u_ ** 2.2, "감속": 1 - (1 - u_) ** 2.2}.get(fl_, u_ ** 6 / (u_ ** 6 + (1 - u_) ** 6))   # 가속 = 점점 빨라짐(급상승·돌진), 감속 = 빨리 와서 멈춤(호버로 이어짐)   # 휩 = 가운데서 휙
            if "--컷인물" in a and str(c_.get("인물", "")) != opt("--컷인물", ""): continue      # 따로 선 두 사람을 컷이 번갈아 보여 줌 (사용자 2026-12-05 '따로 배치'): 내 컷이 아닌 장은 건너뜀
            sh_ = V((-float(opt("--인물옆", "0")), 0, 0)); c_.setdefault("카메라", c_["경로"][0] if "경로" in c_ else [0, -3, 1.3]); l_ = V(c_["카메라"]).lerp(V(c_.get("카메라2", c_["카메라"])), e_); g_ = V(c_["보는곳"]).lerp(V(c_.get("보는곳2", c_["보는곳"])), e_)
            if "오르빗" in c_:                                               # 보는 곳 둘레로 도는 각도(도): 시작 자리에서 e_ 만큼 돌아감
                q_ = mathutils.Quaternion(V((0, 0, 1)), math.radians(c_["오르빗"]) * e_); l_ = g_ + q_ @ (V(c_["카메라"]).lerp(V(c_.get("카메라2", c_["카메라"])), e_) - V(c_["보는곳"]))   # 카메라2 = 돌면서 높이·거리도 바뀜(바닥→위로 오르빗 상승)
            rl_ = 0.0
            if "경로" in c_:                                                # FPV 드론 (사용자 2026-12-06 'fpv 드론샷 포함 다이나믹하게 저공 고공 순간이동 후 호버링'): 카메라가 여러 점을 곡선으로 이으며 날아감
                P_ = [V(p_) for p_ in c_["경로"]]
                def _cr(e):
                    x_ = min(max(e, 0.0), 1.0) * (len(P_) - 1); k = min(int(x_), len(P_) - 2); f = x_ - k
                    p0, p1, p2, p3 = P_[max(k - 1, 0)], P_[k], P_[k + 1], P_[min(k + 2, len(P_) - 1)]
                    return 0.5 * ((2 * p1) + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (-p0 + 3 * p1 - 3 * p2 + p3) * f ** 3)
                l_ = _cr(e_)
                if c_.get("뱅크"):                                            # 방향을 틀 때 드론처럼 기울어짐: 앞뒤 순간의 진행 방향(수평) 차이만큼
                    d1_, d2_ = _cr(e_) - _cr(e_ - 0.04), _cr(e_ + 0.04) - _cr(e_)
                    if d1_.xy.length > 1e-4 and d2_.xy.length > 1e-4:
                        yw_ = math.atan2(d1_.x * d2_.y - d1_.y * d2_.x, d1_.x * d2_.x + d1_.y * d2_.y)
                        rl_ = float(c_["뱅크"]) * max(-1.0, min(1.0, yw_ / 0.25))
            ln_ = c_["렌즈"] + (c_.get("렌즈2", c_["렌즈"]) - c_["렌즈"]) * e_
            if c_.get("호버"):                                               # 호버링: 공중에 떠서 천천히 일렁임(위치·기울기)
                hv_ = float(c_["호버"]); l_ = l_ + V((hv_ * math.sin(0.9 * t_ + 0.4), hv_ * 0.6 * math.sin(1.3 * t_ + 1.7), hv_ * 0.8 * math.sin(0.7 * t_ + 1.0)))
                rl_ += hv_ * 25 * math.sin(0.8 * t_ + 0.3)
            if c_.get("스냅"): ln_ *= 1.0 + (float(c_["스냅"]) - 1.0) * max(0.0, 1 - (t_ - t0_) / 0.3) ** 2
            hh_ = float(c_.get("흔들", 0.3)) * (l_ - g_).length * 0.004        # 손으로 든 듯한 아주 작은 흔들림
            g_ = g_ + V((hh_ * (math.sin(t_ * 2.3) + 0.5 * math.sin(t_ * 5.1 + 1)), 0, hh_ * (math.sin(t_ * 1.9 + 2) + 0.5 * math.sin(t_ * 4.3))))
            ROLL[0] = math.radians(c_.get("롤", 0.0)) * (1 - 2 * e_ if c_.get("롤흐름") else 1.0) + math.radians(rl_)
            apply_cam(l_ + sh_, g_ + sh_, ln_, c_.get("조리개", 4.0)); cam.data.dof.focus_distance = (g_ - l_).length
            if "손가락흐름" in c_: ROLL[0] = 0.0; macro_cam(e_, c_["손가락흐름"] if isinstance(c_["손가락흐름"], dict) else {})   # 컷표에서 손가락 매크로·통 안 카메라 (2026-12-06)
            if "통안" in c_: ROLL[0] = 0.0; inside_cam(e_, c_["통안"] if isinstance(c_["통안"], dict) else {})
            if "역광등" in c_ or "_CUTBL" in globals():                       # 컷에만 켜는 노을 역광 (사용자 2026-12-06 '연주자 등 뒤에서 실루엣 역광') — 인물 앞 마당 쪽 낮은 곳에서 인물·카메라 쪽으로
                if "_CUTBL" not in globals():
                    globals()["_CUTBL"] = bpy.data.objects.new("컷역광", bpy.data.lights.new("컷역광", "SPOT")); sc.collection.objects.link(_CUTBL)
                    _CUTBL.data.spot_size = math.radians(40); _CUTBL.data.spot_blend = 0.5; _CUTBL.data.shadow_soft_size = 0.08; _CUTBL.data.color = (1.0, 0.55, 0.26)
                if "역광등" in c_:
                    bl_ = c_["역광등"]; _CUTBL.location = V(bl_["자리"]) + sh_; _CUTBL.data.energy = float(bl_.get("세기", 2500)); _CUTBL.data.spot_size = math.radians(float(bl_.get("각도", 40)))
                    _CUTBL.rotation_euler = (V(bl_.get("봄", [0, 0, 1.2])) + sh_ - _CUTBL.location).to_track_quat("-Z", "Y").to_euler()
                else: _CUTBL.data.energy = 0.0
            if DUST is not None: DUST["o"].hide_render = c_.get("먼지", True) is False      # 반짝이는 먼지는 뒤가 짙은 샷에서만 (사용자 2026-12-06 '배경이 짙은색이 아니면 패쓰') — 컷표 "먼지": false
            if "기타길" in c_: ROLL[0] = 0.0; guitar_cam(e_, c_["기타길"], V(c_.get("카메라2", c_["카메라"])) + sh_, V(c_.get("보는곳2", c_["보는곳"])) + sh_, c_.get("렌즈2", c_["렌즈"]))
        if "--사람만" in a and "_SOLO" not in globals():
            globals()["_SOLO"] = 1; sc.render.film_transparent = True; sc.render.image_settings.color_mode = "RGBA"; r_ = bpy.data.objects.get("산미겔")
            for o_ in (r_.children if r_ else []):
                if o_.name == r_.get("바닥", ""): o_.is_shadow_catcher = True
                else: o_.visible_camera = False
        if "--빈무대" in a:
            keep_ = set(id(o_) for o_ in list(objs) + list(parts) + list(globals().get("APARTS", [])))
            for o_ in sc.objects:
                if id(o_) in keep_ or "끈" in o_.name: o_.hide_render = True
        if "--사람숨김" in a and PHOTO is not None:                     # 사진 무대: 사람·악기·끈만 숨김 (사진 판·떠 있는 공·발밑 그늘은 그대로) — 한 사람 가장자리 어울림용 빈 무대 (사용자 2026-12-04)
            keep_ = set(id(o_) for o_ in list(objs) + list(parts) + list(globals().get("APARTS", [])))
            for o_ in sc.objects:
                if id(o_) in keep_ or "끈" in o_.name: o_.hide_render = True
        elif "--사람숨김" in a:                                         # 빈 무대(사람·기타 없이) — 두 사람 합치기용 바탕: 합친 그림 = A + (B − B빈무대)
            for o_ in sc.objects:
                if o_.type in ("LIGHT", "CAMERA") or o_.name.startswith(("배경막", "Plane", "안개", "그림벽")): continue
                o_.hide_render = True
        if "--카메라옆" in a: cam.location.x += float(opt("--카메라옆", "0"))   # 두 사람 합주(사용자 2026-11-30 '여자아나운서 1·2 기타 합주'): 사람마다 따로 찍고 카메라만 옆으로(방향은 그대로) → 합치면 나란히 선 모습
        if "--카메라표" in a:                                           # 컷마다 카메라(움직임 포함) — CAMTAB_AT
            v7_ = CAMTAB_AT(opt("--카메라표", ""), i); cam.location = V(v7_[:3])
            cam.rotation_euler = (V(v7_[3:6]) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = v7_[6]
        elif "--고정카메라" in a:                                         # 카메라를 이 자리에 고정: x,y,z,보는x,보는y,보는z[,렌즈] (사용자 2026-12-16 '기타 연주도 옆에' — 야외_오르빗 춤과 같은 카메라로 찍어 겹침)
            v7_ = [float(q) for q in opt("--고정카메라", "").split(",")]; cam.location = V(v7_[:3])
            cam.rotation_euler = (V(v7_[3:6]) - cam.location).to_track_quat("-Z", "Y").to_euler()
            if len(v7_) > 6: cam.data.lens = v7_[6]
        if "--조리개" in a and opt("--구도", "") not in ("오르빗드론", "상체", "영화"):   # 망원·밝은 조리개로 배경 흐림 (사용자 2026-11-30 '렌즈 85mm f1.8 배경 아웃포커싱'): 초점은 인물 얼굴 깊이
            cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = float(opt("--조리개", "1.8"))
            cam.data.dof.focus_distance = abs((W("Head") - cam.location).dot(cam.matrix_world.to_3x3() @ V((0, 0, -1))))
        if "--손끝재기" in a: continue                                  # 숫자만 재고 그림은 안 찍음
        if "--손확인캠" in a:                                           # 확인용: 오른손 손끝을 기타 기준 방향에서 가까이 (위 = 앞판 위에서 내려다봄, 옆 = 1번 줄 쪽에서, 앞 = 브리지 쪽에서 줄 따라)
            hc_ = G.matrix_world.inverted() @ ((W("Index3.R") + W("Ring3.R")) / 2); hc_.z = ZT + 0.0125
            dv_ = {"위": V((0.0, 0.0, 0.30)), "옆": V((0.0, -0.30, 0.03)), "앞": V((-0.30, 0.0, 0.03))}[opt("--손확인캠", "위")]
            cam.location = G.matrix_world @ (hc_ + dv_); tg_ = G.matrix_world @ hc_
            cam.rotation_euler = (tg_ - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 60; cam.data.dof.use_dof = False
        sc.render.filepath = os.path.join(os.path.abspath(folder), f"f{i:04d}.png"); bpy.ops.render.render(write_still=True)
        if "--가림판" in a and "--사람숨김" not in a:
            # 사람·악기만의 실루엣(가림판) m####.png 도 찍음 (사용자 2026-11-30 '1번 다리가 배경에 의해 잘리듯 보임' — 빈 무대와의 차이로 찾으면 배경과 색이 비슷한 다리가 빠졌음)
            #   사람·악기·끈 말고는 모두 숨기고, 빈 곳은 투명, 1샘플 → 알파 = 사람 모양
            keep_ = set(id(o_) for o_ in list(objs) + list(parts) + list(globals().get("APARTS", [])))
            hid_ = [o_ for o_ in sc.objects if o_.type in ("MESH", "CURVE", "SURFACE", "META", "FONT", "VOLUME", "POINTCLOUD", "CURVES") and id(o_) not in keep_ and not o_.hide_render and not any(k_ in o_.name for k_ in ("끈",))]
            for o_ in hid_: o_.hide_render = True
            sp0, dn0, ft0 = sc.cycles.samples, sc.cycles.use_denoising, sc.render.film_transparent; sc.cycles.samples = 1; sc.cycles.use_denoising = False; sc.render.film_transparent = True
            sc.render.filepath = os.path.join(os.path.abspath(folder), f"m{i:04d}.png"); bpy.ops.render.render(write_still=True)
            for o_ in hid_: o_.hide_render = False
            sc.cycles.samples, sc.cycles.use_denoising, sc.render.film_transparent = sp0, dn0, ft0
        if "--카메라옆" in a: cam.location.x -= float(opt("--카메라옆", "0"))
        if i % 12 == 0: print("찍음", i, "/", N, flush=True)
    SHOTS = []
if "--입장면초" in a or "--심취" in a:                             # 정지 샷에서 그 초의 손·입 모양으로 (확인용)
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="POSE"); hands(float(opt("--입장면초", "0"))); face(float(opt("--입장면초", "0"))); bpy.ops.object.mode_set(mode="OBJECT"); bpy.context.view_layer.update()
bg(float(opt("--입장면초", "0")))
OFF_ = V((0, 0, 0))
if "--꼬기단계" in a and not SIT:
    # 앉은 자세 단계 시험 (사용자 2026-11-29 '서서 다리를 꼬는 것을 먼저 테스트하고 서서히 무릎을 굽히는 자세를 점검'):
    #   s=0 서서 오른 다리를 왼 다리 앞으로 엇갈려 딛음 → s=1 앉은 높이(엉덩관절이 --앉은높이 m 내려감)에서 오른 무릎이 왼 무릎 위로 올라간 꼰 자세. 사이는 고르게 이음
    #   두 다리는 발목 목표 + 무릎 방향으로 두 마디 IK, 기타는 숨김(다리만 봄)
    #   s 에 따라 허벅지가 앞으로 들리고(수직에서 --허벅지각 70°·s) 무릎이 굽음(--무릎각 75°·s, 사용자 '70~80도 정도 꺾이면 맞는 의자에 앉히면 되겠어')
    #   뼈를 각도로 직접 놓은 뒤 왼발이 땅에 닿게 몸 전체를 내림 → 엉덩이 아래 높이에 둥근 연주용 의자
    s_ = float(opt("--꼬기단계", "0")); AL = math.radians(float(opt("--허벅지각", "70")) * s_); TK = math.radians(float(opt("--무릎각", "75")) * s_)
    GUIT = "--기타숨김" not in a
    for o in sc.objects:
        if (not GUIT and (o.name in ("기타", "가죽끈") or (o.parent is not None and o.parent.name in ("기타", "헤드축")))) or (GUIT and o.name == "가죽끈"): o.hide_render = True   # 앉으면 끈은 뺌
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="POSE")
    zL0 = W("Foot.L").z
    aim("UpperLeg.L", "LowerLeg.L", V((0.06 * math.sin(AL), -math.sin(AL), -math.cos(AL)))); bpy.context.view_layer.update()
    aim("LowerLeg.L", "Foot.L", V((0.0, -math.sin(AL - TK), -math.cos(AL - TK)))); bpy.context.view_layer.update()
    # 오른 다리: 서서는 왼발 앞쪽으로 엇갈려 딛고, 앉을수록 오른 무릎이 왼 무릎 위로(--꼬기높이 m) 올라가 감싸듯 넘어감
    kL = W("LowerLeg.L"); hR = W("UpperLeg.R"); lt = (W("LowerLeg.R") - hR).length
    STRAIGHT = opt("--앉기모양", "꼬기") == "바로"
    if STRAIGHT:
        # 다리 꼬지 않기 (사용자 2026-11-30 '다리를 꼬지 않고 테스트하면 어때?'): 두 무릎을 조금 벌리고, 오른발은 의자 발받침 고리에 올려 오른 허벅지가 살짝 올라감(기타를 받침)
        ALR = AL + math.radians(float(opt("--오른허벅지더", "8")) * s_); TKR = TK + math.radians(float(opt("--오른무릎더", "25")) * s_)
        SPR = float(opt("--무릎벌림비", "0.10")); SLT = float(opt("--다리기울기", "0"))       # 다리기울기: 두 다리를 함께 한쪽(+ = 인물 왼쪽)으로 비스듬히 모음 (사용자 2026-11-30 '다리는 다소곳이 모으는 게')
        aim("UpperLeg.R", "LowerLeg.R", V((-SPR * math.sin(ALR) + SLT, -math.sin(ALR), -math.cos(ALR)))); bpy.context.view_layer.update()
        aim("LowerLeg.R", "Foot.R", V((-0.02 + 1.6 * SLT, -math.sin(ALR - TKR), -math.cos(ALR - TKR)))); bpy.context.view_layer.update()
        aim("UpperLeg.L", "LowerLeg.L", V((SPR * math.sin(AL) + SLT, -math.sin(AL), -math.cos(AL)))); bpy.context.view_layer.update()
        aim("LowerLeg.L", "Foot.L", V((0.02 + 1.6 * SLT, -math.sin(AL - TK), -math.cos(AL - TK)))); bpy.context.view_layer.update()
    if not STRAIGHT:
        kR_stand = hR + V((0.06, -0.06, -1.0)).normalized() * lt
        kR_sit = kL + V((float(opt("--꼬기옆", "0.02")), -0.03, float(opt("--꼬기높이", "0.15"))))
        kR = kR_stand.lerp(kR_sit, s_); aim("UpperLeg.R", "LowerLeg.R", kR - hR); bpy.context.view_layer.update()
        sh = V((0.04 + 0.26 * s_, -math.sin(AL - TK) - 0.35 * s_, -math.cos(AL - TK))); aim("LowerLeg.R", "Foot.R", sh); bpy.context.view_layer.update()
    for sd in "LR":                                                             # 발은 땅과 나란히(앉으면 오른발은 발끝을 살짝 내림)
        pass
    drop = W("Foot.L").z - zL0
    pb = PB["Hips"]; pb.matrix = mathutils.Matrix.Translation(MWi.to_3x3() @ V((0, 0, -drop))) @ pb.matrix; bpy.context.view_layer.update()
    hipz = (W("UpperLeg.L").z + W("UpperLeg.R").z) / 2
    print(f"  꼬기 단계 {s_}: 몸 {drop:.2f}m 내림, 엉덩관절 높이 {hipz:.2f}m, 무릎 L {math.degrees((W('LowerLeg.L') - W('UpperLeg.L')).angle(W('Foot.L') - W('LowerLeg.L'))):.0f}° R {math.degrees((W('LowerLeg.R') - W('UpperLeg.R')).angle(W('Foot.R') - W('LowerLeg.R'))):.0f}°")
    if s_ > 0.3 and opt("--의자", "1") == "통나무":
        # 낮은 통나무 (사용자 2026-11-30 '낮은 통나무에 앉아 다리는 엇갈리게'): 옆으로 누운 둥근 통나무(나무껍질), 양 끝은 나이테, 윗면 = 엉덩이 아래, 엉덩이 조금 뒤
        bpy.ops.object.mode_set(mode="OBJECT")
        SEATZ = hipz - float(opt("--엉덩이두께", "0.08")); RL = float(opt("--통나무반지름", "0.17")); cy = (W("UpperLeg.L").y + W("UpperLeg.R").y) / 2 + float(opt("--통나무뒤", "0.06"))
        bark = bpy.data.materials.new("나무껍질"); bark.use_nodes = True; nt_b = bark.node_tree; bb = nt_b.nodes["Principled BSDF"]
        tcb = nt_b.nodes.new("ShaderNodeTexCoord"); mpb = nt_b.nodes.new("ShaderNodeMapping"); mpb.inputs["Scale"].default_value = (2.5, 14, 14)
        nzb = nt_b.nodes.new("ShaderNodeTexNoise"); nzb.inputs["Scale"].default_value = 3.0; nzb.inputs["Detail"].default_value = 8.0
        crb = nt_b.nodes.new("ShaderNodeValToRGB"); crb.color_ramp.elements[0].color = (0.012, 0.008, 0.005, 1); crb.color_ramp.elements[1].color = (0.075, 0.048, 0.03, 1)
        bmp = nt_b.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value = 0.8
        for o_, i_ in ((tcb.outputs["Object"], mpb.inputs["Vector"]), (mpb.outputs["Vector"], nzb.inputs["Vector"]), (nzb.outputs["Fac"], crb.inputs["Fac"]),
                       (crb.outputs["Color"], bb.inputs["Base Color"]), (nzb.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bb.inputs["Normal"])): nt_b.links.new(o_, i_)
        bb.inputs["Roughness"].default_value = 0.85
        ring = bpy.data.materials.new("나이테"); ring.use_nodes = True; nt_r = ring.node_tree; br = nt_r.nodes["Principled BSDF"]
        tcr = nt_r.nodes.new("ShaderNodeTexCoord"); sw_ = nt_r.nodes.new("ShaderNodeMapping"); sw_.inputs["Rotation"].default_value = (0, math.pi / 2, 0)
        wv = nt_r.nodes.new("ShaderNodeTexWave"); wv.wave_type = "RINGS"; wv.inputs["Scale"].default_value = 9.0; wv.inputs["Distortion"].default_value = 3.0; wv.inputs["Detail"].default_value = 4.0
        crr = nt_r.nodes.new("ShaderNodeValToRGB"); crr.color_ramp.elements[0].color = (0.30, 0.18, 0.09, 1); crr.color_ramp.elements[1].color = (0.55, 0.38, 0.22, 1)
        for o_, i_ in ((tcr.outputs["Object"], sw_.inputs["Vector"]), (sw_.outputs["Vector"], wv.inputs["Vector"]), (wv.outputs["Fac"], crr.inputs["Fac"]), (crr.outputs["Color"], br.inputs["Base Color"])): nt_r.links.new(o_, i_)
        br.inputs["Roughness"].default_value = 0.7
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=RL, depth=float(opt("--통나무길이", "1.5")), location=(0.05, cy, SEATZ - RL), rotation=(0, math.pi / 2, 0)); lg = bpy.context.object; lg.name = "통나무"
        for v in lg.data.vertices:                                              # 울퉁불퉁하게
            an_ = math.atan2(v.co.y, v.co.x); k_ = 1 + 0.04 * math.sin(6 * an_ + 0.7 * v.co.z * 8) + 0.03 * math.sin(13 * an_)
            v.co.x *= k_; v.co.y *= k_
        lg.data.materials.append(bark); lg.data.materials.append(ring)
        for pl_ in lg.data.polygons:
            if abs(pl_.normal.z) > 0.9: pl_.material_index = 1                  # 잘린 양 끝 = 나이테 (눕히기 전 위·아래 면)
        bpy.ops.object.shade_smooth()
        print(f"  통나무: 윗면 높이 {SEATZ:.2f}m")
    if s_ > 0.3 and opt("--의자", "1") == "그루터기":
        # 나무 그루터기 (사용자 2026-11-30 '나무 그루터기에 걸쳐 앉아 연주하는 장면'): 직접 만든 그루터기 — 울퉁불퉁한 둥근 몸통(나무껍질: 짙은 갈색 + 세로 결 + 굴곡),
        #   윗면은 잘린 나이테(밝은 나무색 + 동심원), 아래는 땅으로 퍼지는 뿌리 몇 개. 윗면 = 엉덩이 아래, 엉덩이 조금 뒤에
        bpy.ops.object.mode_set(mode="OBJECT")
        SEATZ = hipz - float(opt("--엉덩이두께", "0.08")); cy = (W("UpperLeg.L").y + W("UpperLeg.R").y) / 2 + float(opt("--그루터기뒤", "0.17"))   # 엉덩이 조금 뒤 (앞으로 오면 정강이를 가렸음)
        FZ = 0.0
        RS = float(opt("--그루터기반지름", "0.22"))
        bark = bpy.data.materials.new("나무껍질"); bark.use_nodes = True; nt_b = bark.node_tree; bb = nt_b.nodes["Principled BSDF"]
        tcb = nt_b.nodes.new("ShaderNodeTexCoord"); mpb = nt_b.nodes.new("ShaderNodeMapping"); mpb.inputs["Scale"].default_value = (14, 14, 2.5)
        nzb = nt_b.nodes.new("ShaderNodeTexNoise"); nzb.inputs["Scale"].default_value = 3.0; nzb.inputs["Detail"].default_value = 8.0
        crb = nt_b.nodes.new("ShaderNodeValToRGB"); crb.color_ramp.elements[0].color = (0.012, 0.008, 0.005, 1); crb.color_ramp.elements[1].color = (0.07, 0.045, 0.028, 1)
        bmp = nt_b.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value = 0.8
        for o_, i_ in ((tcb.outputs["Object"], mpb.inputs["Vector"]), (mpb.outputs["Vector"], nzb.inputs["Vector"]), (nzb.outputs["Fac"], crb.inputs["Fac"]),
                       (crb.outputs["Color"], bb.inputs["Base Color"]), (nzb.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bb.inputs["Normal"])): nt_b.links.new(o_, i_)
        bb.inputs["Roughness"].default_value = 0.85
        ring = bpy.data.materials.new("나이테"); ring.use_nodes = True; nt_r = ring.node_tree; br = nt_r.nodes["Principled BSDF"]
        tcr = nt_r.nodes.new("ShaderNodeTexCoord"); wv = nt_r.nodes.new("ShaderNodeTexWave"); wv.wave_type = "RINGS"; wv.inputs["Scale"].default_value = 9.0; wv.inputs["Distortion"].default_value = 3.0; wv.inputs["Detail"].default_value = 4.0
        crr = nt_r.nodes.new("ShaderNodeValToRGB"); crr.color_ramp.elements[0].color = (0.30, 0.18, 0.09, 1); crr.color_ramp.elements[1].color = (0.55, 0.38, 0.22, 1)
        for o_, i_ in ((tcr.outputs["Object"], wv.inputs["Vector"]), (wv.outputs["Fac"], crr.inputs["Fac"]), (crr.outputs["Color"], br.inputs["Base Color"])): nt_r.links.new(o_, i_)
        br.inputs["Roughness"].default_value = 0.7
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=RS, depth=SEATZ - FZ, location=(0, cy, (SEATZ + FZ) / 2)); stp = bpy.context.object; stp.name = "그루터기"
        import random as _r2; rr_ = _r2.Random(4)
        for v in stp.data.vertices:                                             # 울퉁불퉁: 둘레를 조금씩 다르게, 아래쪽은 넓게
            r_ = math.hypot(v.co.x, v.co.y); an_ = math.atan2(v.co.y, v.co.x); zz_ = (v.co.z + (SEATZ - FZ) / 2) / max(SEATZ - FZ, 0.1)
            k_ = 1 + 0.06 * math.sin(5 * an_ + 1.3) + 0.04 * math.sin(11 * an_) + 0.15 * max(0, 0.2 - zz_) / 0.2
            if r_ > 1e-6: v.co.x *= k_; v.co.y *= k_
        stp.data.materials.append(bark); stp.data.materials.append(ring)
        for pl_ in stp.data.polygons:
            if pl_.normal.z > 0.9: pl_.material_index = 1                      # 윗면 = 나이테
        bpy.ops.object.shade_smooth()
        for k in range(5):                                                      # 뿌리
            an = k * 2 * math.pi / 5 + 0.4; d_ = V((math.cos(an), math.sin(an), -0.25)).normalized(); top = V((RS * 0.9 * math.cos(an), cy + RS * 0.9 * math.sin(an), FZ + 0.08))
            bot = top + d_ * 0.32; dd = bot - top
            bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.07, radius2=0.015, depth=dd.length, location=(top + bot) / 2); o_ = bpy.context.object; o_.name = "그루터기뿌리"
            o_.rotation_euler = dd.to_track_quat("Z", "Y").to_euler(); o_.data.materials.append(bark)
        print(f"  그루터기: 윗면 높이 {SEATZ:.2f}m")
    if s_ > 0.5 and opt("--의자", "1") not in ("0", "그루터기", "통나무"):
        # 둥근 연주용 의자 (직접 만듦): 앉는 판 위 = 엉덩관절 - --엉덩이두께, 엉덩이 아래 조금 뒤, 다리 4개 + 발 받침 고리
        bpy.ops.object.mode_set(mode="OBJECT")
        SEATZ = hipz - float(opt("--엉덩이두께", "0.08")); cy = (W("UpperLeg.L").y + W("UpperLeg.R").y) / 2 + 0.07
        wood = mat("의자나무", (0.20, 0.11, 0.05), rough=0.45, coat=0.3); cush = mat("의자방석", (0.06, 0.035, 0.03), rough=0.7); iron = mat("의자쇠", (0.03, 0.03, 0.03), rough=0.35, metal=1.0)
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.19, depth=0.045, location=(0, cy, SEATZ - 0.0225)); o_ = bpy.context.object; o_.name = "의자판"; o_.data.materials.append(cush)
        bpy.ops.object.modifier_add(type="BEVEL"); o_.modifiers[-1].width = 0.012; o_.modifiers[-1].segments = 3
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.17, depth=0.03, location=(0, cy, SEATZ - 0.06)); o_ = bpy.context.object; o_.name = "의자틀"; o_.data.materials.append(wood)
        for k in range(4):                                                      # 다리 4개 (아래로 벌어짐)
            an = math.pi / 4 + k * math.pi / 2; top = V((0.13 * math.cos(an), cy + 0.13 * math.sin(an), SEATZ - 0.07)); bot = V((0.2 * math.cos(an), cy + 0.2 * math.sin(an), 0.0))
            d_ = bot - top; bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.016, depth=d_.length, location=(top + bot) / 2); o_ = bpy.context.object; o_.name = "의자다리"
            o_.rotation_euler = d_.to_track_quat("Z", "Y").to_euler(); o_.data.materials.append(wood)
        rz = SEATZ * 0.35; rr = 0.13 + (0.2 - 0.13) * (1 - rz / max(SEATZ - 0.07, 0.1))
        bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=0.008, location=(0, cy, rz)); o_ = bpy.context.object; o_.name = "의자고리"; o_.data.materials.append(iron)
        print(f"  의자: 앉는 판 높이 {SEATZ:.2f}m")
    if GUIT:
        # 기타를 꼰 오른 허벅지 위에 (사용자 2026-11-30 '기타 올려서 해줘'): 몸이 내려간 만큼 내린 뒤, 기타 테두리가 허벅지 윗면(뼈 선 + --허벅지두께)보다
        #   아래로 들어간 만큼 올려 허리(잘록한 곳)가 허벅지에 얹히게. 그다음 두 손을 기타에 다시 맞춤
        bpy.ops.object.mode_set(mode="OBJECT")
        G.matrix_world = mathutils.Matrix.Translation((0, 0, -drop)) @ G.matrix_world; bpy.context.view_layer.update()
        TT = float(opt("--허벅지두께", "0.065")); lift = -1.0
        for sd in ("R" if STRAIGHT else "LR"):                                 # 다리를 꼬지 않으면 오른 허벅지에만 얹음 (왼 허벅지까지 보면 기타가 떠 있었음)
            h_, k_ = W(f"UpperLeg.{sd}"), W(f"LowerLeg.{sd}"); ax_ = k_ - h_
            for x_, y_ in outline:
                for zz in (-0.05, 0.0, 0.05):
                    p_ = G.matrix_world @ V((x_, y_, zz)); u = (p_ - h_).dot(ax_) / ax_.length_squared
                    if not 0.1 < u < 1.0: continue
                    c_ = h_ + ax_ * u
                    if abs(p_.x - c_.x) < 0.07 and abs(p_.y - c_.y) < 0.09: lift = max(lift, c_.z + TT - p_.z)
        lift = max(lift, 0.0) + float(opt("--기타띄움", "0.004"))
        G.matrix_world = mathutils.Matrix.Translation((0, 0, lift)) @ G.matrix_world; bpy.context.view_layer.update()
        bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="POSE"); hands(None); bpy.context.view_layer.update()
        print(f"  앉아서 기타: {(-drop + lift) * 100:+.1f}cm (몸 따라 {-drop * 100:+.1f}, 허벅지 위로 {lift * 100:+.1f})")
    bpy.ops.object.mode_set(mode="OBJECT"); bpy.context.view_layer.update()
if "--입장면초" in a and SHOTS:
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="POSE"); OFF_ = body_move(float(opt("--입장면초", "0"))); hands(float(opt("--입장면초", "0"))); bpy.ops.object.mode_set(mode="OBJECT"); bpy.context.view_layer.update()
for shot in SHOTS:
    if shot == "전신": cam.data.lens = 85; cam.location = (0.0, -4.6, 0.95); tgt = V((0.0, 0, 0.84))
    elif shot == "상반신": _d = float(opt("--상반신거리", "2.45")); cam.data.lens = 58; cam.location = (0.16, -_d, 1.2 + 0.06 * (_d - 2.45)); tgt = V((0.16, 0, 1.08 + 0.08 * (_d - 2.45)))   # --상반신거리 3.0 = 뒤로 빼서 머리까지 (사용자 2026-12-07)
    elif shot == "손":                                            # 두 손 가까이 (자세 확인용)
        mid = (W("Hand.R") + W("Hand.L")) / 2 + V((0.0, 0, -0.02)); cam.data.lens = 45; cam.location = mid + V((-0.08, -1.05, 0.22)); tgt = mid
    elif shot in ("자전거옆", "자전거앞"):                              # 자전거 전체 (사용자 2026-11-30 자전거 타는 샷): 옆 = 인물 왼쪽에서 옆모습, 앞 = 왼쪽 앞 40°
        an_ = math.radians(90 if shot == "자전거옆" else 50); r_ = 3.6; cam.data.lens = 50
        cam.location = BIKEC + V((r_ * math.sin(an_), -r_ * math.cos(an_), 0.25)); tgt = BIKEC
    elif shot == "비스듬":                                        # 인물 오른쪽 앞 30° 상반신 (아코디언 건반이 보이게, 2026-11-30)
        cam.data.lens = 55; cam.location = (-1.25, -2.15, 1.3); tgt = V((-0.02, 0, 1.07))
    elif shot == "옆":                                            # 인물 왼쪽 앞 45° 에서 (기타·팔이 몸을 뚫는지 확인)
        cam.data.lens = 50; cam.location = (1.7, -1.7, 1.25); tgt = V((0.0, 0, 1.05))
    elif shot.startswith("영화"):                                    # 영화식 카메라의 그 초 장면 (확인용)
        l_, t_, ln_, fs_ = film_cam(float(shot[2:])); apply_cam(l_ + OFF_, t_ + OFF_, ln_, fs_); sc.render.filepath = os.path.join(os.path.abspath(folder), f"{OUTP}_{shot}.png"); bpy.ops.render.render(write_still=True); print("찍음", shot); continue
    elif shot.startswith("돔올려"):                                   # 낮은 곳에서 올려다봄 — 인물 뒤로 하늘 돔이 크게 (사용자 2026-12-06 '모델 뒤에 땅 두고 샘플샷'), 돔올려20 = 20° 돈 자리
        an = math.radians(float(shot[3:] or 0)); cam.data.lens = 22; cam.location = (3.2 * math.sin(an), -3.2 * math.cos(an), 0.7); tgt = V((0, 0, 1.75))
    elif shot.startswith("오르빗"):                                   # 오르빗 한 장 (오르빗30 = 30° 돈 자리)
        an = math.radians(float(shot[3:] or 0)); cam.data.lens = 40; cam.location = (3.4 * math.sin(an), -3.4 * math.cos(an), 1.35); tgt = V((0, 0, 0.98))
    elif shot in ("앉음", "앉음옆"):                                  # 앉은 전신 (벤치까지) — 앞 / 왼쪽 앞 40°
        zc = ((FLOOR if SIT else 0.0) + 1.62) / 2; an = math.radians(0 if shot == "앉음" else 40)
        cam.data.lens = 40; cam.location = (3.3 * math.sin(an), -3.3 * math.cos(an), zc + 0.2); tgt = V((0.0, -0.1, zc))
    elif shot in ("치마", "치마오른", "치마왼"):                         # 치마·허벅지 가까이 (앉은 자세 확인)
        kc = (W("UpperLeg.L") + W("LowerLeg.L") + W("UpperLeg.R") + W("LowerLeg.R")) / 4
        cam.data.lens = 50; cam.location = kc + {"치마": V((0, -1.1, 0.25)), "치마오른": V((-0.9, -0.7, 0.25)), "치마왼": V((0.9, -0.7, 0.25))}[shot]; tgt = kc
    elif shot in ("오른손목", "오른손목위"):                              # 기타 치는 오른손 손목 가까이 (블라우스 띠 확인)
        hw = W("Hand.R"); cam.data.lens = 70; cam.location = hw + {"오른손목": V((-0.35, -0.55, 0.15)), "오른손목위": V((0.05, -0.35, 0.45))}[shot]; tgt = hw + V((0.03, 0, 0))
    elif shot in ("발", "발안"):                                         # 발 가까이 (구두 확인): 발 = 왼쪽 앞에서, 발안 = 오른발 안쪽(왼쪽 옆)에서
        fc = (W("Foot.L") + W("Foot.R")) / 2; cam.data.lens = 60; cam.location = fc + ({"발": V((0.5, -0.8, 0.15)), "발안": V((0.9, -0.15, 0.1))}[shot]); tgt = fc + V((0, 0, -0.03))
    elif shot in ("다리", "다리옆", "다리위"):                           # 꼰 다리 가까이 (겹쳐 파고드는지 확인)
        kc = (W("LowerLeg.L") + W("LowerLeg.R")) / 2; off = {"다리": V((0.15, -1.3, 0.05)), "다리옆": V((1.2, -0.5, 0.1)), "다리위": V((-0.9, -0.6, 0.6))}[shot]
        cam.data.lens = 40; cam.location = kc + off; tgt = kc + V((0, 0, -0.12))
    elif shot in ("FPV", "다리사이"):                                # FPV 드론 정지샷 (사용자 2026-12-01 '역동적인 촬영, fpv드론샷', 50mm 아님 → 액션캠 광각 16mm)
        #   FPV: 가는 쪽(+X) 앞 옆에서 무릎 높이로 가깝게, 화면 --기울기° 기울임(뱅크). 인물·보드·카메라가 함께 --속도 m/s 로 달리는 순간 → 바닥·바퀴만 흐름(모션 블러)
        #   다리사이 (사용자 '주인공 다리 사이도 빠져나가는 역동적인 샷'): 드론이 앞(-Y)에서 두 다리 사이로 바다 쪽(+Y)을 향해 빠져나가는 순간 — 14mm, 반대로 기울임
        spd = float(opt("--속도", "3.0")) / 24.0; d_ = V((spd, 0, 0))
        movers = [CARVE] if CARVE is not None else [o_ for o_ in roots] + ([SB] if SKATE else [])
        if shot == "FPV":
            loc0 = V(tuple(float(v_) for v_ in opt("--fpv자리", "1.25,-1.05,0.36").split(","))); tgt0 = V(tuple(float(v_) for v_ in opt("--fpv봄", "0.0,0.0,0.6").split(",")))
            roll_, lens_, dc_ = float(opt("--기울기", "14")), float(opt("--fpv렌즈", "16")), d_
        else:
            cx_ = (W("Foot.L").x + W("Foot.R").x) / 2
            loc0 = V((cx_, -0.42, 0.34)); tgt0 = V((cx_, 3.0, 0.5)); roll_, lens_ = -float(opt("--기울기", "14")) * 0.8, 14.0
            dc_ = d_ + V((0, float(opt("--드론속도", "4.0")) / 24.0, 0))             # 드론은 인물보다 빠르게 다리 사이로 빠져나감
        if HAIR is not None:                                          # 달리는 바람에 머리가 뒤(가는 반대쪽)로 날림 — 초속에 비례
            _hs["blow"](HAIR, V((-float(opt("--머리바람", "0.045")) * float(opt("--속도", "3.0")), 0.0, 0.0)), t=float(opt("--머리시각", "0.3")), lift=float(opt("--머리들림", "0.35")))
        q_ = (tgt0 - loc0).to_track_quat("-Z", "Y") @ mathutils.Quaternion(V((0, 0, 1)), math.radians(roll_))
        cam.data.lens = lens_; cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = q_
        base_ = {o_.name: o_.location.copy() for o_ in movers}
        for o_ in movers + [cam]:
            b_ = o_.location.copy() if o_ is not cam else loc0; dd_ = dc_ if o_ is cam else d_
            for f_ in (-1, 0, 1): o_.location = b_ + dd_ * f_; o_.keyframe_insert("location", frame=f_)
            o_.location = b_
        wheels_ = [o_ for o_ in (SBP if SKATE else []) if o_.name.startswith("바퀴")]
        for o_ in wheels_:
            for f_ in (-1, 0, 1): o_.delta_rotation_euler = (0, 0, f_ * spd / 0.028); o_.keyframe_insert("delta_rotation_euler", frame=f_)
        sc.frame_set(0); scarf_wind(float(opt("--머리시각", "0.3")), V((-float(opt("--속도", "3.0")), 0, 0))); sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = float(opt("--셔터", "0.5" if shot == "FPV" else "0.15"))   # 다리사이는 흐림을 줄임 (0.5 면 다리가 뭉개졌음)
        sc.render.filepath = os.path.join(os.path.abspath(folder), f"{OUTP}_{shot}.png"); bpy.ops.render.render(write_still=True); print("찍음", sc.render.filepath)
        # 움직임을 지움 (남겨 두면 다음 샷의 카메라가 이 자리로 되돌아갔음)
        for o_ in movers + [cam] + wheels_: o_.animation_data_clear()
        for o_ in movers: o_.location = base_[o_.name]
        for o_ in wheels_: o_.delta_rotation_euler = (0, 0, 0)
        sc.render.use_motion_blur = False; cam.rotation_mode = "XYZ"; bpy.context.view_layer.update(); continue
    elif shot == "무대위":                                         # 무대 확인용: 바다 쪽 높은 곳에서 절벽·도로·바다를 내려다봄
        cam.data.lens = 24; cam.location = (-25, 30, 22); tgt = V((15, -2, 0))
    elif shot == "뒤에서":                                         # 뒤에서 따라가며 가는 쪽(앞)을 봄 — 참고 사진처럼 길·바다·해가 앞에
        cam.data.lens = float(opt("--뒤렌즈", "24")); cam.location = (-2.8, -0.35, 1.45); tgt = V((9.0, 0.6, 0.6))
    elif shot in ("무대", "무대앞"):                                # 무대 확인용: 뒤쪽 위에서 가는 쪽(+X)을 넓게 / 앞쪽 위에서 뒤를
        cam.data.lens = 24; cam.location = (-14, 1.0, 7) if shot == "무대" else (30, 1.0, 8); tgt = V((20, -1.0, 2)) if shot == "무대" else V((-5, -1.0, 2))
    elif shot in ("사진정면", "사진가까이", "사진다가감", "사진옆") and PHOTO is not None:   # 사진 카메라 자리 그대로 / 옆으로 비켜 다가감(입체가 크게 보임, 한 장 사진의 한계로 번짐) / 똑바로 다가감(번짐 적음)
        C_ = PHOTO["CAM"]; cam.data.lens = C_["lens"] * (1.5 if shot == "사진가까이" else 1.0)
        cam.location = C_["loc"] + {"사진정면": V((0, 0, 0)), "사진가까이": V((0.6, 1.6, 0.0)), "사진다가감": C_["fwd"] * float(opt("--다가감", "0.9")) + V((0, 0, 0.05)), "사진옆": V((0.45, 0.5, -0.1))}[shot]
        tgt = cam.location + C_["fwd"] * 5 + (V((-0.7, 0, 0.0)) if shot == "사진가까이" else V((0, 0, 0)))
    elif shot == "사진줌" and PHOTO is not None:                     # 사진 카메라 자리에서 렌즈만 당겨 무대 가운데(두 사람 사이, --인물옆 으로 옮긴 만큼 따라감)를 봄 — 두 사람을 따로 찍어 합칠 때 둘 다 같은 화면
        C_ = PHOTO["CAM"]; cam.data.lens = C_["lens"] * float(opt("--줌배", "2.3")); cam.location = V(C_["loc"])
        tgt = C_.get("shift", V((0, 0, 0))) + V((0, 0, float(opt("--줌높이", "1.0"))))
    elif shot in ("매크로", "매크로이슬") and PHOTO is not None and "hero" in PHOTO["CAM"]:
        # 매크로 촬영 (사용자 2026-12-02 '매크로 촬영도 되게'): 주인공 버섯과 이슬에 초점, 뒤 인물·반딧불은 둥글게 흐림
        hp_ = PHOTO["CAM"]["hero"]; dr_ = (V((0, 0, hp_.z)) - hp_); dr_.z = 0; dr_ = dr_.normalized(); sd_ = V((dr_.y, -dr_.x, 0))   # 버섯 → 인물 방향, 옆 방향
        if shot == "매크로":                                              # 버섯 뒤로 인물이 흐리게 보이게: 인물·버섯을 잇는 줄 뒤에서, 버섯은 화면 왼쪽 1/3
            cam.data.lens = 70; cam.location = hp_ - dr_ * 0.55 + sd_ * 0.08 + V((0, 0, -0.03)); tgt = hp_ + dr_ * 0.35 + V((0, 0, 0.07)); fs_, fd_ = 2.8, (hp_ - cam.location).length
        else:                                                             # 갓 가장자리 이슬 아주 가까이
            cam.data.lens = 100; cam.location = hp_ - dr_ * 0.34 + sd_ * 0.03 + V((0, 0, -0.012)); tgt = hp_ + dr_ * 0.02; fs_, fd_ = 4.0, (hp_ - cam.location).length - 0.11   # 갓 가장자리 높이에서: 물방울이 하늘(뒤 숲)을 배경으로 반짝
        cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = fs_; cam.data.dof.focus_distance = fd_; cam.data.clip_start = 0.01
    elif shot == "숲길하늘":                                        # 낮은 곳에서 살짝 올려다봄: 인물·빛의 길·나무 사이 오로라 하늘 (사용자 2026-12-02 '하늘에 오로라')
        cam.data.lens = 22; cam.location = (0.9, -3.4, 0.55); tgt = V((0.0, 4.0, 2.1))
    elif shot in ("숲길", "숲길가까이"):                            # 밤 숲길: 앞 오른쪽 낮게, 인물 뒤로 굽이쳐 이어지는 빛의 길이 보이게 / 가까이(상반신·기타)
        cam.data.lens = 28 if shot == "숲길" else 45
        cam.location = (1.1, -3.9, 1.0) if shot == "숲길" else (0.55, -2.3, 1.35); tgt = V((0.0, 1.5, 1.05)) if shot == "숲길" else V((0.0, 0, 1.22))
    elif shot in ("서기앞", "서기옆"):                               # 보드 위에 서 있는 전신 (사용자 2026-12-02 '4번 롱보드에 서있는 샷'): 앞(바다·노을 배경) / 가는 쪽 앞옆(길 배경)
        cam.data.lens = 21 if shot == "서기앞" else 35                 # 앞: 울타리(길 가운데서 2.15m) 안쪽에서 넓게 (밖에서 찍으면 기둥·철사가 앞을 가렸음)
        cam.location = (0.35, -1.95, 0.9) if shot == "서기앞" else (2.9, -1.7, 0.85); tgt = V((0.0, 0, 0.9))
    elif shot in ("보드", "보드옆"):                                  # 스케이트보드: 가는 쪽 앞에서 낮게 올려다봄(역동적) / 정면 낮게
        cam.data.lens = 35 if shot == "보드" else 45; cam.location = (2.7, -1.35, 0.45) if shot == "보드" else (0.15, -3.3, 0.45); tgt = V((0.0, 0, 0.8))
    elif shot == "얼굴":
        cam.data.lens = 85; cam.location = (0.0, -1.6, 1.52); tgt = V((0.0, 0, 1.47))
    elif shot == "뒤":
        cam.data.lens = 50; cam.location = (-0.9, 2.6, 1.35); tgt = V((0.0, 0, 1.05))
    elif shot == "오른옆":
        cam.data.lens = 50; cam.location = (-1.7, -1.7, 1.25); tgt = V((0.0, 0, 1.05))
    elif shot == "왼손앞":                                       # 확인용: 코드 짚는 왼손을 앞에서 가까이 (손가락 자리 확인)
        hl = MW @ PB["Hand.L"].head; cam.data.lens = 60; cam.location = hl + V((-0.05, -0.55, 0.12)); tgt = hl + V((-0.02, 0.0, 0.0))
    elif shot == "왼손뒤":                                       # 확인용: 왼손을 뒤(몸 쪽) 위에서 가까이
        hl = MW @ PB["Hand.L"].head; cam.data.lens = 50; cam.location = hl + V((0.25, 0.45, 0.25)); tgt = hl + V((0.0, 0.0, 0.03))
    else: continue
    cam.location = V(cam.location) + OFF_; tgt = tgt + OFF_
    if "--카메라옮김" in a:      # 두 사람을 따로 찍어 한 장으로 (사용자 2026-12-05 '2번과 3번이 같이 기타 치는 합주 샷'): 카메라를 옆·앞뒤·위로 옮김(보는 곳은 옆·위만 같이) → 사람이 화면 한쪽에
        cx_, cy_, cz_ = (float(v) for v in opt("--카메라옮김", "0,0,0").split(",")); cam.location = V(cam.location) + V((cx_, cy_, cz_)); tgt = tgt + V((cx_, 0, cz_))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    if "--렌즈" in a:                                                   # 같은 크기로 보이게 거리를 렌즈에 맞춰 조정 후 렌즈 바꿈
        L0 = cam.data.lens; L1 = float(opt("--렌즈", "50")); d_ = cam.location - tgt; tgt = tgt + V((0, 0, 0.12)); cam.location = tgt + d_ * max(L1 / L0, 1.0); cam.data.lens = L1
        cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()   # 머리가 잘리지 않게 조금 위를 봄
    if "--조리개" in a:                                                 # 정지 샷도 얼굴에 초점, 배경 흐림
        cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (W("Head") + V((0, -0.06, 0.08)) - cam.location).length; cam.data.dof.aperture_fstop = float(opt("--조리개", "2.8"))
    if SKATE: scarf_wind(float(opt("--머리시각", "0.3")), V((-float(opt("--속도", "3.0")), 0, 0)))
    sc.render.filepath = os.path.join(os.path.abspath(folder), f"{OUTP}_{shot}.png"); bpy.ops.render.render(write_still=True); print("찍음", sc.render.filepath)
