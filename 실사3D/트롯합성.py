"""트로트 밴드 영상 합치기 (사용자 2026-12-14): 빈 무대(bg/####.png) 위에 연주자 층(투명 바탕 ####.png)을 카메라에서 먼 연주자부터 겹침 → 장 그림 → mp4(+곡)
   층 폴더 이름 = 카메라표 '연주자' 이름(드럼·건반·베이스·일렉·아코디언). 4×4 빈 그림 = 그 장엔 화면에 없음
   사용: .supertonic_venv/bin/python -X utf8 실사3D/트롯합성.py <카메라표.json> <층 폴더(bg/·드럼/·…)> <결과.mp4> [--곡 곡.wav] [--시작장 0 --끝장 N] [--장만]"""
import sys, os, json, math, subprocess
from PIL import Image
a = sys.argv[1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
J = json.load(open(a[0], encoding="utf-8")); root, out = a[1], a[2]
N = J["장수"]; i0, i1 = int(opt("--시작장", "0")), min(int(opt("--끝장", str(N))), N)
fd = os.path.splitext(out)[0] + "_장"; os.makedirs(fd, exist_ok=True)
names = list(J["연주자"])   # 모든 연주자 층이 있어야 함 (2026-12-14: 3번 조각에서 아코디언 층이 빠진 채 합쳐져 6초쯤 아코디언이 사라졌음)
miss = []
for i in range(i0, i1):
    bp = os.path.join(root, "bg", f"{i:04d}.png")
    if not os.path.exists(bp): miss.append(("bg", i)); continue
    im = Image.open(bp).convert("RGBA"); c = J["카메라"][i]; cl = c["loc"]
    order = sorted(names, key=lambda n: -math.dist(cl, (J["연주자"][n][0], J["연주자"][n][1], 1.0)))
    for n in order:
        lp = os.path.join(root, n, f"{i:04d}.png")
        if not os.path.exists(lp): miss.append((n, i)); continue
        ly = Image.open(lp)
        if ly.size[0] < 16: continue                                     # 4×4 빈 그림 = 화면에 없음
        if ly.size != im.size: ly = ly.convert('RGBA').resize(im.size, Image.LANCZOS)   # 층이 카메라표 크기(640x360)로 찍혀 무대(960x540)보다 작음 (2026-12-14)
        im = Image.alpha_composite(im, ly.convert("RGBA"))
    im.convert("RGB").save(os.path.join(fd, f"{i:04d}.jpg"), quality=93)
if miss: print("빠진 그림", len(miss), "개 — 처음 몇 개:", miss[:10]); sys.exit("층 그림이 빠져 영상을 만들지 않음 — 찍기.sh 를 다시 켜서 빠진 장을 찍은 뒤 합침")
if "--장만" not in a:
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(J["fps"]), "-start_number", str(i0), "-i", os.path.join(fd, "%04d.jpg")]
    if opt("--곡"): cmd += ["-ss", f"{i0 / J['fps']:.4f}", "-i", opt("--곡"), "-shortest", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", out]
    subprocess.run(cmd, check=True); print("영상", out)
