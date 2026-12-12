"""모델 편집기 '재질' 자료 만들기 (사용자 2026-12-12 'Makerhuman에서 받은 Material 등도 추가되게' — 피부·눈동자 색·눈썹·속눈썹)
   MPFB data 의 .mhmat(시스템 + 커뮤니티 묶음 skins01~03·system_eye_materials01~02, 모두 CC0) 그림을 편집기용으로 줄여
   실사3D/모델편집기/mat/ 에 씀:  list.json(이름·한국어 이름표·작은 미리보기), skin_<n>.json(피부 그림 1024, 여러 개씩 묶음), small.json(눈·눈썹·속눈썹 그림)
   파일 수를 적게(아티팩트 한 판 511개 한도) — 그림을 base64 로 묶어 넣음
   사용(저장소 맨 위): python3 실사3D/편집기_재질자료.py      (먼저 bash 실사3D/준비.sh 재질 — 커뮤니티 재질 묶음 받기)"""
import os, glob, json, io, base64
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
DATA = "models/blender_user/extensions/.user/user_default/mpfb/data"; OUT = "실사3D/모델편집기/mat"; os.makedirs(OUT, exist_ok=True)
SKIP = ("genitals", "annotated", "special_suit")                     # 편집기에 안 넣는 것(성기 그림 포함 피부, 설명 글씨 그림, 몸에 그린 옷)
KO = {"young": "젊은", "middleage": "중년", "middle": "중년", "aged": "", "old": "노년", "asian": "동양인", "african": "아프리카계", "caucasian": "서양인", "eurasian": "유라시아",
      "female": "여자", "male": "남자", "light": "밝은", "dark": "어두운", "skin": "피부", "freckles": "주근깨", "tattooed": "문신", "tattoos": "문신", "zombie": "좀비",
      "blue": "파랑", "green": "초록", "brown": "갈색", "grey": "회색", "gray": "회색", "ice": "얼음빛", "lightblue": "연파랑", "deepblue": "짙은 파랑", "bluegreen": "청록",
      "brownlight": "밝은 갈색", "amber": "호박색", "hazel": "헤이즐", "red": "빨강", "yellow": "노랑", "white": "흰", "black": "검정", "violet": "보라", "purple": "보라",
      "eyes": "눈", "eye": "눈", "anime": "애니", "toon": "만화", "eyebrow": "눈썹", "eyelashes": "속눈썹", "indian": "인도", "redhead": "빨강머리", "bronze": "구릿빛"}
def ko(n):
    t = [KO.get(w, w) for w in n.replace("-", "_").split("_") if w and not w.isdigit() or w.isdigit()]
    s = " ".join(w for w in t if w).strip(); return s if s != n.replace("_", " ") else n.replace("_", " ")
def durl(im, fmt, q=82):
    b = io.BytesIO(); im.save(b, fmt, **({"quality": q} if fmt == "JPEG" else {"optimize": True}))
    return f"data:image/{'jpeg' if fmt == 'JPEG' else 'png'};base64," + base64.b64encode(b.getvalue()).decode()
def tex(mh):
    for l in open(mh, encoding="utf-8", errors="ignore"):
        p = l.split()
        if len(p) >= 2 and p[0] == "diffuseTexture":
            f = os.path.join(os.path.dirname(mh), " ".join(p[1:]))
            return f if os.path.exists(f) else next(iter(glob.glob(f"{DATA}/**/{os.path.basename(f)}", recursive=True)), None)
def thumb(mh, img):
    t = mh[:-6] + ".thumb"; im = Image.open(t) if os.path.exists(t) else img
    im = im.convert("RGB"); im.thumbnail((72, 72)); return durl(im, "JPEG", 75)
L = {"skin": [], "eye": [], "brow": [], "lash": []}; small = {"eye": {}, "brow": {}, "lash": {}}; chunk = {}; ci = 0
for kind, pat, size in [("skin", f"{DATA}/skins/*/*.mhmat", 1024), ("eye", f"{DATA}/eyes/materials/**/*.mhmat", 256),
                        ("brow", f"{DATA}/eyebrows/eyebrow0*/*.mhmat", 512), ("lash", f"{DATA}/eyelashes/eyelashes0*/*.mhmat", 512)]:
    for mh in sorted(glob.glob(pat, recursive=True)):
        k = os.path.basename(mh)[:-6]
        if any(s in k for s in SKIP): continue
        f = tex(mh)
        if not f: print("그림 없음", mh); continue
        im = Image.open(f); im.load(); im.thumbnail((size, size), Image.LANCZOS)
        it = {"key": k, "label": ko(k), "thumb": thumb(mh, im)}
        if kind == "skin":
            chunk[k] = durl(im.convert("RGB"), "JPEG"); it["c"] = ci
            if len(chunk) >= 10: json.dump(chunk, open(f"{OUT}/skin_{ci}.json", "w")); chunk = {}; ci += 1
        else: small[kind][k] = durl(im.convert("RGBA"), "PNG")
        L[kind].append(it)
if chunk: json.dump(chunk, open(f"{OUT}/skin_{ci}.json", "w"))
json.dump(small, open(f"{OUT}/small.json", "w")); json.dump(L, open(f"{OUT}/list.json", "w", encoding="utf-8"), ensure_ascii=False)
print({k: len(v) for k, v in L.items()}, "피부 묶음", ci + (1 if chunk else 0))
for f in sorted(os.listdir(OUT)): print(f, os.path.getsize(f"{OUT}/{f}") // 1024, "KB")
