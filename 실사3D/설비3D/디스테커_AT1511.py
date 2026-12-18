# KDM 디스테커 AT1511-DT-01 (트랜스퍼 라인 AT1511-A 앞, 쌓인 판재를 한 장씩 떼어 넘겨 주는 기계) 3D 모델
# 색·모양: 현장 사진(주황 팔, 크림색 몸체, 쇠판 그대로인 꽃잎 회전판, 뾰족 끝 안내봉, 스테인리스·빨간 기둥)
# 치수 출처: 181016_태진다이텍_디스테커_승인_도면.dwg (1:1 좌표) — 회전판 Ø1450, 받침틀 1300, 쌓는 칸 높이 535,
#            옮기는 팔 이동 600, 내려놓는 높이(패스라인) F.L+1285
# 사용: .bpy_venv/bin/python -X utf8 실사3D/설비3D/디스테커_AT1511.py <결과폴더> [--샘플 64] [--크기 1600x900] [--샷 정면,...]
# 좌표: x = 좌우(회전판 가운데 0, +x 가 프레스 쪽), y = 앞(-)·뒤(+), z = 위 (바닥 F.L = 0), 단위 m
# 도면 좌표 → 이 좌표: 평면도 (x-3730, y-3650), 측면도 바닥 y=770
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, "프레스_MCL2_300.py"), encoding="utf-8").read()
exec(_src.split("# ---------- 치수")[0])          # 재질·상자·원통 도우미를 같이 씀

IVORY = mat("디스테커_아이보리", srgb("#D9D6C8"), 0.45)
DARK = mat("어두운회색", srgb("#3A3D40"), 0.5)
BLANK = mat("판재_강판", srgb("#AEB3B7"), 0.5, 0.55)
ORANGE = mat("주황", srgb("#E8892A"), 0.45)
BLANK_D = None

# ---------- 치수 ----------
FX0, FX1, FY0, FY1 = -0.54, 0.76, -0.64, 0.66      # 받침틀 1300 × 1300
Z_FR = 0.585                                       # 받침틀 윗면
Z_TT0, Z_TT1 = 0.610, 0.630                        # 회전판(Ø1450) 두께 20
R_TT = 0.725
R_ST = 0.530                                       # 쌓는 칸 6개가 놓인 반지름 (60° 간격)
R_BL = 0.200                                       # 판재 반지름(Ø400)
Z_CAGE = Z_TT1 + 0.535                             # 쌓는 칸 높이 535
PASS = 1.285                                       # 내려놓는 높이
X_PICK, X_DROP = R_ST, R_ST + 0.600                # 집는 곳(쌓는 칸 위) → 600 옮겨 내려놓는 곳
Z_BEAM0, Z_BEAM1 = 1.530, 1.680                    # 옮기는 팔 레일 보

# ---------- 바닥 ----------
box("바닥", -5, 6, -5, 5, -0.30, 0.0, FLOOR)
for (x0, x1, y0, y1) in ((-1.25, 1.85, -1.25, -1.20), (-1.25, 1.85, 1.20, 1.25), (-1.25, -1.20, -1.25, 1.25), (1.80, 1.85, -1.25, 1.25)):
    box("안전선", x0, x1, y0, y1, 0.0, 0.002, LINE_Y)

# ---------- 색 (현장 사진: KDM 주황 팔, 크림색 몸체 상자, 칠 안 한 쇠 회전판, 빨간 기둥) ----------
KDM_OR = mat("KDM_주황", srgb("#F2602A"), 0.42)
CREAM = mat("몸체_크림", srgb("#E4E0CF"), 0.55)
RAW = mat("쇠판_그대로", srgb("#A9AEB1"), 0.42, 0.8)
SUS = mat("스테인리스", srgb("#C4C7C8"), 0.3, 0.9)
RED_P = mat("빨간기둥", srgb("#D8262A"), 0.45)
ALU = mat("알루미늄", srgb("#D7DADC"), 0.35, 0.7)
CUP_B = mat("흡착컵_파랑", srgb("#2F7FD8"), 0.4)
HOSE = mat("호스_파랑", srgb("#1F78C8"), 0.4)

