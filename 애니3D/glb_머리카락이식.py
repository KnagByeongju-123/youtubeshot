"""GLB 사람 모델: 다른 모델의 머리카락만 옮겨 붙임 (사용자 2026-11-30 '머리를 옆·뒤에 더 붙여 긴 머리 스타일' → '3번 머리로 해 줘', 여자아나운서2 에 3번 긴 머리)
   1) 목·머리·어깨 뼈로 줄 모델(3번)을 받을 모델(2번)에 겹치는 닮은꼴 변환(회전 = 뼈, 크기 = 키 비율 × --크기, 자리 = 목뿌리 − --목) — glb_머리이식.py 와 같은 맞춤
   2) 줄 모델에서 머리카락 점 = 그림 색이 어둡고(밝기 < --어둠) 남색 옷이 아닌(파란 기 + 채도 큰 것 뺌) 점, 높이는 가슴 뼈 − --아래 m 위
      그 점만으로 된 면을 'Hair_Graft' 부품(그림째, 뼈 무게는 같은 이름 뼈로)으로 붙임. 머리 가운데에서 --부풀림 배로 살짝 키워 받을 모델 머리(그려진 머리)를 덮음
   3) 받을 모델의 머리카락 조각(재질 이름에 opacity·hair)은 지움 (--원래머리 남김 이면 그대로)
   사용: python 애니3D/glb_머리카락이식.py <줄 모델.glb> <받을 모델.glb> <결과.glb> [--크기 0.949] [--목 0.02] [--부풀림 1.03] [--어둠 0.22] [--아래 0.25] [--색맞춤 함|안함] [--앞머리밝게 1.5] [--골드 0.3(연한 금빛 섞는 정도)] [--머리색 검은색|흑갈색|RRGGBB(앞머리·긴 머리를 이 색으로)] [--뒤어둡게 0]"""
import sys, os, io; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
from PIL import Image
a = sys.argv[1:]
def opt(k, d):
    if k in a: i = a.index(k); x = a[i + 1]; del a[i:i + 2]; return x
    return d
SIZE, NECK, INF = float(opt("--크기", "0.949")), float(opt("--목", "0.02")), float(opt("--부풀림", "1.03"))
DARK, LOW = float(opt("--어둠", "0.22")), float(opt("--아래", "0.25")); KEEP = opt("--원래머리", "지움"); LIGHT = float(opt("--앞머리밝게", "1.5")); GOLD = float(opt("--골드", "0")); HAIRC = opt("--머리색", ""); NAMED = {"검은색": (30, 26, 26), "흑갈색": (46, 32, 26)}; BACKD = float(opt("--뒤어둡게", "0")); CMATCH = opt("--색맞춤", "함")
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
# 가슴 앞 가운데 작은 물건(3번 옷깃의 검은 핀마이크)은 뺌: 몸 가운데(|x| < 8cm), 목뿌리 3cm 아래, 가슴 뼈보다 앞
hair &= ~((np.abs(PB[:, 0] - BJP["Neck"][0]) < 0.08) & (PB[:, 1] < BJP["Neck"][1] - 0.03) & (PB[:, 2] > BJP["Chest"][2]))
# 머리 가운데(머리 점들의 상자 가운데)에서 살짝 부풀림
hc = PB[hair].min(0) * 0.5 + PB[hair].max(0) * 0.5; hc[1] = BJP["Head"][1]
PB = np.where(hair[:, None], hc + (PB - hc) * INF, PB)
fA = I[hair[I].all(1)]; used = np.unique(fA); remap = -np.ones(len(P), int); remap[used] = np.arange(len(used))
print(f"  닮은꼴 크기 {sc:.3f} · 머리카락 점 {int(hair.sum())} · 면 {len(fA)}")
Jm = np.array([Bn.index(An[q]) if An[q] in Bn else Bn.index("Head") for q in range(len(An))])
# 머리카락 색 맞춤 (사용자 2026-11-30 '머리카락 색상만 맞춰 줘' → '기본 텍스처가 다른가 봐' → '앞머리도 연하게 하면서 맞춰 줘'):
#   받을 모델 머리 그림(앞머리·그려진 머리)의 갈색을 재서 --앞머리밝게 배로 연하게 한 색 하나를 정하고, 앞머리 그림과 옮긴 머리 그림을 둘 다 그 색으로 칠함(결 = 밝기 차이는 살림)
#   옮긴 머리 재질은 받을 모델 머리 재질과 같은 설정을 씀(빛 받는 방식이 달라 같은 색이어도 다르게 보였음)
T8 = np.asarray(Image.open(io.BytesIO(Av[img["bufferView"]])).convert("RGB")).astype(np.float32) / 255
def hairmask(X, brown):
    mx_, mn_ = X.max(2), X.min(2); st_ = (mx_ - mn_) / np.maximum(mx_, 1e-4); r_, g_, b_ = X[..., 0], X[..., 1], X[..., 2]; dd = np.maximum(mx_ - mn_, 1e-6)
    if brown:                                                              # 받을 모델: 갈색(색상 5~45°)
        hue = np.where(mx_ == r_, (g_ - b_) / dd % 6, np.where(mx_ == g_, (b_ - r_) / dd + 2, (r_ - g_) / dd + 4)) * 60
        return (hue >= 5) & (hue <= 45) & (st_ > 0.25) & (mx_ < 0.62) & (mx_ > 0.02)
    bl_ = (b_ > r_ * 1.15) & (st_ > 0.25) & (mx_ > 0.15); sk_ = (r_ > b_ + 0.08) & (X.mean(2) > 0.35)
    return ~bl_ & ~sk_ & (X.mean(2) < 0.5)
