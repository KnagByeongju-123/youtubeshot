"""노래(반주 없는 목소리만)에서 가사 음절마다 시각 찾기 (사용자 2026-11-30 '노래를 립싱크' — 받아쓰기 모델은 길게 끄는 노래를 못 알아들어 303음절 중 21개만 맞았음)
   목소리 크기로 노래하는 구간을 찾고, 그 안에서 소리가 새로 커지는 곳(음절 시작)을 골라, 가사 음절을 차례로 놓음.
   음절 시작 수가 가사 음절 수와 맞도록 최소 간격을 자동으로 고름. 입 벌림은 입모양_프레임.py --소리 로 실제 크기를 따름
   가사 줄 앞에 '시작마디-끝마디|' 를 적고 --마디초(한 마디 초) --첫마디 9 --첫마디초 29.22 를 주면 줄마다 그 마디 안에서만 음절을 놓음
   (사용자 2026-11-30 빛의 세상으로: 한 마디 2.095초 — 악보 9·26·38마디가 목소리 시작 29.2·64.8·90.0초와 맞음. 줄 구분 없이 차례로 놓으면 뒤로 밀렸음)
   사용: .sd_venv/bin/python 실사3D/노래음절시각.py <목소리.mp3> <가사.txt> <결과.json> [--시작 29.0(가사가 시작하는 초)] [--끝 236] [--마디초 2.095 --첫마디 9 --첫마디초 29.22]
   목소리만 떼기: .sd_venv/bin/python -m demucs --two-stems=vocals -n htdemucs -o <폴더> --mp3 <노래.mp3>"""
import sys, json, re, subprocess
import numpy as np
a = sys.argv[1:]; vox, lyr, out = a[:3]
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
T0, T1 = opt("--시작", 0.0), opt("--끝", 1e9)
LINES = []
for ln in open(lyr, encoding="utf-8").read().splitlines():
    if not ln.strip(): continue
    bars = None
    if "|" in ln: b_, ln = ln.split("|", 1); b0, b1 = (int(v) for v in b_.split("-")); bars = (b0, b1)
    LINES.append((bars, [c for c in re.sub(r"[^가-힣]", "", ln)]))
syl = [c for _, l in LINES for c in l]
SR = 16000; x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", vox, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
hop = 160; n = len(x) // hop; t = np.arange(n) * hop / SR
rms = np.sqrt(np.convolve(x[: n * hop].reshape(n, hop).astype(np.float64) ** 2 @ np.ones(hop) / hop, np.ones(3) / 3, "same")); db = 20 * np.log10(rms + 1e-6)
act = (db > max(np.percentile(db, 60) - 6, -45)) & (t >= T0) & (t <= T1)
# 음절 시작 후보: 크기가 0.05초 사이에 크게 오르는 곳 (구간 시작은 무조건)
rise = np.zeros(n); rise[5:] = db[5:] - db[:-5]
cand = [i for i in range(1, n) if act[i] and (not act[i - 1] or (rise[i] > 2.5 and rise[i] >= rise[max(0, i - 3):i + 4].max()))]
def pick(gap):
    out_, last = [], -1e9
    for i in cand:
        if t[i] - last >= gap or (i > 0 and not act[i - 1]): out_.append(i); last = t[i]
    return out_
def assign(cands, sy, w0, w1):
    """그 창(w0~w1) 안 후보에서 음절 수만큼 고르고 [음절, 시작, 끝]"""
    cc = [i for i in cands if w0 <= t[i] < w1]
    def pk(gap):
        o_, last = [], -1e9
        for i in cc:
            if t[i] - last >= gap or (i > 0 and not act[i - 1]): o_.append(i); last = t[i]
        return o_
    lo, hi = 0.03, 1.5
    for _ in range(30):
        g = (lo + hi) / 2
        if len(pk(g)) > len(sy): lo = g
        else: hi = g
    on = pk(hi)
    if len(on) < len(sy):                                                   # 모자라면 소리 나는 칸에서 고르게 채움
        av = [i for i in range(n) if act[i] and w0 <= t[i] < w1] or [int(w0 / (hop / SR))]
        extra = [av[int(k * len(av) / max(1, len(sy)))] for k in range(len(sy))]
        on = sorted(set(on) | set(extra))
        while len(on) > len(sy): on.pop(int(np.argmin(np.diff(on))) + 1)
    r_ = []
    for k, s_ in enumerate(sy):
        i = on[min(k, len(on) - 1)]; j = on[k + 1] if k + 1 < len(on) else int(min(n - 1, w1 / (hop / SR)))
        e = i
        while e < j and act[e]: e += 1
        r_.append([s_, round(float(t[i]), 3), round(float(t[max(min(e, j), i + 1)]), 3)])
    return r_
res = []
if "--마디초" in a:
    BS, B0, B0T = opt("--마디초", 2.095), int(opt("--첫마디", 9)), opt("--첫마디초", 0.0)
    for bars, sy in LINES:
        w0 = B0T + (bars[0] - B0) * BS - 0.25; w1 = B0T + (bars[1] + 1 - B0) * BS
        res += assign(cand, sy, w0, w1)
    print(f"마디 맞춤: 줄 {len(LINES)}, 음절 {len(res)}")
else:
    res = assign(cand, syl, T0, min(T1, t[-1]))
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False); print("→", out, len(res), "음절", res[:3], res[-2:])