# ---------- 몸체: 크림색 닫힌 상자 (도면의 받침틀을 판으로 덮음) ----------
box("몸체상자", FX0, FX1, FY0, FY1, 0.04, Z_FR, CREAM, bevel=0.008)
box("몸체_굽", FX0 + 0.03, FX1 - 0.03, FY0 + 0.03, FY1 - 0.03, 0.0, 0.04, DARK)
for y in (FY0 - 0.001, FY1 + 0.001):
    for x0 in (FX0 + 0.08, 0.13):
        box("몸체_문틈", x0, x0 + 0.002, y - 0.001, y + 0.001, 0.08, Z_FR - 0.06, DARK)
        box("몸체_손잡이", x0 + 0.48, x0 + 0.50, y - 0.008, y + 0.008, 0.30, 0.42, STEEL_D)
box("주의표지", -0.12, 0.18, FY0 - 0.003, FY0 - 0.001, 0.05, 0.13, mat("주의표지_노랑", srgb("#F3D23A"), 0.5))
for x in (FX0 - 0.03, FX1 - 0.07):
    for y in (FY0 - 0.16, FY1 + 0.06):
        box("앵커판", x, x + 0.10, y, y + 0.10, 0.0, 0.02, STEEL_D)
cyl("회전베어링", 0.18, 0.0, 0.0, Z_FR + 0.012, 0.025, STEEL_D, verts=48)

# ---------- 회전판: 가운데 원판 + 칸마다 팔각 판 (사진: 꽃잎 모양 쇠판) ----------
cyl("회전판_가운데", 0.50, 0.0, 0.0, (Z_TT0 + Z_TT1) / 2, Z_TT1 - Z_TT0, RAW, verts=96)
for k in range(6):
    a = math.radians(60 * k)
    o = cyl("회전판_칸판", 0.205 / math.cos(math.pi / 8), R_ST * math.cos(a), R_ST * math.sin(a), (Z_TT0 + Z_TT1) / 2, Z_TT1 - Z_TT0, RAW, verts=8)
    o.rotation_euler.z = a + math.pi / 8; bpy.ops.object.shade_flat()
    for j in range(5):                                    # 볼트 구멍·누름 원판
        b = a + math.radians(72 * j + 20)
        cyl("누름원판", 0.025, R_ST * math.cos(a) + 0.13 * math.cos(b), R_ST * math.sin(a) + 0.13 * math.sin(b), Z_TT1 + 0.008, 0.016, STEEL, verts=24) if j % 2 == 0 else None

