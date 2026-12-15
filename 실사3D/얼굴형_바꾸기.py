"""MPFB 인물 .blend 의 얼굴형(모양 키)과 머리 모양을 바꿔 새 인물로 저장 + 캐릭터 시트
   (사용자 2026-12-04 '여자모델7번의 얼굴을 좀더 예쁘게, 머리스타일과 얼굴형을 바꿔 여자모델8번으로')
   · --모양 "head-oval=0.5,chin-width-decr=0.6": 몸 모양 키 값을 바꿈. 없는 키는 MPFB target 파일에서 새로 만듦.
     눈썹·속눈썹·눈·이·혀·옷깃은 가까운 몸 점이 움직인 만큼 따라감(둥근두상.py 와 같은 방법)
   · --체형 "weight=0.8,height=0.9": MakeHuman 전체 체형값(gender age muscle weight height proportions cupsize firmness caucasian african, 0~1)을 바꿈
     (사용자 2026-12-11 모델 편집기 '체형'). 옷·눈·눈썹·가닥 머리 곡선은 몸이 움직인 만큼 따라감
   · --머리 long01: 지금 머리를 지우고 MPFB 머리(data/hair: bob01 bob02 long01 ponytail01 braid01 short01~04)를 바뀐 두상에 맞춰 새로 입힘
     --머리색 0.16,0.11,0.09 (머리 그림에 곱하는 색, 기본 짙은 갈색)
   · --눈썹 "크기=0.2,아치=0.5,색=#3a2a20,진하기=0.3" (눈썹 크기·모양, 눈썹모양.py), --눈썹색 0.25,0.2,0.18 (눈썹 짙게), --피부그림 <png> (립스틱 칠한 피부 그림으로 바꿈)
   · --허리자름 <윗옷 이름>,<아래옷 이름>[,여유m]: 윗옷에 가려지는 아래옷 허리를 잘라 냄
   · --더옷 a+b: 지금 옷은 두고 더 입힘(장신구)
   · --옷 <옷>+<신발> [--옷색 이름=r,g,b;이름=r,g,b]: 옷을 갈아입힘 (data/clothes 이름, 드레스 묶음 dress01 은 준비.sh 가 받음)
   · --시트 <폴더> <이름>: 앞·왼옆·오른옆·뒤(투명 바탕 560×1120) + 얼굴 가까이 2장(<이름>_얼굴0·1.png)
   사용(저장소 맨 위에서): BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/얼굴형_바꾸기.py -- <원본.blend> <결과.blend> [옵션]"""
import bpy, sys, os, glob, gzip, math, numpy as np, mathutils
a = sys.argv[sys.argv.index("--") + 1:]
src, dst = a[0], a[1]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
import addon_utils; addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
RES = os.environ['BLENDER_USER_RESOURCES']
TG = RES + "/extensions/user_default/mpfb/data/targets/"
DATA = RES + "/extensions/.user/user_default/mpfb/data"
bpy.ops.wm.open_mainfile(filepath=src)
sc = bpy.context.scene
b = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith(".body")); kb = b.data.shape_keys.key_blocks
pre = b.name[:-5]
def co(k): return np.array([x.co for x in k.data])
def mix():
    P = co(kb["Basis"])
    for k in kb[1:]:
        if k.value: P = P + k.value * (co(k) - co(k.relative_key))
    return P
def read_target(name):
    f = glob.glob(TG + "*/" + name + ".target.gz"); assert f, ("target 없음", name)
    d = np.zeros((len(b.data.vertices), 3))
    for l in gzip.open(f[0], "rt"):
        if not l.strip() or l.startswith("#"): continue
        i, x, y, z = l.split()
        if int(i) < len(d): d[int(i)] = (float(x), -float(z), float(y))
    return d * 0.1
