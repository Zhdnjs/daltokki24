"""포장에 넣을 음식 사진을 절차적으로 모델링해 투명 배경으로 렌더링한다.
blender -b --factory-startup -P tools/blender/render_food.py -- <출력 폴더> [이름 ...]"""
import bpy, math, sys, os, random
from mathutils import Vector, noise, Euler
A = sys.argv[sys.argv.index('--') + 1:]; OUT = os.path.abspath(A[0]); ONLY = A[1:]; PI = math.pi
sc = bpy.context.scene; R = random.Random(7); rnd = lambda a, b: R.uniform(a, b)

def mat(col, rough=.45, sss=0, noise_scale=0, col2=None, trans=0, bump=0, coat=0, ior=1.45):
    m = bpy.data.materials.new('m'); m.use_nodes = True; t = m.node_tree; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); I = b.inputs
    I['Base Color'].default_value = (*col, 1); I['Roughness'].default_value = rough; I['IOR'].default_value = ior; I['Transmission Weight'].default_value = trans; I['Coat Weight'].default_value = coat
    I['Subsurface Weight'].default_value = sss; I['Subsurface Radius'].default_value = (.12, .06, .03)
    if noise_scale:
        n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = noise_scale; n.inputs['Detail'].default_value = 8; c = t.nodes.new('ShaderNodeTexCoord'); t.links.new(c.outputs['Object'], n.inputs['Vector'])
        if col2:
            r = t.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .36; r.color_ramp.elements[1].position = .64; r.color_ramp.elements[0].color = (*col, 1); r.color_ramp.elements[1].color = (*col2, 1)
            t.links.new(n.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], I['Base Color'])
        if bump: p = t.nodes.new('ShaderNodeBump'); p.inputs['Strength'].default_value = bump; p.inputs['Distance'].default_value = .02; t.links.new(n.outputs[0], p.inputs['Height']); t.links.new(p.outputs[0], I['Normal'])
    return m
def obj(me, m, loc=(0, 0, 0), rot=(0, 0, 0), sc_=1, smooth=True):
    o = bpy.data.objects.new('o', me); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; o.scale = (sc_,) * 3 if isinstance(sc_, (int, float)) else sc_
    if not me.materials: me.materials.append(m)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o
