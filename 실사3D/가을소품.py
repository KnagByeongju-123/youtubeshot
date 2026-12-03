"""가을 성 발코니 사진 무대의 진짜 3D 앞쪽 소품 (사용자 2026-12-03 성 발코니 가을 사진 → '여기를 입체 배경으로')
  사진무대.py 가 --소품 가을 일 때 불러 씀 (사진 = 기둥·난간·성·강 계곡, 이 소품 = 카메라 앞 진짜 입체)
  · 바닥에 떨어진 가을 잎: 잎 모양(끝이 뾰족한 타원 + 잎자루), 살짝 말림, 주황·빨강·노랑·갈색, 잎맥 결·빛 비침 — 사진 바닥(높이 0 근처)에만
  · 공중에 떨어지는 잎 (영상에서 빙글빙글 내려옴), 햇살 속 먼지 티끌
  · 난간 위 장미 넝쿨: 겹꽃잎 장미(빨강·노랑) + 잎, 난간 윗면(사진 높이 0.55~1.1m)을 따라
  · 빛: 사진처럼 오른쪽 뒤에서 낮게 드는 늦은 오후 햇살(따뜻한 주황), 앞에서 은은한 하늘빛
build(ctx) → update(t)
"""
import bpy, math
import numpy as np
from mathutils import Vector as V, Matrix as M


