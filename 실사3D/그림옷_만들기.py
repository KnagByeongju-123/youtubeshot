# -*- coding: utf-8 -*-
"""옷 입은 앞모습 그림 한 장 → MakeHuman(MPFB) 옷(.mhclo) — 저고리(윗옷) + 치마 (사용자 결정 2026-12-13 '기본자세에 옷 입히기')

그림 조건: 인물이 정면, A자 자세(MakeHuman 기본자세와 비슷하게 팔을 벌림), 머리~발 전체, 단색 배경.
방법:
  ① 키를 맞춘 MPFB 몸(기본 165cm)을 만들고, 그림의 사람 윤곽(rembg 가면)으로 그림 ↔ 몸 위치를 맞춤
  ② 윗옷 = 몸 겉면(몸통·팔)을 떠서 부풀림. 치마 = 그림의 치마 폭을 줄마다 재서 종 모양 통을 새로 지음
     (허리 아래는 MPFB 의 치마 보조 틀 helper-skirt 에 붙여서 다리를 움직여도 자연스럽게)
  ③ 색 = 그림을 정면에서 비춰 입힘(팔은 그림 팔 각도로 돌려서 맞춤). 뒤쪽은 끈·노리개를 지운 그림을 씀
  ④ MPFB 옷 만들기로 .mhclo + .obj + .mhmat + 색 그림
실행:
  BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/그림옷_만들기.py <설정.json>
설정.json 예 (그림 좌표는 픽셀):
  {"그림": "원본.png", "가면": "사람가면.png", "뒤그림": "뒤.png", "결과": "폴더", "키": 1.65,
   "손목": [[140,512],[630,515]],                     # 그림 왼쪽(인물의 오른손)·오른쪽 손목
   "윗옷": {"이름": "hanbok_jeogori", "밑단": 378, "깃": 215, "부풀림": 0.018, "소매부풀림": 0.028,
           "뒤깃": 395},                                # (있으면) 뒤 그림에서 깃 맨 위 줄 — 그 위(쪽머리·목)는 옷 색으로 안 씀
   "치마": {"이름": "hanbok_chima", "위": 360, "밑단": 932}}
"""
import bpy, bmesh, sys, os, math, uuid, json
import numpy as np
from mathutils import Vector as V, Matrix
from PIL import Image
import addon_utils
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.clothesservice import ClothesService
from bl_ext.user_default.mpfb.services.locationservice import LocationService
from bl_ext.user_default.mpfb.entities.meshcrossref import MeshCrossRef

CFG = json.load(open(sys.argv[-1], encoding="utf8"))
BASE = os.path.dirname(os.path.abspath(sys.argv[-1]))
P = lambda k: os.path.join(BASE, CFG[k])
OUT = P("결과"); os.makedirs(OUT, exist_ok=True)
def log(*a): print("[그림옷]", *a, flush=True)

