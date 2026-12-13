# -*- coding: utf-8 -*-
"""한복 머리 장신구 5가지 → MakeHuman(MPFB) 옷(.mhclo) (사용자 2026-12-13 '한복용 장신구인데 추가시켜줘', 그림 실사3D/옷그림/한복장신구/시트원본.png)
   족두리(jokduri)  : 앞·뒤 그림을 육각 기둥 둘레에 감쌈(위에서 본 모양이 육각, 앞이 평평한 면). 그림에서 빈 곳(배경)은 그물도 비움
                       → 구슬·술·댕기도 그림 모양 그대로. 윗면은 위에서 본 그림. 정수리 조금 앞에 얹음
   화관(hwagwan)    : 앞 그림을 둥근 띠(앞뒤로 조금 긴 타원)에 감쌈 — 뒤 반쪽은 앞 그림을 뒤집어 씀(뒤 그림 없음)
   첩지(cheopji)    : 그림 모양대로 오린 얇은 판(앞·뒤 두 겹), 정수리 앞 가르마 위에 새가 앞을 보고 섬
   떨잠(tteoljam)   : 오린 판 하나, 모델 오른쪽 귀 위 옆머리(사용자 2026-12-13 '한군데만'·위치 사진)
   뒤꽂이(dwikkoji) : 오린 판, 뒤에서 봐 쪽 오른쪽 위에 비스듬히(꽃 바깥 위, 핀은 쪽으로)
   크기(가로): 족두리 11cm · 화관 13cm · 첩지 5cm · 떨잠 5.5cm · 뒤꽂이 4cm (--크기 배율)
   준비(그림 자르기·가면, 처음 한 번 또는 시트를 바꾼 뒤): python3 실사3D/한복장신구_만들기.py 준비   (scipy 가 있는 파이썬)
   실행: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/한복장신구_만들기.py -- <결과 폴더> [--만들 jokduri,hwagwan,...]
   결과 <결과>/<이름>/ → MPFB data/clothes 에 복사해서 씀(편집기 등록은 편집기_머리옷추가.py --종류 옷)"""
import sys, os, math, uuid, shutil, hashlib, io
import numpy as np
from PIL import Image
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "옷그림", "한복장신구")
# 시트(2720×1530)에서 자를 자리
BOX = {"jf": (163, 292, 680, 857), "jb": (1421, 292, 1931, 857), "jt": (2047, 320, 2557, 816),
       "hw": (211, 1060, 626, 1410), "ch": (930, 1050, 1160, 1410), "tt": (1505, 1050, 1835, 1415), "dw": (2185, 1055, 2420, 1410)}

def prepare():
    """자른 그림 + 물건 자리(가면). 배경·눈금선은 빼고, 가장자리 바깥은 물건 색으로 메움(가장자리에 흰 테가 안 생기게)"""
    from scipy import ndimage as nd
    sheet = Image.open(os.path.join(DIR, "시트원본.png")).convert("RGB")
    for key, box in BOX.items():
        arr = np.array(sheet.crop(box)).astype(int)
        bg = np.median(np.concatenate([arr[:6].reshape(-1, 3), arr[-6:].reshape(-1, 3), arr[:, :6].reshape(-1, 3), arr[:, -6:].reshape(-1, 3)]), 0)
        m = np.abs(arr - bg).sum(-1) > 45
        m = nd.binary_opening(m, np.ones((3, 3)))
        lab, n = nd.label(m); sz = nd.sum(m, lab, range(1, n + 1))
        m = np.isin(lab, [i + 1 for i, s_ in enumerate(sz) if s_ > max(60, 0.002 * m.size)])
        holes = nd.binary_fill_holes(m) & ~m; hl, hn = nd.label(holes)   # 작은 구멍(구슬 사이 틈)은 메움
        if hn: hs = nd.sum(holes, hl, range(1, hn + 1)); m |= np.isin(hl, [i + 1 for i, s_ in enumerate(hs) if s_ < 25])
        _, ind = nd.distance_transform_edt(~m, return_indices=True)
        Image.fromarray(arr[ind[0], ind[1]].astype(np.uint8)).save(os.path.join(DIR, f"{key}.png"))
        Image.fromarray((m * 255).astype(np.uint8)).save(os.path.join(DIR, f"{key}_가면.png"))
        print("준비", key, int(m.sum()))
if __name__ == "__main__" and "준비" in sys.argv: prepare(); sys.exit(0)

import bpy, bmesh
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import addon_utils
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.clothesservice import ClothesService
from bl_ext.user_default.mpfb.services.locationservice import LocationService
from bl_ext.user_default.mpfb.entities.meshcrossref import MeshCrossRef

