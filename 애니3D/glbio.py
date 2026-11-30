import json, struct, numpy as np
COMP = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}; K = {"VEC2": 2, "VEC3": 3, "VEC4": 4, "SCALAR": 1, "MAT4": 16}
def load(p):
    raw = open(p, "rb").read(); n = struct.unpack("<I", raw[12:16])[0]; j = json.loads(raw[20:20 + n])
    bl = struct.unpack("<I", raw[20 + n:24 + n])[0]; B = raw[28 + n:28 + n + bl]
    views = [B[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]] for v in j["bufferViews"]]
    return j, views
def get(j, views, i):
    ac = j["accessors"][i]; dt = np.dtype(COMP[ac["componentType"]]); k = K[ac["type"]]
    if "bufferView" in ac: out = np.frombuffer(views[ac["bufferView"]], dt, ac["count"] * k, ac.get("byteOffset", 0)).reshape(-1, k).copy()
    else: out = np.zeros((ac["count"], k), dt)                    # 빈 곳은 0 (모양 키처럼 '드문 자료' sparse 로 저장된 것)
    sp = ac.get("sparse")
    if sp:
        ii = np.frombuffer(views[sp["indices"]["bufferView"]], np.dtype(COMP[sp["indices"]["componentType"]]), sp["count"], sp["indices"].get("byteOffset", 0)).astype(np.int64)
        out[ii] = np.frombuffer(views[sp["values"]["bufferView"]], dt, sp["count"] * k, sp["values"].get("byteOffset", 0)).reshape(-1, k)
    return out
def add(j, views, arr, comp, typ, target=None, minmax=False):
    arr = np.ascontiguousarray(arr.astype(COMP[comp])); views.append(arr.tobytes())
    bv = {"buffer": 0, "byteLength": len(views[-1])}
    if target: bv["target"] = target
    j["bufferViews"].append(bv)
    ac = {"bufferView": len(j["bufferViews"]) - 1, "componentType": comp, "count": len(arr), "type": typ}
    if minmax: ac["min"] = arr.min(0).tolist(); ac["max"] = arr.max(0).tolist()
    j["accessors"].append(ac); return len(j["accessors"]) - 1
def save(j, views, p):
    out = bytearray()
    for i, v in enumerate(j["bufferViews"]):
        while len(out) % 4: out += b"\0"
        v["byteOffset"] = len(out); v["byteLength"] = len(views[i]); out += views[i]
    while len(out) % 4: out += b"\0"
    j["buffers"] = [{"byteLength": len(out)}]
    js = json.dumps(j, ensure_ascii=False, separators=(",", ":")).encode()
    while len(js) % 4: js += b" "
    open(p, "wb").write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(out)) + struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(out), 0x004E4942) + bytes(out))
