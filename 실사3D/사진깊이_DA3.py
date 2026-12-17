"""사진 깊이를 Depth Anything 3 (DA3-BASE, Apache-2.0, ByteDance)로 재서 .npy(0 = 멀리, 1 = 가까이) + 확인용 회색 그림 — 사진깊이.py(V2 Small)와 같은 형식
   (사용자 2026-12-17 '이미지로 3D 무대를 만드는 기능을 허깅페이스에서' → DA3 비교)
   설치(.sd_venv): git clone https://github.com/ByteDance-Seed/Depth-Anything-3 models/da3src → pip install --no-deps -e models/da3src → pip install addict evo plyfile omegaconf einops opencv-python-headless
   큰 모델(GIANT·NESTED)은 비상업 라이선스라 쓰지 않음. 결과 깊이는 '거리' → 1/거리 로 바꿔 0~1
사용: .sd_venv/bin/python -I 실사3D/사진깊이_DA3.py <사진.png> <깊이.npy>"""
import sys, numpy as np, torch
from PIL import Image
import types
_ex = types.ModuleType("depth_anything_3.utils.export"); _ex.export = lambda *a, **k: None   # 파일 내보내기(colmap·gsplat 등 무거운 부품)는 안 씀
sys.modules["depth_anything_3.utils.export"] = _ex
from depth_anything_3.api import DepthAnything3
m = DepthAnything3.from_pretrained("depth-anything/DA3-BASE").to("cpu").eval()
im = Image.open(sys.argv[1]).convert("RGB")
with torch.no_grad(): pr = m.inference([np.array(im)], process_res=756)
d = np.array(pr.depth[0], dtype=np.float32)
d = np.array(Image.fromarray(d).resize(im.size, Image.BICUBIC))
inv = 1.0 / np.maximum(d, 1e-3); inv = (inv - inv.min()) / (inv.max() - inv.min())
np.save(sys.argv[2], inv.astype(np.float32)); np.save(sys.argv[2].replace(".npy", "_거리.npy"), d)
Image.fromarray((inv * 255).astype(np.uint8)).save(sys.argv[2].replace(".npy", ".png")); print("깊이", inv.shape, "거리", d.min(), d.max())
