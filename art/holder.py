# Draws the figures on the home page: the holder, and the two people the apps are for.
# People are built from small cubes; the phones are smooth and show the apps' real screens.
# Usage: python holder.py SCENE OUT.png WIDTH SAMPLES [t]
#   SCENE is hero, film, field or open. For hero, t runs from 0 (holding) to 1 (hugging).
import bpy, sys, os, math, random
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion

SCENE, OUT, W, SPP = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
T = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
ART = os.path.dirname(os.path.abspath(__file__))+'/'
CROP = {"hero": [0.0569, 0.0054, 0.8969, 1.0], "film": [0.0162, 0.0507, 0.9085, 0.9968], "field": [0.1162, 0.0507, 1.0, 0.9968], "open": [0.0, 0.0285, 0.97, 1.0]}     # the part of each frame that is kept: left, top, right, bottom

def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple(v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in c)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------- little cubes
B = .075
def template():
    v, idx = [], {}
    for sx in (0, 1):
        for sy in (0, 1):
            for sz in (0, 1):
                c = (sx, sy, sz)
                for ax in range(3):
                    p = [B if s == 0 else 1-B for s in c]; p[ax] = c[ax]
                    idx[(c, ax)] = len(v); v.append(p)
    f = []
    for ax in range(3):
        o = [a for a in range(3) if a != ax]
        for s in (0, 1):
            q = []
            for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                c = [0]*3; c[ax] = s; c[o[0]] = a; c[o[1]] = b; q.append(idx[(tuple(c), ax)])
            f.append(q)
    for ax in range(3):                                  # the chamfered edges run along ax
        o = [a for a in range(3) if a != ax]
        for a in (0, 1):
            for b in (0, 1):
                c0 = [0]*3; c0[o[0]] = a; c0[o[1]] = b; c1 = list(c0); c1[ax] = 1
                f.append([idx[(tuple(c0), o[0])], idx[(tuple(c0), o[1])], idx[(tuple(c1), o[1])], idx[(tuple(c1), o[0])]])
    for c in [(a, b, d) for a in (0, 1) for b in (0, 1) for d in (0, 1)]:
        f.append([idx[(c, 0)], idx[(c, 1)], idx[(c, 2)]])
    v = np.array(v, float); out = []
    for q in f:
        p = v[q]; n = np.cross(p[1]-p[0], p[2]-p[0])
        out.append(q if np.dot(n, p.mean(0)-.5) > 0 else q[::-1])
    return v, out
TV, TF = template()

def paint():
    m = bpy.data.materials.new('cubes'); m.use_nodes = True; nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Roughness'].default_value = .46; p.inputs['Specular IOR Level'].default_value = .32
    a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'col'; nt.links.new(a.outputs['Color'], p.inputs['Base Color'])
    return m
CUBES = paint()

def vox(cells, pivot=(0, 0, 0), M=Matrix(), jitter=.05):
    keys = [k for k in cells if not all((k[0]+d[0], k[1]+d[1], k[2]+d[2]) in cells for d in
            ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)))]
    N = np.array(keys, float); n = len(keys)
    V = (TV[None]+N[:, None]-np.array(pivot)).reshape(-1, 3)
    F = [[i+24*k for i in q] for k in range(n) for q in TF]
    me = bpy.data.meshes.new('p'); me.from_pydata(V.tolist(), [], F)
    rnd = random.Random(5); C = []
    for k in keys:
        r = 1+rnd.uniform(-jitter, jitter); c = lin(cells[k]); C += [min(1, c[0]*r), min(1, c[1]*r), min(1, c[2]*r), 1]*24
    at = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', C)
    me.materials.append(CUBES)
    o = bpy.data.objects.new('p', me); o.matrix_world = M; sc.collection.objects.link(o); return o

def box(L, x, y, z, w, d, h, c):
    for i in range(w):
        for j in range(d):
            for k in range(h): L[(x+i, y+j, z+k)] = c

# ---------- people. Front of every part faces -y.
LEG, TOR = 10, 10
def shade(h, k): return ''.join('%02x' % max(0, min(255, round(int(h[i:i+2], 16)*k))) for i in (0, 2, 4))

