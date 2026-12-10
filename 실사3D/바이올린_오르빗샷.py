"""바이올린 연주자 오르빗 샷 (사용자 2026-12-04 '눈동자 앞에서 트래킹 아웃되면서 오르빗으로 주인공 비춤, 무대는 블렌더로 파리 배경,
   바이올린 사이로 빛이 들어오는 역광 촬영, 빛이 살짝 카메라로 비쳐 환해졌다가 빛이 카메라를 벗어나는 샷')
   · 무대: 실사3D/사진무대.py 사진 입체 무대(소품 없이) — 사진 카메라 앞 --서는거리 m 가 인물 자리(원점)
   · 인물: 바이올린자세.py --저장 으로 만든 .blend 를 통째로 불러옴(뼈·IK·바이올린·활)
   · 카메라: 눈 앞 --시작거리 m 에서 시작 → 뒤로 빠지며(가속 없이 부드럽게) 인물 둘레를 --돌기 도 만큼 돌아 상반신·전신으로
   · 역광: 카메라가 --빛때 (0~1) 일 때 '카메라 → 바이올린 → 빛' 이 한 줄이 되는 자리에 작은 해(빛 구슬 + 점광) → 바이올린 뒤에서 빛이 새고,
     빛이 화면 가운데 가까울수록 노출을 올려 화면이 환해졌다가(--번짐) 카메라가 돌면서 빛이 화면 밖으로 나감. 빛 번짐(글레어)은 합성 단계
   · 사진 무대는 정면 근처에서만 자연스러움(옆으로 많이 돌면 사진 판 끝이 보임) → 돌기는 ±40° 안쪽, 얕은 초점으로 뒤를 흐림
   사용: .bpy_venv/bin/python -I 실사3D/바이올린_오르빗샷.py -- <자세.blend> <사진> <폴더> [--초 5] [--시험 0,0.3,0.5,0.7,1] [--시작장 0 --끝장 119]
         [--크기 640x360 (기본, 사용자 2026-12-04 작은 크기)] [--무대 숲길 --숲재료 output/infinigen_재료 --숲안개 0.025 --숲조명 노을|아침 (Infinigen 숲속 오솔길)] [--샘플 16] [--돌기 0,50 (얼굴 정면 기준)] [--얼굴방위 -25 (인물을 돌려 세움)] [--빛때 0.55] [--번짐 0.9] [--서는거리 4.6] [--역광 1 (기본 끔)] [--둥근무대 1 (360° 둘레 배경, 오르빗 기본 360°) --둘레반지름 6 --둘레장수 6 --둘레아래자름 0.35] [--움직임 0 (연주 움직임 끔)] [--활 <곡_활.json>] [--곡시작 초] [--고정 0.7 (카메라를 그 자리에 두고 시간만 흐름 — 움직임 샘플용)] [--조리개 1.4,1.8 (시작,끝 — 작을수록 배경 흐림, 사진 무대 늘어짐도 가림)] [--화이트밸런스 0.6 (기본)]
         [--물결 1 --물결세기 0.004 --물결빠르기 0.35 --물수평선 0.45 --물보기 1 (물 자리 그림 저장)]"""
