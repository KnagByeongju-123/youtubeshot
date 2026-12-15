"""가닥 머리의 한쪽 옆머리가 비어 두피가 보일 때, 반대쪽(멀쩡한 쪽) 가닥을 좌우로 뒤집어 빈 자리에 심음
   (사용자 2026-12-15 '파인부분수정' — 14번 blunt_chin_bob_hair 오른쪽 귀 위 관자놀이가 비었음. 가닥빈곳.py 는 둘레가 다 차야 심어서 7올밖에 못 메움)
   뒤집은 뿌리 자리 둘레(--빈, 기본 5mm) 안에 뿌리가 없을 때만 심음 → 멀쩡한 곳은 그대로. 가르마가 있는 가운데(|x| < --가운데)는 건드리지 않음
   사용: .bpy_venv/bin/python -I 실사3D/가닥좌우채움.py -- <원본.blend> <결과.blend> --npz <원본.npz> <결과.npz> [--빈 0.005] [--가운데 0.03]"""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; src, dst = a[:2]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
bpy.ops.wm.open_mainfile(filepath=src); hair = bpy.data.objects["LongHair"]; old = hair.data; n = len(old.curves); NP = len(old.points) // n
P = np.zeros(n * NP * 3, np.float32); old.attributes["position"].data.foreach_get("vector", P); P = P.reshape(n, NP, 3).astype(np.float64)
rad0 = np.zeros(n * NP, np.float32); old.attributes["radius"].data.foreach_get("value", rad0); rad0 = rad0.reshape(n, NP)
BARE, MID = opt("--빈", 0.005), opt("--가운데", 0.03)
r = P[:, 0]; xc = opt("--중심x", 0.0)                                      # MPFB 인물은 x=0 이 몸 가운데 (뿌리 중앙값은 가르마 쪽으로 치우쳐 못 씀)
ctr = np.array([xc, *np.median(r[:, 1:], 0)]); dd = np.linalg.norm(r - ctr, axis=1); near = dd < np.quantile(dd, 0.85)   # 두피에서 멀리 뜬 뿌리는 베끼지 않음
def cells(p, s): g = np.floor(p / s).astype(np.int64); return (g[:, 0] + 5000) * 100000000 + (g[:, 1] + 5000) * 10000 + (g[:, 2] + 5000)
occ = np.unique(cells(r, BARE)); src_i = np.where((np.abs(r[:, 0] - xc) > MID) & near)[0]
M = P[src_i].copy(); M[:, :, 0] = 2 * xc - M[:, :, 0]; m0 = M[:, 0]
empty = np.ones(len(src_i), bool)
for dx in (-1, 0, 1):
    for dy in (-1, 0, 1):
        for dz in (-1, 0, 1): empty &= ~np.isin(cells(m0 + np.array([dx, dy, dz]) * BARE, BARE), occ)
idx = np.where(empty)[0]
_, first = np.unique(cells(m0[idx], 0.0012), return_index=True); idx = idx[first]          # 1.2mm 마다 하나 (겹쳐 심지 않게)
news = M[idx]; pk = src_i[idx]
side = np.sign(news[:, 0, 0] - xc); print(f"빈 자리에 {len(idx)}올 심음 (오른쪽 x>0: {(side > 0).sum()} · 왼쪽: {(side < 0).sum()})")
if not len(idx): sys.exit()
out = np.concatenate([P, news]); N2 = len(out); print(f"모두 {N2}올")
hc = bpy.data.hair_curves.new("LongHair"); hc.add_curves([NP] * N2); hc.position_data.foreach_set("vector", out.reshape(-1).astype(np.float32))
ra = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT"); ra.data.foreach_set("value", np.concatenate([rad0, rad0[pk]]).reshape(-1))
for m in old.materials: hc.materials.append(m)
hair.data = hc; bpy.data.hair_curves.remove(old); bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True); print("저장", dst)
if "--npz" in a:
    i = a.index("--npz"); z = np.load(a[i + 1], allow_pickle=True); zp = z["pts"].astype(np.float64); off = (zp[:, 0] - P[:, 0]).mean(0)   # npz 는 머리뼈 기준 자리
    np.savez_compressed(a[i + 2], pts=np.concatenate([zp, news + off]).astype(np.float16), **{k: z[k] for k in z.files if k != "pts"}); print("가닥 저장", a[i + 2])
