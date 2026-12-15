"""걷기 학습: 사람이 옆으로 걷는 영상에서 걸음 박자·관절 각도 곡선을 재서 걷기 값(JSON)으로 저장 (사용자 2026-12-15 '이거보고 걷기학습해줘')

   .mp_venv/bin/python -I 실사3D/걷기학습.py <영상.mp4> <결과폴더> [--모델 models/pose_landmarker_heavy.task]

   ① MediaPipe Pose(Apache 2.0)로 한 장마다 몸 점 33개 → ② 전신이 다 보이는 장(어깨·엉덩이·발목·발끝이 잘 보임)만
   ③ 옆모습 평면 각도: 허벅지(엉덩관절)·무릎 굽힘·발 기울기(뒤꿈치→발끝)·위팔 흔들림·팔꿈치 굽힘·몸통 기울기, 발 높이(다리 길이 비율)
   ④ 두 발목 앞뒤 거리의 오르내림으로 걸음 주기를 찾아, 한 주기(오른발 디딤 → 다음 오른발 디딤)를 0~1 로 맞춰 평균 곡선
   결과: <폴더>/걷기값.json (박자·보폭 비율·곡선 21칸), 곡선.png(그래프), 점확인.jpg(점 찍은 장면 모음)
"""
import sys, os, json, math
import numpy as np, cv2
import mediapipe as mp

a = sys.argv[1:]
VID, OUT = a[0], a[1]
MODEL = a[a.index("--모델") + 1] if "--모델" in a else "models/pose_landmarker_heavy.task"
T_A = float(a[a.index("--시작초") + 1]) if "--시작초" in a else 0.0    # 영상의 이 구간만 (예: 앞 10초는 걷기, 뒤가 뛰기인 영상)
PART = "--부분" in a
T_B = float(a[a.index("--끝초") + 1]) if "--끝초" in a else 1e9
os.makedirs(OUT, exist_ok=True)

BO = mp.tasks.BaseOptions; PL = mp.tasks.vision.PoseLandmarker; PLO = mp.tasks.vision.PoseLandmarkerOptions
opt = PLO(base_options=BO(model_asset_path=MODEL), running_mode=mp.tasks.vision.RunningMode.VIDEO, num_poses=1,
          min_pose_detection_confidence=0.5, min_tracking_confidence=0.5)
cap = cv2.VideoCapture(VID); FPS = cap.get(cv2.CAP_PROP_FPS) or 24
W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
rows = []; thumbs = []
# 점 번호: 11·12 어깨, 13·14 팔꿈치, 15·16 손목, 23·24 엉덩이, 25·26 무릎, 27·28 발목, 29·30 뒤꿈치, 31·32 발끝 (홀수=왼쪽)
NEED = [11, 12, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32]
with PL.create_from_options(opt) as det:
    i = 0
    while True:
        ok, fr = cap.read()
        if not ok: break
        res = det.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)), int(i * 1000 / FPS))
        r = None
        if res.pose_landmarks and T_A <= i / FPS <= T_B:
            lm = res.pose_landmarks[0]
            p = np.array([[q.x * W, q.y * H, q.visibility] for q in lm])
            okk = lambda ks: all(p[k, 2] > (0.35 if PART else 0.6) and 0 < p[k, 0] < W and 0 < p[k, 1] < H for k in ks)
            full = okk(NEED) if not PART else okk([23, 24, 25, 26, 27, 28, 29, 30, 31, 32])   # --부분: 다리만 보여도 (뛰기 영상은 다리·상체를 따로 크게 찍음)
            arms_ok = all(p[k, 2] > 0.3 and 0 < p[k, 0] < W and 0 < p[k, 1] < H for k in [11, 12, 13, 14, 15, 16, 23, 24])   # 몸 뒤로 가린 먼 팔은 확신이 낮음
            r = dict(i=i, p=p[:, :2].tolist(), vis=p[:, 2].tolist(), full=bool(full), arms=bool(arms_ok))
            if i % 12 == 0:
                im = fr.copy()
                for k in range(11, 33):
                    cv2.circle(im, (int(p[k, 0]), int(p[k, 1])), 5, (0, 255, 0) if p[k, 2] > 0.6 else (0, 0, 255), -1)
                for s, e in [(11, 13), (13, 15), (12, 14), (14, 16), (11, 23), (12, 24), (23, 25), (25, 27), (24, 26), (26, 28), (27, 29), (29, 31), (28, 30), (30, 32)]:
                    cv2.line(im, (int(p[s, 0]), int(p[s, 1])), (int(p[e, 0]), int(p[e, 1])), (255, 255, 0), 2)
                cv2.putText(im, f"{i} {'FULL' if full else '-'}", (20, 50), 0, 1.5, (0, 0, 255), 3)
                thumbs.append(cv2.resize(im, (384, 216)))
        rows.append(r); i += 1
