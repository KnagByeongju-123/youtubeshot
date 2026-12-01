"""GLB 인물(여자아나운서4)의 입술 경계를 또렷하게 (사용자 2026-12-01 첨부 사진: 살구빛 분홍 입술, 윤곽(경계)이 보이고 아랫입술이 도톰)
  겉면 그림이 여러 조각(UV 섬)이라 그림에서 바로 못 그림 → 입 둘레 면을 그림 위에 깔아 화소마다 3D 자리(x, 높이)를 구하고, 그 자리로 입술 모양을 정해 칠함
  · 입술선: 원래 그림에서 입 둘레 가로칸마다 가장 붉은 높이 (매끈하게)
  · 윗입술: 입술선 위 --윗 (가운데 큐피드 활 모양으로 살짝 들어감), 아랫입술: 아래 --아랫 (도톰하게)
  · 입술 안 = 윗입술 --윗색·아랫입술 --아랫색 (원래 밝고 어두움은 살림), 경계는 0.6mm 로 또렷하게, 윗입술 경계 바로 위는 살짝 밝게(입술산 테),
    입술선은 가늘고 짙게, 아랫입술 가운데 은은한 윤기
사용: python 애니3D/glb_입술경계.py <입력.glb> <출력.glb> [--코 0.755] [--폭 0.029] [--윗 0.0085] [--아랫 0.011] [--윗색 192,118,110] [--아랫색 214,146,136] [--확인 그림.png]
"""
import sys, os, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
from PIL import Image

