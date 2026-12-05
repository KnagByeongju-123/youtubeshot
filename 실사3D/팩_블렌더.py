"""조각 모형 팩(Kenney · Quaternius 등 CC0, GLB/glTF 여러 개)을 블렌더 파일 하나로 — 조각을 바둑판으로 늘어놓고 그림을 파일 안에 묶음
   .bpy_venv/bin/python -I 실사3D/팩_블렌더.py -- <GLB·glTF 폴더> <결과.blend> [--간격 0 = 자동]
   조각마다 이름이 붙은 빈 물체(부모) 아래에 들어가 있어, 골라서 옮기거나 복사해 마을·광장을 짜면 됨"""
import bpy, sys, os, glob, math
from mathutils import Vector as V
a = sys.argv[sys.argv.index("--") + 1:]; src, out = a[0], a[1]; gap = float(a[a.index("--간격") + 1]) if "--간격" in a else 0
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
fs = sorted(glob.glob(os.path.join(glob.escape(src), "*.glb")) + glob.glob(os.path.join(glob.escape(src), "*.gltf"))); items = []
for f in fs:
    before = set(bpy.data.objects)
    try: bpy.ops.import_scene.gltf(filepath=f)
    except Exception as e: print("건너뜀", f, e); continue
    new = [o for o in bpy.data.objects if o not in before]; R = bpy.data.objects.new(os.path.splitext(os.path.basename(f))[0], None); sc.collection.objects.link(R); R.empty_display_size = 0.2
    for o in new:
        if o.parent is None: o.parent = R
    bpy.context.view_layer.update(); pts = [o.matrix_world @ V(c) for o in new if o.type == "MESH" for c in o.bound_box]
    items.append((R, max((max(p.x for p in pts) - min(p.x for p in pts), max(p.y for p in pts) - min(p.y for p in pts)) if pts else (1, 1))))
sizes = sorted(s for _, s in items); cell = gap or (sizes[int(len(sizes) * 0.9)] * 1.3 if sizes else 2); n = math.ceil(math.sqrt(len(items)))
for i, (R, s) in enumerate(items): R.location = ((i % n) * cell, -(i // n) * cell, 0)
for im in bpy.data.images:
    if im.source == "FILE" and not im.packed_file:
        try: im.pack()
        except Exception: pass
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out), compress=True)
print(f"조각 {len(items)}개, 칸 {cell:.1f}m, 그림 {len(bpy.data.images)}장 → {out} ({os.path.getsize(out) / 1e6:.1f}MB)")
