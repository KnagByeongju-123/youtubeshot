"""MPFB 인물 GLB 의 혈색 자리(<인물>.혈색.json)를 눈알(high-poly) 자리에서 자동으로 만듦 — 얼굴 모양을 바꾸면 예전 json 이 안 맞아서
   (사용자 2026-12-10 '얼굴은 사람처럼 핏기있게', 여자모델7번 달걀형 얼굴). 볼·코끝·입술 위는 혈색, 눈 밑은 살짝 어둡게.
   사용: .bpy_venv/bin/python -I 실사3D/혈색자리_눈기준.py <인물.glb> [--볼 0.95] [--코 0.6]"""
import bpy, sys, json, os, numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
glb = a[0]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
ms = [o for o in bpy.data.objects if o.type == "MESH"]
body = next(o for o in ms if o.name.endswith(".body")); eye = next(o for o in ms if "high-poly" in o.name)
inv = body.matrix_world.inverted()
W = np.array([inv @ (eye.matrix_world @ v.co) for v in eye.data.vertices]); cx = float(W[:, 0].mean())
L, R = W[W[:, 0] < cx].mean(0), W[W[:, 0] >= cx].mean(0); w = float(R[0] - L[0]); ez = float((L[2] + R[2]) / 2)
me = body.data; rest = [v.co.copy() for v in me.vertices]
tree = BVHTree.FromPolygons(rest, [tuple(p.vertices) for p in me.polygons])
def pt(nm, kind, x, z, r, s):
    hit = tree.ray_cast(V((x, -1.0, z)), V((0, 1, 0)))[0]
    return None if hit is None else {"이름": nm, "종류": kind, "메시": body.name, "xyz": [round(c, 5) for c in hit], "반지름": round(r, 5), "세기": s}
B, N = opt("--볼", 0.95), opt("--코", 0.6)
P = [pt("왼볼", "혈색", L[0] - w * 0.12, ez - w * 0.62, w * 0.45, B), pt("오른볼", "혈색", R[0] + w * 0.12, ez - w * 0.62, w * 0.45, B),
     pt("코끝", "혈색", cx, ez - w * 0.78, w * 0.20, N), pt("턱끝", "혈색", cx, ez - w * 1.75, w * 0.22, 0.35),
     pt("입술위", "혈색", cx, ez - w * 1.02, w * 0.22, 0.3),
     pt("왼눈밑", "눈밑", L[0], ez - w * 0.24, w * 0.20, 0.55), pt("오른눈밑", "눈밑", R[0], ez - w * 0.24, w * 0.20, 0.55)]
P = [p for p in P if p]
out = os.path.splitext(glb)[0] + ".혈색.json"
json.dump({"설명": "피부실감.py 혈색 자리 (메시 쉼 자세 좌표, 미터) — 혈색자리_눈기준.py 가 눈알 자리로 만듦", "점": P}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("혈색 자리", len(P), "곳 →", out, "눈 간격", round(w, 4), "메시", body.name)
