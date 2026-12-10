# -*- coding: utf-8 -*-
"""연못 정자 무대 — 네모난 연못 남쪽 물가에 부용정, 북쪽 물가에 애련정이 물 위로 돌기둥을 내림 (사용자 2026-12-10 '정자를 호수안에 배치' → '연못 무대 만들어줘')
자료: 국가유산청 실측모델링 (공공데이터포털 15114611 창덕궁 부용정 · 15114670 창덕궁 애련정, 공공누리 제1유형 = 출처 표시하면 수익 영상 가능)
      설명란: "무대: 창덕궁 부용정·애련정 실측모델 (국가유산청, 공공누리 제1유형)" (나무 Poly Haven 은 CC0 — 출처 없어도 됨)
      받기: python3 실사3D/국가유산_받기.py 15114611 15114670  (models/국가유산/ 에, 깃에 안 올림)
알아 둔 것: 두 스캔 모두 물가 돌 축대 + 물속 돌기둥이 함께 찍혀 있음(물 쪽은 땅이 없음) → 축대 앞면을 연못 가장자리에 맞추고, 축대 윗면 높이를 땅 0 으로.
      스캔 땅 덩어리 옆면은 까만색(그림 없음) → 정자 둘레 땅을 스캔 땅 높이에 맞춰 이어 붙여 옆면을 묻음(땅은 0.4m 칸 그물, 정자에서 멀어지면 0 으로 이어짐)
      두 정자를 한 연못에 둔 것·연못 크기·가운데 섬(나무 한 그루)은 영상용 (실제는 부용정 = 부용지, 애련정 = 애련지 — 다른 연못)
좌표: 땅 높이 0, 연못 가운데 = 원점, 연못 x ±PX(24m) · y ±PY(17m), 물 높이 --물높이(기본 -1.6m), 부용정 = 남쪽(-Y) 가운데 x -7, 애련정 = 북쪽(+Y) x +9
      인물 자리 예: 부용정 마루 앞 축대 위, 연못 둘레 물가 (0, -PY-1.5, 0)
쓰는 법:
  .bpy_venv/bin/python -I 실사3D/연못정자.py -- <결과 앞이름> [--샷 부용정,애련정,전경,물가,드론] [--안개 0.03] [--크기 960x540] [--샘플 32]
  .bpy_venv/bin/python -I 실사3D/연못정자.py -- 저장   → 실사3D/연못정자/연못정자_가벼움.blend (정자 면 40%·그림 2048, 나무는 1k, 깃에 있음)
"""
import bpy, bmesh, sys, math, os, glob, json, random, statistics, urllib.request
from mathutils import Vector as V, Matrix, noise
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["시험"]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAVE = a[0] == "저장"
PX, PY = 24.0, 17.0
WZ = float(opt("--물높이", "-1.6")); BOT = WZ - 1.1
DAWN = "--새벽" in a                                   # 새벽 물안개(사용자 2026-12-10 '새벽안개낀 연못과 적절한 조명')
FOG = float(opt("--안개", "0.06" if DAWN else "0"))
LIGHT = os.path.join(ROOT, "실사3D", "연못정자", "연못정자_가벼움.blend")
rng = random.Random(7)

def find_obj(no):
    fs = [p for p in glob.glob(os.path.join(ROOT, "models", "국가유산", f"{no}_*", "**", "*"), recursive=True) if p.lower().endswith(".obj")]
    if not fs: raise SystemExit(f"자료 없음 → python3 실사3D/국가유산_받기.py {no}")
    obj = sorted(fs, key=lambda p: ("저용량" not in p, p != p.lower()))[0]; d = os.path.dirname(obj)
    for f in os.listdir(d):
        stem, ext = os.path.splitext(f)
        for nm in (f.lower(), stem + ext.lower(), stem + ext.upper()):
            p2 = os.path.join(d, nm)
            if nm != f and not os.path.exists(p2): os.symlink(f, p2)
    return obj

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ── 정자: 스캔 땅 덩어리 윗면(축대 위) 높이 재기 — 아래로 여러 번 쏴서, 바닥(덩어리 밑면)이 있고 그 위에 맞은 면이 있으면 땅
class Pav:
    def __init__(s, no, name, cx, face, ratio):
        bpy.ops.wm.obj_import(filepath=find_obj(no), forward_axis='NEGATIVE_Z', up_axis='Y')
        o = s.o = bpy.context.selected_objects[0]; o.name = name
        o.rotation_euler.z = math.pi; bpy.ops.object.transform_apply(rotation=True)    # 두 정자 모두 180° (부용정 축대 앞면 -Y→+Y, 애련정 돌기둥 +Y→-Y)
        bb = [V(c) for c in o.bound_box]
        x0, x1 = min(v.x for v in bb), max(v.x for v in bb); y0, y1 = min(v.y for v in bb), max(v.y for v in bb)
        s.z0 = min(v.z for v in bb); xc = (x0 + x1) / 2
        # 축대 앞 가장자리: 안쪽(물 반대편)에서 물 쪽으로 땅이 끊기는 곳 (왼·가운데·오른쪽 세 줄의 가운데값)
        edges = []
        for xx in (x0 + 0.25, xc, x1 - 0.25):
            yy = (y0 + 0.3) if face > 0 else (y1 - 0.3); last = None
            while (y0 - 0.01) <= yy <= (y1 + 0.01):
                if s.land_local(xx, yy) is not None: last = yy
                elif last is not None and abs(yy - last) > 0.3: break
                yy += 0.05 * face
            if last is not None: edges.append(last)
        edge = statistics.median(edges)
        tops = sorted(h for xx in [x0 + 0.3 + (x1 - x0 - 0.6) * i / 24 for i in range(25)] if (h := s.land_local(xx, edge - face * 0.6)) is not None)
        T = tops[len(tops) // 4]                       # 축대 윗면 (아래 4분의 1 값 — 건물 마루를 피함)
        s.face = face; s.T = T; s.edge_w = -face * PY + 0.10 * face
        s.d = V((cx - xc, (-face * PY + 0.10 * face) - edge, -(s.z0 + T)))      # 축대 앞면이 연못 가장자리보다 0.1m 물 쪽
        o.location = s.d; bpy.ops.object.transform_apply(location=True); s.inv = o.matrix_world.inverted()
        s.x0, s.x1, s.y0, s.y1 = x0 + s.d.x, x1 + s.d.x, y0 + s.d.y, y1 + s.d.y
        s.z0 += s.d.z
        for m in o.data.materials:
            b = m.node_tree.nodes.get("Principled BSDF") if (m and m.use_nodes) else None
            if b: b.inputs["Roughness"].default_value = 0.85; b.inputs["Specular IOR Level"].default_value = 0.3
        if SAVE:
            dm = o.modifiers.new("줄임", "DECIMATE"); dm.ratio = ratio
            bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="줄임")
        print(f"  {name}: {x1-x0:.1f}×{y1-y0:.1f}m, 축대 앞 y={edge + s.d.y:.2f}, 축대 위 {T:.2f}m(기둥 밑에서) → 땅 0", flush=True)
    def land_local(s, x, y):
        o = s.o; z = 500; hs = []
        for _ in range(40):
            ok, loc, *_ = o.ray_cast(V((x, y, z)), V((0, 0, -1)))
            if not ok: break
            hs.append(loc.z); z = loc.z - 0.01
        if not hs or min(hs) > s.z0 + 0.15: return None
        up = [h for h in hs if s.z0 + 0.3 < h < s.z0 + 4.0]
        return max(up) - s.z0 if up else None
    def floor(s, x, y):                                # 마루 높이(세계 z): 땅 덩어리가 없는 물 위 마루도 찾음 — 위에서 쏴서 0.4~2m 사이 가장 높은 면
        if not hasattr(s, "inv"): return None
        z = 500; hs = []
        for _ in range(40):
            ok, loc, *_ = s.o.ray_cast(V((x, y, z)), V((0, 0, -1)))
            if not ok: break
            hs.append(loc.z); z = loc.z - 0.01
        up = [h for h in hs if 0.4 < h < 2.0]
        return max(up) if up else None
    def land(s, x, y):                                 # 세계 좌표 → 땅 높이(세계 z) 또는 None
        if not hasattr(s, "inv"): return None
        p = s.inv @ V((x, y, 0)); h = s.land_local(p.x, p.y)
        return None if h is None else s.z0 + h

