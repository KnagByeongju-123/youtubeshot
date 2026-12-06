"""삼중주 악기 (사용자 2026-12-06 '바이올린 첼로 피아노 삼중주로 샷을 만들어줘'): 무료 첼로·피아노 3D 가 없어(Poly Haven 없음) 직접 만듦
   · 첼로: 바이올린 모형(OpenGameArt 'Violin' MikeeUSA, GPL 2.0 — 개인 소장용)을 첼로 비율로 키움(길이 ×2.1, 폭 ×2.15, 두께 ×2.6 = 옆판이 깊게)
           + 바이올린재질(가문비 앞판·단풍 뒤판·니스·흑단 지판·f홀) + 바닥을 짚는 엔드핀(쇠 막대). 전체 약 1.24m
   · 그랜드 피아노(약 1.85m): 왼쪽은 곧고 오른쪽은 S 자로 굽은 몸통(검은 옻칠), 열린 뚜껑과 받침대, 금빛 철틀·줄·향판, 88건반, 보면대, 다리 셋, 페달 셋
   좌표: 첼로 = 빈 물체 '첼로'(부모 좌표 z = 긴 축(위 = 스크롤), -y = 앞판), 피아노 = 빈 물체 '피아노'(원점 = 건반 앞 가운데 바닥, +y = 몸통 쪽, 건반은 x 축)
   사용: .bpy_venv/bin/python -I 실사3D/삼중주/악기만들기.py -- <결과.blend> [--미리보기 <png 앞부분>]"""
