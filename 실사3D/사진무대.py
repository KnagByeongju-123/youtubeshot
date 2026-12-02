"""사진 한 장을 입체 무대로 (사용자 2026-12-02 '내가 사진을 주면 블렌더로 입체표현이 가능한 거 아냐?' → 빛나는 숲 무대 사진)
  · 사진의 깊이(Depth Anything V2 Small, Apache-2.0 — 실사3D/사진깊이.py 로 미리 재 둠)를 써서, 사진을 찍은 카메라 자리에서
    화소마다 그 깊이만큼 떨어진 곳에 점을 놓아 사진 전체를 하나의 입체 판(부조)으로 만듦 → 카메라가 조금 움직이면 앞 나무와 뒤 숲이 따로 움직임
  · 깊이가 크게 끊기는 곳(나무 가장자리)은 면을 끊고, 그 뒤 빈 곳은 멀리 세운 같은 사진 판이 메움
  · 사진은 빛을 받지 않고 제 색 그대로(발광) — 인물만 블렌더 빛을 받음. 인물 빛 색은 사진(청록·보라)에 맞춤
  · 인물은 사진 속 길 위(카메라에서 --서는거리 m)에 세움: 그 자리 땅 높이를 재서 돌려줌
불러 쓰기(기타샷.py --무대 사진 --무대사진 <그림> --무대깊이 <깊이.npy>): dz = ns['build'](sc, opt) → 인물을 dz 만큼 올림, 샷 '사진정면' = 사진 카메라
"""
import bpy, math, os
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

CAM = {}


