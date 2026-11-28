"""GLB 사람 모델: 손가락마다 길이·굵기를 따로 줄임 (사용자 2026-11-28 여자아나운서4 '1번 손 모양으로, 새끼·약지 좀 가늘게')
   여자아나운서4 는 손가락이 손바닥에 비해 김(중지/손바닥폭 0.87, 1번 0.81) → 길이 0.92
   손가락 뿌리(…1 뼈 머리)에서 손끝 쪽으로 길이를 줄이고, 손가락 축 둘레로 굵기를 줄임. 점마다 그 손가락 뼈 무게만큼(뿌리 쪽 손바닥 살은 덜) 섞음.
   뼈(…2·…3 위치)와 역바인드 행렬도 함께 고침
   사용: python 애니3D/glb_손가락다듬기.py <입력.glb> <결과.glb> [--길이 0.92] [--굵기 Ring=0.88,Little=0.88] [--엄지길이 0.92]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
a = sys.argv[1:]; LS, TLS = 0.92, 0.92; THIN = {"Ring": 0.88, "Little": 0.88}
if "--길이" in a: i = a.index("--길이"); LS = float(a[i + 1]); del a[i:i + 2]
if "--엄지길이" in a: i = a.index("--엄지길이"); TLS = float(a[i + 1]); del a[i:i + 2]
if "--굵기" in a: i = a.index("--굵기"); THIN = {k: float(x) for k, x in (kv.split("=") for kv in a[i + 1].split(","))}; del a[i:i + 2]
src, dst = a
j, v = load(src); N = j["nodes"]


def q2m(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def local(nd):
    if "matrix" in nd: return np.array(nd["matrix"]).reshape(4, 4).T
    M = np.eye(4); M[:3, :3] = q2m(nd.get("rotation", [0, 0, 0, 1])) * np.array(nd.get("scale", [1, 1, 1])); M[:3, 3] = nd.get("translation", [0, 0, 0]); return M


par = {c: i for i, nd in enumerate(N) for c in nd.get("children", [])}
def world(i):
    M = local(N[i])
    while i in par: i = par[i]; M = local(N[i]) @ M
    return M


sk = j["skins"][0]; names = [N[q]["name"] for q in sk["joints"]]; NI = {N[q]["name"]: q for q in sk["joints"]}
ibm = get(j, v, sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).copy()
JP = {n: np.linalg.inv(m)[:3, 3] for n, m in zip(names, ibm)}
pr = j["meshes"][0]["primitives"][0]; at = pr["attributes"]
P = get(j, v, at["POSITION"]).astype(float); Jt = get(j, v, at["JOINTS_0"]).astype(int); Wt = get(j, v, at["WEIGHTS_0"]).astype(float)
wac = j["accessors"][at["WEIGHTS_0"]]; Wt /= {5121: 255.0, 5123: 65535.0}.get(wac["componentType"], 1.0)
D = np.zeros_like(P)
for s in "LR":
    for f in ("Thumb", "Index", "Middle", "Ring", "Little"):
        ch = [JP[f"{f}{k}.{s}"] for k in (1, 2, 3)]; tip = ch[2] + (ch[2] - ch[1]) * 0.9
        ls = TLS if f == "Thumb" else LS; th = THIN.get(f, 1.0)
        u = tip - ch[0]; L = np.linalg.norm(u); u /= L
        wf = (Wt * np.isin(Jt, [names.index(f"{f}{k}.{s}") for k in (1, 2, 3)])).sum(1); m = wf > 1e-4
        X = P[m] - ch[0]; t = X @ u; rad = X - t[:, None] * u
        tn = np.where(t > 0, t * ls, t)                                    # 뿌리보다 손바닥 쪽은 그대로
        rf = 1 - (1 - th) * np.clip(t / (0.25 * L), 0, 1)                  # 굵기: 뿌리에서 손가락 길이 25% 까지 점점
        D[m] += wf[m, None] * ((tn - t)[:, None] * u + rad * (rf[:, None] - 1))
        # 뼈: …2·…3 을 뿌리 쪽으로 (부모 기준 이동값을 같은 배율로)
        for k in (2, 3):
            nd = N[NI[f"{f}{k}.{s}"]]; nd["translation"] = [float(x) * ls for x in nd.get("translation", [0, 0, 0])]
        print(f"  {s} {f}: 길이 ×{ls} 굵기 ×{th}, 점 {int(m.sum())}개")
# 같은 자리 점은 같이 (이음매 벌어짐 막기)
_, g = np.unique(np.round(P * 2e4).astype(np.int64), axis=0, return_inverse=True); g = g.reshape(-1); G = g.max() + 1
Dg = np.zeros((G, 3)); np.add.at(Dg, g, D); Dg /= np.bincount(g, minlength=G)[:, None]; P = P + Dg[g]
for k, q in enumerate(sk["joints"]): ibm[k] = np.linalg.inv(world(q))
ac = j["accessors"][at["POSITION"]]; arr = P.astype(np.float32); v[ac["bufferView"]] = arr.tobytes(); ac["min"] = arr.min(0).tolist(); ac["max"] = arr.max(0).tolist()
v[j["accessors"][sk["inverseBindMatrices"]]["bufferView"]] = ibm.transpose(0, 2, 1).reshape(-1, 16).astype(np.float32).tobytes()
save(j, v, dst); print("→", dst)
