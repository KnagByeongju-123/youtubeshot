"""얼굴 편집기(웹 화면)에 넣을 자료 뽑기 (사용자 2026-12-05 '얼굴형을 바꾸는 html 을 만들어 고친 뒤 3D 를 고칠 수 있게')
   MPFB 인물 .blend 에서 머리 부분(몸·눈·눈썹·속눈썹·머리카락)과 MakeHuman 얼굴 슬라이더(CC0 target)를 꺼내
   실사3D/얼굴편집기/ 에 face.json · face.b64.txt · 그림(피부·눈·눈썹·속눈썹·머리)을 씀 → index.html 이 읽어 화면에서 바로 얼굴이 바뀜.
   화면에서 고친 값(--모양 글)은 얼굴형_바꾸기.py --모양 "<글>" 로 3D 에 그대로 들어감.
   먼저: bash 실사3D/준비.sh, .bpy_venv/bin/pip install pillow
   사용(저장소 맨 위에서): BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/얼굴편집기_자료.py -- <인물.blend> [결과폴더=실사3D/얼굴편집기] [--이름 여자모델8번] [--머리카락(넣기, 기본은 뺌)]"""
import bpy, sys, os, glob, gzip, json, numpy as np, mathutils
from PIL import Image
a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
src = a[0]; out = a[1] if len(a) > 1 and not a[1].startswith("--") else "실사3D/얼굴편집기"
os.makedirs(out, exist_ok=True)
RES = os.environ['BLENDER_USER_RESOURCES']; TG = RES + "/extensions/user_default/mpfb/data/targets/"
GROUPS = [("head", "얼굴형"), ("chin", "턱"), ("cheek", "볼·광대"), ("forehead", "이마"), ("eyes", "눈"), ("eyebrows", "눈썹"), ("nose", "코"), ("mouth", "입"), ("ears", "귀"), ("neck", "목")]
# 슬라이더 이름(한국어): 이름, 왼쪽 끝 말, 오른쪽 끝 말.  [주요] = 처음부터 보이는 것, 나머지는 '더 보기'
KO = {
 "head-oval": "계란형*", "head-round": "둥근형*", "head-invertedtriangular": "역삼각형(V라인)*", "head-diamond": "마름모형", "head-rectangular": "긴 네모형", "head-square": "네모형", "head-triangular": "세모형(아래가 넓음)",
 "head-scale-horiz-decr-incr": "얼굴 너비*|좁게|넓게", "head-scale-vert-decr-incr": "얼굴 길이*|짧게|길게", "head-scale-depth-decr-incr": "머리 앞뒤 두께|얇게|두껍게", "head-fat-decr-incr": "얼굴 살*|빼기|찌우기",
 "head-age-decr-incr": "얼굴 나이|어리게|나이 들게", "head-angle-in-out": "머리 기울기|안|밖", "head-back-scale-depth-decr-incr": "뒤통수|납작|볼록", "head-trans-backward-forward": "머리 자리 앞뒤|뒤|앞",
 "head-trans-down-up": "머리 자리 위아래|아래|위", "head-trans-in-out": "머리 자리 좌우|안|밖",
 "chin-width-decr-incr": "턱 너비*|좁게|넓게", "chin-height-decr-incr": "턱 길이*|짧게|길게", "chin-bones-decr-incr": "턱뼈(각진 턱)*|갸름|각지게", "chin-prominent-decr-incr": "턱끝 앞으로*|들어가게|나오게",
 "chin-triangle": "뾰족한 턱*", "chin-jaw-drop-decr-incr": "턱선 높이|올림|내림", "chin-cleft-decr-incr": "턱 가운데 골|없게|깊게", "chin-prognathism-decr-incr": "아래턱 앞뒤|뒤|앞",
 "cheek-bones-decr-incr": "광대뼈*|작게|크게", "cheek-volume-decr-incr": "볼살*|빼기|통통", "cheek-inner-decr-incr": "앞볼|꺼지게|볼록", "cheek-trans-down-up": "볼 높이|아래|위",
 "forehead-temple-decr-incr": "관자놀이*|좁게|넓게", "forehead-scale-vert-decr-incr": "이마 높이*|낮게|높게", "forehead-trans-backward-forward": "이마 앞뒤|뒤|앞", "forehead-nubian-decr-incr": "이마 둥글기|납작|볼록",
 "eye-scale-decr-incr": "눈 크기*|작게|크게", "eye-height2-decr-incr": "눈 세로 길이(가운데)*|가늘게|동그랗게", "eye-height1-decr-incr": "눈 세로 길이(안쪽)|가늘게|크게", "eye-height3-decr-incr": "눈 세로 길이(바깥쪽)|가늘게|크게",
 "eye-corner2-down-up": "눈꼬리(바깥)*|내림|올림", "eye-corner1-down-up": "눈 앞머리(안쪽)*|내림|올림", "eye-trans-in-out": "눈 사이*|가깝게|멀게", "eye-trans-down-up": "눈 높이*|아래|위",
 "eye-epicanthus-in-out": "앞트임(몽고주름)|덮임|트임", "eye-eyefold-down-up": "쌍꺼풀 높이|낮게|높게", "eye-eyefold-angle-down-up": "쌍꺼풀 기울기|내림|올림", "eye-eyefold-concave-convex": "눈두덩|꺼지게|도톰",
 "eye-bag-decr-incr": "눈 밑 살|없게|도톰", "eye-bag-height-decr-incr": "눈 밑 살 높이|낮게|높게", "eye-bag-in-out": "눈 밑 살 앞뒤|안|밖", "eye-push1-in-out": "눈 깊이(안쪽)|깊게|나오게", "eye-push2-in-out": "눈 깊이(바깥쪽)|깊게|나오게",
 "eyebrows-trans-down-up": "눈썹 높이*|아래|위", "eyebrows-angle-down-up": "눈썹 기울기*|처지게|올라가게", "eyebrows-trans-backward-forward": "눈썹뼈 앞뒤|뒤|앞",
 "nose-scale-horiz-decr-incr": "코 너비*|좁게|넓게", "nose-scale-vert-decr-incr": "코 길이*|짧게|길게", "nose-scale-depth-decr-incr": "코 높이(앞으로)*|낮게|높게", "nose-point-down-up": "코끝 방향*|내림|올림(들창)",
 "nose-point-width-decr-incr": "코끝 너비*|뾰족|뭉툭", "nose-nostrils-width-decr-incr": "콧볼 너비*|좁게|넓게", "nose-volume-decr-incr": "코 살|빼기|두툼", "nose-flaring-decr-incr": "콧구멍 벌어짐|좁게|넓게",
 "nose-width1-decr-incr": "콧대 너비(위)|좁게|넓게", "nose-width2-decr-incr": "콧대 너비(가운데)|좁게|넓게", "nose-width3-decr-incr": "콧대 너비(아래)|좁게|넓게", "nose-hump-decr-incr": "콧등 혹(매부리)|없게|있게",
 "nose-curve-concave-convex": "콧등 곡선|오목|볼록", "nose-greek-decr-incr": "콧대 뿌리(미간) 높이|낮게|높게", "nose-nostrils-angle-down-up": "콧볼 기울기|내림|올림", "nose-septumangle-decr-incr": "코 밑 기둥 기울기|내림|올림",
 "nose-base-down-up": "코 밑 높이|아래|위", "nose-compression-compress-uncompress": "코 눌림|납작|오똑", "nose-trans-backward-forward": "코 자리 앞뒤|뒤|앞", "nose-trans-down-up": "코 자리 위아래|아래|위", "nose-trans-in-out": "코 자리 좌우|안|밖",
 "mouth-scale-horiz-decr-incr": "입 너비*|작게|크게", "mouth-angles-down-up": "입꼬리*|내림|올림", "mouth-upperlip-volume-decr-incr": "윗입술 두께*|얇게|도톰", "mouth-lowerlip-volume-decr-incr": "아랫입술 두께*|얇게|도톰",
 "mouth-trans-down-up": "입 높이*|아래|위", "mouth-cupidsbow-decr-incr": "윗입술 산(큐피드 활)|밋밋|뚜렷", "mouth-cupidsbow-width-decr-incr": "윗입술 산 너비|좁게|넓게", "mouth-scale-vert-decr-incr": "입술 세로 길이|얇게|두껍게",
 "mouth-scale-depth-decr-incr": "입 앞뒤 두께|얇게|두껍게", "mouth-upperlip-height-decr-incr": "윗입술 높이|낮게|높게", "mouth-lowerlip-height-decr-incr": "아랫입술 높이|낮게|높게", "mouth-upperlip-width-decr-incr": "윗입술 너비|좁게|넓게",
 "mouth-lowerlip-width-decr-incr": "아랫입술 너비|좁게|넓게", "mouth-upperlip-ext-down-up": "윗입술 양끝|내림|올림", "mouth-lowerlip-ext-down-up": "아랫입술 양끝|내림|올림", "mouth-upperlip-middle-down-up": "윗입술 가운데|내림|올림",
 "mouth-lowerlip-middle-down-up": "아랫입술 가운데|내림|올림", "mouth-philtrum-volume-decr-incr": "인중 골|얕게|깊게", "mouth-laugh-lines-in-out": "팔자 주름|깊게|없게", "mouth-dimples-in-out": "보조개|들어가게|나오게",
 "mouth-trans-backward-forward": "입 자리 앞뒤(돌출)|뒤|앞", "mouth-trans-in-out": "입 자리 좌우|안|밖",
 "ear-scale-decr-incr": "귀 크기*|작게|크게", "ear-wing-decr-incr": "귀 벌어짐*|붙게|벌어지게", "ear-lobe-decr-incr": "귓불|작게|크게", "ear-scale-vert-decr-incr": "귀 길이|짧게|길게", "ear-scale-depth-decr-incr": "귀 두께|얇게|두껍게",
 "ear-flap-decr-incr": "귓바퀴|작게|크게", "ear-rot-backward-forward": "귀 기울기|뒤|앞", "ear-trans-backward-forward": "귀 자리 앞뒤|뒤|앞", "ear-trans-down-up": "귀 자리 위아래|아래|위",
 "ear-shape-square-round": "귀 모양|네모|둥글게", "ear-shape-pointed-triangle": "귀 끝|뾰족|세모",
 "neck-scale-horiz-decr-incr": "목 굵기(좌우)*|가늘게|굵게", "neck-scale-vert-decr-incr": "목 길이*|짧게|길게", "neck-scale-depth-decr-incr": "목 굵기(앞뒤)|가늘게|굵게", "neck-double-decr-incr": "이중 턱|없게|있게",
 "neck-back-scale-depth-decr-incr": "목 뒤 살|빼기|두툼", "neck-trans-backward-forward": "목 자리 앞뒤|뒤|앞", "neck-trans-down-up": "목 자리 위아래|아래|위", "neck-trans-in-out": "목 자리 좌우|안|밖",
 "measure-neck-circ-decr-incr": "목 둘레|가늘게|굵게", "measure-neck-height-decr-incr": "목 높이|짧게|길게",
}
# 화면에서 손가락으로 끄는 점: 이름, 이 점을 끌면 움직이는 슬라이더들, 점 자리를 정하는 target(가장 크게 움직이는 꼭짓점)
HANDLES = [
 ("턱끝", ["chin-height-decr-incr", "chin-prominent-decr-incr"], "chin-height-incr", 0),
 ("턱 옆", ["chin-width-decr-incr", "chin-bones-decr-incr"], "chin-width-incr", 1),
 ("광대", ["cheek-bones-decr-incr"], "l-cheek-bones-incr", 1),
 ("볼", ["cheek-volume-decr-incr"], "l-cheek-volume-incr", 1),
 ("얼굴 옆", ["head-scale-horiz-decr-incr"], "head-scale-horiz-incr", 1),
 ("이마", ["forehead-scale-vert-decr-incr", "forehead-trans-backward-forward"], "forehead-scale-vert-incr", 0),
 ("눈꼬리", ["eye-corner2-down-up", "eye-trans-in-out"], "l-eye-corner2-up", 1),
 ("눈 앞머리", ["eye-corner1-down-up"], "l-eye-corner1-up", 1),
 ("눈 위", ["eye-height2-decr-incr", "eye-trans-down-up"], "l-eye-height2-incr", 1),
 ("눈썹", ["eyebrows-trans-down-up", "eyebrows-angle-down-up"], "eyebrows-trans-up", 1),
 ("코끝", ["nose-point-down-up", "nose-scale-depth-decr-incr", "nose-scale-vert-decr-incr"], "nose-scale-depth-incr", 0),
 ("콧볼", ["nose-nostrils-width-decr-incr", "nose-scale-horiz-decr-incr"], "nose-nostrils-width-incr", 1),
 ("입꼬리", ["mouth-angles-down-up", "mouth-scale-horiz-decr-incr"], "mouth-scale-horiz-incr", 1),
 ("윗입술", ["mouth-upperlip-volume-decr-incr", "mouth-trans-down-up"], "mouth-upperlip-volume-incr", 0),
 ("아랫입술", ["mouth-lowerlip-volume-decr-incr"], "mouth-lowerlip-volume-incr", 0),
]
bpy.ops.wm.open_mainfile(filepath=src)
b = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith(".body")); kb = b.data.shape_keys.key_blocks
N = len(b.data.vertices)
def co(k):
    r = np.empty(N * 3, np.float32); k.data.foreach_get("co", r); return r.reshape(N, 3).astype(np.float64)
