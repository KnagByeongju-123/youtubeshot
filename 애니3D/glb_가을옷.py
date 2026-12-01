"""Rocketbox 인물(여자아나운서5)의 몸 그림을 가을 옷으로 다시 칠함 — 부분마다 높이(3D 자리)와 원래 색으로 골라 주름·그림자(밝기 결)는 살림
   (사용자 2026-12-01 '옷 색상도 가을과 어울리게, 바지는 타이즈로')
   · 흰 민소매 상의 → --상의 (기본 번트 오렌지)   · 청록 속 테두리 → --속 (머스터드)
   · 청 반바지 → --반바지 (짙은 갈색)            · 다리 피부(반바지 아래) → --타이즈 (짙은 갈색빛 검정, 무릎·정강이에 살짝 비침)
   · 흰 부츠 → --부츠 (코냑 갈색)
사용: python 애니3D/glb_가을옷.py <입력.glb> <출력.glb> [--상의 160,72,34] [--속 196,150,58] [--반바지 72,48,34] [--타이즈 34,26,24] [--부츠 118,70,38] [--비침 0.12]
"""
import sys, os, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
from PIL import Image, ImageDraw
import cv2

a = sys.argv[1:]; src, dst = a[0], a[1]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
def col(k, d): return np.array([float(x) for x in opt(k, d).split(",")]) / 255.0
C_TOP, C_IN, C_SH, C_TI, C_BO = col("--상의", "160,72,34"), col("--속", "196,150,58"), col("--반바지", "72,48,34"), col("--타이즈", "34,26,24"), col("--부츠", "118,70,38")
SHEER = float(opt("--비침", "0.12"))
j, v = load(src); prims = j["meshes"][0]["primitives"]
hy = max(get(j, v, p["attributes"]["POSITION"])[:, 1].max() for p in prims)       # 키 (발 0)
N_ = {}
for pb in prims:
    mname = j["materials"][pb["material"]]["name"]
    if not (mname.endswith("_body") or mname.endswith("_head")): continue
    is_head = mname.endswith("_head")                                                # 얼굴 그림에도 가슴·상의 윗부분이 그려져 있음
    P = get(j, v, pb["attributes"]["POSITION"]).astype(float); UV = get(j, v, pb["attributes"]["TEXCOORD_0"]).astype(float); I = get(j, v, pb["indices"]).reshape(-1, 3)
    m = j["materials"][pb["material"]]; im = j["images"][j["textures"][m["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]
    T = np.asarray(Image.open(io.BytesIO(v[im["bufferView"]])).convert("RGB")).astype(np.float32) / 255; H, W = T.shape[:2]
    fid = Image.new("I", (W, H), 0); dr = ImageDraw.Draw(fid)
    for k, t in enumerate(I): dr.polygon([(UV[q, 0] * W, UV[q, 1] * H) for q in t], fill=k + 1)
    fid = np.asarray(fid).astype(np.int64) - 1; has = fid >= 0; Y = P[I].mean(1)[np.where(has, fid, 0), 1]; X = np.abs(P[I].mean(1)[np.where(has, fid, 0), 0])
    hsv = cv2.cvtColor((T * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32); hh, ss, vv = hsv[..., 0] * 2, hsv[..., 1] / 255, hsv[..., 2] / 255
    skin = (hh >= 5) & (hh <= 40) & (ss > 0.18) & (ss < 0.7) & (vv > 0.3)
    white = (ss < 0.16) & (vv > 0.5)
    teal = (hh >= 160) & (hh <= 200) & (ss > 0.25)
    denim = (hh >= 180) & (hh <= 250) & (ss > 0.05) & ~teal
    if is_head:
        legs = shorts = boots = np.zeros_like(has)
        top = has & white & (Y < 0.835 * hy); inner = has & teal & (Y < 0.835 * hy)
    else:
        legs = has & skin & (Y < 0.57 * hy) & (X < 0.2)                                # 반바지 밑까지 (0.47 이면 허벅지 위쪽에 톱니처럼 피부가 남았음), 손(옆으로 벌린 팔)은 빼고
        top = has & white & (Y > 0.55 * hy) & (Y < 0.85 * hy)
        inner = has & teal & (Y > 0.55 * hy)
        shorts = has & ~skin & ~legs & (Y > 0.44 * hy) & (Y < 0.585 * hy) & (X < 0.22)   # 반바지는 자리로 (빛바랜 청은 색으로 못 골랐음)
        boots = has & white & (Y < 0.33 * hy)
    lum = T.mean(2, keepdims=True); T2 = T.copy()
    def paint(mask, c, con=1.0):
        if not mask.any(): return 0
        med = float(np.median(lum[mask])); k = np.clip((lum[mask] / max(med, 1e-3)) ** con, 0.3, 1.8)
        T2[mask] = np.clip(c[None, :] * k, 0, 1); return int(mask.sum())
    n = {"상의": paint(top, C_TOP, 1.1), "속": paint(inner, C_IN), "반바지": paint(shorts, C_SH, 1.2), "부츠": paint(boots, C_BO, 1.2)}
    if legs.any():                                                                   # 타이즈: 짙은 색 + 살짝 비침
        med = float(np.median(lum[legs])); br = np.clip((lum[legs] - med) * 2.5, 0, 1)
        T2[legs] = np.clip(C_TI[None, :] * (0.85 + 0.3 * br) * (1 - SHEER * br) + T[legs] * SHEER * br, 0, 1); n["타이즈"] = int(legs.sum())
    chg = (np.abs(T2 - T).sum(2) > 1e-4).astype(np.float32); soft = cv2.GaussianBlur(chg, (0, 0), 1.2)[..., None]
    T3 = T * (1 - soft) + cv2.GaussianBlur(T2, (0, 0), 0.6) * soft; T3[chg > 0.5] = T2[chg > 0.5]
    buf = io.BytesIO(); Image.fromarray((np.clip(T3, 0, 1) * 255).astype(np.uint8)).save(buf, "PNG")
    v.append(buf.getvalue()); j["bufferViews"].append({"buffer": 0, "byteLength": len(v[-1])}); im["bufferView"] = len(j["bufferViews"]) - 1; im["mimeType"] = "image/png"
    N_[mname] = n
n = N_
print("  다시 칠한 화소:", n); save(j, v, dst); print("저장", dst)
