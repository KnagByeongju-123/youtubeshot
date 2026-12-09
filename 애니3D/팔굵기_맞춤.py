"""팔 굵기를 기준 모델 굵기 곡선에 맞춤 (사용자 2026-12-09 '모델1번의 팔뚝과 좀 다른 것 같은데'): 팔 뼈 축에서 살까지 거리를 팔 위치(어깨 0 → 손목 1)마다 기준/지금 비율로 늘림(옷·셰이프키도 같이)
   사용: .bpy_venv/bin/python -I 애니3D/팔굵기_맞춤.py -- <인물.glb> <결과.glb> <기준 굵기.json>  (기준 json 은 같은 방법으로 잰 곡선: {"L":{"prof":[20칸 mm]}, "R":...})"""
import bpy,sys,numpy as np,json
a=sys.argv[sys.argv.index("--")+1:]; src,dst,ref=a[0],a[1],json.load(open(a[2]))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
arm=next(o for o in bpy.data.objects if o.type=="ARMATURE"); ab=arm.data.bones; AM=arm.matrix_world
body=next(o for o in bpy.data.objects if o.type=="MESH" and o.name.endswith(".body"))
def geo(o,sd):
    m=o.data; M=np.array(o.matrix_world); co=np.array([v.co[:] for v in m.vertices]); wo=co@M[:3,:3].T+M[:3,3]
    P=[np.array(AM@ab[b].head_local) for b in (f"UpperArm.{sd}",f"ForeArm.{sd}",f"Hand.{sd}")]
    gi={o.vertex_groups[n].index for n in (f"UpperArm.{sd}",f"upperarm02.{sd}",f"ForeArm.{sd}",f"lowerarm02.{sd}") if n in o.vertex_groups}
    wa=np.zeros(len(wo))
    for v in m.vertices:
        for g in v.groups:
            if g.group in gi: wa[v.index]+=g.weight
    L1,L2=np.linalg.norm(P[1]-P[0]),np.linalg.norm(P[2]-P[1]); LT=L1+L2
    best=np.full(len(wo),1e9); par=np.zeros(len(wo)); near=np.zeros_like(wo)
    for A,B,Ls,st in ((P[0],P[1],L1,0),(P[1],P[2],L2,L1)):
        u=np.clip(((wo-A)@(B-A))/(Ls*Ls),0,1); Q=A+u[:,None]*(B-A); d=np.linalg.norm(wo-Q,axis=1)
        ok=d<best; best[ok]=d[ok]; near[ok]=Q[ok]; par[ok]=(st+u[ok]*Ls)/LT
    return m,M,co,wo,wa,best,par,near
bins=np.linspace(0,1,21); mid=(bins[:-1]+bins[1:])/2
for sd in "LR":
    m,M,co,wo,wa,best,par,near=geo(body,sd)
    prof=[]
    for x0,x1 in zip(bins[:-1],bins[1:]):
        s=(par>=x0)&(par<x1)&(best<0.2)&(wa>0.5); prof.append(np.median(best[s]) if s.sum()>5 else np.nan)
    r=np.array(ref[sd]["prof"],dtype=float)/np.array(prof); r=np.where(np.isnan(r),1,r); r=np.clip(r,0.95,1.35)
    r=np.convolve(np.pad(r,1,mode="edge"),[1/3,1/3,1/3],mode="valid")
    print(sd,"비율"," ".join(f"{x:.2f}" for x in r))
    for o in [o for o in bpy.data.objects if o.type=="MESH" and o.vertex_groups]:
        if not any(n in o.vertex_groups for n in (f"UpperArm.{sd}",f"ForeArm.{sd}")): continue
        m,M,co,wo,wa,best,par,near=geo(o,sd)
        sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
        tp=sm(par/0.06)*sm((1-par)/0.06)
        f=np.interp(par,mid,r); k=1+(f-1)*np.clip(wa,0,1)*tp
        ok=(wa>0.05)&(best<0.2)
        dl=np.zeros_like(wo); dl[ok]=(wo[ok]-near[ok])*(k[ok]-1)[:,None]
        dloc=dl@np.linalg.inv(M[:3,:3]).T
        m.vertices.foreach_set("co",(co+dloc).astype(np.float32).ravel())
        if m.shape_keys:
            for kb in m.shape_keys.key_blocks:
                kc=np.empty(len(co)*3,np.float32); kb.data.foreach_get("co",kc); kb.data.foreach_set("co",(kc.reshape(-1,3)+dloc).astype(np.float32).ravel())
        m.update(); print(" ",sd,o.name,int((np.abs(k[ok]-1)>0.01).sum()),"점")
arm["팔살"]=1.0; arm["팔맞춤"]="1번"
bpy.ops.export_scene.gltf(filepath=dst,export_format="GLB",export_morph=True,export_skins=True,export_animations=False,export_extras=True); print("저장",dst)
