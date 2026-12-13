# -*- coding: utf-8 -*-
"""누각 무대(실사3D/누각/누각_바위산.blend) 카메라 영상 찍기 (사용자 2026-12-13 '20초~30초 영상 가능하게 구상해줘')
  컷 목록 = 실사3D/누각/컷.json (컷마다 초, 카메라 점들 [시간비율, 위치 xyz, 보는곳 xyz, 렌즈] 또는 '둘레'(오르빗))
  점 사이는 부드럽게(Catmull-Rom 곡선 + 컷 처음·끝 천천히). 안개는 천천히 흐름. 초점은 보는곳(망원 컷은 '초점'·'조리개')
  사용: .bpy_venv/bin/python -I 실사3D/누각_촬영.py -- <결과폴더> [--샘플샷] [--장 a-b] [--크기 960x540] [--샘플 24] [--컷 실사3D/누각/컷.json]
        --샘플샷 = 컷마다 처음·가운데·끝 3장 (확인용), --장 = 전체 프레임 번호 범위(여러 세션 나눠 찍기), 결과 <폴더>/f_0001.png …
  조립: ffmpeg -framerate 24 -i <폴더>/f_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 18 <영상.mp4>
"""
import bpy, sys, os, json, math
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = a[0]; os.makedirs(OUT, exist_ok=True)
def opt(k, d): return a[a.index(k) + 1] if k in a else d
CF = json.load(open(opt("--컷", os.path.join(HERE, "누각", "컷.json")), encoding="utf-8"))["컷"]
FPS = 24
bpy.ops.wm.open_mainfile(filepath=opt("--무대", os.path.join(HERE, "누각", "누각_바위산.blend")))
sc = bpy.context.scene; W_, H_ = (int(v) for v in opt("--크기", "960x540").split("x"))
sc.render.resolution_x, sc.render.resolution_y = W_, H_; sc.cycles.samples = int(opt("--샘플", "24")); sc.cycles.use_denoising = True
cam = sc.camera or bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라"))
if cam.name not in sc.collection.objects and not cam.users_collection: sc.collection.objects.link(cam)
sc.camera = cam; cam.data.clip_end = 2000; cam.data.sensor_width = 36

# 컷 → 프레임 표
frames = []                                    # (컷 번호, 컷 안 0~1)
for ci, c in enumerate(CF):
    n = round(c["초"] * FPS)
    for k in range(n): frames.append((ci, k / max(1, n - 1)))

def ease(t): return t * t * (3 - 2 * t)        # 처음·끝 천천히
def catmull(ps, t):                             # ps: [(시간, 값벡터)], t 0~1
    ts = [p[0] for p in ps]
    i = max(0, min(len(ps) - 2, next((j for j in range(len(ts) - 1) if t <= ts[j + 1]), len(ts) - 2)))
    u = (t - ts[i]) / max(1e-6, ts[i + 1] - ts[i])
    p0 = ps[max(0, i - 1)][1]; p1 = ps[i][1]; p2 = ps[i + 1][1]; p3 = ps[min(len(ps) - 1, i + 2)][1]
    return [0.5 * (2 * b + (-a_ + c_) * u + (2 * a_ - 5 * b + 4 * c_ - d) * u * u + (-a_ + 3 * b - 3 * c_ + d) * u ** 3) for a_, b, c_, d in zip(p0, p1, p2, p3)]
def pose(ci, t):
    c = CF[ci]; te = ease(t)
    if "둘레" in c:
        o = c["둘레"]; ang = math.radians(o["도"][0] + (o["도"][1] - o["도"][0]) * te)
        pos = (o["반지름"] * math.cos(ang), o["반지름"] * math.sin(ang), o["높이"]); return pos, o["보는곳"], o["렌즈"]
    ps = [(p[0], p[1:8]) for p in c["점"]]; v = catmull(ps, te); return v[0:3], v[3:6], v[6]

mist = [m for m in bpy.data.materials if m.name.startswith("안개")]
def place(fi):
    ci, t = frames[fi]; pos, tgt, lens = pose(ci, t); c = CF[ci]
    cam.location = V(pos); cam.data.lens = lens
    cam.rotation_euler = (V(tgt) - V(pos)).to_track_quat("-Z", "Y").to_euler()
    d = cam.data.dof; d.use_dof = True; d.aperture_fstop = c.get("조리개", 8.0)
    d.focus_distance = (V(c.get("초점", tgt)) - V(pos)).length
    for k, m in enumerate(mist):                # 안개가 천천히 흐름(1초에 0.6m 정도)
        for n in m.node_tree.nodes:
            if n.type == "TEX_NOISE":
                n.inputs["W"].default_value = fi / FPS * 0.05 * (k + 1) if "W" in n.inputs else 0
                if n.inputs["Vector"].links: pass

if "--샘플샷" in a:
    todo, start = [], 0
    for ci, c in enumerate(CF):
        n = round(c["초"] * FPS); todo += [start, start + n // 2, start + n - 1]; start += n
else:
    r = opt("--장", f"1-{len(frames)}").split("-"); todo = list(range(int(r[0]) - 1, int(r[1])))
for n_ in [m for m in bpy.data.materials if m.name.startswith("안개")]:
    for nd in n_.node_tree.nodes:
        if nd.type == "TEX_NOISE": nd.noise_dimensions = "4D"
print("전체", len(frames), "장 =", len(frames) / FPS, "초 · 찍을 장", len(todo))
for fi in todo:
    place(fi); sc.render.filepath = os.path.abspath(os.path.join(OUT, f"f_{fi + 1:04d}.png"))
    bpy.ops.render.render(write_still=True); print("찍음", fi + 1, CF[frames[fi][0]]["이름"], flush=True)
