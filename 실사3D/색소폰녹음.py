"""녹음 색소폰 소리 — 사용자 2026-12-14 '바이올린처럼 소리를 가져오는 방식이 나을것같아'
   아이오와 대학 악기 녹음(University of Iowa MIS, 알토 색소폰 Vib pp·mf, '어떤 작업에든 제한 없이 사용 가능')을
   반음마다 잘라 둔 것(models/받은자료/Iowa_알토색소폰/음/<세기>_<실제 midi>.wav, 없으면 저절로 받아 자름)에서
   음마다 가장 가까운 녹음을 골라 정확한 높이로 맞추고(녹음이 조금 높게 불려 있음), 긴 음은 가운데를 이어 붙여 늘림.
   박자 파일은 색소폰소리.py 와 같음: {"빠르기": 64, "음": [[박, 길이, "솔"], ...]} — 운지 이름 = 적힌 음, 실제 소리 = 9반음 아래
   사용: .sd_venv/bin/python -X utf8 실사3D/색소폰녹음.py <박자.json> <결과.wav> [--세기 0.35(0 여리게 ~ 1 보통)] [--울림 0.3]"""
import sys, os, glob, json, wave, subprocess
import numpy as np, soundfile as sf

a = sys.argv[1:]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
src, out = a[0], a[1]
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", "받은자료", "Iowa_알토색소폰")
WRIT = {"도": 72, "레": 62, "미": 64, "파": 65, "솔": 67, "라": 69, "시": 71, "낮은도": 60, "높은레": 74, "높은미": 76}

def prepare():
    os.makedirs(ROOT, exist_ok=True)
    for f in ("Vib.mf", "Vib.pp"):
        z = os.path.join(ROOT, f + ".zip")
        if not os.path.exists(z):
            subprocess.run(["curl", "-sL", "-m", "300", "-o", z, f"https://theremin.music.uiowa.edu/sound%20files/MIS/Woodwinds/altosaxophone/AltoSax.{f}.zip"], check=True)
        subprocess.run(["unzip", "-o", "-q", z, "-d", os.path.join(ROOT, f)], check=True)
    import librosa
    od = os.path.join(ROOT, "음"); os.makedirs(od, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(ROOT, "Vib.*", "*.aiff"))):
        y, sr = sf.read(f); y = y.mean(1) if y.ndim > 1 else y; dyn = f.split(".")[-3]; hop = 512
        rms = librosa.feature.rms(y=y, frame_length=2048, hop_length=hop)[0]; on = rms > max(rms.max() * 0.03, 1e-4); i = 0
        while i < len(on):
            if not on[i]: i += 1; continue
            j = i
            while j < len(on) and (on[j] or (j + 8 < len(on) and on[j:j + 8].any())): j += 1
            if (j - i) * hop / sr > 0.5:
                s = y[max(0, i * hop - 1024): j * hop + 4096]
                f0, vf, _ = librosa.pyin(s[: int(sr * 1.5)], fmin=120, fmax=1000, sr=sr); f0 = f0[vf]
                if len(f0) >= 5: sf.write(os.path.join(od, f"{dyn}_{float(np.median(librosa.hz_to_midi(f0))):.2f}.wav"), s, sr)
            i = j

if not glob.glob(os.path.join(ROOT, "음", "*.wav")):
    print("녹음 색소폰 받는 중 (University of Iowa MIS)…"); prepare()
SM = {}
for f in glob.glob(os.path.join(ROOT, "음", "*.wav")):
    d, m = os.path.basename(f)[:-4].split("_"); SM.setdefault(d, []).append((float(m), f))
SR = 44100; CACHE = {}
def load(f):
    if f not in CACHE:
        y, sr = sf.read(f); y = y.mean(1) if y.ndim > 1 else y
        if sr != SR: y = np.interp(np.arange(int(len(y) * SR / sr)) * sr / SR, np.arange(len(y)), y)
        y = y[np.argmax(np.abs(y) > np.abs(y).max() * 0.02):]                       # 앞 조용한 곳 자름
        CACHE[f] = y / (np.sqrt(np.mean(y[: int(SR * 1.5)] ** 2)) + 1e-9)          # 크기 맞춤
    return CACHE[f]

def pick(dyn, midi):
    m, f = min(SM[dyn], key=lambda t: abs(t[0] - midi)); y = load(f)
    r = 2 ** ((midi - m) / 12)                                                     # 높이 맞춤(다시 표본 뜨기)
    return np.interp(np.arange(0, len(y) - 1, r), np.arange(len(y)), y)

def stretch(y, n):
    """n 표본보다 짧으면 가운데(0.6초~끝 0.5초 전)를 겹쳐 이어 붙여 늘림"""
    if len(y) >= n: return y[:n]
    a0, a1 = int(0.6 * SR), len(y) - int(0.5 * SR); seg = y[a0:a1]; xf = int(0.25 * SR); outp = y[:a1].copy()
    w = np.linspace(0, 1, xf)
    while len(outp) < n:
        outp[-xf:] = outp[-xf:] * (1 - w) + seg[:xf] * w; outp = np.concatenate([outp, seg[xf:]])
    return outp[:n]

J = json.load(open(src, encoding="utf-8")); spb = 60 / J["빠르기"]; K = float(opt("--세기", "0.35"))
end = max(b + d for b, d, _ in J["음"]) * spb + 3.0; y = np.zeros(int(end * SR))
for b, d, nm in J["음"]:
    midi = WRIT[nm] - 9; dur = d * spb; n = int((dur + 0.08) * SR)
    s = (1 - K) * stretch(pick("pp", midi), n) + K * stretch(pick("mf", midi), n)
    t = np.arange(n) / SR; rel = 0.12 if d < 2 else 0.35
    s *= np.clip((dur + 0.08 - t) / rel, 0, 1) * np.minimum(1, t / 0.01)
    i0 = int(b * spb * SR); y[i0:i0 + n] += s[: len(y) - i0]
# 울림(넓은 곳): 잦아드는 소음 겹침
W = float(opt("--울림", "0.3")); rng = np.random.default_rng(7)
ir_t = np.arange(int(2.6 * SR)) / SR; ir = rng.standard_normal(len(ir_t)) * np.exp(-ir_t / 0.7) * 0.05; ir[0] = 1
nf = 1 << int(np.ceil(np.log2(len(y) + len(ir)))); wet = np.fft.irfft(np.fft.rfft(y, nf) * np.fft.rfft(ir, nf), nf)[: len(y)]
y = (1 - W) * y + W * wet; y = y / (np.abs(y).max() + 1e-9) * 0.8
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([y, y], 1) * 32767).astype(np.int16).tobytes())
print(f"녹음 색소폰 {end:.1f}초 → {out}")
