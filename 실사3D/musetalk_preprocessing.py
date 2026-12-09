"""MuseTalk 얼굴 자리 찾기 — mmpose(DWPose)·SFD 대신 MediaPipe 얼굴 점(Apache-2.0, CPU)으로 바꿈 (2026-12-09)
   원본과 같은 계산: 68점 중 코 다리 29번 높이에서 턱 끝까지 거리만큼 위로 올린 상자"""
import cv2, numpy as np
from tqdm import tqdm
import mediapipe as mp
coord_placeholder = (0.0, 0.0, 0.0, 0.0)
MP68 = [162, 234, 93, 58, 172, 136, 149, 148, 152, 377, 378, 365, 397, 288, 323, 454, 389,
        71, 63, 105, 66, 107, 336, 296, 334, 293, 301,
        168, 197, 5, 4, 75, 97, 2, 326, 305,
        33, 160, 158, 133, 153, 144, 362, 385, 387, 263, 373, 380,
        61, 39, 37, 0, 267, 269, 291, 405, 314, 17, 84, 181, 78, 82, 13, 312, 308, 317, 14, 87]
_fm = mp.solutions.face_mesh.FaceMesh(static_image_mode=True, max_num_faces=1, refine_landmarks=True)

def read_imgs(img_list):
    return [cv2.imread(p) for p in tqdm(img_list)]

def lmk68(img):
    r = _fm.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    if not r.multi_face_landmarks: return None
    h, w = img.shape[:2]
    p = np.array([(l.x * w, l.y * h) for l in r.multi_face_landmarks[0].landmark])
    return p[MP68].astype(np.int32)

def get_landmark_and_bbox(img_list, upperbondrange=0):
    frames = read_imgs(img_list); coords = []; cache = {}
    for f in tqdm(frames):
        k = f.tobytes()[::4097]
        if k not in cache: cache[k] = lmk68(f)
        lm = cache[k]
        if lm is None: coords.append(coord_placeholder); continue
        half = lm[29].copy()
        if upperbondrange: half[1] += upperbondrange
        dist = np.max(lm[:, 1]) - half[1]
        coords.append((int(np.min(lm[:, 0])), int(max(0, half[1] - dist)), int(np.max(lm[:, 0])), int(np.max(lm[:, 1]))))
    return coords, frames
