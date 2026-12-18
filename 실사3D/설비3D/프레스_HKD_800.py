# 화일플러스 HKD-800 (800톤 세미-H 더블 너클 프레스, 트랜스퍼 라인) 3D 모델
# 치수 출처: 사양도 3S-3372 REV1(PDF), 150406 프레스 취부TAP 참고도(DWG, 1:1 좌표), 볼스터 TAP 참고도(PDF)
# 사용: .bpy_venv/bin/python -X utf8 실사3D/설비3D/프레스_HKD_800.py <결과폴더> [--샘플 64] [--크기 1600x900] [--샷 정면,...] [--색 연두|회색]
# 좌표: x = 좌우(볼스터 가운데 0), y = 앞(-)·뒤(+), z = 위 (공장 바닥 F.L = 0), 단위 m
# 이 기계는 바닥 구덩이(피트)에 놓임: 본체 밑면 F.L-500, 방진구 아래 F.L-766, 볼스터 윗면 F.L+900
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, "프레스_MCL2_300.py"), encoding="utf-8").read()
exec(_src.split("# ---------- 치수")[0])          # 재질·상자·원통·홈 칼·인자 읽기 도우미를 같이 씀

COLOR = args[args.index("--색") + 1] if "--색" in args else "연두"
GREEN = mat("프레스_민트연두", srgb("#86C983"), 0.42)   # 현장 사진: 부드러운 민트빛 연두
GREEN_D = mat("프레스_민트진연두", srgb("#6CAF6A"), 0.45)
BODY = GREEN if COLOR == "연두" else mat("프레스_회색", srgb("#C9CCC8"), 0.4)
BODY_D = GREEN_D if COLOR == "연두" else mat("프레스_진회색", srgb("#8E928E"), 0.45)
DARK = mat("어두운회색", srgb("#3A3D40"), 0.5)
ORANGE = mat("주황", srgb("#E8892A"), 0.45)

# ---------- 치수 (mm → m) ----------
XO, XI = 2.26, 1.76               # 기둥 바깥·안쪽 (크라운 4520, 기둥 500)
XB = 2.27                         # 베이스 4540
YF, YB = -1.44, 3.20              # 앞·뒤 (측면도 120+1320 | 1320+1680+200, 깊이 4640)
Z_PIT = -0.766                    # 방진구 바닥(피트 바닥)
Z_BASE = -0.500                   # 본체 밑면
BOL_Z0, BOL_Z1 = 0.620, 0.900     # 볼스터 280, 윗면 F.L+900
DH, ST, ADJ = 0.700, 0.350, 0.120
SL_BDC = BOL_Z1 + DH              # 1.600 (하사점)
SL_Z0 = SL_BDC + ST               # 1.950 (상사점, 그림 자세)
CR_Z0 = 3.940                     # 크라운 아랫면(앞 창 윗변)
TOP = 5.967                       # 본체 윗면 (6467 - 500)
BAL_TOP = 6.357                   # 밸런스 실린더 끝 (6857)

# ---------- 바닥 + 피트(구덩이) ----------
flo = box("바닥", -8, 8, -7, 9, -0.30, 0.0, FLOOR)
cut(flo, box("피트칼", -2.65, 2.65, -1.85, 3.60, -1.0, 0.1, FLOOR))
box("피트바닥", -2.65, 2.65, -1.85, 3.60, Z_PIT - 0.05, Z_PIT, mat("콘크리트", srgb("#9A9A96"), 0.8))
for (x0, x1, y0, y1) in ((-2.67, -2.65, -1.85, 3.60), (2.65, 2.67, -1.85, 3.60), (-2.65, 2.65, -1.87, -1.85), (-2.65, 2.65, 3.60, 3.62)):
    box("피트벽", x0, x1, y0, y1, Z_PIT, 0.0, mat("콘크리트벽", srgb("#8C8C88"), 0.85))
box("피트_안전난간", -2.70, -2.66, -1.85, -1.81, 0.0, 1.05, YELLOW)
box("출입제한선", -8, 8, -3.0, -2.9, 0.0, 0.002, LINE_Y)

