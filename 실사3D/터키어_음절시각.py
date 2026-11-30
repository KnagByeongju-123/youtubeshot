"""터키어 녹음에서 음절마다 시각 찾기 — 터키어 받아쓰기(wav2vec2 m3hrdadfi/wav2vec2-large-xlsr-turkish)가 글자를 처음 낸 시각을 가사와 맞춤 (사용자 2026-11-29 '터키 발음을 할 수 있는 게 어때')
   사용: .sd_venv/bin/python 실사3D/터키어_음절시각.py <녹음.wav> "Üs-kü-da-ra gi-der …" <결과.json>  (음절은 - 와 공백으로 나눔)"""
import sys, json, difflib, numpy as np, soundfile as sf, librosa, torch
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
M = "m3hrdadfi/wav2vec2-large-xlsr-turkish"
proc = Wav2Vec2Processor.from_pretrained(M); model = Wav2Vec2ForCTC.from_pretrained(M).eval()
wav, text_syl, out = sys.argv[1], sys.argv[2], sys.argv[3]          # text_syl: 음절을 - 와 공백으로 나눈 글 (Üs-kü-da-ra gi-der …)
w, sr = sf.read(wav); w = w.mean(1) if w.ndim > 1 else w; w = librosa.resample(w.astype(np.float32), orig_sr=sr, target_sr=16000)
with torch.no_grad(): lg = model(proc(w, sampling_rate=16000, return_tensors="pt").input_values).logits[0]
ids = lg.argmax(-1).numpy(); voc = {v: k for k, v in proc.tokenizer.get_vocab().items()}; dt = len(w) / 16000 / len(ids)
chars = []; prev = None
for i, t in enumerate(ids):
    if t != prev and voc[t] not in ("<pad>", "<s>", "</s>", "|"): chars.append((voc[t].lower(), i * dt))
    prev = t
heard = "".join(c for c, _ in chars); print("들림:", heard)
syls = [s for wd in text_syl.lower().replace("'", "").split() for s in wd.split("-")]
flat = "".join(syls); pos = []; k = 0
for s in syls: pos.append(k); k += len(s)
sm = difflib.SequenceMatcher(None, flat, heard, autojunk=False); tmap = {}
for a_, b_, n_ in sm.get_matching_blocks():
    for j in range(n_): tmap[a_ + j] = chars[b_ + j][1]
st = []
for i, p in enumerate(pos):
    ts = [tmap[q] for q in range(p, p + len(syls[i])) if q in tmap]; st.append(min(ts) if ts else None)
known = [i for i, x in enumerate(st) if x is not None]
for i in range(len(st)):                                             # 못 찾은 음절은 앞뒤 사이로
    if st[i] is None:
        lo = max([j for j in known if j < i], default=None); hi = min([j for j in known if j > i], default=None)
        st[i] = (st[lo] + (st[hi] - st[lo]) * (i - lo) / (hi - lo)) if lo is not None and hi is not None else (st[lo] + 0.2 * (i - lo) if lo is not None else st[hi] - 0.2 * (hi - i))
end = len(w) / 16000 - 0.1
res = [[s, round(st[i], 3), round(st[i + 1] if i + 1 < len(st) else min(end, st[i] + 0.45), 3)] for i, s in enumerate(syls)]
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False); print("맞춘 음절", len(known), "/", len(syls)); print(res)
