# -*- coding: utf-8 -*-
"""창덕궁 인정전 앞마당 무대 — 인정전 동행각 + 서행각이 박석 마당을 사이에 두고 마주 봄 (사용자 2026-12-10 '인정전 양쪽 행각으로 무대 만들어줘')
자료: 국가유산청 실측모델링 (공공데이터포털 15114636 동행각 · 15114639 서행각, 공공누리 제1유형 = 출처 표시하면 수익 영상 가능)
      설명란: "무대: 창덕궁 인정전·인정문·동행각·서행각 실측모델 (국가유산청, 공공누리 제1유형)"
      받기: python3 실사3D/국가유산_받기.py 15114636 15114639 15114624 15114623  (models/국가유산/ 에, 깃에 안 올림)
배치: 건물 모습은 실측 그대로. 두 행각 사이 거리(마당 폭 W, 기본 56m)와 인정전·인정문 자리(마당 길이 72m)는 실제 배치를 잰 것이 아니라 영상용
      양 끝: 인정전(15114624, 동쪽 +X, 월대·계단이 마당 쪽) · 인정문(15114623, 서쪽 -X, 안쪽이 마당 쪽)
      동행각은 -Y 쪽이 열린 회랑 → 북쪽(+Y)에 두고 회랑이 남쪽(마당)을 봄, 서행각은 +Y 쪽이 열린 회랑 → 남쪽(-Y)에 둠
      마당 = 박석(넓적한 화강암 판돌, 보로노이 무늬) + 가운데 어도(조금 높은 길, x 방향)
좌표: 마당 높이 0, 마당 가운데 = 원점, 회랑은 x 방향으로 길게. 인물 자리 예: (0, 0, 0) 어도 위, 회랑 앞 (0, ±(W/2-3), 0)
쓰는 법:
  .bpy_venv/bin/python -I 실사3D/인정전마당.py -- <결과 앞이름> [--폭 44]   → _전경·_회랑·_마당·_회랑안.png (960×540)
  .bpy_venv/bin/python -I 실사3D/인정전마당.py -- 저장                    → 실사3D/인정전마당/인정전마당_가벼움.blend (면 절반·텍스처 4096, 깃에 있음)
"""
import bpy, sys, math, os, glob, statistics
from mathutils import Vector as V
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["시험"]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = float(a[a.index("--폭") + 1]) if "--폭" in a else 56.0
X_MUN, X_JEON = -40.0, 32.0     # 인정문 안쪽 끝 · 인정전 월대 앞 끝 (마당 길이 72m, 영상용)
LIGHT = os.path.join(ROOT, "실사3D", "인정전마당", "인정전마당_가벼움.blend")
SAVE = "저장" in a