# ---------- 방진구(10개, AHS-250) ----------
pads = [(x, y) for x in (-2.06, 0.0, 2.06) for y in (-1.32, 0.0, 1.32, 3.0)]
pads = [p for p in pads if p not in ((0.0, 0.0), (0.0, 1.32))]          # 10개
for x, y in pads:
    cyl("방진구_고무", 0.20, x, y, Z_PIT + 0.07, 0.14, BLACK, verts=32)
    box("방진구_판", x - 0.22, x + 0.22, y - 0.22, y + 0.22, Z_PIT + 0.14, Z_PIT + 0.18, STEEL_D)
    box("방진구_받침", x - 0.16, x + 0.16, y - 0.16, y + 0.16, Z_PIT + 0.18, Z_BASE, STEEL_D)

# ---------- 베이스·베드 ----------
box("베이스", -XB, XB, YF, YB, Z_BASE, Z_BASE + 0.12, BODY, bevel=0.01)
box("베드", -XO, XO, YF + 0.02, YB - 0.02, Z_BASE + 0.12, BOL_Z0, BODY, bevel=0.01)
box("베드_앞홈", -1.55, 1.55, YF - 0.005, YF + 0.10, -0.40, 0.45, BODY_D)              # 앞 아래 들어간 면
# 볼스터 (3300×1500×280) + 앞·뒤면 8-M12 TAP, 양옆 12-M20 TAP(트랜스퍼 취부)
bol = box("볼스터", -1.65, 1.65, -0.75, 0.75, BOL_Z0, BOL_Z1, STEEL, bevel=0.004)
for yy, sgn in ((-0.75, 1), (0.75, -1)):
    for xx in (-1.58, -1.47, 1.47, 1.58):
        for zz in (BOL_Z1 - 0.08, BOL_Z1 - 0.16):
            cut(bol, cyl("M12탭", 0.006, xx, yy, zz, 0.06, STEEL, axis="Y", verts=12))
# 트랜스퍼 취부판(측면 창 양옆, 12-M20 TAP)
for sx in (-1, 1):
    for yy in (-0.8775, 0.8775):
        box("트랜스퍼취부판", sx * XO - 0.02 if sx > 0 else -XO - 0.02, sx * XO + 0.02 if sx > 0 else -XO + 0.02,
            yy - 0.06, yy + 0.06, 0.74, 1.30, STEEL_D)
        for k in range(4):
            cyl("M20탭", 0.010, sx * (XO + 0.021), yy, 0.79 + k * 0.116, 0.01, BLACK, axis="X", verts=12)

