"""MakeHuman 커뮤니티 '모양(target)' 묶음 설치 (사용자 2026-12-12 '이런것도 적용되게' — 손마디·손바닥 살·코·귀·볼 모양 target)
   묶음 zip(또는 풀어 둔 폴더)의 *.target 을 MPFB targets/community/<이름>.target.gz 로 넣고 이름표(실사3D/커뮤니티모양.json)에 적음
   → 모델편집기_자료.py 가 '얼굴 추가 모양'·'몸 추가 모양' 슬라이더로 만들고, 얼굴형_바꾸기.py --모양 이 그대로 씀(이름 = 슬라이더 id)
   사용(저장소 맨 위): python 실사3D/커뮤니티모양_설치.py            기본 묶음 5개(hands01·arms01·cheek01·ears01·nose01, 모두 CC0)를 받아 설치
                       python 실사3D/커뮤니티모양_설치.py <zip|폴더> ...  내가 받은 묶음 설치(이름표에 없는 것은 영어 이름 그대로)"""
import sys, os, glob, gzip, json, zipfile, shutil, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
TG = "models/blender_user/extensions/user_default/mpfb/data/targets/community"; DL = "models/mpfb_dl/targets"; LAB = "실사3D/커뮤니티모양.json"
FACE = {"nose", "ears", "ear", "cheek", "eyes", "eyebrows", "mouth", "chin", "forehead", "head", "neck", "jaw", "lips", "face", "teeth"}
KO = {  # 이름 → 한국어 이름표
    "jujube_knobby_knuckles": "손마디 울퉁불퉁", "mindfront_hand_fingers_correction": "손가락 끝 다듬기", "mindfront_hand_hypothenar": "손바닥 새끼 쪽 살",
    "mindfront_hand_thenar_eminence": "손바닥 엄지 아래 살",
    "elvs_ladies_elbow_dimples": "팔꿈치 보조개", "mindfront_arm_lower_shape": "아래팔 근육 모양", "mindfront_arm_upper_shape": "위팔 근육 모양",
    "mindfront_arm_wrist_ulna": "손목뼈 볼록", "mindfront_armpit": "겨드랑이 모양",
    "elvs_chipmunk_cheeks_high_1": "볼 통통(위)", "elvs_chipmunk_cheeks_low_1": "볼 통통(아래)", "elvs_high_chubby_cheekbones_1": "높고 통통한 광대",
    "elvs_jowls_1": "처진 턱살", "elvs_sunken_cheeks_1": "홀쭉한 볼",
    "elvs_ear_flap_bottom_out": "귓바퀴 아래 벌어짐", "elvs_flap_ears_1": "벌어진 귀 1", "elvs_flap_ears_2": "벌어진 귀 2", "elvs_flap_ears_3": "벌어진 귀 3",
    "jujube_ear_canal": "귓구멍 깊게", "mindfront_ear_details": "귀 주름 자세히", "mindfront_ear_in": "귀 안쪽으로 붙임", "rehmanpolanski_ear_flatten": "귀 납작",
    "elvs_bulbous_nose_1": "둥근 주먹코", "elvs_nose_widening_1": "코 넓게", "habanero_nostril_alar_rounding": "콧방울 둥글게", "jujube_greek_statue_nose": "그리스 조각상 코",
    "jujube_nasiolabial_sharp_angle": "코밑 각 날카롭게", "jujube_nasolabial_angle_crease": "코밑 주름", "jujube_nose_straight_columella": "콧기둥 곧게",
    "jujube_nostril_bean_shape": "콧구멍 콩 모양", "jujube_nostril_deepen": "콧구멍 깊게", "jujube_nostril_rim_sharp": "콧구멍 테두리 또렷", "jujube_nostril_shrink": "콧구멍 작게",
    "jujube_nostril_up": "콧구멍 위로", "mindfront_nose_alar_crease": "콧방울 주름", "mindfront_nose_hole_center": "콧구멍 가운데로", "mindfront_nose_hole_up": "콧구멍 위로 2"}
BASE = ["hands01", "arms01", "cheek01", "ears01", "nose01"]
srcs = sys.argv[1:]
if not srcs:
    os.makedirs(DL, exist_ok=True)
    for p in BASE:
        f = f"{DL}/{p}.zip"
        if not os.path.exists(f):
            rq = urllib.request.Request(f"https://files2.makehumancommunity.org/asset_packs/{p}/{p}_cc0.zip", headers={"User-Agent": "asset-fetcher/1.0"})
            open(f, "wb").write(urllib.request.urlopen(rq, timeout=120).read()); print("받음", f)
        srcs.append(f)
os.makedirs(TG, exist_ok=True)
lab = json.load(open(LAB, encoding="utf-8")) if os.path.exists(LAB) else {}
for s in srcs:
    tmp = None
    if s.endswith(".zip"):
        tmp = os.path.join(DL, "_풀기"); shutil.rmtree(tmp, ignore_errors=True); zipfile.ZipFile(s).extractall(tmp); s = tmp
    lic = {}
    for pj in glob.glob(s + "/**/packs/*.json", recursive=True):
        for k, v in json.load(open(pj, encoding="utf-8")).items(): lic[k] = (v.get("license", ""), v.get("author", ""))
    for t in glob.glob(s + "/**/*.target", recursive=True):
        n = os.path.basename(t)[:-7]; cat = os.path.basename(os.path.dirname(t)).lower()
        with open(t, "rb") as fi, gzip.open(f"{TG}/{n}.target.gz", "wb") as fo: fo.write(fi.read())
        th = t[:-7] + ".thumb"
        if os.path.exists(th): shutil.copy(th, f"{TG}/{n}.thumb")
        lab[n] = {"label": KO.get(n, lab.get(n, {}).get("label", n.replace("_", " "))), "part": "얼굴" if cat in FACE else "몸", "cat": cat,
                  "license": lic.get(n, ("", ""))[0], "author": lic.get(n, ("", ""))[1]}
        print("설치", n, "→", lab[n]["label"], lab[n]["part"], lab[n]["license"])
    if tmp: shutil.rmtree(tmp, ignore_errors=True)
json.dump(dict(sorted(lab.items())), open(LAB, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("모양 수", len(lab), "→", LAB, "— 편집기 자료를 다시 뽑으면(모델갱신 또는 모델편집기_자료.py --몸만) 슬라이더가 생김")
