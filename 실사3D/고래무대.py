"""날아다니는 고래 등 위에서 연주하는 샷 (사용자 2026-12-14 '날아다니는 고래 위에서 모델2번 연주하는 샷')
   악기 자세를 저장한 .blend(색소폰자세.py … --저장 X.blend 등, 인물 발바닥 z=0)를 열고:
   · 혹등고래(코드로 만든 오리지널): 길이 --고래길이 13m, 넓적한 머리 위 혹(결절), 긴 가슴지느러미(날개처럼 펼침), 넓은 꼬리, 작은 등지느러미,
     등은 짙은 청회색 · 배는 흰색에 세로 주름(배 홈) — 인물이 머리 쪽을 보고 등 위(가장 넓은 곳)에 섬
   · 하늘(해 질 녘 하늘 그림) + 해 + 발아래 구름바다(울퉁불퉁한 흰 판)
   사용: .bpy_venv/bin/python -I 실사3D/고래무대.py -- <연주자세.blend> <결과폴더> <이름> [--샷 넓게,중간,아래] [--크기 960x540] [--샘플 48]
        [--고래기울기 6] [--고래기움 -8] [--해높이 14] [--해방향 -40]"""
import bpy, bmesh, sys, os, math
from mathutils import Vector as V, Matrix, Euler
from mathutils.noise import noise as pnoise
a = sys.argv[sys.argv.index("--") + 1:]
src, outdir, name = a[0], a[1], a[2]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src)); sc = bpy.context.scene
for o in list(bpy.data.objects):
    if o.type in ("CAMERA", "LIGHT") or o.name in ("바닥", "floor", "Floor", "무대바닥"): bpy.data.objects.remove(o)
def link(o): sc.collection.objects.link(o); return o
def upd(): bpy.context.view_layer.update()
PEOPLE = [o for o in bpy.data.objects if o.parent is None]   # 인물·악기(맨 위 부모들) — 함께 옮김
BEFORE = set(bpy.data.objects)

# ── 고래 몸: 길이 방향 s(0 주둥이 → 1 꼬리자루), 단면 = 초타원(폭 w, 높이 h), 등은 둥글고 배는 조금 납작
L = float(opt("--고래길이", "13.0")); R = L * 0.155
def prof(s):
    w = R * (math.sin(math.pi * min(1.0, s ** 0.62)) ** 0.75) * (1.0 - 0.55 * max(0.0, s - 0.55) / 0.45)
    if s < 0.18: w *= 0.78 + 1.2 * s   # 넓적하고 낮은 머리
    h = w * (0.72 if s < 0.25 else 0.86)
    return max(w, 0.05), max(h, 0.04)
NS, NA = 120, 64
me = bpy.data.meshes.new("고래"); bm = bmesh.new(); rings = []
for i in range(NS + 1):
    s = i / NS; w, h = prof(s); ring = []
    for j in range(NA):
        q = j / NA * 2 * math.pi; c, sn = math.cos(q), math.sin(q)
        e = 2.4 if sn > 0 else 2.0
        x = w * math.copysign(abs(c) ** (2 / e), c); z = h * math.copysign(abs(sn) ** (2 / e), sn)
        if sn < 0: z *= 0.9
        if s < 0.12: z += (0.12 - s) * 1.6 * (0.3 if sn > 0 else 0.6)   # 주둥이가 조금 들림
        bump = 0.0
        if sn < -0.35 and s < 0.5: bump = -0.012 * R * (1 + math.cos(q * 70)) * (1 - s / 0.5)   # 배 홈(세로 주름)
        ring.append(bm.verts.new((x * (1 + bump / max(w, .1)), -L / 2 + s * L, z + bump)))
    rings.append(ring)
for i in range(NS):
    for j in range(NA): bm.faces.new((rings[i][j], rings[i][(j + 1) % NA], rings[i + 1][(j + 1) % NA], rings[i + 1][j]))
