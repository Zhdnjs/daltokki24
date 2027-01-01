"""야간 알바용 모델: 괴물 머리·등가시·발톱, 2연발 샷건을 만들어 GLB 하나로 내보낸다.
blender -b --factory-startup -P tools/blender/build_night.py -- assets/night [미리보기.png]
괴물 머리의 원점은 머리뼈 관절, 앞은 -Y(게임에서는 +Z). 샷건의 총구는 +Y(게임에서는 -Z)."""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, noise
A = sys.argv[sys.argv.index('--') + 1:]; OUT = os.path.abspath(A[0]); os.makedirs(OUT, exist_ok=True)
random.seed(24); sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def mat(n, col, rough=.5, metal=0, emit=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    return m
SKIN = mat('skin', (1, 1, 1), .38); TOOTH = mat('tooth', (.72, .68, .5), .3); EYE = mat('eye', (.85, 1, .55), .3, 0, 4)
STEEL = mat('steel', (.05, .052, .058), .32, .9); WOOD = mat('wood', (.28, .13, .06), .45)
def obj(name, bm, m):
    d = bpy.data.meshes.new(name); bm.to_mesh(d); bm.free(); o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); d.materials.append(m)
    for p in d.polygons: p.use_smooth = True
    return o
def ball(c, r, rot=(0, 0, 0), seg=40):
    bm = bmesh.new(); T = Matrix.LocRotScale(Vector(c), __import__('mathutils').Euler(rot).to_quaternion(), Vector(r)); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1, matrix=T); return bm
def tube(a, b, r0, r1, seg=16):
    a, b = Vector(a), Vector(b); bm = bmesh.new(); T = Matrix.Translation((a + b) / 2) @ (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r0, radius2=max(r1, 1e-4), depth=(b - a).length, matrix=T); return bm
def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); objs[0].name = objs[0].data.name = name; return objs[0]
def apply(o, kind, **k):
    m = o.modifiers.new('m', kind); [setattr(m, a, v) for a, v in k.items()]; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='m')

# ── 괴물 머리 ──
P = [ball((0, .06, .17), (.088, .17, .098), (-.25, 0, 0)), ball((0, -.045, .112), (.074, .096, .034), (-.1, 0, 0)), ball((0, -.045, -.06), (.06, .118, .02), (.5, 0, 0)),
     ball((.068, .03, .05), (.03, .05, .07)), ball((-.068, .03, .05), (.03, .05, .07)), tube((0, .045, -.15), (0, .05, .1), .07, .062, 32), ball((0, -.03, .165), (.082, .05, .024))]
for s in (-1, 1):  # 입가에 늘어진 살가닥, 목 힘줄
    for k in range(4): P.append(tube((s * (.064 - k * .004), -.03 - k * .022, .1), (s * (.054 - k * .003), -.03 - k * .022, -.03 - k * .012), .0075, .0065, 8))
    P.append(tube((s * .05, 0, .02), (s * .04, .0, -.15), .016, .02, 12))
head = join([obj('p', b, SKIN) for b in P], 'head'); apply(head, 'REMESH', mode='VOXEL', voxel_size=.0048); apply(head, 'SMOOTH', factor=.6, iterations=5)
me = head.data; EYES = [(.04, -.083, .152, .0062), (.06, -.06, .168, .0048)]
for v in me.vertices:
    c, n = v.co.copy(), v.normal; d = .006 * noise.fractal(c * 22, 1, 2, 4) - .0045 * (1 - min(1, abs(noise.noise(c * 34)) * 5))
    for x, y, z, r in EYES: d -= .024 * math.exp(-((abs(c.x) - x) ** 2 + (c.y - y) ** 2 + (c.z - z) ** 2) / .00032)
    if c.y > .02 and c.z > .1: d += .012 * max(0, math.sin(c.y * 95)) * math.exp(-(c.x / .022) ** 2)
    v.co += n * d
