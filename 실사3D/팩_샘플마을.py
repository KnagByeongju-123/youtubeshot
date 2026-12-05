"""조각 모형 팩(팩_블렌더.py 로 만든 .blend)으로 샘플 마을·광장을 짜서 찍어 봄 — 팩이 어떤 그림을 내는지 보는 용도
   .bpy_venv/bin/python -I 실사3D/팩_샘플마을.py -- --장면 도시|판타지|중세 --팩폴더 output/세트장/팩 --결과 <png> [--크기 1280x720 --샘플 64 --저장 <blend>]"""
import bpy, sys, os, math, random
from mathutils import Vector as V
a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
PK = opt("--팩폴더", "output/세트장/팩"); SCN = opt("--장면", "도시"); random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; LIB = {}
store = bpy.data.collections.new("원본")                                    # 원본 조각(장면엔 안 넣음)
def pack(key, fn):
    with bpy.data.libraries.load(os.path.join(PK, fn), link=False) as (src, dst): dst.objects = list(src.objects)
    for o in dst.objects:
        store.objects.link(o)
        if o.parent is None and o.type == "EMPTY": LIB[key + "/" + o.name.split(".")[0]] = o
def put(name, x, y, z=0.0, rot=0.0, s=1.0):
    def dup(o, parent):
        n = o.copy(); sc.collection.objects.link(n); n.parent = parent
        for c in o.children: dup(c, n)
        return n
    R = dup(LIB[name], None); R.location = (x, y, z); R.rotation_euler = (0, 0, math.radians(rot)); R.scale = (s, s, s); return R
cam = bpy.data.objects.new("카메라", bpy.data.cameras.new("카메라")); sc.collection.objects.link(cam); sc.camera = cam
def look(p, t, lens=28): cam.location = p; cam.rotation_euler = (V(t) - V(p)).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
if SCN == "도시":
    pack("상", "케니_city-kit-commercial.blend"); pack("주", "케니_city-kit-suburban.blend"); pack("길", "케니_city-kit-roads.blend")
    put("길/road-roundabout", 0, 0)
    for k in range(2, 7):
        for d in range(4):
            c, s = round(math.cos(d * math.pi / 2)), round(math.sin(d * math.pi / 2)); put("길/road-straight", c * k, s * k, 0, 90 * d + float(opt("--길돌림", "0")))
    for i in range(-6, 7):
        for j in range(-6, 7):
            if (abs(i) <= 1 and abs(j) <= 1) or i == 0 or j == 0: continue
            put("길/tile-low", i, j)
    B = [k for k in LIB if k.startswith("상/building-") and "sky" not in k]; SK = [k for k in LIB if "skyscraper" in k]; H = [k for k in LIB if k.startswith("주/building-type")]
    for qx, qy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        for i in range(2, 7):
            for j in range(2, 7):
                if (i + j) % 2: continue
                x, y = qx * (i + 0.2), qy * (j + 0.2); face = 0 if abs(y) < abs(x) else 90
                if i >= 5 and j >= 5: put(random.choice(SK), x, y, 0, random.choice((0, 90, 180, 270)))
                elif qy > 0: put(random.choice(B), x, y, 0, random.choice((0, 90, 180, 270)))
                else: put(random.choice(H), x, y, 0, random.choice((0, 90, 180, 270)), 0.75)
        for k in (2.2, 3.4, 4.6): put("주/tree-large", qx * 0.75, qy * k, 0, 0, 1.2); put("길/light-curved", qx * k, qy * 0.62, 0, 90 if qy > 0 else -90)
    look((3.2, -11.5, 6.5), (0, 0.5, 0.2), 32); GND = (0.62, 0.64, 0.68)
