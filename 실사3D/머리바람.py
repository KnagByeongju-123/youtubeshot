"""MPFB 인물의 머리를 긴 생머리로 바꾸고 바람에 날리는 모양으로 굽힌 뒤 5방향(앞·반측면·왼옆·오른옆·뒤) 상반신 사진
   (사용자 2026-12-10 '모델 7의 머리스타일을 바람에 날리는 스타일로하되 이미지기준으로 다듬어줘' — 기준 그림: 단정한 긴 생머리, 짙은 갈색, 옆 가르마, 끝단 층)
   → '기존 머리스타일을 제거하고 한올씩 바람에 날리게': 판 머리를 지우고 가닥 머리(긴머리.py)를 심어 blow() 로 날림
   사용(저장소 맨 위에서): BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/머리바람.py -- <원본.blend> <결과폴더> <이름>
      [--바람 0.13,0.10,0 (머리끝이 밀리는 m: +X 인물 왼쪽, +Y 뒤, 0,0,0 이면 바람 없음)] [--들림 0.30] [--펄럭 0.35] [--가닥 22000] [--부위 전체|왼쪽|오른쪽|뒤] [--가르마 0.018] [--뒤길이 0.285] [--옆길이 0.265] [--웨이브 0.012 (약한 펌)] [--볼륨 0.022] [--뷰 0,2,4]
      [--머리선 0.030] [--설정 '{"멜라닌":0.8}'] [--저장 <결과.blend>] [--샘플 48]
      사진 스타일(사용자 2026-12-11 '시스루 앞머리 + 레이어드 컷 사진 스타일로 1번 샘플'):
      [--앞머리 0.45 (시스루 앞머리: 이마 앞 뿌리 중 이만큼만 앞으로 빗어 눈썹 높이에서 끝냄, 0 = 없음)] [--앞머리끝 0.0 (눈썹 기준 m, + 위)]
      [--앞머리틈 0.1 (가운데 갈라짐)] [--앞머리흩음 0.006 (끝 길이 흩어짐 m)] [--앞머리굵기 1.0 (앞머리 가닥 굵기 배율)]
      [--옆얼굴 0.5 (관자놀이 앞 뿌리 중 이만큼을 귀 앞으로 내려 볼·턱선을 감쌈)] [--층 0.04 (머리끝 길이 층 간격 m)] [--끝뻗침 0.0 (머리끝 바깥으로 뻗음 m)] [--어깨폭 0.15 (어깨 아래 머리 옆 한계 m)]"""
import bpy, sys, os, math, numpy as np, mathutils
a = sys.argv[sys.argv.index("--") + 1:]
src, outdir, name = a[0], a[1], a[2]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
import addon_utils; addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
RES = os.environ['BLENDER_USER_RESOURCES']; DATA = RES + "/extensions/.user/user_default/mpfb/data"
bpy.ops.wm.open_mainfile(filepath=src); sc = bpy.context.scene
b = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith(".body"))
if opt("--입다물기"):    # 쉬는 얼굴에서 입술 사이로 이가 보임 → ARKit 얼굴 움직임(CC0)으로 입술을 닫아 쉬는 얼굴 자체에 굳힘 (사용자 2026-12-10 '입은 다물게')
    from bl_ext.user_default.mpfb.services.faceservice import FaceService
    _kb0 = {k.name for k in b.data.shape_keys.key_blocks} if b.data.shape_keys else set()
    FaceService.load_targets(b, load_microsoft_visemes=False, load_arkit_faceunits=True)
    _w = {kv.split("=")[0]: float(kv.split("=")[1]) for kv in opt("--입다물기").split(",")}
    _kb = b.data.shape_keys.key_blocks; _bs = _kb[0]; _n = len(b.data.vertices)
    _base = np.empty(_n * 3, np.float32); _bs.data.foreach_get("co", _base); _d = np.zeros_like(_base)
    for k_, w_ in _w.items():
        _c = np.empty_like(_base); _kb[k_].data.foreach_get("co", _c); _d += w_ * (_c - _base)
    for k in list(_kb):          # 모든 키를 같이 옮겨야 이미 있는 모양 키(얼굴형) 결과에 더해짐
        _c = np.empty_like(_base); k.data.foreach_get("co", _c); k.data.foreach_set("co", _c + _d)
    for k in [k for k in _kb if k.name not in _kb0]: b.shape_key_remove(k)
    print("입 다물기 굳힘:", _w, "최대 이동 mm", round(float(np.abs(_d).max()) * 1000, 2))
