# KDM 디스테커 AT1511-DT-01 (트랜스퍼 라인 AT1511-A 앞, 쌓인 판재를 한 장씩 떼어 넘겨 주는 기계) 3D 모델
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

# ---------- 받침틀 (각관 100, 네 귀 다리 + 수평 보 + 수평 조절 발) ----------
LEG = 0.10
for x in (FX0, FX1 - LEG):
    for y in (FY0, FY1 - LEG):
        box("다리", x, x + LEG, y, y + LEG, 0.03, Z_FR - 0.065, IVORY, bevel=0.004)
        box("수평조절발", x - 0.01, x + LEG + 0.01, y - 0.01, y + LEG + 0.01, 0.0, 0.03, STEEL_D)
for z0, z1 in ((Z_FR - 0.065, Z_FR), (0.11, 0.17)):
    box("보_앞", FX0, FX1, FY0, FY0 + LEG, z0, z1, IVORY, bevel=0.004)
    box("보_뒤", FX0, FX1, FY1 - LEG, FY1, z0, z1, IVORY, bevel=0.004)
    box("보_왼", FX0, FX0 + LEG, FY0, FY1, z0, z1, IVORY, bevel=0.004)
    box("보_오른", FX1 - LEG, FX1, FY0, FY1, z0, z1, IVORY, bevel=0.004)
box("가운데보", FX0, FX1, -0.06, 0.06, Z_FR - 0.065, Z_FR, IVORY, bevel=0.004)
box("윗판", FX0 + 0.02, FX1 - 0.02, FY0 + 0.02, FY1 - 0.02, Z_FR, Z_FR + 0.012, IVORY)
# 귀마다 바닥 고정 앵커판 (도면: 틀 밖으로 나온 판)
for x in (FX0 - 0.03, FX1 - 0.07):
    for y, s in ((FY0 - 0.16, 1), (FY1 + 0.06, -1)):
        box("앵커판", x, x + 0.10, y, y + 0.10, 0.0, 0.02, STEEL_D)
        cyl("앵커볼트", 0.012, x + 0.05, y + 0.05, 0.03, 0.02, DARK, verts=12)

# ---------- 회전 구동부 (틀 아래 감속기 + 모터) ----------
box("감속기", -0.07, 0.08, -0.09, 0.09, 0.40, Z_FR - 0.065, DARK, bevel=0.006)
cyl("구동모터", 0.075, 0.0, -0.25, 0.47, 0.32, BLUE, axis="Y", verts=32)
cyl("모터_끝덮개", 0.068, 0.0, -0.42, 0.47, 0.03, DARK, axis="Y", verts=32)
cyl("회전축", 0.05, 0.0, 0.0, (Z_FR + Z_TT0) / 2, Z_TT0 - Z_FR + 0.01, STEEL, verts=32)
cyl("회전베어링", 0.18, 0.0, 0.0, Z_FR + 0.012, 0.012, STEEL_D, verts=48)

# ---------- 회전판 Ø1450 ----------
cyl("회전판", R_TT, 0.0, 0.0, (Z_TT0 + Z_TT1) / 2, Z_TT1 - Z_TT0, IVORY, verts=128)
cyl("회전판_테두리", R_TT + 0.004, 0.0, 0.0, Z_TT0 + 0.004, 0.008, GREEN_D, verts=128)
# 판 아래 받침 바퀴(캠 팔로워) 6개
for k in range(6):
    a = math.radians(30 + 60 * k)
    cyl("받침바퀴", 0.03, 0.62 * math.cos(a), 0.62 * math.sin(a), Z_TT0 - 0.012, 0.024, DARK, verts=24)

