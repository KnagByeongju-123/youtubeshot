"""MPFB 인물 .blend 에 서서 치는 전자오르간(2단 건반·Z자 받침대) 연주 자세 (사용자 2026-12-09 '전자오르간을 피아노 대신 연주해 보려고 해' —
   참고: 사용자가 준 캐릭터 시트(서서 치는 버스킹 오르간, 2단 건반, Z자 받침대, 발 페달·앰프·악기 케이스), 모델 7번·기본 차림·검은 배경(자세잡기용))
   순서(첼로와 같음): ① 몸(서서 살짝 숙임·고개 건반 쪽) → ② 오르간을 몸에 맞춰 놓음(아래 건반 윗면 = 팔꿈치 높이 - --건반아래) → ③ 두 손을 건반 위로(IK) → 손 방향(손바닥 아래·손가락 앞) → 손가락을 건반에(화음)
   좌표: 인물 앞 = -Y, 인물 왼쪽 = +X(낮은 음 쪽), 바닥 z=0
   사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/오르간자세.py -- <인물.blend> <결과폴더> <이름>
         [--건반아래 0.04] [--건반앞 -0.30] [--코드 C,Am,F,G7(코드마다 손 사진, 건반_코드.py 의 연주법)] [--왼손꼴 근음5도|옥타브|근음] [--손확대] [--방향 앞,왼옆,오른옆,비스듬] [--샘플 32] [--저장 결과.blend]"""
import bpy, sys, os, math
from mathutils import Vector as V, Matrix, Quaternion
a = sys.argv[sys.argv.index("--") + 1:]
src, outdir, name = a[0], a[1], a[2]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
import importlib.util as _iu0; _s0 = _iu0.spec_from_file_location("인물열기", os.path.join(os.path.dirname(os.path.abspath(__file__)), "GLB_MPFB이름.py")); _m0 = _iu0.module_from_spec(_s0); _s0.loader.exec_module(_m0); _m0.열기(src); sc = bpy.context.scene   # 인물 열기: .blend 또는 .glb(뼈 이름을 MPFB 로) — 모든 모델(사용자 2026-12-10)
for o in list(bpy.data.objects):
    if o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); pb = arm.pose.bones; B = arm.data.bones
def W(n, tail=False): return arm.matrix_world @ (pb[n].tail if tail else pb[n].head)
def upd(): bpy.context.view_layer.update()
def mat(nm, col, rough, metal=0.0, emit=None):
    m = bpy.data.materials.new(nm); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = 3.0
    return m
def rot(bn, ax, deg):
    b = pb[bn]; b.rotation_mode = "QUATERNION"; b.rotation_quaternion = Quaternion(ax, math.radians(deg)) @ b.rotation_quaternion

# ── 구두가 바닥에 묻히지 않게(사용자 2026-12-09 '구두가 바닥에 들어감'): 신발·몸 메시의 가장 낮은 점을 z=0 에 맞춰 인물을 올림
dg = bpy.context.evaluated_depsgraph_get(); zmin = 9.0
for o in bpy.data.objects:
    if o.type == "MESH" and any(k in o.name.lower() for k in ("shoe", "boot", "flat", "heel", "sandal", ".body")):
        me = o.evaluated_get(dg).to_mesh(); M_ = o.matrix_world
        zmin = min(zmin, min((M_ @ v.co).z for v in me.vertices)); o.evaluated_get(dg).to_mesh_clear()
if zmin < 8:
    for o in bpy.data.objects:
        if o.parent is None and o.type in ("ARMATURE", "EMPTY", "MESH"): o.location.z -= zmin
    upd(); print(f"신발 바닥 {zmin * 100:+.1f}cm → 인물을 {-zmin * 100:+.1f}cm 옮김")

# ── ① 몸: 살짝 앞으로 숙이고 고개를 건반 쪽으로 (시트의 서서 치는 모습)
for bn, k in (("spine04", 0.3), ("spine03", 0.3), ("spine02", 0.4)):
    if bn in pb: rot(bn, (1, 0, 0), float(opt("--숙임", "6")) * k)
