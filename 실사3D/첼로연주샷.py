"""첼로 연주 샘플샷 (사용자 2026-12-09 '연주샷'): 첼로자세.py --저장 으로 만든 .blend 를 어두운 무대 + 따뜻한 스포트라이트로 찍음
   사용: .bpy_venv/bin/python -I 실사3D/첼로연주샷.py -- <첼로자세.blend> <결과폴더> [--샘플 64] [--크기 960x540] [--샷 넓게,중간,낮게]
   샷: 넓게 = 35mm 왼쪽 앞 3/4, 중간 = 85mm 얼굴·두 손, 낮게 = 24mm 낮은 자리에서 올려다봄, 활 = 100mm 활·브리지 가까이"""
import bpy, sys, os, math
from mathutils import Vector as V
a = sys.argv[sys.argv.index("--") + 1:]
src, outdir = a[0], a[1]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src)); sc = bpy.context.scene
for o in list(bpy.data.objects):
    if o.type in ("CAMERA", "LIGHT") or o.name.startswith("바닥"): bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); pb = arm.pose.bones
def W(n, tail=False): return arm.matrix_world @ (pb[n].tail if tail else pb[n].head)

# ── 무대: 짙은 나무 바닥(널빤지) + 뒤 벨벳 막 + 거의 검은 하늘
def node_mat(nm):
    m = bpy.data.materials.new(nm); m.use_nodes = True; return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]
m, N, L, b = node_mat("무대바닥")
tc = N.new("ShaderNodeTexCoord"); wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "X"; wv.inputs["Scale"].default_value = 6
wv.inputs["Distortion"].default_value = 3; wv.inputs["Detail"].default_value = 6
nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 40
cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.035, 0.018, 0.008, 1); cr.color_ramp.elements[1].color = (0.11, 0.055, 0.025, 1)
mx = N.new("ShaderNodeMath"); mx.operation = "MULTIPLY_ADD"; mx.inputs[1].default_value = 0.7; mx.inputs[2].default_value = 0.0
L.new(tc.outputs["Object"], wv.inputs["Vector"]); L.new(tc.outputs["Object"], nz.inputs["Vector"])
L.new(wv.outputs["Fac"], mx.inputs[0]); ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; L.new(mx.outputs[0], ad.inputs[0]); L.new(nz.outputs["Fac"], ad.inputs[1])
sc_ = N.new("ShaderNodeMath"); sc_.operation = "MULTIPLY"; sc_.inputs[1].default_value = 0.6; L.new(ad.outputs[0], sc_.inputs[0]); L.new(sc_.outputs[0], cr.inputs["Fac"])
L.new(cr.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.35
try: b.inputs["Coat Weight"].default_value = 0.4
except Exception: pass
bpy.ops.mesh.primitive_plane_add(size=30); fl = bpy.context.object; fl.name = "무대바닥"; fl.data.materials.append(m)
m2, N2, L2, b2 = node_mat("벨벳막")
nz2 = N2.new("ShaderNodeTexWave"); nz2.bands_direction = "X"; nz2.inputs["Scale"].default_value = 9; nz2.inputs["Distortion"].default_value = 1.5
cr2 = N2.new("ShaderNodeValToRGB"); cr2.color_ramp.elements[0].color = (0.03, 0.002, 0.004, 1); cr2.color_ramp.elements[1].color = (0.12, 0.01, 0.015, 1)
L2.new(nz2.outputs["Fac"], cr2.inputs["Fac"]); L2.new(cr2.outputs["Color"], b2.inputs["Base Color"]); b2.inputs["Roughness"].default_value = 0.9
try: b2.inputs["Sheen Weight"].default_value = 0.8
except Exception: pass
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 3.2, 3)); cu = bpy.context.object; cu.name = "벨벳막"; cu.scale = (14, 1, 6); cu.rotation_euler = (math.pi / 2, 0, 0); cu.data.materials.append(m2)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.004, 0.006, 1)

