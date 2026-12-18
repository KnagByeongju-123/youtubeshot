"""머리 모양 다듬기 (사용자 2026-12-16 '헤어스타일도 조절하는 기능도 추가되었으면')
   편집기 '머리' 탭의 슬라이더 7개(길이·부피·정수리·앞머리·웨이브·얼굴 드러내기·가르마 — 뒤 둘은 사용자 2026-12-16 '얼굴드러내기(머리걷기), 머리가리마 위치')를 머리 점(가닥 점·머리 껍데기 점)에 똑같이 적용하는 식.
   편집기(실사3D/모델편집기/index.html 의 hairStyleDeform)와 같은 식이어야 함 — 한쪽을 고치면 다른 쪽도 같이 고침.
   좌표: 블렌더(z 위, 얼굴 -y), 단위 m. VB = 몸 꼭짓점(세계 좌표), H = {"길이":-1~1, "부피":-1~1, "정수리":-1~1, "앞머리":-1~1, "웨이브":0~1, "얼굴드러내기":0~1, "가르마":-1~1}
   판머리_가닥.py --모양조절 '{"길이":0.3}' 가 가닥을 만든 뒤 부름. 모델값 글: 머리모양=길이=0.3,부피=0.2"""
import numpy as np

KEYS = ("길이", "부피", "정수리", "앞머리", "웨이브", "얼굴드러내기", "가르마")


def parse(txt):
    """'길이=0.3,부피=0.2' → dict (모르는 이름은 버림)"""
    H = {}
    for it in (txt or "").split(","):
        if "=" in it:
            k, v = it.split("=", 1)
            if k.strip() in KEYS: H[k.strip()] = float(v)
    return H


def ref(VB):
    """머리 기준: 정수리 높이 top, 얼굴 앞면 거리 ff, 머리 가운데 c(좌우 0, 앞뒤 = 정수리 12cm 안 몸 점 평균, 높이 = 정수리 - 10cm)"""
    VB = np.asarray(VB, float); top = VB[:, 2].max(); s = VB[VB[:, 2] > top - 0.12]; cy = s[:, 1].mean()
    e = VB[np.abs(VB[:, 2] - (top - 0.11)) < 0.01]; ff = float((cy - e[:, 1]).max()) if len(e) else 0.045   # ff = 눈 높이 얼굴 앞면이 머리 가운데보다 앞선 거리
    return top, np.array([0.0, cy, top - 0.10]), ff


def _cl(x): return np.clip(x, 0.0, 1.0)


