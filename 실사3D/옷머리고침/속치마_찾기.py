import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=a[0])
o = bpy.data.objects["버스킹.elvs_double_handkerchief_halter_dress"]; me = o.data
im = bpy.data.images["chiefdoubletex1.png"]; W, H = im.size; px = np.array(im.pixels[:]).reshape(H, W, 4)
uv = me.uv_layers.active.data; vcol = np.zeros((len(me.vertices), 3)); cnt = np.zeros(len(me.vertices))
for l in me.loops:
    u, v = uv[l.index].uv; x = min(W-1, int(u % 1 * W)); y = min(H-1, int(v % 1 * H))
    vcol[l.vertex_index] += px[y, x, :3]; cnt[l.vertex_index] += 1
vcol /= np.maximum(cnt, 1)[:, None]
purple = (vcol[:,0] > vcol[:,1]*2 + 0.02) & (vcol[:,2] > 0.1)
co = np.array([v.co[:] for v in me.vertices]); z = co[:,2]
print("보라", purple.sum(), "/", len(z))
h, e = np.histogram(z[purple], bins=14, range=(0.08,1.48)); h2, _ = np.histogram(z[~purple], bins=14, range=(0.08,1.48))
for i in range(14): print(round(e[i],2), h[i], h2[i])
np.save(a[1], purple)