def tint(o, colstr):
    col = tuple(float(x) for x in colstr.split(",")); nt = o.data.materials[0].node_tree
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is not None and bsdf.inputs['Base Color'].links:
        s_ = bsdf.inputs['Base Color'].links[0].from_socket; m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = 'MULTIPLY'; m.inputs['Factor'].default_value = 1
        nt.links.new(s_, m.inputs[6]); m.inputs[7].default_value = (*col, 1); nt.links.new(m.outputs[2], bsdf.inputs['Base Color'])
    else:
        for tx in [n for n in nt.nodes if n.type == 'TEX_IMAGE']:
            for l in [l for l in tx.outputs['Color'].links if l.to_node.type != 'NORMAL_MAP']:
                m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = 'MULTIPLY'; m.inputs['Factor'].default_value = 1
                to = l.to_socket; nt.links.remove(l); nt.links.new(tx.outputs['Color'], m.inputs[6]); m.inputs[7].default_value = (*col, 1); nt.links.new(m.outputs[2], to)
HAIRS = ("bob", "long0", "ponytail", "braid", "short0", "afro")
def is_hair(o):   # MPFB 가 붙인 종류 표시(Hair)로 구분 — 커스텀 머리는 이름에 hair·bob 이 없을 수 있음(2번 머리가 안 지워져 새 머리와 겹쳤음)
    return any(isinstance(o[k], str) and o[k].lower() == "hair" for k in o.keys()) or any(h in o.name.lower() for h in HAIRS + ("hair",))
newhair = opt("--머리")
if newhair:
    for o in [o for o in bpy.data.objects if o.type == "MESH" and is_hair(o)]:
        print("머리 지움:", o.name); bpy.data.objects.remove(o)
    for o in [o for o in bpy.data.objects if o.type == "CURVES" or o.name.startswith("머리밑")]:   # 가닥 머리·두피 덮개도 지움 (새 머리로 다시 만듦)
        print("가닥 머리 지움:", o.name); bpy.data.objects.remove(o)
P0 = mix()
if opt("--체형"):                                                  # 모델 편집기 '체형' 값 (MPFB 체형값 → 체형 모양 다시 계산)
    from bl_ext.user_default.mpfb.services.targetservice import TargetService
    from bl_ext.user_default.mpfb.entities.objectproperties import HumanObjectProperties
    _mv = {k: float(HumanObjectProperties.get_value(k, entity_reference=b)) for k in ("caucasian", "african", "asian")}
    for it in opt("--체형").split(","):
        k_, v_ = it.split("="); k_ = k_.strip(); v_ = max(0.0, min(1.0, float(v_)))
        if k_ in ("caucasian", "african"):                           # 인종: 아시아인 = 1 − 서양인 − 아프리카인
            o_ = "african" if k_ == "caucasian" else "caucasian"; v_ = min(v_, 1 - _mv[o_]); _mv[k_] = v_
            HumanObjectProperties.set_value("asian", max(0.0, 1 - v_ - _mv[o_]), entity_reference=b)
        print("체형", k_, round(float(HumanObjectProperties.get_value(k_, entity_reference=b)), 3), "→", v_)
        HumanObjectProperties.set_value(k_, v_, entity_reference=b)
    TargetService.reapply_macro_details(b); kb = b.data.shape_keys.key_blocks
if opt("--모양"):
    B = co(kb["Basis"])
    for it in opt("--모양").split(","):
        k_, v_ = it.split("="); k_ = k_.strip(); v_ = float(v_)
        if k_ not in kb:
            D_ = read_target(k_); k = b.shape_key_add(name=k_, from_mix=False)
            for i, v in enumerate(k.data): v.co = B[i] + D_[i]
            kb = b.data.shape_keys.key_blocks; print("모양 키 새로:", k_)
        print("모양", k_, round(kb[k_].value, 3), "→", v_); kb[k_].value = v_
