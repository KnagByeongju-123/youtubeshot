"""트로트 밴드 — 해 질 녘 안뜰정원 3D 무대 (사용자 2026-12-14 '저장된 안뜰정원으로 해줘'·'시간대는 저녁노을지는 때'·'여러곳에 연주자 배치')
   트로트무대.py(사진 한 장 무대)를 대신함: 산미겔_안뜰정원.py 로 안뜰을 지은 뒤(--노을 --밴드) 진짜 3D 안에서 카메라가 자유롭게 움직임
   → 결과폴더/카메라표.json(트롯공통.py 가 읽는 같은 꼴: 장마다 카메라·연주자 자리·빛) + 결과폴더/bg/####.png(연주자 없는 안뜰)
   연주자는 저마다의 도구가 같은 카메라표로 따로 찍고(투명 바탕·그림자 받는 바닥) 트롯합성.py 가 겹침 — 찍기.sh 와 같은 흐름
   연주자 자리 = 산미겔_안뜰정원.py 의 SPOTS(둘레 2.3m 안에 화분 없음), 모두 앞마당(2, -2) 쪽을 봄
   촬영(사용자 2026-12-06 렌즈 12~135mm·드론·FPV·크레인, 2026-12-09 사람은 허리 위 상체까지만): 드론 진입 → 연주자마다 돌기·푸시·크레인
     → 분수를 도는 FPV → 크래시에 위에서 내려다보며 돎 → 드론으로 높이 빠지며 끝
   사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/안뜰무대.py -- <곡.json> <결과폴더>
         [--크기 960x540] [--샘플 16] [--시작장 0 --끝장 N] [--장목록 10,200] [--표만]"""
import bpy, math, os, sys, json
from mathutils import Vector as V, Quaternion

a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
SONG, outdir = a[0], os.path.abspath(a[1]); os.makedirs(outdir, exist_ok=True)
W_, H_ = (int(x) for x in opt("--크기", "960x540").split("x"))
HERE = os.path.dirname(os.path.abspath(__file__))
# ── 안뜰 짓기(해 질 녘 + 연주자 자리 비움)
G = {"__name__": "안뜰"}
sys.argv = ["안뜰", "--", os.path.join(outdir, "_안뜰.png"), "--노을", "--밴드", "--그리지않음", "--크기", f"{W_}x{H_}", "--샘플", opt("--샘플", "16")]
try: exec(open(os.path.join(HERE, "산미겔_안뜰정원.py"), encoding="utf-8").read(), G)
except SystemExit: pass
sc = bpy.context.scene; cam = G["cam"]; SPOTS = G["SPOTS"]
sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(opt("--노출", "0.0"))
cam.data.sensor_width = 36; cam.data.clip_start = 0.05; cam.data.clip_end = 300
VIEW = V((2.0, -2.0, 0))
POS = {}
for k, (x, y) in SPOTS.items():
    d = VIEW - V((x, y, 0)); POS[k] = (x, y, round(math.degrees(math.atan2(d.x, -d.y)), 1))

# ── 연주자 층에 쓸 빛(배경과 맞춤): 연주자마다 앞 옆 위에서 등불 같은 따뜻한 키 + 하늘의 차가운 보조 + 노을 쪽 주황 윤곽
LIGHTS = []
def light(nm, kind, loc, aim, power, color, size=1.0, spot=None):
    LIGHTS.append({"이름": nm, "종류": kind, "자리": list(loc), "봄": list(aim), "세기": power, "색": list(color), "크기": size, "퍼짐": spot})
KB = float(opt("--키", "1.0"))
for k, (x, y, r) in POS.items():
    f = V((math.sin(math.radians(r)), -math.cos(math.radians(r)), 0)); s = V((f.y, -f.x, 0))   # 앞·오른쪽
    face = V((x, y, 1.4))
    light(f"키_{k}", "AREA", face + f * 2.0 + s * 1.6 + V((0, 0, 1.4)), face, 260 * KB, (1.0, 0.66, 0.38), size=1.2)
    light(f"보조_{k}", "AREA", face + f * 2.2 - s * 2.0 + V((0, 0, 0.4)), face, 70 * KB, (0.62, 0.72, 1.0), size=2.0)
    light(f"윤곽_{k}", "SPOT", face - f * 2.0 - s * 1.2 + V((0, 0, 1.0)), face, 500 * KB, (1.0, 0.5, 0.25), spot=35)

