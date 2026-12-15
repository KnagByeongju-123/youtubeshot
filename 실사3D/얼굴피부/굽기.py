"""얼굴피부_입히기 ③ : 사진을 모델 얼굴에 비춰(눈·코·입 점을 맞춰 늘림) 피부 그림(UV)에 굽기
   사진의 그림자·빛은 빼고 바탕 피부 그림의 큰 밝기 흐름을 씀, 남은 립스틱은 사진 입술 색으로, 사진 눈썹은 지움(3D 눈썹을 씀, --사진눈썹 이면 남김)
   --눈썹그리기(사용자 2026-12-14 '눈썹은 지우고 똑같이 그리는게 낫겠어'): 3D 눈썹 대신 사진 눈썹을 피부에 그림 —
     자리·크기는 두 눈동자 기준으로 사진과 똑같이(얼굴 점 늘림을 쓰지 않음), 털 결은 사진 그대로(눈썹 지운 사진보다 어두운 만큼 = 진하기)
   사용: .mp_venv/bin/python -I 실사3D/얼굴피부/굽기.py <폴더(model_front.png·mesh.npz·lm)> <사진> <바탕 피부.png> <결과.png> [--사진눈썹] [--눈썹그리기]"""
import sys, numpy as np, cv2
from scipy.spatial import Delaunay
D, PHOTO, BASE, OUT = sys.argv[1:5]; KEEPBROW = "--사진눈썹" in sys.argv; DRAWBROW = "--눈썹그리기" in sys.argv
m=np.load(D+"/mesh.npz"); CO,NR,TRI,TUV=m["CO"],m["NR"],m["TRI"],m["TUV"]; c=m["c"]; SC=float(m["scale"]); W=int(m["W"])
Pm=np.load(D+"/model_front.png.lm.npy")[:,:2]; Pp=np.load(PHOTO+".lm.npy")[:,:2]
photo=cv2.imread(PHOTO); base=cv2.imread(BASE).astype(np.float32)/255; T=base.shape[0]; photo0=photo.copy()
if not KEEPBROW:   # 사진 눈썹 지우기: 눈썹 점 둘레를 넓혀 둘레 피부로 메움
    BL=[70,63,105,66,107,55,65,52,53,46]; BR=[300,293,334,296,336,285,295,282,283,276]; bm=np.zeros(photo.shape[:2],np.uint8); iod=np.linalg.norm(Pp[468]-Pp[473])
    for B in (BL,BR): cv2.fillPoly(bm,[cv2.convexHull(Pp[B].astype(np.int32))],255)
    k=max(3,int(iod*0.09))|1; bm=cv2.dilate(bm,np.ones((k,k),np.uint8))
    photo=cv2.inpaint(photo,bm,int(iod*0.06)+3,cv2.INPAINT_TELEA); print("사진 눈썹 지움")
photo=photo.astype(np.float32)/255
if DRAWBROW:   # 사진 눈썹 진하기(0~1)·색: 눈썹 지운 사진보다 어두운 만큼
    assert not KEEPBROW, "--눈썹그리기 는 --사진눈썹 과 함께 쓰지 않음"
    Lo=cv2.cvtColor(photo0,cv2.COLOR_BGR2Lab).astype(np.float32)[...,0]; Li=cv2.cvtColor((photo*255).astype(np.uint8),cv2.COLOR_BGR2Lab).astype(np.float32)[...,0]
    BDARK=float(sys.argv[sys.argv.index("--눈썹진하기")+1]) if "--눈썹진하기" in sys.argv else 1.0
    dk=np.clip(Li-Lo,0,None)*(bm>0); ref=np.percentile(dk[dk>4],75) if (dk>4).sum()>50 else 30
    BA=np.clip((dk-9)/max(ref-9,6)*BDARK,0,1); BA=cv2.GaussianBlur(BA,(0,0),0.4)
    hair=BA>0.9; BC=np.median(photo0[hair].astype(np.float32)/255,0) if hair.sum()>30 else np.array([0.2,0.22,0.27],np.float32)
    BC=(BC*0.6+BC.mean()*0.4)*0.7                                       # 털 색: 진한 털 평균을 조금 회색 쪽으로·더 어둡게(피부 빛에 붉게 떠 보였음)
    BCOL=np.clip(photo0.astype(np.float32)/255*0.25+BC*0.75,0,1)        # 털 색: 사진 색 1/4 + 진한 털 평균 3/4
    # 모델 화면 → 사진 화면: 두 눈동자를 맞추는 닮음 변환(회전·크기·옮김)
    pm0,pm1,pp0,pp1=Pm[468],Pm[473],Pp[468],Pp[473]; vm,vp=pm1-pm0,pp1-pp0
    z=complex(*vp)/complex(*vm); IR=np.array([[z.real,-z.imag],[z.imag,z.real]])
    def iris_map(q): return (q-pm0)@IR.T+pp0
    print("눈썹 그리기: 사진 눈썹 칸",int(hair.sum()),"평균색(BGR)",BC.round(2))
