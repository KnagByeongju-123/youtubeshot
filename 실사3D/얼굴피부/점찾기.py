"""얼굴피부_입히기 ② : 얼굴 점 478개(MediaPipe FaceLandmarker, Apache-2.0) → <그림>.lm.npy (픽셀 x, y, z)
   사용: .mp_venv/bin/python -I 실사3D/얼굴피부/점찾기.py <task 파일> <그림> [<그림> …]"""
import sys, numpy as np, mediapipe as mp, cv2
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=sys.argv[1]), num_faces=1))
bad = 0
for f in sys.argv[2:]:
    img = cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2RGB); h, w = img.shape[:2]
    r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(img)))
    if not r.face_landmarks: print(f, "얼굴 없음"); bad += 1; continue
    P = np.array([[p.x * w, p.y * h, p.z * w] for p in r.face_landmarks[0]]); np.save(f + ".lm.npy", P); print(f, "얼굴 점", P.shape[0])
sys.stdout.flush(); import os; os._exit(1 if bad else 0)   # 끝날 때 mediapipe 정리 오류가 나서 바로 끝냄
