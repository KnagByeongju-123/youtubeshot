"""삼중주 샘플샷 (사용자 2026-12-06 '바이올린 첼로 피아노 삼중주로 샷을 만들어줘' + 광장 사진 '여기를 무대로 써도되겠어' + '모델 3,4,8')
   한 사람씩(악기째) 투명 배경에 찍음 — 카메라는 광장 사진을 찍은 자리(높이 1.6m, 가로 화각 60°)와 같게, 사람은 제자리(원점·앞 = -y)에 두고
   카메라·해·그림자 받는 땅(광장 바닥·무대 판)을 그 사람 기준으로 옮김 → 삼중주_합성.py 가 사진 위에 먼 사람부터 얹음
   · 첼로: 앉은 자세(의자 0.46m), 다리 사이에 첼로(엔드핀은 바닥), 왼손 = 넥, 오른손 = 활(브리지와 지판 사이)
   · 피아노: 앉은 자세(벤치), 두 손은 건반 위(손바닥 아래, 손가락 살짝 굽힘)
   · 바이올린: 실사3D/바이올린합주/자세8.blend + 바이올린_움직임.py (한사람샷.py 와 같음)
   앉은 자세는 MPFB 뼈대를 우리 이름으로 바꾼 모델(여자모델2·3 고딕 — Hips·UpperArm·lowerarm02·Hand·UpperLeg·lowerleg02·Foot·Index1…)용
   사용: .bpy_venv/bin/python -I 실사3D/삼중주/삼중주샷.py -- --역 첼로|피아노|바이올린 --모델 <glb> --자리 x,y,z --돌림 도 --결과 <png> [--샘플 64] [--크기 2048x1144] [--맞춤검사]"""
import bpy, sys, os, math, json
from mathutils import Vector as V, Matrix, Quaternion
a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
ROOT = "/home/user/youtubeshot"; os.chdir(ROOT)
ROLE = opt("--역")
# ════════ 사람 불러오기
if ROLE == "바이올린":
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(opt("--자세", "실사3D/바이올린합주/자세8.blend"))); sc = bpy.context.scene
    for o in list(bpy.data.objects):
        if o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o)
    VM = {"__file__": "실사3D/바이올린재질.py"}; exec(open(VM["__file__"], encoding="utf-8").read(), VM); VM["apply"](sc)
    ns = {}; exec(open("실사3D/피부실감.py", encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], ns)
    ns["apply_all"]("models/glb/" + opt("--모델이름", "여자아나운서8") + ".glb", mats={m for o in sc.objects if o.type == "MESH" and o.name.startswith("버스킹.") for m in o.data.materials if m}, blush=1.5)
    BK = bpy.data.materials.new("검은플랫"); BK.use_nodes = True; _b = BK.node_tree.nodes["Principled BSDF"]
    _b.inputs["Base Color"].default_value = (0.010, 0.009, 0.010, 1); _b.inputs["Roughness"].default_value = 0.8
    for o in sc.objects:
        if o.type == "MESH" and "ballet_flats" in o.name:
            for k in range(len(o.data.materials)): o.data.materials[k] = BK
    mp = "실사3D/바이올린_움직임.py"; M = {"__file__": mp}; exec(open(mp, encoding="utf-8").read(), M); MOVE = M["setup"](sc, opt)
    MOVE(float(opt("--때", "20.3"))); bpy.context.view_layer.update()
