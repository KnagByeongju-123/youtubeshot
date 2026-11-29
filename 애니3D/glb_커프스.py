"""GLB 사람 모델: 손목에 흰 셔츠 커프스(천 띠)를 진짜 모양으로 붙임 (사용자 2026-11-28 여자아나운서1 '블라우스와 손목 덧칠 부분 수정' — 커프스가 손목 살에 그림으로만 칠해져 끝이 해진 것처럼 보였음)
   손목(Hand 뼈 머리) 둘레 살 단면을 각도마다 재서 그보다 --틈 만큼 큰 띠(소매 안쪽 --안 ~ 손 쪽 --밖)를 만들고, 아래팔 뼈를 따라가고 손 쪽 끝만 손 뼈 30% (손목을 꺾을 때 소매 끝이 띠를 뚫고 검게 보였음).
   사용: python 애니3D/glb_커프스.py <입력.glb> <결과.glb> [--안 0.03] [--밖 0.01] [--틈 0.003] [--색 0.92,0.92,0.93] [--재는곳 0.012] [--무게옷]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
a = sys.argv[1:]
def opt(k, d):
    if k in a: i = a.index(k); x = a[i + 1]; del a[i:i + 2]; return x
    return d
IN, OUT, GAP, MEAS = float(opt("--안", "0.03")), float(opt("--밖", "0.01")), float(opt("--틈", "0.003")), float(opt("--재는곳", "0.012"))
COL = [float(x) for x in opt("--색", "0.92,0.92,0.93").split(",")]
a = [x for x in a if not x.startswith("--무게옷")]; src, dst = a
j, v = load(src)
Ps, Ds = [], []          # 뼈가 있는 모든 부품의 점 (손을 이식한 모델은 손이 'Hand_Graft' 부품에 있음)
GRAFT = any(m_.get("name") == "Hand_Graft" for m_ in j["meshes"])
for m_ in j["meshes"]:
    if m_.get("name") == "Cuff": continue
    if GRAFT and m_.get("name") != "Hand_Graft": continue        # 손을 이식했으면 이식한 손목만 잼 (몸 쪽 손 뼈 살은 커프스·소매라 너무 크게 잼)
    for pr_ in m_["primitives"]:
        at_ = pr_["attributes"]
        if "JOINTS_0" not in at_: continue
        Jd = get(j, v, at_["JOINTS_0"]).astype(int); Wd = get(j, v, at_["WEIGHTS_0"]).astype(float)
        Ps.append(get(j, v, at_["POSITION"]).astype(float)); Ds.append(Jd[np.arange(len(Jd)), Wd.argmax(1)])
P = np.concatenate(Ps); DOM = np.concatenate(Ds)
sk = j["skins"][0]; names = [j["nodes"][q]["name"] for q in sk["joints"]]
ibm = get(j, v, sk["inverseBindMatrices"]).reshape(-1, 4, 4); JP = {n: np.linalg.inv(m.T)[:3, 3] for n, m in zip(names, ibm)}
NA, NL = 48, 6
pos, nrm, jnt, wgt, idx = [], [], [], [], []
for s in "LR":
    h, f = JP[f"Hand.{s}"], JP[f"ForeArm.{s}"]; ax = (h - f) / np.linalg.norm(h - f)
    e1 = np.cross(ax, [0, 1, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
    X = P - h; t = X @ ax; sl = (np.abs(t - MEAS) < 0.004) & ((DOM == names.index(f"Hand.{s}")) | (GRAFT & (DOM == names.index(f"ForeArm.{s}"))))   # 손목 살 단면 (손 쪽으로 조금, 손 뼈 살만 — 소매는 빼고)
    Q = X[sl]; Q = Q[np.linalg.norm(Q - np.outer(Q @ ax, ax), axis=1) < 0.06]
    ang = np.arctan2(Q @ e2, Q @ e1); rr = np.linalg.norm(Q - np.outer(Q @ ax, ax), axis=1)
    bins = np.linspace(-np.pi, np.pi, NA + 1); R = np.zeros(NA)
    for k in range(NA):
        m = (ang >= bins[k]) & (ang < bins[k + 1]); R[k] = rr[m].max() if m.any() else np.nan
    ok = ~np.isnan(R); R = np.interp(np.arange(NA), np.where(ok)[0], R[ok], period=NA)
    R = np.convolve(np.r_[R[-2:], R, R[:2]], np.ones(5) / 5, "valid") + GAP
    base = len(pos); th = (bins[:-1] + bins[1:]) / 2
    ki, kf = names.index(f"Hand.{s}"), names.index(f"ForeArm.{s}")
    for li, tt in enumerate(np.linspace(-IN, OUT, NL)):
        flare = 1 + 0.06 * max(0, (tt + IN * 0.3) / (OUT + IN * 0.3))         # 손 쪽 끝은 조금 벌어짐
        for k in range(NA):
            d = np.cos(th[k]) * e1 + np.sin(th[k]) * e2
            pos.append(h + ax * tt + d * R[k] * flare); nrm.append(d)
            wh = 0.3 * float(np.clip(tt / max(OUT, 1e-3), 0, 1)); jnt.append([ki, kf, 0, 0]); wgt.append([wh, 1 - wh, 0, 0])
    for li in range(NL - 1):
        for k in range(NA):
            a0 = base + li * NA + k; a1 = base + li * NA + (k + 1) % NA; b0 = a0 + NA; b1 = a1 + NA
            idx += [a0, a1, b0, a1, b1, b0]          # 바깥을 보는 면 (반대로 감으면 검게 보였음)
    # 안쪽 면(두께): 띠 끝에서 안쪽으로 접힌 2mm 테 — 손 쪽 끝에서 보이는 단면이 얇은 종이처럼 보이지 않게
    print(f"  {s}: 손목 둘레 반지름 {R.min() * 100:.1f}~{R.max() * 100:.1f}cm")
pos = np.array(pos, np.float32); nrm = np.array(nrm, np.float32)
if "--무게옷" in sys.argv:      # 띠 점마다 가장 가까운 소매(몸 첫 부품, 이식 손 제외) 점의 뼈 무게를 그대로 — 소매와 같이 움직여 외투를 파고들지 않음 (사용자 2026-11-29)
    from scipy.spatial import cKDTree
    b0 = j["meshes"][0]["primitives"][0]["attributes"]
    BP = get(j, v, b0["POSITION"]).astype(float); BJ = get(j, v, b0["JOINTS_0"]).astype(int); BW = get(j, v, b0["WEIGHTS_0"]).astype(float)
    BW /= {5121: 255.0, 5123: 65535.0}.get(j["accessors"][b0["WEIGHTS_0"]]["componentType"], 1.0)
    I_ = get(j, v, j["meshes"][0]["primitives"][0]["indices"]).reshape(-1, 3)
    used = np.unique(I_[~((I_[:, 0] == I_[:, 1]) & (I_[:, 1] == I_[:, 2]))].reshape(-1))      # 지운 면(손)의 점은 빼고
    tree = cKDTree(BP[used]); dd, ii = tree.query(pos.astype(float), k=4)
    wk = 1 / np.maximum(dd, 1e-4); wk /= wk.sum(1, keepdims=True)
    jnt, wgt = [], []
    for r_ in range(len(pos)):
        acc = {}
        for kk in range(4):
            q = used[ii[r_, kk]]
            for c_ in range(4): acc[int(BJ[q, c_])] = acc.get(int(BJ[q, c_]), 0) + wk[r_, kk] * BW[q, c_]
        top = sorted(acc.items(), key=lambda x: -x[1])[:4]; tot = sum(w_ for _, w_ in top)
        jnt.append([k_ for k_, _ in top] + [0] * (4 - len(top))); wgt.append([w_ / tot for _, w_ in top] + [0] * (4 - len(top)))
    print(f"  띠 점 {len(pos)}개에 가까운 소매 점의 뼈 무게를 줌")
j["materials"].append({"name": "Cuff", "doubleSided": True, "pbrMetallicRoughness": {"baseColorFactor": COL + [1.0], "metallicFactor": 0.0, "roughnessFactor": 0.75}})
prim = {"attributes": {"POSITION": add(j, v, pos, 5126, "VEC3", 34962, True), "NORMAL": add(j, v, nrm, 5126, "VEC3", 34962),
                       "JOINTS_0": add(j, v, np.array(jnt, np.uint16), 5123, "VEC4", 34962), "WEIGHTS_0": add(j, v, np.array(wgt, np.float32), 5126, "VEC4", 34962)},
        "indices": add(j, v, np.array(idx, np.uint32), 5125, "SCALAR", 34963), "material": len(j["materials"]) - 1}
j["meshes"].append({"name": "Cuff", "primitives": [prim]})
body_node = next(i for i, n in enumerate(j["nodes"]) if n.get("mesh") == 0)
j["nodes"].append({"name": "Cuff", "mesh": len(j["meshes"]) - 1, "skin": j["nodes"][body_node].get("skin", 0)})
ni = len(j["nodes"]) - 1
par = next((i for i, n in enumerate(j["nodes"]) if body_node in n.get("children", [])), None)
if par is not None: j["nodes"][par]["children"].append(ni)
else: j["scenes"][0]["nodes"].append(ni)
save(j, v, dst); print("→", dst)