# ---------- 쌓는 칸 6개 (가운데 핀 + 끝이 뾰족한 둥근 안내봉 4개 + ㄱ자 받침) ----------
STACK_H = [0.50, 0.47, 0.30, 0.44, 0.0, 0.49]     # 칸마다 쌓인 높이 (0번 = 집는 곳, 4번 = 빈 칸)
Z_ROD = Z_TT1 + 0.56
for k in range(6):
    a = math.radians(60 * k)
    cx, cy = R_ST * math.cos(a), R_ST * math.sin(a)
    cyl("가운데핀", 0.03, cx, cy, Z_TT1 + 0.28, 0.56, STEEL, verts=24)
    for j in range(4):
        b = a + math.radians(45 + 90 * j)
        gx, gy = cx + (R_BL + 0.022) * math.cos(b), cy + (R_BL + 0.022) * math.sin(b)
        cyl("안내봉", 0.02, gx, gy, (Z_TT1 + Z_ROD) / 2, Z_ROD - Z_TT1, STEEL, verts=24)
        bpy.ops.mesh.primitive_cone_add(radius1=0.02, radius2=0.004, depth=0.04, location=(gx, gy, Z_ROD + 0.02), vertices=24)
        c = bpy.context.object; c.name = "안내봉_끝"; c.data.materials.append(STEEL); bpy.ops.object.shade_smooth()
        sx, sy = cx + (R_BL + 0.06) * math.cos(b), cy + (R_BL + 0.06) * math.sin(b)
        for nm, (u0, u1, w0, w1) in (("ㄱ자받침_밑", (-0.05, 0.05, 0.0, 0.025)), ("ㄱ자받침_세움", (-0.05, 0.05, 0.025, 0.11))):
            bb = box(nm, -0.03, 0.03 if nm.endswith("밑") else -0.005, u0, u1, w0, w1, STEEL_D, bevel=0.002)
            bb.location = (sx, sy, Z_TT1); bb.rotation_euler.z = b
    h = STACK_H[k]
    if h > 0:
        z0 = Z_TT1 + 0.004
        st = cyl("판재더미", R_BL, cx, cy, z0 + h / 2, h, BLANK, verts=96)
        cut(st, cyl("판재구멍", 0.033, cx, cy, z0 + h / 2, h + 0.02, BLANK, verts=24))
        bpy.context.view_layer.objects.active = st; st.select_set(True)
        try: bpy.ops.object.shade_auto_smooth(angle=math.radians(30))
        except Exception: bpy.ops.object.shade_flat()
        for z in range(int(h / 0.012)):                        # 얇은 판이 겹친 결
            cyl("판재결", R_BL + 0.0006, cx, cy, z0 + 0.006 + 0.012 * z, 0.0012, STEEL_D, verts=96)

# ---------- 가운데 고정 기둥 + 위 쇠판(회전하지 않음) + 스테인리스 기둥 + 오른쪽 빨간 기둥 ----------
Z_PF = 1.235                                        # 위 쇠판 (도면 측면도 2005)
cyl("가운데고정기둥", 0.035, 0.0, 0.0, (Z_TT1 + Z_PF) / 2, Z_PF - Z_TT1, BLACK, verts=24)
cyl("가운데기둥_받침", 0.07, 0.0, 0.0, Z_TT1 + 0.01, 0.02, STEEL_D, verts=32)
pf = box("위쇠판", -0.30, 0.86, -0.34, 0.34, Z_PF, Z_PF + 0.016, RAW)
cut(pf, cyl("위쇠판_구멍", 0.24, X_PICK, 0.0, Z_PF, 0.1, RAW, verts=64))       # 집는 머리가 내려가는 구멍
box("위쇠판_주황덮개", -0.30, -0.02, -0.34, -0.14, Z_PF + 0.016, Z_PF + 0.15, KDM_OR, bevel=0.006)
box("스테인리스기둥", 0.18, 0.32, -0.10, 0.10, Z_PF + 0.016, Z_BEAM0, SUS, bevel=0.004)
box("스테인리스기둥_옆판", 0.18, 0.32, 0.10, 0.11, Z_PF + 0.016, Z_BEAM0 - 0.04, STEEL_D)
box("빨간기둥", 0.76, 0.86, -0.20, -0.08, 0.0, Z_PF, RED_P, bevel=0.004)
box("빨간기둥_윗", 0.76, 0.86, -0.20, -0.08, Z_PF + 0.016, Z_BEAM0, RED_P, bevel=0.004)
box("빨간기둥_옆판", 0.74, 0.76, -0.24, 0.0, 0.45, 1.05, mat("기둥_진빨강", srgb("#B81E22"), 0.45))
# 기름 뿌리는 파란 마디 호스 2개 (집는 곳 옆)
for s in (-1, 1):
    for i in range(7):
        t = i / 6
        cyl("마디호스", 0.011, X_PICK - 0.20 + 0.06 * t, s * (0.26 - 0.05 * t), Z_PF + 0.05 - 0.06 * t * t, 0.022, HOSE, verts=12)

