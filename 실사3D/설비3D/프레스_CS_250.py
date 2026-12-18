# SIMPAC CS-250 (250톤 C형 프레스, 앞이 열린 몸통) 3D 모델
# 치수 출처: 33-24299 볼스타 & 슬라이드 하면도(DWG) — 볼스타 1600×950×150, T홈 5줄(150 간격), 슬라이드 1350×750, 섕크 구멍 Ø50
#            전체 크기는 공장 배치 파일의 CS250 자리(폭 2.65 m · 높이 4.5 m)와 현장 사진 비율로 맞춤 (사양표 없음 → 짐작 포함)
# 사용: .bpy_venv/bin/python -X utf8 실사3D/설비3D/프레스_CS_250.py <결과폴더> [--샘플 64] [--크기 1600x900] [--샷 정면,...]
# 좌표: x = 좌우(볼스타 가운데 0), y = 앞(-)·뒤(+), z = 위 (바닥 0), 단위 m
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, "프레스_MCL2_300.py"), encoding="utf-8").read()
exec(_src.split("# ---------- 치수")[0])          # 재질·상자·원통·홈 칼 도우미를 같이 씀

BODY = mat("CS_민트", srgb("#8DC9A0"), 0.45)      # 현장 사진: 푸른 기 도는 민트 초록
BODY_D = mat("CS_진민트", srgb("#6FAE84"), 0.5)
DARK = mat("어두운회색", srgb("#3A3D40"), 0.5)
ORANGE = mat("주황", srgb("#EE6A24"), 0.45)
DIE_B = mat("금형_파랑", srgb("#2F6DB5"), 0.45)
WHITE_T = mat("글자_흰색", srgb("#F2F4F2"), 0.4)
FEED_B = mat("피더_하늘", srgb("#3C8FD8"), 0.4)

# ---------- 치수 ----------
XW = 0.95                      # 몸통 반폭 (폭 1900)
YF, YB = -0.70, 1.55           # 베드 앞 · 몸통 뒤
BED_Z = 0.85                   # 베드 윗면
BOL_Z1 = BED_Z + 0.150         # 볼스타 윗면 (도면 두께 150)
THROAT_Y = 0.55                # 목(C자 안쪽 벽) 앞면 — 슬라이드 가운데에서 550
HEAD_Z0 = 1.85                 # 머리(위 몸통) 아랫면
TOP = 4.50
SL_Z0 = 1.62                   # 슬라이드 아랫면(상사점 근처)

# ---------- 바닥 ----------
box("바닥", -5, 5, -4, 5, -0.30, 0.0, FLOOR)
box("안전선", -5, 5, -2.05, -1.97, 0.0, 0.002, LINE_Y)

# ---------- 몸통 (C자: 베드 + 목 + 머리) ----------
box("베드", -XW, XW, YF, YB, 0.0, BED_Z, BODY, bevel=0.012)
box("베드_앞단", -XW + 0.06, XW - 0.06, YF - 0.06, YF, 0.10, BED_Z - 0.10, BODY_D, bevel=0.006)
box("받침_앞", -XW - 0.03, XW + 0.03, YF - 0.03, YB + 0.03, 0.0, 0.08, BODY_D)
box("목", -XW, XW, THROAT_Y, YB, BED_Z, HEAD_Z0, BODY, bevel=0.01)
box("머리", -XW, XW, YF + 0.08, YB, HEAD_Z0, TOP, BODY, bevel=0.012)
box("머리_위단", -XW + 0.10, XW - 0.10, YF + 0.40, YB - 0.10, TOP, TOP + 0.10, BODY_D, bevel=0.008)
# 옆판 보강 띠 (사진: 옆면 아래쪽 계단 모양)
for sx in (-1, 1):
    x0, x1 = sorted((sx * XW, sx * (XW + 0.03)))
    box("옆판_보강", x0, x1, THROAT_Y + 0.10, YB - 0.10, 0.10, TOP - 0.20, BODY_D)
    box("옆판_목둘레", x0, x1, YF + 0.10, THROAT_Y + 0.10, BED_Z - 0.35, BED_Z - 0.05, BODY_D)
# 앞 가운데 세로 홈 (슬라이드가 오르내리는 곳) + 양옆 깁 볼트 줄
GX = 0.48
cut(bpy.data.objects["머리"], box("머리_홈칼", -GX, GX, YF - 0.05, YF + 0.20, HEAD_Z0 - 0.1, 3.55, BODY))
for sx in (-1, 1):
    for k in range(8):
        z = 2.45 + 0.18 * k
        cyl("깁볼트", 0.028, sx * (GX + 0.10), YF + 0.07, z, 0.03, BLACK, axis="Y", verts=16)
    box("깁판", min(sx * GX, sx * (GX + 0.04)), max(sx * GX, sx * (GX + 0.04)), YF + 0.08, YF + 0.30, HEAD_Z0, 3.55, BODY_D)

