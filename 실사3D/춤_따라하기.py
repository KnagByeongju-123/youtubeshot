"""춤 영상의 자세(실사3D/춤_자세읽기.py 결과)를 GLB 인물이 따라 춤추는 영상 프레임으로 (블렌더 Cycles, 그래픽카드 없이) — 사용자 2026-11-29 '아나운서4가 인도 춤을 따라하는 작은 영상'
   뼈마다 관절→다음 관절 방향을 영상 사람의 같은 관절 방향으로 맞춤: 골반(엉덩이 선·몸 위쪽), 등·가슴(어깨 선 비틀림), 목·머리(귀 가운데·코 방향 — 고개 돌림·끄덕임),
   위팔·아래팔·손(검지·새끼 뿌리로 손바닥 돌림), 허벅지·정강이·발. 낮은 발이 늘 바닥에 닿게 높이를 맞추고, 좌우 이동은 영상 속 골반 자리로.
   사용: .bpy_venv/bin/python -I 실사3D/춤_따라하기.py <인물.glb> <자세.json> <프레임폴더> [--크기 360x640] [--샘플 6] [--시작장 0] [--끝장 -1] [--키 1.62]
         [--장소 kloofendal_48d_partly_cloudy_puresky] [--거리 3.6] [--미리보기 <장>] [--부드럽게 5] [--카메라각 0(90=옆)]
   → ffmpeg -framerate 24 -i <폴더>/f%04d.png -c:v libx264 -pix_fmt yuv420p 결과.mp4"""
import bpy, sys, os, json, math, mathutils, numpy as np
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
glb, posef, folder = a[0], a[1], a[2]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
W_, H_ = (int(x) for x in opt("--크기", "360x640").split("x")); SPP = int(opt("--샘플", "6")); HEIGHT = float(opt("--키", "1.62"))
PLACE = opt("--장소", "kloofendal_48d_partly_cloudy_puresky"); DIST = float(opt("--거리", "3.6")); SMOOTH = int(opt("--부드럽게", "5"))
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); HD = os.path.join(ROOT, "models", "polyhaven", "_hdri")
# ── 자세 읽기: 30fps → 24fps, 빈 장은 앞뒤로 채우고, 시간으로 부드럽게 ──
J = json.load(open(posef)); fps = J["fps"]; fr = J["frames"]
NOSEV = float(opt("--코보임", "0.15"))   # 얼굴(코)이 거의 안 보이는 장은 자세를 잘못 읽어 몸이 고꾸라졌음 → 빈 장으로 보고 앞뒤 장 사이를 이어 붙임
bad = lambda f: f["world"] is None or f["img"][0][2] < NOSEV
Wd = np.array([[[np.nan] * 3] * 33 if bad(f) else f["world"] for f in fr], float)
IM = np.array([[[np.nan] * 3] * 33 if bad(f) else f["img"] for f in fr], float)
print("빈 장(못 찾음·얼굴 가림):", sum(bad(f) for f in fr))
for arr in (Wd, IM):
    for j_ in range(33):
        for c in range(arr.shape[2]):
            x = arr[:, j_, c]; ok = ~np.isnan(x)
            if ok.any(): arr[:, j_, c] = np.interp(np.arange(len(x)), np.where(ok)[0], x[ok])
def smooth(arr, k):
    if k <= 1: return arr
    ker = np.ones(k) / k; out = arr.copy(); pad = k // 2
    for j_ in range(arr.shape[1]):
        for c in range(arr.shape[2]):
            out[:, j_, c] = np.convolve(np.pad(arr[:, j_, c], pad, mode="edge"), ker, "valid")[:len(arr)]
    return out