# ---------- 쌓는 칸 6개 (판재 받침 + 가운데 핀 + 바깥 안내봉 3개 + 위 테) ----------
STACK_H = [0.075, 0.42, 0.38, 0.30, 0.0, 0.34]     # 칸마다 쌓인 높이 (0번 = 집는 곳, 4번 = 빈 칸)
for k in range(6):
    a = math.radians(60 * k)
    cx, cy = R_ST * math.cos(a), R_ST * math.sin(a)
    cyl("칸받침", 0.215, cx, cy, Z_TT1 + 0.008, 0.016, STEEL_D, verts=64)
    cyl("가운데핀", 0.035, cx, cy, Z_TT1 + 0.27, 0.54, STEEL, verts=24)
    for j in range(3):                                         # 판재 바깥을 잡는 안내봉 (도면: 반지름 방향으로 조절)
        b = a + math.radians(60 + 120 * j)
        gx, gy = cx + (R_BL + 0.025) * math.cos(b), cy + (R_BL + 0.025) * math.sin(b)
        box("안내봉", gx - 0.02, gx + 0.02, gy - 0.02, gy + 0.02, Z_TT1, Z_CAGE, ORANGE if j == 0 else STEEL, bevel=0.003)
        sx, sy = cx + (R_BL + 0.06) * math.cos(b), cy + (R_BL + 0.06) * math.sin(b)
        bb = box("안내봉_조절블록", -0.045, 0.045, -0.03, 0.03, -0.02, 0.02, DARK)
        bb.location = (sx, sy, Z_TT1 + 0.02); bb.rotation_euler.z = b
    h = STACK_H[k]
    if h > 0:
        st = cyl("판재더미", R_BL, cx, cy, Z_TT1 + 0.016 + h / 2, h, BLANK, verts=96)
        cut(st, cyl("판재구멍", 0.04, cx, cy, Z_TT1 + 0.016 + h / 2, h + 0.02, BLANK, verts=24))
        bpy.context.view_layer.objects.active = st; st.select_set(True)
        try: bpy.ops.object.shade_auto_smooth(angle=math.radians(30))
        except Exception: bpy.ops.object.shade_flat()
        for z in range(int(h / 0.04)):                         # 겹친 판 결 (얇은 줄)
            cyl("판재결", R_BL + 0.0008, cx, cy, Z_TT1 + 0.016 + 0.02 + 0.04 * z, 0.0015, STEEL_D, verts=96)
    ring = cyl("윗테", R_BL + 0.06, cx, cy, Z_CAGE, 0.012, STEEL_D, verts=64)
    cut(ring, cyl("윗테칼", R_BL + 0.03, cx, cy, Z_CAGE, 0.03, STEEL_D, verts=64))

# 집는 곳 옆 자석 띄우개(맨 위 판을 한 장씩 떼어 띄움) 2개
for s in (-1, 1):
    b = math.radians(90 * s)
    mx, my = X_PICK + (R_BL + 0.09) * math.cos(b), (R_BL + 0.09) * math.sin(b)
    box("자석띄우개", mx - 0.06, mx + 0.06, my - 0.035, my + 0.035, Z_TT1 + 0.05, Z_TT1 + 0.33, mat("자석_빨강", srgb("#B22A22"), 0.4), bevel=0.006)
    box("자석띄우개_받침", mx - 0.03, mx + 0.03, my - 0.02, my + 0.02, Z_TT1 + 0.33, Z_CAGE - 0.02, STEEL_D)

# ---------- 옮기는 팔(셔틀): 기둥 + 레일 보 + 이동대 + 흡착 머리 2개 ----------
for x, y in ((0.88, -0.78), (0.88, 0.78), (-0.66, 0.78)):
    box("팔기둥", x - 0.075, x + 0.075, y - 0.075, y + 0.075, 0.02, Z_BEAM1, IVORY, bevel=0.005)
    box("팔기둥_밑판", x - 0.13, x + 0.13, y - 0.13, y + 0.13, 0.0, 0.02, STEEL_D)
box("가로보_오른", 0.80, 0.96, -0.85, 0.85, Z_BEAM0 - 0.02, Z_BEAM0 + 0.15, IVORY, bevel=0.005)
box("가로보_왼", -0.74, -0.58, 0.05, 0.85, Z_BEAM0 - 0.02, Z_BEAM0 + 0.15, IVORY, bevel=0.005)
box("레일보", -0.50, 1.385, -0.11, 0.11, Z_BEAM0, Z_BEAM1, IVORY, bevel=0.006)
for y in (-0.07, 0.07):
    box("직선레일", -0.45, 1.35, y - 0.012, y + 0.012, Z_BEAM1, Z_BEAM1 + 0.02, STEEL)
box("서보모터", -0.50, -0.36, -0.07, 0.07, Z_BEAM1, Z_BEAM1 + 0.14, BLUE, bevel=0.006)
# 이동대 (두 머리를 600 간격으로 함께 움직임 → 한 번에 집고·내려놓기)
box("이동대", X_PICK - 0.12, X_DROP + 0.12, -0.17, 0.17, Z_BEAM1 + 0.02, Z_BEAM1 + 0.06, STEEL_D, bevel=0.004)
for x, zlow in ((X_PICK, Z_TT1 + 0.016 + STACK_H[0] + 0.06), (X_DROP, PASS + 0.08)):
    cyl("승강실린더", 0.045, x, -0.15, Z_BEAM1 - 0.05, 0.22, STEEL, verts=32)
    rod_top = Z_BEAM1 - 0.16
    cyl("승강봉", 0.018, x, -0.15, (rod_top + zlow) / 2, rod_top - zlow, STEEL, verts=24)
    box("이동대_팔", x - 0.06, x + 0.06, -0.20, 0.0, Z_BEAM1 + 0.02, Z_BEAM1 + 0.06, STEEL_D)
    box("이동대_내림판", x - 0.06, x + 0.06, -0.20, -0.10, Z_BEAM0 - 0.12, Z_BEAM1 + 0.02, STEEL_D)
    box("흡착판", x - 0.17, x + 0.17, -0.17, 0.17, zlow - 0.02, zlow, DARK, bevel=0.004)
    for dx in (-0.12, 0.12):
        for dy in (-0.12, 0.12):
            cyl("흡착컵", 0.03, x + dx, dy, zlow - 0.04, 0.04, BLACK, verts=24)
