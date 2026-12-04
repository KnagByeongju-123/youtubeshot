"""바이올린 연주 움직임 (사용자 2026-12-04 '바이올린 연주 시 몸은 자연스럽게 움직이는 거야?' → '네', 4단계)
   바이올린자세.py 로 잡은 자세(.blend)에 시간에 따른 움직임을 더함 — 바이올린_오르빗샷.py 가 exec 해서 씀 (MOVE = setup(sc, opt) → MOVE(초))
   ① 활 긋기: 활(활대·활털·프로그) + 오른손 목표(손목표R·오른손방향·팔꿈치R)를 활 길이 방향으로 밀고 당김 — 음마다 내림활·올림활(활.json, 없으면 4분음표마다)
      팔꿈치가 따라 움직이도록 IK 가 오른팔을 다시 풂. 활 쓰는 길이는 음 길이에 비례(긴 음 = 길게)
   ② 몸 흔들림: 척추(spine01~05)를 천천히 좌우·앞뒤로(긴 음·마디 첫 박에 살짝 숙임) — 바이올린·왼손·활도 가슴뼈를 따라 같이 움직임
   ③ 고개·눈: 고개가 박자보다 느리게 기울고, 긴 음에서 눈을 지그시 감았다 뜸(윗눈꺼풀 뼈 orbicularis03), 가끔 깜빡임
   ④ 숨쉬기: 4초 주기로 쇄골·가슴이 아주 살짝 오르내림
   ⑤ 바이올린 기울임: 턱받침을 축으로 스크롤이 몸 물결을 따라 오르내리고 조금 구름(--바이올린기울임 1.0)
   ⑥ 왼손 운지: 음마다 줄·손가락을 정해 손가락 끝을 그 자리에 누름(실사3D/바이올린_운지.py, --운지 0 이면 끔)
   옵션: --활 <바로크샹송_활.json> --활폭 0.3 --흔들 1.0 --눈감기 1 (모두 0 이면 끔)"""
import bpy, json, math
from mathutils import Vector as V, Matrix, Quaternion


