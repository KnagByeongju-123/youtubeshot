"""GLB 사람 모델: 다른 모델의 손을 통째로 옮겨 붙임 (사용자 2026-11-29 '1번이나 2번 손을 복사해서 붙여넣는 게 나을 듯' — 여자아나운서4 엄지 살이 겹쳐 접혀 고치기 어려웠음)
   1) 손 뼈 자리(손목·손가락 마디)로 줄 모델(1번) 손을 받을 모델(4번) 손에 겹치는 닮은꼴 변환(회전·이동·크기)
   2) 받을 모델의 손 살(손·손가락 뼈가 가장 센, 셔츠 커프스 끝보다 손 쪽, 흰 천이 아닌 곳)을 지움
   3) 줄 모델 손 살(커프스 끝 --겹침 만큼 안쪽부터, 흰 칠 빼고)을 겉면 그림째 'Hand_Graft' 부품으로 넣고, 받을 모델의 손가락 뼈를 줄 모델 손가락 자리로 옮김
      (손 그림 색은 받을 모델 손 살색 평균에 맞춤)
   사용: python 애니3D/glb_손이식.py <줄 모델.glb> <받을 모델.glb> <결과.glb> [--겹침 0.02]"""
import sys, os, io; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
from PIL import Image
a = sys.argv[1:]; OV = 0.02
if "--겹침" in a: i = a.index("--겹침"); OV = float(a[i + 1]); del a[i:i + 2]
srcf, dstf, outf = a
FING = ["Thumb", "Index", "Middle", "Ring", "Little"]


