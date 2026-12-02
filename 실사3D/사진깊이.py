"""사진의 깊이를 재서 .npy(0 = 멀리, 1 = 가까이)와 확인용 회색 그림으로 저장 — Depth Anything V2 Small (Apache-2.0, 처음 한 번 받음)
   사진무대.py(--무대 사진)용 (사용자 2026-12-02 사진을 입체 무대로)
사용: .sd_venv/bin/python -I 실사3D/사진깊이.py <사진.png> <깊이.npy>"""
import sys, numpy as np, torch
from PIL import Image
from transformers import pipeline
p = pipeline("depth-estimation", model="depth-anything/Depth-Anything-V2-Small-hf", device="cpu")
im = Image.open(sys.argv[1]).convert("RGB"); d = p(im)["predicted_depth"]
d = torch.nn.functional.interpolate(d[None] if d.dim() == 3 else d[None, None], size=im.size[::-1], mode="bicubic")[0, 0].numpy()
d = (d - d.min()) / (d.max() - d.min()); np.save(sys.argv[2], d.astype(np.float32))
Image.fromarray((d * 255).astype(np.uint8)).save(sys.argv[2].replace(".npy", ".png")); print("깊이", d.shape)