def deform(P, VB, H):
    """P: (…,3) 머리 점(블렌더 좌표) → 다듬은 점. 두피에 붙은 뿌리 쪽은 거의 그대로, 바깥·아래로 갈수록 많이 움직임"""
    H = {k: float(v) for k, v in (H or {}).items() if k in KEYS and abs(float(v)) > 1e-4}
    if not H: return P
    sh = P.shape; P = np.array(P, float).reshape(-1, 3); top, c, ff = ref(VB)
    x, y, z = P[:, 0].copy(), P[:, 1].copy(), P[:, 2].copy()
    # ① 길이: 귀 높이(정수리 - 14cm)보다 아래를 위아래로 늘이고 줄임 (-1 → 0.4배, +1 → 1.6배)
    if "길이" in H:
        zr = top - 0.14; lo = z < zr; z[lo] = zr + (z[lo] - zr) * (1 + 0.6 * H["길이"])
    # ①-2 가르마: 정수리 위쪽 머리를 옆으로 옮기고 머리 가운데에서의 거리는 그대로(두피 둥근 면을 따라감), +는 화면 오른쪽(+x), 최대 3cm
    if "가르마" in H:
        wt = _cl((P[:, 2] - (top - 0.09)) / 0.05); r0 = np.sqrt((x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2)
        x = x + H["가르마"] * 0.03 * wt; r1 = np.sqrt((x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2) + 1e-9
        k = 1 + (r0 / r1 - 1) * (wt > 0); x, y, z = c[0] + (x - c[0]) * k, c[1] + (y - c[1]) * k, c[2] + (z - c[2]) * k
    # ①-3 얼굴 드러내기(머리 걷기): 얼굴 앞에 늘어진 머리를 양옆(귀 쪽)으로 걷고 조금 뒤로 — 이마 위 뿌리(정수리 5cm 안)는 그대로
    if "얼굴드러내기" in H:
        F = H["얼굴드러내기"]; wf = _cl(((c[1] - y) - (ff - 0.02)) / 0.02) * _cl((top - 0.05 - z) / 0.04)   # 얼굴 앞면 2cm 뒤부터 앞쪽 머리
        sg = np.where(x >= c[0], 1.0, -1.0); nx = c[0] + sg * np.maximum(np.abs(x - c[0]), 0.09)
        x = x + (nx - x) * F * wf
        # 귀 앞 머리를 귀 선(머리 가운데 + 1cm) 뒤로 빗어 넘김 (사용자 2026-12-16 '얼굴쪽 머리를 빗어서 넘기는것' · 볼 옆 잔머리) — 넘긴 머리가 머리 속으로 들어가지 않게 가로 9.5cm 밖으로
        wb = F * _cl(((c[1] - y) + 0.01) / 0.03) * _cl((top - 0.06 - z) / 0.04) * np.maximum(_cl((np.abs(x - c[0]) - 0.05) / 0.02), _cl((top - 0.12 - z) / 0.03))   # 이마 높이에선 옆머리만(가운데는 빼야 앞으로 튀지 않음), 눈 아래는 모두(턱 밑 가운데 머리가 남으면 면이 앞으로 늘어나 검은 뿔처럼 보였음, 사용자 2026-12-16)
        ty = c[1] + 0.01 + 0.06 * _cl((top - 0.12 - z) / 0.03)                       # 관자놀이는 귀 선까지, 귀 높이 아래는 귀 뒤(머리 가운데 + 7cm)까지 — 귀 위로 성기게 비치던 가닥이 없게
        y = y + (ty - y) * wb
        hy = y - c[1]; ax = np.abs(x - c[0]); need = np.maximum(np.sqrt(np.maximum(0.095 ** 2 - hy * hy, 0)), 0.088) * (wb > 0)   # 넘긴 머리가 머리 속으로 들어가면 옆(x)으로만 꺼냄
        x = np.where((wb > 0) & (ax < need), c[0] + np.where(x >= c[0], 1.0, -1.0) * need, x)
    dx, dy, dz = x - c[0], y - c[1], z - c[2]; r = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-9
    ws = _cl((r - 0.10) / 0.04)                                          # 머리 가운데서 10cm 안(두피 가까이) = 0, 14cm 밖 = 1
    # ② 부피: 옆·뒤로 부풀리거나 붙임 (최대 3cm), 정수리 꼭대기는 덜
    if "부피" in H:
        hr = np.sqrt(dx * dx + dy * dy) + 1e-9; off = H["부피"] * 0.03 * ws * (hr / r)
        x += dx / hr * off; y += dy / hr * off
    # ③ 정수리: 머리 위쪽을 올리거나 누름 (최대 2.5cm)
    if "정수리" in H:
        z += H["정수리"] * 0.025 * ws * _cl((P[:, 2] - c[2]) / 0.06)
    # ④ 앞머리: 이마 앞 머리를 아래로 길게(+)·위로 짧게(-) (최대 3cm), 뿌리(정수리 3cm 안)는 그대로
    if "앞머리" in H:
        wf = _cl(((c[1] - y) - (ff - 0.025)) / 0.02)                    # 이마 앞쪽 머리
        wz = _cl((top - 0.03 - P[:, 2]) / 0.03) * _cl((P[:, 2] - (top - 0.22)) / 0.03)
        z -= H["앞머리"] * 0.03 * wf * wz
    # ⑤ 웨이브: 귀 아래부터 물결 (최대 8mm), 물결 위치는 머리 둘레 각도로 엇갈림
    if "웨이브" in H:
        zr2 = top - 0.10; a = H["웨이브"] * 0.008 * _cl((zr2 - z) / 0.05); ph = np.arctan2(dx, dy) * 3.0
        x += a * np.sin(z * 70 + ph); y += a * np.cos(z * 70 + ph) * 0.6
    return np.stack([x, y, z], 1).reshape(sh)


def comb(P, VB, H, kink=6.0, it=30):
    """얼굴 앞·정수리 아래의 꼬불꼬불 구겨진 가닥을 빗질해 펴 줌 — 지우면 빈 곳이 보이므로 펴기만(뿌리·끝은 그대로)
       (사용자 2026-12-18 '잔머리 가닥 정리해줘': 4번 layered_bob 부피 0.46 에서 볼 앞·볼에서 턱으로 꼬불꼬불한 가닥). 웨이브를 켠 머리는 안 함.
       kink = 마디마다 꺾인 각도(라디안)의 합이 이보다 크면 구겨진 가닥으로 봄(보통 가닥 2.7, 상위 5% 10)"""
    P = np.array(P, float)
    if float((H or {}).get("웨이브", 0)) > 0.3: return P, 0
    top, c, ff = ref(VB)
    d = np.diff(P, axis=1); n = np.linalg.norm(d, axis=2); ok = n > 1e-6; d = d / np.maximum(n, 1e-9)[..., None]
    cs = (d[:, 1:] * d[:, :-1]).sum(2); ang = np.where(ok[:, 1:] & ok[:, :-1], np.arccos(np.clip(cs, -1, 1)), 0); turn = ang.sum(1)
    sel = (turn > kink) & (P[..., 2].mean(1) < top - 0.08) & (P[..., 1].mean(1) < c[1] + 0.02)
    Q = P[sel]
    for _ in range(it): Q[:, 1:-1] = Q[:, 1:-1] * 0.5 + (Q[:, :-2] + Q[:, 2:]) * 0.25
    P[sel] = Q; return P, int(sel.sum())


def stray(P, VB, H, skin=None):
    """얼굴 드러내기를 켰을 때 넘긴 뒤에도 볼·관자놀이 앞에 남은 잔머리 가닥 → 지울 가닥 표시 (P: 가닥 N×점×3, 다듬은 뒤)
       (사용자 2026-12-16 '헤어스타일 정리시 이런 잔머리는' — 옆모습 볼 앞에 꼬불꼬불한 가닥이 남았음). 편집기 화면(껍데기 머리)엔 없음"""
    top, c, ff = ref(VB); x, y, z = P[..., 0], P[..., 1], P[..., 2]
    # 구겨진 가닥(마디 길이 합 ÷ 처음~끝 거리 > 1.8) 이 얼굴 쪽 앞절반·정수리 아래에 있으면 지움 — 볼·귀 앞에 꼬불꼬불 늘어진 잔머리
    # (사용자 2026-12-18 '잔머리 가닥 정리해줘', 4번 layered_bob 부피 0.46). 정수리 쪽 구겨진 가닥은 남김(지우면 빈 곳이 보임). 웨이브를 켠 머리는 안 함
    seg = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1); ch = np.linalg.norm(P[:, -1] - P[:, 0], axis=1) + 1e-6
    crumple = (seg / ch > 1.8) & (z.mean(1) < top - 0.08) & (y.mean(1) < c[1] + 0.02)
    if float((H or {}).get("웨이브", 0)) > 0.3: crumple[:] = False
    cling = np.zeros(len(P), bool)
    if skin is not None:      # 볼 살에 바짝 붙어 지나가는 가닥(옆모습 볼 위 검은 줄) — 얼굴 드러내기를 안 켜도 지움(사용자 2026-12-18)
        cl = ((c[1] - y) > -0.02) & (z < top - 0.125) & (z > top - 0.25) & (np.abs(x - c[0]) < 0.14) & (np.abs(x - c[0]) > 0.03) & (skin < 0.012)   # 눈 높이 아래 볼만(이마 앞머리는 남김 — 지우면 두피가 보였음)
        cling = cl.mean(1) > 0.35
    crumple |= cling
    F = float((H or {}).get("얼굴드러내기", 0))
    if F <= 0.3: return crumple
    zone = ((c[1] - y) > 0.0) & (z < top - 0.09) & (z > top - 0.25) & (np.abs(x - c[0]) < 0.14)   # 옆에서 보면 볼 앞을 가리는 곳
    bad = zone.mean(1) > 0.2
    if skin is not None:                                                # skin = 점마다 살까지 거리(m) — 귀 앞에서 살에 붙어 성기게 비치는 가닥(그물처럼 보임)도 지움
        flat = ((c[1] - y) > -0.02) & (z < top - 0.09) & (z > top - 0.25) & (np.abs(x - c[0]) < 0.14) & (skin < 0.012)
        bad |= flat.mean(1) > 0.25
    return bad | crumple
