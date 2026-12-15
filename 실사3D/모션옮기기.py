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
print(f"모션: {_MP.split('/')[-1]} 원본 {_d.length / (_NF / 24.0):.2f}m/초 ({_SPD}배속), 시작 {_T0:.1f}초")
for o in _new: bpy.data.objects.remove(o, do_unlink=True)
_sc.frame_set(0)

_SLEG = (_REST["LeftHip"].z - _REST["LeftAnkle"].z)
_TLEG = LL; _S = _TLEG / _SLEG                                  # 다리 길이 비율로 이동·높이를 줄임
def _frame(x_, up_):                                           # 옆(x)·위(z) 방향으로 돌림 행렬
    x_ = x_.normalized(); y_ = up_.cross(x_).normalized(); z_ = x_.cross(y_).normalized()
    return mathutils.Matrix((x_, y_, z_)).transposed()
def _hipsR(j): return _frame(j["LeftHip"] - j["RightHip"], j["Chest"] - j["Hips"])
def _chestR(j): return _frame(j["LeftShoulder"] - j["RightShoulder"], j["Neck"] - j["Chest"])
_HEADK = float(a[a.index("--모션고개") + 1]) if "--모션고개" in a else 0.3
_LOOK = float(a[a.index("--모션시선") + 1]) if "--모션시선" in a else 0.6   # 머리가 앞으로 숙은 각도의 이만큼을 목에서 되돌림
_HR0 = _hipsR(_REST); _CR0 = _chestR(_REST)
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
        e_ = S_ + (j[f"{nm}Elbow"] - j[f"{nm}Shoulder"]).normalized() * 0.3
        set_world_aim(ub, lambda fa=fa: MW @ PB[fa].head, e_)
        E_ = MW @ PB[fa].head
        set_world_aim(fa, lambda hb_=hb_: MW @ PB[hb_].head, E_ + (j[f"{nm}Wrist"] - j[f"{nm}Elbow"]).normalized() * 0.3)
    # 땅에 닿게: 원본에서 가장 낮은 곳(발목, 또는 측전·물구나무에서 손목)이 땅에서 얼마나 떴는지 × 비율 = 우리 모델의 가장 낮은 곳 → 골반을 위아래로 맞춤
    #   (예전엔 발목만 봐서 거꾸로 설 때 손이 땅에서 떠 있었음, 2026-12-15 측전 시험)
    want = min(min(j["LeftAnkle"].z, j["RightAnkle"].z) - _SANK0, min(j["LeftWrist"].z, j["RightWrist"].z) - _SWR0) * _S
    have = min(min((MW @ PB[f"Foot.{sd}"].head).z - _ANK0[sd] for sd in ("L", "R")),
               min((MW @ PB[f"Hand.{sd}"].head).z - _TWR0 for sd in ("L", "R") if f"Hand.{sd}" in PB))
    if abs(want - have) > 1e-4:
        hp.matrix = mathutils.Matrix.Translation(M3i @ V((0, 0, want - have))) @ hp.matrix; bpy.context.view_layer.update()
    return V((off.x, off.y, 0))
print("모션: walk 를 모션 캡처로 바꿈")
