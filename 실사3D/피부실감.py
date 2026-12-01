"""GLB 사람 모델의 피부를 실제 사람처럼 (블렌더 Cycles 재질만 바꿈, 모델 파일은 그대로) — 사용자 2026-12-01 여자아나운서1 '피부를 더 사람답게'
AI 메시 모델은 피부·옷이 한 장의 그림(재질 하나)이라, 그림 색으로 피부 칸만 골라(살구색) 그 부분에만:
  ① 속살 빛 번짐(서브서피스) — 빛이 살 속으로 조금 들어갔다 나와 붉은 기가 돌고 부드러워짐 (플라스틱·인형 느낌을 없애는 핵심)
  ② 모공·잔결(아주 작은 울퉁불퉁) — 3D 공간 노이즈라 조각난 그림 이음매와 상관없이 고르게
  ③ 피부 결 광택 — 매끈한 고른 반사 대신 0.4~0.55 사이로 얼룩진 거칠기 (코·이마는 살짝 번들)
  ④ 아주 옅은 색 얼룩(붉은 기·노란 기) — 한 가지 색으로 칠한 듯한 느낌을 깸
다른 촬영 도구에서: import 실사3D.피부실감 대신 `exec(open('실사3D/피부실감.py').read().split('# ---- 시험 촬영 ----')[0])` 뒤 apply_skin(세기)
시험 사진: .bpy_venv/bin/python -I 실사3D/피부실감.py <인물.glb> <결과폴더> [--세기 1.0] [--샘플 64] [--크기 1024x1024]
  → 전_얼굴.png·후_얼굴.png·전_상반신.png·후_상반신.png
"""
import bpy, sys, os


def _skin_mask_nodes(nt, col_out):
    """그림 색(RGB) → 피부일수록 1 (살구색: R 밝고, R>G>B, 붉은 기 알맞음). 남색 옷·검은 머리·흰 셔츠는 0"""
    N, L = nt.nodes, nt.links
    sep = N.new("ShaderNodeSeparateColor"); L.new(col_out, sep.inputs[0])
    def m(op, a, b, clamp=False):
        n = N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if isinstance(v, float): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    R, G, B = sep.outputs[0], sep.outputs[1], sep.outputs[2]
    rb = m("SUBTRACT", R, B)                                   # 붉은 기 (선형 색 공간)
    c1 = m("MULTIPLY", m("SUBTRACT", rb, 0.04), 12.0, True)    # R-B 가 충분 (흰 셔츠·회색 빠짐)
    c2 = m("MULTIPLY", m("SUBTRACT", 0.72, rb), 6.0, True)     # 너무 새빨간 것(입술 안쪽 등)은 약하게
    c3 = m("MULTIPLY", m("SUBTRACT", R, 0.12), 8.0, True)      # 밝기 (갈색 머리·남색 옷 빠짐)
    c4 = m("MULTIPLY", m("SUBTRACT", G, m("MULTIPLY", B, 1.05)), 25.0, True)   # G>B (남색·보라 빠짐)
    c5 = m("MULTIPLY", m("SUBTRACT", m("DIVIDE", G, m("MAXIMUM", R, 0.001)), 0.30), 8.0, True)  # 머리카락(갈색, G/R 낮음) 빠짐
    return m("MULTIPLY", m("MULTIPLY", m("MULTIPLY", c1, c2), m("MULTIPLY", c3, c4)), c5)