P = co(kb["Basis"])
for k in kb[1:]:
    if k.value: P = P + k.value * (co(k) - co(k.relative_key))
def read_target(path):
    d = {}
    for l in gzip.open(path, "rt"):
        if not l.strip() or l.startswith("#"): continue
        i, x, y, z = l.split()
        if int(i) < N: d[int(i)] = (float(x) * 0.1, -float(z) * 0.1, float(y) * 0.1)
    return d
# 머리 부분 꼭짓점: 정수리에서 아래로 0.36m (목·어깨 위까지), 보조 꼭짓점(helpers)은 뺌
mask = next((m for m in b.modifiers if m.type == "MASK" and "helper" in m.name.lower()), None)
keep = np.ones(N, bool)
if mask:
    gi = b.vertex_groups[mask.vertex_group].index; keep[:] = False
    for v in b.data.vertices:
        if any(g.group == gi and g.weight > 0.5 for g in v.groups): keep[v.index] = True
    if mask.invert_vertex_group: keep = ~keep
ztop = P[keep, 2].max(); cut = ztop - float(opt("--아래", 0.36))
inhead = keep & (P[:, 2] > cut)
polys = [p for p in b.data.polygons if all(inhead[v] for v in p.vertices)]
used = sorted({v for p in polys for v in p.vertices}); gmap = {g: i for i, g in enumerate(used)}; used = np.array(used)
print("머리 꼭짓점", len(used), "면", len(polys), "정수리", round(ztop, 3))
# 슬라이더 정의 (target.json) + 지금 값
tj = json.load(open(TG + "target.json")); tfile = {os.path.basename(f)[:-10]: f for f in glob.glob(TG + "*/*.target.gz")}
def val(n): return float(kb[n].value) if n in kb else 0.0
targets = {}; sliders = []
def use(n):
    if n and n not in targets:
        d = read_target(tfile[n]); idx = [i for i in d if i in gmap]
        targets[n] = (np.array([gmap[i] for i in idx], np.uint16), np.array([d[i] for i in idx], np.float32).reshape(-1, 3), d)
    return n
