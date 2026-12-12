"""모델 편집기(웹 화면)에 넣을 자료 뽑기 — 얼굴 편집기를 넓힘 (사용자 2026-12-11 '얼굴편집기를 업데이트하여 모델편집기를 만들고 머리스타일 및 신체조건 의상도 포함':
   여자 옷만, 머리 35가지 전부 + 두 색 섞기, 체형 슬라이더 전부)
   MPFB 인물 .blend 에서 꺼내 실사3D/모델편집기/m/<번호>/ 에 씀:
     body.json + body.b64.txt  몸 전체(보조 점 뺌)·피부 그림·눈·눈썹·속눈썹, 슬라이더(얼굴 + 몸 부위 전부, MakeHuman target CC0)와 움직임,
                               전체 체형값(성별·나이·근육·몸무게·키·비율·가슴 크기·탄력·인종) = MPFB 로 여러 값에서 실제로 바꿔 본 모양(구간마다 직선)
     hair/<이름>.json·.b64.txt·.png  머리 35가지 — 이 몸에 맞춰 입힌 모양(가까운 몸 점 4개를 따라감)·그림, list.json, 미리보기(MakeHuman thumb)
     clothes/<이름>…                  여자 옷 — 같은 방식 + 그 옷이 가리는 몸 점(MPFB 'Delete' 무리, 몸 뚫고 나옴 막기)
   사용(저장소 맨 위에서): BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/모델편집기_자료.py -- <인물.blend> 실사3D/모델편집기/m/<번호> [--이름 여자모델1번]
        [--머리만 bob02,long01] [--옷만 …] [--몸만] (일부만 다시 뽑기)
        [--기준몸 실사3D/모델편집기/m/1/ref] 머리·옷을 기준 몸에 맞춰 뽑음(편집기 m/1 에 넣을 때)
        [--보조점 <파일이름>] 보조 점(helpers) 자리만 뽑고 끝(편집기가 올린 .mhclo 를 직접 입힐 때 씀)"""
import bpy, sys, os, glob, gzip, json, base64, shutil, numpy as np, mathutils, addon_utils
from PIL import Image
a = sys.argv[sys.argv.index("--") + 1:]

def _split_b64(path, lim=14_000_000):
    """아티팩트 한 파일 16MB 제한 — 길면 body.b64.txt + body.b64.2.txt 로 나눔(편집기가 이어 붙임)."""
    t = open(path).read().strip(); p2 = path[:-4] + ".2.txt"
    if len(t) <= lim:
        if os.path.exists(p2): os.remove(p2)
        return
    cut = lim - lim % 4
    open(path, "w").write(t[:cut]); open(p2, "w").write(t[cut:])

def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
src, out = a[0], a[1]
os.makedirs(out, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
# 얼굴 편집기의 한국어 이름표(KO)·무리(GROUPS)를 그대로 씀
_fe = open(os.path.join(HERE, "얼굴편집기_자료.py"), encoding="utf-8").read(); _ns = {}
exec(_fe[_fe.index("GROUPS = "):_fe.index("bpy.ops.wm.open_mainfile")], _ns); KO, FGROUPS = _ns["KO"], _ns["GROUPS"]
RES = os.environ["BLENDER_USER_RESOURCES"]; TG = RES + "/extensions/user_default/mpfb/data/targets/"; DATA = RES + "/extensions/.user/user_default/mpfb/data"
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService
from bl_ext.user_default.mpfb.entities.objectproperties import HumanObjectProperties
bpy.ops.wm.open_mainfile(filepath=src)
b = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith(".body"))
N = len(b.data.vertices)
for _a in [o for o in bpy.data.objects if o.type == "ARMATURE"]: _a.data.pose_position = "REST"   # 자세(팔 내림 등)를 빼고 처음 모양으로 — 1번은 위팔이 돌아가 있어 소매가 팔에서 떨어져 보였음(사용자 2026-12-11)