import bpy, sys, os, math
from mathutils import Vector as V, Matrix
ROOT = "/home/user/youtubeshot"; os.chdir(ROOT)
a = sys.argv[sys.argv.index("--") + 1:]; OUT = a[0]; opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mat(nm, col, rough, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(nm); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if coat and "Coat Weight" in b.inputs: b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.03
    return m
# ════════ 첼로
with bpy.data.libraries.load(os.path.abspath("models/받은자료/바이올린/violin_mikeeusa.blend")) as (f, t): t.objects = list(f.objects)
vio = bpy.data.objects.new("바이올린", None); sc.collection.objects.link(vio)
parts = [o for o in t.objects if o and o.type == "MESH"]
WOOD = mat("바이올린나무", (0.33, 0.10, 0.035), 0.22); EBONY = mat("흑단", (0.015, 0.012, 0.01), 0.35); STR = mat("줄", (0.75, 0.75, 0.78), 0.3, 1.0)
for o in parts:
    sc.collection.objects.link(o); o.parent = vio
    mn = o.data.materials[0].name if o.data.materials else ""
    o.data.materials.clear(); o.data.materials.append(STR if "string" in mn else EBONY if "misc" in mn else WOOD)
    for p in o.data.polygons: p.use_smooth = "string" not in mn
    if "string" not in mn: sd = o.modifiers.new("부드럽게", "SUBSURF"); sd.levels = sd.render_levels = 2
bpy.context.view_layer.update()                                             # (부모 붙인 뒤 위치를 새로 계산해야 브리지를 찾아 f홀을 만듦 — 안 하면 f홀이 빠졌음)
VM = {"__file__": "실사3D/바이올린재질.py"}; exec(open(VM["__file__"], encoding="utf-8").read(), VM); VM["apply"](sc)
vio.name = "첼로"; S = 0.59 / 67.6
_wm = bpy.data.materials.get("바이올린_나무_실사")                               # 첼로 니스는 짙은 적갈색·덜 번들 (처음엔 주황 플라스틱처럼 보였음)
if _wm:
    _nt = _wm.node_tree; _bs = _nt.nodes["Principled BSDF"]; _lk = _bs.inputs["Base Color"].links
    if _lk:
        _src = _lk[0].from_socket; _mx = _nt.nodes.new("ShaderNodeMix"); _mx.data_type = "RGBA"; _mx.blend_type = "MULTIPLY"; _mx.inputs["Factor"].default_value = 1.0
        _mx.inputs[7].default_value = (0.58, 0.34, 0.24, 1); _nt.links.new(_src, _mx.inputs[6]); _nt.links.new(_mx.outputs[2], _bs.inputs["Base Color"])
    if not _bs.inputs["Roughness"].links: _bs.inputs["Roughness"].default_value = max(0.32, _bs.inputs["Roughness"].default_value)
    if "Coat Weight" in _bs.inputs and not _bs.inputs["Coat Weight"].links: _bs.inputs["Coat Weight"].default_value = 0.35
for m in {sl.material for o in vio.children_recursive if o.type == "MESH" for sl in o.material_slots if sl.material}:   # 나뭇결이 몸통과 함께 커지지 않게(첼로 결 = 바이올린 결 굵기)
    for nd in (m.node_tree.nodes if m.use_nodes else []):
        if nd.type == "MAPPING": nd.inputs["Scale"].default_value = tuple(v * 2.2 for v in nd.inputs["Scale"].default_value)
vio.scale = (S * 2.15, S * 2.6, S * 2.1)                                   # 폭·두께·길이 (1 단위 = 바이올린 8.7mm)
ZB = -34.1                                                                  # 몸통 아래 끝(로컬)
# 엔드핀: 몸통 아래 끝에서 아래로 0.28m (물체 좌표로 만들어 첼로에 붙임)
bpy.context.view_layer.update()
bot = vio.matrix_world @ V((0, 0, ZB - 0.3)); down = (vio.matrix_world.to_3x3() @ V((0, 0, -1))).normalized()
STEEL = mat("엔드핀쇠", (0.8, 0.8, 0.82), 0.25, 1.0)
bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.0045, depth=0.30, location=bot + down * 0.15)
ep = bpy.context.object; ep.name = "엔드핀"; ep.data.materials.append(STEEL); ep.rotation_euler = down.to_track_quat("Z", "Y").to_euler()
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.014, depth=0.03, location=bot + down * 0.01)
ec = bpy.context.object; ec.name = "엔드핀받침"; ec.data.materials.append(EBONY); ec.rotation_euler = ep.rotation_euler
for o in (ep, ec): mw = o.matrix_world.copy(); o.parent = vio; o.matrix_world = mw
bpy.context.view_layer.update()
zs = [(o.matrix_world @ v.co).z for o in vio.children_recursive if o.type == "MESH" for v in o.data.vertices]
print("첼로 높이 %.2fm" % (max(zs) - min(zs)))
vio.location.z -= min(zs)                                                   # 엔드핀 끝이 바닥(z=0)
# ════════ 그랜드 피아노
LAQ = mat("피아노옻칠", (0.008, 0.008, 0.009), 0.12, coat=1.0); IVORY = mat("흰건반", (0.86, 0.83, 0.76), 0.28)
KEYB = mat("검은건반", (0.012, 0.011, 0.011), 0.3); GOLD = mat("철틀금빛", (0.78, 0.58, 0.26), 0.35, 0.85)
SPRUCE = mat("향판", (0.72, 0.52, 0.30), 0.45); BRASS = mat("놋쇠", (0.85, 0.66, 0.32), 0.2, 1.0); FELT = mat("빨간펠트", (0.45, 0.03, 0.04), 0.9)
WIRE = mat("피아노줄", (0.75, 0.74, 0.72), 0.25, 1.0)
piano = bpy.data.objects.new("피아노", None); sc.collection.objects.link(piano)
L, Wd = 1.85, 1.50; X0, X1 = -Wd / 2, Wd / 2
def outline(n=90):                                                          # 몸통 윤곽(위에서 본, 시계 반대): 왼쪽 곧은 변 → 꼬리 → 오른쪽 S 자 변 → 앞
    pts = [(X0, 0.0), (X0, L * 0.80)]
    for i in range(1, 21):                                                  # 꼬리: 둥글게
        u = i / 20; ang = math.pi * (1 - u) ; cx, cy, r = X0 + 0.28, L * 0.80, 0.28
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang) * 0.75))
    for i in range(1, n):                                                   # 오른쪽 굽은 변: 꼬리 끝(X0+0.56, L*0.8) → (X1, 0.45)
        u = i / n; x = (X0 + 0.56) + (X1 - (X0 + 0.56)) * (0.5 - 0.5 * math.cos(math.pi * u)); y = L * 0.80 + (0.45 - L * 0.80) * u
        pts.append((x, y))
    pts += [(X1, 0.45), (X1, 0.0)]
    return pts
