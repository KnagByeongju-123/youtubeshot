"""블렌더로 만든 '노을 절벽 해안도로' 무대 (사용자 2026-12-01 '무대는 블렌더로 만드는 게 맞을 것 같은데' — 360° 사진 바닥은 카메라가 움직이면 거리감이 없고 길이 번졌음)
  · 도로: 2차선 아스팔트(Poly Haven asphalt_02, CC0) x = -300 … 600 m (가는 쪽 +X), 폭 7 m (y -2.4 … 4.6), 노란 겹 중앙선·흰 가장자리 선(조금 닳음)
  · 절벽(-Y 쪽): 갓길 자갈(coast_sand_rocks_02) 뒤로 76° 가파른 바위 절벽(rock_face_03), 높이 18~32 m 가 물결치듯, 위는 뒤로 평평
  · 바다 쪽(+Y): 가드레일·돌담 없이(사용자 '바다가 보이게') 갓길 끝에서 바로 바위 낭떠러지 → 15 m 아래 바다(잔물결·반짝임)가 수평선까지
  · 덤불·풀: Poly Haven 3D searsia_lucida·grass_medium_01, 도로 장애물: 고깔·바리케이드·떨어진 바위
  · 하늘·먼 빛은 기타샷 --가을 의 360° 사진(victoria_sunset) 그대로, 해는 그 사진에서 가장 밝은 곳을 찾아 같은 방향에 해(Sun) 빛을 둠 → 그림자가 사진과 맞음
불러 쓰기(기타샷.py --무대 해안도로): ns = {}; exec(open('실사3D/해안도로무대.py', encoding='utf-8').read(), ns); ns['build'](bpy.context.scene, opt, bg_rot)
질감은 처음 한 번 models/polyhaven/_tex/<이름>/ 에 받음 (깃에 안 올림)
"""
import bpy, bmesh, math, os, json, urllib.request
import numpy as np
from mathutils import Vector as V, noise

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", "polyhaven", "_tex")
TEX = {"asphalt_02": 2.0, "rock_face_03": 4.0, "rustic_stone_wall_02": 2.5, "coast_sand_rocks_02": 3.0}   # 이름: 그림 한 장이 덮는 실제 크기(m)


def fetch(name, res="2k"):
    d = os.path.join(ROOT, name); os.makedirs(d, exist_ok=True); out = {}
    want = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough"}
    if all(os.path.exists(os.path.join(d, f"{v}.jpg")) for v in want.values()):
        return {v: os.path.join(d, f"{v}.jpg") for v in want.values()}
    rq = urllib.request.Request(f"https://api.polyhaven.com/files/{name}", headers={"User-Agent": "asset-fetcher/1.0"})   # 프로그램 이름이 없으면 403
    info = json.load(urllib.request.urlopen(rq))
    for k, v in want.items():
        p = os.path.join(d, f"{v}.jpg")
        if not os.path.exists(p):
            u = info[k][res]["jpg"]["url"]; print("  질감 받기", name, v)
            open(p, "wb").write(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "asset-fetcher/1.0"})).read())
        out[v] = p
    return out


def tex_mat(name, tint=(1, 1, 1), rough_mul=1.0, bump=1.0, sat=1.0):
    """Poly Haven 질감 재질: 세상 좌표로 상자 투영(BOX) — 이음매 없이 어느 면에나"""
    f = fetch(name); size = TEX[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; bs = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / size,) * 3
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    def img(path, cs):
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path, check_existing=True); t.image.colorspace_settings.name = cs
        t.projection = "BOX"; t.projection_blend = 0.25; L.new(mp.outputs["Vector"], t.inputs["Vector"]); return t
    dfi = img(f["diff"], "sRGB"); mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
    hs = N.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = sat; L.new(dfi.outputs["Color"], hs.inputs["Color"])
    L.new(hs.outputs["Color"], mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1); L.new(mx.outputs[2], bs.inputs["Base Color"])
    rg = img(f["rough"], "Non-Color"); rm = N.new("ShaderNodeMath"); rm.operation = "MULTIPLY"; rm.use_clamp = True; rm.inputs[1].default_value = rough_mul
    L.new(rg.outputs["Color"], rm.inputs[0]); L.new(rm.outputs[0], bs.inputs["Roughness"])
    nm = img(f["nor"], "Non-Color"); nn = N.new("ShaderNodeNormalMap"); nn.inputs["Strength"].default_value = bump
    L.new(nm.outputs["Color"], nn.inputs["Color"]); L.new(nn.outputs["Normal"], bs.inputs["Normal"])
    return m


