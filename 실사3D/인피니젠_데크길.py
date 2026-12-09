"""Infinigen 이 만든 자연 장면(fine/scene.blend)에 나무 데크길을 얹는다 (사용자 2026-12-08 '해안길 → 나무 데크길')
Infinigen 에는 길이 없어 따로 지음: 카메라 화면 안에서 앞쪽 땅 → 먼 쪽 땅까지 부드럽게 휘는 길을 잡고,
땅(물 위면 물 높이) 위로 띄워 판자·받침보·기둥·난간을 세움. 판자는 Poly Haven weathered_planks(CC0, 2m 그림)

  .infinigen_venv/bin/python -I 실사3D/인피니젠_데크길.py <fine 폴더> <결과 폴더> [--발밑 1.5] [--밝기 1.25] [--시작 0.5,0.92] [--끝 0.6,0.5] [--휨 0.15] [--폭 1.6] [--물높이 0] [--난간 1]
  시작·끝 = 화면 위치(가로, 세로: 0=왼쪽·위, 1=오른쪽·아래), 휨 = 옆으로 휘는 정도(길이 대비, 음수면 반대쪽)
  결과 폴더 = fine 을 하드링크로 복사 + scene.blend 만 데크를 넣어 새로 저장 → 그대로 Infinigen --task render 의 --input_folder 로
"""
import sys, os, math, random, shutil, argparse
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "..", "models", "polyhaven", "_tex", "weathered_planks")

ap = argparse.ArgumentParser()
ap.add_argument("fine"); ap.add_argument("out")
ap.add_argument("--시작", default="0.5,0.95"); ap.add_argument("--끝", default="0.55,0.5")
ap.add_argument("--휨", type=float, default=0.12); ap.add_argument("--폭", type=float, default=1.6)
ap.add_argument("--물높이", type=float, default=0.0); ap.add_argument("--띄움", type=float, default=0.45)
ap.add_argument("--발밑", type=float, default=0.0, help="0보다 크면 카메라 아래 이 거리(m) 앞에서 시작(--시작 무시)")
ap.add_argument("--밝기", type=float, default=1.25)
ap.add_argument("--난간", type=int, default=1); ap.add_argument("--보기만", action="store_true")
a = ap.parse_args()
random.seed(7)

if not a.보기만:
    if os.path.exists(a.out): shutil.rmtree(a.out)
    shutil.copytree(a.fine, a.out, copy_function=os.link)
    os.remove(os.path.join(a.out, "scene.blend"))
bpy.ops.wm.open_mainfile(filepath=os.path.join(a.fine, "scene.blend"))
sc = bpy.context.scene
cam = sc.camera or next(o for o in bpy.data.objects if o.type == "CAMERA")
sc.camera = cam
dg = bpy.context.evaluated_depsgraph_get()
SKIP = ("water", "liquid", "atmosphere", "cloud", "fog", "camera", "bird", "creature")


def ray(o, d, n=6):
    """땅에 닿는 점 (물·대기·날아다니는 것은 지나침)"""
    for _ in range(n):
        hit, p, nrm, i, ob, m = sc.ray_cast(dg, o, d)
        if not hit: return None
        if any(s in ob.name.lower() for s in SKIP): o = p + d * 0.01; continue
        return p
    return None


def screen_ray(u, v):
    """화면 위치(u,v) → 카메라에서 나가는 방향"""
    fr = cam.data.view_frame(scene=sc)   # 오른쪽위, 오른쪽아래, 왼쪽아래, 왼쪽위 (카메라 좌표)
    top = fr[3].lerp(fr[0], u); bot = fr[2].lerp(fr[1], u); p = top.lerp(bot, v)
    mw = cam.matrix_world
    return mw.translation.copy(), (mw.to_3x3() @ p).normalized()


def ground_at(x, y):
    p = ray(Vector((x, y, 500.0)), Vector((0, 0, -1)), n=12)
    return p.z if p else None


def pick(uv):
    u, v = map(float, uv.split(","))
    o, d = screen_ray(u, v); p = ray(o, d)
    t = (a.물높이 - o.z) / d.z if d.z < 0 else 1e9
    if p is None or p.z < a.물높이:   # 물 밑 바닥이 아니라 물 표면에서 (물만 보이면 물 표면, 너무 멀면 80m)
        p = o + d * max(2, min(t, 80))
    return p


S, E = pick(a.시작), pick(a.끝)
if a.발밑 > 0:   # 카메라 바로 아래(조금 앞)에서 시작 → 화면 아래 끝에서 길이 들어옴
    fw = (cam.matrix_world.to_3x3() @ Vector((0, 0, -1))).to_2d().normalized(); c0 = cam.matrix_world.translation
    S = Vector((c0.x + fw.x * a.발밑, c0.y + fw.y * a.발밑, 0)); g = ground_at(S.x, S.y); S.z = max(g if g is not None else a.물높이, a.물높이)