else:
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(opt("--모델")))
    arm = next(o for o in sc.objects if o.type == "ARMATURE"); pb = arm.pose.bones
    meshes = [o for o in sc.objects if o.type == "MESH"]
    for o in meshes:
        for md in o.modifiers:
            if md.type == "ARMATURE": md.use_deform_preserve_volume = True   # 뼈를 돌려도 살이 가늘어지지 않게
    if opt("--모델") and os.path.splitext(os.path.basename(opt("--모델")))[0] in ("여자아나운서1", "여자아나운서4", "여자아나운서7", "여자아나운서8"):
        ns = {}; exec(open("실사3D/피부실감.py", encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], ns)
        ns["apply_all"](os.path.abspath(opt("--모델")), mats={m for o in meshes for m in o.data.materials if m})
    bpy.context.view_layer.update()
    W = lambda n, tail=False: arm.matrix_world @ (pb[n].tail if tail else pb[n].head)
    hip = (W("UpperLeg.L") + W("UpperLeg.R")) / 2
    _dg = bpy.context.evaluated_depsgraph_get()
    _sz = [(o.matrix_world @ v.co).z for o in meshes if any(k in o.name.lower() for k in ("boot", "shoe", "flat", "heel")) for v in o.evaluated_get(_dg).to_mesh().vertices]
    SHOE = max(0.0, -min(_sz)) if _sz else 0.0                               # 굽 높은 신발이 처음부터 바닥 밑으로 들어가 있으면 그만큼 발을 올림 (3번 고딕 부츠 6cm)
    print("신발 바닥 밑 %.3fm" % SHOE)
    HIPZ = float(opt("--엉덩이높이", "0.58" if ROLE == "첼로" else "0.60"))
    mv = Matrix.Translation(V((-hip.x, -hip.y, HIPZ - hip.z)))               # 엉덩이 관절을 원점 위 의자 높이로 (몸은 꼿꼿이 그대로 내려앉음)
    for o in sc.objects:
        if o.parent is None: o.matrix_world = mv @ o.matrix_world
    bpy.context.view_layer.update()
    tgt_col = bpy.data.collections.new("목표"); sc.collection.children.link(tgt_col)
    def empty(nm, loc, rot=None):
        e = bpy.data.objects.new(nm, None); tgt_col.objects.link(e)
        e.matrix_world = Matrix.Translation(loc) @ (rot.to_4x4() if rot is not None else Matrix())
        return e
    def ik(bone, n, tgt, pole, pole_deg=-90):
        c = pb[bone].constraints.new("IK"); c.target = empty("목표_" + bone, tgt); c.chain_count = n; c.iterations = 300
        c.pole_target = empty("폴_" + bone, pole); c.pole_angle = math.radians(pole_deg)
    def rot(bn, ax, deg):
        if bn not in pb: return
        b = pb[bn]; b.rotation_mode = "QUATERNION"; b.rotation_quaternion = Quaternion(ax, math.radians(deg)) @ b.rotation_quaternion
    # ── 다리: 발목 목표점(바닥, 무릎 앞) + 발은 바닥에 평평하게(쉬는 자세의 발 방향 그대로)
    FW = float(opt("--발벌림", "0.30" if ROLE == "첼로" else "0.17")); FY = float(opt("--발앞", "0.44"))
    for s, sx in (("L", 1), ("R", -1)):
        foot = W("Foot." + s) + V((0, 0, hip.z - HIPZ + SHOE)); fr = (arm.matrix_world.to_3x3() @ arm.data.bones["Foot." + s].matrix_local.to_3x3()).to_quaternion()
        ik("lowerleg02." + s, 4, V((sx * FW, -FY - (float(opt("--왼발앞더", "0.0")) if s == "L" else 0.0), foot.z)), V((sx * FW * 1.4, -1.2, 0.9)), float(opt("--다리폴", "90")))
        cr = pb["Foot." + s].constraints.new("COPY_ROTATION"); cr.target = empty("발방향" + s, foot, fr.to_matrix())
    # ── 악기 불러오기 (models/삼중주/악기.blend — 악기만들기.py)
    with bpy.data.libraries.load(os.path.abspath("models/삼중주/악기.blend")) as (f, t): t.objects = list(f.objects)
    def top(o):
        while o.parent: o = o.parent
        return o
    want = ("첼로", "첼로의자") if ROLE == "첼로" else ("피아노",)
    inst = [o for o in t.objects if o and top(o).name in want]
    for o in inst: sc.collection.objects.link(o)
    obj = {o.name: o for o in inst}
    B = arm.data.bones
    def hand_frame(side, hW, kW, grip_pt, near=0.035, depth=0.022):
        """손목 자리·방향: 손등뼈 줄(검지→새끼) = kW, 손 방향(손목→손가락) = hW, 손바닥 안쪽(첫 마디 밑) 자리가 grip_pt 에 오게 (바이올린자세.py 와 같은 계산)"""
        Br = B["Hand." + side].matrix_local.to_3x3(); Bi = Br.inverted()
        i1, p1, w0 = B["Index1." + side].head_local, B["Little1." + side].head_local, B["Hand." + side].head_local
        h_r = (Br @ V((0, 1, 0))).normalized(); k_r = (p1 - i1); k_r = (k_r - h_r * k_r.dot(h_r)).normalized(); pn_r = h_r.cross(k_r)
        g_r = (i1 + p1) / 2 + h_r * near + pn_r * depth
        hW = (hW - kW * hW.dot(kW)).normalized(); pnW = hW.cross(kW)
        Ml = Matrix((Bi @ k_r, Bi @ h_r, Bi @ pn_r)).transposed(); Mw = Matrix((kW, hW, pnW)).transposed()
        AW = arm.matrix_world.to_3x3(); Eb = Mw @ Ml.inverted()                # (뼈대 물체 회전 없음 — 옮기기만 함)
        wrist = grip_pt - Eb @ (Bi @ (g_r - w0))
        cr = pb["Hand." + side].constraints.new("COPY_ROTATION"); cr.target = empty("손방향" + side, wrist, Eb); cr.target_space = "WORLD"; cr.owner_space = "WORLD"
        return wrist
    def curl(side, deg, thumb=0.5):
        for fn in ("Thumb", "Index", "Middle", "Ring", "Little"):
            for j in (1, 2, 3):
                rot(f"{fn}{j}.{side}", (1, 0, 0), deg * (thumb if fn == "Thumb" else 1.0) * (0.6 if j == 1 else 1.0))
    shL, shR = W("UpperArm.L"), W("UpperArm.R")
    if ROLE == "첼로":
        ce = obj["첼로"]; ch = obj["첼로의자"]
        ch.matrix_world = Matrix.Translation(V((0, float(opt("--의자y", "0.06")), 0))) @ Matrix.Diagonal((1, 1, float(opt("--의자높이", "0.50")) / 0.46, 1))   # 앉는 판 높이(원래 0.46) — 엉덩이가 판에 닿게 (사용자 2026-12-06 '의자높이조절')
        SCL = ce.scale.copy()
        ce.matrix_world = Matrix.Diagonal(SCL).to_4x4(); bpy.context.view_layer.update()
        kids = [o for o in ce.children_recursive if o.type == "MESH"]
        pts = [o.matrix_world @ v.co for o in kids for v in o.data.vertices]
        tipL = min(pts, key=lambda p: p.z)                                       # 엔드핀 끝 (첼로 물체 좌표 × 크기)
        strs = [o for o in kids if any(m and m.name.startswith("줄") for m in o.data.materials)]
        TIP = V((float(opt("--엔드핀x", "0.0")), -float(opt("--엔드핀앞", "0.64")), 0.0))
        HEADT = V((float(opt("--머리옆", "0.21")), float(opt("--머리앞", "0.0")), 1.25))
        d = (HEADT - TIP).normalized()
        n = V((0, -1, 0)); n = (n - d * n.dot(d)).normalized()                      # 앞판이 보는 쪽 = 앞(관객)
        tw = math.radians(float(opt("--첼로돌림", "-12"))); n = (Matrix.Rotation(tw, 3, d) @ n).normalized()
        x = (-n).cross(d).normalized(); R = Matrix((x, -n, d)).transposed()
        ce.matrix_world = Matrix.Translation(TIP - R @ tipL) @ R.to_4x4() @ Matrix.Diagonal(SCL).to_4x4(); bpy.context.view_layer.update()
        LEN = max(((o.matrix_world @ v.co) - TIP).dot(d) for o in kids for v in o.data.vertices)
        def on_strings(along):
            ps = [o.matrix_world @ v.co for o in strs for v in o.data.vertices]
            ps = [p for p in ps if abs((p - TIP).dot(d) - along) < 0.02]
            return sum(ps, V()) / len(ps) if ps else TIP + d * along
        print("첼로 길이(엔드핀 끝~스크롤) %.2fm" % LEN)
        # 활: 브리지와 지판 사이, 줄에 직각으로 연주자 오른쪽(-x)으로
        contact = on_strings(LEN * float(opt("--활자리", "0.465")))   # 브리지와 지판 끝 사이 (사용자 2026-12-06 '활대조절')
        bdir = V((-1, 0.10, float(opt("--활기울기", "0.20")))); bdir = (bdir - d * bdir.dot(d)).normalized()
        BOW = float(opt("--활쪽", "0.28"))                                          # 접촉점 → 프로그 거리(활 가운데쯤)
        frog = contact + bdir * BOW + n * 0.016; tip = contact - bdir * (0.71 - BOW)
        def mat(nm, col, rough, metal=0.0):
            m = bpy.data.materials.new(nm); m.use_nodes = True; b_ = m.node_tree.nodes["Principled BSDF"]
            b_.inputs["Base Color"].default_value = (*col, 1); b_.inputs["Roughness"].default_value = rough; b_.inputs["Metallic"].default_value = metal; return m
        def cyl(nm, p0, p1, r, m, verts=12):
            bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=(p1 - p0).length, location=(p0 + p1) / 2)
            o = bpy.context.object; o.name = nm; o.rotation_euler = (p1 - p0).to_track_quat("Z", "Y").to_euler(); o.data.materials.append(m); return o
        BW = mat("활나무", (0.16, 0.06, 0.03), 0.3); HAIR = mat("활털", (0.9, 0.88, 0.8), 0.6); EB = mat("프로그흑단", (0.015, 0.012, 0.01), 0.35)
        cyl("활대", frog + n * 0.020 + bdir * 0.03, tip + n * 0.012, 0.0045, BW); cyl("활털", frog, tip, 0.0026, HAIR, 6)
        bpy.ops.mesh.primitive_cube_add(size=1, location=frog + n * 0.010); fg = bpy.context.object; fg.name = "프로그"; fg.scale = (0.05, 0.014, 0.024)
        fg.rotation_euler = Matrix((bdir, n.cross(bdir).normalized(), n)).transposed().to_euler(); fg.data.materials.append(EB)
        up = V((0, 0, 1))
        hR = (-up * float(opt("--오른손아래", "0.80")) + n * 0.50)                                                # 오른손가락: 활대를 넘어 아래·앞으로
        wR = hand_frame("R", hR, bdir, frog + n * 0.020 - bdir * 0.01)
        ik("lowerarm02.R", 4, wR, shR + V((-0.45, -float(opt("--오른팔꿈치앞", "0.05")), -float(opt("--오른팔꿈치아래", "0.12")))))   # 오른팔꿈치는 옆으로 가슴 높이(3면 자세표)
        # 왼손: 넥(1포지션 근처), 엄지는 넥 뒤, 손가락은 지판 위 — 손 방향은 왼쪽에서 지판을 넘어 오른쪽으로, 손등뼈 줄은 넥 아래쪽으로
        neckp = on_strings(LEN * float(opt("--왼손자리", "0.80")))
        # 첼로 왼손 기본(웹: '손가락 둥글게, 손목 곧게, 팔꿈치 들고, 엄지는 넥 뒤 1·2번 손가락 사이' — iup.edu·celloprofessor.com, 사용자 2026-12-06 '왼손뒤틀림')
        #   팔꿈치 = 왼어깨에서 바깥(왼쪽)·앞·조금 아래로 들어 올린 자리, 손 방향 = 팔꿈치 → 넥 (손목이 꺾이지 않게 팔뚝과 한 줄), 손등뼈 줄 = 넥을 따라 아래(검지가 스크롤 쪽)
        grabL = neckp - n * float(opt("--넥깊이", "0.030"))
        elbL = shL + V((float(opt("--왼팔꿈치옆", "0.32")), -float(opt("--왼팔꿈치앞", "0.16")), -float(opt("--왼팔꿈치아래", "0.06"))))
        hL = (n * float(opt("--왼손앞", "0.50")) + V((-float(opt("--왼손안", "0.80")), 0, 0))).normalized()   # 손가락 = 앞(지판 쪽)으로, 넥을 왼쪽에서 감쌈
        wL = hand_frame("L", hL, -float(opt("--왼손뒤집기", "1")) * d, grabL, near=0.03, depth=0.03)   # 손바닥이 넥을 감싸게 (사용자 2026-12-06 '왼손 뒤집어서 넥을 잡을것')
        wL = wL + hL * float(opt("--왼손당김", "0.09"))                         # 손목을 넥 쪽으로 — 굽힌 손가락 안에 넥이 들어오게(안 하면 주먹이 넥 뒤에 떠 있었음)
        ik("lowerarm02.L", 4, wL, elbL + V((0.25, 0.05, -0.05)))
        print("넥", tuple(round(v_,3) for v_ in neckp), "손목목표", tuple(round(v_,3) for v_ in wL), "팔꿈치", tuple(round(v_,3) for v_ in elbL), "어깨", tuple(round(v_,3) for v_ in shL))
        curl("L", 40); curl("R", 42)
        rot("Spine", (1, 0, 0), float(opt("--숙임", "9"))); rot("Chest", (1, 0, 0), float(opt("--가슴숙임", "4")))   # 상체를 첼로 쪽으로 살짝 숙임(참고 사진: 첼로 어깨가 가슴에 닿음)
        for bn, yaw, tilt, nod in (("Neck", 9, 5, 8), ("Head", 9, 5, 10)):          # 고개: 왼쪽(넥 쪽)으로 살짝 돌리고 기울여 숙임
            rot(bn, (0, 1, 0), yaw); rot(bn, (0, 0, 1), -tilt); rot(bn, (1, 0, 0), nod)
    else:
        pi_ = obj["피아노"]
        KEYD = float(opt("--건반거리", "0.44"))                                     # 엉덩이 관절 ~ 건반 앞 끝 (앞 = -y)
        pi_.matrix_world = Matrix.Translation(V((float(opt("--건반옆", "0.0")), -KEYD - 0.16, 0))) @ Matrix.Rotation(math.pi, 4, "Z")
        for nm in ("피아노의자", "의자방석") + tuple(o.name for o in inst if o.name.startswith("의자다리")):
            if nm in obj: obj[nm].location.y -= float(opt("--벤치뒤", "0.12"))   # 피아노 기준 -y = 연주자 뒤
        rot("Spine", (1, 0, 0), float(opt("--숙임", "7")))
        KZ = 0.716; KF = -KEYD                                                       # 흰건반 윗면 높이·앞 끝(y)
        for s, sx in (("L", 1), ("R", -1)):
            hx = sx * float(opt("--손벌림", "0.19"))
            hW = V((-sx * 0.12, -1, -0.40)); kW = V((-sx * 1.0, 0, 0))              # 손가락 = 건반 안쪽(-y)·아래, 검지→새끼 = 바깥쪽
            w = hand_frame(s, hW, kW, V((hx, KF - 0.055, KZ + 0.045)), near=0.0, depth=0.0)
            ik("lowerarm02." + s, 4, w, (shL if s == "L" else shR) + V((sx * 0.30, 0.25, -0.45)))
            curl(s, float(opt("--손굽힘", "28")), 0.3)
        for bn, nod in (("Neck", 5), ("Head", 7)): rot(bn, (1, 0, 0), nod)
    bpy.context.view_layer.update()
    for s in "LR":
        print("손목", s, tuple(round(v_, 3) for v_ in W("Hand." + s)))
