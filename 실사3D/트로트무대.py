"""여러 연주자를 사진 한 장 무대(사진무대.py) 위에 함께 세워 찍기 — 사용자 2026-12-14 트로트 반주 밴드(드럼·베이스·건반·일렉 기타·아코디언), 무대 사진 'DreamArt'
   연주자는 저마다의 도구로 자세를 잡아 .blend 로 저장해 둔 것을 불러옴:
     드럼자세.py … --저장 드럼.blend / 오르간자세.py … --저장 건반.blend / 기타샷.py … --장면저장 베이스.blend (기타·베이스·아코디언)
   불러올 때 빛·카메라·바닥·숨긴 물체는 버리고, 남은 것(인물 뼈대·옷·머리·악기·IK 목표)을 한 묶음(빈 물체)에 달아 통째로 옮기고 돌림
   사용: .bpy_venv/bin/python -I 실사3D/트로트무대.py -- <무대사진> <결과폴더> 드럼.blend@0,2.2,0 건반.blend@-2.3,1.2,20 …(x,y,돌림°)
         [--샷 정면,가까이] [--크기 960x540] [--샘플 32] [--서는거리 4.6] [--사진화각 62] [--저장 장면.blend]"""
import bpy, math, os, sys
from mathutils import Vector as V, Matrix

a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
photo, outdir = os.path.abspath(a[0]), os.path.abspath(a[1]); os.makedirs(outdir, exist_ok=True)
PERF = [x for x in a[2:] if "@" in x and not x.startswith("--")]
if "--무대사진" not in a: a += ["--무대사진", photo]
if "--앞소품" not in a: a += ["--앞소품", "0"]
if "--사진밝기" not in a: a += ["--사진밝기", "0.5"]   # 무대 전체는 어둡게(사용자 2026-12-14) — 인물은 렘브란트 빛으로 살림
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "32")); sc.cycles.use_denoising = True
W_, H_ = (int(x) for x in opt("--크기", "960x540").split("x")); sc.render.resolution_x, sc.render.resolution_y = W_, H_
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(opt("--노출", "-0.3"))
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes["Background"].inputs[1].default_value = 0.05
_sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "사진무대.py"); PHOTO = {"__file__": _sp}; exec(open(_sp, encoding="utf-8").read(), PHOTO)
PHOTO["build"](sc, opt); C_ = PHOTO["CAM"]
# 사진무대가 넣은 숲용 빛(청록·보라 면광)은 무대 빛으로 바꿈
for o in list(sc.objects):
    if o.type == "LIGHT": bpy.data.objects.remove(o)

def place(path, x, y, rot):
    with bpy.data.libraries.load(path, link=False) as (src, dst): dst.objects = list(src.objects)
    root = bpy.data.objects.new(os.path.splitext(os.path.basename(path))[0], None); sc.collection.objects.link(root); kept = []
    for o in dst.objects:
        if o is None: continue
        if o.type in ("LIGHT", "CAMERA") or o.name.startswith(("바닥", "Icosphere", "배경", "무대")) or (o.type == "MESH" and max(o.dimensions) > 6):
            bpy.data.objects.remove(o); continue
        sc.collection.objects.link(o); kept.append(o)
    bpy.context.view_layer.update()
    for o in kept:
        if o.parent is None: mw = o.matrix_world.copy(); o.parent = root; o.matrix_world = mw
    root.matrix_world = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(rot), 4, "Z")
    print(f"연주자 {root.name}: 물체 {len(kept)}개, 자리 ({x}, {y}), 돌림 {rot}°"); return root