OVAL=[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
LEYE=[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246]; REYE=[362,382,381,380,374,373,390,249,263,466,388,387,386,385,384,398]
def proj(p): return np.stack([((p[:,0]-c[0])/SC+0.5)*W,(0.5-(p[:,2]-c[2])/SC)*W],1)
# 모델 화면 → 사진 화면: 점 삼각형마다 따로 늘림(piecewise affine), 밖은 닮음 변환
tri=Delaunay(Pm); A,_=cv2.estimateAffinePartial2D(Pm.astype(np.float32),Pp.astype(np.float32))
def warp(q):
    s=tri.find_simplex(q); out=q@A[:,:2].T+A[:,2]; ok=s>=0
    if ok.any():
        Tm=tri.transform[s[ok]]; b=np.einsum('nij,nj->ni',Tm[:,:2],q[ok]-Tm[:,2]); bc=np.c_[b,1-b.sum(1)]
        out[ok]=np.einsum('ni,nij->nj',bc,Pp[tri.simplices[s[ok]]])
    return out
# 화면 가리개: 얼굴 윤곽 안(가장자리 부드럽게) − 눈 구멍
mk=np.zeros((W,W),np.uint8); cv2.fillPoly(mk,[Pm[OVAL].astype(np.int32)],255)
dist=cv2.distanceTransform(mk,cv2.DIST_L2,5); fw=W*0.045
ym=np.clip((dist-6)/fw,0,1); 
eye=np.zeros((W,W),np.uint8)
for E in (LEYE,REYE): cv2.fillPoly(eye,[Pm[E].astype(np.int32)],255)
eye=cv2.dilate(eye,np.ones((9,9),np.uint8)); eye=cv2.GaussianBlur(eye.astype(np.float32)/255,(0,0),4)
SMASK=ym*(1-eye)
# 코 밑 가리개(사용자 2026-12-12 '코부분 텍스쳐만 정리'): 사진 콧구멍 그림자가 코 밑에 줄로 남음 → 이 자리는 바탕 피부 결을 씀
NOSE=[129,49,48,64,98,97,2,326,327,294,278,279,358,391,393,164,167,165]   # 콧방울 둘레 그늘 선까지
nm=np.zeros((W,W),np.uint8); cv2.fillPoly(nm,[cv2.convexHull(Pm[NOSE].astype(np.int32))],255)
iodm=np.linalg.norm(Pm[468]-Pm[473]); kd=max(3,int(iodm*0.14))|1
nm=cv2.dilate(nm,np.ones((kd,kd),np.uint8)); NMASK=cv2.GaussianBlur(nm.astype(np.float32)/255,(0,0),max(2.0,iodm*0.04))
# 피부 그림 칸 칠하기
col=np.zeros((T,T,3),np.float32); wt=np.zeros((T,T),np.float32); nt=np.zeros((T,T),np.float32)
bcol=np.zeros((T,T,3),np.float32); bal=np.zeros((T,T),np.float32)
pv=proj(CO); front=-NR[:,1]
if DRAWBROW:   # 눈썹 자리(모델 화면): 얼굴 테두리 가리개 밖으로 나간 눈썹 꼬리도 그리게(얼굴이 갸름하면 꼬리가 잘렸음)
    BAd=cv2.dilate((BA>0.02).astype(np.uint8),np.ones((15,15),np.uint8))
    def inbrow(q):
        sb=iris_map(np.asarray(q,float)[None])[0]; x,y=int(sb[0]),int(sb[1])
        return 0<=y<BAd.shape[0] and 0<=x<BAd.shape[1] and BAd[y,x]>0
sel=[i for i in range(len(TRI)) if (front[TRI[i]]>0.15).any() and all(0<=pv[j,0]<W and 0<=pv[j,1]<W for j in TRI[i]) and (SMASK[int(pv[TRI[i]][:,1].mean()),int(pv[TRI[i]][:,0].mean())]>0 or (DRAWBROW and inbrow(pv[TRI[i]].mean(0))))]
print("얼굴 삼각형",len(sel))
for i in sel:
    uv=TUV[i]*(T-1); uv[:,1]=(T-1)-uv[:,1]
    x0,y0=np.floor(uv.min(0)).astype(int); x1,y1=np.ceil(uv.max(0)).astype(int)
    xs,ys=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); P=np.stack([xs.ravel(),ys.ravel()],1).astype(np.float64)
    a,b,cc=uv; v0,v1=b-a,cc-a; d=v0[0]*v1[1]-v1[0]*v0[1]
    if abs(d)<1e-9: continue
    w1=((P[:,0]-a[0])*v1[1]-v1[0]*(P[:,1]-a[1]))/d; w2=(v0[0]*(P[:,1]-a[1])-(P[:,0]-a[0])*v0[1])/d; w0=1-w1-w2
    ok=(w0>=-0.01)&(w1>=-0.01)&(w2>=-0.01)
    if not ok.any(): continue
    B=np.c_[w0,w1,w2][ok]; P=P[ok].astype(int)
    p3=B@CO[TRI[i]]; n3=B@NR[TRI[i]]; f=-n3[:,1]/np.linalg.norm(n3,axis=1)
    q=proj(p3); qi=np.clip(q.round().astype(int),0,W-1)
    w=SMASK[qi[:,1],qi[:,0]]*np.clip((f-0.30)/0.35,0,1)
    w=w*((P[:,0]>0.62*T)&(P[:,1]>0.15*T)&(P[:,1]<0.75*T))
    src=warp(q).astype(np.float32)
    c3=cv2.remap(photo,src[:,0].reshape(-1,1),src[:,1].reshape(-1,1),cv2.INTER_LINEAR).reshape(-1,3)
    nt[P[:,1],P[:,0]]=np.maximum(nt[P[:,1],P[:,0]],NMASK[qi[:,1],qi[:,0]])
    col[P[:,1],P[:,0]]=c3; wt[P[:,1],P[:,0]]=np.maximum(wt[P[:,1],P[:,0]],w)
    if DRAWBROW:
        sb=iris_map(q).astype(np.float32); X_,Y_=sb[:,0].reshape(-1,1),sb[:,1].reshape(-1,1)
        a_=cv2.remap(BA.astype(np.float32),X_,Y_,cv2.INTER_LINEAR).ravel()*np.clip((f-0.05)/0.25,0,1)
        if (a_>0.01).any():
            bcol[P[:,1],P[:,0]]=cv2.remap(BCOL,X_,Y_,cv2.INTER_LINEAR).reshape(-1,3); bal[P[:,1],P[:,0]]=np.maximum(bal[P[:,1],P[:,0]],a_)
