"""사내 성희롱 예방교육 영상 (여자아나운서4 — 사용자 2026-11-29 4번·상자 가리키기·돌아보기, 사례·퀴즈는 애니 그림, 시험용 640×360, 약 5분) — 여러 세션이 나눠 찍도록 조각으로 나눔 (사용자 2026-11-28)
   화면: 왼쪽 슬라이드(장 제목 + 문장마다 하나씩 늘어나는 카드) + 오른쪽 투명 배경 3D 아나운서(256×360) + 아래 한 줄 자막
   아나운서: 장마다 처음에 네 걸음 걸어 나옴(--걷기), 그 뒤는 차렷 + 문장 시작 때 손으로 슬라이드 안내(--안내), 말에 맞춘 입·눈 깜빡임
   사용:
     python 연재/성희롱예방교육/제작.py 준비                 # 슬라이드·장면표·조각표(조각_목록.json) 만들기 (나레이션·시각표·입.json 이 있어야 함)
     python 연재/성희롱예방교육/제작.py 찍기 <조각번호>       # 그 조각을 찍고(2개 동시) 합성해 _조각/조각_NN.mp4 (소리 없음)
     python 연재/성희롱예방교육/제작.py 합치기               # _조각/*.mp4 이어 붙이고 나레이션 → 성희롱예방교육_시험.mp4
   찍기 준비(새 세션): bash 실사3D/준비.sh 대신 `python3.11 -m venv .bpy_venv && .bpy_venv/bin/pip install bpy "numpy<2" pillow` 이면 됨"""
import json, math, os, subprocess, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
S = int(os.environ.get("배율", "2"))                   # 2 = 최종본 1280×720 (사용자 2026-11-29), 1 = 시험용 640×360
W0, H0, AW0 = 640, 360, 256                             # 화면 짜임은 640×360 기준으로 적고 S 배로 그림
W, H, FPS = W0 * S, H0 * S, 24
AW, AH = AW0 * S, H0 * S
CAM_STD = "0,-2.9,1.20,0,0,1.12,50"
NSTEP, STEP = 4, 0.28
CAM_WALK = f"0,{-2.9 - NSTEP * STEP:.2f},1.20,0,{-NSTEP * STEP:.2f},1.12,50"
PLACE = ["--장소", "kloofendal_48d_partly_cloudy_puresky", "--세상빛", "0.5", "--조명", "0.45", "--샘플", "6", "--크기", f"{AW}x{AH}", "--투명"]
CHAPTERS = ["들어가며", "직장 내 성희롱이란", "이런 것도 성희롱입니다", "사례로 살펴보기", "피해를 당했거나 목격했다면",
            "회사의 의무와 2차 피해 금지", "함께 풀어 보는 퀴즈", "마치며"]
# 문장마다 카드에 적을 짧은 말 (시각표 순서와 같음)
CARDS = ["성희롱은 상처와 불신을 남깁니다", "남녀고용평등법 · 해마다 1회 이상 의무교육", "핵심 = 서로를 존중하는 일터", "뜻 · 판단 기준 · 사례 · 대처 · 회사의 할 일",
         "지위 이용·업무 관련 + 성적 언동 → 굴욕감·혐오감", "성적 요구 거부 → 고용상 불이익도 포함", "기준 = 행위자 의도가 아닌 피해자 입장", "평균적인 사람이 느낄 만하다면 성희롱",
         "세 가지 모습", "① 말: 외모 평가 · 음담패설 · 성적 질문", "② 눈: 음란한 사진·영상 · 메신저 전송", "③ 몸: 원하지 않는 신체 접촉", "회식 · 출장 · 단체 대화방도 해당",
         "사례: 회식 자리 술 따르기 강요", "싫다는 표정에도 '분위기 맞추기도 일'", "의도와 상관없이 지위 이용 성희롱",
         "혼자 참지 말고 고충 상담 창구로", "날짜 · 장소 · 말 · 메시지 기록", "목격했다면 곁에서 힘이 되어 주기", "고용노동부 · 국가인권위원회",
         "신고 → 지체 없이 조사 · 피해자 보호", "확인되면 행위자 징계 · 비밀 유지", "신고자·피해자 불리한 처우 절대 금지", "어기면 3년 이하 징역 · 3천만 원 이하 벌금", "소문 · 피해자 탓 = 2차 피해",
         "퀴즈로 정리하기", "Q1. 웃으며 넘겼다면 성희롱이 아니다?", "A1. X — 불편함을 피하려 웃기도 함", "Q2. 퇴근 뒤 개인 메신저도 해당?", "A2. O — 업무 관계라면 시간·장소 무관",
         "Q3. 고객의 성희롱, 회사는 할 일 없다?", "A3. X — 근무 장소 변경·휴식 등 조치",
         "불편해한다면 = 멈춰야 할 신호", "농담보다 존중하는 한마디", "감사합니다"]
