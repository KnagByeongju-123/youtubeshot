"""한 벌로 붙은 옷(예: male_casualsuit05 = 재킷+청바지)을 옷 그림에서 색으로 나눠 따로 칠하고 시트를 다시 찍음
사용: .bpy_venv/bin/python -X utf8 실사3D/옷색_나눠칠하기.py <인물.blend> <옷 이름 일부> [--위 0.55,0.56,0.57] [--아래 0.05,0.05,0.055]
  옷 그림에서 파란 청바지(파랑이 빨강보다 뚜렷한 곳) = 아래(바지), 나머지 = 위(점퍼)
  각 부분은 무늬·주름 명암은 살리고 색만 바꿈 (회색 점퍼·검정 바지 작업복, 사용자 2026-12-18)
결과: 같은 .blend 덮어쓰기 + 옆에 <이름>_0~3.png 다시 찍음 + _시트.jpg
"""
import bpy, sys, os, math, mathutils
import numpy as np

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
path, part = a[0], a[1]
def opt(k, d):
    return tuple(float(v) for v in a[a.index(k) + 1].split(",")) if k in a else d
TOP = np.array(opt("--위", (0.30, 0.31, 0.32)))
BOT = np.array(opt("--아래", (0.05, 0.05, 0.055)))

bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path), load_ui=False)
sc = bpy.context.scene
ob = next(o for o in bpy.data.objects if o.type == "MESH" and part in o.name)
for m in ob.data.materials:
    for nd in m.node_tree.nodes:
        if nd.type != "TEX_IMAGE" or not nd.image: continue
        img = nd.image
        if "normal" in img.name.lower() or "_ao" in img.name.lower(): continue
        w, h = img.size; px = np.array(img.pixels[:], dtype=np.float32).reshape(-1, 4)
        rgb = px[:, :3]; lum = rgb.mean(1, keepdims=True)
        jeans = ((rgb[:, 2] - rgb[:, 0]) > 0.06).reshape(h, w)        # 파란 청바지
        # 청바지 안 바느질선(주황·흰 실)도 바지로: 청바지 자리를 몇 칸 넓힘(바느질선은 가늘어서 메워짐)
        k = int(opt("--넓힘", (6,))[0]); jj = jeans.copy()
        for dy in range(-k, k + 1):
            for dx in range(-k, k + 1):
                jj |= np.roll(np.roll(jeans, dy, 0), dx, 1)
        # 넓힌 것 중 점퍼 쪽으로 번진 곳은 빼기: 원래 청바지가 주변 칸의 1/3 넘는 곳만
        cnt = np.zeros_like(jeans, dtype=np.int32)
        for dy in range(-k, k + 1):
            for dx in range(-k, k + 1):
                cnt += np.roll(np.roll(jeans, dy, 0), dx, 1)
        jeans = (jeans | (jj & (cnt > (2 * k + 1) ** 2 // 3))).reshape(-1, 1)
        used = (lum[:, 0] > 0.03) & (px[:, 3] > 0.5)                  # 그림의 빈 바탕(검정·투명)은 밝기 계산에서 뺌
        rel = lum / max(float(np.median(lum[jeans[:, 0] & used])) if (jeans[:, 0] & used).any() else 0.5, 1e-3)
        relt = lum / max(float(np.median(lum[~jeans[:, 0] & used])), 1e-3)
        new = np.where(jeans, np.clip(BOT * np.minimum(rel, 2.0), 0, 1), np.clip(TOP * np.minimum(relt, 1.6), 0, 1))
        px[:, :3] = new
        im2 = bpy.data.images.new(img.name + "_작업복", w, h, alpha=True)
        im2.pixels[:] = px.ravel(); im2.pack(); nd.image = im2
        print("칠함:", img.name, "청바지 비율", round(float(jeans.mean()), 3))

base = os.path.splitext(os.path.abspath(path))[0]
name = os.path.basename(base)
cam = sc.camera
meshes = [o for o in sc.objects if o.type == "MESH" and not o.hide_render]
pts = [o.matrix_world @ mathutils.Vector(c) for o in meshes for c in o.bound_box]
mn = min(p.z for p in pts); mx = max(p.z for p in pts); c = mathutils.Vector((0, 0, (mn + mx) / 2))
for i, ang in enumerate((0, 90, -90, 180)):
    t = math.radians(ang); d = 10
    cam.location = (c.x + d * math.sin(t), c.y - d * math.cos(t), c.z)
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"{base}_{i}.png"; bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path))
os.system(f'ffmpeg -loglevel error -y -f lavfi -i color=white:s=2240x1120 -i "{base}_0.png" -i "{base}_1.png" -i "{base}_2.png" -i "{base}_3.png" '
          f'-filter_complex "[1][2][3][4]hstack=4[h];[0][h]overlay" -frames:v 1 "{base}_시트.jpg"')
print("끝:", base + "_시트.jpg")
