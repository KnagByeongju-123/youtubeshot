"""가닥 머리의 관자놀이 머리선을 선에 맞춰 다듬음 (사용자 2026-12-10 '다듬어줘' — 옆얼굴에 그은 선 앞으로 튀어나온 머리 뭉치를 없앰)
   옆에서 본 선(머리뼈 기준 y,z 두 점: 이마 쪽 → 귀 위쪽)보다 얼굴 쪽(앞)으로 나온 점이 있는 가닥을 그쪽(+x/-x)에서 지움
   사용: .bpy_venv/bin/python -I 실사3D/가닥선자르기.py -- <원본.blend> <원본.npz> <결과.blend> <결과.npz> [--쪽 +x] [--선 " -0.079,0.103,-0.046,0.061"] [--여유 0.002]"""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; src, npz_in, dst, npz_out = a[:4]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
sd = -1.0 if opt("--쪽", "+x") == "-x" else 1.0; y0, z0, y1, z1 = [float(v) for v in opt("--선", "-0.079,0.103,-0.046,0.061").split(",")]; mg = float(opt("--여유", 0.002))
z = np.load(npz_in); P = z["pts"].astype(np.float64); n, NP, _ = P.shape
yl = y0 + (y1 - y0) * (P[:, :, 2] - z0) / (z1 - z0)
bad = ((P[:, :, 0] * sd > 0.035) & (P[:, :, 2] < z0 - 0.004) & (P[:, :, 2] > z1) & (P[:, :, 1] < yl - mg)).any(1)
keep = ~bad; print(f"선 앞으로 나온 가닥 {int(bad.sum())}올 지움 → {int(keep.sum())}올")
bpy.ops.wm.open_mainfile(filepath=src); hair = bpy.data.objects["LongHair"]; old = hair.data
pos = np.zeros(n * NP * 3, np.float32); old.attributes["position"].data.foreach_get("vector", pos); rad = np.zeros(n * NP, np.float32); old.attributes["radius"].data.foreach_get("value", rad)
hc = bpy.data.hair_curves.new("LongHair"); hc.add_curves([NP] * int(keep.sum())); hc.position_data.foreach_set("vector", pos.reshape(n, NP, 3)[keep].reshape(-1))
ra = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT"); ra.data.foreach_set("value", rad.reshape(n, NP)[keep].reshape(-1))
for m in old.materials: hc.materials.append(m)
hair.data = hc; bpy.data.hair_curves.remove(old); bpy.ops.wm.save_as_mainfile(filepath=dst)
np.savez_compressed(npz_out, pts=P[keep].astype(np.float16), height=z["height"], span=z["span"], cfg=z["cfg"]); print("저장", dst, npz_out)
