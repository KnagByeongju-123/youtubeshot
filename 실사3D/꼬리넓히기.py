# TripoSR 로 만든 고래·물고기 OBJ 의 꼬리지느러미를 넓히고 얇게 (옆모습 사진 한 장으로는 꼬리 폭을 모름)
# 사용: .supertonic_venv/bin/python -I 실사3D/꼬리넓히기.py <mesh.obj> <결과.obj> [--너비 1.45] [--두께 0.55] [--시작 0.86] [--끝 0.92]
#   몸 길이 = 가장 긴 수평축, 위 = Z(TripoSR). 꼬리 쪽은 몸통이 가장 가는 곳(꼬리자루)이 있는 끝으로 자동으로 정함
#   고래·돌고래는 수평으로 넓힘(기본), 물고기처럼 꼬리가 세로면 --세로
#   --시작~--끝: 몸 길이에서 바뀌기 시작하는 곳 → 다 바뀌는 곳(0 = 머리, 1 = 꼬리 끝). 그 사이는 부드럽게 이어짐
# 텍스처 좌표(vt)·면(f)은 그대로 → 같은 texture.png 를 씀
import sys, argparse
ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("dst")
ap.add_argument("--너비", type=float, default=1.45); ap.add_argument("--두께", type=float, default=0.55)
ap.add_argument("--시작", type=float, default=0.86); ap.add_argument("--끝", type=float, default=0.92)
ap.add_argument("--세로", action="store_true", help="물고기처럼 꼬리가 세로로 선 것: 높이를 넓히고 옆 두께를 얇게")
a = ap.parse_args()

lines = open(a.src, encoding="utf-8").read().split("\n")
vi = [i for i, l in enumerate(lines) if l.startswith("v ")]
V = [list(map(float, lines[i].split()[1:4])) for i in vi]
ext = [max(p[k] for p in V) - min(p[k] for p in V) for k in range(2)]
ax = 0 if ext[0] >= ext[1] else 1          # 몸 길이 축(수평 중 긴 쪽)
wx = 1 - ax                                 # 옆 너비 축
lo = min(p[ax] for p in V); hi = max(p[ax] for p in V); Ln = hi - lo

def width_at(t0, t1):
    s = [p[wx] for p in V if t0 <= (p[ax] - lo) / Ln < t1]
    return (max(s) - min(s)) if s else 0
# 꼬리자루(가장 가는 곳)가 있는 끝 = 꼬리
tail_hi = min(width_at(0.80, 0.88), width_at(0.70, 0.80)) < min(width_at(0.12, 0.20), width_at(0.20, 0.30))
print("몸 길이 축", "xy"[ax], "/ 꼬리 쪽", "+" if tail_hi else "-")

def u_of(p):
    u = (p[ax] - lo) / Ln
    return u if tail_hi else 1 - u
tail = [p for p in V if u_of(p) >= a.끝]
cy = sum(p[wx] for p in tail) / len(tail); cz = sum(p[2] for p in tail) / len(tail)
wide_axis, thin_axis = (2, wx) if a.세로 else (wx, 2)
cw = cz if a.세로 else cy; ct = cy if a.세로 else cz
before = width_at(0.92, 1.0) if tail_hi else width_at(0.0, 0.08)
for i, p in zip(vi, V):
    u = u_of(p)
    if u <= a.시작: continue
    t = min(1.0, (u - a.시작) / (a.끝 - a.시작)); t = t * t * (3 - 2 * t)      # 부드럽게
    p[wide_axis] = cw + (p[wide_axis] - cw) * (1 + (a.너비 - 1) * t)
    p[thin_axis] = ct + (p[thin_axis] - ct) * (1 + (a.두께 - 1) * t)
    lines[i] = "v %.6f %.6f %.6f" % tuple(p)
after = width_at(0.92, 1.0) if tail_hi else width_at(0.0, 0.08)
open(a.dst, "w", encoding="utf-8").write("\n".join(lines))
print(f"꼬리 폭 {before / Ln:.0%} → {after / Ln:.0%} (몸 길이 대비)  저장: {a.dst}")