def q2m(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def local(nd):
    if "matrix" in nd: return np.array(nd["matrix"]).reshape(4, 4).T
    M = np.eye(4); M[:3, :3] = q2m(nd.get("rotation", [0, 0, 0, 1])) * np.array(nd.get("scale", [1, 1, 1])); M[:3, 3] = nd.get("translation", [0, 0, 0]); return M


def model(f):
    j, v = load(f); pr = j["meshes"][0]["primitives"][0]; at = pr["attributes"]
    d = dict(j=j, v=v, pr=pr, P=get(j, v, at["POSITION"]).astype(float), N=get(j, v, at["NORMAL"]).astype(float), UV=get(j, v, at["TEXCOORD_0"]).astype(float),
             J=get(j, v, at["JOINTS_0"]).astype(int), W=get(j, v, at["WEIGHTS_0"]).astype(float), I=get(j, v, pr["indices"]).reshape(-1, 3).astype(np.int64))
    d["W"] /= {5121: 255.0, 5123: 65535.0}.get(j["accessors"][at["WEIGHTS_0"]]["componentType"], 1.0)
    sk = j["skins"][0]; d["names"] = [j["nodes"][q]["name"] for q in sk["joints"]]
    ibm = get(j, v, sk["inverseBindMatrices"]).reshape(-1, 4, 4); d["JP"] = {n: np.linalg.inv(m.T)[:3, 3] for n, m in zip(d["names"], ibm)}
    d["dom"] = d["J"][np.arange(len(d["J"])), d["W"].argmax(1)]
    mat = j["materials"][pr["material"]]; img = j["images"][j["textures"][mat["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]
    d["img"] = img; d["tex"] = np.asarray(Image.open(io.BytesIO(v[img["bufferView"]])).convert("RGB")).astype(float)
    h, w = d["tex"].shape[:2]; uv = d["UV"]; d["col"] = d["tex"][np.clip((uv[:, 1] * h).astype(int), 0, h - 1), np.clip((uv[:, 0] * w).astype(int), 0, w - 1)]
    c = d["col"]; d["white"] = (c.min(1) > 175) & (c.max(1) - c.min(1) < 40)
    return d


A = model(srcf); B = model(dstf)
def umeyama(X, Y, w):
    w = w / w.sum(); mx, my = w @ X, w @ Y; X0, Y0 = X - mx, Y - my
    C = (Y0 * w[:, None]).T @ X0; U, S, Vt = np.linalg.svd(C); D = np.eye(3); D[2, 2] = np.sign(np.linalg.det(U @ Vt))
    R = U @ D @ Vt; s = (S * np.diag(D)).sum() / (w @ (X0 ** 2).sum(1)); return s, R, my - s * R @ mx


Bj, Bv = B["j"], B["v"]; N = Bj["nodes"]
par = {c: i for i, nd in enumerate(N) for c in nd.get("children", [])}
def world(i):
    M = local(N[i])
    while i in par: i = par[i]; M = local(N[i]) @ M
    return M
NI = {N[q]["name"]: q for q in Bj["skins"][0]["joints"]}
newP, newN, newUV, newJ, newW, newI = [], [], [], [], [], []
killB = np.zeros(len(B["I"]), bool); PAINT = []; SIDES = []
for s in "LR":
    hb = [f"Hand.{s}"] + [f"{f}{k}.{s}" for f in FING for k in (1, 2, 3)]
    keys = [f"Hand.{s}"] + [f"{f}1.{s}" for f in FING] + [f"{f}2.{s}" for f in FING]
    X = np.array([A["JP"][k] for k in keys]); Y = np.array([B["JP"][k] for k in keys]); wts = np.array([4] + [2] * 5 + [1] * 5, float)
    sc, R, t = umeyama(X, Y, wts)
    err = np.linalg.norm((X @ R.T) * sc + t - Y, axis=1)
    # 받을 모델: 커프스 끝 (손목 축 따라 흰 천 점의 가장 손 쪽)
    hB, fB = B["JP"][f"Hand.{s}"], B["JP"][f"ForeArm.{s}"]; axB = (hB - fB) / np.linalg.norm(hB - fB); tB = (B["P"] - hB) @ axB
    rB = np.linalg.norm((B["P"] - hB) - np.outer(tB, axB), axis=1)
    wm = B["white"] & (np.abs(tB) < 0.05) & (rB < 0.07)
    cuff = np.percentile(tB[wm], 97) if wm.sum() > 20 else 0.0; SIDES.append((hB, axB, cuff))
    cB = B["col"]; skinlike = (cB[:, 0] > cB[:, 2] + 25) & (cB[:, 0] > 120)
    nearB = np.linalg.norm(B["P"] - hB, axis=1) < 0.25
    bidx = [B["names"].index(n) for n in hb]
    # 지울 4번 손: 커프스 끝보다 손 쪽이면서 (손·손가락 뼈 살이거나 살색) — 흰 칠 판정은 커프스 둘레(끝 +2cm 안)에서만 (밝은 피부가 흰 천으로 잘못 걸려 구멍이 났음)
    whiteB = B["white"] & (tB < cuff + 0.02)
    # 커프스 안쪽 손목 살도 --겹침 보다 조금 덜 깊이까지 지움 (손목을 꺾으면 남은 4번 살이 커프스 밖으로 비져나와 1번 살과 겹쳐 보였음)
    handB = nearB & (tB > cuff - OV + 0.004) & ~whiteB & ((np.isin(B["dom"], bidx) & (tB > cuff - 0.002)) | skinlike)   # 커프스 안쪽은 살색만 (소매·커프스 천은 남김)
    killB |= handB[B["I"]].any(1) & (tB[B["I"]].mean(1) > cuff - OV + 0.004)
    cenB = B["P"][B["I"]].mean(1); sgx = np.sign(hB[0])
    fidx = [B["names"].index(f"{f}{k}.{s}") for f in FING for k in (1, 2, 3)]
    killB |= np.isin(B["dom"][B["I"]], fidx).all(1)                                  # 4번 손가락 살은 모두
    killB |= (np.linalg.norm(cenB - hB, axis=1) < 0.28) & (((cenB - hB) @ axB) > cuff + 0.004) & (cenB[:, 0] * sgx > hB[0] * sgx - 0.1)   # 커프스 끝 너머는 모두 손 (손가락 끝에 남던 조각)
    # 줄 모델 손 살 → 받을 모델 자리로
    PA = (A["P"] @ R.T) * sc + t; NA = A["N"] @ R.T
    tA = (PA - hB) @ axB
    # 커프스 안쪽 손목 살을 4번 커프스·소매 안쪽 모양에 맞춤: 각도마다 남는 천(흰 커프스·소매)의 가장 안쪽 반지름 - 3mm
    #   (가늘면 커프스 안이 검게 비어 보이고, 굵으면 손목을 꺾을 때 소매 옆으로 비져나왔음)
    e1_ = np.cross(axB, [0, 0, 1.0]); e1_ /= np.linalg.norm(e1_); e2_ = np.cross(axB, e1_)
    def polar(Q, t_):
        r_ = (Q - hB) - np.outer(t_, axB); return np.arctan2(r_ @ e2_, r_ @ e1_), np.linalg.norm(r_, axis=1), r_
    cloth = nearB & ~skinlike & (tB > cuff - OV - 0.01) & (tB < cuff + 0.003) & (rB < 0.07)
    angB, radB, _ = polar(B["P"][cloth], tB[cloth]); tBc = tB[cloth]
    NA_, NT_ = 36, 8; tbins = np.linspace(cuff - OV - 0.01, cuff + 0.003, NT_ + 1); abins = np.linspace(-np.pi, np.pi, NA_ + 1)
    inner = np.full((NT_, NA_), np.nan)
    ia = np.clip(np.digitize(angB, abins) - 1, 0, NA_ - 1); it_ = np.clip(np.digitize(tBc, tbins) - 1, 0, NT_ - 1)
    for a__, t__, r__ in zip(ia, it_, radB):
        if np.isnan(inner[t__, a__]) or r__ < inner[t__, a__]: inner[t__, a__] = r__
    for t__ in range(NT_):        # 빈 칸은 이웃 각도로
        ok_ = ~np.isnan(inner[t__])
        if ok_.sum() >= 3: inner[t__] = np.interp(np.arange(NA_), np.where(ok_)[0], inner[t__, ok_], period=NA_)
    angA, radA, rvA = polar(PA, tA)
    inside = (tA < cuff + 0.003) & (tA > cuff - OV - 0.01)
    ja = np.clip(np.digitize(angA, abins) - 1, 0, NA_ - 1); jt = np.clip(np.digitize(tA, tbins) - 1, 0, NT_ - 1)
    tgt_ = inner[jt, ja] - 0.003
    fit = inside & ~np.isnan(tgt_) & (radA > 0.005)
    w_ = np.clip((cuff + 0.003 - tA) / 0.006, 0, 1)                          # 커프스 끝에서 바깥 손으로 부드럽게
    tgt_ = np.clip(tgt_, radA * 0.82, radA * 1.25)                            # 엉뚱한 점에 끌려가지 않게 (±)
    newr = radA + (tgt_ - radA) * w_
    PA[fit] = hB + np.outer(tA[fit], axB) + rvA[fit] / radA[fit, None] * newr[fit, None]
    print(f"    손목 살 {int(fit.sum())}점을 커프스 안쪽 모양에 맞춤 (반지름 {np.nanmin(inner) * 100:.1f}~{np.nanmax(inner) * 100:.1f}cm)")
    aidx = [A["names"].index(n) for n in hb]
    keepA = np.isin(A["dom"], aidx + [A["names"].index(f"ForeArm.{s}")]) & (tA > cuff - OV) & (np.linalg.norm(PA - hB, axis=1) < 0.3)   # 손목 살은 아래팔 뼈 살이기도 함 — 빼면 커프스 안이 비어 검게 보였음
    fA = A["I"][keepA[A["I"]].all(1)]
    # 줄 모델 손목에 칠해진 흰 커프스 → 살색으로 (잘라 내면 들쭉날쭉한 구멍이 났음)
    wf = fA[(A["white"][fA].any(1)) & (tA[fA].mean(1) < cuff + 0.03)]
    PAINT.append(wf)
    used = np.unique(fA); remap = -np.ones(len(PA), int); base = sum(len(p) for p in newP); remap[used] = np.arange(len(used)) + base
    newP.append(PA[used]); newN.append(NA[used] / np.linalg.norm(NA[used], axis=1, keepdims=True)); newUV.append(A["UV"][used])
    Jm = np.array([B["names"].index(A["names"][q]) if A["names"][q] in B["names"] else B["names"].index(f"Hand.{s}") for q in range(len(A["names"]))])
    newJ.append(Jm[A["J"][used]]); newW.append(A["W"][used]); newI.append(remap[fA])
    # 받을 모델 손가락 뼈를 줄 모델 손가락 자리로 (위에서부터: 부모를 먼저)
    for f in FING:
        for k in (1, 2, 3):
            nm = f"{f}{k}.{s}"; i = NI[nm]; tgt = (A["JP"][nm] @ R.T) * sc + t
            Wp = world(par[i]); loc = np.linalg.inv(Wp) @ np.r_[tgt, 1]; N[i]["translation"] = [float(x) for x in loc[:3]]; N[i].pop("matrix", None)
    print(f"  {s}: 손 겹침 오차 {np.round(err * 100, 1)}cm (크기 {sc:.3f}) · 커프스 끝 {cuff * 100:.1f}cm · 지운 4번 손 면 {int(handB[B['I']].all(1).sum())} · 붙인 1번 손 면 {len(fA)}")
# 받을 모델 손 면 지우기 (꼭짓점 하나로 모음)
pr = B["pr"]; Iall = B["I"].copy(); Iall[killB] = Iall[killB][:, :1]
ac = Bj["accessors"][pr["indices"]]; Bv[ac["bufferView"]] = Iall.reshape(-1).astype(COMP[ac["componentType"]]).tobytes()
# 같은 점을 쓰는 다른 부품(구멍막기로 만든 '틈막음' 면)도: 점 셋 모두 지운 손 살(지운 면의 점)이면 지움 — 손가락 사이를 막던 조각이 남아 손끝에 떠 있었음
gone_v = np.zeros(len(B["P"]), bool); gone_v[B["I"][killB].reshape(-1)] = True
for p_ in Bj["meshes"][0]["primitives"][1:]:
    if "indices" not in p_: continue
    a_ = Bj["accessors"][p_["indices"]]; I2 = get(Bj, Bv, p_["indices"]).reshape(-1, 3).astype(np.int64)
    P2 = get(Bj, Bv, p_["attributes"]["POSITION"]).astype(float); c2 = P2[I2].mean(1); k2 = np.zeros(len(I2), bool)
    for hB_, axB_, cuff_ in SIDES:      # 커프스 끝 너머 손 자리 (자리로 판단 — 부품마다 점 목록이 따로임)
        k2 |= (np.linalg.norm(c2 - hB_, axis=1) < 0.28) & (((c2 - hB_) @ axB_) > cuff_ - 0.004) & (c2[:, 0] * np.sign(hB_[0]) > hB_[0] * np.sign(hB_[0]) - 0.1)
    I2[k2] = I2[k2][:, :1]
    Bv[a_["bufferView"]] = I2.reshape(-1).astype(COMP[a_["componentType"]]).tobytes(); print(f"  다른 부품 면 {int(k2.sum())}개도 지움")
# 역바인드 다시 (손가락 뼈를 옮겼으므로)
sk = Bj["skins"][0]; ibm = np.stack([np.linalg.inv(world(q)) for q in sk["joints"]]).transpose(0, 2, 1).reshape(-1, 16).astype(np.float32)
Bv[Bj["accessors"][sk["inverseBindMatrices"]]["bufferView"]] = ibm.tobytes()
# 손 그림: 줄 모델 그림을 받을 모델 손 살색에 맞춤
_hb = np.isin(B["dom"], [B["names"].index(f"Hand.{s}") for s in "LR"]) & ~B["white"]
_c = B["col"].astype(float); _sk = _hb & (_c[:, 0] > 90) & (_c[:, 0] > _c[:, 1] + 6) & (_c[:, 1] > _c[:, 2] - 4)   # 살색다운 점만 (손 뼈 무게가 소매 끝 천까지 잡혀 어두운 외투 색이 섞였음 — 여자아나운서3, 2026-11-29)
skinB = np.median(B["col"][_sk if _sk.sum() > 50 else _hb], 0); print("  받을 모델 손 살색", np.round(skinB), "점", int(_sk.sum()))
skinA = np.median(A["col"][np.isin(A["dom"], [A["names"].index(f"Hand.{s}") for s in "LR"]) & ~A["white"]], 0)
gain = skinB / np.maximum(skinA, 1); print("  손 그림 색 맞춤 배율", np.round(gain, 3))
from PIL import ImageDraw, ImageFilter
Ht, Wd = A["tex"].shape[:2]; mk = Image.new("L", (Wd, Ht), 0); dr = ImageDraw.Draw(mk)
for f_ in np.concatenate(PAINT) if PAINT else []: dr.polygon([(A["UV"][k, 0] * Wd, A["UV"][k, 1] * Ht) for k in f_], fill=255)
M = np.asarray(mk.filter(ImageFilter.MaxFilter(5))) > 0; T = A["tex"].copy()
wpx = M & (T.min(2) > 150) & (T.max(2) - T.min(2) < 50)
T[wpx] = skinA; al = np.asarray(Image.fromarray((wpx * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))).astype(float)[..., None] / 255
T = A["tex"] * (1 - al) + T * al; print(f"  1번 손목 흰 칠 그림 칸 {int(wpx.sum())}개를 살색으로")
buf = io.BytesIO(); Image.fromarray(np.clip(T * gain, 0, 255).astype(np.uint8)).save(buf, "PNG")
Bv.append(buf.getvalue()); Bj["bufferViews"].append({"buffer": 0, "byteLength": len(Bv[-1])})
Bj["images"].append({"name": "Hand_Graft", "mimeType": "image/png", "bufferView": len(Bj["bufferViews"]) - 1})
Bj["textures"].append({"source": len(Bj["images"]) - 1, "sampler": 0} if Bj.get("samplers") else {"source": len(Bj["images"]) - 1})
Bj["materials"].append({"name": "Hand_Graft", "doubleSided": True, "pbrMetallicRoughness": {"baseColorTexture": {"index": len(Bj["textures"]) - 1}, "metallicFactor": 0.0, "roughnessFactor": 0.6}})
P_ = np.concatenate(newP).astype(np.float32); N_ = np.concatenate(newN).astype(np.float32); UV_ = np.concatenate(newUV).astype(np.float32)
J_ = np.concatenate(newJ).astype(np.uint16); W_ = np.concatenate(newW).astype(np.float32); W_ /= W_.sum(1, keepdims=True); I_ = np.concatenate(newI).reshape(-1).astype(np.uint32)
prim = {"attributes": {"POSITION": add(Bj, Bv, P_, 5126, "VEC3", 34962, True), "NORMAL": add(Bj, Bv, N_, 5126, "VEC3", 34962), "TEXCOORD_0": add(Bj, Bv, UV_, 5126, "VEC2", 34962),
                       "JOINTS_0": add(Bj, Bv, J_, 5123, "VEC4", 34962), "WEIGHTS_0": add(Bj, Bv, W_, 5126, "VEC4", 34962)},
        "indices": add(Bj, Bv, I_, 5125, "SCALAR", 34963), "material": len(Bj["materials"]) - 1}
Bj["meshes"].append({"name": "Hand_Graft", "primitives": [prim]})
body = next(i for i, n in enumerate(N) if n.get("mesh") == 0)
N.append({"name": "Hand_Graft", "mesh": len(Bj["meshes"]) - 1, "skin": N[body].get("skin", 0)}); ni = len(N) - 1
if body in par: N[par[body]]["children"].append(ni)
else: Bj["scenes"][0]["nodes"].append(ni)
# 4번 손을 지운 손목 테(열린 모서리 고리)를 어두운 안감색 면으로 막음 — 소매 안이 비어 검은 틈·하늘이 보였음 (촬영 도구의 구멍 채우기는 살색 그림을 끌어와 조각처럼 보였음)
E = np.concatenate([Iall[:, [0, 1]], Iall[:, [1, 2]], Iall[:, [2, 0]]]); E = E[E[:, 0] != E[:, 1]]
_, gv = np.unique(np.round(B["P"] * 2e4).astype(np.int64), axis=0, return_inverse=True); gv = gv.reshape(-1)
Eg = np.sort(gv[E], 1); u_, inv_, cnt_ = np.unique(Eg, axis=0, return_inverse=True, return_counts=True)
bd = Eg[cnt_[inv_.reshape(-1)] == 1]
rep = {}; [rep.setdefault(int(gv[k]), k) for k in range(len(gv))]
capP, capJ, capW, capI = [], [], [], []
for hB_, axB_, cuff_ in SIDES:
    pos_ = B["P"][[rep[int(a_)] for a_ in bd[:, 0]]]
    near_ = (np.linalg.norm(pos_ - hB_, axis=1) < 0.12) & (((pos_ - hB_) @ axB_) > cuff_ - OV - 0.01)
    E2 = bd[near_]
    if not len(E2): continue
    vs = np.unique(E2); vi = [rep[int(x)] for x in vs]; ctr = B["P"][vi].mean(0)
    base = len(capP) and sum(len(x) for x in capP) or 0
    loc = {int(x): k for k, x in enumerate(vs)}
    capP.append(np.vstack([B["P"][vi], ctr])); capJ.append(np.vstack([B["J"][vi], B["J"][vi[0]]])); capW.append(np.vstack([B["W"][vi], B["W"][vi[0]]]))
    c_ = base + len(vs)
    for a_, b_ in E2: capI += [base + loc[int(a_)], base + loc[int(b_)], c_]
    print(f"  손목 테 막음: 모서리 {len(E2)}개")
if capP and "--덮개" in sys.argv:
    Bj["materials"].append({"name": "Wrist_Cap", "doubleSided": True, "pbrMetallicRoughness": {"baseColorFactor": [0.02, 0.022, 0.03, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.9}})
    cP = np.concatenate(capP).astype(np.float32); cW = np.concatenate(capW).astype(np.float32); cW /= cW.sum(1, keepdims=True)
    pr2 = {"attributes": {"POSITION": add(Bj, Bv, cP, 5126, "VEC3", 34962, True), "JOINTS_0": add(Bj, Bv, np.concatenate(capJ).astype(np.uint16), 5123, "VEC4", 34962),
                          "WEIGHTS_0": add(Bj, Bv, cW, 5126, "VEC4", 34962)}, "indices": add(Bj, Bv, np.array(capI, np.uint32), 5125, "SCALAR", 34963), "material": len(Bj["materials"]) - 1}
    Bj["meshes"].append({"name": "Wrist_Cap", "primitives": [pr2]})
    N.append({"name": "Wrist_Cap", "mesh": len(Bj["meshes"]) - 1, "skin": N[body].get("skin", 0)}); ni2 = len(N) - 1
    if body in par: N[par[body]]["children"].append(ni2)
    else: Bj["scenes"][0]["nodes"].append(ni2)
save(Bj, Bv, outf); print("→", outf)
