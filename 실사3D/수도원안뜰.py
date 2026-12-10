"""덩굴 덮인 수도원 안뜰 유적 (사용자 2026-12-10 '산미겔·비스트로·스폰자 부품으로 유적지' → '덩굴 덮인 수도원 안뜰, 저녁 노을, 연주자 세워줘')

부품: 스폰자 궁전 회랑(기둥·아치·벽, Crytek 공개 + McGuire 정리) — 천·깃대·사슬·매단 화분은 빼고, 한쪽(+Y) 지붕·2층 천장을 무너뜨려 하늘이 보임
      덩굴 = 비스트로(Amazon Lumberyard, CC BY 4.0) 담쟁이 잎 카드를 벽·기둥에 흩어 붙임
      안뜰 바닥 = 가운데 돌길만 남기고 흙 + 이끼·고사리·이끼 낀 돌(Poly Haven, CC0)
      노을 = 낮은 주황 해(무너진 쪽에서 비침) + 하늘
사용: .bpy_venv/bin/python -I 실사3D/수도원안뜰.py -- <결과.png> [--카메라 x,y,z,보는x,보는y,보는z,렌즈] [--크기 960x540] [--샘플 32]
      .bpy_venv/bin/python -I 실사3D/수도원안뜰.py -- 저장      → models/수도원/수도원_안뜰.blend (바이올린_오르빗샷 --무대 수도원 이 불러씀)
      [--해높이 14] [--해방향 -70] [--덩굴 1.0 (빽빽함)] [--시드 3]
좌표: 인물 자리 = 원점 근처(안뜰 가운데 돌길, 땅 z=0), 안뜰은 x 방향으로 길쭉(−9.6~8.3), 폭 y −1.5~2.2
출처(설명란): Sponza(Crytek, Morgan McGuire 정리), Amazon Lumberyard Bistro(CC BY 4.0), Poly Haven(CC0)
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector as V, Matrix, Euler, noise
from mathutils.bvhtree import BVHTree

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(k, d): return a[a.index(k) + 1] if k in a else d
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
M = lambda *p: os.path.join(ROOT, "models", *p)
SEED = int(opt("--시드", "3")); random.seed(SEED)
CX, CY = -0.65, 0.35                       # 안뜰 가운데 (연주자 자리)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ── 1. 스폰자 회랑 ──
bpy.ops.wm.obj_import(filepath=M("sponza", "sponza.obj"))
SP = sc.objects[0]; SP.name = "회랑"; SP.scale = (0.01,) * 3
bpy.context.view_layer.objects.active = SP; SP.select_set(True); bpy.ops.object.transform_apply(scale=True)
me = SP.data
DROP = {"fabric_a", "fabric_c", "fabric_d", "fabric_e", "fabric_f", "fabric_g", "flagpole", "chain", "vase_hanging"}
# 폐허(사용자 2026-12-10 '천정이 없고 벽이 무너져 있는 정도'): 지붕·천장(둥근 천장 포함)은 모두 없앰,
#   벽·기둥·아치는 들쭉날쭉한 높이 선 위를 잘라 무너진 모습(남는 높이 = 4~12m, 잡음으로 덩어리지게) — --무너짐 0 이면 안 무너짐
RUIN = float(opt("--무너짐", "1.0"))
def wall_top(c):
    n = noise.noise(V((c.x * 0.16, c.y * 0.16, 3.1 + SEED))) + 0.45 * noise.noise(V((c.x * 0.6, c.y * 0.6, 9.7)))
    return 9.6 - RUIN * (3.2 + 3.6 * n)
def collapsed(c): return c.z > wall_top(c)
bm = bmesh.new(); bm.from_mesh(me)
mats = [m.name if m else "" for m in me.materials]
kill = [f for f in bm.faces if mats[f.material_index] in DROP or mats[f.material_index] in ("roof", "ceiling") or (mats[f.material_index] not in ("leaf",) and collapsed(f.calc_center_median()))
        or (mats[f.material_index] == "leaf" and f.calc_center_median().z > wall_top(f.calc_center_median()) - 0.5)]
bmesh.ops.delete(bm, geom=kill, context="FACES"); bm.to_mesh(me); bm.free()
print(f"회랑: 면 {len(me.polygons)}개 (뺀 면 {len(kill)})")

# 세월: 스폰자 겉면에 때·이끼(아래쪽·윗면 초록) 덧입힘
def age(m, moss=1.0):
    if not m or not m.node_tree: return
    N = m.node_tree.nodes; L = m.node_tree.links
    bs = next((n for n in N if n.type == "BSDF_PRINCIPLED"), None)
    if bs is None or not bs.inputs["Base Color"].links: return
    src = bs.inputs["Base Color"].links[0].from_socket; geo = N.new("ShaderNodeNewGeometry")
    def nz(s, d=6):
        n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = s; n.inputs["Detail"].default_value = d; L.new(geo.outputs["Position"], n.inputs["Vector"]); return n.outputs["Fac"]
    def rng(f, lo, hi, amt):
        r = N.new("ShaderNodeMapRange"); r.inputs[1].default_value = lo; r.inputs[2].default_value = hi; r.inputs[3].default_value = 0; r.inputs[4].default_value = amt; L.new(f, r.inputs[0]); return r.outputs[0]
    def mix(f, A, col, mode="MIX"):
        x = N.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = mode; L.new(f, x.inputs["Factor"]); L.new(A, x.inputs[6]); x.inputs[7].default_value = (*col, 1); return x.outputs[2]
    c = mix(rng(nz(0.6), 0.4, 0.75, 0.65), src, (0.42, 0.37, 0.3), "MULTIPLY")          # 묵은 때
    sz = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sz.inputs[0])
    low = N.new("ShaderNodeMapRange"); low.inputs[1].default_value = 2.2; low.inputs[2].default_value = 0.0; low.inputs[3].default_value = 0; low.inputs[4].default_value = 1
    L.new(sz.outputs["Z"], low.inputs[0])
    sn = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sn.inputs[0])
    up = N.new("ShaderNodeMapRange"); up.inputs[1].default_value = 0.4; up.inputs[2].default_value = 0.9; L.new(sn.outputs["Z"], up.inputs[0])
    ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; ad.use_clamp = True; L.new(low.outputs[0], ad.inputs[0]); L.new(up.outputs[0], ad.inputs[1])
    mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; L.new(ad.outputs[0], mm.inputs[0]); L.new(rng(nz(1.8, 10), 0.42, 0.62, moss), mm.inputs[1])
    c = mix(mm.outputs[0], c, (0.11, 0.15, 0.05))                                          # 이끼
    L.new(c, bs.inputs["Base Color"])
    if "Specular IOR Level" in bs.inputs: bs.inputs["Specular IOR Level"].default_value = 0.25
    bs.inputs["Roughness"].default_value = 0.85
    for l in list(bs.inputs["Roughness"].links): m.node_tree.links.remove(l)
for m in me.materials:
    if m and m.name in ("bricks", "arch", "column_a", "column_b", "column_c", "details", "Material__298", "floor", "ceiling", "roof", "vase", "vase_round", "Material__25"):
        age(m, 0.9 if m.name not in ("roof", "ceiling") else 0.5)

# ── 2. 부품 불러오기 ──
LIB = bpy.data.collections.new("_부품"); sc.collection.children.link(LIB); LIB.hide_render = True; LIB.hide_viewport = True
def lib(path, want=None):
    with bpy.data.libraries.load(path, link=False) as (s, d): d.objects = [n for n in s.objects if (want is None or want(n))]
    out = []
    for o in d.objects:
        if o is None: continue
        LIB.objects.link(o); out.append(o)
    return out

# 담쟁이 잎 카드: 비스트로 담쟁이 잎 덩어리를 낱장(떨어진 조각)으로 나눠 20장 고름
ivy_src = lib(M("bistro", "Bistro_외부.blend"), lambda n: n == "Bistro_Research_Exterior_Ivy_Ivy_4013")
IVY = bpy.data.collections.new("_담쟁이"); LIB.children.link(IVY)
if ivy_src:
    src = ivy_src[0]; src.data = src.data.copy()
    bm = bmesh.new(); bm.from_mesh(src.data); bm.transform(src.matrix_world)
    bm.verts.ensure_lookup_table(); seen = set(); parts = []
    for f in bm.faces:
        if f.index in seen: continue
        stack = [f]; grp = []
        while stack:
            g = stack.pop()
            if g.index in seen: continue
            seen.add(g.index); grp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: stack.append(h)
        parts.append(grp)
    random.shuffle(parts); parts = [p for p in parts if len(p) <= 40][:24]
    bm.faces.ensure_lookup_table()
    for i, grp in enumerate(parts):
        b2 = bmesh.new(); vm = {}; uvl = bm.loops.layers.uv.active; uv2 = b2.loops.layers.uv.new("UVMap")
        for f in grp:
            vs = []
            for v in f.verts:
                if v.index not in vm: vm[v.index] = b2.verts.new(v.co)
                vs.append(vm[v.index])
            try: nf = b2.faces.new(vs)
            except ValueError: continue
            if uvl:
                for l2, l1 in zip(nf.loops, f.loops): l2[uv2].uv = l1[uvl].uv
        cen = sum((v.co for v in b2.verts), V()) / max(1, len(b2.verts))
        # 카드 평면 → 위 = +Z, 앞 = -Y 로 눕혀 맞춤(평균 법선이 +Z 가 되게)
        nrm = sum((f.normal for f in b2.faces), V()); nrm = nrm.normalized() if nrm.length > 1e-6 else V((0, 0, 1))
        rot = nrm.rotation_difference(V((0, 0, 1))).to_matrix().to_4x4()
        bmesh.ops.transform(b2, matrix=rot @ Matrix.Translation(-cen), verts=b2.verts)
        dm = bpy.data.meshes.new(f"잎{i}"); b2.to_mesh(dm); b2.free()
        for mt in src.data.materials: dm.materials.append(mt)
        ob = bpy.data.objects.new(f"잎{i}", dm); IVY.objects.link(ob)
    bm.free()
    print(f"담쟁이 잎 카드 {len(IVY.objects)}장 (비스트로)")

# 고사리·이끼·이끼 돌 (Poly Haven)
GREEN = bpy.data.collections.new("_풀"); LIB.children.link(GREEN); ROCKS = bpy.data.collections.new("_돌"); LIB.children.link(ROCKS)
for nm, col in (("fern_02", GREEN), ("moss_01", GREEN), ("rock_moss_set_01", ROCKS)):   # 이끼는 가벼운 LOD2 만(LOD0 은 무거움)
    p = M("polyhaven", nm, f"{nm}_1k.blend")
    if not os.path.exists(p): print("없음:", p); continue
    for o in lib(p, lambda n: True):
        if o.type == "MESH" and not any(k in o.name for k in ("LOD0", "LOD1", "geometry_nodes")):
            for c in list(o.users_collection): c.objects.unlink(o)
            col.objects.link(o); o.location = (0, 0, 0); o.parent = None
print("풀", [o.name for o in GREEN.objects], "돌", [o.name for o in ROCKS.objects])

def scatter(name, pts, coll, base_z_rot=True):
    """점 목록 [(위치, 회전(Euler), 크기)] 에 coll 의 물체를 골고루(무작위) 인스턴스 — 기하 노드 Instance on Points"""
    m = bpy.data.meshes.new(name); m.from_pydata([p[0] for p in pts], [], [])
    ra = m.attributes.new("rot", "FLOAT_VECTOR", "POINT"); sa = m.attributes.new("sca", "FLOAT", "POINT")
    ra.data.foreach_set("vector", [c for p in pts for c in p[1]]); sa.data.foreach_set("value", [p[2] for p in pts])
    ob = bpy.data.objects.new(name, m); sc.collection.objects.link(ob)
    gn = bpy.data.node_groups.new(name, "GeometryNodeTree")
    gn.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); gn.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = gn.nodes; L = gn.links; gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    m2p = N.new("GeometryNodeMeshToPoints"); ci = N.new("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = coll
    ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    iop = N.new("GeometryNodeInstanceOnPoints"); iop.inputs["Pick Instance"].default_value = True
    rnd = N.new("FunctionNodeRandomValue"); rnd.data_type = "INT"; rnd.inputs["Min"].default_value = 0; rnd.inputs["Max"].default_value = len(coll.objects) - 1
    rnd.inputs["Seed"].default_value = SEED
    ar = N.new("GeometryNodeInputNamedAttribute"); ar.data_type = "FLOAT_VECTOR"; ar.inputs["Name"].default_value = "rot"
    asx = N.new("GeometryNodeInputNamedAttribute"); asx.data_type = "FLOAT"; asx.inputs["Name"].default_value = "sca"
    L.new(gi.outputs[0], m2p.inputs["Mesh"]); L.new(m2p.outputs[0], iop.inputs["Points"]); L.new(ci.outputs[0], iop.inputs["Instance"])
    L.new(rnd.outputs[2], iop.inputs["Instance Index"]); L.new(ar.outputs["Attribute"], iop.inputs["Rotation"]); L.new(asx.outputs["Attribute"], iop.inputs["Scale"])
    L.new(iop.outputs[0], go.inputs[0])
    md = ob.modifiers.new(name, "NODES"); md.node_group = gn
    return ob

# ── 3. 담쟁이: 벽·기둥 겉면에 잎 카드를 흩어 붙임(아래에서 자라 오르는 모양 + 무리지어) ──
DENS = float(opt("--덩굴", "1.0"))
WALLM = {"bricks", "arch", "column_a", "column_b", "column_c", "details", "Material__298"}
mats = [m.name if m else "" for m in me.materials]
me.calc_loop_triangles(); pts = []
for t in me.loop_triangles:
    if mats[t.material_index] not in WALLM: continue
    n = t.normal; c = t.center
    if abs(n.z) > 0.55 or abs(c.y - CY) > 7.5 or c.z > 12.8: continue
    # 무리: 큰 잡음 + 아래쪽일수록 많이(땅에서 타고 오름) + 무너진 쪽 위쪽에도
    g = noise.noise(c * 0.32 + V((SEED, 0, 0))) + 0.55 * (1 - min(1, c.z / 9.0)) + (0.35 if c.y > 3 and c.z > 7 else 0) - 0.18
    if g <= 0: continue
    k = t.area * 34 * DENS * min(1.0, g * 1.8)
    cnt = int(k) + (1 if random.random() < k - int(k) else 0)
    vs = [me.vertices[i].co for i in t.vertices]
    for _ in range(cnt):
        r1, r2 = random.random(), random.random()
        if r1 + r2 > 1: r1, r2 = 1 - r1, 1 - r2
        p = vs[0] + (vs[1] - vs[0]) * r1 + (vs[2] - vs[0]) * r2 + n * 0.02
        q = V((0, 0, 1)).rotation_difference(n); q = q @ Euler((random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5), random.uniform(0, 6.283))).to_quaternion()
        pts.append((p, tuple(q.to_euler()), random.uniform(0.7, 1.25)))
if len(IVY.objects): IV = scatter("담쟁이", pts, IVY)
print(f"담쟁이 잎 {len(pts)}장")

# ── 4. 안뜰 바닥: 가운데 돌길(원래 돌바닥) 남기고 양옆 흙 + 풀·고사리·이끼 돌 ──
X0, X1, Y0, Y1 = -9.55, 8.25, -1.45, 2.15
PATH = 0.55   # 돌길 반폭(y)
gm = bpy.data.meshes.new("흙"); bmg = bmesh.new()
for (ya, yb) in ((Y0, CY - PATH), (CY + PATH, Y1)):
    nx, ny = 90, 6
    grid = [[bmg.verts.new((X0 + (X1 - X0) * i / nx, ya + (yb - ya) * j / ny, 0.0)) for j in range(ny + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(ny): bmg.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
for v in bmg.verts:   # 흙 둔덕: 가장자리(돌길 쪽)는 0, 안쪽은 살짝 솟음 + 잡음
    d = min(abs(v.co.y - (CY - PATH)), abs(v.co.y - (CY + PATH)))
    v.co.z = 0.004 + min(1, d / 0.35) * (0.05 + 0.04 * noise.noise(v.co * 0.9))
bmg.to_mesh(gm); bmg.free(); GROUND = bpy.data.objects.new("흙", gm); sc.collection.objects.link(GROUND)
gmat = bpy.data.materials.new("흙"); gmat.use_nodes = True; N = gmat.node_tree.nodes; L = gmat.node_tree.links; bs = N["Principled BSDF"]
tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.6,) * 3; L.new(tc.outputs["Object"], mp.inputs["Vector"])
tdir = M("polyhaven", "_tex", "forrest_ground_01")
for fn, inp, col in (("diff.jpg", "Base Color", True), ("rough.jpg", "Roughness", False)):
    p = os.path.join(tdir, fn)
    if os.path.exists(p):
        ti = N.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load(p, check_existing=True); ti.image.colorspace_settings.name = "sRGB" if col else "Non-Color"
        L.new(mp.outputs["Vector"], ti.inputs["Vector"]); L.new(ti.outputs["Color"], bs.inputs[inp])
gm.materials.append(gmat)

gp, rp = [], []
for _ in range(int(900 * DENS)):
    side = random.choice((-1, 1)); y = (random.uniform(Y0 + 0.05, CY - PATH - 0.05) if side < 0 else random.uniform(CY + PATH + 0.05, Y1 - 0.05))
    x = random.uniform(X0 + 0.1, X1 - 0.1)
    if (V((x, y)) - V((CX, CY))).length < 1.1: continue      # 연주자 둘레는 비움
    gp.append(((x, y, 0.02), (0, 0, random.uniform(0, 6.283)), random.uniform(0.5, 1.1)))
for _ in range(26):
    side = random.choice((-1, 1)); y = (Y0 + 0.25 if side < 0 else Y1 - 0.25) + random.uniform(-0.15, 0.15)
    x = random.uniform(X0 + 0.3, X1 - 0.3)
    if abs(x - CX) < 1.4: continue
    rp.append(((x, y, 0.0), (random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), random.uniform(0, 6.283)), random.uniform(0.8, 1.6)))
# 무너진 돌무더기: 회랑 바닥(안뜰 밖 기둥 줄 쪽)에 이끼 낀 돌을 무리지어 흩음
for _ in range(int(160 * RUIN)):
    x = random.uniform(X0 - 3.0, X1 + 3.0); y = random.choice((random.uniform(Y0 - 3.2, Y0 - 0.6), random.uniform(Y1 + 0.6, Y1 + 3.4)))
    if noise.noise(V((x * 0.35, y * 0.35, 5.0))) < -0.05: continue
    s_ = random.uniform(0.35, 1.0); rp.append(((x, y, 0.0), (random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.6), random.uniform(0, 6.283)), s_))
if len(GREEN.objects): scatter("풀", gp, GREEN)
if len(ROCKS.objects): scatter("돌", rp, ROCKS)
print(f"풀 {len(gp)} · 돌 {len(rp)}")

# ── 5. 노을: 무너진 쪽(+Y)에서 낮게 비치는 해 + 하늘 ──
EL = float(opt("--해높이", "14")); AZ = float(opt("--해방향", "-70"))
sun = bpy.data.lights.new("해", "SUN"); sun.energy = float(opt("--해세기", "4.5")); sun.color = (1.0, 0.56, 0.3); sun.angle = math.radians(1.2)
so = bpy.data.objects.new("해", sun); sc.collection.objects.link(so)
# 해가 +Y 위쪽에서 -Y 로 내리비침: 빛 방향 = (해 → 안뜰)
src_dir = V((math.sin(math.radians(AZ)) * 0.35, 1.0, math.tan(math.radians(EL)))).normalized()
so.rotation_euler = (-src_dir).to_track_quat("-Z", "Y").to_euler()
w = bpy.data.worlds.new("노을하늘"); sc.world = w; w.use_nodes = True; wn = w.node_tree; bg = wn.nodes["Background"]
st = wn.nodes.new("ShaderNodeTexSky")
try: st.sky_type = "MULTIPLE_SCATTERING"
except Exception: pass
st.sun_elevation = math.radians(EL * 0.55); st.sun_rotation = math.atan2(src_dir.x, src_dir.y)
try: st.sun_intensity = 0.25; st.sun_size = math.radians(2.0)
except Exception: pass
wn.links.new(st.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = float(opt("--하늘", "0.55"))
w["인물"] = (CX, CY, 0.0)

sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "32")); sc.cycles.use_denoising = True
sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = "AgX - Medium High Contrast"
except Exception: pass
W, H = (int(x) for x in opt("--크기", "960x540").split("x")); sc.render.resolution_x = W; sc.render.resolution_y = H

out = a[0] if a and not a[0].startswith("--") else "저장"
if out == "저장":
    os.makedirs(M("수도원"), exist_ok=True); p = M("수도원", "수도원_안뜰.blend")
    bpy.ops.file.make_paths_absolute(); bpy.ops.wm.save_as_mainfile(filepath=p, compress=True); print("저장:", p)
else:
    cv = [float(x) for x in opt("--카메라", "-8.6,0.6,1.6,-0.65,0.35,1.5,24").split(",")]
    cd = bpy.data.cameras.new("cam"); cd.lens = cv[6]; cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = cv[:3]; cam.rotation_euler = (V(cv[3:6]) - V(cv[:3])).to_track_quat("-Z", "Y").to_euler()
    if "--인물막대" in a:   # 자리 확인용 사람 크기 막대(1.65m)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.2, depth=1.65, location=(CX, CY, 0.825))
    sc.render.filepath = out; bpy.ops.render.render(write_still=True); print("그림:", out)
