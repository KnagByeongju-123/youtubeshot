"""사진 입체 무대 안에서 길 끝 건물이 무너지고 러시아풍 새 건물이 솟아남 (사용자 2026-12-04 '촬영기법은 다이나믹하게 / 오르빗도 가능하면')
  건물전환.py(카메라 고정 + 2D 합성)를 무대(사진무대.py) 안 3D 로 옮긴 것 → 카메라가 움직이고 돌아도(오르빗) 건물이 제자리에 있음
  · 사진 카메라 자리에 뿌리(빈 물체)를 두고, 건물전환.py 와 같은 '이름 공간'(카메라 원점·+Y 를 봄·거리 75)에 조각·새 건물·먼지를 만든 뒤
    뿌리를 k = (실제 거리 / 75) 배로 줄임 → 사진 카메라에서 보면 똑같이 겹치고, 실제로는 --건물거리 m(기본 16.5, 전구 줄 13~14m 뒤·뒤판 28m 앞)에 있음
  · 무대 사진(부조)은 옛 건물 자리(그 칸의 하늘 아닌 곳, 전구·가로등 팔 빼고)를 투명하게 뚫고, 뒤판에는 그 자리를 하늘로 메운 그림 → 조각이 떨어지면 하늘이 보임
  · 새 건물 빛(해 셋)은 새 건물만 받음(빛 연결) — 연주자 렘브란트 빛은 그대로
  · 땅 줄 아래는 보이지 않게(재질이 뿌리 좌표로 땅 아래면 투명) — 앞 길 사진이 가리기도 함
불러 쓰기: 사진무대.py --건물전환 (--건물자리 311,120,402,380 --건물무너짐 24.55 --건물솟음 26.15 --건물거리 16.5)
  음악에 맞춤: --코드표 <곡_코드.json> --건물마디 18 [--솟음마디 1.2] → 그 마디 첫 박에 무너지고 1.2마디 뒤 솟음 (초 대신 마디)
준비(OpenCV, .supertonic_venv): python 실사3D/건물전환무대.py --준비 <사진> <폴더> <x0,y0,x1,y1>
"""
import sys, os, math
import numpy as np

D = 75.0                                                                      # 이름 공간의 거리 (건물전환.py 와 같음)


def _prep(photo, out, box):
    import cv2
    os.makedirs(out, exist_ok=True)
    X0, Y0, X1, Y1 = (float(v) for v in box.split(","))
    P = cv2.imread(photo); h, w = P.shape[:2]; f = P.astype(np.float32) / 255
    B, G, R = f[..., 0], f[..., 1], f[..., 2]; lum = 0.11 * B + 0.59 * G + 0.3 * R
    yy, xx = np.mgrid[0:h, 0:w]
    bulb = ((lum > 0.62) & (R > B)).astype(np.uint8); bulb = cv2.dilate(bulb, np.ones((3, 3), np.uint8))
    tex = cv2.GaussianBlur(np.abs(cv2.Laplacian(lum, cv2.CV_32F)), (0, 0), 1.5)
    sky = ((B - R > 0.08) & (B > G) & (tex < 0.05) & (bulb == 0)).astype(np.uint8)
    n_, lab = cv2.connectedComponents(sky); keep = np.zeros_like(sky)
    for i in range(1, n_):
        m_ = lab == i
        if yy[m_].min() < 5: keep[m_] = 1
    sky = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(np.float32)
    clean = cv2.inpaint(P, bulb * 255, 3, cv2.INPAINT_TELEA)                  # 조각 그림: 전구를 지움 (전구는 무대 사진에 남아 앞에 떠 있음)
    cv2.imwrite(os.path.join(out, "_조각그림.png"), np.dstack([clean, ((1 - sky) * 255).astype(np.uint8)]))
    x0, x1, y1 = int(X0), int(X1), int(Y1)
    bsoft = np.clip((lum - 0.55) / 0.3, 0, 1) * (cv2.GaussianBlur(bulb.astype(np.float32), (0, 0), 1.0) > 0.3)
    wire = np.zeros((h, w), np.float32); wire[: int(Y0 + 4)] = 1; wire *= (1 - sky)                  # 옛 건물 꼭대기보다 위의 하늘 아닌 것 = 가로등 팔·전선
    hole = np.zeros((h, w), np.float32); hole[:y1, x0:x1] = 1; hole = cv2.GaussianBlur(hole * (1 - wire), (0, 0), 0.7)
    alpha = np.clip(1 - hole + bsoft * hole, 0, 1)
    cv2.imwrite(os.path.join(out, "_무대그림.png"), np.dstack([P, (alpha * 255).astype(np.uint8)]))
    BACK = P.astype(np.float32).copy(); col = BACK[:, x0 - 12:x1 + 12]; skc = sky[:, x0 - 12:x1 + 12]    # 뒤판: 칸마다 위의 마지막 하늘 색을 아래로 이어 내림
    last = col[0].copy()
    for y_ in range(h):
        m_ = skc[y_] > 0.5; last[m_] = col[y_][m_]
        if y_ < y1: col[y_][~m_] = last[~m_]
    col[:y1] = cv2.GaussianBlur(col[:y1], (0, 0), sigmaX=6, sigmaY=2) * (1 - skc[:y1, :, None]) + col[:y1] * skc[:y1, :, None]
    g2 = np.clip((np.arange(h, dtype=np.float32) - Y0) / max(1, y1 - Y0), 0, 1)[:, None, None]
    col[:y1] = col[:y1] * (1 - 0.12 * g2[:y1] * (1 - skc[:y1, :, None]))
    BACK[:, x0:x1] = col[:, 12:-12]
    cv2.imwrite(os.path.join(out, "_뒤판그림.png"), np.clip(BACK, 0, 255).astype(np.uint8))