# ---------- 1. 키를 맞춘 몸 ----------
def make_human(h):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    info = HumanService._create_default_human_info_dict()
    info["phenotype"].update({"gender": CFG.get("성별", 0.0), "weight": CFG.get("몸무게", 0.45), "proportions": 0.6 if CFG.get("성별", 0.0) < 0.5 else 0.5, "height": h})   # 남자 옷: "성별": 1.0 (사용자 2026-12-15 남자 앵커 정장)
    st = HumanService.get_default_deserialization_settings(); st["subdiv_levels"] = 0
    HumanService.deserialize_from_dict(info, st)
    mh = next(o for o in bpy.data.objects if o.type == "MESH" and o.name == "Human")
    mods = [(m, m.show_viewport) for m in mh.modifiers]
    for m, _ in mods: m.show_viewport = False
    shaped = bpy.data.meshes.new_from_object(mh.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    for m, s_ in mods: m.show_viewport = s_
    gi = mh.vertex_groups["body"].index
    zs = [shaped.vertices[v.index].co.z for v in mh.data.vertices if any(g.group == gi for g in v.groups)]
    return mh, shaped, max(zs) - min(zs), min(zs)

TARGET = CFG.get("키", 1.65)
h, slope = 0.5, 0.65
mh, SHAPED, H, Z0 = make_human(h)
for _ in range(4):
    if abs(H - TARGET) < 0.003: break
    h2 = min(1, max(0, h + (TARGET - H) / slope))
    mh, SHAPED, H2, Z0 = make_human(h2)
    if abs(h2 - h) > 1e-4: slope = max(0.2, (H2 - H) / (h2 - h))
    h, H = h2, H2
log(f"몸 키 {H:.3f}m (height {h:.3f})")
rig = HumanService.add_builtin_rig(mh, "default")
bones = {b.name: rig.matrix_world @ b.head_local for b in rig.data.bones}
mw = mh.matrix_world
gname = {g.index: g.name for g in mh.vertex_groups}
body_gi = mh.vertex_groups["body"].index
bonegroups = {g.name for g in mh.vertex_groups if g.name in bones}
pos = [mw @ v.co for v in SHAPED.vertices]
inbody = [any(g.group == body_gi for g in v.groups) for v in mh.data.vertices]
def dominant(v):
    best, bw = None, 0
    for g in v.groups:
        n = gname[g.group]
        if n in bonegroups and g.weight > bw: best, bw = n, g.weight
    return best
dom = [dominant(v) for v in mh.data.vertices]
nbr = [[] for _ in mh.data.vertices]
for e in mh.data.edges:
    a_, b_ = e.vertices; nbr[a_].append(b_); nbr[b_].append(a_)

# ---------- 2. 그림 ↔ 몸 위치 ----------
class View:
    """그림 한 장(앞 또는 뒤)과 몸 사이의 자리 맞춤. 뒤 그림은 좌우가 뒤집혀 보임(mirror)"""
    def __init__(self, img, mask, wrists, mirror, scale_to=None, span=None):
        self.f = 1.0
        if scale_to and not span:   # 뒤 그림을 앞 그림과 같은 사람 크기로 줄임
            ys_ = np.where(mask.any(1))[0]; f = self.f = scale_to / (ys_.max() - ys_.min())
            size = (round(img.width * f), round(img.height * f))
            img = img.resize(size, Image.LANCZOS)
            mask = np.array(Image.fromarray(mask.astype(np.uint8) * 255).resize(size)) > 128
            wrists = [[x * f, y * f] for x, y in wrists]
        self.img, self.mask, self.mirror = img, mask, mirror
        self.cloth = mask.copy() if (CFG.get("치마") or {}).get("치마폭가면") else mask & (np.array(img.convert("HSV"))[..., 1] > 35)   # 색 있는 천(치마) 자리 (위가 흰 치마는 옷 모양 전체)
        self.W, self.H = img.size
        ys_ = np.where(mask.any(1))[0]; self.TOP, self.BOT = int(ys_.min()), int(ys_.max())
        if span: self.TOP, self.BOT = span   # 사람 없는 옷 시트: 키 눈금(머리 꼭대기 줄·바닥 줄)으로 크기를 맞춤
        self.S = H / (self.BOT - self.TOP)
        rows = [np.where(mask[y])[0] for y in range(self.TOP + int(0.17 * (self.BOT - self.TOP)), self.TOP + int(0.2 * (self.BOT - self.TOP)))]
        self.CX = float(np.mean([(r.min() + r.max()) / 2 for r in rows if len(r)]))
        self.sgn = -1 if mirror else 1
        self.ARM = {}
        # 손목은 그림 왼쪽→오른쪽 순서. 앞 그림 왼쪽 = 인물 오른손(.R), 뒤 그림 왼쪽 = 왼손(.L)
        sufs = (".L", ".R") if mirror else (".R", ".L")
        for suf, (wx, wy) in zip(sufs, wrists or []):   # 소매 없는 옷(무대 의상 등)은 손목 없이
            Sh = bones["upperarm01" + suf]; Wb = bones["wrist" + suf]
            Wi = V(((wx - self.CX) * self.S * self.sgn, 0, Z0 + (self.BOT - wy) * self.S))
            a_b = math.atan2(Wb.z - Sh.z, Wb.x - Sh.x); a_i = math.atan2(Wi.z - Sh.z, Wi.x - Sh.x)
            k = (V((Wi.x, 0, Wi.z)) - V((Sh.x, 0, Sh.z))).length / (V((Wb.x, 0, Wb.z)) - V((Sh.x, 0, Sh.z))).length
            self.ARM[suf] = (Sh, a_i - a_b, k)
            log(f"{'뒤' if mirror else '앞'} 팔{suf}: 몸 {math.degrees(a_b):.1f}도 → 그림 {math.degrees(a_i):.1f}도, 길이 {k:.2f}배")
    def clamp_cloth(self, x, y):
        """치마 옆면이 그림의 치마 밖(배경)을 집지 않게 그 줄의 천 안쪽으로"""
        row = self.cloth[int(min(self.H - 1, max(0, y)))]; xs = np.where(row)[0]
        if len(xs) < 10: return x
        cx = int(self.CX); l = xs[xs <= cx]; r = xs[xs >= cx]
        mg = int(CFG.get("치마옆안쪽", 6))   # 치마 옆면이 집는 그림 가장자리에서 안쪽으로 (얇은 천 가장자리는 희게 비쳐 옆에 흰 띠가 생김, 무대 한복)
        lo = (l.min() if len(l) else cx) + mg; hi = (r.max() if len(r) else cx) - mg
        return min(hi, max(lo, x))
    def to_img(self, p):
        return (self.CX + self.sgn * p.x / self.S, self.BOT - (p.z - Z0) / self.S)
    def warp(self, p, d):
        """팔 점이면 그림 팔 각도로 돌린 자리(색 비추기용)"""
        if not d or not d.startswith(("upperarm", "lowerarm", "wrist", "shoulder01", "metacarpal", "finger", "thumb")): return p   # 손바닥·손가락도 (빠지면 손이 그림의 아래팔 색을 집음, 2026-12-16 로봇 손 얼룩)
        if d[-2:] not in self.ARM: return p
        Sh, ang, k = self.ARM[d[-2:]]
        q = p - Sh; L = q.length; t = min(1, max(0, (L - 0.03) / 0.10)); t = t * t * (3 - 2 * t)
        r = Matrix.Rotation(-ang * t, 3, "Y")
        return Sh + (r @ q) * (1 + (k - 1) * t)

IMG = Image.open(P("그림")).convert("RGB"); IW, IH = IMG.size
mask = np.array(Image.open(P("가면")).convert("L")) > 128
SPAN = CFG.get("키선")   # [머리 꼭대기 y, 바닥 y] — 사람 없이 옷만 그린 시트(사용자 2026-12-13 당의 시트)
FRONT = View(IMG, mask, CFG.get("손목"), False, span=SPAN)
S, CX, BOT = FRONT.S, FRONT.CX, FRONT.BOT
def z_of(py): return Z0 + (BOT - py) * S
if CFG.get("뒤가면"):   # 진짜 뒷모습 그림
    BACK = View(Image.open(P("뒤그림")).convert("RGB"), np.array(Image.open(P("뒤가면")).convert("L")) > 128,
                CFG.get("뒤손목"), True, scale_to=FRONT.BOT - FRONT.TOP, span=SPAN)
else:                   # 뒷모습이 없으면 앞 그림(또는 끈을 지운 앞 그림)을 같은 자리로
    BACK = View(Image.open(P("뒤그림")).convert("RGB") if CFG.get("뒤그림") else IMG, mask, CFG.get("손목"), False)

# ---------- 3. 색 그림(앞 + 뒤 나란히) ----------
# 위에서 본 그림(있으면): 어깨 윗면을 이 그림으로 (앞·뒤 그림엔 어깨 윗면이 선 하나라 무늬가 번졌음, 사용자 2026-12-13 당의 위 모습)
#   "위그림": {"그림","가면","중심":[목 가운데 x, 어깨선 y](그림 픽셀),"배율": m/픽셀,"앞":"아래"(그림 아래쪽이 몸 앞), "적용": 면이 위를 보는 정도(normal z)}
TOPV = CFG.get("위그림")
if TOPV:
    TIMG = Image.open(os.path.join(BASE, TOPV["그림"])).convert("RGB")
    TMASK = np.array(Image.open(os.path.join(BASE, TOPV["가면"])).convert("L")) > 128
TW, TH = (TIMG.size if TOPV else (0, 0))
AW, AH = FRONT.W + BACK.W + TW, max(FRONT.H, BACK.H, TH)
ATLAS = Image.new("RGB", (AW, AH), (255, 255, 255)); ATLAS.paste(FRONT.img, (0, 0)); ATLAS.paste(BACK.img, (FRONT.W, 0))
if TOPV: ATLAS.paste(TIMG, (FRONT.W + BACK.W, 0))
def uv_top(x_, y_):
    cx_, cy_ = TOPV["중심"]; sc_ = TOPV["배율"]
    x = cx_ + x_ / sc_; y = cy_ + (-y_ if TOPV.get("앞", "아래") == "아래" else y_) / TOPV.get("세로배율", sc_)
    x = min(TW - 1, max(0, x)); y = min(TH - 1, max(0, y))
    xi, yi = int(x), int(y)
    if not TMASK[yi, xi]:   # 그림 밖이면 가운데 쪽으로 옮김
        for k in range(1, 120):
            xk = int(xi + (k if xi < cx_ else -k)); yk = int(yi + (k if yi < cy_ else -k) * 0.3)
            if 0 <= xk < TW and 0 <= yk < TH and TMASK[yk, xk]: x, y = xk, yk; break
    return ((FRONT.W + BACK.W + x) / AW, 1 - y / AH)
SKTOP = (CFG.get("치마") or {}).get("윗색")   # 치마 색을 집기 시작하는 그림 줄 (사용자 2026-12-13 4번 허리 틈)
def uv_of(p, is_back, d=None, cloth=False, top=None, snap=False):
    vw = BACK if is_back else FRONT
    x, y = vw.to_img(vw.warp(p, d))
    if top is not None: y = max(y, top * vw.f)   # 깃 위(머리·목)를 옷 색으로 집지 않게
    if snap:   # 옷 가장자리(소매 옆면 등)가 그림 배경(흰색)을 집으면 몸 가운데 쪽 천 안으로 옮김
        xi, yi = int(min(vw.W - 1, max(0, x))), int(min(vw.H - 1, max(0, y)))
        if not vw.mask[yi, xi] and y > vw.TOP + 0.1 * (vw.BOT - vw.TOP) and not MIRROR_SNAP:   # 몸옷(거울채움)은 옆으로만 — 위아래로 옮기면 옆면이 가로 줄무늬가 됐음   # 어깨 위가 그림 옷 밖이면 먼저 아래(어깨선)로 — 옆으로 가면 흰 깃 색을 집었음
            for k in range(1, SNAP_DOWN):
                if yi + k < vw.H and vw.mask[yi + k, xi]:   # 테두리 안쪽으로 거울처럼 접어 넣음(테두리 한 줄에 몰면 어깨 무늬가 줄줄이 번졌음, 사용자 2026-12-13)
                    y2 = yi + 2 * k + 3; y = y2 if y2 < vw.H and vw.mask[int(y2), xi] else yi + k + 3; yi = int(y); break
        if not vw.mask[min(vw.H - 1, yi), xi]:
            st = 1 if xi < vw.CX else -1
            for k in range(1, 80):
                xk = xi + st * k
                if 0 <= xk < vw.W and vw.mask[yi, xk]:
                    x = xk + st * 5
                    if MIRROR_SNAP:   # 테두리 안쪽으로 거울처럼 접어 넣음 (한 자리에 몰면 옆면이 가로 줄무늬로 늘어났음, 반바지 옆)
                        x2 = xk + st * (k + 5)
                        if 0 <= x2 < vw.W and vw.mask[yi, int(x2)]: x = x2
                    break
    if cloth and SKTOP: y = max(y, SKTOP * vw.f)   # 치마 윗부분을 저고리 밑으로 올렸을 때 저고리 색을 집지 않게(그 위는 치마 맨 윗줄 색)
    if cloth: x = vw.clamp_cloth(x, y)
    x = min(vw.W - 1, max(0, x)); y = min(vw.H - 1, max(0, y))
    return ((x + (FRONT.W if is_back else 0)) / AW, 1 - y / AH)

ARMB = ("upperarm", "lowerarm", "wrist", "shoulder01", "metacarpal", "finger", "thumb")
MIRROR_SNAP = False
SNAP_DOWN = int(CFG.get("어깨찾기", 45))   # 어깨 위가 그림 밖일 때 아래로 찾는 거리(픽셀) — 그림 어깨가 낮으면 늘림(무대 한복 어깨 흰 얼룩)
WRAP = 0.5   # 옆면 감싸기 비율: 0 = 정면에서 곧게 비춤(옆이 줄무늬로 늘어남), 1 = 둘레 길이대로 펼침
WRAP_ARM = 0.85   # 소매는 옆면(팔 바깥쪽)이 넓게 보여 더 많이 감쌈
def wrap_lat(l, d, rho, w=None):
    """둘레 위 점의 옆 위치 l(가운데 축 기준)·앞뒤 d·반지름 rho → 그림에서 집을 옆 위치.
    곧게 비추면 옆면(그림에서 가장자리)이 한 줄 색으로 길게 늘어나므로 둘레 길이 비율을 섞음"""
    if rho < 1e-6: return l
    phi = math.atan2(abs(d), l)          # 0 = 오른쪽 끝, pi/2 = 정면 가운데, pi = 왼쪽 끝
    o = math.cos(phi); a = 1 - 2 * phi / math.pi; w = WRAP if w is None else w
    return ((1 - w) * o + w * a) * rho
def wrap_point(p, d, cy):
    """옷 점 p 를 감싸 비추기용 자리로: 팔은 팔 축 둘레, 몸통은 세로 축(x=0, y=cy) 둘레"""
    if d and d.startswith(("upperarm", "lowerarm", "wrist")):
        suf = d[-2:]; Sh = bones["upperarm01" + suf]; A = (bones["wrist" + suf] - Sh).normalized()
        Lt = A.cross(V((0, 1, 0))).normalized()
        if Lt.x * (1 if suf == ".L" else -1) < 0: Lt = -Lt
        q = p - Sh; ax = q.dot(A); r = q - A * ax
        l = r.dot(Lt); dd = r.y; rho = math.hypot(l, dd)
        return Sh + A * ax + Lt * wrap_lat(l, dd, rho, WRAP_ARM) + V((0, dd, 0))
    l = p.x; dd = p.y - cy; rho = math.hypot(l, dd)
    return V((wrap_lat(l, dd, rho), p.y, p.z))

def finish(ob, kor, name, group_by_vert, delverts, texname):
    me = ob.data
    if len({len(p_.vertices) for p_ in me.polygons}) > 1:
        bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.object.mode_set(mode="OBJECT")
    ob.scale = mh.scale
    for gn in set(group_by_vert):
        vg = ob.vertex_groups.new(name=gn)
        vg.add([i for i, g in enumerate(group_by_vert) if g == gn], 1.0, "REPLACE")
    rep = ClothesService.mesh_is_valid_as_clothes(ob, mh)
    if not rep["all_checks_ok"]:
        log(kor, "옷 검사 실패", rep); return None
    props = {"name": name, "description": f"{name} made from a front picture (experiment)",
             "author": "youtubeshot", "license": "CC0", "uuid": str(uuid.uuid4())}
    mc = ClothesService.create_mhclo_from_clothes_matching(mh, ob, properties_dict=props)
    if delverts:
        mc.delverts = sorted(delverts); mc.delete = True; mc.delete_group = "Delete_" + name
    d = os.path.join(OUT, name); os.makedirs(d, exist_ok=True)
    path = os.path.join(d, name + ".mhclo")
    mc.write_mhclo(path, also_export_mhmat=False, also_export_obj=True, reference_scale=ClothesService.get_reference_scale(mh))
    txt = open(path, encoding="utf8").read().replace("\nverts 0\n", f"\nmaterial {name}.mhmat\n\nverts 0\n", 1)
    open(path, "w", encoding="utf8").write(txt)
    # 그림 이름에 내용 지문을 붙임 — 같은 이름의 예전 그림이 모델 파일(.blend)에 남아 있으면 새 옷에 예전 그림이 입혀졌음(2026-12-13 12번 당의)
    import hashlib, io
    buf = io.BytesIO(); ATLAS.save(buf, "PNG"); texname = f"{os.path.splitext(texname)[0]}_{hashlib.md5(buf.getvalue()).hexdigest()[:6]}.png"
    for old_ in [f for f in os.listdir(d) if f.startswith(name + "_diffuse") and f.endswith(".png")]: os.remove(os.path.join(d, old_))
    open(os.path.join(d, texname), "wb").write(buf.getvalue())
    with open(os.path.join(d, name + ".mhmat"), "w", encoding="utf8") as f:
        f.write(f"# Material definition for {name}\n\nname {name}\nambientColor 1.0 1.0 1.0\ndiffuseColor 1.0 1.0 1.0\n"
                "specularColor 0.1 0.1 0.1\nshininess 0.15\nopacity 1.0\ntranslucency 0.0\n\nbackfaceCull False\n"
                f"\ndiffuseTexture {texname}\n")
    log(kor, "저장", path, "점", len(me.vertices))
    return path

cache_dir = LocationService.get_user_cache("basemesh_xref")
if not os.path.exists(cache_dir):
    os.makedirs(cache_dir, exist_ok=True)
    MeshCrossRef(mh, after_modifiers=False, build_faces_by_group_reference=True, cache_dir=cache_dir, write_cache=True, read_cache=False)
scn = bpy.context.scene
results = {}

# ---------- 4. 윗옷 (몸 겉면 떠서 부풀림) ----------
if "윗옷" in CFG:
    c = CFG["윗옷"]
    zlo, zhi = z_of(c["밑단"]), z_of(c["깃"])
    BON = ("spine01", "spine02", "spine03", "spine04", "breast", "clavicle", "shoulder01", "upperarm", "lowerarm", "neck01")
    if c.get("엉덩이"):   # 정장 윗옷처럼 엉덩이까지 덮는 옷 — 저고리용 뼈 목록엔 허리 아래가 없어 배꼽에서 잘렸음 (사용자 2026-12-15 앵커 정장)
        BON = BON + ("spine05", "pelvis", "upperleg01", "root")
    keep = set()
    for i, (p, d, ib) in enumerate(zip(pos, dom, inbody)):
        if not (ib and d and d.startswith(BON)): continue
        if d.startswith(("upperarm", "lowerarm")):
            if d.startswith("lowerarm02") and (p - bones["wrist" + d[-2:]]).length < 0.012: continue
        elif not (zlo <= p.z <= zhi + 0.03): continue   # 깃 위로 한 줄 더 잡고 아래에서 곧게 자름
        keep.add(i)
    if c.get("목살"):   # 앞 깃 V 자 안의 맨살(그림)은 옷에서 빼서 모델의 진짜 목·가슴이 보이게 (사용자 2026-12-13 12번 목 둘레 지적)
        rgb = np.array(IMG).astype(int); sx, sy = c["목살"]; seed = rgb[sy, sx]
        near = (np.abs(rgb - seed).sum(-1) < 75) & mask
        skin = np.zeros_like(near); stack = [(sy, sx)]
        while stack:   # 씨앗(목)에서 이어진 살색만 — 금박 무늬 등 떨어진 비슷한 색은 안 잡음
            y_, x_ = stack.pop()
            if not (0 <= y_ < IH and 0 <= x_ < IW) or skin[y_, x_] or not near[y_, x_]: continue
            skin[y_, x_] = True; stack += [(y_ + 1, x_), (y_ - 1, x_), (y_, x_ + 1), (y_, x_ - 1)]
        Image.fromarray(skin.astype(np.uint8) * 255).save(os.path.join(OUT, "목살_가면.png"))
        SHAPED.calc_normals_split() if hasattr(SHAPED, "calc_normals_split") else None
        cut = 0
        for i in list(keep):
            if dom[i].startswith(("upperarm", "lowerarm", "wrist")): continue
            n_ = (mw.to_3x3() @ SHAPED.vertices[i].normal)
            if n_.y > -0.15: continue          # 앞을 보는 점만
            x_, y_ = FRONT.to_img(pos[i]); xi, yi = int(round(x_)), int(round(y_))
            if 0 <= yi < IH and 0 <= xi < IW and skin[yi, xi]: keep.discard(i); cut += 1
        log(f"앞 깃 안 맨살 자리 {int(skin.sum())} 픽셀 → 옷 점 {cut} 개 뺌")
    bm = bmesh.new(); bm.from_mesh(mh.data)
    for v, sv in zip(bm.verts, SHAPED.vertices): v.co = mw @ sv.co
    dl = bm.verts.layers.deform.active
    if dl: bm.verts.layers.deform.remove(dl)
    for lay in list(bm.loops.layers.uv): bm.loops.layers.uv.remove(lay)
    for f in list(bm.faces):
        if not all(v.index in keep for v in f.verts): bm.faces.remove(f)
    for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
    for e in [e for e in bm.edges if not e.link_faces]: bm.edges.remove(e)
    bm.verts.ensure_lookup_table(); bm.normal_update()
    orig = {v: v.index for v in bm.verts}   # 지우기 전 몸 점 번호
    # 깃 윗선을 수평으로 곧게(몸 그물 칸을 따라 계단처럼 들쭉날쭉했음, 사용자 2026-12-13 12번 목 둘레 지적)
    r_ = bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=V((0, 0, zhi)), plane_no=V((0, 0, 1)), dist=1e-5)
    for v in [g for g in r_["geom_cut"] if isinstance(g, bmesh.types.BMVert)]:
        if v not in orig:
            nb = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) in orig]
            orig[v] = orig[min(nb, key=lambda u: (u.co - v.co).length)] if nb else next(iter(orig.values()))
    top = [f for f in bm.faces if f.calc_center_median().z > zhi and not dom[orig[f.verts[0]]].startswith(("upperarm", "lowerarm"))]
    bmesh.ops.delete(bm, geom=top, context="FACES")
    for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
    bm.verts.ensure_lookup_table()
    vin = None; vdist = None
    if c.get("깃V"):   # 앞 깃 V 자(그림 [왼 위, 꼭짓점, 오른 위])를 곧은 두 선으로 오려 냄 — 모델의 진짜 목·가슴이 보이게(사용자 2026-12-13 12번 목 지적)
        (ax_, az_), (bx_, bz_), (cx_, cz_) = [((x - CX) * S, z_of(y)) for x, y in c["깃V"]]
        cyv = (min(v.co.y for v in bm.verts) + max(v.co.y for v in bm.verts)) / 2
        cyzb = {}
        for v in bm.verts: cyzb.setdefault(round(v.co.z / 0.01), []).append(v.co.y)
        cyzb = {k: (min(x) + max(x)) / 2 for k, x in cyzb.items()}
        def cyz(z):   # 그 높이의 옷 앞뒤 가운데 — 옷 전체 가운데(cyv)는 목 높이에선 너무 앞이라, 목 옆을 감싼 깃이 V 선 연장으로 안 잘려 뾰족하게 남았음(사용자 2026-12-13 '목 깃 각진 부분')
            k = round(z / 0.01)
            while k not in cyzb: k += 1 if k < min(cyzb) else -1
            return min(cyv, cyzb[k]) if z < bz_ else cyzb[k]
        def side(px, pz, x1, z1, x2, z2): return (x2 - x1) * (pz - z1) - (z2 - z1) * (px - x1)
        s_in1 = side(cx_, cz_, ax_, az_, bx_, bz_); s_in2 = side(ax_, az_, cx_, cz_, bx_, bz_)
        def vin(co):   # V 안(앞쪽·꼭짓점 위·두 선 안쪽)
            return co.y < cyz(co.z) and co.z >= bz_ - 1e-4 and side(co.x, co.z, ax_, az_, bx_, bz_) * s_in1 > 0 and side(co.x, co.z, cx_, cz_, bx_, bz_) * s_in2 > 0
        for (x1, z1), (x2, z2) in (((ax_, az_), (bx_, bz_)), ((cx_, cz_), (bx_, bz_))):
            nrm_ = V((-(z2 - z1), 0, x2 - x1)).normalized()
            front = [g for g in list(bm.verts) + list(bm.edges) + list(bm.faces) if (lambda P: P.y < cyz(P.z))(g.co if isinstance(g, bmesh.types.BMVert) else min((v.co for v in g.verts), key=lambda c_: c_.y))]
            r_ = bmesh.ops.bisect_plane(bm, geom=front, plane_co=V((x1, 0, z1)), plane_no=nrm_, dist=1e-5)
            for v in [g for g in r_["geom_cut"] if isinstance(g, bmesh.types.BMVert)]:
                if v not in orig:   # 새로 생긴 점은 이웃 몸 점의 번호를 따름
                    nb = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) in orig]
                    orig[v] = orig[min(nb, key=lambda u: (u.co - v.co).length)] if nb else next(iter(orig.values()))
        def vdist(co):   # V 두 선까지 가로 거리(앞쪽·꼭짓점 위만, 아니면 큰 값)
            if co.y >= cyz(co.z) or co.z < bz_ - 0.005: return 9
            d1 = abs(side(co.x, co.z, ax_, az_, bx_, bz_)) / ((ax_ - bx_) ** 2 + (az_ - bz_) ** 2) ** 0.5
            d2 = abs(side(co.x, co.z, cx_, cz_, bx_, bz_)) / ((cx_ - bx_) ** 2 + (cz_ - bz_) ** 2) ** 0.5
            return min(d1, d2)
        gone = [f for f in bm.faces if vin(f.calc_center_median())]
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
        bm.verts.ensure_lookup_table(); bm.normal_update()
        log(f"앞 깃 V 오려 냄: 면 {len(gone)} 개")
        # 흰 동정 띠 바깥 경계를 곧은 선으로: V 선에서 V동정폭만큼 떨어진 곳과 목 위 띠 아래 선으로 그물을 잘라 둠
        #   (면 단위로 흰색을 정하면 경계가 면 모양대로 계단·톱니였음, 사용자 2026-12-13 '여기 조금 다듬어줘')
        def cut_(co_, no_, only_front=True):
            gs = [g for g in list(bm.verts) + list(bm.edges) + list(bm.faces)
                  if not only_front or (lambda P: P.y < cyz(P.z))(g.co if isinstance(g, bmesh.types.BMVert) else min((v.co for v in g.verts), key=lambda c_: c_.y))]
            r_ = bmesh.ops.bisect_plane(bm, geom=gs, plane_co=co_, plane_no=no_, dist=1e-5)
            for v in [g for g in r_["geom_cut"] if isinstance(g, bmesh.types.BMVert)]:
                if v not in orig:
                    nb = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) in orig]
                    orig[v] = orig[min(nb, key=lambda u: (u.co - v.co).length)] if nb else next(iter(orig.values()))
        if c.get("동정"):
            vw_ = c.get("V동정폭", 0.012)
            for (x1, z1), (x2, z2) in (((ax_, az_), (bx_, bz_)), ((cx_, cz_), (bx_, bz_))):
                nrm_ = V((-(z2 - z1), 0, x2 - x1)).normalized()
                for sg in (1, -1): cut_(V((x1, 0, z1)) + nrm_ * vw_ * sg, nrm_)
                if c.get("깃색"):   # 동정 바깥 깃 띠 바깥선도 곧게
                    for sg in (1, -1): cut_(V((x1, 0, z1)) + nrm_ * (vw_ + c.get("깃폭", 0.02)) * sg, nrm_)
            cut_(V((0, 0, zhi - c.get("동정폭", 0.012))), V((0, 0, 1)), only_front=False)
            bm.verts.ensure_lookup_table(); bm.normal_update()
    bnd = {v for v in bm.verts if v.is_boundary}
    dist = {v: 0 if v in bnd else 99 for v in bm.verts}; fr = list(bnd)
    for step in range(1, 6):
        nx = []
        for v in fr:
            for e in v.link_edges:
                y_ = e.other_vert(v)
                if dist[y_] > step: dist[y_] = step; nx.append(y_)
        fr = nx
    VD0 = {f: vdist(f.calc_center_median()) for f in bm.faces} if vdist else {}   # 부풀리기 전에 잰 V 선까지 거리 — 부풀린 뒤(면이 옆으로 밀린 뒤) 재면 흰 동정·깃 띠 경계가 톱니가 됐음
    linev = set()   # 깃 V 를 곧게 자른 선 위의 점 — 매끈하게 펴기에서 빼야 곧은 선이 톱니가 안 됨 (사용자 2026-12-13 '목깃부분 고르게')
    if vdist and c.get("동정"):
        ws_ = [c.get("V동정폭", 0.012)] + ([c.get("V동정폭", 0.012) + c.get("깃폭", 0.02)] if c.get("깃색") else [])
        linev = {v for v in bm.verts if any(abs(vdist(v.co) - w_) < 0.0008 for w_ in ws_)}
        log(f"깃 곧은 선 점 {len(linev)}개 고정")
    nrm = {v: v.normal.copy() for v in bm.verts}
    rest = {v: v.co.copy() for v in bm.verts}
    for v in bm.verts:
        d = dom[orig[v]]; arm = d.startswith(("upperarm", "lowerarm"))
        puff = c.get("소매부풀림", 0.028) if arm else c.get("부풀림", 0.018)
        t = min(dist[v], 3) / 3
        base_ = 0.003 if (not arm and v.co.z > zhi - 0.12) else 0.010   # 목·V 깃 가장자리는 몸에 붙임(떠 있으면 안쪽 면이 어둡게 보였음)
        off = base_ + (puff - base_) * t
        if not arm and v.co.z > zhi - 0.05:   # 목둘레 깃은 목에 붙임 — 떠 있으면 V 안으로 깃 안쪽(남색)이 보였음(사용자 2026-12-13)
            k_ = min(1, (v.co.z - (zhi - 0.05)) / 0.03); off = off * (1 - k_) + 0.003 * k_
        if vdist and v in bnd and vdist(v.co) < 0.01: off = 0.0015   # V 오린 가장자리는 몸에 바짝(틈이 검게 보였음)
        v.co += nrm[v] * off
    for _ in range(3):
        bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if v not in bnd and v not in linev], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    # 몸통 앞뒤 가운데(높이 2cm 칸마다)
    cyb = {}
    for v in bm.verts:
        if not dom[orig[v]].startswith(("upperarm", "lowerarm", "wrist", "shoulder01")):
            cyb.setdefault(round(v.co.z / 0.02), []).append(v.co.y)
    cyb = {k: (min(x) + max(x)) / 2 for k, x in cyb.items()}
    def cy_at(z):
        k = round(z / 0.02)
        while k not in cyb and cyb: k += 1 if k < min(cyb) else -1
        return cyb.get(k, 0.0)
    # 흰 동정 띠 = 목 둘레 맨 위 가장자리(옷 위쪽 열린 끝)에서 동정폭 안 — 높이로 정하면 목 옆 어깨 윗면까지 넓게 하얘졌음(사용자 2026-12-13)
    from mathutils.kdtree import KDTree
    tb_ = [v.co.copy() for v in bm.verts if v.is_boundary and v.co.z > zhi - 0.07 and not (vdist and vdist(v.co) < 0.004)]
    kd_ = KDTree(max(1, len(tb_)))
    for i_, co_ in enumerate(tb_): kd_.insert(co_, i_)
    kd_.balance()
    def nbdist(co): return kd_.find(co)[2] if tb_ else 9
    # 위 그림을 쓸 면: 면마다 따로 정하면 남색·금색 조각이 체크무늬처럼 섞여 톱니가 됨 → 이웃 면 다수결로 3번 다듬음(사용자 2026-12-13 '여기 조금 다듬어줘')
    TOPF = {}
    if TOPV:
        bm.faces.ensure_lookup_table()
        for f in bm.faces:
            fc_ = f.calc_center_median(); nz_ = sum(v.normal.z for v in f.verts) / len(f.verts)
            TOPF[f.index] = bool(nz_ > TOPV.get("적용", 0.55) and abs(fc_.x) > TOPV.get("목폭", 0.07) and not dom[orig[f.verts[0]]].startswith(("lowerarm", "wrist"))
                                 and not (vdist and vdist(fc_) < TOPV.get("깃여유", 0.04)))
        for _ in range(3):
            nx_ = {}
            for f in bm.faces:
                nb = {g.index for e in f.edges for g in e.link_faces if g is not f}
                if not nb: nx_[f.index] = TOPF[f.index]; continue
                k_ = sum(TOPF[g] for g in nb) + TOPF[f.index]
                nx_[f.index] = k_ * 2 > len(nb) + 1
            TOPF = nx_
        log(f"위 그림 면 {sum(TOPF.values())}개")
    uvl = bm.loops.layers.uv.new("UVMap")
    saved_ = (FRONT.mask, BACK.mask)
    if c.get("가면열기"):   # 그림 옷 밖으로 늘어진 가는 장식(반바지 옆 사슬)을 빼고 천 자리만 → 옆면이 흰 사슬 색을 집지 않게
        r_ = int(c["가면열기"])
        def op_(m_): return np.array(Image.fromarray(m_.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(2 * r_ + 1)).filter(ImageFilter.MaxFilter(2 * r_ + 1))) > 128
        FRONT.mask, BACK.mask = op_(FRONT.mask), op_(BACK.mask)
    if c.get("천채도"):   # 이 옷의 천 색(채도 높은 곳)만 가면으로 → 바로 위 레이스·맨살 색을 집지 않음 (반바지 허리)
        for vw_ in (FRONT, BACK):
            sat_ = Image.fromarray(np.array(vw_.img.convert("HSV"))[..., 1]).filter(ImageFilter.BoxBlur(6))   # 반짝이 천은 점마다 채도가 달라 주변 평균으로
            th_, yl_ = c["천채도"]; low_ = np.array(sat_) <= th_; low_[int(yl_ * vw_.f):] = False   # 허리띠 위쪽 줄까지만 (가운데 사슬 장식은 남김)
            vw_.mask = vw_.mask & ~low_
    MIRROR_SNAP = bool(c.get("거울채움"))
    WRAP0 = WRAP; WRAP = c.get("감싸기", WRAP)
    def keyof_(v):
        d_ = dom[orig[v]]; return (d_[-2:] if d_.startswith(LEG) else "T", round(v.co.z / 0.02))
    def mapl_(v):
        kx, ky = ctrs[keyof_(v)]
        if keyof_(v)[0] == "T": kx = 0.0
        l_ = v.co.x - kx; dd = v.co.y - ky; return kx, wrap_lat(l_, dd, math.hypot(l_, dd))
    fit_ = {}
    if c.get("옆맞춤"):   # 둘레 전체를 그림 천 폭 안에 들어가게 줄임 — 몸이 그림 옷보다 넓으면 옆면이 그림 밖(가장자리)을 집어 가로 줄무늬가 생겼음
        ext_ = {}
        for v in bm.verts:
            k_ = keyof_(v); kx, m_ = mapl_(v); lo_, hi_ = ext_.get(k_, (0.0, 0.0)); ext_[k_] = (min(lo_, m_), max(hi_, m_))
        for k_, (lo_, hi_) in ext_.items():
            vw_ = FRONT; kx = 0.0 if k_[0] == "T" else ctrs[k_][0]
            xi_, yi_ = vw_.to_img(V((kx, 0, k_[1] * 0.02))); yi_ = int(min(vw_.H - 1, max(0, yi_))); xi_ = int(min(vw_.W - 1, max(0, xi_)))
            row_ = vw_.mask[yi_]
            if not row_[xi_]: continue
            a_ = xi_
            while a_ > 0 and row_[a_ - 1]: a_ -= 1
            b_ = xi_
            while b_ < vw_.W - 1 and row_[b_ + 1]: b_ += 1
            wl_ = abs(xi_ - a_) * vw_.S * 0.9; wr_ = abs(b_ - xi_) * vw_.S * 0.9   # 그림 x 와 몸 x 의 방향: to_img 는 x 가 커지면 그림 오른쪽
            fl_ = min(1.0, wl_ / max(1e-6, -lo_)); fr_ = min(1.0, wr_ / max(1e-6, hi_))
            fit_[k_] = (fl_, fr_)
        log(f"{c['이름']}: 옆맞춤 줄인 비율 평균 {sum(min(a, b) for a, b in fit_.values()) / max(1, len(fit_)):.2f}")
    for f in bm.faces:
        is_back = f.normal.y > 0.05
        fc_ = f.calc_center_median()
        if f.normal.z > 0.5 and not dom[orig[f.verts[0]]].startswith(("upperarm", "lowerarm", "wrist")): is_back = fc_.y > cy_at(fc_.z)   # 어깨 윗면은 앞뒤 가운데 선에서 나눔(면 기울기로 나누면 이음매가 톱니)
        vwhite = bool(c.get("동정") and vdist and not is_back and VD0.get(f, 9) < c.get("V동정폭", 0.012))
        vgit = bool(c.get("깃색") and not vwhite and vdist and not is_back and VD0.get(f, 9) < c.get("V동정폭", 0.012) + c.get("깃폭", 0.02))
        if vwhite: NWHITE_ = globals().get("NWHITE_", 0) + 1
        usetop = TOPF.get(f.index, False)
        for lp in f.loops:
            v = lp.vert; d_ = dom[orig[v]]
            q_ = wrap_point(v.co, d_, cy_at(v.co.z))
            if not d_.startswith(("upperarm", "lowerarm", "wrist")):   # 어깨 윗면(위를 보는 면)은 앞뒤 깊이만큼 아래로 펼침 — 앞 그림에선 어깨 윗면이 선 하나라 앞뒤로 번졌음
                wu_ = max(0.0, min(1.0, (v.normal.z - 0.3) / 0.5)) * max(0.0, min(1.0, (abs(v.co.x) - 0.09) / 0.04))   # 목·깃(가운데 9cm)은 그대로
                if wu_ > 0 and v.co.z < zhi - 0.02: q_.z -= wu_ * abs(v.co.y - cy_at(v.co.z)) * c.get("어깨펼침", 0.9)
            if not d_.startswith(("upperarm", "lowerarm", "wrist")) and v.co.z > zhi - 0.08:   # 목둘레는 감싸지 않음 — 안쪽으로 당겨져 V 안 남색을 집었음
                k_ = min(1, (v.co.z - (zhi - 0.08)) / 0.04); q_ = q_.lerp(v.co, k_)
            lp[uvl].uv = uv_of(q_, is_back, d_, top=c.get("뒤깃" if is_back else "앞깃"), snap=True)
            if c.get("동정") and not d_.startswith(("upperarm", "lowerarm", "wrist")) and nbdist(fc_) < c.get("동정폭", 0.012) and not (is_back and c.get("뒤동정") is False) and abs(fc_.x) < c.get("동정가로", 9.0):   # 면 단위(점마다 하면 경계가 톱니 남색 줄)
                lp[uvl].uv = (c["동정"][0] / AW, 1 - c["동정"][1] / AH)   # 목둘레 맨 위 테는 흰 동정 색(앞 그림의 흰 깃 한 점) — 어깨 위 면이 뒤 그림 남색을 집었음
            elif usetop:   # 목둘레 흰 동정 띠가 먼저 — 위 그림이 띠를 끊어 뒤 목 양옆이 계단처럼 됐음(사용자 2026-12-13 '목깃 가장자리 앞뒤')
                if d_.startswith("upperarm"):   # 팔은 A자로 내려와 있음 → 위 그림(팔 벌린 모습)에선 어깨에서 팔 길이만큼 옆으로
                    sd_ = d_[-2:]; sh_ = bones["upperarm01" + sd_]; tax_ = (bones["lowerarm01" + sd_] - sh_).normalized()
                    L_ = (v.co - sh_).dot(tax_); xt_ = sh_.x + (1 if sh_.x > 0 else -1) * L_   # 어깨 관절 안쪽(음수)도 그대로 — 0으로 자르면 어깨 끝이 한 줄로 늘어남
                else: xt_ = v.co.x
                lp[uvl].uv = uv_top(xt_, v.co.y)
            elif vwhite:
                lp[uvl].uv = (c["동정"][0] / AW, 1 - c["동정"][1] / AH)   # V 가장자리도 흰 동정 — 위 모서리에 남색 조각이 붙었음(사용자 2026-12-13)
            elif vgit:   # 동정 바깥 깃 띠(그림의 깃 색 한 점) — 그림의 흰 동정이 삐져나와 깃 가장자리가 들쭉날쭉했음 (사용자 2026-12-13 '목깃부분 고르게')
                lp[uvl].uv = (c["깃색"][0] / AW, 1 - c["깃색"][1] / AH)
    me = bpy.data.meshes.new(c["이름"]); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(c["이름"], me); scn.collection.objects.link(ob)
    inner = {i for i in keep if not (dom[i] or "").startswith("neck")}   # 목은 숨기지 않음(깃이 덮지 못한 목 뒤에 구멍이 났음)
    inner = {i for i in inner if pos[i].z <= zhi}
    if vin:   # V 안 몸(목·가슴)은 보여야 함 — 옷이 떠 있어 가장자리 너머도 보이므로 옆 2.5cm·아래 5cm 여유(2.5cm 로는 꼭짓점 밑이 검게 뚫려 보였음)
        sh = [V((dx * 0.01, 0, dz * 0.01)) for dx in range(-6, 7, 2) for dz in range(-8, 4, 2)]   # 옆 6cm·아래 8cm (몸 그물이 굵어 2.5cm 로는 V 가장자리 밑이 계단처럼 뚫려 남색·어둠이 보였음, 사용자 '바디를 잘못 자른 것 같은데')
        n0_ = len(inner); inner = {i for i in inner if not any(vin(pos[i] + d_) for d_ in sh)}
        log(f"V 안 몸 남김: {n0_ - len(inner)} 점 (V 꼭짓점 높이 {bz_:.3f}, 위 {az_:.3f}, cyv {cyv:.3f})")
    for _ in range(2): inner = {i for i in inner if all(j in inner for j in nbr[i])}
    r = finish(ob, "윗옷", c["이름"], ["body"] * len(me.vertices), inner, c["이름"] + "_diffuse.png")
    if r: results["윗옷"] = r

