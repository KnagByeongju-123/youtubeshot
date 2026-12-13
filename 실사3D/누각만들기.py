# -*- coding: utf-8 -*-
"""2층 누각 문(월정교 문루 같은 모습) — 블렌더 (사용자 2026-12-13 월정교 사진 '블렌더로 누각 직접 지어줘' + '영화당을 편집하여도 가능할 것 같아')
  지붕 = 창덕궁 영화당 실측모델(국가유산청, 공공누리 제1유형)의 지붕을 잘라 1.25배로 키워 2층 위에 얹음 (진짜 기와·단청 사진 질감)
         → 설명란 출처: "지붕: 창덕궁 영화당 실측모델 (국가유산청, 공공누리 제1유형)"
  나머지(돌 기단·가운데 비탈길·양옆 계단·돌난간·빨간 기둥·초록 단청 들보·공포·2층 마루와 난간·2층 창살 벽·아래층 옆칸 흰 벽과 살창·현판)는 코드로 지음
  겉면 그림: Poly Haven (CC0) cobblestone_floor_08(마당 돌길)·granite_tile(기단 윗면·계단)·white_sandstone_blocks_02(기단 벽), 하늘 kloofendal_48d_partly_cloudy_puresky
  좌표: 땅 0, 누각 가운데 = 원점, 정면 = -Y (앞 계단 쪽), 기단 윗면 1.6m, 2층 마루 7.35m
  사용: .bpy_venv/bin/python -I 실사3D/누각만들기.py -- <결과 앞이름> [--보기 앞,비스듬,드론,옆] [--크기 960x540] [--샘플 24]
        [--배경 실사3D/누각/배경_바위산.jpg] [--하늘 맑음|흐림] [--저장 <누각.blend>] [--현판 DREAMART] [--현판글꼴 <ttf>] [--지붕배율 1.25] [--노출 0] [--새것 1] [--눈 0 (눈 없음)] [--하늘돌림 250]
"""
import bpy, bmesh, math, os, sys, json, urllib.request
from mathutils import Vector as V, Matrix

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = a[0] if a and not a[0].startswith("--") else os.path.join(ROOT, "output", "누각", "누각")
def opt(k, d): return a[a.index(k) + 1] if k in a else d
W_, H_ = (int(v) for v in opt("--크기", "960x540").split("x")); SAMPLES = int(opt("--샘플", "24"))
VIEWS = [v for v in opt("--보기", "앞,비스듬,드론,옆").split(",") if v]
BG = opt("--배경", None); SKY = opt("--하늘", "흐림" if BG else "맑음")
SAVE = opt("--저장", None); S = float(opt("--지붕배율", "1.25")); BOARD = opt("--현판", "DREAMART")   # 붓글씨로 희미하게(사용자 2026-12-13 '현판에는 DREAMART 라고 희미하게 적어줘 붓글씨 느낌'), 빈 판은 --현판 ""

# ── 영화당 실측 모델을 열고 지붕만 남김 ──
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "영화당", "영화당_무대_가벼움.blend"))
sc = bpy.context.scene
for n in ("Plane", "해"):
    if n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n])
R = [o for o in bpy.data.objects if o.name.startswith("영화당")][0]; R.name = "지붕_영화당실측"
ZC = 4.6; CX, CY = 0.43, 1.07            # 자르는 높이(기둥 윗부분), 지붕 가운데(원래 좌표)
mw = R.matrix_world.copy(); bm = bmesh.new(); bm.from_mesh(R.data); kill = []
for f in bm.faces:
    ps = [mw @ v.co for v in f.verts]; c = sum(ps, V()) / len(ps)
    if any(p.z < ZC or p.x > 7.95 or p.x < -7.1 or p.y < -4.4 or p.y > 6.5 for p in ps) or (c.x > 6.0 and c.z < 5.35):
        kill.append(f)                    # 기둥·벽·기단·마당, 오른쪽 옆 건물 조각
bmesh.ops.delete(bm, geom=kill, context="FACES"); bm.to_mesh(R.data); bm.free()

# ── 크기(미터) ──
PZ = 1.6                                   # 기단 윗면
F1 = PZ + 0.15                             # 누각 바닥(한 단 높음)
L1 = 6.3                                   # 아래층 기둥 윗끝
F2 = 7.35                                  # 2층 마루
ZB = 10.05                                 # 영화당 지붕을 얹는 높이(잘린 면)
HX, HY = 5.35 * S, 3.25 * S                # 바깥 기둥 줄 (영화당 기둥 자리 × 배율)
wts = [1, 1.1, 1.25, 1.1, 1]; u = 2 * HX / sum(wts)
XS = [-HX]; [XS.append(XS[-1] + w * u) for w in wts]
YS = [-HY, 0.0, HY]
DX, DY = HX + 0.95, HY + 0.95              # 2층 마루(난간) 바깥
R.matrix_world = Matrix.Translation((0, 0, ZB)) @ Matrix.Scale(S, 4) @ Matrix.Translation((-CX, -CY, -ZC)) @ mw

# ── 겉면 그림 받기 (Poly Haven CC0) ──
TX = os.path.join(ROOT, "models", "polyhaven", "_tex")
_o = urllib.request.build_opener(); _o.addheaders = [("User-Agent", "asset-fetcher/1.0")]; urllib.request.install_opener(_o)
def get_tex(name):
    d = os.path.join(TX, name); os.makedirs(d, exist_ok=True); out = {}; f = None
    for k in ("Diffuse", "nor_gl", "Rough"):
        p = os.path.join(d, f"{k}.jpg")
        if not os.path.exists(p):
            f = f or json.load(urllib.request.urlopen(f"https://api.polyhaven.com/files/{name}"))
            urllib.request.urlretrieve(f[k]["1k"]["jpg"]["url"], p)
        out[k] = p
    return out