import bpy, sys, os, math, json
from mathutils import Vector as V, Matrix
a = sys.argv[sys.argv.index("--") + 1:]
pose, photo, folder = os.path.abspath(a[0]), os.path.abspath(a[1]), os.path.abspath(a[2]); os.makedirs(folder, exist_ok=True)
def opt(k, d): return a[a.index(k) + 1] if k in a else d
a += ["--무대사진", photo, "--소품", "없음", "--앞소품", "0", "--긴그림자", "0"]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "16")); sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6
W_, H_ = (int(x) for x in opt("--크기", "640x360").split("x")); sc.render.resolution_x, sc.render.resolution_y = W_, H_
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; EXP0 = float(opt("--노출", "-0.2"))
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True
RING = opt("--둥근무대", "0") != "0"
BISTRO = opt("--무대", "사진") == "비스트로"                               # 진짜 3D 파리 거리(실사3D/비스트로무대.py, 사용자 2026-12-04)
FOREST = opt("--무대", "사진") == "숲길"                                 # Infinigen 재료로 지은 숲속 오솔길(실사3D/인피니젠숲길.py, 사용자 2026-12-08 '노을로 하고 영상촬영')
YHD = opt("--무대", "사진") == "영화당"                                  # 창덕궁 영화당 + 연꽃 연못 + 뭉게구름 하늘(실사3D/영화당연못.py 저장본, 사용자 2026-12-09 '영화당 배경으로 바이올린 독주')
POND = opt("--무대", "사진") == "연못"                                    # 연꽃 연못 + 부용정·애련정, 새벽 물안개·바닥조명(실사3D/연못정자.py 저장본, 사용자 2026-12-10 '여기에 모델 7번 바이올린 연주샷')
DOME = opt("--무대", "사진") == "돔극장"                                  # 어안 그림 돔 극장(실사3D/돔극장무대.py, 사용자 2026-12-06 '바이올린 자세로')
if RING:
    # 둥근 무대 (사용자 2026-12-04 '180도 이상 오르빗, 배경도 둥근 모양으로 주인공 주변을 둘러싸야'): 사진을 반지름 --둘레반지름 m 원통 안쪽에
    #   좌우 뒤집어 가며(거울 이음) --둘레장수 번 둘러 붙임 → 이음매 없이 360° 홀. 사진 아래쪽(사람들)은 --둘레아래자름 만큼 잘라 내고
    #   그 아래는 광택 나무 바닥 원판. 얕은 초점으로 흐리면 되풀이가 잘 안 보임
    import numpy as np
    RR = float(opt("--둘레반지름", "6.0")); NT = int(opt("--둘레장수", "6")) // 2 * 2; CUT = float(opt("--둘레아래자름", "0.35"))
    img = bpy.data.images.load(photo); iw, ih = img.size; Z0, Z1 = float(opt("--둘레아래", "0.6")), 0.0
    arc = 2 * math.pi * RR / NT; Z1 = Z0 + arc * ih * (1 - CUT) / iw * float(opt("--둘레높이배", "1.15"))
    SEG = 40 * NT; vs, fs, uvs = [], [], []
    for i in range(SEG + 1):
        ang = 2 * math.pi * i / SEG; u = (i / SEG) * NT; u = u % 2; u = u if u <= 1 else 2 - u    # 거울 이음
        for z, v in ((Z0, CUT), (Z1, 1.0)): vs.append((RR * math.sin(ang), -RR * math.cos(ang), z)); uvs.append((u, v))
    for i in range(SEG): fs.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    me = bpy.data.meshes.new("둘레"); me.from_pydata(vs, [], fs); ul = me.uv_layers.new(name="UV")
    for p_ in me.polygons:
        for li in p_.loop_indices: ul.data[li].uv = uvs[me.loops[li].vertex_index]
    ob = bpy.data.objects.new("사진둘레", me); sc.collection.objects.link(ob); ob.visible_shadow = False
    m_ = bpy.data.materials.new("사진둘레"); m_.use_nodes = True; nt = m_.node_tree; nt.nodes.clear()
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; tx.extension = "EXTEND"
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = float(opt("--사진밝기", "1.0"))
    nt.links.new(tx.outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"]); me.materials.append(m_)
    # 둘레 아래 띠(바닥~사진 아랫단): 사진 아랫줄 색을 늘림
    me2 = bpy.data.meshes.new("둘레아래"); vs2, fs2, uv2 = [], [], []
    for i in range(SEG + 1):
        ang = 2 * math.pi * i / SEG; u = (i / SEG) * NT % 2; u = u if u <= 1 else 2 - u
        for z in (0.0, Z0): vs2.append((RR * math.sin(ang), -RR * math.cos(ang), z)); uv2.append((u, CUT))
    for i in range(SEG): fs2.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    me2.from_pydata(vs2, [], fs2); ul2 = me2.uv_layers.new(name="UV")
    for p_ in me2.polygons:
        for li in p_.loop_indices: ul2.data[li].uv = uv2[me2.loops[li].vertex_index]
    me2.materials.append(m_); ob2 = bpy.data.objects.new("사진둘레아래", me2); sc.collection.objects.link(ob2); ob2.visible_shadow = False
    # 바닥: 광택 나무 원판
    bpy.ops.mesh.primitive_circle_add(vertices=96, radius=RR + 0.05, fill_type="NGON", location=(0, 0, 0)); fl_ = bpy.context.object; fl_.name = "바닥"
    mf = bpy.data.materials.new("광택바닥"); mf.use_nodes = True; bf = mf.node_tree.nodes["Principled BSDF"]
    bf.inputs["Base Color"].default_value = (0.10, 0.055, 0.03, 1); bf.inputs["Roughness"].default_value = 0.22; fl_.data.materials.append(mf)
    print(f"둥근 무대: 반지름 {RR}m, 사진 {NT}번 둘러 붙임, 높이 {Z0:.2f}~{Z1:.2f}m")
elif FOREST:
    #   인물 자리 = 원점, 길은 +Y 로 숲 깊이 이어짐(인물 정면 = -Y → --얼굴방위 0). 숲 재료는 generate_individual_assets 결과 폴더
    _fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "인피니젠숲길.py")
    FO = {"__file__": _fp, "STAGE_ARGV": ["--재료", opt("--숲재료", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output", "infinigen_재료")),
                                         "--안개", opt("--숲안개", "0.025"), "--조명", opt("--숲조명", "노을"), "--인물y", "3"]}
    exec(open(_fp, encoding="utf-8").read(), FO)
elif YHD:
    #   models/영화당/영화당_연못.blend 를 통째로 불러와 연주자 자리(돌길 위, 장면 속성 인물y)가 원점이 되게 옮김 → 인물 정면 -Y, 영화당은 인물 뒤(+Y)
    _yf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", "영화당", "영화당_연못.blend")
    if not os.path.exists(_yf) and os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "영화당", "영화당_연못.blend")):   # 깃에 둔 사본(분업 세션용, 그림 포함)
        _yf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "영화당", "영화당_연못.blend")
    if not os.path.exists(_yf):
        import subprocess; subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "영화당연못.py"), "--", "저장"], check=True)
    with bpy.data.libraries.load(_yf) as (f_, t_): t_.objects = list(f_.objects); t_.worlds = list(f_.worlds)
    sc.world = t_.worlds[0]; wd = sc.world; _py = wd.get("인물y", -9.0); _pp = V(tuple(wd["인물"])) if "인물" in wd else V((0, _py, 0))
    if opt("--인물자리", ""): _pp = V(tuple(float(v) for v in opt("--인물자리", "").split(",")))   # 무대 좌표로 연주자 자리 직접(예: 0.4,-1.1,2.79 = 가운데 문 앞 마루)
    for o in t_.objects:                                                 # 연꽃 재료(숨김 모음 안 물체)는 이미 모음에 들어 있음 → 장면엔 나머지만
        if o is None or o.type == "CAMERA" or o.users_collection: continue
        sc.collection.objects.link(o)
        if o.parent is None: o.location -= _pp
    if "해" in sc.objects: sc.objects["해"].data.energy = float(opt("--해", "0"))
    for _m in bpy.data.materials:                                         # 돌길 옆면: 위에서만 비춘 바닥 그림이 세로 줄무늬로 늘어남(낮게 나는 비행 컷에서 보임) → 상자 투영
        if _m.name.startswith("돌길") and _m.node_tree:
            for _n in _m.node_tree.nodes:
                if _n.type == "TEX_IMAGE": _n.projection = "BOX"; _n.projection_blend = 0.25
    if "연못물" in sc.objects:                                            # 드론처럼 높이 오르면 물판 끝 너머 하늘 사진의 회색 아랫면이 띠로 보임 → 지평선까지 이어지는 큰 물판을 살짝 밑에 깔아 하늘이 비침
        _w = sc.objects["연못물"]; _bw = _w.copy(); _bw.data = _w.data.copy(); _bw.name = "먼물"; sc.collection.objects.link(_bw)
        _bw.scale = (40, 40, 1); _bw.location.z -= 0.01
    print("영화당 무대: 인물 자리", tuple(round(c, 2) for c in _pp), "→ 원점")
