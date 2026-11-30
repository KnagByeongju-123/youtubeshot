"""흰 블라우스 띠(Cuff) 점들의 뼈 무게를 이웃 점끼리 평균내 고르게 — 손목을 젖히면 띠 아래쪽이 점마다 다르게 움직여 구겨지고 소매와 엉켜 흰 얼룩처럼 보였음 (사용자 2026-11-30 '띠로 커버되게')
   --덮개 N: 띠 점 N개 뒤(띠입구덮기.py 로 붙인 덮개 고리)는 가장 가까운 손목 살 점의 무게를 따름 — 손목을 꺾어도 덮개가 손목에 붙어 띠 안쪽이 검게 벌어지지 않게
   --소매따라: 띠(덮개 앞 점)는 바로 바깥의 소매 점 무게를 그대로 (고르기 전에) — 손목을 크게 꺾거나 돌리면 소매 끝이 띠를 뚫고 남색 얼룩이 생겼음 (사용자 2026-11-30 '어떤 자세도 말려들어가는 건 없겠지?')
   사용: python 애니3D/glb_띠무게고르기.py <입력.glb> <결과.glb> [--번 8] [--이웃 10] [--덮개 576] [--소매따라]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
from scipy.spatial import cKDTree
a = sys.argv[1:]
def opt(k, d):
    if k in a: i = a.index(k); x = a[i + 1]; del a[i:i + 2]; return int(x)
    return d
SLV = "--소매따라" in a; a = [x for x in a if x != "--소매따라"]
IT, KN, LIP = opt("--번", 8), opt("--이웃", 10), opt("--덮개", 0); src, dst = a
j, v = load(src)
nj = len(j["skins"][0]["joints"])
for m_ in j["meshes"]:
    if not m_.get("name", "").startswith("Cuff"): continue
    for pr in m_["primitives"]:
        at = pr["attributes"]; P = get(j, v, at["POSITION"]).astype(float)
        Jd = get(j, v, at["JOINTS_0"]).astype(int); Wd = get(j, v, at["WEIGHTS_0"]).astype(float)
        Wd /= {5121: 255.0, 5123: 65535.0}.get(j["accessors"][at["WEIGHTS_0"]]["componentType"], 1.0)
        D = np.zeros((len(P), nj)); np.add.at(D, (np.repeat(np.arange(len(P)), 4), Jd.ravel()), Wd.ravel())
        b0 = j["meshes"][0]["primitives"][0]; bat = b0["attributes"]
        BP = get(j, v, bat["POSITION"]).astype(float); BJ = get(j, v, bat["JOINTS_0"]).astype(int); BW = get(j, v, bat["WEIGHTS_0"]).astype(float)
        BW /= {5121: 255.0, 5123: 65535.0}.get(j["accessors"][bat["WEIGHTS_0"]]["componentType"], 1.0)
        I_ = get(j, v, b0["indices"]).reshape(-1, 3); used = np.unique(I_[~((I_[:, 0] == I_[:, 1]) & (I_[:, 1] == I_[:, 2]))].reshape(-1))
        def body_w(idx_pts, Q, keep=None, k=4):
            dd, ii = cKDTree(BP[idx_pts]).query(Q, k=k); dd = np.atleast_2d(dd); ii = np.atleast_2d(ii)
            wk = 1 / np.maximum(dd, 1e-4); wk /= wk.sum(1, keepdims=True); L = np.zeros((len(Q), nj))
            for kk in range(k):
                q = idx_pts[ii[:, kk]]
                for c_ in range(4): np.add.at(L, (np.arange(len(Q)), BJ[q, c_]), wk[:, kk] * BW[q, c_])
            return L, dd[:, 0]
        if SLV:
            sk_ = j["skins"][0]; names = [j["nodes"][q]["name"] for q in sk_["joints"]]
            ibm = get(j, v, sk_["inverseBindMatrices"]).reshape(-1, 4, 4); JP = {n: np.linalg.inv(m.T)[:3, 3] for n, m in zip(names, ibm)}
            nb_ = LIP or len(P); out_idx = []
            for s_ in "LR":
                h, f = JP[f"Hand.{s_}"], JP[f"ForeArm.{s_}"]; ax = (h - f) / np.linalg.norm(h - f)
                def rad(X): X = X - h; return np.linalg.norm(X - np.outer(X @ ax, ax), axis=1), X @ ax
                ci = np.where(np.sign(P[:nb_, 0]) == np.sign(h[0]))[0]; rc, tc = rad(P[ci])
                rb, tb = rad(BP[used]); cand = used[(rb < 0.08) & (tb > tc.min() - 0.03) & (tb < tc.max() + 0.01) & (np.sign(BP[used, 0]) == np.sign(h[0]))]
                rbc, tbc = rad(BP[cand])
                for i_, r_, t_ in zip(ci, rc, tc):
                    m = (rbc > r_) & (np.abs(tbc - t_) < 0.006)          # 띠보다 바깥(소매)·같은 높이
                    if not m.any(): m = rbc > r_
                    pts = cand[m]; L, _ = body_w(pts, P[i_:i_ + 1], k=min(4, len(pts))); D[i_] = L[0]
            print("  띠 점: 바로 바깥 소매 점의 무게")
        side = np.sign(P[:, 0])
        _, nb = cKDTree(P * [1e3 * 0 + 1, 1, 1] + np.outer(side, [10, 0, 0])).query(P + np.outer(side, [10, 0, 0]), k=KN)   # 양손이 섞이지 않게
        for _ in range(IT): D = 0.5 * D + 0.5 * D[nb].mean(1)
        if LIP:
            b0 = j["meshes"][0]["primitives"][0]; bat = b0["attributes"]
            BP = get(j, v, bat["POSITION"]).astype(float); BJ = get(j, v, bat["JOINTS_0"]).astype(int); BW = get(j, v, bat["WEIGHTS_0"]).astype(float)
            BW /= {5121: 255.0, 5123: 65535.0}.get(j["accessors"][bat["WEIGHTS_0"]]["componentType"], 1.0)
            I_ = get(j, v, b0["indices"]).reshape(-1, 3); used = np.unique(I_[~((I_[:, 0] == I_[:, 1]) & (I_[:, 1] == I_[:, 2]))].reshape(-1))
            dd, ii = cKDTree(BP[used]).query(P[LIP:], k=4); wk = 1 / np.maximum(dd, 1e-4); wk /= wk.sum(1, keepdims=True)
            L = np.zeros((len(P) - LIP, nj))
            for kk in range(4):
                q = used[ii[:, kk]]
                for c_ in range(4): np.add.at(L, (np.arange(len(L)), BJ[q, c_]), wk[:, kk] * BW[q, c_])
            D[LIP:] = L; print(f"  덮개 {len(L)}점: 손목 살 무게 (가장 가까운 살까지 평균 {dd[:, 0].mean()*1000:.1f}mm)")
        top = np.argsort(-D, 1)[:, :4]; tw = np.take_along_axis(D, top, 1); tw /= tw.sum(1, keepdims=True)
        at["JOINTS_0"] = add(j, v, top.astype(np.uint16), 5123, "VEC4", 34962); at["WEIGHTS_0"] = add(j, v, tw.astype(np.float32), 5126, "VEC4", 34962)
        print(f"  {m_['name']}: 점 {len(P)}개 무게 고름 ({IT}번, 이웃 {KN})")
save(j, v, dst); print("→", dst)