# ---------- 기둥(좌우) — 아래 측면 개구(1600×750, 볼스터 위 100) ----------
for sx in (-1, 1):
    x0, x1 = sorted((sx * XI, sx * XO))
    c = box("기둥", x0, x1, YF, YB, BOL_Z0, TOP, BODY, bevel=0.012)
    w = box("측면창칼", x0 - 0.1, x1 + 0.1, -0.80, 0.80, BOL_Z1 + 0.10, BOL_Z1 + 0.85, BODY)
    bv = w.modifiers.new("둥글게", "BEVEL"); bv.width = 0.06; bv.segments = 5
    cut(c, w)
    # 기둥 앞면 가드판(30mm)·옆면 띠(본체 위아래 이음, 측면도 가로줄)
    box("기둥_가드판", x0 + 0.02, x1 - 0.02, YF - 0.03, YF, -0.45, 1.85, BODY_D)
    box("옆띠", (x1 if sx > 0 else x0 - 0.03), (x1 + 0.03 if sx > 0 else x0), YF - 0.03, YB + 0.03, 1.86, 1.98, BODY_D)
    # 옆면 덮개판(측면도 사각 패널들) — 바깥으로 1cm
    xs0, xs1 = (x1, x1 + 0.012) if sx > 0 else (x0 - 0.012, x0)
    PX = lambda px: 10078 + (px - 973) * 9.37 - 11521   # 측면도 그림 좌표 → y(mm)
    PZ = lambda py: 5762 + (820 - py) * 9.35 - 4862     # → z(mm)
    for (a, b, cz0, cz1) in ((1090, 1162, 285, 435), (1245, 1455, 368, 625), (983, 1033, 650, 705), (1277, 1357, 650, 705),
                             (1395, 1460, 650, 705), (983, 1033, 720, 760), (1277, 1357, 720, 760), (1395, 1460, 720, 760),
                             (1000, 1047, 925, 960), (1097, 1157, 900, 960), (1207, 1255, 925, 960), (1277, 1357, 920, 960),
                             (1410, 1460, 920, 960)):
        box("옆덮개", xs0, xs1, PX(a) / 1000, PX(b) / 1000, PZ(cz1) / 1000, PZ(cz0) / 1000, BODY_D if COLOR != "연두" else GREEN_D, bevel=0.004)
    # 슬라이드 깁 점검창(볼트 12개)
    gp = box("깁점검판", xs0, xs1 + 0.01 * sx, -0.36, 0.36, 2.08, 3.59, BODY, bevel=0.01)
    for yy in (-0.28, 0.28):
        for zz in (2.18, 2.40, 2.62, 3.05, 3.27, 3.49):
            cyl("깁볼트", 0.022, (xs1 + 0.02) if sx > 0 else (xs0 - 0.02), yy, zz, 0.02, RED, axis="X", verts=14)
    # 옆 문 달린 함(측면도 아래 오른쪽 문)
    box("옆함", xs0 - (0.0 if sx > 0 else 0.02), xs1 + (0.02 if sx > 0 else 0.0), 1.34, 2.30, -0.40 + 0.58, 1.13, BODY, bevel=0.01)
    for yy in (1.80, 1.84):
        box("옆함_손잡이", (xs1 + 0.02) if sx > 0 else (xs0 - 0.04), (xs1 + 0.04) if sx > 0 else (xs0 - 0.02), yy - 0.008, yy + 0.008, 0.55, 0.72, STEEL_D)
    # 기둥 위 밸런스 실린더(크라운 위 기둥 자리 2개씩)
    for yy in (-0.97, 0.97):
        box("실린더받침", sx * 2.0 - 0.17, sx * 2.0 + 0.17, yy - 0.17, yy + 0.17, TOP, TOP + 0.20, BODY)
        cyl("밸런스실린더", 0.13, sx * 2.0, yy, TOP + 0.29, 0.20, STEEL, verts=32)
        cyl("실린더뚜껑", 0.15, sx * 2.0, yy, BAL_TOP - 0.01, 0.03, BODY_D, verts=32)

# ---------- 크라운 ----------
box("크라운", -XI, XI, YF, YB, CR_Z0, TOP, BODY, bevel=0.012)
box("크라운_앞판", -XI + 0.03, XI - 0.03, YF - 0.03, YF, CR_Z0 + 0.05, TOP - 0.05, BODY, bevel=0.008)
# 크라운 아래 너클 하우징 2개(앞 창 위 튀어나온 곳)
for sx in (-1, 1):
    x0, x1 = sorted((sx * 0.53, sx * 1.35))
    cyl("너클하우징", 0.36, (x0 + x1) / 2, -0.20, (3.62 + CR_Z0) / 2, CR_Z0 - 3.62, BODY, verts=64)   # 사진: 창 위 큰 둥근 통
    cyl("너클하우징_테", 0.38, (x0 + x1) / 2, -0.20, CR_Z0 - 0.03, 0.06, BODY_D, verts=64)
cyl("가운데_연결봉", 0.05, 0.0, -0.20, (3.62 + CR_Z0) / 2, CR_Z0 - 3.62, STEEL, verts=24)
# 가운데 위 밸런스 실린더 묶음(4개)
box("윗판", -0.55, 0.55, -0.45, 0.45, TOP, TOP + 0.05, BODY_D)
for xx in (-0.32, 0.32):
    for yy in (-0.32, 0.32):
        cyl("작은실린더", 0.06, xx, yy, TOP + 0.13, 0.16, STEEL, verts=24)
