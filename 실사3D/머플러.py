"""목에 두른 머플러 + 바람에 날리는 두 끝자락 (사용자 2026-12-01 '목에 머플러를 추가해서 바람에 날리는 것으로 표현' — 머리카락이 날리지 않는 모델4 롱보드 영상)
  · 목 고리: 목 둘레(몸 겉면에서 잰 반지름 + 여유)를 도톰한 니트 고리가 두 번 감은 듯 감쌈(위아래 굵기 결) — 목 뼈에 붙어 몸을 따라감
  · 끝자락 둘 (사용자 '허리까지 오면 효과가 좋겠어, 본도 추가해서 부드럽게 날리게'): 허리까지 닿는 길이(약 0.95m·0.8m), 끝자락마다 뼈 사슬(--뼈 16개)
    — 천은 이웃한 두 뼈에 나눠 붙어(무게 섞음) 매끄럽게 휨. 목 고리의 바람 아래쪽(뒤쪽)에서 나와 바람 쪽으로 흩날리며 허리 높이로 처짐,
    길이 방향 물결(펄럭임)·비틀림·끝으로 갈수록 크게. 장마다 update(t, 바람) 가 뼈 방향을 정함(시각만으로 정해져 나눠 찍어도 같음),
    key=장 을 주면 뼈 자세를 그 장에 적어 둠 → 모션 블러가 맞음. 뼈 사슬은 인물(armature)에 붙어 함께 움직임
  · 니트 재질: --머플러색 (기본 짙은 버건디), 골지 줄무늬 결(범프)
쓰기(기타샷.py --머플러): S = make(sc, arm, body_obj, color) → 렌더 전 update(S, t, wind_world)
"""
import bpy, math
import numpy as np
from mathutils import Vector as V, Matrix


def _knit(color):
    m = bpy.data.materials.new("머플러니트"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = 0.9
    if "Sheen Weight" in b.inputs: b.inputs["Sheen Weight"].default_value = 0.4
    tc = nt.nodes.new("ShaderNodeTexCoord"); wv = nt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 60.0; wv.wave_type = "BANDS"; wv.bands_direction = "X"
    wv.inputs["Distortion"].default_value = 1.5
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5; bp.inputs["Distance"].default_value = 0.002
    nt.links.new(tc.outputs["UV"], wv.inputs["Vector"]); nt.links.new(wv.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def _mesh(name, verts, faces, uvs, mat, sc):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    uvl = me.uv_layers.new(name="UV")
    for poly in me.polygons:
        for li in poly.loop_indices: uvl.data[li].uv = uvs[me.loops[li].vertex_index]
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat); ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); return ob