def paint(X, m, col):
    lum = X.mean(2); md = float(np.median(lum[m])); fac = np.clip(lum / max(md, 1e-3), 0.3, 2.5) ** 0.85
    return np.where(m[..., None], np.clip(col[None, None, :] * fac[..., None], 0, 1), X)
HEADMAT = None
if CMATCH == "함":
    for m in Bj["meshes"]:
        for p_ in m["primitives"]:
            mt_ = Bj["materials"][p_["material"]] if "material" in p_ else {}
            if "head" not in mt_.get("name", "").lower() or "baseColorTexture" not in mt_.get("pbrMetallicRoughness", {}): continue
            HEADMAT = mt_; im_ = Bj["images"][Bj["textures"][mt_["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]
            HX = np.asarray(Image.open(io.BytesIO(Bv[im_["bufferView"]])).convert("RGB")).astype(np.float32) / 255; hh, ww = HX.shape[:2]
            hm_ = hairmask(HX, True); hm_[int(hh * 0.62):, : int(ww * 0.42)] = False            # 그림 왼쪽 아래(눈알·입속)는 뺌
            rc = np.median(HX[hm_], 0); tc = np.clip(rc * LIGHT, 0, 1); tc = tc * (1 - GOLD) + np.array([0.80, 0.63, 0.36]) * GOLD
            if HAIRC: tc = np.array([int(HAIRC[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255 if not HAIRC in NAMED else np.array(NAMED[HAIRC], np.float32) / 255   # 머리색 직접 (사용자 2026-11-30 '5번 머리색을 검은색으로')   # 연한 금빛 섞기 (사용자 2026-11-30 '앞머리 연한 골드 조금 추가해서 뒷머리와 색상 맞춰 줘')
            HX = paint(HX, hm_, tc); b_ = io.BytesIO(); Image.fromarray((HX * 255).astype(np.uint8)).save(b_, "JPEG", quality=92)
            Bv.append(b_.getvalue()); Bj["bufferViews"].append({"buffer": 0, "byteLength": len(Bv[-1])})
            Bj["images"].append({"name": "Head_HairColor", "mimeType": "image/jpeg", "bufferView": len(Bj["bufferViews"]) - 1})
            Bj["textures"].append({"source": len(Bj["images"]) - 1, **({"sampler": 0} if Bj.get("samplers") else {})})
            mt_["pbrMetallicRoughness"]["baseColorTexture"]["index"] = len(Bj["textures"]) - 1
            T8 = paint(T8, hairmask(T8, False), tc)
            print(f"  머리카락 색: 앞머리 {np.round(rc * 255).astype(int)} → 둘 다 {np.round(tc * 255).astype(int)} (×{LIGHT})"); break
        if HEADMAT is not None: break
buf = io.BytesIO(); Image.fromarray((T8 * 255).astype(np.uint8)).save(buf, "JPEG", quality=92)
Bv.append(buf.getvalue()); Bj["bufferViews"].append({"buffer": 0, "byteLength": len(Bv[-1])})
Bj["images"].append({"name": "Hair_Graft", "mimeType": "image/jpeg", "bufferView": len(Bj["bufferViews"]) - 1})
Bj["textures"].append({"source": len(Bj["images"]) - 1, "sampler": 0} if Bj.get("samplers") else {"source": len(Bj["images"]) - 1})
import copy
if HEADMAT is not None:                                                    # 받을 모델 머리 재질과 같은 설정 (그림만 옮긴 머리 것)
    gm_ = copy.deepcopy(HEADMAT); gm_["name"] = "Hair_Graft"; gm_["doubleSided"] = True; gm_["pbrMetallicRoughness"]["baseColorTexture"] = {"index": len(Bj["textures"]) - 1}
    for k_ in ("normalTexture", "occlusionTexture", "emissiveTexture"): gm_.pop(k_, None)
    gm_["pbrMetallicRoughness"].pop("metallicRoughnessTexture", None); Bj["materials"].append(gm_)
else:
    Bj["materials"].append({"name": "Hair_Graft", "doubleSided": True, "pbrMetallicRoughness": {"baseColorTexture": {"index": len(Bj["textures"]) - 1}, "metallicFactor": 0.0, "roughnessFactor": 1.0}})
attrs = {"POSITION": add(Bj, Bv, PB[used].astype(np.float32), 5126, "VEC3", 34962, True), "TEXCOORD_0": add(Bj, Bv, UV[used].astype(np.float32), 5126, "VEC2", 34962),
         "JOINTS_0": add(Bj, Bv, Jm[J[used]].astype(np.uint16), 5123, "VEC4", 34962), "WEIGHTS_0": add(Bj, Bv, (Wt[used] / Wt[used].sum(1, keepdims=True)).astype(np.float32), 5126, "VEC4", 34962)}
if BACKD > 0:
    # 뒤쪽 머리를 더 진하게 (사용자 2026-11-30 '뒤쪽 더 진한 색으로'): 머리 가운데보다 뒤(−z)로 갈수록 점 색(COLOR_0, 그림 색에 곱함)을 어둡게, 10cm 에서 최대
    dz = np.clip((hc[2] - PB[used, 2]) / 0.10, 0, 1); cv = 1 - BACKD * dz * dz * (3 - 2 * dz)
    attrs["COLOR_0"] = add(Bj, Bv, np.stack([cv, cv, cv, np.ones_like(cv)], 1).astype(np.float32), 5126, "VEC4", 34962)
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
