"""Rocketbox GLB 인물의 원래 머리(판 머리·머리 껍데기·두피에 그린 머리)를 모두 지움 — 가닥 머리(실사3D/긴머리.py)를 심기 전 (사용자 2026-12-01 '머리를 덧씌우면 어색하니 기존 머리를 다 지워야 해')
  ① 반투명 재질(*_opacity): 속눈썹(눈 높이 얼굴 앞의 작은 조각)만 남기고 모두 지움
  ② 얼굴 재질(*_head) 중 머리 그림 조각(UV 섬 — 얼굴 섬 말고 머리카락 색 섬): 귀 높이(--귀높이) 아래로 늘어진 껍데기는 지우고, 두개골을 덮는 윗부분은 남김(구멍 막기)
  ③ 남은 머리 그림을 두피·뿌리 색(--뿌리색 R,G,B)으로 칠함: 머리 조각 전체 + 얼굴 섬 안의 머리카락 색 화소(눈썹·눈 둘레는 빼고)
  ④ (--조각지우기) 볼 옆에 늘어진 머리 조각·떨어진 작은 조각 지움(귀걸이·눈은 남김)
  ⑤ (--이마피부 높이) 얼굴 섬의 머리카락 그림 중 그 높이 아래(이마에 그려진 들쭉날쭉한 머리선)는 두피 색 대신 이마 피부색으로
  ⑥ (--챙누르기) 이마 위로 챙처럼 튀어나온 두개골 덮개 앞쪽을, 이마·관자놀이 피부로 맞춘 두개골 타원체 바로 위(--챙여유 m)로 누름 (지우면 구멍)
사용: python 애니3D/glb_머리지우기.py <입력.glb> <출력.glb> --뿌리색 60,32,20 [--귀높이 1.60] [--머리선 1.68] [--머리색 갈색|금발] [--조각지우기] [--이마피부 1.70] [--챙누르기 --챙여유 0.006] [--정수리칠 1.71] [--챙전체] [--정수리낮춤 0.1]
"""
import sys, os, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
from PIL import Image, ImageDraw

a = sys.argv[1:]; src, dst = a[0], a[1]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
ROOT = np.array([float(x) for x in opt("--뿌리색", "60,32,20").split(",")]) / 255.0
EAR = float(opt("--귀높이", "1.60")); HAIRLINE = float(opt("--머리선", "1.68")); KIND = opt("--머리색", "갈색")
j, v = load(src); mesh = j["meshes"][0]; prims = mesh["primitives"]
pmat = [j["materials"][p["material"]]["name"] for p in prims]

