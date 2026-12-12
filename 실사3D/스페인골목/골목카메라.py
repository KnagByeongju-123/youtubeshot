"""스페인 골목(포도덩굴 지붕) 사진 입체 무대 + 바이올린·첼로 이중주 (사용자 2026-12-12 '여기를 입체배경으로 · 바이올린 첼로 2중주를 배치')
   현악이중주/이중주카메라.py 를 그대로 쓰고 숫자만 바꿈. 무대 = 사진무대_배경.py 로 만든 골목_배경.blend (인물 자리 = 원점, 땅 높이 0)
   사진 맞춤: 세로 사진(1649×2496)의 가운데 띠(위 480px부터 928px)를 16:9 로 자름, 화각 48°, 위로 3.3° 듦, 카메라 높이 0.62m(무대를 땅에 맞춰 옮긴 뒤), 서는거리 7m
   무대 만들기(깃에 없는 .blend): .bpy_venv/bin/python -I 실사3D/사진무대_배경.py 실사3D/스페인골목/골목.png <폴더> --앞소품 0 --소품 없음 --샷 정면 --크기 960x540
        --사진화각 48 --사진숙임 3.3 --사진높이 0.9 --서는거리 7 --멀리 40   → <폴더>/골목_배경.blend 를 이 폴더로 복사
   샘플: 무대샷.py -- --폴더 F --장 100 → 이중주샷.py -- --누구 A(첼로 1번)/B(바이올린 8번) --폴더 F --장 100 --그림자판 1.2x6 --카메라 실사3D/스페인골목/골목카메라.py → 무대샷.py 합치기 F 100"""
import os, json, math
import numpy as np
_ORIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "현악이중주", "이중주카메라.py")
exec(open(_ORIG, encoding="utf-8").read(), globals())          # HERE = 이 폴더 → 컷.json 도 이 폴더
_P = math.radians(3.3)
M_POS = np.array([0.0, -7.0, 0.62]); M_TGT = M_POS + 6.0 * np.array([0.0, math.cos(_P), math.sin(_P)]); M_LENS = 18.0 / math.tan(math.radians(24.0))
M_R = look(M_POS, M_TGT)
PEOPLE["A"]["자리"] = (-0.75, 0.0, 0.0); PEOPLE["A"]["돌림"] = 15.0
PEOPLE["B"]["자리"] = (0.80, 0.25, 0.0); PEOPLE["B"]["돌림"] = -15.0
STAGE = os.path.join(HERE, "골목_배경.blend")
