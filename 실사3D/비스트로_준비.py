# -*- coding: utf-8 -*-
"""Amazon Lumberyard Bistro(CC BY 4.0) 3D 세트장을 받아 블렌더 파일로 만듦.

쓰는 법:  .bpy_venv/bin/python -I 실사3D/비스트로_준비.py [--실내]
  → models/bistro/Bistro_외부.blend (또는 Bistro_실내.blend)
받기 약 2분(894MB) + 풀기·변환 약 1분. models/ 는 깃에 안 올림(1.7GB, 깃허브 한 파일 100MB 제한).
출처(설명란 필수): "무대: Amazon Lumberyard Bistro (Amazon Lumberyard, NVIDIA ORCA, CC BY 4.0)"

재질: 원본 그림은 BaseColor(+알파), Specular(빨강=가림, 초록=거칠기, 파랑=금속), Normal(DirectX), Emissive.
블렌더 FBX 가져오기는 이걸 잘못 이어서(Specular→반사세기, Normal→색) 여기서 다시 이음.
"""
import bpy, os, sys, subprocess, zipfile, inspect, textwrap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "models", "bistro")
ZIP = os.path.join(D, "Bistro_v5_2.zip")
SRC = os.path.join(D, "Bistro_v5_2")
INNER = "--실내" in sys.argv
FBX = os.path.join(SRC, "BistroInterior_Wine.fbx" if INNER else "BistroExterior.fbx")
OUT = os.path.join(D, "Bistro_실내.blend" if INNER else "Bistro_외부.blend")


def fetch():
    os.makedirs(D, exist_ok=True)
    if not os.path.exists(FBX):
        if not os.path.exists(ZIP):
            print("받는 중 (894MB)…", flush=True)
            subprocess.run(["curl", "-sL", "--max-time", "1800", "-o", ZIP,
                            "https://developer.nvidia.com/bistro"], check=True)
        zipfile.ZipFile(ZIP).extractall(D)


def patch_fbx():
    # 블렌더 5.0 FBX 가져오기: 조명의 cycles.cast_shadow 가 없어져 멈춤 → 그 줄만 뺌
    import io_scene_fbx.import_fbx as IF
    src = textwrap.dedent(inspect.getsource(IF.blen_read_light))
    exec(src.replace("lamp.cycles.cast_shadow = lamp.use_shadow", "pass"), IF.__dict__)


def tex_dir_img(name):
    td = os.path.join(SRC, "Textures")
    for ext in (".dds", ".DDS", ".tga", ".TGA", ".png"):
        p = os.path.join(td, name + ext)
        if os.path.exists(p):
            return bpy.data.images.load(p, check_existing=True)
    return None


def fix_material(m):
    nt = m.node_tree
    if not nt:
        return
    # 이 재질이 쓰는 그림 이름 앞부분 찾기
    base = None
    for n in nt.nodes:
        if n.type == "TEX_IMAGE" and n.image:
            nm = os.path.splitext(os.path.basename(n.image.filepath))[0]
            if nm.endswith("_BaseColor"):
                base = nm[:-len("_BaseColor")]
    if base is None:
        for n in nt.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                nm = os.path.splitext(os.path.basename(n.image.filepath))[0]
                base = nm.rsplit("_", 1)[0]
                break
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (900, 0)
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled"); bs.location = (500, 0)
    L = nt.links
    L.new(bs.outputs[0], out.inputs[0])
    if base is None:
        return
    bc = tex_dir_img(base + "_BaseColor")
    if bc:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bc; t.location = (0, 300)
        L.new(t.outputs["Color"], bs.inputs["Base Color"])
        # 잎·천 구멍 같은 알파가 있는 것만 알파를 이음(유리 등은 아래에서 따로)
        if any(k in base.lower() for k in ("foliage", "leaf", "leaves", "plant", "ivy", "flower", "tree", "grass", "bush", "fern", "paper", "cloth", "curtain", "chain", "fence", "net")):
            bc.alpha_mode = "CHANNEL_PACKED"
            L.new(t.outputs["Alpha"], bs.inputs["Alpha"])
    sp = tex_dir_img(base + "_Specular")
    if sp:
        sp.colorspace_settings.name = "Non-Color"
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = sp; t.location = (0, 0)
        s = nt.nodes.new("ShaderNodeSeparateColor"); s.location = (250, 0)
        L.new(t.outputs["Color"], s.inputs[0])
        L.new(s.outputs[1], bs.inputs["Roughness"])
        L.new(s.outputs[2], bs.inputs["Metallic"])
    nm = tex_dir_img(base + "_Normal")
    if nm:
        nm.colorspace_settings.name = "Non-Color"
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = nm; t.location = (-300, -300)
        s = nt.nodes.new("ShaderNodeSeparateColor"); s.location = (-50, -300)
        inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
        c = nt.nodes.new("ShaderNodeCombineColor"); c.location = (150, -300)
        nmap = nt.nodes.new("ShaderNodeNormalMap"); nmap.location = (300, -300)
        L.new(t.outputs["Color"], s.inputs[0])
        L.new(s.outputs[0], c.inputs[0]); L.new(s.outputs[1], inv.inputs[1]); L.new(inv.outputs[0], c.inputs[1])
        L.new(s.outputs[2], c.inputs[2])
        L.new(c.outputs[0], nmap.inputs["Color"]); L.new(nmap.outputs[0], bs.inputs["Normal"])
    em = tex_dir_img(base + "_Emissive")
    if em:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = em; t.location = (0, -600)
        L.new(t.outputs["Color"], bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = 4.0
    if "glass" in m.name.lower() or "window" in m.name.lower() and "frame" not in m.name.lower():
        bs.inputs["Transmission Weight"].default_value = 1.0
        bs.inputs["Roughness"].default_value = 0.05
        for l in list(bs.inputs["Roughness"].links):
            L.remove(l)


def main():
    fetch()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    patch_fbx()
    bpy.ops.import_scene.fbx(filepath=FBX)
    for m in bpy.data.materials:
        fix_material(m)
    for o in list(bpy.data.objects):
        if o.type == "LIGHT":          # 원본 해 빛은 쓰지 않음(촬영 도구가 따로 둠)
            bpy.data.objects.remove(o)
    for im in list(bpy.data.images):
        if im.users == 0:
            bpy.data.images.remove(im)
    hdr = os.path.join(SRC, "san_giuseppe_bridge_4k.hdr")
    w = bpy.data.worlds.new("비스트로하늘"); w.use_nodes = True
    bpy.context.scene.world = w
    env = w.node_tree.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(hdr)
    w.node_tree.links.new(env.outputs[0], w.node_tree.nodes["Background"].inputs[0])
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print("저장:", OUT)


main()
