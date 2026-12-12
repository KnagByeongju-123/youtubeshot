"""MPFB 인물 .blend 에 바이올린 연주 자세(서서, 왼어깨에 바이올린·오른손 활) 시험 샷 (사용자 2026-12-04 '기타보다 바이올린 연주자세가 나을듯, 무료 3D 로 테스트')
   바이올린: OpenGameArt 'Violin'(MikeeUSA, GPL 2.0 — 개인 소장용 시험, 수익 영상엔 쓰지 않음) models/받은자료/바이올린/violin_mikeeusa.blend + 직접 만든 활
   팔은 IK(손목 목표점)로, 고개는 왼쪽으로 돌려 턱받침 쪽으로 숙임. 손가락은 살짝 오므림만(운지 아님)
   사용: .bpy_venv/bin/python -I 실사3D/바이올린자세.py -- <인물.blend> <결과폴더> <이름> [--샘플 48] [--저장 <결과.blend>] [--장수 0 (확인 샷 없이 저장만)]"""
import bpy, sys, os, math
from mathutils import Vector as V, Matrix, Quaternion
a = sys.argv[sys.argv.index("--") + 1:]
src, outdir, name = a[0], a[1], a[2]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
import importlib.util as _iu0; _s0 = _iu0.spec_from_file_location("인물열기", os.path.join(os.path.dirname(os.path.abspath(__file__)), "GLB_MPFB이름.py")); _m0 = _iu0.module_from_spec(_s0); _s0.loader.exec_module(_m0); _m0.열기(src); sc = bpy.context.scene   # 인물 열기: .blend 또는 .glb(뼈 이름을 MPFB 로) — 모든 모델(사용자 2026-12-10)
for o in list(bpy.data.objects):
    if o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); pb = arm.pose.bones; MW = arm.matrix_world
# 몸 크기 맞춤(사용자 2026-12-11 '기존 8,10번 모델과 같은 방법으로' · '왼손도 방향이 틀림'): 악기 자리·활·손 목표는 목 높이 1.41m 몸(7·8·10번)에 맞춘 m 값이라
#   키 큰 모델(편집기 2번 = 목 1.53m, 팔·손이 9% 큼)은 손가락이 지판을 넘어 솟고 팔꿈치가 접힘 → 자세를 잡는 동안 사람을 기준 크기로 줄였다가, 끝에 사람·악기·활·목표를 함께 되돌림(악기도 그 비율로 커짐)
_k = opt("--악기배율", "자동"); KB = max(0.85, min(1.2, (MW @ pb["neck01"].head).z / 1.406)) if _k == "자동" else float(_k)
PRE = set(bpy.data.objects); S0 = arm.scale.copy(); arm.scale = S0 / KB; bpy.context.view_layer.update(); MW = arm.matrix_world; print("몸 크기 배율", round(KB, 3))
def bp(n, tail=False): return MW @ (pb[n].tail if tail else pb[n].head)
neck = bp("neck01"); head = bp("head"); shL = bp("upperarm01.L"); shR = bp("upperarm01.R")
print("목", neck[:], "머리", head[:], "왼어깨", shL[:], "오른어깨", shR[:])
# ── 바이올린 불러오기: 긴 쪽 = 로컬 +Z(위가 머리 scroll), 앞판 = 로컬 -Y
with bpy.data.libraries.load(os.path.abspath("models/받은자료/바이올린/violin_mikeeusa.blend")) as (f, t): t.objects = list(f.objects)
vio = bpy.data.objects.new("바이올린", None); sc.collection.objects.link(vio)
parts = [o for o in t.objects if o and o.type == "MESH"]
for o in parts: sc.collection.objects.link(o); o.parent = vio
def mat(nm, col, rough, metal=0.0):
    m = bpy.data.materials.new(nm); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; return m
WOOD = mat("바이올린나무", (0.33, 0.10, 0.035), 0.22); EBONY = mat("흑단", (0.015, 0.012, 0.01), 0.35); STR = mat("줄", (0.75, 0.75, 0.78), 0.3, 1.0)
wt = WOOD.node_tree; nz = wt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3; nz.inputs["Detail"].default_value = 8
mp = wt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 14); tc = wt.nodes.new("ShaderNodeTexCoord")
rp = wt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (0.20, 0.05, 0.02, 1); rp.color_ramp.elements[1].color = (0.50, 0.17, 0.05, 1)
wt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); wt.links.new(mp.outputs["Vector"], nz.inputs["Vector"]); wt.links.new(nz.outputs["Fac"], rp.inputs["Fac"]); wt.links.new(rp.outputs["Color"], wt.nodes["Principled BSDF"].inputs["Base Color"])
for o in parts:
    mn = o.data.materials[0].name if o.data.materials else ""
    o.data.materials.clear(); o.data.materials.append(STR if "string" in mn else EBONY if "misc" in mn else WOOD)
    for p in o.data.polygons: p.use_smooth = "string" not in mn
    if "string" not in mn: sd = o.modifiers.new("부드럽게", "SUBSURF"); sd.levels = sd.render_levels = 2
