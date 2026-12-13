# 건축자재 블렌더 파일의 부품마다 미리보기 사진을 찍고 번호 붙은 부품표(한 장 60칸)를 만듦
# 사용: BLENDER_USER_RESOURCES=$PWD/models/blender_user .bpy_venv/bin/python -I 실사3D/건축자재_사진.py -- <건축자재.blend> [<표 폴더>]
#   → <표 폴더>(기본: 파일 옆 건축자재_사진/)/부품표_N.jpg
import bpy, sys, os, math, json, tempfile, subprocess
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]
LIB = os.path.abspath(A[0]); OUTD = os.path.abspath(A[1]) if len(A) > 1 else os.path.join(os.path.dirname(LIB), '건축자재_사진')
os.makedirs(OUTD, exist_ok=True); TMP = tempfile.mkdtemp()
bpy.ops.wm.open_mainfile(filepath=LIB)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.use_denoising = False
sc.render.resolution_x = sc.render.resolution_y = 220
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.75, 0.77, 0.8, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.2
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3; sun.rotation_euler = (0.8, 0.2, 0.9)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
obs = [o for o in bpy.data.objects if o.type == 'MESH']
for o in obs: o.hide_render = True
for o in obs:
    o.hide_render = False
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; c = sum(bb, Vector()) / 8; r = max(max((v - c).length for v in bb), 0.05)
    d = r / math.sin(math.radians(17)) * 1.05
    cam.location = c + Vector((0.75, -1.0, 0.55)).normalized() * d
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.clip_end = d * 3; cam.data.clip_start = d / 100
    sc.render.filepath = os.path.join(TMP, o.name + '.jpg'); sc.render.image_settings.file_format = 'JPEG'
    bpy.ops.render.render(write_still=True)
    o.hide_render = True
# 부품표는 PIL 이 있는 파이썬으로
lst = LIB.replace('.blend', '_목록.json')
code = r'''
import json,sys,os
from PIL import Image,ImageDraw,ImageFont
tmp,lst,outd=sys.argv[1:4]
d=json.load(open(lst)); P=sorted(d['부품'],key=lambda p:(p['분류'],p['이름']))
fb=ImageFont.truetype('/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf',15); fr=ImageFont.truetype('/usr/share/fonts/truetype/nanum/NanumGothic.ttf',12)
for f in os.listdir(outd):
    if f.startswith('부품표_'): os.remove(os.path.join(outd,f))
C=10;W=200;H=230;per=60
for s in range(0,len(P),per):
    L=P[s:s+per]; R=(len(L)+C-1)//C
    im=Image.new('RGB',(C*W,R*H),'white'); dr=ImageDraw.Draw(im)
    for i,p in enumerate(L):
        x,y=i%C*W,i//C*H; f=os.path.join(tmp,p['이름']+'.jpg')
        if os.path.exists(f): im.paste(Image.open(f).resize((W-6,W-6)),(x+3,y+3))
        dr.text((x+4,y+W-2),p['이름'],fill='black',font=fb)
        dr.text((x+4,y+W+14),p['분류']+' · '+'×'.join(f'{v:g}' for v in p['크기'])+'m',fill=(90,90,90),font=fr)
    im.save(os.path.join(outd,f'부품표_{s//per+1}.jpg'),quality=82)
print('부품표',(len(P)+per-1)//per,'장',outd)
'''
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
subprocess.run([os.path.join(root, '.supertonic_venv/bin/python'), '-X', 'utf8', '-c', code, TMP, lst, OUTD], check=True)