부 = Pav(15114611, "부용정", -7.0, +1, 0.4)        # 남쪽 물가, 축대 앞면이 +Y(연못)
애 = Pav(15114670, "애련정", 9.0, -1, 0.4)         # 북쪽 물가, 돌기둥이 -Y(연못)
PAVS = (부, 애)

# ── 땅: 0.4m 칸 그물, 연못 자리는 구멍. 정자 둘레는 스캔 땅 높이에 붙여 까만 옆면을 묻음
def smooth(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def base_z(x, y):
    dp = max(abs(x) - PX, abs(y) - PY, 0)
    hill = 13.0 * smooth((dp - 14) / 70) * (0.7 + 0.5 * noise.noise(V((x / 40, y / 40, 3.1))))      # 둘레 숲 언덕(골짜기 속 연못)
    return 0.45 * noise.noise(V((x / 14, y / 14, 0.7))) * smooth((dp - 2) / 12) + hill
def ground_z(x, y):
    best_w, z = 0.0, base_z(x, y)
    for p in PAVS:
        cx, cy = min(max(x, p.x0 + 0.2), p.x1 - 0.2), min(max(y, p.y0 + 0.2), p.y1 - 0.2)
        d = math.hypot(x - cx, y - cy) if not (p.x0 <= x <= p.x1 and p.y0 <= y <= p.y1) else 0.0
        if d > 9: continue
        h = p.land(cx, cy)
        if h is None: continue
        if d == 0:
            hv = p.land(x, y); zz = min(hv if hv is not None else h, h) - 0.1; w = 2.0
        else:
            w = smooth(1 - d / 9); zz = w * (h + 0.02) + (1 - w) * base_z(x, y)
        if w > best_w: best_w, z = w, zz
    return z
def grid(name, G, S, hole, fn):                    # G: 반 너비, S: 칸, hole: 이 안쪽 칸은 비움(연못 / 가까운 땅)
    n = int(round(2 * G / S)); bm = bmesh.new(); vs = {}
    for i in range(n + 1):
        for j in range(n + 1):
            x, y = -G + i * S, -G + j * S; vs[i, j] = bm.verts.new((x, y, fn(x, y)))
    for i in range(n):
        for j in range(n):
            mx, my = -G + (i + 0.5) * S, -G + (j + 0.5) * S
            if abs(mx) < hole[0] and abs(my) < hole[1]: continue
            bm.faces.new((vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
gnd = grid("땅", 40.0, 0.4, (PX, PY), lambda x, y: ground_z(x, y) if (abs(x) < PX + 10 and abs(y) < PY + 10) else base_z(x, y))   # 가까운 땅: 0.4m 칸
far = grid("먼땅", 240.0, 2.5, (38.75, 38.75), base_z)                                                                       # 먼 언덕: 2.5m 칸 (가까운 땅과 1.25m 겹침)
# 물가 돌 축대(장대석): 연못 둘레 가장자리 꼭짓점 높이에서 물 밑까지
def bank_z(x, y): return ground_z(x, y)
bm = bmesh.new(); ring = []
S = 0.4; k = int(2 * PX / S); l = int(2 * PY / S)
pts = [(-PX + i * S, -PY) for i in range(k)] + [(PX, -PY + j * S) for j in range(l)] + [(PX - i * S, PY) for i in range(k)] + [(-PX, PY - j * S) for j in range(l)]
top = [bm.verts.new((x, y, bank_z(x, y) + 0.01)) for x, y in pts]; bot = [bm.verts.new((x, y, BOT - 0.2)) for x, y in pts]
for i in range(len(pts)): bm.faces.new((top[i], top[(i + 1) % len(pts)], bot[(i + 1) % len(pts)], bot[i]))
me = bpy.data.meshes.new("축대"); bm.to_mesh(me); bm.free(); wall = bpy.data.objects.new("물가축대", me); sc.collection.objects.link(wall)
# 연못 바닥(진흙)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, BOT)); bot_o = bpy.context.object; bot_o.name = "연못바닥"; bot_o.scale = (2 * PX + 2, 2 * PY + 2, 1)
# 물
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, WZ)); water = bpy.context.object; water.name = "연못물"; water.scale = (2 * PX + 1, 2 * PY + 1, 1)
# 가운데 둥근 섬(돌 둘레 + 풀) — 부용지처럼 소나무 한 그루
IS = V((4.0, -1.5)); IR = 3.2; IZ = WZ + 0.55            # 섬 윗면: 물 위 0.55m (부용지 섬처럼 낮게)
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=IR, depth=IZ - BOT, location=(IS.x, IS.y, (IZ + BOT) / 2)); isl = bpy.context.object; isl.name = "섬"