HAIRS = ("bob", "long0", "ponytail", "braid", "short0", "afro", "hair")
def is_hair(o): return any(isinstance(o[k], str) and o[k].lower() == "hair" for k in o.keys()) or any(h in o.name.lower() for h in HAIRS)
for o in [o for o in bpy.data.objects if o.type == "MESH" and is_hair(o)]: print("머리 지움:", o.name); bpy.data.objects.remove(o)
bpy.context.view_layer.update()
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
import json
from mathutils import Vector
# ── 가닥 머리(한 올씩): 긴머리.py 를 MPFB 인물에 씀 — 몸+옷을 합친 '충돌용' 메시(머리 면은 *_head 재질)를 만들어 넘김 ──
dg = bpy.context.evaluated_depsgraph_get(); VV, FF, MI = [], [], []
SKIP = ("teeth", "tongue", "eye", "bootie", "shoe", "flat", "eyebrow", "eyelash")
for o in [o for o in bpy.data.objects if o.type == "MESH" and not any(k in o.name.lower() for k in SKIP)]:
    ev = o.evaluated_get(dg); me = ev.to_mesh(); n0 = len(VV)
    VV += [tuple(o.matrix_world @ v.co) for v in me.vertices]; FF += [tuple(i + n0 for i in p.vertices) for p in me.polygons]; MI += [o is b] * len(me.polygons); ev.to_mesh_clear()
VA = np.array(VV); zt_ = VA[:, 2].max(); Hb = zt_ - VA[:, 2].min()
cm = bpy.data.meshes.new("충돌"); cm.from_pydata(VV, [], FF); cm.update()
for nm in ("col", "col_head"): cm.materials.append(bpy.data.materials.new(nm))
for p, isb_ in zip(cm.polygons, MI): p.material_index = 1 if (isb_ and p.center.z > zt_ - 0.125 * Hb) else 0
col = bpy.data.objects.new("충돌", cm); sc.collection.objects.link(col); bpy.context.view_layer.update()
# 두피 덮개: 머리선 위·뒤통수 살을 머리 뿌리 색으로 (가닥 사이로 살색이 비치지 않게) — 몸 면을 1.5mm 밖으로 띄운 판
hd = VA[[i for p in cm.polygons if p.material_index == 1 for i in p.vertices]]; cyh = (hd[:, 1].min() + hd[:, 1].max()) / 2; ryh = (hd[:, 1].max() - hd[:, 1].min()) / 2
cap_f = []; EDGE = 0.014
def _lim(y): return zt_ - Hb * float(np.interp((y - cyh) / ryh, [-1, -0.45, 0.1, 1], [float(opt("--머리선", "0.030")), 0.036, 0.085, 0.118]))
for p in cm.polygons:
    if p.material_index != 1: continue
    if p.center.z > _lim(p.center.y) - EDGE: cap_f.append(p.index)   # 머리선보다 1.4cm 아래까지 넣고 가장자리는 서서히 투명하게(면 단위로 자르면 계단 모양 머리선이 귀 뒤로 넘긴 쪽에서 보였음)
