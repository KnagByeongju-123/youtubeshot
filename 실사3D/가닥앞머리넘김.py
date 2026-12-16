"""가닥 머리의 앞머리를 옆으로 넘겨 눈이 보이게 함 (사용자 2026-12-11 '앞머리 옆으로 넘겨서 눈 보이게 해줘' — bob02 단발이 한쪽 눈을 덮었음)
   눈(eye 메시) 자리를 재서, 눈 앞(눈썹 위 ~ 눈 아래)을 지나는 가닥만 골라 그 가닥이 흘러가던 쪽(바깥)으로 눈꼬리 밖까지 밀어 냄.
   미는 양은 눈썹 위부터 서서히 커짐(이마 위 뿌리·가르마는 그대로) → 관자놀이 쪽으로 쓸어 넘긴 모양. 몸(이마·볼)을 뚫지 않게 살 밖으로 꺼냄.
   자리 값은 머리뼈 뿌리 기준 m (가닥머리.npz 그대로). blend 의 LongHair 와 npz 를 함께 고침.
   사용: .bpy_venv/bin/python -I 실사3D/가닥앞머리넘김.py -- <원본.blend> <원본.npz> <결과.blend> <결과.npz> [--여유 0.012] [--위 0.045] [--아래 0.03] [--받침색 r,g,b] [--볼만(이마 앞머리는 두고 볼 앞 가닥만, 그때 --위 0.0 쯤)]"""
import bpy, sys, numpy as np, mathutils
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; src, npz_in, dst, npz_out = a[:4]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
MARGIN, UP, DOWN = opt("--여유", 0.012), opt("--위", 0.045), opt("--아래", 0.03)
CHEEK = "--볼만" in a     # 이마 앞머리는 그대로, 눈 아래 볼 앞을 지나는 가닥만 (사용자 2026-12-16 1번 '얼굴쪽 머리카락 정리' — 이마까지 넘기면 두피 덮개가 드러났음)
z = np.load(npz_in); P = z["pts"].astype(np.float64); n, NP, _ = P.shape; rng = np.random.default_rng(7)
bpy.ops.wm.open_mainfile(filepath=src)
hair = bpy.data.objects["LongHair"]; arm = hair.parent; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
hw = np.array(arm.matrix_world @ arm.pose.bones[hair.parent_bone].head)
V, F, EYE = [], [], []
for o in bpy.context.scene.objects:
    if o.type != "MESH" or o.hide_render: continue
    nm = o.name.lower()
    if ("high-poly" in nm or "eye" in nm) and not any(k in nm for k in ("lash", "brow")):   # MPFB 눈 = high-poly
        m = o.evaluated_get(dg).to_mesh(); EYE += [np.array(o.matrix_world @ v.co) - hw for v in m.vertices]; o.evaluated_get(dg).to_mesh_clear(); continue
    if any(k in nm for k in ("lash", "brow", "teeth", "tongue", "high-poly", "머리밑")): continue
    m = o.evaluated_get(dg).to_mesh(); b0 = len(V)
    V += [tuple(np.array(o.matrix_world @ v.co) - hw) for v in m.vertices]; F += [tuple(b0 + i for i in p.vertices) for p in m.polygons]
    o.evaluated_get(dg).to_mesh_clear()
