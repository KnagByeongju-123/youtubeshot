"""MPFB 인물 .blend 의 옷 색·재질 바꾸기 (사용자 2026-12-04 '옷의 재질, 색상을 무대와 어울리게')
   옷 그림의 밝기 무늬(주름·박음질)는 남기고 색만 새로 칠한 그림을 만들어 넣음 + 천 재질(거칠기·sheen 보송함)
   사용: .bpy_venv/bin/python -I 실사3D/옷색_바꾸기.py <인물.blend> <결과.blend> '{"t-shirt":"#C8B6E8","pants":"#EFE6D2","boots":"#F2F0EC"}' [--거칠기 0.85] [--보송 0.35]
   키 = 물체 이름에 들어 있는 낱말(소문자), 색 = sRGB 16진수
   --무늬 0.7 : 천 짜임 무늬를 또렷이(기본 0.25 옅게), --결 2.0 : 천 표면 결(노멀 맵) 세게, --무광 : 반사 그림이 거칠기에 이어진 것 끊음
   --천만 : 그림에서 어둡고 무채색인 천 부분만 칠함(흰 셔츠·빨간 넥타이·단추처럼 밝거나 색이 진한 곳은 그대로)"""
import bpy, sys, json
import numpy as np
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
src, dst, cols = a[0], a[1], json.loads(a[2])
def opt(k, d): return float(a[a.index(k) + 1]) if k in a else d
ROUGH, SHEEN = opt("--거칠기", 0.85), opt("--보송", 0.35)
def lin(h):
    h = h.lstrip("#"); c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
bpy.ops.wm.open_mainfile(filepath=src)
done = set()
for o in bpy.data.objects:
    if o.type != "MESH": continue
    key = next((k for k in cols if k.lower() in o.name.lower()), None)
    if key is None: continue
    for m in o.data.materials:
        if not m or m.name in done: continue
        done.add(m.name); nt = m.node_tree; bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        tx = next((n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image and not any(l.to_node.type == "NORMAL_MAP" for l in n.outputs[0].links)), None)
        c = lin(cols[key])
        if tx is not None:
            im = tx.image; w, h = im.size; px = np.array(im.pixels[:], dtype=np.float32).reshape(-1, 4)
            lum = px[:, :3] @ np.array([0.2126, 0.7152, 0.0722]); lum = lum / max(float(np.percentile(lum, 90)), 1e-4)
            KW = opt("--무늬", 0.25)                                   # 무늬 세기: 0.25 = 옅게(기본), 0.7 = 천 짜임이 또렷 (사용자 2026-12-04 차콜 정장 '상의가 원래 매끈해?')
            lum = (1 - KW) + KW * np.clip(lum, 0, 1.2)
            new = bpy.data.images.new(m.name + "_새색", w, h, alpha=True)
            out = np.empty_like(px); out[:, :3] = np.clip(lum[:, None] * c[None, :], 0, 1); out[:, 3] = px[:, 3]
            if "--천만" in a:                                          # 천(어둡고 무채색)만 칠하고 흰 셔츠·색 넥타이·단추는 그대로 (사용자 2026-12-04 정장 2번 차콜)
                mx_, mn_ = px[:, :3].max(1), px[:, :3].min(1); keep = (mx_ > 0.6) | ((mx_ - mn_) / (mx_ + 1e-4) > 0.3)
                out[keep, :3] = px[keep, :3]
            new.pixels[:] = out.ravel(); new.pack()
            for l in list(bs.inputs["Base Color"].links): nt.links.remove(l)
            t2 = nt.nodes.new("ShaderNodeTexImage"); t2.image = new
            uv = next((l.from_socket for l in tx.inputs["Vector"].links), None)
            if uv: nt.links.new(uv, t2.inputs["Vector"])
            nt.links.new(t2.outputs["Color"], bs.inputs["Base Color"])
            if bs.inputs["Alpha"].links:                                # 투명도도 새 그림에서 (glTF 는 색·투명도를 한 그림으로 합쳐, 옛 그림이 이어져 있으면 옛 색이 내보내졌음)
                for l in list(bs.inputs["Alpha"].links): nt.links.remove(l)
                nt.links.new(t2.outputs["Alpha"], bs.inputs["Alpha"])
        else:
            for l in list(bs.inputs["Base Color"].links): nt.links.remove(l)
            bs.inputs["Base Color"].default_value = (*c, 1)
        bs.inputs["Roughness"].default_value = ROUGH if key != "boots" else 0.45
        if key != "boots" and "--무광" in a:                            # 반사 그림(스펙 맵)이 거칠기에 이어져 번들거리면 끊고 천 거칠기 그대로
            for l in list(bs.inputs["Roughness"].links): nt.links.remove(l)
        nm = next((n for n in nt.nodes if n.type == "NORMAL_MAP"), None)
        if nm is not None and key != "boots": nm.inputs["Strength"].default_value = opt("--결", nm.inputs["Strength"].default_value)   # 천 표면 결(노멀 맵) 세기
        if "Sheen Weight" in bs.inputs and key != "boots":
            bs.inputs["Sheen Weight"].default_value = SHEEN
            bs.inputs["Sheen Tint"].default_value = (*(c * SHEEN), 1)   # glTF 는 보송함을 '세기 1 × 색'으로 내보냄 → 흰 색이면 짙은 옷(차콜)이 회색으로 바랬음. 옷 색 × 세기로
        print("새 색:", o.name, m.name, cols[key])
bpy.ops.wm.save_as_mainfile(filepath=dst)
