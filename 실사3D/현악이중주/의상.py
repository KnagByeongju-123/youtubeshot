"""드레스 색·옷감 바꾸기 (사용자 2026-12-09 '의상은 무대와 어울리게' — 고딕 홀: 짙은 나무·와인색 벨벳 커튼·촛불)
   옷 그림의 밝기 무늬(주름·결)는 그대로 두고 색만 바꿈: 밝기 ÷ 평균 밝기 × 새 색. 흰 진주처럼 밝고 색이 옅은 곳은 원래 그대로.
   벨벳 = 빛이 비스듬히 닿는 가장자리가 은은하게 빛남(Sheen), 거칠기 높게. 새틴 = 매끈한 윤기.
   불러 쓰기: ns = {}; exec(open('실사3D/현악이중주/의상.py').read(), ns); ns['apply'](sc, '와인벨벳')"""
import bpy
import numpy as np

COLORS = {   # 이름: (색(선형), 옷감)
    "와인벨벳": ((0.150, 0.010, 0.022), "벨벳"),
    "검정벨벳": ((0.006, 0.005, 0.006), "벨벳"),
    "초록벨벳": ((0.010, 0.060, 0.034), "벨벳"),
    "남색벨벳": ((0.010, 0.016, 0.060), "벨벳"),
    "샴페인새틴": ((0.42, 0.29, 0.14), "새틴"),
    "검정새틴": ((0.012, 0.011, 0.012), "새틴"),
    "흰새틴": ((0.80, 0.78, 0.74), "새틴"),          # 흰색 계열(사용자 2026-12-10 '드레스를 흰색계열로')
    "아이보리새틴": ((0.72, 0.62, 0.46), "새틴"),
    "진주벨벳": ((0.66, 0.63, 0.60), "벨벳"),
}


def apply(sc, name):
    if not name or name == "그대로": return
    col, cloth = COLORS[name]
    for o in sc.objects:
        if o.type != "MESH" or not any(k in o.name for k in ("gown", "dress", "skirt")): continue
        for m in o.data.materials:
            if m is None or not m.use_nodes: continue
            nt = m.node_tree; N, L = nt.nodes, nt.links
            bs = next((n for n in N if n.type == "BSDF_PRINCIPLED"), None); tex = next((n for n in N if n.type == "TEX_IMAGE" and n.name == "diffuseTexture"), None) or next((n for n in N if n.type == "TEX_IMAGE" and n.image and any(l.to_node.type in ("MIX", "BSDF_PRINCIPLED") and l.to_socket.name in ("A", "Base Color") for l in n.outputs["Color"].links)), None)   # GLB 를 들여온 옷은 이름이 'Image Texture'(2026-12-10 영화당 3번 드레스)
            if bs is None or tex is None or tex.image is None: continue
            px = np.array(tex.image.pixels[:], np.float32).reshape(-1, 4)
            ok = px[:, 3] > 0.5 if px.shape[0] else None
            lum = (px[ok, :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32)) if ok is not None and ok.any() else np.array([0.5])
            mean = float(np.median(lum)) or 0.5
            bw = N.new("ShaderNodeRGBToBW"); L.new(tex.outputs["Color"], bw.inputs[0])
            dv = N.new("ShaderNodeMath"); dv.operation = "DIVIDE"; dv.inputs[1].default_value = mean; L.new(bw.outputs[0], dv.inputs[0])
            cl = N.new("ShaderNodeClamp"); cl.inputs["Min"].default_value = 0.45; cl.inputs["Max"].default_value = 1.7; L.new(dv.outputs[0], cl.inputs[0])
            mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1.0
            mul.inputs["A"].default_value = (*col, 1); L.new(cl.outputs[0], mul.inputs["B"])
            # 진주·흰 장식(밝고 색이 옅은 곳)은 원래 색: 마스크 = 밝기 0.5~0.7 위 × 채도 0.35~0.15 아래
            hsv = N.new("ShaderNodeSeparateColor"); hsv.mode = "HSV"; L.new(tex.outputs["Color"], hsv.inputs[0])
            v_ = N.new("ShaderNodeMapRange"); v_.inputs["From Min"].default_value = 0.5; v_.inputs["From Max"].default_value = 0.7; L.new(hsv.outputs[2], v_.inputs["Value"])
            s_ = N.new("ShaderNodeMapRange"); s_.inputs["From Min"].default_value = 0.35; s_.inputs["From Max"].default_value = 0.15; L.new(hsv.outputs[1], s_.inputs["Value"])
            mk = N.new("ShaderNodeMath"); mk.operation = "MULTIPLY"; L.new(v_.outputs[0], mk.inputs[0]); L.new(s_.outputs[0], mk.inputs[1])
            mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(mk.outputs[0], mx.inputs["Factor"]); L.new(mul.outputs[2], mx.inputs["A"]); L.new(tex.outputs["Color"], mx.inputs["B"])
            L.new(mx.outputs[2], bs.inputs["Base Color"])
            if cloth == "벨벳":
                for l in list(bs.inputs["Roughness"].links): L.remove(l)
                bs.inputs["Roughness"].default_value = 0.78
                dark = max(col) < 0.03                                       # 검정은 결 빛을 약하게(따뜻한 빛에서 회갈색으로 보였음)
                try: bs.inputs["Sheen Weight"].default_value = 0.35 if dark else 1.0; bs.inputs["Sheen Roughness"].default_value = 0.35; bs.inputs["Sheen Tint"].default_value = (min(1, col[0] * 5 + 0.25), min(1, col[1] * 5 + 0.2), min(1, col[2] * 5 + 0.2), 1) if not dark else (0.25, 0.24, 0.26, 1)
                except Exception: pass
                try: bs.inputs["Specular IOR Level"].default_value = 0.25
                except Exception: pass
            else:
                for l in list(bs.inputs["Roughness"].links): L.remove(l)
                bs.inputs["Roughness"].default_value = 0.28
                try: bs.inputs["Anisotropic"].default_value = 0.4
                except Exception: pass
            print(f"  의상: {o.name} → {name}")
