# -*- coding: utf-8 -*-
"""머리 모양 그림(앞·옆·뒤) → MakeHuman 머리(.mhclo) — 옷처럼 그림에서 바로 등록
(사용자 2026-12-13 '머리스타일을 의상처럼 등록하면 좋겠어', 참고 그림 실사3D/옷그림/허쉬컷/시트원본.png)

   방법: 비슷한 MakeHuman 머리(바탕머리)를 불러와
     ① 크기: 바탕머리의 정수리~귀 높이 너비와 그림의 같은 자리 너비가 같아지게 그림 1픽셀 = 몇 m 를 찾음
     ② 길이: 귀 아래 머리를 그림의 머리 끝 높이까지 늘이거나 줄임
     ③ 너비·두께: 높이마다 앞 그림 너비(좌우)·옆 그림 너비(앞뒤)에 맞춰 늘임 (정수리 쪽은 그대로 → 머리통에 꼭 맞음)
     ④ 몸·어깨 안으로 들어간 점은 밖으로 밀어냄
     ⑤ 그림 입힘: 앞을 보는 면 = 앞 그림, 뒤 = 뒤 그림, 옆 = 옆 그림 (투명도 = 그림의 머리 윤곽 → 끝이 가늘게 흩어짐)
   설정(json): {"그림": 시트, "앞": [x0,y0,x1,y1], "옆": [...], "뒤": [...] (시트에서 자를 칸), "바탕머리": "elvs_daisy_hair",
               "이름": "hush_cut_hair", "결과": 폴더, "밝기한계": 205, "정수리깊이": 0.08}
   실행: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/그림머리_만들기.py -- <설정.json>
   결과 폴더를 MPFB data/hair 에 복사 → 모델값 `머리=<이름>`"""
import bpy, bmesh, sys, os, json, math, uuid, shutil, hashlib, io
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageFilter
import addon_utils
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.clothesservice import ClothesService
from bl_ext.user_default.mpfb.services.locationservice import LocationService
from bl_ext.user_default.mpfb.entities.meshcrossref import MeshCrossRef

a = sys.argv[sys.argv.index("--") + 1:]
CFGP = os.path.abspath(a[0]); BASE = os.path.dirname(CFGP); CFG = json.load(open(CFGP, encoding="utf8"))
NAME = CFG.get("이름", "picture_hair")
OUT = os.path.abspath(os.path.join(BASE, CFG.get("결과", "결과"))); os.makedirs(OUT, exist_ok=True)
DATA = os.path.join(os.environ["BLENDER_USER_RESOURCES"], "extensions/.user/user_default/mpfb/data")
SRC = CFG.get("바탕머리", "elvs_daisy_hair")
def log(*x): print("[그림머리]", *x, flush=True)

# ---------- 그림: 칸 자르기 · 머리 윤곽 ----------
SHEET = Image.open(os.path.join(BASE, CFG["그림"])).convert("RGB")
LIM = CFG.get("밝기한계", 205)
class View:
    def __init__(self, box):
        self.img = SHEET.crop(tuple(box)); self.W, self.H = self.img.size
        a_ = np.asarray(self.img).astype(np.float32); lum = a_.mean(2)
        m = lum < LIM
        # 가는 선(칸 나눔 줄)은 지움: 가로로 길고 얇은 회색 줄
        edge = lum[:, :8].mean(1)   # 칸 왼쪽 끝(배경)이 어두운 줄 = 가로 눈금선 → 그 줄의 밝은 회색 점은 머리 아님
        for y in np.where(edge < LIM + 15)[0]: m[y] &= lum[y] < 150
        m = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MedianFilter(3))) > 128
        self.mask = m
        self.tex = m & (lum > CFG.get("그늘한계", 18)) & (lum < CFG.get("빛한계", 140))   # 너무 밝은 곳(흩어진 가닥 사이 배경)도 뺌   # 그림을 집을 곳: 아주 검은 안쪽 그늘(얼굴 구멍 아래 검은 조각)은 뺌
        self.alpha = np.ones_like(lum)   # 불투명(투명하게 하니 가슴 위 머리가 살색으로 비쳤음) — 가닥 머리가 결을 만듦
        rows = np.where(m.sum(1) > 3)[0]; self.top, self.bot = int(rows.min()), int(rows.max())
    def ext(self, y):   # 그 줄의 머리 바깥 끝 (왼, 오른)
        y = int(min(self.H - 1, max(0, y))); xs = np.where(self.mask[y])[0]
        return (int(xs.min()), int(xs.max())) if len(xs) > 2 else None
FR, SD, BK = View(CFG["앞"]), View(CFG["옆"]), View(CFG["뒤"])
log(f"앞 그림 {FR.W}x{FR.H} 머리 {FR.top}~{FR.bot}, 옆 {SD.top}~{SD.bot}, 뒤 {BK.top}~{BK.bot}")

