# TripoSR 로 만든 물고기·고래 OBJ 에 척추 뼈를 넣어 헤엄치게 하고 물속 장면으로 찍음 (시험 영상)
# 사용: .bpy_venv/bin/python -I 실사3D/생물헤엄.py <mesh.obj> <texture.png> <결과폴더> [--초 5] [--크기 640x360] [--샘플 24]
#   [--물결 위아래|옆으로] (고래·돌고래 = 위아래, 물고기·상어 = 옆으로) [--돌림 -90] [--머리 -x|+x]
# 결과: <결과폴더>/f_0001.png … → ffmpeg 로 헤엄.mp4
import sys, os, math, random, argparse
import bpy, mathutils
from mathutils import Vector, Matrix, Quaternion

ap = argparse.ArgumentParser()
ap.add_argument("obj"); ap.add_argument("tex"); ap.add_argument("out")
ap.add_argument("--초", type=float, default=5); ap.add_argument("--크기", default="640x360")
ap.add_argument("--샘플", type=int, default=24); ap.add_argument("--물결", default="위아래")
ap.add_argument("--돌림", type=float, default=-90, help="TripoSR 은 사진 정면이 +X → -90 이면 옆모습 사진의 머리가 -X")
ap.add_argument("--머리", default="-x", help="돌린 뒤 머리가 있는 쪽")
ap.add_argument("--마디", type=int, default=10); ap.add_argument("--빠르기", type=float, default=0.45, help="꼬리 젓기 (초당 번)")
ap.add_argument("--지느러미", type=float, default=18, help="가슴지느러미 젓는 크기(도), 0 이면 안 움직임")
ap.add_argument("--지느러미확인", default="", help="지느러미로 찾은 곳을 빨갛게 칠한 그림 경로(확인용, 그리고 끝)")
ap.add_argument("--시작장", type=int, default=0); ap.add_argument("--끝장", type=int, default=0)
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
FPS = 24; NF = int(a.초 * FPS); W, H = map(int, a.크기.split("x"))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"   # 앞으로 가는 빠르기가 일정하게
sc = bpy.context.scene
bpy.ops.wm.obj_import(filepath=os.path.abspath(a.obj), forward_axis="Y", up_axis="Z")
body = [o for o in sc.objects if o.type == "MESH"][0]
body.rotation_euler.z = math.radians(a.돌림)
if a.머리 == "+x": body.rotation_euler.z += math.pi       # 머리를 -X 로 맞춤
bpy.context.view_layer.update()
# 길이 4m(장면 단위)로, 가운데를 원점에 — 변형을 굳혀 뼈 계산을 쉽게
bb = [body.matrix_world @ Vector(c) for c in body.bound_box]
mn = Vector([min(p[i] for p in bb) for i in range(3)]); mx = Vector([max(p[i] for p in bb) for i in range(3)])
L = 4.0; s = L / (mx.x - mn.x); ctr = (mn + mx) / 2
body.data.transform(Matrix.Translation(-ctr * s) @ Matrix.Scale(s, 4) @ body.matrix_world)
body.matrix_world = Matrix.Identity(4)
for p in body.data.polygons: p.use_smooth = True
vs = body.data.vertices
zc = sum(v.co.z for v in vs) / len(vs)

# 재질
m = bpy.data.materials.new("몸"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
b.inputs["Roughness"].default_value = 0.4
t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.abspath(a.tex))
nt.links.new(t.outputs[0], b.inputs["Base Color"])
body.data.materials.clear(); body.data.materials.append(m)

