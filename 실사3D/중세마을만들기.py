"""중세 유럽풍 실사 마을 (블렌더 Cycles, 그래픽카드 없이) — 사용자 2026-12-07 '이런 모습'(돌 1층 + 나무 골조 회벽 2층 + 기와 지붕, 자갈 광장·흙길·울타리·등불·우물·통·나무)
   모든 겉면 그림·물건은 Poly Haven(CC0, 상업 사용 가능) — models/polyhaven/_tex/<이름>/, models/polyhaven/<모델>/ 에 받아 둠
   집은 직접 조립: 돌벽 1층 → 앞뒤로 튀어나온 2층 회벽(지티) → 나무 골조(기둥·가로대·빗대) → 앞을 보는 박공지붕(기와) → 굴뚝·창·문
   사용: .bpy_venv/bin/python -I 실사3D/중세마을만들기.py <결과.png> [--크기 960x540] [--샘플 32] [--저장 <마을.blend>] [--카메라 x,y,z,보는x,보는y,보는z,렌즈]
         [--풀 0] [--나무 1] [--반바퀴 5] [--저녁] [--해방향 35] [--세월 1.0] [--환상] [--환상빛] [--빛번짐 0.45] [--하늘밝기 0.45] [--인물 <glb> --인물자리 x,y,도]"""
import bpy, bmesh, math, os, random, sys, json, urllib.request
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
PH = os.path.join(ROOT, "models", "polyhaven"); TX = os.path.join(PH, "_tex"); HD = os.path.join(PH, "_hdri")
STAGE = globals().get("STAGE_ARGS") is not None      # 기타샷.py 의 무대로 불림(--무대 중세마을): 장면·카메라·찍기는 기타샷이 함
a = list(STAGE_ARGS) if STAGE else (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
OUT = None if STAGE else a[0]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
W_, H_ = (int(v) for v in opt("--크기", "960x540").split("x")); SAMPLES = int(opt("--샘플", "32"))
CAM = None if STAGE else [float(v) for v in opt("--카메라", "-3,-25,11,1,1,1.6,30").split(",")]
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

if not STAGE: bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; _OBJS0 = set(bpy.data.objects)
if not STAGE:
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

AGE = float(opt("--세월", "1.0"))   # 세월의 흔적(사용자 2026-12-07 '마을 건물도 세월의 흔적이'): 0 = 새 집, 1 = 오래된 집
def wear(m, kind):
    """겉면에 낡은 흔적을 덧입힘 — 얼룩·때, 빗물 자국(세로 줄), 밑동 습기, 회벽 떨어져 돌 드러남, 지붕 이끼, 나무 잿빛 바램"""
    if AGE <= 0: return m
    nt = m.node_tree; N = nt.nodes; L = nt.links; bs = N["Principled BSDF"]
    src = bs.inputs["Base Color"].links[0].from_socket; rsrc = bs.inputs["Roughness"].links[0].from_socket
    tc = N.new("ShaderNodeTexCoord"); geo = N.new("ShaderNodeNewGeometry")
    def noise(scale, detail=6, stretch=(1, 1, 1), rough=0.6):
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = stretch; L.new(geo.outputs["Position"], mp.inputs["Vector"])
        n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail; n.inputs["Roughness"].default_value = rough
        L.new(mp.outputs["Vector"], n.inputs["Vector"]); return n.outputs["Fac"]
    def ramp(f, lo, hi, amt):
        mr = N.new("ShaderNodeMapRange"); mr.inputs[1].default_value = lo; mr.inputs[2].default_value = hi; mr.inputs[3].default_value = 0; mr.inputs[4].default_value = amt * AGE
        L.new(f, mr.inputs[0]); return mr.outputs[0]
    def mix(fac, a_, col=None, b_=None, mode="MIX"):
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = mode; L.new(fac, mx.inputs["Factor"]); L.new(a_, mx.inputs[6])
        if b_ is not None: L.new(b_, mx.inputs[7])
        else: mx.inputs[7].default_value = (*col, 1)
        return mx.outputs[2]
    def add(x, y):
        m_ = N.new("ShaderNodeMath"); m_.operation = "ADD"; m_.use_clamp = True; L.new(x, m_.inputs[0]); L.new(y, m_.inputs[1]); return m_.outputs[0]
    c = src
    if kind == "회벽":   # 회벽이 군데군데 떨어져 안쪽 돌이 드러남
        t = get_tex("rustic_stone_wall"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / 1.6,) * 3; L.new(tc.outputs["Object"], mp.inputs["Vector"])
        im = N.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(t["Diffuse"], check_existing=True); im.projection = "BOX"; im.projection_blend = 0.25; L.new(mp.outputs["Vector"], im.inputs["Vector"])
        sp = ramp(noise(0.9, 8, rough=0.7), 0.6, 0.63, 1.0); c = mix(sp, c, b_=im.outputs["Color"])
    if kind == "기와":   # 기와 사이 이끼(초록) + 색 바램
        mo = ramp(noise(1.3, 10, rough=0.75), 0.52, 0.68, 0.75); c = mix(mo, c, (0.16, 0.2, 0.07))
        c = mix(ramp(noise(0.35, 3), 0.3, 0.7, 0.35), c, (0.42, 0.38, 0.33))
    if kind == "나무":   # 햇볕·비에 잿빛으로 바랜 나무
        c = mix(ramp(noise(0.8, 4), 0.2, 0.8, 0.55), c, (0.33, 0.31, 0.28))
    # 공통: 얼룩진 때(검고 누런), 빗물 세로 줄, 땅에서 올라온 습기(밑동 어둡고 푸르스름)
    c = mix(ramp(noise(0.55, 8), 0.42, 0.72, 0.7), c, (0.45, 0.4, 0.33), mode="MULTIPLY")
    if kind in ("회벽", "돌"):
        c = mix(ramp(noise(2.2, 4, stretch=(1, 1, 0.12)), 0.5, 0.72, 0.55), c, (0.55, 0.52, 0.46), mode="MULTIPLY")
        sz = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sz.inputs[0])
        damp = N.new("ShaderNodeMapRange"); damp.inputs[1].default_value = 1.1; damp.inputs[2].default_value = 0.05; damp.inputs[3].default_value = 0; damp.inputs[4].default_value = 0.7 * AGE
        L.new(add(sz.outputs["Z"], ramp(noise(1.5, 4), 0, 1, 0.5)), damp.inputs[0])
        c = mix(damp.outputs[0], c, (0.4, 0.43, 0.34), mode="MULTIPLY")
    L.new(c, bs.inputs["Base Color"])
    rr = N.new("ShaderNodeMath"); rr.operation = "ADD"; rr.use_clamp = True; rr.inputs[1].default_value = 0.12 * AGE; L.new(rsrc, rr.inputs[0]); L.new(rr.outputs[0], bs.inputs["Roughness"])
    return m
