"""산 미겔 무대 가벼운 판(깃 보관용, 사용자 2026-12-09 '산미겔도 저장 가능하면 저장해 둬') — McGuire Archive San Miguel(비상업용)
   models/sanmiguel/SanMiguel.blend(산미겔_준비.py 결과, 500만 면·그림 268장 따로) → 큰 물체(면 --기준 개 넘음)만 면 줄이기(--비율),
   그림은 긴 변 --그림 px JPEG 로 줄여 .blend 안에 넣음 → 실사3D/산미겔/산미겔_가벼움.blend (원본이 없는 서버에서 바로 열림)
   사용: .bpy_venv/bin/python -I 실사3D/산미겔_가벼움.py [--비율 0.3] [--기준 4000] [--그림 512]"""
import bpy, sys, os
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(k, d): return a[a.index(k) + 1] if k in a else d
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "models", "sanmiguel", "SanMiguel.blend"))
R, TH, PX = float(opt("--비율", "0.3")), int(opt("--기준", "4000")), int(opt("--그림", "512"))
f0 = f1 = 0
for me in bpy.data.meshes:
    n = len(me.polygons); f0 += n
    users = [o for o in bpy.data.objects if o.data == me]
    if n > TH and users:
        o = users[0]; md = o.modifiers.new("줄이기", "DECIMATE"); md.ratio = R
        dg = bpy.context.evaluated_depsgraph_get(); nm = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.remove(md)
        nm.materials.clear()
        for m in me.materials: nm.materials.append(m)
        for u in users: u.data = nm
        n = len(nm.polygons)
    f1 += n
bpy.ops.outliner.orphans_purge(do_recursive=True)
tmp = os.path.join(ROOT, "output", "산미겔_그림"); os.makedirs(tmp, exist_ok=True)
for im in bpy.data.images:
    if not im.size[0] or im.source != "FILE": continue
    w, h = im.size; s = min(1.0, PX / max(w, h))
    if s < 1: im.scale(max(1, int(w * s)), max(1, int(h * s)))
    alpha = im.name.lower().endswith(".png") and im.channels == 4
    fp = os.path.join(tmp, os.path.splitext(im.name)[0] + (".png" if alpha else ".jpg"))
    sc = bpy.context.scene; sc.render.image_settings.file_format = "PNG" if alpha else "JPEG"; sc.render.image_settings.quality = 85
    sc.render.image_settings.color_mode = "RGBA" if alpha else "RGB"
    im.save_render(fp); im.filepath = fp; im.reload(); im.pack()
out = os.path.join(ROOT, "실사3D", "산미겔", "산미겔_가벼움.blend")
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print(f"면 {f0:,} → {f1:,}, 저장 {out} {os.path.getsize(out) / 1e6:.0f}MB")
