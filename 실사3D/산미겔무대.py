# -*- coding: utf-8 -*-
"""산 미겔(멕시코 옛 저택 안뜰, San Miguel 2.0) 3D 무대에 인물을 세움 (사용자 2026-12-05 '산 미겔 배경으로 연주샷' — 따뜻한 야외 살롱 느낌)
준비: .bpy_venv/bin/python -I 실사3D/산미겔_준비.py  (models/sanmiguel/SanMiguel.blend)
기타샷: --무대 산미겔 [--자리 분수앞] [--인물옆 ±m (두 사람을 따로 찍어 합칠 때: 무대를 그만큼 옆으로)] [--해높이 38] [--해방향 150] [--하늘빛 1.0] --조명 없음
load(sc, 자리, dx) → 인물은 원점에 서서 -Y(카메라 쪽)를 봄, 땅 높이 0. 무대 단위는 미터 그대로.
출처(설명란 필수): "무대: San Miguel (Guillermo M. Leal Llaguno, McGuire Computer Graphics Archive, CC BY 3.0)" """
import bpy, os, math, mathutils
V = mathutils.Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLEND = os.path.join(ROOT, "models", "sanmiguel", "SanMiguel.blend")
if not os.path.exists(BLEND) or os.environ.get("SANMIGUEL_LIGHT"):                  # 원본이 없는 서버: 깃에 있는 가벼운 판(면 약 1/5·그림 384px, 실사3D/산미겔_가벼움.py)
    BLEND = os.path.join(ROOT, "실사3D", "산미겔", "산미겔_가벼움.blend")
# 자리: (무대 좌표 x, y), 인물이 바라보는 방향(도, 무대 x축에서 반시계 — -90 = 남쪽: 뒤로 아치 회랑)
SPOTS = {"벽앞": ((7.7, -6.6), 0.0), "회랑앞": ((18.5, -1.7), -90.0), "분수앞": ((12.5, -6.5), -90.0), "나무아래": ((10.0, -8.0), -60.0)}

def load(sc, spot="분수앞", dx=0.0, sun_el=38.0, sun_az=150.0, sky=1.0, clear_w=1.3, clear_l=6.5, dx_w=0.0, back_r=2.4):
    (px, py), face = SPOTS[spot] if spot in SPOTS else ((float(spot.split(",")[0]), float(spot.split(",")[1])), float(spot.split(",")[2]))
    with bpy.data.libraries.load(BLEND, link=False) as (src, dst): dst.objects = list(src.objects)
    R = bpy.data.objects.new("산미겔", None); sc.collection.objects.link(R)
    for o in dst.objects:
        if o is None: continue
        sc.collection.objects.link(o)
        if o.parent is None: o.parent = R
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, _n, _i, fo_, *_ = sc.ray_cast(dg, V((px, py, 1.0)), V((0, 0, -1))); gz = loc.z if hit else 0.0
    if hit and fo_: R["바닥"] = fo_.name; print("  산 미겔 바닥:", fo_.name, tuple(round(x, 1) for x in fo_.dimensions))      # 나무 아래라 허리 높이에서 아래로 쏨
    th = math.radians(-90.0 - face)
    R.matrix_world = mathutils.Matrix.Translation((-dx, 0, 0)) @ mathutils.Matrix.Rotation(th, 4, "Z") @ mathutils.Matrix.Translation((-px, -py, -gz))
    bpy.context.view_layer.update()
    # 카메라 길 치우기: 인물 앞(카메라 쪽) 폭 ±clear_w, 길이 clear_l 안의 작은 물건(식탁·의자·그릇)과 발밑 둘레 0.8m 를 뺌 — 바닥·벽·기둥·나무 같은 큰 것은 그대로
    n_ = 0
    for o in list(R.children):
        if o.type != "MESH": continue
        bb = [o.matrix_world @ V(c) for c in o.bound_box]; c_ = sum(bb, V()) / 8; d_ = max((max(p_[i] for p_ in bb) - min(p_[i] for p_ in bb)) for i in range(3))
        if d_ > 2.6 or c_.z > 1.6: continue
        if (abs(c_.x + dx) < clear_w + dx_w and -clear_l < c_.y < 0.9) or (c_.xy - V((-dx, 0.0))).length < back_r:
            bpy.data.objects.remove(o, do_unlink=True); n_ += 1
    print(f"  산 미겔: 카메라 길에서 물건 {n_}개 치움")
    w = bpy.data.worlds.new("산미겔하늘"); w.use_nodes = True; sc.world = w; nt = w.node_tree; bg = nt.nodes["Background"]
    st = nt.nodes.new("ShaderNodeTexSky")
    try: st.sky_type = "MULTIPLE_SCATTERING"
    except Exception: pass
    st.sun_elevation = math.radians(sun_el); st.sun_rotation = math.radians(sun_az) + th
    try: st.sun_intensity = 0.35; st.sun_size = math.radians(2.5)
    except Exception: pass
    nt.links.new(st.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = sky
    print(f"  산 미겔: 자리 {spot} ({px},{py}) 땅 {gz:.2f}, 옆 {dx:+.2f}")
    return R
