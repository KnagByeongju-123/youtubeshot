"""GLB 사람 모델: 엄지를 검지 쪽으로 모은 모습을 기본 자세로 굳힘 (사용자 2026-11-28 여자아나운서4 '엄지손가락과 손의 연결이 자연스럽지 못함, 1번과 같이')
   AI 로 만든 몸은 A 자세에서 엄지가 옆으로 많이 벌어져 있음(여자아나운서4: 엄지-중지 49°, 1번 37°)
   → 엄지 뿌리(Thumb1) 둘레로 엄지를 돌려 엄지-중지 각을 --각 으로 맞추고, 그 모습을 새 기본 자세로(점·면 방향·뼈·역바인드 행렬을 함께 고침)
   뼈 무게를 고르게 하기 전(glb_어깨다듬기 --뼈 Thumb1 전)에 씀 — 고르게 한 뒤 돌리면 손바닥 살이 엄지를 따라 들려 날개처럼 튀어나왔음
   --다듬기 N: 돌린 뒤 엄지 뿌리 둘레(--반경, 기본 0.03) 살을 N 번 Taubin 다듬기 + 면 방향 다시 계산 — 엄지 뿌리 안쪽에 주름선·검은 줄이 남았음(사용자 표시 2026-11-28)
   사용: python 애니3D/glb_엄지모으기.py <입력.glb> <결과.glb> [--각 37] [--다듬기 20] [--반경 0.03]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
a = sys.argv[1:]; TARGET = 37.0
if "--각" in a: i = a.index("--각"); TARGET = float(a[i + 1]); del a[i:i + 2]
NS, RS = 0, 0.03
if "--다듬기" in a: i = a.index("--다듬기"); NS = int(a[i + 1]); del a[i:i + 2]
if "--반경" in a: i = a.index("--반경"); RS = float(a[i + 1]); del a[i:i + 2]
src, dst = a
j, v = load(src); N = j["nodes"]


def q2m(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def m2q(m):
    t = np.trace(m)
    if t > 0: s = np.sqrt(t + 1) * 2; return [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4]
    i = int(np.argmax(np.diag(m))); k1, k2 = (i + 1) % 3, (i + 2) % 3
    s = np.sqrt(1 + m[i, i] - m[k1, k1] - m[k2, k2]) * 2; q = [0, 0, 0, 0]; q[i] = s / 4
    q[k1] = (m[k1, i] + m[i, k1]) / s; q[k2] = (m[k2, i] + m[i, k2]) / s; q[3] = (m[k2, k1] - m[k1, k2]) / s; return q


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
P = get(j, v, at["POSITION"]).astype(float); NM = get(j, v, at["NORMAL"]).astype(float)
Jt = get(j, v, at["JOINTS_0"]).astype(int); Wt = get(j, v, at["WEIGHTS_0"]).astype(float)
wac = j["accessors"][at["WEIGHTS_0"]]; wmax = {5121: 255.0, 5123: 65535.0}.get(wac["componentType"], 1.0); Wt /= wmax
for s in "LR":
    th = JP[f"Thumb3.{s}"] - JP[f"Thumb1.{s}"]; mid = JP[f"Middle3.{s}"] - JP[f"Middle1.{s}"]
    thn, midn = th / np.linalg.norm(th), mid / np.linalg.norm(mid)
    ang = np.degrees(np.arccos(np.clip(thn @ midn, -1, 1))); rot = np.radians(ang - TARGET)
    ax = np.cross(thn, midn); ax /= np.linalg.norm(ax)
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); R = np.eye(3) + np.sin(rot) * K + (1 - np.cos(rot)) * K @ K
    c = JP[f"Thumb1.{s}"]; T = np.eye(4); T[:3, :3] = R; T[:3, 3] = c - R @ c
    tj = [names.index(f"Thumb{k}.{s}") for k in (1, 2, 3)]
    wt = (Wt * np.isin(Jt, tj)).sum(1); m = wt > 0
    P[m] = P[m] + wt[m, None] * ((P[m] - c) @ R.T + c - P[m])
    NM[m] = NM[m] + wt[m, None] * (NM[m] @ R.T - NM[m]); NM[m] /= np.linalg.norm(NM[m], axis=1, keepdims=True)
    i1 = NI[f"Thumb1.{s}"]; Wn = T @ world(i1); Lp = world(par[i1]) if i1 in par else np.eye(4)
    L = np.linalg.inv(Lp) @ Wn; Rl = L[:3, :3]; sc_ = np.linalg.norm(Rl, axis=0)
    N[i1].pop("matrix", None); N[i1]["translation"] = L[:3, 3].tolist(); N[i1]["rotation"] = [float(x) for x in m2q(Rl / sc_)]
    if not np.allclose(sc_, 1, atol=1e-4): N[i1]["scale"] = sc_.tolist()
    for k in tj: ibm[k] = np.linalg.inv(T @ np.linalg.inv(ibm[k]))
    print(f"  {s} 엄지: 중지와 {ang:.1f}° → {TARGET:.0f}° ({np.degrees(rot):.1f}° 돌림), 점 {int(m.sum())}개")
if NS:
    I = get(j, v, pr["indices"]).reshape(-1, 3).astype(np.int64); I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]
    _, g = np.unique(np.round(P * 2e4).astype(np.int64), axis=0, return_inverse=True); g = g.reshape(-1); G = g.max() + 1
    cnt = np.bincount(g, minlength=G).astype(float); gp = np.zeros((G, 3)); np.add.at(gp, g, P); gp /= cnt[:, None]
    gi = g[I]; e = np.concatenate([gi[:, [0, 1]], gi[:, [1, 2]], gi[:, [2, 0]]]); e = e[e[:, 0] != e[:, 1]]; e = np.unique(np.concatenate([e, e[:, ::-1]]), axis=0)
    deg = np.bincount(e[:, 0], minlength=G).astype(float)
    dmin = np.min(np.stack([np.linalg.norm(gp - JP[f"Thumb1.{s}"], axis=1) for s in "LR"]), 0)
    wz = np.clip((RS - dmin) / (RS * 0.4), 0, 1); wz = wz * wz * (3 - 2 * wz)
    def lap(X):
        sm = np.zeros_like(X); np.add.at(sm, e[:, 0], X[e[:, 1]]); return np.where(deg[:, None] > 0, sm / np.maximum(deg, 1)[:, None], X) - X
    for _ in range(NS):
        gp = gp + (0.5 * wz)[:, None] * lap(gp); gp = gp - (0.53 * wz)[:, None] * lap(gp)
    ch = wz[g] > 0; P[ch] = gp[g[ch]]
    fn = np.cross(gp[gi[:, 1]] - gp[gi[:, 0]], gp[gi[:, 2]] - gp[gi[:, 0]])          # 면 방향: 같은 자리 점끼리 합쳐 면적 가중 → 다듬은 곳만 바꿈
    vn = np.zeros((G, 3)); [np.add.at(vn, gi[:, k], fn) for k in range(3)]; vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    sgn = np.sign(np.sum(NM[ch] * vn[g[ch]], 1)); sgn[sgn == 0] = 1
    NM[ch] = vn[g[ch]] * sgn[:, None]
    print(f"  엄지 뿌리 둘레 점 {int(ch.sum())}개 다듬음 ({NS}번, 반경 {RS}m)")
def put(i, arr):
    ac = j["accessors"][i]; arr = np.ascontiguousarray(arr.astype(COMP[ac["componentType"]])); v[ac["bufferView"]] = arr.tobytes()
    if "min" in ac: ac["min"] = arr.reshape(ac["count"], -1).min(0).tolist(); ac["max"] = arr.reshape(ac["count"], -1).max(0).tolist()
for acc in (at["POSITION"], at["NORMAL"], sk["inverseBindMatrices"]):
    assert j["accessors"][acc].get("byteOffset", 0) == 0
    assert sum(1 for x in j["accessors"] if x["bufferView"] == j["accessors"][acc]["bufferView"]) == 1, "다른 자료와 같이 쓰는 bufferView"
put(at["POSITION"], P); put(at["NORMAL"], NM); put(sk["inverseBindMatrices"], ibm.transpose(0, 2, 1).reshape(-1, 16))
save(j, v, dst); print("→", dst)
