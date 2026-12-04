"""바이올린 연주자 오르빗 샷 (사용자 2026-12-04 '눈동자 앞에서 트래킹 아웃되면서 오르빗으로 주인공 비춤, 무대는 블렌더로 파리 배경,
   바이올린 사이로 빛이 들어오는 역광 촬영, 빛이 살짝 카메라로 비쳐 환해졌다가 빛이 카메라를 벗어나는 샷')
   · 무대: 실사3D/사진무대.py 사진 입체 무대(소품 없이) — 사진 카메라 앞 --서는거리 m 가 인물 자리(원점)
   · 인물: 바이올린자세.py --저장 으로 만든 .blend 를 통째로 불러옴(뼈·IK·바이올린·활)
   · 카메라: 눈 앞 --시작거리 m 에서 시작 → 뒤로 빠지며(가속 없이 부드럽게) 인물 둘레를 --돌기 도 만큼 돌아 상반신·전신으로
   · 역광: 카메라가 --빛때 (0~1) 일 때 '카메라 → 바이올린 → 빛' 이 한 줄이 되는 자리에 작은 해(빛 구슬 + 점광) → 바이올린 뒤에서 빛이 새고,
     빛이 화면 가운데 가까울수록 노출을 올려 화면이 환해졌다가(--번짐) 카메라가 돌면서 빛이 화면 밖으로 나감. 빛 번짐(글레어)은 합성 단계
   · 사진 무대는 정면 근처에서만 자연스러움(옆으로 많이 돌면 사진 판 끝이 보임) → 돌기는 ±40° 안쪽, 얕은 초점으로 뒤를 흐림
   사용: .bpy_venv/bin/python -I 실사3D/바이올린_오르빗샷.py -- <자세.blend> <사진> <폴더> [--초 5] [--시험 0,0.3,0.5,0.7,1] [--시작장 0 --끝장 119]
         [--크기 1280x720] [--샘플 16] [--돌기 0,50 (얼굴 정면 기준)] [--얼굴방위 -25 (인물을 돌려 세움)] [--빛때 0.55] [--번짐 0.9] [--서는거리 4.6]"""
import bpy, sys, os, math
from mathutils import Vector as V
a = sys.argv[sys.argv.index("--") + 1:]
pose, photo, folder = os.path.abspath(a[0]), os.path.abspath(a[1]), os.path.abspath(a[2]); os.makedirs(folder, exist_ok=True)
def opt(k, d): return a[a.index(k) + 1] if k in a else d
a += ["--무대사진", photo, "--소품", "없음", "--앞소품", "0", "--긴그림자", "0"]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "16")); sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6
W_, H_ = (int(x) for x in opt("--크기", "1280x720").split("x")); sc.render.resolution_x, sc.render.resolution_y = W_, H_
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; EXP0 = float(opt("--노출", "-0.2"))
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True
_sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "사진무대.py"); PHOTO = {"__file__": _sp}; exec(open(_sp, encoding="utf-8").read(), PHOTO)
PHOTO["build"](sc, opt); C_ = PHOTO["CAM"]
wd.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.27, 0.18, 1); wd.node_tree.nodes["Background"].inputs[1].default_value = 0.25   # 사진 판 밖이 까맣지 않게 따뜻한 빛
# ── 인물 불러오기
with bpy.data.libraries.load(pose) as (f, t): t.objects = list(f.objects)
for o in t.objects:
    if o is None or o.type in ("CAMERA", "LIGHT"): continue
    sc.collection.objects.link(o)
bpy.context.view_layer.update()
from mathutils import Matrix
def eyes_now():
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    e = next(o for o in sc.objects if o.type == "MESH" and o.name.endswith("high-poly")); ev = e.evaluated_get(dg); me = ev.to_mesh()
    P = [e.matrix_world @ v.co for v in me.vertices]; ev.to_mesh_clear()
    c = sum(P, V()) / len(P); ax = max(range(3), key=lambda i: max(p[i] for p in P) - min(p[i] for p in P))   # 두 눈이 벌어진 축으로 나눔
    A = [p for p in P if p[ax] > c[ax]]; B = [p for p in P if p[ax] <= c[ax]]
    return sum(A, V()) / len(A), sum(B, V()) / len(B)
