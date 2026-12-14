"""여러 연주자를 사진 한 장 무대(사진무대.py) 위에 함께 세워 찍기 — 사용자 2026-12-14 트로트 반주 밴드(드럼·베이스·건반·일렉 기타·아코디언), 무대 사진 'DreamArt'
   연주자는 저마다의 도구로 자세를 잡아 .blend 로 저장해 둔 것을 불러옴:
     드럼자세.py … --저장 드럼.blend / 오르간자세.py … --저장 건반.blend / 기타샷.py … --장면저장 베이스.blend (기타·베이스·아코디언)
   불러올 때 빛·카메라·바닥·숨긴 물체는 버리고, 남은 것(인물 뼈대·옷·머리·악기·IK 목표)을 한 묶음(빈 물체)에 달아 통째로 옮기고 돌림
   사용: .bpy_venv/bin/python -I 실사3D/트로트무대.py -- <무대사진> <결과폴더> 드럼.blend@0,2.2,0 건반.blend@-2.3,1.2,20 …(x,y,돌림°)
         [--샷 정면,가까이] [--크기 960x540] [--샘플 32] [--서는거리 4.6] [--사진화각 62] [--저장 장면.blend]
   영상(사용자 2026-12-14 '이 곡으로 연주 영상', 노래 경연 방송처럼): --영상 <곡.json(트롯연주곡.py)> [--시작장 0 --끝장 N] [--표만]
     연주자는 불러오지 않고(이름@자리만 씀) → 결과폴더/카메라표.json(장마다 카메라·연주자 자리·빛) + 결과폴더/bg/####.png(빈 무대)
     연주자는 저마다의 도구가 같은 카메라표로 따로 찍고(투명 바탕·그림자 받는 바닥, 실사3D/트롯공통.py) 트롯합성.py 가 겹침"""
import bpy, math, os, sys
from mathutils import Vector as V, Matrix

a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
photo, outdir = os.path.abspath(a[0]), os.path.abspath(a[1]); os.makedirs(outdir, exist_ok=True)
PERF = [x for x in a[2:] if "@" in x and not x.startswith("--")]
VIDEO = opt("--영상")
if "--무대사진" not in a: a += ["--무대사진", photo]
if "--앞소품" not in a: a += ["--앞소품", "0"]
if "--사진밝기" not in a: a += ["--사진밝기", "0.5"]   # 무대 전체는 어둡게(사용자 2026-12-14) — 인물은 렘브란트 빛으로 살림
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "32")); sc.cycles.use_denoising = True
W_, H_ = (int(x) for x in opt("--크기", "960x540").split("x")); sc.render.resolution_x, sc.render.resolution_y = W_, H_
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(opt("--노출", "-0.3"))
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes["Background"].inputs[1].default_value = 0.05
_sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "사진무대.py"); PHOTO = {"__file__": _sp}; exec(open(_sp, encoding="utf-8").read(), PHOTO)
PHOTO["build"](sc, opt); C_ = PHOTO["CAM"]
# 사진무대가 넣은 숲용 빛(청록·보라 면광)은 무대 빛으로 바꿈
for o in list(sc.objects):
    if o.type == "LIGHT": bpy.data.objects.remove(o)

def place(path, x, y, rot):
    with bpy.data.libraries.load(path, link=False) as (src, dst): dst.objects = list(src.objects)
    root = bpy.data.objects.new(os.path.splitext(os.path.basename(path))[0], None); sc.collection.objects.link(root); kept = []
    for o in dst.objects:
        if o is None: continue
        if o.type in ("LIGHT", "CAMERA") or o.name.startswith(("바닥", "Icosphere", "배경", "무대")) or (o.type == "MESH" and max(o.dimensions) > 6):
            bpy.data.objects.remove(o); continue
        sc.collection.objects.link(o); kept.append(o)
    bpy.context.view_layer.update()
    for o in kept:
        if o.parent is None: mw = o.matrix_world.copy(); o.parent = root; o.matrix_world = mw
    root.matrix_world = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(rot), 4, "Z")
    print(f"연주자 {root.name}: 물체 {len(kept)}개, 자리 ({x}, {y}), 돌림 {rot}°"); return root

