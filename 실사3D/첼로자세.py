"""MPFB 인물 .blend 에 첼로 연주 자세 (사용자 2026-12-09 '첼로 포즈가 잘 안 잡혀' → 참고 그림 실사3D/첼로시험/참고_첼로자세.png,
   '몸을 이미지와 같이 맞추고 첼로를 얹는 순서로')
   1단계(몸): 의자에 앉힘(엉덩이 = 앉는 판 위), 무릎 벌림·발바닥 바닥, 왼손 = 목 자리(턱 높이, 팔꿈치 옆으로 들림), 오른손 = 활 자리(무릎 위 높이, 앞)
   2단계(첼로): 몸에 맞춰 얹음 — 아직 없음
   팔·다리는 IK(손목·발목 목표점), 굽는 쪽(폴 각)은 후보를 돌려 보고 무릎·팔꿈치가 원하는 쪽에 가장 가까운 각을 고름
   사용: .bpy_venv/bin/python -I 실사3D/첼로자세.py -- <인물.blend> <결과폴더> <이름> [--샘플 32] [--저장 <결과.blend>] [--참고 <참고그림>]
   좌표: 인물 앞 = -Y, 인물 왼쪽 = +X, 바닥 z=0"""
import bpy, sys, os, math
from mathutils import Vector as V, Matrix, Quaternion
a = sys.argv[sys.argv.index("--") + 1:]
src, outdir, name = a[0], a[1], a[2]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
def fv(k, d): return V(tuple(float(x) for x in opt(k, d).split(",")))
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src)); sc = bpy.context.scene
for o in list(bpy.data.objects):
    if o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); pb = arm.pose.bones; B = arm.data.bones
def W(n, tail=False): return arm.matrix_world @ (pb[n].tail if tail else pb[n].head)
def mat(nm, col, rough, metal=0.0):
    m = bpy.data.materials.new(nm); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; return m
def rot(bn, ax, deg):
    b = pb[bn]; b.rotation_mode = "QUATERNION"; b.rotation_quaternion = Quaternion(ax, math.radians(deg)) @ b.rotation_quaternion
def upd(): bpy.context.view_layer.update()

# ── 드레스 아래 엉덩이·허벅지 살 숨김: 앉으면 살이 드레스를 뚫고 나옴(사용자 2026-12-09 뒤 모습)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.endswith(".body") and any(g.name.startswith("Delete.") and "gown" in g.name for g in o.vertex_groups) and "--살숨김끔" not in a:
        HB = {g.index for g in o.vertex_groups if g.name.split(".")[0] in ("pelvis", "upperleg01", "upperleg02", "root")}
        vg = o.vertex_groups.new(name="첼로_드레스가림"); ids = []
        for v in o.data.vertices:
            bg_ = [g for g in v.groups if o.vertex_groups[g.group].name in B]   # 뼈 이름 그룹만(body·Delete 그룹 빼고)
            if bg_:
                gmax = max(bg_, key=lambda g: g.weight)
                if gmax.group in HB and gmax.weight > 0.3: ids.append(v.index)
        vg.add(ids, 1.0, "REPLACE")
        mk = o.modifiers.new("드레스가림", "MASK"); mk.vertex_group = vg.name; mk.invert_vertex_group = True
        while o.modifiers.find(mk.name) > 2: bpy.ops.object.modifier_move_up({"object": o}, modifier=mk.name) if False else o.modifiers.move(o.modifiers.find(mk.name), 2)
        print(f"드레스 아래 살 {len(ids)}점 숨김")

# ── 앉는 높이: 엉덩관절이 앉는 판 위 --엉덩이 m 에 오게 인물 전체를 내림
SEAT = float(opt("--의자높이", "0.46")); HIPUP = float(opt("--엉덩이", "0.09"))
hip0 = (W("upperleg01.L") + W("upperleg01.R")) / 2
DZ = SEAT + HIPUP - hip0.z
for o in bpy.data.objects:
    if o.parent is None and o.type in ("ARMATURE", "EMPTY", "MESH"): o.location.z += DZ
upd(); hip = (W("upperleg01.L") + W("upperleg01.R")) / 2
print(f"인물을 {DZ:+.3f}m 내림, 엉덩관절 높이 {hip.z:.3f}")

# ── 몸통: 살짝 앞으로 숙임(참고 그림 옆모습), 고개는 정면·조금 숙임
LEAN = float(opt("--숙임", "12"))
for bn, k in (("spine05", 0.25), ("spine04", 0.25), ("spine03", 0.25), ("spine02", 0.25)):
    if bn in pb: rot(bn, (1, 0, 0), LEAN * k)
for bn, k in (("neck01", 0.5), ("head", 0.5)):
    if bn in pb: rot(bn, (1, 0, 0), float(opt("--고개숙임", "4")) * k)
upd()