a = sys.argv[1:]; src, dst = a[0], a[1]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
WM, HU, HL = float(opt("--폭", "0.029")), float(opt("--윗", "0.0085")), float(opt("--아랫", "0.011"))
CU = np.array([float(x) for x in opt("--윗색", "178,100,96").split(",")]) / 255; CL = np.array([float(x) for x in opt("--아랫색", "198,122,116").split(",")]) / 255
j, v = load(src); p = j["meshes"][0]["primitives"][0]
P = get(j, v, p["attributes"]["POSITION"]).astype(float); UV = get(j, v, p["attributes"]["TEXCOORD_0"]).astype(float); I = get(j, v, p["indices"]).reshape(-1, 3)
m = j["materials"][p["material"]]; im = j["images"][j["textures"][m["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]
T = np.asarray(Image.open(io.BytesIO(v[im["bufferView"]])).convert("RGB")).astype(np.float32) / 255; H, W = T.shape[:2]
hd = P[P[:, 1] > P[:, 1].max() - 0.35]; fr = hd[np.abs(hd[:, 0]) < 0.006]
nose = fr[np.argmax(fr[:, 2])]; yN = float(opt("--코", str(nose[1]))); zF = nose[2]
C = P[I].mean(1); sel = np.where((np.abs(C[:, 0]) < WM + 0.012) & (C[:, 1] > yN - 0.075) & (C[:, 1] < yN - 0.012) & (C[:, 2] > zF - 0.06))[0]
# 화소마다 3D 자리: 고른 면을 그림 위에 깔아 무게중심 좌표로
X3 = np.full((H, W), np.nan, np.float32); Y3 = np.full((H, W), np.nan, np.float32)
for f in sel:
    t = I[f]; uv = UV[t] * [W, H]; x0, y0 = np.floor(uv.min(0)).astype(int); x1, y1 = np.ceil(uv.max(0)).astype(int)
    x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, W - 1), min(y1, H - 1)
    if x1 < x0 or y1 < y0: continue
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
    (ax, ay), (bx, by), (cx, cy) = uv; den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(den) < 1e-9: continue
    l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den; l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den; l3 = 1 - l1 - l2
    ins = (l1 >= -0.01) & (l2 >= -0.01) & (l3 >= -0.01)
    if not ins.any(): continue
    X3[y0:y1 + 1, x0:x1 + 1][ins] = (l1 * P[t[0], 0] + l2 * P[t[1], 0] + l3 * P[t[2], 0])[ins]
    Y3[y0:y1 + 1, x0:x1 + 1][ins] = (l1 * P[t[0], 1] + l2 * P[t[1], 1] + l3 * P[t[2], 1])[ins]
ok = ~np.isnan(X3)
# 입술선: 가로칸마다 가장 붉은 높이
red = T[..., 0] - T[..., 1]
xb = np.linspace(-WM, WM, 15); ym = []
for x_ in xb:
    mm = ok & (np.abs(X3 - x_) < 0.003) & (Y3 > yN - 0.05) & (Y3 < yN - 0.02)
    ym.append(float(np.average(Y3[mm], weights=np.clip(red[mm] - np.percentile(red[mm], 70), 0, None) + 1e-6)) if mm.sum() > 20 else np.nan)
ym = np.array(ym); good = ~np.isnan(ym); ym = np.interp(xb, xb[good], ym[good]); ym = np.convolve(np.r_[ym[:2], ym, ym[-2:]], np.ones(5) / 5, "valid")
c2 = np.polyfit(xb, ym, 2)
print(f"  코끝 {yN:.4f}, 입술선 가운데 {np.polyval(c2, 0):.4f} (입 폭 {WM * 200:.1f}cm)")
xx = np.where(ok, X3, 0.0); yy = np.where(ok, Y3, 0.0); yline = np.polyval(c2, xx)
q = np.clip(1 - (xx / WM) ** 2, 0, 1)
bow = 1 - 0.28 * np.exp(-(xx / 0.005) ** 2) + 0.1 * np.exp(-((np.abs(xx) - 0.009) / 0.004) ** 2)   # 큐피드 활: 가운데 살짝 들어가고 양옆 입술산
yu = yline + HU * q ** 0.55 * bow; yl = yline - HL * q ** 0.5
E = 0.0006
def sstep(e0, e1, x): t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
inU = ok & (yy >= yline); inL = ok & (yy < yline)
mU = sstep(yu + E, yu - E, yy) * inU; mL = sstep(yl - E, yl + E, yy) * inL; mask = np.clip(mU + mL, 0, 1)
lum = T.mean(2); lm = float(np.median(lum[mask > 0.5])) if (mask > 0.5).any() else 0.5; sh = np.clip(lum / lm, 0.6, 1.35)[..., None]
tgt = np.where((yy >= yline)[..., None], CU[None, None, :], CL[None, None, :]) * sh
# 아랫입술 가운데 은은한 윤기
gl = np.exp(-((xx / 0.012) ** 2 + ((yy - (yline - HL * 0.45)) / 0.003) ** 2)) * inL
tgt = tgt * (1 + 0.18 * gl[..., None])
FILL = float(opt("--채움", "1.0")); EDGE = float(opt("--경계선", "0"))              # 채움 0 = 원래 입술 색 그대로, 경계선 = 윗·아랫입술 윤곽에 옅은 선 (사용자 '경계를 약하게 선으로')
T2 = T * (1 - mask[..., None] * FILL) + tgt * mask[..., None] * FILL
if EDGE > 0:
    eu = np.exp(-((yy - yu) / 0.0007) ** 2) * inU * np.clip(q * 3, 0, 1); el_ = np.exp(-((yy - yl) / 0.0008) ** 2) * inL * np.clip(q * 3, 0, 1)
    eg = np.clip(eu + el_ * 0.85, 0, 1)[..., None] * ok[..., None]
    T2 = T2 * (1 - eg * EDGE * np.array([0.55, 0.75, 0.75]))
# 윗입술 경계 바로 위 살짝 밝게(입술산 테), 입술선 짙게
rim = ok & (yy > yu) & (yy < yu + 0.0012) & (q > 0.05); T2[rim] = np.clip(T2[rim] * (1 + 0.06 * max(FILL, EDGE)), 0, 1)
lw_ = np.exp(-((yy - yline) / 0.0009) ** 2) * np.clip(q * 4, 0, 1) * ok        # 입술선: 가늘고 부드럽게 (딱 끊으면 그림 칸이 커서 톱니처럼 보였음)
T2 = T2 * (1 - lw_[..., None] * np.array([0.3, 0.38, 0.38]) * float(opt("--입술선", "1.0"))); ln = lw_ > 0.5
buf = io.BytesIO(); Image.fromarray((np.clip(T2, 0, 1) * 255).astype(np.uint8)).save(buf, "PNG")
v.append(buf.getvalue()); j["bufferViews"].append({"buffer": 0, "byteLength": len(v[-1])}); im["bufferView"] = len(j["bufferViews"]) - 1; im["mimeType"] = "image/png"
print(f"  입술 칠: {int((mask > 0.5).sum())}화소, 입술선 {int(ln.sum())}화소")
save(j, v, dst); print("저장", dst)
