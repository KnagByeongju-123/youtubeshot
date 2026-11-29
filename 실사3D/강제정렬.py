"""가사를 알고 있을 때 음절마다 시각 찾기 — 받아쓰기 모델(wav2vec2 CTC)에 가사 그대로를 맞춰 정렬(강제 정렬, Viterbi)
   (사용자 2026-11-29 '노래 발음이 좋지 않네': 받아쓰기 결과와 가사를 비교하던 발음시각.py 는 노래 한 줄 14음절 중 6~12개만 맞아 나머지를 어림으로 나눴음 → 다른 음절 소리가 늘어나 발음이 뭉개짐)
   한국어: kresnik/wav2vec2-large-xlsr-korean (음절 단위), 터키어: m3hrdadfi/wav2vec2-large-xlsr-turkish (글자 단위) — 모델에 없는 글자는 비슷한 글자로
   사용: .sd_venv/bin/python -X utf8 실사3D/강제정렬.py <녹음.wav> "<음절을 - 와 공백으로 나눈 가사>" <결과.json> [--말 ko|tr]
         한국어는 글자마다 음절이라 "위스키다르 가는 길에" 처럼 써도 됨. 결과 = [[음절, 시작초, 끝초], ...]"""
import sys, json
import numpy as np, soundfile as sf, librosa, torch
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor

a = sys.argv[1:]; wav, text, out = a[0], a[1], a[2]
LANG = a[a.index("--말") + 1] if "--말" in a else "ko"
M = {"ko": "kresnik/wav2vec2-large-xlsr-korean", "tr": "m3hrdadfi/wav2vec2-large-xlsr-turkish"}[LANG]
proc = Wav2Vec2Processor.from_pretrained(M); model = Wav2Vec2ForCTC.from_pretrained(M).eval()
voc = proc.tokenizer.get_vocab(); blank = proc.tokenizer.pad_token_id
w, sr = sf.read(wav); w = w.mean(1) if w.ndim > 1 else w; w = librosa.resample(w.astype(np.float32), orig_sr=sr, target_sr=16000)
with torch.no_grad(): lp = torch.log_softmax(model(proc(w, sampling_rate=16000, return_tensors="pt").input_values).logits[0], -1).numpy()
T = lp.shape[0]; dt = len(w) / 16000 / T
if LANG == "ko": syls = [c for c in text if "가" <= c <= "힣"]
else: syls = [s for wd in text.lower().replace("'", "").replace("’", "").split() for s in wd.split("-")]
def tok(ch):
    if ch in voc: return voc[ch]
    if LANG == "ko":                                                  # 모델에 없는 음절: 받침을 뺀 음절로
        b = chr(0xAC00 + (ord(ch) - 0xAC00) // 28 * 28); return voc.get(b, proc.tokenizer.unk_token_id)
    return voc.get({"â": "a", "î": "i", "û": "u"}.get(ch, ch), proc.tokenizer.unk_token_id)
units, owner = [], []                                                 # 맞출 토큰 줄 + 토큰이 속한 음절 번호
for i, s in enumerate(syls):
    for ch in (s if LANG != "ko" else [s]): units.append(tok(ch)); owner.append(i)
L = len(units); S = 2 * L + 1; ext = [blank if k % 2 == 0 else units[k // 2] for k in range(S)]
NEG = -1e9; al = np.full((T, S), NEG); bp = np.zeros((T, S), np.int16)
al[0, 0] = lp[0, blank]; al[0, 1] = lp[0, ext[1]]
for t in range(1, T):
    for s_ in range(S):
        c = [(al[t - 1, s_], 0)]
        if s_ >= 1: c.append((al[t - 1, s_ - 1], 1))
        if s_ >= 2 and ext[s_] != blank and ext[s_] != ext[s_ - 2]: c.append((al[t - 1, s_ - 2], 2))
        v, k = max(c); al[t, s_] = v + lp[t, ext[s_]]; bp[t, s_] = k
s_ = S - 1 if al[T - 1, S - 1] >= al[T - 1, S - 2] else S - 2; path = [0] * T
for t in range(T - 1, -1, -1):
    path[t] = s_; s_ -= bp[t, s_]
first = {}; last = {}
for t, s_ in enumerate(path):
    if s_ % 2 == 1:
        i = owner[s_ // 2]; first.setdefault(i, t); last[i] = t
res = []
for i, s in enumerate(syls):
    st = first.get(i, last.get(i - 1, 0)) * dt
    en = (first[i + 1] * dt) if i + 1 in first else (last.get(i, first.get(i, 0)) * dt + 0.25)
    res.append([s, round(st, 3), round(max(en, st + 0.03), 3)])
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False)
print(f"강제 정렬: 음절 {len(syls)}개 → {out}"); print(" ".join(f"{s}:{b:.2f}" for s, b, _ in res))