M_STONE = wear(pbr("돌벽", "rustic_stone_wall", 2.2, (0.95, 0.9, 0.85), bump=1.2), "돌")
M_PLASTER = wear(pbr("회벽", "clay_plaster", 2.5, (1.15, 1.05, 0.88)), "회벽")
M_TIMBER = wear(pbr("골조", "rough_wood", 1.2, (0.42, 0.3, 0.22), bump=0.8), "나무")
M_PLANK = wear(pbr("판자", "wood_planks", 1.4, (0.6, 0.45, 0.32)), "나무")
M_ROOF = wear(pbr("기와", "clay_roof_tiles_02", 2.0, (0.62, 0.5, 0.42), bump=1.3), "기와")
M_GLASS = flat("유리", (0.02, 0.025, 0.03), 0.08)
M_WATER = flat("우물물", (0.01, 0.02, 0.02), 0.05)
M_IRON = flat("검은쇠", (0.025, 0.022, 0.02), 0.45, 0.8)
M_LAMP = flat("등불유리", (1.0, 0.75, 0.45), 0.2); _b = M_LAMP.node_tree.nodes["Principled BSDF"]; _b.inputs["Emission Color"].default_value = (1.0, 0.6, 0.28, 1); _b.inputs["Emission Strength"].default_value = 0.5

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
S = 160.0; R = 768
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
me = bpy.data.meshes.new("땅"); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=160, y_segments=160, size=S / 2)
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
bs.inputs["Specular IOR Level"].default_value = 0.15   # 멀리 비스듬히 볼 때 풀밭이 하얗게 번쩍이지 않게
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
    pts = [o.matrix_world @ Vector(v) for o in c.objects if o.type == "MESH" for v in o.bound_box]   # 바닥 가운데를 기준점으로 (등불이 기둥 팔에서 떨어져 보였음)
    c.instance_offset = ((min(p.x for p in pts) + max(p.x for p in pts)) / 2, (min(p.y for p in pts) + max(p.y for p in pts)) / 2, min(p.z for p in pts)) if pts else (0, 0, 0)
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
    lz = z + 2.6 - 0.22                                                   # 팔 끝에 매단 등불: 사슬 + 쇠 틀 + 빛나는 유리 + 지붕
    box("등불사슬", (0.02, 0.02, 0.14), (ax, ay, lz + 0.17), mat=M_IRON); box("등불틀", (0.24, 0.24, 0.03), (ax, ay, lz - 0.16), (0, 0, rz), M_IRON)
    for dx_, dy_ in ((-1, -1), (-1, 1), (1, -1), (1, 1)): box("등불기둥살", (0.025, 0.025, 0.3), (ax + 0.1 * dx_, ay + 0.1 * dy_, lz), mat=M_IRON)
    box("등불유리", (0.19, 0.19, 0.28), (ax, ay, lz), mat=M_LAMP).name = "Lantern_01빛"; cyl("등불지붕", 0.18, 0.12, (ax, ay, lz + 0.2), M_IRON, verts=4, r2=0.02)

