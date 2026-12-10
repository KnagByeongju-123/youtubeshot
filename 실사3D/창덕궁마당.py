# -*- coding: utf-8 -*-
"""창덕궁 마당 무대 — 관광청(긴 행각) + 사정기비각 실측모델을 한 마당에 (사용자 2026-12-10 '무대 만들어서 깃에 저장해줘')
자료: 국가유산청 실측모델링 (공공데이터포털, 사정기비각 15114612 · 관광청은 사용자가 받아 준 저용량 OBJ + GGCTex1_L.JPG)
      공공저작물 — 출처 표시하면 자유 이용. 설명란: "무대: 창덕궁 관광청·사정기비각 실측모델 (국가유산청, 공공누리)"
      사정기비각 텍스처는 채팅으로 받은 2000×2000 판(원본보다 흐림 — 가까이 찍을 땐 원본 zip 을 다시 받을 것, 사용자 2026-12-10 '그대로 써')
원본 자리(깃에 안 올림): models/관광청/관광청_저용량.obj + tex/GGCTex1_L.JPG, models/사정기비각/사정기비각_저용량.obj + 사정기비각_텍스처.jpg
알아 둔 것: 스캔 모델 아래에 땅 덩어리(갈색 옆면)가 붙어 있음 → 건물마다 앞쪽 땅을 위에서 쏴 잰 높이를 마당 높이 0 에 맞춰 덩어리를 땅에 묻음.
  관광청은 긴 행각의 한 토막이라 +X 끝(오른쪽)이 잘린 단면 → 그 끝을 화면 밖에 두거나 사정기비각·나무로 가림. 관광청 뒤쪽(+Y)은 건물 안쪽.
좌표: 마당 높이 0, 관광청 정면 = -Y 쪽(가운데 x=-4, y=+9), 사정기비각 = (x=+9, y=-3) 정면 -Y. 인물 자리 예: (0,-2,0)
쓰는 법:
  .bpy_venv/bin/python -I 실사3D/창덕궁마당.py -- <결과 앞이름>   → _전경·_행각·_비각.png (960×540)
  .bpy_venv/bin/python -I 실사3D/창덕궁마당.py -- 저장            → 실사3D/창덕궁마당/창덕궁마당_가벼움.blend (면 절반·텍스처 4096, 묶어 넣음 → 깃에 있음)
  다른 도구는 위 .blend 를 열어 씀 (원본 OBJ 가 없어도 됨)
"""
import bpy, sys, math, os, statistics
from mathutils import Vector as V
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["시험"]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = lambda *p: os.path.join(ROOT, "models", *p)
LIGHT = os.path.join(ROOT, "실사3D", "창덕궁마당", "창덕궁마당_가벼움.blend")
OUT = a[0]

