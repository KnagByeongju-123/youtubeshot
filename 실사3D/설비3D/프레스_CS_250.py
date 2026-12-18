# SIMPAC CS-250 (250톤 C형 프레스, 앞이 열린 몸통) 3D 모델
# 치수 출처: 33-24299 볼스타 & 슬라이드 하면도(DWG) — 볼스타 1600×950×150, T홈 5줄(150 간격), 슬라이드 1350×750, 섕크 구멍 Ø50
#            사양판(2002.6, P0205274): 스트로크 250, SPM 18-35, 다이하이트 500, 슬라이드 조정 120, 메인모터 30kW
#            전체 모양은 현장 사진 7장(앞·옆·뒤), 크기는 공장 배치 파일 자리(약 2.65 m)와 사진 비율로 맞춤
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

# ---------- 치수 (사양판: 스트로크 250, 다이하이트 500, 슬라이드 조정 120, 볼스타 1600×950×150, 슬라이드 1350×750) ----------
XW = 1.00                      # 옆판 바깥 반폭 (폭 2000)
XI = 0.85                      # 옆판 안쪽
YF, YB = -0.60, 1.75           # 베드 앞 · 몸통 뒤 (깊이 2350, 뒤 철망까지 약 2650)
HF = -0.25                     # 머리 앞면(옆판 앞 끝)
BED_Z = 0.85                   # 베드 윗면
BOL_Z1 = BED_Z + 0.150         # 볼스타 윗면 F.L+1000
SL_Z0 = BOL_Z1 + 0.500 + 0.250 # 슬라이드 아랫면 = 다이하이트 500 + 스트로크 250 (상사점)
SL_TOP = 3.25                  # 슬라이드 윗면
NOSE_Z0 = 3.40                 # 앞 머리(상표·계기판 있는 곳) 아랫면
TOP = 4.30                     # 몸통 윗면 (모터·실린더 포함 약 4.75)
NOTCH_Z0, NOTCH_Z1, NOTCH_Y = BED_Z, 1.90, 0.45   # 옆판 C자 홈 (앞에서 0.45 까지 파임)

# ---------- 바닥 ----------
box("바닥", -5, 5, -4, 5, -0.30, 0.0, FLOOR)
box("안전선", -5, 5, -2.05, -1.97, 0.0, 0.002, LINE_Y)

# ---------- 몸통: 옆판 2장(C자) + 베드 + 뒤 기둥 + 머리 ----------
for sx in (-1, 1):
    x0, x1 = sorted((sx * XI, sx * XW))
    sp = box("옆판", x0, x1, HF, YB, 0.0, TOP, BODY, bevel=0.01)
    cut(sp, box("C홈칼", x0 - 0.05, x1 + 0.05, HF - 0.1, NOTCH_Y, NOTCH_Z0, NOTCH_Z1, BODY))
    box("옆판_아래앞", x0, x1, YF, HF, 0.0, BED_Z, BODY, bevel=0.01)
    box("발", x0 - 0.03 * sx, x1 + 0.03 * sx, YF - 0.05, YF + 0.30, 0.0, 0.10, BODY_D)
    box("발", x0 - 0.03 * sx, x1 + 0.03 * sx, YB - 0.30, YB + 0.03, 0.0, 0.10, BODY_D)
