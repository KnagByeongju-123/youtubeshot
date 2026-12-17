#!/bin/bash
# Depth Anything 3 (DA3-BASE, Apache-2.0) 를 .sd_venv 에 설치 — 사진 무대 깊이 기본 (사용자 결정 2026-12-17 'DA3를 기본으로')
#   필요한 부품만 넣음(--no-deps): xformers·gsplat·pycolmap 같은 그래픽카드·내보내기 부품은 안 씀
#   moviepy 1.0.3 이 decorator 를 4 로 낮추면 librosa(목소리 도구)가 깨짐 → decorator 5 로 다시 올림
cd "$(dirname "$0")/.." || exit 1
[ -d models/da3src ] || git clone -q --depth 1 https://github.com/ByteDance-Seed/Depth-Anything-3 models/da3src
.sd_venv/bin/pip install -q --no-deps -e models/da3src
.sd_venv/bin/pip install -q addict evo plyfile omegaconf einops opencv-python-headless "moviepy==1.0.3"
.sd_venv/bin/pip install -q "decorator>=5.2.1"
.sd_venv/bin/python -c "import torchvision" 2>/dev/null || .sd_venv/bin/pip install -q torchvision "torch==$(.sd_venv/bin/python -c 'import torch;print(torch.__version__)')" --index-url https://download.pytorch.org/whl/cpu
.sd_venv/bin/python -c "import depth_anything_3, torchvision; print('DA3 준비 끝')"
