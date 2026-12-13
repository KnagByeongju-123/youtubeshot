# -*- coding: utf-8 -*-
"""오른손이 활을 쥐는 손 모양 (사용자 2026-12-04 '오른손 활 쥔 손 체크').
   예전: 손가락을 똑같이 말아 주먹을 쥐어서 활대가 손 밖(손가락 끝에서 4~5cm)에 떠 있었음.
   지금: 손가락마다 활대 위 제자리에 얹음 — 검지·가운데·약지는 활대를 넘어 끝이 앞으로 살짝 내려오고,
         새끼는 끝이 활대 위에 서고, 엄지는 아래에서 가운뎃손가락 맞은편을 받침. 마디는 굽히는 쪽으로만(경첩).
   손과 활은 늘 함께 움직이므로 한 번만 풀면 됨 — 바이올린_움직임.setup 이 처음에 부름. 끄기: --활손 0
   옵션: --활손당김 0.012(손을 활대 쪽으로) · --활손앞 0.008(손가락 끝이 활대 너머로 나가는 길이) · --활손아래 0.018(끝이 내려오는 깊이) · --활손보기 1(수치 출력)"""
import bpy, math
from mathutils import Vector as V, Quaternion, Matrix

def setup(sc, opt):
    if opt("--활손", "1") == "0": return None
    arm = next(o for o in sc.objects if o.type == "ARMATURE"); pb = arm.pose.bones; MW = arm.matrix_world
    st = sc.objects.get("활대"); fg = sc.objects.get("프로그")
    if not st or "finger2-1.R" not in pb: return None
    bpy.context.view_layer.update()
    s0 = st.matrix_world.translation.copy(); sd = (st.matrix_world.to_3x3() @ V((0, 0, 1))).normalized()
    if fg and (fg.matrix_world.translation - s0).dot(sd) < 0: sd = -sd                 # sd = 프로그(끝) 쪽
    RAD = 0.0038
    def rot_world(name, q):
        p_ = pb[name]; R = (MW.inverted().to_3x3() @ q.to_matrix() @ MW.to_3x3()).to_4x4()
        p_.matrix = Matrix.Translation(p_.head) @ R @ Matrix.Translation(-p_.head) @ p_.matrix
    for f in range(1, 6):                                                # 주먹을 풀고 시작
        for j in range(1, 4):
            b = pb.get(f"finger{f}-{j}.R")
            if b: b.rotation_mode = "QUATERNION"; b.rotation_quaternion = Quaternion()
    bpy.context.view_layer.update()
    K = {f: MW @ pb[f"finger{f}-1.R"].head for f in range(2, 6)}; W = MW @ pb["wrist.R"].head
    tg = sc.objects.get("손목표R"); PULL = float(opt("--활손당김", "0.012"))   # 손을 활대 쪽으로 당겨 손가락이 둥글게 굽게 (펴진 손가락 = 활대가 너무 멂)
    if tg and PULL:
        kc_ = (K[2] + K[5]) / 2; o_ = (s0 + sd * (kc_ - s0).dot(sd)) - kc_; o_ = (o_ - sd * o_.dot(sd)).normalized()
        m_ = tg.matrix_world.copy(); m_.translation = m_.translation + o_ * PULL; tg.matrix_world = m_; bpy.context.view_layer.update()
        K = {f: MW @ pb[f"finger{f}-1.R"].head for f in range(2, 6)}; W = MW @ pb["wrist.R"].head
    def axis_pt(p): return s0 + sd * (p - s0).dot(sd)
    kc = (K[2] + K[5]) / 2; ac = axis_pt(kc)
    out = (ac - kc); out = (out - sd * out.dot(sd)).normalized()         # 손등뼈 줄에서 활대 쪽(손가락이 뻗는 쪽)
    hdir = (kc - W).normalized(); pn = sd.cross(out)                     # pn = 손바닥 쪽(아래)
    tipmid = MW @ pb["finger3-3.R"].tail
    # 손바닥 쪽 고르기: 주먹 쥘 때 손가락 끝이 가는 쪽. 편 손에서는 엄지 뿌리가 손바닥 쪽에 있음
    th = MW @ pb["finger1-2.R"].head if "finger1-2.R" in pb else W
    if (th - kc).dot(pn) < 0: pn = -pn
    LIM = math.radians(float(opt("--활손한계", "85")))
    FWD = float(opt("--활손앞", "0.008")); DOWN = float(opt("--활손아래", "0.018"))   # 2026-12-13 사용자 "오른손 활대 잡는 위치 수정" → 가운데·약지 끝이 프로그 옆까지 감싸게(예전 0.006·0.010 은 손가락이 활대 위에만 얹혀 프로그가 손 밖으로 다 드러났음)
    def reach(f, tgt, lim0=0.0):
        chain = [c for c in (f"finger{f}-{j}.R" for j in (3, 2, 1)) if c in pb]
        tipn = chain[0]; acc = {b: 0.0 for b in chain}
        for _ in range(10):
            for b in chain:
                bpy.context.view_layer.update()
                tip = MW @ pb[tipn].tail; h = MW @ pb[b].head; Mb = (MW @ pb[b].matrix).to_3x3()
                root = b.endswith("-1.R")
                axes = [(Mb @ V((1, 0, 0))).normalized()] + ([(Mb @ V((0, 0, 1))).normalized()] if root or f == 1 else [])
                for ai, ax in enumerate(axes):
                    v1 = tip - h; v2 = tgt - h; v1 -= ax * v1.dot(ax); v2 -= ax * v2.dot(ax)
                    if v1.length < 1e-5 or v2.length < 1e-5: continue
                    ang = v1.angle(v2)
                    if v1.cross(v2).dot(ax) < 0: ang = -ang
                    if ai == 0 and f != 1:
                        new = max(-0.2 if root else lim0, min(LIM, acc[b] + ang)); ang = new - acc[b]; acc[b] = new
                    elif f == 1: ang = max(-0.35, min(0.35, ang))
                    else: ang = max(-math.radians(14), min(math.radians(14), ang))
                    rot_world(b, Quaternion(ax, ang)); bpy.context.view_layer.update(); tip = MW @ pb[tipn].tail
        return (MW @ pb[tipn].tail - tgt).length
    # 손가락 굽히는 축의 부호 확인: 양의 굽힘이 손바닥 쪽이어야 함 → 아니면 한계를 뒤집을 수 없으니 알림만
    res = {}
    for f in (2, 3, 4):                                                  # 활대를 넘어 끝이 앞·아래로
        a = axis_pt(K[f]); res[f] = reach(f, a + out * (RAD + FWD) + pn * DOWN, lim0=math.radians(8))
    a5 = axis_pt(K[5]); res[5] = reach(5, a5 - pn * (RAD + 0.004) + out * 0.001, lim0=math.radians(10))   # 새끼: 끝이 활대 위에
    a1 = axis_pt((K[2] + K[3]) / 2 if True else K[3]); res[1] = reach(1, a1 + pn * (RAD + 0.005) - out * 0.002)   # 엄지: 아래에서 받침
    bpy.context.view_layer.update()
    if opt("--활손보기", "0") != "0":
        print("활손: 손가락 끝-목표 mm", {f: round(e * 1000, 1) for f, e in res.items()}, "| 활대-손등뼈줄 %.0fmm" % ((ac - kc).length * 1000), "| 손바닥쪽·손뻗는쪽 각 %.0f도" % math.degrees(hdir.angle(out)))
    return res