def build(sc, opt):
    img = bpy.data.images.load(os.path.abspath(opt("--무대사진", "")))
    D = np.load(os.path.abspath(opt("--무대깊이", "")))                      # 0 = 멀리, 1 = 가까이 (상대 역깊이)
    H_, W_ = D.shape
    FOV = math.radians(float(opt("--사진화각", "62"))); PITCH = math.radians(float(opt("--사진숙임", "-7")))
    STAND = float(opt("--서는거리", "4.6")); CH = float(opt("--사진높이", "1.35"))
    P0 = V((0.0, -STAND, CH))                                              # 사진 카메라 (인물은 원점 = 카메라 앞 STAND m)
    NEAR, FAR = float(opt("--가까이", "1.6")), float(opt("--멀리", "28"))
    aa, bb = 1 / NEAR - 1 / FAR, 1 / FAR
    fw = math.tan(FOV / 2); fh = fw * H_ / W_
    fwd = V((0, math.cos(PITCH), math.sin(PITCH))); up = V((0, -math.sin(PITCH), math.cos(PITCH))); rt = V((1, 0, 0))
    NX, NY = int(opt("--사진격자", "320")), 0; NY = int(NX * H_ / W_)
    ys = np.linspace(0, H_ - 1, NY).astype(int); xs = np.linspace(0, W_ - 1, NX).astype(int)
    Dg = D[np.ix_(ys, xs)]
    Dg = np.clip(Dg, 0, 1)
    vs, uvs = [], []
    for j in range(NY):
        v = j / (NY - 1)
        for i in range(NX):
            u = i / (NX - 1); r = 1.0 / (aa * float(Dg[j, i]) + bb)
            d_ = (fwd + rt * ((2 * u - 1) * fw) + up * ((1 - 2 * v) * fh)).normalized()
            vs.append(tuple(P0 + d_ * r)); uvs.append((u, 1 - v))
    R = np.array([[1.0 / (aa * float(Dg[j, i]) + bb) for i in range(NX)] for j in range(NY)])
    fs = []
    TOP = int(NY * float(opt("--위자름", "0.012")))                        # 맨 위 몇 줄(무대 철골 자국)은 버림
    for j in range(TOP, NY - 1):
        for i in range(NX - 1):
            q = (R[j, i], R[j, i + 1], R[j + 1, i], R[j + 1, i + 1])
            if max(q) / min(q) > float(opt("--끊김", "1.35")): continue    # 깊이가 크게 끊기는 곳(나무 가장자리)은 면을 만들지 않음
            a_ = j * NX + i; fs.append((a_, a_ + 1, a_ + NX + 1, a_ + NX))
    me = bpy.data.meshes.new("사진부조"); me.from_pydata(vs, [], fs); me.update()
    ul = me.uv_layers.new(name="UV")
    for p in me.polygons:
        for li in p.loop_indices: ul.data[li].uv = uvs[me.loops[li].vertex_index]
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new("사진부조", me); sc.collection.objects.link(ob)
    m = bpy.data.materials.new("사진"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; tx.extension = "EXTEND"
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = float(opt("--사진밝기", "1.0"))
    out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(tx.outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs["Surface"])
    me.materials.append(m)
    ob.visible_shadow = False                                              # 사진 판이 인물 빛을 가리지 않게
    # 뒤 빈 곳을 메우는 먼 판: 같은 사진을 멀리(FAR) 평평하게
    w2, h2 = 2 * FAR * fw * 1.05, 2 * FAR * fh * 1.05; cen = P0 + fwd * FAR
    bpy.ops.mesh.primitive_plane_add(size=1, location=cen); bk = bpy.context.object; bk.name = "사진뒤판"; bk.scale = (w2, h2, 1)
    bk.rotation_euler = (math.pi / 2 + PITCH, 0, 0); bk.data.materials.append(m); bk.visible_shadow = False
    # 인물이 설 땅 높이 (원점 위에서 아래로)
    bpy.context.view_layer.update()
    bvh = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
    hit = bvh.ray_cast(V((0, 0, 5)), V((0, 0, -1)))
    gz = float(hit[0].z) if hit[0] is not None else 0.0
    # ── 진짜 3D 앞쪽 소품 (사용자 2026-12-02 '실제 3D로 추가'): 사진 땅 위에 빛나는 버섯 무리·이끼 더미·풀·빛꽃·뿌리·반딧불
    #    카메라와 인물 사이 길 양옆(길 가운데 --길폭 m 는 비움)에 두어, 카메라가 조금만 움직여도 사진과 다른 빠르기로 움직여 입체감이 남
    if opt("--앞소품", "1") != "0":
        rng = np.random.default_rng(5)
        def ground(x, y):
            h_ = bvh.ray_cast(V((x, y, gz + 0.9)), V((0, 0, -1)))          # 땅 바로 위에서 (높은 곳에서 쏘면 사진 속 나뭇가지에 맞아 소품이 공중에 떴음)
            return float(h_[0].z) if h_[0] is not None and h_[0].z > gz - 0.6 else gz
        def emit(name, col, st):
            mm = bpy.data.materials.new(name); mm.use_nodes = True; b = mm.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = 0.4
            if "Emission Color" in b.inputs: b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = st
            if "Subsurface Weight" in b.inputs: b.inputs["Subsurface Weight"].default_value = 0.3
            return mm
        caps = [emit(f"버섯갓{k}", c, float(opt("--버섯빛", "0.6"))) for k, c in enumerate(((1.0, 0.12, 0.5), (0.5, 0.12, 1.0), (0.0, 0.75, 0.95), (1.0, 0.35, 0.6)))]
        m_stem = emit("버섯대", (0.85, 0.82, 0.7), 0.15)
        m_moss = bpy.data.materials.new("이끼"); m_moss.use_nodes = True; bm_ = m_moss.node_tree.nodes["Principled BSDF"]
        bm_.inputs["Base Color"].default_value = (0.06, 0.16, 0.03, 1); bm_.inputs["Roughness"].default_value = 0.95
        if "Sheen Weight" in bm_.inputs: bm_.inputs["Sheen Weight"].default_value = 0.6; bm_.inputs["Sheen Tint"].default_value = (0.5, 0.9, 0.4, 1)
        m_root = bpy.data.materials.new("뿌리"); m_root.use_nodes = True; br_ = m_root.node_tree.nodes["Principled BSDF"]; br_.inputs["Base Color"].default_value = (0.08, 0.05, 0.03, 1); br_.inputs["Roughness"].default_value = 0.8
        tx_ = bpy.data.textures.get("이끼결") or bpy.data.textures.new("이끼결", "CLOUDS"); tx_.noise_scale = 0.25
        PATHW = float(opt("--길폭", "0.75"))
        def spot():
            while True:
                y = float(rng.uniform(-STAND + 1.1, 1.8)); x = float(rng.uniform(-3.2, 3.2)) * (0.45 + 0.55 * (y + STAND) / (STAND + 1.8))
                if abs(x) > PATHW + 0.15 * (y + STAND): return x, y
        nm_ = 0
        # 이슬 (사용자 2026-12-02 '이슬도 맺혀 있게'): 물방울 = 투명한 유리(물 굴절률 1.33), 버섯 갓·이끼·빛꽃 위에
        m_dew = bpy.data.materials.new("이슬"); m_dew.use_nodes = True; bd_ = m_dew.node_tree.nodes["Principled BSDF"]
        bd_.inputs["Base Color"].default_value = (1, 1, 1, 1); bd_.inputs["Roughness"].default_value = 0.0; bd_.inputs["IOR"].default_value = 1.33
        if "Transmission Weight" in bd_.inputs: bd_.inputs["Transmission Weight"].default_value = 1.0
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0, location=(0, 0, -60)); dew_me = bpy.context.object.data; bpy.data.objects.remove(bpy.context.object); dew_me.materials.append(m_dew)
        for p_ in dew_me.polygons: p_.use_smooth = True
        def dew_on(ob_, n_, rmin, rmax):                                  # 물체 겉면 위쪽에 물방울 n 개 (아래가 살짝 눌린 방울)
            bpy.context.view_layer.update(); mw_ = ob_.matrix_world; vv = [mw_ @ v_.co for v_ in ob_.data.vertices]; nn = [(mw_.to_3x3() @ v_.normal).normalized() for v_ in ob_.data.vertices]
            ok = [i for i, n__ in enumerate(nn) if n__.z > 0.25]
            for _ in range(n_ if ok else 0):
                i = ok[int(rng.integers(len(ok)))]; r_ = float(rng.uniform(rmin, rmax))
                d_ = bpy.data.objects.new("이슬", dew_me); sc.collection.objects.link(d_); d_.location = vv[i] + nn[i] * r_ * 0.55; d_.scale = (r_, r_, r_ * 0.8)
        DEW = float(opt("--이슬", "1.0"))
        # 주인공 버섯 (매크로 촬영용): 길 바로 왼쪽, 카메라와 인물 사이 — 크고 분홍빛, 이슬 듬뿍
        HX, HY = float(opt("--주인공버섯x", "-0.62")), float(opt("--주인공버섯y", "-1.5")); hz_ = ground(HX, HY); HH, HR = 0.24, 0.13
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=HR * 0.2, depth=HH, location=(HX, HY, hz_ + HH / 2)); bpy.context.object.data.materials.append(m_stem); bpy.ops.object.shade_smooth()
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=HR, location=(HX, HY, hz_ + HH)); hc_ = bpy.context.object; hc_.name = "주인공버섯"; hc_.scale = (1, 1, 0.55)
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT"); bpy.ops.object.mode_set(mode="OBJECT")
        for v_ in hc_.data.vertices: v_.select = v_.co.z < -0.05
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.delete(type="VERT"); bpy.ops.object.mode_set(mode="OBJECT"); bpy.ops.object.shade_smooth(); hc_.data.materials.append(caps[0])
        if DEW > 0: dew_on(hc_, int(40 * DEW), 0.0025, 0.007)
        for q in range(3):                                                # 작은 버섯 곁들임
            x = HX + float(rng.uniform(-0.12, 0.12)); y = HY + float(rng.uniform(-0.05, 0.15)); z = ground(x, y); h = float(rng.uniform(0.06, 0.12)); r = h * 0.6
            bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=r * 0.18, depth=h, location=(x, y, z + h / 2)); bpy.context.object.data.materials.append(m_stem)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=9, radius=r, location=(x, y, z + h)); sc_ = bpy.context.object; sc_.scale = (1, 1, 0.55); bpy.ops.object.shade_smooth(); sc_.data.materials.append(caps[(q + 1) % len(caps)])
            if DEW > 0: dew_on(sc_, int(10 * DEW), 0.002, 0.004)
        CAM["hero"] = V((HX, HY, hz_ + HH + HR * 0.4))
        for k in range(int(opt("--버섯", "34"))):                         # 버섯 무리
            cx, cy = spot(); n_ = int(rng.integers(1, 4))
            for q in range(n_):
                x = cx + float(rng.normal(0, 0.08)); y = cy + float(rng.normal(0, 0.08)); z = ground(x, y); h = float(rng.uniform(0.06, 0.28)) * (1.6 if q == 0 else 1)
                r = h * float(rng.uniform(0.45, 0.8))
                bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=r * 0.18, depth=h, location=(x, y, z + h / 2)); st_ = bpy.context.object; st_.data.materials.append(m_stem)
                st_.rotation_euler = (float(rng.normal(0, 0.12)), float(rng.normal(0, 0.12)), 0)
                bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=9, radius=r, location=(x, y, z + h)); cp_ = bpy.context.object; cp_.scale = (1, 1, 0.55)
                bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT"); bpy.ops.object.mode_set(mode="OBJECT")
                for v_ in cp_.data.vertices: v_.select = v_.co.z < -0.05
                bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.delete(type="VERT"); bpy.ops.object.mode_set(mode="OBJECT")   # 아래 반을 지워 갓 모양
                bpy.ops.object.shade_smooth(); cp_.data.materials.append(caps[int(rng.integers(len(caps)))]); nm_ += 1
                if DEW > 0: dew_on(cp_, int(rng.integers(3, 9) * DEW), 0.002, 0.005)
        for k in range(int(opt("--이끼더미", "26"))):                      # 이끼 더미
            x, y = spot(); z = ground(x, y); r = float(rng.uniform(0.18, 0.5))
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=(x, y, z - r * 0.55)); mo_ = bpy.context.object; mo_.scale = (1.3, 1.0, 0.6)
            dm = mo_.modifiers.new("결", "DISPLACE"); dm.texture = tx_; dm.strength = r * 0.35; bpy.ops.object.shade_smooth(); mo_.data.materials.append(m_moss)
            if DEW > 0: dew_on(mo_, int(12 * DEW), 0.002, 0.005)
        for k in range(int(opt("--뿌리", "7"))):                           # 땅 위를 기는 뿌리 (굽은 관)
            x0, y0 = spot(); ang = float(rng.uniform(0, 6.3)); L_ = float(rng.uniform(0.8, 1.8))
            cu = bpy.data.curves.new("뿌리", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = float(rng.uniform(0.02, 0.045)); cu.bevel_resolution = 3
            sp_ = cu.splines.new("NURBS"); pts = 6; sp_.points.add(pts - 1)
            for q in range(pts):
                t_ = q / (pts - 1); x = x0 + math.cos(ang) * L_ * t_ + 0.15 * math.sin(t_ * 7); y = y0 + math.sin(ang) * L_ * t_
                sp_.points[q].co = (x, y, ground(x, y) + 0.015 + 0.04 * math.sin(t_ * 3.1), 1); sp_.points[q].radius = 1.0 - 0.7 * t_
            sp_.use_endpoint_u = True; ro_ = bpy.data.objects.new("뿌리", cu); sc.collection.objects.link(ro_); cu.materials.append(m_root)
        m_fl = [emit(f"앞빛꽃{k}", c, 2.0) for k, c in enumerate(((0.3, 0.95, 1.0), (0.8, 0.4, 1.0), (1.0, 0.4, 0.7)))]
        for k in range(int(opt("--앞빛꽃", "60"))):                        # 빛꽃
            x, y = spot(); z = ground(x, y); h = float(rng.uniform(0.08, 0.3))
            bpy.ops.mesh.primitive_cylinder_add(vertices=5, radius=0.004, depth=h, location=(x, y, z + h / 2)); bpy.context.object.data.materials.append(m_stem)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=5, radius=float(rng.uniform(0.012, 0.03)), location=(x, y, z + h)); bpy.context.object.data.materials.append(m_fl[int(rng.integers(3))])
        m_fly = emit("앞반딧불", (1.0, 0.85, 0.45), 8.0)
        for k in range(int(opt("--앞반딧불", "30"))):                      # 카메라 앞 반딧불 (흐리게 맺힘)
            y = float(rng.uniform(-STAND + 0.8, 2.5)); x = float(rng.uniform(-2.0, 2.0)); z = gz + float(rng.uniform(0.3, 2.4))
            if abs(x) < 0.5 and abs(y) < 0.8: continue
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=5, radius=float(rng.uniform(0.006, 0.014)), location=(x, y, z)); bpy.context.object.data.materials.append(m_fly)
        try:                                                               # 풀 (Poly Haven grass_medium_01, CC0)
            f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", "polyhaven", "grass_medium_01", "grass_medium_01_1k.blend")
            with bpy.data.libraries.load(f, link=False) as (src, dst): dst.collections = [c for c in src.collections if c.endswith("LOD1")]
            gr = [o for o in dst.collections[0].objects if o.type == "MESH"]
            for k in range(int(opt("--앞풀", "140"))):
                x, y = spot(); e = bpy.data.objects.new("풀", gr[int(rng.integers(len(gr)))].data); sc.collection.objects.link(e)
                e.location = (x, y, ground(x, y) - 0.02); e.rotation_euler = (0, 0, float(rng.uniform(0, 6.3))); e.scale = (float(rng.uniform(0.6, 1.1)),) * 3
        except Exception as ex:
            print("  풀 없음:", ex)
        print(f"  앞쪽 3D 소품: 버섯 {nm_}개, 이끼 더미, 뿌리, 빛꽃, 반딧불, 풀")
    # 빛: 사진처럼 위 왼쪽 뒤에서 청록 빛줄기, 오른쪽 뒤에서 보라 윤곽
    def area(name, loc, power, size, col, aim=(0, 0, 1.2)):
        L = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA")); L.data.energy = power; L.data.size = size; L.data.color = col
        sc.collection.objects.link(L); L.location = V(loc) + V((0, 0, gz)); L.rotation_euler = (V(aim) + V((0, 0, gz)) - L.location).to_track_quat("-Z", "Y").to_euler()
    area("사진청록", (-1.6, 2.4, 3.4), float(opt("--청록빛", "260")), 1.2, (0.35, 1.0, 0.8))
    area("사진보라", (1.8, 2.0, 2.2), float(opt("--보라빛", "220")), 1.0, (0.75, 0.45, 1.0))
    wd = sc.world
    if wd is not None and wd.use_nodes and "Background" in wd.node_tree.nodes: wd.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.012, 0.012, 1)
    CAM.update(loc=P0 + V((0, 0, 0)), fwd=fwd, lens=18.0 / fw)
    print(f"  사진 무대: 격자 {NX}×{NY}, 면 {len(fs)}, 설 땅 높이 {gz:+.2f}m, 사진 카메라 {tuple(round(c, 2) for c in P0)} 렌즈 {18.0 / fw:.0f}mm")
    return gz