# 애니 그림 (사용자 2026-11-29 '사례는 애니 이미지 위주로'): 그 문장 동안 왼쪽에 그림 + 아래 카드 한 줄. 그림 세션이 klein 으로 그려 올리고, 검수 뒤 _그림/검수완료.txt
STYLE = ("Japanese anime style illustration, clean line art, soft cel shading, gentle colors, Korean office workers, "
         "full-bleed image, no border, no frame, no text, no letters, no speech bubbles. ")
PICS = {
    9: "Modern Korean office. A middle-aged male manager in a gray suit stands one step away from the desk of a young female employee, hands in his pockets, smirking and talking to her. He does not touch her. She looks down at her desk, embarrassed and uncomfortable. Two coworkers in the background glance awkwardly.",
    10: "Modern Korean office. A young female office worker in a beige blouse sits at her desk and stares at her smartphone with a shocked, uncomfortable expression after receiving an unwanted message. The phone screen faces away from the viewer.",
    11: "Modern Korean office. A middle-aged male manager in a gray suit stands behind a seated young female employee in a white blouse and puts his hand on her shoulder. She stiffens and leans away with an uncomfortable expression.",
    12: "Korean company dinner at a Korean barbecue restaurant, five coworkers around a grill table with glasses. A young woman looks uncomfortable while a man next to her leans too close to her.",
    13: "Korean company dinner at a barbecue restaurant. A grinning middle-aged team leader with short gray hair and glasses, in a gray suit, sits at the table and pats the empty chair beside him with his own hand. A young new female employee with a ponytail in a navy cardigan stands a little away from him, hesitant. Nobody touches each other. Other coworkers watch awkwardly.",
    14: "Korean barbecue restaurant. The young new female employee with a ponytail in a navy cardigan holds a green bottle with a reluctant, uncomfortable face, while the middle-aged team leader with short gray hair and glasses in a gray suit laughs and waves his hand dismissively.",
    26: "Office break room. A young female office worker forces an awkward smile while a male coworker in a blue shirt laughs loudly with his mouth open. Her eyes show discomfort. No speech bubbles, no sound effects, no writing anywhere.",
    28: "At night, alone in her own small apartment living room with a warm lamp, a young woman in casual home clothes sits alone on a sofa and looks at her smartphone with a troubled expression. The phone screen faces away from the viewer. Only one person in the whole image.",
    30: "Inside a bright store. A middle-aged male customer leans over the counter making inappropriate remarks to a young female clerk in a green uniform apron, who steps back uncomfortably.",
    31: "A small back office of a store. A kind female manager in a beige cardigan stands facing a young female clerk in a green uniform apron. The manager gently places her right hand on the clerk's upper arm while her left arm hangs naturally at her side. Both of the manager's arms and both hands are clearly visible, exactly two arms each person. The clerk looks relieved.",
}
PICDIR = os.path.join(HERE, "_그림")
FB = "/usr/share/fonts/truetype/nanum/NanumBarunGothicBold.ttf"; FR = "/usr/share/fonts/truetype/nanum/NanumBarunGothic.ttf"
if not os.path.exists(FB): FB = FR = "/usr/share/fonts/truetype/nanum/NanumGothic.ttf"


def load():
    tl = json.load(open(os.path.join(HERE, "시각표.json"), encoding="utf-8"))
    total = math.ceil((tl[-1][1] + 1.5) * FPS)
    return tl, total


