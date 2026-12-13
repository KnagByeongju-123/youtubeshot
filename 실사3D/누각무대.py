# -*- coding: utf-8 -*-
"""정자·누각 무대 — 국가유산청 실측모델 하나를 로우폴리 블렌드로 깃에 저장 (사용자 2026-12-13 '다른 정자 배경을 찾아봐줘' → '취한정으로 배치, 메인에 로우폴리로 저장' → '4개 누각은 로우폴리로 메인에 저장')
누각: 취한정 15114647 · 청의정 15114645 · 천석정 15114644 (창덕궁 후원) · 안향정 15115309 (사직단) — 국가유산청 실측모델링, 공공누리 제1유형(출처 표시하면 수익 영상 가능)
      설명란: "무대: 창덕궁 취한정 실측모델 (국가유산청, 공공누리 제1유형)" 처럼 그 누각 이름으로
      받기: python3 실사3D/국가유산_받기.py <번호>   (원본 OBJ 는 깃에 안 올림, 이 파일이 만든 가벼운 .blend 만 깃에 — 실사3D/누각/<이름>_가벼움.blend)
알아 둔 것: MTL 이름이 대문자(.MTL·.JPG)라 OBJ 가져오기가 그림을 못 찾음 → 그림을 직접 붙임. 스캔 아래 기단(돌 축대)이 붙어 있음 → 축대 앞 땅을 0 으로
좌표: 땅 높이 0, 정자 가운데 (0,0). 마루 높이는 저장 때 잼(출력, 블렌드 장면 속성 '마루높이'). 인물 자리 = 마루 가운데 → 부용정샷.py --무대blend 실사3D/누각/취한정_가벼움.blend --무대자리 0,0 --무대천장 1.5 (마루 위 30cm 에서 쏨 — 2.2 면 대들보에 맞아 45cm 떠 있었음)
   취한정 8.3×5.9m 마루 1.20m(면 131795 → 46128, 6.1MB)
   안향청 9.7×15.3m 마루 0.51m(면 2468680 → 197493, --줄임 0.08, 24.8MB — 0.35 면 저장 중 멈춤)
쓰는 법:
  .bpy_venv/bin/python -I 실사3D/누각무대.py -- 저장 --번호 15114647 --이름 취한정 [--줄임 0.35]   → 실사3D/누각/취한정_가벼움.blend (면 줄이고 텍스처 4096 JPEG 묶어 넣음)
  .bpy_venv/bin/python -I 실사3D/누각무대.py -- <결과 앞이름> --번호 15114647 --이름 취한정            → _전경·_옆·_마루.png 확인 그림
"""
import bpy, sys, math, os, glob, statistics
from mathutils import Vector as V
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["시험"]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NO, NM = opt("--번호", "15114647"), opt("--이름", "취한정")
LIGHT = os.path.join(ROOT, "실사3D", "누각", NM + "_가벼움.blend")

fs = [p for p in glob.glob(os.path.join(ROOT, "models", "국가유산", NO + "_*", "**", "*"), recursive=True) if p.lower().endswith(".obj")]
if not fs: raise SystemExit("자료 없음 → python3 실사3D/국가유산_받기.py " + NO)
tex = [p for p in glob.glob(os.path.join(os.path.dirname(fs[0]), "*")) if p.lower().endswith((".jpg", ".png"))]

bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.wm.obj_import(filepath=fs[0], forward_axis='NEGATIVE_Z', up_axis='Y')
o = bpy.context.selected_objects[0]; o.name = NM
bb = [o.matrix_world @ V(c) for c in o.bound_box]
x0, x1 = min(v.x for v in bb), max(v.x for v in bb); y0, y1 = min(v.y for v in bb), max(v.y for v in bb); z0 = min(v.z for v in bb)
o.location = V((-(x0 + x1) / 2, -(y0 + y1) / 2, -z0)); bpy.ops.object.transform_apply(location=True)
dg = bpy.context.evaluated_depsgraph_get()
def down(x, y, top=30):
    ok, loc, *_ = sc.ray_cast(dg, V((x, y, top)), V((0, 0, -1))); return loc.z if ok else None
hx, hy = (x1 - x0) / 2, (y1 - y0) / 2
edge = [h for t in [i / 10 for i in range(-9, 10)] for h in (down(t * hx, -hy + 0.15), down(t * hx, hy - 0.15), down(-hx + 0.15, t * hy), down(hx - 0.15, t * hy)) if h is not None]
gz = statistics.median(edge)                                           # 스캔 가장자리(축대 밖 땅) 높이
o.location.z = -gz; bpy.ops.object.transform_apply(location=True); dg = bpy.context.evaluated_depsgraph_get()
floor = statistics.median([h for dx in (-0.6, 0, 0.6) for dy in (-0.6, 0, 0.6) if (h := down(dx, dy, 2.6)) is not None])
print(f"{NM} 크기 {x1-x0:.1f}×{y1-y0:.1f}m, 가장자리 땅 {gz:.2f}m 를 0 으로, 마루 높이 {floor:.2f}m", flush=True)
m = bpy.data.materials.new(NM); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
if tex:
    im = nt.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(tex[0])
    if 0 in tuple(im.image.size):                                         # 블렌더가 못 읽는 JPEG(안향청 8192 그림) → PIL 로 4096 으로 줄여 다시 읽음
        from PIL import Image as _PI; _PI.MAX_IMAGE_PIXELS = None; tp = os.path.join(bpy.app.tempdir or "/tmp", NM + "_원본4096.jpg")
        _PI.open(tex[0]).convert("RGB").resize((4096, 4096), _PI.LANCZOS).save(tp, quality=92); im.image = bpy.data.images.load(tp)
    if max(im.image.size) > 4096: im.image.scale(4096, 4096)
    nt.links.new(im.outputs[0], b.inputs["Base Color"])
