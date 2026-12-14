"""저장된 혹등고래 모델(실사3D/고래/고래.obj) 다듬기 — 사용자 2026-12-14 '고래 피부에 따개비 추가해줘. 지느러미등 좀더 다듬어줘'
   TripoSR 옆모습에서 만든 모델은 가슴지느러미가 짧고 뭉툭하며 꼬리지느러미가 한쪽으로 부풂 →
   ① 원래 가슴지느러미·꼬리지느러미를 몸 쪽으로 눌러 넣음(그 자리의 몸 둘레 타원으로)
   ② 새 가슴지느러미: 몸 길이의 31%, 가늘고 길게 뒤로 휨, 앞 가장자리에 혹 10개, 흰 바탕에 회색 얼룩
   ③ 새 꼬리지느러미: 폭 = 몸 길이의 30%, 끝이 뒤로 휜 날개꼴, 가운데 홈, 뒤 가장자리 톱니(물결), 위 짙은색·아래 흰 무늬
   ④ 따개비: 턱 끝·아래턱·머리 혹 둘레·가슴지느러미 앞 가장자리와 끝·꼬리 뒤 가장자리에 무리 지어(분화구 모양, 흰 석회색)
   다른 도구 안에서: exec 후 refine(고래_물체, 길이) → 새로 만든 물체 목록 (고래무대.py --고래모델 이 씀)
   혼자 보기: .bpy_venv/bin/python -I 실사3D/고래다듬기.py -- <고래.obj> <texture.png> <결과이름> (옆·아래·지느러미·꼬리 그림 4장)"""
import bpy, bmesh, math, random
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree

def _mat_fin(nm, white=0.82, dark=0.10, top_dark=True):
    m = bpy.data.materials.new(nm); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.65
    geo = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); Lk.new(geo.outputs["Normal"], sp.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.5; nz.inputs["Detail"].default_value = 8
    ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 0.9; Lk.new(nz.outputs["Fac"], ad.inputs[0])
    Lk.new(sp.outputs["Z"], ad.inputs[2])
    cr = N.new("ShaderNodeValToRGB"); E = cr.color_ramp.elements
    if top_dark:   # 위(법선이 위) = 짙게, 아래 = 희게
        E[0].position = 0.25; E[0].color = (white, white, white * 1.01, 1); E[1].position = 0.75; E[1].color = (dark, dark * 1.08, dark * 1.25, 1)
    else:          # 거의 흰색 + 회색 얼룩
        E[0].position = 0.45; E[0].color = (white, white, white * 1.01, 1); E[1].position = 0.95; E[1].color = (0.35, 0.37, 0.40, 1)
    Lk.new(ad.outputs[0], cr.inputs["Fac"]); Lk.new(cr.outputs["Color"], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.15; Lk.new(nz.outputs["Fac"], bp.inputs["Height"]); Lk.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def _wing(nm, root, span, back, length, chord0, chord1, thick, knobs=0, sweep=0.0, drop=0.0, serr=0, notch=0.0, mat=None, rnd_tip=True):
    """납작한 지느러미 판: 뿌리 → 끝. 앞 가장자리(-back 쪽)에 혹, 뒤 가장자리에 톱니(serr), 뿌리 쪽 홈(notch)"""
    up = span.cross(back).normalized(); back = up.cross(span).normalized()
    me = bpy.data.meshes.new(nm); bm = bmesh.new(); NT, NC = 40, 14; top, bot = [], []
    for i in range(NT + 1):
        t = i / NT
        ch = chord0 + (chord1 - chord0) * t
        ch *= (1 - t ** 4) ** 0.5 if rnd_tip else 1.0
        ch = max(ch, 0.015)
        th = thick * (1 - 0.75 * t)
        c = root + span * (length * t) + back * (sweep * length * t * t) + up * (-drop * length * t * t)
        lead = 0.035 * chord0 * (math.sin(t * knobs * math.pi) ** 2) * (t < 0.97) if knobs else 0.0   # 앞 가장자리 혹
        trail = 0.05 * chord0 * abs(math.sin(t * serr * math.pi)) if serr else 0.0                       # 뒤 가장자리 톱니
        nt_ = notch * max(0.0, 1 - t / 0.08)                                                           # 가운데 홈
        rt, rb = [], []
        for k in range(NC + 1):
            u = k / NC
            xx = -0.28 * ch - lead + u * (ch + lead - trail - nt_)
            tt = th * (math.sin(math.pi * u) ** 0.6) * (1 - 0.35 * u)
            rt.append(bm.verts.new(c + back * xx + up * tt)); rb.append(bm.verts.new(c + back * xx - up * tt))
        top.append(rt); bot.append(rb)
    for i in range(NT):
        for k in range(NC):
            bm.faces.new((top[i][k], top[i][k + 1], top[i + 1][k + 1], top[i + 1][k]))
            bm.faces.new((bot[i][k], bot[i + 1][k], bot[i + 1][k + 1], bot[i][k + 1]))
        bm.faces.new((top[i][0], top[i + 1][0], bot[i + 1][0], bot[i][0])); bm.faces.new((top[i][NC], bot[i][NC], bot[i + 1][NC], top[i + 1][NC]))
    bm.faces.new([top[NT][k] for k in range(NC + 1)] + [bot[NT][k] for k in range(NC, -1, -1)])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = True
    o.modifiers.new("매끈", "SUBSURF").levels = 1
    if mat: o.data.materials.append(mat)
    return o, (lambda t, u: root + span * (length * t) + back * (sweep * length * t * t) + up * (-drop * length * t * t)
               + back * ((-0.28 + u) * max(0.015, (chord0 + (chord1 - chord0) * t) * ((1 - t ** 4) ** 0.5 if rnd_tip else 1)))), up

def refine(w, L, seed=7, barnacles=True):
    """w: 머리가 -Y, 길이 L(m), 가운데 원점인 고래 메시. 새 지느러미·따개비 물체 목록을 돌려줌"""
    rnd = random.Random(seed); new = []
    vs = w.data.vertices; NB = 60
    def ub(y): return (y + L / 2) / L
    def bi(y): return max(0, min(NB - 1, int(ub(y) * NB)))
    bins = [[] for _ in range(NB)]
    for v in vs: bins[bi(v.co.y)].append(v)
    cen, axs = [], []
    for B in bins:
        if len(B) < 12: cen.append(None); axs.append(None); continue
        xs = sorted(v.co.x for v in B); zs = sorted(v.co.z for v in B)
        cx = xs[len(xs) // 2]; cz = (zs[int(len(zs) * 0.1)] + zs[int(len(zs) * 0.9)]) / 2
        dx = sorted(abs(v.co.x - cx) for v in B); dz = sorted(abs(v.co.z - cz) for v in B)
        cen.append((cx, cz)); axs.append((max(0.05, dx[int(len(dx) * 0.6)] / 0.81), max(0.05, dz[int(len(dz) * 0.6)] / 0.81)))
    for i in range(NB):   # 빈 칸 메우기
        if cen[i] is None:
            j = min((k for k in range(NB) if cen[k] is not None), key=lambda k: abs(k - i)); cen[i], axs[i] = cen[j], axs[j]
    # ① 원래 가슴지느러미: 그 구간(몸 18~58%)의 몸 타원은 지느러미 때문에 부풀어 있음 → 앞뒤 칸에서 이어 그린 타원으로 보고,
    #    그보다 6% 넘게 나온 점을 타원 위로 눌러 넣음 (등 쪽 위 35% 는 그대로)
    i0, i1 = bi(-L / 2 + 0.18 * L), bi(-L / 2 + 0.58 * L); ztop = {}
    for i in range(i0 + 1, i1):
        f = (i - i0) / (i1 - i0); bulge = 1 + 0.06 * math.sin(math.pi * f)
        top_ = max((v.co.z for v in bins[i]), default=cen[i][1] + axs[i][1])
        ax = (axs[i0][0] * (1 - f) + axs[i1][0] * f) * bulge; az = (axs[i0][1] * (1 - f) + axs[i1][1] * f) * bulge
        cx = cen[i0][0] * (1 - f) + cen[i1][0] * f; cz = top_ - az          # 등 꼭대기는 실제 높이에 맞춤
        cen[i] = (cx, cz); axs[i] = (ax, az)
    pressed = 0; pv = []
    for v in vs:
        i = bi(v.co.y)
        if not (i0 < i < i1): continue
        cx, cz = cen[i]; ax, az = axs[i]
        dx, dz = v.co.x - cx, v.co.z - cz; r = math.hypot(dx / ax, dz / az)
        if dz < 0.6 * az and abs(dx) > 0.5 * ax and r > 1.04:   # 옆쪽만(배 아래 주름은 그대로)
            k = min(1.0, (r - 1.04) / 0.10); s = (1.01 / r) * k + (1 - k)
            v.co.x = cx + dx * s; v.co.z = cz + dz * s; pv.append(v.index); pressed += 1
    # 꼬리: 끝 9% 는 폭을 꼬리자루 폭으로(옆으로 퍼진 원래 꼬리지느러미를 없앰), 위아래도 얇게
    iP = bi(-L / 2 + 0.88 * L); pw, ph = axs[iP]
    for v in vs:
        u = ub(v.co.y)
        if u > 0.89:
            i = bi(v.co.y); cx, cz = cen[iP]; f = min(1.0, (u - 0.89) / 0.03); lim = pw * (1 - 0.5 * (u - 0.89) / 0.11)
            if abs(v.co.x - cx) > lim: v.co.x = cx + math.copysign(lim + (abs(v.co.x - cx) - lim) * (1 - f), v.co.x - cx)
            dz = v.co.z - cz; limz = ph * (1 - 0.4 * (u - 0.89) / 0.11)
            if abs(dz) > limz: v.co.z = cz + math.copysign(limz + (abs(dz) - limz) * (1 - f), dz)
    w.data.update(); print(f"  원래 가슴지느러미 눌러 넣음 {pressed}점, 꼬리 정리")
    # ② 새 가슴지느러미(날개처럼 펼침: 옆·뒤·조금 아래)
    PF = _mat_fin("가슴지느러미", white=0.72, dark=0.16, top_dark=True)
    iF = bi(-L / 2 + 0.33 * L); cx, cz = cen[iF]; ax, az = axs[iF]
    fins = []
    for sd in (-1, 1):
        root = V((cx + sd * ax * 0.86, -L / 2 + 0.33 * L, cz - az * 0.42))
        o, F, up = _wing(f"가슴지느러미{sd:+d}", root, V((sd * 0.90, 0.22, -0.36)).normalized(), V((0, 1, 0)), L * 0.31, L * 0.075, L * 0.03, L * 0.011,
                         knobs=10, sweep=0.10, drop=-0.05, mat=PF)
        new.append(o); fins.append((F, up))
    # ③ 새 꼬리지느러미
    TF = _mat_fin("꼬리지느러미", white=0.78, dark=0.06, top_dark=True)
    ytip = max(v.co.y for v in vs); tipv = [v for v in vs if v.co.y > ytip - 0.03 * L]
    cxp = sum(v.co.x for v in tipv) / len(tipv); czp = sum(v.co.z for v in tipv) / len(tipv); tails = []
    for sd in (-1, 1):
        root = V((cxp, ytip - L * 0.045, czp))
        o, F, up = _wing(f"꼬리지느러미{sd:+d}", root, V((sd * 0.95, 0.30, 0.02)).normalized(), V((0, 1, 0)), L * 0.16, L * 0.085, L * 0.022, L * 0.006,
                         serr=7, sweep=0.35, notch=L * 0.012, mat=TF)
        new.append(o); tails.append((F, up))
    # ④ 따개비
    if barnacles:
        BM = bpy.data.materials.new("따개비"); BM.use_nodes = True; nt = BM.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.9
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60; cr = nt.nodes.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].color = (0.30, 0.29, 0.27, 1); cr.color_ramp.elements[1].color = (0.66, 0.63, 0.57, 1)
        nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
        HM = bpy.data.materials.new("따개비구멍"); HM.use_nodes = True; HM.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.13, 0.12, 0.11, 1)
        me = bpy.data.meshes.new("따개비"); bm = bmesh.new()
        def barn(p, n, r):
            n = n.normalized(); t1 = n.cross(V((0, 0, 1)) if abs(n.z) < 0.9 else V((1, 0, 0))).normalized(); t2 = n.cross(t1)
            S = 9; h = r * rnd.uniform(0.35, 0.6); ang0 = rnd.random() * 6.28
            rings = []
            for rr, hh in ((r, -0.2 * r), (r * 0.95, 0.15 * h), (r * 0.62, h), (r * 0.42, h * 0.98), (r * 0.30, h * 0.55)):
                ring = []
                for k in range(S):
                    q = ang0 + k / S * 2 * math.pi; jit = 1 + 0.22 * math.sin(q * 3 + r * 50) + 0.1 * math.sin(q * 5 + r * 90)
                    ring.append(bm.verts.new(p + (t1 * math.cos(q) + t2 * math.sin(q)) * rr * jit + n * hh))
                rings.append(ring)
            for j in range(len(rings) - 1):
                for k in range(S):
                    f = bm.faces.new((rings[j][k], rings[j][(k + 1) % S], rings[j + 1][(k + 1) % S], rings[j + 1][k])); f.material_index = 1 if j == 3 else 0
            f = bm.faces.new(rings[-1]); f.material_index = 1
        dg = bpy.context.evaluated_depsgraph_get(); tree = BVHTree.FromObject(w, dg); cnt = 0
        def cluster(center, n_, spread, rmin, rmax):
            nonlocal cnt
            for _ in range(n_):
                q = center + V((rnd.gauss(0, spread), rnd.gauss(0, spread), rnd.gauss(0, spread)))
                loc, nrm, _, d = tree.find_nearest(q)
                if loc is None: continue
                barn(loc - nrm * 0.004, nrm, rnd.uniform(rmin, rmax)); cnt += 1
        # 몸: 턱 끝·아래턱·머리 위 혹 둘레·배 홈 앞
        for _ in range(12):
            u = rnd.uniform(0.0, 0.10); i = bi(-L / 2 + u * L); cx, cz = cen[i]; ax, az = axs[i]; q = rnd.uniform(-2.6, -0.5)
            cluster(V((cx + ax * math.cos(q), -L / 2 + u * L, cz + az * math.sin(q))), rnd.randint(10, 22), 0.09, 0.012, 0.032)
        for _ in range(8):
            u = rnd.uniform(0.02, 0.18); i = bi(-L / 2 + u * L); cx, cz = cen[i]; ax, az = axs[i]; q = rnd.uniform(0.5, 2.6)
            cluster(V((cx + ax * math.cos(q), -L / 2 + u * L, cz + az * math.sin(q))), rnd.randint(4, 10), 0.07, 0.01, 0.026)
        for _ in range(5):
            u = rnd.uniform(0.15, 0.6); i = bi(-L / 2 + u * L); cx, cz = cen[i]; ax, az = axs[i]; q = rnd.uniform(-math.pi, math.pi)
            cluster(V((cx + ax * math.cos(q), -L / 2 + u * L, cz + az * math.sin(q))), rnd.randint(3, 7), 0.10, 0.01, 0.024)
        # 가슴지느러미 앞 가장자리·끝, 꼬리 뒤 가장자리: 판 위아래 면에 직접
        for F, up in fins:
            for _ in range(40):
                t = rnd.uniform(0.15, 0.98) if rnd.random() < 0.7 else rnd.uniform(0.85, 0.99); u = rnd.uniform(0.0, 0.12)
                s = 1 if rnd.random() < 0.5 else -1; barn(F(t, u) + up * s * 0.03 * (1 - 0.7 * t), up * s, rnd.uniform(0.01, 0.026)); cnt += 1
        for F, up in tails:
            for _ in range(22):
                t = rnd.uniform(0.2, 0.95); u = rnd.uniform(0.82, 0.98)
                s = 1 if rnd.random() < 0.5 else -1; barn(F(t, u) + up * s * 0.012, up * s, rnd.uniform(0.008, 0.02)); cnt += 1
        bm.to_mesh(me); bm.free(); bo = bpy.data.objects.new("따개비", me); bpy.context.scene.collection.objects.link(bo)
        bo.data.materials.append(BM); bo.data.materials.append(HM); new.append(bo)
        for p in me.polygons: p.use_smooth = True
        print(f"  따개비 {cnt}개")
    return new

if __name__ == "__main__":
    import sys, os
    a = sys.argv[sys.argv.index("--") + 1:]; obj, tex, out = a[0], a[1], a[2]
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    bpy.ops.wm.obj_import(filepath=os.path.abspath(obj), forward_axis="Y", up_axis="Z"); w = [o for o in sc.objects if o.type == "MESH"][0]
    bpy.context.view_layer.update(); bb = [w.matrix_world @ V(c) for c in w.bound_box]
    mn = V([min(p[i] for p in bb) for i in range(3)]); mx = V([max(p[i] for p in bb) for i in range(3)]); L = 13.0; s = L / (mx.y - mn.y); c = (mn + mx) / 2
    w.data.transform(Matrix.Translation(-c * s) @ Matrix.Scale(s, 4) @ w.matrix_world); w.matrix_world = Matrix.Identity(4)
    for p in w.data.polygons: p.use_smooth = True
    m = bpy.data.materials.new("m"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.abspath(tex))
    m.node_tree.links.new(t.outputs[0], b.inputs["Base Color"]); w.data.materials.clear(); w.data.materials.append(m)
    refine(w, L)
    w_ = bpy.data.worlds.new("w"); sc.world = w_; w_.use_nodes = True; w_.node_tree.nodes["Background"].inputs[0].default_value = (0.6, 0.65, 0.7, 1)
    sd = bpy.data.lights.new("s", "SUN"); sd.energy = 3; so = bpy.data.objects.new("s", sd); sc.collection.objects.link(so); so.rotation_euler = (0.6, 0.2, 0.5)
    cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam
    sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.device = "CPU"; sc.render.resolution_x = 640; sc.render.resolution_y = 360
    for nm, loc, look, lens in (("옆", V((-16, 0, 0)), V((0, 0, 0)), 35), ("아래", V((-4, -6, -12)), V((0, -1, -0.5)), 35),
                                ("지느러미", V((-6, -6, -1)), V((-2, -2.2, -1)), 35), ("꼬리", V((-4, 9, 4)), V((0, 5.8, 0)), 35), ("머리", V((-3.5, -9.5, -0.5)), V((0, -5.6, -0.3)), 35), ("위", V((0, 0, 18)), V((0, 0, 0)), 35)):
        cam.location = loc; cd.lens = lens; cam.rotation_euler = (look - loc).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = f"{out}_{nm}.png"; bpy.ops.render.render(write_still=True)
