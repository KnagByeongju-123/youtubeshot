"""바로크풍 샹송 — 바이올린 + 하프시코드(통주저음) + 첼로 (사용자 2026-12-04 '바이올린 연주곡 샹송을 만들어줘. 18세기 바로크 느낌')
   새로 지은 곡(라단조 3/4 미뉴에트풍, A-A'-B-A 형식 + 끝맺음). 가락은 아래 MEL 에 음이름으로 적혀 있어 고치기 쉬움.
   · 바이올린: 톱니파 배음(활로 켜는 소리) + 늦게 시작하는 떨림(비브라토) + 활 잡음 + 몸통 울림(280·450Hz·브리지 2.8kHz 언덕)
     긴 음은 부풀었다 잦아듦(메사 디 보체), 마침 앞 음엔 떤꾸밈음(트릴), 둘째 A 는 꾸밈을 더함
   · 하프시코드: 밝은 줄 튕김(카플러스-스트롱) 왼손 베이스 + 오른손 화음 펼침, 첼로: 마디 첫 박 베이스를 길게
   · 활 방향 바뀜 시각을 <결과>_활.json 에 적음(연주 움직임에 씀: 음마다 활이 내려가고·올라감)
   사용: .supertonic_venv/bin/python 실사3D/바로크샹송.py <결과.wav> [--곡 고엽풍(기본)|바로크|인기|개선|개선2|개선3|촛불왈츠(가단조 3/4 느린 왈츠, 1분)] [--빠르기 76(고엽풍 64, 1분판 70)] [--반복 1] [--길이 1분(기본)|전체 (고엽풍)] [--바이올린 고급(기본)|보통] [--반주 없음(기본, 바이올린 독주)|있음] [--기타 고급(기본)|보통 (줄 소리)] [--기타울림 고급(기본)|보통 (몸통 울림)]
   고엽풍: 쓸쓸한 가을 샹송(사사조 4/4, 새로 지은 가락, 나일론 기타 반주, 바이올린 포르타멘토)"""
import sys, json
import numpy as np, soundfile as sf
from scipy.signal import fftconvolve, butter, sosfilt
a = sys.argv[1:]; out = a[0]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
SR = 44100; BPM = float(opt("--빠르기", "76")); Q = 60 / BPM; rng = np.random.default_rng(7)
NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
def m(s):                                                    # "C#5" → MIDI
    if s == "r": return 0
    n = NOTE[s[0]]; i = 1
    while s[i] in "#b": n += 1 if s[i] == "#" else -1; i += 1
    return n + 12 * (int(s[i:]) + 1)
hz = lambda n: 440 * 2 ** ((n - 69) / 12)
# ── 악보: 마디마다 (화음, [(음, 4분음표 길이, 꾸밈)]) 꾸밈: t = 트릴, o = 아래꾸밈음(모르덴트)
A = [("Dm", [("A4", 1.5, ""), ("Bb4", .5, ""), ("A4", 1, "")]),
     ("Gm", [("G4", 1, ""), ("F4", .5, ""), ("E4", .5, ""), ("D4", 1, "")]),
     ("A7", [("E4", 1, ""), ("A4", 1, ""), ("C#5", 1, "")]),
     ("Dm", [("D5", 1.5, ""), ("C5", .5, ""), ("Bb4", 1, "")]),
     ("Bb", [("Bb4", 1, ""), ("D5", .5, ""), ("C5", .5, ""), ("Bb4", 1, "")]),
     ("Gm", [("G4", 1, ""), ("Bb4", 1, ""), ("D5", 1, "")]),
     ("A7", [("C#5", 1, "t"), ("E5", 1, ""), ("A4", 1, "")]),
     ("Dm", [("D5", 3, "")])]
A2 = [("Dm", [("A4", 1.5, "o"), ("Bb4", .5, ""), ("A4", .5, ""), ("F5", .5, "")]),
      ("Gm", [("G5", 1, ""), ("F5", .5, ""), ("E5", .5, ""), ("D5", 1, "")]),
      ("A7", [("E5", .5, ""), ("C#5", .5, ""), ("A4", 1, ""), ("G5", 1, "")]),
      ("Dm", [("F5", 1.5, "o"), ("E5", .5, ""), ("D5", 1, "")]),
      ("Bb", [("D5", 1, ""), ("F5", .5, ""), ("Eb5", .5, ""), ("D5", 1, "")]),
      ("Gm", [("Bb4", .5, ""), ("A4", .5, ""), ("G4", 1, ""), ("Bb4", 1, "")]),
      ("A7", [("A4", 1, ""), ("E5", 1, "t"), ("C#5", 1, "")]),
      ("Dm", [("D5", 2, ""), ("C5", 1, "")])]                         # 다음 B(바장조)로 이어지는 음
B = [("F", [("C5", 1, ""), ("F5", 1, ""), ("E5", .5, ""), ("D5", .5, "")]),
     ("C7", [("C5", 1, ""), ("E5", 1, ""), ("Bb4", 1, "")]),
     ("F", [("A4", 1.5, ""), ("Bb4", .5, ""), ("C5", 1, "")]),
     ("Dm", [("D5", 1, ""), ("F5", 1, ""), ("A5", 1, "")]),
     ("Gm", [("G5", 1.5, ""), ("F5", .5, ""), ("E5", .5, ""), ("D5", .5, "")]),
     ("C7", [("C5", 1, ""), ("E5", 1, ""), ("G5", 1, "")]),
     ("F", [("F5", 1.5, ""), ("E5", .5, ""), ("F5", 1, "")]),
     ("A7", [("E5", 2, "t"), ("C#5", 1, "")])]
