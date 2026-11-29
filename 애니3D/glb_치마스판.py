"""치마를 늘어나는 스판 천처럼 — 다리를 들면 치마 옆이 갈라지거나 펄럭이지 않고 두 다리 사이로 늘어나며 허벅지를 감쌈 (사용자 2026-11-29 '치마는 스판 재질로 늘어날 수 있는 느낌으로')
   ① 치마 끝 높이: 아래(맨살 다리)에서 올라가며 다리 무게가 처음 0.97 아래로 내려가는 곳
   ② 치마 천(몸통·다리 뼈에만 붙고 다리 무게 < 0.97, 치마 끝 ~ 엉덩관절):
      위아래 = 엉덩관절 0 → 치마 끝 100% 다리 (--굽음 지수, 기본 0.8: 1 보다 작으면 아래쪽이 빨리 다리를 따라 허벅지에 붙음)
      좌우 = 그 높이 치마 폭 전체에 걸쳐 왼·오른 다리를 고르게 섞음 (가운데 반반) → 한쪽 다리를 들면 가운데 천이 늘어남
   ③ 치마 속(같은 높이·같은 방향에서 가장 바깥 점보다 키 1.2% 넘게 안쪽 — 다리 살·안감): 바로 바깥 치마 천의 무게를 그대로 → 천과 같이 움직여 천을 뚫고 비치지 않음
   ④ 바뀐 곳은 이웃끼리 고르게
   사용: python 애니3D/glb_치마스판.py <입력.glb> <결과.glb> [--굽음 0.8]"""
import sys, os
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(__file__)); import glbio

