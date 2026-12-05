# -*- coding: utf-8 -*-
"""연주 영상에 곡 느낌에 맞는 짧은 가사(글귀)를 화면의 빈 곳에 넣음
(사용자 2026-12-05 '연주곡에 맞는 작사나 느낌을 넣는 것도', '글자는 바른펜으로, 위치는 빈 공간에 알아서')

사용: .supertonic_venv/bin/python 실사3D/가사넣기.py <프레임폴더> <가사.json> <결과폴더> [--fps 24] [--코드표 곡.json]
  가사.json = {"글귀": [{"마디": [시작, 끝], "줄": ["첫 줄", "둘째 줄"]}, …]}  (마디는 코드표 기준, 없으면 "초": [시작, 끝])
  프레임 f0123.png → 123번째 장(24fps)의 시간에 맞는 가사를 0.8초 동안 천천히 나타났다 사라지게 얹음
글씨: 나눔바른펜(기본, --글꼴 로 바꿈), 따뜻한 크림색, 얇은 테두리, 옆에 가는 금빛 세로줄, 뒤에 은은한 어둠
자리(기본 --자리 자동): 화면 좌우 위·가운데·아래 후보 중 가장 비어 있는 곳(무늬·윤곽이 적고 어두운 곳)을 고름.
  가운데(인물 자리)는 피하고, 같은 컷 안에서는 자리가 바뀌지 않음(장면이 크게 바뀔 때만 다시 고름).
  --자리 고정 이면 예전처럼 --가로 0.745 --세로 0.30 자리에.
"""
import sys, os, json, glob, re
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageStat

a = sys.argv[1:]
src, lyr, out = a[0], a[1], a[2]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
FPS = float(opt("--fps", "24"))
FONT = opt("--글꼴", "/usr/share/fonts/truetype/nanum/NanumBarunpenR.ttf")
AUTO = opt("--자리", "자동") == "자동"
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


def measure(W, H, lines):
    k = H / 1080.0
    fs = int(float(opt("--크기", "52")) * k); f = ImageFont.truetype(FONT, fs)
    gap = int(fs * 0.62); hs = [f.getbbox(s)[3] for s in lines]
    th = sum(hs) + gap * (len(lines) - 1); tw = max(f.getbbox(s_)[2] for s_ in lines)
    return k, f, gap, hs, th, tw


def candidates(W, H, tw, th, k):
    m = int(80 * k)
    xs = [("오른쪽", W - tw - m), ("왼쪽", m + int(28 * k))]
    ys = [0.20, 0.32, 0.50, 0.68, 0.80]
    return [(nm, x, int(H * y) - th // 2) for nm, x in xs for y in ys]


def emptiness(im, box):
    """작을수록 빈 곳: 윤곽(무늬) 많음 + 밝음 + 인물 자리(가운데) 겹침"""
    W, H = im.size; s = 960.0 / W
    sm = im.convert("L").resize((960, int(H * s)))
    x0, y0, x1, y1 = [int(v * s) for v in box]
    x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(sm.width, x1), min(sm.height, y1)
    if x1 - x0 < 4 or y1 - y0 < 4: return 1e9
    r = sm.crop((x0, y0, x1, y1))
    er = r.filter(ImageFilter.FIND_EDGES)
    edge = ImageStat.Stat(er).mean[0]
    # 칸(4×2)마다 윤곽을 재서 가장 복잡한 칸도 봄 — 기타 머리처럼 상자 한쪽에만 걸친 물건을 피하려고
    cw, ch = er.width // 4, er.height // 2
    cell = max(ImageStat.Stat(er.crop((i * cw, j * ch, (i + 1) * cw, (j + 1) * ch))).mean[0] for i in range(4) for j in range(2))
    bright = ImageStat.Stat(r).mean[0]
    cx0, cx1 = 0.33 * sm.width, 0.67 * sm.width               # 인물(가운데)
    ov = max(0, min(x1, cx1) - max(x0, cx0)) / (x1 - x0)
    return edge * 1.5 + cell * 1.0 + bright * 0.25 + ov * 120


_state = {"key": None, "prev": None, "pos": None}


def pick(im, lines, key):
    W, H = im.size
    k, f, gap, hs, th, tw = measure(W, H, lines)
    if not AUTO:
        x0 = min(int(W * float(opt("--가로", "0.745"))), W - tw - int(60 * k))
        return x0, int(H * float(opt("--세로", "0.30"))) - th // 2
    small = im.convert("L").resize((96, 54))
    cut = True
    if _state["prev"] is not None and _state["key"] == key:
        diff = ImageStat.Stat(ImageChops.difference(small, _state["prev"])).mean[0]
        cut = diff > float(opt("--컷기준", "18"))
    _state["prev"] = small
    if cut or _state["pos"] is None:
        pad = int(40 * k)
        best = min(candidates(W, H, tw, th, k),
                   key=lambda c: emptiness(im, (c[1] - pad, c[2] - pad, c[1] + tw + pad, c[2] + th + pad)))
        _state["pos"] = (best[1], best[2]); _state["key"] = key
    return _state["pos"]


def draw(im, lines, al, pos):
    W, H = im.size
    k, f, gap, hs, th, tw = measure(W, H, lines)
    x0, y0 = pos
    left = x0 < W / 2
    bar_x = x0 - int(28 * k)
    pad = int(70 * k)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d, ds = ImageDraw.Draw(lay), ImageDraw.Draw(sh)
    # 글씨 뒤 은은한 어둠 (밝은 차양·불빛 위에서도 읽히게): 글귀 둘레를 크게 흐린 검은 타원
    ds.ellipse([bar_x - pad, y0 - pad, x0 + tw + pad, y0 + th + pad], fill=(0, 0, 0, int(float(opt("--어둠", "255")) * al)))
    d.line([(bar_x, y0 - int(10 * k)), (bar_x, y0 + th + int(14 * k))], fill=(214, 178, 112, int(200 * al)), width=max(2, int(3 * k)))
    y = y0
    for s, h in zip(lines, hs):
        ds.text((x0 + int(2 * k), y + int(3 * k)), s, font=f, fill=(0, 0, 0, int(190 * al)))
        d.text((x0, y), s, font=f, fill=(250, 238, 214, int(255 * al)),
               stroke_width=max(1, int(1.5 * k)), stroke_fill=(30, 20, 12, int(150 * al)))   # 밝은 곳에서도 글자 테두리가 보이게
        y += h + gap
    sh = sh.filter(ImageFilter.GaussianBlur(float(opt("--흐림", "28")) * k))
    return Image.alpha_composite(Image.alpha_composite(im.convert("RGBA"), sh), lay)


for p in sorted(glob.glob(os.path.join(src, "f*.png"))):
    n = int(re.findall(r"\d+", os.path.basename(p))[-1]); t = n / FPS
    im = Image.open(p).convert("RGBA")
    base = im
    for i, e in enumerate(L):
        al = 1.0 if "--모두보임" in a else alpha_at(t, e)
        if al > 0.001: im = draw(im, e["줄"], al, pick(base, e["줄"], i))
    im.convert("RGB").save(os.path.join(out, os.path.basename(p)))
print("가사 얹음 →", out)
