"""MPFB(MakeHuman) 인물 .blend 의 치마·원피스 길이를 늘려 롱드레스로 (사용자 2026-12-03 '의상은 롱드레스를 적용해줘' — 무료 옷엔 발목까지 오는 드레스가 없음)
사용: .bpy_venv/bin/python -I 실사3D/치마_늘이기.py <인물.blend> <결과 이름(확장자 없이)> <옷 이름> [--끝 0.07] [--시작 0.80] [--퍼짐 0.22] [--그림]
  예: ... 치마_늘이기.py 여자모델7.blend 여자모델7_롱 toigo_halter_dress_midi --그림
하는 일: 옷의 '시작' 높이(m, 허벅지 위) 아래 점들을 아래로 늘려 끝이 '끝' 높이(발목)에 오게, 끝으로 갈수록 '퍼짐' 만큼 살짝 넓힘
  → <결과>.blend (+ --그림 이면 <결과>_0..3.png 앞·왼옆·오른옆·뒤). 뼈 무게는 그대로라 서 있는 장면용(걷기는 확인 필요)
"""
import bpy,sys,math,mathutils
a=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
src,out,cloth=a[0],a[1],a[2]
def opt(k,d): return float(a[a.index(k)+1]) if k in a else d
HEM,Z0,FL=opt("--끝",0.07),opt("--시작",0.80),opt("--퍼짐",0.22)
bpy.ops.wm.open_mainfile(filepath=src); sc=bpy.context.scene
o=[x for x in sc.objects if x.type=='MESH' and x.name.endswith(cloth)][0]
M=o.matrix_world; Mi=M.inverted(); P=[M@v.co for v in o.data.vertices]
zmin=min(p.z for p in P); k=(Z0-HEM)/(Z0-zmin)
cx=sum(p.x for p in P)/len(P); cy=sum(p.y for p in P)/len(P)
for v,p in zip(o.data.vertices,P):
    if p.z<Z0:
        t=(Z0-p.z)/(Z0-zmin); p.z=Z0-(Z0-p.z)*k; s=1+FL*t*t
        p.x=cx+(p.x-cx)*s; p.y=cy+(p.y-cy)*s; v.co=Mi@p
o.data.update()
if "--그림" in a and sc.camera:
    cam=sc.camera; cz=cam.location.z
    for i,ang in enumerate((0,90,-90,180)):
        t=math.radians(ang); cam.location=(10*math.sin(t),-10*math.cos(t),cz)
        cam.rotation_euler=(mathutils.Vector((0,0,cz))-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=f"{out}_{i}.png"; bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=out+".blend")
print("DONE 끝", round(zmin,3), "→", HEM)
