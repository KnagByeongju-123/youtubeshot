"""길 끝 건물이 무너지고 새 건물이 솟아나는 장면 전환 — 블렌더로 직접 만든 3D 건물 (사용자 2026-12-04
  ※ 기본은 블렌더 무대 안 3D(사진무대.py --건물전환 · 실사3D/건물전환무대.py, 사용자 결정 2026-12-04) — 이 2D 도구는 카메라 고정 시험용
  '기존 건물은 부서지듯 흘러내리고 새로운 건물이 솟아나는 전환', '유사한 사이즈 건물을 직접 만들어야', '뒤쪽에만 적용', 무대 = 모던 거리 사진, 새 건물 = 러시아풍)
  1) 사진 속 길 끝 건물 자리(--자리 x0,y0,x1,y1 — 사진 화소, y1 = 건물이 땅에 닿는 줄)를 3D 벽 조각(약 0.8m 덩이)들로 만들고, 사진 카메라 자리에서
     사진을 그대로 입힘(처음엔 사진과 똑같아 보임). 하늘 화소는 투명, 전구 줄은 조각에서 지우고 앞에 남김
  2) 조각마다 조금씩 다른 때에(아래 줄부터) 흔들리다 중력처럼 떨어지며 돌아감 → 땅 줄 아래로 사라짐(앞 사진이 가림)
  3) 직접 만든 러시아풍 건물(흰 회벽·녹색 지붕·금빛 양파 돔·파란 작은 돔·불 켜진 아치 창)이 땅 밑에서 솟아오름 (끝에 살짝 넘쳤다 자리 잡음)
  4) 블렌더는 그 칸만(투명 바탕) 찍고, 건물전환_합성 단계(이 파일 --합성)가 하늘 바탕 → 블렌더 그림 → 앞 사진(구멍 뚫린) → 먼지 순서로 합침
사용:
  .bpy_venv/bin/python -I 실사3D/건물전환.py <사진> <결과폴더> [--자리 311,120,402,380] [--초 8] [--무너짐 1.0] [--솟음 2.6] [--크기 1920] [--샘플 24]
  .supertonic_venv/bin/python 실사3D/건물전환.py --합성 <사진> <결과폴더> [--자리 ...] [--mp4 결과.mp4]
"""
import sys, os, math, json, subprocess
import numpy as np

a = sys.argv[1:]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
COMPOSE = "--합성" in a; PREP = "--준비" in a
if COMPOSE: a.remove("--합성")
if PREP: a.remove("--준비")
PHOTO, OUT = os.path.abspath(a[0]), os.path.abspath(a[1]); os.makedirs(OUT, exist_ok=True)
X0, Y0, X1, Y1 = (float(v) for v in opt("--자리", "311,120,402,380").split(","))
SEC = float(opt("--초", "8")); FPS = 24; TC = float(opt("--무너짐", "1.0")); TR = float(opt("--솟음", "2.6"))
NF = int(round(SEC * FPS))
def ease(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)

def prep():
    """사진에서: 하늘 가림·전구 가림(구멍 칸 안), 전구를 지운 조각용 그림 → 결과폴더에 저장"""
    import cv2
    P = cv2.imread(PHOTO); h, w = P.shape[:2]; f = P.astype(np.float32) / 255
    B, G, R = f[..., 0], f[..., 1], f[..., 2]; lum = 0.11 * B + 0.59 * G + 0.3 * R
    yy, xx = np.mgrid[0:h, 0:w]
    bulb = ((lum > 0.62) & (R > B)).astype(np.uint8); bulb = cv2.dilate(bulb, np.ones((3, 3), np.uint8))
    tex = cv2.GaussianBlur(np.abs(cv2.Laplacian(lum, cv2.CV_32F)), (0, 0), 1.5)
    sky = ((B - R > 0.08) & (B > G) & (tex < 0.05) & (bulb == 0)).astype(np.uint8)
    n_, lab = cv2.connectedComponents(sky); keep = np.zeros_like(sky)
    for i in range(1, n_):
        m_ = lab == i
        if yy[m_].min() < 5: keep[m_] = 1                                    # 화면 위 끝에 닿은 하늘만
    sky = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    clean = cv2.inpaint(P, bulb * 255, 3, cv2.INPAINT_TELEA)                 # 조각 그림: 전구를 지움 (전구는 앞에 남아 떠 있음)
    rgba = np.dstack([clean, ((1 - sky) * 255).astype(np.uint8)]); cv2.imwrite(os.path.join(OUT, "_조각그림.png"), rgba)
    cv2.imwrite(os.path.join(OUT, "_전구.png"), bulb * 255); cv2.imwrite(os.path.join(OUT, "_하늘.png"), sky * 255)
    return w, h

