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
    def orient_hand():
        """손등 마디 줄(검지→새끼 뿌리)을 줄 방향(브리지 쪽)으로, 손가락이 E 줄 쪽 지판 옆에서 지판 위로 넘어오게 손목을 돌림"""
        bpy.context.view_layer.update(); along, eside, front = frame_dirs()
        k_c = (MW @ pb["finger5-1.L"].head - MW @ pb["finger2-1.L"].head).normalized()
        h_c = ((MW @ pb["finger3-1.L"].tail) - (MW @ pb["finger3-1.L"].head)).normalized(); h_c = (h_c - k_c * h_c.dot(k_c)).normalized()
        hW = -eside * float(opt("--손가락넘김", "0.75")) + front; hW = (hW - along * hW.dot(along)).normalized()
        Mc = Matrix((k_c, h_c, k_c.cross(h_c))).transposed(); Mw = Matrix((along, hW, along.cross(hW))).transposed()
        rot_world("wrist.L", (Mw @ Mc.inverted()).to_quaternion()); bpy.context.view_layer.update()
    tgtL = sc.objects.get("손목표L"); poleL = sc.objects.get("팔꿈치L")
    def fit_hand():
        for _ in range(4):
            bpy.context.view_layer.update(); M = PW(); along, eside, front = frame_dirs(); back = -front
            want = M @ STR["E"][1] + along * float(opt("--검지뿌리", "0.015")) + eside * float(opt("--옆", "0.022")) + back * float(opt("--아래", "0.016"))   # 지판에서 조금 떨어져야 손가락이 둥글게 굽어 내려옴
            orient_hand(); kn = MW @ pb["finger2-1.L"].head
            tgtL.matrix_world = Matrix.Translation(want - kn) @ tgtL.matrix_world
        bpy.context.view_layer.update(); orient_hand()
        return ((MW @ pb["finger2-1.L"].head) - want).length
    def wrist_bend():                                                    # 아래팔 방향과 손(손목→가운뎃손가락 뿌리) 방향의 꺾인 각
        fa = (MW @ pb["lowerarm02.L"].tail - MW @ pb["lowerarm01.L"].head).normalized()
        hd = (MW @ pb["finger3-1.L"].head - MW @ pb["wrist.L"].head).normalized()
        return math.degrees(fa.angle(hd))
    if tgtL is not None and opt("--왼손맞춤", "1") != "0":
        # 왼손 자리 맞추기: 1포지션에선 검지 뿌리(손가락이 손바닥에 붙는 마디)가 너트에서 브리지 쪽 --검지뿌리 1.5cm, E 줄 쪽 지판 옆, 지판보다 조금 아래
        #   (처음 자세는 손이 줄감개 상자 위에 가 있어 손가락이 음 자리에 닿지 않았음) → 손목 목표(손목표L)를 그만큼 옮김
        fit_hand(); b0 = wrist_bend()
        # 손목 틀기 (사용자 2026-12-04 '손목을 틀어야 될 듯'): 손을 줄 쪽으로 돌리니 손목이 아래팔에서 크게 꺾임 →
        #   팔꿈치(IK 방향 잡이)를 바이올린 밑·몸 쪽으로 옮겨 아래팔이 목(넥)을 따라 올라가게 하고, 손목 꺾임이 가장 작은 자리를 고름(팔꿈치가 몸통을 뚫지 않게)
        if poleL is not None and opt("--팔꿈치찾기", "1") != "0":
            P0 = poleL.matrix_world.copy(); T0 = tgtL.matrix_world.copy(); sh = MW @ pb["upperarm01.L"].head
            sp = MW @ pb["spine03"].head if "spine03" in pb else sh
            best = (b0, P0, None)
            for dx in (-0.3, -0.15, 0.0, 0.15, 0.3, 0.45):
                for dy in (-0.5, -0.3, -0.1, 0.1):
                    for dz in (-0.7, -0.45, -0.2, 0.0):
                        poleL.matrix_world = Matrix.Translation(sh + V((dx, dy, dz))); tgtL.matrix_world = T0.copy()
                        fit_hand(); el = MW @ pb["lowerarm01.L"].head
                        if V((el.x - sp.x, el.y - sp.y)).length < 0.17: continue      # 팔꿈치가 몸통 안
                        bd = wrist_bend()
                        if bd < best[0]: best = (bd, poleL.matrix_world.copy(), (dx, dy, dz))
            poleL.matrix_world = best[1]; tgtL.matrix_world = T0.copy(); fit_hand()
            print(f"운지: 손목 꺾임 {b0:.0f}° → {wrist_bend():.0f}° (팔꿈치 자리 어깨+{best[2]})")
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
            along, eside, front = frame_dirs(); M = PW(); nG = M @ STR["G"][1]
            reach(0, nG + along * float(opt("--엄지자리", "0.03")) - eside * 0.006 - front * float(opt("--엄지아래", "0.016")))
        for f in (1, 2, 3, 4):
            err = max(err, reach(f, to_world(lerp(T0[f], T1[f], u))))
        bpy.context.view_layer.update(); info["err"] = err; info["now"] = now
    apply.info = info
    return apply
