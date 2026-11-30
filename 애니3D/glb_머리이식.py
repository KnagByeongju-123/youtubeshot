"""GLB 사람 모델: 다른 모델의 머리(얼굴·머리카락)를 통째로 옮겨 붙임 (사용자 2026-11-30 '모델 2번에 모델 3 얼굴과 교체 테스트')
   1) 목·머리·어깨 뼈 자리로 줄 모델(3번) 머리를 받을 모델(2번)에 겹치는 닮은꼴 변환(회전·이동·크기)
   2) 받을 모델에서 목 중간(--자름, 목→머리 뼈 길이의 비율) 위의 머리 살(머리·턱·얼굴 뼈가 가장 센 점)을 지움 — 모든 재질 조각에서
   3) 줄 모델 머리 살(머리 뼈 쪽이 가장 센 점: 얼굴·머리카락, 자름보다 --겹침 m 아래부터)을 겉면 그림째 'Head_Graft' 부품으로 붙임.
      뼈는 같은 이름(Head·Neck·Jaw), 없으면 Head. 그림 색은 받을 모델 목 살색에 맞춤
   사용: python 애니3D/glb_머리이식.py <줄 모델.glb> <받을 모델.glb> <결과.glb> [--자름 0.35] [--겹침 0.012] [--크기 1.0(키 비율에 곱함)] [--목 0.02(목 줄이기 m)] [--얼굴색 0.88,0.82,0.78(그림 색 배율, 없으면 자동)] [--아랫입술 0.3(얇게)] [--광대 0.06(광대뼈 폭 좁게)] [--입다물기 0.5(쉴 때 입술 누르기)] [--입술다시(바뀐 입술 모양에 맞춰 입술 색·선을 새로 칠함)] [--2번목 --자름 0.7(받을 모델 목을 그 높이까지 살리고 줄 모델 살은 그 위만, 머리카락은 --머리카락높이 0.35 부터)] [--목맞춤 0.04(목 두께를 받을 모델에 맞추는 높이 m, 0 = 안 함)] [--숙임 15(도, 숙여 붙이고 뼈로 듦)] [--목앞 0.05 --앞양 0.02(목 살 앞으로 m)] [--목숨김 0.8(받을 모델 목 윗부분을 안으로)] [--목색 1.05,1.05,1.05(목 아래쪽 그림 색 배율)] [--턱여유 0.025]
   입 모양 키(립싱크)·입속 부품(Mouth_Inside)도 함께 옮김"""
import sys, os, io; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
from PIL import Image
a = sys.argv[1:]
def opt(k, d):
    if k in a: i = a.index(k); x = a[i + 1]; del a[i:i + 2]; return float(x)
    return d
