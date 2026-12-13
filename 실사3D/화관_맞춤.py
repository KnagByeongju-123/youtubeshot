# -*- coding: utf-8 -*-
"""모델 blend 의 머리 장식(화관 등)을 작게 줄이고 머리에 내려앉힘 (사용자 2026-12-13 '화관 작게 해서 머리에 내려앉게')
   줄이는 중심 = 장식 아랫단 가운데(그래서 줄여도 머리 위 자리는 그대로), 그다음 --내림 m 만큼 아래로. 뼈 무게는 그대로라 고개를 따라 움직임.
   사용: .bpy_venv/bin/python -I 실사3D/화관_맞춤.py -- <모델.blend> [--이름 hwagwan] [--배율 0.75] [--내림 0.012] [--결과 <다른.blend>] [--곧게 (기울기 바로잡고 머리 가운데로)]
   모델갱신으로 옷을 다시 입히면 원래 크기로 돌아가므로 그 뒤 다시 돌림"""
import bpy, sys, math
from mathutils import Vector as V
a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
src = a[0]; NM = opt("--이름", "hwagwan"); K = float(opt("--배율", "0.75")); DOWN = float(opt("--내림", "0.012"))
bpy.ops.wm.open_mainfile(filepath=src)
obs = [o for o in bpy.data.objects if o.type == "MESH" and NM in o.name]
if not obs: raise SystemExit(f"'{NM}' 장식 없음")
LEVEL = "--곧게" in a                                                      # 사용자 2026-12-13 '화관이 중앙에 위치하고 기울어지지 않게': 아랫단 고리 평면을 수평으로, 머리 꼭대기 가운데 위로
body = next((o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith(".body")), None)
for o in obs:
    me = o.data; mw = o.matrix_world; mi = mw.inverted()
    ws = [mw @ v.co for v in me.vertices]
    if LEVEL:
        from mathutils import Matrix
        import numpy as np
        P = np.array([tuple(w) for w in ws]); zs = P[:, 2]; low = P[zs < zs.min() + 0.25 * (zs.max() - zs.min())]   # 아랫단 고리
        cen = low.mean(0); u, s, vt = np.linalg.svd(low - cen); n = V(vt[2]).normalized()
        if n.z < 0: n = -n
        R = n.rotation_difference(V((0, 0, 1))).to_matrix().to_4x4()           # 기울기만 바로잡음(도는 방향은 그대로)
        print("기울기", round(math.degrees(n.angle(V((0, 0, 1)))), 1), "도")
        bt = [body.matrix_world @ v.co for v in body.data.vertices] if body else []
        top = max(w.z for w in bt) if bt else cen[2]; hd = [w for w in bt if w.z > top - 0.06]
        hx = sum(w.x for w in hd) / len(hd) if hd else 0.0; hy = sum(w.y for w in hd) / len(hd) if hd else cen[1]
        C = V(tuple(cen)); ws = [C + (R @ (w - C)) for w in ws]
        dx, dy = hx - C.x, hy - C.y; ws = [w + V((dx, dy, 0)) for w in ws]
        print("가운데로 옮김", round(dx, 3), round(dy, 3))
        for v, w in zip(me.vertices, ws): v.co = mi @ w
    z0 = min(w.z for w in ws); cx = sum(w.x for w in ws) / len(ws); cy = sum(w.y for w in ws) / len(ws)
    c = V((cx, cy, z0))
    for v, w in zip(me.vertices, ws):
        v.co = mi @ (c + (w - c) * K - V((0, 0, DOWN)))
    for sk in (me.shape_keys.key_blocks if me.shape_keys else []):          # 모양 키가 있으면 같이
        for p in sk.data:
            w = mw @ p.co; p.co = mi @ (c + (w - c) * K - V((0, 0, DOWN)))
    me.update()
    ws2 = [mw @ v.co for v in me.vertices]
    print(o.name, "높이", round(z0, 3), "→", round(min(w.z for w in ws2), 3), round(max(w.z for w in ws2), 3), "너비", round(max(w.x for w in ws2) - min(w.x for w in ws2), 3))
bpy.ops.wm.save_as_mainfile(filepath=opt("--결과", src), compress=True); print("저장", opt("--결과", src))