box("베드", -XI, XI, YF, YB, 0.0, BED_Z, BODY, bevel=0.01)
box("베드_앞홈", -XI + 0.10, XI - 0.10, YF - 0.01, YF + 0.02, 0.15, BED_Z - 0.12, BODY_D)
box("뒤기둥", -XI, XI, NOTCH_Y, YB, BED_Z, TOP, BODY)
head = box("머리", -XI, XI, HF, YB, NOTCH_Z1 - 0.15, TOP, BODY)
cut(head, box("슬라이드자리칼", -0.70, 0.70, HF - 0.1, 0.40, NOTCH_Z1 - 0.3, SL_TOP + 0.02, BODY))
box("머리_윗판", -XW, XW, HF, YB - 0.45, TOP - 0.02, TOP, BODY_D)
# 뒤 위 모서리 비스듬히 잘림 (사진: 옆에서 보면 뒤 위가 사선)
for nm in ("옆판", "옆판.001", "뒤기둥", "머리"):
    o = bpy.data.objects.get(nm)
    if not o: continue
    o.modifiers.clear()
    ch = box("뒤모서리칼", -0.5, 0.5, -0.5, 0.5, -0.5, 0.5, BODY)
    ch.scale = (2.4, 1, 1); ch.location = (0, YB, TOP); ch.rotation_euler.x = math.radians(45); cut(o, ch)

# 앞 머리 (상표판 · 계기판, 아랫면 가운데 어두운 홈)
box("앞머리", -0.70, 0.70, -0.45, HF + 0.01, NOSE_Z0, TOP - 0.05, BODY, bevel=0.012)
box("앞머리_어두운홈", -0.38, 0.38, -0.30, -0.10, SL_TOP, NOSE_Z0 + 0.12, BLACK)
box("앞머리_턱", -0.70, -0.38, -0.47, -0.44, NOSE_Z0, NOSE_Z0 + 0.06, BODY_D)
box("앞머리_턱", 0.38, 0.70, -0.47, -0.44, NOSE_Z0, NOSE_Z0 + 0.06, BODY_D)
box("계기판_받침판", -0.62, -0.08, -0.47, -0.45, 3.52, 3.98, BODY_D, bevel=0.006)
for xx in (-0.58, -0.12):
    for zz in (3.56, 3.94):
        cyl("받침판볼트", 0.014, xx, -0.475, zz, 0.012, BLACK, axis="Y", verts=12)

# 깁(슬라이드 양옆 세로 판) + 큰 검은 볼트 8개씩 (사진)
for sx in (-1, 1):
    x0, x1 = sorted((sx * 0.70, sx * 0.86))
    box("깁", x0, x1, -0.42, HF + 0.01, NOTCH_Z1 - 0.20, NOSE_Z0, BODY, bevel=0.008)
    for k in range(8):
        z = NOTCH_Z1 - 0.10 + k * 0.19
        cyl("깁볼트", 0.032, sx * 0.80, -0.43, z, 0.03, BLACK, axis="Y", verts=6)
        cyl("깁볼트_와셔", 0.040, sx * 0.80, -0.421, z, 0.006, STEEL_D, axis="Y", verts=20)
    for k in range(5):                                         # 옆판 앞쪽 볼트 줄
        cyl("옆판볼트", 0.028, sx * 0.93, HF - 0.02, NOTCH_Z1 + 0.20 + k * 0.28, 0.03, BLACK, axis="Y", verts=6)

# ---------- 볼스타 1600×950×150 + T홈 5줄 (도면) ----------
bol = box("볼스타", -0.80, 0.80, -0.475, 0.475, BED_Z, BOL_Z1, mat("볼스타_검은쇠", srgb("#4A4D50"), 0.45, 0.7), bevel=0.003)
for yy in (-0.30, -0.15, 0.0, 0.15, 0.30):
    for a0, a1 in ((-0.81, -0.15), (0.15, 0.81)):
        cut(bol, tslot_cutter("T홈", "X", yy, a0, a1, top=(BOL_Z1, "down"), neck_w=0.022, neck_d=0.026, head_w=0.036, head_h=0.016))
for xx in (-0.75, 0.75):
    for yy in (-0.40, 0.40):
        cut(bol, cyl("M30탭", 0.015, xx, yy, BOL_Z1, 0.06, STEEL, verts=16))
