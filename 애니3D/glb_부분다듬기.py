"""GLB 사람 모델: 두 뼈 머리의 가운데 둘레 살을 Taubin 으로 다듬음(모양은 유지, 골·주름만 펴짐) + 면 방향 다시
   (2026-11-28 여자아나운서4: 손바닥을 펴면 엄지·검지 사이 골이 접혀 찢어진 것처럼 검게 보였음 → --사이 Thumb2,Index1)
   사용: python 애니3D/glb_부분다듬기.py <입력.glb> <결과.glb> [--사이 Thumb2,Index1] [--반경 0.03] [--번 40]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
a = sys.argv[1:]; PAIR, RS, NS = ("Thumb2", "Index1"), 0.03, 40
if "--사이" in a: i = a.index("--사이"); PAIR = tuple(a[i + 1].split(",")); del a[i:i + 2]
if "--반경" in a: i = a.index("--반경"); RS = float(a[i + 1]); del a[i:i + 2]
if "--번" in a: i = a.index("--번"); NS = int(a[i + 1]); del a[i:i + 2]
src, dst = a
j, v = load(src); pr = j["meshes"][0]["primitives"][0]; at = pr["attributes"]
P = get(j, v, at["POSITION"]).astype(float); NM = get(j, v, at["NORMAL"]).astype(float)
sk = j["skins"][0]; names = [j["nodes"][q]["name"] for q in sk["joints"]]
ibm = get(j, v, sk["inverseBindMatrices"]).reshape(-1, 4, 4); JP = {n: np.linalg.inv(m.T)[:3, 3] for n, m in zip(names, ibm)}
I = get(j, v, pr["indices"]).reshape(-1, 3).astype(np.int64); I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]
_, g = np.unique(np.round(P * 2e4).astype(np.int64), axis=0, return_inverse=True); g = g.reshape(-1); G = g.max() + 1
gp = np.zeros((G, 3)); np.add.at(gp, g, P); gp /= np.bincount(g, minlength=G)[:, None]
gi = g[I]; e = np.concatenate([gi[:, [0, 1]], gi[:, [1, 2]], gi[:, [2, 0]]]); e = e[e[:, 0] != e[:, 1]]; e = np.unique(np.concatenate([e, e[:, ::-1]]), axis=0)
deg = np.bincount(e[:, 0], minlength=G).astype(float)
C = [(JP[f"{PAIR[0]}.{s}"] + JP[f"{PAIR[1]}.{s}"]) / 2 for s in "LR"]
dmin = np.min(np.stack([np.linalg.norm(gp - c, axis=1) for c in C]), 0)
wz = np.clip((RS - dmin) / (RS * 0.5), 0, 1); wz = wz * wz * (3 - 2 * wz)
def lap(X):
    sm = np.zeros_like(X); np.add.at(sm, e[:, 0], X[e[:, 1]]); return np.where(deg[:, None] > 0, sm / np.maximum(deg, 1)[:, None], X) - X
for _ in range(NS):
    gp = gp + (0.5 * wz)[:, None] * lap(gp); gp = gp - (0.53 * wz)[:, None] * lap(gp)
ch = wz[g] > 0; P[ch] = gp[g[ch]]
fn = np.cross(gp[gi[:, 1]] - gp[gi[:, 0]], gp[gi[:, 2]] - gp[gi[:, 0]])
vn = np.zeros((G, 3)); [np.add.at(vn, gi[:, k], fn) for k in range(3)]; vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
sg = np.sign(np.sum(NM[ch] * vn[g[ch]], 1)); sg[sg == 0] = 1; NM[ch] = vn[g[ch]] * sg[:, None]
for acc, arr in ((at["POSITION"], P), (at["NORMAL"], NM)):
    ac = j["accessors"][acc]; arr = arr.astype(np.float32); v[ac["bufferView"]] = arr.tobytes()
    if "min" in ac: ac["min"] = arr.min(0).tolist(); ac["max"] = arr.max(0).tolist()
print(f"{PAIR[0]}·{PAIR[1]} 사이 둘레 점 {int(ch.sum())}개 다듬음 ({NS}번, 반경 {RS}m)")
save(j, v, dst); print("→", dst)