def islands(P, I, key_uv=None):
    """삼각형 연결 섬 번호 (key_uv 가 있으면 UV 로 연결 = UV 섬)"""
    K = key_uv if key_uv is not None else P
    key = {}; rep = np.array([key.setdefault(tuple(np.round(K[k], 5)), k) for k in range(len(K))])
    par = np.arange(len(K))
    def f(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for t in rep[I]:
        r0 = f(t[0])
        for q in t[1:]: par[f(q)] = r0
    vlab = np.array([f(rep[k]) for k in range(len(K))])
    return vlab[I[:, 0]]

def set_indices(pr, I2):
    pr["indices"] = add(j, v, I2.reshape(-1).astype(np.uint32), 5125, "SCALAR", 34963)

# ① 반투명: 속눈썹만
io_ = next(i for i, n in enumerate(pmat) if n.endswith("_opacity"))
P = get(j, v, prims[io_]["attributes"]["POSITION"]); I = get(j, v, prims[io_]["indices"]).reshape(-1, 3)
lab = islands(P, I); keep = np.zeros(len(I), bool)
for L_ in np.unique(lab):
    q = P[np.unique(I[lab == L_])]; ext = q.max(0) - q.min(0)
    cy_ = q[:, 1].mean()
    if ext[1] < 0.03 and ext[0] < 0.05 and q[:, 2].min() > 0.025 and abs(cy_ - float(opt("--눈높이", "1.61"))) < 0.025: keep[lab == L_] = True   # 작고 얼굴 앞·눈 높이 = 속눈썹 (턱 옆 작은 머리 판도 속눈썹으로 남았었음)
set_indices(prims[io_], I[keep]); print(f"  반투명 머리 판: {int((~keep).sum())}면 지움, 속눈썹 {int(keep.sum())}면 남김")

# ② 얼굴 재질: UV 섬
ih = next(i for i, n in enumerate(pmat) if n.endswith("_head")); ph = prims[ih]
P = get(j, v, ph["attributes"]["POSITION"]).astype(float); UV = get(j, v, ph["attributes"]["TEXCOORD_0"]).astype(float); I = get(j, v, ph["indices"]).reshape(-1, 3)
m = j["materials"][ph["material"]]; ti = m["pbrMetallicRoughness"]["baseColorTexture"]["index"]; img_i = j["textures"][ti]["source"]; im = j["images"][img_i]
T = np.asarray(Image.open(io.BytesIO(v[im["bufferView"]])).convert("RGB")).astype(float) / 255; H, W = T.shape[:2]
C = P[I].mean(1); ulab = islands(P, I, key_uv=UV)
nose = int(np.argmax(np.where(np.abs(C[:, 0]) < 0.02, C[:, 2], -9)))                # 코끝 쪽 면 = 얼굴 섬
FACE = ulab[nose]
def hairlike(px):
    r, g, b = px[..., 0], px[..., 1], px[..., 2]
    if KIND == "금발": return (r > 0.35) & (g / (r + 1e-3) > 0.66) & (r - b > 0.12) & (b < 0.6)
    return (r < 0.45) & (r > g * 1.02) & (r + g + b < 1.05) & (r - b > 0.03)
uvc = UV[I].mean(1); pxc = T[np.clip((uvc[:, 1] * H).astype(int), 0, H - 1), np.clip((uvc[:, 0] * W).astype(int), 0, W - 1)]
hair_isl = set()
for L_ in np.unique(ulab):
    if L_ == FACE: continue
    msk = ulab == L_
    if msk.sum() < 20: continue
    if hairlike(pxc[msk]).mean() > 0.5 and C[msk][:, 1].max() > EAR: hair_isl.add(L_)
inhair = np.isin(ulab, list(hair_isl))
drop = inhair & (C[:, 1] < EAR)                                                     # 귀 높이 아래로 늘어진 껍데기
if "--조각지우기" in a:                                                             # ④ 볼 옆 늘어진 조각(머리카락 색, 귀~턱 높이, 얼굴 옆) + 떨어진 작은 조각
    drop |= hairlike(pxc) & (C[:, 1] < EAR + 0.02) & (C[:, 1] > EAR - 0.11) & (np.abs(C[:, 0]) > 0.075) & (C[:, 2] > -0.07)
    plab = islands(np.round(P, 4), I)                                              # 4자리로 붙여 봄 (5자리면 떨어진 부스러기가 이어진 것으로 잡혀 남았음)
    for L_ in np.unique(plab):
        ms = plab == L_; c_ = C[ms].mean(0); col = pxc[ms].mean(0)
        if ms.sum() < 120 and abs(c_[0]) > 0.055 and c_[1] < EAR + 0.04 and not (col[2] > col[0] + 0.05): drop |= ms
    rest = np.where(~drop)[0]; plab2 = islands(np.round(P, 3), I[rest])            # 남은 면끼리 다시 섬을 셈 — 늘어진 조각을 지운 뒤에야 떨어지는 부스러기(턱 옆 조각이 다시 나왔음)
    u2, inv2 = np.unique(plab2, return_inverse=True); cnt2 = np.bincount(inv2)
    drop[rest[cnt2[inv2] < 20]] = True                                                # 1~19면짜리 부스러기는 자리와 상관없이
set_indices(ph, I[~drop]); print(f"  머리 껍데기: 머리 섬 {len(hair_isl)}개, 늘어진 부분·조각 {int(drop.sum())}면 지움, 두피 덮개 {int((inhair & ~drop).sum())}면 남김")
if "--챙누르기" in a:                                                               # ⑥ 앞쪽 덮개를 두개골 타원체 위로
    keepI = I[~drop]; used = np.zeros(len(P), bool); used[np.unique(keepI)] = True
    vh = np.zeros(len(P), bool); vh[np.unique(I[inhair & ~drop])] = True               # 덮개 점
    sk = used & ~vh & (P[:, 1] > 1.60) & (P[:, 1] < HAIRLINE + 0.02) & (np.abs(P[:, 0]) < 0.075) & (P[:, 2] > -0.03)   # 이마·관자놀이 피부
    c0 = np.array([0.0, P[sk][:, 1].min() + 0.02, P[sk][:, 2].max() - 0.105])
    q = P[sk] - c0; A = np.c_[q[:, 0] ** 2, q[:, 1] ** 2, q[:, 2] ** 2]
    k_ = np.linalg.lstsq(A, np.ones(len(q)), rcond=None)[0].clip(1e-3); rad = 1 / np.sqrt(k_)
    rad = np.clip(rad, [0.07, 0.09, 0.08], [0.11, 0.15, 0.13])
    if "--정수리낮춤" in a: rad[1] *= 1 - float(opt("--정수리낮춤", "0.1"))              # 위쪽 반지름을 줄여 정수리를 낮게 (사용자 '머리가 높이 솟은 듯, 낮게 눌러줘')
    mg = float(opt("--챙여유", "0.006")); idx = np.where(vh & used & ((P[:, 2] > c0[2]) | ("--챙전체" in a)))[0]; mv = 0   # --챙전체: 덮개 전체 (정수리 양옆 면이 머리카락 밖으로 튀어나와 옅은 띠로 보였음)
    for i in idx:
        d_ = P[i] - c0; rho = np.sqrt(((d_ / rad) ** 2).sum()); tgt = 1 + mg / rad.min()
        if rho > tgt: P[i] = c0 + d_ * (tgt / rho); mv += 1
    ph["attributes"]["POSITION"] = add(j, v, P.astype(np.float32), 5126, "VEC3", 34962, True)
    print(f"  챙 누르기: 두개골 타원체 가운데 {c0.round(3)} 반지름 {rad.round(3)}, 앞쪽 덮개 {mv}점을 눌러 붙임")

# ③ 그림 칠하기: 면 번호 지도(UV 에 면을 그림)로 화소마다 어느 면인지 알아 냄
fid = Image.new("I", (W, H), 0); dr = ImageDraw.Draw(fid)
for k, t in enumerate(I):
    dr.polygon([(UV[q, 0] * W, UV[q, 1] * H) for q in t], fill=k + 1)
fid = np.asarray(fid).astype(np.int64) - 1; has = fid >= 0; fk = np.where(has, fid, 0)
Cy, Cz = C[fk, 1], C[fk, 2]
front = C[np.abs(C[:, 1] - 1.61) < 0.03][:, 2].max()
brow = (Cy > 1.575) & (Cy < 1.665) & (Cz > front - 0.045)                          # 눈썹·눈 둘레는 그대로
paint = has & (np.isin(ulab[fk], list(hair_isl)) | ((ulab[fk] == FACE) & hairlike(T) & (Cy > HAIRLINE - 0.03) & ~brow))
if "--정수리칠" in a:                                                               # 정수리(얼굴 섬이지만 머리선 위)는 그림과 상관없이 모두 뿌리 색 (피부색이라 가닥 사이로 옅은 띠처럼 비쳤음)
    paint |= has & (ulab[fk] == FACE) & (Cy > float(opt("--정수리칠", "1.71"))) & ~brow
rng = np.random.default_rng(3); noise = rng.normal(0, 0.035, (H, W, 1))
lum = T.mean(2, keepdims=True); shade = 0.75 + 0.5 * (lum - lum[paint].mean() if paint.any() else 0)    # 원래 밝고 어두움을 조금 남김(평평하게 칠하면 플라스틱 같음)
T2 = T.copy(); T2[paint] = np.clip(ROOT[None, :] * shade[paint] + noise[paint], 0, 1)
if "--이마피부" in a:                                                               # ⑤ 이마에 그려진 머리선 → 이마 피부색
    yb = float(opt("--이마피부", "1.70"))
    fore = has & (ulab[fk] == FACE) & (Cy > 1.64) & (Cy < yb) & ~hairlike(T) & ~brow
    skin_c = np.median(T[fore], 0) if fore.any() else ROOT
    sp = has & (ulab[fk] == FACE) & hairlike(T) & (Cy < yb) & (Cy > HAIRLINE - 0.045) & ~brow   # 이마 위 좁은 띠만 (금발은 피부색과 비슷해 얼굴 전체가 걸렸음)
    T2[sp] = np.clip(skin_c[None, :] * (0.92 + 0.16 * (lum[sp] - lum[sp].mean())) + noise[sp] * 0.3, 0, 1); print(f"  이마 머리선: {int(sp.sum())}화소를 피부색 {np.round(skin_c * 255)} 으로")
buf = io.BytesIO(); Image.fromarray((T2 * 255).astype(np.uint8)).save(buf, "PNG")
v.append(buf.getvalue()); j["bufferViews"].append({"buffer": 0, "byteLength": len(v[-1])}); im["bufferView"] = len(j["bufferViews"]) - 1; im["mimeType"] = "image/png"
print(f"  머리 그림: {int(paint.sum())}화소를 두피·뿌리 색으로")
save(j, v, dst); print("저장", dst)
