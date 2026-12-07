"""중세 유럽풍 실사 마을 (블렌더 Cycles, 그래픽카드 없이) — 사용자 2026-12-07 '이런 모습'(돌 1층 + 나무 골조 회벽 2층 + 기와 지붕, 자갈 광장·흙길·울타리·등불·우물·통·나무)
   모든 겉면 그림·물건은 Poly Haven(CC0, 상업 사용 가능) — models/polyhaven/_tex/<이름>/, models/polyhaven/<모델>/ 에 받아 둠
   집은 직접 조립: 돌벽 1층 → 앞뒤로 튀어나온 2층 회벽(지티) → 나무 골조(기둥·가로대·빗대) → 앞을 보는 박공지붕(기와) → 굴뚝·창·문
   사용: .bpy_venv/bin/python -I 실사3D/중세마을.py <결과.png> [--크기 960x540] [--샘플 32] [--저장 <마을.blend>] [--카메라 x,y,z,보는x,보는y,보는z,렌즈]
         [--풀 300] [--나무 1]"""
import bpy, bmesh, math, os, random, sys, json, urllib.request
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
PH = os.path.join(ROOT, "models", "polyhaven"); TX = os.path.join(PH, "_tex"); HD = os.path.join(PH, "_hdri")
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = a[0]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
W_, H_ = (int(v) for v in opt("--크기", "960x540").split("x")); SAMPLES = int(opt("--샘플", "32"))
CAM = [float(v) for v in opt("--카메라", "-3,-25,11,1,1,1.6,30").split(",")]
NGRASS = int(opt("--풀", "0")); TREES = opt("--나무", "1") == "1"
rng = random.Random(3)
_o = urllib.request.build_opener(); _o.addheaders = [("User-Agent", "asset-fetcher/1.0")]; urllib.request.install_opener(_o)
def api(p): return json.load(urllib.request.urlopen("https://api.polyhaven.com/" + p))

# ── 받기 ──
def get_tex(name):
    d = os.path.join(TX, name); os.makedirs(d, exist_ok=True); out = {}
    f = None
    for k in ("Diffuse", "nor_gl", "Rough"):
        p = os.path.join(d, f"{k}.jpg")
        if not os.path.exists(p):
            f = f or api(f"files/{name}"); urllib.request.urlretrieve(f[k]["1k"]["jpg"]["url"], p)
        out[k] = p
    return out
def get_model(name):
    d = os.path.join(PH, name)
    bl = [x for x in os.listdir(d) if x.endswith(".blend")] if os.path.isdir(d) else []
    if not bl:
        b = api(f"files/{name}")["blend"]["1k"]["blend"]; os.makedirs(d, exist_ok=True)
        urllib.request.urlretrieve(b["url"], os.path.join(d, os.path.basename(b["url"])))
        for k, v in b.get("include", {}).items():
            p = os.path.join(d, k); os.makedirs(os.path.dirname(p), exist_ok=True); urllib.request.urlretrieve(v["url"], p)
        bl = [os.path.basename(b["url"])]
    return os.path.join(d, bl[0])
def get_hdri(name):
    os.makedirs(HD, exist_ok=True); p = os.path.join(HD, f"{name}_1k.hdr")
    if not os.path.exists(p): urllib.request.urlretrieve(api(f"files/{name}")["hdri"]["1k"]["hdr"]["url"], p)
    return p

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W_, H_; sc.cycles.max_bounces = 4
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"

