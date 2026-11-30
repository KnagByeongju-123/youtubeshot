"""무대 공간 채우기: 떠다니는 청사초롱 + 입체 홀로그램 문양(태극·연꽃·구름) — 블렌더 장면에 넣고 장마다 움직임
   (사용자 2026-11-30 '무대에는 입체의 홀로그램 문양들이 날아다니는데, 청사초롱 느낌의 공간 채움이 좋겠어' — 여자아나운서 1·4 기타 듀엣, 한옥마을 배경)
   - 청사초롱: 위 붉은 비단·아래 푸른 비단, 안에서 은은한 불빛(빛을 냄), 위아래 검은 나무 테·고리. 천천히 떠오르내리며 흔들리고 조금씩 옮겨 다님
   - 홀로그램: PIL 로 그린 빛나는 문양 그림(가장자리 번짐)을 반투명 판에 붙여 천천히 돌며 떠다님(빛은 카메라에만 보이고 장면을 비추지 않음 — 점박이 잡음 막기)
   - 자리: 두 사람(±0.8m) 얼굴을 가리지 않게 대부분 뒤·머리 위, 앞쪽은 화면 가장자리만. --카메라옆 만큼 함께 옮김(사람마다 따로 찍어 합쳐도 같은 자리)
   쓰는 곳: 기타샷.py --청사초롱 [12] --홀로그램 [6] → setup(sc, dx, n_lantern, n_holo, folder) · update(t)"""
import bpy, math, os, mathutils
import numpy as np
V = mathutils.Vector
ITEMS = []
def _emis_mat(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*color, 1); em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs[0], out.inputs["Surface"]); return m
def _lantern_mat():
    """비단: 위쪽 붉은·아래쪽 푸른, 가운데 경계는 살짝 섞임. 안에서 비치는 빛(Emission) + 얇은 비단 결(살짝 어두운 가로 줄)"""
    m = bpy.data.materials.new("청사초롱비단"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    cr = nt.nodes.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements
    el[0].position = 0.46; el[0].color = (0.05, 0.16, 0.85, 1); el[1].position = 0.54; el[1].color = (0.95, 0.08, 0.06, 1)
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -0.13; mr.inputs["From Max"].default_value = 0.13
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 14.0; wv.bands_direction = "Z"; wv.inputs["Distortion"].default_value = 0.6
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 0.22
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.6
    df = nt.nodes.new("ShaderNodeBsdfDiffuse"); ad = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tc.outputs["Object"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], cr.inputs["Fac"])
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"]); nt.links.new(cr.outputs["Color"], mx.inputs[6]); nt.links.new(wv.outputs["Color"], mx.inputs[7])
    nt.links.new(mx.outputs[2], em.inputs["Color"]); nt.links.new(mx.outputs[2], df.inputs["Color"])
    nt.links.new(em.outputs[0], ad.inputs[0]); nt.links.new(df.outputs[0], ad.inputs[1]); nt.links.new(ad.outputs[0], out.inputs["Surface"]); return m
def _lantern(i, mats):
    """청사초롱 하나: 비단 몸통(살짝 볼록한 원통) + 위아래 검은 테 + 위 고리 + 아래 붉은 술"""
    root = bpy.data.objects.new(f"청사초롱{i}", None); bpy.context.scene.collection.objects.link(root)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.085, depth=0.26); b = bpy.context.object
    for v in b.data.vertices: v.co.x *= 1 + 0.12 * (1 - (v.co.z / 0.13) ** 2); v.co.y *= 1 + 0.12 * (1 - (v.co.z / 0.13) ** 2)
    b.data.materials.append(mats["비단"]); bpy.ops.object.shade_smooth()
    parts = [b]
    for z in (0.13, -0.13):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.09, depth=0.022, location=(0, 0, z)); r = bpy.context.object; r.data.materials.append(mats["테"]); parts.append(r)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.025, minor_radius=0.004, location=(0, 0, 0.17), rotation=(math.pi / 2, 0, 0)); h = bpy.context.object; h.data.materials.append(mats["테"]); parts.append(h)
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.012, radius2=0.03, depth=0.09, location=(0, 0, -0.19)); s_ = bpy.context.object; s_.data.materials.append(mats["술"]); parts.append(s_)
    for p in parts: p.parent = root; p.visible_shadow = False
    return root