used = sorted({i for f in cap_f for i in cm.polygons[f].vertices}); idx = {v: k for k, v in enumerate(used)}
cap = bpy.data.meshes.new("머리밑"); cap.from_pydata([tuple(Vector(VV[i]) + cm.vertices[i].normal * 0.0004) for i in used], [], [tuple(idx[i] for i in cm.polygons[f].vertices) for f in cap_f]); cap.update()
cmat = bpy.data.materials.new("머리밑"); cmat.use_nodes = True; bs = cmat.node_tree.nodes["Principled BSDF"]; bs.inputs["Base Color"].default_value = (0.035, 0.022, 0.016, 1); bs.inputs["Roughness"].default_value = 1.0; bs.inputs["Specular IOR Level"].default_value = 0.0
_at = cap.attributes.new("가장자리", "FLOAT", "POINT")
for k_, i_ in enumerate(used): _at.data[k_].value = float(np.clip((VV[i_][2] - (_lim(VV[i_][1]) - EDGE)) / EDGE, 0, 1))
_an = cmat.node_tree.nodes.new("ShaderNodeAttribute"); _an.attribute_name = "가장자리"; cmat.node_tree.links.new(_an.outputs["Fac"], bs.inputs["Alpha"])
try: cmat.surface_render_method = "DITHERED"
except Exception: pass
cap.materials.append(cmat); capo = bpy.data.objects.new("머리밑", cap); sc.collection.objects.link(capo)
for pg in cap.polygons: pg.use_smooth = True
capo.parent = arm; capo.parent_type = "BONE"; capo.parent_bone = "head"; bpy.context.view_layer.update(); capo.matrix_world = mathutils.Matrix.Identity(4)
cfg = {"멜라닌": 0.88, "붉은기": 0.5, "윤기": 0.2, "색편차": 0.18}
if opt("--설정"): cfg.update(json.loads(opt("--설정")))
_hp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "긴머리.py"); _hs = {"__file__": _hp}; exec(open(_hp, encoding="utf-8").read(), _hs)
# ── 가닥 심기(직접): 두피 덮개 면에 뿌리를 고르게 → 가르마에서 양옆·뒤로 빗겨 두피를 타고 흐르다 아래로 떨어짐, 몸·옷에 닿으면 밖으로 ──
#    (긴머리.py 의 타원체 방식은 MPFB 머리에서 이마 위 챙·뒤통수 빈 곳이 생겼음 → 실제 머리 면만 따라가게. 사용자 '조금씩 붙여가며': --부위 로 한 부분씩 심어 봄)
from mathutils.bvhtree import BVHTree
rng = np.random.default_rng(int(opt("--씨앗", "3")))
bvh = BVHTree.FromPolygons([Vector(v) for v in VV], FF)
N = int(opt("--가닥", "22000"))
_av = np.array([d_.value for d_ in cap.attributes['가장자리'].data])
tri_a = np.array([p.area * (_av[list(p.vertices)].mean() ** 4 + 1e-6) for p in cap.polygons]); pick = rng.choice(len(tri_a), N, p=tri_a / tri_a.sum())
CV = np.array([v.co for v in cap.vertices]); roots = np.zeros((N, 3))
for k, f in enumerate(pick):
    vs = cap.polygons[f].vertices; w_ = rng.dirichlet(np.ones(len(vs))); roots[k] = (CV[list(vs)] * w_[:, None]).sum(0)
