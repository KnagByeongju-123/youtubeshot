"""성우가 읽은 가사 줄을 악보 가락에 맞춰 노래로 — WORLD(pyworld) 로 음절마다 길이를 늘리고 음 높이를 가락 음으로 (사용자 2026-11-29: 「위스키다르 가는 길」 터키어 원래 가사, 성우 F8)
   ① 줄마다 성우 녹음(wav)과 음절 시각(발음시각.py 결과 json)
   ② 부를 음절 = 한글 음절 묶음(예: '데르' = 데+르)과 악보의 시작 박
   ③ 음절마다: 앞 자음(원래 길이의 35%, 0.03~0.10초)은 그대로, 뒤 모음을 다음 음절 시작까지 늘림. 음 높이 = 그 사이 악보 음들(음 사이 40ms 미끄러짐, 0.4초 넘는 음은 떨림 5.5Hz ±0.3반음)
   ④ 결과: 노래 wav + 입 모양용 음절 시각 json (한글 음절, 시작초, 끝초)
   기본 노래 톤(사용자 결정 2026-11-29): 성우 F8 · 허스키 0.55 · 음색 0.93(알토) · 노래 음역 A3~G#4 쯤이 되게 '이조'(반주도 기타연주곡.py --이조 로 같이)
   사용: .sd_venv/bin/python -X utf8 실사3D/노래합성.py <설정.json> <노래.wav> <입시각.json> [--허스키 0.55] [--음색 0.93]"""
import json, sys
import numpy as np, soundfile as sf, librosa, pyworld as pw

cfg = json.load(open(sys.argv[1], encoding="utf-8")); out_wav, out_json = sys.argv[2], sys.argv[3]
SR = 44100; FP = 5.0; BEAT = 60 / cfg["빠르기"]; SHIFT = cfg.get("이조", 0)
notes = [(s, e, n + SHIFT) for s, e, n in json.load(open(cfg["음표"], encoding="utf-8"))]
total = cfg["길이초"]; NF = int(total * 1000 / FP) + 1
f0_out = np.zeros(NF); sp_out = None; ap_out = None; mouth = []
src = {}
for name, ln in cfg["줄"].items():
    w, sr = sf.read(ln["소리"]); w = w.mean(1) if w.ndim > 1 else w
    w = librosa.resample(w.astype(np.float64), orig_sr=sr, target_sr=SR)
    f0, t = pw.harvest(w, SR, frame_period=FP, f0_floor=120, f0_ceil=700); sp = pw.cheaptrick(w, f0, t, SR); ap = pw.d4c(w, f0, t, SR)
    src[name] = (f0, sp, ap, json.load(open(ln["시각"], encoding="utf-8")))
    if sp_out is None:
        sp_out = np.tile(sp.min(0) * 1e-4, (NF, 1)); ap_out = np.ones((NF, sp.shape[1]))
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
for blk in cfg["부르기"]:                                                       # 줄 하나를 악보의 어느 박에서 부를지
    f0, sp, ap, syl = src[blk["줄"]]; groups = blk["음절"]; starts = blk["시작박"]; endb = blk["끝박"]
    k = 0
    for gi, g in enumerate(groups):
        n = len(g); s0 = syl[k][1]; s1 = syl[k + n - 1][2]; k += n
        vo = [q for q in range(int(s0 * 1000 / FP), min(len(f0), int(s1 * 1000 / FP))) if f0[q] > 0]     # 쉼표 뒤 쉬는 시간까지 늘리지 않게: 끝 = 마지막 울림 + 30ms
        if vo: s1 = min(s1, vo[-1] * FP / 1000 + 0.03)
        t0 = starts[gi] * BEAT; t1 = (starts[gi + 1] if gi + 1 < len(starts) else endb) * BEAT
        t1 = t1 - min(0.06, 0.15 * (t1 - t0))                                       # 다음 음절 앞에 아주 짧은 틈
        # 자음·모음 경계 = 목소리가 울리기 시작하고 소리가 커지는 곳(발음이 뭉개졌음 → 앞 35% 고정 대신 소리를 보고), 0.03~0.12초
        fs, fe = int(s0 * 1000 / FP), min(len(f0), int(s1 * 1000 / FP))
        en = np.log(sp[fs:fe].sum(1) + 1e-12) if fe > fs else np.zeros(1)
        on = next((q for q in range(fe - fs) if f0[fs + q] > 0 and en[q] > en.max() - 2.0), 0) * FP / 1000
        cons = min(max(on + 0.02, 0.03), 0.12, 0.5 * (t1 - t0))
        lastch = syl[k - 1][0][-1]
        has_coda = "가" <= lastch <= "힣" and (ord(lastch) - 0xAC00) % 28 != 0
        coda = min(0.07, 0.3 * (s1 - s0 - cons), 0.25 * (t1 - t0)) if has_coda else 0.0
        b0 = starts[gi]; b1 = starts[gi + 1] if gi + 1 < len(starts) else endb
        seg = [(max(a_, b0), min(e_, b1), m) for a_, e_, m in notes if e_ > b0 and a_ < b1] or [(b0, b1, 67)]
        for fi in range(int(t0 * 1000 / FP), min(NF, int(t1 * 1000 / FP))):
            tau = fi * FP / 1000; d = tau - t0
            # 받침(끝 자음)은 끝에 원래 길이로: 받침 있는 한글 음절이면 마지막 coda 초는 늘리지 않음 (받침까지 늘어나 '기이이일'처럼 뭉개졌음)
            if d < cons: ss = s0 + d
            elif d > (t1 - t0) - coda: ss = s1 - ((t1 - t0) - d)
            else: ss = s0 + cons + (d - cons) * (s1 - s0 - cons - coda) / max(t1 - t0 - cons - coda, 1e-3)
            si = min(len(f0) - 1, int(ss * 1000 / FP)); sp_out[fi] = sp[si]; ap_out[fi] = ap[si]
            beat = tau / BEAT; cur = next((m for a_, e_, m in seg if a_ <= beat < e_), seg[-1][2]); idx = [i for i, x in enumerate(seg) if x[2] == cur]
            target = np.log2(hz(cur))
            # 음 사이 미끄러짐: 음이 바뀐 뒤 40ms 동안 앞 음에서 옮겨 감
            for j, (a_, e_, m) in enumerate(seg):
                if a_ <= beat < e_ and j > 0 and (beat - a_) * BEAT < 0.04:
                    u = (beat - a_) * BEAT / 0.04; target = (1 - u) * np.log2(hz(seg[j - 1][2])) + u * target
            nl = next(((e_ - a_) * BEAT for a_, e_, m in seg if a_ <= beat < e_), 0)
            if nl > 0.4: target += 0.3 / 12 * np.sin(2 * np.pi * 5.5 * tau) * min(1, (d - 0.15) / 0.2 if d > 0.15 else 0)
            f0_out[fi] = 2 ** target if f0[si] > 0 else 0.0
        lips = blk.get("입글자"); gl = [lips[gi]] if lips else [x[0] for x in syl[k - n:k]]          # 터키어 음절은 비슷한 한글로 입 모양
        mouth.append({"음절": "".join(x[0] for x in syl[k - n:k]), "글자": gl, "시작초": round(t0, 3), "끝초": round(t1, 3)})
