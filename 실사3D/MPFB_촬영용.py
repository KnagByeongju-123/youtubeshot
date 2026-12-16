"""MPFB(MakeHuman) 인물 .blend → 촬영 도구(기타샷.py 등)용 GLB (사용자 2026-12-04 '기타연주는 기존 여자모델4 참조')
   MPFB 기본 뼈대 이름을 우리 도구 이름으로 바꿈 (rocketbox_변환.py 와 같은 이름):
     root→Hips, spine03→Spine, spine01→Chest, neck01→Neck, head→Head, jaw→Jaw, shoulder01→Shoulder(쇄골 clavicle 로 하면 기타샷의 어깨 들기가 목 옆 티셔츠 깃을 끌어올렸음), upperarm01→UpperArm,
     lowerarm01→ForeArm, wrist→Hand, finger1-1~3→Thumb1~3, finger2→Index, 3→Middle, 4→Ring, 5→Little,
     upperleg01→UpperLeg, lowerleg01→LowerLeg, foot→Foot, toe1-1→Toes  (나머지 뼈 — 비틀림 뼈 upperarm02 등 — 는 그대로 따라감)
   자세는 처음 모양(A 자세)으로 되돌려 내보냄
   사용: .bpy_venv/bin/python -I 실사3D/MPFB_촬영용.py <인물.blend> <결과.glb> [--표정키] [--ARKit전부(ARKit 52가지 이름 그대로도, Audio2Face 용)]
   --표정키 (사용자 2026-12-04 '얼굴표정과 자연스러운 움직임, 눈 깜빡임도'): MPFB 얼굴 움직임(ARKit faceunits01, CC0)을 얼굴·눈썹·속눈썹·이·혀에 넣고
     촬영 도구가 쓰는 이름(Rocketbox 와 같은 이름)으로 묶어 굳힘: Blink·HB_07_MouthSmile·AU_06_CheekRaiser·AU_01_InnerBrowRaiser·AU_25_LipsPart·
     MouthOpen·MouthWide·MouthRound·AU_18_LipPuckerer·AU_22_LipFunneler·AK_32_MouthFunnel·AU_24_LipPressor·AU_10_UpperLipRaiser(윗입술 올림)
     입을 벌릴 때 입속 살이 턱 피부를 뚫고 나오지 않게 표정키를 고침(2026-12-09)
   --이내림 0.003 : 이·혀를 3mm 아래로 (얼굴을 고친 모델에서 윗니가 윗입술에 숨을 때, 2026-12-09)
   --피부그림 <png> (사용자 2026-12-04 '입술 선홍빛, 최신 립스틱'): 몸 피부 그림을 바꿔 끼움 — 실사3D/립스틱.py 로 입술을 칠한 그림
     (원래 그림 꺼내기: --피부그림꺼내기 <png> 를 주면 저장만 하고 끝)
   --모양 "mouth-upperlip-volume-incr=0,mouth-lowerlip-volume-incr=0.05" (사용자 2026-12-04 '입술이 너무 도톰함'): 몸 모양 키(MakeHuman 얼굴 조절) 값을 바꿈
   --옷벗기 (사용자 2026-12-04 '테스트로 의상없는 단색 마네킹처럼'): 옷·신발을 지우고 옷 밑을 숨기던 몸 가림(MASK Delete.*)도 뺌 → 그다음 마네킹_만들기.py 로 한 색
   --별스티커 (사용자 2026-12-04 '얼굴에 빛나는 은색 별 빛 스티커' → '검은색 별무리 스티커가 낫겠어'): 왼쪽 광대(앞머리에 안 가린 쪽)에 검은 별무리 7개
     (반짝이는 검은 에나멜, --별색 은색 = 예전 은색 별 3개) — 머리 뼈에 붙고, 표정(웃음 등)마다 볼을 따라 움직임
     자리·크기 --별자리 0.047,1.512(옆 m, 높이 m) --별크기 0.0075
     glTF 는 모양 바꿈(MASK·SUBSURF)이 있으면 모양키를 버림 → 모양 바꿈을 미리 굳힌 메시에 모양키를 다시 만듦(BLENDER_USER_RESOURCES 필요)"""