N = len(rows)
if thumbs:
    while len(thumbs) % 5: thumbs.append(np.zeros_like(thumbs[0]))
    cv2.imwrite(f"{OUT}/점확인.jpg", np.vstack([np.hstack(thumbs[j:j + 5]) for j in range(0, len(thumbs), 5)]))

# 걷는 방향(화면 오른쪽 +1 / 왼쪽 -1): 코가 엉덩이보다 어느 쪽에 있는지
def ang_from_down(v):   # 아래(+y 화면)에서 앞쪽으로 기운 각도(도), 앞 = 걷는 방향
    return math.degrees(math.atan2(v[0] * DIR, v[1]))
def angle3(a_, b_, c_):  # b 에서 꺾인 각도(펴면 0)
    u = a_ - b_; w = c_ - b_
    return 180 - math.degrees(math.acos(np.clip(u @ w / (np.linalg.norm(u) * np.linalg.norm(w) + 1e-9), -1, 1)))
# 옆모습에선 왼·오른쪽이 가끔 뒤바뀜 → 앞 장과 이어지게 다리(엉덩이~발끝)·팔을 따로 바로잡음
LEGP = [(23, 24), (25, 26), (27, 28), (29, 30), (31, 32)]; ARMP = [(11, 12), (13, 14), (15, 16)]
prev = None
for r in rows:
    if not r or not r["full"]: prev = None; continue
    p = np.array(r["p"])
    if prev is not None:
        for grp in (LEGP[1:], ARMP):
            same = sum(np.linalg.norm(p[l_] - prev[l_]) + np.linalg.norm(p[r_] - prev[r_]) for l_, r_ in grp)
            swap = sum(np.linalg.norm(p[l_] - prev[r_]) + np.linalg.norm(p[r_] - prev[l_]) for l_, r_ in grp)
            if swap < 0.6 * same:
                for l_, r_ in grp: p[[l_, r_]] = p[[r_, l_]]
    r["p"] = p.tolist(); prev = p