elif POND:
    #   실사3D/연못정자/연못정자_가벼움.blend 를 통째로 불러와 연주자 자리가 원점이 되게 옮기고 --무대돌림(기본 180°)만큼 돌림
    #   기본 자리 = 부용정 동쪽 연못가 풀밭(0.3,-18.2), 돌린 뒤 인물 정면 -Y = 연못·맞은편 애련정, 부용정은 인물 오른쪽 뒤
    _pf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "연못정자", "연못정자_가벼움.blend")
    with bpy.data.libraries.load(_pf) as (f_, t_): t_.objects = list(f_.objects); t_.worlds = list(f_.worlds)
    sc.world = t_.worlds[0]; wd = sc.world
    _pp = V(tuple(float(v) for v in opt("--인물자리", "0.3,-18.2").split(",")) + ((0.0,) if opt("--인물자리", "0.3,-18.2").count(",") == 1 else ()))
    _new = [o for o in t_.objects if o is not None and o.type != "CAMERA" and not o.users_collection]
    for o in _new: sc.collection.objects.link(o)
    bpy.context.view_layer.update()
    if opt("--인물자리", "0.3,-18.2").count(",") == 1:                    # 높이는 땅을 위에서 쏴서(장면에 넣은 뒤라야 쏠 수 있음)
        o = sc.objects.get("땅")
        if o:
            ok, loc, *_ = o.ray_cast(o.matrix_world.inverted() @ V((_pp.x, _pp.y, 5.0)), V((0, 0, -1)))
            if ok: _pp.z = (o.matrix_world @ loc).z
        for nm_ in ("부용정", "애련정"):                                   # 정자 안이면 정자 마루 높이(사용자 2026-12-10 '한국 정자에서 연주하는 샷': 애련정 = 8.1,17.0)
            o = sc.objects.get(nm_)
            if o:
                ok, loc, *_ = o.ray_cast(o.matrix_world.inverted() @ V((_pp.x, _pp.y, 2.4)), o.matrix_world.inverted().to_3x3() @ V((0, 0, -1)))
                if ok and (o.matrix_world @ loc).z > _pp.z: _pp.z = (o.matrix_world @ loc).z
    _kf = float(opt("--가까운조명", "0.1"))                               # 연주자 3m 안 바닥·마루 조명은 얼굴을 밑에서 세게 비춰 하얗게 탐 → 줄임(정자 안 연주, 사용자 2026-12-10)
    for o in _new:
        if o.type == "LIGHT" and o.data.type != "SUN" and (o.matrix_world.translation - _pp).length < 3.0: o.data.energy *= _kf
    _rot = Matrix.Rotation(math.radians(float(opt("--무대돌림", "180"))), 4, "Z") @ Matrix.Translation(-_pp)
    for o in _new:
        if o.parent is None: o.matrix_world = _rot @ o.matrix_world
    print("연못 무대: 인물 자리", tuple(round(c, 2) for c in _pp), "→ 원점, 돌림", opt("--무대돌림", "180"))
elif DOME:
    _dp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "돔극장무대.py"); DOMEM = {"__file__": _dp}; exec(open(_dp, encoding="utf-8").read(), DOMEM)
    DOMEM["build"](sc, opt)
elif BISTRO:
    _bp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "비스트로무대.py"); _BI = {"__file__": _bp}; exec(open(_bp, encoding="utf-8").read(), _BI)
    _BI["build"](sc, opt)
else:
    _sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "사진무대.py"); PHOTO = {"__file__": _sp}; exec(open(_sp, encoding="utf-8").read(), PHOTO)
    PHOTO["build"](sc, opt); C_ = PHOTO["CAM"]
# ── 배경 화이트밸런스 (사용자 2026-12-04 '배경은 화이트밸런스를 조절해도 됨'): 사진 판 색의 평균을 회색 쪽으로 --화이트밸런스 만큼 당김
#    (오페라홀 사진은 주황빛이 강함 → 0.6 정도면 금빛은 남고 누런 기가 빠짐). 0 = 그대로, 1 = 완전 회색 평균
WB = float(opt("--화이트밸런스", "0.6"))                                  # 기본 0.6 (사용자 2026-12-04)
if WB > 0:
    import numpy as np
    for mt in list(bpy.data.materials):
        if not (mt.use_nodes and mt.name.startswith("사진")): continue
        nt = mt.node_tree; tx = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None); em = next((n for n in nt.nodes if n.type == "EMISSION"), None)
        if tx is None or em is None or not em.inputs["Color"].is_linked: continue
        w, h = tx.image.size; px = np.empty(w * h * 4, np.float32); tx.image.pixels.foreach_get(px); px = px.reshape(-1, 4)
        px = px[px[:, 3] > 0.5][:, :3]; mean = px.mean(axis=0); g = mean.mean()
        tint = [(1 - WB) + WB * g / max(1e-3, c) for c in mean]; print("화이트밸런스", mt.name, [round(x, 2) for x in mean], "→ 곱", [round(x, 2) for x in tint])
        src = em.inputs["Color"].links[0].from_socket
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
        mx.inputs[7].default_value = (*tint, 1); nt.links.new(src, mx.inputs[6]); nt.links.new(mx.outputs[2], em.inputs["Color"])
