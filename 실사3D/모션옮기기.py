# 모션 캡처(100STYLE 등 BVH 식 뼈대 GLB)를 우리 인물에 옮김 — 야외_오르빗.py 가 --모션 <뼈대.glb> 일 때 exec 로 불러 walk(i) 를 바꿈
# (사용자 2026-12-15 '100STYLE 받아서 걷기 뛰기 테스트해줘'. 100STYLE: Ian Mason, CC BY 4.0 — 설명란에 출처)
#   --모션 실사3D/모션/100style/Neutral_FR.npz (또는 원본 models/100style/skeleton/Neutral_FR_skeleton.glb) [--모션시작 <초>(없으면 가장 곧게 가는 구간을 찾음)] [--모션배속 1.0]
#   뼈 이름: Hips·Chest~Chest4·Neck·Head(_end)·Left/RightCollar·Shoulder·Elbow·Wrist·Hip·Knee·Ankle·Toe(_end) (100STYLE skeleton/)
# 방법: 원본 관절 '위치'를 프레임마다 미리 재 둠(곧게 가는 구간을 -y 로 돌림) → 우리 인물은 차렷 자세에서
#   골반: 높이·앞뒤 이동(다리 길이 비율로 줄임) + 골반 방향(양 엉덩관절·허리), 허리·가슴: 어깨선·등 방향(반씩 나눠 굽힘), 고개: 목→머리 방향,
#   다리·팔: 마디 방향을 그대로(관절 위치로 겨눔), 발: 원본 발 방향이 쉴 때보다 돈 만큼
import bpy, mathutils, math
V = mathutils.Vector
_MP = a[a.index("--모션") + 1]
_SPD = float(a[a.index("--모션배속") + 1]) if "--모션배속" in a else 1.0
_NEED = ["Hips", "Chest", "Neck", "Head", "Head_end", "LeftShoulder", "RightShoulder", "LeftElbow", "RightElbow", "LeftWrist", "RightWrist",
         "LeftHip", "RightHip", "LeftKnee", "RightKnee", "LeftAnkle", "RightAnkle", "LeftToe", "RightToe"]
_sc = bpy.context.scene
if _MP.endswith(".npz"):                                       # 압축한 관절 위치(실사3D/모션_압축.py, 깃 main 에 있음) — 블렌더로 불러오지 않아 빠름
    import numpy as np
    _Z = np.load(_MP); _ZN = list(_Z["names"]); _ZP = _Z["pos"].astype(float) / 1000.0; _ZF = float(_Z["fps"])
    _REST = {n: V(_Z["rest"][_ZN.index(n)] / 1000.0) for n in _NEED}
    if "--모션반복" in a:
        # 이어 달리기(사용자 2026-12-16 '달리기 동작 여러 개 이어 붙여서 길게 달리게'): --모션반복 <찾을 시작초>,<끝초>
        #   그 구간에서 자세가 처음과 가장 같아지는 한 주기(두 걸음, 0.5~1초)를 찾아 → 처음부터 주기 시작까지는 원본 그대로(출발·가속),
        #   그 뒤는 주기를 되풀이하며 한 주기만큼씩 앞으로 옮김. 이음매는 자세 차이를 주기 동안 조금씩 나눠 맞춰 툭 튀지 않게
        _wa, _wb = (int(float(v) * _ZF) for v in a[a.index("--모션반복") + 1].split(","))
        _hi = _ZN.index("Hips"); _rel = _ZP - _ZP[:, _hi:_hi + 1, :]
        # 한 주기 최소 길이(초): 걷기는 두 걸음(왼·오른)이 한 주기 — 0.5초면 한 걸음만 잡혀 같은 다리만 계속 앞으로 나가 절뚝거림 (2026-12-17 '왼다리 이상')
        _CMIN = float(a[a.index("--모션주기최소") + 1]) if "--모션주기최소" in a else 0.5
        best = None
        for i_ in range(_wa, _wb):
            for L_ in range(int(_CMIN * _ZF), int(max(1.0, _CMIN + 0.3) * _ZF) + 1):
                j_ = i_ + L_
                if j_ + 1 >= min(_wb + 1, len(_ZP)): break
                c_ = np.abs(_rel[i_] - _rel[j_]).mean() + abs(_ZP[i_, _hi, 2] - _ZP[j_, _hi, 2]) + 0.5 * np.abs((_rel[i_ + 1] - _rel[i_]) - (_rel[j_ + 1] - _rel[j_])).mean()
                if best is None or c_ < best[0]: best = (c_, i_, j_)
        _c, _i, _j = best; _L = _j - _i
        _D = _ZP[_j, _hi].copy() - _ZP[_i, _hi].copy(); _D[2] = 0.0
        _dlt = _rel[_i] - _rel[_j]; _dz = _ZP[_i, _hi, 2] - _ZP[_j, _hi, 2]
        _need = int((float(a[a.index("--모션시작") + 1]) if "--모션시작" in a else 0) * _ZF) + int((int(opt["--장수"]) if "--장수" in a else 192) * _SPD) + int(_ZF * 2)
        _out = [_ZP[k] for k in range(_i)]; _k = 0
        while len(_out) < _need:
            for t_ in range(_L):
                f_ = _ZP[_i + t_].copy(); w_ = t_ / _L
                f_ = f_ + _dlt * w_ + _D * _k; f_[:, 2] += _dz * w_
                _out.append(f_)
            _k += 1
        _ZP = np.array(_out)
        print(f"모션: 이어 달리기 — 한 주기 {_i / _ZF:.2f}~{_j / _ZF:.2f}초({_L}장, 한 주기 {np.linalg.norm(_D):.2f}m), 자세 차이 {_c * 100:.1f}cm, {_k}번 되풀이 → {len(_ZP) / _ZF:.1f}초")
    if "--모션이어" in a:
        # 동작 잇기(사용자 2026-12-16 '좀비가 걸어오다가 맞고 쓰러지게'·'여러 마리가 차례로 와서 각각 다른 동작으로'):
        #   --모션이어 "<둘째.npz>,<앞 동작 자를 초>,<둘째 시작 초>;<셋째.npz>,<둘째 자를 초>,<셋째 시작 초>;..." — 자를 초는 그 앞 동작 자체의 시간
        #   다음 동작은 골반 자리·몸 방향·땅 높이를 앞 동작 끝에 맞춰 옮기고 0.25초 동안 섞음
        _hi = _ZN.index("Hips"); _lh, _rh = _ZN.index("LeftHip"), _ZN.index("RightHip"); _la, _ra = _ZN.index("LeftAnkle"), _ZN.index("RightAnkle")
        def _yaw(P, k): v_ = P[k, _lh] - P[k, _rh]; return math.atan2(v_[1], v_[0])
        _off = 0; _NB = int(0.25 * _ZF)
        for _seg in a[a.index("--모션이어") + 1].split(";"):
            _p2, _ca, _cb = _seg.split(",")
            _Z2 = np.load(_p2); _ZN2 = list(_Z2["names"]); _P2 = _Z2["pos"].astype(float) / 1000.0
            _P2 = _P2[:, [_ZN2.index(n) for n in _ZN], :]
            _ia = int(float(_ca) * _ZF) + _off; _ib = int(float(_cb) * _ZF)
            _rot = _yaw(_ZP, _ia) - _yaw(_P2, _ib); _c, _s_ = math.cos(_rot), math.sin(_rot)
            _Rm = np.array([[_c, -_s_, 0], [_s_, _c, 0], [0, 0, 1]])
            _g1 = np.percentile(np.minimum(_ZP[:, _la, 2], _ZP[:, _ra, 2]), 5); _g2 = np.percentile(np.minimum(_P2[:, _la, 2], _P2[:, _ra, 2]), 5)
            _Q = (_P2 - _P2[_ib, _hi]) @ _Rm.T; _o_ = _ZP[min(_ia, len(_ZP) - 1), _hi].copy(); _o_[2] = _P2[_ib, _hi, 2] - _g2 + _g1
            _Q = _Q + _o_
            _out = [_ZP[k] for k in range(_ia - _NB)]
            for k in range(_NB):
                w_ = (k + 1) / (_NB + 1); w_ = w_ * w_ * (3 - 2 * w_)
                _out.append(_ZP[min(_ia - _NB + k, len(_ZP) - 1)] * (1 - w_) + _Q[max(0, _ib - _NB + k)] * w_)
            _out += [_Q[k] for k in range(_ib, len(_Q))]
            _ZP = np.array(_out); _off = _ia - _ib
            print(f"모션: 잇기 — {_ca}초에 자르고 {_p2.split('/')[-1]} {_cb}초부터 (방향 {math.degrees(_rot):.0f}도 돌림) → {len(_ZP) / _ZF:.1f}초")
    if "--모션끝" in a:                                         # 마지막 동작 자체의 이 초에서 멈춤(그 뒤는 마지막 자세 그대로) — 넘어진 뒤 다시 일어나는 자료(85_15)
        _ZP = _ZP[:int(float(a[a.index("--모션끝") + 1]) * _ZF) + (_off if "--모션이어" in a else 0) + 1]
    _F0, _F1, _SFPS = 0.0, float(len(_ZP) - 1), _ZF
    def _grab(fr):
        k = int(fr); f_ = fr - k; k1 = min(k + 1, len(_ZP) - 1); k = min(k, len(_ZP) - 1)
        return {n: V(_ZP[k, _ZN.index(n)] * (1 - f_) + _ZP[k1, _ZN.index(n)] * f_) for n in _NEED}
    _new = []