def setup(sc, opt):
    arm = next(o for o in sc.objects if o.type == "ARMATURE"); pb = arm.pose.bones
    G = lambda n: sc.objects.get(n)
    bow = [G(n) for n in ("활대", "활털", "프로그") if G(n)]
    hand_r = [G(n) for n in ("손목표R", "오른손방향", "팔꿈치R") if G(n)]
    carry = [G(n) for n in ("바이올린", "손목표L", "팔꿈치L") if G(n)] + bow + hand_r     # 가슴을 따라가는 것
    bpy.context.view_layer.update()
    st = bow[0]; P = [st.matrix_world @ v.co for v in st.data.vertices]
    c = sum(P, V()) / len(P); bdir = max((p - c for p in P), key=lambda v: v.length).normalized()
    fr = G("프로그").matrix_world.translation if G("프로그") else c
    if (fr - c).dot(bdir) < 0: bdir = -bdir                              # bdir = 프로그(손) 쪽
    base = {o.name: o.matrix_world.copy() for o in carry}
    # ⑤ 바이올린 기울임 (사용자 2026-12-04 '연주 시 몸 움직임에 따라 바이올린도 기울어지듯이'): 턱받침(머리에 가장 가까운 끝)을 축으로
    #    머리 쪽 끝 → 스크롤 쪽이 오르내리고(숙이면 내려감, 긴 음·끝맺음에서 올라감), 긴 축으로 조금 구름 — 활·두 손이 함께 따라감
    vio = G("바이올린"); hd = arm.matrix_world @ pb["head"].head
    VP = [c.matrix_world @ v.co for c in vio.children if c.type == "MESH" for v in c.data.vertices]
    PIV = min(VP, key=lambda p: (p - hd).length); SCR = max(VP, key=lambda p: (p - PIV).length)
    LAX = (SCR - PIV).normalized(); PAX = LAX.cross(V((0, 0, 1))).normalized()     # 긴 축, 스크롤을 들어 올리는 축
    # 바이올린 앞으로 기울이기 (사용자 2026-12-04 '바이올린도 조금 앞으로 기울이면 (왼손이 줄을 잡기) 쉬울 것 같은데'): 턱받침을 축으로 긴 축 둘레로
    #   앞판이 앞(주인공이 보는 쪽)을 조금 더 보게 --앞기울임 15° 돌림 — 활·두 손 목표도 함께
    FT = math.radians(float(opt("--앞기울임", "15")))
    if abs(FT) > 1e-4:
        fwd = (arm.matrix_world.to_3x3() @ V((0, -1, 0))).normalized()
        top = (vio.matrix_world.to_3x3() @ V((0, -1, 0))).normalized()
        sgn = 1 if (Matrix.Rotation(0.1, 3, LAX) @ top).dot(fwd) > top.dot(fwd) else -1
        Rt = Matrix.Translation(PIV) @ Matrix.Rotation(sgn * FT, 4, LAX) @ Matrix.Translation(-PIV)
        for o in carry: o.matrix_world = Rt @ o.matrix_world
        bpy.context.view_layer.update(); base = {o.name: o.matrix_world.copy() for o in carry}
        PAX = LAX.cross(V((0, 0, 1))).normalized()
    TILT = float(opt("--바이올린기울임", "1.0"))
    rest = {b.name: (b.rotation_mode, b.rotation_quaternion.copy(), b.rotation_euler.copy()) for b in pb}
    spines = [b for b in ("spine01", "spine02", "spine03", "spine04", "spine05") if b in pb]
    chest = "spine01" if "spine01" in pb else spines[-1]                 # MPFB: spine01 이 가슴 위쪽
    C0 = (arm.matrix_world @ pb[chest].matrix).copy()
    AMP = float(opt("--활폭", "0.3")); SW = float(opt("--흔들", "1.0")); EYE = float(opt("--눈감기", "1.0"))
    Q = 60 / 76.0; strokes = []
    if opt("--활", ""):
        J = json.load(open(opt("--활", ""), encoding="utf-8")); strokes = [(s["시작"], s["길이"], 1 if s["방향"] == "내림" else -1, s.get("음", "")) for s in J["활"]]
        Q = J["마디초"] / 3
    END = (strokes[-1][0] + strokes[-1][1]) if strokes else 1e9
    def bow_pos(t):                                                      # 곡이 끝나면 1.5초 동안 활을 가운데로 천천히 되돌림(마지막 샷 오른손이 멀리 뻗어 있지 않게, 사용자 2026-12-04)
        if t > END:
            k = min(1.0, (t - END) / 1.5); k = 0.5 - 0.5 * math.cos(math.pi * k)
            return _bow_pos(END) * (1 - k)
        return _bow_pos(t)
    def _bow_pos(t):                                                     # -1(활 끝 쪽) ~ +1(프로그 쪽) 위치
        if strokes:
            s = next((x for x in reversed(strokes) if x[0] <= t), strokes[0]); t0, d, dr = s[:3]
            u = min(1, max(0, (t - t0) / max(d, 1e-3))); span = min(1.0, 0.45 + 0.35 * d / Q)
            e = 0.5 - 0.5 * math.cos(math.pi * u)
            # 내림활: 프로그 쪽(+) → 끝 쪽(-) 으로 손이 멀어짐. 위치는 이어지게 가운데를 기준으로 번갈아
            return dr * span * (0.5 - e) * 2 * 0.5
        u = (t / Q) % 2; return math.cos(math.pi * u) * 0.5              # 4분음표마다 방향 바뀜
    def rot(b, q):
        p_ = pb[b]; m_, q0, e0 = rest[b]
        if m_ == "QUATERNION": p_.rotation_quaternion = q0 @ q
        else: p_.rotation_mode = m_; p_.rotation_euler = (e0.to_quaternion() @ q).to_euler(m_)
    def long_note(t):
        return sum(_ln(t + d) for d in (-0.4, -0.2, 0, 0.2, 0.4)) / 5
    def _ln(t):                                                    # 지금 긴 음(1.5박 이상)의 가운데쯤인지 0~1
        if not strokes: return 0.0
        s = next((x for x in reversed(strokes) if x[0] <= t), None)
        if s is None or s[1] < 1.4 * Q: return 0.0
        u = (t - s[0]) / s[1]; return max(0.0, math.sin(math.pi * min(1, max(0, u))))
    FING = None                                                          # ⑥ 왼손 운지 (실사3D/바이올린_운지.py, --운지 0 이면 끔)
    if strokes and opt("--운지", "1") != "0":
        import os
        _fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "바이올린_운지.py") if "__file__" in globals() else "실사3D/바이올린_운지.py"
        _F = {"__file__": _fp}; exec(open(_fp, encoding="utf-8").read(), _F); FING = _F["setup"](sc, opt, strokes)
        bpy.context.view_layer.update(); base = {o.name: o.matrix_world.copy() for o in carry}   # 운지가 왼손 자리를 옮겼으면 다시 잼
    def apply(t):
        for b in rest:
            m_, q0, e0 = rest[b]
            if m_ == "QUATERNION": pb[b].rotation_quaternion = q0
            else: pb[b].rotation_euler = e0
        # ② 몸 흔들림 — 물결 흐르듯(사용자 2026-12-04 '물결 흐르듯 부드럽게'): 긴 주기 하나의 물결이 허리 → 가슴 → 고개로 조금씩 늦게 전해짐
        ln = long_note(t)
        for i, b in enumerate(spines[::-1]):                             # spine05(허리) 먼저, spine01(가슴) 나중
            lag = 0.35 * i
            side = SW * math.radians(2.4) * math.sin(2 * math.pi * (t - lag) / 4.8)
            fwd = SW * (math.radians(1.8) * math.sin(2 * math.pi * (t - lag) / 6.4 + 0.6) + math.radians(2.2) * ln)
            twist = SW * math.radians(1.4) * math.sin(2 * math.pi * (t - lag) / 4.8 + 1.4)
            rot(b, Quaternion((1, 0, 0), fwd / len(spines)) @ Quaternion((0, 0, 1), side / len(spines)) @ Quaternion((0, 1, 0), twist / len(spines)))
        # ④ 숨쉬기
        br = math.sin(2 * math.pi * t / 4.0)
        for b in ("clavicle.L", "clavicle.R"):
            if b in pb: rot(b, Quaternion((0, 0, 1), math.radians(0.9) * br * (1 if b.endswith("L") else -1)))
        # ③ 고개: 박자보다 느리게, 긴 음에서 조금 더 숙임
        if "head" in pb:
            hl = 0.35 * len(spines)                                      # 고개는 물결의 끝 (가슴보다 더 늦게)
            rot("head", Quaternion((1, 0, 0), SW * (math.radians(1.2) * math.sin(2 * math.pi * (t - hl) / 6.4 + 0.6) + math.radians(1.8) * ln)) @ Quaternion((0, 0, 1), SW * math.radians(1.6) * math.sin(2 * math.pi * (t - hl) / 4.8)))
        # 눈: 긴 음에서 지그시 감기 + 3~5초마다 깜빡임
        blink = 0.0; tb = t % 4.3
        if tb < 0.22: blink = math.sin(math.pi * tb / 0.22)
        close = max(EYE * 0.75 * ln, blink * EYE)
        for b in ("orbicularis03.L", "orbicularis03.R"):
            if b in pb: rot(b, Quaternion((1, 0, 0), math.radians(float(opt("--눈꺼풀각", "28"))) * close))
        bpy.context.view_layer.update()
        # 가슴뼈를 따라 바이올린·왼손·활·오른손 목표를 옮김
        C1 = arm.matrix_world @ pb[chest].matrix; D = C1 @ C0.inverted()
        off = bdir * (AMP * bow_pos(t))                                    # ① 활 긋기
        ln_ = long_note(t); hl = 0.35 * len(spines) + 0.2               # 몸 물결보다 조금 더 늦게
        pitch = TILT * (math.radians(3.5) * math.sin(2 * math.pi * (t - hl) / 6.4 + 0.6 + math.pi) + math.radians(3.0) * ln_)   # 앞으로 숙이면 스크롤이 내려감
        roll = TILT * math.radians(2.5) * math.sin(2 * math.pi * (t - hl) / 4.8 + 0.8)
        p_ = D @ PIV; R3 = (Matrix.Rotation(pitch, 3, D.to_3x3() @ PAX) @ Matrix.Rotation(roll, 3, D.to_3x3() @ LAX)).to_4x4()
        E = Matrix.Translation(p_) @ R3 @ Matrix.Translation(-p_)
        for o in carry:
            M = E @ D @ base[o.name]
            if o in bow or o in hand_r: M = Matrix.Translation((E @ D).to_3x3() @ off) @ M
            o.matrix_world = M
        bpy.context.view_layer.update()
        if FING:
            FING(t); apply.fing = FING.info
    return apply