# 가슴지느러미 찾기: 앞쪽 12~58% 구간에서 몸통 굵기(그 자리 중간값)보다 1.22배 넘게 바깥으로 나온 곳 (등 위쪽은 뺌)
NB = 40
def bin_of(x): return max(0, min(NB - 1, int((x + L / 2) / L * NB)))
rr = [math.hypot(v.co.y, v.co.z - zc) for v in vs]
by = [[] for _ in range(NB)]
for v, r in zip(vs, rr): by[bin_of(v.co.x)].append(r)
rad = [sorted(b)[len(b) // 2] if len(b) > 20 else 1.0 for b in by]
finw = {}      # 점 번호 → (쪽 -1|+1, 무게)
for v, r in zip(vs, rr):
    u = (v.co.x + L / 2) / L; rb = rad[bin_of(v.co.x)]; ratio = r / max(rb, 1e-3)
    if 0.12 < u < 0.58 and v.co.z < zc + 0.25 * rb and ratio > 1.08:
        w = min(1.0, (ratio - 1.08) / 0.22)
        finw[v.index] = (1 if v.co.y > 0 else -1, w)
fins = {}
for side in (-1, 1):
    ids = [i for i, (sd, w) in finw.items() if sd == side]
    if len(ids) < 50: continue
    root_ids = [i for i in ids if finw[i][1] < 0.35] or ids
    root = sum((vs[i].co for i in root_ids), Vector()) / len(root_ids)
    tip = max((vs[i].co for i in ids if finw[i][1] >= 1.0), key=lambda c: (c - root).length, default=None)
    if tip is None or (tip - root).length < 0.2: continue
    fins[side] = (root.copy(), tip.copy())
    # 뿌리→끝 선에서 먼 점(턱·배 주름이 잘못 잡힌 것)은 뺌
    d = tip - root; ln = d.length; d.normalize()
    for i in ids:
        c = vs[i].co - root; t_ = c.dot(d); off = (c - d * t_).length
        if t_ < -0.12 * ln or t_ > 1.1 * ln or off > 0.3 * ln: finw.pop(i)
print("가슴지느러미:", {("오른" if k > 0 else "왼"): len([1 for sd, w in finw.values() if sd == k]) for k in fins})
if a.지느러미확인:
    ca = body.data.color_attributes.new("확인", "FLOAT_COLOR", "POINT")
    for v in vs:
        sd_w = finw.get(v.index); w = sd_w[1] if sd_w and sd_w[0] in fins else 0
        ca.data[v.index].color = (0.6 + 0.4 * w, 0.6 - 0.5 * w, 0.6 - 0.5 * w, 1)
    vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "확인"; nt.links.new(vc.outputs[0], b.inputs["Base Color"])

# 척추: 머리(-L/2) → 꼬리(+L/2) 를 마디로 나눈 뼈 사슬
N = a.마디
arm = bpy.data.armatures.new("척추"); rig = bpy.data.objects.new("척추", arm); sc.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
xs = [-L / 2 + L * i / N for i in range(N + 1)]
prev = None
for i in range(N):
    e = arm.edit_bones.new(f"b{i}"); e.head = (xs[i], 0, zc); e.tail = (xs[i + 1], 0, zc); e.roll = 0
    if prev: e.parent = prev; e.use_connect = True
    prev = e
seg = L / N
for side, (root, tip) in fins.items():
    e = arm.edit_bones.new(f"fin{side:+d}"); e.head = root; e.tail = tip
    e.parent = arm.edit_bones[f"b{max(0, min(N - 1, int((root.x + L / 2) / seg)))}"]
bpy.ops.object.mode_set(mode="OBJECT")
# 무게: 점의 x 위치로 가까운 두 마디에 나눔 (가슴지느러미도 몸통 마디를 따라감)
groups = [body.vertex_groups.new(name=f"b{i}") for i in range(N)]
for v in vs:
    f = (v.co.x + L / 2) / seg - 0.5          # 마디 가운데 기준
    i0 = max(0, min(N - 1, math.floor(f))); i1 = min(N - 1, i0 + 1); w1 = min(1, max(0, f - i0))
    sd_w = finw.get(v.index); wf = sd_w[1] if sd_w and sd_w[0] in fins and a.지느러미 > 0 else 0
    groups[i0].add([v.index], (1 - w1) * (1 - wf), "REPLACE")
    if i1 != i0: groups[i1].add([v.index], w1 * (1 - wf), "ADD")
    if wf > 0:
        g = body.vertex_groups.get(f"fin{sd_w[0]:+d}") or body.vertex_groups.new(name=f"fin{sd_w[0]:+d}")
        g.add([v.index], wf, "REPLACE")
mod = body.modifiers.new("뼈", "ARMATURE"); mod.object = rig
body.parent = rig

# 헤엄: 머리 쪽은 살짝, 꼬리로 갈수록 크게, 물결이 꼬리 쪽으로 흘러감
sc.frame_start, sc.frame_end, sc.render.fps = 1, NF, FPS
axis = 0 if a.물결 == "위아래" else 2          # 뼈의 X 축 = 위아래로 굽힘, Z 축 = 옆으로
spine = [rig.pose.bones[f"b{i}"] for i in range(N)]
for pb in spine: pb.rotation_mode = "XYZ"
finpb = {sd: rig.pose.bones[f"fin{sd:+d}"] for sd in fins}
for sd, pb in finpb.items(): pb.rotation_mode = "QUATERNION"
def world_axis_in_bone(pb, ax):   # 세상 축을 그 뼈의 쉬는 자세 축으로
    return (pb.bone.matrix_local.to_3x3().inverted() @ Vector(ax)).normalized()
for fr in range(1, NF + 1):
    tt = (fr - 1) / FPS
    for sd, pb in finpb.items():
        ph = 2 * math.pi * a.빠르기 * 0.7 * tt
        flap = math.radians(a.지느러미) * math.sin(ph) * sd          # 양쪽이 함께 위로·아래로
        sweep = math.radians(a.지느러미 * 0.4) * math.sin(ph - 1.2)   # 앞뒤로 살짝(노 젓듯)
        q = Quaternion(world_axis_in_bone(pb, (1, 0, 0)), flap) @ Quaternion(world_axis_in_bone(pb, (0, 0, 1)), sweep * sd)
        pb.rotation_quaternion = q; pb.keyframe_insert("rotation_quaternion", frame=fr)
    for i, pb in enumerate(spine):
        u = i / (N - 1)
        amp = math.radians(1.2 + 9 * u ** 2)
        ang = amp * math.sin(2 * math.pi * a.빠르기 * tt - 1.3 * i * (6 / N))
        r = [0, 0, 0]; r[axis] = ang; pb.rotation_euler = r
        pb.keyframe_insert("rotation_euler", frame=fr)
# 앞으로 나아감(머리 쪽 = -X) + 몸 전체가 아주 천천히 오르내림
speed = 0.9   # 초당 m
for fr in (1, NF):
    tt = (fr - 1) / FPS
    rig.location = (-speed * tt, 0, 0); rig.keyframe_insert("location", frame=fr)
for fc in rig.animation_data.action.fcurves if hasattr(rig.animation_data.action, "fcurves") else []:
    for k in fc.keyframe_points: k.interpolation = "LINEAR"
for fr in range(1, NF + 1, 12):
    tt = (fr - 1) / FPS
    rig.rotation_euler = (0, math.radians(2.5 * math.sin(2 * math.pi * 0.12 * tt)), 0); rig.keyframe_insert("rotation_euler", frame=fr)

# 물속: 짙은 푸른 배경 + 물 위에서 내리는 빛 + 떠다니는 티끌(앞으로 나아가는 느낌)
w = bpy.data.worlds.new("물"); sc.world = w; w.use_nodes = True
wn = w.node_tree.nodes; bg = wn["Background"]
grad = wn.new("ShaderNodeTexGradient"); grad.gradient_type = "LINEAR"
co = wn.new("ShaderNodeTexCoord"); mp = wn.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, math.radians(-90), 0)
ramp = wn.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (0.05, 0.25, 0.42, 1); ramp.color_ramp.elements[1].color = (0.004, 0.03, 0.07, 1)   # 위(수면) 밝게, 아래 깊게
w.node_tree.links.new(co.outputs["Generated"], mp.inputs[0]); w.node_tree.links.new(mp.outputs[0], grad.inputs[0])
w.node_tree.links.new(grad.outputs[0], ramp.inputs[0]); w.node_tree.links.new(ramp.outputs[0], bg.inputs[0])
bg.inputs[1].default_value = 0.8
sun = bpy.data.lights.new("햇빛", "SUN"); sun.energy = 2.2; sun.color = (0.75, 0.9, 1.0); sun.angle = math.radians(8)
so = bpy.data.objects.new("햇빛", sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(15), math.radians(-10), 0)
fill = bpy.data.lights.new("아래빛", "AREA"); fill.energy = 120; fill.size = 8; fill.color = (0.3, 0.6, 0.8)
fo = bpy.data.objects.new("아래빛", fill); sc.collection.objects.link(fo); fo.location = (0, 0, -5); fo.rotation_euler = (math.pi, 0, 0)

random.seed(3)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.012); dust = bpy.context.object; dust.name = "티끌"
dm = bpy.data.materials.new("티끌"); dm.use_nodes = True
dn = dm.node_tree.nodes; dn.remove(dn["Principled BSDF"]); em = dn.new("ShaderNodeEmission"); em.inputs[0].default_value = (0.75, 0.9, 1.0, 1); em.inputs[1].default_value = 0.45   # 별처럼 보이지 않게 흐리게
dm.node_tree.links.new(em.outputs[0], dn["Material Output"].inputs[0]); dust.data.materials.append(dm)
xr = (-speed * a.초 - 6, 6)
for k in range(380):
    d = dust.copy(); sc.collection.objects.link(d)
    d.location = (random.uniform(*xr), random.uniform(-5, 9), random.uniform(-3, 3))
    d.scale = (random.uniform(0.5, 1.6),) * 3
