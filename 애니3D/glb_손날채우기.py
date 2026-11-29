"""GLB 사람 모델: 검지 뿌리 ~ 엄지 뿌리 사이 손바닥 가장자리(엄지 쪽)를 살을 덧붙여 일자로 (사용자 표시 2026-11-29 여자아나운서4 '체크 부분에 살을 덧붙여줘, 일자로')
   손 축(손목→중지 뿌리) u, 엄지 쪽 옆 방향 r(중지→검지 뿌리), 손바닥 면 방향 n 으로 놓고,
   엄지 뿌리(Thumb1) ~ 검지 뿌리(Index1) 높이의 칸(u 3mm × n 4mm)마다 가장 바깥(r 최대) 살이 검지 바깥 끝 r 보다 안쪽이면
   그 칸의 가장자리 띠(안쪽 --띠 m)를 바깥으로 밀어 그 선까지 채움. 엄지 몸통(Thumb2·3)·검지(Index2·3) 살은 재지도 옮기지도 않음. 옮긴 양은 이웃끼리 고르게
   사용: python 애니3D/glb_손날채우기.py <입력.glb> <결과.glb> [--띠 0.02] [--번 15] [--여유 0.0]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
a = sys.argv[1:]; BAND, NS, EXTRA = 0.02, 15, 0.0
if "--띠" in a: i = a.index("--띠"); BAND = float(a[i + 1]); del a[i:i + 2]
if "--번" in a: i = a.index("--번"); NS = int(a[i + 1]); del a[i:i + 2]
if "--여유" in a: i = a.index("--여유"); EXTRA = float(a[i + 1]); del a[i:i + 2]
src, dst = a
j, v = load(src); pr = j["meshes"][0]["primitives"][0]; at = pr["attributes"]
P = get(j, v, at["POSITION"]).astype(float); NM = get(j, v, at["NORMAL"]).astype(float)
Jd = get(j, v, at["JOINTS_0"]).astype(int); Wd = get(j, v, at["WEIGHTS_0"]).astype(float); DOM = Jd[np.arange(len(Jd)), Wd.argmax(1)]
sk = j["skins"][0]; names = [j["nodes"][q]["name"] for q in sk["joints"]]
ibm = get(j, v, sk["inverseBindMatrices"]).reshape(-1, 4, 4); JP = {n: np.linalg.inv(m.T)[:3, 3] for n, m in zip(names, ibm)}
I = get(j, v, pr["indices"]).reshape(-1, 3).astype(np.int64); I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]
D = np.zeros_like(P)
for s in "LR":
    h, mid, ix, t1 = JP[f"Hand.{s}"], JP[f"Middle1.{s}"], JP[f"Index1.{s}"], JP[f"Thumb1.{s}"]
    u = (mid - h) / np.linalg.norm(mid - h); r = ix - mid; r -= u * (r @ u); r /= np.linalg.norm(r); n = np.cross(u, r)
    skip = np.isin(DOM, [names.index(f"{f}{k}.{s}") for f in ("Thumb", "Index") for k in (2, 3)])
    X = P - h; tu, tr, tn = X @ u, X @ r, X @ n
    near = (np.linalg.norm(X, axis=1) < 0.2) & ~skip
    # 검지 바깥 끝 r: 검지 뿌리 높이 ±5mm 의 검지(Index1) 살 중 가장 바깥
    ixm = near & (DOM == names.index(f"Index1.{s}")) & (np.abs(tu - (ix - h) @ u) < 0.005)
    r_edge = np.percentile(tr[ixm], 98) + EXTRA if ixm.sum() > 10 else (ix - h) @ r + 0.008
    u0, u1 = (t1 - h) @ u, (ix - h) @ u
    reg = near & (tu > u0) & (tu < u1 + 0.003)
    ub = np.floor(tu / 0.003).astype(int); nb = np.floor(tn / 0.004).astype(int)
    moved = 0
    for key in set(zip(ub[reg], nb[reg])):
        cell = reg & (ub == key[0]) & (nb == key[1])
        mx = tr[cell].max(); gap = r_edge - mx
        if gap <= 0: continue
        # 검지 뿌리 쪽은 그대로 이어지게, 엄지 뿌리 쪽 끝은 조금씩 (위·아래 끝 부드럽게)
        tt = (key[0] * 0.003 - u0) / max(u1 - u0, 1e-6); fu = np.clip(min(tt, 1 - tt) / 0.15, 0, 1); fu = fu * fu * (3 - 2 * fu)
        band = np.clip((tr[cell] - (mx - BAND)) / BAND, 0, 1); band = band * band * (3 - 2 * band)
        D[cell] += (gap * fu * band)[:, None] * r; moved += int((band > 0).sum())
    print(f"  {s}: 검지 바깥 끝 r {r_edge * 100:.1f}cm, 손바닥 가장자리 점 {moved}개를 그 선까지 밀어냄 (높이 {u0 * 100:.1f}~{u1 * 100:.1f}cm)")
_, g = np.unique(np.round(P * 2e4).astype(np.int64), axis=0, return_inverse=True); g = g.reshape(-1); G = g.max() + 1; cnt = np.bincount(g, minlength=G)[:, None]
Dg = np.zeros((G, 3)); np.add.at(Dg, g, D); Dg /= cnt
gi = g[I]; e = np.concatenate([gi[:, [0, 1]], gi[:, [1, 2]], gi[:, [2, 0]]]); e = e[e[:, 0] != e[:, 1]]; e = np.unique(np.concatenate([e, e[:, ::-1]]), axis=0)
deg = np.bincount(e[:, 0], minlength=G).astype(float)
act = np.linalg.norm(Dg, axis=1) > 1e-6
for _ in range(3): nb_ = np.zeros(G, bool); nb_[e[act[e[:, 0]], 1]] = True; act |= nb_
for _ in range(NS):
    sm = np.zeros_like(Dg); np.add.at(sm, e[:, 0], Dg[e[:, 1]])
    Dg = np.where(act[:, None] & (deg[:, None] > 0), 0.5 * Dg + 0.5 * sm / np.maximum(deg, 1)[:, None], Dg)
Pn = P + Dg[g]
gp = np.zeros((G, 3)); np.add.at(gp, g, Pn); gp /= cnt
fn = np.cross(gp[gi[:, 1]] - gp[gi[:, 0]], gp[gi[:, 2]] - gp[gi[:, 0]]); vn = np.zeros((G, 3)); [np.add.at(vn, gi[:, k], fn) for k in range(3)]
vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12); ch = act[g]
sg = np.sign(np.sum(NM[ch] * vn[g[ch]], 1)); sg[sg == 0] = 1; NM[ch] = vn[g[ch]] * sg[:, None]
for acc, arr in ((at["POSITION"], Pn), (at["NORMAL"], NM)):
    ac = j["accessors"][acc]; assert ac.get("byteOffset", 0) == 0; arr = arr.astype(np.float32); v[ac["bufferView"]] = arr.tobytes()
    if "min" in ac: ac["min"] = arr.min(0).tolist(); ac["max"] = arr.max(0).tolist()
save(j, v, dst); print("→", dst)