def bake_scale(img, size):
    if max(img.size) > size: img.scale(size, size)

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    def bring(obj, tex, name, rotz, at):
        bpy.ops.wm.obj_import(filepath=obj, forward_axis='NEGATIVE_Z', up_axis='Y')
        o = bpy.context.selected_objects[0]; o.name = name
        o.rotation_euler.z = math.radians(rotz); bpy.ops.object.transform_apply(rotation=True)
        bb = [o.matrix_world @ V(c) for c in o.bound_box]
        x0, x1 = min(v.x for v in bb), max(v.x for v in bb); y0, y1 = min(v.y for v in bb), max(v.y for v in bb)
        # 앞쪽(-Y) 가장자리 땅 높이: 위에서 아래로 쏴서 맞은 높이의 가운데값
        dg = bpy.context.evaluated_depsgraph_get(); hits = []
        for i in range(1, 20):
            x = x0 + (x1 - x0) * i / 20
            ok, loc, *_ = sc.ray_cast(dg, V((x, y0 + 0.25, 100)), V((0, 0, -1)))
            if ok: hits.append(loc.z)
        gz = statistics.median(hits)
        o.location = V((at[0] - (x0 + x1) / 2, at[1] - (y0 + y1) / 2, -gz)); bpy.ops.object.transform_apply(location=True)
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        im = nt.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(tex); bake_scale(im.image, 4096)
        nt.links.new(im.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.85
        o.data.materials.clear(); o.data.materials.append(m)
        print(f"  {name}: 땅 높이 {gz:.2f}m 를 0 으로, 크기 {x1-x0:.1f}×{y1-y0:.1f}m", flush=True)
        return o
    g1 = bring(M("관광청", "관광청_저용량.obj"), M("관광청", "tex", "GGCTex1_L.JPG"), "관광청", 180, (-4, 9))
    g2 = bring(M("사정기비각", "사정기비각_저용량.obj"), M("사정기비각", "사정기비각_텍스처.jpg"), "사정기비각", 0, (9, -3))
    if "저장" in a:
        for o in (g1, g2):
            d = o.modifiers.new("줄임", "DECIMATE"); d.ratio = 0.5
            bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="줄임")
    # 마당: 마사토(누런 흙) + 가장자리 풀빛, 흙결은 노이즈
    bpy.ops.mesh.primitive_plane_add(size=160, location=(0, 0, 0)); g = bpy.context.object; g.name = "마당"
    gm = bpy.data.materials.new("마당"); gm.use_nodes = True; nt = gm.node_tree; gb = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.08; n1.inputs["Detail"].default_value = 6
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 3.0; n2.inputs["Detail"].default_value = 10
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"]); nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    gr = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], gr.inputs[0])
    ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; nt.links.new(tc.outputs["Object"], ln.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 24; mr.inputs["From Max"].default_value = 36
    ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "ADD"; nt.links.new(ln.outputs["Value"], ad.inputs[0]); ad.inputs[1].default_value = 0
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; nt.links.new(n1.outputs["Fac"], mul.inputs[0]); mul.inputs[1].default_value = 14
    ad2 = nt.nodes.new("ShaderNodeMath"); nt.links.new(ln.outputs["Value"], ad2.inputs[0]); nt.links.new(mul.outputs[0], ad2.inputs[1])
    nt.links.new(ad2.outputs[0], mr.inputs["Value"])
    soil = nt.nodes.new("ShaderNodeValToRGB"); soil.color_ramp.elements[0].color = (0.13, 0.10, 0.065, 1); soil.color_ramp.elements[1].color = (0.20, 0.16, 0.105, 1)
    nt.links.new(n2.outputs["Fac"], soil.inputs[0])
    grass = nt.nodes.new("ShaderNodeValToRGB"); grass.color_ramp.elements[0].color = (0.05, 0.08, 0.025, 1); grass.color_ramp.elements[1].color = (0.10, 0.14, 0.04, 1)
    nt.links.new(n2.outputs["Fac"], grass.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    nt.links.new(mr.outputs[0], mix.inputs["Factor"]); nt.links.new(soil.outputs[0], mix.inputs[6]); nt.links.new(grass.outputs[0], mix.inputs[7])
    nt.links.new(mix.outputs[2], gb.inputs["Base Color"]); gb.inputs["Roughness"].default_value = 1
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
    nt.links.new(n2.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs[0], gb.inputs["Normal"])
    g.data.materials.append(gm)
    # 하늘·해(아침)
    w = bpy.data.worlds.new("하늘"); sc.world = w; w.use_nodes = True; sk = w.node_tree.nodes.new("ShaderNodeTexSky")
    try: sk.sky_type = 'NISHITA'
    except Exception: pass
    sk.sun_elevation = math.radians(24); sk.sun_rotation = math.radians(140)
    w.node_tree.links.new(sk.outputs[0], w.node_tree.nodes["Background"].inputs[0]); w.node_tree.nodes["Background"].inputs[1].default_value = 0.25
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(66), 0, math.radians(230))); s = bpy.context.object; s.name = "해"; s.data.energy = 3.0; s.data.angle = math.radians(1)
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = -0.3
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 960, 540
    cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam); sc.camera = cam
    return sc, cam

def aim(cam, p, t, lens):
    cam.location = p; cam.data.lens = lens; cam.rotation_euler = (V(t) - V(p)).to_track_quat('-Z', 'Y').to_euler()

sc, cam = build()
if "저장" in a:
    aim(cam, (-2, -24, 1.6), (0, 4, 2.5), 24)
    os.makedirs(os.path.dirname(LIGHT), exist_ok=True)
    for im in bpy.data.images:
        if im.source == 'FILE':
            im.filepath_raw = os.path.join("/tmp", im.name + ".jpg"); im.file_format = 'JPEG'
            sc.render.image_settings.quality = 85; im.save(); im.pack()
    bpy.ops.wm.save_as_mainfile(filepath=LIGHT, compress=True)
    print("저장:", LIGHT, round(os.path.getsize(LIGHT) / 1e6, 1), "MB")
else:
    shots = {"전경": ((-2, -24, 1.6), (0, 4, 2.5), 24), "행각": ((-12, -2, 1.5), (-4, 8, 2.6), 28), "비각": ((3, -13, 1.4), (9, -3, 3.0), 35)}
    for n, (p, t, l) in shots.items():
        aim(cam, p, t, l); sc.render.filepath = f"{OUT}_{n}.png"; bpy.ops.render.render(write_still=True); print("찍음", n, flush=True)
