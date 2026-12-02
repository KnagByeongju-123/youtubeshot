"""블렌더로 만든 '바닷가 절벽 오솔길' 무대 (사용자 2026-12-01 참고 사진: 절벽 위 좁은 시골길, 양옆 풀밭·나무 울타리 기둥, 왼쪽 아래 바다·바위섬, 갈매기, 낮은 해 역광 노을)
  · 길: 폭 3.2m 아스팔트(asphalt_02, 짙게), 완만한 S자로 굽이침(롱보드 카빙용) — 가운데 선 yc(x), 인물은 x=0 근처
  · 바다 쪽(+Y): 풀 갓길 → 나무 울타리 → 풀 덮인 절벽 끝 → 35m 아래 바다, 앞뒤로 툭 튀어나온 곶(절벽)과 바위섬
  · 뭍 쪽(-Y): 풀 언덕이 완만하게 올라감, 울타리
  · 풀·덤불: Poly Haven 3D grass_medium_01·searsia_lucida, 땅 질감 leafy_grass, 바위 rock_face_03 — 모두 CC0
  · 하늘: --가을 the_sky_is_on_fire(노을) — 해가 앞쪽(가는 쪽, 바다 쪽으로 조금)에 오게 하늘을 돌려서 돌려줌
불러 쓰기(기타샷.py --무대 절벽오솔길): rot = ns['build'](sc, opt, bg_rot, hdr) → 기타샷이 하늘을 그 각도로 돌림
"""
import bpy, math, os
import numpy as np
from mathutils import Vector as V, noise

_HERE = os.path.dirname(os.path.abspath(__file__))
_base = {"__file__": os.path.join(_HERE, "해안도로무대.py")}
exec(open(os.path.join(_HERE, "해안도로무대.py"), encoding="utf-8").read().split("\ndef build(")[0], _base)   # 질감 받기·재질·격자 도구를 같이 씀
fetch, tex_mat, flat_mat, grid, mesh_obj, sun_from_hdr = (_base[k] for k in ("fetch", "tex_mat", "flat_mat", "grid", "mesh_obj", "sun_from_hdr"))
_base["TEX"].update({"leafy_grass": 2.5, "bark_brown_02": 1.0})

RW = 1.6                                                                   # 길 반폭


def yc(x):                                                                 # 길 가운데 (완만한 S자, x=0 근처는 거의 곧게)
    x = np.asarray(x, float)
    return 3.2 * np.sin(2 * np.pi * x / 140.0) * np.clip(np.abs(x) / 25.0, 0, 1) ** 1.5


def ground_z(x, y):                                                        # 길 위 높이 (가운데가 3cm 볼록) — 보드·인물을 이 높이에 (0 에 두면 바퀴가 반쯤 묻혔음, 사용자 2026-12-02)
    w = float(y) - float(yc(x))
    return 0.03 * max(0.0, 1 - (w / RW) ** 2) if abs(w) <= RW else 0.0


def coast(x):                                                              # 절벽 끝(바다 쪽 땅 끝) y — 앞뒤로 곶이 튀어나옴
    x = np.asarray(x, float)
    return yc(x) + RW + 3.2 + 70 * np.exp(-((x - 230) / 60.0) ** 2) + 45 * np.exp(-((x + 200) / 55.0) ** 2) + 3 * np.sin(x / 23.0)