# 금형(파란 다이셋, 다이하이트에 맞게 상사점에선 위·아래가 벌어짐)
box("하형", -0.62, 0.62, -0.38, 0.38, BOL_Z1, BOL_Z1 + 0.22, DIE_B, bevel=0.004)
box("하형_윗판", -0.58, 0.58, -0.34, 0.34, BOL_Z1 + 0.22, BOL_Z1 + 0.27, STEEL_D)
box("상형", -0.58, 0.58, -0.34, 0.34, SL_Z0 - 0.07 - 0.20, SL_Z0 - 0.07, DIE_B, bevel=0.004)
for sx in (-1, 1):
    for yy in (-0.25, 0.25):
        cyl("가이드포스트", 0.025, sx * 0.52, yy, BOL_Z1 + 0.42, 0.30, STEEL, verts=20)

# ---------- 슬라이드 1350×750 + 노란 아랫판 ----------
box("슬라이드", -0.675, 0.675, -0.40, 0.35, SL_Z0, SL_TOP, BODY, bevel=0.008)
box("슬라이드_노란판", -0.80, 0.80, -0.43, 0.37, SL_Z0 - 0.07, SL_Z0, YELLOW, bevel=0.003)
for k in range(5):
    xx = -0.60 + k * 0.30
    box("노란판_홈", xx - 0.015, xx + 0.015, -0.432, -0.40, SL_Z0 - 0.07, SL_Z0 - 0.02, BLACK)
box("슬라이드_명판", -0.20, 0.00, -0.405, -0.40, 2.62, 2.72, mat("명판_은색", srgb("#C8CACB"), 0.4, 0.5))
box("다이하이트표시", -0.17, -0.03, -0.408, -0.405, 2.645, 2.695, BLACK)
# 슬라이드 아래 양옆 노크아웃 받침(검은 덩어리, 사진)
for sx in (-1, 1):
    box("노크아웃", sx * 0.40 - 0.07, sx * 0.40 + 0.07, -0.47, -0.40, SL_Z0 + 0.02, SL_Z0 + 0.14, BLACK, bevel=0.004)

# ---------- 상표·글자·계기판 ----------
def word(txt, loc, rot, size, m, center=True):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    t = bpy.context.object; t.data.body = txt; t.data.align_y = "CENTER"
    if center: t.data.align_x = "CENTER"
    t.data.size = size; t.data.extrude = 0.005; t.data.materials.append(m); t.name = "글자_" + txt
    f = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    if os.path.exists(f): t.data.font = bpy.data.fonts.load(f, check_existing=True)
    return t
NAVY = mat("상표_남색", srgb("#23306B"), 0.4)
box("상표판", -0.66, -0.04, -0.457, -0.45, 4.00, 4.24, WHITE_T)
for xx in (-0.64, -0.10):
    box("상표판_세로띠", xx, xx + 0.04, -0.46, -0.457, 4.00, 4.24, NAVY)
box("상표_마크", -0.42, -0.26, -0.46, -0.457, 4.15, 4.23, mat("마크_파랑", srgb("#2E5FB8"), 0.4))
word("SIMPAC", (-0.35, -0.462, 4.07), (math.pi / 2, 0, 0), 0.09, NAVY)
SIDE_T = mat("옆글자_파랑", srgb("#2849A8"), 0.4)
word("SIMPAC", (XW + 0.004, 0.55, 3.95), (math.pi / 2, 0, math.pi / 2), 0.30, SIDE_T)
word("SIMPAC", (-XW - 0.004, 0.55, 3.95), (math.pi / 2, 0, -math.pi / 2), 0.30, SIDE_T)
cyl("번호스티커", 0.09, XW + 0.003, 0.70, 3.55, 0.004, mat("스티커_미색", srgb("#F2EBD0"), 0.5), axis="X", verts=32)
word("35", (XW + 0.007, 0.70, 3.55), (math.pi / 2, 0, math.pi / 2), 0.10, BLACK)
word("CS250", (-0.30, -0.408, SL_Z0 + 0.30), (math.pi / 2, 0, 0), 0.20, WHITE_T)
# 크랭크 각도 계기판 (사진: 앞 머리 왼쪽, 네모 받침판 위)
DX, DZ = -0.35, 3.75
cyl("계기판_테", 0.20, DX, -0.48, DZ, 0.03, STEEL_D, axis="Y", verts=48)
cyl("계기판", 0.18, DX, -0.497, DZ, 0.006, mat("계기판_검붉음", srgb("#2A1A1A"), 0.4), axis="Y", verts=48)
for k in range(12):
    a = math.radians(30 * k)
    bb = box("눈금", -0.006, 0.006, -0.002, 0.002, -0.025, 0.025, WHITE_T)
    bb.location = (DX + 0.145 * math.sin(a), -0.502, DZ + 0.145 * math.cos(a)); bb.rotation_euler.y = a
