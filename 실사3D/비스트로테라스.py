# -*- coding: utf-8 -*-
"""비스트로(Amazon Lumberyard Bistro, CC BY 4.0) 3D 세트장에 인물을 세우는 무대 (사용자 2026-12-04 '2번 테라스에서 밤으로', '주인공을 배치해줘')

준비: .bpy_venv/bin/python -I 실사3D/비스트로_준비.py   (models/bistro/Bistro_외부.blend)
시험: .bpy_venv/bin/python -I 실사3D/비스트로테라스.py <인물.glb> <결과폴더> [--자리 테라스] [--밤] [--샘플 48] [--크기 1920x1080]
다른 도구에서: load(sc, 자리이름, 밤=True) → 인물은 원점에 서서 -Y 쪽(카메라 쪽)을 봄, 땅 높이 0.

세트는 원본 단위가 실제보다 약 1.8배 커서(의자 높이 1.64, 탁자 1.35) SCALE 0.55 로 줄임.
자리: 원본 좌표에서 인물이 설 점과 바라보는 방향(도, 원본 x축에서 반시계).
"""
import bpy, sys, os, math, mathutils
V = mathutils.Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLEND = os.path.join(ROOT, "models", "bistro", "Bistro_외부.blend")
SCALE = 0.55
# 테라스: 빨간 차양 카페 앞 인도 가장자리, 거리 쪽을 봄 → 카메라에서 보면 뒤로 불 켜진 테라스·줄 전구
SPOTS = {"테라스": ((7.0, -11.6), -111.0),
         "테라스옆": ((3.0, -9.6), -111.0)}
STREET_LAMPS = ("Emissive_StreetLight", "LanternEmissive", "Spotlight_Glass_Emissive")