feat = []
for r in rows:
    if not r or not r["full"]: feat.append(None); continue
    p = np.array(r["p"])
    hip = (p[23] + p[24]) / 2; sh = (p[11] + p[12]) / 2
    DIR = 1 if (p[31, 0] + p[32, 0]) > (p[29, 0] + p[30, 0]) else -1   # 걷는 쪽 = 발끝 쪽
    legL = np.linalg.norm(p[23] - p[25]) + np.linalg.norm(p[25] - p[27])
    legR = np.linalg.norm(p[24] - p[26]) + np.linalg.norm(p[26] - p[28])
    LEG = (legL + legR) / 2
    ARMS = r.get("arms", True)
    f = dict(i=r["i"], dir=DIR, leg_px=LEG, trunk=ang_from_down(hip - sh) * -1 if ARMS else None)   # 몸통: + 면 앞으로 숙임
    floor = max(p[29, 1], p[30, 1], p[31, 1], p[32, 1])
    for sd, (S, E, Wr, Hp, K, A, He, T) in {"L": (11, 13, 15, 23, 25, 27, 29, 31), "R": (12, 14, 16, 24, 26, 28, 30, 32)}.items():
        f[f"hip_{sd}"] = ang_from_down(p[K] - p[Hp])            # 허벅지: + 면 앞으로
        f[f"knee_{sd}"] = angle3(p[Hp], p[K], p[A])             # 무릎 굽힘
        hv = p[T] - p[He]                                       # 발: 뒤꿈치→발끝, + 면 발끝이 위(앞꿈치 듦), - 면 뒤꿈치 듦
        f[f"foot_{sd}"] = math.degrees(math.atan2(-hv[1], hv[0] * DIR))
        f[f"arm_{sd}"] = ang_from_down(p[E] - p[S]) if ARMS else None           # 위팔: + 면 앞으로
        f[f"elbow_{sd}"] = angle3(p[S], p[E], p[Wr]) if ARMS else None
        f[f"heelz_{sd}"] = (floor - p[He, 1]) / LEG             # 뒤꿈치 높이(다리 길이 비율)
        f[f"toez_{sd}"] = (floor - p[T, 1]) / LEG
        f[f"ankx_{sd}"] = p[A, 0] * DIR / LEG                   # 발목 앞뒤 자리(다리 길이 비율)
    f["hipy"] = -hip[1] / LEG
    feat.append(f)

idx = [k for k, f in enumerate(feat) if f]
print(f"전체 {N}장, 전신 보임 {len(idx)}장")
# 이어진 구간(컷이 바뀌면 끊김)
segs = []; cur = []
for k in idx:
    if cur and (k - cur[-1] > 2 or abs(feat[k]["leg_px"] - feat[cur[-1]]["leg_px"]) > 0.15 * feat[k]["leg_px"]): segs.append(cur); cur = []
    cur.append(k)
if cur: segs.append(cur)
segs = [s for s in segs if len(s) >= 18]
print("구간:", [(s[0], s[-1]) for s in segs])
if "--보기" in a:
    for s in segs: print([round(feat[k]["ankx_R"] - feat[k]["ankx_L"], 2) for k in s]); print([round(feat[k]["knee_R"]) for k in s]); print([round(feat[k]["knee_L"]) for k in s])

