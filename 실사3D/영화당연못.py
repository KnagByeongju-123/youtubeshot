# -*- coding: utf-8 -*-
"""영화당 둘레를 연못·연꽃밭으로 (사용자 2026-12-09 '주변은 연못 연꽃밭으로' — 꽃밭 대신)
무대: 실사3D/영화당/영화당_무대_가벼움.blend (깃에 있음, 마당 높이 0·건물 가운데 원점·정면 -Y)
· 물: 마당 높이보다 --물높이(기본 -0.35m) 아래 넓은 물판(잔물결 결, 맑은 녹색 물), 바닥 판은 물 밑 진흙으로 내림 → 기단 아래 스캔 땅 덩어리가 물가 둑처럼 보임
· 앞 돌길: 정면 계단에서 -Y 로 폭 3m 돌다리 길(연주자 자리) — 연꽃은 길·건물 둘레 1.5m 는 비움
· 연꽃: 블렌더로 직접 만듦(오픈 자료 아님 → 조건 없음) — 연잎(물에 뜬 것 3크기 + 줄기 위로 솟은 것 2), 활짝 핀 꽃(분홍 꽃잎 두 겹 + 노란 연밥), 꽃봉오리
   노이즈로 무리 지어 심음(빈 물도 군데군데)
쓰는 법: .bpy_venv/bin/python -I 실사3D/영화당연못.py -- <결과 앞이름 | 저장> [--잎 7000] [--꽃 1400] [--반지름 40] [--물높이 -0.35]
  저장 → models/영화당/영화당_연못.blend
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector as V, noise, Matrix
a = sys.argv[sys.argv.index("--")+1:]; out = a[0]
def opt(k, d): return a[a.index(k)+1] if k in a else d
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "실사3D", "영화당", "영화당_무대_가벼움.blend")); sc = bpy.context.scene
B = [o for o in sc.objects if o.name.startswith("영화당_")][0]
bb = [B.matrix_world @ V(c) for c in B.bound_box]; BX = max(abs(p.x) for p in bb); BY = max(abs(p.y) for p in bb)
WZ = float(opt("--물높이", "-0.35")); R = float(opt("--반지름", "40")); rng = random.Random(11)
def mat(name, col, rough=0.5, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    for k, v in kw.items(): b.inputs[k].default_value = v
    return m, m.node_tree, b
# ── 하늘: 뭉게구름 있는 파란 하늘 (사용자 2026-12-09) — Poly Haven kloofendal_48d_partly_cloudy_puresky (CC0), 해 조명도 이 사진의 해가 줌
HDR = os.path.join(ROOT, "models", "polyhaven", "hdri", "kloofendal_48d_partly_cloudy_puresky.hdr")
if not os.path.exists(HDR):
    import subprocess; os.makedirs(os.path.dirname(HDR), exist_ok=True)
    subprocess.run(["curl", "-sL", "--retry", "3", "-o", HDR, "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/kloofendal_48d_partly_cloudy_puresky_4k.hdr"], check=True)
wd = bpy.data.worlds.new("뭉게구름하늘"); sc.world = wd; wd.use_nodes = True; wn = wd.node_tree; bgn = wn.nodes["Background"]
et = wn.nodes.new("ShaderNodeTexEnvironment"); et.image = bpy.data.images.load(HDR)
# 하늘 돌림 250°: 하늘 사진의 해(높이 48°)가 건물 정면 쪽 앞 왼쪽(-Y, 조금 -X)에서 비춤 → 건물 정면·연주자 얼굴이 밝음(사용자 2026-12-09 '건물은 역광인데 정면 쪽으로 빛이 쏘여야')
mp = wn.nodes.new("ShaderNodeMapping"); tco = wn.nodes.new("ShaderNodeTexCoord"); mp.inputs["Rotation"].default_value[2] = math.radians(float(opt("--하늘돌림", "250")))
wn.links.new(tco.outputs["Generated"], mp.inputs[0]); wn.links.new(mp.outputs[0], et.inputs[0]); wn.links.new(et.outputs[0], bgn.inputs[0]); bgn.inputs[1].default_value = float(opt("--하늘밝기", "1.0"))
if "해" in sc.objects: sc.objects["해"].data.energy = float(opt("--해", "0.0"))
# ── 바닥 판 → 물 밑 진흙
g = sc.objects["Plane"]; g.location.z = WZ - 1.2
gm = g.data.materials[0]; cr = next(n for n in gm.node_tree.nodes if n.type == "VALTORGB")
cr.color_ramp.elements[0].color = (0.03, 0.035, 0.02, 1); cr.color_ramp.elements[1].color = (0.07, 0.07, 0.04, 1)
# ── 물
bpy.ops.mesh.primitive_plane_add(size=2 * R + 60, location=(0, 0, WZ)); W = bpy.context.object; W.name = "연못물"
wm, nt, b = mat("연못물", (0.02, 0.05, 0.035), 0.03, **{"Transmission Weight": 0.85, "IOR": 1.333})
b.inputs["Base Color"].default_value = (0.05, 0.12, 0.08, 1)
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6; nz.inputs["Detail"].default_value = 6
bm_ = nt.nodes.new("ShaderNodeBump"); bm_.inputs["Strength"].default_value = 0.08; nt.links.new(nz.outputs["Fac"], bm_.inputs["Height"]); nt.links.new(bm_.outputs[0], b.inputs["Normal"])
W.data.materials.append(wm)
# ── 앞 돌길
L0 = BY - 0.2; PL = R - L0
bpy.ops.mesh.primitive_cube_add(location=(0, -(L0 + PL / 2), -0.6)); P = bpy.context.object; P.name = "돌길"; P.scale = (1.5, PL / 2, 0.6); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
pm, nt, b = mat("돌길", (0.42, 0.40, 0.36), 0.75)
# 자연석 돌바닥(사용자 2026-12-09 '돌길은 산미겔 바닥처럼 자연석 느낌'): San Miguel(McGuire Archive, 비상업용) 안뜰 바닥 그림 piso_patio_exterior
#   + 높낮이 그림으로 돌 울퉁불퉁 · 한 장 = --돌크기 1.2m 를 되풀이하되 큰 얼룩으로 되풀이 티를 숨김. 저장할 때 그림을 .blend 안에 넣음(pack)
SMT = os.path.join(ROOT, "models", "sanmiguel", "src", "textures")
tc = nt.nodes.new("ShaderNodeTexCoord"); mp_ = nt.nodes.new("ShaderNodeMapping"); nt.links.new(tc.outputs["Object"], mp_.inputs[0])
ts = float(opt("--돌크기", "1.2")); mp_.inputs["Scale"].default_value = (1 / ts, 1 / ts, 1)
ci = nt.nodes.new("ShaderNodeTexImage"); ci.image = bpy.data.images.load(os.path.join(SMT, "piso_patio_exterior.png")); nt.links.new(mp_.outputs[0], ci.inputs[0])
di = nt.nodes.new("ShaderNodeTexImage"); di.image = bpy.data.images.load(os.path.join(SMT, "piso_patio_exterior_displace_inv.png")); di.image.colorspace_settings.name = "Non-Color"; nt.links.new(mp_.outputs[0], di.inputs[0])
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 3; nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
nr = nt.nodes.new("ShaderNodeMapRange"); nr.inputs[3].default_value = 0.72; nr.inputs[4].default_value = 1.08; nt.links.new(nz.outputs["Fac"], nr.inputs[0])
cm_ = nt.nodes.new("ShaderNodeMix"); cm_.data_type = "RGBA"; cm_.blend_type = "MULTIPLY"; cm_.inputs["Factor"].default_value = 1.0
nt.links.new(ci.outputs["Color"], cm_.inputs["A"]); cv_ = nt.nodes.new("ShaderNodeCombineXYZ")
for k in range(3): nt.links.new(nr.outputs[0], cv_.inputs[k])
nt.links.new(cv_.outputs[0], cm_.inputs["B"]); nt.links.new(cm_.outputs["Result"], b.inputs["Base Color"])
bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.9; bp.inputs["Distance"].default_value = 0.02
nt.links.new(di.outputs["Color"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
P.data.materials.append(pm)
# ── 연꽃 재료(모음)
hold = bpy.data.collections.new("연꽃재료"); sc.collection.children.link(hold); hold.hide_render = True; hold.hide_viewport = True
leafm, nt, b = mat("연잎", (0.06, 0.18, 0.04), 0.5)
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
def new_obj(name, me, col):
    o = bpy.data.objects.new(name, me); col.objects.link(o); return o
def leaf_mesh(r, cup):
    bmx = bmesh.new(); n = 40; c = bmx.verts.new((0, 0, cup))
    ring = []
    for i in range(n):
        t = 2 * math.pi * i / n
        if abs(((t + math.pi) % (2 * math.pi)) - math.pi) < 0.12: rr = r * 0.25      # 잎 한쪽 갈라진 홈
        else: rr = r * (1 + 0.04 * math.sin(7 * t))
        ring.append(bmx.verts.new((rr * math.cos(t), rr * math.sin(t), 0.012 * math.sin(5 * t))))
    for i in range(n): bmx.faces.new((c, ring[i], ring[(i + 1) % n]))
    me = bpy.data.meshes.new("연잎"); bmx.to_mesh(me); me.materials.append(leafm)
    for p in me.polygons: p.use_smooth = True
    return me
def stem(col, h, r=0.008):
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=r, depth=h, location=(0, 0, h / 2 - 0.3)); s = bpy.context.object
    for c in s.users_collection: c.objects.unlink(s)
    col.objects.link(s); s.data.materials.append(stemm); return s
LEAF = []
for i, (r, cup, h) in enumerate(((0.22, 0.01, 0), (0.32, 0.015, 0), (0.42, 0.02, 0), (0.30, 0.08, 0.55), (0.38, 0.10, 0.9))):
    col = bpy.data.collections.new(f"연잎_{i}"); hold.children.link(col)
    o = new_obj("연잎", leaf_mesh(r, cup), col); o.location.z = h + 0.01
    if h: o.rotation_euler = (rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 0); stem(col, h + 0.3)
    LEAF.append(col)
def petal_mesh():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1); p = bpy.context.object
    me = p.data
    for v in me.vertices:
        x, y, z = v.co; v.co = V((x * 0.085, y * 0.02 + 0.035 * (x * x), (z + 1) * 0.10))
    bpy.data.objects.remove(p); me.materials.append(petm)
    for pl in me.polygons: pl.use_smooth = True
    return me
PM = petal_mesh(); FLOWER = []
for kind in ("꽃", "꽃2", "봉오리"):
    col = bpy.data.collections.new(f"연꽃_{kind}"); hold.children.link(col); H = rng.uniform(0.7, 1.1) if kind != "봉오리" else 0.8
    stem(col, H + 0.3)
    if kind == "봉오리":
        o = new_obj("봉오리", PM, col); o.scale = (0.8, 2.0, 0.9); o.location.z = H; continue
    for ring, (nn, tilt, sc_) in enumerate(((8, 0.35, 1.0), (10, 0.85 if kind == "꽃" else 0.6, 1.15))):
        for k in range(nn):
            t = 2 * math.pi * (k + 0.5 * ring) / nn
            o = new_obj("꽃잎", PM, col); o.scale = (sc_, sc_, sc_); o.location = (0, 0, H)
            o.rotation_euler = (0, 0, 0); o.matrix_world = Matrix.Translation((0, 0, H)) @ Matrix.Rotation(t, 4, "Z") @ Matrix.Rotation(tilt, 4, "Y") @ Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Scale(sc_, 4)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.06, depth=0.05, location=(0, 0, H + 0.05)); pd = bpy.context.object
    for c in pd.users_collection: c.objects.unlink(pd)
    col.objects.link(pd); pd.data.materials.append(podm); FLOWER.append(col)
FLOWER.append(bpy.data.collections[f"연꽃_봉오리"])
# ── 심기
field = bpy.data.collections.new("연꽃밭"); sc.collection.children.link(field)
def free(x, y, m):
    if x * x + y * y > R * R: return False
    if abs(x) < BX + m and abs(y) < BY + m: return False
    if abs(x) < 1.5 + m and y < 0: return False
    return True
def dens(x, y): return (noise.noise(V((x / 7, y / 7, 1.3))) + 1) / 2
def put(col, x, y, s, rz=None):
    e = bpy.data.objects.new("연", None); e.instance_type = "COLLECTION"; e.instance_collection = col
    e.location = (x, y, WZ); e.rotation_euler = (0, 0, rng.uniform(0, 6.283) if rz is None else rz); e.scale = (s, s, s); field.objects.link(e)
NL, NF = int(opt("--잎", "7000")), int(opt("--꽃", "1400")); n = 0
while n < NL:
    x, y = rng.uniform(-R, R), rng.uniform(-R, R)
    if not free(x, y, 1.2) or rng.random() > dens(x, y) ** 1.5: continue
    put(LEAF[rng.choices(range(5), (4, 4, 3, 2, 1.2))[0]], x, y, rng.uniform(0.8, 1.25)); n += 1
n = 0
while n < NF:
    x, y = rng.uniform(-R, R), rng.uniform(-R, R)
    if not free(x, y, 1.6) or rng.random() > dens(x, y) ** 1.2: continue
    put(FLOWER[rng.choices(range(3), (3, 2, 2))[0]], x, y, rng.uniform(0.85, 1.15)); n += 1
    if n == 1: F1 = V((x, y, WZ))
print("심음 연잎", NL, "꽃", NF, flush=True)
# ── 건물 정면 올림 조명(사용자 2026-12-09 '해당 포인트에 측면 상방향으로 조명'): 높은 마당(1.5m) 양쪽 앞 모서리에서 따뜻한 스포트가
#    안쪽·위로 건물 정면(기둥·창살·처마 밑)을 비춤 → 해가 못 닿는 처마 그늘이 밝아짐. 세기 --올림빛 W (0 = 끔), 마당 높이에 묻히지 않게 바닥 위 0.3m
UPW = float(opt("--올림빛", "2500"))
if UPW > 0:
    for nm, src, aim in (("올림빛L", (-7.6, -4.0, 1.85), (-1.5, -0.5, 4.6)), ("올림빛R", (8.4, -4.0, 1.85), (2.3, -0.5, 4.6)), ("올림빛C", (0.4, -4.7, 1.8), (0.4, -0.5, 5.0))):   # C = 가운데(사용자 '중앙에도 추가'): 가운데 계단 위에서 정면 가운데·현판
        L_ = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "SPOT")); L_.data.energy = UPW; L_.data.color = (1.0, 0.78, 0.55)
        L_.data.spot_size = math.radians(55); L_.data.spot_blend = 0.7; L_.data.shadow_soft_size = 0.25
        L_.location = src; L_.rotation_euler = (V(aim) - V(src)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(L_)
# 연주자 자리(바이올린_오르빗샷 --무대 영화당 이 원점으로 옮김): 기본 '계단위' = 가운데 계단 맨 위(2.32m), '마루' = 가운데 문 앞 툇마루(2.79m),
#   '돌길' = 돌길 위 계단 앞 3.5m(예전)
if opt("--자리", "계단위") == "계단위": wd["인물"] = (-0.5, -2.9, 2.32)        # 기본: 가운데 계단 맨 위, 난간 틈 앞(사용자 2026-12-09 배치샷 보고 '이걸로')
elif opt("--자리", "계단위") == "마루": wd["인물"] = (0.4, -1.1, 2.79)
else: wd["인물"] = (0.0, -(L0 + float(opt("--인물거리", "3.5"))), 0.0)
wd["인물y"] = wd["인물"][1]
if out == "저장":
    f = os.path.join(ROOT, "models", "영화당", "영화당_연못.blend"); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=f, compress=True); print("저장", f); sys.exit(0)
sc.cycles.samples = 48; sc.render.resolution_x, sc.render.resolution_y = 1280, 720
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
for name, loc, tgt, lens in (("정면", (0, -32, 1.6), (0, 0, 3.5), 28), ("비스듬", (-20, -22, 1.4), (0, 0, 3.0), 28), ("연꽃사이", (-6, -15, 0.5), (-1, -9, 2.6), 24), ("꽃가까이", tuple(F1 + V((1.6, -1.6, 1.1))), tuple(F1 + V((0, 0, 0.8))), 50), ("돌길", (0.6, -(L0 + 9), 1.5), (0, -(L0 + 2), 0.4), 35)):
    if opt("--보기", "") and name not in opt("--보기", "").split(","): continue
    cam.location = loc; cam.data.lens = lens; cam.rotation_euler = (V(tgt) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f"{out}_{name}.png"; bpy.ops.render.render(write_still=True); print("완성", name, flush=True)