bb = box("바늘", -0.010, 0.010, -0.002, 0.002, 0.0, 0.13, WHITE_T); bb.location = (DX, -0.504, DZ); bb.rotation_euler.y = math.radians(-8)
cyl("계기판_가운데", 0.03, DX, -0.505, DZ, 0.01, STEEL, axis="Y", verts=16)

# ---------- 위: 앞쪽 초록 실린더 · 뒤쪽 모터 ----------
cyl("밸런스실린더", 0.16, -0.50, 0.05, TOP + 0.25, 0.50, BODY_D, verts=32)
box("실린더뚜껑", -0.68, -0.32, -0.13, 0.23, TOP + 0.48, TOP + 0.53, BODY_D)
box("모터", -0.55, 0.35, 1.05, 1.45, TOP, TOP + 0.42, BODY_D, bevel=0.02)
for k in range(6):
    box("모터_방열핀", -0.50 + 0.07 * k, -0.47 + 0.07 * k, 1.04, 1.46, TOP + 0.05, TOP + 0.40, DARK)
cyl("모터풀리", 0.14, 0.45, 1.25, TOP + 0.21, 0.08, DARK, axis="X", verts=32)

# ---------- 뒤: 노란 철망 안 플라이휠 + 주황 계기판 + 회색 문 ----------
FW_Z = 3.45
cyl("플라이휠", 0.58, 0.0, YB + 0.10, FW_Z, 0.18, mat("플라이휠_초록", srgb("#7FB894"), 0.45), axis="Y", verts=64)
cyl("플라이휠_테", 0.585, 0.0, YB + 0.10, FW_Z, 0.12, DARK, axis="Y", verts=64)
cyl("플라이휠_가운데", 0.09, 0.0, YB + 0.20, FW_Z, 0.06, STEEL_D, axis="Y", verts=24)
for k in range(4):
    a = math.radians(45 + 90 * k)
    cyl("플라이휠_구멍", 0.05, 0.25 * math.cos(a), YB + 0.195, FW_Z + 0.25 * math.sin(a), 0.01, DARK, axis="Y", verts=16)
for sx in (-1, 1):                                             # V벨트 (모터 → 플라이휠)
    bt = box("V벨트", -0.012, 0.012, -0.01, 0.01, -0.62, 0.62, BLACK)
    bt.location = (sx * 0.30 + 0.0, YB + 0.10, FW_Z + 0.55); bt.rotation_euler.y = math.radians(-8 * sx)
GD = mat("철망", srgb("#3A3A36"), 0.6, 0.3, alpha=0.35)
box("철망", -0.78, 0.78, YB + 0.29, YB + 0.30, 2.80, 4.25, GD)
for (a0, a1, b0, b1) in ((-0.82, 0.82, 4.20, 4.28), (-0.82, 0.82, 2.76, 2.84), (-0.82, -0.74, 2.76, 4.28), (0.74, 0.82, 2.76, 4.28)):
    box("철망_노란틀", a0, a1, YB + 0.27, YB + 0.32, b0, b1, YELLOW)
for sx in (-1, 1):
    box("철망_옆", sx * 0.78 - 0.01, sx * 0.78 + 0.01, YB, YB + 0.30, 2.80, 4.25, GD)
