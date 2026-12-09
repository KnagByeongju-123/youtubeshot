"""바이올린·첼로 이중주 영상(바이올린합주/합주_합성.py 를 고침): 이중주샷.py 가 찍은 두 사람(A_NNNN.png·B_NNNN.png)을 무대 사진 위에 얹어 한 장씩 완성 (블렌더 없이)
   사용: .supertonic_venv/bin/python 실사3D/현악이중주/이중주_합성.py <폴더> <시작장> <끝장>   → <폴더>/장/NNNN.png
         .supertonic_venv/bin/python 실사3D/현악이중주/이중주_합성.py 검사      → 컷마다 배경이 사진 밖으로 나가지 않는지·누가 보이는지"""
import sys, os, math
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); K = {"__file__": os.path.join(HERE, "이중주카메라.py")}; exec(open(K["__file__"], encoding="utf-8").read(), K)
W, H, FPS, NF = K["W"], K["H"], K["FPS"], K["NF"]; PH = Image.open(K["PHOTO"]).convert("RGB")
def inside(C):
    c = K["bg_coeffs"](C); worst = 0
    for x, y in ((0, 0), (W, 0), (0, H), (W, H)):
        d = c[6] * x + c[7] * y + 1; X, Y = (c[0] * x + c[1] * y + c[2]) / d, (c[3] * x + c[4] * y + c[5]) / d
        worst = max(worst, -X, -Y, X - PH.size[0], Y - PH.size[1])
    return worst
if sys.argv[1] == "검사":
    t0 = 0.0
    for i, c in enumerate(K["CUTS"]):
        w = max(inside(K["cam"](t0 + (c["끝"] - t0) * u)) for u in (0, 0.25, 0.5, 0.75, 0.999)); Cm = K["cam"]((t0 + c["끝"]) / 2)
        print(f"컷{i + 1:2d} {t0:6.2f}~{c['끝']:6.2f}초 장 {round(t0 * FPS):4d}~ {c['종류']} 보임:{''.join(p for p in "AB" if K['visible'](Cm, p))} 사진밖 {w:6.0f}px {'★밖' if w > 0 else ''} {c['설명']}"); t0 = c["끝"]
    sys.exit(0)
OUT = sys.argv[1]; os.makedirs(OUT + "/장", exist_ok=True)
yy, xx = np.mgrid[0:H, 0:W]; VIG = 1.0 - 0.28 * np.clip(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2 - 0.35, 0, None)[..., None]
for f in range(int(sys.argv[2]), int(sys.argv[3]) + 1):
    t = f / FPS; C = K["cam"](t)
    bg = PH.transform((W, H), Image.PERSPECTIVE, K["bg_coeffs"](C), Image.BICUBIC)
    if C["흐림"] > 0.3: bg = bg.filter(ImageFilter.GaussianBlur(C["흐림"]))
    order = sorted("AB", key=lambda p: -np.linalg.norm(C["pos"] - np.array(K["PEOPLE"][p]["자리"])))        # 먼 사람부터
    sh = Image.new("L", (W, H), 0); d = ImageDraw.Draw(sh)                    # 발밑 그림자(바닥에 누운 둥근 그림자)
    for p in order:
        P = K["PEOPLE"][p]; pts = [K["project"](C, np.array(P["자리"]) + np.array([P["그림자크기"][0] * math.cos(a), P["그림자크기"][1] * math.sin(a) - 0.1, 0])) for a in np.linspace(0, 6.283, 24)]
        if all(pts): d.polygon([(q[0], q[1]) for q in pts], fill=int(255 * P["그림자"]))
    f_px = C["lens"] / K["SENSOR"] * W
    sh = sh.filter(ImageFilter.GaussianBlur(max(2.0, 0.10 * f_px / 6.9)))
    bg = Image.composite(Image.new("RGB", (W, H), (8, 5, 4)), bg, sh)
    for p in order:
        fp = f"{OUT}/{p}_{f:04d}.png"
        if os.path.exists(fp): im = Image.open(fp).convert("RGBA"); bg.paste(im, (0, 0), im)
        elif K["visible"](C, p): print("★ 없음", fp)
    arr = np.asarray(bg, np.float32) * VIG
    fade = min(1.0, (f + 1) / 14.0, (NF - f) / 40.0); arr = arr * fade
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(f"{OUT}/장/{f:04d}.png")
print("합성 끝", sys.argv[2], sys.argv[3])