def apply_skin(strength=1.0, mats=None):
    """그림을 쓰는 Principled 재질마다 피부 칸에 실감 효과를 덧붙임. strength 0~1.5"""
    done = 0
    for mat in (mats or bpy.data.materials):
        if not mat.use_nodes: continue
        nt = mat.node_tree; N, L = nt.nodes, nt.links
        bs = next((n for n in N if n.type == "BSDF_PRINCIPLED"), None)
        if bs is None or not bs.inputs["Base Color"].is_linked: continue
        col_out = bs.inputs["Base Color"].links[0].from_socket
        if "피부마스크" in N: continue
        sk = _skin_mask_nodes(nt, col_out)
        mk = N.new("ShaderNodeMath"); mk.name = "피부마스크"; mk.operation = "MULTIPLY"; mk.use_clamp = True
        L.new(sk, mk.inputs[0]); mk.inputs[1].default_value = 1.0
        mask = mk.outputs[0]
        tc = N.new("ShaderNodeTexCoord")
        # ④ 옅은 색 얼룩: 큰 노이즈로 붉은 기·노란 기를 조금씩
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 18.0; nz.inputs["Detail"].default_value = 3.0
        L.new(tc.outputs["Object"], nz.inputs["Vector"])
        ramp = N.new("ShaderNodeValToRGB"); L.new(nz.outputs["Fac"], ramp.inputs[0])
        ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[0].color = (1.0, 0.93, 0.90, 1)   # 붉은 기
        ramp.color_ramp.elements[1].position = 0.65; ramp.color_ramp.elements[1].color = (1.0, 0.99, 0.95, 1)   # 노란 기
        mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
        fac = N.new("ShaderNodeMath"); fac.operation = "MULTIPLY"; L.new(mask, fac.inputs[0]); fac.inputs[1].default_value = 0.6 * strength
        L.new(fac.outputs[0], mul.inputs["Factor"]); L.new(col_out, mul.inputs[6]); L.new(ramp.outputs["Color"], mul.inputs[7])
        L.new(mul.outputs[2], bs.inputs["Base Color"])
        # ① 속살 빛 번짐
        sw = N.new("ShaderNodeMath"); sw.operation = "MULTIPLY"; L.new(mask, sw.inputs[0]); sw.inputs[1].default_value = min(1.0, 0.35 * strength)
        L.new(sw.outputs[0], bs.inputs["Subsurface Weight"])
        bs.subsurface_method = "RANDOM_WALK_SKIN"
        bs.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.20)
        bs.inputs["Subsurface Scale"].default_value = 0.006     # 미터 단위 (살 속 6mm 쯤)
        if "Subsurface IOR" in bs.inputs: bs.inputs["Subsurface IOR"].default_value = 1.4
        # ③ 피부 결 광택: 원래 거칠기(그림)와 피부 거칠기를 마스크로 섞음
        nr = N.new("ShaderNodeTexNoise"); nr.inputs["Scale"].default_value = 60.0; nr.inputs["Detail"].default_value = 2.0
        L.new(tc.outputs["Object"], nr.inputs["Vector"])
        rr = N.new("ShaderNodeMapRange"); L.new(nr.outputs["Fac"], rr.inputs[0]); rr.inputs[3].default_value = 0.40; rr.inputs[4].default_value = 0.56
        rmix = N.new("ShaderNodeMix"); rmix.data_type = "FLOAT"; L.new(mask, rmix.inputs["Factor"])
        if bs.inputs["Roughness"].is_linked: L.new(bs.inputs["Roughness"].links[0].from_socket, rmix.inputs[2])
        else: rmix.inputs[2].default_value = bs.inputs["Roughness"].default_value
        L.new(rr.outputs[0], rmix.inputs[3]); L.new(rmix.outputs[0], bs.inputs["Roughness"])
        if "Specular IOR Level" in bs.inputs:
            sp = N.new("ShaderNodeMix"); sp.data_type = "FLOAT"; L.new(mask, sp.inputs["Factor"])
            sp.inputs[2].default_value = bs.inputs["Specular IOR Level"].default_value; sp.inputs[3].default_value = 0.42
            L.new(sp.outputs[0], bs.inputs["Specular IOR Level"])
        # ② 모공·잔결: 아주 작은 노이즈 두 겹을 범프로 (원래 노멀 그림 위에)
        p1 = N.new("ShaderNodeTexNoise"); p1.inputs["Scale"].default_value = 2200.0; p1.inputs["Detail"].default_value = 1.0
        p2 = N.new("ShaderNodeTexVoronoi"); p2.inputs["Scale"].default_value = 1400.0
        for p in (p1, p2): L.new(tc.outputs["Object"], p.inputs["Vector"])
        pm = N.new("ShaderNodeMath"); pm.operation = "ADD"; L.new(p1.outputs["Fac"], pm.inputs[0]); L.new(p2.outputs["Distance"], pm.inputs[1])
        bump = N.new("ShaderNodeBump"); bump.inputs["Distance"].default_value = 0.00025
        st = N.new("ShaderNodeMath"); st.operation = "MULTIPLY"; L.new(mask, st.inputs[0]); st.inputs[1].default_value = 0.35 * strength
        L.new(st.outputs[0], bump.inputs["Strength"]); L.new(pm.outputs[0], bump.inputs["Height"])
        if bs.inputs["Normal"].is_linked: L.new(bs.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
        L.new(bump.outputs["Normal"], bs.inputs["Normal"])
        done += 1
    print(f"  피부 실감: 재질 {done}개 (세기 {strength})")
    return done


# ---- 시험 촬영 ----
if __name__ == "__main__":
    import mathutils
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    glb, out = a[0], a[1]; os.makedirs(out, exist_ok=True)
    def opt(k, d): return a[a.index(k) + 1] if k in a else d
    S = float(opt("--세기", "1.0")); SPP = int(opt("--샘플", "64")); W, H = map(int, opt("--크기", "1024x1024").split("x"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Base Contrast"
    wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True
    wd.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.64, 0.68, 1); wd.node_tree.nodes["Background"].inputs[1].default_value = 0.35
    bpy.ops.import_scene.gltf(filepath=glb)
    objs = [o for o in sc.objects if o.type == "MESH"]
    zt = max((o.matrix_world @ mathutils.Vector(c)).z for o in objs for c in o.bound_box)
    fz = zt - 0.15                                    # 눈 높이 (머리 꼭대기 15cm 아래)
    def light(name, loc, energy, size, color=(1, 1, 1)):
        l = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA")); l.data.energy = energy; l.data.size = size; l.data.color = color
        l.location = loc; l.rotation_euler = (mathutils.Vector((0, 0, fz)) - mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(l)
    light("key", (-0.9, -1.4, fz + 0.6), float(opt("--빛", "90")), 1.0, (1.0, 0.96, 0.9))     # 왼쪽 위 큰 부드러운 빛
    light("fill", (1.2, -1.2, fz), float(opt("--빛", "90")) * 0.3, 1.5, (0.9, 0.95, 1.0))
    light("rim", (0.6, 1.2, fz + 0.5), 120, 0.8)                         # 뒤에서 머리·어깨 테두리
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    shots = {"얼굴": ((0, -0.80, fz + 0.0), (0, 0, fz - 0.06), 85), "상반신": ((0, -1.9, fz - 0.15), (0, 0, fz - 0.28), 70)}
    def render(tag):
        for k, (p, t, lens) in shots.items():
            cam.location = p; cam.data.lens = lens
            cam.rotation_euler = (mathutils.Vector(t) - mathutils.Vector(p)).to_track_quat("-Z", "Y").to_euler()
            sc.render.filepath = os.path.join(out, f"{tag}_{k}.png"); bpy.ops.render.render(write_still=True); print("  찍음", sc.render.filepath)
    if "--후만" not in a: render("전")
    apply_skin(S); render("후")
