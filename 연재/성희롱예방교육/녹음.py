"""성희롱 예방교육 나레이션: 대본.txt 문장마다 성우(F8)로 녹음 → 문장 사이 쉼을 넣어 하나로 + 문장 시각표(초)
   tts_clean(프로그램의 읽기 규칙·쉼표)을 거쳐 성우에게 넘김. 사용: .supertonic_venv/bin/python -X utf8 연재/성희롱예방교육/녹음.py [--성우 F8] [--다시 3,7]"""
import json, os, re, subprocess, sys, wave
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, ROOT)
from shorts_novel_maker_supertonic import tts_clean
a = sys.argv[1:]; VOICE = a[a.index("--성우") + 1] if "--성우" in a else "F7"   # 사용자 2026-11-29: F7(KSS, 비상업용)
REDO = {int(x) for x in a[a.index("--다시") + 1].split(",")} if "--다시" in a else None
lines = [l.strip() for l in open(os.path.join(HERE, "대본.txt"), encoding="utf-8") if l.strip()]
sents = []; chap = -1
for l in lines:
    if l.startswith("##"): chap += 1; continue
    sents.append((chap, l))
W = os.path.join(HERE, "_녹음"); os.makedirs(W, exist_ok=True)
env = dict(os.environ, PYTHONUTF8="1")
w = subprocess.Popen([os.path.join(ROOT, ".supertonic_venv/bin/python"), "-X", "utf8", "-u", os.path.join(ROOT, "supertonic_local_worker.py"),
                      "--model-dir", os.path.join(ROOT, "supertonic_assets")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8", bufsize=1, env=env)
json.loads(w.stdout.readline())
for k, (c, s) in enumerate(sents):
    out = os.path.join(W, f"s{k:03d}.wav")
    if os.path.exists(out) and (REDO is None or k not in REDO): continue
    w.stdin.write(json.dumps({"text": tts_clean(s), "voice": VOICE, "speed": 1.0, "steps": 5, "lang": "ko", "out": out}, ensure_ascii=False) + "\n")
    r = json.loads(w.stdout.readline()); print(k, "ok" if r.get("ok") else r, s[:30])
w.stdin.close()
# 이어 붙이기: 문장 사이 0.45초, 장 바뀔 때 1.0초, 처음 0.6초
lst = []; t = 0.6; tl = []
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "1.0", os.path.join(W, "_sil.wav")], check=True)
parts = []
def dur(f): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)
for k, (c, s) in enumerate(sents):
    f = os.path.join(W, f"s{k:03d}.wav"); d = dur(f)
    gap = 0.6 if k == 0 else (1.0 if c != sents[k - 1][0] else 0.45)
    if k: t += gap
    else: t = gap
    tl.append([round(t, 3), round(t + d, 3), s, c]); t += d
    parts.append((gap, f))
fc = []; inputs = []
for i, (g, f) in enumerate(parts):
    inputs += ["-i", f]; fc.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=mono,adelay={int(g*1000)}[a{i}]")
fc.append("".join(f"[a{i}]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1,apad=pad_dur=1.5[o]")
subprocess.run(["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", ";".join(fc), "-map", "[o]", "-ac", "1", "-ar", "44100", "-b:a", "128k", os.path.join(HERE, "나레이션.mp3")], check=True)
json.dump(tl, open(os.path.join(HERE, "시각표.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("문장", len(sents), "길이 %.1f초" % (t + 1.5), "→", os.path.join(HERE, "나레이션.mp3"))