def prepare(photo, opt, here):
    """무대 사진 옆 <이름>_건물전환/ 에 조각·무대·뒤판 그림 (없으면 만듦)"""
    import subprocess
    out = os.path.splitext(os.path.abspath(photo))[0] + "_건물전환"; box = opt("--건물자리", "311,120,402,380")
    tag = os.path.join(out, "_자리.txt")
    if not (os.path.exists(tag) and open(tag).read().strip() == box and os.path.exists(os.path.join(out, "_뒤판그림.png"))):
        print("  건물 전환: 사진 준비 (조각·무대·뒤판 그림) ...")
        subprocess.check_call([os.path.join(os.path.dirname(here), ".supertonic_venv", "bin", "python"), os.path.join(here, "건물전환무대.py"), "--준비", os.path.abspath(photo), out, box])
        open(tag, "w").write(box)
    return out


def build(sc, opt, P0, PITCH, fw, fh, W_, H_, folder):
    import bpy, bmesh
    from mathutils import Vector as V, Euler
    X0, Y0, X1, Y1 = (float(v) for v in opt("--건물자리", "311,120,402,380").split(","))
    TC, TR = float(opt("--건물무너짐", "24.55")), float(opt("--건물솟음", "26.15")); RISE = float(opt("--솟는초", "2.4"))
    if opt("--건물마디", "") and opt("--코드표", ""):                            # 음악에 맞춤: 코드표의 N번째 마디(0부터) 첫 박에 무너지기 시작, --솟음마디(기본 1.2) 마디 뒤에 솟음
        import json
        _cd = json.load(open(opt("--코드표", ""), encoding="utf-8"))["코드"]; _bm = int(opt("--건물마디", "18"))
        _bar = (_cd[1]["시작초"] - _cd[0]["시작초"]) if len(_cd) > 1 else 2.0
        TC = _cd[min(_bm, len(_cd) - 1)]["시작초"]; TR = TC + float(opt("--솟음마디", "1.2")) * _bar
        print(f"  건물 전환: 음악 {_bm}번째 마디 {TC:.2f}초에 무너짐 → {TR:.2f}초에 솟음")
    DR_ = float(opt("--건물거리", "16.5")); k = DR_ / D
    TW, TH = 2 * fw, 2 * fh
    def to3(px, py, y=D): return V(((px / W_ - 0.5) * TW * y, y, (0.5 - py / H_) * TH * y))
    def uv(p): return ((p.x / p.y) / TW + 0.5, (p.z / p.y) / TH + 0.5)
    ZG = to3(0, Y1).z
    ROOT = bpy.data.objects.new("건물전환뿌리", None); sc.collection.objects.link(ROOT)
    ROOT.location = P0; ROOT.rotation_euler = (PITCH, 0, 0); ROOT.scale = (k, k, k)
    def link(ob):
        sc.collection.objects.link(ob); ob.parent = ROOT; return ob
    def clip(nt, shader_out, out_sock):
        """뿌리 좌표로 땅 줄(ZG) 아래면 투명"""
        tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = ROOT; sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sp.inputs[0])
        lt = nt.nodes.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = ZG; nt.links.new(sp.outputs[2], lt.inputs[0])
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(lt.outputs[0], mx.inputs[0])
        nt.links.new(shader_out, mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out_sock)
    # ── 1) 옛 건물 조각 (사진을 카메라 자리에서 투영, 앞면은 사진 그대로·깨진 옆면은 어둡게)
    img = bpy.data.images.load(os.path.join(folder, "_조각그림.png")); img.alpha_mode = "STRAIGHT"
    Hh, Ww = img.size[1], img.size[0]
    alpha = np.array(img.pixels[:], np.float32).reshape(Hh, Ww, 4)[::-1, :, 3]
    sx_, sy_ = Ww / W_, Hh / H_
    mt = bpy.data.materials.new("건물조각"); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear(); N_ = nt.nodes.new; L_ = nt.links.new
    tx = N_("ShaderNodeTexImage"); tx.image = img; tx.interpolation = "Closest"; tx.extension = "CLIP"
    geo = N_("ShaderNodeNewGeometry"); vt = N_("ShaderNodeVectorTransform"); vt.vector_type = "NORMAL"; vt.convert_from = "WORLD"; vt.convert_to = "CAMERA"
    L_(geo.outputs["True Normal"], vt.inputs[0]); sp2 = N_("ShaderNodeSeparateXYZ"); L_(vt.outputs[0], sp2.inputs[0])
    nz = N_("ShaderNodeMath"); nz.operation = "MULTIPLY"; nz.inputs[1].default_value = -1.0; L_(sp2.outputs[2], nz.inputs[0])
    mr = N_("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.2; mr.inputs[2].default_value = 0.9; mr.inputs[3].default_value = 0.3; mr.inputs[4].default_value = 1.0; L_(nz.outputs[0], mr.inputs[0])
    mul = N_("ShaderNodeMixRGB"); mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1.0; L_(tx.outputs["Color"], mul.inputs[1])
    cmb = N_("ShaderNodeCombineColor"); [L_(mr.outputs[0], cmb.inputs[i]) for i in range(3)]; L_(cmb.outputs[0], mul.inputs[2])
    em = N_("ShaderNodeEmission"); em.inputs["Strength"].default_value = float(opt("--사진밝기", "1.0")); L_(mul.outputs[0], em.inputs[0])
    tr = N_("ShaderNodeBsdfTransparent"); mx = N_("ShaderNodeMixShader"); L_(tx.outputs["Alpha"], mx.inputs[0]); L_(tr.outputs[0], mx.inputs[1]); L_(em.outputs[0], mx.inputs[2])
    out = N_("ShaderNodeOutputMaterial"); clip(nt, mx.outputs[0], out.inputs[0])
    rng = np.random.default_rng(11)
    CW = float(opt("--조각", "0.6")); w3 = (to3(X1, Y1) - to3(X0, Y1)).length; h3 = to3(X0, Y0).z - ZG
    NX, NY = max(3, int(round(w3 / CW))), max(4, int(round(h3 / CW))); DEP = 0.7
    CH = []
    for j in range(NY):
        for i in range(NX):
            px0, px1 = X0 + (X1 - X0) * i / NX, X0 + (X1 - X0) * (i + 1) / NX
            py1, py0 = Y1 - (Y1 - Y0) * j / NY, Y1 - (Y1 - Y0) * (j + 1) / NY
            al = alpha[int(py0 * sy_):int(py1 * sy_) + 1, int(px0 * sx_):int(px1 * sx_) + 1]
            if al.size == 0 or al.mean() < 0.03: continue
            p00, p11 = to3(px0, py1), to3(px1, py0); cen = (p00 + p11) / 2
            bm = bmesh.new(); xs, zs = (p00.x - cen.x, p11.x - cen.x), (p00.z - cen.z, p11.z - cen.z)
            vs = [bm.verts.new((x_, y_, z_)) for x_ in xs for y_ in (0.0, DEP) for z_ in zs]
            for f_ in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): bm.faces.new([vs[q] for q in f_])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces); ul = bm.loops.layers.uv.new("UV")
            for fc in bm.faces:
                for lp in fc.loops: lp[ul].uv = uv(V(lp.vert.co) + cen + V((0, -lp.vert.co.y, 0)))
            me = bpy.data.meshes.new(f"건물조각{j}_{i}"); bm.to_mesh(me); bm.free(); me.materials.append(mt)
            ob = link(bpy.data.objects.new(f"건물조각{j}_{i}", me)); ob.location = cen; ob.visible_shadow = False
            CH.append((ob, cen.copy(), j, rng.random(), rng.normal(size=3), rng.normal(size=3)))
    print(f"  건물 전환: 조각 {len(CH)}개 ({NX}x{NY}), 실제 거리 {DR_}m (배율 {k:.3f})")
    # ── 2) 러시아풍 새 건물 (건물전환.py 와 같은 모양)
    NEWC = bpy.data.collections.new("건물전환_새건물")
    def pmat(name, col, rough=0.85, metal=0.0, emis=None, es=0.0):
        m_ = bpy.data.materials.new(name); m_.use_nodes = True; nt_ = m_.node_tree; b_ = nt_.nodes["Principled BSDF"]
        b_.inputs["Base Color"].default_value = col + (1,); b_.inputs["Roughness"].default_value = rough; b_.inputs["Metallic"].default_value = metal
        if emis: b_.inputs["Emission Color"].default_value = emis + (1,); b_.inputs["Emission Strength"].default_value = es
        o_ = nt_.nodes["Material Output"]; clip(nt_, b_.outputs[0], o_.inputs["Surface"]); return m_
    M = {"벽": pmat("황토벽", (0.62, 0.42, 0.22)), "띠": pmat("흰띠", (0.78, 0.77, 0.74), 0.7), "받침": pmat("받침", (0.42, 0.36, 0.32)),
         "지붕": pmat("녹색지붕", (0.07, 0.24, 0.17), 0.55, 0.3), "금": pmat("금돔", (1.0, 0.70, 0.28), 0.22, 1.0, (1.0, 0.6, 0.2), 0.25),
         "파랑": pmat("파란돔", (0.08, 0.20, 0.58), 0.35, 0.2), "창": pmat("불켜진창", (0.2, 0.12, 0.05), 0.3, 0.0, (1.0, 0.62, 0.28), 1.1),
         "문": pmat("나무문", (0.16, 0.08, 0.04), 0.6), "북": pmat("흰북", (0.72, 0.70, 0.66))}
    NEW = link(bpy.data.objects.new("새건물", None))
    def put(ob, mat):
        sc.collection.objects.link(ob); NEWC.objects.link(ob); ob.parent = NEW; ob.data.materials.append(M[mat]); return ob
    def box(name, cx, cy, z0, sx, sy, sz, mat):
        me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(name, me); ob.scale = (sx, sy, sz); ob.location = (cx, cy, z0 + sz / 2); return put(ob, mat)
    def lathe(name, prof, cx, cy, z0, mat, seg=40):
        me = bpy.data.meshes.new(name); bm = bmesh.new(); rings = []
        for r_, z_ in prof: rings.append([bm.verts.new((r_ * math.cos(2 * math.pi * q / seg), r_ * math.sin(2 * math.pi * q / seg), z_)) for q in range(seg)])
        for r0, r1 in zip(rings[:-1], rings[1:]):
            for q in range(seg): bm.faces.new((r0[q], r0[(q + 1) % seg], r1[(q + 1) % seg], r1[q]))
        bm.faces.new(list(reversed(rings[0]))); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        ob = bpy.data.objects.new(name, me); ob.location = (cx, cy, z0); return put(ob, mat)
    def onion(name, R, Hh_, cx, cy, z0, mat):
        prof = [(0.78, 0.0), (0.93, 0.08), (1.0, 0.2), (0.97, 0.33), (0.85, 0.46), (0.62, 0.6), (0.38, 0.73), (0.18, 0.86), (0.07, 0.95), (0.02, 1.0)]
        return lathe(name, [(R * r_, Hh_ * z_) for r_, z_ in prof], cx, cy, z0, mat)
    def cyl(name, r, hh, cx, cy, z0, mat): return lathe(name, [(r, 0.0), (r, hh), (0.001, hh)], cx, cy, z0, mat, 32)
    BW = min(w3 * 0.94, 9.0); BD = 7.0; BH = min(11.0, h3 * 0.52); cy0 = BD / 2
    box("받침", 0, cy0, 0, BW + 0.3, BD + 0.3, 0.8, "받침"); box("몸통", 0, cy0, 0.8, BW, BD, BH - 0.8, "벽")
    box("처마", 0, cy0, BH, BW + 0.5, BD + 0.5, 0.45, "띠"); box("허리띠", 0, cy0, BH * 0.5, BW + 0.12, BD + 0.12, 0.25, "띠")
    for d_ in (-1, 1): box(f"모서리기둥{d_}", d_ * (BW / 2 - 0.2), -0.05, 0.8, 0.5, 0.3, BH - 0.8, "띠")
    rf = lathe("지붕", [(math.hypot(BW, BD) / 2 + 0.3, 0.0), (0.9, 2.0), (0.001, 2.05)], 0, cy0, BH + 0.45, "지붕", 4); rf.rotation_euler = (0, 0, math.pi / 4)
    rf.scale = (BW / math.hypot(BW, BD) * 1.42, BD / math.hypot(BW, BD) * 1.42, 1)
    zr = BH + 0.45 + 1.2; DRm = min(1.6, BW * 0.2)
    cyl("큰북", DRm, 3.0, 0, cy0, zr, "북"); box("큰북띠", 0, cy0, zr + 2.7, DRm * 2.15, DRm * 2.15, 0.25, "띠")
    onion("큰돔", DRm * 1.25, DRm * 2.3, 0, cy0, zr + 2.95, "금"); cyl("첨탑", 0.07, 1.3, 0, cy0, zr + 2.95 + DRm * 2.3 - 0.05, "금")
    zc = zr + 2.95 + DRm * 2.3 + 0.75; box("십자가로", 0, cy0, zc, 0.75, 0.06, 0.06, "금"); box("십자가로2", 0, cy0, zc - 0.35, 0.5, 0.06, 0.06, "금")
    for s_ in (-1, 1):
        cxs = s_ * (BW / 2 - 0.7); cyl(f"작은북{s_}", 0.5, 1.4, cxs, 0.7, BH + 0.45, "벽"); onion(f"작은돔{s_}", 0.66, 1.4, cxs, 0.7, BH + 1.85, "파랑")
        cyl(f"작은첨탑{s_}", 0.04, 0.6, cxs, 0.7, BH + 3.2, "금")
    for row, z_ in ((0, 1.6), (1, BH * 0.5 + 0.7)):
        for q in range(3):
            if row == 0 and q == 1: continue
            wx = (q - 1) * BW * 0.3; ww, wh = 0.95, 2.1
            box(f"창테{row}{q}", wx, -0.04, z_ - 0.15, ww + 0.36, 0.14, wh + 0.3, "띠"); box(f"창{row}{q}", wx, -0.1, z_, ww, 0.12, wh, "창")
            box(f"창머리{row}{q}", wx, -0.08, z_ + wh + 0.15, ww + 0.6, 0.2, 0.22, "띠")
            for d_ in (-1, 1): box(f"창기둥{row}{q}{d_}", wx + d_ * (ww / 2 + 0.28), -0.08, z_ - 0.15, 0.16, 0.2, wh + 0.5, "띠")
    box("문테", 0, -0.04, 0.8, 1.9, 0.14, 2.9, "띠"); box("문", 0, -0.1, 0.8, 1.5, 0.12, 2.6, "문")
    XC = (to3(X0, Y1).x + to3(X1, Y1).x) / 2; NEWH = zc + 0.1
    for o_ in NEWC.objects: o_.visible_shadow = True
    # 빛: 새 건물만 받음 (해 셋 — 따뜻한 저녁 해·푸른 하늘빛·길에서 올라오는 가로등 빛)
    for nm, en, col, rot in (("건물전환해", float(opt("--건물햇빛", "1.2")), (1.0, 0.72, 0.5), (72, 0, -35)),
                             ("건물전환하늘", float(opt("--건물하늘빛", "0.38")), (0.45, 0.6, 1.0), (20, 0, 8)),
                             ("건물전환가로등", float(opt("--건물가로등빛", "0.7")), (1.0, 0.7, 0.42), (-62, 0, 0))):
        L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "SUN")); L.data.energy = en; L.data.color = col; L.data.angle = math.radians(8)
        L.rotation_euler = Euler(tuple(math.radians(v) for v in rot)); link(L); L.light_linking.receiver_collection = NEWC
    # ── 3) 먼지 (두 장, 앞뒤로 겹쳐 입체감) — 무너지기 시작하면 땅에서 피어올라, 새 건물이 다 솟은 뒤 가라앉음
    DUST = []
    for q, (dy, ph) in enumerate(((-3.0, 0.0), (-7.0, 3.7))):
        pw, phh = w3 * 1.7, h3 * 1.0; yd = D + dy; sc_ = yd / D
        me = bpy.data.meshes.new(f"건물먼지{q}"); me.from_pydata([(-pw / 2, 0, 0), (pw / 2, 0, 0), (pw / 2, 0, phh), (-pw / 2, 0, phh)], [], [(0, 1, 2, 3)]); me.update()
        ul = me.uv_layers.new(name="UV")
        for li, (u_, v_) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): ul.data[li].uv = (u_, v_)
        ob = link(bpy.data.objects.new(f"건물먼지{q}", me)); ob.location = (XC * sc_, yd, ZG * sc_); ob.scale = (sc_, 1, sc_); ob.visible_shadow = False
        md = bpy.data.materials.new(f"건물먼지{q}"); md.use_nodes = True; nt = md.node_tree; nt.nodes.clear(); N_ = nt.nodes.new; L_ = nt.links.new
        def M_(op, x, y=None):
            n = N_("ShaderNodeMath"); n.operation = op
            for s_, v in ((0, x), (1, y)):
                if v is None: continue
                if isinstance(v, (int, float)): n.inputs[s_].default_value = v
                else: L_(v, n.inputs[s_])
            return n.outputs[0]
        tc = N_("ShaderNodeTexCoord"); sp = N_("ShaderNodeSeparateXYZ"); L_(tc.outputs["UV"], sp.inputs[0])
        vdd = N_("ShaderNodeValue"); vdd.name = "dd"; vt_ = N_("ShaderNodeValue"); vt_.name = "t"
        ns = N_("ShaderNodeTexNoise"); ns.noise_dimensions = "4D"; ns.inputs["Scale"].default_value = 3.2; ns.inputs["Detail"].default_value = 6.0; ns.inputs["Roughness"].default_value = 0.55
        mp = N_("ShaderNodeMapping"); L_(tc.outputs["UV"], mp.inputs[0]); mp.inputs["Scale"].default_value = (pw / phh, 1, 1)
        cb = N_("ShaderNodeCombineXYZ"); L_(M_("MULTIPLY", vt_.outputs[0], 0.08), cb.inputs[0]); L_(M_("MULTIPLY", vt_.outputs[0], -0.22), cb.inputs[1]); L_(cb.outputs[0], mp.inputs["Location"])
        L_(mp.outputs[0], ns.inputs["Vector"]); L_(M_("ADD", M_("MULTIPLY", vt_.outputs[0], 0.25), ph), ns.inputs["W"])
        hmax = M_("ADD", M_("MULTIPLY", vdd.outputs[0], 0.45), 0.25)                                   # 먼지 높이 (건물 높이의 25% → 70%)
        vert = M_("POWER", M_("MAXIMUM", M_("DIVIDE", M_("SUBTRACT", hmax, sp.outputs[1]), hmax), 0.0), 0.7)
        dx = M_("DIVIDE", M_("SUBTRACT", sp.outputs[0], 0.5), 0.27); horiz = M_("EXPONENT", M_("MULTIPLY", M_("MULTIPLY", dx, dx), -1.0))   # 옛 건물 폭(판의 1/1.7) 안에 몰림, 판 가장자리는 0
        nn = M_("MINIMUM", M_("MAXIMUM", M_("DIVIDE", M_("SUBTRACT", ns.outputs["Fac"], 0.38), 0.28), 0.0), 1.0)               # 뭉게뭉게 덩이 (사이사이 비침)
        al = M_("MINIMUM", M_("MULTIPLY", M_("MULTIPLY", M_("MULTIPLY", vdd.outputs[0], vert), horiz), nn), 0.62 if q == 0 else 0.45)
        rgb = N_("ShaderNodeCombineColor"); br = M_("ADD", M_("MULTIPLY", ns.outputs["Fac"], 0.6), 0.55)                   # 저녁빛 속 잿빛 먼지 (하얗게 뜨지 않게)
        for c_, base in enumerate((120, 112, 108)): L_(M_("MULTIPLY", br, base / 255.0), rgb.inputs[c_])
        em = N_("ShaderNodeEmission"); L_(rgb.outputs[0], em.inputs[0]); em.inputs["Strength"].default_value = float(opt("--사진밝기", "1.0"))
        tr = N_("ShaderNodeBsdfTransparent"); mx = N_("ShaderNodeMixShader"); L_(al, mx.inputs[0]); L_(tr.outputs[0], mx.inputs[1]); L_(em.outputs[0], mx.inputs[2])
        out = N_("ShaderNodeOutputMaterial"); clip(nt, mx.outputs[0], out.inputs[0]); me.materials.append(md)
        DUST.append((ob, vdd, vt_))
    def ease(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)
    def update(t):
        for ob, rest, j, rr, rv, rw in CH:
            t0 = TC + 0.75 * (j / NY) + 0.45 * rr; dt = t - t0
            if dt < -0.35: ob.location = rest; ob.rotation_euler = (0, 0, 0); ob.hide_render = False; continue
            if dt < 0:
                q = (dt + 0.35) / 0.35; ob.location = rest + V((0.04 * math.sin(t * 61 + rr * 9), 0, 0.03 * math.sin(t * 47 + rr * 5))) * q; continue
            ob.location = rest + V((0.6 * rv[0] * dt, -abs(rv[1]) * 1.2 * dt, -4.9 * dt * dt)); ob.rotation_euler = (rw[0] * 2.2 * dt, rw[1] * 1.5 * dt, rw[2] * 2.2 * dt)
            ob.hide_render = ob.location.z < ZG - 6
        u = (t - TR) / RISE; uc = min(max(u, 0), 1)
        lift = (1 - (1 - uc) ** 3) * (NEWH + 1.0) + math.sin(math.pi * min(max((u - 0.8) / 0.2, 0), 1)) * 0.25
        NEW.location = (XC + 0.05 * math.sin(t * 53) * (1 if 0 < u < 1 else 0), D + 0.5, ZG - NEWH - 1.0 + lift)
        NEW.hide_render = u <= 0
        for o_ in NEWC.objects: o_.hide_render = u <= 0
        dd = ease((t - TC - 0.2) / 1.0) * (1 - ease((t - TR - 2.0) / 1.6))
        for ob, vdd, vt_ in DUST: vdd.outputs[0].default_value = dd; vt_.outputs[0].default_value = t; ob.hide_render = dd <= 0.001
    update(0.0)
    return update


if __name__ == "__main__" and "--준비" in sys.argv:
    a = sys.argv[sys.argv.index("--준비") + 1:]
    _prep(a[0], a[1], a[2])
