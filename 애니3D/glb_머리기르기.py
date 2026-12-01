"""Rocketbox GLB 인물(여자아나운서2)에 어깨까지 오는 머리카락을 덧붙임 (사용자 2026-12-01 '2번은 머리카락을 덧붙여 어깨까지 오는 것으로')
하는 일:
  ① 뒤로 묶은 머리(포니테일)를 지움 — 머리(f0xx_head) 부품에서 뒤통수 뒤로 튀어나온 삼각형 + 반투명 머리카락(f0xx_opacity) 중 뒤에 매달린 조각
  ② 뒤통수·옆머리를 감싸고 어깨까지 떨어지는 머리 껍질 3겹(안쪽은 촘촘·어둡게, 바깥은 가닥 사이가 비치게)을 새 부품 'LongHair' 로 붙임
     · 위(정수리 아래)는 두개골 모양 + 6mm, 귀 높이부터는 아래로 곧게 떨어지며 끝이 살짝 벌어짐(단발)
     · 몸(목·깃·어깨)을 뚫지 않게 같은 방향·같은 높이의 몸 점보다 1.2cm 바깥으로 밀어냄
     · 끝은 가닥마다 길이가 달라 들쭉날쭉(그림의 투명도), 위 가장자리는 투명하게 흐려져 원래 머리와 이어짐
  ③ 무게: 머리뼈(Head) 100% → 아래 끝은 목뼈(Neck) 40% 섞음 (고개를 돌리면 함께 돌고, 끝은 덜 흔들림)
  ④ 머리카락 그림은 원래 머리 그림의 색(중간값 sRGB 40,22,14)으로 가닥을 그려 PNG 로 넣음
사용: python 애니3D/glb_머리기르기.py <입력.glb> <출력.glb> [--끝 1.43] [--뒤끝 1.40]   → 포니테일 지운 GLB + <출력>.긴머리.json
  (가닥 머리는 촬영 때 실사3D/긴머리.py 가 심음. 예전 판 모양 껍질은 --껍질 [--벌어짐 0.015] [--겹 3])
  좌표는 glTF 데이터(미터, 위 +y, 앞 +z) — 여자아나운서2(Female_Adult_15 몸 + Female_Adult_12 얼굴)에 맞춘 값
"""
import sys, os, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
from PIL import Image

a = sys.argv[1:]; src, dst = a[0], a[1]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
END_SIDE = opt("--끝", 1.43)        # 옆 머리끝 높이 (어깨 위)
END_BACK = opt("--뒤끝", 1.40)      # 뒤 머리끝 높이
FLARE = opt("--벌어짐", 0.015)      # 끝이 바깥으로 벌어지는 정도
NLAY = int(opt("--겹", 3))
rng = np.random.default_rng(7)

j, v = load(src)
mesh = j["meshes"][0]; prims = mesh["primitives"]
names = [j["nodes"][q]["name"] for q in j["skins"][0]["joints"]]
J_HEAD, J_NECK = names.index("Head"), names.index("Neck")
pmat = [j["materials"][p["material"]]["name"] for p in prims]
i_head = next(i for i, n in enumerate(pmat) if n.endswith("_head"))
i_opa = next(i for i, n in enumerate(pmat) if n.endswith("_opacity"))
i_body = next(i for i, n in enumerate(pmat) if n.endswith("_body"))

# ── ① 포니테일 지우기 ──
def drop_tris(pi, cond):
    pr = prims[pi]; P = get(j, v, pr["attributes"]["POSITION"]); I = get(j, v, pr["indices"]).reshape(-1, 3)
    kill = cond(P[I])                      # (삼각형, 3, 3)
    I2 = I[~kill]
    pr["indices"] = add(j, v, I2.reshape(-1), 5125 if I2.max() > 65535 else 5123, "SCALAR", 34963)
    print(f"  {pmat[pi]}: 삼각형 {kill.sum()}개 지움 (남은 {len(I2)})"); return P[np.unique(I2)]
