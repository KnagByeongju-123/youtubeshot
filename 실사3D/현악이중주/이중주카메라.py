"""바이올린(8번)·첼로(1번) 이중주 「촛불춤」 영상의 카메라·인물 자리 (사용자 2026-12-09 '여자모델8번 바이올린 연주와 합주' · '촛불춤으로, 카메라는 추천대로')
   바이올린합주/합주카메라.py 와 같은 방식: 무대 = 사진 한 장(고딕 홀). '기준 카메라'(사진을 찍은 자리)에서 렌즈만 당기거나 고개만 돌리면(종류 M) 배경은 사진을 정확히 잘라 늘인 것,
   다른 자리에서 가까이 찍는 컷(종류 F)은 배경을 흐리게 하고 사진을 조금 옆으로 밀어 씀
   사진 맞춤(재서 정함): 수평선 = 사진 가운데(세로선이 곧음 → 숙임 0), 카메라 높이 1.0m(뒤 피아노 의자 0.48m·책장으로 잼), 초점 = 사진 너비 2048 기준 1600px(약 28mm),
   두 사람은 카메라 앞 4.5m(사진 속 햇살 든 바닥). 좌표: x 오른쪽, y 뒤(피아노 쪽), z 위. 돌림 + = 화면 오른쪽을 봄"""
import json, math, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else "실사3D/현악이중주"
FPS = 24; W, H = 960, 540; SENSOR = 36.0; LEAD = 0.4
NF = int(round((LEAD + 36.0) * FPS))                                     # 곡 34.5초 + 끝 여운
M_POS = np.array([0.0, -4.5, 1.0]); M_TGT = np.array([0.0, 0.0, 1.0]); M_LENS = 1600 / 2048 * 36
PHOTO = os.path.join(HERE, "고딕홀.png")   # 사용자가 준 그림(그림 AI 표시가 있는 오른쪽 아래를 잘라내고 2배로 키움); PH_F = 1600.0; PH_C = (1024.0, 576.0)
PEOPLE = {"A": {"자리": (-0.72, 0.0, 0.0), "돌림": 15.0, "자세": "첼로_촛불춤.blend", "모델": "여자아나운서1", "악기": "첼로", "그림자": 0.50, "그림자크기": (0.55, 0.42),
                "LOCAL": {"얼굴": (0.0, -0.10, 1.22), "가슴": (0.0, -0.12, 1.02), "왼손": (0.20, -0.30, 1.05), "오른손": (-0.22, -0.50, 0.82), "악기": (0.02, -0.45, 0.80), "활": (-0.05, -0.55, 0.78)}},
          "B": {"자리": (0.80, 0.20, 0.0), "돌림": -15.0, "자세": "../바이올린합주/자세8.blend", "모델": "여자아나운서8", "악기": "바이올린", "활": "촛불춤_활.json",
                "옵션": ["--온몸", "1.4", "--흔들", "1.2", "--몸위상", "2.1", "--몸주기", "1.15"], "그림자": 0.45, "그림자크기": (0.42, 0.26),
                "LOCAL": {"얼굴": (0.03, -0.08, 1.50), "가슴": (0.05, -0.10, 1.28), "왼손": (0.42, -0.34, 1.29), "오른손": (-0.04, -0.39, 1.36), "악기": (0.24, -0.26, 1.34), "활": (0.0, -0.40, 1.30)}}}
def rz(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def point(name):
    if isinstance(name, (list, tuple)): return np.array(name, float)
    if name[0] in PEOPLE and name[1:] in PEOPLE[name[0]]["LOCAL"]:
        p = PEOPLE[name[0]]; return np.array(p["자리"]) + rz(p["돌림"]) @ np.array(p["LOCAL"][name[1:]])
    return {"가운데": np.array([0.05, 0.1, 1.05]), "가운데위": np.array([0.05, 0.1, 1.2]), "기준": M_TGT}[name]
def look(pos, tgt):
    b = pos - tgt; b = b / np.linalg.norm(b); r = np.cross([0, 0, 1.0], b); r = r / np.linalg.norm(r); u = np.cross(b, r); return np.stack([r, u, b], 1)
M_R = look(M_POS, M_TGT)
CUTS = json.load(open(os.path.join(HERE, "컷.json"), encoding="utf-8"))
def cam(t):
    t0 = 0.0
    for ci, c in enumerate(CUTS):
        if t < c["끝"] or ci == len(CUTS) - 1: break
        t0 = c["끝"]
    u = min(1.0, max(0.0, (t - t0) / max(1e-6, c["끝"] - t0))); u = 0.5 * u + 0.5 * u * u * (3 - 2 * u)
    L = lambda k, d=None: (c[k][0] + (c[k][1] - c[k][0]) * u) if k in c else d
    tgt = point(c["대상"][0]) * (1 - u) + point(c["대상"][1]) * u; lens = L("렌즈")
    if c["종류"] == "M":
        pos = M_POS.copy(); R = look(pos, tgt); Rbg = R; blur = max(0.0, (lens - 45) * 0.04)
    else:
        az, el, d = math.radians(L("방위")), math.radians(L("높이각")), L("거리")
        pos = tgt + d * np.array([math.cos(el) * math.sin(az), -math.cos(el) * math.cos(az), math.sin(el)]); R = look(pos, tgt)
        hf = math.degrees(math.atan(18.0 / lens)); lim = max(0.0, 32.0 - hf - 1.0)       # 사진(약 65°) 안에서만 배경을 옆으로 밂
        yb = math.radians(lim * math.tanh(0.5 * math.degrees(az) / max(lim, 1.0)))
        pb = math.radians(max(-10.0, min(10.0, -math.degrees(el))))
        v = np.array([-math.cos(pb) * math.sin(yb), math.cos(pb) * math.cos(yb), math.sin(pb)]); Rbg = look(np.zeros(3), v); blur = max(4.0, 0.07 * lens)
    return {"pos": pos, "R": R, "lens": lens, "종류": c["종류"], "컷": ci, "Rbg": Rbg, "흐림": blur}
def project(C, X):
    f = C["lens"] / SENSOR * W; q = C["R"].T @ (np.array(X, float) - C["pos"])
    if q[2] > -0.05: return None
    return (W / 2 + f * q[0] / -q[2], H / 2 - f * q[1] / -q[2], -q[2])
def visible(C, who):
    p = np.array(PEOPLE[who]["자리"])
    for z in (0.0, 0.5, 1.0, 1.4, 1.75):
        for a in range(0, 360, 30):
            q = project(C, p + np.array([0.8 * math.cos(math.radians(a)), 0.8 * math.sin(math.radians(a)), z]))
            if q and -30 < q[0] < W + 30 and -30 < q[1] < H + 30: return True
    return False
def bg_coeffs(C):
    f = C["lens"] / SENSOR * W
    Kinv = np.array([[1 / f, 0, -W / 2 / f], [0, -1 / f, H / 2 / f], [0, 0, -1.0]])
    KM = np.array([[PH_F, 0, -PH_C[0]], [0, -PH_F, -PH_C[1]], [0, 0, -1.0]])
    Hm = KM @ M_R.T @ C["Rbg"] @ Kinv; Hm = Hm / Hm[2, 2]; return tuple(Hm.flatten()[:8])