# ── 재질
def mat(name, col, rough=0.8, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    for k_, v in kw.items(): b.inputs[k_].default_value = v
    return m, m.node_tree, b
# 땅: Poly Haven 사진 재질(CC0) — 물가 풀밭 leafy_grass + 숲 바닥 forrest_ground_01, 큰 얼룩과 연못에서 먼 정도로 섞음(되풀이 티를 숨김)
PHT = os.path.join(ROOT, "models", "polyhaven", "_tex")
def get_tex(name, res="2k"):
    d = os.path.join(PHT, name); os.makedirs(d, exist_ok=True); out = {}; f = None
    for k_ in ("Diffuse", "nor_gl", "Rough"):
        p_ = os.path.join(d, f"{k_}_{res}.jpg")
        if not os.path.exists(p_):
            f = f or json.load(urllib.request.urlopen(urllib.request.Request(f"https://api.polyhaven.com/files/{name}", headers={"User-Agent": "asset-fetcher/1.0"})))
            req = urllib.request.Request(f[k_][res]["jpg"]["url"], headers={"User-Agent": "asset-fetcher/1.0"})
            open(p_, "wb").write(urllib.request.urlopen(req).read())
        out[k_] = p_
    return out
gm = bpy.data.materials.new("땅"); gm.use_nodes = True; nt = gm.node_tree; gb = nt.nodes["Principled BSDF"]; gb.inputs["Specular IOR Level"].default_value = 0.3
tc = nt.nodes.new("ShaderNodeTexCoord")
def layer(name, tile):
    t = get_tex(name); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / tile, 1 / tile, 1 / tile); nt.links.new(tc.outputs["Object"], mp.inputs[0])
    ims = {}
    for k_ in ("Diffuse", "nor_gl", "Rough"):
        im = nt.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(t[k_]); nt.links.new(mp.outputs[0], im.inputs[0]); ims[k_] = im
        if k_ != "Diffuse": im.image.colorspace_settings.name = "Non-Color"
    return ims
G1 = layer("leafy_grass", 2.5); G2 = layer("forrest_ground_01", 3.0)
nb = nt.nodes.new("ShaderNodeTexNoise"); nb.inputs["Scale"].default_value = 0.06; nb.inputs["Detail"].default_value = 4; nt.links.new(tc.outputs["Object"], nb.inputs["Vector"])
sel = nt.nodes.new("ShaderNodeMapRange"); sel.inputs["From Min"].default_value = 0.52; sel.inputs["From Max"].default_value = 0.62; nt.links.new(nb.outputs["Fac"], sel.inputs["Value"])
# 언덕 높이(먼 숲)일수록 숲 바닥: z 2m→6m
sz = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sz.inputs[0])
hz = nt.nodes.new("ShaderNodeMapRange"); hz.inputs["From Min"].default_value = 2.0; hz.inputs["From Max"].default_value = 6.0; nt.links.new(sz.outputs[2], hz.inputs["Value"])
fac = nt.nodes.new("ShaderNodeMath"); fac.operation = "MAXIMUM"; fac.use_clamp = True; nt.links.new(sel.outputs[0], fac.inputs[0]); nt.links.new(hz.outputs[0], fac.inputs[1])
def mixc(a_, b_, dt="RGBA"):
    m_ = nt.nodes.new("ShaderNodeMix"); m_.data_type = dt; nt.links.new(fac.outputs[0], m_.inputs["Factor"])
    ia, ib = (6, 7) if dt == "RGBA" else (4, 5) if dt == "VECTOR" else (2, 3)
    nt.links.new(a_, m_.inputs[ia]); nt.links.new(b_, m_.inputs[ib]); return m_.outputs[2 if dt == "RGBA" else 1 if dt == "VECTOR" else 0]
hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 1.1; hs.inputs["Value"].default_value = 0.6   # 햇빛에 모래처럼 바래 보여 짙게
gc = nt.nodes.new("ShaderNodeMix"); gc.data_type = "RGBA"; gc.blend_type = "COLOR"; gc.inputs["Factor"].default_value = float(opt("--풀빛", "0.6"))   # 사진 무늬는 두고 색만 푸르게(멀리서 갈색으로 보였음)
gc.inputs[7].default_value = (0.09, 0.16, 0.035, 1)
nt.links.new(mixc(G1["Diffuse"].outputs["Color"], G2["Diffuse"].outputs["Color"]), gc.inputs[6]); nt.links.new(gc.outputs[2], hs.inputs["Color"]); nt.links.new(hs.outputs[0], gb.inputs["Base Color"])
nt.links.new(mixc(G1["Rough"].outputs["Color"], G2["Rough"].outputs["Color"]), gb.inputs["Roughness"])
nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.8
nt.links.new(mixc(G1["nor_gl"].outputs["Color"], G2["nor_gl"].outputs["Color"]), nm.inputs["Color"]); nt.links.new(nm.outputs[0], gb.inputs["Normal"])
gnd.data.materials.append(gm); far.data.materials.append(gm)
# 장대석 축대: 벽돌 무늬(길이 1.5m·높이 0.45m)를 (x+y, z) 로 — 물 닿는 아래쪽은 젖어 어둡고 푸르스름
sm, nt, sb = mat("장대석", (0.3, 0.29, 0.27), 0.85)
tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sp.inputs[0])
ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "ADD"; nt.links.new(sp.outputs[0], ad.inputs[0]); nt.links.new(sp.outputs[1], ad.inputs[1])
cv = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(ad.outputs[0], cv.inputs[0]); nt.links.new(sp.outputs[2], cv.inputs[1])
br = nt.nodes.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 1.0; br.inputs["Brick Width"].default_value = 1.5; br.inputs["Row Height"].default_value = 0.45
br.inputs["Mortar Size"].default_value = 0.018; br.offset = 0.5
br.inputs["Color1"].default_value = (0.19, 0.185, 0.17, 1); br.inputs["Color2"].default_value = (0.14, 0.14, 0.125, 1); br.inputs["Mortar"].default_value = (0.06, 0.06, 0.055, 1)
nt.links.new(cv.outputs[0], br.inputs["Vector"])
ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 3; ns.inputs["Detail"].default_value = 8; nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
m1 = nt.nodes.new("ShaderNodeMix"); m1.data_type = "RGBA"; m1.blend_type = "MULTIPLY"; m1.inputs["Factor"].default_value = 0.7
nt.links.new(br.outputs["Color"], m1.inputs[6]); nt.links.new(ns.outputs["Color"], m1.inputs[7])
wet = nt.nodes.new("ShaderNodeMapRange"); wet.inputs["From Min"].default_value = WZ + 0.5; wet.inputs["From Max"].default_value = WZ + 0.05; nt.links.new(sp.outputs[2], wet.inputs["Value"])
m2 = nt.nodes.new("ShaderNodeMix"); m2.data_type = "RGBA"; m2.blend_type = "MULTIPLY"; nt.links.new(wet.outputs[0], m2.inputs["Factor"])
m2.inputs[7].default_value = (0.35, 0.42, 0.32, 1); nt.links.new(m1.outputs[2], m2.inputs[6]); nt.links.new(m2.outputs[2], sb.inputs["Base Color"])
bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; nt.links.new(br.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], sb.inputs["Normal"])
wall.data.materials.append(sm); isl.data.materials.append(sm); isl.data.materials.append(gm)
for pl in isl.data.polygons:
    if pl.normal.z > 0.9: pl.material_index = 1
mm, _, _ = mat("진흙", (0.035, 0.04, 0.025), 1.0); bot_o.data.materials.append(mm)
wm, nt, wb = mat("연못물", (0.04, 0.09, 0.06), 0.02, **{"Transmission Weight": 0.8, "IOR": 1.333})
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 5; nz.inputs["Detail"].default_value = 6
tcw = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tcw.outputs["Object"], nz.inputs["Vector"])
bw = nt.nodes.new("ShaderNodeBump"); bw.inputs["Strength"].default_value = 0.05; nt.links.new(nz.outputs["Fac"], bw.inputs["Height"]); nt.links.new(bw.outputs[0], wb.inputs["Normal"])
water.data.materials.append(wm)

# ── 나무: Poly Haven (CC0) — 처음 실행 때 models/polyhaven/<이름>/ 에 1k 로 받음
PH = os.path.join(ROOT, "models", "polyhaven")
_o = urllib.request.build_opener(); _o.addheaders = [("User-Agent", "asset-fetcher/1.0")]; urllib.request.install_opener(_o)
def get_model(name):
    d = os.path.join(PH, name)
    bl = [x for x in os.listdir(d) if x.endswith(".blend")] if os.path.isdir(d) else []
    if not bl:
        b = json.load(urllib.request.urlopen(f"https://api.polyhaven.com/files/{name}"))["blend"]["1k"]["blend"]; os.makedirs(d, exist_ok=True)
        urllib.request.urlretrieve(b["url"], os.path.join(d, os.path.basename(b["url"])))
        for k_, v in b.get("include", {}).items():
            p = os.path.join(d, k_); os.makedirs(os.path.dirname(p), exist_ok=True); urllib.request.urlretrieve(v["url"], p)
        bl = [os.path.basename(b["url"])]
    return os.path.join(d, bl[0])
LIB = bpy.data.collections.new("_부품"); sc.collection.children.link(LIB)
def lib(name):
    c = bpy.data.collections.get("부품_" + name)
    if c: return c
    c = bpy.data.collections.new("부품_" + name); LIB.children.link(c)
    with bpy.data.libraries.load(get_model(name), link=False) as (src, dst): dst.objects = [n_ for n_ in src.objects if n_.endswith("_LOD0")]
    # Poly Haven 나무 파일엔 본체 말고도 잎·가지 조각 견본(옆 5~6m), 거친 판(LOD1), 같은 나무 한 벌(geometry_nodes), 떨기나무 종류 9개가 한 줄로 들어 있음
    #  → 통째로 심으면 나무 옆에 잎 덤불이 떠 보였음(사용자 2026-12-10 '공중에 떠있는 나무 이동해줘') → 꼭짓점이 가장 많은 LOD0 하나만(나무 본체 / 가장 큰 떨기)
    main = max((o for o in dst.objects if o and o.type == "MESH"), key=lambda o: len(o.data.vertices))
    main.parent = None; main.matrix_world = Matrix.Identity(4); c.objects.link(main)
    for o in dst.objects:
        if o and o is not main: bpy.data.objects.remove(o)
    pts = [o.matrix_world @ V(v) for o in c.objects if o.type == "MESH" for v in o.bound_box]
    c.instance_offset = ((min(p.x for p in pts) + max(p.x for p in pts)) / 2, (min(p.y for p in pts) + max(p.y for p in pts)) / 2, min(p.z for p in pts))
    c["높이"] = max(p.z for p in pts) - min(p.z for p in pts)
    return c