# 뒤통수 가운데 z: 1.70 -0.115 · 1.68 -0.132, 1.64 아래로는 포니테일 뿌리(-0.15~-0.22) → 1.67 아래·-0.125 뒤만 지움
#   (처음엔 높이 상관없이 -0.122 뒤를 지워 뒤통수 정수리 쪽까지 구멍이 났음)
SKULL_BACK = -0.125
HEAD_KEPT = drop_tris(i_head, lambda T: ((T[:, :, 2] < SKULL_BACK) & (T[:, :, 1] < 1.67)).all(1))
# 반투명 머리카락: 뒤에 매달린 포니테일 가닥 + 귀 옆으로 늘어진 잔머리 가닥(긴 머리 아래로 목 앞에서 날려 보였음, 높이 1.50~1.65)
#   눈썹·속눈썹 조각(높이 1.60~1.63, 얼굴 앞)은 남김
drop_tris(i_opa, lambda T: ((T[:, :, 2] < -0.135) & (T[:, :, 1] < 1.65)).all(1) | ((T[:, :, 1] < 1.595) & (np.abs(T[:, :, 0]) > 0.02)).any(1))

# ── ② 머리 껍질 ──
B = get(j, v, prims[i_body]["attributes"]["POSITION"]).astype(float)
Hd = HEAD_KEPT.astype(float)
CX, CZ = 0.0, -0.022                      # 머리 가운데(위에서 본)
CY, RY = 1.600, 0.137                     # 둥근 위쪽: 가운데 높이·위로 반지름 (정수리 1.737)
RX0, RZ0 = 0.094, 0.090                   # 두개골 옆·뒤 반지름 (잰 값 0.090~0.093 / 0.084~0.094)
PHI = np.radians(np.linspace(-118, 118, 97))   # 0 = 뒤, ±90 = 옆, ±118 = 귀 앞(관자놀이)
Y_TOP = 1.700
NR = 46
bang = np.arctan2(B[:, 0] - CX, -(B[:, 2] - CZ))       # 몸 점의 방향각(뒤=0)
brad = np.hypot(B[:, 0] - CX, B[:, 2] - CZ)
# (Hd = 남은 삼각형의 점만 — 지운 포니테일 점을 남겨 두면 뒤로 크게 부풀었음)
hang = np.arctan2(Hd[:, 0] - CX, -(Hd[:, 2] - CZ)); hrad = np.hypot(Hd[:, 0] - CX, Hd[:, 2] - CZ)

def end_y(phi):
    s = np.abs(np.sin(phi)); return END_BACK * (1 - s) + END_SIDE * s

def _adiff(a_, b_): return np.abs(np.angle(np.exp(1j * (a_ - b_))))

def _profile(ph, y, ye, off):
    dx, dz = np.sin(ph), -np.cos(ph)
    r_ell = 1.0 / np.sqrt((dx / (RX0 + off)) ** 2 + (dz / (RZ0 + off)) ** 2)
    if y > CY: return r_ell * np.sqrt(max(0.0, 1 - ((y - CY) / (RY + off)) ** 2))
    t = (CY - y) / max(1e-6, CY - ye); return r_ell + FLARE * t ** 1.6

def _need(ph, y, off):
    """그 방향·높이에서 뚫지 않으려면 필요한 반지름 (머리 점 + 5mm, 몸 점 + 12mm)"""
    r_ = 0.0
    mh = (np.abs(Hd[:, 1] - y) < 0.01) & (_adiff(hang, ph) < np.radians(6))
    if mh.any(): r_ = max(r_, hrad[mh].max() + 0.005 + off)
    mb = (np.abs(B[:, 1] - y) < 0.015) & (_adiff(bang, ph) < np.radians(7))
    if mb.any(): r_ = max(r_, brad[mb].max() + 0.012 + off)
    return r_

# 머리끝 높이: 목표 높이까지 내려가되 어깨(몸)에 닿으면 거기서 멈춤 — 어깨를 따라 옆으로 뻗지 않게
ENDS = []
for ph in PHI:
    tgt = end_y(ph); ye = tgt
    for y in np.arange(CY, tgt - 1e-6, -0.004):
        if _need(ph, y, 0.0) > _profile(ph, y, tgt, 0.0) + 0.02: ye = y + 0.006; break
    ENDS.append(ye)
ENDS = np.array(ENDS); _e = np.convolve(np.r_[ENDS[:3][::-1], ENDS, ENDS[-3:][::-1]], np.ones(7) / 7, "valid")
ENDS = np.maximum(_e, ENDS - 0.01)