# ---------- 볼스타 1600×950×150 + T홈 5줄 (도면) ----------
bol = box("볼스타", -0.80, 0.80, -0.475, 0.475, BED_Z, BOL_Z1, STEEL, bevel=0.003)
for yy in (-0.30, -0.15, 0.0, 0.15, 0.30):
    for a0, a1 in ((-0.81, -0.15), (0.15, 0.81)):
        cut(bol, tslot_cutter("T홈", "X", yy, a0, a1, top=(BOL_Z1, "down"), neck_w=0.022, neck_d=0.026, head_w=0.036, head_h=0.016))
for xx in (-0.75, 0.75):
    for yy in (-0.40, 0.40):
        cut(bol, cyl("M30탭", 0.015, xx, yy, BOL_Z1, 0.06, STEEL, verts=16))
# 금형(파란 다이셋) + 노란 클램프
box("하형", -0.62, 0.62, -0.38, 0.38, BOL_Z1, BOL_Z1 + 0.20, DIE_B, bevel=0.004)
box("하형_윗판", -0.58, 0.58, -0.34, 0.34, BOL_Z1 + 0.20, BOL_Z1 + 0.26, STEEL_D)
box("상형", -0.58, 0.58, -0.34, 0.34, SL_Z0 - 0.22, SL_Z0, DIE_B, bevel=0.004)
for sx in (-1, 1):
    for yy in (-0.25, 0.25):
        cyl("가이드포스트", 0.025, sx * 0.52, yy, BOL_Z1 + 0.40, 0.30, STEEL, verts=20)

# ---------- 슬라이드 1350×750 (앞 홈 안) ----------
box("슬라이드", -0.675, 0.675, -0.375, 0.375, SL_Z0, HEAD_Z0 + 0.10, BODY_D, bevel=0.006)
box("슬라이드_앞판", -GX + 0.02, GX - 0.02, YF + 0.06, YF + 0.10, SL_Z0 + 0.10, 3.45, BODY_D, bevel=0.004)
box("슬라이드_노란띠", -0.70, 0.70, -0.40, -0.37, SL_Z0, SL_Z0 + 0.10, YELLOW)
box("다이하이트표시", 0.12, 0.30, YF + 0.055, YF + 0.06, 2.95, 3.05, BLACK)

# ---------- 상표·글자·계기판 ----------
def word(txt, loc, rot, size, m, center=True):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    t = bpy.context.object; t.data.body = txt; t.data.align_y = "CENTER"
    if center: t.data.align_x = "CENTER"
    t.data.size = size; t.data.extrude = 0.005; t.data.materials.append(m); t.name = "글자_" + txt
    f = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    if os.path.exists(f): t.data.font = bpy.data.fonts.load(f, check_existing=True)
    return t
box("상표판", -0.30, 0.30, YF + 0.075, YF + 0.08, 4.12, 4.38, mat("상표판_남색", srgb("#2B3A78"), 0.4))
word("SIMPAC", (0.0, YF + 0.072, 4.25), (math.pi / 2, 0, 0), 0.10, WHITE_T)
word("SIMPAC", (-XW - 0.035, 0.0, 3.95), (math.pi / 2, 0, -math.pi / 2), 0.30, mat("옆글자_남색", srgb("#3A4E8C"), 0.4))
word("CS 250", (0.70, YF + 0.075, 2.00), (math.pi / 2, 0, 0), 0.17, WHITE_T)
# 크랭크 각도 계기판 (사진: 앞 위 검은 둥근 판)
cyl("계기판_테", 0.21, 0.30, YF + 0.06, 3.72, 0.04, STEEL_D, axis="Y", verts=48)
cyl("계기판", 0.19, 0.30, YF + 0.04, 3.72, 0.01, BLACK, axis="Y", verts=48)
for k in range(12):
    a = math.radians(30 * k)
    bb = box("눈금", -0.006, 0.006, -0.002, 0.002, -0.025, 0.025, WHITE_T)
    bb.location = (0.30 + 0.15 * math.sin(a), YF + 0.034, 3.72 + 0.15 * math.cos(a)); bb.rotation_euler.y = a
bb = box("바늘", -0.006, 0.006, -0.002, 0.002, 0.0, 0.13, RED); bb.location = (0.30, YF + 0.032, 3.72); bb.rotation_euler.y = math.radians(40)

# ---------- 뒤: 플라이휠·모터 ----------
cyl("플라이휠덮개", 0.70, 0.0, YB + 0.10, 3.55, 0.20, BODY_D, axis="Y", verts=64)
box("모터", -0.35, 0.35, YB - 0.30, YB + 0.20, TOP + 0.10, TOP + 0.55, BODY_D, bevel=0.02)
cyl("모터축", 0.17, 0.0, YB - 0.05, TOP + 0.33, 0.80, BODY_D, axis="X", verts=32)

# ---------- 사다리 (왼쪽 뒤 모서리) ----------
LX = -XW - 0.30
for yy in (YB - 0.60, YB - 0.20):
    cyl("사다리_기둥", 0.02, LX, yy, TOP / 2, TOP + 0.6, BODY, verts=12)
    for zz in (1.0, 2.5, 4.0):
        box("사다리_고정", LX, -XW, yy - 0.02, yy + 0.02, zz, zz + 0.04, BODY)