CODA = [("Gm", [("Bb4", 1, ""), ("G4", 1, ""), ("E5", 1, "")]), ("A7", [("C#5", 2, "t"), ("E4", 1, "")]), ("Dm", [("D4", 3, "")])]
INTRO = [("Dm", []), ("A7", [])]
SONG = (INTRO + A + A2 + B + A[:7] + CODA) * 1
REP = int(opt("--반복", "1")); SONG = INTRO + (A + A2 + B + A[:7]) * REP + CODA
BEATS = 3; STYLE = "바로크"
# ── 고엽풍 (사용자 2026-12-04 '고엽 느낌의 샹송'): 쓸쓸한 가을 샹송 — 사사조 4/4 느리게, 화음이 5도씩 내려가는 흐름(ii-V-I, 재즈·샹송에 흔한 진행)
#    가락은 새로 지음('고엽' 가락을 옮기지 않음). 반주는 나일론 기타(베이스 1·3박, 화음 2·4박), 바이올린은 음 사이를 살짝 미끄러짐(포르타멘토)
if opt("--곡", "고엽풍") == "고엽풍":                                   # 기본 = 고엽풍 1분(사용자 2026-12-04 '지금 샹송 바이올린 연주를 기본으로'), 바로크는 --곡 바로크
    BEATS = 4; STYLE = "고엽풍"; BPM = float(opt("--빠르기", "64")); Q = 60 / BPM
    P1 = [("Cm7", [("r", 1, ""), ("G4", .5, ""), ("A4", .5, ""), ("Bb4", 1, ""), ("C5", 1, "")]),
          ("F7", [("A4", 2, ""), ("F4", 1, ""), ("Eb5", 1, "")]),
          ("Bbmaj7", [("D5", 3, ""), ("C5", .5, ""), ("Bb4", .5, "")]),
          ("Ebmaj7", [("G4", 2, ""), ("r", .5, ""), ("Bb4", .5, ""), ("D5", .5, ""), ("Eb5", .5, "")]),
          ("Am7b5", [("C5", 1.5, ""), ("Bb4", .5, ""), ("A4", 1, ""), ("Eb5", 1, "")]),
          ("D7", [("D5", 1, ""), ("C5", .5, ""), ("Bb4", .5, ""), ("A4", 1, ""), ("F#4", 1, "")]),
          ("Gm", [("G4", 3, ""), ("Bb4", .5, ""), ("A4", .5, "")]),
          ("Gm", [("G4", 4, "")])]
    P2 = [("Cm7", [("r", .5, ""), ("Eb5", .5, ""), ("D5", .5, ""), ("C5", .5, ""), ("G5", 2, "")]),
          ("F7", [("F5", 1.5, ""), ("Eb5", .5, ""), ("C5", 1, ""), ("A4", 1, "")]),
          ("Bbmaj7", [("Bb4", 1, ""), ("D5", 1, ""), ("F5", 2, "")]),
          ("Ebmaj7", [("G5", 2, ""), ("F5", 1, ""), ("Eb5", 1, "")]),
          ("Am7b5", [("Eb5", 1.5, ""), ("D5", .5, ""), ("C5", 1, ""), ("A4", 1, "")]),
          ("D7", [("F#4", 1, ""), ("A4", 1, ""), ("C5", 1, ""), ("Eb5", 1, "")]),
          ("Gm", [("D5", 2, ""), ("Bb4", 1, ""), ("A4", 1, "")]),
          ("Gm", [("G4", 4, "")])]
    P3 = [("Am7b5", [("C5", 2, ""), ("Eb5", 1, ""), ("D5", 1, "")]),
          ("D7", [("C5", 1, ""), ("A4", 1, ""), ("F#4", 1, ""), ("D4", 1, "")]),
          ("Gm", [("G4", 1.5, ""), ("A4", .5, ""), ("Bb4", 1, ""), ("D5", 1, "")]),
          ("Gm", [("G5", 3, ""), ("F5", 1, "")]),
          ("Cm7", [("Eb5", 1.5, ""), ("D5", .5, ""), ("C5", 1, ""), ("Bb4", 1, "")]),
          ("F7", [("A4", 1, ""), ("C5", 1, ""), ("F5", 1, ""), ("Eb5", 1, "")]),
          ("Bbmaj7", [("D5", 3, ""), ("C5", 1, "")]),
          ("Ebmaj7", [("Bb4", 2, ""), ("G4", 2, "")])]
    END = [("Am7b5", [("A4", 1, ""), ("C5", 1, ""), ("Eb5", 1.5, ""), ("D5", .5, "")]),
           ("D7", [("C5", 2, "t"), ("F#4", 2, "")]), ("Gm", [("G4", 4, "")]), ("Gm", [])]
    SONG = [("Am7b5", []), ("D7", [])] + (P1 + P2 + P3) * REP + END
    if opt("--길이", "1분") == "1분":                                  # 긴 판은 --길이 전체                                     # 1분판 (사용자 2026-12-04 '1분으로 연주곡'): 여는 마디 1 + 첫 가락 8 + 둘째 가락 6 + 끝맺음 3
        BPM = float(opt("--빠르기", "70")); Q = 60 / BPM; SONG = [("D7", [])] + P1 + P2[:6] + END[:3]
# ── 인기 패턴판 (사용자 2026-12-04 '인기 음악 패턴을 활용'): 빌보드 인기곡 890곡(McGill Billboard 자료, CC0)을 실사3D/인기곡패턴_분석.py 로 잰 패턴을 따름
#    ① 단조 인기곡에 가장 흔한 4마디 진행 i–bIII–iv–bVI(사단조: Gm–Bb–Cm–Eb)을 절에, bVI–bVII–i(Eb–F–Gm)을 후렴에
#    ② 후렴(훅)이 일찍·여러 번: 인기곡은 첫 후렴이 31~61초(중간 45초), 후렴 3번 → 1분 곡이라 12초에 첫 후렴, 모두 3번
#    ③ 후렴은 절보다 높은 음역, 짧은 동기(솔-파-레 / 라-솔-파 / 시b-라-솔)를 한 음씩 올리며 되풀이(기억에 남게)
#    가락은 새로 지음(어떤 곡의 가락도 옮기지 않음 — 화음 진행·구조만 빌림)
if opt("--곡", "고엽풍") == "인기":
    BEATS = 4; STYLE = "고엽풍"; BPM = float(opt("--빠르기", "84")); Q = 60 / BPM
    VERSE = [("Gm", [("r", .5, ""), ("D4", .5, ""), ("G4", 1, ""), ("A4", .5, ""), ("Bb4", .5, ""), ("A4", 1, "")]),
             ("Bb", [("F4", 1, ""), ("Bb4", 1, ""), ("D5", 1.5, ""), ("C5", .5, "")]),
             ("Cm", [("Eb5", 1, ""), ("D5", .5, ""), ("C5", .5, ""), ("G4", 2, "")]),
             ("Eb", [("Bb4", 1.5, ""), ("C5", .5, ""), ("Bb4", 1, ""), ("D5", 1, "")])]
    VERSE2 = [("Gm", [("r", .5, ""), ("D5", .5, ""), ("G5", 1, ""), ("F5", .5, ""), ("Eb5", .5, ""), ("D5", 1, "")]),
              ("Bb", [("F5", 1, ""), ("D5", 1, ""), ("Bb4", 1.5, ""), ("C5", .5, "")]),
              ("Cm", [("Eb5", 1.5, ""), ("D5", .5, ""), ("C5", 1, ""), ("Bb4", 1, "")]),
              ("Eb", [("G4", 2, ""), ("Bb4", 1, ""), ("D5", 1, "")])]
    HOOK = [("Eb", [("r", .5, ""), ("G5", .5, ""), ("F5", .5, ""), ("D5", .5, ""), ("Eb5", 2, "")]),
            ("F", [("r", .5, ""), ("A5", .5, ""), ("G5", .5, ""), ("F5", .5, ""), ("C5", 2, "")]),
            ("Gm", [("r", .5, ""), ("Bb5", .5, ""), ("A5", .5, ""), ("G5", .5, ""), ("D5", 1, ""), ("Bb4", 1, "")]),
            ("Gm", [("D5", 2, ""), ("G4", 2, "")])]
    LAST = HOOK[:2] + [("Gm", [("r", .5, ""), ("Bb5", .5, ""), ("A5", .5, ""), ("G5", .5, ""), ("F5", 1, ""), ("D5", 1, "")]),
                       ("Gm", [("G5", 4, "")]), ("Gm", [])]
    SONG = [("Gm", [])] + VERSE + HOOK + VERSE2 + HOOK + LAST
