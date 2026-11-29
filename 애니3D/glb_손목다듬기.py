"""GLB 사람 모델(손 이식 + 커프스 띠): 손목 마무리 (사용자 2026-11-29 여자아나운서4 '손목에 색칠한 것도 다듬어줘')
   1) 이식한 손(Hand_Graft)의 살이 흰 커프스 띠(Cuff) 밖으로 비져나오면(엄지 뿌리 쪽 살색 조각) 띠 안쪽 2mm 로 들임 — 띠가 덮는 길이 안에서만
   2) 몸(첫 부품) 커프스 천 그림의 회색 줄·얼룩을 고른 흰색으로 (손목 둘레의 색이 빠진 밝은 칸만, 소매 남색·살색은 그대로)
   사용: python 애니3D/glb_손목다듬기.py <입력.glb> <결과.glb>"""
import sys, os, io; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
from PIL import Image, ImageDraw, ImageFilter
src, dst = sys.argv[1:3]
j, v = load(src)
sk = j["skins"][0]; names = [j["nodes"][q]["name"] for q in sk["joints"]]
ibm = get(j, v, sk["inverseBindMatrices"]).reshape(-1, 4, 4); JP = {n: np.linalg.inv(m.T)[:3, 3] for n, m in zip(names, ibm)}
mesh = {m["name"]: m for m in j["meshes"] if m.get("name")}
cuffP = get(j, v, mesh["Cuff"]["primitives"][0]["attributes"]["POSITION"]).astype(float)
gpr = mesh["Hand_Graft"]["primitives"][0]; GP = get(j, v, gpr["attributes"]["POSITION"]).astype(float)
moved = 0
for s in "LR":
    h, f = JP[f"Hand.{s}"], JP[f"ForeArm.{s}"]; ax = (h - f) / np.linalg.norm(h - f)
    e1 = np.cross(ax, [0, 1, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
    def pol(Q):
        X = Q - h; t = X @ ax; r = X - np.outer(t, ax); return t, np.arctan2(r @ e2, r @ e1), np.linalg.norm(r, axis=1), r
    ct, ca, cr, _ = pol(cuffP); mine = np.linalg.norm(cuffP - h, axis=1) < 0.12
    ct, ca, cr = ct[mine], ca[mine], cr[mine]
    t0, t1 = ct.min(), ct.max(); NA = 48; ab = np.linspace(-np.pi, np.pi, NA + 1)
    Rb = np.array([cr[(ca >= ab[k]) & (ca < ab[k + 1])].min() if ((ca >= ab[k]) & (ca < ab[k + 1])).any() else np.nan for k in range(NA)])
    ok = ~np.isnan(Rb); Rb = np.interp(np.arange(NA), np.where(ok)[0], Rb[ok], period=NA)
    gt, ga, gr, grv = pol(GP); k_ = np.clip(np.digitize(ga, ab) - 1, 0, NA - 1)
    lim = Rb[k_] - 0.002
    # 띠 손 쪽 끝 너머 5mm 까지 부드럽게 풀어 줌 (계단 없이)
    fade = np.clip((t1 + 0.005 - gt) / 0.005, 0, 1)
    m = (np.linalg.norm(GP - h, axis=1) < 0.12) & (gt > t0) & (gt < t1 + 0.005) & (gr > lim)
    newr = gr[m] + (lim[m] - gr[m]) * fade[m]
    GP[m] = h + np.outer(gt[m], ax) + grv[m] / gr[m, None] * newr[:, None]; moved += int(m.sum())
ac = j["accessors"][gpr["attributes"]["POSITION"]]; arr = GP.astype(np.float32); v[ac["bufferView"]] = arr.tobytes(); ac["min"] = arr.min(0).tolist(); ac["max"] = arr.max(0).tolist()
print(f"  띠 밖으로 나온 이식 손 살 {moved}점을 띠 안으로")
# 2) 몸 커프스 천 그림 정리
pr = j["meshes"][0]["primitives"][0]; at = pr["attributes"]
P = get(j, v, at["POSITION"]).astype(float); UV = get(j, v, at["TEXCOORD_0"]).astype(float); I = get(j, v, pr["indices"]).reshape(-1, 3)
I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2])]
mat = j["materials"][pr["material"]]; img = j["images"][j["textures"][mat["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]
T = np.asarray(Image.open(io.BytesIO(v[img["bufferView"]])).convert("RGB")).astype(float); Ht, Wd = T.shape[:2]
cen = P[I].mean(1); near = np.zeros(len(I), bool)
for s in "LR":
    h, f = JP[f"Hand.{s}"], JP[f"ForeArm.{s}"]; ax = (h - f) / np.linalg.norm(h - f); t = (cen - h) @ ax
    near |= (np.linalg.norm(cen - h, axis=1) < 0.1) & (t > -0.05) & (t < 0.03)
mk = Image.new("L", (Wd, Ht), 0); d = ImageDraw.Draw(mk)
for tri in I[near]: d.polygon([(UV[k, 0] * Wd, UV[k, 1] * Ht) for k in tri], fill=255)
far = ~near; uvc = UV[I].mean(1)
ys, xs = np.where(np.asarray(mk) > 0)
if len(xs):
    u0, u1, v0, v1 = xs.min() / Wd, xs.max() / Wd, ys.min() / Ht, ys.max() / Ht
    oth = far & (uvc[:, 0] > u0) & (uvc[:, 0] < u1) & (uvc[:, 1] > v0) & (uvc[:, 1] < v1)
    mo = Image.new("L", (Wd, Ht), 0); d2 = ImageDraw.Draw(mo)
    for tri in I[oth]: d2.polygon([(UV[k, 0] * Wd, UV[k, 1] * Ht) for k in tri], fill=255)
    M = (np.asarray(mk) > 0) & ~(np.asarray(mo) > 0)
    lum = T.mean(2); sat = T.max(2) - T.min(2)
    cloth = M & (sat < 28) & (lum > 95)                       # 흰·회색 천 (소매 남색은 lum 낮음, 살색은 sat 큼)
    tgt = np.array([236.0, 236.0, 239.0])
    al = np.asarray(Image.fromarray((cloth * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(float)[..., None] / 255 * M[..., None]
    T = T * (1 - al) + tgt * al
    buf = io.BytesIO(); Image.fromarray(np.clip(T, 0, 255).astype(np.uint8)).save(buf, "PNG"); v[img["bufferView"]] = buf.getvalue(); img["mimeType"] = "image/png"
    print(f"  커프스 천 그림 칸 {int(cloth.sum())}개를 고른 흰색으로")
save(j, v, dst); print("→", dst)
