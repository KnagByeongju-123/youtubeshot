"""GLB 사람 모델: 다른 모델의 머리(얼굴·머리카락)를 통째로 옮겨 붙임 (사용자 2026-11-30 '모델 2번에 모델 3 얼굴과 교체 테스트')
   1) 목·머리·어깨 뼈 자리로 줄 모델(3번) 머리를 받을 모델(2번)에 겹치는 닮은꼴 변환(회전·이동·크기)
   2) 받을 모델에서 목 중간(--자름, 목→머리 뼈 길이의 비율) 위의 머리 살(머리·턱·얼굴 뼈가 가장 센 점)을 지움 — 모든 재질 조각에서
   3) 줄 모델 머리 살(머리 뼈 쪽이 가장 센 점: 얼굴·머리카락, 자름보다 --겹침 m 아래부터)을 겉면 그림째 'Head_Graft' 부품으로 붙임.
      뼈는 같은 이름(Head·Neck·Jaw), 없으면 Head. 그림 색은 받을 모델 목 살색에 맞춤
   사용: python 애니3D/glb_머리이식.py <줄 모델.glb> <받을 모델.glb> <결과.glb> [--자름 0.35] [--겹침 0.012] [--크기 1.0(키 비율에 곱함)] [--목 0.02(목 줄이기 m)] [--얼굴색 0.88,0.82,0.78(그림 색 배율, 없으면 자동)]"""
import sys, os, io; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
from PIL import Image
a = sys.argv[1:]
def opt(k, d):
    if k in a: i = a.index(k); x = a[i + 1]; del a[i:i + 2]; return float(x)
    return d
FACEC = None
if "--얼굴색" in a: i_ = a.index("--얼굴색"); FACEC = [float(x) for x in a[i_ + 1].split(",")]; del a[i_:i_ + 2]
CUT, OV, SIZE, NECK = opt("--자름", 0.35), opt("--겹침", 0.012), opt("--크기", 1.0), opt("--목", 0.0); srcf, dstf, outf = a

def skin_info(j, v):
    sk = j["skins"][0]; names = [j["nodes"][q]["name"] for q in sk["joints"]]
    ibm = get(j, v, sk["inverseBindMatrices"]).reshape(-1, 4, 4); JP = {n: np.linalg.inv(m.T)[:3, 3] for n, m in zip(names, ibm)}
    return names, JP
def head_chain(j, names):
    """Head 뼈와 그 아래(턱·눈·입 등) 뼈 번호"""
    N = j["nodes"]; idx = {N[q]["name"]: q for q in j["skins"][0]["joints"]}
    out, st = set(), [idx["Head"]]
    while st:
        q = st.pop(); out.add(N[q]["name"]); st += [c for c in N[q].get("children", []) if N[c].get("name") in idx]
    return [names.index(n) for n in out if n in names]
def prim_data(j, v, pr):
    at = pr["attributes"]; d = dict(P=get(j, v, at["POSITION"]).astype(float), J=get(j, v, at["JOINTS_0"]).astype(int), W=get(j, v, at["WEIGHTS_0"]).astype(float),
                                   I=get(j, v, pr["indices"]).reshape(-1, 3).astype(np.int64))
    d["W"] /= {5121: 255.0, 5123: 65535.0}.get(j["accessors"][at["WEIGHTS_0"]]["componentType"], 1.0)
    d["dom"] = d["J"][np.arange(len(d["J"])), d["W"].argmax(1)]; return d
def umeyama(X, Y, w):
    w = w / w.sum(); mx, my = w @ X, w @ Y; X0, Y0 = X - mx, Y - my
    C = (Y0 * w[:, None]).T @ X0; U, S, Vt = np.linalg.svd(C); D = np.eye(3); D[2, 2] = np.sign(np.linalg.det(U @ Vt))
    R = U @ D @ Vt; s = (S * np.diag(D)).sum() / (w @ (X0 ** 2).sum(1)); return s, R, my - s * R @ mx

Aj, Av = load(srcf); Bj, Bv = load(dstf)
An, AJP = skin_info(Aj, Av); Bn, BJP = skin_info(Bj, Bv)
Am = max((m for m in Aj["meshes"]), key=lambda m: Aj["accessors"][m["primitives"][0]["attributes"]["POSITION"]]["count"])   # 줄 모델 몸 (가장 큰 부품)
Bm = max((m for m in Bj["meshes"]), key=lambda m: sum(Bj["accessors"][p["attributes"]["POSITION"]]["count"] for p in m["primitives"]))
keys = ["Neck", "Head", "Shoulder.L", "Shoulder.R", "Chest"]
X = np.array([AJP[k] for k in keys]); Y = np.array([BJP[k] for k in keys]); sc, R, t = umeyama(X, Y, np.array([3, 4, 1, 1, 0.5]))
# 크기는 두 모델 전체 키 비율로, 자리는 목뿌리(Neck 뼈)에 맞춤 — 목→머리 뼈 길이로 맞추면 3번(머리 뼈가 머리 위쪽·목이 김)이 바늘머리처럼 작아졌음
def height(j, v):
    ys = [get(j, v, p["attributes"]["POSITION"])[:, 1] for m in j["meshes"] for p in m["primitives"]]; ys = np.concatenate(ys); return ys.max() - ys.min()