bmesh.ops.contextual_create(bm, geom=rings[0]); bmesh.ops.contextual_create(bm, geom=rings[-1])
bm.to_mesh(me); bm.free(); whale = link(bpy.data.objects.new("고래", me))
for p in me.polygons: p.use_smooth = True
whale.modifiers.new("매끈", "SUBSURF").levels = 1
def wing(nm, root, span_dir, back_dir, length, chord0, chord1, thick, knobs=0, mat_=None, droop=0.0):
    """납작한 지느러미: 뿌리 → 끝, 앞전에 혹(knobs)"""
    me = bpy.data.meshes.new(nm); bm = bmesh.new(); N = 24; top = []; bot = []
    up = span_dir.cross(back_dir).normalized()
    for i in range(N + 1):
        t = i / N; ch = chord0 + (chord1 - chord0) * t ** 0.8; ch *= (1 - t ** 6)
        ch = max(ch, 0.02); th = thick * (1 - 0.8 * t)
        c = root + span_dir * (length * t) + up * (-droop * t * t)
        kn = 0.04 * ch * (math.sin(t * knobs * math.pi) ** 2) if knobs else 0
        row_t, row_b = [], []
        for k in range(9):
            u = k / 8; xx = (u - 0.3) * ch - (kn if u < 0.1 else 0)
            tt = th * math.sin(math.pi * min(1, u * 1.05)) ** 0.7
            row_t.append(bm.verts.new(c + back_dir * xx + up * tt)); row_b.append(bm.verts.new(c + back_dir * xx - up * tt))
        top.append(row_t); bot.append(row_b)
    for i in range(N):
        for k in range(8):
            bm.faces.new((top[i][k], top[i][k + 1], top[i + 1][k + 1], top[i + 1][k]))
            bm.faces.new((bot[i][k], bot[i + 1][k], bot[i + 1][k + 1], bot[i][k + 1]))
        bm.faces.new((top[i][0], top[i + 1][0], bot[i + 1][0], bot[i][0])); bm.faces.new((top[i][8], bot[i][8], bot[i + 1][8], top[i + 1][8]))
    bm.to_mesh(me); bm.free(); o = link(bpy.data.objects.new(nm, me))
    for p in me.polygons: p.use_smooth = True
    o.modifiers.new("매끈", "SUBSURF").levels = 1
    if mat_: o.data.materials.append(mat_)
    return o