def find_obj(no):
    fs = [p for p in glob.glob(os.path.join(ROOT, "models", "국가유산", f"{no}_*", "**", "*"), recursive=True) if p.lower().endswith(".obj")]
    if not fs: raise SystemExit(f"자료 없음 → python3 실사3D/국가유산_받기.py {no}")
    obj = sorted(fs, key=lambda p: "저용량" not in p)[0]; d = os.path.dirname(obj)
    for f in os.listdir(d):                       # MTL·JPG 대소문자 링크
        stem, ext = os.path.splitext(f)
        for nm in (f.lower(), stem + ext.lower(), stem + ext.upper()):
            p2 = os.path.join(d, nm)
            if nm != f and not os.path.exists(p2): os.symlink(f, p2)
    return obj

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def bring(no, name, rotz, cy=None, xedge=None, ratio=0.5):
    bpy.ops.wm.obj_import(filepath=find_obj(no), forward_axis='NEGATIVE_Z', up_axis='Y')
    o = bpy.context.selected_objects[0]; o.name = name
    o.rotation_euler.z = math.radians(rotz); bpy.ops.object.transform_apply(rotation=True)
    bb = [o.matrix_world @ V(c) for c in o.bound_box]
    x0, x1 = min(v.x for v in bb), max(v.x for v in bb); y0, y1 = min(v.y for v in bb), max(v.y for v in bb)
    dg = bpy.context.evaluated_depsgraph_get(); hits = []
    for i in range(1, 16):                       # 둘레 땅 높이 가운데값 = 마당 0
        t = i / 16
        for p in ((x0 + (x1 - x0) * t, y0 + 0.2), (x0 + (x1 - x0) * t, y1 - 0.2), (x0 + 0.2, y0 + (y1 - y0) * t), (x1 - 0.2, y0 + (y1 - y0) * t)):
            ok, loc, *_ = sc.ray_cast(dg, V((p[0], p[1], 500)), V((0, 0, -1)))
            if ok: hits.append(loc.z)
    gz = statistics.median(hits)
    # 회랑(열린 쪽) 가장자리를 마당 쪽 cy 에 맞춤: cy>0 이면 건물 -Y 가장자리를 cy 에
    if cy is not None:
        edge = y0 if cy > 0 else y1
        o.location = V((-(x0 + x1) / 2, cy - edge, -gz))
    else:                                         # 양 끝 건물: 마당 쪽 가장자리를 xedge 에, 가운데 y=0
        edge = x0 if xedge > 0 else x1
        o.location = V((xedge - edge, -(y0 + y1) / 2, -gz))
    bpy.ops.object.transform_apply(location=True)
    for m in o.data.materials:
        if m and m.use_nodes and m.node_tree.nodes.get("Principled BSDF"):
            m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
            m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.3
    if SAVE:
        d = o.modifiers.new("줄임", "DECIMATE"); d.ratio = ratio
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="줄임")
    print(f"  {name}: {x1-x0:.0f}×{y1-y0:.0f}m, 땅 {gz:.2f} → 0", flush=True)
    return o

동 = bring(15114636, "인정전_동행각", 0, W / 2)
서 = bring(15114639, "인정전_서행각", 0, -W / 2)
# 양 끝: 둘 다 정면(현판·계단)이 -Y 라 -90° 돌려 정면이 마당 쪽(인정문은 안쪽 +Y 가 +X)
전 = bring(15114624, "인정전", -90, xedge=X_JEON, ratio=0.2)      # 멀리 보임 → 면 20% (파일 50MB 아래로)
문 = bring(15114623, "인정문", -90, xedge=X_MUN, ratio=0.3)

# ── 박석 마당: 보로노이로 판돌, 틈은 어둡게, 돌마다 밝기 조금씩
bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0)); g = bpy.context.object; g.name = "박석마당"
gm = bpy.data.materials.new("박석"); gm.use_nodes = True; nt = gm.node_tree; gb = nt.nodes["Principled BSDF"]
tc = nt.nodes.new("ShaderNodeTexCoord")
vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 1.6; nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
ve = nt.nodes.new("ShaderNodeTexVoronoi"); ve.feature = "DISTANCE_TO_EDGE"; ve.inputs["Scale"].default_value = 1.6; nt.links.new(tc.outputs["Object"], ve.inputs["Vector"])
gap = nt.nodes.new("ShaderNodeMapRange"); gap.inputs["From Min"].default_value = 0.0; gap.inputs["From Max"].default_value = 0.05
nt.links.new(ve.outputs["Distance"], gap.inputs["Value"])
cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.085, 0.08, 0.072, 1); cr.color_ramp.elements[1].color = (0.16, 0.15, 0.135, 1)
nt.links.new(vo.outputs["Color"], cr.inputs[0])
ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 6; ns.inputs["Detail"].default_value = 8; nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 0.35
nt.links.new(cr.outputs[0], mx.inputs[6]); nt.links.new(ns.outputs["Color"], mx.inputs[7])
dark = nt.nodes.new("ShaderNodeMix"); dark.data_type = "RGBA"
nt.links.new(gap.outputs[0], dark.inputs["Factor"]); dark.inputs[6].default_value = (0.02, 0.02, 0.018, 1); nt.links.new(mx.outputs[2], dark.inputs[7])
nt.links.new(dark.outputs[2], gb.inputs["Base Color"]); gb.inputs["Roughness"].default_value = 0.9
bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.4; nt.links.new(gap.outputs[0], bump.inputs["Height"]); nt.links.new(bump.outputs[0], gb.inputs["Normal"])
g.data.materials.append(gm)
# 어도(가운데 조금 높은 돌길, x 방향)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.06)); ad = bpy.context.object; ad.name = "어도"
ad.scale = (400, 4.0, 0.12); bpy.ops.object.transform_apply(scale=True)
am = bpy.data.materials.new("어도"); am.use_nodes = True; an = am.node_tree; ab = an.nodes["Principled BSDF"]
at = an.nodes.new("ShaderNodeTexBrick"); at.inputs["Scale"].default_value = 1.2; at.inputs["Color1"].default_value = (0.15, 0.14, 0.125, 1)
at.inputs["Color2"].default_value = (0.11, 0.105, 0.095, 1); at.inputs["Mortar"].default_value = (0.03, 0.03, 0.027, 1); at.inputs["Mortar Size"].default_value = 0.015
atc = an.nodes.new("ShaderNodeTexCoord"); an.links.new(atc.outputs["Object"], at.inputs["Vector"])
an.links.new(at.outputs["Color"], ab.inputs["Base Color"]); ab.inputs["Roughness"].default_value = 0.9
ad.data.materials.append(am)

