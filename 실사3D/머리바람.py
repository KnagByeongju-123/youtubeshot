"""MPFB 인물의 머리를 긴 생머리로 바꾸고 바람에 날리는 모양으로 굽힌 뒤 5방향(앞·반측면·왼옆·오른옆·뒤) 상반신 사진
   (사용자 2026-12-10 '모델 7의 머리스타일을 바람에 날리는 스타일로하되 이미지기준으로 다듬어줘' — 기준 그림: 단정한 긴 생머리, 짙은 갈색, 옆 가르마, 끝단 층)
   사용(저장소 맨 위에서): BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/머리바람.py -- <원본.blend> <결과폴더> <이름>
      [--머리 long01] [--머리색 0.10,0.065,0.05] [--바람 0.10] [--옆바람 0.05] [--들림 0.03] [--펄럭 0.012] [--저장 <결과.blend>] [--샘플 48]
   바람: 머리 꼭대기에서 아래로 내려갈수록(뿌리는 그대로) 뒤(+Y)·옆(+X)으로 밀리고 끝이 살짝 들림, 가닥 자리마다 물결(펄럭)"""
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
newhair = opt("--머리", "long01")
for o in [o for o in bpy.data.objects if o.type == "MESH" and is_hair(o)]: print("머리 지움:", o.name); bpy.data.objects.remove(o)
bpy.context.view_layer.update()
h = HumanService.add_mhclo_asset(f"{DATA}/hair/{newhair}/{newhair}.mhclo", b, asset_type="Hair", subdiv_levels=1, material_type="MAKESKIN")
h = next(o for o in bpy.data.objects if o.type == "MESH" and newhair in o.name.lower()); print("머리 입힘:", h.name)

def tint(o, rgb):                                              # 머리 그림에 색을 곱함 (얼굴형_바꾸기.py 와 같은 방법)
    r, g, bb = [float(x) for x in rgb.split(",")]
    for m in o.data.materials:
        if not m or not m.use_nodes: continue
        nt = m.node_tree
        def walk(t):
            for n in t.nodes:
                if n.type == "TEX_IMAGE" and n.image and "nrm" not in n.image.name.lower() and "normal" not in n.image.name.lower():
                    for l in list(n.outputs["Color"].links):
                        mx = t.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
                        mx.inputs[7].default_value = (r, g, bb, 1); to = l.to_socket; t.links.remove(l)
                        t.links.new(n.outputs["Color"], mx.inputs[6]); t.links.new(mx.outputs[2], to)
                elif n.type == "GROUP" and n.node_tree: walk(n.node_tree)
        walk(nt)
tint(h, opt("--머리색", "0.10,0.065,0.05"))

# ── 바람: 머리 점을 세상 좌표로 재서 꼭대기에서 내려간 거리만큼 밀기 ──
mw = h.matrix_world; mi = mw.inverted()
V = np.array([mw @ v.co for v in h.data.vertices])
top = V[:, 2].max(); low = V[:, 2].min(); L = max(top - low, 1e-3)
dn = np.clip((top - V[:, 2] - 0.07) / (L - 0.07), 0, 1)            # 정수리 7cm 는 그대로(두피에 붙은 곳)
w = dn ** 1.6
WB, WS, LIFT, FL = float(opt("--바람", "0.10")), float(opt("--옆바람", "0.05")), float(opt("--들림", "0.03")), float(opt("--펄럭", "0.012"))
back = (V[:, 1] - V[:, 1].mean())                                   # 뒤쪽(+Y) 머리는 더 많이, 앞으로 넘어온 머리는 덜(얼굴로 오지 않게)
side = np.sign(V[:, 0] - V[:, 0].mean() + 1e-6)
d = np.zeros_like(V)
d[:, 1] = WB * w * (1.0 + 2.0 * np.clip(back, 0, 0.1))
d[:, 0] = WS * w + 0.25 * WS * side * w                             # 한쪽(+X, 인물 왼쪽)으로 흐름 + 양옆으로 살짝 벌어짐
d[:, 2] = LIFT * w ** 2
ph = V[:, 0] * 37.0 + V[:, 1] * 23.0
d[:, 0] += FL * w * np.sin(ph + V[:, 2] * 19.0); d[:, 1] += FL * 0.6 * w * np.cos(ph * 0.7 + V[:, 2] * 13.0)
# 몸 뚫림 막기: 몸 면 안쪽으로 들어간 점은 바깥으로 1cm
from mathutils.bvhtree import BVHTree
dg = bpy.context.evaluated_depsgraph_get(); be = b.evaluated_get(dg); bm_ = be.to_mesh()
tree = BVHTree.FromPolygons([b.matrix_world @ v.co for v in bm_.vertices], [p.vertices[:] for p in bm_.polygons]); be.to_mesh_clear()
NV = V + d; pushed = 0
for i in np.where(w > 0.05)[0]:
    p = mathutils.Vector(NV[i]); loc, nrm, _, dist = tree.find_nearest(p)
    if loc is not None and dist < 0.012 and (p - loc).dot(nrm) < 0.012:
        NV[i] = np.array(loc + nrm * 0.012); pushed += 1
for i, v in enumerate(h.data.vertices): v.co = mi @ mathutils.Vector(NV[i])
h.data.update(); print("바람 밀기 최대(m)", round(float(np.linalg.norm(d, axis=1).max()), 3), "몸 밖으로", pushed)
if opt("--저장"): bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=opt("--저장")); print("저장", opt("--저장"))

# ── 5방향 상반신 사진 ──
os.makedirs(outdir, exist_ok=True)
for o in list(bpy.data.objects):
    if o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o)
P = np.array([b.matrix_world @ v.co for v in b.data.vertices]); zt = P[:, 2].max(); H = zt - P[:, 2].min()
c = mathutils.Vector((float(P[:, 0].mean()), float(P[P[:, 2] > zt - 0.3 * H][:, 1].mean()), zt - 0.17 * H))
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.93, 0.93, 0.93, 1); bg.inputs[1].default_value = 0.6
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(opt("--샘플", "48")); sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 560, 760; sc.render.film_transparent = False
try: sc.view_settings.view_transform = 'AgX'
except Exception: pass
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85
for nm, loc, en, sz in (("key", (-1.6, -2.4, 2.2), 260, 1.5), ("fill", (2.0, -1.8, 1.7), 90, 2.0), ("rim", (0.8, 2.6, 2.3), 220, 1.2), ("rim2", (-1.2, 2.4, 2.0), 140, 1.2)):
    Lo = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "AREA")); Lo.data.energy = en; Lo.data.size = sz; Lo.location = mathutils.Vector(loc) + mathutils.Vector((0, 0, c.z - 1.4))
    Lo.rotation_euler = (c - Lo.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(Lo)
files = []
for k, (nm, az) in enumerate((("앞", 0), ("반측면", 35), ("좌측면", 90), ("우측면", -90), ("뒤", 180))):
    r = 1.95; t = math.radians(az)
    cam.location = c + mathutils.Vector((-math.sin(t) * r, -math.cos(t) * r, 0.03))   # 앞 = -Y, az>0 = 인물 오른쪽(화면 왼쪽)에서
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    fp = os.path.join(outdir, f"{name}_{k}_{nm}.png"); sc.render.filepath = fp; bpy.ops.render.render(write_still=True); files.append(fp); print("찍음", fp)
