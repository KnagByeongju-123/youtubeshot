# 뼈 없는 GLB 사람(A 자세, 높이 ±0.95, 앞 +z) 에 대략 뼈대 + 기본 무게를 넣어 glb_다시리깅.py 의 입력으로
import sys; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__))); from glbio import *
src, dst = sys.argv[1], sys.argv[2]
j, v = load(src)
B = {"Root": (None, (0, -0.14, 0)), "Hips": ("Root", (0, -0.04, 0)), "Spine": ("Hips", (0, 0.13, 0)), "Chest": ("Spine", (0, 0.40, 0)),
     "Neck": ("Chest", (0, 0.60, -0.02)), "Head": ("Neck", (0, 0.73, -0.01))}
for s, g in (("L", 1), ("R", -1)):
    B.update({f"UpperArm.{s}": ("Chest", (g * 0.19, 0.50, -0.03)), f"ForeArm.{s}": (f"UpperArm.{s}", (g * 0.36, 0.27, -0.03)),
              f"Hand.{s}": (f"ForeArm.{s}", (g * 0.50, 0.04, 0.0)),
              f"UpperLeg.{s}": ("Hips", (g * 0.07, -0.09, 0)), f"LowerLeg.{s}": (f"UpperLeg.{s}", (g * 0.07, -0.45, 0)),
              f"Foot.{s}": (f"LowerLeg.{s}", (g * 0.05, -0.76, -0.03))})
base = len(j["nodes"]); names = list(B); idx = {n: base + k for k, n in enumerate(names)}
for n in names:
    p, pos = B[n]; t = np.array(pos) - (np.array(B[p][1]) if p else 0)
    j["nodes"].append({"name": n, "translation": [float(x) for x in t]})
for n in names:
    p = B[n][0]
    if p: j["nodes"][idx[p]].setdefault("children", []).append(idx[n])
ibm = np.zeros((len(names), 16), np.float32)
for k, n in enumerate(names):
    m = np.eye(4); m[:3, 3] = -np.array(B[n][1]); ibm[k] = m.T.reshape(-1)
j["skins"] = [{"joints": [idx[n] for n in names], "inverseBindMatrices": add(j, v, ibm, 5126, "MAT4"), "skeleton": idx["Root"]}]
j["nodes"][0]["skin"] = 0
j["scenes"][0]["nodes"] = [0, idx["Root"]]
pr = j["meshes"][0]["primitives"][0]; P = get(j, v, pr["attributes"]["POSITION"])
J = np.zeros((len(P), 4), np.uint16); W = np.zeros((len(P), 4), np.float32)
f = np.clip((P[:, 1] - 0.60) / 0.08, 0, 1)
J[:, 0] = names.index("Head"); J[:, 1] = names.index("Neck"); W[:, 0] = f; W[:, 1] = 1 - f
low = P[:, 1] < 0.6; J[low, 0] = names.index("Chest"); W[low, 0] = 1; W[low, 1] = 0
pr["attributes"]["JOINTS_0"] = add(j, v, J, 5123, "VEC4", 34962)
pr["attributes"]["WEIGHTS_0"] = add(j, v, W, 5126, "VEC4", 34962)
save(j, v, dst); print("ok", len(P))