def surf(f, nu=48, nv=48):
    """f(u,v) -> 점. u,v 0~1"""
    V = [f(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]; F = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    me = bpy.data.meshes.new('s'); me.from_pydata(V, [], F); me.update(); return me
def ball(rx=1, ry=1, rz=1, amp=0, s=3, seed=0, pw=1, n=40):
    def f(u, v):
        a, b = u * 2 * PI, (v - .5) * PI; g = lambda x: math.copysign(abs(x) ** pw, x); p = Vector((g(math.cos(b)) * g(math.cos(a)) * rx, g(math.cos(b)) * g(math.sin(a)) * ry, g(math.sin(b)) * rz)); return p * (1 + amp * noise.noise(p * s + Vector((seed, seed, 0))))
    return surf(f, n, n)
def turn(prof, n=64): return surf(lambda u, v: (lambda k: (math.cos(u * 2 * PI) * k[0], math.sin(u * 2 * PI) * k[0], k[1]))(_lerp(prof, v)), n, 60)
def _lerp(p, t):
    x = t * (len(p) - 1); i = min(int(x), len(p) - 2); f = x - i; return tuple(a + (b - a) * f for a, b in zip(p[i], p[i + 1]))
def tube(pts, r, m, res=3):
    c = bpy.data.curves.new('c', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = res; s = c.splines.new('NURBS'); s.points.add(len(pts) - 1); s.use_endpoint_u = True; s.order_u = 4
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    c.use_fill_caps = True; c.materials.append(m); o = bpy.data.objects.new('t', c); sc.collection.objects.link(o); return o
def cube(w, d, h, m, loc=(0, 0, 0), rot=(0, 0, 0), bev=.03):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = (w, d, h); bpy.ops.object.transform_apply(location=False, rotation=False); o.data.materials.append(m)
    b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 4
    for p in o.data.polygons: p.use_smooth = True
    return o
def scatter(n, rad, f):
    for i in range(n): a, r = rnd(0, 2 * PI), rad * math.sqrt(rnd(0, 1)); f(math.cos(a) * r, math.sin(a) * r, i)

GREEN = lambda: mat((.12, .38, .05), .35, .2); WHITE = lambda: mat((.86, .83, .76), .4, .3)
def bowl(col, broth, rough=.08):
    obj(turn([(.45, 0), (.5, .02), (.78, .22), (.98, .55), (1.05, .78), (1.02, .79), (.95, .57), (.9, .5)]), mat(col, .15, coat=.6))
    obj(turn([(.98, .66), (.6, .668), (0, .67)]), mat(broth, rough, noise_scale=5, col2=tuple(c * .55 for c in broth)))
def noodles(col, n=70, z=.68, r=.022, rough=.22, rad=.82):
    m = mat(col, rough, .35, coat=.3)
    for i in range(n):
        cx, cy, q, a = rnd(-.38, .38), rnd(-.38, .38), rnd(.18, .5), rnd(0, 6.3); pts = []
        for k in range(16):
            t = a + k * .42; x, y = cx + math.cos(t) * q * (1 + .2 * math.sin(k)), cy + math.sin(t) * q; l = math.hypot(x, y)
            if l > rad: x, y = x / l * rad, y / l * rad
            pts.append((x, y, z + .13 * (1 - (l / .9) ** 2) * rnd(.2, 1.1) + math.sin(k * 1.3 + i) * .025))
        tube(pts, r, m)
def scallion(n=26, z=.8, rad=.6):
    m = GREEN(); m2 = mat((.55, .72, .3), .35, .2)
    def f(x, y, i): bpy.ops.mesh.primitive_torus_add(major_radius=rnd(.03, .05), minor_radius=.013, location=(x, y, z + .06 * (1 - math.hypot(x, y)) + rnd(0, .04)), rotation=(rnd(-.7, .7), rnd(-.7, .7), 0), major_segments=18, minor_segments=8); bpy.context.object.data.materials.append(R.choice([m, m2])); bpy.ops.object.shade_smooth()
    scatter(n, rad, f)
def egg_half(x, y, z, s=.27, rot=(.35, .15, 0)):
    e = obj(turn([(0, -.62), (.5, -.55), (.85, -.3), (1, -.03), (.98, 0), (0, .0)]), mat((.93, .9, .84), .25, .4, coat=.4), (x, y, z), rot, (s, s * 1.22, s)); q = obj(ball(.56, .56, .16), mat((.95, .4, .03), .2, .5, coat=.5), (0, 0, 0), (0, 0, 0)); q.parent = e
def cam(loc=(0, -2.6, 2.3), tgt=(0, 0, .45), scale=2.35):
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.data.type = 'ORTHO'; c.data.ortho_scale = scale; c.location = loc; c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

def ramen(): bowl((.05, .05, .055), (.62, .09, .01)); noodles((.93, .68, .25)); egg_half(.36, -.28, .92); scallion(); m = mat((.6, .03, .01), .3, .2); scatter(14, .6, lambda x, y, i: obj(ball(.05, .03, .02, .3, 9, i, n=10), m, (x, y, .84), (rnd(0, 1), 0, rnd(0, 3))))
def ramen_mild(): bowl((.8, .78, .72), (.85, .52, .14)); noodles((.95, .76, .36)); egg_half(-.34, -.26, .92); scallion(34)
def noodle_fire():
    bowl((.04, .04, .045), (.4, .03, .008)); noodles((.7, .1, .015), 90, .72, .027, .12); m = mat((.92, .84, .62), .4, .2); scatter(40, .5, lambda x, y, i: obj(ball(.028, .018, .012, n=8), m, (x, y, .93 - .1 * math.hypot(x, y)), (rnd(0, 1), rnd(0, 1), rnd(0, 3)))); scallion(10, .84, .4)
def noodle_black():
    bowl((.85, .83, .78), (.05, .022, .01)); noodles((.12, .045, .018), 90, .72, .028, .1); g = GREEN()
    for i in range(16): tube([(rnd(-.2, .2), rnd(-.2, .2), .98), (rnd(-.25, .25), rnd(-.25, .25), 1.05), (rnd(-.3, .3), rnd(-.3, .3), 1.0)], .012, g)
def rice():
    obj(turn([(.45, 0), (.5, .02), (.78, .22), (.95, .5), (.98, .6), (.95, .6), (.88, .5)]), mat((.86, .85, .82), .12, coat=.5)); obj(ball(.86, .86, .5, .05, 6), mat((.85, .82, .74), .4, .5), (0, 0, .55)); m = mat((.93, .91, .85), .22, .6); g = ball(.062, .027, .025, n=12); g.materials.append(m)
    for i in range(1500): a, b = rnd(0, 2 * PI), math.asin(rnd(.02, 1)); obj(g, m, (math.cos(a) * math.cos(b) * .87, math.sin(a) * math.cos(b) * .87, .55 + math.sin(b) * .5), (rnd(0, 3), rnd(0, 3), rnd(0, 3)))
def soup():
    bowl((.1, .09, .085), (.5, .42, .2)); m = mat((.02, .07, .018), .12, .1, coat=.6)
    for i in range(26): x, y, s = rnd(-.6, .6), rnd(-.6, .6), rnd(0, 9); obj(surf(lambda u, v: (x + (u - .5) * .5 + noise.noise((v * 3, s, 0)) * .12, y + (v - .5) * .3 + noise.noise((u * 3, s, 5)) * .12, .7 + noise.noise((u * 4, v * 4, s)) * .13 + .03), 16, 16), m, rot=(0, 0, 0))
    b = mat((.34, .17, .1), .4, .2, 12, (.5, .28, .18)); [obj(ball(.17, .12, .07, .3, 5, i, .7), b, (rnd(-.4, .4), rnd(-.4, .4), .77), (rnd(-.3, .3), rnd(-.3, .3), rnd(0, 3))) for i in range(6)]
def pile(n, f, rad=.75, h=.75):
    for i in range(n): t = i / n; a = i * 2.4; r = rad * (1 - t) ** .6 * rnd(.7, 1); f((math.cos(a) * r, math.sin(a) * r * .8, .1 + t * h), (rnd(-.9, .9), rnd(-.9, .9), rnd(0, 6.3)), i)
def chips():
    ms = [mat((.93, .6, .16), .5, .2, 5, (.8, .38, .07), bump=.25), mat((.95, .67, .22), .5, .2, 4, (.86, .48, .1), bump=.25)]
    def f(p, r, i):
        s = rnd(0, 50); me = surf(lambda u, v: (lambda a, q: (math.cos(a) * q * .4, math.sin(a) * q * .32, (math.cos(a) ** 2 - math.sin(a) ** 2 * .6) * q * q * .14 + noise.noise((q * 5 * math.cos(a), q * 5 * math.sin(a), s)) * .03))(u * 2 * PI, v), 40, 12); o = obj(me, ms[i % 2], p, r); o.modifiers.new('s', 'SOLIDIFY').thickness = .012
    pile(26, f)
def honey(): chips(); m = mat((.95, .5, .04), .03, trans=.75); tube([(-.5, -.6, .5), (-.2, -.65, .72), (.05, -.45, .95), (.2, -.5, .75), (.5, -.62, .55)], .035, m)
def rings():
    m = mat((.86, .5, .13), .65, .1, 14, (.66, .3, .05), bump=.8)
    pile(18, lambda p, r, i: obj(surf(lambda u, v: (lambda a, b, k: ((.3 + .085 * k * math.cos(b)) * math.cos(a), (.3 + .085 * k * math.cos(b)) * math.sin(a), .085 * k * math.sin(b)))(u * 2 * PI, v * 2 * PI, 1 + noise.noise((math.cos(u * 6.28) * 5, math.sin(u * 6.28) * 5, i + math.cos(v * 6.28))) * .45), 60, 20), m, p, r))
def shrimp():
    m = mat((.93, .56, .3), .6, .15, 20, (.84, .36, .16), bump=.4)
    def f(p, r, i): o = tube([(-.35, 0, 0), (-.15, 0, .05), (.1, 0, .06), (.35, 0, .0)], .055, m); o.location = p; o.rotation_euler = r
    pile(38, f)
def corn():
    m = mat((.95, .58, .08), .6, .1, 18, (.86, .4, .03), bump=.5); pile(26, lambda p, r, i: obj(surf(lambda u, v: (math.cos(u * 6.28) * (.03 + .16 * v), math.sin(u * 6.28) * (.03 + .16 * v), v * .5), 28, 12), m, p, r))
def popcorn():
    m = mat((.94, .8, .5), .5, .4, 3, (.7, .3, .05)); m2 = mat((.93, .87, .72), .5, .5)
    def f(p, r, i):
        for k in range(6): obj(ball(.1, .1, .09, .5, 8, i * 7 + k, n=16), R.choice([m, m, m2]), (p[0] + rnd(-.09, .09), p[1] + rnd(-.09, .09), p[2] + rnd(-.07, .07)))
    pile(46, f, .75, .7)
CHOC = lambda: mat((.055, .018, .007), .22, .05, coat=.4)
def pie():
    c, w = CHOC(), WHITE(); k = mat((.6, .33, .13), .7, noise_scale=20, col2=(.45, .22, .07), bump=.4)
    d = lambda r, z, h: turn([(0, z), (r * .9, z), (r, z + h * .2), (r, z + h * .8), (r * .9, z + h), (0, z + h)])
    obj(d(.62, 0, .32), c, (-.3, .1, .3), (.9, 0, -.2)); [obj(turn([(0, z), (.62, z), (.63, z + h * .5), (.6, z + h), (0, z + h)]), m, (.35, -.35, 0)) for z, h, m in ((0, .05, c), (.05, .11, k), (.16, .13, w), (.29, .11, k), (.4, .06, c))]
def stick():
    b = mat((.8, .5, .2), .55, .1, 16, (.66, .36, .11), bump=.2); c = CHOC()
    for i in range(9): x = -.55 + i * .14; q = rnd(-.05, .05); tube([(x, -.8 + q, .1), (x + .05, 0, .1 + (i % 3) * .07), (x + .1, .9 + q, .15)], .04, b); tube([(x + .0, -.45 + q, .105 + (i % 3) * .02), (x + .05, .1, .1 + (i % 3) * .07), (x + .1, .93 + q, .15)], .053, c)
def grapes():
    m = mat((.16, .015, .2), .08, .4, coat=1, trans=.25); pile(30, lambda p, r, i: obj(ball(.17, .17, .18), m, p, r), .6, .8); g = GREEN(); tube([(0, 0, .9), (.05, .1, 1.15), (.2, .2, 1.25)], .03, mat((.25, .16, .06), .6)); obj(surf(lambda u, v: ((u - .5) * .5, v * .45, .06 * math.sin(u * 9) * v), 20, 20), g, (.05, .05, 1.0), (.4, .2, -.6))
def bears():
    ms = [mat(c, .1, .3, trans=.55, coat=.6) for c in ((.9, .06, .04), (.1, .6, .06), (.95, .6, .02), (.95, .3, .02))]
    def f(p, r, i):
        m = ms[i % 4]; e = bpy.data.objects.new('e', None); sc.collection.objects.link(e); e.location = p; e.rotation_euler = r
        for q, s in (((0, 0, 0), (.13, .09, .17)), ((0, -.01, .22), (.11, .09, .1)), ((-.08, 0, .31), (.04, .03, .04)), ((.08, 0, .31), (.04, .03, .04)), ((-.12, -.05, .05), (.04, .06, .04)), ((.12, -.05, .05), (.04, .06, .04)), ((-.09, -.07, -.13), (.05, .08, .05)), ((.09, -.07, -.13), (.05, .08, .05))): obj(ball(*s, n=14), m, q).parent = e
    pile(26, f, .75, .7)
def choco():
    c = CHOC()
    for k, (loc, rot) in enumerate((((-.1, .15, .12), (.12, 0, .3)), ((.15, -.3, .3), (.2, .1, -.25)))):
        e = bpy.data.objects.new('e', None); sc.collection.objects.link(e); e.location = loc; e.rotation_euler = rot; cube(1.3, .8, .08, c).parent = e
        for i in range(4):
            for j in range(3): cube(.27, .21, .1, c, (-.48 + i * .32, -.26 + j * .26, .07), bev=.035).parent = e
BREAD = lambda c=(.72, .33, .08), d=(.5, .18, .03): mat(c, .38, .15, 3, d, coat=.25)
def bun(cut=None, top=None):
    obj(ball(.8, .7, .48, .05, 2), top or BREAD(), (-.15, .15, .45))
    if cut:
        q = obj(turn([(0, 0), (.55, 0), (.66, .16), (.6, .34), (.3, .46), (0, .48)]), BREAD(), (.52, -.8, .3), (-1.9, 0, .3), .85); w = mat((.9, .74, .45), .7, .2, 30, (.95, .84, .6), bump=.5)
        obj(turn([(0, 0), (.62, -.002)]), w, (.52, -.8, .3), (-1.9, 0, .3), .87); c = obj(ball(.34, .3, .13, .2, 5), cut, (.52, -.82, .3), (-1.9, 0, .3), .9)
def br1(): bun(mat((.95, .86, .6), .3, .5))
def br2(): bun(mat((.12, .025, .015), .5, .1, 14, (.2, .05, .03), bump=.6))
def br3():
    bun(); m = mat((.82, .5, .17), .75, .1, 12, (.68, .34, .08), bump=.5)
    for i in range(420): a, b = rnd(0, 2 * PI), math.asin(rnd(.25, 1)); obj(ball(.05, .05, .04, .6, 9, i, n=8), m, (-.15 + math.cos(a) * math.cos(b) * .78, .15 + math.sin(a) * math.cos(b) * .68, .45 + math.sin(b) * .47))
def nuts():
    a = mat((.45, .17, .05), .55, .05, 14, (.3, .1, .025), bump=.5); c = mat((.88, .7, .42), .45, .2); w = mat((.5, .27, .1), .6, 0, 9, (.3, .13, .04), bump=1); b = mat((.03, .02, .06), .4)
    pile(44, lambda p, r, i: [lambda: obj(ball(.17, .1, .07, .1, 6, i, .9), a, p, r), lambda: obj(ball(.17, .08, .07, .15, 3, i), c, p, r), lambda: obj(ball(.17, .15, .1, .75, 9, i), w, p, r), lambda: obj(ball(.08, .08, .07, .3, 9, i), b, p, r)][i % 4](), .75, .6)
SESAME = lambda n, z, rad, cx=0, cy=0: scatter(n, rad, lambda x, y, i: obj(ball(.022, .013, .009, n=6), bpy.data.materials.get('ses') or _ses(), (cx + x, cy + y, z), (rnd(0, 1), rnd(0, 1), rnd(0, 3))))
def _ses(): m = mat((.9, .78, .5), .4); m.name = 'ses'; return m
def grain_area(x0, y0, x1, y1, z, n):
    cube(x1 - x0, y1 - y0, .16, WHITE(), ((x0 + x1) / 2, (y0 + y1) / 2, z - .04), bev=.05); m = mat((.93, .91, .85), .22, .6); g = ball(.045, .02, .019, n=10); g.materials.append(m)
    for i in range(n): obj(g, m, (rnd(x0 + .02, x1 - .02), rnd(y0 + .02, y1 - .02), z + .045 + rnd(-.01, .025)), (rnd(-.5, .5), rnd(-.5, .5), rnd(0, 3)))
def dosirak(meat, meat2):
    """폭 2.2 x 깊이 1.7 도시락을 바로 위에서 찍는다"""
    k = mat((.02, .018, .017), .35); cube(2.2, 1.7, .08, k, (0, 0, 0), bev=.03)
    for x, y, w, d in ((0, .82, 2.2, .06), (0, -.82, 2.2, .06), (-1.07, 0, .06, 1.7), (1.07, 0, .06, 1.7), (.02, 0, .05, 1.7), (.55, -.25, 1.05, .05), (.38, -.55, .05, .6), (-.52, -.45, 1.05, .05)): cube(w, d, .3, k, (x, y, .12), bev=.02)
    grain_area(-1, -.38, -.04, .75, .16, 1500); SESAME(40, .24, .2, -.5, .2)
    m = mat(meat, .22, .1, 6, meat2, coat=.5, bump=.4)
    for i in range(46): x, y, s = rnd(.2, .92), rnd(-.08, .66), rnd(0, 99); obj(surf(lambda u, v: ((u - .5) * .36, (v - .5) * .2, noise.noise((u * 3, v * 2, s)) * .17), 14, 10), m, (x, y, .16 + rnd(0, .13)), (rnd(-.3, .3), rnd(-.3, .3), rnd(0, 3))).modifiers.new('s', 'SOLIDIFY').thickness = .03
    SESAME(50, .36, .34, .56, .3); g = GREEN(); [obj(ball(.035, .05, .012, n=8), g, (.56 + rnd(-.3, .3), .3 + rnd(-.3, .3), .37), (rnd(-1, 1), rnd(-1, 1), rnd(0, 3))) for _ in range(20)]
    e = mat((.95, .62, .1), .4, .3, 8, (.98, .75, .25)); [cube(.21, .28, .13, e, (-.88 + i * .24, -.62, .15), (0, .25, 0), .03) for i in range(4)]
    kc = mat((.75, .1, .025), .2, .15, 7, (.9, .55, .3), coat=.5); [obj(surf(lambda u, v: ((u - .5) * .26, (v - .5) * .2, noise.noise((u * 4, v * 4, i)) * .1), 12, 12), kc, (.2 + rnd(-.1, .12), -.55 + rnd(-.15, .15), .16 + rnd(0, .1)), (rnd(-.5, .5), rnd(-.5, .5), rnd(0, 3))) for i in range(16)]
    s = mat((.08, .25, .04), .3, .1, coat=.3)
    for i in range(50): x, y = .7 + rnd(-.2, .24), -.55 + rnd(-.14, .14); tube([(x - .1, y, .14), (x, y + rnd(-.1, .1), .2 + rnd(0, .08)), (x + .1, y + rnd(-.08, .08), .15)], .012, s, 2)
def do1(): dosirak((.62, .1, .02), (.38, .05, .012))
def do2(): dosirak((.26, .1, .035), (.13, .045, .015))
def salad():
    cube(2.2, 1.8, .08, mat((.02, .018, .017), .35), (0, 0, -.05), bev=.1); gs = [mat(c, .3, .3, 4, d) for c, d in (((.1, .34, .03), (.35, .6, .12)), ((.35, .6, .12), (.6, .75, .3)), ((.2, .03, .08), (.12, .3, .05)))]
    for i in range(120): x, y, s = rnd(-.85, .85), rnd(-.65, .65), rnd(0, 99); obj(surf(lambda u, v: ((u - .5) * .55, (v - .5) * .45, noise.noise((u * 4, v * 4, s)) * .22), 16, 16), gs[i % 5 % 3], (x, y, .1 + rnd(0, .25)), (rnd(-.5, .5), rnd(-.5, .5), rnd(0, 6)))
    c = mat((.88, .72, .5), .45, .3, 7, (.76, .48, .22)); [obj(ball(.2, .1, .06, .1, 4, i, .7), c, (-.35 + i * .15, .05 + (i % 2) * .05, .48), (.35, 0, 1.2)) for i in range(6)]
    t = mat((.8, .04, .015), .1, .3, coat=.8); [obj(ball(.13, .13, .13), t, p) for p in ((.65, .35, .42), (.75, -.1, .42), (.5, -.4, .42), (-.7, .4, .42))]; egg_half(-.65, -.35, .5, .2, (.2, 0, .5))
def sand():
    """이등변 단면. 정면(-Y)에서 찍는다"""
    b = mat((.94, .84, .64), .8, .2, 28, (.88, .73, .48), bump=.7); h, y, g, w = mat((.86, .4, .36), .35, .3), mat((.95, .72, .2), .5, .3, 9, (.97, .85, .5)), GREEN(), WHITE()
    z = -.08
    for t, m, wob in ((.5, b, 0), (.07, w, .02), (.09, g, .06), (.12, h, .02), (.07, g, .06), (.34, y, .03), (.07, w, .02), (.62, b, 0)):
        s = rnd(0, 90); obj(surf(lambda u, v, z=z, t=t: (lambda a: ((u - .5) * 3, math.sin(a) * .1 - .1, z + t / 2 - math.cos(a) * t / 2 * 1.05 + noise.noise((u * 14, s, 0)) * wob))(v * PI * 1), 120, 12), m); z += t
def burger():
    obj(ball(.85, .85, .5, .02, 2), BREAD(), (0, 0, .78)); obj(turn([(0, .0), (.75, 0), (.84, .1), (.8, .24), (0, .25)]), BREAD()); SESAME(1, 5, .1)
    [obj(ball(.035, .022, .014, n=8), bpy.data.materials['ses'], (math.cos(a) * math.cos(b) * .85, math.sin(a) * math.cos(b) * .85, .78 + math.sin(b) * .5), (0, 0, a)) for a, b in ((rnd(0, 6.3), rnd(.6, 1.5)) for _ in range(70))]
    obj(ball(.86, .86, .13, .15, 5), mat((.14, .05, .02), .5, 0, 14, (.24, .1, .04), bump=1), (0, 0, .4)); g = mat((.2, .5, .06), .3, .3, 4, (.45, .7, .15)); obj(surf(lambda u, v: (lambda a, r: (math.cos(a) * r, math.sin(a) * r, .58 + math.sin(a * 13) * .06 * v + noise.noise((a * 3, v, 0)) * .06))(u * 2 * PI, .5 + v * .52), 140, 10), g); cube(1.25, 1.25, .035, mat((.95, .55, .06), .35, .3), (0, 0, .52), (0, 0, .5), .015); obj(turn([(0, .6), (.82, .6), (.84, .64), (.82, .69), (0, .69)]), mat((.75, .06, .02), .2, .3))
def kimbap():
    k = mat((.012, .02, .012), .45, bump=.3, noise_scale=30); cs = [mat(c, .35, .2) for c in ((.95, .7, .1), (.9, .3, .02), (.1, .33, .04), (.85, .35, .3), (.95, .85, .1), (.3, .13, .05))]; g = ball(.045, .022, .02, n=8); m = mat((.93, .91, .85), .25, .6); g.materials.append(m)
    for p, r in (((-.5, .1, .45), (1.25, 0, .2)), ((.1, .0, .45), (1.2, 0, .1)), ((.62, -.25, .47), (1.1, 0, -.2))):
        e = bpy.data.objects.new('e', None); sc.collection.objects.link(e); e.location = p; e.rotation_euler = r; q = [obj(turn([(.42, 0), (.44, .01), (.44, .28), (.42, .29)]), k), obj(turn([(0, .27), (.42, .275)]), WHITE())]
        for i in range(260): a, l = rnd(0, 6.3), .41 * math.sqrt(rnd(.12, 1)); q.append(obj(g, m, (math.cos(a) * l, math.sin(a) * l, .285), (rnd(-.4, .4), rnd(-.4, .4), rnd(0, 3))))
        for i, c in enumerate(cs): a = i * 1.05; q.append(cube(.13, .12, .3, c, (math.cos(a) * .13, math.sin(a) * .13, .17), (0, 0, a), .02))
        for x in q: x.parent = e
def eggs():
    m = mat((.42, .19, .08), .35, .15, 5, (.32, .13, .05)); [obj(ball(.34, .34, .44), m, p, r) for p, r in (((-.4, .2, .35), (1.4, 0, .5)), ((.25, .3, .36), (1.5, 0, -.4)))]; egg_half(.05, -.35, .45, .42, (.75, 0, .2))
def pudding(): obj(turn([(0, 0), (.72, 0), (.74, .05), (.58, .75), (.54, .8), (0, .8)]), mat((.95, .72, .32), .15, .5, coat=.5)); obj(turn([(0, .86), (.45, .86), (.58, .8), (.64, .55), (.62, .5)]), mat((.3, .08, .01), .05, .1, coat=1)); obj(turn([(0, -.05), (1.02, -.02), (1.05, .03)]), mat((.85, .84, .8), .1))
def melon(): m = mat((.42, .8, .3), .35, .5, 9, (.55, .88, .4)); cube(.8, .4, 1.35, m, (0, 0, .95), (0, .25, 0), .18); cube(.16, .06, .6, mat((.8, .6, .35), .6), (-.24, 0, .05), (0, .25, 0), .03)
def cone():
    w = mat((.75, .42, .14), .6, .1, 10, (.6, .3, .08), bump=.3); obj(surf(lambda u, v: (math.cos(u * 6.283) * (.03 + .4 * v) * (1 + .03 * math.sin((u * 14 + v * 7) * 6.283)), math.sin(u * 6.283) * (.03 + .4 * v), v * 1.05), 160, 50), w); [obj(ball(.45 - i * .12, .45 - i * .12, .2, .06, 4, i), CHOC() if i % 2 else WHITE(), (0, 0, 1.12 + i * .2)) for i in range(4)]
def tube_ice(): m = mat((.15, .5, .85), .06, trans=.5, coat=.8); tube([(-.6, 0, .3), (-.2, 0, .5), (.2, 0, .85), (.6, 0, 1.15)], .19, m, 8); tube([(-.6, -.45, .2), (-.2, -.45, .32), (.25, -.45, .55), (.6, -.45, .75)], .19, mat((.9, .1, .05), .06, trans=.5, coat=.8), 8)
def banana():
    m = mat((.95, .68, .06), .45, .2, 2.5, (.98, .78, .16)); d = mat((.16, .08, .02), .7)
    for k in range(3): o = obj(surf(lambda u, v: (lambda a, r: ((-.75 + 1.5 * v), math.cos(u * 6.283) * r, .55 * (2 * v - 1) ** 2 + math.sin(u * 6.283) * r))(0, .19 * min(1, math.sin(PI * max(.015, min(.985, v))) ** .4) * (1 + .05 * math.cos(u * 6.283 * 5))), 40, 60), m, (0, -.3 + k * .28, .25), (.5 - k * .3, 0, .12 * k)); obj(ball(.06, .06, .07), d, (.74, 0, .52)).parent = o
def strawberry():
    m = mat((.8, .03, .02), .2, .3, coat=.7); s = mat((.9, .65, .15), .4); g = GREEN()
    for p, r, k in (((-.4, .15, .55), (.5, .4, 0), 1), ((.4, -.05, .5), (.7, -.4, 0), 1.05)):
        prof = lambda v: .5 * math.sin(PI * min(1, .02 + v * .98)) ** .7 * (.55 + .6 * v); e = obj(surf(lambda u, v: (math.cos(u * 6.283) * prof(v), math.sin(u * 6.283) * prof(v), v * 1 - .5), 50, 40), m, p, r, k)
        for i in range(70): v, a = .1 + .8 * i / 70, i * 2.4; obj(ball(.02, .012, .03, n=6), s, (math.cos(a) * prof(v) * 1.005, math.sin(a) * prof(v) * 1.005, v - .5)).parent = e
        for i in range(7): a = i * .9; o = obj(surf(lambda u, v: ((u - .5) * .2 * math.sin(PI * min(1, v + .12)), v * .42, .06 - v * v * .16), 8, 10), g, (0, 0, .44), (0, 0, a)); o.parent = e
def beans():
    m = mat((.12, .045, .015), .28, 0, 9, (.07, .024, .008), coat=.4); pile(60, lambda p, r, i: obj(surf(lambda u, v: (lambda a, b: (math.cos(b) * math.cos(a) * .2, math.cos(b) * math.sin(a) * .14, (math.sin(b) * .1 if math.sin(b) < 0 else math.sin(b) * .06 - .035 * math.exp(-(math.sin(a) * math.cos(b) * 9) ** 2))))(u * 6.283, (v - .5) * PI), 40, 30), m, p, r), .8, .6)

TOP, FRONT = dict(loc=(0, 0, 5), tgt=(0, .0001, 0)), dict(loc=(0, -5, .7), tgt=(0, 0, .7))
JOBS = {f.__name__: (f, {}) for f in (ramen, ramen_mild, noodle_fire, noodle_black, rice, soup, chips, honey, rings, shrimp, corn, popcorn, pie, stick, grapes, bears, choco, br1, br2, br3, nuts, kimbap, eggs, pudding, melon, cone, tube_ice, banana, strawberry, beans)}
JOBS |= {'burger': (burger, dict(loc=(0, -3.2, 1.3), tgt=(0, 0, .6), scale=2.1)), 'do1': (do1, {**TOP, 'scale': 2.2}), 'do2': (do2, {**TOP, 'scale': 2.2}), 'salad': (salad, {**TOP, 'scale': 2.2}), 'sand': (sand, {**FRONT, 'scale': 1.9})}
for k in ('melon', 'cone', 'tube_ice', 'grapes', 'strawberry', 'pudding'): JOBS[k] = (JOBS[k][0], dict(loc=(0, -3.2, 1.7), tgt=(0, 0, .7), scale=2.3))
sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.view_settings.view_transform = 'Standard'
try:
    pr = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try: pr.compute_device_type = t
        except TypeError: continue
        pr.refresh_devices()
        if any(d.type == t for d in pr.devices):
            for d in pr.devices: d.use = d.type == t
            sc.cycles.device = 'GPU'; print('GPU', t); break
except Exception as e: print('CPU', e)
import time
for name, (f, c) in JOBS.items():
    if ONLY and name not in ONLY: continue
    t = time.time()  # 장면만 비우고 렌더 설정은 유지한다
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for col in (bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.lights, bpy.data.cameras): [col.remove(x) for x in list(col)]
    R.seed(name); f(); cam(**c); W = c.get('scale', 2.35)
    sc.render.resolution_x = 512; sc.render.resolution_y = 396 if name in ('do1', 'do2') else 420 if name == 'salad' else 512
    sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.9, .95, 1, 1); bg.inputs[1].default_value = .55
    for loc, e, s, col in (((-2.2, -1.6, 3.2), 170, 1.6, (1, .95, .88)), ((2.6, .8, 2.2), 90, 1.2, (.9, .95, 1)), ((0, 2.4, 2.6), 90, 1, (1, 1, 1))):
        l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); l.data.energy = e * .62; l.data.size = s; l.data.color = col; l.location = loc; l.rotation_euler = (Vector((0, 0, .4)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(l)
    sc.render.filepath = f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True); print('FOOD', name, round(time.time() - t, 1), 's')