import bpy, sys, re, os
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
src, dst = a[0], a[1]
bpy.ops.wm.open_mainfile(filepath=src)
for o in list(bpy.data.objects):
    if o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
for pb in arm.pose.bones: pb.matrix_basis.identity()
FING = {"1": "Thumb", "2": "Index", "3": "Middle", "4": "Ring", "5": "Little"}
FIX = {"root": "Hips", "spine03": "Spine", "spine01": "Chest", "neck01": "Neck", "head": "Head", "jaw": "Jaw"}
SIDE = {"shoulder01": "Shoulder", "upperarm01": "UpperArm", "lowerarm01": "ForeArm", "wrist": "Hand",
        "upperleg01": "UpperLeg", "lowerleg01": "LowerLeg", "foot": "Foot", "toe1-1": "Toes"}
def newname(n):
    if n in FIX: return FIX[n]
    m = re.match(r"(.+)\.([LR])$", n)
    if not m: return n
    part, sd = m.groups()
    f = re.match(r"finger(\d)-(\d)$", part)
    if f: return f"{FING[f.group(1)]}{f.group(2)}.{sd}"
    return SIDE[part] + f".{sd}" if part in SIDE else n
ren = {b.name: newname(b.name) for b in arm.data.bones if newname(b.name) != b.name}
for b in arm.data.bones:
    if b.name in ren: b.name = ren[b.name]          # 블렌더가 정점 그룹 이름도 같이 바꿈
for o in bpy.data.objects:
    if o.type == "MESH":
        for g in o.vertex_groups:
            if g.name in ren: g.name = ren[g.name]
print("뼈 이름 바꿈", len(ren))
bpy.context.view_layer.update()
FACE = {"Blink": {"eyeBlinkLeft": 1, "eyeBlinkRight": 1},
        "HB_07_MouthSmile": {"mouthSmileLeft": 0.8, "mouthSmileRight": 0.8},
        "AU_06_CheekRaiser": {"cheekSquintLeft": 0.8, "cheekSquintRight": 0.8, "eyeSquintLeft": 0.3, "eyeSquintRight": 0.3},
        "AU_01_InnerBrowRaiser": {"browInnerUp": 1},
        "AU_25_LipsPart": {"jawOpen": 0.25, "mouthClose": -0.1},
        "MouthOpen": {"jawOpen": 0.6}, "MouthWide": {"mouthStretchLeft": 0.6, "mouthStretchRight": 0.6, "jawOpen": 0.1},
        "MouthRound": {"mouthFunnel": 0.6, "jawOpen": 0.15}, "AU_18_LipPuckerer": {"mouthPucker": 1}, "AU_22_LipFunneler": {"mouthFunnel": 1},
        "AK_32_MouthFunnel": {"mouthFunnel": 0.7}, "AU_24_LipPressor": {"mouthPressLeft": 0.8, "mouthPressRight": 0.8},
        "AU_10_UpperLipRaiser": {"mouthUpperUpLeft": 0.7, "mouthUpperUpRight": 0.7}}   # 윗입술 올림 → 말할 때 윗니가 보이게 (사용자 2026-12-09 '아랫 이빨만 보임')
