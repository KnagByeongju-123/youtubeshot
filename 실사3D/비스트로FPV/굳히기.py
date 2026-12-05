"""한 사람(A = 10번, B = 8번)의 장마다 자세를 '굳혀' 저장 — 3D 세트장에는 두 사람을 함께 못 열어서(물체 이름이 같음) 사람마다 따로 돌림
   .bpy_venv/bin/python -I 실사3D/비스트로FPV/굳히기.py -- --누구 A --시작장 0 --끝장 167 --폴더 /tmp/조각01
   → <폴더>/A_기준.blend (메시·재질, 첫 장 자세) + <폴더>/A_NNNN.npz (장마다 꼭짓점 자리·물체 자리). 이미 있는 장은 건너뜀"""
import bpy, sys, os, math
import numpy as np
from mathutils import Matrix
a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
ROOT = "/home/user/youtubeshot"; os.chdir(ROOT); DUO = "실사3D/바이올린합주"; HERE = "실사3D/비스트로FPV"
K = {"__file__": os.path.join(ROOT, DUO, "합주카메라.py")}; exec(open(K["__file__"], encoding="utf-8").read(), K)
G = {"__file__": os.path.join(ROOT, HERE, "경로.py"), "__name__": "x"}; exec(open(G["__file__"], encoding="utf-8").read(), G)
WHO = opt("--누구"); P = K["PEOPLE"][WHO]; F0, F1 = int(opt("--시작장")), int(opt("--끝장")); OUT = opt("--폴더"); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(DUO, P["자세"])); sc = bpy.context.scene
vp = "실사3D/바이올린재질.py"; VM = {"__file__": vp}; exec(open(vp, encoding="utf-8").read(), VM); VM["apply"](sc)
ns = {}; exec(open("실사3D/피부실감.py", encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], ns)
ns["apply_all"]("models/glb/" + P["모델"] + ".glb", mats={m for o in sc.objects if o.type == "MESH" and o.name.startswith("버스킹.") for m in o.data.materials if m}, blush=1.5)
BK = bpy.data.materials.new("검은플랫"); BK.use_nodes = True; _b = BK.node_tree.nodes["Principled BSDF"]
_b.inputs["Base Color"].default_value = (0.010, 0.009, 0.010, 1); _b.inputs["Roughness"].default_value = 0.8; _b.inputs["Specular IOR Level"].default_value = 0.1
for o in sc.objects:
    if o.type == "MESH" and "ballet_flats" in o.name:
        for k in range(len(o.data.materials)): o.data.materials[k] = BK
MA = P["옵션"] + ["--활", os.path.join(HERE, "활.json" if WHO == "A" else "활2.json")]
mopt = lambda k, d=None: MA[MA.index(k) + 1] if k in MA else d
mp = "실사3D/바이올린_움직임.py"; M = {"__file__": mp}; exec(open(mp, encoding="utf-8").read(), M); MOVE = M["setup"](sc, mopt)
c, s = math.cos(math.radians(P["돌림"])), math.sin(math.radians(P["돌림"])); x, y, z = P["자리"]
W = Matrix(((c, -s, 0, x), (s, c, 0, y), (0, 0, 1, z), (0, 0, 0, 1)))
SRC = [o for o in sc.objects if o.type in ("MESH", "CURVE") and not o.hide_render and o.visible_get()]
import time; t0 = time.time(); todo = [f for f in range(F0, F1 + 1, int(opt("--건너", "1"))) if not os.path.exists(f"{OUT}/{WHO}_{f:04d}.npz")]
base = f"{OUT}/{WHO}_기준.blend"; cnt_p = f"{OUT}/{WHO}_기준.npy"
for i, f in enumerate([F0] + todo if not os.path.exists(base) else todo):
    MOVE(f / G["FPS"] - G["LEAD"]); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    if not os.path.exists(base):
        col = bpy.data.collections.new("사람" + WHO); cnt = []
        for o in SRC:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
            n = bpy.data.objects.new(WHO + "_" + o.name, me); n.matrix_world = W @ o.matrix_world; col.objects.link(n); cnt.append(len(me.vertices))
        bpy.data.libraries.write(base + ".tmp", {col}, fake_user=True, compress=True); os.replace(base + ".tmp", base); np.save(cnt_p, np.array(cnt))
        for n in list(col.objects): me = n.data; bpy.data.objects.remove(n); bpy.data.meshes.remove(me)
        bpy.data.collections.remove(col); print(f"[{WHO}] 기준 저장, 물체 {len(cnt)}", flush=True); continue
    cnt = np.load(cnt_p); d = {}
    for k, o in enumerate(SRC):
        e = o.evaluated_get(dg); me = e.to_mesh(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); e.to_mesh_clear()
        assert len(v) == cnt[k] * 3, f"꼭짓점 수가 달라짐: {o.name}"
        d[f"v{k}"] = v; d[f"m{k}"] = np.array(W @ o.matrix_world, np.float32)
    np.savez(f"{OUT}/{WHO}_{f:04d}.tmp.npz", **d); os.replace(f"{OUT}/{WHO}_{f:04d}.tmp.npz", f"{OUT}/{WHO}_{f:04d}.npz")
    if i % 10 == 0: print(f"[{WHO}] 굳힘 {i + 1}/{len(todo)} 장 ({time.time() - t0:.0f}초)", flush=True)
print(f"[{WHO}] 굳히기 끝 ({time.time() - t0:.0f}초)", flush=True)
