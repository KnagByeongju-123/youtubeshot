"""비스트로 무대 (사용자 2026-12-04 '배경을 블렌더에서 만드는 게 낫겠어, 아니면 비스트로에서 선택' → '비스트로로 샘플샷', '비상업용으로 할게')
   Amazon Lumberyard Bistro (NVIDIA ORCA, CC BY 4.0 — 설명란에 출처: "배경: Amazon Lumberyard Bistro, Open Research Content Archive (ORCA), CC BY 4.0")
   파리 거리 카페 바깥 무대(BistroExterior.fbx, 약 280만 삼각형) — 진짜 3D 라 카메라가 360° 돌아도 늘어지지 않음
   · 준비(한 번): .bpy_venv/bin/python -I 실사3D/비스트로무대.py 준비  → models/받은자료/비스트로/비스트로_바깥.blend
       FBX 를 불러와 재질을 고침: BaseColor(+알파 = 투명), Specular 그림(R 가림·G 거칠기·B 금속), Normal(DirectX → 초록 뒤집음), Emissive
   · 불러 쓰기: exec 후 build(sc, opt) — 무대를 붙이고 --비스트로자리 x,y(m) 가 원점(인물 자리)에 오게 옮기고 --비스트로방위 도 만큼 돌림,
       하늘 HDR(san_giuseppe_bridge, Poly Haven CC0) + 해. 반환: 인물 발밑 땅 높이(0)
   받기: curl -L -o Bistro_v5_2.zip https://developer.nvidia.com/bistro (약 900MB) → models/받은자료/비스트로/ 에 풀기(Interior 는 빼도 됨)
"""
import bpy, os, sys, math
from mathutils import Vector as V, Matrix
_HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.join(os.getcwd(), "실사3D")
ROOT = os.path.dirname(_HERE)
SRC = os.path.join(ROOT, "models", "받은자료", "비스트로", "Bistro_v5_2")
BLEND = os.path.join(ROOT, "models", "받은자료", "비스트로", "비스트로_바깥.blend")
TEX = os.path.join(SRC, "Textures")


def _tex(nt, path, non_color=False):
    n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(path, check_existing=True)
    if non_color: n.image.colorspace_settings.name = "Non-Color"
    return n


def fix_materials():
    """FBX 불러오기가 엉터리로 이은 재질을 Bistro 규칙(metal-rough)대로 다시 이음"""
    have = {f.lower(): f for f in os.listdir(TEX)}
    def find(base, kind):
        for cand in (f"{base}_{kind}.dds",):
            if cand.lower() in have: return os.path.join(TEX, have[cand.lower()])
        return None
    done = 0
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        nt = m.node_tree
        imgs = [n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image]
        base = None
        for n in imgs:
            nm = os.path.splitext(os.path.basename(n.image.filepath))[0]
            for k in ("_BaseColor", "_Specular", "_Normal", "_Emissive"):
                if nm.endswith(k): base = nm[: -len(k)]
        if base is None: base = m.name
        bc, spc, nor, emi = find(base, "BaseColor"), find(base, "Specular"), find(base, "Normal"), find(base, "Emissive")
        if not bc: continue
        nt.nodes.clear(); L = nt.links.new
        out = nt.nodes.new("ShaderNodeOutputMaterial"); bs = nt.nodes.new("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
        t = _tex(nt, bc); L(t.outputs["Color"], bs.inputs["Base Color"])
        opaque = True
        if t.image.depth == 32 or t.image.alpha_mode != "NONE":
            L(t.outputs["Alpha"], bs.inputs["Alpha"]); opaque = False
        if spc:
            s = _tex(nt, spc, True); sp = nt.nodes.new("ShaderNodeSeparateColor"); L(s.outputs["Color"], sp.inputs[0])
            L(sp.outputs["Green"], bs.inputs["Roughness"]); L(sp.outputs["Blue"], bs.inputs["Metallic"])
        else:
            bs.inputs["Roughness"].default_value = 0.7
        if nor:
            n_ = _tex(nt, nor, True); sp2 = nt.nodes.new("ShaderNodeSeparateColor"); L(n_.outputs["Color"], sp2.inputs[0])
            inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; L(sp2.outputs["Green"], inv.inputs[1])
            cb = nt.nodes.new("ShaderNodeCombineColor"); L(sp2.outputs["Red"], cb.inputs[0]); L(inv.outputs[0], cb.inputs[1]); L(sp2.outputs["Blue"], cb.inputs[2])
            nm_ = nt.nodes.new("ShaderNodeNormalMap"); L(cb.outputs[0], nm_.inputs["Color"]); L(nm_.outputs[0], bs.inputs["Normal"])
        if emi:
            e = _tex(nt, emi); L(e.outputs["Color"], bs.inputs["Emission Color"]); bs.inputs["Emission Strength"].default_value = 1.0
        done += 1
    print("재질 고침", done, "/", len(bpy.data.materials))


def prepare():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import addon_utils; addon_utils.enable("io_scene_fbx", default_set=True)
    import io_scene_fbx.import_fbx as _imp                              # 블렌더 5.0 FBX 불러오기 버그(조명의 cast_shadow) → 조명은 빈 점광으로
    _orig = _imp.blen_read_light
    def _safe(*a, **k):
        try: return _orig(*a, **k)
        except AttributeError: return bpy.data.lights.new("빈빛", "POINT")
    _imp.blen_read_light = _safe
    bpy.ops.import_scene.fbx(filepath=os.path.join(SRC, "BistroExterior.fbx"))
    for o in list(bpy.data.objects):
        if o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o)
    fix_materials()
    ms = [o for o in bpy.data.objects if o.type == "MESH"]
    lo = V((min(min((o.matrix_world @ V(b))[i] for b in o.bound_box) for o in ms) for i in range(3)))
    hi = V((max(max((o.matrix_world @ V(b))[i] for b in o.bound_box) for o in ms) for i in range(3)))
    print("물체", len(ms), "범위", tuple(round(x, 2) for x in lo), tuple(round(x, 2) for x in hi))
    bpy.ops.wm.save_as_mainfile(filepath=BLEND); print("저장", BLEND)