# ════════ 일반 무대 (사용자 2026-12-06 '일반무대로 바꿔줘'): 사진 대신 블렌더로 만든 연주 무대 — 나무 마루, 뒤 검붉은 벨벳 막(주름), 따뜻한 무대 조명
if opt("--무대", "사진") == "일반":
    def m_(nm):
        m = bpy.data.materials.new(nm); m.use_nodes = True; return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]
    FL, nt, bs = m_("무대마루")                                                # 마루: 판자 줄(가로) + 나뭇결 + 은은한 광택
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.33, 2.1, 1.0); mp.inputs["Rotation"].default_value = (0, 0, math.radians(90))   # 판자: 길이 1.5m·폭 12cm, 앞뒤로
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    br = nt.nodes.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 1.0; br.inputs["Mortar Size"].default_value = 0.004; br.offset = 0.5
    br.inputs["Color1"].default_value = (0.30, 0.15, 0.07, 1); br.inputs["Color2"].default_value = (0.22, 0.10, 0.045, 1); br.inputs["Mortar"].default_value = (0.05, 0.025, 0.012, 1)
    nt.links.new(mp.outputs[0], br.inputs["Vector"])
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 3.0; wv.inputs["Distortion"].default_value = 6.0; wv.inputs["Detail"].default_value = 3.0
    nt.links.new(mp.outputs[0], wv.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 0.35
    nt.links.new(br.outputs["Color"], mx.inputs[6]); nt.links.new(wv.outputs["Color"], mx.inputs[7]); nt.links.new(mx.outputs[2], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 0.32; bs.inputs["Coat Weight"].default_value = 0.3
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0.5, 0)); fl = bpy.context.object; fl.name = "마루"; fl.scale = (12, 9, 1); fl.data.materials.append(FL)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -3.95 + 0.5, -0.4)); ed = bpy.context.object; ed.name = "무대앞턱"; ed.scale = (12, 0.1, 0.8); ed.data.materials.append(FL)
    CU, nt, bs = m_("벨벳막")                                                  # 막: 검붉은 벨벳(가장자리 빛 번짐 = Sheen)
    bs.inputs["Base Color"].default_value = (0.16, 0.012, 0.018, 1); bs.inputs["Roughness"].default_value = 0.9
    if "Sheen Weight" in bs.inputs: bs.inputs["Sheen Weight"].default_value = 0.8; bs.inputs["Sheen Tint"].default_value = (1.0, 0.45, 0.45, 1)
    import bmesh
    bm = bmesh.new(); NXc, NZc, CW, CHh, CY = 240, 2, 12.0, 6.0, float(opt("--막거리", "2.6"))
    vs = [[bm.verts.new((-CW / 2 + CW * i / NXc, CY + 0.09 * math.sin(i / NXc * CW * 2 * math.pi / 0.32) + 0.03 * math.sin(i * 0.7), CHh * k / NZc)) for k in range(NZc + 1)] for i in range(NXc + 1)]
    for i in range(NXc):
        for k in range(NZc): bm.faces.new((vs[i][k], vs[i + 1][k], vs[i + 1][k + 1], vs[i][k + 1]))
    me = bpy.data.meshes.new("막"); bm.to_mesh(me); bm.free(); cu = bpy.data.objects.new("막", me); sc.collection.objects.link(cu); me.materials.append(CU)
    for pl in me.polygons: pl.use_smooth = True
    def spot(nm, loc, tgt, en, col, size_deg, blend=0.35, radius=0.15):
        L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "SPOT")); L.data.energy = en; L.data.color = col; L.data.spot_size = math.radians(size_deg)
        L.data.spot_blend = blend; L.data.shadow_soft_size = radius; sc.collection.objects.link(L)
        L.location = loc; L.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    C0 = V((0, -0.15, 0.85))
    spot("주조명", (-2.2, -3.6, 4.6), C0, float(opt("--주조명", "2600")), (1.0, 0.84, 0.66), 34, 0.45, 0.25)
    spot("뒤테두리", (1.6, 2.2, 3.8), C0 + V((0, 0, 0.3)), 1500, (1.0, 0.70, 0.45), 30, 0.4, 0.2)
    spot("막물들임", (0, -1.0, 5.5), (0, CY, 1.2), 900, (1.0, 0.55, 0.35), 55, 0.8, 0.5)
    for k, (lx, ly) in enumerate(((-3.0, 1.0), (3.2, 0.8))): spot(f"옆빛{k}", (lx, ly, 3.2), C0, 500, (0.95, 0.75, 0.6), 30, 0.5, 0.3)
    Lf = bpy.data.objects.new("앞채움", bpy.data.lights.new("앞채움", "AREA")); Lf.data.energy = 180; Lf.data.size = 3.0; Lf.data.color = (1.0, 0.85, 0.72)
    sc.collection.objects.link(Lf); Lf.location = (1.5, -4.0, 1.6); Lf.rotation_euler = (C0 - Lf.location).to_track_quat("-Z", "Y").to_euler()
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.015, 0.012, 1)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = float(opt("--렌즈", "50")); cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.8
    ang = math.radians(float(opt("--카메라각", "-20"))); dist = float(opt("--거리", "3.6")); ch_ = float(opt("--카메라높", "1.15"))
    tg = V(tuple(float(v_) for v_ in opt("--보는곳", "0,-0.2,0.78").split(",")))
    cam.location = (tg.x + dist * math.sin(ang), tg.y - dist * math.cos(ang), ch_); cam.rotation_euler = (tg - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.focus_distance = (tg - cam.location).length
    RW, RH = (int(v_) for v_ in opt("--크기", "1920x1080").split("x")); sc.render.resolution_x, sc.render.resolution_y = RW, RH
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "64")); sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast" if "--대비" in a else "None"
    if opt("--저장"): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--저장")))
    sc.render.filepath = os.path.abspath(opt("--결과")); os.makedirs(os.path.dirname(sc.render.filepath), exist_ok=True)
    bpy.ops.render.render(write_still=True); print("저장", opt("--결과")); sys.exit(0)
