"""트로트 밴드 영상의 건반(오르간) 연주자 움직임 (사용자 2026-12-14 '이 곡으로 연주 영상')
   오르간자세.py --저장 으로 만든 자세 .blend(손가락이 건반 위)를 열어, 곡.json 박자에 맞춰:
     · 2·4박 '짝' 화음마다 두 손목을 살짝 눌렀다 듦(누르기 전 조금 들림)
     · 몸통은 두 박에 한 번 앞뒤 물결 + 네 박에 한 번 좌우로 살짝 흔들림, 고개는 박에 맞춰 끄덕임
   카메라·빛·투명 바탕은 트롯공통.py (트로트무대.py --영상 의 카메라표)
   사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/트롯건반.py -- <건반.blend> <결과폴더> --곡 곡.json --트롯표 카메라표.json
         [--트롯이름 건반] [--시작장 0 --끝장 N] [--샘플 24]"""
import bpy, sys, os, math, json
from mathutils import Quaternion, Vector as V
a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
src, outdir = os.path.abspath(a[0]), os.path.abspath(a[1])
bpy.ops.wm.open_mainfile(filepath=src); sc = bpy.context.scene
for o in list(bpy.data.objects):
    if o.type == "CAMERA": bpy.data.objects.remove(o)
cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); pb = arm.pose.bones
J = json.load(open(opt("--곡"), encoding="utf-8")); BEAT = 60 / J["빠르기"]; LEAD = J["앞"]; NBAR = len(J["코드"])
_TR = {}; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "트롯공통.py"), encoding="utf-8").read(), _TR)
T = _TR["준비"](sc, cam, opt("--트롯표"), opt("--트롯이름", "건반"), outdir, int(opt("--샘플", "24")))
FPS = T.J["fps"]
BASE = {b.name: b.matrix_basis.copy() for b in pb}
def rot(bn, ax, deg):
    if bn not in pb: return
    pb[bn].matrix_basis = BASE[bn] @ Quaternion(ax, math.radians(deg)).to_matrix().to_4x4()
STABS = [b * 4 + k for b in range(2, NBAR - 1) for k in (1, 3)]          # 오르간 '짝' (곡 2마디부터, 끝 마디는 길게 누름)
def press(tb):
    """0 = 손 쉼, 1 = 꾹 누름, -0.4 = 누르기 직전 살짝 들림"""
    v = 0.0
    for s in STABS:
        d = tb - s
        if -0.35 < d < 0: v = min(v, -0.4 * math.sin(math.pi * (d + 0.35) / 0.35))
        elif 0 <= d < 0.6: v = max(v, math.exp(-d / 0.18))
    if tb >= (NBAR - 1) * 4: v = 1.0
    return v
i0, i1 = int(opt("--시작장", "0")), min(int(opt("--끝장", str(T.N))), T.N)
for i in range(i0, i1):
    if os.path.exists(T.파일(i)): continue
    t = i / FPS; tb = (t - LEAD) / BEAT; on = min(1.0, max(0.0, tb / 4))
    wave = (0.5 - 0.5 * math.cos(math.pi * tb)) * on                   # 두 박에 한 번
    sway = math.sin(math.pi * tb / 2) * on                              # 네 박에 한 번 좌우
    for b in BASE: pb[b].matrix_basis = BASE[b]
    for b in ("spine02", "spine03"): rot(b, V((1, 0, 0)), 1.2 * wave); pb[b].matrix_basis = pb[b].matrix_basis @ Quaternion(V((0, 0, 1)), math.radians(1.5 * sway)).to_matrix().to_4x4()
    rot("neck01", V((1, 0, 0)), 2.5 * wave); rot("head", V((0, 1, 0)), 2.0 * sway)
    p = press(tb)
    for sd in ("L", "R"):
        rot(f"wrist.{sd}", V((1, 0, 0)), 5.0 * p)
        rot(f"lowerarm01.{sd}", V((1, 0, 0)), -1.5 * p)
    bpy.context.view_layer.update()
    T.찍기(i)
    if i % 24 == 0: print("건반", i, "/", i1, flush=True)
print("끝 건반", outdir)