dust.location = (0, 50, 0)

# 카메라: 고래와 같은 빠르기로 따라가며 비스듬히 앞쪽에서, 천천히 옆으로 돎
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 35; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.8
tgt = bpy.data.objects.new("보는곳", None); sc.collection.objects.link(tgt)
cam.data.dof.focus_object = tgt
for fr in (1, NF):
    tt = (fr - 1) / FPS; x = -speed * tt
    tgt.location = (x - 0.3, 0, 0); tgt.keyframe_insert("location", frame=fr)
    ang = math.radians(-125 + 35 * tt / a.초)
    cam.location = (x + 6.2 * math.cos(ang), 6.2 * math.sin(ang), 0.9 - 0.4 * tt / a.초); cam.keyframe_insert("location", frame=fr)
tc = cam.constraints.new("TRACK_TO"); tc.target = tgt; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
for ob in (rig, cam, tgt):
    ad = ob.animation_data
    if ad and ad.action and hasattr(ad.action, "fcurves"):
        for fc in ad.action.fcurves:
            if fc.data_path == "location":
                for k in fc.keyframe_points: k.interpolation = "LINEAR"

sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = a.샘플; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = "AgX"
sc.render.image_settings.file_format = "PNG"
if a.지느러미확인:
    sc.frame_set(1); sc.render.filepath = os.path.abspath(a.지느러미확인); bpy.ops.render.render(write_still=True); print("확인:", a.지느러미확인); sys.exit(0)
os.makedirs(a.out, exist_ok=True)
sc.render.filepath = os.path.join(os.path.abspath(a.out), "f_")
if a.시작장: sc.frame_start = a.시작장
if a.끝장: sc.frame_end = a.끝장
bpy.ops.render.render(animation=True)
print("완성:", a.out)