# ════════ 세상(광장 사진) — 사람 자리·돌림의 역변환으로 카메라·해·땅을 옮김
P = V(tuple(float(v_) for v_ in opt("--자리", "0,8,0").split(","))); ROTZ = math.radians(float(opt("--돌림", "0")))
Mp = Matrix.Translation(P) @ Matrix.Rotation(ROTZ, 4, "Z"); Mi = Mp.inverted()
CH, FOVH, V0 = float(opt("--카메라높이", "1.6")), math.radians(float(opt("--화각", "60"))), float(opt("--지평선", "275"))
PW, PH = 1024, 572; F = (PW / 2) / math.tan(FOVH / 2); PITCH = math.atan((PH / 2 - V0) / F)   # 지평선이 화면 가운데보다 위면 카메라가 살짝 숙임
cam = bpy.data.objects.new("사진카메라", bpy.data.cameras.new("사진카메라")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "HORIZONTAL"; cam.data.angle = FOVH
cam.matrix_world = Mi @ Matrix.Translation(V((0, 0, CH))) @ Matrix.Rotation(math.radians(90) - PITCH, 4, "X")
RW, RH = (int(v_) for v_ in opt("--크기", "2048x1144").split("x")); sc.render.resolution_x, sc.render.resolution_y = RW, RH
# 그림자 받는 땅: 광장 바닥 + 무대 판(높이 0.33, 사진에서 잰 네 모서리)
PLAT = [(-0.95, 8.1), (1.41, 6.22), (2.85, 8.47), (-0.05, 9.6)]; PZ = 0.33
import bmesh
def catcher(nm, verts, faces):
    me = bpy.data.meshes.new(nm); me.from_pydata(verts, [], faces); o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o)
    o.matrix_world = Mi; o.is_shadow_catcher = True; return o