# ── IK: 목표점 + 굽는 쪽 목표(폴). 폴 각은 후보 중 관절이 폴에 가장 가까운 것
def ik(chain_end, chain, tgt, pole, mid, tag):
    e = bpy.data.objects.new("목표" + tag, None); e.location = tgt; sc.collection.objects.link(e)
    p = bpy.data.objects.new("폴" + tag, None); p.location = pole; sc.collection.objects.link(p)
    for bn_ in ("lowerarm02", "upperarm02", "lowerleg02", "upperleg02"):   # 팔·다리 가운데 마디는 비틀기만(굽으면 아래팔에 팔꿈치가 하나 더 생김, 사용자 2026-12-09 '뼈가 이상')
        for sd_ in "LR":
            if f"{bn_}.{sd_}" in pb: b_ = pb[f"{bn_}.{sd_}"]; b_.lock_ik_x = b_.lock_ik_z = True
    c = pb[chain_end].constraints.new("IK"); c.target = e; c.chain_count = chain; c.iterations = 300; c.pole_target = p
    best = None
    for ang in range(-180, 180, 15):
        c.pole_angle = math.radians(ang); upd()
        d = (W(mid) - pole).length
        if best is None or d < best[0]: best = (d, ang)
    c.pole_angle = math.radians(best[1]); upd()
    if "arm" in chain_end:
        u = (W(chain_end.replace("02", "01"), True) - W(chain_end.replace("02", "01"))).normalized(); v = (W(chain_end, True) - W(chain_end)).normalized()
        print(f"  {tag} 아래팔 가운데 꺾임 {math.degrees(u.angle(v)):.0f}°")
    print(f"  IK {tag}: 폴각 {best[1]}°, 끝 오차 {(W(chain_end, True) - tgt).length * 100:.1f}cm, 관절 {tuple(round(v, 2) for v in W(mid))}")
    return c

# 다리: 발목 = 무릎 바로 아래 바닥 위, 무릎은 앞·바깥
FOOTX, FOOTY = float(opt("--발벌림", "0.27")), float(opt("--발앞", "-0.42"))
ankle_h = W("foot.L").z - (W("upperleg01.L").z - hip.z) if False else 0.075
for sd, s in (("L", 1), ("R", -1)):
    ik("lowerleg02." + sd, 4, V((s * FOOTX, FOOTY, ankle_h)), V((s * (FOOTX + 0.10), FOOTY - 0.45, 0.55)), "lowerleg01." + sd, "다리" + sd)
# 발바닥을 바닥에 평평하게: 발 뼈가 세상 기준 처음 방향(앞으로 조금 내려감)을 따르게
for sd in "LR":
    f = pb["foot." + sd]; e = bpy.data.objects.new("발방향" + sd, None); sc.collection.objects.link(e)
    e.matrix_world = arm.matrix_world @ B["foot." + sd].matrix_local; e.location = W("foot." + sd)
    cr = f.constraints.new("COPY_ROTATION"); cr.target = e
upd()