apply(head, 'DECIMATE', ratio=min(1, 9000 / sum(len(p.vertices) - 2 for p in me.polygons)))
def paint(o, f):
    a = o.data.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT')
    for v in o.data.vertices: a.data[v.index].color = (*f(v.co, v.normal), 1)
def skin(c, n):
    k = .5 + .5 * noise.fractal(c * 14, 1, 2, 3); vein = max(0, 1 - abs(noise.noise(c * 30 + Vector((7, 1, 3)))) * 9)
    a, b = Vector((.05, .062, .05)), Vector((.2, .215, .165)); col = a.lerp(b, max(0, min(1, k))) * (1 - .6 * vein)
    if -.13 < c.y < .03 and -.05 < c.z < .095 and abs(c.x) < .052: col = Vector((.018, .03, .018))  # 입안은 검은 점액 색
    return col
paint(head, skin)
teeth = []
for up, n, x0, y0, z0 in ((1, 15, .056, -.065, .092), (0, 13, .046, -.055, -.03)):
    for i in range(n):
        t = (i + .5) / n * math.pi; x, y = math.cos(t) * x0, y0 - math.sin(t) * .1 + .04; L = random.uniform(.026, .05) * (1.25 if i in (3, n - 4) else 1); z = z0 + (0 if up else (-.5 * (y0 - y)) * -1 * -.9)
        e = (x * .86 + random.uniform(-.004, .004), y + random.uniform(-.004, .012), z - L if up else z + L * .85)
        teeth.append(obj('t', tube((x, y, z + (.008 if up else -.01)), e, .0052, 0, 7), TOOTH))
eyes = [obj('e', ball((s * x, y, z), (r, r, r), seg=12), EYE) for x, y, z, r in EYES for s in (-1, 1)]
for o in teeth + eyes: paint(o, lambda c, n: (1, 1, 1))
join([head, *teeth, *eyes], 'mhead')
# ── 등가시: 원점은 등뼈 관절, 뒤쪽은 +Y ──
S = []
for i in range(9):
    z = .24 - i * .062; L = .15 * math.sin((i + 1.2) / 10.5 * math.pi) + .03
    for s in ((0,) if i % 2 else (-1, 0, 1)): a = Vector((s * .05, .05, z)); S.append(obj('s', tube(a, a + Vector((s * .05, L * (1 if not s else .7), .05 + L * .3)), .016, 0, 9), SKIN))
sp = join(S, 'mspikes'); paint(sp, lambda c, n: Vector((.05, .06, .045)).lerp(Vector((.62, .58, .42)), max(0, min(1, (c.y - .07) / .12))))
# ── 발톱: 원점에서 +Z로 뻗는 휜 뿔 ──
bm = bmesh.new(); rings = []
for j in range(7):
    t = j / 6; r = .0085 * (1 - t) ** .8 + .0003; rings.append([bm.verts.new((math.cos(a) * r, math.sin(a) * r - .018 * t * t, .085 * t)) for a in [i / 7 * 2 * math.pi for i in range(7)]])
for a, b in zip(rings, rings[1:]): [bm.faces.new((a[i], a[(i + 1) % 7], b[(i + 1) % 7], b[i])) for i in range(7)]
cl = obj('mclaw', bm, TOOTH); paint(cl, lambda c, n: Vector((.12, .12, .09)).lerp(Vector((1, 1, 1)), min(1, c.z / .05)))