# ── 촬영표
J = json.load(open(SONG, encoding="utf-8")); FPS = 24; BAR = J["마디초"]; LEAD = J["앞"]; BEAT = 60 / J["빠르기"]
TOT = LEAD + len(J["코드"]) * BAR + 3.2; NF = int(math.ceil(TOT * FPS))
def bar(b): return LEAD + b * BAR
def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def P(nm, z=1.25): x, y, _ = POS[nm]; return V((x, y, z))
def MID(*ns): return sum((P(n) for n in ns), V((0, 0, 0))) / len(ns)
def FWD(nm): r = math.radians(POS[nm][2]); return V((math.sin(r), -math.cos(r), 0))
def around(nm, dist, h, deg, z=1.25):
    """연주자 nm 앞쪽 기준 deg° 돌아간 곳, 거리 dist, 높이 h"""
    f = FWD(nm); c, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    d = V((f.x * c - f.y * s_, f.x * s_ + f.y * c, 0)); return P(nm, 0) + d * dist + V((0, 0, h))
FOUNT = V((2.0, 9.5, 1.2))
def orbit(cen, rad, h, d0, d1):   # 가운데 cen 둘레를 d0°→d1° 도는 길
    return lambda u: cen.to_2d().to_3d() + V((rad * math.cos(math.radians(d0 + (d1 - d0) * u)), rad * math.sin(math.radians(d0 + (d1 - d0) * u)), h))
