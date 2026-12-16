"""모델 편집기에서 '저장' 탭의 모델값 글 한 줄을 실제 3D 인물(.blend·GLB·가닥 머리·시트)에 넣음
   (사용자 2026-12-11 '얼굴편집기를 업데이트하여 모델편집기를 만들고 머리스타일 및 신체조건 의상도 포함')
   글 모양: 모델값(여자모델1번): 모양=k=v,... | 체형=weight=0.8,... | 머리=bob02 | 머리색=#e7c88d,#6a2c9c,0.4 | 머리모양=길이=0.3,부피=0.2 | 옷=a+b
            아직 없는 번호: 모델값(여자모델5번·0번바탕): … → 0번 blend 를 바탕으로 5번을 만듦
   하는 일(차례로):
     ① 얼굴형_바꾸기.py  --모양(얼굴·몸 부위) --체형(MakeHuman 체형값, 뼈대도 다시 맞춤) --옷 --머리(MakeHuman 머리 껍데기)
     ② 머리를 바꿨거나 머리색을 바꿨으면 판머리_가닥.py: 그 머리 모양을 따라 한 올씩 가닥 머리 + 두 색 섞기(색 1 = 바탕, 색 2 = 그 비율의 가닥)
        (머리색만 바꾸고 머리 이름이 없으면 지금 머리를 다시 만들 수 없어 → 가닥 npz 의 색만 바꿈)
     ③ MPFB_촬영용.py --표정키 --이내림 0.003 → GLB, ④ 시트(앞·옆·옆·뒤 + 얼굴 2장)
   사용(저장소 맨 위에서): .supertonic_venv/bin/python -X utf8 실사3D/모델값_적용.py "<모델값 글>" [--결과 <폴더>] [--저장] [--시트없음] [--번호 N(다른 번호로 저장)]
     기본은 시험: output/모델값/<번호>번/ 에 결과(blend·glb·npz·시트)만 만듦
     --저장: models/glb/여자아나운서<번호>.blend·.glb·.가닥머리.npz 에 덮어씀(예전 것은 깃 기록에)"""
import sys, os, re, json, subprocess, shutil, numpy as np