sc = height(Bj, Bv) / height(Aj, Av) * SIZE; t = BJP["Neck"] - sc * R @ AJP["Neck"]
# NECK = 목 줄이기 m (사용자 2026-11-30 '목 길이를 조금 짧게'): 머리를 목 쪽으로 내려 붙임
t = t - NECK * (BJP["Head"] - BJP["Neck"]) / np.linalg.norm(BJP["Head"] - BJP["Neck"])
print(f"  닮은꼴: 크기 {sc:.3f}, 목 오차 {np.linalg.norm(sc * R @ AJP['Neck'] + t - BJP['Neck']) * 100:.1f}cm")
nB, hB = BJP["Neck"], BJP["Head"]; axB = (hB - nB) / np.linalg.norm(hB - nB); Lb = np.linalg.norm(hB - nB); cutT = CUT * Lb
# 받을 모델: 머리 살 지우기 (모든 재질 조각)
hcB = head_chain(Bj, Bn); neck_skin = []
for p in Bm["primitives"]:
    d = prim_data(Bj, Bv, p); tB = (d["P"] - nB) @ axB
    kill = np.isin(d["dom"][d["I"]], hcB).all(1) & (tB[d["I"]].min(1) > cutT - 0.004)
    kill |= (tB[d["I"]].min(1) > cutT + 0.02) & np.isin(d["dom"][d["I"]], hcB + [Bn.index("Neck")]).all(1)
    I2 = d["I"].copy(); I2[kill] = I2[kill][:, :1]
    ac = Bj["accessors"][p["indices"]]; Bv[ac["bufferView"]] = I2.reshape(-1).astype(COMP[ac["componentType"]]).tobytes()
    print(f"  받을 모델 조각: 머리 면 {int(kill.sum())}/{len(kill)} 지움")
    # 목 살색 (자름 바로 아래)
    if "TEXCOORD_0" in p["attributes"] and "material" in p:
        mat = Bj["materials"][p["material"]].get("pbrMetallicRoughness", {})
        if "baseColorTexture" in mat:
            img = Bj["images"][Bj["textures"][mat["baseColorTexture"]["index"]]["source"]]; tex = np.asarray(Image.open(io.BytesIO(Bv[img["bufferView"]])).convert("RGB")).astype(float)
            uv = get(Bj, Bv, p["attributes"]["TEXCOORD_0"]); h_, w_ = tex.shape[:2]
            m_ = (tB > cutT - 0.03) & (tB < cutT) & np.isin(d["dom"], [Bn.index("Neck")] + hcB)
            if m_.sum() > 20:
                c_ = tex[np.clip((uv[m_, 1] * h_).astype(int), 0, h_ - 1), np.clip((uv[m_, 0] * w_).astype(int), 0, w_ - 1)]
                c_ = c_[(c_[:, 0] > c_[:, 2] + 15) & (c_[:, 0] > 90)]
                if len(c_) > 10: neck_skin.append(c_)