# ── 2단계: 첼로(직접 만든 모양) — 몸통 0.755m, 아래 0.44·허리 0.235·위 0.345 폭, 끝핀이 바닥, 머리(스크롤)는 왼쪽 귀 옆
#   첼로 자기 좌표: +Z = 끝핀 → 스크롤, -Y = 앞판(청중 쪽), +X = 연주자 왼쪽
import numpy as np
CELLO = "--첼로없음" not in a
if CELLO:
    VARN = mat("첼로_니스", (0.15, 0.048, 0.013), 0.42)
    try: VARN.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.35
    except Exception: pass
    EBO = mat("흑단", (0.02, 0.016, 0.014), 0.35); MET = mat("쇠", (0.75, 0.75, 0.72), 0.25, 1.0)
    STR = mat("줄", (0.55, 0.5, 0.42), 0.3, 1.0); HAIR = mat("활털", (0.92, 0.9, 0.84), 0.6); HOLE = mat("구멍", (0.01, 0.005, 0.002), 0.9)
    ROOT = bpy.data.objects.new("첼로", None); sc.collection.objects.link(ROOT)
    def obj(nm, vs, fs, m, smooth=True, sub=0):
        me = bpy.data.meshes.new(nm); me.from_pydata([tuple(v) for v in vs], [], fs); me.update()
        o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o); o.parent = ROOT; o.data.materials.append(m)
        if smooth:
            for f in me.polygons: f.use_smooth = True
        if sub: o.modifiers.new("s", "SUBSURF").levels = sub
        return o
    PW = 3.0   # 단면 = 둥근 네모(초타원)
    ZW = [(0.0, 0.10), (0.015, 0.26), (0.045, 0.36), (0.09, 0.42), (0.15, 0.44), (0.22, 0.425), (0.28, 0.37), (0.33, 0.29),
          (0.38, 0.24), (0.42, 0.235), (0.46, 0.255), (0.51, 0.31), (0.57, 0.345), (0.63, 0.34), (0.68, 0.305), (0.72, 0.24), (0.745, 0.15), (0.755, 0.06)]
    zs_, ws_ = np.array([p[0] for p in ZW]), np.array([p[1] for p in ZW])
    def hw(z): return float(np.interp(z, zs_, ws_)) / 2
    def hd(z): return 0.085 * min(1.0, hw(z) / 0.11) ** 0.5
    def ytop(x, z):   # 앞판 겉면 y (음수)
        w = hw(z); r = min(abs(x) / w, 0.999) if w > 0 else 0.999
        return -hd(z) * (1 - r ** PW) ** (1 / PW)
    NT, NZ = 40, 70; vs, fs = [], []
    zl = [0.755 * (1 - math.cos(math.pi * k / (NZ - 1))) / 2 for k in range(NZ)]
    for z in zl:
        w, d = hw(z), hd(z)
        for t in range(NT):
            th = 2 * math.pi * t / NT; c, s_ = math.cos(th), math.sin(th)
            vs.append((w * math.copysign(abs(c) ** (2 / PW), c), d * math.copysign(abs(s_) ** (2 / PW), s_), z))
    for k in range(NZ - 1):
        for t in range(NT): fs.append((k * NT + t, k * NT + (t + 1) % NT, (k + 1) * NT + (t + 1) % NT, (k + 1) * NT + t))
    vs += [(0, 0, 0), (0, 0, 0.755)]; b0, b1 = len(vs) - 2, len(vs) - 1
    for t in range(NT):
        fs.append((b0, (t + 1) % NT, t)); fs.append((b1, (NZ - 1) * NT + t, (NZ - 1) * NT + (t + 1) % NT))
    obj("첼로몸통", vs, fs, VARN)
    def tbox(nm, z0, z1, w0, w1, yf0, yf1, yb0, yb1, m, x0=0.0):
        """z0→z1 로 가늘어지는 상자: 폭 w, 앞면 y=yf, 뒷면 y=yb"""
        v = []
        for z, w, yf, yb in ((z0, w0, yf0, yb0), (z1, w1, yf1, yb1)):
            v += [(x0 - w / 2, yf, z), (x0 + w / 2, yf, z), (x0 + w / 2, yb, z), (x0 - w / 2, yb, z)]
        f = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        o = obj(nm, v, f, m, smooth=False); bv = o.modifiers.new("b", "BEVEL"); bv.width = 0.003; bv.segments = 2; return o
    ZN = 1.035; ZB = 0.30   # 너트(목 끝), 브리지 높이
    tbox("목", 0.70, ZN, 0.036, 0.028, -0.08, -0.078, 0.0, -0.012, VARN)
    FB0, FB1 = -0.150, -0.098   # 지판 겉면 y (아래 끝 z 0.40, 너트)
    tbox("지판", 0.40, ZN, 0.062, 0.030, FB0, FB1, FB0 + 0.018, FB1 + 0.018, EBO)
    tbox("줄감개집", ZN, 1.17, 0.046, 0.040, -0.095, -0.085, -0.005, -0.010, VARN)
    for r_, d_, xo in ((0.036, 0.040, 0.0), (0.026, 0.052, 0.0), (0.014, 0.060, 0.0)):   # 스크롤: 점점 작아지는 원판을 겹쳐 말린 모양
        bpy.ops.mesh.primitive_cylinder_add(radius=r_, depth=d_, location=(xo, -0.048 + (0.036 - r_) * 0.5, 1.200 + (0.036 - r_) * 0.4), rotation=(0, math.pi / 2, 0))
        sc_ = bpy.context.object; sc_.name = "스크롤"; sc_.parent = ROOT; sc_.data.materials.append(VARN)
        bv = sc_.modifiers.new("b", "BEVEL"); bv.width = 0.006; bv.segments = 3
        for f in sc_.data.polygons: f.use_smooth = True
    for z in (1.06, 1.09, 1.12, 1.15):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.006, depth=0.10, location=(0, -0.05, z), rotation=(0, math.pi / 2, 0))
        pg = bpy.context.object; pg.name = "줄감개"; pg.parent = ROOT; pg.data.materials.append(EBO)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.016, depth=0.006, location=(0.055 * (1 if z in (1.06, 1.12) else -1), -0.05, z), rotation=(0, math.pi / 2, 0))
        hd_ = bpy.context.object; hd_.parent = ROOT; hd_.data.materials.append(EBO)
    yb = ytop(0, ZB); BTOP = yb - 0.088
    tbox("브리지", ZB - 0.004, ZB + 0.004, 0.095, 0.10, BTOP, BTOP, yb + 0.01, yb + 0.01, mat("브리지", (0.78, 0.6, 0.38), 0.6))
    tbox("줄걸이", 0.05, 0.24, 0.07, 0.034, ytop(0, 0.05) - 0.022, ytop(0, 0.24) - 0.028, ytop(0, 0.05) + 0.004, ytop(0, 0.24) + 0.004, EBO)
    for sx in (-1, 1):   # f 구멍: 가는 검은 띠 두 조각
        for z0, z1, x0, x1 in ((0.25, 0.31, 0.085, 0.068), (0.31, 0.37, 0.068, 0.080)):
            xm = sx * (x0 + x1) / 2; ym = ytop(xm, (z0 + z1) / 2)
            tbox("f구멍", z0, z1, 0.007, 0.007, ym - 0.0015, ym - 0.0015, ym + 0.004, ym + 0.004, HOLE, x0=xm)
    # 줄 4개: 줄걸이 → 브리지 → 너트 → 줄감개
    pts_x = [(-0.026, -0.0105), (-0.009, -0.0035), (0.009, 0.0035), (0.026, 0.0105)]
    for xb, xn in pts_x:
        cu = bpy.data.curves.new("줄", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.0009 + 0.0004 * (abs(xb) > 0.02)
        sp = cu.splines.new("POLY"); P = [(xb * 0.9, ytop(0, 0.235) - 0.03, 0.235), (xb, BTOP - 0.001, ZB), (xn, FB1 - 0.003, ZN), (xn, -0.06, 1.08)]
        sp.points.add(len(P) - 1)
        for i, q in enumerate(P): sp.points[i].co = (*q, 1)
        o = bpy.data.objects.new("줄", cu); sc.collection.objects.link(o); o.parent = ROOT; o.data.materials.append(STR)
    # 끝핀: 몸통 바닥 → 바닥(길이는 놓는 자리에서 정함)
    PIN = fv("--끝핀", f"0,{float(opt('--핀앞', '-0.72')):.3f},0"); NUT = fv("--너트", f"{float(opt('--목옆', '0.15')):.3f},{float(opt('--너트앞', '-0.09')):.3f},{float(opt('--너트높이', '1.20')):.3f}")
    LP = (NUT - PIN).length - ZN
    bpy.ops.mesh.primitive_cylinder_add(radius=0.005, depth=LP, location=(0, 0, -LP / 2)); ep = bpy.context.object; ep.name = "끝핀"; ep.parent = ROOT; ep.data.materials.append(MET)
    bpy.ops.mesh.primitive_cone_add(radius1=0.014, radius2=0.010, depth=0.03, location=(0, 0, -0.005)); eb = bpy.context.object; eb.parent = ROOT; eb.data.materials.append(EBO)
    # 놓기: 첼로 좌표 원점 = 끝핀이 몸통에 들어가는 곳
    ax = (NUT - PIN).normalized(); fr = V((0, -1, 0)); fr = (fr - ax * fr.dot(ax)).normalized()
    yl = -fr; xl = yl.cross(ax)
    R = Matrix((xl, yl, ax)).transposed().to_4x4(); R.translation = PIN + ax * LP
    ROOT.matrix_world = R; upd()
    def CW(x, y, z): return R @ V((x, y, z))
    print(f"첼로: 끝핀 {LP:.2f}m, 기울기 {math.degrees(math.acos(ax.z)):.0f}°, 너트 {tuple(round(v, 2) for v in CW(0, FB1, ZN))}, 브리지 {tuple(round(v, 2) for v in CW(0, BTOP, ZB))}")
    # 활: 줄 위(브리지와 지판 끝 사이)에서 줄과 직각, 손잡이(프로그)는 연주자 오른쪽
    ZC = float(opt("--활자리", "0.355")); yc = BTOP + (FB1 - BTOP) * (ZC - ZB) / (ZN - ZB) - 0.002
    C = CW(0, yc, ZC); bd = V((xl.x, xl.y, 0)).normalized()
    bd = (Quaternion((0, 0, 1), math.radians(float(opt("--활돌림", "0")))) @ bd); bd = (bd + V((0, 0, -float(opt("--활기울기", "0.12"))))).normalized()
    up_ = (R.to_3x3() @ V((0, -1, 0))).normalized()   # 줄에서 앞으로
    FROG = C - bd * float(opt("--활손", "0.24")); TIP = FROG + bd * 0.73
    def rod(nm, p0, p1, r, m):
        d = p1 - p0; bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=(p0 + p1) / 2)
        o = bpy.context.object; o.name = nm; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y"); o.data.materials.append(m); return o
    def bow_m(FROG, bd):   # 활 빈 물체의 자리·방향: X = 활끝 쪽, Y = 줄에서 앞(up_)
        yy = (up_ - bd * up_.dot(bd)).normalized(); M = Matrix((bd, yy, bd.cross(yy))).transposed().to_4x4(); M.translation = FROG; return M
    def make_bow(FROG, bd):
        TIP = FROG + bd * 0.73
        BE = bpy.data.objects.new("활", None); sc.collection.objects.link(BE); BE.matrix_world = bow_m(FROG, bd); BE.rotation_mode = "QUATERNION"
        for o in (rod("활털", FROG + up_ * 0.004, TIP + up_ * 0.004, 0.0035, HAIR),
                  rod("활대", FROG + up_ * 0.022, TIP + up_ * 0.016, 0.0045, mat("활대", (0.12, 0.05, 0.02), 0.35)),
                  rod("프로그", FROG + up_ * 0.012 - bd * 0.01, FROG + up_ * 0.012 + bd * 0.05, 0.011, EBO),
                  rod("활끝", TIP + up_ * 0.004, TIP + up_ * 0.024, 0.005, HAIR)):
            o.parent = BE; o.matrix_parent_inverse = BE.matrix_world.inverted()
        return BE
    LHP = CW(float(opt("--손옆", "0.072")), FB1 + float(opt("--손뒤", "0.020")), ZN - 0.11)   # 왼손목: 지판 왼쪽 뒤, 너트 아래 11cm
    # 오른손 활 잡기(사용자 2026-12-09): 손가락은 활대 위에서 앞·아래로 걸쳐(활끝 쪽으로 비스듬히) 활대를 감싸고, 손바닥 쪽이 연주자 쪽
    SGRIP = FROG + up_ * 0.022 + bd * float(opt("--활잡는곳", "0.045"))
    RDF = (V((0, 0, -1)) * 0.70 + bd * float(opt("--활손기울기", "0.45")) + up_ * 0.30).normalized()
    RDP = -up_
    HLEN = (W("finger3-1.R") - W("wrist.R")).length
    KN = SGRIP - RDF * 0.035 - (RDP - RDF * RDP.dot(RDF)).normalized() * 0.013
    RHP = KN - RDF * HLEN
    HLd, HRd = LHP, RHP
