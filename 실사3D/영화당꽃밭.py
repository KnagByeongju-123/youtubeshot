# -*- coding: utf-8 -*-
"""영화당 둘레를 꽃밭으로 (사용자 2026-12-09 '영화당 배경은 꽃밭으로 해두고')
무대: 실사3D/영화당/영화당_무대_가벼움.blend (깃에 있음, 마당 높이 0·건물 가운데 원점·정면 -Y)
꽃: Infinigen FlowerPlantFactory 6가지(씨앗 0~5, BSD-3 — 수익 영상 가능). 없으면 먼저 만듦(약 5분):
  cd models/infinigen/src && ../../../.infinigen_venv/bin/python -m infinigen_examples.generate_individual_assets -f FlowerPlantFactory -n 6 --save_blend --render none --output_folder ../../../output/infinigen_재료/FlowerPlantFactory
  풀 덤불(GrassTuftFactory, 있으면)도 섞음. 같은 종류끼리 무리 지어 피게(노이즈로 종류 고름), 정면 돌계단 앞 길(폭 5m)은 비움.
쓰는 법: .bpy_venv/bin/python -I 실사3D/영화당꽃밭.py -- <결과 앞이름 | 저장> [--수 32000] [--반지름 40]
  저장 → models/영화당/영화당_꽃밭.blend (꽃은 '모음 복제'라 가벼움)
"""
import bpy, sys, os, glob, math, random
import numpy as np
from mathutils import Vector as V, noise
a = sys.argv[sys.argv.index("--")+1:]; out = a[0]
def opt(k, d): return a[a.index(k)+1] if k in a else d
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAT = os.path.join(ROOT, "output", "infinigen_재료")
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "실사3D", "영화당", "영화당_무대_가벼움.blend")); sc = bpy.context.scene
B = [o for o in sc.objects if o.name.startswith("영화당_")][0]
bb = [B.matrix_world @ V(c) for c in B.bound_box]; BX = max(abs(p.x) for p in bb) + 0.6; BY = max(abs(p.y) for p in bb) + 0.6
hold = bpy.data.collections.new("재료"); sc.collection.children.link(hold); hold.hide_render = True; hold.hide_viewport = True
def load(kind):
    cols = []
    for i, f in enumerate(sorted(glob.glob(os.path.join(MAT, kind, "**", "scene.blend"), recursive=True))):
        with bpy.data.libraries.load(f, link=False) as (s_, d_): d_.objects = list(s_.objects)
        roots = [o for o in d_.objects if o and o.parent is None and "spawn_asset" in o.name]
        if not roots: continue
        col = bpy.data.collections.new(f"{kind}_{i}"); hold.children.link(col)
        def walk(o):
            col.objects.link(o)
            for ch in o.children: walk(ch)
        for r in roots: walk(r)
        r = roots[0]; v = np.empty(len(r.data.vertices) * 3); r.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
        col.instance_offset = (float(np.mean(v[:, 0])), float(np.mean(v[:, 1])), float(v[:, 2].min()))
        cols.append(col)
    print(kind, len(cols), flush=True); return cols
FL = load("FlowerPlantFactory"); GR = load("GrassTuftFactory")
if not FL: sys.exit("꽃 재료가 없음 — 맨 위 설명대로 먼저 만듦")
field = bpy.data.collections.new("꽃밭"); sc.collection.children.link(field)
rng = random.Random(7); N = int(opt("--수", "32000")); R = float(opt("--반지름", "40")); n = 0
while n < N:
    x, y = rng.uniform(-R, R), rng.uniform(-R, R)
    if x * x + y * y > R * R or (abs(x) < BX and abs(y) < BY) or (abs(x) < 2.5 and y < 0): continue
    t = (noise.noise(V((x / 9, y / 9, 0.5))) + 1) / 2                       # 같은 종류끼리 무리
    grass = GR and rng.random() < 0.5
    col = rng.choice(GR) if grass else FL[min(len(FL) - 1, int(t * len(FL) + rng.uniform(-0.6, 0.6)) % len(FL))]
    e = bpy.data.objects.new("꽃", None); e.instance_type = "COLLECTION"; e.instance_collection = col
    e.location = (x, y, 0.0); e.rotation_euler = (0, 0, rng.uniform(0, 6.283)); s = rng.uniform(0.55, 1.0) * (2.2 if grass else 1.0); e.scale = (s, s, s)
    field.objects.link(e); n += 1
print("심음", n, flush=True)
# 마당 판 색: 꽃 사이로 보이는 흙을 풀빛 섞인 흙으로
g = sc.objects.get("Plane")
if g and g.data.materials:
    cr = next((nd for nd in g.data.materials[0].node_tree.nodes if nd.type == "VALTORGB"), None)
    if cr: cr.color_ramp.elements[0].color = (0.035, 0.05, 0.015, 1); cr.color_ramp.elements[1].color = (0.08, 0.10, 0.035, 1)
if out == "저장":
    f = os.path.join(ROOT, "models", "영화당", "영화당_꽃밭.blend"); os.makedirs(os.path.dirname(f), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=f, compress=True); print("저장", f); sys.exit(0)
sc.cycles.samples = 48; sc.render.resolution_x, sc.render.resolution_y = 1280, 720
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
for name, loc, tgt, lens in (("정면", (0, -30, 1.5), (0, 0, 3.5), 28), ("비스듬", (-20, -22, 1.2), (0, 0, 3.0), 28), ("꽃사이", (-14, -13, 0.6), (-3, -4, 2.5), 24)):
    cam.location = loc; cam.data.lens = lens; cam.rotation_euler = (V(tgt) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f"{out}_{name}.png"; bpy.ops.render.render(write_still=True); print("완성", name, flush=True)