def facedir():
    a_ = next(o for o in sc.objects if o.type == "ARMATURE"); h = a_.matrix_world @ a_.pose.bones["head"].head
    e1, e2 = eyes_now(); f = (e1 + e2) / 2 - h; f.z = 0; return f.normalized()
f0 = facedir(); want = math.radians(float(opt("--얼굴방위", "-25")))      # 얼굴이 사진 카메라(-y)에서 몇 도 돌아 보게 할지
rot = want - math.atan2(f0.x, -f0.y); R = Matrix.Rotation(rot, 4, "Z")
IMP = {o.name for o in t.objects if o is not None and o.type not in ("CAMERA", "LIGHT")}
for o in list(sc.objects):
    if o.parent is None and o.name in IMP:
        o.matrix_world = R @ o.matrix_world
bpy.context.view_layer.update()
arm = next(o for o in sc.objects if o.type == "ARMATURE"); MW = arm.matrix_world; pb = arm.pose.bones
eL, eR = eyes_now()
headc = MW @ pb["head"].head; headc = V((headc.x, headc.y, (eL.z + eR.z) / 2))
cam_side = V((0, -1, 0)); EYE = eL if (eL - eR).dot(V((1, 0, 0))) > 0 else eR   # 사진 카메라 쪽(+x 쪽 = 바이올린 반대) 눈
face = ((eL + eR) / 2 - headc); face.z = 0; face = face.normalized()     # 얼굴이 보는 쪽
vio = next(o for o in sc.objects if o.name.startswith("바이올린") and o.type == "EMPTY")
vp_ = [c.matrix_world @ V(b) for c in vio.children for b in c.bound_box]; VC = sum(vp_, V()) / len(vp_)
CH = V((0.0, 0.0, (MW @ pb["neck01"].head).z - 0.25)).lerp(VC, 0.5)      # 끝 화면 가운데: 가슴과 바이올린 사이
print("눈", EYE[:], "얼굴방향", face[:], "바이올린", VC[:])
# ── 카메라 길
cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = float(opt("--렌즈", "50")); cam.data.clip_start = 0.01; cam.data.dof.use_dof = True; cam.data.sensor_width = 36
az0 = math.atan2(face.x, -face.y)                                        # 얼굴 방향의 방위각 (0 = 사진 카메라 쪽 -y)
A0, A1 = (math.radians(float(x)) for x in opt("--돌기", "0,50").split(","))      # 얼굴 정면 기준 각도
D0, D1 = float(opt("--시작거리", "0.09")), float(opt("--끝거리", "2.6"))
def ease(x): return x * x * (3 - 2 * x)
def camat(t):
    e = ease(t); u = 1 - (1 - t) ** 2.2                                   # 처음엔 빠르게 빠지다 천천히
    d = D0 * (D1 / D0) ** u
    tgt = EYE.lerp(CH, ease(min(1, t * 1.6)))
    az = az0 + A0 + (A1 - A0) * e
    el = math.radians(4 + 6 * e)
    off = V((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    return tgt + off * d, tgt
# ── 역광: 빛때(TL)에 카메라→바이올린→빛 한 줄
TL = float(opt("--빛때", "0.55")); cL, tL = camat(TL)
ld = (tL - cL).normalized(); LP = tL + ld * float(opt("--빛거리", "2.2"))          # 그 순간 화면 한가운데, 인물 뒤
bpy.ops.mesh.primitive_uv_sphere_add(radius=float(opt("--해크기", "0.06")), location=LP); sun = bpy.context.object; sun.name = "역광해"
m = bpy.data.materials.new("역광해"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.78, 0.5, 1); em.inputs["Strength"].default_value = float(opt("--해밝기", "400"))
oo = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], oo.inputs[0]); sun.data.materials.append(m)
sun.visible_shadow = False
pl = bpy.data.objects.new("역광빛", bpy.data.lights.new("역광빛", "POINT")); pl.data.energy = float(opt("--역광세기", "900")); pl.data.color = (1.0, 0.8, 0.55)
pl.data.shadow_soft_size = 0.15; pl.location = LP; sc.collection.objects.link(pl)
fl = bpy.data.objects.new("얼굴채움", bpy.data.lights.new("얼굴채움", "AREA")); fl.data.energy = float(opt("--채움", "60")); fl.data.size = 1.5; fl.data.color = (1.0, 0.92, 0.85)
fl.location = headc + V((-0.6, -1.6, 0.4)); fl.rotation_euler = (headc - fl.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(fl)
print("역광 자리", LP[:])
# ── 빛 번짐(합성): 안개빛 + 빛줄기
sc.use_nodes = True; ct = sc.node_tree if hasattr(sc, "node_tree") and sc.node_tree else None
try:
    if ct is None:
        ct = bpy.data.node_groups.new("합성", "CompositorNodeTree"); sc.compositing_node_group = ct
    ct.nodes.clear(); rl = ct.nodes.new("CompositorNodeRLayers")
    g1 = ct.nodes.new("CompositorNodeGlare"); g2 = ct.nodes.new("CompositorNodeGlare")
    for g, ty in ((g1, "FOG_GLOW"), (g2, "GHOSTS")):
        if hasattr(g, "glare_type"): g.glare_type = ty
        else: g.inputs["Type"].default_value = "Fog Glow" if ty == "FOG_GLOW" else "Ghosts"
    for g, th, mx in ((g1, 1.2, 0.9), (g2, 4.0, 0.3)):
        for k, v in (("threshold", th), ("mix", mx)):
            if hasattr(g, k): setattr(g, k, v if k == "threshold" else v - 1 if False else v)
        if "Threshold" in g.inputs: g.inputs["Threshold"].default_value = th
        if "Strength" in g.inputs: g.inputs["Strength"].default_value = mx
    out = ct.nodes.new("CompositorNodeComposite") if hasattr(bpy.types, "CompositorNodeComposite") else ct.nodes.new("NodeGroupOutput")
    if out.bl_idname == "NodeGroupOutput": ct.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    ct.links.new(rl.outputs["Image"], g1.inputs["Image"]); ct.links.new(g1.outputs["Image"], g2.inputs["Image"]); ct.links.new(g2.outputs["Image"], out.inputs[0])
    print("빛 번짐 켬")
except Exception as ex: print("빛 번짐 실패(무시):", ex)
# ── 한 장 찍기
def frame(t, path):
    loc, tgt = camat(t); cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    fwd = (tgt - loc).normalized(); to = (LP - loc).normalized(); c = fwd.dot(to)
    ang = math.degrees(math.acos(max(-1, min(1, c))))
    k = max(0.0, 1 - ang / float(opt("--번짐각", "12")))                  # 빛이 화면 가운데 가까울수록 환하게
    sc.view_settings.exposure = EXP0 + float(opt("--번짐", "1.6")) * k * k
    fdist = (EYE - loc).length if t < 0.5 else (CH + V((0, -0.1, 0.25)) - loc).length
    cam.data.dof.focus_distance = fdist; cam.data.dof.aperture_fstop = 1.8 + 2.2 * ease(t)
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    print(f"장 t={t:.3f} 빛각 {ang:.1f}° 노출 {sc.view_settings.exposure:+.2f}", flush=True)
FPS = 24; NF = int(float(opt("--초", "5")) * FPS)
if opt("--시험", ""):
    for x in opt("--시험", "").split(","): frame(float(x), os.path.join(folder, f"시험_{float(x):.2f}.png"))
else:
    fd = os.path.join(folder, "장"); os.makedirs(fd, exist_ok=True)
    for i in range(int(opt("--시작장", "0")), min(int(opt("--끝장", str(NF - 1))), NF - 1) + 1):
        out_ = os.path.join(fd, f"{i:04d}.png")
        if os.path.exists(out_): continue
        frame(i / (NF - 1), out_)
print("끝")