P = outline()
def prism(nm, pts, z0, z1, m, wall=None):
    import bmesh
    bm = bmesh.new(); vb = [bm.verts.new((x, y, z0)) for x, y in pts]; vt = [bm.verts.new((x, y, z1)) for x, y in pts]
    n = len(pts)
    for i in range(n): bm.faces.new((vb[i], vb[(i + 1) % n], vt[(i + 1) % n], vt[i]))
    if wall is None: bm.faces.new(vt); bm.faces.new(list(reversed(vb)))
    me = bpy.data.meshes.new(nm); bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o); o.parent = piano; me.materials.append(m)
    if wall: s_ = o.modifiers.new("두께", "SOLIDIFY"); s_.thickness = wall; s_.offset = 1.0
    bv = o.modifiers.new("모서리", "BEVEL"); bv.width = 0.006; bv.segments = 2; bv.limit_method = "ANGLE"
    return o
prism("몸통벽", P, 0.60, 0.98, LAQ, wall=0.035)
prism("밑판", P, 0.58, 0.62, LAQ)
def inset(pts, dd):                                                         # 윤곽을 안쪽으로 dd 만큼 (모서리마다 두 변의 안쪽 방향 평균) — 크기 배율로 줄이면 S 자 오목한 곳에서 철틀이 몸통 밖으로 나왔음
    n = len(pts); out = []
    for i in range(n):
        (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[(i + 1) % n]
        def nrm(ax, ay, bx, by):
            dx, dy = bx - ax, by - ay; l = math.hypot(dx, dy) or 1; return -dy / l, dx / l
        a_, b_ = nrm(x0, y0, x1, y1), nrm(x1, y1, x2, y2); mx, my = a_[0] + b_[0], a_[1] + b_[1]; l = math.hypot(mx, my) or 1
        k = dd / max(0.35, (mx * a_[0] + my * a_[1]) / l)
        out.append((x1 + mx / l * k, y1 + my / l * k))
    return out
_s = sum((P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1]) for i in range(len(P)))
SG = 1 if _s > 0 else -1                                                    # 시계 반대면 왼쪽 법선이 안쪽
sh = inset(P, SG * 0.036)
prism("향판", sh, 0.62, 0.74, SPRUCE)
prism("철틀", inset(P, SG * 0.08), 0.80, 0.83, GOLD)
# 줄: 건반 쪽에서 꼬리 쪽으로 비스듬히(베이스는 길게)
for k in range(46):
    u = k / 45; x0 = X0 + 0.10 + u * (Wd - 0.25); y0 = 0.18; y1 = 0.18 + (1.55 - 1.15 * u) * 0.92
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.0012 if u > 0.3 else 0.0022, depth=y1 - y0, location=(x0 + 0.06 * (1 - u), (y0 + y1) / 2, 0.845))
    s_ = bpy.context.object; s_.rotation_euler = (math.radians(90), 0, math.radians(-2 * (1 - u))); s_.data.materials.append(WIRE); s_.parent = piano; s_.name = "줄%02d" % k
# 뚜껑: 같은 윤곽, 왼쪽 곧은 변에 경첩 → 오른쪽(관객 쪽)이 열림, 받침대
lid = prism("뚜껑", P, 0.0, 0.022, LAQ)
for v in lid.data.vertices: v.co.x -= X0                                    # 경첩 축이 원점
lid.location = (X0, 0, 0.98); lid.rotation_euler = (0, math.radians(-float(opt("--뚜껑각", "38"))), 0)
bpy.context.view_layer.update()
tip = lid.matrix_world @ V((Wd * 0.92, 0.75, 0)); base = V((X1 - 0.08, 0.75, 0.98))
bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.009, depth=(tip - base).length, location=(tip + base) / 2)
st = bpy.context.object; st.name = "뚜껑받침"; st.rotation_euler = (tip - base).to_track_quat("Z", "Y").to_euler(); st.data.materials.append(LAQ); st.parent = piano
# 건반 받침·볼(양옆)·건반 덮개 뒤판
def box(nm, c, s, m, bev=0.004):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.name = nm; o.scale = s; o.data.materials.append(m); o.parent = piano
    b_ = o.modifiers.new("모서리", "BEVEL"); b_.width = bev; b_.segments = 2; return o
