"""가닥 머리 한쪽을 귀 뒤로 넘김 + 양쪽 관자놀이 잔머리 (사용자 2026-12-10 '오른쪽 머리카락도 귀 뒤로 넘겨줘' · '양쪽 관자놀이에도 잔머리 조금 넣어서 어색하지 않게')
   --쪽 -x(인물 오른쪽)|+x : 그쪽으로 늘어진 가닥 가운데 귀 앞·귀 위를 지나는 것을, 관자놀이 높이부터 서서히 뒤로 밀어 귀 뒤로 보냄 → 몸(귀·목)을 뚫지 않게 밖으로.
     (좌우로 뒤집어 심는 방법은 가르마가 한쪽으로 치우친 머리에선 양쪽 다 귀를 덮어 못 씀)
   --잔머리 N : 양쪽 관자놀이 뿌리 가닥의 뿌리 쪽 2~4.5cm 만 베껴 3mm 옆에 심음(같은 결로 누운 짧은 머리)
   자리 값은 머리뼈 뿌리 기준 m (가닥머리.npz 그대로). blend 의 LongHair 와 npz 를 함께 고침.
   사용: .bpy_venv/bin/python -I 실사3D/가닥귀뒤.py -- <원본.blend> <원본.npz> <결과.blend> <결과.npz> [--쪽 -x] [--귀뒤y 0.0] [--잔머리 1200]"""
import bpy, sys, numpy as np, mathutils
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--") + 1:]; src, npz_in, dst, npz_out = a[:4]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
sd = 1.0 if opt("--쪽", "-x") == "+x" else -1.0; YB = float(opt("--귀뒤y", 0.0)); ZT = float(opt("--시작높이", 0.062)); Z0, Z1 = 0.0, 0.06; XE = 0.055
z = np.load(npz_in); P = z["pts"].astype(np.float64); n, NP, _ = P.shape; rng = np.random.default_rng(31)
bpy.ops.wm.open_mainfile(filepath=src)
hair = bpy.data.objects["LongHair"]; arm = hair.parent; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
hw = np.array(arm.matrix_world @ arm.pose.bones[hair.parent_bone].head)
V, F = [], []
for o in bpy.context.scene.objects:
    if o.type != "MESH" or o.hide_render or any(k in o.name.lower() for k in ("eye", "lash", "brow", "teeth", "tongue", "high-poly")): continue
    m = o.evaluated_get(dg).to_mesh(); b0 = len(V)
    V += [tuple(np.array(o.matrix_world @ v.co) - hw) for v in m.vertices]; F += [tuple(b0 + i for i in p.vertices) for p in m.polygons]
    o.evaluated_get(dg).to_mesh_clear()
bvh = BVHTree.FromPolygons(V, F); out = P.copy(); nt = 0
for i in range(n):
    p = out[i]
    if p[-1, 0] * sd <= 0: continue
    band = (p[:, 2] > Z0) & (p[:, 2] < Z1) & (p[:, 0] * sd > XE)
    if not band.any(): continue
    dy = YB + rng.uniform(0.0, 0.012) - p[band, 1].min()
    if dy <= 0: continue
    w = np.clip((ZT - p[:, 2]) / 0.025, 0, 1); w = w * w * (3 - 2 * w); p[:, 1] += dy * w
    for j in np.nonzero(w > 0)[0]:
        l, nr, _, dd = bvh.find_nearest(mathutils.Vector(p[j]), 0.05)
        if l is None: continue
        dv = p[j] - np.array(l); nn = np.array(nr)
        if dv @ nn < 0.003: p[j] = np.array(l) + nn * (0.003 + rng.uniform(0, 0.004))
    for _ in range(2): p[1:-1] = p[1:-1] * 0.5 + (p[:-2] + p[2:]) * 0.25
    nt += 1
print(f"귀 뒤로 넘긴 가닥 {nt}올 ({opt('--쪽', '-x')} 쪽)")
K = int(opt("--잔머리", 1200)); idx = np.arange(n)
if K > 0:
    r = out[:, 0]; ctr = r.mean(0) - np.array([0, 0, 0.05]); cand = np.nonzero((np.abs(r[:, 0]) > np.percentile(np.abs(r[:, 0]), 75)) & (r[:, 1] < np.percentile(r[:, 1], 40)))[0]
    pick = rng.choice(cand, K); L = rng.uniform(0.02, 0.045, K); sh = np.zeros((K, NP, 3)); tt = np.linspace(0, 1, NP)
    for k, i in enumerate(pick):
        seg = np.linalg.norm(np.diff(out[i], axis=0), axis=1); cum = np.r_[0, np.cumsum(seg)]
        for c in range(3): sh[k, :, c] = np.interp(tt * min(L[k], cum[-1]), cum, out[i, :, c])
    un = r[pick] - ctr; un /= np.linalg.norm(un, axis=1, keepdims=True); jit = rng.normal(0, 0.003, (K, 3)); jit -= un * (jit * un).sum(1, keepdims=True)
    sh += (jit + un * 0.0006)[:, None, :]; out = np.concatenate([out, sh]); idx = np.concatenate([idx, pick]); print(f"관자놀이 잔머리 {K}올")