if opt("--모양") or opt("--체형"):
    P1 = mix(); D = P1 - P0
    print("최대 움직임(m)", round(float(np.linalg.norm(D, axis=1).max()), 4))
    kd = mathutils.kdtree.KDTree(len(P0))
    for i, p in enumerate(P0): kd.insert(p, i)
    kd.balance()
    for o in bpy.data.objects:
        if o.type != "MESH" or o is b: continue
        mv = 0
        for v in o.data.vertices:
            nb = kd.find_n(v.co, 6); w = np.array([1 / (d + 1e-4) for _, _, d in nb]); dd = np.array([D[i] for _, i, _ in nb])
            dv = (w[:, None] * dd).sum(0) / w.sum(); v.co += mathutils.Vector(dv); mv = max(mv, float(np.linalg.norm(dv)))
        o.data.update(); print("따라감", o.name, round(mv, 4))
    for o in [o for o in bpy.data.objects if o.type == "CURVES"]:      # 가닥 머리(LongHair)도 따라감
        pa = o.data.attributes["position"].data; mw = o.matrix_world; mi = mw.inverted(); mv = 0
        for e in pa:
            wp = mw @ e.vector; nb = kd.find_n(wp, 6); w = np.array([1 / (d + 1e-4) for _, _, d in nb]); dd = np.array([D[i] for _, i, _ in nb])
            dv = (w[:, None] * dd).sum(0) / w.sum(); e.vector = mi @ (wp + mathutils.Vector(dv)); mv = max(mv, float(np.linalg.norm(dv)))
        o.data.update_tag(); print("가닥 따라감", o.name, round(mv, 4))
    if opt("--체형"):                                                # 키·몸무게가 바뀌면 뼈대도 새 몸에 맞춤 (옷·머리는 위에서 점 따라가기로)
        from bl_ext.user_default.mpfb.services.rigservice import RigService
        rig_ = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
        if rig_: RigService.refit_existing_armature(rig_, b); print("뼈대 다시 맞춤", rig_.name)
if newhair:
    bpy.context.view_layer.update()
    h = HumanService.add_mhclo_asset(f"{DATA}/hair/{newhair}/{newhair}.mhclo", b, asset_type="Hair", subdiv_levels=1, material_type="MAKESKIN")
    print("머리 입힘:", h.name if h else h)
    tint(next(o for o in bpy.data.objects if o.type == "MESH" and newhair in o.name.lower()), opt("--머리색", "0.16,0.11,0.09"))
    # 머리카락 띄우기(사용자 2026-12-13 '머리뒤쪽 수정'): 두상·귀가 큰 모델은 살이 머리카락을 뚫고 나옴 → 몸 겉면에서 6mm 안쪽의 머리 점을 밖으로
    from mathutils.bvhtree import BVHTree
    ho = next(o for o in bpy.data.objects if o.type == "MESH" and newhair in o.name.lower())
    dg_ = bpy.context.evaluated_depsgraph_get(); be = b.evaluated_get(dg_); bme = be.to_mesh()
    bvh = BVHTree.FromPolygons([b.matrix_world @ v.co for v in bme.vertices], [p_.vertices[:] for p_ in bme.polygons])
    be.to_mesh_clear()
    hw, hinv = ho.matrix_world, ho.matrix_world.inverted(); moved = 0
    for v in ho.data.vertices:
        w_ = hw @ v.co; loc, nrm, _, dist = bvh.find_nearest(w_)
        if loc is None: continue
        if (w_ - loc).dot(nrm) < 0.006:
            v.co = hinv @ (loc + nrm * 0.006); moved += 1
    ho.data.update(); print("머리 띄움:", moved, "점")
if opt("--눈썹") == "없음":                                         # 3D 눈썹 지움 — 눈썹은 피부 그림에 그림(얼굴피부_입히기.py --눈썹그리기, 사용자 2026-12-14)
    for o in [o for o in bpy.data.objects if o.type == "MESH" and "eyebrow" in o.name.lower()]:
        print("3D 눈썹 지움", o.name); bpy.data.objects.remove(o, do_unlink=True)