# ── 재질 ──
def nodes(m): return m.node_tree.nodes, m.node_tree.links
def base(name, col, rough=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = nodes(m); b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; return m
def obj_coord(m):
    N, L = nodes(m); tc = N.new("ShaderNodeTexCoord"); return tc.outputs["Object"]
def grime(m, amt=0.25, scale=2.5):        # 칠이 고르지 않게 얼룩
    N, L = nodes(m); b = N["Principled BSDF"]; src = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].links else None
    col = tuple(b.inputs["Base Color"].default_value)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 8
    L.new(obj_coord(m), nz.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = 0.35; cr.color_ramp.elements[0].color = (1 - amt,) * 3 + (1,)
    cr.color_ramp.elements[1].position = 0.7; L.new(nz.outputs["Fac"], cr.inputs["Fac"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
    if src: L.new(src, mx.inputs["A"])
    else: mx.inputs["A"].default_value = col
    L.new(cr.outputs["Color"], mx.inputs["B"]); L.new(mx.outputs["Result"], b.inputs["Base Color"]); return m
def brick(name, c1, c2, mortar, width, row, msize, rough=0.6, amt=0.2):
    """단청 무늬 흉내: 물체 좌표 (x+y, z) 에 벽돌 무늬 → 가로·세로 어느 쪽 들보에도 줄무늬가 같은 크기로"""
    m = base(name, c1, rough); N, L = nodes(m); b = N["Principled BSDF"]
    sp = N.new("ShaderNodeSeparateXYZ"); L.new(obj_coord(m), sp.inputs[0])
    ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; L.new(sp.outputs[0], ad.inputs[0]); L.new(sp.outputs[1], ad.inputs[1])
    cb = N.new("ShaderNodeCombineXYZ"); L.new(ad.outputs[0], cb.inputs[0]); L.new(sp.outputs[2], cb.inputs[1])
    bt = N.new("ShaderNodeTexBrick"); L.new(cb.outputs[0], bt.inputs["Vector"])
    bt.inputs["Color1"].default_value = (*c1, 1); bt.inputs["Color2"].default_value = (*c2, 1); bt.inputs["Mortar"].default_value = (*mortar, 1)
    bt.inputs["Scale"].default_value = 1.0; bt.inputs["Mortar Size"].default_value = msize
    bt.inputs["Brick Width"].default_value = width; bt.inputs["Row Height"].default_value = row
    L.new(bt.outputs["Color"], b.inputs["Base Color"]); return grime(m, amt)
def pbr(name, tex, tile, tint=(1, 1, 1), bump=1.0):
    t = get_tex(tex); m = base(name, (1, 1, 1), 0.8); N, L = nodes(m); b = N["Principled BSDF"]
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / tile,) * 3; L.new(obj_coord(m), mp.inputs["Vector"])
    def img(p, col):
        n = N.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(p); n.projection = "BOX"; n.projection_blend = 0.25
        if not col: n.image.colorspace_settings.name = "Non-Color"
        L.new(mp.outputs[0], n.inputs[0]); return n
    d = img(t["Diffuse"], True); mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
    L.new(d.outputs[0], mx.inputs["A"]); mx.inputs["B"].default_value = (*tint, 1); L.new(mx.outputs["Result"], b.inputs["Base Color"])
    L.new(img(t["Rough"], False).outputs[0], b.inputs["Roughness"])
    nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = bump; L.new(img(t["nor_gl"], False).outputs[0], nm.inputs["Color"]); L.new(nm.outputs[0], b.inputs["Normal"])
    return m

def weather(m, fade=0.0, peel=0.0, streak=0.0, low=0.0, zlo=0.0, lichen=0.0, crack=0.0, rough=0.15):
    """세월(사용자 2026-12-13 '건물이 너무 새것 같음'): 칠 바램 · 칠 벗겨져 나무 드러남 · 빗물 자국(세로 얼룩) · 땅 가까이 때 · 돌 이끼 · 나뭇결 갈라짐"""
    N, L = nodes(m); b = N["Principled BSDF"]; cur = b.inputs["Base Color"].links[0].from_socket; oc = obj_coord(m)
    def mix(fac, col, mode="MIX"):
        nonlocal cur
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = mode; L.new(fac, mx.inputs["Factor"]); L.new(cur, mx.inputs["A"])
        mx.inputs["B"].default_value = (*col, 1); cur = mx.outputs["Result"]
    def noise(scale, sx=1, sy=1, sz=1, detail=8, rough_=0.6):
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (sx, sy, sz); L.new(oc, mp.inputs[0])
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail; nz.inputs["Roughness"].default_value = rough_
        L.new(mp.outputs[0], nz.inputs["Vector"]); return nz.outputs["Fac"]
    def ramp(f, lo, hi, a0=0.0, a1=1.0):
        mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; L.new(f, mr.inputs["Value"])
        mr.inputs["From Min"].default_value = lo; mr.inputs["From Max"].default_value = hi; mr.inputs["To Min"].default_value = a0; mr.inputs["To Max"].default_value = a1
        return mr.outputs[0]
    if fade:
        hs = N.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 1 - 0.45 * fade; hs.inputs["Value"].default_value = 1 + 0.2 * fade
        L.new(cur, hs.inputs["Color"]); cur = hs.outputs["Color"]
        mix(ramp(noise(0.8, detail=4), 0.3, 0.7, 0, 0.5 * fade), (0.55, 0.48, 0.40))           # 해에 바래 허옇게 된 곳
    if peel:
        t0 = 0.72 - 0.12 * peel; mix(ramp(noise(4.0, detail=12, rough_=0.7), t0, t0 + 0.025), (0.27, 0.22, 0.17))   # 벗겨진 칠 → 회갈색 나무
    if streak:
        mix(ramp(noise(2.2, 3, 3, 0.12, 10), 0.35, 0.75, streak, 0), (0.30, 0.27, 0.23), "MULTIPLY")             # 빗물 자국
    if low:
        sp = N.new("ShaderNodeSeparateXYZ"); L.new(oc, sp.inputs[0]); mix(ramp(sp.outputs[2], zlo, zlo + 1.4, low, 0), (0.25, 0.22, 0.17), "MULTIPLY")
    if lichen:
        a_ = ramp(noise(1.3, detail=6), 0.5, 0.68, 0, 1); b_ = ramp(noise(9.0, detail=4), 0.35, 0.6, 0, 1)
        f = N.new("ShaderNodeMath"); f.operation = "MULTIPLY"; L.new(a_, f.inputs[0]); L.new(b_, f.inputs[1])
        g = N.new("ShaderNodeMath"); g.operation = "MULTIPLY"; L.new(f.outputs[0], g.inputs[0]); g.inputs[1].default_value = lichen
        mix(g.outputs[0], (0.11, 0.12, 0.06))                                                                         # 이끼·검은 얼룩
    L.new(cur, b.inputs["Base Color"])
    if not b.inputs["Roughness"].links: b.inputs["Roughness"].default_value = min(1.0, b.inputs["Roughness"].default_value + rough)
    if crack:
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35 * crack; bp.inputs["Distance"].default_value = 0.01
        L.new(noise(10.0, 1, 1, 0.08, 12, 0.75), bp.inputs["Height"])                                             # 세로 나뭇결·갈라짐
        if b.inputs["Normal"].links: L.new(b.inputs["Normal"].links[0].from_socket, bp.inputs["Normal"])
        L.new(bp.outputs[0], b.inputs["Normal"])
    return m

M_RED = grime(base("주칠_빨강", (0.36, 0.035, 0.025), 0.55), 0.22)
M_RED2 = grime(base("창살_검붉음", (0.16, 0.02, 0.015), 0.6), 0.2)
M_GREEN = brick("단청_들보", (0.035, 0.24, 0.16), (0.03, 0.15, 0.19), (0.75, 0.62, 0.42), 1.3, 0.14, 0.012)
M_BRK = grime(base("단청_공포", (0.04, 0.26, 0.17), 0.55), 0.25)
M_BLOCK = grime(base("단청_소로", (0.45, 0.12, 0.04), 0.55), 0.2)
M_UNDER = grime(base("단청_천장", (0.03, 0.2, 0.14), 0.7), 0.3, 1.2)
M_LAT = brick("난간_무늬띠", (0.04, 0.28, 0.18), (0.04, 0.28, 0.18), (0.78, 0.78, 0.72), 0.16, 0.09, 0.022, 0.5, 0.1)
M_WHITE = grime(base("회벽", (0.62, 0.59, 0.52), 0.85), 0.18, 4)
M_DARK = base("안쪽_어둠", (0.015, 0.012, 0.01), 0.9)
M_WOOD = grime(base("마루", (0.22, 0.12, 0.06), 0.6), 0.3, 6)
M_PAVE = pbr("바닥돌", "granite_tile", 2.4, (0.95, 0.93, 0.9), 0.6)
M_WALLS = pbr("기단벽", "white_sandstone_blocks_02", 2.0, (0.9, 0.88, 0.84))
M_STONE = grime(base("난간돌", (0.50, 0.48, 0.44), 0.8), 0.25, 3)
M_BOARD = grime(base("현판", (0.05, 0.035, 0.025), 0.5), 0.2)
M_GOLD = base("현판글씨", (0.95, 0.9, 0.75), 0.3)
if opt("--새것", "0") != "1":              # 세월 입히기(기본). --새것 1 이면 갓 칠한 모습
    weather(M_RED, fade=0.55, peel=0.5, streak=0.45, low=0.6, zlo=F1, crack=0.6)
    weather(M_RED2, fade=0.4, peel=0.3, streak=0.35, crack=0.4)
    for mm in (M_GREEN, M_BRK, M_LAT): weather(mm, fade=0.6, peel=0.35, streak=0.45, crack=0.3)
    weather(M_BLOCK, fade=0.5, peel=0.3, streak=0.4)
    weather(M_UNDER, fade=0.5, streak=0.3)
    weather(M_WHITE, fade=0.3, streak=0.6, low=0.75, zlo=F1, lichen=0.35)
    weather(M_WOOD, fade=0.3, streak=0.2, crack=0.4)
    weather(M_PAVE, streak=0.25, lichen=0.3)
    weather(M_WALLS, streak=0.5, low=0.6, zlo=0.0, lichen=0.55)
    weather(M_STONE, streak=0.55, low=0.5, zlo=0.0, lichen=0.6, crack=0.5)
    weather(M_BOARD, fade=0.3, peel=0.2, streak=0.3)

# ── 모양 모음 (재질마다 한 물체로 합쳐 가볍게) ──
BMS = {}
def bmo(m):
    if m not in BMS: BMS[m] = bmesh.new()
    return BMS[m]
def box(m, c0, c1):
    c0, c1 = V(c0), V(c1); r = bmesh.ops.create_cube(bmo(m), size=1.0)
    bmesh.ops.transform(bmo(m), matrix=Matrix.Translation((c0 + c1) / 2) @ Matrix.Diagonal((*[abs(c1[i] - c0[i]) for i in range(3)], 1)), verts=r["verts"])
def boxr(m, ctr, size, rz):                # 가운데·크기(x 가 앞뒤)·돌림
    r = bmesh.ops.create_cube(bmo(m), size=1.0)
    bmesh.ops.transform(bmo(m), matrix=Matrix.Translation(ctr) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Diagonal((*size, 1)), verts=r["verts"])
def cyl(m, x, y, z0, z1, r, r2=None, seg=24):
    res = bmesh.ops.create_cone(bmo(m), cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r2 or r, depth=z1 - z0)
    bmesh.ops.translate(bmo(m), vec=V((x, y, (z0 + z1) / 2)), verts=res["verts"])
    for v in res["verts"]:
        for f in v.link_faces:
            if len(f.verts) == 4: f.smooth = True
def rod(m, p, q, r, seg=12):               # 두 점을 잇는 둥근 막대
    p, q = V(p), V(q); d = q - p
    res = bmesh.ops.create_cone(bmo(m), cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r, depth=d.length)
    rot = V((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    bmesh.ops.transform(bmo(m), matrix=Matrix.Translation((p + q) / 2) @ rot, verts=res["verts"])
    for v in res["verts"]:
        for f in v.link_faces:
            if len(f.verts) == 4: f.smooth = True
def wedge(m, x0, x1, y0, y1, z0, za, zb):  # 바닥 z0, 윗면이 y0 에서 za → y1 에서 zb 로 기욺
    bm = bmo(m); vs = [bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, za), (x1, y0, za), (x1, y1, zb), (x0, y1, zb))]
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): bm.faces.new([vs[i] for i in f])

# ── 땅: 앞마당 돌바닥 + 그 밖은 잔디 ──
if BG: bpy.ops.mesh.primitive_circle_add(vertices=128, radius=46, fill_type="NGON", location=(0, -6, 0))   # 산 위 터(둘레는 안개)
else: bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0))
G = bpy.context.object; G.name = "땅"
FLOOR = opt("--바닥", "돌길")                 # 돌길 = 유럽 돌길(자연석 cobblestone_floor_08, 사용자 2026-12-13 '바닥은 돌로 만든 바닥. 유럽 길바닥처럼')
mg = pbr("땅_바닥돌", "cobblestone_floor_08", 2.2, (0.95, 0.94, 0.92), 1.6) if FLOOR == "돌길" else pbr("땅_바닥돌", "granite_tile", 2.4, (0.9, 0.88, 0.85), 0.5)
N, L = nodes(mg); b = N["Principled BSDF"]
sp = N.new("ShaderNodeSeparateXYZ"); L.new(obj_coord(mg), sp.inputs[0])
def cmp(sock, op, val):
    n = N.new("ShaderNodeMath"); n.operation = op; L.new(sock, n.inputs[0]); n.inputs[1].default_value = val; return n.outputs[0]