else:
    _before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=_MP)
    _new = [o for o in bpy.data.objects if o not in _before]
    _SA = next(o for o in _new if o.type == "ARMATURE")
    _SP = _SA.pose.bones; _SFPS = bpy.context.scene.render.fps
    _act = _SA.animation_data.action; _F0, _F1 = _act.frame_range
    def _grab(fr):
        _sc.frame_set(int(fr), subframe=fr - int(fr)); bpy.context.view_layer.update()
        return {n: _SA.matrix_world @ _SP[n].head for n in _NEED}
    # 쉴 때(T 자세) 관절
    _REST = {n: _SA.matrix_world @ _SA.data.bones[n].head_local for n in _NEED}
# 곧게 가는 구간 찾기 (0.25초마다 골반 자리)
_NF = int(opt["--장수"]) if "--장수" in a else 192
_DUR = _NF / 24.0 * _SPD + 0.5
_ts = [_F0 / _SFPS + k * 0.25 for k in range(int((_F1 - _F0) / _SFPS / 0.25))]
_hp = [(_grab(t * _SFPS)["Hips"]) for t in _ts]
if "--모션시작" in a: _T0 = float(a[a.index("--모션시작") + 1])
else:
    best = None; W = int(_DUR / 0.25) + 1
    for k in range(4, len(_ts) - W - 4):                     # 처음 1초(서서 출발)는 뺌
        seg = _hp[k:k + W + 1]; d = seg[-1] - seg[0]; d.z = 0
        if d.length < 0.5 * _DUR: continue
        dev = max(abs((p - seg[0]).cross(d.normalized()).z) for p in seg)   # 곧은 선에서 벗어난 거리
        if best is None or dev < best[0]: best = (dev, k)
    if best is None: best = (0.0, 0); _ts = _ts or [0.0]           # 짧은 클립(점프·공중돌기 등)은 처음부터
    _T0 = _ts[best[1]]; print(f"모션: 가장 곧은 구간 {_T0:.1f}초부터 {_DUR:.1f}초 (선에서 최대 {best[0]*100:.0f}cm 벗어남)")
# 프레임마다 원본 관절 위치를 재 둠
_J = [_grab((_T0 + i / 24.0 * _SPD) * _SFPS) for i in range(_NF + 1)]
_d = _J[-1]["Hips"] - _J[0]["Hips"]; _d.z = 0
if _d.length < 1.0 or "--모션몸방향" in a:                    # 제자리 동작(공중돌기·물구나무 등): 처음 몸이 보는 쪽을 -y 로
    _x0 = _J[0]["LeftHip"] - _J[0]["RightHip"]; _d = V((_x0.y, -_x0.x, 0))      # 왼 엉덩이 쪽(+x)이면 앞은 -y
_RZ = mathutils.Matrix.Rotation(-math.pi / 2 - math.atan2(_d.y, _d.x), 3, 'Z')   # 원본 진행 방향 → -y
_O = _J[0]["Hips"].copy(); _O.z = 0
_J = [{n: _RZ @ (p - _O) for n, p in fr.items()} for fr in _J]
if "--모션대기" in a:                                        # 처음 자세로 이만큼(초) 서 있다가 시작 — 상대와 맞추기(맞는 순간) (2026-12-16 액션 상대)
    _J = [_J[0]] * int(float(a[a.index("--모션대기") + 1]) * 24) + _J
print(f"모션: {_MP.split('/')[-1]} 원본 {_d.length / (_NF / 24.0):.2f}m/초 ({_SPD}배속), 시작 {_T0:.1f}초")
for o in _new: bpy.data.objects.remove(o, do_unlink=True)
_sc.frame_set(0)

_SLEG = (_REST["LeftHip"].z - _REST["LeftAnkle"].z)
_TLEG = LL; _S = _TLEG / _SLEG                                  # 다리 길이 비율로 이동·높이를 줄임
print(f"모션: 크기 비율 {_S:.3f}")
def _frame(x_, up_):                                           # 옆(x)·위(z) 방향으로 돌림 행렬
    x_ = x_.normalized(); y_ = up_.cross(x_).normalized(); z_ = x_.cross(y_).normalized()
    return mathutils.Matrix((x_, y_, z_)).transposed()
def _hipsR(j): return _frame(j["LeftHip"] - j["RightHip"], j["Chest"] - j["Hips"])
def _chestR(j): return _frame(j["LeftShoulder"] - j["RightShoulder"], j["Neck"] - j["Chest"])
_HEADK = float(a[a.index("--모션고개") + 1]) if "--모션고개" in a else 0.3
_LOOK = float(a[a.index("--모션시선") + 1]) if "--모션시선" in a else 0.6   # 머리가 앞으로 숙은 각도의 이만큼을 목에서 되돌림
_HR0 = _hipsR(_REST); _CR0 = _chestR(_REST)
_ARM2 = None
if "--팔모션" in a:
    # 팔만 다른 동작에서(사용자 2026-12-16 《주머니 속의 손》 '주머니에 손 넣은 채 발차기'): --팔모션 <npz>[,<시작초>]
    #   그 동작의 팔 마디 방향을 골반 기준으로 재 둠(주머니는 바지에 붙어 있으니) → 본 동작의 골반 방향에 맞춰 돌려 씀. 짧으면 되풀이
    import numpy as np
    _ap = a[a.index("--팔모션") + 1].split(","); _AZ = np.load(_ap[0]); _AN = list(_AZ["names"]); _AP = _AZ["pos"].astype(float) / 1000.0; _AF = float(_AZ["fps"])
    _AT0 = float(_ap[1]) if len(_ap) > 1 else 1.0
    _AS = LL / ((_AZ["rest"][_AN.index("LeftHip")][2] - _AZ["rest"][_AN.index("LeftAnkle")][2]) / 1000.0)   # 팔 동작 자료 자신의 크기 비율
    _ARM2 = []
    for i_ in range(_NF + 1 + (int(float(a[a.index("--모션대기") + 1]) * 24) if "--모션대기" in a else 0)):
        k_ = int((_AT0 + i_ / 24.0) * _AF) % len(_AP)
        g_ = {n: V(_AP[k_, _AN.index(n)]) for n in ("LeftHip", "RightHip", "Hips", "Chest", "LeftShoulder", "RightShoulder", "LeftElbow", "RightElbow", "LeftWrist", "RightWrist")}
        Ri_ = _hipsR(g_).inverted()
        _ARM2.append({nm: (Ri_ @ (g_[f"{nm}Wrist"] - g_["Hips"]), Ri_ @ (g_[f"{nm}Elbow"] - g_[f"{nm}Shoulder"]).normalized()) for nm in ("Left", "Right")})   # 손목 자리(골반에서)·팔꿈치 방향
    print(f"모션: 팔은 {_ap[0].split('/')[-1]} {_AT0}초부터 (골반 기준)")
_FD0 = {sd: (_REST[f"{nm}Toe"] - _REST[f"{nm}Ankle"]).normalized() for sd, nm in (("L", "Left"), ("R", "Right"))}
_HD0 = (_REST["Head_end"] - _REST["Neck"]).normalized()
def rot_world_q(name, q):
    pb = PB[name]; bpy.context.view_layer.update()
    R_ = (M3i @ q.to_matrix() @ M3).to_4x4()
    T1 = mathutils.Matrix.Translation(pb.head); T0_ = mathutils.Matrix.Translation(-pb.head)
    pb.matrix = T1 @ R_ @ T0_ @ pb.matrix; bpy.context.view_layer.update()