catcher("광장바닥", [(-40, -5, 0), (40, -5, 0), (40, 60, 0), (-40, 60, 0)], [(0, 1, 2, 3)])
pv = [(x_, y_, PZ) for x_, y_ in PLAT] + [(x_, y_, 0.0) for x_, y_ in PLAT]
catcher("무대판", pv, [(0, 1, 2, 3)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)])
if "--맞춤검사" in a:                                                          # 무대 판을 빨갛게 찍어 사진과 겹쳐 봄
    for o in sc.objects:
        if o.name == "무대판":
            o.is_shadow_catcher = False; mr = bpy.data.materials.new("빨강"); mr.use_nodes = True
            nt = mr.node_tree; nt.nodes.clear(); em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (1, 0, 0, 1); ou = nt.nodes.new("ShaderNodeOutputMaterial")
            nt.links.new(em.outputs[0], ou.inputs[0]); o.data.materials.append(mr)
# 빛: 늦은 오후 해(뒤 오른쪽, 낮게) + 하늘·광장 반사(앞, 따뜻한 채움)
sun = bpy.data.objects.new("해", bpy.data.lights.new("해", "SUN")); sc.collection.objects.link(sun)
sd = V(tuple(float(v_) for v_ in opt("--해방향", "-0.55,-0.75,-0.36").split(","))).normalized()
sun.matrix_world = Mi @ (V((0, 0, 0)) - sd).to_track_quat("Z", "Y").to_matrix().to_4x4()
sun.data.energy = float(opt("--햇빛", "3.2")); sun.data.color = (1.0, 0.72, 0.46); sun.data.angle = math.radians(2.0)
def area(nm, loc_w, en, col, size, tgt_w):
    L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "AREA")); L.data.energy = en; L.data.size = size; L.data.color = col; sc.collection.objects.link(L)
    lw = V(loc_w); L.matrix_world = Mi @ Matrix.Translation(lw) @ (V(tgt_w) - lw).to_track_quat("-Z", "Y").to_matrix().to_4x4()
