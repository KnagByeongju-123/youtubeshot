"""모션 캡처 뼈대 GLB(100STYLE skeleton/) → 작은 관절 위치 파일(.npz)로 (사용자 2026-12-15 '각 동작은 메인에 업로드해두고')
   원본 810개 1.5GB 는 깃에 무거워, 옮기기(실사3D/모션옮기기.py)에 쓰는 관절 19개의 위치만 24장/초, mm 정수로 저장 → 실사3D/모션/100style/<스타일>_<동작>.npz
   블렌더 없이 numpy 로 바로 계산(glTF 노드 TRS + 애니메이션 LINEAR/STEP, 회전은 nlerp 아닌 slerp). 좌표는 블렌더로 불러온 것과 같게(Z 위: x, -z, y)
   사용: .supertonic_venv/bin/python -I 실사3D/모션_압축.py <skeleton 폴더 또는 glb…> <결과 폴더>
   npz: pos (프레임, 19, 3) int16 mm, rest (19, 3) int16 mm, names, fps=24"""
import sys, os, re, json, struct, glob
import numpy as np

NEED = ["Hips", "Chest", "Neck", "Head", "Head_end", "LeftShoulder", "RightShoulder", "LeftElbow", "RightElbow", "LeftWrist", "RightWrist",
        "LeftHip", "RightHip", "LeftKnee", "RightKnee", "LeftAnkle", "RightAnkle", "LeftToe", "RightToe"]
CMU = {"Hips": "root", "Chest": "upperback", "Neck": "lowerneck", "Head": "head", "Head_end": "head_end",
       "LeftShoulder": "lhumerus", "RightShoulder": "rhumerus", "LeftElbow": "lradius", "RightElbow": "rradius", "LeftWrist": "lwrist", "RightWrist": "rwrist",
       "LeftHip": "lfemur", "RightHip": "rfemur", "LeftKnee": "ltibia", "RightKnee": "rtibia", "LeftAnkle": "lfoot", "RightAnkle": "rfoot", "LeftToe": "ltoes", "RightToe": "rtoes"}
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}

def load(path):
    b = open(path, "rb").read()
    jl = struct.unpack("<I", b[12:16])[0]; js = json.loads(b[20:20 + jl]); bo = 20 + jl
    bin_ = b[bo + 8: bo + 8 + struct.unpack("<I", b[bo:bo + 4])[0]] if bo < len(b) else b""
    def acc(i):
        a = js["accessors"][i]; bv = js["bufferViews"][a["bufferView"]]
        dt = CT[a["componentType"]]; n = NC[a["type"]]
        off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        arr = np.frombuffer(bin_, dtype=dt, count=a["count"] * n, offset=off).reshape(a["count"], n).astype(np.float64)
        if a.get("normalized"):
            arr = arr / {np.int8: 127, np.uint8: 255, np.int16: 32767, np.uint16: 65535}[dt]
        return arr
    return js, acc

def qmul(a, b):   # (..., 4) xyzw
    ax, ay, az, aw = np.moveaxis(a, -1, 0); bx, by, bz, bw = np.moveaxis(b, -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], -1)
def qrot(q, v):
    u = q[..., :3]; w = q[..., 3:4]
    t = 2 * np.cross(u, v); return v + w * t + np.cross(u, t)
def slerp_sample(times, vals, t):
    k = np.clip(np.searchsorted(times, t) - 1, 0, len(times) - 2)
    t0 = times[k]; t1 = times[k + 1]; f = np.clip((t - t0) / np.maximum(t1 - t0, 1e-9), 0, 1)[:, None]
    a = vals[k]; b = vals[k + 1].copy()
    d = (a * b).sum(-1, keepdims=True); b[d[:, 0] < 0] *= -1; d = np.abs(d)
    th = np.arccos(np.clip(d, -1, 1)); s = np.sin(th)
    small = s[:, 0] < 1e-6
    wa = np.where(small[:, None], 1 - f, np.sin((1 - f) * th) / np.where(small[:, None], 1, s))
    wb = np.where(small[:, None], f, np.sin(f * th) / np.where(small[:, None], 1, s))
    q = wa * a + wb * b; return q / np.linalg.norm(q, axis=-1, keepdims=True)
