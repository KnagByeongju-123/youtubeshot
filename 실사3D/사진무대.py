"""사진 한 장을 입체 무대로 (사용자 2026-12-02 '내가 사진을 주면 블렌더로 입체표현이 가능한 거 아냐?' → 빛나는 숲 무대 사진)
  · 사진의 깊이(Depth Anything 3 DA3-BASE, Apache-2.0 — 실사3D/사진깊이_DA3.py, 2026-12-17 부터 기본. 예전 V2 Small 은 --깊이모델 V2)를 써서, 사진을 찍은 카메라 자리에서
    화소마다 그 깊이만큼 떨어진 곳에 점을 놓아 사진 전체를 하나의 입체 판(부조)으로 만듦 → 카메라가 조금 움직이면 앞 나무와 뒤 숲이 따로 움직임
  · 깊이가 크게 끊기는 곳(나무 가장자리)은 면을 끊고, 그 뒤 빈 곳은 멀리 세운 같은 사진 판이 메움
  · 사진은 빛을 받지 않고 제 색 그대로(발광) — 인물만 블렌더 빛을 받음. 인물 빛 색은 사진(청록·보라)에 맞춤
  · 인물은 사진 속 길 위(카메라에서 --서는거리 m)에 세움: 그 자리 땅 높이를 재서 돌려줌
불러 쓰기(기타샷.py --무대 사진 --무대사진 <그림>) — 깊이·앞뒤 층 나눔은 기본으로 자동(사진 옆 <이름>_깊이.npy·<이름>_층/), 한 판으로만: --층안나눔: dz = ns['build'](sc, opt) → 인물을 dz 만큼 올림, 샷 '사진정면' = 사진 카메라
"""
import bpy, math, os, sys
_HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

CAM = {}
_UPD = [None]
_UPD2 = [None]
_UPD3 = [None]


def update(t):
    """영상에서 장마다: 소품 묶음의 움직임(스팀펑크 증기·빛 티끌), 사진 속 네온 깜빡임"""
    if _UPD[0]: _UPD[0](t)
    if _UPD2[0]: _UPD2[0](t)
    if _UPD3[0]: _UPD3[0](t)


def prepare(photo, opt):
    """사진만 주면 깊이(사진깊이.py, .sd_venv)·앞뒤 층(사진층나눔.py, .supertonic_venv)을 사진 옆 폴더에 만들어 둠 (이미 있으면 그대로)
       (사용자 2026-12-02 '레이어 나눔을 기본으로') → (깊이.npy, 층 폴더 또는 '')"""
    import subprocess
    root = os.path.dirname(_HERE); base = os.path.splitext(os.path.abspath(photo))[0]
    dep = os.path.abspath(opt("--무대깊이", "")) if opt("--무대깊이", "") else base + "_깊이.npy"
    if not os.path.exists(dep):
        # 깊이 기본 = Depth Anything 3 (사용자 결정 2026-12-17 'DA3를 기본으로' — 시골길 사진 비교에서 카메라를 크게 옮겨도 나무·울타리가 덜 찢어짐).
        #   예전 V2 Small 은 --깊이모델 V2. 새 서버에서 DA3 가 없으면 실사3D/DA3_준비.sh 를 먼저 돌림
        py_ = os.path.join(root, ".sd_venv", "bin", "python")
        if opt("--깊이모델", "DA3").upper() == "V2":
            print("  사진 깊이 재는 중 (Depth Anything V2 Small) ..."); subprocess.check_call([py_, "-I", os.path.join(_HERE, "사진깊이.py"), os.path.abspath(photo), dep])
        else:
            if subprocess.call([py_, "-c", "import depth_anything_3, torchvision"], stderr=subprocess.DEVNULL) != 0:
                print("  Depth Anything 3 설치 중 (DA3_준비.sh) ..."); subprocess.check_call(["bash", os.path.join(_HERE, "DA3_준비.sh")])
            print("  사진 깊이 재는 중 (Depth Anything 3) ..."); subprocess.check_call([py_, "-I", os.path.join(_HERE, "사진깊이_DA3.py"), os.path.abspath(photo), dep])
    if "--층안나눔" in sys.argv: return dep, ""
    lay = os.path.abspath(opt("--층나눔", "")) if opt("--층나눔", "") else base + "_층"
    if not os.path.exists(os.path.join(lay, "앞층_깊이.npy")):                # (앞층_깊이 없는 예전 층 폴더도 다시 나눔)
        print("  사진 앞층·뒤층 나누는 중 ..."); subprocess.check_call([os.path.join(root, ".supertonic_venv", "bin", "python"), os.path.join(_HERE, "사진층나눔.py"), os.path.abspath(photo), dep, lay, "--경계", opt("--층경계", "0.5")])
    return dep, lay


