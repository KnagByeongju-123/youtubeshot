#!/bin/bash
# MuseTalk 1.5 (Tencent Music, 코드·모델 MIT — 단 학습 자료 HDTF 는 상업 이용을 따로 확인하라고 적혀 있음) 립싱크 — 그래픽카드 없이(CPU)
#  고친 것: 얼굴 자리 찾기 mmpose(DWPose)·SFD → MediaPipe (실사3D/musetalk_preprocessing.py 로 바꿔 끼움)
# 사용: bash 실사3D/musetalk_준비.sh   (모델 약 3.8GB)
#  실행: cd models/musetalk/src && ../.venv/bin/python -m scripts.inference --inference_config <task.yaml> --result_dir <폴더> \
#        --unet_config models/musetalkV15/musetalk.json --unet_model_path models/musetalkV15/unet.pth --version v15 --batch_size 4
#  task.yaml:  task_0: { video_path: "<사진.png 또는 영상.mp4>", audio_path: "<소리.wav>" }   결과 <폴더>/v15/<사진>_<소리>.mp4
#  (끝에 나오는 'save_dir_full' 오류는 정리 단계라 무시 — 결과는 이미 저장됨)
set -e
cd "$(dirname "$0")/.."
D=models/musetalk; mkdir -p $D
[ -d $D/src ] || git clone -q --depth 1 https://github.com/TMElyralab/MuseTalk.git $D/src
cp 실사3D/musetalk_preprocessing.py $D/src/musetalk/utils/preprocessing.py
M=$D/src/models; H=https://huggingface.co; mkdir -p $M/musetalkV15 $M/sd-vae $M/whisper $M/face-parse-bisent
for f in musetalkV15/musetalk.json musetalkV15/unet.pth; do [ -s $M/$f ] || curl -sfL -o $M/$f $H/TMElyralab/MuseTalk/resolve/main/$f; done
for f in config.json diffusion_pytorch_model.bin; do [ -s $M/sd-vae/$f ] || curl -sfL -o $M/sd-vae/$f $H/stabilityai/sd-vae-ft-mse/resolve/main/$f; done
for f in config.json pytorch_model.bin preprocessor_config.json; do [ -s $M/whisper/$f ] || curl -sfL -o $M/whisper/$f $H/openai/whisper-tiny/resolve/main/$f; done
[ -s $M/face-parse-bisent/resnet18-5c106cde.pth ] || curl -sfL -o $M/face-parse-bisent/resnet18-5c106cde.pth https://download.pytorch.org/models/resnet18-5c106cde.pth
[ -s $M/face-parse-bisent/79999_iter.pth ] || curl -sfL -o $M/face-parse-bisent/79999_iter.pth "https://drive.usercontent.google.com/download?id=154JgKpzCPW82qINcVieuPH3fZ2e0P812&export=download&confirm=t"
if [ ! -x $D/.venv/bin/python ]; then
  python3.11 -m venv $D/.venv
  $D/.venv/bin/pip install -q torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cpu
  $D/.venv/bin/pip install -q diffusers==0.30.2 accelerate==0.28.0 "numpy<2" opencv-python-headless==4.9.0.80 soundfile librosa==0.11.0 \
    transformers==4.39.2 huggingface_hub==0.30.2 einops omegaconf mediapipe==0.10.21 imageio imageio-ffmpeg tqdm
fi
echo "준비 끝"