S = 0.59 / 67.6; ZB, ZT = -34.1, 33.5                                   # 로컬 아래 끝·위 끝
# 바이올린 각도(사용자 2026-12-11 '바이올린 각도를 조절하면 자세 잡기 쉬울 건데'): --악기옆각 = 정면(-y)에서 왼쪽으로 몇 도(기본 54, 작을수록 앞으로 뻗음), --악기내림 = 머리(scroll)가 아래로 몇 도(기본 6, 음수 = 위로 듦), --악기굴림 = 앞판이 연주자 오른쪽으로 기운 도(기본 17.6)
_ya, _dn, _ro = (math.radians(float(opt(k_, d_))) for k_, d_ in (("--악기옆각", "54.1"), ("--악기내림", "5.8"), ("--악기굴림", "17.6")))
d = V((math.sin(_ya) * math.cos(_dn), -math.cos(_ya) * math.cos(_dn), -math.sin(_dn))).normalized()   # 아래 끝 → 머리(scroll): 왼쪽 앞, 살짝 아래 (기본 = 예전 0.80,-0.58,-0.10)
_up = V((0, 0, 1)); _up = (_up - d * _up.dot(d)).normalized(); n = (Quaternion(d, _ro) @ _up).normalized()   # 앞판이 보는 쪽: 위, 연주자 오른쪽으로 기움 (기본 = 예전 -0.35,-0.10,0.93)
x = (-n).cross(d).normalized()                                            # 로컬 X = Y×Z, 로컬 Y = -n
R = Matrix((x, -n, d)).transposed()
bottom = neck + V((0.035, -0.075, -0.005))                                 # 아래 끝(턱받침 쪽): 목 왼쪽 앞, 쇄골 위
vio.matrix_world = Matrix.Translation(bottom - (R @ V((0, 0, ZB * S)))) @ R.to_4x4() @ Matrix.Scale(S, 4)
def vp(along, up=0.0, side=0.0): return bottom + d * along + n * up + x * side
# ── 활: 막대 + 활털 + 프로그. 줄 위(브리지와 지판 사이)에 얹힘
contact = vp(0.215, 0.035); bdir = (x * 1.0 + d * 0.06 - n * 0.10).normalized()    # 활 방향(프로그 쪽): 연주자 오른쪽
if bdir.dot(shR - contact) < 0: bdir = -bdir
frog = contact + bdir * 0.30; tip = contact - bdir * 0.42
def cyl(nm, p0, p1, r, m, verts=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=(p1 - p0).length, location=(p0 + p1) / 2)
    o = bpy.context.object; o.name = nm; o.rotation_euler = (p1 - p0).to_track_quat("Z", "Y").to_euler(); o.data.materials.append(m); return o
BW = mat("활나무", (0.16, 0.06, 0.03), 0.3); HAIR = mat("활털", (0.9, 0.88, 0.8), 0.6)
st = cyl("활대", frog + n * 0.018 + bdir * 0.03, tip + n * 0.010, 0.0038, BW); hr = cyl("활털", frog, tip, 0.0022, HAIR, 6)
bpy.ops.mesh.primitive_cube_add(size=1, location=frog + n * 0.009); fg = bpy.context.object; fg.name = "프로그"; fg.scale = (0.045, 0.012, 0.02)
fg.rotation_euler = Matrix((bdir, n.cross(bdir).normalized(), n)).transposed().to_euler(); fg.data.materials.append(EBONY)
# ── 팔 IK: 손목 목표점
def ik(side, tgt, pole):
    e = bpy.data.objects.new("손목표" + side, None); e.location = tgt; sc.collection.objects.link(e)
    p = bpy.data.objects.new("팔꿈치" + side, None); p.location = pole; sc.collection.objects.link(p)
    c = pb["lowerarm02." + side].constraints.new("IK"); c.target = e; c.chain_count = 4; c.iterations = 200
    c.pole_target = p; c.pole_angle = math.radians(float(opt("--폴각" + side, "-90")))