# ---------- 옮기는 팔(주황): 레일 상자 + 위 덮개 + 이동대 + 흡착 머리 2개 ----------
box("레일상자", -0.50, 1.40, -0.12, 0.10, Z_BEAM0, Z_BEAM0 + 0.11, KDM_OR, bevel=0.006)
box("위덮개", -0.42, 1.20, -0.06, 0.12, Z_BEAM1 + 0.10, Z_BEAM1 + 0.26, KDM_OR, bevel=0.006)
box("위덮개_받침", 0.20, 0.34, -0.02, 0.08, Z_BEAM0 + 0.11, Z_BEAM1 + 0.10, SUS)
box("위덮개_받침2", 1.00, 1.10, -0.02, 0.08, Z_BEAM0 + 0.11, Z_BEAM1 + 0.10, SUS)
box("명판", 0.28, 0.58, -0.062, -0.06, Z_BEAM1 + 0.13, Z_BEAM1 + 0.23, BLACK)
bpy.ops.object.text_add(location=(0.43, -0.064, Z_BEAM1 + 0.19), rotation=(math.pi / 2, 0, 0))
t = bpy.context.object; t.data.body = "K D M"; t.data.size = 0.05; t.name = "글자_KDM"
t.data.align_x = "CENTER"; t.data.align_y = "CENTER"; t.data.extrude = 0.001; t.data.materials.append(WHITE)
bpy.ops.object.text_add(location=(0.43, -0.064, Z_BEAM1 + 0.148), rotation=(math.pi / 2, 0, 0))
t = bpy.context.object; t.data.body = "INTERNATIONAL"; t.data.size = 0.014; t.name = "글자_INTERNATIONAL"
t.data.align_x = "CENTER"; t.data.align_y = "CENTER"; t.data.extrude = 0.001; t.data.materials.append(WHITE)
box("서보모터", -0.50, -0.38, -0.05, 0.07, Z_BEAM0 + 0.11, Z_BEAM0 + 0.23, BLACK, bevel=0.006)
# 이동대 (두 머리를 600 간격으로 함께 움직임 → 한 번에 집고·내려놓기)
box("이동대", X_PICK - 0.13, X_DROP + 0.13, -0.20, -0.12, Z_BEAM0 - 0.02, Z_BEAM0 + 0.12, KDM_OR, bevel=0.004)
for x, zlow in ((X_PICK, Z_TT1 + 0.004 + STACK_H[0] + 0.03), (X_DROP, PASS + 0.10)):
    box("공압실린더", x - 0.06, x + 0.06, -0.30, -0.20, Z_BEAM0 - 0.04, Z_BEAM0 + 0.16, ALU, bevel=0.004)
    for dx in (-0.05, 0.05):
        cyl("승강봉", 0.012, x + dx, -0.10, (Z_BEAM0 + zlow) / 2, Z_BEAM0 - zlow, STEEL, verts=16)
    cyl("흡착판_위", 0.15, x, -0.10, zlow + 0.09, 0.012, ALU, verts=48)
    cyl("흡착판", 0.17, x, -0.10, zlow + 0.01, 0.014, ALU, verts=48)
    for j in range(8):
        b = math.radians(45 * j)
        cyl("흡착컵", 0.018, x + 0.12 * math.cos(b), -0.10 + 0.12 * math.sin(b), zlow - 0.008, 0.024, CUP_B, verts=16)
    for dx in (-0.03, 0.03):                                  # 공기 호스 (파랑·주황)
        cyl("공기호스", 0.004, x + dx, -0.25, Z_BEAM0 + 0.26, 0.20, HOSE if dx < 0 else ORANGE, verts=8)
# 집는 머리 아래 들린 판 한 장
cyl("들린판", R_BL, X_PICK, -0.10, Z_TT1 + 0.004 + STACK_H[0] + 0.012, 0.0025, BLANK, verts=96)
# 케이블 체인 (팔 왼쪽 끝 U자 고리, 사진처럼 바깥으로 둥글게)
for i in range(18):
    t = i / 17
    if t < 0.35:   x, z = -0.10 - 0.40 * (t / 0.35), Z_BEAM1 + 0.30
    elif t < 0.65: a = math.pi * (t - 0.35) / 0.30; x, z = -0.50 - 0.13 * math.sin(a), Z_BEAM1 + 0.17 + 0.13 * math.cos(a)
    else:          x, z = -0.50 + 0.40 * ((t - 0.65) / 0.35), Z_BEAM1 + 0.04
    box("케이블체인", x - 0.024, x + 0.024, -0.06, 0.04, z - 0.022, z + 0.022, BLACK)