# 뒤쪽 메인모터·구동부 덮개(측면도 오른쪽 큰 판 자리, 크라운 뒤 아래로 내려옴)
box("구동부_뒤", -XI, XI, 1.10, YB, 2.40, CR_Z0, BODY, bevel=0.01)
box("메인모터", -0.6, 0.6, 2.2, 3.1, TOP + 0.0, TOP + 0.70, BODY_D, bevel=0.03)
cyl("모터축덮개", 0.32, 0.0, 2.65, TOP + 0.35, 1.25, BODY_D, axis="X", verts=40)
# 상표·모델 글자
def word(txt, x, y, z, size, m, rot=(math.pi / 2, 0, 0), italic=False, center=True):
    bpy.ops.object.text_add(location=(x, y, z), rotation=rot)
    t = bpy.context.object; t.data.body = txt; t.data.align_y = "CENTER"
    if center: t.data.align_x = "CENTER"
    t.data.size = size; t.data.extrude = 0.006; t.data.materials.append(m); t.name = "글자_" + txt
    if italic: t.data.shear = 0.2
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"):
        if os.path.exists(f): t.data.font = bpy.data.fonts.load(f, check_existing=True); break
    return t
HIM_W = mat("글자_흰색", srgb("#F4F6F4"), 0.4)
word("HIM", 0.0, YF - 0.035, 5.30, 0.62, HIM_W)
word("HWAIL PLUS", 0.0, YF - 0.035, 4.88, 0.17, HIM_W)
# 크라운 위 안전 난간 (사진: 연두색 난간)
RAIL = mat("난간_연두", srgb("#B5DEB0"), 0.45)
rx0, rx1, ry0, ry1 = -1.70, 1.70, YF + 0.08, YB - 0.10
for zz in (TOP + 0.55, TOP + 1.10):
    for (a0, a1, b0, b1) in ((rx0, rx1, ry0, ry0 + 0.04), (rx0, rx1, ry1 - 0.04, ry1), (rx0, rx0 + 0.04, ry0, ry1), (rx1 - 0.04, rx1, ry0, ry1)):
        box("난간_가로대", a0, a1, b0, b1, zz - 0.02, zz + 0.02, RAIL)
for xx in [rx0 + i * (rx1 - rx0) / 6 for i in range(7)]:
    for yy in (ry0 + 0.02, ry1 - 0.02):
        box("난간_기둥", xx - 0.02, xx + 0.02, yy - 0.02, yy + 0.02, TOP, TOP + 1.12, RAIL)
for yy in [ry0 + i * (ry1 - ry0) / 5 for i in range(1, 5)]:
    for xx in (rx0 + 0.02, rx1 - 0.02):
        box("난간_기둥", xx - 0.02, xx + 0.02, yy - 0.02, yy + 0.02, TOP, TOP + 1.12, RAIL)

# ---------- 슬라이드 (3300×1400, 상사점) ----------
box("슬라이드_아랫판", -1.65, 1.65, -0.70, 0.70, SL_Z0, SL_Z0 + 0.25, STEEL, bevel=0.004)
box("슬라이드_몸통", -1.60, 1.60, -0.68, 0.68, SL_Z0 + 0.25, 3.62, BODY, bevel=0.012)
box("슬라이드_앞판", -1.45, 1.45, -0.72, -0.68, SL_Z0 + 0.32, 3.50, BODY, bevel=0.006)
word("HKD-800", -0.85, -0.725, 3.05, 0.22, HIM_W)
box("슬라이드_노란띠", -1.65, 1.65, -0.715, -0.70, SL_Z0 + 0.02, SL_Z0 + 0.13, YELLOW)
for i in range(22):
    xx = -1.60 + i * 0.15
    sb = box("노란띠_검정", -0.025, 0.025, -0.003, 0.003, -0.055, 0.055, BLACK)
    sb.location = (xx, -0.72, SL_Z0 + 0.075); sb.rotation_euler.y = math.radians(35)