TREES = bpy.data.collections.new("나무"); sc.collection.children.link(TREES)
def put(name, x, y, h=None, s=1.0, z=None):
    c = lib(name); e = bpy.data.objects.new(name, None); TREES.objects.link(e); e.instance_type = "COLLECTION"; e.instance_collection = c
    if h: s = h / c["높이"]
    e.location = (x, y, (ground_z(x, y) if z is None else z) - 0.3); e.rotation_euler = (0, 0, rng.uniform(0, 6.28)); e.scale = (s,) * 3; return e
put("island_tree_02", IS.x - 0.4, IS.y + 0.3, h=7.5, z=IZ)          # 소나무(pine_tree_01)는 꼭짓점 1,900만 개라 메모리가 넘쳐 안 씀
put("shrub_01", IS.x + 1.4, IS.y - 1.0, h=1.0, z=IZ)
bx, ax = (부.x0 + 부.x1) / 2, (애.x0 + 애.x1) / 2
shots = {"부용정": ((bx + 2, PY - 1.0, 1.7), (bx, -PY + 1, 2.2), 26),               # 맞은편 물가에서 부용정
         "애련정": ((ax - 2, -PY + 1.0, 1.7), (ax, PY - 1, 2.0), 30),               # 맞은편 물가에서 애련정
         "전경": ((PX + 3, -PY - 4, 4.5), (-4, 3, 0.0), 20),                        # 남동 모서리 높은 곳에서 연못 전체
         "물가": ((bx + 9, -PY + 7, WZ + 0.9), (bx + 1, -PY + 0.5, 0.6), 24),       # 물 위 낮게 — 연꽃 너머 부용정 돌기둥
         "드론": ((-PX - 6, PY + 8, 16), (2, -3, 0), 22)}                          # 북서 하늘에서 내려다봄
CAMXY = [V(p_[:2]) for p_, _, _ in shots.values()]
def clear(x, y, m):                                      # 정자·물가 앞을 비움
    if abs(x) < PX + m and abs(y) < PY + m: return False
    for p in PAVS:
        if p.x0 - m - 2 < x < p.x1 + m + 2 and p.y0 - m - 2 < y < p.y1 + m + 2: return False
    return all((V((x, y)) - c).length > 12 for c in CAMXY)       # 카메라 자리 둘레 12m 는 비움(나무 가지 속에 들어갔음)
NT = int(opt("--나무", "700")); k_ = 0; tries = 0; spots = []
while k_ < NT and tries < 40000:
    tries += 1; x, y = rng.uniform(-150, 150), rng.uniform(-150, 150)
    dp = max(abs(x) - PX, abs(y) - PY, 0)
    gap = 5.5 if dp < 14 else 4.5                       # 물가는 듬성, 언덕은 숲
    if not clear(x, y, 3.5) or dp > 120 or any((V((x, y)) - q).length < gap for q in spots): continue
    spots.append(V((x, y)))
    kind = rng.choice(["island_tree_01", "island_tree_02", "island_tree_03"])
    put(kind, x, y, h=rng.uniform(7, 12)); k_ += 1
NS = int(opt("--떨기", "40")); k_ = 0; tries = 0
while k_ < NS and tries < 5000:
    tries += 1; x, y = rng.uniform(-PX - 12, PX + 12), rng.uniform(-PY - 10, PY + 10)
    if not clear(x, y, 1.2): continue
    put(rng.choice(["shrub_01", "shrub_04"]), x, y, h=rng.uniform(0.8, 1.8)); k_ += 1      # shrub_02·03 은 잎 없는 마른 가지처럼 보여 뺌
LIB.hide_render = False
bpy.context.view_layer.layer_collection.children["_부품"].exclude = True

# ── 연꽃: 블렌더로 직접 만듦(영화당연못.py 와 같은 모양) — 연못 모서리 쪽에 무리, 정자 앞·섬 둘레는 비워 물 반사가 보이게
hold = bpy.data.collections.new("연꽃재료"); sc.collection.children.link(hold)
leafm, nt, b = mat("연잎", (0.06, 0.18, 0.04), 0.75, **{"Specular IOR Level": 0.25})   # 반짝임 줄임(위에서 보면 하얗게 빛났음)
tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
at = nt.nodes.new("ShaderNodeMath"); at.operation = "ARCTAN2"; nt.links.new(sep.outputs[1], at.inputs[0]); nt.links.new(sep.outputs[0], at.inputs[1])
sn = nt.nodes.new("ShaderNodeMath"); sn.operation = "SINE"; mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 22
nt.links.new(at.outputs[0], mul.inputs[0]); nt.links.new(mul.outputs[0], sn.inputs[0])
lv = nt.nodes.new("ShaderNodeMix"); lv.data_type = "RGBA"; lv.inputs["A"].default_value = (0.04, 0.13, 0.03, 1); lv.inputs["B"].default_value = (0.09, 0.22, 0.05, 1)
nt.links.new(sn.outputs[0], lv.inputs["Factor"]); nt.links.new(lv.outputs["Result"], b.inputs["Base Color"])
petm, nt, b = mat("연꽃잎", (0.95, 0.75, 0.80), 0.4, **{"Subsurface Weight": 0.3})
tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sep.inputs[0])
cr2 = nt.nodes.new("ShaderNodeValToRGB"); cr2.color_ramp.elements[0].color = (0.97, 0.90, 0.88, 1); cr2.color_ramp.elements[1].color = (0.85, 0.25, 0.45, 1)
nt.links.new(sep.outputs[2], cr2.inputs[0]); nt.links.new(cr2.outputs[0], b.inputs["Base Color"])
podm, _, _ = mat("연밥", (0.85, 0.72, 0.15), 0.6); stemm, _, _ = mat("연줄기", (0.18, 0.32, 0.10), 0.6)
def new_obj(name, me_, col): o = bpy.data.objects.new(name, me_); col.objects.link(o); return o
def leaf_mesh(r, cup):
    bmx = bmesh.new(); nn = 40; c = bmx.verts.new((0, 0, cup)); rg = []
    for i in range(nn):
        t = 2 * math.pi * i / nn
        rr = r * 0.25 if abs(((t + math.pi) % (2 * math.pi)) - math.pi) < 0.12 else r * (1 + 0.04 * math.sin(7 * t))
        rg.append(bmx.verts.new((rr * math.cos(t), rr * math.sin(t), 0.012 * math.sin(5 * t))))
    for i in range(nn): bmx.faces.new((c, rg[i], rg[(i + 1) % nn]))
    m_ = bpy.data.meshes.new("연잎"); bmx.to_mesh(m_); m_.materials.append(leafm)
    for p in m_.polygons: p.use_smooth = True
    return m_