# 나무 · 고사리 · 풀
if TREES:
    spots = [(-22, 18), (-6, 22), (10, 24), (22, 16), (-22, 27), (25, 31), (-12, 26), (20, 28), (-24, 30), (2, 32), (30, 22), (-34, 22)]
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
EVE = "--저녁" in a
if EVE:   # 저녁 무렵: 해가 낮게(9°) 주황빛, 하늘은 어둡게, 창문·등불에 불빛
    bg.inputs["Strength"].default_value = 0.16; sun.data.energy = 1.6; sun.data.color = (1.0, 0.55, 0.28); sun.data.angle = math.radians(3)
    sun.rotation_euler = (math.radians(81), 0, math.radians(float(opt("--해방향", "35"))))
    M_GLASS.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1.0, 0.55, 0.22, 1)
    M_GLASS.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.4
    _b.inputs["Emission Strength"].default_value = 12
    for e in [o_ for o_ in sc.objects if o_.name.startswith("Lantern_01빛")]:
        lt = bpy.data.objects.new("등불빛", bpy.data.lights.new("등불빛", "POINT")); sc.collection.objects.link(lt)
        lt.data.energy = 60; lt.data.color = (1.0, 0.6, 0.3); lt.data.shadow_soft_size = 0.05; lt.location = e.location - Vector((0, 0, 0.02))