TF = int(opt("--관자메움", 3000))                                       # 관자놀이 머리선이 빗살처럼 줄무늬로 성긴 곳 메움(사용자 2026-12-10 '여기 부분 정리'): 그 자리를 지나는 가닥을 4mm 쯤 흩어 베껴 심음
if TF > 0:
    q_ = out[:n]; inbox = ((np.abs(q_[:, :, 0]) > 0.05) & (q_[:, :, 1] > -0.065) & (q_[:, :, 1] < -0.005) & (q_[:, :, 2] > 0.035) & (q_[:, :, 2] < 0.095)).any(1)
    cand = np.nonzero(inbox)[0]
    if len(cand):
        pick = rng.choice(cand, TF); ctr_ = out[:n, 0].mean(0) - np.array([0, 0, 0.05]); un = out[pick, 0] - ctr_; un /= np.linalg.norm(un, axis=1, keepdims=True)
        jit = rng.normal(0, 0.004, (TF, 3)); jit -= un * (jit * un).sum(1, keepdims=True)
        out = np.concatenate([out, out[pick] + jit[:, None, :] + (un * 0.0005)[:, None, :]]); idx = np.concatenate([idx, pick]); print(f"관자놀이 메움 {TF}올 (그 자리 가닥 {len(cand)}올에서)")
FF = int(opt("--이마메움", 900))                                       # 가르마 옆 이마 머리선이 성겨 살이 비치고 맨 아래 가닥이 줄처럼 보이는 곳 메움(사용자 2026-12-10 '앞머리 관자놀이 부분만 깔끔하게'): 숱이 적은 쪽(+x) 이마 앞을 지나는 가닥을 3mm 쯤 흩어 베낌
if FF > 0:
    q_ = out[:n]; cand = np.nonzero((((q_[:, :, 0] > 0.0) & (q_[:, :, 0] < 0.07) & (q_[:, :, 1] < -0.06) & (q_[:, :, 2] > 0.088) & (q_[:, :, 2] < 0.115)).sum(1) >= 3) & ~((q_[:, :, 1] < -0.06) & (q_[:, :, 2] < 0.086) & (np.abs(q_[:, :, 0]) < 0.055)).any(1) & (q_[:, :, 2].max(1) < q_[:, 0, 2] + 0.008))[0]
    if len(cand):
        pick = rng.choice(cand, FF); ctr_ = out[:n, 0].mean(0) - np.array([0, 0, 0.05]); un = out[pick, 0] - ctr_; un /= np.linalg.norm(un, axis=1, keepdims=True)
        jit = rng.normal(0, 0.003, (FF, 3)); jit -= un * (jit * un).sum(1, keepdims=True)
        out = np.concatenate([out, out[pick] + jit[:, None, :] + (un * 0.0004)[:, None, :]]); idx = np.concatenate([idx, pick]); print(f"이마 머리선 메움 {FF}올 (그 자리 가닥 {len(cand)}올에서)")
G = int(opt("--귀앞", 500))                                             # 애교머리(양쪽, 사용자 2026-12-10 '여기에도 얼굴에 붙지 않게 머리카락 추가'): 관자놀이 머리선에서 귀 앞으로 휘어 턱선 높이까지,
if G > 0:                                                               #   몇 묶음으로 모여 얼굴에서 5~10mm 떠서 늘어짐(뿌리와 끝만 가깝게)
    r = out[:n, 0]; side = np.abs(r[:, 0]) > np.percentile(np.abs(r[:, 0]), 70); fr = r[:, 1] < np.percentile(r[:, 1], 30)
    cand = np.nonzero(side & fr & (r[:, 2] < np.percentile(r[side & fr, 2], 60)))[0]; gs = np.zeros((G, NP, 3)); ok = np.ones(G, bool); pick = np.zeros(G, int)
    YE = float(opt("--귀앞y", -0.022)); ZE = float(opt("--끝높이", -0.035))
    cl = {s_: [(rng.choice(cand[r[cand, 0] * s_ > 0]), rng.uniform(0.006, 0.010), rng.normal(0, 0.004)) for _ in range(3)] for s_ in (-1.0, 1.0)}
    for k in range(G):
        s_ = 1.0 if k % 2 else -1.0; ci, gap, dy_ = cl[s_][rng.integers(3)]; pick[k] = ci
        q0 = out[ci, 0] + rng.normal(0, 0.0025, 3); z1 = ZE + rng.normal(0, 0.008); gp = gap + rng.normal(0, 0.0015)
        for j, t in enumerate(np.linspace(0, 1, NP)):
            zq = q0[2] + (z1 - q0[2]) * t; e = min(1.0, t / 0.4); e = e * e * (3 - 2 * e); yq = q0[1] + (YE + dy_ - q0[1]) * e
            l, *_ = bvh.ray_cast(mathutils.Vector((s_ * 0.3, yq, zq)), mathutils.Vector((-s_, 0, 0)), 0.3)
            if l is None: ok[k] = False; break
            gs[k, j] = (l.x + s_ * (0.0012 + gp * np.sin(np.pi * min(1.0, t / 0.75) * 0.5) - 0.004 * max(0.0, t - 0.8) / 0.2), yq, zq)
    gs = gs[ok]; pick = pick[ok]
    for _ in range(4): gs[:, 1:-1] = gs[:, 1:-1] * 0.5 + (gs[:, :-2] + gs[:, 2:]) * 0.25
    out = np.concatenate([out, gs]); idx = np.concatenate([idx, pick]); print(f"애교머리 {len(gs)}올")