for g, glabel in GROUPS:
    for c in tj[g]["categories"]:
        nm = c["name"]; lab = KO.get(nm, nm); main = "*" in lab; parts = lab.replace("*", "").split("|")
        o = c.get("opposites")
        if o:
            if c["has_left_and_right"]: neg = [o["negative-left"], o["negative-right"]]; pos = [o["positive-left"], o["positive-right"]]
            else: neg = [o["negative-unsided"]]; pos = [o["positive-unsided"]]
        else:
            neg = []; pos = [t for t in c["targets"]]
        neg = [use(n) for n in neg if n in tfile]; pos = [use(n) for n in pos if n in tfile]
        v0 = (val(pos[0]) if pos else 0) - (val(neg[0]) if neg else 0)
        sliders.append({"id": nm, "group": glabel, "label": parts[0], "lo": parts[1] if len(parts) > 2 else "", "hi": parts[2] if len(parts) > 2 else "", "main": main, "neg": neg, "pos": pos, "v0": round(v0, 3), "mhm": g})
tnames = list(targets)
print("슬라이더", len(sliders), "target", len(tnames), "처음 값 있는 것", [(s["label"], s["v0"]) for s in sliders if s["v0"]])
# 얼굴 슬라이더를 모두 0 으로 한 바탕 모양 = 지금 모양 − Σ 값×움직임
face_d = np.zeros((N, 3))
for n in tnames:
    v = val(n)
    if v:
        for i, d in targets[n][2].items(): face_d[i] += v * np.array(d)
