"""바이올린 왼손 운지 (사용자 2026-12-04 '왼손 현의 코드를 잡는 학습이 필요한 것 같아')
   곡의 음(활.json 의 '음')마다 어느 줄을 몇 번 손가락으로 누를지 정하고, 그 손가락 끝을 실제 줄 위 그 자리로 가져감.
   · 줄 정하기(1포지션): 빈 줄 G3·D4·A4·E5 중 그 음보다 낮거나 같은 가장 높은 줄 — 빈 줄과의 반음 차 s 로 손가락
       s=0 빈 줄 · 1~2 = 1번(검지) · 3~4 = 2번(중지) · 5~6 = 3번(약지) · 7 = 4번(새끼)
   · 누르는 자리: 줄 길이 × (1 - 2^(-s/12)) 만큼 너트(줄 머리 쪽 받침)에서 브리지 쪽으로 — 실제 바이올린 음 자리 계산과 같음
   · 바이올리니스트처럼: 높은 손가락으로 누를 때 낮은 손가락도 같은 줄에 내려 둠, 안 쓰는 손가락은 줄 위 1.2cm 에 떠서 기다림
   · 다음 음 0.07초 전부터 손가락이 옮겨 감(부드럽게)
   · 손가락 마디는 경첩처럼 굽힘 방향으로만 돌고(손가락 뿌리는 옆으로도 조금), 끝을 목표에 차례로 맞춤(CCD)
   바이올린_움직임.py 가 exec 해서 씀: F = setup(sc, opt, strokes) → F(t) (몸·바이올린을 옮긴 뒤 부름)"""
import bpy, math
from mathutils import Vector as V, Matrix, Quaternion