def shell(off):
    """(행, 열, 3) 점 — 위에서 아래로"""
    G = np.zeros((NR, len(PHI), 3))
    for c, ph in enumerate(PHI):
        ye = ENDS[c]; ys = np.linspace(Y_TOP, ye, NR); dx, dz = np.sin(ph), -np.cos(ph)
        for r_, y in enumerate(ys):
            rr = max(_profile(ph, y, ye, off), _need(ph, y, off))
            G[r_, c] = (CX + dx * rr, y, CZ + dz * rr)
    for _ in range(8):   # 다듬기 (밀어낸 곳이 계단처럼 울퉁불퉁하지 않게) — 안으로 들어가면 원래 반지름으로
        Gm = G.copy(); Gm[1:-1] = (G[:-2] + 2 * G[1:-1] + G[2:]) / 4; Gm[:, 1:-1] = (Gm[:, :-2] + 2 * Gm[:, 1:-1] + Gm[:, 2:]) / 4
        rG = np.hypot(G[..., 0] - CX, G[..., 2] - CZ); rM = np.hypot(Gm[..., 0] - CX, Gm[..., 2] - CZ)
        f_ = np.where(rM < rG, rG / np.maximum(rM, 1e-6), 1.0)
        Gm[..., 0] = CX + (Gm[..., 0] - CX) * f_; Gm[..., 2] = CZ + (Gm[..., 2] - CZ) * f_
        Gm[0] = G[0]; G = Gm
    return G

def hair_png(seed, dense, dark):
    W_, H_ = 1024, 1024; r = np.random.default_rng(seed)
    base = np.array([40, 22, 14], float) / 255 * 1.6 * dark   # 원래 머리 그림 색은 하이라이트가 그려져 있어 실제로 더 밝게 보임
    nstr = 420; xs = np.sort(r.uniform(0, W_, nstr)); xs = np.r_[xs - W_, xs, xs + W_]
    bright = np.tile(r.uniform(0.65, 1.55, nstr), 3); endv = np.tile(1 - r.uniform(0, 0.16, nstr) ** 1.3, 3)
    alpha_s = np.tile(np.where(r.random(nstr) < dense, r.uniform(0.75, 1.0, nstr), r.uniform(0.0, 0.35, nstr)), 3)
    width = np.tile(r.uniform(1.2, 3.5, nstr), 3)
    X = np.arange(W_)[None, :]; Y = (np.arange(H_)[:, None] + 0.5) / H_
    col = np.zeros((H_, W_)); acc = np.zeros((H_, W_)); alp = np.zeros((H_, W_))
    for x0, b_, e_, a_, w_ in zip(xs, bright, endv, alpha_s, width):
        if x0 < -8 or x0 > W_ + 8: continue
        sway = 2.5 * np.sin(Y * 6.0 + x0 * 0.05)                      # 가닥이 살짝 물결
        d = np.abs(X - (x0 + sway)); wgt = np.clip(1 - d / w_, 0, 1)
        tip = np.clip((e_ - Y) / 0.05, 0, 1)                              # 끝이 가늘어짐
        wgt = wgt * tip
        col += wgt * b_; acc += wgt; alp = np.maximum(alp, wgt * a_)
    shade = np.where(acc > 0, col / np.maximum(acc, 1e-6), 1.0)
    fine = 1 + 0.12 * np.sin(np.arange(W_) * 1.7)[None, :] * np.sin(np.arange(W_) * 0.37)[None, :]
    rgb = np.clip(base[None, None, :] * (shade * fine)[..., None], 0, 1)
    top = np.clip(Y / 0.10, 0, 1)                                        # 위 가장자리 흐리게
    A = np.clip(alp * 1.15, 0, 1) * top
    if dense > 0.9: A = np.maximum(A, np.clip((np.minimum(endv.min(), 0.88) - Y) / 0.04, 0, 1) * top)   # 안쪽 겹: 바탕이 비치지 않게
    img = Image.fromarray((np.dstack([rgb, A]) * 255).astype(np.uint8), "RGBA")
    buf = io.BytesIO(); img.save(buf, "PNG"); return buf.getvalue()

