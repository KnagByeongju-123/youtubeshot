"""저고리(당의) 목 옆 어깨 윗면을 몸판 천(남색 바탕 + 작은 금꽃) 한 곳에서 고르게 집게 함
   (사용자 2026-12-13 '깃으로 넘어오는 곳 점검' — 12번 바이올린샷에서 어깨 윗면에 남색 삼각형 조각·늘어난 금색 소매 무늬가 섞여 깃을 덮는 것처럼 보였음)
   원인: 그림옷_만들기 가 앞·뒤·위 그림 세 장에서 면마다 색을 집어, 어깨 윗면에 서로 다른 그림 면이 체크무늬처럼 섞임(팔을 들면 더 드러남)
   고침: 쉼 자세(옷 자체 좌표)에서 목 옆~어깨 끝 사이 위를 보는 면을 골라, 앞 그림의 가슴 천 조각(--천 u0,v0,u1,v1 픽셀)에 위에서 내려다본 좌표로 평평하게 다시 붙임.
         흰 동정(깃) 색을 집던 면은 그대로 둠. 다른 저고리면 --천 자리를 그 그림의 무늬 천으로
   사용: .bpy_venv/bin/python -I 실사3D/옷머리고침/어깨천_고침.py -- <in.blend> <out.blend> [--옷 버스킹.dangui_jeogori] [--천 282,440,332,520]
         [--목 0.055 (가운데에서 이만큼 밖부터)] [--어깨 0.15 (여기까지)] [--위 0.25 (면이 위를 보는 정도)] [--높이 0.07 (어깨 꼭대기에서 아래로)]"""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; src, dst = a[:2]
def opt(k, d): return a[a.index(k) + 1] if k in a else d
bpy.ops.wm.open_mainfile(filepath=src)
J = bpy.data.objects[opt("--옷", "버스킹.dangui_jeogori")]; me = J.data
u0, v0, u1, v1 = [float(x) for x in opt("--천", "282,440,332,520").split(",")]
XN, XS, NZ, ZH = float(opt("--목", 0.055)), float(opt("--어깨", 0.15)), float(opt("--위", 0.25)), float(opt("--높이", 0.07))
img = next(n.image for n in J.active_material.node_tree.nodes if n.type == "TEX_IMAGE"); W, H = img.size
px = np.array(img.pixels[:]).reshape(H, W, -1)[:, :, :3]          # 아래가 0번 줄
uvd = me.uv_layers.active.data
def col(uv): x = min(W - 1, max(0, int(uv[0] * W))); y = min(H - 1, max(0, int(uv[1] * H))); return px[y, x]
co = np.array([v.co[:] for v in me.vertices])
top = co[:, 2].max(); sh = co[np.abs(co[:, 0]) > XN][:, 2].max()     # 어깨 꼭대기 높이(목 밖)
ys = co[(np.abs(co[:, 0]) > XN) & (np.abs(co[:, 0]) < XS) & (co[:, 2] > sh - ZH)][:, 1]; y0, y1 = ys.min(), ys.max()
# 흰 동정(깃): 면마다 칠하면 가장자리가 삼각형 톱니 → 꼭짓점마다 '둘레 면 중 흰 면 비율'을 재서 재질에서 부드럽게 흰색을 섞음(--깃매끈 0 이면 끔)
white = np.array([np.mean([col(uvd[l].uv) for l in p.loop_indices]) > 0.75 for p in me.polygons])
wcol = None
if white.any():
    p_ = me.polygons[int(np.where(white)[0][0])]; wcol = col(uvd[p_.loop_indices[0]].uv)
SMOOTH = opt("--깃매끈", "1") != "0" and wcol is not None
vw = np.zeros(len(co)); vc = np.zeros(len(co))
for p in me.polygons:
    for vi in p.vertices: vw[vi] += white[p.index]; vc[vi] += 1
vw /= np.maximum(vc, 1)
n = 0
for p in me.polygons:
    c = co[list(p.vertices)].mean(0)
    if not (XN < abs(c[0]) < XS and c[2] > sh - ZH and p.normal.z > NZ): continue
    if white[p.index] and not SMOOTH: continue                            # 흰 동정
    for l in p.loop_indices:
        v = co[me.loops[l].vertex_index]
        uu = u0 + (abs(v[0]) - XN) / (XS - XN) * (u1 - u0); vv = v0 + (v[1] - y0) / max(y1 - y0, 1e-6) * (v1 - v0)
        uvd[l].uv = (uu / W, 1 - vv / H)
    n += 1
if SMOOTH:
    at = me.attributes.get("깃흰") or me.attributes.new("깃흰", "FLOAT", "POINT"); at.data.foreach_set("value", vw.astype(np.float32))
    for mat in me.materials:
        nt = mat.node_tree; bs = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"); lk = bs.inputs["Base Color"].links
        if not lk or nt.nodes.get("깃흰섞기"): continue
        src_ = lk[0].from_socket; A = nt.nodes.new("ShaderNodeAttribute"); A.attribute_name = "깃흰"
        R = nt.nodes.new("ShaderNodeMapRange"); R.inputs["From Min"].default_value = 0.4; R.inputs["From Max"].default_value = 0.6
        M = nt.nodes.new("ShaderNodeMix"); M.name = "깃흰섞기"; M.data_type = "RGBA"; M.inputs["B"].default_value = (*wcol, 1)
        nt.links.new(A.outputs["Fac"], R.inputs["Value"]); nt.links.new(R.outputs["Result"], M.inputs["Factor"]); nt.links.new(src_, M.inputs["A"]); nt.links.new(M.outputs["Result"], bs.inputs["Base Color"])
    print("흰 깃 꼭짓점 섞기 켬", tuple(round(float(x), 3) for x in wcol))
print(f"어깨 윗면 {n}면을 몸판 천으로 (어깨 높이 {sh:.3f}, 앞뒤 {y0:.3f}~{y1:.3f})")
bpy.ops.wm.save_as_mainfile(filepath=dst)
