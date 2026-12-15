# -*- coding: utf-8 -*-
"""앞·옆 두 모습만 있는 머리 시트(마네킹 + 옷 위 머리) → 머리마다 [앞 | 옆 | 뒤(만든 것)] 흰 바탕 그림 + 그림머리_만들기 설정
(사용자 2026-12-15 '모델편집기에서 사용할수있는 머리모양을 만들어줘', 시트 실사3D/옷그림/머리6종_앞옆/시트원본.png)
   ① 머리만 떼기: 어두운 곳(밝기<105) 또는 색이 있는 곳(채도>22) = 머리, 보라 옷(파랑>빨강)은 뺌, 마네킹(회색)·배경은 흰색
      보라 머리처럼 옷과 색이 같으면 "옷시작" 줄 아래를 뺌
   ② 뒤 그림: 앞 그림 좌우를 뒤집고, 줄마다 머리 바깥 끝 사이(얼굴 구멍)를 머리로 메움(cv2.inpaint 로 둘레 머리색)
      포니테일처럼 뒤로 묶은 머리는 "뒤폭"(목덜미 아래 줄부터 가운데 폭 = 옆 그림의 꼬리 폭)
   실행: .supertonic_venv/bin/python -X utf8 실사3D/머리시트_앞옆정리.py 실사3D/옷그림/머리6종_앞옆/목록.json
   → 같은 폴더에 <이름>.png·<이름>.json → 그림머리_만들기.py -- <이름>.json"""
import sys, os, json
import numpy as np, scipy.ndimage as nd, cv2
from PIL import Image

LP = os.path.abspath(sys.argv[1]); BASE = os.path.dirname(LP); L = json.load(open(LP, encoding="utf8"))
A = np.asarray(Image.open(os.path.join(BASE, L["그림"])).convert("RGB")).astype(int)

def hair_mask(box, cut=None):
    x0, y0, x1, y1 = box; a = A[y0:y1, x0:x1]; R, G, B = a[..., 0], a[..., 1], a[..., 2]
    lum = a.mean(2); sat = a.max(2) - a.min(2)
    m = (lum < 105) | ((sat > 22) & (lum < 235))
    if cut is None: m &= ~((B > R + 4) & (B > G + 8))
    else: m[cut - y0:] &= ~(B > G)[cut - y0:]
    m = nd.binary_opening(m, iterations=1)
    lab, n = nd.label(m)
    if n:
        sz = nd.sum(m, lab, range(1, n + 1)); m = np.isin(lab, 1 + np.where(sz >= sz.max() * 0.02)[0])
    return nd.binary_closing(m, iterations=2), a.astype(np.uint8)

for h in L["머리"]:
    fm, fa = hair_mask(h["앞"], h.get("옷시작")); sm, sa = hair_mask(h["옆"], h.get("옷시작"))
    H = max(fm.shape[0], sm.shape[0])
    def clean(m, a):
        o = np.full((H, m.shape[1], 3), 255, np.uint8); o[:m.shape[0]][m] = a[m]; return o
    F, S = clean(fm, fa), clean(sm, sa)
    # 뒤: 앞을 좌우로 뒤집고 얼굴 구멍을 메움
    bm = fm[:, ::-1].copy(); ba = fa[:, ::-1].copy(); fill = np.zeros_like(bm)
    rows = np.where(bm.sum(1) > 3)[0]; top, bot = rows.min(), rows.max()
    neck = h.get("뒤폭")   # [시작줄(시트 y), 폭 px] — 그 아래는 가운데 폭만
    cx = None
    for y in range(top, bot + 1):
        xs = np.where(bm[y])[0]
        if len(xs) < 2: continue
        l, r = xs.min(), xs.max()
        if cx is None: cx = (l + r) / 2
        if neck and y + h["앞"][1] >= neck[0]:
            w = neck[1] / 2; l, r = int(cx - w), int(cx + w)
            bm[y] = False
        fill[y, l:r + 1] = True
    # 머리가 아닌 곳을 모두 메울 곳으로 줘야 검은 바탕을 끌어오지 않음 → 그중 메운 곳만 씀
    B_ = cv2.inpaint(ba.copy(), (~bm).astype(np.uint8) * 255, 15, cv2.INPAINT_TELEA)
    # 얼굴 구멍: 줄마다 왼쪽·오른쪽 머리띠 색을 늘여 채움(머리결·윤기가 이어짐 — inpaint 만 쓰면 안쪽 그늘색으로 뭉개짐)
    for y in range(top, bot + 1):
        xs = np.where(bm[y])[0]
        if len(xs) < 4: continue
        gaps = np.where(np.diff(xs) > 3)[0]
        if not len(gaps): continue
        g = gaps[np.argmax(np.diff(xs)[gaps])]; L_, R_ = xs[:g + 1], xs[g + 1:]
        hl, hr = xs[g] + 1, xs[g + 1]; mid = (hl + hr) / 2
        for x in range(hl, hr):
            if x < mid: B_[y, x] = ba[y, L_[int((x - hl) / max(1, mid - hl) * (len(L_) - 1))]]
            else: B_[y, x] = ba[y, R_[int((x - mid) / max(1, hr - mid) * (len(R_) - 1))]]
    if neck:   # 묶은 꼬리: 옆 그림 줄마다 맨 오른쪽 머리 덩어리(꼬리) 색을 가운데 폭에 늘여 붙임
        for y in range(top, bot + 1):
            if y + h["앞"][1] < neck[0] or y >= sm.shape[0]: continue
            xs = np.where(sm[y])[0]
            if len(xs) < 2: continue
            gaps = np.where(np.diff(xs) > 3)[0]; run = xs[gaps[-1] + 1:] if len(gaps) else xs
            if len(run) < 2: continue
            cols = np.linspace(run.min(), run.max(), fill[y].sum()).astype(int)
            B_[y, fill[y]] = sa[y, cols]
    Bk = np.full((H, bm.shape[1], 3), 255, np.uint8); Bk[:bm.shape[0]][fill | bm] = B_[fill | bm]
    out = np.concatenate([F, S, Bk], 1); Image.fromarray(out).save(os.path.join(BASE, h["이름"] + ".png"))
    wf, ws = F.shape[1], S.shape[1]
    cfg = {"그림": h["이름"] + ".png", "앞": [0, 0, wf, H], "옆": [wf, 0, wf + ws, H], "뒤": [wf + ws, 0, wf + ws + Bk.shape[1], H],
           "바탕머리": h["바탕머리"], "이름": h["이름"], "결과": "../../../output/옷만들기/머리6종_앞옆/" + h["이름"],
           "밝기한계": 235, "정수리깊이": 0.08, "고르게칸": h.get("고르게칸", 4), "메모": h["메모"]}
    cfg.update(h.get("더", {}))
    json.dump(cfg, open(os.path.join(BASE, h["이름"] + ".json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print("OK", h["이름"], out.shape)