for k in range(15):
    cyl("사다리_발판", 0.015, LX, YB - 0.40, 0.40 + 0.28 * k, 0.40, BODY, axis="Y", verts=12)

# ---------- 앞 부속: 조작함(주황) · 광전 안전기(노랑·주황) · 작업등 · 피더 ----------
box("조작함_팔", 0.90, 1.10, YF + 0.20, YF + 0.30, 2.30, 2.36, STEEL_D)
box("조작함", 1.02, 1.30, YF + 0.05, YF + 0.30, 1.85, 2.40, ORANGE, bevel=0.01)
box("조작함_화면", 1.07, 1.25, YF + 0.045, YF + 0.05, 2.18, 2.32, BLACK)
for r in range(3):
    for c in range(2):
        cyl("버튼", 0.014, 1.10 + 0.09 * c, YF + 0.04, 2.08 - 0.08 * r, 0.02, RED if (r, c) == (2, 1) else (YELLOW if r == 0 else BLACK), axis="Y", verts=12)
# 주황 전선관 (사진: 위에서 꺾여 내려오는 관)
cyl("전선관_세로", 0.035, 1.18, YF + 0.20, 2.85, 0.90, ORANGE, verts=16)
cyl("전선관_가로", 0.035, 1.06, YF + 0.20, 3.30, 0.28, ORANGE, axis="X", verts=16)
for sx, m in ((-1, YELLOW), (1, ORANGE)):
    box("광전안전기", sx * 0.86 - 0.03, sx * 0.86 + 0.03, YF - 0.12, YF - 0.06, BOL_Z1, BOL_Z1 + 0.75, m, bevel=0.004)
    box("광전안전기_받침", sx * 0.86 - 0.05, sx * 0.86 + 0.05, YF - 0.14, YF - 0.04, BOL_Z1 - 0.03, BOL_Z1, STEEL_D)
LAMP = bpy.data.materials.new("작업등_빛"); LAMP.use_nodes = True
_b = LAMP.node_tree.nodes["Principled BSDF"]
_b.inputs["Emission Color"].default_value = (1, 0.95, 0.85, 1); _b.inputs["Emission Strength"].default_value = 6
box("작업등", -0.45, 0.15, YF - 0.12, YF - 0.06, 1.98, 2.02, LAMP)
for xx in (-0.40, 0.10):
    box("작업등_줄", xx - 0.004, xx + 0.004, YF - 0.10, YF + 0.06, 2.02, 2.70, STEEL_D)
bpy.ops.object.light_add(type="AREA", location=(-0.15, YF - 0.20, 1.96)); L = bpy.context.object
L.data.energy = 12; L.data.size = 0.6; L.rotation_euler = (math.radians(-20), 0, 0)
# 판재 피더 (사진: 왼쪽 하늘색 상자)
box("피더", -1.55, -1.00, YF + 0.05, YF + 0.45, 1.05, 1.32, FEED_B, bevel=0.008)
box("피더_계기", -1.50, -1.15, YF + 0.04, YF + 0.05, 1.34, 1.42, DARK)
box("피더_받침", -1.40, -1.15, YF + 0.10, YF + 0.40, 0.0, 1.05, mat("받침_파랑", srgb("#2A5FA8"), 0.45))
cyl("피더_롤", 0.04, -1.05, YF + 0.25, BOL_Z1 + 0.06, 0.36, STEEL, axis="Y", verts=24)

# ---------- 조명·카메라·렌더 ----------
world = bpy.data.worlds.new("공장"); sc.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.75, 0.78, 0.80, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
for i, (x, y) in enumerate(((-3, -4), (3, -4), (0, 4), (-4, 1))):
    bpy.ops.object.light_add(type="AREA", location=(x, y, 7.0)); L = bpy.context.object
    L.data.energy = 450; L.data.size = 3; L.name = f"천장등{i}"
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
    ("정면", (0.0, -9.0, 2.3), (0.0, 0.0, 2.25), 30),
    ("앞_비스듬히", (-4.6, -6.5, 2.0), (0.0, 0.3, 2.3), 26),       # 사진 방향(왼쪽 앞, 아래에서 올려봄)
    ("옆_왼쪽", (-8.5, 0.4, 2.3), (0.0, 0.4, 2.25), 30),
    ("뒤_비스듬히", (5.5, 7.0, 3.2), (0.0, 0.4, 2.2), 26),
    ("볼스타_확대", (1.2, -2.6, 2.1), (0.0, 0.0, 1.15), 28),
]
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(OUT, "프레스_CS_250.blend")))
try:
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(os.path.join(OUT, "프레스_CS_250.glb")), export_lights=False, export_cameras=False)
except Exception as e:
    print("glb 내보내기 실패:", e)
only = args[args.index("--샷") + 1].split(",") if "--샷" in args else None
for name, loc, tgt, lens in shots:
    if only and name not in only: continue
    sc.camera = look(name, loc, tgt, lens)
    sc.render.filepath = os.path.abspath(os.path.join(OUT, f"{name}.png"))
    bpy.ops.render.render(write_still=True)
    print("렌더 완료:", sc.render.filepath, flush=True)