def build(sc, opt):
    _before = set(bpy.data.objects)                                        # 무대가 만든 것만 묶어 옮길 때(--인물옆) 쓰려고
    img = bpy.data.images.load(os.path.abspath(opt("--무대사진", "")))
    DEP, LAY = prepare(opt("--무대사진", ""), opt)
    D = np.load(DEP)                                                       # 0 = 멀리, 1 = 가까이 (상대 역깊이)
    H_, W_ = D.shape
    FOV = math.radians(float(opt("--사진화각", "62"))); PITCH = math.radians(float(opt("--사진숙임", "-7")))
    STAND = float(opt("--서는거리", "4.6")); CH = float(opt("--사진높이", "1.35"))
    P0 = V((0.0, -STAND, CH))                                              # 사진 카메라 (인물은 원점 = 카메라 앞 STAND m)
    NEAR, FAR = float(opt("--가까이", "3.0")), float(opt("--멀리", "28"))   # 가까이 1.6 은 맨 앞 큰 나무가 너무 튀어나와 카메라가 움직이면 화면 가장자리가 번졌음
    aa, bb = 1 / NEAR - 1 / FAR, 1 / FAR
    fw = math.tan(FOV / 2); fh = fw * H_ / W_
    fwd = V((0, math.cos(PITCH), math.sin(PITCH))); up = V((0, -math.sin(PITCH), math.cos(PITCH))); rt = V((1, 0, 0))
    NX, NY = int(opt("--사진격자", "480")), 0; NY = int(NX * H_ / W_)
    ys = np.linspace(0, H_ - 1, NY).astype(int); xs = np.linspace(0, W_ - 1, NX).astype(int)
    TOP = int(NY * float(opt("--위자름", "0")))                             # 맨 위 몇 줄(무대 철골 자국)을 버릴 때 (사진을 미리 잘라 두면 0 — 0.012 는 위에 검은 띠가 남았음)
    def relief(name, image, Dfull, mask=None, alpha=False, brk=99.0):
        """깊이 Dfull 로 사진 판을 입체로. mask 가 있으면 그 안의 면만(가장자리에서 끊김), alpha 면 그림의 투명도로 가장자리를 부드럽게"""
        Dg = np.clip(Dfull[np.ix_(ys, xs)], 0, 1); Mg = None if mask is None else mask[np.ix_(ys, xs)]
        R = 1.0 / (aa * Dg + bb); vs, uvs = [], []
        for j in range(NY):
            v = j / (NY - 1)
            for i in range(NX):
                u = i / (NX - 1); d_ = (fwd + rt * ((2 * u - 1) * fw) + up * ((1 - 2 * v) * fh)).normalized()
                vs.append(tuple(P0 + d_ * float(R[j, i]))); uvs.append((u, 1 - v))
        fs = []
        for j in range(TOP, NY - 1):
            for i in range(NX - 1):
                if Mg is not None and not (Mg[j, i] or Mg[j, i + 1] or Mg[j + 1, i] or Mg[j + 1, i + 1]): continue
                q = (R[j, i], R[j, i + 1], R[j + 1, i], R[j + 1, i + 1])
                if max(q) / min(q) > brk: continue                         # 깊이가 크게 끊기는 곳(나무 가장자리)은 면을 만들지 않음
                a_ = j * NX + i; fs.append((a_, a_ + 1, a_ + NX + 1, a_ + NX))
        me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update()
        ul = me.uv_layers.new(name="UV")
        for p in me.polygons:
            for li in p.loop_indices: ul.data[li].uv = uvs[me.loops[li].vertex_index]
        for p in me.polygons: p.use_smooth = True
        ob_ = bpy.data.objects.new(name, me); sc.collection.objects.link(ob_)
        m_ = bpy.data.materials.new(name); m_.use_nodes = True; nt = m_.node_tree; nt.nodes.clear()
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = image; tx.extension = "EXTEND"
        em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = float(opt("--사진밝기", "1.0"))
        out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(tx.outputs["Color"], em.inputs["Color"])
        if alpha:
            tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(tx.outputs["Alpha"], mx.inputs["Fac"])
            nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"])
        else:
            nt.links.new(em.outputs[0], out.inputs["Surface"])
        me.materials.append(m_); ob_.visible_shadow = False                # 사진 판이 인물 빛을 가리지 않게
        return ob_, m_
    LAYOBS = []
    if LAY:
        # 앞층·뒤층 (사용자 2026-12-02 '카메라 쪽만 입체로'): 실사3D/사진층나눔.py 결과 — 앞 나무·땅은 가장자리에서 끊긴 입체 조각, 뒤는 메운 숲이 이어진 판
        bimg = bpy.data.images.load(os.path.join(os.path.abspath(LAY), "뒤층.png")); Db = np.load(os.path.join(os.path.abspath(LAY), "뒤층_깊이.npy"))
        fimg = bpy.data.images.load(os.path.join(os.path.abspath(LAY), "앞층.png")); fm = np.load(os.path.join(os.path.abspath(LAY), "앞층_가림.npy"))
        back_ob, m = relief("사진뒤층", bimg, Db); LAYOBS.append(back_ob)
        _fd = os.path.join(os.path.abspath(LAY), "앞층_깊이.npy")                # 가장자리 바깥까지 앞층 깊이로 메운 것 (윤곽이 계단처럼 각지지 않게, 투명도가 윤곽을 그림)
        ob, _ = relief("사진앞층", fimg, np.load(_fd) if os.path.exists(_fd) else D, mask=fm, alpha=True, brk=float(opt("--끊김", "1.35")))
        print("  사진 무대: 앞층·뒤층으로 나눔")
    elif "--건물전환" in sys.argv:                                          # 길 끝 건물 무너지고 새 건물 솟음 (실사3D/건물전환무대.py): 옛 건물 자리는 투명, 뒤판은 하늘로 메운 그림
        _BT = {"__file__": os.path.join(_HERE, "건물전환무대.py")}; exec(open(_BT["__file__"], encoding="utf-8").read(), _BT)
        _btf = _BT["prepare"](opt("--무대사진", ""), opt, _HERE)
        ob, _ = relief("사진부조", bpy.data.images.load(os.path.join(_btf, "_무대그림.png")), D, alpha=True, brk=float(opt("--끊김", "1.35")))
        m = bpy.data.materials.new("뒤판그림"); m.use_nodes = True; _nt = m.node_tree; _nt.nodes.clear()
        _tx = _nt.nodes.new("ShaderNodeTexImage"); _tx.image = bpy.data.images.load(os.path.join(_btf, "_뒤판그림.png")); _tx.extension = "EXTEND"
        _em = _nt.nodes.new("ShaderNodeEmission"); _em.inputs["Strength"].default_value = float(opt("--사진밝기", "1.0"))
        _nt.links.new(_tx.outputs["Color"], _em.inputs["Color"]); _nt.links.new(_em.outputs[0], _nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    else:
        ob, m = relief("사진부조", img, D, brk=float(opt("--끊김", "1.35")))
    # 뒤 빈 곳을 메우는 먼 판: 같은 사진을 멀리(FAR) 평평하게
    w2, h2 = 2 * FAR * fw * 1.05, 2 * FAR * fh * 1.05; cen = P0 + fwd * FAR
    bpy.ops.mesh.primitive_plane_add(size=1, location=cen); bk = bpy.context.object; bk.name = "사진뒤판"; bk.scale = (w2, h2, 1)
    bk.rotation_euler = (math.pi / 2 + PITCH, 0, 0); bk.data.materials.append(m); bk.visible_shadow = False
    # 인물이 설 땅 높이 (원점 위에서 아래로)
    bpy.context.view_layer.update()
    dg_ = bpy.context.evaluated_depsgraph_get(); bvhs = [BVHTree.FromObject(o_, dg_) for o_ in [ob] + LAYOBS]   # 층나눔이면 앞층·뒤층 둘 다 (인물 자리 땅이 뒤층일 수 있음 — 앞층만 재면 구두가 땅에 묻혔음)
    class _B:
        def ray_cast(self, o_, d_):
            best = (None, None, None, None)
            for b_ in bvhs:
                h_ = b_.ray_cast(o_, d_)
                if h_[0] is not None and (best[0] is None or h_[3] < best[3]): best = h_
            return best
    bvh = _B()
    SX, SY = (float(v_) for v_ in opt("--서는자리", "0,0").split(","))   # 인물이 설 자리(사진 카메라 기준 좌우·앞뒤 m) — 성 발코니처럼 사진 가운데가 난간·먼 풍경이면 바닥 쪽으로 (그 자리가 원점이 됨)
    hit = bvh.ray_cast(V((SX, SY, 1.2)), V((0, 0, -1)))                  # 인물 자리 땅 (가슴 높이에서 아래로 — 위에서 쏘면 나뭇가지에 맞을 수 있음)
    gz0 = float(hit[0].z) if hit[0] is not None else None
    if opt("--서는픽셀", ""):                                            # 사진 속 한 점(가로·세로 0~1, 왼쪽 위 0,0)의 땅에 세움 (사용자 2026-12-03 '배경에 있는 테이블을 사용해줘' — 사진 테라스 탁자 옆)
        fu_, fv_ = (float(v_) for v_ in opt("--서는픽셀", "").split(","))
        d_ = (fwd + rt * ((2 * fu_ - 1) * fw) + up * ((1 - 2 * fv_) * fh)).normalized(); h_ = bvh.ray_cast(P0, d_)
        if h_[0] is not None:
            SX, SY, gz0 = float(h_[0].x), float(h_[0].y), float(h_[0].z); print(f"  사진 무대: 사진 점 ({fu_:.2f},{fv_:.2f}) 땅 = x {SX:+.2f} y {SY:+.2f} z {gz0:+.2f}")
    if gz0 is None:                                                     # 인물 자리 아래에 사진 땅이 없음(사진의 맨 앞 땅이 더 멀리서 시작 — 스팀펑크 숲은 땅이 1.2m 아래, 그대로 두면 소품이 공중에 떴음)
        zs_ = []                                                        # → 앞쪽(길 가운데)으로 가며 처음 만나는 사진 땅 높이들의 가운데값을 땅으로
        for yy in np.arange(0.0, 4.0, 0.2):
            for xx in (-0.3, 0.0, 0.3):
                h_ = bvh.ray_cast(V((xx, float(yy), 1.2)), V((0, 0, -1)))
                if h_[0] is not None: zs_.append(float(h_[0].z))
            if len(zs_) >= 6: break
        gz0 = float(np.median(zs_)) if zs_ else 0.0
        print(f"  사진 무대: 인물 자리 밑에 사진 땅이 없어 앞쪽 땅 높이 {gz0:+.2f}m 를 씀")
    # 인물을 옮기지 않고 사진 무대를 옮겨 인물 자리 땅을 높이 0 에 (인물을 내리면 기타끈 자리 등 몸 높이로 정한 것들이 빗나가 멈췄음)
    from mathutils import Matrix as _M
    for o_ in [ob] + LAYOBS: o_.data.transform(_M.Translation((-SX, -SY, -gz0)))   # 점 자체를 옮김 (BVH 는 물체 좌표로 만들어져 위치만 바꾸면 땅 재기가 어긋남)
    bk.location -= V((SX, SY, gz0))
    P0 = P0 - V((SX, SY, gz0)); bpy.context.view_layer.update()
    _db = (fwd - up * fh).normalized()                                  # 화면 아래 끝(가운데)이 땅(높이 0)에 닿는 앞뒤 자리 — 소품을 그보다 앞에 두면 화면 밖
    YB = float(P0.y + _db.y * (-P0.z / _db.z)) if _db.z < -1e-3 else -STAND
    CAM["YB"] = YB
    dg_ = bpy.context.evaluated_depsgraph_get(); bvhs[:] = [BVHTree.FromObject(o_, dg_) for o_ in [ob] + LAYOBS]
    gz = 0.0
    print(f"  사진 무대: 인물 자리 땅에 맞춰 무대를 {-gz0:+.2f}m 옮김")
    # ── 진짜 3D 앞쪽 소품 (사용자 2026-12-02 '실제 3D로 추가'): 사진 땅 위에 빛나는 버섯 무리·이끼 더미·풀·빛꽃·뿌리·반딧불
    #    카메라와 인물 사이 길 양옆(길 가운데 --길폭 m 는 비움)에 두어, 카메라가 조금만 움직여도 사진과 다른 빠르기로 움직여 입체감이 남
    if opt("--앞소품", "1") != "0":
        rng = np.random.default_rng(5)
        def ground(x, y):
            h_ = bvh.ray_cast(V((x, y, gz + 0.9)), V((0, 0, -1)))          # 땅 바로 위에서 (높은 곳에서 쏘면 사진 속 나뭇가지에 맞아 소품이 공중에 떴음)
            ok_ = h_[0] is not None and gz - 0.6 < h_[0].z < gz + float(opt("--땅위한계", "0.3"))   # 사진 옆쪽은 땅이 아니라 나무·집 겉면이라 소품이 공중에 떴음(스팀펑크 숲) → 너무 높으면 인물 땅 높이로
            return float(h_[0].z) if ok_ else gz
        def emit(name, col, st):
            mm = bpy.data.materials.new(name); mm.use_nodes = True; b = mm.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = 0.4
            if "Emission Color" in b.inputs: b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = st
            if "Subsurface Weight" in b.inputs: b.inputs["Subsurface Weight"].default_value = 0.3
            return mm
        # 버섯 질감 (사용자 2026-12-02 '버섯 텍스처'): 갓 = 가운데 짙고 가장자리 밝은 그라데이션 + 잔 얼룩 + 더 밝게 빛나는 둥근 점 + 오돌토돌한 겉면 (생성 좌표 0~1 — 버섯 크기와 상관없이 같은 무늬),
        #   대 = 세로 섬유 결 + 아래쪽 살짝 짙게. 모두 노드로 만든 질감(물체 좌표 기준 → 버섯마다 같은 모양이 크기에 맞춰 붙음)
        def cap_mat(name, col, st):
            mm = bpy.data.materials.new(name); mm.use_nodes = True; nt_ = mm.node_tree; b = nt_.nodes["Principled BSDF"]; N = nt_.nodes.new; Lk = nt_.links.new
            tc_ = N("ShaderNodeTexCoord"); sp_ = N("ShaderNodeSeparateXYZ"); Lk(tc_.outputs["Generated"], sp_.inputs[0])
            gr_ = N("ShaderNodeMapRange"); gr_.inputs["From Min"].default_value = 0.1; gr_.inputs["From Max"].default_value = 0.95; Lk(sp_.outputs["Z"], gr_.inputs["Value"])   # 위(가운데)일수록 1
            ramp = N("ShaderNodeValToRGB"); e0, e1 = ramp.color_ramp.elements
            e0.position = 0.0; e0.color = (min(1, col[0] * 1.1 + 0.08), min(1, col[1] * 1.1 + 0.08), min(1, col[2] * 1.1 + 0.08), 1)     # 가장자리: 밝게
            e1.position = 0.85; e1.color = (col[0] * 0.28, col[1] * 0.28, col[2] * 0.28, 1)                                               # 가운데 위: 짙게
            Lk(gr_.outputs["Result"], ramp.inputs["Fac"])
            nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9.0; nz.inputs["Detail"].default_value = 6; Lk(tc_.outputs["Generated"], nz.inputs["Vector"])
            mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "OVERLAY"; mx.inputs["Factor"].default_value = 0.35; Lk(ramp.outputs["Color"], mx.inputs[6]); Lk(nz.outputs["Color"], mx.inputs[7])
            vo = N("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 3.2; vo.inputs["Randomness"].default_value = 0.9; Lk(tc_.outputs["Generated"], vo.inputs["Vector"])
            dots = N("ShaderNodeMapRange"); dots.inputs["From Min"].default_value = 0.2; dots.inputs["From Max"].default_value = 0.13; Lk(vo.outputs["Distance"], dots.inputs["Value"])   # 점 안 = 1
            dc = N("ShaderNodeMix"); dc.data_type = "RGBA"; Lk(dots.outputs["Result"], dc.inputs["Factor"]); Lk(mx.outputs[2], dc.inputs[6]); dc.inputs[7].default_value = (1.0, 0.95, 0.85, 1)
            Lk(dc.outputs[2], b.inputs["Base Color"])
            if "Emission Color" in b.inputs:
                Lk(dc.outputs[2], b.inputs["Emission Color"])
                es = N("ShaderNodeMath"); es.operation = "MULTIPLY_ADD"; es.inputs[1].default_value = st * 4.0; es.inputs[2].default_value = st * 0.5; Lk(dots.outputs["Result"], es.inputs[0]); Lk(es.outputs[0], b.inputs["Emission Strength"])   # 점이 더 밝게
            bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.004
            hm = N("ShaderNodeMath"); hm.operation = "ADD"; Lk(nz.outputs["Fac"], hm.inputs[0]); Lk(dots.outputs["Result"], hm.inputs[1]); Lk(hm.outputs[0], bp.inputs["Height"]); Lk(bp.outputs["Normal"], b.inputs["Normal"])
            b.inputs["Roughness"].default_value = 0.35
            if "Coat Weight" in b.inputs: b.inputs["Coat Weight"].default_value = 0.15                       # 촉촉한 윤기 (속비침은 빼서 파스텔로 바래지 않게)
            return mm
        caps = [cap_mat(f"버섯갓{k}", c, float(opt("--버섯빛", "0.6"))) for k, c in enumerate(((1.0, 0.12, 0.5), (0.5, 0.12, 1.0), (0.0, 0.75, 0.95), (1.0, 0.35, 0.6)))]
        m_stem = bpy.data.materials.new("버섯대"); m_stem.use_nodes = True; ns_ = m_stem.node_tree; bs_ = ns_.nodes["Principled BSDF"]
        tcs = ns_.nodes.new("ShaderNodeTexCoord"); wvs = ns_.nodes.new("ShaderNodeTexWave"); wvs.wave_type = "BANDS"; wvs.bands_direction = "X"; wvs.inputs["Scale"].default_value = 18; wvs.inputs["Distortion"].default_value = 4
        ns_.links.new(tcs.outputs["Generated"], wvs.inputs["Vector"])
        crs = ns_.nodes.new("ShaderNodeValToRGB"); crs.color_ramp.elements[0].color = (0.55, 0.5, 0.42, 1); crs.color_ramp.elements[1].color = (0.9, 0.87, 0.78, 1); ns_.links.new(wvs.outputs["Fac"], crs.inputs["Fac"])
        ns_.links.new(crs.outputs["Color"], bs_.inputs["Base Color"]); bs_.inputs["Roughness"].default_value = 0.6
        bps = ns_.nodes.new("ShaderNodeBump"); bps.inputs["Strength"].default_value = 0.3; ns_.links.new(wvs.outputs["Fac"], bps.inputs["Height"]); ns_.links.new(bps.outputs["Normal"], bs_.inputs["Normal"])
        if "Subsurface Weight" in bs_.inputs: bs_.inputs["Subsurface Weight"].default_value = 0.4
        # 소품 질감 (사용자 2026-12-02 '소품들은 텍스처에 신경 써줘')
        #   이끼: 짙은 초록·초록·연두가 얼룩지게 섞이고, 아주 잔 오돌토돌(보로노이) + 보송한 광택(시인)
        m_moss = bpy.data.materials.new("이끼"); m_moss.use_nodes = True; nm = m_moss.node_tree; bm_ = nm.nodes["Principled BSDF"]
        tcm = nm.nodes.new("ShaderNodeTexCoord"); nzm = nm.nodes.new("ShaderNodeTexNoise"); nzm.inputs["Scale"].default_value = 6.0; nzm.inputs["Detail"].default_value = 8; nm.links.new(tcm.outputs["Generated"], nzm.inputs["Vector"])
        crm = nm.nodes.new("ShaderNodeValToRGB"); em_ = crm.color_ramp.elements; em_[0].position = 0.3; em_[0].color = (0.02, 0.06, 0.012, 1); em_[1].position = 0.75; em_[1].color = (0.2, 0.3, 0.04, 1)
        e3_ = em_.new(0.52); e3_.color = (0.06, 0.17, 0.03, 1); nm.links.new(nzm.outputs["Fac"], crm.inputs["Fac"]); nm.links.new(crm.outputs["Color"], bm_.inputs["Base Color"])
        vom = nm.nodes.new("ShaderNodeTexVoronoi"); vom.inputs["Scale"].default_value = 160.0; nm.links.new(tcm.outputs["Generated"], vom.inputs["Vector"])
        bpm = nm.nodes.new("ShaderNodeBump"); bpm.inputs["Strength"].default_value = 0.7; bpm.inputs["Distance"].default_value = 0.003; nm.links.new(vom.outputs["Distance"], bpm.inputs["Height"]); nm.links.new(bpm.outputs["Normal"], bm_.inputs["Normal"])
        bm_.inputs["Roughness"].default_value = 0.95
        if "Sheen Weight" in bm_.inputs: bm_.inputs["Sheen Weight"].default_value = 0.8; bm_.inputs["Sheen Tint"].default_value = (0.55, 0.95, 0.45, 1); bm_.inputs["Sheen Roughness"].default_value = 0.4
        #   뿌리: Poly Haven 나무껍질(bark_brown_02, CC0) 그림·결·거칠기를 상자 투영, 조금 짙게 — 없으면 결 무늬로
        m_root = bpy.data.materials.new("뿌리"); m_root.use_nodes = True; nr = m_root.node_tree; br_ = nr.nodes["Principled BSDF"]; br_.inputs["Roughness"].default_value = 0.85
        _bd = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", "polyhaven", "_tex", "bark_brown_02")
        tcr = nr.nodes.new("ShaderNodeTexCoord"); mpr = nr.nodes.new("ShaderNodeMapping"); mpr.inputs["Scale"].default_value = (6, 6, 6); nr.links.new(tcr.outputs["Object"], mpr.inputs["Vector"])
        if os.path.exists(os.path.join(_bd, "diff.jpg")):
            ti = nr.nodes.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load(os.path.join(_bd, "diff.jpg"), check_existing=True); ti.projection = "BOX"; ti.projection_blend = 0.3
            nr.links.new(mpr.outputs["Vector"], ti.inputs["Vector"]); dk = nr.nodes.new("ShaderNodeMix"); dk.data_type = "RGBA"; dk.blend_type = "MULTIPLY"; dk.inputs["Factor"].default_value = 1.0
            dk.inputs[7].default_value = (0.5, 0.45, 0.42, 1); nr.links.new(ti.outputs["Color"], dk.inputs[6]); nr.links.new(dk.outputs[2], br_.inputs["Base Color"])
            tn = nr.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(os.path.join(_bd, "nor.jpg"), check_existing=True); tn.image.colorspace_settings.name = "Non-Color"; tn.projection = "BOX"; tn.projection_blend = 0.3
            nr.links.new(mpr.outputs["Vector"], tn.inputs["Vector"]); nmap = nr.nodes.new("ShaderNodeNormalMap"); nmap.inputs["Strength"].default_value = 1.2; nr.links.new(tn.outputs["Color"], nmap.inputs["Color"]); nr.links.new(nmap.outputs["Normal"], br_.inputs["Normal"])
        else:
            br_.inputs["Base Color"].default_value = (0.08, 0.05, 0.03, 1)
        #   꽃줄기: 초록 (버섯대 색이 아니라)
        m_fstem = bpy.data.materials.new("꽃줄기"); m_fstem.use_nodes = True; bfs = m_fstem.node_tree.nodes["Principled BSDF"]; bfs.inputs["Base Color"].default_value = (0.04, 0.12, 0.03, 1); bfs.inputs["Roughness"].default_value = 0.6
        tx_ = bpy.data.textures.get("이끼결") or bpy.data.textures.new("이끼결", "CLOUDS"); tx_.noise_scale = 0.25
        PATHW = float(opt("--길폭", "0.75"))
        def spot():
            while True:
                y = float(rng.uniform(max(-STAND + 1.1, YB + 0.2), 1.8)); x = float(rng.uniform(-3.2, 3.2)) * (0.45 + 0.55 * (y + STAND) / (STAND + 1.8))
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
        THEME = opt("--소품", "숲")                                       # 소품 묶음: 숲(빛나는 버섯 숲) / 스팀펑크(톱니·수정·구리 관·증기, 실사3D/스팀펑크소품.py)
        if THEME in ("스팀펑크", "가을", "비골목"):                                  # 가을 = 성 발코니 가을 (실사3D/가을소품.py: 떨어진 잎·장미 넝쿨·햇살)
            _sp2 = os.path.join(_HERE, {"스팀펑크": "스팀펑크소품.py", "가을": "가을소품.py", "비골목": "비골목소품.py"}[THEME]); _SPM = {"__file__": _sp2}; exec(open(_sp2, encoding="utf-8").read(), _SPM)
            _UPD[0] = _SPM["build"](dict(sc=sc, opt=opt, ground=ground, spot=spot, dew_on=dew_on, rng=rng, gz=gz, STAND=STAND, YB=YB, CAM=CAM, m_root=m_root, tx_=tx_, here=_HERE, bvh=bvh, P0=P0, fwd=fwd))
        if THEME == "숲":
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
            m_fl = [emit(f"앞빛꽃{k}", c, 0.9) for k, c in enumerate(((0.0, 0.8, 1.0), (0.6, 0.2, 1.0), (1.0, 0.2, 0.6)))]
            m_fcore = emit("꽃술", (1.0, 0.85, 0.4), 3.0)                       # 가운데 꽃술은 더 밝게
            for k in range(int(opt("--앞빛꽃", "60"))):                        # 빛꽃
                x, y = spot(); z = ground(x, y); h = float(rng.uniform(0.08, 0.3))
                bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.0035, depth=h, location=(x, y, z + h / 2)); bpy.context.object.data.materials.append(m_fstem)
                fr_ = float(rng.uniform(0.014, 0.032)); fm_ = m_fl[int(rng.integers(3))]
                for pk in range(5):                                           # 꽃잎 다섯 장 (납작한 타원이 바깥으로 비스듬히)
                    ang_ = 2 * math.pi * pk / 5 + float(rng.uniform(0, 0.5))
                    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=fr_, location=(x + math.cos(ang_) * fr_ * 0.9, y + math.sin(ang_) * fr_ * 0.9, z + h + fr_ * 0.15))
                    pt_ = bpy.context.object; pt_.scale = (1.0, 0.45, 0.18); pt_.rotation_euler = (0, -0.35, ang_); bpy.ops.object.shade_smooth(); pt_.data.materials.append(fm_)
                bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=5, radius=fr_ * 0.35, location=(x, y, z + h + fr_ * 0.2)); bpy.context.object.data.materials.append(m_fcore)
            m_fly = emit("앞반딧불", (1.0, 0.85, 0.45), 8.0)
            for k in range(int(opt("--앞반딧불", "30"))):                      # 카메라 앞 반딧불 (흐리게 맺힘)
                y = float(rng.uniform(-STAND + 0.8, 2.5)); x = float(rng.uniform(-2.0, 2.0)); z = gz + float(rng.uniform(0.3, 2.4))
                if abs(x) < 0.5 and abs(y) < 0.8: continue
                bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=5, radius=float(rng.uniform(0.006, 0.014)), location=(x, y, z)); bpy.context.object.data.materials.append(m_fly)
        try:                                                               # 풀 (Poly Haven grass_medium_01, CC0) — 가을(성 발코니)은 돌바닥이라 안 씀
            if THEME in ("가을", "비골목"): raise RuntimeError("돌바닥 무대엔 풀 없음")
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
    if opt("--소품", "숲") == "숲":                                     # (스팀펑크 빛은 스팀펑크소품.py 에서)
        area("사진청록", (-1.6, 2.4, 3.4), float(opt("--청록빛", "260")), 1.2, (0.35, 1.0, 0.8))
        area("사진보라", (1.8, 2.0, 2.2), float(opt("--보라빛", "220")), 1.0, (0.75, 0.45, 1.0))
    wd = sc.world
    if wd is not None and wd.use_nodes and "Background" in wd.node_tree.nodes: wd.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.012, 0.012, 1)
    CAM.update(loc=P0 + V((0, 0, 0)), fwd=fwd, lens=18.0 / fw)
    if "--건물전환" in sys.argv and not LAY:
        _UPD3[0] = _BT["build"](sc, opt, P0, PITCH, fw, fh, W_, H_, _btf)
    def foot_shadow(xx, yy, z2, sx=0.42, sy=0.3, cast=True):
        """발밑 부드러운 그림자 (사진은 빛을 안 받아 그림자가 없어 떠 보였음) + 주 조명(앞 왼쪽 위) 반대쪽 뒤 오른쪽으로 길게 옅은 그림자 (사용자 2026-12-03 '그림자만 넣으면 어울리겠어')"""
        sm_ = bpy.data.materials.get("발밑그림자")
        if sm_ is None:
            sm_ = bpy.data.materials.new("발밑그림자"); sm_.use_nodes = True; nt_ = sm_.node_tree; nt_.nodes.clear(); Lk = nt_.links.new
            o2 = nt_.nodes.new("ShaderNodeOutputMaterial"); mx2 = nt_.nodes.new("ShaderNodeMixShader"); tr2 = nt_.nodes.new("ShaderNodeBsdfTransparent"); em2 = nt_.nodes.new("ShaderNodeEmission")
            em2.inputs["Color"].default_value = (0.01, 0.008, 0.006, 1); em2.inputs["Strength"].default_value = 0.0
            tc2 = nt_.nodes.new("ShaderNodeTexCoord"); vm2 = nt_.nodes.new("ShaderNodeVectorMath"); vm2.operation = "LENGTH"; Lk(tc2.outputs["Object"], vm2.inputs[0])
            mr2 = nt_.nodes.new("ShaderNodeMapRange"); mr2.inputs["From Min"].default_value = 1.0; mr2.inputs["From Max"].default_value = 0.0; mr2.inputs["To Max"].default_value = float(opt("--발밑그늘", "0.75")); Lk(vm2.outputs["Value"], mr2.inputs["Value"])
            pw2 = nt_.nodes.new("ShaderNodeMath"); pw2.operation = "POWER"; pw2.inputs[1].default_value = 1.6; Lk(mr2.outputs["Result"], pw2.inputs[0])
            at_ = nt_.nodes.new("ShaderNodeAttribute"); at_.attribute_type = "OBJECT"; at_.attribute_name = "그늘"; mu_ = nt_.nodes.new("ShaderNodeMath"); mu_.operation = "MULTIPLY"
            Lk(pw2.outputs[0], mu_.inputs[0]); Lk(at_.outputs["Fac"], mu_.inputs[1])
            Lk(mu_.outputs[0], mx2.inputs[0]); Lk(tr2.outputs[0], mx2.inputs[1]); Lk(em2.outputs[0], mx2.inputs[2]); Lk(mx2.outputs[0], o2.inputs["Surface"])
        def one(cx, cy, scx, scy, rot, k):
            bpy.ops.mesh.primitive_plane_add(size=2.0, location=(cx, cy, z2 + 0.004)); sp2 = bpy.context.object; sp2.name = "발밑그림자"; sp2.scale = (scx, scy, 1); sp2.rotation_euler.z = rot
            sp2["그늘"] = k; sp2.data.materials.append(sm_); sp2.visible_shadow = False; sp2.visible_diffuse = False; sp2.visible_glossy = False
        one(xx, yy + 0.02, sx, sy, 0.0, 1.0)
        if cast and float(opt("--긴그림자", "0" if opt("--소품", "숲") == "비골목" else "0.55")) > 0:                 # 주 조명이 앞 왼쪽 위(렘브란트)라 그림자는 뒤 오른쪽으로
            L_ = float(opt("--그림자길이", "0.9")); an_ = math.radians(float(opt("--그림자방향", "45")))
            one(xx + math.sin(an_) * L_ * 0.5, yy + math.cos(an_) * L_ * 0.5, 0.22, L_ * 0.55, -an_, float(opt("--긴그림자", "0.55")))
    DXP = float(opt("--인물옆", "0"))                                     # 두 사람을 따로 찍어 합칠 때(사용자 2026-12-03 아나운서1 기타·4 아코디언): 인물은 그대로 두고 무대·소품·빛·카메라를 통째로 옆으로
    if DXP != 0:                                                         #   → 사진 속 무대 x=DXP 자리에 선 것처럼, 두 번 찍어도 배경이 한 픽셀도 다르지 않아 반씩 이어 붙일 수 있음
        DYP = float(opt("--인물앞", "0"))                                  # 앞(카메라 쪽, -)으로도 — 사진 속 땅에 누운 톱니를 밟고 선 것처럼 보였음
        h_ = bvh.ray_cast(V((DXP, DYP, gz + 0.9)), V((0, 0, -1))); dz = float(h_[0].z) - gz if h_[0] is not None and abs(float(h_[0].z) - gz) < 0.3 else 0.0
        keep_ = ("빛줄기", "기계곤충", "사진", "햇살", "숲빛", "뒤윤곽", "증기", "빛티끌")   # 두 사람 발밑·몸 앞 소품은 숨김 (압력계가 다리를 가리고 톱니 위에 올라섬)
        nh_ = 0
        for o_ in set(bpy.data.objects) - _before:
            if o_.type not in ("MESH", "CURVE") or o_ in [ob] + LAYOBS or any(o_.name.startswith(k_) for k_ in keep_): continue
            bb_ = [o_.matrix_world @ V(c_) for c_ in o_.bound_box]; x0_, x1_ = min(b.x for b in bb_), max(b.x for b in bb_); y0_, y1_ = min(b.y for b in bb_), max(b.y for b in bb_)
            if max(x1_ - x0_, y1_ - y0_) > 3.0 or max(o_.dimensions) < 0.03 or min(b.z for b in bb_) > gz + 1.2: continue   # 빛 티끌·이슬 같은 아주 작은 건 그대로        # 큰 관·땅 같은 건 그대로
            R_ = float(opt("--발밑비움", "0.5")); hit_ = False
            for xx in (-abs(DXP), abs(DXP)):                                # 소품 상자가 사람 둘레 원(앞쪽은 조금 더 넓게)과 겹치면
                if x0_ < xx + R_ and x1_ > xx - R_ and y0_ < DYP + 0.5 and y1_ > DYP - float(opt("--앞비움", "2.2")): hit_ = True   # 사람 자리 + 카메라 쪽 앞길(높은 카메라라 1~2m 앞 소품이 다리·발을 가렸음)
            if hit_:
                o_.hide_render = True; o_.hide_viewport = True; nh_ += 1
        print(f"  사진 무대: 두 사람 자리 둘레 소품 {nh_}개 숨김")
        for xx in (-abs(DXP), abs(DXP)):
            h2 = bvh.ray_cast(V((xx, DYP, gz + 0.9)), V((0, 0, -1))); z2 = float(h2[0].z) if h2[0] is not None and abs(float(h2[0].z) - gz) < 0.3 else gz
            foot_shadow(xx, DYP, z2)
        G_ = bpy.data.objects.new("무대묶음", None); sc.collection.objects.link(G_)
        for o_ in set(bpy.data.objects) - _before:
            if o_ is not G_ and o_.parent is None: o_.parent = G_
        G_.location = (-DXP, -DYP, -dz); sh = V((-DXP, -DYP, -dz)); CAM["loc"] = CAM["loc"] + sh
        if "hero" in CAM: CAM["hero"] = CAM["hero"] + sh
        CAM["shift"] = sh; bpy.context.view_layer.update(); print(f"  사진 무대: 인물이 무대 x {DXP:+.2f}m 에 서게 무대를 옮김 (땅 높이 차 {dz:+.2f}m)")
    NB_ = int(opt("--떠있는공", "0"))
    if NB_ > 0:                                                          # 무중력으로 떠 있는 작은 색 공들 (사용자 2026-12-04 '작은 다양한 색들의 공들이 공중에 무중력으로 떠있는 것도') — 영상에선 천천히 둥실둥실
        rb_ = np.random.default_rng(int(opt("--공씨앗", "3")))
        HEX_ = opt("--공색", "F49AA0,9BD3F0,A8E2C4,F8E08A,C7B5EC,F7B98C,FFFFFF,F5A7D0").split(",")
        def lin_(h): return tuple(((int(h[i:i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4))
        mats_ = []
        for h_ in HEX_:
            m_ = bpy.data.materials.new("떠있는공_" + h_); m_.use_nodes = True; b_ = m_.node_tree.nodes["Principled BSDF"]
            b_.inputs["Base Color"].default_value = (*lin_(h_), 1); b_.inputs["Roughness"].default_value = 0.22
            if "Coat Weight" in b_.inputs: b_.inputs["Coat Weight"].default_value = 0.6
            mats_.append(m_)
        balls_ = []; tries_ = 0
        while len(balls_) < NB_ and tries_ < NB_ * 50:
            tries_ += 1
            x_, y_, z_ = float(rb_.uniform(-2.6, 2.6)), float(rb_.uniform(-2.0, 2.6)), float(rb_.uniform(0.2, 2.7))
            if abs(x_) < 0.8 and -1.1 < y_ < 1.0 and z_ < 1.95: continue        # 사람·기타·의자 자리는 비움
            if "loc" in CAM:                                                  # 카메라와 사람(머리·기타) 사이 시선도 비움 (사용자 2026-12-04 시험 영상: 큰 금색 공이 기타 앞을 가렸음)
                q_ = V((x_, y_, gz + z_)); c_ = V(CAM["loc"]); hit_ = False
                for t_z in (0.75, 1.05, 1.35):
                    e_ = V((0, 0, gz + t_z)); d_ = e_ - c_; u_ = max(0.0, min(1.0, (q_ - c_).dot(d_) / d_.length_squared))
                    if (q_ - (c_ + d_ * u_)).length < 0.55 + 0.6 * u_: hit_ = True
                if hit_: continue
            r_ = float(rb_.uniform(0.025, 0.085)) * (1.5 if y_ > 1.2 else 1.0)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=r_, segments=32, ring_count=16, location=(x_, y_, gz + z_)); b_ = bpy.context.object; b_.name = "떠있는공"
            bpy.ops.object.shade_smooth(); b_.data.materials.append(mats_[int(rb_.integers(len(mats_)))])
            balls_.append((b_, V(b_.location), float(rb_.uniform(0, 6.28)), float(rb_.uniform(0.03, 0.08))))
        print(f"  떠 있는 공 {len(balls_)}개")
        def float_(t):
            for b_, p_, ph_, am_ in balls_:
                b_.location = p_ + V((0.025 * math.sin(0.45 * t + ph_), 0.02 * math.cos(0.38 * t + ph_ * 1.3), am_ * math.sin(0.6 * t + ph_)))
        prev_ = _UPD2[0]
        _UPD2[0] = (lambda t, p=prev_: (p(t) if p else None, float_(t)))
    if DXP == 0 and opt("--발그림자", "0") != "0":                       # 한 사람(또는 두 사람 합칠 때 가운데 사람): 그 사람 발밑에도 그림자 (앉으면 의자까지 덮게 크게)
        foot_shadow(0.0, 0.0, gz, *(float(v_) for v_ in opt("--발그림자", "0.42,0.3").split(",")))
    # 진짜 그림자 (사용자 2026-12-03 '배경과 어울리는 주인공들 그림자가 없는 것 같아'): 사진 판은 스스로 빛나기만 해서 그림자를 못 받음 →
    #   해빛을 마주 보는 면(땅·인물 뒤 벽)의 밝기 SG 만큼을 '빛을 받는 면'으로 바꾸고, 그 몫을 정확히 채우는 해빛 하나(땅에만 닿음)를 둠 → 가려지지 않은 곳은 사진 그대로,
    #   인물·의자·기타가 가린 곳만 SG 만큼 어두워짐. 다른 빛(카페 창·가로등·렘브란트)은 땅에 닿지 않게 (사진 밝기가 바뀌지 않게)
    SG = float(opt("--실그림자", "0.6" if opt("--소품", "숲") == "비골목" else "0"))
    if SG > 0:
        el_ = math.radians(float(opt("--실그림자높이", "35"))); az_ = math.radians(float(opt("--실그림자방향", "192")))   # 방향 0 = 빛이 바로 앞(카메라 쪽)에서, + = 왼쪽으로 돎, 180 = 뒤에서
        #   기본 192 = 뒤 오른쪽 카페 창에서 → 그림자가 젖은 돌길 위로 카메라 쪽(앞)으로 길게 (앞에서 비추면 그림자가 사람 몸 뒤에 숨어 안 보였음). 두 사람을 반씩 합칠 때도 그림자가 제 쪽에 남음
        sun_ = bpy.data.objects.new("실그림자해", bpy.data.lights.new("실그림자해", "SUN")); sc.collection.objects.link(sun_)
        sun_.data.energy = math.pi / math.sin(el_); sun_.data.angle = math.radians(float(opt("--실그림자부드럽게", "7")))
        from_ = V((-math.sin(az_) * math.cos(el_), -math.cos(az_) * math.cos(el_), math.sin(el_)))   # 빛이 오는 쪽
        sun_.rotation_euler = (-from_).to_track_quat("-Z", "Y").to_euler()
        rc_ = bpy.data.collections.new("실그림자받는땅")
        _done_m = set()
        for o_ in [ob] + LAYOBS + [bk]:                                   # 뒤판(같은 사진 재질)도 해빛을 받아야 밝기가 그대로
            rc_.objects.link(o_); mt_ = o_.active_material
            if mt_.name in _done_m: continue
            _done_m.add(mt_.name); nt = mt_.node_tree; N_ = nt.nodes.new; Lk = nt.links.new
            em_ = next(n for n in nt.nodes if n.type == "EMISSION"); tx_ = next(n for n in nt.nodes if n.type == "TEX_IMAGE"); B_ = em_.inputs["Strength"].default_value
            out_ = em_.outputs[0].links[0].to_socket
            gm_ = N_("ShaderNodeNewGeometry"); dt_ = N_("ShaderNodeVectorMath"); dt_.operation = "DOT_PRODUCT"; dt_.inputs[1].default_value = from_; Lk(gm_.outputs["Normal"], dt_.inputs[0])   # 빛을 마주 보는 정도(cos) — 땅뿐 아니라 인물 뒤 벽·창에도 그림자
            mr_ = N_("ShaderNodeMapRange"); mr_.inputs["From Min"].default_value = 0.15; mr_.inputs["From Max"].default_value = 0.4; mr_.inputs["To Max"].default_value = SG; Lk(dt_.outputs["Value"], mr_.inputs["Value"])   # 빛을 등진 면은 그대로
            k1 = N_("ShaderNodeMath"); k1.operation = "MULTIPLY_ADD"; k1.inputs[1].default_value = -B_; k1.inputs[2].default_value = B_; Lk(mr_.outputs["Result"], k1.inputs[0]); Lk(k1.outputs[0], em_.inputs["Strength"])   # 빛나는 몫 B(1-f)
            cl_ = N_("ShaderNodeMath"); cl_.operation = "MAXIMUM"; cl_.inputs[1].default_value = 0.15; Lk(dt_.outputs["Value"], cl_.inputs[0])
            dv_ = N_("ShaderNodeMath"); dv_.operation = "DIVIDE"; dv_.inputs[0].default_value = math.sin(el_) * B_; Lk(cl_.outputs[0], dv_.inputs[1])   # 기울어 빛을 덜 받는 면은 그만큼 키워 사진 밝기와 똑같이
            k2 = N_("ShaderNodeMath"); k2.operation = "MULTIPLY"; Lk(dv_.outputs[0], k2.inputs[1]); Lk(mr_.outputs["Result"], k2.inputs[0])
            cm_ = N_("ShaderNodeMix"); cm_.data_type = "RGBA"; cm_.blend_type = "MULTIPLY"; cm_.inputs["Factor"].default_value = 1.0
            Lk(tx_.outputs["Color"], cm_.inputs[6]); Lk(k2.outputs[0], cm_.inputs[7]); df_ = N_("ShaderNodeBsdfDiffuse"); Lk(cm_.outputs[2], df_.inputs["Color"])
            ad_ = N_("ShaderNodeAddShader"); Lk(em_.outputs[0], ad_.inputs[0]); Lk(df_.outputs[0], ad_.inputs[1]); Lk(ad_.outputs[0], out_)
        sun_.light_linking.receiver_collection = rc_                     # 해빛은 땅에만 (인물·소품은 이 빛을 안 받음)
        def _ground_only(*_):                                            # 찍기 직전: 다른 빛은 사진 판 말고 모든 것에만 닿게 (나중에 만든 인물·빛까지 — 사진 밝기가 바뀌지 않게)
            inc_ = bpy.data.collections.get("실그림자땅말고") or bpy.data.collections.new("실그림자땅말고")
            for o_ in bpy.data.objects:
                if o_.type in ("MESH", "CURVE", "SURFACE", "META", "FONT", "CURVES", "POINTCLOUD", "VOLUME") and o_.name not in rc_.objects and o_.name not in inc_.objects: inc_.objects.link(o_)
            for l_ in bpy.data.objects:
                if l_.type == "LIGHT" and l_.name != sun_.name and not l_.name.startswith("건물전환"): l_.light_linking.receiver_collection = inc_
        bpy.app.handlers.render_pre.append(_ground_only); _ground_only()
        print(f"  진짜 그림자: 땅 밝기의 {SG:.0%} 를 해빛(높이 {math.degrees(el_):.0f}°, 방향 {math.degrees(az_):.0f}°)으로 — 인물이 가린 곳만 어두워짐")
    # 사진 속 네온사인 깜빡임 (사용자 2026-12-03 '배경의 네온사인은 깜빡이게'): 간판 상자 안 밝고 진한 색 픽셀(+번진 빛)을 무리마다 따로 어둡게 → 영상에서 지직 꺼졌다 켜짐
    #   --네온깜빡 "x0,y0,x1,y1;..." (사진 위 왼쪽 0 ~ 오른쪽 아래 1, 최대 4무리), 비골목은 기본 4곳 (NEO 간판·파란 간판·초록 세로 간판·작은 분홍 둥근 간판). 같은 무리의 3D 네온 빛(네온분홍·네온청록)도 함께
    NB_ = opt("--네온깜빡", "0.312,0.322,0.355,0.388;0.262,0.358,0.315,0.400;0.328,0.495,0.348,0.572;0.280,0.478,0.298,0.512" if opt("--소품", "숲") == "비골목" else "")
    if NB_ and NB_ != "0":
        W0, H0 = img.size; px_ = np.empty(W0 * H0 * 4, np.float32); img.pixels.foreach_get(px_); px_ = px_.reshape(H0, W0, 4)[::-1, :, :3]   # 위가 0행으로
        mx_ = px_.max(2); sa_ = (mx_ - px_.min(2)) / np.maximum(mx_, 1e-4); wt_ = np.clip((mx_ - 0.22) / 0.45, 0, 1) * np.clip((sa_ - 0.12) / 0.3, 0, 1)
        MK = np.zeros((H0, W0, 4), np.float32); MK[..., 3] = 1
        for k_, bx_ in enumerate(NB_.split(";")[:4]):
            x0, y0, x1, y1 = (float(v_) for v_ in bx_.split(",")); fe_ = 0.012
            xs_ = np.clip(np.minimum(np.arange(W0) / W0 - (x0 - fe_), (x1 + fe_) - np.arange(W0) / W0) / (2 * fe_), 0, 1); ys_ = np.clip(np.minimum(np.arange(H0) / H0 - (y0 - fe_), (y1 + fe_) - np.arange(H0) / H0) / (2 * fe_), 0, 1)
            ch_ = wt_ * ys_[:, None] * xs_[None, :]
            for _ in range(3): ch_ = (ch_ + np.roll(ch_, 3, 0) + np.roll(ch_, -3, 0) + np.roll(ch_, 3, 1) + np.roll(ch_, -3, 1)) / 5   # 번진 빛까지 부드럽게
            if k_ < 3: MK[..., k_] = np.maximum(MK[..., k_], np.clip(ch_ * 1.6, 0, 1))
            else: MK[..., 0] = np.maximum(MK[..., 0], 0); MK[..., 3] = 1 - np.clip(ch_ * 1.6, 0, 1)   # 넷째 무리는 알파(1 - 가림)에
        nimg_ = bpy.data.images.new("네온가림", W0, H0, alpha=True, float_buffer=False); nimg_.colorspace_settings.name = "Non-Color"; nimg_.pixels.foreach_set(MK[::-1].reshape(-1)); nimg_.pack()
        NV_ = []
        for o_ in [ob] + LAYOBS + [bk]:
            nt = o_.active_material.node_tree
            if any(n_.name == "네온가림" for n_ in nt.nodes): continue
            N_ = nt.nodes.new; Lk = nt.links.new; em_ = next(n_ for n_ in nt.nodes if n_.type == "EMISSION"); tx_ = next(n_ for n_ in nt.nodes if n_.type == "TEX_IMAGE")
            uvn_ = N_("ShaderNodeUVMap"); nx_ = N_("ShaderNodeTexImage"); nx_.name = "네온가림"; nx_.image = nimg_; nx_.extension = "EXTEND"
            if tx_.inputs["Vector"].is_linked: Lk(tx_.inputs["Vector"].links[0].from_socket, nx_.inputs["Vector"])
            sp_ = N_("ShaderNodeSeparateColor"); Lk(nx_.outputs["Color"], sp_.inputs[0])
            iv_ = N_("ShaderNodeMath"); iv_.operation = "SUBTRACT"; iv_.inputs[0].default_value = 1.0; Lk(nx_.outputs["Alpha"], iv_.inputs[1])
            acc_ = None; vals_ = []
            for k_, so_ in enumerate((sp_.outputs[0], sp_.outputs[1], sp_.outputs[2], iv_.outputs[0])):
                vn_ = N_("ShaderNodeValue"); vn_.outputs[0].default_value = 0.0; vals_.append(vn_)
                mu_ = N_("ShaderNodeMath"); mu_.operation = "MULTIPLY"; Lk(so_, mu_.inputs[0]); Lk(vn_.outputs[0], mu_.inputs[1])
                if acc_ is None: acc_ = mu_
                else: ad_ = N_("ShaderNodeMath"); ad_.operation = "ADD"; Lk(acc_.outputs[0], ad_.inputs[0]); Lk(mu_.outputs[0], ad_.inputs[1]); acc_ = ad_
            dim_ = N_("ShaderNodeMath"); dim_.operation = "SUBTRACT"; dim_.inputs[0].default_value = 1.0; dim_.use_clamp = True; Lk(acc_.outputs[0], dim_.inputs[1])
            cm_ = N_("ShaderNodeMix"); cm_.data_type = "RGBA"; cm_.blend_type = "MULTIPLY"; cm_.inputs["Factor"].default_value = 1.0
            Lk(tx_.outputs["Color"], cm_.inputs[6]); Lk(dim_.outputs[0], cm_.inputs[7])
            for l_ in list(tx_.outputs["Color"].links):
                if l_.to_node.name != cm_.name: Lk(cm_.outputs[2], l_.to_socket)    # 사진 색을 쓰는 곳(빛남·해빛 받는 면) 모두 깜빡인 색으로 (노드를 `is` 로 견주면 늘 달라 제 자신에 이어 고리가 생겨 사진이 검게 나왔음)
            NV_.append(vals_)
        NL_ = {n_: (bpy.data.objects[n_], bpy.data.objects[n_].data.energy) for n_ in ("네온분홍", "네온청록") if n_ in bpy.data.objects}
        SEED_ = int(opt("--네온씨앗", "7"))
        def _neon_level(k_, t_):                                         # 0 = 켜짐, 0.85 = 꺼짐. 무리마다 다른 박자: 대개 켜져 있다가 가끔 지직지직, 셋째(초록)는 고장 난 듯 자주
            r_ = np.random.default_rng(SEED_ * 100 + k_ * 7919 + int(t_ * 12))   # 1/12초 칸마다
            per_ = (5.5, 7.0, 2.2, 4.0)[k_]; ph_ = (t_ + k_ * 1.7) % per_
            if ph_ < (0.6, 0.45, 0.9, 0.5)[k_]: return 0.85 if r_.random() < 0.55 else 0.1 * r_.random()   # 깜빡이는 구간
            return 0.05 * r_.random()                                     # 켜져 있을 땐 아주 살짝 떨림
        def _neon(t_):
            lv_ = [_neon_level(k_, t_) for k_ in range(4)]
            for vals_ in NV_:
                for k_, vn_ in enumerate(vals_): vn_.outputs[0].default_value = lv_[k_]
            for n_, (L_, e0_) in NL_.items(): L_.data.energy = e0_ * (1 - (lv_[0] if n_ == "네온분홍" else lv_[1]))
        _UPD2[0] = _neon; _neon(0.0)
        print(f"  네온 깜빡임: 사진 간판 {len(NB_.split(';'))}곳 (+3D 네온 빛 {len(NL_)}개)")
    print(f"  사진 무대: 격자 {NX}×{NY}, 설 땅 높이 {gz:+.2f}m, 사진 카메라 {tuple(round(c, 2) for c in P0)} 렌즈 {18.0 / fw:.0f}mm, 화면 아래 끝 땅 y {YB:+.2f}")
    return gz
