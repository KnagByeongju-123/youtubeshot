"""GLB 사람 모델(손 이식 + 커프스 띠): 손목 마무리 (사용자 2026-11-29 여자아나운서4 '손목에 색칠한 것도 다듬어줘')
   1) 이식한 손(Hand_Graft)의 살이 흰 커프스 띠(Cuff) 밖으로 비져나오면(엄지 뿌리 쪽 살색 조각) 띠 안쪽 2mm 로 들임 — 띠가 덮는 길이 안에서만
   2) 몸(첫 부품) 커프스 천 그림을 소매 옷감색(남색)으로 (--흰색 이면 고른 흰색) (손목 둘레의 색이 빠진 밝은 칸만, 소매 남색·살색은 그대로)
   사용: python 애니3D/glb_손목다듬기.py <입력.glb> <결과.glb> [--칠안함(외투 소매 끝 그림은 그대로 — 사용자 2026-11-29)] [--흰색]"""
import sys, os, io; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
from PIL import Image, ImageDraw, ImageFilter
src, dst = [x for x in sys.argv[1:] if not x.startswith("--")][:2]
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
# 1-2) 손목 둘레의 '틈막음' 면(구멍막기로 만든, 한 가지 색 재질)을 지움 — 손목 테두리에 밝은 실금처럼 보였음
killed = 0
for p_ in j["meshes"][0]["primitives"][1:]:
    if "indices" not in p_: continue
    a_ = j["accessors"][p_["indices"]]; I2 = get(j, v, p_["indices"]).reshape(-1, 3).astype(np.int64); P2 = get(j, v, p_["attributes"]["POSITION"]).astype(float)
    c2 = P2[I2].mean(1); k2 = np.zeros(len(I2), bool)
    for s in "LR": k2 |= np.linalg.norm(c2 - JP[f"Hand.{s}"], axis=1) < 0.12
    k2 &= ~((I2[:, 0] == I2[:, 1]) & (I2[:, 1] == I2[:, 2])); I2[k2] = I2[k2][:, :1]; killed += int(k2.sum())
    v[a_["bufferView"]] = I2.reshape(-1).astype(COMP[a_["componentType"]]).tobytes()