handL = vp(0.50, -0.055, 0.0)
# 오른손이 활을 쥐게(사용자 2026-12-04 '활을 바로잡기'): 손등뼈 줄(검지→새끼) = 활 방향, 손가락은 활대를 넘어 앞·아래로, 손바닥 안쪽(첫 마디 밑)에 활대가 오게 손목 자리·방향을 정함
B = arm.data.bones; Br = B["wrist.R"].matrix_local.to_3x3(); Bi = Br.inverted()
i1, p1, w0 = B["finger2-1.R"].head_local, B["finger5-1.R"].head_local, B["wrist.R"].head_local
h_r = (Br @ V((0, 1, 0))).normalized(); k_r = (p1 - i1); k_r = (k_r - h_r * k_r.dot(h_r)).normalized(); pn_r = h_r.cross(k_r)
g_r = (i1 + p1) / 2 + h_r * float(opt("--쥠앞", "0.035")) * KB + pn_r * float(opt("--쥠깊이", "0.022")) * KB            # 쉬는 자세에서 활대가 지나갈 자리
kW = bdir; hW = d * 0.85 - n * 0.30; hW = (hW - kW * hW.dot(kW)).normalized(); pnW = hW.cross(kW)
Ml = Matrix((Bi @ k_r, Bi @ h_r, Bi @ pn_r)).transposed(); Mw = Matrix((kW, hW, pnW)).transposed(); Eb = Mw @ Ml.inverted()
grip = frog + n * 0.018 - bdir * 0.01
handR = grip - Eb @ (Bi @ (g_r - w0)) * MW.to_scale()[0]
er = bpy.data.objects.new("오른손방향", None); er.matrix_world = Matrix.Translation(handR) @ Eb.to_4x4(); sc.collection.objects.link(er)
cr = pb["wrist.R"].constraints.new("COPY_ROTATION"); cr.target = er; cr.target_space = "WORLD"; cr.owner_space = "WORLD"
ik("L", handL - d * 0.02, shL + V((0.02, -0.30, -0.60))); ik("R", handR, shR + V(tuple(float(v) for v in opt("--오른팔꿈치", "-0.70,0.05,0.05").split(","))))   # 오른 팔꿈치 방향: 옆으로 벌림(사용자 2026-12-09 '오른팔 너무 오므리지 않게', 예전 -0.35,-0.10,-0.35 는 팔이 몸에 붙음 — 2026-12-10 GLB 작업 때 실수로 되돌아갔던 것 다시 살림)
# ── 고개: 왼쪽으로 돌리고 턱받침 쪽으로 숙임 / 손가락 살짝 오므림
def rot(bn, ax, deg):
    b = pb[bn]; b.rotation_mode = "QUATERNION"; b.rotation_quaternion = Quaternion(ax, math.radians(deg)) @ b.rotation_quaternion
for bn, yaw, tilt, nod in (("neck01", 12, 4, 4), ("neck02", 10, 4, 3), ("head", 10, 6, 5)):
    if bn in pb: rot(bn, (0, 1, 0), float(opt("--고개", "1")) * yaw); rot(bn, (0, 0, 1), -tilt * float(opt("--숙임", "1"))); rot(bn, (1, 0, 0), nod * float(opt("--숙임", "1")))   # --숙임: 턱받침 쪽으로 더 숙임(4번은 목이 길어 고개가 서 보였음, 사용자 2026-12-12 '바이올린 연주법부터 점검')
CURL = {"L": float(opt("--오므림L", "38")), "R": float(opt("--오므림R", "46"))}
for sd_ in "LR":
    for f in range(1, 6):
        for j in range(1, 4):
            bn = f"finger{f}-{j}.{sd_}"
            if bn in pb: rot(bn, (1, 0, 0), CURL[sd_] * (0.5 if f == 1 else 1))
bpy.context.view_layer.update()
print("왼손목", (MW @ pb["wrist.L"].head)[:], "목표", handL[:]); print("오른손목", (MW @ pb["wrist.R"].head)[:], "목표", handR[:])
if abs(KB - 1) > 1e-4:                                                    # 크기 되돌림: 사람은 원래 크기, 새로 만든 것(악기·활·목표점)은 원점 기준으로 같이 키움
    for o in [o for o in bpy.data.objects if o not in PRE and o.parent is None]: o.matrix_world = Matrix.Scale(KB, 4) @ o.matrix_world
    arm.scale = S0; bpy.context.view_layer.update(); MW = arm.matrix_world
# ── 샷
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 0.5
sc.render.film_transparent = False
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 60
c0 = V((0, 0, 1.0))
for nm, loc, en in (("key", (-2, -3, 3), 350), ("fill", (3, -2, 2), 150), ("back", (0, 4, 3), 250)):
    L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "AREA")); L.data.energy = en; L.data.size = 3; L.location = loc
    L.rotation_euler = (c0 - L.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(L)
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "40")); sc.cycles.use_denoising = True
os.makedirs(outdir, exist_ok=True)
def shot(tag, tgt, ang, dist, rx, ry, h=0.0):
    t = math.radians(ang); cam.location = (tgt.x + dist * math.sin(t), tgt.y - dist * math.cos(t), tgt.z + h)
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = rx, ry; sc.render.filepath = f"{outdir}/{name}_{tag}.png"; bpy.ops.render.render(write_still=True)
up = V((0.08, -0.1, neck.z - 0.06))
for tag, ang in [("앞", 0), ("왼앞", 40), ("오른앞", -40), ("왼옆", 90)][:int(opt("--장수", "4"))]: shot("상반신_" + tag, up, ang, 1.55, 800, 800, 0.05)
if int(opt("--장수", "4")) > 0: shot("오른손", frog, -35, 0.75, 800, 800, 0.25)
if "--전신" in a: shot("전신", V((0, 0, 0.85)), 25, 6.0, 900, 1600, 0.2)
if opt("--저장"): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--저장")))
print("끝")