if PREP:
    print(*prep())
elif not COMPOSE:
    import bpy, bmesh
    from mathutils import Vector as V, Euler
    _r = subprocess.run([os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".supertonic_venv", "bin", "python"), os.path.abspath(__file__), "--준비", PHOTO, OUT],
                        capture_output=True, text=True, check=True)                            # 사진 준비는 OpenCV 가 있는 .supertonic_venv 에서
    W_, H_ = (int(v) for v in _r.stdout.split()[-2:])
    sc = bpy.context.scene
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob)
    RW = int(opt("--크기", "1920")); RH = int(round(RW * H_ / W_)) // 2 * 2
    sc.render.resolution_x, sc.render.resolution_y = RW, RH; sc.render.film_transparent = True
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "24")); sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"                       # 사진 색이 그대로 나오게 (Filmic·AgX 는 색을 바꿈)
    # 그 칸만 찍음 (나머지는 투명) — 빠름
    pad = 0.012; sc.render.use_border = True; sc.render.use_crop_to_border = False
    sc.render.border_min_x, sc.render.border_max_x = max(0, X0 / W_ - pad), min(1, X1 / W_ + pad)
    sc.render.border_min_y, sc.render.border_max_y = max(0, 1 - Y1 / H_ - pad), 1.0
    HF = math.radians(60); D = float(opt("--거리", "75"))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.sensor_fit = "HORIZONTAL"; cam.data.angle = HF; cam.location = (0, 0, 0); cam.rotation_euler = (math.pi / 2, 0, 0)
    TW = 2 * math.tan(HF / 2); TH = TW * H_ / W_
    def to3(px, py, y=D): return V(((px / W_ - 0.5) * TW * y, y, (0.5 - py / H_) * TH * y))       # 사진 화소 → 거리 y 의 3D 점
    def uv(p): return ((p.x / p.y) / TW + 0.5, (p.z / p.y) / TH + 0.5)                              # 3D 점 → 사진 좌표(카메라에서 보이는 자리)
    ZG = to3(0, Y1).z                                                                                 # 길 끝 땅 높이
    # 세상 빛: 저녁 푸른 하늘 + 낮게 깔린 따뜻한 빛 (새 건물만 받음 — 조각은 사진 색 그대로 발광)
    wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.20, 0.27, 0.45, 1); bg.inputs[1].default_value = float(opt("--하늘빛", "0.45"))
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun)
    sun.data.energy = float(opt("--햇빛", "0.5")); sun.data.color = (1.0, 0.72, 0.5); sun.rotation_euler = Euler((math.radians(72), 0, math.radians(-35)))
    lamp = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "AREA")); sc.collection.objects.link(lamp)
    lamp.data.energy = float(opt("--가로등빛", "1300")); lamp.data.size = 8; lamp.data.color = (1.0, 0.75, 0.45); lamp.location = to3((X0 + X1) / 2, Y1 + 10, D - 14) + V((0, 0, -2))
    lamp.rotation_euler = (to3((X0 + X1) / 2, (Y0 + Y1) / 2) - lamp.location).to_track_quat("-Z", "Y").to_euler()
    # ── 1) 옛 건물 조각
    img = bpy.data.images.load(os.path.join(OUT, "_조각그림.png")); img.alpha_mode = "STRAIGHT"
    alpha = np.array(img.pixels[:], np.float32).reshape(H_, W_, 4)[::-1, :, 3]
    mt = bpy.data.materials.new("조각"); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear(); N_ = nt.nodes.new; L_ = nt.links.new
    tx = N_("ShaderNodeTexImage"); tx.image = img; tx.interpolation = "Closest"; tx.extension = "CLIP"
    geo = N_("ShaderNodeNewGeometry"); sep = N_("ShaderNodeSeparateXYZ"); L_(geo.outputs["True Normal"], sep.inputs[0])
    # 앞면(사진 쪽)은 사진 그대로, 깨진 옆면은 어둡게 (회반죽 속살)
    mr = N_("ShaderNodeMapRange"); mr.inputs[1].default_value = -0.3; mr.inputs[2].default_value = -0.95; mr.inputs[3].default_value = 0.3; mr.inputs[4].default_value = 1.0
    sepw = N_("ShaderNodeVectorTransform"); sepw.vector_type = "NORMAL"; sepw.convert_from = "OBJECT"; sepw.convert_to = "CAMERA"
    L_(geo.outputs["True Normal"], sepw.inputs[0]); sep2 = N_("ShaderNodeSeparateXYZ"); L_(sepw.outputs[0], sep2.inputs[0])
    nz = N_("ShaderNodeMath"); nz.operation = "MULTIPLY"; nz.inputs[1].default_value = -1.0; L_(sep2.outputs[2], nz.inputs[0])   # 카메라 쪽을 볼수록 1
    mr.inputs[1].default_value = 0.2; mr.inputs[2].default_value = 0.9; L_(nz.outputs[0], mr.inputs[0])
    mul = N_("ShaderNodeMixRGB"); mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1.0; L_(tx.outputs["Color"], mul.inputs[1])
    cmb = N_("ShaderNodeCombineColor"); [L_(mr.outputs[0], cmb.inputs[i]) for i in range(3)]; L_(cmb.outputs[0], mul.inputs[2])
    em = N_("ShaderNodeEmission"); L_(mul.outputs[0], em.inputs[0]); tr = N_("ShaderNodeBsdfTransparent"); mx = N_("ShaderNodeMixShader")
    L_(tx.outputs["Alpha"], mx.inputs[0]); L_(tr.outputs[0], mx.inputs[1]); L_(em.outputs[0], mx.inputs[2]); out = N_("ShaderNodeOutputMaterial"); L_(mx.outputs[0], out.inputs[0])
    rng = np.random.default_rng(11)
    CW = float(opt("--조각", "0.6")); w3 = (to3(X1, Y1) - to3(X0, Y1)).length; h3 = to3(X0, Y0).z - ZG
    NX, NY = max(3, int(round(w3 / CW))), max(4, int(round(h3 / CW))); DEP = 0.7
    CH = []                                                                                           # (물체, 쉬는 자리, 줄 번호)
    for j in range(NY):
        for i in range(NX):
            px0, px1 = X0 + (X1 - X0) * i / NX, X0 + (X1 - X0) * (i + 1) / NX
            py1, py0 = Y1 - (Y1 - Y0) * j / NY, Y1 - (Y1 - Y0) * (j + 1) / NY
            al = alpha[int(py0):int(py1) + 1, int(px0):int(px1) + 1]
            if al.size == 0 or al.mean() < 0.03: continue                                           # 하늘뿐인 칸은 조각 없음
            p00, p11 = to3(px0, py1), to3(px1, py0); cen = (p00 + p11) / 2
            bm = bmesh.new(); s_ = 1.0
            xs, zs = (p00.x - cen.x, p11.x - cen.x), (p00.z - cen.z, p11.z - cen.z)
            vs = [bm.verts.new((x_, y_, z_)) for x_ in xs for y_ in (0.0, DEP) for z_ in zs]
            for f_ in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): bm.faces.new([vs[k_] for k_ in f_])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces); ul = bm.loops.layers.uv.new("UV")
            for fc in bm.faces:
                for lp in fc.loops: lp[ul].uv = uv(V(lp.vert.co) + cen + V((0, -lp.vert.co.y, 0)))   # 앞면 자리로 사진 투영 (옆·뒤도 같은 자리 색)
            me = bpy.data.meshes.new(f"c{j}_{i}"); bm.to_mesh(me); bm.free(); me.materials.append(mt)
            ob = bpy.data.objects.new(f"c{j}_{i}", me); sc.collection.objects.link(ob); ob.location = cen; ob.visible_shadow = False
            CH.append((ob, cen.copy(), j, rng.random(), rng.normal(size=3), rng.normal(size=3)))
    print("  조각", len(CH), "개 (", NX, "x", NY, ")")
    # ── 3) 러시아풍 새 건물 (직접 모델링)
    def pmat(name, col, rough=0.85, metal=0.0, emis=None, es=0.0):
        m_ = bpy.data.materials.new(name); m_.use_nodes = True; b_ = m_.node_tree.nodes["Principled BSDF"]
        b_.inputs["Base Color"].default_value = col + (1,); b_.inputs["Roughness"].default_value = rough; b_.inputs["Metallic"].default_value = metal
        if emis: b_.inputs["Emission Color"].default_value = emis + (1,); b_.inputs["Emission Strength"].default_value = es
        return m_
    M = {"벽": pmat("황토벽", (0.62, 0.42, 0.22)), "띠": pmat("흰띠", (0.78, 0.77, 0.74), 0.7), "받침": pmat("받침", (0.42, 0.36, 0.32)),
         "지붕": pmat("녹색지붕", (0.07, 0.24, 0.17), 0.55, 0.3), "금": pmat("금돔", (1.0, 0.70, 0.28), 0.22, 1.0, (1.0, 0.6, 0.2), 0.25),
         "파랑": pmat("파란돔", (0.08, 0.20, 0.58), 0.35, 0.2), "창": pmat("불켜진창", (0.2, 0.12, 0.05), 0.3, 0.0, (1.0, 0.62, 0.28), 1.1),
         "문": pmat("나무문", (0.16, 0.08, 0.04), 0.6), "북": pmat("흰북", (0.72, 0.70, 0.66))}
    NEW = bpy.data.objects.new("새건물", None); sc.collection.objects.link(NEW)
    def put(ob, mat):
        ob.parent = NEW; ob.data.materials.append(M[mat]); return ob
    def box(name, cx, cy, z0, sx, sy, sz, mat):
        me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.scale = (sx, sy, sz); ob.location = (cx, cy, z0 + sz / 2); return put(ob, mat)
    def lathe(name, prof, cx, cy, z0, mat, seg=40):                                                  # prof = [(반지름, 높이)] 를 돌려 만든 몸 (돔·북)
        me = bpy.data.meshes.new(name); bm = bmesh.new(); rings = []
        for r_, z_ in prof:
            rings.append([bm.verts.new((r_ * math.cos(2 * math.pi * k / seg), r_ * math.sin(2 * math.pi * k / seg), z_)) for k in range(seg)])
        for r0, r1 in zip(rings[:-1], rings[1:]):
            for k in range(seg): bm.faces.new((r0[k], r0[(k + 1) % seg], r1[(k + 1) % seg], r1[k]))
        bm.faces.new(list(reversed(rings[0]))); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.location = (cx, cy, z0); return put(ob, mat)
    def onion(name, R, Hh, cx, cy, z0, mat):
        prof = [(0.78, 0.0), (0.93, 0.08), (1.0, 0.2), (0.97, 0.33), (0.85, 0.46), (0.62, 0.6), (0.38, 0.73), (0.18, 0.86), (0.07, 0.95), (0.02, 1.0)]
        return lathe(name, [(R * r_, Hh * z_) for r_, z_ in prof], cx, cy, z0, mat)
    def cyl(name, r, hh, cx, cy, z0, mat): return lathe(name, [(r, 0.0), (r, hh), (0.001, hh)], cx, cy, z0, mat, 32)
    BW = min(w3 * 0.94, 9.0); BD = 7.0; BH = min(11.0, h3 * 0.52); cy0 = BD / 2                       # 몸통: 무너진 건물 폭에 맞춤
    box("받침", 0, cy0, 0, BW + 0.3, BD + 0.3, 0.8, "받침"); box("몸통", 0, cy0, 0.8, BW, BD, BH - 0.8, "벽")
    box("처마", 0, cy0, BH, BW + 0.5, BD + 0.5, 0.45, "띠"); box("허리띠", 0, cy0, BH * 0.5, BW + 0.12, BD + 0.12, 0.25, "띠")
    for d_ in (-1, 1): box(f"모서리기둥{d_}", d_ * (BW / 2 - 0.2), -0.05, 0.8, 0.5, 0.3, BH - 0.8, "띠")
    rf = lathe("지붕", [(math.hypot(BW, BD) / 2 + 0.3, 0.0), (0.9, 2.0), (0.001, 2.05)], 0, cy0, BH + 0.45, "지붕", 4); rf.rotation_euler = (0, 0, math.pi / 4)
    rf.scale = (BW / math.hypot(BW, BD) * 1.42, BD / math.hypot(BW, BD) * 1.42, 1)
    zr = BH + 0.45 + 1.2; DR = min(1.6, BW * 0.2)
    cyl("큰북", DR, 3.0, 0, cy0, zr, "북"); box("큰북띠", 0, cy0, zr + 2.7, DR * 2.15, DR * 2.15, 0.25, "띠")
    onion("큰돔", DR * 1.25, DR * 2.3, 0, cy0, zr + 2.95, "금"); cyl("첨탑", 0.07, 1.3, 0, cy0, zr + 2.95 + DR * 2.3 - 0.05, "금")
    zc = zr + 2.95 + DR * 2.3 + 0.75; box("십자가로", 0, cy0, zc, 0.75, 0.06, 0.06, "금"); box("십자가로2", 0, cy0, zc - 0.35, 0.5, 0.06, 0.06, "금")
    for sx_ in (-1, 1):                                                                              # 앞 두 모서리의 작은 파란 돔
        cxs = sx_ * (BW / 2 - 0.7); cyl(f"작은북{sx_}", 0.5, 1.4, cxs, 0.7, BH + 0.45, "벽"); onion(f"작은돔{sx_}", 0.66, 1.4, cxs, 0.7, BH + 1.85, "파랑")
        cyl(f"작은첨탑{sx_}", 0.04, 0.6, cxs, 0.7, BH + 3.2, "금")
    for row, z_ in ((0, 1.6), (1, BH * 0.5 + 0.7)):                                                   # 아치 창 (흰 테두리 + 불 켜진 유리 + 반원 머리)
        for k_ in range(3):
            if row == 0 and k_ == 1: continue
            wx = (k_ - 1) * BW * 0.3; ww, wh = 0.95, 2.1
            box(f"창테{row}{k_}", wx, -0.04, z_ - 0.15, ww + 0.36, 0.14, wh + 0.3, "띠"); box(f"창{row}{k_}", wx, -0.1, z_, ww, 0.12, wh, "창")
            box(f"창머리{row}{k_}", wx, -0.08, z_ + wh + 0.15, ww + 0.6, 0.2, 0.22, "띠")
            for d_ in (-1, 1): box(f"창기둥{row}{k_}{d_}", wx + d_ * (ww / 2 + 0.28), -0.08, z_ - 0.15, 0.16, 0.2, wh + 0.5, "띠")
    box("문테", 0, -0.04, 0.8, 1.9, 0.14, 2.9, "띠"); box("문", 0, -0.1, 0.8, 1.5, 0.12, 2.6, "문")
    XC = (to3(X0, Y1).x + to3(X1, Y1).x) / 2; NEWH = zc + 0.1
    NEW.location = (XC, D + 0.5, ZG - NEWH - 1.0)
    # ── 장면마다
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    F0, F1 = int(opt("--시작장", "0")), int(opt("--끝장", str(NF)))
    for fi in range(F0, F1):
        t = fi / FPS
        for ob, rest, j, rr, rv, rw in CH:
            t0 = TC + 0.75 * (j / NY) + 0.45 * rr                                                     # 아래 줄부터, 덩이마다 흩어져서
            dt = t - t0
            if dt < -0.35: ob.location = rest; ob.rotation_euler = (0, 0, 0); ob.hide_render = False; continue
            if dt < 0:                                                                                # 떨어지기 직전 흔들림
                k_ = (dt + 0.35) / 0.35; ob.location = rest + V((0.04 * math.sin(t * 61 + rr * 9), 0, 0.03 * math.sin(t * 47 + rr * 5))) * k_; continue
            ob.location = rest + V((0.6 * rv[0] * dt, -abs(rv[1]) * 1.2 * dt, -4.9 * dt * dt))       # 중력, 살짝 앞(길 쪽)으로 쏟아짐
            ob.rotation_euler = (rw[0] * 2.2 * dt, rw[1] * 1.5 * dt, rw[2] * 2.2 * dt)
            ob.hide_render = ob.location.z < ZG - 6
        u = (t - TR) / float(opt("--솟는초", "2.4"))                                                  # 솟아남: 처음 빠르게, 끝에 2% 넘쳤다 내려앉음
        lift = (1 - (1 - min(max(u, 0), 1)) ** 3) * (NEWH + 1.0) + math.sin(math.pi * min(max((u - 0.8) / 0.2, 0), 1)) * 0.25
        shake = 0.05 * math.sin(t * 53) * (1 if 0 < u < 1 else 0)
        NEW.location = (XC + shake, D + 0.5, ZG - NEWH - 1.0 + lift)
        sc.render.filepath = os.path.join(OUT, f"b{fi:04d}.png"); bpy.ops.render.render(write_still=True)
        print(f"  장 {fi}/{NF}", flush=True)
    json.dump({"NF": NF, "FPS": FPS, "W": RW, "H": RH, "TC": TC, "TR": TR}, open(os.path.join(OUT, "_정보.json"), "w"))
