"""바이올린 합주 영상의 카메라·인물 자리 계산 (블렌더 없이도 돌아감 — 촬영(합주샷.py)과 합성(합주_합성.py)이 같은 값을 쓰게 한 곳에 모음)
   무대 = 사진 한 장(무대.jpg). '기준 카메라'(사진을 찍은 자리로 치는 곳)에서 렌즈만 당기거나(줌) 고개만 돌리면(팬·틸트) 배경은 사진을 정확히 잘라 늘인 것과 같음 → 종류 M
   다른 자리에서 가까이 찍는 컷(종류 F)은 배경을 흐리게 하고 사진을 조금 옆으로 밀어 씀(허리 위만, 바닥은 안 보이게)
   좌표: x 오른쪽, y 뒤(창문 쪽), z 위. 두 사람의 발은 y=0 줄에. 방위 0 = 정면(기준 카메라 쪽), + 면 화면 오른쪽에서 봄"""
import json, math, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else "실사3D/바이올린합주"
FPS = 24; W, H = 960, 540; SENSOR = 36.0; LEAD = 0.4                     # LEAD = 영상이 시작하고 곡이 시작할 때까지(초)
NF = 1512                                                                # 63초
M_POS = np.array([0.0, -6.8, 2.06]); M_TGT = np.array([0.0, 0.0, 0.861]); M_LENS = 50.0
PHOTO = os.path.join(HERE, "무대.jpg"); PH_F = 50.0 / 36.0 * 1049.5; PH_C = (1017.65, 1049.95)   # 기준 카메라 50mm 화면 = 사진의 (493,755)~(1542,1345)
PEOPLE = {"A": {"자리": (-0.75, 0.0, 0.0), "돌림": -30.0, "자세": "자세10.blend", "모델": "여자아나운서10", "활": "즐거운무도회_이중주_활.json",
                "옵션": ["--온몸", "1.6", "--흔들", "1.3"], "그림자": 0.30},
          "B": {"자리": (0.75, 0.0, 0.0), "돌림": 12.0, "자세": "자세8.blend", "모델": "여자아나운서8", "활": "즐거운무도회_이중주_활2.json",
                "옵션": ["--온몸", "1.6", "--흔들", "1.3", "--몸위상", "2.1", "--몸주기", "1.15"], "그림자": 0.55}}
LOCAL = {"얼굴": (0.03, -0.08, 1.50), "가슴": (0.05, -0.10, 1.28), "허리": (0.0, 0.0, 1.0), "왼손": (0.42, -0.34, 1.29), "오른손": (-0.04, -0.39, 1.36), "바이올린": (0.24, -0.26, 1.34)}
def rz(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def point(name):
    if isinstance(name, (list, tuple)): return np.array(name, float)
    if name[0] in PEOPLE and name[1:] in LOCAL:
        p = PEOPLE[name[0]]; return np.array(p["자리"]) + rz(p["돌림"]) @ np.array(LOCAL[name[1:]])
    return {"가운데": np.array([0, 0, 1.15]), "가운데위": np.array([0, 0, 1.35]), "기준": M_TGT}[name]
def look(pos, tgt):                                                      # 카메라 → 세계 회전(열 = 오른쪽·위·뒤), 기울임 없음
    b = pos - tgt; b = b / np.linalg.norm(b); r = np.cross([0, 0, 1.0], b); r = r / np.linalg.norm(r); u = np.cross(b, r); return np.stack([r, u, b], 1)
M_R = look(M_POS, M_TGT)
CUTS = json.load(open(os.path.join(HERE, "컷.json"), encoding="utf-8"))
def cam(t):
    """t(영상 초) → 카메라: pos, R, lens, 종류, 컷번호, 배경회전 Rbg, 배경 흐림"""
    t0 = 0.0
    for ci, c in enumerate(CUTS):
        if t < c["끝"] or ci == len(CUTS) - 1: break
        t0 = c["끝"]
    u = min(1.0, max(0.0, (t - t0) / max(1e-6, c["끝"] - t0))); u = 0.5 * u + 0.5 * u * u * (3 - 2 * u)
    L = lambda k, d=None: (c[k][0] + (c[k][1] - c[k][0]) * u) if k in c else d
    tgt = point(c["대상"][0]) * (1 - u) + point(c["대상"][1]) * u; lens = L("렌즈")
    if c["종류"] == "M":
        pos = M_POS.copy(); R = look(pos, tgt); Rbg = R; blur = max(0.0, (lens - 60) * 0.05)
    else:
        az, el, d = math.radians(L("방위")), math.radians(L("높이각")), L("거리")
        pos = tgt + d * np.array([math.cos(el) * math.sin(az), -math.cos(el) * math.cos(az), math.sin(el)]); R = look(pos, tgt)
        hf = math.degrees(math.atan(18.0 / lens)); lo, hi = -(19.7 - hf - 1.0), 27.0 - hf - 1.0                # 사진 양옆의 촬영 장비(크레인·조명판)가 안 보이는 범위에서만 배경을 옆으로 밂
        mid, half = (lo + hi) / 2, max(0.0, (hi - lo) / 2); yb = math.radians(mid + half * math.tanh(0.35 * math.degrees(az) / max(half, 1.0)))
        pb = math.radians(max(-12.0, min(14.0, -math.degrees(el) + 2.0)))                                       # 눈높이면 창문 쪽
        v = np.array([-math.cos(pb) * math.sin(yb), math.cos(pb) * math.cos(yb), math.sin(pb)]); Rbg = look(np.zeros(3), v); blur = max(4.0, 0.07 * lens)
    return {"pos": pos, "R": R, "lens": lens, "종류": c["종류"], "컷": ci, "Rbg": Rbg, "흐림": blur}
def project(C, X):
    f = C["lens"] / SENSOR * W; q = C["R"].T @ (np.array(X, float) - C["pos"])
    if q[2] > -0.05: return None
    return (W / 2 + f * q[0] / -q[2], H / 2 - f * q[1] / -q[2], -q[2])
def visible(C, who):                                                     # 그 사람(활·바이올린 포함 둘레 0.8m)이 화면에 조금이라도 걸리는지
    p = np.array(PEOPLE[who]["자리"])
    for z in (0.0, 0.5, 1.0, 1.4, 1.75):
        for a in range(0, 360, 30):
            q = project(C, p + np.array([0.8 * math.cos(math.radians(a)), 0.8 * math.sin(math.radians(a)), z]))
            if q and -30 < q[0] < W + 30 and -30 < q[1] < H + 30: return True
    return False
def bg_coeffs(C):                                                        # PIL PERSPECTIVE 계수: 화면 (x,y) → 사진 (X,Y)
    f = C["lens"] / SENSOR * W
    Kinv = np.array([[1 / f, 0, -W / 2 / f], [0, -1 / f, H / 2 / f], [0, 0, -1.0]])
    KM = np.array([[PH_F, 0, -PH_C[0]], [0, -PH_F, -PH_C[1]], [0, 0, -1.0]])
    Hm = KM @ M_R.T @ C["Rbg"] @ Kinv; Hm = Hm / Hm[2, 2]; return tuple(Hm.flatten()[:8])