if opt("--관자정리", "1") != "0":                                       # 관자놀이 머리선 정리(사용자 2026-12-10 '정렬하든지 잔머리 추가하든지'): 머리선 앞으로 드문드문 삐져나와 빗살처럼 보이는 가닥을 걷어내고,
    ng = len(gs) if G > 0 else 0; nb = len(out) - ng; r = out[:nb, 0]   #   머리선 가장자리에 아래·뒤로 누운 짧은 잔머리(1.2~3cm)를 심어 경계를 부드럽게
    tm = (np.abs(r[:, 0]) > 0.03) & (r[:, 1] < -0.01) & (r[:, 2] > 0.0) & (r[:, 2] < 0.10); ti = np.nonzero(tm)[0]
    key = {}; cell = 0.004
    for i in ti: key.setdefault((r[i, 0] > 0, int(np.floor(r[i, 1] / cell)), int(np.floor(r[i, 2] / cell))), []).append(i)
    def near(i, front=False):
        c = 0; a_, b_ = int(np.floor(r[i, 1] / cell)), int(np.floor(r[i, 2] / cell))
        for da in (-2, -1, 0, 1, 2):
            for db in (-2, -1, 0, 1, 2):
                for j in key.get((r[i, 0] > 0, a_ + da, b_ + db), ()):
                    d2 = (r[j, 1] - r[i, 1]) ** 2 + (r[j, 2] - r[i, 2]) ** 2
                    if d2 < 0.006 ** 2 and (not front or r[j, 1] < r[i, 1] - 0.0015): c += 1
        return c
    cnt = np.array([near(i) for i in ti]); thin = ti[cnt < int(opt("--성김", 26))]; keep = np.ones(len(out), bool); keep[thin] = False
    edge = [i for i in ti[cnt >= 26] if near(i, True) < 6 and r[i, 2] < 0.085 and r[i, 1] > -0.085]; BN = int(opt("--머리선잔머리", 450)); bs = []; bp = []
    for k in range(BN if edge else 0):
        i = edge[rng.integers(len(edge))]; s_ = 1.0 if r[i, 0] > 0 else -1.0; L = rng.uniform(0.007, 0.018); ang = rng.normal(0.35, 0.45)
        dv = np.array([0.0, np.sin(ang), -np.cos(ang)]); q = out[i, 0] + np.array([0, rng.uniform(-0.004, 0.001), rng.normal(0, 0.005)]); row = []
        for t in np.linspace(0, 1, NP):
            l, nr, _, _ = bvh.find_nearest(mathutils.Vector(q + dv * L * t + np.array([0, 0, -0.004 * t * t])), 0.05)
            if l is None: break
            row.append(np.array(l) + np.array(nr) * (0.0008 + 0.0025 * t))
        if len(row) == NP: bs.append(row); bp.append(i)
    bp = idx[np.array(bp, int)] if bp else bp; out = out[keep]; idx = idx[keep]
    if bs:
        bs = np.array(bs)
        for _ in range(2): bs[:, 1:-1] = bs[:, 1:-1] * 0.5 + (bs[:, :-2] + bs[:, 2:]) * 0.25
        out = np.concatenate([out, bs]); idx = np.concatenate([idx, np.array(bp)])
    print(f"관자 머리선 정리: 삐져나온 가닥 {len(thin)}올 걷어냄, 머리선 잔머리 {len(bs)}올 (가장자리 뿌리 {len(edge)}곳)")
old = hair.data; rad0 = np.zeros(n * NP, np.float32); old.attributes["radius"].data.foreach_get("value", rad0); rad0 = rad0.reshape(n, NP)
hc = bpy.data.hair_curves.new("LongHair"); hc.add_curves([NP] * len(out)); hc.position_data.foreach_set("vector", (out + hw).reshape(-1).astype(np.float32))
ra = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT"); ra.data.foreach_set("value", rad0[idx].reshape(-1))
for m in old.materials: hc.materials.append(m)
hair.data = hc; bpy.data.hair_curves.remove(old)
bpy.ops.wm.save_as_mainfile(filepath=dst); print("저장", dst)
np.savez_compressed(npz_out, pts=out.astype(np.float16), height=z["height"], span=z["span"], cfg=z["cfg"]); print("가닥 저장", npz_out)