a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
OUT = os.path.abspath(a[0]); os.makedirs(OUT, exist_ok=True)
MAKE = opt("--만들", "jokduri,hwagwan,cheopji,tteoljam,dwikkoji").split(",")
K = float(opt("--크기", "1.0"))
def log(*x): print("[장신구]", *x, flush=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
info = HumanService._create_default_human_info_dict(); info["phenotype"].update({"gender": 0.0, "height": 0.5})
st = HumanService.get_default_deserialization_settings(); st["subdiv_levels"] = 0
HumanService.deserialize_from_dict(info, st)
mh = next(o for o in bpy.data.objects if o.type == "MESH" and o.name == "Human")
cache_dir = LocationService.get_user_cache("basemesh_xref")
if not os.path.exists(cache_dir):
    os.makedirs(cache_dir, exist_ok=True)
    MeshCrossRef(mh, after_modifiers=False, build_faces_by_group_reference=True, cache_dir=cache_dir, write_cache=True, read_cache=False)
dg = bpy.context.evaluated_depsgraph_get()
bme = mh.evaluated_get(dg).to_mesh(); MW = mh.matrix_world
BODY = BVHTree.FromPolygons([MW @ v.co for v in bme.vertices], [tuple(p.vertices) for p in bme.polygons])
gb = mh.vertex_groups["body"].index
BV = [MW @ v.co for v in mh.data.vertices if any(g.group == gb for g in v.groups)]
_top = max(p.z for p in BV); HV = [p for p in BV if p.z > _top - 0.12]   # 머리(정수리에서 12cm 안)
mh.evaluated_get(dg).to_mesh_clear()
HLO = V([min(p[k] for p in HV) for k in range(3)]); HHI = V([max(p[k] for p in HV) for k in range(3)])
# 정수리: 'body' 무리 점에는 머리 속 보조 그물이 섞여 꼭대기가 10cm 높게 잡혔음 → 위에서 아래로 쏘아 맞은 머리 겉면으로 잼
_hits = []
for yy in np.linspace(HLO.y, HHI.y, 60):
    h_ = BODY.ray_cast(V((0, yy, HHI.z + 0.3)), V((0, 0, -1)))
    if h_[0] is not None: _hits.append(h_[0])
_t = max(_hits, key=lambda q: q.z); HTOP, TOPY = _t.z, _t.y
_fy = BODY.ray_cast(V((0, -0.5, HTOP - 0.08)), V((0, 1, 0)))[0]; _by = BODY.ray_cast(V((0, 0.5, HTOP - 0.08)), V((0, -1, 0)))[0]
HC = V((0, (_fy.y + _by.y) / 2 if _fy and _by else TOPY, HTOP - 0.09))   # 머리 가운데(정수리에서 9cm 아래, 이마와 뒤통수 사이)
log(f"머리 꼭대기 z {HTOP:.3f}, 가운데 {tuple(round(x, 3) for x in HC)}, 너비 {HHI.x - HLO.x:.3f} 깊이 {HHI.y - HLO.y:.3f}, 꼭대기 y {TOPY:.3f}")

def to_clothes(ob, name, tex_img):
    ob.scale = mh.scale
    vg = ob.vertex_groups.new(name="body"); vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
    rep = ClothesService.mesh_is_valid_as_clothes(ob, mh)
    if not rep["all_checks_ok"]: log(name, "검사 실패", rep); sys.exit(1)
    props = {"name": name, "description": f"{name} (youtubeshot, 한복 장신구)", "author": "youtubeshot", "license": "CC0", "uuid": str(uuid.uuid4())}
    mc = ClothesService.create_mhclo_from_clothes_matching(mh, ob, properties_dict=props)
    d = os.path.join(OUT, name); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    path = os.path.join(d, name + ".mhclo")
    mc.write_mhclo(path, also_export_mhmat=False, also_export_obj=True, reference_scale=ClothesService.get_reference_scale(mh))
    buf = io.BytesIO(); tex_img.save(buf, "PNG"); tn = f"{name}_diffuse_{hashlib.md5(buf.getvalue()).hexdigest()[:6]}.png"
    open(os.path.join(d, tn), "wb").write(buf.getvalue())
    txt = open(path, encoding="utf8").read().replace("\nverts 0\n", f"\nmaterial {name}.mhmat\n\nverts 0\n", 1)
    open(path, "w", encoding="utf8").write(txt)
    with open(os.path.join(d, name + ".mhmat"), "w", encoding="utf8") as f:
        f.write(f"# Material definition for {name}\n\nname {name}\nambientColor 1.0 1.0 1.0\ndiffuseColor 1.0 1.0 1.0\n"
                f"specularColor 0.35 0.35 0.35\nshininess 0.5\nopacity 1.0\ntranslucency 0.0\n\nbackfaceCull False\n\ndiffuseTexture {tn}\n")
    log(name, "저장", path, "점", len(ob.data.vertices), "면", len(ob.data.polygons))

def cut(key):
    return Image.open(os.path.join(DIR, f"{key}.png")).convert("RGB"), np.array(Image.open(os.path.join(DIR, f"{key}_가면.png"))) > 128

class Atlas:
    def __init__(self, parts):   # parts: [(그림, 가면)] → 가로로 이어 붙임
        self.ofs = []; x = 0
        for im, _ in parts: self.ofs.append(x); x += im.width
        H = max(im.height for im, _ in parts); self.img = Image.new("RGB", (x, H))
        for (im, _), o in zip(parts, self.ofs): self.img.paste(im, (o, 0))
        self.W, self.H = self.img.size
    def uv(self, k, u, v): return ((self.ofs[k] + min(max(u, 0.5), self.W)) / self.W, 1 - min(max(v, 0.5), self.H - 0.5) / self.H)

def grid(bm, uvl, mask, cell, pos, uv, outward):
    """가면 칸마다 네모 면. pos(u,v)→세상 좌표, uv(u,v)→(U,V), outward(중심 좌표)→바깥 방향(면 방향을 맞춤)"""
    H, W = mask.shape; nI, nJ = W // cell, H // cell
    on = np.zeros((nJ, nI), bool)
    for j in range(nJ):
        for i in range(nI): on[j, i] = mask[j * cell:(j + 1) * cell, i * cell:(i + 1) * cell].mean() > 0.45
    vs = {}
    def vert(i, j):
        if (i, j) not in vs: vs[(i, j)] = bm.verts.new(pos(i * cell, j * cell))
        return vs[(i, j)]
    nf = 0
    for j in range(nJ):
        for i in range(nI):
            if not on[j, i]: continue
            cs = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            vv = [vert(*c) for c in cs]
            if len({v.index if v.index >= 0 else id(v) for v in vv}) < 4 or len({tuple(round(x, 7) for x in v.co) for v in vv}) < 4: continue
            try: f = bm.faces.new(vv)
            except ValueError: continue
            for l, c in zip(f.loops, cs): l[uvl].uv = uv(c[0] * cell, c[1] * cell)
            if f.normal.dot(outward(f.calc_center_median())) < 0: f.normal_flip()
            nf += 1
    return nf

def finish(bm, name, atlas):
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-6)
    bad = [f for f in bm.faces if len(f.verts) != 4]
    if bad: bmesh.ops.delete(bm, geom=bad, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")   # 면에 안 붙은 점(옷 검사에서 떨어짐)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    to_clothes(ob, name, atlas.img)

def rows_hw(mask, cx):
    """줄마다 가운데에서 이어진 반폭(픽셀, 3칸 틈까지 이어 봄)"""
    out = np.zeros(mask.shape[0])
    for v in range(mask.shape[0]):
        row = mask[v]; c = int(cx)
        if not row[max(0, c - 3):c + 4].any(): continue
        def run(step):
            x, gap, last = c, 0, c
            while 0 <= x < len(row) and gap <= 3:
                if row[x]: last, gap = x, 0
                else: gap += 1
                x += step
            return abs(last - c)
        out[v] = (run(1) + run(-1)) / 2
    return out

def sm(x, k=4): return np.convolve(np.pad(x, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), mode="valid")

# ---------- 족두리 ----------
if "jokduri" in MAKE:
    (fi, fm), (bi, bmk), (ti, tm) = cut("jf"), cut("jb"), cut("jt")
    at = Atlas([(fi, fm), (bi, bmk), (ti, tm)])
    def frame(m):
        xs = np.where(m.any(0))[0]; cx = (xs.min() + xs.max()) / 2
        hw = rows_hw(m, cx); mx = hw.max()
        top = int(np.argmax(hw > 0.55 * mx)); rim = int(len(hw) - 1 - np.argmax(hw[::-1] > 0.75 * mx))
        return cx, hw, mx, top, rim
    fcx, fhw, fmx, ftop, frim = frame(fm); bcx, bhw, bmx, btop, brim = frame(bmk)
    S = 0.11 * K / (2 * fmx)                  # 그림 1픽셀 = m
    _body = fhw[ftop:frim + 1].copy()
    for _ in range(3): _body = sm(_body, 18)   # 구슬 때문에 줄마다 폭이 들쭉날쭉해 층층이 주름져 보였음 → 크게 고름
    R_ = np.concatenate([np.full(ftop, _body[0]), _body, np.full(len(fhw) - frim - 1, _body[-1])])
    ZB = HTOP - 0.004; CY = TOPY - 0.012       # 아래 테두리 높이(정수리 머리카락 위), 앞뒤 자리(정수리 조금 앞)
    def hexy(x, R):                           # 앞이 평평한 육각(꼭짓점이 좌우) — 앞쪽 면까지 거리
        ax = min(abs(x), R)
        return 0.866 * R if ax <= R / 2 else (R - ax) * 1.732
    def mk_pos(cx, top, rim, sgn):            # sgn -1 = 앞(-y), +1 = 뒤
        def pos(u, v):
            vf = v - rim + frim                # 뒤 그림 줄을 앞 그림 줄에 맞춤
            x = (u - cx) * S * (1 if sgn < 0 else -1); z = ZB + (frim - vf) * S
            if vf < ftop - 2:                  # 꼭대기 구슬·장식은 가운데 판
                return V((x, CY + sgn * 0.0015, z))
            R = R_[int(min(len(R_) - 1, max(0, vf)))] * S
            return V((max(-R, min(R, x)), CY + sgn * hexy(x, R), z))
        return pos
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    out_ = lambda c: V((c.x, c.y - CY, 0)) if abs(c.y - CY) > 0.003 else V((0, -1, 0))
    n1 = grid(bm, uvl, fm, 5, mk_pos(fcx, ftop, frim, -1), lambda u, v: at.uv(0, u, v), out_)
    n2 = grid(bm, uvl, bmk, 5, mk_pos(bcx, btop, brim, +1), lambda u, v: at.uv(1, u, v), lambda c: V((c.x, c.y - CY, 0)) if abs(c.y - CY) > 0.003 else V((0, 1, 0)))
    # 윗면(위에서 본 그림): 꼭대기 테두리 높이의 육각 — 네모 3개
    Rt = R_[ftop] * S; zt = ZB + (frim - ftop) * S
    txs = np.where(tm.any(0))[0]; tys = np.where(tm.any(1))[0]; tcx, tcy = (txs.min() + txs.max()) / 2, (tys.min() + tys.max()) / 2
    tS = (fmx * S) / ((txs.max() - txs.min()) / 2)            # 위 그림 1픽셀 = m (가장 넓은 곳 기준)
    P = [V((Rt * math.cos(math.radians(60 * k)), CY + Rt * math.sin(math.radians(60 * k)), zt)) for k in range(6)]
    C0 = V((0, CY, zt - 0.006))
    def tuv(p): return at.uv(2, tcx + p.x / tS, tcy + (p.y - CY) / tS)   # 위 그림 아래쪽 = 앞(-y)
    for q in ((0, 1, 2), (2, 3, 4), (4, 5, 0)):
        vv = [bm.verts.new(C0)] + [bm.verts.new(P[k]) for k in q]
        f = bm.faces.new(vv)
        for l in f.loops: l[uvl].uv = tuv(l.vert.co)
        if f.normal.z < 0: f.normal_flip()
    log(f"족두리: 가로 {2 * fmx * S * 100:.1f}cm, 몸통 높이 {(frim - ftop) * S * 100:.1f}cm, 앞 면 {n1}, 뒤 면 {n2}")
    finish(bm, "jokduri", at)

# ---------- 화관 ----------
if "hwagwan" in MAKE:
    hi, hm = cut("hw"); at = Atlas([(hi, hm)])
    xs = np.where(hm.any(0))[0]; cx = (xs.min() + xs.max()) / 2
    hw = rows_hw(hm, cx); mx = hw.max(); band = int(len(hw) - 1 - np.argmax(hw[::-1] > 0.8 * mx))   # 띠 아래 끝
    half = float(np.median(hw[max(0, band - 50):band]))   # 띠 반폭 — 옆으로 튀어나온 나비 장식까지 재면 원통 옆이 비었음
    R = 0.065 * K; S = R / half; RY = R * 1.15
    ZB = HTOP - 0.022; CY = TOPY + 0.005
    _th = np.linspace(-math.pi / 2, math.pi / 2, 721); _t = 0.55 * np.sin(_th) + 0.45 * _th / (math.pi / 2)   # 그림 가로 → 둘레 각도: 정사영(sin)과 고른 펼침을 섞음 — 옆면 무늬가 덜 늘어남
    def hpos(sgn):
        def pos(u, v):
            t = max(-1.0, min(1.0, (u - cx) / half)) * (1 if sgn < 0 else -1); th = float(np.interp(t, _t, _th))
            return V((R * math.sin(th), CY + sgn * RY * math.cos(th), ZB + (band - v) * S))
        return pos
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    out_ = lambda c: V((c.x, (c.y - CY) / 1.3, 0))
    n1 = grid(bm, uvl, hm, 4, hpos(-1), lambda u, v: at.uv(0, u, v), out_)
    n2 = grid(bm, uvl, hm, 4, hpos(+1), lambda u, v: at.uv(0, u, v), out_)
    log(f"화관: 지름 {2 * R * 100:.1f}cm, 높이 {(band - np.where(hm.any(1))[0].min()) * S * 100:.1f}cm, 면 {n1 + n2}")
    finish(bm, "hwagwan", at)

# ---------- 오린 판(첩지·떨잠·뒤꽂이) ----------
def surf(dirv, lift):
    """머리 가운데에서 dirv 방향으로 머리 겉면을 찾아 lift 만큼 띄운 자리와 바깥 방향"""
    d = dirv.normalized(); hit = BODY.ray_cast(HC + d * 0.3, -d)
    p, n = (hit[0], hit[1]) if hit[0] is not None else (HC + d * 0.09, d)
    if n.dot(d) < 0: n = -n
    return p + n * lift, n
def card(bm, uvl, img_mask, at, k, width, ctr, n, up_hint, thick=0.0016, anchor=0.5, cell=3):
    """그림 모양 판 두 겹. 그림 위쪽 = up_hint(겉면 방향으로 눕힘), anchor = 그림 세로 몇 분의 몇이 ctr 에 오나"""
    im, m = img_mask; xs = np.where(m.any(0))[0]; ys = np.where(m.any(1))[0]
    cx = (xs.min() + xs.max()) / 2; cyy = ys.min() + (ys.max() - ys.min()) * anchor; S = width / (xs.max() - xs.min())
    u_ = (up_hint - n * up_hint.dot(n)).normalized(); r_ = u_.cross(n).normalized()
    nf = 0
    for side, off in ((1, 0.0), (-1, -thick)):
        def pos(u, v): return ctr + n * off + r_ * ((u - cx) * S) + u_ * ((cyy - v) * S)
        nf += grid(bm, uvl, m, cell, pos, lambda u, v: at.uv(k, u, v), lambda c: n * side)
    return S * (ys.max() - ys.min())

if "cheopji" in MAKE:   # 위치: 사용자 사진(2026-12-13 '장신구 위치') — 정수리 앞 가르마 위에 새가 앞을 보고 똑바로 섬
    cm_ = cut("ch"); at = Atlas([cm_]); bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    p, _n = surf(V((0, -0.3, 1)), 0.01)
    h = card(bm, uvl, cm_, at, 0, 0.05 * K, p, V((0, -1, 0.1)).normalized(), V((0, 0, 1)), anchor=0.8)
    log(f"첩지: 가로 5cm 세로 {h * 100:.1f}cm, 자리 {tuple(round(x, 3) for x in p)}")
    finish(bm, "cheopji", at)
if "tteoljam" in MAKE:   # 모델 오른쪽(-x) 귀 위 옆머리, 옆·조금 앞을 봄 (사진) — 하나만(사용자 '한군데만')
    tm_ = cut("tt"); at = Atlas([tm_]); bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    p, _n = surf(V((-0.85, -0.2, 0.5)), 0.014)
    h = card(bm, uvl, tm_, at, 0, 0.055 * K, p, V((-0.85, -0.5, 0.12)).normalized(), V((0, 0, 1)), anchor=0.55, cell=3)
    log(f"떨잠(오른쪽 귀 위 하나): 가로 5.5cm 세로 {h * 100:.1f}cm, 자리 {tuple(round(x, 3) for x in p)}")
    finish(bm, "tteoljam", at)
if "dwikkoji" in MAKE:   # 뒤통수, 뒤에서 봐 쪽 오른쪽 위(모델 오른쪽 -x)에 비스듬히 — 꽃은 바깥 위, 핀은 쪽 가운데로 (사진)
    wm_ = cut("dw"); at = Atlas([wm_]); bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    p, n = surf(V((-0.4, 0.9, -0.12)), 0.016)
    h = card(bm, uvl, wm_, at, 0, 0.04 * K, p, n, V((-0.65, 0, 0.76)), anchor=0.3)
    log(f"뒤꽂이: 가로 4cm 세로 {h * 100:.1f}cm, 자리 {tuple(round(x, 3) for x in p)}")
    finish(bm, "dwikkoji", at)
log("끝", OUT)
