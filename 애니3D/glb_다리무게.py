"""다리 무게(점마다 따라갈 뼈)를 부드럽게 다시 나눔 — 무릎을 굽히거나 다리를 벌려도 피부·치마가 꺾이거나 찢어지지 않게
   (사용자 2026-12-02 '기존 서있는 자세에서 무릎을 굽히는데 잘 안되네' → '테스트만 해봐줘': 여자아나운서4)
   원인: glb_다시리깅.py 는 점을 가까운 뼈 한두 개에 좁게 붙이고, 치마는 엉덩이(Hips)에만 붙임
         → 무릎·발목이 한 줄로 접혀 톱니 모양이 생기고, 다리를 벌리면 치마 끝이 허벅지에서 떨어져 찢어진 듯 보였음
   고침 (다리·치마 점만, 높이(모델 좌표 y)로):
     · 무릎: 무릎 관절 위아래 ±--무릎폭 동안 허벅지↔정강이 무게가 서서히 바뀜
     · 발목: 발목 관절 위아래 ±--발목폭 동안 정강이↔발 무게가 서서히 바뀜
     · 치마(엉덩이에 붙은 점 중 엉덩관절 아래): 아래로 갈수록 허벅지 몫이 늘어 치마 끝에서 --치마다리 (왼·오른쪽은 가운데에서 부드럽게 나눔)
     · 허벅지 윗부분(무릎 띠 위)과 엉덩이·몸통·팔·손은 그대로
사용: python 애니3D/glb_다리무게.py <입력.glb> <출력.glb> [--무릎폭 0.08] [--발목폭 0.05] [--치마다리 0.9] [--치마끝 -0.171]
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from glbio import *
import numpy as np

a = sys.argv[1:]; src, dst = a[0], a[1]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
KB, AB, SK = opt("--무릎폭", 0.08), opt("--발목폭", 0.05), opt("--치마다리", 0.9)
HEM = opt("--치마끝", None)
j, v = load(src); sk = j["skins"][0]; names = [j["nodes"][n]["name"] for n in sk["joints"]]; ix = {n: i for i, n in enumerate(names)}
IBM = get(j, v, sk["inverseBindMatrices"]).reshape(-1, 4, 4)
def head(n): return np.linalg.inv(IBM[ix[n]].T)[:3, 3]
hipY = head("UpperLeg.L")[1]; kneeY = head("LowerLeg.L")[1]; ankY = head("Foot.L")[1]
print(f"  엉덩관절 {hipY:.3f}, 무릎 {kneeY:.3f}, 발목 {ankY:.3f}")
def ss(e0, e1, x): t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
LEG = {s: [ix[f"UpperLeg.{s}"], ix[f"LowerLeg.{s}"], ix[f"Foot.{s}"]] for s in "LR"}
mesh = j["meshes"][0]; changed = 0
for p in mesh["primitives"]:
    P = get(j, v, p["attributes"]["POSITION"]).astype(float); J = get(j, v, p["attributes"]["JOINTS_0"]).astype(int); Wt = get(j, v, p["attributes"]["WEIGHTS_0"]).astype(float)
    dom = J[np.arange(len(J)), Wt.argmax(1)]; y = P[:, 1]; x = P[:, 0]
    newJ, newW = J.copy(), Wt.copy()
    # 다리 점: 무릎 띠 아래(허벅지 아래쪽 포함)부터 다시
    for s in "LR":
        up, lo, ft = LEG[s]
        m = np.isin(dom, LEG[s]) & (y < kneeY + KB)
        if not m.any(): continue
        yy = y[m]; sK = ss(kneeY - KB, kneeY + KB, yy); sA = ss(ankY - AB, ankY + AB, yy)
        wU = sK; wL = (1 - sK) * sA; wF = (1 - sK) * (1 - sA)
        newJ[m] = np.stack([np.full(m.sum(), up), np.full(m.sum(), lo), np.full(m.sum(), ft), np.full(m.sum(), ix["Hips"])], 1)
        newW[m] = np.stack([wU, wL, wF, np.zeros(m.sum())], 1); changed += int(m.sum())
    # 치마 높이 띠(엉덩관절 4cm 아래 ~ 치마 끝 2cm 아래)의 모든 점(팔·손 빼고): 높이로만 허벅지 몫이 서서히 늘고, 왼·오른은 가운데에서 부드럽게
    #   (엉덩이에 붙은 점만 고치면 원래 허벅지에 붙어 있던 치마 점과 어긋나 치마 가운데·끝이 갈라졌음)
    armset = {i for n, i in ix.items() if any(k in n for k in ("Arm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little", "Shoulder"))}
    hipsdom = (dom == ix["Hips"]) & (y < hipY - 0.04)
    if hipsdom.any():
        hemY = HEM if HEM is not None else y[hipsdom].min()
        hm = (y < hipY - 0.04) & (y > hemY - 0.02) & (np.abs(x) < 0.25) & ~np.isin(dom, list(armset))
        t = ss(hipY - 0.04, hemY, y[hm]) * SK; sL = ss(-0.05, 0.05, x[hm])
        newJ[hm] = np.stack([np.full(hm.sum(), ix["Hips"]), np.full(hm.sum(), ix["UpperLeg.L"]), np.full(hm.sum(), ix["UpperLeg.R"]), np.full(hm.sum(), ix["Root"])], 1)
        newW[hm] = np.stack([1 - t, t * sL, t * (1 - sL), np.zeros(hm.sum())], 1); changed += int(hm.sum())
        print(f"  치마 띠: 점 {int(hm.sum())}개, 치마 끝 {hemY:.3f} (끝에서 허벅지 몫 {SK})")
    newW /= newW.sum(1, keepdims=True)
    ct = j["accessors"][p["attributes"]["JOINTS_0"]]["componentType"]
    p["attributes"]["JOINTS_0"] = add(j, v, newJ.astype(np.uint8 if ct == 5121 else np.uint16), ct, "VEC4", 34962)
    p["attributes"]["WEIGHTS_0"] = add(j, v, newW.astype(np.float32), 5126, "VEC4", 34962)
print(f"  다시 나눈 점 {changed}개"); save(j, v, dst); print("저장", dst)