# ── 재질: 물체 자기 좌표(미터)로 겉면 그림을 깔아 UV 없이도 크기가 맞음 ──
def pbr(name, tex, tile=2.0, tint=(1, 1, 1), rough_mul=1.0, bump=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    bs = N["Principled BSDF"]; t = get_tex(tex)
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / tile,) * 3
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    def img(p, col):
        n = N.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(p, check_existing=True)
        n.image.colorspace_settings.name = "sRGB" if col else "Non-Color"; n.projection = "BOX"; n.projection_blend = 0.25
        L.new(mp.outputs["Vector"], n.inputs["Vector"]); return n
    dif = img(t["Diffuse"], True); mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1
    L.new(dif.outputs["Color"], mul.inputs[6]); mul.inputs[7].default_value = (*tint, 1); L.new(mul.outputs[2], bs.inputs["Base Color"])
    ro = img(t["Rough"], False); mr = N.new("ShaderNodeMath"); mr.operation = "MULTIPLY"; mr.inputs[1].default_value = rough_mul
    L.new(ro.outputs["Color"], mr.inputs[0]); L.new(mr.outputs[0], bs.inputs["Roughness"])
    no = img(t["nor_gl"], False); nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = bump
    L.new(no.outputs["Color"], nm.inputs["Color"]); L.new(nm.outputs["Normal"], bs.inputs["Normal"])
    return m