# ── 개선행진판 (사용자 2026-12-04 '연곡을 만들어줘. 개선행진 같은 느낌', 카루젤 개선문 무대): 라장조(바이올린 개방현이 울려 밝음), 행진 빠르기 108,
#    점음표 리듬(따-단 = 0.75+0.25)과 팡파르 펼침화음(레-파#-라-레)으로 시작, 가 주제(I–IV–I–V) → 나 부분(Bm–G–Em–A, 점점 올라감) → 가 주제를 한 옥타브 위로 크게 → 팡파르로 끝
#    가락은 새로 지음
if opt("--곡", "고엽풍") == "개선":
    BEATS = 4; STYLE = "고엽풍"; BPM = float(opt("--빠르기", "108")); Q = 60 / BPM
    INTRO = [("D", [("D4", .75, ""), ("D4", .25, ""), ("F#4", .75, ""), ("F#4", .25, ""), ("A4", .75, ""), ("A4", .25, ""), ("D5", 1, "")]),
             ("A", [("C#5", .75, ""), ("B4", .25, ""), ("A4", .75, ""), ("G4", .25, ""), ("F#4", 1, ""), ("E4", 1, "")])]
    THEME = [("D", [("A4", 1.5, ""), ("F#4", .5, ""), ("D5", 1, ""), ("A4", 1, "")]),
             ("G", [("B4", .75, ""), ("C#5", .25, ""), ("D5", .75, ""), ("E5", .25, ""), ("D5", 1, ""), ("B4", 1, "")]),
             ("D", [("A4", .75, ""), ("F#4", .25, ""), ("A4", .75, ""), ("D5", .25, ""), ("F#5", 1.5, ""), ("E5", .5, "")]),
             ("A", [("E5", 2, ""), ("r", .5, ""), ("A4", .5, ""), ("C#5", .5, ""), ("E5", .5, "")]),
             ("D", [("F#5", 1.5, ""), ("E5", .5, ""), ("D5", .75, ""), ("C#5", .25, ""), ("D5", 1, "")]),
             ("G", [("G5", 1, ""), ("F#5", .5, ""), ("E5", .5, ""), ("D5", 1, ""), ("B4", 1, "")]),
             ("A", [("A4", .75, ""), ("B4", .25, ""), ("C#5", .75, ""), ("D5", .25, ""), ("E5", 1, "t"), ("A5", 1, "")]),
             ("D", [("D5", 3, ""), ("r", 1, "")])]
    MID = [("Bm", [("F#5", 1, ""), ("D5", .5, ""), ("B4", .5, ""), ("F#4", 1, ""), ("B4", 1, "")]),
           ("G", [("G5", 1, ""), ("D5", .5, ""), ("B4", .5, ""), ("G4", 1, ""), ("B4", 1, "")]),
           ("Em", [("E5", .75, ""), ("F#5", .25, ""), ("G5", .75, ""), ("E5", .25, ""), ("B5", 1, ""), ("G5", 1, "")]),
           ("A", [("A5", 1.5, ""), ("G5", .5, ""), ("F#5", .5, ""), ("E5", .5, ""), ("C#5", 1, "")]),
           ("D", [("D5", .75, ""), ("E5", .25, ""), ("F#5", .75, ""), ("G5", .25, ""), ("A5", 1, ""), ("F#5", 1, "")]),
           ("G", [("B5", 1, ""), ("A5", .5, ""), ("G5", .5, ""), ("F#5", 1, ""), ("E5", 1, "")]),
           ("A", [("E5", .5, ""), ("F#5", .5, ""), ("G5", .5, ""), ("A5", .5, ""), ("B5", .5, ""), ("C#6", .5, ""), ("A5", 1, "")]),
           ("A", [("A5", 2, ""), ("r", .5, ""), ("A4", .5, ""), ("C#5", .5, ""), ("E5", .5, "")])]
    HIGH = [("D", [("A5", 1.5, ""), ("F#5", .5, ""), ("D6", 1, ""), ("A5", 1, "")]),
            ("G", [("B5", .75, ""), ("A5", .25, ""), ("G5", .75, ""), ("F#5", .25, ""), ("G5", 1, ""), ("B5", 1, "")]),
            ("D", [("A5", .75, ""), ("F#5", .25, ""), ("D5", .75, ""), ("F#5", .25, ""), ("A5", 1.5, ""), ("G5", .5, "")]),
            ("A", [("E5", 2, ""), ("r", .5, ""), ("E5", .5, ""), ("F#5", .5, ""), ("G5", .5, "")]),
            ("D", [("F#5", 1.5, ""), ("A5", .5, ""), ("D6", 1, ""), ("A5", 1, "")]),
            ("G", [("G5", 1, ""), ("B5", 1, ""), ("E5", .75, ""), ("F#5", .25, ""), ("G5", 1, "")]),
            ("A", [("F#5", .75, ""), ("E5", .25, ""), ("D5", .75, ""), ("C#5", .25, ""), ("E5", 2, "t")]),
            ("D", [("D5", .75, ""), ("D5", .25, ""), ("F#5", .75, ""), ("A5", .25, ""), ("D6", 2, "")]),
            ("D", [("D6", 4, "")]), ("D", [])]
    SONG = INTRO + THEME + MID + HIGH
    for _b in SONG: assert abs(sum(x[1] for x in _b[1]) - (4 if _b[1] else 0)) < 1e-6, _b
