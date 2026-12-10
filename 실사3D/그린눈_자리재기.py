"""그린 눈(눈알 없이 얼굴 살에 그려진 눈 — 2·3번처럼 블렌더로 만든 얼굴) 의 눈동자 자리 재기 (사용자 2026-12-10 '눈동자도 움직이게')
   바이올린_움직임.py 의 EYE_PAINT 에 넣을 값(얼굴 메시 이름·꼭짓점 수·두 눈 가운데 x,z)을 찍어 줌.
   하는 일: 모델(.glb 또는 .blend)을 쉼 자세로 → Blink 모양 키가 움직이는 꼭짓점(눈꺼풀)으로 눈 높이를 찾고 →
            정면 평행 투영으로 눈 둘레만 그림(텍스처 그대로) → 두 눈 칸에서 어두운 곳 무게중심 = 눈동자 → 메시 자기 좌표로 바꿈
   사용: .bpy_venv/bin/python -I 실사3D/그린눈_자리재기.py -- <모델.glb|.blend> <확인그림.png>
   MakeHuman 얼굴(1·4~10번)은 진짜 눈알(high-poly)과 눈 뼈가 있어 이 도구가 필요 없음"""
import bpy, sys
from mathutils import Vector as V
a = sys.argv[sys.argv.index("--") + 1:]; SRC, PNG = a[0], a[1]
if SRC.endswith(".blend"): bpy.ops.wm.open_mainfile(filepath=SRC)
else: bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
sc = bpy.context.scene
for o in sc.objects:
    if o.type == "ARMATURE": o.data.pose_position = "REST"
bpy.context.view_layer.update()
m = next(o for o in sc.objects if o.type == "MESH" and o.data.shape_keys and "Blink" in o.data.shape_keys.key_blocks)
kb = m.data.shape_keys.key_blocks; B = kb["Basis"].data; K = kb["Blink"].data
for k in kb: k.value = 0.0
dg = bpy.context.evaluated_depsgraph_get(); ev = m.evaluated_get(dg).data; mw = m.matrix_world
mv = [i for i in range(len(B)) if (K[i].co - B[i].co).length > 1e-6]
d = [(K[i].co - B[i].co).length for i in mv]; mx = max(d); mv = [i for i, x in zip(mv, d) if x > 0.3 * mx]
W_ = [mw @ ev.vertices[i].co for i in mv]
c = sum(W_, V()) / len(W_); span = max(p.x for p in W_) - min(p.x for p in W_)
for o in sc.objects:
    if o.type == "MESH" and o is not m: o.hide_render = True
S = span * 1.25; R = 800
cd = bpy.data.cameras.new("재기"); cd.type = "ORTHO"; cd.ortho_scale = S
cam = bpy.data.objects.new("재기", cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (c.x, c.y - 2.0, c.z); cam.rotation_euler = (1.5708, 0, 0)
sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "FLAT"; sc.display.shading.color_type = "TEXTURE"
sc.render.resolution_x = R; sc.render.resolution_y = R // 2; sc.render.filepath = PNG
cd.sensor_fit = "HORIZONTAL"; bpy.ops.render.render(write_still=True)
img = bpy.data.images.load(PNG); px = list(img.pixels); w, h = img.size
def lum(x, y):                                                           # 블렌더 그림은 아래에서 위로
    k = 4 * ((h - 1 - y) * w + x); return (px[k] + px[k + 1] + px[k + 2]) / 3
out = []
dark = [[lum(x, y) < 0.13 for x in range(w)] for y in range(h)]         # 아주 어두운 곳 덩어리 중 동그랗고(눈동자) 그림 가장자리에 안 닿는 것
seen = set(); blobs = []
for y0 in range(h):
    for x0 in range(w):
        if not dark[y0][x0] or (x0, y0) in seen: continue
        st = [(x0, y0)]; seen.add((x0, y0)); comp = []
        while st:
            x, y = st.pop(); comp.append((x, y))
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < w and 0 <= ny < h and dark[ny][nx] and (nx, ny) not in seen: seen.add((nx, ny)); st.append((nx, ny))
        xs = [p[0] for p in comp]; ys = [p[1] for p in comp]; bw = max(xs) - min(xs) + 1; bh = max(ys) - min(ys) + 1
        if len(comp) < 80 or min(xs) == 0 or max(xs) == w - 1 or min(ys) == 0 or max(ys) == h - 1: continue
        if bw > 2.5 * bh or bh > 2.5 * bw: continue                     # 속눈썹·머리카락 줄
        blobs.append((len(comp) / (bw * bh), len(comp), sum(xs) / len(xs), sum(ys) / len(ys)))
for lo, hi in ((0, w / 2), (w / 2, w)):
    cand = [b for b in blobs if lo <= b[2] < hi]
    if not cand: print("눈동자를 못 찾음"); sys.exit(1)
    _, _, cx, cy = max(cand, key=lambda b: b[0] * b[1])                # 꽉 차고 큰 덩어리
    wx = c.x + (cx - w / 2) / w * S; wz = c.z - (cy - h / 2) / w * S
    loc = mw.inverted() @ V((wx, c.y, wz)); out.append((round(loc.x, 4), round(loc.z, 4)))
print("EYE_PAINT 값:", repr(m.name), len(m.data.vertices), out, "눈 사이", round(span, 4), "(세계 m)")