# ── 하늘·해(아침, 회랑 기둥 그림자가 마당에 길게)
w = bpy.data.worlds.new("하늘"); sc.world = w; w.use_nodes = True; sk = w.node_tree.nodes.new("ShaderNodeTexSky")
try: sk.sky_type = 'NISHITA'
except Exception: pass
sk.sun_elevation = math.radians(28); sk.sun_rotation = math.radians(150)
w.node_tree.links.new(sk.outputs[0], w.node_tree.nodes["Background"].inputs[0]); w.node_tree.nodes["Background"].inputs[1].default_value = 0.25
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(62), 0, math.radians(240))); s = bpy.context.object; s.name = "해"; s.data.energy = 3.0; s.data.angle = math.radians(1)
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = -0.3
sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 960, 540
cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam); sc.camera = cam
def aim(p, t, l): cam.location = p; cam.data.lens = l; cam.rotation_euler = (V(t) - V(p)).to_track_quat('-Z', 'Y').to_euler()

h = W / 2
shots = {"전경": ((X_MUN + 6, -1.5, 1.7), (X_JEON, 0, 6.0), 20),        # 인정문 안에서 어도 따라 인정전
         "돌아봄": ((X_JEON - 6, 2.0, 2.0), (X_MUN, 0, 4.0), 22),          # 인정전 앞에서 인정문 쪽
         "회랑": ((-16, h - 5, 1.6), (14, h + 1, 2.6), 24),           # 동행각 회랑을 따라
         "마당": ((-10, -h + 6, 1.6), (12, h, 5.0), 20),                 # 서행각 앞에서 맞은편 동행각을 봄
         "회랑안": ((-10, h + 2.0, 1.6), (12, h + 1.5, 2.4), 18)}      # 회랑 기둥 사이 안쪽
if SAVE:
    aim(*shots["전경"])
    os.makedirs(os.path.dirname(LIGHT), exist_ok=True)
    작게 = {n.image.name for o in (전, 문) for m in o.data.materials if m and m.use_nodes for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image}
    for im in bpy.data.images:
        if im.source == 'FILE':
            top = 2048 if im.name in 작게 else 4096      # 인정전·인정문은 멀리 보임 → 2048 (파일 50MB 아래로)
            if max(im.size) > top: im.scale(top, top)
            im.filepath_raw = os.path.join("/tmp", im.name + ".jpg"); im.file_format = 'JPEG'; im.save(); im.pack()
    bpy.ops.wm.save_as_mainfile(filepath=LIGHT, compress=True)
    if os.path.exists(LIGHT + "1"): os.remove(LIGHT + "1")
    print("저장:", LIGHT, round(os.path.getsize(LIGHT) / 1e6, 1), "MB")
else:
    for n, (p, t, l) in shots.items():
        aim(p, t, l); sc.render.filepath = f"{a[0]}_{n}.png"; bpy.ops.render.render(write_still=True); print("찍음", n, flush=True)