ARKIT52 = ["eyeBlinkLeft", "eyeLookDownLeft", "eyeLookInLeft", "eyeLookOutLeft", "eyeLookUpLeft", "eyeSquintLeft", "eyeWideLeft",
           "eyeBlinkRight", "eyeLookDownRight", "eyeLookInRight", "eyeLookOutRight", "eyeLookUpRight", "eyeSquintRight", "eyeWideRight",
           "jawForward", "jawLeft", "jawRight", "jawOpen", "mouthClose", "mouthFunnel", "mouthPucker", "mouthLeft", "mouthRight",
           "mouthSmileLeft", "mouthSmileRight", "mouthFrownLeft", "mouthFrownRight", "mouthDimpleLeft", "mouthDimpleRight",
           "mouthStretchLeft", "mouthStretchRight", "mouthRollLower", "mouthRollUpper", "mouthShrugLower", "mouthShrugUpper",
           "mouthPressLeft", "mouthPressRight", "mouthLowerDownLeft", "mouthLowerDownRight", "mouthUpperUpLeft", "mouthUpperUpRight",
           "browDownLeft", "browDownRight", "browInnerUp", "browOuterUpLeft", "browOuterUpRight", "cheekPuff", "cheekSquintLeft",
           "cheekSquintRight", "noseSneerLeft", "noseSneerRight", "tongueOut"]
if "--ARKit전부" in a:   # --표정키 와 함께: ARKit 52가지를 이름 그대로 표정키로도 굳힘 → Audio2Face(실사3D/오디오투페이스.py) 값을 그대로 넣음 (2026-12-16)
    FACE.update({n: {n: 1.0} for n in ARKIT52})
if "--옷벗기" in a:
    KEEP = ("body", "high-poly", "eyebrow", "eyelash", "teeth", "tongue", "bob", "hair", "ponytail", "braid", "short0", "long0", "afro")
    for o in [o for o in bpy.data.objects if o.type == "MESH" and not any(k in o.name.lower() for k in KEEP)]:
        print("옷 지움:", o.name); bpy.data.objects.remove(o)
    for o in bpy.data.objects:
        if o.type == "MESH":
            for m in [m for m in o.modifiers if m.type == "MASK" and m.name.startswith("Delete.")]: o.modifiers.remove(m)
if "--모양" in a:
    _bd = next(o for o in bpy.data.objects if o.name.endswith(".body")); _kb = _bd.data.shape_keys.key_blocks
    for it in a[a.index("--모양") + 1].split(","):
        k_, v_ = it.split("="); k_ = k_.strip()
        if k_ in _kb: print("모양", k_, round(_kb[k_].value, 3), "→", v_); _kb[k_].value = float(v_)
        else: print("모양 키 없음(무시):", k_)
