"""상품 모델을 만들어 products.glb로 내보내고, 봉지 구김 노멀·AO 맵을 굽는다.
blender -b --factory-startup -P tools/blender/build_products.py -- items.json assets/products
좌표: Blender -Y가 상품 앞면이며, glTF에서는 +Z가 된다. UV 배치는 index.html의 packTex와 맞춰야 한다."""
import bpy, bmesh, json, math, sys, os
from mathutils import Vector, noise
items_path, OUT = sys.argv[sys.argv.index('--') + 1:][:2]
OUT = os.path.abspath(OUT); ITEMS = json.load(open(items_path, encoding='utf8'))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene; PI = math.pi

def make(name, verts, faces, uvs, colors=None, smooth=True):
    """uvs: 면마다 꼭짓점 순서대로의 (u, v) 목록"""
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    lay = me.uv_layers.new(name='UVMap'); i = 0
    for f in uvs:
        for uv in f: lay.data[i].uv = uv; i += 1
    if colors:
        ca = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT')
        for k, c in enumerate(colors): ca.data[k].color = (*c, 1)
    for p in me.polygons: p.use_smooth = smooth
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o

def sharp(o, deg=40):
    bpy.context.view_layer.objects.active = o
    for x in bpy.data.objects: x.select_set(x is o)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(deg))

def lathe(name, prof, w, h, segs=20, vr=(0, 1), lid=None):
    """prof: (반지름 0~1, 높이 0~1). 앞면이 u=.5. lid=(중심u,중심v,ru,rv)면 맨 위 원판을 따로 편다."""
    V, F, U = [], [], []
    for r, z in prof:
        for s in range(segs):
            a = PI / 2 + 2 * PI * s / segs
            V.append((math.cos(a) * r * w / 2, math.sin(a) * r * w / 2, z * h))
    v = lambda z: vr[0] + (vr[1] - vr[0]) * z
    # a=90°(뒤)에서 시작해 반시계로 돌면 앞(-Y)이 정확히 절반 지점이다
    n = len(prof); top = next((i for i in range(n) if lid and prof[i][1] >= .999), n)
    for i in range(n - 1):
        for s in range(segs):
            t = (s + 1) % segs; F.append((i * segs + s, i * segs + t, (i + 1) * segs + t, (i + 1) * segs + s))
            if i >= top:
                def c(k, q): x, y, _ = V[k * segs + q]; return (lid[0] + x / (w / 2) * lid[2], lid[1] + y / (w / 2) * lid[3])
                U.append((c(i, s), c(i, t), c(i + 1, t), c(i + 1, s)))
            else: U.append(((s / segs, v(prof[i][1])), ((s + 1) / segs, v(prof[i][1])), ((s + 1) / segs, v(prof[i + 1][1])), (s / segs, v(prof[i + 1][1]))))
    for i, rev in ((0, True), (n - 1, False)):
        idx = [i * segs + s for s in range(segs)]; idx = idx[::-1] if rev else idx; F.append(tuple(idx))
        U.append([(lid[0] + V[k][0] / (w / 2) * lid[2], lid[1] + V[k][1] / (w / 2) * lid[3]) if lid and not rev else (.5 + V[k][0] / w * .1, v(prof[i][1])) for k in idx])
    o = make(name, V, F, U); sharp(o, 50); return o

def finish(name, bm, uvf, w=0):
    me = bpy.data.meshes.new(name); bm.normal_update(); lay = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        f.smooth = True
        for l in f.loops: l[lay].uv = uvf(l.vert.co, f.normal)
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    m = o.modifiers.new('n', 'WEIGHTED_NORMAL'); m.keep_sharp = False
    return o