ax = N.new("ShaderNodeMath"); ax.operation = "ABSOLUTE"; L.new(sp.outputs[0], ax.inputs[0])
inside = cmp(ax.outputs[0], "LESS_THAN", 24.0 if BG else 26.0)
m1 = N.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; L.new(inside, m1.inputs[0]); L.new(cmp(sp.outputs[1], "GREATER_THAN", -32.0 if BG else -42.0), m1.inputs[1])
m2 = N.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; L.new(m1.outputs[0], m2.inputs[0]); L.new(cmp(sp.outputs[1], "LESS_THAN", 14.0), m2.inputs[1])
gz = N.new("ShaderNodeTexNoise"); gz.inputs["Scale"].default_value = 0.4; L.new(obj_coord(mg), gz.inputs["Vector"])
gr = N.new("ShaderNodeValToRGB"); gr.color_ramp.elements[0].color = (0.05, 0.09, 0.02, 1); gr.color_ramp.elements[1].color = (0.12, 0.16, 0.04, 1); L.new(gz.outputs["Fac"], gr.inputs["Fac"])
pave_col = b.inputs["Base Color"].links[0].from_socket
mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(m2.outputs[0], mx.inputs["Factor"]); L.new(gr.outputs["Color"], mx.inputs["A"]); L.new(pave_col, mx.inputs["B"])
if FLOOR == "돌길": L.new(pave_col, b.inputs["Base Color"])      # 잔디 없이 터 전체가 돌길
else: L.new(mx.outputs["Result"], b.inputs["Base Color"])
if opt("--새것", "0") != "1": weather(mg, lichen=0.3, streak=0.15)
G.data.materials.append(mg)