if "--별스티커" in a:
    import bmesh, math, mathutils
    V_ = mathutils.Vector
    _bd = next(o for o in bpy.data.objects if o.name.endswith(".body")); bpy.context.view_layer.update()
    sx_, sz_ = (float(t) for t in (a[a.index("--별자리") + 1] if "--별자리" in a else "0.047,1.512").split(","))
    R0 = float(a[a.index("--별크기") + 1]) if "--별크기" in a else 0.0075
    BLACK = (a[a.index("--별색") + 1] if "--별색" in a else "검정") == "검정"   # 사용자 2026-12-04 '검은색 별무리 스티커가 낫겠어' (은색은 --별색 은색)
    mt = bpy.data.materials.new("검은별" if BLACK else "은색별"); mt.use_nodes = True; bs_ = mt.node_tree.nodes["Principled BSDF"]
    if BLACK:                                                        # 반짝이는 검은 에나멜 스티커
        bs_.inputs["Base Color"].default_value = (0.012, 0.012, 0.014, 1); bs_.inputs["Roughness"].default_value = 0.12; bs_.inputs["Coat Weight"].default_value = 0.6
    else:
        bs_.inputs["Base Color"].default_value = (0.86, 0.87, 0.92, 1); bs_.inputs["Metallic"].default_value = 1.0; bs_.inputs["Roughness"].default_value = 0.16
        bs_.inputs["Emission Color"].default_value = (0.9, 0.92, 1.0, 1); bs_.inputs["Emission Strength"].default_value = 0.35   # 은은하게 빛남
    dg_ = bpy.context.evaluated_depsgraph_get(); sc_ = bpy.context.scene
    STARS = ((0.0, 0.0, R0, 8), (0.013, 0.011, R0 * 0.42, -14), (0.019, -0.002, R0 * 0.3, 20)) if not BLACK else \
            ((0.0, 0.0, R0 * 0.8, 8), (0.010, 0.009, R0 * 0.5, -14), (0.017, 0.016, R0 * 0.32, 22), (0.008, -0.010, R0 * 0.38, 30),
             (0.018, 0.002, R0 * 0.26, -5), (-0.009, -0.008, R0 * 0.24, 15), (0.022, 0.022, R0 * 0.2, 0))   # 별무리: 광대에서 눈꼬리 쪽으로 흩어짐
    for dx, dz, r_, rot_ in STARS:
        hit, loc, nor, *_ = sc_.ray_cast(dg_, V_((sx_ + dx, -1.0, sz_ + dz)), V_((0, 1, 0)))
        if not hit: print("  별 자리 못 찾음", dx, dz); continue
        bm = bmesh.new(); top, bot = [], []
        for i in range(10):
            ang = math.radians(90 + rot_ + i * 36); rr = r_ if i % 2 == 0 else r_ * 0.45
            top.append(bm.verts.new((rr * math.cos(ang), rr * math.sin(ang), 0.0004))); bot.append(bm.verts.new((rr * math.cos(ang), rr * math.sin(ang), -0.0002)))
        bm.faces.new(top); bm.faces.new(list(reversed(bot)))
        for i in range(10): bm.faces.new((top[i], top[(i + 1) % 10], bot[(i + 1) % 10], bot[i]))
        me_ = bpy.data.meshes.new("은색별"); bm.to_mesh(me_); bm.free(); me_.materials.append(mt)
        st = bpy.data.objects.new("은색별스티커", me_); bpy.context.scene.collection.objects.link(st)
        n_ = V_(nor).normalized(); st.matrix_world = mathutils.Matrix.Translation(loc + n_ * 0.0004) @ V_((0, 0, 1)).rotation_difference(n_).to_matrix().to_4x4()
        bpy.context.view_layer.update(); mw_ = st.matrix_world.copy()
        st.parent = arm; st.matrix_world = mw_
        vg = st.vertex_groups.new(name="Head"); vg.add(list(range(len(me_.vertices))), 1.0, "REPLACE")
        st.modifiers.new("Armature", "ARMATURE").object = arm
        print("  별 스티커", tuple(round(v, 3) for v in loc), "크기", round(r_ * 1000, 1), "mm")
if "--피부그림꺼내기" in a or "--피부그림" in a:
    _bd = next(o for o in bpy.data.objects if o.name.endswith(".body"))
    def _walk(nt):                                                   # MPFB 피부 재질은 그림 노드가 묶음(그룹) 안에 있음
        for n in nt.nodes:
            if n.type == "TEX_IMAGE" and n.image and "diffuse" in n.image.name.lower(): yield n
            elif n.type == "GROUP" and n.node_tree: yield from _walk(n.node_tree)
    _imgs = [n for m in _bd.data.materials if m and m.use_nodes for n in _walk(m.node_tree)]
    if "--피부그림꺼내기" in a:
        o_ = _imgs[0].image; im_ = bpy.data.images.new("꺼냄", *o_.size); im_.pixels.foreach_set(o_.pixels[:])
        im_.filepath_raw = a[a.index("--피부그림꺼내기") + 1]; im_.file_format = "PNG"; im_.save(); print("피부 그림 저장:", im_.filepath_raw); sys.exit(0)
    _new = bpy.data.images.load(os.path.abspath(a[a.index("--피부그림") + 1])); _new.pack()
    for n in _imgs: n.image = _new
    print("피부 그림 바꿈:", len(_imgs))