OPEN = {"G": 55, "D": 62, "A": 69, "E": 76}
def midi(s):                                                             # "Bb4"·"F#4"·"G5" → MIDI 번호
    acc = {"#": 1, "b": -1}.get(s[1:2], 0)
    return 12 * (int(s[2 if acc else 1:]) + 1) + {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[s[0]] + acc
def choose(m):
    """음 → (줄, 반음 차 s, 손가락 0~4)"""
    best = None
    for st in ("E", "A", "D", "G"):
        s = m - OPEN[st]
        if 0 <= s <= 7: best = (st, s); break
    if best is None: best = ("G", 0) if m < 55 else ("E", min(7, m - 76))
    st, s = best
    f = 0 if s == 0 else 1 if s <= 2 else 2 if s <= 4 else 3 if s <= 6 else 4
    return st, s, f
REST_S = {1: 2, 2: 4, 3: 5, 4: 7}                                       # 손가락마다 1포지션 기본 자리(반음)


def setup(sc, opt, strokes):
    arm = next(o for o in sc.objects if o.type == "ARMATURE"); pb = arm.pose.bones; MW = arm.matrix_world
    sm = next((o for o in sc.objects if o.type == "MESH" and o.data.materials and o.data.materials[0].name.startswith("줄")), None)
    if sm is None or "finger2-3.L" not in pb: print("운지: 줄·손가락 뼈를 못 찾아 끔"); return None
    # 줄 4개: 연결된 점 묶음 → 브리지(가장 앞으로 솟은 점)·너트(머리 쪽 굽는 점)
    me = sm.data; adj = {i: [] for i in range(len(me.vertices))}
    for e in me.edges: a_, b_ = e.vertices; adj[a_].append(b_); adj[b_].append(a_)
    seen = set(); comps = []
    for i in adj:
        if i in seen: continue
        st_, c = [i], []; seen.add(i)
        while st_:
            k = st_.pop(); c.append(sm.matrix_local @ me.vertices[k].co)   # 바이올린(부모) 좌표: z = 긴 축, -y = 앞판 쪽
            for j in adj[k]:
                if j not in seen: seen.add(j); st_.append(j)
        comps.append(c)
    lines = []
    for c in comps:
        br = min(c, key=lambda p: p.y)                                   # 브리지 꼭대기: 앞판에서 가장 멀리(-y)
        top = [p for p in c if p.z > br.z + 20]                          # 머리 쪽 점들 중 가장 앞(-y)이 너트
        nut = min(top, key=lambda p: p.y) if top else max(c, key=lambda p: p.z)
        x = sum(p.x for p in c) / len(c)
        lines.append((x, V((x, br.y, br.z)), V((x, nut.y, nut.z))))
    lines.sort(key=lambda l: l[0])
    bpy.context.view_layer.update(); PW = lambda: sm.parent.matrix_world if sm.parent else Matrix(); M = PW()
    if (M @ lines[0][2]).z < (M @ lines[-1][2]).z: lines.reverse()      # 위로 높이 든 쪽이 굵은 G 줄
    STR = {nm: (l[1], l[2]) for nm, l in zip("GDAE", lines)}
    print("운지: 줄 G·D·A·E 너트→브리지 길이", round((M @ STR["A"][0] - M @ STR["A"][1]).length, 3), "m")
    # 왼손 자리 맞추기: 1포지션에선 검지 뿌리(손가락이 손바닥에 붙는 마디)가 너트에서 브리지 쪽 --검지뿌리 1.5cm, E 줄 쪽 지판 옆, 지판보다 조금 아래
    #   (처음 자세는 손이 줄감개 상자 위에 가 있어 손가락이 음 자리에 닿지 않았음) → 손목 목표(손목표L)를 그만큼 옮김, 3번 되풀이
    def rot_world(name, q):
        p_ = pb[name]; R = (MW.inverted().to_3x3() @ q.to_matrix() @ MW.to_3x3()).to_4x4()
        p_.matrix = Matrix.Translation(p_.head) @ R @ Matrix.Translation(-p_.head) @ p_.matrix
    def frame_dirs():
        M = PW(); R3 = M.to_3x3()
        brA, nutA = STR["A"]; brD, nutD = STR["D"]
        along = (M @ ((brA + brD) / 2) - M @ ((nutA + nutD) / 2)).normalized()
        eside = (M @ STR["E"][1] - M @ STR["G"][1]).normalized(); eside = (eside - along * eside.dot(along)).normalized()
        front = (R3 @ V((0, -1, 0))).normalized(); return along, eside, front
    def orient_hand(_again=False):
        """손등 마디 줄(검지→새끼 뿌리)을 줄 방향(브리지 쪽)으로, 손가락이 E 줄 쪽 지판 옆에서 지판 위로 넘어오게 손목을 돌림"""
        bpy.context.view_layer.update(); along, eside, front = frame_dirs()
        k_c = (MW @ pb["finger5-1.L"].head - MW @ pb["finger2-1.L"].head).normalized()
        h_c = ((MW @ pb["finger3-1.L"].tail) - (MW @ pb["finger3-1.L"].head)).normalized(); h_c = (h_c - k_c * h_c.dot(k_c)).normalized()
        hW = -eside * float(opt("--손가락넘김", "0.75")) + front; hW = (hW - along * hW.dot(along)).normalized()
        Mc = Matrix((k_c, h_c, k_c.cross(h_c))).transposed(); Mw = Matrix((along, hW, along.cross(hW))).transposed()
        if HAND == "사진":
            # 실제 연주 사진대로 (사용자 2026-12-04 '실제 사진을 가져와서 해 봐' — 위키미디어 공용 CC BY 4.0 사진 2장을 보고 맞춤):
            #   손등은 앞(관객 쪽 = 아래로 기운 E 줄 쪽), 손바닥은 목을 봄(G 줄 쪽·위), 아래팔은 바이올린 밑에서 가파르게 올라오고 손목은 조금만 굽음,
            #   손가락은 E 줄 쪽에서 지판 위로 넘어와 줄을 누름, 엄지는 G 줄 쪽 목 옆(왼손은 이렇게 해야 검지가 너트 쪽에 옴)
            tip = MW @ pb["finger3-3.L"].tail; kn3 = MW @ pb["finger3-1.L"].head
            cur = tip - kn3; cur -= k_c * cur.dot(k_c); pal_c = cur.normalized()
            fa = (MW @ pb["wrist.L"].head - MW @ pb["lowerarm01.L"].head).normalized()   # 손은 아래팔을 곧게 이음(손목 안 꺾임)
            h_c2 = (MW @ pb["finger3-1.L"].head - MW @ pb["wrist.L"].head).normalized()
            hp = front + eside * 0.3; hp = (hp - along * hp.dot(along)).normalized()   # 목 아래(E 줄 쪽)에서 지판 쪽으로 서는 방향
            B = float(opt("--손목굽힘", "0.5")); fa = (fa * (1 - B) + hp * B).normalized()   # 아래팔 방향과 그 사이(사진처럼 손목이 조금 굽음)
            pW = -eside + front * float(opt("--손바닥위", "0.3")); pW = (pW - fa * pW.dot(fa)).normalized()     # 손바닥은 목 쪽(G 줄 쪽·위)
            pW = Quaternion(fa, math.radians(float(opt("--손바닥굴림", "0")))) @ pW
            pc2 = pal_c - h_c2 * pal_c.dot(h_c2); pc2.normalize()
            Mc = Matrix((h_c2, pc2, h_c2.cross(pc2))).transposed(); Mw = Matrix((fa, pW, fa.cross(pW))).transposed()
        if HAND == "하늘":
            # 손바닥을 하늘로 (사용자 2026-12-04 '손바닥을 하늘 방향으로 두고 반시계 방향으로 -30도 정도 꺾으면'): 손등 마디 줄(검지→새끼)은 그대로 줄 방향,
            #   손바닥 = 위(하늘), 그다음 줄 방향 축으로 --손바닥굴림 -30° 돌림. 바이올린 목이 손바닥 위(엄지·검지 뿌리 사이)에 얹히고 손가락이 위로 굽어 줄을 누름
            tip = MW @ pb["finger3-3.L"].tail; kn3 = MW @ pb["finger3-1.L"].head
            cur = tip - kn3; cur -= k_c * cur.dot(k_c); pal_c = cur.normalized()  # 손가락이 굽는 쪽 = 손바닥 쪽
            up = V((0, 0, 1)); pW = (up - along * up.dot(along)).normalized()
            pW = Quaternion(along, math.radians(float(opt("--손바닥굴림", "-30")))) @ pW
            Mc = Matrix((k_c, pal_c, k_c.cross(pal_c))).transposed(); Mw = Matrix((along, pW, along.cross(pW))).transposed()
        q = (Mw @ Mc.inverted()).to_quaternion()
        if FREE_TW and not _again:                                                      # 비트는 부분은 아래팔(lowerarm02)이 맡음 — 실제로도 아래팔이 돌아 손바닥이 위로 향함(손목이 조여 잘린 듯 보이지 않게)
            fa_ = (MW @ pb["lowerarm02.L"].tail - MW @ pb["lowerarm02.L"].head).normalized()
            v_ = V((q.x, q.y, q.z)); tw = 2 * math.atan2(v_.dot(fa_), q.w); tw = (tw + math.pi) % (2 * math.pi) - math.pi
            p_ = pb["lowerarm02.L"]; p_.rotation_mode = "QUATERNION"
            cur = math.degrees(p_.rotation_quaternion.to_swing_twist("Y")[1]); new = max(-TWMAX, min(TWMAX, cur + math.degrees(tw) * 0.85))
            sw_ = p_.rotation_quaternion.to_swing_twist("Y")[0]; p_.rotation_quaternion = sw_ @ Quaternion((0, 1, 0), math.radians(new))
            bpy.context.view_layer.update(); return orient_hand(_again=True)
        rot_world("wrist.L", q); bpy.context.view_layer.update()
    # 아래팔 비틀기를 IK 가 지우지 않게: IK 를 lowerarm02(손목 쪽 아래팔) 대신 lowerarm01 에 걸고(사슬 3), lowerarm02 는 자유롭게 비틀 수 있게 함
    FREE_TW = False; TWMAX = float(opt("--아래팔비틀기", "120"))
    ik2 = next((c for c in pb["lowerarm02.L"].constraints if c.type == "IK"), None) if "lowerarm02.L" in pb else None
    if ik2 is not None and "lowerarm01.L" in pb and TWMAX > 0:
        c1 = pb["lowerarm01.L"].constraints.new("IK"); c1.target = ik2.target; c1.pole_target = ik2.pole_target; c1.pole_angle = ik2.pole_angle
        c1.chain_count = max(1, ik2.chain_count - 1); c1.iterations = ik2.iterations; ik2.mute = True; FREE_TW = True
    # 팔목이 가늘어 보이는 것 막기 (사용자 2026-12-04 '어떤 각도로 보면 팔목이 가늘게 보임'): 아래팔을 100° 넘게 비틀면 보통 변형(선형 섞기)은
    #   살이 수건 짜듯 조여 가늘어짐 → 뼈대 변형의 '부피 유지'(이중 사원수)를 켬 (--부피유지 0 이면 끔)
    if FREE_TW and opt("--부피유지", "1") != "0":
        for o_ in sc.objects:
            if o_.type != "MESH": continue
            for md in o_.modifiers:
                if md.type == "ARMATURE" and md.object == arm: md.use_deform_preserve_volume = True
    HAND = opt("--손모양", "사진")                                          # 하늘 = 손바닥 위(기본), 줄방향 = 예전(손등 마디 줄을 줄 방향으로)
    tgtL = sc.objects.get("손목표L"); poleL = sc.objects.get("팔꿈치L")
    if HAND == "사진" and poleL is not None:                              # 사진처럼 팔꿈치를 바이올린 밑으로 더 내려 아래팔이 가파르게 올라오게
        poleL.matrix_world = Matrix.Translation(V((0, 0, -float(opt("--팔꿈치내림", "0.3"))))) @ poleL.matrix_world
    def fit_hand():
        for it_ in range(int(opt("--맞춤반복", "25"))):
            bpy.context.view_layer.update(); M = PW(); along, eside, front = frame_dirs(); back = -front
            if HAND == "사진":                                           # 검지 뿌리: E 줄 바깥 옆(관객 쪽), 지판보다 조금 아래
                want = M @ STR["E"][1] + along * float(opt("--검지뿌리", "0.015")) + eside * float(opt("--옆", "0.014")) + back * float(opt("--아래", "0.010"))
            else:
                want = M @ STR["E"][1] + along * float(opt("--검지뿌리", "0.015")) + eside * float(opt("--옆", "-0.022" if HAND == "하늘" else "0.022")) + back * float(opt("--아래", "0.016"))   # 지판에서 조금 떨어져야 손가락이 둥글게 굽어 내려옴
            orient_hand(); kn = MW @ pb["finger2-1.L"].head
            if opt("--운지보기", "0") != "0": print("   맞춤", it_, round((want - kn).length * 1000), "mm")
            tgtL.matrix_world = Matrix.Translation((want - kn) * float(opt("--맞춤비율", "0.35"))) @ tgtL.matrix_world
        bpy.context.view_layer.update(); orient_hand()
        return ((MW @ pb["finger2-1.L"].head) - want).length
    def wrist_twist():                                                   # 손목이 아래팔에 대해 비틀린 각(쉬는 자세 기준) — 크면 손목이 잘린 듯 조여 보임
        bpy.context.view_layer.update()
        R = (MW @ pb["lowerarm02.L"].matrix).to_quaternion().inverted() @ (MW @ pb["wrist.L"].matrix).to_quaternion()
        return abs(math.degrees(R.to_swing_twist("Y")[1]) - TW0)
    def wrist_bend():                                                    # 아래팔 방향과 손(손목→가운뎃손가락 뿌리) 방향의 꺾인 각
        fa = (MW @ pb["lowerarm02.L"].tail - MW @ pb["lowerarm01.L"].head).normalized()
        hd = (MW @ pb["finger3-1.L"].head - MW @ pb["wrist.L"].head).normalized()
        return math.degrees(fa.angle(hd))
    bpy.context.view_layer.update()
    TW0 = math.degrees(((MW @ pb["lowerarm02.L"].matrix).to_quaternion().inverted() @ (MW @ pb["wrist.L"].matrix).to_quaternion()).to_swing_twist("Y")[1])
    ikc = next((c for b_ in ("lowerarm01.L", "lowerarm02.L") for c in pb[b_].constraints if c.type == "IK" and not c.mute), None)
    if tgtL is not None and opt("--왼손맞춤", "1") != "0":
        # 왼손 자리 맞추기: 1포지션에선 검지 뿌리(손가락이 손바닥에 붙는 마디)가 너트에서 브리지 쪽 --검지뿌리 1.5cm, E 줄 쪽 지판 옆, 지판보다 조금 아래
        #   (처음 자세는 손이 줄감개 상자 위에 가 있어 손가락이 음 자리에 닿지 않았음) → 손목 목표(손목표L)를 그만큼 옮김
        fit_hand(); b0, t0_ = wrist_bend(), wrist_twist()
        # 손목 틀기 (사용자 2026-12-04 '손목을 틀어야 될 듯' → '손목이 잘린 듯 보임' → '잘못된 방향으로 돌린 듯'):
        #   재 보니 손이 아래팔에 대해 167° 비틀려 있었음(손목이 조여 잘린 듯 보인 까닭) → 팔꿈치 자리(IK 방향 잡이)와 팔 굴림 각(pole angle)을
        #   여러 가지로 시험해 '손목 비틀림 + 꺾임'이 가장 작은 것을 고름(팔꿈치가 몸통을 뚫지 않게). 아래팔이 손 방향으로 같이 돌아감
        if poleL is not None and ikc is not None and opt("--팔꿈치찾기", "1" if HAND == "줄방향" else "0") != "0":
            P0 = poleL.matrix_world.copy(); T0 = tgtL.matrix_world.copy(); A0 = ikc.pole_angle; sh = MW @ pb["upperarm01.L"].head
            sp = MW @ pb["spine03"].head if "spine03" in pb else sh
            best = (t0_ + b0, P0, A0, None)
            for pa in (-90, 0, 90, 180):
                for dx in (-0.45, -0.15, 0.15, 0.45):
                    for dy in (-0.5, -0.2, 0.1, 0.4):
                        for dz in (-0.7, -0.3, 0.1):
                            poleL.matrix_world = Matrix.Translation(sh + V((dx, dy, dz))); tgtL.matrix_world = T0.copy(); ikc.pole_angle = math.radians(pa)
                            fit_hand(); el = MW @ pb["lowerarm01.L"].head
                            if V((el.x - sp.x, el.y - sp.y)).length < 0.17: continue      # 팔꿈치가 몸통 안
                            sc_ = wrist_twist() + wrist_bend()
                            if sc_ < best[0]: best = (sc_, poleL.matrix_world.copy(), ikc.pole_angle, (dx, dy, dz, pa))
            poleL.matrix_world = best[1]; ikc.pole_angle = best[2]; tgtL.matrix_world = T0.copy(); fit_hand()
            print(f"운지: 손목 비틀림 {t0_:.0f}° → {wrist_twist():.0f}°, 꺾임 {b0:.0f}° → {wrist_bend():.0f}° (팔꿈치 어깨+{best[3]})")
        print("운지: 검지 뿌리 맞춤 남은 거리", round(fit_hand() * 1000, 1), "mm")
    PRESS = float(opt("--누름높이", "0.002")); HOVER = float(opt("--뜸높이", "0.012")); MOVE_T = 0.07
    def spot(st, s, up):                                                 # 줄 st 의 반음 s 자리, 앞판 위 up(m) — 줄 메시 로컬로
        br, nut = STR[st]; p = nut + (br - nut) * (1 - 2 ** (-s / 12))
        return ("L", p, up)
    def to_world(sp):
        _, p, up = sp; M = PW(); fr = (M.to_3x3() @ V((0, -1, 0))).normalized()
        return M @ p + fr * up
    notes = [(s_[0], s_[3]) for s_ in strokes if len(s_) > 3 and s_[3]]
    def targets(i):                                                      # 음 i 일 때 손가락 1~4 의 목표(줄 로컬)
        if i < 0: st, s, f = "A", 0, 0
        else: st, s, f = choose(midi(notes[i][1]))
        T = {}
        for k in (1, 2, 3, 4):
            if f and k == f: T[k] = spot(st, s, PRESS)
            elif f and k < f: T[k] = spot(st, min(REST_S[k], s - (f - k)), PRESS)   # 낮은 손가락도 내려 둠
            else: T[k] = spot(st, max(REST_S[k], s + (k - f) if f else REST_S[k]), HOVER)
        return T, (st, s, f)
    def lerp(a_, b_, u):
        return ("L", a_[1].lerp(b_[1], u), a_[2] + (b_[2] - a_[2]) * u)
    LIM = math.radians(float(opt("--마디한계", "75")))
    def reach(f, tgt):
        chain = [f"finger{f + 1}-{j}.L" for j in (3, 2, 1)]
        if f == 0: chain = [c for c in chain if c in pb]
        tipn = chain[0]; acc = {b: 0.0 for b in chain}
        for _ in range(int(opt("--운지반복", "6"))):
            for b in chain:
                bpy.context.view_layer.update()
                tip = MW @ pb[tipn].tail; h = MW @ pb[b].head; Mb = (MW @ pb[b].matrix).to_3x3()
                axes = [(Mb @ V((1, 0, 0))).normalized()] + ([(Mb @ V((0, 0, 1))).normalized()] if b.endswith("-1.L") else [])
                for ai, ax in enumerate(axes):
                    v1 = tip - h; v2 = tgt - h
                    v1 -= ax * v1.dot(ax); v2 -= ax * v2.dot(ax)
                    if v1.length < 1e-5 or v2.length < 1e-5: continue
                    ang = v1.angle(v2);
                    if v1.cross(v2).dot(ax) < 0: ang = -ang
                    if ai == 0:
                        new = max(-0.25 if b.endswith("-1.L") else 0.0, min(LIM, acc[b] + ang))   # 가운데·끝 마디는 뒤로 젖히지 않음(둥근 손가락); ang = new - acc[b]; acc[b] = new
                    else: ang = max(-math.radians(12), min(math.radians(12), ang))
                    rot_world(b, Quaternion(ax, ang)); bpy.context.view_layer.update(); tip = MW @ pb[tipn].tail
        e_ = (MW @ pb[tipn].tail - tgt).length
        if opt("--운지보기", "0") != "0": print(f"  손가락{f} 뿌리{tuple(round(x,3) for x in MW @ pb[chain[2]].head)} 끝{tuple(round(x,3) for x in MW @ pb[tipn].tail)} 목표{tuple(round(x,3) for x in tgt)} 오차 {e_*1000:.0f}mm 굽힘{[round(math.degrees(acc[b])) for b in chain]}")
        return e_
    info = {"err": 0.0}
    def apply(t):
        if not notes: return
        k = -1
        for i, (t0, _) in enumerate(notes):
            if t0 - MOVE_T <= t: k = i
            else: break
        T1, now = targets(k)
        T0, _ = targets(k - 1) if k >= 0 else (T1, None)
        u = 1.0 if k < 0 else min(1.0, max(0.0, (t - (notes[k][0] - MOVE_T)) / MOVE_T)); u = u * u * (3 - 2 * u)
        err = 0.0; orient_hand()
        if "finger1-3.L" in pb and opt("--엄지", "1") != "0":                 # 엄지: 지판 아래 G 줄 쪽 목 옆에 받침 (위로 삐죽 나오지 않게)
            along, eside, front = frame_dirs(); M = PW()
            if False:
                pass
            else:
                reach(0, M @ STR["G"][1] + along * float(opt("--엄지자리", "0.03")) - eside * 0.006 - front * float(opt("--엄지아래", "0.016")))
        errs = {}
        for f in (1, 2, 3, 4):
            errs[f] = reach(f, to_world(lerp(T0[f], T1[f], u))); err = max(err, errs[f])
        bpy.context.view_layer.update(); info["err"] = err; info["now"] = now; info["errs"] = errs
        info["perr"] = errs.get(now[2], 0.0) if now else 0.0             # 지금 음을 누르는 손가락의 오차
    apply.info = info; apply.STR = STR; apply.PW = PW; apply.frame_dirs = frame_dirs; apply.notes = notes
    return apply