def line(p0, p1): return lambda u: V(p0).lerp(V(p1), u)
def fix(p): return lambda u: V(p)
H = 0.3
#   (시작초, 끝초, 카메라 길(u→자리), 보는 곳 (처음, 끝), 화면 세로 높이 m (처음, 끝) 또는 ("렌즈", mm, mm), 이름, 덧붙임)
#   화면 세로 높이 1.2m 쯤 = 허리 위 상체(사용자 2026-12-09: 그보다 가까이 들어가지 않음)
S = [
    (0.0, bar(1.5), line((2.0, -5.5, 9.0), (2.0, 2.0, 4.2)), (FOUNT, V((1.6, 12.5, 1.2))), ("렌즈", 16, 20), "드론 진입", {"롤": (-6, 0)}),
    (bar(1.5), bar(2.5), lambda u: around("아코디언", 2.7, 1.55, -40 + 45 * u), (P("아코디언", 1.3), P("아코디언", 1.3)), (1.4, 1.2), "아코디언 돌기", {"흔들": H}),
    (bar(2.5), bar(3.25), lambda u: around("아코디언", 3.0, 1.5 + 2.2 * u, 25), (P("아코디언", 1.3), MID("아코디언", "드럼")), (1.4, 3.6), "크레인 올라 드럼까지", {}),
    (bar(3.25), bar(4), line((-3.5, 1.0, 4.6), (-2.5, 1.5, 4.0)), (V((2.0, 11.5, 1.0)), V((2.0, 11.5, 1.0))), ("렌즈", 18, 18), "안뜰 넓게", {"롤": (-4, 0)}),
    (bar(4), bar(5), line(around("드럼", 3.4, 1.7, 0), around("드럼", 2.9, 1.65, 0)), (P("드럼", 1.05), P("드럼", 1.05)), (1.5, 1.25), "드럼 펀치", {"펀치": 0.35, "흔들": 1.0}),
    (bar(5), bar(6), lambda u: around("일렉", 2.8, 1.45, 55 - 50 * u), (P("일렉", 1.25), P("일렉", 1.25)), (1.35, 1.2), "일렉 옆 달리", {"롤": (4, 1), "흔들": H}),
    (bar(6), bar(7), line(around("베이스", 4.2, 1.5, -15), around("베이스", 3.0, 1.5, -10)), (P("베이스", 1.25), P("베이스", 1.25)), (1.6, 1.2), "베이스 푸시", {"롤": (-5, -2), "흔들": H}),
    (bar(7), bar(8), lambda u: around("건반", 2.9, 2.6 - 1.1 * u, 30), (P("건반", 1.15), P("건반", 1.2)), (1.5, 1.2), "건반 크레인 내려옴", {"흔들": H}),
    (bar(8), bar(9), orbit(FOUNT, 4.1, 2.9, 260, 400), None, ("렌즈", 14, 14), "FPV 분수 돌기", {"FPV": 1}),
    (bar(9), bar(10), fix(around("건반", 2.7, 1.5, -35)), (P("건반", 1.2), P("건반", 1.2)), ("렌즈", 50, 50), "초점 건반→드럼", {"초점": ("건반", "드럼", 2.0), "보는곳끝": MID("건반", "드럼"), "흔들": H}),
    (bar(10), bar(11), line((-4.6, 7.0, 1.7), (-4.3, 8.4, 1.8)), (MID("아코디언", "건반"), MID("아코디언", "건반")), ("렌즈", 24, 28), "왼쪽 두 사람", {"롤": (-5, -2), "흔들": H}),
    (bar(11), bar(11.5), line((2.0, 1.2, 3.4), (2.0, 1.8, 3.2)), (V((2.0, 12.0, 1.0)), V((2.0, 12.0, 1.0))), ("렌즈", 20, 20), "넘김 앞 넓게", {"흔들": H}),
    (bar(11.5), bar(12), line(around("드럼", 4.0, 1.9, 8), around("드럼", 3.0, 1.75, 5)), (P("드럼", 1.05), P("드럼", 1.05)), (1.9, 1.25), "드럼 넘김 줌", {"흔들": 0.5}),
    (bar(12), bar(13), lambda u: V((2.0 + 0.3 * math.cos(u * 2.0), 9.5 + 0.3 * math.sin(u * 2.0), 13.0 - 2.5 * u)), (V((2.0, 9.6, 0.0)), V((2.0, 9.6, 0.0))), ("렌즈", 16, 18), "크래시 위에서 돎", {"펀치": 0.3, "흔들": 0.8, "롤": (0, 120)}),
    (bar(13), bar(14), line(around("일렉", 3.6, 1.2, -25), around("일렉", 2.8, 1.3, -20)), (P("일렉", 1.3), P("일렉", 1.3)), (1.5, 1.2), "일렉 낮게 푸시 더치", {"롤": (-6, -3), "흔들": H}),
    (bar(14), bar(15), line((4.0, 1.0, 1.8), (3.6, 1.6, 1.9)), (MID("일렉", "베이스"), MID("일렉", "베이스")), ("렌즈", 24, 26), "오른쪽 두 사람", {"롤": (4, 1), "흔들": H}),
    (bar(15), bar(16), lambda u: around("드럼", 3.1, 1.7, -35 + 25 * u), (P("드럼", 1.05), P("드럼", 1.05)), (1.4, 1.25), "드럼 돌기", {"흔들": H}),
    (bar(16), bar(17), fix(around("아코디언", 3.6, 1.7, 40)), (P("드럼", 1.1), P("아코디언", 1.3)), (1.5, 1.3), "드럼→아코디언 쓸기", {"쓸기": 0.35, "흔들": H}),
    (bar(17), bar(18), line((-4.4, 9.0, 1.7), (-4.0, 11.0, 2.2)), (MID("아코디언", "건반"), MID("아코디언", "건반")), ("렌즈", 22, 22), "왼쪽 크레인", {"롤": (2, 5), "흔들": H}),
    (bar(18), bar(19), lambda u: around("베이스", 2.9, 1.5, 30 - 55 * u), (P("베이스", 1.25), P("베이스", 1.25)), (1.3, 1.2), "베이스 돌기", {"흔들": H}),
    (bar(19), bar(19.5), fix(around("건반", 2.8, 1.6, 10)), (P("건반", 1.2), P("건반", 1.2)), (1.3, 1.2), "건반", {"흔들": H}),
    (bar(19.5), bar(20), line(around("드럼", 3.8, 1.8, -5), around("드럼", 2.9, 1.7, -5)), (P("드럼", 1.05), P("드럼", 1.05)), (1.9, 1.25), "드럼 넘김 푸시", {"흔들": 0.5}),
    (bar(20), bar(21), line((2.0, 3.0, 1.8), (2.0, 1.0, 5.5)), (V((2.0, 11.0, 1.2)), V((2.0, 11.0, 0.8))), ("렌즈", 18, 16), "끝 크래시 크레인", {"펀치": 0.3, "흔들": 1.0, "롤": (-3, 2)}),
    (bar(21), TOT, line((2.0, 1.0, 5.5), (2.0, -6.0, 10.5)), (V((2.0, 11.0, 0.8)), V((2.0, 10.0, 0.5))), ("렌즈", 16, 16), "드론 빠지며 끝", {})]
def shake(t, deg):
    r = math.radians(deg)
    return (r * (0.6 * math.sin(2 * math.pi * 0.9 * t + 1.3) + 0.3 * math.sin(2 * math.pi * 2.3 * t + 0.2) + 0.1 * math.sin(2 * math.pi * 5.1 * t)),
            r * (0.6 * math.sin(2 * math.pi * 0.7 * t + 2.1) + 0.3 * math.sin(2 * math.pi * 1.9 * t + 0.9) + 0.1 * math.sin(2 * math.pi * 4.3 * t + 1.0)))
def lighting(t):   # 전주 = 아코디언만 밝게, 크래시·넘김 = 그 연주자 키가 잠깐 세짐
    b_ = (t - LEAD) / BEAT / 4; LV = {}
    for nm in POS:
        k = 1.0 if (b_ >= 4 or nm == "아코디언" or b_ < -0.2) else 0.55 + 0.45 * ease((b_ - 3.5) / 0.5)
        if nm == "드럼" and (11.75 <= b_ < 12.1 or 19.75 <= b_ < 20.1): k = 1.3
        for p in ("키_", "보조_", "윤곽_"): LV[p + nm] = [k, None]
    return LV
