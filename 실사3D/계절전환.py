"""계절 전환 (사용자 2026-12-07 「꽃밭 소풍」 '가을 사진을 번갈아 다른 느낌으로' → '계절이 서서히 바뀜' · '가을 장면은 분위기 다르게'):
   우주돔 꽃 들판 무대가 --계절 16,24 (초) 동안 봄 → 가을로 천천히 물듦. 기타샷.py 가 build() 를 부르고, 영상의 장마다 update(t) 를 부름.
   · 하늘 돔: --하늘그림2 <가을 어안 그림> 을 같은 자리(UV)에 겹쳐 두 그림을 섞음
   · 꽃·풀·줄기·풀 바닥: 자리마다 다른 때(노이즈 무늬)에 단풍빛·마른 풀빛으로 — 한꺼번에가 아니라 군데군데 번져 감
   · 바닥 낙엽: --낙엽바닥 9000 장이 하나씩 나타나 쌓임(잎마다 나타나는 때가 다름), 풀은 조금 눕고(키 0.75배) 꽃은 조금 시듦(0.85배)
   · 햇빛: 따뜻하고 낮은 가을빛으로, 옷: --옷물2 "suit=7A4A32;bootie=4A2E20" 로 크림색 → 가을빛
   · 공중 낙엽: --떨어지는잎 70 장이 전환이 시작되면 바람에 날려 떨어짐"""
import bpy, bmesh, math, random
from mathutils import Vector as V, Matrix as M

AUTUMN = {   # 재질 이름 앞부분 → 가을 색
    "꽃_양귀비": (0.36, 0.07, 0.015), "꽃_데이지": (0.62, 0.50, 0.30), "꽃_노랑": (0.85, 0.32, 0.02), "꽃_분홍": (0.38, 0.05, 0.06),
    "꽃_라벤더": (0.20, 0.09, 0.05), "꽃_가운데": (0.35, 0.18, 0.04), "꽃_줄기": (0.22, 0.15, 0.05), "꽃_풀잎": (0.40, 0.28, 0.08), "돔_풀바닥": (0.20, 0.13, 0.05)}
LEAF_COLS = [(0.55, 0.10, 0.02), (0.75, 0.28, 0.03), (0.80, 0.50, 0.05), (0.45, 0.20, 0.05), (0.62, 0.05, 0.03), (0.70, 0.40, 0.10)]