for b in PB: b.matrix_basis = base[b.name]
bpy.context.view_layer.update()
_TFD0 = {sd: ((MW @ PB[f"Toes.{sd}"].head) - (MW @ PB[f"Foot.{sd}"].head)).normalized() for sd in ("L", "R")}
_ANK0 = {sd: (MW @ PB[f"Foot.{sd}"].head).z for sd in ("L", "R")}
_AKS = sorted(min(f_["LeftAnkle"].z, f_["RightAnkle"].z) for f_ in _J)
_SANK0 = _AKS[len(_AKS) // 20]                                  # 원본에서 발을 딛고 선 발목 높이 (전체 장의 아래 5%) — 쉬는 자세 값은 자료마다 틀린 것이 있음(135_07 은 -8cm)
_SWR0 = _SANK0 - 0.04                                           # 손바닥을 땅에 짚을 때 손목 높이 (88_07 측전에서 잼: 발목보다 약 4cm 낮음)
_TWR0 = min(_ANK0.values()) - 0.04 * _S                         # 같은 것을 우리 모델 높이로
_ON = lambda t: min(1.0, max(0.0, t / 0.4))                    # 시작 0.4초 동안 차렷에서 모션으로 (첫 장이 갑자기 튀지 않게)

def walk(i):
    j = _J[min(i, len(_J) - 1)]
    for b in PB: b.matrix_basis = base[b.name]
    bpy.context.view_layer.update()
    # 골반 자리: 원본 골반 이동 × 비율, 높이는 원본 높이 변화 × 비율
    hz = (j["Hips"].z - _REST["Hips"].z) * _S
    off = V((j["Hips"].x * _S, j["Hips"].y * _S, hz))
    hp = PB["Hips"]; hp.matrix = mathutils.Matrix.Translation(M3i @ off) @ hp.matrix; bpy.context.view_layer.update()
    DH = (_hipsR(j) @ _HR0.inverted()).to_quaternion()
    rot_world_q("Hips", DH)
    DC = (_chestR(j) @ _CR0.inverted()).to_quaternion()
    qrel = DC @ DH.inverted(); half = mathutils.Quaternion().slerp(qrel, 0.5)
    if "Spine" in PB: rot_world_q("Spine", half)
    if "Chest" in PB: rot_world_q("Chest", half)
    if "Head" in PB:
        cur = DC @ _HD0; tgt = (j["Head_end"] - j["Neck"]).normalized()
        rot_world_q("Head", mathutils.Quaternion().slerp(cur.rotation_difference(tgt), _HEADK))   # 원본 고개 움직임은 일부만 — 그대로면 땅을 보듯 숙였음 (2026-12-15)
        if "Neck" in PB and _hipsR(j).col[2].z > 0.8:                # 몸을 숙인 만큼 목에서 고개를 들어 시선은 앞으로 (서 있을 때만 — 공중돌기·물구나무에선 원본 그대로)
            fw = (MW @ PB["Head"].tail) - (MW @ PB["Head"].head); fw.x = 0
            pitch = math.atan2(-fw.y, fw.z) if fw.length > 1e-6 else 0.0
            rot_world_q("Neck", mathutils.Quaternion(V((1, 0, 0)), -_LOOK * pitch))   # X 축 + 는 앞으로 숙임
    for sd, nm in (("L", "Left"), ("R", "Right")):
        H = MW @ PB[f"UpperLeg.{sd}"].head
        g = leg[sd]
        kn = H + (j[f"{nm}Knee"] - j[f"{nm}Hip"]).normalized() * g["L1"]
        set_world_aim(f"UpperLeg.{sd}", lambda sd=sd: MW @ PB[f"LowerLeg.{sd}"].head, kn)
        K = MW @ PB[f"LowerLeg.{sd}"].head
        an = K + (j[f"{nm}Ankle"] - j[f"{nm}Knee"]).normalized() * g["L2"]
        set_world_aim(f"LowerLeg.{sd}", lambda sd=sd: MW @ PB[f"Foot.{sd}"].head, an)
        q = _FD0[sd].rotation_difference((j[f"{nm}Toe"] - j[f"{nm}Ankle"]).normalized())
        F = MW @ PB[f"Foot.{sd}"].head
        set_world_aim(f"Foot.{sd}", lambda sd=sd: MW @ PB[f"Toes.{sd}"].head, F + q @ _TFD0[sd])
    for sd, nm in (("L", "Left"), ("R", "Right")):
        ub, fa, hb_ = f"UpperArm.{sd}", f"ForeArm.{sd}", f"Hand.{sd}"
        if ub not in PB or fa not in PB or hb_ not in PB: continue
        S_ = MW @ PB[ub].head
        if _ARM2 is not None:
            # 손목을 주머니 자리(골반 기준)에 두고 두 마디 IK — 몸을 크게 숙여도(돌려차기) 손이 주머니에 남게
            _R2 = _hipsR(j); _w2, _e2 = _ARM2[min(i, len(_ARM2) - 1)][nm]
            T_ = (MW @ PB["Hips"].head) + (_R2 @ _w2) * _AS
            L1_ = ((MW @ PB[fa].head) - S_).length; L2_ = ((MW @ PB[hb_].head) - (MW @ PB[fa].head)).length
            dv = T_ - S_; dl = min(max(dv.length, 1e-4), (L1_ + L2_) * 0.999); dn = dv.normalized()
            ca = (L1_ * L1_ + dl * dl - L2_ * L2_) / (2 * L1_ * dl); ca = min(1.0, max(-1.0, ca))
            pole = _R2 @ _e2; pole = (pole - dn * pole.dot(dn))
            pole = pole.normalized() if pole.length > 1e-4 else V((0, 1, 0))
            ud_ = (dn * ca + pole * math.sqrt(1 - ca * ca)).normalized()
            fd_ = (S_ + dn * dl - (S_ + ud_ * L1_)).normalized()
        else:
            ud_, fd_ = (j[f"{nm}Elbow"] - j[f"{nm}Shoulder"]).normalized(), (j[f"{nm}Wrist"] - j[f"{nm}Elbow"]).normalized()
        e_ = S_ + ud_ * 0.3
        set_world_aim(ub, lambda fa=fa: MW @ PB[fa].head, e_)
        E_ = MW @ PB[fa].head
        set_world_aim(fa, lambda hb_=hb_: MW @ PB[hb_].head, E_ + fd_ * 0.3)
    # 땅에 닿게: 원본에서 가장 낮은 곳(발목, 또는 측전·물구나무에서 손목)이 땅에서 얼마나 떴는지 × 비율 = 우리 모델의 가장 낮은 곳 → 골반을 위아래로 맞춤
    #   (예전엔 발목만 봐서 거꾸로 설 때 손이 땅에서 떠 있었음, 2026-12-15 측전 시험)
    want = min(min(j["LeftAnkle"].z, j["RightAnkle"].z) - _SANK0, min(j["LeftWrist"].z, j["RightWrist"].z) - _SWR0) * _S
    have = min(min((MW @ PB[f"Foot.{sd}"].head).z - _ANK0[sd] for sd in ("L", "R")),
               min((MW @ PB[f"Hand.{sd}"].head).z - _TWR0 for sd in ("L", "R") if f"Hand.{sd}" in PB))
    if abs(want - have) > 1e-4:
        hp.matrix = mathutils.Matrix.Translation(M3i @ V((0, 0, want - have))) @ hp.matrix; bpy.context.view_layer.update()
    # 누운·엎드린 자세: 골반·가슴·목·머리 관절이 땅에서 10cm 아래로 내려가면 그만큼 올림 (90_18 은 매트에 넘어져 몸이 파묻혀 등·머리가 땅 밑으로 잘렸음, 2026-12-16)
    low_ = min((MW @ PB[n_].head).z for n_ in ("Hips", "Spine", "Chest", "Neck", "Head") if n_ in PB)
    if low_ < 0.10:
        hp.matrix = mathutils.Matrix.Translation(M3i @ V((0, 0, 0.10 - low_))) @ hp.matrix; bpy.context.view_layer.update()
    return V((off.x, off.y, 0))
print("모션: walk 를 모션 캡처로 바꿈")

# ── 장애물 돌담 (--모션돌담): 원본 동작에서 장애물 자리를 재서 돌을 쌓음 (사용자 2026-12-16 '돌담 같은 것을 뛰어넘고 딛고 다니는 테스트')
#   · 딛는 동작(127_33~36 run-over 등): 땅보다 15cm 넘게 높은 곳에 멈춘 발 → 그 발자국들을 덮는 돌담, 윗면 = 디딘 발목 높이
#   · 뛰어넘기(127_25~28): 골반이 가장 높은 곳 아래, 높이 = 그 위를 지나는 발목 중 가장 낮은 높이 - 12cm
if "--모션돌담" in a:
    import random as _rnd
    _rnd.seed(7); _act0 = bpy.context.view_layer.objects.active; _sel0 = [o for o in bpy.context.selected_objects]
    _H0 = MW @ PB["Hips"].head
    _wp = lambda p: V((_H0.x + p.x * _S, _H0.y + p.y * _S, 0))          # 원본 자리 → 우리 세상 자리 (골반 옮기는 것과 같은 계산)
    _pl = []
    for i_ in range(1, len(_J) - 1):
        for nm in ("Left", "Right"):
            p0, p1 = _J[i_ - 1][f"{nm}Ankle"], _J[i_ + 1][f"{nm}Ankle"]
            v_ = (p1 - p0); v_.z = 0
            hh = _J[i_][f"{nm}Ankle"].z - _SANK0
            if hh > 0.15 and v_.length * 12 < 0.8: _pl.append((_J[i_][f"{nm}Ankle"], hh))
    if len(_pl) >= 3:
        ys = sorted(p.y for p, _ in _pl); xs = sorted(p.x for p, _ in _pl); hs = sorted(h for _, h in _pl)
        _top = hs[len(hs) // 2] * _S; _y0, _y1 = ys[0] - 0.12, ys[-1] + 0.12; _xc = xs[len(xs) // 2]; _kind = "딛기"
    else:
        k_ = max(range(len(_J)), key=lambda i_: _J[i_]["Hips"].z)
        yc = _J[k_]["Hips"].y; _xc = _J[k_]["Hips"].x
        lows = [f_[f"{nm}Ankle"].z - _SANK0 for f_ in _J for nm in ("Left", "Right") if abs(f_[f"{nm}Ankle"].y - yc) < 0.2]
        _top = max(0.3, min(lows) - 0.12) * _S if lows else 0.5; _y0, _y1 = yc - 0.2, yc + 0.2; _kind = "뛰어넘기"
    _c0 = _wp(V((_xc, _y0, 0))); _c1 = _wp(V((_xc, _y1, 0)))
    WY0, WY1 = min(_c0.y, _c1.y), max(_c0.y, _c1.y); WXC = _c0.x
    WLEN = float(a[a.index("--돌담길이") + 1]) if "--돌담길이" in a else 4.0
    print(f"모션: 돌담({_kind}) y {WY0:.2f}~{WY1:.2f}m 두께 {WY1 - WY0:.2f}m 높이 {_top:.2f}m 길이 {WLEN}m")
    # 재질: Poly Haven rock_boulder_dry (CC0), 돌마다 상자 투영 + 밝기 조금씩 다르게
    _td = os.path.join(ROOT, "models", "polyhaven", "_tex", "rock_boulder_dry"); os.makedirs(_td, exist_ok=True); _tx = {}; _ff = None
    for k_ in ("Diffuse", "nor_gl", "Rough"):
        p_ = os.path.join(_td, f"{k_}_1k.jpg")
        if not os.path.exists(p_):
            _ff = _ff or json.load(urllib.request.urlopen(urllib.request.Request("https://api.polyhaven.com/files/rock_boulder_dry", headers={"User-Agent": "asset-fetcher/1.0"})))
            open(p_, "wb").write(urllib.request.urlopen(urllib.request.Request(_ff[k_]["1k"]["jpg"]["url"], headers={"User-Agent": "asset-fetcher/1.0"})).read())
        _tx[k_] = p_
    _sm = bpy.data.materials.new("돌담"); _sm.use_nodes = True; _nt = _sm.node_tree; _bs = _nt.nodes["Principled BSDF"]
    _tc = _nt.nodes.new("ShaderNodeTexCoord"); _mp = _nt.nodes.new("ShaderNodeMapping"); _mp.inputs["Scale"].default_value = (1.6, 1.6, 1.6)
    _nt.links.new(_tc.outputs["Object"], _mp.inputs[0])
    _im = {}
    for k_ in ("Diffuse", "nor_gl", "Rough"):
        n_ = _nt.nodes.new("ShaderNodeTexImage"); n_.image = bpy.data.images.load(_tx[k_]); n_.projection = "BOX"; n_.projection_blend = 0.3
        if k_ != "Diffuse": n_.image.colorspace_settings.name = "Non-Color"
        _nt.links.new(_mp.outputs[0], n_.inputs[0]); _im[k_] = n_
    _oi = _nt.nodes.new("ShaderNodeObjectInfo"); _hs = _nt.nodes.new("ShaderNodeHueSaturation")
    _mr = _nt.nodes.new("ShaderNodeMapRange"); _mr.inputs["To Min"].default_value = 0.28; _mr.inputs["To Max"].default_value = 0.6
    _nt.links.new(_oi.outputs["Random"], _mr.inputs["Value"]); _nt.links.new(_mr.outputs[0], _hs.inputs["Value"])
    _nt.links.new(_im["Diffuse"].outputs["Color"], _hs.inputs["Color"]); _nt.links.new(_hs.outputs[0], _bs.inputs["Base Color"])
    _nt.links.new(_im["Rough"].outputs["Color"], _bs.inputs["Roughness"])
    _nm = _nt.nodes.new("ShaderNodeNormalMap"); _nm.inputs["Strength"].default_value = 1.0
    _nt.links.new(_im["nor_gl"].outputs["Color"], _nm.inputs["Color"]); _nt.links.new(_nm.outputs[0], _bs.inputs["Normal"])
    # 돌 쌓기: 줄마다 높이 13~20cm, 길이 22~45cm, 앞뒤 두 겹(두께가 얇으면 한 겹), 맨 위는 납작한 덮개돌 — 윗면이 _top 에 맞게
    _ntex = bpy.data.textures.new("돌울퉁", "CLOUDS"); _ntex.noise_scale = 0.09; _ntex.noise_depth = 2
    _depth = WY1 - WY0; _rows = max(2, round(_top / 0.17)); _rh = _top / _rows
    _lay = 1 if _depth < 0.45 else max(2, round(_depth / 0.35))
    for r_ in range(_rows):
        z0 = r_ * _rh
        for l_ in range(_lay):
            dy = _depth / _lay; yc_ = WY0 + dy * (l_ + 0.5)
            x_ = WXC - WLEN / 2 + _rnd.uniform(0, 0.2) * (r_ % 2)
            while x_ < WXC + WLEN / 2:
                ln = _rnd.uniform(0.18, 0.42); ln = min(ln, WXC + WLEN / 2 - x_)
                if ln < 0.08: break
                h_ = _rh * _rnd.uniform(0.92, 1.05) if r_ < _rows - 1 else _rh
                bpy.ops.mesh.primitive_cube_add(size=1, location=(x_ + ln / 2, yc_ + _rnd.uniform(-0.02, 0.02), z0 + h_ / 2))
                st = bpy.context.object; st.name = "돌"; st.scale = (ln * 0.97, dy * _rnd.uniform(0.9, 1.0), h_ * 0.97)
                bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)   # 모서리 둥글기가 돌 크기와 상관없이 고르게
                st.rotation_euler = (_rnd.uniform(-0.04, 0.04), _rnd.uniform(-0.04, 0.04), _rnd.uniform(-0.05, 0.05))
                bv = st.modifiers.new("둥글게", "BEVEL"); bv.width = min(0.05, h_ * 0.3); bv.segments = 2
                sd_ = st.modifiers.new("잘게", "SUBSURF"); sd_.levels = sd_.render_levels = 2
                dp = st.modifiers.new("울퉁불퉁", "DISPLACE"); dp.texture = _ntex; dp.strength = 0.05; dp.texture_coords = "GLOBAL"
                st.data.materials.append(_sm); x_ += ln
    bpy.ops.object.select_all(action="DESELECT")
    for o in _sel0: o.select_set(True)
    bpy.context.view_layer.objects.active = _act0

# ── 공중 발판 (--모션발판): 바닥 없이 하늘에 뜬 벽돌을 딛고 건너감 (사용자 2026-12-16 '바닥은 공중이고 공중에 떠 있는 벽돌을 딛고 건너가는 테스트')
#   원본에서 발이 땅에 닿아 멈춘 때(발목이 땅에서 5cm 안, 느림)를 한 걸음씩 묶어 → 그 발자국 밑에 벽돌 덩어리, 윗면 = 땅 높이(0)
#   그림자 받는 바닥은 지우고, 주변 아래쪽에 떠 있는 벽돌 몇 개(깊이감) — --발판재질 red_brick_03(기본, Poly Haven CC0)
if "--모션발판" in a:
    import random as _rnd
    _rnd.seed(11); _act0 = bpy.context.view_layer.objects.active; _sel0 = list(bpy.context.selected_objects)
    if "fl" in globals() and fl is not None and fl.name in bpy.data.objects: bpy.data.objects.remove(fl, do_unlink=True)
    _H0 = MW @ PB["Hips"].head
    _wp = lambda p: V((_H0.x + p.x * _S, _H0.y + p.y * _S, 0))
    _steps = []
    for nm in ("Left", "Right"):
        run = []
        for i_ in range(len(_J)):
            p0 = _J[max(0, i_ - 1)][f"{nm}Ankle"]; p1 = _J[min(len(_J) - 1, i_ + 1)][f"{nm}Ankle"]
            v_ = p1 - p0; v_.z = 0
            on = (_J[i_][f"{nm}Ankle"].z - _SANK0) < 0.05 and v_.length * 12 < 0.5
            if on: run.append(i_)
            if (not on or i_ == len(_J) - 1) and run:
                if len(run) >= 2:
                    c = sum(((_J[k][f"{nm}Ankle"] + _J[k][f"{nm}Toe"]) / 2 for k in run), V((0, 0, 0))) / len(run)
                    d = _J[run[len(run) // 2]][f"{nm}Toe"] - _J[run[len(run) // 2]][f"{nm}Ankle"]
                    _steps.append((_wp(c), math.atan2(d.y, d.x), run[0], run[-1]))
                run = []
    # 두 발로 뛰는 동작(01_01 앞으로 뛰기)은 두 발이 한 벽돌에 함께 내림 → 가깝고(45cm 안) 때가 겹치거나 붙은(0.5초 안) 발자국은 한 벽돌로 합침
    _steps.sort(key=lambda st: st[2]); _mg = []
    for st in _steps:
        for g_ in _mg:
            if (st[0] - g_["p"]).length < 0.45 * max(1.0, _S) and st[2] <= g_["r1"] + 12 and st[3] >= g_["r0"] - 12:
                g_["ps"].append(st[0]); g_["p"] = sum(g_["ps"], V((0, 0, 0))) / len(g_["ps"]); g_["r0"] = min(g_["r0"], st[2]); g_["r1"] = max(g_["r1"], st[3]); g_["n"] += 1; break
        else: _mg.append({"p": st[0], "ps": [st[0]], "yaw": st[1], "r0": st[2], "r1": st[3], "n": 1})
    _steps = [(g_["p"], g_["yaw"], g_["r0"], g_["r1"], g_["n"] > 1) for g_ in _mg]
    _mn = a[a.index("--발판재질") + 1] if "--발판재질" in a else "red_brick_03"
    _td = os.path.join(ROOT, "models", "polyhaven", "_tex", _mn); os.makedirs(_td, exist_ok=True); _tx = {}; _ff = None
    for k_ in ("Diffuse", "nor_gl", "Rough"):
        p_ = os.path.join(_td, f"{k_}_1k.jpg")
        if not os.path.exists(p_):
            _ff = _ff or json.load(urllib.request.urlopen(urllib.request.Request(f"https://api.polyhaven.com/files/{_mn}", headers={"User-Agent": "asset-fetcher/1.0"})))
            open(p_, "wb").write(urllib.request.urlopen(urllib.request.Request(_ff[k_]["1k"]["jpg"]["url"], headers={"User-Agent": "asset-fetcher/1.0"})).read())
        _tx[k_] = p_
    _bm = bpy.data.materials.new("벽돌발판"); _bm.use_nodes = True; _nt = _bm.node_tree; _bs = _nt.nodes["Principled BSDF"]
    _tc = _nt.nodes.new("ShaderNodeTexCoord"); _mp = _nt.nodes.new("ShaderNodeMapping"); _mp.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
    _nt.links.new(_tc.outputs["Object"], _mp.inputs[0]); _im = {}
    for k_ in ("Diffuse", "nor_gl", "Rough"):
        n_ = _nt.nodes.new("ShaderNodeTexImage"); n_.image = bpy.data.images.load(_tx[k_]); n_.projection = "BOX"; n_.projection_blend = 0.15
        if k_ != "Diffuse": n_.image.colorspace_settings.name = "Non-Color"
        _nt.links.new(_mp.outputs[0], n_.inputs[0]); _im[k_] = n_
    _oi = _nt.nodes.new("ShaderNodeObjectInfo"); _hs = _nt.nodes.new("ShaderNodeHueSaturation")
    _mr = _nt.nodes.new("ShaderNodeMapRange"); _mr.inputs["To Min"].default_value = 0.75; _mr.inputs["To Max"].default_value = 1.05
    _nt.links.new(_oi.outputs["Random"], _mr.inputs["Value"]); _nt.links.new(_mr.outputs[0], _hs.inputs["Value"])
    _nt.links.new(_im["Diffuse"].outputs["Color"], _hs.inputs["Color"]); _nt.links.new(_hs.outputs[0], _bs.inputs["Base Color"])
    _nt.links.new(_im["Rough"].outputs["Color"], _bs.inputs["Roughness"])
    _nm = _nt.nodes.new("ShaderNodeNormalMap"); _nm.inputs["Strength"].default_value = 1.0
    _nt.links.new(_im["nor_gl"].outputs["Color"], _nm.inputs["Color"]); _nt.links.new(_nm.outputs[0], _bs.inputs["Normal"])
    _ntex = bpy.data.textures.new("벽돌울퉁", "CLOUDS"); _ntex.noise_scale = 0.1
    def _brick(loc, yaw, L=0.36, W=0.3, T=0.3, tilt=0.0):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(loc.x, loc.y, loc.z - T / 2)); b_ = bpy.context.object; b_.name = "발판"
        b_.scale = (L, W, T); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        b_.rotation_euler = (_rnd.uniform(-tilt, tilt), _rnd.uniform(-tilt, tilt), yaw)
        bv = b_.modifiers.new("둥글게", "BEVEL"); bv.width = 0.02; bv.segments = 2
        sd_ = b_.modifiers.new("잘게", "SUBSURF"); sd_.levels = sd_.render_levels = 1; sd_.subdivision_type = "SIMPLE"
        dp = b_.modifiers.new("깨진결", "DISPLACE"); dp.texture = _ntex; dp.strength = 0.02; dp.texture_coords = "GLOBAL"
        b_.data.materials.append(_bm); return b_
    _pads = [(_brick(p_, yaw + _rnd.uniform(-0.12, 0.12), *((0.42, 0.55) if two else ())), r0, r1) for p_, yaw, r0, r1, two in _steps]
    ys = [st[0].y for st in _steps] or [0.0]; xs = [st[0].x for st in _steps] or [0.0]
    _deco = []
    for k in range(int(a[a.index("--떠있는벽돌") + 1]) if "--떠있는벽돌" in a else 18):     # 주변 아래쪽에 떠 있는 벽돌(깊이감)
        loc = V((sum(xs) / len(xs) + _rnd.choice((-1, 1)) * _rnd.uniform(1.5, 7), _rnd.uniform(min(ys) - 4, max(ys) + 4), _rnd.uniform(-7, 0.8)))
        _deco.append((_brick(loc, _rnd.uniform(0, 6.28), *(_rnd.uniform(0.3, 0.7), _rnd.uniform(0.25, 0.5), _rnd.uniform(0.15, 0.35)), tilt=0.5), _rnd.uniform(0, 6.28), _rnd.uniform(0.25, 0.5)))
    # 스프링 쿠션 (사용자 2026-12-16 '벽돌에 딛고 설 때 조금의 쿠션이 작용 — 스프링처럼'): 발이 올라오면 벽돌이 --발판쿠션(기본 8cm)만큼
    #   눌리며 살짝 출렁이고, 발이 떠나면 통통 튀며 제자리로(감쇠 진동 1.8Hz — 사용자 2026-12-16 "8cm 로 더 세게, 부드럽게"). 인물도 디딘 벽돌이 눌린 만큼 함께 내려감
    _CA = float(a[a.index("--발판쿠션") + 1]) if "--발판쿠션" in a else 0.08
    _w = 2 * math.pi * 1.8; _z = 0.35; _NFJ = len(_J)
    _disp = []
    for ob, r0, r1 in _pads:
        x_, v_, out = 0.0, 0.0, []
        for i_ in range(_NFJ):
            ld = r0 - 1 <= i_ <= r1
            tgt = -_CA * min(1.0, (i_ - r0 + 2) / 6) if ld else 0.0              # 디딜 때 무게가 0.25초에 걸쳐 천천히 실림 (사용자 2026-12-16 '딛고 설 때 부드럽게')
            zz = 0.75 if ld else _z                                               # 딛는 동안은 출렁임 거의 없이 스르륵, 떼면 통통
            for _ in range(8):
                dt = 1 / 24 / 8; acc = -_w * _w * (x_ - tgt) - 2 * zz * _w * v_; v_ += acc * dt; x_ += v_ * dt
            out.append(x_)
        _disp.append(out)
    # 인물이 내려가는 양: 디딘 벽돌들 눌림의 평균을 앞뒤 0.2초로 고르게 (발 바꿀 때 몸이 툭 떨어지거나 튀지 않게)
    _raw = []
    for k_ in range(_NFJ):
        on_ = [_disp[n_][k_] for n_, (ob, r0, r1) in enumerate(_pads) if r0 - 1 <= k_ <= r1]
        _raw.append(sum(on_) / len(on_) if on_ else 0.0)
    _BD = [sum(_raw[max(0, k_ - 2):k_ + 3]) / len(_raw[max(0, k_ - 2):k_ + 3]) for k_ in range(_NFJ)]
    _PZ = [ob.location.z for ob, _, _ in _pads]; _DZ = [ob.location.z for ob, _, _ in _deco]
    _walk_m = walk
    def walk(i):
        r_ = _walk_m(i); k_ = min(i, _NFJ - 1)
        for n_, (ob, r0, r1) in enumerate(_pads): ob.location.z = _PZ[n_] + _disp[n_][k_]
        for n_, (ob, ph, am) in enumerate(_deco): ob.location.z = _DZ[n_] + 0.06 * math.sin(i / 24 * am * 2 * math.pi + ph)   # 둥실둥실
        if abs(_BD[k_]) > 1e-5:
            dz = _BD[k_]; hp_ = PB["Hips"]; hp_.matrix = mathutils.Matrix.Translation(M3i @ V((0, 0, dz))) @ hp_.matrix; bpy.context.view_layer.update()
        return r_
    print(f"모션: 공중 발판 {len(_steps)}개(쿠션 {_CA * 100:.0f}cm) + 떠 있는 벽돌, 바닥 없음")
    bpy.ops.object.select_all(action="DESELECT")
    for o in _sel0: o.select_set(True)
    bpy.context.view_layer.objects.active = _act0

# ── 무너진 옛 벽돌담 (--모션벽돌담 [--담높이 1.5]): 달리는 길을 따라 벽돌담을 쌓고 그 윗면 위를 뛰어다님 (사용자 2026-12-16 '부분적으로 무너진 옛 벽돌담 위를 뛰어다님 테스트')
#   발자국 자리는 윗면 = 발 높이(0), 발과 발 사이(공중에 뜬 때)는 군데군데 V 자로 무너져 내려앉음, 무너진 벽돌은 아래 풀밭에 흩어짐
#   벽돌 하나하나(앞뒤 두 겹 + 안쪽 회반죽)를 한 덩어리 그물로 — 벽돌마다 색이 조금씩 다르고 오래돼 깨진 모서리
if "--모션벽돌담" in a:
    import random as _rnd, bmesh as _bmesh
    _rnd.seed(5); _act0 = bpy.context.view_layer.objects.active; _sel0 = list(bpy.context.selected_objects)
    if "fl" in globals() and fl is not None and fl.name in bpy.data.objects: bpy.data.objects.remove(fl, do_unlink=True)
    _WH = float(a[a.index("--담높이") + 1]) if "--담높이" in a else 1.5
    _H0 = MW @ PB["Hips"].head
    _wp = lambda p: V((_H0.x + p.x * _S, _H0.y + p.y * _S, 0))
    _st = []
    for nm in ("Left", "Right"):
        run = []
        for i_ in range(len(_J)):
            p0 = _J[max(0, i_ - 1)][f"{nm}Ankle"]; p1 = _J[min(len(_J) - 1, i_ + 1)][f"{nm}Ankle"]
            v_ = p1 - p0; v_.z = 0
            on = (_J[i_][f"{nm}Ankle"].z - _SANK0) < 0.06 and v_.length * 12 < 0.7
            if on: run.append(i_)
            if (not on or i_ == len(_J) - 1) and run:
                if len(run) >= 2:
                    c = sum(((_J[k][f"{nm}Ankle"] + _J[k][f"{nm}Toe"]) / 2 for k in run), V((0, 0, 0))) / len(run)
                    _st.append((_wp(c), run[0]))
                run = []
    _st.sort(key=lambda s_: s_[1])
    ys = [p_.y for p_, _ in _st]; xs = [p_.x for p_, _ in _st]
    _WX = sorted(xs)[len(xs) // 2] if xs else 0.0                     # 담 가운데 줄 = 발자국 가운데
    _y0, _y1 = (min(ys) - 1.6, max(ys) + 1.6) if ys else (-3.0, 3.0)
    # 무너진 곳: 발자국 사이(진행 방향으로 0.6m 넘게 떨어진 곳)마다 60% 확률, 발 자리 ±0.2m 는 남김
    _fy = sorted(ys); _notch = []
    for k in range(len(_fy) - 1):
        g0, g1 = _fy[k] + 0.22, _fy[k + 1] - 0.22
        if g1 - g0 > 0.15: _notch.append((g0, g1, (_rnd.uniform(0.45, 0.7) if k % 2 else _rnd.uniform(0.15, 0.3)) * _WH))   # 깊게·얕게 번갈아
    _notch.append((_y1 - 0.9, _y1 + 0.1, _WH * 0.75)); _notch.append((_y0 - 0.1, _y0 + 0.7, _WH * 0.6))   # 양 끝도 허물어짐
    BL, BH, CL, CH = 0.205, 0.058, 0.225, 0.072                        # 벽돌 길이·높이, 칸(줄눈 포함)
    _WT = 0.46
    def _top(y):
        t = 0.0
        for g0, g1, dp in _notch:
            if g0 < y < g1:
                u = (y - g0) / (g1 - g0); t = min(t, -dp * (1 - abs(2 * u - 1) ** 1.6))
        return t
    bm = _bmesh.new(); col = bm.loops.layers.color.new("벽돌색"); MI = []
    def _box(cx, cy, cz, sx, sy, sz, rgb, mat, rz=0.0, rx=0.0):
        r = _bmesh.ops.create_cube(bm, size=1.0)["verts"]
        _bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=r)
        if rx or rz: _bmesh.ops.rotate(bm, verts=r, cent=(0, 0, 0), matrix=mathutils.Euler((rx, 0, rz)).to_matrix())
        _bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=r)
        fs = {f for v in r for f in v.link_faces}
        for f in fs:
            f.material_index = mat
            for lp in f.loops: lp[col] = (*rgb, 1.0)
    nrow = int(_WH / CH) + 1; yy = _y0; ncol = 0
    while yy < _y1:
        ncol += 1; yy += CL
    for r_ in range(nrow):
        z0 = -_WH + r_ * CH
        off = (CL / 2) * (r_ % 2)
        for c_ in range(ncol + 1):
            yc = _y0 + c_ * CL + off - CL / 2
            if yc < _y0 or yc > _y1: continue
            nearf = any(abs(yc - fy_) < 0.17 for fy_ in _fy)
            top = _top(yc) + (_rnd.choice((0, 0, -CH, -CH, -2 * CH)) if _top(yc) < -0.05 else (0 if nearf else _rnd.choice((0, 0, 0, -CH))))   # 무너진 가장자리·윗줄은 들쭉날쭉 (발 자리는 그대로)
            if z0 + CH > top + 1e-4: continue
            if z0 + CH > -1e-4 and top > -1e-4: pass
            # 회반죽(안쪽, 짙은 회색) + 앞뒤 벽돌 두 장
            _box(_WX, yc, z0 + CH / 2, _WT - 0.025, CL, CH, (0.44, 0.41, 0.36), 1)
            for side in (-1, 1):
                if _rnd.random() < (0.07 if z0 < top - 0.25 else 0.0): continue            # 빠진 벽돌
                _bc = (_rnd.uniform(0.38, 0.55), _rnd.uniform(0.2, 0.28), _rnd.uniform(0.14, 0.2))
                k_ = _rnd.uniform(0.6, 1.05); rgb = tuple(min(1.0, v_ * k_) for v_ in _bc)
                _box(_WX + side * (_WT / 2 - 0.05), yc + _rnd.uniform(-0.004, 0.004), z0 + CH / 2 + _rnd.uniform(-0.002, 0.002),
                     0.1 + _rnd.uniform(-0.004, 0.004), BL, BH, rgb, 0, rz=_rnd.uniform(-0.015, 0.015), rx=_rnd.uniform(-0.01, 0.01))
    # 무너진 벽돌 더미: 무너진 곳 아래 풀밭에 흩어짐
    for g0, g1, dp in _notch:
        n_ = int((g1 - g0) * dp * 60)
        for _ in range(n_):
            ry = _rnd.uniform(g0 - 0.2, g1 + 0.2); rxp = _WX + _rnd.choice((-1, 1)) * abs(_rnd.gauss(0.45, 0.35))
            _bc = (_rnd.uniform(0.42, 0.62), _rnd.uniform(0.17, 0.27), _rnd.uniform(0.10, 0.16))
            _box(rxp, ry, -_WH + BH / 2 + abs(_rnd.gauss(0, 0.04)), 0.1, BL * _rnd.choice((1, 1, 0.6, 0.45)), BH, _bc, 0,
                 rz=_rnd.uniform(0, 3.14), rx=_rnd.choice((0, 0, 0.3, -0.25, 1.57)))
    me_ = bpy.data.meshes.new("무너진벽돌담"); bm.to_mesh(me_); bm.free()
    wall = bpy.data.objects.new("무너진벽돌담", me_); bpy.context.scene.collection.objects.link(wall)
    bv = wall.modifiers.new("깨진모서리", "BEVEL"); bv.width = 0.012; bv.segments = 1; bv.limit_method = "ANGLE"
    # 재질: 벽돌(벽돌마다 색 + 얼룩 + 거친 결), 회반죽
    m0 = bpy.data.materials.new("옛벽돌"); m0.use_nodes = True; nt = m0.node_tree; bs = nt.nodes["Principled BSDF"]
    ca = nt.nodes.new("ShaderNodeVertexColor"); ca.layer_name = "벽돌색"
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 18; nz.inputs["Detail"].default_value = 8; nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nz2 = nt.nodes.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 1.2; nz2.inputs["Detail"].default_value = 4; nt.links.new(tc.outputs["Object"], nz2.inputs["Vector"])
    rm = nt.nodes.new("ShaderNodeMapRange"); rm.inputs["From Min"].default_value = 0.35; rm.inputs["From Max"].default_value = 0.7; rm.inputs["To Min"].default_value = 0.55; rm.inputs["To Max"].default_value = 1.1
    nt.links.new(nz.outputs["Fac"], rm.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1.0
    nt.links.new(ca.outputs["Color"], mul.inputs[6]); nt.links.new(rm.outputs[0], mul.inputs[7])
    grime = nt.nodes.new("ShaderNodeMix"); grime.data_type = "RGBA"; grime.inputs[7].default_value = (0.12, 0.11, 0.08, 1)   # 오래된 때·이끼 얼룩
    gm = nt.nodes.new("ShaderNodeMapRange"); gm.inputs["From Min"].default_value = 0.42; gm.inputs["From Max"].default_value = 0.72; gm.inputs["To Max"].default_value = 0.7
    nt.links.new(nz2.outputs["Fac"], gm.inputs["Value"]); nt.links.new(gm.outputs[0], grime.inputs["Factor"]); nt.links.new(mul.outputs[2], grime.inputs[6])
    nt.links.new(grime.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.9
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.35; bump.inputs["Distance"].default_value = 0.004
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs[0], bs.inputs["Normal"])
    m1 = bpy.data.materials.new("회반죽"); m1.use_nodes = True; b1 = m1.node_tree.nodes["Principled BSDF"]; b1.inputs["Base Color"].default_value = (0.3, 0.29, 0.26, 1); b1.inputs["Roughness"].default_value = 1.0
    me_.materials.append(m0); me_.materials.append(m1)
    # 땅: 장소 사진의 땅을 그대로 쓰고 그림자만 받는 바닥을 담 밑(-담높이)에 (풀 무늬 바닥은 흙빛 판처럼 보였음)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(_WX, (_y0 + _y1) / 2, -_WH)); gnd = bpy.context.object; gnd.name = "땅그림자"; gnd.is_shadow_catcher = True
    print(f"모션: 무너진 벽돌담 길이 {_y1 - _y0:.1f}m 높이 {_WH}m, 발자국 {len(_st)}개, 무너진 곳 {len(_notch)}곳, 면 {len(me_.polygons)}")
    bpy.ops.object.select_all(action="DESELECT")
    for o in _sel0: o.select_set(True)
    bpy.context.view_layer.objects.active = _act0

# ── 손에 든 머그컵 (--모션컵 [R|L] [--컵감싸기 0.6]): 커피 마시기 모션(CMU 137_21 우아한 여성·137_26 등)에 컵을 쥐여 줌 (사용자 2026-12-16 '커피 마시는 동작 — 우아한 여성')
#   모션 자료엔 손가락·손목 돌림이 없음 → ① 손가락을 컵 둘레로 C 자로 굽혀 두고(base 에 저장 — 장마다 그대로) ② 장마다 손목을 돌려 컵이 똑바로 서게,
#   입 가까이 오면 입 쪽으로 기울여 마시는 모양 ③ 컵은 흰 도자기 머그(직접 만듦)·커피, 손 뼈에 붙임
if "--모션컵" in a:
    import bmesh as _bmesh
    _ci = a.index("--모션컵"); _CS = a[_ci + 1] if _ci + 1 < len(a) and a[_ci + 1] in ("R", "L") else "R"
    _CW = float(a[a.index("--컵감싸기") + 1]) if "--컵감싸기" in a else 0.6
    for b in PB: b.matrix_basis = base[b.name]
    bpy.context.view_layer.update()
    curl(_CS, _CW, thumb=0.5)
    for f_ in ("Index", "Middle", "Ring", "Little", "Thumb"):
        for k_ in (1, 2, 3):
            n_ = f"{f_}{k_}.{_CS}"
            if n_ in PB: base[n_] = PB[n_].matrix_basis.copy()
    bpy.context.view_layer.update()
    # 입 자리(머리 뼈 기준): 처음 자세에서 머리 높이 둘레 몸 그물의 가장 앞(코끝) → 3.5cm 아래·1cm 뒤
    _hb = PB["Head"]; _hw = MW @ _hb.head
    _bodyo = next((o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith(".body")), None)
    _vz = [_bodyo.matrix_world @ v.co for v in _bodyo.data.vertices] if _bodyo else []
    _vz = [p for p in _vz if _hw.z + 0.02 < p.z < _hw.z + 0.12 and abs(p.x - _hw.x) < 0.03]
    _nose = min(_vz, key=lambda p: p.y) if _vz else _hw + V((0, -0.1, 0.06))
    _mouthW = _nose + V((0, 0.012, -0.035))
    _MOUTH_L = (MW @ _hb.matrix).inverted() @ _mouthW
    # 머그: 반지름 3.9cm·높이 9.5cm, 두께 4mm, 손잡이(고리), 안에 커피
    _R, _HH = 0.039, 0.095
    me_ = bpy.data.meshes.new("머그"); bm_ = _bmesh.new()
    _bmesh.ops.create_cone(bm_, cap_ends=True, cap_tris=False, segments=48, radius1=_R * 0.94, radius2=_R, depth=_HH)
    top_ = [f for f in bm_.faces if all(v.co.z > _HH / 2 - 1e-5 for v in f.verts)]
    _bmesh.ops.delete(bm_, geom=top_, context="FACES_ONLY")
    _bmesh.ops.translate(bm_, verts=bm_.verts, vec=(0, 0, _HH / 2))
    bm_.to_mesh(me_); bm_.free()
    mug = bpy.data.objects.new("머그컵", me_); bpy.context.scene.collection.objects.link(mug)
    sol_ = mug.modifiers.new("두께", "SOLIDIFY"); sol_.thickness = 0.004; sol_.offset = -1
    bev_ = mug.modifiers.new("모서리", "BEVEL"); bev_.width = 0.0015; bev_.segments = 2
    mug.modifiers.new("부드럽게", "SUBSURF").levels = 1
    for p_ in me_.polygons: p_.use_smooth = True
    me2 = bpy.data.meshes.new("손잡이"); bm_ = _bmesh.new()
    _bmesh.ops.create_circle(bm_, cap_ends=False, segments=12, radius=0.0055)
    prof = list(bm_.verts)
    # 고리: 컵 옆(+x)에 붙은 반원 — 단면 원을 반원 길을 따라 돌림
    for v in prof: v.co = V((v.co.x, 0, v.co.y))
    _bmesh.ops.translate(bm_, verts=prof, vec=(0.028, 0, 0))
    _bmesh.ops.spin(bm_, geom=list(bm_.verts) + list(bm_.edges), cent=(0, 0, 0), axis=(0, 1, 0), angle=math.pi, steps=16)
    _bmesh.ops.rotate(bm_, verts=bm_.verts, cent=(0, 0, 0), matrix=mathutils.Matrix.Rotation(-math.pi / 2, 3, "Y"))
    _bmesh.ops.scale(bm_, verts=bm_.verts, vec=(0.75, 1, 1))
    _bmesh.ops.translate(bm_, verts=bm_.verts, vec=(_R - 0.002, 0, _HH * 0.52))
    bm_.to_mesh(me2); bm_.free()
    for p_ in me2.polygons: p_.use_smooth = True
    hdl = bpy.data.objects.new("머그손잡이", me2); bpy.context.scene.collection.objects.link(hdl); hdl.parent = mug
    me3 = bpy.data.meshes.new("커피"); bm_ = _bmesh.new()
    _bmesh.ops.create_circle(bm_, cap_ends=True, segments=48, radius=_R - 0.0045)
    _bmesh.ops.translate(bm_, verts=bm_.verts, vec=(0, 0, _HH * 0.82)); bm_.to_mesh(me3); bm_.free()
    cof = bpy.data.objects.new("커피", me3); bpy.context.scene.collection.objects.link(cof); cof.parent = mug
    m1 = bpy.data.materials.new("머그도자기"); m1.use_nodes = True; p1 = m1.node_tree.nodes["Principled BSDF"]
    p1.inputs["Base Color"].default_value = (0.86, 0.84, 0.80, 1); p1.inputs["Roughness"].default_value = 0.18
    if "Coat Weight" in p1.inputs: p1.inputs["Coat Weight"].default_value = 0.6
    m2 = bpy.data.materials.new("커피물"); m2.use_nodes = True; p2 = m2.node_tree.nodes["Principled BSDF"]
    p2.inputs["Base Color"].default_value = (0.09, 0.045, 0.02, 1); p2.inputs["Roughness"].default_value = 0.08
    for o_, m_ in ((mug, m1), (hdl, m1), (cof, m2)): o_.data.materials.append(m_)
    # 컵 축 = 검지 뿌리 → 새끼 뿌리 반대(검지 쪽이 위), 컵 가운데 = 손바닥에서 손바닥 방향으로 반지름 + 1.2cm
    def _cup_frame():
        bpy.context.view_layer.update()
        h_ = MW @ PB[f"Hand.{_CS}"].head; m_ = MW @ PB[f"Middle1.{_CS}"].head
        ax_ = ((MW @ PB[f"Index1.{_CS}"].head) - (MW @ PB[f"Little1.{_CS}"].head)).normalized()
        pn_ = palm_now(_CS); pn_ = (pn_ - ax_ * ax_.dot(pn_)).normalized()
        c_ = h_ * 0.3 + m_ * 0.7 + pn_ * (_R + 0.012)
        return c_, ax_, pn_
    c0, ax0, pn0 = _cup_frame()
    zc = ax0; xc = zc.cross(pn0).normalized() * (1 if _CS == 'R' else -1)   # 손잡이는 옆으로(손바닥·손가락에 묻히지 않게)
    yc = zc.cross(xc).normalized(); xc = yc.cross(zc).normalized()
    Mc = mathutils.Matrix((xc, yc, zc)).transposed().to_4x4()
    mug.matrix_world = mathutils.Matrix.Translation(c0 - zc * (_HH * 0.5)) @ Mc
    _mw = mug.matrix_world.copy(); mug.parent = arm; mug.parent_type = "BONE"; mug.parent_bone = f"Hand.{_CS}"
    bpy.context.view_layer.update(); mug.matrix_world = _mw
    _SIP_D = float(a[a.index("--마시는거리") + 1]) if "--마시는거리" in a else 0.16
    # 마시기(--마시기시각 t1,t2,... 초, 영상 기준): 그 시각에 0.9초 동안 팔을 들어 컵 입구를 입에 대고 1.3초 마신 뒤 0.9초에 내림 (모션엔 컵을 입에 대는 동작이 없어서 — 137_21)
    _SIPT = [float(v) for v in a[a.index("--마시기시각") + 1].split(",")] if "--마시기시각" in a else []
    def _sipw(i):
        t_ = i / 24.0                                       # walk(i) 의 i = 영상 장 번호 (24장/초)
        w_ = 0.0
        for s_ in _SIPT:
            u_ = t_ - s_
            if 0 <= u_ < 0.9: w_ = max(w_, sm_(u_ / 0.9))
            elif 0.9 <= u_ < 2.2: w_ = 1.0
            elif 2.2 <= u_ < 3.1: w_ = max(w_, 1 - sm_((u_ - 2.2) / 0.9))
        return w_
    sm_ = lambda u: u * u * (3 - 2 * u)
    def _upright(tilt_, fwd_):
        c_, ax_, _ = _cup_frame()
        up_ = V((0, 0, 1))
        if tilt_ > 0: up_ = (up_ - fwd_ * (1.1 * tilt_)).normalized()     # 마실 때: 컵 위쪽이 얼굴 쪽으로(바닥이 들림)
        q_ = ax_.rotation_difference(up_)
        pb_ = PB[f"Hand.{_CS}"]; R_ = (M3i @ q_.to_matrix() @ M3).to_4x4()
        T1 = mathutils.Matrix.Translation(pb_.head); T0_ = mathutils.Matrix.Translation(-pb_.head)
        pb_.matrix = T1 @ R_ @ T0_ @ pb_.matrix; bpy.context.view_layer.update()
    def _ik(T_):
        ub_, fa_, hb_ = f"UpperArm.{_CS}", f"ForeArm.{_CS}", f"Hand.{_CS}"
        bpy.context.view_layer.update()
        S_ = MW @ PB[ub_].head; E_ = MW @ PB[fa_].head; Wr_ = MW @ PB[hb_].head
        L1, L2 = (E_ - S_).length, (Wr_ - E_).length
        dv = T_ - S_; d_ = max(0.05, min(dv.length, L1 + L2 - 0.005)); n_ = dv.normalized()
        a_ = (L1 * L1 - L2 * L2 + d_ * d_) / (2 * d_); h_ = math.sqrt(max(0.0, L1 * L1 - a_ * a_))
        pole = (E_ - S_) - n_ * n_.dot(E_ - S_)
        pole = pole.normalized() if pole.length > 1e-5 else V((0, 0, -1))
        En = S_ + n_ * a_ + pole * h_
        set_world_aim(ub_, lambda: MW @ PB[fa_].head, En)
        set_world_aim(fa_, lambda: MW @ PB[hb_].head, S_ + n_ * d_)
    _walk_c = walk
    def walk(i):
        r_ = _walk_c(i)
        bpy.context.view_layer.update()
        hm_ = MW @ PB["Head"].matrix
        mo_ = hm_ @ _MOUTH_L
        fwd_ = mo_ - (MW @ PB["Head"].head); fwd_.z = 0; fwd_ = fwd_.normalized() if fwd_.length > 1e-5 else V((0, -1, 0))
        w_ = _sipw(i)
        c_, ax_, _ = _cup_frame(); rim_ = c_ + ax_ * (_HH * 0.5)
        auto_ = max(0.0, min(1.0, (_SIP_D - (rim_ - mo_).length) / (_SIP_D * 0.6)))
        _upright(max(w_, auto_), fwd_)
        if w_ > 0:
            if "Head" in PB: rot_world_q("Head", mathutils.Quaternion(fwd_.cross(V((0, 0, 1))).normalized(), -0.12 * w_))   # 고개를 살짝 뒤로
            bpy.context.view_layer.update(); mo_ = (MW @ PB["Head"].matrix) @ _MOUTH_L
            tgt_ = mo_ + fwd_ * (_R * 0.8) + V((0, 0, -0.008))      # 컵 입구 가운데 = 입 앞 (가장자리가 입술에)
            for _it in range(3):
                c_, ax_, _ = _cup_frame(); rim_ = c_ + ax_ * (_HH * 0.5)
                Wr_ = MW @ PB[f"Hand.{_CS}"].head
                want_ = rim_ + (tgt_ - rim_) * w_
                _ik(Wr_ + (want_ - rim_))
                _upright(w_, fwd_)
        return r_
    print(f"모션: 머그컵 — {_CS} 손, 감싸기 {_CW}, 입 자리 {tuple(round(v, 3) for v in _mouthW)}")
