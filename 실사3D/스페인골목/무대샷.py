"""골목 입체 무대(골목_배경.blend)를 골목카메라.py 의 카메라로 장마다 찍음 → 이중주샷.py --카메라 골목카메라.py 로 찍은 두 사람(A·B 투명 PNG)을 얹으면 완성
   사용: .bpy_venv/bin/python -I 실사3D/스페인골목/무대샷.py -- --폴더 <폴더> --장 100 [--샘플 32]
         합치기: .supertonic_venv/bin/python 실사3D/스페인골목/무대샷.py 합치기 <폴더> <장,장..> [--카메라파일 골목솔로카메라.py] [--흐림 1 (컷의 흐림 값만큼 배경 흐리게)]"""
import sys, os
ROOT = "/home/user/youtubeshot"; os.chdir(ROOT); HERE = os.path.join(ROOT, "실사3D/스페인골목")
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
if a and a[0] == "합치기":
    from PIL import Image
    import numpy as np
    K = {"__file__": os.path.join(HERE, opt("--카메라파일", "골목카메라.py"))}; exec(open(K["__file__"], encoding="utf-8").read(), K)
    for f in [int(x) for x in a[2].split(",")]:
        C = K["cam"](f / K["FPS"]); bg = Image.open(f"{a[1]}/무대_{f:04d}.png").convert("RGBA")
        if float(opt("--흐림", "0")) > 0 and C.get("흐림", 0) > 0:                 # 배경만 흐리게(망원·가까운 컷 = 얕은 초점) — 사진 무대의 늘어진 곳도 덜 보임 (골목 솔로 영상)
            from PIL import ImageFilter; bg = bg.filter(ImageFilter.GaussianBlur(C["흐림"] * float(opt("--흐림", "0"))))
        for p in sorted("AB", key=lambda p: -np.linalg.norm(C["pos"] - np.array(K["PEOPLE"][p]["자리"]))):      # 먼 사람부터
            fp = f"{a[1]}/{p}_{f:04d}.png"
            if os.path.exists(fp): bg = Image.alpha_composite(bg, Image.open(fp).convert("RGBA"))
        bg.convert("RGB").save(f"{a[1]}/합_{f:04d}.png"); print("합침", f"{a[1]}/합_{f:04d}.png")
    sys.exit(0)
import bpy
from mathutils import Matrix
K = {"__file__": os.path.join(HERE, opt("--카메라파일", "골목카메라.py"))}; exec(open(K["__file__"], encoding="utf-8").read(), K)
OUT = opt("--폴더"); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=K["STAGE"]); sc = bpy.context.scene
sc.cycles.samples = int(opt("--샘플", "32")); sc.render.resolution_x, sc.render.resolution_y = K["W"], K["H"]; sc.render.resolution_percentage = 100
cam = sc.camera; cam.data.sensor_width = K["SENSOR"]; cam.data.sensor_fit = "HORIZONTAL"; cam.data.dof.use_dof = False
for f in [int(x) for x in opt("--장", "0").split(",")]:
    C = K["cam"](f / K["FPS"]); m = Matrix.Identity(4)
    for i in range(3):
        for j in range(3): m[i][j] = C["R"][i, j]
        m[i][3] = C["pos"][i]
    cam.matrix_world = m; cam.data.lens = C["lens"]
    sc.render.filepath = f"{OUT}/무대_{f:04d}.png"; bpy.ops.render.render(write_still=True); print("찍음", sc.render.filepath, flush=True)
