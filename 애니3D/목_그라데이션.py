"""한 색 몸(0번)의 목~쇄골에 색 그라데이션 (사용자 2026-12-05 '0번 목과 쇄골 사이에 그라데이션이 들어가야 — 1번 얼굴색과 0번 몸색의 조화를 위해')
   얼굴 쪽(턱 밑)은 얼굴 피부색(--목색), 쇄골 아래는 몸 색(--몸색), 그 사이(--아래 ~ --위 높이)는 부드럽게 섞임.
   몸 재질에 세로 그라데이션 그림(8×256)을 넣고 몸 UV 를 높이(처음 자세)로 새로 매김 → 자세를 바꿔도 색이 살에 붙어 따라감. 살테이프도 같은 재질이면 같이.
   사용: .bpy_venv/bin/python -I 애니3D/목_그라데이션.py -- <인물.glb> <결과.glb> --목색 0.961,0.80,0.718 [--몸색 0.925,0.749,0.627] [--아래 1.31] [--위 1.42] [--재질 body]"""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]
opt = lambda k, d: a[a.index(k) + 1] if k in a else d
NC = np.array([float(v) for v in opt("--목색", "0.961,0.80,0.718").split(",")]); BC = np.array([float(v) for v in opt("--몸색", "0.925,0.749,0.627").split(",")])
Z0, Z1, MT = float(opt("--아래", "1.31")), float(opt("--위", "1.42")), opt("--재질", "body")
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
H = 256; t = np.linspace(0, 1, H); t = t * t * (3 - 2 * t)
px = np.ones((H, 8, 4), np.float32); px[:, :, :3] = (BC[None, :] * (1 - t[:, None]) + NC[None, :] * t[:, None])[:, None, :]
im = bpy.data.images.new("목_그라데이션", 8, H, alpha=False); im.pixels.foreach_set(px.ravel()); im.pack()
done = set()
for o in [o for o in bpy.data.objects if o.type == "MESH"]:
    mats = [m for m in o.data.materials if m and MT in m.name.lower()]
    if not mats: continue
    mw = o.matrix_world; me = o.data; uv = me.uv_layers.active or me.uv_layers.new(name="UVMap")
    mi = {i for i, m in enumerate(me.materials) if m in mats}
    for p in me.polygons:
        if p.material_index not in mi: continue
        for li in p.loop_indices:
            z = (mw @ me.vertices[me.loops[li].vertex_index].co).z
            uv.data[li].uv = (0.5, min(max((z - Z0) / (Z1 - Z0), 0.0), 1.0) * (H - 2) / H + 1.0 / H)
    for m in mats:
        if m.name in done: continue
        done.add(m.name); m.use_nodes = True; nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        for l in list(bs.inputs["Base Color"].links): nt.links.remove(l)
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = im; tx.extension = "EXTEND"; nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
    print("그라데이션", o.name)
bpy.ops.export_scene.gltf(filepath=a[1], export_format="GLB", export_morph=True, export_skins=True, export_animations=False)
print("저장", a[1])
