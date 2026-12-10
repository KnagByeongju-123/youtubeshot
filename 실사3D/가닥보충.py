"""가닥 머리에서 숱이 부족한 곳에 조금씩 더 심음 (사용자 2026-12-10 '머리카락이 부족한 부분은 조금씩 심어서 맞춰줘')
   뿌리끼리의 거리로 숱을 재서(둘레 7mm 안 뿌리 수) 성긴 곳 · 가르마 · 이마 머리선 · 관자놀이의 가닥을 2~3mm 옆에 베껴 심음(같은 결로 흐름).
   blend 의 LongHair 와 .가닥머리.npz 를 함께 고침.
   사용: .bpy_venv/bin/python -I 실사3D/가닥보충.py -- <원본.blend> <원본.가닥머리.npz> <결과.blend> <결과.npz> [--더 5000] [--옮김 0.0025]"""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; src, npz_in, dst, npz_out = a[:4]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
z = np.load(npz_in); P = z["pts"].astype(np.float64); n, NP, _ = P.shape; r = P[:, 0]; rng = np.random.default_rng(11)
ctr = r.mean(0) - np.array([0, 0, 0.05])
g = np.floor(r / 0.007).astype(int); key = g[:, 0] * 1000003 + g[:, 1] * 1009 + g[:, 2]            # 7mm 칸마다 뿌리 수 = 숱
u, inv, cnt = np.unique(key, return_inverse=True, return_counts=True); dens = cnt[inv].astype(float); med = np.median(dens)
front = r[:, 1] < np.percentile(r[:, 1], 18); part = (np.abs(r[:, 0] - np.median(r[:, 0])) < 0.012) & (r[:, 1] < ctr[1] + 0.03)
temple = (np.abs(r[:, 0]) > np.percentile(np.abs(r[:, 0]), 80)) & (r[:, 1] < ctr[1])
w = np.clip(med - dens, 0, None) / med * 3.0 + 1.5 * front + 2.0 * part + 1.5 * temple + 0.15
def plant(mask_w, M, sig, toward_part=0.0):
    pick = rng.choice(n, M, p=mask_w / mask_w.sum()); un = r[pick] - ctr; un /= np.linalg.norm(un, axis=1, keepdims=True)
    jit = rng.normal(0, sig, (M, 3)); jit -= un * (jit * un).sum(1, keepdims=True)                  # 두피 면을 따라서만 옮김
    if toward_part: jit[:, 0] = (xp - r[pick, 0]) * rng.uniform(0.3, 1.0, M) * toward_part            # 가르마 틈 안쪽으로 당겨 심음
    return pick, P[pick] + jit[:, None, :] + (un * 0.0005)[:, None, :]
xp = float(np.median(r[:, 0])); M = int(opt("--더", 5000))
groups = [plant(w, M, opt("--옮김", 0.0025)),
          plant(part.astype(float) + 1e-9, int(opt("--가르마", 2500)), 0.002, 0.85),
          plant(temple.astype(float) * (r[:, 1] < np.percentile(r[:, 1], 45)) + 1e-9, int(opt("--관자", 3000)), 0.005)]
pick = np.concatenate([g_[0] for g_ in groups]); new = np.concatenate([g_[1] for g_ in groups]); M = len(pick)
out = np.concatenate([P, new]); N2 = len(out)
print(f"숱 중간값 {med:.0f}개/칸 · 성긴 곳 {int((dens < med * 0.6).sum())}올 둘레 · 더 심음 {M}올 (앞머리선 {int(front[pick].sum())} · 가르마 {int(part[pick].sum())} · 관자놀이 {int(temple[pick].sum())}) → 모두 {N2}올")
bpy.ops.wm.open_mainfile(filepath=src)
hair = bpy.data.objects["LongHair"]; arm = hair.parent; bpy.context.view_layer.update()
hw = np.array(arm.matrix_world @ arm.pose.bones[hair.parent_bone].head); old = hair.data
rad0 = np.zeros(n * NP, np.float32); old.attributes["radius"].data.foreach_get("value", rad0); rad0 = rad0.reshape(n, NP)
hc = bpy.data.hair_curves.new("LongHair"); hc.add_curves([NP] * N2); hc.position_data.foreach_set("vector", (out + hw).reshape(-1).astype(np.float32))
ra = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT"); ra.data.foreach_set("value", np.concatenate([rad0, rad0[pick]]).reshape(-1))
for m in old.materials: hc.materials.append(m)
hair.data = hc; bpy.data.hair_curves.remove(old)
bpy.ops.wm.save_as_mainfile(filepath=dst); print("저장", dst)
np.savez_compressed(npz_out, pts=out.astype(np.float16), height=z["height"], span=z["span"], cfg=z["cfg"]); print("가닥 저장", npz_out)