# ── 2연발 샷건 ──
def slab(name, pts, w, m, bev=.006):
    """옆모습(y,z)을 폭 w로 밀어 만든 부품"""
    bm = bmesh.new(); L = [bm.verts.new((-w / 2, y, z)) for y, z in pts]; R = [bm.verts.new((w / 2, y, z)) for y, z in pts]; n = len(pts)
    bm.faces.new(L); bm.faces.new(R[::-1]); [bm.faces.new((L[i], R[i], R[(i + 1) % n], L[(i + 1) % n])) for i in range(n)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj(name, bm, m); apply(o, 'BEVEL', width=bev, segments=3, limit_method='ANGLE', angle_limit=.5); return o
G = []
for s in (-1, 1):
    b = tube((s * .0125, .05, .012), (s * .0125, .66, .012), .0122, .0112, 24); G.append(obj('b', b, STEEL)); G.append(obj('h', tube((s * .0125, .655, .012), (s * .0125, .6615, .012), .0088, .0088, 20), mat('bore', (.004, .004, .004), .9)))
G += [slab('rib', [(.06, .02), (.655, .019), (.655, .0265), (.06, .0285)], .009, STEEL, .001), obj('bead', ball((0, .65, .029), (.0026,) * 3, seg=10), TOOTH),
      slab('rec', [(-.075, -.024), (.055, -.026), (.06, .016), (.02, .027), (-.05, .024), (-.08, .006)], .046, STEEL, .005),
      slab('fore', [(.065, -.022), (.3, -.014), (.325, .002), (.065, .004)], .046, WOOD, .01),
      slab('stock', [(-.07, .016), (-.07, -.024), (-.13, -.05), (-.17, -.052), (-.24, -.06), (-.42, -.128), (-.43, -.012), (-.24, -.008), (-.16, -.006), (-.11, .008)], .04, WOOD, .013),
      slab('pad', [(-.418, -.13), (-.434, -.13), (-.444, -.01), (-.428, -.01)], .041, mat('rubber', (.02, .02, .02), .9), .004), slab('lever', [(-.06, .024), (-.028, .027), (-.03, .032), (-.07, .031)], .01, STEEL, .002)]
bpy.ops.mesh.primitive_torus_add(major_radius=.026, minor_radius=.0026, major_segments=28, minor_segments=8, location=(0, -.035, -.042), rotation=(0, math.pi / 2, 0)); t = bpy.context.object; t.scale = (1, 1.25, 1); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); t.data.materials.append(STEEL); G.append(t)
for y in (-.03, -.045): G.append(obj('tr', tube((0, y, -.02), (0, y + .007, -.045), .0028, .0018, 8), STEEL))
gun = join(G, 'shotgun'); uv = gun.data.uv_layers.new(name='UVMap')
for p in gun.data.polygons:
    for i in p.loop_indices: c = gun.data.vertices[gun.data.loops[i].vertex_index].co; uv.data[i].uv = (c.x * 2 + c.z * 2, c.y * 1.2)
for o in sc.objects:
    for p in o.data.polygons: p.use_smooth = True
    bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    if o.name == 'shotgun': bpy.ops.object.shade_smooth_by_angle(angle=.6)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=f'{OUT}/night.glb', export_format='GLB', use_selection=True, export_apply=True, export_vertex_color='ACTIVE', export_animations=False)
print('OUT', os.path.getsize(f'{OUT}/night.glb') >> 10, 'KB', {o.name: len(o.data.polygons) for o in sc.objects})

if len(A) > 1:
    n = SKIN.node_tree; b = next(x for x in n.nodes if x.type == 'BSDF_PRINCIPLED'); v = n.nodes.new('ShaderNodeVertexColor'); v.layer_name = 'Color'; n.links.new(v.outputs[0], b.inputs['Base Color'])
    for o, p, r in ((bpy.data.objects['mhead'], (0, 0, 0), .7), (bpy.data.objects['mspikes'], (-.42, 0, 0), 2.2), (cl, (-.25, 0, -.12), 0), (gun, (.1, 0, -.33), math.pi / 2)): o.location = p; o.rotation_euler.z = r
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.render.resolution_x, sc.render.resolution_y = 1100, 800; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.25, .27, .3, 1)
    L = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); L.data.energy = 22; L.location = (.8, -1.2, 1.2); L.rotation_euler = (.9, 0, .6); sc.collection.objects.link(L)
    C = bpy.data.objects.new('c', bpy.data.cameras.new('c')); C.location = (0, -1.9, .05); C.rotation_euler = (math.pi / 2 - .03, 0, 0); C.data.lens = 60; sc.collection.objects.link(C); sc.camera = C
    sc.render.filepath = os.path.abspath(A[1]); bpy.ops.render.render(write_still=True)