cxh = (hd[:, 0].min() + hd[:, 0].max()) / 2; rxh = (hd[:, 0].max() - hd[:, 0].min()) / 2
PX = cxh + float(opt("--가르마", "0.018"))                          # 가르마 자리(+X = 인물 왼쪽), 기준 그림: 살짝 왼쪽 옆 가르마
sgn = np.where(roots[:, 0] >= PX, 1.0, -1.0)
PART = opt("--부위", "전체")                                        # 왼쪽·오른쪽·뒤·전체 (한 부분씩 심어 보기)
fyr = (roots[:, 1] - cyh) / ryh
keep = {"전체": np.ones(N, bool), "왼쪽": (sgn > 0) & (fyr < 0.55), "오른쪽": (sgn < 0) & (fyr < 0.55), "뒤": fyr >= 0.55}[PART]
roots, sgn, fyr = roots[keep], sgn[keep], fyr[keep]; N = len(roots)
BANG = float(opt("--앞머리", "0")); FRAME = float(opt("--옆얼굴", "0"))
_dx = (roots[:, 0] - (hd[:, 0].min() + hd[:, 0].max()) / 2) / ((hd[:, 0].max() - hd[:, 0].min()) / 2)
_u = rng.uniform(0, 1, N)
BGAP = float(opt("--앞머리틈", "0"))                                    # 가운데 갈라짐: 가르마 옆 이만큼(머리 반폭 비율)은 앞머리로 빗지 않음
_dp = (roots[:, 0] - PX) / ((hd[:, 0].max() - hd[:, 0].min()) / 2)       # 가르마에서 잰 거리(비대칭 가르마면 앞머리도 가르마에서 갈라짐)
bang = (fyr < -0.55) & (np.abs(_dx) < 0.55) & (np.abs(_dp) >= BGAP) & (_u < BANG)   # 시스루 앞머리: 이마 앞 가운데 뿌리 일부만(숱이 적어 이마가 비침)
frame = (fyr < -0.25) & (np.abs(_dx) >= 0.55) & (_u < FRAME) & ~bang       # 얼굴 감싸는 옆머리: 관자놀이 앞 뿌리
ZB, ZS = zt_ - Hb * float(opt("--뒤길이", "0.285")), zt_ - Hb * float(opt("--옆길이", "0.265"))   # 머리끝 높이(정수리에서 키의 몇 %) — 기준 그림: 가슴 위
LAY = float(opt("--층", "0.03"))
zend = np.where(fyr > 0.3, ZB, ZS) + rng.normal(0, 0.022, N) + rng.choice([0, 1, 2, 3], N, p=[0.45, 0.25, 0.18, 0.12]) * LAY   # 끝단 층(짧은 가닥 섞기, --층 = 층 간격)
lay = rng.uniform(0.001, 0.004, N); layb = rng.uniform(0.003, 0.016, N)       # 두피 위 층 / 몸 위 층
FV = float(opt("--앞볼륨", "0.016"))                                 # 앞머리 뿌리 띄움(사용자 2026-12-10 '앞머리가 너무 머리에 붙은것같음'): 이마 쪽 뿌리일수록 두피에서 떠서 넘어감
PRESS = float(opt("--뒤누름", "0"))                                  # 0~1: 뒤통수 아래 볼륨을 줄여 머리에 붙임 (정수리 높이(뒤볼륨)는 그대로)
BV = float(opt("--뒤볼륨", "0.022"))                                 # 뒤통수 볼륨(사용자 2026-12-10 '뒤통수가 좀더 높은게 나을듯'): 정수리 뒤~뒤통수 가닥을 두피에서 띄워 뒤통수가 높고 둥글게
VOL = float(opt("--볼륨", "0.022")); vol = rng.uniform(0.35, 1.0, N)
TUCK = opt("--귀뒤", "")                                             # 왼쪽|오른쪽|양쪽: 그쪽 옆머리를 귀 뒤로 넘김(사용자 2026-12-10 '왼쪽머리를 귀 뒤쪽으로 뒤넘긴 스타일')
TUCK_Y = float(opt("--귀뒤자리", "0.30")); tuck = ((sgn > 0) & (TUCK in ("왼쪽", "양쪽"))) | ((sgn < 0) & (TUCK in ("오른쪽", "양쪽")))
SHW = float(opt("--어깨폭", "0")); shw = rng.uniform(0.92, 1.0, N)          # 어깨 아래 머리가 머리 가운데에서 옆으로 벗어날 수 있는 한계(m, 0 = 없음) — 기본 A 자세의 팔 위에 얹히지 않게
SEG = 0.012; MAXS = 70; pts = np.zeros((N, MAXS, 3)); pts[:, 0] = roots; nlen = np.ones(N, int)
ear_z = zt_ - 0.075 * Hb; brow_z = zt_ - 0.060 * Hb; chin_z = zt_ - 0.125 * Hb
ez = ear_z + rng.uniform(-0.04, 0.02, N) - 0.045 * np.clip(fyr, 0, 1)                             # 가닥마다 두피에서 떨어지는 높이를 다르게(같은 높이에서 떨어져 층이 졌음)
zend[bang] = brow_z + float(opt("--앞머리끝", "0")) + 0.003 + np.abs(rng.normal(0, float(opt("--앞머리흩음", "0.006")), int(bang.sum())))   # 앞머리는 눈썹 바로 위에서 끝(들쭉날쭉, 눈썹선 아래로는 안 내려감)
zend[frame] = chin_z + rng.uniform(-0.07, 0.03, int(frame.sum()))                                   # 옆머리 층: 광대~턱~어깨 위
for k in range(N):
    p = Vector(roots[k]); loc, nrm, _, _ = bvh.find_nearest(p)
    front = max(0.0, -fyr[k])                                         # 앞쪽 뿌리일수록 뒤로 더 넘김(얼굴로 안 떨어지게)
    d = Vector((sgn[k] * 0.9 * max(0.0, 1 - 1.6 * max(fyr[k], 0)), 0.35 + 0.5 * front + 0.6 * max(fyr[k], 0), -0.25))
    if tuck[k]: d = Vector((sgn[k] * 0.4, 1.0, -0.2))                  # 귀 뒤로 넘기는 쪽: 옆보다 뒤로 빗음
    if bang[k]: d = Vector((0.35 * (1.0 if _dp[k] >= 0 else -1.0) * min(1.0, abs(_dp[k]) * 3), -1.0, -0.35))   # 앞머리: 앞으로 빗고 가르마에서 살짝 갈라짐
    if frame[k]: d = Vector((sgn[k] * 0.45, -0.35, -0.6))               # 옆머리: 귀 앞으로 내려옴
    d = (d - nrm * d.dot(nrm)).normalized()
    for j in range(1, MAXS):
        g = min(1.0, 0.10 + 0.045 * j)                                 # 갈수록 아래로
        d = (d * (1 - g * 0.35) + Vector((0, 0, -1)) * g * 0.35).normalized()
        p = p + d * SEG
        loc, nrm, _, dist = bvh.find_nearest(p, 0.08)
        if loc is not None:
            sd = (p - loc).dot(nrm)
            dep = min(1.0, max(0.0, (zt_ - p.z) / (zt_ - ez[k])))            # 0 정수리 … 1 귀 높이
            bw_ = PRESS * float(np.clip((p.y - cyh) / ryh + 0.3, 0, 1))        # 뒷머리 누름(사용자 2026-12-10 '뒷머리부 살짝 떠있는부분 눌러서붙여줘'): 뒤쪽일수록 볼륨을 줄임
            off = lay[k] + VOL * vol[k] * dep ** 1.6 * (1 - bw_) + FV * front * min(1.0, j / 3.0) * (0.5 + 0.5 * vol[k]) + BV * float(np.clip((p.y - cyh) / ryh + 0.15, 0, 1)) * math.sin(math.pi * dep) * min(1.0, j / 3.0)                           # 정수리는 붙고 귀 쪽으로 갈수록 서서히 떠서 볼륨(귀 높이에서 뚝 떨어져 턱이 졌음)
            if bang[k] and j >= 2:                                         # 앞머리: 이마 곡면을 따라 옆으로 미끄러지지 않고 이마 앞으로 곧게 떨어짐(관자놀이까지 가로로 뻗었음)
                d = (d * 0.3 + Vector((0, -0.12, -1)) * 0.7).normalized()
                if sd < lay[k] + 0.002: p = loc + nrm * (lay[k] + 0.002)
            elif p.z > ez[k] - PRESS * 0.05 * float(np.clip((p.y - cyh) / ryh, 0, 1)) and sd < 0.04:   # 누르면 뒤쪽은 목덜미 쪽까지 두피를 따라 내려감
                p = loc + nrm * off; d = (d - nrm * d.dot(nrm)).normalized()
            else:
                off = max(off * 0.6, layb[k]) if p.z > chin_z else layb[k]
                if sd < off: p = loc + nrm * off
                elif sd > off + 0.006: d = (d * 0.45 + Vector((0, 0, -1)) * 0.55).normalized()   # 허공에선 바로 아래로
        else: d = (d * 0.45 + Vector((0, 0, -1)) * 0.55).normalized()
        if p.y < cyh - 0.15 * ryh and brow_z > p.z > chin_z - 0.02 and abs(p.x - cxh) < rxh * 0.97 and not bang[k]:      # 얼굴 앞으로 흘러온 가닥은 볼 옆으로 비킴 (앞머리는 빼고 — 눈썹 아래로 조금 내려간 앞머리 끝이 관자놀이까지 가로로 옮겨졌음)
            p.x = cxh + (1.0 if p.x >= cxh else -1.0) * rxh * 0.97
        if p.z < brow_z and p.y < cyh - 0.30 * ryh and not (bang[k] or frame[k]): p.y = cyh - 0.30 * ryh      # 관자놀이 앞(얼굴 쪽)으로는 안 넘어옴 — 옆에서 보면 얼굴 앞에 실처럼 걸렸음 (앞머리·옆머리는 빼고)
        if tuck[k] and p.z < brow_z + 0.02 and p.y < cyh + TUCK_Y * ryh: p.y = cyh + TUCK_Y * ryh   # 귀 앞으로 내려오지 않고 귀 뒤로
        if SHW > 0 and p.z < chin_z and abs(p.x - cxh) > SHW * shw[k]: p.x = cxh + math.copysign(SHW * shw[k], p.x - cxh)   # 팔 경사로 흘러내리지 않게(촬영 자세에서 팔을 내리면 허공에 가시처럼 떴음)
        pts[k, j] = p; nlen[k] = j + 1
        if p.z < zend[k]: break