# 디딤 순간 = 두 발목 앞뒤 거리가 가장 벌어진 때(+최고 = 오른발 앞으로 디딤, -최저 = 왼발 디딤).
# 반 주기(오른발 디딤→왼발 디딤 = 0~0.5, 왼발 디딤→오른발 디딤 = 0.5~1)마다 따로 늘여 맞춰 평균 (전신 구간이 짧아도 쓸 수 있게)
KEYS = ["hip_L", "hip_R", "knee_L", "knee_R", "foot_L", "foot_R", "arm_L", "arm_R", "elbow_L", "elbow_R", "heelz_L", "heelz_R", "toez_L", "toez_R", "trunk", "hipy"]
G = np.linspace(0, 1, 21); GH = [np.linspace(0, 0.5, 11), np.linspace(0.5, 1, 11)]
half = {0: {k: [] for k in KEYS}, 1: {k: [] for k in KEYS}}; per = []; stride = []
LEGK = ["hip", "knee", "foot", "heelz", "toez"]; ARMK = ["arm", "elbow"]
for s in segs:
    # 디딤 = 두 발목 앞뒤 간격(|d|)이 가장 벌어진 순간. 왼·오른 이름은 다리가 엇갈릴 때 뒤바뀌기 쉬워 쓰지 않고,
    # 디딤마다 '앞에 있던 발(A, 디딘 발)'이 다음 디딤에서 '뒤 발'이 되도록 발목 자리로 매 장 A·B 를 가림
    xr = np.array([feat[k]["ankx_R"] for k in s]); xl = np.array([feat[k]["ankx_L"] for k in s])
    ad = np.abs(xr - xl); ad_s = np.convolve(ad, np.ones(3) / 3, mode="same")
    pk = [j for j in range(1, len(ad) - 1) if ad_s[j] >= ad_s[max(0, j - 3):j + 4].max() - 1e-9 and ad[j] > 0.3]
    pk = [j for k_, j in enumerate(pk) if k_ == 0 or j - pk[k_ - 1] >= 4]
    for j0, j1 in zip(pk, pk[1:]):
        if not 4 <= j1 - j0 <= 22: continue
        fA0 = max(xr[j0], xl[j0]); bA1 = min(xr[j1], xl[j1])          # A: 앞(디딤) → 뒤
        bB0 = min(xr[j0], xl[j0]); fB1 = max(xr[j1], xl[j1])          # B: 뒤 → 앞
        # 가운데(엇갈리는 때)는 위치로 못 가림 → 엇갈리기 전 반은 처음 이름, 뒤 반은 끝 이름을 기준으로, 앞뒤 이름이 다르면 가장 헷갈리는 때(간격 최소)에 바꿈
        A0 = "R" if xr[j0] >= xl[j0] else "L"; A1 = "R" if xr[j1] <= xl[j1] else "L"
        jm = j0 + int(np.argmin(ad[j0:j1 + 1]))
        seq = []
        for j in range(j0, j1 + 1):
            A = A0 if (A0 == A1 or j < jm) else A1
            seq.append((A, "L" if A == "R" else "R"))
        per.append(j1 - j0); stride.append(ad[j0] + ad[j1])
        uu = np.linspace(0, 1, j1 - j0 + 1)
        for k in KEYS:
            base_ = k.rsplit("_", 1)[0]
            if k in ("trunk", "hipy"): v = [feat[s[j]][k] for j in range(j0, j1 + 1)]; tgt = [0]
            elif base_ in LEGK + ARMK and k.endswith("_R"): # A 다리 → 0~0.5, B 다리 → 0.5~1 (한 다리 곡선을 바로 만듦)
                v = None
                for hh, which in ((0, 0), (1, 1)):
                    if base_ in ARMK:                                          # 팔 이름은 다리와 따로 뒤바뀔 수 있음 → 디딜 때 같은 쪽 팔은 뒤(-)에 있는 쪽
                        if any(feat[s[j]]["arm_R"] is None for j in (j0, j1)): continue
                        aA = "R" if feat[s[j0]]["arm_R"] < feat[s[j0]]["arm_L"] else "L"
                        lab = aA if which == 0 else ("L" if aA == "R" else "R")
                        vv = [feat[s[j]][f"{base_}_{lab}"] for j in range(j0, j1 + 1)]
                    else:
                        vv = [feat[s[j]][f"{base_}_{seq[j - j0][which]}"] for j in range(j0, j1 + 1)]
                    if any(x is None for x in vv): continue
                    vv = np.array(vv)
                    half[hh][base_ + "_X"].append(np.interp(np.linspace(0, 1, 11), uu, vv)) if base_ + "_X" in half[hh] else half[hh].setdefault(base_ + "_X", [np.interp(np.linspace(0, 1, 11), uu, vv)])
                continue
            else: continue
            if any(x is None for x in v): continue
            half[0 if len(half[0][k]) <= len(half[1][k]) else 1][k].append(np.interp(np.linspace(0, 1, 11), uu, np.array(v)))
print("반 주기(장 수):", per)
mean = {}
for k in list(half[0].keys()):
    if k in ("trunk", "hipy"):
        allh = half[0][k] + half[1][k]
        if allh: v = np.mean(allh, axis=0); mean[k] = (v - v.mean()).round(3).tolist() if k == "hipy" else v.round(3).tolist()
    elif k.endswith("_X") and half[0].get(k) and half[1].get(k):
        h0 = np.mean(half[0][k], axis=0); h1 = np.mean(half[1][k], axis=0)
        v = np.concatenate([h0, h1[1:]]); v[10] = (h0[-1] + h1[0]) / 2; v[0] = v[20] = (h0[0] + h1[-1]) / 2
        mean[k] = v.round(2).tolist()
