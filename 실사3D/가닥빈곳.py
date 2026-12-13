"""가닥 머리의 '빈 곳'(뿌리가 아예 없어 두피가 드러난 곳)에 머리카락을 심음 (사용자 2026-12-11 '머리 빈곳 머리카락 추가' — 2번 정수리 가르마 옆 살색 자국)
   가닥보충.py 는 있는 가닥 2~3mm 옆에 베껴 심어 숱만 늘림 → 몇 cm 짜리 빈 곳은 못 메움. 여기선 뿌리가 없는 두피 자리를 찾아(둘레엔 머리가 있어야 함 = 머리선 안쪽)
   가장 가까운 가닥을 그 자리로 옮겨 심음(같은 결). 자세 .blend 든 인물 .blend 든 LongHair 가 있으면 됨. npz 를 주면 같이 고침
   사용: .bpy_venv/bin/python -I 실사3D/가닥빈곳.py -- <원본.blend> <결과.blend> [--npz <원본.npz> <결과.npz>] [--빈 0.004 (이만큼 안에 뿌리가 없으면 빈 곳)] [--간격 0.0012] [--둘레 0.03] [--위만 0.5 (뿌리 높이 위쪽 이 비율만)]"""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; src, dst = a[:2]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
bpy.ops.wm.open_mainfile(filepath=src); hair = bpy.data.objects["LongHair"]; old = hair.data; n = len(old.curves); NP = len(old.points) // n
P = np.zeros(n * NP * 3, np.float32); old.attributes["position"].data.foreach_get("vector", P); P = P.reshape(n, NP, 3).astype(np.float64)
rad0 = np.zeros(n * NP, np.float32); old.attributes["radius"].data.foreach_get("value", rad0); rad0 = rad0.reshape(n, NP)
BARE, STEP, RING, TOP = opt("--빈", 0.004), opt("--간격", 0.0012), opt("--둘레", 0.03), opt("--위만", 0.5)
rng = np.random.default_rng(3); picks = []; news = []
def cells(p, s): g = np.floor(p / s).astype(np.int64); return (g[:, 0] + 5000) * 100000000 + (g[:, 1] + 5000) * 10000 + (g[:, 2] + 5000)
for it in range(4):                                                      # 빈 곳 가장자리부터 안쪽으로 네 번
    allP = np.concatenate([P] + news) if news else P; src_i = np.concatenate([np.arange(n)] + picks) if picks else np.arange(n)
    r = allP[:, 0]; ctr = r.mean(0) - np.array([0, 0, 0.05]); zmin = np.quantile(P[:, 0, 2], 1 - TOP)
    K = 6; pick = np.repeat(np.arange(len(r)), K); un = r[pick] - ctr; rr = np.linalg.norm(un, axis=1, keepdims=True); un /= rr
    jit = rng.normal(0, 1, (len(pick), 3)); jit -= un * (jit * un).sum(1, keepdims=True); jit /= np.linalg.norm(jit, axis=1, keepdims=True) + 1e-9
    c = r[pick] + jit * rng.uniform(BARE * 1.05, BARE * 2.5, (len(pick), 1)); c = ctr + (c - ctr) / np.linalg.norm(c - ctr, axis=1, keepdims=True) * rr   # 두피 면을 따라
    occ = np.unique(cells(r, BARE)); bare = np.ones(len(c), bool)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1): bare &= ~np.isin(cells(c + np.array([dx, dy, dz]) * BARE, BARE), occ)
    keep = bare & (c[:, 2] > zmin)
    # 머리선 안쪽인지: 둘레(RING) 여덟 방향 가운데 여섯 넘게 머리가 있어야 (이마·목덜미 바깥으로 번지지 않게)
    occR = np.unique(cells(r, RING / 2)); idx = np.where(keep)[0]; cnt = np.zeros(len(idx), int)
    uk = un[idx]; t1 = np.cross(uk, np.array([0, 0, 1.0])); t1 /= np.linalg.norm(t1, axis=1, keepdims=True) + 1e-9; t2 = np.cross(uk, t1)
    for k in range(8):
        d = (np.cos(k * np.pi / 4) * t1 + np.sin(k * np.pi / 4) * t2) * RING; cnt += np.isin(cells(c[idx] + d, RING / 2), occR)
    idx = idx[cnt >= 7]
    if not len(idx): break
    _, first = np.unique(cells(c[idx], STEP), return_index=True); idx = idx[first]   # 간격마다 하나
    new = allP[pick[idx]] + (c[idx] - r[pick[idx]])[:, None, :]; news.append(new); picks.append(src_i[pick[idx]]); print(f"{it + 1}번째: {len(idx)}올 심음")
if not news: print("빈 곳 없음"); sys.exit()
out = np.concatenate([P] + news); pk = np.concatenate(picks); N2 = len(out); print(f"모두 {N2 - n}올 더 → {N2}올")
hc = bpy.data.hair_curves.new("LongHair"); hc.add_curves([NP] * N2); hc.position_data.foreach_set("vector", out.reshape(-1).astype(np.float32))
ra = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT"); ra.data.foreach_set("value", np.concatenate([rad0, rad0[pk]]).reshape(-1))
for m in old.materials: hc.materials.append(m)
hair.data = hc; bpy.data.hair_curves.remove(old); bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True); print("저장", dst)
if "--npz" in a:
    i = a.index("--npz"); z = np.load(a[i + 1], allow_pickle=True); zp = z["pts"].astype(np.float64); off = (zp[:, 0] - P[:, 0]).mean(0)   # npz 는 머리뼈 기준 자리
    np.savez_compressed(a[i + 2], pts=np.concatenate([zp, np.concatenate(news) + off]).astype(np.float16), **{k: z[k] for k in z.files if k != "pts"}); print("가닥 저장", a[i + 2])