# ── 개선행진 후보 2·3 (사용자 2026-12-04 '연주곡은 3개 정도 줘, 골라 보게'): 가락은 모두 새로 지음
#    개선2 = 장엄한 행렬(사장조, 느린 행진 88, 긴 음 위주로 당당하게, 중간에 Em–C–Am–D 로 한 번 어두워졌다 밝게)
#    개선3 = 경쾌한 기병 행진(가장조 6/8 — 한 박을 셋으로 쪼갬 '따-단 따-단', 빠르기 112, 가–가–나–가–나–가(한 옥타브 위)–끝)
if opt("--곡", "고엽풍") == "개선2":
    BEATS = 4; STYLE = "고엽풍"; BPM = float(opt("--빠르기", "88")); Q = 60 / BPM
    SONG = [("G", [("G4", 1.5, ""), ("D4", .5, ""), ("G4", 1, ""), ("B4", 1, "")]), ("D", [("A4", 1.5, ""), ("D5", .5, ""), ("D5", 2, "")]),
            ("G", [("B4", 2, ""), ("D5", 1.5, ""), ("B4", .5, "")]), ("C", [("C5", 1, ""), ("E5", 1, ""), ("G5", 2, "")]),
            ("G", [("D5", 1.5, ""), ("B4", .5, ""), ("G4", 1, ""), ("B4", 1, "")]), ("D", [("A4", 2, ""), ("F#4", 1, ""), ("A4", 1, "")]),
            ("Em", [("B4", 1.5, ""), ("C5", .5, ""), ("D5", 1, ""), ("E5", 1, "")]), ("C", [("G5", 2, ""), ("E5", 1, ""), ("C5", 1, "")]),
            ("D", [("D5", 1.5, ""), ("E5", .5, ""), ("F#5", 1, ""), ("A5", 1, "")]), ("G", [("G5", 3, ""), ("r", 1, "")]),
            ("Em", [("E5", 1.5, ""), ("F#5", .5, ""), ("G5", 1, ""), ("B5", 1, "")]), ("C", [("C6", 2, ""), ("B5", 1, ""), ("A5", 1, "")]),
            ("Am", [("A5", 1.5, ""), ("G5", .5, ""), ("E5", 1, ""), ("C5", 1, "")]), ("D", [("D5", 1, ""), ("F#5", 1, ""), ("A5", 1, ""), ("D6", 1, "")]),
            ("Bm", [("B5", 1.5, ""), ("A5", .5, ""), ("F#5", 1, ""), ("D5", 1, "")]), ("C", [("E5", 1, ""), ("G5", 1, ""), ("C6", 1.5, ""), ("B5", .5, "")]),
            ("D", [("A5", 2, "t"), ("F#5", 1, ""), ("D5", 1, "")]),
            ("G", [("G5", 1.5, ""), ("D5", .5, ""), ("B5", 1, ""), ("G5", 1, "")]), ("C", [("C6", 1.5, ""), ("B5", .5, ""), ("A5", 1, ""), ("G5", 1, "")]),
            ("D", [("F#5", 1, ""), ("A5", 1, ""), ("D6", 1.5, ""), ("C6", .5, "")]), ("D", [("A5", 2, "t"), ("F#5", 1, ""), ("D5", 1, "")]),
            ("G", [("G5", 4, "")]), ("G", [])]
if opt("--곡", "고엽풍") == "개선3":
    BEATS = 2; STYLE = "고엽풍"; BPM = float(opt("--빠르기", "112")); Q = 60 / BPM; t_, tt = 1 / 3, 2 / 3
    A_ = [("A", [("A4", tt, ""), ("C#5", t_, ""), ("E5", tt, ""), ("C#5", t_, "")]), ("D", [("D5", tt, ""), ("F#5", t_, ""), ("A5", 1, "")]),
          ("A", [("E5", tt, ""), ("C#5", t_, ""), ("A4", tt, ""), ("C#5", t_, "")]), ("E", [("B4", 1, ""), ("E4", 1, "")]),
          ("A", [("A4", tt, ""), ("C#5", t_, ""), ("E5", tt, ""), ("A5", t_, "")]), ("D", [("F#5", tt, ""), ("E5", t_, ""), ("D5", tt, ""), ("F#5", t_, "")]),
          ("E", [("E5", t_, ""), ("F#5", t_, ""), ("G#5", t_, ""), ("A5", t_, ""), ("B5", t_, ""), ("G#5", t_, "")]), ("A", [("A5", tt, ""), ("E5", t_, ""), ("A4", 1, "")])]
    B_ = [("F#m", [("C#5", tt, ""), ("F#5", t_, ""), ("A5", tt, ""), ("F#5", t_, "")]), ("D", [("D5", tt, ""), ("F#5", t_, ""), ("A5", tt, ""), ("D6", t_, "")]),
          ("E", [("B5", tt, ""), ("G#5", t_, ""), ("E5", tt, ""), ("B4", t_, "")]), ("A", [("C#5", 1, ""), ("E5", 1, "")]),
          ("F#m", [("F#5", t_, ""), ("G#5", t_, ""), ("A5", t_, ""), ("C#6", tt, ""), ("A5", t_, "")]), ("D", [("B5", tt, ""), ("A5", t_, ""), ("F#5", tt, ""), ("D5", t_, "")]),
          ("E", [("E5", t_, ""), ("G#5", t_, ""), ("B5", t_, ""), ("G#5", t_, ""), ("E5", t_, ""), ("D5", t_, "")]), ("E", [("E5", 1, "t"), ("r", 1, "")])]
    AH = [("A", [("A5", tt, ""), ("C#6", t_, ""), ("E6", tt, ""), ("C#6", t_, "")]), ("D", [("D6", tt, ""), ("F#6", t_, ""), ("A6", 1, "")]),
          ("A", [("E6", tt, ""), ("C#6", t_, ""), ("A5", tt, ""), ("C#6", t_, "")]), ("E", [("B5", 1, ""), ("E5", 1, "")])] + A_[4:7]
    SONG = A_ + A_ + B_ + A_ + B_ + AH + [("A", [("A5", tt, ""), ("E5", t_, ""), ("C#6", tt, ""), ("E6", t_, "")]), ("A", [("A6", 2, "")]), ("A", [])]