ROT = ["안내", "두손", "안내", "펼침", "두손", "안내"]
def gesture_kind(txt, j):
    """문장 내용으로 손짓 고르기: 순서·중요 → 손가락, 모두·함께 → 펼침, 존중·마음·감사 → 가슴, 정답·사례 → 두손, 나머지는 돌아가며"""
    for keys, k in ((("첫째", "둘째", "셋째", "첫 번째", "두 번째", "세 번째", "가장 중요한", "핵심", "특히"), "손가락"),
                    (("존중", "마음", "감사", "힘이 되", "상처"), "가슴"),
                    (("모두", "함께", "모든", "세 가지"), "펼침"),
                    (("정답", "사례", "만약", "또한"), "두손")):
        if any(x in txt for x in keys): return k
    return ROT[j % len(ROT)]


def scenes(tl, total):
    """장면 = (시작장, 끝장, 장, 걷기?) — 장 0 은 처음부터, 다른 장은 첫 문장 0.8초 앞에서 시작해 걸어 나옴(장면 앞 3.5초)"""
    starts = {}
    for s0, s1, txt, c in tl: starts.setdefault(c, s0)
    out = []; cs = sorted(starts)
    for k, c in enumerate(cs):
        f0 = 0 if k == 0 else int(round((starts[c] - 0.8) * FPS))
        f1 = total if k == len(cs) - 1 else int(round((starts[cs[k + 1]] - 0.8) * FPS))
        walk = False                                       # 걷기 없음 (사용자 2026-11-29 '걸어가는 것보다 뒤돌아서 설명 내용·상황을 보는 모습')
        # 손짓(사용자 2026-11-29 '각 장에서 설명 내용 상자를 가리키면서'): 문장마다 지금 켜진 상자를 가리킴(상자 높이에 맞춰 위·가운데·아래),
        #   그림 장은 몸을 돌려 그림을 봄, 장 첫 문장도 돌아보기. 긴 문장은 중간에 한 번 더. 손짓끼리 4.6초 이상 떨어지게
        gs = []; last = -9; shown = []
        for j, (s0, s1, txt, cc) in enumerate(tl):
            if cc != c: continue
            if j == 0:                                     # 시작: 인사(허리 숙임, --인사) 뒤 이유를 말하며 두 손·가슴·펼침 (사용자 2026-11-29)
                for frac, kd in ((None, "두손"), (0.42, "가슴"), (0.78, "펼침")):
                    tt = s0 + 3.4 if frac is None else s0 + (s1 - s0) * frac
                    t = tt - f0 / FPS
                    if t - last >= 4.6: gs.append(f"{t:.2f}:{kd}"); last = t
                continue
            if j in PICS: kind = "돌아보기"
            else:
                shown.append(j); pos = len(shown[-4:]) - 1     # 켜진 상자가 몇 번째 줄인지 (슬라이드와 같게 최근 4개)
                kind = "안내1" if pos <= 1 else ("안내2" if pos == 2 else "안내3")
                if len(shown) == 1: kind = "돌아보기"
            cand = [(s0 + 0.2, kind)]
            if s1 - s0 > 8.5: cand.append((s0 + (s1 - s0) * 0.55, "안내2" if kind == "돌아보기" else kind))   # 문장 중간엔 돌지 않고 가리키기만
            for tt, kd in cand:
                t = tt - f0 / FPS
                if t < 0.8 or t - last < 4.6 or t + 3.8 > (f1 - f0) / FPS: continue
                gs.append(f"{t:.2f}:{kd}"); last = t
        out.append({"장": c, "시작": f0, "끝": f1, "걷기": walk, "손짓": gs})
    return out


class _SD:
    """640×360 기준 좌표·글자 크기를 S 배로 그려 주는 ImageDraw 감싸개 (1280×720 에서도 글자가 또렷하게)"""
    def __init__(self, im): from PIL import ImageDraw; self.d = ImageDraw.Draw(im)
    def _b(self, b): return [v * S for v in b]
    def text(self, xy, t, **k): self.d.text((xy[0] * S, xy[1] * S), t, **k)
    def rectangle(self, b, **k): self.d.rectangle(self._b(b), **k)
    def rounded_rectangle(self, b, radius=0, width=1, **k): self.d.rounded_rectangle(self._b(b), radius=radius * S, width=width * S, **k)
    def textlength(self, t, font): return self.d.textlength(t, font=font) / S


