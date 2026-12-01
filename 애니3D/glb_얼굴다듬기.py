"""Rocketbox 인물 얼굴을 조금 다듬음 (사용자 2026-12-01 '5번 얼굴을 조금 조절' → 4번처럼 '얼굴 길이·턱, 눈동자 색')
  ① 얼굴 길이·턱: 코끝 아래(입·턱)를 위로 당겨 얼굴을 짧게(--짧게 0.08 = 코~턱 길이의 8%), 턱 옆을 조금 넓혀 둥글게(--둥글게 0.05),
     뾰족한 턱 끝을 조금 들여 부드럽게(--턱끝 0.25) — 얼굴 앞쪽만, 목으로 갈수록 서서히 풀림(이음매 없게). 모든 부품·모양 키에 같이(모양 키는 차이값이라 그대로)
  ② 눈동자 색: 얼굴 그림의 파란 눈동자(눈 높이의 파란 화소)를 --눈색 으로 — 무늬(밝기 결)는 살림
사용: python 애니3D/glb_얼굴다듬기.py <입력.glb> <출력.glb> [--짧게 0.08] [--둥글게 0.05] [--턱끝 0.25] [--눈색 70,44,28]
"""
import sys, os, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
from PIL import Image, ImageDraw
import cv2

a = sys.argv[1:]; src, dst = a[0], a[1]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
SH, RD, CH = float(opt("--짧게", "0.08")), float(opt("--둥글게", "0.05")), float(opt("--턱끝", "0.25"))
EYE = np.array([float(x) for x in opt("--눈색", "70,44,28").split(",")]) / 255
j, v = load(src); prims = j["meshes"][0]["primitives"]
ph = next(p for p in prims if j["materials"][p["material"]]["name"].endswith("_head"))
HP = get(j, v, ph["attributes"]["POSITION"]).astype(float)
fr = HP[np.abs(HP[:, 0]) < 0.015]
nose = fr[np.argmax(fr[:, 2])]; yN = nose[1]                                       # 코끝
# 턱 끝: 옆 윤곽(높이마다 가장 앞 z)에서 입 아래 가장 튀어나온 곳(턱끝) → 그 아래로 2.5cm 들어간 곳 = 턱 밑 (그냥 가장 낮은 점은 목·가슴이었음)
ys_ = np.arange(yN - 0.16, yN - 0.03, 0.004); zm_ = np.array([fr[np.abs(fr[:, 1] - y_) < 0.003][:, 2].max() if (np.abs(fr[:, 1] - y_) < 0.003).any() else -9 for y_ in ys_])
tip_ = int(np.argmax(np.where(ys_ < yN - 0.06, zm_, -9))); zC = zm_[tip_]
below_ = np.where((ys_ < ys_[tip_]) & (zm_ < zC - 0.025))[0]; yC = ys_[below_.max()] if len(below_) else ys_[tip_] - 0.02
L = yN - yC; FADE = 0.05
# 입술 (사용자 2026-12-01 첨부 사진: 아랫입술이 도톰하고 윤곽이 또렷한 살구빛 분홍): 옆 윤곽에서 윗입술·아랫입술 가장 튀어나온 곳과 그 사이(입술선)
seg_ = (ys_ > yN - 0.065) & (ys_ < yN - 0.012); yy_, zz_ = ys_[seg_], zm_[seg_]
pk_ = [i for i in range(1, len(zz_) - 1) if zz_[i] >= zz_[i - 1] and zz_[i] >= zz_[i + 1]]
if len(pk_) >= 2:
    pk_ = sorted(pk_, key=lambda i: -zz_[i])[:2]; iu, il = max(pk_, key=lambda i: yy_[i]), min(pk_, key=lambda i: yy_[i])
    yU, yL = yy_[iu], yy_[il]; yM = yy_[il:iu + 1][np.argmin(zz_[il:iu + 1])]
else:
    yM = yN - 0.035; yU, yL = yM + 0.006, yM - 0.008
