"""드럼 영상 소리: 드럼자세.py --영상 이 남긴 <이름>_박자.json(박 단위 치는 때)을 읽어 큰북·작은북·하이햇 소리를 놓음
   기본 = **실제 녹음**(사용자 2026-12-10 '실제소리를 사용해야겠어'): VCSL(Versilian Community Sample Library, CC0 — 수익 영상 가능, 출처 표시 의무 없음)의
   큰북(Bass Drum 1)·작은북(Snare Drum, Modern 1)·하이햇·탐·크래시·서스펜디드 심벌 → models/드럼소리_VCSL/ (없으면 저절로 받음, 깃에 안 올림)
   같은 소리가 되풀이돼 기계처럼 들리지 않게 녹음 두 벌(rr1·rr2)·세기 두 단계를 번갈아 씀. 큰북은 오케스트라 큰북이라 울림이 길어 0.35초로 줄임
   --합성 = 예전처럼 코드로 만든 소리
   사용: .supertonic_venv/bin/python -X utf8 실사3D/드럼소리.py <이름>_박자.json <결과.wav> [--합성]"""
import sys, json, numpy as np, wave
SR = 44100
J = json.load(open(sys.argv[1], encoding="utf-8")); out = sys.argv[2]
BEAT = 60 / J["빠르기"]; LEAD = J["앞"]; DUR = J["프레임수"] / J["fps"] + 0.5
rng = np.random.default_rng(7)
def env(n, a, d):
    t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-t / d)
def kick():
    n = int(0.45 * SR); t = np.arange(n) / SR
    f = 48 + 90 * np.exp(-t / 0.035); ph = 2 * np.pi * np.cumsum(f) / SR          # 높이가 빠르게 내려가는 낮은 울림
    click = rng.standard_normal(n) * np.exp(-t / 0.003) * 0.25                     # 비터가 가죽에 닿는 딸깍
    return (np.sin(ph) * env(n, 0.001, 0.16) + click) * 0.9
def snare():
    n = int(0.35 * SR); t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * 185 * t) * env(n, 0.001, 0.05) * 0.5
    nz = rng.standard_normal(n); nz = nz - np.convolve(nz, np.ones(4) / 4, "same")   # 밝은 쇠줄(스내어) 소리
    return tone + nz * env(n, 0.001, 0.09) * 0.45
def hihat(open_=False):
    n = int((0.25 if open_ else 0.09) * SR); nz = rng.standard_normal(n)
    for _ in range(3): nz = nz - np.convolve(nz, np.ones(3) / 3, "same")            # 높은 쇳소리만 남김
    return nz * env(n, 0.0005, 0.08 if open_ else 0.025) * 0.35
mix = np.zeros(int(DUR * SR))
def add(sig, tb, gain=1.0):
    i = int((LEAD + tb * BEAT) * SR)
    if 0 <= i < len(mix): m = min(len(sig), len(mix) - i); mix[i:i + m] += sig[:m] * gain
import os, subprocess
VD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", "드럼소리_VCSL")
VFILES = {"큰북": ["Membranophones/Struck Membranophones/Bass Drum 1/BDrumNew_hit_v5_rr1_Sum.wav", "Membranophones/Struck Membranophones/Bass Drum 1/BDrumNew_hit_v5_rr2_Sum.wav"],
          "작은북": ["Membranophones/Struck Membranophones/Snare Drum, Modern 1/Snare2_HitSN_v7_rr1_Mid.wav", "Membranophones/Struck Membranophones/Snare Drum, Modern 1/Snare2_HitSN_v7_rr2_Mid.wav"],
          "하이햇": ["Idiophones/Struck Idiophones/Hi-Hat Cymbal/HiHat_HitC_v3_rr1_Mid.wav", "Idiophones/Struck Idiophones/Hi-Hat Cymbal/HiHat_HitC_v3_rr2_Mid.wav",
                    "Idiophones/Struck Idiophones/Hi-Hat Cymbal/HiHat_HitC_v2_rr1_Mid.wav", "Idiophones/Struck Idiophones/Hi-Hat Cymbal/HiHat_HitC_v2_rr2_Mid.wav"],
          "탐1": ["Membranophones/Struck Membranophones/Tom 1/Stick/TomH_HitS_v3_rr1_Mid.wav"], "탐2": ["Membranophones/Struck Membranophones/Tom 2/Stick/TomL_HitS_v3_rr1_Mid.wav"],
          "크래시": ["Idiophones/Struck Idiophones/Clash Cymbals 1/cymbal_crash1_mf1.wav"], "라이드": ["Idiophones/Struck Idiophones/Suspended Cymbal 2/susCymb2_hit_stick_mf1.wav"]}
