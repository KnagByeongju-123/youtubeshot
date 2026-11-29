# GLB 눈 깜빡임 키(Blink) 만들기 — 실사3D/눈감기_만들기.py 와 같은 방법을 GLB(높이 y, 앞 +z)에 바로
#  눈 그림 띠(윗눈꺼풀~아랫눈꺼풀)를 아래 줄로 납작하게 모으고 윗눈꺼풀 피부를 끌어내려 덮음
# 사용: python 눈감기_glb.py <입력.glb> <결과.glb> '[[x,y_위,y_아래,반폭],...]' [덮개 0.009]
import sys, json; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__))); from glbio import *
src, dst, eyes = sys.argv[1], sys.argv[2], json.loads(sys.argv[3]); LID = float(sys.argv[4]) if len(sys.argv) > 4 else 0.009
j, v = load(src); m = j["meshes"][0]; pr = m["primitives"][0]
co = get(j, v, pr["attributes"]["POSITION"]).astype(float); arr = co.copy()
for ex, zu, zl, hw in eyes:
    reg = (np.abs(co[:, 0] - ex) < hw * 1.4) & (co[:, 1] > zl - 0.004) & (co[:, 1] < zu + LID + 0.004) & (co[:, 2] > 0.03)
    idx = np.where(reg)[0]
    cx_, cz_ = np.floor(co[idx, 0] / 0.0015).astype(int), np.floor(co[idx, 1] / 0.0015).astype(int)
    front = {}
    for i, a_, b_ in zip(idx, cx_, cz_): front[(a_, b_)] = max(front.get((a_, b_), -9), co[i, 2])
    idx = np.array([i for i, a_, b_ in zip(idx, cx_, cz_) if co[i, 2] > front[(a_, b_)] - 0.003])
    x, z = co[idx, 0], co[idx, 1]
    u = np.clip(1 - ((x - ex) / (hw * 1.25)) ** 2, 0, 1)
    zl_x = zl + (zu - zl) * 0.25 * (1 - u)
    nz = z.copy()
    a = (z >= zl_x) & (z <= zu); nz[a] = zl_x[a] + (z[a] - zl_x[a]) * 0.06
    b = (z > zu) & (z < zu + LID); t = (z[b] - zu) / LID; top = zl_x[b] + (zu - zl_x[b]) * 0.06
    nz[b] = top + (zu + LID - top) * t
    arr[idx, 1] = z + (nz - z) * u + (nz - z) * (1 - u) * 0.6
    print(f"  눈 x {ex:+.3f}: 점 {len(idx)}개")
names = m["extras"]["targetNames"]; t_ = names.index("Blink")
D = (arr - co).astype(np.float32); ac = pr["targets"][t_]["POSITION"]
v[j["accessors"][ac]["bufferView"]] = D.tobytes(); j["accessors"][ac]["min"] = D.min(0).tolist(); j["accessors"][ac]["max"] = D.max(0).tolist()
save(j, v, dst); print("→", dst)