if opt("--눈썹색"):                                                # 눈썹이 흐리면 짙게: 눈썹 그림에 곱하는 색 (예 0.25,0.2,0.18)
    for o in bpy.data.objects:
        if o.type == "MESH" and "eyebrow" in o.name.lower():
            tint(o, opt("--눈썹색")); print("눈썹 색", o.name)
            nt_ = o.data.materials[0].node_tree                      # 눈썹 그림이 옅어(투명) 거의 안 보임 → 불투명도를 키움(기본 1.6배, 3배는 그린 선처럼 보였음)
            for l in [l for l in nt_.links if l.to_socket.name == "Alpha" and l.to_node.type == 'BSDF_PRINCIPLED']:
                m_ = nt_.nodes.new('ShaderNodeMath'); m_.operation = 'MULTIPLY'; m_.use_clamp = True; m_.inputs[1].default_value = float(opt("--눈썹진하기", 1.6))
                fs, ts = l.from_socket, l.to_socket; nt_.links.remove(l); nt_.links.new(fs, m_.inputs[0]); nt_.links.new(m_.outputs[0], ts)
if opt("--눈썹") and opt("--눈썹") != "없음":                       # 눈썹 크기·모양·색·진하기 (모델 편집기 '눈썹' 탭, 셈은 눈썹모양.py — 편집기와 같음)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import 눈썹모양 as EB
    bv = EB.parse(opt("--눈썹")); Pb = mix(); MW = b.matrix_world; Pb = np.array([MW @ mathutils.Vector(p) for p in Pb])
    toE = lambda A: np.stack([A[:, 0], A[:, 2], -A[:, 1]], 1); fromE = lambda A: np.stack([A[:, 0], -A[:, 2], A[:, 1]], 1)
    for o in [o for o in bpy.data.objects if o.type == "MESH" and "eyebrow" in o.name.lower()]:
        me = o.data; n = len(me.vertices); old = me.attributes.get("눈썹변형")
        dold = np.zeros(n * 3, np.float32)
        if old: old.data.foreach_get("vector", dold)
        dold = dold.reshape(n, 3); keys = me.shape_keys.key_blocks if me.shape_keys else []
        C = np.array([v.co[:] for v in me.vertices]) - dold                     # 전에 바꾼 만큼 빼고 처음 눈썹에서 다시 셈(두 번 바뀌지 않게)
        W_ = np.array([o.matrix_world @ mathutils.Vector(c) for c in C])
        Wn = fromE(EB.deform(toE(W_), toE(Pb), bv)); Mi = o.matrix_world.inverted()
        Cn = np.array([Mi @ mathutils.Vector(p) for p in Wn]); d = Cn - C - dold
        for i, v in enumerate(me.vertices): v.co = mathutils.Vector(Cn[i])
        for kb_ in keys:
            for i, e in enumerate(kb_.data): e.co = e.co + mathutils.Vector(d[i])
        if not old: old = me.attributes.new("눈썹변형", "FLOAT_VECTOR", "POINT")
        old.data.foreach_set("vector", (Cn - C).astype(np.float32).ravel()); me.update()
        o["눈썹값"] = EB.text(bv); print("눈썹 모양", o.name, o["눈썹값"] or "처음", "최대 움직임(mm)", round(float(np.abs(Cn - C).max()) * 1000, 1))
        nt_ = me.materials[0].node_tree; bsdf = next((x for x in nt_.nodes if x.type == 'BSDF_PRINCIPLED'), None)
        if bsdf is None: continue
        for nm_, sock in (("눈썹조절색", "Base Color"), ("눈썹조절진하기", "Alpha")):   # 전에 넣은 조절 마디는 빼고 다시(겹쳐 곱해지지 않게)
            x = nt_.nodes.get(nm_)
            if x:
                src = x.inputs[6 if nm_ == "눈썹조절색" else 0].links; src = src[0].from_socket if src else None
                nt_.nodes.remove(x)
                if src: nt_.links.new(src, bsdf.inputs[sock])
        if bv.get("색") and bsdf.inputs["Base Color"].links:
            c_ = [min(3.0, a_ / b_) for a_, b_ in zip(EB.lin(bv["색"]), EB.lin(EB.DEF_COLOR))]   # 편집기 기본 눈썹색(DEF_COLOR)을 1 로 — 고른 색이 기본보다 밝으면/어두우면 그만큼
            s_ = bsdf.inputs["Base Color"].links[0].from_socket; m_ = nt_.nodes.new('ShaderNodeMix'); m_.name = "눈썹조절색"
            m_.data_type = 'RGBA'; m_.blend_type = 'MULTIPLY'; m_.inputs['Factor'].default_value = 1
            m_.inputs[7].default_value = (*c_, 1)
            nt_.links.new(s_, m_.inputs[6]); nt_.links.new(m_.outputs[2], bsdf.inputs["Base Color"])
        if abs(bv.get("진하기", 0)) > 1e-4 and bsdf.inputs["Alpha"].links:
            s_ = bsdf.inputs["Alpha"].links[0].from_socket; m_ = nt_.nodes.new('ShaderNodeMath'); m_.name = "눈썹조절진하기"
            m_.operation = 'MULTIPLY'; m_.use_clamp = True; m_.inputs[1].default_value = 2 ** bv["진하기"]
            nt_.links.new(s_, m_.inputs[0]); nt_.links.new(m_.outputs[0], bsdf.inputs["Alpha"])