# ---------- 사람 + 바탕머리 ----------
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
info = HumanService._create_default_human_info_dict(); info["phenotype"].update({"gender": 0.0, "weight": 0.45, "proportions": 0.6, "height": 0.5})
st = HumanService.get_default_deserialization_settings(); st["subdiv_levels"] = 0
HumanService.deserialize_from_dict(info, st)
mh = next(o for o in bpy.data.objects if o.type == "MESH" and o.name == "Human")
cache_dir = LocationService.get_user_cache("basemesh_xref")
if not os.path.exists(cache_dir):
    os.makedirs(cache_dir, exist_ok=True)
    MeshCrossRef(mh, after_modifiers=False, build_faces_by_group_reference=True, cache_dir=cache_dir, write_cache=True, read_cache=False)
before = set(bpy.data.objects)
HumanService.add_mhclo_asset(os.path.join(DATA, "hair", SRC, SRC + ".mhclo"), mh, asset_type="Hair", subdiv_levels=0)
src_hair = next(o for o in bpy.data.objects if o not in before and o.type == "MESH")
dg = bpy.context.evaluated_depsgraph_get()
bme = mh.evaluated_get(dg).to_mesh(); MW = mh.matrix_world
BODY = BVHTree.FromPolygons([MW @ v.co for v in bme.vertices], [tuple(p.vertices) for p in bme.polygons])
mh.evaluated_get(dg).to_mesh_clear()
me = bpy.data.meshes.new_from_object(src_hair.evaluated_get(dg)); me.transform(src_hair.matrix_world)
bpy.data.objects.remove(src_hair)
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
for lay in list(bm.loops.layers.uv): bm.loops.layers.uv.remove(lay)
P = [v.co.copy() for v in bm.verts]
ZT = max(p.z for p in P); ZB = max(min(p.z for p in P), 0)
log(f"바탕머리 {SRC}: 점 {len(P)}, 높이 {ZT:.3f}~{ZB:.3f}")

def slab(z, k=0, w=0.006):   # 높이 z 근처 바탕머리 점들의 축 k 범위
    vs = [p[k] for p in P if abs(p.z - z) < w]
    return (min(vs), max(vs)) if len(vs) > 3 else None

# ① 크기(그림 1픽셀 = S m): 정수리에서 '정수리깊이' 아래의 너비를 맞춤
DEP = CFG.get("정수리깊이", 0.08)
bw = slab(ZT - DEP); bwid = bw[1] - bw[0]
best = None
for S_ in np.linspace(0.0002, 0.003, 600):
    e = FR.ext(FR.top + DEP / S_)
    if not e: continue
    d_ = abs((e[1] - e[0]) * S_ - bwid)
    if best is None or d_ < best[0]: best = (d_, S_)
S = float(best[1])
if CFG.get("어깨줄"):   # 앞 그림에서 머리가 어깨에 닿는 줄(얼굴 구멍 아래 어두운 안쪽 머리가 시작하는 곳) — 머리 부피로 재면 작게 나왔음
    hit = BODY.ray_cast(V((0.13, 0.0, 2.0)), V((0, 0, -1)))
    zs = hit[0].z if hit[0] else ZT - 0.24
    S = (ZT - zs) / (CFG["어깨줄"] - FR.top)
    log(f"어깨 높이 {zs:.3f} 로 크기 맞춤")
S *= CFG.get("크기배율", 1.0)
e = FR.ext(FR.top + DEP / S); FCX = (e[0] + e[1]) / 2      # 앞 그림 가운데(정수리 아래)
e = BK.ext(BK.top + DEP / S); BCX = (e[0] + e[1]) / 2
es = SD.ext(SD.top + DEP / S); by_ = slab(ZT - DEP, 1)
SCX = (es[0] + es[1]) / 2 - ((by_[0] + by_[1]) / 2) / S    # 옆 그림에서 y=0 이 되는 픽셀
log(f"크기: 1픽셀 = {S * 1000:.3f}mm, 정수리 아래 {DEP}m 너비 {bwid:.3f}m")

def zrow(v_, z): return v_.top + (ZT - z) / S
# ② 길이
ZP = ZT - CFG.get("귀깊이", 0.13)                   # 이 위(머리통)는 그대로
ZBT = ZT - (max(FR.bot, BK.bot) - FR.top) * S        # 그림 머리 끝 높이
kz = (ZP - ZBT) / max(1e-3, ZP - ZB)
log(f"길이: 바탕 끝 {ZB:.3f} → 그림 끝 {ZBT:.3f} (늘림 {kz:.2f}배)")
for v in bm.verts:
    if v.co.z < ZP: v.co.z = ZP - (ZP - v.co.z) * kz