HUSK = float(sys.argv[sys.argv.index("--허스키") + 1]) if "--허스키" in sys.argv else float(cfg.get("허스키", 0.55))      # 기본 노래 톤 = 허스키 0.55 (사용자 결정 2026-11-29)
if HUSK > 0:                                                                   # 허스키 보이스 (사용자 2026-11-29): 높은 소리 쪽에 숨소리 + 음 높이를 잘게 흔들어 거친 결
    fr = np.linspace(0, SR / 2, ap_out.shape[1]); band = np.clip((fr - 800) / 2500, 0, 1) ** 0.7
    ap_out = ap_out + (1 - ap_out) * np.clip(HUSK * 0.85 * band, 0, 0.95)[None, :]
    jit = np.convolve(np.random.default_rng(3).normal(0, 1, len(f0_out)), np.ones(3) / 3, "same")
    f0_out = np.where(f0_out > 0, f0_out * (1 + 0.012 * HUSK * jit), 0)
    sp_out = sp_out * (1 + 0.6 * HUSK * band[None, :] * 0)                    # 음색 밝기는 그대로
FORM = float(sys.argv[sys.argv.index("--음색") + 1]) if "--음색" in sys.argv else float(cfg.get("음색", 0.93))       # 기본 노래 톤 = 음색 0.93 (알토, 사용자 결정 2026-11-29)
if FORM != 1.0:                                                                # 목소리 울림(포먼트) 옮기기: 1 보다 작으면 굵고 어둡게(알토 느낌, 사용자 2026-11-29)
    nb = sp_out.shape[1]; src_bins = np.arange(nb) / FORM
    sp_out = np.stack([np.interp(src_bins, np.arange(nb), row, right=row[-1]) for row in sp_out])
y = pw.synthesize(f0_out, np.ascontiguousarray(sp_out), np.ascontiguousarray(ap_out), SR, FP)
y = y / (np.abs(y).max() + 1e-9) * 0.9
sf.write(out_wav, y.astype(np.float32), SR)
json.dump(mouth, open(out_json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("노래", round(len(y) / SR, 1), "초 →", out_wav, "· 입 시각", len(mouth), "음절 →", out_json)
