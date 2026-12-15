"""샘플 겹침 ② : 정면·옆 샘플 선 그림(시트 한 장)을 모델 정면·옆 그림 위에 빨간 선으로 겹침 — 정수리~턱 길이를 같게 (사용자 2026-12-15 '샘플을 모델과 겹쳐서 체크해봐')
   샘플 자리(시트 그림 픽셀): 정면 얼굴 가운데 x(두 눈 안쪽 끝 사이)·정수리 y·턱 y, 옆 코끝 x,y — 옆모습은 같은 배율로 정수리 높이·코끝을 맞춤
   사용: .supertonic_venv/bin/python 실사3D/샘플겹침.py <시트.png> <찍은 폴더> <결과.jpg> --정면 292,26,655 --옆코끝 625,441
   찍은 폴더 = 실사3D/샘플겹침_찍기.py 결과(front.png·side.png·geo.json), 턱은 front.png 얼굴 점(.lm.npy 152번, 점찾기.py)"""
import sys, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
a = sys.argv[1:]; sheet, d, out = a[0], a[1], a[2]
def opt(k): return [float(x) for x in a[a.index(k) + 1].split(",")]
fx, fcr, fch = opt("--정면"); tx, ty = opt("--옆코끝")
G = json.load(open(d + "/geo.json")); P = np.load(d + "/front.png.lm.npy")
S = np.array(Image.open(sheet).convert("L")).astype(np.float32)
mcr = G["crown_front"]; mch = P[152][1]; s = (mch - mcr[1]) / (fch - fcr)          # 샘플 1픽셀 = 모델 그림 s 픽셀
F = ImageFont.truetype("/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf", 30)
def overlay(img, ox, oy, x0, x1):
    """샘플 점 (x,y) → 모델 그림 (ox + s*x, oy + s*y). 진한 선만 빨갛게, 샘플 가로 x0~x1 칸(그 모습)만"""
    m = Image.open(img).convert("RGB"); W, H = m.size
    S2 = np.full_like(S, 255); S2[:, int(x0):int(x1)] = S[:, int(x0):int(x1)]
    sh = Image.fromarray(S2.astype(np.uint8)).resize((round(S.shape[1] * s), round(S.shape[0] * s)), Image.LANCZOS)
    lay = Image.new("L", (W, H), 255); lay.paste(sh, (round(ox), round(oy)))
    L = np.array(lay).astype(np.float32); al = np.clip((170 - L) / 120, 0, 1)[..., None]
    M = np.array(m).astype(np.float32); M = M * (1 - al) + np.array([230, 20, 40]) * al
    return Image.fromarray(M.astype(np.uint8))
mcx = (P[133][0] + P[362][0]) / 2                                   # 모델 얼굴 가운데(두 눈 안쪽 끝 사이) — 샘플 정면 x 와 맞춤
fr = overlay(d + "/front.png", mcx - s * fx, mcr[1] - s * fcr, 0, tx - 60)
# 옆: 정수리 높이 같게 → 세로 자리, 코끝 → 가로 자리
sd = overlay(d + "/side.png", G["tip_side"][0] - s * tx, G["crown_side"][1] - s * fcr, tx - 60, tx + 2 * (tx - fx))
W = fr.width; o = Image.new("RGB", (W * 2, W + 50), (30, 30, 34)); o.paste(fr, (0, 50)); o.paste(sd, (W, 50)); dr = ImageDraw.Draw(o)
dr.text((W // 2, 25), "정면 (빨간 선 = 샘플)", font=F, fill="white", anchor="mm"); dr.text((W + W // 2, 25), "옆모습", font=F, fill="white", anchor="mm")
o.save(out, quality=90); print("겹침", out, "배율", round(s, 3))
