"""(사용자 2026-12-03: 비는 내리지 않게 → 빗줄기·물결 기본 0, 켜려면 --빗줄기 700 --물결 60)
비 오는 밤 유럽 골목 카페 사진 무대의 진짜 3D 소품·빛 (사용자 2026-12-03 '비 오는 골목 카페' 사진 → 기타 치는 Rocketbox Female_Adult_07)
  사진무대.py 가 --소품 비골목 일 때 불러 씀 (사진 = 젖은 돌길·카페·가로등·건물, 이 소품 = 카메라 앞 진짜 입체 + 인물에 비치는 빛)
  · 빗줄기: 가늘고 긴 물줄기(빛을 받아 반짝, 거의 투명), 카메라 앞~인물 뒤에 고르게, 영상에서 떨어짐(살짝 비스듬)
  · 젖은 바닥 거울: 인물 둘레 땅에 얇은 물막(반사만, 사진 돌길이 비쳐 보임) → 인물·기타가 젖은 돌길에 비침
  · 빗방울 물결: 땅에 떨어진 빗방울이 동그랗게 퍼지는 고리 (영상에서 퍼지며 사라짐)
  · 빛: 오른쪽 카페 창문의 따뜻한 주황 빛(큰 면광), 왼쪽 앞 가로등(작고 따뜻한 점광), 위에서 푸른 밤하늘 빛(약하게), 뒤에서 네온 윤곽(분홍·청록)
  기타샷.py 에서는 --조명 무대 (스튜디오 빛 없이 이 빛만)
build(ctx) → update(t)
"""
import bpy, math
import numpy as np
from mathutils import Vector as V