def flat(name, col, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; return m

M_STONE = pbr("돌벽", "rustic_stone_wall", 2.2, (0.95, 0.9, 0.85), bump=1.2)
M_PLASTER = pbr("회벽", "clay_plaster", 2.5, (1.15, 1.05, 0.88))
M_TIMBER = pbr("골조", "rough_wood", 1.2, (0.42, 0.3, 0.22), bump=0.8)
M_PLANK = pbr("판자", "wood_planks", 1.4, (0.6, 0.45, 0.32))
M_ROOF = pbr("기와", "clay_roof_tiles_02", 2.0, (0.62, 0.5, 0.42), bump=1.3)
M_GLASS = flat("유리", (0.02, 0.025, 0.03), 0.08)
M_WATER = flat("우물물", (0.01, 0.02, 0.02), 0.05)

# ── 모양 만들기 ──
LIB = bpy.data.collections.new("_부품"); sc.collection.children.link(LIB)
def box(name, size, loc, rot=(0, 0, 0), mat=None, parent=None):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    if mat: me.materials.append(mat)
    if parent: o.parent = parent
    return o
def prism(name, pts2d, depth, loc, rot, mat, parent=None):          # xz 평면 다각형을 y 로 두께
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    f = [bm.verts.new((x, -depth / 2, z)) for x, z in pts2d]; b = [bm.verts.new((x, depth / 2, z)) for x, z in pts2d]
    bm.faces.new(f[::-1]); bm.faces.new(b); n = len(pts2d)
    for i in range(n): bm.faces.new((f[i], f[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; me.materials.append(mat)
    if parent: o.parent = parent
    return o
def cyl(name, r, h, loc, mat, parent=None, verts=24, r2=None):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r2 if r2 is not None else r, depth=h)
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.location = loc; me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    if parent: o.parent = parent
    return o

# ── 집 ──
def house(name, x, y, rz, W=5.2, D=6.0, h1=2.7, h2=2.5, jet=0.3, pitch=52, chim=True, win_seed=0, balcony=False):
    r = random.Random(win_seed)
    P = bpy.data.objects.new(name, None); sc.collection.objects.link(P); P.location = (x, y, 0); P.rotation_euler = (0, 0, math.radians(rz))
    box("돌층", (W, D, h1), (0, 0, h1 / 2), mat=M_STONE, parent=P)
    WU, DU = W + 0.1, D + 2 * jet; ztop = h1 + h2
    box("회벽층", (WU, DU, h2), (0, 0, h1 + h2 / 2), mat=M_PLASTER, parent=P)
    box("들보", (WU + 0.14, DU + 0.14, 0.24), (0, 0, h1 + 0.1), mat=M_TIMBER, parent=P)
    box("도리", (WU + 0.1, DU + 0.1, 0.18), (0, 0, ztop - 0.07), mat=M_TIMBER, parent=P)
    # 들보 밑 받침 까치발(앞뒤 지티 아래)
    for sy in (-1, 1):
        for u in (-W / 2 + 0.25, 0, W / 2 - 0.25):
            box("까치발", (0.14, 0.42, 0.14), (u, sy * (D / 2 + 0.17), h1 - 0.12), (math.radians(-38 * sy), 0, 0), M_TIMBER, P)
    faces = {"앞": ((1, 0, 0), (0, -1, 0), DU / 2, WU), "뒤": ((-1, 0, 0), (0, 1, 0), DU / 2, WU),
             "오른": ((0, 1, 0), (1, 0, 0), WU / 2, DU), "왼": ((0, -1, 0), (-1, 0, 0), WU / 2, DU)}
    def on(face, u, z, size, prot=0.05, ang=0.0, mat=M_TIMBER, off=None):
        U, Nn, o0, _ = faces[face]; o0 = o0 if off is None else off
        rz_ = math.atan2(U[1], U[0]); loc = (U[0] * u + Nn[0] * (o0 + prot / 2), U[1] * u + Nn[1] * (o0 + prot / 2), z)
        return box("골조", (size[0], prot, size[1]), loc, (0, math.radians(ang), rz_), mat, P)
    def window(face, u, zc, w=0.75, h=1.0, off=None):
        on(face, u, zc, (w, h), 0.02, mat=M_GLASS, off=(off if off is not None else faces[face][2]) - 0.01)
        for dz in (-h / 2, h / 2): on(face, u, zc + dz, (w + 0.2, 0.1), 0.08, off=off)
        for du in (-w / 2, w / 2): on(face, u + du, zc, (0.1, h + 0.1), 0.08, off=off)
        on(face, u, zc, (w, 0.05), 0.06, off=off); on(face, u, zc, (0.05, h), 0.06, off=off)      # 창살 십자
        on(face, u, zc - h / 2 - 0.07, (w + 0.3, 0.07), 0.16, off=off)                           # 창턱
    for fn, (U, Nn, o0, span) in faces.items():
        n = max(2, round(span / 1.25)); us = [-span / 2 + 0.06 + i * (span - 0.12) / n for i in range(n + 1)]
        for u in us: on(fn, u, h1 + h2 / 2 + 0.05, (0.17, h2 - 0.1))                             # 기둥
        on(fn, 0, h1 + h2 * 0.5, (span - 0.1, 0.14))                                              # 가운데 가로대
        bays = list(range(n)); r.shuffle(bays); wins = set(bays[: max(1, n // 2)])
        for i in range(n):
            u0, u1 = us[i], us[i + 1]; bw = u1 - u0; uc = (u0 + u1) / 2
            if i in wins and bw > 0.9: window(fn, uc, h1 + h2 * 0.55, min(0.8, bw - 0.3), 1.0)
            else:
                for zz, sgn in ((h1 + h2 * 0.25, 1), (h1 + h2 * 0.75, -1)):                       # 빗대(X 자 반쪽씩)
                    L_ = math.hypot(bw, h2 / 2) - 0.1; ang = math.degrees(math.atan2(h2 / 2, bw)) * sgn * (1 if i % 2 else -1)
                    on(fn, uc, zz, (L_, 0.13), 0.045, ang)
    # 1층 문·창(돌벽)
    on("앞", W * 0.18, 1.05, (1.05, 2.1), 0.07, mat=M_PLANK, off=D / 2)
    for du in (-0.6, 0.6): on("앞", W * 0.18 + du, 1.1, (0.16, 2.25), 0.12, off=D / 2)
    on("앞", W * 0.18, 2.25, (1.4, 0.2), 0.14, off=D / 2)
    window("앞", -W * 0.25, 1.5, 0.7, 0.8, off=D / 2)
    window("오른", r.uniform(-1, 1), 1.5, 0.6, 0.75, off=W / 2); window("왼", r.uniform(-1, 1), 1.5, 0.6, 0.75, off=W / 2)
    # 박공지붕: 앞을 보는 박공, 용마루는 앞뒤(y) 방향
    p = math.radians(pitch); ov = 0.45; half = WU / 2 + ov; rise = (WU / 2) * math.tan(p); t = 0.16; Ld = DU + 0.9
    for s in (1, -1):
        Ls = half / math.cos(p); cx = s * half / 2; cz = ztop + rise - (half / 2) * math.tan(p)
        nx, nz = s * math.sin(p), math.cos(p)
        box("지붕", (Ls + 0.1, Ld, t), (cx + nx * t / 2, 0, cz + nz * t / 2), (0, s * p, 0), M_ROOF, P)
        box("처마판", (0.06, Ld, 0.22), (s * (half + 0.02), 0, ztop + rise - half * math.tan(p) - 0.02), (0, s * p, 0), M_TIMBER, P)
    box("용마루", (0.32, Ld + 0.05, 0.22), (0, 0, ztop + rise + 0.2), mat=M_ROOF, parent=P)
    tri = [(-WU / 2, 0), (WU / 2, 0), (0, rise)]
    for sy in (-1, 1):
        yy = sy * (DU / 2 - 0.05)
        prism("박공벽", tri, 0.1, (0, yy, ztop), (0, 0, 0), M_PLASTER, P)
        yo = sy * (DU / 2 + 0.03)
        box("마룻대공", (0.16, 0.08, rise - 0.1), (0, yo, ztop + (rise - 0.1) / 2), mat=M_TIMBER, parent=P)
        for s in (1, -1):
            L_ = math.hypot(WU / 2, rise); box("박공서까래", (L_ + 0.3, 0.1, 0.2), (s * WU / 4, sy * (DU / 2 + 0.06), ztop + rise / 2 + 0.05), (0, s * p, 0), M_TIMBER, P)
        box("박공가로대", (WU * 0.55, 0.08, 0.13), (0, yo, ztop + rise * 0.42), mat=M_TIMBER, parent=P)
        # 박공 창
        gz = ztop + rise * 0.2 + 0.05
        box("박공창유리", (0.5, 0.03, 0.55), (0, sy * (DU / 2 + 0.005), gz), mat=M_GLASS, parent=P)
        box("박공창틀", (0.66, 0.08, 0.08), (0, yo, gz - 0.3), mat=M_TIMBER, parent=P); box("박공창틀", (0.66, 0.08, 0.08), (0, yo, gz + 0.3), mat=M_TIMBER, parent=P)
    if chim:
        cxp, cyp = W * 0.22, D * 0.2; ch = ztop + rise + 0.9
        box("굴뚝", (0.7, 0.7, ch), (cxp, cyp, ch / 2), mat=M_STONE, parent=P); box("굴뚝갓", (0.86, 0.86, 0.12), (cxp, cyp, ch), mat=M_STONE, parent=P)
    if balcony:   # 2층 앞 작은 발코니
        yb = -(DU / 2 + 0.45); zb = h1 + 0.25
        box("발코니바닥", (1.8, 0.8, 0.1), (-W * 0.18, yb + 0.05, zb), mat=M_PLANK, parent=P)
        box("발코니난간", (1.8, 0.07, 0.07), (-W * 0.18, yb - 0.33, zb + 0.95), mat=M_TIMBER, parent=P)
        for k in range(9): box("난간살", (0.05, 0.05, 0.9), (-W * 0.18 - 0.85 + k * 0.2125, yb - 0.33, zb + 0.5), mat=M_TIMBER, parent=P)
        for k in (-1, 1): box("발코니받침", (0.12, 0.7, 0.12), (-W * 0.18 + k * 0.75, yb + 0.1, zb - 0.3), (math.radians(35), 0, 0), M_TIMBER, P)
    return P

# ── 땅: 풀 · 흙길 · 자갈 광장 (가림 그림을 numpy 로 그려 섞음) ──
import numpy as np
S = 90.0; R = 512
yy_, xx_ = np.mgrid[0:R, 0:R]; X = (xx_ / (R - 1) - 0.5) * S; Y = (yy_ / (R - 1) - 0.5) * S
def seg_dist(px, py, pts):
    d = np.full(px.shape, 1e9)
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        vx, vy = x1 - x0, y1 - y0; tt = np.clip(((px - x0) * vx + (py - y0) * vy) / (vx * vx + vy * vy), 0, 1)
        d = np.minimum(d, np.hypot(px - x0 - tt * vx, py - y0 - tt * vy))
    return d
PATHS = [[(0.5, -45), (0.8, -24), (0, -12), (0, -3)], [(-45, -10), (-22, -8), (-9, -5), (-2, -2)], [(45, 2), (24, 1), (9, -1), (2, -1)], [(0, 4), (-3, 10), (-5, 24), (-6, 45)]]
d = np.min([seg_dist(X, Y, p) for p in PATHS], axis=0)
dirt = np.clip((2.4 - d) / 1.2, 0, 1)
plaza = np.clip((1 - ((X / 8.5) ** 2 + ((Y + 2) / 6.5) ** 2)) * 3.0, 0, 1)
mask = np.zeros((R, R, 4), np.float32); mask[..., 0] = np.maximum(dirt, plaza * 0.6); mask[..., 1] = plaza; mask[..., 3] = 1
im = bpy.data.images.new("땅가림", R, R, float_buffer=True); im.pixels.foreach_set(mask.ravel()); im.update(); im.pack(); im.colorspace_settings.name = "Non-Color"
me = bpy.data.meshes.new("땅"); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=120, y_segments=120, size=S / 2)
uvl = bm.loops.layers.uv.new()
for f in bm.faces:
    for l in f.loops: l[uvl].uv = (l.vert.co.x / S + 0.5, l.vert.co.y / S + 0.5)
noise_h = lambda x, y: 0.12 * math.sin(x * 0.21) * math.cos(y * 0.17) + 0.06 * math.sin(x * 0.53 + y * 0.31)
for v in bm.verts:
    i_ = int((v.co.y / S + 0.5) * (R - 1)); j_ = int((v.co.x / S + 0.5) * (R - 1)); flat_ = max(mask[i_, j_, 0], mask[i_, j_, 1])
    far = min(1.0, max(0.0, (math.hypot(v.co.x, v.co.y) - 22) / 20))
    v.co.z = noise_h(v.co.x, v.co.y) * (1 - flat_) + far * 2.5 * (0.5 + 0.5 * math.sin(v.co.x * 0.08 + 1.3))
bm.to_mesh(me); bm.free()
for pg in me.polygons: pg.use_smooth = True
ground = bpy.data.objects.new("땅", me); sc.collection.objects.link(ground)
gm = bpy.data.materials.new("땅재질"); gm.use_nodes = True; nt = gm.node_tree; N = nt.nodes; L = nt.links; bs = N["Principled BSDF"]
tc = N.new("ShaderNodeTexCoord"); mk = N.new("ShaderNodeTexImage"); mk.image = im; L.new(tc.outputs["UV"], mk.inputs["Vector"])
sep = N.new("ShaderNodeSeparateColor"); L.new(mk.outputs["Color"], sep.inputs["Color"])
nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 8; L.new(tc.outputs["Object"], nz.inputs["Vector"])
def layer(tex, tile, tint):
    t_ = get_tex(tex); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / tile,) * 3; L.new(tc.outputs["Object"], mp.inputs["Vector"])
    out = []
    for k, col in (("Diffuse", True), ("Rough", False), ("nor_gl", False)):
        n = N.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(t_[k], check_existing=True); n.image.colorspace_settings.name = "sRGB" if col else "Non-Color"
        L.new(mp.outputs["Vector"], n.inputs["Vector"]); out.append(n.outputs["Color"])
    mu = N.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs["Factor"].default_value = 1; L.new(out[0], mu.inputs[6]); mu.inputs[7].default_value = (*tint, 1)
    return mu.outputs[2], out[1], out[2]
G = layer("leafy_grass", 2.5, (0.62, 0.85, 0.42)); Dt = layer("dirt", 3.0, (1.0, 0.92, 0.8)); C = layer("cobblestone_floor_01", 2.2, (1.0, 0.95, 0.88))
def edge(fac_socket, lo, hi):   # 가림 + 얼룩 → 부드럽고 들쭉날쭉한 경계
    ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; L.new(fac_socket, ad.inputs[0])
    sb = N.new("ShaderNodeMath"); sb.operation = "SUBTRACT"; L.new(nz.outputs["Fac"], sb.inputs[0]); sb.inputs[1].default_value = 0.5
    L.new(sb.outputs[0], ad.inputs[1]); mr = N.new("ShaderNodeMapRange"); mr.inputs[1].default_value = lo; mr.inputs[2].default_value = hi
    L.new(ad.outputs[0], mr.inputs[0]); return mr.outputs[0]
fd = edge(sep.outputs["Red"], 0.35, 0.65); fc = edge(sep.outputs["Green"], 0.45, 0.6)
def mixc(f, A, B, kind="RGBA"):
    m = N.new("ShaderNodeMix"); m.data_type = kind; L.new(f, m.inputs["Factor"])
    ia, ib = (6, 7) if kind == "RGBA" else (2, 3)
    L.new(A, m.inputs[ia]); L.new(B, m.inputs[ib]); return m.outputs[2 if kind == "RGBA" else 0]
col = mixc(fc, mixc(fd, G[0], Dt[0]), C[0]); ro = mixc(fc, mixc(fd, G[1], Dt[1]), C[1]); nn = mixc(fc, mixc(fd, G[2], Dt[2]), C[2])
L.new(col, bs.inputs["Base Color"]); sepr = N.new("ShaderNodeSeparateColor"); L.new(ro, sepr.inputs["Color"]); L.new(sepr.outputs["Red"], bs.inputs["Roughness"])
nmap = N.new("ShaderNodeNormalMap"); nmap.inputs["Strength"].default_value = 1.2; L.new(nn, nmap.inputs["Color"]); L.new(nmap.outputs["Normal"], bs.inputs["Normal"])
me.materials.append(gm)
def ground_z(x, y):
    i_ = int(min(R - 1, max(0, (y / S + 0.5) * (R - 1)))); j_ = int(min(R - 1, max(0, (x / S + 0.5) * (R - 1))))
    flat_ = max(mask[i_, j_, 0], mask[i_, j_, 1]); far = min(1.0, max(0.0, (math.hypot(x, y) - 22) / 20))
    return noise_h(x, y) * (1 - flat_) + far * 2.5 * (0.5 + 0.5 * math.sin(x * 0.08 + 1.3))
def is_path(x, y, pad=0.0):
    i_ = int(min(R - 1, max(0, (y / S + 0.5) * (R - 1)))); j_ = int(min(R - 1, max(0, (x / S + 0.5) * (R - 1))))
    return max(mask[i_, j_, 0], mask[i_, j_, 1]) > 0.05 - pad

# ── 집 배치 ──
HOUSES = [("집1", -8.5, 3.0, -22, 5.4, 6.4, True, True), ("집2", 8.0, 3.5, 24, 5.8, 6.8, True, False), ("집3", -16.0, 12.5, -10, 5.0, 6.0, True, False),
          ("집4", 15.5, -6.5, 70, 5.0, 5.6, True, False), ("집5", 2.5, 15.0, 5, 6.2, 6.6, True, False), ("집6", -15.5, -9.0, -75, 4.6, 5.4, False, False),
          ("집7", 13.0, 14.0, 30, 5.2, 6.0, True, False)]
for i, (nm, x, y, rz, w, dd, chim, balc) in enumerate(HOUSES):
    P = house(nm, x, y, rz, w, dd, h1=2.6 + 0.2 * (i % 2), h2=2.4 + 0.15 * (i % 3), pitch=50 + 4 * (i % 3), chim=chim, win_seed=i, balcony=balc)
    P.location.z = ground_z(x, y) - 0.15

# ── 물건 (Poly Haven) : 한 번만 불러와 여러 곳에 겹쳐 둠(인스턴스) ──
def lib(name):
    c = bpy.data.collections.get("부품_" + name)
    if c: return c
    path = get_model(name); c = bpy.data.collections.new("부품_" + name); LIB.children.link(c)
    with bpy.data.libraries.load(path, link=False) as (src, dst): dst.objects = list(src.objects)
    for o in dst.objects:
        if o and o.type in ("MESH", "EMPTY", "CURVE"): c.objects.link(o)
    mn = [min((o.matrix_world @ Vector(v)).z for v in o.bound_box) for o in c.objects if o.type == "MESH"]
    c.instance_offset = (0, 0, min(mn) if mn else 0)
    return c
def put(name, x, y, rz=None, s=1.0, z=None):
    c = lib(name); e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.instance_type = "COLLECTION"; e.instance_collection = c
    e.location = (x, y, ground_z(x, y) if z is None else z); e.rotation_euler = (0, 0, rng.uniform(0, 6.28) if rz is None else rz); e.scale = (s,) * 3; return e
LIB.hide_render = False
bpy.context.view_layer.layer_collection.children["_부품"].exclude = True     # 원본 부품은 숨기고 인스턴스만 보임

# 통·상자·양동이 (집 앞)
for (x, y) in [(-5.0, 0.2), (-5.6, -0.4), (4.6, 0.0), (5.3, 0.8), (11.5, -3.8), (-12.5, 8.8)]: put("wine_barrel_01", x + rng.uniform(-.2, .2), y, s=rng.uniform(0.9, 1.05))
for (x, y) in [(-6.2, 0.9), (5.8, -0.6), (12.3, -4.6), (4.0, 0.9)]: put("wooden_crate_01", x, y, s=0.9)
put("wooden_crate_02", 5.9, -0.5, z=ground_z(5.8, -0.6) + 0.33, s=0.85); put("wooden_bucket_01", -3.2, -6.6); put("wine_barrel_01", 9.8, -1.2, rz=1.2)
for (x, y, s) in [(-10.5, -14, 0.9), (14, -16, 0.7), (-21, 2, 1.2), (19, 9, 1.0), (-6, -20, 0.6), (7, -21, 0.8)]: put("boulder_01", x, y, s=s)
put("tree_stump_01", -11.5, -4.5); put("tree_stump_02", 10.5, -12.5)

# 우물 (광장 앞 왼쪽)
wx, wy = -3.6, -7.5; wz = ground_z(wx, wy)
cyl("우물돌", 1.0, 0.85, (wx, wy, wz + 0.42), M_STONE, verts=32); cyl("우물물", 0.78, 0.05, (wx, wy, wz + 0.7), M_WATER, verts=32)
for k in (-1, 1): box("우물기둥", (0.16, 0.16, 2.1), (wx + k * 0.95, wy, wz + 1.05), mat=M_TIMBER)
box("우물도르래", (2.1, 0.14, 0.14), (wx, wy, wz + 1.95), mat=M_TIMBER)
for s_ in (1, -1): box("우물지붕", (0.95, 2.6, 0.08), (wx + s_ * 0.42, wy, wz + 2.35), (0, s_ * math.radians(38), 0), M_PLANK)
put("wooden_bucket_02", wx + 0.3, wy, z=wz + 1.25, s=1.0)

# 울타리 (길 따라 나무 기둥 + 가로대 2줄, 살짝 비뚤게)
def fence(pts, gap=2.0):
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        L_ = math.hypot(x1 - x0, y1 - y0); n = max(1, int(L_ / gap)); ang = math.atan2(y1 - y0, x1 - x0)
        for k in range(n + 1):
            x = x0 + (x1 - x0) * k / n; y = y0 + (y1 - y0) * k / n; z = ground_z(x, y)
            box("울타리기둥", (0.13, 0.13, 1.15), (x, y, z + 0.5), (rng.uniform(-.05, .05), rng.uniform(-.05, .05), ang), M_TIMBER)
            if k < n:
                xm, ym = x + (x1 - x0) / n / 2, y + (y1 - y0) / n / 2; zm = ground_z(xm, ym)
                for hz in (0.45, 0.85): box("울타리가로대", (L_ / n + 0.15, 0.07, 0.1), (xm, ym, zm + hz + rng.uniform(-.03, .03)), (rng.uniform(-.03, .03), 0, ang), M_TIMBER)
fence([(3.4, -30), (3.6, -20), (3.4, -12.5)]); fence([(-3.4, -30), (-3.6, -21), (-4.2, -13)]); fence([(11, -9.5), (20, -9), (28, -8)])
fence([(-24, -12.5), (-16, -12), (-9, -10.5)]); fence([(-6, 8.5), (-8, 14)])

# 등불 기둥 (나무 기둥 + 팔 + 등불)
for (x, y, rz) in [(3.0, -10.5, math.pi), (-2.9, -15.5, 0), (9.6, -2.0, 2.4), (-9.0, -4.0, 0.5)]:
    z = ground_z(x, y); box("등불기둥", (0.16, 0.16, 2.8), (x, y, z + 1.4), mat=M_TIMBER)
    ax, ay = x + 0.45 * math.cos(rz), y + 0.45 * math.sin(rz); box("등불팔", (0.75, 0.1, 0.1), ((x + ax) / 2, (y + ay) / 2, z + 2.65), (0, 0, rz), M_TIMBER)
    put("Lantern_01", ax, ay, rz=rz, z=z + 2.1, s=1.8)

# 나무 · 고사리 · 풀
if TREES:
    spots = [(-22, 18), (-6, 22), (10, 24), (22, 16), (-31, 9), (27, 4), (-12, 26), (20, 28), (-24, 30), (2, 32), (28, 20), (-30, 12)]
    for k, (x, y) in enumerate(spots): put(["island_tree_01", "island_tree_02", "island_tree_03"][k % 3], x + rng.uniform(-2, 2), y + rng.uniform(-2, 2), s=rng.uniform(1.8, 2.6))
for _ in range(40):
    x, y = rng.uniform(-28, 28), rng.uniform(-30, 20)
    if not is_path(x, y, 0.04) and all(math.hypot(x - hx, y - hy) > 5 for _, hx, hy, *_r in HOUSES): put("fern_02", x, y, s=rng.uniform(0.5, 0.9))
placed = 0
while placed < NGRASS:
    x, y = rng.uniform(-30, 30), rng.uniform(-32, 26)
    if is_path(x, y, 0.04) or any(math.hypot(x - hx, y - hy) < 4.5 for _, hx, hy, *_r in HOUSES): continue
    put("grass_medium_01" if placed % 2 else "grass_medium_02", x, y, s=rng.uniform(0.35, 0.55)); placed += 1

# ── 빛: 저녁 들판 하늘(HDR) + 따뜻한 해 ──
w = bpy.data.worlds.new("세상"); sc.world = w; w.use_nodes = True; wn = w.node_tree; wn.nodes.clear()
env = wn.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(get_hdri("dry_orchard_meadow"))
bg = wn.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = 0.7; outw = wn.nodes.new("ShaderNodeOutputWorld")
wn.links.new(env.outputs["Color"], bg.inputs["Color"]); wn.links.new(bg.outputs["Background"], outw.inputs["Surface"])
sun = bpy.data.objects.new("해", bpy.data.lights.new("해", "SUN")); sc.collection.objects.link(sun)
sun.data.energy = 3.4; sun.data.color = (1.0, 0.86, 0.68); sun.data.angle = math.radians(1.5); sun.rotation_euler = (math.radians(58), 0, math.radians(-38))

cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam); sc.camera = cam
cam.location = CAM[:3]; cam.rotation_euler = (Vector(CAM[3:6]) - Vector(CAM[:3])).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = CAM[6]
cam.data.clip_end = 500
sc.render.filepath = os.path.abspath(OUT); bpy.ops.render.render(write_still=True); print("→", OUT)
if "--저장" in a: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--저장", "")))