else:
    chin = W("head") + V((0, -0.08, -0.06))
    HLd = V((0.20, chin.y - 0.10, chin.z)); HRd = V((-0.24, -0.34, hip.z + 0.22))

# 팔: 왼손목 = 첼로 목 자리(턱 높이, 얼굴 왼쪽 앞), 팔꿈치 옆으로 들림 / 오른손목 = 활 자리(무릎 위, 앞), 팔꿈치 옆·아래
HL = fv("--왼손", ",".join(f"{v:.3f}" for v in HLd))
HR = fv("--오른손", ",".join(f"{v:.3f}" for v in HRd))
ik("lowerarm02.L", 4, HL, W("upperarm01.L") + V((0.45, 0.0, 0.02)), "lowerarm01.L", "왼팔")
ik("lowerarm02.R", 4, HR, W("upperarm01.R") + V((-0.45, 0.05, -0.25)), "lowerarm01.R", "오른팔")
# 손가락: 왼손은 줄을 누르듯 둥글게, 오른손은 활을 쥐듯
CURL = {"L": float(opt("--오므림L", "45")), "R": float(opt("--오므림R", "60"))}
for sd_ in "LR":
    for f in range(1, 6):
        for j in range(1, 4):
            bn = f"finger{f}-{j}.{sd_}"
            if bn in pb: rot(bn, (1, 0, 0), CURL[sd_] * (0.4 if f == 1 else 1))