# 집는 머리가 들어 올린 맨 위 판 한 장
cyl("들린판", R_BL, X_PICK, 0.0, Z_TT1 + 0.016 + STACK_H[0] + 0.02, 0.0025, BLANK, verts=96)
# 케이블 체인 (보 왼쪽 위 U자 고리)
for i in range(14):
    t = i / 13
    if t < 0.4:   x, z = -0.38 + 0.4 * (t / 0.4), Z_BEAM1 + 0.05
    elif t < 0.6: a = math.pi * (t - 0.4) / 0.2; x, z = 0.02 + 0.09 * math.sin(a), Z_BEAM1 + 0.14 - 0.09 * math.cos(a)
    else:         x, z = 0.02 - 0.4 * ((t - 0.6) / 0.4), Z_BEAM1 + 0.23
    box("케이블체인", x - 0.025, x + 0.025, -0.04, 0.04, z - 0.03, z + 0.03, BLACK)
box("케이블체인_받침", -0.42, 0.06, -0.06, 0.06, Z_BEAM1, Z_BEAM1 + 0.02, STEEL_D)

# ---------- 내려놓는 곳 (둥근 받침대 + 가운데 맞춤 날개 6개, 높이 1285) ----------
cyl("받침대_기둥", 0.07, X_DROP, 0.0, (PASS - 0.04) / 2, PASS - 0.04, IVORY, verts=32)
box("받침대_밑판", X_DROP - 0.18, X_DROP + 0.18, -0.18, 0.18, 0.0, 0.025, STEEL_D)
cyl("받침대_판", 0.19, X_DROP, 0.0, PASS - 0.02, 0.04, STEEL_D, verts=64)
for k in range(6):
    a = math.radians(60 * k)
    ar = box("맞춤날개", -0.085, 0.085, -0.012, 0.012, -0.01, 0.01, STEEL)
    ar.location = (X_DROP + 0.095 * math.cos(a), 0.095 * math.sin(a), PASS + 0.01); ar.rotation_euler.z = a
    cyl("맞춤핀", 0.012, X_DROP + 0.215 * math.cos(a), 0.215 * math.sin(a), PASS + 0.03, 0.06, ORANGE, verts=16)
cyl("내려놓은판", R_BL, X_DROP, 0.0, PASS + 0.022, 0.0025, BLANK, verts=96)
cyl("두장감지센서", 0.022, X_DROP + 0.26, 0.0, PASS + 0.05, 0.05, mat("센서_노랑", srgb("#E9C31B"), 0.4), verts=16)

# ---------- 조작함 (틀 오른쪽 뒤) + 경광등 ----------
box("조작함", 0.78, 0.90, 0.30, 0.46, 0.85, 1.15, mat("조작함_회색", srgb("#C8CCCF"), 0.45), bevel=0.006)
box("조작함_다리", 0.82, 0.86, 0.36, 0.40, 0.0, 0.85, STEEL_D)
for i, (z, m) in enumerate(((1.08, mat("버튼_초록", srgb("#2DA84A"), 0.3)), (1.00, RED), (0.92, YELLOW))):
    cyl("버튼", 0.016, 0.905, 0.38, z, 0.02, m, axis="X", verts=16)
for i, m in enumerate((RED, YELLOW, mat("경광_초록", srgb("#2DA84A"), 0.3))):
    cyl("경광등", 0.035, -0.66, 0.78, Z_BEAM1 + 0.30 - 0.07 * i, 0.07, m, verts=24)
cyl("경광등_대", 0.012, -0.66, 0.78, Z_BEAM1 + 0.06, 0.12, STEEL_D, verts=12)

# 명판
bpy.ops.object.text_add(location=(0.10, FY0 - 0.002, Z_FR - 0.035), rotation=(math.pi / 2, 0, 0))
t = bpy.context.object; t.data.body = "KDM  DESTACKER  AT1511-DT-01"; t.data.size = 0.028
t.data.align_x = "CENTER"; t.data.align_y = "CENTER"; t.data.extrude = 0.001; t.data.materials.append(BLUE)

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