Wd = smooth(Wd, SMOOTH); IM = smooth(IM, SMOOTH)
dur = len(fr) / fps; N = int(dur * 24)
# 팔다리 방향은 그림(2D)에서 좌우·위아래를 그대로 쓰고, 앞뒤 깊이는 3D 읽기 값을 줄여서(--깊이 0.4) 씀
#   — 3D 읽기가 깊이를 크게 잡아 쪼그려 앉기에서 무릎이 옆이 아니라 카메라 쪽으로 굽었음 (사용자 2026-11-29 '무릎 굽히는 위치가 맞지 않음')
#   그림 픽셀 → 미터 비율은 장마다 몸 여러 마디의 (그림 길이 ÷ 3D 읽기의 앞에서 본 길이) 가운데 값
IW, IH = (float(x) for x in opt("--영상크기", "528x1138").split("x")); DZ = float(opt("--깊이", "1"))
PX = np.stack([IM[:, :, 0] * IW, IM[:, :, 1] * IH], -1)                     # 그림 점 (픽셀)
SEG = [(11, 12), (23, 24), (11, 23), (12, 24), (11, 13), (12, 14), (23, 25), (24, 26), (25, 27), (26, 28)]
def px_per_m(i):
    p = at(PX, i); w_ = at(Wd, i)
    r = [np.linalg.norm(p[b_] - p[a_]) / np.linalg.norm(w_[b_][:2] - w_[a_][:2]) for a_, b_ in SEG if np.linalg.norm(w_[b_][:2] - w_[a_][:2]) > 0.08]
    return float(np.median(r)) if r else 300.0
WLEN = {}
def limb_dir(i, a_, b_):
    """좌우·위아래 = 그림 그대로(미터로), 앞뒤 = 마디 길이에서 그림에 보이는 길이를 뺀 나머지 (화면에 짧게 보이면 그만큼 앞뒤로 나와 있음, 앞/뒤는 3D 읽기 부호)"""
    if (a_, b_) not in WLEN: WLEN[(a_, b_)] = float(np.nanmedian(np.linalg.norm(Wd[:, b_] - Wd[:, a_], axis=1)))
    p = at(PX, i); w_ = at(Wd, i); d2 = (p[b_] - p[a_]) / px_per_m(i); wz = w_[b_][2] - w_[a_][2]
    dz = math.sqrt(max(WLEN[(a_, b_)] ** 2 - float(d2 @ d2), 0.0)) * (1 if wz >= 0 else -1)
    dz = DZ * dz + (1 - DZ) * wz if DZ < 1 else dz
    return mathutils.Vector((d2[0], dz, -d2[1]))
def at(arr, i):      # 24fps i 번째 장의 값 (선형 보간)
    s = i / 24 * fps; k = int(min(s, len(arr) - 2)); u = s - k; return arr[k] * (1 - u) + arr[k + 1] * u
def V(p): return mathutils.Vector((p[0], p[2], -p[1]))     # MediaPipe (x 오른쪽, y 아래, z 카메라에서 멀어짐) → 블렌더 (x, y 앞뒤, z 위)
# ── 장면 ──
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W_, H_; sc.view_settings.view_transform = "Standard"
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
out_ = nt.nodes.new("ShaderNodeOutputWorld"); lp = nt.nodes.new("ShaderNodeLightPath"); mix = nt.nodes.new("ShaderNodeMixShader")
bc = nt.nodes.new("ShaderNodeBackground"); bl = nt.nodes.new("ShaderNodeBackground"); bl.inputs["Strength"].default_value = 0.5
ec = nt.nodes.new("ShaderNodeTexEnvironment"); ec.image = bpy.data.images.load(os.path.join(HD, f"{PLACE}.jpg"))
el = nt.nodes.new("ShaderNodeTexEnvironment"); el.image = bpy.data.images.load(os.path.join(HD, f"{PLACE}_1k.hdr"))
nt.links.new(ec.outputs[0], bc.inputs[0]); nt.links.new(el.outputs[0], bl.inputs[0])
nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0]); nt.links.new(bl.outputs[0], mix.inputs[1]); nt.links.new(bc.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out_.inputs[0])
bpy.ops.import_scene.gltf(filepath=os.path.abspath(glb))
objs = list(sc.objects); arm = next(o for o in objs if o.type == "ARMATURE")
# 피부 실감: 여자아나운서1·4 는 항상 적용(사용자 결정 2026-12-01 '메인에 피부실감 아나운서1,4 에 항상 적용', 끄는 옵션 없음) — 다른 모델은 피부실감.py 의 AUTO_MODELS 밖이라 원래 피부 — 실사3D/피부실감.py
_ns = {}; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "피부실감.py"), encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], _ns)
_ns["apply_all"](os.path.abspath(glb), mats={m for o in objs if o.type == "MESH" for m in o.data.materials if m})
for o in objs:
    if o.name.startswith("Icosphere"): o.hide_render = True