def box(name, w, h, d, bev=.004, gable=False):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((v.co.x * w, v.co.y * d, (v.co.z + .5) * h * (.78 if gable else 1)))
    if gable:
        top = next(f for f in bm.faces if f.normal.z > .9); r = bmesh.ops.extrude_face_region(bm, geom=[top]); bmesh.ops.delete(bm, geom=[top], context='FACES_ONLY')
        vs = [v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)]
        for v in vs: v.co.z = h * .94; v.co.y *= .07
        f2 = next(f for f in bm.faces if f.normal.z > .9); r = bmesh.ops.extrude_face_region(bm, geom=[f2]); bmesh.ops.delete(bm, geom=[f2], context='FACES_ONLY')
        for v in r['geom']:
            if isinstance(v, bmesh.types.BMVert): v.co.z = h
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bev, d * .2), segments=1 if gable else 2, profile=.6, affect='EDGES', clamp_overlap=True)
    W, H = w + d, h + d
    def uv(c, n):
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        if az > max(ax, ay) and not (gable and c.z > h * .5): return ((c.x + w / 2) / W, (h + (c.y + d / 2)) / H)
        if ax > ay: return ((w + (c.y + d / 2)) / W, c.z / H)
        return ((c.x + w / 2) / W, c.z / H)
    return finish(name, bm, uv)

def prism(name, w, h, d, bev):
    bm = bmesh.new(); a = [bm.verts.new((x, -d / 2, z)) for x, z in ((-w / 2, 0), (w / 2, 0), (0, h))]; f = bm.faces.new(a)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in r['geom']:
        if isinstance(v, bmesh.types.BMVert): v.co.y = d / 2
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=3, profile=.5, affect='EDGES')
    return finish(name, bm, lambda c, n: (c.x / w + .5, c.z / h))