elif SCN == "판타지":
    pack("마", "케니_fantasy-town-kit.blend")
    for i in range(-7, 8):
        for j in range(-7, 8): put("마/road", i, j)
    put("마/fountain-round", 0, 0); put("마/fountain-round-detail", 0, 0)
    W1 = ["wall", "wall-window-shutters", "wall-window-glass", "wall-detail-cross", "wall-window-small"]; W2 = ["wall-wood", "wall-wood-window-shutters", "wall-wood-window-glass", "wall-wood-detail-cross"]
    W2 = [w for w in W2 if "마/" + w in LIB] or W1
    def house(cx, cy, nx, ny, floors=2, door=3):
        """cx,cy = 왼쪽 아래 칸. 벽 조각은 칸의 +x 가장자리에 서 있음 → 돌려서 바깥쪽에. door: 0=+x 1=+y 2=-x 3=-y 면에 문"""
        for f in range(floors):
            ws = W1 if f == 0 else W2
            for i in range(nx):
                for j in range(ny):
                    x, y = cx + i, cy + j
                    for d, on in ((0, i == nx - 1), (90, j == ny - 1), (180, i == 0), (270, j == 0)):
                        if not on: continue
                        nm = random.choice(ws)
                        if f == 0 and d == door * 90 and (i if d in (90, 270) else j) == (nx if d in (90, 270) else ny) // 2: nm = "wall-door"
                        put("마/" + nm, x, y, f, d)
        z = floors; RD = float(opt("--지붕돌림", "180"))
        if nx >= ny:
            for i in range(nx):
                for j in range(ny): put("마/roof-high-gable" if ny == 1 else ("마/roof-high" ), cx + i, cy + j, z, (RD if ny == 1 else (RD + (90 if j == ny - 1 else 270))))
        else:
            for i in range(nx):
                for j in range(ny): put("마/roof-high-gable" if nx == 1 else "마/roof-high", cx + i, cy + j, z, (RD + 90 if nx == 1 else (RD + (0 if i == nx - 1 else 180))))
    house(-6, 4, 4, 2, 2, 3); house(-1, 5, 2, 2, 3, 3); house(3, 4, 4, 2, 2, 3); house(-7, -2, 2, 4, 2, 0); house(5, -3, 2, 5, 2, 2); house(-6, -7, 3, 2, 1, 1)
    for x, y, r in ((-2.5, 2.2, 0), (2.5, 2.2, 0), (-3.2, -1.5, 90), (3.2, -1.2, 90)): put("마/stall-red" if x < 0 else "마/stall-green", x, y, 0, r)
    for x, y in ((-4.2, 2.8), (4.3, 2.8), (-4.3, -3.6), (0.5, 3.6), (-5.5, -4.4)): put("마/" + random.choice(("tree", "tree-high", "tree-high-round", "tree-crooked")), x, y)
    for x, y in ((-1.6, 1.6), (1.6, 1.6), (-1.6, -1.6), (1.6, -1.6)): put("마/lantern", x, y)
    put("마/cart", 2.2, -2.6, 0, 30); put("마/banner-red", -0.5, 4.45, 1.2, 270) if "마/banner-red" in LIB else None
    look((3.0, -9.5, 4.6), (0, 1.2, 0.8), 30); GND = (0.42, 0.55, 0.36)