if opt("--피부그림"):                                              # 립스틱 칠한 피부 그림으로 바꿈 (꺼내기: MPFB_촬영용.py --피부그림꺼내기, 칠하기: 립스틱.py)
    def _walk(nt):
        for n in nt.nodes:
            if n.type == "TEX_IMAGE" and n.image and ("diffuse" in n.image.name.lower() or n.name == "DiffuseTexture"): yield n   # 한 번 바꾼 그림은 이름이 달라 마디 이름으로도 찾음
            elif n.type == "GROUP" and n.node_tree: yield from _walk(n.node_tree)
    _new = bpy.data.images.load(os.path.abspath(opt("--피부그림"))); _new.pack(); _n = 0
    for m in b.data.materials:
        for n in _walk(m.node_tree): n.image = _new; _n += 1
    print("피부 그림 바꿈:", _n)
def find_mhmat(sub, key):                                        # MakeHuman 재질 파일(.mhmat) 찾기: DATA/<sub>/**/<key>.mhmat
    f = sorted(glob.glob(f"{DATA}/{sub}/**/{key}.mhmat", recursive=True)); assert f, ("재질 없음", sub, key); return f[0]
def mhmat_tex(path):                                             # .mhmat 의 그림들 {diffuseTexture: 경로, normalmapTexture: …}
    t = {}
    for l in open(path, encoding="utf-8", errors="ignore"):
        p = l.split()
        if len(p) >= 2 and p[0].endswith("Texture") and p[0] != "litsphereTexture":
            f_ = os.path.join(os.path.dirname(path), " ".join(p[1:]))
            if not os.path.exists(f_): f_ = next(iter(glob.glob(f"{DATA}/**/{os.path.basename(' '.join(p[1:]))}", recursive=True)), None)
            if f_: t[p[0].lower()] = f_
    return t
def swap_mat(objs, path, what):                                  # 그 물체들 재질 속 그림 마디(diffuseTexture·bumpmap·normalmap…)를 .mhmat 그림으로 바꿈
    tx = mhmat_tex(path); n_ = 0; imgs = {}
    def img(f_):
        if f_ not in imgs: imgs[f_] = bpy.data.images.load(os.path.abspath(f_)); imgs[f_].pack()
        return imgs[f_]
    def walk(nt):
        nonlocal n_
        for nd in nt.nodes:
            if nd.type == "TEX_IMAGE":
                k_ = nd.name.lower().rstrip(".0123456789")
                if k_ in tx: nd.image = img(tx[k_]); n_ += 1
                elif k_ == "bumpmaptexture" and "diffusetexture" in tx and what == "눈썹": nd.image = img(tx["diffusetexture"]); n_ += 1
            elif nd.type == "GROUP" and nd.node_tree: walk(nd.node_tree)
    for o in objs:
        for m in o.data.materials:
            if m and m.node_tree: walk(m.node_tree)
    print(what, "재질 바꿈:", os.path.basename(path), "그림", n_, "곳")
