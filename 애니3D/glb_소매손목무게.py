"""소매 끝과 흰 띠(Cuff)가 손 뼈를 따라 꺾이지 않게 — 손 뼈 무게를 아래팔 뼈로 옮김 (손은 띠 안에서 돎)
   손목을 크게 꺾거나 돌리면(안내1·손가락·돌아보기) 손 뼈를 조금 따르던 소매 끝이 띠를 뚫고 남색 얼룩으로 보였음 (사용자 2026-11-30 '어떤 자세도 말려들어가는 건 없겠지?')
   소매 점 = 손목 근처에서 띠보다 바깥(같은 높이·같은 방향 띠 반지름 - --안쪽 m 보다 먼) 몸 점. 띠 덮개(--덮개 N 번째 점부터)는 손목 살을 따르므로 그대로
   사용: python 애니3D/glb_소매손목무게.py <입력.glb> <결과.glb> [--덮개 576] [--안쪽 0.002] [--위 0.05]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
from scipy.spatial import cKDTree
a = sys.argv[1:]
def opt(k, d):
    if k in a: i = a.index(k); x = a[i + 1]; del a[i:i + 2]; return float(x)
    return d
LIP, INN, UP = int(opt("--덮개", 0)), opt("--안쪽", 0.002), opt("--위", 0.05); src, dst = a
j, v = load(src)
sk = j["skins"][0]; names = [j["nodes"][q]["name"] for q in sk["joints"]]
ibm = get(j, v, sk["inverseBindMatrices"]).reshape(-1, 4, 4); JP = {n: np.linalg.inv(m.T)[:3, 3] for n, m in zip(names, ibm)}
hand_ids = {s: [i for i, n in enumerate(names) if n == f"Hand.{s}" or (n.endswith(f".{s}") and any(f in n for f in ("Thumb", "Index", "Middle", "Ring", "Little", "Pinky")))] for s in "LR"}
def readw(at):
    J_ = get(j, v, at["JOINTS_0"]).astype(int); W_ = get(j, v, at["WEIGHTS_0"]).astype(float)
    W_ /= {5121: 255.0, 5123: 65535.0}.get(j["accessors"][at["WEIGHTS_0"]]["componentType"], 1.0); return J_, W_
def writew(at, J_, W_):
    W_ = W_ / np.maximum(W_.sum(1, keepdims=True), 1e-9)
    at["JOINTS_0"] = add(j, v, J_.astype(np.uint16), 5123, "VEC4", 34962); at["WEIGHTS_0"] = add(j, v, W_.astype(np.float32), 5126, "VEC4", 34962)
def move_hand_to_forearm(J_, W_, sel, s):
    fa = names.index(f"ForeArm.{s}"); hs = set(hand_ids[s])
    for i in np.where(sel)[0]:
        moved = sum(W_[i, c] for c in range(4) if J_[i, c] in hs)
        if moved <= 0: continue
        for c in range(4):
            if J_[i, c] in hs: W_[i, c] = 0
        cs = [c for c in range(4) if J_[i, c] == fa]
        if cs: W_[i, cs[0]] += moved
        else: c = int(np.argmin(W_[i])); J_[i, c] = fa; W_[i, c] = moved
cm = next(m for m in j["meshes"] if m.get("name", "").startswith("Cuff")); cat = cm["primitives"][0]["attributes"]
CP = get(j, v, cat["POSITION"]).astype(float); CJ, CW = readw(cat)
b0 = j["meshes"][0]["primitives"][0]; bat = b0["attributes"]; BP = get(j, v, bat["POSITION"]).astype(float); BJ, BW = readw(bat)
nb = LIP or len(CP)
for s in "LR":
    h, f = JP[f"Hand.{s}"], JP[f"ForeArm.{s}"]; ax = (h - f) / np.linalg.norm(h - f)
    ci = np.where(np.sign(CP[:nb, 0]) == np.sign(h[0]))[0]
    c = CP[ci].mean(0)
    def cyl(X): X = X - c; t = X @ ax; R = X - np.outer(t, ax); return t, R, np.linalg.norm(R, axis=1)
    tc, Rc, rc = cyl(CP[ci]); tb, Rb, rb = cyl(BP)
    near = (rb < 0.08) & (tb > tc.min() - UP) & (tb < tc.max() + 0.005) & (np.sign(BP[:, 0]) == np.sign(h[0]))
    # 각 몸 점: 같은 방향 띠 반지름 (띠 높이 밖이면 가장 가까운 높이)
    ang_c = np.arctan2(Rc @ np.cross(ax, Rc[0] / rc[0]), Rc @ (Rc[0] / rc[0])); e1 = Rc[0] / rc[0]; e2 = np.cross(ax, e1)
    tree = cKDTree(np.c_[np.cos(ang_c) * 0.05, np.sin(ang_c) * 0.05, np.clip(tc, tc.min(), tc.max())])
    bi = np.where(near)[0]; ang_b = np.arctan2(Rb[bi] @ e2, Rb[bi] @ e1)
    _, ii = tree.query(np.c_[np.cos(ang_b) * 0.05, np.sin(ang_b) * 0.05, np.clip(tb[bi], tc.min(), tc.max())])
    sleeve = np.zeros(len(BP), bool); sleeve[bi[rb[bi] > rc[ii] - INN]] = True
    move_hand_to_forearm(BJ, BW, sleeve, s)
    selc = np.zeros(len(CP), bool); selc[ci] = True; move_hand_to_forearm(CJ, CW, selc, s)
    print(f"{s}: 소매 점 {sleeve.sum()}개·띠 점 {len(ci)}개 — 손 뼈 무게를 아래팔로")
writew(bat, BJ, BW); writew(cat, CJ, CW)
save(j, v, dst); print("→", dst)
