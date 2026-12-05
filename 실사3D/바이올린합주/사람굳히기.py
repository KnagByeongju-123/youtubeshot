"""한 사람을 곡의 한 순간 자세로 '굳혀'(뼈·표정을 모두 적용한 고정 메시) .blend 로 저장 → 3D 세트장(스폰자 등)에 두 사람을 함께 넣을 때 씀
   (움직임 도구는 한 장면에 한 사람만 다루고, 두 자세 파일의 물체 이름이 같아 한 파일에 둘을 못 엶)
   사용: .bpy_venv/bin/python -I 실사3D/바이올린합주/사람굳히기.py -- --누구 A --때 20.3 --결과 /tmp/A_20.3.blend
   자리·돌림은 합주카메라.py 의 PEOPLE 값(사람 발이 세계 원점 기준 그 자리에 오도록 옮겨 저장)"""
import bpy, sys, os, math
from mathutils import Matrix
a = sys.argv[sys.argv.index("--") + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
ROOT = "/home/user/youtubeshot"; os.chdir(ROOT); HERE = "실사3D/바이올린합주"
K = {"__file__": os.path.join(ROOT, HERE, "합주카메라.py")}; exec(open(K["__file__"], encoding="utf-8").read(), K)
WHO = opt("--누구"); P = K["PEOPLE"][WHO]
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, P["자세"])); sc = bpy.context.scene
vp = "실사3D/바이올린재질.py"; VM = {"__file__": vp}; exec(open(vp, encoding="utf-8").read(), VM); VM["apply"](sc)
ns = {}; exec(open("실사3D/피부실감.py", encoding="utf-8").read().split("# ---- " + "시험 촬영")[0], ns)
ns["apply_all"]("models/glb/" + P["모델"] + ".glb", mats={m for o in sc.objects if o.type == "MESH" and o.name.startswith("버스킹.") for m in o.data.materials if m}, blush=1.5)
BK = bpy.data.materials.new("검은플랫"); BK.use_nodes = True; _b = BK.node_tree.nodes["Principled BSDF"]
_b.inputs["Base Color"].default_value = (0.010, 0.009, 0.010, 1); _b.inputs["Roughness"].default_value = 0.8; _b.inputs["Specular IOR Level"].default_value = 0.1
for o in sc.objects:
    if o.type == "MESH" and "ballet_flats" in o.name:
        for k in range(len(o.data.materials)): o.data.materials[k] = BK
MA = P["옵션"] + ["--활", os.path.join(HERE, P["활"])]
mopt = lambda k, d=None: MA[MA.index(k) + 1] if k in MA else d
mp = "실사3D/바이올린_움직임.py"; M = {"__file__": mp}; exec(open(mp, encoding="utf-8").read(), M); MOVE = M["setup"](sc, mopt)
MOVE(float(opt("--때", "20")) - K["LEAD"] * 0); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
c, s = math.cos(math.radians(P["돌림"])), math.sin(math.radians(P["돌림"])); x, y, z = P["자리"]
W = Matrix(((c, -s, 0, x), (s, c, 0, y), (0, 0, 1, z), (0, 0, 0, 1)))
col = bpy.data.collections.new("사람" + WHO); keep = []
for o in list(sc.objects):
    if o.type not in ("MESH", "CURVE") or o.hide_render or not o.visible_get(): continue
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    n = bpy.data.objects.new(WHO + "_" + o.name, me); n.matrix_world = W @ o.matrix_world; col.objects.link(n); keep.append(n)
print("굳힌 물체", len(keep))
bpy.data.libraries.write(opt("--결과"), {col}, fake_user=True, compress=True); print("저장", opt("--결과"))