box("건반받침", (0, -0.09, 0.66), (1.50, 0.20, 0.06), LAQ)
for sx in (-1, 1): box("볼", (sx * 0.725, -0.09, 0.735), (0.05, 0.20, 0.13), LAQ, 0.01)
box("건반뒤판", (0, 0.025, 0.775), (1.40, 0.05, 0.09), LAQ)
box("빨간펠트띠", (0, -0.002, 0.738), (1.40, 0.006, 0.008), FELT, 0.001)
# 88건반: 흰 52, 검은 36 (A0 ~ C8)
KW = 1.22 / 52; xs0 = -0.61
wi = 0
for k in range(88):
    note = (k + 9) % 12                                                     # 0 = C (A0 부터)
    if note in (1, 3, 6, 8, 10): continue
    box("흰건반", (xs0 + (wi + 0.5) * KW, -0.085, 0.705), (KW * 0.93, 0.15, 0.022), IVORY, 0.0015); wi += 1
wi = 0
for k in range(88):
    note = (k + 9) % 12
    if note in (1, 3, 6, 8, 10):
        box("검은건반", (xs0 + wi * KW, -0.06, 0.725), (KW * 0.55, 0.095, 0.02), KEYB, 0.002)
    else: wi += 1
# 보면대(악보 받침): 건반 뒤에서 살짝 뒤로 기움
md = box("보면대", (0, 0.20, 1.06), (0.62, 0.012, 0.22), LAQ); md.rotation_euler = (math.radians(-14), 0, 0)
# 다리 셋(끝에 놋쇠 바퀴), 페달 받침(리라) + 페달 셋
for (x, y) in ((X0 + 0.12, 0.05), (X1 - 0.12, 0.05), (X0 + 0.35, L * 0.85)):
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.045, radius2=0.06, depth=0.56, location=(x, y, 0.32))
    lg = bpy.context.object; lg.name = "다리"; lg.data.materials.append(LAQ); lg.parent = piano
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.035, depth=0.03, location=(x, y, 0.03)); w_ = bpy.context.object; w_.data.materials.append(BRASS); w_.parent = piano
for sx in (-1, 1): box("리라", (sx * 0.06, 0.20, 0.31), (0.025, 0.03, 0.58), LAQ)
box("페달판", (0, 0.20, 0.06), (0.24, 0.10, 0.03), LAQ)
for k in (-1, 0, 1): box("페달", (k * 0.06, 0.12, 0.07), (0.035, 0.10, 0.012), BRASS, 0.003)
for o in piano.children:
    for p_ in o.data.polygons if o.type == "MESH" else []: p_.use_smooth = o.name.startswith(("다리", "뚜껑받침", "줄")) is False and False
# 피아노 의자(벤치)
box("피아노의자", (0, -0.55, 0.47), (0.56, 0.34, 0.06), LAQ, 0.01)
for (x, y) in ((-0.24, -0.68), (0.24, -0.68), (-0.24, -0.42), (0.24, -0.42)):
    box("의자다리", (x, y, 0.22), (0.04, 0.04, 0.44), LAQ, 0.006)