if "--표정키" in a:
    import addon_utils, numpy as np
    addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
    from bl_ext.user_default.mpfb.services.faceservice import FaceService
    body = next(o for o in bpy.data.objects if o.name.endswith(".body"))
    FaceService.load_targets(body, load_microsoft_visemes=False, load_arkit_faceunits=True); FaceService.interpolate_targets(body)
    dg = bpy.context.evaluated_depsgraph_get()
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys]:
        kb = o.data.shape_keys.key_blocks
        use = {k: {n: w for n, w in m.items() if n in kb} for k, m in FACE.items()}
        use = {k: m for k, m in use.items() if m}
        if not use: continue
        arms = [m for m in o.modifiers if m.type == "ARMATURE"]
        for m in arms: m.show_viewport = False
        base_v = {k.name: k.value for k in kb}
        def coords():
            bpy.context.view_layer.update(); ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh()
            c = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", c); ev.to_mesh_clear(); return c
        B = coords(); shapes = {}
        for k, m in use.items():
            for n, w in m.items():
                if w < 0: kb[n].slider_min = -1.0
                kb[n].value = base_v[n] + w
            shapes[k] = coords()
            for n in m: kb[n].value = base_v[n]
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        nm = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get())
        if len(nm.vertices) * 3 != len(B): print("  점 수가 다름, 건너뜀", o.name); continue
        mats = list(o.data.materials); o.data = nm
        if not nm.materials: [nm.materials.append(m_) for m_ in mats]
        for m in list(o.modifiers):
            if m.type != "ARMATURE": o.modifiers.remove(m)
        for m in arms: m.show_viewport = True
        o.shape_key_add(name="Basis", from_mix=False)
        for k, c in shapes.items():
            if np.abs(c - B).max() < 1e-5: continue
            sk = o.shape_key_add(name=k, from_mix=False); sk.data.foreach_set("co", c); sk.slider_min = -1.0; sk.value = 0.0   # 새 키는 값 1 로 생겨 모든 표정이 한꺼번에 켜졌음
        print("  표정키", o.name, len(nm.vertices), [k.name for k in o.data.shape_keys.key_blocks][1:])
if "--표정키" in a:      # 입속 뚫림 고치기 (사용자 2026-12-09 '빨간 점 고쳐줘'): 입을 벌리면 입 안쪽 살(몸 그물의 입속 UV 섬 u 0.75~0.93, v 0~0.14)이
    #   아랫입술 밑 피부와 겹쳐 비쳐 나와 빨간 점으로 보였음 (얼굴을 고친 1·10번) → 쉬는 얼굴·표정키마다 피부에 너무 가까운 입속 점을 피부 안쪽으로
    import numpy as np, mathutils
    from mathutils.bvhtree import BVHTree
    _bd = next(o for o in bpy.data.objects if o.name.endswith(".body")); _me = _bd.data; _kb = _me.shape_keys.key_blocks
    _uv = _me.uv_layers.active.data
    def _inner(p):
        us = [_uv[li].uv for li in p.loop_indices]
        return all(0.75 <= u.x <= 0.93 and 0.0 <= u.y <= 0.14 for u in us)
    _inf = [p for p in _me.polygons if _inner(p)]; _skf = [p for p in _me.polygons if not _inner(p)]
    _skv = {v for p in _skf for v in p.vertices}
    _inv = sorted({v for p in _inf for v in p.vertices} - _skv)            # 피부와 이어진 가장자리 점은 그대로 (입술 안쪽 이음매가 벌어지지 않게)
    _M = _bd.matrix_world; _Mi = _M.inverted(); _fix = 0
    if 50 < len(_inv) < 2000:
        # 입속 점이 가장 가까운 피부와 2.5mm 안이면(겹치거나 뚫고 나옴) 피부 안쪽 3mm 로 밀어 넣음 — 앞에서 보는 검사는 아랫입술 불룩한 곳 밑에 숨은 겹침을 못 찾았음
        #   입술 안쪽 이음매(입속과 피부가 만나는 점)에서 5mm 안의 점은 그대로 (원래 피부와 가까움)
        from mathutils.kdtree import KDTree
        _seam = sorted({v for p in _inf for v in p.vertices} & _skv)
        def _push(P, label, base=False):
            kd = KDTree(len(_seam))
            for j, i in enumerate(_seam): kd.insert(P[i], j)
            kd.balance()
            bvh = BVHTree.FromPolygons(P, [tuple(p.vertices) for p in _skf]); mv = {}
            for i in _inv:
                w = P[i]
                if kd.find(w)[2] < 0.005: continue
                loc, nor, fi, d = bvh.find_nearest(w)
                if loc is None or d > 0.0025: continue
                mv[i] = loc - nor.normalized() * 0.003 - w
            if mv: print("  입속 뚫림 고침", label, len(mv), "점")
            return mv
        _M3i = _Mi.to_3x3()
        mv = _push([_M @ v.co for v in _kb[0].data], "쉬는 얼굴")
        for i, dl in mv.items():                                          # 쉬는 얼굴에서 옮긴 만큼 모든 표정키도 같이 (표정 움직임은 그대로)
            for k in _kb: k.data[i].co += _M3i @ dl
            _me.vertices[i].co = _kb[0].data[i].co
        for k in _kb[1:]:
            W = [_M @ v.co for v in k.data]
            if max((W[i] - _M @ _kb[0].data[i].co).length for i in _inv) < 1e-3: continue
            for i, dl in _push(W, k.name).items(): k.data[i].co += _M3i @ dl
    else: print("  입속 UV 섬을 못 찾음(건너뜀)", len(_inv))
