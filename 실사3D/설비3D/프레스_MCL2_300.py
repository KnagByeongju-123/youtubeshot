# SIMPAC MCL2-300 (300톤 2포인트 프레스) 3D 모델 — 블렌더 코드로 짓기
# 치수 출처: 외형도(SIMPAC300간략한_외형도.dwg), 볼스타&슬라이드 하면도(P33-205437.dxf), 색·부속은 현장 사진
# 사용: .bpy_venv/bin/python -X utf8 실사3D/설비3D/프레스_MCL2_300.py <결과폴더> [--샘플 64] [--크기 1600x900]
# 결과: 프레스_MCL2_300.blend, .glb, 렌더 그림(앞·뒤·볼스타 확대·슬라이드 아래)
# 좌표: x = 좌우(볼스타 가운데 0), y = 앞(-)·뒤(+), z = 위 (바닥 0), 단위 m
import bpy, bmesh, math, sys, os
import numpy as np

args = sys.argv[1:]
OUT = args[0] if args else "output/설비3D"
SAMPLES = int(args[args.index("--샘플") + 1]) if "--샘플" in args else 64
W, H = (int(v) for v in (args[args.index("--크기") + 1] if "--크기" in args else "1600x900").split("x"))
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col = sc.collection

# ---------- 재질 ----------
def mat(name, rgb, rough=0.45, metal=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        b.inputs["Transmission Weight"].default_value = 0.9
    return m

def srgb(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)

GREEN = mat("프레스_연두", srgb("#5FC23E"), 0.35)
GREEN_D = mat("프레스_진초록", srgb("#3E8F2A"), 0.4)
STEEL = mat("가공면_강철", srgb("#C9CED2"), 0.32, 0.75)
STEEL_D = mat("강철_어두움", srgb("#5A5F63"), 0.35, 1.0)
BLACK = mat("검정", srgb("#1E1E1E"), 0.5)
BLUE = mat("명판_파랑", srgb("#2A4FA8"), 0.4)
WHITE = mat("흰색", srgb("#F2F2F2"), 0.5)
FLOOR = mat("바닥_초록에폭시", srgb("#1F8A55"), 0.25)
LINE_Y = mat("바닥_노란선", srgb("#F5C400"), 0.4)
CLEAR = mat("투명커튼", (0.9, 0.95, 0.95), 0.05, 0.0, 0.25)
RED = mat("빨강", srgb("#D42020"), 0.4)

# 노란 타공(구멍 뚫린) 덮개: 점 무늬 그림을 만들어 붙임
def perforated_mat():
    n = 256; img = bpy.data.images.new("타공무늬", n, n)
    yy, xx = np.mgrid[0:n, 0:n]
    p = 32  # 칸 크기
    d = np.hypot((xx % p) - p / 2, (yy % p) - p / 2)
    yel = np.array(srgb("#FFE01A")); dark = np.array((0.03, 0.03, 0.02))
    rgb = np.where((d < p * 0.22)[..., None], dark, yel)
    px = np.concatenate([rgb, np.ones((n, n, 1))], axis=2).astype(np.float32)
    img.pixels = px.ravel(); img.pack()
    m = bpy.data.materials.new("노란_타공덮개"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.4
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img; tex.projection = "BOX"; tex.projection_blend = 0.2
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (14, 14, 14)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    return m
PERF = perforated_mat()
YELLOW = mat("노랑", srgb("#FFE01A"), 0.4)

# ---------- 도형 도우미 ----------
def box(name, x0, x1, y0, y1, z0, z1, m, parent=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    o = bpy.context.object; o.name = name
    o.scale = (x1 - x0, y1 - y0, z1 - z0); bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(m)
    if bevel:
        bv = o.modifiers.new("모서리", "BEVEL"); bv.width = bevel; bv.segments = 2
    if parent: o.parent = parent
    return o

def cyl(name, r, x, y, z, depth, m, axis="Z", verts=48):
    rot = {"Z": (0, 0, 0), "Y": (math.pi / 2, 0, 0), "X": (0, math.pi / 2, 0)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=(x, y, z), rotation=rot, vertices=verts)
    o = bpy.context.object; o.name = name; o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    return o

def cut(target, cutter):
    md = target.modifiers.new("홈", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = cutter; md.solver = "EXACT"
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

def tslot_cutter(name, axis, c, a0, a1, top, neck_w=0.028, neck_d=0.028, head_w=0.048, head_h=0.020):
    """T홈 칼(T자 단면을 길게 뽑은 한 덩어리): axis='Y' 면 앞뒤로 뻗은 홈(x=c), 'X' 면 좌우로 뻗은 홈(y=c).
    top=(면 높이, 'down'=윗면에서 아래로 / 'up'=아랫면에서 위로)"""
    z, d = top; s = 1 if d == "down" else -1
    e = 0.003  # 면 밖으로 살짝 나오게
    prof = [(-neck_w/2, z + s*e), (neck_w/2, z + s*e), (neck_w/2, z - s*neck_d), (head_w/2, z - s*neck_d),
            (head_w/2, z - s*(neck_d+head_h)), (-head_w/2, z - s*(neck_d+head_h)), (-head_w/2, z - s*neck_d), (-neck_w/2, z - s*neck_d)]
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    def P(u, zz, t):
        return (c + u, t, zz) if axis == "Y" else (t, c + u, zz)
    v0 = [bm.verts.new(P(u, zz, a0)) for u, zz in prof]
    v1 = [bm.verts.new(P(u, zz, a1)) for u, zz in prof]
    bm.faces.new(v0); bm.faces.new(list(reversed(v1)))
    n = len(prof)
    for i in range(n):
        bm.faces.new((v0[i], v0[(i+1) % n], v1[(i+1) % n], v1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); col.objects.link(o)
    return o

# ---------- 치수 (외형도·하면도, mm → m) ----------
XL, XR = -1.755, 1.745        # 기계 전체 폭 3500
COLW = 0.380                  # 기둥 폭
YF, YB = -1.030, 1.610        # 앞·뒤 (깊이 2640, 볼스타 가운데 0)
TOP = 4.175                   # 전체 높이
BOL_Z0, BOL_Z1 = 0.800, 1.000 # 볼스타 두께 200, 윗면 바닥에서 1000
DIE_H, ST, ADJ = 0.600, 0.200, 0.120
SL_Z0 = BOL_Z1 + DIE_H + ST   # 슬라이드 아랫면(상사점) = 1.800
SL_Z1 = 2.650
CR_Z0 = 2.850                 # 크라운 아랫면
IX0, IX1 = XL + COLW, XR - COLW

# ---------- 바닥 ----------
box("바닥", -6, 6, -5, 5, -0.02, 0.0, FLOOR)
box("출입제한선", -6, 6, -2.35, -2.25, 0.0, 0.002, LINE_Y)

# ---------- 프레임: 좌우 기둥(옆판) ----------
for side, (x0, x1) in (("왼쪽", (XL, IX0)), ("오른쪽", (IX1, XR))):
    c = box(f"기둥_{side}", x0, x1, YF, YB, 0.04, TOP, GREEN, bevel=0.01)
    # 옆판 창(사진 3: 옆면 가운데 아래쪽 둥근 네모 구멍)
    w = box("창칼", x0 - 0.1, x1 + 0.1, 0.10, 0.62, 1.15, 1.75, GREEN)
    bv = w.modifiers.new("둥글게", "BEVEL"); bv.width = 0.08; bv.segments = 6; bv.affect = "EDGES"
    cut(c, w)
    # 기둥 앞쪽 안쪽 홈(작업 공간 쪽, 사진 1의 들어간 면)
    xi = x1 if side == "왼쪽" else x0
    s = 1 if side == "왼쪽" else -1
    # 바닥 받침(앵커 블록)
    for yy in (YF + 0.15, YB - 0.15):
        box(f"받침_{side}", x0 - 0.05, x1 + 0.05, yy - 0.15, yy + 0.15, 0.0, 0.06, STEEL_D)
    # 깁(슬라이드 안내 레일) + 검은 손잡이 볼트
    for yy in (-0.62, 0.62):
        box(f"깁_{side}", xi + s * 0.0 if s > 0 else xi - 0.14, xi + 0.14 if s > 0 else xi, yy - 0.09, yy + 0.09, 1.15, 2.85, GREEN_D)
    for k in range(9):
        zz = 1.25 + k * 0.18
        cyl(f"깁볼트_{side}", 0.022, xi + s * 0.07, -0.715, zz, 0.04, BLACK, axis="Y", verts=16)

# 옆 사다리(사진 2: 왼쪽 옆면 뒤쪽)
LX = XL - 0.10
for yy in (YB - 0.55, YB - 0.15):
    cyl("사다리_기둥", 0.02, LX, yy, 2.4, 3.9, GREEN, verts=12)
    box("사다리_고정", LX, XL, yy - 0.02, yy + 0.02, 0.9, 0.94, GREEN)
    box("사다리_고정", LX, XL, yy - 0.02, yy + 0.02, 3.6, 3.64, GREEN)
for k in range(13):
    cyl("사다리_발판", 0.016, LX, YB - 0.35, 0.75 + k * 0.28, 0.40, GREEN, axis="Y", verts=12)
for a in range(0, 181, 15):  # 맨 위 손잡이 고리
    t = math.radians(a)
    cyl("사다리_고리", 0.018, LX - 0.2 * math.sin(t) * 0.5, YB - 0.35 - 0.2 * math.cos(t), 4.35 + 0.0 * a, 0.08, GREEN, verts=10)

# ---------- 베드(볼스타 받침) ----------
bed = box("베드", IX0, IX1, -0.75, 1.25, 0.04, BOL_Z0, GREEN, bevel=0.008)
box("베드_앞판", IX0 + 0.25, IX1 - 0.25, -0.80, -0.75, 0.10, 0.70, GREEN_D)   # 앞쪽 점검판
box("스크랩구멍", -0.45, 0.45, -0.81, -0.79, 0.25, 0.65, BLACK)

# ---------- 볼스타 (P33-205437 도면 그대로) ----------
bol = box("볼스타", -1.325, 1.325, -0.55, 0.55, BOL_Z0, BOL_Z1, STEEL, bevel=0.003)
top = (BOL_Z1, "down")
for i, xr in enumerate((-1.2, -0.9, -0.6, -0.3, 0.0, 0.3, 0.6, 0.9, 1.2)):   # 앞뒤로 뻗은 T홈 9줄 (300 간격)
    cut(bol, tslot_cutter(f"T홈{i}", "Y", xr, -0.6, 0.6, top))
for i, xr in enumerate((-0.75, -0.45, 0.45, 0.75)):                          # U홈 4줄 (폭 50, 깊이 53)
    cut(bol, box(f"U홈{i}", xr - 0.025, xr + 0.025, -0.6, 0.6, BOL_Z1 - 0.053, BOL_Z1 + 0.01, STEEL))
for yr in (-0.2, 0.2):                                                       # 양 끝 가로 T홈 (y=±200)
    for a0, a1 in ((-1.35, -0.886), (0.886, 1.35)):
        cut(bol, tslot_cutter("가로T홈", "X", yr, a0, a1, top))
for xr in (-1.25, 1.25):                                                     # 앞면 들기 구멍(Ø60)
    cut(bol, cyl("들기구멍", 0.03, xr, -0.55, (BOL_Z0 + BOL_Z1) / 2, 0.12, STEEL, axis="Y"))
for xr in (-0.825, 0.825):                                                   # 4-M36 탭(볼스타 고정)
    for yr in (-0.18, 0.18):
        cut(bol, cyl("M36탭", 0.018, xr, yr, BOL_Z1, 0.1, STEEL, verts=24))

# ---------- 슬라이드 (하면도: 2550×1000, 아랫면 T홈) ----------
sl = box("슬라이드_아랫판", -1.275, 1.275, -0.50, 0.50, SL_Z0, SL_Z0 + 0.20, STEEL, bevel=0.003)
bot = (SL_Z0, "up")
for i, xr in enumerate((-0.9, -0.6, -0.3, 0.0, 0.3, 0.6, 0.9)):
    cut(sl, tslot_cutter(f"슬라이드T홈{i}", "Y", xr, -0.55, 0.55, bot))
for yr in (-0.2, 0.2):
    for a0, a1 in ((-1.30, -0.314), (0.314, 1.30)):
        cut(sl, tslot_cutter("슬라이드가로T홈", "X", yr, a0, a1, bot))
box("슬라이드_몸통", -1.25, 1.25, -0.48, 0.48, SL_Z0 + 0.20, SL_Z1, GREEN, bevel=0.01)
box("슬라이드_앞판", -1.15, 1.15, -0.52, -0.48, SL_Z0 + 0.25, SL_Z1 - 0.05, GREEN)
box("터치패널", -0.12, 0.12, -0.53, -0.52, 2.35, 2.50, BLUE)
# 2포인트 연결봉(커넥팅 로드 + 나사부)
for xr in (-0.62, 0.62):
    cyl("연결봉", 0.11, xr, 0.0, (SL_Z1 + CR_Z0) / 2 + 0.05, CR_Z0 - SL_Z1 + 0.2, GREEN, verts=40)
    cyl("연결봉_나사", 0.095, xr, 0.0, SL_Z1 + 0.04, 0.08, STEEL_D, verts=40)
cyl("가운데_봉", 0.02, 0.0, -0.3, (SL_Z1 + CR_Z0) / 2 + 0.05, 0.4, STEEL)

# ---------- 크라운(윗부분) ----------
crown = box("크라운", IX0, IX1, -0.85, YB, CR_Z0, TOP, GREEN, bevel=0.01)
# 앞판 아래 가운데 아치 홈(사진 1의 사다리꼴 모양)
arch = box("아치칼", -0.95, 0.95, -0.95, -0.60, CR_Z0 - 0.1, CR_Z0 + 0.22, GREEN)
cut(crown, arch)
box("크라운_앞판", IX0 + 0.02, IX1 - 0.02, -0.92, -0.85, 3.10, 3.85, GREEN, bevel=0.01)
for xr in (-0.72, 0.72):   # 베어링 덮개(둥근 판 + 볼트)
    cyl("베어링덮개", 0.30, xr, -0.94, 3.42, 0.04, GREEN, axis="Y")
    cyl("베어링덮개_테", 0.25, xr, -0.965, 3.42, 0.02, GREEN_D, axis="Y")
    for k in range(8):
        t = 2 * math.pi * k / 8
        cyl("덮개볼트", 0.012, xr + 0.27 * math.cos(t), -0.97, 3.42 + 0.27 * math.sin(t), 0.02, STEEL_D, axis="Y", verts=12)
box("명판", -0.55, 0.55, -0.935, -0.92, 3.68, 3.82, BLUE)
box("모델판", -0.30, 0.30, -0.935, -0.92, 3.03, 3.09, WHITE)
bpy.ops.object.text_add(location=(0, -0.938, 3.06), rotation=(math.pi / 2, 0, 0))
t = bpy.context.object; t.data.body = "MCL2-300"; t.data.align_x = "CENTER"; t.data.align_y = "CENTER"
t.data.size = 0.07; t.data.extrude = 0.002; t.data.materials.append(BLUE); t.name = "모델글자"
# 뒤쪽 노란 타공 덮개(사진 3) + 아래 투명 커튼
box("뒤_타공덮개", IX0 - 0.05, IX1 + 0.05, YB - 0.05, YB + 0.55, 2.95, TOP - 0.05, PERF, bevel=0.01)
box("뒤_투명커튼", IX0 + 0.05, IX1 - 0.05, YB - 0.05, YB - 0.04, 1.0, 2.9, CLEAR)

# ---------- 조작반(사진 1: 오른쪽 기둥 앞) ----------
box("조작반_기둥", XR - 0.10, XR + 0.0, YF - 0.45, YF - 0.37, 0.0, 1.10, GREEN)
box("조작반", XR - 0.25, XR + 0.15, YF - 0.55, YF - 0.37, 1.10, 1.90, GREEN, bevel=0.01)
box("조작반_면", XR - 0.21, XR + 0.11, YF - 0.56, YF - 0.55, 1.20, 1.85, STEEL_D)
cyl("비상정지", 0.035, XR - 0.05, YF - 0.58, 1.75, 0.04, RED, axis="Y")
# 왼쪽 기둥 앞 계기판(주황 판에 압력계)
box("계기판", XL + 0.08, XL + 0.30, YF - 0.03, YF, 1.75, 2.45, mat("주황", srgb("#E8892A"), 0.45))
for k in range(4):
    cyl("압력계", 0.05, XL + 0.19, YF - 0.04, 1.85 + k * 0.17, 0.03, WHITE, axis="Y", verts=24)
# 작업등
for xr in (IX0 + 0.05, IX1 - 0.05):
    cyl("작업등", 0.05, xr, YF - 0.05, 2.05, 0.15, RED, verts=16)

# ---------- 조명·카메라·렌더 ----------
world = bpy.data.worlds.new("공장"); sc.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.75, 0.78, 0.80, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
for i, (x, y) in enumerate(((-3, -4), (3, -4), (0, 3), (-4, 2), (4, 2))):
    bpy.ops.object.light_add(type="AREA", location=(x, y, 6.5)); L = bpy.context.object
    L.data.energy = 700; L.data.size = 3; L.name = f"천장등{i}"
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(50), 0, math.radians(30))); bpy.context.object.data.energy = 1.0

sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True; sc.render.resolution_x = W; sc.render.resolution_y = H
sc.view_settings.view_transform = "AgX"; sc.unit_settings.system = "METRIC"

def look(name, loc, target, lens=28):
    bpy.ops.object.camera_add(location=loc); c = bpy.context.object; c.name = name; c.data.lens = lens
    bpy.ops.object.empty_add(location=target); e = bpy.context.object; e.name = name + "_목표"
    tr = c.constraints.new("TRACK_TO"); tr.target = e; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
    return c

shots = [
    ("앞_비스듬히", (-5.2, -8.5, 3.0), (0, 0, 2.0), 26),
    ("뒤_비스듬히", (6.0, 8.0, 3.4), (0, 0.4, 2.2), 26),
    ("볼스타_확대", (1.6, -3.2, 2.6), (0.2, 0, 1.0), 30),
    ("슬라이드_아래", (0.9, -2.6, 0.95), (0.2, 0, 1.85), 22),
]
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(OUT, "프레스_MCL2_300.blend")))
try:
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(os.path.join(OUT, "프레스_MCL2_300.glb")), export_lights=False, export_cameras=False)
except Exception as e:
    print("glb 내보내기 실패:", e)
only = args[args.index("--샷") + 1].split(",") if "--샷" in args else None
for name, loc, tgt, lens in shots:
    if only and name not in only: continue
    sc.camera = look(name, loc, tgt, lens)
    sc.render.filepath = os.path.abspath(os.path.join(OUT, f"{name}.png"))
    bpy.ops.render.render(write_still=True)
    print("렌더 완료:", sc.render.filepath, flush=True)