P = [v.co.copy() for v in bm.verts]
# ③ 너비(좌우 = 앞·뒤 그림 중 넓은 쪽) · 두께(앞뒤 = 옆 그림) — 높이 1cm 칸마다
def ramp(z): return max(0.0, min(1.0, (ZP + 0.04 - z) / 0.08))
cache = {}
keys = sorted({round(v.co.z / 0.01) for v in bm.verts})
for key in keys:
    if True:
        bx, by = slab(key * 0.01, 0, 0.008), slab(key * 0.01, 1, 0.008)
        ef, eb, es_ = FR.ext(zrow(FR, key * 0.01)), BK.ext(zrow(BK, key * 0.01)), SD.ext(zrow(SD, key * 0.01))
        tx = None
        if ef or eb:
            ws = [((e_[1] - e_[0]) * S) for e_ in (ef, eb) if e_]
            tx = max(ws) / 2
        ty = ((es_[0] - SCX) * S, (es_[1] - SCX) * S) if es_ else None
        cache[key] = (bx, by, tx, ty)
# 높이마다 배율을 구한 뒤 위아래 ±4cm 로 고르게 (칸마다 따로 쓰면 머리가 물결처럼 울었음)
FX, FY = {}, {}
for k in keys:
    bx, by, tx, ty = cache[k]
    if bx and tx: FX[k] = max(CFG.get("너비최소", 0.85), min(CFG.get("너비최대", 1.3), tx / max(abs(bx[0]), abs(bx[1]), 0.02)))
    if by and ty and by[1] - by[0] > 0.01: FY[k] = (by, ty)
def avg(D_, k, f):
    R_ = CFG.get("고르게칸", 4)   # 0 = 칸마다 따로(물결진 층 웨이브 — 사용자가 고른 허쉬컷 모양)
    xs = [f(D_[j]) for j in range(k - R_, k + R_ + 1) if j in D_]
    return sum(xs) / len(xs) if xs else None
for v in bm.verts:
    t = ramp(v.co.z)
    if t <= 0: continue
    k = round(v.co.z / 0.01)
    fx = avg(FX, k, lambda q: q)
    if fx: v.co.x *= 1 + (fx - 1) * t
    if FY:
        b0, b1 = avg(FY, k, lambda q: q[0][0]), avg(FY, k, lambda q: q[0][1])
        t0, t1 = avg(FY, k, lambda q: q[1][0]), avg(FY, k, lambda q: q[1][1])
        if b0 is not None and b1 - b0 > 0.01:
            y0 = t0 + (v.co.y - b0) / (b1 - b0) * (t1 - t0)
            L_ = CFG.get("두께한계", 0.03); y0 = v.co.y + max(-L_, min(L_, y0 - v.co.y))   # 앞뒤로는 3cm 까지만 (옆 그림의 앞머리·정수리 부피 때문에 크게 부풀었음)
            v.co.y += (y0 - v.co.y) * t * CFG.get("두께세기", 0.6)
# ④ 몸 밖으로
pushed = 0
for v in bm.verts:
    loc, nrm, _, dist = BODY.find_nearest(v.co)
    if loc is None: continue
    inside = (v.co - loc).dot(nrm) < 0
    if inside or dist < 0.004:
        v.co = loc + nrm * 0.004; pushed += 1
log(f"몸 밖으로 민 점 {pushed}개")
bm.normal_update()