def slides(tl):
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(os.path.join(HERE, "_슬라이드"), exist_ok=True)
    F = lambda p, s_: ImageFont.truetype(p, s_ * S)
    BG1, BG2, ACC, INK, SUB = (238, 243, 250), (214, 226, 242), (40, 90, 170), (28, 36, 52), (90, 104, 128)
    L, R = 26, W0 - AW0 - 10
    grad = Image.new("RGB", (1, 256))
    for y in range(256): t = y / 255; grad.putpixel((0, y), tuple(int(BG1[i] * (1 - t) + BG2[i] * t) for i in range(3)))
    grad = grad.resize((W, H), Image.BILINEAR)
    for k, (s0, s1, txt, c) in enumerate(tl):
        if k == 0 and os.path.exists(os.path.join(HERE, "_회사", "visual01.jpg")):   # 시작 인사 화면: 회사 홈페이지(tjdt.co.kr) 배경·로고 (사용자 2026-11-29)
            bg = Image.open(os.path.join(HERE, "_회사", "visual01.jpg")).convert("RGB")
            bw, bh = bg.size; sc = max(W / bw, H / bh); bg = bg.resize((int(bw * sc) + 1, int(bh * sc) + 1), Image.LANCZOS)
            bg = bg.crop((0, 0, W, H)); im = Image.blend(bg, Image.new("RGB", (W, H), (10, 18, 34)), 0.45)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
            for x in range(W):                                  # 왼쪽을 더 어둡게 (글자가 잘 보이게)
                od.line([(x, 0), (x, H)], fill=(8, 14, 28, int(150 * max(0, 1 - x / (W * 0.75)))))
            im = im.convert("RGBA"); im.alpha_composite(ov)
            lg = Image.open(os.path.join(HERE, "_회사", "logo_w.png")).convert("RGBA"); lg = lg.resize((lg.width * S, lg.height * S), Image.LANCZOS); im.alpha_composite(lg, (L * S, 22 * S))
            d = _SD(im)
            d.text((L, 120), "직장 내 성희롱", font=F(FB, 34), fill=(255, 255, 255))
            d.text((L, 162), "예방교육", font=F(FB, 34), fill=(255, 255, 255))
            d.rectangle([L, 212, L + 48, 216], fill=(70, 130, 230))
            d.text((L, 228), "법정 의무교육 · 연 1회 이상", font=F(FR, 14), fill=(210, 220, 236))
            d.text((L, 250), "태진다이텍 임직원 교육", font=F(FR, 14), fill=(210, 220, 236))
            im.convert("RGB").save(os.path.join(HERE, "_슬라이드", f"s_{k:03d}.png")); continue
        im = grad.copy(); d = _SD(im)
        d.text((L, 14), "직장 내 성희롱 예방교육", font=F(FB, 12), fill=SUB)
        d.text((L, 32), f"{c + 1}. {CHAPTERS[c]}", font=F(FB, 22), fill=INK)
        d.rectangle([L, 64, L + 36, 67], fill=ACC)
        pic = os.path.join(PICDIR, f"s_{k:03d}.png")
        if k in PICS and os.path.exists(pic):              # 그림 장: 그림(16:9) + 아래 카드 한 줄
            pw = R - L; ph = int(pw * 9 / 16)
            g_ = Image.open(pic).convert("RGB").resize((pw * S, ph * S), Image.LANCZOS)
            sh = Image.new("RGB", ((pw + 4) * S, (ph + 4) * S), (170, 186, 210)); im.paste(sh, ((L - 2) * S, 76 * S)); im.paste(g_, (L * S, 78 * S))
            f = F(FB, 13); txt_ = CARDS[k]
            while d.textlength(txt_, font=f) > pw - 30 and len(txt_) > 4: txt_ = txt_[:-2] + "…"
            y = 78 + ph + 6
            d.rounded_rectangle([L, y, R, y + 24], radius=6, fill=(255, 255, 255), outline=ACC, width=2)
            d.rounded_rectangle([L, y, L + 5, y + 24], radius=2, fill=ACC)
            d.text((L + 14, y + 4), txt_, font=f, fill=INK)
            idx = []
        else:
            idx = [j for j, x in enumerate(tl) if x[3] == c and j <= k]
        idx = [j for j in idx if not (j in PICS and os.path.exists(os.path.join(PICDIR, f"s_{j:03d}.png")))][-4:] if idx else []   # 그림 장은 카드에서 뺌. 카드는 최근 4개까지 (5개면 아래 진행 막대를 가림, 2026-11-28)
        y = 80
        for j in idx:
            on = j == k; f = F(FB if on else FR, 14)
            txt_ = CARDS[j] if j < len(CARDS) else tl[j][2][:24]
            while d.textlength(txt_, font=f) > R - L - 30 and len(txt_) > 4: txt_ = txt_[:-2] + "…"
            d.rounded_rectangle([L, y, R, y + 40], radius=8, fill=(255, 255, 255) if on else (246, 249, 253), outline=ACC if on else (205, 214, 228), width=2 if on else 1)
            d.rounded_rectangle([L, y, L + 6, y + 40], radius=3, fill=ACC if on else (170, 186, 210))
            d.text((L + 16, y + 12), txt_, font=f, fill=INK if on else SUB)
            y += 48
        # 진행 막대
        n = len(CHAPTERS)
        for i in range(n):
            x0 = L + i * (R - L) / n; d.rounded_rectangle([x0 + 2, H0 - 52, x0 + (R - L) / n - 2, H0 - 48], radius=2, fill=ACC if i <= c else (196, 206, 222))
        im.save(os.path.join(HERE, "_슬라이드", f"s_{k:03d}.png"))
    print("슬라이드", len(tl), "장")