def head(o, M, eyes):
    L, sk, hr = {}, o['skin'], o['hair']
    box(L, 0, 0, 0, 12, 10, 11, sk)
    for x, y in ((0, 0), (11, 0), (0, 9), (11, 9)):
        for z in range(11): L.pop((x, y, z), None)
    for x in range(12):
        for y in range(10):
            if x in (0, 11) or y in (0, 9): L.pop((x, y, 0), None)
    ear = shade(sk, .93)
    if o['style'] != 'long': box(L, -1, 4, 3, 1, 2, 3, ear); box(L, 12, 4, 3, 1, 2, 3, ear)
    box(L, 5, -1, 3, 2, 1, 2, shade(sk, .9))                                  # nose
    dk = '2b1712'
    if eyes == 'open':
        for x in (3, 8): box(L, x, 0, 5, 1, 1, 2, dk)
    else:
        for x in (2, 7): L[(x, 0, 5)] = L[(x+1, 0, 6)] = L[(x+2, 0, 5)] = dk
    bl = o.get('blush', 'ef7f63')
    for x in (1, 2, 9, 10): L[(x, 0, 3)] = bl
    mo = '8c2f22'
    L[(3, 0, 2)] = L[(8, 0, 2)] = mo; box(L, 4, 0, 1, 4, 1, 1, mo)
    if eyes != 'open': box(L, 4, 0, 2, 4, 1, 1, 'fff6ea')
    # hair
    st = o['style']
    if st == 'cap':
        c = o['cap']; box(L, -0, 0, 8, 12, 10, 4, c); box(L, 1, 1, 12, 10, 8, 1, c); box(L, 1, -4, 8, 10, 4, 1, shade(c, .82))
        box(L, 4, -1, 9, 4, 1, 2, 'fff3e0'); box(L, 0, 8, 2, 12, 2, 6, hr); box(L, -0, 5, 6, 1, 4, 2, hr); box(L, 11, 5, 6, 1, 4, 2, hr)
    else:
        box(L, 0, -0, 9, 12, 10, 3, hr); box(L, 1, 1, 12, 10, 8, 1, hr)
        box(L, -1, 3, 6, 1, 7, 5, hr); box(L, 12, 3, 6, 1, 7, 5, hr); box(L, 0, 10, 2, 12, 1, 10, hr)
        if st == 'short':
            box(L, 0, -1, 9, 12, 1, 3, hr); box(L, 0, -1, 8, 4, 1, 1, hr); box(L, 1, -1, 12, 9, 2, 1, hr)
            L[(8, 3, 13)] = L[(9, 3, 13)] = L[(9, 3, 14)] = L[(7, 4, 13)] = hr
            if eyes == 'open':
                for x in (2, 3, 8, 9): L[(x, 0, 8)] = hr
        else:
            box(L, 0, -1, 9, 12, 1, 3, hr); box(L, 7, -1, 8, 5, 1, 1, hr); box(L, 10, -1, 7, 2, 1, 1, hr)
            box(L, -1, 1, -4, 1, 10, 14, hr); box(L, 12, 1, -4, 1, 10, 14, hr); box(L, 0, 10, -5, 12, 2, 16, hr); box(L, -2, 3, -3, 1, 7, 10, hr); box(L, 13, 3, -3, 1, 7, 10, hr)
            for x in (2, 3, 9): L[(x, 0, 8)] = hr
    vox(L, (6, 5, 0), M)

def seg(cells, pivot, a, d):
    q = Vector(d).normalized().to_track_quat('Z', 'Y')
    return vox(cells, pivot, Matrix.Translation(a) @ q.to_matrix().to_4x4())