# ── 촛불 왈츠 (사용자 2026-12-05 '바이올린 연주곡을 만들어줘' — 샹들리에·촛불 켜진 밤의 살롱 무대용): 가단조 3/4 느린 왈츠, 새로 지은 가락
#    A(8마디, 조용히 묻는 가락) – A'(8, 한 옥타브 위로 피어남) – B(8, 다장조로 밝아짐) – A(8, 처음으로 돌아와 잦아듦) = 32마디, 96bpm 에서 딱 1분
if opt("--곡", "고엽풍") == "촛불왈츠":
    BEATS = 3; STYLE = "고엽풍"; BPM = float(opt("--빠르기", "96")); Q = 60 / BPM
    WA = [("Am", [("E5", 2, ""), ("A5", 1, "")]), ("Am", [("G5", 1.5, ""), ("F5", .5, ""), ("E5", 1, "")]),
          ("Dm", [("F5", 2, ""), ("D5", 1, "")]), ("E7", [("D5", 1, ""), ("C5", .5, ""), ("B4", .5, ""), ("G#4", 1, "")]),
          ("F", [("A4", 1, ""), ("C5", 1, ""), ("F5", 1, "")]), ("Dm", [("E5", 1.5, ""), ("D5", .5, ""), ("A4", 1, "")]),
          ("E7", [("B4", 1, ""), ("D5", 1, ""), ("G#4", 1, "")]), ("Am", [("A4", 3, "")])]
    WA2 = [("Am", [("E5", 1, ""), ("A5", 1, ""), ("C6", 1, "")]), ("Am", [("B5", 1.5, ""), ("A5", .5, ""), ("E5", 1, "")]),
           ("Dm", [("F5", 1, ""), ("A5", 1, ""), ("D6", 1, "")]), ("E7", [("B5", 1.5, ""), ("G#5", .5, ""), ("E5", 1, "")]),
           ("F", [("C6", 2, ""), ("A5", 1, "")]), ("Dm", [("A5", .5, ""), ("G5", .5, ""), ("F5", 1, ""), ("D5", 1, "")]),
           ("E7", [("E5", 1, ""), ("G#5", 1, ""), ("B5", 1, "")]), ("Am", [("A5", 2, ""), ("G5", 1, "")])]
    WB = [("C", [("E5", 1, ""), ("G5", 1, ""), ("C6", 1, "")]), ("G7", [("B5", 2, ""), ("D5", 1, "")]),
          ("Am", [("C5", 1, ""), ("E5", 1, ""), ("A5", 1, "")]), ("Em", [("G5", 2, ""), ("E5", 1, "")]),
          ("F", [("A5", 1.5, ""), ("G5", .5, ""), ("F5", 1, "")]), ("C", [("E5", 1, ""), ("G5", 1, ""), ("E5", 1, "")]),
          ("Dm", [("D5", 1, ""), ("F5", 1, ""), ("A5", 1, "")]), ("E7", [("G#5", 2, "t"), ("E5", 1, "")])]
    WE = WA[:5] + [("Dm", [("E5", 1, ""), ("D5", 1, ""), ("B4", 1, "")]), ("E7", [("C5", 1, ""), ("B4", 2, "t")]), ("Am", [("A4", 3, "")])]
    SONG = WA + WA2 + WB + WE
if opt("--곡", "고엽풍") in ("개선2", "개선3", "촛불왈츠"):
    for _b in SONG: assert abs(sum(x[1] for x in _b[1]) - (BEATS if _b[1] else 0)) < 1e-6, _b
QUAL = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "maj7": (0, 4, 7, 11), "m7b5": (0, 3, 6, 10)}
def chord(c):
    r = c[:2] if len(c) > 1 and c[1] in "b#" else c[:1]; R = m(r + "2"); return R, [R + i for i in QUAL[c[len(r):]]]
# ── 소리
HQ = opt("--바이올린", "고급") == "고급"                                # 고급(기본) | 보통
def violin(f, dur, amp, swell=0.0, trill=None, last=False, slide_from=None):
    n = int(SR * (dur + (0.45 if HQ else 0.12))); t = np.arange(n) / SR
    vd = np.clip((t - 0.18) / 0.35, 0, 1) * (0.0075 if STYLE == "고엽풍" else 0.0055)   # 늦게 시작하는 비브라토 (고엽풍은 조금 깊게)
    vr = rng.uniform(5.2, 5.9) if HQ else 5.6                         # 음마다 비브라토 빠르기가 조금씩 다름
    fr = f * (1 + vd * (0.85 if HQ else 1.0) * np.sin(2 * np.pi * vr * t + rng.uniform(0, 6)))
    if slide_from:                                                    # 포르타멘토: 앞 음에서 미끄러져 올라오거나 내려옴
        fr = fr * (slide_from / f) ** np.clip(1 - t / 0.09, 0, 1)
    if trill is not None:                                            # 트릴: 앞 2/3 동안 위 이웃음과 빠르게 번갈아
        k = (np.floor(t / 0.075) % 2 == 1) & (t < dur * 0.66); fr = np.where(k, trill, fr)
    ph = 2 * np.pi * np.cumsum(fr) / SR; s = np.zeros(n)
    for h in range(1, int(14000 / f)):
        s += np.sin(h * ph) / h * (1.0 if h < 6 else 0.93 ** (h - 5))
    jit = np.interp(t, np.linspace(0, t[-1] + 1e-3, max(2, int(dur * 12))), rng.normal(1, 0.035, max(2, int(dur * 12))))   # 활 압력 흔들림
    s *= jit
    att = 0.06 if not last else 0.12
    env = np.minimum(1, t / att) ** 0.7 * (np.clip((dur + 0.08 - t) / 0.1, 0, 1) if not HQ else np.where(t < dur, 1.0, np.exp(-np.maximum(0, t - dur) / 0.09)))   # 고급: 활을 떼도 줄이 잠깐 더 울림
    if swell > 0: env *= 1 + swell * np.sin(np.pi * np.clip(t / dur, 0, 1))      # 긴 음은 부풀었다 잦아듦
    bow = sosfilt(butter(2, [2500, 7000], "band", fs=SR, output="sos"), rng.standard_normal(n)) * (0.03 if HQ else 0.05)
    return (s + bow * (0.6 + 0.4 * np.exp(-t / 0.08))) * env * amp
