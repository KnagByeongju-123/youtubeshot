"""몸 GLB 목을 굵게 (사용자 2026-12-05 '0번 목을 좀더 굵게' — 얼굴을 턱까지 끼울 때 목이 턱 가장자리를 덮게)
   목 축(x=0, y=--가운데y)에서 수평으로 벌림: --아래 높이부터 --위 높이까지 1 → 배율로 점점, 그 위는 배율 그대로
   사용: .bpy_venv/bin/python -I 애니3D/목_굵게.py -- <몸.glb> <결과.glb> <배율 1.10> [--아래 1.33] [--위 1.39] [--가운데y -0.025]"""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]
src, dst, k = a[0], a[1], float(a[2])
def opt(n, d): return float(a[a.index(n) + 1]) if n in a else d
z0, z1, cy = opt("--아래", 1.33), opt("--위", 1.39), opt("--가운데y", -0.025)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
for o in [o for o in bpy.data.objects if o.type == "MESH"]:      # 몸뿐 아니라 목에 걸친 옷(홀터 끈)도 같은 배율로 (옷 입은 몸, 2026-12-05 — 예전엔 점이 가장 많은 메시만 = 구두가 뽑혔음)
    M = np.array(o.matrix_world); Mi = np.linalg.inv(M); me = o.data; n = len(me.vertices)
    P = np.empty(n * 3); me.vertices.foreach_get("co", P); W = P.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    t = np.clip((W[:, 2] - z0) / (z1 - z0), 0, 1); t = t * t * (3 - 2 * t)
    near = (np.abs(W[:, 0]) < 0.12) & (np.abs(W[:, 1] - cy) < 0.12)       # 목 둘레만 (어깨 끝·팔은 빼고)
    f = np.where(near, 1 + (k - 1) * t, 1.0)
    D = np.zeros_like(W); D[:, 0] = W[:, 0] * (f - 1); D[:, 1] = (W[:, 1] - cy) * (f - 1)
    DL = D @ Mi[:3, :3].T
    if me.shape_keys:
        for kb in me.shape_keys.key_blocks:
            c = np.empty(n * 3); kb.data.foreach_get("co", c); kb.data.foreach_set("co", (c.reshape(-1, 3) + DL).ravel())
    me.vertices.foreach_set("co", (P.reshape(-1, 3) + DL).ravel()); me.update()
    print("목 굵게", o.name, k, "점", int((near & (t > 0)).sum()))
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB")
