"""팔 가늘게 (사용자 2026-12-06 '어깨와 팔목 사이에 살이 많은데 조금 줄여줘' → '모델들은 현재 상태로 glb 로 저장해 둬')
   위팔·아래팔 살을 팔 뼈 축 쪽으로 당김(어깨 쪽 12%·손목 쪽 8% 는 점점 덜, 팔 뼈 무게가 작은 겨드랑이는 거의 그대로, 옷·셰이프키도 같이)
   · 기타샷.py 가 모델을 불러온 직후 slim_arms 를 부름(--팔살, 기본 0.88). 이미 가늘게 저장된 GLB(뼈대에 '팔살' 표시)는 건너뜀
   · GLB 에 굳혀 저장: .bpy_venv/bin/python -I 애니3D/팔_가늘게.py -- <인물.glb> <결과.glb> [--배 0.88]"""
import bpy, numpy as np
def slim_arms(objs, arm, _SLIM):
    if arm.get("팔살"): print("  팔 가늘게: 이미 굳힌 모델", arm["팔살"]); return
    import numpy as np
    _ab = arm.data.bones; _AMW = arm.matrix_world
    for o_ in [o for o in objs if o.type == "MESH" and o.vertex_groups]:
        _m = o_.data; _n = len(_m.vertices); _co = np.empty(_n * 3, np.float32); _m.vertices.foreach_get("co", _co); _co = _co.reshape(-1, 3).astype(np.float64)
        _M = np.array(o_.matrix_world); _wo = _co @ _M[:3, :3].T + _M[:3, 3]; _dl = np.zeros_like(_co); _hit = 0
        for sd_ in "LR":
            nm_ = [f"UpperArm.{sd_}", f"upperarm02.{sd_}", f"ForeArm.{sd_}", f"lowerarm02.{sd_}"]
            if not all(n_ in _ab for n_ in (f"UpperArm.{sd_}", f"ForeArm.{sd_}", f"Hand.{sd_}")): continue
            gi_ = {o_.vertex_groups[n_].index for n_ in nm_ if n_ in o_.vertex_groups}
            if not gi_: continue
            wa_ = np.zeros(_n)
            for v_ in _m.vertices:
                for g_ in v_.groups:
                    if g_.group in gi_: wa_[v_.index] += g_.weight
            ix_ = np.where(wa_ > 0.05)[0]
            if not len(ix_): continue
            P_ = [np.array(_AMW @ _ab[b_].head_local) for b_ in (f"UpperArm.{sd_}", f"ForeArm.{sd_}", f"Hand.{sd_}")]
            L1, L2 = np.linalg.norm(P_[1] - P_[0]), np.linalg.norm(P_[2] - P_[1]); LT = L1 + L2
            best_ = np.full(len(ix_), 1e9); near_ = np.zeros((len(ix_), 3)); par_ = np.zeros(len(ix_))
            for k_, (A_, B_, Ls_, st_) in enumerate(((P_[0], P_[1], L1, 0.0), (P_[1], P_[2], L2, L1))):
                u_ = np.clip(((_wo[ix_] - A_) @ (B_ - A_)) / (Ls_ * Ls_), 0, 1); Q_ = A_ + u_[:, None] * (B_ - A_); d_ = np.linalg.norm(_wo[ix_] - Q_, axis=1)
                bt_ = d_ < best_; best_[bt_] = d_[bt_]; near_[bt_] = Q_[bt_]; par_[bt_] = (st_ + u_[bt_] * Ls_) / LT
            sm_ = lambda x_: np.clip(x_, 0, 1) ** 2 * (3 - 2 * np.clip(x_, 0, 1))
            tp_ = sm_(par_ / 0.12) * sm_((1 - par_) / 0.08)
            amt_ = (1 - _SLIM) * np.clip(wa_[ix_], 0, 1) * tp_
            _dl[ix_] += (near_ - _wo[ix_]) * amt_[:, None]; _hit += int((amt_ > 0.01).sum())
        if not _hit: continue
        _dloc = _dl @ np.linalg.inv(_M[:3, :3]).T                         # 세상 좌표 옮김 → 물체 좌표
        _m.vertices.foreach_set("co", (_co + _dloc).astype(np.float32).reshape(-1))
        if _m.shape_keys:
            for kb_ in _m.shape_keys.key_blocks:
                kc_ = np.empty(_n * 3, np.float32); kb_.data.foreach_get("co", kc_); kb_.data.foreach_set("co", (kc_.reshape(-1, 3) + _dloc).astype(np.float32).reshape(-1))
        _m.update(); print(f"  팔 가늘게 {_SLIM} — {o_.name} {_hit}점")
if __name__ == "__main__":
    import sys
    a = sys.argv[sys.argv.index("--") + 1:]; k_ = float(a[a.index("--배") + 1]) if "--배" in a else 0.88
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
    objs = list(bpy.context.scene.objects); arm = next(o for o in objs if o.type == "ARMATURE")
    slim_arms(objs, arm, k_); arm["팔살"] = k_
    bpy.ops.export_scene.gltf(filepath=a[1], export_format="GLB", export_morph=True, export_skins=True, export_animations=False, export_extras=True)
    print("저장", a[1])