def tw(p): return np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1).astype(np.float32)   # 블렌더(z 위) → 웹(y 위, 얼굴이 +z)
bin_ = bytearray(); arrays = {}
def put(name, arr):
    while len(bin_) % 4: bin_.append(0)
    arrays[name] = [len(bin_), int(arr.size), str(arr.dtype)]; bin_.extend(np.ascontiguousarray(arr).tobytes())
def imgarr(img):
    w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px)
    return (np.clip(px.reshape(h, w, 4)[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)
def diffuse_img(o):
    def walk(nt):
        for n in nt.nodes:
            if n.type == "TEX_IMAGE" and n.image: yield n.image
            elif n.type == "GROUP" and n.node_tree: yield from walk(n.node_tree)
    im = [i for i in walk(o.data.materials[0].node_tree) if not any(w in i.name.lower() for w in ("norm", "sss", "spec", "_새색"))]
    return im[0]
def mesh_part(o, key, pos_local, polys_, vmap, texmax, alpha):
    """꼭짓점을 (자리, UV)쌍으로 나눠 삼각형으로. 그림은 쓰는 UV 범위만 잘라 줄임"""
    uvl = o.data.uv_layers.active.data; pairs = {}; pi = []; uv = []; tri = []
    for p in polys_:
        ids = []
        for li in p.loop_indices:
            v = vmap[o.data.loops[li].vertex_index]; u = uvl[li].uv; k = (v, round(u[0], 5), round(u[1], 5))
            if k not in pairs: pairs[k] = len(pi); pi.append(v); uv.append((u[0], u[1]))
            ids.append(pairs[k])
        for j in range(1, len(ids) - 1): tri += [ids[0], ids[j], ids[j + 1]]
    uv = np.array(uv, np.float32); A = imgarr(diffuse_img(o)); H, W = A.shape[:2]
    u0, v0 = np.floor(uv.min(0) * [W, H] - 2).clip(0); u1, v1 = np.minimum(np.ceil(uv.max(0) * [W, H] + 2), [W, H])
    crop = A[int(H - v1):int(H - v0), int(u0):int(u1)]; uv = (uv * [W, H] - [u0, v0]) / [u1 - u0, v1 - v0]
    im = Image.fromarray(crop if alpha else crop[:, :, :3]); s = texmax / max(im.size)
    if s < 1: im = im.resize((round(im.size[0] * s), round(im.size[1] * s)), Image.LANCZOS)
    fn = key + (".png" if alpha else ".jpg"); im.save(os.path.join(out, fn), **({} if alpha else {"quality": 88}))
    put(key + "_pi", np.array(pi, np.uint16 if len(pos_local) < 65536 else np.uint32)); put(key + "_uv", uv.astype(np.float32)); put(key + "_tri", np.array(tri, np.uint16 if len(pi) < 65536 else np.uint32))
    print(key, "꼭짓점", len(pos_local), "나눈 뒤", len(pi), "삼각형", len(tri) // 3, "그림", im.size, fn)
    return fn
base_head = (P - face_d)[used]
put("head_pos", tw(base_head)); parts = [{"key": "head", "tex": mesh_part(b, "head", base_head, polys, gmap, 2048, False), "kind": "skin"}]
# 따라가는 것들(눈·눈썹·속눈썹·머리카락): 가까운 머리 꼭짓점 4개가 움직인 만큼 따라감 (얼굴형_바꾸기.py 와 같은 방법)
kd = mathutils.kdtree.KDTree(len(used))
for i, p in enumerate(P[used]): kd.insert(p, i)
kd.balance(); fd_head = face_d[used]
def is_hair(o): return any(isinstance(o[k], str) and o[k].lower() == "hair" for k in o.keys()) or "hair" in o.name.lower()
for o in bpy.data.objects:
    if o.type != "MESH" or o is b: continue
    nm = o.name.lower(); kind = "eye" if "high-poly" in nm or "low-poly" in nm else "brow" if "eyebrow" in nm else "lash" if "eyelash" in nm else "hair" if is_hair(o) else None
    if not kind or (kind == "hair" and "--머리카락" not in a): continue      # 머리카락은 기본으로 뺌(사용자 결정 2026-12-05 '모델은 머리카락이 없어야 됨' — 얼굴형이 가려짐)
    n = len(o.data.vertices); c = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", c); c = c.reshape(n, 3).astype(np.float64)
    fi = np.zeros((n, 4), np.uint16); fw = np.zeros((n, 4), np.float32); c0 = c.copy()
    for i in range(n):
        nb = kd.find_n(c[i], 4); w = np.array([1 / (d + 1e-4) for _, _, d in nb]); w /= w.sum()
        fi[i] = [j for _, j, _ in nb]; fw[i] = w; c0[i] -= (w[:, None] * fd_head[fi[i]]).sum(0)
    key = kind; put(key + "_pos", tw(c0)); put(key + "_fi", fi); put(key + "_fw", fw)
    parts.append({"key": key, "tex": mesh_part(o, key, c0, list(o.data.polygons), list(range(n)), 512 if kind != "hair" else 1024, True), "kind": kind})
# 슬라이더 움직임(머리 부분만, 16비트로 줄여 담음)
tmeta = {}
for n in tnames:
    idx, d, _ = targets[n]; sc = float(np.abs(d).max()) if len(d) else 1.0
    put("t_" + n + "_i", idx); put("t_" + n + "_d", np.round(tw(d) / sc * 32767).astype(np.int16)); tmeta[n] = {"scale": sc, "v0": round(val(n), 4)}
handles = []
for label, sl, tname, both in HANDLES:
    idx, d, _ = targets[tname]; cand = [j for j in range(len(idx)) if (not both or base_head[idx[j], 0] > 0.004)] if len(idx) else []
    if both == 0: cand = sorted(cand, key=lambda j: abs(base_head[idx[j], 0]))[:max(6, len(cand) // 8)]    # 가운데 점은 얼굴 가운데 줄에서
    j = max(cand, key=lambda j: float(np.linalg.norm(d[j]))); vi = int(idx[j])
    mir = int(np.argmin(np.linalg.norm(base_head - base_head[vi] * [-1, 1, 1], axis=1))) if both else -1
    handles.append({"label": label, "sliders": sl, "v": vi, "mirror": mir})
other = [(k.name, round(float(k.value), 4)) for k in kb[1:] if k.value and k.name not in targets]
meta = {"name": opt("--이름", os.path.splitext(os.path.basename(src))[0]), "source": os.path.basename(src), "nhead": int(len(used)), "parts": parts, "arrays": arrays, "sliders": sliders, "targets": tmeta, "handles": handles,
        "groups": [g for _, g in GROUPS], "macros": other}
json.dump(meta, open(os.path.join(out, "face.json"), "w", encoding="utf-8"), ensure_ascii=False)
import base64; open(os.path.join(out, "face.b64.txt"), "w").write(base64.b64encode(bytes(bin_)).decode())   # 숫자 자료는 글자(base64)로 — 웹에 올릴 수 있는 파일 종류라야 해서
print("저장", out, "face.b64.txt", len(bin_) // 1024, "KB", "· 얼굴 말고 값이 있는 모양 키", len(other))
