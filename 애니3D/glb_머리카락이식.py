"""GLB 사람 모델: 다른 모델의 머리카락만 옮겨 붙임 (사용자 2026-11-30 '머리를 옆·뒤에 더 붙여 긴 머리 스타일' → '3번 머리로 해 줘', 여자아나운서2 에 3번 긴 머리)
   1) 목·머리·어깨 뼈로 줄 모델(3번)을 받을 모델(2번)에 겹치는 닮은꼴 변환(회전 = 뼈, 크기 = 키 비율 × --크기, 자리 = 목뿌리 − --목) — glb_머리이식.py 와 같은 맞춤
   2) 줄 모델에서 머리카락 점 = 그림 색이 어둡고(밝기 < --어둠) 남색 옷이 아닌(파란 기 + 채도 큰 것 뺌) 점, 높이는 가슴 뼈 − --아래 m 위
      그 점만으로 된 면을 'Hair_Graft' 부품(그림째, 뼈 무게는 같은 이름 뼈로)으로 붙임. 머리 가운데에서 --부풀림 배로 살짝 키워 받을 모델 머리(그려진 머리)를 덮음
   3) 받을 모델의 머리카락 조각(재질 이름에 opacity·hair)은 지움 (--원래머리 남김 이면 그대로)
   사용: python 애니3D/glb_머리카락이식.py <줄 모델.glb> <받을 모델.glb> <결과.glb> [--크기 0.949] [--목 0.02] [--부풀림 1.03] [--어둠 0.22] [--아래 0.25] [--색맞춤 함|안함]"""
import sys, os, io; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
from PIL import Image
a = sys.argv[1:]
def opt(k, d):
    if k in a: i = a.index(k); x = a[i + 1]; del a[i:i + 2]; return x
    return d
SIZE, NECK, INF = float(opt("--크기", "0.949")), float(opt("--목", "0.02")), float(opt("--부풀림", "1.03"))
DARK, LOW = float(opt("--어둠", "0.22")), float(opt("--아래", "0.25")); KEEP = opt("--원래머리", "지움"); SB = float(opt("--색밝기", "0.55")); SAT = float(opt("--색진하기", "1.6")); CMATCH = opt("--색맞춤", "함")
srcf, dstf, outf = a
def skin_info(j, v):
    sk = j["skins"][0]; names = [j["nodes"][q]["name"] for q in sk["joints"]]
    ibm = get(j, v, sk["inverseBindMatrices"]).reshape(-1, 4, 4); return names, {n: np.linalg.inv(m.T)[:3, 3] for n, m in zip(names, ibm)}
def umeyama(X, Y, w):
    w = w / w.sum(); mx, my = w @ X, w @ Y; X0, Y0 = X - mx, Y - my
    C = (Y0 * w[:, None]).T @ X0; U, S, Vt = np.linalg.svd(C); D = np.eye(3); D[2, 2] = np.sign(np.linalg.det(U @ Vt)); return U @ D @ Vt
def height(j, v):
    ys = np.concatenate([get(j, v, p["attributes"]["POSITION"])[:, 1] for m in j["meshes"] for p in m["primitives"]]); return ys.max() - ys.min()