# ── 돌 기단 + 계단 ──
FY, BY_, BXH = -7.5, 10.0, 13.0              # 기단 앞·뒤, 반너비
box(M_WALLS, (-BXH, FY, 0), (BXH, BY_, PZ - 0.15))
box(M_PAVE, (-BXH - 0.12, FY - 0.12, PZ - 0.15), (BXH + 0.12, BY_ + 0.12, PZ))
RUN = 5.0                                    # 계단 길이
wedge(M_PAVE, -3.0, 3.0, FY - RUN, FY, 0, 0.02, PZ)                       # 가운데 비탈길
for sx in (-1, 1):
    x0, x1 = sorted((sx * 3.0, sx * 3.45)); wedge(M_STONE, x0, x1, FY - RUN - 0.3, FY, 0, 0.3, PZ + 0.3)   # 비탈길 옆 소맷돌
    xa, xb = sorted((sx * 3.45, sx * 8.3)); n = 10
    for i in range(1, n + 1):
        box(M_PAVE, (xa, FY - (n - i + 1) * RUN / n, 0), (xb, FY, i * PZ / n))   # 옆 계단
    x0, x1 = sorted((sx * 8.3, sx * 8.75)); wedge(M_STONE, x0, x1, FY - RUN - 0.3, FY, 0, 0.3, PZ + 0.3)
    for xx in (sx * 3.22, sx * 8.52):        # 계단 위·아래 큰 돌기둥
        box(M_STONE, (xx - 0.3, FY - 0.3, PZ), (xx + 0.3, FY + 0.3, PZ + 1.45)); cyl(M_STONE, xx, FY, PZ + 1.45, PZ + 1.7, 0.27, 0.1, 16)
        box(M_STONE, (xx - 0.28, FY - RUN - 0.6, 0), (xx + 0.28, FY - RUN, 1.0)); cyl(M_STONE, xx, FY - RUN - 0.3, 1.0, 1.22, 0.25, 0.1, 16)

def railing(p0, p1, z, step=2.3, first=True):          # 돌난간: 기둥·위 둥근 손잡이·아래 띠·짧은 동자
    p0, p1 = V(p0), V(p1); d = p1 - p0; n = max(1, round(d.length / step)); t = d.normalized(); nrm = V((-t.y, t.x, 0))
    for i in range(0 if first else 1, n + 1):
        c = p0 + d * (i / n); box(M_STONE, (c.x - 0.17, c.y - 0.17, z), (c.x + 0.17, c.y + 0.17, z + 1.05)); cyl(M_STONE, c.x, c.y, z + 1.05, z + 1.2, 0.17, 0.07, 12)
    rod(M_STONE, p0 + V((0, 0, z + 0.9)), p1 + V((0, 0, z + 0.9)), 0.075)
    q0, q1 = p0 + V((0, 0, z)), p1 + V((0, 0, z)); ang = math.atan2(t.y, t.x)
    boxr(M_STONE, (q0 + q1) / 2 + V((0, 0, 0.17)), (d.length, 0.22, 0.24), ang)
    k = max(2, round(d.length / 0.55))
    for j in range(1, k):
        c = p0 + d * (j / k); box(M_STONE, (c.x - 0.06, c.y - 0.06, z + 0.29), (c.x + 0.06, c.y + 0.06, z + 0.86))
for sx in (-1, 1):
    railing((sx * 8.75, FY + 0.2, 0), (sx * (BXH - 0.2), FY + 0.2, 0), PZ)
    railing((sx * (BXH - 0.2), FY + 0.2, 0), (sx * (BXH - 0.2), BY_ - 0.2, 0), PZ, first=False)

# ── 누각: 아래층 ──
box(M_PAVE, (-HX - 1.0, -HY - 1.0, PZ), (HX + 1.0, HY + 1.0, F1))
ring = [(x, y) for x in XS for y in YS if x in (XS[0], XS[-1]) or y != 0.0]
for x in XS:
    for y in YS:
        box(M_STONE, (x - 0.5, y - 0.5, F1), (x + 0.5, y + 0.5, F1 + 0.2))           # 주춧돌
        cyl(M_RED, x, y, F1 + 0.2, L1, 0.34, 0.31)                                    # 기둥
for y in (-HY, HY):
    box(M_GREEN, (-HX - 0.4, y - 0.2, L1 - 0.5), (HX + 0.4, y + 0.2, L1))             # 창방
    box(M_BRK, (-HX - 0.45, y - 0.25, L1), (HX + 0.45, y + 0.25, L1 + 0.18))          # 평방
for x in (-HX, HX):
    box(M_GREEN, (x - 0.2, -HY - 0.4, L1 - 0.5), (x + 0.2, HY + 0.4, L1))
    box(M_BRK, (x - 0.25, -HY - 0.45, L1), (x + 0.25, HY + 0.45, L1 + 0.18))
for x in XS[1:-1]: box(M_GREEN, (x - 0.18, -HY, L1 - 0.45), (x + 0.18, HY, L1 + 0.1))  # 안쪽 대들보
box(M_GREEN, (-HX, -0.18, L1 - 0.45), (HX, 0.18, L1 + 0.1))

def bracket(x, y, nx, ny, z0, reach, tiers=3):   # 공포: 바깥으로 층층이 내민 팔 + 가로 팔 + 받침
    ang = math.atan2(ny, nx); tx, ty = -ny, nx
    for i in range(tiers):
        zb = z0 + i * 0.2; L_ = 0.35 + reach * (i + 1) / tiers
        c = V((x + nx * (L_ - 0.35) / 2, y + ny * (L_ - 0.35) / 2, zb + 0.08))
        boxr(M_BRK, c, (L_ + 0.35, 0.17, 0.16), ang)
        w = 0.55 + 0.22 * i; cw = V((x + nx * (L_ - 0.1), y + ny * (L_ - 0.1), zb + 0.08))
        boxr(M_BRK, cw, (0.15, w, 0.13), ang)
        for s in (-1, 1):
            p = cw + V((tx * s * w / 2, ty * s * w / 2, 0.11)); boxr(M_BLOCK, p, (0.17, 0.17, 0.07), ang)
        boxr(M_BLOCK, V((x + nx * (L_ - 0.1), y + ny * (L_ - 0.1), zb + 0.19)), (0.2, 0.2, 0.07), ang)
ZBR = L1 + 0.18
for i, x in enumerate(XS):
    for y, ny in ((-HY, -1), (HY, 1)):
        bracket(x, y, 0, ny, ZBR, 0.75)
        if i < len(XS) - 1: bracket((x + XS[i + 1]) / 2, y, 0, ny, ZBR, 0.75)
for y in (-HY, 0.0, HY, -HY / 2, HY / 2):
    for x, nx in ((-HX, -1), (HX, 1)): bracket(x, y, nx, 0, ZBR, 0.75)
for sx in (-1, 1):
    for sy in (-1, 1): bracket(sx * HX, sy * HY, sx * 0.707, sy * 0.707, ZBR, 1.0)