print("데크 시작", tuple(round(c, 2) for c in S), "끝", tuple(round(c, 2) for c in E), "카메라", tuple(round(c, 2) for c in cam.matrix_world.translation))
L = (E - S).to_2d().length
side = Vector((-(E - S).y, (E - S).x, 0)).normalized()
C = (S + E) / 2 + side * (a.휨 * L)


def bez(t):
    return (1 - t) ** 2 * S + 2 * (1 - t) * t * C + t * t * E


# 길 따라 0.25m 마다 점·방향, 높이 = 판 폭 세 곳의 땅(물이면 물높이) 중 가장 높은 곳 + 띄움 → 매끈하게
N = max(8, int(L / 0.25) * 2)
pts = [bez(i / N) for i in range(N + 1)]
seg = [0.0]
for i in range(1, len(pts)): seg.append(seg[-1] + (pts[i] - pts[i - 1]).to_2d().length)
step = 0.25; n = int(seg[-1] / step)
P, T, Z = [], [], []
j = 0
for k in range(n + 1):
    s = k * step
    while j < len(seg) - 2 and seg[j + 1] < s: j += 1
    f = (s - seg[j]) / max(1e-6, seg[j + 1] - seg[j]); p = pts[j].lerp(pts[j + 1], f)
    t = (pts[j + 1] - pts[j]).to_2d().normalized(); nr = Vector((-t.y, t.x))
    hs = []
    for w in (-a.폭 / 2, 0, a.폭 / 2):
        q = p.to_2d() + nr * w; g = ground_at(q.x, q.y)
        hs.append(max(g if g is not None else a.물높이, a.물높이))
    P.append(p.to_2d()); T.append(t); Z.append(max(hs))
G = list(Z)   # 땅 높이(기둥 바닥용)
# 높이: 앞뒤 2m 안 가장 높은 곳 → 이동 평균 두 번 (울퉁불퉁 없이 완만하게)
W = 8
Z = [max(Z[max(0, i - W):i + W + 1]) + a.띄움 for i in range(len(Z))]
for _ in range(2):
    Z = [sum(Z[max(0, i - W):i + W + 1]) / len(Z[max(0, i - W):i + W + 1]) for i in range(len(Z))]
print(f"데크 길이 {seg[-1]:.1f}m, 판자 높이 {min(Z):.2f}~{max(Z):.2f}m")


def frame(s):
    """길이 s(m) 지점의 위치·앞방향·옆방향·높이"""
    i = min(len(P) - 2, int(s / step)); f = s / step - i
    p = P[i].lerp(P[i + 1], f); t = T[i].lerp(T[i + 1], f).normalized(); z = Z[i] * (1 - f) + Z[i + 1] * f
    g = G[i] * (1 - f) + G[i + 1] * f
    return p, t, Vector((-t.y, t.x)), z, g


# ---- 재질 ----
def wood_mat(name, tint, rough=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; Nn, Ln = nt.nodes, nt.links
    bs = Nn["Principled BSDF"]; uv = Nn.new("ShaderNodeUVMap")
    def img(f, cs):
        t = Nn.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(TEX, f), check_existing=True)
        t.image.colorspace_settings.name = cs; Ln.new(uv.outputs["UV"], t.inputs["Vector"]); return t
    d = img("diff.jpg", "sRGB"); mx = Nn.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
    mx.inputs["Factor"].default_value = 1.0; Ln.new(d.outputs["Color"], mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1)
    Ln.new(mx.outputs[2], bs.inputs["Base Color"])
    r = img("rough.jpg", "Non-Color"); rm = Nn.new("ShaderNodeMath"); rm.operation = "MULTIPLY"; rm.use_clamp = True
    rm.inputs[1].default_value = rough; Ln.new(r.outputs["Color"], rm.inputs[0]); Ln.new(rm.outputs[0], bs.inputs["Roughness"])
    nm = img("nor.jpg", "Non-Color"); nn = Nn.new("ShaderNodeNormalMap"); nn.inputs["Strength"].default_value = 1.0
    Ln.new(nm.outputs["Color"], nn.inputs["Color"]); Ln.new(nn.outputs["Normal"], bs.inputs["Normal"])
    return m


M_DECK = wood_mat("데크_판자", (a.밝기, a.밝기 * 0.9, a.밝기 * 0.8))      # 햇볕에 바랜 밝은 갈색
M_POST = wood_mat("데크_기둥", (a.밝기 * 0.75, a.밝기 * 0.7, a.밝기 * 0.62))


