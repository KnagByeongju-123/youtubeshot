"""팔살·어깨살을 굳힌 GLB 를 처음 굵기(1배)로 되돌림 (사용자 2026-12-09 '몸 근육은 1배 상태로' → '모든 모델 1배 상태를 메인에 저장')
   팔_가늘게.py 의 slim_arms·slim_shoulders 를 거꾸로 풂: '되돌린 자리에 다시 줄이기를 하면 지금 모양이 되는' 자리를 되풀이 계산으로 찾음
   (줄이기 → 차이만큼 고침 × 20번, 남은 차이 0.01mm 아래). 셰이프키도 같은 만큼 옮기고 뼈대 표시(팔살·어깨살)는 지움
   사용: .bpy_venv/bin/python -I 애니3D/팔_되돌리기.py -- <굳힌.glb> <결과.glb>"""
import bpy, sys, os
import numpy as np
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "팔_가늘게.py"), encoding="utf-8").read().split('if __name__ == "__main__":')[0]
G = {"bpy": bpy, "np": np, "__name__": "팔_가늘게"}; exec(_src, G)
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
sc = bpy.context.scene; arm = next(o for o in sc.objects if o.type == "ARMATURE")
SL, SH = float(arm.get("팔살", 1.0)), float(arm.get("어깨살", 1.0))
print("굳힌 값: 팔살", SL, "어깨살", SH)
def forward(o, P):
    """메시 o 의 바탕 좌표를 P 로 둔 사본에 줄이기를 한 결과"""
    me = o.data.copy(); t = bpy.data.objects.new("_tmp", me); sc.collection.objects.link(t); t.matrix_world = o.matrix_world
    if me.shape_keys:
        t.shape_key_clear()
    for g in o.vertex_groups: t.vertex_groups.new(name=g.name)
    me.vertices.foreach_set("co", P.astype(np.float32).ravel()); me.update()
    for k in ("팔살", "어깨살"):
        if k in arm: del arm[k]
    if SL != 1.0: G["slim_arms"]([t], arm, SL)                       # 처음 저장 때 순서: 팔 → 어깨
    if SH != 1.0: G["slim_shoulders"]([t], arm, SH)
    R = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", R)
    bpy.data.objects.remove(t); bpy.data.meshes.remove(me); return R.reshape(-1, 3).astype(np.float64)
if SL != 1.0 or SH != 1.0:
    import contextlib, io
    for o in [o for o in sc.objects if o.type == "MESH" and o.vertex_groups]:
        n = len(o.data.vertices); N = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", N); N = N.reshape(-1, 3).astype(np.float64)
        X = N.copy()
        for it in range(20):
            with contextlib.redirect_stdout(io.StringIO()): F = forward(o, X)
            e = N - F; X += e; err = np.abs(e).max()
            if err < 1e-5: break
        D = X - N
        if np.abs(D).max() < 1e-6: continue
        o.data.vertices.foreach_set("co", X.astype(np.float32).ravel())
        if o.data.shape_keys:
            for kb in o.data.shape_keys.key_blocks:
                kc = np.empty(n * 3, np.float32); kb.data.foreach_get("co", kc); kb.data.foreach_set("co", (kc.reshape(-1, 3) + D).astype(np.float32).ravel())
        o.data.update(); print(f"  {o.name}: 되돌림 {int((np.linalg.norm(D, axis=1) > 1e-4).sum())}점, 최대 {np.linalg.norm(D, axis=1).max() * 1000:.1f}mm, 남은 차이 {err * 1000:.3f}mm, {it + 1}번")
for k in ("팔살", "어깨살"):
    if k in arm: del arm[k]
bpy.ops.export_scene.gltf(filepath=a[1], export_format="GLB", export_morph=True, export_skins=True, export_animations=False, export_extras=True)
print("저장", a[1])