# 아래층 양끝 칸: 흰 벽 + 살창 (사진의 왼쪽·오른쪽 칸)
def lower_wall(p0, p1):
    p0, p1 = V(p0), V(p1); d = p1 - p0; t = d.normalized(); ang = math.atan2(t.y, t.x)
    c = (p0 + p1) / 2; w = d.length - 0.62
    def band(mat, z0, z1, th=0.22): boxr(mat, V((c.x, c.y, (z0 + z1) / 2)), (w, th, z1 - z0), ang)
    z = F1 + 0.2
    band(M_RED, z, z + 0.2, 0.3); band(M_WHITE, z + 0.2, 2.95); band(M_RED, 2.95, 3.12, 0.3)
    band(M_DARK, 3.12, 4.35, 0.1); k = int(w / 0.2)                                        # 살창: 뒤는 어둠
    for j in range(k + 1):
        q = p0 + t * (0.31 + w * j / k); boxr(M_RED2, V((q.x, q.y, 3.735)), (0.07, 0.16, 1.23), ang)
    band(M_RED, 4.35, 4.52, 0.3); band(M_WHITE, 4.52, L1 - 0.68); band(M_RED, L1 - 0.68, L1 - 0.5, 0.3)
    for s in (0.31, d.length - 0.31):                                                         # 양옆 문설주
        q = p0 + t * s; boxr(M_RED, V((q.x, q.y, (z + L1) / 2)), (0.16, 0.3, L1 - z), ang)
for y in (-HY, HY):
    lower_wall((XS[0], y, 0), (XS[1], y, 0)); lower_wall((XS[-2], y, 0), (XS[-1], y, 0))
for x in (-HX, HX):
    lower_wall((x, -HY, 0), (x, 0, 0)); lower_wall((x, 0, 0), (x, HY, 0))
# 끝칸 안쪽 막음(통로 쪽)
for x in (XS[1], XS[-2]):
    lower_wall((x, -HY, 0), (x, 0, 0)); lower_wall((x, 0, 0), (x, HY, 0))

# ── 2층 마루 + 난간 ──
box(M_UNDER, (-DX, -DY, F2 - 0.36), (DX, DY, F2 - 0.34))                 # 마루 밑(초록 천장)
box(M_RED, (-DX, -DY, F2 - 0.34), (DX, DY, F2 - 0.02))                   # 마루 테(빨강)
box(M_WOOD, (-DX + 0.05, -DY + 0.05, F2 - 0.02), (DX - 0.05, DY - 0.05, F2))
RX, RY = DX - 0.12, DY - 0.12
def rail_line(p0, p1, posts):
    p0, p1 = V(p0), V(p1); d = p1 - p0; t = d.normalized(); ang = math.atan2(t.y, t.x); c = (p0 + p1) / 2
    for z0, z1, mat, th in ((F2 + 0.05, F2 + 0.2, M_RED, 0.14), (F2 + 0.2, F2 + 0.28, M_RED, 0.1), (F2 + 0.28, F2 + 0.78, M_LAT, 0.05),
                            (F2 + 0.78, F2 + 0.86, M_RED, 0.1), (F2 + 0.95, F2 + 1.05, M_RED, 0.14)):
        boxr(mat, V((c.x, c.y, (z0 + z1) / 2)), (d.length, th, z1 - z0), ang)
    for s in posts:
        q = p0 + t * s; boxr(M_RED, V((q.x, q.y, F2 + 0.55)), (0.13, 0.13, 1.1), ang)
        cyl(M_RED, q.x, q.y, F2 + 1.1, F2 + 1.2, 0.08, 0.04, 10)
def posts_for(xs, a0):
    return [abs(x - a0) for x in xs]
pxs = [-RX] + XS + [RX]; pys = [-RY] + YS + [RY]
for y in (-RY, RY): rail_line((-RX, y, 0), (RX, y, 0), posts_for(pxs, -RX))
for x in (-RX, RX): rail_line((x, -RY, 0), (x, RY, 0), posts_for(pys, -RY))

# ── 2층: 기둥 + 창살 벽 + 들보 ──
for x in XS:
    for y in (-HY, HY): cyl(M_RED, x, y, F2, ZB + 0.15, 0.3, 0.28)
for x in (-HX, HX): cyl(M_RED, x, 0.0, F2, ZB + 0.15, 0.3, 0.28)
def upper_wall(p0, p1):
    p0, p1 = V(p0), V(p1); d = p1 - p0; t = d.normalized(); ang = math.atan2(t.y, t.x); c = (p0 + p1) / 2; w = d.length - 0.56
    def band(mat, z0, z1, th=0.2): boxr(mat, V((c.x, c.y, (z0 + z1) / 2)), (w, th, z1 - z0), ang)
    band(M_RED, F2, F2 + 0.65, 0.22); band(M_RED, F2 + 0.65, F2 + 0.78, 0.28)              # 머름 + 문지방
    band(M_DARK, F2 + 0.78, ZB - 0.85, 0.08)
    k = max(4, int(w / 0.13))
    for j in range(k + 1):                                                                 # 세로 창살
        q = p0 + t * (0.28 + w * j / k); boxr(M_RED2, V((q.x, q.y, (F2 + 0.78 + ZB - 0.85) / 2)), (0.045, 0.14, ZB - 0.85 - F2 - 0.78), ang)
    for zz in (F2 + 1.3, F2 + 1.85):                                                       # 가로 창살
        band(M_RED2, zz - 0.025, zz + 0.025, 0.14)
    nd = max(2, round(w / 1.05))
    for j in range(nd + 1):                                                                # 문짝 테
        q = p0 + t * (0.28 + w * j / nd); boxr(M_RED, V((q.x, q.y, (F2 + 0.78 + ZB - 0.85) / 2)), (0.1, 0.2, ZB - 0.85 - F2 - 0.78), ang)
    band(M_RED, ZB - 0.85, ZB - 0.72, 0.28); band(M_RED, ZB - 0.72, ZB - 0.42, 0.2)        # 인방 + 위 벽
for y in (-HY, HY):
    for i in range(len(XS) - 1): upper_wall((XS[i], y, 0), (XS[i + 1], y, 0))
for x in (-HX, HX):
    upper_wall((x, -HY, 0), (x, 0, 0)); upper_wall((x, 0, 0), (x, HY, 0))
for y in (-HY, HY): box(M_GREEN, (-HX - 0.35, y - 0.19, ZB - 0.42), (HX + 0.35, y + 0.19, ZB + 0.1))
for x in (-HX, HX): box(M_GREEN, (x - 0.19, -HY - 0.35, ZB - 0.42), (x + 0.19, HY + 0.35, ZB + 0.1))
box(M_DARK, (-HX + 0.2, -HY + 0.2, ZB - 0.3), (HX - 0.2, HY - 0.2, ZB - 0.2))        # 위층 천장(지붕 속이 비치지 않게)

# ── 물체로 만들기 ──
for m, bmx in BMS.items():
    me = bpy.data.meshes.new(m.name); bmx.normal_update(); bmx.to_mesh(me); bmx.free()
    ob = bpy.data.objects.new("누각_" + m.name, me); sc.collection.objects.link(ob); me.materials.append(m)