def build(ctx):
    sc, opt, rng, bvh, gz, CAM = (ctx[k] for k in ("sc", "opt", "rng", "bvh", "gz", "CAM"))
    def obj(name, me):
        o_ = bpy.data.objects.new(name, me); sc.collection.objects.link(o_); return o_
    def hit_z(x, y, top=2.5):
        h_ = bvh.ray_cast(V((x, y, gz + top)), V((0, 0, -1))); return None if h_[0] is None else float(h_[0].z)
    N_ = lambda nt, t: nt.nodes.new(t)
    # ── 잎 재질: 잎맥(가운데 줄기 + 옆 줄) 짙게, 가장자리 쪽 갈색, 빛이 비침 ─────────
    def leaf_mat(name, col, edge):
        mm = bpy.data.materials.new(name); mm.use_nodes = True; nt = mm.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
        tc = N_(nt, "ShaderNodeTexCoord"); sp = N_(nt, "ShaderNodeSeparateXYZ"); L(tc.outputs["UV"], sp.inputs[0])
        # 가장자리(UV v 가 0·1 에 가까움) 쪽 갈색
        ed = N_(nt, "ShaderNodeMath"); ed.operation = "SUBTRACT"; ed.inputs[1].default_value = 0.5; L(sp.outputs["Y"], ed.inputs[0])
        ab = N_(nt, "ShaderNodeMath"); ab.operation = "ABSOLUTE"; L(ed.outputs[0], ab.inputs[0])
        er = N_(nt, "ShaderNodeMapRange"); er.inputs["From Min"].default_value = 0.3; er.inputs["From Max"].default_value = 0.5; L(ab.outputs[0], er.inputs["Value"])
        nz = N_(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6; nz.inputs["Detail"].default_value = 6; L(tc.outputs["Object"], nz.inputs["Vector"])
        cr = N_(nt, "ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (col[0] * 0.6, col[1] * 0.6, col[2] * 0.6, 1); cr.color_ramp.elements[1].color = (*col, 1); L(nz.outputs["Fac"], cr.inputs["Fac"])
        c1 = N_(nt, "ShaderNodeMix"); c1.data_type = "RGBA"; L(er.outputs["Result"], c1.inputs["Factor"]); L(cr.outputs["Color"], c1.inputs[6]); c1.inputs[7].default_value = (*edge, 1)
        # 잎맥: 가운데 줄(v=0.5) + 비스듬한 옆 줄(파동)
        vm = N_(nt, "ShaderNodeMapRange"); vm.inputs["From Min"].default_value = 0.018; vm.inputs["From Max"].default_value = 0.0; L(ab.outputs[0], vm.inputs["Value"])
        # 옆 잎맥은 가운데서 바깥으로 비스듬히: u + |v-0.5| 로 띠
        ad = N_(nt, "ShaderNodeMath"); ad.operation = "ADD"; L(sp.outputs["X"], ad.inputs[0]); L(ab.outputs[0], ad.inputs[1])
        fr = N_(nt, "ShaderNodeMath"); fr.operation = "MULTIPLY"; fr.inputs[1].default_value = 9.0; L(ad.outputs[0], fr.inputs[0])
        fc = N_(nt, "ShaderNodeMath"); fc.operation = "FRACT"; L(fr.outputs[0], fc.inputs[0])
        sv = N_(nt, "ShaderNodeMapRange"); sv.inputs["From Min"].default_value = 0.06; sv.inputs["From Max"].default_value = 0.0; L(fc.outputs[0], sv.inputs["Value"])
        vs = N_(nt, "ShaderNodeMath"); vs.operation = "MAXIMUM"; L(vm.outputs["Result"], vs.inputs[0]); L(sv.outputs["Result"], vs.inputs[1])
        vk = N_(nt, "ShaderNodeMath"); vk.operation = "MULTIPLY"; vk.inputs[1].default_value = 0.45; L(vs.outputs[0], vk.inputs[0])
        c2 = N_(nt, "ShaderNodeMix"); c2.data_type = "RGBA"; c2.blend_type = "MULTIPLY"; L(vk.outputs[0], c2.inputs["Factor"]); L(c1.outputs[2], c2.inputs[6]); c2.inputs[7].default_value = (0.35, 0.2, 0.08, 1)
        L(c2.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.55
        bp = N_(nt, "ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; L(vs.outputs[0], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
        tl = N_(nt, "ShaderNodeBsdfTranslucent"); L(c2.outputs[2], tl.inputs["Color"]); mx = N_(nt, "ShaderNodeMixShader"); mx.inputs["Fac"].default_value = 0.35
        out = nt.nodes["Material Output"]; L(b.outputs[0], mx.inputs[1]); L(tl.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs["Surface"])
        return mm
    LEAFC = [((0.85, 0.32, 0.04), (0.35, 0.15, 0.04)), ((0.75, 0.08, 0.03), (0.3, 0.08, 0.03)), ((0.95, 0.65, 0.08), (0.5, 0.3, 0.05)),
             ((0.55, 0.28, 0.08), (0.25, 0.13, 0.04)), ((0.9, 0.45, 0.05), (0.4, 0.2, 0.05))]
    m_leaf = [leaf_mat(f"가을잎{k}", c, e) for k, (c, e) in enumerate(LEAFC)]
    # ── 잎 모양 (길이 1, 원점 = 잎자루 끝): 격자 u(길이) × v(폭), 폭은 잎 모양 곡선, 가로로 살짝 말리고 세로로 휨 ────
    def leaf_mesh(name, curl, bend, kind):
        NU, NV = 12, 6; vs, uvs, fs = [], [], []
        for i in range(NU + 1):
            u = i / NU
            if kind == 0: w = 0.42 * math.sin(math.pi * u ** 0.8) ** 0.9                                        # 타원 잎
            else: w = 0.5 * math.sin(math.pi * u ** 0.7) * (1 + 0.25 * math.cos(u * math.pi * 6)) * (1 - u ** 3)  # 단풍 같은 물결 잎
            for j in range(NV + 1):
                v = j / NV; s = (v - 0.5) * 2 * w
                z = curl * s * s + bend * (u - 0.4) ** 2
                vs.append((0.08 + u, s, z)); uvs.append((u, v))
        for i in range(NU):
            for j in range(NV): a = i * (NV + 1) + j; fs.append((a, a + NV + 1, a + NV + 2, a + 1))
        vs += [(0, -0.008, 0), (0.08, -0.008, 0), (0.08, 0.008, 0), (0, 0.008, 0)]; n0 = len(vs) - 4; fs.append((n0, n0 + 1, n0 + 2, n0 + 3)); uvs += [(0, 0.5)] * 4   # 잎자루
        me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update(); ul = me.uv_layers.new(name="UV")
        for p in me.polygons:
            p.use_smooth = True
            for li in p.loop_indices: ul.data[li].uv = uvs[me.loops[li].vertex_index]
        return me
    LM = [leaf_mesh(f"잎모양{k}", float(rng.uniform(0.2, 0.9)), float(rng.uniform(-0.25, 0.35)), k % 2) for k in range(8)]
    def leaf(x, y, z, size, rot, mat):
        me = LM[int(rng.integers(len(LM)))].copy(); me.materials.append(mat); o_ = obj("가을잎", me); o_.location = (x, y, z); o_.rotation_euler = rot; o_.scale = (size,) * 3; return o_
    # 바닥 잎: 사진 바닥(높이 ±0.1) 위에만 — 카메라 앞쪽 화면 안
    P0, F = ctx["P0"], ctx["fwd"]; nl = 0; tries = 0
    want = int(opt("--바닥잎", "160"))
    while nl < want and tries < want * 40:
        tries += 1; x = float(rng.uniform(-2.5, 1.5)); y = float(rng.uniform(P0.y + 1.2, 2.0)); z = hit_z(x, y, 0.35)
        if z is None or abs(z - gz) > 0.1: continue
        s_ = float(rng.uniform(0.035, 0.075)); mat = m_leaf[int(rng.integers(len(m_leaf)))]
        leaf(x, y, z + 0.004, s_, (float(rng.normal(0, 0.15)), float(rng.normal(0, 0.15)), float(rng.uniform(0, 6.3))), mat); nl += 1
        if rng.random() < 0.3:                                             # 몇 장은 겹쳐 쌓임
            leaf(x + float(rng.normal(0, 0.03)), y + float(rng.normal(0, 0.03)), z + 0.01, s_ * 0.9, (float(rng.normal(0, 0.3)), float(rng.normal(0, 0.3)), float(rng.uniform(0, 6.3))), m_leaf[int(rng.integers(len(m_leaf)))]); nl += 1
    # 떨어지는 잎 (공중, 카메라와 장면 사이)
    FALL = []
    for k in range(int(opt("--떨어지는잎", "18"))):
        x = float(rng.uniform(-1.8, 1.8)); y = float(rng.uniform(P0.y + 1.3, 1.5)); z = gz + float(rng.uniform(0.3, 2.6))
        o_ = leaf(x, y, z, float(rng.uniform(0.04, 0.07)), (float(rng.uniform(0, 6.3)), float(rng.uniform(0, 6.3)), float(rng.uniform(0, 6.3))), m_leaf[int(rng.integers(len(m_leaf)))])
        FALL.append((o_, V((x, y, z)), float(rng.uniform(0, 6.3)), float(rng.uniform(0.15, 0.3)), V(o_.rotation_euler)))
    # ── 난간 위 장미 넝쿨 ─────────────────────────────────
    def petal_mat(name, col):
        mm = bpy.data.materials.new(name); mm.use_nodes = True; nt = mm.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
        tc = N_(nt, "ShaderNodeTexCoord"); sp = N_(nt, "ShaderNodeSeparateXYZ"); L(tc.outputs["UV"], sp.inputs[0])
        cr = N_(nt, "ShaderNodeValToRGB"); e0, e1 = cr.color_ramp.elements; e0.color = (col[0] * 0.35, col[1] * 0.3, col[2] * 0.3, 1); e1.position = 0.7; e1.color = (*col, 1)
        e2 = cr.color_ramp.elements.new(1.0); e2.color = (min(1, col[0] * 1.15 + 0.05), min(1, col[1] * 1.15 + 0.04), min(1, col[2] * 1.1 + 0.03), 1); L(sp.outputs["X"], cr.inputs["Fac"])   # 밑동 짙게 → 끝 밝게
        L(cr.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.5; b.inputs["Sheen Weight"].default_value = 0.7; b.inputs["Sheen Tint"].default_value = (1, 1, 1, 1)
        tl = N_(nt, "ShaderNodeBsdfTranslucent"); L(cr.outputs["Color"], tl.inputs["Color"]); mx = N_(nt, "ShaderNodeMixShader"); mx.inputs["Fac"].default_value = 0.25
        out = nt.nodes["Material Output"]; L(b.outputs[0], mx.inputs[1]); L(tl.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs["Surface"])
        return mm
    m_rose = [petal_mat("장미빨강", (0.55, 0.01, 0.02)), petal_mat("장미노랑", (0.95, 0.62, 0.05))]
    m_rleaf = bpy.data.materials.new("장미잎"); m_rleaf.use_nodes = True; brl = m_rleaf.node_tree.nodes["Principled BSDF"]; brl.inputs["Base Color"].default_value = (0.05, 0.14, 0.03, 1); brl.inputs["Roughness"].default_value = 0.35
    m_stem = bpy.data.materials.new("장미줄기"); m_stem.use_nodes = True; m_stem.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.08, 0.1, 0.03, 1)
    # 꽃잎 한 장 (원점 = 꽃잎 밑동, x = 길이, z = 꽃 안쪽): 밑은 좁고 위는 둥글고 넓게, 가로로 오목, 바깥 꽃잎은 끝이 뒤로 말림, 가장자리 살짝 물결
    #   (처음엔 6×6 판이라 종이접기처럼 각져 보였음 → 촘촘한 격자 + 부드럽게(서브디비전) + 말림)
    PET = {}
    def petal_me(cup, roll, ring, mat):
        if (ring, mat.name) in PET: return PET[(ring, mat.name)]
        NU, NV = 12, 10; vs, uvs, fs = [], [], []
        for i in range(NU + 1):
            u = i / NU; w = 0.5 * math.sin(math.pi * (0.08 + 0.92 * u)) ** 0.55 * (0.45 + 0.55 * u)
            for j in range(NV + 1):
                v = (j / NV - 0.5) * 2
                z = cup * v * v * w + 0.22 * u * u - roll * max(0.0, u - 0.55) ** 2 * 3.0 - roll * 0.8 * abs(v) ** 3 * u + 0.025 * math.sin(v * 7 + ring) * u * u
                vs.append((u, v * w, z)); uvs.append((u, j / NV))
        for i in range(NU):
            for j in range(NV): q = i * (NV + 1) + j; fs.append((q, q + NV + 1, q + NV + 2, q + 1))
        me = bpy.data.meshes.new("꽃잎"); me.from_pydata(vs, [], fs); me.update(); ul = me.uv_layers.new(name="UV")
        for p in me.polygons:
            p.use_smooth = True
            for li in p.loop_indices: ul.data[li].uv = uvs[me.loops[li].vertex_index]
        me.materials.append(mat); PET[(ring, mat.name)] = me; return me
    def rose(c, size, mat, up):
        rot0 = V((0, 0, 1)).rotation_difference(up).to_matrix(); n_ = 0
        for ring, (cnt, tilt, rad, cup, roll) in enumerate(((3, 1.4, 0.12, 0.45, 0.0), (5, 1.15, 0.3, 0.4, 0.0), (6, 0.85, 0.5, 0.32, 0.12), (7, 0.55, 0.72, 0.25, 0.25), (8, 0.3, 0.9, 0.2, 0.35))):   # 안쪽은 오므리고 바깥은 벌어지며 끝이 말림
            pm = petal_me(cup, roll, ring, mat)
            for k in range(cnt):
                az = 2 * math.pi * k / cnt + ring * 0.7 + float(rng.normal(0, 0.12))
                o_ = obj("장미꽃잎", pm); sz = size * (0.5 + 0.22 * ring) * float(rng.uniform(0.9, 1.1))
                R_ = rot0 @ M.Rotation(az, 3, "Z") @ M.Rotation(-tilt - float(rng.normal(0, 0.08)), 3, "Y")
                o_.matrix_world = M.Translation(c + rot0 @ V((math.cos(az) * rad * size * 0.3, math.sin(az) * rad * size * 0.3, -ring * size * 0.04))) @ R_.to_4x4() @ M.Diagonal((sz, sz, sz, 1))
                sd = o_.modifiers.new("부드럽게", "SUBSURF"); sd.levels = 0; sd.render_levels = 1; n_ += 1
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=size * 0.28, location=c - rot0 @ V((0, 0, size * 0.25))); bpy.context.object.data.materials.append(m_stem)   # 꽃받침
        return n_
    def rleaf(p, d, size):
        me = LM[0].copy(); me.materials.clear(); me.materials.append(m_rleaf); o_ = obj("장미잎", me); o_.location = p
        o_.rotation_euler = V((1, 0, 0)).rotation_difference(d).to_euler(); o_.scale = (size,) * 3
    nr = 0; tries = 0; spots = []
    while len(spots) < int(opt("--장미자리", "7")) and tries < 3000:      # 난간 윗면 찾기: 높이 0.55~1.1m 평평한 곳
        tries += 1; x = float(rng.uniform(0.1, 2.2)); y = float(rng.uniform(P0.y + 1.5, 0.8)); z = hit_z(x, y)
        if z is None or not (gz + 0.55 < z < gz + 1.1): continue
        if any((V((x, y)) - V((s_[0], s_[1]))).length < 0.25 for s_ in spots): continue
        spots.append((x, y, z))
    for (x, y, z) in spots:
        # 줄기 덩굴: 난간 위를 따라 조금 기다가 아래로 늘어짐
        cu = bpy.data.curves.new("장미줄기", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.004; cu.bevel_resolution = 2
        sp_ = cu.splines.new("NURBS"); sp_.points.add(4); a0 = float(rng.uniform(0, 6.3))
        for q in range(5):
            t = q / 4; sp_.points[q].co = (x + 0.18 * t * math.cos(a0), y + 0.18 * t * math.sin(a0), z + 0.02 - 0.35 * t * t, 1)
        sp_.use_endpoint_u = True; cu.materials.append(m_stem); obj("장미줄기", cu)
        for q in range(int(rng.integers(1, 4))):
            c = V((x + float(rng.normal(0, 0.05)), y + float(rng.normal(0, 0.05)), z + 0.04 + float(rng.uniform(0, 0.05))))
            up = (V((float(rng.normal(0, 0.4)), -0.6, 1.0))).normalized()   # 카메라 쪽으로 살짝 고개
            nr += rose(c, float(rng.uniform(0.035, 0.055)), m_rose[int(rng.integers(2))], up) and 1
        for q in range(6):
            t = float(rng.uniform(0, 1)); p = V((x + 0.18 * t * math.cos(a0), y + 0.18 * t * math.sin(a0), z + 0.02 - 0.35 * t * t))
            rleaf(p, V((float(rng.normal(0, 1)), float(rng.normal(0, 1)), float(rng.uniform(-0.5, 0.3)))).normalized(), float(rng.uniform(0.03, 0.05)))
    if spots: CAM["hero"] = V(spots[0]) + V((0, 0, 0.07))
    # ── 햇살 속 먼지 티끌 ──────────────────────────────────
    m_dust = bpy.data.materials.new("먼지"); m_dust.use_nodes = True; bd = m_dust.node_tree.nodes["Principled BSDF"]; bd.inputs["Emission Color"].default_value = (1.0, 0.85, 0.6, 1); bd.inputs["Emission Strength"].default_value = 4.0
    DUST = []
    for k in range(int(opt("--빛티끌", "40"))):
        x = float(rng.uniform(-1.5, 2.0)); y = float(rng.uniform(P0.y + 1.0, 1.0)); z = gz + float(rng.uniform(0.2, 2.2))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=6, ring_count=4, radius=float(rng.uniform(0.002, 0.005)), location=(x, y, z)); d_ = bpy.context.object; d_.data.materials.append(m_dust); d_.visible_shadow = False
        DUST.append((d_, V((x, y, z)), float(rng.uniform(0, 6.3)), float(rng.uniform(0.2, 0.5))))
    # ── 빛: 오른쪽 뒤에서 낮게 드는 늦은 오후 햇살 + 앞 하늘빛 ──────────
    sun = bpy.data.objects.new("가을햇살", bpy.data.lights.new("가을햇살", "SUN")); sun.data.energy = float(opt("--햇살", "4.0")); sun.data.color = (1.0, 0.72, 0.42); sun.data.angle = math.radians(2)
    sun.rotation_euler = (V((0, 0, 0)) - V((6.0, 8.0, 3.2))).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(sun)
    L = bpy.data.objects.new("하늘빛", bpy.data.lights.new("하늘빛", "AREA")); L.data.energy = float(opt("--하늘빛", "120")); L.data.size = 3.0; L.data.color = (0.75, 0.85, 1.0)
    sc.collection.objects.link(L); L.location = P0 + V((0.5, 0.5, 1.0)); L.rotation_euler = (V((0, 0, 0.8)) - L.location).to_track_quat("-Z", "Y").to_euler()
    print(f"  가을 소품: 바닥 잎 {nl}장, 떨어지는 잎 {len(FALL)}장, 난간 장미 자리 {len(spots)}곳, 먼지 티끌")

    def update(t):
        for o_, p0, ph, sp, r0 in FALL:                                  # 빙글빙글 흔들리며 내려옴 (바닥 밑으로 가면 위에서 다시)
            h = (p0.z - gz - sp * t) % 2.6 + gz + 0.05
            o_.location = V((p0.x + 0.12 * math.sin(t * 1.3 + ph), p0.y + 0.06 * math.cos(t * 0.9 + ph), h)); o_.rotation_euler = (r0.x + t * 1.7, r0.y + 0.6 * math.sin(t * 2 + ph), r0.z + t * 0.8)
        for d_, p0, ph, sp in DUST: d_.location = p0 + V((0.04 * math.sin(t * sp + ph), 0.03 * math.cos(t * sp * 0.8 + ph), 0.05 * math.sin(t * sp * 0.6 + ph * 2)))
    return update