def stem(col, h, r=0.008):
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=r, depth=h, location=(0, 0, h / 2 - 0.3)); s_ = bpy.context.object
    for c in s_.users_collection: c.objects.unlink(s_)
    col.objects.link(s_); s_.data.materials.append(stemm); return s_
LEAF = []
for i, (r, cup, h) in enumerate(((0.22, 0.01, 0), (0.32, 0.015, 0), (0.42, 0.02, 0), (0.30, 0.08, 0.55), (0.38, 0.10, 0.9))):
    col = bpy.data.collections.new(f"연잎_{i}"); hold.children.link(col)
    o = new_obj("연잎", leaf_mesh(r, cup), col); o.location.z = h + 0.01
    if h: o.rotation_euler = (rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 0); stem(col, h + 0.3)
    LEAF.append(col)
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1); _p = bpy.context.object; PM = _p.data
for v in PM.vertices:
    x, y, z = v.co; v.co = V((x * 0.085, y * 0.02 + 0.035 * (x * x), (z + 1) * 0.10))
bpy.data.objects.remove(_p); PM.materials.append(petm)
for pl in PM.polygons: pl.use_smooth = True
FLOWER = []
for kind in ("꽃", "꽃2", "봉오리"):
    col = bpy.data.collections.new(f"연꽃_{kind}"); hold.children.link(col); H = rng.uniform(0.7, 1.1) if kind != "봉오리" else 0.8
    stem(col, H + 0.3)
    if kind == "봉오리":
        o = new_obj("봉오리", PM, col); o.scale = (0.8, 2.0, 0.9); o.location.z = H; FLOWER.append(col); continue
    for ri, (nn, tilt, sc_) in enumerate(((8, 0.35, 1.0), (10, 0.85 if kind == "꽃" else 0.6, 1.15))):
        for k2 in range(nn):
            t = 2 * math.pi * (k2 + 0.5 * ri) / nn
            o = new_obj("꽃잎", PM, col)
            o.matrix_world = Matrix.Translation((0, 0, H)) @ Matrix.Rotation(t, 4, "Z") @ Matrix.Rotation(tilt, 4, "Y") @ Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Scale(sc_, 4)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.06, depth=0.05, location=(0, 0, H + 0.05)); pd = bpy.context.object
    for c in pd.users_collection: c.objects.unlink(pd)
    col.objects.link(pd); pd.data.materials.append(podm); FLOWER.append(col)
bpy.context.view_layer.layer_collection.children["연꽃재료"].exclude = True
field = bpy.data.collections.new("연꽃밭"); sc.collection.children.link(field)
def lotus_ok(x, y):
    if abs(x) > PX - 0.8 or abs(y) > PY - 0.8: return False
    if (V((x, y)) - IS).length < IR + 2.5: return False
    for p in PAVS:                                     # 정자 앞 물은 비움(반사)
        if p.x0 - 4 < x < p.x1 + 4 and abs(y - (p.y0 + p.y1) / 2) < (p.y1 - p.y0) / 2 + 7: return False
    return (noise.noise(V((x / 6, y / 6, 2.1))) + 1) / 2 > 0.5
def plant(col, x, y, s):
    e = bpy.data.objects.new("연", None); e.instance_type = "COLLECTION"; e.instance_collection = col
    e.location = (x, y, WZ); e.rotation_euler = (0, 0, rng.uniform(0, 6.283)); e.scale = (s, s, s); field.objects.link(e)
NL, NF = int(opt("--잎", "1800")), int(opt("--꽃", "320")); k_ = t_ = 0
while k_ < NL and t_ < 200000:
    t_ += 1; x, y = rng.uniform(-PX, PX), rng.uniform(-PY, PY)
    if lotus_ok(x, y): plant(LEAF[rng.choices(range(5), (4, 4, 3, 2, 1.2))[0]], x, y, rng.uniform(0.8, 1.25)); k_ += 1
k_ = t_ = 0
while k_ < NF and t_ < 200000:
    t_ += 1; x, y = rng.uniform(-PX, PX), rng.uniform(-PY, PY)
    if lotus_ok(x, y): plant(FLOWER[rng.choices(range(3), (3, 2, 2))[0]], x, y, rng.uniform(0.85, 1.15)); k_ += 1

