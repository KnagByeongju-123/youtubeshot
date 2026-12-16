"""시험 컷 잇기 — 찍은 그림(프레임)들을 짧은 mp4 + 한 장 모음으로 (사용자 결정 2026-12-15·16 '컷파일들 연속으로 보이는 게 빠른 체크')

   사용: python 시험컷_잇기.py <결과이름> <그림폴더 또는 그림들…> [--fps 24] [--폭 640] [--칸 12] [--열 4]
     예) python 시험컷_잇기.py output/시험_돌담 output/시험/돌담딛기 output/시험/돌담넘기
     → output/시험_돌담.mp4 (소리 없음, 폴더 순서대로 이어 붙임) + output/시험_돌담.jpg (고르게 뽑은 12장, 번호 붙음)
   폴더 안 그림은 이름 순서(f0000.png …). 크기가 다른 그림이 섞여도 첫 그림 비율에 맞춰 줄임.
"""
import glob, os, subprocess, sys, tempfile

from PIL import Image, ImageDraw


def opt(k, d):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def main():
    args = [x for i, x in enumerate(sys.argv[1:], 1) if not x.startswith("--") and not sys.argv[i - 1].startswith("--")]
    if len(args) < 2:
        print(__doc__); sys.exit(1)
    out, srcs = args[0], args[1:]
    fps, W, N, C = int(opt("--fps", 24)), int(opt("--폭", 640)), int(opt("--칸", 12)), int(opt("--열", 4))
    fs = []
    for s in srcs:
        fs += sorted(f for e in ("png", "jpg", "jpeg", "webp") for f in glob.glob(os.path.join(s, f"*.{e}"))) if os.path.isdir(s) else [s]
    if not fs:
        sys.exit("그림이 없음")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    w0, h0 = Image.open(fs[0]).size; H = round(W * h0 / w0 / 2) * 2
    with tempfile.TemporaryDirectory() as td:
        for i, f in enumerate(fs):                      # 번호를 다시 매겨 여러 폴더를 한 줄로
            Image.open(f).convert("RGB").resize((W, H)).save(os.path.join(td, f"{i:05d}.png"))
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(fps), "-i", os.path.join(td, "%05d.png"),
                        "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "22", out + ".mp4"], check=True)
    # 한 장 모음: 처음부터 끝까지 고르게 N장, 왼쪽 위에 장 번호
    pick = [fs[round(k * (len(fs) - 1) / max(1, N - 1))] for k in range(min(N, len(fs)))]
    cw, ch = 480, round(480 * h0 / w0); R = (len(pick) + C - 1) // C
    sheet = Image.new("RGB", (cw * C, ch * R), "black"); d = ImageDraw.Draw(sheet)
    for k, f in enumerate(pick):
        x, y = (k % C) * cw, (k // C) * ch
        sheet.paste(Image.open(f).convert("RGB").resize((cw, ch)), (x, y))
        d.rectangle((x, y, x + 54, y + 20), fill="black"); d.text((x + 4, y + 4), str(fs.index(f)), fill="white")
    sheet.save(out + ".jpg", quality=86)
    print(f"끝: {out}.mp4 ({len(fs)}장, {len(fs) / fps:.1f}초) + {out}.jpg")


if __name__ == "__main__":
    main()