# ── 물결 (사용자 2026-12-04 '물결은 실제 물결처럼 일렁이면 좋겠어'): 사진 판 그림에서 물(푸른빛·지평선 아래)을 골라
#    그 자리만 시간에 따라 흐르는 가로로 긴 잡음으로 그림 좌표를 살짝 흔듦(위아래 위주) + 반짝임 밝기도 조금 일렁임
WAVE_T = []
if opt("--물결", "0") != "0":
    import numpy as np
    HZ = float(opt("--물수평선", "0.45")); AMP = float(opt("--물결세기", "0.004"))
    def water_mask(img):
        w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)
        r, g, b, a = px[..., 0], px[..., 1], px[..., 2], px[..., 3]
        m = ((b > r + 0.03) & (b >= g - 0.03) & ((r + g + b) / 3 > 0.18) & (a > 0.5)).astype(np.float32)
        m[int(h * (1 - HZ)):, :] = 0                                     # 블렌더 그림은 아래에서 위로 → 위쪽(하늘) 지움
        for ax in (0, 1):                                                # 부드럽게(상자 흐림 2번)
            for _ in range(2):
                k = 9; c = np.cumsum(np.pad(m, [(k, k) if i == ax else (0, 0) for i in range(2)], mode="edge"), axis=ax)
                m = ((np.take(c, range(2 * k, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * k), axis=ax)) / (2 * k))
        m = np.clip(m * 1.6, 0, 1); out = np.zeros((h, w, 4), np.float32); out[..., 0] = out[..., 1] = out[..., 2] = m; out[..., 3] = 1
        mi = bpy.data.images.new(img.name + "_물", w, h); mi.pixels.foreach_set(out.ravel()); mi.colorspace_settings.name = "Non-Color"
        if opt("--물보기", "0") != "0": mi.filepath_raw = os.path.join(folder, img.name + "_물.png"); mi.file_format = "PNG"; mi.save()
        mi.pack()
        return mi, float(m.mean())
    for mt in list(bpy.data.materials):
        if not mt.use_nodes: continue
        nt = mt.node_tree; tx = next((n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image and not n.image.name.endswith("_물")), None)
        if tx is None or not any(o.active_material == mt for o in sc.objects if o.type == "MESH"): continue
        if not mt.name.startswith("사진"): continue
        mi, frac = water_mask(tx.image); print("물결", mt.name, f"물 {frac*100:.1f}%")
        if frac < 0.005: continue
        N = nt.nodes.new; L = nt.links.new
        uv = N("ShaderNodeUVMap"); uv.uv_map = "UV"
        if tx.inputs["Vector"].is_linked: src = tx.inputs["Vector"].links[0].from_socket
        else: src = uv.outputs["UV"]
        mk = N("ShaderNodeTexImage"); mk.image = mi; mk.extension = "EXTEND"; L(src, mk.inputs["Vector"])
        tm = N("ShaderNodeValue"); tm.name = "물결시간"; WAVE_T.append(tm)
        sc_ = N("ShaderNodeMapping"); sc_.inputs["Scale"].default_value = (6.0, 55.0, 1.0); L(src, sc_.inputs["Vector"])   # 가로로 긴 물결
        nz = N("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"; nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = 3; nz.inputs["Roughness"].default_value = 0.55
        L(sc_.outputs["Vector"], nz.inputs["Vector"]); L(tm.outputs[0], nz.inputs["W"])
        sub = N("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = (0.5, 0.5, 0.5); L(nz.outputs["Color"], sub.inputs[0])
        mul = N("ShaderNodeVectorMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = (AMP * 0.35, AMP, 0); L(sub.outputs[0], mul.inputs[0])
        msk = N("ShaderNodeVectorMath"); msk.operation = "SCALE"; L(mul.outputs[0], msk.inputs[0]); L(mk.outputs["Color"], msk.inputs["Scale"])
        add = N("ShaderNodeVectorMath"); add.operation = "ADD"; L(src, add.inputs[0]); L(msk.outputs[0], add.inputs[1]); L(add.outputs[0], tx.inputs["Vector"])
        # 반짝임: 물 자리 밝기를 같은 잡음으로 ±12%
        em = next(n for n in nt.nodes if n.type == "EMISSION"); col_src = em.inputs["Color"].links[0].from_socket
        mr = N("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.88; mr.inputs["To Max"].default_value = 1.15; L(nz.outputs["Fac"], mr.inputs["Value"])
        mr.inputs["From Min"].default_value = 0.3; mr.inputs["From Max"].default_value = 0.7
        lp = N("ShaderNodeMix"); lp.data_type = "FLOAT"; lp.inputs["A"].default_value = 1.0; L(mk.outputs["Color"], lp.inputs["Factor"]); L(mr.outputs["Result"], lp.inputs["B"])
        cm = N("ShaderNodeMix"); cm.data_type = "RGBA"; cm.blend_type = "MULTIPLY"; cm.inputs["Factor"].default_value = 1.0
        cv = N("ShaderNodeCombineColor"); L(lp.outputs["Result"], cv.inputs[0]); L(lp.outputs["Result"], cv.inputs[1]); L(lp.outputs["Result"], cv.inputs[2])
        L(col_src, cm.inputs[6]); L(cv.outputs[0], cm.inputs[7]); L(cm.outputs[2], em.inputs["Color"])
if not (BISTRO or DOME or FOREST or YHD or POND): wd.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.27, 0.18, 1); wd.node_tree.nodes["Background"].inputs[1].default_value = 0.25   # 사진 판 밖이 까맣지 않게 따뜻한 빛
# ── 인물 불러오기
with bpy.data.libraries.load(pose) as (f, t): t.objects = list(f.objects)
for o in t.objects:
    if o is None or o.type in ("CAMERA", "LIGHT"): continue
    sc.collection.objects.link(o)
bpy.context.view_layer.update()
# 드레스 색·옷감(사용자 2026-12-10 '드레스를 바꿔줘'): --의상색 와인벨벳|검정벨벳|초록벨벳|남색벨벳|샴페인새틴|검정새틴 (실사3D/현악이중주/의상.py)
if opt("--의상색", ""):
    _ui = {}; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "현악이중주", "의상.py"), encoding="utf-8").read(), _ui); _ui["apply"](sc, opt("--의상색", ""))
