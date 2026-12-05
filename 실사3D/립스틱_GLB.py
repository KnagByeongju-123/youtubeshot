"""AI 메시 GLB 인물(여자모델 1·4번 — 피부·옷이 그림 한 장)의 입술에 립스틱 색을 칠한 피부 그림을 만듦
   (사용자 2026-12-05 '1,4번 립스틱 색상 추가해줘 (입 벌림 기준 위아래 입술 밸런스 맞게)')
   · 입술 자리: <모델>.혈색.json 의 입꼬리 두 점 둘레의 얼굴 앞쪽 꼭짓점 → UV 그림 위로 옮겨 칠할 곳을 정함
   · 위·아래 입술 나눔: 입 벌림 모양 키(MouthOpen)에서 아래로 움직이는 꼭짓점 = 아래 입술(턱), 거의 안 움직임 = 위 입술
     → 입술마다 따로 '붉은 정도'를 0~1 로 맞춤: 그림에서 위 입술이 더 옅고 가늘어 입을 벌리면 아래 입술만 빨갛게 보였음
       → 둘 다 같은 진하기로 (--위 1.15 = 위 입술을 조금 더, 벌리면 위 입술이 얇게 보여서)
   · 입술 결(밝고 어두움)은 남기고 색만 바꿈(립스틱.py 와 같은 칠). 피부 그림 원본은 그대로, 새 그림 <모델>.립스틱.png 저장
     → 피부실감.py apply_all 이 GLB 를 불러올 때 이 그림으로 바꿔 끼움(자동, 1·4번)
   사용: .bpy_venv/bin/python -I 실사3D/립스틱_GLB.py -- <인물.glb> [--색 9A1030] [--세기 1.0] [--위 1.0] [--윗입술채움 0.13(입 너비 비율)] [--확인 <확인.png>]"""
import sys, os, json, subprocess
import numpy as np

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
HERE = os.path.dirname(os.path.abspath(__file__))