# 빛·색 맞추기: 사진의 큰 밝기 흐름(그림자)을 지우고 피부 그림의 큰 흐름으로 바꿈 (Lab, 가리개 안에서만 흐리기)
M=(wt>0).astype(np.float32); sig=28
def mblur(x): 
    num=cv2.GaussianBlur(x*M[...,None] if x.ndim==3 else x*M,(0,0),sig); den=cv2.GaussianBlur(M,(0,0),sig)+1e-6
    return num/(den[...,None] if x.ndim==3 else den)
Lp=cv2.cvtColor(col,cv2.COLOR_BGR2Lab); Lb=cv2.cvtColor(base,cv2.COLOR_BGR2Lab)
lo_p=mblur(Lp); lo_b=mblur(Lb)
K=1.0   # 1 = 큰 흐름은 전부 피부 그림 것
new=Lp+(lo_b-lo_p)*K
Lbs=cv2.GaussianBlur(Lb,(0,0),T/256)   # 바탕 그림에도 코 밑 테두리 줄이 그려져 있어 살짝 펴서 씀
new=new*(1-nt[...,None])+Lbs*nt[...,None]   # 코 밑은 바탕 피부(매끈하게)
res=cv2.cvtColor(new.astype(np.float32),cv2.COLOR_Lab2BGR)
out=base*(1-wt[...,None])+res*wt[...,None]
# 남은 립스틱(얼굴 섬 안, 빨간 칸)은 사진 입술 색으로 — 밝기 결은 원래 그림 것
LIP=1.0
if LIP>0:
    lb=cv2.cvtColor(base,cv2.COLOR_BGR2Lab); red=np.clip((lb[...,1]-28)/12,0,1)
    isl=np.zeros_like(red); isl[int(0.15*T):int(0.75*T),int(0.62*T):]=1; red*=isl
    lo=cv2.cvtColor(out.astype(np.float32),cv2.COLOR_BGR2Lab)
    pl=(red>0.9)&(wt>0.85)
    tgt=np.median(lo[pl],0) if pl.sum()>50 else np.array([60,30,15],np.float32)
    srcm=np.median(lb[red>0.9],0)
    fix=lb.copy(); fix[...,0]=lb[...,0]-srcm[0]+tgt[0]; fix[...,1]=tgt[1]; fix[...,2]=tgt[2]
    fixb=cv2.cvtColor(fix,cv2.COLOR_Lab2BGR); r=(red*(1-wt)*LIP)[...,None]
    out=out*(1-r)+fixb*r
    print("립스틱 칸",int((red>0.5).sum()),"사진 입술색 Lab",tgt.round(1))
if DRAWBROW:   # 피부 위에 사진 눈썹(털 결) 얹기 — 바탕 피부 밝기에 맞춰 곱하듯 어둡게
    out=out*(1-bal[...,None])+bcol*bal[...,None]; print("눈썹 그린 칸",int((bal>0.3).sum()))
cv2.imwrite(OUT,np.clip(out*255,0,255).astype(np.uint8))
print("저장",OUT, "칠한 칸",int((wt>0).sum()))
