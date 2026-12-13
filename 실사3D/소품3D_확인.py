# TripoSR 로 만든 소품 GLB 를 블렌더로 불러와 4 방향(앞·비스듬히·옆·뒤)에서 찍어 한 장으로 모음
# 사용: .bpy_venv/bin/python -I 실사3D/소품3D_확인.py <mesh.glb 또는 mesh.obj> <결과.png> [--텍스처 texture.png] [--원본 input.png] [--크기 480]
import sys, os, math, argparse
import bpy, mathutils

ap = argparse.ArgumentParser()
ap.add_argument("glb"); ap.add_argument("out")
ap.add_argument("--텍스처", default=""); ap.add_argument("--원본", default="")
ap.add_argument("--돌림", type=float, default=-90, help="TripoSR 은 사진 정면이 +X 쪽 → -90 이면 카메라 쪽(-Y)을 봄")
ap.add_argument("--재질그대로", action="store_true", help="GLB 안의 재질·텍스처를 그대로 (SF3D 결과)")
ap.add_argument("--원래방향", action="store_true", help="GLB 가 이미 Y-위 표준 방향 (SF3D 결과) → 눕힘 고치기 안 함")
ap.add_argument("--크기", type=int, default=480); ap.add_argument("--샘플", type=int, default=48)
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
if a.glb.lower().endswith(".obj"): bpy.ops.wm.obj_import(filepath=os.path.abspath(a.glb), forward_axis="Y", up_axis="Z")  # 텍스처를 구운 결과는 OBJ
else: bpy.ops.import_scene.gltf(filepath=os.path.abspath(a.glb))
objs = [o for o in sc.objects if o.type == "MESH"]
# TripoSR 은 위쪽 = Z. GLB 는 블렌더가 Y-위로 보고 한 번 더 돌리므로 되돌림
if not a.glb.lower().endswith(".obj") and not a.원래방향:
    for o in objs:
        if o.parent is None: o.matrix_world = mathutils.Matrix.Rotation(math.radians(-90), 4, "X") @ o.matrix_world
bpy.context.view_layer.update()

# 크기 맞추기: 바닥에 놓고 높이 1m 로
pts = [o.matrix_world @ mathutils.Vector(c) for o in objs for c in o.bound_box]
mn = mathutils.Vector([min(p[i] for p in pts) for i in range(3)])
mx = mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
s = 1.0 / max(mx - mn)
root = bpy.data.objects.new("소품", None); sc.collection.objects.link(root)
for o in objs:
    if o.parent is None: o.parent = root
root.scale = (s, s, s); root.rotation_euler.z = math.radians(a.돌림)
c = mathutils.Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
root.location = -(mathutils.Matrix.Rotation(math.radians(a.돌림), 3, "Z") @ c) * s

# 재질: 구운 텍스처가 있으면 그 그림, 없으면 점마다 칠한 색(버텍스 컬러)
mat = bpy.data.materials.new("소품재질"); mat.use_nodes = True
nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = 0.6
if a.텍스처:
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(os.path.abspath(a.텍스처))
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
else:
    ca = nt.nodes.new("ShaderNodeVertexColor")
    nt.links.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
for o in objs:
    if not a.재질그대로: o.data.materials.clear(); o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True

# 바닥·조명·배경
bpy.ops.mesh.primitive_plane_add(size=20)
fl = bpy.context.object; fm = bpy.data.materials.new("바닥"); fm.use_nodes = True
fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.55, 0.55, 0.55, 1); fl.data.materials.append(fm)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.9, 0.92, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.25
for loc, e, sz in [((2.5, -2.5, 3), 250, 2.5), ((-3, -1, 2), 80, 3), ((0, 3, 2.5), 120, 2)]:
    L = bpy.data.lights.new("빛", "AREA"); L.energy = e; L.size = sz
    lo = bpy.data.objects.new("빛", L); sc.collection.objects.link(lo); lo.location = loc
    lo.rotation_euler = (mathutils.Vector((0, 0, 0.5)) - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler()

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = a.샘플; sc.cycles.use_denoising = True
sc.render.resolution_x = sc.render.resolution_y = a.크기
sc.view_settings.view_transform = "Standard"   # 원본 사진 색과 비교하기 쉽게

tmp = os.path.abspath(os.path.splitext(a.out)[0]) + "_칸"   # 블렌더가 상대 경로를 엇갈리게 풀 때가 있음
views = [("앞", 0), ("비스듬히", 45), ("옆", 90), ("뒤", 180)]
files = []
for name, ang in views:
    r = math.radians(ang); d = 3.4
    cam.location = (d * math.sin(r), -d * math.cos(r), 1.3)
    cam.rotation_euler = (mathutils.Vector((0, 0, 0.45)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"{tmp}_{ang}.png"; bpy.ops.render.render(write_still=True); files.append(sc.render.filepath)

# 한 장으로 모으기 (원본 사진 + 4 방향)
from PIL import Image, ImageDraw, ImageFont
N = a.크기; ims = []
if a.원본: ims.append(("원본 사진", Image.open(a.원본).convert("RGB").resize((N, N))))
ims += [(n, Image.open(f).convert("RGB")) for (n, _), f in zip(views, files)]
sheet = Image.new("RGB", (N * len(ims), N + 40), "white"); dr = ImageDraw.Draw(sheet)
try: font = ImageFont.truetype("/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf", 26)
except Exception: font = None
for i, (n, im) in enumerate(ims):
    sheet.paste(im, (i * N, 40)); dr.text((i * N + 10, 6), n, fill="black", font=font)
sheet.save(a.out)
for f in files: os.remove(f)
print("저장:", a.out)
