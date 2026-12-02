"""블렌더로 만든 '반딧불·빛의 밤 숲길' 무대 (사용자 2026-12-02 '환타지스러운 길을 걸으며 기타를 연주하는 씬' → 반딧불·빛의 밤 숲길)
  · 길: 폭 1.8m 옅은 흙·돌길, 인물 뒤(+Y)로 완만하게 굽이치며 숲 깊이 이어짐 (인물은 -Y 쪽 카메라를 향해 걸어옴)
  · 길 양옆: 은은히 빛나는 작은 꽃(청록·보라·분홍), 길 가장자리를 따라 빛나는 조약돌, 풀(Poly Haven grass_medium_01, CC0)
  · 숲: 키 큰 나무(껍질 bark_brown_02, CC0) 줄기 + 짙은 잎 덩이, 멀수록 푸른 안개(부피)
  · 공중: 반딧불(따뜻한 노란빛 작은 점)과 떠다니는 빛 구슬(청록·흰빛) — 몇 개는 실제 빛(점광)으로 인물·길을 비춤
  · 하늘·빛: 깊은 남보라 밤하늘, 뒤에서 푸른 달빛(그림자·윤곽)
  · update(t): 반딧불·빛 구슬이 천천히 떠다님(영상용, 시각만으로 정해짐)
불러 쓰기(기타샷.py --무대 환상숲): ns['build'](sc, opt) → ns['update'](t)
"""
import bpy, math, os
import numpy as np
from mathutils import Vector as V, noise

_HERE = os.path.dirname(os.path.abspath(__file__))
_base = {"__file__": os.path.join(_HERE, "해안도로무대.py")}
exec(open(os.path.join(_HERE, "해안도로무대.py"), encoding="utf-8").read().split("\ndef build(")[0], _base)
fetch, tex_mat, flat_mat, grid, mesh_obj = (_base[k] for k in ("fetch", "tex_mat", "flat_mat", "grid", "mesh_obj"))
_base["TEX"].update({"bark_brown_02": 1.0})

PW = 0.9                                                                   # 길 반폭
FLY = []                                                                   # (물체, 처음 자리, 위상, 크기) — update 로 떠다님
AUR_N = {}                                                                 # 오로라 결 노드 (update 로 천천히 일렁임)


def xc(y):                                                                 # 길 가운데 x (인물 자리 y≈0 근처는 곧게, 뒤로 갈수록 굽이침)
    y = np.asarray(y, float)
    return 1.6 * np.sin(y / 9.0) * np.clip(np.abs(y) / 6.0, 0, 1) ** 1.5


def emit_mat(name, col, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*col, 1); e.inputs["Strength"].default_value = strength
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs["Surface"]); return m