box("의자방석", (0, -0.55, 0.51), (0.54, 0.32, 0.03), mat("의자가죽", (0.05, 0.04, 0.035), 0.5), 0.012)
# ════════ 전자오르간 (사용자 2026-12-06 '피아노대신 전자오르간으로'): 빨간 무대용 오르간(61건반)이 X 자 받침대 위에, 판 위엔 드로바(오르간 음색 막대)·손잡이·작은 화면·스피커 망
#   원점 = 건반 앞 가운데 바닥, +y = 몸통 쪽(피아노와 같은 좌표 → 앉은 연주 자세를 그대로 씀). 흰건반 윗면 높이 KZO
KZO = 0.75
organ = bpy.data.objects.new("전자오르간", None); sc.collection.objects.link(organ)
_piano = piano; piano = organ                                               # box() 가 부모를 piano 로 잡으므로 잠깐 바꿈
RED = mat("오르간빨강", (0.50, 0.025, 0.02), 0.25, coat=0.6); DARK = mat("오르간검정", (0.02, 0.02, 0.022), 0.5)
METAL = mat("받침쇠", (0.06, 0.06, 0.065), 0.35, 0.9); GRILL = mat("스피커망", (0.015, 0.015, 0.016), 0.85)
NW = 36; KWO = 0.0235; OW = NW * KWO; ox0 = -OW / 2
box("오르간바닥", (0, 0.03, KZO - 0.055), (OW + 0.13, 0.42, 0.03), RED, 0.004)
box("오르간뒤판", (0, 0.155, KZO + 0.005), (OW + 0.13, 0.17, 0.09), RED, 0.006)
for sx in (-1, 1): box("오르간볼", (sx * (OW / 2 + 0.035), -0.01, KZO - 0.01), (0.06, 0.32, 0.06), RED, 0.008)
box("오르간띠", (0, 0.068, KZO + 0.012), (OW, 0.008, 0.012), DARK, 0.001)
wi = 0
for k in range(61):                                                         # C2 ~ C7
    if k % 12 in (1, 3, 6, 8, 10): continue
    box("오르간흰건반", (ox0 + (wi + 0.5) * KWO, -0.085 + 0.07, KZO - 0.011), (KWO * 0.93, 0.15, 0.022), IVORY, 0.0015); wi += 1
wi = 0
for k in range(61):
    if k % 12 in (1, 3, 6, 8, 10): box("오르간검은건반", (ox0 + wi * KWO, -0.06 + 0.07, KZO + 0.009), (KWO * 0.55, 0.095, 0.02), KEYB, 0.002)
    else: wi += 1
for o in [o for o in organ.children if o.name.startswith("오르간") and "건반" in o.name]: o.location.y -= 0.07   # 건반 앞 끝 = y -0.16 (피아노와 같게)
DB = [mat("드로바갈색", (0.25, 0.10, 0.04), 0.4), mat("드로바흰", (0.85, 0.83, 0.78), 0.4), mat("드로바검정", (0.02, 0.02, 0.02), 0.4)]
for g, gx in enumerate((-0.30, 0.08)):                                       # 드로바 두 묶음(9개씩), 빼낸 길이가 제각각
    for j in range(9):
        h_ = 0.015 + 0.03 * ((j * 7 + g * 3) % 5) / 4
        cm = DB[0] if j in (0, 1) else DB[2] if j in (4, 6, 7) else DB[1]
        box("드로바", (gx + j * 0.022, 0.13, KZO + 0.05 + h_ / 2), (0.012, 0.012, h_), cm, 0.002)