ROOTS = []; POS = {}
for p in PERF:
    f, xyz = p.split("@"); x, y, r = (float(v) for v in xyz.split(",")); POS[os.path.splitext(os.path.basename(f))[0]] = (x, y, r)
    if VIDEO and "--미리보기" not in a:                         # 영상: 자리만 (연주자는 따로 찍음) — --미리보기 장,장,… 은 멈춘 자세로 그 장들을 찍어 카메라 확인
        e_ = bpy.data.objects.new(os.path.splitext(os.path.basename(f))[0], None); sc.collection.objects.link(e_)
        e_.matrix_world = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(r), 4, "Z"); ROOTS.append(e_); continue
    ROOTS.append(place(os.path.abspath(f), x, y, r))
    # 발밑 그늘: 사진은 빛을 받지 않아 그림자가 없음 → 둥글고 부드러운 어두운 판
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=float(opt("--그늘크기", "0.75")), fill_type="TRIFAN", location=(x, y, 0.004))
    sh = bpy.context.object; sh.name = "발밑그늘"; sh.scale.y = 0.7
    m = bpy.data.materials.new("그늘"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; N.clear()
    out = N.new("ShaderNodeOutputMaterial"); mix = N.new("ShaderNodeMixShader"); tr = N.new("ShaderNodeBsdfTransparent"); em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (0, 0, 0, 1)
    tc = N.new("ShaderNodeTexCoord"); gr = N.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"; mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 1)
    nt.links.new(tc.outputs["Object"], gr.inputs["Vector"]); mth = N.new("ShaderNodeMath"); mth.operation = "MULTIPLY"; mth.inputs[1].default_value = float(opt("--그늘", "0.7"))
    nt.links.new(gr.outputs["Fac"], mth.inputs[0]); nt.links.new(mth.outputs[0], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])
    m.blend_method = "BLEND" if hasattr(m, "blend_method") else None; sh.data.materials.append(m)
    sh.visible_shadow = False

# 무대 빛: 앞 위 따뜻한 주광(넓은 면광) + 양옆 위 금빛 스폿 + 뒤 보라·파랑 윤곽
LIGHTS = []
def light(nm, kind, loc, aim, power, color, size=1.0, spot=None):
    LIGHTS.append({"이름": nm, "종류": kind, "자리": list(loc), "봄": list(aim), "세기": power, "색": list(color), "크기": size, "퍼짐": spot})
    d = bpy.data.lights.new(nm, kind); d.energy = power; d.color = color
    if kind == "AREA": d.size = size
    if kind == "SPOT": d.spot_size = math.radians(spot or 40); d.spot_blend = 0.5; d.shadow_soft_size = 0.3
    o = bpy.data.objects.new(nm, d); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (V(aim) - V(loc)).to_track_quat("-Z", "Y").to_euler(); return o
K = float(opt("--빛", "1.0"))
# 렘브란트 조명(사용자 2026-12-14): 연주자마다 얼굴 앞 45°·위 45° 에서 좁은 키라이트(반대쪽 뺨에 삼각형 빛),
# 반대쪽은 아주 약한 보조광(1:5 쯤) → 무대 전체를 밝히는 넓은 빛은 없앰. 키는 무대 가운데 쪽에서 옴
RB = float(opt("--렘브란트", "1.0"))
for r in ROOTS:
    x, y = r.matrix_world.translation.x, r.matrix_world.translation.y
    side = 1.0 if x < -0.3 else -1.0      # 키는 무대 가운데 쪽에서 (가운데 연주자는 카메라 왼쪽에서)
    face = V((x, y, 1.45))
    light(f"키_{r.name}", "SPOT", (x + side * 2.1, y - 1.6, 3.9), face, 1000 * RB, (1.0, 0.84, 0.66), spot=26)
    light(f"보조_{r.name}", "AREA", (x - side * 2.2, y - 2.4, 1.8), face, 8 * RB, (0.85, 0.88, 1.0), size=1.5)
light("뒤보라", "SPOT", (-2.5, 4.5, 4.5), (0.3, 0.8, 1.2), 1500 * K, (0.75, 0.40, 1.0), spot=55)
light("뒤파랑", "SPOT", (2.5, 4.5, 4.5), (-0.3, 0.8, 1.2), 1500 * K, (0.45, 0.55, 1.0), spot=55)

cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = 0.05
def look(loc, tgt, roll=0.0):
    from mathutils import Quaternion
    cam.location = loc; cam.rotation_euler = ((V(tgt) - V(loc)).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), math.radians(roll))).to_euler()
def lens_dof(c):                                                          # 렌즈 + 초점(랙 포커스 컷만 흐림)
    cam.data.lens = c["lens"]; cam.data.dof.use_dof = "초점" in c
    if "초점" in c: cam.data.dof.focus_distance = c["초점"]; cam.data.dof.aperture_fstop = c["조리개"]
