"""옷 그림의 밝은 부분을 다른 색으로 물들임 — 흰·검정 체크 → 빨강·검정 체크 (사용자 2026-12-10 '옷 색상을 검은색 붉은색 섞인 것으로')
   옷 재질의 바탕 그림 픽셀을 밝기 × 색으로 바꿔 .blend 안에 묶어 저장(어두운 줄은 그대로 검정). GLB 로 내보내도 따라감
   사용: .bpy_venv/bin/python -I 실사3D/옷색바꾸기.py -- <원본.blend> <결과.blend> <옷 물체 이름 일부> [--색 B0101C] [--검정 0.02]"""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; src, dst, key = a[:3]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
hx = opt("--색", "B0101C"); col = np.array([int(hx[i:i + 2], 16) / 255 for i in (0, 2, 4)]) ** 2.2; blk = float(opt("--검정", 0.02))
bpy.ops.wm.open_mainfile(filepath=src); done = set()
for o in bpy.data.objects:
    if o.type != "MESH" or key not in o.name: continue
    for m in o.data.materials:
        if not m or not m.use_nodes: continue
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not b or not b.inputs["Base Color"].links: continue
        n = b.inputs["Base Color"].links[0].from_node
        while n.type != "TEX_IMAGE" and any(i.links for i in n.inputs): n = next(i.links[0].from_node for i in n.inputs if i.links)
        if n.type != "TEX_IMAGE" or n.image.name in done: continue
        im = n.image; w, h = im.size; px = np.zeros(w * h * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(-1, 4)
        lum = (px[:, :3] @ np.array([0.3, 0.59, 0.11], np.float32)); t = np.clip((lum - 0.08) / 0.5, 0, 1)[:, None]      # 밝을수록 새 색, 어두운 줄은 검정
        px[:, :3] = blk * (1 - t) + col.astype(np.float32) * t * np.clip(lum[:, None] * 1.3, 0.5, 1.0)
        im.pixels.foreach_set(px.reshape(-1)); im.update(); im.pack(); done.add(im.name); print("옷 그림 물들임:", o.name, im.name, (w, h))
bpy.ops.wm.save_as_mainfile(filepath=dst)
