"""참조 두상 시트(정면·옆, 가로 격자선)와 3D 인물을 같은 크기로 나란히 놓아 비교 (사용자 2026-12-11 '격자선으로 대조해서 맞춰줘')
   머리카락·두피 덮개는 숨기고(민머리) 정면·옆(90°)을 직교 카메라로 찍어, 정수리~턱 길이를 참조와 같게 맞춘 뒤 참조 격자선을 그대로 그어 줌
   사용: .bpy_venv/bin/python -I 실사3D/격자대조.py -- <인물.blend> <참조.png> <결과.jpg> --정수리 146 --턱 368 --선 182,240,271,308,329 --정면 49,259 --옆 495,755"""
import bpy, sys, mathutils, numpy as np
from PIL import Image, ImageDraw
a = sys.argv[sys.argv.index("--") + 1:]; src, refp, outp = a[:3]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
top_r, chin_r = int(opt("--정수리", "146")), int(opt("--턱", "368")); lines = [int(v) for v in opt("--선", "182,240,271,308,329").split(",")]
fx = [int(v) for v in opt("--정면", "49,259").split(",")]; sx = [int(v) for v in opt("--옆", "495,755").split(",")]
bpy.ops.wm.open_mainfile(filepath=src); sc = bpy.context.scene
for o in bpy.data.objects:
    n = o.name.lower()
    if o.type == "CURVES" or "longhair" in n or "머리밑" in o.name or (o.type == "MESH" and any(h in n for h in ("hair", "bob", "toigo_blunt", "cortu", "culturalibre_hair"))): o.hide_render = True
body = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.lower().endswith("body"))
dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = ev.to_mesh()
V = np.array([body.matrix_world @ v.co for v in me.vertices]); ev.to_mesh_clear()
top = V[:, 2].max(); mid = V[(np.abs(V[:, 0]) < 0.004) & (V[:, 2] > top - 0.32) & (V[:, 1] < 0)]   # 앞쪽(-y) 가운데선
mid = mid[np.argsort(-mid[:, 2])]; tip = mid[mid[:, 2] < top - 0.08][np.argmin(mid[mid[:, 2] < top - 0.08][:, 1])]
ch = mid[(mid[:, 2] < tip[2] - 0.06) & (mid[:, 2] > tip[2] - 0.16)]; pg = ch[np.argmin(ch[:, 1])]
cand = ch[ch[:, 1] < pg[1] + 0.03]; chin = cand[:, 2].min(); H = top - chin
print("정수리", round(top, 3), "턱", round(chin, 3), "길이", round(H, 3))
sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.film_transparent = True
R = 700; sc.render.resolution_x = sc.render.resolution_y = R
w = bpy.data.worlds.new("w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.85, 0.85, 0.87, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.2; sc.world = w
cz = top - 0.55 * H; span = 2.0 * H
ims = []
for k, ang in enumerate((0, 90)):
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); cam.data.type = "ORTHO"; cam.data.ortho_scale = span
    import math; r = math.radians(ang); hy = (tip[1] + V[(V[:, 2] > top - 0.5 * H) & (V[:, 2] < top - 0.2 * H)][:, 1].max()) / 2 if ang else 0
    cam.location = (1.5 * math.sin(r), -1.5 * math.cos(r) + hy, cz)   # 0 = 정면(-y 쪽), 90 = 오른쪽에서 봐 얼굴이 왼쪽(참조처럼)
    cam.rotation_euler = (mathutils.Vector((0, hy, cz)) - mathutils.Vector(cam.location)).to_track_quat("-Z", "Y").to_euler(); sc.camera = cam
    f = outp + f"_{k}.png"; sc.render.filepath = f; bpy.ops.render.render(write_still=True); ims.append(Image.open(f).convert("RGBA"))
ref = Image.open(refp).convert("RGB"); Hr = chin_r - top_r; px = Hr / H                      # 참조 1m 당 화소
s = px * span / R                                                                            # 렌더 → 참조 배율
cols = []
for im, (x0, x1) in zip(ims, (fx, sx)):
    im2 = im.resize((round(R * s), round(R * s)), Image.LANCZOS)
    y_top = (cz + span / 2 - top) * px                                                       # 렌더 안 정수리 높이(참조 화소)
    crop = ref.crop((x0, top_r - 40, x1, chin_r + 40)).convert("RGBA"); W = x1 - x0
    mine = Image.new("RGBA", crop.size, (236, 234, 230, 255)); mine.alpha_composite(im2, (round(W / 2 - im2.width / 2), round(40 - y_top)))
    over = Image.blend(crop, mine, 0.5)
    cols += [crop, mine, over]
Wt = sum(c.width for c in cols); Ht = cols[0].height; o = Image.new("RGB", (Wt, Ht), "white"); x = 0
for c in cols: o.paste(c.convert("RGB"), (x, 0)); x += c.width
d = ImageDraw.Draw(o)
for y in [top_r, chin_r] + lines: d.line([(0, y - top_r + 40), (Wt, y - top_r + 40)], fill=(220, 40, 40) if y in (top_r, chin_r) else (40, 120, 220), width=1)
o = o.resize((o.width * 2, o.height * 2), Image.LANCZOS); o.save(outp, quality=92); print("저장", outp)
