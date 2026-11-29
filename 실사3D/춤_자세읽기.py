"""춤 영상에서 사람 자세(관절 33개, 3D)를 읽어 json 으로 (MediaPipe Pose Landmarker, Apache 2.0)
   사용: python 실사3D/춤_자세읽기.py <영상.mp4> <결과.json> [--사람 큰|왼|오른] [--자르기 0.42,1] [--모델 models/mediapipe/pose_landmarker_heavy.task]
   결과: {"fps":..., "frames":[ {"t":초, "world":[[x,y,z]*33] 또는 null, "img":[[x,y,보임]*33]} ...]}
   world = 엉덩이 가운데 기준 미터(x 오른쪽, y 아래, z 카메라 쪽이 -). 여러 사람이면 --사람 (기본 큰 = 화면에서 가장 큰 사람)"""
import sys, json, os
import numpy as np, cv2
import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
a = sys.argv[1:]
def opt(k, d):
    if k in a: i = a.index(k); x = a[i + 1]; del a[i:i + 2]; return x
    return d
WHO = opt("--사람", "큰"); CROP = [float(x) for x in opt("--자르기", "0,1").split(",")]; MODEL = opt("--모델", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models/mediapipe/pose_landmarker_heavy.task"))
src, dst = a
lm = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path=MODEL), running_mode=vision.RunningMode.VIDEO, num_poses=2,
                                                                            min_pose_detection_confidence=0.4, min_tracking_confidence=0.4))
cap = cv2.VideoCapture(src); fps = cap.get(cv2.CAP_PROP_FPS) or 30; out = []; k = 0; prev = None
while True:
    ok, fr = cap.read()
    if not ok: break
    W_ = fr.shape[1]; x0, x1 = int(CROP[0] * W_), int(CROP[1] * W_); sub = np.ascontiguousarray(fr[:, x0:x1])     # --자르기 x0,x1: 화면 가로 비율로 이 칸만 (다른 사람 빼기)
    t = k / fps; res = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(sub, cv2.COLOR_BGR2RGB)), int(t * 1000))
    best = None
    for i, im in enumerate(res.pose_landmarks):
        xy = np.array([[p.x, p.y] for p in im]); h = xy[:, 1].max() - xy[:, 1].min(); cx = xy[[23, 24], 0].mean()
        score = {"큰": h, "왼": -cx, "오른": cx}[WHO]
        if prev is not None: score -= 2.0 * abs(cx - prev)          # 앞 장과 같은 사람을 이어서
        if best is None or score > best[0]: best = (score, i, cx)
    if best is None: out.append({"t": t, "world": None, "img": None})
    else:
        i = best[1]; prev = best[2]
        out.append({"t": t, "world": [[p.x, p.y, p.z] for p in res.pose_world_landmarks[i]], "img": [[CROP[0] + p.x * (CROP[1] - CROP[0]), p.y, p.visibility] for p in res.pose_landmarks[i]]})
    k += 1
json.dump({"fps": fps, "frames": out}, open(dst, "w"))
print(f"{k}장 중 사람 찾음 {sum(f['world'] is not None for f in out)}장 → {dst}")
