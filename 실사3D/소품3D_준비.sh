#!/bin/bash
# 사진 한 장 → 소품 3D (TripoSR, MIT — 수익 영상 가능, 그래픽카드 없이 CPU) 준비
# 사용: bash 실사3D/소품3D_준비.sh   (저장소 맨 위 폴더에서, 약 3분. 모델 1.7GB 는 처음 만들 때 자동으로 받음)
# 기존 그림 도구(.sd_venv)의 transformers 판과 안 맞아서 따로 .triposr_venv 를 씀
set -e
cd "$(dirname "$0")/.."
[ -d models/triposr_src/tsr ] || git clone -q --depth 1 https://github.com/VAST-AI-Research/TripoSR.git models/triposr_src
if [ ! -x .triposr_venv/bin/python ]; then
  python3.12 -m venv .triposr_venv
  .triposr_venv/bin/pip -q install torch --index-url https://download.pytorch.org/whl/cpu
  .triposr_venv/bin/pip -q install omegaconf Pillow einops "transformers==4.35.0" trimesh "rembg[cpu]" huggingface-hub "imageio[ffmpeg]" xatlas moderngl PyMCubes scikit-image
fi
# torchmcubes(따로 빌드가 필요) 대신 PyMCubes(BSD)로 같은 일을 하는 대역
SP=$(.triposr_venv/bin/python -c "import site;print(site.getsitepackages()[0])")
cat > "$SP/torchmcubes.py" <<'EOF'
import numpy as np, torch, mcubes
def marching_cubes(vol, thr):
    v, f = mcubes.marching_cubes(vol.cpu().numpy().astype(np.float64), float(thr))
    v = np.ascontiguousarray(v[:, ::-1])          # torchmcubes 와 같은 (z,y,x) 순서로
    return torch.from_numpy(v.astype(np.float32)), torch.from_numpy(f.astype(np.int64))
EOF
# 블렌더(bpy) — 결과 확인 그림용
[ -x .bpy_venv/bin/python ] || { python3.11 -m venv .bpy_venv; .bpy_venv/bin/pip -q install bpy; }
.bpy_venv/bin/python -c "import PIL" 2>/dev/null || .bpy_venv/bin/pip -q install pillow
.triposr_venv/bin/python -W ignore -c "import torch,mcubes,rembg,xatlas;print('소품 3D 준비 끝', torch.__version__)"
