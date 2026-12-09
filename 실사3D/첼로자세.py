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

# ── 앉는 높이: 엉덩관절이 앉는 판 위 --엉덩이 m 에 오게 인물 전체를 내림
SEAT = float(opt("--의자높이", "0.46")); HIPUP = float(opt("--엉덩이", "0.09"))
hip0 = (W("upperleg01.L") + W("upperleg01.R")) / 2
DZ = SEAT + HIPUP - hip0.z
for o in bpy.data.objects:
    if o.parent is None and o.type in ("ARMATURE", "EMPTY", "MESH"): o.location.z += DZ
upd(); hip = (W("upperleg01.L") + W("upperleg01.R")) / 2
print(f"인물을 {DZ:+.3f}m 내림, 엉덩관절 높이 {hip.z:.3f}")

# ── 몸통: 살짝 앞으로 숙임(참고 그림 옆모습), 고개는 정면·조금 숙임
LEAN = float(opt("--숙임", "6"))
for bn, k in (("spine05", 0.25), ("spine04", 0.25), ("spine03", 0.25), ("spine02", 0.25)):
    if bn in pb: rot(bn, (1, 0, 0), LEAN * k)
for bn, k in (("neck01", 0.5), ("head", 0.5)):
    if bn in pb: rot(bn, (1, 0, 0), float(opt("--고개숙임", "4")) * k)
upd()

# ── IK: 목표점 + 굽는 쪽 목표(폴). 폴 각은 후보 중 관절이 폴에 가장 가까운 것
def ik(chain_end, chain, tgt, pole, mid, tag):
    e = bpy.data.objects.new("목표" + tag, None); e.location = tgt; sc.collection.objects.link(e)
    p = bpy.data.objects.new("폴" + tag, None); p.location = pole; sc.collection.objects.link(p)
    c = pb[chain_end].constraints.new("IK"); c.target = e; c.chain_count = chain; c.iterations = 300; c.pole_target = p
    best = None
    for ang in range(-180, 180, 15):
        c.pole_angle = math.radians(ang); upd()
        d = (W(mid) - pole).length
        if best is None or d < best[0]: best = (d, ang)
    c.pole_angle = math.radians(best[1]); upd()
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

# 팔: 왼손목 = 첼로 목 자리(턱 높이, 얼굴 왼쪽 앞), 팔꿈치 옆으로 들림 / 오른손목 = 활 자리(무릎 위, 앞), 팔꿈치 옆·아래
chin = W("head") + V((0, -0.08, -0.06))
HL = fv("--왼손", f"{0.20:.3f},{chin.y - 0.10:.3f},{chin.z + 0.0:.3f}")
HR = fv("--오른손", f"{-0.24:.3f},{-0.34:.3f},{hip.z + 0.22:.3f}")
ik("lowerarm02.L", 4, HL, W("upperarm01.L") + V((0.45, 0.0, 0.02)), "lowerarm01.L", "왼팔")
ik("lowerarm02.R", 4, HR, W("upperarm01.R") + V((-0.45, 0.05, -0.25)), "lowerarm01.R", "오른팔")
# 손가락: 왼손은 줄을 누르듯 둥글게, 오른손은 활을 쥐듯
CURL = {"L": float(opt("--오므림L", "45")), "R": float(opt("--오므림R", "40"))}
for sd_ in "LR":
    for f in range(1, 6):
        for j in range(1, 4):
            bn = f"finger{f}-{j}.{sd_}"
            if bn in pb: rot(bn, (1, 0, 0), CURL[sd_] * (0.4 if f == 1 else 1))
upd()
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
    box("의자등기둥", V((x_, SB - 0.01, SEAT + 0.25)), (0.025, 0.025, 0.50))
box("의자등받이", V((0, SB - 0.01, SEAT + 0.38)), (0.44, 0.025, 0.20))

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
for tag, loc in (("왼옆", (4, -0.15, 0.85)), ("앞", (0, -4, 0.85)), ("오른옆", (-4, -0.15, 0.85))):
    cam.location = loc; cam.rotation_euler = (V((loc[0] * 0.0, -0.15 if tag != "앞" else -0.15, 0.85)) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    f = os.path.abspath(f"{outdir}/{name}_{tag}.png"); sc.render.filepath = f; bpy.ops.render.render(write_still=True); files.append(f)
try:   # 세 장 + 참고 그림을 한 장으로
    import numpy as np
    ims = [bpy.data.images.load(f) for f in files]
    H_, W_ = 760, 620; out = np.ones((H_, W_ * 3, 4), np.float32)
    for k, im in enumerate(ims):
        px = np.array(im.pixels[:], np.float32).reshape(H_, W_, 4); out[:, k * W_:(k + 1) * W_] = px
    oi = bpy.data.images.new("모음", W_ * 3, H_); oi.pixels = out.ravel(); oi.filepath_raw = os.path.abspath(f"{outdir}/{name}_세방향.png"); oi.file_format = "PNG"; oi.save()
except Exception as ex:
    print("모음 실패", ex)
if opt("--저장"): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--저장")))
print("끝")