# MakeHuman 재질 바꾸기 (사용자 2026-12-12 'Makerhuman에서 받은 Material 등도 추가되게'): 피부·눈동자 색·눈썹·속눈썹·옷 재질(같은 옷의 다른 색·무늬)
#   --피부 young_asian_female  (사진으로 입힌 얼굴 피부·립스틱은 사라지고 그 피부 그림으로 바뀜)  --눈색 green  --눈썹재질 eyebrow004  --속눈썹 eyelashes03
#   --옷재질 "toigo_keyhole_neck_dress=<재질 이름>;…"  (DATA/clothes 아래 어디에 있든 이름으로 찾음)
MESHES = lambda f: [o for o in bpy.data.objects if o.type == "MESH" and f(o.name.lower())]
if opt("--피부"):
    swap_mat([b], find_mhmat("skins", opt("--피부")), "피부")
if opt("--눈색"):
    swap_mat(MESHES(lambda n: "high-poly" in n or "low-poly" in n), find_mhmat("eyes", opt("--눈색")), "눈")
if opt("--눈썹재질"):
    swap_mat(MESHES(lambda n: "eyebrow" in n), find_mhmat("eyebrows", opt("--눈썹재질")), "눈썹")
if opt("--속눈썹"):
    swap_mat(MESHES(lambda n: "eyelash" in n), find_mhmat("eyelashes", opt("--속눈썹")), "속눈썹")
def 치마_곧게(name, NA=64):
    """그림옷_만들기.py 의 치마(고리 NA 개씩 위→아래)를 몸에 맞춘 뒤, 아래 고리가 윗고리보다 안으로 들어가지 않게 폄
    (엉덩이가 큰 모델에서 치마가 엉덩이 모양대로 붙었음, 2026-12-13) — 가장 튀어나온 곳에서 곧게 떨어짐"""
    o = next((o for o in bpy.data.objects if o.type == "MESH" and name.lower() in o.name.lower()), None)
    if o is None or len(o.data.vertices) % NA: return
    vs = o.data.vertices; NZ = len(vs) // NA
    cx = sum(vs[j].co.x for j in range(NA)) / NA; cy = sum(vs[j].co.y for j in range(NA)) / NA
    up = 2 if abs(vs[0].co.z - vs[-1].co.z) > abs(vs[0].co.y - vs[-1].co.y) else 1   # 위쪽 축(Z 또는 Y)
    ax = [a_ for a_ in (0, 1, 2) if a_ != up]
    c_ = [sum(vs[j].co[ax[0]] for j in range(NA)) / NA, sum(vs[j].co[ax[1]] for j in range(NA)) / NA]
    for j in range(NA):
        rmax = 0.0
        for i in range(NZ):
            v = vs[i * NA + j]; d0 = v.co[ax[0]] - c_[0]; d1 = v.co[ax[1]] - c_[1]; r = math.hypot(d0, d1)
            if r < rmax and r > 1e-6:
                k = rmax / r; v.co[ax[0]] = c_[0] + d0 * k; v.co[ax[1]] = c_[1] + d1 * k
            rmax = max(rmax, r) + 0.0008
    o.data.update(); print("치마 곧게:", o.name)