roots = [o for o in objs if o.parent is None]
bpy.context.view_layer.update()
zs = [(o.matrix_world @ mathutils.Vector(c)).z for o in objs if o.type == "MESH" for c in o.bound_box]
s_ = HEIGHT / (max(zs) - min(zs)); zmin = min(zs)
for r in roots: r.scale = r.scale * s_; r.location = r.location * s_
bpy.context.view_layer.update()
zs = [(o.matrix_world @ mathutils.Vector(c)).z for o in objs if o.type == "MESH" for c in o.bound_box]
for r in roots: r.location.z -= min(zs)
bpy.context.view_layer.update()
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0)); fl = bpy.context.object; fl.is_shadow_catcher = True
key = bpy.data.objects.new("key", bpy.data.lights.new("key", "AREA")); key.data.energy = 120; key.data.size = 2.0; sc.collection.objects.link(key)
key.location = (-1.6, -2.4, 2.6); key.rotation_euler = (mathutils.Vector((0, 0, 1.1)) - key.location).to_track_quat("-Z", "Y").to_euler()
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
# ── 뼈 ──
PB = arm.pose.bones; MW = arm.matrix_world.copy(); M3 = MW.to_3x3(); M3i = M3.inverted(); MWi = MW.inverted()
for b in PB: b.rotation_mode = "QUATERNION"
base = {b.name: b.matrix_basis.copy() for b in PB}
def Wh(n): return MW @ PB[n].head
def rot_world(name, q):
    pb = PB[name]; R_ = (M3i @ q.to_matrix() @ M3).to_4x4()
    T1 = mathutils.Matrix.Translation(pb.head); T0 = mathutils.Matrix.Translation(-pb.head)
    pb.matrix = T1 @ R_ @ T0 @ pb.matrix; bpy.context.view_layer.update()
def aim(name, child_world, target_dir, k=1.0):
    cur = (child_world() - Wh(name)).normalized(); q = cur.rotation_difference(target_dir.normalized())
    if k < 1: q = mathutils.Quaternion().slerp(q, k)
    rot_world(name, q)
def twist(name, axis_world, cur_vec, tgt_vec, k=1.0):     # 축 둘레로 돌려 cur_vec 를 tgt_vec 쪽으로 (둘 다 축에 수직으로 눌러서)
    ax = axis_world.normalized(); c = cur_vec - ax * cur_vec.dot(ax); t = tgt_vec - ax * tgt_vec.dot(ax)
    if c.length < 1e-6 or t.length < 1e-6: return
    ang = math.atan2(ax.dot(c.normalized().cross(t.normalized())), c.normalized().dot(t.normalized()))
    rot_world(name, mathutils.Quaternion(ax, ang * k))
SHRUG = float(opt("--어깨들기", "0.7")); LEAN = float(opt("--최대숙임", "40"))
def shrug(sd, d):
    """야외_오르빗.py 와 같은 어깨 들기: 팔이 곧게 아래에서 40° 를 넘어 든 만큼 × SHRUG 로 어깨 뼈를 팔 쪽으로 (몸 기준 아래 방향)"""
    if f"Shoulder.{sd}" not in PB: return
    down = (Wh("Hips") - Wh("Neck")).normalized(); d = d.normalized(); elev = down.angle(d)
    amt = max(0.0, elev - math.radians(40)) * SHRUG; ax = down.cross(d)
    if amt < 1e-4 or ax.length < 1e-6: return
    rot_world(f"Shoulder.{sd}", mathutils.Quaternion(ax.normalized(), amt))