a = sys.argv[1:]; src, dst = a[0], a[1]
EXP = float(a[a.index("--굽음") + 1]) if "--굽음" in a else 0.8
j, views = glbio.load(src); nodes = j["nodes"]
sk = j["skins"][0]; names = [nodes[q]["name"] for q in sk["joints"]]; JI = {nm: k for k, nm in enumerate(names)}
ibm = glbio.get(j, views, sk["inverseBindMatrices"]).reshape(-1, 4, 4); JP = {nm: np.linalg.inv(m.T)[:3, 3] for nm, m in zip(names, ibm)}
def put_same(i, arr):
    ac = j["accessors"][i]; dt = np.dtype(glbio.COMP[ac["componentType"]]); b = arr.astype(dt).reshape(-1).tobytes()
    vi = ac["bufferView"]; o = ac.get("byteOffset", 0); bb = bytearray(views[vi]); bb[o:o + len(b)] = b; views[vi] = bytes(bb)
ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
body_j = [JI[n] for n in ("Root", "Hips", "Spine", "UpperLeg.L", "UpperLeg.R", "LowerLeg.L", "LowerLeg.R") if n in JI]
kH, kL, kR = JI["Hips"], JI["UpperLeg.L"], JI["UpperLeg.R"]; legs = [JI[n] for n in ("UpperLeg.L", "UpperLeg.R", "LowerLeg.L", "LowerLeg.R")]
hip_y = (JP["UpperLeg.L"][1] + JP["UpperLeg.R"][1]) / 2
prims = [p for nd in nodes if "mesh" in nd and nd.get("skin") == 0 for p in j["meshes"][nd["mesh"]]["primitives"]]
allP = np.concatenate([glbio.get(j, views, p["attributes"]["POSITION"]) for p in prims]).astype(float)
FLOOR, H = allP[:, 1].min(), allP[:, 1].max() - allP[:, 1].min()
done = set()
for pr in prims:
    at = pr["attributes"]; key = (at["POSITION"], at["JOINTS_0"], at["WEIGHTS_0"])
    if key in done: continue
    done.add(key)
    P = glbio.get(j, views, at["POSITION"]).astype(float); J = glbio.get(j, views, at["JOINTS_0"]).astype(np.int64); W = glbio.get(j, views, at["WEIGHTS_0"]).astype(float)
    wac = j["accessors"][at["WEIGHTS_0"]]; wmax = {5121: 255.0, 5123: 65535.0}.get(wac["componentType"], 1.0); W /= wmax
    NJ = len(names); Dv = np.zeros((len(P), NJ)); np.add.at(Dv, (np.repeat(np.arange(len(P)), 4), J.reshape(-1)), W.reshape(-1))
    body = (Dv[:, body_j].sum(1) > 0.98) & (np.abs(P[:, 0]) < 0.15 * H)
    if body.sum() < 1000: continue
    lw = Dv[:, legs].sum(1)
    hem = None
    for yy in np.arange(FLOOR + 0.2 * H, hip_y, 0.005 * H):
        m = body & (np.abs(P[:, 1] - yy) < 0.0025 * H)
        if m.sum() > 50 and lw[m].mean() < 0.97: hem = yy - 0.005 * H; break
    if hem is None: continue
    band = body & (P[:, 1] < hip_y) & (P[:, 1] > hem)
    # 겉(치마 천) / 속(치마 속 다리 살·안감): 같은 높이·같은 방향에서 가장 바깥 점 가까이면 겉 — 4번은 치마 속 살도 다리 무게가 반쯤이라 무게로는 못 가름
    bi = np.where(band)[0]; zc = np.median(P[bi, 2]); th = np.arctan2(P[bi, 2] - zc, P[bi, 0]); rr = np.hypot(P[bi, 0], P[bi, 2] - zc)
    key_ = np.floor((P[bi, 1] - hem) / (0.006 * H)).astype(np.int64) * 1000 + np.floor((th + np.pi) / np.radians(4)).astype(np.int64)
    _, kinv = np.unique(key_, return_inverse=True); rmax = np.zeros(kinv.max() + 1); np.maximum.at(rmax, kinv, rr)
    outer = np.zeros(len(P), bool); outer[bi] = rr >= rmax[kinv] - 0.012 * H
    cloth = band & outer; inner = band & ~outer & (P[:, 1] > hem + 0.005 * H)
    print(f"  치마 끝 키의 {(hem - FLOOR) / H:.3f} · 엉덩관절 {(hip_y - FLOOR) / H:.3f} · 치마 천 {cloth.sum()} · 치마 속 살 {inner.sum()}")
    idx = np.where(cloth)[0]; y = P[idx, 1]; x = P[idx, 0]
    t = np.clip((hip_y - y) / (hip_y - hem), 0, 1); w = ss(t) ** EXP                    # ② 위아래
    hw = np.zeros(len(idx))                                                              # 그 높이 치마 반폭
    for yy in np.arange(hem, hip_y + 0.005 * H, 0.005 * H):
        m = np.abs(y - yy) < 0.003 * H
        if m.any(): hw[m] = np.maximum(np.abs(x[np.abs(y - yy) < 0.004 * H]).max(), 0.02 * H)
    sL = ss((x / hw + 1) / 2)                                                            # 좌우 고르게
    other = Dv[idx][:, [k for k in body_j if k not in legs + [kH]]].sum(1); room = 1 - other
    for k in legs + [kH]: Dv[idx, k] = 0
    Dv[idx, kL] = room * w * sL; Dv[idx, kR] = room * w * (1 - sL); Dv[idx, kH] = room * (1 - w)
    if inner.any():                                                                      # ③ 치마 속 살 = 가까운 치마 천
        Ps = lambda Q: np.stack([np.arctan2(Q[:, 2] - zc, Q[:, 0]) * 0.1 * H, Q[:, 1], np.zeros(len(Q))], 1)   # 같은 방향·높이의 바깥 천
        tr = cKDTree(Ps(P[idx])); _, nn = tr.query(Ps(P[inner]), k=4)
        Dv[np.where(inner)[0]] = Dv[idx[nn]].mean(1)
    I = np.concatenate([glbio.get(j, views, p_["indices"]).reshape(-1, 3).astype(np.int64) for p_ in prims if p_["attributes"]["POSITION"] == at["POSITION"]])
    _, g = np.unique(np.round(P * 2e4).astype(np.int64), axis=0, return_inverse=True); g = g.reshape(-1); G = g.max() + 1
    cnt = np.bincount(g, minlength=G).astype(float); D = np.zeros((G, NJ)); np.add.at(D, g, Dv); D /= cnt[:, None]
    ch = (cloth | inner).astype(float); gs = np.zeros(G); np.add.at(gs, g, ch); gs /= cnt
    gb = np.zeros(G); np.add.at(gb, g, body.astype(float))
    gi = g[I]; e = np.concatenate([gi[:, [0, 1]], gi[:, [1, 2]], gi[:, [2, 0]]]); e = e[e[:, 0] != e[:, 1]]; e = np.unique(np.concatenate([e, e[:, ::-1]]), axis=0)
    deg = np.bincount(e[:, 0], minlength=G).astype(float)
    wz = (gb / cnt > 0.99) * np.clip(gs * 2, 0, 1)
    for _ in range(10):                                                                  # ④
        sm_ = np.zeros_like(D); np.add.at(sm_, e[:, 0], D[e[:, 1]])
        D = D + (0.5 * wz)[:, None] * (np.where(deg[:, None] > 0, sm_ / np.maximum(deg, 1)[:, None], D) - D)
    Dv = np.where((wz[g] > 0)[:, None], D[g], Dv)
    tp = np.argsort(-Dv, axis=1)[:, :4]; tw = np.clip(np.take_along_axis(Dv, tp, 1), 0, None); tw /= np.maximum(tw.sum(1, keepdims=True), 1e-9)
    Wq = np.round(tw * wmax) if wmax > 1 else tw
    if wmax > 1: Wq[:, 0] += wmax - Wq.sum(1)
    put_same(at["JOINTS_0"], tp); put_same(at["WEIGHTS_0"], Wq)
glbio.save(j, views, dst); print("→", dst)