P0, F = C_["loc"], C_["fwd"]
if VIDEO:
    import json
    J = json.load(open(VIDEO, encoding="utf-8")); FPS = 24; BEAT = 60 / J["빠르기"]; BAR = J["마디초"]; LEAD = J["앞"]
    TOT = LEAD + len(J["코드"]) * BAR + 3.2; NF = int(math.ceil(TOT * FPS))
    def bar(b): return LEAD + b * BAR
    RT = V((F.y, -F.x, 0)).normalized(); UP = V((0, 0, 1)); FH = V((F.x, F.y, 0)).normalized()
    def P(nm, z=1.25): x, y, _ = POS[nm]; return V((x, y, z))
    MID = lambda *ns: sum((P(n) for n in ns), V((0, 0, 0))) / len(ns)
    #   상태 = (카메라: 사진 카메라에서 (오른쪽, 위, 앞) m, 보는 곳, 화면 세로 높이 m — 렌즈는 거리에서 계산 / "사진" = 사진 카메라 그대로)
    #   노래 경연 방송처럼: 크레인으로 내려오며 시작 → 연주자마다 상체(허리 위, 사용자 규칙 2026-12-09) 달리·푸시 → 북 넘김에 줌 → 밴드 훑기 → 물러나며 넓게
    #   사진 무대라 카메라는 사진 자리 가까이(앞 1m·옆 0.6m·위아래 1.4m 안)에서만 움직이고 가까운 장면은 긴 렌즈로 당김 — 많이 들어가면 사진이 늘어나 보였음(2026-12-14 미리보기)
    # 빠른 편집(사용자 2026-12-14 '무대촬영이 역동적이지 못함' → '사진 무대 + 빠른 편집'): 거의 한 마디(1.9초)마다 컷,
    #   센 박(크래시·넘김)엔 확 당기는 줌 펀치 + 흔들림, 기울인 화면(더치), 손에 든 듯 아주 작은 흔들림, 앞·뒤 연주자 사이 초점 옮기기(랙 포커스)
    #   카메라 자리는 그대로 사진 자리 가까이만 — 돌림(팬·틸트·롤)과 렌즈로 움직임을 만듦. 오른쪽(베이스 쪽)은 자리 그대로 줌·돌림만
    #   덧붙임(E): 롤=(처음°, 끝°) · 펀치=당김 세기(0.3 = 처음에 30% 더 당겼다가 0.3초에 풀림) · 흔들=손떨림 각(°) ·
    #              초점=(처음 연주자, 끝 연주자, 조리개 f) · 쓸기=처음 보는 곳에서 끝 보는 곳으로 빨리 돌림(앞 몇 초)
    H = 0.25                                                              # 기본 손떨림(°)
    S = [  # (시작초, 끝초, 처음 상태, 끝 상태, 움직임 이름, 덧붙임)
        (0.0, bar(1.5), ((0, 1.4, 0.0), V((0, 1.3, 1.9)), 6.5), ((0, 0.25, 0.5), V((0, 0.9, 1.4)), 4.6), "크레인 내려옴", {"롤": (-4, 0)}),
        (bar(1.5), bar(2.5), ((-0.3, -0.1, 0.8), P("아코디언", 1.3), 1.7), ((-0.45, 0.0, 1.0), P("아코디언", 1.3), 1.25), "아코디언 낮게 더치", {"롤": (7, 3), "흔들": H}),
        (bar(2.5), bar(3.25), ((-0.5, 0.1, 0.7), MID("아코디언", "드럼"), 2.3), ((-0.5, 0.1, 0.7), MID("아코디언", "드럼"), 2.1), "초점 아코디언→드럼", {"초점": ("아코디언", "드럼", 2.0), "흔들": H}),
        (bar(3.25), bar(4), ((0.0, 0.6, 0.3), MID("아코디언", "드럼", "건반"), 3.0), ((0.0, 0.2, 0.0), MID("아코디언", "드럼", "건반"), 4.2), "넓게 빠짐", {"롤": (-5, 0)}),
        (bar(4), bar(5), ((0.1, 0.3, 0.9), P("드럼", 1.05), 1.6), ((0.1, 0.25, 1.0), P("드럼", 1.05), 1.3), "드럼 펀치", {"펀치": 0.35, "흔들": 1.0}),
        (bar(5), bar(6), ((-0.7, 0.0, 0.8), P("일렉", 1.25), 1.3), ((0.0, 0.1, 0.8), P("일렉", 1.25), 1.25), "일렉 옆 달리", {"롤": (4, 2), "흔들": H}),
        (bar(6), bar(7), ((0.0, 0.0, 0.0), P("베이스", 1.25), 1.6), ((0.0, 0.0, 0.0), P("베이스", 1.25), 1.15), "베이스 줌 더치", {"롤": (-6, -2), "흔들": H}),
        (bar(7), bar(8), ((0.3, 0.2, 0.8), P("건반", 1.2), 1.5), ((0.3, 0.6, 0.9), P("건반", 1.2), 1.2), "건반 크레인", {"흔들": H}),
        (bar(8), bar(9), ((0.0, 0.3, 0.6), P("일렉", 1.2), 2.4), ((0.0, 0.3, 0.6), P("베이스", 1.2), 2.4), "밴드 쓸기", {"롤": (3, -3)}),
        (bar(9), bar(10), ((0.25, 0.1, 0.8), MID("건반", "드럼"), 2.0), ((0.25, 0.1, 0.8), MID("건반", "드럼"), 1.85), "초점 건반→드럼", {"초점": ("건반", "드럼", 2.0), "흔들": H}),
        (bar(10), bar(11), ((-0.6, -0.15, 0.6), MID("아코디언", "일렉"), 2.0), ((-0.3, -0.15, 0.8), MID("아코디언", "일렉"), 1.7), "왼쪽 두 사람 낮게", {"롤": (-5, -2), "흔들": H}),
        (bar(11), bar(11.5), ((0.0, 0.4, 0.4), MID("아코디언", "드럼", "건반"), 3.0), ((0.0, 0.4, 0.5), MID("아코디언", "드럼", "건반"), 2.8), "넘김 앞 넓게", {"흔들": H}),
        (bar(11.5), bar(12), ((0.0, 0.3, 0.8), P("드럼", 1.05), 1.9), ((0.0, 0.3, 0.9), P("드럼", 1.05), 1.1), "드럼 넘김 줌", {"흔들": 0.5}),
        (bar(12), bar(13), ((-0.6, 0.2, 0.4), MID("아코디언", "드럼", "건반"), 3.6), ((0.3, 0.4, 0.5), MID("아코디언", "드럼", "건반"), 3.3), "크래시 넓게 펀치", {"펀치": 0.3, "흔들": 1.2}),
        (bar(13), bar(14), ((-0.5, 0.1, 0.9), P("일렉", 1.25), 1.5), ((-0.5, 0.05, 1.0), P("일렉", 1.25), 1.15), "일렉 푸시 더치", {"롤": (-6, -3), "흔들": H}),
        (bar(14), bar(15), ((0.0, 0.0, 0.0), MID("건반", "베이스"), 2.2), ((0.0, 0.0, 0.0), MID("건반", "베이스"), 1.9), "오른쪽 두 사람", {"롤": (4, 1), "흔들": H}),
        (bar(15), bar(16), ((0.1, 0.3, 0.7), P("드럼", 1.05), 2.2), ((0.1, 0.25, 1.0), P("드럼", 1.05), 1.4), "드럼 푸시", {"흔들": H}),
        (bar(16), bar(17), ((-0.4, 0.0, 0.9), P("드럼", 1.1), 1.6), ((-0.4, 0.0, 0.9), P("아코디언", 1.3), 1.45), "드럼→아코디언 쓸기", {"쓸기": 0.35, "흔들": H}),
        (bar(17), bar(18), ((-0.5, 0.1, 0.8), MID("아코디언", "일렉"), 2.1), ((-0.65, 0.25, 0.9), MID("아코디언", "일렉"), 1.8), "왼쪽 두 사람", {"롤": (2, 5), "흔들": H}),
        (bar(18), bar(19), ((0.0, 0.0, 0.0), P("베이스", 1.25), 1.5), ((0.0, 0.0, 0.0), P("베이스", 1.25), 1.2), "베이스 줌", {"롤": (5, 2), "흔들": H}),
        (bar(19), bar(19.5), ((0.3, 0.3, 0.8), P("건반", 1.2), 1.4), ((0.3, 0.4, 0.9), P("건반", 1.2), 1.25), "건반", {"흔들": H}),
        (bar(19.5), bar(20), ((0.0, 0.3, 0.8), P("드럼", 1.05), 2.0), ((0.0, 0.3, 1.0), P("드럼", 1.05), 1.2), "드럼 넘김 푸시", {"흔들": 0.5}),
        (bar(20), bar(21), ((0.5, 0.5, 0.6), MID("아코디언", "드럼", "건반"), 3.4), ((-0.4, 0.4, 0.6), MID("아코디언", "드럼", "건반"), 3.2), "끝 크래시 펀치", {"펀치": 0.3, "흔들": 1.2, "롤": (-3, 2)}),
        (bar(21), TOT, ((0.0, 0.3, 0.7), MID("아코디언", "드럼", "건반"), 3.0), "사진", "물러나며 넓게", {})]
    def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
    def state(stt):
        if stt == "사진": return P0.copy(), P0 + F * 8, C_["lens"]
        (r_, u_, f_), tg, fh = stt; loc = P0 + RT * r_ + UP * u_ + FH * f_
        return loc, tg.copy(), (tg - loc).length * 20.25 / fh
    def shake(t, deg):                                                    # 손에 든 듯한 흔들림(겹친 사인, 고르지 않게) → (가로, 세로) 라디안
        r = math.radians(deg)
        return (r * (0.6 * math.sin(2 * math.pi * 0.9 * t + 1.3) + 0.3 * math.sin(2 * math.pi * 2.3 * t + 0.2) + 0.1 * math.sin(2 * math.pi * 5.1 * t)),
                r * (0.6 * math.sin(2 * math.pi * 0.7 * t + 2.1) + 0.3 * math.sin(2 * math.pi * 1.9 * t + 0.9) + 0.1 * math.sin(2 * math.pi * 4.3 * t + 1.0)))
    # 무대 빛 변화(사용자 2026-12-14 '무대조명도 변화있어?'): 장마다 빛 이름 → [세기 배율, 색], 사진(무대) 밝기 배율
    #   전주 = 아코디언만 밝게(나머지 0.35) · 본곡 = 뒤 빛이 2·4박마다 번쩍, 두 마디마다 색 바뀜(보라·파랑 ↔ 자홍·청록) · 크래시 마디 = 무대 전체 번쩍 · 북 넘김 = 드럼 키 밝게 · 끝 = 천천히 어두워짐
    BACKC = [((0.75, 0.40, 1.0), (0.45, 0.55, 1.0)), ((1.0, 0.30, 0.70), (0.30, 0.90, 0.95))]
    def lighting(t):
        tb = (t - LEAD) / BEAT; b_ = tb / 4; LV = {}; ph = 1.0
        for nm in POS:
            k = 1.0 if (b_ >= 4 or nm == "아코디언" or b_ < -0.2) else 0.35 + 0.65 * ease((b_ - 3.5) / 0.5)
            if nm == "드럼" and (11.75 <= b_ < 12.1 or 19.75 <= b_ < 20.1): k = 1.35
            LV["키_" + nm] = [k, None]; LV["보조_" + nm] = [k, None]
        cs = BACKC[int(max(0, b_) // 2) % 2] if b_ >= 4 else BACKC[0]
        if b_ < 4: pulse = 0.6 + 0.15 * math.sin(2 * math.pi * t / 4)
        else:
            d = (tb - math.floor(tb)) if int(math.floor(tb)) % 2 == 1 else 9
            pulse = 1.0 + 0.8 * math.exp(-d / 0.18) if d < 2 else 1.0
        for cb in (4, 12, 20):
            d = t - bar(cb)
            if 0 <= d < 0.8: ph = max(ph, 1.0 + 0.45 * math.exp(-d / 0.25)); pulse = max(pulse, 1.0 + 1.5 * math.exp(-d / 0.3))
        if b_ < 4: ph *= 0.8 + 0.2 * ease(b_ / 4)
        end = ease((b_ - 21.0) / 1.5); ph *= 1.0 - 0.25 * end
        LV["뒤보라"] = [pulse * (1 - 0.4 * end), list(cs[0])]; LV["뒤파랑"] = [pulse * (1 - 0.4 * end), list(cs[1])]
        return LV, ph
    CAMS = []
    for i in range(NF):
        t = i / FPS; s_ = next((q for q in S if q[0] <= t < q[1]), S[-1]); u = (t - s_[0]) / max(1e-3, s_[1] - s_[0]); e = ease(u); E = s_[5]
        l0, t0, n0 = state(s_[2]); l1, t1, n1 = state(s_[3])
        LV, ph = lighting(t)
        lo = l0.lerp(l1, e); dt_ = t - s_[0]
        tg = t0.lerp(t1, ease(dt_ / (E["쓸기"] * (s_[1] - s_[0])))) if "쓸기" in E else t0.lerp(t1, e)   # 쓸기 = 앞부분에서 빨리 돌림(휙)
        ln = math.exp(math.log(n0) * (1 - e) + math.log(n1) * e)
        if "펀치" in E: ln *= 1 + E["펀치"] * math.exp(-dt_ / 0.3)
        sk = E.get("흔들", 0.0) * (1 + (2.5 * math.exp(-dt_ / 0.35) if "펀치" in E else 0))
        if sk:
            fw = (tg - lo); dd = fw.length; fw.normalize(); rt_ = fw.cross(UP).normalized(); up_ = rt_.cross(fw)
            hx, hy = shake(t, sk); tg = tg + rt_ * (dd * math.tan(hx)) + up_ * (dd * math.tan(hy))
        r0_, r1_ = E.get("롤", (0, 0)); roll = r0_ + (r1_ - r0_) * e
        c = {"loc": list(lo), "tgt": list(tg), "lens": ln, "컷": s_[4], "빛": LV, "사진밝기": ph, "롤": roll}
        if "초점" in E:                                                   # 랙 포커스: 앞 연주자 → 뒤 연주자 (컷 가운데쯤 0.6초 동안 옮김)
            a_, b_, fs_ = E["초점"]; da = (P(a_, 1.3) - lo).length; db = (P(b_, 1.2) - lo).length; k_ = ease((u - 0.35) / 0.3)
            c["초점"] = da + (db - da) * k_; c["조리개"] = fs_
        CAMS.append(c)
    json.dump({"fps": FPS, "장수": NF, "크기": [W_, H_], "노출": sc.view_settings.exposure, "연주자": POS, "빛": LIGHTS, "카메라": CAMS},
              open(os.path.join(outdir, "카메라표.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print(f"카메라표: {NF}장 ({TOT:.1f}초) → {outdir}/카메라표.json", flush=True)
    if "--미리보기" in a:
        os.makedirs(os.path.join(outdir, "미리"), exist_ok=True)
        for i in [int(v) for v in opt("--미리보기").split(",")]:
            c = CAMS[min(i, NF - 1)]; look(V(c["loc"]), V(c["tgt"]), c.get("롤", 0)); lens_dof(c)
            sc.render.filepath = os.path.join(outdir, "미리", f"{i:04d}.png"); bpy.ops.render.render(write_still=True); print("미리보기", i, c["컷"], flush=True)
    elif "--표만" not in a:
        os.makedirs(os.path.join(outdir, "bg"), exist_ok=True); cam.data.sensor_width = 36
        EMS = [(nd, nd.inputs["Strength"].default_value) for m_ in bpy.data.materials if m_.node_tree for nd in m_.node_tree.nodes if nd.type == "EMISSION"]
        for i in ([int(v) for v in opt("--장목록").split(",")] if opt("--장목록") else range(int(opt("--시작장", "0")), min(NF, int(opt("--끝장", str(NF)))))):
            c = CAMS[i]; look(V(c["loc"]), V(c["tgt"]), c.get("롤", 0)); lens_dof(c)
            for nd, s0 in EMS: nd.inputs["Strength"].default_value = s0 * c["사진밝기"]
            fp = os.path.join(outdir, "bg", f"{i:04d}.png")
            if os.path.exists(fp): continue
            sc.render.filepath = fp; bpy.ops.render.render(write_still=True); print("배경", i, flush=True)
    raise SystemExit
for shot in opt("--샷", "정면,가까이").split(","):
    cam.data.lens = C_["lens"]
    if shot == "정면": look(P0, P0 + F * 5)
    elif shot == "가까이": cam.data.lens = C_["lens"] * 1.45; look(P0, V((0, 0.8, 1.0)))
    elif shot == "다가감": look(P0 + F * 0.5, P0 + F * 5.5)
    elif shot.startswith("상체"):                       # 상체N: N번째 연주자 허리 위(85mm)
        t = ROOTS[int(shot[2:]) - 1].matrix_world.translation; cam.data.lens = 85; look(V((t.x * 0.8, t.y - 3.4, 1.45)), V((t.x, t.y, 1.25)))
    else: continue
    sc.render.filepath = os.path.join(outdir, f"트로트무대_{shot}.png"); bpy.ops.render.render(write_still=True); print("찍음", sc.render.filepath)
if opt("--저장"):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--저장"))); print("저장", opt("--저장"))