def build(sc, opt, bg_rot=0.0, hdr=None):
    rng = np.random.default_rng(7)
    # ── 밤하늘: 깊은 남보라 (카메라에 보이는 하늘은 위로 갈수록 짙게)
    wd = sc.world or bpy.data.worlds.new("밤"); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree; nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.0; cr.color_ramp.elements[0].color = (0.035, 0.03, 0.075, 1)
    cr.color_ramp.elements[1].position = 0.45; cr.color_ramp.elements[1].color = (0.006, 0.008, 0.025, 1)
    bgn = nt.nodes.new("ShaderNodeBackground"); bgn.inputs["Strength"].default_value = float(opt("--밤하늘", "1.0")); out = nt.nodes.new("ShaderNodeOutputWorld")
    for o_, i_ in ((tc.outputs["Generated"], sp.inputs[0]), (sp.outputs["Z"], cr.inputs["Fac"]), (cr.outputs["Color"], bgn.inputs["Color"])): nt.links.new(o_, i_)
    # 오로라 (사용자 2026-12-02 '하늘에 오로라 느낌 추가'): 길이 이어지는 쪽(+Y) 하늘, 수평선 위 15~60°에 세로 결의 빛 커튼이 리본처럼 굽이침
    #   아래는 초록 → 청록 → 위는 보라·분홍. 나무 사이 틈으로 보임. --오로라 세기(0 이면 없음)
    AUR = float(opt("--오로라", "4.0"))
    if AUR > 0:
        L_ = nt.links.new; N_ = nt.nodes.new
        mp = N_("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (5.0, 5.0, 0.35); L_(tc.outputs["Generated"], mp.inputs["Vector"])   # 세로로 길게 늘인 결 = 커튼
        nz = N_("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 4; nz.inputs["Distortion"].default_value = 0.6; L_(mp.outputs["Vector"], nz.inputs["Vector"])
        cz = N_("ShaderNodeValToRGB"); cz.color_ramp.elements[0].position = 0.5; cz.color_ramp.elements[0].color = (0, 0, 0, 1); cz.color_ramp.elements[1].position = 0.72; cz.color_ramp.elements[1].color = (1, 1, 1, 1); L_(nz.outputs["Fac"], cz.inputs["Fac"])
        wv = N_("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "X"; wv.inputs["Scale"].default_value = 1.3; wv.inputs["Distortion"].default_value = 6.0; wv.inputs["Detail"].default_value = 2
        L_(tc.outputs["Generated"], wv.inputs["Vector"])                       # 큰 리본 모양 (굽이치는 띠)
        rb = N_("ShaderNodeValToRGB"); rb.color_ramp.elements[0].position = 0.35; rb.color_ramp.elements[0].color = (0, 0, 0, 1); rb.color_ramp.elements[1].position = 0.85; rb.color_ramp.elements[1].color = (1, 1, 1, 1); L_(wv.outputs["Fac"], rb.inputs["Fac"])
        def mr(src, a0, a1, b0, b1):
            m = N_("ShaderNodeMapRange"); m.interpolation_type = "SMOOTHSTEP"; m.inputs["From Min"].default_value = a0; m.inputs["From Max"].default_value = a1
            m.inputs["To Min"].default_value = b0; m.inputs["To Max"].default_value = b1; L_(src, m.inputs["Value"]); return m.outputs["Result"]
        hlo = mr(sp.outputs["Z"], 0.06, 0.2, 0.0, 1.0); hhi = mr(sp.outputs["Z"], 0.45, 0.75, 1.0, 0.0); fr = mr(sp.outputs["Y"], 0.0, 0.5, 0.0, 1.0)   # 수평선 위 6~50°, 길이 이어지는 쪽
        def mul(x_, y_):
            m = N_("ShaderNodeMath"); m.operation = "MULTIPLY"; L_(x_, m.inputs[0]); L_(y_, m.inputs[1]); return m.outputs[0]
        mask = mul(mul(mul(hlo, hhi), fr), mul(cz.outputs["Color"], rb.outputs["Color"]))
        cc = N_("ShaderNodeValToRGB"); e_ = cc.color_ramp.elements
        e_[0].position = 0.25; e_[0].color = (0.05, 1.0, 0.35, 1); e_[1].position = 0.75; e_[1].color = (0.75, 0.15, 1.0, 1); e3 = e_.new(0.45); e3.color = (0.0, 0.85, 0.8, 1); e4 = e_.new(0.62); e4.color = (0.35, 0.35, 1.0, 1)
        L_(sp.outputs["Z"], cc.inputs["Fac"])
        cm = N_("ShaderNodeMix"); cm.data_type = "RGBA"; cm.blend_type = "MULTIPLY"; cm.inputs["Factor"].default_value = 1.0
        L_(cc.outputs["Color"], cm.inputs[6]); L_(mask, cm.inputs[7])
        ab = N_("ShaderNodeBackground"); ab.inputs["Strength"].default_value = AUR; L_(cm.outputs[2], ab.inputs["Color"])
        ad = N_("ShaderNodeAddShader"); L_(bgn.outputs[0], ad.inputs[0]); L_(ab.outputs[0], ad.inputs[1]); L_(ad.outputs[0], out.inputs["Surface"])
        AUR_N["map"] = mp; AUR_N["wave"] = wv
        print(f"  오로라: 세기 {AUR}")
    else:
        nt.links.new(bgn.outputs[0], out.inputs["Surface"])
    # ── 달빛: 뒤 왼쪽 높은 곳에서 푸르게 (머리·어깨 윤곽, 길에 나무 그림자)
    mo = bpy.data.objects.new("달빛", bpy.data.lights.new("달빛", "SUN")); mo.data.energy = float(opt("--달빛", "0.35")); mo.data.color = (0.55, 0.68, 1.0); mo.data.angle = math.radians(2)
    sc.collection.objects.link(mo); mo.rotation_euler = (V((0, 0, 0)) - V((-3.0, 6.0, 7.0))).to_track_quat("-Z", "Y").to_euler()
    # ── 땅: 짙은 이끼 숲 바닥
    m_floor = bpy.data.materials.new("숲바닥"); m_floor.use_nodes = True; ng = m_floor.node_tree; bf = ng.nodes["Principled BSDF"]
    tcf = ng.nodes.new("ShaderNodeTexCoord"); nf = ng.nodes.new("ShaderNodeTexNoise"); nf.inputs["Scale"].default_value = 0.35; nf.inputs["Detail"].default_value = 8
    crf = ng.nodes.new("ShaderNodeValToRGB"); crf.color_ramp.elements[0].color = (0.012, 0.02, 0.01, 1); crf.color_ramp.elements[1].color = (0.05, 0.065, 0.03, 1)
    bpf = ng.nodes.new("ShaderNodeBump"); bpf.inputs["Strength"].default_value = 0.5
    for o_, i_ in ((tcf.outputs["Object"], nf.inputs["Vector"]), (nf.outputs["Fac"], crf.inputs["Fac"]), (crf.outputs["Color"], bf.inputs["Base Color"]), (nf.outputs["Fac"], bpf.inputs["Height"]), (bpf.outputs["Normal"], bf.inputs["Normal"])): ng.links.new(o_, i_)
    bf.inputs["Roughness"].default_value = 0.95
    ys = list(np.arange(-40.0, 90.1, 1.0))
    def floor(y, u):                                                       # u: -1..1 → 길에서 양옆 45m, 멀수록 살짝 올라감
        d = 45 * abs(u) ** 1.6; x = float(xc(y)) + math.copysign(PW + d, u)
        return (x, y, -0.01 + 0.4 * noise.fractal(V((x * 0.08, y * 0.08, 1)), 0.6, 2.0, 3) * min(1.0, d / 4) + 0.02 * d)
    grid("숲바닥", ys, list(np.linspace(-1, -0.001, 24)) + list(np.linspace(0.001, 1, 24)), floor, m_floor, sc)
    # ── 길: 옅은 흙·돌 (돌 결 범프, 가장자리는 살짝 어둡게)
    m_path = bpy.data.materials.new("숲길"); m_path.use_nodes = True; np_ = m_path.node_tree; bp_ = np_.nodes["Principled BSDF"]
    tcp = np_.nodes.new("ShaderNodeTexCoord"); vo = np_.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 3.2; vo.feature = "DISTANCE_TO_EDGE"
    crp = np_.nodes.new("ShaderNodeValToRGB"); crp.color_ramp.elements[0].position = 0.0; crp.color_ramp.elements[0].color = (0.07, 0.06, 0.05, 1)
    crp.color_ramp.elements[1].position = 0.08; crp.color_ramp.elements[1].color = (0.36, 0.33, 0.28, 1)
    bpp = np_.nodes.new("ShaderNodeBump"); bpp.inputs["Strength"].default_value = 0.8
    for o_, i_ in ((tcp.outputs["Object"], vo.inputs["Vector"]), (vo.outputs["Distance"], crp.inputs["Fac"]), (crp.outputs["Color"], bp_.inputs["Base Color"]), (vo.outputs["Distance"], bpp.inputs["Height"]), (bpp.outputs["Normal"], bp_.inputs["Normal"])): np_.links.new(o_, i_)
    bp_.inputs["Roughness"].default_value = 0.8
    grid("숲길", ys, list(np.linspace(-PW, PW, 9)), lambda y, w: (float(xc(y)) + w, y, 0.012 * (1 - (w / PW) ** 2)), m_path, sc)
    # ── 나무: 줄기 + 짙은 잎 덩이
    m_bark = tex_mat("bark_brown_02", tint=(0.35, 0.32, 0.3), bump=1.2)
    m_leaf = bpy.data.materials.new("밤잎"); m_leaf.use_nodes = True; bl = m_leaf.node_tree.nodes["Principled BSDF"]
    bl.inputs["Base Color"].default_value = (0.01, 0.03, 0.02, 1); bl.inputs["Roughness"].default_value = 0.9
    for k in range(int(opt("--나무", "70"))):
        y = float(rng.uniform(-25, 70)); side = 1 if rng.random() < 0.5 else -1; d = float(rng.uniform(2.6, 16)) * (1 if abs(y) > 3 else 1.3)
        x = float(xc(y)) + side * (PW + d); h = float(rng.uniform(11, 20)); r = float(rng.uniform(0.22, 0.55))
        bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=r * 1.35, radius2=r * 0.55, depth=h, location=(x, y, h / 2 - 0.3)); t_ = bpy.context.object; t_.name = "나무줄기"
        t_.rotation_euler = (float(rng.normal(0, 0.04)), float(rng.normal(0, 0.04)) - side * 0.04, float(rng.uniform(0, 6.3))); bpy.ops.object.shade_smooth(); t_.data.materials.append(m_bark)
        for c in range(int(rng.integers(3, 6))):                           # 잎 덩이 (위쪽, 길 쪽으로 기울어 아치처럼)
            cz = h * float(rng.uniform(0.62, 0.95)); cx = x + side * float(rng.uniform(-0.8, 2.5)); cy = y + float(rng.uniform(-2.5, 2.5))   # 길 위는 비워 하늘(오로라)이 보이게
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=float(rng.uniform(2.0, 3.8)), location=(cx, cy, cz)); lf = bpy.context.object; lf.name = "잎덩이"
            lf.scale = (1.0, 1.0, float(rng.uniform(0.55, 0.8))); lf.data.materials.append(m_leaf)
            dm = lf.modifiers.new("울퉁", "DISPLACE"); tx = bpy.data.textures.get("잎결") or bpy.data.textures.new("잎결", "CLOUDS"); tx.noise_scale = 0.8; dm.texture = tx; dm.strength = 0.9
    # ── 빛나는 꽃 (길 양옆): 가는 줄기 + 빛나는 꽃잎 공
    cols = [((0.0, 0.8, 1.0), "청록"), ((0.5, 0.15, 1.0), "보라"), ((1.0, 0.15, 0.55), "분홍")]
    m_stem = flat_mat("꽃줄기", (0.02, 0.06, 0.03), 0.8)
    heads = [emit_mat(f"빛꽃_{n}", c, float(opt("--꽃빛", "1.5"))) for c, n in cols]
    bpy.ops.mesh.primitive_cylinder_add(vertices=5, radius=0.004, depth=1.0, location=(0, 0, -50)); stem_me = bpy.context.object.data; bpy.data.objects.remove(bpy.context.object)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=1.0, location=(0, 0, -50)); head_me = bpy.context.object.data; bpy.data.objects.remove(bpy.context.object); head_me.materials.append(heads[0])
    stem_me.materials.append(m_stem)
    for k in range(int(opt("--빛꽃", "700"))):
        y = float(rng.uniform(-12, 40)); side = 1 if rng.random() < 0.5 else -1; d = float(rng.exponential(0.9)) + 0.08
        if d > 7: continue
        x = float(xc(y)) + side * (PW + d); hh = float(rng.uniform(0.12, 0.45))
        s_ = bpy.data.objects.new("꽃줄기", stem_me); s_.location = (x, y, hh / 2); s_.scale = (1, 1, hh); s_.rotation_euler = (float(rng.normal(0, 0.15)), float(rng.normal(0, 0.15)), 0); sc.collection.objects.link(s_)
        f_ = bpy.data.objects.new("빛꽃", head_me); sc.collection.objects.link(f_)
        f_.location = (x, y, hh); r_ = float(rng.uniform(0.012, 0.03)); f_.scale = (r_, r_, r_ * 0.7)
        f_.material_slots[0].link = "OBJECT"; f_.material_slots[0].material = heads[int(rng.integers(3))]   # 같은 메시를 나눠 쓰고 색은 물체마다
    # ── 상상 속의 꽃 (사용자 2026-12-02 '길 옆으로 상상 속의 꽃들이 만발'): 별꽃·컵꽃·나팔백합·매달린 종꽃 — 꽃잎은 은은히 빛나고 가운데는 더 밝게,
    #    길 양옆에 무더기로(잡음으로 모였다 비었다). 모양마다 메시 하나를 만들어 나눠 쓰고, 색은 물체마다(재질 칸 OBJECT)
    def petal_ring(n, r, w, lift, curl, cup, z0=0.0, tw=0.0):
        vs, fs = [], []
        for k in range(n):
            a0 = 2 * math.pi * k / n + tw; ca, sa = math.cos(a0), math.sin(a0); base = len(vs)
            for i in range(6):
                t = i / 5; rad = r * t * (1 - cup * 0.55 * t); hz = z0 + r * (lift * t * t + cup * 1.4 * t) - r * curl * max(0.0, t - 0.6) ** 2 * 6
                ww = w * math.sin(math.pi * min(1.0, t * 0.92 + 0.04)) * (1 - 0.3 * t)
                for j in (-1, 0, 1):
                    px, py = rad * ca - j * ww * sa, rad * sa + j * ww * ca
                    vs.append((px, py, hz + abs(j) * r * 0.06 * t))
            for i in range(5):
                for j in range(2): q = base + i * 3 + j; fs.append((q, q + 3, q + 4, q + 1))
        return vs, fs
    def ball(r, z, nseg=8):
        vs, fs = [], []
        for i in range(nseg + 1):
            th = math.pi * i / nseg
            for k in range(nseg * 2): ph = math.pi * k / nseg; vs.append((r * math.sin(th) * math.cos(ph), r * math.sin(th) * math.sin(ph), z + r * math.cos(th)))
        for i in range(nseg):
            for k in range(nseg * 2): a_ = i * nseg * 2 + k; b_ = i * nseg * 2 + (k + 1) % (nseg * 2); fs.append((a_, b_, b_ + nseg * 2, a_ + nseg * 2))
        return vs, fs
    def fmesh(name, parts):                                               # parts: [(vs, fs, 재질칸)] → 한 메시 (칸 0 꽃잎, 1 가운데, 2 줄기)
        vs, fs, mi = [], [], []
        for pv, pf, m_ in parts:
            o = len(vs); vs += pv; fs += [tuple(q + o for q in f) for f in pf]; mi += [m_] * len(pf)
        me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update()
        for p_, m_ in zip(me.polygons, mi): p_.material_index = m_; p_.use_smooth = True
        return me
    def stem(h, bend=0.0):
        vs, fs = [], []
        for i in range(7):
            t = i / 6; x_ = bend * h * t * t; z_ = h * t
            for k in range(4): a_ = math.pi / 2 * k; vs.append((x_ + 0.004 * math.cos(a_), 0.004 * math.sin(a_), z_))
        for i in range(6):
            for k in range(4): a_ = i * 4 + k; b_ = i * 4 + (k + 1) % 4; fs.append((a_, b_, b_ + 4, a_ + 4))
        return vs, fs
    def lifted(part, dz, dx=0.0):
        pv, pf = part; return [(x_ + dx, y_, z_ + dz) for x_, y_, z_ in pv], pf
    kinds = {
        "별꽃": lambda h: fmesh("별꽃", [(*lifted(petal_ring(8, 0.07, 0.012, 0.25, 0.0, 0.0), h), 0), (*ball(0.014, h + 0.012), 1), (*stem(h), 2)]),
        "컵꽃": lambda h: fmesh("컵꽃", [(*lifted(petal_ring(6, 0.055, 0.022, 0.2, 0.0, 0.9), h), 0), (*ball(0.012, h + 0.03), 1), (*stem(h), 2)]),
        "나팔꽃": lambda h: fmesh("나팔꽃", [(*lifted(petal_ring(5, 0.09, 0.03, 0.9, 0.5, 0.35), h), 0), (*ball(0.01, h + 0.05), 1), (*stem(h), 2)]),
        "종꽃": lambda h: fmesh("종꽃", [(*lifted(petal_ring(5, 0.035, 0.016, -0.6, 0.0, -0.9, 0.0), h - 0.02, h * 0.5), 0), (*ball(0.008, h - 0.045 * 1.0, 6), 1), (*stem(h, 0.5), 2)]),
    }
    pcols = [(0.45, 0.12, 1.0), (0.0, 0.85, 0.8), (1.0, 0.1, 0.5), (1.0, 0.55, 0.02), (0.15, 0.35, 1.0), (0.85, 0.05, 0.9)]   # 진한 색 (옅은 색은 빛나면 하얗게 바랬음, 사용자 '꽃들의 색깔이 안보임')
    def petal_mat(c, k):
        m = bpy.data.materials.new(f"상상꽃잎{k}"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = 0.45
        if "Emission Color" in b.inputs: b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = float(opt("--상상꽃빛", "0.55"))
        # 투명한 꽃잎 (사용자 2026-12-02 '오색 찬란한 꽃들은 투명하게'): 유리처럼 빛이 비치고 뒤가 살짝 보임 — 색은 남기고, 어둠 속에서도 보이게 은은한 빛은 유지
        TR = float(opt("--꽃투명", "0.85"))
        if "Transmission Weight" in b.inputs: b.inputs["Transmission Weight"].default_value = TR
        b.inputs["Roughness"].default_value = 0.12; b.inputs["IOR"].default_value = 1.35; b.inputs["Alpha"].default_value = 1.0 - 0.45 * TR
        if hasattr(m, "surface_render_method"): m.surface_render_method = "BLENDED"
        return m
    pmats = [petal_mat(c, k) for k, c in enumerate(pcols)]
    m_core = emit_mat("꽃가운데", (1.0, 0.75, 0.25), 3.0)
    meshes = {}
    for kn, fn in kinds.items():
        for hv in (0.18, 0.32, 0.5, 0.75):
            me = fn(hv); me.materials.append(pmats[0]); me.materials.append(m_core); me.materials.append(m_stem); meshes.setdefault(kn, []).append(me)
    nfl = 0
    for k in range(int(opt("--상상꽃", "1400"))):
        y = float(rng.uniform(-10, 42)); side = 1 if rng.random() < 0.5 else -1; d = float(rng.exponential(1.1)) + 0.05
        if d > 6: continue
        x = float(xc(y)) + side * (PW + d)
        if noise.noise(V((x * 0.5, y * 0.5, 3.0))) < -0.15 and rng.random() < 0.7: continue      # 무더기로 모이게
        kn = ["별꽃", "컵꽃", "나팔꽃", "종꽃"][int(rng.choice(4, p=[0.35, 0.25, 0.25, 0.15]))]
        me = meshes[kn][min(3, int(rng.integers(0, 4) if d > 0.6 else rng.integers(0, 2)))]   # 길 가까이는 낮게
        o_ = bpy.data.objects.new(kn, me); sc.collection.objects.link(o_)
        o_.location = (x, y, 0.0); s_ = float(rng.uniform(0.8, 1.5)); o_.scale = (s_,) * 3
        o_.rotation_euler = (float(rng.normal(0, 0.12)), float(rng.normal(0, 0.12)), float(rng.uniform(0, 6.3)))
        o_.material_slots[0].link = "OBJECT"; o_.material_slots[0].material = pmats[int(rng.integers(len(pmats)))]; nfl += 1
    print(f"  상상 속의 꽃 {nfl}송이")
    # ── 길 가장자리 빛 조약돌
    m_peb = emit_mat("빛조약돌", (0.35, 0.85, 1.0), float(opt("--조약돌빛", "2.5")))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=(0, 0, -50)); peb_me = bpy.context.object.data; bpy.data.objects.remove(bpy.context.object); peb_me.materials.append(m_peb)
    for y in np.arange(-12, 45, 0.55):
        for side in (-1, 1):
            if rng.random() < 0.25: continue
            p_ = bpy.data.objects.new("빛조약돌", peb_me); sc.collection.objects.link(p_); r_ = float(rng.uniform(0.025, 0.05))
            p_.location = (float(xc(y)) + side * (PW + float(rng.uniform(-0.05, 0.12))), float(y + rng.uniform(-0.2, 0.2)), r_ * 0.4); p_.scale = (r_, r_ * 1.2, r_ * 0.6)
    # ── 풀 (길 양옆, 짙게)
    try:
        f = os.path.join(_HERE, "..", "models", "polyhaven", "grass_medium_01", "grass_medium_01_1k.blend")
        if not os.path.exists(f):
            import subprocess, sys as _s
            subprocess.call([_s.executable, "-I", os.path.join(_HERE, "폴리헤이븐_받기.py"), "grass_medium_01", "1k"])
        with bpy.data.libraries.load(f, link=False) as (src, dst): dst.collections = [c for c in src.collections if c.endswith("LOD1")]
        gr = [o for o in dst.collections[0].objects if o.type == "MESH"]
        for k in range(int(opt("--풀", "1500"))):
            y = float(rng.uniform(-12, 40)); side = 1 if rng.random() < 0.5 else -1; d = float(rng.exponential(2.0)) + 0.1
            v_ = gr[int(rng.integers(len(gr)))]; e = bpy.data.objects.new("풀", v_.data); sc.collection.objects.link(e)
            e.location = (float(xc(y)) + side * (PW + d), y, 0.0); e.rotation_euler = (0, 0, float(rng.uniform(0, 6.3))); e.scale = (float(rng.uniform(0.8, 1.4)),) * 3
    except Exception as ex:
        print("  풀 없음:", ex)
    # ── 반딧불·빛 구슬
    m_fly = emit_mat("반딧불", (1.0, 0.78, 0.25), float(opt("--반딧불빛", "7")))   # 40 은 하얗게 바랬음
    m_orb = emit_mat("빛구슬", (0.35, 0.85, 1.0), float(opt("--구슬밝기", "3.5")))   # 12 는 하얀 원판으로 보였음
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0, location=(0, 0, -50)); fly_me = bpy.context.object.data; bpy.data.objects.remove(bpy.context.object)
    fly_me.materials.append(m_fly); orb_me = fly_me.copy(); orb_me.materials.clear(); orb_me.materials.append(m_orb)
    for k in range(int(opt("--반딧불", "260"))):
        y = float(rng.uniform(-1.2, 30)); x = float(xc(y)) + float(rng.normal(0, 3.0)); z = float(rng.uniform(0.25, 3.8))   # 카메라(-Y) 바로 앞엔 두지 않음
        if abs(x) < 0.5 and -1.2 < y < 1.2 and z < 2.0: continue          # 인물 몸·기타 안에는 두지 않음
        o_ = bpy.data.objects.new("반딧불", fly_me); sc.collection.objects.link(o_); s_ = float(rng.uniform(0.008, 0.018)); o_.scale = (s_,) * 3; o_.location = (x, y, z)
        FLY.append((o_, V((x, y, z)), float(rng.uniform(0, 6.3)), 0.25))
    for k in range(int(opt("--빛구슬", "26"))):
        y = float(rng.uniform(0.5, 25)); x = float(xc(y)) + float(rng.normal(0, 2.4)); z = float(rng.uniform(0.8, 3.2))   # 인물 뒤쪽으로만 (카메라 앞에 큰 원판이 걸렸음)
        if abs(x) < 0.7 and -1.5 < y < 1.5: continue
        o_ = bpy.data.objects.new("빛구슬", orb_me); sc.collection.objects.link(o_); s_ = float(rng.uniform(0.02, 0.04)); o_.scale = (s_,) * 3; o_.location = (x, y, z)
        FLY.append((o_, V((x, y, z)), float(rng.uniform(0, 6.3)), 0.12))
        if k < int(opt("--구슬빛", "8")):                                  # 몇 개는 실제 빛: 주변 길·꽃·인물을 은은히 비춤
            L_ = bpy.data.objects.new("구슬빛", bpy.data.lights.new("구슬빛", "POINT")); L_.data.energy = float(opt("--구슬빛세기", "18")); L_.data.color = (0.6, 0.92, 1.0)
            L_.data.shadow_soft_size = 0.06; sc.collection.objects.link(L_); L_.parent = o_; L_.location = (0, 0, 0)
    # ── 푸른 밤안개 (부피): 멀수록 숲이 푸르게 잠김
    if float(opt("--안개", "0.015")) > 0:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 25, 4)); fg = bpy.context.object; fg.name = "안개"; fg.scale = (80, 110, 8)
        mf = bpy.data.materials.new("밤안개"); mf.use_nodes = True; nf_ = mf.node_tree; nf_.nodes.clear()
        pv = nf_.nodes.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (0.35, 0.5, 1.0, 1); pv.inputs["Density"].default_value = float(opt("--안개", "0.015")); pv.inputs["Anisotropy"].default_value = 0.4
        om = nf_.nodes.new("ShaderNodeOutputMaterial"); nf_.links.new(pv.outputs[0], om.inputs["Volume"]); fg.data.materials.append(mf)
        fg.visible_shadow = False
    print(f"  무대: 반딧불·빛의 밤 숲길 (나무 {opt('--나무', '70')}, 빛꽃·조약돌·풀, 반딧불 {len([f for f in FLY if f[3] > 0.2])}, 빛 구슬, 안개)")
    return None


def update(t):
    """반딧불·빛 구슬이 천천히 떠다님 (8자 모양으로 몇 cm~수십 cm, 반딧불은 깜박임 대신 크기가 살짝 바뀜)"""
    if AUR_N:                                                              # 오로라: 커튼 결이 옆으로 천천히 흐르고 리본이 일렁임
        AUR_N["map"].inputs["Location"].default_value = (0.012 * t, 0.006 * t, 0.0)
        if "Phase Offset" in AUR_N["wave"].inputs: AUR_N["wave"].inputs["Phase Offset"].default_value = 0.25 * t
    for o_, p0, ph, amp in FLY:
        o_.location = p0 + V((amp * math.sin(0.5 * t + ph), amp * 0.7 * math.sin(0.37 * t + 2 * ph), amp * 0.5 * math.sin(0.8 * t + 3 * ph)))