# 줄 모델 머리 살
pr = Am["primitives"][0]; at = pr["attributes"]; d = prim_data(Aj, Av, pr)
UV = get(Aj, Av, at["TEXCOORD_0"]).astype(float); NA = get(Aj, Av, at["NORMAL"]).astype(float) if "NORMAL" in at else None
PA = (d["P"] @ R.T) * sc + t; tA = (PA - nB) @ axB
hcA = head_chain(Aj, An)
keep = np.isin(d["dom"], hcA) | ((d["dom"] == An.index("Neck")) & (tA > cutT - OV))
keep &= ~((tA < cutT - OV) & ~np.isin(d["dom"], hcA))
fA = d["I"][keep[d["I"]].all(1) & (tA[d["I"]].max(1) > cutT - OV)]
used = np.unique(fA); remap = -np.ones(len(PA), int); remap[used] = np.arange(len(used))
Jm = np.array([Bn.index(An[q]) if An[q] in Bn else Bn.index("Head") for q in range(len(An))])
mat = Aj["materials"][pr["material"]]; img = Aj["images"][Aj["textures"][mat["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]
tex = np.asarray(Image.open(io.BytesIO(Av[img["bufferView"]])).convert("RGB")).astype(float); h_, w_ = tex.shape[:2]
colA = tex[np.clip((UV[:, 1] * h_).astype(int), 0, h_ - 1), np.clip((UV[:, 0] * w_).astype(int), 0, w_ - 1)]
nm = keep & (tA > cutT - OV) & (tA < cutT + 0.03); cA = colA[nm]; cA = cA[(cA[:, 0] > cA[:, 2] + 15) & (cA[:, 0] > 90)]
gain = np.ones(3)
if not neck_skin:                              # 목에서 살색을 못 찾으면 받을 모델 전체 살색(손·목·다리)으로 (사용자 2026-11-30 '얼굴색 맞춰서')
    for p in Bm["primitives"]:
        if "TEXCOORD_0" not in p["attributes"] or "material" not in p: continue
        mt = Bj["materials"][p["material"]].get("pbrMetallicRoughness", {})
        if "baseColorTexture" not in mt: continue
        img_ = Bj["images"][Bj["textures"][mt["baseColorTexture"]["index"]]["source"]]; tx_ = np.asarray(Image.open(io.BytesIO(Bv[img_["bufferView"]])).convert("RGB")).astype(float)
        uv_ = get(Bj, Bv, p["attributes"]["TEXCOORD_0"]); hh, ww = tx_.shape[:2]
        c_ = tx_[np.clip((uv_[:, 1] * hh).astype(int), 0, hh - 1), np.clip((uv_[:, 0] * ww).astype(int), 0, ww - 1)]
        c_ = c_[(c_[:, 0] > c_[:, 1] + 8) & (c_[:, 1] > c_[:, 2] + 2) & (c_[:, 0] > 110) & (c_[:, 0] - c_[:, 2] < 110)]
        if len(c_) > 50: neck_skin.append(c_)
    cA = colA[np.isin(d["dom"], hcA)]; cA = cA[(cA[:, 0] > cA[:, 1] + 8) & (cA[:, 1] > cA[:, 2] + 2) & (cA[:, 0] > 110) & (cA[:, 0] - cA[:, 2] < 110)]
if neck_skin and len(cA) > 10:
    gain = np.median(np.concatenate(neck_skin), 0) / np.maximum(np.median(cA, 0), 1); gain = np.clip(gain, 0.8, 1.25)
if FACEC: gain = np.array(FACEC)            # 직접 정한 얼굴색 배율 (사용자 2026-11-30: 자동은 2번 그림 살색이 화면보다 밝게 잡혀 얼굴이 더 하얘졌음)
print(f"  붙일 머리 면 {len(fA)}, 점 {len(used)} · 살색 맞춤 배율 {np.round(gain, 3)}")
buf = io.BytesIO(); Image.fromarray(np.clip(tex * gain, 0, 255).astype(np.uint8)).save(buf, "JPEG", quality=92)
Bv.append(buf.getvalue()); Bj["bufferViews"].append({"buffer": 0, "byteLength": len(Bv[-1])})
Bj["images"].append({"name": "Head_Graft", "mimeType": "image/jpeg", "bufferView": len(Bj["bufferViews"]) - 1})
Bj["textures"].append({"source": len(Bj["images"]) - 1, "sampler": 0} if Bj.get("samplers") else {"source": len(Bj["images"]) - 1})
Bj["materials"].append({"name": "Head_Graft", "doubleSided": True, "pbrMetallicRoughness": {"baseColorTexture": {"index": len(Bj["textures"]) - 1}, "metallicFactor": 0.0, "roughnessFactor": 0.85}})   # 거칠기 그림이 빠져 반질반질 하얗게 떴음
attrs = {"POSITION": add(Bj, Bv, PA[used].astype(np.float32), 5126, "VEC3", 34962, True), "TEXCOORD_0": add(Bj, Bv, UV[used].astype(np.float32), 5126, "VEC2", 34962),
         "JOINTS_0": add(Bj, Bv, Jm[d["J"][used]].astype(np.uint16), 5123, "VEC4", 34962), "WEIGHTS_0": add(Bj, Bv, (d["W"][used] / d["W"][used].sum(1, keepdims=True)).astype(np.float32), 5126, "VEC4", 34962)}
if NA is not None:
    n_ = NA[used] @ R.T; attrs["NORMAL"] = add(Bj, Bv, (n_ / np.linalg.norm(n_, axis=1, keepdims=True)).astype(np.float32), 5126, "VEC3", 34962)
prim = {"attributes": attrs, "indices": add(Bj, Bv, remap[fA].reshape(-1).astype(np.uint32), 5125, "SCALAR", 34963), "material": len(Bj["materials"]) - 1}
Bj["meshes"].append({"name": "Head_Graft", "primitives": [prim]})
N = Bj["nodes"]; par = {c: i for i, nd in enumerate(N) for c in nd.get("children", [])}
bi = Bj["meshes"].index(Bm); body = next(i for i, n in enumerate(N) if n.get("mesh") == bi)
N.append({"name": "Head_Graft", "mesh": len(Bj["meshes"]) - 1, "skin": N[body].get("skin", 0)})
for k in ("translation", "rotation", "scale", "matrix"):
    if k in N[body]: N[-1][k] = N[body][k]
ni = len(N) - 1
if body in par: N[par[body]]["children"].append(ni)
else: Bj["scenes"][0]["nodes"].append(ni)
save(Bj, Bv, outf); print("→", outf)