# ⑤ 그림 입히기: 앞 | 옆 | 뒤 를 나란히 한 장 (RGBA)
def rgba(vw):   # 머리 밖(얼굴 구멍·배경)은 가장 가까운 머리 색으로 채움 — 면이 구멍을 걸쳐도 흰색이 안 나옴
    a_ = np.asarray(vw.img).astype(np.float32); k_ = vw.tex.copy(); a_[~k_] = 0
    for _ in range(600):   # 머리 색을 한 칸씩 바깥으로 번지게 (scipy 없이)
        if k_.all(): break
        s_ = np.zeros_like(a_); c_ = np.zeros(k_.shape, np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            s_ += np.roll(a_, (dy, dx), (0, 1)) * np.roll(k_, (dy, dx), (0, 1))[..., None]; c_ += np.roll(k_, (dy, dx), (0, 1))
        new_ = (~k_) & (c_ > 0); a_[new_] = s_[new_] / c_[new_][:, None]; k_ |= new_
    a_ = a_.astype(np.uint8)
    im = Image.fromarray(a_).convert("RGBA"); al = Image.fromarray((vw.alpha * 255).astype(np.uint8)); im.putalpha(al); return im
AW, AH = FR.W + SD.W + BK.W, max(FR.H, SD.H, BK.H)
ATL = Image.new("RGBA", (AW, AH), (0, 0, 0, 0))
for i, (vw, x0) in enumerate(((FR, 0), (SD, FR.W), (BK, FR.W + SD.W))): ATL.paste(rgba(vw), (x0, 0))
def snap(vw, x, y, cx):   # 그림의 머리 밖(얼굴 구멍·배경)이면 가까운 머리로
    xi, yi = int(min(vw.W - 1, max(0, x))), int(min(vw.H - 1, max(0, y)))
    if vw.tex[yi, xi]: return x, y
    row = np.where(vw.tex[yi])[0]
    if len(row): j = row[np.argmin(np.abs(row - xi))]; return float(j), y
    return x, y
uvl = bm.loops.layers.uv.new("UVMap")
def proj(vw, p):
    if vw is SD: x = SCX + p.y / S
    elif vw is FR: x = FCX + p.x / S
    else: x = BCX - p.x / S
    return x, zrow(vw, p.z)
for f in bm.faces:
    n = f.normal
    if abs(n.x) > 0.75: vw, x0 = SD, FR.W        # 옆 (오른쪽이 뒤)
    elif n.y <= 0: vw, x0 = FR, 0
    else: vw, x0 = BK, FR.W + SD.W
    # 면 단위로 옮김: 점마다 따로 가까운 머리로 옮기면, 얼굴 구멍 양쪽에 걸친 면이 그 사이 흰 배경을 칠했음
    cx_, cy_ = proj(vw, f.calc_center_median()); sx_, sy_ = snap(vw, cx_, cy_, None); dx_ = sx_ - cx_
    for lp in f.loops:
        x, y = proj(vw, lp.vert.co); x += dx_
        lp[uvl].uv = ((x0 + min(vw.W - 1, max(0, x))) / AW, 1 - min(vw.H - 1, max(0, y)) / AH)
if os.environ.get("HAIRDBG"):
    import collections; cnt = collections.Counter()
    AA = np.asarray(ATL.convert("L"))
    for f in bm.faces:
        c_ = f.calc_center_median()
        if 1.1 < c_.z < 1.3 and c_.y < -0.04:
            u, vv = f.loops[0][uvl].uv; lum_ = AA[int((1 - vv) * AH) - 1, int(u * AW) - 1]
            vwn = "side" if abs(f.normal.x) > 0.75 else ("front" if f.normal.y <= 0 else "back")
            cnt[(vwn, lum_ > 150)] += 1
            if cnt[(vwn, lum_ > 150)] < 3: print("DBG", vwn, tuple(round(x, 3) for x in c_), tuple(round(x, 2) for x in f.normal), round(u * AW), round((1 - vv) * AH), lum_)
    print("DBG", cnt)
bm.to_mesh(me); bm.free()
ob = bpy.data.objects.new(NAME, me); bpy.context.scene.collection.objects.link(ob)

# ---------- MakeHuman 머리로 저장 ----------
ob.scale = mh.scale
vg = ob.vertex_groups.new(name="body"); vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
if any(len(p_.vertices) != len(ob.data.polygons[0].vertices) for p_ in ob.data.polygons):
    bm2 = bmesh.new(); bm2.from_mesh(ob.data); bmesh.ops.triangulate(bm2, faces=bm2.faces[:]); bm2.to_mesh(ob.data); bm2.free()
rep = ClothesService.mesh_is_valid_as_clothes(ob, mh)
if not rep["all_checks_ok"]: log("검사 실패", rep); sys.exit(1)
props = {"name": NAME, "description": f"{NAME} (youtubeshot, 바탕 {SRC})", "author": "youtubeshot", "license": "AGPL3", "uuid": str(uuid.uuid4())}
mc = ClothesService.create_mhclo_from_clothes_matching(mh, ob, properties_dict=props)
d = os.path.join(OUT, NAME); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
path = os.path.join(d, NAME + ".mhclo")
mc.write_mhclo(path, also_export_mhmat=False, also_export_obj=True, reference_scale=ClothesService.get_reference_scale(mh))
buf = io.BytesIO(); ATL.save(buf, "PNG"); tn = f"{NAME}_diffuse_{hashlib.md5(buf.getvalue()).hexdigest()[:6]}.png"
open(os.path.join(d, tn), "wb").write(buf.getvalue())
txt = open(path, encoding="utf8").read().replace("\nverts 0\n", f"\nmaterial {NAME}.mhmat\n\nverts 0\n", 1)
open(path, "w", encoding="utf8").write(txt)
with open(os.path.join(d, NAME + ".mhmat"), "w", encoding="utf8") as f:
    f.write(f"# Material definition for {NAME}\n\nname {NAME}\nambientColor 1.0 1.0 1.0\ndiffuseColor 1.0 1.0 1.0\n"
            f"specularColor 0.2 0.2 0.2\nshininess 0.2\nopacity 1.0\ntranslucency 0.0\n\ntransparent True\nalphaToCoverage True\nbackfaceCull False\n\ndiffuseTexture {tn}\n")
log("저장", path, "점", len(ob.data.vertices))
