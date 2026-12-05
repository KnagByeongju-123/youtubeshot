# -*- coding: utf-8 -*-
"""연주 영상 화면 오른쪽에 곡 느낌에 맞는 짧은 글귀(노랫말처럼)를 넣음 (사용자 2026-12-05 '연주곡에 맞는 작사나 느낌을 우측에 넣는 것도')

사용: .supertonic_venv/bin/python 실사3D/우측글귀.py <프레임폴더> <글귀.json> <결과폴더> [--fps 24] [--코드표 곡.json]
  글귀.json = {"글귀": [{"마디": [시작, 끝], "줄": ["첫 줄", "둘째 줄"]}, …]}  (마디는 코드표 기준, 없으면 "초": [시작, 끝])
  프레임 f0123.png → 123번째 장(24fps)의 시간에 맞는 글귀를 0.8초 동안 천천히 나타났다 사라지게 얹음
글씨: 나눔명조, 따뜻한 크림색, 얇은 그림자, 왼쪽에 가는 금빛 세로줄 — 인물(가운데)을 가리지 않게 화면 오른쪽 1/4 에
"""
import sys, os, json, glob, re
from PIL import Image, ImageDraw, ImageFont, ImageFilter

a = sys.argv[1:]
src, lyr, out = a[0], a[1], a[2]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
FPS = float(opt("--fps", "24"))
FONT = opt("--글꼴", "/usr/share/fonts/truetype/nanum/NanumMyeongjo.ttf")
L = json.load(open(lyr, encoding="utf-8"))["글귀"]
if "--코드표" in a:
    cd = json.load(open(opt("--코드표", ""), encoding="utf-8"))["코드"]; bar = cd[1]["시작초"] - cd[0]["시작초"]
    for e in L:
        if "마디" in e: e["초"] = [e["마디"][0] * bar, e["마디"][1] * bar]
FADE = float(opt("--나타남", "0.8"))
os.makedirs(out, exist_ok=True)


def alpha_at(t, e):
    s, f = e["초"]
    if t < s or t > f: return 0.0
    return max(0.0, min(1.0, (t - s) / FADE, (f - t) / FADE))


def draw(im, lines, al):
    W, H = im.size; k = H / 1080.0
    fs = int(float(opt("--크기", "52")) * k); f = ImageFont.truetype(FONT, fs)
    gap = int(fs * 0.62); bar_x_k = 28; x0 = int(W * float(opt("--가로", "0.745"))); hs = [f.getbbox(s)[3] for s in lines]
    th = sum(hs) + gap * (len(lines) - 1); y0 = int(H * float(opt("--세로", "0.30"))) - th // 2
    tw = max(f.getbbox(s_)[2] for s_ in lines); pad = int(70 * k)
    x0 = min(x0, W - tw - int(60 * k))                 # 긴 줄도 화면 오른쪽 끝에 잘리지 않게
    bar_x = x0 - int(28 * k)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d, ds = ImageDraw.Draw(lay), ImageDraw.Draw(sh)
    # 글씨 뒤 은은한 어둠 (밝은 차양·불빛 위에서도 읽히게): 글귀 둘레를 크게 흐린 검은 타원
    ds.ellipse([bar_x - pad, y0 - pad, x0 + tw + pad, y0 + th + pad], fill=(0, 0, 0, int(float(opt("--어둠", "190")) * al)))
    d.line([(bar_x, y0 - int(10 * k)), (bar_x, y0 + th + int(14 * k))], fill=(214, 178, 112, int(200 * al)), width=max(2, int(3 * k)))
    y = y0
    for s, h in zip(lines, hs):
        ds.text((x0 + int(2 * k), y + int(3 * k)), s, font=f, fill=(0, 0, 0, int(190 * al)))
        d.text((x0, y), s, font=f, fill=(250, 238, 214, int(255 * al)),
               stroke_width=max(1, int(1.5 * k)), stroke_fill=(30, 20, 12, int(150 * al)))   # 밝은 차양 위에서도 글자 테두리가 보이게
        y += h + gap
    sh = sh.filter(ImageFilter.GaussianBlur(float(opt("--흐림", "40")) * k))
    return Image.alpha_composite(Image.alpha_composite(im.convert("RGBA"), sh), lay)


for p in sorted(glob.glob(os.path.join(src, "f*.png"))):
    n = int(re.findall(r"\d+", os.path.basename(p))[-1]); t = n / FPS
    im = Image.open(p).convert("RGBA")
    for e in L:
        al = 1.0 if "--모두보임" in a else alpha_at(t, e)
        if al > 0.001: im = draw(im, e["줄"], al)
    im.convert("RGB").save(os.path.join(out, os.path.basename(p)))
print("글귀 얹음 →", out)