FANTASY = "--환상" in a
if FANTASY:   # 환타지 분위기(사용자 2026-12-07 '환타지스러움 추가'): 반딧불·빛 알갱이, 하늘로 오르는 종이 등불, 빛나는 버섯, 빛나는 우물, 보랏빛 하늘 + 큰 달, 빛번짐
    def em(name, col, k):
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = k; return m
    def spheres(name, pts, mat, seg=6):   # 작은 공 여러 개를 한 물체로 (가볍게)
        me = bpy.data.meshes.new(name); bm = bmesh.new()
        for (x, y, z, r) in pts:
            g = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(3, seg // 2), radius=r)
            for v in g["verts"]: v.co += Vector((x, y, z))
        bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(mat)
        o.visible_shadow = False; return o
    fr = random.Random(11); HC = [(hx, hy) for _, hx, hy, *_r in HOUSES]
    def free_spot(rad, pad=4.6):
        while True:
            x, y = fr.uniform(-rad, rad), fr.uniform(-rad, rad * 0.9)
            if all(math.hypot(x - hx, y - hy) > pad for hx, hy in HC): return x, y
    if "--환상빛" in a:   # 반딧불·빛알·하늘 등불·빛나는 버섯·빛나는 우물 — 사용자 2026-12-07 '환타지조명삭제' 로 기본은 뺌(켜려면 --환상빛)
        # 반딧불 (금빛·하늘빛)
        for nm, col, k, cnt in (("반딧불_금", (1.0, 0.72, 0.3), 30, 170), ("반딧불_하늘", (0.35, 0.85, 1.0), 25, 90)):
            pts = []
            for _ in range(cnt):
                x, y = free_spot(24); pts.append((x, y, ground_z(x, y) + fr.uniform(0.3, 3.5), fr.uniform(0.018, 0.04)))
            spheres(nm, pts, em(nm, col, k))
        for _ in range(7):   # 몇 개는 진짜 빛을 내 둘레를 물들임
            x, y = free_spot(14); lt = bpy.data.objects.new("빛알", bpy.data.lights.new("빛알", "POINT")); sc.collection.objects.link(lt)
            lt.data.energy = 25; lt.data.color = fr.choice([(1.0, 0.7, 0.3), (0.4, 0.85, 1.0), (0.8, 0.5, 1.0)]); lt.data.shadow_soft_size = 0.1
            lt.location = (x, y, ground_z(x, y) + fr.uniform(0.8, 2.5)); spheres("빛알공", [(*lt.location, 0.06)], em("빛알재질", lt.data.color[:], 40))
        # 하늘로 오르는 종이 등불
        me = bpy.data.meshes.new("하늘등불"); bm = bmesh.new()
        for _ in range(45):
            x, y = fr.uniform(-30, 30), fr.uniform(0, 55); z = fr.uniform(5, 22); r_ = fr.uniform(0.25, 0.4)
            g = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=r_ * 0.8, radius2=r_, depth=r_ * 1.8)
            for v in g["verts"]: v.co += Vector((x, y, z))
        bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("하늘등불", me); sc.collection.objects.link(o); me.materials.append(em("등불종이", (1.0, 0.5, 0.18), 18)); o.visible_shadow = False
        # 빛나는 버섯 (집 둘레·나무 밑)
        stem = flat("버섯대", (0.85, 0.82, 0.72), 0.6); caps = [em("버섯갓_하늘", (0.2, 0.8, 1.0), 6), em("버섯갓_보라", (0.7, 0.35, 1.0), 6)]
        for k_ in range(26):
            hx, hy = HC[k_ % len(HC)]; ang = fr.uniform(0, 6.28); d_ = fr.uniform(3.9, 5.2); cx_, cy_ = hx + d_ * math.cos(ang), hy + d_ * math.sin(ang)
            if is_path(cx_, cy_, 0.04): continue
            cap = caps[k_ % 2]
            for _ in range(fr.randint(3, 6)):
                x, y = cx_ + fr.uniform(-0.4, 0.4), cy_ + fr.uniform(-0.4, 0.4); z = ground_z(x, y); h = fr.uniform(0.15, 0.45); r_ = h * fr.uniform(0.45, 0.7)
                cyl("버섯대", r_ * 0.22, h, (x, y, z + h / 2), stem, verts=8); c_ = cyl("버섯갓", r_, r_ * 0.55, (x, y, z + h + r_ * 0.2), cap, verts=16, r2=r_ * 0.15)
            lt = bpy.data.objects.new("버섯빛", bpy.data.lights.new("버섯빛", "POINT")); sc.collection.objects.link(lt); lt.data.energy = 6; lt.data.color = cap.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value[:3]
            lt.location = (cx_, cy_, ground_z(cx_, cy_) + 0.35)
        # 빛나는 우물물
        bw = M_WATER.node_tree.nodes["Principled BSDF"]; bw.inputs["Emission Color"].default_value = (0.2, 0.75, 1.0, 1); bw.inputs["Emission Strength"].default_value = 4
        lt = bpy.data.objects.new("우물빛", bpy.data.lights.new("우물빛", "POINT")); sc.collection.objects.link(lt); lt.data.energy = 80; lt.data.color = (0.3, 0.8, 1.0); lt.location = (wx, wy, wz + 1.0)
    # 하늘: 카메라에는 보랏빛 노을 그러데이션(+별), 빛은 HDR 을 보랏빛으로 물들여
    tcw = wn.nodes.new("ShaderNodeTexCoord"); sep_ = wn.nodes.new("ShaderNodeSeparateXYZ"); wn.links.new(tcw.outputs["Generated"], sep_.inputs[0])
    cr = wn.nodes.new("ShaderNodeValToRGB"); wn.links.new(sep_.outputs["Z"], cr.inputs[0]); el = cr.color_ramp.elements
    el[0].position = 0.0; el[0].color = (0.55, 0.22, 0.17, 1); el[1].position = 0.5; el[1].color = (0.012, 0.008, 0.05, 1)
    e2 = el.new(0.1); e2.color = (0.36, 0.13, 0.3, 1); e3 = el.new(0.22); e3.color = (0.08, 0.04, 0.18, 1)
    st = wn.nodes.new("ShaderNodeTexVoronoi"); st.inputs["Scale"].default_value = 300; wn.links.new(tcw.outputs["Generated"], st.inputs["Vector"])
    sm = wn.nodes.new("ShaderNodeMapRange"); sm.inputs[1].default_value = 0.035; sm.inputs[2].default_value = 0.0; wn.links.new(st.outputs["Distance"], sm.inputs[0])
    sk = wn.nodes.new("ShaderNodeMath"); sk.operation = "MULTIPLY"; wn.links.new(sm.outputs[0], sk.inputs[0]); wn.links.new(sep_.outputs["Z"], sk.inputs[1])
    sk2 = wn.nodes.new("ShaderNodeMath"); sk2.operation = "MULTIPLY"; sk2.inputs[1].default_value = 6; wn.links.new(sk.outputs[0], sk2.inputs[0])
    ad = wn.nodes.new("ShaderNodeMix"); ad.data_type = "RGBA"; ad.blend_type = "ADD"; wn.links.new(sk2.outputs[0], ad.inputs["Factor"]); wn.links.new(cr.outputs["Color"], ad.inputs[6]); ad.inputs[7].default_value = (1, 1, 1, 1)
    bgc = wn.nodes.new("ShaderNodeBackground"); wn.links.new(ad.outputs[2], bgc.inputs["Color"]); bgc.inputs["Strength"].default_value = float(opt("--하늘밝기", "0.45"))
    tint = wn.nodes.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.inputs["Factor"].default_value = 1; tint.inputs[7].default_value = (0.75, 0.55, 1.0, 1)
    wn.links.new(env.outputs["Color"], tint.inputs[6]); wn.links.new(tint.outputs[2], bg.inputs["Color"])
    lp = wn.nodes.new("ShaderNodeLightPath"); ms = wn.nodes.new("ShaderNodeMixShader")
    wn.links.new(lp.outputs["Is Camera Ray"], ms.inputs["Fac"]); wn.links.new(bg.outputs["Background"], ms.inputs[1]); wn.links.new(bgc.outputs["Background"], ms.inputs[2]); wn.links.new(ms.outputs[0], outw.inputs["Surface"])
    # 큰 달 (마을 뒤 하늘, 90m — 카메라가 보는 끝 안쪽)
    #   초승달(사용자 2026-12-07 '초생달로'): 카메라를 보는 납작한 초승달 판(공을 깎는 방식은 이상하게 보였음), 나무에 안 가리게 하늘 높이
    dd = Vector((-0.2, 1.0, float(opt("--달높이", "0.3")))).normalized(); md = dd * 90; rt = dd.cross(Vector((0, 0, 1))).normalized(); up = rt.cross(dd).normalized()
    R_ = 5.0; k_ = 0.62; tl = math.radians(28); n_ = 48; pts_ = []
    for i_ in range(n_ + 1):                     # 바깥 반원(오른쪽) → 안쪽 타원 호(되돌아옴): 가운데가 두껍고 끝이 뾰족한 초승달
        t_ = -math.pi / 2 + math.pi * i_ / n_; pts_.append((R_ * math.cos(t_), R_ * math.sin(t_)))
    for i_ in range(n_ - 1, 0, -1):
        t_ = -math.pi / 2 + math.pi * i_ / n_; pts_.append((k_ * R_ * math.cos(t_), R_ * math.sin(t_)))
    me = bpy.data.meshes.new("초승달"); bm = bmesh.new()
    vs = [bm.verts.new(md + rt * (x * math.cos(tl) - y * math.sin(tl)) + up * (x * math.sin(tl) + y * math.cos(tl))) for x, y in pts_]
    bm.faces.new(vs); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    moon = bpy.data.objects.new("초승달", me); sc.collection.objects.link(moon); me.materials.append(em("달빛", (1.0, 0.93, 0.8), 6)); moon.visible_shadow = False
    # 빛번짐(블룸)
    try:
        ng = bpy.data.node_groups.new("마을_후처리", "CompositorNodeTree"); ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers"); gl = ng.nodes.new("CompositorNodeGlare"); go = ng.nodes.new("NodeGroupOutput")
        gl.inputs["Type"].default_value = "Bloom"; gl.inputs["Quality"].default_value = "High"; gl.inputs["Threshold"].default_value = 1.0; gl.inputs["Strength"].default_value = float(opt("--빛번짐", "0.45"))
        ng.links.new(rl.outputs["Image"], gl.inputs["Image"]); ng.links.new(gl.outputs["Image"], go.inputs[0]); sc.compositing_node_group = ng; sc.render.use_compositing = True
    except Exception as e: print("빛번짐 못 켬:", e)