if a[0] != "--칠하기":
    # ── 1단계(블렌더): 피부 그림·입술 둘레 삼각형(UV)을 꺼냄
    import bpy, tempfile
    glb = a[0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    pts = {p["이름"]: p for p in json.load(open(os.path.splitext(glb)[0] + ".혈색.json", encoding="utf-8"))["점"]}
    L_, R_ = np.array(pts["왼입꼬리"]["xyz"]), np.array(pts["오른입꼬리"]["xyz"])
    o = bpy.data.objects[pts["왼입꼬리"]["메시"]]; me = o.data
    mat = next(m for m in me.materials if m and m.name == "Material_0")
    bs = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    img = bs.inputs["Base Color"].links[0].from_node.image
    tmp = tempfile.mkdtemp(prefix="립스틱_"); src_png = os.path.join(tmp, "피부.png")
    img.filepath_raw = src_png; img.file_format = "PNG"; img.save()
    n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    c = (L_ + R_) / 2; w = np.linalg.norm(L_ - R_)
    fy = min(L_[1], R_[1])        # 입꼬리 앞뒤 자리 (앞 = -y)
    dx = (co[:, 0] - c[0]) / (0.62 * w); dz = (co[:, 2] - c[2]) / (0.34 * w)
    geo = np.clip((1 - (dx ** 2 + dz ** 2)) / 0.3, 0, 1) * (co[:, 1] < fy + 0.15 * w)
    op = np.empty(n * 3, np.float32); me.shape_keys.key_blocks["MouthOpen"].data.foreach_get("co", op); mv = op.reshape(-1, 3)[:, 2] - co[:, 2]
    low = mv < -0.12 * np.abs(mv[geo > 0]).max()          # 입을 벌리면 내려가는 쪽 = 아래 입술
    print(f"  입술 둘레 꼭짓점 {int((geo > 0).sum())}개 (아래 {int((low & (geo > 0)).sum())})")
    me.calc_loop_triangles()
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    tri = np.array([t.loops[:] for t in me.loop_triangles]); tv = np.array([t.vertices[:] for t in me.loop_triangles])
    g = geo[tv].mean(1); keep = g > 0
    # 윗입술 안쪽(두 입술이 닿는 줄 가까이)은 그림에서 옅게 그려져 붉은 정도로 고르면 비어 칠이 얼룩졌음
    #   → 아래 입술 꼭짓점과의 거리(3D)가 FILL 이내인 윗입술은 붉은 정도와 상관없이 꽉 칠함 (사용자 2026-12-05 '윗입술을 같은 색으로 칠해봐')
    #   아래 입술도 맞닿는 줄 가까이는 같게(하얀 반점·요철 메움, 사용자 '요철이 있으면 메꾸고')
    up_i = np.where((geo > 0) & ~low)[0]; lo_i = np.where((geo > 0) & low)[0]
    ds = np.full(n, 9.0)
    for A_, B_ in ((up_i, lo_i), (lo_i, up_i)):
        if not len(B_): continue
        for k0 in range(0, len(A_), 512):
            ii = A_[k0:k0 + 512]; ds[ii] = np.sqrt(((co[ii, None, :] - co[None, B_, :]) ** 2).sum(2)).min(1)
    FILL = float(opt("--윗입술채움", "0.13")) * w
    side = np.clip((0.40 * w - np.abs(co[:, 0] - c[0])) / (0.12 * w), 0, 1)     # 입꼬리 안쪽만 (0.53w 까지는 입꼬리 밖 피부에 번졌음)
    force = np.clip((FILL - ds) / (0.35 * FILL), 0, 1) * side * np.where(low, 0.8, 1.0)
    np.savez(os.path.join(tmp, "입술.npz"), uv=uv[tri[keep]], g=g[keep], low=(low[tv[keep]].sum(1) >= 2), force=force[tv[keep]].mean(1))
    out = os.path.splitext(glb)[0] + ".립스틱.png"
    r = subprocess.run([os.path.join(HERE, "..", ".supertonic_venv", "bin", "python"), os.path.abspath(__file__), "--칠하기", tmp, out] +
                       sum(([k, opt(k, "")] for k in ("--색", "--세기", "--위", "--확인") if k in a), []))
    sys.exit(r.returncode)

# ── 2단계(그림 파이썬, OpenCV): 칠하기
import cv2
tmp, out = a[1], a[2]
C = np.array([int(opt("--색", "9A1030").lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
K = float(opt("--세기", "1.0")); UP = float(opt("--위", "1.0"))
bgr = cv2.imread(os.path.join(tmp, "피부.png"), cv2.IMREAD_COLOR); H, W = bgr.shape[:2]
rgb = bgr[..., ::-1].astype(np.float32) / 255; before = rgb.copy()
d = np.load(os.path.join(tmp, "입술.npz"))
G = np.zeros((H, W), np.float32); UPm = np.zeros((H, W), np.float32)
FO = np.zeros((H, W), np.float32)
for t, g, lo_, fo in zip(d["uv"], d["g"], d["low"], d["force"]):
    # 4번은 삼각형이 그림에서 1~2칸뿐이라 정수 좌표로 칠하면 빠지는 칸이 생겨 하얀 반점(요철)으로 남았음
    #   → 무게중심에서 0.8칸 바깥으로 키워 소수점 좌표(shift 4 = 1/16칸)로 칠함
    q = np.stack([t[:, 0] * W, (1 - t[:, 1]) * H], 1); cen = q.mean(0); dv = q - cen
    q = q + dv / np.maximum(np.linalg.norm(dv, axis=1, keepdims=True), 1e-6) * 0.8
    p = np.round(q * 16).astype(np.int32)
    cv2.fillConvexPoly(G, p, float(g), shift=4); cv2.fillConvexPoly(UPm, p, 0.0 if lo_ else 1.0, shift=4); cv2.fillConvexPoly(FO, p, float(fo), shift=4)
FO = cv2.GaussianBlur(FO, (0, 0), 1.0)
G = cv2.GaussianBlur(cv2.dilate(G, np.ones((3, 3), np.uint8)), (0, 0), 2)
UPm = cv2.GaussianBlur(cv2.dilate(UPm, np.ones((3, 3), np.uint8)), (0, 0), 2)
# 그림에서 입술(붉은 곳) 고르기, 위·아래 따로 0~1 로
#   (꼭짓점(3D)마다 정해 이어 칠하는 방법도 해 봤으나 얼룩덜룩·입술 밖으로 번져 그만둠, 2026-12-05)
hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV).astype(np.float32); sat = hsv[..., 1] / 255
hh = hsv[..., 0] * 2; hh = np.where(hh > 180, hh - 360, hh)
red = sat * np.clip((30 - hh) / 20, 0, 1)                 # 붉고 진할수록 (피부는 덜 붉음)
lip = np.zeros_like(red)
for part, sel in (("위", UPm > 0.5), ("아래", UPm <= 0.5)):
    reg = (G > 0.05) & sel
    if reg.sum() < 50: print("  ", part, "입술 자리 없음"); continue
    lo, hi = np.percentile(red[reg], 55), np.percentile(red[reg], 97)      # 35 는 입술 위 피부(인중)까지 톱니로 칠해졌음
    v = np.clip((red - lo) / max(hi - lo, 1e-3), 0, 1) * (UP if part == "위" else 1.0)
    lip = np.where(sel, v, lip); print(f"   {part} 입술: 붉은 정도 {lo:.3f}~{hi:.3f}")
# 작은 구멍만 메움 — 크게 메우거나 흐리면 그림 조각(UV 섬) 경계를 넘어 입술 위 피부에 톱니 모양으로 번졌음 (9·15px)
lip = cv2.GaussianBlur(cv2.morphologyEx(lip, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))), (0, 0), 0.8)
lip = np.maximum(lip, FO)                   # 두 입술이 맞닿는 쪽은 꽉
M = np.clip(G * lip * 1.3, 0, 1) * K       # 1.3: 입술 가운데는 꽉 채워 칠함 (사용자 '립스 더 진하게')
M = cv2.GaussianBlur(M, (0, 0), 0.8)
lum = rgb.mean(2, keepdims=True); ref = np.sum(lum[..., 0] * (M > 0.3 * K)) / max(np.sum(M > 0.3 * K), 1)
ratio = np.clip(lum / max(ref, 1e-3), 0.85, 1.25)        # 어두운 곳은 0.85 까지만 — 그림에서 어두운 윗입술 가운데가 진한 선으로 보였음 (사용자 2026-12-05 '윗입술 중앙에 진한 선 지워줘')
ratio = ratio * (1 - FO[..., None]) + FO[..., None]       # 꽉 칠하는 곳은 밝기 결도 고르게 (하얀 반점이 옅은 얼룩으로 남았음)
paint = np.clip(C[None, None, :] * ratio ** 0.4, 0, 1)   # 입술 결은 조금만 남김
rgb = rgb * (1 - M[..., None]) + paint * M[..., None]
cv2.imwrite(out, (rgb[..., ::-1] * 255 + 0.5).clip(0, 255).astype(np.uint8))
print("  저장", out, f"(칠한 곳 {int((M > 0.3 * K).sum())}점)")
if opt("--확인", ""):
    ys, xs = np.where(M > 0.3 * K); y0, y1, x0, x1 = max(ys.min() - 40, 0), ys.max() + 40, max(xs.min() - 40, 0), xs.max() + 40
    sh = lambda r: (r[y0:y1, x0:x1, ::-1] * 255).astype(np.uint8)
    cv2.imwrite(opt("--확인", ""), np.hstack([sh(before), sh(rgb), cv2.cvtColor((M[y0:y1, x0:x1] * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)]))