def tray(name, w, h, d):
    """비스듬히 세운 도시락. 윗면 전체가 조리 사진 영역"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        k = .9 if v.co.z < 0 else 1; v.co = Vector((v.co.x * w * k, v.co.y * d * k, (v.co.z + .5) * h))
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > h * .5], offset=.016, segments=3, profile=.5, affect='EDGES')
    top = next(f for f in bm.faces if f.normal.z > .9 and len(f.verts) > 4)
    r = bmesh.ops.inset_region(bm, faces=[top], thickness=.004, depth=.003)
    uv = lambda c, n: (c.x / w + .5, (c.y / d + .5) * .9 + .1) if n.z > .5 else (.5, .03)
    o = finish(name, bm, uv)
    for v in o.data.vertices: v.co.rotate(__import__('mathutils').Euler((.42, 0, 0))); 
    z = min(v.co.z for v in o.data.vertices)
    for v in o.data.vertices: v.co.z -= z
    return o

def bar(name, w, h, d):
    """포장 김밥: 옆으로 누운 둥근 막대"""
    segs, rings = 14, [(-.5, .55), (-.49, .9), (-.46, 1), (.46, 1), (.49, .9), (.5, .55)]; V, F, U = [], [], []
    for x, r in rings:
        for s in range(segs): a = 2 * PI * s / segs; V.append((x * w, math.sin(a) * r * d / 2, h / 2 + math.cos(a) * r * h / 2))
    for i in range(len(rings) - 1):
        for s in range(segs):
            t = (s + 1) % segs; F.append((i * segs + s, i * segs + t, (i + 1) * segs + t, (i + 1) * segs + s))
            q = lambda k, m: (rings[k][0] + .5, ((m / segs) + .25) % 1 if False else m / segs)
            U.append((q(i, s), q(i, s + 1), q(i + 1, s + 1), q(i + 1, s)))
    F += [tuple(range(segs))[::-1], tuple((len(rings) - 1) * segs + s for s in range(segs))]; U += [[(.01, .5)] * segs, [(.99, .5)] * segs]
    o = make(name, V, F, U); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o

# ── 봉지: 천 시뮬레이션 + 노멀/AO 베이크 ──
NX, NY = 96, 128
def pillow(key, asp, pressure):
    """asp=폭/높이. 위아래 봉합선은 고정하고 압력으로 부풀린다. 앞면 격자 좌표를 돌려준다."""
    W, H = asp, 1.0; V, F = [], []; idx = {}
    for side in (0, 1):
        for j in range(NY + 1):
            for i in range(NX + 1):
                if side and i in (0, NX): idx[1, i, j] = idx[0, i, j]; continue
                idx[side, i, j] = len(V); V.append(((i / NX - .5) * W, (-1 if side == 0 else 1) * .0015 * math.sin(PI * i / NX) + noise.noise((i * .13, j * .13, side * 9)) * .0012, j / NY * H))
    for side in (0, 1):
        for j in range(NY):
            for i in range(NX):
                q = (idx[side, i, j], idx[side, i + 1, j], idx[side, i + 1, j + 1], idx[side, i, j + 1]); F.append(q if side == 0 else q[::-1])
    me = bpy.data.meshes.new('sim'); me.from_pydata(V, [], F); o = bpy.data.objects.new('sim', me); sc.collection.objects.link(o)
    seal = max(3, round(NY * .045)); g = o.vertex_groups.new(name='pin'); g.add([idx[s, i, j] for s in (0, 1) for i in range(NX + 1) for j in range(NY + 1) if j < seal or j > NY - seal], 1, 'REPLACE')
    m = o.modifiers.new('c', 'CLOTH'); s = m.settings; s.quality = 8; s.mass = .12; s.tension_stiffness = s.compression_stiffness = 40; s.shear_stiffness = 25; s.bending_stiffness = .004; s.shrink_min = -.045  # 비닐이 남아 주름이 잡힌다
    s.vertex_group_mass = 'pin'; s.use_pressure = True; s.uniform_pressure_force = pressure; s.effector_weights.gravity = 0; s.air_damping = 3; m.collision_settings.use_collision = False
    sc.frame_start, sc.frame_end = 1, 45; m.point_cache.frame_start, m.point_cache.frame_end = 1, 45
    for f in range(1, 46): sc.frame_set(f)
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); co = [v.co.copy() for v in ev.data.vertices]
    bpy.data.objects.remove(o)
    # 부풀면서 봉지 전체가 한쪽으로 휘므로, 앞뒤 간격(두께)만 남기고 중심면을 곧게 편다
    for j in range(NY + 1):
        for i in range(NX + 1):
            a, b = co[idx[0, i, j]], co[idx[1, i, j]]; t = max(0, (b.y - a.y) / 2); mx, mz = (a.x + b.x) / 2, (a.z + b.z) / 2
            if i in (0, NX): t = 0
            a.x = b.x = mx; a.z = b.z = mz; a.y, b.y = -t, t
    ymax = max(abs(c.y) for c in co); print('PILLOW', key, 'depth', round(ymax * 2, 3), 'width', round(max(c.x for c in co) * 2, 3))
    grid = lambda s, i, j: co[idx[s, i, j]]
    # 고해상도 앞면과 저해상도 앞면으로 노멀을 굽는다
    def crinkle(c, i, j):
        """시뮬레이션 격자보다 가는 비닐 구김과 봉합선 골. 노멀 베이크에만 쓴다."""
        x, z = i / NX, j / NY; e = min(z, 1 - z)
        if e < .042: return c + Vector((0, .0022 * (1 if j % 2 else -1), 0))
        edge = math.exp(-(e - .04) * 9); side = math.exp(-min(x, 1 - x) * 16)
        ridge = lambda p: (1 - abs(noise.noise(p)) * 2) ** 3
        k = ridge(Vector((x * asp * 15, z * 3.2, 1.7))) * .011 * edge + ridge(Vector((x * asp * 5 + z * 2, z * 7 - x * 2, 6))) * .0055 + ridge(Vector((x * 4, z * 13, 3))) * .007 * side
        return c + Vector((0, k * math.sin(PI * x) ** .3, 0))
    def front(name, st, sub):
        nx, ny = NX // st, NY // st; vs = [crinkle(grid(0, i * st, j * st), i * st, j * st) if sub else grid(0, i * st, j * st) for j in range(ny + 1) for i in range(nx + 1)]; fs, us = [], []
        for j in range(ny):
            for i in range(nx):
                k = j * (nx + 1) + i; fs.append((k, k + 1, k + nx + 2, k + nx + 1)); us.append(((i / nx, j / ny), ((i + 1) / nx, j / ny), ((i + 1) / nx, (j + 1) / ny), (i / nx, (j + 1) / ny)))
        q = make(name, vs, fs, us)
        if sub: q.modifiers.new('s', 'SUBSURF').levels = 1; q.modifiers['s'].render_levels = 1
        return q
    hi, lo = front('hi', 1, True), front('lo', 8, False)
    mat = bpy.data.materials.new('bake'); mat.use_nodes = True; lo.data.materials.append(mat); hi.data.materials.append(bpy.data.materials.new('h'))
    node = mat.node_tree.nodes.new('ShaderNodeTexImage'); mat.node_tree.nodes.active = node
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 24
    for kind in ('NORMAL', 'AO'):
        im = bpy.data.images.new(f'bag_{key}_{kind}', 512, 512); im.colorspace_settings.name = 'Non-Color'; node.image = im
        for x in bpy.data.objects: x.select_set(x in (hi, lo))
        bpy.context.view_layer.objects.active = lo
        bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=.03, max_ray_distance=.08, margin=8)
        im.filepath_raw = f'{OUT}/bag_{key}_{kind.lower()}.png'; im.file_format = 'PNG'; im.save()
    bpy.data.objects.remove(hi); bpy.data.objects.remove(lo); return grid, ymax

def bag(name, P, w, h, d, flat=False):
    grid, ym = P; st = 8; nx, ny = NX // st, NY // st; V, F, U = [], [], []; idx = {}
    asp = max(abs(grid(0, 0, 0).x), 1e-6) * 2
    for s in (0, 1):
        for j in range(ny + 1):
            for i in range(nx + 1):
                if s and i in (0, nx): idx[1, i, j] = idx[0, i, j]; continue
                c = grid(s, i * st, j * st); idx[s, i, j] = len(V); V.append((c.x / asp * w, c.y / ym * d / 2, c.z * h))
    for s in (0, 1):
        for j in range(ny):
            for i in range(nx):
                k = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)); k = k if s == 0 else k[::-1]; F.append([idx[s, *q] for q in k]); U.append([(q[0] / nx, q[1] / ny) for q in k])
    if flat: V = [(x, z - h / 2, -y + d / 2) for x, y, z in V]   # 앞면이 위를 보도록 눕힌다
    return make(name, V, F, U)

# ── 즉석조리: 정점 색을 쓰는 음식 ──
def blob(name, f, col, segs=16, rings=14):
    V, F, U, C = [], [], [], []
    for j in range(rings + 1):
        for s in range(segs): p = Vector(f(j / rings, 2 * PI * s / segs)); V.append(p); C.append(col(p, j / rings))
    for j in range(rings):
        for s in range(segs): t = (s + 1) % segs; F.append((j * segs + s, j * segs + t, (j + 1) * segs + t, (j + 1) * segs + s)); U.append(((s / segs, j / rings), ((s + 1) / segs, j / rings), ((s + 1) / segs, (j + 1) / rings), (s / segs, (j + 1) / rings)))
    return make(name, V, F, U, C)
mix = lambda a, b, t: tuple(a[i] + (b[i] - a[i]) * max(0, min(1, t)) for i in range(3))
def food(it):
    w, h, d, n = it['w'], it['h'], it['d'], it['id']
    def rough(p, s, a): return 1 + noise.noise(Vector(p) * s) * a
    if n == 'chicken':
        R = [(0, .05), (.03, .13), (.1, .13), (.16, .1), (.3, .13), (.42, .3), (.58, .5), (.75, .58), (.9, .45), (1, .02)]
        def f(t, a):
            k = next(i for i in range(len(R) - 1) if t <= R[i + 1][0] + 1e-9); u = (t - R[k][0]) / (R[k + 1][0] - R[k][0]); r = R[k][1] + (R[k + 1][1] - R[k][1]) * u; q = (math.cos(a) * r * w, math.sin(a) * r * w * .85, t * h); s = rough(q, 90, .15) * rough(q, 35, .16) if t > .28 else 1; return (q[0] * s, q[1] * s, q[2])
        return blob(n, f, lambda p, t: (.85, .74, .58) if t < .24 else mix((.62, .27, .06), (.36, .12, .025), .5 + noise.noise(p * 60)), 18, 22)
    if n == 'sausage':
        def f(t, a):
            if t < .25: return (math.cos(a) * .05 * w, math.sin(a) * .05 * w, t * h)
            u = (t - .25) / .75; r = .46 * math.sin(PI * min(1, max(.04, u))) ** .28; return (math.cos(a) * r * w, math.sin(a) * r * w, (.25 + u * .75) * h)
        return blob(n, f, lambda p, t: (.72, .52, .3) if t < .25 else mix((.5, .1, .035), (.22, .035, .015), .5 + math.sin(p.z * 420 + p.x * 160) * .6), 14, 20)
    def f(t, a): r = 0 if t in (0, 1) else .5 * math.sin(PI * t) ** .5 * (1.02 - .12 * t); q = (math.cos(a) * r * w, math.sin(a) * r * d, t * h); s = rough(q, 30, .3); return (q[0] * s + math.sin(t * 3) * .006, q[1] * s, q[2])
    return blob(n, f, lambda p, t: mix((.3, .055, .075), (.16, .035, .04), .5 + noise.noise(p * 50) * 1.4), 16, 16)

BOTTLE = [(.80, 0), (.94, .012), (.98, .04), (.98, .10), (.93, .125), (.98, .15), (.98, .20), (.93, .225), (.98, .25), (.98, .36), (.955, .375), (.955, .665), (.98, .68), (.95, .74), (.74, .82), (.46, .885), (.42, .90), (.42, .915), (.5, .92), (.5, .93), (.45, .932), (.47, .94), (.47, .992), (.43, 1)]
SMALL = [(.78, 0), (.97, .03), (1, .08), (1, .58), (.93, .66), (.97, .72), (.92, .82), (.62, .90), (.6, .92), (.68, .925), (.68, .985), (.62, 1)]
SOJU = [(.82, 0), (.97, .02), (1, .05), (1, .56), (.96, .62), (.72, .72), (.46, .80), (.40, .87), (.40, .90), (.47, .905), (.47, .985), (.42, 1)]
MAK = [(.78, 0), (.95, .02), (1, .07), (1, .16), (.955, .2), (.955, .56), (1, .6), (.98, .68), (.78, .79), (.5, .87), (.46, .895), (.57, .9), (.57, .985), (.52, 1)]
CAN = [(.74, 0), (.80, .012), (.97, .06), (1, .085), (1, .885), (.9, .955), (.86, .965), (.89, .975), (.89, .995), (.86, 1), (.83, .985), (.4, .982)]
CUP = [(.74, 0), (.745, .03), (.78, .05), (.955, .93), (.985, .935), (1.03, .95), (1.03, .975), (1.0, 1), (.93, .999), (.45, .9995)]
BURG = [(.55, 0), (.86, .05), (1, .2), (1, .42), (.96, .6), (.8, .82), (.5, .95), (.2, .99)]
P = {'tall': pillow('tall', .72, 24), 'wide': pillow('wide', 1.14, 20), 'long': pillow('long', .5, 30)}
made = []
for it in ITEMS:
    n, s, w, h, d = it['id'], it['shape'], it['w'], it['h'], it['d']
    if n == 'burg': o = lathe(n, BURG, w, h, 18)
    elif n == 'roll': o = bar(n, w, h, d)
    elif s == 'cup': o = lathe(n, CUP, w, h, 24, (0, .5), (.25, .75, .235, .235))
    elif s == 'can': o = lathe(n, CAN, w, h, 20)
    elif s == 'bottle': o = lathe(n, {'soju': SOJU, 'mak': MAK, 'banana': SMALL, 'yog': SMALL}.get(n, BOTTLE), w, h, 18)
    elif s in ('bag', 'pouch'): o = bag(n, P['wide' if w / h > .95 else 'tall'], w, h, d)
    elif s == 'flat': o = bag(n, P['long'], w, d, h, True)
    elif s == 'tri': o = prism(n, w, h, d, .009)
    elif s == 'tray': o = tray(n, w, h, d)
    elif s == 'stick': o = food(it)
    elif s == 'carton': o = box(n, w, h, d, .002, True)
    else: o = box(n, w, h, d, min(.004, d * .12))
    made.append(o)
tri = 0; dg = bpy.context.evaluated_depsgraph_get()
for o in made:
    e = o.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles(); c = len(m.loop_triangles); tri += c; b = [max(v.co[i] for v in m.vertices) - min(v.co[i] for v in m.vertices) for i in range(3)]
    print('MODEL', o.name, c, [round(x, 3) for x in b]); e.to_mesh_clear(); o.data.materials.clear()
for x in bpy.data.objects: x.select_set(x in made)
bpy.ops.export_scene.gltf(filepath=f'{OUT}/products.glb', export_format='GLB', use_selection=True, export_apply=True, export_materials='NONE', export_yup=True, export_animations=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False)
print('DONE', len(made), 'models', tri, 'tris', os.path.getsize(f'{OUT}/products.glb') // 1024, 'KB')