UP = V((0, 0, 1)); CAMS = []
for i in range(NF):
    t = i / FPS; s_ = next((q for q in S if q[0] <= t < q[1]), S[-1]); u = (t - s_[0]) / max(1e-3, s_[1] - s_[0]); e = ease(u); E = s_[6]; dt_ = t - s_[0]
    lo = s_[2](e if "FPV" not in E else u)
    if "FPV" in E:                                                          # FPV: 가는 쪽을 보며 안쪽으로 기울어 돎, 조금 아래를 봄
        nx = s_[2](min(1.0, u + 0.02)); d = nx - lo if (nx - lo).length > 1e-4 else V((1, 0, 0))
        tg = lo + d.normalized() * 6 + (FOUNT - lo).normalized() * 2.2 - V((0, 0, 1.6)); roll = -18.0
    else:
        t0, t1 = s_[3]
        if "보는곳끝" in E: t1 = E["보는곳끝"]; tg = t0.lerp(t1, ease((u - 0.35) / 0.3))
        elif "쓸기" in E: tg = t0.lerp(t1, ease(dt_ / (E["쓸기"] * (s_[1] - s_[0]))))
        else: tg = t0.lerp(t1, e)
        r0_, r1_ = E.get("롤", (0, 0)); roll = r0_ + (r1_ - r0_) * e
    fh = s_[4]
    if fh[0] == "렌즈": ln = fh[1] + (fh[2] - fh[1]) * e
    else:
        fh_ = math.exp(math.log(fh[0]) * (1 - e) + math.log(fh[1]) * e)
        ln = (tg - lo).length * 20.25 / fh_                              # 화면 세로 높이 → 렌즈(세로 센서 20.25mm)
    if "펀치" in E: ln *= 1 + E["펀치"] * math.exp(-dt_ / 0.3)
    sk = E.get("흔들", 0.0) * (1 + (2.5 * math.exp(-dt_ / 0.35) if "펀치" in E else 0))
    if sk:
        fw = (tg - lo); dd = fw.length; fw.normalize(); rt_ = fw.cross(UP).normalized(); up_ = rt_.cross(fw)
        hx, hy = shake(t, sk); tg = tg + rt_ * (dd * math.tan(hx)) + up_ * (dd * math.tan(hy))
    c = {"loc": list(lo), "tgt": list(tg), "lens": ln, "컷": s_[5], "빛": lighting(t), "사진밝기": 1.0, "롤": roll}
    if "초점" in E:
        a_, b_, fs_ = E["초점"]; da = (P(a_, 1.3) - lo).length; db = (P(b_, 1.2) - lo).length; k_ = ease((u - 0.35) / 0.3)
        c["초점"] = da + (db - da) * k_; c["조리개"] = fs_
    CAMS.append(c)
json.dump({"fps": FPS, "장수": NF, "크기": [W_, H_], "노출": sc.view_settings.exposure, "세계": [0.55, 0.62, 0.85, 0.35], "연주자": POS, "빛": LIGHTS, "카메라": CAMS},
          open(os.path.join(outdir, "카메라표.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(f"카메라표: {NF}장 ({TOT:.1f}초), 연주자 {POS} → {outdir}/카메라표.json", flush=True)
if "--표만" in a: raise SystemExit
# 연주자 자리 표시(--자리 로 만든 빨간 기둥)는 배경에서 뺌
for o in list(sc.objects):
    if o.name.startswith("Cylinder"): o.hide_render = True
os.makedirs(os.path.join(outdir, "bg"), exist_ok=True)
for i in ([int(v) for v in opt("--장목록").split(",")] if opt("--장목록") else range(int(opt("--시작장", "0")), min(NF, int(opt("--끝장", str(NF)))))):
    c = CAMS[i]; fp = os.path.join(outdir, "bg", f"{i:04d}.png")
    if os.path.exists(fp): continue
    cam.location = c["loc"]; cam.rotation_euler = ((V(c["tgt"]) - V(c["loc"])).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), math.radians(c["롤"]))).to_euler()
    cam.data.lens = c["lens"]; cam.data.dof.use_dof = "초점" in c
    if "초점" in c: cam.data.dof.focus_distance = c["초점"]; cam.data.dof.aperture_fstop = c["조리개"]
    sc.render.filepath = fp; bpy.ops.render.render(write_still=True); print("배경", i, c["컷"], flush=True)