def load(sc, spot="테라스", night=True, em=12.0):
    (px, py), face = SPOTS[spot]
    with bpy.data.libraries.load(BLEND, link=False) as (src, dst):
        dst.objects = list(src.objects)
        dst.worlds = list(src.worlds)
    R = bpy.data.objects.new("비스트로", None); sc.collection.objects.link(R)
    meshes = []
    for o in dst.objects:
        if o is None: continue
        sc.collection.objects.link(o)
        if o.parent is None: o.parent = R
        if o.type == "MESH": meshes.append(o)
    # 서는 자리의 땅 높이 (위에서 아래로 쏨)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, *_ = sc.ray_cast(dg, V((px, py, 30)), V((0, 0, -1)))
    gz = loc.z if hit else 0.37
    th = math.radians(-90.0 - face)                    # 바라보는 방향 → -Y
    R.matrix_world = (mathutils.Matrix.Rotation(th, 4, "Z") @ mathutils.Matrix.Scale(SCALE, 4)
                      @ mathutils.Matrix.Translation((-px, -py, -gz)))
    bpy.context.view_layer.update()
    print(f"  비스트로: 자리 {spot} ({px},{py}) 땅 {gz:.2f}, 물체 {len(meshes)}")
    w = bpy.data.worlds.new("비스트로밤") if night else dst.worlds[0]
    sc.world = w
    if night:
        w.use_nodes = True; bg = w.node_tree.nodes["Background"]
        bg.inputs[0].default_value = (0.02, 0.035, 0.08, 1); bg.inputs[1].default_value = 1.0
        for m in bpy.data.materials:
            if not m.node_tree: continue
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED" and n.inputs["Emission Color"].is_linked:
                    n.inputs["Emission Strength"].default_value = em
        # 가로등·등불 자리마다 따뜻한 점빛, 줄 전구 아래 넓은 빛
        for o in meshes:
            ms = [s.material.name for s in o.material_slots if s.material]
            if not any(m in STREET_LAMPS for m in ms): continue
            c = sum((o.matrix_world @ V(b) for b in o.bound_box), V()) / 8
            L = bpy.data.lights.new("등", "POINT"); L.energy = 60 * SCALE * SCALE; L.color = (1.0, 0.62, 0.3); L.shadow_soft_size = 0.1
            lo = bpy.data.objects.new("등", L); lo.location = c; sc.collection.objects.link(lo)
        for p_ in [(6, -8, 4.6), (2, -4, 4.6), (10, -12, 4.6), (-2, 2, 4.6)]:
            A = bpy.data.lights.new("줄빛", "AREA"); A.energy = 400 * SCALE * SCALE; A.size = 4 * SCALE; A.color = (1, 0.75, 0.5)
            ao = bpy.data.objects.new("줄빛", A); ao.location = R.matrix_world @ V((p_[0], p_[1], p_[2] + 0.37)); sc.collection.objects.link(ao)
    return R


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    def opt(k, d): return a[a.index(k) + 1] if k in a else d
    glb, folder = a[0], a[1]; os.makedirs(folder, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = int(opt("--샘플", "48")); sc.cycles.use_denoising = True
    W_, H_ = (int(x) for x in opt("--크기", "1920x1080").split("x")); sc.render.resolution_x, sc.render.resolution_y = W_, H_
    sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = float(opt("--노출", "0.8"))
    load(sc, opt("--자리", "테라스"), night=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    arm = next(o for o in sc.objects if o.type == "ARMATURE")
    # 인물 발바닥을 땅(0)에, 원점에, -Y 를 보게 (MPFB 내보내기는 -Y 를 봄)
    bpy.context.view_layer.update()
    zs = [(o.matrix_world @ V(b)).z for o in sc.objects if o.type == "MESH" and o.parent == arm for b in o.bound_box]
    if zs: arm.location.z -= min(zs)
    # 팔 내리기: 위팔을 아래로, 살짝 바깥으로
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="POSE")
    PB = arm.pose.bones; MW = arm.matrix_world
    def W(n): bpy.context.view_layer.update(); return MW @ PB[n].head
    def aim(n, child, d):
        cur = (W(child) - W(n)).normalized(); q = cur.rotation_difference(d.normalized())
        M = MW.to_3x3() @ PB[n].matrix.to_3x3(); Mn = q.to_matrix() @ M
        loc = PB[n].matrix.to_translation(); m4 = (MW.to_3x3().inverted() @ Mn).to_4x4(); m4.translation = loc
        PB[n].matrix = m4
    for sd, sx in (("L", 1), ("R", -1)):
        if f"UpperArm.{sd}" in PB:
            aim(f"UpperArm.{sd}", f"ForeArm.{sd}", V((0.18 * sx, 0.02, -1)))
            aim(f"ForeArm.{sd}", f"Hand.{sd}", V((0.12 * sx, -0.12, -1)))
    bpy.ops.object.mode_set(mode="OBJECT")
    # 인물에게 앞쪽 은은한 가로등빛(따뜻) + 뒤 윤곽빛
    for nm, loc, en, col, sz in (("앞빛", (1.2, -2.2, 2.4), 60, (1.0, 0.75, 0.5), 1.2), ("윤곽", (-0.8, 1.6, 2.2), 45, (1.0, 0.8, 0.6), 0.6)):
        L = bpy.data.lights.new(nm, "AREA"); L.energy = en; L.size = sz; L.color = col
        lo = bpy.data.objects.new(nm, L); lo.location = loc; sc.collection.objects.link(lo)
        lo.rotation_euler = (V((0, 0, 1.2)) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.8
    SH = {"전신": ((0.5, -4.6, 1.15), (0, 0, 0.95), 35), "상반신": ((0.3, -2.2, 1.4), (0, 0, 1.35), 50), "넓게": ((0.9, -6.0, 1.6), (0, 1.0, 1.3), 24)}
    for s in opt("--샷", "넓게,전신,상반신").split(","):
        loc, tg, lens = SH[s]; cam.location = loc; cd.lens = lens
        cam.rotation_euler = (V(tg) - V(loc)).to_track_quat("-Z", "Y").to_euler(); cd.dof.focus_distance = (V((0, 0, tg[2])) - V(loc)).length
        sc.render.filepath = os.path.join(folder, f"비스트로_{s}.jpg"); sc.render.image_settings.file_format = "JPEG"
        bpy.ops.render.render(write_still=True); print("찍음", s, flush=True)