# ── 하늘·해(아침, 해가 남동쪽에서 → 부용정은 등 뒤 해, 애련정 앞면이 밝음) · 물안개(--안개 밀도)
w = bpy.data.worlds.new("하늘"); sc.world = w; w.use_nodes = True; sk = w.node_tree.nodes.new("ShaderNodeTexSky")
try: sk.sky_type = 'NISHITA'
except Exception: pass
SUN_EL, SUN_AZ = float(opt("--해높이", "2" if DAWN else "30")), float(opt("--해방위", "15" if DAWN else "200"))   # 새벽: 동쪽 지평선 바로 위     # 방위: 0 = +X, 90 = +Y (해가 있는 쪽)
sk.sun_elevation = math.radians(SUN_EL); sk.sun_rotation = math.radians(SUN_AZ - 90)
w.node_tree.links.new(sk.outputs[0], w.node_tree.nodes["Background"].inputs[0]); w.node_tree.nodes["Background"].inputs[1].default_value = 0.25
if DAWN:
    for k_, v in (("air_density", 1.6), ("dust_density", 4.0)):
        if hasattr(sk, k_): setattr(sk, k_, v)            # 공기·먼지 많게 → 지평선이 분홍·주황으로 번짐
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.35
sun = bpy.data.objects.new("해", bpy.data.lights.new("해", "SUN")); sc.collection.objects.link(sun); sun.data.energy = 3.0; sun.data.angle = math.radians(1)
if DAWN: sun.data.energy = 1.6; sun.data.color = (1.0, 0.70, 0.45); sun.data.angle = math.radians(3)   # 낮고 따뜻한 해, 그림자 부드럽게
sd = V((math.cos(math.radians(SUN_EL)) * math.cos(math.radians(SUN_AZ)), math.cos(math.radians(SUN_EL)) * math.sin(math.radians(SUN_AZ)), math.sin(math.radians(SUN_EL))))
sun.rotation_euler = (-sd).to_track_quat('-Z', 'Y').to_euler()
# ── 바닥 조명(사용자 2026-12-10 '건물들 아래는 건물벽체를 비추는 바닥조명'): 정자 둘레 축대 위 땅에서 위로 쏘아 기둥·창살·처마 밑을 비춤
#    + 물 쪽은 축대 앞 물 바로 위에서 돌기둥·마루 밑을 올려 비춤. 작은 검은 등기구도 둠. 세기 --바닥조명 W(새벽·저녁 기본 450, 낮 0)
UPW = float(opt("--바닥조명", "2800" if (DAWN or "--저녁" in a) else "0"))
if UPW > 0:
    fixm, _, _ = mat("등기구", (0.02, 0.02, 0.02), 0.4, **{"Metallic": 0.8})
    def uplight(nm, src, aim_, w, ang=70):
        L_ = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "SPOT")); sc.collection.objects.link(L_)
        L_.data.energy = w; L_.data.color = (1.0, 0.74, 0.46); L_.data.spot_size = math.radians(ang); L_.data.spot_blend = 0.6; L_.data.shadow_soft_size = 0.08
        L_.location = src; L_.rotation_euler = (V(aim_) - V(src)).to_track_quat("-Z", "Y").to_euler()
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.09, depth=0.12, location=(src[0], src[1], src[2] - 0.08)); fx = bpy.context.object; fx.name = nm + "_등"; fx.data.materials.append(fixm)
    for p in PAVS:
        cx_ = (p.x0 + p.x1) / 2; land_y = [y_ for y_ in (p.y0 + (p.y1 - p.y0) * i / 40 for i in range(41)) if p.land(cx_, y_) is not None]
        cy_ = (min(land_y) + max(land_y)) / 2 if land_y else (p.y0 + p.y1) / 2; ctr = V((cx_, cy_)); k_ = 0
        for i in range(12):                                # 건물 가운데에서 바깥으로 걸어 나가 마루가 끝나고 축대 위 땅(높이 0.4 아래)이 나오는 곳
            t = 2 * math.pi * i / 12; dv = V((math.cos(t), math.sin(t)))
            for r in [0.5 + 0.2 * j for j in range(40)]:
                q = ctr + dv * r
                if not (p.x0 < q.x < p.x1 and p.y0 < q.y < p.y1): break
                h = p.land(q.x, q.y)
                if h is not None and h < 0.4 and (q - ctr).length > 2.0:
                    q2 = q + dv * 0.5; h2 = p.land(q2.x, q2.y)
                    if h2 is None or h2 > 0.4: break
                    uplight(f"바닥조명_{p.o.name}_{k_}", (q2.x, q2.y, h2 + 0.12), (ctr.x, ctr.y, 3.2), UPW); k_ += 1; break
        for sx in (-0.12, 0.12):                           # 물 쪽: 돌기둥 바로 앞 물 위에서 기둥·마루 밑·처마로
            x_ = cx_ + sx * (p.x1 - p.x0); y_ = p.edge_w + p.face * 3.2
            uplight(f"물조명_{p.o.name}_{sx}", (x_, y_, WZ + 0.15), (x_, p.edge_w + p.face * 1.2, 3.0), UPW * 1.2, 50)
        # 마루 조명(사용자 2026-12-10 '여기부분에도 추가'): 마루 난간 안쪽 바닥에서 위로 — 창살 벽·처마 밑 단청을 비춤
        #   바깥에서 가운데로 걸어 들어오다 마루(땅보다 0.4~2m 높은 바닥)가 처음 나오는 곳 = 난간, 그 0.45m 안쪽에 둠
        MW = float(opt("--마루조명", str(UPW * 0.8))); spots_ = []
        if MW > 0:
            dirs = [V((math.cos(2 * math.pi * k / 16), math.sin(2 * math.pi * k / 16), 0)) for k in range(16)]
            cands = []
            for ix in range(int((p.x1 - p.x0) / 0.5)):
                for iy in range(int((p.y1 - p.y0) / 0.5)):
                    x_, y_ = p.x0 + 0.25 + ix * 0.5, p.y0 + 0.25 + iy * 0.5; h = p.floor(x_, y_)
                    if h is None: continue
                    edge = any(p.floor(x_ + d.x * 0.6, y_ + d.y * 0.6) is None or abs(p.floor(x_ + d.x * 0.6, y_ + d.y * 0.6) - h) > 0.3 for d in dirs[::4])
                    if not edge: continue                  # 난간(마루 끝) 가까운 자리만
                    o_ = V((x_, y_, h + 1.2)); best = None
                    for d in dirs:                        # 가장 가까운 벽(0.5~2.2m)
                        ok, loc, *_ = p.o.ray_cast(o_, d, distance=2.2)
                        if ok and (loc - o_).length > 0.5 and (best is None or (loc - o_).length < (best - o_).length): best = loc
                    if best is not None: cands.append((V((x_, y_)), h, best))
            for q2, h2, wl in cands:
                if all((q2 - o_).length > 1.8 for o_ in spots_):
                    spots_.append(q2); uplight(f"마루조명_{p.o.name}_{len(spots_)}", (q2.x, q2.y, h2 + 0.1), (wl.x, wl.y, h2 + 2.6), MW, 60)
        print(f"  바닥조명 {p.o.name}: 땅 {k_}개 + 물 2개 + 마루 {len(spots_)}개", flush=True)
