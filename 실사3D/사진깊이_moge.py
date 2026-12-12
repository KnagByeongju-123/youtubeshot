"""사진의 거리를 MoGe-2(마이크로소프트)로 재서 사진무대용 깊이(.npy, 0 = 멀리 ~ 1 = 가까이)로 저장 — Depth Anything 보다 벽·창문틀이 곧게 섬
   (사용자 2026-12-12 '이미지를 3D로 바꾸는 공개소스' → '1번 시험' → '저장소에 넣어줘. 비수익영상용이니')
   ⚠ 라이선스: 코드는 MIT 이지만 **모델 파일(microsoft/moge-2-vitl-normal)은 CC BY-NC-SA 4.0 = 비상업용** → 광고(수익) 켜는 영상 무대에는 쓰지 않음
     (수익 영상은 예전대로 사진깊이.py = Depth Anything V2 Small, Apache-2.0)
   MoGe 는 실제 거리(m)를 잼 → 사진 카메라(화각·숙임·높이)와 인물 자리(서는거리)로 '인물 발밑 화소까지 거리'를 맞춰 배율을 정하고,
   사진무대.py 가 다시 실제 거리로 돌려 놓도록 가까이·멀리·층경계(5.6m)를 <결과>.json 에 적음 (그 값을 사진무대 명령에 그대로 넣음)
   준비(새 서버): .sd_venv/bin/pip install git+https://github.com/microsoft/MoGe.git  (모델 약 1.3GB 는 처음 한 번 받음, CPU 로 사진 한 장 30초쯤)
사용: .sd_venv/bin/python -I 실사3D/사진깊이_moge.py <사진.png> <깊이.npy> [--사진화각 48] [--사진숙임 3.3] [--사진높이 0.9] [--서는거리 7] [--층거리 5.6]
   → 사진무대_배경.py <사진> <폴더> ... --무대깊이 <깊이.npy> --층나눔 <새 층 폴더> --가까이 A --멀리 B --층경계 C  (A·B·C 는 .json 값)"""
import sys, json, math
import numpy as np, torch
from PIL import Image

a = sys.argv[1:]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
FOV, PITCH, CH, STAND, LAYER = opt("--사진화각", 48), opt("--사진숙임", 3.3), opt("--사진높이", 0.9), opt("--서는거리", 7.0), opt("--층거리", 5.6)
from moge.model.v2 import MoGeModel
m = MoGeModel.from_pretrained("microsoft/moge-2-vitl-normal").eval()
im = np.asarray(Image.open(a[0]).convert("RGB"))
with torch.no_grad():
    o = m.infer(torch.tensor(im / 255, dtype=torch.float32).permute(2, 0, 1), resolution_level=9, use_fp16=False)   # CPU 는 fp16 이 안 됨
z = o["depth"].numpy(); ok = o["mask"].numpy(); H, W = z.shape
z = np.where(ok & np.isfinite(z), z, np.nanmax(np.where(ok, z, np.nan)))       # 하늘·못 잰 곳은 가장 먼 거리로
print(f"  MoGe 가 본 가로 화각 {math.degrees(2 * math.atan(0.5 / o['intrinsics'][0, 0].item())):.0f}° (무대는 --사진화각 {FOV:.0f}° 로 세움)")
# 사진무대.py 는 화소마다 '광선 방향 거리'로 점을 놓음 → 카메라 앞 방향 깊이(z)를 광선 길이로
fw = math.tan(math.radians(FOV / 2)); fh = fw * H / W
X = (2 * (np.arange(W) + .5) / W - 1) * fw; Y = (1 - 2 * (np.arange(H) + .5) / H) * fh
R = z * np.sqrt(1 + X[None] ** 2 + Y[:, None] ** 2)
# 인물 발밑(원점)이 사진에서 보이는 화소 → 그 거리가 실제 거리(서는거리·높이)와 같게 배율
ang = math.atan(CH / STAND) + math.radians(PITCH); fy = int(H / 2 + math.tan(ang) / fh * H / 2); fx = W // 2
fy = min(max(fy, 10), H - 11)
s = math.hypot(STAND, CH) / float(np.median(R[fy - 10:fy + 10, fx - 10:fx + 10])); R *= s
N, F = float(np.percentile(R, 0.2)), float(np.percentile(R, 99.8)); R = np.clip(R, N, F)
D = (1 / R - 1 / F) / (1 / N - 1 / F)
np.save(a[1], D.astype(np.float32))
Image.fromarray((D * 255).astype(np.uint8)).save(a[1].replace(".npy", ".png"))
T = (1 / LAYER - 1 / F) / (1 / N - 1 / F)
info = {"가까이": round(N, 2), "멀리": round(F, 2), "층경계": round(T, 3), "배율": round(s, 3), "발밑화소": [fx, fy]}
json.dump(info, open(a[1].replace(".npy", ".json"), "w"), ensure_ascii=False, indent=1)
print("  깊이", D.shape, info)
