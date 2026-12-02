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
