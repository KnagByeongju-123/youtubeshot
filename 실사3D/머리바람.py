"""MPFB 인물의 머리를 긴 생머리로 바꾸고 바람에 날리는 모양으로 굽힌 뒤 5방향(앞·반측면·왼옆·오른옆·뒤) 상반신 사진
   (사용자 2026-12-10 '모델 7의 머리스타일을 바람에 날리는 스타일로하되 이미지기준으로 다듬어줘' — 기준 그림: 단정한 긴 생머리, 짙은 갈색, 옆 가르마, 끝단 층)
   → '기존 머리스타일을 제거하고 한올씩 바람에 날리게': 판 머리를 지우고 가닥 머리(긴머리.py)를 심어 blow() 로 날림
   사용(저장소 맨 위에서): BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/머리바람.py -- <원본.blend> <결과폴더> <이름>
      [--바람 0.13,0.10,0 (머리끝이 밀리는 m: +X 인물 왼쪽, +Y 뒤, 0,0,0 이면 바람 없음)] [--들림 0.30] [--펄럭 0.35] [--가닥 26000] [--뒤끝 1.20] [--옆끝 1.25]
      [--머리선 0.030] [--설정 '{"멜라닌":0.8}'] [--저장 <결과.blend>] [--샘플 48]"""
import bpy, sys, os, math, numpy as np, mathutils
a = sys.argv[sys.argv.index("--") + 1:]
src, outdir, name = a[0], a[1], a[2]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
import addon_utils; addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
RES = os.environ['BLENDER_USER_RESOURCES']; DATA = RES + "/extensions/.user/user_default/mpfb/data"
bpy.ops.wm.open_mainfile(filepath=src); sc = bpy.context.scene
b = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith(".body"))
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
cap_f = []
for p in cm.polygons:
    if p.material_index != 1: continue
    fy = (p.center.y - cyh) / ryh                                    # -1 앞(얼굴) … +1 뒤
    lim = zt_ - Hb * float(np.interp(fy, [-1, -0.45, 0.1, 1], [float(opt("--머리선", "0.030")), 0.036, 0.085, 0.118]))
    if p.center.z > lim: cap_f.append(p.index)
used = sorted({i for f in cap_f for i in cm.polygons[f].vertices}); idx = {v: k for k, v in enumerate(used)}
cap = bpy.data.meshes.new("머리밑"); cap.from_pydata([tuple(Vector(VV[i]) + cm.vertices[i].normal * 0.0004) for i in used], [], [tuple(idx[i] for i in cm.polygons[f].vertices) for f in cap_f]); cap.update()
cmat = bpy.data.materials.new("머리밑"); cmat.use_nodes = True; bs = cmat.node_tree.nodes["Principled BSDF"]; bs.inputs["Base Color"].default_value = (0.035, 0.022, 0.016, 1); bs.inputs["Roughness"].default_value = 1.0
cap.materials.append(cmat); capo = bpy.data.objects.new("머리밑", cap); sc.collection.objects.link(capo)
for pg in cap.polygons: pg.use_smooth = True
capo.parent = arm; capo.parent_type = "BONE"; capo.parent_bone = "head"; bpy.context.view_layer.update(); capo.matrix_world = mathutils.Matrix.Identity(4)
cfg = {"원래키": 1.727, "가닥": int(opt("--가닥", "26000")), "멜라닌": 0.80, "붉은기": 0.55, "윤기": 0.22, "색편차": 0.18,
       "뒤끝": float(opt("--뒤끝", "1.20")), "옆끝": float(opt("--옆끝", "1.25")), "끝고르기": 2.2,
       "앞머리": True, "앞머리방식": "옆으로", "앞머리가닥": 9000, "앞머리뿌리끝": 56, "앞쪽뿌리": 30, "앞머리뒤로": 0.55, "옆머리끝": 0.30, "앞쪽띄움": 0.004,
       "전체면따라": True, "몸띄움": 0.005, "최대띄움": 0.006, "잔털": 0.4, "다듬기": 4, "뭉침": 0.45, "두께": 0.6, "앞머리두께": 0.8}
if opt("--설정"): cfg.update(json.loads(opt("--설정")))
_hp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "긴머리.py"); _hs = {"__file__": _hp}; exec(open(_hp, encoding="utf-8").read(), _hs)
HAIR = _hs["add_long_hair"]("x.glb", [col], arm, cfg=cfg)
col.hide_render = True; col.hide_viewport = True
wv = [float(x) for x in opt("--바람", "0.03,0.09,0").split(",")]      # 머리끝이 밀리는 양(m): +X = 인물 왼쪽, +Y = 뒤
if any(wv): _hs["blow"](HAIR, Vector(wv), t=float(opt("--시각", "0.3")), lift=float(opt("--들림", "0.15")), flutter=float(opt("--펄럭", "0.35")))
if opt("--저장"): bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=opt("--저장")); print("저장", opt("--저장"))

# ── 5방향 상반신 사진 ──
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
for nm, loc, en, sz in (("key", (-1.6, -2.4, 2.2), 140, 1.5), ("fill", (2.0, -1.8, 1.7), 45, 2.0), ("rim", (0.8, 2.6, 2.3), 160, 1.2), ("rim2", (-1.2, 2.4, 2.0), 100, 1.2)):
    Lo = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "AREA")); Lo.data.energy = en; Lo.data.size = sz; Lo.location = mathutils.Vector(loc) + mathutils.Vector((0, 0, c.z - 1.4))
    Lo.rotation_euler = (c - Lo.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(Lo)
files = []
VIEWS = [int(x) for x in opt("--뷰", "0,1,2,3,4").split(",")]
for k, (nm, az) in enumerate((("앞", 0), ("반측면", 35), ("좌측면", 90), ("우측면", -90), ("뒤", 180))):
    if k not in VIEWS: continue
    r = 1.45; t = math.radians(az)
    cam.location = c + mathutils.Vector((-math.sin(t) * r, -math.cos(t) * r, 0.03))   # 앞 = -Y, az>0 = 인물 오른쪽(화면 왼쪽)에서
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    fp = os.path.join(outdir, f"{name}_{k}_{nm}.png"); sc.render.filepath = fp; bpy.ops.render.render(write_still=True); files.append(fp); print("찍음", fp)