upd()
# ── 왼손 방향: 손바닥이 지판(목)을 보고, 손가락은 지판 앞으로 넘어가 줄 위로 굽게 (사용자 2026-12-09 '손바닥이 반대 방향')
#   IK 를 보이는 자세 그대로 굳힌 뒤(FK), 손 방향을 맞추는 회전을 아래팔 비틀기 절반 + 손목 나머지로 나눠 줌
def hand_frame(sd):
    w = W("wrist." + sd); k3 = W(f"finger3-1.{sd}"); k2 = W(f"finger2-1.{sd}"); k5 = W(f"finger5-1.{sd}")
    fdir = (k3 - w).normalized()
    tipv = W(f"finger3-3.{sd}", True) - k3; palm = (tipv - fdir * tipv.dot(fdir)).normalized()   # 손가락이 굽는 쪽 = 손바닥 쪽
    return fdir, palm
def frame_m(f, p):
    p = (p - f * p.dot(f)).normalized(); return Matrix((f, p, f.cross(p))).transposed()
if CELLO and "--손방향끔" not in a:
    bpy.context.view_layer.objects.active = arm; arm.select_set(True)
    bpy.ops.object.mode_set(mode="POSE"); bpy.ops.pose.select_all(action="SELECT"); bpy.ops.pose.visual_transform_apply()
    for b_ in pb:
        for c_ in list(b_.constraints): b_.constraints.remove(c_)
    bpy.ops.object.mode_set(mode="OBJECT"); upd()
    DF = (-yl * float(opt("--손앞", "0.85")) - xl * float(opt("--손안", "0.35")) - ax * float(opt("--손아래", "0.25"))).normalized()
    DP = (-xl + yl * 0.15).normalized()
    FA0 = (W("lowerarm02.L", True) - W("lowerarm01.L")).normalized()   # 손목 펴기: 손 방향을 아래팔 쪽으로 (사용자 2026-12-09 '왼손목 조금 펴면 기본자세')
    KW = float(opt("--손목펴기", "1.0")); DF = (DF * (1 - KW) + FA0 * KW).normalized()
    f0, p0 = hand_frame("L"); print("왼손 처음: 손가락", tuple(round(v, 2) for v in f0), "손바닥", tuple(round(v, 2) for v in p0), f"(지판 쪽과 각도 {math.degrees(p0.angle(DP)):.0f}°)")
    Aw = arm.matrix_world.to_3x3()
    def turn(bn, dq_world):
        b_ = pb[bn]; M = b_.matrix.copy(); t = M.translation.copy()
        dq = (Aw.inverted() @ dq_world.to_matrix() @ Aw)
        M3 = dq @ M.to_3x3(); M2 = M3.to_4x4(); M2.translation = t; b_.matrix = M2; upd()
    def orient(sd, DF, DP, nm):
        for it in range(3):
            f0, p0 = hand_frame(sd)
            dq = (frame_m(DF, DP) @ frame_m(f0, p0).inverted()).to_quaternion()
            fa = (W(f"lowerarm02.{sd}", True) - W(f"lowerarm01.{sd}")).normalized()   # 아래팔 축
            sw = V((dq.x, dq.y, dq.z)); pr = fa * sw.dot(fa); tw = Quaternion((dq.w, pr.x, pr.y, pr.z)).normalized()   # 비틀기 부분
            tang = tw.angle * (1 if V((tw.x, tw.y, tw.z)).dot(fa) >= 0 else -1)
            tang = (tang + math.pi) % (2 * math.pi) - math.pi
            if it == 0:   # 비틀기를 아래팔 두 뼈에 고루 나눔(한 곳에 몰리면 손목 위가 빨래 짜듯 가늘어짐, 사용자 2026-12-09)
                print(f"{nm} 아래팔 비틀기 {math.degrees(tang):.0f}°")
                for bn_, k_ in ((f"lowerarm01.{sd}", 0.4), (f"lowerarm02.{sd}", 0.4)):
                    turn(bn_, Quaternion(fa, tang * k_))
            f0, p0 = hand_frame(sd); dq = (frame_m(DF, DP) @ frame_m(f0, p0).inverted()).to_quaternion(); turn(f"wrist.{sd}", dq)
        f0, p0 = hand_frame(sd); print(f"{nm} 손목 꺾임 {math.degrees(f0.angle((W(f'lowerarm02.{sd}', True) - W(f'lowerarm01.{sd}')).normalized())):.0f}°",
                                       "손가락 오차", f"{math.degrees(f0.angle(DF)):.0f}°", "손바닥 오차", f"{math.degrees(p0.angle(DP)):.0f}°")
    orient("L", DF, DP, "왼손")
    FAR = (W("lowerarm02.R", True) - W("lowerarm01.R")).normalized(); KWR = float(opt("--오른손목펴기", "0.3"))
    orient("R", (RDF * (1 - KWR) + FAR * KWR).normalized(), RDP, "오른손")
    # 활을 손에 맞춤: 줄에 닿는 곳(C)은 그대로, 활대가 둘째·가운데 손가락 가운데 마디 안쪽을 지나게 활을 살짝 기울임
    _, pR = hand_frame("R")
    KNm = sum((W(f"finger{k}-1.R") for k in (2, 3, 4)), V()) / 3; TPm = sum((W(f"finger{k}-3.R", True) for k in (2, 3, 4)), V()) / 3
    Sg = KNm * (1 - float(opt("--활대깊이", "0.5"))) + TPm * float(opt("--활대깊이", "0.5"))   # 오므린 손가락이 둘러싼 빈 곳(손마디~손끝 가운데)
    print(f"손마디~손끝 {(TPm - KNm).length * 100:.1f}cm")
    Hh = Sg - up_ * 0.022; bd2 = (C - Hh).normalized()
    print(f"활 기울기 바뀜 {math.degrees(bd2.angle(bd)):.0f}°, 활털이 줄에서 {(Hh + bd2 * (C - Hh).length - C).length * 100:.1f}cm")
    BOWE = make_bow(Hh - bd2 * float(opt("--활잡는곳", "0.045")), bd2); BOW_DONE = True
    print("활대 ~ 손가락 마디 거리", " ".join(f"{min((W(f'finger{k}-{j}.R') - (Hh + up_ * 0.022 + bd2 * ((W(f'finger{k}-{j}.R') - Hh).dot(bd2)))).length for j in (2, 3)) * 100:.1f}" for k in (2, 3, 4, 5)), "cm")
    # ── 활 움직임(사용자 2026-12-09 '활은 자연스럽게 좌우로'): 활이 줄에 닿는 점(C)을 지나며 제 길이 방향으로 미끄러짐
    #   내리긋기(손이 오른쪽으로) 2초 → 올려긋기 2초, 돌아서는 곳에서 느려짐(코사인). 프레임마다 오른팔 IK → 손 방향 → 활을 손에 다시 맞춤 → 키프레임
    if opt("--활움직임"):
        SEC = float(opt("--활움직임")); FPS = 24; NF = int(SEC * FPS); A = float(opt("--활폭", "0.30")); PER = float(opt("--활주기", "2.0"))
        sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, NF
        RB = ["shoulder01.R", "upperarm01.R", "upperarm02.R", "lowerarm01.R", "lowerarm02.R", "wrist.R"]
        RB = [b_ for b_ in RB if b_ in pb]
        for b_ in RB: pb[b_].rotation_mode = "QUATERNION"
        rest = {b_: pb[b_].matrix_basis.copy() for b_ in RB}
        WR0 = W("wrist.R"); BD0 = bd2.copy(); POLE = W("upperarm01.R") + V((-0.45, 0.05, -0.25))
        et = bpy.data.objects.new("활손목표", None); sc.collection.objects.link(et)
        ep = bpy.data.objects.new("활손폴", None); ep.location = POLE; sc.collection.objects.link(ep)
        def stroke(t):   # 0 = 활 손잡이 쪽(지금 자세), -A = 오른쪽으로 다 그은 곳
            k = int(t // PER); u = (t % PER) / PER; e = (1 - math.cos(math.pi * u)) / 2
            return -A * (e if k % 2 == 0 else 1 - e)
        for fr in range(1, NF + 1):
            d = stroke((fr - 1) / FPS)
            for b_ in RB: pb[b_].matrix_basis = rest[b_]
            upd()
            et.location = WR0 + BD0 * d
            c = pb["lowerarm02.R"].constraints.new("IK"); c.target = et; c.chain_count = 4; c.iterations = 200; c.pole_target = ep; c.pole_angle = math.radians(-90)
            upd(); mats = {b_: pb[b_].matrix.copy() for b_ in RB}
            pb["lowerarm02.R"].constraints.remove(c)
            for b_ in RB: pb[b_].matrix = mats[b_]; upd()
            FAR = (W("lowerarm02.R", True) - W("lowerarm01.R")).normalized()
            import io, contextlib
            with contextlib.redirect_stdout(io.StringIO()): orient("R", (RDF * (1 - KWR) + FAR * KWR).normalized(), RDP, "오른손")
            KNm = sum((W(f"finger{k}-1.R") for k in (2, 3, 4)), V()) / 3; TPm = sum((W(f"finger{k}-3.R", True) for k in (2, 3, 4)), V()) / 3
            Sg = (KNm + TPm) / 2; Hh = Sg - up_ * 0.022; bdt = (C - Hh).normalized()
            BOWE.matrix_world = bow_m(Hh - bdt * float(opt("--활잡는곳", "0.045")), bdt); upd()
            for b_ in RB: pb[b_].keyframe_insert("rotation_quaternion", frame=fr)
            BOWE.keyframe_insert("location", frame=fr); BOWE.keyframe_insert("rotation_quaternion", frame=fr)
            if fr % 24 == 1: print(f"  활 프레임 {fr}/{NF}: 손 이동 {d * 100:.0f}cm, 손목 오차 {(W('wrist.R') - et.location).length * 100:.1f}cm")
        sc.frame_set(1)
if CELLO and not globals().get("BOW_DONE"): make_bow(FROG, bd)
print("왼손목", tuple(round(v, 3) for v in W("wrist.L")), "오른손목", tuple(round(v, 3) for v in W("wrist.R")))
print("무릎 L", tuple(round(v, 3) for v in W("lowerleg01.L")), "R", tuple(round(v, 3) for v in W("lowerleg01.R")))

# ── 의자(참고 그림: 검은 등받이 의자). 앉는 판 앞 끝 = 허벅지 중간쯤
BK = mat("의자", (0.025, 0.025, 0.028), 0.5)
def box(nm, c, s, m=BK):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.name = nm; o.scale = s; o.data.materials.append(m)
    bev = o.modifiers.new("b", "BEVEL"); bev.width = 0.008; bev.segments = 2; return o
SF = hip.y - float(opt("--판앞", "0.20")); SB = SF + 0.42
box("의자판", V((0, (SF + SB) / 2, SEAT - 0.02)), (0.46, 0.42, 0.04))
for x_ in (-0.21, 0.21):
    for y_ in (SF + 0.02, SB - 0.02): box("의자다리", V((x_, y_, (SEAT - 0.04) / 2)), (0.025, 0.025, SEAT - 0.04))
    if "--등받이없음" not in a: box("의자등기둥", V((x_, SB - 0.01, SEAT + 0.25)), (0.025, 0.025, 0.50))
if "--등받이없음" not in a: box("의자등받이", V((0, SB - 0.01, SEAT + 0.38)), (0.44, 0.025, 0.20))

# ── 확인 샷: 흰 바탕, 앞·왼옆·오른옆 3장 → 한 장으로(참고 그림과 나란히)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 0.6
bpy.ops.mesh.primitive_plane_add(size=20); fl = bpy.context.object; fl.name = "바닥"; fl.data.materials.append(mat("바닥", (0.9, 0.9, 0.9), 0.8))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = float(opt("--화면높이", "1.75"))
c0 = V((0, -0.15, 0.72))
for nm, loc, en in (("key", (-2, -3, 3), 400), ("fill", (3, -2, 2), 200), ("back", (0, 4, 3), 250), ("top", (0, 0, 4), 150)):
    L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "AREA")); L.data.energy = en; L.data.size = 3; L.location = loc
    L.rotation_euler = (c0 - L.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(L)
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "32")); sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 620, 760; sc.render.film_transparent = False
os.makedirs(outdir, exist_ok=True); files = []
HSIDES = (["L"] if "--손확대" in a else []) + (["R"] if "--오른손확대" in a else [])
for HS in HSIDES:   # 손 가까이: 왼손 = 앞·왼옆·위(연주자 눈), 오른손 = 앞·오른옆·위
    hc = (W("wrist." + HS) + W(f"finger3-1.{HS}")) / 2; HN = "왼손" if HS == "L" else "오른손"; sx = 1 if HS == "L" else -1; cam.data.type = "PERSP"; cam.data.lens = 50
    hf = []; sc.render.resolution_x = sc.render.resolution_y = 600
    for tag, off in tuple((t_, o_ * float(opt("--손거리", "1"))) for t_, o_ in (("앞", V((-0.10 * sx, -0.55, 0.05))), ("옆", V((0.55 * sx, -0.15, 0.05))), ("위", V((0.20 * sx, 0.05, 0.50))), ("아래", V((0.10 * sx, -0.35, -0.40))))):
        cam.location = hc + off; cam.rotation_euler = (hc - cam.location).to_track_quat("-Z", "Y").to_euler()
        f = os.path.abspath(f"{outdir}/{name}_{HN}{tag}.png"); sc.render.filepath = f; bpy.ops.render.render(write_still=True); hf.append(f)
    import numpy as np
    out = np.ones((600, 600 * len(hf), 4), np.float32)
    for k, f in enumerate(hf):
        im = bpy.data.images.load(f); out[:, k * 600:(k + 1) * 600] = np.array(im.pixels[:], np.float32).reshape(600, 600, 4)
    oi = bpy.data.images.new("손", 600 * len(hf), 600); oi.pixels = out.ravel(); oi.filepath_raw = os.path.abspath(f"{outdir}/{name}_{HN}.png"); oi.file_format = "PNG"; oi.save()
    cam.data.type = "ORTHO"; sc.render.resolution_x, sc.render.resolution_y = 620, 760