ROOTS = []
for p in PERF:
    f, xyz = p.split("@"); x, y, r = (float(v) for v in xyz.split(","))
    ROOTS.append(place(os.path.abspath(f), x, y, r))
    # 발밑 그늘: 사진은 빛을 받지 않아 그림자가 없음 → 둥글고 부드러운 어두운 판
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=float(opt("--그늘크기", "0.75")), fill_type="TRIFAN", location=(x, y, 0.004))
    sh = bpy.context.object; sh.name = "발밑그늘"; sh.scale.y = 0.7
    m = bpy.data.materials.new("그늘"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; N.clear()
    out = N.new("ShaderNodeOutputMaterial"); mix = N.new("ShaderNodeMixShader"); tr = N.new("ShaderNodeBsdfTransparent"); em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (0, 0, 0, 1)
    tc = N.new("ShaderNodeTexCoord"); gr = N.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"; mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 1)
    nt.links.new(tc.outputs["Object"], gr.inputs["Vector"]); mth = N.new("ShaderNodeMath"); mth.operation = "MULTIPLY"; mth.inputs[1].default_value = float(opt("--그늘", "0.7"))
    nt.links.new(gr.outputs["Fac"], mth.inputs[0]); nt.links.new(mth.outputs[0], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])
    m.blend_method = "BLEND" if hasattr(m, "blend_method") else None; sh.data.materials.append(m)
    sh.visible_shadow = False

# 무대 빛: 앞 위 따뜻한 주광(넓은 면광) + 양옆 위 금빛 스폿 + 뒤 보라·파랑 윤곽
def light(nm, kind, loc, aim, power, color, size=1.0, spot=None):
    d = bpy.data.lights.new(nm, kind); d.energy = power; d.color = color
    if kind == "AREA": d.size = size
    if kind == "SPOT": d.spot_size = math.radians(spot or 40); d.spot_blend = 0.5; d.shadow_soft_size = 0.3
    o = bpy.data.objects.new(nm, d); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (V(aim) - V(loc)).to_track_quat("-Z", "Y").to_euler(); return o
K = float(opt("--빛", "1.0"))
# 렘브란트 조명(사용자 2026-12-14): 연주자마다 얼굴 앞 45°·위 45° 에서 좁은 키라이트(반대쪽 뺨에 삼각형 빛),
# 반대쪽은 아주 약한 보조광(1:5 쯤) → 무대 전체를 밝히는 넓은 빛은 없앰. 키는 무대 가운데 쪽에서 옴
RB = float(opt("--렘브란트", "1.0"))
for r in ROOTS:
    x, y = r.matrix_world.translation.x, r.matrix_world.translation.y
    side = 1.0 if x < -0.3 else -1.0      # 키는 무대 가운데 쪽에서 (가운데 연주자는 카메라 왼쪽에서)
    face = V((x, y, 1.45))
    light(f"키_{r.name}", "SPOT", (x + side * 2.1, y - 1.6, 3.9), face, 1000 * RB, (1.0, 0.84, 0.66), spot=26)
    light(f"보조_{r.name}", "AREA", (x - side * 2.2, y - 2.4, 1.8), face, 8 * RB, (0.85, 0.88, 1.0), size=1.5)
light("뒤보라", "SPOT", (-2.5, 4.5, 4.5), (0.3, 0.8, 1.2), 1500 * K, (0.75, 0.40, 1.0), spot=55)
light("뒤파랑", "SPOT", (2.5, 4.5, 4.5), (-0.3, 0.8, 1.2), 1500 * K, (0.45, 0.55, 1.0), spot=55)

cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = 0.05
def look(loc, tgt): cam.location = loc; cam.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler()
P0, F = C_["loc"], C_["fwd"]
for shot in opt("--샷", "정면,가까이").split(","):
    cam.data.lens = C_["lens"]
    if shot == "정면": look(P0, P0 + F * 5)
    elif shot == "가까이": cam.data.lens = C_["lens"] * 1.45; look(P0, V((0, 0.8, 1.0)))
    elif shot == "다가감": look(P0 + F * 0.5, P0 + F * 5.5)
    elif shot.startswith("상체"):                       # 상체N: N번째 연주자 허리 위(85mm)
        t = ROOTS[int(shot[2:]) - 1].matrix_world.translation; cam.data.lens = 85; look(V((t.x * 0.8, t.y - 3.4, 1.45)), V((t.x, t.y, 1.25)))
    else: continue
    sc.render.filepath = os.path.join(outdir, f"트로트무대_{shot}.png"); bpy.ops.render.render(write_still=True); print("찍음", sc.render.filepath)
if opt("--저장"):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--저장"))); print("저장", opt("--저장"))
