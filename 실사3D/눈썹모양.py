"""눈썹 크기·모양 바꾸기 (사용자 2026-12-11 '모델만들기에서 눈썹관련 수정가능부분 보완 사이즈 형태변형도 가능하게')
   모델 편집기(index.html 의 browDeform)와 똑같은 셈 — 둘을 고치면 같이 고침.
   좌표는 편집기 꼴(X 오른쪽, Y 위, Z 얼굴 앞). 블렌더 점은 (x, z, -y) 로 바꿔 넣음.
   값(−1~1, 0 = 그대로): 크기·길이·두께·굵기변화(+ 앞머리 굵고 꼬리 가늘게)·높이·간격(+ 벌어짐)·각도(+ 꼬리 올라감)·아치(+ 둥글게 솟음)·꼬리(+ 꼬리 끝 올림)
   진하기(−1~1, 불투명도 ×2^값)·색(#rrggbb) 은 재질 — 얼굴형_바꾸기.py 가 맡음"""
import numpy as np

DEF_COLOR = "#574537"   # 편집기 처음 눈썹색 = 3D 모델 눈썹 그대로


def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [max(1e-3, x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c]


KEYS = ("크기", "길이", "두께", "굵기변화", "높이", "간격", "각도", "아치", "꼬리")


def parse(txt):
    """'크기=0.2,아치=0.5,색=#3a2a20,진하기=0.3' → dict"""
    v = {}
    for it in (txt or "").split(","):
        if "=" not in it: continue
        k, x = it.split("=", 1); k = k.strip(); x = x.strip()
        if k == "색": v[k] = x
        else:
            try: v[k] = max(-1.0, min(1.0, float(x)))
            except ValueError: pass
    return v


def _feat(ax, y):
    return np.stack([np.ones_like(ax), ax, ax * ax, ax ** 3, y, y * y, ax * y], 1)


def skin_fit(P, skin):
    """눈썹 둘레 이마 살갗을 Z = f(|X|, Y) 로 맞춤 — 눈썹을 옮겨도 살갗에서 뜨거나 묻히지 않게"""
    ax = np.abs(P[:, 0]); y0, y1 = P[:, 1].min(), P[:, 1].max()
    sa = np.abs(skin[:, 0])
    m = (sa > ax.min() - 0.012) & (sa < ax.max() + 0.03) & (skin[:, 1] > y0 - 0.02) & (skin[:, 1] < y1 + 0.025) & (skin[:, 2] > P[:, 2].min() - 0.035)
    S = skin[m]; c, *_ = np.linalg.lstsq(_feat(np.abs(S[:, 0]), S[:, 1]), S[:, 2], rcond=None)
    return lambda a, y: _feat(a, y) @ c


def deform(P, skin, v):
    """P: 눈썹 점(n,3), skin: 몸 점(m,3) → 바뀐 눈썹 점"""
    g = lambda k: float(v.get(k, 0) or 0)
    if not any(abs(g(k)) > 1e-4 for k in KEYS): return P.copy()
    f = skin_fit(P, skin); Q = P.copy()
    for side in (1, -1):
        idx = np.where(P[:, 0] * side > 0)[0]
        if len(idx) < 3: continue
        X = np.abs(P[idx, 0]); Y = P[idx, 1]; Z = P[idx, 2]
        xin, xout = X.min(), X.max(); L = max(xout - xin, 1e-6); t = (X - xin) / L
        cy = np.polyfit(t, Y, 2); yc = np.polyval(cy, t); off = Y - yc; zo = Z - f(X, Y)
        xc = (xin + xout) / 2; ycm = np.polyval(cy, 0.5)
        k = 1 + 0.3 * g("크기")
        a1 = xc + (X - xc) * k; xin1 = xc + (xin - xc) * k
        a2 = xin1 + (a1 - xin1) * (1 + 0.35 * g("길이")) + 0.006 * g("간격")
        taper = np.maximum(0.2, 1 + 0.9 * g("굵기변화") * (0.5 - t))
        kt = k * (1 + 0.7 * g("두께")) * taper
        p = 0.62; bump = np.where(t < p, np.sin(np.pi / 2 * np.clip(t / p, 0, 1)), np.cos(np.pi / 2 * np.clip((t - p) / (1 - p), 0, 1)))
        dy = 0.006 * g("높이") + 0.006 * g("각도") * (t - 0.5) * 2 + 0.004 * g("아치") * bump + 0.004 * g("꼬리") * np.clip((t - 0.55) / 0.45, 0, 1) ** 2
        Y2 = ycm + (yc - ycm) * k + dy + off * kt
        Q[idx, 0] = side * a2; Q[idx, 1] = Y2; Q[idx, 2] = f(a2, Y2) + zo
    return Q


def text(v):
    """dict → '크기=0.2,…' (0 은 뺌, 색은 그대로)"""
    out = [f"{k}={round(float(v[k]), 2):g}" for k in KEYS + ("진하기",) if k in v and abs(float(v[k])) > 1e-4]
    if v.get("색"): out.append("색=" + v["색"])
    return ",".join(out)
