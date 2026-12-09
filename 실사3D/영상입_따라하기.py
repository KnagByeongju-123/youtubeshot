"""말하는 얼굴 영상(MuseTalk 등) → 3D 인물 입 움직임 값 (A안, 사용자 2026-12-09 'MuseTalk 영상을 3D 로')
   MediaPipe 얼굴 표정 값(ARKit 52가지 이름, Apache-2.0)을 1/25초마다 재서 → 3D 모델 모양 키 값으로 옮김 → 야외_오르빗.py --입 에 넣는 json
   글자 → 입 모양 표를 거치지 않고, 영상 속 입 움직임을 매 순간 그대로 따라 함

   사용: models/musetalk/.venv/bin/python -I 실사3D/영상입_따라하기.py <말하는영상.mp4> <결과.json> [--시작 0.5] [--세기 1.0] [--부드럽게 3] [--보기 <그래프.png>]
     --시작: 3D 영상에서 말이 시작되는 초 (립싱크.py 와 같게 소리를 그만큼 늦춰 붙임)
     --세기: 입 벌림 전체 배율,  --부드럽게: 몇 장 평균 (MuseTalk 떨림 줄이기)
   결과: {"fps":24, "names":[모양 키 이름…], "frames":[[값…], …]}  — 첫 칸 MouthOpen (고개 끄덕임 세기에도 쓰임)
   기준값: 영상에서 입을 가장 다문 장면들(입 벌림 하위 10%)의 값을 '쉼'으로 보고 뺌 → 사진 얼굴에 원래 있던 미소·벌림은 0"""
import json, os, sys
import cv2, numpy as np
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision

a = sys.argv[1:]
if len(a) < 2: print(__doc__); sys.exit(1)
def opt(k, d): return a[a.index(k) + 1] if k in a else d
src, out = a[0], a[1]
START, GAIN, SMOOTH = float(opt("--시작", "0.5")), float(opt("--세기", "1.0")), int(opt("--부드럽게", "3"))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TASK = os.path.join(ROOT, "models/mediapipe/face_landmarker.task")
if not os.path.exists(TASK):          # 얼굴 편집기 아티팩트에 담아 둔 모델(깃에 있음)을 풀어 씀
    import base64; os.makedirs(os.path.dirname(TASK), exist_ok=True)
    open(TASK, "wb").write(base64.b64decode(open(os.path.join(ROOT, "실사3D/얼굴편집기/mp/face_landmarker.b64.txt")).read()))

det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=mpt.BaseOptions(model_asset_path=TASK), output_face_blendshapes=True, num_faces=1, running_mode=vision.RunningMode.IMAGE))
cap = cv2.VideoCapture(src); fps_in = cap.get(cv2.CAP_PROP_FPS) or 25.0
rows, names = [], None
while True:
    ok, fr = cap.read()
    if not ok: break
    r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)))
    if not r.face_blendshapes: rows.append(None); continue
    bs = r.face_blendshapes[0]; names = names or [b.category_name for b in bs]
    rows.append([b.score for b in bs])
if names is None: sys.exit("영상에서 얼굴을 못 찾음")
last = None
for i, rw in enumerate(rows):               # 못 찾은 장은 앞 장 값
    if rw is None: rows[i] = last or [0.0] * len(names)
    last = rows[i]
B = np.array(rows); ix = {n: k for k, n in enumerate(names)}
g = lambda *ns: np.mean([B[:, ix[n]] for n in ns], axis=0)
raw = {"jaw": g("jawOpen"), "stretch": g("mouthStretchLeft", "mouthStretchRight"), "smile": g("mouthSmileLeft", "mouthSmileRight"),
       "pucker": g("mouthPucker"), "funnel": g("mouthFunnel"), "press": g("mouthPressLeft", "mouthPressRight"), "close": g("mouthClose"),
       "lowerdown": g("mouthLowerDownLeft", "mouthLowerDownRight"), "upperup": g("mouthUpperUpLeft", "mouthUpperUpRight")}
rest = raw["jaw"] <= np.quantile(raw["jaw"], 0.10)          # 가장 다문 장면들 = 쉼
d = {k: np.clip(v - np.median(v[rest]), 0, None) for k, v in raw.items()}
if SMOOTH > 1:
    ker = np.ones(SMOOTH) / SMOOTH
    d = {k: np.convolve(np.pad(v, (SMOOTH // 2, SMOOTH - 1 - SMOOTH // 2), mode="edge"), ker, mode="valid") for k, v in d.items()}
# MediaPipe 값(0~1) → 이 모델 모양 키 (배율: MuseTalk 는 입을 작게 벌려 jawOpen 최고 약 0.22 → 입 모양 표 방식 최고(약 1.0)에 맞춤, 2026-12-09) (MPFB 표정키 MouthOpen·MouthWide·… , 키가 없는 모델에선 야외_오르빗 이 그냥 건너뜀)
keys = {
    "MouthOpen":        np.clip(GAIN * 4.5 * d["jaw"], 0, 1),
    "AU_25_LipsPart":   np.clip(GAIN * 3.0 * (d["lowerdown"] + d["upperup"]) / 2, 0, 1),
    "MouthWide":        np.clip(GAIN * (1.5 * d["stretch"] + 0.8 * d["smile"]), 0, 1),
    "AU_18_LipPuckerer": np.clip(3.0 * d["pucker"], 0, 1),
    "AK_32_MouthFunnel": np.clip(2.5 * d["funnel"], 0, 1),
    "AU_22_LipFunneler": np.clip(1.5 * d["funnel"], 0, 1),
    "AU_10_UpperLipRaiser": np.clip(GAIN * (0.45 * 4.5 * d["jaw"] + 3.0 * d["upperup"]), 0, 0.8),   # 말할 때 윗입술이 살짝 올라가 윗니가 보이게 (사용자 2026-12-09 '아랫 이빨만 보임')
    "AU_24_LipPressor": np.clip(3.0 * np.maximum(d["press"], d["close"]), 0, 1),
}
# 25장/초 → 24장/초, 앞에 --시작 초만큼 쉼
n_in = len(B); dur = n_in / fps_in; n_out = int(round((START + dur) * 24))
t_out = np.arange(n_out) / 24.0 - START; t_in = np.arange(n_in) / fps_in
cols = [np.where(t_out < 0, 0.0, np.interp(t_out, t_in, v)) for v in keys.values()]
frames = np.round(np.stack(cols, 1), 3).tolist()
json.dump({"fps": 24, "names": list(keys), "frames": frames, "출처": os.path.basename(src)}, open(out, "w"), ensure_ascii=False)
print(f"{n_in}장({fps_in:.0f}fps) → {n_out}장(24fps)  최대값:", {k: round(float(v.max()), 2) for k, v in keys.items()})
if "--보기" in a:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plt.figure(figsize=(10, 4))
    for k, v in keys.items(): plt.plot(t_in, v, label=k)
    plt.legend(fontsize=7); plt.xlabel("초"); plt.tight_layout(); plt.savefig(opt("--보기", "")); print("그래프", opt("--보기", ""))