area("앞채움", (P.x - 1.5, P.y - 4.0, 2.5), float(opt("--채움", "260")), (1.0, 0.84, 0.70), 4.0, (P.x, P.y, P.z + 1.0))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.95, 0.78, 0.62, 1); bg.inputs[1].default_value = float(opt("--하늘빛", "0.45"))
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "64")); sc.cycles.use_denoising = True
sc.render.film_transparent = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "AgX" if "AgX" in [v_.identifier for v_ in type(sc.view_settings).bl_rna.properties["view_transform"].enum_items] else "Filmic"
if opt("--영역"):                                                              # 사람 둘레만 찍기(빠르게): x0,y0,x1,y1 (0~1, 위 = 0)
    x0, y0, x1, y1 = (float(v_) for v_ in opt("--영역").split(","))
    sc.render.use_border = True; sc.render.use_crop_to_border = False; sc.render.border_min_x, sc.render.border_max_x = x0, x1; sc.render.border_min_y, sc.render.border_max_y = 1 - y1, 1 - y0
if opt("--저장"): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--저장")))
sc.render.filepath = os.path.abspath(opt("--결과")); os.makedirs(os.path.dirname(sc.render.filepath), exist_ok=True)
bpy.ops.render.render(write_still=True); print("저장", opt("--결과"))