def build(sc, opt, bg_rot=0.0, hdr=None):
    rng = np.random.default_rng(11)
    X0, X1 = -450.0, 600.0
    m_road = tex_mat("asphalt_02", tint=(0.55, 0.55, 0.58), bump=0.5)
    # 초록 풀밭 (직접 만든 재질 — leafy_grass 질감은 마른 낙엽이라 모래색으로 보였음): 큰 얼룩(짙은·밝은 초록·누런 풀) + 잔결 범프
    m_grass = bpy.data.materials.new("풀밭"); m_grass.use_nodes = True; ng = m_grass.node_tree; bg_ = ng.nodes["Principled BSDF"]
    tcg = ng.nodes.new("ShaderNodeTexCoord"); n1 = ng.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.08; n1.inputs["Detail"].default_value = 6
    crg = ng.nodes.new("ShaderNodeValToRGB"); el = crg.color_ramp.elements
    el[0].position = 0.3; el[0].color = (0.035, 0.085, 0.015, 1); el[1].position = 0.75; el[1].color = (0.16, 0.2, 0.045, 1); e2 = el.new(0.55); e2.color = (0.075, 0.14, 0.025, 1)
    n2 = ng.nodes.new("ShaderNodeTexVoronoi"); n2.inputs["Scale"].default_value = 90.0; bpg = ng.nodes.new("ShaderNodeBump"); bpg.inputs["Strength"].default_value = 0.6
    for o_, i_ in ((tcg.outputs["Object"], n1.inputs["Vector"]), (n1.outputs["Fac"], crg.inputs["Fac"]), (crg.outputs["Color"], bg_.inputs["Base Color"]),
                   (tcg.outputs["Object"], n2.inputs["Vector"]), (n2.outputs["Distance"], bpg.inputs["Height"]), (bpg.outputs["Normal"], bg_.inputs["Normal"])): ng.links.new(o_, i_)
    bg_.inputs["Roughness"].default_value = 0.85
    if "Specular IOR Level" in bg_.inputs: bg_.inputs["Specular IOR Level"].default_value = 0.2           # (광택 sheen 은 노을빛에 하얗게 바랬음)
    m_rock = tex_mat("rock_face_03", tint=(0.5, 0.48, 0.46), bump=2.0, sat=0.3)
    xs = list(np.arange(X0, X1 + 0.1, 2.0))
    # 길
    grid("오솔길", xs, list(np.linspace(-RW, RW, 7)), lambda x, w: (x, float(yc(x)) + w, 0.03 * (1 - (w / RW) ** 2)), m_road, sc)
    # 뭍 쪽 풀 언덕 (길 가장자리에서 서서히 올라가 25m 쯤)
    def hill(x, u):                                                        # u: 0 = 길 가장자리 ~ 1 = 320m 뒤 — 높이 80m 쯤까지 (하늘 사진 속 도시 건물을 가림)
        d = 320 * u ** 1.8; y = float(yc(x)) - RW - d
        h = 0.02 + 0.3 * max(0.0, d - 1.2) * (0.7 + 0.3 * noise.noise(V((x * 0.01, 1.0, 0)))) + 1.5 * noise.fractal(V((x * 0.03, d * 0.05, 3)), 0.6, 2.0, 3) * min(1.0, d / 5)
        h += 35 * max(0.0, noise.fractal(V((x * 0.004, d * 0.006, 9)), 0.5, 2.0, 3)) * min(1.0, d / 80)
        return (x, y, min(h, 95.0))
    grid("뭍언덕", xs, list(np.linspace(0, 1, 46)), hill, m_grass, sc)
    # 먼 산 (뭍 쪽·앞뒤로 둘러 수평선 위 도시 사진을 가림, 바다 쪽 +Y 는 비움) — 멀수록 푸른 안개빛
    m_far = flat_mat("먼산", (0.16, 0.19, 0.22), 0.95)
    txm = bpy.data.textures.get("산결") or bpy.data.textures.new("산결", "CLOUDS"); txm.noise_scale = 0.35
    for k in range(40):
        az = float(rng.uniform(-math.pi, math.pi))
        if 0.25 < az < 2.9: continue                                      # 바다 쪽
        dist = float(rng.uniform(1500, 2800)); hgt = float(rng.uniform(150, 380)) * dist / 1800
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1, location=(dist * math.cos(az), dist * math.sin(az), -hgt * 0.15))
        mo = bpy.context.object; mo.name = "먼산"; mo.scale = (hgt * float(rng.uniform(1.4, 2.2)), hgt * float(rng.uniform(1.4, 2.2)), hgt)
        dm = mo.modifiers.new("d", "DISPLACE"); dm.texture = txm; dm.strength = 0.25; dm.texture_coords = "LOCAL"
        bpy.ops.object.shade_smooth(); mo.data.materials.append(m_far)
    # 바다 쪽: 풀 땅 → 절벽 끝 → 아래로 떨어지는 바위 절벽 → 바다
    OZ = -35.0
    def seaside(x, u):                                                     # u: 0 = 길 가장자리, 0~0.55 = 풀 땅(절벽 끝까지), 0.55~1 = 절벽 면
        y0 = float(yc(x)) + RW; c = float(coast(x))
        if u <= 0.55:
            t = u / 0.55; y = y0 + (c - y0) * t
            return (x, y, 0.02 + 0.6 * t ** 2 * (0.5 + 0.5 * noise.noise(V((x * 0.05, 7, 0)))))
        t = (u - 0.55) / 0.45; y = c + 6 * t ** 0.7 + 2.5 * noise.fractal(V((x * 0.06, t * 3, 5)), 0.6, 2.0, 3) * t
        return (x, y, 0.4 - (0.4 - OZ - 1) * (t ** 1.3))
    us = list(np.r_[np.linspace(0, 0.55, 14), np.linspace(0.58, 1, 18)])
    o = grid("바다쪽", xs, us, seaside, m_grass, sc); o.data.materials.append(m_rock)
    for p in o.data.polygons:                                              # 가파른 면 = 바위, 평평한 면 = 풀
        if p.normal.z < 0.55: p.material_index = 1
    # 바다
    m_sea = bpy.data.materials.new("바다"); m_sea.use_nodes = True; nt = m_sea.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.01, 0.035, 0.05, 1); b.inputs["Roughness"].default_value = 0.07
    wv = nt.nodes.new("ShaderNodeTexNoise"); wv.inputs["Scale"].default_value = 0.35; wv.inputs["Detail"].default_value = 8
    tc = nt.nodes.new("ShaderNodeTexCoord"); bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.4
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"]); nt.links.new(wv.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 1500, OZ)); so = bpy.context.object; so.name = "바다"; so.scale = (9000, 3000, 1); so.data.materials.append(m_sea)
    # 바위섬 (곶 앞 바다에 솟은 돌기둥)
    tx = bpy.data.textures.get("바위결") or bpy.data.textures.new("바위결", "CLOUDS"); tx.noise_scale = 0.6
    for cx_, n_ in ((230, 6), (-200, 4), (120, 2)):
        for k in range(n_):
            x = cx_ + float(rng.uniform(-45, 45)); y = float(coast(x)) + float(rng.uniform(12, 45)); hgt = float(rng.uniform(18, 42)); r = float(rng.uniform(3, 7))
            bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=r, radius2=r * rng.uniform(0.3, 0.6), depth=hgt, location=(x, y, OZ + hgt / 2 - 1)); st = bpy.context.object; st.name = "바위섬"
            sub = st.modifiers.new("s", "SUBSURF"); sub.levels = 2; dm = st.modifiers.new("d", "DISPLACE"); dm.texture = tx; dm.strength = r * 0.5
            st.data.materials.append(m_rock)
    # 나무 울타리: 길 양옆 기둥(3m 마다, 조금씩 기울고 높이가 다름) + 철사 두 줄
    m_post = tex_mat("bark_brown_02", tint=(0.55, 0.5, 0.45), bump=1.0)
    m_wire = flat_mat("철사", (0.35, 0.35, 0.36), 0.4, 0.8)
    for side in (-1, 1):
        off = RW + 0.55; pts = []
        for x in np.arange(-80.0, 160.1, 3.0):
            y = float(yc(x)) + side * (off + float(rng.uniform(-0.08, 0.08))); hh = float(rng.uniform(1.0, 1.25))
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=float(rng.uniform(0.055, 0.075)), depth=hh + 0.3, location=(x, y, (hh - 0.3) / 2)); p_ = bpy.context.object; p_.name = "울타리기둥"
            p_.rotation_euler = (float(rng.normal(0, 0.05)), float(rng.normal(0, 0.05)), float(rng.uniform(0, 3))); p_.data.materials.append(m_post); pts.append((x, y))
        for zz in (0.55, 0.95):
            cu = bpy.data.curves.new("철사", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.004; spl = cu.splines.new("POLY"); spl.points.add(len(pts) - 1)
            for i, (x, y) in enumerate(pts):
                sag = 0.0 if i % 1 else 0.0
                spl.points[i].co = (x, y, zz + sag, 1)
            wo = bpy.data.objects.new("철사", cu); sc.collection.objects.link(wo); cu.materials.append(m_wire)
    # 풀·관목 (길 양옆, 언덕, 절벽 위) — 촬영 구간에 몰아서
    try:
        def ph_meshes(name):
            f = os.path.join(_HERE, "..", "models", "polyhaven", name, f"{name}_1k.blend")
            if not os.path.exists(f):
                import subprocess, sys as _s
                subprocess.call([_s.executable, "-I", os.path.join(_HERE, "폴리헤이븐_받기.py"), name, "1k"])
            with bpy.data.libraries.load(f, link=False) as (src, dst): dst.collections = [c for c in src.collections if c.endswith("LOD1")]
            return [o for o in dst.collections[0].objects if o.type == "MESH"]
        gr = ph_meshes("grass_medium_01"); sh = ph_meshes("searsia_lucida")
        def plant(vars_, loc, sc_):
            v_ = vars_[int(rng.integers(len(vars_)))]; e = bpy.data.objects.new("풀", v_.data); e.location = loc; e.rotation_euler = (0, 0, float(rng.uniform(0, 6.3))); e.scale = (sc_,) * 3
            sc.collection.objects.link(e)
        for k in range(int(opt("--풀", "6000"))):
            x = float(rng.uniform(-40, 110)) if rng.random() < 0.8 else float(rng.uniform(-150, 300))
            side = rng.random()
            if side < 0.35: y = float(yc(x)) - RW - float(rng.uniform(0.05, 6)); z = hill(x, ((float(yc(x)) - RW - y) / 60) ** (1 / 1.4))[2]
            elif side < 0.8: y = float(yc(x)) + RW + float(rng.uniform(0.05, float(coast(x)) - float(yc(x)) - RW)); z = 0.05
            else: continue
            plant(gr, (x, y, z), float(rng.uniform(1.0, 1.8)))
        for k in range(int(opt("--덤불", "120"))):
            x = float(rng.uniform(-60, 200)); u = float(rng.uniform(0.1, 0.6)); p_ = hill(x, u); plant(sh, p_, float(rng.uniform(0.8, 1.6)))
        print("  무대 풀·덤불: grass_medium_01, searsia_lucida")
    except Exception as e_:
        print("  풀 자료를 못 불러옴:", e_)
    # 갈매기 (앞쪽 하늘에 흩어져 날아감)
    m_gull = flat_mat("갈매기", (0.85, 0.85, 0.83), 0.6); m_gull_t = flat_mat("갈매기끝", (0.12, 0.12, 0.13), 0.6)
    for k in range(int(opt("--갈매기", "70"))):                              # 앞쪽(+X)과 뒤쪽(-X) 하늘 모두, 가까운 것은 크게 보이게
        x = float(rng.uniform(3, 60)) * (1 if rng.random() < 0.65 else -1); y = float(yc(x)) + float(rng.uniform(-5, 22)); z = float(rng.uniform(2.0, 14)); sp = float(rng.uniform(0.9, 1.3)); fl = float(rng.uniform(-0.6, 0.6))
        vs = [(0.0, -0.16, 0.0), (0.0, 0.14, 0.0), (0.42 * sp, -0.02, 0.06 + 0.1 * fl), (-0.42 * sp, -0.02, 0.06 + 0.1 * fl), (0.85 * sp, 0.06, -0.05 + 0.2 * fl), (-0.85 * sp, 0.06, -0.05 + 0.2 * fl)]
        fs = [(0, 2, 1), (0, 1, 3), (2, 4, 1), (3, 1, 5)]
        g = mesh_obj("갈매기", vs, fs, m_gull, sc, smooth=False); g.data.materials.append(m_gull_t)
        for p in g.data.polygons:
            if 4 in p.vertices or 5 in p.vertices: p.material_index = 1
        g.location = (x, y, z); g.rotation_euler = (float(rng.normal(0, 0.15)), float(rng.normal(0, 0.2)), float(rng.uniform(-0.6, 0.6)) + math.pi / 2)
        g.scale = (float(opt("--갈매기크기", "0.75")),) * 3
    # 하늘 사진 속 건물·가로등 지우기: 뭍 쪽(-Y)·뒤쪽은 수평선 위 --하늘가림° 아래를 그 높이의 하늘색으로 (바다 쪽 노을·해는 그대로)
    wd = sc.world
    if wd is not None and wd.use_nodes:
        nt = wd.node_tree; N_, L_ = nt.nodes, nt.links
        mp = next((n for n in N_ if n.type == "MAPPING"), None); tcw = next((n for n in N_ if n.type == "TEX_COORD"), None)
        if mp is not None and tcw is not None:
            sep = N_.new("ShaderNodeSeparateXYZ"); L_.new(tcw.outputs["Generated"], sep.inputs[0])
            def mth(op, x_, y_=None, clamp=False):
                n = N_.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
                for i_, v_ in enumerate((x_, y_)):
                    if v_ is None: continue
                    if isinstance(v_, float): n.inputs[i_].default_value = v_
                    else: L_.new(v_, n.inputs[i_])
                return n.outputs[0]
            zc_ = math.sin(math.radians(float(opt("--하늘가림", "14"))))
            land = mth("MULTIPLY", mth("SUBTRACT", 0.15, sep.outputs["Y"]), 4.0, True)          # -Y(뭍)일수록 1, 바다 쪽 0
            back = mth("MULTIPLY", mth("SUBTRACT", -0.3, sep.outputs["X"]), 3.0, True)          # 뒤쪽(-X)도
            w_ = mth("MAXIMUM", land, back)
            # 가림 = w × (z 가 zc 아래일수록 1) → 그 자리는 사진의 'zc 바로 위 하늘' 평균색 (사진을 늘이면 세로 줄무늬가 생겼음)
            zl = mth("DIVIDE", mth("SUBTRACT", zc_ + 0.02, sep.outputs["Z"]), 0.05, True)
            fac = mth("MULTIPLY", w_, zl)
            el0 = math.asin(zc_)
            for env in [n for n in N_ if n.type == "TEX_ENVIRONMENT" and n.image is not None]:
                im_ = env.image; W_, H_ = im_.size; px = np.empty(W_ * H_ * 4, np.float32); im_.pixels.foreach_get(px); px = px.reshape(H_, W_, 4)
                r0 = int((0.5 + (el0 + math.radians(2)) / math.pi) * H_); r1 = int((0.5 + (el0 + math.radians(7)) / math.pi) * H_)
                cm = px[r0:max(r1, r0 + 1), :, :3].reshape(-1, 3).mean(0)
                for lk in [l for l in L_ if l.from_node == env and l.from_socket.name == "Color"]:
                    to_ = lk.to_socket; L_.remove(lk)
                    mx = N_.new("ShaderNodeMix"); mx.data_type = "RGBA"; L_.new(fac, mx.inputs["Factor"]); L_.new(env.outputs["Color"], mx.inputs[6]); mx.inputs[7].default_value = (*[float(c) for c in cm], 1)
                    L_.new(mx.outputs[2], to_)
                print(f"  하늘 가림색 ({env.image.name}): {np.round(cm, 3)}")
            print("  하늘 사진: 뭍 쪽·뒤쪽 수평선 아래 지움")
    # 하늘을 돌려 해가 앞쪽(가는 쪽 +X, 바다 쪽으로 --해방향°)에 오게 → 그 각도로 해 빛
    new_rot = bg_rot
    if hdr and os.path.exists(hdr):
        d0 = sun_from_hdr(hdr, 0.0); az0 = math.atan2(d0.y, d0.x); az_t = math.radians(float(opt("--해방향", "20")))
        new_rot = az0 - az_t; d = sun_from_hdr(hdr, new_rot)
        sl = bpy.data.objects.new("해", bpy.data.lights.new("해", "SUN")); sc.collection.objects.link(sl)
        sl.data.energy = float(opt("--해세기", "4.5")); sl.data.angle = math.radians(1.5); sl.data.color = (1.0, 0.62, 0.36)
        sl.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        print(f"  무대 해 방향 {tuple(round(c, 2) for c in d)} (높이 {math.degrees(math.asin(max(-1, min(1, d.z)))):.1f}°)")
    print("  무대: 바닷가 절벽 오솔길 (S자 길, 풀 언덕, 울타리, 절벽·곶·바위섬, 갈매기)")
    return new_rot