def mixkeys():
    kb = b.data.shape_keys.key_blocks; P = np.empty(N * 3, np.float32); kb["Basis"].data.foreach_get("co", P); P = P.reshape(N, 3).astype(np.float64)
    for k in kb[1:]:
        if k.value:
            x = np.empty(N * 3, np.float32); k.data.foreach_get("co", x); r = np.empty(N * 3, np.float32); k.relative_key.data.foreach_get("co", r)
            P += k.value * (x - r).reshape(N, 3).astype(np.float64)
    return P
def tw(p): return np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1).astype(np.float32)   # 블렌더(z 위) → 웹(y 위, 얼굴이 +z)

class Pack:
    """숫자 자료 묶음: arrays(이름 → [자리, 개수, 형]) + base64 글자 파일"""
    def __init__(s): s.bin = bytearray(); s.arrays = {}
    def put(s, name, arr):
        while len(s.bin) % 4: s.bin.append(0)
        arr = np.ascontiguousarray(arr); s.arrays[name] = [len(s.bin), int(arr.size), str(arr.dtype)]; s.bin.extend(arr.tobytes())
    def save(s, path): open(path, "w").write(base64.b64encode(bytes(s.bin)).decode())

def imgarr(img):
    w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px)
    return (np.clip(px.reshape(h, w, 4)[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)
def diffuse_img(o):
    def walk(nt):
        for n in nt.nodes:
            if n.type == "TEX_IMAGE" and n.image: yield n.image
            elif n.type == "GROUP" and n.node_tree: yield from walk(n.node_tree)
    for m in o.data.materials:
        if m and m.node_tree:
            im = [i for i in walk(m.node_tree) if not any(w in i.name.lower() for w in ("norm", "sss", "spec", "_새색", "bump", "rough"))]
            if im: return im[0]
    return None
CROP = {}
def mesh_geo(o, pk, key, polys, vmap, texmax, alpha, outdir):
    """(점, UV) 쌍으로 나눠 삼각형으로 + 그림(쓰는 UV 범위만 잘라 줄임)"""
    uvl = o.data.uv_layers.active.data if o.data.uv_layers.active else None; pairs = {}; pi = []; uv = []; tri = []
    for p in polys:
        ids = []
        for li in p.loop_indices:
            v = vmap[o.data.loops[li].vertex_index]; u = uvl[li].uv if uvl else (0, 0); k = (v, round(u[0], 5), round(u[1], 5))
            if k not in pairs: pairs[k] = len(pi); pi.append(v); uv.append((u[0], u[1]))
            ids.append(pairs[k])
        for j in range(1, len(ids) - 1): tri += [ids[0], ids[j], ids[j + 1]]
    uv = np.array(uv, np.float32); img = diffuse_img(o); fn = None; CROP[key] = None
    if img is not None and img.size[0] > 0:
        A = imgarr(img); H, W = A.shape[:2]
        u0, v0 = np.floor(uv.min(0) * [W, H] - 2).clip(0); u1, v1 = np.minimum(np.ceil(uv.max(0) * [W, H] + 2), [W, H])
        if u1 > u0 and v1 > v0:
            CROP[key] = [round(float(x), 6) for x in (u0 / W, v0 / H, u1 / W, v1 / H)]   # 자른 범위(0~1) — 편집기가 다른 재질 그림(통째)을 입힐 때 씀
            crop = A[int(H - v1):int(H - v0), int(u0):int(u1)]; uv = (uv * [W, H] - [u0, v0]) / [u1 - u0, v1 - v0]
            im = Image.fromarray(crop if alpha else crop[:, :, :3]); sc_ = texmax / max(im.size)
            if sc_ < 1: im = im.resize((max(1, round(im.size[0] * sc_)), max(1, round(im.size[1] * sc_))), Image.LANCZOS)
            fn = key + (".png" if alpha else ".jpg"); im.save(os.path.join(outdir, fn), **({"optimize": True} if alpha else {"quality": 85}))
    pk.put(key + "_pi", np.array(pi, np.uint32)); pk.put(key + "_uv", uv.astype(np.float32)); pk.put(key + "_tri", np.array(tri, np.uint32))
    return fn, len(pi), len(tri) // 3

# ── 몸 전체 (보조 점 helpers 뺌) ──
mask = next((m for m in b.modifiers if m.type == "MASK" and "helper" in m.name.lower()), None)
keep = np.ones(N, bool)
if mask:
    gi = b.vertex_groups[mask.vertex_group].index; keep[:] = False
    for v in b.data.vertices:
        if any(g.group == gi and g.weight > 0.5 for g in v.groups): keep[v.index] = True
    if mask.invert_vertex_group: keep = ~keep
polys = [p for p in b.data.polygons if all(keep[v] for v in p.vertices)]
used = np.array(sorted({v for p in polys for v in p.vertices})); gmap = {int(g): i for i, g in enumerate(used)}
P = mixkeys()
kb = b.data.shape_keys.key_blocks
def val(n): return float(kb[n].value) if n in kb else 0.0
def read_target(path):
    d = {}
    for l in gzip.open(path, "rt"):
        if not l.strip() or l.startswith("#"): continue
        i, x, y, z = l.split()
        if int(i) < N: d[int(i)] = (float(x) * 0.1, -float(z) * 0.1, float(y) * 0.1)
    return d
tj = json.load(open(TG + "target.json")); tfile = {os.path.basename(f)[:-10]: f for f in glob.glob(TG + "*/*.target.gz")}
# 몸 부위 이름표: 낱말을 풀어 한국어로 (얼굴은 얼굴 편집기 KO 그대로)
BG = [("torso", "몸통"), ("breast", "가슴"), ("hip", "골반·허리"), ("stomach", "배"), ("buttocks", "엉덩이"), ("pelvis", "골반"), ("arms", "팔"), ("hands", "손"),
      ("legs", "다리"), ("feet", "발"), ("measure", "치수"), ("asym", "얼굴 비대칭")]
W = {"upperarm": "위팔", "lowerarm": "아래팔", "upperleg": "허벅지", "lowerleg": "종아리", "leg": "다리", "arm": "팔", "hand": "손", "foot": "발", "fingers": "손가락", "wrist": "손목",
     "torso": "몸통", "breast": "가슴", "nipple": "유두", "hip": "골반", "waist": "허리", "stomach": "배", "navel": "배꼽", "pregnant": "배 나옴", "buttocks": "엉덩이", "pelvis": "아랫배", "tone": "탄탄함",
     "bust": "가슴", "underbust": "가슴 아래", "frontchest": "앞가슴", "napetowaist": "목덜미~허리", "waisttohip": "허리~골반", "shoulder": "어깨", "upperarm-length": "위팔 길이",
     "calf": "종아리", "thigh": "허벅지", "knee": "무릎", "ankle": "발목", "neck": "목", "valgus": "X자 다리", "bulge": "앞 볼록",
     "fat": "살", "muscle": "근육", "scale": "크기", "depth": "두께", "horiz": "너비", "vert": "높이", "circ": "둘레", "dist": "거리", "length": "길이", "height": "길이", "diameter": "굵기", "distance": "사이",
     "trans": "위치", "pectoral": "가슴 근육", "dorsi": "등 근육", "vshape": "역삼각 몸매", "hips": "엉덩이", "lowerlegs": "종아리", "upperlegs": "허벅지", "trunk": "몸통", "temple": "관자놀이",
     "asym": "비대칭", "asymm": "비대칭", "1": "1", "2": "2", "3": "3", "4": "4", "5": "5", "6": "6", "7": "7", "8": "8", "point": "모양(뾰족)", "size": "크기", "volume": "볼륨", "v": "", "measure": "", "brown": "눈썹", "cheek": "볼", "ear": "귀", "eye": "눈", "jaw": "턱", "mouth": "입", "nose": "코", "top": "위", "forehead": "이마", "chin": "턱"}
END = {("decr", "incr"): ("줄임", "늘림"), ("down", "up"): ("아래", "위"), ("in", "out"): ("안", "밖"), ("backward", "forward"): ("뒤", "앞"), ("l", "r"): ("왼쪽", "오른쪽"), ("square", "round"): ("각지게", "둥글게"), ("concave", "convex"): ("오목", "볼록")}
def ko_body(nm):
    t = nm.split("-")
    for (x, y), (lo, hi) in END.items():
        if len(t) > 2 and t[-2] == x and t[-1] == y:
            body = " ".join(W.get(w, w) for w in t[:-2] if W.get(w, w)); return body.strip() or nm, lo, hi
    return " ".join(W.get(w, w) for w in t if W.get(w, w)).strip() or nm, "", ""
targets = {}; sliders = []
def use(n):
    if n and n not in targets:
        d = read_target(tfile[n]); idx = [i for i in d if i in gmap]
        targets[n] = (np.array([gmap[i] for i in idx], np.uint32), np.array([d[i] for i in idx], np.float64).reshape(-1, 3), d)
    return n
MAINB = {"bust", "waist", "hips", "napetowaist", "upperleg-fat", "lowerleg-fat", "upperarm-fat", "buttocks-volume", "breast-volume", "stomach-pregnant", "shoulder", "neck"}
for g, glabel in [(g, l) for g, l in FGROUPS] + BG:
    if g not in tj: continue
    for c in tj[g]["categories"]:
        nm = c["name"]; o = c.get("opposites")
        if nm in KO: lab = KO[nm]; main = "*" in lab; parts = lab.replace("*", "").split("|"); lab0, lo, hi = parts[0], (parts[1] if len(parts) > 2 else ""), (parts[2] if len(parts) > 2 else "")
        else: lab0, lo, hi = ko_body(nm); main = any(m in nm for m in MAINB)
        if o:
            if c["has_left_and_right"]: neg = [o["negative-left"], o["negative-right"]]; pos = [o["positive-left"], o["positive-right"]]
            else: neg = [o["negative-unsided"]]; pos = [o["positive-unsided"]]
        else: neg = []; pos = list(c.get("targets", []))
        neg = [use(n) for n in neg if n in tfile]; pos = [use(n) for n in pos if n in tfile]
        if not neg and not pos: continue
        v0 = (val(pos[0]) if pos else 0) - (val(neg[0]) if neg else 0)
        sliders.append({"id": nm, "group": glabel, "part": "얼굴" if g in dict(FGROUPS) or g == "asym" else "몸", "label": lab0, "lo": lo, "hi": hi, "main": main,
                        "neg": neg, "pos": pos, "v0": round(v0, 3), "mhm": g})
# 커뮤니티 모양(커뮤니티모양_설치.py 로 넣은 손마디·코·귀·볼 target, 사용자 2026-12-12) → '얼굴 추가 모양'·'몸 추가 모양' 슬라이더(0~1)
_CL = os.path.join(HERE, "커뮤니티모양.json"); XG = []
if os.path.exists(_CL):
    for n, c in json.load(open(_CL, encoding="utf-8")).items():
        if n not in tfile: continue
        gl = c["part"] + " 추가 모양"; XG += [gl] if gl not in XG else []
        sliders.append({"id": n, "group": gl, "part": c["part"], "label": c["label"], "lo": "", "hi": "", "main": True, "neg": [], "pos": [use(n)], "v0": round(val(n), 3), "mhm": "community"})
# 슬라이더를 모두 0 으로 한 바탕 = 지금 모양 − Σ 값×움직임
sd = np.zeros((N, 3))
for n in targets:
    v = val(n)
    if v:
        for i, d in targets[n][2].items(): sd[i] += v * np.array(d)
base = P - sd
# 전체 체형값: 지금 값에서 여러 값으로 실제로 바꿔 본 모양(구간마다 직선으로 이음)
MAC = [("gender", "성별", "여자", "남자"), ("age", "나이", "어리게", "나이 들게"), ("muscle", "근육", "적게", "많이"), ("weight", "몸무게", "마르게", "통통하게"),
       ("height", "키", "작게", "크게"), ("proportions", "몸 비율", "보통", "이상적(다리 김)"), ("cupsize", "가슴 크기", "작게", "크게"), ("firmness", "가슴 탄력", "처지게", "탄탄하게"),
       ("caucasian", "서양인 섞기", "", "많이"), ("african", "아프리카인 섞기", "", "많이")]
STEPS = [0.0, 0.25, 0.5, 0.75, 1.0]
mac0 = {k: float(HumanObjectProperties.get_value(k, entity_reference=b)) for k, *_ in MAC + [("asian",)]}
macros = []; mpk = {}
def set_macro(k, v):
    if k in ("caucasian", "african"):                                    # 인종: 아시아인 = 1 − 서양인 − 아프리카인
        other = "african" if k == "caucasian" else "caucasian"; ov = mac0[other]; v = min(v, 1 - ov)
        HumanObjectProperties.set_value(k, v, entity_reference=b); HumanObjectProperties.set_value("asian", max(0.0, 1 - v - ov), entity_reference=b)
    else: HumanObjectProperties.set_value(k, v, entity_reference=b)
    TargetService.reapply_macro_details(b)
if "--머리만" not in a and "--옷만" not in a:
    for k, lab, lo, hi in MAC:
        shapes = []
        for s_ in STEPS:
            set_macro(k, s_); shapes.append(mixkeys() - P)
        set_macro(k, mac0[k])
        if k in ("caucasian", "african"): HumanObjectProperties.set_value("asian", mac0["asian"], entity_reference=b); TargetService.reapply_macro_details(b)
        mx = max(float(np.abs(s__[used]).max()) for s__ in shapes) or 1.0
        macros.append({"id": k, "label": lab, "lo": lo, "hi": hi, "v0": round(mac0[k], 3), "steps": STEPS, "scale": mx})
        mpk[k] = [np.round(tw(s__[used]) / mx * 32767).astype(np.int16) for s__ in shapes]
        print("체형값", k, "지금", round(mac0[k], 3), "최대 움직임", round(mx, 4))
    P2 = mixkeys(); print("체형값 되돌림 확인(m)", round(float(np.abs(P2 - P).max()), 6))

    pk = Pack(); pk.put("body_pos", tw(base[used]))
    fn, npi, ntri = mesh_geo(b, pk, "body", polys, gmap, 2048, False, out); parts = [{"key": "body", "tex": fn, "kind": "skin", "crop": CROP["body"]}]
    print("몸 꼭짓점", len(used), "나눈 뒤", npi, "삼각형", ntri)
    kd = mathutils.kdtree.KDTree(len(used))
    for i, p in enumerate(P[used]): kd.insert(p, i)
    kd.balance(); sdu = sd[used]
    def bind(o, cw):
        n = len(o.data.vertices); c = np.array([o.matrix_world @ v.co for v in o.data.vertices]) if cw is None else cw
        fi = np.zeros((n, 4), np.uint32); fw = np.zeros((n, 4), np.float32); c0 = c.copy()
        for i in range(n):
            nb = kd.find_n(c[i], 4); w = np.array([1 / (d + 1e-4) for _, _, d in nb]); w /= w.sum()
            fi[i] = [j for _, j, _ in nb]; fw[i] = w; c0[i] -= (w[:, None] * sdu[fi[i]]).sum(0)
        return c0, fi, fw
    browval = ""
    for o in bpy.data.objects:
        if o.type != "MESH" or o is b: continue
        nm = o.name.lower(); kind = "eye" if "high-poly" in nm or "low-poly" in nm else "brow" if "eyebrow" in nm else "lash" if "eyelash" in nm else None
        if not kind: continue
        cw_ = None
        if kind == "brow":                                            # 눈썹: 모델에 넣은 크기·모양(눈썹변형)을 빼고 처음 눈썹을 내보냄 — 편집기가 '눈썹값'으로 다시 바꿔 보여 줌(두 번 바뀌지 않게)
            at_ = o.data.attributes.get("눈썹변형"); co_ = np.array([v.co[:] for v in o.data.vertices])
            if at_:
                dd_ = np.zeros(len(co_) * 3, np.float32); at_.data.foreach_get("vector", dd_); co_ = co_ - dd_.reshape(-1, 3)
            cw_ = np.array([o.matrix_world @ mathutils.Vector(c) for c in co_]); browval = o.get("눈썹값", "")
        c0, fi, fw = bind(o, cw_); pk.put(kind + "_pos", tw(c0)); pk.put(kind + "_fi", fi); pk.put(kind + "_fw", fw)
        fn, _, _ = mesh_geo(o, pk, kind, list(o.data.polygons), list(range(len(o.data.vertices))), 512, True, out); parts.append({"key": kind, "tex": fn, "kind": kind, "crop": CROP[kind]})
    tmeta = {}
    for n, (idx, d, _) in targets.items():
        scl = float(np.abs(d).max()) if len(d) else 1.0
        pk.put("t_" + n + "_i", idx); pk.put("t_" + n + "_d", np.round(tw(d) / scl * 32767).astype(np.int16)); tmeta[n] = {"scale": scl}
    for k, arrs in mpk.items():
        for j, ar in enumerate(arrs): pk.put("m_" + k + "_" + str(j), ar)
    meta = {"name": opt("--이름", os.path.splitext(os.path.basename(src))[0]), "source": os.path.basename(src), "nbody": int(len(used)), "parts": parts, "arrays": pk.arrays,
            "sliders": sliders, "targets": tmeta, "groups": [g for _, g in FGROUPS] + [g for _, g in BG] + sorted(XG), "macros": macros, "brow": browval, "units": "m, y 위, 얼굴 +z"}
    json.dump(meta, open(os.path.join(out, "body.json"), "w", encoding="utf-8"), ensure_ascii=False); pk.save(os.path.join(out, "body.b64.txt")); _split_b64(os.path.join(out, "body.b64.txt"))
    print("몸 자료", len(pk.bin) // 1024, "KB, 슬라이더", len(sliders), "(얼굴", sum(s["part"] == "얼굴" for s in sliders), "몸", sum(s["part"] == "몸" for s in sliders), "), 체형값", len(macros))
else:
    kd = mathutils.kdtree.KDTree(len(used))
    for i, p in enumerate(P[used]): kd.insert(p, i)
    kd.balance(); sdu = sd[used]

# ── 기준 몸(m/1/ref)으로 옮기기: 편집기의 머리·옷은 기준 몸에 맞춰 둔 모양이라, 지금 blend 몸과 다르면 그 차이만큼 옮김 ──
REFD = None
if opt("--기준몸"):
    _rm = json.load(open(opt("--기준몸") + ".json", encoding="utf-8")); _rb = base64.b64decode(open(opt("--기준몸") + ".b64.txt").read())
    _o, _n, _t = _rm["arrays"]["body_pos"]; REF = np.frombuffer(_rb, _t, _n, _o).reshape(-1, 3).astype(np.float64)
    REFD = REF - tw(base[used]).astype(np.float64); print("기준 몸과 차이(m) 최대", round(float(np.abs(REFD).max()), 4))
def to_ref(c0w, fi, fw): return c0w if REFD is None else (c0w + (fw[:, :, None] * REFD[fi]).sum(1)).astype(np.float32)
if opt("--보조점"):   # 사용자 2026-12-11 '의상이나 머리스타일은 오프라인파일 업로드가능하게': 편집기가 올린 MakeHuman 옷(.mhclo)을 직접 입히려면 보조 점(helpers, 몸 뒤 숨은 점) 자리가 필요
    hel = np.array([i for i in range(N) if i not in gmap]); hb = base[hel]
    fi = np.zeros((len(hel), 4), np.uint32); fw = np.zeros((len(hel), 4), np.float32)
    for j, p in enumerate(hb):
        nb = kd.find_n(P[hel[j]], 4); w = np.array([1 / (d + 1e-4) for _, _, d in nb]); w /= w.sum(); fi[j] = [i for _, i, _ in nb]; fw[j] = w
    hp = to_ref(tw(hb), fi, fw); pk = Pack(); pk.put("hpos", hp.astype(np.float32))
    json.dump({"first": int(hel[0]), "count": int(len(hel)), "contiguous": bool((np.diff(hel) == 1).all()), "nbody": int(len(used)), "arrays": pk.arrays},
              open(opt("--보조점") + ".json", "w", encoding="utf-8")); pk.save(opt("--보조점") + ".b64.txt")
    print("보조 점", len(hel), "첫 번호", hel[0], "이어짐", bool((np.diff(hel) == 1).all()), "→", opt("--보조점")); sys.exit(0)

# ── 머리·옷: 하나씩 입혀 맞춘 모양을 뽑고 지움 ──
def is_asset(o, typ): return any(isinstance(o[k], str) and o[k].lower() == typ for k in o.keys())
for o in [o for o in bpy.data.objects if (o.type == "MESH" and (is_asset(o, "hair") or is_asset(o, "clothes"))) or o.type == "CURVES" or o.name.startswith("머리밑")]:
    bpy.data.objects.remove(o)
for m in [m for m in b.modifiers if m.type == "MASK" and m.name.startswith("Delete.")]: b.modifiers.remove(m)
bpy.context.view_layer.update()
def export_asset(kind, name, path, only):
    if only and name not in only: return None
    d = os.path.join(out, kind); os.makedirs(d, exist_ok=True)
    before = set(bpy.data.objects); mods0 = {m.name for m in b.modifiers}
    try: HumanService.add_mhclo_asset(path, b, asset_type=("Hair" if kind == "hair" else "Clothes"), subdiv_levels=0, material_type="MAKESKIN")
    except Exception as e: print("  못 입힘", name, e); return None
    new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    if not new: return None
    o = new[0]; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg); me = ev.to_mesh(); cw = np.array([o.matrix_world @ v.co for v in me.vertices]); ev.to_mesh_clear()
    if len(cw) != len(o.data.vertices): cw = np.array([o.matrix_world @ v.co for v in o.data.vertices])
    c0, fi, fw = (lambda r: r)(bind_asset(cw))
    pk = Pack(); pk.put("pos", to_ref(tw(c0), fi, fw)); pk.put("fi", fi); pk.put("fw", fw)
    fn, npi, ntri = mesh_geo(o, pk, name, list(o.data.polygons), list(range(len(o.data.vertices))), 1024 if kind == "hair" else 768, kind == "hair", d)
    hide = []
    for m in [m for m in b.modifiers if m.type == "MASK" and m.name not in mods0]:      # 옷이 가리는 몸 점(뚫고 나옴 막기)
        if m.vertex_group in b.vertex_groups:
            gi = b.vertex_groups[m.vertex_group].index
            hide = [gmap[v.index] for v in b.data.vertices if v.index in gmap and any(g.group == gi and g.weight > 0.5 for g in v.groups)]
        b.modifiers.remove(m)
    if hide: pk.put("hide", np.array(hide, np.uint32))
    json.dump({"name": name, "kind": kind, "tex": fn, "arrays": pk.arrays}, open(os.path.join(d, name + ".json"), "w", encoding="utf-8"), ensure_ascii=False); pk.save(os.path.join(d, name + ".b64.txt"))
    th = os.path.join(os.path.dirname(path), name + ".thumb")
    if os.path.exists(th):
        try: Image.open(th).convert("RGB").resize((96, 96)).save(os.path.join(d, name + "_t.jpg"), quality=80)
        except Exception: pass
    for x in new: bpy.data.objects.remove(x)
    print(" ", kind, name, "꼭짓점", npi, "삼각형", ntri, "가림", len(hide), "자료", len(pk.bin) // 1024, "KB")
    return {"key": name, "thumb": name + "_t.jpg" if os.path.exists(os.path.join(d, name + "_t.jpg")) else None}
def bind_asset(c):
    n = len(c); fi = np.zeros((n, 4), np.uint32); fw = np.zeros((n, 4), np.float32); c0 = c.copy()
    for i in range(n):
        nb = kd.find_n(c[i], 4); w = np.array([1 / (dd + 1e-4) for _, _, dd in nb]); w /= w.sum()
        fi[i] = [j for _, j, _ in nb]; fw[i] = w; c0[i] -= (w[:, None] * sdu[fi[i]]).sum(0)
    return c0, fi, fw
FEMALE_SKIP = ("male", "hero_boots", "fedora", "polo", "worksuit", "mycenaean")
MALE_ONLY = ("male_casualsuit", "male_elegantsuit", "male_worksuit", "male_polo", "male_boots", "t-shirt_male", "boots_male")
def female(n):   # 사용자 2026-12-11 '옷도 전부보이게' → 기본 전부, 단 남자 옷 12벌은 뺌(사용자 2026-12-11 '네': 편집기 파일 수 512개 한도 — 새 머리 자리)
    if "female" not in n and any(s in n for s in MALE_ONLY): return False
    return "--여자옷만" not in a or ("female" in n) or not any(s in n for s in FEMALE_SKIP) and not n.startswith("shoes0")
if opt("--목록"):   # [[kind, 이름, mhclo 경로], …] 만 뽑음 (편집기_추가자료.py — 서버의 MakeHuman 자료 전부, 사용자 2026-12-12 '서버의 모든걸 적용가능하게')
    for kind_, n_, p_ in json.load(open(opt("--목록"), encoding="utf-8")):
        try: export_asset(kind_, n_, p_, None)
        except Exception as e: print("  못 뽑음", n_, e)
    sys.exit(0)
if "--몸만" not in a:
    only_h = set(opt("--머리만").split(",")) if opt("--머리만") else None
    only_c = set(opt("--옷만").split(",")) if opt("--옷만") else None
    if not only_c or only_h:
        HL = [r for r in (export_asset("hair", n, f"{DATA}/hair/{n}/{n}.mhclo", only_h) for n in sorted(os.listdir(f"{DATA}/hair")) if os.path.exists(f"{DATA}/hair/{n}/{n}.mhclo")) if r]
        if not only_h: json.dump(HL, open(os.path.join(out, "hair", "list.json"), "w", encoding="utf-8"), ensure_ascii=False)
    if not only_h or only_c:
        CL = [r for r in (export_asset("clothes", n, f"{DATA}/clothes/{n}/{n}.mhclo", only_c) for n in sorted(os.listdir(f"{DATA}/clothes")) if female(n) and os.path.exists(f"{DATA}/clothes/{n}/{n}.mhclo")) if r]
        if not only_c: json.dump(CL, open(os.path.join(out, "clothes", "list.json"), "w", encoding="utf-8"), ensure_ascii=False)
lp = os.path.join(os.path.dirname(os.path.abspath(out)), "list.json")
if os.path.basename(os.path.dirname(os.path.abspath(out))) == "m":
    L = json.load(open(lp, encoding="utf-8")) if os.path.exists(lp) else []; k = os.path.basename(os.path.abspath(out))
    old = next((m for m in L if m["key"] == k), {}); e = {**old, "key": k, "name": opt("--이름", old.get("name", k))}
    # 머리·옷 자료가 없는 모델(--몸만)은 1번의 머리·옷 자료를 같이 씀(편집기가 기준 몸 m/1/ref 로 맞춰 따라가게 함)
    if not os.path.exists(os.path.join(out, "hair", "list.json")) and k != "1": e.setdefault("lib", "1")
    L = sorted([m for m in L if m["key"] != k] + [e], key=lambda m: int(m["key"]) if m["key"].isdigit() else 999)
    json.dump(L, open(lp, "w", encoding="utf-8"), ensure_ascii=False)
print("끝", out)