def fetch():
    """VCSL 저장소에서 필요한 녹음만 받음(전체는 수 GB): 내용 없이 복제 → 고른 파일만 꺼냄"""
    tmp = os.path.join(VD, "_vcsl"); os.makedirs(VD, exist_ok=True)
    if not os.path.isdir(tmp):
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", "https://github.com/sgossner/VCSL", tmp], check=True, env={**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"})
    subprocess.run(["git", "-C", tmp, "checkout", "-q", "HEAD", "--"] + [f for v in VFILES.values() for f in v], check=True)
    for v in VFILES.values():
        for f in v: os.replace(os.path.join(tmp, f), os.path.join(VD, os.path.basename(f)))
    open(os.path.join(VD, "LICENSE_CC0.txt"), "wb").write(subprocess.run(["git", "-C", tmp, "show", "HEAD:LICENSE"], capture_output=True).stdout)
def load(path, keep=None, fade=0.08):
    with wave.open(path) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, w.getnchannels()) / 32768; sr = w.getframerate()
    if x.shape[1] == 1: x = np.repeat(x, 2, 1)
    if sr != SR: x = np.stack([np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)
    a_ = np.abs(x).max(1); i0 = int(np.argmax(a_ > a_.max() * 0.05)); x = x[max(0, i0 - int(0.002 * SR)):]   # 치기 전 빈 소리 자름(박에 딱 맞게)
    if keep:
        n = int(keep * SR); x = x[:n + int(fade * SR)].copy(); m = len(x)
        if m > n: x[n:] *= np.linspace(1, 0, m - n)[:, None]
    return x
REAL = "--합성" not in sys.argv
if REAL:
    if not all(os.path.exists(os.path.join(VD, os.path.basename(f))) for v in VFILES.values() for f in v): fetch()
    KEEP = {"큰북": (0.35, 0.12), "작은북": (0.6, 0.15), "하이햇": (0.18, 0.06)}
    S = {k: [load(os.path.join(VD, os.path.basename(f)), *KEEP.get(k, (None, 0.1))) for f in v] for k, v in VFILES.items()}
    mix = np.zeros((int(DUR * SR), 2))
    def add2(sig, tb, gain=1.0):
        i = int((LEAD + tb * BEAT) * SR)
        if 0 <= i < len(mix): m = min(len(sig), len(mix) - i); mix[i:i + m] += sig[:m] * gain
    for k, tb in enumerate(J["하이햇"]): add2(S["하이햇"][k % 4], tb, 1.0 if k % 2 == 0 else 0.75)   # 박 위가 조금 셈, 네 벌을 돌려 씀
    for k, tb in enumerate(J["작은북"]): add2(S["작은북"][k % 2], tb, 1.0)
    for k, tb in enumerate(J["큰북"]): add2(S["큰북"][k % 2], tb, 1.6)
    x_ = S["탐2"][0]; k_ = 1.3                                          # 플로어탐 = 낮은 탐 녹음을 1.3배 느리게(소리가 낮고 길어짐)
    S["플로어탐"] = [np.stack([np.interp(np.arange(int(len(x_) * k_)) / k_, np.arange(len(x_)), x_[:, c]) for c in (0, 1)], 1)]
    GAIN = {"탐1": 1.0, "탐2": 1.0, "플로어탐": 1.1, "크래시": 0.9, "라이드": 0.55}
    for nm_ in GAIN:
        for k, tb in enumerate(J.get(nm_, [])): add2(S[nm_][0], tb, GAIN[nm_] * (1.0 if k % 2 == 0 else 0.85))
else:
    for k, tb in enumerate(J["하이햇"]): add(hihat(), tb, 1.0 if k % 2 == 0 else 0.7)
    for tb in J["작은북"]: add(snare(), tb)
    for tb in J["큰북"]: add(kick(), tb)
    mix = np.repeat(mix[:, None], 2, 1)
mix = mix / max(1e-6, np.abs(mix).max()) * 0.89
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
print("소리:", out, f"{DUR:.1f}초")