# ---------- 내려놓는 곳: 크림색 상자(숫자판) + 주황 받침 + 둥근 판 (높이 1285) ----------
box("오른쪽상자", X_DROP - 0.22, X_DROP + 0.30, -0.36, 0.30, 0.0, PASS - 0.19, CREAM, bevel=0.008)
box("숫자판", X_DROP - 0.16, X_DROP + 0.02, -0.362, -0.36, PASS - 0.48, PASS - 0.36, BLACK)
box("숫자판_글자창", X_DROP - 0.14, X_DROP - 0.02, -0.364, -0.362, PASS - 0.42, PASS - 0.38, mat("숫자창", srgb("#7FD2E8"), 0.3))
box("오른쪽상자_구멍덮개", X_DROP - 0.16, X_DROP + 0.10, -0.362, -0.36, 0.08, 0.30, DARK)
box("주황받침", X_DROP - 0.20, X_DROP + 0.26, -0.24, 0.20, PASS - 0.19, PASS - 0.04, KDM_OR, bevel=0.006)
cyl("받침대_판", 0.22, X_DROP, -0.10, PASS - 0.02, 0.008, RAW, verts=64)
for k in range(4):
    a = math.radians(45 + 90 * k)
    box("맞춤블록", X_DROP + 0.20 * math.cos(a) - 0.02, X_DROP + 0.20 * math.cos(a) + 0.02,
        -0.10 + 0.20 * math.sin(a) - 0.02, -0.10 + 0.20 * math.sin(a) + 0.02, PASS - 0.016, PASS + 0.03, WHITE)
cyl("내려놓은판", R_BL, X_DROP, -0.10, PASS - 0.012, 0.0025, BLANK, verts=96)
# 바닥 옆 주황 센서 상자 + 노란 선
box("주황센서상자", 0.70, 0.95, -0.98, -0.72, 0.45, 0.60, KDM_OR, bevel=0.006)
box("센서상자_다리", 0.80, 0.84, -0.87, -0.83, 0.0, 0.45, STEEL_D)

# ---------- 조명·카메라·렌더 ----------
world = bpy.data.worlds.new("공장"); sc.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.75, 0.78, 0.80, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
for i, (x, y) in enumerate(((-2.5, -3), (2.5, -3), (0, 3))):
    bpy.ops.object.light_add(type="AREA", location=(x, y, 5.0)); L = bpy.context.object
    L.data.energy = 260; L.data.size = 3; L.name = f"천장등{i}"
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
    ("정면", (0.30, -5.2, 1.3), (0.30, 0.0, 1.0), 30),
    ("앞_비스듬히", (-2.6, -3.6, 2.4), (0.35, 0.0, 0.9), 28),
    ("위에서", (0.30, -1.2, 5.2), (0.30, 0.0, 0.6), 26),
    ("뒤_비스듬히", (3.2, 3.4, 2.3), (0.35, 0.0, 0.9), 28),
    ("집기_확대", (1.6, -1.9, 1.75), (0.80, 0.0, 1.15), 30),
]
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(OUT, "디스테커_AT1511.blend")))
try:
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(os.path.join(OUT, "디스테커_AT1511.glb")), export_lights=False, export_cameras=False)
except Exception as e:
    print("glb 내보내기 실패:", e)
only = args[args.index("--샷") + 1].split(",") if "--샷" in args else None
for name, loc, tgt, lens in shots:
    if only and name not in only: continue
    sc.camera = look(name, loc, tgt, lens)
    sc.render.filepath = os.path.abspath(os.path.join(OUT, f"{name}.png"))
    bpy.ops.render.render(write_still=True)
    print("렌더 완료:", sc.render.filepath, flush=True)