Aj, Av = load(srcf); Bj, Bv = load(dstf); An, AJP = skin_info(Aj, Av); Bn, BJP = skin_info(Bj, Bv)
keys = ["Neck", "Head", "Shoulder.L", "Shoulder.R", "Chest"]
R = umeyama(np.array([AJP[k] for k in keys]), np.array([BJP[k] for k in keys]), np.array([3, 4, 1, 1, 0.5]))
sc = height(Bj, Bv) / height(Aj, Av) * SIZE; t = BJP["Neck"] - sc * R @ AJP["Neck"]
ax = (BJP["Head"] - BJP["Neck"]); ax /= np.linalg.norm(ax); t = t - NECK * ax
Am = max(Aj["meshes"], key=lambda m: Aj["accessors"][m["primitives"][0]["attributes"]["POSITION"]]["count"]); pr = Am["primitives"][0]; at = pr["attributes"]
P = get(Aj, Av, at["POSITION"]).astype(float); UV = get(Aj, Av, at["TEXCOORD_0"]).astype(float); I = get(Aj, Av, pr["indices"]).reshape(-1, 3).astype(np.int64)
J = get(Aj, Av, at["JOINTS_0"]).astype(int); Wt = get(Aj, Av, at["WEIGHTS_0"]).astype(float); Wt /= {5121: 255.0, 5123: 65535.0}.get(Aj["accessors"][at["WEIGHTS_0"]]["componentType"], 1.0)
mat = Aj["materials"][pr["material"]]; img = Aj["images"][Aj["textures"][mat["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]
tex = np.asarray(Image.open(io.BytesIO(Av[img["bufferView"]])).convert("RGB")).astype(float) / 255; h_, w_ = tex.shape[:2]
col = tex[np.clip((UV[:, 1] * h_).astype(int), 0, h_ - 1), np.clip((UV[:, 0] * w_).astype(int), 0, w_ - 1)]
PB = (P @ R.T) * sc + t
mx, mn = col.max(1), col.min(1); sat = (mx - mn) / np.maximum(mx, 1e-4); blue = (col[:, 2] > col[:, 0] * 1.15) & (sat > 0.25) & (mx > 0.15)   # 거의 검은 머리카락(파란 기가 살짝)은 옷으로 보지 않음 — 머리카락 면 8%가 빠져 구멍이 났음
skin_ = (col[:, 0] > col[:, 2] + 0.08) & (col.mean(1) > 0.35)
cand = ~blue & ~skin_ & (PB[:, 1] > BJP["Chest"][1] - LOW)                # 살·남색 옷이 아닌 점
hair = cand & (col.mean(1) < DARK)
for _ in range(3):                                                         # 구멍 메우기: 어두운 점이 하나라도 있는 면(나머지도 후보)이면 그 면 점 모두 머리카락 — 밝은 가닥 점이 빠져 구멍이 숭숭 났음
    fsel = I[cand[I].all(1) & hair[I].any(1)]; hair = np.zeros(len(P), bool); hair[fsel.ravel()] = True
# 머리와 이어지지 않은 작은 조각(3번 가슴의 검은 핀마이크 등)은 뺌: 고른 면끼리 이어진 덩어리 중 큰 것(가장 큰 것의 5% 이상)만
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
fsel = I[hair[I].all(1)]; e_ = np.concatenate([fsel[:, [0, 1]], fsel[:, [1, 2]]])
nc, lab = connected_components(coo_matrix((np.ones(len(e_)), (e_[:, 0], e_[:, 1])), shape=(len(P), len(P))), directed=False)
sz = np.bincount(lab[hair], minlength=nc); big = sz >= max(sz.max() * 0.002, 50)   # 작은 조각만 (5% 로 하면 머리카락 가닥 덩어리까지 빠졌음); hair &= big[lab]
print(f"  머리카락 덩어리 {int((sz > 0).sum())}개 중 {int(big.sum())}개 남김")
# 머리 가운데(머리 점들의 상자 가운데)에서 살짝 부풀림
hc = PB[hair].min(0) * 0.5 + PB[hair].max(0) * 0.5; hc[1] = BJP["Head"][1]
PB = np.where(hair[:, None], hc + (PB - hc) * INF, PB)
fA = I[hair[I].all(1)]; used = np.unique(fA); remap = -np.ones(len(P), int); remap[used] = np.arange(len(used))
print(f"  닮은꼴 크기 {sc:.3f} · 머리카락 점 {int(hair.sum())} · 면 {len(fA)}")
Jm = np.array([Bn.index(An[q]) if An[q] in Bn else Bn.index("Head") for q in range(len(An))])
# 머리카락 색 맞춤 (사용자 2026-11-30 '머리카락 색상만 맞춰 줘'): 받을 모델 머리카락 조각 그림(불투명한 갈색 점)의 가운데 색·밝기를 재서,
#   옮긴 머리카락 그림의 머리카락 자리(어둡고 살·남색 아닌 곳)를 그 색으로 — 결(밝기 차이)은 살림. --색맞춤 안함 이면 그대로
T8 = np.asarray(Image.open(io.BytesIO(Av[img["bufferView"]])).convert("RGB")).astype(np.float32) / 255
if CMATCH == "함":
    refc = []
    for m in Bj["meshes"]:
        for p_ in m["primitives"]:
            mt_ = Bj["materials"][p_["material"]] if "material" in p_ else {}
            if not any(k in mt_.get("name", "").lower() for k in ("opacity", "hair")) or "baseColorTexture" not in mt_.get("pbrMetallicRoughness", {}): continue
            im_ = Bj["images"][Bj["textures"][mt_["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]
            q = np.asarray(Image.open(io.BytesIO(Bv[im_["bufferView"]])).convert("RGBA")).astype(np.float32).reshape(-1, 4) / 255
            q = q[(q[:, 3] > 0.6) & (q[:, :3].mean(1) < 0.5) & (q[:, :3].mean(1) > 0.03)]; refc.append(q[:, :3])
    if refc:
        refc = np.concatenate(refc); rc = np.median(refc, 0); rl = float(np.median(refc.mean(1)))
        mx_, mn_ = T8.max(2), T8.min(2); st_ = (mx_ - mn_) / np.maximum(mx_, 1e-4)
        bl_ = (T8[..., 2] > T8[..., 0] * 1.15) & (st_ > 0.25) & (mx_ > 0.15); sk_ = (T8[..., 0] > T8[..., 2] + 0.08) & (T8.mean(2) > 0.35)
        hm = ~bl_ & ~sk_ & (T8.mean(2) < 0.5); al = float(np.median(T8.mean(2)[hm]))
        fac = np.clip(T8.mean(2) / max(al, 1e-3), 0.3, 2.5) ** 0.85
        rcs = rc.mean() + (rc - rc.mean()) * SAT; newc = np.clip(rcs[None, None, :] * SB * fac[..., None], 0, 1)   # 색을 진하게 — 받을 모델 앞머리(금속성 겉면)보다 회색빛으로 보였음   # 옮긴 머리는 겉면이 매끈해 같은 색이어도 밝게 보였음 → 조금 어둡게
        T8 = np.where(hm[..., None], newc, T8); print(f"  머리카락 색 맞춤: 받을 모델 머리색 {np.round(rc * 255).astype(int)} (밝기 {rl:.2f}, 옮긴 머리 밝기 {al:.2f})")
buf = io.BytesIO(); Image.fromarray((T8 * 255).astype(np.uint8)).save(buf, "JPEG", quality=92)
Bv.append(buf.getvalue()); Bj["bufferViews"].append({"buffer": 0, "byteLength": len(Bv[-1])})
Bj["images"].append({"name": "Hair_Graft", "mimeType": "image/jpeg", "bufferView": len(Bj["bufferViews"]) - 1})
Bj["textures"].append({"source": len(Bj["images"]) - 1, "sampler": 0} if Bj.get("samplers") else {"source": len(Bj["images"]) - 1})
Bj["materials"].append({"name": "Hair_Graft", "doubleSided": True, "pbrMetallicRoughness": {"baseColorTexture": {"index": len(Bj["textures"]) - 1}, "metallicFactor": 0.0, "roughnessFactor": 1.0}})   # 무광 (사용자 2026-11-30 "안 되면 무광으로" — 매끈한 겉면이 빛을 받아 앞머리보다 밝게 보였음)
attrs = {"POSITION": add(Bj, Bv, PB[used].astype(np.float32), 5126, "VEC3", 34962, True), "TEXCOORD_0": add(Bj, Bv, UV[used].astype(np.float32), 5126, "VEC2", 34962),
         "JOINTS_0": add(Bj, Bv, Jm[J[used]].astype(np.uint16), 5123, "VEC4", 34962), "WEIGHTS_0": add(Bj, Bv, (Wt[used] / Wt[used].sum(1, keepdims=True)).astype(np.float32), 5126, "VEC4", 34962)}
if "NORMAL" in at:
    n_ = get(Aj, Av, at["NORMAL"]).astype(float)[used] @ R.T; attrs["NORMAL"] = add(Bj, Bv, (n_ / np.linalg.norm(n_, axis=1, keepdims=True)).astype(np.float32), 5126, "VEC3", 34962)
Bj["meshes"].append({"name": "Hair_Graft", "primitives": [{"attributes": attrs, "indices": add(Bj, Bv, remap[fA].reshape(-1).astype(np.uint32), 5125, "SCALAR", 34963), "material": len(Bj["materials"]) - 1}]})
N = Bj["nodes"]; par = {c: i for i, nd in enumerate(N) for c in nd.get("children", [])}
Bm = max(Bj["meshes"][:-1], key=lambda m: sum(Bj["accessors"][p["attributes"]["POSITION"]]["count"] for p in m["primitives"]))
body = next(i for i, n in enumerate(N) if n.get("mesh") == Bj["meshes"].index(Bm))
N.append({"name": "Hair_Graft", "mesh": len(Bj["meshes"]) - 1, "skin": N[body].get("skin", 0)})
for k in ("translation", "rotation", "scale", "matrix"):
    if k in N[body]: N[-1][k] = N[body][k]
if body in par: N[par[body]]["children"].append(len(N) - 1)
else: Bj["scenes"][0]["nodes"].append(len(N) - 1)
if KEEP == "지움":                                                       # 받을 모델의 머리카락 조각(반투명 재질) 지움
    for m in Bj["meshes"][:-1]:
        for p in m["primitives"]:
            nm = Bj["materials"][p["material"]].get("name", "").lower() if "material" in p else ""
            if "opacity" in nm or "hair" in nm:
                ac = Bj["accessors"][p["indices"]]; I2 = get(Bj, Bv, p["indices"]).reshape(-1, 3); I2[:] = I2[:, :1]
                Bv[ac["bufferView"]] = I2.reshape(-1).astype(COMP[ac["componentType"]]).tobytes(); print(f"  원래 머리카락 조각 지움: {nm} {len(I2)}면")
save(Bj, Bv, outf); print("→", outf)