def make(sc, arm, body, color=(0.32, 0.05, 0.07), neck="Neck", head="Head", length=0.75):
    dg = bpy.context.evaluated_depsgraph_get(); bpy.context.view_layer.update()
    MW = arm.matrix_world; PB = arm.pose.bones
    n0, h0 = MW @ PB[neck].head, MW @ PB[head].head
    u = (h0 - n0).normalized(); c = n0.lerp(h0, 0.35)
    ev = body.evaluated_get(dg); me = ev.to_mesh(); P = np.array([body.matrix_world @ v.co for v in me.vertices]); ev.to_mesh_clear()
    d = P - np.array(c); along = d @ np.array(u); rad = np.linalg.norm(d - along[:, None] * np.array(u)[None, :], axis=1)
    sel = (np.abs(along) < 0.02) & (rad < 0.12)
    r = float(np.clip(np.percentile(rad[sel], 35), 0.045, 0.065)) if sel.sum() > 10 else 0.055   # 목 옆 머리카락까지 재면 커졌음(11cm) → 아래쪽 값, 4.5~6.5cm
    R0 = r + 0.022                                                     # 고리 가운데 반지름 (목에 닿지 않게 여유)
    e1 = u.orthogonal().normalized(); e2 = u.cross(e1).normalized()
    # 앞(얼굴 쪽)이 조금 낮게: 얼굴 방향 = 머리 뼈의 '앞'(-Y 가 정면인 인물) 쪽
    fwd = V((0, -1, 0)); fwd = (fwd - u * fwd.dot(u)).normalized()
    mat = _knit(color)
    NA, NC = 64, 12; verts, uvs, faces = [], [], []
    for i in range(NA):
        a = 2 * math.pi * i / NA; dirv = e1 * math.cos(a) + e2 * math.sin(a); front = max(0.0, dirv.dot(fwd))
        cen = c + dirv * R0 - u * (0.018 * front + 0.004)
        hh = 0.042 + 0.006 * math.sin(3 * a); tk = 0.017 + 0.004 * math.sin(2 * a + 1)          # 고리 높이·두께 (감은 결)
        for j in range(NC):
            b = 2 * math.pi * j / NC; bump = 1 + 0.12 * math.sin(2 * b) * math.sin(5 * a)          # 위아래 두 겹 감은 듯
            verts.append(cen + dirv * (tk * math.cos(b) * bump) + u * (hh * math.sin(b) * bump)); uvs.append((i / NA * 6, j / NC))
    for i in range(NA):
        for j in range(NC): faces.append((i * NC + j, ((i + 1) % NA) * NC + j, ((i + 1) % NA) * NC + (j + 1) % NC, i * NC + (j + 1) % NC))
    ring = _mesh("머플러고리", [tuple(v) for v in verts], faces, uvs, mat, sc)
    mw = ring.matrix_world.copy(); ring.parent = arm; ring.parent_type = "BONE"; ring.parent_bone = neck; ring.matrix_world = mw
    # 끝자락 둘: 뼈 사슬 + 천 (쉬는 모양 = 닻에서 곧게 아래로)
    NS, NW = 48, 5; NB = int(__import__("os").environ.get("MUFFLER_BONES", "16")); tails = []
    A0 = c - fwd * (R0 + 0.005) - u * 0.02                              # 닻 (목 뒤) — 바람 쪽은 update 에서 정함
    for k, (ln, wd, ph) in enumerate(((length, 0.16, 0.0), (length * 0.84, 0.15, 1.9))):
        ad = bpy.data.armatures.new(f"머플러뼈{k + 1}"); ao = bpy.data.objects.new(f"머플러뼈{k + 1}", ad); sc.collection.objects.link(ao)
        ao.parent = arm; ao.matrix_world = Matrix.Translation(A0)
        bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode="EDIT"); prev = None
        for i in range(NB):
            eb = ad.edit_bones.new(f"b{i:02d}"); eb.head = (0, 0, -ln * i / NB); eb.tail = (0, 0, -ln * (i + 1) / NB); eb.roll = 0.0
            if prev is not None: eb.parent = prev; eb.use_connect = True
            prev = eb
        bpy.ops.object.mode_set(mode="OBJECT")
        xr = ad.bones["b00"].matrix_local.to_3x3() @ V((1, 0, 0))            # 쉬는 뼈의 X 축 = 천의 폭 방향
        vs, uv = [], []
        for si in range(NS):
            s_ = si / (NS - 1); w_ = wd * (0.85 + 0.15 * (1 - s_))
            for w in range(NW): vs.append(tuple(V((0, 0, -ln * s_)) + xr * (w_ * (w / (NW - 1) - 0.5)))); uv.append((s_ * ln * 8, w / (NW - 1)))
        fs = [(si * NW + w, (si + 1) * NW + w, (si + 1) * NW + w + 1, si * NW + w + 1) for si in range(NS - 1) for w in range(NW - 1)]
        ob = _mesh(f"머플러끝{k + 1}", vs, fs, uv, mat, sc); ob.parent = ao; ob.matrix_parent_inverse = Matrix.Identity(4)
        groups = [ob.vertex_groups.new(name=f"b{i:02d}") for i in range(NB)]
        for si in range(NS):                                              # 이웃한 두 뼈에 나눠 붙임 → 매끄럽게 휨
            f_ = si / (NS - 1) * NB - 0.5; i0 = int(math.floor(f_)); fr = f_ - i0
            for bi, wt in ((i0, 1 - fr), (i0 + 1, fr)):
                bi = min(max(bi, 0), NB - 1)
                for w in range(NW): groups[bi].add([si * NW + w], wt, "ADD")
        md = ob.modifiers.new("뼈", "ARMATURE"); md.object = ao
        so = ob.modifiers.new("두께", "SOLIDIFY"); so.thickness = 0.008; so.offset = 0
        ob.modifiers.new("매끈", "SUBSURF").levels = 1
        for pb in ao.pose.bones: pb.rotation_mode = "QUATERNION"
        tails.append((ao, ln, wd, ph, k))
    ring.modifiers.new("b", "SUBSURF").levels = 1
    print(f"  머플러: 목 반지름 {r * 100:.1f}cm, 고리 {R0 * 100:.1f}cm, 끝자락 {length:.2f}m")
    return {"ring": ring, "tails": tails, "c": ring.matrix_world.inverted() @ c, "u": ring.matrix_world.inverted().to_3x3() @ u, "R0": R0, "arm": arm, "NB": NB}


