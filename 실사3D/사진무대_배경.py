"""사진 입체 무대를 인물 없이 배경만 — 확인 샷 + 블렌더 파일(.blend, 그림·질감을 파일 안에 담음)로 저장 (사용자 2026-12-03 '배경으로 활용하기 좋은 3D 배경 모델링')
  · 무대는 실사3D/사진무대.py 그대로 (깊이·앞뒤 층 자동, 앞쪽 진짜 3D 소품). 인물 자리 = 원점(사진 카메라 앞 --서는거리 m), 땅 높이 0
  · 샷: 정면(사진 카메라) · 다가감(0.5m) · 옆(오른쪽으로 비켜 봄) · 낮게(땅 가까이 소품 사이) · 매크로(주인공 소품, 뒤 흐림)
사용: .bpy_venv/bin/python -I 실사3D/사진무대_배경.py <사진.png> <폴더> [--소품 스팀펑크] [--샷 정면,다가감,옆,낮게,매크로] [--샘플 48] [--크기 1920x1080] [--저장안함]
"""
import bpy, math, os, sys
from mathutils import Vector as V

a = sys.argv[1:]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
photo, folder = os.path.abspath(a[0]), os.path.abspath(a[1]); os.makedirs(folder, exist_ok=True)
a += ["--무대사진", photo] if "--무대사진" not in a else []
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "48")); sc.cycles.use_denoising = True
sc.cycles.volume_step_rate = 2.0; sc.cycles.max_bounces = 8; sc.cycles.transmission_bounces = 8
W_, H_ = (int(x) for x in opt("--크기", "1920x1080").split("x")); sc.render.resolution_x, sc.render.resolution_y = W_, H_
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(opt("--노출", "-0.3"))
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True
_sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "사진무대.py"); PHOTO = {"__file__": _sp}; exec(open(_sp, encoding="utf-8").read(), PHOTO)
PHOTO["build"](sc, opt)
C_ = PHOTO["CAM"]; cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = 0.02
name = os.path.splitext(os.path.basename(photo))[0]
def look(loc, tgt): cam.location = loc; cam.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler()
SHOTS = opt("--샷", "정면,다가감,옆,매크로").split(",")   # 낮게: 카메라가 높은 사진(스팀펑크 숲)은 사진 땅 아래가 보여 기본에서 뺌
for shot in SHOTS:
    cam.data.dof.use_dof = False; cam.data.lens = C_["lens"]; P0, F = C_["loc"], C_["fwd"]
    if shot == "정면": look(P0, P0 + F * 5)
    elif shot == "다가감": look(P0 + F * 0.5 + V((0, 0, 0.03)), P0 + F * 5.5)
    elif shot == "옆": look(P0 + V((0.25, 0.3, -0.03)), P0 + F * 5 + V((-0.1, 0, 0)))   # 0.45m 비키면 앞 나뭇가지가 늘어나 번졌음
    elif shot == "크게옆": look(P0 + V((1.0, 1.5, 0.3)), P0 + F * 10)   # 점검용: 크게 비켜 봐서 깊이(입체 모양)가 맞는지 — 늘어남이 보이는 게 정상 (2026-12-17 깊이 모델 비교)
    elif shot == "낮게": cam.data.lens = C_["lens"] * 0.9; look(P0 + V((0.1, 0.45, -0.4)), P0 + V((0.1, 0.45, -0.4)) + F * 6)   # 사진과 같은 숙임 (올려다보면 사진 위 빈 하늘이 보였음)   # 0.95m 내리면 사진이 늘어나 번지고 위가 비었음
    elif shot == "매크로" and "hero" in C_:
        hp = C_["hero"]; d = (P0 - hp); d.z = 0; d = d.normalized(); sd = V((d.y, -d.x, 0))
        cam.data.lens = 70; cam.location = hp + d * 0.45 + sd * 0.12 + V((0, 0, 0.05)); look(cam.location, hp + V((0, 0, -0.01)))   # 가까이·얕은 초점 (물러나면 뒤 사진 앞 끝 줄무늬, 위로 올리면 카메라가 사진 판 속)
        cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.8; cam.data.dof.focus_distance = (hp - cam.location).length; cam.data.clip_start = 0.005
    else: continue
    sc.render.filepath = os.path.join(folder, f"{name}_배경_{shot}.png"); bpy.ops.render.render(write_still=True); print("찍음", sc.render.filepath)
if "--영상" in a:                                                          # 정면 카메라로 짧은 영상 (곤충 날갯짓·증기·빛 티끌이 움직임, 렌즈만 아주 천천히 당김) — 나눠 찍기: --시작장·--끝장
    FPS = 24; NF = int(float(opt("--영상", "6")) * FPS); f0, f1 = int(opt("--시작장", "0")), int(opt("--끝장", str(NF - 1))); fd = os.path.join(folder, "영상장"); os.makedirs(fd, exist_ok=True)
    cam.data.dof.use_dof = False; ZM = float(opt("--줌", "1.08"))
    for i in range(f0, min(f1, NF - 1) + 1):
        out = os.path.join(fd, f"{i:04d}.png")
        if os.path.exists(out): continue
        t = i / FPS; e = 0.5 - 0.5 * math.cos(math.pi * i / max(NF - 1, 1)); cam.data.lens = C_["lens"] * (1 + (ZM - 1) * e)
        if "--무빙" in a:   # 카메라가 조금 움직여 입체감 (사용자 2026-12-17 시골길 무대 샘플): --무빙 <앞으로 m>,<옆 m>,<위 m> — 사진 자리 근처만(앞 0.5·옆 0.3 안)
            fw_, sd_, up_ = (float(v) for v in opt("--무빙", "0.5,0.3,0.05").split(",")); F0 = C_["fwd"].copy(); F0.z = 0; F0.normalize(); S0 = V((-F0.y, F0.x, 0))
            p_ = C_["loc"] + F0 * fw_ * e + S0 * sd_ * e + V((0, 0, up_ * e)); look(p_, C_["loc"] + C_["fwd"] * 12)
        else: look(C_["loc"], C_["loc"] + C_["fwd"] * 5)
        PHOTO["update"](t); sc.render.filepath = out; bpy.ops.render.render(write_still=True); print("장", i, "/", NF)
    if all(os.path.exists(os.path.join(fd, f"{i:04d}.png")) for i in range(NF)):
        import subprocess; mp4 = os.path.join(folder, f"{name}_배경영상.mp4")
        subprocess.call(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(fd, "%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", mp4]); print("영상", mp4)
if "--저장안함" not in a:
    look(C_["loc"], C_["loc"] + C_["fwd"] * 5); cam.data.dof.use_dof = False; cam.data.lens = C_["lens"]
    try: bpy.ops.file.pack_all()                                            # 사진·질감을 파일 안에 (다른 컴퓨터에서 열어도 그대로)
    except Exception as ex: print("  묶기 실패:", ex)
    out = os.path.join(folder, f"{name}_배경.blend"); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print("저장", out)