if opt("--옷"):                                                   # --옷 <옷>+<신발>: 지금 옷·신발을 지우고 MPFB 옷(data/clothes)으로 갈아입힘 (사용자 2026-12-04 '옷은 드레스로')
    HAIRW = HAIRS + ("hair", "bun")
    KEEP = ("body", "high-poly", "eyebrow", "eyelash", "teeth", "tongue", "머리밑") + HAIRW   # 머리밑 = 두피 덮개(지우면 머리 사이로 살이 비침, 2026-12-13)
    if newhair: KEEP = KEEP + (newhair.lower(),)                   # 방금 입힌 머리는 남김 — 'cortu_straight_bangs' 처럼 이름에 hair 가 없는 머리를 옷으로 알고 지웠음(2026-12-11)
    for o in [o for o in bpy.data.objects if o.type == "MESH" and not is_hair(o) and not any(k in o.name.lower() for k in KEEP)]:
        print("옷 지움:", o.name); bpy.data.objects.remove(o)
    for m in [m for m in b.modifiers if m.type == "MASK" and m.name.startswith("Delete.")]: b.modifiers.remove(m)
    for g_ in [g_ for g_ in b.vertex_groups if g_.name.startswith("Delete.")]: b.vertex_groups.remove(g_)   # 옛 옷의 몸 지우기 묶음도 — 남아 있으면 같은 이름 새 옷이 옛 목록을 다시 써서 V 깃 안 가슴이 뚫렸음(2026-12-13 당의)
    for c_ in opt("--옷").split("+"):                               # 옷 이름으로 clothes·eyebrows·eyelashes 폴더에서 찾음 (서버 자료 전부, 사용자 2026-12-12)
        p_ = next((f"{DATA}/{d_}/{c_}/{c_}.mhclo" for d_ in ("clothes", "eyebrows", "eyelashes") if os.path.exists(f"{DATA}/{d_}/{c_}/{c_}.mhclo")), None)
        if not p_: sys.exit(f"옷 없음: {c_} — 이 서버에 그 옷 묶음이 없음. bash 실사3D/준비.sh 개인용 (또는 전부) 로 받은 뒤 다시 (몰래 빼고 만들지 않음, 2026-12-15)")
        t_ = "Eyebrows" if "/eyebrows/" in p_ else "Eyelashes" if "/eyelashes/" in p_ else "Clothes"
        if t_ != "Clothes":                                          # 눈썹·속눈썹 모양을 바꾸면 원래 것을 지움
            for o in [o for o in bpy.data.objects if o.type == "MESH" and t_[:-1].lower() in o.name.lower() and c_.lower() not in o.name.lower()]:
                print("원래", t_, "지움:", o.name); bpy.data.objects.remove(o)
        HumanService.add_mhclo_asset(p_, b, asset_type=t_, subdiv_levels=0 if t_ != "Clothes" else 1, material_type="MAKESKIN"); print("옷 입힘:", c_, t_)
        if "chima" in c_.lower(): 치마_곧게(c_)
    for it in (opt("--옷색") or "").split(";"):                     # --옷색 "dress=0.5,0.1,0.15;flats=0.02,0.02,0.02" (옷 그림에 곱하는 색)
        if "=" in it:
            k_, v_ = it.split("=")
            for o in bpy.data.objects:
                if o.type == "MESH" and k_ in o.name: tint(o, v_)
if opt("--더옷"):                                                 # --더옷 a+b: 지금 옷은 그대로 두고 더 입힘(장신구 등) — 손으로 고친 모델(12번 잔머리)을 다시 만들지 않고 (사용자 2026-12-13 '12번에 첩지·떨잠·뒤꽂이')
    for c_ in opt("--더옷").split("+"):
        p_ = f"{DATA}/clothes/{c_}/{c_}.mhclo"
        if not os.path.exists(p_): print("옷 없음(건너뜀):", c_); continue
        if any(o.type == "MESH" and c_.lower() in o.name.lower() for o in bpy.data.objects): print("이미 입음:", c_); continue
        HumanService.add_mhclo_asset(p_, b, asset_type="Clothes", subdiv_levels=1, material_type="MAKESKIN"); print("옷 더 입힘:", c_)
for it in (opt("--옷재질") or "").split(";"):                      # 옷 재질은 옷을 입힌 뒤에
    if "=" in it:
        k_, v_ = [x.strip() for x in it.split("=", 1)]
        swap_mat(MESHES(lambda n: k_.lower() in n), find_mhmat("clothes", v_) if glob.glob(f"{DATA}/clothes/**/{v_}.mhmat", recursive=True) else find_mhmat("", v_), "옷(" + k_ + ")")
