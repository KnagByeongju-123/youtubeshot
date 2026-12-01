"""한 덩어리 메시 인물(Meshy 계열, 여자아나운서4)의 머리카락을 두피·몸에 바짝 붙여 '지움' → 촬영 때 가닥 머리(실사3D/긴머리.py)를 심음
(사용자 2026-12-01 '테스트로 4번 머리카락을 지우고 가닥머리로 바꿔줘. 바람에 날릴 수 있게, 4-1로 저장')
머리카락과 몸이 한 장의 그림·한 메시라 삼각형을 지우면 구멍이 남음 → 지우지 않고 머리카락 점만 옮김:
  ① 머리카락 점 = 그림 색이 검고 푸른 기가 없는 점(재킷은 남색 b-r≈29, 머리는 b-r≈0), 어깨 높이(--아래 0.33) 위, 얼굴 눈썹·눈은 뺌
  ② 귀 위(--귀 0.70 위): 머리 가운데 쪽으로 --두께 만큼 안으로 (두피 모양만 남음)
  ③ 귀 아래로 늘어진 머리: 같은 높이·같은 방향에서 머리카락 덩어리의 안쪽 면으로 납작하게 (몸 쪽에 붙은 얇은 검은 층)
  ④ 납작해진 늘어진 머리(어깨·가슴 앞·등) 그림 칸은 --옷색 으로 칠함 (가닥이 바람에 날리면 검은 판이 드러나 보이지 않게). 두피 칸은 검은색 그대로
  (좌표는 glTF 데이터: 위 +y, 앞 +z. 여자아나운서4 는 키 -0.95~0.95)
사용: python 애니3D/glb_머리줄이기.py <입력.glb> <출력.glb> [--귀 0.70] [--아래 0.33] [--두께 0.016] [--옷색 15,21,44] [--보기 <png>]"""
import sys, os, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
from PIL import Image, ImageDraw

a = sys.argv[1:]; src, dst = a[0], a[1]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
EAR = float(opt("--귀", "0.70")); LOW = float(opt("--아래", "0.33")); TH = float(opt("--두께", "0.016"))
CLOTH = tuple(int(x) for x in opt("--옷색", "15,21,44").split(","))

j, v = load(src); pr = j["meshes"][0]["primitives"][0]
P = get(j, v, pr["attributes"]["POSITION"]).astype(float); UV = get(j, v, pr["attributes"]["TEXCOORD_0"]); I = get(j, v, pr["indices"]).reshape(-1, 3)
m = j["materials"][pr["material"]]; ti = m["pbrMetallicRoughness"]["baseColorTexture"]["index"]; im = j["images"][j["textures"][ti]["source"]]
img = Image.open(io.BytesIO(bytes(v[im["bufferView"]]))).convert("RGB"); A = np.asarray(img).astype(float); H, W, _ = A.shape
px = np.clip((UV[:, 0] % 1) * W, 0, W - 1).astype(int); py = np.clip((UV[:, 1] % 1) * H, 0, H - 1).astype(int); C = A[py, px]
L = C.mean(1); br = C[:, 2] - C[:, 0]
face = (P[:, 2] > 0.03) & (P[:, 1] > 0.60) & (P[:, 1] < 0.88) & (np.abs(P[:, 0]) < 0.075)      # 눈썹·눈·속눈썹(검은 점)은 그대로
hair = (L < 24) & (br < 10) & (P[:, 1] > LOW) & ~face
region = (P[:, 1] > LOW) & ~face
for _ in range(3):                                                       # 머리 삼각형에 낀 다른 색 점도 머리로 (안 옮긴 점이 가시처럼 튀었음)
    cnt = hair[I].sum(1); tri_h = cnt >= 2; add_ = np.zeros(len(P), bool); add_[I[tri_h].reshape(-1)] = True; hair = hair | (add_ & region)