box("뒤판", -XI, XI, YB, YB + 0.006, 0.10, 2.80, BODY)
box("뒤_주황계기판", -0.30, 0.30, YB + 0.006, YB + 0.026, 2.35, 2.62, ORANGE)
for k in range(3):
    cyl("압력계", 0.035, -0.12 + 0.12 * k, YB + 0.025, 2.53, 0.01, WHITE_T, axis="Y", verts=24)
    cyl("밸브", 0.025, -0.12 + 0.12 * k, YB + 0.025, 2.42, 0.02, BLACK, axis="Y", verts=16)
box("뒤_회색문", -0.62, 0.62, YB + 0.006, YB + 0.02, 0.20, 2.20, mat("문_회색", srgb("#8D9196"), 0.5))
for xx in (-0.30, 0.30):
    box("문손잡이", xx - 0.05, xx + 0.05, YB + 0.015, YB + 0.03, 1.10, 1.12, STEEL)

# ---------- 사다리 (왼쪽 옆, 뒤쪽) ----------
LX = -XW - 0.12
for yy in (0.95, 1.30):
    cyl("사다리_기둥", 0.018, LX, yy, TOP / 2 + 0.2, TOP + 0.4, BODY, verts=12)
    for zz in (0.8, 2.2, 3.6):
        box("사다리_고정", LX, -XW, yy - 0.02, yy + 0.02, zz, zz + 0.04, BODY)
for k in range(14):
    cyl("사다리_발판", 0.014, LX, 1.125, 0.45 + 0.28 * k, 0.35, BODY, axis="Y", verts=12)

# ---------- 오른쪽 옆: 주황 전기함 · 매단 초록 상자 ----------
box("전기함", XW, XW + 0.28, 0.25, 1.15, 0.75, 1.95, ORANGE, bevel=0.01)
box("전기함_문틈", XW + 0.281, XW + 0.283, 0.699, 0.701, 0.80, 1.90, DARK)
for yy in (0.60, 0.80):
    box("전기함_손잡이", XW + 0.28, XW + 0.30, yy - 0.01, yy + 0.01, 1.30, 1.42, STEEL_D)
for k in range(4):
    box("전기함_환기구", XW + 0.281, XW + 0.284, 0.35, 0.55, 1.80 - 0.03 * k, 1.81 - 0.03 * k, DARK)
    box("전기함_환기구", XW + 0.281, XW + 0.284, 0.85, 1.05, 1.80 - 0.03 * k, 1.81 - 0.03 * k, DARK)
box("경고표지", XW + 0.282, XW + 0.285, 0.38, 0.52, 1.55, 1.68, YELLOW)
box("매단상자", XW + 0.02, XW + 0.14, 0.55, 0.70, 2.45, 2.95, BODY_D, bevel=0.006)
cyl("매단상자_막대", 0.012, XW + 0.08, 0.62, 3.15, 0.40, STEEL, verts=12)
cyl("매단상자_기어", 0.06, XW + 0.08, 0.62, 3.40, 0.10, BODY_D, axis="X", verts=20)

# ---------- 앞 오른쪽: 주황 조작반 + U자 관 + 위 주황 상자 ----------
box("조작반", 0.88, 1.18, -0.62, -0.30, 1.55, 2.30, ORANGE, bevel=0.01)
box("조작반_판", 0.91, 1.15, -0.625, -0.62, 1.62, 2.24, DARK)
box("조작반_계기", 0.93, 1.13, -0.63, -0.625, 2.10, 2.22, mat("계기_흰", srgb("#E6E6E0"), 0.4))
for r in range(4):
    for c in range(3):
        cyl("조작반_스위치", 0.014, 0.95 + 0.075 * c, -0.635, 1.98 - 0.09 * r, 0.02, RED if (r, c) == (3, 2) else (WHITE_T if (r + c) % 2 else BLACK), axis="Y", verts=12)