# 재질: 등 짙은 청회색 + 얼룩 · 배 흰색 (면 방향으로 섞음)
def whale_mat():
    m = bpy.data.materials.new("고래살"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.55
    if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = 0.3
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); Lk.new(geo.outputs["Normal"], sep.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.8; nz.inputs["Detail"].default_value = 6
    mix_in = N.new("ShaderNodeMath"); mix_in.operation = "ADD"; Lk.new(sep.outputs["Z"], mix_in.inputs[0])
    sub = N.new("ShaderNodeMath"); sub.operation = "MULTIPLY_ADD"; sub.inputs[1].default_value = 0.5; sub.inputs[2].default_value = -0.25
    Lk.new(nz.outputs["Fac"], sub.inputs[0]); Lk.new(sub.outputs[0], mix_in.inputs[1])
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = 0.38; cr.color_ramp.elements[0].color = (0.86, 0.87, 0.88, 1)
    cr.color_ramp.elements[1].position = 0.50; cr.color_ramp.elements[1].color = (0.018, 0.022, 0.03, 1)
    ramp_in = N.new("ShaderNodeMapRange"); ramp_in.inputs["From Min"].default_value = -1; ramp_in.inputs["From Max"].default_value = 1
    Lk.new(mix_in.outputs[0], ramp_in.inputs["Value"]); Lk.new(ramp_in.outputs["Result"], cr.inputs["Fac"])
    spot = N.new("ShaderNodeTexVoronoi"); spot.inputs["Scale"].default_value = 9
    sm = N.new("ShaderNodeMix"); sm.data_type = "RGBA"; sm.blend_type = "MULTIPLY"
    sr = N.new("ShaderNodeValToRGB"); sr.color_ramp.elements[0].position = 0.0; sr.color_ramp.elements[0].color = (0.55, 0.55, 0.55, 1); sr.color_ramp.elements[1].position = 0.08; sr.color_ramp.elements[1].color = (1, 1, 1, 1)
    Lk.new(spot.outputs["Distance"], sr.inputs["Fac"]); sm.inputs[0].default_value = 0.7
    Lk.new(cr.outputs["Color"], sm.inputs[6]); Lk.new(sr.outputs["Color"], sm.inputs[7]); Lk.new(sm.outputs[2], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12; Lk.new(nz.outputs["Fac"], bp.inputs["Height"]); Lk.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m
WM = whale_mat(); whale.data.materials.append(WM)
FIN = bpy.data.materials.new("지느러미"); FIN.use_nodes = True; fb = FIN.node_tree.nodes["Principled BSDF"]; fb.inputs["Base Color"].default_value = (0.78, 0.80, 0.82, 1); fb.inputs["Roughness"].default_value = 0.45
# 가슴지느러미(몸 길이의 1/3, 날개처럼 옆·아래로 펼침), 꼬리(가로로 넓게), 등지느러미
for sd in (-1, 1):
    w, h = prof(0.30)
    wing(f"가슴지느러미{sd}", V((sd * w * 0.85, -L / 2 + 0.30 * L, -h * 0.35)), V((sd * 0.93, 0.18, -0.32)).normalized(), V((0, 1, 0)), L * 0.33, 1.25, 0.55, 0.16, knobs=9, mat_=FIN, droop=-0.6)
    wing(f"꼬리{sd}", V((0, L / 2 - 0.05, 0.0)), V((sd * 0.97, 0.22, 0.02)).normalized(), V((0, 1, 0)), L * 0.17, 1.2, 0.5, 0.11, mat_=WM)
wd, hd = prof(0.66)
fin = wing("등지느러미", V((0, -L / 2 + 0.64 * L, hd * 0.92)), V((0, 0.55, 0.85)).normalized(), V((0, 1, 0)), 0.55, 0.9, 0.2, 0.08, mat_=WM)
# 머리 위 혹(결절)과 눈
KN = bpy.data.materials.new("혹"); KN.use_nodes = True; KN.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.05, 0.055, 0.065, 1)
for i in range(26):
    s = 0.03 + 0.2 * ((i * 0.618) % 1); w, h = prof(s); u = ((i * 0.37) % 1) * 1.4 - 0.7
    p = V((u * w * 0.7, -L / 2 + s * L, h * math.sqrt(max(0.0, 1 - (u * 0.7) ** 2)) + (0.12 - s) * 1.6 * 0.3 * (s < 0.12)))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07 + 0.03 * ((i * 0.41) % 1), location=p, segments=12, ring_count=8)
    k_ = bpy.context.active_object; k_.scale.z = 0.6; k_.data.materials.append(KN)
for sd in (-1, 1):
    w, h = prof(0.17); bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(sd * w * 0.97, -L / 2 + 0.17 * L, -h * 0.25), segments=16, ring_count=10)
    e_ = bpy.context.active_object; e_.data.materials.append(KN)
