"""사진 한 장 → 소품 3D 모양 (TripoSG, VAST-AI, 코드·모델 MIT) — 그래픽카드 없이 CPU 로 (사용자 2026-12-17 'TripoSG 받아서 TripoSR 이랑 비교')
   · TripoSR 보다 모양이 정밀하지만 색(질감)은 없음(회색 모양만) — 색은 따로 입혀야 함
   · 원본은 NVIDIA 전용 → 바꾼 곳: 배경 지우기는 rembg(원본 BRIA RMBG-1.4 는 비상업), 모양 뽑기는 hierarchical(scikit-image 마칭큐브, diso 안 씀),
     inference_utils.py 의 expand_edge_region_fast 를 CPU 로 (models/triposg_src 에 고쳐 둠)
   준비: git clone https://github.com/VAST-AI-Research/TripoSG models/triposg_src → python3.12 -m venv .triposg_venv
         → pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu → pip install "diffusers==0.32.2" "transformers==4.49.0" "huggingface_hub<1.0" einops huggingface_hub opencv-python-headless trimesh omegaconf scikit-image peft jaxtyping typeguard "rembg[cpu]" pymeshlab
사용: .triposg_venv/bin/python -I 실사3D/소품3D_TripoSG.py <사진> <결과폴더> [--단계 50] [--깊이 8] [--면 0]  → mesh.glb + input.png (모델 7.9GB 를 models/triposg_weights 에 받음, CPU 4개에서 의자 한 개 약 36분: 모양 만들기 30단계 14분 + 모양 뽑기 21분)
확인 그림: .bpy_venv/bin/python -I 실사3D/소품3D_확인.py <폴더>/mesh.glb <확인.png> --원래방향 --돌림 0  (TripoSR 처럼 눕힘을 고치면 의자가 누움)"""
import sys, os, time, numpy as np, torch
from PIL import Image
a = sys.argv[1:]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "models", "triposg_src"))
import types; _d = types.ModuleType("diso"); _d.DiffDMC = None; sys.modules["diso"] = _d   # 그래픽카드 전용 부품 — 안 씀(flash 디코더 끔)
from triposg.pipelines.pipeline_triposg import TripoSGPipeline
from huggingface_hub import snapshot_download
import rembg, trimesh
src, out = a[0], a[1]; os.makedirs(out, exist_ok=True)
torch.set_num_threads(os.cpu_count())
# 배경 지우기 → 물체만 오려 정사각형 흰 바탕(가장자리 10%)
im = Image.open(src).convert("RGBA")
if np.array(im)[..., 3].min() > 250: im = rembg.remove(im)
al = np.array(im)[..., 3]; ys, xs = np.where(al > 128); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
im = im.crop((x0, y0, x1 + 1, y1 + 1)); s = int(max(im.size) / 0.8)
bg = Image.new("RGBA", (s, s), (255, 255, 255, 255)); bg.alpha_composite(im, ((s - im.size[0]) // 2, (s - im.size[1]) // 2))
img = bg.convert("RGB").resize((512, 512), Image.LANCZOS); img.save(os.path.join(out, "input.png"))
w = snapshot_download("VAST-AI/TripoSG", local_dir=os.path.join(ROOT, "models", "triposg_weights"))
t0 = time.time(); pipe = TripoSGPipeline.from_pretrained(w).to("cpu", torch.float32); print(f"모델 불러옴 {time.time() - t0:.0f}초")
t0 = time.time()
with torch.no_grad():
    o = pipe(image=img, generator=torch.Generator().manual_seed(42), num_inference_steps=int(opt("--단계", "50")), guidance_scale=7.0,
             use_flash_decoder=False, dense_octree_depth=int(opt("--깊이", "8")), hierarchical_octree_depth=int(opt("--깊이", "8"))).samples[0]
m = trimesh.Trimesh(o[0].astype(np.float32), np.ascontiguousarray(o[1]))
if int(opt("--면", "0")) > 0: m = m.simplify_quadric_decimation(face_count=int(opt("--면", "0")))
m.export(os.path.join(out, "mesh.glb")); print(f"완성 {time.time() - t0:.0f}초, 점 {len(m.vertices)} 면 {len(m.faces)} → {out}/mesh.glb")
