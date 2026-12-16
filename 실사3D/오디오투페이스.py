"""목소리 → 얼굴 움직임 값(ARKit 52가지) — NVIDIA Audio2Face-3D v3.0 (사용자 2026-12-16 'Audio2Face로 시험해봐')
   모델: huggingface.co/nvidia/Audio2Face-3D-v3.0 (NVIDIA Open Model License — 상업 사용 가능), 그래픽카드 없이 onnxruntime 으로 돌림
   순서 (NVIDIA SDK executor_diffusion_core.cpp 를 파이썬으로 옮김):
     ① 소리를 16kHz 로 → 1초 창을 0.5초씩 밀며 넣음(앞에 1초 빈 소리), 창마다 60장(60fps) 중 가운데 30장만 씀, GRU 상태는 다음 창으로 이어받음
     ② 나온 얼굴 그물(24002점) 움직임 → 얼굴 앞쪽 점(frontalMask)에서 ARKit 52가지 모양의 섞기 값을 최소제곱으로 풂(0~1, 좌우 대칭)
     ③ 24fps 로 줄이고 살짝 부드럽게 → json {"fps":24, "names":[…52], "frames":[[…], …]}
   받기: 처음 한 번 models/audio2face/v3/ 에 network.onnx(725MB)·Claire/James/Mark 자료 (깃에 안 올림)
   사용: .supertonic_venv/bin/python -X utf8 실사3D/오디오투페이스.py <소리.mp3|wav> <결과.json> [--인물 Claire|James|Mark] [--감정 joy=0.3,...] [--fps 24] [--보기 <그래프.png>]"""
import json, os, subprocess, sys, urllib.request
import numpy as np

a = sys.argv[1:]
if len(a) < 2: print(__doc__); sys.exit(1)
def opt(k, d): return a[a.index(k) + 1] if k in a else d
src, out = a[0], a[1]
WHO, FPS, EMO = opt("--인물", "Claire"), int(opt("--fps", "24")), opt("--감정", "")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD = os.path.join(ROOT, "models/audio2face/v3")
URL = "https://huggingface.co/nvidia/Audio2Face-3D-v3.0/resolve/main/"
os.makedirs(MD, exist_ok=True)
for f in ["network.onnx", "network_info.json", f"model_data_{WHO}.npz", f"bs_skin_{WHO}.npz", f"bs_skin_config_{WHO}.json"]:
    p = os.path.join(MD, f)
    if not os.path.exists(p):
        print("받는 중:", f); urllib.request.urlretrieve(URL + f, p + ".part"); os.replace(p + ".part", p)

info = json.load(open(os.path.join(MD, "network_info.json")))
P, AP = info["params"], info["audio_params"]
SR, WIN, PADL = AP["samplerate"], AP["buffer_len"], AP["padding_left"]
NL, NC, NR = P["num_frames_left_truncate"], P["num_frames_center"], P["num_frames_right_truncate"]
NF = NL + NC + NR; STRIDE = WIN * NC // NF; NET_FPS = NF * SR / WIN       # 60장 / 1초 → 60fps, 0.5초씩 밂
SKIN = P["skin_size"]

# ① 소리 → 16kHz 한 줄
pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
wav = np.frombuffer(pcm, np.float32).copy(); n = len(wav)
print(f"소리 {n / SR:.2f}초")
import onnxruntime as ort
so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count() or 4
sess = ort.InferenceSession(os.path.join(MD, "network.onnx"), so, providers=["CPUExecutionProvider"])
ident = np.zeros((1, len(P["identities"])), np.float32); ident[0, P["identities"].index(WHO)] = 1
emo = np.zeros((1, NC, len(P["emotions"])), np.float32)
for kv in filter(None, EMO.split(",")):
    k, v = kv.split("="); emo[0, :, P["emotions"].index(k)] = float(v)
lat = np.zeros((2, 2, 1, P["gru_latent_dim"]), np.float32)
rng = np.random.default_rng(0)
noise = rng.standard_normal((1, P["num_diffusion_steps"] + 1, NF, sess.get_inputs()[4].shape[3])).astype(np.float32)  # 같은 잡음을 계속 씀(떨림 적게)
padded = np.concatenate([np.zeros(PADL, np.float32), wav, np.zeros(WIN + PADL, np.float32)])
skin_frames = []; start = 0                                # padded 안의 위치 (실제 시각 = start - PADL)
nwin = int(np.ceil((n + PADL) / STRIDE)) + 1
for w in range(nwin):
    win = padded[start:start + WIN][None]
    if win.shape[1] < WIN: break
    pred, lat = sess.run(None, {"window": win, "identity": ident, "emotion": emo, "input_latents": lat, "noise": noise})
    for i in range(NL, NL + NC):
        t = start - PADL + i * WIN / NF                    # 이 장의 소리 시각(샘플)
        if 0 <= t < n: skin_frames.append(pred[0, i, :SKIN])
    start += STRIDE
    print(f"\r  창 {w + 1}/{nwin}", end="", flush=True)