print(f"  입술: 윗입술 {yU:.3f}, 입술선 {yM:.3f}, 아랫입술 {yL:.3f}")
LIP = float(opt("--입술", "0.0"))
EYEIN = float(opt("--눈모으기", "0"))
_eh = HP[(HP[:, 1] > yN + 0.015) & (HP[:, 1] < yN + 0.06) & (HP[:, 2] > nose[2] - 0.05) & (np.abs(HP[:, 0]) > 0.02) & (np.abs(HP[:, 0]) < 0.05)]
EYEY = float(opt("--눈높이", str(yN + 0.032))); EYEX = float(opt("--눈x", "0.031"))
print(f"  코끝 높이 {yN:.3f}, 턱 끝 {yC:.3f} (코~턱 {L * 100:.1f}cm)")
def warp(P):
    P = P.copy(); y, x, z = P[:, 1], P[:, 0], P[:, 2]
    t = (yN - y) / L                                                               # 0 = 코끝, 1 = 턱 끝
    wz = np.clip((z + 0.03) / 0.06, 0, 1)                                          # 얼굴 앞쪽만 (뒤통수·목 뒤는 그대로)
    wy = np.where(t < 0, 0.0, np.where(t <= 1, 1.0, np.clip(1 - (yC - y) / FADE, 0, 1)))   # 코끝 위는 그대로, 턱 아래 5cm 동안 풀림
    wx = np.clip(1 - (np.abs(x) - 0.08) / 0.04, 0, 1)                              # 얼굴 폭 밖(귀 뒤)은 그대로
    w = wz * wy * wx
    dy = SH * L * np.clip(t, 0, 1) * w                                             # 위로 당김 (턱일수록 많이)
    bump = np.clip(t, 0, 1) * (1 - np.clip(t, 0, 1)) * 4                          # 턱선 가운데에서 가장 넓게
    P[:, 0] = x * (1 + RD * bump * w)
    cw = np.clip(1 - np.hypot(x / 0.03, (y - yC) / 0.025), 0, 1) * wz              # 턱 끝 둘레
    P[:, 2] = z - CH * np.clip(z - (zC - 0.015), 0, None) * cw
    P[:, 1] = y + dy
    if EYEIN > 0:                                                                  # 눈 모으기: 두 눈(눈알·눈꺼풀·눈 둘레 살) 을 가운데로 (격자 분석: 눈 사이가 눈 하나 폭보다 넓었음)
        for ex_ in (EYEX, -EYEX):
            r_ = np.sqrt(((x - ex_) / 0.026) ** 2 + ((y - EYEY) / 0.02) ** 2); ew = np.clip(1 - r_, 0, 1) ** 1.2 * wz
            P[:, 0] -= np.sign(ex_) * EYEIN * ew
    if LIP > 0:                                                                    # 입술 도톰하게: 아랫입술은 앞·아래로, 윗입술은 앞·위로 조금 (입술선 둘레 타원 안)
        lw = np.clip(1 - np.hypot(x / 0.028, (y - yM) / np.where(y < yM, 0.016, 0.011)), 0, 1) ** 1.5 * wz
        low_ = y < yM
        P[:, 2] += LIP * lw * np.where(low_, 0.0028, 0.0016)
        P[:, 1] += LIP * lw * np.where(low_, -0.0016, 0.0009) * np.clip(np.abs(y - yM) / 0.004, 0, 1)
    return P
moved = 0
for p in prims:
    acc = p["attributes"]["POSITION"]; P0 = get(j, v, acc).astype(float); P1 = warp(P0); moved += int((np.abs(P1 - P0).sum(1) > 1e-6).sum())
    p["attributes"]["POSITION"] = add(j, v, P1.astype(np.float32), 5126, "VEC3", 34962, True)
print(f"  얼굴 다듬기: 점 {moved}개 옮김 (짧게 {SH}, 둥글게 {RD}, 턱끝 {CH})")
# ② 눈동자 색
UV = get(j, v, ph["attributes"]["TEXCOORD_0"]).astype(float); I = get(j, v, ph["indices"]).reshape(-1, 3); HPn = get(j, v, ph["attributes"]["POSITION"]).astype(float)
mat = j["materials"][ph["material"]]; im = j["images"][j["textures"][mat["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]
T = np.asarray(Image.open(io.BytesIO(v[im["bufferView"]])).convert("RGB")).astype(np.float32) / 255; H, W = T.shape[:2]
fid = Image.new("I", (W, H), 0); dr = ImageDraw.Draw(fid)
for k, t in enumerate(I): dr.polygon([(UV[q, 0] * W, UV[q, 1] * H) for q in t], fill=k + 1)
fid = np.asarray(fid).astype(np.int64) - 1; has = fid >= 0; C = HPn[I].mean(1)[np.where(has, fid, 0)]
hsv = cv2.cvtColor((T * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32); hh, ss = hsv[..., 0] * 2, hsv[..., 1] / 255
eye_y = yN + 0.03
iris = has & (hh >= 180) & (hh <= 250) & (ss > 0.12) & (np.abs(C[..., 1] - eye_y) < 0.03) & (np.abs(C[..., 0]) < 0.06)
if not iris.any():                                                                 # 눈알이 따로 그린 그림(눈만의 UV)일 때: 얼굴 자리와 상관없이 파란 화소
    iris = (hh >= 180) & (hh <= 250) & (ss > 0.2)
lum = T.mean(2, keepdims=True); med = float(np.median(lum[iris])) if iris.any() else 0.5
T[iris] = np.clip(EYE[None, :] * np.clip(lum[iris] / med, 0.3, 2.0), 0, 1)
if LIP > 0:                                                                        # 입술 색: 살구빛 분홍 (윗입술은 조금 짙게), 결은 살림
    near = has & (np.abs(C[..., 0]) < 0.03) & (C[..., 1] > yL - 0.012) & (C[..., 1] < yU + 0.008)
    rr_, gg_ = T[..., 0], T[..., 1]; red_ = rr_ - gg_
    thr = float(np.median(red_[near])) if near.any() else 0.1
    lipm = near & (red_ > thr + 0.015)
    lipm = cv2.morphologyEx(lipm.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool)
    soft = cv2.GaussianBlur(lipm.astype(np.float32), (0, 0), 2.0)[..., None]
    up_ = (C[..., 1] > yM)[..., None]
    tgt = np.where(up_, np.array([200, 128, 118]) / 255, np.array([222, 156, 146]) / 255)
    lm = float(np.median(lum[lipm])) if lipm.any() else 0.5
    newc = np.clip(tgt * np.clip(lum / lm, 0.5, 1.5), 0, 1)
    T = T * (1 - soft * 0.75) + newc * soft * 0.75
    print(f"  입술 색: {int(lipm.sum())}화소")
buf = io.BytesIO(); Image.fromarray((T * 255).astype(np.uint8)).save(buf, "PNG")
v.append(buf.getvalue()); j["bufferViews"].append({"buffer": 0, "byteLength": len(v[-1])}); im["bufferView"] = len(j["bufferViews"]) - 1; im["mimeType"] = "image/png"
print(f"  눈동자: {int(iris.sum())}화소를 {np.round(EYE * 255)} 으로")
save(j, v, dst); print("저장", dst)