# ── 실제 녹음 바이올린 (사용자 2026-12-04 '1번: 바이올린 소리를 실제 녹음으로'): VSCO 2 Community Edition 독주 바이올린 Arco Vib(CC0, 3도 간격 G3~C7, 여림 p·셈 f)
#    음마다 가장 가까운 녹음을 골라(±2반음 안) 높이를 맞춰 늘이고 줄임, p·f 를 세기에 따라 섞음. 이음줄 안의 음은 첫소리(활 대는 소리)를 건너뛰고 앞 음과 겹쳐 이어 붙임
#    받기: models/받은자료/VSCO2_바이올린/ (실사3D.md '녹음 바이올린' 참고, 깃에 안 올림)
import os as _os
REC = opt("--바이올린", "녹음") == "녹음"; _RS = {}                        # 기본 = 실제 녹음(사용자 결정 2026-12-04 'B1 으로'), 예전 계산한 소리는 --바이올린 고급
_VD = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "models", "받은자료", "VSCO2_바이올린")
if REC and not _os.path.isdir(_VD) or REC and not _os.listdir(_VD):        # 새 서버: 녹음 30개(약 75MB)만 골라 받음
    import subprocess as _sp, tempfile as _tf, shutil as _sh
    _tmp = _tf.mkdtemp(); print("녹음 바이올린 받는 중 (VSCO 2 CE, CC0)…")
    _sp.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", "https://github.com/sgossner/vsco-2-ce", _tmp], check=True, env={**_os.environ, "GIT_LFS_SKIP_SMUDGE": "1"})
    _sp.run(["git", "-C", _tmp, "sparse-checkout", "set", "Strings/Solo Violin/Arco Vib"], check=True); _sp.run(["git", "-C", _tmp, "checkout", "-q", "HEAD"], check=True)
    _os.makedirs(_VD, exist_ok=True)
    for _f in _os.listdir(_os.path.join(_tmp, "Strings", "Solo Violin", "Arco Vib")): _sh.copy(_os.path.join(_tmp, "Strings", "Solo Violin", "Arco Vib", _f), _VD)
    _sh.rmtree(_tmp, ignore_errors=True)
if REC:
    import glob as _gl
    for _f in _gl.glob(_os.path.join(_VD, "*.wav")):
        _nm = _os.path.basename(_f).split("_"); _d, _sr = sf.read(_f); _d = _d.mean(1) if _d.ndim > 1 else _d
        _on = int(np.argmax(np.abs(_d) > 0.02 * np.abs(_d).max())); _RS.setdefault(m(_nm[2]), {})[_nm[3][0]] = _d[max(0, _on - int(0.005 * _sr)):]
    if not _RS: raise SystemExit("녹음 바이올린 자료가 없음: models/받은자료/VSCO2_바이올린/ (VSCO-2-CE Strings/Solo Violin/Arco Vib)")
def violin_rec(mi, dur, amp, legato=False, trill=None, last=False):
    k = min(_RS, key=lambda x: abs(x - mi)); ratio = 2 ** ((mi - k) / 12)
    rel = 0.35 if last else 0.16; skip = 0.12 if legato else 0.0; n = int(SR * (dur + rel))
    vel = float(np.clip((amp - 0.22) / 0.2, 0, 1))
    def take(src):
        pos = (skip * SR + np.arange(n) * ratio); pos = np.minimum(pos, len(src) - 2)
        return np.interp(pos, np.arange(len(src)), src)
    smp = _RS[k]; x = take(smp.get("p", smp.get("f"))) * (1 - vel) + take(smp.get("f", smp.get("p"))) * vel
    if trill is not None:                                              # 트릴: 위 이웃음 녹음과 0.075초씩 번갈아
        k2 = min(_RS, key=lambda x_: abs(x_ - (mi + 2))); r2 = 2 ** ((mi + 2 - k2) / 12); s2 = _RS[k2].get("p")
        y2 = np.interp(np.minimum(0.15 * SR + np.arange(n) * r2, len(s2) - 2), np.arange(len(s2)), s2)
        t_ = np.arange(n) / SR; sw = (np.floor(t_ / 0.075) % 2 == 1) & (t_ < dur * 0.66); x = np.where(sw, y2 * np.abs(x).max() / (np.abs(y2).max() + 1e-9), x)
    t = np.arange(n) / SR; env = np.where(t < dur, 1.0, np.exp(-(t - dur) / (rel / 3)))
    if legato: env *= np.minimum(1, t / 0.04)                          # 이음줄: 앞 음과 40ms 겹쳐 매끄럽게
    return x * env * amp * 1.6
def body(x):
    """바이올린 몸통 울림 (사용자 2026-12-04 '바이올린 특유의 울림'): 실제 바이올린 몸통처럼 공명 모드 여럿의 충격응답을 만들어 줄 소리에 덧씌움
       — 공기 울림 A0(약 275Hz)·나무 판 B1-/B1+(460·540Hz)·C 모드, 1~5kHz 촘촘한 모드(브리지 언덕 2~3kHz 강조). 모드마다 천천히 잦아듦(Q 15~60)"""
    n = int((0.6 if HQ else 0.35) * SR); t = np.arange(n) / SR; ir = np.zeros(n); r2 = np.random.default_rng(3)
    modes = [(275, 1.0, 18), (405, 0.45, 25), (460, 0.9, 30), (540, 1.0, 30), (650, 0.5, 30), (800, 0.45, 35), (1050, 0.4, 35)]
    if HQ:
        # 고급 바이올린(사용자 2026-12-04 '고급 바이올린 울림처럼'): 낮은 공기 울림·나무 울림이 굵고(A0·B1 크게), 1~1.6kHz 콧소리는 적고,
        #   2.2~3.6kHz '노래하는 울림'이 크고, 모드가 촘촘하고 오래 울림(Q 높음) → 비브라토 때 배음이 모드 사이를 지나며 반짝임
        modes = [(278, 1.4, 22), (410, 0.5, 30), (465, 1.2, 40), (545, 1.25, 40), (660, 0.55, 40), (790, 0.5, 45), (950, 0.4, 45)]
        for f in r2.uniform(1000, 7000, 200):
            w = 0.35 * (0.55 if 1000 < f < 1600 else 1.9 if 2200 < f < 3600 else 1.0) * r2.uniform(0.4, 1.0); modes.append((f, w, r2.uniform(45, 95)))
    else:
        for f in r2.uniform(1100, 6000, 70): modes.append((f, 0.35 * (1.6 if 2000 < f < 3200 else 1.0) * r2.uniform(0.4, 1.0), r2.uniform(30, 60)))
    for f, a_, qq in modes: ir += a_ * np.exp(-np.pi * f * t / qq) * np.sin(2 * np.pi * f * t + r2.uniform(0, 6))
    ir /= np.abs(ir).max(); ir[0] += float(opt("--직접음", "3.0"))                                 # 바로 가는 소리 + 몸통 울림
    y = fftconvolve(x, ir)[: len(x)]
    F = np.fft.rfft(y); f = np.fft.rfftfreq(len(y), 1 / SR); g = (1 / (1 + (f / 11000) ** 4)) * (1 + float(opt("--밝기", "2.2")) * np.clip((f - 1800) / 2200, 0, 1) * np.clip((13000 - f) / 4000, 0, 1)); g[f < 190] *= (f[f < 190] / 190) ** 2   # 고음 밝게(사용자 2026-12-04)
    y = np.fft.irfft(F * g, len(y)); return y / (np.abs(y).max() + 1e-9) * np.abs(x).max()