print()
skin = np.stack(skin_frames).reshape(len(skin_frames), -1, 3)   # 60fps 얼굴 그물 움직임(쉼 얼굴 기준 차이)
print(f"얼굴 움직임 {len(skin)}장 ({NET_FPS:.0f}fps), 최대 움직임 {np.abs(skin).max():.3f}")

# ② ARKit 52 섞기 값 풀기
bs = np.load(os.path.join(MD, f"bs_skin_{WHO}.npz"))
cfg = json.load(open(os.path.join(MD, f"bs_skin_config_{WHO}.json")))["blendshape_params"]
names = [x.decode() for x in bs["poseNames"]][1:] if bs["poseNames"][0] == b"neutral" else [x.decode() for x in bs["poseNames"]]
names = [k for k in names if k != "neutral"]
B = np.stack([bs[k] for k in names], 0)                     # (52, 24002, 3) 쉼 얼굴에서의 차이
md = np.load(os.path.join(MD, f"model_data_{WHO}.npz"))
skin = skin + (md["neutral_skin"] - bs["neutral"])[None]    # 네트워크 쉼 얼굴과 모양 자료 쉼 얼굴이 조금 다름(0.25) → 맞춤
mask = bs["frontalMask"]
active = np.array(cfg["bsSolveActivePoses"], bool)
active[names.index("mouthClose")] = False   # mouthClose 는 jawOpen 과 함께 써야 하는 모양 — 혼자 크게 풀려 입술이 서로 파고들어 갈라졌음(2026-12-16 검수) → 풀지 않음
mul = np.array(cfg.get("bsWeightMultipliers", [1] * 52), np.float32); off = np.array(cfg.get("bsWeightOffsets", [0] * 52), np.float32)
A = B[active][:, mask].reshape(active.sum(), -1).T          # (점*3, 쓰는 모양 수)
Y = skin[:, mask].reshape(len(skin), -1).T
from scipy.optimize import lsq_linear
L2 = cfg["strengthL2regularization"]; Asc = np.abs(A).max()
Aa = np.vstack([A / Asc, np.sqrt(L2) * 0.1 * np.eye(A.shape[1])])
W = np.zeros((len(skin), 52), np.float32); prev = None
for f in range(len(skin)):
    y = np.concatenate([Y[:, f] / Asc, np.zeros(A.shape[1])])
    r = lsq_linear(Aa, y, bounds=(0, 1), method="bvls" if A.shape[1] < 60 else "trf")
    W[f, active] = r.x
W = np.clip(W * mul + off, 0, 1)
# 좌우 대칭(…Left/…Right 평균 쪽으로 반쯤)
for i, k in enumerate(names):
    if k.endswith("Left") and k[:-4] + "Right" in names:
        j = names.index(k[:-4] + "Right"); m = (W[:, i] + W[:, j]) / 2
        W[:, i] = 0.5 * W[:, i] + 0.5 * m; W[:, j] = 0.5 * W[:, j] + 0.5 * m

# ③ 24fps 로, 살짝 부드럽게
tn = np.arange(len(W)) / NET_FPS; to = np.arange(int(n / SR * FPS)) / FPS
Wo = np.stack([np.interp(to, tn, W[:, k]) for k in range(52)], 1)
k3 = np.array([0.25, 0.5, 0.25])
Wo = np.stack([np.convolve(np.pad(Wo[:, k], 1, mode="edge"), k3, "valid") for k in range(52)], 1)
json.dump({"fps": FPS, "names": names, "frames": np.round(Wo, 4).tolist(), "source": "NVIDIA Audio2Face-3D v3.0 " + WHO}, open(out, "w"))
top = sorted(range(52), key=lambda k: -Wo[:, k].max())[:10]
print("많이 쓴 모양:", ", ".join(f"{names[k]} {Wo[:, k].max():.2f}" for k in top))
print("저장:", out, f"{len(Wo)}장 {FPS}fps")
if "--보기" in a:
    import matplotlib  # .sd_venv 등 matplotlib 있는 파이썬에서; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(12, 4))
    for k in top[:6]: ax.plot(to, Wo[:, k], label=names[k])
    ax.legend(); ax.set_xlabel("s"); fig.tight_layout(); fig.savefig(opt("--보기", "")); print("그래프:", opt("--보기", ""))