NP = 40; out = np.zeros((N, NP, 3))
for k in range(N):                                                    # 가닥마다 24점으로 다시 나눔
    q = pts[k, :nlen[k]]; u = np.linspace(0, nlen[k] - 1, NP); i_ = np.minimum(u.astype(int), nlen[k] - 2); f_ = (u - i_)[:, None]
    out[k] = q[i_] * (1 - f_) + q[i_ + 1] * f_
for _ in range(5): out[:, 1:-1] = out[:, 1:-1] * 0.5 + (out[:, :-2] + out[:, 2:]) * 0.25
for k in range(N):                                                    # 다듬은 뒤 머리·몸 속으로 들어간 점을 다시 밖으로 (곡선을 펴면 두피 속을 가로질러 머리가 안 보였음)
    for j in range(1, NP):
        p = Vector(out[k, j]); loc, nrm, _, dist = bvh.find_nearest(p, 0.05)
        if loc is not None and (p - loc).dot(nrm) < lay[k]: out[k, j] = loc + nrm * (lay[k] + (0.5 * VOL * vol[k] * min(1.0, max(0.0, (zt_ - p.z) / (zt_ - ear_z))) ** 1.6 if p.z > ear_z else 0.0))
wt = np.linspace(0, 1, NP)[None, :, None] ** 1.5; out += rng.normal(0, float(opt("--잔털", "0.004")), (N, 1, 3)) * wt      # 끝으로 갈수록 가닥마다 살짝 흩어짐
FLICK = float(opt("--끝뻗침", "0"))                                    # 머리끝을 바깥(머리 가운데 축에서 먼 쪽)으로 살짝 뻗침 — 앞머리는 빼고
if FLICK > 0:
    tt_ = np.clip((np.linspace(0, 1, NP) - 0.78) / 0.22, 0, 1)[None, :] ** 2
    rd = out[:, -1, :2] - np.array([cxh, cyh]); rd /= np.linalg.norm(rd, axis=1, keepdims=True) + 1e-9
    fl = FLICK * rng.uniform(0.4, 1.0, (N, 1)) * (~bang)[:, None] * (out[:, -1, 2] < chin_z)[:, None]
    out[..., 0] += rd[:, None, 0] * fl * tt_; out[..., 1] += rd[:, None, 1] * fl * tt_; out[..., 2] += 0.4 * fl * tt_