def update(S, t, wind, key=None):
    """wind: 세상 좌표 바람(가는 반대쪽, 크기 = 초속 m). 끝자락이 바람 쪽으로 흩날리며 허리 높이로 처짐. key = 장 번호면 뼈 자세를 적어 둠"""
    bpy.context.view_layer.update()
    ring = S["ring"]; mw = ring.matrix_world; c = mw @ S["c"]; u = (mw.to_3x3() @ S["u"]).normalized()
    sp = wind.length; wd = wind.normalized() if sp > 1e-6 else V((-1, 0, 0))
    wp = (wd - u * wd.dot(u)).normalized()                             # 목 둘레에서 바람 아래쪽
    side = wd.cross(V((0, 0, 1))); side = side.normalized() if side.length > 1e-6 else V((0, 1, 0))
    up = side.cross(wd).normalized()
    drop = 0.42 + 0.25 / (1.0 + 0.5 * sp)                               # 끝이 목보다 이만큼 아래 (허리 높이쯤)
    NB = S["NB"]
    for ao, ln, wdt, ph, k in S["tails"]:
        A = c + wp * (S["R0"] + 0.005) - u * 0.02 + side * (0.035 if k == 0 else -0.03)
        ao.location = ao.parent.matrix_world.inverted() @ A if ao.parent else A
        bpy.context.view_layer.update()
        pts, wds = [], []
        for i in range(NB + 1):
            s = i / NB; L = s * ln
            amp = (0.03 + 0.07 * s) * min(1.0, sp / 3.0 + 0.3)
            wave = math.sin(2 * math.pi * (1.4 * s - 2.0 * t) + ph)          # 바람에 밀려 끝으로 흘러가는 물결
            wave2 = math.sin(2 * math.pi * (2.5 * s - 3.1 * t) + 2 * ph)
            ang = math.atan2(drop, ln) * (0.6 + 0.8 * s)                    # 처음엔 거의 수평, 끝으로 갈수록 아래로
            dirv = wd * math.cos(ang) - V((0, 0, 1)) * math.sin(ang)
            pts.append((dirv, amp * wave, 0.6 * amp * wave2))
            tw = 0.55 * math.sin(2 * math.pi * (1.0 * s - 1.6 * t) + ph) * s
            wds.append(side * math.cos(tw) + up * math.sin(tw))
        # 점 이어 붙이기 (각 마디 길이 = ln/NB)
        P = [A]; seg = ln / NB
        for i in range(NB):
            d0, a1, a2 = pts[i]; d1, b1, b2 = pts[i + 1]
            base = P[-1] + ((d0 + d1) / 2).normalized() * seg
            P.append(base)
        P = [p + up * pts[i][1] + side * pts[i][2] for i, p in enumerate(P)]
        P[0] = A
        aw = ao.matrix_world; awi = aw.inverted(); R3 = awi.to_3x3()
        for i in range(NB):
            pb = ao.pose.bones[f"b{i:02d}"]; bpy.context.view_layer.update()
            h = awi @ P[i] if i == 0 else (ao.matrix_world.inverted() @ (ao.matrix_world @ pb.head))
            y = (R3 @ (P[i + 1] - P[i])).normalized(); x = R3 @ wds[i]; x = (x - y * x.dot(y)).normalized(); z = x.cross(y)
            M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = h; pb.matrix = M
            if key is not None: pb.keyframe_insert("rotation_quaternion", frame=key)
    bpy.context.view_layer.update()