# ── 저장된 고래 모델(실사3D/고래/고래.obj — 혹등고래, TripoSR 옆모습 → 꼬리 넓힘)이 있으면 그것을 씀(사용자 2026-12-14 '고래는 … 저장되었을건데')
MODEL = opt("--고래모델"); MODEL_TOP = None
if MODEL:
    for o in set(bpy.data.objects) - BEFORE: bpy.data.objects.remove(o)
    old = set(bpy.data.objects); bpy.ops.wm.obj_import(filepath=os.path.abspath(MODEL), forward_axis="Y", up_axis="Z")
    wm_ = next(o for o in bpy.data.objects if o not in old and o.type == "MESH")
    wm_.rotation_euler.z = math.radians(float(opt("--고래돌림", "0")))   # 생물헤엄.py: -90 이면 머리가 -X → 여기선 머리가 -Y(인물 앞)
    upd(); bb = [wm_.matrix_world @ V(c) for c in wm_.bound_box]
    mn = V([min(p[i] for p in bb) for i in range(3)]); mx = V([max(p[i] for p in bb) for i in range(3)]); sc_ = L / (mx.y - mn.y); ctr = (mn + mx) / 2
    wm_.data.transform(Matrix.Translation(-ctr * sc_) @ Matrix.Scale(sc_, 4) @ wm_.matrix_world); wm_.matrix_world = Matrix.Identity(4)
    for p in wm_.data.polygons: p.use_smooth = True
    mm = bpy.data.materials.new("고래그림"); mm.use_nodes = True; mb_ = mm.node_tree.nodes["Principled BSDF"]; mb_.inputs["Roughness"].default_value = 0.45
    tx_ = mm.node_tree.nodes.new("ShaderNodeTexImage"); tx_.image = bpy.data.images.load(os.path.abspath(opt("--고래그림", os.path.join(os.path.dirname(MODEL), "texture.png"))))
    mm.node_tree.links.new(tx_.outputs[0], mb_.inputs["Base Color"]); wm_.data.materials.clear(); wm_.data.materials.append(mm)
    from mathutils.bvhtree import BVHTree
    bv_ = BVHTree.FromObject(wm_, bpy.context.evaluated_depsgraph_get())
    ys = -L / 2 + STAND_S_ * L if False else -L / 2 + float(opt("--선자리", "0.36")) * L
    hit = bv_.ray_cast(V((0, ys, 50)), V((0, 0, -1)))
    MODEL_TOP = hit[0] if hit[0] is not None else V((0, ys, 1.5))
    z_ = [v.co.z for v in wm_.data.vertices]; print(f"고래 모델: 길이 {L}m, 높이 {max(z_) - min(z_):.2f}m, 설 자리 {tuple(round(c, 2) for c in MODEL_TOP)}")
# 고래 묶음·인물 묶음: 인물은 고래 등(가장 넓은 곳) 꼭대기에 서고, 둘이 같은 각으로 기울어 날아감
WP = link(bpy.data.objects.new("고래묶음", None)); PR = link(bpy.data.objects.new("인물묶음", None))
for o in [o for o in bpy.data.objects if o.type == "MESH" and o.parent is None and o not in PEOPLE]: o.parent = WP
for o in PEOPLE: o.parent = PR
STAND_S = float(opt("--선자리", "0.36")); ws, hs = prof(STAND_S); top = V((0, -L / 2 + STAND_S * L, hs))
if MODEL: top = MODEL_TOP
ROT = Matrix.Rotation(math.radians(float(opt("--고래기울기", "4"))), 4, "X") @ Matrix.Rotation(math.radians(float(opt("--고래기움", "-6"))), 4, "Y")
WP.matrix_world = ROT @ Matrix.Translation(-top + V((0, 0, -0.01))); PR.matrix_world = ROT
upd()

# ── 하늘·해·구름바다
w_ = bpy.data.worlds.new("하늘"); sc.world = w_; w_.use_nodes = True; nt = w_.node_tree; bg = nt.nodes["Background"]
SUNH, SUNA = math.radians(float(opt("--해높이", "14"))), math.radians(float(opt("--해방향", "-40")))
tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sp.inputs[0])
mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -0.05; mr.inputs["From Max"].default_value = 0.55; nt.links.new(sp.outputs["Z"], mr.inputs["Value"])
cr = nt.nodes.new("ShaderNodeValToRGB"); E = cr.color_ramp.elements
E[0].position = 0.0; E[0].color = (1.0, 0.72, 0.52, 1); E[1].position = 1.0; E[1].color = (0.03, 0.12, 0.48, 1)
e2 = E.new(0.18); e2.color = (0.98, 0.84, 0.72, 1); e3 = E.new(0.40); e3.color = (0.22, 0.45, 0.85, 1)
nt.links.new(mr.outputs["Result"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], bg.inputs[0]); bg.inputs[1].default_value = float(opt("--하늘밝기", "1.0"))
sd_ = bpy.data.lights.new("해", "SUN"); sd_.energy = float(opt("--해세기", "3.2")); sd_.angle = math.radians(1.5); sd_.color = (1.0, 0.86, 0.68)
sun = link(bpy.data.objects.new("해", sd_))
sun.rotation_euler = (V((math.cos(SUNH) * math.sin(SUNA), -math.cos(SUNH) * math.cos(SUNA), math.sin(SUNH))) * -1).to_track_quat("-Z", "Y").to_euler()
fl = bpy.data.lights.new("하늘빛", "SUN"); fl.energy = 0.6; fl.color = (0.7, 0.8, 1.0); fo = link(bpy.data.objects.new("하늘빛", fl)); fo.rotation_euler = (math.radians(30), 0, math.radians(150))
# 구름바다: 큰 판을 잘게 나눠 구름 모양으로 부풀림
bpy.ops.mesh.primitive_grid_add(x_subdivisions=220, y_subdivisions=220, size=900, location=(0, 0, -float(opt("--구름깊이", "70"))))
cl = bpy.context.active_object; cl.name = "구름바다"
for v in cl.data.vertices:
    x, y = v.co.x, v.co.y; n1 = pnoise(V((x / 140, y / 140, 0.3))); n2 = pnoise(V((x / 35, y / 35, 1.7)))
    v.co.z = max(0.0, n1 * 26 + n2 * 8 + 6)