WAVE = float(opt("--웨이브", "0"))                                    # 약한 펌(사용자 2026-12-10 '머리는 약한 펌'): 귀 아래부터 끝으로 갈수록 굵은 물결, 이웃 가닥은 같은 결로(다발)
if WAVE > 0:
    cell = np.floor(out[:, 0, 0] / 0.02).astype(int) * 131 + np.floor(out[:, 0, 1] / 0.02).astype(int) * 17 + np.floor(out[:, 0, 2] / 0.02).astype(int)
    _, ci = np.unique(cell, return_inverse=True); cph = rng.uniform(0, 6.28, ci.max() + 1)[ci] + rng.normal(0, 0.35, N)
    tt = np.linspace(0, 1, NP)[None, :]; zz = out[..., 2]
    amp = WAVE * np.clip((ear_z - zz) / 0.10, 0, 1) * (0.5 + 0.5 * tt)
    turns = float(opt("--웨이브수", "2.6")); ang = 2 * np.pi * turns * tt + cph[:, None]
    rdir = out[:, 0, :2] - np.array([cxh, cyh]); rdir /= np.linalg.norm(rdir, axis=1, keepdims=True) + 1e-9; tdir = np.stack([-rdir[:, 1], rdir[:, 0]], 1)
    out[..., 0] += amp * (np.sin(ang) * tdir[:, None, 0] + 0.5 * np.cos(ang) * rdir[:, None, 0])
    out[..., 1] += amp * (np.sin(ang) * tdir[:, None, 1] + 0.5 * np.cos(ang) * rdir[:, None, 1])