if "--이내림" in a:      # 이·혀를 아래로 (사용자 2026-12-09 '아랫 이빨만 보임'): 얼굴을 고친 1·10번은 이가 입술보다 높아 말할 때 윗니가 윗입술에 숨고 아랫니만 보였음
    import mathutils
    _d = float(a[a.index("--이내림") + 1])
    for o in [o for o in bpy.data.objects if o.type == "MESH" and any(t in o.name.lower() for t in ("teeth", "tongue"))]:
        dl = o.matrix_world.inverted().to_3x3() @ mathutils.Vector((0, 0, -_d))
        for v in o.data.vertices: v.co += dl
        if o.data.shape_keys:
            for k in o.data.shape_keys.key_blocks:
                for v in k.data: v.co += dl
        print("  이내림", o.name, _d, "m")
if "--표정키" in a and "--별스티커" in a:                            # 별이 볼을 따라 움직이게: 표정마다 가장 가까운 얼굴 꼭짓점이 움직인 만큼 별도 옮김 (웃으면 볼이 올라와 별이 피부에 묻혔음)
    import numpy as np, mathutils
    _bd = next(o for o in bpy.data.objects if o.name.endswith(".body")); _kb = _bd.data.shape_keys.key_blocks
    _B = np.array([v.co[:] for v in _kb[0].data]); _Mb = np.array(_bd.matrix_world)[:3, :3]
    for st in [o for o in bpy.data.objects if o.name.startswith("은색별스티커")]:
        Mi = np.array(st.matrix_world.inverted())[:3, :3]
        cen = np.array(_bd.matrix_world.inverted() @ (st.matrix_world @ mathutils.Vector(np.mean([v.co[:] for v in st.data.vertices], 0))))
        near = np.argsort(np.linalg.norm(_B - cen, axis=1))[:4]
        st.shape_key_add(name="Basis", from_mix=False)
        for k in _kb[1:]:
            dl = np.array([k.data[i].co[:] for i in near]).mean(0) - _B[near].mean(0)
            if np.abs(dl).max() < 1e-6: continue
            dloc = Mi @ (_Mb @ dl); sk = st.shape_key_add(name=k.name, from_mix=False); sk.value = 0.0; sk.slider_min = -1.0
            for v in sk.data: v.co = (np.array(v.co[:]) + dloc).tolist()
        print("  별 스티커 표정 따라감", st.name, len(st.data.shape_keys.key_blocks) - 1)
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", export_skins=True, export_morph=True, export_animations=False,
                          export_image_format="JPEG", export_jpeg_quality=90, export_morph_normal=False, export_morph_tangent=False, export_apply=True)
print("저장:", dst)