def build(ctx):
    sc, opt, rng, gz, P0 = (ctx[k] for k in ("sc", "opt", "rng", "gz", "P0"))
    def obj(name, me):
        o_ = bpy.data.objects.new(name, me); sc.collection.objects.link(o_); return o_
    N_ = lambda nt, t: nt.nodes.new(t)
    # ── 빛 ──────────────────────────────────────────────
    def area(name, loc, power, size, col, aim=(0, 0, 1.2), shape="SQUARE", sy=None):
        L = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA")); L.data.energy = power; L.data.size = size; L.data.color = col
        if sy: L.data.shape = "RECTANGLE"; L.data.size_y = sy
        sc.collection.objects.link(L); L.location = V(loc) + V((0, 0, gz)); L.rotation_euler = (V(aim) + V((0, 0, gz)) - L.location).to_track_quat("-Z", "Y").to_euler(); return L
    def point(name, loc, power, r, col):
        L = bpy.data.objects.new(name, bpy.data.lights.new(name, "POINT")); L.data.energy = power; L.data.shadow_soft_size = r; L.data.color = col
        sc.collection.objects.link(L); L.location = V(loc) + V((0, 0, gz)); return L
    K = float(opt("--골목빛", "1.0"))
    area("카페창빛", (2.4, 0.3, 1.4), 420 * K, 1.6, (1.0, 0.62, 0.30), aim=(0, 0, 1.2), sy=1.2)          # 오른쪽 카페 창문 (사진 속 큰 노란 창)
    point("가로등", (-2.6, -1.2, 3.4), 260 * K, 0.15, (1.0, 0.70, 0.38))                                # 왼쪽 앞 가로등
    area("밤하늘", (0.3, -1.5, 4.5), 90 * K, 4.0, (0.45, 0.6, 1.0), aim=(0, 0, 0.8))                     # 위에서 푸른 밤빛 (그늘도 검지 않게)
    area("네온분홍", (-1.2, 2.6, 2.0), 160 * K, 0.6, (1.0, 0.25, 0.65), aim=(0, 0, 1.4))                  # 뒤 왼쪽 네온 윤곽
    area("네온청록", (1.3, 2.8, 2.2), 120 * K, 0.6, (0.2, 0.9, 0.85), aim=(0, 0, 1.4))                     # 뒤 오른쪽 네온 윤곽
    # ── 젖은 바닥 거울 (얇은 물막: 반사만, 비치지 않는 곳은 투명 → 사진 돌길이 그대로 보임) ──
    if float(opt("--젖은바닥", "0")) > 0:
        me = bpy.data.meshes.new("물막"); W_, D0, D1 = 3.2, -2.6, 2.4
        me.from_pydata([(-W_, D0, 0), (W_, D0, 0), (W_, D1, 0), (-W_, D1, 0)], [], [(0, 1, 2, 3)]); me.update()
        wo = obj("물막", me); wo.location.z = gz + 0.003; sd = wo.modifiers.new("잘게", "SUBSURF"); sd.subdivision_type = "SIMPLE"; sd.levels = sd.render_levels = 5
        mm = bpy.data.materials.new("물막"); mm.use_nodes = True; nt = mm.node_tree; nt.nodes.clear(); L = nt.links.new
        out = N_(nt, "ShaderNodeOutputMaterial"); gl = N_(nt, "ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.06; tr = N_(nt, "ShaderNodeBsdfTransparent")
        tc = N_(nt, "ShaderNodeTexCoord"); nz = N_(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.6; nz.inputs["Detail"].default_value = 3; L(tc.outputs["Object"], nz.inputs["Vector"])
        pr = N_(nt, "ShaderNodeMapRange"); pr.inputs["From Min"].default_value = 0.42; pr.inputs["From Max"].default_value = 0.6; pr.inputs["To Min"].default_value = float(opt("--물막", "0.35")) * 0.35; pr.inputs["To Max"].default_value = float(opt("--물막", "0.35")); L(nz.outputs["Fac"], pr.inputs["Value"])   # 웅덩이는 짙게, 사이는 옅게
        fr = N_(nt, "ShaderNodeLayerWeight"); fr.inputs["Blend"].default_value = 0.5
        mu = N_(nt, "ShaderNodeMath"); mu.operation = "MULTIPLY"; L(pr.outputs["Result"], mu.inputs[0]); L(fr.outputs["Fresnel"], mu.inputs[1])
        ad = N_(nt, "ShaderNodeMath"); ad.operation = "ADD"; L(mu.outputs[0], ad.inputs[0]); L(pr.outputs["Result"], ad.inputs[1])
        cl = N_(nt, "ShaderNodeMath"); cl.operation = "MULTIPLY"; cl.inputs[1].default_value = 0.6; cl.use_clamp = True; L(ad.outputs[0], cl.inputs[0])
        bm_ = N_(nt, "ShaderNodeTexNoise"); bm_.inputs["Scale"].default_value = 90; L(tc.outputs["Object"], bm_.inputs["Vector"])   # 빗물 잔물결
        bp = N_(nt, "ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.04; L(bm_.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], gl.inputs["Normal"])
        mx = N_(nt, "ShaderNodeMixShader"); L(cl.outputs[0], mx.inputs["Fac"]); L(tr.outputs[0], mx.inputs[1]); L(gl.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs["Surface"])
        me.materials.append(mm); wo.visible_shadow = False
        if hasattr(mm, "blend_method"): mm.blend_method = "HASHED"
    # ── 빗줄기 (빛을 받아 반짝이는 거의 투명한 가는 물줄기) ──
    m_rain = bpy.data.materials.new("빗줄기"); m_rain.use_nodes = True; nt = m_rain.node_tree; nt.nodes.clear(); L = nt.links.new
    out = N_(nt, "ShaderNodeOutputMaterial"); em = N_(nt, "ShaderNodeEmission"); em.inputs["Color"].default_value = (0.75, 0.82, 1.0, 1); em.inputs["Strength"].default_value = float(opt("--비빛", "0.45"))
    gs = N_(nt, "ShaderNodeBsdfGlass"); gs.inputs["IOR"].default_value = 1.33; gs.inputs["Roughness"].default_value = 0.0
    tr = N_(nt, "ShaderNodeBsdfTransparent"); a1 = N_(nt, "ShaderNodeAddShader"); L(em.outputs[0], a1.inputs[0]); L(gs.outputs[0], a1.inputs[1])
    mx = N_(nt, "ShaderNodeMixShader"); mx.inputs["Fac"].default_value = 0.35; L(tr.outputs[0], mx.inputs[1]); L(a1.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs["Surface"])
    bpy.ops.mesh.primitive_cylinder_add(vertices=5, radius=1.0, depth=1.0, location=(0, 0, -50)); rme = bpy.context.object.data; bpy.data.objects.remove(bpy.context.object); rme.materials.append(m_rain)
    TILT = V((0.12, 0.05, -1.0)).normalized(); RAIN = []; ZT = 4.2
    for k in range(int(opt("--빗줄기", "0"))):
        y = float(rng.uniform(P0.y + 1.6, 4.5)); x = float(rng.uniform(-1.0, 1.0)) * (0.9 + 0.55 * (y - P0.y)); z = gz + float(rng.uniform(0, ZT))
        o_ = obj("빗줄기", rme); ln = float(rng.uniform(0.18, 0.38)); r_ = float(rng.uniform(0.00035, 0.0006))
        o_.scale = (r_, r_, ln); o_.rotation_euler = TILT.to_track_quat("-Z", "Y").to_euler(); o_.location = (x, y, z); o_.visible_shadow = False
        RAIN.append((o_, x, y, z - gz, float(rng.uniform(6.5, 8.5))))
    # ── 빗방울 물결 (땅 위에 퍼지는 고리) ──
    m_rip = bpy.data.materials.new("물결"); m_rip.use_nodes = True; b_ = m_rip.node_tree.nodes["Principled BSDF"]
    b_.inputs["Base Color"].default_value = (0.02, 0.02, 0.03, 1); b_.inputs["Roughness"].default_value = 0.03
    if "Transmission Weight" in b_.inputs: b_.inputs["Transmission Weight"].default_value = 1.0
    b_.inputs["IOR"].default_value = 1.33
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.06, major_segments=24, minor_segments=4, location=(0, 0, -50)); tme = bpy.context.object.data; bpy.data.objects.remove(bpy.context.object); tme.materials.append(m_rip)
    RIP = []
    for k in range(int(opt("--물결", "0"))):
        x = float(rng.uniform(-2.2, 2.2)); y = float(rng.uniform(P0.y + 1.2, 2.0))
        if abs(x) < 0.45 and abs(y) < 0.45: continue
        o_ = obj("물결", tme); o_.location = (x, y, gz + 0.004); o_.scale = (0.001, 0.001, 0.002); o_.visible_shadow = False
        RIP.append((o_, float(rng.uniform(0, 1.0)), float(rng.uniform(0.7, 1.2))))
    print(f"  비 골목 소품: 빗줄기 {len(RAIN)}, 물결 {len(RIP)}, 젖은 바닥 거울, 카페·가로등·네온 빛")

    def update(t):
        for o_, x, y, z0, sp in RAIN:                                     # 떨어짐 (바닥 아래로 가면 위에서 다시)
            h = (z0 - sp * t) % ZT; d = (z0 - h)                            # 떨어진 거리(비스듬)
            o_.location = (x + TILT.x * 0 + (d % ZT) * 0.12, y + (d % ZT) * 0.05, gz + h)
        for o_, ph, per in RIP:                                          # 퍼지며 옅어짐 (per 초마다 다시)
            u = ((t / per) + ph) % 1.0; r_ = 0.005 + 0.07 * u; o_.scale = (r_, r_, 0.002 * (1 - u) + 0.0002)
    update(0.0)
    return update