for bn, k in (("neck01", 0.5), ("head", 0.5)):
    if bn in pb: rot(bn, (1, 0, 0), float(opt("--고개숙임", "14")) * k)
upd()

# ── ② 오르간: 61건반(C2~C7) 두 단. 아래 건반 윗면 = 팔꿈치 높이 - --건반아래, 앞 끝 = --건반앞(y)
ELB = (W("lowerarm01.L").z + W("lowerarm01.R").z) / 2
ZK = ELB - float(opt("--건반아래", "0.04")); YF = float(opt("--건반앞", "-0.30"))
WK, LK, HK = 0.0235, 0.150, 0.022          # 흰 건반 폭·길이·두께
LBK, WBK, HBK = 0.095, 0.012, 0.012          # 검은 건반 길이·폭·높이(흰 건반 위)
LOW, HIGH = 36, 96
WHITE = (0, 2, 4, 5, 7, 9, 11)
def is_white(m): return m % 12 in WHITE
def wi(m): return (m // 12) * 7 + WHITE.index(m % 12) if is_white(m) else None
WC = (wi(64) + wi(65)) / 2                 # 가운데(x=0) = E4·F4 사이
def key_x(m):                              # 건반 가운데 x (+X = 낮은 음)
    if is_white(m): return -(wi(m) - WC) * WK
    return (key_x(m - 1) + key_x(m + 1)) / 2
NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
def midi(s):
    acc = {"#": 1, "b": -1}.get(s[1:2], 0); return 12 * (int(s[2 if acc else 1:]) + 1) + NAMES[s[0]] + acc
ORG = bpy.data.objects.new("오르간", None); sc.collection.objects.link(ORG)
MW_ = mat("흰건반", (0.88, 0.87, 0.83), 0.25); MB_ = mat("검은건반", (0.012, 0.012, 0.014), 0.3)
MBODY = mat("오르간몸", (0.018, 0.018, 0.02), 0.45); MWOOD = mat("옆판나무", (0.33, 0.14, 0.05), 0.4)
MSTAND = mat("받침대", (0.02, 0.02, 0.022), 0.35, 0.8); MSCR = mat("화면", (0.02, 0.05, 0.05), 0.2, 0, (0.1, 0.7, 0.65))
MBTN = mat("버튼", (0.5, 0.05, 0.04), 0.4)
def box(nm, c, s, m, bevel=0.002, parent=ORG):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.name = nm; o.scale = s; o.data.materials.append(m)
    if bevel: bv = o.modifiers.new("b", "BEVEL"); bv.width = bevel; bv.segments = 2
    o.parent = parent; return o
XL, XR = key_x(LOW) + WK / 2, key_x(HIGH) - WK / 2      # 건반 왼끝(+X)·오른끝(-X)
WIDE = XL - XR; XC = (XL + XR) / 2
def manual(tag, z0, y0):
    """건반 한 단: 윗면 높이 z0, 앞 끝 y0 (건반은 -Y 쪽으로 뻗음)"""
    for m in range(LOW, HIGH + 1):
        if is_white(m): box(f"{tag}흰{m}", V((key_x(m), y0 - LK / 2, z0 - HK / 2)), (WK - 0.0012, LK, HK), MW_, 0.0012)
        else: box(f"{tag}검{m}", V((key_x(m), y0 - LK + LBK / 2, z0 + HBK / 2)), (WBK, LBK, HBK + 0.004), MB_, 0.0015)
    D = 0.30 if tag == "아래" else 0.20
    box(f"{tag}몸", V((XC, y0 - LK - D / 2 + 0.03, z0 - 0.045)), (WIDE + 0.10, D, 0.08), MBODY, 0.006)           # 건반 뒤 몸통
    box(f"{tag}바닥", V((XC, y0 - LK / 2 + 0.01, z0 - HK - 0.012)), (WIDE + 0.10, LK + 0.02, 0.024), MBODY, 0.004)  # 건반 밑판
    for sx in (1, -1):                                                                                                  # 나무 옆판(시트)
        box(f"{tag}옆판", V((XC + sx * (WIDE / 2 + 0.035), y0 - (LK + D) / 2 + 0.03, z0 - 0.035)), (0.022, LK + D + 0.01, 0.075), MWOOD, 0.005)
    return y0 - LK - D + 0.03
yb = manual("아래", ZK, YF)
Z2, Y2 = ZK + float(opt("--윗단높이", "0.105")), YF - float(opt("--윗단뒤", "0.155"))
yb2 = manual("위", Z2, Y2)
box("화면", V((XC - 0.12, Y2 - LK - 0.06, Z2 + 0.004)), (0.13, 0.05, 0.004), MSCR, 0.001)
for i in range(6): box(f"버튼{i}", V((XC + 0.10 + i * 0.03, Y2 - LK - 0.06, Z2 + 0.004)), (0.018, 0.018, 0.006), MBTN, 0.002)
# Z자 받침대: 아래 건반 밑을 받치는 가로대 두 개 + 바닥까지 Z 모양 기둥(옆에서 보면 Z)
for sx in (1, -1):
    xs = XC + sx * (WIDE / 2 - 0.10)
    def rod(nm, p0, p1, r=0.018):
        d = p1 - p0; o = box(nm, (p0 + p1) / 2, (r, r, d.length), MSTAND, 0.004)
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = V((0, 0, 1)).rotation_difference(d.normalized()); return o
    top_f, top_b = V((xs, YF - 0.02, ZK - 0.06)), V((xs, yb + 0.05, ZK - 0.06))
    mid_f, mid_b = V((xs, YF + 0.02, (ZK - 0.06) * 0.5)), V((xs, yb - 0.02, (ZK - 0.06) * 0.5))
    rod("받침위", top_f, top_b); rod("받침Z1", top_b, mid_f); rod("받침Z2", mid_f, V((xs, yb - 0.05, 0.02)))
    rod("받침발", V((xs, YF + 0.08, 0.015)), V((xs, yb - 0.10, 0.015)), 0.025)
print(f"아래 건반 윗면 {ZK:.3f} (팔꿈치 {ELB:.3f}), 앞 끝 y {YF:.3f}, 폭 {WIDE:.2f}m, 위 건반 {Z2:.3f}")

# ── ③ 팔 IK: 손목을 건반 위로, 팔꿈치는 옆·뒤
def ik(chain_end, chain, tgt, pole, mid, tag):
    e = bpy.data.objects.new("목표" + tag, None); e.location = tgt; sc.collection.objects.link(e)
    p = bpy.data.objects.new("폴" + tag, None); p.location = pole; sc.collection.objects.link(p)
    for bn_ in ("lowerarm02", "upperarm02"):
        for sd_ in "LR":
            if f"{bn_}.{sd_}" in pb: b_ = pb[f"{bn_}.{sd_}"]; b_.lock_ik_x = b_.lock_ik_z = True
    c = pb[chain_end].constraints.new("IK"); c.target = e; c.chain_count = chain; c.iterations = 300; c.pole_target = p
    best = None
    for ang in range(-180, 180, 15):
        c.pole_angle = math.radians(ang); upd(); d = (W(mid) - pole).length
        if best is None or d < best[0]: best = (d, ang)
    c.pole_angle = math.radians(best[1]); upd()
    print(f"  IK {tag}: 끝 오차 {(W(chain_end, True) - tgt).length * 100:.1f}cm, 팔꿈치 {tuple(round(v, 2) for v in W(mid))}")
YT = YF - float(opt("--누름자리", "0.045"))          # 흰 건반을 누르는 곳(앞 끝에서 안쪽)
HUP = float(opt("--손목높이", "0.075")); HBACK = float(opt("--손목뒤", "0.125"))
# ── 팔 IK → 굳힘 → 손 방향 → 손가락. 손가락 끝이 건반에서 벗어난 만큼 손목 목표를 옮겨 다시(4번) — 첼로 왼손 맞춤과 같은 방식
Aw = arm.matrix_world.to_3x3()
def hand_frame(sd):
    w = W("wrist." + sd); k3 = W(f"finger3-1.{sd}"); fdir = (k3 - w).normalized()
    tipv = W(f"finger3-3.{sd}", True) - k3; palm = (tipv - fdir * tipv.dot(fdir)).normalized()   # 손가락이 굽는 쪽 = 손바닥 쪽(첼로와 같음)
    return fdir, palm
def frame_m(f, p):
    p = (p - f * p.dot(f)).normalized(); return Matrix((f, p, f.cross(p))).transposed()
def turn(bn, dq_world):
    b_ = pb[bn]; M = b_.matrix.copy(); t = M.translation.copy()
    dq = (Aw.inverted() @ dq_world.to_matrix() @ Aw); M2 = (dq @ M.to_3x3()).to_4x4(); M2.translation = t; b_.matrix = M2; upd()
def orient(sd, DF, DP, nm):
    for it in range(3):
        f0, p0 = hand_frame(sd); dq = (frame_m(DF, DP) @ frame_m(f0, p0).inverted()).to_quaternion()
        fa = (W(f"lowerarm02.{sd}", True) - W(f"lowerarm01.{sd}")).normalized()
        sw = V((dq.x, dq.y, dq.z)); pr = fa * sw.dot(fa); tw = Quaternion((dq.w, pr.x, pr.y, pr.z)).normalized()
        tang = tw.angle * (1 if V((tw.x, tw.y, tw.z)).dot(fa) >= 0 else -1); tang = (tang + math.pi) % (2 * math.pi) - math.pi
        if it == 0:
            for bn_ in (f"lowerarm01.{sd}", f"lowerarm02.{sd}"): turn(bn_, Quaternion(fa, tang * 0.4))
        f0, p0 = hand_frame(sd); dq = (frame_m(DF, DP) @ frame_m(f0, p0).inverted()).to_quaternion(); turn(f"wrist.{sd}", dq)
    f0, p0 = hand_frame(sd)
    print(f"{nm}: 손가락 방향 오차 {math.degrees(f0.angle(DF)):.0f}°, 손바닥 오차 {math.degrees(p0.angle(DP)):.0f}°, 손목 꺾임 {math.degrees(f0.angle((W(f'lowerarm02.{sd}', True) - W(f'lowerarm01.{sd}')).normalized())):.0f}°")
def rot_world(name, q):
    p_ = pb[name]; R = (Aw.inverted() @ q.to_matrix() @ Aw).to_4x4()
    p_.matrix = Matrix.Translation(p_.head) @ R @ Matrix.Translation(-p_.head) @ p_.matrix
MWm = arm.matrix_world
def press(sd, f, tgt, thumb=False):
    """손가락 f(1 = 엄지 … 5 = 새끼) 끝을 tgt 로: 세 마디를 함께 굽힘(뿌리 b · 가운데 a · 끝 0.5a, 바이올린 운지와 같은 방식) + 뿌리 옆 돌림 ±15°"""
    ch = [f"finger{f}-{j}.{sd}" for j in (1, 2, 3)]
    for n in ch: pb[n].rotation_mode = "QUATERNION"; pb[n].rotation_quaternion = (1, 0, 0, 0)
    upd(); rad = math.radians
    if thumb:                                                     # 엄지: 굽힘(x)·옆(z) 두 축으로 차례로(CCD), 한 번에 조금씩
        for _ in range(int(opt("--엄지반복", "30"))):
            for n in reversed(ch):
                for axv in (V((1, 0, 0)), V((0, 0, 1))):
                    upd(); tip = MWm @ pb[ch[2]].tail; h = MWm @ pb[n].head; ax = ((MWm @ pb[n].matrix).to_3x3() @ axv).normalized()
                    v1 = tip - h; v2 = tgt - h; v1 -= ax * v1.dot(ax); v2 -= ax * v2.dot(ax)
                    if v1.length < 1e-5 or v2.length < 1e-5: continue
                    ang = v1.angle(v2) * (1 if v1.cross(v2).dot(ax) > 0 else -1); rot_world(n, Quaternion(ax, max(-rad(10), min(rad(10), ang))))
        upd(); tip_ = MWm @ pb[ch[2]].tail
        if "--손가락보기" in a: print(f"    {sd}1(엄지): 끝-목표 x {(tip_.x - tgt.x) * 1000:+.0f} y {(tip_.y - tgt.y) * 1000:+.0f} z {(tip_.z - tgt.z) * 1000:+.0f}mm, 뿌리→목표 {(tgt - MWm @ pb[ch[0]].head).length * 1000:.0f}mm")
        return (tip_ - tgt).length
    z1 = ((MWm @ pb[ch[0]].matrix).to_3x3() @ V((0, 0, 1))).normalized(); x1 = ((MWm @ pb[ch[0]].matrix).to_3x3() @ V((1, 0, 0))).normalized()
    h1 = MWm @ pb[ch[0]].head; v = tgt - h1; v -= z1 * v.dot(z1); xp = x1 - z1 * x1.dot(z1)
    if v.length > 1e-5:
        ang = xp.angle(v) - math.pi / 2; ang = ang if xp.cross(v).dot(z1) > 0 else -ang   # 부호 고침(2026-12-09: 반대로 돌아 손가락이 모였음)
        YAW = rad(float(opt("--손가락벌림한계", "28")))   # 손가락 뿌리 옆 벌림 (사용자 2026-12-09 '손가락 벌려서' — 15° 면 화음에서 손가락이 모였음)
        rot_world(ch[0], Quaternion(z1, max(-YAW, min(YAW, ang)))); upd()
    hs = [MWm @ pb[n].head for n in ch] + [MWm @ pb[ch[2]].tail]; ds = [hs[i + 1] - hs[i] for i in range(3)]
    xs = [((MWm @ pb[n].matrix).to_3x3() @ V((1, 0, 0))).normalized() for n in ch]
    def fk(b, a_):
        R = Matrix.Identity(3); p_ = hs[0].copy()
        for i, th in enumerate((b, a_, a_ * 0.5)): R = Quaternion(R @ xs[i], th).to_matrix() @ R; p_ = p_ + R @ ds[i]
        return p_
    cost = lambda b, a_: (fk(b, a_) - tgt).length + 0.003 * abs(a_ - rad(float(opt("--자연굽힘", "35"))))
    _, b0, a0 = min((cost(rad(b), rad(a_)), b, a_) for b in range(-20, 71, 5) for a_ in range(0, 96, 5))
    _, b0, a0 = min((cost(rad(b), rad(a_)), b, a_) for b in range(b0 - 5, b0 + 6) for a_ in range(max(0, a0 - 5), a0 + 6))
    for n, th in zip(ch, (rad(b0), rad(a0), rad(a0) * 0.5)):
        upd(); rot_world(n, Quaternion(((MWm @ pb[n].matrix).to_3x3() @ V((1, 0, 0))).normalized(), th))
    upd(); tip_ = MWm @ pb[ch[2]].tail
    if "--손가락보기" in a: print(f"    {sd}{f}: 뿌리 {b0}° 가운데 {a0}° 옆돌림 {math.degrees(ang) if v.length > 1e-5 else 0:.0f}° 끝-목표 x {(tip_.x - tgt.x) * 1000:+.0f} y {(tip_.y - tgt.y) * 1000:+.0f} z {(tip_.z - tgt.z) * 1000:+.0f}mm, 뿌리→목표 {(tgt - h1).length * 1000:.0f}mm 길이 {sum(d_.length for d_ in ds) * 1000:.0f}mm")
    return (tip_ - tgt).length
def key_top(m, up=0.0):
    if is_white(m): return V((key_x(m), YT, ZK + up))
    return V((key_x(m), YF - LK + LBK * 0.55, ZK + HBK + 0.004 + up))
def fingers_for(sd, ch):
    order = sorted(ch, reverse=(sd == "R"))                       # 왼손: 낮은 음 = 새끼(5) … 높은 음 = 엄지(1), 오른손: 높은 음 = 새끼
    return dict(zip((5, 3, 1), order))
def finger_targets(sd, used):
    T = {}
    for f in (1, 2, 3, 4, 5):
        if f in used: T[f] = key_top(used[f], 0.002) + (V((0, float(opt("--엄지앞", "0.035")), 0)) if f == 1 and is_white(used[f]) else V())   # 엄지는 짧아 건반 앞쪽을 누름
        else:                                                     # 안 누르는 손가락: 이웃 누르는 손가락 사이 흰 건반 위 1.2cm
            nb = [used[k] for k in used if abs(k - f) == 1] or list(used.values())
            m_ = round(sum(nb) / len(nb)); m_ = m_ if is_white(m_) else m_ - 1; T[f] = key_top(m_, 0.012)
    return T
def place_fingers(sd, used):
    errs = {}; vec = V(); T = finger_targets(sd, used)
    for f in (2, 3, 4, 5, 1):
        tgt = T[f]
        errs[f] = press(sd, f, tgt, thumb=(f == 1))
        if f in used: vec += tgt - (MWm @ pb[f"finger{f}-3.{sd}"].tail)
    return errs, vec / len(used)
REST = {}
def pose_hand(sd, used, quiet=False):
    """한 손을 used({손가락: 음}) 대로: 손목 IK → 굳힘 → 손 방향 → 손가락, 손가락 끝이 어긋난 만큼 손목을 옮겨 다시"""
    s = 1 if sd == "L" else -1; nm = "왼손" if sd == "L" else "오른손"
    CH = [f"{b}.{sd}" for b in ("upperarm01", "upperarm02", "lowerarm01", "lowerarm02", "wrist")]
    HB = CH + [f"finger{f}-{j}.{sd}" for f in range(1, 6) for j in (1, 2, 3)]
    for b_ in HB: pb[b_].rotation_mode = "QUATERNION"
    if sd not in REST: REST[sd] = {b_: pb[b_].matrix_basis.copy() for b_ in HB}
    rest = REST[sd]; ch = list(used.values())
    xc = sum(key_x(m) for m in ch) / len(ch) + s * float(opt("--손목바깥", "0.012"))
    tgt = V((xc, YT + HBACK, ZK + HUP))
    import io as _io, contextlib as _cl
    NIT = int(opt("--손맞춤반복", "4")); NTH = int(opt("--엄지맞춤", "5")) if 1 in used else 0   # 엄지가 모자라면 손을 엄지 쪽으로 옮겨 다시(2026-12-09 '엄지 오차도 고쳐줘')
    shift = V()
    for it in range(NIT + NTH):
        for b_ in HB: pb[b_].matrix_basis = rest[b_]
        upd()
        with _cl.redirect_stdout(_io.StringIO()):
            ik(f"lowerarm02.{sd}", 4, tgt, W(f"upperarm01.{sd}") + V((s * 0.35, 0.25, -0.30)), f"lowerarm01.{sd}", "팔" + sd)
        mats = {b_: pb[b_].matrix.copy() for b_ in CH}
        for c_ in list(pb[f"lowerarm02.{sd}"].constraints): pb[f"lowerarm02.{sd}"].constraints.remove(c_)
        for b_ in CH: pb[b_].matrix = mats[b_]; upd()
        DF = V((-s * float(opt("--손안쪽", "0")), -1.0, -float(opt("--손아래", "0")))).normalized()
        FA = (W(f"lowerarm02.{sd}", True) - W(f"lowerarm01.{sd}")).normalized(); KW = float(opt("--손목펴기", "0.4"))   # 손목이 너무 꺾이지 않게 아래팔 쪽으로
        FA.z = DF.z; DF = (DF * (1 - KW) + FA.normalized() * KW).normalized()
        with _cl.redirect_stdout(_io.StringIO()) if (quiet or it < NIT - 1) else _cl.nullcontext():
            orient(sd, DF, V((0, 0, -1)), nm)
        # 손 자리 = 손등 마디(검지~새끼 뿌리) 가운데가 누르는 자리 가운데보다 --마디높이 위·--마디뒤 연주자 쪽 (손가락이 둥글게 내려와 누름, 손가락만큼 벌어짐)
        kc = sum((W(f"finger{k}-1.{sd}") for k in (2, 3, 4, 5)), V()) / 4
        T_ = finger_targets(sd, used); pc_ = sum((T_[k] for k in (2, 3, 4, 5)), V()) / 4; pc_.z = ZK   # 검지~새끼가 닿을 자리 가운데
        WANT = pc_ + V((0, float(opt("--마디뒤", "0.03")), float(opt("--마디높이", "0.045"))))
        if it < NIT - 1: tgt = tgt + (WANT - kc) * 0.9; continue
        if it == NIT - 1: print(f"  {nm} 손등 마디 자리 남은 거리 {(WANT - kc).length * 1000:.0f}mm")
        errs, vec = place_fingers(sd, used)
        if it == NIT + NTH - 1 or errs.get(1, 0) < 0.004: break
        shift = shift + vec; tgt = tgt + vec                     # 누르는 손가락들이 모자란 거리의 가운데만큼 손을 옮김(엄지만 따라가면 새끼가 멀어짐)
        print(f"  {nm} 엄지 {errs[1] * 1000:.0f}mm 모자람 → 손을 {vec.length * 1000:.0f}mm 옮겨 다시 (모두 {shift.length * 1000:.0f}mm)")
    print(f"  {nm} 손가락 오차:", " · ".join(f"{f}번 {e * 1000:.0f}mm" for f, e in errs.items()), "— 누름", {f: K.name(m) for f, m in used.items()})
    return errs
KD = {}
def press_keys(notes):
    """누르는 건반을 8mm 내림(흰 건반은 앞쪽이 내려가게 살짝 기울임), 나머지는 제자리"""
    for m in range(LOW, HIGH + 1):
        o = bpy.data.objects.get(("아래흰" if is_white(m) else "아래검") + str(m))
        if o is None: continue
        if o.name not in KD: KD[o.name] = (o.location.copy(), o.rotation_euler.copy())
        o.location, o.rotation_euler = KD[o.name][0].copy(), KD[o.name][1].copy()
        if m in notes: o.location.z -= 0.008; o.rotation_euler.x += math.radians(-2.5)
import importlib.util as _iu
_sp = _iu.spec_from_file_location("건반_코드", os.path.join(os.path.dirname(os.path.abspath(__file__)), "건반_코드.py")); K = _iu.module_from_spec(_sp); _sp.loader.exec_module(K)
CHORDS = opt("--코드", "C").split(",")
PLAN = K.plan(CHORDS, pattern=opt("--왼손꼴", "근음5도"))
def pose_chord(p, quiet=False):
    print(f"코드 {p['코드']} (자리바꿈 {p['자리바꿈']}): 오른손 " + " ".join(f"{K.name(n)}({f})" for n, f in p["오른손"]) + " · 왼손 " + " ".join(f"{K.name(n)}({f})" for n, f in p["왼손"]))
    pose_hand("L", {f: n for n, f in p["왼손"]}, quiet); pose_hand("R", {f: n for n, f in p["오른손"]}, quiet)
    press_keys({n for n, _ in p["왼손"] + p["오른손"]}); upd()
pose_chord(PLAN[0])

# ── 확인 샷: 검은 배경(자세잡기용), 바닥은 짙은 회색
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0, 0, 0, 1); bg.inputs[1].default_value = 0.0
bpy.ops.mesh.primitive_plane_add(size=20); fl = bpy.context.object; fl.name = "바닥"; fl.data.materials.append(mat("바닥", (0.05, 0.05, 0.055), 0.7))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
c0 = V((0, -0.2, 0.9))
for nm, loc, en in (("key", (-2, -3, 3), 500), ("fill", (3, -2, 2), 250), ("back", (0, 4, 3), 400), ("top", (0, -0.5, 4), 200)):
    L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "AREA")); L.data.energy = en; L.data.size = 3; L.location = loc
    L.rotation_euler = (c0 - L.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(L)
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "32")); sc.cycles.use_denoising = True
os.makedirs(outdir, exist_ok=True)
import numpy as np
def sheet(shots, size, outname):
    files = []
    for tag, loc, look, lens in shots:
        cam.location = loc; cam.data.lens = lens; cam.rotation_euler = (look - V(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.render.resolution_x, sc.render.resolution_y = size
        f = os.path.abspath(f"{outdir}/{name}_{tag}.png"); sc.render.filepath = f; bpy.ops.render.render(write_still=True); files.append(f)
    Wd, Hd = size; out = np.ones((Hd, Wd * len(files), 4), np.float32)
    for k, f in enumerate(files):
        im = bpy.data.images.load(f); out[:, k * Wd:(k + 1) * Wd] = np.array(im.pixels[:], np.float32).reshape(Hd, Wd, 4)
    oi = bpy.data.images.new("모음", Wd * len(files), Hd); oi.pixels = out.ravel(); oi.filepath_raw = os.path.abspath(f"{outdir}/{name}_{outname}.png"); oi.file_format = "PNG"; oi.save()
VIEWS = {"앞": ((0, -4.2, 1.0), 40), "왼옆": ((4.2, -0.3, 1.0), 40), "오른옆": ((-4.2, -0.3, 1.0), 40), "비스듬": ((-2.6, -3.3, 1.4), 40), "뒤": ((0, 4.2, 1.1), 40)}
look = V((0, -0.25, 0.88))
if "--손만" not in a:
    sheet([(t, VIEWS[t][0], look, VIEWS[t][1]) for t in opt("--방향", "앞,왼옆,오른옆,비스듬").split(",")], (520, 760), "방향")
if "--손확대" in a:
    hc = (W("wrist.L") + W("wrist.R")) / 2 + V((0, -0.08, -0.02))
    sheet([("손앞", hc + V((0, -0.75, 0.35)), hc, 50), ("손위", hc + V((0, 0.25, 0.80)), hc, 45),
           ("왼손옆", W("wrist.L") + V((0.40, -0.25, 0.12)), W("wrist.L") + V((0, -0.08, -0.03)), 60),
           ("오른손옆", W("wrist.R") + V((-0.40, -0.25, 0.12)), W("wrist.R") + V((0, -0.08, -0.03)), 60)], (640, 480), "손")
if len(PLAN) > 1 or "--코드사진" in a:                              # 코드마다 손 두 장(앞 위·연주자 오른쪽 위) → 줄줄이 한 장
    rows = []
    for k, p in enumerate(PLAN):
        pose_chord(p, quiet=True)
        hl = W("wrist.L") + V((0, -0.10, -0.04)); hr = W("wrist.R") + V((0, -0.10, -0.04))   # 손 가운데(손등 앞)
        sheet([(f"코드{k}왼손", hl + V((0.10, -0.20, 0.42)), hl, 38), (f"코드{k}오른손", hr + V((-0.10, -0.20, 0.42)), hr, 38)], (640, 400), f"코드{k}")
        rows.append(os.path.abspath(f"{outdir}/{name}_코드{k}.png"))
    out = np.concatenate([np.array(bpy.data.images.load(f).pixels[:], np.float32).reshape(400, 1280, 4) for f in rows][::-1], axis=0)
    oi = bpy.data.images.new("코드모음", 1280, 400 * len(rows)); oi.pixels = out.ravel(); oi.filepath_raw = os.path.abspath(f"{outdir}/{name}_코드모음.png"); oi.file_format = "PNG"; oi.save()
    pose_chord(PLAN[0], quiet=True)
if opt("--저장"): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--저장")))
print("끝")
