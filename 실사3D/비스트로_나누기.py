# -*- coding: utf-8 -*-
"""비스트로 세트를 부분만 따로 저장 (사용자 2026-12-09 '비스트로는 카페 있는 부분, 거리 부분만 따로 저장해두는 것도 좋을듯')
준비 뒤(실사3D/비스트로_준비.py → models/bistro/Bistro_외부.blend):
  .bpy_venv/bin/python -I 실사3D/비스트로_나누기.py -- 카페 6 -9 24   → models/bistro/Bistro_카페.blend (빨간 차양 테라스 둘레, 물체 764)
  .bpy_venv/bin/python -I 실사3D/비스트로_나누기.py -- 거리 5 45 32   → models/bistro/Bistro_거리.blend (카페 북쪽 파리 거리, 물체 336)
  .bpy_venv/bin/python -I 실사3D/비스트로_나누기.py -- 광장 83 -50 36  → models/bistro/Bistro_광장.blend (나무 화단 둥근 광장, 물체 65)
인자: 이름 x y 반지름 (원본 좌표, 원본 단위는 실제보다 약 1.8배) — 그 원에 걸치는 물체·조명만 남김(큰 건물은 통째로). 좌표는 위에서 본 지도로 고름.
그림(텍스처)은 Bistro_v5_2 폴더를 그대로 가리킴(지우지 말 것). 출처: "무대: Amazon Lumberyard Bistro (Amazon Lumberyard, NVIDIA ORCA, CC BY 4.0)"
"""
import bpy, sys, os, math
from mathutils import Vector as V
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
a = sys.argv[sys.argv.index("--")+1:]; name, cx, cy, r = a[0], float(a[1]), float(a[2]), float(a[3])
SRC = os.path.join(ROOT, "models", "bistro", "Bistro_외부.blend")
bpy.ops.wm.open_mainfile(filepath=SRC); sc = bpy.context.scene
def hits(o):
    bb = [o.matrix_world @ V(c) for c in o.bound_box]
    x0, x1 = min(p.x for p in bb), max(p.x for p in bb); y0, y1 = min(p.y for p in bb), max(p.y for p in bb)
    nx, ny = min(max(cx, x0), x1), min(max(cy, y0), y1)
    return (nx - cx) ** 2 + (ny - cy) ** 2 <= r * r
keep = 0; drop = 0
for o in list(sc.objects):
    if o.type in ("MESH", "LIGHT") and not hits(o):
        bpy.data.objects.remove(o, do_unlink=True); drop += 1
    elif o.type in ("MESH", "LIGHT"): keep += 1
bpy.ops.outliner.orphans_purge(do_recursive=True)
out = os.path.join(ROOT, "models", "bistro", f"Bistro_{name}.blend")
sc["잘라낸곳"] = f"원본 Bistro_외부.blend 좌표 ({cx},{cy}) 반지름 {r}"
bpy.ops.wm.save_as_mainfile(filepath=out); print("저장", out, "남김", keep, "뺌", drop, flush=True)