def arm(o, S, Wr, pole, hand=None, fist=False, L1=7.0, L2=6.0):
    S, Wr, pole = Vector(S), Vector(Wr), Vector(pole)
    d = Wr-S; n = min(d.length, L1+L2-.02); u = d.normalized(); Wr = S+u*n
    a = (L1*L1-L2*L2+n*n)/(2*n); h = math.sqrt(max(0, L1*L1-a*a)); p = (pole-u*pole.dot(u)).normalized(); E = S+u*a+p*h
    L = {}; box(L, 0, 0, -1, 4, 4, int(L1)+2, o['shirt'])
    for z in range(-1, int(L1)+1):
        for x, y in ((0, 0), (3, 0), (0, 3), (3, 3)): L.pop((x, y, z), None)
    box(L, 0, 0, int(L1)-1, 4, 4, 2, shade(o['shirt'], .93))
    seg(L, (2, 2, 0), S, E-S)
    L = {}; box(L, 0, 0, 0, 3, 3, int(L2)+1, o['skin']); seg(L, (1.5, 1.5, 0), E, Wr-E)
    L = {}; sk = o['skin']                                                     # hand: thin along x, fingers side by side along y
    if fist:
        box(L, -1, 0, 0, 4, 4, 4, sk)
        for y in range(4): box(L, 3, y, 1, 1, 1, 3, shade(sk, 1.0 if y % 2 else .93))
    else:
        box(L, 0, 0, 0, 2, 4, 2, sk)
        for y, n_ in enumerate((2, 3, 3, 2)): box(L, 0, y, 2, 2, 1, n_, shade(sk, 1.0 if y % 2 else .95))
        box(L, 0, 4, 0, 2, 1, 2, shade(sk, .95))
    q = Vector(hand if hand is not None else Wr-E).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    HM = Matrix.Translation(Wr) @ q
    vox(L, (1, 2, 0), HM)
    return HM