# ── 조명: 위 앞 왼쪽 따뜻한 스포트(주), 뒤에서 차가운 테두리 빛, 아주 약한 앞 채움
focus = (W("head") + W("wrist.R")) / 2
def light(nm, kind, loc, en, col, size=0.5, spot=None):
    Lg = bpy.data.objects.new(nm, bpy.data.lights.new(nm, kind)); Lg.location = loc; Lg.data.energy = en; Lg.data.color = col
    if kind == "SPOT": Lg.data.spot_size = math.radians(spot or 35); Lg.data.spot_blend = 0.6; Lg.data.shadow_soft_size = size
    elif kind == "AREA": Lg.data.size = size
    Lg.rotation_euler = (focus - V(loc)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(Lg); return Lg
light("주스포트", "SPOT", (1.6, -2.4, 4.2), float(opt("--주빛", "2600")), (1.0, 0.82, 0.6), 0.35, 30)
light("테두리", "SPOT", (-1.4, 2.6, 3.0), 1300, (0.65, 0.78, 1.0), 0.3, 40)
light("채움", "AREA", (-2.5, -2.5, 1.6), 60, (1.0, 0.9, 0.8), 2.0)
light("막빛", "SPOT", (0, 1.0, 4.5), 900, (1.0, 0.55, 0.35), 1.0, 60).rotation_euler = (V((0, 3.2, 1.2)) - V((0, 1.0, 4.5))).to_track_quat("-Z", "Y").to_euler()

# ── 카메라
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.dof.use_dof = True; cam.data.sensor_width = 36
SHOTS = {   # 이름: (렌즈mm, 카메라 자리, 보는 곳, 조리개)
    "넓게": (35, V((1.55, -2.55, 1.05)), V((0.05, -0.35, 0.72)), 2.8),
    "중간": (85, V((1.10, -2.10, 1.15)), (W("head") * 0.55 + W("wrist.R") * 0.45), 2.0),
    "낮게": (24, V((-0.75, -1.55, 0.28)), V((0.05, -0.35, 0.85)), 4.0),
    "활": (100, V((-0.55, -1.35, 0.80)), V((0.0, -0.50, 0.70)), 2.2),
    "왼손": (85, ((W("wrist.L") + W("finger3-1.L")) / 2) + V((0.55, -0.85, 0.12)), (W("wrist.L") + W("finger3-1.L")) / 2, 2.8),   # 손가락 운지 확인(사용자 2026-12-09)
}
W_, H_ = (int(v) for v in opt("--크기", "960x540").split("x"))
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "64")); sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W_, H_; sc.render.film_transparent = False
try: sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
except Exception: pass
os.makedirs(outdir, exist_ok=True)
def aim(nm, k=0.0):   # k: 0→1 동안 보는 곳 쪽으로 천천히 다가감(달리 인)
    lens, loc, tgt, fs = SHOTS[nm]; loc = loc + (tgt - loc) * (float(opt("--다가감", "0.08")) * k)
    cam.data.lens = lens; cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.focus_distance = (tgt - loc).length; cam.data.dof.aperture_fstop = fs
if opt("--영상"):   # 활 움직임 영상: 샷을 차례로 --컷초 마다 바꿈, 프레임 그림 → mp4 는 밖에서 ffmpeg
    names = opt("--샷", "넓게,중간,낮게,활").split(","); FPS = sc.render.fps; CUT = int(float(opt("--컷초", "2")) * FPS)
    fdir = os.path.abspath(opt("--영상")); os.makedirs(fdir, exist_ok=True)
    f0, f1 = (int(v) for v in opt("--프레임", f"{sc.frame_start}-{sc.frame_end}").split("-"))
    for fr in range(f0, f1 + 1):
        sc.frame_set(fr); i = (fr - sc.frame_start) // CUT; nm = names[i % len(names)]
        aim(nm, ((fr - sc.frame_start) % CUT) / CUT)
        f = f"{fdir}/{fr:04d}.png"
        if os.path.exists(f) and "--이어서" in a: continue
        sc.render.filepath = f; bpy.ops.render.render(write_still=True); print("프레임", fr, nm, flush=True)
    print("끝"); sys.exit(0)
for nm in opt("--샷", "넓게,중간,낮게,활").split(","):
    aim(nm)
    f = os.path.abspath(f"{outdir}/첼로연주_{nm}.png"); sc.render.filepath = f; bpy.ops.render.render(write_still=True); print("저장", f)
print("끝")