print(f"  손목 둘레 틈막음 면 {killed}개 지움")
if "--옛커프스지움" in sys.argv:   # 몸에 붙어 있던 원래 흰 커프스 고리(들쭉날쭉)를 지움 — 새 블라우스 띠만 남김 (사용자 2026-11-29 '여기 띠 부분 없애줘')
    pr0 = j["meshes"][0]["primitives"][0]; at0 = pr0["attributes"]
    P0 = get(j, v, at0["POSITION"]).astype(float); UV0 = get(j, v, at0["TEXCOORD_0"]).astype(float); I0 = get(j, v, pr0["indices"]).reshape(-1, 3).astype(np.int64)
    mat0 = j["materials"][pr0["material"]]; img0 = j["images"][j["textures"][mat0["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]
    T0 = np.asarray(Image.open(io.BytesIO(v[img0["bufferView"]])).convert("RGB")).astype(float); h0, w0 = T0.shape[:2]
    col = T0[np.clip((UV0[:, 1] * h0).astype(int), 0, h0 - 1), np.clip((UV0[:, 0] * w0).astype(int), 0, w0 - 1)]
    white = (col.mean(1) > 110) & (col.max(1) - col.min(1) < 40)
    alive = ~((I0[:, 0] == I0[:, 1]) & (I0[:, 1] == I0[:, 2])); cen0 = P0[I0].mean(1); kill = np.zeros(len(I0), bool)
    for s in "LR":
        h, f = JP[f"Hand.{s}"], JP[f"ForeArm.{s}"]; ax = (h - f) / np.linalg.norm(h - f); t = (cen0 - h) @ ax
        kill |= alive & (np.linalg.norm(cen0 - h, axis=1) < 0.1) & (t > -0.06) & (t < 0.04) & (white[I0].sum(1) >= 2)
    I0[kill] = I0[kill][:, :1]; a0 = j["accessors"][pr0["indices"]]; v[a0["bufferView"]] = I0.reshape(-1).astype(COMP[a0["componentType"]]).tobytes()
    print(f"  원래 흰 커프스 면 {int(kill.sum())}개 지움")
    # 지운 자리 소매 안쪽 가장자리(열린 모서리)를 매끈한 곡선으로: 테두리 점끼리만 이웃 평균 (톱니처럼 보였음)
    alive = ~((I0[:, 0] == I0[:, 1]) & (I0[:, 1] == I0[:, 2])); IA = I0[alive]
    _, g0 = np.unique(np.round(P0 * 2e4).astype(np.int64), axis=0, return_inverse=True); g0 = g0.reshape(-1); G0 = g0.max() + 1
    E0 = np.sort(np.concatenate([g0[IA][:, [0, 1]], g0[IA][:, [1, 2]], g0[IA][:, [2, 0]]]), 1); E0 = E0[E0[:, 0] != E0[:, 1]]
    ue, ce = np.unique(E0, axis=0, return_counts=True); bd = ue[ce == 1]
    gp0 = np.zeros((G0, 3)); np.add.at(gp0, g0, P0); gp0 /= np.bincount(g0, minlength=G0)[:, None]
    nearw = np.zeros(G0, bool)
    for s in "LR": nearw |= np.linalg.norm(gp0 - JP[f"Hand.{s}"], axis=1) < 0.1
    bd = bd[nearw[bd[:, 0]] & nearw[bd[:, 1]]]
    nb = {}
    for a_, b_ in bd: nb.setdefault(int(a_), []).append(int(b_)); nb.setdefault(int(b_), []).append(int(a_))
    ks = np.array(list(nb)); orig = gp0[ks].copy(); pos_ = {k: gp0[k].copy() for k in ks}
    for _ in range(40):
        new_ = {k: 0.5 * pos_[k] + 0.5 * np.mean([pos_[q] for q in nb[k]], 0) for k in ks}; pos_ = new_
    for k in ks: gp0[k] = pos_[k]
    # 테두리 바로 안쪽 2줄도 따라오게 (테두리만 옮기면 가장자리 면이 꺾임)
    moveg = np.zeros((G0, 3)); moveg[ks] = gp0[ks] - orig
    EA = np.concatenate([E0, E0[:, ::-1]])
    for _ in range(2):
        acc = np.zeros((G0, 3)); cnt = np.zeros(G0); np.add.at(acc, EA[:, 0], moveg[EA[:, 1]]); np.add.at(cnt, EA[:, 0], 1)
        inner = (cnt > 0) & ~np.isin(np.arange(G0), ks) & nearw & (np.linalg.norm(moveg, axis=1) == 0)
        moveg[inner] = 0.5 * acc[inner] / cnt[inner, None]
    P0 = P0 + moveg[g0]
    a1 = j["accessors"][at0["POSITION"]]; arr = P0.astype(np.float32); v[a1["bufferView"]] = arr.tobytes(); a1["min"] = arr.min(0).tolist(); a1["max"] = arr.max(0).tolist()
    print(f"  소매 안쪽 가장자리 점 {len(ks)}개를 매끈하게")
if "--칠안함" in sys.argv: save(j, v, dst); print("→", dst, "(외투 그림은 그대로)"); sys.exit(0)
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
    if "--흰색" not in sys.argv:                               # 옷감색으로 칠할 땐 남색보다 밝은 칸은 모두 (가장자리에 흰 실금이 남았음) + 2칸 넓혀
        skin_ = (T[..., 0] > T[..., 2] + 25) & (T[..., 0] > 120)
        cloth = M & ~skin_ & (lum > 70)
        cloth = (np.asarray(Image.fromarray((cloth * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0) & M & ~skin_
    if "--흰색" in sys.argv: tgt = np.array([236.0, 236.0, 239.0])
    else:     # 기본: 소매 옷감색(남색) — 흰 커프스는 따로 붙인 띠(Cuff)만, 소매 끝 테두리는 옷감처럼 (사용자 2026-11-29 '테두리 부분은 옷감색이 낫지 않아?')
        navy = M & (lum < 80) & (lum > 20); tgt = np.median(T[navy], 0) if navy.sum() > 50 else np.array([40.0, 44.0, 58.0])
        print(f"  소매 옷감색 {tgt.astype(int)}")
    al = np.asarray(Image.fromarray((cloth * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(float)[..., None] / 255 * M[..., None]
    T = T * (1 - al) + tgt * al
    buf = io.BytesIO(); Image.fromarray(np.clip(T, 0, 255).astype(np.uint8)).save(buf, "PNG"); v[img["bufferView"]] = buf.getvalue(); img["mimeType"] = "image/png"
    # 거칠기: 손목 둘레 천을 무광으로 (구겨진 테두리가 하늘을 반사해 흰 실금처럼 보였음)
    mrt = mat["pbrMetallicRoughness"].get("metallicRoughnessTexture")
    if mrt is not None:
        im2 = j["images"][j["textures"][mrt["index"]]["source"]]
        R2 = np.asarray(Image.open(io.BytesIO(v[im2["bufferView"]])).convert("RGB")).copy()
        CM = np.asarray(Image.fromarray((cloth * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 0     # 칠한 테두리 칸만 (소매 전체를 바꾸면 경계가 보였음)
        Mr = np.asarray(Image.fromarray((CM * 255).astype(np.uint8)).resize((R2.shape[1], R2.shape[0]))) > 0 if R2.shape[:2] != CM.shape else CM
        R2[Mr, 1] = np.maximum(R2[Mr, 1], 235); R2[Mr, 2] = 0
        b2 = io.BytesIO(); Image.fromarray(R2).save(b2, "PNG"); v[im2["bufferView"]] = b2.getvalue(); im2["mimeType"] = "image/png"
        print(f"  손목 둘레 천 {int(Mr.sum())}칸을 무광으로")
    nt = mat.get("normalTexture")       # 울퉁불퉁 그림(노멀맵)도 평평하게 — 구겨진 커프스 결이 흰 실금처럼 빛났음
    if nt is not None:
        im3 = j["images"][j["textures"][nt["index"]]["source"]]
        N3 = np.asarray(Image.open(io.BytesIO(v[im3["bufferView"]])).convert("RGB")).astype(float)
        CM = M & ~((T[..., 0] > T[..., 2] + 25) & (T[..., 0] > 120))      # 손목 둘레 천 전체(살색 빼고) — 남색 칸의 결도 흰 실금처럼 빛났음
        Mn = np.asarray(Image.fromarray((CM * 255).astype(np.uint8)).resize((N3.shape[1], N3.shape[0]))) > 0 if N3.shape[:2] != CM.shape else CM
        aln = np.asarray(Image.fromarray((Mn * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))).astype(float)[..., None] / 255
        N3 = N3 * (1 - aln) + np.array([128.0, 128.0, 255.0]) * aln
        b3 = io.BytesIO(); Image.fromarray(np.clip(N3, 0, 255).astype(np.uint8)).save(b3, "PNG"); v[im3["bufferView"]] = b3.getvalue(); im3["mimeType"] = "image/png"
        print(f"  테두리 노멀맵 {int(Mn.sum())}칸을 평평하게")
    print(f"  커프스 천 그림 칸 {int(cloth.sum())}개를 {'고른 흰색' if '--흰색' in sys.argv else '옷감색'}으로")
save(j, v, dst); print("→", dst)