OPEN = [55, 62, 69, 76]                                                  # 빈 줄 G3 D4 A4 E5
def sympathetic(mi, dur):
    """공명 울림: 누른 음이 빈 줄과 같은 음·5도·옥타브면 그 빈 줄이 함께 울려 여운이 남음"""
    n = int(SR * (dur + 1.6)); t = np.arange(n) / SR; o = np.zeros(n)
    for os_ in OPEN:
        iv = (mi - os_) % 12
        if iv in (0, 7) and mi >= os_:
            k = 1 if iv == 0 else 1
            f = hz(os_) * (2 if iv == 0 and mi - os_ >= 12 else 1) * (1.5 if iv == 7 else 1)
            o += np.sin(2 * np.pi * f * t) * np.minimum(1, t / 0.15) * np.exp(-np.maximum(0, t - dur) / 0.7) * (0.08 if iv == 0 else 0.04)
    return o
def harpsi(f, dur, amp):
    n = int(SR * min(dur + 1.2, 3.0)); N = max(2, int(SR / f)); buf = rng.uniform(-1, 1, N); o = np.empty(n)
    for i in range(n):                                               # 밝게 튕기는 줄 (깃털 채로 뜯음)
        v = buf[i % N]; o[i] = v; buf[i % N] = 0.9985 * (0.85 * v + 0.15 * buf[(i + 1) % N])
    o += 0.3 * np.roll(o, int(SR / f / 2))                           # 두 줄(8피트+) 섞인 쇳빛
    return o * amp * np.minimum(1, np.arange(n) / 40)
GQ = opt("--기타", "고급") == "고급"                                     # 기타는 고급 소리가 기본(사용자 2026-12-04 '기타가 고급이면 내는 특유의 소리를 기억해 두라') = 실사3D/고급기타.py, 예전 소리는 --기타 보통
GB = opt("--기타울림", "고급") == "고급"                                  # 기타 몸통 울림은 고급 울림이 기본(사용자 2026-12-04 '고급이 있으면 그 울림을 기타 기본에') — 줄 소리는 --기타 로 고름
import os as _os; _G = {}; exec(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "고급기타.py"), encoding="utf-8").read(), _G)
def guitar(f, dur, amp, bright=0.35):                                 # 나일론 기타 (부드러운 줄 튕김)
    if GQ: return _G["pluck_hq"](f, dur, amp, bright * 0.8)
    n = int(SR * min(dur + 1.0, 3.0)); N = max(2, int(SR / f)); buf = rng.uniform(-1, 1, N)
    for _ in range(3): buf = np.convolve(buf, [bright, 1 - bright], "same")
    o = np.empty(n)
    for i in range(n): v = buf[i % N]; o[i] = v; buf[i % N] = 0.996 * 0.5 * (v + buf[(i + 1) % N])
    return o * amp * np.minimum(1, np.arange(n) / (0.006 * SR)) ** 1.5
def cello(f, dur, amp):
    n = int(SR * (dur + 0.15)); t = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(f * (1 + 0.003 * np.clip(t - 0.3, 0, 1) * np.sin(2 * np.pi * 5 * t))) / SR
    s = sum(np.sin(h * ph) / h for h in range(1, int(4000 / f)))
    env = np.minimum(1, t / 0.12) * np.clip((dur + 0.1 - t) / 0.15, 0, 1)
    return sosfilt(butter(2, 2200, fs=SR, output="sos"), s) * env * amp
# ── 늘어놓기
SOLO = opt("--반주", "없음") == "없음"                                # 바이올린 독주가 기본(사용자 2026-12-04 '바이올린 독주로'), 기타·첼로·하프시코드 반주는 --반주 있음
if SOLO:
    while SONG and not SONG[0][1]: SONG = SONG[1:]                   # 독주는 반주만 있던 여는 마디를 뺌
# ── 연주 표현 (사용자 2026-12-04 '2번: 연주자처럼'): --표현 1
#    이음줄: 한 마디 안 8분음표(반 박 이하) 2~4개를 활 한 번에(활 방향 안 바뀜, 활.json 의 '활묶음' 같은 번호),
#    셈여림: 4마디 프레이즈마다 점점 커졌다(셋째 마디) 끝에서 잦아듦, 늦추기: 프레이즈 끝 마디 6%·곡 끝 두 마디 12·25% 느리게
EXPR = opt("--표현", "0") == "1"
BAR = BEATS * Q
BF = [1.0] * len(SONG)
if EXPR:
    for bi in range(len(SONG)):
        if bi % 4 == 3: BF[bi] = 1.06
    for k_, f_ in ((2, 1.12), (1, 1.25)):
        if len(SONG) >= k_ + 1 and SONG[-k_][1]: BF[-k_] = f_
    if not SONG[-1][1] and len(SONG) >= 3: BF[-2], BF[-3] = 1.25, 1.12
BS = np.concatenate([[0], np.cumsum([BAR * f_ for f_ in BF])])            # 마디 시작 시각
TOTAL = BS[-1] + 3.5
V = np.zeros(int(SR * TOTAL)); H = np.zeros_like(V); C = np.zeros_like(V); BOWS = []
def phrase_amp(bi, frac):                                             # 4마디 프레이즈 안 위치(0~4) → 세기 배율
    if not EXPR: return 1.0
    x = (bi % 4 + frac) / 4; return 0.82 + 0.3 * np.sin(np.pi * min(1, x / 0.8)) ** 1.2 if x < 0.8 else 0.82 + 0.3 * (1 - (x - 0.8) / 0.2) * 0.6
def slur_groups(notes):                                               # 마디 안 음들의 활묶음 번호
    g = []; cur = -1; run = 0
    for i_, (nm, d, orn) in enumerate(notes):
        short = d <= 0.5 and nm != "r" and orn == ""
        if EXPR and short and run > 0 and run < 4 and g and notes[i_ - 1][1] <= 0.5 and notes[i_ - 1][0] != "r": run += 1
        else: cur += 1; run = 1 if short else 0
        g.append(cur)
    return g
def put(buf, t0, sig):
    i = int(t0 * SR); j = min(len(buf), i + len(sig)); buf[i:j] += sig[: j - i]