print(f"  머리카락 점 {hair.sum()} / {len(P)}")
# ② 귀 위: 머리 가운데로
top = P[hair, 1].max(); c = np.array([0.0, top - 0.17, P[hair & (P[:, 1] > EAR), 2].mean()])
d = P - c; r = np.linalg.norm(d, axis=1) + 1e-9
shrunk = c + d * ((r - TH) / r)[:, None]
# ③ 귀 아래: 같은 높이·방향 칸에서 안쪽 면으로 (축 = 머리 가운데 아래 세로선)
ang = np.arctan2(P[:, 0], P[:, 2] - c[2]); rad = np.hypot(P[:, 0], P[:, 2] - c[2])
yb = np.floor((P[:, 1] - LOW) / 0.01).astype(int); ab = np.floor((ang + np.pi) / np.radians(4)).astype(int)
key = yb * 1000 + ab; hk = key[hair]; order = np.argsort(hk); uk, st = np.unique(hk[order], return_index=True)
NY, NA = int(yb.max()) + 2, int(round(2 * np.pi / np.radians(4))) + 2
# 몸 바깥선: 머리가 아닌 점(재킷·목·얼굴)의 칸별 바깥 반지름 → 머리에 가려 점이 없는 칸은 위아래로 이어 채움
G = np.full((NY, NA), np.nan); body = region & ~hair
bk = key[body]; o2 = np.argsort(bk); u2, s2 = np.unique(bk[o2], return_index=True); rb = rad[body]
for k_, s0, s1 in zip(u2, s2, list(s2[1:]) + [len(o2)]):
    yy, aa = divmod(int(k_), 1000)
    if 0 <= yy < NY and 0 <= aa < NA: G[yy, aa] = np.percentile(rb[o2[s0:s1]], 90)
for aa in range(NA):
    col = G[:, aa]; ok = ~np.isnan(col)
    if ok.sum() >= 2: G[:, aa] = np.interp(np.arange(NY), np.where(ok)[0], col[ok])
for _ in range(3):
    Gp = np.pad(G, 1, mode="edge"); st_ = np.stack([Gp[1 + dy:NY + 1 + dy, 1 + dx:NA + 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)])
    G = np.nanmean(st_, 0)
rin = G[np.clip(yb, 0, NY - 1), np.clip(ab, 0, NA - 1)]; rin = np.where(np.isnan(rin), rad, np.minimum(rad, rin - 0.004))   # 몸 안쪽 4mm 로 숨김
flat = P.copy(); sc_ = np.where(rad > 1e-6, rin / np.maximum(rad, 1e-6), 1)
flat[:, 0] = P[:, 0] * sc_; flat[:, 2] = c[2] + (P[:, 2] - c[2]) * sc_
t = np.clip((P[:, 1] - (EAR - 0.04)) / 0.08, 0, 1)[:, None]; t = t * t * (3 - 2 * t)
newP = np.where(hair[:, None], flat * (1 - t) + shrunk * t, P)
E_ = np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]); E_ = np.concatenate([E_, E_[:, ::-1]])
deg = np.bincount(E_[:, 0], minlength=len(P)).astype(float)
for _ in range(int(opt("--다듬기", "8"))):                              # 옮긴 머리 겉면 고르기 (라플라스)
    nb = np.zeros_like(newP)
    for c_ in range(3): nb[:, c_] = np.bincount(E_[:, 0], weights=newP[E_[:, 1], c_], minlength=len(P))
    nb /= np.maximum(deg, 1)[:, None]; newP = np.where(hair[:, None], newP * 0.4 + nb * 0.6, newP)
mv = np.linalg.norm(newP - P, axis=1); print(f"  옮긴 거리: 중간 {np.median(mv[hair]):.4f}, 최대 {mv.max():.4f}")
# ④ 늘어진 머리 그림 칸 → 옷 색
low_hair = hair & (P[:, 1] < EAR - 0.06)
tri = I[low_hair[I].any(1)]                                              # 가장자리 삼각형까지 (남은 검은 테두리가 얼룩처럼 보였음)
dr = ImageDraw.Draw(img)
for f in tri:
    q = [(float((UV[k, 0] % 1) * W), float((UV[k, 1] % 1) * H)) for k in f]
    dr.polygon(q, fill=CLOTH, outline=CLOTH, width=2)
print(f"  옷 색으로 칠한 삼각형 {len(tri)}")
buf = io.BytesIO(); img.save(buf, "PNG")
v.append(buf.getvalue()); j["bufferViews"].append({"buffer": 0, "byteLength": len(v[-1])}); im["bufferView"] = len(j["bufferViews"]) - 1; im["mimeType"] = "image/png"
# 옮긴 점의 법선 다시 (예전 법선이면 납작해진 곳이 번들번들 줄무늬로 보였음)
fn = np.cross(newP[I[:, 1]] - newP[I[:, 0]], newP[I[:, 2]] - newP[I[:, 0]]); vn = np.zeros_like(newP)
for c_ in range(3): np.add.at(vn, I[:, c_], fn)
vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
N0 = get(j, v, pr["attributes"]["NORMAL"]).astype(float); N1 = np.where(hair[:, None], vn, N0)
pr["attributes"]["NORMAL"] = add(j, v, N1.astype(np.float32), 5126, "VEC3", 34962)
pr["attributes"]["POSITION"] = add(j, v, newP.astype(np.float32), 5126, "VEC3", 34962, minmax=True)
save(j, v, dst); print("→", dst)
if "--보기" in a:
    img.resize((1024, 1024)).save(opt("--보기", ""))