FACEC = None; NECKC = None; FWD = None; HIDE = 0.0; NOD = 0.0; FAMT = None; LIP = 0.0; NECKFIT = 0.04; CHEEK = 0.0; PRESS = 0.0; REDRAW = "--입술다시" in a; NECKB = 0; HAIRCUT = None
if "--2번목" in a: NECKB = 1; a.remove("--2번목")
if "--머리카락높이" in a: i_ = a.index("--머리카락높이"); HAIRCUT = float(a[i_ + 1]); del a[i_:i_ + 2]
a = [x for x in a if x != "--입술다시"]
if "--목숨김" in a: i_ = a.index("--목숨김"); HIDE = float(a[i_ + 1]); del a[i_:i_ + 2]
if "--숙임" in a: i_ = a.index("--숙임"); NOD = float(a[i_ + 1]); del a[i_:i_ + 2]
if "--앞양" in a: i_ = a.index("--앞양"); FAMT = float(a[i_ + 1]); del a[i_:i_ + 2]
if "--목색" in a: i_ = a.index("--목색"); NECKC = [float(x) for x in a[i_ + 1].split(",")]; del a[i_:i_ + 2]
if "--목앞" in a: i_ = a.index("--목앞"); FWD = float(a[i_ + 1]); del a[i_:i_ + 2]
if "--입다물기" in a: i_ = a.index("--입다물기"); PRESS = float(a[i_ + 1]); del a[i_:i_ + 2]
if "--광대" in a: i_ = a.index("--광대"); CHEEK = float(a[i_ + 1]); del a[i_:i_ + 2]
if "--목맞춤" in a: i_ = a.index("--목맞춤"); NECKFIT = float(a[i_ + 1]); del a[i_:i_ + 2]
if "--아랫입술" in a: i_ = a.index("--아랫입술"); LIP = float(a[i_ + 1]); del a[i_:i_ + 2]
if "--얼굴색" in a: i_ = a.index("--얼굴색"); FACEC = [float(x) for x in a[i_ + 1].split(",")]; del a[i_:i_ + 2]
CHINM0 = opt("--턱여유", 0.025); CUT, OV, SIZE, NECK = opt("--자름", 0.35), opt("--겹침", 0.012), opt("--크기", 1.0), opt("--목", 0.0); srcf, dstf, outf = a
if HAIRCUT is None: HAIRCUT = 0.35 if NECKB else CUT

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
NECKPTS = []
for p in Bm["primitives"]:
    d = prim_data(Bj, Bv, p); tB = (d["P"] - nB) @ axB
    _rv = (d["P"] - nB) - np.outer(tB, axB)       # 2번은 점이 적어(가벼운 모델) 자름 높이 ±2cm 의 목 둘레 점으로 잼
    NECKPTS.append(d["P"][(np.abs(tB - cutT) < 0.02) & (np.linalg.norm(_rv, axis=1) < 0.058)])   # 목 살은 가슴 뼈에 묶인 점이 많음, 블라우스 깃(반지름 6cm 넘음)은 뺌
    if HIDE > 0:
        # 2번 목 윗부분 숨기기 (사용자 2026-11-30 '3번 턱까지 올라온 2번의 턱선을 없애면 되겠어'): 자름 1cm 아래부터 위의 목 살(반지름 7cm 안, 살색)을
        #   목 가운데 쪽으로 HIDE 배로 눌러 3번 목 안에 숨김 — 2번은 면이 커서 목 끝이 3번 목 앞으로 각지게 삐져나왔음
        uvh = get(Bj, Bv, p["attributes"]["TEXCOORD_0"]) if "TEXCOORD_0" in p["attributes"] else None
        rvh = (d["P"] - nB) - np.outer(tB, axB); wh = np.clip((tB - (cutT - OV)) / max(OV - 0.01, 0.005), 0, 1) * (np.linalg.norm(rvh, axis=1) < 0.07)
        if uvh is not None and "material" in p and "baseColorTexture" in Bj["materials"][p["material"]].get("pbrMetallicRoughness", {}):
            im_ = Bj["images"][Bj["textures"][Bj["materials"][p["material"]]["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]
            tx_ = np.asarray(Image.open(io.BytesIO(Bv[im_["bufferView"]])).convert("RGB")).astype(float); hh, ww = tx_.shape[:2]
            cc = tx_[np.clip((uvh[:, 1] * hh).astype(int), 0, hh - 1), np.clip((uvh[:, 0] * ww).astype(int), 0, ww - 1)]; wh *= (cc[:, 0] > cc[:, 2] + 15) & (cc[:, 0] > 90)
        else: wh *= 0
        if (wh > 0).any():
            P2 = d["P"] - rvh * ((1 - HIDE) * wh)[:, None]; ac_ = Bj["accessors"][p["attributes"]["POSITION"]]
            p["attributes"]["POSITION"] = add(Bj, Bv, P2.astype(np.float32), 5126, "VEC3", 34962, True); print(f"  2번 목 윗부분 숨김: {int((wh > 0).sum())}점 ×{HIDE}")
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
MI = next((m for m in Aj["meshes"] if m.get("name") == "Mouth_Inside"), None)
if LIP > 0 and MI is not None:
    # 아랫입술을 얇게 (사용자 2026-11-30 '아랫입술을 좀 줄이고(너무 도톰함)'): 입속 부품 높이 = 입술선, 그 아래 입술 높이(--입술높이, 줄 모델 단위)를
    #   입술선 쪽으로 LIP 만큼 눌러 올리고(아래 가장자리 위로), 앞으로 나온 곳을 1mm 쯤 뒤로. 그 아래 턱까지 서서히 이어짐. 입 가운데에서 좌우로 갈수록 덜
    Q = get(Aj, Av, MI["primitives"][0]["attributes"]["POSITION"]); ym, zf, xc = Q[:, 1].mean(), Q[:, 2].max(), Q[:, 0].mean()
    LH, TP, HW = 0.020, 0.013, 0.032
    y_, x_, z_ = d["P"][:, 1], d["P"][:, 0] - xc, d["P"][:, 2]
    wx = np.clip(1 - (np.abs(x_) / HW) ** 2, 0, 1) * (z_ > zf - 0.012)
    dy = np.where((y_ <= ym) & (y_ >= ym - LH), (ym - y_) * LIP, np.where((y_ < ym - LH) & (y_ > ym - LH - TP), LH * LIP * (y_ - (ym - LH - TP)) / TP, 0.0))
    bump = np.where((y_ <= ym) & (y_ >= ym - LH), np.sin(np.pi * (ym - y_) / LH), 0.0)
    d["P"][:, 1] += dy * wx   # 앞으로 나온 곳을 뒤로 넣는 것은 뺌 — 아랫입술 가운데가 오목하게 파여 터진 것처럼 보였음 (사용자 2026-11-30)
    print(f"  아랫입술 얇게: {int(((dy * wx) > 1e-5).sum())}점 (입술선 y {ym:.3f}, 최대 {LH * LIP * 1000:.1f}mm 위로)")
if CHEEK > 0 and MI is not None:
    # 광대뼈 폭 좁게 (사용자 2026-11-30 '광대뼈 폭을 조금 좁게'): 눈 높이(Blink 모양 키가 가장 크게 움직이는 곳)와 입술선 사이 60% 높이를 가운데로,
    #   위아래로 부드럽게(가우스), 얼굴 가운데(코·입)는 그대로·양옆일수록 x 를 가운데 쪽으로 CHEEK 만큼
    Q = get(Aj, Av, MI["primitives"][0]["attributes"]["POSITION"]); ym2, xc2 = Q[:, 1].mean(), Q[:, 0].mean()
    TNa = (Am.get("extras") or {}).get("targetNames", []); eye = ym2 + 0.06
    if "Blink" in TNa:
        Db = get(Aj, Av, Am["primitives"][0]["targets"][TNa.index("Blink")]["POSITION"]); mb = np.linalg.norm(Db, axis=1); eye = float(np.median(d["P"][mb > mb.max() * 0.5, 1]))
    yc, sg = ym2 + 0.6 * (eye - ym2), 0.4 * (eye - ym2)
    x_ = d["P"][:, 0] - xc2; wy = np.exp(-((d["P"][:, 1] - yc) / sg) ** 2); wx = np.clip((np.abs(x_) - 0.012) / 0.03, 0, 1)
    d["P"][:, 0] = xc2 + x_ * (1 - CHEEK * wy * wx)
    print(f"  광대 좁게: 눈 높이 {eye:.3f}, 광대 높이 {yc:.3f}, {CHEEK * 100:.0f}% (옆일수록)")
PA = (d["P"] @ R.T) * sc + t; tA = (PA - nB) @ axB
_jw = (d["W"] * (d["J"] == An.index("Jaw"))).sum(1) if "Jaw" in An else np.zeros(len(PA))
T_CHIN = float(np.percentile(tA[_jw > 0.5], 3)) if (_jw > 0.5).sum() > 20 else cutT + 0.08    # 턱 끝 높이(목뿌리에서)
CHINM = CHINM0   # 턱 밑 접힘 막기: 옮기기·숙이기를 턱 끝보다 이만큼 아래에서 끝냄 (턱 밑이 거의 수평이라 높이로 섞으면 목 살이 턱 밑 살을 뚫고 접혀 검게 보였음)
T0 = tA.copy()                                                                                   # 옮기기 전 높이 (목 색 칠하기에 씀)
hcA = head_chain(Aj, An)
# 목 두께 맞춤 (사용자 2026-11-30 '목의 두께가 달라 끼워 넣은 듯'): 자름 높이에서 각도마다 받을 모델 목 반지름 ÷ 줄 모델 목 반지름 → 줄 모델 목 살을 그만큼,
#   자름 높이부터 위로 --목맞춤 m 에 걸쳐 원래 굵기로 서서히 (머리카락은 그대로 — 살색 점만)
BL = NECKFIT
if NOD:
    # 고개를 숙여 붙이고 뼈로 다시 듦 (사용자 2026-11-30 '고개를 숙여서 붙이고 본으로 고개를 들면 될 듯'):
    #   ① 붙일 머리 전체를 목뿌리(Neck 뼈)에서 앞으로 NOD 도 숙임 → 3번 목이 앞으로 기울어 2번 목 앞쪽과 만남
    #   ② 머리 뼈(Head 와 그 아래 뼈) 무게만큼 Head 뼈 자리에서 다시 NOD 도 들어 올림(뼈로 드는 것과 같은 섞기) → 얼굴은 제자리 방향, 목만 자연스럽게 휨
    def _rot(axis, deg):
        axis = axis / np.linalg.norm(axis); th = np.radians(deg); K_ = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
        return np.eye(3) + np.sin(th) * K_ + (1 - np.cos(th)) * K_ @ K_
    side = np.cross(axB, [0, 0, 1.0]); side /= np.linalg.norm(side)              # 앞(+z)으로 숙이는 축
    Rd = _rot(side, -NOD) if (_rot(side, -NOD) @ axB)[2] > 0 else _rot(side, NOD)
    PA = nB + (PA - nB) @ Rd.T
    wh = (d["W"] * np.isin(d["J"], hcA)).sum(1)
    _Ut = get(Aj, Av, at["TEXCOORD_0"]).astype(float); _mt = Aj["materials"][pr["material"]]; _it = Aj["images"][Aj["textures"][_mt["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]
    _tt = np.asarray(Image.open(io.BytesIO(Av[_it["bufferView"]])).convert("RGB")).astype(float); _ht, _wt = _tt.shape[:2]
    _ct = _tt[np.clip((_Ut[:, 1] * _ht).astype(int), 0, _ht - 1), np.clip((_Ut[:, 0] * _wt).astype(int), 0, _wt - 1)]
    _tq = T0
    if True:
        tc = T_CHIN; _u = np.clip((_tq - cutT) / max(tc - CHINM - cutT, 0.01), 0, 1); wh = np.maximum(wh, _u * _u * (3 - 2 * _u))   # 자름 높이 → 턱 끝까지 서서히 (숙인 목이 턱 밑을 뚫고 나와 검게 보였음)
    wh = np.where((_ct[:, 0] > _ct[:, 2] + 15) & (_ct[:, 0] > 90), wh, 1.0)      # 머리카락(살색 아님)은 머리와 함께 그대로 — 목 무게가 섞인 뒷머리가 늘어져 들쭉날쭉했음
    hB2 = nB + (hB - nB) @ Rd.T                                                 # 숙인 머리 뼈 자리
    PA = PA + wh[:, None] * (((PA - hB2) @ Rd + hB2 + (hB - hB2)) - PA)       # 머리 무게만큼 되돌려 듦(머리 뼈도 원래 자리로)
    tA = (PA - nB) @ axB; print(f"  숙여 붙이고 듦: {NOD}도, 머리 무게 평균 {wh.mean():.2f}")
if FWD is not None:
    # 목을 앞으로 (사용자 2026-11-30 '3번의 목을 앞으로 이동'): 3번 목이 2번 목보다 뒤에 있어 2번 목 앞쪽 윗부분이 3번 턱 밑에 턱선처럼 튀어나왔음
    #   → 자름 높이에서 두 목 가운데(살색 점)의 앞뒤·좌우 차이만큼 3번 목 살을 옮기고, 턱 쪽(위로 FWD m)으로 갈수록 0 으로
    _UV = get(Aj, Av, Am["primitives"][0]["attributes"]["TEXCOORD_0"]).astype(float)
    _m = Aj["materials"][Am["primitives"][0]["material"]]; _img = Aj["images"][Aj["textures"][_m["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]
    _tx = np.asarray(Image.open(io.BytesIO(Av[_img["bufferView"]])).convert("RGB")).astype(float); _h, _w = _tx.shape[:2]
    _c = _tx[np.clip((_UV[:, 1] * _h).astype(int), 0, _h - 1), np.clip((_UV[:, 0] * _w).astype(int), 0, _w - 1)]; _sk = (_c[:, 0] > _c[:, 2] + 15) & (_c[:, 0] > 90)
    def _ring(Q):
        X_ = Q - nB; tt = X_ @ axB; rv = X_ - np.outer(tt, axB); return (rv.max(0) + rv.min(0)) / 2      # 둘레 상자 가운데
    QB = np.concatenate(NECKPTS); selA = (np.abs(tA - cutT) < 0.008) & _sk & (np.linalg.norm((PA - nB) - np.outer(tA, axB), axis=1) < 0.07)
    off = _ring(QB) - _ring(PA[selA])
    if FAMT is not None: fz = np.array([0, 0, 1.0]) - axB[2] * axB; off = fz / np.linalg.norm(fz) * FAMT     # 정한 만큼 앞으로 (사용자 2026-11-30 '2cm 앞으로 이동 15도 숙임')
    print(f"  목 앞으로: 차이 {np.round(off * 100, 2)}cm (받을 {len(QB)}점, 붙일 {int(selA.sum())}점)")
    X_ = PA - nB; tt = X_ @ axB; rv = X_ - np.outer(tt, axB)
    _u = np.clip((T0 - cutT - 0.01) / max(T_CHIN - CHINM - cutT - 0.01, 0.01), 0, 1); w = (1 - _u * _u * (3 - 2 * _u)) * (np.linalg.norm(rv, axis=1) < 0.12) * _sk   # 자름 위 1cm 까지 통째로, 턱 끝에서 0 (턱 밑까지 밀려 접혀 검게 보였음)
    PA = PA + np.outer(w, off); tA = (PA - nB) @ axB
if BL > 0:
    UVa = get(Aj, Av, Am["primitives"][0]["attributes"]["TEXCOORD_0"]).astype(float)
    _m = Aj["materials"][Am["primitives"][0]["material"]]; _img = Aj["images"][Aj["textures"][_m["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]
    _tx = np.asarray(Image.open(io.BytesIO(Av[_img["bufferView"]])).convert("RGB")).astype(float); _h, _w = _tx.shape[:2]
    _c = _tx[np.clip((UVa[:, 1] * _h).astype(int), 0, _h - 1), np.clip((UVa[:, 0] * _w).astype(int), 0, _w - 1)]
    skinA_ = (_c[:, 0] > _c[:, 2] + 15) & (_c[:, 0] > 90)
    e1 = np.cross(axB, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(axB, e1); NBIN = 24
    def prof(Q):
        X_ = Q - nB; tt = X_ @ axB; rv = X_ - np.outer(tt, axB); ang = np.arctan2(rv @ e2, rv @ e1); r = np.linalg.norm(rv, axis=1)
        b = np.clip(((ang + np.pi) / (2 * np.pi) * NBIN).astype(int), 0, NBIN - 1); out = np.full(NBIN, np.nan)
        for k in range(NBIN):
            if (b == k).any(): out[k] = np.percentile(r[b == k], 90)
        ok = ~np.isnan(out); return np.interp(np.arange(NBIN), np.where(ok)[0], out[ok], period=NBIN) if ok.sum() >= 3 else None
    QB = np.concatenate(NECKPTS); rB_ = prof(QB) if len(QB) > 30 else None
    print(f"  목 점: 받을 {len(QB)}, 붙일 {int(((np.abs(tA - cutT) < 0.008) & skinA_).sum())} (살색), 붙일 전체 {int((np.abs(tA - cutT) < 0.008).sum())}")
    selA = (np.abs(tA - cutT) < 0.008) & skinA_ & (np.isin(d["dom"], hcA) | (d["dom"] == An.index("Neck")))
    rA_ = prof(PA[selA]) if selA.sum() > 30 else None
    if rB_ is not None and rA_ is not None:
        fac = rB_ / np.maximum(rA_, 1e-4)
        for _ in range(3): fac = (np.roll(fac, 1) + 2 * fac + np.roll(fac, -1)) / 4      # 이웃 각도끼리 고르게 (2번은 목 점이 적어 들쭉날쭉했음)
        fac = np.clip(fac, 0.85, 1.2)
        X_ = PA - nB; tt = X_ @ axB; rv = X_ - np.outer(tt, axB); ang = np.arctan2(rv @ e2, rv @ e1)
        fa = np.interp((ang + np.pi) / (2 * np.pi) * NBIN - 0.5, np.arange(NBIN), fac, period=NBIN)
        w = np.clip(1 - (tt - cutT) / BL, 0, 1) * skinA_ * (np.linalg.norm(rv, axis=1) < 0.12)
        PA = nB + np.outer(tt, axB) + rv * (1 + (fa - 1) * w)[:, None]; tA = (PA - nB) @ axB
        print(f"  목 두께 맞춤: 받을 목 반지름 {rB_.mean() * 100:.1f}cm, 붙일 목 {rA_.mean() * 100:.1f}cm → 배율 {fac.min():.2f}~{fac.max():.2f}")
_tx0 = None
HCUT = HAIRCUT * Lb
keep = np.isin(d["dom"], hcA) | ((d["dom"] == An.index("Neck")) & (tA > HCUT - OV))
keep &= ~((tA < HCUT - OV) & ~np.isin(d["dom"], hcA))
if NECKB > 0:
    # 2번 목을 길게 살려 머리에 닿게 (사용자 2026-11-30 '2번의 목은 더 길게 해서 머리와 닿게'): 줄 모델 살(얼굴 아래·목 살)은 --자름 높이 - 겹침 부터만, 머리카락은 --머리카락높이 부터 그대로
    _m0 = Aj["materials"][pr["material"]]; _i0 = Aj["images"][Aj["textures"][_m0["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]
    _tx0 = np.asarray(Image.open(io.BytesIO(Av[_i0["bufferView"]])).convert("RGB")).astype(float); _h0, _w0 = _tx0.shape[:2]
    _uv0 = get(Aj, Av, at["TEXCOORD_0"]).astype(float); _c0 = _tx0[np.clip((_uv0[:, 1] * _h0).astype(int), 0, _h0 - 1), np.clip((_uv0[:, 0] * _w0).astype(int), 0, _w0 - 1)]
    _skin0 = (_c0[:, 0] > _c0[:, 2] + 15) & (_c0[:, 0] > 90)
    keep &= ~(_skin0 & (tA < cutT - OV)); print(f"  2번 목 살림: 줄 모델 살은 {cutT * 100:.1f}cm 높이부터, 머리카락은 {HCUT * 100:.1f}cm 부터")
fA = d["I"][keep[d["I"]].all(1) & (tA[d["I"]].max(1) > min(cutT, HAIRCUT * Lb) - OV)]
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
if REDRAW and MI is not None:
    # 입술 다시 그리기 (사용자 2026-11-30 '입술을 다시 그려줘'): 아랫입술 모양을 바꿨는데 그림(입술 색·입술선)은 그대로라 입술선이 갈라진 금처럼 보였음
    #   → 바뀐 모양(줄 모델 공간 점)에 맞춰 위·아래 입술을 고른 장밋빛으로 칠하고, 입술이 만나는 곳(입속 부품 높이)에 가늘고 부드러운 입술선
    Q = get(Aj, Av, MI["primitives"][0]["attributes"]["POSITION"]); ym3, xc3, zf3 = Q[:, 1].mean(), Q[:, 0].mean(), Q[:, 2].max()
    P0 = d["P"]; HWl, Hu, Hl = 0.026, 0.0062, 0.0072
    xx, yy = P0[:, 0] - xc3, P0[:, 1] - ym3
    f_ = np.clip(1 - (xx / HWl) ** 2, 0, 1) ** 0.6
    hgt = np.where(yy >= 0, Hu, Hl) * np.maximum(f_, 1e-3); s_ = np.abs(yy) / hgt
    al = np.clip((1.15 - s_) / 0.35, 0, 1) * np.clip(f_ / 0.15, 0, 1) * (P0[:, 2] > zf3 - 0.012)
    base = np.array([198.0, 112.0, 114.0]); col = np.tile(base, (len(P0), 1))
    col[yy < 0] += np.clip(1 - np.abs(s_[yy < 0] - 0.45) / 0.35, 0, 1)[:, None] * np.array([18.0, 14.0, 12.0])     # 아랫입술 가운데 살짝 밝게(윤기)
    col[yy >= 0] -= np.array([10.0, 8.0, 6.0])                                                                         # 윗입술은 조금 어둡게
    ln = np.clip(1 - np.abs(yy) / 0.0009, 0, 1) * np.clip(f_ / 0.1, 0, 1)                                              # 입술선
    col = col * (1 - ln[:, None] * 0.45); al = np.maximum(al, ln * 0.9)
    near = (np.abs(xx) < 0.04) & (np.abs(yy) < 0.02) & (P0[:, 2] > zf3 - 0.015)
    tri = fA[near[fA].all(1)]; Hh, Ww = tex.shape[:2]; paint = np.zeros((Hh, Ww, 3)); amask = np.zeros((Hh, Ww))
    for t3 in tri:
        u = UV[t3, 0] * Ww; v = UV[t3, 1] * Hh
        x0, x1, y0, y1 = int(np.floor(u.min())), int(np.ceil(u.max())), int(np.floor(v.min())), int(np.ceil(v.max()))
        if x1 - x0 > 60 or y1 - y0 > 60: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        den = (v[1] - v[2]) * (u[0] - u[2]) + (u[2] - u[1]) * (v[0] - v[2])
        if abs(den) < 1e-9: continue
        l0 = ((v[1] - v[2]) * (gx - u[2]) + (u[2] - u[1]) * (gy - v[2])) / den; l1 = ((v[2] - v[0]) * (gx - u[2]) + (u[0] - u[2]) * (gy - v[2])) / den; l2 = 1 - l0 - l1
        ins = (l0 >= -0.02) & (l1 >= -0.02) & (l2 >= -0.02)
        if not ins.any(): continue
        A_ = l0[ins] * al[t3[0]] + l1[ins] * al[t3[1]] + l2[ins] * al[t3[2]]
        C_ = l0[ins][:, None] * col[t3[0]] + l1[ins][:, None] * col[t3[1]] + l2[ins][:, None] * col[t3[2]]
        yy_, xx_ = gy[ins].astype(int), gx[ins].astype(int); ok = (yy_ >= 0) & (yy_ < Hh) & (xx_ >= 0) & (xx_ < Ww)
        paint[yy_[ok], xx_[ok]] = C_[ok]; amask[yy_[ok], xx_[ok]] = A_[ok]
    tex = tex * (1 - amask[..., None]) + paint * amask[..., None] / np.maximum(gain, 1e-3)    # 얼굴색 배율을 곱하기 전이라 미리 나눔
    print(f"  입술 다시 그림: 삼각형 {len(tri)}, 칠한 칸 {int((amask > 0.02).sum())}")
if NECKC is not None:
    # 목 색 (사용자 2026-11-30 '피부색을 맞춰 줘'): 얼굴색 배율(--얼굴색)로 목까지 어두워져 2번 가슴(하얀 살)과 경계가 보였음
    #   → 턱 끝 아래 목 살은 아래로 갈수록 --목색 배율이 되게(턱 끝 = 얼굴색, 자름 높이 아래 = 목색) 그림에 칠함
    _u = np.clip((T0 - (cutT - OV)) / max(T_CHIN - (cutT - OV), 0.01), 0, 1); _u = _u * _u * (3 - 2 * _u)
    mul = (1 - _u)[:, None] * (np.array(NECKC) / gain)[None, :] + _u[:, None]                     # 점마다 그림 색에 더 곱할 배율
    _skc = (colA[:, 0] > colA[:, 2] + 15) & (colA[:, 0] > 90); mul[~_skc] = 1.0                        # 머리카락은 그대로
    tri = fA[(T0[fA] < T_CHIN + 0.005).any(1) & _skc[fA].any(1)]; Hh, Ww = tex.shape[:2]; mmap = np.ones((Hh, Ww, 3))
    for t3 in tri:
        u = UV[t3, 0] * Ww; v = UV[t3, 1] * Hh
        x0, x1, y0, y1 = int(np.floor(u.min())), int(np.ceil(u.max())), int(np.floor(v.min())), int(np.ceil(v.max()))
        if x1 - x0 > 80 or y1 - y0 > 80: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        den = (v[1] - v[2]) * (u[0] - u[2]) + (u[2] - u[1]) * (v[0] - v[2])
        if abs(den) < 1e-9: continue
        l0 = ((v[1] - v[2]) * (gx - u[2]) + (u[2] - u[1]) * (gy - v[2])) / den; l1 = ((v[2] - v[0]) * (gx - u[2]) + (u[0] - u[2]) * (gy - v[2])) / den; l2 = 1 - l0 - l1
        ins = (l0 >= -0.05) & (l1 >= -0.05) & (l2 >= -0.05)
        yy_, xx_ = gy[ins].astype(int), gx[ins].astype(int); ok = (yy_ >= 0) & (yy_ < Hh) & (xx_ >= 0) & (xx_ < Ww)
        mmap[yy_[ok], xx_[ok]] = (l0[ins][:, None] * mul[t3[0]] + l1[ins][:, None] * mul[t3[1]] + l2[ins][:, None] * mul[t3[2]])[ok]
    tex = tex * mmap; print(f"  목 색: 삼각형 {len(tri)}, 턱 끝 {T_CHIN * 100:.1f}cm, 자름 {cutT * 100:.1f}cm, 목 아래 배율 {np.round(NECKC, 2)}")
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
def add_sparse(arr):
    """움직이는 점만 저장(드문 자료 sparse) — 통째로 저장하면 5번 모델이 113MB 로 깃허브 한도(100MB)를 넘었음"""
    nz = np.where(np.abs(arr).max(1) > 1e-7)[0].astype(np.uint32); arr = arr.astype(np.float32)
    Bv.append(nz.tobytes()); Bj["bufferViews"].append({"buffer": 0, "byteLength": len(Bv[-1])}); iv = len(Bj["bufferViews"]) - 1
    Bv.append(np.ascontiguousarray(arr[nz]).tobytes()); Bj["bufferViews"].append({"buffer": 0, "byteLength": len(Bv[-1])}); vv = len(Bj["bufferViews"]) - 1
    ac = {"componentType": 5126, "count": len(arr), "type": "VEC3", "min": arr.min(0).tolist(), "max": arr.max(0).tolist(),
          "sparse": {"count": int(len(nz)), "indices": {"bufferView": iv, "componentType": 5125}, "values": {"bufferView": vv}}}
    if len(nz) == 0: ac.pop("sparse")
    Bj["accessors"].append(ac); return len(Bj["accessors"]) - 1
def copy_targets(src_pr, sel):
    """입 모양 키(모양 키)를 옮김 — 위치 차이를 같은 회전·크기로 (사용자 2026-11-30 '아나운서5 립싱크도 되게'). 노멀 차이는 빼서 크기를 줄임"""
    return [{"POSITION": add_sparse((get(Aj, Av, tg["POSITION"])[sel].astype(float) @ R.T) * sc)} for tg in src_pr.get("targets", [])]
TN = (Am.get("extras") or {}).get("targetNames", [])
if pr.get("targets"): prim["targets"] = copy_targets(pr, used)
Bj["meshes"].append({"name": "Head_Graft", "primitives": [prim], **({"extras": {"targetNames": TN}, "weights": [0.0] * len(TN)} if pr.get("targets") else {})})
N = Bj["nodes"]; par = {c: i for i, nd in enumerate(N) for c in nd.get("children", [])}
bi = Bj["meshes"].index(Bm); body = next(i for i, n in enumerate(N) if n.get("mesh") == bi)
N.append({"name": "Head_Graft", "mesh": len(Bj["meshes"]) - 1, "skin": N[body].get("skin", 0)})
for k in ("translation", "rotation", "scale", "matrix"):
    if k in N[body]: N[-1][k] = N[body][k]
ni = len(N) - 1
if body in par: N[par[body]]["children"].append(ni)
else: Bj["scenes"][0]["nodes"].append(ni)
if MI is not None:                                     # 입속(이·혀·입안) 부품도 통째로 — 입을 벌리면 안이 비어 보이지 않게
    mp = MI["primitives"][0]; ma = mp["attributes"]; Q = get(Aj, Av, ma["POSITION"]).astype(float)
    JQ = get(Aj, Av, ma["JOINTS_0"]).astype(int); WQ = get(Aj, Av, ma["WEIGHTS_0"]).astype(float); WQ /= {5121: 255.0, 5123: 65535.0}.get(Aj["accessors"][ma["WEIGHTS_0"]]["componentType"], 1.0)
    allq = np.arange(len(Q)); m_at = {"POSITION": add(Bj, Bv, ((Q @ R.T) * sc + t).astype(np.float32), 5126, "VEC3", 34962, True),
            "JOINTS_0": add(Bj, Bv, Jm[JQ].astype(np.uint16), 5123, "VEC4", 34962), "WEIGHTS_0": add(Bj, Bv, (WQ / WQ.sum(1, keepdims=True)).astype(np.float32), 5126, "VEC4", 34962)}
    if "NORMAL" in ma: nq = get(Aj, Av, ma["NORMAL"]).astype(float) @ R.T; m_at["NORMAL"] = add(Bj, Bv, (nq / np.linalg.norm(nq, axis=1, keepdims=True)).astype(np.float32), 5126, "VEC3", 34962)
    Bj["materials"].append(dict(Aj["materials"][mp["material"]], name="Mouth_Inside_Graft"))
    mprim = {"attributes": m_at, "indices": add(Bj, Bv, get(Aj, Av, mp["indices"]).reshape(-1).astype(np.uint32), 5125, "SCALAR", 34963), "material": len(Bj["materials"]) - 1}
    TNm = (MI.get("extras") or {}).get("targetNames", [])
    if mp.get("targets"): mprim["targets"] = copy_targets(mp, allq)
    Bj["meshes"].append({"name": "Mouth_Inside_Graft", "primitives": [mprim], **({"extras": {"targetNames": TNm}, "weights": [0.0] * len(TNm)} if mp.get("targets") else {})})
    N.append({"name": "Mouth_Inside_Graft", "mesh": len(Bj["meshes"]) - 1, "skin": N[body].get("skin", 0)})
    for k in ("translation", "rotation", "scale", "matrix"):
        if k in N[body]: N[-1][k] = N[body][k]
    if body in par: N[par[body]]["children"].append(len(N) - 1)
    else: Bj["scenes"][0]["nodes"].append(len(N) - 1)
    print(f"  입속 부품 {len(Q)}점, 모양 키 {len(TNm)}개")
if PRESS > 0:   # 쉴 때 입술을 살짝 다묾 (사용자 2026-11-30 '아랫입술이 터진 것같이 보임' — 입술 사이 틈과 입속이 비쳐 얇게 만든 아랫입술이 갈라져 보였음)
    for m_ in Bj["meshes"]:
        tn_ = (m_.get("extras") or {}).get("targetNames", [])
        if m_["name"] in ("Head_Graft", "Mouth_Inside_Graft") and "AU_24_LipPressor" in tn_: m_["weights"][tn_.index("AU_24_LipPressor")] = PRESS
    print(f"  입술 다물기 기본 {PRESS}")
print(f"  붙인 머리 모양 키 {len(TN) if pr.get('targets') else 0}개")
save(Bj, Bv, outf); print("→", outf)