def frame_rot(x_cur, up_cur, x_tgt, up_tgt):
    def basis(xv, uv):
        xv = xv.normalized(); uv = (uv - xv * uv.dot(xv)).normalized(); return mathutils.Matrix((xv, uv, xv.cross(uv))).transposed()
    return (basis(x_tgt, up_tgt) @ basis(x_cur, up_cur).transposed()).to_quaternion()
HFWD = {}
for n in ("Head",):
    HFWD[n] = PB[n].matrix.to_3x3().inverted() @ (M3i @ mathutils.Vector((0, -1, 0)))     # 머리 앞(-y)을 뼈 안 방향으로 기억
FOOTF = {sd: PB[f"Foot.{sd}"].matrix.to_3x3().inverted() @ (M3i @ mathutils.Vector((0, -1, 0))) for sd in "LR"}
rest_ank = min(Wh("Foot.L").z, Wh("Foot.R").z)
hip0 = (IM[:, 23, :2] + IM[:, 24, :2]).mean(0) / 2
def pose(i):
    for b in PB: b.matrix_basis = base[b.name]
    bpy.context.view_layer.update()
    P = at(Wd, i); I_ = at(IM, i); L = lambda k: V(P[k])
    hipm = (L(23) + L(24)) / 2; shm = (L(11) + L(12)) / 2
    # 몸통 기울기 상한: 얼굴이 가려진 장면에서 자세 읽기가 몸을 앞으로 크게 접힌 것으로 잘못 읽었음(쪼그려 앉기인데 고꾸라짐) → 수직에서 LEAN° 까지만
    upv = shm - hipm; vz = mathutils.Vector((0, 0, 1)); ang = upv.angle(vz) if upv.length > 1e-6 else 0
    if ang > math.radians(LEAN):
        axr = vz.cross(upv).normalized(); upv = mathutils.Quaternion(axr, math.radians(LEAN)) @ vz * upv.length; shm = hipm + upv
    # 골반: 엉덩이 선 + 몸 위쪽
    rot_world("Hips", frame_rot(Wh("UpperLeg.L") - Wh("UpperLeg.R"), Wh("Chest") - Wh("Hips"), L(23) - L(24), shm - hipm))
    up = shm - hipm
    aim("Spine", lambda: Wh("Chest"), up, 0.5); aim("Chest", lambda: Wh("Neck"), up)
    twist("Chest", up, Wh("UpperArm.L") - Wh("UpperArm.R"), L(11) - L(12))
    # 목·머리: 귀 가운데 쪽으로 목, 코 방향으로 머리
    earm = (L(7) + L(8)) / 2
    aim("Neck", lambda: Wh("Head"), earm - shm, 0.8)
    hm3 = M3 @ PB["Head"].matrix.to_3x3(); fcur = hm3 @ HFWD["Head"]
    ftgt = L(0) - earm; ftgt.z *= 0.6                       # 코가 귀보다 앞 (위아래 끄덕임은 조금만)
    q = fcur.rotation_difference(ftgt.normalized()); rot_world("Head", mathutils.Quaternion().slerp(q, 0.8))
    twist("Head", ftgt, (M3 @ PB["Head"].matrix.to_3x3()) @ (PB["Head"].matrix.to_3x3().inverted() @ (M3i @ mathutils.Vector((1, 0, 0)))), L(7) - L(8), 0.6)
    # 팔
    for sd, (s, e, wr, ix, pk) in (("L", (11, 13, 15, 19, 17)), ("R", (12, 14, 16, 20, 18))):
        shrug(sd, limb_dir(i, s, e))      # 팔을 들면 어깨 뼈도 같이 (재킷 어깨 끝이 팔보다 솟아 보였음, 사용자 2026-11-29 '어깨와 팔 위치 체크')
        aim(f"UpperArm.{sd}", lambda sd=sd: Wh(f"ForeArm.{sd}"), limb_dir(i, s, e))
        aim(f"ForeArm.{sd}", lambda sd=sd: Wh(f"Hand.{sd}"), limb_dir(i, e, wr))
        aim(f"Hand.{sd}", lambda sd=sd: (Wh(f"Index1.{sd}") + Wh(f"Little1.{sd}")) / 2, (L(ix) + L(pk)) / 2 - L(wr), 0.8)
        twist(f"Hand.{sd}", (Wh(f"Index1.{sd}") + Wh(f"Little1.{sd}")) / 2 - Wh(f"Hand.{sd}"), Wh(f"Index1.{sd}") - Wh(f"Little1.{sd}"), L(ix) - L(pk), 0.7)
    # 다리
    for sd, (h, k, an, he, ft) in (("L", (23, 25, 27, 29, 31)), ("R", (24, 26, 28, 30, 32))):
        aim(f"UpperLeg.{sd}", lambda sd=sd: Wh(f"LowerLeg.{sd}"), limb_dir(i, h, k))
        aim(f"LowerLeg.{sd}", lambda sd=sd: Wh(f"Foot.{sd}"), limb_dir(i, k, an))
        fcur = M3 @ PB[f"Foot.{sd}"].matrix.to_3x3() @ FOOTF[sd]; q = fcur.rotation_difference((L(ft) - L(he)).normalized())
        rot_world(f"Foot.{sd}", mathutils.Quaternion().slerp(q, 0.7))
    # 자리: 낮은 발목이 처음 높이(바닥) · 좌우는 영상 속 골반 자리
    pxh = (I_[[27, 28], 1].mean() - I_[0, 1]) * 1138 * 1.12; mpp = HEIGHT / max(pxh, 1)
    dx = ((I_[23, 0] + I_[24, 0]) / 2 - hip0[0]) * 528 * mpp
    low = min(Wh("Foot.L").z, Wh("Foot.R").z)
    hp = PB["Hips"]; hp.matrix = mathutils.Matrix.Translation(M3i @ mathutils.Vector((dx, 0, rest_ank - low))) @ hp.matrix
    bpy.context.view_layer.update()
    for nm in [n for n in ("Index", "Middle", "Ring", "Little") ]:      # 손가락 살짝 굽힘(힘 뺀 손)
        for sd in "LR":
            for k_ in (1, 2):
                pb = PB.get(f"{nm}{k_}.{sd}")
                if pb is not None: pb.rotation_quaternion = pb.rotation_quaternion @ mathutils.Quaternion((1, 0, 0), 0.12)
    if os.environ.get("DBG"):
        for sd, (h, k, an) in (("L", (23, 25, 27)), ("R", (24, 26, 28))):
            print("DBG", sd, "목표", tuple(round(v, 2) for v in limb_dir(i, h, k).normalized()), tuple(round(v, 2) for v in limb_dir(i, k, an).normalized()),
                  "실제", tuple(round(v, 2) for v in (Wh(f"LowerLeg.{sd}") - Wh(f"UpperLeg.{sd}")).normalized()), tuple(round(v, 2) for v in (Wh(f"Foot.{sd}") - Wh(f"LowerLeg.{sd}")).normalized()))
    _ca = math.radians(float(opt("--카메라각", "0")))     # 옆에서 보기(90 = 인물 왼쪽에서)
    cam.location = (dx * 0.5 + DIST * math.sin(_ca), -DIST * math.cos(_ca), 0.95); cam.rotation_euler = (mathutils.Vector((dx * 0.5, 0, 0.88)) - cam.location).to_track_quat("-Z", "Y").to_euler()
os.makedirs(folder, exist_ok=True)
frames = [int(x) for x in opt("--장들", "").split(",")] if "--장들" in a else [int(opt("--미리보기", 0))] if "--미리보기" in a else range(int(opt("--시작장", "0")), N if int(opt("--끝장", "-1")) < 0 else int(opt("--끝장", "-1")))
for i in frames:
    pose(i); sc.render.filepath = os.path.join(os.path.abspath(folder), f"f{i:04d}.png"); bpy.ops.render.render(write_still=True)
print("찍음", len(list(frames)), "장 /", N, "→", folder)