_neck = ((out[..., 2] < chin_z - 0.01) & (np.abs(out[..., 0] - cxh) < 0.05) & (out[..., 1] < cyh - 0.1 * ryh)).any(1)   # 목 앞을 지나가는 가닥은 뺌
if _neck.any():
    out, bang, frame = out[~_neck], bang[~_neck], frame[~_neck]; N = len(out); print("목 앞 가닥 뺌", int(_neck.sum()))
hc = bpy.data.hair_curves.new("LongHair"); hc.add_curves([NP] * N); hc.position_data.foreach_set("vector", out.reshape(-1).astype(np.float32))
rad = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
rad.data.foreach_set("value", (np.linspace(1.0, 0.3, NP)[None, :] * 0.00034 * rng.uniform(0.8, 1.2, (N, 1)) * np.where(bang, float(opt("--앞머리굵기", "1.0")), 1.0)[:, None]).reshape(-1).astype(np.float32))   # --앞머리굵기 0.7: 앞머리만 가늘게(가벼워 보임)
_kind = hc.attributes.new("종류", "INT", "CURVE"); _kind.data.foreach_set("value", (bang.astype(int) + 2 * frame.astype(int)).astype(np.int32))   # 0 보통·1 앞머리·2 옆머리
HAIR = bpy.data.objects.new("LongHair", hc); sc.collection.objects.link(HAIR); hc.materials.append(_hs["_hair_mat"](cfg))
print("얼굴기준", {"cxh": round(cxh, 4), "rxh": round(rxh, 4), "cyh": round(cyh, 4), "ryh": round(ryh, 4), "brow_z": round(brow_z, 4), "chin_z": round(chin_z, 4), "ear_z": round(ear_z, 4)})
HAIR.parent = arm; HAIR.parent_type = "BONE"; HAIR.parent_bone = "head"; bpy.context.view_layer.update(); HAIR.matrix_world = mathutils.Matrix.Identity(4); bpy.context.view_layer.update()
_hs["HAIR_BASE"][HAIR.name] = (out.copy(), rng.uniform(0, 6.28, N), HAIR.matrix_world.inverted().copy())
print("가닥", N, "부위", PART, "가르마 x", round(PX, 3), "앞머리", int(bang.sum()), "옆머리", int(frame.sum()))
col.hide_render = True; col.hide_viewport = True
wv = [float(x) for x in opt("--바람", "0.03,0.09,0").split(",")]      # 머리끝이 밀리는 양(m): +X = 인물 왼쪽, +Y = 뒤
if any(wv): _hs["blow"](HAIR, Vector(wv), t=float(opt("--시각", "0.3")), lift=float(opt("--들림", "0.15")), flutter=float(opt("--펄럭", "0.35")))
if opt("--가닥저장"):                                                # 가닥 자리를 파일로(머리뼈 뿌리 기준 m, float16) — GLB 촬영 도구는 긴머리.py load_strands 로 다시 심음(glTF 는 머리카락 곡선을 못 담음)
    hbw = arm.matrix_world @ arm.pose.bones["head"].head
    np.savez_compressed(opt("--가닥저장"), pts=(_hs["HAIR_BASE"][HAIR.name][0] - np.array(hbw)).astype(np.float16), height=np.float32(Hb), span=np.float32(hbw.z - min((arm.matrix_world @ b_.head).z for b_ in arm.pose.bones)), cfg=json.dumps(cfg, ensure_ascii=False))
    print("가닥 저장", opt("--가닥저장"))