for p in cl.data.polygons: p.use_smooth = True
cm = bpy.data.materials.new("구름"); cm.use_nodes = True; cb = cm.node_tree.nodes["Principled BSDF"]; cb.inputs["Base Color"].default_value = (0.96, 0.95, 0.94, 1); cb.inputs["Roughness"].default_value = 1.0
if "Subsurface Weight" in cb.inputs: cb.inputs["Subsurface Weight"].default_value = 0.25
cl.data.materials.append(cm)
# 떠 있는 뭉게구름(멀리): 덩이마다 공 5~7개를 뭉쳐 울퉁불퉁하게
for i in range(12):
    q = i / 12 * 2 * math.pi + 0.3; r = 280 + 220 * ((i * 0.53) % 1); base = V((r * math.cos(q), r * math.sin(q), -45 + 35 * ((i * 0.29) % 1))); S_ = 18 + 14 * ((i * 0.71) % 1)
    for k in range(6):
        off = V((((k * 0.37 + i * 0.11) % 1 - 0.5) * 3.0, ((k * 0.61) % 1 - 0.5) * 1.6, ((k * 0.23) % 1) * 0.9)) * S_
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=S_ * (0.55 + 0.45 * ((k * 0.47 + i * 0.3) % 1)), location=base + off)
        c_ = bpy.context.active_object; c_.scale.z = 0.75; c_.data.materials.append(cm)
        d_ = c_.modifiers.new("뭉게", "DISPLACE"); tx = bpy.data.textures.new(f"뭉게{i}_{k}", "CLOUDS"); tx.noise_scale = S_ * 0.35; tx.noise_depth = 3; d_.texture = tx; d_.strength = S_ * 0.35
        for p in c_.data.polygons: p.use_smooth = True
# ── 카메라(인물은 허리 위까지만 — 얼굴·손 가까이는 찍지 않음, 사용자 결정 2026-12-09)
os.makedirs(outdir, exist_ok=True)
cd = bpy.data.cameras.new("cam"); cam = link(bpy.data.objects.new("cam", cd)); sc.camera = cam
cd.clip_end = 2000
sc.render.film_transparent = False; sc.view_settings.view_transform = opt("--색변환", "AgX"); sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
sc.cycles.samples = int(opt("--샘플", "48")); sc.cycles.use_denoising = True
rx, ry = (int(v) for v in opt("--크기", "960x540").split("x")); sc.render.resolution_x, sc.render.resolution_y = rx, ry
SHOTS = {   # 이름: (카메라 자리, 보는 곳, 렌즈 mm)
    "넓게": (V((-10.5, -11.5, 1.2)), V((0, 0.6, -0.2)), 26),
    "중간": (V((-3.4, -4.8, 1.25)), V((0, -0.1, 1.2)), 45),
    "아래": (V((-9.0, -7.5, -5.5)), V((0, 0.5, 0.4)), 24),
}
for sn in opt("--샷", "넓게,중간").split(","):
    loc, look, lens = SHOTS[sn]; cam.location = loc; cd.lens = lens
    cam.rotation_euler = (look - loc).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(outdir, f"{name}_{sn}.png"); bpy.ops.render.render(write_still=True); print("그림", sc.render.filepath)
if opt("--저장"): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--저장")))