# 트랜스퍼 바 2줄 (사진: 금형 앞뒤를 가로지르는 노란 바 + 핑거)
for yy in (-0.62, 0.62):
    box("트랜스퍼바", -2.70, 2.70, yy - 0.06, yy + 0.06, 1.42, 1.54, YELLOW, bevel=0.006)
    for i in range(8):
        xx = -1.40 + i * 0.40
        box("트랜스퍼_핑거", xx - 0.04, xx + 0.04, yy - (0.14 if yy < 0 else -0.06), yy + (0.06 if yy < 0 else 0.14), 1.40, 1.45, DARK)
box("조정카운터", 0.55, 0.80, -0.76, -0.72, 2.82, 2.98, DARK, bevel=0.005)
box("조정카운터_창", 0.59, 0.76, -0.765, -0.76, 2.86, 2.94, WHITE)
# 슬라이드 깁 가드(앞, 기둥 안쪽 세로 판)
for sx in (-1, 1):
    x0, x1 = sorted((sx * 1.49, sx * 1.74))
    box("깁가드", x0, x1, YF + 0.05, -0.60, 2.12, 3.64, BODY_D, bevel=0.006)

# ---------- 조작·안전 부속 ----------
PANEL = mat("조작반_연두", srgb("#86C983"), 0.45)
box("메인조작반", 1.88, 2.18, YF - 0.22, YF - 0.03, 1.00, 1.67, PANEL, bevel=0.012)
box("조작반_화면", 1.93, 2.13, YF - 0.225, YF - 0.22, 1.42, 1.60, mat("화면", srgb("#2C3E50"), 0.2))
LED = bpy.data.materials.new("빨간숫자"); LED.use_nodes = True
_n = LED.node_tree.nodes["Principled BSDF"]; _n.inputs["Base Color"].default_value = (0.6, 0.02, 0.02, 1)
_n.inputs["Emission Color"].default_value = (1, 0.05, 0.03, 1); _n.inputs["Emission Strength"].default_value = 3
box("세로표시판", 1.90, 2.16, YF - 0.20, YF - 0.03, 1.75, 2.75, PANEL, bevel=0.01)
box("세로표시판_검정", 1.95, 2.11, YF - 0.205, YF - 0.20, 1.95, 2.60, BLACK)
for k in range(6):
    box("빨간숫자", 1.98, 2.08, YF - 0.207, YF - 0.205, 2.48 - k * 0.09, 2.53 - k * 0.09, LED)
for r in range(3):
    for cidx in range(3):
        cyl("버튼", 0.016, 1.96 + cidx * 0.07, YF - 0.23, 1.32 - r * 0.08, 0.02, (RED if (r, cidx) == (2, 2) else BLACK if (r + cidx) % 2 else WHITE), axis="Y", verts=14)
box("아래조작함", 1.92, 2.14, YF - 0.15, YF - 0.03, 0.10, 0.48, PANEL, bevel=0.008)
REDB = mat("조작함_빨강", srgb("#E03A2E"), 0.45)
box("빨간조작함", -2.95, -2.45, -2.05, -1.80, 1.05, 1.35, REDB, bevel=0.01)
box("빨간조작함_화면", -2.90, -2.70, -2.055, -2.05, 1.12, 1.28, mat("화면2", srgb("#2C3E50"), 0.2))
for r in range(3):
    for cidx in range(3):
        cyl("버튼", 0.014, -2.64 + cidx * 0.06, -2.06, 1.28 - r * 0.07, 0.02, BLACK if (r + cidx) % 2 else WHITE, axis="Y", verts=12)