def flat_mat(name, col, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; return m


def mesh_obj(name, verts, faces, mat, sc, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(mat); return o


def grid(name, xs, ws, fn, mat, sc):
    """xs × ws 격자, fn(x, w) → (x, y, z)"""
    vs = [fn(x, w) for x in xs for w in ws]; nw = len(ws)
    fs = [(i * nw + j, (i + 1) * nw + j, (i + 1) * nw + j + 1, i * nw + j + 1) for i in range(len(xs) - 1) for j in range(nw - 1)]
    return mesh_obj(name, vs, fs, mat, sc)


def box(name, c, s, mat, sc):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.name = name; o.scale = s
    o.data.materials.clear(); o.data.materials.append(mat); return o


def sun_from_hdr(path, bg_rot):
    """360° 사진에서 가장 밝은 곳의 방향 (세상 좌표). 기타샷 --가을 은 방향을 Z 둘레로 bg_rot 만큼 돌려 사진을 읽음"""
    im = bpy.data.images.load(path, check_existing=True); w, h = im.size
    px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(h, w, 4)
    lum = px[..., 0] * 0.3 + px[..., 1] * 0.6 + px[..., 2] * 0.1; lum[: h // 2 - 2] = 0          # 아래 반쪽(땅)은 뺌 (pixels 는 아래 줄부터)
    j, i = np.unravel_index(int(lum.argmax()), lum.shape)
    u, v = (i + 0.5) / w, (j + 0.5) / h; ph = (u - 0.5) * 2 * math.pi; el = (v - 0.5) * math.pi
    d_env = V((-math.cos(el) * math.cos(ph), -math.cos(el) * math.sin(ph), math.sin(el)))         # 블렌더 환경 그림 방향(u=0.5 → -X)
    c, s = math.cos(-bg_rot), math.sin(-bg_rot)
    return V((c * d_env.x - s * d_env.y, s * d_env.x + c * d_env.y, d_env.z)).normalized()


def build(sc, opt, bg_rot=0.0, hdr=None):
    X0, X1 = -300.0, 600.0
    RY0, RY1 = -2.4, 4.6                                                   # 도로 폭
    # 도로 (가는 쪽으로 길게, 살짝 볼록한 노면)
    m_road = tex_mat("asphalt_02", tint=(0.9, 0.9, 0.92), rough_mul=1.0, bump=0.6)
    xs = list(np.arange(X0, X1 + 0.1, 4.0)); ws = list(np.linspace(RY0, RY1, 9))
    mid = (RY0 + RY1) / 2
    grid("도로", xs, ws, lambda x, w: (x, w, 0.04 * (1 - ((w - mid) / ((RY1 - RY0) / 2)) ** 2) - 0.0), m_road, sc)
    # 차선: 노란 겹 중앙선, 흰 가장자리 선 (얇은 판, 길게 이어진 띠를 몇 조각으로)
    m_y = flat_mat("노란선", (0.75, 0.52, 0.06), 0.55); m_w = flat_mat("흰선", (0.82, 0.82, 0.8), 0.6)
    def zroad(w): return 0.04 * (1 - ((w - mid) / ((RY1 - RY0) / 2)) ** 2) + 0.003
    for yy, wd, mm in ((mid - 0.09, 0.1, m_y), (mid + 0.09, 0.1, m_y), (RY0 + 0.25, 0.12, m_w), (RY1 - 0.25, 0.12, m_w)):
        o = box("차선", ((X0 + X1) / 2, yy, zroad(yy) - 0.001), (X1 - X0, wd, 0.002), mm, sc)
    # 절벽 쪽 갓길 + 절벽
    m_sh = tex_mat("coast_sand_rocks_02", tint=(0.85, 0.8, 0.72), rough_mul=1.0, bump=1.0)
    grid("절벽갓길", xs, list(np.linspace(-4.2, RY0, 4)), lambda x, w: (x, w, 0.02 + 0.12 * max(0.0, (RY0 - w) / 1.8) ** 2), m_sh, sc)
    m_rock = tex_mat("rock_face_03", tint=(0.62, 0.6, 0.58), rough_mul=1.0, bump=2.0, sat=0.35)   # 회갈색 (주황 사암처럼 밝았음)
    # 절벽 면: 큰 덩어리(3m)·바위 턱(1.2m)·잔 울퉁불퉁(0.4m) + 세로 결(층 무늬) — 처음엔 잡음이 작아 매끈한 베이지 벽처럼 보였음
    cx = list(np.arange(-120.0, 360.1, 0.75)) ; cs = list(np.linspace(0, 1, 64))
    def cliff(x, s):
        H = 24 + 8 * noise.noise(V((x * 0.012, 3.1, 0.0)))
        z = s * H; y = -4.2 - z * 0.26
        y -= 3.0 * noise.fractal(V((x * 0.045, z * 0.045, 1.7)), 0.55, 2.1, 4)
        y -= 1.2 * abs(noise.fractal(V((x * 0.18, z * 0.12, 2.9)), 0.6, 2.0, 3))
        y -= 0.4 * noise.noise(V((x * 0.8, z * 0.8, 4.2))) + 0.35 * math.sin(z * 1.3 + 2 * noise.noise(V((x * 0.1, 0, 5))))
        return (x, min(y, -4.0), z - 0.05)
    grid("절벽", cx, cs, cliff, m_rock, sc)
    grid("절벽위", cx, list(np.linspace(0, 1, 6)), lambda x, s: (x, cliff(x, 1.0)[1] - s * 60, cliff(x, 1.0)[2] + 2 * s * noise.noise(V((x * 0.03, s, 7)))), m_sh, sc)
    # 절벽 밑 굴러떨어진 바위 덩어리 (울퉁불퉁한 공)
    rng = np.random.default_rng(5)
    for k in range(160):
        x = float(rng.uniform(-100, 340)); r = float(rng.uniform(0.25, 1.1)); y = -4.6 - float(rng.uniform(0, 1.2)) - r * 0.3
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=(x, y, r * 0.35)); o = bpy.context.object; o.name = "바위"
        o.scale = (float(rng.uniform(0.8, 1.5)), float(rng.uniform(0.7, 1.2)), float(rng.uniform(0.5, 0.9))); o.rotation_euler = tuple(float(v) for v in rng.uniform(0, 3, 3))
        dm = o.modifiers.new("d", "DISPLACE"); tx = bpy.data.textures.get("바위결") or bpy.data.textures.new("바위결", "CLOUDS"); tx.noise_scale = 0.35; dm.texture = tx; dm.strength = r * 0.35
        bpy.ops.object.shade_smooth(); o.data.materials.append(m_rock)
    # 덤불·풀: Poly Haven 3D 관목 Searsia lucida(이 해안 지역 식물)·풀 grass_medium_01 (CC0) — 같은 모양을 여러 자리에 '복제 인스턴스'로 (가볍게)
    #   (처음엔 초록 공을 울퉁불퉁하게 해서 썼는데 매끈한 연두색 공처럼 보였음)
    def ph_col(name, lod="LOD1"):
        f = os.path.join(os.path.dirname(ROOT), name, f"{name}_1k.blend")
        if not os.path.exists(f):
            import subprocess, sys as _s
            subprocess.call([_s.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "폴리헤이븐_받기.py"), name, "1k"])
        with bpy.data.libraries.load(f, link=False) as (src, dst): dst.collections = [c for c in src.collections if c.endswith(lod)]
        c = dst.collections[0]
        return [o for o in c.objects if o.type == "MESH"]          # 종류별 물체 (묶음 통째로 복제하면 7종류가 한 줄로 늘어섰고, 묶음이 렌더 숨김이라 안 보였음)
    def inst(vars_, loc, rot_z, sc_):
        v_ = vars_[int(rng.integers(len(vars_)))]
        e = bpy.data.objects.new(v_.name + "_심음", v_.data); e.location = loc; e.rotation_euler = (0, 0, rot_z); e.scale = (sc_,) * 3
        sc.collection.objects.link(e); return e
    try:
        c_sh = ph_col("searsia_lucida"); c_gr = ph_col("grass_medium_01")
        def xpick():                                                       # 촬영하는 곳(달리는 구간) 근처에 70% 를 모아 심음 (넓게 흩으니 몇 그루밖에 안 보였음)
            return float(rng.uniform(-45, 120)) if rng.random() < 0.7 else float(rng.uniform(-100, 320))
        for k in range(int(opt("--덤불", "600"))):
            x = xpick(); u_ = float(rng.random())
            if u_ < 0.4: p_ = V((x, -4.0 - float(rng.uniform(0, 0.9)), 0.0)); scl = float(rng.uniform(0.7, 1.4))            # 절벽 밑
            elif u_ < 0.75: p_ = V(cliff(x, float(rng.uniform(0.05, 0.9)))) + V((0, 0.5, 0)); scl = float(rng.uniform(0.6, 1.3))   # 절벽 면 턱 (바위 밖으로 조금)
            else: p_ = V((x, cliff(x, 1.0)[1] - float(rng.uniform(0, 25)), cliff(x, 1.0)[2])); scl = float(rng.uniform(1.0, 2.0))   # 절벽 위
            inst(c_sh, p_, float(rng.uniform(0, 6.3)), scl)
        for k in range(int(opt("--풀", "900"))):
            x = xpick(); side = rng.random() < 0.6
            y = -3.0 - float(rng.uniform(0, 1.2)) if side else RY1 + 0.3 + float(rng.uniform(0, 0.6))
            inst(c_gr, V((x, y, 0.0)), float(rng.uniform(0, 6.3)), float(rng.uniform(0.6, 1.2)))
        print("  덤불·풀: Poly Haven searsia_lucida, grass_medium_01")
    except Exception as e_:
        print("  덤불 자료를 못 불러옴:", e_)
    # 바다 쪽 (사용자 2026-12-01 '우측 가드레일 없이 바다가 보이게'): 돌담·가드레일 없이 갓길 끝에서 바로 바위 낭떠러지 → 15m 아래 바다
    grid("바다쪽갓길", xs, list(np.linspace(RY1, RY1 + 0.9, 3)), lambda x, w: (x, w, 0.02 - 0.06 * ((w - RY1) / 0.9) ** 2), m_sh, sc)
    OZ = float(opt("--바다높이", "-15"))
    grid("바다낭떠러지", xs, list(np.linspace(RY1 + 0.9, 40, 16)),
         lambda x, w: (x, w, OZ * min(1.0, ((w - RY1 - 0.9) / 14) ** 0.6) + 1.8 * noise.fractal(V((x * 0.05, w * 0.07, 9)), 0.6, 2.0, 3) * min(1.0, (w - RY1 - 0.9) / 3)), m_rock, sc)
    m_sea = bpy.data.materials.new("바다"); m_sea.use_nodes = True; nt = m_sea.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.01, 0.045, 0.07, 1); b.inputs["Roughness"].default_value = 0.05
    wv = nt.nodes.new("ShaderNodeTexNoise"); wv.inputs["Scale"].default_value = 0.8; wv.inputs["Detail"].default_value = 8
    tc = nt.nodes.new("ShaderNodeTexCoord"); bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.3; bp.inputs["Distance"].default_value = 0.3
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"]); nt.links.new(wv.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 1500, OZ + 0.5)); so = bpy.context.object; so.name = "바다"; so.scale = (8000, 3000, 1); so.data.materials.append(m_sea)
    # 도로 장애물 (사용자 2026-12-01 '도로 장애물 추가'): 주황 고깔(흰 반사 띠)·줄무늬 바리케이드·떨어진 바위 — 가는 쪽 앞(점프할 곳)과 지나온 뒤쪽에
    m_cone = flat_mat("고깔", (0.85, 0.16, 0.02), 0.35); m_ref = flat_mat("반사띠", (0.9, 0.9, 0.9), 0.25); m_blk = flat_mat("검정고무", (0.02, 0.02, 0.02), 0.8)
    def cone(x, y):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, 0.02)); b_ = bpy.context.object; b_.scale = (0.36, 0.36, 0.04); b_.data.materials.append(m_blk)
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.15, radius2=0.025, depth=0.68, location=(x, y, 0.38)); c_ = bpy.context.object; c_.data.materials.append(m_cone); bpy.ops.object.shade_smooth()
        for zz, rr in ((0.30, 0.118), (0.47, 0.085)):
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=rr + 0.002, depth=0.07, location=(x, y, zz)); r_ = bpy.context.object; r_.data.materials.append(m_ref); bpy.ops.object.shade_smooth()
    m_bar = bpy.data.materials.new("바리케이드"); m_bar.use_nodes = True; ntb = m_bar.node_tree; bsb = ntb.nodes["Principled BSDF"]
    tcb = ntb.nodes.new("ShaderNodeTexCoord"); wvb = ntb.nodes.new("ShaderNodeTexWave"); wvb.wave_profile = "SAW"; wvb.inputs["Scale"].default_value = 3.0; wvb.bands_direction = "DIAGONAL"
    crb = ntb.nodes.new("ShaderNodeValToRGB"); crb.color_ramp.interpolation = "CONSTANT"; crb.color_ramp.elements[0].color = (0.9, 0.9, 0.88, 1); crb.color_ramp.elements[1].position = 0.5; crb.color_ramp.elements[1].color = (0.8, 0.05, 0.03, 1)
    ntb.links.new(tcb.outputs["Object"], wvb.inputs["Vector"]); ntb.links.new(wvb.outputs["Fac"], crb.inputs["Fac"]); ntb.links.new(crb.outputs["Color"], bsb.inputs["Base Color"]); bsb.inputs["Roughness"].default_value = 0.4
    m_wood = flat_mat("받침", (0.25, 0.25, 0.27), 0.5, 0.6)
    def barricade(x, y0, y1):
        cy = (y0 + y1) / 2; L_ = abs(y1 - y0)
        for zz in (0.55, 0.85):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x, cy, zz)); o = bpy.context.object; o.scale = (0.03, L_, 0.18); o.data.materials.append(m_bar)
        for yy in (y0 + 0.1, y1 - 0.1):
            for dx in (-0.25, 0.25):
                d_ = V((dx, 0, -0.9)); bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.02, depth=d_.length + 0.1, location=(x + dx / 2, yy, 0.47)); o = bpy.context.object
                o.rotation_euler = (0, math.atan2(dx, 0.9), 0); o.data.materials.append(m_wood)
    for x, y in ((5.0, 0.4), (8.0, -0.5), (11.0, 0.4), (14.0, -0.5), (-6.0, 0.6), (-9.5, -0.3), (-13.0, 0.5)): cone(x, y)
    barricade(22.0, -2.0, 0.2); barricade(-20.0, 0.8, 3.2)
    for x, y, r in ((3.2, -1.9, 0.22), (-3.5, -2.1, 0.3), (17.0, -1.6, 0.18), (-11.0, 2.8, 0.16)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=(x, y, r * 0.4)); o = bpy.context.object; o.scale = (1.3, 1.0, 0.7)
        dm = o.modifiers.new("d", "DISPLACE"); dm.texture = bpy.data.textures.get("바위결"); dm.strength = r * 0.4; bpy.ops.object.shade_smooth(); o.data.materials.append(m_rock)
    # 해: 360° 사진의 가장 밝은 곳 방향
    if hdr and os.path.exists(hdr):
        d = sun_from_hdr(hdr, bg_rot)
        sl = bpy.data.objects.new("해", bpy.data.lights.new("해", "SUN")); sc.collection.objects.link(sl)
        EVN = float(opt("--저녁", "0")); sl.data.energy = float(opt("--해세기", "3.0")) * (1 + 0.6 * EVN); sl.data.angle = math.radians(1.2); sl.data.color = (1.0, 0.78 - 0.33 * EVN, 0.55 - 0.4 * EVN)   # 노을(--저녁)이면 해가 붉고 세게
        sl.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        print(f"  무대 해 방향 {tuple(round(c, 2) for c in d)} (높이 {math.degrees(math.asin(d.z)):.1f}°)")
    print("  무대: 해안도로 (도로 900m, 절벽·덤불, 바다 쪽 낭떠러지, 장애물)")