b.inputs["Roughness"].default_value = 0.8; b.inputs["Specular IOR Level"].default_value = 0.25
o.data.materials.clear(); o.data.materials.append(m)
if "저장" in a:
    n0 = len(o.data.polygons); d = o.modifiers.new("줄임", "DECIMATE"); d.ratio = float(opt("--줄임", "0.35"))
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="줄임"); print("면", n0, "→", len(o.data.polygons))
# 땅: 흙 + 풀 (창덕궁마당.py 와 같은 결, 정자 둘레는 흙, 멀어질수록 풀)
bpy.ops.mesh.primitive_plane_add(size=160, location=(0, 0, -0.01)); g = bpy.context.object; g.name = "땅"
gm = bpy.data.materials.new("땅"); gm.use_nodes = True; nt = gm.node_tree; gb = nt.nodes["Principled BSDF"]
tc = nt.nodes.new("ShaderNodeTexCoord"); n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 3.0; n2.inputs["Detail"].default_value = 10
n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.1; n1.inputs["Detail"].default_value = 6
for n_ in (n1, n2): nt.links.new(tc.outputs["Object"], n_.inputs["Vector"])
ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; nt.links.new(tc.outputs["Object"], ln.inputs[0])
mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; nt.links.new(n1.outputs["Fac"], mul.inputs[0]); mul.inputs[1].default_value = 6
ad = nt.nodes.new("ShaderNodeMath"); nt.links.new(ln.outputs["Value"], ad.inputs[0]); nt.links.new(mul.outputs[0], ad.inputs[1])
mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 7; mr.inputs["From Max"].default_value = 11; nt.links.new(ad.outputs[0], mr.inputs["Value"])
soil = nt.nodes.new("ShaderNodeValToRGB"); soil.color_ramp.elements[0].color = (0.13, 0.10, 0.065, 1); soil.color_ramp.elements[1].color = (0.20, 0.16, 0.105, 1)
grass = nt.nodes.new("ShaderNodeValToRGB"); grass.color_ramp.elements[0].color = (0.05, 0.08, 0.025, 1); grass.color_ramp.elements[1].color = (0.10, 0.14, 0.04, 1)
for r_ in (soil, grass): nt.links.new(n2.outputs["Fac"], r_.inputs[0])
mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; nt.links.new(mr.outputs[0], mix.inputs["Factor"])
nt.links.new(soil.outputs[0], mix.inputs[6]); nt.links.new(grass.outputs[0], mix.inputs[7]); nt.links.new(mix.outputs[2], gb.inputs["Base Color"]); gb.inputs["Roughness"].default_value = 1
bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25; nt.links.new(n2.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs[0], gb.inputs["Normal"])
g.data.materials.append(gm)
sc["마루높이"] = floor
if "저장" in a:
    os.makedirs(os.path.dirname(LIGHT), exist_ok=True)
    for im_ in list(bpy.data.images):
        if im_.source == 'FILE' and 0 in tuple(im_.size): bpy.data.images.remove(im_); continue   # OBJ 가져오기가 만든 읽지 못한 그림(안 쓰임)
        if im_.source == 'FILE':
            im_.filepath_raw = os.path.join(bpy.app.tempdir or "/tmp", NM + "_tex.jpg"); im_.file_format = 'JPEG'; sc.render.image_settings.quality = 85; im_.save(); im_.pack()
    bpy.ops.wm.save_as_mainfile(filepath=LIGHT, compress=True); print("저장:", LIGHT, round(os.path.getsize(LIGHT) / 1e6, 1), "MB")
else:
    w = bpy.data.worlds.new("하늘"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.68, 0.85, 1)
    s = bpy.data.objects.new("해", bpy.data.lights.new("해", "SUN")); s.data.energy = 3.5; s.rotation_euler = (math.radians(55), 0, math.radians(35)); sc.collection.objects.link(s)
    sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.render.resolution_x, sc.render.resolution_y = 960, 540
    cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam); sc.camera = cam
    for n, (p, t, l) in {"전경": ((0, -14, 2.5), (0, 0, 2.2), 28), "옆": ((12, -6, 3), (0, 0, 2.0), 28), "마루": ((0, -4.5, floor + 1.5), (0, 0, floor + 1.0), 24)}.items():
        cam.location = p; cam.data.lens = l; cam.rotation_euler = (V(t) - V(p)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f"{a[0]}_{n}.png"; bpy.ops.render.render(write_still=True); print("찍음", n, flush=True)