box("화면", (-0.06, 0.13, KZO + 0.052), (0.09, 0.05, 0.004), mat("화면빛", (0.05, 0.25, 0.35), 0.2), 0.001)
for j in range(6):
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.009, depth=0.016, location=(0.33 + (j % 3) * 0.035, 0.11 + (j // 3) * 0.04, KZO + 0.058))
    kn = bpy.context.object; kn.name = "손잡이"; kn.data.materials.append(DARK); kn.parent = organ
for sx in (-1, 1): box("스피커망", (sx * (OW / 2 - 0.02), 0.20, KZO + 0.051), (0.10, 0.06, 0.003), GRILL, 0.001)
# X 자 받침대(앞에서 보면 X): 다리 두 쌍 + 위 받침 팔 + 바닥 고무
def tube(nm, p0, p1, r=0.014):
    p0, p1 = V(p0), V(p1); bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=r, depth=(p1 - p0).length, location=(p0 + p1) / 2)
    o = bpy.context.object; o.name = nm; o.rotation_euler = (p1 - p0).to_track_quat("Z", "Y").to_euler(); o.data.materials.append(METAL); o.parent = organ; return o
TOP = KZO - 0.07
for y_ in (0.00, 0.10):
    tube("받침다리", (-0.36, y_, 0.02), (0.30, y_, TOP)); tube("받침다리", (0.36, y_, 0.02), (-0.30, y_, TOP))
for sx in (-1, 1):
    tube("받침팔", (sx * 0.30, -0.12, TOP), (sx * 0.30, 0.24, TOP), 0.012)
    for y_ in (0.00, 0.10): box("고무발", (sx * 0.36, y_, 0.012), (0.05, 0.03, 0.024), DARK, 0.004)
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.02, depth=0.13, location=(0, 0.05, TOP / 2 + 0.01)); _hb = bpy.context.object
_hb.rotation_euler = (math.radians(90), 0, 0); _hb.name = "가운데축"; _hb.data.materials.append(METAL); _hb.parent = organ
# 오르간 벤치(피아노 벤치와 같은 모양)
box("피아노의자", (0, -0.55, 0.47), (0.56, 0.34, 0.06), DARK, 0.01)
for (x, y) in ((-0.24, -0.68), (0.24, -0.68), (-0.24, -0.42), (0.24, -0.42)):
    box("의자다리", (x, y, 0.22), (0.04, 0.04, 0.44), METAL, 0.006)
box("의자방석", (0, -0.55, 0.51), (0.54, 0.32, 0.03), mat("의자가죽2", (0.05, 0.04, 0.035), 0.5), 0.012)
piano = _piano
organ.location = (0, -3.0, 0)
# 첼로 의자(나무 의자, 높이 0.46)
CH = mat("의자나무", (0.12, 0.05, 0.025), 0.35, coat=0.5)
chair = bpy.data.objects.new("첼로의자", None); sc.collection.objects.link(chair)
def cbox(nm, c, s):
    o = box(nm, c, s, CH, 0.008); o.parent = chair; return o
cbox("자리", (0, 0, 0.44), (0.42, 0.40, 0.04))
for (x, y) in ((-0.18, -0.17), (0.18, -0.17), (-0.18, 0.17), (0.18, 0.17)): cbox("다리", (x, y, 0.21), (0.035, 0.035, 0.42))
cbox("등받이", (0, 0.19, 0.72), (0.40, 0.03, 0.50))
chair.location = (3.0, 0, 0)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT))
print("저장", OUT)
pv = opt("--미리보기")
if pv:
    for o in list(sc.objects):
        if o.type == "EMPTY" and o.name == "첼로": o.location.x = 1.6; o.location.y = -0.6
        if o.type == "EMPTY" and o.name == "전자오르간": o.location = (-0.3, -2.2, 0)
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.33, 0.31, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    bpy.ops.mesh.primitive_plane_add(size=20); fl = bpy.context.object; fl.data.materials.append(mat("바닥", (0.25, 0.15, 0.08), 0.4))
    for loc, en in (((2.5, -3.0, 4.0), 1500), ((-3.0, -1.0, 3.0), 600)):
        Ld = bpy.data.lights.new("빛", "AREA"); Ld.energy = en; Ld.size = 2.5; Lo = bpy.data.objects.new("빛", Ld); sc.collection.objects.link(Lo); Lo.location = loc
        Lo.rotation_euler = (V((0.6, 0.6, 0.6)) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 35
    sc.render.engine = "CYCLES"; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    for tag, loc, tgt in (("앞", (1.2, -3.4, 1.6), (0.6, 0.4, 0.75)), ("첼로", (2.4, -1.9, 0.9), (1.6, -0.6, 0.62)), ("위", (2.2, -1.0, 2.6), (0.2, 0.8, 0.85))):
        cam.location = loc; cam.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.abspath(pv + "_" + tag + ".png"); bpy.ops.render.render(write_still=True)
