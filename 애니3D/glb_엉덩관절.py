"""이미 리깅된 GLB 사람의 엉덩관절(UpperLeg.L/R)을 위로 옮기고 골반·허벅지 살 무게를 새 관절에 맞게 다시 나눔
   (사용자 2026-11-29: 다리를 들면 허벅지가 치마 중간(가랑이 높이)에서 꺾임 → '꺾이는 높이를 55% 정도로' — 4번은 glb_다시리깅 --엉덩관절 로 처음부터, 1번은 이것으로)
   ① 엉덩관절 = 바닥에서 키 × 높이, 옆 = 키 × 폭 (앞뒤는 그대로). 골반 뼈가 그보다 낮으면 관절 + 키 1%, 허리 뼈가 골반과 붙으면 골반·가슴 가운데로
   ② 골반·허벅지만 붙은 살(손·팔 무게가 있는 점은 그대로): 새 관절보다 키 5% 아래는 다리 100%, 키 1% 위는 0% 로 부드럽게 — 원래 다리 무게가 더 크면 그대로(치마 끝 등)
      왼·오른 다리는 x 로 나눔(가운데 ±키 2% 는 섞음). 바뀐 곳은 이웃끼리 고르게
   사용: python 애니3D/glb_엉덩관절.py <입력.glb> <결과.glb> [--높이 0.55] [--폭 0.045]
   뼈 노드 회전이 없고 IBM 이 이동만인 모델(여자아나운서1)용"""
import sys
import numpy as np
sys.path.insert(0, __import__("os").path.dirname(__file__)); import glbio

a = sys.argv[1:]; src, dst = a[0], a[1]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
RATIO, XR = opt("--높이", 0.55), opt("--폭", 0.045)
j, views = glbio.load(src); nodes = j["nodes"]; NI = {nd.get("name"): k for k, nd in enumerate(nodes)}
sk = j["skins"][0]; names = [nodes[q]["name"] for q in sk["joints"]]; JI = {nm: k for k, nm in enumerate(names)}
ibm = glbio.get(j, views, sk["inverseBindMatrices"]).reshape(-1, 4, 4)
assert np.allclose(ibm[:, :3, :3], np.eye(3), atol=1e-4), "IBM 에 회전이 있음 — 이 도구는 이동만 있는 모델용"
JP = {nm: np.linalg.inv(m.T)[:3, 3] for nm, m in zip(names, ibm)}
def put_same(i, arr):
    ac = j["accessors"][i]; dt = np.dtype(glbio.COMP[ac["componentType"]]); b = arr.astype(dt).reshape(-1).tobytes()
    vi = ac["bufferView"]; o = ac.get("byteOffset", 0); bb = bytearray(views[vi]); bb[o:o + len(b)] = b; views[vi] = bytes(bb)
# 키·바닥: 피부 메쉬들 전체
prims = [(m, p) for nd in nodes if "mesh" in nd and nd.get("skin") == 0 for m in [j["meshes"][nd["mesh"]]] for p in m["primitives"]]
allP = np.concatenate([glbio.get(j, views, p["attributes"]["POSITION"]) for _, p in prims]).astype(float)
FLOOR, H = allP[:, 1].min(), allP[:, 1].max() - allP[:, 1].min()
old = {nm: JP[nm].copy() for nm in JP}
hy = FLOOR + RATIO * H
for s, sg in (("L", 1), ("R", -1)):
    JP[f"UpperLeg.{s}"] = np.array([sg * XR * H, hy, JP[f"UpperLeg.{s}"][2]])
if JP["Hips"][1] < hy + 0.01 * H: JP["Hips"] = np.array([JP["Hips"][0], hy + 0.01 * H, JP["Hips"][2]])
if JP["Spine"][1] < JP["Hips"][1] + 0.04 * H: JP["Spine"] = np.array([JP["Spine"][0], (JP["Hips"][1] + JP["Chest"][1]) / 2, JP["Spine"][2]])
for nm in ("Hips", "Spine", "UpperLeg.L", "UpperLeg.R"):
    print(f"  {nm}: 높이 {(old[nm][1] - FLOOR) / H:.3f} → {(JP[nm][1] - FLOOR) / H:.3f} · 옆 {old[nm][0] / H:+.3f} → {JP[nm][0] / H:+.3f}")
# ① 노드 이동값·IBM
par = {c: k for k, nd in enumerate(nodes) for c in nd.get("children", [])}
for nm in names:
    k = NI[nm]; p = par.get(k)
    if p is not None and nodes[p].get("name") in JP:
        nodes[k]["translation"] = [float(v) for v in JP[nm] - JP[nodes[p]["name"]]]
for nm in ("Hips",):       # 골반 위 부모(Root)가 뼈가 아니어도: 부모 기준 이동값을 바뀐 만큼
    k = NI[nm]; t = np.array(nodes[k].get("translation", [0, 0, 0]), float); p = par.get(k)
    if p is None or nodes[p].get("name") not in JP: nodes[k]["translation"] = [float(v) for v in t + (JP[nm] - old[nm])]