a = sys.argv[1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
txt = a[0].strip()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
m = re.match(r"모델값\((.+?)\)\s*:\s*(.*)", txt, re.S); assert m, "모델값(이름): … 모양이 아님"
name, body = m.group(1).strip(), m.group(2)
num = re.search(r"(\d+)", name).group(1)
_bm = re.search(r"(\d+)번\s*바탕", name)                                 # '여자모델5번·0번바탕' = 아직 없는 5번을 0번(기본)에서 만듦(사용자 2026-12-11 '만들지않은 모델은 0번(기본)으로')
if _bm: num = opt("--번호", num); src_num = _bm.group(1)
else: src_num, num = num, opt("--번호", num)                            # --번호 N: 편집기 모델(글 속 번호)의 값을 다른 번호로 저장(사용자 2026-12-11 '모델 2번으로 덮어쓰기')
V = {}
for part in body.split("|"):
    if "=" in part:
        k, v = part.split("=", 1); V[k.strip()] = v.strip()
if "슬라이더" in V:                                                     # 짧은 꼴(편집기 '갱신' 버튼이 보냄, 4KB 한도): 슬라이더id=값 → MakeHuman target 이름 둘로 풀어 '모양'에 더함
    SL = {x["id"]: x for x in json.load(open(f"실사3D/모델편집기/m/{src_num}/body.json", encoding="utf-8"))["sliders"]}; out = []
    for kv in V.pop("슬라이더").split(","):
        if "=" not in kv: continue
        k, v = kv.split("="); x = SL[k.strip()]; v = float(v)
        out += [f"{n}={(-v if v < 0 else 0):g}" for n in x["neg"]] + [f"{n}={(v if v > 0 else 0):g}" for n in x["pos"]]
    V["모양"] = ",".join(([V["모양"]] if V.get("모양") else []) + out)
SRC = f"models/glb/여자아나운서{src_num}.blend"; assert os.path.exists(SRC), SRC
OUT = opt("--결과", f"output/모델값/{num}번"); os.makedirs(OUT, exist_ok=True)
ENV = dict(os.environ, BLENDER_USER_RESOURCES=f"{ROOT}/models/blender_user")
BPY = [".bpy_venv/bin/python", "-I"]
def run(cmd):
    print("▶", " ".join(cmd)[:300], flush=True); subprocess.run(cmd, check=True, env=ENV)

def lin(h):                                                    # '#e7c88d' → 선형 RGB (블렌더 색)
    c = [int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [round(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4, 4) for x in c]
import colorsys
def hair_col(h):
    """자연 머리색(금발·갈색·검정·적갈색)은 멜라닌으로 — '색' 그대로 넣으면 금발이 회색으로 보였음(시험 2026-12-11), 보라·파랑 같은 색은 색 그대로"""
    r, g, b = [int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]; hu, sa, va = colorsys.rgb_to_hsv(r, g, b)
    if sa < 0.12 and va > 0.55:                                         # 흰색·은색·밝은 회색은 색 그대로(멜라닌으로 바꾸면 연한 금발 → 올리브 갈색으로 보였음, 사용자 2026-12-11 '은색으로')
        return {"색": [round(min(x, 0.8), 4) for x in lin(h)]}
    if sa < 0.12 or (10 / 360 <= hu <= 50 / 360 and sa < 0.8):
        return {"멜라닌": round(min(1, max(0, 1.15 - 1.05 * va)), 3), "붉은기": round(min(1, max(0, (r - b) / max(r, 1e-3))), 3)}
    return {"색": lin(h)}
cfg = None
if "머리색" in V:
    c = [x.strip() for x in V["머리색"].split(",")]
    cfg = hair_col(c[0])
    if len(c) > 1 and float(c[2] if len(c) > 2 else 0.4) > 0:
        cfg["색2"] = hair_col(c[1]); cfg["색2비율"] = float(c[2] if len(c) > 2 else 0.4)
    r2 = float(c[2]) if len(c) > 2 else 0.4; L1 = lin(c[0]); L2 = lin(c[1]) if len(c) > 1 else L1
    cfg["받침색"] = [round(((1 - r2) * u + r2 * v) * 0.2, 4) for u, v in zip(L1, L2)]   # 두피 덮개 = 두 색을 비율대로 섞어 어둡게(0.35 는 은색 머리에서 정수리 덮개가 밝게 떠 보였음 → 0.2) (바탕색만 쓰니 흰 머리 88% 사이로 검은 얼룩이 보였음)

# ① 모양·체형·옷·머리 껍데기
step1 = f"{OUT}/1_모양.blend"; cmd = BPY + ["실사3D/얼굴형_바꾸기.py", "--", SRC, step1]
if V.get("모양"): cmd += ["--모양", V["모양"]]
if V.get("체형"): cmd += ["--체형", V["체형"]]
if V.get("옷"): cmd += ["--옷", V["옷"]]
if V.get("머리"): cmd += ["--머리", V["머리"]]
if "눈썹" in V: cmd += ["--눈썹", V["눈썹"] or "크기=0"]              # 눈썹 크기·모양·색·진하기(편집기 '눈썹', 빈 값 = 처음 눈썹으로)
if V.get("피부"): cmd += ["--피부그림", V["피부"]]                    # 얼굴 사진을 입힌 피부 그림(얼굴피부_입히기.py 가 만듦)
if V.get("포즈"): cmd += ["--포즈", V["포즈"]]                        # MakeHuman 포즈(편집기 '포즈' 탭)
if V.get("재질"):                                                    # 편집기 '재질(피부·눈)': 재질=피부:<이름>,눈:<이름>,눈썹:<이름>,속눈썹:<이름> (MakeHuman .mhmat, 사용자 2026-12-12)
    for it in V["재질"].split(","):
        if ":" in it:
            k_, v_ = [x.strip() for x in it.split(":", 1)]
            o_ = {"피부": "--피부", "눈": "--눈색", "눈썹": "--눈썹재질", "속눈썹": "--속눈썹"}.get(k_)
            if o_ and v_: cmd += [o_, v_]
run(cmd)
final = f"{OUT}/여자아나운서{num}.blend"; npz = f"{OUT}/여자아나운서{num}.가닥머리.npz"
old_npz = SRC[:-6] + ".가닥머리.npz"   # 원본(편집기 모델)의 가닥
# ② 가닥 머리
if V.get("머리"):
    c_ = dict(cfg or {"멜라닌": 0.66, "붉은기": 0.45})
    _mo = []
    if V.get("머리모양"):                                              # 머리모양=길이=0.3,부피=0.2 (편집기 '머리 모양 다듬기', 사용자 2026-12-16)
        _hs = {}
        for it in V["머리모양"].split(","):
            if "=" in it: k_, v_ = it.split("=", 1); _hs[k_.strip()] = float(v_)
        _mo = ["--모양조절", json.dumps(_hs, ensure_ascii=False)]
    run(BPY + ["실사3D/판머리_가닥.py", "--", step1, final, "--판", V["머리"], "--설정", json.dumps(c_, ensure_ascii=False), "--가닥저장", npz] + _mo)
else:
    shutil.copy(step1, final)
    if os.path.exists(old_npz):
        d = dict(np.load(old_npz, allow_pickle=True))
        if cfg:                                                # 머리색만 바뀜 → npz 설정의 색만 바꿈 (블렌드 속 LongHair 재질은 촬영 도구가 npz 로 다시 만듦)
            c0 = json.loads(str(d["cfg"])) if "cfg" in d else {}
            for k in ("색", "색2", "색2비율", "흡수", "멜라닌", "붉은기", "받침색"): c0.pop(k, None)
            c0.update(cfg); d["cfg"] = np.array(json.dumps(c0, ensure_ascii=False))
        np.savez_compressed(npz, **d)
# ②-2 옷 겹침 정리: 살·하의가 상의를 뚫고 나온 곳 — 상의를 밀어내고 덮인 살·하의를 감춤 (사용자 2026-12-12 11번)
run(BPY + ["실사3D/옷겹침_정리.py", "--", final])
# ③ GLB
glb = final[:-6] + ".glb"
run(BPY + ["실사3D/MPFB_촬영용.py", final, glb, "--표정키", "--이내림", "0.003"])
# ④ 시트
if "--시트없음" not in a:
    run(BPY + ["실사3D/얼굴형_바꾸기.py", "--", final, f"{OUT}/_시트용.blend", "--시트", f"{OUT}/시트", f"여자모델{num}번"])
open(f"{OUT}/모델값.txt", "w", encoding="utf-8").write(f"모델값({name}): " + " | ".join(f"{k}={v}" for k, v in V.items()) + "\n")   # 짧은 꼴도 풀어 적음
if "--저장" in a:
    for f in (final, glb, npz):
        if os.path.exists(f): shutil.copy(f, "models/glb/" + os.path.basename(f)); print("덮어씀", "models/glb/" + os.path.basename(f))
print("끝", OUT)