# ── 현판 ──
BZ, BYP = ZB + 0.45, -HY - 0.75
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, BYP, BZ)); bd = bpy.context.object; bd.name = "현판"
bd.scale = (3.3, 0.12, 1.1); bd.rotation_euler = (math.radians(-8), 0, 0); bd.data.materials.append(M_BOARD)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, BYP + 0.02, BZ)); fr = bpy.context.object; fr.name = "현판테"
fr.scale = (3.55, 0.1, 1.32); fr.rotation_euler = bd.rotation_euler; fr.data.materials.append(M_BRK)
if BOARD:      # 붓글씨(나눔손글씨 붓, OFL — 사용자 2026-12-13 '첫 번째 글씨 굵게')를 그림으로 굵게 그려 판 앞 얇은 판에 붙임 → 바랜 금빛, 군데군데 닳음
    from PIL import Image as PImg, ImageDraw, ImageFont
    import numpy as np
    FONT = opt("--현판글꼴", "/usr/share/fonts/truetype/nanum/NanumBrush.ttf"); TW, TH = 2048, 512
    im = PImg.new("L", (TW, TH), 0); dr = ImageDraw.Draw(im); sw = int(opt("--현판굵기", "9"))
    fs_ = 400
    while True:                                           # 너비 90%·높이 80% 안에 꽉 차게
        ft = ImageFont.truetype(FONT, fs_); bb = dr.textbbox((0, 0), BOARD, font=ft, stroke_width=sw)
        if (bb[2] - bb[0] < TW * 0.9 and bb[3] - bb[1] < TH * 0.8) or fs_ < 60: break
        fs_ -= 10
    while True:
        ft2 = ImageFont.truetype(FONT, fs_ + 10); bb2 = dr.textbbox((0, 0), BOARD, font=ft2, stroke_width=sw)
        if bb2[2] - bb2[0] >= TW * 0.9 or bb2[3] - bb2[1] >= TH * 0.8: break
        fs_ += 10; ft, bb = ft2, bb2
    dr.text(((TW - (bb[2] - bb[0])) / 2 - bb[0], (TH - (bb[3] - bb[1])) / 2 - bb[1]), BOARD, font=ft, fill=255, stroke_width=sw, stroke_fill=255)
    A = np.asarray(im, np.float32) / 255; rgba = np.zeros((TH, TW, 4), np.float32); rgba[..., 0], rgba[..., 1], rgba[..., 2] = 0.62, 0.53, 0.36
    rgba[..., 3] = A; rgba = rgba[::-1].copy()
    ti_ = bpy.data.images.new("현판글씨", TW, TH, alpha=True); ti_.pixels.foreach_set(rgba.ravel()); ti_.pack()
    gw = 2.9; gh = gw * TH / TW
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, BYP - 0.065, BZ)); to = bpy.context.object; to.name = "현판글"
    to.scale = (gw, gh, 1); to.rotation_euler = (math.radians(90 - 8), 0, 0)
    M_INK = bpy.data.materials.new("현판글씨_바램"); M_INK.use_nodes = True; N, L = nodes(M_INK); b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.6
    tx_ = N.new("ShaderNodeTexImage"); tx_.image = ti_; L.new(tx_.outputs["Color"], b.inputs["Base Color"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60; nz.inputs["Detail"].default_value = 6; L.new(obj_coord(M_INK), nz.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.3; mr.inputs["From Max"].default_value = 0.48; mr.inputs["To Min"].default_value = 0.45; L.new(nz.outputs["Fac"], mr.inputs["Value"])
    al = N.new("ShaderNodeMath"); al.operation = "MULTIPLY"; L.new(tx_.outputs["Alpha"], al.inputs[0]); L.new(mr.outputs[0], al.inputs[1])
    al2 = N.new("ShaderNodeMath"); al2.operation = "MULTIPLY"; L.new(al.outputs[0], al2.inputs[0]); al2.inputs[1].default_value = float(opt("--현판진하기", "0.85"))
    L.new(al2.outputs[0], b.inputs["Alpha"]); to.data.materials.append(M_INK)

# ── 뒷배경: 사진을 멀리 둥근 막(270°)에 — 사진 한 장 = 90°, 양옆은 거울로 이어 붙임. 카메라에만 보이고 빛·그림자엔 안 끼어듦 ──
def ring(name, r, z0, z1, a0, a1, seg, cy=0.0):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new(); cols = []
    for i in range(seg + 1):
        t = a0 + (a1 - a0) * i / seg; x, y = r * math.cos(t), cy + r * math.sin(t)
        cols.append((bm.verts.new((x, y, z0)), bm.verts.new((x, y, z1)), i / seg))
    for (a_, b_, u0), (c_, d_, u1) in zip(cols, cols[1:]):
        f = bm.faces.new((c_, a_, b_, d_))                                   # 안쪽(가운데)을 봄
        for lp, (uu, vv) in zip(f.loops, ((u1, 0), (u0, 0), (u0, 1), (u1, 1))): lp[uv].uv = (uu, vv)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    for k in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"): setattr(ob, k, False)
    return ob
def cam_only(m, shader_out):                  # 카메라 광선에만 보임
    N, L = nodes(m); out = N["Material Output"]; N.remove(N["Principled BSDF"])
    lp = N.new("ShaderNodeLightPath"); tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
    L.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(shader_out, mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
    return N, L
if BG:
    img = bpy.data.images.load(os.path.abspath(BG)); asp = img.size[0] / img.size[1]
    RB = 240.0; span = math.radians(90); hgt = RB * span / asp; zb0 = 2.0 - 0.41 * hgt
    mb = bpy.data.materials.new("뒷배경_사진"); mb.use_nodes = True; N, L = nodes(mb)
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = float(opt("--배경밝기", "1.0"))
    tu = N.new("ShaderNodeTexCoord"); mpb = N.new("ShaderNodeMapping"); mpb.inputs["Scale"].default_value = (3.0, 1, 1); mpb.inputs["Location"].default_value = (-1.0, 0, 0)
    ti = N.new("ShaderNodeTexImage"); ti.image = img; ti.extension = "MIRROR"
    L.new(tu.outputs["UV"], mpb.inputs[0]); L.new(mpb.outputs[0], ti.inputs[0]); L.new(ti.outputs[0], em.inputs[0])
    spb = N.new("ShaderNodeSeparateXYZ"); L.new(tu.outputs["UV"], spb.inputs[0])          # 위쪽 28% 는 하늘로 서서히 사라짐
    fd = N.new("ShaderNodeMapRange"); fd.interpolation_type = "SMOOTHSTEP"; fd.inputs["From Min"].default_value = 0.72; fd.inputs["From Max"].default_value = 0.97
    L.new(spb.outputs[1], fd.inputs["Value"]); trb = N.new("ShaderNodeBsdfTransparent"); mxb = N.new("ShaderNodeMixShader")
    L.new(fd.outputs[0], mxb.inputs[0]); L.new(em.outputs[0], mxb.inputs[1]); L.new(trb.outputs[0], mxb.inputs[2])
    cam_only(mb, mxb.outputs[0])
    # 가운데(사진 원래 방향)가 누각 뒤(+Y): 각도 90°±135°
    ring("뒷배경", RB, zb0, zb0 + hgt, math.radians(90 + 135), math.radians(90 - 135), 180).data.materials.append(mb)
    # 안개 띠 세 겹: 아래는 짙고 위로 갈수록 옅음 + 얼룩 — 터 가장자리와 배경 사진 아래를 덮음
    for k, (r, z0, z1, dens) in enumerate(((50, -14, 14, 0.95), (85, -30, 30, 0.85), (140, -50, 45, 0.7))):
        mm = bpy.data.materials.new(f"안개{k}"); mm.use_nodes = True; mm.blend_method = "BLEND" if hasattr(mm, "blend_method") else None
        N, L = nodes(mm); tu = N.new("ShaderNodeTexCoord"); sp_ = N.new("ShaderNodeSeparateXYZ"); L.new(tu.outputs["UV"], sp_.inputs[0])
        gp = N.new("ShaderNodeMath"); gp.operation = "SUBTRACT"; gp.inputs[0].default_value = 1.0; L.new(sp_.outputs[1], gp.inputs[1])
        pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; L.new(gp.outputs[0], pw.inputs[0]); pw.inputs[1].default_value = 1.6
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.035; nz.inputs["Detail"].default_value = 6; L.new(tu.outputs["Object"], nz.inputs["Vector"])
        nr = N.new("ShaderNodeMapRange"); nr.inputs["From Min"].default_value = 0.3; nr.inputs["From Max"].default_value = 0.7; nr.inputs["To Min"].default_value = 0.35; L.new(nz.outputs["Fac"], nr.inputs["Value"])
        al = N.new("ShaderNodeMath"); al.operation = "MULTIPLY"; L.new(pw.outputs[0], al.inputs[0]); L.new(nr.outputs[0], al.inputs[1])
        al2 = N.new("ShaderNodeMath"); al2.operation = "MULTIPLY"; L.new(al.outputs[0], al2.inputs[0]); al2.inputs[1].default_value = dens
        emm = N.new("ShaderNodeEmission"); emm.inputs["Color"].default_value = (0.70, 0.72, 0.73, 1); emm.inputs["Strength"].default_value = 1.0
        trm = N.new("ShaderNodeBsdfTransparent"); mxm = N.new("ShaderNodeMixShader")
        L.new(al2.outputs[0], mxm.inputs[0]); L.new(trm.outputs[0], mxm.inputs[1]); L.new(emm.outputs[0], mxm.inputs[2])
        cam_only(mm, mxm.outputs[0])
        ring(f"안개띠{k}", r, z0, z1, 0, 2 * math.pi, 160, -6.0).data.materials.append(mm)
    # 구름 바다(사용자 2026-12-13 영상 검수: 드론이 높이 뜨면 터 원판 가장자리·안개 띠 아래 끝이 드러남): 터 바로 아래 넓은 구름 판 — 터가 구름 위로 솟은 산꼭대기처럼
    mc = bpy.data.materials.new("안개_운해"); mc.use_nodes = True; N, L = nodes(mc)
    tu = N.new("ShaderNodeTexCoord"); n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.05; n1.inputs["Detail"].default_value = 10; n1.inputs["Roughness"].default_value = 0.6
    L.new(tu.outputs["Object"], n1.inputs["Vector"])
    cr = N.new("ShaderNodeMapRange"); cr.inputs["From Min"].default_value = 0.3; cr.inputs["From Max"].default_value = 0.7; cr.inputs["To Min"].default_value = 0.45; cr.inputs["To Max"].default_value = 1.15
    L.new(n1.outputs["Fac"], cr.inputs["Value"])
    emc = N.new("ShaderNodeEmission"); emc.inputs["Color"].default_value = (0.72, 0.74, 0.75, 1)   # 색은 비워 둠 → 누각_시간 이 시간대 색을 곱함, 밝기 얼룩은 Strength 로
    L.new(cr.outputs[0], emc.inputs["Strength"])
    # 터 둘레(반지름 ~80m)는 짙게, 멀어질수록 옅어져 150m 너머는 사라짐(뒷배경 바위산이 보이게) — 가장자리는 구름 얼룩으로 들쭉날쭉
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L.new(tu.outputs["Object"], ln.inputs[0])
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 0.03; n2.inputs["Detail"].default_value = 6; L.new(tu.outputs["Object"], n2.inputs["Vector"])
    jit = N.new("ShaderNodeMath"); jit.operation = "MULTIPLY_ADD"; L.new(n2.outputs["Fac"], jit.inputs[0]); jit.inputs[1].default_value = 70.0; L.new(ln.outputs["Value"], jit.inputs[2])
    fo = N.new("ShaderNodeMapRange"); fo.interpolation_type = "SMOOTHSTEP"; fo.inputs["From Min"].default_value = 110.0; fo.inputs["From Max"].default_value = 190.0
    fo.inputs["To Min"].default_value = 1.0; fo.inputs["To Max"].default_value = 0.0; L.new(jit.outputs[0], fo.inputs["Value"])
    trc = N.new("ShaderNodeBsdfTransparent"); mxc = N.new("ShaderNodeMixShader")
    L.new(fo.outputs[0], mxc.inputs[0]); L.new(trc.outputs[0], mxc.inputs[1]); L.new(emc.outputs[0], mxc.inputs[2])
    cam_only(mc, mxc.outputs[0])
    bpy.ops.mesh.primitive_circle_add(vertices=128, radius=300, fill_type="NGON", location=(0, -6, -0.6)); cs = bpy.context.object; cs.name = "운해"; cs.data.materials.append(mc)
    for k_ in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"): setattr(cs, k_, False)

# ── 눈(사용자 2026-12-13 '누각 주변엔 눈과 돌 바닥이어야'): 위를 향한 면(바닥·지붕 기와·난간 윗면·계단·들보 윗면)에 쌓인 눈, 군데군데 돌이 드러남
def snow(m, amt=1.0, patch=0.35, up=(0.55, 0.85), scale=0.12):
    if not m or not m.use_nodes: return
    N, L = nodes(m); out = next((n for n in N if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
    if not out or not out.inputs["Surface"].links: return
    src = out.inputs["Surface"].links[0].from_socket
    gm = N.new("ShaderNodeNewGeometry"); sp_ = N.new("ShaderNodeSeparateXYZ"); L.new(gm.outputs["Normal"], sp_.inputs[0])
    nz_ = N.new("ShaderNodeMapRange"); nz_.inputs["From Min"].default_value, nz_.inputs["From Max"].default_value = up; L.new(sp_.outputs[2], nz_.inputs["Value"])
    tc_ = N.new("ShaderNodeTexCoord"); n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = scale; n1.inputs["Detail"].default_value = 8; n1.inputs["Roughness"].default_value = 0.65
    L.new(tc_.outputs["Object"], n1.inputs["Vector"])
    pr = N.new("ShaderNodeMapRange"); pr.interpolation_type = "SMOOTHSTEP"; pr.inputs["From Min"].default_value = patch - 0.12; pr.inputs["From Max"].default_value = patch + 0.08
    L.new(n1.outputs["Fac"], pr.inputs["Value"])
    f1 = N.new("ShaderNodeMath"); f1.operation = "MULTIPLY"; L.new(nz_.outputs[0], f1.inputs[0]); L.new(pr.outputs[0], f1.inputs[1])
    f2 = N.new("ShaderNodeMath"); f2.operation = "MULTIPLY"; f2.use_clamp = True; L.new(f1.outputs[0], f2.inputs[0]); f2.inputs[1].default_value = amt
    sb = N.new("ShaderNodeBsdfPrincipled"); sb.inputs["Base Color"].default_value = (0.86, 0.89, 0.93, 1); sb.inputs["Roughness"].default_value = 0.55
    sb.inputs["Subsurface Weight"].default_value = 0.25; sb.inputs["Subsurface Radius"].default_value = (0.05, 0.06, 0.08)
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 6; n2.inputs["Detail"].default_value = 6; L.new(tc_.outputs["Object"], n2.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; L.new(n2.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs[0], sb.inputs["Normal"])
    ms = N.new("ShaderNodeMixShader"); L.new(f2.outputs[0], ms.inputs[0]); L.new(src, ms.inputs[1]); L.new(sb.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], out.inputs["Surface"])
if opt("--눈", "1") == "1":
    snow(mg, 1.0, 0.52, (0.5, 0.8), 0.22)                                   # 마당 돌길: 눈 사이로 돌이 군데군데
    for mm in (M_PAVE, M_STONE, M_WALLS): snow(mm, 1.0, 0.46, (0.55, 0.85), 0.25)
    for mm in (M_GREEN, M_BRK, M_RED, M_LAT, M_WOOD, M_BOARD, M_BLOCK): snow(mm, 0.9, 0.45, (0.75, 0.95), 0.4)
    for mm in R.data.materials: snow(mm, 1.0, 0.34, (0.35, 0.7), 0.6)       # 영화당 지붕 기와 (기와 골 사이 눈)

# ── 하늘·빛 ──
HDRN = "kloofendal_overcast_puresky" if SKY == "흐림" else "kloofendal_48d_partly_cloudy_puresky"
HDR = os.path.join(ROOT, "models", "polyhaven", "hdri", f"{HDRN}.hdr")
if not os.path.exists(HDR):
    import subprocess; os.makedirs(os.path.dirname(HDR), exist_ok=True)
    subprocess.run(["curl", "-sL", "--retry", "3", "-o", HDR, f"https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/{HDRN}_4k.hdr"], check=True)
wd = bpy.data.worlds.new("파란하늘"); sc.world = wd; wd.use_nodes = True; wn = wd.node_tree; bgn = wn.nodes["Background"]
et = wn.nodes.new("ShaderNodeTexEnvironment"); et.image = bpy.data.images.load(HDR)
mp = wn.nodes.new("ShaderNodeMapping"); tco = wn.nodes.new("ShaderNodeTexCoord"); mp.inputs["Rotation"].default_value[2] = math.radians(float(opt("--하늘돌림", "250")))
wn.links.new(tco.outputs["Generated"], mp.inputs[0]); wn.links.new(mp.outputs[0], et.inputs[0]); wn.links.new(et.outputs[0], bgn.inputs[0])
bgn.inputs[1].default_value = float(opt("--하늘밝기", "1.0"))
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = W_, H_; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(opt("--노출", "0"))

# ── 등불(밤에만 켬 — 실사3D/누각_시간.py 가 밝기를 바꿈, 저장 땐 꺼 둠) + 연주자 자리 ──
M_DARK.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1.0, 0.55, 0.25, 1)   # 창 안 불빛(세기 0 = 꺼짐)
M_DARK.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
M_LAMP = bpy.data.materials.new("등불"); M_LAMP.use_nodes = True; N, L = nodes(M_LAMP); b = N["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.55, 0.08, 0.05, 1); b.inputs["Emission Color"].default_value = (1.0, 0.45, 0.2, 1); b.inputs["Emission Strength"].default_value = 0.0
b.inputs["Transmission Weight"].default_value = 0.3; b.inputs["Roughness"].default_value = 0.6
M_LAMPB = bpy.data.materials.new("등불_테"); M_LAMPB.use_nodes = True; M_LAMPB.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.03, 0.06, 0.12, 1)
LAMPS = [((XS[i] + XS[i + 1]) / 2, -HY - 0.55, L1 - 1.05) for i in (0, 1, 3, 4)] + [(sx * (HX + 0.55), -HY - 0.55, ZB - 0.95) for sx in (-1, 1)]
for k, (x, y, z) in enumerate(LAMPS):
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.2, depth=0.42, location=(x, y, z)); c_ = bpy.context.object; c_.name = f"등불_{k}"
    c_.data.materials.append(M_LAMP); bpy.ops.object.shade_smooth()
    for dz, h in ((0.25, 0.08), (-0.25, 0.08)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.23, depth=h, location=(x, y, z + dz)); t_ = bpy.context.object; t_.name = f"등불테_{k}"; t_.data.materials.append(M_LAMPB)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.008, depth=0.75, location=(x, y, z + 0.65)); t_ = bpy.context.object; t_.name = f"등불끈_{k}"; t_.data.materials.append(M_LAMPB)
    lt = bpy.data.objects.new(f"등불빛_{k}", bpy.data.lights.new(f"등불빛_{k}", "POINT")); lt.data.energy = 0.0; lt.data.color = (1.0, 0.55, 0.28)
    lt.data.shadow_soft_size = 0.15; lt.location = (x, y, z); sc.collection.objects.link(lt)
sc.world["인물"] = (0.0, FY + 0.9, PZ)          # 연주자 자리: 가운데 비탈길 맨 위(기단 앞 가장자리 바로 안쪽), 정면 -Y

if SAVE:
    for im in bpy.data.images:
        if im.source == "FILE" and not im.packed_file:
            try: im.pack()
            except Exception as e: print("묶기 실패", im.name, e)
    os.makedirs(os.path.dirname(os.path.abspath(SAVE)), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(SAVE), compress=True); print("저장:", SAVE)

# ── 확인 사진 ──
CAMS = {"사진": ((0, -15.5, 1.75), (0, 0, 7.6), 14), "앞": ((0, -29, 1.7), (0, 0, 8.2), 18), "비스듬": ((-21, -26, 5), (0, 0, 7), 26), "드론": ((17, -32, 21), (0, 0, 6), 30),
        "옆": ((31, 3, 6), (0, 0, 7), 30), "현판": ((0, -12, 6), (0, -HY, 10), 40), "통로": ((0, -10, 2.8), (0, 4, 4.0), 22),
        "가까이": ((-11.5, -10.5, 2.6), (-6.5, -4.2, 3.6), 32)}
cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam); sc.camera = cam
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
for v in VIEWS:
    p, t, lens = CAMS[v]; cam.location = V(p); cam.data.lens = lens; cam.data.clip_end = 1000
    cam.rotation_euler = (V(t) - V(p)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.abspath(f"{OUT}_{v}.png"); bpy.ops.render.render(write_still=True); print("찍음:", sc.render.filepath)