class Mesh:
    def __init__(s): s.v, s.f, s.uv = [], [], []

    def box(s, c, ax, ay, hx, hy, hz, u0=0.0, v0=0.0, uvs=0.5):
        """c 중심, ax·ay 가로 방향(2D 단위), hx·hy·hz 반 크기. 나뭇결(그림 세로)이 ax 방향"""
        b = len(s.v); X = Vector((ax.x, ax.y, 0)); Y = Vector((ay.x, ay.y, 0)); Zv = Vector((0, 0, 1))
        for sz in (-1, 1):
            for sy in (-1, 1):
                for sx in (-1, 1):
                    s.v.append(c + X * hx * sx + Y * hy * sy + Zv * hz * sz)
        idx = lambda sx, sy, sz: b + ((sz > 0) * 4 + (sy > 0) * 2 + (sx > 0))
        faces = [((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), ((-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1)),
                 ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)), ((-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)),
                 ((-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)), ((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1))]
        for fc in faces:
            s.f.append(tuple(idx(*q) for q in fc))
            # 2m 그림: 세로(v) = 나뭇결 = ax 길이, 가로(u) = 판 폭 → 판 하나가 그림의 판자 한 줄쯤
            s.uv.append([(u0 + (q[1] * hy + q[2] * hz) / 2.0 * 1.0, v0 + q[0] * hx / 2.0) for q in fc])

    def make(s, name, mat):
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in s.v], [], s.f); me.update()
        uvl = me.uv_layers.new(name="UVMap")
        for poly, uvs in zip(me.polygons, s.uv):
            for li, uv in zip(poly.loop_indices, uvs): uvl.data[li].uv = uv
        o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(mat); return o


deck, post = Mesh(), Mesh()
H = a.폭 / 2; total = seg[-1]
# 판자: 폭 0.14m, 틈 0.012m, 두께 0.035m — 조금씩 어긋나고 높이·기울기가 아주 살짝 다름(오래된 데크)
s = 0.3
while s < total - 0.3:
    p, t, nr, z, g = frame(s)
    jitter = Vector((t.x, t.y)) * random.uniform(-0.004, 0.004)
    c = Vector(((p + jitter).x, (p + jitter).y, z + random.uniform(-0.004, 0.006)))
    deck.box(c, nr, t, H + random.uniform(-0.02, 0.03), 0.07, 0.0175, u0=random.random(), v0=random.random())
    s += 0.152
# 받침보(양옆 + 가운데, 판자 아래)·기둥(2.4m 마다 양옆, 땅 속 0.4m 까지)·난간
s = 0.3; seglen = 0.6
while s < total - 0.3:
    e = min(total - 0.3, s + seglen); p0, t0, n0, z0, _ = frame(s); p1, t1, n1, z1, _ = frame(e)
    pm = (p0 + p1) / 2; tm = (p1 - p0).normalized(); nm = Vector((-tm.y, tm.x)); zm = (z0 + z1) / 2
    for w in (-H + 0.1, 0, H - 0.1):
        q = pm + nm * w
        post.box(Vector((q.x, q.y, zm - 0.0175 - 0.06)), tm, nm, (e - s) / 2 + 0.01, 0.045, 0.06, u0=random.random())
    s = e
k = 0; s = 0.35
while s <= total - 0.3:
    p, t, nr, z, g = frame(s)
    for sd in (-1, 1):
        q = p + nr * sd * (H + 0.06)
        gz = ground_at(q.x, q.y); gz = max(gz if gz is not None else a.물높이, a.물높이 - 1.5)
        top = z + (1.0 if a.난간 else 0.0)
        bot = min(gz, a.물높이) - 0.4 if gz <= a.물높이 + 0.01 else gz - 0.4
        h = (top - bot) / 2
        post.box(Vector((q.x, q.y, bot + h)), t, nr, 0.05, 0.05, h, u0=random.random())
    k += 1; s += 2.4
if a.난간:
    s = 0.35
    while s < total - 0.3:
        e = min(total - 0.3, s + 2.4); p0, t0, n0, z0, _ = frame(s); p1, t1, n1, z1, _ = frame(e)
        tm = (p1 - p0).normalized(); nm = Vector((-tm.y, tm.x))
        for sd in (-1, 1):
            for hh, th in ((1.0, 0.035), (0.5, 0.025)):     # 손잡이 + 가운데 가로대
                q0 = p0 + n0 * sd * (H + 0.06); q1 = p1 + n1 * sd * (H + 0.06); qm = (q0 + q1) / 2
                post.box(Vector((qm.x, qm.y, (z0 + z1) / 2 + hh)), tm, nm, (q1 - q0).length / 2 + 0.03, 0.04, th, u0=random.random())
        s = e

od = deck.make("나무데크_판자", M_DECK); op = post.make("나무데크_기둥난간", M_POST)
print(f"판자 {len(deck.f)//6}장, 기둥·보·난간 {len(post.f)//6}개")
if a.보기만:
    sys.exit(0)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, "scene.blend"))
print("저장:", os.path.join(a.out, "scene.blend"))