def _sm(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def build(sc, opt, objs, a):
    t0, t1 = (float(x) for x in opt("--계절", "16,24").split(","))
    VAL = []                                                  # 장마다 계절값(0 봄 ~ 1 가을)을 넣을 재질 값 노드들

    def season_value(nt):
        v = nt.nodes.new("ShaderNodeValue"); v.label = "계절"; v.outputs[0].default_value = 0.0; VAL.append(v); return v

    # ① 하늘 돔 두 그림 섞기
    pic2 = opt("--하늘그림2", "")
    dome = bpy.data.materials.get("안뜰_우주반구")
    if pic2 and dome is not None:
        nt = dome.node_tree; tx = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
        tx2 = nt.nodes.new("ShaderNodeTexImage"); tx2.image = bpy.data.images.load(pic2); tx2.extension = "EXTEND"; tx2.interpolation = "Cubic"
        if tx.inputs["Vector"].is_linked: nt.links.new(tx.inputs["Vector"].links[0].from_socket, tx2.inputs["Vector"])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; nt.links.new(season_value(nt).outputs[0], mx.inputs[0])
        outs = [l.to_socket for l in list(nt.links) if l.from_node == tx and l.from_socket.name == "Color"]
        nt.links.new(tx.outputs["Color"], mx.inputs[6]); nt.links.new(tx2.outputs["Color"], mx.inputs[7])
        for s_ in outs: nt.links.new(mx.outputs[2], s_)
        print(f"  계절: 하늘 그림 섞기 → {pic2}")

    # ② 꽃·풀·바닥 색: 자리마다 다른 때에 (노이즈 = 군데군데 번짐)
    spread = float(opt("--번짐폭", "0.55"))
    for m in bpy.data.materials:
        key = next((k for k in AUTUMN if m.name.startswith(k)), None)
        if key is None or not m.use_nodes: continue
        nt = m.node_tree; b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b is None: continue
        bc = b.inputs["Base Color"]; src = bc.links[0].from_socket if bc.is_linked else None
        tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 3.0
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        thr = nt.nodes.new("ShaderNodeMapRange"); thr.inputs[1].default_value = 0.3; thr.inputs[2].default_value = 0.7; nt.links.new(nz.outputs["Fac"], thr.inputs[0])   # 0~1 문턱
        k1 = nt.nodes.new("ShaderNodeMath"); k1.operation = "MULTIPLY"; k1.inputs[1].default_value = spread; nt.links.new(thr.outputs[0], k1.inputs[0])
        k2 = nt.nodes.new("ShaderNodeMath"); k2.operation = "SUBTRACT"; nt.links.new(season_value(nt).outputs[0], k2.inputs[0]); nt.links.new(k1.outputs[0], k2.inputs[1])
        k3 = nt.nodes.new("ShaderNodeMapRange"); k3.inputs[1].default_value = 0.0; k3.inputs[2].default_value = 1 - spread; k3.clamp = True; nt.links.new(k2.outputs[0], k3.inputs[0])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; nt.links.new(k3.outputs[0], mx.inputs[0])
        if src is not None: nt.links.new(src, mx.inputs[6])
        else: mx.inputs[6].default_value = tuple(bc.default_value)
        if src is not None and key == "돔_풀바닥":   # 무늬 있는 바닥: 결은 살리고 색만 (원래 밝기 × 가을 색)
            bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(src, bw.inputs[0]); mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1.0
            mul.inputs[6].default_value = (*[c * 4.0 for c in AUTUMN[key]], 1); nt.links.new(bw.outputs[0], mul.inputs[7]); nt.links.new(mul.outputs[2], mx.inputs[7])
        else: mx.inputs[7].default_value = (*AUTUMN[key], 1)
        nt.links.new(mx.outputs[2], bc)
    # 풀·꽃 물체 (높이 바꾸기용)
    grass = [o for o in sc.objects if o.name.startswith("꽃밭_풀")]
    flowers = [o for o in sc.objects if o.name.startswith("꽃밭_") and not o.name.startswith("꽃밭_풀")]

    # ③ 바닥 낙엽: 잎마다 나타나는 때(문턱)가 달라 하나씩 쌓임
    R = float(opt("--돔반지름", "12")) - 0.5; N = int(opt("--낙엽바닥", "9000")); rnd = random.Random(23)
    bm = bmesh.new(); lay_c = bm.faces.layers.float_color.new("잎색"); lay_t = bm.faces.layers.float.new("잎문턱")
    shape = [(0.5 * math.cos(2 * math.pi * k / 10), 0.3 * math.sin(2 * math.pi * k / 10) * (1 - 0.3 * math.cos(2 * math.pi * k / 10)), 0) for k in range(10)]
    for _ in range(N):
        r = math.sqrt(rnd.uniform(0.35 ** 2, R ** 2)); an = rnd.uniform(0, 2 * math.pi); x, y = r * math.cos(an), r * math.sin(an)
        sz = rnd.uniform(0.05, 0.10); z = rnd.choice([rnd.uniform(0.004, 0.02), rnd.uniform(0.02, 0.16)])   # 땅 위 또는 풀 사이에 걸림
        mw = M.Translation((x, y, z)) @ M.Rotation(rnd.uniform(0, 6.28), 4, "Z") @ M.Rotation(rnd.uniform(-0.5, 0.5), 4, "X") @ M.Rotation(rnd.uniform(-0.5, 0.5), 4, "Y") @ M.Scale(sz, 4)
        f = bm.faces.new([bm.verts.new(mw @ V(p)) for p in shape]); c = rnd.choice(LEAF_COLS); j = rnd.uniform(0.8, 1.15)
        f[lay_c] = (c[0] * j, c[1] * j, c[2] * j, 1.0); f[lay_t] = rnd.random()
    me = bpy.data.meshes.new("바닥낙엽"); bm.to_mesh(me); bm.free(); lo = bpy.data.objects.new("바닥낙엽", me); sc.collection.objects.link(lo)
    lm = bpy.data.materials.new("바닥낙엽"); lm.use_nodes = True; nt = lm.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.65
    try: b.inputs["Subsurface Weight"].default_value = 0.15
    except Exception: pass
    ac = nt.nodes.new("ShaderNodeAttribute"); ac.attribute_name = "잎색"; nt.links.new(ac.outputs["Color"], b.inputs["Base Color"])
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "잎문턱"
    gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; nt.links.new(season_value(nt).outputs[0], gt.inputs[0]); nt.links.new(at.outputs["Fac"], gt.inputs[1])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); ms = nt.nodes.new("ShaderNodeMixShader"); out = nt.nodes["Material Output"]
    nt.links.new(gt.outputs[0], ms.inputs[0]); nt.links.new(tr.outputs[0], ms.inputs[1]); nt.links.new(b.outputs[0], ms.inputs[2]); nt.links.new(ms.outputs[0], out.inputs["Surface"])
    me.materials.append(lm); lo.visible_shadow = True
    print(f"  계절: 바닥 낙엽 {N}장")

    # ④ 공중에서 떨어지는 잎
    falling = []; NF = int(opt("--떨어지는잎", "70")); fr = random.Random(5)
    if NF:
        fm = bpy.data.meshes.new("나는잎"); bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in shape]); bm.to_mesh(fm); bm.free()
        mats = []
        for k, c in enumerate(LEAF_COLS):
            m_ = bpy.data.materials.new(f"나는잎{k}"); m_.use_nodes = True; bb = m_.node_tree.nodes["Principled BSDF"]; bb.inputs["Base Color"].default_value = (*c, 1); bb.inputs["Roughness"].default_value = 0.6; mats.append(m_)
        for k in range(NF):
            o = bpy.data.objects.new(f"나는잎{k}", fm.copy()); o.data.materials.append(mats[k % len(mats)]); sc.collection.objects.link(o)
            s_ = fr.uniform(0.06, 0.10); o.scale = (s_, s_, s_); o.visible_shadow = False
            falling.append((o, k, fr.uniform(-3.5, 3.5), fr.uniform(-3.5, 3.0), fr.uniform(0, 9), fr.uniform(5, 8), fr.uniform(0.15, 0.4), fr.uniform(0.6, 1.4), fr.uniform(0, 6.28)))

    sun = sc.objects.get("돔_햇빛"); sun0 = (tuple(sun.data.color), sun.data.energy, tuple(sun.rotation_euler)) if sun else None
    cloth = []                                                # 옷물 노드: 봄 색 → 가을 색
    o2 = dict(p.split("=") for p in opt("--옷물2", "").split(";") if "=" in p)
    for m in bpy.data.materials:
        if not m.get("옷물") or not m.use_nodes: continue
        for key, hx in o2.items():
            if key.lower() not in m.name.lower(): continue
            cl = tuple((int(hx[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))
            for n in m.node_tree.nodes:
                if n.type == "MIX" and n.data_type == "RGBA" and n.blend_type == "MULTIPLY" and not n.inputs[6].is_linked:
                    cloth.append((n, tuple(n.inputs[6].default_value)[:3], cl))

    def update(t):
        s = _sm((t - t0) / max(1e-3, t1 - t0))
        for v in VAL: v.outputs[0].default_value = s
        for o in grass: o.scale.z = 1.0 - 0.25 * s
        for o in flowers: o.scale.z = 1.0 - 0.15 * s
        if sun is not None:
            c0, e0, r0 = sun0; c1 = (1.0, 0.70, 0.42)
            sun.data.color = tuple(c0[i] + (c1[i] - c0[i]) * s for i in range(3)); sun.data.energy = e0 * (1 + 0.15 * s)
            sun.rotation_euler = (r0[0] + math.radians(22) * s, r0[1], r0[2])     # 해가 낮아짐(긴 그림자)
        for n, c0, c1 in cloth: n.inputs[6].default_value = (*[c0[i] + (c1[i] - c0[i]) * s for i in range(3)], 1)
        fs = _sm((t - t0) / 2.0)                              # 전환이 시작되면 잎이 날림
        for o, kk, x0, y0, ph, dur, amp, f_, rp in falling:
            u = ((t + ph) % dur) / dur; z = 3.4 * (1 - u)
            o.location = (x0 + 0.7 * dur * (u - 0.5) + amp * math.sin(f_ * t + rp), y0 + 0.5 * amp * math.cos(f_ * t + rp), z)
            o.rotation_euler = (1.4 * math.sin(f_ * t * 2.1 + rp), 1.1 * math.cos(f_ * t * 1.7 + rp), rp + f_ * t)
            o.hide_render = fs <= 0 or z < 0.02 or ((kk * 37) % 100) / 100.0 > fs   # 잎마다 나타나는 차례 (세션마다 같게)
        bpy.context.view_layer.update()
    update(0.0)
    print(f"  계절 전환: {t0}~{t1}초, 하늘 {'섞음' if pic2 else '그대로'}, 옷 {len(cloth)}곳")
    return update