if opt("--저장"):
    bpy.data.objects.remove(col); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=opt("--저장")); print("저장", opt("--저장"))
    col = None

# ── 5방향 상반신 사진 ──
if opt("--피부"):                                                   # --피부 <인물.glb>: 촬영 도구처럼 피부 실감·혈색(그 GLB 의 .혈색.json)을 입혀서 찍음
    _sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "피부실감.py"); _sk = {"__file__": _sp}
    exec(open(_sp, encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], _sk)
    _sk["apply_all"](opt("--피부"), mats=[m for o in bpy.data.objects if o.type == "MESH" and o.name != "충돌" for m in o.data.materials if m])
os.makedirs(outdir, exist_ok=True)
for o in list(bpy.data.objects):
    if o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o)
P = VA; zt = zt_; H = Hb
c = mathutils.Vector((float(P[:, 0].mean()), float(P[P[:, 2] > zt - 0.3 * H][:, 1].mean()), zt - 0.13 * H))
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.93, 0.93, 0.93, 1); bg.inputs[1].default_value = 0.6
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(opt("--샘플", "48")); sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 560, 760; sc.render.film_transparent = False
try: sc.view_settings.view_transform = 'AgX'
except Exception: pass
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85
for nm, loc, en, sz in (("key", (-1.6, -2.4, 2.2), 140, 1.5), ("fill", (2.0, -1.8, 1.7), 45, 2.0), ("rim", (0.8, 2.6, 2.3), 80, 1.2), ("rim2", (-1.2, 2.4, 2.0), 50, 1.2), ("backfill", (0, 3.0, 1.6), 120, 2.5)):
    Lo = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "AREA")); Lo.data.energy = en; Lo.data.size = sz; Lo.location = mathutils.Vector(loc) + mathutils.Vector((0, 0, c.z - 1.4))
    Lo.rotation_euler = (c - Lo.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(Lo)
files = []
VIEWS = [int(x) for x in opt("--뷰", "0,1,2,3,4").split(",")]
for k, (nm, az) in enumerate((("앞", 0), ("반측면", 35), ("좌측면", 90), ("우측면", -90), ("뒤", 180), ("얼굴", 0))):
    if k not in VIEWS: continue
    r = 1.45; t = math.radians(az)
    if nm == "얼굴": r = 0.62                                         # 5번 = 얼굴 가까이(입술·혈색 보기)
    cc = c + mathutils.Vector((0, 0, 0.075 if nm == "얼굴" else 0))
    cam.location = cc + mathutils.Vector((-math.sin(t) * r, -math.cos(t) * r, 0.03))   # 앞 = -Y, az>0 = 인물 오른쪽(화면 왼쪽)에서
    cam.rotation_euler = (cc - cam.location).to_track_quat('-Z', 'Y').to_euler()
    fp = os.path.join(outdir, f"{name}_{k}_{nm}.png"); sc.render.filepath = fp; bpy.ops.render.render(write_still=True); files.append(fp); print("찍음", fp)