# 옷 아래 살 숨기기(사용자 2026-12-10 '어깨·가슴 쪽 옷 밖으로 피부가 뚫고 나옴'): 몸이 흔들리면 옷과 살이 따로 휘어 옷 가장자리(겨드랑이·가슴)로 살이 비침
#   → 옷 겉면 바로 밑(2cm 안, 옆으로 4mm 안)에 있는 살 꼭짓점을 '옷아래' 묶음으로 모아 마스크로 감춤(옷이 덮는 곳만 — 옷 끝 밖의 살은 그대로). --옷아래살 0 이면 끔
if opt("--옷아래살", "1") != "0":
    from mathutils.bvhtree import BVHTree as _BVH
    _dg = bpy.context.evaluated_depsgraph_get()
    _CL = [o for o in t.objects if o is not None and o.type == "MESH" and any(k in o.name.lower() for k in ("dress", "shirt", "skirt", "blouse", "jacket", "pants", "top", "coat", "camisole"))]
    _SK = [o for o in t.objects if o is not None and o.type == "MESH" and o not in _CL and (o.name.endswith(".body") or "Face_And_Body" in o.name or o.name.startswith("Mesh_0"))]
    #   옷 그림에 투명한 곳(알파)이 있으면(홀터 드레스 목·가슴 V 선) 그 밑 살은 보여야 함 → 가장 가까운 옷 점의 그림 알파가 0.9 넘을 때만 숨김
    #   (처음엔 알파를 안 봐서 V 선 살이 들쭉날쭉 지워졌음, 2026-12-10)
    import numpy as _np
    from mathutils.geometry import barycentric_transform as _bary
    for _c in _CL:
        _ce = _c.evaluated_get(_dg); _cm = _ce.to_mesh(); _cm.transform(_c.matrix_world); _cm.calc_loop_triangles()
        _tris = [tuple(lt.vertices) for lt in _cm.loop_triangles]; _tl = [tuple(lt.loops) for lt in _cm.loop_triangles]
        _cv = [v.co.copy() for v in _cm.vertices]; _uv = [d.uv.copy() for d in _cm.uv_layers.active.data] if _cm.uv_layers.active else None
        _tr = _BVH.FromPolygons(_cv, _tris); _ce.to_mesh_clear()
        _al = None
        for _m in _c.data.materials:
            for _n in (_m.node_tree.nodes if _m and _m.node_tree else []):
                if _n.type == "TEX_IMAGE" and _n.image and _n.outputs["Alpha"].links and _n.image.channels == 4:
                    _im = _n.image; _px = _np.empty(_im.size[0] * _im.size[1] * 4, _np.float32); _im.pixels.foreach_get(_px)
                    _al = (_px.reshape(_im.size[1], _im.size[0], 4)[..., 3], tuple(_im.size))
        def _opaque(loc, ti):
            if _al is None or _uv is None: return True
            a_, b_, c_ = (_cv[k] for k in _tris[ti]); ua, ub, uc = (_uv[k].to_3d() for k in _tl[ti])
            u = _bary(loc, a_, b_, c_, ua, ub, uc); A, (W_, H_) = _al
            return A[min(H_ - 1, max(0, int((u.y % 1.0) * H_))), min(W_ - 1, max(0, int((u.x % 1.0) * W_)))] > 0.9
        for _s in _SK:
            _se = _s.evaluated_get(_dg); _sm = _se.to_mesh(); _mw = _s.matrix_world; _hid = []
            if len(_sm.vertices) != len(_s.data.vertices): _se.to_mesh_clear(); continue
            #   '덮였다' = 살 꼭짓점에서 살 바깥쪽(법선)으로 쏜 선이 2.5cm 안에서 옷에 닿음 (가까움만 보면 V 선처럼 옷 밖에 드러난 살도 지워졌음, 2026-12-10)
            _nm = _mw.to_3x3().inverted().transposed()
            for v in _sm.vertices:
                w_ = _mw @ v.co; n_ = (_nm @ v.normal).normalized()
                loc, nrm, _i, dist = _tr.ray_cast(w_ - n_ * 0.002, n_, 0.027)
                if loc is not None and _opaque(loc, _i): _hid.append(v.index); continue
                #   이미 옷 밖으로 뚫고 나온 살(겨드랑이): 옷 겉면 바로 위 1.2cm 안 + 옆으로 4mm 안 — 몸통 살(.body)만 (얼굴 모델의 V 선 살은 건드리지 않음)
                if _s.name.endswith(".body") or abs(w_.x - _mw.translation.x) > 0.085:   # 얼굴 모델 살은 옆구리·겨드랑이(가운데에서 8.5cm 밖)만 — 가슴 V 선은 건드리지 않음
                    loc, nrm, _i, dist = _tr.find_nearest(w_, 0.012)
                    if loc is not None:
                        d_ = w_ - loc; tang = (d_ - nrm * d_.dot(nrm)).length
                        if tang < 0.004 and _opaque(loc, _i): _hid.append(v.index)
            #   가장자리 한 겹은 남김(덮인 꼭짓점 중 이웃이 안 덮인 것은 뺌) → 마스크로 지워지는 면은 모두 옷 밑에 있음
            _hs = set(_hid); _edge = set()
            for e in _sm.edges:
                a_, b_ = e.vertices
                if (a_ in _hs) != (b_ in _hs): _edge.add(a_ if a_ in _hs else b_)
            _hid = sorted(_hs - _edge)
            _se.to_mesh_clear()
            if not _hid: continue
            vg = _s.vertex_groups.get("옷아래") or _s.vertex_groups.new(name="옷아래"); vg.add(_hid, 1.0, "REPLACE")
            if "옷아래" not in _s.modifiers:
                mk_ = _s.modifiers.new("옷아래", "MASK"); mk_.vertex_group = "옷아래"; mk_.invert_vertex_group = True
            print(f"옷 아래 살 숨김: {_s.name} 꼭짓점 {len(_hid)}개 ({_c.name} 밑)")
# 피부 실감·혈색(사용자 2026-12-05 '여자모델8도 얼굴혈색을 넣어줘'): 자세.blend 는 GLB 가 아니라 기타샷처럼 자동으로 안 들어갔음
#   → --모델(기본 여자아나운서8)의 <모델>.혈색.json 으로 피부결·살구색·볼·코끝 혈색을 인물 재질에만 입힘. --모델 없음 이면 끔
if opt("--모델", "여자아나운서8") != "없음":
    _ns = {}; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "피부실감.py"), encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], _ns)
    _ns["apply_all"](os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", "glb", opt("--모델", "여자아나운서8") + ".glb"),
                     mats={m for o in t.objects if o is not None and o.type == "MESH" and o.name.startswith("버스킹.") for m in o.data.materials if m})
from mathutils import Matrix
def eyes_now():
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    e = next((o for o in sc.objects if o.type == "MESH" and o.name.endswith("high-poly")), None)
    if e is None:                                                        # 눈 메시가 따로 없는 모델(3번 = 얼굴 결합 모델): 뼈대의 eye.L·eye.R 뼈 자리
        a_ = next(o for o in sc.objects if o.type == "ARMATURE"); return a_.matrix_world @ a_.pose.bones["eye.L"].head, a_.matrix_world @ a_.pose.bones["eye.R"].head
    ev = e.evaluated_get(dg); me = ev.to_mesh()
    P = [e.matrix_world @ v.co for v in me.vertices]; ev.to_mesh_clear()
    c = sum(P, V()) / len(P); ax = max(range(3), key=lambda i: max(p[i] for p in P) - min(p[i] for p in P))   # 두 눈이 벌어진 축으로 나눔
    A = [p for p in P if p[ax] > c[ax]]; B = [p for p in P if p[ax] <= c[ax]]
    return sum(A, V()) / len(A), sum(B, V()) / len(B)
def facedir():
    a_ = next(o for o in sc.objects if o.type == "ARMATURE"); h = a_.matrix_world @ a_.pose.bones["head"].head
    e1, e2 = eyes_now(); f = (e1 + e2) / 2 - h; f.z = 0; return f.normalized()
f0 = facedir(); want = math.radians(float(opt("--얼굴방위", "-25")))      # 얼굴이 사진 카메라(-y)에서 몇 도 돌아 보게 할지
rot = want - math.atan2(f0.x, -f0.y); R = Matrix.Rotation(rot, 4, "Z")
IMP = {o.name for o in t.objects if o is not None and o.type not in ("CAMERA", "LIGHT")}
for o in list(sc.objects):
    if o.parent is None and o.name in IMP:
        o.matrix_world = R @ o.matrix_world
bpy.context.view_layer.update()
if opt("--바이올린재질", "1") != "0":                                     # 실제 같은 바이올린 재질 (사용자 2026-12-04, 실사3D/바이올린재질.py)
    _vp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "바이올린재질.py"); _VM = {"__file__": _vp}; exec(open(_vp, encoding="utf-8").read(), _VM); _VM["apply"](sc)