box("위_주황상자", 0.86, 1.10, -0.60, -0.30, 2.42, 2.65, ORANGE, bevel=0.008)
for zz, h in ((2.30, 0.12),):
    cyl("U관_받침", 0.03, 1.02, -0.45, zz + h / 2, h, ORANGE, verts=16)
cyl("U관_오른", 0.035, 1.10, -0.45, 2.95, 0.60, ORANGE, verts=16)
cyl("U관_왼", 0.035, 0.90, -0.45, 2.95, 0.60, ORANGE, verts=16)
cyl("U관_위", 0.035, 1.00, -0.45, 3.25, 0.24, ORANGE, axis="X", verts=16)

# ---------- 앞 부속: 광전 안전기 · 두손 조작대 · 피더 ----------
for sx, m in ((-1, YELLOW), (1, ORANGE)):
    box("광전안전기", sx * 0.86 - 0.03, sx * 0.86 + 0.03, YF - 0.10, YF - 0.04, BOL_Z1, BOL_Z1 + 0.75, m, bevel=0.004)
    box("광전안전기_받침", sx * 0.86 - 0.05, sx * 0.86 + 0.05, YF - 0.12, YF - 0.02, BOL_Z1 - 0.03, BOL_Z1, STEEL_D)
box("두손조작대", -0.55, -0.05, -1.45, -1.25, 1.00, 1.12, ORANGE, bevel=0.01)
for xx in (-0.47, -0.13):
    cyl("두손버튼_갓", 0.06, xx, -1.35, 1.13, 0.03, YELLOW, verts=24)
    cyl("두손버튼", 0.035, xx, -1.35, 1.155, 0.02, BLACK, verts=24)
cyl("비상정지", 0.025, -0.30, -1.35, 1.14, 0.03, RED, verts=16)
cyl("두손조작대_기둥", 0.025, -0.30, -1.35, 0.50, 1.00, ORANGE, verts=12)
for k in range(3):
    lg = box("두손조작대_발", -0.01, 0.30, -0.03, 0.03, 0.0, 0.03, ORANGE)
    lg.location = (-0.30, -1.35, 0.0); lg.rotation_euler.z = math.radians(90 + 120 * k)
box("피더", -1.65, -1.10, YF + 0.05, YF + 0.45, 1.05, 1.32, FEED_B, bevel=0.008)
box("피더_계기", -1.60, -1.25, YF + 0.04, YF + 0.05, 1.34, 1.42, DARK)
box("피더_받침", -1.50, -1.25, YF + 0.10, YF + 0.40, 0.0, 1.05, mat("받침_파랑", srgb("#2A5FA8"), 0.45))
cyl("피더_롤", 0.04, -1.13, YF + 0.25, BOL_Z1 + 0.06, 0.36, STEEL, axis="Y", verts=24)

# ---------- 조명·카메라·렌더 ----------
world = bpy.data.worlds.new("공장"); sc.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.75, 0.78, 0.80, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
for i, (x, y) in enumerate(((-3, -4), (3, -4), (0, 4), (-4, 1))):
    bpy.ops.object.light_add(type="AREA", location=(x, y, 7.0)); L = bpy.context.object
    L.data.energy = 450; L.data.size = 3; L.name = f"천장등{i}"
bpy.ops.object.light_add(type="AREA", location=(0, 5.5, 1.8), rotation=(math.radians(-90), 0, 0)); bpy.context.object.data.energy = 250; bpy.context.object.data.size = 3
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
    ("앞_비스듬히", (3.6, -6.0, 1.7), (0.0, 0.2, 2.3), 26),       # 사진 방향(왼쪽 앞, 아래에서 올려봄)
    ("옆_왼쪽", (-8.5, 0.4, 2.3), (0.0, 0.4, 2.25), 30),
    ("뒤_비스듬히", (5.0, 7.5, 3.0), (0.0, 0.8, 2.3), 26),
    ("옆_오른쪽", (6.5, -2.5, 2.4), (0.0, 0.5, 2.2), 28),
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