VIEWS = {"왼옆": (4, -0.15, 0.85), "앞": (0, -4, 0.85), "오른옆": (-4, -0.15, 0.85), "뒤": (0, 4, 0.85), "왼뒤": (2.83, 2.83, 0.85), "오른뒤": (-2.83, 2.83, 0.85)}
VSEL = opt("--방향", "왼옆,앞,오른옆").split(",")
for tag, loc in (() if "--손만" in a else tuple((t, VIEWS[t]) for t in VSEL)):
    cam.location = loc; cam.rotation_euler = (V((loc[0] * 0.0, -0.15 if tag != "앞" else -0.15, 0.85)) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    f = os.path.abspath(f"{outdir}/{name}_{tag}.png"); sc.render.filepath = f; bpy.ops.render.render(write_still=True); files.append(f)
try:
    assert files   # 세 장 + 참고 그림을 한 장으로
    import numpy as np
    ims = [bpy.data.images.load(f) for f in files]
    H_, W_ = 760, 620; out = np.ones((H_, W_ * len(files), 4), np.float32)
    for k, im in enumerate(ims):
        px = np.array(im.pixels[:], np.float32).reshape(H_, W_, 4); out[:, k * W_:(k + 1) * W_] = px
    oi = bpy.data.images.new("모음", W_ * len(files), H_); oi.pixels = out.ravel(); oi.filepath_raw = os.path.abspath(f"{outdir}/{name}_세방향.png"); oi.file_format = "PNG"; oi.save()
except Exception as ex:
    print("모음 실패", ex)
if opt("--저장"): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--저장")))
print("끝")