if DOME and float(opt("--옷광택", "0.3")) < 1:                          # 핀 조명에 드레스가 비닐처럼 번들거림 → 천처럼 무광(사용자 2026-12-06 '번들거림 줄이고')
    DOMEM["matte_cloth"]([o for o in sc.objects if o.name in IMP], float(opt("--옷광택", "0.3")))
if DOME and float(opt("--머리윤기", "0")) > 0:                            # 머리카락 윤기(사용자 2026-12-07, 0.6 = 돔 영상에 쓴 값)
    DOMEM["gloss_hair"]([o for o in sc.objects if o.name in IMP], float(opt("--머리윤기", "0")))
arm = next(o for o in sc.objects if o.type == "ARMATURE"); MW = arm.matrix_world; pb = arm.pose.bones
eL, eR = eyes_now()
headc = MW @ pb["head"].head; headc = V((headc.x, headc.y, (eL.z + eR.z) / 2))
cam_side = V((0, -1, 0)); EYE = eL if (eL - eR).dot(V((1, 0, 0))) > 0 else eR   # 사진 카메라 쪽(+x 쪽 = 바이올린 반대) 눈
face = ((eL + eR) / 2 - headc); face.z = 0; face = face.normalized()     # 얼굴이 보는 쪽
vio = next(o for o in sc.objects if o.name.startswith("바이올린") and o.type == "EMPTY")
vp_ = [c.matrix_world @ V(b) for c in vio.children for b in c.bound_box]; VC = sum(vp_, V()) / len(vp_)
CH = V((0.0, 0.0, (MW @ pb["neck01"].head).z - 0.12)).lerp(VC, 0.4)      # 끝 화면 가운데: 어깨·바이올린 (상반신이 다 들어오게)
print("눈", EYE[:], "얼굴방향", face[:], "바이올린", VC[:])
# ── 카메라 길
cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = float(opt("--렌즈", "50")); cam.data.clip_start = 0.01; cam.data.dof.use_dof = True; cam.data.sensor_width = 36
az0 = math.atan2(face.x, -face.y)                                        # 얼굴 방향의 방위각 (0 = 사진 카메라 쪽 -y)
A0, A1 = (math.radians(float(x)) for x in opt("--돌기", "0,360" if (RING or BISTRO or DOME or FOREST or YHD or POND) else "0,35").split(","))   # 둥근 무대면 기본 360° — 끝에 다시 얼굴(사용자 결정 2026-12-04)      # 얼굴 정면 기준 각도
D0, D1 = float(opt("--시작거리", "1.7")), float(opt("--끝거리", "1.7"))   # 가장 가까이도 상반신(사용자 결정 2026-12-04 '최대 근접은 상반신으로') — 눈에서 빠지는 예전 샷은 --시작거리 0.09
DM = float(opt("--가운데거리", "2.2"))                                    # 상반신에서 시작하면 돌면서 가운데쯤 조금 물러났다(허리 위까지) 다시 상반신으로
FAR = D0 >= 0.8
def ease(x): return x * x * (3 - 2 * x)
def camat(t):
    e = ease(t); u = 1 - (1 - t) ** (3.0 if RING else 2.2)              # 처음엔 빠르게 빠지다 천천히
    if RING and not FAR: e = ease(min(1.0, max(0.0, (t - 0.22) / 0.78)))   # 눈에서 시작할 때: 충분히 빠진 뒤에 돌기 시작(가까이서 돌면 바이올린이 렌즈를 가림)
    if FAR:
        d = D0 + (D1 - D0) * ease(t) + (DM - min(D0, D1)) * math.sin(math.pi * e)
        tgt = CH
    else:
        d = D0 * (D1 / D0) ** u
        tgt = EYE.lerp(CH, ease(min(1, t * 1.6)))
    az = az0 + A0 + (A1 - A0) * e
    el = math.radians(4 + 6 * e)
    off = V((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    return tgt + off * d, tgt
# ── 컷 촬영(사용자 2026-12-04 '전신샷 등 다이나믹 촬영'): --컷 <컷.json> — 곡 악절에 맞춰 컷마다 카메라가 다르게 움직임
#   컷.json = [{"끝": 초, "대상": ["전신","얼굴"], "방위": [도,도], "높이각": [도,도], "거리": [m,m], "렌즈": [mm,mm], "조리개": f, "흔들림": 0~1}, ...]
#   방위 0 = 얼굴 정면, 대상 = 전신 · 무릎위(무릎~머리 가운데, 사용자 2026-12-10 최대 줌 규칙) · 상반신 · 얼굴 · 바이올린 · 발, 시작은 앞 컷의 끝(첫 컷은 0초)
#   렌즈는 컷마다 여러 종류 사용 가능(사용자 2026-12-05): 24~28 광각 · 32~40 전경 · 50~60 표준 · 85 망원, [시작,끝] 다르면 줌
CUTS = json.load(open(opt("--컷", ""), encoding="utf-8")) if opt("--컷", "") else None
SPOT = {"얼굴": (eL + eR) / 2, "상반신": CH, "바이올린": VC, "전신": V((0, 0, headc.z * 0.55)), "무릎위": V((0, 0, headc.z * 0.70)), "발": V((0, 0, 0.35))}
_arm = next((o for o in sc.objects if o.type == "ARMATURE"), None)
if _arm and "finger3-1.L" in _arm.pose.bones: SPOT["왼손"] = _arm.matrix_world @ _arm.pose.bones["finger3-1.L"].head   # 왼손 운지 가까이(컷 대상 "왼손")
FOC = [None]
def _path(P, k):                                                     # 점이 셋 이상이면 부드러운 곡선(캣멀롬)으로 지나감 — 연꽃 위를 나는 비행 컷(사용자 2026-12-10)
    P = [V(p) for p in P]
    if len(P) <= 2: return P[0].lerp(P[-1], k)
    n = len(P) - 1; f = min(n - 1e-6, max(0.0, k * n)); i = int(f); u = f - i
    p0, p1, p2, p3 = P[max(0, i - 1)], P[i], P[i + 1], P[min(n, i + 2)]
    return 0.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
def cutat(T):
    s0 = 0.0
    for i, c in enumerate(CUTS):
        if T <= c["끝"] or i == len(CUTS) - 1:
            x = min(1.0, max(0.0, (T - s0) / max(1e-6, c["끝"] - s0))); k = 0.55 * x + 0.45 * ease(x)   # 컷 안에서 멈추지 않고 계속 움직임
            L = lambda key, d: (c.get(key, [d, d])[0] + (c.get(key, [d, d])[-1] - c.get(key, [d, d])[0]) * k)
            tg = c.get("대상", ["상반신"]); tgt = SPOT[tg[0]].lerp(SPOT[tg[-1]], k)
            az = az0 + math.radians(L("방위", 0)); el = math.radians(L("높이각", 6)); d = L("거리", 2.5)
            sh = c.get("흔들림", 0.0) * 0.012                              # 손에 든 카메라처럼 아주 조금
            tgt = tgt + V((math.sin(T * 1.7) * sh, math.cos(T * 1.3) * sh, math.sin(T * 2.1 + 1) * sh))
            off = V((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
            loc = tgt + off * d
            if "위치" in c:                                                # 무대 좌표로 정한 카메라 길(천장 크레인·드론 상승, 사용자 2026-12-06 돔 극장)
                kk = x if c.get("속도") == "일정" else k                   # 비행(FPV)은 일정한 빠르기로
                loc = _path(c["위치"], kk); tgt = _path(c["보기"], kk) if "보기" in c else tgt
            FOC[0] = SPOT[c["초점"][0]].lerp(SPOT[c["초점"][-1]], ease(x)) if "초점" in c else None   # 랙포커스: 카메라는 두고 초점만 옮김
            return loc, tgt, L("렌즈", 50), c.get("조리개", 2.8), i
        s0 = c["끝"]
# ── 역광: 빛때(TL)에 카메라→바이올린→빛 한 줄
TL = float(opt("--빛때", "0.55")); cL, tL = camat(TL)
AIM = VC + V((0, 0, float(opt("--빛높이", "0.07"))))                    # 바이올린 몸통 바로 위(바이올린과 얼굴 사이 틈)로 새어 나오게
ld = (AIM - cL).normalized(); LP = AIM + ld * float(opt("--빛거리", "2.2"))
bpy.ops.mesh.primitive_uv_sphere_add(radius=float(opt("--해크기", "0.1")), location=LP); sun = bpy.context.object; sun.name = "역광해"
m = bpy.data.materials.new("역광해"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.78, 0.5, 1); em.inputs["Strength"].default_value = float(opt("--해밝기", "400"))
oo = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], oo.inputs[0]); sun.data.materials.append(m)
sun.visible_shadow = False
BACK = opt("--역광", "0") != "0"                                         # --역광 0: 역광 빛 없이(사용자 2026-12-04 '빛은 역광으로 안 비쳐도 됨')
if not BACK: sun.hide_render = True
pl = bpy.data.objects.new("역광빛", bpy.data.lights.new("역광빛", "POINT")); pl.data.energy = float(opt("--역광세기", "900")); pl.data.color = (1.0, 0.8, 0.55)
pl.data.shadow_soft_size = 0.15; pl.location = LP; sc.collection.objects.link(pl); pl.hide_render = not BACK
def _light(nm, kind, energy, size, loc, aim, col):
    L_ = bpy.data.objects.new(nm, bpy.data.lights.new(nm, kind)); L_.data.energy = energy; L_.data.color = col
    if kind == "AREA": L_.data.size = size
    else: L_.data.shadow_soft_size = size
    L_.location = loc; L_.rotation_euler = (aim - loc).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(L_); return L_
if opt("--조명", "렘브란트") == "렘브란트":
    # 렘브란트 조명 (사용자 2026-12-04 '조명은 렘브란트 조명으로 주인공을 비춰줘'): 주인공 기준으로 고정(카메라가 돌아도 빛은 그대로)
    #  · 주광: 얼굴 정면에서 주인공 오른쪽(바이올린 반대)으로 --주광각 55°, 위로 --주광높이 45°, 작은 창(0.45m) → 뚜렷한 그림자, 반대쪽 뺨에 빛 세모
    #  · 보조광: 반대쪽 앞에서 아주 약하게(주광의 1/20, 그림자 쪽이 까맣게 뭉개지지만 않게), 머리·어깨 뒤 테두리 빛, 주변(월드) 빛은 낮춤
    up_ = V((0, 0, 1)); right = face.cross(up_).normalized()
    ka = math.radians(float(opt("--주광각", "55"))); ke = math.radians(float(opt("--주광높이", "45")))
    kd = (face * math.cos(ka) + right * math.sin(ka)); kd = (kd * math.cos(ke) + up_ * math.sin(ke)).normalized()
    KE = float(opt("--주광", "130"))
    _light("주광", "AREA", KE, 0.45, headc + kd * 1.6, headc + V((0, 0, -0.05)), tuple(float(v) for v in opt("--주광색", "1.0,0.88,0.72").split(",")))
    fd = (face * 0.8 - right * 0.6 + up_ * 0.05).normalized()
    _light("보조광", "AREA", KE / float(opt("--보조비", "20")), 2.0, headc + fd * 2.2, headc, (0.85, 0.88, 1.0))
    rd = (-face * 1.0 - right * 0.3 + up_ * 1.0).normalized()
    _light("테두리빛", "AREA", KE * 0.35, 0.6, headc + rd * 1.5, headc + V((0, 0, -0.15)), (1.0, 0.85, 0.65))
    if not (BISTRO or DOME or FOREST or YHD or POND): wd.node_tree.nodes["Background"].inputs[1].default_value = float(opt("--주변빛", "0.04"))
    for o_ in sc.objects:                                                # 배경 사진 판이 주인공을 사방에서 비추면 그림자가 사라짐 → 사진은 보이기·반사만, 빛은 안 줌
        if o_.name.startswith("사진"): o_.visible_diffuse = False
else:
    fl = bpy.data.objects.new("얼굴채움", bpy.data.lights.new("얼굴채움", "AREA")); fl.data.energy = float(opt("--채움", "60")); fl.data.size = 1.5; fl.data.color = (1.0, 0.92, 0.85)
    fl.location = headc + V((-0.6, -1.6, 0.4)); fl.rotation_euler = (headc - fl.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(fl)
    if float(opt("--얼굴주광", "0")) > 0:   # 얼굴 입체감(사용자 2026-12-10 '조명이랑 피부부터 고쳐서'): 채움을 줄이고 옆 위에서 작은 빛 → 코·볼·턱 밑에 그림자
        up_ = V((0, 0, 1)); fc = V((0, -1, 0)); rt = fc.cross(up_).normalized()
        ka = math.radians(float(opt("--주광각", "50"))); ke = math.radians(float(opt("--주광높이", "35")))
        kd = (fc * math.cos(ka) + rt * math.sin(ka)); kd = (kd * math.cos(ke) + up_ * math.sin(ke)).normalized()
        _light("얼굴주광", "AREA", float(opt("--얼굴주광", "0")), 0.5, headc + kd * 1.6, headc + V((0, 0, -0.05)), (1.0, 0.9, 0.78))
print("역광 자리", LP[:])
# ── 빛 번짐(합성): 안개빛 + 빛줄기
sc.use_nodes = True; ct = sc.node_tree if hasattr(sc, "node_tree") and sc.node_tree else None
try:
    if ct is None:
        ct = bpy.data.node_groups.new("합성", "CompositorNodeTree"); sc.compositing_node_group = ct
    ct.nodes.clear(); rl = ct.nodes.new("CompositorNodeRLayers")
    g1 = ct.nodes.new("CompositorNodeGlare"); g2 = ct.nodes.new("CompositorNodeGlare")
    for g, ty in ((g1, "FOG_GLOW"), (g2, "STREAKS")):
        if hasattr(g, "glare_type"): g.glare_type = ty
        else: g.inputs["Type"].default_value = "Fog Glow" if ty == "FOG_GLOW" else "Streaks"
    for g, th, mx in ((g1, 1.0, 1.0), (g2, 8.0, float(opt("--빛줄기", "0")))):
        for k, v in (("threshold", th), ("mix", mx)):
            if hasattr(g, k): setattr(g, k, v if k == "threshold" else v - 1 if False else v)
        if "Threshold" in g.inputs: g.inputs["Threshold"].default_value = th
        if "Strength" in g.inputs: g.inputs["Strength"].default_value = mx
    out = ct.nodes.new("CompositorNodeComposite") if hasattr(bpy.types, "CompositorNodeComposite") else ct.nodes.new("NodeGroupOutput")
    if out.bl_idname == "NodeGroupOutput": ct.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    ct.links.new(rl.outputs["Image"], g1.inputs["Image"]); ct.links.new(g1.outputs["Image"], g2.inputs["Image"]); ct.links.new(g2.outputs["Image"], out.inputs[0])
    print("빛 번짐 켬")
except Exception as ex: print("빛 번짐 실패(무시):", ex)
# ── 연주 움직임 (사용자 2026-12-04, 실사3D/바이올린_움직임.py: 활 긋기·몸 흔들림·고개와 눈·숨쉬기)
MOVE = None
if opt("--움직임", "1") != "0":
    _mp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "바이올린_움직임.py"); _M = {"__file__": _mp}; exec(open(_mp, encoding="utf-8").read(), _M)
    MOVE = _M["setup"](sc, opt)
# ── 한 장 찍기
def frame(t, path):
    for tm in WAVE_T: tm.outputs[0].default_value = t * float(opt("--초", "5")) * float(opt("--물결빠르기", "0.35"))
    if MOVE: MOVE(t * float(opt("--초", "5")) + float(opt("--곡시작", "0")))
    if opt("--손목보기", "0") == "1":                                   # 오른손목 꺾임 각도 재기(사용자 2026-12-07 '오른쪽 손목이 저정도 꺾인게 맞는지')
        bpy.context.view_layer.update()
        for a_ in [o for o in bpy.context.scene.objects if o.type == "ARMATURE" and "wrist.R" in o.pose.bones]:
            P_ = a_.pose.bones; fa = (a_.matrix_world.to_3x3() @ P_["lowerarm02.R"].matrix.to_3x3()); hd = (a_.matrix_world.to_3x3() @ P_["wrist.R"].matrix.to_3x3())
            B_ = a_.data.bones; fa0 = B_["lowerarm02.R"].matrix_local.to_3x3(); hd0 = B_["wrist.R"].matrix_local.to_3x3()
            Rr = (fa.inverted() @ hd) @ (fa0.inverted() @ hd0).inverted()        # 차렷 자세 대비 손이 아래팔에 대해 돈 것(아래팔 좌표)
            ax, ang = Rr.to_quaternion().to_axis_angle(); hy0 = (fa0.inverted() @ hd0).col[1].normalized(); hyn = Rr @ hy0
            print("손목 t=%.2f초 꺾임 %.0f° (축 %s) 손끝방향 앞뒤 %.0f° 옆 %.0f°" % (t * float(opt("--초", "5")), math.degrees(ang), tuple(round(x, 2) for x in ax),
                  math.degrees(math.atan2(hyn.z, hyn.y)) - math.degrees(math.atan2(hy0.z, hy0.y)), math.degrees(math.atan2(hyn.x, hyn.y)) - math.degrees(math.atan2(hy0.x, hy0.y))), flush=True)
    if CUTS:
        loc, tgt, lens_, fst_, ci = cutat(t * float(opt("--초", "5"))); cam.data.lens = lens_
    else:
        loc, tgt = camat(float(opt("--고정", "-1")) if float(opt("--고정", "-1")) >= 0 else t)
    cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    fwd = (AIM - loc).normalized(); to = (LP - loc).normalized(); c = fwd.dot(to)   # 빛이 바이올린 틈 바로 뒤에 올수록
    ang = math.degrees(math.acos(max(-1, min(1, c))))
    k = max(0.0, 1 - ang / float(opt("--번짐각", "7")))                  # 빛이 화면 가운데 가까울수록 환하게
    sc.view_settings.exposure = EXP0 + (float(opt("--번짐", "1.2")) * k * k if BACK else 0)
    fdist = (EYE - loc).length if t < 0.5 else (CH + V((0, -0.1, 0.25)) - loc).length
    cam.data.dof.focus_distance = fdist; F0, F1 = (float(x) for x in opt("--조리개", "1.4,1.8").split(",")); cam.data.dof.aperture_fstop = F0 + (F1 - F0) * ease(t)   # 작을수록 배경이 흐림
    if CUTS: cam.data.dof.focus_distance = ((FOC[0] if FOC[0] is not None else tgt) - loc).length; cam.data.dof.aperture_fstop = fst_
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    print(f"장 t={t:.3f} 빛각 {ang:.1f}° 노출 {sc.view_settings.exposure:+.2f}", flush=True)
FPS = 24; NF = int(float(opt("--초", "5")) * FPS)
if opt("--시험", ""):
    for x in opt("--시험", "").split(","): frame(float(x), os.path.join(folder, f"시험_{float(x):.2f}.png"))
else:
    fd = os.path.join(folder, "장"); os.makedirs(fd, exist_ok=True)
    for i in range(int(opt("--시작장", "0")), min(int(opt("--끝장", str(NF - 1))), NF - 1) + 1):
        out_ = os.path.join(fd, f"{i:04d}.png")
        if os.path.exists(out_): continue
        frame(i / (NF - 1), out_)
print("끝")