if FOG > 0:
    FH = 10.0                                              # 안개 상자 높이(물에서)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, WZ - 0.3 + FH / 2)); fb = bpy.context.object; fb.name = "물안개"; fb.scale = (480, 480, FH)
    fm = bpy.data.materials.new("물안개"); fm.use_nodes = True; fn = fm.node_tree; fn.nodes.remove(fn.nodes["Principled BSDF"])
    vol = fn.nodes.new("ShaderNodeVolumePrincipled"); vol.inputs["Color"].default_value = (0.92, 0.94, 0.98, 1); vol.inputs["Anisotropy"].default_value = 0.5   # 해 쪽으로 빛이 번짐
    tcf = fn.nodes.new("ShaderNodeTexCoord"); spf = fn.nodes.new("ShaderNodeSeparateXYZ"); fn.links.new(tcf.outputs["Object"], spf.inputs[0])
    # 높이: 상자 아래(-0.5) = 물 → 위(0.5). 물 위 1.5m 까지 짙고 그 위로 옅어지지만 엷은 안개는 남음(먼 숲이 뿌옇게)
    hgt = fn.nodes.new("ShaderNodeMapRange"); hgt.inputs["From Min"].default_value = -0.45; hgt.inputs["From Max"].default_value = -0.1
    hgt.inputs["To Min"].default_value = 1.0; hgt.inputs["To Max"].default_value = 0.18; fn.links.new(spf.outputs[2], hgt.inputs["Value"])
    nzf = fn.nodes.new("ShaderNodeTexNoise"); nzf.inputs["Scale"].default_value = 40; nzf.inputs["Detail"].default_value = 3
    mpf = fn.nodes.new("ShaderNodeMapping"); mpf.inputs["Scale"].default_value = (1, 1, 0.3); fn.links.new(tcf.outputs["Object"], mpf.inputs[0]); fn.links.new(mpf.outputs[0], nzf.inputs["Vector"])
    wisp = fn.nodes.new("ShaderNodeMapRange"); wisp.inputs["From Min"].default_value = 0.35; wisp.inputs["From Max"].default_value = 0.7; wisp.inputs["To Min"].default_value = 0.35; fn.links.new(nzf.outputs["Fac"], wisp.inputs["Value"])
    m1f = fn.nodes.new("ShaderNodeMath"); m1f.operation = "MULTIPLY"; fn.links.new(hgt.outputs[0], m1f.inputs[0]); fn.links.new(wisp.outputs[0], m1f.inputs[1])
    m2f = fn.nodes.new("ShaderNodeMath"); m2f.operation = "MULTIPLY"; m2f.inputs[1].default_value = FOG; fn.links.new(m1f.outputs[0], m2f.inputs[0]); fn.links.new(m2f.outputs[0], vol.inputs["Density"])
    fn.links.new(vol.outputs[0], fn.nodes["Material Output"].inputs["Volume"]); fb.data.materials.append(fm)
    sc.cycles.volume_step_rate = 2.0; sc.cycles.volume_max_steps = 256
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = 0.2 if DAWN else -0.3
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(opt("--샘플", "32")); sc.cycles.use_denoising = True
RW, RH = (int(v) for v in opt("--크기", "960x540").split("x")); sc.render.resolution_x, sc.render.resolution_y = RW, RH
cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam); sc.camera = cam
def aim(p, t, l): cam.location = p; cam.data.lens = l; cam.rotation_euler = (V(t) - V(p)).to_track_quat('-Z', 'Y').to_euler()
if SAVE:
    aim(*shots["전경"])
    TR = float(opt("--나무면", "0.25"))                  # 나무 꼭짓점 120~230만 개 → 저장할 땐 면을 줄임(파일 50MB 아래로)
    for c in LIB.children:
        for o in c.objects:
            if o.type == "MESH" and len(o.data.polygons) > 20000:
                bpy.context.view_layer.objects.active = None
                dm = o.modifiers.new("줄임", "DECIMATE"); dm.ratio = TR
                with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier="줄임")
    os.makedirs(os.path.dirname(LIGHT), exist_ok=True)
    for im in bpy.data.images:
        if im.source == 'FILE' and im.size[0] > 0:
            top = 2048 if any(k_ in im.filepath for k_ in ('국가유산',)) else 1024      # 정자 2048, 나무·풀 1024
            if max(im.size) > top: im.scale(top, top)
            im.filepath_raw = os.path.join("/tmp", im.name + ".jpg"); im.file_format = 'JPEG'; im.save(); im.pack()
    bpy.ops.wm.save_as_mainfile(filepath=LIGHT, compress=True)
    if os.path.exists(LIGHT + "1"): os.remove(LIGHT + "1")
    print("저장:", LIGHT, round(os.path.getsize(LIGHT) / 1e6, 1), "MB")
else:
    want = opt("--샷", ",".join(shots)).split(",")
    for nm in want:
        aim(*shots[nm]); sc.render.filepath = f"{a[0]}_{nm}.png"; bpy.ops.render.render(write_still=True); print("찍음", nm, flush=True)
