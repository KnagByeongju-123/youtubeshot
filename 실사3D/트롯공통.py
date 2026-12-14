"""트로트 밴드 연주 영상 — 연주자 도구들(드럼자세·기타샷·트롯건반)이 같이 쓰는 카메라·빛 (사용자 2026-12-14 '이 곡으로 연주 영상')
   트로트무대.py --영상 이 만든 카메라표.json(무대 좌표의 장마다 카메라·연주자 자리·빛)을 읽어, 그 연주자 하나만 따로 찍음:
     · 연주자 도구 안의 인물은 원점에서 -Y 를 봄 → 무대 자리(x, y, 돌림)의 거꾸로를 카메라·빛에 곱해 그 도구 좌표로 옮김
     · 도구가 만든 빛·바닥·배경은 숨기고, 트로트 무대 빛(그 연주자 렘브란트 키·보조 + 뒤 보라·파랑)을 똑같이 놓음
     · 투명 바탕 + 그림자만 받는 바닥(shadow catcher) → 트롯합성.py 가 빈 무대(bg) 위에 먼 연주자부터 겹침
     · 그 장에 연주자가 화면에 없으면 찍지 않음(빈 그림)
   쓰는 법(블렌더 도구 안): TR = {}; exec(open(".../트롯공통.py", encoding="utf-8").read(), TR); T = TR["준비"](sc, cam, 표, 이름, 결과폴더, 샘플)
                           매 장: if T.찍기(i): 렌더 → T.파일(i)   (안 보이면 T.빈그림(i))"""
import bpy, json, math, os
from mathutils import Vector as V, Matrix
from bpy_extras.object_utils import world_to_camera_view


class _Trot:
    pass


def 준비(sc, cam, 표, 이름, 폴더, 샘플=24, 숨김제외=()):
    J = json.load(open(표, encoding="utf-8")); x, y, r = J["연주자"][이름]
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(r), 4, "Z"); Mi = M.inverted()
    keep = set(숨김제외)
    for o in list(sc.objects):
        if o.type == "LIGHT": bpy.data.objects.remove(o); continue
        if o.name in keep: continue
        if o.type in ("MESH", "CURVE", "SURFACE") and (o.name.startswith(("바닥", "Icosphere", "배경", "무대", "벽", "하늘", "땅")) or max(o.dimensions) > 6):
            o.hide_render = True
    wd = bpy.data.worlds.new("트롯세계"); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes["Background"].inputs[1].default_value = 0.05
    wd.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    LO = {}
    for L in J["빛"]:
        nm = L["이름"]
        if nm.startswith(("키_", "보조_")) and nm.split("_", 1)[1] != 이름: continue       # 다른 연주자 몫의 키·보조는 빼고(멀리 있어 거의 안 닿음)
        d = bpy.data.lights.new("트롯" + nm, L["종류"]); d.energy = L["세기"]; d.color = L["색"]
        if L["종류"] == "AREA": d.size = L["크기"]
        if L["종류"] == "SPOT": d.spot_size = math.radians(L["퍼짐"] or 40); d.spot_blend = 0.5; d.shadow_soft_size = 0.3
        o = bpy.data.objects.new("트롯" + nm, d); sc.collection.objects.link(o); LO[nm] = (d, L["세기"], tuple(L["색"]))
        lo, am = Mi @ V(L["자리"]), Mi @ V(L["봄"]); o.location = lo; o.rotation_euler = (am - lo).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.mesh.primitive_plane_add(size=14, location=(0, 0, 0.0)); pl = bpy.context.object; pl.name = "트롯그림자바닥"; pl.is_shadow_catcher = True
    pl.data.materials.append(bpy.data.materials.new("그림자바닥"))
    sc.render.engine = "CYCLES"; sc.render.film_transparent = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    sc.render.resolution_x, sc.render.resolution_y = J["크기"]; sc.render.resolution_percentage = 100; sc.render.fps = J["fps"]
    sc.cycles.samples = int(샘플); sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = J.get("노출", -0.3)
    sc.camera = cam; cam.data.sensor_width = 36; cam.data.sensor_fit = "AUTO"; cam.data.clip_start = 0.05; cam.data.clip_end = 200; cam.data.dof.use_dof = False
    cam.data.shift_x = cam.data.shift_y = 0.0
    os.makedirs(폴더, exist_ok=True)
    T = _Trot(); T.J = J; T.N = J["장수"]; T.M = M; T.Mi = Mi
    PTS = [V((dx, dy, z)) for z in (0.05, 0.9, 1.75) for dx in (-0.55, 0.55) for dy in (-0.5, 0.4)]   # 연주자(악기 포함) 둘레 상자

    def 카메라(i):
        c = J["카메라"][min(i, T.N - 1)]; lo, tg = Mi @ V(c["loc"]), Mi @ V(c["tgt"])
        cam.location = lo; cam.rotation_euler = (tg - lo).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = c["lens"]
        cam.data.dof.use_dof = False
        for nm, (d, e0, c0) in LO.items():                                # 무대 빛 변화(장마다 세기·색)
            m_, col = c.get("빛", {}).get(nm, [1.0, None]); d.energy = e0 * m_; d.color = col or c0
        bpy.context.view_layer.update()

    def 보임(i):
        카메라(i)
        for p in PTS:
            q = world_to_camera_view(sc, cam, p)
            if q.z > 0 and -0.15 < q.x < 1.15 and -0.15 < q.y < 1.15: return True
        return False

    def 파일(i): return os.path.join(폴더, f"{i:04d}.png")

    def 빈그림(i):
        img = bpy.data.images.new("빈", 4, 4, alpha=True); img.pixels = [0.0] * 64; img.filepath_raw = 파일(i); img.file_format = "PNG"; img.save(); bpy.data.images.remove(img)

    def 찍기(i):
        """카메라를 놓고, 보이면 렌더 + 저장 → True, 이미 있거나 안 보이면 False"""
        if os.path.exists(파일(i)) and os.path.getsize(파일(i)) > 0: return False
        if not 보임(i): 빈그림(i); return False
        sc.render.filepath = 파일(i); bpy.ops.render.render(write_still=True); return True
    T.카메라, T.보임, T.파일, T.빈그림, T.찍기 = 카메라, 보임, 파일, 빈그림, 찍기
    print(f"[트롯] {이름}: 자리 ({x}, {y}) 돌림 {r}°, {T.N}장, 빛 {sum(1 for o in sc.objects if o.type == 'LIGHT')}개", flush=True)
    return T