if STAGE:   # 마을 전체를 옮겨 --마을자리(광장 위 x,y, 기본 0.5,-5)가 원점(인물 자리)·땅 높이 0 이 되게, 인물은 -y(카메라 쪽)를 봄
    mx_, my_ = [float(v) for v in opt("--마을자리", "0.5,-5").split(",")]; mz_ = ground_z(mx_, my_)
    for o_ in set(bpy.data.objects) - _OBJS0:
        if o_.parent is None and o_.type != "LIGHT" and not any(c_.name.startswith("부품_") for c_ in o_.users_collection): o_.location = o_.location - Vector((mx_, my_, mz_))
    for o_ in [o_ for o_ in set(bpy.data.objects) - _OBJS0 if o_.type == "LIGHT" and o_.data.type == "POINT"]: o_.location = o_.location - Vector((mx_, my_, mz_))
    bpy.context.view_layer.update()
else:
    if "--인물" in a:   # 사람 모델(GLB)을 세움: --인물자리 x,y,보는방향(도, 0 = 카메라 쪽 -y 를 봄)
        before = set(sc.objects); bpy.ops.import_scene.gltf(filepath=os.path.abspath(opt("--인물", "")))
        new = [o_ for o_ in sc.objects if o_ not in before]
        for o_ in new:
            if (o_.type == "MESH" and o_.name.startswith("Icosphere")) or o_.type == "LIGHT": o_.hide_render = True
        arm = next(o_ for o_ in new if o_.type == "ARMATURE"); root = arm
        while root.parent: root = root.parent
        px, py, prz = [float(v) for v in opt("--인물자리", "0.5,-5,0").split(",")]
        root.location = (px, py, ground_z(px, py) + 0.04 * is_path(px, py)); root.rotation_euler = (0, 0, math.radians(prz))
        bpy.context.view_layer.update()
        for sd, sg in (("L", 1), ("R", -1)):   # 벌린 팔을 몸 옆으로 내림 (살짝 앞·바깥으로)
            pb = arm.pose.bones.get(f"UpperArm.{sd}"); fb = arm.data.bones.get(f"ForeArm.{sd}")
            if not pb or not fb: continue
            cur = (fb.head_local - pb.bone.head_local).normalized(); want = Vector((0.2 * sg, -0.06, -1)).normalized()
            q = cur.rotation_difference(want); mtx = pb.bone.matrix_local.copy(); r3 = (q.to_matrix() @ mtx.to_3x3()).to_4x4(); r3.translation = mtx.translation
            pb.matrix = r3; bpy.context.view_layer.update()
            hb = arm.pose.bones.get(f"ForeArm.{sd}")
            if hb: hb.rotation_mode = "XYZ"
        bpy.context.view_layer.update()
    cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = CAM[:3]; cam.rotation_euler = (Vector(CAM[3:6]) - Vector(CAM[:3])).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = CAM[6]
    cam.data.clip_end = 500
    if "--반바퀴" in a:   # 광장을 가운데 두고 높이서 반 바퀴(왼쪽 → 앞 → 오른쪽) 돌며 N장: <결과>_01.png ...
        n = int(opt("--반바퀴", "5")); cx, cy = CAM[3], CAM[4]; r0 = math.hypot(CAM[0] - cx, CAM[1] - cy); a0 = math.atan2(CAM[1] - cy, CAM[0] - cx)
        for k in range(n):
            ang = a0 - math.pi / 2 + math.pi * k / max(1, n - 1)
            cam.location = (cx + r0 * math.cos(ang), cy + r0 * math.sin(ang), CAM[2])
            cam.rotation_euler = (Vector(CAM[3:6]) - cam.location).to_track_quat("-Z", "Y").to_euler()
            f = os.path.splitext(os.path.abspath(OUT))[0] + f"_{k + 1:02d}.png"; sc.render.filepath = f; bpy.ops.render.render(write_still=True); print("→", f)
    else:
        sc.render.filepath = os.path.abspath(OUT); bpy.ops.render.render(write_still=True); print("→", OUT)
    if "--저장" in a: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--저장", "")))