EYE = np.array(EYE); bvh = BVHTree.FromPolygons(V, F)
ze = float(np.median(EYE[:, 2])); xo = float(np.abs(EYE[:, 0]).max()); yf = float(EYE[:, 1].min())
print(f"눈 높이 {ze:.3f}, 눈 바깥 x ±{xo:.3f}, 눈 앞 y {yf:.3f}")
XT = xo + MARGIN                                                        # 이 바깥으로 밀어 냄
out = P.copy(); nt = 0
for i in range(n):
    p = out[i]
    cov = (p[:, 2] > ze - DOWN) & (p[:, 2] < (ze - 0.012 if CHEEK else ze + 0.025)) & (np.abs(p[:, 0]) < XT) & (p[:, 1] < yf + 0.02)
    if not cov.any(): continue
    sd = np.sign(p[cov, 0].mean() - p[0, 0]) or np.sign(p[cov, 0].mean()) or 1.0   # 가닥이 흘러가던 쪽
    need = XT - (p[cov, 0] * sd).min()
    if need <= 0: continue
    w = np.clip((ze + UP - p[:, 2]) / (UP - 0.005), 0, 1); w = w * w * (3 - 2 * w)   # 눈썹 위부터 서서히
    j0 = int(np.argmax(w > 0)); w[:j0] = 0; w[j0:] = np.maximum.accumulate(w[j0:])        # 한 번 밀리기 시작하면 끝까지
    lo = np.clip(1 - (ze - DOWN - p[:, 2]) / 0.15, 0.55, 1.0); w = w * lo   # 눈 아래로는 덜 밀어 머리끝이 옆으로 퍼지지 않게
    p[:, 0] += sd * (need + rng.uniform(0, 0.006)) * w
    p[:, 1] -= 0.004 * w                                                 # 살짝 앞으로 띄움
    for j in np.nonzero(w > 0)[0]:
        l, nr, _, dd = bvh.find_nearest(mathutils.Vector(p[j]), 0.05)
        if l is None: continue
        dv = p[j] - np.array(l); nn = np.array(nr)
        if dv @ nn < 0.003: p[j] = np.array(l) + nn * (0.003 + rng.uniform(0, 0.004))
    for _ in range(2): p[1:-1] = p[1:-1] * 0.5 + (p[:-2] + p[2:]) * 0.25
    nt += 1
print(f"옆으로 넘긴 가닥 {nt}올 / {n}")
# 얼굴 위에서 끝나는 짧은 조각 지움(사용자 2026-12-11 '조각이 남음' — 이마 가르마 옆·볼·목 앞에 짧은 털 뭉치)
e = out[:, -1]; Ls = np.linalg.norm(np.diff(out, axis=1), axis=2).sum(1)
face = (np.abs(e[:, 0]) < XT + 0.035) & (e[:, 2] > ze - 0.075) & (e[:, 2] < (ze - 0.012 if CHEEK else ze + 0.07)) & (e[:, 1] < yf + 0.035)
neck = (Ls < 0.06) & (e[:, 2] < ze - 0.09) & (np.abs(e[:, 0]) < 0.075)
if CHEEK:   # 볼만: 밀면 볼 옆에 뭉쳤음(2026-12-16) → 볼 앞(눈 바깥선 + 1cm 안, 눈 아래 ~ 턱 위)을 지나는 가닥은 뺌
    q = P; inb = (q[:, :, 2] > ze - 0.095) & (q[:, :, 2] < ze - 0.012) & (np.abs(q[:, :, 0]) < xo + 0.01) & (q[:, :, 1] < yf + 0.03)
    face = face | inb.any(1); out = P.copy()   # 미는 것은 쓰지 않음
keep = ~(face | neck); print(f"얼굴 위 조각 {int(face.sum())}올 · 목 앞 짧은 조각 {int(neck.sum())}올 지움")

if "--받침색" in a:                                                     # 두피 덮개(머리밑) 색을 보이는 머리색에 맞춤 — 가르마 사이로 비침
    cc = [float(x) for x in a[a.index("--받침색") + 1].split(",")]
    for ob in bpy.data.objects:
        if ob.name.startswith("머리밑"):
            for mt in ob.data.materials:
                b = next((nd for nd in mt.node_tree.nodes if nd.type == "BSDF_PRINCIPLED"), None)
                if b: b.inputs["Base Color"].default_value = cc + [1]
old = hair.data; rad0 = np.zeros(n * NP, np.float32); old.attributes["radius"].data.foreach_get("value", rad0)
out = out[keep]; rad0 = rad0.reshape(n, NP)[keep].reshape(-1)
hc = bpy.data.hair_curves.new("LongHair"); hc.add_curves([NP] * len(out)); hc.position_data.foreach_set("vector", (out + hw).reshape(-1).astype(np.float32))
ra = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT"); ra.data.foreach_set("value", rad0)
for m in old.materials: hc.materials.append(m)
hair.data = hc; bpy.data.hair_curves.remove(old)
bpy.ops.wm.save_as_mainfile(filepath=dst); print("저장", dst)
np.savez_compressed(npz_out, pts=out.astype(np.float16), height=z["height"], span=z["span"], cfg=z["cfg"]); print("가닥 저장", npz_out)