if opt("--포즈"):                                                 # MakeHuman 포즈(.bvh/.mhpose, 서버 묶음 poses01~05) — 시트·사진용 자세 (사용자 2026-12-12)
    rig_ = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    f_ = sorted(glob.glob(f"{DATA}/poses/**/{opt('--포즈')}.bvh", recursive=True) + glob.glob(f"{DATA}/poses/**/{opt('--포즈')}.mhpose", recursive=True))
    if rig_ and f_:
        if f_[0].endswith(".bvh"):
            from bl_ext.user_default.mpfb.services.animationservice import AnimationService
            AnimationService.import_bvh_file_as_pose(rig_, f_[0])
        else:
            from bl_ext.user_default.mpfb.services.rigservice import RigService
            import json as _j; RigService.set_pose_from_dict(rig_, _j.load(open(f_[0], encoding="utf-8")))
        print("포즈:", os.path.basename(f_[0]))
    else: print("포즈 못 넣음:", opt("--포즈"), "뼈대" if not rig_ else "파일 없음")
if opt("--허리자름"):                                            # --허리자름 <윗옷>,<아래옷>[,여유m]: 윗옷에 가려지는 아래옷 허리를 잘라 냄 (티셔츠 밖으로 바지가 얼룩처럼 비쳐 나옴)
    import bmesh
    v_ = opt("--허리자름").split(","); top_ = next(o for o in bpy.data.objects if o.type == "MESH" and v_[0] in o.name); low_ = next(o for o in bpy.data.objects if o.type == "MESH" and v_[1] in o.name)
    hem = min((top_.matrix_world @ v.co).z for v in top_.data.vertices) + (float(v_[2]) if len(v_) > 2 else 0.03)
    bm = bmesh.new(); bm.from_mesh(low_.data); kill = [v for v in bm.verts if (low_.matrix_world @ v.co).z > hem]
    bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(low_.data); bm.free(); low_.data.update(); print("허리 자름", low_.name, len(kill), "점, 높이", round(hem, 3))
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=dst); print("저장", dst)
if "--시트" in a:
    i_ = a.index("--시트"); outdir, name = a[i_ + 1], a[i_ + 2]; os.makedirs(outdir, exist_ok=True)
    for o in list(bpy.data.objects):
        if o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o)
    meshes = [o for o in sc.objects if o.type == 'MESH' and not o.hide_render]
    pts = [o.matrix_world @ mathutils.Vector(c) for o in meshes for c in o.bound_box]
    z0 = min(p.z for p in pts); z1 = max(p.z for p in pts); H = z1 - z0; c = mathutils.Vector((0, 0, z0 + H / 2))
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 0.5
    sc.render.film_transparent = True
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'
    for nm, loc, en in (("key", (-2, -3, 3), 350), ("fill", (3, -2, 2), 120), ("back", (0, 4, 3), 250)):
        L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "AREA")); L.data.energy = en; L.data.size = 3; L.location = loc
        L.rotation_euler = (c - L.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(L)
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(opt("--샘플", 48)); sc.cycles.use_denoising = True
    def shot(path, ctr, ang, scale, rx, ry):
        t = math.radians(ang); cam.data.ortho_scale = scale
        cam.location = (ctr.x + 10 * math.sin(t), ctr.y - 10 * math.cos(t), ctr.z)
        cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.resolution_x = rx; sc.render.resolution_y = ry; sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    fc = mathutils.Vector((0, 0, float(mix()[:, 2].max()) - 0.13))
    for i, ang in enumerate((0, 35)): shot(f"{outdir}/{name}_얼굴{i}.png", fc, ang, 0.42, 800, 800)
    if "--얼굴만" not in a:
        shot(f"{outdir}/{name}_샷.png", c, 28, H * 1.08, 900, 1600)        # 비스듬한 전신 한 장
        for i, ang in enumerate((0, 90, -90, 180)): shot(f"{outdir}/{name}_{i}.png", c, ang, H * 1.08, 560, 1120)
    print("시트 끝", outdir)
