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

GREEN = mat("프레스_연두", srgb("#8CCB5E"), 0.4)
GREEN_D = mat("프레스_진초록", srgb("#5E9E43"), 0.45)
STEEL = mat("가공면_강철", srgb("#C9CED2"), 0.32, 0.75)
STEEL_D = mat("강철_어두움", srgb("#5A5F63"), 0.35, 1.0)
BLACK = mat("검정", srgb("#1E1E1E"), 0.5)
BLUE = mat("명판_파랑", srgb("#2A4FA8"), 0.4)
WHITE = mat("흰색", srgb("#F2F2F2"), 0.5)
FLOOR = mat("바닥_초록에폭시", srgb("#2A7E57"), 0.3)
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
# 슬라이드 몸통: 위로 크라운 아치 뒤까지 올라감 (사진: 아치 사이로 슬라이드 윗부분이 보임)
box("슬라이드_몸통", -1.20, 1.20, -0.50, 0.48, SL_Z0 + 0.20, 2.98, GREEN, bevel=0.01)
box("슬라이드_앞판", -1.05, 1.05, -0.53, -0.50, 2.02, 2.66, GREEN, bevel=0.006)
# 가운데 표시창(검은 상자+화면)과 파란 동그라미 표지
box("표시창", 0.06, 0.26, -0.56, -0.53, 2.40, 2.53, BLACK, bevel=0.005)
box("표시창_화면", 0.09, 0.23, -0.565, -0.56, 2.43, 2.50, mat("화면_청록", srgb("#4FC3C8"), 0.2))
cyl("파란표지", 0.06, -0.10, -0.54, 2.46, 0.02, BLUE, axis="Y")
cyl("파란표지_흰테", 0.045, -0.10, -0.552, 2.46, 0.006, WHITE, axis="Y")
# 안전 스티커(흰 바탕 세로 띠)
for xr in (-0.42, -0.30, 0.30, 0.42):
    box("안전스티커", xr - 0.04, xr + 0.04, -0.535, -0.53, 2.08, 2.36, WHITE)
    for k in range(5):
        box("스티커글자", xr - 0.025, xr + 0.025, -0.537, -0.535, 2.12 + k * 0.045, 2.135 + k * 0.045, RED)
# 슬라이드 아래 노란 바(사진: 슬라이드 아랫면 앞쪽 노란 막대)
box("노란바", -1.10, 1.10, -0.57, -0.50, SL_Z0 - 0.02, SL_Z0 + 0.10, YELLOW, bevel=0.004)
for xr in (-0.9, -0.6, -0.3, 0.0, 0.3, 0.6, 0.9):
    box("노란바_홈", xr - 0.025, xr + 0.025, -0.575, -0.565, SL_Z0 + 0.04, SL_Z0 + 0.10, BLACK)
# 2포인트 연결봉 (아치 사이로 일부 보임)
for xr in (-0.62, 0.62):
    cyl("연결봉", 0.11, xr, 0.0, 3.25, 0.6, STEEL_D, verts=40)

