"""GLB 사람 모델: 이미 붙인 흰 블라우스 띠('Cuff' 부품)의 둘레만 줄이거나 키움 (사용자 2026-11-30 여자아나운서1 '링 사이즈를 작게')
   띠 점마다 아래팔→손 뼈 줄기에서 떨어진 거리(반지름)를 --줄임 m 만큼 줄임 (길이·뼈 무게는 그대로). 음수면 키움.
   사용: python 애니3D/glb_커프스크기.py <입력.glb> <결과.glb> [--줄임 0.004] [--최소틈 0.003]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
a = sys.argv[1:]
def opt(k, d):
    if k in a: i = a.index(k); x = a[i + 1]; del a[i:i + 2]; return float(x)
    return d
DR, MINGAP = opt("--줄임", 0.004), opt("--최소틈", 0.003)
src, dst = a
j, v = load(src)
sk = j["skins"][0]; names = [j["nodes"][q]["name"] for q in sk["joints"]]
ibm = get(j, v, sk["inverseBindMatrices"]).reshape(-1, 4, 4); JP = {n: np.linalg.inv(m.T)[:3, 3] for n, m in zip(names, ibm)}
# 원래 띠 안쪽에 있던 살·소매 — 줄인 띠가 그것보다 작아지지 않게 최소 틈을 지킴
skinP = []
for m_ in j["meshes"]:
    if m_.get("name") == "Cuff": continue
    for pr_ in m_["primitives"]:
        if "JOINTS_0" not in pr_["attributes"]: continue
        Jd = get(j, v, pr_["attributes"]["JOINTS_0"]).astype(int); Wd = get(j, v, pr_["attributes"]["WEIGHTS_0"]).astype(float)
        D = Jd[np.arange(len(Jd)), Wd.argmax(1)]
        P_ = get(j, v, pr_["attributes"]["POSITION"]).astype(float)
        I_ = get(j, v, pr_["indices"]).reshape(-1, 3)
        used = np.unique(I_[~((I_[:, 0] == I_[:, 1]) & (I_[:, 1] == I_[:, 2]))].reshape(-1))   # 지운 면의 점은 빼고
        skinP.append(P_[used])          # 살·소매 모두 — 원래 띠 안에 있던 것(소매 끝 들쭉날쭉 포함)보다 작아지면 소매가 띠를 뚫고 보였음
skinP = np.concatenate(skinP)
for m_ in j["meshes"]:
    if m_.get("name") != "Cuff": continue
    for pr_ in m_["primitives"]:
        P = get(j, v, pr_["attributes"]["POSITION"]).astype(float); N = P.copy()
        for s in "LR":
            h, f = JP[f"Hand.{s}"], JP[f"ForeArm.{s}"]; ax = (h - f) / np.linalg.norm(h - f)
            sel = np.sign(P[:, 0]) == np.sign(h[0])
            X = P[sel] - h; t = X @ ax; rad = X - np.outer(t, ax); r = np.linalg.norm(rad, axis=1)
            # 같은 높이·같은 방향의 살 반지름
            Xs = skinP - h; ts = Xs @ ax; rs_v = Xs - np.outer(ts, ax); rs = np.linalg.norm(rs_v, axis=1)
            near = np.abs(ts) < 0.05; Xs, ts, rs_v, rs = Xs[near], ts[near], rs_v[near], rs[near]
            newr = r - DR
            for i in range(len(X)):
                m = (np.abs(ts - t[i]) < 0.004) & (rs < r[i] - 0.0005)
                if m.any():
                    cosang = (rs_v[m] @ rad[i]) / np.maximum(rs[m] * r[i], 1e-9)
                    mm = cosang > 0.97
                    if mm.any(): newr[i] = max(newr[i], rs[m][mm].max() + MINGAP)
            newr = np.minimum(newr, r) if DR > 0 else newr
            N[np.where(sel)[0]] = h + np.outer(t, ax) + rad * (newr / np.maximum(r, 1e-9))[:, None]
            print(f"  {s}: 띠 반지름 {r.mean()*100:.2f}cm → {newr.mean()*100:.2f}cm (가장 많이 줄인 곳 {(r-newr).max()*1000:.1f}mm, 가장 적게 {(r-newr).min()*1000:.1f}mm)")
        pr_["attributes"]["POSITION"] = add(j, v, N.astype(np.float32), 5126, "VEC3", 34962, True)
save(j, v, dst); print("→", dst)