box("빨간조작함_기둥", -2.73, -2.67, -1.96, -1.90, 0.04, 1.05, REDB)
box("빨간조작함_발", -2.95, -2.45, -2.10, -1.75, 0.0, 0.04, REDB)
box("비상정지함", -2.12, -2.00, YF - 0.10, YF - 0.03, 1.25, 1.37, YELLOW)
cyl("비상정지", 0.035, -2.06, YF - 0.12, 1.31, 0.04, RED, axis="Y")
box("에어이젝터", -2.13, -1.99, YF - 0.10, YF - 0.03, 0.15, 0.29, DARK)
# 작업등: 앞·뒤 2개씩 (사양 8번) — 실제 빛
LAMP_GLOW = bpy.data.materials.new("작업등_빛"); LAMP_GLOW.use_nodes = True
_b = LAMP_GLOW.node_tree.nodes["Principled BSDF"]
_b.inputs["Emission Color"].default_value = (1, 0.93, 0.8, 1); _b.inputs["Emission Strength"].default_value = 25
for yy, sy in ((YF - 0.12, 1), (YB + 0.12, -1)):
    for sx in (-1, 1):
        lx = sx * (XI - 0.08)
        cyl("작업등_몸통", 0.05, lx, yy, 2.25, 0.18, RED, verts=20)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(lx, yy, 2.12)); bpy.context.object.data.materials.append(LAMP_GLOW)
        bpy.ops.object.light_add(type="SPOT", location=(lx, yy + 0.05 * sy, 2.05)); L = bpy.context.object
        L.data.energy = 150; L.data.spot_size = math.radians(70); L.data.color = (1, 0.93, 0.82)
        tgt = bpy.data.objects.new("작업등_목표", None); col.objects.link(tgt); tgt.location = (-sx * 0.3, 0, 1.0)
        tr = L.constraints.new("TRACK_TO"); tr.target = tgt; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
# 삼색등(운전 정면 위쪽)
for k, m in enumerate((RED, YELLOW, GREEN_D)):
    cyl("삼색등", 0.045, XO - 0.25, YF - 0.10, 4.40 - k * 0.11, 0.10, m, verts=20)
box("삼색등_받침", XO - 0.28, XO - 0.22, YF - 0.10, YF, 4.10, 4.14, STEEL_D)
# 메인 전기함(자립형, 본체에서 2m 이내 — 오른쪽 뒤)
box("전기함", 3.60, 4.60, 4.0, 4.55, 0.0, 1.40, mat("전기함_회색", srgb("#C8CCCF"), 0.45), bevel=0.01)
box("전기함_받침", 3.58, 4.62, 3.98, 4.57, 0.0, 0.10, DARK)
for xx in (3.55, 3.65):
    box("전기함_손잡이", xx + 0.49, xx + 0.51, 3.98, 3.99, 0.75, 0.90, STEEL_D)
box("전기함_문틈", 4.099, 4.101, 3.985, 3.99, 0.12, 1.36, DARK)

# ---------- 조명·카메라·렌더 ----------
world = bpy.data.worlds.new("공장"); sc.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.75, 0.78, 0.80, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
for i, (x, y) in enumerate(((-4, -5), (4, -5), (0, 4), (-5, 2), (5, 2))):
    bpy.ops.object.light_add(type="AREA", location=(x, y, 8.5)); L = bpy.context.object
    L.data.energy = 650; L.data.size = 4; L.name = f"천장등{i}"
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
    ("정면", (0.0, -13.5, 2.8), (0.0, 0.0, 2.75), 30),
    ("앞_비스듬히", (-8.0, -11.0, 4.2), (0.0, 0.6, 2.6), 26),
    ("옆_오른쪽", (13.5, 0.9, 2.8), (0.0, 0.9, 2.75), 30),
    ("뒤_비스듬히", (8.5, 11.5, 4.5), (0.0, 0.8, 2.6), 26),
    ("볼스터_확대", (1.8, -4.2, 2.6), (0.2, 0.0, 1.1), 28),
]
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(OUT, "프레스_HKD_800.blend")))
try:
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(os.path.join(OUT, "프레스_HKD_800.glb")), export_lights=False, export_cameras=False)
except Exception as e:
    print("glb 내보내기 실패:", e)
only = args[args.index("--샷") + 1].split(",") if "--샷" in args else None
for name, loc, tgt, lens in shots:
    if only and name not in only: continue
    sc.camera = look(name, loc, tgt, lens)
    sc.render.filepath = os.path.abspath(os.path.join(OUT, f"{name}.png"))
    bpy.ops.render.render(write_still=True)
    print("렌더 완료:", sc.render.filepath, flush=True)
