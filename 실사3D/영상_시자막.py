"""완성 영상에 시·가사 번안 글 넣기 (사용자 결정 2026-12-05 '완성된 작품에 가사나 느낌 넣기', '나눔명조 굵게',
   '외국 가사 번안이나 시 번안', '글은 좌우 여백 공간에 자유롭게 배치', '알아서 배치하고 시적으로', '불어는 필요 없음')
   · 글 = 저작권이 끝난 외국 시·가사(작가 사후 70년 넘음)를 Claude 가 직접 우리말로 번안(이미 나온 한국어 번역은 번역자 저작권 → 쓰지 않음)
     원문(외국어)은 넣지 않고, 첫머리 오른쪽 아래에 출처 한 줄만 작게 ('샤를 보들레르, 「저녁의 조화」(1857) 번안')
   · 곡 악절마다 한 구절, 1초에 걸쳐 나타났다 사라짐. 한 줄은 짧게(9~11자) 2~3줄로 끊어 시처럼
   · 자리: 구절이 나오는 동안 처음·가운데·끝 장면을 격자로 보고(--격자), 인물과 겹치지 않는 좌우 빈 곳(하늘·벽·바닥)에 둠
   글꼴: 나눔명조 ExtraBold 34px(960×540 기준, 크기에 비례), 흰 글자 + 검은 그림자
   사용:
     python3 실사3D/영상_시자막.py <영상.mp4> <구절.txt> <결과.mp4> [--출처 "…"] [--크기 34]
     python3 실사3D/영상_시자막.py <영상.mp4> <구절.txt> <격자.jpg> --격자     ← 구절마다 처음·가운데·끝 장면(격자선)을 모아 봄 → 자리 정하기
     python3 실사3D/영상_시자막.py <결과.mp4> <구절.txt> <확인.jpg> --확인     ← 넣은 뒤 구절마다 두 장면을 모아 겹침 검수
   구절.txt 한 줄 = 시작초|끝초|L 또는 R 또는 C|위쪽 위치(화면 높이 비율 0~1)|글 (줄바꿈은 \\n)
     예) 1.2|7.6|L|0.06|이제 오는구나\\n꽃들이 향로처럼\\n피어오르는 저녁
   예: 실사3D/바이올린영상3/저녁의조화_구절.txt
"""
import os, sys, subprocess, tempfile

a = sys.argv[1:]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
src, lines_p, out = a[0], a[1], a[2]
KO = "/usr/share/fonts/truetype/nanum/NanumMyeongjoExtraBold.ttf"
CR = "/usr/share/fonts/truetype/nanum/NanumMyeongjo.ttf"
GO = "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"
rows = []
for l in open(lines_p, encoding="utf-8").read().strip().split("\n"):
    if not l.strip() or l.startswith("#"): continue
    s, e, side, y, k = l.split("|")[:5]
    rows.append((float(s), float(e), side.strip().upper(), float(y), k.replace("\\n", "\n")))
tmp = tempfile.mkdtemp(prefix="시자막_")

def ff(*args): subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", *args], check=True)

def sheet(video, times, path, cols, grid):
    ims = []
    for i, t in enumerate(times):
        p = os.path.join(tmp, f"s{i:03d}.png")
        vf = "scale=400:-1" + (",drawgrid=w=100:h=56:color=yellow@0.35" if grid else "") + f",drawtext=fontfile='{GO}':text='{t:.1f}':x=4:y=4:fontsize=16:fontcolor=yellow"
        ff("-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", vf, p); ims.append(p)
    while len(ims) % cols: ims.append(ims[-1])
    ins = sum((["-i", p] for p in ims), []); n = len(ims) // cols
    fc = "".join(f"{''.join(f'[{r*cols+c}]' for c in range(cols))}hstack=inputs={cols}[r{r}];" for r in range(n))
    fc += "".join(f"[r{r}]" for r in range(n)) + (f"vstack=inputs={n}" if n > 1 else "copy")
    ff(*ins, "-filter_complex", fc, path); print("저장", path)

if "--격자" in a:
    sheet(src, [t for s, e, *_ in rows for t in (s + 0.4, (s + e) / 2, e - 0.4)], out, 3, True); sys.exit()
if "--확인" in a:
    sheet(src, [t for s, e, *_ in rows for t in (s + 1.3, e - 1.3)], out, 2, False); sys.exit()

W = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width", "-of", "csv=p=0", src],
                       capture_output=True, text=True).stdout.strip() or 960)
k = W / 960; size = int(float(opt("--크기", "34")) * k); m = int(56 * k)
def A(s, e, f=1.0): return f"if(lt(t,{s}),0,if(lt(t,{s+f}),(t-{s})/{f},if(lt(t,{e-f}),1,if(lt(t,{e}),({e}-t)/{f},0))))"
fl = []
for i, (s, e, side, y, txt) in enumerate(rows):
    p = os.path.join(tmp, f"k{i}.txt"); open(p, "w", encoding="utf-8").write(txt)
    al = {"R": "right", "L": "left", "C": "center"}[side]; x = {"R": f"w-text_w-{m}", "L": f"{m}", "C": "(w-text_w)/2"}[side]
    fl.append(f"drawtext=fontfile='{KO}':textfile='{p}':fontsize={size}:line_spacing={int(12*k)}:text_align={al}:fontcolor=white:alpha='{A(s,e)}'"
              f":x={x}:y=h*{y}:shadowcolor=black@0.75:shadowx={max(1,int(2*k))}:shadowy={max(1,int(2*k))}")
cr = opt("--출처", "")
if cr:
    p = os.path.join(tmp, "출처.txt"); open(p, "w", encoding="utf-8").write(cr); s0 = rows[0][0] if rows else 0.5
    fl.append(f"drawtext=fontfile='{CR}':textfile='{p}':fontsize={int(17*k)}:fontcolor=white:alpha='{A(max(0.5,s0-0.2), rows[0][1] if rows else 7)}*0.8'"
              f":x=w-text_w-{m}:y=h-{int(44*k)}:shadowcolor=black@0.7:shadowx=1:shadowy=1")
ff("-i", src, "-vf", ",".join(fl), "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "copy", out)
print("저장", out, "— 다음:", f"python3 {sys.argv[0]} {out} {lines_p} 확인.jpg --확인 (인물과 겹치는지)")