def lerp_sample(times, vals, t):
    k = np.clip(np.searchsorted(times, t) - 1, 0, len(times) - 2)
    t0 = times[k]; t1 = times[k + 1]; f = np.clip((t - t0) / np.maximum(t1 - t0, 1e-9), 0, 1)[:, None]
    return vals[k] * (1 - f) + vals[k + 1] * f

def convert(path, out, fps=24):
    js, acc = load(path); nodes = js["nodes"]
    name2i = {n.get("name"): i for i, n in enumerate(nodes)}
    if "Hips" not in name2i and "root" in name2i:              # CMU 모션 캡처(ASF 뼈 이름, 허깅페이스 codepawl/cmu-mocap-glb) → 100STYLE 이름으로
        for k, v in CMU.items(): name2i[k] = name2i[v]
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get("children", []): parent[c] = i
    an = js["animations"][0]; tmax = 0.0; ch = {}
    for c in an["channels"]:
        s = an["samplers"][c["sampler"]]; tt = acc(s["input"])[:, 0]; vv = acc(s["output"])
        ch[(c["target"]["node"], c["target"]["path"])] = (tt, vv, s.get("interpolation", "LINEAR")); tmax = max(tmax, tt[-1])
    T = np.arange(0, tmax + 1e-9, 1.0 / fps); F = len(T)
    # 필요한 관절과 그 조상
    need = set()
    for nm in NEED:
        i = name2i[nm]
        while i is not None: need.add(i); i = parent.get(i)
    def dep(i): return 0 if i not in parent else 1 + dep(parent[i])
    order = sorted(need, key=dep)
    Wt = {}; Wr = {}; Rt = {}; Rr = {}
    for i in order:
        n = nodes[i]; t0 = np.array(n.get("translation", [0, 0, 0]), float); r0 = np.array(n.get("rotation", [0, 0, 0, 1]), float)
        if (i, "translation") in ch:
            tt, vv, ip = ch[(i, "translation")]; lt = lerp_sample(tt, vv, T)
        else: lt = np.tile(t0, (F, 1))
        if (i, "rotation") in ch:
            tt, vv, ip = ch[(i, "rotation")]; lr = slerp_sample(tt, vv / np.linalg.norm(vv, axis=1, keepdims=True), T)
        else: lr = np.tile(r0, (F, 1))
        if "scale" in n and not np.allclose(n["scale"], 1): print("  (scale 무시)", n.get("name"), n["scale"])
        p = parent.get(i)
        if p is None or p not in Wt:
            Wt[i] = lt; Wr[i] = lr; Rt[i] = t0; Rr[i] = r0
        else:
            Wt[i] = Wt[p] + qrot(Wr[p], lt); Wr[i] = qmul(Wr[p], lr)
            Rt[i] = Rt[p] + qrot(Rr[p][None], t0[None])[0]; Rr[i] = qmul(Rr[p][None], r0[None])[0]
    g2b = lambda v: np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1)   # glTF Y 위 → 블렌더 Z 위
    pos = np.stack([g2b(Wt[name2i[nm]]) for nm in NEED], 1)
    rest = np.stack([g2b(Rt[name2i[nm]]) for nm in NEED], 0)
    np.savez_compressed(out, pos=np.round(pos * 1000).astype(np.int16), rest=np.round(rest * 1000).astype(np.int16), names=np.array(NEED), fps=fps)
    return F

if __name__ == "__main__":
    srcs, dst = sys.argv[1:-1], sys.argv[-1]; os.makedirs(dst, exist_ok=True)
    fs = []
    for src in srcs: fs += sorted(glob.glob(os.path.join(src, "*.glb"))) if os.path.isdir(src) else [src]
    tot = 0
    for f in fs:
        nm = os.path.basename(f).replace("_skeleton.glb", "").replace(".glb", "")
        nm = nm.split("-")[0] if re.match(r"^\d+_\d+-", nm) else nm            # CMU: 127_25-run-jump-over → 127_25, 88_01-backflip → 88_01
        o = os.path.join(dst, nm + ".npz")
        if os.path.exists(o): continue
        tot += convert(f, o)
    print("끝", len(fs), "개", tot, "장")