else:
    pack("중", "쿼터니우스_medieval-village-megakit.blend")
    for i in range(-9, 10):
        for j in range(-9, 10): put("중/Floor_UnevenBrick" if abs(i) < 5 and abs(j) < 4 else "중/Floor_Brick", 2 * i, 2 * j)
    def house(cx, cy, nx, ny, floors, roof, mat1="UnevenBrick", turn=0):
        """cx,cy = 가운데, nx×ny 벽 칸(한 칸 2m). 벽은 바깥이 -y → 네 면에 돌려 세움"""
        R = bpy.data.objects.new("집", None); sc.collection.objects.link(R)
        for f in range(floors):
            m = mat1 if f == 0 else "Plaster"; ws = [f"Wall_{m}_Straight", f"Wall_{m}_Window_Wide_Flat", f"Wall_{m}_Window_Wide_Round", f"Wall_{m}_Window_Thin_Round"]
            for side, n, half in ((0, nx, ny), (90, ny, nx), (180, nx, ny), (270, ny, nx)):
                for k in range(n):
                    u = -n + 1 + 2 * k; nm = random.choice(ws)
                    if f == 0 and side == 0 and k == n // 2: nm = f"Wall_{m}_Door_Round"
                    c, s = math.cos(math.radians(side)), math.sin(math.radians(side)); x, y = u * c - (-half) * s, u * s + (-half) * c
                    o = put("중/" + nm, x, y, 3.0 * f, side); o.parent = R
                    for key, extra in (("Window_Wide_Flat", "Window_Wide_Flat1"), ("Window_Wide_Round", "Window_Wide_Round1"), ("Window_Thin_Round", "Window_Thin_Round1")):
                        if key in nm: o2 = put("중/" + extra, x, y, 3.0 * f, side); o2.parent = R
                    if "Window_Wide_Flat" in nm and random.random() < 0.7:
                        o2 = put("중/WindowShutters_Wide_Flat_Open", x, y, 3.0 * f, side); o2.parent = R
                    if "Door_Round" in nm:
                        o2 = put("중/Door_1_Round", x - 0.5 * c, y - 0.5 * s, 3.0 * f, side); o2.parent = R
            for sx, sy, rr in ((-1, -1, 0), (1, -1, 90), (1, 1, 180), (-1, 1, 270)):
                o = put("중/Corner_Exterior_Wood", sx * nx, sy * ny, 3.0 * f, rr); o.parent = R
        o = put("중/" + roof, 0, 0, 3.0 * floors, 0); o.parent = R
        R.location = (cx, cy, 0); R.rotation_euler = (0, 0, math.radians(turn)); return R
    house(-9, 9, 3, 2, 2, "Roof_RoundTiles_4x6" if "중/Roof_RoundTiles_4x6" in LIB else "Roof_RoundTiles_4x4", turn=0)
    house(0, 10, 2, 2, 3, "Roof_RoundTiles_4x4"); house(9, 9, 4, 3, 2, "Roof_RoundTiles_6x8", "Plaster")
    house(-12, -1, 2, 2, 2, "Roof_RoundTiles_4x4", turn=-90); house(12, -2, 2, 2, 2, "Roof_RoundTiles_4x4", "Plaster", turn=90)
    put("중/Prop_Wagon", 2.5, 1.5, 0, 35)
    for x, y in ((-3, 3.5), (-2.2, 3.9), (-2.7, 3.6)): put("중/Prop_Crate", x, y, 0 if y != 3.6 else 0.9, random.random() * 90)
    look((4.5, -13.5, 5.0), (0, 4.5, 2.6), 28); GND = (0.36, 0.42, 0.26)
gm = bpy.data.meshes.new("땅"); gm.from_pydata([(-400, -400, -0.02), (400, -400, -0.02), (400, 400, -0.02), (-400, 400, -0.02)], [], [(0, 1, 2, 3)]); go = bpy.data.objects.new("땅", gm); sc.collection.objects.link(go)
gmat = bpy.data.materials.new("땅"); gmat.use_nodes = True; gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*GND, 1); gmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9; gm.materials.append(gmat)
w = bpy.data.worlds.new("하늘"); sc.world = w; w.use_nodes = True; nt = w.node_tree; sky = nt.nodes.new("ShaderNodeTexSky")
try: sky.sky_type = "MULTIPLE_SCATTERING"
except Exception: pass
try: sky.sun_elevation = math.radians(32); sky.sun_rotation = math.radians(float(opt("--해방위", "140"))); sky.sun_intensity = 0.25
except Exception: pass
nt.links.new(sky.outputs[0], nt.nodes["Background"].inputs[0]); nt.nodes["Background"].inputs[1].default_value = float(opt("--하늘", "0.35"))
cam.data.clip_end = 2000; cam.data.dof.use_dof = False
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(opt("--샘플", "64")); sc.cycles.use_denoising = True
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(opt("--노출", "0"))
sc.render.resolution_x, sc.render.resolution_y = map(int, opt("--크기", "1280x720").split("x"))
if opt("--카메라"): v = [float(x) for x in opt("--카메라").split(",")]; look(v[:3], v[3:6], v[6] if len(v) > 6 else 28)
if opt("--저장"): bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--저장")), compress=True)
sc.render.filepath = opt("--결과"); bpy.ops.render.render(write_still=True); print("찍음", SCN)