def prepare():
    tl, total = load()
    slides(tl)
    sc = scenes(tl, total)
    lip = json.load(open(os.path.join(HERE, "입.json"), encoding="utf-8"))
    # 조각: 장면 안에서 최대 PART 장씩 (한 조각 = 한 세션)
    PART = int(sys.argv[2]) if len(sys.argv) > 2 else 950
    parts = []
    for s in sc:
        f = s["시작"]
        while f < s["끝"]:
            g = min(s["끝"], f + PART)
            if s["끝"] - g < 120: g = s["끝"]                  # 짧은 꼬리는 앞 조각에 붙임
            parts.append({"장면": sc.index(s), "시작": f, "끝": g}); f = g
    json.dump({"전체장수": total, "장면": sc, "조각": parts}, open(os.path.join(HERE, "조각_목록.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.makedirs(os.path.join(HERE, "_입"), exist_ok=True)
    for k, s in enumerate(sc):
        fr = lip["frames"][s["시작"]:s["끝"]]
        json.dump(dict(lip, frames=fr), open(os.path.join(HERE, "_입", f"장면_{k}.json"), "w"))
    print("장면", len(sc), "조각", len(parts), "전체", total, "장")
    for i, p in enumerate(parts): print(f"  조각 {i}: 장면 {p['장면']} {p['시작']}~{p['끝']} ({p['끝'] - p['시작']}장)")


def shoot(pi):
    J = json.load(open(os.path.join(HERE, "조각_목록.json"), encoding="utf-8")); p = J["조각"][pi]; s = J["장면"][p["장면"]]
    tl, _ = load()
    fr = os.path.join(HERE, "_찍기", f"조각_{pi:02d}"); os.makedirs(fr, exist_ok=True)
    n = s["끝"] - s["시작"]; a0, a1 = p["시작"] - s["시작"], p["끝"] - s["시작"]
    base = ["xvfb-run", "-a", os.path.join(ROOT, ".bpy_venv/bin/python"), "-I", os.path.join(ROOT, "실사3D/야외_오르빗.py"),
            os.path.join(ROOT, "models/glb/" + os.environ.get("모델", "여자아나운서4") + ".glb"), fr] + PLACE + ["--자세", "차렷", "--입", os.path.join(HERE, "_입", f"장면_{p['장면']}.json"), "--장수", str(n)]
    MD_ = os.environ.get("모델", "여자아나운서4")
    if MD_ == "여자아나운서2":                                  # Rocketbox: 입 15가지·입 안이 비어 있음·'아' 입이 큼 (실사3D.md)
        base += ["--입방식", "15", "--입속", "100,16,28", "--입세기", "0.5"]
    elif MD_ in ("여자아나운서3", "여자아나운서4"):           # 입 15가지 + 입 안 주머니가 있음 (애니3D.md, 4번 = 뼈 없는 GLB 를 리깅한 긴 생머리 남색 정장)
        base += ["--입방식", "15"]
    if p["장면"] == 0: base += ["--인사", "0.6", "--인사각", "28"]   # 시작 인사: 허리 숙여 (사용자 2026-11-29)
    if s["걷기"]: base += ["--걷기", "--걸음수", str(NSTEP), "--보폭", str(STEP), "--모아걷기", "0.85", "--고정카메라", " " + CAM_WALK]
    else: base += ["--고정카메라", " " + CAM_STD]
    if s.get("손짓"): base += ["--손짓", ",".join(s["손짓"])]
    NP = int(os.environ.get("나누기", "2"))
    # 다 찍힐 때까지 되풀이 (2026-11-29: 다른 세션에서 메모리가 모자라 블렌더가 꺼졌는데 그대로 합성해 아나운서가 빠진 조각이 나왔음)
    for attempt in range(6):
        miss = [f for f in range(a0, a1) if not os.path.exists(os.path.join(fr, f"f{f:04d}.png"))]
        if not miss: break
        np_ = NP if attempt < 2 else 1                       # 두 번 실패하면 하나씩 (메모리)
        runs = []; st = miss[0]; pv = miss[0]
        for f in miss[1:] + [None]:
            if f is None or f != pv + 1: runs.append((st, pv + 1)); st = f
            pv = f if f is not None else pv
        step = math.ceil(len(miss) / np_); groups = [[] for _ in range(np_)]; cnt = 0
        for r0, r1 in runs:
            for f in range(r0, r1): groups[min(np_ - 1, cnt // step)].append(f); cnt += 1
        procs = []
        for k, g in enumerate(groups):
            if not g: continue
            procs.append(subprocess.Popen(base + ["--시작장", str(g[0]), "--끝장", str(g[-1] + 1)], cwd=ROOT, stdout=open(os.path.join(fr, f"_log{k}_{attempt}.txt"), "w"), stderr=subprocess.STDOUT))
        for q in procs: q.wait()
        print("찍기", attempt, "남은 장", len([f for f in range(a0, a1) if not os.path.exists(os.path.join(fr, f"f{f:04d}.png"))]), flush=True)
    miss = [f for f in range(a0, a1) if not os.path.exists(os.path.join(fr, f"f{f:04d}.png"))]
    if miss: sys.exit(f"아직 못 찍은 장 {len(miss)}개 (예: {miss[:5]}) — 합성하지 않음")
    need = [k for k, x in enumerate(tl) if k in PICS and p["시작"] / FPS - 1 <= x[0] <= p["끝"] / FPS]
    if need: wait_pics(need); slides(tl)
    compose(pi, J, tl, fr)


def wait_pics(need):
    """검수 끝난 그림이 작업 브랜치(ccr-f104462d-sbsffa)에 올라올 때까지 기다렸다가 _그림 을 가져옴 (최대 4시간)"""
    import time
    for _ in range(240):
        subprocess.run(["git", "fetch", "-q", "origin", "ccr-f104462d-sbsffa"], cwd=ROOT)
        subprocess.run(["git", "checkout", "FETCH_HEAD", "--", "연재/성희롱예방교육/_그림"], cwd=ROOT, stderr=subprocess.DEVNULL)
        if os.path.exists(os.path.join(PICDIR, "검수완료.txt")) and all(os.path.exists(os.path.join(PICDIR, f"s_{k:03d}.png")) for k in need):
            print("그림 받음", need); return
        print("그림 기다림…", need, flush=True); time.sleep(60)
    print("그림이 안 와서 카드로 만듦")


def draw_pics(only=None):
    """klein 으로 그림 그리기 (.sd_venv + models/FLUX2_klein_4B) → _그림/s_NNN.png"""
    os.makedirs(PICDIR, exist_ok=True)
    items = [{"id": f"s_{k:03d}", "prompt": STYLE + v, "width": 768, "height": 432, "seed": 7 + k + int(os.environ.get("시드", "0")), "steps": 4}
             for k, v in PICS.items() if (only is None or k in only)]
    job = os.path.join(PICDIR, "_작업.json"); json.dump({"items": items}, open(job, "w", encoding="utf-8"), ensure_ascii=False)
    subprocess.run([os.path.join(ROOT, ".sd_venv/bin/python"), "-X", "utf8", os.path.join(ROOT, "klein_worker.py"),
                    os.path.join(ROOT, "models/FLUX2_klein_4B"), job, PICDIR], cwd=ROOT, check=True)


def compose(pi, J, tl, fr):
    from PIL import Image, ImageDraw, ImageFont
    p = J["조각"][pi]; s = J["장면"][p["장면"]]
    subs = []
    for s0, s1, txt, c in tl:
        parts = [q.strip() for q in txt.replace(". ", ".|").replace(", ", ",|").split("|") if q.strip()]
        tot = sum(len(q) for q in parts); t = s0
        for q in parts: d = (s1 - s0) * len(q) / tot; subs.append((t, t + d, q.rstrip(","))); t += d
    font = ImageFont.truetype(FB, 15 * S)
    out = os.path.join(HERE, "_합성", f"조각_{pi:02d}"); os.makedirs(out, exist_ok=True)
    SL = {}
    for g in range(p["시작"], p["끝"]):
        t = g / FPS
        k = max([j for j, x in enumerate(tl) if x[0] - 0.15 <= t] or [0])
        if k not in SL: SL[k] = Image.open(os.path.join(HERE, "_슬라이드", f"s_{k:03d}.png")).convert("RGBA")
        im = SL[k].copy()
        f = os.path.join(fr, f"f{g - s['시작']:04d}.png")
        if os.path.exists(f):
            a = Image.open(f).convert("RGBA"); al = a.getchannel("A").point(lambda v: 0 if v < 20 else v); a.putalpha(al)
            im.alpha_composite(a, (W - AW - 4 * S, 0))
        sub = next((x for x in subs if x[0] <= t < x[1]), None)
        if sub:
            d = ImageDraw.Draw(im); tw = d.textlength(sub[2], font=font); y = H - 34 * S
            box = Image.new("RGBA", im.size, (0, 0, 0, 0)); bd = ImageDraw.Draw(box)
            bd.rounded_rectangle([(W - tw) / 2 - 12 * S, y - 6 * S, (W + tw) / 2 + 12 * S, y + 22 * S], radius=6 * S, fill=(16, 22, 34, 175))
            im.alpha_composite(box); ImageDraw.Draw(im).text(((W - tw) / 2, y), sub[2], font=font, fill=(255, 255, 255))
        im.convert("RGB").save(os.path.join(out, f"g{g:05d}.png"))
    os.makedirs(os.path.join(HERE, "_조각"), exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-start_number", str(p["시작"]), "-i", os.path.join(out, "g%05d.png"),
                    "-frames:v", str(p["끝"] - p["시작"]), "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", os.path.join(HERE, "_조각", f"조각_{pi:02d}.mp4")], check=True)
    print("조각", pi, "→", os.path.join(HERE, "_조각", f"조각_{pi:02d}.mp4"))


def join():
    J = json.load(open(os.path.join(HERE, "조각_목록.json"), encoding="utf-8"))
    lst = os.path.join(HERE, "_조각", "_목록.txt")
    with open(lst, "w") as f:
        for i in range(len(J["조각"])): f.write(f"file '조각_{i:02d}.mp4'\n")
    outp = os.path.join(HERE, "성희롱예방교육_시험.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", os.path.join(HERE, "나레이션.mp3"),
                    "-map", "0:v", "-map", "1:a"] + (["-vf", "scale=480:270", "-c:v", "libx264", "-crf", "27", "-preset", "slow", "-pix_fmt", "yuv420p"] if os.environ.get("작게") else ["-c:v", "copy"]) + ["-c:a", "aac", "-b:a", "96k", "-shortest", "-movflags", "+faststart", outp], check=True)
    print("→", outp)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "준비": prepare()
    elif cmd == "찍기": shoot(int(sys.argv[2]))
    elif cmd == "합성": tl, _ = load(); J = json.load(open(os.path.join(HERE, "조각_목록.json"), encoding="utf-8")); pi = int(sys.argv[2]); compose(pi, J, tl, os.path.join(HERE, "_찍기", f"조각_{pi:02d}"))
    elif cmd == "합치기": join()
    elif cmd == "그림": draw_pics([int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else None)