if "--껍질" in a:   # (예전 방식) 판 모양 머리 껍질 — 계단·양 갈래처럼 보여 기본은 끔, 대신 촬영 때 가닥 머리(실사3D/긴머리.py)
    if "samplers" not in j: j["samplers"] = []
    j["samplers"].append({"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 33071}); SAMP = len(j["samplers"]) - 1
    new_prims = []
    for L in range(NLAY):
        off = 0.0035 + 0.0045 * L
        G = shell(off); R_, C_ = G.shape[:2]
        P = G.reshape(-1, 3)
        # 법선: 바깥쪽
        du = np.gradient(G, axis=1); dv = np.gradient(G, axis=0); N = np.cross(du, dv)
        radial = np.dstack([G[..., 0] - CX, np.zeros(G.shape[:2]), G[..., 2] - CZ])
        N *= np.sign((N * radial).sum(-1, keepdims=True) + 1e-12); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-12
        uu = np.linspace(0, 3.0, C_) + L * 0.37; vv = np.linspace(0, 1, R_) * (1.0 - 0.03 * L)
        UV = np.dstack(np.meshgrid(uu, vv)).reshape(-1, 2)
        idx = []
        for r_ in range(R_ - 1):
            for c in range(C_ - 1):
                a0 = r_ * C_ + c; b0 = a0 + 1; c0 = a0 + C_; d0 = c0 + 1
                idx += [a0, c0, b0, b0, c0, d0]
        t = np.clip((1.56 - P[:, 1]) / 0.15, 0, 1) * 0.4
        JN = np.zeros((len(P), 4), np.uint16); JN[:, 0] = J_HEAD; JN[:, 1] = J_NECK
        WT = np.zeros((len(P), 4), np.float32); WT[:, 0] = 1 - t; WT[:, 1] = t
        dense = 0.97 if L == 0 else (0.80 if L == 1 else 0.62)
        png = hair_png(11 + L, dense, 0.80 if L == 0 else 1.0)
        v.append(png); j["bufferViews"].append({"buffer": 0, "byteLength": len(png)})
        j["images"].append({"name": f"long_hair_{L}", "mimeType": "image/png", "bufferView": len(j["bufferViews"]) - 1})
        j["textures"].append({"sampler": SAMP, "source": len(j["images"]) - 1})
        j["materials"].append({"name": f"LongHair_{L}", "doubleSided": True, "alphaMode": "BLEND",
                               "pbrMetallicRoughness": {"baseColorTexture": {"index": len(j["textures"]) - 1}, "metallicFactor": 0.0, "roughnessFactor": 0.55}})
        new_prims.append({"attributes": {"POSITION": add(j, v, P.astype(np.float32), 5126, "VEC3", 34962, True),
                                         "NORMAL": add(j, v, N.reshape(-1, 3).astype(np.float32), 5126, "VEC3", 34962),
                                         "TEXCOORD_0": add(j, v, UV.astype(np.float32), 5126, "VEC2", 34962),
                                         "JOINTS_0": add(j, v, JN, 5123, "VEC4", 34962), "WEIGHTS_0": add(j, v, WT, 5126, "VEC4", 34962)},
                          "indices": add(j, v, np.array(idx, np.uint32), 5125, "SCALAR", 34963), "material": len(j["materials"]) - 1})
        print(f"  머리 겹 {L}: 점 {len(P)}개, 바깥으로 {off * 1000:.1f}mm")
    j["meshes"].append({"name": "LongHair", "primitives": new_prims})
    body_node = next(i for i, n in enumerate(j["nodes"]) if n.get("mesh") == 0)
    nd = {"name": "LongHair", "mesh": len(j["meshes"]) - 1, "skin": j["nodes"][body_node].get("skin", 0)}
    for k_ in ("matrix", "translation", "rotation", "scale"):
        if k_ in j["nodes"][body_node]: nd[k_] = j["nodes"][body_node][k_]
    j["nodes"].append(nd)
    par = next((i for i, n in enumerate(j["nodes"]) if body_node in n.get("children", [])), None)
    if par is not None: j["nodes"][par]["children"].append(len(j["nodes"]) - 1)
    else: j["scenes"][j.get("scene", 0)]["nodes"].append(len(j["nodes"]) - 1)
save(j, v, dst); print("저장", dst)
import json as _json
_json.dump({"설명": "촬영 때 실사3D/긴머리.py 가 이 값으로 가닥 머리를 심음 (기타샷·야외_오르빗)", "뒤끝": END_BACK, "옆끝": END_SIDE, "원래키": 1.727,
            "색": "진갈색", "가닥": 14000}, open(os.path.splitext(dst)[0] + ".긴머리.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