curves = {k: [] for k in KEYS}
cycles = per
# 왼·오른쪽을 반 주기 밀어 합쳐 한 다리 곡선(오른발 디딤 = 0)
def merge(k):
    return mean.get(f"{k}_X")
# 팔이 다리와 함께 안 찍힌 영상(뛰기: 상체만 크게 찍은 컷)은 상체 컷에서 팔 흔들 폭·팔꿈치 각도만 재서 곡선을 만듦(디딜 때 같은 쪽 팔이 가장 뒤)
if not mean.get("arm_X"):
    av = []; ev = []
    for r in rows:
        if not r: continue
        p = np.array(r["p"]); v_ = np.array(r["vis"])
        if not all(v_[k] > 0.5 and 0 < p[k, 0] < W and 0 < p[k, 1] < H for k in (0, 11, 12, 13, 14, 15, 16)): continue
        hip_ = (p[23] + p[24]) / 2; DIR = 1 if p[0, 0] > (p[11, 0] + p[12, 0]) / 2 - 0 else -1
        for S, E, Wr in ((11, 13, 15), (12, 14, 16)):
            av.append(ang_from_down(p[E] - p[S])); ev.append(angle3(p[S], p[E], p[Wr]))
    if len(av) > 20:
        lo, hi = np.percentile(av, 8), np.percentile(av, 92); mid = (lo + hi) / 2; amp = (hi - lo) / 2
        el = float(np.median(ev)); eamp = (np.percentile(ev, 90) - np.percentile(ev, 10)) / 4
        mean["arm_X"] = [round(mid - amp * math.cos(2 * math.pi * g), 2) for g in G]
        mean["elbow_X"] = [round(el - eamp * math.cos(2 * math.pi * g), 2) for g in G]
        print(f"팔(상체 컷 {len(av) // 2}장에서): 흔들기 {lo:.0f}°~{hi:.0f}°, 팔꿈치 {el:.0f}°")
out = dict(
    출처=os.path.basename(VID), 장수=N, 초당장수=FPS, 반주기수=len(per),
    주기_초=round(float(np.median(per)) * 2 / FPS, 3) if per else None,
    한걸음_초=round(float(np.median(per)) / FPS, 3) if per else None,
    두발목_최대간격_다리비=round(float(np.median(stride)) / 2, 3) if stride else None,
    설명="곡선은 오른발 디딤(0)에서 다음 오른발 디딤(1)까지 21칸. 각도는 도: hip 허벅지 앞+, knee 굽힘, foot 앞꿈치 듦+/뒤꿈치 듦-, arm 위팔 앞+, elbow 굽힘, trunk 앞 숙임+. heelz/toez/hipy 는 다리 길이 비율",
    한다리=dict((k, merge(k)) for k in ["hip", "knee", "foot", "arm", "elbow", "heelz", "toez"]),
    곡선=mean)
json.dump(out, open(f"{OUT}/걷기값.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: out[k] for k in ["반주기수", "주기_초", "한걸음_초", "두발목_최대간격_다리비"]}, ensure_ascii=False))
try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 4, figsize=(16, 7))
    for axx, k in zip(ax.flat, ["hip", "knee", "foot", "arm", "elbow", "heelz", "toez"]):
        for c in curves.get(f"{k}_R", []): axx.plot(G, c, color="0.8")
        if out["한다리"][k]: axx.plot(G, out["한다리"][k], "r", lw=2)
        axx.set_title(k)
    if "trunk" in mean: ax.flat[7].plot(G, mean["trunk"], label="trunk"); ax.flat[7].plot(G, np.array(mean["hipy"]) * 100, label="hipy×100"); ax.flat[7].legend()
    plt.tight_layout(); plt.savefig(f"{OUT}/곡선.png", dpi=70)
except Exception as e: print("그래프 생략", e)