bowdir = 1; prev = 0; GID = 0
for bi, (ch, notes) in enumerate(SONG):
    t0 = BS[bi]; R, tones = chord(ch); Qb = Q * BF[bi]; grp = slur_groups(notes); lastg = None
    if SOLO: pass
    elif STYLE == "고엽풍":                                            # 기타: 1박 베이스(뿌리음) · 3박 베이스(5도) · 2·4박 화음 셋을 살짝 흩어 쳐서
        put(H, t0, guitar(hz(R + 12), 2 * Q, 0.55))
        if BEATS != 3: put(H, t0 + 2 * Q, guitar(hz(R + 19 if R + 19 < 52 else R + 7), 2 * Q, 0.45))
        for b in ((1, 2) if BEATS == 3 else (1, 3)):                 # 3박자(왈츠)는 쿵-짝-짝: 1박 베이스, 2·3박 화음
            for k, tn in enumerate(tones[1:4]): put(H, t0 + b * Q + k * 0.018, guitar(hz(tn + 24), Q, 0.2))
        put(C, t0, cello(hz(R + 12 if R + 12 < 50 else R), BAR * 0.95, 0.22))
    else:
        put(H, t0, harpsi(hz(R), BAR, 0.5)); put(H, t0, harpsi(hz(R + 12), BAR, 0.22))
        for k, b in enumerate((1, 1.5, 2, 2.5)):                     # 오른손 화음 펼침 (2·3박에 8분음표로)
            put(H, t0 + b * Q, harpsi(hz(tones[(k + 1) % len(tones)] + 24), Q, 0.16))
        put(C, t0, cello(hz(R + 12 if R + 12 < 50 else R), BAR * 0.95, 0.35))
    p = t0; last_bar = bi == len(SONG) - 1; beat = 0.0
    for ni, (nm, d, orn) in enumerate(notes):
        if nm == "r": p += d * Qb; beat += d; continue
        mi = m(nm); dur = d * Qb
        legato = EXPR and lastg == grp[ni]
        if not legato and lastg is not None: bowdir *= -1
        if lastg is None and BOWS: bowdir *= -1
        lastg = grp[ni]; GID += 0 if legato else 1
        amp = 0.32 * (1.15 if bi % 8 in (3, 7) else 1.0) * phrase_amp(bi, beat / BEATS)
        if REC:
            sig = violin_rec(mi, dur * (0.97 if d < 1 and not EXPR else 1.0), amp * (1.0 + (0.12 if d >= 1.5 else 0)), legato=legato, trill=(mi if orn == "t" else None), last=last_bar)
        else:
            tr = hz(mi + (1 if nm[0] in "EB" else 2)) if orn == "t" else None
            sl = hz(prev) if STYLE == "고엽풍" and prev and abs(mi - prev) >= 3 and rng.random() < 0.6 else None
            sig = violin(hz(mi), dur * (0.97 if d < 1 else 0.99), amp, swell=0.25 if d >= 1.5 else 0.0, trill=tr, last=last_bar, slide_from=sl)
            if orn == "o":                                           # 모르덴트: 음-아래음-음 빠르게
                lo = violin(hz(mi - 2), 0.07, 0.3); sig[:len(lo)] = sig[:len(lo)] * np.linspace(0.3, 1, len(lo)) + lo * 0.6
        prev = mi
        put(V, p - (0.04 if legato and REC else 0), sig)
        if not REC: put(V, p, sympathetic(mi, dur))
        BOWS.append({"시작": round(p, 3), "길이": round(dur, 3), "방향": "내림" if bowdir > 0 else "올림", "음": nm, "활묶음": GID}); p += dur; beat += d
    lastg = None
V = body(V) if not REC else V                                         # 녹음은 진짜 몸통 울림이 이미 들어 있음
if STYLE == "고엽풍" and GB: H = _G["guitar_body"](H)
mix = np.stack([V, V], 1) if SOLO else np.stack([V * 0.95 + H * 0.55 + C * 0.6, V * 0.85 + H * 0.65 + C * 0.55], 1)   # 독주는 가운데, 반주가 있으면 바이올린 조금 왼쪽
n = int(3.0 * SR); ir = rng.standard_normal((n, 2)) * np.exp(-np.arange(n) / (0.62 * SR))[:, None]; ir[:int(0.03 * SR)] = 0   # 홀 울림 (조금 길게)
for d_, g_ in ((0.031, 0.5), (0.047, 0.4), (0.063, 0.3)): ir[int(d_ * SR)] += g_ * 40                                         # 이른 되울림
wet = np.stack([fftconvolve(mix[:, c], ir[:, c])[: len(mix)] for c in range(2)], 1); wet *= np.abs(mix).max() / (np.abs(wet).max() + 1e-9)
y = mix * 0.74 + wet * 0.38; y = y / np.abs(y).max() * 0.89
fade = int(2.5 * SR); y[-fade:] *= np.linspace(1, 0, fade)[:, None]
# ── 유튜브 소리 크기 맞추기 (사용자 2026-12-04 '4번'): 유튜브 기준 -14 LUFS(pyloudnorm, MIT) + 최고 -1dB 넘는 곳만 부드럽게 눌러 줌(리미터). --크기 0 이면 예전처럼
LU = float(opt("--크기", "-14"))
if LU < 0:
    import pyloudnorm as _pl
    g = 10 ** ((LU - _pl.Meter(SR).integrated_loudness(y)) / 20); y = y * g
    pk = 10 ** (-1 / 20); a_ = np.abs(y).max(1); need = np.minimum(1, pk / np.maximum(a_, 1e-9))
    w = int(0.005 * SR)
    from scipy.ndimage import minimum_filter1d as _mf, uniform_filter1d as _uf
    gain = _uf(_mf(need, size=8 * w + 1), size=4 * w + 1)                # 앞뒤 20ms 를 미리 보고 부드럽게 줄임
    y = y * np.minimum(gain, 1)[:, None]; y = np.clip(y, -pk, pk)
    print("소리 크기: %.1f LUFS (목표 %.0f), 최고 %.2f" % (_pl.Meter(SR).integrated_loudness(y), LU, np.abs(y).max()))
sf.write(out, y.astype(np.float32), SR)
json.dump({"빠르기": BPM, "마디초": round(BAR, 4), "박자": BEATS, "마디수": len(SONG), "활": BOWS}, open(out.rsplit(".", 1)[0] + "_활.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(f"끝: {out} {len(y) / SR:.1f}초, 마디 {len(SONG)}, 활 바뀜 {len(BOWS)}")
