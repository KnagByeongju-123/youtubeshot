"""MPFB 인물 .blend 의 머리카락 중 얼굴 앞에 늘어진 가닥을 양옆·뒤로 넘김 (사용자 2026-12-04 8번 사롱판 '머리가 얼굴을 많이 가림')
   얼굴 띠(눈썹 위 ~ 턱) 안에서 얼굴 앞에 있는 머리 점을 가운데에서 바깥으로 밀어 얼굴 너비 밖으로, 조금 뒤로. 위(정수리)·아래(어깨)로 갈수록 부드럽게 줄어듦
   사용: .bpy_venv/bin/python -I 실사3D/앞머리넘기기.py -- <원본.blend> <결과.blend> [--너비 0.068] [--위 0.02] [--아래 -0.12]"""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; src, dst = a[0], a[1]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
bpy.ops.wm.open_mainfile(filepath=src)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); H = arm.matrix_world @ arm.pose.bones["head"].head
W, UP, DN = opt("--너비", 0.068), opt("--위", 0.02), opt("--아래", -0.12)
hair = [o for o in bpy.data.objects if o.type == "MESH" and any(isinstance(o[k], str) and o[k].lower() == "hair" for k in o.keys())]
if not hair: hair = [o for o in bpy.data.objects if o.type == "MESH" and "hair" in o.name.lower()]
for o in hair:
    M = o.matrix_world; Mi = M.inverted(); n = 0
    for v in o.data.vertices:
        p = M @ v.co; dz = p.z - H.z
        if not (DN - 0.05 < dz < UP + 0.07) or p.y > H.y - 0.02 or abs(p.x) > W: continue
        k = 1.0
        if dz > UP: k = max(0, 1 - (dz - UP) / 0.07)
        if dz < DN: k = max(0, 1 - (DN - dz) / 0.05)
        sx = 1 if p.x >= 0 else -1
        p.x = p.x + (sx * (W + 0.006) - p.x) * k * min(1, (W - abs(p.x)) / W + 0.6)
        p.y = p.y + 0.02 * k
        v.co = Mi @ p; n += 1
    o.data.update(); print("넘김", o.name, n, "점")
bpy.ops.wm.save_as_mainfile(filepath=dst); print("저장", dst)