# ---------- 4-2. 몸옷 (그림 윤곽 안의 몸 겉면만 떠서 꼭 맞게: 끈 달린 윗옷·반바지·부츠 등, 사용자 2026-12-13 무대 의상) ----------
#   설정 "몸옷": [{"이름","뼈":[뼈 이름 앞부분…],"위","아래"(그림 y),"부풀림"(m),"가면넓힘"(픽셀),"옆여유"(픽셀)}]
from PIL import ImageFilter
for c in CFG.get("몸옷", []):
    zlo, zhi = z_of(c["아래"]), z_of(c["위"])
    BON = tuple(c["뼈"]); dil = int(c.get("가면넓힘", 5)); side_tol = c.get("옆여유", 14)
    def grow(m_): return np.array(Image.fromarray(m_.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(2 * dil + 1))) > 128 if dil > 0 else m_
    FM, BM = grow(FRONT.mask), grow(BACK.mask)
    if c.get("끈"):   # 가는 어깨끈: 몸 그물보다 가늘어 면이 안 잡힘 → 그 높이(그림 y 아래쪽까지)만 윤곽을 더 넓힘
        dil0, (ky, kd) = dil, c["끈"]; dil = kd
        FM2, BM2 = grow(FRONT.mask), grow(BACK.mask); dil = dil0
        for M_, M2 in ((FM, FM2), (BM, BM2)):
            yy = min(int(ky), M_.shape[0]); M_[:yy] = M2[:yy]
    def inside(vw, M_, p):
        x, y = vw.to_img(p); xi, yi = int(round(x)), int(round(y))
        if not (0 <= yi < vw.H): return False
        if 0 <= xi < vw.W and M_[yi, xi]: return True
        row = np.where(M_[yi])[0]
        if not len(row): return False
        return (row.min() - side_tol) <= xi <= (row.max() + side_tol) and (xi < row.min() or xi > row.max())   # 몸이 그림 옷보다 조금 넓은 옆면
    nrmw = [(mw.to_3x3() @ SHAPED.vertices[i].normal).normalized() for i in range(len(SHAPED.vertices))]
    keep = set(); ALLB = tuple(c.get("통째뼈", []))   # 통째뼈 = 그림 윤곽과 상관없이 다 덮는 뼈(부츠의 발·발가락, 가랑이 등)
    from collections import Counter
    log(f"{c['이름']} 높이 안 뼈: " + ", ".join(f"{k}:{n}" for k, n in Counter(d for p, d, ib in zip(pos, dom, inbody) if ib and zlo <= p.z <= zhi).most_common(14)))
    for i, (p, d, ib) in enumerate(zip(pos, dom, inbody)):
        if ib and d and ALLB and d.startswith(ALLB) and zlo <= p.z <= zhi: keep.add(i); continue
        if not (ib and d and d.startswith(BON) and zlo <= p.z <= zhi): continue
        n_ = nrmw[i]; f_, b_ = inside(FRONT, FM, p), inside(BACK, BM, p)
        if (f_ if n_.y < -0.3 else b_ if n_.y > 0.3 else (f_ or b_)): keep.add(i)
    # 작은 조각(그림 장식 때문에 생긴 몇 점짜리 섬)은 뺌
    seen, comps_ = set(), []
    for i in keep:
        if i in seen: continue
        st_, cc = [i], []
        seen.add(i)
        while st_:
            j = st_.pop(); cc.append(j)
            for k in nbr[j]:
                if k in keep and k not in seen: seen.add(k); st_.append(k)
        comps_.append(cc)
    keep = {i for cc in comps_ if len(cc) >= c.get("최소점", 12) for i in cc}
    log(f"{c['이름']}: 몸 점 {len(keep)}개 (조각 {sum(1 for cc in comps_ if len(cc) >= c.get('최소점', 12))}개)")
    bm = bmesh.new(); bm.from_mesh(mh.data)
    for v, sv in zip(bm.verts, SHAPED.vertices): v.co = mw @ sv.co
    dl = bm.verts.layers.deform.active
    if dl: bm.verts.layers.deform.remove(dl)
    for lay in list(bm.loops.layers.uv): bm.loops.layers.uv.remove(lay)
    for f in list(bm.faces):
        if not all(v.index in keep for v in f.verts): bm.faces.remove(f)
    for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
    bm.verts.ensure_lookup_table(); bm.normal_update()
    orig = {v: v.index for v in bm.verts}
    if c.get("곧게자름"):   # 위·아래 끝을 수평으로 곧게 자름 (점 단위로 고르면 밑단·허리가 들쭉날쭉했음, 사용자 2026-12-13 '바지도 고르게')
        for yy_, keep_up in ((c["곧게자름"][0], False), (c["곧게자름"][1], True)):
            zc_ = z_of(yy_); before_ = set(bm.verts)
            res_ = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=V((0, 0, zc_)), plane_no=V((0, 0, 1)))
            for v in bm.verts:
                if v not in orig:   # 자른 곳에 새로 생긴 점 → 가장 가까운 원래 점의 뼈를 씀
                    orig[v] = min((e.other_vert(v) for e in v.link_edges if e.other_vert(v) in orig), key=lambda w: (w.co - v.co).length, default=None)
                    orig[v] = orig[orig[v]] if orig[v] is not None else 0
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.z < zc_ - 1e-5 if keep_up else v.co.z > zc_ + 1e-5)], context="VERTS")
            bm.verts.ensure_lookup_table()
        for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
        bm.normal_update(); log(f"{c['이름']}: 곧게 자름 {c['곧게자름']}")
        zc0_, zc1_ = z_of(c["곧게자름"][1]), z_of(c["곧게자름"][0]); keep = {i for i in keep if zc0_ <= pos[i].z <= zc1_}   # 잘려 나간 곳의 몸은 지우지 않음
    bnd = {v for v in bm.verts if v.is_boundary}
    puff = c.get("부풀림", 0.005)
    nrm = {v: v.normal.copy() for v in bm.verts}
    for v in bm.verts: v.co += nrm[v] * (puff * (0.6 if v in bnd else 1.0))
    for _ in range(2):
        bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if v not in bnd], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    if c.get("곧은다리"):   # 정장 바지: 허리·엉덩이는 윗옷 안에 얇게(부풀림), 다리는 허벅지 굵기에서 곧게 떨어지게 — 몸 따라 붙으면 쫄바지(사용자 2026-12-15 '바지가 외투보다 큼')
        g_ = c["곧은다리"]; zcr = z_of(g_.get("가랑이", 1000)); taper = g_.get("좁힘", 0.25); ramp = g_.get("이어짐", 0.06)
        legv = [v for v in bm.verts if v.co.z < zcr]
        zmin = min((v.co.z for v in legv), default=zcr)
        cen, rad = {}, {}
        for v in legv:
            k = (v.co.x > 0, round(v.co.z / 0.02)); cen.setdefault(k, []).append(v.co.copy())
        for k, ps in cen.items():
            cx = sum(p.x for p in ps) / len(ps); cy = sum(p.y for p in ps) / len(ps); cen[k] = (cx, cy)
            rad[k] = max(math.hypot(p.x - cx, p.y - cy) for p in ps)
        rtop = {}
        for sd in (False, True):
            ks = sorted([k for k in rad if k[0] == sd and k[1] * 0.02 < zcr - 0.03], key=lambda k: -k[1])[:3]
            rtop[sd] = sum(rad[k] for k in ks) / len(ks) if ks else 0.08
        n_ = 0
        for v in legv:
            if v in bnd and v.co.z > zcr - 0.02: continue
            k = (v.co.x > 0, round(v.co.z / 0.02)); cx, cy = cen[k]
            t_ = (zcr - v.co.z) / max(1e-6, zcr - zmin); w_ = min(1.0, (zcr - v.co.z) / ramp)
            tgt = rtop[k[0]] * (1 - taper * t_) * g_.get("배율", 0.95)
            dx, dy = v.co.x - cx, v.co.y - cy; r_ = math.hypot(dx, dy)
            if r_ < 1e-6 or r_ >= tgt: continue
            if v.co.x * (v.co.x - cx) < 0 and v.co.z > zcr - 0.25: tgt = r_ + (tgt - r_) * 0.3   # 안쪽 허벅지(두 다리 사이)는 조금만 — 다리끼리 겹침
            s_ = 1 + (tgt / r_ - 1) * w_; v.co.x = cx + dx * s_; v.co.y = cy + dy * s_; n_ += 1
        for _ in range(2):
            bmesh.ops.smooth_vert(bm, verts=[v for v in legv if v not in bnd], factor=0.4, use_axis_x=True, use_axis_y=True, use_axis_z=False)
        bm.normal_update(); log(f"{c['이름']}: 곧은 다리 점 {n_}개 (가랑이 z {zcr:.3f}, 허벅지 반지름 {rtop[False]:.3f}/{rtop[True]:.3f})")
    if c.get("발가락덮기"):   # 부츠: 발·발가락 점을 발마다 볼록 껍질(감싼 모양) 위로 옮겨 발가락 골이 없는 신발 앞코로
        from mathutils.bvhtree import BVHTree
        for sd in (".L", ".R"):
            fv = [v for v in bm.verts if dom[orig[v]].startswith(("toe", "foot")) and dom[orig[v]].endswith(sd)]
            if len(fv) < 8: continue
            hb = bmesh.new(); hv = [hb.verts.new(v.co) for v in fv]
            bmesh.ops.convex_hull(hb, input=hv); bmesh.ops.delete(hb, geom=[v for v in hb.verts if not v.link_faces], context="VERTS")
            tr = BVHTree.FromBMesh(hb)
            ztop = max(v.co.z for v in fv); mv_ = []
            for v in fv:
                if v in bnd: continue
                q, n_, _, _ = tr.find_nearest(v.co)
                if q is None: continue
                w_ = min(1.0, max(0.0, (ztop - v.co.z) / 0.03))   # 발목 쪽은 조금만 (부츠 목과 자연스럽게)
                mv_.append((q - v.co).length * w_); v.co = v.co.lerp(q, w_)
            hb.free()
            log(f"부츠 앞코 {sd}: 점 {len(fv)}개, 옮김 평균 {sum(mv_) / max(1, len(mv_)) * 1000:.1f}mm 최대 {max(mv_ or [0]) * 1000:.1f}mm")
        for _ in range(int(c["발가락덮기"])):
            bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if dom[orig[v]].startswith("toe") and v not in bnd], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bm.normal_update()
        for v in bm.verts:   # 껍질 위로 옮기면 몸 겉면(발가락 끝)과 딱 붙어 몸이 비침 → 다시 부풀림만큼 띄움
            if dom[orig[v]].startswith(("toe", "foot")) and v not in bnd: v.co += v.normal * puff
    if c.get("볼록덮기"):   # 투구: 그림 y 보다 위의 점을 모두 볼록 껍질 위로 옮겨 코·입술·눈 골이 없는 둥근 겉면으로 (사용자 2026-12-16 로봇)
        from mathutils.bvhtree import BVHTree
        zc_ = z_of(c["볼록덮기"]); hv_ = [v for v in bm.verts if v.co.z > zc_]
        if len(hv_) >= 8:
            hb = bmesh.new(); hh = [hb.verts.new(v.co) for v in hv_]
            bmesh.ops.convex_hull(hb, input=hh); bmesh.ops.delete(hb, geom=[v for v in hb.verts if not v.link_faces], context="VERTS")
            tr = BVHTree.FromBMesh(hb); mv_ = []
            for v in hv_:
                if v in bnd: continue
                q, n_, _, _ = tr.find_nearest(v.co)
                if q is None: continue
                w_ = min(1.0, max(0.0, (v.co.z - zc_) / 0.03))
                mv_.append((q - v.co).length * w_); v.co = v.co.lerp(q, w_)
            hb.free(); log(f"{c['이름']}: 볼록 덮기 점 {len(hv_)}개, 옮김 평균 {sum(mv_) / max(1, len(mv_)) * 1000:.1f}mm")
            for _ in range(3):
                bmesh.ops.smooth_vert(bm, verts=[v for v in hv_ if v not in bnd], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
            bm.normal_update()
            for v in hv_:
                if v not in bnd: v.co += v.normal * puff
    for sc_ in c.get("어깨끈", []):   # 가는 어깨끈: 몸을 x=끈 자리 평면으로 잘라 나온 어깨 위 곡선을 따라 리본을 붙임
        xs, wd = sc_["x"], sc_.get("폭", 0.01); z_f = z_of(sc_["앞아래"]); z_b = z_of(sc_.get("뒤아래", sc_["앞아래"]))
        tb = bmesh.new(); tb.from_mesh(mh.data)
        for v, sv in zip(tb.verts, SHAPED.vertices): v.co = mw @ sv.co
        tb.verts.ensure_lookup_table()
        okb = ("spine", "breast", "clavicle", "shoulder", "neck")
        bmesh.ops.delete(tb, geom=[v for v in tb.verts if not (inbody[v.index] and v.co.z > min(z_f, z_b) - 0.03 and abs(v.co.x - xs) < 0.06 and (dom[v.index] or "").startswith(okb))], context="VERTS")
        cut = bmesh.ops.bisect_plane(tb, geom=tb.verts[:] + tb.edges[:] + tb.faces[:], plane_co=V((xs, 0, 0)), plane_no=V((1, 0, 0)))["geom_cut"]
        pts = [v.co.copy() for v in cut if isinstance(v, bmesh.types.BMVert)]; tb.free()
        if len(pts) < 6: log(f"어깨끈 x={xs}: 자른 점 부족 {len(pts)}"); continue
        yc = (min(p.y for p in pts) + max(p.y for p in pts)) / 2; zc = min(z_f, z_b) - 0.06
        pts = [p for p in pts if (p.z >= z_f if p.y < yc else p.z >= z_b)]
        pts.sort(key=lambda p: math.atan2(p.z - zc, p.y - yc))
        pts2 = [pts[0]]
        for p in pts[1:]:
            if (p - pts2[-1]).length > 0.004: pts2.append(p)
        ring = []
        for k, p in enumerate(pts2):
            a_, b_ = pts2[max(0, k - 1)], pts2[min(len(pts2) - 1, k + 1)]
            t_ = (b_ - a_); t_.x = 0; t_.normalize()
            n2 = V((0, t_.z, -t_.y))
            if n2.dot(V((0, p.y - yc, p.z - zc))) < 0: n2 = -n2
            q = p + n2 * (puff + 0.0015)
            ring.append((bm.verts.new(q - V((wd / 2, 0, 0))), bm.verts.new(q + V((wd / 2, 0, 0)))))
        near = min(range(len(pos)), key=lambda i: (pos[i] - pts2[len(pts2) // 2]).length)
        for a_, b_ in ring: orig[a_] = orig[b_] = near
        for (a0, b0), (a1, b1) in zip(ring, ring[1:]): bm.faces.new((a0, b0, b1, a1))
        log(f"어깨끈 x={xs}: 점 {len(pts2)}개, 길이 {sum((p - q).length for p, q in zip(pts2, pts2[1:])):.3f}m")
        bm.normal_update()
    # 몸에 묻힌 곳 막기: 매끄럽게 펴면 볼록한 곳(엉덩이·가슴·종아리)이 몸 쪽으로 당겨져 살이 비침 → 몸 겉면에서 최소 거리만큼 다시 띄움 (사용자 2026-12-13 '옷이 몸에 들어간 곳 점검')
    from mathutils.bvhtree import BVHTree
    if "BODYTREE" not in globals():
        bb_ = bmesh.new(); bb_.from_mesh(mh.data)
        for v, sv in zip(bb_.verts, SHAPED.vertices): v.co = mw @ sv.co
        bmesh.ops.delete(bb_, geom=[v for v in bb_.verts if not inbody[v.index]], context="VERTS")
        BODYTREE = BVHTree.FromBMesh(bb_); bb_.free()
    gap = c.get("최소간격", puff * 0.8); moved_ = 0
    for v in bm.verts:   # 가장 가까운 몸 겉면은 원래 그 점이 붙어 있던 자리 둘레에서만 찾음 (온몸에서 찾으면 몸통 옆 점이 팔 표면 기준으로 밀려 날개처럼 튀어나왔음)
        q, n_, _, dist_ = BODYTREE.find_nearest(v.co, 0.03)
        if q is None: continue
        if (q - pos[orig[v]]).length > 0.03: continue
        sd_ = (v.co - q).dot(n_)
        if sd_ < gap: v.co = q + n_ * gap + (v.co - q - n_ * sd_); moved_ += 1
    bm.normal_update(); log(f"{c['이름']}: 몸에 가까운 점 {moved_}개를 {gap * 1000:.1f}mm 로 띄움")
    # 감싸 비추기 축: 몸통 = 가운데 세로축, 다리 = 다리마다 세로축 (높이 2cm 칸마다 가운데)
    LEG = ("upperleg", "lowerleg", "foot", "toe")
    ctrs = {}
    for v in bm.verts:
        d_ = dom[orig[v]]; key = (d_[-2:] if d_.startswith(LEG) else "T", round(v.co.z / 0.02))
        ctrs.setdefault(key, []).append(v.co)
    ctrs = {k: ((min(p.x for p in ps) + max(p.x for p in ps)) / 2, (min(p.y for p in ps) + max(p.y for p in ps)) / 2) for k, ps in ctrs.items()}
    uvl = bm.loops.layers.uv.new("UVMap")
    saved_ = (FRONT.mask, BACK.mask)
    if c.get("가면열기"):   # 그림 옷 밖으로 늘어진 가는 장식(반바지 옆 사슬)을 빼고 천 자리만 → 옆면이 흰 사슬 색을 집지 않게
        r_ = int(c["가면열기"])
        def op_(m_): return np.array(Image.fromarray(m_.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(2 * r_ + 1)).filter(ImageFilter.MaxFilter(2 * r_ + 1))) > 128
        FRONT.mask, BACK.mask = op_(FRONT.mask), op_(BACK.mask)
    if c.get("천채도"):   # 이 옷의 천 색(채도 높은 곳)만 가면으로 → 바로 위 레이스·맨살 색을 집지 않음 (반바지 허리)
        for vw_ in (FRONT, BACK):
            sat_ = Image.fromarray(np.array(vw_.img.convert("HSV"))[..., 1]).filter(ImageFilter.BoxBlur(6))   # 반짝이 천은 점마다 채도가 달라 주변 평균으로
            th_, yl_ = c["천채도"]; low_ = np.array(sat_) <= th_; low_[int(yl_ * vw_.f):] = False   # 허리띠 위쪽 줄까지만 (가운데 사슬 장식은 남김)
            vw_.mask = vw_.mask & ~low_
    MIRROR_SNAP = bool(c.get("거울채움"))
    WRAP0 = WRAP; WRAP = c.get("감싸기", WRAP)
    def keyof_(v):
        d_ = dom[orig[v]]; return (d_[-2:] if d_.startswith(LEG) else "T", round(v.co.z / 0.02))
    def mapl_(v):
        kx, ky = ctrs[keyof_(v)]
        if keyof_(v)[0] == "T": kx = 0.0
        l_ = v.co.x - kx; dd = v.co.y - ky; return kx, wrap_lat(l_, dd, math.hypot(l_, dd))
    fit_ = {}
    if c.get("옆맞춤"):   # 둘레 전체를 그림 천 폭 안에 들어가게 줄임 — 몸이 그림 옷보다 넓으면 옆면이 그림 밖(가장자리)을 집어 가로 줄무늬가 생겼음
        ext_ = {}
        for v in bm.verts:
            k_ = keyof_(v); kx, m_ = mapl_(v); lo_, hi_ = ext_.get(k_, (0.0, 0.0)); ext_[k_] = (min(lo_, m_), max(hi_, m_))
        for k_, (lo_, hi_) in ext_.items():
            vw_ = FRONT; kx = 0.0 if k_[0] == "T" else ctrs[k_][0]
            xi_, yi_ = vw_.to_img(V((kx, 0, k_[1] * 0.02))); yi_ = int(min(vw_.H - 1, max(0, yi_))); xi_ = int(min(vw_.W - 1, max(0, xi_)))
            row_ = vw_.mask[yi_]
            if not row_[xi_]: continue
            a_ = xi_
            while a_ > 0 and row_[a_ - 1]: a_ -= 1
            b_ = xi_
            while b_ < vw_.W - 1 and row_[b_ + 1]: b_ += 1
            wl_ = abs(xi_ - a_) * vw_.S * 0.9; wr_ = abs(b_ - xi_) * vw_.S * 0.9   # 그림 x 와 몸 x 의 방향: to_img 는 x 가 커지면 그림 오른쪽
            fl_ = min(1.0, wl_ / max(1e-6, -lo_)); fr_ = min(1.0, wr_ / max(1e-6, hi_))
            fit_[k_] = (fl_, fr_)
        log(f"{c['이름']}: 옆맞춤 줄인 비율 평균 {sum(min(a, b) for a, b in fit_.values()) / max(1, len(fit_)):.2f}")
    SIDE = c.get("옆천")   # 옆면(몸 옆을 보는 면)은 앞·뒤 그림에선 가는 띠라 무늬가 가로로 늘어남 → 뒤 그림의 천 한 곳을 옆에서 비추듯 1:1로 (사용자 2026-12-13 반바지 옆 줄무늬)
    for f in bm.faces:
        is_back = f.normal.y > 0.05
        if SIDE and abs(f.normal.x) > SIDE["기준"]:
            for lp in f.loops:
                v = lp.vert; kx, ky = ctrs[keyof_(v)]
                x_ = BACK.CX + SIDE["x"] + SIDE.get("배율", 0.6) * (v.co.y - ky) / BACK.S; y_ = BACK.to_img(v.co)[1]
                x_ = min(BACK.W - 1, max(0, x_)); y_ = min(BACK.H - 1, max(0, y_))
                y0_ = y_
                for k_ in range(80):   # 천 밖(배경)이면 위로 옮김 (밑단 둥근 곳)
                    if BACK.mask[int(y_), int(x_)]: break
                    y_ = max(0, y_ - 1)
                if not BACK.mask[int(y_), int(x_)]:   # 그래도 밖이면 천 가운데 쪽 같은 높이로
                    y_ = y0_; x_ = BACK.CX + SIDE["x"]
                    for k_ in range(120):
                        if BACK.mask[int(y_), int(x_)]: break
                        y_ = max(0, y_ - 1)
                lp[uvl].uv = ((x_ + FRONT.W) / AW, 1 - y_ / AH)
            continue
        for lp in f.loops:
            v = lp.vert; d_ = dom[orig[v]]
            kx, ky = ctrs[(d_[-2:] if d_.startswith(LEG) else "T", round(v.co.z / 0.02))]
            if not d_.startswith(LEG): kx = 0.0
            l_ = v.co.x - kx; dd = v.co.y - ky; rho = math.hypot(l_, dd)
            m_ = wrap_lat(l_, dd, rho)
            if fit_.get(keyof_(v)): m_ *= fit_[keyof_(v)][0 if m_ < 0 else 1]
            q_ = V((kx + m_, v.co.y, v.co.z))
            if d_.startswith(ARMB):   # 팔·손은 몸 가운데로 감싸지 않고 팔 자세 맞춤(warp)으로 그림 팔에서 색을 집음 (로봇 팔 흰 얼룩, 사용자 2026-12-17)
                sh_ = bones.get("upperarm01" + d_[-2:]); wb_ = bones.get("wrist" + d_[-2:]); qa_ = v.co.copy()
                if sh_ is not None and wb_ is not None:   # 팔 바깥 면(옆에서 보이는 곳)이 그림 팔 테두리 밖 흰 바탕을 집지 않게 팔 가운데 줄 쪽으로 당겨 집음
                    ax_ = wb_ - sh_; t_ = max(0.0, min(1.3, (qa_ - sh_).dot(ax_) / ax_.length_squared)); c_ = sh_ + ax_ * t_
                    k_ = c.get("팔안쪽", 0.65); qa_.x = c_.x + (qa_.x - c_.x) * k_; qa_.z = c_.z + (qa_.z - c_.z) * k_
                lp[uvl].uv = uv_of(qa_, is_back, d_, snap=True); continue
            lp[uvl].uv = uv_of(q_, is_back, None, snap=True)
    if os.environ.get("UVDBG"):
        rec_ = [(lp[uvl].uv.x, lp[uvl].uv.y, lp.vert.co.x, lp.vert.co.y, lp.vert.co.z, f.normal.x, f.normal.y) for f in bm.faces for lp in f.loops]
        np.save(os.environ["UVDBG"] + c["이름"] + ".npy", np.array(rec_)); ATLAS.save(os.environ["UVDBG"] + "atlas.png")
    FRONT.mask, BACK.mask = saved_; WRAP = WRAP0; MIRROR_SNAP = False
    me = bpy.data.meshes.new(c["이름"]); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(c["이름"], me); scn.collection.objects.link(ob)
    inner = set(keep)
    for _ in range(2): inner = {i for i in inner if all(j in inner for j in nbr[i])}
    grp_ = "body" if c.get("팔붙임", False) or any(b_.startswith(("upperarm", "lowerarm", "wrist", "foot", "toe", "lowerleg")) for b_ in BON) else "body_noarm"
    if grp_ == "body_noarm" and "body_noarm" not in mh.vertex_groups:   # 몸통 옷은 팔·손에 붙지 않게 (손이 허벅지 옆, 팔이 겨드랑이 옆이라 가장 가까운 몸 면으로 팔·손가락이 잡혀 다른 체형에서 옷이 날개처럼 튀어나왔음, 사용자 2026-12-13 4번 체형)
        ARMS_ = ("upperarm", "lowerarm", "wrist", "finger", "metacarpal", "hand", "thumb")
        vg_ = mh.vertex_groups.new(name="body_noarm")
        vg_.add([i for i in range(len(mh.data.vertices)) if inbody[i] and not (dom[i] or "").startswith(ARMS_)], 1.0, "REPLACE")
        _real_cache = LocationService.get_user_cache
        LocationService.get_user_cache = staticmethod(lambda n_: _real_cache(n_ + "_noarm" if n_ == "basemesh_xref" else n_))
        cd_ = LocationService.get_user_cache("basemesh_xref")
        if not os.path.exists(cd_):
            os.makedirs(cd_, exist_ok=True)
            MeshCrossRef(mh, after_modifiers=False, build_faces_by_group_reference=True, cache_dir=cd_, write_cache=True, read_cache=False)
        log("몸통만(팔·손 뺌) 맞춤 그룹 만듦")
    r = finish(ob, "몸옷", c["이름"], [grp_] * len(me.vertices), inner, c["이름"] + "_diffuse.png")
    if r: results[c["이름"]] = r

if "윗옷" in CFG: log(f"V 흰 동정 면 {globals().get('NWHITE_', 0)}개")
# ---------- 5. 치마 (그림 폭으로 종 모양 통) ----------
if "치마" in CFG:
    c = CFG["치마"]
    if c.get("장식지움"):   # 저고리에 달린 옷고름·술(금색)이 치마 그림 위에 늘어져 있으면 치마 옆에 늘어난 금색 덩어리가 됨 → 그 높이의 금색 점을 줄마다 양옆 천 색으로 메움 (사용자 2026-12-13 납매 한복)
        y0_, y1_ = c["장식지움"]
        for vw_, xo_ in ((FRONT, 0), (BACK, FRONT.W)):
            a_ = np.array(vw_.img).astype(int); r_, g_, b_ = a_[..., 0], a_[..., 1], a_[..., 2]
            gold_ = (r_ - b_ > 70) & (g_ - b_ > 30) & vw_.mask
            gold_ = np.array(Image.fromarray(gold_.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(9))) > 128
            ys_ = range(int(y0_ * vw_.f), min(vw_.H, int(y1_ * vw_.f)))
            for y in ys_:
                row = gold_[y]; x = 0
                while x < vw_.W:
                    if not row[x]: x += 1; continue
                    x2 = x
                    while x2 < vw_.W and row[x2]: x2 += 1
                    L_ = a_[y, max(0, x - 1)]; R_ = a_[y, min(vw_.W - 1, x2)]
                    for k in range(x, x2): a_[y, k] = L_ + (R_ - L_) * (k - x + 1) / (x2 - x + 1)
                    x = x2
            ATLAS.paste(Image.fromarray(a_.astype(np.uint8)), (xo_, 0))
        log(f"치마 장식(금색) 지움: 그림 y {y0_}~{y1_}")
    hsv = np.array(IMG.convert("HSV"))
    pink = mask if c.get("치마폭가면") else mask & (hsv[..., 1] > 35)   # 치마폭가면: 위가 흰 치마는 색 진한 곳만 재면 폭이 0 이 됨 (청자 학 한복 2026-12-13)
    GAP = 25   # 노리개·끈 때문에 끊긴 곳은 25픽셀까지 이어 봄
    def half_w(py):
        row = pink[int(py)]; cx = int(CX)
        if not row[max(0, cx - 40):cx + 40].any(): return None
        l = cx; gap = 0
        while l > 0 and gap < GAP:
            l -= 1; gap = 0 if row[l] else gap + 1
        r_ = cx; gap = 0
        while r_ < IW - 1 and gap < GAP:
            r_ += 1; gap = 0 if row[r_] else gap + 1
        return ((r_ - GAP) - (l + GAP)) / 2 * S
    NZ, NA = 48, 64
    pys = np.linspace(c["위"], c["밑단"], NZ)
    hw = [half_w(py) for py in pys]
    last = None
    for i in range(NZ):   # 빈 줄 채우기
        if hw[i] is None: hw[i] = last
        last = hw[i]
    hw = [x if x is not None else 0.15 for x in hw]
    if c.get("팔아래"):   # 소매가 치마 옆에 붙어 있는 높이(그림 y 팔아래 위쪽)는 폭을 재면 소매까지 잡혀 치마 위가 네모나게 넓어졌음 → 허리 폭에서 팔아래 폭까지 곧게 이어 줌 (사용자 2026-12-13 한란 한복)
        GAP0 = GAP; GAP = 3; w0 = half_w(c["위"] + 5) or 0.12; GAP = GAP0
        ya = c["팔아래"]; ia = int(np.argmin(np.abs(pys - ya))); wa = hw[ia]
        for i in range(ia):
            t_ = (pys[i] - pys[0]) / max(1, ya - pys[0]); hw[i] = w0 + (wa - w0) * t_ ** 0.8
        log(f"치마 위 폭 {w0:.3f} → 팔 아래 {wa:.3f}m")
        for vw_ in (FRONT, BACK):   # 색 집을 때도 소매·소매 사이 배경을 안 집게: 팔아래 위쪽 줄은 치마 폭 밖을 천에서 뺌
            cl_ = vw_.cloth.copy()
            for i in range(ia):
                y0_ = int(pys[i] * vw_.f); y1_ = int(pys[i + 1] * vw_.f) + 1; wp_ = hw[i] / vw_.S
                cl_[y0_:y1_, :max(0, int(vw_.CX - wp_))] = False; cl_[y0_:y1_, int(vw_.CX + wp_):] = False
            vw_.cloth = cl_
    for i in range(1, NZ): hw[i] = max(hw[i], hw[i - 1])   # 치마는 아래로 갈수록 넓게(비치는 밑단을 덜 잡아 오므라졌음)
    FULL = float(c.get("풍성", 0.35 if "chima" in c["이름"] else 0.0))   # 한복 치마는 약간 풍성하게 — 몸에 달라붙지 않게 (사용자 2026-12-14 '한복치마는 약간풍성해야하는데 몸에달라붙는 게 아닌듯')
    if FULL > 0:                                                        #   가슴끈 바로 밑은 그대로, 아래로 갈수록 폭·앞뒤 깊이를 넓힘(밑단 1+FULL 배)
        hw = [w_ * (1 + FULL * (i / (NZ - 1)) ** 0.8) for i, w_ in enumerate(hw)]
        log(f"치마 풍성 {FULL}: 밑단 반폭 {hw[-1]:.3f}m")
    # 몸 단면(팔·손 빼고)
    ARMB = ("upperarm", "lowerarm", "wrist", "finger", "metacarpal", "shoulder01")
    pts = [p for p, d, ib in zip(pos, dom, inbody) if ib and d and not d.startswith(ARMB)]
    ztop_w = z_of(c["위"]); zbot = z_of(c["밑단"])
    rings = []
    for i, py in enumerate(pys):
        z = z_of(py)
        sl = [p for p in pts if abs(p.z - z) < 0.012] or [p for p in pts if abs(p.z - z) < 0.03]
        cx = 0.0; cy = (min(p.y for p in sl) + max(p.y for p in sl)) / 2
        rb = [0.0] * NA
        for p in sl:
            a = math.atan2(p.y - cy, p.x - cx); j = int((a + math.pi) / (2 * math.pi) * NA) % NA
            rb[j] = max(rb[j], math.hypot(p.x - cx, p.y - cy))
        for _ in range(2):  # 빈 칸 메우기·부드럽게
            rb = [max(rb[j], (rb[j - 1] + rb[(j + 1) % NA]) / 2) for j in range(NA)]
        t = i / (NZ - 1)
        a_ = hw[i]; bdep = max(a_ * (0.75 + 0.15 * t + (0.1 * t if FULL > 0 else 0.0)), 0.0)
        ring = []
        for j in range(NA):
            th = -math.pi + (j + 0.5) * 2 * math.pi / NA
            re = a_ * bdep / math.sqrt((bdep * math.cos(th)) ** 2 + (a_ * math.sin(th)) ** 2)
            rr = max(re, rb[j] + 0.012)
            ring.append([rr, th])
        rings.append((z, cx, cy, ring))
    # 위아래로 부드럽게 (맨 위 줄은 몸에 붙인 그대로)
    for _ in range(4):
        for i in range(1, NZ - 1):
            for j in range(NA):
                a0 = rings[i - 1][3][j][0]; a1 = rings[i][3][j][0]; a2 = rings[i + 1][3][j][0]
                rings[i][3][j][0] = max(a1 * 0.5 + (a0 + a2) * 0.25, rings[i][3][j][0] * 0.98)
    # 치마는 가슴에서 곧게 떨어짐: 아래 줄은 윗줄보다 안으로 들어가지 않음(엉덩이 모양이 드러나지 않게)
    for i in range(1, NZ):
        for j in range(NA):
            rings[i][3][j][0] = max(rings[i][3][j][0], rings[i - 1][3][j][0] + 0.0015)
    cy_bot = rings[-1][2]
    bm = bmesh.new(); grid = []
    for i, (z, cx, cy, ring) in enumerate(rings):
        # 아래로 갈수록 가운데를 몸 앞뒤 가운데에서 천천히 고정(다리 사이로 꺾이지 않게)
        row = []
        for rr, th in ring:
            row.append(bm.verts.new((cx + rr * math.cos(th), cy + rr * math.sin(th), z)))
        grid.append(row)
    for i in range(NZ - 1):
        for j in range(NA):
            bm.faces.new((grid[i][j], grid[i][(j + 1) % NA], grid[i + 1][(j + 1) % NA], grid[i + 1][j]))
    bm.normal_update()
    for f in bm.faces:   # 바깥을 보게
        cen = f.calc_center_median(); out = V((cen.x, cen.y - rings[0][2], 0))
        if f.normal.dot(out) < 0: f.normal_flip()
    bm.normal_update()
    uvl = bm.loops.layers.uv.new("UVMap")
    saved_ = (FRONT.mask, BACK.mask)
    if c.get("가면열기"):   # 그림 옷 밖으로 늘어진 가는 장식(반바지 옆 사슬)을 빼고 천 자리만 → 옆면이 흰 사슬 색을 집지 않게
        r_ = int(c["가면열기"])
        def op_(m_): return np.array(Image.fromarray(m_.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(2 * r_ + 1)).filter(ImageFilter.MaxFilter(2 * r_ + 1))) > 128
        FRONT.mask, BACK.mask = op_(FRONT.mask), op_(BACK.mask)
    if c.get("천채도"):   # 이 옷의 천 색(채도 높은 곳)만 가면으로 → 바로 위 레이스·맨살 색을 집지 않음 (반바지 허리)
        for vw_ in (FRONT, BACK):
            sat_ = Image.fromarray(np.array(vw_.img.convert("HSV"))[..., 1]).filter(ImageFilter.BoxBlur(6))   # 반짝이 천은 점마다 채도가 달라 주변 평균으로
            th_, yl_ = c["천채도"]; low_ = np.array(sat_) <= th_; low_[int(yl_ * vw_.f):] = False   # 허리띠 위쪽 줄까지만 (가운데 사슬 장식은 남김)
            vw_.mask = vw_.mask & ~low_
    MIRROR_SNAP = bool(c.get("거울채움"))
    WRAP0 = WRAP; WRAP = c.get("감싸기", WRAP)
    def keyof_(v):
        d_ = dom[orig[v]]; return (d_[-2:] if d_.startswith(LEG) else "T", round(v.co.z / 0.02))
    def mapl_(v):
        kx, ky = ctrs[keyof_(v)]
        if keyof_(v)[0] == "T": kx = 0.0
        l_ = v.co.x - kx; dd = v.co.y - ky; return kx, wrap_lat(l_, dd, math.hypot(l_, dd))
    fit_ = {}
    if c.get("옆맞춤"):   # 둘레 전체를 그림 천 폭 안에 들어가게 줄임 — 몸이 그림 옷보다 넓으면 옆면이 그림 밖(가장자리)을 집어 가로 줄무늬가 생겼음
        ext_ = {}
        for v in bm.verts:
            k_ = keyof_(v); kx, m_ = mapl_(v); lo_, hi_ = ext_.get(k_, (0.0, 0.0)); ext_[k_] = (min(lo_, m_), max(hi_, m_))
        for k_, (lo_, hi_) in ext_.items():
            vw_ = FRONT; kx = 0.0 if k_[0] == "T" else ctrs[k_][0]
            xi_, yi_ = vw_.to_img(V((kx, 0, k_[1] * 0.02))); yi_ = int(min(vw_.H - 1, max(0, yi_))); xi_ = int(min(vw_.W - 1, max(0, xi_)))
            row_ = vw_.mask[yi_]
            if not row_[xi_]: continue
            a_ = xi_
            while a_ > 0 and row_[a_ - 1]: a_ -= 1
            b_ = xi_
            while b_ < vw_.W - 1 and row_[b_ + 1]: b_ += 1
            wl_ = abs(xi_ - a_) * vw_.S * 0.9; wr_ = abs(b_ - xi_) * vw_.S * 0.9   # 그림 x 와 몸 x 의 방향: to_img 는 x 가 커지면 그림 오른쪽
            fl_ = min(1.0, wl_ / max(1e-6, -lo_)); fr_ = min(1.0, wr_ / max(1e-6, hi_))
            fit_[k_] = (fl_, fr_)
        log(f"{c['이름']}: 옆맞춤 줄인 비율 평균 {sum(min(a, b) for a, b in fit_.values()) / max(1, len(fit_)):.2f}")
    for f in bm.faces:
        is_back = f.normal.y > 0.05
        for lp in f.loops:   # 밑단 1.5cm 는 그림 밑단 위 색(그 아래는 배경이라 흰 띠가 됐음)
            q_ = wrap_point(lp.vert.co, None, rings[lp.vert.index // NA][2]); q_.z = max(q_.z, zbot + 0.015); lp[uvl].uv = uv_of(q_, is_back, cloth=True)
    zwaist = (bones["spine05"].z + bones["spine04"].z) / 2
    me = bpy.data.meshes.new(c["이름"]); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(c["이름"], me); scn.collection.objects.link(ob)
    # 치마 보조 틀 맨 위(엉덩이 위)까지는 보조 틀에 붙임 — 몸에 붙이면 체형이 다른 모델에서 엉덩이 모양이 드러남
    hs_gi = mh.vertex_groups["helper-skirt"].index
    hs_top = max(pos[v.index].z for v in mh.data.vertices if any(g.group == hs_gi for g in v.groups))
    groups = ["helper-skirt" if v.co.z < hs_top - 0.01 else "body" for v in me.vertices]
    r = finish(ob, "치마", c["이름"], groups, None, c["이름"] + "_diffuse.png")
    if r: results["치마"] = r

json.dump(results, open(os.path.join(OUT, "결과.json"), "w"), ensure_ascii=False, indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "맞춤확인.blend"))