def _holo_image(kind, path, size=512):
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = size / 2; R = size * 0.42; W = max(3, size // 90)
    gold, cyan, red, blue = (255, 205, 110, 255), (120, 230, 255, 255), (255, 80, 70, 255), (80, 140, 255, 255)
    if kind == "태극":
        d.pieslice([c - R, c - R, c + R, c + R], 180, 360, fill=red); d.pieslice([c - R, c - R, c + R, c + R], 0, 180, fill=blue)
        d.ellipse([c - R, c - R / 2, c, c + R / 2], fill=red); d.ellipse([c, c - R / 2, c + R, c + R / 2], fill=blue)
        im = im.rotate(-90); d = ImageDraw.Draw(im)
        for k in range(3): d.ellipse([c - R - 18 - 14 * k, c - R - 18 - 14 * k, c + R + 18 + 14 * k, c + R + 18 + 14 * k], outline=gold if k != 1 else cyan, width=W)
    elif kind == "연꽃":
        for k in range(8):
            a = 2 * math.pi * k / 8; pts = []
            for u in np.linspace(0, 1, 30):
                r = R * u; w = 0.42 * math.sin(math.pi * u) * R * 0.35
                pts.append((c + r * math.cos(a) - w * math.sin(a), c + r * math.sin(a) + w * math.cos(a)))
            for u in np.linspace(1, 0, 30):
                r = R * u; w = -0.42 * math.sin(math.pi * u) * R * 0.35
                pts.append((c + r * math.cos(a) - w * math.sin(a), c + r * math.sin(a) + w * math.cos(a)))
            d.line(pts + [pts[0]], fill=gold if k % 2 else cyan, width=W)
        d.ellipse([c - R * 0.16, c - R * 0.16, c + R * 0.16, c + R * 0.16], outline=gold, width=W)
    else:   # 구름무늬(소용돌이 세 개 + 이어진 꼬리)
        for k, (ox, oy, rr) in enumerate(((-0.32, 0.05, 0.28), (0.05, -0.12, 0.34), (0.38, 0.1, 0.24))):
            pts = [(c + R * ox + R * rr * (1 - u) * math.cos(4.2 * math.pi * u), c + R * oy + R * rr * (1 - u) * math.sin(4.2 * math.pi * u)) for u in np.linspace(0, 0.85, 120)]
            d.line(pts, fill=cyan if k != 1 else gold, width=W)
        d.line([(c - R * 0.9, c + R * 0.45), (c - R * 0.2, c + R * 0.35), (c + R * 0.5, c + R * 0.5), (c + R * 0.95, c + R * 0.35)], fill=cyan, width=W)
    glow = im.filter(ImageFilter.GaussianBlur(size / 40)); out = Image.alpha_composite(glow, glow); out = Image.alpha_composite(out, im)
    if kind == "태극":   # 홀로그램 느낌: 꽉 찬 면은 반쯤 비치게
        a_ = np.asarray(out).copy(); a_[..., 3] = (a_[..., 3] * 0.4).astype(np.uint8); out = Image.fromarray(a_)
    out.save(path); return path
def _holo_mat(img_path, strength=1.6):
    m = bpy.data.materials.new("홀로그램"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial")
    ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load(img_path)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = strength; tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    lp = nt.nodes.new("ShaderNodeLightPath"); mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ti.outputs["Color"], em.inputs["Color"]); nt.links.new(ti.outputs["Alpha"], mul.inputs[0]); nt.links.new(lp.outputs["Is Camera Ray"], mul.inputs[1])
    nt.links.new(mul.outputs[0], mx.inputs["Fac"]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m
def setup(sc, dx=0.0, n_lantern=12, n_holo=6, folder="/tmp", seed=5):
    rng = np.random.default_rng(seed)
    mats = {"비단": _lantern_mat(), "테": bpy.data.materials.new("초롱테"), "술": _emis_mat("초롱술", (0.7, 0.04, 0.04), 0.4)}
    mats["테"].use_nodes = True; _b = mats["테"].node_tree.nodes["Principled BSDF"]   # 금빛 테 (사용자 2026-11-30 '고급스럽게')
    _b.inputs["Base Color"].default_value = (0.83, 0.62, 0.28, 1); _b.inputs["Metallic"].default_value = 1.0; _b.inputs["Roughness"].default_value = 0.3
    # 자리: (x, y(+ 뒤), z) — 사람 자리 x ±0.8, 얼굴 높이 1.3~1.6 은 사람 근처(|x∓0.8|<0.45, y<0.6)에 두지 않음
    spots = []
    tries = 0
    while len(spots) < n_lantern and tries < 2000:
        tries += 1
        x = rng.uniform(-2.9, 2.9); y = rng.uniform(-1.6, 3.2); z = rng.uniform(0.9, 2.6)
        front = y < 0.2
        if front and abs(x) < 1.75: continue                                        # 앞쪽은 화면 가장자리만
        if any(abs(x - px) < 0.5 for px in (-0.8, 0.8)) and y < 0.8 and z < 2.15: continue   # 사람·기타 근처 비움
        if any((V((x, y, z)) - V(s)).length < 0.7 for s in spots): continue
        spots.append((x, y, z))
    for i, (x, y, z) in enumerate(spots):
        o = _lantern(i, mats); sc_ = rng.uniform(0.85, 1.25) * (0.8 if y > 2.0 else 1.0); o.scale = (sc_, sc_, sc_)
        ITEMS.append(("초롱", o, V((x + dx, y, z)), rng.uniform(0, 6.28), rng.uniform(0.25, 0.45), rng.uniform(0.04, 0.09)))
    kinds = ["태극", "연꽃", "구름"]; imgs = {k: _holo_image(k, os.path.join(folder, f"_홀로그램_{k}.png")) for k in kinds}
    hm = {k: _holo_mat(p) for k, p in imgs.items()}
    hs = [(0.0, 1.8, 2.05), (-1.9, 1.2, 1.9), (1.9, 1.4, 1.75), (-0.9, 2.8, 2.5), (2.6, -1.2, 2.2), (-2.6, -1.0, 1.15)][:n_holo]
    for i, (x, y, z) in enumerate(hs):
        k = kinds[i % 3]; bpy.ops.mesh.primitive_plane_add(size=0.5 if y > 0 else 0.4); p = bpy.context.object; p.name = f"홀로그램{i}_{k}"
        p.data.materials.append(hm[k]); p.visible_shadow = False
        ITEMS.append(("홀로", p, V((x + dx, y, z)), rng.uniform(0, 6.28), rng.uniform(0.15, 0.3), rng.uniform(0.05, 0.1)))
    update(0.0); print(f"  무대장식: 청사초롱 {len(spots)}개, 홀로그램 {len(hs)}개")
def update(t):
    for kind, o, p0, ph, sp, amp in ITEMS:
        drift = V((0.25 * math.sin(0.11 * t + ph), 0.15 * math.sin(0.07 * t + 2 * ph), amp * math.sin(sp * t * 2 + ph)))
        o.location = p0 + drift
        if kind == "초롱":
            o.rotation_euler = (0.06 * math.sin(0.9 * t + ph), 0.06 * math.cos(0.7 * t + ph), 0.25 * t * sp + ph)
        else:   # 홀로그램: 카메라를 대체로 보며 천천히 기울고 돎 (입체감)
            o.rotation_euler = (math.pi / 2 + 0.5 * math.sin(0.23 * t + ph), 0.35 * math.sin(0.17 * t + 2 * ph), 0.6 * math.sin(0.13 * t + ph))