for nm in names: ibm[JI[nm]] = np.eye(4); ibm[JI[nm]][3, :3] = -JP[nm]
put_same(sk["inverseBindMatrices"], ibm.reshape(-1, 16))
# ② 살 무게
ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
kH, kS, kL, kR = JI["Hips"], JI["Spine"], JI["UpperLeg.L"], JI["UpperLeg.R"]
done = set(); total = 0
for m, pr in prims:
    at = pr["attributes"]; key = (at["POSITION"], at["JOINTS_0"], at["WEIGHTS_0"])
    if key in done: continue
    done.add(key)
    P = glbio.get(j, views, at["POSITION"]).astype(float); J = glbio.get(j, views, at["JOINTS_0"]).astype(np.int64); W = glbio.get(j, views, at["WEIGHTS_0"]).astype(float)
    wac = j["accessors"][at["WEIGHTS_0"]]; wmax = {5121: 255.0, 5123: 65535.0}.get(wac["componentType"], 1.0); W /= wmax
    NJ = len(names); Dv = np.zeros((len(P), NJ)); np.add.at(Dv, (np.repeat(np.arange(len(P)), 4), J.reshape(-1)), W.reshape(-1))
    body = Dv[:, [kH, kS, kL, kR]].sum(1) > 0.98
    f = ss((hy + 0.01 * H - P[:, 1]) / (0.06 * H))
    leg = Dv[:, kL] + Dv[:, kR]; tgt = np.maximum(leg, f)
    ch = body & (tgt > leg + 1e-3) & (P[:, 1] > hy - 0.12 * H)
    if not ch.any(): continue
    sL = ss((P[:, 0] / H + 0.02) / 0.04)
    add = (tgt - leg)[ch]; rest = Dv[ch][:, [kH, kS]]; rs = rest.sum(1, keepdims=True)
    take = np.where(rs > 1e-9, rest / np.maximum(rs, 1e-9), np.array([[1.0, 0.0]])) * add[:, None]
    take = np.minimum(take, rest); add = take.sum(1)
    Dv[np.where(ch)[0], kH] -= take[:, 0]; Dv[np.where(ch)[0], kS] -= take[:, 1]
    Dv[np.where(ch)[0], kL] += add * sL[ch]; Dv[np.where(ch)[0], kR] += add * (1 - sL[ch])
    total += int(ch.sum())
    # 이웃끼리 고르게 (바뀐 띠 둘레)
    I = np.concatenate([glbio.get(j, views, p_["indices"]).reshape(-1, 3).astype(np.int64) for _, p_ in prims if p_["attributes"]["POSITION"] == at["POSITION"]])
    _, g = np.unique(np.round(P * 2e4).astype(np.int64), axis=0, return_inverse=True); g = g.reshape(-1); G = g.max() + 1
    cnt = np.bincount(g, minlength=G).astype(float); D = np.zeros((G, NJ)); np.add.at(D, g, Dv); D /= cnt[:, None]
    gy = np.zeros(G); np.add.at(gy, g, P[:, 1]); gy /= cnt
    gb = np.zeros(G); np.add.at(gb, g, body.astype(float)); gb = (gb / cnt) > 0.99
    gi = g[I]; e = np.concatenate([gi[:, [0, 1]], gi[:, [1, 2]], gi[:, [2, 0]]]); e = e[e[:, 0] != e[:, 1]]; e = np.unique(np.concatenate([e, e[:, ::-1]]), axis=0)
    deg = np.bincount(e[:, 0], minlength=G).astype(float)
    wz = gb * np.clip(1 - np.abs(gy - (hy - 0.02 * H)) / (0.06 * H), 0, 1)
    for _ in range(15):
        sm_ = np.zeros_like(D); np.add.at(sm_, e[:, 0], D[e[:, 1]])
        D = D + (0.5 * wz)[:, None] * (np.where(deg[:, None] > 0, sm_ / np.maximum(deg, 1)[:, None], D) - D)
    Dv = np.where((wz[g] > 0)[:, None], D[g], Dv)
    tp = np.argsort(-Dv, axis=1)[:, :4]; tw = np.clip(np.take_along_axis(Dv, tp, 1), 0, None); tw /= np.maximum(tw.sum(1, keepdims=True), 1e-9)
    Wq = np.round(tw * wmax) if wmax > 1 else tw
    if wmax > 1: Wq[:, 0] += wmax - Wq.sum(1)
    put_same(at["JOINTS_0"], tp); put_same(at["WEIGHTS_0"], Wq)
print(f"골반·허벅지 점 {total}개 무게를 새 엉덩관절에 맞춤")
glbio.save(j, views, dst); print("→", dst)