def build(sc, opt):
    """비스트로 무대를 지금 장면에 붙임. 인물은 원점에 서 있다고 봄"""
    with bpy.data.libraries.load(BLEND) as (f, t): t.objects = list(f.objects)
    col = bpy.data.collections.new("비스트로"); sc.collection.children.link(col)
    roots = []
    for o in t.objects:
        if o is None: continue
        col.objects.link(o)
        if o.parent is None: roots.append(o)
    x, y = (float(v) for v in opt("--비스트로자리", "-8.1,-9.7").split(","))   # 기본 = 카페(빨간 차양) 앞 길
    rz = math.radians(float(opt("--비스트로방위", "0")))
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, *_ = sc.ray_cast(dg, V((x, y, 60.0)), V((0, 0, -1)))
    z0 = float(opt("--비스트로땅", str(loc.z if hit else 0.0))); print("비스트로 땅 높이", round(z0, 3), "맞음" if hit else "못 찾음")
    M = Matrix.Rotation(rz, 4, "Z") @ Matrix.Translation(V((-x, -y, -z0)))
    for o in roots: o.matrix_world = M @ o.matrix_world
    # 하늘: HDR + 해
    wd = sc.world or bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree; nt.nodes.clear()
    sky = opt("--하늘파일", "")                                           # 노을: --하늘파일 models/받은자료/하늘/venice_sunset_4k.hdr (Poly Haven CC0, 사용자 2026-12-04 '노을 진 저녁')
    env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(sky if sky else os.path.join(SRC, "san_giuseppe_bridge_4k.hdr"))
    mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    hz = float(opt("--하늘방위", "0"))
    if opt("--하늘해맞춤", "0") != "0": hz = float(opt("--해방위", "-40")) - 90   # HDR 가운데(해)를 해 빛 방향에 맞춤
    mp.inputs["Rotation"].default_value[2] = math.radians(hz); nt.links.new(mp.outputs[0], env.inputs["Vector"])
    bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = float(opt("--하늘밝기", "1.0")); nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], nt.nodes.new("ShaderNodeOutputWorld").inputs["Surface"])
    if float(opt("--해세기", "3.0")) > 0:
        sun = bpy.data.objects.new("해", bpy.data.lights.new("해", "SUN")); sc.collection.objects.link(sun)
        sun.data.energy = float(opt("--해세기", "3.0")); sun.data.angle = math.radians(2.0); sun.data.color = tuple(float(v) for v in opt("--해색", "1.0,0.93,0.82").split(","))
        el, az = math.radians(float(opt("--해높이", "35"))), math.radians(float(opt("--해방위", "-40")))
        sun.rotation_euler = (math.pi / 2 - el, 0, az)
    lamp = float(opt("--불빛", "1"))                                      # 가로등·창문 불빛 세기 배율(저녁엔 키움)
    if lamp != 1:
        n_ = 0
        for o in col.objects:
            for sl in getattr(o, "material_slots", []):
                m = sl.material
                if m and m.use_nodes and not m.get("불빛됨"):
                    for nd in m.node_tree.nodes:
                        if nd.type == "BSDF_PRINCIPLED" and nd.inputs["Emission Color"].is_linked:
                            nd.inputs["Emission Strength"].default_value = lamp; n_ += 1
                    m["불빛됨"] = 1
        print("불빛 재질", n_, "개 ×", lamp)
    print("비스트로 무대: 자리", (x, y), "방위", math.degrees(rz))
    return 0.0


if __name__ == "__main__" and "준비" in sys.argv:
    prepare()