# ---------- 크라운(윗부분) — 사진: 기둥보다 낮은 윗면, 가운데 위 덮개, 앞판 아래 사다리꼴 아치 ----------
CROWN_TOP = 3.71
CF_Z0 = 2.69                                    # 크라운 앞판 아랫면
box("크라운", IX0, IX1, -0.60, YB, 2.98, CROWN_TOP, GREEN, bevel=0.01)
front = box("크라운_앞판", IX0, IX1, -0.86, -0.60, CF_Z0, CROWN_TOP, GREEN, bevel=0.012)
# 사다리꼴 아치 칼
me = bpy.data.meshes.new("아치"); bm = bmesh.new()
pts = [(-0.78, CF_Z0 - 0.05), (0.78, CF_Z0 - 0.05), (0.56, 2.96), (-0.56, 2.96)]
v0 = [bm.verts.new((x, -0.95, z)) for x, z in pts]; v1 = [bm.verts.new((x, -0.50, z)) for x, z in pts]
bm.faces.new(v0); bm.faces.new(list(reversed(v1)))
for i in range(4): bm.faces.new((v0[i], v0[(i + 1) % 4], v1[(i + 1) % 4], v1[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
ac = bpy.data.objects.new("아치칼", me); col.objects.link(ac)
cut(front, ac)
# 가운데 위 덮개(사진: 크라운 위로 튀어나온 상자 + 둥근 뚜껑)
box("윗덮개", -0.26, 0.26, -0.80, -0.25, CROWN_TOP, CROWN_TOP + 0.16, GREEN, bevel=0.01)
cyl("윗덮개_원통", 0.17, 0.0, -0.52, CROWN_TOP + 0.10, 0.18, GREEN)
# 둥근 베어링 덮개 2개 (왼쪽: 검은 센서, 오른쪽: 시계 눈금판)
CZ = 3.17
for xr in (-0.53, 0.53):
    cyl("베어링덮개", 0.30, xr, -0.875, CZ, 0.03, GREEN, axis="Y")
    cyl("베어링덮개_안", 0.24, xr, -0.89, CZ, 0.02, GREEN, axis="Y")
    for k in range(10):
        t = 2 * math.pi * k / 10
        cyl("덮개볼트", 0.013, xr + 0.27 * math.cos(t), -0.895, CZ + 0.27 * math.sin(t), 0.02, STEEL_D, axis="Y", verts=12)
box("센서", -0.62, -0.42, -0.98, -0.90, CZ + 0.02, CZ + 0.14, BLACK, bevel=0.01)
box("센서_받침", -0.56, -0.48, -0.92, -0.90, CZ - 0.06, CZ + 0.02, BLACK)
cyl("눈금판", 0.20, 0.53, -0.905, CZ, 0.012, WHITE, axis="Y")
for k in range(12):
    t = 2 * math.pi * k / 12
    box("눈금", 0.53 + 0.17 * math.cos(t) - 0.006, 0.53 + 0.17 * math.cos(t) + 0.006, -0.913, -0.911,
        CZ + 0.17 * math.sin(t) - 0.02, CZ + 0.17 * math.sin(t) + 0.02, BLACK)
box("바늘", 0.525, 0.535, -0.916, -0.913, CZ - 0.01, CZ + 0.15, BLACK)
cyl("바늘_가운데", 0.015, 0.53, -0.917, CZ, 0.006, BLACK, axis="Y")
# 상표·모델 글자 (사진 그대로)
box("상표_네모", -1.02, -0.90, -0.87, -0.86, 3.47, 3.59, BLUE)
def word(txt, x, z, size, m, italic=False):
    bpy.ops.object.text_add(location=(x, -0.868, z), rotation=(math.pi / 2, 0, 0))
    t = bpy.context.object; t.data.body = txt; t.data.align_y = "CENTER"
    t.data.size = size; t.data.extrude = 0.003; t.data.materials.append(m); t.name = "글자_" + txt
    if italic: t.data.shear = 0.25
    return t
word("SIMPAC", -0.88, 3.53, 0.13, BLUE)
w = word("MC2 300", 0.0, 3.03, 0.11, BLUE, italic=True); w.data.align_x = "CENTER"
# 뒤쪽 노란 타공 덮개(사진 3) + 아래 투명 커튼
box("뒤_타공덮개", IX0 - 0.05, IX1 + 0.05, YB - 0.05, YB + 0.55, 2.95, CROWN_TOP + 0.3, PERF, bevel=0.01)
box("뒤_투명커튼", IX0 + 0.05, IX1 - 0.05, YB - 0.05, YB - 0.04, 1.0, 2.9, CLEAR)

# ---------- 슬라이드 깁 블록(사진: 슬라이드 양옆 계단 모양 세로 블록 + 검은 볼트) ----------
for s, xi in ((1, IX0), (-1, IX1)):
    xa, xb = sorted((xi, xi + s * 0.17))
    box("깁블록", xa, xb, -0.80, -0.45, 1.80, 2.98, GREEN, bevel=0.008)
    xa2, xb2 = sorted((xi, xi + s * 0.08))
    box("깁블록_앞", xa2, xb2, -0.88, -0.80, 1.80, 2.98, GREEN, bevel=0.006)
    for k in range(7):
        cyl("깁볼트", 0.022, xi + s * 0.04, -0.89, 1.92 + k * 0.17, 0.03, BLACK, axis="Y", verts=16)

# ---------- 오른쪽 조작반(사진: 회색 상자 + 화면 + 버튼, 기둥에 매단 팔) ----------
PANEL = mat("조작반_연회색", srgb("#C9D6C2"), 0.45)
px0, px1, py = XR - 0.28, XR + 0.18, YF - 0.25
box("조작반_팔", XR - 0.05, XR + 0.05, YF - 0.25, YF, 1.80, 1.86, GREEN)
box("조작반", px0, px1, py - 0.20, py, 1.15, 1.86, PANEL, bevel=0.015)
box("조작반_화면틀", px0 + 0.08, px1 - 0.08, py - 0.205, py - 0.20, 1.64, 1.80, STEEL_D)
box("조작반_화면", px0 + 0.10, px1 - 0.10, py - 0.21, py - 0.205, 1.66, 1.78, mat("화면_밝음", srgb("#DDE6E8"), 0.2))
for r in range(4):
    for cidx in range(4):
        mcol = (RED if (r, cidx) == (3, 0) else (BLACK if (r + cidx) % 2 else WHITE))
        cyl("버튼", 0.018, px0 + 0.10 + cidx * 0.087, py - 0.21, 1.53 - r * 0.085, 0.02, mcol, axis="Y", verts=16)
cyl("비상정지", 0.04, px1 - 0.08, py - 0.22, 1.22, 0.04, RED, axis="Y")
# 양손 조작 받침(기둥 + 노란 버튼 2개) — 높이: 남자모델1번(키 약 1.88m, 팔꿈치 약 1.17m)이 작업복 차림으로 서서
# 팔을 살짝 내려 누르기 편하게 버튼 윗면을 바닥에서 1.10m 에 둠 (사용자 결정 2026-12-18)
BTN_TOP = 1.10
TB_Z1 = BTN_TOP - 0.10                          # 받침 윗면(버튼 받침 6cm + 버튼 4cm 아래)
box("양손받침_기둥", XR - 0.25, XR - 0.17, YF - 0.62, YF - 0.54, 0.0, TB_Z1 - 0.15, GREEN)
box("양손받침_바닥", XR - 0.40, XR - 0.02, YF - 0.80, YF - 0.36, 0.0, 0.03, GREEN)
box("양손받침", XR - 0.75, XR + 0.25, YF - 0.75, YF - 0.45, TB_Z1 - 0.15, TB_Z1, GREEN, bevel=0.01)
for xr in (XR - 0.62, XR + 0.12):
    cyl("양손버튼_받침", 0.06, xr, YF - 0.60, TB_Z1 + 0.03, 0.06, BLACK, verts=24)
    cyl("양손버튼", 0.055, xr, YF - 0.60, BTN_TOP - 0.02, 0.04, YELLOW, verts=24)
cyl("받침_비상정지", 0.03, XR - 0.25, YF - 0.76, TB_Z1 - 0.07, 0.03, RED, axis="Y")
# 왼쪽 기둥 앞 계기판(흰 판에 압력계 4개) + 신호등
box("계기판", IX0 - 0.20, IX0 - 0.04, YF - 0.03, YF, 1.28, 1.86, mat("계기판_흰회색", srgb("#E6E9E6"), 0.45), bevel=0.005)
for k in range(4):
    cyl("압력계", 0.055, IX0 - 0.12, YF - 0.045, 1.37 + k * 0.14, 0.03, WHITE, axis="Y", verts=24)
    cyl("압력계_테", 0.06, IX0 - 0.12, YF - 0.035, 1.37 + k * 0.14, 0.01, STEEL, axis="Y", verts=24)
for k, m in enumerate((RED, YELLOW, GREEN_D)):
    cyl("신호등", 0.025, IX0 - 0.02, YF - 0.06, 1.70 + k * 0.05, 0.05, m, verts=16)
# 작업등(사진: 양쪽 기둥 안쪽 앞에 매단 빨간 등 + 둥근 유리 반사갓, 금형 쪽을 비춤) — 실제로 빛이 나옴
GLASS = mat("작업등_유리", (0.95, 0.95, 0.92), 0.05, 0.0, 0.35)
LAMP_GLOW = bpy.data.materials.new("작업등_빛"); LAMP_GLOW.use_nodes = True
_b = LAMP_GLOW.node_tree.nodes["Principled BSDF"]
_b.inputs["Base Color"].default_value = (1, 0.95, 0.85, 1)
_b.inputs["Emission Color"].default_value = (1, 0.93, 0.8, 1); _b.inputs["Emission Strength"].default_value = 25
for s_, xi in ((1, IX0), (-1, IX1)):
    lx, ly, lz = xi - s_ * 0.06, YF - 0.16, 2.12
    box("작업등_팔", min(xi - s_ * 0.10, xi), max(xi - s_ * 0.10, xi), YF - 0.06, YF, 2.15, 2.19, STEEL_D)
    box("작업등_팔2", lx - 0.015, lx + 0.015, YF - 0.16, YF - 0.04, 2.15, 2.19, STEEL_D)
    # 빨간 몸통(위아래로 긴 원통) — 안쪽 아래로 기울임
    body = cyl("작업등_몸통", 0.045, lx, ly, lz + 0.07, 0.16, RED, verts=24)
    cap = cyl("작업등_뒤뚜껑", 0.05, lx, ly, lz + 0.16, 0.03, RED, verts=24)
    # 둥근 반사갓(유리 반구) + 빛나는 전구
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.085, location=(lx, ly, lz - 0.03), segments=32, ring_count=16)
    dome = bpy.context.object; dome.name = "작업등_유리갓"; dome.data.materials.append(GLASS); bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.03, location=(lx, ly, lz - 0.03))
    bulb = bpy.context.object; bulb.name = "작업등_전구"; bulb.data.materials.append(LAMP_GLOW)
    # 몸통·갓을 금형 쪽(안쪽·아래)으로 기울임
    piv = bpy.data.objects.new("작업등_묶음", None); col.objects.link(piv); piv.location = (lx, ly, lz + 0.17); bpy.context.view_layer.update()
    for o in (body, cap, dome, bulb):
        o.parent = piv; o.matrix_parent_inverse = piv.matrix_world.inverted()
    piv.rotation_euler = (math.radians(25), math.radians(-30 * s_), 0)
    # 실제 빛(스포트라이트): 금형 자리(볼스타 위)를 비춤
    bpy.ops.object.light_add(type="SPOT", location=(lx, ly, lz - 0.05))
    L = bpy.context.object; L.name = "작업등_빛"; L.data.energy = 120; L.data.spot_size = math.radians(70)
    L.data.color = (1, 0.93, 0.82); L.data.shadow_soft_size = 0.05
    tgt = bpy.data.objects.new("작업등_목표", None); col.objects.link(tgt); tgt.location = (s_ * -0.2, 0.0, 1.1)
    tr = L.constraints.new("TRACK_TO"); tr.target = tgt; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"

# ---------- 규격상자 N431-1 7단 (사용자가 준 상자, 480×380×153mm, 쌓으면 146mm씩) ----------
# 7단 높이 = 0.007 + 0.146×7 ≈ 1.029m ≈ 볼스타 윗면(금형 안착면) 1.000m — 높이 비교용 (사용자 2026-12-18)
BOX_BLEND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "규격상자_N431-1.blend")
if os.path.exists(BOX_BLEND) and "--상자없음" not in args:
    with bpy.data.libraries.load(BOX_BLEND) as (src, dst):
        dst.objects = [n for n in src.objects if n in ("규격상자_N431-1", "손잡이구멍")]
    parts = [o for o in dst.objects if o]
    BX, BY = -0.35, -1.02                            # 볼스타 바로 앞 가운데 왼쪽 (사용자 사진 표시 2026-12-18)
    for k in range(7):
        z = 0.007 + 0.146 * k
        for o in parts:
            c = o if k == 0 else o.copy()
            col.objects.link(c); c.name = f"{o.name}_{k + 1}단"
            c.scale = (0.001, 0.001, 0.001)
            c.location = (BX - 0.215, BY - 0.165, z)   # 상자 원점(모서리)→가운데 맞춤
    print("규격상자 7단 윗면 높이:", round(0.007 + 0.146 * 7, 3), "m / 볼스타 윗면", BOL_Z1, "m", flush=True)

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
sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"; sc.unit_settings.system = "METRIC"

def look(name, loc, target, lens=28):
    bpy.ops.object.camera_add(location=loc); c = bpy.context.object; c.name = name; c.data.lens = lens
    bpy.ops.object.empty_add(location=target); e = bpy.context.object; e.name = name + "_목표"
    tr = c.constraints.new("TRACK_TO"); tr.target = e; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
    return c

shots = [
    ("정면", (0.0, -9.5, 1.9), (0.0, 0.0, 2.05), 30),
    ("앞_비스듬히", (-5.2, -8.5, 3.0), (0, 0, 2.0), 26),
    ("뒤_비스듬히", (6.0, 8.0, 3.4), (0, 0.4, 2.2), 26),
    ("볼스타_확대", (1.6, -3.2, 2.6), (0.2, 0, 1.0), 30),
    ("상자_높이비교", (-2.6, -3.6, 1.15), (-0.3, -0.7, 0.95), 30),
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