def person(o, at=(0, 0), yaw=0, headrot=(0, 0, 0), eyes='open', arms=(), headshift=(0, 0, 0)):
    R = Matrix.Translation((at[0], at[1], 0)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z')
    L = {}
    for x in (-5, 1):
        box(L, x, -2, 2, 4, 5, LEG-2, o['pants']); box(L, x, -4, 0, 4, 7, 2, o.get('shoe', '2a1a14')); box(L, x, -4, 0, 4, 7, 1, 'fff3e0')
    box(L, -1, -2, LEG-2, 2, 5, 2, o['pants'])
    vox(L, (0, 0, 0), R)
    L = {}; sh = o['shirt']
    box(L, -5, -3, 0, 10, 6, TOR, sh)
    for z in range(TOR):
        for x, y in ((-5, -3), (4, -3), (-5, 2), (4, 2)): L.pop((x, y, z), None)
    box(L, -2, -2, TOR, 4, 4, 1, o['skin'])
    if o.get('apron'):
        c = o['apron']; box(L, -4, -4, -3, 8, 1, 11, c); box(L, -4, -4, 5, 1, 1, 3, sh); box(L, 3, -4, 5, 1, 1, 3, sh)
        L = {k: v for k, v in L.items() if not (k[1] == -4 and v == sh)}
        for x in (-3, 2): box(L, x, -4, 8, 1, 1, 2, c); L[(x, -3, TOR-1)] = L[(x, -2, TOR-1)] = c
        box(L, -5, -2, 1, 1, 4, 1, c); box(L, 4, -2, 1, 1, 4, 1, c)
        d = shade(c, .8); box(L, -2, -4, 3, 4, 1, 1, d)
        box(L, 1, -5, 3, 1, 1, 4, 'ffc64a'); L[(1, -5, 7)] = '2b1712'
    if o.get('belt'):
        box(L, -5, -4, 0, 10, 1, 2, '5b3520'); box(L, -6, -2, 0, 1, 4, 2, '5b3520'); box(L, 5, -2, 0, 1, 4, 2, '5b3520')
        L[(0, -5, 0)] = L[(0, -5, 1)] = L[(-1, -5, 0)] = L[(-1, -5, 1)] = 'ffc64a'; box(L, 3, -5, -2, 2, 1, 3, '7a4a2c'); L[(3, -5, 1)] = 'c9d3d8'; L[(4, -5, 2)] = 'd6482a'
    vox(L, (0, 0, 0), R @ Matrix.Translation((0, 0, LEG)))
    H = R @ Matrix.Translation((headshift[0], -1+headshift[1], LEG+TOR+1+headshift[2])) @ Euler([math.radians(a) for a in headrot], 'XYZ').to_matrix().to_4x4()
    head(o, H, eyes)
    rot = R.to_3x3(); out = []
    for a in arms:
        a = dict(a); side = a.pop('side'); S = R @ Vector((side*6.0, 0, LEG+TOR-2.5))
        hd = a.pop('hand', None)
        out.append(arm(o, S, R @ Vector(a.pop('to')), rot @ Vector(a.pop('pole')), None if hd is None else rot @ Vector(hd), **a))
    return R, out

# ---------- phones: smooth and exact
def principled(rgb, rough, metal=0):
    m = bpy.data.materials.new('m'); m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*rgb, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    return m
def outline(w, h, r, n=14):
    P = []
    for cx, cy, a0 in ((w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270)):
        for i in range(n+1): a = math.radians(a0+90*i/n); P.append((cx+r*math.cos(a), cy+r*math.sin(a)))
    return P
PW, PH, PD = 8.9, 18.6, 1.0
def phone(img, M, body='15181d'):
    P = outline(PW, PH, 1.35); n = len(P); c = .13
    rings = [(P, 0, c), (P, c, 0), (P, PD-c, 0), (P, PD, c)]
    V = []
    for pts, y, inset in rings:
        s, t = (PW-2*inset)/PW, (PH-2*inset)/PH
        V += [(x*s, y, z*t) for x, z in pts]
    F = [[i+k*n, (i+1) % n+k*n, (i+1) % n+(k+1)*n, i+(k+1)*n] for k in range(3) for i in range(n)]
    F += [list(range(n))[::-1], [i+3*n for i in range(n)]]
    me = bpy.data.meshes.new('ph'); me.from_pydata(V, [], F); me.materials.append(principled(lin(body), .28, .75)); me.validate()
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('ph', me); o.matrix_world = M; sc.collection.objects.link(o)
    w, h = PW-.62, PH-.62; S = outline(w, h, 1.06)
    me = bpy.data.meshes.new('sc'); me.from_pydata([(x, -.012, z) for x, z in S], [], [list(range(len(S)))])
    uv = me.uv_layers.new(name='uv')
    for lp in me.loops: x, z = S[lp.vertex_index]; uv.data[lp.index].uv = (x/w+.5, z/h+.5)
    m = bpy.data.materials.new('scr'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(img); tx.interpolation = 'Cubic'
    em = nt.nodes.new('ShaderNodeEmission'); gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .12
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .035; ou = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(tx.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], ou.inputs[0])
    me.materials.append(m); o = bpy.data.objects.new('sc', me); o.matrix_world = M; sc.collection.objects.link(o)
def stand(x, y, z, yaw=0, roll=0, pitch=0):              # z is the bottom edge
    return Matrix.Translation((x, y, z+PH/2)) @ Euler([math.radians(a) for a in (pitch, roll, yaw)], 'YXZ').to_matrix().to_4x4()

HOLDER = dict(skin='e7a27a', hair='2c1a15', style='short', shirt='fff3e0', pants='1d5a6c', apron='c9431c', shoe='2a1a14')
WOMAN = dict(skin='a86a43', hair='22130f', style='long', shirt='ff7a4d', pants='fff3e0', shoe='c9431c', blush='cf6a4a')
TECH = dict(skin='f0b48c', hair='8a4a22', style='cap', cap='1d5a6c', shirt='4f9bb0', pants='23323b', shoe='5b3520', belt=1)
TT, FP = ART+'../tech-teleprompter/recording.webp', ART+'fieldpad-screen.webp'
lerp = lambda a, b: a+(b-a)*T
bounce, cam = 'ffb13b', dict(yaw=0, pitch=11, look=(0, 0, 17), span=46, aspect=1.0)

if SCENE == 'hero':
    y = 18
    grp = Matrix.Rotation(math.radians(-y), 4, 'Z')
    v = lerp(7.5, 3.4); gap = lerp(5.3, 4.75); up = lerp(1.5, 1.9)
    phone(TT, grp @ stand(-gap, -7.6, up, roll=-v)); phone(FP, grp @ stand(gap, -7.6, up+lerp(0, .5), roll=v))
    person(HOLDER, yaw=-y, eyes='open' if T < .55 else 'shut', headrot=(lerp(0, 5), lerp(0, 10), lerp(7, 0)), headshift=(lerp(0, .5), lerp(0, -.8), lerp(.9, .1)), arms=[
        dict(side=-1, to=(lerp(-11.2, -9.9), -9.7, lerp(7.4, 8.4)), pole=(-1, .9, -.1), hand=(1, -.03, lerp(.05, .14)), L1=7.4, L2=8), 
        dict(side=1, to=(lerp(11.2, 9.9), -9.7, lerp(4.8, 5.6)), pole=(1, .9, -.1), hand=(-1, -.03, lerp(.08, .2)), L1=7.8, L2=8)])
    cam.update(look=(0, 0, 17.6), span=42, aspect=1.08)
elif SCENE == 'open':
    person(HOLDER, yaw=-8, headrot=(0, 4, 4), arms=[
        dict(side=-1, to=(-17.4, -4.6, 21.5), pole=(-.2, .4, -1), hand=(-.7, -.35, .62)), dict(side=1, to=(17.4, -4.6, 21.5), pole=(.2, .4, -1), hand=(.7, -.35, .62))])
    cam.update(look=(0, 0, 17.6), span=46, aspect=1.2); bounce = '12505f'
elif SCENE == 'film':
    g = Matrix.Rotation(math.radians(-14), 4, 'Z')
    phone(TT, g @ stand(6.9, -6.4, 1.6, roll=5))
    person(WOMAN, yaw=-14, headrot=(0, 4, 8), arms=[
        dict(side=-1, to=(-12.4, -3.6, 24.6), pole=(-1, 0, -.6), hand=(-.18, -.1, 1)), dict(side=1, to=(12.5, -8.5, 9.0), pole=(1, .9, -.1), hand=(-1, -.03, .12), L1=7.5, L2=8)])
    cam.update(look=(1.2, 0, 17.4), span=42, aspect=1.05); bounce = '4c56c9'
elif SCENE == 'field':
    g = Matrix.Rotation(math.radians(14), 4, 'Z')
    phone(FP, g @ stand(-6.9, -6.4, 1.6, roll=-5))
    R, H = person(TECH, yaw=14, headrot=(0, -4, -8), arms=[
        dict(side=1, to=(12.2, -4.8, 17.4), pole=(1, .2, -.8), hand=(.05, -.1, 1), fist=True, L1=6.5, L2=6), dict(side=-1, to=(-12.5, -8.5, 9.0), pole=(-1, .9, -.1), hand=(1, -.03, .12), L1=7.5, L2=8)])
    L = {}; m = 'd3dce0'; box(L, 0, 0, -5, 2, 2, 12, m); box(L, -1, 0, 7, 4, 2, 2, m); box(L, -2, 0, 9, 2, 2, 3, m); box(L, 2, 0, 9, 2, 2, 3, m)
    p = H[0].translation; vox(L, (1, 1, 0), Matrix.Translation((p.x+.2, p.y-.6, p.z+2.4)) @ Euler((0, math.radians(9), math.radians(14))).to_matrix().to_4x4())
    cam.update(look=(-.6, 0, 17.4), span=42, aspect=1.05); bounce = '2f8fe0'

# ---------- light, ground, camera
def area(loc, aim, size, rgb, power):
    l = bpy.data.lights.new('a', 'AREA'); l.energy = power; l.color = rgb; l.size = size
    o = bpy.data.objects.new('a', l); o.location = loc; sc.collection.objects.link(o); o.rotation_euler = (Vector(aim)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (1, .96, .92, 1); bg.inputs[1].default_value = .62
area((-34, -46, 58), (0, 0, 14), 22, (1, .95, .87), 21000)
area((44, -20, 30), (0, 0, 16), 26, (.86, .94, 1), 3600)
area((16, 44, 48), (0, 0, 20), 18, (1, .93, .82), 9000)
area((0, -12, -30), (0, 0, 12), 60, lin(bounce), 5200)
me = bpy.data.meshes.new('g'); s = 400; me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)]); me.materials.append(principled((.8, .8, .8), .9))
go = bpy.data.objects.new('g', me); go.is_shadow_catcher = True; sc.collection.objects.link(go)
th, el = math.radians(cam['yaw']), math.radians(cam['pitch'])
d = Vector((math.sin(th)*math.cos(el), -math.cos(th)*math.cos(el), math.sin(el))); tgt = Vector(cam['look'])
cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = cam['span']; cd.clip_end = 500
co = bpy.data.objects.new('c', cd); co.location = tgt+d*150; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(co); sc.camera = co
r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = W, round(W/cam['aspect']), 100
r.film_transparent = True; r.engine = 'CYCLES'; r.filepath = os.path.abspath(OUT); r.image_settings.color_mode = 'RGBA'
c = sc.cycles; c.device = 'CPU'; c.samples = SPP; c.use_denoising = True; c.max_bounces = 5; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.seed = 3
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
x0, y0, x1, y1 = CROP[SCENE]; full = W/(x1-x0)          # WIDTH is the width of the kept part
r.resolution_x, r.resolution_y = round(full), round(full/cam['aspect'])
r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0, x1, 1-y1, 1-y0
bpy.ops.render.render(write_still=True)