else:
    import cv2
    info = json.load(open(os.path.join(OUT, "_정보.json"))); RW, RH, NF = info["W"], info["H"], info["NF"]
    P = cv2.resize(cv2.imread(PHOTO), (RW, RH), interpolation=cv2.INTER_LANCZOS4).astype(np.float32); h0, w0 = cv2.imread(PHOTO).shape[:2]; s_ = RW / w0
    bulb = cv2.resize(cv2.imread(os.path.join(OUT, "_전구.png"), 0), (RW, RH)).astype(np.float32) / 255
    x0, y0, x1, y1 = int(X0 * s_), 0, int(X1 * s_), int(Y1 * s_)
    sky = cv2.resize(cv2.imread(os.path.join(OUT, "_하늘.png"), 0), (RW, RH)).astype(np.float32) / 255
    hole = np.zeros((RH, RW), np.float32); hole[y0:y1, x0:x1] = 1
    lumP = P.mean(axis=2) / 255; bsoft = np.clip((lumP - 0.55) / 0.3, 0, 1) * (cv2.GaussianBlur(bulb, (0, 0), 1.0) > 0.3)   # 전구: 밝은 심지만 부드럽게
    above = np.zeros((RH, RW), np.float32); above[: int(Y0 * s_ + 4)] = 1; wire = above * (1 - sky)                    # 옛 건물 꼭대기보다 위의 하늘 아닌 것 = 앞에 걸린 가로등 팔·전선
    hole = cv2.GaussianBlur(hole * (1 - wire), (0, 0), 1.0)
    front = np.clip(1 - hole + np.maximum(bsoft, 0) * hole, 0, 1)[..., None]                          # 앞 사진: 구멍 칸만 뚫고 전구·가로등 팔은 남김
    # 하늘 바탕: 그 칸 위쪽 하늘 색을 아래로 이어 내리며 수평선 쪽은 옅은 저녁 안개 색
    skyrow = P[int(Y0 * s_ * 0.3):int(Y0 * s_ * 0.8), x0:x1].mean(axis=0)
    yy = np.arange(RH, dtype=np.float32)[:, None, None]; g_ = np.clip((yy - Y0 * s_) / max(1, (y1 - Y0 * s_)), 0, 1)
    back = skyrow[None] * (1 - 0.35 * g_) + np.array([150, 135, 125], np.float32) * 0.35 * g_
    BACK = P.copy(); col = BACK[:, x0 - 12:x1 + 12]; skc = sky[:, x0 - 12:x1 + 12]                   # 옛 건물 자리: 칸마다 위의 마지막 하늘 색을 아래로 이어 내림
    last = col[0].copy()
    for y_ in range(RH):
        m_ = skc[y_] > 0.5; last[m_] = col[y_][m_]
        if y_ < y1: col[y_][~m_] = last[~m_]
    col[:y1] = cv2.GaussianBlur(col[:y1], (0, 0), sigmaX=6, sigmaY=2) * (1 - skc[:y1, :, None]) + col[:y1] * skc[:y1, :, None]
    g2 = np.clip((np.arange(RH, dtype=np.float32) - Y0 * s_) / max(1, y1 - Y0 * s_), 0, 1)[:, None, None]
    col[:y1] = col[:y1] * (1 - 0.12 * g2[:y1] * (1 - skc[:y1, :, None]))                               # 아래로 갈수록 살짝 어둡게(먼 저녁 안개)
    BACK[:, x0:x1] = col[:, 12:-12]
    rng = np.random.default_rng(4)
    def field(scale, big=1.8):
        gh, gw = max(2, int(RH * big / scale)), max(2, int(RW * big / scale))
        return cv2.resize(rng.random((gh, gw)).astype(np.float32), (int(RW * big), int(RH * big)), interpolation=cv2.INTER_CUBIC)
    OCT = [(field(s), s, g) for s, g in ((90, 0.5), (40, 0.3), (18, 0.15), (8, 0.07))]
    def fbm(t):
        acc = np.zeros((RH, RW), np.float32)
        for f_, sc_, g_ in OCT:
            dx = int((t * 6 * (90 / sc_) ** 0.4) % (f_.shape[1] - RW)); dy = int((t * 14) % (f_.shape[0] - RH)); acc += f_[f_.shape[0] - RH - dy:f_.shape[0] - dy, dx:dx + RW] * g_
        return (acc - 0.5) / 0.6 + 0.5
    TC, TR = info["TC"], info["TR"]; xx = np.arange(RW, dtype=np.float32)[None, :]; cxh = (x0 + x1) / 2; wh = (x1 - x0)
    outd = os.path.join(OUT, "합성"); os.makedirs(outd, exist_ok=True)
    for k in range(NF):
        t = k / FPS; fr = BACK.copy()
        bp = os.path.join(OUT, f"b{k:04d}.png")
        if os.path.exists(bp):
            b_ = cv2.imread(bp, cv2.IMREAD_UNCHANGED).astype(np.float32); al = b_[..., 3:4] / 255; fr = fr * (1 - al) + b_[..., :3] * al
        # 먼지: 무너지기 시작하면 땅에서 피어올라, 새 건물이 다 솟고 나서 가라앉음 (구멍 칸 안 — 앞 건물 뒤)
        dd = ease((t - TC - 0.2) / 1.0) * (1 - ease((t - TR - 2.0) / 1.6))
        if dd > 0:
            fz = fbm(t); top_ = y1 - (0.25 + 0.45 * dd) * (y1 - Y0 * s_)
            vert = np.clip((yy[..., 0] - top_) / (y1 - top_ + 1e-3), 0, 1) ** 0.7
            horiz = np.exp(-((xx - cxh) / (wh * 0.75)) ** 2)
            da = np.clip(dd * vert * horiz * (0.55 + 1.1 * (fz - 0.5)) * 1.7, 0, 0.93)
            dc = np.array([150, 158, 168], np.float32) * (0.75 + 0.5 * fz[..., None])
            fr = fr * (1 - da[..., None]) + dc * da[..., None]
        fr = fr * (1 - front) + P * front
        cv2.imwrite(os.path.join(outd, f"m{k:04d}.png"), np.clip(fr, 0, 255).astype(np.uint8))
    print("합성", NF)
    if "--mp4" in a:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(outd, "m%04d.png"), "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "17", opt("--mp4", "")], check=True)
        print("영상", opt("--mp4", ""))
